"""Unit tests for ``scripts.privacy.sources``: git argument lists and output parsing.

A fake runner records argument lists and returns canned text, and the default runner
is exercised with the module's process-run function and ``shutil.which``
monkeypatched, so no real git process starts.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import cast

import pytest
from hypothesis import given, strategies as st

from scripts.privacy import sources


class FakeRunner:
    """Runner double that records each call and returns one canned output.

    Attributes:
        output: The text returned for every call.
        calls: The argument lists received, in order.
    """

    def __init__(self, output: str = "") -> None:
        """Store the canned output.

        Args:
            output: The text to return.
        """
        self.output = output
        self.calls: list[list[str]] = []

    def __call__(self, args: Sequence[str]) -> str:
        """Record ``args`` and return the canned output.

        Args:
            args: The git argument list.

        Returns:
            The canned output.
        """
        self.calls.append(list(args))
        return self.output


@dataclass(frozen=True)
class FakeCompleted:
    """Stand-in for a completed process: exit code and captured stdout.

    Attributes:
        returncode: The exit code.
        stdout: The captured standard output bytes.
    """

    returncode: int
    stdout: bytes


class FakeRun:
    """Process-run double that records commands and returns one completed result.

    Attributes:
        result: The completed result to return.
        calls: The commands and keyword arguments received.
    """

    def __init__(self, result: FakeCompleted) -> None:
        """Store the result.

        Args:
            result: The completed result to return.
        """
        self.result = result
        self.calls: list[tuple[list[str], dict[str, object]]] = []

    def __call__(self, cmd: list[str], **kwargs: object) -> FakeCompleted:
        """Record the call and return the stored result.

        Args:
            cmd: The command list.
            **kwargs: The keyword arguments of the call.

        Returns:
            The stored result.
        """
        self.calls.append((cmd, kwargs))
        return self.result


def which_found(name: str) -> str | None:
    """Return a resolved executable path for ``name``.

    Args:
        name: The executable name.

    Returns:
        A POSIX path under ``/usr/bin``.
    """
    return "/usr/bin/" + name


def which_missing(name: str) -> str | None:
    """Return ``None`` for every executable, as when git is not installed.

    Args:
        name: The executable name (unused by design).

    Returns:
        ``None``.
    """
    del name
    return None


# The pinned diff options (decision D7), spelled out so a changed pin fails the test.
PINNED_DIFF = [
    "-U0",
    "--no-color",
    "--no-ext-diff",
    "--no-textconv",
    "--no-relative",
    "--no-renames",
    "--default-prefix",
    "--submodule=short",
]


@pytest.mark.parametrize(
    ("method", "call_args", "expected"),
    [
        ("tracked_paths", (), ["ls-files", "-z"]),
        ("read_blob", ("docs/a.md",), ["cat-file", "blob", ":docs/a.md"]),
        ("staged_changes", (), ["diff", "--cached", *PINNED_DIFF]),
        ("range_changes", ("b1", "h2"), ["diff", *PINNED_DIFF, "b1...h2"]),
        (
            "commits",
            ("b1", "h2"),
            [
                "log",
                "--no-color",
                "--no-show-signature",
                "--encoding=UTF-8",
                "--no-notes",
                "--format=%H%x00%ae%x00%ce%x00%B%x1e",
                "b1..h2",
            ],
        ),
    ],
)
def test_reader_passes_exact_git_arguments(
    method: str, call_args: tuple[str, ...], expected: list[str]
) -> None:
    """Each reader method issues one git command: ``..`` for the log, ``...`` for the diff."""
    # Arrange
    runner = FakeRunner()
    reader = sources.GitRepositoryReader(runner)
    # Act
    getattr(reader, method)(*call_args)
    # Assert
    assert runner.calls == [expected]


def test_tracked_paths_parse_nul_separated_output() -> None:
    """``tracked_paths`` splits NUL-separated output and drops the empty tail."""
    # Arrange
    reader = sources.GitRepositoryReader(FakeRunner("a.md\x00dir/b c.py\x00"))
    # Act
    paths = reader.tracked_paths()
    # Assert
    assert paths == ["a.md", "dir/b c.py"]


def test_read_blob_round_trips_bytes() -> None:
    """``read_blob`` restores non-UTF-8 bytes from ``surrogateescape`` text."""
    # Arrange
    raw = b"caf\xe9\r\n\x00end"
    runner = FakeRunner(raw.decode("utf-8", "surrogateescape"))
    reader = sources.GitRepositoryReader(runner)
    # Act
    data = reader.read_blob("bin/x")
    # Assert
    assert data == raw


def test_diff_parsing_added_lines_and_numbers() -> None:
    """Added lines carry new-file numbers across hunks, with a default count of 1."""
    # Arrange
    diff = "\n".join(
        [
            "diff --git a/docs/a.md b/docs/a.md",
            "index 1..2 100644",
            "--- a/docs/a.md",
            "+++ b/docs/a.md",
            "@@ -3 +3 @@",
            "-old",
            "+new three",
            "@@ -10,0 +11,2 @@",
            "+eleven",
            "++plus twelve",
            "\\ No newline at end of file",
            "",
        ]
    )
    reader = sources.GitRepositoryReader(FakeRunner(diff))
    # Act
    changes = reader.staged_changes()
    # Assert
    assert changes == [
        sources.FileChange(
            "docs/a.md", ((3, "new three"), (11, "eleven"), (12, "+plus twelve"))
        )
    ]


def test_diff_parsing_rename_binary_and_deletion() -> None:
    """Rename and binary sections give paths without lines; deletions give none."""
    # Arrange
    diff = "\n".join(
        [
            "diff --git a/old.md b/new.md",
            "similarity index 100%",
            "rename from old.md",
            "rename to new.md",
            "diff --git a/img.png b/img.png",
            "Binary files /dev/null and b/img.png differ",
            "diff --git a/gone.md b/gone.md",
            "deleted file mode 100644",
            "--- a/gone.md",
            "+++ /dev/null",
            "@@ -1 +0,0 @@",
            "-bye",
            "diff --git a/gone.bin b/gone.bin",
            "Binary files a/gone.bin and /dev/null differ",
        ]
    )
    # Act
    changes = sources.parse_diff(diff)
    # Assert
    assert changes == [
        sources.FileChange("new.md", ()),
        sources.FileChange("img.png", ()),
    ]


def test_commits_parse_record_separated_output() -> None:
    """``commits`` parses NUL-separated fields, multi-line messages, and an empty tail."""
    # Arrange
    out = (
        "aaa\x00a@example.com\x00c@example.com\x00Subject one\n\nBody line\n\x1e\n"
        "bbb\x00b@example.com\x00d@example.com\x00Two\n\x1e\n"
    )
    reader = sources.GitRepositoryReader(FakeRunner(out))
    # Act
    commits = reader.commits("base", "head")
    # Assert
    assert commits == [
        sources.CommitInfo(
            "aaa", "a@example.com", "c@example.com", "Subject one\n\nBody line"
        ),
        sources.CommitInfo("bbb", "b@example.com", "d@example.com", "Two"),
    ]


def test_default_runner_success(monkeypatch: pytest.MonkeyPatch) -> None:
    """The default runner starts the resolved git path with the quote pin and decodes stdout."""
    # Arrange
    run = FakeRun(FakeCompleted(0, b"ok\xff"))
    monkeypatch.setattr(sources.shutil, "which", which_found)
    monkeypatch.setattr(sources.subprocess, "run", run)
    # Act
    output = sources.default_runner(["ls-files", "-z"])
    # Assert
    assert run.calls == [
        (
            ["/usr/bin/git", "-c", "core.quotePath=true", "ls-files", "-z"],
            {"capture_output": True, "check": False},
        )
    ]
    assert output == b"ok\xff".decode("utf-8", "surrogateescape")


@pytest.mark.parametrize(("args", "subcommand"), [(["diff", "-U0"], "diff"), ([], "")])
def test_default_runner_nonzero_exit(
    monkeypatch: pytest.MonkeyPatch, args: list[str], subcommand: str
) -> None:
    """A non-zero git exit raises ``GitCommandError`` with subcommand and code only."""
    # Arrange
    monkeypatch.setattr(sources.shutil, "which", which_found)
    monkeypatch.setattr(sources.subprocess, "run", FakeRun(FakeCompleted(128, b"")))
    # Act
    with pytest.raises(sources.GitCommandError) as caught:
        sources.default_runner(args)
    # Assert
    assert (caught.value.subcommand, caught.value.exit_code) == (subcommand, 128)
    assert str(caught.value) == f"git {subcommand} failed with exit code 128"
    assert isinstance(caught.value, sources.SourceError)


def test_default_runner_git_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    """``which`` returning ``None`` raises ``GitNotFoundError`` before any process."""
    # Arrange
    run = FakeRun(FakeCompleted(0, b""))
    monkeypatch.setattr(sources.shutil, "which", which_missing)
    monkeypatch.setattr(sources.subprocess, "run", run)
    # Act
    with pytest.raises(sources.GitNotFoundError):
        sources.default_runner(["ls-files"])
    # Assert
    assert run.calls == []


# The private unquoting function, reached through the module namespace.
UNQUOTE = cast("Callable[[str], str]", vars(sources)["_unquote_c_style"])
# Letter escapes of git quote.c and the byte each one encodes.
LETTER_ESCAPES = {
    "a": 0x07,
    "b": 0x08,
    "f": 0x0C,
    "n": 0x0A,
    "r": 0x0D,
    "t": 0x09,
    "v": 0x0B,
}


def cq_lookup(raw: bytes) -> str:
    """Quote ``raw`` as git does with ``core.quotePath=true`` (test-side quoter).

    Args:
        raw: The path bytes.

    Returns:
        The double-quoted token: letter escapes for their control bytes, ``\\\\``
        and ``\\"`` for backslash and quote, octal for other control and non-ASCII
        bytes, and the character itself otherwise.
    """
    letters = {code: letter for letter, code in LETTER_ESCAPES.items()}
    parts: list[str] = []
    # Encode each byte by the quote.c rule that applies to it.
    for byte in raw:
        if byte in letters:
            parts.append("\\" + letters[byte])
        elif byte in (0x22, 0x5C):
            parts.append("\\" + chr(byte))
        elif byte < 0x20 or byte >= 0x7F:
            parts.append(f"\\{byte:03o}")
        else:
            parts.append(chr(byte))
    return '"' + "".join(parts) + '"'


def plus_diff(header: str) -> str:
    """Return a one-file diff whose new-side header is ``header`` and adds one line."""
    return "\n".join(
        ["diff --git a/x b/x", "--- a/x", header, "@@ -0,0 +1 @@", "+hello"]
    )


@pytest.mark.parametrize(("letter", "code"), sorted(LETTER_ESCAPES.items()))
def test_unquote_c_style_letter_escapes(letter: str, code: int) -> None:
    """Each letter escape decodes to its control byte."""
    # Arrange
    quoted = f'"x\\{letter}y"'
    # Act
    path = UNQUOTE(quoted)
    # Assert
    assert path == "x" + chr(code) + "y"


def test_unquote_c_style_backslash_and_quote() -> None:
    """``\\\\`` and ``\\"`` decode to a backslash and a double quote."""
    # Arrange
    quoted = '"a\\\\b\\"c"'
    # Act
    path = UNQUOTE(quoted)
    # Assert
    assert path == 'a\\b"c'


