<#
.SYNOPSIS
    Records-only leg of the Claude and Codex preimplementation gates (issue #1296).

.DESCRIPTION
    Dot-sourced, guarded, by .claude/hooks/enforce-orchestration-preimplementation-gate.ps1 and
    .codex/hooks/enforce-orchestration-preimplementation-gate.ps1. Each gate calls
    Get-OrchestrationRecordsOnlyResult in its single-feature branch directly after the bookkeeping
    leg, so the leg can only turn a deny into an allow, and inserts its DenySuffix directly after
    the bookkeeping suffix. The leg admits a records-only change (path classes R1 to R5 of
    hook-records-only-context.ps1) in a worktree that holds no orchestration checkpoint.

    Applicability (decision DD-2): the leg is not applicable, with an empty suffix and no git
    process, when the gate's checkpoint read path is blank, when the checkpoint text reader returns
    text for it, or when the lexical prefilter fails. The prefilter passes for
      - a Write or Edit of artifacts/pr_body_<N>.receipt.json beneath the worktree root R (the
        Claude receipt sub-leg; the Codex gate passes no file path), or
      - a Bash command whose every segment is git [-C <R>] add or git [-C <R>] commit, whose named
        paths (add operands that are not options or '.', and commit operands after '--') all lie
        under a record root, and that names at least one path or is a pathless commit whose staged
        names all lie under a record root.
    The checkpoint is read after the checks that need only the call text, so a call outside the
    record roots adds no checkpoint read to the gate's own.

    Command forms (Get-EpicFanInAllowance): git [-C <absolute>] add [--] <operands>, and git
    [-C <absolute>] commit with only -m, --message, -F, --file, or --trailer, pathless or followed
    by -- <operands>. Any other form, for example -a, --all, --amend, -A, or '.', gives
    COMMAND_NOT_MODELLED. Entry sets (decision D-1296-9): a git add judges the expansion of its
    operands merged with the whole staged index; a path-limited git commit judges the expansion of
    its operands plus the staged entries under them; a pathless git commit judges the staged index.
    The expansion is one git ls-files -z -t --others --exclude-standard --modified --deleted read
    (decision DD-3); the staged index is one git diff --cached --name-status -z --no-renames read.
    The receipt sub-leg judges the refs/remotes/origin/main...HEAD name-status diff of R.

    Codes, appended as ' Records-only leg not applied: RECORDS_ONLY_<CODE>: <detail>':
    COMMAND_NOT_MODELLED, PATH_NOT_RECORD, EVIDENCE_NOT_APPEND, FOLDER_OPEN, FOLDER_UNRESOLVED,
    FOLDER_LIMIT, STAGED_INDEX_EMPTY, and STAGED_INDEX_UNREADABLE. A failed (non-zero, including
    the bounded runner's 124) or throwing staged-index, expansion, or diff read gives
    STAGED_INDEX_UNREADABLE; a failed or throwing ls-tree, listing, or checkpoint read gives
    FOLDER_UNRESOLVED.

.NOTES
    PowerShell 7+. Never throws. Every git call runs through Invoke-DocsOnlyGitExe (bounded) unless
    a test injects a reader. Call-time dependencies loaded by the gate: Get-OrchestrationGateBookkeepingWorktreeRoot
    (bookkeeping sibling), $script:CheckpointPaths (gate file), Split-OrchestrationCommandLine and
    ConvertTo-OrchestrationCommandToken (helpers file), Get-EpicFanInAllowance (hook-epic-fan-in.ps1),
    Invoke-DocsOnlyGitExe (hook-docs-only-diff.ps1), Get-CheckpointContent (epic-scope sibling), and the
    functions of the development-docs root module that the shared classifier reads. Byte-identical at .claude/hooks/,
    .codex/hooks/, and both bundle mirrors under extensions/drm-harness/resources/. This hook file
    starts no interpreter process. A policy-level control, not a security control.
#>

try { . (Join-Path $PSScriptRoot 'hook-records-only-context.ps1') } catch { Add-HookDependencyFailure -Name 'hook-records-only-context.ps1' -ErrorRecord $_ }

$script:RecordsOnlyReceiptPathPattern = '(^|/)artifacts/pr_body_[0-9]+\.receipt\.json$'
$script:RecordsOnlyReceiptExactPattern = '^artifacts/pr_body_[0-9]+\.receipt\.json$'
$script:RecordsOnlyCommandHint = 'use git add -- <record paths>, or git commit with only -m, --message, -F, --file, or --trailer, pathless or with -- <record paths>'

function Get-OrchestrationRecordsOnlyCheckpointText {
    <#
    .SYNOPSIS
        Return the text of a checkpoint through the gate's checkpoint read seam, or $null when it is absent.
    .DESCRIPTION
        Get-CheckpointContent (the epic-scope sibling) does the read and returns '' for an absent
        file. This adapter separates an absent file ($null, no checkpoint) from an existing empty
        file or a $null seam result (both '', which count as a checkpoint). A read error or a path
        that is not absolute throws, and the caller declines.
    .PARAMETER Path
        The absolute path of the checkpoint.
    .OUTPUTS
        System.String
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][string] $Path)

    $text = Get-CheckpointContent -Path $Path -ErrorAction Stop
    if (-not [string]::IsNullOrEmpty($text)) { return $text }
    if ($null -ne $text -and -not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    return ''
}

function Test-OrchestrationRecordsOnlyCheckpointPresent {
    <#
    .SYNOPSIS
        Return true when the checkpoint reader returns text for the path or throws.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][string] $Path, [Parameter(Mandatory)][scriptblock] $Reader)

    try { return ($null -ne (& $Reader $Path)) } catch { return $true }
}

