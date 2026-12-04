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
_BINARY_PREFIX = "Binary files "
_BINARY_SUFFIX = " differ"
# Byte value of each single-letter or literal escape of git's C-style quoting.
_C_ESCAPES: dict[str, int] = {
    "a": 0x07,
    "b": 0x08,
    "f": 0x0C,
    "n": 0x0A,
    "r": 0x0D,
    "t": 0x09,
    "v": 0x0B,
    "\\": 0x5C,
    '"': 0x22,
}
_OCTAL_DIGITS = "01234567"
_RECORD_SEPARATOR = "\x1e"
_FIELD_SEPARATOR = "\x00"

# Option pins (decision D7): git output must not depend on the user's git configuration.
# The configuration pair precedes every subcommand so paths are always C-quoted.
GIT_CONFIG_OPTIONS: tuple[str, ...] = ("-c", "core.quotePath=true")
# Diff options shared by staged and range diffs: no color, no external or textconv
# drivers, repository-root paths, no rename pairing, and the a/ and b/ prefixes.
DIFF_OPTIONS: tuple[str, ...] = (
    "-U0",
    "--no-color",
    "--no-ext-diff",
    "--no-textconv",
    "--no-relative",
    "--no-renames",
    "--default-prefix",
    "--submodule=short",
)
# Log options: no color, no signature check output, UTF-8 messages, and no notes.
LOG_OPTIONS: tuple[str, ...] = (
    "--no-color",
    "--no-show-signature",
    "--encoding=UTF-8",
    "--no-notes",
    "--format=%H%x00%ae%x00%ce%x00%B%x1e",
)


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


class DiffParseError(SourceError):
    """Raised when a git-quoted path in a diff header is malformed.

    The message names the defect only, never the path text.
    """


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
    ``GIT_CONFIG_OPTIONS`` precede ``args``, so the failure still names the subcommand.

    Args:
        args: The git arguments, without the executable and the configuration pins.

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
            [git, *GIT_CONFIG_OPTIONS, *args], capture_output=True, check=False
        )
    )
    if completed.returncode != 0:
        raise GitCommandError(args[0] if args else "", completed.returncode)
    return completed.stdout.decode("utf-8", "surrogateescape")


def _read_escape(token: str, index: int, out: bytearray) -> int:
    """Decode the escape sequence that starts after a backslash at ``index``.

    Args:
        token: The quoted token.
        index: The position of the first character after the backslash.
        out: The decoded bytes so far; the escaped byte is appended (mutated).

    Returns:
        int: The position after the escape sequence.

    Raises:
        DiffParseError: For a backslash at the end of the token, an unknown escape
            (including an octal escape whose first digit is above 3), or a
            truncated octal escape.
    """
    if index >= len(token):
        raise DiffParseError("quoted path ends inside an escape sequence")
    char = token[index]
    # Letter and literal escapes map to one byte; a digit 0 to 3 starts a
    # three-digit octal escape; every other character is not a git escape.
    if char in _C_ESCAPES:
        out.append(_C_ESCAPES[char])
        return index + 1
    if char in "0123":
        digits = token[index : index + 3]
        if len(digits) != 3 or any(digit not in _OCTAL_DIGITS for digit in digits):
            raise DiffParseError("quoted path has a truncated octal escape")
        out.append(int(digits, 8))
        return index + 3
    raise DiffParseError("quoted path has an unknown escape sequence")


def _unquote_c_style(token: str) -> str:
    """Return the path that git's C-style quoting (``quote.c``) encodes in ``token``.

    Args:
        token: A token that starts with ``"`` and must end with the closing ``"``.

    Returns:
        str: The unquoted path; its bytes are decoded as UTF-8 with
        ``surrogateescape``, so invalid UTF-8 survives as surrogates.

    Raises:
        DiffParseError: When the token does not start with a quote, has no
            closing quote, has text after the closing quote, or holds a malformed
            escape sequence.
    """
    if not token.startswith('"'):
        raise DiffParseError("quoted path does not start with a double quote")
    out = bytearray()
    index = 1
    # Walk the token once: plain characters are copied as their bytes, a
    # backslash starts an escape, and the first unescaped quote ends the token.
    while index < len(token):
        char = token[index]
        if char == '"':
            if index != len(token) - 1:
                raise DiffParseError("quoted path has text after its closing quote")
            return out.decode("utf-8", "surrogateescape")
        if char == "\\":
            index = _read_escape(token, index + 1, out)
            continue
        out += char.encode("utf-8", "surrogateescape")
        index += 1
    raise DiffParseError("quoted path has no closing quote")


