<#
.SYNOPSIS
    Blocks implementation operations before orchestration readiness exists.
.DESCRIPTION
    Issue #1160: a regex hit of Test-ImplementationCommand is confirmed by the stage-2
    mention-host model of the -commands sibling, so a runner or staging word that is only a
    search, process, lookup, or output operand is not classified. In the single-feature branch
    the bookkeeping staging leg of the -bookkeeping sibling (configuration key bookkeeping_roots)
    runs after the cleanup leg and before the final deny; an invalid configuration adds its deny
    suffix after the cleanup suffix.
#>
[CmdletBinding()]
param()
$script:HookDependencyGuardLoadFailed = $false; try { . (Join-Path $PSScriptRoot 'hook-dependency-guard.ps1') } catch { $script:HookDependencyGuardLoadFailed = $true }


try { Import-Module (Join-Path $PSScriptRoot '../lib/hook-payload/HookPayload.psm1') -ErrorAction Stop } catch { Add-HookDependencyFailure -Name 'HookPayload.psm1' -ErrorRecord $_ }
# Development-docs root module (issue #1035): the known-root matchers of the
# dot-sourced helpers below read it, so it loads before them.
try { Import-Module (Join-Path $PSScriptRoot '../lib/development-docs/DevelopmentDocsRoot.psm1') -ErrorAction Stop } catch { Add-HookDependencyFailure -Name 'DevelopmentDocsRoot.psm1' -ErrorRecord $_ }

# Pure pathspec classifier for the issue #539 orchestration-bookkeeping staging exemption.
# Extracted to a dot-sourced sibling so this file stays inside the 500-line cap, following
# the enforce-pr-author-skill.ps1 headroom-split precedent.
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-helpers.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-helpers.ps1' -ErrorRecord $_ }

# Pure mode dispatch and per-mode readiness predicates for issue #554. A new sibling
# rather than an addition to the helpers file above, whose header declares a different
# normative contract and which lacks headroom; leaving that file byte-untouched is the
# proof the issue #539 exemption is behaviourally unchanged.
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-modes.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-modes.ps1' -ErrorRecord $_ }

# Epic-scope command and path legs (issue #663, decision D2), the three checkpoint read
# seams, the mode deny reason, and the target resolution with its import guard (issue
# #690), all relocated to this sibling to keep the gate inside the 500-line cap.
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-epic-scope.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-epic-scope.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-cleanup.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-cleanup.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-docs.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-docs.ps1' -ErrorRecord $_ }
# Parallel records leg (issue #1182): the pr-author receipt Write at a closed parallel coordinator root.
try { . (Join-Path $PSScriptRoot 'hook-parallel-records-context.ps1') } catch { Add-HookDependencyFailure -Name 'hook-parallel-records-context.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-parallel-records.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-parallel-records.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-release.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-release.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-release-receipt.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-release-receipt.ps1' -ErrorRecord $_ }

