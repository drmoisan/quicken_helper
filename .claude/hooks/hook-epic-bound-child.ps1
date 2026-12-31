<#
.SYNOPSIS
    Bound-child step-aside of the preimplementation gate's epic-scope decision (issue #1274).

.DESCRIPTION
    Dot-sourced by enforce-orchestration-preimplementation-gate-epic-scope.ps1. When the epic-scope
    verdict of a path or command leg is target-mixed, Get-OrchestrationEpicBoundChildAdmission
    decides whether the caller is a subagent bound to one recorded epic child, so the epic-scope
    decision can step aside and let the unchanged single-feature path decide against the child
    worktree's own checkpoint. Every conjunct must hold:

    - BC-1: the session-root scope is epic scope.
    - BC-2: every target lies in one live registered worktree W that is not the session root.
    - BC-3: the hook envelope carries a non-empty agent_id.
    - BC-4: the delegation prompt, read from the subagent transcript, carries exactly one branch:
      label line and exactly one canonical issue line.
    - BC-5: W's HEAD branch equals the branch: label and the branch_name of exactly one features[]
      entry of the governing epic checkpoint, whose merge_status is worktree_created, pr_open,
      ci_green, or merge_conflict, and whose issue_num equals the prompt's issue.

    Any other call is refused with an internal Failure value and keeps today's verdict and deny text.
    The transcript is read only after the verdict is target-mixed and agent_id is present (BC-8).
    Get-OrchestrationBoundChildCandidate evaluates BC-1, BC-2, and BC-5 without the issue conjunct;
    the child recovery leg reuses it for its applicability rule.

    Limits: this step-aside is a policy-level control, not a security control. Any writer of a
    subagent prompt or of the epic checkpoint can satisfy it.

.NOTES
    PowerShell 7+. Defines functions only, holds no read primitive, and adds no read seam: the
    transcript is read through Read-TranscriptHead of subagentstop-target-worktree.ps1 (dot-sourced
    below under the guarded single-statement pattern), the worktree listing through
    Get-OrchestrationGateWorktreeList, and the HEAD branch through Get-EpicScopeWorktreeHeadBranch.
    Call-time dependencies loaded by the epic-scope file and the gate: Get-ClaudeHookEnvelopeValue
    (HookPayload.psm1), ConvertTo-AgentTargetLiveWorktreeListText (AgentTargetWorktree.psm1),
    ConvertFrom-HookTargetWorktreePorcelain, Get-HookTargetWorktreeEnclosingRoot, and
    ConvertTo-HookTargetWorktreeNormalizedPath (HookTargetWorktree.psm1). Claude only; the Codex gate
    has no subagent transcript identity. Mirrored byte-identically under
    extensions/drm-harness/resources/claude-customizations/.
#>

try { . (Join-Path $PSScriptRoot 'subagentstop-target-worktree.ps1') } catch { Add-HookDependencyFailure -Name 'subagentstop-target-worktree.ps1' -ErrorRecord $_ }

# The merge_status values of a child that may still be resumed (BC-5).
$script:OrchestrationBoundChildOpenStatus = @('worktree_created', 'pr_open', 'ci_green', 'merge_conflict')