function Get-OrchestrationRecordsOnlyNotApplied {
    <#
    .SYNOPSIS
        Return a declined result whose DenySuffix names the code and the detail.
    .OUTPUTS
        System.Management.Automation.PSCustomObject
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][string] $Code, [Parameter(Mandatory)][string] $Detail)

    return [pscustomobject]@{ Allowed = $false; DenySuffix = " Records-only leg not applied: RECORDS_ONLY_${Code}: $Detail" }
}

function ConvertTo-OrchestrationRecordsOnlyResult {
    <#
    .SYNOPSIS
        Convert a classifier decision (Allowed, Code, Detail) into a leg result.
    .OUTPUTS
        System.Management.Automation.PSCustomObject
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][pscustomobject] $Decision)

    if ($Decision.Allowed) { return [pscustomobject]@{ Allowed = $true; DenySuffix = '' } }
    return Get-OrchestrationRecordsOnlyNotApplied -Code $Decision.Code -Detail $Decision.Detail
}

function Test-OrchestrationRecordsOnlyRootOperand {
    <#
    .SYNOPSIS
        Return true for a plain operand that lies under, or names, a record root: an intake,
        active, completed, or research area of a known root, or below .claude/agent-memory/.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowNull()][AllowEmptyString()][string] $Path)

    if (-not (Test-RecordsOnlyPlainPath -Path $Path)) { return $false }
    $roots = @(@('potential', 'active', 'completed', 'research') | ForEach-Object { Get-DevelopmentDocsKnownRootPrefix -Area $_ }) + $script:RecordsOnlyMemoryRoot
    foreach ($root in $roots) {
        if ($Path.StartsWith($root, [System.StringComparison]::Ordinal) -or "$Path/" -ceq $root) {
            return ("$Path/" -cne $script:RecordsOnlyMemoryRoot)
        }
    }
    return $false
}

function Get-OrchestrationRecordsOnlyCommandShape {
    <#
    .SYNOPSIS
        Split a command into git add and git commit segments with their operands, or return $null.
    .DESCRIPTION
        Returns AddOperand, CommitOperand, Named (the named paths of the prefilter), HasAdd, and
        Pathless (a commit segment with no '--'). $null when the text is unbalanced or a segment is
        not git [-C <value>] add or commit.
    .OUTPUTS
        System.Management.Automation.PSCustomObject
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()][AllowEmptyString()][string] $Command)

    $split = Split-OrchestrationCommandLine -CommandText ([string]$Command)
    if (-not $split.Balanced -or @($split.Segments).Count -eq 0) { return $null }
    $shape = [pscustomobject]@{ AddOperand = [System.Collections.Generic.List[string]]::new(); CommitOperand = [System.Collections.Generic.List[string]]::new(); Named = [System.Collections.Generic.List[string]]::new(); HasAdd = $false; Pathless = $false }
    foreach ($segment in @($split.Segments)) {
        $words = [string[]]@(ConvertTo-OrchestrationCommandToken -Segment $segment.Trim())
        $index = if ($words.Count -ge 3 -and $words[1] -ceq '-C') { 3 } else { 1 }
        if ($words.Count -le $index -or $words[0] -cne 'git' -or @('add', 'commit') -cnotcontains $words[$index]) { return $null }
        $rest = @($words | Select-Object -Skip ($index + 1))
        if ($words[$index] -ceq 'add') {
            $shape.HasAdd = $true
            foreach ($word in $rest) {
                if ($word -ceq '--' -or $word.StartsWith('-', [System.StringComparison]::Ordinal) -or $word -ceq '.') { continue }
                $shape.AddOperand.Add($word); $shape.Named.Add($word)
            }
            continue
        }
        $separator = [array]::IndexOf([string[]]$rest, '--')
        if ($separator -lt 0) { $shape.Pathless = $true; continue }
        foreach ($word in @($rest | Select-Object -Skip ($separator + 1))) { $shape.CommitOperand.Add($word); $shape.Named.Add($word) }
    }
    return $shape
}

