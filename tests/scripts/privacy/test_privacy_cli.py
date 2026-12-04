"""Unit tests for ``scripts.privacy.check_private_data``: patterns, output, and main.

Sample values are assembled from short fragments at run time so the file holds no
literal value that the repository tree scan would flag. No temporary file is
created; file reads go through injected readers or a monkeypatched ``read_text``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from scripts.privacy import check_private_data as cli, rules, scan, sources
from scripts.privacy.baseline import BaselineEntry

B3_FILE_FORM = re.compile(r"^[^:]+:\d+:\d+: PRV0\d\d [a-z-]+ \[masked, \d+ chars\]$")
OWNER = "zq" + "vxw"


def luhn_number(body: str) -> str:
    """Return ``body`` completed with its Luhn check digit.

    Args:
        body: Decimal digits without the check digit.

    Returns:
        The Luhn-valid digit string.
    """
    total = 0
    # Double every second digit counted from the right of the completed number.
    for index, char in enumerate(reversed(body)):
        value = int(char) * (2 if index % 2 == 0 else 1)
        total += value - 9 if value > 9 else value
    return body + str((10 - total % 10) % 10)


def aba_number(body: str) -> str:
    """Return an 8-digit ``body`` completed with its ABA check digit.

    Args:
        body: Eight decimal digits with an assigned two-digit prefix.

    Returns:
        The 9-digit routing number.
    """
    weights = (3, 7, 1, 3, 7, 1, 3, 7)
    # Sum the weighted digits; the ninth digit makes the total a multiple of ten.
    partial = sum(w * int(c) for w, c in zip(weights, body, strict=True))
    return body + str((-partial) % 10)


# One synthetic sample per content rule: (rule, path, line prefix, sensitive sample).
# The PRV006 sample is the session identifier; the fixed link prefix shares letters
# with the rule name ``session-link`` and is public, so only the identifier is checked.
CONTENT_SAMPLES = [
    ("PRV001", "x.md", "v ", "/home/" + "alice" + "/repo"),
    ("PRV002", "x.md", "v ", "alice" + "@" + "corp.io"),
    ("PRV003", "x.md", "v ", luhn_number("4" + "1" * 14)),
    ("PRV004", "x.md", "v ", aba_number("02123456")),
    ("PRV005", "x.md", "v ", "-".join(["123", "45", "6789"])),
    ("PRV006", "x.md", "v https://claude" + ".ai/code/session_", "01Ab" + "Cd9Zq"),
    ("PRV007", "x.md", "v ", "gh" + "p_" + "A" * 36),
    ("PRV010", ".dev/a/b.md", "- Author: ", "Zed " + "Qorvan"),
    ("PRV011", "x.md", "v ", OWNER),
]


def substrings(sample: str, size: int = 4) -> set[str]:
    """Return every substring of ``sample`` with ``size`` characters.

    Args:
        sample: The sample text.
        size: The substring length.

    Returns:
        The set of substrings.
    """
    return {sample[i : i + size] for i in range(len(sample) - size + 1)}


@pytest.mark.parametrize(
    ("rule_id", "path", "prefix", "sample"),
    CONTENT_SAMPLES,
    ids=[case[0] for case in CONTENT_SAMPLES],
)
def test_report_masks_matched_values(
    rule_id: str, path: str, prefix: str, sample: str
) -> None:
    """A rendered finding has the B3 form and holds no 4-character part of the value."""
    # Arrange
    findings = [
        f
        for f in scan.scan_line(path, 3, prefix + sample, (OWNER,))
        if f.rule_id == rule_id
    ]
    # Act
    lines = [cli.render_finding(f) for f in findings]
    # Assert
    assert len(lines) == 1
    assert B3_FILE_FORM.match(lines[0]), lines[0]
    assert sample not in lines[0]
    assert not {part for part in substrings(sample) if part in lines[0]}


def test_render_commit_finding_form() -> None:
    """A commit finding renders the 12-character SHA, the field, and the length."""
    # Arrange
    finding = rules.Finding(
        "a1" * 20, 0, 0, "PRV012", "commit-identity", 17, "", "author"
    )
    # Act
    line = cli.render_finding(finding)
    # Assert
    assert (
        line
        == "commit " + "a1" * 6 + ": PRV012 commit-identity (author) [masked, 17 chars]"
    )


def test_render_stale_names_path_rule_and_action() -> None:
    """A stale entry renders its path, line, rule, and action, never its hash."""
    # Arrange
    digest = "ab" * 32
    entry = BaselineEntry("AGENTS.md", 7, "PRV008", digest, "fix upstream")
    # Act
    line = cli.render_stale(entry)
    # Assert
    assert line == "AGENTS.md:7: PRV008 stale baseline entry; fix upstream"
    assert digest not in line


def test_summary_reports_rule_counts_baselined_and_stale() -> None:
    """The summary holds every rule count (zeros included), baselined, and stale."""
    # Arrange
    counts = {"PRV001": 3, "PRV003": 1, "PRV009": 2, "PRV012": 4}
    findings = [
        rules.Finding("x.md", 1, 1, rule_id, "name", 1, "")
        for rule_id, count in counts.items()
        for _ in range(count)
    ]
    owner = cli.OwnerPatterns(("p1", "p2"), "environment")
    # Act
    summary = cli.render_summary(findings, 2, 1, owner)
    # Assert
    assert summary == (
        "PRV001=3 PRV002=0 PRV003=1 PRV004=0 PRV005=0 PRV006=0 PRV007=0 PRV008=0 "
        "PRV009=2 PRV010=0 PRV011=0 PRV012=4 baselined=2 stale=1; "
        "owner patterns: 2 loaded from environment"
    )


def reader_of(text: str | None) -> cli.ReadText:
    """Return a ``read_text`` double that returns ``text`` for any path.

    Args:
        text: The text to return, or ``None`` for an absent file.

    Returns:
        The reader.
    """

    def read(path: str) -> str | None:
        """Return the stored text regardless of ``path``."""
        del path
        return text

    return read


def test_owner_patterns_from_environment_only() -> None:
    """Patterns come from the environment when only the environment has them."""
    # Act
    owner = cli.load_owner_patterns(
        {cli.PATTERNS_VARIABLE: "p1\np2\n"}, reader_of(None), ".privacy-deny-patterns"
    )
    # Assert
    assert owner == cli.OwnerPatterns(("p1", "p2"), "environment")
    assert cli.render_owner_status(owner) == "owner patterns: 2 loaded from environment"


def test_owner_patterns_from_local_file_only() -> None:
    """Patterns come from the local file when the environment yields none."""
    # Arrange
    paths: list[str] = []

    def read(path: str) -> str | None:
        """Record the path and return two patterns with CRLF terminators."""
        paths.append(path)
        return "f1\r\nf2\r\n"

    # Act
    owner = cli.load_owner_patterns(
        {cli.PATTERNS_VARIABLE: " \n# c\n"}, read, "local.txt"
    )
    # Assert
    assert owner == cli.OwnerPatterns(("f1", "f2"), "local file")
    assert paths == ["local.txt"]


def test_owner_patterns_prefer_environment_when_both() -> None:
    """The environment wins and the local file is not read when both exist."""

    # Arrange
    def read(path: str) -> str | None:
        """Fail when the local file would be read."""
        raise AssertionError("local file must not be read: " + path)

    # Act
    owner = cli.load_owner_patterns({cli.PATTERNS_VARIABLE: "e1"}, read, "local.txt")
    # Assert
    assert owner == cli.OwnerPatterns(("e1",), "environment")


def test_owner_patterns_not_supplied() -> None:
    """No environment value and no file give no patterns and the generic-only text."""
    # Act
    owner = cli.load_owner_patterns({}, reader_of(None), "local.txt")
    # Assert
    assert owner == cli.OwnerPatterns((), None)
    assert (
        cli.render_owner_status(owner)
        == "owner patterns: not supplied; generic rules only"
    )


def test_owner_patterns_ignore_blank_and_comment_lines() -> None:
    """Blank lines, whitespace-only lines, and ``#`` lines are not patterns."""
    # Act
    owner = cli.load_owner_patterns(
        {}, reader_of("# heading\n\n   \n  k1  \n#k2\nk3"), "local.txt"
    )
    # Assert
    assert owner.patterns == ("k1", "k3")
    assert cli.load_owner_patterns({}, reader_of("# only\n\n"), "x").source is None


