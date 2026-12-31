<#
.SYNOPSIS
    Child recovery leg of the preimplementation gate's epic-scope decision (issue #1274).

.DESCRIPTION
    Dot-sourced by enforce-orchestration-preimplementation-gate-epic-scope.ps1 after
    hook-epic-bound-child.ps1. Get-OrchestrationEpicScopeDecision calls
    Get-OrchestrationChildRecoveryResult only for a Bash command leg whose verdict is target-mixed
    and that the bound-child step-aside did not admit. The leg admits exactly the add and commit
    that Invoke-ChildWorktreeRecovery.ps1 printed for a recorded epic child:

    - RL-1: BC-1, BC-2, and BC-5 without the prompt-issue conjunct hold for W
      (Get-OrchestrationBoundChildCandidate); otherwise the leg is NotApplicable and the deny text
      is unchanged.
    - RL-2 to RL-4: the receipt artifacts/orchestration/recovery/recovery.issue-<N>.json at the
      session root parses, has schema_version 1, issue N, branch equal to W's HEAD branch, scan
      result clean, a matching paths_sha256, an add_paths array of non-empty, duplicate-free
      members of paths, a created_at no later than the clock and no older than
      $script:ChildRecoveryReceiptMaxAgeMinutes, and a worktree_head_sha equal to W's HEAD.
    - RL-5 to RL-8: the command is one segment: git -C <W> add -- <the receipt add_paths> (with an
      empty add_paths every add is denied), or git -C <W> commit -F <session root>/<message_file>
      (or --file) with no other option and no pathspec, and W's staged index equals the receipt
      paths; with an empty add_paths the commit is admitted on that binding alone.
    - RL-9: any caller may use the leg; the receipt is the control.

    A failure of RL-2 to RL-8 returns Denied with a CHILD_RECOVERY_<CODE>, which the epic-scope
    decision appends to today's deny text as " Child recovery leg not applied: <CODE>: <detail>".

    Limits: this leg is a policy-level control, not a security control. Any writer of
    artifacts/orchestration/ can author a receipt; the receipt binds the commit to a HEAD, a path
    list, a staged index, and a freshness window, not to its author.

.NOTES
    PowerShell 7+. Defines functions only and holds no read primitive: the receipt is read through
    Get-CheckpointContent with an absolute path, the staged index through
    Get-OrchestrationGateStagedIndex, and HEAD through Invoke-DocsOnlyGitExe. Call-time
    dependencies are loaded by the gate and the epic-scope file. Claude only. Mirrored
    byte-identically under extensions/drm-harness/resources/claude-customizations/.
#>

# The receipt freshness window, in minutes (RL-3). Not configurable.
$script:ChildRecoveryReceiptMaxAgeMinutes = 60

function Get-OrchestrationChildRecoveryHeadSha {
    <#
    .SYNOPSIS
        HEAD seam: the commit SHA checked out in a worktree, or '' when it cannot be read.
    .PARAMETER WorktreeRoot
        The child worktree root.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)] [string] $WorktreeRoot)

    $result = Invoke-DocsOnlyGitExe -WorktreeRoot $WorktreeRoot -GitArgs @('rev-parse', 'HEAD')
    if ($result.ExitCode -ne 0) { return '' }
    return ([string] $result.Output).Trim()
}

function Get-OrchestrationChildRecoveryUtcNow {
    <#
    .SYNOPSIS
        Clock seam: the current UTC time.
    #>
    [CmdletBinding()]
    [OutputType([datetime])]
    param()

    return [DateTime]::UtcNow
}

function ConvertTo-OrchestrationChildRecoveryUtc {
    # Pure: a created_at value (string or DateTime) as a UTC DateTime, or $null when unparseable.
    [CmdletBinding()]
    [OutputType([object])]
    param([AllowNull()] [object] $Value)

    if ($Value -is [datetime]) { return $Value.ToUniversalTime() }
    if ($Value -is [System.DateTimeOffset]) { return $Value.UtcDateTime }
    $parsed = [System.DateTimeOffset]::MinValue
    $styles = [System.Globalization.DateTimeStyles]::AssumeUniversal
    if ($Value -is [string] -and [System.DateTimeOffset]::TryParse($Value, [System.Globalization.CultureInfo]::InvariantCulture, $styles, [ref] $parsed)) {
        return $parsed.UtcDateTime
    }
    return $null
}