function Get-OrchestrationBoundChildTranscriptPath {
    <#
    .SYNOPSIS
        The transcript path of a subagent, derived from the payload transcript_path.
    .DESCRIPTION
        Returns transcript_path itself when its file name is agent-<agent_id>.jsonl; otherwise,
        for a root session transcript ending in .jsonl, the subagents/agent-<agent_id>.jsonl path
        beside it; otherwise $null. A leading ~ is expanded.
    .PARAMETER TranscriptPath
        The payload transcript_path.
    .PARAMETER AgentId
        The payload agent_id.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param(
        [AllowNull()] [AllowEmptyString()] [string] $TranscriptPath,
        [AllowNull()] [AllowEmptyString()] [string] $AgentId
    )

    if ([string]::IsNullOrWhiteSpace($TranscriptPath) -or [string]::IsNullOrWhiteSpace($AgentId)) { return $null }
    $path = $TranscriptPath.Replace('\', '/')
    if ($path.StartsWith('~')) { $path = $HOME.Replace('\', '/') + $path.Substring(1) }
    $leaf = $path.Substring($path.LastIndexOf('/') + 1)
    $expected = 'agent-' + $AgentId + '.jsonl'
    if ([string]::Equals($leaf, $expected, [System.StringComparison]::Ordinal)) { return $path }
    if (-not $path.EndsWith('.jsonl', [System.StringComparison]::Ordinal)) { return $null }
    return ($path.Substring(0, $path.Length - 6) + '/subagents/' + $expected)
}

function Get-OrchestrationBoundChildEnvelopeText {
    # Pure: a string field of the hook envelope, or '' when absent or not a string.
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()] [object] $Envelope, [Parameter(Mandatory)] [string] $Name)

    if ($null -eq $Envelope) { return '' }
    $value = Get-ClaudeHookEnvelopeValue -Envelope $Envelope -Name $Name
    if ($value -isnot [string]) { return '' }
    return $value.Trim()
}

function Get-OrchestrationBoundChildPromptText {
    <#
    .SYNOPSIS
        Prompt seam: the delegation prompt of the calling subagent, or '' on any read failure.
    .DESCRIPTION
        Derives the subagent transcript path from the envelope transcript_path and agent_id, reads
        its head through Read-TranscriptHead, and returns the first user entry's text.
    .PARAMETER Envelope
        The parsed hook envelope.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([AllowNull()] [object] $Envelope)

    $agentId = Get-OrchestrationBoundChildEnvelopeText -Envelope $Envelope -Name 'agent_id'
    $transcript = Get-OrchestrationBoundChildEnvelopeText -Envelope $Envelope -Name 'transcript_path'
    $path = Get-OrchestrationBoundChildTranscriptPath -TranscriptPath $transcript -AgentId $agentId
    if ([string]::IsNullOrEmpty($path)) { return '' }
    try { $lines = Read-TranscriptHead -Path $path } catch { return '' }
    if ($null -eq $lines) { return '' }
    $text = Get-TranscriptFirstUserText -Lines ([string[]] @($lines))
    if ($null -eq $text) { return '' }
    return [string] $text
}

function Get-OrchestrationBoundChildValue {
    # Pure: the named property of a parsed object, or $null; safe under StrictMode.
    [CmdletBinding()]
    [OutputType([object])]
    param([AllowNull()] [object] $InputObject, [Parameter(Mandatory)] [string] $Name)

    if ($null -eq $InputObject -or $InputObject -isnot [System.Management.Automation.PSCustomObject]) { return $null }
    $property = $InputObject.PSObject.Properties[$Name]
    if ($null -eq $property) { return $null }
    return $property.Value
}

function New-OrchestrationBoundChildCandidate {
    # Pure factory of the candidate result.
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseShouldProcessForStateChangingFunctions', '', Justification = 'Pure in-memory factory that changes no system state.')]
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([AllowNull()] [string] $Failure, [AllowNull()] [string] $WorktreeRoot, [AllowNull()] [string] $Branch, [AllowNull()] [object] $Issue)

    return [pscustomobject]@{ Failure = $(if ($Failure) { $Failure } else { $null }); WorktreeRoot = $WorktreeRoot; Branch = $Branch; Issue = $Issue }
}

function Get-OrchestrationBoundChildCandidate {
    <#
    .SYNOPSIS
        Evaluates BC-1, BC-2, and BC-5 without the issue conjunct for a target-mixed call.
    .DESCRIPTION
        Returns Failure ($null when every conjunct holds), WorktreeRoot (W), Branch (W's HEAD
        branch), and Issue (the issue_num of the matched features[] entry). The features[] check for
        a non-terminal entry runs before the worktree listing, so a checkpoint with no open child
        lists nothing. The listing drops prunable registrations.
    .PARAMETER SessionRoot
        The hook process location.
    .PARAMETER TargetResult
        The per-segment target result of Get-OrchestrationCommandTarget.
    .PARAMETER SessionScope
        The epic scope of the session root (Resolve-EpicScopeCheckpoint with an empty selector).
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory)] [string] $SessionRoot,
        [Parameter(Mandatory)] [AllowNull()] [object] $TargetResult,
        [Parameter(Mandatory)] [AllowNull()] [object] $SessionScope
    )

    if ($null -eq $SessionScope -or -not [bool] (Get-OrchestrationBoundChildValue -InputObject $SessionScope -Name 'IsEpicScope')) {
        return (New-OrchestrationBoundChildCandidate -Failure 'not-target-mixed')
    }
    $targets = @(if ($null -ne $TargetResult -and [bool] $TargetResult.Resolved) { @($TargetResult.Targets) | Where-Object { $_ } })
    if ($targets.Count -eq 0) { return (New-OrchestrationBoundChildCandidate -Failure 'target-not-single-worktree') }
    $features = @(@(Get-OrchestrationBoundChildValue -InputObject $SessionScope.Checkpoint -Name 'features') | Where-Object { $null -ne $_ })
    $open = @($features | Where-Object { $script:OrchestrationBoundChildOpenStatus -ccontains [string] (Get-OrchestrationBoundChildValue -InputObject $_ -Name 'merge_status') })
    if ($open.Count -eq 0) {
        $failure = if ($features.Count -gt 0) { 'merge-status-terminal' } else { 'branch-not-recorded' }
        return (New-OrchestrationBoundChildCandidate -Failure $failure)
    }

    $live = ConvertTo-AgentTargetLiveWorktreeListText -Text ([string] (Get-OrchestrationGateWorktreeList -SessionRoot $SessionRoot))
    $roots = @(ConvertFrom-HookTargetWorktreePorcelain -Text $live.Text | ForEach-Object { $_.Root })
    $session = ConvertTo-HookTargetWorktreeNormalizedPath -Path $SessionRoot
    $worktree = $null
    foreach ($target in $targets) {
        $enclosing = Get-HookTargetWorktreeEnclosingRoot -Path (ConvertTo-HookTargetWorktreeNormalizedPath -Path $target) -Roots $roots
        $differs = $null -ne $worktree -and -not [string]::Equals($worktree, $enclosing, [System.StringComparison]::OrdinalIgnoreCase)
        if ($null -eq $enclosing -or $differs -or [string]::Equals($enclosing, $session, [System.StringComparison]::OrdinalIgnoreCase)) {
            return (New-OrchestrationBoundChildCandidate -Failure 'target-not-single-worktree')
        }
        $worktree = $enclosing
    }

    $head = Get-EpicScopeWorktreeHeadBranch -WorktreeRoot $worktree
    if ([string]::IsNullOrEmpty($head)) { return (New-OrchestrationBoundChildCandidate -Failure 'head-branch-mismatch' -WorktreeRoot $worktree) }
    $matched = @($features | Where-Object { [string] (Get-OrchestrationBoundChildValue -InputObject $_ -Name 'branch_name') -ceq $head })
    if ($matched.Count -ne 1) { return (New-OrchestrationBoundChildCandidate -Failure 'branch-not-recorded' -WorktreeRoot $worktree -Branch $head) }
    if ($script:OrchestrationBoundChildOpenStatus -cnotcontains [string] (Get-OrchestrationBoundChildValue -InputObject $matched[0] -Name 'merge_status')) {
        return (New-OrchestrationBoundChildCandidate -Failure 'merge-status-terminal' -WorktreeRoot $worktree -Branch $head)
    }
    $issueText = [string] (Get-OrchestrationBoundChildValue -InputObject $matched[0] -Name 'issue_num')
    $issue = if ($issueText -match '^#?(\d+)$') { [long] $Matches[1] } else { $null }
    return (New-OrchestrationBoundChildCandidate -WorktreeRoot $worktree -Branch $head -Issue $issue)
}

