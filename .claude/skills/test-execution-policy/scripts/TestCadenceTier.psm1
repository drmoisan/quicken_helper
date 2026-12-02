#Requires -Version 7.0
# Pure functions of the runtime-tiered test cadence (issue #1244): configuration, timing-record validity, tier resolution,
# exit-code precedence, and the scoped-restart decision. File reads, the clock, the ancestry check, and the diagnostic
# reach this module only through script-block seams, so the module performs no I/O of its own.

Set-StrictMode -Version Latest

$script:LauncherSuites = @('pester', 'pytest', 'jest', 'jest-extension', 'mstest', 'bats')
$script:IntegerLiteral = '^-?(0|[1-9][0-9]*)$'
$script:TimestampForm = '^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$'
$script:TopLevelKeys = @('schema_version', 'workflow', 'run_id', 'event', 'branch', 'head_sha', 'run_created_at', 'recorded_at', 'suites')
$script:SuiteKeys = @('seconds', 'per_file_coverage', 'jobs')
$script:JobKeys = @('name', 'seconds')
$script:RecordStateReason = @{
    'missing'     = 'TIMING_RECORD_MISSING'
    'unparseable' = 'TIMING_RECORD_UNPARSEABLE'
    'stale'       = 'TIMING_RECORD_STALE'
    'not-on-main' = 'TIMING_RECORD_NOT_ON_MAIN'
}
$script:PatternTriggers = @('SHARED_TEST_SUPPORT', 'MANIFEST', 'LOCKFILE', 'TOOL_CONFIG', 'WORKFLOW')
$script:Languages = @('powershell', 'python', 'typescript')

function Test-TestCadenceIsInteger {
    <# .SYNOPSIS Return $true when the value is a whole number of an integer type. #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowNull()][object] $Value)
    return ($Value -is [int] -or $Value -is [long])
}

function Test-TestCadenceStringList {
    <# .SYNOPSIS Return $true when the value is an array whose every element is a string. #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowNull()][object] $Value)
    if ($null -eq $Value -or $Value -is [string] -or -not ($Value -is [System.Collections.IList])) { return $false }
    foreach ($item in $Value) { if (-not ($item -is [string])) { return $false } }
    return $true
}

function Get-TestCadenceConfigValue {
    <# .SYNOPSIS Return Parent[Key] when Parent is a dictionary holding Key, otherwise $null. #>
    [CmdletBinding()]
    [OutputType([object], [object[]])]
    param([AllowNull()][object] $Parent, [Parameter(Mandatory)][string] $Key)
    if ($Parent -is [System.Collections.IDictionary] -and $Parent.Contains($Key)) { return , $Parent[$Key] }
    return $null
}

