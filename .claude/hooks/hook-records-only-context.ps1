<#
.SYNOPSIS
    Shared records-only classifier for the gate legs and the review-verdict module (issue #1296).

.DESCRIPTION
    Dot-sourced, guarded, by enforce-orchestration-preimplementation-gate-records.ps1 (Claude and
    Codex), by enforce-model-routing-receipt-records.ps1 (Claude), and at module scope by
    .claude/lib/review-verdict/ReviewVerdictEligibility.psm1. It defines the path classes R1 to R5
    of decision D-1296-8 and the finished-folder proof of decision D-1296-5:

      R1 Intake           <root>/potential/... (including promoted/), not <root>/potential/template.md,
                          extension .md; add, modify, delete.
      R2 New folder       <root>/active/<F>/<file>, <F> carries an issue number
                          (ConvertFrom-FeatureFolderName), <file> directly in <F>, extension .md,
                          <F> absent from refs/remotes/origin/main; add only.
      R3 Follow-up        <root>/active/<F>/... or <root>/completed/<F>/... where <F> is finished;
                          extension .md, .txt, .log, .json, or .xml; not spec.md, plan.<stamp>.md,
                          or remediation-plan.<stamp>.md; add or modify, and add only under
                          <F>/evidence/.
      R4 Agent memory     strictly below .claude/agent-memory/; add, modify, delete.
      R5 Research         <research root>/..., extension .md; add or modify.

    <root> is every known development-docs root (Get-DevelopmentDocsKnownRootPrefix). A path is
    plain when it is relative, uses forward slashes, and has no backslash, glob character, empty,
    '.', or '..' segment, and no leading '/'; comparison is ordinal and case-sensitive.

    Folder <F> is finished when it is on refs/remotes/origin/main or lies under completed/, and no
    live, non-prunable worktree holds an open item, epic, or parallel checkpoint for it
    (Test-RecordsOnlyFolderOpen; an unparseable checkpoint is open). At most
    $script:RecordsOnlyFolderLimit distinct folders are evaluated per decision.

.NOTES
    PowerShell 7+. Pure: the file performs no I/O. Every git fact, worktree listing, and checkpoint
    text arrives as an argument or through an injected scriptblock (Get-RecordsOnlyFolderDecision).
    No StrictMode or preference assignment, because a dot-sourced file changes its caller's scope.
    Call-time dependencies: Get-DevelopmentDocsKnownRootPrefix, Get-DevelopmentDocsKnownRoot, and
    ConvertFrom-FeatureFolderName (the development-docs root module). Every function and script-scope name
    carries the RecordsOnly prefix, so the names stay unique in the in-process dispatcher.
    Byte-identical at .claude/hooks/, .codex/hooks/, and both bundle mirrors under
    extensions/drm-harness/resources/. This file starts no interpreter process. A policy-level
    control, not a security control.
#>

$script:RecordsOnlyFolderLimit = 16
$script:RecordsOnlyMemoryRoot = '.claude/agent-memory/'
$script:RecordsOnlyFollowUpExtension = @('.md', '.txt', '.log', '.json', '.xml')
$script:RecordsOnlyCheckpointRelativePath = @(
    'artifacts/orchestration/orchestrator-state.json'
    'artifacts/orchestration/epic-orchestrator-state.json'
    'artifacts/orchestration/parallel-orchestrator-state.json'
)
$script:RecordsOnlyTerminalMergeStatus = @('merged', 'worktree_removed')
$script:RecordsOnlyObjectIdPattern = '^(?:[0-9a-f]{40}|[0-9a-f]{64})\z'

function Test-RecordsOnlyPlainPath {
    <#
    .SYNOPSIS
        Return true for a plain relative path: forward slashes, no glob character, no empty, '.',
        or '..' segment, no leading '/', no drive letter, and no trailing '/'.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowNull()][AllowEmptyString()][string] $Path)

    if ([string]::IsNullOrWhiteSpace($Path) -or $Path.StartsWith('/', [System.StringComparison]::Ordinal)) { return $false }
    if ($Path.IndexOfAny([char[]]@([char]92, '*', '?', '[')) -ge 0 -or $Path -cmatch '^[A-Za-z]:') { return $false }
    foreach ($segment in $Path.Split('/')) {
        if ($segment.Length -eq 0 -or $segment -ceq '.' -or $segment -ceq '..') { return $false }
    }
    return $true
}

