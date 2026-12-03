"""Value-free baseline of accepted findings in push-down managed files.

The baseline lists findings that cannot be fixed in this repository because the file
is maintained by the harness push-down. Each entry names a path, a rule, and the
SHA-256 of the whole line, never the matched value. Entries are limited to paths that
are keys of ``.push-down-manifest.json`` and to rules PRV001 to PRV011 (never PRV012), so
the baseline cannot become a general escape route: an owner-pattern (PRV011) entry is
accepted only for a push-down managed path, like every other entry. An entry that
matches no finding is stale.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import cast

from scripts.privacy.rules import Finding

SCHEMA_VERSION = 1
BASELINE_ACTION = "fix in the source repository of the push-down"
BASELINE_RULES = frozenset(f"PRV{n:03d}" for n in range(1, 12))
_ENTRY_FIELDS = {
    "path": str,
    "line": int,
    "rule": str,
    "line_sha256": str,
    "action": str,
}
_SHA256 = re.compile(r"[0-9a-f]{64}")


class BaselineError(ValueError):
    """Raised for an unreadable, malformed, or disallowed baseline or manifest."""


@dataclass(frozen=True)
class BaselineEntry:
    """One accepted finding, identified by path, rule, and whole-line hash.

    Attributes:
        path: Repository-relative path; a key of the push-down manifest.
        line: Line number at the time the entry was written (informative only).
        rule: Rule identifier, PRV001 to PRV011.
        line_sha256: Lowercase hex SHA-256 of the line text without its terminator.
        action: The required follow-up action text.
    """

    path: str
    line: int
    rule: str
    line_sha256: str
    action: str


@dataclass(frozen=True)
class BaselineResult:
    """Outcome of applying the baseline to a scan's findings.

    Attributes:
        unbaselined: Findings that no entry matches, in scan order.
        baselined_count: Number of findings suppressed by an entry.
        stale: Entries that matched no finding, in baseline order.
    """

    unbaselined: tuple[Finding, ...]
    baselined_count: int
    stale: tuple[BaselineEntry, ...]


def _parse_json(text: str, what: str) -> object:
    """Parse JSON text or raise ``BaselineError`` naming the document.

    Args:
        text: The JSON text.
        what: The document name used in the error message.

    Returns:
        The parsed value.

    Raises:
        BaselineError: When the text is not valid JSON.
    """
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise BaselineError(f"{what} is not valid JSON: {error.msg}") from error


def _as_object(value: object) -> dict[str, object] | None:
    """Return a parsed JSON object with string keys, or ``None`` for other values.

    Args:
        value: A parsed JSON value.

    Returns:
        The value typed as an object, or ``None`` when it is not a JSON object.
    """
    return cast("dict[str, object]", value) if isinstance(value, dict) else None


def manifest_keys(text: str) -> frozenset[str]:
    """Return the file keys of the push-down manifest.

    Args:
        text: The text of ``.push-down-manifest.json``.

    Returns:
        The keys of its ``files`` object.

    Raises:
        BaselineError: When the text is not JSON or has no ``files`` object.
    """
    data = _as_object(_parse_json(text, "push-down manifest"))
    files = _as_object(data.get("files")) if data is not None else None
    if files is None:
        raise BaselineError("push-down manifest has no files object")
    return frozenset(files)


def _entry(raw: object, index: int, manifest: frozenset[str]) -> BaselineEntry:
    """Validate one raw baseline entry and convert it.

    Args:
        raw: The parsed entry.
        index: The entry position, used in error messages.
        manifest: The push-down manifest keys.

    Returns:
        The validated entry.

    Raises:
        BaselineError: For a missing or mistyped field, a malformed hash, a wrong
            action, an unknown or never-baselined rule, or a non-manifest path.
    """
    fields = _as_object(raw)
    if fields is None:
        raise BaselineError(f"entry {index} is not an object")
    # Every field must be present with its type; booleans are not line numbers.
    for name, kind in _ENTRY_FIELDS.items():
        value = fields.get(name)
        if not isinstance(value, kind) or isinstance(value, bool):
            raise BaselineError(f"entry {index} field {name} is missing or invalid")
    entry = BaselineEntry(
        cast("str", fields["path"]),
        cast("int", fields["line"]),
        cast("str", fields["rule"]),
        cast("str", fields["line_sha256"]),
        cast("str", fields["action"]),
    )
    # Content checks follow the type checks, from the hash to the anti-escape limits.
    if not _SHA256.fullmatch(entry.line_sha256):
        raise BaselineError(f"entry {index} line_sha256 is not a lowercase SHA-256")
    if entry.action != BASELINE_ACTION:
        raise BaselineError(f"entry {index} action is not the required action")
    if entry.rule not in BASELINE_RULES:
        raise BaselineError(f"entry {index} rule cannot be baselined")
    if entry.path not in manifest:
        raise BaselineError(f"entry {index} path is not a push-down manifest key")
    return entry


def load_baseline(text: str, manifest: frozenset[str]) -> list[BaselineEntry]:
    """Parse and validate the baseline file.

    Args:
        text: The text of ``config/privacy-baseline.json``.
        manifest: The push-down manifest keys that entries may name.

    Returns:
        The entries in file order.

    Raises:
        BaselineError: When the document or any entry is invalid.
    """
    data = _as_object(_parse_json(text, "privacy baseline"))
    if data is None or data.get("schema_version") != SCHEMA_VERSION:
        raise BaselineError(f"privacy baseline schema_version must be {SCHEMA_VERSION}")
    raw_entries = data.get("entries")
    if not isinstance(raw_entries, list):
        raise BaselineError("privacy baseline has no entries list")
    entries = cast("list[object]", raw_entries)
    # Validate each entry in order so the first problem is reported by position.
    return [_entry(raw, index, manifest) for index, raw in enumerate(entries)]


def apply_baseline(
    findings: Iterable[Finding], entries: Iterable[BaselineEntry]
) -> BaselineResult:
    """Suppress findings that an entry matches and report entries that match nothing.

    Matching uses ``(path, rule, line_sha256)``; the entry's ``line`` is informative,
    so a moved line still matches.

    Args:
        findings: The findings of a scan.
        entries: The baseline entries.

    Returns:
        The unbaselined findings, the suppressed count, and the stale entries.
    """
    entry_list = list(entries)
    keys = {(e.path, e.rule, e.line_sha256) for e in entry_list}
    used: set[tuple[str, str, str]] = set()
    unbaselined: list[Finding] = []
    suppressed = 0
    # Split the findings into suppressed and reported, remembering which keys matched.
    for finding in findings:
        key = (finding.path, finding.rule_id, finding.line_sha256)
        if key in keys:
            used.add(key)
            suppressed += 1
        else:
            unbaselined.append(finding)
    # An entry whose key matched no finding is stale, including a changed line hash.
    stale = tuple(e for e in entry_list if (e.path, e.rule, e.line_sha256) not in used)
    return BaselineResult(tuple(unbaselined), suppressed, stale)