# Shared command-line parser (issue #545): per-segment scan text and structural matching.
try { . (Join-Path $PSScriptRoot 'hook-command-scanner.ps1') } catch { Add-HookDependencyFailure -Name 'hook-command-scanner.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'hook-command-invocation.ps1') } catch { Add-HookDependencyFailure -Name 'hook-command-invocation.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-commands.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-commands.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-classify.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-classify.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-bookkeeping.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-bookkeeping.ps1' -ErrorRecord $_ }
try { . (Join-Path $PSScriptRoot 'enforce-orchestration-preimplementation-gate-records.ps1') } catch { Add-HookDependencyFailure -Name 'enforce-orchestration-preimplementation-gate-records.ps1' -ErrorRecord $_ }

# Every orchestration checkpoint a planner or orchestrator surface writes. Writing one
# of these is orchestration bookkeeping, not implementation, so the gate must not
# require a ready checkpoint before the checkpoint itself can be created. The set is a
# list of repo-relative literals behind a single membership check: no directory prefix,
# no glob, and no absolute-path entry.
$script:CheckpointPaths = @(
    'artifacts/orchestration/orchestrator-state.json'
    'artifacts/orchestration/parallel-planner-state.json'
    'artifacts/orchestration/parallel-orchestrator-state.json'
    'artifacts/orchestration/epic-planner-state.json'
    'artifacts/orchestration/epic-orchestrator-state.json'
    'artifacts/orchestration/powershell-orchestrator-state.json'
    'artifacts/orchestration/csharp-orchestrator-state.json'
)

# Both markers must appear in the field-scoped prompt for a delegation to qualify as a
# preparation-mode kickoff. The literals are reused verbatim from
# .claude/skills/parallel-plan/SKILL.md and .claude/skills/epic-plan/SKILL.md.
$script:PreparationModeMarkers = @(
    'Preparation mode: true.'
    'route_id: preparation.'
)

function ConvertFrom-CheckpointJson {
    [CmdletBinding()]
    param([Parameter(Mandatory)][string] $Json)

    return $Json | ConvertFrom-Json -ErrorAction Stop
}

function Get-StringProperty {
    [CmdletBinding()]
    [OutputType([string])]
    param(
        [Parameter(Mandatory)][AllowNull()] $Value,
        [Parameter(Mandatory)][string] $Name
    )

    if ($null -eq $Value -or -not ($Value.PSObject.Properties.Name -contains $Name)) {
        return ''
    }
    return ([string]$Value.$Name).Trim()
}

function Test-FeatureDocumentationOrEvidencePath {
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][string] $NormalizedPath)

    # The segment anchor (^|/) admits both the repo-relative spelling and an
    # absolute spelling of the same feature document, which the Write tool
    # supplies by contract. -cmatch is deliberate and must not be normalized into
    # -match: String.StartsWith is case-sensitive, so the case-sensitive operator
    # is what preserves the previous semantics exactly. PowerShell -match is
    # case-insensitive and would widen this predicate.
    $activeAreas = @(Get-DevelopmentDocsKnownRootPrefix -Area 'active' | ForEach-Object { [regex]::Escape($_) })
    return $NormalizedPath -cmatch ('(^|/)(?:' + ($activeAreas -join '|') + ')')
}

function Test-ImplementationPath {
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][string] $NormalizedPath)

    if (Test-FeatureDocumentationOrEvidencePath -NormalizedPath $NormalizedPath) {
        return $false
    }
    # Segment-anchored and end-anchored, so an absolute spelling of a checkpoint is
    # exempt exactly as its repo-relative spelling already was. -match is
    # deliberate here and must not be narrowed into -cmatch: -contains was
    # case-insensitive, so the case-insensitive operator is what preserves the
    # previous semantics exactly.
    #
    # Accepted widening: this also exempts a path OUTSIDE the workspace whose tail
    # is an artifacts/orchestration/ segment followed by one of the seven names.
    # Measured exposure in this repository is one matching file, the real
    # checkpoint; there is no nested or vendored second copy. The same widening is
    # already accepted for the identical literal in four other hooks. Resolving a
    # workspace root instead would reintroduce every root-resolution failure mode
    # (8.3 short names, drive-letter case, symlinks, linked worktrees), and a strip
    # that failed to match would leave the path absolute and deny, reinstating the
    # reported defect in a subtler form.
    #
    # Known deliberate miss: a path reaching a checkpoint name only through a '..'
    # hop stays denied. The Write tool does not emit '..' segments, and a
    # canonicalizer would reintroduce filesystem dependence for no measured gain.
    foreach ($checkpoint in $script:CheckpointPaths) {
        if ($NormalizedPath -match ('(^|/)' + [regex]::Escape($checkpoint) + '$')) {
            return $false
        }
    }
    return $NormalizedPath -match '\.(py|ps1|psm1|ts|tsx|js|jsx|cs|json|yml|yaml)$'
}