function ConvertFrom-TestCadenceConfig {
    <#
    .SYNOPSIS
        Parse and validate the text of config/test-cadence.json against schema version 1.
    .OUTPUTS
        An object with Valid, Errors, and Config (the parsed hashtable when valid).
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][AllowEmptyString()][string] $Text)

    $errors = [System.Collections.Generic.List[string]]::new()
    try { $config = ConvertFrom-Json -InputObject $Text -AsHashtable -ErrorAction Stop } catch { $config = $null }
    if (-not ($config -is [System.Collections.IDictionary])) { return [pscustomobject]@{ Valid = $false; Errors = @('configuration: the text is not a JSON object.'); Config = $null } }
    if (-not (Test-TestCadenceIsInteger $config['schema_version']) -or $config['schema_version'] -ne 1) { $errors.Add('configuration: schema_version must be the integer 1.') }
    $restart = Get-TestCadenceConfigValue $config 'scopedRestart'
    $integers = @(
        @('boundaries.t0MaxSeconds', (Get-TestCadenceConfigValue $config 'boundaries'), 't0MaxSeconds'), @('boundaries.diagnosticMinSeconds', (Get-TestCadenceConfigValue $config 'boundaries'), 'diagnosticMinSeconds'),
        @('boundaries.t4MinSeconds', (Get-TestCadenceConfigValue $config 'boundaries'), 't4MinSeconds'), @('boundaries.t6MinSeconds', (Get-TestCadenceConfigValue $config 'boundaries'), 't6MinSeconds'),
        @('maxRuntimeSeconds', $config, 'maxRuntimeSeconds'), @('staleAfterSeconds', $config, 'staleAfterSeconds'), @('scopedRestart.maxChangedFiles', $restart, 'maxChangedFiles')
    )
    foreach ($item in $integers) { if (-not (Test-TestCadenceIsInteger (Get-TestCadenceConfigValue $item[1] $item[2]))) { $errors.Add("configuration: $($item[0]) must be an integer.") } }
    foreach ($key in 'medianMultiplier', 'floorSeconds') {
        $number = Get-TestCadenceConfigValue (Get-TestCadenceConfigValue $config 'outlier') $key
        if (-not ($number -is [int] -or $number -is [long] -or $number -is [double] -or $number -is [decimal])) { $errors.Add("configuration: outlier.$key must be a number.") }
    }
    $triggers = Get-TestCadenceConfigValue $restart 'fullPassTriggers'
    # Each trigger lists typed patterns (prefix, under, name, extension, json-in, path), so the restart decision never guesses.
    foreach ($trigger in $script:PatternTriggers) {
        $patterns = Get-TestCadenceConfigValue $triggers $trigger
        if (-not (Test-TestCadenceStringList $patterns) -or @($patterns | Where-Object { $_ -cnotmatch '^(prefix|under|name|extension|json-in|path):.+$' }).Count -gt 0) {
            $errors.Add("configuration: scopedRestart.fullPassTriggers.$trigger must be an array of typed patterns.")
        }
    }
    foreach ($language in $script:Languages) {
        if (-not (Test-TestCadenceStringList (Get-TestCadenceConfigValue (Get-TestCadenceConfigValue $restart 'languageExtensions') $language))) { $errors.Add("configuration: scopedRestart.languageExtensions.$language must be a string array.") }
    }
    $suites = Get-TestCadenceConfigValue $config 'suites'
    if (-not ($suites -is [System.Collections.IDictionary])) { $errors.Add('configuration: suites must be an object.'); $suites = @{} }
    # A suite entry declares exactly one job-name prefix, its JUnit artifacts, and its per-file coverage artifact.
    foreach ($name in @($suites.Keys)) {
        $entry = $suites[$name]
        if ($script:LauncherSuites -cnotcontains $name) { $errors.Add('configuration: suites holds a key that is not a launcher suite.'); continue }
        if (-not ($entry -is [System.Collections.IDictionary])) { $errors.Add("configuration: suites.$name must be an object."); continue }
        $prefixes = Get-TestCadenceConfigValue $entry 'jobNamePrefixes'
        if (-not (Test-TestCadenceStringList $prefixes) -or @($prefixes).Count -ne 1 -or [string]::IsNullOrEmpty([string] @($prefixes)[0])) { $errors.Add("configuration: suites.$name.jobNamePrefixes must hold exactly one non-empty string.") }
        if (-not (Test-TestCadenceStringList (Get-TestCadenceConfigValue $entry 'junitArtifacts'))) { $errors.Add("configuration: suites.$name.junitArtifacts must be a string array.") }
        $coverage = Get-TestCadenceConfigValue $entry 'perFileCoverageArtifact'
        if (-not $entry.Contains('perFileCoverageArtifact') -or ($null -ne $coverage -and -not ($coverage -is [string]))) { $errors.Add("configuration: suites.$name.perFileCoverageArtifact must be a string or null.") }
    }
    if ($errors.Count -gt 0) { return [pscustomobject]@{ Valid = $false; Errors = $errors.ToArray(); Config = $null } }
    return [pscustomobject]@{ Valid = $true; Errors = @(); Config = $config }
}

function ConvertTo-TestCadenceRelativePath {
    # .SYNOPSIS
    #   Normalize a repository-relative path (rule SR-5, DEC-47), or return $null when it is empty, rooted, or holds a '..' segment.
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][AllowEmptyString()][string] $Value)
    if ([string]::IsNullOrEmpty($Value)) { return $null }
    $slashed = $Value.Replace('\', '/')
    if ($slashed.StartsWith('/') -or $slashed -match '^[A-Za-z]:') { return $null }
    $segments = @($slashed.Split('/') | Where-Object { $_ -ne '' -and $_ -ne '.' })
    if ($segments -contains '..' -or $segments.Count -eq 0) { return $null }
    return ($segments -join '/')
}

function Test-TestCadencePathParameter {
    # .SYNOPSIS
    #   Return an error naming the parameter (never its value) when a path is not repository-relative, or $null.
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][string] $Name, [AllowNull()][AllowEmptyString()][string] $Value)
    if ($null -eq (ConvertTo-TestCadenceRelativePath -Value $Value)) { return "parameter -${Name}: the value must be a repository-relative path without a '..' segment." }
    return $null
}