def test_read_repository_file_returns_text_or_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The reader returns UTF-8 text, and ``None`` when the file is absent."""

    # Arrange
    def fake_read_text(self: Path, encoding: str) -> str:
        """Return text for one known path and raise for any other path."""
        assert encoding == "utf-8"
        if self.as_posix() == "config/present.json":
            return "{}"
        raise FileNotFoundError(self.as_posix())

    monkeypatch.setattr(cli.Path, "read_text", fake_read_text)
    # Act
    present = cli.read_repository_file("config/present.json")
    absent = cli.read_repository_file("config/absent.json")
    # Assert
    assert (present, absent) == ("{}", None)


def test_gitignore_ignores_local_pattern_file() -> None:
    """The committed ``.gitignore`` ignores the local pattern and settings files."""
    # Arrange
    gitignore = Path(__file__).resolve().parents[3] / ".gitignore"
    # Act
    lines = gitignore.read_text(encoding="utf-8").splitlines()
    # Assert
    assert "/.privacy-deny-patterns" in lines
    assert "/.claude/settings.local.json" in lines


MANAGED = ".claude/skills/example/SKILL.md"
NOREPLY = "1+someone" + "@users.noreply.github.com"
EMAIL = "alice" + "@" + "corp.io"


class FakeReader:
    """In-memory ``RepositoryReader``: canned paths, blobs, changes, and commits.

    Attributes:
        blobs: Blob bytes by tracked path; the keys are the tracked paths.
        staged: The staged changes.
        ranged: The range changes.
        commit_list: The commits of the range.
        error: An exception raised by every method when set.
        ranges: The ``(base, head)`` pairs received by range methods.
    """

    def __init__(
        self,
        blobs: dict[str, bytes] | None = None,
        staged: list[sources.FileChange] | None = None,
        ranged: list[sources.FileChange] | None = None,
        commit_list: list[sources.CommitInfo] | None = None,
        error: sources.SourceError | None = None,
    ) -> None:
        """Store the canned values.

        Args:
            blobs: Blob bytes by tracked path.
            staged: The staged changes.
            ranged: The range changes.
            commit_list: The commits of the range.
            error: An exception for every method to raise.
        """
        self.blobs = blobs or {}
        self.staged = staged or []
        self.ranged = ranged or []
        self.commit_list = commit_list or []
        self.error = error
        self.ranges: list[tuple[str, str]] = []

    def _check(self) -> None:
        """Raise the configured error, if any; no return value."""
        if self.error is not None:
            raise self.error

    def tracked_paths(self) -> list[str]:
        """Return the tracked paths."""
        self._check()
        return list(self.blobs)

    def read_blob(self, path: str) -> bytes:
        """Return the blob of ``path``."""
        return self.blobs[path]

    def staged_changes(self) -> list[sources.FileChange]:
        """Return the staged changes."""
        self._check()
        return self.staged

    def range_changes(self, base: str, head: str) -> list[sources.FileChange]:
        """Record the range and return the range changes."""
        self.ranges.append((base, head))
        return self.ranged

    def commits(self, base: str, head: str) -> list[sources.CommitInfo]:
        """Record the range and return the commits."""
        self.ranges.append((base, head))
        return self.commit_list


def baseline_text(*entries: dict[str, object]) -> str:
    """Return baseline JSON text holding ``entries``.

    Args:
        *entries: Raw entries.

    Returns:
        The JSON text.
    """
    return json.dumps({"schema_version": 1, "entries": list(entries)})


def entry_raw(**overrides: object) -> dict[str, object]:
    """Return a valid raw baseline entry for ``MANAGED`` with overrides applied.

    Args:
        **overrides: Field values to replace.

    Returns:
        The raw entry.
    """
    raw: dict[str, object] = {
        "path": MANAGED,
        "line": 1,
        "rule": "PRV002",
        "line_sha256": rules.line_sha256("v " + EMAIL),
        "action": "fix in the source repository of the push-down",
    }
    raw.update(overrides)
    return raw


def texts(baseline: str | None = None) -> dict[str, str | None]:
    """Return the in-memory repository files: manifest, baseline, and pattern file.

    Args:
        baseline: The baseline text; ``None`` gives an empty valid baseline.

    Returns:
        Text by path; the local pattern file is absent.
    """
    return {
        ".push-down-manifest.json": json.dumps({"files": {MANAGED: {}}}),
        "config/privacy-baseline.json": (
            baseline_text() if baseline is None else baseline
        ),
    }


def run(
    argv: list[str],
    reader: FakeReader,
    files: dict[str, str | None] | None = None,
    environ: dict[str, str] | None = None,
) -> int:
    """Call ``main`` with in-memory collaborators.

    Args:
        argv: The command-line arguments.
        reader: The fake repository reader.
        files: Repository files by path; defaults to ``texts()``.
        environ: The environment; defaults to one owner pattern.

    Returns:
        The exit code.
    """
    store = texts() if files is None else files
    env = {cli.PATTERNS_VARIABLE: OWNER} if environ is None else environ
    return cli.main(argv, env, store.get, reader)


TREE = ["--mode", "tree"]
RANGE = ["--mode", "range", "--base", "b1", "--head", "h2"]


def test_main_returns_zero_when_clean(capsys: pytest.CaptureFixture[str]) -> None:
    """A clean tree exits 0 and prints only the summary line."""
    # Act
    code = run(TREE, FakeReader({"docs/a.md": b"clean text\n"}))
    # Assert
    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out == [
        cli.render_summary([], 0, 0, cli.OwnerPatterns((OWNER,), "environment"))
    ]


def test_main_returns_one_for_unbaselined_finding(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An unbaselined finding exits 1 and is printed masked."""
    # Act
    code = run(TREE, FakeReader({"docs/a.md": ("v " + EMAIL + "\n").encode()}))
    # Assert
    out = capsys.readouterr().out
    assert code == 1
    assert "docs/a.md:1:3: PRV002 email-address [masked, 13 chars]" in out
    assert EMAIL not in out