function Test-ImplementationCommand {
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][string] $Command)

    $normalizedCommand = $Command.Trim()
    if (-not $normalizedCommand) {
        return $false
    }

    $implementationCommandPatterns = @(
        '(^|\s)git\s+(add|commit)\b',
        '(^|\s)(poetry\s+run\s+)?(black|ruff|pyright|pytest)\b',
        '(^|\s)npm\s+.*\s+(prettier|lint|typecheck|test:unit)\b',
        '(^|\s)npx\s+(prettier|eslint|tsc|jest)\b',
        '(^|\s)pwsh\s+.*(Invoke-Pester|tests/scripts/)'
    )
    $scanText = @(Read-CommandLineSegment -CommandText $normalizedCommand).ScanText
    $isStaging = @('add', 'commit').Where({ Test-CommandLineInvocation -CommandText $normalizedCommand -CommandWord 'git' -SubcommandPath @($_) }).Count -gt 0

    $supplementalIndex = @(Get-OrchestrationGateSupplementalPatternIndex -CommandText $normalizedCommand) + @(Get-OrchestrationGateWrappedPatternIndex -CommandText $normalizedCommand -Pattern $implementationCommandPatterns)
    for ($index = 0; $index -lt $implementationCommandPatterns.Count; $index++) {
        $structural = ($index -eq 0 -and $isStaging)
        if (-not ($structural -or $supplementalIndex -contains $index -or ($scanText | Where-Object { $_ -match $implementationCommandPatterns[$index] }))) { continue }
        # Stage 2 (issue #1160): a regex-only hit is dropped when every governed word is a mention-host operand.
        if (-not $structural -and -not (Test-OrchestrationGateInvocationConfirmed -CommandText $normalizedCommand -PatternIndex $index)) { continue }
        # Allow-side only (issue #539). Index 0 is the git staging trigger, whose pattern
        # text is unchanged. It is the sole leg the orchestration-bookkeeping exemption may
        # clear, and only when no other implementation pattern matches the same line: the
        # loop continues rather than returning, so a chained line carrying any non-git
        # implementation segment still classifies as implementation.
        if ($index -eq 0 -and (Test-ExemptOrchestrationStagingCommand -CommandText $normalizedCommand -AdditionalTree (Get-OrchestrationBookkeepingDeclaredRoot))) {
            continue
        }
        return $true
    }
    return $false
}

function Test-PreparationModeDelegation {
    <#
    .SYNOPSIS
        Identifies an orchestrator delegation that is a preparation-mode kickoff.
    .DESCRIPTION
        Returns true only when all three conjuncts hold: the payload is present, the
        delegated agent is exactly 'orchestrator', and the field-scoped prompt carries
        both preparation markers. The prompt is read as a named field rather than from
        the serialized payload so that marker text planted in an unrelated field cannot
        exempt an implementation delegation.
    .OUTPUTS
        System.Boolean
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][AllowNull()] $ToolInput)

    if ($null -eq $ToolInput) {
        return $false
    }

    $subagentType = Get-ClaudeHookToolInputString -ToolInput $ToolInput -Name 'subagent_type'
    if ($subagentType -ne 'orchestrator') {
        return $false
    }

    $prompt = Get-ClaudeHookToolInputString -ToolInput $ToolInput -Name 'prompt'
    foreach ($marker in $script:PreparationModeMarkers) {
        if (-not $prompt.Contains($marker)) {
            return $false
        }
    }
    return $true
}

# Classifies an Agent delegation as implementation by STRUCTURE (issue #554). Both
# reads are field-scoped through Get-ClaudeHookToolInputString, and the whole-payload
# serialization scan this function used to perform is removed: it let any field, and
# two ordinary English words, decide the outcome, so marker text planted outside
# 'prompt' changed the classification and rewording a prompt changed the decision.
# Neither can happen now. An allow-listed subagent_type is implementation whatever the
# prompt says; any other non-orchestrator subagent_type is not; an orchestrator whose
# resolved mode is preparation is not, and every other orchestrator is.
function Test-ImplementationDelegation {
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][AllowNull()] $ToolInput)

    if ($null -eq $ToolInput) {
        return $false
    }

    $subagentType = Get-ClaudeHookToolInputString -ToolInput $ToolInput -Name 'subagent_type'
    if (Test-OrchestrationImplementationAgent -SubagentType $subagentType) {
        return $true
    }
    if ($subagentType -ne 'orchestrator') {
        return $false
    }

    $prompt = Get-ClaudeHookToolInputString -ToolInput $ToolInput -Name 'prompt'
    return ((Resolve-OrchestrationDelegationMode -Prompt $prompt) -ne 'preparation')
}

