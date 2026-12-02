#Requires -Version 7.0
<#
.SYNOPSIS
    Coverage parsing, the CI merge-base baseline result, and the head-against-baseline comparison of
    the runtime-tiered test cadence (issue #1244, rules BL and T6-3).
.DESCRIPTION
    Pure functions over report texts handed in by the caller; no file, network, or clock access.
#>

Set-StrictMode -Version Latest

$script:LineThreshold = 85
$script:BranchThreshold = 75
$script:CompareOrder = @('COMPARE_NEW_FAILURE', 'COMPARE_FILE_COVERAGE_DROP', 'COMPARE_REPO_COVERAGE_DROP', 'COMPARE_BELOW_THRESHOLD')

function ConvertTo-TestCadenceCoveragePath {
    # .SYNOPSIS
    #   Normalize a coverage report path to a repository-relative forward-slash path (a leading .claude/worktrees/<name>/ prefix is removed).
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][string] $Path)
    $slashed = $Path.Replace('\', '/').TrimStart('/')
    if ($slashed -match '^\.claude/worktrees/[^/]+/(?<rest>.+)$') { $slashed = $Matches['rest'] }
    return $slashed
}

function Get-TestCadencePercent {
    <# .SYNOPSIS Return covered / total as a percent rounded to two decimals, or $null when total is zero. #>
    [CmdletBinding()]
    [OutputType([System.Nullable[double]])]
    param([Parameter(Mandatory)][double] $Covered, [Parameter(Mandatory)][double] $Total)
    if ($Total -le 0) { return $null }
    return [math]::Round(100 * $Covered / $Total, 2)
}

function ConvertFrom-TestCadencePesterCoverage {
    <#
    .SYNOPSIS
        Parse a PoshQC JaCoCo coverage text (powershell-coverage.koverage.xml or powershell-coverage.xml).
    .OUTPUTS
        RepoLine and Files (path, line_coverage, branch_coverage null), or $null when the text does not parse.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][AllowEmptyString()][string] $Text)
    $document = [System.Xml.XmlDocument]::new()
    $document.XmlResolver = $null
    try { $document.LoadXml($Text) } catch { return $null }
    $report = $document.DocumentElement
    if ($null -eq $report -or $report.LocalName -ne 'report') { return $null }
    $lineOf = {
        param([System.Xml.XmlElement] $Node)
        $counter = @($Node.SelectNodes("counter[@type='LINE']"))
        if ($counter.Count -eq 0) { return $null }
        Get-TestCadencePercent -Covered ([double] $counter[0].GetAttribute('covered')) -Total ([double] $counter[0].GetAttribute('covered') + [double] $counter[0].GetAttribute('missed'))
    }
    $files = [System.Collections.Generic.List[object]]::new()
    # One entry per sourcefile under its package directory.
    foreach ($package in @($report.SelectNodes('package'))) {
        foreach ($source in @($package.SelectNodes('sourcefile'))) {
            $path = ConvertTo-TestCadenceCoveragePath -Path ($package.GetAttribute('name') + '/' + $source.GetAttribute('name'))
            $files.Add([ordered]@{ path = $path; line_coverage = (& $lineOf $source); branch_coverage = $null })
        }
    }
    return [pscustomobject]@{ RepoLine = (& $lineOf $report); RepoBranch = $null; Files = $files.ToArray() }
}

function ConvertFrom-TestCadencePythonCoverage {
    <#
    .SYNOPSIS
        Parse a coverage.py JSON report (coverage.json of the python-coverage artifact).
    .OUTPUTS
        RepoLine, RepoBranch, and Files (path, line_coverage, branch_coverage), or $null when the text does not parse.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][AllowEmptyString()][string] $Text)
    try { $report = ConvertFrom-Json -InputObject $Text -AsHashtable -ErrorAction Stop } catch { return $null }
    if (-not ($report -is [System.Collections.IDictionary]) -or -not ($report['totals'] -is [System.Collections.IDictionary]) -or -not ($report['files'] -is [System.Collections.IDictionary])) { return $null }
    $figures = {
        param([System.Collections.IDictionary] $Summary)
        , @((Get-TestCadencePercent -Covered ([double] $Summary['covered_lines']) -Total ([double] $Summary['num_statements'])), (Get-TestCadencePercent -Covered ([double] $Summary['covered_branches']) -Total ([double] $Summary['num_branches'])))
    }
    $files = [System.Collections.Generic.List[object]]::new()
    # One entry per measured file, with the line and branch figures of its summary.
    foreach ($name in @($report['files'].Keys)) {
        $summary = $report['files'][$name]['summary']
        if (-not ($summary -is [System.Collections.IDictionary])) { return $null }
        $pair = & $figures $summary
        $files.Add([ordered]@{ path = (ConvertTo-TestCadenceCoveragePath -Path $name); line_coverage = $pair[0]; branch_coverage = $pair[1] })
    }
    $totals = & $figures $report['totals']
    return [pscustomobject]@{ RepoLine = $totals[0]; RepoBranch = $totals[1]; Files = $files.ToArray() }
}

