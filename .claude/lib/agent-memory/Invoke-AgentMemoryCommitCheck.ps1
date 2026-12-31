<#
.SYNOPSIS
    Agent memory commit check: list the memory paths to stage and scan them before staging (issue #1273).

.DESCRIPTION
    Run by a coordinator at each memory commit point, for the worktree it commits. It never
    stages: the coordinator issues git add -- <paths> itself after a passing check.

      - Ignored mode (git check-ignore -q .claude/agent-memory/ exits 0): exit 0 with the JSON
        object {"mode":"ignored","paths":[],"scan":{"pattern_source":"none","result":"skipped"}}.
      - Tracked mode: lists the changed and untracked paths below .claude/agent-memory/, reads the
        optional config/agent-memory.json and the pattern file it points at, and scans the listed
        files with the built-in baseline cleanup-wt-host-tokens-v1 and the pointed patterns.
        Clean: exit 0 with JSON mode, paths, and scan (pattern_source and result clean).
      - A finding: exit 3 with one AGENT_MEMORY_PRIVACY_FINDING: <relative path> <pattern id> line
        per finding on stderr; the matched text is never printed.
      - An invalid pointer or pattern file: exit 2 with AGENT_MEMORY_PRIVACY_CONFIG_INVALID: <detail>.
      - A git failure: exit 1 with AGENT_MEMORY_CHECK_FAILED: <detail>.
      - A listed path that is not a deletion and whose file cannot be read: exit 1 with exactly
        one line AGENT_MEMORY_CHECK_FAILED: <relative path> could not be read., no finding line,
        and no JSON. A listed deletion is skipped.
    Exit 2 and exit 3 are both stops.

.PARAMETER WorktreeRoot
    The root of the worktree whose memory is committed. Every printed path is repository-relative.

.PARAMETER StartProcess
    Seam: called with a System.Diagnostics.ProcessStartInfo; returns the started process.

.PARAMETER InvokeGit
    Seam: called with the worktree root and the git arguments; returns ExitCode and Output. The
    default starts git through StartProcess and decodes its output as UTF-8 whatever the console
    code page is, without changing any process-wide setting.

.PARAMETER ReadFile
    Seam: called with an absolute path; returns the file text (empty for an empty file), or $null
    when no file exists.

.PARAMETER WriteLine
    Seam: called with the stream name (Output or Error) and one line.

.NOTES
    PowerShell 7+. Imports AgentMemoryCommit.psm1 from its own directory.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string] $WorktreeRoot,
    [scriptblock] $StartProcess = {
        param([System.Diagnostics.ProcessStartInfo] $StartInfo)
        [System.Diagnostics.Process]::Start($StartInfo)
    },
    [scriptblock] $InvokeGit,
    [scriptblock] $ReadFile = {
        param([string] $Path)
        if (Test-Path -LiteralPath $Path -PathType Leaf) { [string](Get-Content -LiteralPath $Path -Raw) } else { $null }
    },
    [scriptblock] $WriteLine = {
        param([string] $Stream, [string] $Line)
        if ($Stream -ceq 'Error') { [Console]::Error.WriteLine($Line) } else { [Console]::Out.WriteLine($Line) }
    }
)

Set-StrictMode -Version Latest
Import-Module (Join-Path $PSScriptRoot 'AgentMemoryCommit.psm1') -ErrorAction Stop

function Invoke-AgentMemoryGitProcess {
    # Run git -C <root> <arguments> without a shell and decode both streams as UTF-8 without BOM.
    # Standard error is drained concurrently; the process is disposed on every path.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([string] $Root, [string[]] $Arguments, [scriptblock] $Start)

    $utf8 = [System.Text.UTF8Encoding]::new($false)
    $startInfo = [System.Diagnostics.ProcessStartInfo]::new('git')
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $startInfo.StandardOutputEncoding = $utf8
    $startInfo.StandardErrorEncoding = $utf8
    foreach ($argument in @('-C', $Root) + @($Arguments)) { $startInfo.ArgumentList.Add([string]$argument) }
    $process = & $Start $startInfo
    try {
        $errorText = $process.StandardError.ReadToEndAsync()
        $output = $process.StandardOutput.ReadToEnd()
        $process.WaitForExit()
        [void]$errorText.GetAwaiter().GetResult()
        return [pscustomobject]@{ ExitCode = [int]$process.ExitCode; Output = ([string]$output).TrimEnd([char[]]"`r`n") }
    } finally {
        if ($null -ne $process) { $process.Dispose() }
    }
}

