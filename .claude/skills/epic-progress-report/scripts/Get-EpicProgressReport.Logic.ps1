<#
.SYNOPSIS
    Pure logic for Get-EpicProgressReport.ps1.

.DESCRIPTION
    The hub of the epic progress report logic. It holds the parsing and counting functions
    and dot-sources the Stages (step-type catalog, stage-name normalization, stage_timing
    records, blockage), Steps (item, remediation-cycle, and epic-level steps), Durations
    (median, defaults, duration samples, ledger merge), State (settings, state file,
    baseline, samples), Metrics (per-type estimate and formatting), Velocity
    (default rate, sequential, pooled, and aggregate task velocity, pause spans), Schedule
    (dependency graph, parallel cap, blocked closure, and list schedule), CriticalPath
    (critical chain, tail, remaining time, range, and the report composition), Render
    (summary and line composition), and Gather (item checkpoints, plan texts, epic rows, and
    the step report) files, so a consumer that dot-sources this file receives every logic
    function. Every function outside Gather takes data in and returns data: none reads a
    file, starts a process, calls the network, or reads the clock. The Gather reading
    functions call only the I/O wrapper seams that the main script defines; the main script
    dot-sources this file and supplies the remaining data through those seams. Numeric and
    date text uses the invariant culture so the printed lines do not depend on the host
    culture.
#>

. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.Stages.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.Steps.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.Durations.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.State.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.Metrics.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.Velocity.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.Schedule.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.CrossEpic.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.CriticalPath.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.Render.ps1')
. (Join-Path -Path $PSScriptRoot -ChildPath 'Get-EpicProgressReport.Gather.ps1')

function Test-EpicProgressJsonText {
    <#
    .SYNOPSIS
        Return whether a text is non-blank, well-formed JSON; guards every JSON conversion.
    .PARAMETER Json
        The text to test. Blank and null text return $false.
    #>
    [CmdletBinding()]
    [OutputType([bool])]
    param([Parameter(Mandatory = $true)] [AllowEmptyString()] [AllowNull()] [string] $Json)

    if ([string]::IsNullOrWhiteSpace($Json)) { return $false }
    return [bool] (Test-Json -Json $Json -ErrorAction SilentlyContinue)
}

function ConvertFrom-EpicProgressKickoffRow {
    <#
    .SYNOPSIS
        Return one record (Issue, Wave, Band, PlanPath) per row of the kickoff feature table.
    .DESCRIPTION
        Only the feature-summary table is read: the table whose header row's first cell is
        'issue_num' or 'Issue' (case-insensitive). Lines before that header are skipped, and
        the first line after it that is not a table row ends the table, so every other table
        (for example the wave summary) is ignored. Each line is trimmed before it is matched
        and split, so leading whitespace before the first '|' is allowed on every table line,
        and a blank line ends the table. Inside the table, a feature row is a row
        whose first cell is a numeric issue number of any length; any whitespace, including
        none, may surround each cell, and the separator row is ignored. Cells 1, 3, 4, and 5
        hold the issue, the wave, the band, and the repository-relative plan path. A feature
        row whose wave cell is not all digits raises a terminating error naming the issue and
        the cell, because a skipped row would understate the epic's task total. For the same
        reason, a feature row with fewer than five cells, and a feature row whose plan cell is
        blank, each raise a terminating error naming the issue. Kickoff text
        that holds a non-whitespace character but no such header raises a terminating error;
        empty or whitespace-only text returns no rows.
    .PARAMETER KickoffText
        The full text of the kickoff file.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory = $true)] [AllowEmptyString()] [string] $KickoffText)

    $lines = $KickoffText -split '\r?\n'
    $inFeatureTable = $false
    foreach ($line in $lines) {
        $trimmed = $line.Trim()
        if (-not $inFeatureTable) {
            $inFeatureTable = $trimmed -match '^\|\s*(issue_num|issue)\s*\|'
            continue
        }
        if ($trimmed -notmatch '^\|') { break }
        if ($trimmed -notmatch '^\|\s*(\d+)\s*\|') { continue }
        $cells = @($trimmed -split '\|' | ForEach-Object { $_.Trim() })
        $cellCount = $cells.Count - 1
        if ($trimmed.EndsWith('|')) { $cellCount-- }
        if ($cellCount -lt 5) {
            throw "The kickoff row for issue #$($cells[1]) has $cellCount cells; a feature row needs 5 (issue, title, wave, band, plan path)."
        }
        if ([string]::IsNullOrWhiteSpace($cells[5])) {
            throw "The kickoff row for issue #$($cells[1]) has a blank plan cell."
        }
        $wave = 0
        if (-not [int]::TryParse($cells[3], [System.Globalization.NumberStyles]::None, [cultureinfo]::InvariantCulture, [ref] $wave)) {
            throw "The kickoff row for issue #$($cells[1]) has a non-numeric wave cell '$($cells[3])'."
        }
        [pscustomobject]@{ Issue = $cells[1]; Wave = $wave; Band = $cells[4]; PlanPath = $cells[5] }
    }
    if (-not $inFeatureTable -and $KickoffText -match '\S') {
        throw "The kickoff has no feature-summary table: no table header row whose first cell is 'issue_num' or 'Issue' was found."
    }
}