function Test-OrchestrationReady {
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory)][AllowNull()] $Payload)

    if ($null -eq $Payload) {
        return $false
    }
    $issueNum = Get-StringProperty -Value $Payload -Name 'issue-num'
    $featureFolder = Get-StringProperty -Value $Payload -Name 'feature-folder'
    $routeId = Get-StringProperty -Value $Payload -Name 'route_id'
    if (-not $routeId) {
        $routeId = Get-StringProperty -Value $Payload -Name 'path_selected'
    }
    $lifecycleReady = $false
    if ($Payload.PSObject.Properties.Name -contains 'lifecycle_ready') {
        $lifecycleReady = ($Payload.lifecycle_ready -is [bool]) -and $Payload.lifecycle_ready
    }

    if (-not $issueNum -or -not $featureFolder -or -not $routeId -or -not $lifecycleReady) {
        return $false
    }

    return (
        (@(Get-DevelopmentDocsKnownRootPrefix -Area 'active' | Where-Object { $featureFolder.StartsWith($_, [System.StringComparison]::Ordinal) }).Count -gt 0) -and
        $routeId -and
        $lifecycleReady
    )
}

function Get-OrchestrationPreimplementationGateAllowDecision {
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param()

    return [ordered]@{
        hookSpecificOutput = [ordered]@{
            hookEventName      = 'PreToolUse'
            permissionDecision = 'allow'
        }
    }
}

function Get-OrchestrationPreimplementationGateBlockDecision {
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [Parameter(Mandatory)]
        [string] $Reason
    )

    return [ordered]@{
        hookSpecificOutput = [ordered]@{
            hookEventName            = 'PreToolUse'
            permissionDecision       = 'deny'
            permissionDecisionReason = $Reason
        }
    }
}