def test_main_returns_one_for_stale_entry(capsys: pytest.CaptureFixture[str]) -> None:
    """A baseline entry that matches nothing exits 1 and is reported as stale."""
    # Arrange
    files = texts(baseline_text(entry_raw()))
    # Act
    code = run(TREE, FakeReader({MANAGED: b"clean\n"}), files)
    # Assert
    out = capsys.readouterr().out
    assert code == 1
    assert MANAGED + ":1: PRV002 stale baseline entry" in out
    assert "stale=1" in out


def test_main_baseline_suppresses_managed_finding(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A matching baseline entry suppresses the finding: exit 0, ``baselined=1``."""
    # Arrange
    files = texts(baseline_text(entry_raw()))
    # Act
    code = run(TREE, FakeReader({MANAGED: ("v " + EMAIL).encode()}), files)
    # Assert
    assert code == 0
    assert "baselined=1 stale=0" in capsys.readouterr().out


# Each error case: command line, repository files, and reader; every one exits 2.
_ERROR_CASES = {
    "unknown mode": (["--mode", "bogus"], texts(), FakeReader()),
    "range without base": (["--mode", "range", "--head", "h"], texts(), FakeReader()),
    "range without head": (["--mode", "range", "--base", "b"], texts(), FakeReader()),
    "git not found": (TREE, texts(), FakeReader(error=sources.GitNotFoundError("x"))),
    "git command": (TREE, texts(), FakeReader(error=sources.GitCommandError("ls", 1))),
    "diff parse": (TREE, texts(), FakeReader(error=sources.DiffParseError("x"))),
    "unreadable baseline": (
        TREE,
        {**texts(), "config/privacy-baseline.json": None},
        FakeReader(),
    ),
    "missing manifest": (
        TREE,
        {**texts(), ".push-down-manifest.json": None},
        FakeReader(),
    ),
    "invalid baseline": (TREE, texts("{bad"), FakeReader()),
    "non-manifest entry": (
        TREE,
        texts(baseline_text(entry_raw(path="docs/a.md"))),
        FakeReader(),
    ),
    "PRV011 entry": (
        TREE,
        texts(baseline_text(entry_raw(rule="PRV011", path="docs/a.md"))),
        FakeReader(),
    ),
    "PRV012 entry": (
        TREE,
        texts(baseline_text(entry_raw(rule="PRV012"))),
        FakeReader(),
    ),
}


@pytest.mark.parametrize(
    ("argv", "files", "reader"), list(_ERROR_CASES.values()), ids=list(_ERROR_CASES)
)
def test_main_returns_two_for_errors(
    argv: list[str],
    files: dict[str, str | None],
    reader: FakeReader,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Usage, git, and baseline errors exit 2 with one error line on stderr."""
    # Act
    code = run(argv, reader, files)
    # Assert
    assert code == 2
    assert capsys.readouterr().err.startswith("error: ")


def test_not_supplied_warning_does_not_change_exit(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Without owner patterns the scan still exits 0 and warns on stderr."""
    # Act
    code = run(TREE, FakeReader({"docs/a.md": b"clean\n"}), environ={})
    # Assert
    captured = capsys.readouterr()
    assert code == 0
    assert captured.out.rstrip().endswith("; " + cli.NOT_SUPPLIED)
    assert captured.err == "warning: " + cli.NOT_SUPPLIED + "\n"


def test_staged_mode_scans_added_lines_and_paths(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Staged mode applies content rules to added lines and path rules to paths."""
    # Arrange
    reader = FakeReader(
        staged=[
            sources.FileChange("docs/a.md", ((5, "v " + EMAIL), (6, "ok"))),
            sources.FileChange("data/x.qif", ()),
        ]
    )
    # Act
    code = run(["--mode", "staged"], reader)
    # Assert
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert out[:2] == [
        "docs/a.md:5:3: PRV002 email-address [masked, 13 chars]",
        "data/x.qif:0:0: PRV009 financial-data-file [masked, 10 chars]",
    ]


def test_tree_mode_scans_every_line_and_path(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Tree mode scans every line of every tracked blob and every tracked path."""
    # Arrange
    blob = ("a " + OWNER + "\nclean\nb " + EMAIL + "\n").encode()
    reader = FakeReader({"docs/a.md": blob, "logs/run.log": b"clean\n"})
    # Act
    code = run(TREE, reader)
    # Assert
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert [line.split(" [")[0] for line in out[:3]] == [
        "docs/a.md:1:3: PRV011 owner-pattern",
        "docs/a.md:3:3: PRV002 email-address",
        "logs/run.log:0:0: PRV008 forbidden-generated-file",
    ]


def test_range_mode_scans_lines_messages_and_identities(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Range mode scans added lines, commit messages, and both identities."""
    # Arrange
    sha = "c3" * 20
    message = "Subject\n\nsee https://claude" + ".ai/code/session_" + "01AbCd"
    reader = FakeReader(
        ranged=[sources.FileChange("docs/a.md", ((2, "v " + EMAIL),))],
        commit_list=[sources.CommitInfo(sha, EMAIL, NOREPLY, message)],
    )
    # Act
    code = run(RANGE, reader)
    # Assert
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert reader.ranges == [("b1", "h2"), ("b1", "h2")]
    assert [line.split(" [")[0] for line in out[:3]] == [
        "docs/a.md:2:3: PRV002 email-address",
        "commit " + sha[:12] + ": PRV006 session-link (message)",
        "commit " + sha[:12] + ": PRV012 commit-identity (author)",
    ]


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("data/export.qif", "data/export.qif:0:0: PRV009 financial-data-file"),
        (".coverage", ".coverage:0:0: PRV008 forbidden-generated-file"),
    ],
)
def test_range_mode_applies_path_rules(
    path: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """A range change to a financial or generated file gives one line-zero finding."""
    # Act
    code = run(RANGE, FakeReader(ranged=[sources.FileChange(path, ())]))
    # Assert
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert [line.split(" [")[0] for line in out[:-1]] == [expected]


@pytest.mark.parametrize(
    ("author", "committer", "expected"),
    [(EMAIL, NOREPLY, 1), (NOREPLY, EMAIL, 1), (NOREPLY, NOREPLY, 0)],
    ids=["author", "committer", "both-noreply"],
)
def test_range_mode_identity_exit_codes(
    author: str, committer: str, expected: int
) -> None:
    """A non-noreply author or committer exits 1; two noreply identities exit 0."""
    # Arrange
    reader = FakeReader(
        commit_list=[sources.CommitInfo("d4" * 20, author, committer, "ok")]
    )
    # Act
    code = run(RANGE, reader)
    # Assert
    assert code == expected


def absent(name: str) -> str | None:
    """Return ``None`` for any name: no executable found, or no file present.

    Args:
        name: The executable name or file path (unused by design).

    Returns:
        ``None``.
    """
    del name
    return None


def test_main_uses_default_collaborators(monkeypatch: pytest.MonkeyPatch) -> None:
    """Defaults: ``sys.argv``, ``os.environ``, and a real reader without git: exit 2."""
    # Arrange
    monkeypatch.setattr(cli.sys, "argv", ["check_private_data", "--mode", "tree"])
    monkeypatch.setenv(cli.PATTERNS_VARIABLE, OWNER)
    monkeypatch.setattr(sources.shutil, "which", absent)
    # Act
    code = cli.main(read_text=texts().get)
    # Assert
    assert code == 2


def test_main_defaults_read_repository_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without ``read_text`` the default reader is used: a missing manifest exits 2."""
    # Arrange
    monkeypatch.setattr(cli, "read_repository_file", absent)
    # Act
    code = cli.main(TREE, {}, None, FakeReader())
    # Assert
    assert code == 2


def owner_entry_files() -> dict[str, str | None]:
    """Return repository files whose baseline holds one PRV011 entry for ``MANAGED``.

    Returns:
        Text by path; the entry hashes the line ``v`` followed by the owner pattern.
    """
    digest = rules.line_sha256("v " + OWNER)
    return texts(baseline_text(entry_raw(rule="PRV011", line_sha256=digest)))


def test_prv011_entry_suppresses_owner_finding(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A PRV011 entry for a push-down path suppresses the owner finding on its line."""
    # Act
    code = run(
        TREE, FakeReader({MANAGED: ("v " + OWNER).encode()}), owner_entry_files()
    )
    # Assert
    assert code == 0
    assert "PRV011=0 PRV012=0 baselined=1 stale=0" in capsys.readouterr().out


def test_prv011_entry_not_stale_without_owner_patterns(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Without owner patterns an unmatched PRV011 entry is not reported as stale."""
    # Act
    code = run(
        TREE, FakeReader({MANAGED: ("v " + OWNER).encode()}), owner_entry_files(), {}
    )
    # Assert
    assert code == 0
    assert "baselined=0 stale=0" in capsys.readouterr().out


def test_prv011_entry_stale_with_owner_patterns(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """With owner patterns loaded, an unmatched PRV011 entry is stale: exit 1."""
    # Act
    code = run(TREE, FakeReader({MANAGED: b"clean"}), owner_entry_files())
    # Assert
    assert code == 1
    assert MANAGED + ":1: PRV011 stale baseline entry" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [["--mode", "staged"], RANGE], ids=["staged", "range"])
def test_diff_modes_do_not_report_stale_entries(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    """Staged and range modes see changed lines only, so unmatched entries are not stale."""
    # Act
    code = run(argv, FakeReader(), texts(baseline_text(entry_raw())))
    # Assert
    assert code == 0
    assert "stale=0" in capsys.readouterr().out
