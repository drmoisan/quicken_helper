"""Unit tests for ``scripts.privacy.scan``: PRV011, PRV012, and the scan functions.

Every sample value is assembled at run time from short fragments, so this file holds no
literal value that the repository tree scan would flag. The handle and tokens are
synthetic stand-ins for the committed allow-list.
"""

from __future__ import annotations

import pytest

from scripts.privacy import rules, scan

NAME = "ali" + "ce"
SESSION_PREFIX = "claude" + ".ai/code/" + "session_"
AUTHOR = "- Author: "


def ssn(area: str, group: str, serial: str) -> str:
    """Return a ``ddd-dd-dddd`` form assembled from its parts.

    Args:
        area: Three digits.
        group: Two digits.
        serial: Four digits.

    Returns:
        The joined form.
    """
    return "-".join([area, group, serial])


def ids(findings: list[rules.Finding]) -> list[str]:
    """Return the rule IDs of ``findings`` in order.

    Args:
        findings: Findings returned by a rule.

    Returns:
        The list of rule IDs.
    """
    return [finding.rule_id for finding in findings]


HANDLE = "zz" + "handle"
SCOPE = "@" + HANDLE
EXTENSION = HANDLE + ".ext-tool"
TOKENS = (SCOPE, EXTENSION, "")
OWNER = ("handle",)


def owner_hits(
    text: str, patterns: tuple[str, ...] = OWNER, handle: str = HANDLE
) -> list[int]:
    """Return the 1-based columns of PRV011 findings for a line.

    Args:
        text: The line text.
        patterns: Owner patterns to apply.
        handle: Public handle to allow.

    Returns:
        The columns of the findings.
    """
    findings = scan.rule_prv011(
        "docs/a.md", 1, text, patterns, public_handle=handle, public_tokens=TOKENS
    )
    return [f.column for f in findings]


def test_prv011_flags_owner_pattern_case_insensitive() -> None:
    """PRV011 flags an owner pattern outside the handle in any letter case."""
    # Act
    findings = scan.rule_prv011(
        "docs/a.md", 2, "ask HANDLE or hAnDlE", ("Handle", ""), HANDLE, TOKENS
    )
    # Assert
    assert [(f.rule_id, f.column, f.length) for f in findings] == [
        ("PRV011", 5, 6),
        ("PRV011", 15, 6),
    ]
    assert findings[0].rule_name == "owner-pattern"


@pytest.mark.parametrize(
    ("text", "handle"),
    [
        (HANDLE + "/other-repo", HANDLE),
        ("maintained by " + HANDLE, HANDLE),
        ("see " + HANDLE + ". Next", HANDLE),
        ("https://github.com/" + HANDLE + "/", HANDLE),
        (HANDLE + "/quicken_helper", HANDLE),
        ("npx -y " + SCOPE + "/pkg", ""),
        ("dir/" + EXTENSION + "-1.2.3/resources", ""),
    ],
)
def test_prv011_suppresses_match_inside_public_token(text: str, handle: str) -> None:
    """PRV011 suppresses matches inside the whole-token handle, the scope, and the id."""
    # Act and Assert
    assert owner_hits(text, handle=handle) == []


@pytest.mark.parametrize(
    ("text", "patterns", "expected"),
    [
        ("see " + HANDLE + ". ok", ("handle.",), [7]),
        ("a" + HANDLE, OWNER, [4]),
        (HANDLE + "1", OWNER, [3]),
        ("_" + HANDLE, OWNER, [4]),
        (HANDLE + "-x", OWNER, [3]),
        (HANDLE + "/repo and handle", OWNER, [19]),
        ("axb a.b", ("a.b",), [5]),
    ],
)
def test_prv011_boundaries(
    text: str, patterns: tuple[str, ...], expected: list[int]
) -> None:
    """PRV011: partial overlap, embedded handle, separate match, and literal metacharacters flag."""
    # Act and Assert
    assert owner_hits(text, patterns) == expected