function Get-TestCadenceJsonState {
    <# .SYNOPSIS Return the first duplicate-key or unknown-key detail below a JsonElement at a schema level (top, suites, suite, jobs, job, any), or $null. #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][System.Text.Json.JsonElement] $Element, [Parameter(Mandatory)][string] $Level, [Parameter(Mandatory)][AllowEmptyCollection()][string[]] $MappedSuites, [Parameter(Mandatory)][ValidateSet('duplicate', 'unknown')][string] $Check)
    if ($Element.ValueKind -eq [System.Text.Json.JsonValueKind]::Array) {
        $itemLevel = if ($Level -eq 'jobs') { 'job' } else { 'any' }
        if ($Check -eq 'unknown' -and $itemLevel -eq 'any') { return $null }
        # Each array element is checked at the level below the array.
        foreach ($item in $Element.EnumerateArray()) {
            $detail = Get-TestCadenceJsonState -Element $item -Level $itemLevel -MappedSuites $MappedSuites -Check $Check
            if ($null -ne $detail) { return $detail }
        }
        return $null
    }
    if ($Element.ValueKind -ne [System.Text.Json.JsonValueKind]::Object) { return $null }
    $allowed = switch ($Level) { 'top' { $script:TopLevelKeys } 'suite' { $script:SuiteKeys } 'job' { $script:JobKeys } default { $null } }
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    # Keys that differ only in letter case are duplicates; keys outside the schema level are unknown.
    foreach ($property in $Element.EnumerateObject()) {
        if ($Check -eq 'duplicate' -and -not $seen.Add($property.Name)) { return 'RECORD_DUPLICATE_KEY' }
        if ($Check -eq 'unknown' -and $Level -eq 'suites' -and $MappedSuites -cnotcontains $property.Name) { return 'RECORD_UNKNOWN_SUITE' }
        if ($Check -eq 'unknown' -and $null -ne $allowed -and $allowed -cnotcontains $property.Name) { return 'RECORD_UNKNOWN_KEY' }
        $child = 'any'
        if ($Level -eq 'top' -and $property.Name -ceq 'suites') { $child = 'suites' }
        elseif ($Level -eq 'suites') { $child = 'suite' }
        elseif ($Level -eq 'suite' -and $property.Name -ceq 'jobs') { $child = 'jobs' }
        if ($Check -eq 'unknown' -and $child -eq 'any') { continue }
        $detail = Get-TestCadenceJsonState -Element $property.Value -Level $child -MappedSuites $MappedSuites -Check $Check
        if ($null -ne $detail) { return $detail }
    }
    return $null
}

function Get-TestCadenceFieldDetail {
    <# .SYNOPSIS Return the failing record_detail code of one field of Kind string, integer (Minimum to Maximum unless NoRange), boolean, object, array, sha, or timestamp, or $null. #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][System.Text.Json.JsonElement] $Parent, [Parameter(Mandatory)][string] $Key, [Parameter(Mandatory)][string] $Kind, [System.Numerics.BigInteger] $Minimum = 0, [System.Numerics.BigInteger] $Maximum = 0, [switch] $NoRange)
    $value = [System.Text.Json.JsonElement]::new()
    if (-not $Parent.TryGetProperty($Key, [ref] $value)) { return 'RECORD_FIELD_ABSENT' }
    $valueKind = $value.ValueKind
    if ($valueKind -eq [System.Text.Json.JsonValueKind]::Null) { return 'RECORD_FIELD_NULL' }
    # Routing table: integer checks the literal form then the range; the string kinds check type then form.
    switch ($Kind) {
        'integer' {
            if ($valueKind -ne [System.Text.Json.JsonValueKind]::Number -or $value.GetRawText() -notmatch $script:IntegerLiteral) { return 'RECORD_FIELD_TYPE' }
            $number = [System.Numerics.BigInteger]::Parse($value.GetRawText(), [System.Globalization.CultureInfo]::InvariantCulture)
            if (-not $NoRange -and ($number -lt $Minimum -or $number -gt $Maximum)) { return 'RECORD_FIELD_RANGE' }
        }
        'boolean' { if ($valueKind -ne [System.Text.Json.JsonValueKind]::True -and $valueKind -ne [System.Text.Json.JsonValueKind]::False) { return 'RECORD_FIELD_TYPE' } }
        'object' { if ($valueKind -ne [System.Text.Json.JsonValueKind]::Object) { return 'RECORD_FIELD_TYPE' } }
        'array' { if ($valueKind -ne [System.Text.Json.JsonValueKind]::Array) { return 'RECORD_FIELD_TYPE' } }
        default {
            if ($valueKind -ne [System.Text.Json.JsonValueKind]::String) { return 'RECORD_FIELD_TYPE' }
            $text = $value.GetString()
            if ($Kind -eq 'string' -and $text.Length -eq 0) { return 'RECORD_FIELD_FORMAT' }
            if ($Kind -eq 'sha' -and $text -cnotmatch '^([0-9a-f]{40}|[0-9a-f]{64})$') { return 'RECORD_FIELD_FORMAT' }
            if ($Kind -eq 'timestamp' -and $null -eq (ConvertFrom-TestCadenceTimestamp -Text $text)) { return 'RECORD_FIELD_FORMAT' }
        }
    }
    return $null
}