function Invoke-OrchestrationPreimplementationGateDecision {
    [CmdletBinding()]
    [OutputType([System.Collections.Specialized.OrderedDictionary])]
    param(
        [AllowNull()]
        [AllowEmptyString()]
        [string] $ToolInputRaw,

        [string] $CheckpointRaw,

        # The two per-mode injection parameters (issue #554, decision D2). Each
        # overrides its read seam whenever the caller BINDS it, decided with
        # ContainsKey and never with a truthiness test, so an explicitly supplied
        # empty string suppresses the seam instead of falling through to disk. The
        # two parameters above keep their existing names, positions, attributes,
        # and truthiness-based fall-through exactly.
        [AllowNull()]
        [AllowEmptyString()]
        [string] $EpicCheckpointRaw,

        [AllowNull()]
        [AllowEmptyString()]
        [string] $ParallelCheckpointRaw
    )
    $dependencyDecision = Get-HookDependencyFailureDecision -HookEvent PreToolUse -ReasonPrefix 'PREIMPLEMENTATION_GATE_BLOCKED:'
    if ($null -ne $dependencyDecision) { return $dependencyDecision }

    $payload = Resolve-ClaudeHookToolInput -Raw $ToolInputRaw
    if (-not $payload.IsValid) {
        return Get-OrchestrationPreimplementationGateBlockDecision -Reason (
            'PREIMPLEMENTATION_GATE_BLOCKED: payload anomaly - ' +
            (Get-ClaudeHookPayloadAnomalyReason -Anomaly $payload.Anomaly) +
            '. The gate fails closed on an envelope it cannot read.')
    }

    $toolInput = $payload.Value

    $requiresReadyCheckpoint = $false
    # The path and command legs are single-feature by construction; only the
    # delegation leg carries a mode marker, so only it can move the mode off the
    # default. Both other legs therefore keep the default readiness source and the
    # default wording they have today.
    $mode = $script:OrchestrationDelegationDefaultMode
    $prompt = ''
    $command = ''
    $filePath = Get-StringProperty -Value $toolInput -Name 'file_path'
    if ($filePath) {
        $normalized = ([string]$filePath) -replace '\\', '/'
        $requiresReadyCheckpoint = Test-ImplementationPath -NormalizedPath $normalized
    } else {
        $command = Get-StringProperty -Value $toolInput -Name 'command'
        if ($command) {
            $requiresReadyCheckpoint = Test-ImplementationCommand -Command $command
        } else {
            $requiresReadyCheckpoint = Test-ImplementationDelegation -ToolInput $toolInput
            if ($requiresReadyCheckpoint) {
                $prompt = Get-ClaudeHookToolInputString -ToolInput $toolInput -Name 'prompt'
                $mode = Resolve-OrchestrationDelegationMode -Prompt $prompt
            }
        }
    }

    if (-not $requiresReadyCheckpoint) {
        return Get-OrchestrationPreimplementationGateAllowDecision
    }

    # A prompt-declared checkpoint path is a cross-check operand only and never
    # selects a source: a delegation that named its own readiness file would choose
    # its own gate. Disagreement with the mode's canonical path is a deny.
    if (-not (Test-OrchestrationDelegationDeclaredCheckpointPath -Prompt $prompt -Mode $mode)) {
        return Get-OrchestrationPreimplementationGateBlockDecision -Reason (
            Get-OrchestrationModeDenyReason -Mode $mode -Failure 'declared-checkpoint-path')
    }

    # The command and path legs consult the epic checkpoint first (issue #663). A call that
    # is not epic scope yields $null and continues to the unchanged single-feature path.
    if ($filePath -or $command) {
        $epicDecision = Get-OrchestrationEpicScopeDecision -Command $command -FilePath $filePath -Envelope $payload.Envelope
        if ($null -ne $epicDecision) {
            return $epicDecision
        }
    }

    if ($mode -eq 'epic' -or $mode -eq 'parallel') {
        $isEpic = ($mode -eq 'epic')
        $injected = if ($isEpic) { 'EpicCheckpointRaw' } else { 'ParallelCheckpointRaw' }
        $modePath = ''
        if ($PSBoundParameters.ContainsKey($injected)) {
            $modeRaw = [string]$PSBoundParameters[$injected]
        } else {
            # The run checkpoint is read beneath the worktree the kickoff identifies (#690).
            $read = Read-OrchestrationGateCheckpoint -Mode $mode -Prompt $prompt
            if (-not $read.Resolved) { return Get-OrchestrationPreimplementationGateBlockDecision -Reason $read.DenyReason }
            $modeRaw = $read.Raw
            $modePath = $read.Path
        }
        try {
            $modeCheckpoint = ConvertFrom-CheckpointJson -Json ([string]$modeRaw)
        } catch { $modeCheckpoint = $null }
        $folder = Find-OrchestrationDelegationTargetFolder -Prompt $prompt
        # Only the keyed issue number breaks a tie among cited folders (#565 CR-1); the bare hash form feeds the D3 record lookup only.
        $issue = Find-OrchestrationDelegationIssueNumber -Prompt $prompt -KeyedOnly
        $fallbackIssue = Find-OrchestrationDelegationIssueNumber -Prompt $prompt
        $failure = if ($isEpic) {
            Get-EpicOrchestrationReadinessFailure -Checkpoint $modeCheckpoint -TargetFolder $folder -IssueNumber $issue -FallbackIssueNumber $fallbackIssue
        } else {
            Get-ParallelOrchestrationReadinessFailure -Checkpoint $modeCheckpoint -TargetFolder $folder -IssueNumber $issue -FallbackIssueNumber $fallbackIssue
        }
        if (-not $failure) { return Get-OrchestrationPreimplementationGateAllowDecision }
        return Get-OrchestrationPreimplementationGateBlockDecision -Reason (
            Get-OrchestrationModeDenyReason -Mode $mode -Failure $failure -CheckpointPath $modePath)
    }

    # Truthiness fall-through is kept: an empty -CheckpointRaw resolves like an unbound one.
    $checkpointPath = ''
    if (-not $CheckpointRaw) {
        $read = Read-OrchestrationGateCheckpoint -Mode 'single-feature' -Prompt $prompt -FilePath $filePath -Command $command
        if (-not $read.Resolved) { return Get-OrchestrationPreimplementationGateBlockDecision -Reason $read.DenyReason }
        $CheckpointRaw = $read.Raw; $checkpointPath = [string]$read.Path
    }
    try {
        $checkpoint = ConvertFrom-CheckpointJson -Json $CheckpointRaw
    } catch {
        $checkpoint = $null
    }

    if (Test-OrchestrationReady -Payload $checkpoint) {
        return Get-OrchestrationPreimplementationGateAllowDecision
    }
    if (($cleanup = Get-OrchestrationCleanupContextResult -FilePath $filePath -Content (Get-ClaudeHookToolInputString -ToolInput $toolInput -Name 'content') -Command $command).Allowed) { return Get-OrchestrationPreimplementationGateAllowDecision } # Cleanup-context legs (issue #1026).
    if (($bookkeeping = Get-OrchestrationBookkeepingStagingResult -Command $command -CheckpointPath $checkpointPath).Allowed) { return Get-OrchestrationPreimplementationGateAllowDecision } # Bookkeeping staging leg (issue #1160).
    if (($records = Get-OrchestrationRecordsOnlyResult -ToolInput $toolInput -FilePath $filePath -Command $command -CheckpointPath $checkpointPath).Allowed) { return Get-OrchestrationPreimplementationGateAllowDecision } # Records-only leg (issue #1296).
    if (($docs = Get-OrchestrationDocsEstateContextResult -FilePath $filePath -Command $command).Allowed) { return Get-OrchestrationPreimplementationGateAllowDecision } # Docs-estate leg (issue #1169).
    if (($parallel = Get-OrchestrationParallelRecordsResult -ToolInput $toolInput -FilePath $filePath).Allowed) { return Get-OrchestrationPreimplementationGateAllowDecision } # Parallel records leg (issue #1182).
    if (($receipt = Get-OrchestrationReleaseReceiptResult -FilePath $filePath -CheckpointPath $checkpointPath).Allowed) { return Get-OrchestrationPreimplementationGateAllowDecision } # Release receipt leg (issue #1231).
    if (($release = Get-OrchestrationReleaseAllowanceResult -Command $command -CheckpointPath $checkpointPath).Allowed) { return Get-OrchestrationPreimplementationGateAllowDecision } # Release-commit allowance leg (issue #1201).
    return Get-OrchestrationPreimplementationGateBlockDecision -Reason ('PREIMPLEMENTATION_GATE_BLOCKED: Implementation operations require artifacts/orchestration/orchestrator-state.json to contain issue number, feature folder, route metadata, lifecycle readiness, and checkpoint state before implementation begins.' + $cleanup.DenySuffix + $bookkeeping.DenySuffix + $records.DenySuffix + $docs.DenySuffix + $parallel.DenySuffix + $receipt.DenySuffix + $release.DenySuffix)
}