function Get-RecordsOnlyAreaPrefix {
    <#
    .SYNOPSIS
        Return the prefix of an area under every known root that the path starts with, or $null.
    .OUTPUTS
        System.String
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([string] $Path, [string] $Area)

    foreach ($prefix in @(Get-DevelopmentDocsKnownRootPrefix -Area $Area)) {
        if ($Path.Length -gt $prefix.Length -and $Path.StartsWith($prefix, [System.StringComparison]::Ordinal)) { return [string]$prefix }
    }
    return $null
}

function Test-RecordsOnlyExtension {
    <#
    .SYNOPSIS
        Return true when the last segment of a path ends with one of the given extensions (ordinal).
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([string] $Path, [string[]] $Extension)

    $leaf = $Path.Substring($Path.LastIndexOf('/') + 1)
    foreach ($candidate in $Extension) {
        if ($leaf.Length -gt $candidate.Length -and $leaf.EndsWith($candidate, [System.StringComparison]::Ordinal)) { return $true }
    }
    return $false
}

function Get-RecordsOnlyPathClass {
    <#
    .SYNOPSIS
        Return the lexical records class of a path: Intake, NewFolderCandidate,
        FolderFollowUpCandidate, Memory, Research, or $null.
    .DESCRIPTION
        NewFolderCandidate is the R2 lexical form <root>/active/<F>/<file>.md; whether it is R2 or
        an R3 follow-up depends on the folder facts (Get-RecordsOnlyChangeDecision).
        FolderFollowUpCandidate is every other R3 lexical form under active/ or completed/.
    .OUTPUTS
        System.String
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][AllowEmptyString()][string] $Path)

    if (-not (Test-RecordsOnlyPlainPath -Path $Path)) { return $null }
    if ($Path.Length -gt $script:RecordsOnlyMemoryRoot.Length -and $Path.StartsWith($script:RecordsOnlyMemoryRoot, [System.StringComparison]::Ordinal)) { return 'Memory' }
    $markdown = Test-RecordsOnlyExtension -Path $Path -Extension @('.md')
    if ($null -ne (Get-RecordsOnlyAreaPrefix -Path $Path -Area 'research')) { return $(if ($markdown) { 'Research' } else { $null }) }
    $potential = Get-RecordsOnlyAreaPrefix -Path $Path -Area 'potential'
    if ($null -ne $potential) { return $(if ($markdown -and $Path -cne "${potential}template.md") { 'Intake' } else { $null }) }
    foreach ($area in @('active', 'completed')) {
        $prefix = Get-RecordsOnlyAreaPrefix -Path $Path -Area $area
        if ($null -eq $prefix) { continue }
        $depth = $Path.Substring($prefix.Length).Split('/').Count
        if ($depth -lt 2) { return $null }
        if ($area -ceq 'active' -and $depth -eq 2 -and $markdown) { return 'NewFolderCandidate' }
        return $(if (Test-RecordsOnlyExtension -Path $Path -Extension $script:RecordsOnlyFollowUpExtension) { 'FolderFollowUpCandidate' } else { $null })
    }
    return $null
}

function Get-RecordsOnlyFeatureFolder {
    <#
    .SYNOPSIS
        Return <root>/active/<F> or <root>/completed/<F> for a path below a feature folder, or $null.
    .OUTPUTS
        System.String
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][AllowEmptyString()][string] $Path)

    if (-not (Test-RecordsOnlyPlainPath -Path $Path)) { return $null }
    foreach ($area in @('active', 'completed')) {
        $prefix = Get-RecordsOnlyAreaPrefix -Path $Path -Area $area
        if ($null -eq $prefix) { continue }
        $rest = $Path.Substring($prefix.Length)
        if (-not $rest.Contains('/')) { return $null }
        return $prefix + $rest.Substring(0, $rest.IndexOf('/'))
    }
    return $null
}

