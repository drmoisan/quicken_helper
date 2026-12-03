"""Owner-pattern and commit-identity rules, and the scan functions that apply all rules.

``rule_prv011`` and ``rule_prv012`` work on owner-supplied patterns and commit
metadata; the scan functions apply the generic rules of ``scripts.privacy.rules`` and
these two rules to one line (``scan_line``), one path (``scan_path``), one blob
(``scan_blob``), or one commit message (``scan_message``). Like the generic rules, no
function here stores or returns a matched value, and the module holds no mutable state.
"""

from __future__ import annotations

import re
from dataclasses import replace

from scripts.privacy.rules import (
    PUBLIC_HANDLE,
    PUBLIC_TOKENS,
    Finding,
    content_finding,
    rule_prv001,
    rule_prv002,
    rule_prv003,
    rule_prv004,
    rule_prv005,
    rule_prv006,
    rule_prv007,
    rule_prv008,
    rule_prv009,
    rule_prv010,
)

# PRV011 and PRV012: owner patterns and commit identities.
PRV011 = ("PRV011", "owner-pattern")
PRV012 = ("PRV012", "commit-identity")
_HANDLE_GUARD_BEFORE = r"(?<![A-Za-z0-9_-])"
_HANDLE_GUARD_AFTER = r"(?![A-Za-z0-9_-])"
NOREPLY_ADDRESS = "noreply@github.com"
NOREPLY_DOMAIN_SUFFIX = "@users.noreply.github.com"
# A blob with a NUL byte within this many leading bytes is binary.
BINARY_PROBE_BYTES = 8192


def _public_spans(
    text: str, public_handle: str, public_tokens: tuple[str, ...]
) -> list[tuple[int, int]]:
    """Return the spans of public-token occurrences on a line.

    Args:
        text: The line text.
        public_handle: The public handle, matched case-insensitively as a whole token
            (not preceded or followed by a letter, digit, ``_``, or ``-``).
        public_tokens: Further public tokens, matched case-insensitively anywhere.

    Returns:
        ``(start, end)`` offsets of every occurrence.
    """
    spans: list[tuple[int, int]] = []
    if public_handle:
        guarded = _HANDLE_GUARD_BEFORE + re.escape(public_handle) + _HANDLE_GUARD_AFTER
        spans.extend(m.span() for m in re.finditer(guarded, text, re.IGNORECASE))
    # Every occurrence of every non-empty token is an allowed span.
    for token in (t for t in public_tokens if t):
        spans.extend(
            m.span() for m in re.finditer(re.escape(token), text, re.IGNORECASE)
        )
    return spans


def rule_prv011(
    path: str,
    line_number: int,
    text: str,
    patterns: tuple[str, ...] | list[str],
    public_handle: str = PUBLIC_HANDLE,
    public_tokens: tuple[str, ...] = PUBLIC_TOKENS,
) -> list[Finding]:
    """Report owner-pattern matches that do not lie wholly inside a public token.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.
        patterns: Owner patterns, each matched as a case-insensitive literal.
        public_handle: Public handle allowed as a whole token; injected by tests.
        public_tokens: Further allowed public tokens; injected by tests.

    Returns:
        One finding per unsuppressed match; a match that only partly overlaps a token
        occurrence is reported.
    """
    spans = _public_spans(text, public_handle, public_tokens)
    findings: list[Finding] = []
    # Match each literal pattern and drop matches contained in an allowed span.
    for pattern in (p for p in patterns if p):
        # Visit every case-insensitive occurrence of this pattern on the line.
        for m in re.finditer(re.escape(pattern), text, re.IGNORECASE):
            if not any(s <= m.start() and m.end() <= e for s, e in spans):
                findings.append(
                    content_finding(PRV011, path, line_number, text, *m.span())
                )
    return findings


def _noreply(email: str) -> bool:
    """Return whether a commit e-mail is a GitHub noreply identity.

    Args:
        email: The author or committer e-mail.

    Returns:
        ``True`` for ``noreply@github.com`` or an address at
        ``users.noreply.github.com`` (case-insensitive).
    """
    lowered = email.lower()
    return lowered == NOREPLY_ADDRESS or lowered.endswith(NOREPLY_DOMAIN_SUFFIX)


