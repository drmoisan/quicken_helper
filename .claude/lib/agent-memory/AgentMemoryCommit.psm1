<#
.SYNOPSIS
    Pure rules of the agent memory commit check (issue #1273, decision D-7).

.DESCRIPTION
    Parses git status output into the memory paths to stage and their deletion status, decides the ignore mode, validates
    the optional config/agent-memory.json pointer and the push-down privacy pattern file it
    points at, and scans memory file text with the built-in host-token baseline
    (cleanup-wt-host-tokens-v1, pattern ids HT1 to HT6) and the pointed patterns. A finding
    carries only the relative path and the pattern id, never the matched text.

    The entry point Invoke-AgentMemoryCommitCheck.ps1 owns every process and file read. This
    module imports nothing from scripts/ci/, which destinations do not receive.
    Every function is pure: no filesystem, subprocess, network, or clock access.
    CONVENTION: this module fails fast at module scope and imports its siblings with -ErrorAction Stop.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$script:AgentMemoryRoot = '.claude/agent-memory/'
$script:AgentMemoryBaselineSetId = 'cleanup-wt-host-tokens-v1'
# The pattern set of preserve_scan_host_tokens in
# .claude/skills/cleanup-merged-worktrees/scripts/cleanup_worktrees_preserve_lib.sh, translated from
# POSIX extended regular expressions ([:space:] becomes \s) and matched case-insensitively.
$script:AgentMemoryBaselineSource = [ordered]@{
    HT1 = '[A-Za-z]:[\\/]+users[\\/]+[^\\/\s"'']+'
    HT2 = '/mnt/[a-z]/users/[^/\s"'']+'
    HT3 = '/home/[a-z][a-z0-9._-]*'
    HT4 = '[\\/][a-z0-9]{1,6}~[0-9][\\/]'
    HT5 = '[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}'
    HT6 = '%(userprofile|username|computername|homepath)%'
}
$script:AgentMemoryConfigKey = [string[]]@('schema_version', 'privacy_patterns')
$script:AgentMemoryPatternFileKey = [string[]]@('schema_version', 'patterns', 'allow')
$script:AgentMemoryPatternEntryKey = [string[]]@('id', 'kind', 'source', 'flags', 'description', 'normalization')
$script:AgentMemoryAllowEntryKey = [string[]]@('pattern_id', 'rule', 'reason')

function Test-AgentMemoryPath {
    <#
    .SYNOPSIS
        Return true when a repository-relative path lies strictly below .claude/agent-memory/.
    .PARAMETER Path
        The repository-relative path, forward-slash spelled.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowNull()][AllowEmptyString()][string] $Path)

    if ([string]::IsNullOrEmpty($Path)) { return $false }
    return $Path.Length -gt $script:AgentMemoryRoot.Length -and $Path.StartsWith($script:AgentMemoryRoot, [System.StringComparison]::Ordinal)
}

function ConvertFrom-AgentMemoryStatusRecord {
    <#
    .SYNOPSIS
        Return one Path and Deleted object per memory path of NUL-separated git status --porcelain=v1 -z output.
    .DESCRIPTION
        Each record is two status characters, a space, and the path. A rename or copy record is
        followed by its source path, which is skipped. Only paths strictly below
        .claude/agent-memory/ are returned, once each, in ordinal order. Deleted is true when
        every record that names the path has D in its index column or its worktree column.
        ConvertFrom-AgentMemoryStatusText returns the Path values of this list.
    .PARAMETER Text
        The status output.
    .OUTPUTS
        System.Management.Automation.PSCustomObject[] with Path and Deleted.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject[]], [System.Object[]])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    $deleted = [System.Collections.Generic.SortedDictionary[string, bool]]::new([System.StringComparer]::Ordinal)
    $records = @(([string]$Text).Split([char]0))
    $index = 0
    while ($index -lt $records.Count) {
        $record = $records[$index]
        $index++
        if ($record.Length -lt 4) { continue }
        if ($record[0] -eq 'R' -or $record[0] -eq 'C') { $index++ }
        $path = $record.Substring(3)
        if (-not (Test-AgentMemoryPath -Path $path)) { continue }
        $isDeletion = $record[0] -ceq 'D' -or $record[1] -ceq 'D'
        $deleted[$path] = if ($deleted.ContainsKey($path)) { $deleted[$path] -and $isDeletion } else { $isDeletion }
    }
    $result = foreach ($entry in $deleted.GetEnumerator()) { [pscustomobject]@{ Path = $entry.Key; Deleted = $entry.Value } }
    return [pscustomobject[]]@($result)
}