function Get-OrchestrationBoundChildRefusal {
    # Pure: one refusal record; the Failure value is internal and never printed.
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory)] [string] $Failure, [AllowNull()] [object] $WorktreeRoot = $null)

    return [pscustomobject]@{ Admitted = $false; Failure = $Failure; WorktreeRoot = $WorktreeRoot; Issue = $null }
}

function Get-OrchestrationEpicBoundChildAdmission {
    <#
    .SYNOPSIS
        Decides whether a target-mixed call comes from a subagent bound to one recorded epic child.
    .DESCRIPTION
        Returns Admitted, Failure ($null when admitted, otherwise one of not-target-mixed,
        no-agent-id, target-not-single-worktree, transcript-unreadable, branch-label-count,
        issue-line-count, branch-not-recorded, merge-status-terminal, issue-mismatch, or
        head-branch-mismatch), WorktreeRoot, and Issue. The Failure value is internal and is never
        printed. agent_id is checked before any listing or transcript read.
    .PARAMETER Verdict
        The epic-scope target verdict.
    .PARAMETER TargetResult
        The per-segment target result.
    .PARAMETER SessionRoot
        The hook process location.
    .PARAMETER SessionScope
        The epic scope of the session root.
    .PARAMETER Envelope
        The parsed hook envelope.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory)] [object] $Verdict,
        [Parameter(Mandatory)] [AllowNull()] [object] $TargetResult,
        [Parameter(Mandatory)] [string] $SessionRoot,
        [AllowNull()] [object] $SessionScope,
        [AllowNull()] [object] $Envelope
    )

    if ([string] $Verdict.Verdict -cne 'deny' -or [string] $Verdict.ReasonCode -cne 'target-mixed') { return (Get-OrchestrationBoundChildRefusal -Failure 'not-target-mixed') }
    if ([string]::IsNullOrEmpty((Get-OrchestrationBoundChildEnvelopeText -Envelope $Envelope -Name 'agent_id'))) { return (Get-OrchestrationBoundChildRefusal -Failure 'no-agent-id') }
    $candidate = Get-OrchestrationBoundChildCandidate -SessionRoot $SessionRoot -TargetResult $TargetResult -SessionScope $SessionScope
    if ($null -ne $candidate.Failure) { return (Get-OrchestrationBoundChildRefusal -Failure $candidate.Failure -WorktreeRoot $candidate.WorktreeRoot) }

    $prompt = [string] (Get-OrchestrationBoundChildPromptText -Envelope $Envelope)
    if ([string]::IsNullOrWhiteSpace($prompt)) { return (Get-OrchestrationBoundChildRefusal -Failure 'transcript-unreadable' -WorktreeRoot $candidate.WorktreeRoot) }
    $branches = @([regex]::Matches($prompt, '(?m)^[ \t]*branch:[ \t]*(?<name>[A-Za-z0-9][A-Za-z0-9._/-]*)[ \t]*\r?$') | ForEach-Object { $_.Groups['name'].Value })
    if ($branches.Count -ne 1) { return (Get-OrchestrationBoundChildRefusal -Failure 'branch-label-count' -WorktreeRoot $candidate.WorktreeRoot) }
    $issues = @([regex]::Matches($prompt, 'Canonical issue number for this feature is #?(?<number>\d+)\.') | ForEach-Object { [long] $_.Groups['number'].Value })
    if ($issues.Count -ne 1) { return (Get-OrchestrationBoundChildRefusal -Failure 'issue-line-count' -WorktreeRoot $candidate.WorktreeRoot) }
    if ($branches[0] -cne $candidate.Branch) { return (Get-OrchestrationBoundChildRefusal -Failure 'head-branch-mismatch' -WorktreeRoot $candidate.WorktreeRoot) }
    if ($null -eq $candidate.Issue -or $issues[0] -ne $candidate.Issue) { return (Get-OrchestrationBoundChildRefusal -Failure 'issue-mismatch' -WorktreeRoot $candidate.WorktreeRoot) }
    return [pscustomobject]@{ Admitted = $true; Failure = $null; WorktreeRoot = $candidate.WorktreeRoot; Issue = $candidate.Issue }
}
