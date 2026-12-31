#!/usr/bin/env bash
# cleanup_worktrees_memory_lib.sh: sourceable agent-memory clearing verification for the
# cleanup-worktrees tool (issue #1273, decision D-5). Provides clear_agent_memory_dirt,
# which clear_disposable_dirt in cleanup_worktrees_dirt_lib.sh calls for a MEMORY_ONLY
# aggregate when this function is defined.
#
# Sourcing contract: this library defines functions only; it never runs work at source
# time. It MUST be sourced after cleanup_worktrees_actions_lib.sh (consolidation_worktree_path)
# and cleanup_worktrees_dirt_lib.sh (the DIRTFILE| record contract).
#
# Agent memory is never treated as disposable. A memory-only worktree is cleared only after
# its notes are verified at the memory home: the worktree that consolidation_worktree_path
# resolves (CLEANUP_WT_CONSOLIDATION_PATH names the integration worktree for an epic
# preparation child; the documentationandmemories consolidation worktree applies otherwise).
# The preserve pass relocates the notes there first; this library only verifies the result.
#
# Verification reads files with plain file I/O and writes nothing:
#   - a note must exist at <home>/<path> with bytes equal to <worktree>/<path>;
#   - every non-blank line of a source MEMORY.md must appear as a line of the index at
#     <home>/<path> (a trailing carriage return is ignored on both sides);
#   - a deletion entry needs no relocation: its content is in a commit.
# Any other shape (a directory entry, a missing file, an unreadable memory home) refuses.
#   ACTION|dirt-clear|<worktree-path>|REFUSED-UNIQUE

memory_index_lines_present() {
	# Return 0 when every non-blank line of the source index is a line of the target index.
	# Args: $1 = source MEMORY.md, $2 = target MEMORY.md.
	local src="$1" tgt="$2" line
	[[ -f $src && -f $tgt ]] || return 1
	while IFS= read -r line || [[ -n $line ]]; do
		line=${line%$'\r'}
		[[ -z ${line//[[:space:]]/} ]] && continue
		tr -d '\r' <"$tgt" | grep -F -x -q -- "$line" || return 1
	done <"$src"
	return 0
}

memory_entry_relocated() {
	# Return 0 when one AGENT_MEMORY entry is present at the memory home.
	# Args: $1 = worktree path, $2 = memory home, $3 = status code, $4 = relative path.
	local wt="$1" home="$2" xy="$3" rel="$4"
	[[ $xy == *D* ]] && return 0
	[[ -f $wt/$rel && -f $home/$rel ]] || return 1
	if [[ ${rel##*/} == MEMORY.md ]]; then
		memory_index_lines_present "$wt/$rel" "$home/$rel"
		return
	fi
	cmp -s -- "$wt/$rel" "$home/$rel"
}

clear_agent_memory_dirt() {
	# Verify that every AGENT_MEMORY entry of a MEMORY_ONLY worktree is present at the memory
	# home. On success it returns 0 and the caller runs the existing reset, clean, and OK
	# record; otherwise it prints the refusal record and returns 1.
	# Args: $1 = worktree path, $2 = the classify_worktree_dirt output for that worktree.
	local wt="$1" records="$2" home="" hrc=0 line rest verdict xy rel checked=0
	home=$(consolidation_worktree_path) || hrc=$?
	if ((hrc != 0)) || [[ -z $home || ! -d $home ]]; then
		printf 'ACTION|dirt-clear|%s|REFUSED-UNIQUE\n' "$wt"
		return 1
	fi
	while IFS= read -r line || [[ -n $line ]]; do
		[[ $line == "DIRTFILE|$wt|"* ]] || continue
		rest=${line#"DIRTFILE|$wt|"}
		verdict=${rest%%|*}
		rest=${rest#*|}
		rest=${rest#*|}
		xy=${rest%%|*}
		rel=${rest#*|}
		if [[ $verdict != AGENT_MEMORY ]] || ! memory_entry_relocated "$wt" "$home" "$xy" "$rel"; then
			printf 'ACTION|dirt-clear|%s|REFUSED-UNIQUE\n' "$wt"
			return 1
		fi
		checked=$((checked + 1))
	done <<<"$records"
	if ((checked == 0)); then
		printf 'ACTION|dirt-clear|%s|REFUSED-UNIQUE\n' "$wt"
		return 1
	fi
	return 0
}
