<#
.SYNOPSIS
    Plans the recovery commit of an epic or parallel child worktree's uncommitted work (issue #1274).

.DESCRIPTION
    Invoke-ChildRecoveryPlan implements rules CR-1 to CR-8 of the issue #1274 specification for one
    issue number, run by the main session from the coordinator root:

    - CR-1: reads artifacts/orchestration/epic-orchestrator-state.json (features[]) at the session
      root, or, when absent, artifacts/orchestration/parallel-orchestrator-state.json (items[]).
    - CR-2: selects the one record whose issue_num equals the issue, with a non-terminal
      merge_status and a non-empty branch_name.
    - CR-3: resolves the child worktree W through Resolve-AgentTargetWorktree by branch with policy
      FailClosedOnIdentity; worktree_path is never read.
    - CR-4: builds two sets from git status --porcelain=v1 -z --untracked-files=all of W, both
      excluding .claude/agent-memory/: the full path set (every changed, staged, deleted, and
      untracked path, with the source of a rename) and the add operand set, which omits the paths
      whose index status is already final (an index deletion and the source of a rename). The
      source of a copy is unchanged and joins neither set.
    - CR-5: scans the content of every listed path present in the worktree with the host-token pattern set
      child-recovery-host-tokens-v1, whose ids HT1 to HT6 equal those of preserve_scan_host_tokens
      in cleanup_worktrees_preserve_lib.sh. A finding names the path and pattern id, never the text.
    - CR-6 to CR-8: writes the receipt (paths and add_paths) and the message file under
      artifacts/orchestration/recovery/ at the session root and returns the add, commit, and push
      commands; the add line is omitted when the add operand set is empty. No absolute path is
      written to either file.

    The result carries ExitCode (0 planned, 2 input, checkpoint, record, worktree, or write failure,
    3 privacy finding, 4 nothing to commit), Code, Detail, Output (the command lines), and
    Error (the CHILD_RECOVERY_* lines for standard error).

    Limits: the receipt is a policy-level control, not a security control.

.NOTES
    PowerShell 7+. Pure apart from the injected seams (CR-9): every git call goes through GitInvoker,
    every file read through ReadText, every write through WriteText, and the time through Clock.
    Invoke-ChildWorktreeRecovery.ps1 binds the real seams.
    CONVENTION: this module fails fast at module scope and imports its siblings with -ErrorAction Stop.
    Mirrored byte-identically under extensions/drm-harness/resources/claude-customizations/.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Import-Module (Join-Path $PSScriptRoot '../worktree-resolution/HookTargetWorktree.psm1') -ErrorAction Stop
Import-Module (Join-Path $PSScriptRoot '../worktree-resolution/AgentTargetWorktree.psm1') -ErrorAction Stop

$script:ChildRecoveryEpicCheckpoint = 'artifacts/orchestration/epic-orchestrator-state.json'
$script:ChildRecoveryParallelCheckpoint = 'artifacts/orchestration/parallel-orchestrator-state.json'
$script:ChildRecoveryFolder = 'artifacts/orchestration/recovery'
$script:ChildRecoveryPatternSet = 'child-recovery-host-tokens-v1'
$script:ChildRecoveryTerminalStatus = @('not_started', 'merged', 'worktree_removed', 'blocked_conflict_loop_limit')
$script:ChildRecoveryExcludedPrefix = '.claude/agent-memory/'

# The host-token baseline, in ascending id order (CR-5). Case-insensitive .NET translations of the
# POSIX patterns of preserve_scan_host_tokens.
$script:ChildRecoveryHostTokenPattern = [ordered]@{
    HT1 = '[A-Za-z]:[\\/]+users[\\/]+[^\\/\s"'']+'
    HT2 = '/mnt/[a-z]/users/[^/\s"'']+'
    HT3 = '/home/[a-z][a-z0-9._-]*'
    HT4 = '[\\/][a-z0-9]{1,6}~[0-9][\\/]'
    HT5 = '(?<local>[a-z0-9._%+-]+)@(?<domain>[a-z0-9.-]+\.[a-z]{2,})'
    HT6 = '%(userprofile|username|computername|homepath)%'
}
$script:ChildRecoveryReservedDomain = @('example.com', 'example.net', 'example.org', 'example.invalid')
$script:ChildRecoveryReservedSuffix = @('.example', '.invalid', '.test', '.localhost')

