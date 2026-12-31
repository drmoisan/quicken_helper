<#
.SYNOPSIS
    Records-only delegation leg of the model-routing receipt gate (issue #1296).

.DESCRIPTION
    Dot-sourced, guarded, by .claude/hooks/enforce-model-routing-receipt.ps1. For a checkpoint-free
    Agent(pr-author) delegation, Invoke-ModelRoutingReceiptDecision calls
    Get-ModelRoutingRecordsOnlyDecision after the docs-estate leg and before the release leg, and
    inserts its DenySuffix between the docs-estate and the release suffixes. The leg admits the
    delegation when:
      1. Get-DocsEstateDelegationLabel returns exactly one 'branch:' line and a 'base:' equal to
         main (otherwise LABEL_INVALID);
      2. the resolved worktree holds no checkpoint file (otherwise CHECKPOINT_PRESENT) and its HEAD
         branch equals the label (otherwise LABEL_INVALID); and
      3. the refs/remotes/origin/main...HEAD name-status diff is non-empty (otherwise
         STAGED_INDEX_EMPTY) and Get-RecordsOnlyFolderDecision allows it.

    Codes, appended as ' Records-only delegation leg not applied: RECORDS_ONLY_DELEGATION_<CODE>:
    <detail>': LABEL_INVALID, CHECKPOINT_PRESENT, PATH_NOT_RECORD, EVIDENCE_NOT_APPEND,
    FOLDER_OPEN, FOLDER_UNRESOLVED, FOLDER_LIMIT, STAGED_INDEX_EMPTY, and STAGED_INDEX_UNREADABLE.
    A failed (non-zero, including the bounded runner's 124) or throwing HEAD or diff read gives
    STAGED_INDEX_UNREADABLE; a failed or throwing ls-tree, listing, or checkpoint read gives
    FOLDER_UNRESOLVED.

.NOTES
    PowerShell 7+. Never throws. Every git call runs through Invoke-DocsOnlyGitExe
    (hook-docs-only-diff.ps1, loaded by the docs-estate leg) unless a test injects a reader.
    Get-DocsEstateDelegationLabel comes from hook-docs-estate-context.ps1, also loaded by the
    docs-estate leg. The gate loads neither the shared classifier nor DevelopmentDocsRoot.psm1, so
    this file loads both in the guarded form. This hook file starts no interpreter process. A
    policy-level control, not a security control.
#>

try { . (Join-Path $PSScriptRoot 'hook-records-only-context.ps1') } catch { Add-HookDependencyFailure -Name 'hook-records-only-context.ps1' -ErrorRecord $_ }
try { Import-Module (Join-Path $PSScriptRoot '../lib/development-docs/DevelopmentDocsRoot.psm1') -ErrorAction Stop } catch { Add-HookDependencyFailure -Name 'DevelopmentDocsRoot.psm1' -ErrorRecord $_ }

function Get-ModelRoutingRecordsOnlyFileText {
    <#
    .SYNOPSIS
        Return the text of a file, or $null when it does not exist (the checkpoint read seam).
    .OUTPUTS
        System.String
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][string] $Path)

    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    return [string](Get-Content -LiteralPath $Path -Raw -ErrorAction Stop)
}

function Get-ModelRoutingRecordsOnlyNotApplied {
    <#
    .SYNOPSIS
        Return a declined result whose DenySuffix names the delegation code and the detail.
    .OUTPUTS
        System.Management.Automation.PSCustomObject
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][string] $Code, [Parameter(Mandatory)][string] $Detail)

    return [pscustomobject]@{ Allowed = $false; DenySuffix = " Records-only delegation leg not applied: RECORDS_ONLY_DELEGATION_${Code}: $Detail" }
}

