#Requires -Version 7.0
<#
.SYNOPSIS
    The three diagnostic checks of the runtime-tiered test cadence (issue #1244, rule DG): parallel
    workers, integration and golden lanes, and outlier test files.
.DESCRIPTION
    The checks read CI JUnit text handed to them through seams; they read no clock and run no test.
    The lane classifier is the launcher's own (Get-TestExecutionPolicy and Get-TestExecutionExcludedLane
    of test-execution-policy.ps1), loaded from .claude/hooks or .codex/hooks by the candidate-folder
    lookup that Invoke-TestSuiteLauncher uses.
#>

Set-StrictMode -Version Latest

$ScriptRoot = $PSScriptRoot
$script:RepositoryRoot = Split-Path -Path (Split-Path -Path (Split-Path -Path (Split-Path -Path $ScriptRoot -Parent) -Parent) -Parent) -Parent
# Load the launcher's lane classifier from the first candidate folder that holds it.
foreach ($candidateFolder in @('.claude/hooks', '.codex/hooks')) {
    $helperPath = Join-Path -Path $script:RepositoryRoot -ChildPath "$candidateFolder/test-execution-policy.ps1"
    if (Test-Path -LiteralPath $helperPath) { . $helperPath; break }
}

function ConvertTo-TestCadenceJUnitPath {
    # .SYNOPSIS
    #   Map a JUnit path (a CI runner workspace path or a relative path) to a repository-relative path, or $null.
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][AllowEmptyString()][string] $Path)
    if ([string]::IsNullOrWhiteSpace($Path)) { return $null }
    $slashed = $Path.Replace('\', '/')
    # Routing table: a GitHub runner workspace (Windows D:/a/<repo>/<repo>/ or Linux /home/<runner>/work/<repo>/<repo>/) is stripped; another rooted path is unmappable.
    if ($slashed -match '^(?:[A-Za-z]:)?/(?:a|home/runner/work)/[^/]+/[^/]+/(?<rest>.+)$') { return $Matches['rest'] }
    if ($slashed.StartsWith('/') -or $slashed -match '^[A-Za-z]:') { return $null }
    return $slashed.TrimStart('.', '/')
}

function ConvertFrom-TestCadenceJUnit {
    <#
    .SYNOPSIS
        Parse one JUnit text into per-file entries (Path, Seconds) and its test count.
    .DESCRIPTION
        Pester: one entry per testsuite (name is the test file path; time is the file time). pytest:
        testcase classname is a dotted module path, mapped to tests/.../name.py, and time is summed per
        module. Path is $null for an entry that cannot be mapped. A text whose root is not testsuites or
        testsuite returns $null (it is not JUnit).
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][AllowEmptyString()][string] $Text, [Parameter(Mandatory)][ValidateSet('pester', 'pytest')][string] $Runner)
    $document = [System.Xml.XmlDocument]::new()
    try { $document.LoadXml($Text) } catch { return $null }
    $rootName = $document.DocumentElement.LocalName
    if ($rootName -ne 'testsuites' -and $rootName -ne 'testsuite') { return $null }
    $suites = @($document.SelectNodes('//testsuite'))
    $tests = 0
    foreach ($suite in $suites) { $tests += [int] $suite.GetAttribute('tests') }
    $entries = [System.Collections.Generic.List[object]]::new()
    if ($Runner -eq 'pester') {
        foreach ($suite in $suites) { $entries.Add([pscustomobject]@{ Path = (ConvertTo-TestCadenceJUnitPath -Path $suite.GetAttribute('name')); Seconds = [double]::Parse('0' + $suite.GetAttribute('time'), [System.Globalization.CultureInfo]::InvariantCulture) }) }
    } else {
        $byModule = [ordered]@{}
        # Sum testcase time per dotted module; a testcase without a classname cannot be mapped.
        foreach ($case in @($document.SelectNodes('//testcase'))) {
            $className = $case.GetAttribute('classname')
            $key = if ([string]::IsNullOrWhiteSpace($className)) { '' } else { ($className -replace '\.', '/') + '.py' }
            if (-not $byModule.Contains($key)) { $byModule[$key] = 0.0 }
            $byModule[$key] += [double]::Parse('0' + $case.GetAttribute('time'), [System.Globalization.CultureInfo]::InvariantCulture)
        }
        foreach ($key in $byModule.Keys) { $entries.Add([pscustomobject]@{ Path = $(if ($key -eq '') { $null } else { $key }); Seconds = $byModule[$key] }) }
    }
    return [pscustomobject]@{ Tests = $tests; Entries = $entries.ToArray() }
}

