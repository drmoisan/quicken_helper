"""Unit tests for the pure privacy rules in ``scripts.privacy.rules``.

Every sample value is assembled at run time from short fragments, so this file holds no
literal value that the repository tree scan would flag. Check digits are computed by
helpers in this file, independently of the checksum functions under test.
"""

from __future__ import annotations

import hashlib
import inspect

import pytest

from scripts.privacy import rules

NAME = "ali" + "ce"
BACKSLASH = "\\"


def luhn_check_digit(body: str) -> str:
    """Return the Luhn check digit that completes ``body``.

    Args:
        body: Decimal digits without the check digit.

    Returns:
        The single digit that makes ``body`` plus the digit Luhn-valid.
    """
    total = 0
    # Double every second digit counted from the right of the completed number.
    for index, char in enumerate(reversed(body)):
        value = int(char)
        if index % 2 == 0:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return str((10 - total % 10) % 10)


def card(first: str, length: int) -> str:
    """Return a Luhn-valid digit string of ``length`` digits starting with ``first``.

    Args:
        first: The first digit.
        length: Total number of digits including the check digit.

    Returns:
        The digit string.
    """
    body = first + "1" * (length - 2)
    return body + luhn_check_digit(body)


def routing(prefix: str) -> str:
    """Return a 9-digit number with ``prefix`` and a valid ABA checksum.

    Args:
        prefix: Two leading digits.

    Returns:
        The digit string with a computed ninth digit.
    """
    body = prefix + "123456"
    weights = (3, 7, 1, 3, 7, 1, 3, 7)
    # Sum the first eight weighted digits; the ninth digit has weight 1.
    partial = sum(w * int(c) for w, c in zip(weights, body, strict=True))
    return body + str((-partial) % 10)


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


def test_luhn_valid_known_cases() -> None:
    """Luhn: computed numbers pass; a changed digit, empty text, and letters fail."""
    # Arrange
    valid = card("4", 16)
    invalid = valid[:-1] + str((int(valid[-1]) + 1) % 10)
    # Act
    results = [rules.luhn_valid(valid), rules.luhn_valid(invalid)]
    # Assert
    assert results == [True, False]
    high_body = "49" + "5" * 13
    assert rules.luhn_valid(high_body + luhn_check_digit(high_body))
    assert not rules.luhn_valid("")
    assert not rules.luhn_valid("12a4")


def test_aba_valid_known_cases() -> None:
    """ABA: a computed number passes; a changed digit and wrong lengths fail."""
    # Arrange
    valid = routing("02")
    invalid = valid[:-1] + str((int(valid[-1]) + 1) % 10)
    # Act and Assert
    assert rules.aba_valid(valid)
    assert not rules.aba_valid(invalid)
    assert not rules.aba_valid(valid[:-1])
    assert not rules.aba_valid(valid[:-1] + "x")


def test_prv001_flags_user_profile_paths() -> None:
    """PRV001 flags drive, MSYS, macOS, and Linux profile paths with a synthetic name."""
    # Arrange
    samples = [
        "C:" + BACKSLASH + "Users" + BACKSLASH + NAME + BACKSLASH + "repo",
        "/c/Users/" + NAME + "/repo",
        "/mnt/c/users/" + NAME,
        "/Users/" + NAME + "/repo",
        "/home/" + NAME + "/repo",
    ]
    # Act
    results = [rules.rule_prv001("docs/a.md", 3, "see " + s) for s in samples]
    # Assert
    for findings, sample in zip(results, samples, strict=True):
        assert ids(findings) == ["PRV001"], f"not flagged: form of length {len(sample)}"
        assert findings[0].column == 5
        assert findings[0].line == 3
        assert findings[0].rule_name == "user-profile-path"
        assert (
            findings[0].line_sha256
            == hashlib.sha256(("see " + sample).encode()).hexdigest()
        )


@pytest.mark.parametrize(
    "text",
    [
        "C:" + BACKSLASH + "Users" + BACKSLASH + "user" + BACKSLASH + "x",
        "/c/Users/username/x",
        "/home/runner/work",
        "/Users/example/x",
        "/home/public/x",
        "/home/default/x",
        "C:/Users/.../x",
        "/Users/<user>/x",
        "/home/$USER/x",
        "C:" + BACKSLASH + "Users" + BACKSLASH + "%USERNAME%",
        "(/Users/|/home/)",
        "/home/`whoami`",
        "/home/[^/]+",
    ],
)
def test_prv001_ignores_placeholders_and_regex_text(text: str) -> None:
    """PRV001 ignores allowed names, placeholder forms, and regular-expression text."""
    # Act
    findings = rules.rule_prv001("docs/a.md", 1, text)
    # Assert
    assert findings == []


