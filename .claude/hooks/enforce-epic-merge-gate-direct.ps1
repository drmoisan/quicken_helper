<#
.SYNOPSIS
    Direct-merge leg of the epic merge gate under epic fast mode (issue #1246).

.DESCRIPTION
    Dot-sourced by enforce-epic-merge-gate.ps1 in both runtimes; this file is byte-identical in the
    Claude and Codex hook folders. Get-EpicMergeGateDirectMergeDecision returns Applies, Allowed, and
    Reason. Applies is $false, and the gate continues exactly as before, unless the command holds a
    git merge or git pull invocation, or a git push whose destination is main (including --all and
    --mirror), and the stages below reach a decision.

    Stage order (decision DEC-2): T target, X main push, A source allowlist, F fast mode, S shape,
    O operand, M merge state, P pushed head, C child checkpoint, R review, L1 record, L2 binding, and
    L3 evidence. The first failing stage denies with its literal reason and never falls through.

    Seams (decision DEC-20): the checkpoint texts arrive through the -ReadEpicCheckpointText and
    -ReadChildCheckpointText scriptblocks, the session root through -GetSessionRoot, and every git
    call goes through Invoke-DocsOnlyGitExe: at most one worktree listing, one rev-parse for stage M,
    one rev-parse for stage P, two calls for stage R, and one cat-file for stage L3. The leg makes no
    gh call and never fetches. An unexpected error, including a reader throw, denies (fail closed).

    Call-time dependencies loaded by the gate: Get-CommandLineInvocation and
    Read-CommandLineInvocationSegment (hook-command-invocation), Invoke-DocsOnlyGitExe (hook-docs-only-
    diff), the review guard functions (issue #1097), and the child CI functions (issue #1233).
#>

$script:EpicMergeGateDirectPrefix = 'EPIC_MERGE_GATE_BLOCKED: EPIC_FAST_MERGE_NOT_VERIFIED: '
$script:EpicMergeGateDirectMessageFlags = @('-m', '--message', '-F', '--file')
$script:EpicMergeGateDirectValueFlags = @('-m', '--message', '-F', '--file', '-s', '--strategy', '-X', '--strategy-option')
$script:EpicMergeGateDirectControlFlags = @('--abort', '--quit', '--continue')

function ConvertTo-EpicMergeGateDirectPath {
    <#
    .SYNOPSIS
        Normalize a worktree path: forward slashes, dot segments resolved, no trailing slash (pure).
    .PARAMETER Path
        The path text.
    .OUTPUTS
        System.String or $null
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][AllowEmptyString()][string] $Path)

    if ([string]::IsNullOrWhiteSpace($Path)) { return $null }
    $text = $Path.Replace([char]92, '/')
    $rooted = $text.StartsWith('/')
    $parts = [System.Collections.Generic.List[string]]::new()
    foreach ($segment in $text.Split('/')) {
        if ($segment.Length -eq 0 -or $segment -ceq '.') { continue }
        if ($segment -ceq '..') {
            if ($parts.Count -gt 0) { $parts.RemoveAt($parts.Count - 1) }
            continue
        }
        $parts.Add($segment)
    }
    $joined = $parts -join '/'
    if ($rooted) { return '/' + $joined }
    return $joined
}

function ConvertFrom-EpicMergeGateDirectPorcelain {
    <#
    .SYNOPSIS
        Parse git worktree list --porcelain text into live entries with Root and Branch (pure).
    .DESCRIPTION
        An entry marked prunable is dropped. Branch is the name after refs/heads/, or $null for a
        detached HEAD. Roots are normalized with ConvertTo-EpicMergeGateDirectPath.
    .PARAMETER Text
        The porcelain listing text.
    .OUTPUTS
        System.Management.Automation.PSCustomObject[]
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject[]])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    $entries = [System.Collections.Generic.List[pscustomobject]]::new()
    $current = $null
    foreach ($rawLine in (([string]$Text) -split "`n")) {
        $line = $rawLine.TrimEnd("`r")
        if ($line.StartsWith('worktree ', [System.StringComparison]::Ordinal)) {
            if ($null -ne $current -and -not $current.Prunable) { $entries.Add($current) }
            $current = [pscustomobject]@{ Root = (ConvertTo-EpicMergeGateDirectPath -Path $line.Substring(9)); Branch = $null; Prunable = $false }
            continue
        }
        if ($null -eq $current) { continue }
        if ($line.StartsWith('branch refs/heads/', [System.StringComparison]::Ordinal)) { $current.Branch = $line.Substring(18); continue }
        if ($line -ceq 'prunable' -or $line.StartsWith('prunable ', [System.StringComparison]::Ordinal)) { $current.Prunable = $true }
    }
    if ($null -ne $current -and -not $current.Prunable) { $entries.Add($current) }
    return [pscustomobject[]]$entries.ToArray()
}