function Get-TestCadenceCheckResult {
    <# .SYNOPSIS Build one diagnose check object (rule RO) with the fields of its check. #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][ValidateSet('parallel', 'lanes', 'outliers')][string] $Check, [Parameter(Mandatory)][string] $Status, [Parameter(Mandatory)][string] $Reason, [AllowEmptyCollection()][object[]] $Files = @())
    $result = [ordered]@{ check = $Check; status = $Status; reason = $Reason; files = @($Files) }
    if ($Check -eq 'parallel') { $result.worker_count = $null; $result.shard_count = $null }
    if ($Check -eq 'outliers') { $result.median_seconds = $null; $result.threshold_seconds = $null }
    return $result
}

function Test-TestCadenceParallel {
    <#
    .SYNOPSIS
        DG-2: pass when more than one shard JUnit file of the suite has tests > 0.
    .PARAMETER JUnit
        The parsed JUnit files of the suite (ConvertFrom-TestCadenceJUnit results).
    .PARAMETER ShardCount
        Informational count of shard-files.json files, or $null.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][AllowEmptyCollection()][object[]] $JUnit, [AllowNull()][object] $ShardCount)
    if ($JUnit.Count -eq 0) { $result = Get-TestCadenceCheckResult -Check 'parallel' -Status 'fail' -Reason 'DIAGNOSTIC_NO_JUNIT'; $result.shard_count = $ShardCount; return $result }
    $workers = @($JUnit | Where-Object { $_.Tests -gt 0 }).Count
    $result = if ($workers -gt 1) { Get-TestCadenceCheckResult -Check 'parallel' -Status 'pass' -Reason 'PARALLEL_OK' } else { Get-TestCadenceCheckResult -Check 'parallel' -Status 'fail' -Reason 'DIAGNOSTIC_SINGLE_WORKER' }
    $result.worker_count = $workers
    $result.shard_count = $ShardCount
    return $result
}

function Get-TestCadenceTaggedLane {
    <# .SYNOPSIS Return the first lane whose Pester tag or pytest marker the file text carries, or $null. #>
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][string] $Text, [Parameter(Mandatory)][ValidateSet('pester', 'pytest')][string] $Runner, [Parameter(Mandatory)][AllowEmptyCollection()][object[]] $Lane)
    if ([string]::IsNullOrEmpty($Text)) { return $null }
    # Pester tags appear in a -Tag argument; pytest markers appear as pytest.mark.<marker>.
    foreach ($item in $Lane) {
        if ($Runner -eq 'pester') {
            foreach ($tag in @($item.Lane['pesterTags'])) { if ($Text -match ('-Tags?\b[^\r\n]*[''"]' + [regex]::Escape($tag) + '[''"]')) { return [string] $item.Name } }
        } else {
            foreach ($marker in @($item.Lane['pytestMarkers'])) { if ($Text -cmatch ('pytest\.mark\.' + [regex]::Escape($marker) + '\b')) { return [string] $item.Name } }
        }
    }
    return $null
}

function Test-TestCadenceLanes {
    <#
    .SYNOPSIS
        DG-3: fail when a CI unit JUnit file is in an excluded lane (file-name suffix, Pester tag, or pytest marker).
    .PARAMETER ReadText
        Script block taking a repository-relative path and returning its text or $null; reads
        config/test-execution-policy.json for the classifier and each test file for tags and markers.
    #>
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseSingularNouns', '', Justification = 'The name is fixed by the issue #1244 plan contract (task P1-T3); it names the lanes check of rule DG-3.')]
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][AllowEmptyCollection()][object[]] $JUnit, [Parameter(Mandatory)][ValidateSet('pester', 'pytest')][string] $Runner, [Parameter(Mandatory)][scriptblock] $ReadText)
    if ($JUnit.Count -eq 0) { return (Get-TestCadenceCheckResult -Check 'lanes' -Status 'fail' -Reason 'DIAGNOSTIC_NO_JUNIT') }
    $policyText = & $ReadText 'config/test-execution-policy.json'
    $policy = Get-TestExecutionPolicy -ReadText { $policyText }.GetNewClosure()
    $lanes = @(Get-TestExecutionExcludedLane -Policy $policy)
    $entries = @($JUnit | ForEach-Object { $_.Entries })
    if (@($entries | Where-Object { $null -eq $_.Path }).Count -gt 0) { return (Get-TestCadenceCheckResult -Check 'lanes' -Status 'fail' -Reason 'DIAGNOSTIC_UNMAPPED_FILE') }
    $files = [System.Collections.Generic.List[object]]::new()
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    # A file joins the lane set by its name suffix (ordinal ignore-case, as the classifier compares) or by a tag or marker read statically.
    foreach ($entry in $entries) {
        if (-not $seen.Add($entry.Path)) { continue }
        $fileName = $entry.Path.Substring($entry.Path.LastIndexOf('/') + 1)
        $lane = $null
        foreach ($item in $lanes) {
            if (@($item.Lane['fileNameSuffixes'] | Where-Object { $fileName.EndsWith([string] $_, [System.StringComparison]::OrdinalIgnoreCase) }).Count -gt 0) { $lane = [string] $item.Name; break }
        }
        if ($null -eq $lane) { $lane = Get-TestCadenceTaggedLane -Text (& $ReadText $entry.Path) -Runner $Runner -Lane $lanes }
        if ($null -ne $lane) { $files.Add([ordered]@{ path = $entry.Path; lane = $lane }) }
    }
    if ($files.Count -gt 0) { return (Get-TestCadenceCheckResult -Check 'lanes' -Status 'fail' -Reason 'DIAGNOSTIC_LANE_IN_UNIT_RUN' -Files $files.ToArray()) }
    return (Get-TestCadenceCheckResult -Check 'lanes' -Status 'pass' -Reason 'LANES_OK')
}