function ConvertFrom-TestCadenceTimestamp {
    # .SYNOPSIS
    #   Parse the exact form yyyy-MM-ddTHH:mm:ssZ as UTC, or return $null (DEC-41).
    [CmdletBinding()]
    [OutputType([datetime])]
    param([AllowNull()][AllowEmptyString()][string] $Text)
    if ($null -eq $Text -or $Text -cnotmatch $script:TimestampForm) { return $null }
    $parsed = [datetime]::MinValue
    $styles = [System.Globalization.DateTimeStyles]::AdjustToUniversal -bor [System.Globalization.DateTimeStyles]::AssumeUniversal
    if (-not [datetime]::TryParseExact($Text, "yyyy-MM-dd'T'HH:mm:ss'Z'", [System.Globalization.CultureInfo]::InvariantCulture, $styles, [ref] $parsed)) { return $null }
    return $parsed
}

function Get-TestCadenceRecordState {
    <#
    .SYNOPSIS
        Return State, Detail, RunId, and Suites of a timing-record text ($null when absent) by the check order of ### Normative Timing-Record Field Table.
    .DESCRIPTION
        NowProvider returns the clock; AncestryProvider takes head_sha and returns the merge-base --is-ancestor exit code, and is invoked only for a parseable, fresh record on main.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()][object] $Text, [Parameter(Mandatory)][System.Collections.IDictionary] $Config, [Parameter(Mandatory)][scriptblock] $NowProvider, [Parameter(Mandatory)][scriptblock] $AncestryProvider)
    $result = { param([string] $State, [AllowNull()][object] $Detail) [pscustomobject]@{ State = $State; Detail = $Detail; RunId = $null; Suites = @{} } }
    if ($null -eq $Text) { return (& $result 'missing' $null) }
    try { $document = [System.Text.Json.JsonDocument]::Parse([string] $Text) } catch { return (& $result 'unparseable' 'RECORD_NOT_JSON') }
    try {
        $root = $document.RootElement
        if ($root.ValueKind -ne [System.Text.Json.JsonValueKind]::Object) { return (& $result 'unparseable' 'RECORD_NOT_OBJECT') }
        $mapped = [string[]] @($Config['suites'].Keys)
        foreach ($check in 'duplicate', 'unknown') {
            $detail = Get-TestCadenceJsonState -Element $root -Level 'top' -MappedSuites $mapped -Check $check
            if ($null -ne $detail) { return (& $result 'unparseable' $detail) }
        }
        $detail = Get-TestCadenceFieldDetail -Parent $root -Key 'schema_version' -Kind 'integer' -NoRange
        if ($null -ne $detail) { return (& $result 'unparseable' $detail) }
        if ($root.GetProperty('schema_version').GetRawText() -cne '1') { return (& $result 'unparseable' 'RECORD_SCHEMA_VERSION') }
        $maxRuntime = [System.Numerics.BigInteger] [long] $Config['maxRuntimeSeconds']
        $fields = @(@('workflow', 'string', 0, 0), @('run_id', 'integer', 1, 9007199254740991), @('event', 'string', 0, 0), @('branch', 'string', 0, 0), @('head_sha', 'sha', 0, 0), @('run_created_at', 'timestamp', 0, 0), @('recorded_at', 'timestamp', 0, 0), @('suites', 'object', 0, 0))
        # Field checks in table order; the first failing check gives the detail code.
        foreach ($field in $fields) {
            $detail = Get-TestCadenceFieldDetail -Parent $root -Key $field[0] -Kind $field[1] -Minimum $field[2] -Maximum $field[3]
            if ($null -ne $detail) { return (& $result 'unparseable' $detail) }
        }
        $suitesElement = $root.GetProperty('suites')
        $suites = @{}
        # Each suite object, then its seconds, per_file_coverage, and jobs, then each job, in record order.
        foreach ($suite in $suitesElement.EnumerateObject()) {
            $detail = Get-TestCadenceFieldDetail -Parent $suitesElement -Key $suite.Name -Kind 'object'
            if ($null -ne $detail) { return (& $result 'unparseable' $detail) }
            $entry = $suite.Value
            foreach ($field in @(@('seconds', 'integer'), @('per_file_coverage', 'boolean'), @('jobs', 'array'))) {
                $detail = Get-TestCadenceFieldDetail -Parent $entry -Key $field[0] -Kind $field[1] -Minimum 0 -Maximum $maxRuntime
                if ($null -ne $detail) { return (& $result 'unparseable' $detail) }
            }
            $jobs = @($entry.GetProperty('jobs').EnumerateArray())
            if ($jobs.Count -eq 0) { return (& $result 'unparseable' 'RECORD_JOBS_EMPTY') }
            $prefix = [string] @($Config['suites'][$suite.Name]['jobNamePrefixes'])[0]
            $names = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::Ordinal)
            $maxJob = [long] -1
            # Each job is an object with a prefixed, unique name and an in-range integer seconds value.
            foreach ($job in $jobs) {
                if ($job.ValueKind -ne [System.Text.Json.JsonValueKind]::Object) { return (& $result 'unparseable' 'RECORD_FIELD_TYPE') }
                $detail = Get-TestCadenceFieldDetail -Parent $job -Key 'name' -Kind 'string'
                if ($null -ne $detail) { return (& $result 'unparseable' $detail) }
                $name = $job.GetProperty('name').GetString()
                if (-not $name.StartsWith($prefix, [System.StringComparison]::Ordinal) -or -not $names.Add($name)) { return (& $result 'unparseable' 'RECORD_JOB_NAME') }
                $detail = Get-TestCadenceFieldDetail -Parent $job -Key 'seconds' -Kind 'integer' -Minimum 0 -Maximum $maxRuntime
                if ($null -ne $detail) { return (& $result 'unparseable' $detail) }
                $maxJob = [math]::Max($maxJob, [long] $job.GetProperty('seconds').GetRawText())
            }
            $suites[$suite.Name] = [pscustomobject]@{ Seconds = [long] $entry.GetProperty('seconds').GetRawText(); PerFileCoverage = $entry.GetProperty('per_file_coverage').GetBoolean(); MaxJob = $maxJob }
        }
        foreach ($name in $mapped) { if (-not $suites.ContainsKey($name)) { return (& $result 'unparseable' 'RECORD_SUITE_MISSING') } }
        foreach ($name in $mapped) { if ($suites[$name].Seconds -ne $suites[$name].MaxJob) { return (& $result 'unparseable' 'RECORD_SECONDS_NOT_MAX') } }
        $now = (& $NowProvider).ToUniversalTime()
        $created = ConvertFrom-TestCadenceTimestamp -Text $root.GetProperty('run_created_at').GetString()
        $recorded = ConvertFrom-TestCadenceTimestamp -Text $root.GetProperty('recorded_at').GetString()
        if ($created -gt $now -or $recorded -gt $now) { return (& $result 'unparseable' 'RECORD_TIME_FUTURE') }
        if ($recorded -lt $created) { return (& $result 'unparseable' 'RECORD_TIME_ORDER') }
        if (($now - $created).TotalSeconds -gt [double] $Config['staleAfterSeconds']) { return (& $result 'stale' 'RECORD_STALE') }
        foreach ($rule in @(@('workflow', 'CI', 'RECORD_NOT_ON_MAIN_WORKFLOW'), @('event', 'push', 'RECORD_NOT_ON_MAIN_EVENT'), @('branch', 'main', 'RECORD_NOT_ON_MAIN_BRANCH'))) {
            if ($root.GetProperty($rule[0]).GetString() -cne $rule[1]) { return (& $result 'not-on-main' $rule[2]) }
        }
        if ([int] (& $AncestryProvider $root.GetProperty('head_sha').GetString()) -ne 0) { return (& $result 'not-on-main' 'RECORD_NOT_ON_MAIN_ANCESTRY') }
        return [pscustomobject]@{ State = 'present-fresh'; Detail = $null; RunId = [long] $root.GetProperty('run_id').GetRawText(); Suites = $suites }
    } finally {
        $document.Dispose()
    }
}

