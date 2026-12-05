"""Validation results and the single entry point that loads a category definition.

``load_definition`` runs the pre-parse steps of ``parser`` and stops at the first
failing one. Otherwise it collects every structural issue, every unresolved
reference in ``rule`` and ``description`` attributes (D-V3), and every missing
date-rule target, and returns the definition only when no issue exists. It never
raises for content errors.
"""

from __future__ import annotations

from dataclasses import dataclass

from quicken_helper.categories.model import (
    BIRTHDAY_CATEGORY,
    CHRISTMAS_CATEGORY,
    CategoryDefinition,
)
from quicken_helper.categories.parser import (
    ROOT_TAG,
    CategoryEntry,
    IssueTuple,
    parse_structure,
    preparse,
)
from quicken_helper.categories.references import find_unresolved

DATE_RULE_TARGETS: tuple[str, ...] = (BIRTHDAY_CATEGORY, CHRISTMAS_CATEGORY)
_REFERENCE_ATTRIBUTES: tuple[str, ...] = ("rule", "description")


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """One problem found in a definition or a family profile.

    Attributes:
        code: The stable issue code, for example ``empty_group``.
        element_path: Where the issue is: ``/`` for pre-parse codes, an element
            path for definition rules, or a JSON path for profile rules.
        reason: A human-readable explanation with the offending detail.
    """

    code: str
    element_path: str
    reason: str

    def __post_init__(self) -> None:
        """Reject a blank issue code."""
        if not self.code:
            raise ValueError("issue code must not be blank")


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """The issues of one validation run.

    Attributes:
        issues: Every issue found, in the order the checks ran.
    """

    issues: tuple[ValidationIssue, ...] = ()

    @property
    def valid(self) -> bool:
        """Return True when no issue was found."""
        return not self.issues


@dataclass(frozen=True, slots=True)
class DefinitionLoadResult:
    """The outcome of ``load_definition``.

    Attributes:
        definition: The loaded definition, or ``None`` when validation failed.
        validation: The validation result.

    The invariant ``definition is None`` exactly when ``validation.valid`` is false
    is enforced at construction.
    """

    definition: CategoryDefinition | None
    validation: ValidationResult

    def __post_init__(self) -> None:
        """Enforce that a definition is present exactly when validation passed."""
        if (self.definition is None) == self.validation.valid:
            raise ValueError(
                "definition must be present exactly when validation is valid"
            )


def _issue(raw: IssueTuple) -> ValidationIssue:
    """Convert a parser issue tuple into a ``ValidationIssue``.

    Args:
        raw: The ``(code, element_path, reason)`` tuple.

    Returns:
        The equivalent validation issue.
    """
    code, element_path, reason = raw
    return ValidationIssue(code=code, element_path=element_path, reason=reason)


def _reference_issues(entries: tuple[CategoryEntry, ...]) -> list[ValidationIssue]:
    """Return one ``unresolved_reference`` issue per unresolved reference.

    Args:
        entries: The usable category entries in document order.

    Returns:
        The issues, ordered by entry, then attribute, then position in the text.
    """
    names = [entry.category.name for entry in entries]
    issues: list[ValidationIssue] = []
    # Check the rule and description of every category against all names.
    for entry in entries:
        texts = {"rule": entry.category.rule, "description": entry.category.description}
        # Scan each reference-bearing attribute and report each unresolved fragment.
        for attribute in _REFERENCE_ATTRIBUTES:
            for fragment in find_unresolved(texts[attribute], names):
                issues.append(
                    ValidationIssue(
                        code="unresolved_reference",
                        element_path=f"{entry.path}/@{attribute}",
                        reason=f"no category matches '{fragment}'",
                    )
                )
    return issues


def _target_issues(entries: tuple[CategoryEntry, ...]) -> list[ValidationIssue]:
    """Return one ``missing_date_rule_target`` issue per absent target name.

    Args:
        entries: The usable category entries.

    Returns:
        The issues in target order.
    """
    names = {entry.category.name for entry in entries}
    # Each date-rule target must name an existing category.
    return [
        ValidationIssue(
            code="missing_date_rule_target", element_path=f"/{ROOT_TAG}", reason=target
        )
        for target in DATE_RULE_TARGETS
        if target not in names
    ]


def load_definition(data: bytes) -> DefinitionLoadResult:
    """Load and validate a category definition from raw bytes.

    Args:
        data: The bytes of a definition file.

    Returns:
        The definition and its validation result; ``definition`` is ``None`` when
        any issue exists. Content errors never raise.
    """
    parsed = preparse(data)
    # A pre-parse failure is reported alone, because no tree exists to inspect.
    if isinstance(parsed, tuple):
        return DefinitionLoadResult(None, ValidationResult((_issue(parsed),)))
    structure = parse_structure(parsed)
    # Collect structural issues first, then the semantic checks over usable entries.
    issues = [_issue(raw) for raw in structure.issues]
    issues.extend(_reference_issues(structure.entries))
    issues.extend(_target_issues(structure.entries))
    validation = ValidationResult(tuple(issues))
    definition = structure.definition if validation.valid else None
    return DefinitionLoadResult(definition, validation)
