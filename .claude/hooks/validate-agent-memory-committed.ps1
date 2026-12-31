<#
.SYNOPSIS
    SubagentStop completion check: blocks a coordinator stop while agent memory is uncommitted (issue #1273).

.NOTES
    Registered in .claude/settings.json for the matcher
    orchestrator|epic-orchestrator|parallel-orchestrator|epic-planner|parallel-planner. Reads the
    SubagentStop envelope through the shared envelope helper (subagentstop-envelope.ps1) and
    resolves the coordinator's worktree with Resolve-SubagentStopTargetWorktree
    (subagentstop-target-worktree.ps1), falling back to the payload cwd and then to the session
    root. One bounded git status read of .claude/agent-memory/ follows:
      - non-empty output blocks with AGENT_MEMORY_UNCOMMITTED: <n> file(s): <first paths>;
      - empty output, which includes a worktree that ignores .claude/agent-memory/, emits nothing;
      - a git failure writes AGENT_MEMORY_CHECK_UNAVAILABLE: <detail> to stderr and allows;
      - with stop_hook_active true the finding is written to stderr and the stop is allowed.
    A hook dependency that fails to load blocks with exit 2 and the
    validate-agent-memory-committed: prefix before any git read. An unhandled error during
    validation blocks with exit 2 and a reason. There is no Codex twin of this hook.
    AUTHORITY: PowerShell-authoritative. This hook starts no interpreter process.
#>

[CmdletBinding()]
param()
$script:HookDependencyGuardLoadFailed = $false; try { . (Join-Path $PSScriptRoot 'hook-dependency-guard.ps1') } catch { $script:HookDependencyGuardLoadFailed = $true }
try { . (Join-Path $PSScriptRoot 'subagentstop-envelope.ps1') } catch { Add-HookDependencyFailure -Name 'subagentstop-envelope.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'subagentstop-target-worktree.ps1') } catch { Add-HookDependencyFailure -Name 'subagentstop-target-worktree.ps1' -ErrorRecord $_ }

$script:AgentMemoryStopRoot = '.claude/agent-memory/'
$script:AgentMemoryStopListedPathLimit = 5

function Invoke-AgentMemoryStopGitExe {
    <#
    .SYNOPSIS
        Run git with the given arguments. The single executable seam of this hook.
    .PARAMETER GitArgs
        The git arguments.
    .PARAMETER GitInvoker
        The scriptblock that runs git; a unit test passes a test-local stand-in that sets
        $global:LASTEXITCODE, so this body runs without starting a process.
    .OUTPUTS
        System.Management.Automation.PSCustomObject with ExitCode and Output.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory)][string[]] $GitArgs,
        [scriptblock] $GitInvoker = { param([string[]] $Arguments) & git @Arguments 2>$null }
    )

    $output = & $GitInvoker $GitArgs
    return [pscustomobject]@{ ExitCode = $global:LASTEXITCODE; Output = (@($output) -join '') }
}

function Get-AgentMemoryStopStatus {
    <#
    .SYNOPSIS
        Status seam: one git status --porcelain=v1 -z read bounded to the .claude/agent-memory/ pathspec.
    .PARAMETER WorktreeRoot
        The directory git runs in.
    .OUTPUTS
        System.Management.Automation.PSCustomObject with ExitCode and Output.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)][string] $WorktreeRoot)

    return Invoke-AgentMemoryStopGitExe -GitArgs ([string[]]@('-C', $WorktreeRoot, 'status', '--porcelain=v1', '-z', '--untracked-files=all', '--', $script:AgentMemoryStopRoot))
}

function Get-AgentMemoryStopPath {
    <#
    .SYNOPSIS
        Return the memory paths of NUL-separated porcelain v1 status output (pure).
    .DESCRIPTION
        Each record is two status characters, a space, and the path; the source path that follows
        a rename or copy record is skipped. Only paths strictly below .claude/agent-memory/ count.
    .PARAMETER Text
        The status output.
    .OUTPUTS
        System.String[]
    #>
    [CmdletBinding()]
    [OutputType([string[]], [System.Object[]])]
    param([AllowNull()][AllowEmptyString()][string] $Text)

    $paths = [System.Collections.Generic.List[string]]::new()
    $records = @(([string]$Text).Split([char]0))
    $index = 0
    while ($index -lt $records.Count) {
        $record = $records[$index]
        $index++
        if ($record.Length -lt 4) { continue }
        if ($record[0] -ceq 'R' -or $record[0] -ceq 'C') { $index++ }
        $path = $record.Substring(3)
        if ($path.Length -gt $script:AgentMemoryStopRoot.Length -and $path.StartsWith($script:AgentMemoryStopRoot, [System.StringComparison]::Ordinal)) { $paths.Add($path) }
    }
    return $paths.ToArray()
}