def test_unquote_c_style_octal_utf8() -> None:
    """Octal escapes of UTF-8 bytes decode to the non-ASCII character."""
    # Arrange
    quoted = '"docs/caf\\303\\251 notes.md"'
    # Act
    path = UNQUOTE(quoted)
    # Assert
    assert path == "docs/café notes.md"


def test_unquote_c_style_invalid_utf8_uses_surrogateescape() -> None:
    """A byte that is not valid UTF-8 survives as a surrogate escape."""
    # Arrange
    quoted = '"bad\\377.bin"'
    # Act
    path = UNQUOTE(quoted)
    # Assert
    assert path == "bad\udcff.bin"
    assert path.encode("utf-8", "surrogateescape") == b"bad\xff.bin"


@pytest.mark.parametrize(
    "quoted",
    ['"a\\qb"', '"a\\30"', '"a\\477"', '"abc', '"abc\\"', '"a"b"', '"abc\\', 'abc"'],
    ids=[
        "unknown-escape",
        "truncated-octal",
        "octal-above-3",
        "missing-quote",
        "escaped-final-quote",
        "text-after-quote",
        "trailing-backslash",
        "no-opening-quote",
    ],
)
def test_unquote_c_style_rejects_malformed(quoted: str) -> None:
    """Every malformed quoted form raises ``DiffParseError``, a ``SourceError``."""
    # Arrange
    expected = sources.DiffParseError
    # Act
    with pytest.raises(expected) as caught:
        UNQUOTE(quoted)
    # Assert
    assert isinstance(caught.value, sources.SourceError)