function Get-EpicProgressIssueFromKickoff {
    <#
    .SYNOPSIS
        Return the digits of the first 'Epic issue: #n' marker (mid-line allowed), or $null.
    .PARAMETER KickoffText
        The full text of the kickoff file.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory = $true)] [AllowEmptyString()] [string] $KickoffText)

    $match = [regex]::Match($KickoffText, 'Epic issue: #(\d+)')
    if ($match.Success) { return $match.Groups[1].Value }
    return $null
}

function ConvertFrom-EpicProgressWorktreeList {
    <#
    .SYNOPSIS
        Return a map from branch name to worktree path from 'git worktree list --porcelain'.
    .DESCRIPTION
        Each 'worktree' line opens a record and the following 'branch refs/heads/' line
        names its branch. Detached worktrees have no branch line and are omitted.
    .PARAMETER PorcelainLine
        The porcelain output lines.
    #>
    [CmdletBinding()]
    [OutputType([hashtable])]
    param([Parameter(Mandatory = $true)] [AllowEmptyCollection()] [AllowEmptyString()] [string[]] $PorcelainLine)

    $map = @{}
    $worktreePath = $null
    foreach ($entry in $PorcelainLine) {
        if ($entry -like 'worktree *') {
            $worktreePath = $entry.Substring(9)
        } elseif ($entry -like 'branch refs/heads/*') {
            $map[$entry.Substring(18)] = $worktreePath
        }
    }
    return $map
}

function ConvertFrom-EpicProgressPrList {
    <#
    .SYNOPSIS
        Return '#number state' for the first entry of a 'gh pr list --json number,state' array.
    .DESCRIPTION
        Returns an empty string for an empty array, blank or unparseable output, or an
        entry without a number.
    .PARAMETER Json
        The JSON text printed by gh.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory = $true)] [AllowEmptyString()] [string] $Json)

    if (-not (Test-EpicProgressJsonText -Json $Json)) { return '' }
    $items = @(ConvertFrom-Json -InputObject $Json)
    if ($items.Count -eq 0) { return '' }
    $first = $items[0]
    if ($null -eq $first -or -not ($first.PSObject.Properties.Name -contains 'number')) { return '' }
    return "#$($first.number) $($first.state)"
}

function Get-EpicProgressWeeklyQuota {
    <#
    .SYNOPSIS
        Return usage.sevenDay.pct of the first active account in 'cswap list --json' output.
    .DESCRIPTION
        Returns NaN when no account is active, the percentage is missing, or the output is
        blank or unparseable.
    .PARAMETER Json
        The JSON text printed by cswap.
    #>
    [CmdletBinding()]
    [OutputType([double])]
    param([Parameter(Mandatory = $true)] [AllowEmptyString()] [string] $Json)

    if (-not (Test-EpicProgressJsonText -Json $Json)) { return [double]::NaN }
    $data = ConvertFrom-Json -InputObject $Json
    if ($null -eq $data -or -not ($data.PSObject.Properties.Name -contains 'accounts')) { return [double]::NaN }
    $active = @($data.accounts | Where-Object { $null -ne $_ -and $_.active }) | Select-Object -First 1
    if ($null -eq $active -or $null -eq $active.usage -or $null -eq $active.usage.sevenDay -or $null -eq $active.usage.sevenDay.pct) {
        return [double]::NaN
    }
    return [double] $active.usage.sevenDay.pct
}