def test_prv001_boundaries() -> None:
    """PRV001: double separators and mixed case flag; two paths give one finding."""
    # Arrange
    double = "C:" + BACKSLASH * 2 + "Users" + BACKSLASH * 2 + NAME
    mixed = "c:/USERS/" + NAME
    two_paths = "/home/" + NAME + " and C:/Users/" + NAME
    two_paths_reversed = "C:/Users/" + NAME + " and /home/" + NAME
    sentence_end = "runs under /home/runner."
    # Act
    results = [
        rules.rule_prv001("a.json", 1, double),
        rules.rule_prv001("a.json", 1, mixed),
        rules.rule_prv001("a.json", 1, two_paths),
        rules.rule_prv001("a.json", 1, two_paths_reversed),
        rules.rule_prv001("a.json", 1, sentence_end),
    ]
    # Assert
    assert [len(r) for r in results] == [1, 1, 1, 1, 0]
    assert results[2][0].column == 1
    assert results[3][0].column == 1
    assert results[0][0].length == len(double)


def test_prv002_flags_email_outside_allow_list() -> None:
    """PRV002 flags an address at a domain outside the allow-list."""
    # Arrange
    address = NAME + "@" + "corp" + ".io"
    # Act
    findings = rules.rule_prv002("docs/a.md", 2, "mail " + address + " now")
    # Assert
    assert ids(findings) == ["PRV002"]
    assert findings[0].column == 6
    assert findings[0].length == len(address)
    assert findings[0].rule_name == "email-address"


LOCK_ADDRESS = "Maint" + "@" + "vendor" + ".io"
LOCK_HASHES = frozenset({hashlib.sha256(LOCK_ADDRESS.lower().encode()).hexdigest()})


@pytest.mark.parametrize(
    ("path", "address"),
    [
        ("docs/a.md", "12345+bot" + "@" + "users.noreply.github.com"),
        ("docs/a.md", "noreply" + "@" + "github.com"),
        ("docs/a.md", "noreply" + "@" + "anthropic.com"),
        ("docs/a.md", NAME + "@" + "example.com"),
        ("docs/a.md", NAME + "@" + "mail.example.org"),
        ("docs/a.md", NAME + "@" + "Example.NET"),
        ("docs/a.md", NAME + "@" + "host.invalid"),
        ("docs/a.md", NAME + "@" + "host.test"),
        ("docs/a.md", NAME + "@" + "host.example"),
        ("package-lock.json", LOCK_ADDRESS),
    ],
)
def test_prv002_allows_listed_addresses(path: str, address: str) -> None:
    """PRV002 allows each allow-list form and the lock-file address in the lock file."""
    # Act
    findings = rules.rule_prv002(path, 1, address, lockfile_address_sha256=LOCK_HASHES)
    # Assert
    assert findings == []


def test_prv002_boundaries() -> None:
    """PRV002: lock-file address elsewhere, a dot-less domain suffix flag; versions do not."""
    # Arrange
    lookalike = NAME + "@" + "notexample.com"
    version = "pkg" + "@" + "1.2.3"
    # Act
    elsewhere = rules.rule_prv002(
        "docs/a.md", 1, LOCK_ADDRESS, lockfile_address_sha256=LOCK_HASHES
    )
    suffix = rules.rule_prv002("docs/a.md", 1, lookalike)
    package = rules.rule_prv002("docs/a.md", 1, version)
    # Assert
    assert ids(elsewhere) == ["PRV002"]
    assert ids(suffix) == ["PRV002"]
    assert package == []


def test_prv003_flags_luhn_valid_card_numbers() -> None:
    """PRV003 flags plain, space-separated, and hyphen-separated Luhn-valid numbers."""
    # Arrange
    number = card("4", 16)
    spaced = " ".join(number[i : i + 4] for i in range(0, 16, 4))
    hyphenated = "-".join(number[i : i + 4] for i in range(0, 16, 4))
    # Act
    results = [
        rules.rule_prv003("a.txt", 1, "n " + s) for s in (number, spaced, hyphenated)
    ]
    # Assert
    assert [ids(r) for r in results] == [["PRV003"]] * 3
    assert [r[0].length for r in results] == [16, 19, 19]
    assert results[0][0].column == 3
    assert results[0][0].rule_name == "card-number"