function ConvertFrom-EpicMergeGateDirectJson {
    <#
    .SYNOPSIS
        Parse checkpoint text into a JSON object, or $null when it is absent or not an object (pure).
    .PARAMETER Text
        The checkpoint text.
    .OUTPUTS
        System.Management.Automation.PSCustomObject or $null
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()] $Text)

    if ($Text -isnot [string] -or [string]::IsNullOrWhiteSpace($Text)) { return $null }
    try {
        $value = ConvertFrom-Json -InputObject $Text -ErrorAction Stop
    }
    catch {
        # Text that is not JSON is not a checkpoint; the caller decides on $null.
        return $null
    }
    if ($value -isnot [System.Management.Automation.PSCustomObject]) { return $null }
    return $value
}

function Get-EpicMergeGateDirectGitWord {
    <#
    .SYNOPSIS
        Return every git invocation of one subcommand in the command text (pure).
    .PARAMETER CommandText
        The command text.
    .PARAMETER Subcommand
        The git subcommand.
    .OUTPUTS
        System.Management.Automation.PSCustomObject[]
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject[]])]
    param([Parameter(Mandatory)][AllowEmptyString()][string] $CommandText, [Parameter(Mandatory)][string] $Subcommand)

    return [pscustomobject[]]@(Get-CommandLineInvocation -CommandText $CommandText -CommandWord 'git' -SubcommandPath @($Subcommand))
}

function Get-EpicMergeGateDirectArgument {
    <#
    .SYNOPSIS
        Return the tokens after the subcommand of a Structural match (pure).
    .PARAMETER Match
        The invocation match.
    .OUTPUTS
        System.String[]
    #>
    [CmdletBinding()]
    [OutputType([string[]])]
    param([Parameter(Mandatory)][pscustomobject] $Match)

    $tokens = [string[]]@($Match.Segment.Tokens)
    if ($Match.OperandIndex -lt 0 -or $Match.OperandIndex -ge $tokens.Count) { return [string[]]@() }
    return [string[]]$tokens[$Match.OperandIndex..($tokens.Count - 1)]
}

function Test-EpicMergeGateDirectMainPush {
    <#
    .SYNOPSIS
        True when a Structural git push match pushes to main, or carries --all or --mirror (pure).
    .PARAMETER Match
        The git push match.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][pscustomobject] $Match)

    if ($Match.Status -cne 'Structural') { return $false }
    $arguments = @(Get-EpicMergeGateDirectArgument -Match $Match)
    if ($arguments -ccontains '--all' -or $arguments -ccontains '--mirror') { return $true }
    $positional = @($arguments | Where-Object { -not $_.StartsWith('-') })
    for ($index = 1; $index -lt $positional.Count; $index++) {
        $refspec = $positional[$index].TrimStart('+')
        $destination = if ($refspec.Contains(':')) { $refspec.Substring($refspec.LastIndexOf(':') + 1) } else { $refspec }
        if ($destination -ceq 'main' -or $destination -ceq 'refs/heads/main') { return $true }
    }
    return $false
}