function Invoke-OrchestrationPreimplementationGateEntryPoint {
    <#
    .SYNOPSIS
        Runs the hook decision and returns the process exit code.
    .DESCRIPTION
        Acquires the payload through the shared reader unless the caller supplies
        one, emits the compact decision JSON, and returns 0. It never returns 1:
        exit 1 is non-blocking for PreToolUse, so every anomaly is already a deny
        decision by the time control reaches here. The function does not call exit;
        the thin tail converts the returned code into a process exit.
    .PARAMETER ToolInputRaw
        Optional pre-acquired payload text. When omitted the ReadPayload seam runs.
    .PARAMETER ReadPayload
        Seam for payload acquisition, so tests can drive the empty-on-all-transports
        case without touching a console.
    .OUTPUTS
        System.Int32
    #>
    [CmdletBinding()]
    [OutputType([int])]
    param(
        [AllowNull()]
        [AllowEmptyString()]
        [string] $ToolInputRaw,

        [scriptblock] $ReadPayload = { Read-ClaudeHookRawPayload }
    )

    if (-not $PSBoundParameters.ContainsKey('ToolInputRaw')) {
        $ToolInputRaw = [string](& $ReadPayload)
    }

    $decision = Invoke-OrchestrationPreimplementationGateDecision -ToolInputRaw $ToolInputRaw
    $decision | ConvertTo-Json -Compress -Depth 5 | Write-Output

    return 0
}

# Guard allows dot-sourcing in tests without executing the entrypoint.
if ($MyInvocation.InvocationName -eq '.') {
    return
}
if ($script:HookDependencyGuardLoadFailed) { [Console]::Error.WriteLine('PREIMPLEMENTATION_GATE_BLOCKED: hook-dependency-guard.ps1 failed to load; the gate fails closed.'); exit 2 }
$dependencyDecision = Get-HookDependencyFailureDecision -HookEvent PreToolUse -ReasonPrefix 'PREIMPLEMENTATION_GATE_BLOCKED:'
if ($null -ne $dependencyDecision) { $dependencyDecision | ConvertTo-Json -Compress -Depth 5 | Write-Output; exit 0 }

# The entry point returns its [int] exit code as the last pipeline element and the
# decision JSON before it. `exit (<call>)` would capture BOTH into the exit
# expression and emit nothing, so the decision is written explicitly here first.
$entryPointResult = @(Invoke-OrchestrationPreimplementationGateEntryPoint)
if ($entryPointResult.Count -gt 1) {
    $entryPointResult[0..($entryPointResult.Count - 2)] | Write-Output
}

exit ([int]$entryPointResult[-1])