def _new_side_path(name: str) -> str:
    """Return ``name`` without its ``b/`` prefix.

    Args:
        name: An unquoted new-side name from a diff header.

    Returns:
        str: The repository-relative path.

    Raises:
        DiffParseError: When the name lacks the ``b/`` prefix.
    """
    if not name.startswith("b/"):
        raise DiffParseError("quoted new path lacks the b/ prefix")
    return name[len("b/") :]


def _plus_path(rest: str) -> str | None:
    """Return the path of a ``+++`` header from the text after ``+++ ``.

    Args:
        rest: ``"b/<quoted>"``, ``b/<name>`` (with an optional trailing tab), or
            ``/dev/null``.

    Returns:
        str | None: The path, or ``None`` for ``/dev/null``.

    Raises:
        DiffParseError: For a malformed quoted name.
    """
    # A quoted name is unquoted; an unquoted name loses one trailing tab, which
    # git appends to a name that contains a space; /dev/null names no path.
    if rest.startswith('"'):
        return _new_side_path(_unquote_c_style(rest))
    if rest.startswith("b/"):
        name = rest[len("b/") :]
        return name[:-1] if name.endswith("\t") else name
    return None


def _binary_path(line: str) -> str | None:
    """Return the new path of a ``Binary files <a> and <b> differ`` line.

    Args:
        line: One diff line outside a hunk.

    Returns:
        str | None: The quoted or unquoted ``b/`` side; ``None`` when the new side
        is ``/dev/null`` or the line is not a binary header.

    Raises:
        DiffParseError: For a malformed quoted new side.
    """
    if not (line.startswith(_BINARY_PREFIX) and line.endswith(_BINARY_SUFFIX)):
        return None
    sides = line[len(_BINARY_PREFIX) : -len(_BINARY_SUFFIX)]
    # A quoted new side is the only text that holds ' and "b/' (inner quotes are
    # escaped); otherwise the last ' and b/' separates the sides, as before.
    quoted = sides.find(' and "b/')
    if quoted != -1:
        return _new_side_path(_unquote_c_style(sides[quoted + len(" and ") :]))
    unquoted = sides.rfind(" and b/")
    if unquoted != -1:
        return sides[unquoted + len(" and b/") :]
    return None


def _header_path(line: str) -> str | None:
    """Return the new path that a file-header line of a diff names, if any.

    Args:
        line: One diff line outside a hunk.

    Returns:
        The path from ``+++``, ``rename to``, or the ``b/`` side of a binary line,
        unquoted when git quoted it; ``None`` for ``+++ /dev/null`` and for every
        other line.

    Raises:
        DiffParseError: For a malformed quoted name.
    """
    # Content headers come first; a rename or binary line names the path otherwise.
    if line.startswith("+++ "):
        return _plus_path(line[len("+++ ") :])
    if line.startswith("rename to "):
        target = line[len("rename to ") :]
        return _unquote_c_style(target) if target.startswith('"') else target
    return _binary_path(line)


def parse_diff(text: str) -> list[FileChange]:
    """Parse ``git diff -U0`` output into the added lines per changed file.

    Args:
        text: The diff text.

    Returns:
        One ``FileChange`` per file section that has a new path; deleted files are
        omitted.

    Raises:
        DiffParseError: When a quoted path in a file header is malformed.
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
            The parsed ``git diff --cached`` changes, run with ``DIFF_OPTIONS``.
        """
        return parse_diff(self.runner(["diff", "--cached", *DIFF_OPTIONS]))

    def range_changes(self, base: str, head: str) -> list[FileChange]:
        """Return the added lines of the three-dot range ``base...head``.

        Args:
            base: The base commit.
            head: The head commit.

        Returns:
            The parsed changes since the merge base of the two commits.
        """
        return parse_diff(self.runner(["diff", *DIFF_OPTIONS, f"{base}...{head}"]))

    def commits(self, base: str, head: str) -> list[CommitInfo]:
        """Return the commits of the two-dot range ``base..head``.

        Args:
            base: The base commit (excluded).
            head: The head commit (included).

        Returns:
            The parsed commits, newest first as git lists them.
        """
        return parse_log(self.runner(["log", *LOG_OPTIONS, f"{base}..{head}"]))