function Get-EpicProgressTaskCount {
    <#
    .SYNOPSIS
        Return Total and Done counts of '- [ ] [P#-T#]' and '- [x] [P#-T#]' plan checkboxes.
    .PARAMETER PlanText
        The full plan text. Checkboxes without a task identifier are not counted.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param([Parameter(Mandatory = $true)] [AllowEmptyString()] [string] $PlanText)

    $taskMatches = [regex]::Matches($PlanText, '(?m)^\s*- \[( |x)\] \[P\d+-T\d+\]')
    $done = 0
    foreach ($taskMatch in $taskMatches) {
        if ($taskMatch.Groups[1].Value -eq 'x') { $done++ }
    }
    return [pscustomobject]@{ Total = $taskMatches.Count; Done = $done }
}

function Get-EpicProgressCurrentPhase {
    <#
    .SYNOPSIS
        Return the heading text of the phase that holds the first unchecked task.
    .DESCRIPTION
        Returns the first level-2 to level-4 'Phase N' heading without its hash marks,
        'Phase N' when no heading matches, and an empty string when every task is checked.
    .PARAMETER PlanText
        The full plan text.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param([Parameter(Mandatory = $true)] [AllowEmptyString()] [string] $PlanText)

    $first = [regex]::Match($PlanText, '(?m)^\s*- \[ \] \[P(\d+)-T\d+\]')
    if (-not $first.Success) { return '' }
    $phaseNumber = $first.Groups[1].Value
    $heading = [regex]::Match($PlanText, "(?m)^#{2,4}\s+Phase\s+$phaseNumber\b[^\r\n]*")
    if ($heading.Success) { return ($heading.Value -replace '^#+\s+', '').Trim() }
    return "Phase $phaseNumber"
}

function Get-EpicProgressFeatureState {
    <#
    .SYNOPSIS
        Classify a feature as Completed, Running, or Pending.
    .DESCRIPTION
        Completed when the merge status is 'merged' or 'worktree_removed' or the PR state
        contains MERGED; Running when a task is checked, the merge status is not
        'not_started', or a PR exists; Pending otherwise.
    .PARAMETER MergeStatus
        The checkpoint merge status ('not_started' when the feature has no entry).
    .PARAMETER PrState
        The pull-request text from ConvertFrom-EpicProgressPrList; empty when none.
    .PARAMETER Done
        The number of checked plan tasks.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param(
        [Parameter(Mandatory = $true)] [string] $MergeStatus,
        [Parameter(Mandatory = $true)] [AllowEmptyString()] [string] $PrState,
        [Parameter(Mandatory = $true)] [int] $Done
    )

    $isMerged = ($MergeStatus -eq 'merged') -or ($MergeStatus -eq 'worktree_removed') -or ($PrState -match 'MERGED')
    if ($isMerged) { return 'Completed' }
    if ($Done -gt 0 -or $MergeStatus -ne 'not_started' -or $PrState) { return 'Running' }
    return 'Pending'
}