function Get-TestCadenceMeasuredTier {
    # .SYNOPSIS
    #   Return T0, T2, T4, T6 for integer seconds by the configured boundaries, or none for $null (rule TB).
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()][object] $Seconds, [Parameter(Mandatory)][System.Collections.IDictionary] $Config)
    if ($null -eq $Seconds) { return 'none' }
    $bounds = $Config['boundaries']
    if ($Seconds -le $bounds['t0MaxSeconds']) { return 'T0' }
    if ($Seconds -lt $bounds['t4MinSeconds']) { return 'T2' }
    if ($Seconds -lt $bounds['t6MinSeconds']) { return 'T4' }
    return 'T6'
}

function Get-TestCadenceCadence {
    # .SYNOPSIS
    #   Return the cadence object of an effective cadence (### Cadence Definitions).
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][ValidateSet('CURRENT', 'T4', 'T6')][string] $EffectiveCadence)
    $table = @{
        'CURRENT' = @('local-full', 'local-full')
        'T4'      = @('ci-merge-base', 'local-full-scoped-restart')
        'T6'      = @('ci-merge-base', 'local-selection-ci-gate')
    }
    return [ordered]@{ phase_gates = 'selection'; phase0_baseline = $table[$EffectiveCadence][0]; final_qa = $table[$EffectiveCadence][1] }
}

