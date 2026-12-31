<#
.SYNOPSIS
    Plans the recovery commit of a stopped epic or parallel child's uncommitted work (issue #1274).

.DESCRIPTION
    Run by the main session from the coordinator root:
    pwsh -NoProfile -File .claude/lib/child-recovery/Invoke-ChildWorktreeRecovery.ps1 -IssueNumber <N>

    Binds the real git, file, and clock seams to Invoke-ChildRecoveryPlan
    (ChildWorktreeRecovery.psm1), which resolves the child worktree through
    Resolve-AgentTargetWorktree, writes the receipt and message file under
    artifacts/orchestration/recovery/, and returns the add, commit, and push commands. This file
    holds no other logic: it prints the commands to standard output, each CHILD_RECOVERY_<CODE>
    line to standard error, and exits 0 (planned), 1 (unexpected error), 2 (input, checkpoint,
    record, worktree, or write failure), 3 (privacy finding), or 4 (nothing to commit).

.PARAMETER IssueNumber
    The child issue number.
.PARAMETER Mode
    Plan, the only mode.
.NOTES
    PowerShell 7+. Mirrored byte-identically under extensions/drm-harness/resources/claude-customizations/.
#>
[CmdletBinding()]
param(
    [long] $IssueNumber = 0,
    [ValidateSet('Plan')] [string] $Mode = 'Plan'
)

# Plan is the only mode; the parameter exists so a later mode can be added without a breaking change.
$null = $Mode
Import-Module (Join-Path $PSScriptRoot 'ChildWorktreeRecovery.psm1') -ErrorAction Stop

function Write-ChildWorktreeRecoveryLine {
    # Output seam: one line to standard output or standard error.
    [CmdletBinding()]
    param([Parameter(Mandatory)] [ValidateSet('Out', 'Error')] [string] $Stream, [Parameter(Mandatory)] [AllowEmptyString()] [string] $Text)

    if ($Stream -eq 'Out') { [Console]::Out.WriteLine($Text) } else { [Console]::Error.WriteLine($Text) }
}

function Get-ChildWorktreeRecoverySeam {
    # The real seams; each body is one line of I/O.
    [CmdletBinding()]
    [OutputType([hashtable])]
    param()

    return @{
        GitInvoker = { param($WorktreeRoot, [string[]] $Arguments) $lines = @(& git -C $WorktreeRoot @Arguments 2>$null); [pscustomobject]@{ ExitCode = $LASTEXITCODE; Output = ($lines -join "`n") } }
        ReadText   = { param($Path) if ([System.IO.File]::Exists($Path)) { [System.IO.File]::ReadAllText($Path) } else { $null } }
        WriteText  = { param($Path, $Content) $null = [System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($Path)); [System.IO.File]::WriteAllText($Path, $Content, [System.Text.UTF8Encoding]::new($false)) }
        Clock      = { [DateTime]::UtcNow }
    }
}

function Invoke-ChildWorktreeRecoveryEntryPoint {
    <#
    .SYNOPSIS
        Runs the plan with the real seams, prints its lines, and returns the exit code.
    #>
    [CmdletBinding()]
    [OutputType([int])]
    param([Parameter(Mandatory)] [long] $IssueNumber, [Parameter(Mandatory)] [string] $SessionRoot)

    try {
        $seam = Get-ChildWorktreeRecoverySeam
        $result = Invoke-ChildRecoveryPlan -IssueNumber $IssueNumber -SessionRoot $SessionRoot @seam
    } catch {
        Write-ChildWorktreeRecoveryLine -Stream Error -Text "CHILD_RECOVERY_UNEXPECTED: $($_.Exception.Message)"
        return 1
    }
    foreach ($line in @($result.Output)) { Write-ChildWorktreeRecoveryLine -Stream Out -Text $line }
    foreach ($line in @($result.Error)) { Write-ChildWorktreeRecoveryLine -Stream Error -Text $line }
    return [int] $result.ExitCode
}

# Guard allows dot-sourcing in tests without executing the entry point.
if ($MyInvocation.InvocationName -eq '.') { return }
exit (Invoke-ChildWorktreeRecoveryEntryPoint -IssueNumber $IssueNumber -SessionRoot (Get-Location).Path)