function Get-ChildRecoveryValue {
    # Pure: the named property of a parsed object, or $null; safe under StrictMode.
    [CmdletBinding()]
    [OutputType([object])]
    param([AllowNull()] [object] $InputObject, [Parameter(Mandatory)] [string] $Name)

    if ($null -eq $InputObject -or $InputObject -isnot [System.Management.Automation.PSCustomObject]) { return $null }
    $property = $InputObject.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function New-ChildRecoveryOutcome {
    # Pure factory of the plan result.
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseShouldProcessForStateChangingFunctions', '', Justification = 'Pure in-memory factory that changes no system state.')]
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([int] $ExitCode, [AllowNull()] [string] $Code, [AllowNull()] [string] $Detail, [string[]] $Output = @(), [string[]] $ErrorLine = @())

    $lines = [string[]] @($ErrorLine)
    if ($Code) { $lines = [string[]] @($lines + "${Code}: $Detail") }
    return [pscustomobject]@{ ExitCode = $ExitCode; Code = $(if ($Code) { $Code } else { $null }); Detail = $Detail; Output = [string[]] @($Output); Error = $lines }
}

function Get-ChildRecoveryHostTokenPatternId {
    <#
    .SYNOPSIS
        Return the host-token pattern ids of the baseline, in ascending order.
    #>
    [CmdletBinding()]
    [OutputType([string[]])]
    param()

    return [string[]] @($script:ChildRecoveryHostTokenPattern.Keys)
}

function Get-ChildRecoveryRecordFailure {
    # Pure: one record-selection failure; Kind and Record are $null on a failure.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)] [string] $Code, [Parameter(Mandatory)] [string] $Detail)

    return [pscustomobject]@{ Code = $Code; Detail = $Detail; Kind = $null; Record = $null }
}

function Get-ChildRecoveryRecord {
    <#
    .SYNOPSIS
        Read the coordinator checkpoint and select the record of one issue (CR-1, CR-2).
    .DESCRIPTION
        Returns Code ($null on success), Detail, Kind (epic or parallel), and Record.
    .PARAMETER SessionRoot
        The coordinator root.
    .PARAMETER IssueNumber
        The child issue number.
    .PARAMETER ReadText
        { param($Path) <text, or $null when absent> }.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)] [string] $SessionRoot, [Parameter(Mandatory)] [long] $IssueNumber, [Parameter(Mandatory)] [scriptblock] $ReadText)

    $kind = 'epic'
    $text = & $ReadText "$SessionRoot/$($script:ChildRecoveryEpicCheckpoint)"
    if ($null -eq $text) {
        $kind = 'parallel'
        $text = & $ReadText "$SessionRoot/$($script:ChildRecoveryParallelCheckpoint)"
    }
    if ($null -eq $text) { return (Get-ChildRecoveryRecordFailure -Code 'CHILD_RECOVERY_CHECKPOINT_MISSING' -Detail 'no epic or parallel checkpoint at the session root') }
    try { $checkpoint = ConvertFrom-Json -InputObject ([string] $text) -ErrorAction Stop } catch { $checkpoint = $null }
    if ($checkpoint -isnot [System.Management.Automation.PSCustomObject]) { return (Get-ChildRecoveryRecordFailure -Code 'CHILD_RECOVERY_CHECKPOINT_INVALID' -Detail "the $kind checkpoint does not parse as an object") }
    $key = if ($kind -eq 'epic') { 'features' } else { 'items' }
    $records = @(@(Get-ChildRecoveryValue -InputObject $checkpoint -Name $key) | Where-Object {
            ([string] (Get-ChildRecoveryValue -InputObject $_ -Name 'issue_num')).TrimStart('#') -ceq [string] $IssueNumber
        })
    if ($records.Count -eq 0) { return (Get-ChildRecoveryRecordFailure -Code 'CHILD_RECOVERY_RECORD_NOT_FOUND' -Detail "no $key record for issue $IssueNumber") }
    if ($records.Count -gt 1) { return (Get-ChildRecoveryRecordFailure -Code 'CHILD_RECOVERY_RECORD_AMBIGUOUS' -Detail "$($records.Count) $key records for issue $IssueNumber") }
    $status = [string] (Get-ChildRecoveryValue -InputObject $records[0] -Name 'merge_status')
    if ($script:ChildRecoveryTerminalStatus -ccontains $status) { return (Get-ChildRecoveryRecordFailure -Code 'CHILD_RECOVERY_RECORD_TERMINAL' -Detail "the record merge_status is $status") }
    if ([string]::IsNullOrWhiteSpace([string] (Get-ChildRecoveryValue -InputObject $records[0] -Name 'branch_name'))) {
        return (Get-ChildRecoveryRecordFailure -Code 'CHILD_RECOVERY_BRANCH_MISSING' -Detail "the record for issue $IssueNumber has no branch_name")
    }
    return [pscustomobject]@{ Code = $null; Detail = $null; Kind = $kind; Record = $records[0] }
}