def test_prv003_ignores_invalid_numbers() -> None:
    """PRV003 ignores Luhn-invalid numbers, first digits outside 2-6, and a leading dot."""
    # Arrange
    number = card("4", 16)
    bad_check = number[:-1] + str((int(number[-1]) + 1) % 10)
    samples = [bad_check, card("1", 16), card("7", 16), "0." + number]
    # Act
    results = [rules.rule_prv003("a.txt", 1, s) for s in samples]
    # Assert
    assert results == [[], [], [], []]


def test_prv003_boundaries() -> None:
    """PRV003: 13 and 19 digits flag; 12 and 20 digits and adjacent characters do not."""
    # Arrange
    number = card("5", 16)
    samples = {
        "13": card("5", 13),
        "19": card("5", 19),
        "12": card("5", 12),
        "20": card("5", 20),
        "letter": "x" + number,
        "leading digit": "1" + number,
        "trailing digit": card("5", 19) + "7",
        "trailing letter": number + "y",
    }
    # Act
    flagged = {
        key: bool(rules.rule_prv003("a.txt", 1, s)) for key, s in samples.items()
    }
    # Assert
    assert flagged == {
        "13": True,
        "19": True,
        "12": False,
        "20": False,
        "letter": False,
        "leading digit": False,
        "trailing digit": False,
        "trailing letter": False,
    }


def test_prv004_flags_valid_routing_numbers() -> None:
    """PRV004 flags a 9-digit number with an assigned prefix and a valid checksum."""
    # Arrange
    number = routing("02")
    # Act
    findings = rules.rule_prv004("a.txt", 4, "aba " + number)
    # Assert
    assert ids(findings) == ["PRV004"]
    assert findings[0].column == 5
    assert findings[0].length == 9
    assert findings[0].rule_name == "routing-number"


def test_prv004_ignores_invalid_routing_numbers() -> None:
    """PRV004 ignores a wrong checksum, an unassigned prefix, and a hex string."""
    # Arrange
    number = routing("02")
    bad_check = number[:-1] + str((int(number[-1]) + 1) % 10)
    samples = [bad_check, routing("40"), "deadbeef" + number + "cafe", "1." + number]
    # Act
    results = [rules.rule_prv004("a.txt", 1, s) for s in samples]
    # Assert
    assert results == [[], [], [], []]


@pytest.mark.parametrize(
    ("prefix", "expected"),
    # Range edges inside the assigned ranges, then their neighbors outside.
    [(p, True) for p in "00 12 21 32 61 72 80".split()]
    + [(p, False) for p in "13 20 33 60 73 79 81".split()],
)
def test_prv004_boundaries(prefix: str, expected: bool) -> None:
    """PRV004: prefix range edges, and 8 or 10 digits are never flagged."""
    # Arrange
    number = routing(prefix)
    # Act
    nine = bool(rules.rule_prv004("a.txt", 1, number))
    eight = rules.rule_prv004("a.txt", 1, number[:-1])
    ten = rules.rule_prv004("a.txt", 1, number + "0")
    # Assert
    assert nine is expected
    assert eight == []
    assert ten == []


def test_prv005_flags_ssn_form() -> None:
    """PRV005 flags an assignable ``ddd-dd-dddd`` form."""
    # Arrange
    sample = ssn("123", "45", "6789")
    # Act
    findings = rules.rule_prv005("a.txt", 1, "id " + sample)
    # Assert
    assert ids(findings) == ["PRV005"]
    assert findings[0].column == 4
    assert findings[0].length == 11
    assert findings[0].rule_name == "ssn-form"


@pytest.mark.parametrize(
    "parts",
    # Excluded areas, then an excluded group, then an excluded serial.
    [(a, "45", "6789") for a in ("000", "666", "900", "999")]
    + [("123", "00", "6789"), ("123", "45", "0000")],
)
def test_prv005_ignores_excluded_ranges(parts: tuple[str, str, str]) -> None:
    """PRV005 ignores area 000, 666, 900-999, group 00, and serial 0000."""
    # Act
    findings = rules.rule_prv005("a.txt", 1, ssn(*parts))
    # Assert
    assert findings == []


