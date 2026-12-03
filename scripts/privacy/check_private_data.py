"""Command-line entry point of the privacy scanner: modes, owner patterns, output.

``main`` parses the mode flags, loads the push-down manifest, the baseline, and the
owner patterns (environment first, then the git-ignored local file), scans the
staged diff, a commit range, or the whole tracked tree through a ``RepositoryReader``,
applies the baseline, and prints masked finding lines, stale entries, and a one-line
summary. Owner pattern values are never printed; only their count and source are.
Exit codes: 0 clean, 1 unbaselined finding or stale entry, 2 usage or environment
error.

Usage: ``python -m scripts.privacy.check_private_data --mode tree``.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

from scripts.privacy.baseline import (
    BaselineEntry,
    BaselineError,
    apply_baseline,
    load_baseline,
    manifest_keys,
)
from scripts.privacy.rules import Finding
from scripts.privacy.scan import (
    rule_prv012,
    scan_blob,
    scan_line,
    scan_message,
    scan_path,
)
from scripts.privacy.sources import (
    FileChange,
    GitRepositoryReader,
    RepositoryReader,
    SourceError,
)

PATTERNS_VARIABLE = "PRIVACY_DENY_PATTERNS"
ALL_RULE_IDS = tuple(f"PRV{n:03d}" for n in range(1, 13))
SOURCE_ENVIRONMENT = "environment"
SOURCE_LOCAL_FILE = "local file"
NOT_SUPPLIED = "owner patterns: not supplied; generic rules only"
MANIFEST_PATH = ".push-down-manifest.json"

ReadText = Callable[[str], "str | None"]


@dataclass(frozen=True)
class OwnerPatterns:
    """The owner patterns in effect and where they came from.

    Attributes:
        patterns: The literal patterns, in source order.
        source: ``"environment"``, ``"local file"``, or ``None`` when none were found.
    """

    patterns: tuple[str, ...]
    source: str | None


def _parse_patterns(text: str | None) -> tuple[str, ...]:
    """Return the literals of a pattern text: one per line, blanks and comments skipped.

    Args:
        text: The pattern text, or ``None`` when the source is absent.

    Returns:
        The stripped non-blank lines that do not start with ``#``.
    """
    if text is None:
        return ()
    stripped = (line.strip() for line in text.splitlines())
    # Keep literal lines only; a blank line or a ``#`` comment carries no pattern.
    return tuple(line for line in stripped if line and not line.startswith("#"))


def load_owner_patterns(
    environ: Mapping[str, str], read_text: ReadText, file_path: str
) -> OwnerPatterns:
    """Load owner patterns from the environment, else from the local file.

    The local file is read only when the environment yields no pattern, so a CI
    secret always takes precedence over a stray local file.

    Args:
        environ: The process environment.
        read_text: Reader returning a file's text or ``None`` when it is absent.
        file_path: Repository-relative path of the local pattern file.

    Returns:
        The patterns and their source; ``source`` is ``None`` when neither yields one.
    """
    from_environment = _parse_patterns(environ.get(PATTERNS_VARIABLE))
    if from_environment:
        return OwnerPatterns(from_environment, SOURCE_ENVIRONMENT)
    from_file = _parse_patterns(read_text(file_path))
    if from_file:
        return OwnerPatterns(from_file, SOURCE_LOCAL_FILE)
    return OwnerPatterns((), None)


def read_repository_file(path: str) -> str | None:
    """Read a UTF-8 file relative to the working directory.

    Args:
        path: The file path.

    Returns:
        The file text, or ``None`` when the file does not exist.

    Raises:
        OSError: For read errors other than a missing file.
    """
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def render_finding(finding: Finding) -> str:
    """Render one finding without any part of the matched value.

    Args:
        finding: The finding.

    Returns:
        ``<path>:<line>:<column>: <RULE_ID> <rule-name> [masked, <n> chars]`` for a
        file finding, or ``commit <sha12>: <RULE_ID> <rule-name> (<field>) [masked,
        <n> chars]`` for a commit finding.
    """
    masked = f"[masked, {finding.length} chars]"
    rule = f"{finding.rule_id} {finding.rule_name}"
    # A commit field marks a commit finding, whose path holds the commit SHA.
    if finding.commit_field is not None:
        return f"commit {finding.path[:12]}: {rule} ({finding.commit_field}) {masked}"
    return f"{finding.path}:{finding.line}:{finding.column}: {rule} {masked}"


def render_stale(entry: BaselineEntry) -> str:
    """Render a stale baseline entry without its hash.

    Args:
        entry: The stale entry.

    Returns:
        ``<path>:<line>: <RULE_ID> stale baseline entry; <action>``.
    """
    return (
        f"{entry.path}:{entry.line}: {entry.rule} stale baseline entry; {entry.action}"
    )


def render_owner_status(owner: OwnerPatterns) -> str:
    """Render the owner-pattern status: the count and source, or not supplied.

    Args:
        owner: The loaded owner patterns.

    Returns:
        ``owner patterns: <n> loaded from <source>`` or the not-supplied text.
    """
    if owner.source is None:
        return NOT_SUPPLIED
    return f"owner patterns: {len(owner.patterns)} loaded from {owner.source}"


def render_summary(
    findings: Iterable[Finding],
    baselined_count: int,
    stale_count: int,
    owner: OwnerPatterns,
) -> str:
    """Render the one-line summary of a scan.

    Args:
        findings: The unbaselined findings.
        baselined_count: The number of findings suppressed by the baseline.
        stale_count: The number of stale baseline entries.
        owner: The loaded owner patterns.

    Returns:
        ``PRV001=<n> ... PRV012=<n> baselined=<k> stale=<s>; <owner status>``.
    """
    counts = Counter(finding.rule_id for finding in findings)
    # One field per rule in identifier order, zero counts included.
    fields = [f"{rule_id}={counts[rule_id]}" for rule_id in ALL_RULE_IDS]
    fields += [f"baselined={baselined_count}", f"stale={stale_count}"]
    return " ".join(fields) + "; " + render_owner_status(owner)


class UsageError(Exception):
    """Raised for invalid command-line usage; ``main`` maps it to exit code 2."""


class _Parser(argparse.ArgumentParser):
    """Argument parser whose ``error`` raises ``UsageError`` instead of exiting.

    ``main`` owns the exit code, so parsing problems must surface as an exception.
    """

    def error(self, message: str) -> NoReturn:
        """Raise ``UsageError`` with the parser message.

        Args:
            message: The argparse error text.

        Raises:
            UsageError: Always.
        """
        raise UsageError(message)


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser.

    Returns:
        A parser for ``--mode``, ``--base``, ``--head``, ``--baseline``, and
        ``--owner-patterns-file``.
    """
    parser = _Parser(prog="check_private_data", description=__doc__)
    parser.add_argument("--mode", required=True, choices=("staged", "range", "tree"))
    parser.add_argument("--base")
    parser.add_argument("--head")
    parser.add_argument("--baseline", default="config/privacy-baseline.json")
    parser.add_argument("--owner-patterns-file", default=".privacy-deny-patterns")
    return parser


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    """Parse ``argv`` and require ``--base`` and ``--head`` in range mode.

    Args:
        argv: The arguments without the program name.

    Returns:
        The parsed namespace.

    Raises:
        UsageError: For an unknown flag or mode, or a range without base or head.
    """
    parser = build_parser()
    args = parser.parse_args(list(argv))
    if args.mode == "range" and not (args.base and args.head):
        parser.error("--mode range requires --base and --head")
    return args