function Get-OrchestrationChildRecoveryPathHash {
    # Pure: the lowercase hex SHA-256 of the paths joined by a line feed, UTF-8, no trailing newline.
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)] [AllowEmptyCollection()] [string[]] $Path)

    $bytes = [System.Text.UTF8Encoding]::new($false).GetBytes(($Path -join "`n"))
    return [System.Convert]::ToHexString([System.Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()
}

function Test-OrchestrationChildRecoveryPathSet {
    # Pure: true when the operands equal the receipt paths as a set (ordinal, no duplicates).
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowEmptyCollection()] [string[]] $Operand = @(), [AllowEmptyCollection()] [string[]] $Expected = @())

    $set = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
    foreach ($item in $Operand) { if (-not $set.Add($item)) { return $false } }
    if ($set.Count -ne $Expected.Count) { return $false }
    foreach ($item in $Expected) { if (-not $set.Contains($item)) { return $false } }
    return $true
}

function Test-OrchestrationChildRecoveryAddPathList {
    # Pure: true when the receipt add_paths is an array of non-empty strings, each in paths, with no duplicate (RL-2).
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)] [object] $Receipt, [Parameter(Mandatory)] [AllowEmptyCollection()] [string[]] $Path)

    $property = $Receipt.PSObject.Properties['add_paths']
    if ($null -eq $property -or $property.Value -isnot [System.Array]) { return $false }
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
    foreach ($item in $property.Value) {
        if ($item -isnot [string] -or [string]::IsNullOrEmpty($item) -or $Path -cnotcontains $item -or -not $seen.Add($item)) { return $false }
    }
    return $true
}

function Get-OrchestrationChildRecoveryFailure {
    # Pure: one leg failure record; Receipt is always $null on a failure.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)] [string] $Code, [Parameter(Mandatory)] [string] $Detail)

    return [pscustomobject]@{ Code = $Code; Detail = $Detail; Receipt = $null }
}

