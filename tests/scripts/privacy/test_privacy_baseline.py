"""Unit tests for ``scripts.privacy.baseline``: loading, validation, and matching.

All inputs are in-memory JSON text and ``Finding`` values; no file is read.
"""

from __future__ import annotations

import json

import pytest

from scripts.privacy import baseline
from scripts.privacy.rules import Finding, line_sha256

PATH = ".claude/skills/example/SKILL.md"
MANIFEST = frozenset({PATH, "AGENTS.md"})
LINE_HASH = line_sha256("example line text")
ACTION = "fix in the source repository of the push-down"


def entry_dict(**overrides: object) -> dict[str, object]:
    """Return a valid raw baseline entry with the given fields replaced.

    Args:
        **overrides: Field values to replace in the valid entry.

    Returns:
        The raw entry as a JSON-ready dictionary.
    """
    raw: dict[str, object] = {
        "path": PATH,
        "line": 4,
        "rule": "PRV008",
        "line_sha256": LINE_HASH,
        "action": ACTION,
    }
    raw.update(overrides)
    return raw


def document(*entries: object, schema_version: object = 1) -> str:
    """Return baseline JSON text with the given entries.

    Args:
        *entries: The raw entries.
        schema_version: The schema version value to write.

    Returns:
        The JSON text.
    """
    return json.dumps({"schema_version": schema_version, "entries": list(entries)})


def finding(line: int = 4, digest: str = LINE_HASH, rule: str = "PRV008") -> Finding:
    """Return a finding on ``PATH`` with the given line, hash, and rule.

    Args:
        line: The line number.
        digest: The whole-line SHA-256.
        rule: The rule identifier.

    Returns:
        The finding.
    """
    return Finding(PATH, line, 1, rule, "absolute-user-path", 10, digest)


def entry(**overrides: object) -> baseline.BaselineEntry:
    """Return a loaded entry built from ``entry_dict`` with the overrides.

    Args:
        **overrides: Field values to replace.

    Returns:
        The validated entry.
    """
    return baseline.load_baseline(document(entry_dict(**overrides)), MANIFEST)[0]


def test_matching_entry_suppresses_finding() -> None:
    """A finding whose path, rule, and hash match an entry is suppressed."""
    # Arrange
    entries = [entry()]
    # Act
    result = baseline.apply_baseline([finding()], entries)
    # Assert
    assert result == baseline.BaselineResult((), 1, ())


def test_entry_with_different_line_still_suppresses_finding() -> None:
    """The entry ``line`` is informative: a moved line still matches."""
    # Arrange
    entries = [entry(line=4)]
    # Act
    result = baseline.apply_baseline([finding(line=40)], entries)
    # Assert
    assert result.unbaselined == ()
    assert result.baselined_count == 1
    assert result.stale == ()


def test_changed_line_hash_reports_stale_and_unbaselined() -> None:
    """A changed line hash leaves the finding reported and the entry stale."""
    # Arrange
    entries = [entry()]
    changed = finding(digest=line_sha256("edited line text"))
    other_rule = finding(rule="PRV009")
    # Act
    result = baseline.apply_baseline([changed, other_rule], entries)
    # Assert
    assert result.unbaselined == (changed, other_rule)
    assert result.baselined_count == 0
    assert result.stale == tuple(entries)


def test_unmatched_entry_is_stale() -> None:
    """An entry with no finding is stale; the finding of a used entry is not."""
    # Arrange
    used = entry()
    unused = entry(path="AGENTS.md")
    # Act
    result = baseline.apply_baseline([finding(), finding(line=9)], [used, unused])
    # Assert
    assert result == baseline.BaselineResult((), 2, (unused,))


def test_load_accepts_valid_baseline_in_order() -> None:
    """A valid document loads every entry in file order."""
    # Arrange
    text = document(entry_dict(), entry_dict(path="AGENTS.md", rule="PRV001"))
    # Act
    entries = baseline.load_baseline(text, MANIFEST)
    # Assert
    assert [(e.path, e.rule, e.line) for e in entries] == [
        (PATH, "PRV008", 4),
        ("AGENTS.md", "PRV001", 4),
    ]


