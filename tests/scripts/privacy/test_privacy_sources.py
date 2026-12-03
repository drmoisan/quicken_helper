"""Unit tests for ``scripts.privacy.sources``: git argument lists and output parsing.

A fake runner records argument lists and returns canned text, and the default runner
is exercised with the module's process-run function and ``shutil.which``
monkeypatched, so no real git process starts.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import pytest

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


@pytest.mark.parametrize(
    ("method", "call_args", "expected"),
    [
        ("tracked_paths", (), ["ls-files", "-z"]),
        ("read_blob", ("docs/a.md",), ["cat-file", "blob", ":docs/a.md"]),
        ("staged_changes", (), ["diff", "--cached", "-U0"]),
        ("range_changes", ("b1", "h2"), ["diff", "-U0", "b1...h2"]),
        (
            "commits",
            ("b1", "h2"),
            ["log", "--format=%H%x00%ae%x00%ce%x00%B%x1e", "b1..h2"],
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
    """The default runner starts the resolved git path and decodes stdout."""
    # Arrange
    run = FakeRun(FakeCompleted(0, b"ok\xff"))
    monkeypatch.setattr(sources.shutil, "which", which_found)
    monkeypatch.setattr(sources.subprocess, "run", run)
    # Act
    output = sources.default_runner(["ls-files", "-z"])
    # Assert
    assert run.calls == [
        (["/usr/bin/git", "ls-files", "-z"], {"capture_output": True, "check": False})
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
