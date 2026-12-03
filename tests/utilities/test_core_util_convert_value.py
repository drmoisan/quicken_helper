"""Edge-case tests for ``convert_value`` and ``from_dict`` in ``core_util``.

Covers union unwrapping, dataclass and enum conversion failures, ``Annotated`` and
string-alias normalization, protocol conversion through the module-level
``protocol_implementation`` registry (mutated only through ``monkeypatch``), the
direct-construction fallback, and the ``from_dict`` guards, which raise
``TypeError`` naming the source type of a non-mapping source or the first
non-string key of a mapping source.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Annotated, Literal, Protocol, runtime_checkable

import pytest

from quicken_helper.data_model.interfaces import EnumClearedStatus
from quicken_helper.data_model.q_wrapper.q_split import QSplit
from quicken_helper.utilities import core_util
from quicken_helper.utilities.core_util import convert_value, from_dict


@runtime_checkable
class Greeter(Protocol):
    """Runtime-checkable protocol used to exercise protocol conversion."""

    def greet(self) -> str:
        """Return a greeting."""
        ...


class Named(Protocol):
    """Protocol without ``runtime_checkable``; conversion cannot ``isinstance``-check it."""

    def name_of(self) -> str:
        """Return a name."""
        ...


@dataclass
class GreeterImpl:
    """Dataclass implementation of ``Greeter`` built from a mapping."""

    name: str = ""

    def greet(self) -> str:
        """Return a greeting naming ``name``.

        Returns:
            str: ``hello <name>``.
        """
        return f"hello {self.name}"

    def name_of(self) -> str:
        """Return ``name`` so the class also satisfies ``Named``.

        Returns:
            str: The stored name.
        """
        return self.name


class Wrapper:
    """Plain class built by the direct-construction fallback."""

    def __init__(self, value: object) -> None:
        """Store the constructor argument.

        Args:
            value: Any value.
        """
        self.value = value


class Unbuildable:
    """Plain class whose constructor always fails."""

    def __init__(self, value: object) -> None:
        """Reject every value.

        Args:
            value: Any value.

        Raises:
            RuntimeError: Always.
        """
        raise RuntimeError(f"cannot build from {value!r}")


@pytest.mark.parametrize(("value", "expected"), [("7", 7), (None, None)])
def test_convert_value_optional_union_none_first(
    value: object, expected: object
) -> None:
    """A union listing ``None`` first skips ``NoneType`` and converts to the next member."""
    # Act
    result = convert_value(None | int, value)

    # Assert
    assert result == expected


def test_convert_value_union_total_failure_raises() -> None:
    """A value that fits no union member raises ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError, match="Cannot convert"):
        convert_value(int | None, "not a number")


def test_convert_value_dataclass_from_non_mapping_raises() -> None:
    """A dataclass target with a non-mapping value raises ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError, match="Expected dict-like for QSplit"):
        convert_value(QSplit, 5)


def test_convert_value_enum_by_name_and_unknown_name() -> None:
    """An enum converts by member name; an unknown name raises ``ValueError``."""
    # Act
    by_name = convert_value(EnumClearedStatus, "RECONCILED")

    # Assert
    assert by_name is EnumClearedStatus.RECONCILED
    with pytest.raises(ValueError, match="is not a valid EnumClearedStatus"):
        convert_value(EnumClearedStatus, "BOGUS")


def test_convert_value_enum_unknown_name_raises() -> None:
    """A non-string value that matches no member raises ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError, match="is not a valid EnumClearedStatus"):
        convert_value(EnumClearedStatus, 99)


def test_convert_value_unwraps_annotated() -> None:
    """``Annotated`` wrappers are unwrapped to the runtime type or generic they carry."""
    # Act
    scalar = convert_value(Annotated[int, "meta"], "3")
    generic = convert_value(Annotated[list[int], "meta"], ["1", "2"])

    # Assert
    assert scalar == 3
    assert generic == [1, 2]


def test_convert_value_annotated_forward_reference_raises() -> None:
    """An ``Annotated`` forward reference cannot be normalized and raises ``TypeError``."""
    # Act / Assert
    with pytest.raises(TypeError, match="Cannot normalize to a runtime type"):
        convert_value(Annotated["int", "meta"], "3")