function Get-TestCadenceExitCode {
    # .SYNOPSIS
    #   Combine exit codes by the rule EX precedence 2, then 1, then 3, then 0.
    [CmdletBinding()]
    [OutputType([int])]
    param([Parameter(Mandatory)][AllowEmptyCollection()][int[]] $Code)
    foreach ($candidate in 2, 1, 3) { if ($Code -contains $candidate) { return $candidate } }
    return 0
}

function Get-TestCadenceDefaultSuiteResult {
    <# .SYNOPSIS Build one resolve suite result object (rule RO) with the CURRENT defaults. #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([Parameter(Mandatory)][string] $Suite, [Parameter(Mandatory)][string] $Reason)
    return [ordered]@{
        suite = $Suite; seconds = $null; measured_tier = 'none'; diagnostic_required = $false; diagnostic = 'not-run'
        diagnostic_reasons = @(); caps_applied = @(); effective_cadence = 'CURRENT'; cadence = (Get-TestCadenceCadence -EffectiveCadence 'CURRENT'); reason = $Reason
    }
}

function Resolve-TestCadence {
    <#
    .SYNOPSIS
        Resolve the tier and cadence of each requested suite in the seven steps of ### Tier Resolution Order.
    .DESCRIPTION
        ReadText takes a repository-relative path and returns its text or $null. DiagnosticProvider takes a suite name and run id and returns status (pass, fail, not-run) and reasons; it is invoked only for a mapped suite at or above diagnosticMinSeconds.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [AllowNull()][AllowEmptyCollection()][string[]] $Suite, [AllowNull()][AllowEmptyString()][string] $Runtime, [AllowNull()][AllowEmptyString()][string] $ChildCi = 'full', [switch] $FastMode,
        [AllowNull()][AllowEmptyString()][string] $RecordPath = 'artifacts/test-cadence/ci-timings.json', [AllowNull()][AllowEmptyString()][string] $ConfigPath = 'config/test-cadence.json',
        [Parameter(Mandatory)][scriptblock] $ReadText, [Parameter(Mandatory)][scriptblock] $NowProvider, [Parameter(Mandatory)][scriptblock] $AncestryProvider, [Parameter(Mandatory)][scriptblock] $DiagnosticProvider
    )
    $now = (& $NowProvider).ToUniversalTime()
    $output = [ordered]@{
        schema_version = 1; command = 'resolve'; exit_code = 0; errors = @(); resolved_at = $now.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", [System.Globalization.CultureInfo]::InvariantCulture)
        config_state = 'missing'; record_state = 'not-read'; record_detail = $null; run_id = $null; inputs = [ordered]@{ runtime = $Runtime; child_ci = $ChildCi; fast_mode = [bool] $FastMode }; suites = @()
    }
    # Step 1: parameters; any failure decides the whole call with exit 2 and no file read.
    $errors = [System.Collections.Generic.List[string]]::new()
    if ($null -eq $Suite -or $Suite.Count -eq 0) { $errors.Add('parameter -Suite: at least one launcher suite name is required.') }
    else {
        foreach ($name in $Suite) { if ($script:LauncherSuites -cnotcontains $name) { $errors.Add('parameter -Suite: a value is not a launcher suite name (ordinal comparison).') } }
        if (([System.Collections.Generic.HashSet[string]]::new([string[]] $Suite, [System.StringComparer]::Ordinal)).Count -ne $Suite.Count) { $errors.Add('parameter -Suite: a value is repeated.') }
    }
    if (@('claude', 'codex') -cnotcontains $Runtime) { $errors.Add('parameter -Runtime: the value must be claude or codex.') }
    if (@('full', 'integration_only') -cnotcontains $ChildCi) { $errors.Add('parameter -ChildCi: the value must be full or integration_only.') }
    foreach ($pair in @(@('RecordPath', $RecordPath), @('ConfigPath', $ConfigPath))) { $message = Test-TestCadencePathParameter -Name $pair[0] -Value $pair[1]; if ($null -ne $message) { $errors.Add($message) } }
    if ($errors.Count -gt 0) { $output.errors = $errors.ToArray(); $output.exit_code = 2; return $output }
    # Step 2: configuration absent decides every suite; invalid configuration is exit 2.
    $configText = & $ReadText (ConvertTo-TestCadenceRelativePath -Value $ConfigPath)
    if ($null -eq $configText) {
        $output.suites = @($Suite | ForEach-Object { Get-TestCadenceDefaultSuiteResult -Suite $_ -Reason 'TIER_CONFIG_MISSING' }); $output.exit_code = 3
        return $output
    }
    $output.config_state = 'present'
    $parsed = ConvertFrom-TestCadenceConfig -Text ([string] $configText)
    if (-not $parsed.Valid) { $output.errors = $parsed.Errors; $output.exit_code = 2; return $output }
    $config = $parsed.Config
    # Step 3: record state for every requested suite, before suite mapping.
    $record = Get-TestCadenceRecordState -Text (& $ReadText (ConvertTo-TestCadenceRelativePath -Value $RecordPath)) -Config $config -NowProvider { $now } -AncestryProvider $AncestryProvider
    $output.record_state = $record.State
    $output.record_detail = $record.Detail
    if ($record.State -ne 'present-fresh') {
        $output.suites = @($Suite | ForEach-Object { Get-TestCadenceDefaultSuiteResult -Suite $_ -Reason $script:RecordStateReason[$record.State] }); $output.exit_code = 3
        return $output
    }
    $output.run_id = $record.RunId
    $results = [System.Collections.Generic.List[object]]::new()
    $codes = [System.Collections.Generic.List[int]]::new()
    # Steps 4 to 7 per suite, in -Suite order: mapping, diagnostic at or above the minimum, caps at T6 with pass, measured tier.
    foreach ($name in $Suite) {
        if (-not $config['suites'].Contains($name)) { $results.Add((Get-TestCadenceDefaultSuiteResult -Suite $name -Reason 'SUITE_NOT_MAPPED')); $codes.Add(3); continue }
        $entry = Get-TestCadenceDefaultSuiteResult -Suite $name -Reason 'TIER_T0'
        $seconds = $record.Suites[$name].Seconds
        $entry.seconds = $seconds
        $entry.measured_tier = Get-TestCadenceMeasuredTier -Seconds $seconds -Config $config
        $entry.diagnostic_required = $seconds -ge $config['boundaries']['diagnosticMinSeconds']
        if ($entry.diagnostic_required) {
            $diagnostic = & $DiagnosticProvider $name $record.RunId
            $entry.diagnostic = [string] $diagnostic.status
            $entry.diagnostic_reasons = @($diagnostic.reasons | Where-Object { $null -ne $_ })
            if ($entry.diagnostic -eq 'fail') { $entry.reason = 'DIAGNOSTIC_FAILED'; $results.Add($entry); $codes.Add(0); continue }
            if ($entry.diagnostic -ne 'pass') { $entry.diagnostic = 'not-run'; $entry.reason = 'DIAGNOSTIC_NOT_RUN'; $results.Add($entry); $codes.Add(3); continue }
        }
        $caps = [System.Collections.Generic.List[string]]::new()
        if ($entry.measured_tier -eq 'T6') {
            if ($Runtime -ceq 'codex') { $caps.Add('CAP_CODEX_RUNTIME') }
            if ($ChildCi -ceq 'integration_only') { $caps.Add('CAP_CHILD_CI_INTEGRATION_ONLY') }
            if ($FastMode) { $caps.Add('CAP_FAST_MODE') }
            if (-not $record.Suites[$name].PerFileCoverage) { $caps.Add('CAP_NO_CI_PER_FILE_COVERAGE') }
        }
        if ($caps.Count -gt 0) { $entry.caps_applied = $caps.ToArray(); $entry.effective_cadence = 'T4'; $entry.reason = 'TIER_T6_CAPPED' }
        else {
            $entry.reason = 'TIER_' + $entry.measured_tier
            $entry.effective_cadence = if ($entry.measured_tier -eq 'T4' -or $entry.measured_tier -eq 'T6') { $entry.measured_tier } else { 'CURRENT' }
        }
        $entry.cadence = Get-TestCadenceCadence -EffectiveCadence $entry.effective_cadence
        $results.Add($entry); $codes.Add(0)
    }
    $output.suites = $results.ToArray()
    $output.exit_code = Get-TestCadenceExitCode -Code $codes.ToArray()
    return $output
}