function Get-ChildRecoveryPathList {
    <#
    .SYNOPSIS
        Parse git status --porcelain=v1 -z text into the recovery path list (CR-4).
    .DESCRIPTION
        Pure. A rename or copy entry carries its destination in the entry field and its source in
        the next field. An index-column D path and the source of an index-column R join the full
        set only; the source of an index-column C joins neither set; every other path (including
        the destination of a rename or copy) joins both sets. A path in several entries joins the
        add set when any entry adds it, and is reported in Deleted (absent from the worktree, so
        not scanned) only when no entry shows it present. Paths under .claude/agent-memory/ are
        excluded from all three; each set is converted to forward slashes, de-duplicated, and
        sorted ordinally. Returns Paths (full set), AddPaths (add operand set), and Deleted.
    .PARAMETER PorcelainText
        The NUL-separated porcelain text.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()] [AllowEmptyString()] [string] $PorcelainText)

    $fields = @(([string] $PorcelainText).Split([char] 0) | Where-Object { $_ -ne '' })
    $all = [System.Collections.Generic.SortedSet[string]]::new([System.StringComparer]::Ordinal)
    $add = [System.Collections.Generic.SortedSet[string]]::new([System.StringComparer]::Ordinal)
    $absent = [System.Collections.Generic.SortedSet[string]]::new([System.StringComparer]::Ordinal)
    $present = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
    for ($index = 0; $index -lt $fields.Count; $index++) {
        $field = $fields[$index].TrimStart("`n")
        if ($field.Length -lt 4) { continue }
        $indexColumn = $field[0]
        $worktreeColumn = $field[1]
        # Each member: Path, Full (joins the full set), Add (joins the add set), Absent (not in the worktree).
        $members = [System.Collections.Generic.List[object]]::new()
        $entryFinal = $indexColumn -ceq 'D'
        $members.Add(@{ Path = $field.Substring(3); Full = $true; Add = -not $entryFinal; Absent = ($entryFinal -or $worktreeColumn -ceq 'D') })
        if ($indexColumn -ceq 'R' -or $indexColumn -ceq 'C' -or $worktreeColumn -ceq 'R' -or $worktreeColumn -ceq 'C') {
            $index++
            # The source of an index-column C is unchanged (neither set); of an index-column R it is
            # an index deletion (full set only); a worktree-column rename source stays in both sets.
            $isCopy = $indexColumn -ceq 'C'
            if ($index -lt $fields.Count) { $members.Add(@{ Path = $fields[$index]; Full = -not $isCopy; Add = ($indexColumn -cne 'R' -and -not $isCopy); Absent = -not $isCopy }) }
        }
        foreach ($member in $members) {
            $normalized = ([string] $member.Path).Replace('\', '/')
            if ($normalized.StartsWith($script:ChildRecoveryExcludedPrefix, [System.StringComparison]::Ordinal) -or $normalized -ceq '.claude/agent-memory') { continue }
            if (-not $member.Full) { continue }
            $null = $all.Add($normalized)
            if ($member.Add) { $null = $add.Add($normalized) }
            if ($member.Absent) { $null = $absent.Add($normalized) } else { $null = $present.Add($normalized) }
        }
    }
    $deleted = @($absent | Where-Object { -not $present.Contains($_) })
    return [pscustomobject]@{ Paths = [string[]] @($all); AddPaths = [string[]] @($add); Deleted = [string[]] $deleted }
}