def test_convert_value_unconvertible_generic_raises() -> None:
    """A generic with no converter (``Literal``) falls through to ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError, match="know how to convert"):
        convert_value(Annotated[Literal["a"], "meta"], "a")


@pytest.mark.parametrize(
    ("alias", "value", "expected"),
    [
        ("int", "4", 4),
        ("float", "1.5", 1.5),
        ("str", 12, "12"),
        ("bool", "true", True),
        ("Decimal", "2.50", Decimal("2.50")),
    ],
)
def test_convert_value_resolves_string_alias(
    alias: str, value: object, expected: object
) -> None:
    """Each supported string alias maps to its runtime type before conversion."""
    # Act
    result = convert_value(alias, value)

    # Assert
    assert result == expected
    assert type(result) is type(expected)


def test_convert_value_unknown_string_alias_raises() -> None:
    """An unsupported string alias raises ``TypeError``."""
    # Act / Assert
    with pytest.raises(TypeError, match="Unknown type alias"):
        convert_value("complex", "1")


def test_convert_value_unnormalizable_type_raises() -> None:
    """A target that is neither a type, alias, nor generic raises ``TypeError``."""
    # Act / Assert
    with pytest.raises(TypeError, match="Cannot normalize to a runtime type"):
        convert_value(42, "1")


def test_convert_value_uses_registered_protocol_implementation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A runtime protocol converts through its registered implementation or passes a conforming value."""
    # Arrange
    monkeypatch.setitem(core_util.protocol_implementation, Greeter, GreeterImpl)
    existing = GreeterImpl(name="kept")

    # Act
    converted = convert_value(Greeter, {"name": "ada"})
    passed_through = convert_value(Greeter, existing)

    # Assert
    assert isinstance(converted, GreeterImpl)
    assert converted.greet() == "hello ada"
    assert passed_through is existing


def test_convert_value_protocol_without_viable_implementation_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A runtime protocol raises ``TypeError`` without an implementation or when conversion misses it."""
    # Arrange
    monkeypatch.delitem(core_util.protocol_implementation, Greeter, raising=False)

    # Act / Assert
    with pytest.raises(TypeError, match="does not implement protocol Greeter"):
        convert_value(Greeter, "plain text")
    monkeypatch.setitem(core_util.protocol_implementation, Greeter, int)
    with pytest.raises(TypeError, match="does not implement protocol Greeter"):
        convert_value(Greeter, "5")


def test_convert_value_non_runtime_protocol(monkeypatch: pytest.MonkeyPatch) -> None:
    """A non-runtime protocol passes values through or converts to a registered implementation."""
    # Arrange
    raw = {"name": "grace"}

    # Act
    passed = convert_value(Named, raw)
    monkeypatch.setitem(core_util.protocol_implementation, Named, GreeterImpl)
    converted = convert_value(Named, raw)

    # Assert
    assert passed is raw
    assert isinstance(converted, GreeterImpl)
    assert converted.name_of() == "grace"


def test_convert_value_fallback_construction() -> None:
    """A plain class is constructed directly from the value."""
    # Act
    result = convert_value(Wrapper, "payload")

    # Assert
    assert isinstance(result, Wrapper)
    assert result.value == "payload"


def test_convert_value_fallback_construction_failure_raises() -> None:
    """A plain class whose constructor fails raises ``ValueError``."""
    # Act / Assert
    with pytest.raises(ValueError, match="know how to convert str"):
        convert_value(Unbuildable, "payload")


def test_from_dict_delegates_non_type_target_to_convert_value() -> None:
    """Non-class and non-dataclass targets are delegated to ``convert_value``."""
    # Act
    generic = from_dict(list[int], ["1", "2"])
    scalar = from_dict(int, "5")

    # Assert
    assert generic == [1, 2]
    assert scalar == 5


def test_from_dict_rejects_non_string_keys() -> None:
    """A dataclass target with a non-string-keyed mapping raises ``TypeError``."""
    # Act / Assert
    with pytest.raises(TypeError, match="string-keyed mapping for QSplit"):
        from_dict(QSplit, {1: "Food"})


def test_from_dict_rejects_non_mapping_source() -> None:
    """A dataclass target with a list source raises ``TypeError`` naming ``list``."""
    # Act / Assert
    with pytest.raises(TypeError, match="string-keyed mapping") as excinfo:
        from_dict(QSplit, ["Food"])
    assert "list" in str(excinfo.value)


def test_from_dict_names_first_non_string_key() -> None:
    """The error names the first non-string key, not the first key of the mapping."""
    # Arrange
    source: dict[object, str] = {"category": "Food", 7: "x"}

    # Act / Assert
    with pytest.raises(TypeError, match="string-keyed mapping") as excinfo:
        from_dict(QSplit, source)
    message = str(excinfo.value)
    assert "7" in message
    assert "'category'" not in message