function Test-OrchestrationRecordsOnlyUnderOperand {
    <#
    .SYNOPSIS
        Return true when a path equals an operand or lies below it.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([string] $Path, [AllowEmptyCollection()][string[]] $Operand)

    foreach ($candidate in $Operand) {
        $trimmed = $candidate.TrimEnd('/')
        if ($Path -ceq $trimmed -or $Path.StartsWith("$trimmed/", [System.StringComparison]::Ordinal)) { return $true }
    }
    return $false
}

function Get-OrchestrationRecordsOnlyEntrySet {
    <#
    .SYNOPSIS
        Build the entry set of a command from its staged entries and its operand expansion
        (decision D-1296-9). Staged entries win over expansion entries for the same path.
    .OUTPUTS
        System.Object[]
    #>
    [CmdletBinding()]
    [OutputType([object[]])]
    param([pscustomobject] $Shape, [AllowEmptyCollection()][object[]] $Staged, [AllowEmptyCollection()][object[]] $Expansion)

    $byPath = [ordered]@{}
    $commitOperand = [string[]]$Shape.CommitOperand.ToArray()
    $addOperand = [string[]]$Shape.AddOperand.ToArray()
    foreach ($entry in @($Staged)) {
        $whole = $Shape.HasAdd -or $Shape.Pathless
        if ($whole -or (Test-OrchestrationRecordsOnlyUnderOperand -Path $entry.Path -Operand $commitOperand)) { $byPath[$entry.Path] = $entry }
    }
    foreach ($entry in @($Expansion)) {
        if ($byPath.Contains($entry.Path)) { continue }
        if ((Test-OrchestrationRecordsOnlyUnderOperand -Path $entry.Path -Operand $addOperand) -or (Test-OrchestrationRecordsOnlyUnderOperand -Path $entry.Path -Operand $commitOperand)) { $byPath[$entry.Path] = $entry }
    }
    return , @($byPath.Values)
}

function Get-OrchestrationRecordsOnlyRead {
    <#
    .SYNOPSIS
        Run one entry read through a reader and parse it; return Entries, or Failed with Detail.
    .OUTPUTS
        System.Management.Automation.PSCustomObject
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([scriptblock] $Reader, [object[]] $ArgumentList, [scriptblock] $Parser, [string] $Name)

    try {
        $result = & $Reader @ArgumentList
    } catch {
        return [pscustomobject]@{ Failed = $true; Entries = @(); Detail = "the $Name reader failed" }
    }
    if ($null -eq $result -or [int]$result.ExitCode -ne 0) { return [pscustomobject]@{ Failed = $true; Entries = @(); Detail = "the $Name read exited $(if ($null -ne $result) { $result.ExitCode } else { 'with no result' })" } }
    $entries = & $Parser ([string]$result.Output)
    if ($null -eq $entries) { return [pscustomobject]@{ Failed = $true; Entries = @(); Detail = "the $Name output is not NUL-terminated name and status data" } }
    return [pscustomobject]@{ Failed = $false; Entries = @($entries); Detail = '' }
}