def _required_text(read_text: ReadText, path: str) -> str:
    """Return the text of a required file.

    Args:
        read_text: The file reader.
        path: The repository-relative path.

    Returns:
        The file text.

    Raises:
        BaselineError: When the file is absent.
    """
    text = read_text(path)
    if text is None:
        raise BaselineError(f"{path} is missing")
    return text


def _scan_changes(
    changes: Iterable[FileChange], patterns: tuple[str, ...]
) -> list[Finding]:
    """Scan the added lines and the paths of changed files.

    Args:
        changes: The changed files with their added lines.
        patterns: The owner patterns.

    Returns:
        Path findings and content findings, file by file.
    """
    findings: list[Finding] = []
    # Every changed path gets the path rules; every added line gets the content rules.
    for change in changes:
        findings += scan_path(change.path)
        # Apply the content rules to each added line with its new-file line number.
        for number, text in change.added_lines:
            findings += scan_line(change.path, number, text, patterns)
    return findings


def collect_findings(
    args: argparse.Namespace, reader: RepositoryReader, patterns: tuple[str, ...]
) -> list[Finding]:
    """Run the scan that the mode selects.

    Args:
        args: The parsed arguments.
        reader: The repository reader.
        patterns: The owner patterns.

    Returns:
        All findings before the baseline is applied.

    Raises:
        SourceError: When a git command fails or git is missing.
    """
    # Routing: staged scans the index diff, range adds commit messages and identities,
    # and tree scans every tracked blob in full.
    if args.mode == "staged":
        return _scan_changes(reader.staged_changes(), patterns)
    if args.mode == "range":
        findings = _scan_changes(reader.range_changes(args.base, args.head), patterns)
        # Each commit in the range: its message, then its author and committer.
        for commit in reader.commits(args.base, args.head):
            findings += scan_message(commit.sha, commit.message, patterns)
            findings += rule_prv012(
                commit.sha, commit.author_email, commit.committer_email
            )
        return findings
    tree_findings: list[Finding] = []
    # Tree mode reads each tracked path from the index and scans it whole.
    for path in reader.tracked_paths():
        tree_findings += scan_blob(path, reader.read_blob(path), patterns)
    return tree_findings