function Get-RecordsOnlyFolderName {
    <#
    .SYNOPSIS
        Return the last segment of a folder path, after any trailing '/'.
    .OUTPUTS
        System.String
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][AllowEmptyString()][string] $Folder)

    $trimmed = ([string]$Folder -replace '\\', '/').TrimEnd('/')
    return $trimmed.Substring($trimmed.LastIndexOf('/') + 1)
}

function Get-RecordsOnlyProperty {
    <#
    .SYNOPSIS
        Return the value of one property of a parsed JSON object, or $null when it is absent.
    .OUTPUTS
        System.Object
    #>
    [CmdletBinding()]
    [OutputType([object])]
    param([AllowNull()][object] $InputObject, [string] $Name)

    if ($InputObject -isnot [System.Management.Automation.PSCustomObject]) { return $null }
    $property = $InputObject.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function Test-RecordsOnlyFolderOpen {
    <#
    .SYNOPSIS
        Return true when a checkpoint text holds the feature folder open (decision D-1296-5).
    .DESCRIPTION
        Item shape (feature-folder): open when its folder name equals the folder name of
        FeatureFolder (either root form), next_step is not complete, completed_steps lacks
        S12_complete, and pr_merge.merge_commit_sha is not a 40 or 64 character lowercase hex
        value. Epic shape (features[]) and parallel shape (items[]): open when an entry whose
        feature_folder name equals it has a merge_status other than merged or worktree_removed.
        Text that is not a JSON object is open.
    .PARAMETER CheckpointText
        The checkpoint text of one live worktree.
    .PARAMETER FeatureFolder
        The feature folder path, for example .dev/active/<F>.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowNull()][AllowEmptyString()][string] $CheckpointText, [AllowNull()][AllowEmptyString()][string] $FeatureFolder)

    try { $document = ConvertFrom-Json -InputObject $CheckpointText -NoEnumerate -ErrorAction Stop } catch { return $true }
    if ($document -isnot [System.Management.Automation.PSCustomObject]) { return $true }
    $name = Get-RecordsOnlyFolderName -Folder $FeatureFolder
    foreach ($listName in @('features', 'items')) {
        $list = Get-RecordsOnlyProperty -InputObject $document -Name $listName
        if ($null -eq $list) { continue }
        foreach ($entry in @($list)) {
            if ((Get-RecordsOnlyFolderName -Folder ([string](Get-RecordsOnlyProperty -InputObject $entry -Name 'feature_folder'))) -cne $name) { continue }
            if ($script:RecordsOnlyTerminalMergeStatus -cnotcontains [string](Get-RecordsOnlyProperty -InputObject $entry -Name 'merge_status')) { return $true }
        }
        return $false
    }
    if ((Get-RecordsOnlyFolderName -Folder ([string](Get-RecordsOnlyProperty -InputObject $document -Name 'feature-folder'))) -cne $name) { return $false }
    if ([string](Get-RecordsOnlyProperty -InputObject $document -Name 'next_step') -ceq 'complete') { return $false }
    if (@(Get-RecordsOnlyProperty -InputObject $document -Name 'completed_steps') -ccontains 'S12_complete') { return $false }
    $sha = Get-RecordsOnlyProperty -InputObject (Get-RecordsOnlyProperty -InputObject $document -Name 'pr_merge') -Name 'merge_commit_sha'
    return -not ($sha -is [string] -and $sha -cmatch $script:RecordsOnlyObjectIdPattern)
}

function New-RecordsOnlyDecision {
    <#
    .SYNOPSIS
        Build one change decision record with Allowed, Code (without prefix), and Detail.
    .OUTPUTS
        System.Management.Automation.PSCustomObject
    #>
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseShouldProcessForStateChangingFunctions', '', Justification = 'Builds an in-memory record; it changes no system state.')]
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([bool] $Allowed, [string] $Code = '', [string] $Detail = '')

    return [pscustomobject]@{ Allowed = $Allowed; Code = $Code; Detail = $Detail }
}

