<#
.SYNOPSIS
    Dot-sourced helper functions for enforce-completion-consistency.ps1.

.DESCRIPTION
    Provides testable validation helpers used by the completion-consistency
    PreToolUse hook:

      - Test-IsValidIssueNum: rejects sentinel/placeholder and non-digit issue
        numbers; accepts digits-only strings.
      - Test-IsValidFeatureFolder: rejects sentinel/placeholder feature folders
        and folders not anchored under the active area of a known development-docs
        root (<root>/active/<segment>, issue #1035); optionally
        verifies on-disk existence through an injectable scriptblock seam.
      - Get-EditReplaceAllFlag: returns the boolean value of the replace_all
        property of an Edit tool input; the string 'true' is honoured and the
        string 'false' is not.
      - Invoke-SingleOccurrenceEdit: pure single-occurrence patch of a text;
        reports a failure cause instead of replacing when old_string is empty,
        absent, or ambiguous.
      - Test-CompletionChildCiIntegrationOnly and Get-CompletionLocalQcGateMissing:
        the child CI opt-out (issue #1233) predicate and its local_qc_gate
        evidence check, used in place of the ci_gate check under the opt-out.

    This script is dot-sourced by enforce-completion-consistency.ps1. It contains
    no entrypoint logic, so dot-sourcing it in tests has no side effects.

.NOTES
    Compatible with PowerShell 7+.
#>
[CmdletBinding()]
param()

# Sentinel/placeholder values that must never satisfy a presence check.
$script:CompletionEvidenceSentinels = @('n/a', 'none', 'tbd')

function Test-IsValidIssueNum {
    <#
    .SYNOPSIS
        Returns $true only for a digits-only issue number.
    .DESCRIPTION
        Returns $false when the value is empty, whitespace-only, a sentinel
        (n/a, none, tbd; case-insensitive), or contains any non-digit character.
        Returns $true only when the trimmed value matches ^\d+$.
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param(
        [Parameter(Mandatory = $true)]
        [AllowNull()]
        [AllowEmptyString()]
        [string] $Value
    )

    if ([string]::IsNullOrWhiteSpace($Value)) {
        return $false
    }
    $trimmed = $Value.Trim()
    # Sentinel placeholders are explicitly rejected even though they are
    # non-empty strings; the comparison is case-insensitive.
    if ($script:CompletionEvidenceSentinels -contains $trimmed.ToLowerInvariant()) {
        return $false
    }
    return $trimmed -match '^\d+$'
}

function Test-IsValidFeatureFolder {
    <#
    .SYNOPSIS
        Returns $true only for a sentinel-free feature folder anchored under the
        active area of a known development-docs root with a non-empty trailing
        segment that exists.
    .DESCRIPTION
        Returns $false when the value is empty, whitespace-only, or a sentinel
        (n/a, none, tbd; case-insensitive). Requires the value to start with one
        of the Get-DevelopmentDocsKnownRootPrefix -Area active prefixes (issue
        #1035; no resolver is called) and to carry at least one additional
        non-empty path segment after that prefix. Invokes the injectable FolderExistsCheck
        scriptblock (default Test-Path -PathType Container) and returns $false
        when it reports the folder does not exist.
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param(
        [Parameter(Mandatory = $true)]
        [AllowNull()]
        [AllowEmptyString()]
        [string] $Value,

        [Parameter(Mandatory = $false)]
        [scriptblock] $FolderExistsCheck = { param($p) Test-Path -LiteralPath $p -PathType Container }
    )

    if ([string]::IsNullOrWhiteSpace($Value)) {
        return $false
    }
    $trimmed = $Value.Trim()
    if ($script:CompletionEvidenceSentinels -contains $trimmed.ToLowerInvariant()) {
        return $false
    }

    $normalized = $trimmed -replace '\\', '/'
    $prefix = @(Get-DevelopmentDocsKnownRootPrefix -Area 'active' | Where-Object { $normalized.StartsWith($_) }) | Select-Object -First 1
    if (-not $prefix) {
        return $false
    }

    # Require a non-empty segment after the active/ prefix so the bare prefix is
    # not accepted as a valid folder.
    $suffix = $normalized.Substring($prefix.Length).TrimEnd('/')
    if ([string]::IsNullOrWhiteSpace($suffix)) {
        return $false
    }

    return [bool](& $FolderExistsCheck $normalized)
}

function Test-RouteRequiresPrGate {
    <#
    .SYNOPSIS
        Returns $true when the payload's selected route opts into the PR gate.
    .DESCRIPTION
        Resolves the route id from the payload (route_id, falling back to
        path_selected), looks it up in the routing matrix returned by the
        injectable RoutingMatrixReader seam, and returns $true only when that
        route's requires_pr_gate value is the boolean $true. A missing route id,
        an unknown route, a matrix without routes, or a missing/false
        requires_pr_gate returns $false. This generalizes the former issue-232
        special-casing into a route-driven check.
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param(
        [Parameter(Mandatory)]
        [AllowNull()]
        $Payload,

        [Parameter(Mandatory = $false)]
        [scriptblock] $RoutingMatrixReader = {
            $configPath = Join-Path $PSScriptRoot '../../config/orchestration-routing.json'
            if (-not (Test-Path -LiteralPath $configPath)) { return $null }
            Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
        }
    )

    if ($null -eq $Payload) {
        return $false
    }

    # Resolve the selected route id, preferring route_id over path_selected.
    $routeId = ''
    if ($Payload.PSObject.Properties.Name -contains 'route_id') {
        $routeId = ([string]$Payload.route_id).Trim()
    }
    if (-not $routeId -and ($Payload.PSObject.Properties.Name -contains 'path_selected')) {
        $routeId = ([string]$Payload.path_selected).Trim()
    }
    if (-not $routeId) {
        return $false
    }

    $matrix = & $RoutingMatrixReader
    if ($null -eq $matrix -or -not ($matrix.PSObject.Properties.Name -contains 'routes')) {
        return $false
    }
    $routes = $matrix.routes
    if ($null -eq $routes -or -not ($routes.PSObject.Properties.Name -contains $routeId)) {
        return $false
    }
    $route = $routes.$routeId
    if ($null -eq $route -or -not ($route.PSObject.Properties.Name -contains 'requires_pr_gate')) {
        return $false
    }
    return ([bool]$route.requires_pr_gate -eq $true)
}

function Test-CompletionChildCiIntegrationOnly {
    <#
    .SYNOPSIS
        Returns $true when a checkpoint opts its epic child out of per-child CI (issue #1233).
    .DESCRIPTION
        Pure predicate: epic_mode must be the JSON boolean true and child_ci the exact string
        integration_only (ordinal). An absent key, a case variant, a non-string child_ci, and an
        epic_mode that is not a boolean all return $false, so every other checkpoint keeps the
        ci_gate evidence check.
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param(
        [Parameter(Mandatory)]
        [AllowNull()]
        $Payload
    )

    if ($Payload -isnot [System.Management.Automation.PSCustomObject]) {
        return $false
    }
    $names = @($Payload.PSObject.Properties.Name)
    if ($names -cnotcontains 'epic_mode' -or $names -cnotcontains 'child_ci') {
        return $false
    }
    $epicMode = $Payload.epic_mode
    $childCi = $Payload.child_ci
    return ($epicMode -is [bool] -and $epicMode -and $childCi -is [string] -and $childCi -ceq 'integration_only')
}

function Get-CompletionLocalQcGateMissing {
    <#
    .SYNOPSIS
        Returns the missing local_qc_gate evidence of an opted-out epic child (issue #1233).
    .DESCRIPTION
        Pure check used in place of the ci_gate evidence check: local_qc_gate must be an object
        whose conclusion is exactly success and whose head_sha and evidence_path are non-empty
        strings. An empty list means the evidence is present.
    #>
    [CmdletBinding()]
    [OutputType([string[]])]
    param(
        [Parameter(Mandatory)]
        [AllowNull()]
        $Payload
    )

    $gate = $null
    if ($Payload -is [System.Management.Automation.PSCustomObject] -and (@($Payload.PSObject.Properties.Name) -ccontains 'local_qc_gate')) {
        $gate = $Payload.local_qc_gate
    }
    if ($gate -isnot [System.Management.Automation.PSCustomObject]) {
        return [string[]]@('local_qc_gate (object with conclusion == "success" and non-empty head_sha and evidence_path)')
    }

    $missing = [System.Collections.Generic.List[string]]::new()
    $names = @($gate.PSObject.Properties.Name)
    $conclusion = if ($names -ccontains 'conclusion') { $gate.conclusion } else { $null }
    if (-not ($conclusion -is [string] -and $conclusion -ceq 'success')) {
        $missing.Add('local_qc_gate.conclusion == "success"')
    }
    foreach ($field in @('head_sha', 'evidence_path')) {
        $value = if ($names -ccontains $field) { $gate.$field } else { $null }
        if ($null -eq $value -or [string]::IsNullOrWhiteSpace([string]$value)) {
            $missing.Add("local_qc_gate.$field")
        }
    }
    return [string[]]$missing.ToArray()
}

function Get-EditReplaceAllFlag {
    <#
    .SYNOPSIS
        Returns the boolean value of the replace_all property of an Edit tool input.
    .DESCRIPTION
        Returns $false when the tool input is null or has no replace_all property.
        Returns the value when it is already a boolean. Returns $true for a string
        whose trimmed, case-insensitive value is 'true'. Returns $false for every
        other value. No [bool] cast is used because [bool]'false' is $true in
        PowerShell.
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param(
        [Parameter(Mandatory)]
        [AllowNull()]
        $ToolInput
    )

    if ($null -eq $ToolInput -or -not ($ToolInput.PSObject.Properties.Name -contains 'replace_all')) {
        return $false
    }

    $value = $ToolInput.replace_all
    if ($value -is [bool]) {
        return $value
    }
    if ($value -is [string]) {
        return $value.Trim() -ieq 'true'
    }
    return $false
}

function Invoke-SingleOccurrenceEdit {
    <#
    .SYNOPSIS
        Applies an old_string to new_string patch to a text in memory and reports
        a failure cause when the patch cannot be applied unambiguously.
    .DESCRIPTION
        Pure function with no I/O. Normalizes CRLF to LF in all three strings. An
        empty OldString yields Failure 'no-old_string'. Zero ordinal occurrences
        yield Failure 'old_string-not-found'. When ReplaceAll is true every
        occurrence is replaced by ordinal String.Replace. Otherwise a second
        ordinal search that starts after the end of the first match yields Failure
        'old_string-ambiguous' when it finds a match (overlapping candidates are
        counted once), and no match yields a single splice by Substring. No regular
        expression is used, so a '$' in NewString stays literal. Returns an object
        with Content and Failure; Content is $null on failure and Failure is $null
        on success.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory)]
        [AllowNull()]
        [AllowEmptyString()]
        [string] $Text,

        [Parameter(Mandatory)]
        [AllowNull()]
        [AllowEmptyString()]
        [string] $OldString,

        [Parameter(Mandatory)]
        [AllowNull()]
        [AllowEmptyString()]
        [string] $NewString,

        [Parameter(Mandatory = $false)]
        [bool] $ReplaceAll = $false
    )

    $normalizedText = $Text.Replace("`r`n", "`n")
    $normalizedOld = $OldString.Replace("`r`n", "`n")
    $normalizedNew = $NewString.Replace("`r`n", "`n")

    if ($normalizedOld.Length -eq 0) {
        return [pscustomobject]@{ Content = $null; Failure = 'no-old_string' }
    }

    $comparison = [System.StringComparison]::Ordinal
    $firstIndex = $normalizedText.IndexOf($normalizedOld, $comparison)
    if ($firstIndex -lt 0) {
        return [pscustomobject]@{ Content = $null; Failure = 'old_string-not-found' }
    }

    if ($ReplaceAll) {
        return [pscustomobject]@{ Content = $normalizedText.Replace($normalizedOld, $normalizedNew); Failure = $null }
    }

    $afterFirst = $firstIndex + $normalizedOld.Length
    if ($normalizedText.IndexOf($normalizedOld, $afterFirst, $comparison) -ge 0) {
        return [pscustomobject]@{ Content = $null; Failure = 'old_string-ambiguous' }
    }

    $spliced = $normalizedText.Substring(0, $firstIndex) + $normalizedNew + $normalizedText.Substring($afterFirst)
    return [pscustomobject]@{ Content = $spliced; Failure = $null }
}

function Test-CompletionFastMode {
    <#
    .SYNOPSIS
        Returns $true when a checkpoint is a fast-mode epic child (issue #1246).
    .DESCRIPTION
        Pure predicate: Test-CompletionChildCiIntegrationOnly holds and fast_mode is the JSON
        boolean true (ordinal key). A fast-mode child merges into its integration branch without a
        pull request, so the completion-consistency hook does not require its pr_gate evidence.
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param(
        [Parameter(Mandatory)]
        [AllowNull()]
        $Payload
    )

    if (-not (Test-CompletionChildCiIntegrationOnly -Payload $Payload)) {
        return $false
    }
    if (@($Payload.PSObject.Properties.Name) -cnotcontains 'fast_mode') {
        return $false
    }
    $fastMode = $Payload.fast_mode
    return ($fastMode -is [bool] -and $fastMode)
}