function Get-EpicMergeGateDirectTargetRoot {
    <#
    .SYNOPSIS
        Return the normalized target root of a match, or $null when it cannot be read (pure).
    .DESCRIPTION
        An Indeterminate match, and a -C value that is not literal, cannot be read. A literal -C value
        is used when absolute and joined to the session root when relative; without -C the target is
        the session root.
    .PARAMETER Match
        The invocation match.
    .PARAMETER SessionRoot
        The normalized session root.
    .OUTPUTS
        System.String or $null
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][pscustomobject] $Match, [AllowNull()][AllowEmptyString()][string] $SessionRoot)

    if ($Match.Status -cne 'Structural') { return $null }
    $root = $SessionRoot
    foreach ($option in @($Match.GlobalOptions | Where-Object { $_.Name -ceq '-C' })) {
        $value = [string]$option.Value
        if ([string]::IsNullOrEmpty($value) -or -not (Test-CommandLineTokenLiteral -Token $value)) { return $null }
        $absolute = $value.StartsWith('/') -or $value.StartsWith([string][char]92) -or $value -match '\A[A-Za-z]:'
        $root = if ($absolute) { $value } else { "$root/$value" }
    }
    return ConvertTo-EpicMergeGateDirectPath -Path $root
}

function Get-EpicMergeGateDirectEpicCheckpoint {
    <#
    .SYNOPSIS
        Return the one epic checkpoint whose integration_branch equals a branch, or $null.
    .DESCRIPTION
        Reads the epic checkpoint beneath every live listed worktree. A checkpoint counts when it parses
        as a JSON object with route_id exactly epic and integration_branch equal to Branch (ordinal).
        No match, or more than one, returns $null.
    .PARAMETER Entries
        The live worktree entries.
    .PARAMETER Branch
        The target HEAD branch.
    .PARAMETER ReadEpicCheckpointText
        The epic checkpoint reader.
    .OUTPUTS
        System.Management.Automation.PSCustomObject or $null
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [AllowEmptyCollection()][pscustomobject[]] $Entries,
        [AllowNull()][AllowEmptyString()][string] $Branch,
        [Parameter(Mandatory)][scriptblock] $ReadEpicCheckpointText
    )

    if ([string]::IsNullOrEmpty($Branch)) { return $null }
    $found = [System.Collections.Generic.List[pscustomobject]]::new()
    foreach ($entry in @($Entries)) {
        $checkpoint = ConvertFrom-EpicMergeGateDirectJson -Text (& $ReadEpicCheckpointText $entry.Root)
        if ($null -eq $checkpoint) { continue }
        $routeId = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $checkpoint -Name 'route_id'
        $integration = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $checkpoint -Name 'integration_branch'
        if ($routeId -is [string] -and $routeId -ceq 'epic' -and $integration -is [string] -and $integration -ceq $Branch) { $found.Add($checkpoint) }
    }
    if ($found.Count -ne 1) { return $null }
    return $found[0]
}

function Test-EpicMergeGateDirectFastMode {
    <#
    .SYNOPSIS
        The epic fast predicate FM: fast_mode the JSON boolean true and child_ci exactly integration_only (pure).
    .PARAMETER Checkpoint
        The parsed epic checkpoint.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowNull()] $Checkpoint)

    $fastMode = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $Checkpoint -Name 'fast_mode'
    if (-not ($fastMode -is [bool] -and $fastMode)) { return $false }
    $childCi = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $Checkpoint -Name 'child_ci'
    return ($childCi -is [string] -and $childCi -ceq 'integration_only')
}

function Get-EpicMergeGateDirectMergeOperand {
    <#
    .SYNOPSIS
        Return the source operands of a merge or pull argument list, skipping options (pure).
    .PARAMETER Argument
        The tokens after the subcommand.
    .OUTPUTS
        System.String[]
    #>
    [CmdletBinding()]
    [OutputType([string[]])]
    param([AllowEmptyCollection()][string[]] $Argument)

    $operands = [System.Collections.Generic.List[string]]::new()
    for ($index = 0; $index -lt $Argument.Count; $index++) {
        $token = $Argument[$index]
        if ($script:EpicMergeGateDirectValueFlags -ccontains $token) { $index++; continue }
        if ($token.StartsWith('-')) { continue }
        $operands.Add($token)
    }
    return [string[]]$operands.ToArray()
}

