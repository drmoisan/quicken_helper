"""Git access for the privacy scanner, behind an injectable reader and runner.

``GitRepositoryReader`` turns git output into plain values (tracked paths, blob bytes,
added diff lines, commit metadata). All process work goes through one ``runner``
callable, so tests inject a fake runner and no real git process starts. Paths stay
POSIX strings exactly as git prints them.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

Runner = Callable[[Sequence[str]], str]

_HUNK_HEADER = re.compile(r"^@@ -\d+(?:,\d+)? \+(?P<start>\d+)(?:,\d+)? @@")
_BINARY_HEADER = re.compile(
    r"^Binary files .* and (?:b/(?P<path>.+)|/dev/null) differ$"
)
_RECORD_SEPARATOR = "\x1e"
_FIELD_SEPARATOR = "\x00"


@dataclass(frozen=True)
class FileChange:
    """The added lines of one changed file in a diff.

    Attributes:
        path: The new repository-relative path of the file.
        added_lines: ``(line_number, text)`` pairs of added lines, numbered in the new
            file; empty for a rename or binary change without added text lines.
    """

    path: str
    added_lines: tuple[tuple[int, str], ...]


@dataclass(frozen=True)
class CommitInfo:
    """Identity and message metadata of one commit.

    Attributes:
        sha: The full commit SHA.
        author_email: The author e-mail.
        committer_email: The committer e-mail.
        message: The raw commit message without its trailing newlines.
    """

    sha: str
    author_email: str
    committer_email: str
    message: str


class SourceError(Exception):
    """Base class of repository-access errors; the CLI maps it to exit code 2."""


class GitNotFoundError(SourceError):
    """Raised when no ``git`` executable is found on ``PATH``."""


class GitCommandError(SourceError):
    """Raised when a git command exits non-zero; carries no git output.

    Attributes:
        subcommand: The git subcommand that failed, for example ``diff``.
        exit_code: The non-zero exit code.
    """

    def __init__(self, subcommand: str, exit_code: int) -> None:
        """Store the failing subcommand and exit code.

        Args:
            subcommand: The git subcommand that failed.
            exit_code: The exit code git returned.
        """
        super().__init__(f"git {subcommand} failed with exit code {exit_code}")
        self.subcommand = subcommand
        self.exit_code = exit_code


class RepositoryReader(Protocol):
    """Read-only repository access that the scanner modes need.

    Implementations: ``GitRepositoryReader`` for real use and fakes in tests.
    """

    def tracked_paths(self) -> list[str]:
        """Return every tracked path."""
        ...

    def read_blob(self, path: str) -> bytes:
        """Return the index content of a tracked path."""
        ...

    def staged_changes(self) -> list[FileChange]:
        """Return the added lines of the staged diff."""
        ...

    def range_changes(self, base: str, head: str) -> list[FileChange]:
        """Return the added lines of ``base...head``."""
        ...

    def commits(self, base: str, head: str) -> list[CommitInfo]:
        """Return the commits of ``base..head``."""
        ...


def default_runner(args: Sequence[str]) -> str:
    """Run git with ``args`` and return its standard output.

    The executable is resolved with ``shutil.which`` so no partial path is started.

    Args:
        args: The git arguments, without the executable.

    Returns:
        Standard output decoded as UTF-8 with ``surrogateescape``.

    Raises:
        GitNotFoundError: When ``git`` is not on ``PATH``.
        GitCommandError: When git exits non-zero.
    """
    git = shutil.which("git")
    if git is None:
        raise GitNotFoundError("git executable not found on PATH")
    completed = (
        subprocess.run(  # noqa: S603 - static analysis can't verify runtime validation
            [git, *args], capture_output=True, check=False
        )
    )
    if completed.returncode != 0:
        raise GitCommandError(args[0] if args else "", completed.returncode)
    return completed.stdout.decode("utf-8", "surrogateescape")


def _header_path(line: str) -> str | None:
    """Return the new path that a file-header line of a diff names, if any.

    Args:
        line: One diff line outside a hunk.

    Returns:
        The path from ``+++ b/``, ``rename to``, or the ``b/`` side of a binary line;
        ``None`` for ``+++ /dev/null`` and for every other line.
    """
    # Content headers come first; a rename or binary line names the path otherwise.
    if line.startswith("+++ b/"):
        return line[len("+++ b/") :]
    if line.startswith("rename to "):
        return line[len("rename to ") :]
    binary = _BINARY_HEADER.match(line)
    return binary.group("path") if binary else None


def parse_diff(text: str) -> list[FileChange]:
    """Parse ``git diff -U0`` output into the added lines per changed file.

    Args:
        text: The diff text.

    Returns:
        One ``FileChange`` per file section that has a new path; deleted files are
        omitted. Paths quoted by git are not unquoted (a documented limitation).
    """
    changes: list[FileChange] = []
    path: str | None = None
    added: list[tuple[int, str]] = []
    in_hunk = False
    number = 0

    def flush() -> None:
        """Append the current file section when it has a path; no return value."""
        if path is not None:
            changes.append(FileChange(path, tuple(added)))

    # Walk the diff once: a section header resets state, a hunk header sets the new
    # line number, and in a hunk each added line is recorded with its number.
    for line in text.split("\n"):
        if line.startswith("diff --git "):
            flush()
            path, added, in_hunk = None, [], False
            continue
        hunk = _HUNK_HEADER.match(line)
        if hunk:
            in_hunk, number = True, int(hunk.group("start"))
            continue
        if not in_hunk:
            path = _header_path(line) or path
        elif line.startswith("+"):
            added.append((number, line[1:]))
            number += 1
    flush()
    return changes


def parse_log(text: str) -> list[CommitInfo]:
    """Parse ``git log --format=%H%x00%ae%x00%ce%x00%B%x1e`` output.

    Args:
        text: The log output; records end with the record separator.

    Returns:
        One ``CommitInfo`` per non-empty record, in log order.
    """
    commits: list[CommitInfo] = []
    # Each record is SHA, author e-mail, committer e-mail, and message, NUL-separated.
    for record in text.split(_RECORD_SEPARATOR):
        record = record.lstrip("\n")
        if not record.strip():
            continue
        sha, author, committer, message = record.split(_FIELD_SEPARATOR, 3)
        commits.append(CommitInfo(sha, author, committer, message.rstrip("\n")))
    return commits


class GitRepositoryReader:
    """``RepositoryReader`` built on git commands run through an injected runner.

    Each method issues one git command and parses its output; the reader holds no
    state besides the runner. Tree reads use the index (``:<path>``), so staged edits
    are what tree mode scans.

    Attributes:
        runner: Callable that runs git with an argument list and returns stdout.
    """

    def __init__(self, runner: Runner = default_runner) -> None:
        """Store the runner.

        Args:
            runner: The git runner; ``default_runner`` starts a real git process.
        """
        self.runner = runner

    def tracked_paths(self) -> list[str]:
        """Return every tracked path from ``git ls-files -z``.

        Returns:
            The NUL-separated paths, without empty entries.
        """
        return [p for p in self.runner(["ls-files", "-z"]).split("\x00") if p]

    def read_blob(self, path: str) -> bytes:
        """Return the index content of ``path``.

        Args:
            path: A tracked repository-relative path.

        Returns:
            The blob bytes, re-encoded from the runner's ``surrogateescape`` text.
        """
        text = self.runner(["cat-file", "blob", ":" + path])
        return text.encode("utf-8", "surrogateescape")

    def staged_changes(self) -> list[FileChange]:
        """Return the added lines of the staged diff.

        Returns:
            The parsed ``git diff --cached -U0`` changes.
        """
        return parse_diff(self.runner(["diff", "--cached", "-U0"]))

    def range_changes(self, base: str, head: str) -> list[FileChange]:
        """Return the added lines of the three-dot range ``base...head``.

        Args:
            base: The base commit.
            head: The head commit.

        Returns:
            The parsed changes since the merge base of the two commits.
        """
        return parse_diff(self.runner(["diff", "-U0", f"{base}...{head}"]))

    def commits(self, base: str, head: str) -> list[CommitInfo]:
        """Return the commits of the two-dot range ``base..head``.

        Args:
            base: The base commit (excluded).
            head: The head commit (included).

        Returns:
            The parsed commits, newest first as git lists them.
        """
        log_format = "--format=%H%x00%ae%x00%ce%x00%B%x1e"
        return parse_log(self.runner(["log", log_format, f"{base}..{head}"]))