function Test-TestCadencePatternMatch {
    <# .SYNOPSIS Return $true when a normalized path matches one typed pattern (ordinal ignore-case). #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][string] $Path, [AllowEmptyCollection()][string[]] $Pattern)
    $ignoreCase = [System.StringComparison]::OrdinalIgnoreCase
    $name = $Path.Substring($Path.LastIndexOf('/') + 1)
    $directory = $Path.Substring(0, $Path.LastIndexOf('/') + 1)
    # Routing table: prefix = starts with; under = starts with or contains after a slash; name = file
    # name; extension = ends with; json-in = a .json file directly in the directory; path = exact path.
    foreach ($item in @($Pattern)) {
        $kind, $value = $item.Split([char[]] @(':'), 2)
        $hit = switch ($kind) {
            'prefix' { $Path.StartsWith($value, $ignoreCase) }
            'under' { $Path.StartsWith($value, $ignoreCase) -or $Path.IndexOf('/' + $value, $ignoreCase) -ge 0 }
            'name' { $name.Equals($value, $ignoreCase) }
            'extension' { $Path.EndsWith($value, $ignoreCase) }
            'json-in' { $directory.Equals($value, $ignoreCase) -and $Path.EndsWith('.json', $ignoreCase) }
            default { $Path.Equals($value, $ignoreCase) }
        }
        if ($hit) { return $true }
    }
    return $false
}