function Test-TestCadenceOutliers {
    <#
    .SYNOPSIS
        DG-4: fail when a file's time is strictly greater than max(medianMultiplier x median, floorSeconds).
    .DESCRIPTION
        Per-file time sums every entry of the same path across the shard JUnit files. The median of an
        even count is the mean of the two middle values; a file at exactly the threshold is not an outlier.
    #>
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseSingularNouns', '', Justification = 'The name is fixed by the issue #1244 plan contract (task P1-T3); it names the outliers check of rule DG-4.')]
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][AllowEmptyCollection()][object[]] $JUnit, [Parameter(Mandatory)][System.Collections.IDictionary] $Config)
    $times = [ordered]@{}
    # Combine the per-file times of every shard file; an unmapped entry keeps its own key.
    foreach ($entry in @($JUnit | ForEach-Object { $_.Entries })) {
        $key = if ($null -eq $entry.Path) { '(unmapped)' } else { $entry.Path }
        if (-not $times.Contains($key)) { $times[$key] = 0.0 }
        $times[$key] += [double] $entry.Seconds
    }
    if ($times.Count -eq 0) { return (Get-TestCadenceCheckResult -Check 'outliers' -Status 'fail' -Reason 'DIAGNOSTIC_NO_JUNIT') }
    $sorted = @($times.Values | Sort-Object)
    $middle = [int] [math]::Floor($sorted.Count / 2)
    $median = if ($sorted.Count % 2 -eq 1) { [double] $sorted[$middle] } else { ([double] $sorted[$middle - 1] + [double] $sorted[$middle]) / 2 }
    $threshold = [math]::Max([double] $Config['outlier']['medianMultiplier'] * $median, [double] $Config['outlier']['floorSeconds'])
    $files = @($times.Keys | Where-Object { $times[$_] -gt $threshold } | ForEach-Object { [ordered]@{ path = $_; seconds = $times[$_] } })
    $result = if ($files.Count -gt 0) { Get-TestCadenceCheckResult -Check 'outliers' -Status 'fail' -Reason 'DIAGNOSTIC_OUTLIER' -Files $files } else { Get-TestCadenceCheckResult -Check 'outliers' -Status 'pass' -Reason 'OUTLIERS_OK' }
    $result.median_seconds = $median
    $result.threshold_seconds = $threshold
    return $result
}

function Get-TestCadenceLocalRunScope {
    # .SYNOPSIS
    #   Return scope, started_utc, and completed_utc of the launcher run-scope record of a suite (informational), or $null.
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][string] $Suite, [Parameter(Mandatory)][scriptblock] $ReadText)
    $text = & $ReadText "artifacts/test-execution/run-scope.$Suite.json"
    if ([string]::IsNullOrEmpty($text)) { return $null }
    # JsonDocument keeps the instants as their recorded text (ConvertFrom-Json would turn them into DateTime values).
    try { $document = [System.Text.Json.JsonDocument]::Parse([string] $text) } catch { return $null }
    try {
        $value = { param([string] $Key) $property = [System.Text.Json.JsonElement]::new(); if ($document.RootElement.ValueKind -eq [System.Text.Json.JsonValueKind]::Object -and $document.RootElement.TryGetProperty($Key, [ref] $property) -and $property.ValueKind -eq [System.Text.Json.JsonValueKind]::String) { $property.GetString() } else { $null } }
        $scope = & $value 'scope'
        if (@('full', 'selection') -cnotcontains $scope) { return $null }
        return [ordered]@{ scope = $scope; started_utc = (& $value 'started_utc'); completed_utc = (& $value 'completed_utc') }
    } finally { $document.Dispose() }
}