function ConvertFrom-AgentMemoryStatusText {
    <#
    .SYNOPSIS
        Return the memory paths of NUL-separated git status --porcelain=v1 -z output.
    .DESCRIPTION
        Each record is two status characters, a space, and the path. A rename or copy record is
        followed by its source path, which is skipped. Only paths strictly below
        .claude/agent-memory/ are returned, once each, in ordinal order. The paths are the Path
        values of ConvertFrom-AgentMemoryStatusRecord.
    .PARAMETER Text
        The status output.
    .OUTPUTS
        System.String[]
    #>
    [CmdletBinding()]
    [OutputType([string[]], [System.Object[]])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    return [string[]]@(ConvertFrom-AgentMemoryStatusRecord -Text $Text | ForEach-Object { $_.Path })
}

function Get-AgentMemoryMode {
    <#
    .SYNOPSIS
        Return ignored when git check-ignore -q .claude/agent-memory/ exited 0, else tracked.
    .PARAMETER CheckIgnoreExitCode
        The exit code of git check-ignore -q .claude/agent-memory/ at the worktree root.
    .OUTPUTS
        System.String
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)][int] $CheckIgnoreExitCode)

    if ($CheckIgnoreExitCode -eq 0) { return 'ignored' }
    return 'tracked'
}

function ConvertTo-AgentMemoryParseResult {
    # Build the uniform Valid/Value/Detail result of the two parsers.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([bool] $Valid, $Value, [string] $Detail)

    return [pscustomobject]@{ Valid = $Valid; Value = $Value; Detail = $Detail }
}

function Get-AgentMemoryUnknownKey {
    # Return the first property name of a JSON object that is not in the allowed set, or $null.
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory)] $Object, [Parameter(Mandatory)][string[]] $Allowed)

    foreach ($name in @($Object.PSObject.Properties.Name)) {
        if ($Allowed -cnotcontains $name) { return [string]$name }
    }
    return $null
}

function ConvertFrom-AgentMemoryJsonObject {
    # Parse JSON text into one object; return $null for malformed text or a non-object document.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    try {
        $document = ConvertFrom-Json -InputObject $Text -NoEnumerate -ErrorAction Stop
    } catch {
        return $null
    }
    if ($document -isnot [System.Management.Automation.PSCustomObject]) { return $null }
    return $document
}

function Test-AgentMemorySchemaVersion {
    # Return true when the value is the JSON integer 1.
    [CmdletBinding()]
    [OutputType([bool])]
    param([AllowNull()] $Value)

    return ($Value -is [int] -or $Value -is [long]) -and $Value -eq 1
}