function Get-TestCadenceRestartDecision {
    <#
    .SYNOPSIS
        Return the scoped or full restart decision of rule SR: paths are normalized and de-duplicated (ordinal ignore-case, first spelling kept), paths in -FeatureFolder are excluded, and every SR-4 trigger is listed with its files; an invalid value gives exit 2 with an error naming its position, never its text.
    #>
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param([AllowNull()][AllowEmptyCollection()][AllowEmptyString()][string[]] $ChangedPath, [switch] $MergeOccurred, [switch] $Doubt, [AllowNull()][AllowEmptyString()][string] $FeatureFolder, [Parameter(Mandatory)][System.Collections.IDictionary] $Config)
    $restart = $Config['scopedRestart']
    $output = [ordered]@{ schema_version = 1; command = 'restart-decision'; exit_code = 0; errors = @(); decision = 'scoped'; changed_file_count = 0; max_changed_files = [int] $restart['maxChangedFiles']; triggers = @() }
    $errors = [System.Collections.Generic.List[string]]::new()
    $folder = $null
    if ($PSBoundParameters.ContainsKey('FeatureFolder')) {
        $folder = ConvertTo-TestCadenceRelativePath -Value $FeatureFolder
        if ($null -eq $folder) { $errors.Add("parameter -FeatureFolder: the value must be a repository-relative path without a '..' segment.") }
    }
    $paths = [System.Collections.Generic.List[string]]::new()
    $seen = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
    $position = 0
    # Normalize every value; a repeated path counts once with the spelling of its first occurrence.
    foreach ($value in @($ChangedPath)) {
        $position++
        $normalized = ConvertTo-TestCadenceRelativePath -Value $value
        if ($null -eq $normalized) { $errors.Add("parameter -ChangedPath: value $position must be a repository-relative path without a '..' segment."); continue }
        if ($seen.Add($normalized)) { $paths.Add($normalized) }
    }
    if ($errors.Count -gt 0) { $output.exit_code = 2; $output.errors = $errors.ToArray(); return $output }
    $ignoreCase = [System.StringComparison]::OrdinalIgnoreCase
    $outside = @($paths | Where-Object { $null -eq $folder -or -not ($_.Equals($folder, $ignoreCase) -or $_.StartsWith($folder + '/', $ignoreCase)) })
    $triggers = [System.Collections.Generic.List[object]]::new()
    if ($MergeOccurred) { $triggers.Add([ordered]@{ trigger = 'MERGE_OR_REBASE'; files = @() }) }
    # Pattern triggers in the fixed SR-4 order, each listing the outside paths it matches.
    foreach ($trigger in $script:PatternTriggers) {
        $files = @($outside | Where-Object { Test-TestCadencePatternMatch -Path $_ -Pattern ([string[]] $restart['fullPassTriggers'][$trigger]) })
        if ($files.Count -gt 0) { $triggers.Add([ordered]@{ trigger = $trigger; files = $files }) }
    }
    $languageFiles = [System.Collections.Generic.List[string]]::new()
    $languagesSeen = [System.Collections.Generic.HashSet[string]]::new()
    # A path counts for the first language whose extensions it ends with.
    foreach ($path in $outside) {
        foreach ($language in $script:Languages) {
            if (@($restart['languageExtensions'][$language] | Where-Object { $path.EndsWith($_, $ignoreCase) }).Count -gt 0) { [void] $languagesSeen.Add($language); $languageFiles.Add($path); break }
        }
    }
    if ($languagesSeen.Count -gt 1) { $triggers.Add([ordered]@{ trigger = 'MULTI_LANGUAGE'; files = $languageFiles.ToArray() }) }
    if ($outside.Count -gt $output.max_changed_files) { $triggers.Add([ordered]@{ trigger = 'FILE_COUNT'; files = $outside }) }
    if ($Doubt) { $triggers.Add([ordered]@{ trigger = 'EXECUTOR_DOUBT'; files = @() }) }
    $output.changed_file_count = $outside.Count
    $output.triggers = $triggers.ToArray()
    if ($triggers.Count -gt 0) { $output.decision = 'full' }
    return $output
}

Export-ModuleMember -Function ConvertFrom-TestCadenceConfig, Test-TestCadencePathParameter, ConvertTo-TestCadenceRelativePath, ConvertFrom-TestCadenceTimestamp, Get-TestCadenceRecordState, Get-TestCadenceMeasuredTier, Get-TestCadenceCadence, Resolve-TestCadence, Get-TestCadenceExitCode, Get-TestCadenceRestartDecision
