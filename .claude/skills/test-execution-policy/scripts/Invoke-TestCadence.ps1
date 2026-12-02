#Requires -Version 7.0
<#
.SYNOPSIS
    Entry script of the runtime-tiered test cadence (issue #1244): refresh, resolve, diagnose, baseline,
    compare, and restart-decision.
.DESCRIPTION
    Prints exactly one JSON object (or, with -Format evidence, the evidence Markdown body) and exits
    with the command's exit code (rule EX). gh and git run only through Invoke-TestCadenceGhExe and
    Invoke-TestCadenceGitExe; files are read and written only through Read-TestCadenceText,
    Read-TestCadenceDirectory, and Write-TestCadenceText. Dot-sourcing the script defines the functions
    and runs nothing.
.EXAMPLE
    pwsh -NoProfile -File .claude/skills/test-execution-policy/scripts/Invoke-TestCadence.ps1 resolve -Suite pester,pytest -Runtime claude -Format evidence
#>
[CmdletBinding()]
param(
    [Parameter(Position = 0)][string] $Command,
    [string[]] $Suite,
    [string] $Runtime,
    [string] $ChildCi = 'full',
    [switch] $FastMode,
    [string] $RecordPath = 'artifacts/test-cadence/ci-timings.json',
    [string] $ConfigPath = 'config/test-cadence.json',
    [long] $RunId,
    [string] $BaselineEvidence,
    [long] $HeadRunId,
    [switch] $HeadLocal,
    [string[]] $ChangedPath,
    [switch] $MergeOccurred,
    [switch] $Doubt,
    [string] $FeatureFolder,
    [ValidateSet('json', 'evidence')][string] $Format = 'json'
)

Set-StrictMode -Version Latest
Import-Module (Join-Path -Path $PSScriptRoot -ChildPath 'TestCadenceTier.psm1') -Force
Import-Module (Join-Path -Path $PSScriptRoot -ChildPath 'TestCadenceDiagnostic.psm1') -Force
Import-Module (Join-Path -Path $PSScriptRoot -ChildPath 'TestCadenceCoverage.psm1') -Force
$ScriptRoot = $PSScriptRoot
$script:RepositoryRoot = Split-Path -Path (Split-Path -Path (Split-Path -Path (Split-Path -Path $ScriptRoot -Parent) -Parent) -Parent) -Parent

function Invoke-TestCadenceGhExe {
    <# .SYNOPSIS Wrapper seam for gh; returns ExitCode and Output text. #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][string[]] $GhArgs)
    $output = & gh @GhArgs 2>&1
    return [pscustomobject]@{ ExitCode = $LASTEXITCODE; Output = (@($output) -join "`n") }
}

function Invoke-TestCadenceGitExe {
    <# .SYNOPSIS Wrapper seam for git; returns ExitCode and Output text. #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][string[]] $GitArgs)
    $output = & git @GitArgs 2>&1
    return [pscustomobject]@{ ExitCode = $LASTEXITCODE; Output = (@($output) -join "`n") }
}

function Read-TestCadenceText {
    <# .SYNOPSIS Reader seam: return the text of a repository-relative file, or $null when it is absent. #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][string] $Path)
    $full = Join-Path -Path $script:RepositoryRoot -ChildPath $Path
    if (-not (Test-Path -LiteralPath $full -PathType Leaf)) { return $null }
    return [System.IO.File]::ReadAllText($full)
}

function Read-TestCadenceDirectory {
    <# .SYNOPSIS Reader seam: return Name (relative to the directory, forward slashes) and Text of each file below a repository-relative directory. #>
    [CmdletBinding()]
    [OutputType([object[]])]
    param([Parameter(Mandatory)][string] $Path)
    $full = Join-Path -Path $script:RepositoryRoot -ChildPath $Path
    if (-not (Test-Path -LiteralPath $full -PathType Container)) { return , @() }
    $base = (Resolve-Path -LiteralPath $full).ProviderPath
    return , @(Get-ChildItem -LiteralPath $base -File -Recurse | ForEach-Object { [pscustomobject]@{ Name = $_.FullName.Substring($base.Length).TrimStart('\', '/').Replace('\', '/'); Text = [System.IO.File]::ReadAllText($_.FullName) } })
}

function Write-TestCadenceText {
    <# .SYNOPSIS Writer seam: write the full text of a repository-relative file in one call. #>
    [CmdletBinding()]
    param([Parameter(Mandatory)][string] $Path, [Parameter(Mandatory)][string] $Text)
    $full = Join-Path -Path $script:RepositoryRoot -ChildPath $Path
    $directory = Split-Path -Path $full -Parent
    if (-not (Test-Path -LiteralPath $directory)) { [void] (New-Item -ItemType Directory -Path $directory -Force) }
    [System.IO.File]::WriteAllText($full, $Text)
}

function ConvertFrom-TestCadenceGhJson {
    <# .SYNOPSIS Parse gh JSON output as hashtables, or return $null when the call failed or the text does not parse. #>
    [CmdletBinding()]
    [OutputType([object], [object[]])]
    param([Parameter(Mandatory)][pscustomobject] $Result)
    if ($Result.ExitCode -ne 0) { return $null }
    try { return , (ConvertFrom-Json -InputObject $Result.Output -AsHashtable -ErrorAction Stop) } catch { return $null }
}

function Get-TestCadenceConfigResult {
    <# .SYNOPSIS Read and validate the configuration; returns Config or Errors. #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][string] $Path)
    $pathError = Test-TestCadencePathParameter -Name 'ConfigPath' -Value $Path
    if ($null -ne $pathError) { return [pscustomobject]@{ Config = $null; Errors = @($pathError) } }
    $text = Read-TestCadenceText -Path (ConvertTo-TestCadenceRelativePath -Value $Path)
    if ($null -eq $text) { return [pscustomobject]@{ Config = $null; Errors = @('configuration: config/test-cadence.json (or -ConfigPath) is absent.') } }
    $parsed = ConvertFrom-TestCadenceConfig -Text $text
    return [pscustomobject]@{ Config = $parsed.Config; Errors = @($parsed.Errors) }
}

function ConvertTo-TestCadenceUtcText {
    <# .SYNOPSIS Return a gh timestamp value as yyyy-MM-ddTHH:mm:ssZ text (ConvertFrom-Json turns ISO strings into DateTime values), or the value as text. #>
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][object] $Value)
    if ($Value -is [datetime]) { return $Value.ToUniversalTime().ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", [System.Globalization.CultureInfo]::InvariantCulture) }
    return [string] $Value
}

function Get-TestCadenceJobSecond {
    <# .SYNOPSIS Return completedAt minus startedAt of a gh job in whole seconds, or $null when either is absent or the difference is negative. #>
    [CmdletBinding()]
    [OutputType([long])]
    param([Parameter(Mandatory)][System.Collections.IDictionary] $Job)
    $started = ConvertFrom-TestCadenceTimestamp -Text (ConvertTo-TestCadenceUtcText -Value $Job['startedAt'])
    $completed = ConvertFrom-TestCadenceTimestamp -Text (ConvertTo-TestCadenceUtcText -Value $Job['completedAt'])
    if ($null -eq $started -or $null -eq $completed -or $completed -lt $started) { return $null }
    return [long] ($completed - $started).TotalSeconds
}

function Get-TestCadenceQualifiedSuite {
    <# .SYNOPSIS Return the per-suite job list of a run that qualifies (rule TR-3, DEC-43), or $null. #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][AllowEmptyCollection()][object[]] $Job, [Parameter(Mandatory)][System.Collections.IDictionary] $Config)
    if (@($Job | Where-Object { $_['name'] -ceq 'CI full run' -and $_['conclusion'] -ceq 'success' }).Count -eq 0) { return $null }
    $suites = [ordered]@{}
    # Each mapped suite needs one or more matching jobs, all successful with a non-negative duration; the suite value is the maximum.
    foreach ($name in @($Config['suites'].Keys)) {
        $prefix = [string] @($Config['suites'][$name]['jobNamePrefixes'])[0]
        $matching = @($Job | Where-Object { ([string] $_['name']).StartsWith($prefix, [System.StringComparison]::Ordinal) })
        if ($matching.Count -eq 0) { return $null }
        $jobs = [System.Collections.Generic.List[object]]::new()
        foreach ($item in $matching) {
            $seconds = Get-TestCadenceJobSecond -Job $item
            if ($item['conclusion'] -cne 'success' -or $null -eq $seconds) { return $null }
            $jobs.Add([ordered]@{ name = [string] $item['name']; seconds = $seconds })
        }
        $suites[$name] = $jobs.ToArray()
    }
    return $suites
}

function Invoke-TestCadenceRefresh {
    <# .SYNOPSIS Write the timing record from the newest qualifying green main push run (rules TR-3, TR-4). #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][string] $RecordPath, [Parameter(Mandatory)][string] $ConfigPath, [Parameter(Mandatory)][scriptblock] $NowProvider)
    $output = [ordered]@{ schema_version = 1; command = 'refresh'; exit_code = 3; errors = @(); run_id = $null; record_written = $false; reason = 'REFRESH_GH_FAILED' }
    $pathError = Test-TestCadencePathParameter -Name 'RecordPath' -Value $RecordPath
    $configResult = Get-TestCadenceConfigResult -Path $ConfigPath
    if ($null -ne $pathError -or $configResult.Errors.Count -gt 0) { $output.exit_code = 2; $output.errors = @(@($pathError) + $configResult.Errors | Where-Object { $null -ne $_ }); return $output }
    $runs = ConvertFrom-TestCadenceGhJson -Result (Invoke-TestCadenceGhExe -GhArgs @('run', 'list', '--workflow', 'CI', '--branch', 'main', '--event', 'push', '--limit', '20', '--json', 'databaseId,createdAt,event,headBranch,status,conclusion,headSha'))
    if ($null -eq $runs) { return $output }
    $ordered = @(@($runs) | Select-Object -First 20 | Sort-Object -Property @{ Expression = { ConvertTo-TestCadenceUtcText -Value $_['createdAt'] }; Descending = $true }, @{ Expression = { [long] $_['databaseId'] }; Descending = $true })
    # Newest first (createdAt, then the larger databaseId); the first run that qualifies is selected.
    foreach ($run in $ordered) {
        if ($run['event'] -cne 'push' -or $run['headBranch'] -cne 'main' -or $run['status'] -cne 'completed' -or $run['conclusion'] -cne 'success') { continue }
        $view = ConvertFrom-TestCadenceGhJson -Result (Invoke-TestCadenceGhExe -GhArgs @('run', 'view', [string] $run['databaseId'], '--json', 'jobs'))
        if ($null -eq $view) { return $output }
        $suites = Get-TestCadenceQualifiedSuite -Job @($view['jobs']) -Config $configResult.Config
        if ($null -eq $suites) { continue }
        $artifacts = ConvertFrom-TestCadenceGhJson -Result (Invoke-TestCadenceGhExe -GhArgs @('api', "repos/{owner}/{repo}/actions/runs/$($run['databaseId'])/artifacts"))
        if ($null -eq $artifacts) { return $output }
        $record = [ordered]@{ schema_version = 1; workflow = 'CI'; run_id = [long] $run['databaseId']; event = 'push'; branch = 'main'; head_sha = [string] $run['headSha']; run_created_at = (ConvertTo-TestCadenceUtcText -Value $run['createdAt']); recorded_at = (& $NowProvider).ToUniversalTime().ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", [System.Globalization.CultureInfo]::InvariantCulture); suites = [ordered]@{} }
        foreach ($name in $suites.Keys) {
            $artifactName = $configResult.Config['suites'][$name]['perFileCoverageArtifact']
            $present = $null -ne $artifactName -and @(@($artifacts['artifacts']) | Where-Object { $_['name'] -ceq $artifactName -and -not $_['expired'] }).Count -gt 0
            $record.suites[$name] = [ordered]@{ seconds = [long] (@($suites[$name] | ForEach-Object { $_.seconds }) | Measure-Object -Maximum).Maximum; per_file_coverage = $present; jobs = $suites[$name] }
        }
        Write-TestCadenceText -Path (ConvertTo-TestCadenceRelativePath -Value $RecordPath) -Text (ConvertTo-Json -InputObject $record -Depth 6)
        $output.exit_code = 0; $output.run_id = $record.run_id; $output.record_written = $true; $output.reason = 'REFRESH_OK'
        return $output
    }
    $output.reason = 'REFRESH_NO_QUALIFYING_RUN'
    return $output
}

function Get-TestCadenceRunArtifactFile {
    <# .SYNOPSIS Download named artifacts of a run into artifacts/test-cadence/<run>/<suite>/<artifact> (a folder that already holds files is reused, since run artifacts do not change) and return their files, or $null when a download fails. #>
    [CmdletBinding()]
    [OutputType([object[]])]
    param([Parameter(Mandatory)][long] $RunId, [Parameter(Mandatory)][string] $Suite, [Parameter(Mandatory)][AllowEmptyCollection()][string[]] $ArtifactName)
    $files = [System.Collections.Generic.List[object]]::new()
    # Each artifact downloads into its own folder; its files are returned with the artifact name as a prefix.
    foreach ($name in $ArtifactName) {
        $directory = "artifacts/test-cadence/$RunId/$Suite/$name"
        $present = Read-TestCadenceDirectory -Path $directory
        if (@($present).Count -eq 0) {
            $result = Invoke-TestCadenceGhExe -GhArgs @('run', 'download', [string] $RunId, '-n', $name, '-D', $directory)
            if ($result.ExitCode -ne 0) { return $null }
            $present = Read-TestCadenceDirectory -Path $directory
        }
        foreach ($file in $present) { $files.Add([pscustomobject]@{ Name = "$name/$($file.Name)"; Text = $file.Text }) }
    }
    return , $files.ToArray()
}

function Get-TestCadenceSuiteArtifactFile {
    <# .SYNOPSIS Diagnostic artifact seam: download the suite's JUnit artifacts and return their files; throws when a download fails (rule DG-5). #>
    [CmdletBinding()]
    [OutputType([object[]])]
    param([Parameter(Mandatory)][long] $RunId, [Parameter(Mandatory)][string] $Suite, [Parameter(Mandatory)][System.Collections.IDictionary] $Config)
    $files = Get-TestCadenceRunArtifactFile -RunId $RunId -Suite $Suite -ArtifactName @($Config['suites'][$Suite]['junitArtifacts'])
    if ($null -eq $files) { throw "DIAGNOSTIC_ARTIFACTS_UNAVAILABLE: an artifact of suite $Suite could not be downloaded." }
    return $files
}

function Get-TestCadenceRunSuiteResult {
    <# .SYNOPSIS Read one suite's test counts and coverage from the artifacts of a run, in the shape of a baseline suite result (rule BL-2). #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][string] $Suite, [Parameter(Mandatory)][long] $RunId, [Parameter(Mandatory)][System.Collections.IDictionary] $Config)
    $entry = $Config['suites'][$Suite]
    $coverageArtifact = if ($null -ne $entry) { $entry['perFileCoverageArtifact'] } else { $null }
    if ($null -eq $coverageArtifact) { return (Get-TestCadenceBaselineResult -Suite $Suite -RunId $RunId -ArtifactState 'missing') }
    $listing = ConvertFrom-TestCadenceGhJson -Result (Invoke-TestCadenceGhExe -GhArgs @('api', "repos/{owner}/{repo}/actions/runs/$RunId/artifacts"))
    $artifact = @(@($(if ($null -ne $listing) { $listing['artifacts'] } else { @() })) | Where-Object { $_['name'] -ceq $coverageArtifact })
    if ($artifact.Count -eq 0) { return (Get-TestCadenceBaselineResult -Suite $Suite -RunId $RunId -ArtifactState 'missing') }
    if ($artifact[0]['expired']) { return (Get-TestCadenceBaselineResult -Suite $Suite -RunId $RunId -ArtifactState 'expired') }
    $junitArtifacts = if ($Suite -eq 'pester') { @() } else { @($entry['junitArtifacts']) }
    $files = Get-TestCadenceRunArtifactFile -RunId $RunId -Suite $Suite -ArtifactName (@($coverageArtifact) + $junitArtifacts)
    if ($null -eq $files) { return (Get-TestCadenceBaselineResult -Suite $Suite -RunId $RunId -ArtifactState 'missing') }
    $coverageSuffix = if ($Suite -eq 'pester') { 'powershell-coverage.koverage.xml' } else { 'coverage.json' }
    $junitPattern = if ($Suite -eq 'pester') { '*pester-junit*.xml' } else { '*junit*.xml' }
    $coverage = @($files | Where-Object { $_.Name.EndsWith($coverageSuffix, [System.StringComparison]::OrdinalIgnoreCase) })
    $junit = [string[]] @($files | Where-Object { $_.Name -like $junitPattern } | ForEach-Object { [string] $_.Text })
    return (Get-TestCadenceBaselineResult -Suite $Suite -RunId $RunId -ArtifactState 'present' -JUnitText $junit -CoverageText $(if ($coverage.Count -gt 0) { [string] $coverage[0].Text } else { $null }))
}

function Invoke-TestCadenceBaseline {
    <# .SYNOPSIS Locate the newest green push run on the merge base of origin/main and HEAD and read each suite's baseline (rules BL-1 to BL-3). #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][string[]] $Suite, [Parameter(Mandatory)][System.Collections.IDictionary] $Config)
    $mergeBase = Invoke-TestCadenceGitExe -GitArgs @('merge-base', 'origin/main', 'HEAD')
    $sha = if ($mergeBase.ExitCode -eq 0) { $mergeBase.Output.Trim() } else { '' }
    $runId = $null
    $runs = if ($sha -cmatch '^([0-9a-f]{40}|[0-9a-f]{64})$') { ConvertFrom-TestCadenceGhJson -Result (Invoke-TestCadenceGhExe -GhArgs @('run', 'list', '--workflow', 'CI', '--commit', $sha, '--limit', '20', '--json', 'databaseId,createdAt,event,status,conclusion,headSha')) } else { $null }
    $candidates = @(@($runs) | Where-Object { $null -ne $_ -and $_['event'] -ceq 'push' -and $_['status'] -ceq 'completed' -and $_['conclusion'] -ceq 'success' -and $_['headSha'] -ceq $sha } | Sort-Object -Property @{ Expression = { ConvertTo-TestCadenceUtcText -Value $_['createdAt'] }; Descending = $true }, @{ Expression = { [long] $_['databaseId'] }; Descending = $true })
    # The newest candidate whose CI full run job succeeded is the baseline run.
    foreach ($run in $candidates) {
        $view = ConvertFrom-TestCadenceGhJson -Result (Invoke-TestCadenceGhExe -GhArgs @('run', 'view', [string] $run['databaseId'], '--json', 'jobs'))
        if ($null -ne $view -and @(@($view['jobs']) | Where-Object { $_['name'] -ceq 'CI full run' -and $_['conclusion'] -ceq 'success' }).Count -gt 0) { $runId = [long] $run['databaseId']; break }
    }
    $results = @($Suite | ForEach-Object { if ($null -eq $runId) { Get-TestCadenceBaselineResult -Suite $_ -RunId $null -ArtifactState 'missing' } else { Get-TestCadenceRunSuiteResult -Suite $_ -RunId $runId -Config $Config } })
    $exit = if (@($results | Where-Object { $_.source -eq 'local-fallback' }).Count -gt 0) { 3 } else { 0 }
    return [ordered]@{ schema_version = 1; command = 'baseline'; exit_code = $exit; errors = @(); merge_base = $sha; suites = $results }
}

function Get-TestCadenceLocalSuiteResult {
    <# .SYNOPSIS Read one suite's local coverage outputs (artifacts/pester or artifacts/python) as a head result, or $null when absent. #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][string] $Suite)
    $paths = if ($Suite -eq 'pester') { @('artifacts/pester/pester-junit.xml', 'artifacts/pester/powershell-coverage.xml') } elseif ($Suite -eq 'pytest') { @('artifacts/python/junit.xml', 'artifacts/python/coverage.json') } else { return $null }
    $junit = Read-TestCadenceText -Path $paths[0]
    $coverage = Read-TestCadenceText -Path $paths[1]
    if ($null -eq $junit -or $null -eq $coverage) { return $null }
    $result = Get-TestCadenceBaselineResult -Suite $Suite -RunId 0 -ArtifactState 'present' -JUnitText @($junit) -CoverageText $coverage
    if ($result.source -ne 'ci-merge-base') { return $null }
    return $result
}

function Invoke-TestCadenceCompare {
    <# .SYNOPSIS Compare each suite's head results (a CI run or local outputs) with the baseline evidence (rules BL-5, T6-3). #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][string[]] $Suite, [Parameter(Mandatory)][string] $BaselineEvidence, [long] $HeadRunId, [switch] $HeadLocal, [Parameter(Mandatory)][System.Collections.IDictionary] $Config)
    $output = [ordered]@{ schema_version = 1; command = 'compare'; exit_code = 0; errors = @(); head_source = $(if ($HeadLocal) { 'local' } else { 'ci-run' }); head_run_id = $(if ($HeadLocal) { $null } else { $HeadRunId }); suites = @() }
    $evidenceText = Read-TestCadenceText -Path (ConvertTo-TestCadenceRelativePath -Value $BaselineEvidence)
    $baselines = if ($null -eq $evidenceText) { $null } else { ConvertFrom-TestCadenceBaselineEvidence -Text $evidenceText }
    if ($null -eq $baselines) { $output.exit_code = 2; $output.errors = @('parameter -BaselineEvidence: the baseline evidence is absent or holds no readable Result JSON line.'); return $output }
    $results = [System.Collections.Generic.List[object]]::new()
    # Each suite is compared with its own baseline entry; a suite without one is not-run.
    foreach ($name in $Suite) {
        $baseline = @($baselines | Where-Object { $_['suite'] -ceq $name })
        $head = if ($HeadLocal) { Get-TestCadenceLocalSuiteResult -Suite $name } else { Get-TestCadenceRunSuiteResult -Suite $name -RunId $HeadRunId -Config $Config }
        if ($null -ne $head -and $head.source -ne 'ci-merge-base') { $head = $null }
        $results.Add($(if ($baseline.Count -eq 0) { [ordered]@{ suite = $name; status = 'not-run'; reasons = @('COMPARE_ARTIFACT_MISSING'); findings = @() } } else { Compare-TestCadenceCoverage -Baseline $baseline[0] -Head $head }))
    }
    $output.suites = $results.ToArray()
    $output.exit_code = Get-TestCadenceExitCode -Code @($results | ForEach-Object { switch ($_.status) { 'fail' { 1 } 'not-run' { 3 } default { 0 } } })
    return $output
}

function ConvertTo-TestCadenceEvidenceText {
    <# .SYNOPSIS Render a result object as the evidence Markdown body (FR-2 for resolve, BL-4 for baseline), ending with the Result JSON: line. #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][System.Collections.IDictionary] $Result, [Parameter(Mandatory)][string] $CommandLine, [Parameter(Mandatory)][datetime] $Now, [AllowEmptyCollection()][string[]] $RequestedSuite = @())
    $lines = [System.Collections.Generic.List[string]]::new()
    $lines.Add("Timestamp: $($Now.ToUniversalTime().ToString('yyyy-MM-ddTHH-mm', [System.Globalization.CultureInfo]::InvariantCulture))")
    $lines.Add("Command: $CommandLine")
    $lines.Add("EXIT_CODE: $($Result['exit_code'])")
    $lines.Add('Output Summary:')
    foreach ($message in @($Result['errors'])) { $lines.Add("- error: $message") }
    # Routing table: resolve lists the tier fields per suite; baseline lists the run, counts, and coverage per suite; other commands list status and reasons.
    switch ($Result['command']) {
        'resolve' {
            $lines.Add("- run id: $($Result['run_id']); config state: $($Result['config_state']); record state: $($Result['record_state']); record detail: $($Result['record_detail'])")
            if (@($Result['suites']).Count -eq 0) { foreach ($name in $RequestedSuite) { $lines.Add("- ${name}: effective cadence CURRENT (exit 2; the caller applies CURRENT)") } }
            foreach ($item in @($Result['suites'])) { $lines.Add("- $($item.suite): seconds $($item.seconds); diagnostic $($item.diagnostic) ($(@($item.diagnostic_reasons) -join ', ')); measured tier $($item.measured_tier); caps applied $(@($item.caps_applied) -join ', '); effective cadence $($item.effective_cadence); reason $($item.reason)") }
        }
        'baseline' {
            $lines.Add("- merge base: $($Result['merge_base'])")
            foreach ($item in @($Result['suites'])) {
                $lines.Add("- $($item.suite): source $($item.source); reason $($item.reason); detail $($item.detail); run id $($item.run_id); passed $($item.tests_passed); failed $($item.tests_failed); repository line $($item.repo_line_coverage); repository branch $($item.repo_branch_coverage)")
                foreach ($file in @($item.files)) { $lines.Add("  - $($file.path): line $($file.line_coverage); branch $($file.branch_coverage)") }
            }
        }
        default { foreach ($item in @($Result['suites'])) { $lines.Add("- $($item.suite): status $($item.status); reason $(@($item.reason) + @($(if ($item.Contains('reasons')) { $item.reasons } else { @() })) -join ', ')") } }
    }
    $lines.Add('Result JSON: ' + (ConvertTo-Json -InputObject $Result -Depth 10 -Compress))
    return ($lines -join "`n")
}

function Invoke-TestCadenceCommand {
    <# .SYNOPSIS Dispatch one command and return its result object. #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][hashtable] $Argument, [Parameter(Mandatory)][scriptblock] $NowProvider)
    $invalid = { param([string] $Name, [string[]] $Errors) [ordered]@{ schema_version = 1; command = $Name; exit_code = 2; errors = @($Errors) } }
    $Argument = @{} + $Argument
    # A parameter the caller did not pass takes the documented default of ## API / CLI Surface.
    foreach ($default in @(@('ChildCi', 'full'), @('RecordPath', 'artifacts/test-cadence/ci-timings.json'), @('ConfigPath', 'config/test-cadence.json'))) { if (-not $Argument.ContainsKey($default[0])) { $Argument[$default[0]] = $default[1] } }
    $name = [string] $Argument['Command']
    # Routing table: resolve and refresh carry their own validation; the other commands need a valid configuration first.
    switch ($name) {
        'refresh' { return (Invoke-TestCadenceRefresh -RecordPath $Argument['RecordPath'] -ConfigPath $Argument['ConfigPath'] -NowProvider $NowProvider) }
        'resolve' {
            $diagnostic = {
                param([string] $SuiteName, [long] $Run)
                $config = (Get-TestCadenceConfigResult -Path $Argument['ConfigPath']).Config
                $result = Invoke-TestCadenceDiagnose -Suite @($SuiteName) -RunId $Run -Config $config -GetArtifactFile { param([string] $S) Get-TestCadenceSuiteArtifactFile -RunId $Run -Suite $S -Config $config } -ReadText { param([string] $P) Read-TestCadenceText -Path $P }
                $suiteResult = $result.suites[0]
                [pscustomobject]@{ status = $suiteResult.status; reasons = @($suiteResult.checks | Where-Object { $_.status -ne 'pass' } | ForEach-Object { $_.reason }) }
            }
            return (Resolve-TestCadence -Suite $Argument['Suite'] -Runtime $Argument['Runtime'] -ChildCi $Argument['ChildCi'] -FastMode:([bool] $Argument['FastMode']) -RecordPath $Argument['RecordPath'] -ConfigPath $Argument['ConfigPath'] -ReadText { param([string] $P) Read-TestCadenceText -Path $P } -NowProvider $NowProvider -AncestryProvider { param([string] $Sha) (Invoke-TestCadenceGitExe -GitArgs @('merge-base', '--is-ancestor', $Sha, 'origin/main')).ExitCode } -DiagnosticProvider $diagnostic)
        }
        'restart-decision' {
            $configResult = Get-TestCadenceConfigResult -Path $Argument['ConfigPath']
            if ($configResult.Errors.Count -gt 0) { return (& $invalid $name $configResult.Errors) }
            $splat = @{ ChangedPath = @($Argument['ChangedPath']); MergeOccurred = [bool] $Argument['MergeOccurred']; Doubt = [bool] $Argument['Doubt']; Config = $configResult.Config }
            if ($Argument.ContainsKey('FeatureFolder')) { $splat.FeatureFolder = $Argument['FeatureFolder'] }
            return (Get-TestCadenceRestartDecision @splat)
        }
        { $_ -in 'diagnose', 'baseline', 'compare' } {
            $configResult = Get-TestCadenceConfigResult -Path $Argument['ConfigPath']
            $errors = [System.Collections.Generic.List[string]]::new()
            foreach ($message in $configResult.Errors) { $errors.Add($message) }
            if ($null -eq $Argument['Suite'] -or @($Argument['Suite']).Count -eq 0) { $errors.Add('parameter -Suite: at least one launcher suite name is required.') }
            if ($name -eq 'compare') {
                $pathError = Test-TestCadencePathParameter -Name 'BaselineEvidence' -Value $Argument['BaselineEvidence']
                if ($null -ne $pathError) { $errors.Add($pathError) }
                if (-not $Argument['HeadLocal'] -and -not ($Argument['HeadRunId'] -gt 0)) { $errors.Add('parameter -HeadRunId or -HeadLocal is required.') }
            }
            if ($name -eq 'diagnose' -and -not ($Argument['RunId'] -gt 0)) { $errors.Add('parameter -RunId: a positive run id is required.') }
            if ($errors.Count -gt 0) { return (& $invalid $name $errors.ToArray()) }
            $config = $configResult.Config
            if ($name -eq 'diagnose') { return (Invoke-TestCadenceDiagnose -Suite $Argument['Suite'] -RunId $Argument['RunId'] -Config $config -GetArtifactFile { param([string] $S) Get-TestCadenceSuiteArtifactFile -RunId $Argument['RunId'] -Suite $S -Config $config } -ReadText { param([string] $P) Read-TestCadenceText -Path $P }) }
            if ($name -eq 'baseline') { return (Invoke-TestCadenceBaseline -Suite $Argument['Suite'] -Config $config) }
            return (Invoke-TestCadenceCompare -Suite $Argument['Suite'] -BaselineEvidence $Argument['BaselineEvidence'] -HeadRunId $Argument['HeadRunId'] -HeadLocal:([bool] $Argument['HeadLocal']) -Config $config)
        }
        default { return (& $invalid 'resolve' @('parameter Command: the value must be refresh, resolve, diagnose, baseline, compare, or restart-decision.')) }
    }
}

function Invoke-TestCadenceMain {
    <#
    .SYNOPSIS
        Run one command from the script's bound parameters and return the printed text and the exit code.
    .DESCRIPTION
        Splits comma-joined -Suite and -ChangedPath values, runs the command from the repository root,
        and renders the result as one JSON object or, with -Format evidence, as the evidence body.
        The script's main block only prints Text and exits with ExitCode.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][hashtable] $BoundParameters, [Parameter(Mandatory)][scriptblock] $NowProvider)
    $arguments = @{} + $BoundParameters
    $suites = @(@($BoundParameters['Suite']) | ForEach-Object { "$_" -split ',' } | Where-Object { $_ -ne '' })
    if ($arguments.ContainsKey('ChangedPath')) { $arguments['ChangedPath'] = @(@($BoundParameters['ChangedPath']) | ForEach-Object { "$_" -split ',' }) }
    if ($arguments.ContainsKey('Suite')) { $arguments['Suite'] = $suites }
    Push-Location -LiteralPath $script:RepositoryRoot
    try { $result = Invoke-TestCadenceCommand -Argument $arguments -NowProvider $NowProvider } finally { Pop-Location }
    $words = @('Invoke-TestCadence.ps1', $BoundParameters['Command']) + @($BoundParameters.Keys | Where-Object { $_ -ne 'Command' } | ForEach-Object { if ($BoundParameters[$_] -is [switch]) { "-$_" } else { "-$_ $(@($BoundParameters[$_]) -join ',')" } })
    $text = if ($BoundParameters['Format'] -eq 'evidence') { ConvertTo-TestCadenceEvidenceText -Result $result -CommandLine ($words -join ' ') -Now (& $NowProvider) -RequestedSuite $suites } else { ConvertTo-Json -InputObject $result -Depth 10 -Compress }
    return [pscustomobject]@{ Text = $text; ExitCode = [int] $result['exit_code'] }
}

if ($MyInvocation.InvocationName -ne '.') {
    $main = Invoke-TestCadenceMain -BoundParameters (@{} + $PSBoundParameters) -NowProvider { [datetime]::UtcNow }
    Write-Output $main.Text
    exit $main.ExitCode
}