function ConvertFrom-AgentMemoryConfig {
    <#
    .SYNOPSIS
        Parse and validate config/agent-memory.json (decision D-7).
    .DESCRIPTION
        Valid only for a JSON object with exactly the keys schema_version (the integer 1) and
        privacy_patterns, a non-empty repository-relative path with no leading '/', no '..'
        segment, no backslash, and no drive colon. Value is the pattern file path.
    .PARAMETER Text
        The configuration file text.
    .OUTPUTS
        System.Management.Automation.PSCustomObject with Valid, Value, and Detail.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    $document = ConvertFrom-AgentMemoryJsonObject -Text $Text
    if ($null -eq $document) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail 'config/agent-memory.json is not a JSON object' }
    $unknown = Get-AgentMemoryUnknownKey -Object $document -Allowed $script:AgentMemoryConfigKey
    if ($null -ne $unknown) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail "config/agent-memory.json has the unknown key '$unknown'" }
    $names = @($document.PSObject.Properties.Name)
    foreach ($key in $script:AgentMemoryConfigKey) {
        if ($names -cnotcontains $key) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail "config/agent-memory.json is missing the key '$key'" }
    }
    if (-not (Test-AgentMemorySchemaVersion -Value $document.schema_version)) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail 'config/agent-memory.json schema_version is not the integer 1' }
    $pointer = $document.privacy_patterns
    $detail = if ($pointer -isnot [string] -or [string]::IsNullOrWhiteSpace($pointer)) { 'privacy_patterns is not a non-empty string' }
    elseif ($pointer.StartsWith('/', [System.StringComparison]::Ordinal)) { 'privacy_patterns starts with /' }
    elseif ($pointer.Contains('\')) { 'privacy_patterns contains a backslash' }
    elseif ($pointer.Contains(':')) { 'privacy_patterns contains a drive colon' }
    elseif (@($pointer.Split('/') | Where-Object { $_ -ceq '..' }).Count -gt 0) { 'privacy_patterns has a .. segment' }
    else { '' }
    if ($detail) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail $detail }
    return ConvertTo-AgentMemoryParseResult -Valid $true -Value ([string]$pointer) -Detail ''
}

function ConvertTo-AgentMemoryPattern {
    # Build one pattern object; Regex is $null for the git-user-name kind.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([string] $Id, [string] $Kind, [AllowNull()][regex] $Regex, [bool] $AllowNoreply)

    return [pscustomobject]@{ Id = $Id; Kind = $Kind; Regex = $Regex; AllowNoreply = $AllowNoreply }
}

function ConvertFrom-AgentMemoryPatternEntry {
    # Validate one patterns[] entry; return the pattern object or a string naming the failed rule.
    [CmdletBinding()]
    [OutputType([pscustomobject], [string])]
    param([AllowNull()] $Entry, [int] $Position)

    if ($Entry -isnot [System.Management.Automation.PSCustomObject]) { return "patterns entry $Position is not an object" }
    $unknown = Get-AgentMemoryUnknownKey -Object $Entry -Allowed $script:AgentMemoryPatternEntryKey
    if ($null -ne $unknown) { return "patterns entry $Position has the unknown key '$unknown'" }
    $names = @($Entry.PSObject.Properties.Name)
    $id = if ($names -ccontains 'id') { $Entry.id } else { $null }
    if ($id -isnot [string] -or [string]::IsNullOrWhiteSpace($id)) { return "patterns entry $Position has no id" }
    $kind = if ($names -ccontains 'kind') { $Entry.kind } else { $null }
    if ($kind -ceq 'git-user-name') { return ConvertTo-AgentMemoryPattern -Id $id -Kind $kind -Regex $null -AllowNoreply $false }
    if ($kind -cne 'regex') { return "pattern '$id' has an unknown kind" }
    $source = if ($names -ccontains 'source') { $Entry.source } else { $null }
    $flags = if ($names -ccontains 'flags') { $Entry.flags } else { '' }
    if ($source -isnot [string] -or $source.Length -eq 0) { return "pattern '$id' has no source" }
    if ($flags -isnot [string] -or $flags -cnotmatch '^i?$') { return "pattern '$id' has unsupported flags" }
    $options = [System.Text.RegularExpressions.RegexOptions]::CultureInvariant
    if ($flags -ceq 'i') { $options = $options -bor [System.Text.RegularExpressions.RegexOptions]::IgnoreCase }
    try {
        $regex = [regex]::new($source, $options)
    } catch {
        return "pattern '$id' has an invalid source"
    }
    return ConvertTo-AgentMemoryPattern -Id $id -Kind $kind -Regex $regex -AllowNoreply $false
}

