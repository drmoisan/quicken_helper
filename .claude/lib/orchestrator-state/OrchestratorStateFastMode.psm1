<#
.SYNOPSIS
    Epic fast-mode predicates of the PowerShell orchestrator-state validator (issue #1246).

.DESCRIPTION
    Destination-runtime PowerShell port of the Python authority in
    `scripts/dev_tools/_orchestrator_state_route_gates.py`: the child fast predicate
    that waives the pr_gate and pr-author receipt completion requirements, and the
    completion error for a fast-mode checkpoint that does not opt out of per-child CI.
    Error strings are byte-identical to Python and TypeScript and pinned by the corpus
    `tests/fixtures/orchestrator_state_fast_mode/`.

    Every function is pure: it reads no file, starts no process, and never mutates its
    input. Keys are read with ordinal (case-sensitive) member lookup, so a case variant
    of a key is absent.
    CONVENTION: this module fails fast at module scope and imports its siblings with -ErrorAction Stop.
#>

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Import the shared checkpoint-value primitives, resolved relative to this module's
# directory so the import travels with the pushed-down pack.
Import-Module (Join-Path -Path $PSScriptRoot -ChildPath 'OrchestratorStateCheckpointValue.psm1') -Force -ErrorAction Stop

# The child_ci value the child fast predicate requires, and the completion error for a
# fast-mode checkpoint that records any other value.
$script:FAST_MODE_CHILD_CI_VALUE = 'integration_only'
$script:FAST_MODE_CHILD_CI_ERROR = 'Checkpoint completion validation failed: fast_mode requires child_ci integration_only.'

function Test-OrchestratorStateJsonTrue {
    <#
    .SYNOPSIS
        Report whether a checkpoint member is present and the JSON boolean true.
    .PARAMETER State
        The parsed checkpoint object.
    .PARAMETER Name
        The member name, compared ordinally.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param(
        [Parameter(Mandatory = $true)][AllowNull()][object] $State,
        [Parameter(Mandatory = $true)][string] $Name
    )

    $value = (Get-CheckpointObjectOrdinalMember -Owner $State -Name $Name).Value
    return (($value -is [bool]) -and $value)
}

function Test-OrchestratorStateChildFastMode {
    <#
    .SYNOPSIS
        Report whether a checkpoint is a fast-mode epic child.
    .DESCRIPTION
        Mirrors is_child_fast_mode: epic_mode and fast_mode must be the JSON boolean
        true and child_ci the exact string integration_only.
    .PARAMETER State
        The parsed checkpoint object.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory = $true)][AllowNull()][object] $State)

    $childCi = (Get-CheckpointObjectOrdinalMember -Owner $State -Name 'child_ci').Value
    return ((Test-OrchestratorStateJsonTrue -State $State -Name 'epic_mode') -and
        ($childCi -is [string]) -and ($childCi -ceq $script:FAST_MODE_CHILD_CI_VALUE) -and
        (Test-OrchestratorStateJsonTrue -State $State -Name 'fast_mode'))
}

function Get-OrchestratorStateFastModeChildCiError {
    <#
    .SYNOPSIS
        Return the fast-mode child_ci completion error, or no error.
    .DESCRIPTION
        Mirrors validate_fast_mode_child_ci: when epic_mode and fast_mode are the JSON
        boolean true and child_ci is not exactly integration_only, returns the single
        fast-mode error; otherwise returns an empty array.
    .PARAMETER State
        The parsed checkpoint object.
    .OUTPUTS
        System.String[] - zero or one error string.
    #>
    [CmdletBinding()]
    [OutputType([string[]])]
    param([Parameter(Mandatory = $true)][AllowNull()][object] $State)

    $childCi = (Get-CheckpointObjectOrdinalMember -Owner $State -Name 'child_ci').Value
    $optedOut = ($childCi -is [string]) -and ($childCi -ceq $script:FAST_MODE_CHILD_CI_VALUE)
    if ((Test-OrchestratorStateJsonTrue -State $State -Name 'epic_mode') -and
        (Test-OrchestratorStateJsonTrue -State $State -Name 'fast_mode') -and -not $optedOut) {
        return [string[]]@($script:FAST_MODE_CHILD_CI_ERROR)
    }
    return [string[]]@()
}

Export-ModuleMember -Function Test-OrchestratorStateChildFastMode, Get-OrchestratorStateFastModeChildCiError