function Find-ChildRecoveryPrivacyFinding {
    <#
    .SYNOPSIS
        Return the host-token pattern ids that match a content text (CR-5).
    .DESCRIPTION
        Pure. Case-insensitive, one pattern at a time in ascending id order. An e-mail match is
        allowed when its domain is a reserved example domain or its local part starts with noreply.
        The matched text is never returned.
    .PARAMETER Content
        The file content.
    #>
    [CmdletBinding()]
    [OutputType([string[]])]
    param([AllowNull()] [AllowEmptyString()] [string] $Content)

    $found = [System.Collections.Generic.List[string]]::new()
    if ([string]::IsNullOrEmpty($Content)) { return [string[]] @() }
    foreach ($id in $script:ChildRecoveryHostTokenPattern.Keys) {
        $hits = [regex]::Matches($Content, $script:ChildRecoveryHostTokenPattern[$id], [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
        foreach ($match in $hits) {
            if ($id -eq 'HT5' -and (Test-ChildRecoveryAllowedAddress -Local $match.Groups['local'].Value -Domain $match.Groups['domain'].Value)) { continue }
            $found.Add($id)
            break
        }
    }
    return [string[]] $found.ToArray()
}

function Test-ChildRecoveryAllowedAddress {
    # Pure: true for a reserved example domain or a noreply local part.
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)] [string] $Local, [Parameter(Mandatory)] [string] $Domain)

    $domainText = $Domain.ToLowerInvariant()
    if ($Local.ToLowerInvariant().StartsWith('noreply', [System.StringComparison]::Ordinal)) { return $true }
    if ($script:ChildRecoveryReservedDomain -contains $domainText) { return $true }
    return @($script:ChildRecoveryReservedSuffix | Where-Object { $domainText.EndsWith($_, [System.StringComparison]::Ordinal) }).Count -gt 0
}

function Get-ChildRecoveryPathHash {
    # Pure: the lowercase hex SHA-256 of the paths joined by a line feed, UTF-8, no trailing newline.
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)] [AllowEmptyCollection()] [string[]] $Path)

    $bytes = [System.Text.UTF8Encoding]::new($false).GetBytes(($Path -join "`n"))
    return [System.Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
}

function New-ChildRecoveryReceipt {
    <#
    .SYNOPSIS
        Return the receipt JSON text (CR-6); no field holds an absolute path.
    .DESCRIPTION
        paths is the full path set, bound by paths_sha256; add_paths, written directly after it, is
        the add operand set and may be empty.
    #>
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseShouldProcessForStateChangingFunctions', '', Justification = 'Pure text factory that changes no system state.')]
    [CmdletBinding()]
    [OutputType([string])]
    param(
        [Parameter(Mandatory)] [long] $IssueNumber,
        [Parameter(Mandatory)] [string] $Branch,
        [Parameter(Mandatory)] [string] $HeadSha,
        [Parameter(Mandatory)] [string[]] $Path,
        [Parameter(Mandatory)] [AllowEmptyCollection()] [string[]] $AddPath,
        [Parameter(Mandatory)] [datetime] $CreatedAt
    )

    $receipt = [ordered]@{
        schema_version    = 1
        issue             = $IssueNumber
        branch            = $Branch
        worktree_head_sha = $HeadSha
        paths             = [string[]] $Path
        add_paths         = [string[]] @($AddPath)
        paths_sha256      = (Get-ChildRecoveryPathHash -Path $Path)
        message_file      = "$($script:ChildRecoveryFolder)/recovery.issue-$IssueNumber.message.txt"
        scan              = [ordered]@{ pattern_set = $script:ChildRecoveryPatternSet; pattern_ids = (Get-ChildRecoveryHostTokenPatternId); result = 'clean' }
        created_at        = $CreatedAt.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ', [System.Globalization.CultureInfo]::InvariantCulture)
    }
    return ($receipt | ConvertTo-Json -Depth 4)
}