function Get-OrchestrationRecordsOnlyResult {
    <#
    .SYNOPSIS
        Decide whether a call the gate would deny is a records-only change (issue #1296).
    .DESCRIPTION
        Applies the applicability rule, the prefilter, the command forms, and the entry sets of the
        file header. Returns Allowed and DenySuffix; never throws.
    .PARAMETER ToolInput
        The tool_input object; its file_path is used when FilePath is blank.
    .PARAMETER FilePath
        The Write or Edit file path; empty for a command.
    .PARAMETER Command
        The Bash command text; empty for a Write.
    .PARAMETER CheckpointPath
        The Path of the gate's checkpoint read, or empty when the checkpoint text was injected.
    .PARAMETER StagedIndexReader
        Called with R; returns ExitCode and the git diff --cached --name-status -z output.
    .PARAMETER GitInvoker
        Called with R and the git arguments; returns ExitCode and Output.
    .PARAMETER WorktreeListReader
        Called with R; returns ExitCode and the porcelain worktree listing.
    .PARAMETER CheckpointTextReader
        Called with a checkpoint path; returns its text, or $null when it is absent.
    .OUTPUTS
        System.Management.Automation.PSCustomObject
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [AllowNull()][object] $ToolInput,
        [AllowNull()][AllowEmptyString()][string] $FilePath,
        [AllowNull()][AllowEmptyString()][string] $Command,
        [AllowNull()][AllowEmptyString()][string] $CheckpointPath,
        [scriptblock] $StagedIndexReader = { param([string] $WorktreeRoot) Invoke-DocsOnlyGitExe -WorktreeRoot $WorktreeRoot -GitArgs @('diff', '--cached', '--name-status', '-z', '--no-renames') },
        [scriptblock] $GitInvoker = { param([string] $WorktreeRoot, [string[]] $GitArgs) Invoke-DocsOnlyGitExe -WorktreeRoot $WorktreeRoot -GitArgs $GitArgs },
        [scriptblock] $WorktreeListReader = { param([string] $WorktreeRoot) Invoke-DocsOnlyGitExe -WorktreeRoot $WorktreeRoot -GitArgs @('worktree', 'list', '--porcelain') },
        [scriptblock] $CheckpointTextReader = { param([string] $Path) Get-OrchestrationRecordsOnlyCheckpointText -Path $Path }
    )

    $declined = [pscustomobject]@{ Allowed = $false; DenySuffix = '' }
    try {
        if ([string]::IsNullOrWhiteSpace($FilePath) -and $null -ne $ToolInput -and $null -ne $ToolInput.PSObject.Properties['file_path']) { $FilePath = [string]$ToolInput.file_path }
        $root = Get-OrchestrationGateBookkeepingWorktreeRoot -CheckpointPath $CheckpointPath -CheckpointSuffix ([string]@($script:CheckpointPaths)[0])
        if ($null -eq $root) { return $declined }
        $parseNameStatus = { param([string] $Text) ConvertFrom-RecordsOnlyNameStatus -Text $Text }

        if (-not [string]::IsNullOrWhiteSpace($FilePath)) {
            $normalized = $FilePath -replace '\\', '/'
            if ($normalized -cnotmatch $script:RecordsOnlyReceiptPathPattern) { return $declined }
            $rootPrefix = ($root -replace '\\', '/').TrimEnd('/') + '/'
            $relative = if ($normalized.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { $normalized.Substring($rootPrefix.Length) } elseif ($normalized -match '^([A-Za-z]:/|/)') { '' } else { $normalized }
            if ($relative -cnotmatch $script:RecordsOnlyReceiptExactPattern) { return $declined }
            if (Test-OrchestrationRecordsOnlyCheckpointPresent -Path $CheckpointPath -Reader $CheckpointTextReader) { return $declined }
            $diff = Get-OrchestrationRecordsOnlyRead -Reader $GitInvoker -ArgumentList @($root, [string[]]@('diff', '--name-status', '-z', '--no-renames', 'refs/remotes/origin/main...HEAD')) -Parser $parseNameStatus -Name 'origin/main...HEAD diff'
            if ($diff.Failed) { return Get-OrchestrationRecordsOnlyNotApplied -Code 'STAGED_INDEX_UNREADABLE' -Detail "$($diff.Detail); run git fetch origin main, then retry" }
            return ConvertTo-OrchestrationRecordsOnlyResult -Decision (Get-RecordsOnlyFolderDecision -Entry $diff.Entries -WorktreeRoot $root -GitInvoker $GitInvoker -WorktreeListReader $WorktreeListReader -CheckpointTextReader $CheckpointTextReader)
        }

        if ([string]::IsNullOrWhiteSpace($Command) -or $Command.TrimStart().StartsWith('*** Begin Patch', [System.StringComparison]::Ordinal)) { return $declined }
        $shape = Get-OrchestrationRecordsOnlyCommandShape -Command $Command
        if ($null -eq $shape) { return $declined }
        if (@($shape.Named | Where-Object { -not (Test-OrchestrationRecordsOnlyRootOperand -Path $_) }).Count -gt 0) { return $declined }
        if ($shape.Named.Count -eq 0 -and ($shape.HasAdd -or -not $shape.Pathless)) { return $declined }
        if (Test-OrchestrationRecordsOnlyCheckpointPresent -Path $CheckpointPath -Reader $CheckpointTextReader) { return $declined }
        if ($shape.Named.Count -eq 0) {
            $names = Get-OrchestrationGateStagedIndex -WorktreeRoot $root
            if ($null -eq $names -or [int]$names.ExitCode -ne 0) { return $declined }
            if (@(([string]$names.Output).Split([char]0) | Where-Object { $_ -and -not (Test-OrchestrationRecordsOnlyRootOperand -Path $_) }).Count -gt 0) { return $declined }
        }
        $staged = Get-OrchestrationRecordsOnlyRead -Reader $StagedIndexReader -ArgumentList @($root) -Parser $parseNameStatus -Name 'staged index'
        if ($staged.Failed) { return Get-OrchestrationRecordsOnlyNotApplied -Code 'STAGED_INDEX_UNREADABLE' -Detail $staged.Detail }
        if ($shape.Named.Count -eq 0 -and $staged.Entries.Count -eq 0) { return Get-OrchestrationRecordsOnlyNotApplied -Code 'STAGED_INDEX_EMPTY' -Detail 'the staged index lists no path' }

        $stagedNames = ((@($staged.Entries | ForEach-Object { $_.Path }) | ForEach-Object { "$_$([char]0)" }) -join '')
        $nameReader = { [pscustomobject]@{ ExitCode = 0; Output = $stagedNames } }.GetNewClosure()
        $predicate = { param([string] $Path) Test-OrchestrationRecordsOnlyRootOperand -Path $Path }
        $allowance = Get-EpicFanInAllowance -Scope ([pscustomobject]@{ Checkpoint = $null; WorktreeRoot = $root }) -Command $Command -StagedIndexReader $nameReader -PathPredicate $predicate -OperandPredicate $predicate
        if (-not $allowance.Allowed) { return Get-OrchestrationRecordsOnlyNotApplied -Code 'COMMAND_NOT_MODELLED' -Detail $script:RecordsOnlyCommandHint }

        $expansion = [pscustomobject]@{ Failed = $false; Entries = @(); Detail = '' }
        $operands = [string[]]@($shape.AddOperand) + [string[]]@($shape.CommitOperand)
        if ($operands.Count -gt 0) {
            $listArgs = [string[]](@('ls-files', '-z', '-t', '--others', '--exclude-standard', '--modified', '--deleted', '--') + $operands)
            $expansion = Get-OrchestrationRecordsOnlyRead -Reader $GitInvoker -ArgumentList @($root, $listArgs) -Parser { param([string] $Text) ConvertFrom-RecordsOnlyTaggedFileList -Text $Text } -Name 'operand expansion'
            if ($expansion.Failed) { return Get-OrchestrationRecordsOnlyNotApplied -Code 'STAGED_INDEX_UNREADABLE' -Detail $expansion.Detail }
        }
        $entries = Get-OrchestrationRecordsOnlyEntrySet -Shape $shape -Staged $staged.Entries -Expansion $expansion.Entries
        if ($entries.Count -eq 0) { return Get-OrchestrationRecordsOnlyNotApplied -Code 'STAGED_INDEX_EMPTY' -Detail 'the operand expansion and the staged index list no path' }
        return ConvertTo-OrchestrationRecordsOnlyResult -Decision (Get-RecordsOnlyFolderDecision -Entry $entries -WorktreeRoot $root -GitInvoker $GitInvoker -WorktreeListReader $WorktreeListReader -CheckpointTextReader $CheckpointTextReader)
    } catch {
        Write-Debug "PREIMPL_RECORDS_ONLY_LEG_ERROR: $($_.Exception.Message)"
        return $declined
    }
}