function Test-EpicMergeGateDirectAllowlisted {
    <#
    .SYNOPSIS
        Stage A: true when one merge or pull invocation is an allowlisted source (pure; DEC-5).
    .PARAMETER Match
        The merge or pull match.
    .PARAMETER Subcommand
        merge or pull.
    .PARAMETER Branch
        The own integration branch.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][pscustomobject] $Match, [Parameter(Mandatory)][string] $Subcommand, [Parameter(Mandatory)][string] $Branch)

    if ($Match.Status -cne 'Structural') { return $false }
    $arguments = [string[]]@(Get-EpicMergeGateDirectArgument -Match $Match)
    $pattern = $script:EpicMergeGateChildCiIntegrationBranchPattern
    $operands = @(Get-EpicMergeGateDirectMergeOperand -Argument $arguments)
    if ($Subcommand -ceq 'merge') {
        if ($arguments.Count -eq 1 -and $script:EpicMergeGateDirectControlFlags -ccontains $arguments[0]) { return $true }
        if ($operands.Count -eq 0) { return $true }
        if ($operands.Count -ne 1) { return $false }
        $source = $operands[0]
        if ($source -ceq 'main' -or $source -ceq 'origin/main' -or $source -ceq "origin/$Branch") { return $true }
        return ($source.StartsWith('origin/', [System.StringComparison]::Ordinal) -and $source.Substring(7) -cmatch $pattern)
    }
    if ($operands.Count -eq 0) { return $true }
    if ($operands.Count -ne 2 -or $operands[0] -cne 'origin') { return $false }
    $source = $operands[1]
    return ($source -ceq 'main' -or $source -ceq $Branch -or $source -cmatch $pattern)
}

function Get-EpicMergeGateDirectShapeOperand {
    <#
    .SYNOPSIS
        Stage S: return the single operand of the canonical merge shape, or $null (pure).
    .DESCRIPTION
        The whole command must be one structural segment git [-C <path>] merge --no-ff [--no-edit]
        [-m <literal> | --message <literal> | -F <path> | --file <path>] <operand>, with git as the first
        token, --no-ff exactly once, and exactly one operand.
    .PARAMETER CommandText
        The command text.
    .PARAMETER Match
        The single merge match.
    .OUTPUTS
        System.String or $null
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][AllowEmptyString()][string] $CommandText, [Parameter(Mandatory)][pscustomobject] $Match)

    if (@(Read-CommandLineInvocationSegment -CommandText $CommandText).Count -ne 1) { return $null }
    if ($Match.Status -cne 'Structural' -or $Match.Segment.Origin -cne 'TopLevel') { return $null }
    $tokens = [string[]]@($Match.Segment.Tokens)
    $index = 1
    if ($tokens.Count -lt 2 -or $tokens[0] -cne 'git') { return $null }
    if ($tokens[1] -ceq '-C') { $index = 3 }
    if ($index -ge $tokens.Count -or $tokens[$index] -cne 'merge') { return $null }
    $noFast = 0; $noEdit = 0; $message = 0
    $operands = [System.Collections.Generic.List[string]]::new()
    for ($position = $index + 1; $position -lt $tokens.Count; $position++) {
        $token = $tokens[$position]
        if ($token -ceq '--no-ff') { $noFast++; continue }
        if ($token -ceq '--no-edit') { $noEdit++; continue }
        if ($script:EpicMergeGateDirectMessageFlags -ccontains $token) {
            if ($position + 1 -ge $tokens.Count) { return $null }
            $message++; $position++; continue
        }
        if ($token.StartsWith('-')) { return $null }
        $operands.Add($token)
    }
    if ($noFast -ne 1 -or $noEdit -gt 1 -or $message -gt 1 -or $operands.Count -ne 1) { return $null }
    return $operands[0]
}

function Get-EpicMergeGateDirectFeature {
    <#
    .SYNOPSIS
        Stage O: return the one unmerged features[] entry whose direct_merge.head_sha is the operand, or $null (pure).
    .PARAMETER Checkpoint
        The parsed epic checkpoint.
    .PARAMETER Operand
        The merge operand.
    .OUTPUTS
        System.Management.Automation.PSCustomObject or $null
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()] $Checkpoint, [Parameter(Mandatory)][string] $Operand)

    if (-not (Test-EpicMergeGateChildCiObjectId -Value $Operand)) { return $null }
    $features = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $Checkpoint -Name 'features'
    $recorded = @(foreach ($feature in @($features)) {
            $direct = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $feature -Name 'direct_merge'
            $head = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $direct -Name 'head_sha'
            if ($head -is [string] -and $head -ceq $Operand) { $feature }
        })
    if ($recorded.Count -ne 1) { return $null }
    $status = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $recorded[0] -Name 'merge_status'
    if ($status -is [string] -and ($status -ceq 'merged' -or $status -ceq 'worktree_removed')) { return $null }
    $branch = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $recorded[0] -Name 'branch_name'
    if ($branch -isnot [string] -or [string]::IsNullOrWhiteSpace($branch)) { return $null }
    return $recorded[0]
}