function Get-TestCadenceJUnitCount {
    # .SYNOPSIS
    #   Sum passed and failed test counts over JUnit texts, or return $null when a text does not parse.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][AllowEmptyCollection()][string[]] $Text)
    $passed = 0; $failed = 0
    # Each testsuite contributes tests minus failures, errors, and skipped to passed, and failures plus errors to failed.
    foreach ($item in $Text) {
        $document = [System.Xml.XmlDocument]::new()
        try { $document.LoadXml($item) } catch { return $null }
        foreach ($suite in @($document.SelectNodes('//testsuite'))) {
            $tests = [int] $suite.GetAttribute('tests'); $failures = [int] ('0' + $suite.GetAttribute('failures')); $errors = [int] ('0' + $suite.GetAttribute('errors')); $skipped = [int] ('0' + $suite.GetAttribute('skipped'))
            $passed += $tests - $failures - $errors - $skipped; $failed += $failures + $errors
        }
    }
    return [pscustomobject]@{ Passed = $passed; Failed = $failed }
}

function Get-TestCadenceBaselineResult {
    <#
    .SYNOPSIS
        Return the baseline suite result of rules BL-2 and BL-3.
    .PARAMETER RunId
        The green merge-base push run, or $null when none exists (BASELINE_NO_GREEN_RUN).
    .PARAMETER ArtifactState
        present, expired (BASELINE_ARTIFACT_EXPIRED), or missing (BASELINE_ARTIFACT_MISSING); Jest suites always pass missing.
    .PARAMETER CoverageText
        The per-file coverage file text, or $null when the artifact holds none (BASELINE_COVERAGE_ABSENT).
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [Parameter(Mandatory)][string] $Suite,
        [AllowNull()][object] $RunId,
        [Parameter(Mandatory)][ValidateSet('present', 'expired', 'missing')][string] $ArtifactState,
        [AllowEmptyCollection()][string[]] $JUnitText = @(),
        [AllowNull()][string] $CoverageText
    )
    $result = [ordered]@{ suite = $Suite; source = 'local-fallback'; reason = 'CI_BASELINE_UNAVAILABLE'; detail = $null; run_id = $RunId; tests_passed = $null; tests_failed = $null; repo_line_coverage = $null; repo_branch_coverage = $null; files = @() }
    # Fallback order: no green run, then the artifact state, then the coverage file, then parsing.
    if ($null -eq $RunId) { $result.detail = 'BASELINE_NO_GREEN_RUN'; return $result }
    if ($ArtifactState -eq 'expired') { $result.detail = 'BASELINE_ARTIFACT_EXPIRED'; return $result }
    if ($ArtifactState -eq 'missing') { $result.detail = 'BASELINE_ARTIFACT_MISSING'; return $result }
    if ([string]::IsNullOrEmpty($CoverageText)) { $result.detail = 'BASELINE_COVERAGE_ABSENT'; return $result }
    $coverage = if ($Suite -eq 'pester') { ConvertFrom-TestCadencePesterCoverage -Text $CoverageText } else { ConvertFrom-TestCadencePythonCoverage -Text $CoverageText }
    $counts = Get-TestCadenceJUnitCount -Text $JUnitText
    if ($null -eq $coverage -or $null -eq $counts -or $JUnitText.Count -eq 0) { $result.detail = 'BASELINE_UNPARSEABLE'; return $result }
    $result.source = 'ci-merge-base'; $result.reason = 'CI_BASELINE_OK'
    $result.tests_passed = $counts.Passed; $result.tests_failed = $counts.Failed
    $result.repo_line_coverage = $coverage.RepoLine; $result.repo_branch_coverage = $coverage.RepoBranch
    $result.files = $coverage.Files
    return $result
}

function ConvertFrom-TestCadenceBaselineEvidence {
    # .SYNOPSIS
    #   Return the baseline suite results recorded on the Result JSON: line of a ci-baseline evidence body, or $null when the line is absent or unreadable.
    [CmdletBinding()]
    [OutputType([object[]])]
    param([Parameter(Mandatory)][AllowEmptyString()][string] $Text)
    $line = @($Text -split "`r?`n" | Where-Object { $_.StartsWith('Result JSON:', [System.StringComparison]::Ordinal) })
    if ($line.Count -ne 1) { return $null }
    try { $parsed = ConvertFrom-Json -InputObject $line[0].Substring('Result JSON:'.Length).Trim() -AsHashtable -ErrorAction Stop } catch { return $null }
    if (-not ($parsed -is [System.Collections.IDictionary]) -or -not ($parsed['suites'] -is [System.Collections.IList])) { return $null }
    return , @($parsed['suites'])
}