def test_prv005_boundaries() -> None:
    """PRV005: areas 899, 665, 667 flag; adjacent digits do not."""
    # Arrange
    edges = [ssn(area, "45", "6789") for area in ("899", "665", "667")]
    base = ssn("123", "45", "6789")
    # Act
    edge_results = [bool(rules.rule_prv005("a.txt", 1, s)) for s in edges]
    adjacent = [
        rules.rule_prv005("a.txt", 1, "1" + base),
        rules.rule_prv005("a.txt", 1, base + "1"),
    ]
    # Assert
    assert edge_results == [True, True, True]
    assert adjacent == [[], []]


SESSION_PREFIX = "claude" + ".ai/code/" + "session_"


def test_prv006_flags_session_link() -> None:
    """PRV006 flags a session link that carries an identifier."""
    # Arrange
    text = "see https://" + SESSION_PREFIX + "01Ab" + "Cd9"
    # Act
    findings = rules.rule_prv006("docs/a.md", 7, text)
    # Assert
    assert ids(findings) == ["PRV006"]
    assert findings[0].column == len("see https://") + 1
    assert findings[0].length == len(SESSION_PREFIX) + 7
    assert findings[0].rule_name == "session-link"


@pytest.mark.parametrize(
    "text",
    [
        "the " + SESSION_PREFIX + " prefix names a session",
        "pattern claude" + "\\.ai/code/session_[A-Za-z0-9]+",
        SESSION_PREFIX + "[A-Za-z0-9]",
    ],
)
def test_prv006_ignores_prefix_without_identifier(text: str) -> None:
    """PRV006 ignores prose and regular-expression text that names only the prefix."""
    # Act
    findings = rules.rule_prv006("docs/a.md", 1, text)
    # Assert
    assert findings == []


def test_prv006_boundaries() -> None:
    """PRV006: a one-character identifier flags, also on a commit-message trailer line."""
    # Arrange
    short = SESSION_PREFIX + "x"
    trailer = "Claude-Session: https://" + SESSION_PREFIX + "Q"
    # Act
    short_findings = rules.rule_prv006("docs/a.md", 1, short)
    trailer_findings = rules.rule_prv006("0123abcd", 3, trailer)
    # Assert
    assert [f.length for f in short_findings] == [len(short)]
    assert ids(trailer_findings) == ["PRV006"]


# Each secret form as (prefix, body character, minimum body length).
SECRET_FORMS = [
    ("gh" + "p_", "A", 36),
    ("gh" + "o_", "b", 36),
    ("gh" + "u_", "7", 36),
    ("gh" + "s_", "C", 36),
    ("gh" + "r_", "d", 36),
    ("github" + "_pat_", "E", 22),
    ("AK" + "IA", "F", 16),
    ("xo" + "xb-", "g", 10),
    ("sk-" + "ant-", "h", 20),
]
KEY_HEADER = "-" * 5 + "BEGIN RSA PRIVATE KEY" + "-" * 5


def test_prv007_flags_secret_forms() -> None:
    """PRV007 flags each token prefix with a full body and a private-key header."""
    # Arrange
    samples = [prefix + char * size for prefix, char, size in SECRET_FORMS]
    samples.append(KEY_HEADER)
    # Act
    results = [rules.rule_prv007("a.env.md", 1, "x " + s) for s in samples]
    # Assert
    assert [ids(r) for r in results] == [["PRV007"]] * len(samples)
    assert [r[0].column for r in results] == [3] * len(samples)
    assert results[0][0].rule_name == "secret"


def test_prv007_ignores_near_misses() -> None:
    """PRV007 ignores short bodies, a short header, and the rule module's own source."""
    # Arrange
    samples = [prefix + char * (size - 1) for prefix, char, size in SECRET_FORMS]
    samples.append("-" * 4 + "BEGIN RSA PRIVATE KEY" + "-" * 4)
    source_lines = inspect.getsource(rules).splitlines()
    # Act
    sample_hits = [rules.rule_prv007("a.md", 1, s) for s in samples]
    source_hits = [
        f
        for number, line in enumerate(source_lines, 1)
        for f in rules.rule_prv007("scripts/privacy/rules.py", number, line)
    ]
    # Assert
    assert sample_hits == [[]] * len(samples)
    assert source_hits == []