def rule_prv012(sha: str, author_email: str, committer_email: str) -> list[Finding]:
    """Report commit identities that are not GitHub noreply addresses.

    Args:
        sha: The commit SHA, reported in place of a path.
        author_email: The author e-mail of the commit.
        committer_email: The committer e-mail of the commit.

    Returns:
        One finding per non-noreply identity, with ``commit_field`` ``author`` or
        ``committer``, line and column 0, and the e-mail length.
    """
    identities = (("author", author_email), ("committer", committer_email))
    # Check the author and the committer independently; each can fail on its own.
    return [
        Finding(sha, 0, 0, PRV012[0], PRV012[1], len(email), "", field)
        for field, email in identities
        if not _noreply(email)
    ]


def is_binary(data: bytes) -> bool:
    """Return whether a blob is binary: a NUL byte within the probe window.

    Args:
        data: The blob bytes.

    Returns:
        ``True`` when a NUL byte occurs in the first ``BINARY_PROBE_BYTES`` bytes.
    """
    return b"\x00" in data[:BINARY_PROBE_BYTES]


def scan_line(
    path: str, line_number: int, text: str, patterns: tuple[str, ...] | list[str]
) -> list[Finding]:
    """Apply every content rule (PRV001 to PRV007, PRV010, PRV011) to one line.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.
        patterns: Owner patterns for PRV011; empty when none are supplied.

    Returns:
        The findings of all content rules, in rule order.
    """
    content_rules = (
        rule_prv001,
        rule_prv002,
        rule_prv003,
        rule_prv004,
        rule_prv005,
        rule_prv006,
        rule_prv007,
        rule_prv010,
    )
    # Run the generic content rules in identifier order, then the owner-pattern rule.
    findings = [f for rule in content_rules for f in rule(path, line_number, text)]
    return findings + rule_prv011(path, line_number, text, patterns)


def scan_path(path: str) -> list[Finding]:
    """Apply the path rules (PRV008, PRV009) to one path.

    Args:
        path: Repository-relative POSIX path.

    Returns:
        The path findings.
    """
    return rule_prv008(path) + rule_prv009(path)


def split_lines(text: str) -> list[str]:
    """Split decoded blob text into lines the way git numbers them.

    Args:
        text: The decoded blob text.

    Returns:
        Lines without terminators: split on LF, one trailing CR removed per line, and
        no extra empty line after a final terminator.
    """
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    # Drop the CR of a CRLF terminator so hashes match the line text.
    return [line[:-1] if line.endswith("\r") else line for line in lines]


def scan_blob(
    path: str, data: bytes, patterns: tuple[str, ...] | list[str]
) -> list[Finding]:
    """Scan one file: path rules always, content rules on every line unless binary.

    Args:
        path: Repository-relative POSIX path.
        data: The file bytes; decoded as UTF-8 with ``surrogateescape``.
        patterns: Owner patterns for PRV011.

    Returns:
        The path findings followed by the content findings in line order.
    """
    findings = scan_path(path)
    if is_binary(data):
        return findings
    text = data.decode("utf-8", "surrogateescape")
    # Number lines from 1 and apply every content rule to each.
    for number, line in enumerate(split_lines(text), 1):
        findings.extend(scan_line(path, number, line, patterns))
    return findings


def scan_message(
    sha: str, message: str, patterns: tuple[str, ...] | list[str]
) -> list[Finding]:
    """Scan a commit message with PRV002, PRV006, PRV007, and PRV011.

    Args:
        sha: The commit SHA, reported in place of a path.
        message: The full commit message.
        patterns: Owner patterns for PRV011.

    Returns:
        Findings with ``commit_field`` ``message`` and 1-based message line numbers.
    """
    findings: list[Finding] = []
    # Apply the message rules line by line and mark each finding as a message finding.
    for number, line in enumerate(message.splitlines(), 1):
        hits = (
            rule_prv002(sha, number, line)
            + rule_prv006(sha, number, line)
            + rule_prv007(sha, number, line)
            + rule_prv011(sha, number, line, patterns)
        )
        findings.extend(replace(f, commit_field="message") for f in hits)
    return findings