function Get-RecordsOnlyEntryFolder {
    <#
    .SYNOPSIS
        Return the distinct feature folders of the folder-candidate entries, in entry order.
    .OUTPUTS
        System.String[]
    #>
    [CmdletBinding()]
    [OutputType([string[]], [System.Object[]])]
    param([AllowNull()][AllowEmptyCollection()][object[]] $Entry)

    $folders = [System.Collections.Generic.List[string]]::new()
    foreach ($item in @($Entry)) {
        $class = Get-RecordsOnlyPathClass -Path ([string]$item.Path)
        if ($class -cne 'NewFolderCandidate' -and $class -cne 'FolderFollowUpCandidate') { continue }
        $folder = Get-RecordsOnlyFeatureFolder -Path ([string]$item.Path)
        if (-not $folders.Contains($folder)) { $folders.Add($folder) }
    }
    return , [string[]]$folders.ToArray()
}

function Get-RecordsOnlyChangeDecision {
    <#
    .SYNOPSIS
        Decide whether a set of status and path entries is a records-only change.
    .DESCRIPTION
        Empty entries give STAGED_INDEX_EMPTY; more distinct folders than the limit give
        FOLDER_LIMIT. Each entry is then judged in order and the first failure decides:
        PATH_NOT_RECORD for a path or status outside R1 to R5, EVIDENCE_NOT_APPEND for a modify or
        delete under <F>/evidence/, and FOLDER_OPEN for a follow-up in a folder an open checkpoint
        holds. A NewFolderCandidate whose folder is on origin/main is judged as an R3 follow-up.
    .PARAMETER Entry
        Objects with Status (A, M, or D) and Path.
    .PARAMETER MainFolderSet
        The folders present on refs/remotes/origin/main.
    .PARAMETER OpenFolderSet
        The folders an open live checkpoint holds.
    .OUTPUTS
        System.Management.Automation.PSCustomObject with Allowed, Code, and Detail.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [AllowNull()][AllowEmptyCollection()][object[]] $Entry,
        [AllowNull()][AllowEmptyCollection()][string[]] $MainFolderSet,
        [AllowNull()][AllowEmptyCollection()][string[]] $OpenFolderSet
    )

    $entries = @($Entry | Where-Object { $null -ne $_ })
    if ($entries.Count -eq 0) { return New-RecordsOnlyDecision -Allowed $false -Code 'STAGED_INDEX_EMPTY' -Detail 'the change lists no path' }
    $folders = Get-RecordsOnlyEntryFolder -Entry $entries
    if ($folders.Count -gt $script:RecordsOnlyFolderLimit) {
        return New-RecordsOnlyDecision -Allowed $false -Code 'FOLDER_LIMIT' -Detail "the change touches $($folders.Count) feature folders; the limit is $($script:RecordsOnlyFolderLimit)"
    }
    $main = [string[]]@($MainFolderSet | Where-Object { $_ })
    $open = [string[]]@($OpenFolderSet | Where-Object { $_ })
    foreach ($item in $entries) {
        $status = [string]$item.Status
        $path = [string]$item.Path
        $notRecord = New-RecordsOnlyDecision -Allowed $false -Code 'PATH_NOT_RECORD' -Detail "'$status $path' is not a records-only entry"
        $class = Get-RecordsOnlyPathClass -Path $path
        if ($null -eq $class -or @('A', 'M', 'D') -cnotcontains $status) { return $notRecord }
        if ($class -ceq 'Intake' -or $class -ceq 'Memory') { continue }
        if ($class -ceq 'Research') { if ($status -ceq 'D') { return $notRecord } else { continue } }
        $folder = Get-RecordsOnlyFeatureFolder -Path $path
        $completed = $null -ne (Get-RecordsOnlyAreaPrefix -Path $path -Area 'completed')
        $onMain = $main -ccontains $folder
        if ($class -ceq 'NewFolderCandidate' -and -not $onMain) {
            $parsed = ConvertFrom-FeatureFolderName -Name (Get-RecordsOnlyFolderName -Folder $folder)
            if ($status -cne 'A' -or $null -eq $parsed.IssueNumber) { return $notRecord }
            continue
        }
        if (-not ($onMain -or $completed)) {
            return New-RecordsOnlyDecision -Allowed $false -Code 'PATH_NOT_RECORD' -Detail "'$status $path' lies in $folder, which is neither on origin/main nor under completed/"
        }
        $rest = $path.Substring($folder.Length + 1)
        if ($rest -ceq 'spec.md' -or $rest -cmatch '^(?:remediation-)?plan\.[^/]+\.md\z') { return $notRecord }
        if ($rest.StartsWith('evidence/', [System.StringComparison]::Ordinal)) {
            if ($status -cne 'A') { return New-RecordsOnlyDecision -Allowed $false -Code 'EVIDENCE_NOT_APPEND' -Detail "'$status $path' changes existing evidence; evidence is add-only" }
        } elseif ($status -ceq 'D') { return $notRecord }
        if ($open -ccontains $folder) {
            return New-RecordsOnlyDecision -Allowed $false -Code 'FOLDER_OPEN' -Detail "$folder is held by an open orchestration checkpoint"
        }
    }
    return New-RecordsOnlyDecision -Allowed $true -Code '' -Detail 'records-only change'
}