function Get-EpicMergeGateDirectChildReason {
    <#
    .SYNOPSIS
        Stage C: return the denial detail for a child checkpoint, or $null when it passes.
    .PARAMETER Entries
        The live worktree entries.
    .PARAMETER BranchName
        The feature branch_name.
    .PARAMETER TargetBranch
        The target HEAD branch.
    .PARAMETER ReadChildCheckpointText
        The child checkpoint reader.
    .OUTPUTS
        System.Collections.Specialized.OrderedDictionary with Detail and Checkpoint.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [AllowEmptyCollection()][pscustomobject[]] $Entries,
        [Parameter(Mandatory)][string] $BranchName,
        [Parameter(Mandatory)][string] $TargetBranch,
        [Parameter(Mandatory)][scriptblock] $ReadChildCheckpointText
    )

    $unreadable = "stage C (child checkpoint): the checkpoint of branch $BranchName could not be read as a JSON object."
    $roots = @($Entries | Where-Object { $_.Branch -ceq $BranchName })
    if ($roots.Count -ne 1) { return [ordered]@{ Detail = $unreadable; Checkpoint = $null } }
    $child = ConvertFrom-EpicMergeGateDirectJson -Text (& $ReadChildCheckpointText $roots[0].Root)
    if ($null -eq $child) { return [ordered]@{ Detail = $unreadable; Checkpoint = $null } }
    $fastMode = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $child -Name 'fast_mode'
    if (-not ((Test-EpicMergeGateChildCiOptOut -Checkpoint $child) -and $fastMode -is [bool] -and $fastMode)) {
        return [ordered]@{ Detail = "stage C (child checkpoint): the checkpoint of branch $BranchName does not record epic_mode true, child_ci integration_only, fast_mode true, and a valid epic_context.integration_branch."; Checkpoint = $null }
    }
    $recorded = [string](Get-EpicMergeGateChildCiOrdinalProperty -InputObject (Get-EpicMergeGateChildCiOrdinalProperty -InputObject $child -Name 'epic_context') -Name 'integration_branch')
    if ($recorded -cne $TargetBranch) {
        return [ordered]@{ Detail = "stage C (child checkpoint): epic_context.integration_branch $recorded differs from the target branch $TargetBranch."; Checkpoint = $null }
    }
    $step9 = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $child -Name 'step9_status'
    if (-not ($step9 -is [string] -and $step9 -ceq 'passed')) {
        return [ordered]@{ Detail = "stage C (child checkpoint): step9_status of branch $BranchName is not `"passed`"."; Checkpoint = $null }
    }
    return [ordered]@{ Detail = $null; Checkpoint = $child }
}

function Get-EpicMergeGateDirectReviewReason {
    <#
    .SYNOPSIS
        Stages R, L1, L2, and L3: return the first denial detail, or $null when every stage passes.
    .PARAMETER Child
        The parsed child checkpoint.
    .PARAMETER Operand
        The merge operand.
    .PARAMETER GitRoot
        The target root git runs in.
    .OUTPUTS
        System.String or $null
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][pscustomobject] $Child, [Parameter(Mandatory)][string] $Operand, [AllowNull()][AllowEmptyString()][string] $GitRoot)

    if (-not (Test-EpicMergeGateReviewModeConcurrent -Checkpoint $Child)) { return 'stage R (review): fast mode requires review_mode "concurrent".' }
    $outcome = Get-EpicMergeGateLastReviewOutcome -Checkpoint $Child
    $verdict = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $outcome -Name 'verdict'
    $reviewed = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $outcome -Name 'head_sha'
    if (-not ($verdict -is [string] -and $verdict -ceq 'PASS') -or -not (Test-EpicMergeGateReviewObjectId -Value $reviewed)) {
        return 'stage R (review): the last review_outcomes entry is not a PASS with an object-id head_sha.'
    }
    $featureFolder = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $Child -Name 'feature-folder'
    $state = Get-EpicMergeGateReviewHeadState -ReviewedHead ([string]$reviewed) -LiveHead $Operand -FeatureFolder $featureFolder -GitRoot $GitRoot
    if ($state.State -ceq 'Stale') { return "stage R (review): the review at $reviewed is stale against the merge operand $Operand." }
    if ($state.State -cne 'Current') { return "stage R (review): the review head state against the merge operand $Operand could not be resolved." }

    $gate = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $Child -Name 'local_qc_gate'
    if ($gate -isnot [System.Management.Automation.PSCustomObject]) { return 'stage L1 (record): the checkpoint records no local_qc_gate object.' }
    $conclusion = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $gate -Name 'conclusion'
    if (-not ($conclusion -is [string] -and $conclusion -ceq 'success')) { return 'stage L1 (record): local_qc_gate.conclusion is not "success".' }
    $recordedHead = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $gate -Name 'head_sha'
    if (-not (Test-EpicMergeGateChildCiObjectId -Value $recordedHead)) { return 'stage L1 (record): local_qc_gate.head_sha is not a lowercase 40- or 64-character object id.' }
    if (-not (Test-EpicMergeGateReviewFeatureFolder -Value $featureFolder)) { return 'stage L1 (record): the checkpoint feature-folder is absent or not a clean development-docs path.' }
    $evidencePath = Get-EpicMergeGateChildCiOrdinalProperty -InputObject $gate -Name 'evidence_path'
    if (-not (Test-EpicMergeGateChildCiEvidencePath -Path $evidencePath -FeatureFolder ([string]$featureFolder))) {
        return "stage L1 (record): local_qc_gate.evidence_path is not a clean relative path under $featureFolder/evidence/qa-gates/ that ends in .md."
    }
    $bound = Get-EpicMergeGateChildLocalQcReviewedHead -Checkpoint $Child
    if (-not ($bound -is [string] -and $bound -ceq $recordedHead)) {
        return "stage L2 (binding): local_qc_gate.head_sha $recordedHead differs from the head_sha of the last review_outcomes entry."
    }
    return Get-EpicMergeGateChildLocalQcEvidenceDetail -LiveHead $Operand -EvidencePath ([string]$evidencePath) -RecordedHead ([string]$recordedHead) -GitRoot $GitRoot
}

function Get-EpicMergeGateDirectResult {
    <#
    .SYNOPSIS
        Build a leg result (pure).
    .PARAMETER Applies
        Whether the leg decides.
    .PARAMETER Detail
        The denial detail without the prefix, or $null for an allow or a non-applying result.
    .OUTPUTS
        System.Collections.Specialized.OrderedDictionary with Applies, Allowed, and Reason.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([bool] $Applies, [AllowNull()][AllowEmptyString()][string] $Detail)

    if (-not $Applies) { return [ordered]@{ Applies = $false; Allowed = $false; Reason = $null } }
    if ([string]::IsNullOrEmpty($Detail)) { return [ordered]@{ Applies = $true; Allowed = $true; Reason = $null } }
    return [ordered]@{ Applies = $true; Allowed = $false; Reason = $script:EpicMergeGateDirectPrefix + $Detail }
}

function Get-EpicMergeGateDirectStageDetail {
    <#
    .SYNOPSIS
        Evaluate stages T to L3 for a candidate command; return Applies and Detail.
    .PARAMETER CommandText
        The command text.
    .PARAMETER Invocations
        The merge, pull, and push matches.
    .PARAMETER GetSessionRoot
        The session root reader.
    .PARAMETER ReadEpicCheckpointText
        The epic checkpoint reader.
    .PARAMETER ReadChildCheckpointText
        The child checkpoint reader.
    .OUTPUTS
        System.Collections.Specialized.OrderedDictionary with Applies and Detail.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [Parameter(Mandatory)][AllowEmptyString()][string] $CommandText,
        [Parameter(Mandatory)][hashtable] $Invocations,
        [Parameter(Mandatory)][scriptblock] $GetSessionRoot,
        [Parameter(Mandatory)][scriptblock] $ReadEpicCheckpointText,
        [Parameter(Mandatory)][scriptblock] $ReadChildCheckpointText
    )

    $skip = [ordered]@{ Applies = $false; Detail = $null }
    $mergeLike = @(@($Invocations.merge | ForEach-Object { [pscustomobject]@{ Sub = 'merge'; Match = $_ } }) + @($Invocations.pull | ForEach-Object { [pscustomobject]@{ Sub = 'pull'; Match = $_ } }))
    $mainPushes = @($Invocations.push | Where-Object { Test-EpicMergeGateDirectMainPush -Match $_ })
    $sessionRoot = ConvertTo-EpicMergeGateDirectPath -Path ([string](& $GetSessionRoot))
    $listing = Invoke-DocsOnlyGitExe -WorktreeRoot $sessionRoot -GitArgs @('worktree', 'list', '--porcelain')
    if ($null -eq $listing -or $listing.ExitCode -ne 0) { return $skip }
    $entries = @(ConvertFrom-EpicMergeGateDirectPorcelain -Text ([string]$listing.Output))

    # Stage T: the target of the first merge or pull, else of the first main push.
    $isMerge = $mergeLike.Count -gt 0
    $first = if ($isMerge) { $mergeLike[0].Match } else { $mainPushes[0] }
    $targetRoot = Get-EpicMergeGateDirectTargetRoot -Match $first -SessionRoot $sessionRoot
    $target = if ($targetRoot) { @($entries | Where-Object { $_.Root -ceq $targetRoot } | Select-Object -First 1) } else { @() }
    $pattern = $script:EpicMergeGateChildCiIntegrationBranchPattern
    if ($target.Count -eq 0 -or [string]::IsNullOrEmpty($target[0].Branch)) {
        if (-not $isMerge) { return $skip }
        $session = @($entries | Where-Object { $_.Root -ceq $sessionRoot } | Select-Object -First 1)
        $sessionBranch = if ($session.Count -gt 0) { [string]$session[0].Branch } else { '' }
        $epicScope = $null -ne (Get-EpicMergeGateDirectEpicCheckpoint -Entries $entries -Branch $sessionBranch -ReadEpicCheckpointText $ReadEpicCheckpointText)
        if ($epicScope -or $sessionBranch -cmatch $pattern) { return [ordered]@{ Applies = $true; Detail = 'stage T (target): the merge target worktree could not be resolved from the command text.' } }
        return $skip
    }
    $branch = [string]$target[0].Branch
    $epic = Get-EpicMergeGateDirectEpicCheckpoint -Entries $entries -Branch $branch -ReadEpicCheckpointText $ReadEpicCheckpointText
    if ($null -eq $epic) {
        if ($isMerge -and $branch -cmatch $pattern) { return [ordered]@{ Applies = $true; Detail = "stage T (target): the target worktree is on $branch, which matches the integration branch pattern, but no epic checkpoint resolves for it." } }
        return $skip
    }

    # Stage X, then the push-only exit.
    $fast = Test-EpicMergeGateDirectFastMode -Checkpoint $epic
    if ($fast -and $mainPushes.Count -gt 0) { return [ordered]@{ Applies = $true; Detail = 'stage X (main push): a fast-mode epic never pushes to main; the integration pull request is the only route to main.' } }
    if (-not $isMerge) { return $skip }

    # Stage A, then F.
    if (@($mergeLike | Where-Object { -not (Test-EpicMergeGateDirectAllowlisted -Match $_.Match -Subcommand $_.Sub -Branch $branch) }).Count -eq 0) { return $skip }
    if (-not $fast) { return [ordered]@{ Applies = $true; Detail = 'stage F (fast mode): the epic checkpoint does not record fast_mode true and child_ci integration_only; a child reaches the integration branch through a child pull request.' } }

    # Stages S and O.
    $operand = if ($mergeLike.Count -eq 1 -and $mergeLike[0].Sub -ceq 'merge') { Get-EpicMergeGateDirectShapeOperand -CommandText $CommandText -Match $mergeLike[0].Match } else { $null }
    if ($null -eq $operand) { return [ordered]@{ Applies = $true; Detail = 'stage S (shape): a fast-mode child merge is one command of the form git [-C <path>] merge --no-ff [--no-edit] [-m <message> | -F <file>] <head_sha>.' } }
    $feature = Get-EpicMergeGateDirectFeature -Checkpoint $epic -Operand $operand
    if ($null -eq $feature) { return [ordered]@{ Applies = $true; Detail = "stage O (operand): $operand is not the direct_merge.head_sha of exactly one features[] entry that is not merged." } }
    $branchName = [string](Get-EpicMergeGateChildCiOrdinalProperty -InputObject $feature -Name 'branch_name')

    # Stages M and P.
    $mergeHead = Invoke-DocsOnlyGitExe -WorktreeRoot $targetRoot -GitArgs @('rev-parse', '-q', '--verify', 'MERGE_HEAD')
    if ($null -ne $mergeHead -and $mergeHead.ExitCode -eq 0) { return [ordered]@{ Applies = $true; Detail = 'stage M (merge state): a merge is in progress in the target worktree.' } }
    $pushed = Invoke-DocsOnlyGitExe -WorktreeRoot $targetRoot -GitArgs @('rev-parse', '--verify', "refs/remotes/origin/$branchName^{commit}")
    if ($null -eq $pushed -or $pushed.ExitCode -ne 0 -or ([string]$pushed.Output).Trim() -cne $operand) {
        return [ordered]@{ Applies = $true; Detail = "stage P (pushed head): refs/remotes/origin/$branchName does not equal the merge operand $operand." }
    }

    # Stages C, R, L1, L2, and L3.
    $childResult = Get-EpicMergeGateDirectChildReason -Entries $entries -BranchName $branchName -TargetBranch $branch -ReadChildCheckpointText $ReadChildCheckpointText
    if ($null -ne $childResult.Detail) { return [ordered]@{ Applies = $true; Detail = $childResult.Detail } }
    return [ordered]@{ Applies = $true; Detail = (Get-EpicMergeGateDirectReviewReason -Child $childResult.Checkpoint -Operand $operand -GitRoot $targetRoot) }
}

function Get-EpicMergeGateDirectMergeDecision {
    <#
    .SYNOPSIS
        Decide a fast-mode direct child merge, or report that the leg does not apply (issue #1246).
    .DESCRIPTION
        Classifies the command first (decision DEC-21): without a git merge or git pull invocation and
        without a git push to main, the leg returns Applies $false and invokes no seam. Otherwise it
        reads the session root, lists the worktrees, and runs stages T to L3. An unexpected error
        denies with the verification-error reason.
    .PARAMETER CommandText
        The Bash command text.
    .PARAMETER GetSessionRoot
        Returns the session worktree root.
    .PARAMETER ReadEpicCheckpointText
        Takes a worktree root and returns the epic checkpoint text beneath it, or $null.
    .PARAMETER ReadChildCheckpointText
        Takes a worktree root and returns the per-feature checkpoint text beneath it, or $null.
    .OUTPUTS
        System.Collections.Specialized.OrderedDictionary with Applies, Allowed, and Reason.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [AllowNull()][AllowEmptyString()][string] $CommandText,
        [Parameter(Mandatory)][scriptblock] $GetSessionRoot,
        [Parameter(Mandatory)][scriptblock] $ReadEpicCheckpointText,
        [Parameter(Mandatory)][scriptblock] $ReadChildCheckpointText
    )

    try {
        $text = [string]$CommandText
        $invocations = @{
            merge = @(Get-EpicMergeGateDirectGitWord -CommandText $text -Subcommand 'merge')
            pull  = @(Get-EpicMergeGateDirectGitWord -CommandText $text -Subcommand 'pull')
            push  = @(Get-EpicMergeGateDirectGitWord -CommandText $text -Subcommand 'push')
        }
        $mainPush = @($invocations.push | Where-Object { Test-EpicMergeGateDirectMainPush -Match $_ }).Count -gt 0
        if ($invocations.merge.Count -eq 0 -and $invocations.pull.Count -eq 0 -and -not $mainPush) { return Get-EpicMergeGateDirectResult -Applies $false -Detail $null }
        $stage = Get-EpicMergeGateDirectStageDetail -CommandText $text -Invocations $invocations -GetSessionRoot $GetSessionRoot -ReadEpicCheckpointText $ReadEpicCheckpointText -ReadChildCheckpointText $ReadChildCheckpointText
        return Get-EpicMergeGateDirectResult -Applies $stage.Applies -Detail $stage.Detail
    }
    catch {
        return Get-EpicMergeGateDirectResult -Applies $true -Detail ('verification failed with an error: ' + $_.Exception.Message)
    }
}