function Invoke-AgentMemoryCommitCheckCore {
    # Run the check and return ExitCode and the Output and Error lines; no process exits here.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([string] $Root, [scriptblock] $Git, [scriptblock] $Read)

    $result = [pscustomobject]@{ ExitCode = 0; Output = [System.Collections.Generic.List[string]]::new(); Error = [System.Collections.Generic.List[string]]::new() }
    $ignore = & $Git $Root ([string[]]@('check-ignore', '-q', '.claude/agent-memory/'))
    if ((Get-AgentMemoryMode -CheckIgnoreExitCode ([int]$ignore.ExitCode)) -ceq 'ignored') {
        $result.Output.Add((ConvertTo-Json -Compress -Depth 4 -InputObject ([ordered]@{ mode = 'ignored'; paths = @(); scan = [ordered]@{ pattern_source = 'none'; result = 'skipped' } })))
        return $result
    }
    $status = & $Git $Root ([string[]]@('status', '--porcelain=v1', '-z', '--untracked-files=all', '--', '.claude/agent-memory/'))
    if ([int]$status.ExitCode -ne 0) {
        $result.ExitCode = 1
        $result.Error.Add("AGENT_MEMORY_CHECK_FAILED: git status exited $($status.ExitCode).")
        return $result
    }
    $records = @(ConvertFrom-AgentMemoryStatusRecord -Text ([string]$status.Output))
    $paths = [string[]]@($records | ForEach-Object { $_.Path })

    $patterns = [System.Collections.Generic.List[object]]::new()
    $patterns.AddRange([object[]]@(Get-AgentMemoryBaselinePattern))
    $source = 'baseline'
    $configText = & $Read (Join-Path $Root 'config/agent-memory.json')
    if ($null -ne $configText) {
        $config = ConvertFrom-AgentMemoryConfig -Text ([string]$configText)
        $patternText = if ($config.Valid) { & $Read (Join-Path $Root $config.Value) } else { $null }
        $parsed = if ($config.Valid -and $null -ne $patternText) { ConvertFrom-AgentMemoryPatternText -Text ([string]$patternText) } else { $null }
        $detail = if (-not $config.Valid) { $config.Detail } elseif ($null -eq $parsed) { "the pattern file $($config.Value) does not exist" } elseif (-not $parsed.Valid) { $parsed.Detail } else { '' }
        if ($detail) {
            $result.ExitCode = 2
            $result.Error.Add("AGENT_MEMORY_PRIVACY_CONFIG_INVALID: $detail.")
            return $result
        }
        $patterns.AddRange([object[]]@($parsed.Value))
        $source = "baseline+$($config.Value)"
    }

    $userName = ''
    if (@($patterns | Where-Object { $_.Kind -ceq 'git-user-name' }).Count -gt 0) {
        $name = & $Git $Root ([string[]]@('config', 'user.name'))
        if ([int]$name.ExitCode -eq 0) { $userName = [string]$name.Output }
    }
    foreach ($record in $records) {
        $text = & $Read (Join-Path $Root $record.Path)
        if ($null -eq $text) {
            if ($record.Deleted) { continue }
            # Fail closed: a listed note that cannot be read is never reported as clean.
            $result.ExitCode = 1
            $result.Error.Clear()
            $result.Error.Add("AGENT_MEMORY_CHECK_FAILED: $($record.Path) could not be read.")
            return $result
        }
        foreach ($finding in @(Find-AgentMemoryPrivacyFinding -RelativePath $record.Path -Text ([string]$text) -Pattern $patterns.ToArray() -GitUserName $userName)) {
            $result.Error.Add("AGENT_MEMORY_PRIVACY_FINDING: $($finding.RelativePath) $($finding.PatternId)")
        }
    }
    if ($result.Error.Count -gt 0) {
        $result.ExitCode = 3
        return $result
    }
    $result.Output.Add((ConvertTo-Json -Compress -Depth 4 -InputObject ([ordered]@{ mode = 'tracked'; paths = [string[]]$paths; scan = [ordered]@{ pattern_source = $source; result = 'clean' } })))
    return $result
}

if ($null -eq $InvokeGit) {
    # The default git seam: start git through StartProcess with UTF-8 decoding. The seam runs in
    # this script's scope, so it resolves $gitStart and the script function at call time.
    $gitStart = $StartProcess
    $InvokeGit = { param([string] $Root, [string[]] $Arguments) Invoke-AgentMemoryGitProcess -Root $Root -Arguments $Arguments -Start $gitStart }
}
$check = Invoke-AgentMemoryCommitCheckCore -Root $WorktreeRoot -Git $InvokeGit -Read $ReadFile
foreach ($line in $check.Output) { & $WriteLine 'Output' $line }
foreach ($line in $check.Error) { & $WriteLine 'Error' $line }
exit $check.ExitCode