function New-EpicProgressEasternZone {
    <#
    .SYNOPSIS
        Return the built-in US Eastern zone (issue #1245, decision D2).
    .DESCRIPTION
        Base offset -05:00; daylight time from the second Sunday of March at 02:00 local to the
        first Sunday of November at 02:00 local, delta one hour, effective from 2007-01-01.
        Pure: it builds the zone in memory and reads no host zone data.
    #>
    [Diagnostics.CodeAnalysis.SuppressMessageAttribute('PSUseShouldProcessForStateChangingFunctions', '', Justification = 'Pure in-memory factory that changes no system state; the name is fixed by the issue #1245 spec.')]
    [CmdletBinding()]
    [OutputType([System.TimeZoneInfo])]
    param()

    $twoAm = [datetime]::new(1, 1, 1, 2, 0, 0)
    $start = [System.TimeZoneInfo+TransitionTime]::CreateFloatingDateRule($twoAm, 3, 2, [System.DayOfWeek]::Sunday)
    $end = [System.TimeZoneInfo+TransitionTime]::CreateFloatingDateRule($twoAm, 11, 1, [System.DayOfWeek]::Sunday)
    $rule = [System.TimeZoneInfo+AdjustmentRule]::CreateAdjustmentRule([datetime]::new(2007, 1, 1), [datetime]::MaxValue.Date, [timespan]::FromHours(1), $start, $end)
    return [System.TimeZoneInfo]::CreateCustomTimeZone('US Eastern (built-in)', [timespan]::FromHours(-5), 'US Eastern (built-in)', 'EST', 'EDT', [System.TimeZoneInfo+AdjustmentRule[]] @($rule))
}

function Resolve-EpicProgressEasternZone {
    <#
    .SYNOPSIS
        Return the US Eastern zone: the resolver's America/New_York, else its Eastern Standard Time, else the built-in zone (decision D2).
    .DESCRIPTION
        A TimeZoneNotFoundException or an InvalidTimeZoneException, also when wrapped in a
        method-invocation exception, and a null result move to the next id. Any other exception
        propagates unchanged, so the function never throws for a missing zone only.
    .PARAMETER ZoneResolver
        A scriptblock that takes a zone id and returns a TimeZoneInfo.
    #>
    [CmdletBinding()]
    [OutputType([System.TimeZoneInfo])]
    param([Parameter(Mandatory = $true)] [scriptblock] $ZoneResolver)

    foreach ($id in @('America/New_York', 'Eastern Standard Time')) {
        $zone = $null
        try {
            $zone = & $ZoneResolver $id
        } catch [System.TimeZoneNotFoundException], [System.InvalidTimeZoneException] {
            # The typed catch also matches these exceptions when a method-invocation exception wraps them.
            $zone = $null
        }
        if ($null -ne $zone) { return [System.TimeZoneInfo] $zone }
    }
    return New-EpicProgressEasternZone
}

function ConvertTo-EpicProgressUtcInstant {
    <#
    .SYNOPSIS
        Return the zero-offset DateTimeOffset of a UTC instant (decision D5).
    .DESCRIPTION
        Kind Utc is used as is and kind Unspecified is read as UTC. Kind Local throws an
        ArgumentException, because converting a local value would read the host zone.
    .PARAMETER Value
        The instant, of kind Utc or Unspecified.
    #>
    [CmdletBinding()]
    [OutputType([DateTimeOffset])]
    param([Parameter(Mandatory = $true)] [datetime] $Value)

    if ($Value.Kind -eq [System.DateTimeKind]::Local) {
        throw [System.ArgumentException]::new('The Value parameter has kind Local; pass a value of kind Utc or Unspecified, because converting a Local value would read the host time zone.', 'Value')
    }
    return [DateTimeOffset]::new([datetime]::SpecifyKind($Value, [System.DateTimeKind]::Utc))
}

function ConvertTo-EpicProgressEasternTime {
    <#
    .SYNOPSIS
        Return the US Eastern record (Local, Label, Stamp, Clock, Day) of a UTC instant (decision D4).
    .DESCRIPTION
        Local is the converted DateTimeOffset; Label is EDT when the instant is in daylight
        time, else EST; Stamp is 'yyyy-MM-dd HH:mm ET (EST)', Clock 'HH:mm ET (EST)', and Day
        'MMM d', all formatted with the invariant culture.
    .PARAMETER UtcInstant
        The instant, from ConvertTo-EpicProgressUtcInstant.
    .PARAMETER Zone
        The US Eastern zone, from Resolve-EpicProgressEasternZone or New-EpicProgressEasternZone.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory = $true)] [DateTimeOffset] $UtcInstant,
        [Parameter(Mandatory = $true)] [System.TimeZoneInfo] $Zone
    )

    $culture = [cultureinfo]::InvariantCulture
    $local = [System.TimeZoneInfo]::ConvertTime($UtcInstant, $Zone)
    $label = 'EST'
    if ($Zone.IsDaylightSavingTime($UtcInstant)) { $label = 'EDT' }
    $clock = "$($local.ToString('HH:mm', $culture)) ET ($label)"
    return [pscustomobject]@{
        Local = $local
        Label = $label
        Stamp = "$($local.ToString('yyyy-MM-dd', $culture)) $clock"
        Clock = $clock
        Day   = $local.ToString('MMM d', $culture)
    }
}

