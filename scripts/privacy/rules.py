"""Pure generic privacy rules PRV001 to PRV010, checksum helpers, and allow-lists.

Every rule receives repository text or a path and returns ``Finding`` values that
locate a match and give its length. No rule stores or returns the matched value, so a
report built from findings never discloses the data it flags. The module holds no
mutable state; its compiled patterns and allow-lists are constants. The owner-pattern
and commit-identity rules (PRV011, PRV012) and the functions that apply all rules to a
line, a path, a blob, or a commit message are in ``scripts.privacy.scan``; the
committed public-token allow-list that PRV011 applies stays here with the other
allow-lists.

Content rules share the signature ``(path, line_number, text)``: ``path`` is the
repository-relative POSIX path, ``line_number`` is 1-based, and ``text`` is the line
without its terminator. Path rules take only ``path``.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass

# Rule identifiers and names used in reports and summaries.
PRV001 = ("PRV001", "user-profile-path")
PRV002 = ("PRV002", "email-address")
PRV003 = ("PRV003", "card-number")
PRV004 = ("PRV004", "routing-number")
PRV005 = ("PRV005", "ssn-form")
PRV006 = ("PRV006", "session-link")
PRV007 = ("PRV007", "secret")
PRV008 = ("PRV008", "forbidden-generated-file")
PRV009 = ("PRV009", "financial-data-file")
PRV010 = ("PRV010", "author-line")

# PRV001: user-profile path forms. The name class excludes the characters that occur in
# placeholders and regular-expression text (``|``, backtick, ``[``, ``<``, ``$``, ``%``).
_NAME = r"(?P<name>[A-Za-z0-9._-]+)"
_PROFILE_PATTERNS = (
    re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]{1,2}(?i:users)[\\/]{1,2}" + _NAME),
    re.compile(r"(?i:/(?:c|mnt/c)/users/)" + _NAME),
    re.compile(r"/Users/" + _NAME),
    re.compile(r"/home/" + _NAME),
)
ALLOWED_PROFILE_NAMES = frozenset(
    {"user", "username", "runner", "example", "public", "default"}
)

# PRV002: e-mail addresses and their allow-list.
_EMAIL = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@"
    r"(?P<domain>[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b"
)
ALLOWED_EMAIL_DOMAINS = frozenset(
    {"users.noreply.github.com", "example.com", "example.org", "example.net"}
)
ALLOWED_EMAIL_ADDRESSES = frozenset({"noreply@github.com", "noreply@anthropic.com"})
ALLOWED_TOP_LEVEL_DOMAINS = frozenset({"invalid", "test", "example"})
LOCKFILE_PATH = "package-lock.json"
# SHA-256 of the lower-cased third-party maintainer address that the lock file holds.
LOCKFILE_ADDRESS_SHA256 = frozenset(
    {"b0373516d594ddd199b25c3655332b354837e065c5cc232f5043189897900ca7"}
)

# PRV003 to PRV005: number forms with letter and digit boundaries.
_CARD = re.compile(r"(?<![.0-9A-Za-z])[2-6](?:[ -]?[0-9]){12,18}(?![0-9A-Za-z])")
_ROUTING = re.compile(r"(?<![.0-9A-Za-z])[0-9]{9}(?![0-9A-Za-z])")
_SSN = re.compile(
    r"(?<![0-9A-Za-z])(?P<area>[0-9]{3})-(?P<group>[0-9]{2})-(?P<serial>[0-9]{4})"
    r"(?![0-9A-Za-z])"
)
_ROUTING_PREFIX_RANGES = ((0, 12), (21, 32), (61, 72), (80, 80))
_ABA_WEIGHTS = (3, 7, 1, 3, 7, 1, 3, 7, 1)

# PRV006 and PRV007: session links and secret forms. Header dashes are written as a
# repetition count so that this source text never matches its own pattern.
_SESSION_LINK = re.compile(r"claude\.ai/code/session_[A-Za-z0-9]+")
_SECRETS = (
    re.compile(r"gh[pousr]_[A-Za-z0-9]{36}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{22,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}"),
    re.compile(r"-{5}BEGIN [A-Z ]*PRIVATE KEY-{5}"),
)

# PRV008 and PRV009: path rules on the lower-cased base name.
_GENERATED_NAMES = frozenset({".coverage", ".env", "settings.local.json"})
_GENERATED_PREFIXES = (".coverage.", ".env.")
_GENERATED_SUFFIXES = (".log", ".sqlite", ".db")
_FINANCIAL_SUFFIXES = tuple(".qif .qfx .ofx .qdx .qbo .csv .xls .xlsx .xlsm".split())
SYNTHETIC_FIXTURE_ROOT = "tests/fixtures/synthetic/"

# PRV010: author lines in feature documents.
AUTHOR_MARKER = "- Author: "
ALLOWED_AUTHOR = "repository owner"
DEV_ROOT = ".dev/"

# PRV011 (applied in scripts.privacy.scan): committed allow-list of public tokens
# (configuration, not owner patterns): the public GitHub handle, matched as a whole
# token, and the package scope and extension identifier.
PUBLIC_HANDLE = "drmoisan"
PUBLIC_TOKENS = ("@danmoisan", "@dmoisan", "danmoisan.drm-copilot")


@dataclass(frozen=True)
class Finding:
    """One rule violation, located but never carrying the matched value.

    Rules produce findings; the baseline matcher and the report renderer consume them.
    Findings are immutable so they can be compared and hashed.

    Attributes:
        path: Repository-relative POSIX path, or the commit SHA for commit findings.
        line: 1-based line number; 0 for path and commit-identity findings.
        column: 1-based column of the match start; 0 for path findings.
        rule_id: Rule identifier such as ``PRV001``.
        rule_name: Rule name such as ``user-profile-path``.
        length: Number of characters of the matched value (the only value detail kept).
        line_sha256: Hex SHA-256 of the line text without its terminator; empty for
            path and commit-identity findings.
        commit_field: ``author``, ``committer``, or ``message`` for commit findings;
            ``None`` for findings in files.
    """

    path: str
    line: int
    column: int
    rule_id: str
    rule_name: str
    length: int
    line_sha256: str
    commit_field: str | None = None


def line_sha256(text: str) -> str:
    """Return the lowercase hex SHA-256 of a line.

    Args:
        text: The line without its terminator; lone surrogates from
            ``surrogateescape`` decoding are re-encoded to their original bytes.

    Returns:
        The hexadecimal digest.
    """
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()


def content_finding(
    rule: tuple[str, str], path: str, line_number: int, text: str, start: int, end: int
) -> Finding:
    """Build a content finding for the span ``start:end`` of a line.

    Args:
        rule: The ``(rule_id, rule_name)`` pair of the rule that matched.
        path: Repository-relative path of the scanned file.
        line_number: 1-based line number of ``text``.
        text: The full line, hashed for baseline matching.
        start: 0-based start offset of the match.
        end: 0-based end offset (exclusive) of the match.

    Returns:
        A finding with a 1-based column and the match length.
    """
    return Finding(
        path, line_number, start + 1, rule[0], rule[1], end - start, line_sha256(text)
    )


def _regex_findings(
    rule: tuple[str, str],
    pattern: re.Pattern[str],
    path: str,
    line_number: int,
    text: str,
    accept: Callable[[re.Match[str]], bool] = lambda _match: True,
) -> list[Finding]:
    """Return one finding per match of ``pattern`` that ``accept`` confirms.

    Args:
        rule: The ``(rule_id, rule_name)`` pair to report.
        pattern: The compiled candidate pattern.
        path: Repository-relative path of the scanned file.
        line_number: 1-based line number.
        text: The line text.
        accept: Predicate that confirms a candidate (checksum, allow-list); accepts
            every candidate by default.

    Returns:
        The findings in left-to-right order.
    """
    # Keep each candidate that the rule-specific predicate confirms.
    return [
        content_finding(rule, path, line_number, text, m.start(), m.end())
        for m in pattern.finditer(text)
        if accept(m)
    ]


def luhn_valid(digits: str) -> bool:
    """Return whether a digit string passes the Luhn checksum.

    Args:
        digits: Decimal digits only, most significant first.

    Returns:
        ``True`` when the Luhn sum is divisible by 10; ``False`` for an empty string
        or a string that contains a non-digit.
    """
    if not digits or not digits.isdigit():
        return False
    total = 0
    # Walk the digits from the right, doubling every second one as the Luhn rule states.
    for index, char in enumerate(reversed(digits)):
        value = int(char) * (2 if index % 2 == 1 else 1)
        total += value - 9 if value > 9 else value
    return total % 10 == 0


def aba_valid(digits: str) -> bool:
    """Return whether a 9-digit string passes the ABA routing-number checksum.

    Args:
        digits: Exactly nine decimal digits.

    Returns:
        ``True`` when the sum weighted 3, 7, 1 repeating is divisible by 10;
        ``False`` for any input that is not nine digits.
    """
    if len(digits) != 9 or not digits.isdigit():
        return False
    # Weight each digit in turn with the repeating 3, 7, 1 pattern.
    total = sum(w * int(c) for w, c in zip(_ABA_WEIGHTS, digits, strict=True))
    return total % 10 == 0


def _profile_name_allowed(name: str) -> bool:
    """Return whether a user-profile name segment is an allowed placeholder.

    Args:
        name: The name segment that follows the profile root.

    Returns:
        ``True`` for ``...`` or for an allowed name, compared case-insensitively
        after a trailing run of ``.`` (sentence end) is removed.
    """
    return name == "..." or name.rstrip(".").lower() in ALLOWED_PROFILE_NAMES


def rule_prv001(path: str, line_number: int, text: str) -> list[Finding]:
    """Report the left-most user-profile path on a line whose name is not allowed.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.

    Returns:
        At most one finding per line.
    """
    # Collect the first disallowed match of each path form, then keep the left-most.
    candidates = [
        match
        for pattern in _PROFILE_PATTERNS
        for match in pattern.finditer(text)
        if not _profile_name_allowed(match.group("name"))
    ]
    if not candidates:
        return []
    first = min(candidates, key=lambda m: m.start())
    return [
        content_finding(PRV001, path, line_number, text, first.start(), first.end())
    ]


def _email_allowed(
    address: str, domain: str, path: str, lock_hashes: frozenset[str]
) -> bool:
    """Return whether an e-mail address is on the allow-list for the given path.

    Args:
        address: The full address as matched.
        domain: The domain part of the address.
        path: Repository-relative path of the scanned file.
        lock_hashes: SHA-256 digests of addresses allowed only in the lock file.

    Returns:
        ``True`` for an allowed exact address, an allowed domain or its subdomain, a
        reserved top-level domain, or a listed lock-file address in the lock file.
    """
    address, domain = address.lower(), domain.lower()
    # Exact addresses first, then allowed domains with a dot boundary, then reserved TLDs.
    if address in ALLOWED_EMAIL_ADDRESSES:
        return True
    if any(domain == d or domain.endswith("." + d) for d in ALLOWED_EMAIL_DOMAINS):
        return True
    if domain.rsplit(".", 1)[-1] in ALLOWED_TOP_LEVEL_DOMAINS:
        return True
    # The maintainer address is public in the lock file only, so it is allowed there alone.
    digest = hashlib.sha256(address.encode("utf-8")).hexdigest()
    return path == LOCKFILE_PATH and digest in lock_hashes


def rule_prv002(
    path: str,
    line_number: int,
    text: str,
    *,
    lockfile_address_sha256: frozenset[str] = LOCKFILE_ADDRESS_SHA256,
) -> list[Finding]:
    """Report e-mail addresses that are not on the allow-list.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.
        lockfile_address_sha256: Digests of lower-cased addresses allowed only in
            ``package-lock.json``; injected by tests.

    Returns:
        One finding per disallowed address.
    """
    return _regex_findings(
        PRV002,
        _EMAIL,
        path,
        line_number,
        text,
        lambda m: not _email_allowed(
            m.group(0), m.group("domain"), path, lockfile_address_sha256
        ),
    )


def rule_prv003(path: str, line_number: int, text: str) -> list[Finding]:
    """Report Luhn-valid card numbers of 13 to 19 digits with optional separators.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.

    Returns:
        One finding per candidate whose digits pass the Luhn checksum.
    """
    return _regex_findings(
        PRV003,
        _CARD,
        path,
        line_number,
        text,
        lambda m: luhn_valid(m.group(0).replace(" ", "").replace("-", "")),
    )


def _routing_number(digits: str) -> bool:
    """Return whether a 9-digit candidate has an assigned prefix and a valid checksum.

    Args:
        digits: A 9-digit candidate.

    Returns:
        ``True`` for a prefix in 00-12, 21-32, 61-72, or 80 and a valid ABA checksum.
    """
    prefix = int(digits[:2])
    in_range = any(low <= prefix <= high for low, high in _ROUTING_PREFIX_RANGES)
    return in_range and aba_valid(digits)


def rule_prv004(path: str, line_number: int, text: str) -> list[Finding]:
    """Report 9-digit bank routing numbers.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.

    Returns:
        One finding per candidate with an assigned prefix and a valid ABA checksum.
    """
    return _regex_findings(
        PRV004, _ROUTING, path, line_number, text, lambda m: _routing_number(m.group(0))
    )


def _assignable_ssn(match: re.Match[str]) -> bool:
    """Return whether a ``ddd-dd-dddd`` match lies outside the never-assigned ranges.

    Args:
        match: A match of the SSN-form pattern.

    Returns:
        ``False`` for area 000, 666, or 900-999, group 00, or serial 0000.
    """
    area = match.group("area")
    if area in {"000", "666"} or area.startswith("9"):
        return False
    return match.group("group") != "00" and match.group("serial") != "0000"


def rule_prv005(path: str, line_number: int, text: str) -> list[Finding]:
    """Report social-security-number forms outside the never-assigned ranges.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.

    Returns:
        One finding per assignable ``ddd-dd-dddd`` form.
    """
    return _regex_findings(PRV005, _SSN, path, line_number, text, _assignable_ssn)


def rule_prv006(path: str, line_number: int, text: str) -> list[Finding]:
    """Report session links that carry an identifier.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.

    Returns:
        One finding per link; the bare prefix in prose or pattern text is not a link.
    """
    return _regex_findings(PRV006, _SESSION_LINK, path, line_number, text)


def rule_prv007(path: str, line_number: int, text: str) -> list[Finding]:
    """Report secret forms: token prefixes, access-key IDs, API keys, key headers.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.

    Returns:
        One finding per match of each secret pattern.
    """
    # Each secret form is an independent pattern; report every match of every form.
    return [
        finding
        for pattern in _SECRETS
        for finding in _regex_findings(PRV007, pattern, path, line_number, text)
    ]


def _path_finding(rule: tuple[str, str], path: str) -> Finding:
    """Build a path finding (line 0, column 0, no line hash).

    Args:
        rule: The ``(rule_id, rule_name)`` pair to report.
        path: The repository-relative path that the rule flags.

    Returns:
        A finding whose length is the path length.
    """
    return Finding(path, 0, 0, rule[0], rule[1], len(path), "")


def rule_prv008(path: str) -> list[Finding]:
    """Report forbidden generated files: coverage data, logs, env files, databases.

    Args:
        path: Repository-relative POSIX path.

    Returns:
        One finding when the base name is a forbidden generated-file name.
    """
    name = path.rsplit("/", 1)[-1].lower()
    forbidden = (
        name in _GENERATED_NAMES
        or name.startswith(_GENERATED_PREFIXES)
        or name.endswith(_GENERATED_SUFFIXES)
    )
    return [_path_finding(PRV008, path)] if forbidden else []


def rule_prv009(path: str) -> list[Finding]:
    """Report financial data files outside the synthetic fixture folder.

    Args:
        path: Repository-relative POSIX path.

    Returns:
        One finding for a financial-data extension (case-insensitive) outside
        ``tests/fixtures/synthetic/``.
    """
    financial = path.lower().endswith(_FINANCIAL_SUFFIXES)
    if financial and not path.startswith(SYNTHETIC_FIXTURE_ROOT):
        return [_path_finding(PRV009, path)]
    return []


def rule_prv010(path: str, line_number: int, text: str) -> list[Finding]:
    """Report author lines under ``.dev/`` whose value is not the generic owner value.

    Args:
        path: Repository-relative path. line_number: 1-based. text: The line.

    Returns:
        One finding located at the value when the line starts with the author marker
        and its value, without trailing whitespace, is not exactly ``repository owner``.
    """
    if not path.startswith(DEV_ROOT) or not text.startswith(AUTHOR_MARKER):
        return []
    value = text[len(AUTHOR_MARKER) :].rstrip()
    if value == ALLOWED_AUTHOR:
        return []
    start = len(AUTHOR_MARKER)
    return [content_finding(PRV010, path, line_number, text, start, start + len(value))]