function Get-AgentMemoryAllowedId {
    # Validate the allow[] list against the known ids; return the allowed id list or a string naming the failed rule.
    [CmdletBinding()]
    [OutputType([string[]], [string], [System.Object[]])]
    param([AllowNull()] $Allow, [string[]] $KnownId)

    if ($Allow -isnot [array]) { return 'allow is not an array' }
    $allowed = [System.Collections.Generic.List[string]]::new()
    $position = 0
    foreach ($rule in $Allow) {
        if ($rule -isnot [System.Management.Automation.PSCustomObject]) { return "allow entry $position is not an object" }
        $unknown = Get-AgentMemoryUnknownKey -Object $rule -Allowed $script:AgentMemoryAllowEntryKey
        if ($null -ne $unknown) { return "allow entry $position has the unknown key '$unknown'" }
        $names = @($rule.PSObject.Properties.Name)
        if ($names -cnotcontains 'rule' -or $rule.rule -cne 'noreply') { return "allow entry $position has an unknown rule" }
        if ($names -cnotcontains 'pattern_id' -or $KnownId -cnotcontains [string]$rule.pattern_id) { return "allow entry $position names no known pattern" }
        $allowed.Add([string]$rule.pattern_id)
        $position++
    }
    return , [string[]]$allowed.ToArray()
}

function ConvertFrom-AgentMemoryPatternText {
    <#
    .SYNOPSIS
        Parse a pattern file in the push-down privacy schema version 1 (decision D-7).
    .DESCRIPTION
        Valid only for a JSON object whose keys are schema_version (the integer 1), patterns (an
        array), and optionally allow (an array). A pattern has the keys id, kind, source, flags,
        and description; kind is regex (with a source and the flags '' or 'i') or git-user-name.
        An allow entry has the keys pattern_id, rule, and reason; rule is noreply and pattern_id
        names a pattern. Any other key, kind, rule, or version is invalid. Value is the pattern
        list; AllowNoreply is set on each pattern an allow entry names.
    .PARAMETER Text
        The pattern file text.
    .OUTPUTS
        System.Management.Automation.PSCustomObject with Valid, Value, and Detail.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    $document = ConvertFrom-AgentMemoryJsonObject -Text $Text
    if ($null -eq $document) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail 'the pattern file is not a JSON object' }
    $unknown = Get-AgentMemoryUnknownKey -Object $document -Allowed $script:AgentMemoryPatternFileKey
    if ($null -ne $unknown) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail "the pattern file has the unknown key '$unknown'" }
    $names = @($document.PSObject.Properties.Name)
    if ($names -cnotcontains 'schema_version' -or -not (Test-AgentMemorySchemaVersion -Value $document.schema_version)) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail 'the pattern file schema_version is not the integer 1' }
    if ($names -cnotcontains 'patterns' -or $document.patterns -isnot [array]) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail 'the pattern file patterns value is not an array' }
    $patterns = [System.Collections.Generic.List[pscustomobject]]::new()
    $position = 0
    foreach ($entry in $document.patterns) {
        $pattern = ConvertFrom-AgentMemoryPatternEntry -Entry $entry -Position $position
        if ($pattern -is [string]) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail $pattern }
        if (@($patterns | Where-Object { $_.Id -ceq $pattern.Id }).Count -gt 0) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail "pattern '$($pattern.Id)' is listed twice" }
        $patterns.Add($pattern)
        $position++
    }
    $allowed = [string[]]@()
    if ($names -ccontains 'allow') {
        $allowed = Get-AgentMemoryAllowedId -Allow $document.allow -KnownId ([string[]]@($patterns | ForEach-Object { $_.Id }))
        if ($allowed -is [string]) { return ConvertTo-AgentMemoryParseResult -Valid $false -Value $null -Detail $allowed }
    }
    foreach ($pattern in $patterns) { $pattern.AllowNoreply = $allowed -ccontains $pattern.Id }
    return ConvertTo-AgentMemoryParseResult -Valid $true -Value ([pscustomobject[]]$patterns.ToArray()) -Detail ''
}