function ConvertTo-EpicProgressTaskTitle {
    <#
    .SYNOPSIS
        Return the short report title of a plan task text (issue #1245, decision D9).
    .DESCRIPTION
        In order: removes carriage returns and backticks, replaces every '|' with '/', collapses
        each whitespace run to one space and trims, cuts at the first '. ', removes one trailing
        '.', and keeps the first MaxLength - 3 characters followed by '...' when the result is
        longer than MaxLength. Leading tags such as '[phase-gate]' are kept.
    .PARAMETER Text
        The task text after the '[P#-T#]' identifier.
    .PARAMETER MaxLength
        The longest title kept unchanged; default 60.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param(
        [Parameter(Mandatory = $true)] [AllowEmptyString()] [string] $Text,
        [ValidateRange(4, 1000)] [int] $MaxLength = 60
    )

    $title = $Text.Replace("`r", '').Replace('`', '').Replace('|', '/')
    $title = ($title -replace '\s+', ' ').Trim()
    $sentenceEnd = $title.IndexOf('. ')
    if ($sentenceEnd -ge 0) { $title = $title.Substring(0, $sentenceEnd) }
    if ($title.EndsWith('.')) { $title = $title.Substring(0, $title.Length - 1) }
    if ($title.Length -gt $MaxLength) { $title = $title.Substring(0, $MaxLength - 3) + '...' }
    return $title
}

function Get-EpicProgressPlanTaskTitle {
    <#
    .SYNOPSIS
        Return a hashtable from task id to the short title of each '- [ ] [P#-T#]' or '- [x] [P#-T#]' plan line (decision D9).
    .DESCRIPTION
        The first occurrence of a duplicated task id wins. Blank or null plan text returns an
        empty hashtable.
    .PARAMETER PlanText
        The full plan text.
    #>
    [CmdletBinding()]
    [OutputType([hashtable])]
    param([Parameter(Mandatory = $true)] [AllowEmptyString()] [AllowNull()] [string] $PlanText)

    $titles = @{}
    if ([string]::IsNullOrEmpty($PlanText)) { return $titles }
    foreach ($taskMatch in [regex]::Matches($PlanText, '(?m)^\s*- \[( |x)\] \[(P\d+-T\d+)\][ \t]*([^\r\n]*)')) {
        $id = $taskMatch.Groups[2].Value
        if (-not $titles.ContainsKey($id)) { $titles[$id] = ConvertTo-EpicProgressTaskTitle -Text $taskMatch.Groups[3].Value }
    }
    return $titles
}

function Get-EpicProgressNextStep {
    <#
    .SYNOPSIS
        Return the next steps (Type, Cycle, TaskId, Title, Label) of one feature's step list (issue #1245, decisions D7 and D8).
    .DESCRIPTION
        Candidates are steps with Status in_progress or remaining. Rank 0 holds cycle-0 research,
        spec, plan, preflight, execution, and review steps; rank 1 the remediation-cycle steps;
        rank 2 the cycle-0 pr, ci, and merge steps. Candidates sort by rank, cycle, and list
        index (an explicit key, so no sort stability is assumed), and the first Count are
        returned. An execution step is labelled '<task id> <title>' from the third and fourth
        '|' segments of its key and TitleOf['<plan file>|<task id>'], or its task id alone
        without a title; any other step is labelled with its type. A cycle step appends
        ' (cycle <n>)'.
    .PARAMETER Step
        The step records of one feature, in Get-EpicProgressItemStep order.
    .PARAMETER TitleOf
        The task titles keyed by '<plan file>|<task id>'.
    .PARAMETER Count
        The number of steps returned; default 2.
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param(
        [Parameter(Mandatory = $true)] [AllowEmptyCollection()] [object[]] $Step,
        [hashtable] $TitleOf = @{},
        [ValidateRange(1, 1000)] [int] $Count = 2
    )

    $early = @('research', 'spec', 'plan', 'preflight', 'execution', 'review')
    $candidates = [System.Collections.Generic.List[object]]::new()
    for ($index = 0; $index -lt $Step.Count; $index++) {
        $record = $Step[$index]
        if ($null -eq $record -or [string] $record.Status -notin @('in_progress', 'remaining')) { continue }
        $cycle = [int] $record.Cycle
        $rank = 2
        if ($cycle -gt 0) { $rank = 1 } elseif ([string] $record.Type -in $early) { $rank = 0 }
        $candidates.Add([pscustomobject]@{ Rank = $rank; Cycle = $cycle; Index = $index; Step = $record })
    }
    foreach ($candidate in @($candidates | Sort-Object -Property Rank, Cycle, Index | Select-Object -First $Count)) {
        $record = $candidate.Step
        $label = [string] $record.Type
        $taskId = ''
        $title = ''
        $parts = @(([string] $record.Key) -split '\|')
        if ($record.Type -eq 'execution' -and $parts.Count -ge 4) {
            $taskId = $parts[3]
            if ($TitleOf.ContainsKey("$($parts[2])|$taskId")) { $title = [string] $TitleOf["$($parts[2])|$taskId"] }
            $label = (@($taskId, $title) | Where-Object { $_ }) -join ' '
        }
        if ($candidate.Cycle -gt 0) { $label = "$label (cycle $($candidate.Cycle))" }
        [pscustomobject]@{ Type = [string] $record.Type; Cycle = $candidate.Cycle; TaskId = $taskId; Title = $title; Label = $label }
    }
}

function Get-EpicProgressNextStepMap {
    <#
    .SYNOPSIS
        Return a hashtable from issue to the next-step records of each running feature (issue #1245, decision D6).
    .DESCRIPTION
        Only features whose State is Running get an entry; each is matched to its item record by
        Issue. The title map is built per item from its PlanFile and PlanText and from the
        basename of each CycleText key, so titles of different items never mix.
    .PARAMETER Item
        The item records (Issue, PlanFile, PlanText, CycleText).
    .PARAMETER Feature
        The feature records (Issue, State, Step) from Get-EpicProgressStepReport.
    .PARAMETER Count
        The number of steps per feature; default 2.
    #>
    [CmdletBinding()]
    [OutputType([hashtable])]
    param(
        [Parameter(Mandatory = $true)] [AllowEmptyCollection()] [object[]] $Item,
        [Parameter(Mandatory = $true)] [AllowEmptyCollection()] [object[]] $Feature,
        [ValidateRange(1, 1000)] [int] $Count = 2
    )

    $itemOf = @{}
    foreach ($record in @($Item | Where-Object { $null -ne $_ })) { $itemOf[[string] $record.Issue] = $record }
    $map = @{}
    foreach ($record in @($Feature | Where-Object { $null -ne $_ -and [string] $_.State -eq 'Running' })) {
        $issue = [string] $record.Issue
        $titleOf = @{}
        $source = $itemOf[$issue]
        if ($null -ne $source) {
            $texts = @(, @([string] $source.PlanFile, [string] $source.PlanText))
            if ($source.CycleText -is [hashtable]) {
                foreach ($path in $source.CycleText.Keys) { $texts += , @((([string] $path) -split '[\\/]')[-1], [string] $source.CycleText[$path]) }
            }
            foreach ($pair in $texts) {
                $titles = Get-EpicProgressPlanTaskTitle -PlanText $pair[1]
                foreach ($id in $titles.Keys) {
                    if (-not $titleOf.ContainsKey("$($pair[0])|$id")) { $titleOf["$($pair[0])|$id"] = $titles[$id] }
                }
            }
        }
        $map[$issue] = [object[]] @(Get-EpicProgressNextStep -Step @($record.Step | Where-Object { $null -ne $_ }) -TitleOf $titleOf -Count $Count)
    }
    return $map
}