function New-ChildRecoveryMessage {
    <#
    .SYNOPSIS
        Return the commit message text (CR-7): a wip( subject naming the issue, then the branch, HEAD, and receipt path.
    #>
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseShouldProcessForStateChangingFunctions', '', Justification = 'Pure text factory that changes no system state.')]
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)] [long] $IssueNumber, [Parameter(Mandatory)] [string] $Branch, [Parameter(Mandatory)] [string] $HeadSha)

    return (@(
            "wip(child-recovery): recover uncommitted child work (#$IssueNumber)"
            ''
            "Recovered the uncommitted work of branch $Branch at HEAD $HeadSha."
            "Receipt: $($script:ChildRecoveryFolder)/recovery.issue-$IssueNumber.json"
            ''
        ) -join "`n")
}

function Format-ChildRecoveryCommand {
    <#
    .SYNOPSIS
        Return the add, commit, and push command lines, in that order (CR-8).
    .DESCRIPTION
        Path is the add operand set; when it is empty the add line is omitted and only the commit
        and push lines are returned. The -C value of every line, the -F path, and each operand are
        single-quoted, with an embedded apostrophe written as '\''.
    #>
    [CmdletBinding()]
    [OutputType([string[]])]
    param(
        [Parameter(Mandatory)] [string] $WorktreeRoot,
        [Parameter(Mandatory)] [string] $SessionRoot,
        [Parameter(Mandatory)] [long] $IssueNumber,
        [Parameter(Mandatory)] [string] $Branch,
        [Parameter(Mandatory)] [AllowEmptyCollection()] [string[]] $Path
    )

    $root = ConvertTo-ChildRecoveryShellQuoted -Text $WorktreeRoot
    $messageFile = ConvertTo-ChildRecoveryShellQuoted -Text "$SessionRoot/$($script:ChildRecoveryFolder)/recovery.issue-$IssueNumber.message.txt"
    $quoted = @($Path | ForEach-Object { ConvertTo-ChildRecoveryShellQuoted -Text $_ })
    $lines = [System.Collections.Generic.List[string]]::new()
    if ($quoted.Count -gt 0) { $lines.Add("git -C $root add -- $($quoted -join ' ')") }
    $lines.Add("git -C $root commit -F $messageFile")
    $lines.Add("git -C $root push -u origin $Branch")
    return [string[]] $lines.ToArray()
}

function ConvertTo-ChildRecoveryShellQuoted {
    # Pure: one POSIX shell word in single quotes; an embedded apostrophe becomes '\''.
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)] [AllowEmptyString()] [string] $Text)

    return "'" + $Text.Replace("'", "'\''") + "'"
}