function ConvertFrom-RecordsOnlyNameStatus {
    <#
    .SYNOPSIS
        Parse NUL-separated git name-status output (--no-renames) into Status and Path entries.
    .DESCRIPTION
        Empty text is an empty list. Text that does not end with NUL, an odd token count, or a
        status that is not one letter returns $null.
    .OUTPUTS
        System.Object[]
    #>
    [CmdletBinding()]
    [OutputType([object[]])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    if ([string]::IsNullOrEmpty($Text)) { return , @() }
    if (-not $Text.EndsWith([string][char]0, [System.StringComparison]::Ordinal)) { return $null }
    $tokens = $Text.Substring(0, $Text.Length - 1).Split([char]0)
    if ($tokens.Count % 2 -ne 0) { return $null }
    $entries = [System.Collections.Generic.List[object]]::new()
    for ($index = 0; $index -lt $tokens.Count; $index += 2) {
        if ($tokens[$index] -cnotmatch '^[A-Z]\z') { return $null }
        $entries.Add([pscustomobject]@{ Status = $tokens[$index]; Path = $tokens[$index + 1] })
    }
    return , $entries.ToArray()
}

function ConvertFrom-RecordsOnlyTaggedFileList {
    <#
    .SYNOPSIS
        Parse git ls-files -z -t output into Status and Path entries (decision DD-3).
    .DESCRIPTION
        Tag '?' (untracked) maps to A, 'C' (modified) to M, and 'R' (removed) to D; a path tagged
        both C and R yields one D entry. Empty text is an empty list; a missing NUL terminator, an
        entry without a tag and a space, or another tag returns $null.
    .OUTPUTS
        System.Object[]
    #>
    [CmdletBinding()]
    [OutputType([object[]])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    if ([string]::IsNullOrEmpty($Text)) { return , @() }
    if (-not $Text.EndsWith([string][char]0, [System.StringComparison]::Ordinal)) { return $null }
    $map = @{ '?' = 'A'; 'C' = 'M'; 'R' = 'D' }
    $order = [System.Collections.Generic.List[string]]::new()
    $status = @{}
    foreach ($record in $Text.Substring(0, $Text.Length - 1).Split([char]0)) {
        if ($record.Length -lt 3 -or $record[1] -ne ' ' -or -not $map.ContainsKey([string]$record[0])) { return $null }
        $path = $record.Substring(2)
        $mapped = $map[[string]$record[0]]
        if (-not $status.ContainsKey($path)) { $order.Add($path); $status[$path] = $mapped }
        elseif ($mapped -ceq 'D') { $status[$path] = 'D' }
    }
    return , @($order | ForEach-Object { [pscustomobject]@{ Status = $status[$_]; Path = $_ } })
}

function ConvertFrom-RecordsOnlyWorktreeList {
    <#
    .SYNOPSIS
        Return the roots of a git worktree list --porcelain text, dropping prunable registrations.
    .OUTPUTS
        System.String[]
    #>
    [CmdletBinding()]
    [OutputType([string[]], [System.Object[]])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    $roots = [System.Collections.Generic.List[string]]::new()
    $root = $null
    $prunable = $false
    foreach ($line in @(([string]$Text -replace "`r", '').Split("`n") + '')) {
        if ($line.Length -eq 0) {
            if ($null -ne $root -and -not $prunable) { $roots.Add($root) }
            $root = $null; $prunable = $false
        } elseif ($line.StartsWith('worktree ', [System.StringComparison]::Ordinal)) {
            $root = $line.Substring(9)
        } elseif ($line -ceq 'prunable' -or $line.StartsWith('prunable ', [System.StringComparison]::Ordinal)) {
            $prunable = $true
        }
    }
    return , [string[]]$roots.ToArray()
}

function Get-RecordsOnlyFolderDecision {
    <#
    .SYNOPSIS
        Gather the folder facts of an entry set through injected readers and decide the change.
    .DESCRIPTION
        Runs one ls-tree of refs/remotes/origin/main for the folder candidates, and, only when a
        follow-up candidate exists, one worktree listing and one checkpoint read per checkpoint
        file of each live worktree. A failed (non-zero) or throwing read gives FOLDER_UNRESOLVED.
    .PARAMETER Entry
        Objects with Status and Path.
    .PARAMETER WorktreeRoot
        The worktree the readers run in.
    .PARAMETER GitInvoker
        Called with the worktree root and the git arguments; returns ExitCode and Output.
    .PARAMETER WorktreeListReader
        Called with the worktree root; returns ExitCode and Output of the porcelain listing.
    .PARAMETER CheckpointTextReader
        Called with a checkpoint path; returns its text, or $null when it is absent.
    .OUTPUTS
        System.Management.Automation.PSCustomObject with Allowed, Code, and Detail.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [AllowNull()][AllowEmptyCollection()][object[]] $Entry,
        [string] $WorktreeRoot,
        [scriptblock] $GitInvoker,
        [scriptblock] $WorktreeListReader,
        [scriptblock] $CheckpointTextReader
    )

    $entries = @($Entry | Where-Object { $null -ne $_ })
    $folders = Get-RecordsOnlyEntryFolder -Entry $entries
    if ($entries.Count -eq 0 -or $folders.Count -eq 0 -or $folders.Count -gt $script:RecordsOnlyFolderLimit) {
        return Get-RecordsOnlyChangeDecision -Entry $entries -MainFolderSet @() -OpenFolderSet @()
    }
    try {
        $tree = & $GitInvoker $WorktreeRoot ([string[]](@('ls-tree', '-d', '--name-only', 'refs/remotes/origin/main', '--') + $folders))
        if ($null -eq $tree -or [int]$tree.ExitCode -ne 0) { return New-RecordsOnlyDecision -Allowed $false -Code 'FOLDER_UNRESOLVED' -Detail "git ls-tree of refs/remotes/origin/main exited $($tree.ExitCode); run git fetch origin main, then retry" }
        $main = [string[]]@(([string]$tree.Output -replace "`r", '').Split("`n") | Where-Object { $_ })
        $followUp = @($folders | Where-Object { $main -ccontains $_ -or $null -ne (Get-RecordsOnlyAreaPrefix -Path "$_/x" -Area 'completed') })
        $open = [System.Collections.Generic.List[string]]::new()
        if ($followUp.Count -gt 0) {
            $listing = & $WorktreeListReader $WorktreeRoot
            if ($null -eq $listing -or [int]$listing.ExitCode -ne 0) { return New-RecordsOnlyDecision -Allowed $false -Code 'FOLDER_UNRESOLVED' -Detail 'the worktree listing could not be read' }
            $roots = ConvertFrom-RecordsOnlyWorktreeList -Text ([string]$listing.Output)
            foreach ($root in $roots) {
                foreach ($relative in $script:RecordsOnlyCheckpointRelativePath) {
                    $text = & $CheckpointTextReader ($root.TrimEnd('/') + '/' + $relative)
                    if ($null -eq $text) { continue }
                    foreach ($folder in $followUp) {
                        if (-not $open.Contains($folder) -and (Test-RecordsOnlyFolderOpen -CheckpointText ([string]$text) -FeatureFolder $folder)) { $open.Add($folder) }
                    }
                }
            }
        }
    } catch {
        return New-RecordsOnlyDecision -Allowed $false -Code 'FOLDER_UNRESOLVED' -Detail 'a folder fact reader failed'
    }
    return Get-RecordsOnlyChangeDecision -Entry $entries -MainFolderSet $main -OpenFolderSet $open.ToArray()
}