function Compare-TestCadenceCoverage {
    <#
    .SYNOPSIS
        Compare head results with a baseline suite result (rules BL-5 and T6-3).
    .DESCRIPTION
        A baseline whose source is local-fallback, or a missing head, gives not-run with
        COMPARE_ARTIFACT_MISSING (DEC-59): the remediation is the local full run with coverage. Otherwise
        the comparison reports a new failing test, a per-file or repository-wide drop, and changed or new
        files below 85 percent line or 75 percent branch coverage; branch figures are null for pester.
    .PARAMETER Head
        An object with tests_failed, repo_line_coverage, repo_branch_coverage, and files, or $null.
    .PARAMETER ChangedPath
        Repository-relative paths held to the thresholds in addition to every file absent from the baseline.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [Parameter(Mandatory)][System.Collections.IDictionary] $Baseline,
        [AllowNull()][System.Collections.IDictionary] $Head,
        [AllowEmptyCollection()][string[]] $ChangedPath = @()
    )
    $result = [ordered]@{ suite = $Baseline['suite']; status = 'pass'; reasons = @('COMPARE_OK'); findings = @() }
    if ($null -eq $Head -or $Baseline['source'] -ne 'ci-merge-base') { $result.status = 'not-run'; $result.reasons = @('COMPARE_ARTIFACT_MISSING'); return $result }
    $findings = [System.Collections.Generic.List[object]]::new()
    $add = { param([string] $Reason, [string] $Path, [string] $Rule, [object] $Before, [object] $After) $findings.Add([ordered]@{ reason = $Reason; path = $Path; rule = $Rule; baseline = $Before; head = $After }) }
    if ([int] $Head['tests_failed'] -gt [int] $Baseline['tests_failed']) { & $add 'COMPARE_NEW_FAILURE' 'repo-wide' 'tests_failed' $Baseline['tests_failed'] $Head['tests_failed'] }
    $baselineFiles = @{}
    foreach ($file in @($Baseline['files'])) { $baselineFiles[[string] $file['path']] = $file }
    $changed = [System.Collections.Generic.HashSet[string]]::new([string[]] @($ChangedPath | Where-Object { -not [string]::IsNullOrEmpty($_) } | ForEach-Object { $_.Replace('\', '/') }), [System.StringComparer]::OrdinalIgnoreCase)
    # Per-file checks: a drop against the baseline figure, then the thresholds for changed and new files.
    foreach ($file in @($Head['files'])) {
        $path = [string] $file['path']
        $before = $baselineFiles[$path]
        foreach ($metric in @(@('line_coverage', $script:LineThreshold), @('branch_coverage', $script:BranchThreshold))) {
            $after = $file[$metric[0]]
            if ($null -eq $after) { continue }
            if ($null -ne $before -and $null -ne $before[$metric[0]] -and [double] $after -lt [double] $before[$metric[0]]) { & $add 'COMPARE_FILE_COVERAGE_DROP' $path $metric[0] $before[$metric[0]] $after }
            if (($null -eq $before -or $changed.Contains($path)) -and [double] $after -lt $metric[1]) { & $add 'COMPARE_BELOW_THRESHOLD' $path $metric[0] $(if ($null -eq $before) { $null } else { $before[$metric[0]] }) $after }
        }
    }
    foreach ($metric in 'repo_line_coverage', 'repo_branch_coverage') {
        if ($null -ne $Head[$metric] -and $null -ne $Baseline[$metric] -and [double] $Head[$metric] -lt [double] $Baseline[$metric]) { & $add 'COMPARE_REPO_COVERAGE_DROP' 'repo-wide' $metric $Baseline[$metric] $Head[$metric] }
    }
    if ($findings.Count -eq 0) { return $result }
    $result.status = 'fail'
    $result.reasons = @($script:CompareOrder | Where-Object { $reason = $_; @($findings | Where-Object { $_.reason -eq $reason }).Count -gt 0 })
    $result.findings = @($findings | ForEach-Object { [ordered]@{ path = $_.path; rule = $_.rule; baseline = $_.baseline; head = $_.head } })
    return $result
}

Export-ModuleMember -Function ConvertTo-TestCadenceCoveragePath, ConvertFrom-TestCadencePesterCoverage, ConvertFrom-TestCadencePythonCoverage, Get-TestCadenceJUnitCount, Get-TestCadenceBaselineResult, ConvertFrom-TestCadenceBaselineEvidence, Compare-TestCadenceCoverage