@given(st.binary(max_size=40))
def test_unquote_round_trip_property(raw: bytes) -> None:
    """Quoting any byte string and unquoting it returns the same bytes."""
    # Arrange
    quoted = cq_lookup(raw)
    # Act
    path = UNQUOTE(quoted)
    # Assert
    assert path.encode("utf-8", "surrogateescape") == raw


def test_diff_parsing_quoted_plus_header() -> None:
    """A quoted ``+++`` name is unquoted and keeps its added lines."""
    # Arrange
    diff = plus_diff('+++ "b/dir/caf\\303\\251 \\"x\\".md"')
    # Act
    changes = sources.parse_diff(diff)
    # Assert
    assert changes == [sources.FileChange('dir/café "x".md', ((1, "hello"),))]


def test_diff_parsing_quoted_rename_target() -> None:
    """A quoted ``rename to`` target is unquoted."""
    # Arrange
    diff = "\n".join(
        [
            'diff --git "a/old\\tname" "b/new\\tname"',
            "similarity index 100%",
            'rename from "old\\tname"',
            'rename to "new\\tname"',
        ]
    )
    # Act
    changes = sources.parse_diff(diff)
    # Assert
    assert changes == [sources.FileChange("new\tname", ())]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        (
            'Binary files "a/img\\303\\251.png" and "b/img\\303\\251.png" differ',
            [sources.FileChange("imgé.png", ())],
        ),
        (
            "Binary files a/my img.png and b/my img.png differ",
            [sources.FileChange("my img.png", ())],
        ),
        ('Binary files "a/img\\303\\251.png" and /dev/null differ', []),
    ],
    ids=["both-quoted", "unquoted", "b-side-dev-null"],
)
def test_diff_parsing_quoted_binary_header(
    line: str, expected: list[sources.FileChange]
) -> None:
    """The binary header yields the quoted or unquoted new side, or nothing."""
    # Arrange
    diff = "\n".join(["diff --git a/img b/img", line])
    # Act
    changes = sources.parse_diff(diff)
    # Assert
    assert changes == expected


def test_diff_parsing_strips_trailing_tab() -> None:
    """One trailing tab after an unquoted ``+++`` name is removed."""
    # Arrange
    diff = plus_diff("+++ b/my notes.md\t")
    # Act
    changes = sources.parse_diff(diff)
    # Assert
    assert changes == [sources.FileChange("my notes.md", ((1, "hello"),))]


@pytest.mark.parametrize(
    "header",
    [
        '+++ "b/abc',
        'rename to "new\\qname"',
        'Binary files "a/x" and "b/x\\4 differ',
        '+++ "a/wrong-side"',
    ],
    ids=["plus", "rename", "binary", "plus-without-b-prefix"],
)
def test_diff_parsing_malformed_quoted_header_raises(header: str) -> None:
    """A malformed quoted name in any file header raises ``DiffParseError``."""
    # Arrange
    diff = "\n".join(["diff --git a/x b/x", header])
    # Act / Assert
    with pytest.raises(sources.DiffParseError):
        sources.parse_diff(diff)