@pytest.mark.parametrize(("prefix", "char", "size"), SECRET_FORMS)
def test_prv007_boundaries(prefix: str, char: str, size: int) -> None:
    """PRV007: the minimum body length flags and one character less does not."""
    # Act
    at_minimum = rules.rule_prv007("a.md", 1, prefix + char * size)
    below = rules.rule_prv007("a.md", 1, prefix + char * (size - 1))
    # Assert
    assert [f.length for f in at_minimum] == [len(prefix) + size]
    assert below == []


@pytest.mark.parametrize(
    "path",
    ".coverage logs/app.log .env .claude/settings.local.json x.sqlite s.db".split(),
)
def test_prv008_flags_forbidden_generated_files(path: str) -> None:
    """PRV008 flags each forbidden generated-file name as a path finding."""
    # Act
    findings = rules.rule_prv008(path)
    # Assert
    assert findings == [
        rules.Finding(path, 0, 0, "PRV008", "forbidden-generated-file", len(path), "")
    ]


@pytest.mark.parametrize(
    "path", ["docs/coverage.md", ".envrc", "logbook.md", ".claude/settings.json"]
)
def test_prv008_ignores_similar_names(path: str) -> None:
    """PRV008 ignores names that only resemble forbidden generated files."""
    # Act and Assert
    assert rules.rule_prv008(path) == []


@pytest.mark.parametrize(
    "path",
    ["a/b/.coverage", "a/.coverage.host1.123", "deep/dir/.env.local", "x/BUILD.LOG"],
)
def test_prv008_boundaries(path: str) -> None:
    """PRV008: nested paths, ``.coverage.<suffix>``, and upper-case suffixes flag."""
    # Act and Assert
    assert ids(rules.rule_prv008(path)) == ["PRV008"]


@pytest.mark.parametrize(
    "path",
    "data/export.qif a.qfx a.ofx a.qdx a.qbo docs/r.csv a.xls a.xlsx a.xlsm".split(),
)
def test_prv009_flags_financial_files_outside_fixtures(path: str) -> None:
    """PRV009 flags each financial-data extension outside the synthetic fixtures."""
    # Act
    findings = rules.rule_prv009(path)
    # Assert
    assert findings == [
        rules.Finding(path, 0, 0, "PRV009", "financial-data-file", len(path), "")
    ]


def test_prv009_allows_synthetic_fixture_folder() -> None:
    """PRV009 allows financial-data files under ``tests/fixtures/synthetic/``."""
    # Act
    findings = rules.rule_prv009("tests/fixtures/synthetic/sample.qif")
    # Assert
    assert findings == []


@pytest.mark.parametrize(
    "path",
    [
        "DATA/X.QIF",
        "a.Csv",
        "tests/fixtures/synthetic-data/a.qif",
        "x/tests/fixtures/synthetic/a.qif",
    ],
)
def test_prv009_boundaries(path: str) -> None:
    """PRV009: upper-case extensions and look-alike fixture folders flag."""
    # Act and Assert
    assert ids(rules.rule_prv009(path)) == ["PRV009"]


AUTHOR = "- Author: "


def test_prv010_flags_author_line_under_dev() -> None:
    """PRV010 flags an author line under ``.dev/`` with a value other than the owner."""
    # Arrange
    text = AUTHOR + NAME + " Example"
    # Act
    findings = rules.rule_prv010(".dev/active/0001-x/issue.md", 4, text)
    # Assert
    assert ids(findings) == ["PRV010"]
    assert findings[0].column == len(AUTHOR) + 1
    assert findings[0].length == len(NAME + " Example")
    assert findings[0].rule_name == "author-line"


def test_prv010_ignores_repository_owner_and_other_paths() -> None:
    """PRV010 ignores the allowed value and author lines outside ``.dev/``."""
    # Act
    allowed = rules.rule_prv010(".dev/a.md", 4, AUTHOR + "repository owner")
    elsewhere = rules.rule_prv010("docs/a.md", 4, AUTHOR + NAME)
    # Assert
    assert allowed == []
    assert elsewhere == []


def test_prv010_boundaries() -> None:
    """PRV010: trailing whitespace allowed; other case flags; an indented marker does not."""
    # Act
    trailing = rules.rule_prv010(".dev/a.md", 4, AUTHOR + "repository owner  \t")
    other_case = rules.rule_prv010(".dev/a.md", 4, AUTHOR + "Repository Owner")
    indented = rules.rule_prv010(".dev/a.md", 4, " " + AUTHOR + NAME)
    # Assert
    assert trailing == []
    assert ids(other_case) == ["PRV010"]
    assert indented == []