function Invoke-ChildRecoveryPlan {
    <#
    .SYNOPSIS
        Plan the recovery commit of one child worktree (CR-1 to CR-8).
    .PARAMETER IssueNumber
        The child issue number.
    .PARAMETER SessionRoot
        The coordinator root.
    .PARAMETER GitInvoker
        { param($WorktreeRoot, [string[]] $Arguments) <object with ExitCode and Output> }.
    .PARAMETER ReadText
        { param($Path) <text, or $null when absent> }.
    .PARAMETER WriteText
        { param($Path, $Content) }; throws on failure.
    .PARAMETER Clock
        { <the current UTC DateTime> }.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory)] [long] $IssueNumber,
        [Parameter(Mandatory)] [string] $SessionRoot,
        [Parameter(Mandatory)] [scriptblock] $GitInvoker,
        [Parameter(Mandatory)] [scriptblock] $ReadText,
        [Parameter(Mandatory)] [scriptblock] $WriteText,
        [Parameter(Mandatory)] [scriptblock] $Clock
    )

    $session = ConvertTo-HookTargetWorktreeNormalizedPath -Path $SessionRoot
    $selection = Get-ChildRecoveryRecord -SessionRoot $session -IssueNumber $IssueNumber -ReadText $ReadText
    if ($null -ne $selection.Code) { return (New-ChildRecoveryOutcome -ExitCode 2 -Code $selection.Code -Detail $selection.Detail) }
    $branch = [string] (Get-ChildRecoveryValue -InputObject $selection.Record -Name 'branch_name')

    $listInvoker = { param($Root) [string] (& $GitInvoker $Root @('worktree', 'list', '--porcelain')).Output }.GetNewClosure()
    $resolved = Resolve-AgentTargetWorktree -SessionRoot $session -CommandBranch $branch -Policy FailClosedOnIdentity -WorktreeListInvoker $listInvoker
    if ($resolved.Unresolved -or [string]::IsNullOrEmpty([string] $resolved.WorktreeRoot)) {
        return (New-ChildRecoveryOutcome -ExitCode 2 -Code 'CHILD_RECOVERY_WORKTREE_UNRESOLVED' -Detail ([string] $resolved.ReasonCode))
    }
    $worktree = ConvertTo-HookTargetWorktreeNormalizedPath -Path ([string] $resolved.WorktreeRoot)
    if ([string]::Equals($worktree, $session, [System.StringComparison]::OrdinalIgnoreCase)) {
        return (New-ChildRecoveryOutcome -ExitCode 2 -Code 'CHILD_RECOVERY_WORKTREE_IS_SESSION_ROOT' -Detail "branch $branch is checked out at the session root")
    }

    $status = & $GitInvoker $worktree @('status', '--porcelain=v1', '-z', '--untracked-files=all')
    if ($status.ExitCode -ne 0) { return (New-ChildRecoveryOutcome -ExitCode 2 -Code 'CHILD_RECOVERY_WORKTREE_UNRESOLVED' -Detail 'git status failed in the child worktree') }
    $list = Get-ChildRecoveryPathList -PorcelainText ([string] $status.Output)
    if ($list.Paths.Count -eq 0) { return (New-ChildRecoveryOutcome -ExitCode 4 -Code 'CHILD_RECOVERY_NOTHING_TO_COMMIT' -Detail "the worktree of branch $branch has no change to recover") }

    $findings = [System.Collections.Generic.List[string]]::new()
    foreach ($path in $list.Paths) {
        if ($list.Deleted -ccontains $path) { continue }
        $content = & $ReadText "$worktree/$path"
        foreach ($id in @(Find-ChildRecoveryPrivacyFinding -Content ([string] $content))) { $findings.Add("CHILD_RECOVERY_PRIVACY_FINDING: $path $id") }
    }
    if ($findings.Count -gt 0) { return (New-ChildRecoveryOutcome -ExitCode 3 -ErrorLine $findings.ToArray()) }

    $head = & $GitInvoker $worktree @('rev-parse', 'HEAD')
    $headSha = ([string] $head.Output).Trim()
    if ($head.ExitCode -ne 0 -or $headSha -notmatch '^[0-9a-f]{40}([0-9a-f]{24})?$') {
        return (New-ChildRecoveryOutcome -ExitCode 2 -Code 'CHILD_RECOVERY_WORKTREE_UNRESOLVED' -Detail 'the child worktree HEAD cannot be read')
    }
    $receipt = New-ChildRecoveryReceipt -IssueNumber $IssueNumber -Branch $branch -HeadSha $headSha -Path $list.Paths -AddPath $list.AddPaths -CreatedAt (& $Clock)
    $message = New-ChildRecoveryMessage -IssueNumber $IssueNumber -Branch $branch -HeadSha $headSha
    try {
        & $WriteText "$session/$($script:ChildRecoveryFolder)/recovery.issue-$IssueNumber.json" $receipt
        & $WriteText "$session/$($script:ChildRecoveryFolder)/recovery.issue-$IssueNumber.message.txt" $message
    } catch {
        return (New-ChildRecoveryOutcome -ExitCode 2 -Code 'CHILD_RECOVERY_WRITE_FAILED' -Detail 'the receipt or message file could not be written')
    }
    $commands = Format-ChildRecoveryCommand -WorktreeRoot $worktree -SessionRoot $session -IssueNumber $IssueNumber -Branch $branch -Path $list.AddPaths
    return (New-ChildRecoveryOutcome -ExitCode 0 -Output $commands)
}

Export-ModuleMember -Function `
    Get-ChildRecoveryRecord, `
    Get-ChildRecoveryPathList, `
    Find-ChildRecoveryPrivacyFinding, `
    New-ChildRecoveryReceipt, `
    New-ChildRecoveryMessage, `
    Format-ChildRecoveryCommand, `
    Invoke-ChildRecoveryPlan, `
    Get-ChildRecoveryHostTokenPatternId