# Each case breaks exactly one requirement of the document or of one entry.
_INVALID_DOCUMENTS = [
    ("non-manifest path", document(entry_dict(path="docs/other.md"))),
    ("malformed JSON", "{not json"),
    ("not an object", "[]"),
    ("no entries list", json.dumps({"schema_version": 1})),
    ("entry not an object", document("text")),
    (
        "PRV011 entry outside manifest",
        document(entry_dict(rule="PRV011", path="docs/a.md")),
    ),
    ("PRV012 entry", document(entry_dict(rule="PRV012"))),
    ("unknown rule", document(entry_dict(rule="PRV099"))),
    ("schema version 2", document(entry_dict(), schema_version=2)),
    ("bad hash", document(entry_dict(line_sha256=LINE_HASH.upper()))),
    ("short hash", document(entry_dict(line_sha256="ab12"))),
    ("wrong action", document(entry_dict(action="ignore"))),
    ("boolean line", document(entry_dict(line=True))),
    ("string line", document(entry_dict(line="4"))),
] + [
    # Drop each of the five required fields in turn.
    (f"missing {name}", document({k: v for k, v in entry_dict().items() if k != name}))
    for name in ("path", "line", "rule", "line_sha256", "action")
]


@pytest.mark.parametrize(
    "text",
    [text for _, text in _INVALID_DOCUMENTS],
    ids=[n for n, _ in _INVALID_DOCUMENTS],
)
def test_load_rejects_invalid_baseline(text: str) -> None:
    """Every invalid document or entry raises ``BaselineError``."""
    # Arrange, Act, and Assert
    with pytest.raises(baseline.BaselineError):
        baseline.load_baseline(text, MANIFEST)


def test_manifest_keys_reads_files_object() -> None:
    """``manifest_keys`` returns the keys of the ``files`` object."""
    # Arrange
    text = json.dumps({"schema_version": 1, "files": {PATH: {}, "AGENTS.md": {}}})
    # Act
    keys = baseline.manifest_keys(text)
    # Assert
    assert keys == MANIFEST


@pytest.mark.parametrize(
    "text", ["{bad", "[]", json.dumps({"files": []}), json.dumps({"other": {}})]
)
def test_manifest_keys_rejects_invalid_manifest(text: str) -> None:
    """Invalid JSON, a non-object, or a missing ``files`` object raises."""
    # Arrange, Act, and Assert
    with pytest.raises(baseline.BaselineError):
        baseline.manifest_keys(text)


def test_prv011_entry_accepted_for_push_down_path() -> None:
    """A PRV011 entry for a push-down manifest path loads and suppresses its finding."""
    # Arrange
    text = document(entry_dict(rule="PRV011"))
    # Act
    entries = baseline.load_baseline(text, MANIFEST)
    result = baseline.apply_baseline([finding(rule="PRV011")], entries)
    # Assert
    assert [(e.path, e.rule) for e in entries] == [(PATH, "PRV011")]
    assert result == baseline.BaselineResult((), 1, ())


def test_prv011_entry_rejected_for_repository_path() -> None:
    """A PRV011 entry for a repository-owned path (not a manifest key) is rejected."""
    # Arrange
    text = document(entry_dict(rule="PRV011", path="docs/owned.md"))
    # Act and Assert
    with pytest.raises(baseline.BaselineError, match="push-down manifest key"):
        baseline.load_baseline(text, MANIFEST)


def test_prv011_entry_with_changed_line_hash_is_stale() -> None:
    """A PRV011 entry whose line hash no longer matches is stale; the finding is reported."""
    # Arrange
    entries = [entry(rule="PRV011")]
    changed = finding(digest=line_sha256("edited line text"), rule="PRV011")
    # Act
    result = baseline.apply_baseline([changed], entries)
    # Assert
    assert result == baseline.BaselineResult((changed,), 0, tuple(entries))


def test_prv012_entry_rejected_for_push_down_path() -> None:
    """A PRV012 entry is rejected even for a push-down manifest path."""
    # Arrange
    text = document(entry_dict(rule="PRV012"))
    # Act and Assert
    with pytest.raises(baseline.BaselineError, match="cannot be baselined"):
        baseline.load_baseline(text, MANIFEST)