function Get-ModelRoutingRecordsOnlyDecision {
    <#
    .SYNOPSIS
        Decide whether a checkpoint-free pr-author delegation is a records-only pull request.
    .PARAMETER PromptText
        The delegation prompt.
    .PARAMETER WorktreeRoot
        The resolved worktree root of the delegation.
    .PARAMETER GitInvoker
        Called with the worktree root and the git arguments; returns ExitCode and Output.
    .PARAMETER WorktreeListReader
        Called with the worktree root; returns ExitCode and the porcelain worktree listing.
    .PARAMETER CheckpointTextReader
        Called with a checkpoint path; returns its text, or $null when it is absent.
    .OUTPUTS
        System.Management.Automation.PSCustomObject with Allowed and DenySuffix.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [AllowNull()][AllowEmptyString()][string] $PromptText,
        [AllowNull()][AllowEmptyString()][string] $WorktreeRoot,
        [scriptblock] $GitInvoker = { param([string] $Root, [string[]] $GitArgs) Invoke-DocsOnlyGitExe -WorktreeRoot $Root -GitArgs $GitArgs },
        [scriptblock] $WorktreeListReader = { param([string] $Root) Invoke-DocsOnlyGitExe -WorktreeRoot $Root -GitArgs @('worktree', 'list', '--porcelain') },
        [scriptblock] $CheckpointTextReader = { param([string] $Path) Get-ModelRoutingRecordsOnlyFileText -Path $Path }
    )

    try {
        $label = Get-DocsEstateDelegationLabel -PromptText $PromptText
        if ($null -eq $label -or $label.Base -cne 'main') {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'LABEL_INVALID' -Detail "the prompt must carry exactly one 'branch: <name>' line and the line 'base: main'"
        }
        if ([string]::IsNullOrWhiteSpace($WorktreeRoot)) {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'FOLDER_UNRESOLVED' -Detail 'the delegation worktree could not be resolved'
        }
        $root = ($WorktreeRoot -replace '\\', '/').TrimEnd('/')
        try {
            $checkpointText = & $CheckpointTextReader "$root/$([string]@($script:RecordsOnlyCheckpointRelativePath)[0])"
        } catch {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'FOLDER_UNRESOLVED' -Detail 'the checkpoint reader failed'
        }
        if ($null -ne $checkpointText) {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'CHECKPOINT_PRESENT' -Detail 'the worktree holds an orchestration checkpoint; record the model-routing receipt instead'
        }
        try {
            $head = & $GitInvoker $root ([string[]]@('symbolic-ref', '--quiet', '--short', 'HEAD'))
            $diff = if ($null -ne $head -and [int]$head.ExitCode -eq 0) { & $GitInvoker $root ([string[]]@('diff', '--name-status', '-z', '--no-renames', 'refs/remotes/origin/main...HEAD')) }
        } catch {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'STAGED_INDEX_UNREADABLE' -Detail 'the HEAD or origin/main...HEAD diff reader failed'
        }
        if ($null -eq $head -or [int]$head.ExitCode -ne 0) {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'STAGED_INDEX_UNREADABLE' -Detail 'the HEAD branch of the worktree could not be read'
        }
        if (([string]$head.Output).Trim() -cne $label.Branch) {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'LABEL_INVALID' -Detail "the branch label '$($label.Branch)' does not name the checked-out branch"
        }
        if ($null -eq $diff -or [int]$diff.ExitCode -ne 0) {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'STAGED_INDEX_UNREADABLE' -Detail 'the origin/main...HEAD diff could not be read; run git fetch origin main, then retry'
        }
        $entries = ConvertFrom-RecordsOnlyNameStatus -Text ([string]$diff.Output)
        if ($null -eq $entries) {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'STAGED_INDEX_UNREADABLE' -Detail 'the origin/main...HEAD diff is not NUL-terminated name and status data'
        }
        if (@($entries).Count -eq 0) {
            return Get-ModelRoutingRecordsOnlyNotApplied -Code 'STAGED_INDEX_EMPTY' -Detail 'the origin/main...HEAD diff lists no path'
        }
        $decision = Get-RecordsOnlyFolderDecision -Entry @($entries) -WorktreeRoot $root -GitInvoker $GitInvoker -WorktreeListReader $WorktreeListReader -CheckpointTextReader $CheckpointTextReader
        if ($decision.Allowed) { return [pscustomobject]@{ Allowed = $true; DenySuffix = '' } }
        return Get-ModelRoutingRecordsOnlyNotApplied -Code $decision.Code -Detail $decision.Detail
    } catch {
        return Get-ModelRoutingRecordsOnlyNotApplied -Code 'FOLDER_UNRESOLVED' -Detail 'the records-only delegation leg failed'
    }
}