def stale_applies(entry: BaselineEntry, mode: str, owner: OwnerPatterns) -> bool:
    """Return whether an unmatched baseline entry counts as stale for this scan.

    Only tree mode sees every line, so only tree mode can show that an accepted line
    is gone; staged and range modes see changed lines only. A PRV011 entry can match
    only when owner patterns are loaded, so without patterns it is not judged.

    Args:
        entry: A baseline entry that matched no finding.
        mode: The scan mode: ``staged``, ``range``, or ``tree``.
        owner: The loaded owner patterns.

    Returns:
        ``True`` when the entry is reported as stale.
    """
    if mode != "tree":
        return False
    return entry.rule != "PRV011" or owner.source is not None


def _run(
    argv: Sequence[str],
    environ: Mapping[str, str],
    read_text: ReadText,
    reader: RepositoryReader | None,
) -> int:
    """Parse, load, scan, report, and return the exit code; errors propagate.

    Args:
        argv: The arguments without the program name.
        environ: The process environment.
        read_text: The file reader.
        reader: The repository reader, or ``None`` for a ``GitRepositoryReader``.

    Returns:
        0 when clean, 1 for an unbaselined finding or a stale entry.

    Raises:
        UsageError: For invalid arguments.
        BaselineError: For a missing or invalid manifest or baseline.
        SourceError: For a git failure.
    """
    args = parse_arguments(argv)
    manifest = manifest_keys(_required_text(read_text, MANIFEST_PATH))
    entries = load_baseline(_required_text(read_text, args.baseline), manifest)
    owner = load_owner_patterns(environ, read_text, args.owner_patterns_file)
    repository = reader if reader is not None else GitRepositoryReader()
    result = apply_baseline(collect_findings(args, repository, owner.patterns), entries)
    # Keep only the unmatched entries that this mode and pattern state can judge as stale.
    stale = [entry for entry in result.stale if stale_applies(entry, args.mode, owner)]
    # Report findings, then stale entries, then the summary, all on stdout.
    lines = [render_finding(finding) for finding in result.unbaselined]
    lines += [render_stale(entry) for entry in stale]
    stale_count = len(stale)
    lines.append(
        render_summary(result.unbaselined, result.baselined_count, stale_count, owner)
    )
    sys.stdout.write("\n".join(lines) + "\n")
    # The not-supplied state is a warning on stderr, never a failure by itself.
    if owner.source is None:
        sys.stderr.write("warning: " + NOT_SUPPLIED + "\n")
    return 1 if result.unbaselined or stale else 0


def main(
    argv: Sequence[str] | None = None,
    environ: Mapping[str, str] | None = None,
    read_text: ReadText | None = None,
    reader: RepositoryReader | None = None,
) -> int:
    """Run the scanner and map errors to exit code 2.

    Args:
        argv: Arguments without the program name; defaults to ``sys.argv[1:]``.
        environ: The environment; defaults to ``os.environ``.
        read_text: The file reader; defaults to ``read_repository_file``.
        reader: The repository reader; defaults to ``GitRepositoryReader()``.

    Returns:
        0 clean, 1 unbaselined finding or stale entry, 2 usage or environment error.
    """
    try:
        return _run(
            sys.argv[1:] if argv is None else argv,
            os.environ if environ is None else environ,
            read_repository_file if read_text is None else read_text,
            reader,
        )
    except (UsageError, BaselineError, SourceError) as error:
        sys.stderr.write(f"error: {error}\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