function Invoke-AgentMemoryCommittedValidation {
    <#
    .SYNOPSIS
        Read the SubagentStop envelope and report uncommitted agent memory in the coordinator's worktree.
    .DESCRIPTION
        Returns Ok, Message, and Warning. Ok is $false only when memory paths remain uncommitted and
        stop_hook_active is not true. Warning carries the stderr text of an allowed stop.
    .PARAMETER InputText
        The envelope text; omitted, standard input is read.
    .PARAMETER SessionRoot
        The hook's session root; default the process directory.
    .PARAMETER ReadTranscriptHead
        Optional transcript seam passed to Resolve-SubagentStopTargetWorktree.
    .PARAMETER WorktreeListInvoker
        Optional worktree-listing seam passed to Resolve-SubagentStopTargetWorktree.
    .PARAMETER StatusReader
        Status seam called with the worktree root; default Get-AgentMemoryStopStatus.
    .OUTPUTS
        System.Collections.Hashtable
    #>
    [CmdletBinding()]
    [OutputType([hashtable])]
    param(
        [AllowNull()][AllowEmptyString()][string] $InputText,
        [AllowNull()][AllowEmptyString()][string] $SessionRoot,
        [scriptblock] $ReadTranscriptHead,
        [scriptblock] $WorktreeListInvoker,
        [scriptblock] $StatusReader = { param([string] $Root) Get-AgentMemoryStopStatus -WorktreeRoot $Root }
    )
    $dependencyDecision = Get-HookDependencyFailureDecision -HookEvent SubagentStop -ReasonPrefix 'validate-agent-memory-committed:'
    if ($null -ne $dependencyDecision) { return $dependencyDecision }
    $envelope = if ($PSBoundParameters.ContainsKey('InputText')) { Read-SubagentStopEnvelope -InputText $InputText } else { Read-SubagentStopEnvelope }
    $sessionDirectory = if ([string]::IsNullOrWhiteSpace($SessionRoot)) { (Get-Location).Path } else { $SessionRoot }
    if ($null -eq $envelope.Envelope) {
        return @{ Ok = $true; Message = $null; Warning = "AGENT_MEMORY_CHECK_UNAVAILABLE: the SubagentStop envelope could not be read ($($envelope.Anomaly))." }
    }
    $targetArguments = @{ Envelope = $envelope.Envelope; AdvertisedPath = [string[]]@(); SessionRoot = $sessionDirectory }
    if ($null -ne $ReadTranscriptHead) { $targetArguments['ReadTranscriptHead'] = $ReadTranscriptHead }
    if ($null -ne $WorktreeListInvoker) { $targetArguments['WorktreeListInvoker'] = $WorktreeListInvoker }
    $target = Resolve-SubagentStopTargetWorktree @targetArguments
    $cwd = @($envelope.Envelope.PSObject.Properties | Where-Object { $_.Name -ceq 'cwd' -and $_.Value -is [string] -and $_.Value })
    $root = if (-not [string]::IsNullOrWhiteSpace([string]$target.WorktreeRoot)) { [string]$target.WorktreeRoot } elseif ($cwd.Count -gt 0) { [string]$cwd[0].Value } else { $sessionDirectory }

    try {
        $status = & $StatusReader $root
    } catch {
        return @{ Ok = $true; Message = $null; Warning = "AGENT_MEMORY_CHECK_UNAVAILABLE: git status could not run: $(([string]$_.Exception.Message -split "`r?`n")[0])" }
    }
    if ($null -eq $status -or [int]$status.ExitCode -ne 0) {
        $exitCode = if ($null -eq $status) { 'no result' } else { "exit $($status.ExitCode)" }
        return @{ Ok = $true; Message = $null; Warning = "AGENT_MEMORY_CHECK_UNAVAILABLE: git status of .claude/agent-memory/ failed ($exitCode); the stop is allowed." }
    }
    $paths = [string[]]@(Get-AgentMemoryStopPath -Text ([string]$status.Output))
    if ($paths.Count -eq 0) { return @{ Ok = $true; Message = $null; Warning = $null } }

    $listed = ($paths | Select-Object -First $script:AgentMemoryStopListedPathLimit) -join ', '
    $message = "AGENT_MEMORY_UNCOMMITTED: $($paths.Count) file(s): $listed. Run Invoke-AgentMemoryCommitCheck.ps1 for this worktree, stage the listed paths with git add -- <paths>, and commit them on this checkout's non-trunk branch before stopping."
    if ($envelope.StopHookActive) { return @{ Ok = $true; Message = $null; Warning = $message } }
    return @{ Ok = $false; Message = $message; Warning = $null }
}

if ($MyInvocation.InvocationName -eq '.') { return }
if ($script:HookDependencyGuardLoadFailed) { [Console]::Error.WriteLine('validate-agent-memory-committed: hook-dependency-guard.ps1 failed to load; the gate fails closed.'); exit 2 }
$dependencyDecision = Get-HookDependencyFailureDecision -HookEvent SubagentStop -ReasonPrefix 'validate-agent-memory-committed:'
if ($null -ne $dependencyDecision) { [Console]::Error.WriteLine($dependencyDecision.Reason); exit $dependencyDecision.ExitCode }
try { $result = Invoke-AgentMemoryCommittedValidation }
catch { Exit-SubagentStopBlock -Message ('validate-agent-memory-committed: validator error: ' + ([string]$_.Exception.Message -split "`r?`n")[0] + '; the gate fails closed.' + "`n" + 'This condition is not repairable by the subagent. Report it to the operator and halt.') }
if ($result.Warning) { [Console]::Error.WriteLine($result.Warning) }
if (-not $result.Ok) { Exit-SubagentStopBlock -Message $result.Message }
exit 0