function Get-AgentMemoryBaselinePattern {
    <#
    .SYNOPSIS
        Return the built-in host-token baseline cleanup-wt-host-tokens-v1 (pattern ids HT1 to HT6).
    .DESCRIPTION
        The ids and expressions equal those of preserve_scan_host_tokens in the cleanup preserve
        library; every expression matches case-insensitively and no allow rule applies.
    .OUTPUTS
        System.Management.Automation.PSCustomObject[]
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject[]], [System.Object[]])]
    param()

    $options = [System.Text.RegularExpressions.RegexOptions]::CultureInvariant -bor [System.Text.RegularExpressions.RegexOptions]::IgnoreCase
    $patterns = foreach ($id in $script:AgentMemoryBaselineSource.Keys) {
        ConvertTo-AgentMemoryPattern -Id $id -Kind 'regex' -Regex ([regex]::new($script:AgentMemoryBaselineSource[$id], $options)) -AllowNoreply $false
    }
    return [pscustomobject[]]@($patterns)
}

function Test-AgentMemoryNoreplyMatch {
    # Return true when the local part or the domain of a matched address contains noreply.
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][string] $Value)

    return $Value.IndexOf('noreply', [System.StringComparison]::OrdinalIgnoreCase) -ge 0
}

function Find-AgentMemoryPrivacyFinding {
    <#
    .SYNOPSIS
        Scan one memory file's text; return one finding per matching pattern.
    .DESCRIPTION
        A regex pattern matches when any match remains after the noreply allow rule (for a
        pattern that carries it). A git-user-name pattern matches the trimmed GitUserName
        case-insensitively and is skipped when the value is blank. Each finding carries only
        RelativePath and PatternId; the matched text is never returned.
    .PARAMETER RelativePath
        The repository-relative path of the scanned file.
    .PARAMETER Text
        The file text.
    .PARAMETER Pattern
        The patterns to apply: the baseline, followed by the pointed patterns when present.
    .PARAMETER GitUserName
        The git config user.name value, or empty.
    .OUTPUTS
        System.Management.Automation.PSCustomObject[]
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject[]], [System.Object[]])]
    param(
        [Parameter(Mandatory)][string] $RelativePath,
        [AllowNull()][AllowEmptyString()][string] $Text,
        [AllowNull()][AllowEmptyCollection()][object[]] $Pattern,
        [AllowNull()][AllowEmptyString()][string] $GitUserName
    )

    $content = [string]$Text
    $userName = ([string]$GitUserName).Trim()
    $findings = [System.Collections.Generic.List[pscustomobject]]::new()
    foreach ($entry in @($Pattern)) {
        if ($null -eq $entry) { continue }
        $matched = if ($entry.Kind -ceq 'git-user-name') {
            $userName.Length -gt 0 -and $content.IndexOf($userName, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
        } else {
            @($entry.Regex.Matches($content) | Where-Object { -not ($entry.AllowNoreply -and (Test-AgentMemoryNoreplyMatch -Value $_.Value)) }).Count -gt 0
        }
        if ($matched) { $findings.Add([pscustomobject]@{ RelativePath = $RelativePath; PatternId = [string]$entry.Id }) }
    }
    return $findings.ToArray()
}

Export-ModuleMember -Function @(
    'Test-AgentMemoryPath'
    'ConvertFrom-AgentMemoryStatusRecord'
    'ConvertFrom-AgentMemoryStatusText'
    'Get-AgentMemoryMode'
    'ConvertFrom-AgentMemoryConfig'
    'ConvertFrom-AgentMemoryPatternText'
    'Get-AgentMemoryBaselinePattern'
    'Find-AgentMemoryPrivacyFinding'
)