def test_prv012_flags_non_noreply_identity() -> None:
    """PRV012 flags a non-noreply author and a non-noreply committer separately."""
    # Arrange
    other = NAME + "@" + "corp" + ".io"
    noreply = "1+bot" + "@" + "users.noreply.github.com"
    # Act
    author_only = scan.rule_prv012("abc123", other, noreply)
    committer_only = scan.rule_prv012("abc123", noreply, other)
    # Assert
    assert author_only == [
        rules.Finding(
            "abc123", 0, 0, "PRV012", "commit-identity", len(other), "", "author"
        )
    ]
    assert [f.commit_field for f in committer_only] == ["committer"]


def test_prv012_allows_noreply_identities() -> None:
    """PRV012 allows noreply addresses for both author and committer."""
    # Act
    findings = scan.rule_prv012(
        "abc",
        "1+bot" + "@" + "users.noreply.github.com",
        "noreply" + "@" + "github.com",
    )
    # Assert
    assert findings == []


def test_prv012_boundaries() -> None:
    """PRV012: an upper-case noreply domain is allowed; a look-alike domain flags."""
    # Act
    upper = scan.rule_prv012(
        "abc", "1+x" + "@" + "USERS.NOREPLY.GITHUB.COM", "NoReply" + "@" + "GitHub.com"
    )
    lookalike = scan.rule_prv012(
        "abc", "1+x" + "@" + "xusers.noreply.github.com", "noreply" + "@" + "github.com"
    )
    # Assert
    assert upper == []
    assert [f.commit_field for f in lookalike] == ["author"]


def test_binary_blob_skips_content_rules() -> None:
    """A NUL byte at offset 8191 skips content rules; at offset 8192 it does not."""
    # Arrange
    link = ("\n" + SESSION_PREFIX + "abc\n").encode()
    inside = b"a" * 8191 + b"\x00" + link
    outside = b"a" * 8192 + b"\x00" + link
    # Act
    skipped = scan.scan_blob("data/x.csv", inside, ())
    scanned = scan.scan_blob("data/x.csv", outside, ())
    # Assert
    assert ids(skipped) == ["PRV009"]
    assert ids(scanned) == ["PRV009", "PRV006"]
    assert scanned[1].line == 2


def test_scan_blob_numbers_lines_like_git() -> None:
    """scan_blob numbers LF and CRLF lines from 1 and hashes each line without its CR."""
    # Arrange
    text = "one\r\n" + ssn("123", "45", "6789") + "\r\n"
    # Act
    findings = scan.scan_blob("docs/a.md", text.encode(), ())
    # Assert
    assert [(f.rule_id, f.line) for f in findings] == [("PRV005", 2)]
    assert findings[0].line_sha256 == rules.line_sha256(ssn("123", "45", "6789"))
    assert scan.split_lines("") == []
    assert scan.split_lines("a\nb") == ["a", "b"]


def test_scan_message_applies_message_rules() -> None:
    """scan_message applies PRV002, PRV006, PRV007, PRV011 and marks message findings."""
    # Arrange
    message = "\n".join(
        [
            "Subject /home/" + NAME,
            "mail " + NAME + "@" + "corp" + ".io",
            "Claude-Session: https://" + SESSION_PREFIX + "Q1",
            "token " + "gh" + "p_" + "A" * 36,
            "thanks handle",
        ]
    )
    # Act
    findings = scan.scan_message("abc123", message, OWNER)
    # Assert
    assert [(f.rule_id, f.line) for f in findings] == [
        ("PRV002", 2),
        ("PRV006", 3),
        ("PRV007", 4),
        ("PRV011", 5),
    ]
    assert {f.commit_field for f in findings} == {"message"}
    assert {f.path for f in findings} == {"abc123"}


def test_scan_line_combines_content_rules() -> None:
    """scan_line applies every content rule in identifier order, then PRV011."""
    # Arrange
    text = "/home/" + NAME + " " + ssn("123", "45", "6789") + " handle"
    author = AUTHOR + NAME
    # Act
    combined = scan.scan_line("docs/a.md", 1, text, OWNER)
    author_hits = scan.scan_line(".dev/a.md", 1, author, ())
    # Assert
    assert ids(combined) == ["PRV001", "PRV005", "PRV011"]
    assert ids(author_hits) == ["PRV010"]
    assert scan.scan_path("x/.env") == rules.rule_prv008("x/.env")