function Read-OrchestrationChildRecoveryReceipt {
    <#
    .SYNOPSIS
        Reads and validates the receipt for one issue (RL-2, RL-3); returns Code, Detail, Receipt.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)] [string] $SessionRoot, [Parameter(Mandatory)] [long] $Issue, [Parameter(Mandatory)] [string] $Branch)

    $relative = "artifacts/orchestration/recovery/recovery.issue-$Issue.json"
    $text = [string] (Get-CheckpointContent -Path ((ConvertTo-HookTargetWorktreeNormalizedPath -Path $SessionRoot) + '/' + $relative))
    if ([string]::IsNullOrWhiteSpace($text)) { return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_RECEIPT_MISSING' -Detail "no receipt $relative at the session root") }
    try { $receipt = ConvertFrom-Json -InputObject $text -ErrorAction Stop } catch { $receipt = $null }
    $paths = @(Get-OrchestrationBoundChildValue -InputObject $receipt -Name 'paths')
    $valid = $receipt -is [System.Management.Automation.PSCustomObject] -and
    [string] (Get-OrchestrationBoundChildValue -InputObject $receipt -Name 'schema_version') -ceq '1' -and
    [string] (Get-OrchestrationBoundChildValue -InputObject $receipt -Name 'issue') -ceq [string] $Issue -and
    $paths.Count -gt 0 -and @($paths | Where-Object { $_ -isnot [string] -or [string]::IsNullOrEmpty($_) }).Count -eq 0 -and
    -not [string]::IsNullOrEmpty([string] (Get-OrchestrationBoundChildValue -InputObject $receipt -Name 'message_file'))
    if (-not $valid) { return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_RECEIPT_INVALID' -Detail "$relative is not a schema_version 1 receipt for issue $Issue") }
    if (-not (Test-OrchestrationChildRecoveryAddPathList -Receipt $receipt -Path ([string[]] $paths))) {
        return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_RECEIPT_INVALID' -Detail 'add_paths is not a duplicate-free array of receipt paths')
    }
    if ([string] (Get-OrchestrationBoundChildValue -InputObject $receipt -Name 'branch') -cne $Branch) {
        return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_BRANCH_MISMATCH' -Detail "the receipt branch is not the worktree branch '$Branch'")
    }
    if ([string] (Get-OrchestrationBoundChildValue -InputObject (Get-OrchestrationBoundChildValue -InputObject $receipt -Name 'scan') -Name 'result') -cne 'clean') {
        return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_SCAN_NOT_CLEAN' -Detail 'the receipt privacy scan result is not clean')
    }
    if ([string] (Get-OrchestrationBoundChildValue -InputObject $receipt -Name 'paths_sha256') -cne (Get-OrchestrationChildRecoveryPathHash -Path ([string[]] $paths))) {
        return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_PATH_HASH_MISMATCH' -Detail 'paths_sha256 does not match the receipt paths')
    }
    $created = ConvertTo-OrchestrationChildRecoveryUtc -Value (Get-OrchestrationBoundChildValue -InputObject $receipt -Name 'created_at')
    if ($null -eq $created) { return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_RECEIPT_INVALID' -Detail 'created_at is not a date-time') }
    $now = Get-OrchestrationChildRecoveryUtcNow
    if ($created -gt $now) { return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_RECEIPT_FUTURE' -Detail 'created_at is later than the clock') }
    if (($now - $created).TotalMinutes -gt $script:ChildRecoveryReceiptMaxAgeMinutes) {
        return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_RECEIPT_STALE' -Detail "the receipt is older than $($script:ChildRecoveryReceiptMaxAgeMinutes) minutes")
    }
    return [pscustomobject]@{ Code = $null; Detail = $null; Receipt = $receipt }
}

function Get-OrchestrationChildRecoveryShapeFailure {
    <#
    .SYNOPSIS
        Checks the single add or commit segment against the receipt (RL-5 to RL-8); returns Code and Detail, or $null.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory)] [string] $Command,
        [Parameter(Mandatory)] [string] $SessionRoot,
        [Parameter(Mandatory)] [string] $WorktreeRoot,
        [Parameter(Mandatory)] [object] $Receipt
    )

    $shape = 'CHILD_RECOVERY_COMMAND_SHAPE'
    $records = @(Read-CommandLineSegment -CommandText $Command)
    if ($records.Count -ne 1 -or [string] $records[0].Delimiter -ne '' -or $records[0].Unbalanced -or $records[0].HasLiveSubstitution) {
        return (Get-OrchestrationChildRecoveryFailure -Code $shape -Detail 'the command is not exactly one segment')
    }
    $tokens = [string[]] @($records[0].Tokens)
    $literal = @($tokens | Where-Object { -not (Test-CommandLineTokenLiteral -Token $_) }).Count -eq 0
    $root = ConvertTo-HookTargetWorktreeNormalizedPath -Path $WorktreeRoot
    if (-not $literal -or $tokens.Count -lt 4 -or $tokens[0] -cne 'git' -or $tokens[1] -cne '-C' -or $tokens[2].Contains('\') -or
        -not [string]::Equals((ConvertTo-HookTargetWorktreeNormalizedPath -Path $tokens[2]), $root, [System.StringComparison]::OrdinalIgnoreCase)) {
        return (Get-OrchestrationChildRecoveryFailure -Code $shape -Detail 'the command is not git -C <worktree> add or commit')
    }
    $paths = [string[]] @($Receipt.paths)
    $rest = [string[]] @($tokens | Select-Object -Skip 4)
    if ($tokens[3] -ceq 'add') {
        if ($rest.Count -lt 2 -or $rest[0] -cne '--') { return (Get-OrchestrationChildRecoveryFailure -Code $shape -Detail 'git add takes only -- and the receipt add_paths') }
        # RL-6: the add operands equal add_paths; an empty add_paths admits no add.
        if (-not (Test-OrchestrationChildRecoveryPathSet -Operand ([string[]] @($rest | Select-Object -Skip 1)) -Expected ([string[]] @($Receipt.add_paths)))) {
            return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_PATHS_MISMATCH' -Detail 'the git add operands are not the receipt add_paths')
        }
        return $null
    }
    if ($tokens[3] -cne 'commit') { return (Get-OrchestrationChildRecoveryFailure -Code $shape -Detail 'the subcommand is not add or commit') }
    $file = $null
    if ($rest.Count -eq 2 -and ($rest[0] -ceq '-F' -or $rest[0] -ceq '--file')) { $file = $rest[1] }
    elseif ($rest.Count -eq 1 -and $rest[0].StartsWith('--file=', [System.StringComparison]::Ordinal)) { $file = $rest[0].Substring(7) }
    if ([string]::IsNullOrEmpty($file)) { return (Get-OrchestrationChildRecoveryFailure -Code $shape -Detail 'git commit takes only -F or --file and no pathspec') }
    $expected = (ConvertTo-HookTargetWorktreeNormalizedPath -Path $SessionRoot) + '/' + [string] $Receipt.message_file
    if ($file.Contains('\') -or -not [string]::Equals((ConvertTo-HookTargetWorktreeNormalizedPath -Path $file), $expected, [System.StringComparison]::OrdinalIgnoreCase)) {
        return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_MESSAGE_FILE_MISMATCH' -Detail 'the commit message file is not the receipt message_file at the session root')
    }
    $index = Get-OrchestrationGateStagedIndex -WorktreeRoot $WorktreeRoot
    $staged = [string[]] @(if ($index.ExitCode -eq 0) { ([string] $index.Output).Split([char] 0, [System.StringSplitOptions]::RemoveEmptyEntries) })
    if ($index.ExitCode -ne 0 -or -not (Test-OrchestrationChildRecoveryPathSet -Operand $staged -Expected $paths)) {
        return (Get-OrchestrationChildRecoveryFailure -Code 'CHILD_RECOVERY_INDEX_MISMATCH' -Detail 'the staged index is not the receipt paths')
    }
    return $null
}

function Get-OrchestrationChildRecoveryResult {
    <#
    .SYNOPSIS
        Decides the child recovery leg for a target-mixed Bash command (RL-1 to RL-10).
    .DESCRIPTION
        Returns Status (Allowed, Denied, or NotApplicable), Code, and Detail.
    .PARAMETER Command
        The Bash command line.
    .PARAMETER SessionRoot
        The hook process location.
    .PARAMETER TargetResult
        The per-segment target result.
    .PARAMETER SessionScope
        The epic scope of the session root.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory)] [AllowEmptyString()] [string] $Command,
        [Parameter(Mandatory)] [string] $SessionRoot,
        [Parameter(Mandatory)] [AllowNull()] [object] $TargetResult,
        [Parameter(Mandatory)] [AllowNull()] [object] $SessionScope
    )

    $notApplicable = [pscustomobject]@{ Status = 'NotApplicable'; Code = $null; Detail = $null }
    if ([string]::IsNullOrWhiteSpace($Command)) { return $notApplicable }
    $candidate = Get-OrchestrationBoundChildCandidate -SessionRoot $SessionRoot -TargetResult $TargetResult -SessionScope $SessionScope
    if ($null -ne $candidate.Failure -or $null -eq $candidate.Issue) { return $notApplicable }
    $read = Read-OrchestrationChildRecoveryReceipt -SessionRoot $SessionRoot -Issue $candidate.Issue -Branch $candidate.Branch
    $failure = if ($null -ne $read.Code) { [pscustomobject]@{ Code = $read.Code; Detail = $read.Detail } } else { $null }
    if ($null -eq $failure -and (Get-OrchestrationChildRecoveryHeadSha -WorktreeRoot $candidate.WorktreeRoot) -cne [string] $read.Receipt.worktree_head_sha) {
        $failure = [pscustomobject]@{ Code = 'CHILD_RECOVERY_HEAD_MOVED'; Detail = 'the worktree HEAD is not the receipt worktree_head_sha' }
    }
    if ($null -eq $failure) {
        $failure = Get-OrchestrationChildRecoveryShapeFailure -Command $Command -SessionRoot $SessionRoot -WorktreeRoot $candidate.WorktreeRoot -Receipt $read.Receipt
    }
    if ($null -ne $failure) { return [pscustomobject]@{ Status = 'Denied'; Code = $failure.Code; Detail = $failure.Detail } }
    return [pscustomobject]@{ Status = 'Allowed'; Code = $null; Detail = $null }
}