function Invoke-TestCadenceDiagnose {
    <#
    .SYNOPSIS
        Run the parallel, lanes, and outliers checks for each suite against the artifacts of one CI run.
    .PARAMETER GetArtifactFile
        Script block taking a suite name and returning that suite's downloaded artifact files as objects
        with Name and Text; it throws when a download, an expired artifact, or gh failed (DG-5).
    .PARAMETER ReadText
        Script block taking a repository-relative path and returning its text or $null.
    .OUTPUTS
        The diagnose result object of rule RO; exit_code is 1 when a suite fails, else 3 when a suite
        is not-run, else 0.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [Parameter(Mandatory)][string[]] $Suite,
        [Parameter(Mandatory)][long] $RunId,
        [Parameter(Mandatory)][System.Collections.IDictionary] $Config,
        [Parameter(Mandatory)][scriptblock] $GetArtifactFile,
        [Parameter(Mandatory)][scriptblock] $ReadText
    )
    $results = [System.Collections.Generic.List[object]]::new()
    # One suite result per requested suite, with the three checks in their fixed order.
    foreach ($name in $Suite) {
        $suiteResult = [ordered]@{ suite = $name; status = 'pass'; reason = 'DIAGNOSTIC_PASSED'; local_run_scope = (Get-TestCadenceLocalRunScope -Suite $name -ReadText $ReadText); checks = @() }
        $runner = if ($name -eq 'pester') { 'pester' } else { 'pytest' }
        $entry = if ($Config['suites'].Contains($name)) { $Config['suites'][$name] } else { $null }
        $files = [object[]]::new(0)
        $available = $true
        if ($null -ne $entry -and @($entry['junitArtifacts']).Count -gt 0) {
            try { $files = @(& $GetArtifactFile $name | ForEach-Object { $_ }) } catch { $available = $false }
        }
        if (-not $available) {
            $suiteResult.status = 'not-run'; $suiteResult.reason = 'DIAGNOSTIC_ARTIFACTS_UNAVAILABLE'
            $suiteResult.checks = @('parallel', 'lanes', 'outliers' | ForEach-Object { Get-TestCadenceCheckResult -Check $_ -Status 'not-run' -Reason 'DIAGNOSTIC_ARTIFACTS_UNAVAILABLE' })
            $results.Add($suiteResult); continue
        }
        $junit = @($files | Where-Object { $_.Name -like '*.xml' } | ForEach-Object { ConvertFrom-TestCadenceJUnit -Text ([string] $_.Text) -Runner $(if ($runner -eq 'pester') { 'pester' } else { 'pytest' }) } | Where-Object { $null -ne $_ })
        $shardFiles = @($files | Where-Object { $_.Name -like '*shard-files.json' }).Count
        $shardCount = if ($shardFiles -gt 0) { $shardFiles } else { $null }
        $suiteResult.checks = @(
            (Test-TestCadenceParallel -JUnit $junit -ShardCount $shardCount),
            (Test-TestCadenceLanes -JUnit $junit -Runner $runner -ReadText $ReadText),
            (Test-TestCadenceOutliers -JUnit $junit -Config $Config)
        )
        if (@($suiteResult.checks | Where-Object { $_.status -eq 'fail' }).Count -gt 0) { $suiteResult.status = 'fail'; $suiteResult.reason = 'DIAGNOSTIC_FAILED' }
        $results.Add($suiteResult)
    }
    $exit = 0
    if (@($results | Where-Object { $_.status -eq 'fail' }).Count -gt 0) { $exit = 1 } elseif (@($results | Where-Object { $_.status -eq 'not-run' }).Count -gt 0) { $exit = 3 }
    return [ordered]@{ schema_version = 1; command = 'diagnose'; exit_code = $exit; errors = @(); run_id = $RunId; suites = $results.ToArray() }
}

Export-ModuleMember -Function ConvertTo-TestCadenceJUnitPath, ConvertFrom-TestCadenceJUnit, Test-TestCadenceParallel, Test-TestCadenceLanes, Test-TestCadenceOutliers, Get-TestCadenceLocalRunScope, Invoke-TestCadenceDiagnose
