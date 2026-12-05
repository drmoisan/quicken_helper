"""Pre-parse checks, structural rules, and the canonical serializer of the definition.

The parser has two stages. ``preparse`` enforces the size limit, strict UTF-8,
the DTD ban, and XML well-formedness, and stops at the first failure.
``parse_structure`` then walks the element tree, applies the structural rules,
and returns every issue together with the category entries it could read.
Attribute values are stripped of surrounding whitespace before every rule and
before they enter the model. Unknown attributes are ignored and unknown elements
are rejected (D-V1). Group prefixes are compared after ``normalize`` (D-V2).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Final
from xml.etree.ElementTree import fromstring
from xml.sax.saxutils import escape

from quicken_helper.categories.model import (
    NAME_SEPARATOR,
    Category,
    CategoryDefinition,
    CategoryGroup,
)

MAX_DEFINITION_BYTES: Final[int] = 1_048_576
ROOT_TAG: Final[str] = "MECECategories"
GROUP_TAG: Final[str] = "Group"
CATEGORY_TAG: Final[str] = "Category"
CATEGORY_ATTRIBUTES: Final[tuple[str, ...]] = ("name", "description", "rule")
TEXT_PREVIEW_LIMIT: Final[int] = 40
_BYTE_ORDER_MARK: Final[str] = "\N{ZERO WIDTH NO-BREAK SPACE}"
_FORBIDDEN_CONSTRUCTS: Final[tuple[str, ...]] = ("<!DOCTYPE", "<!ENTITY")
_ATTRIBUTE_ENTITIES: Final[dict[str, str]] = {
    '"': "&quot;",
    "\n": "&#10;",
    "\r": "&#13;",
    "\t": "&#9;",
}

IssueTuple = tuple[str, str, str]
"""An issue as (code, element_path, reason)."""


@dataclass(frozen=True, slots=True)
class CategoryEntry:
    """A category read from the document with all three attributes present.

    Attributes:
        path: The element path of the ``Category`` element.
        group_name: The stripped name of the enclosing group.
        category: The category built from the stripped attribute values.
    """

    path: str
    group_name: str
    category: Category


@dataclass(frozen=True, slots=True)
class StructureResult:
    """The outcome of the structural pass.

    Attributes:
        definition: The definition, or ``None`` when any structural issue exists.
        entries: Every category whose attributes were all present and non-blank,
            in document order, so semantic checks can run even on invalid input.
        issues: The structural issues in document order.
    """

    definition: CategoryDefinition | None
    entries: tuple[CategoryEntry, ...]
    issues: tuple[IssueTuple, ...]


def normalize(text: str) -> str:
    """Return ``text`` with ``&`` replaced by ``And`` and all whitespace removed (D-V2).

    Args:
        text: A group name or the first segment of a category name.

    Returns:
        The normalized form, compared case-sensitively by the caller.
    """
    return "".join(text.replace("&", "And").split())


def first_segment(name: str) -> str:
    """Return the text before the first ``": "``, or the whole name.

    Args:
        name: A category name.

    Returns:
        The first name segment.
    """
    return name.split(NAME_SEPARATOR, 1)[0]


def preparse(data: bytes) -> ET.Element | IssueTuple:
    """Run the pre-parse steps and return the root element or the first issue.

    The steps run in order: size limit, strict UTF-8 decode with one leading
    byte-order mark stripped, DTD and entity ban, then ElementTree parsing.
    Processing instructions and comments are dropped by the default tree builder.

    Args:
        data: The raw bytes of the definition file.

    Returns:
        The root element on success, otherwise the issue tuple with path ``/``.
    """
    # Each step guards the next, so the first failing step is the only issue.
    if len(data) > MAX_DEFINITION_BYTES:
        reason = (
            f"input is {len(data)} bytes; the limit is {MAX_DEFINITION_BYTES} bytes"
        )
        return ("too_large", "/", reason)
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        return ("encoding_invalid", "/", f"invalid UTF-8 at byte offset {error.start}")
    text = text.removeprefix(_BYTE_ORDER_MARK)
    # The DTD ban removes entity expansion attacks before the parser sees the text.
    for construct in _FORBIDDEN_CONSTRUCTS:
        if construct in text:
            return ("dtd_forbidden", "/", f"found {construct}")
    try:
        return fromstring(text)  # noqa: S314 - parsing trusted local configuration file
    except ET.ParseError as error:
        line, column = error.position
        return ("xml_malformed", "/", f"line {line}, column {column}: {error.msg}")


def _element_path(parent: str, element: ET.Element, position: int) -> str:
    """Return the path of a child element with its position and stripped name.

    Args:
        parent: The path of the parent element.
        element: The child element.
        position: The 1-based position among the parent's element children.

    Returns:
        A path such as ``/MECECategories/Group[2][@name='Food']``.
    """
    name = (element.get("name") or "").strip()
    # The name predicate is added only when the element carries a usable name.
    suffix = f"[@name='{name}']" if name else ""
    return f"{parent}/{element.tag}[{position}]{suffix}"


def _text_issues(element: ET.Element, path: str) -> list[IssueTuple]:
    """Return ``unexpected_text`` issues for text and child tail text in ``element``.

    Args:
        element: The root, a group, or a category element.
        path: The element's path, used for every issue found inside it.

    Returns:
        One issue per non-whitespace text or tail run.
    """
    runs = [element.text or ""]
    # Tail text of each child sits directly inside this element.
    runs.extend(child.tail or "" for child in element)
    issues: list[IssueTuple] = []
    # Report each run that holds more than whitespace, quoting its start.
    for run in runs:
        stripped = run.strip()
        if stripped:
            issues.append(("unexpected_text", path, stripped[:TEXT_PREVIEW_LIMIT]))
    return issues


def _attribute(
    element: ET.Element, attribute: str, path: str, issues: list[IssueTuple]
) -> str | None:
    """Return the stripped attribute value, or record why it is unusable.

    Args:
        element: The element that should carry the attribute.
        attribute: The attribute name.
        path: The element's path.
        issues: The issue list to append to.

    Returns:
        The stripped value, or ``None`` when the attribute is absent or blank.
    """
    raw = element.get(attribute)
    # Absent and blank attributes are distinct codes so the user can tell them apart.
    if raw is None:
        issues.append(("missing_attribute", f"{path}/@{attribute}", attribute))
        return None
    value = raw.strip()
    if not value:
        issues.append(("empty_attribute", f"{path}/@{attribute}", attribute))
        return None
    return value


class _StructureWalker:
    """Walk one parsed document and collect structural issues and entries.

    The walker is single-use: ``walk`` visits the root, each group, and each
    category once, in document order. It records first positions of names to
    report duplicates and builds model objects only from usable values.

    Attributes:
        issues: The structural issues found so far.
        entries: The usable category entries found so far.
        groups: The groups built so far.
    """

    def __init__(self) -> None:
        """Create an empty walker."""
        self.issues: list[IssueTuple] = []
        self.entries: list[CategoryEntry] = []
        self.groups: list[CategoryGroup] = []
        self._group_paths: dict[str, str] = {}
        self._category_paths: dict[str, str] = {}

    def walk(self, root: ET.Element) -> StructureResult:
        """Apply every structural rule to ``root`` and return the result.

        Args:
            root: The parsed root element.

        Returns:
            The structure result; ``definition`` is ``None`` when issues exist.
        """
        root_path = f"/{root.tag}"
        # A wrong root makes every deeper rule meaningless, so it ends the walk.
        if root.tag != ROOT_TAG:
            reason = f"root tag is '{root.tag}'; expected '{ROOT_TAG}'"
            self.issues.append(("root_invalid", root_path, reason))
            return StructureResult(None, (), tuple(self.issues))
        self.issues.extend(_text_issues(root, root_path))
        # Visit each child of the root; only groups are allowed there.
        for position, child in enumerate(root, start=1):
            path = _element_path(root_path, child, position)
            if child.tag != GROUP_TAG:
                self.issues.append(("unexpected_element", path, child.tag))
                continue
            self._walk_group(child, path)
        definition = None if self.issues else CategoryDefinition(tuple(self.groups))
        return StructureResult(definition, tuple(self.entries), tuple(self.issues))

    def _walk_group(self, group: ET.Element, path: str) -> None:
        """Apply the group rules and walk the group's categories.

        Args:
            group: A ``Group`` element.
            path: The group's element path.
        """
        self.issues.extend(_text_issues(group, path))
        name = _attribute(group, "name", path, self.issues)
        # Duplicate names are reported at the later group with the first position.
        if name is not None:
            first = self._group_paths.setdefault(name, path)
            if first != path:
                reason = f"'{name}' first used at {first}"
                self.issues.append(("duplicate_group_name", path, reason))
        categories: list[Category] = []
        category_count = 0
        # Visit each child of the group; only categories are allowed there.
        for position, child in enumerate(group, start=1):
            child_path = _element_path(path, child, position)
            if child.tag != CATEGORY_TAG:
                self.issues.append(("unexpected_element", child_path, child.tag))
                continue
            category_count += 1
            category = self._walk_category(child, child_path, name)
            if category is not None:
                categories.append(category)
        if category_count == 0:
            self.issues.append(("empty_group", path, name or "(unnamed)"))
        # A group enters the model only when its name is usable.
        if name is not None:
            self.groups.append(CategoryGroup(name=name, categories=tuple(categories)))

    def _walk_category(
        self, element: ET.Element, path: str, group_name: str | None
    ) -> Category | None:
        """Apply the category rules and return the category when usable.

        Args:
            element: A ``Category`` element.
            path: The category's element path.
            group_name: The stripped group name, or ``None`` when unusable.

        Returns:
            The category, or ``None`` when an attribute is absent or blank.
        """
        self.issues.extend(_text_issues(element, path))
        # A category has no element children; each one is reported.
        for position, child in enumerate(element, start=1):
            child_path = _element_path(path, child, position)
            self.issues.append(("unexpected_element", child_path, child.tag))
        # Read all three attributes so every missing or blank one is reported.
        values = [
            _attribute(element, key, path, self.issues) for key in CATEGORY_ATTRIBUTES
        ]
        name, description, rule = values
        if name is None or description is None or rule is None:
            return None
        first = self._category_paths.setdefault(name, path)
        if first != path:
            reason = f"'{name}' first used at {first}"
            self.issues.append(("duplicate_category_name", path, reason))
        # The prefix rule needs a usable group name to compare against.
        if group_name is not None:
            expected = normalize(group_name)
            actual = normalize(first_segment(name))
            if actual != expected:
                reason = f"'{actual}' does not match '{expected}'"
                self.issues.append(("group_prefix_mismatch", f"{path}/@name", reason))
        category = Category(name=name, description=description, rule=rule)
        if group_name is not None:
            self.entries.append(CategoryEntry(path, group_name, category))
        return category


def parse_structure(root: ET.Element) -> StructureResult:
    """Apply the structural rules to a parsed root element.

    Args:
        root: The root element returned by ``preparse``.

    Returns:
        The definition (or ``None``), the usable entries, and the issues.
    """
    return _StructureWalker().walk(root)


def _attribute_text(value: str) -> str:
    """Return ``value`` escaped for a double-quoted XML attribute.

    Args:
        value: A stripped model value.

    Returns:
        The escaped text; tabs and line breaks become character references so the
        value survives attribute-value normalization on reload.
    """
    return escape(value, _ATTRIBUTE_ENTITIES)


def serialize_definition(definition: CategoryDefinition) -> str:
    """Return the canonical XML text of ``definition``.

    The output has an XML declaration, two-space indentation, one ``Group`` per
    group, and one self-closing ``Category`` per category with the attributes in
    the order name, description, rule. Loading the UTF-8 encoding of the output
    returns an equal definition.

    Args:
        definition: The definition to serialize.

    Returns:
        The XML text, ending with a newline.
    """
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f"<{ROOT_TAG}>"]
    # Emit each group and its categories in document order.
    for group in definition.groups:
        lines.append(f'  <{GROUP_TAG} name="{_attribute_text(group.name)}">')
        # Emit one self-closing element per category of this group.
        for category in group.categories:
            lines.append(
                f'    <{CATEGORY_TAG} name="{_attribute_text(category.name)}"'
                f' description="{_attribute_text(category.description)}"'
                f' rule="{_attribute_text(category.rule)}"/>'
            )
        lines.append(f"  </{GROUP_TAG}>")
    lines.append(f"</{ROOT_TAG}>")
    return "\n".join(lines) + "\n"
