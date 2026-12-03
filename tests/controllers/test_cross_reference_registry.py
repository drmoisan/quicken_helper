"""Tests of ``CrossReferenceRegistry``, the one-to-one link store of the controllers.

Covers linking and lookup in both directions, eviction of prior partners, ``None``
rejection, unlinking, clearing, whole-content replacement with validation, the
snapshot ordering and isolation rules, JSON round trips of snapshots, and
operation sequences that check the registry invariant after every step. All
data is in memory.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator

import pytest

from quicken_helper.controllers.cross_reference_registry import (
    CrossReferenceRegistry,
)

type Registry = CrossReferenceRegistry[int, str]
type Operation = Callable[[Registry], None]


def make_registry(*pairs: tuple[int, str]) -> Registry:
    """Build a registry by linking ``pairs`` in order.

    Args:
        pairs: ``(left, right)`` pairs linked one after another.

    Returns:
        Registry: The populated registry.
    """
    registry: Registry = CrossReferenceRegistry()
    # Link each seed pair in order so the snapshot order follows the arguments.
    for left, right in pairs:
        registry.link(left, right)
    return registry


def assert_invariant(registry: Registry) -> None:
    """Assert the one-to-one invariant of ``registry`` through its public API.

    Args:
        registry: Registry under inspection.

    Raises:
        AssertionError: When a lookup disagrees with the snapshot, a value repeats,
            or ``len`` differs from the snapshot length.
    """
    pairs = registry.snapshot()
    # Every snapshot pair must be reachable from both sides.
    for left, right in pairs:
        assert registry.right_of(left) == right, f"right_of({left!r}) != {right!r}"
        assert registry.left_of(right) == left, f"left_of({right!r}) != {left!r}"
    lefts = [left for left, _right in pairs]
    rights = [right for _left, right in pairs]
    assert len(set(lefts)) == len(lefts), f"repeated left value in {pairs!r}"
    assert len(set(rights)) == len(rights), f"repeated right value in {pairs!r}"
    assert len(registry) == len(pairs), f"len {len(registry)} != {len(pairs)}"


def op_link(left: int, right: str) -> Operation:
    """Build an operation that calls ``link(left, right)``.

    Args:
        left: Left value to link.
        right: Right value to link.

    Returns:
        Operation: The operation.
    """

    def apply(registry: Registry) -> None:
        """Link ``left`` and ``right`` on ``registry``."""
        registry.link(left, right)

    return apply


def op_unlink_left(left: int) -> Operation:
    """Build an operation that calls ``unlink_left(left)``.

    Args:
        left: Left value to unlink.

    Returns:
        Operation: The operation.
    """

    def apply(registry: Registry) -> None:
        """Unlink ``left`` from ``registry``."""
        registry.unlink_left(left)

    return apply


def op_unlink_right(right: str) -> Operation:
    """Build an operation that calls ``unlink_right(right)``.

    Args:
        right: Right value to unlink.

    Returns:
        Operation: The operation.
    """

    def apply(registry: Registry) -> None:
        """Unlink ``right`` from ``registry``."""
        registry.unlink_right(right)

    return apply


def op_clear() -> Operation:
    """Build an operation that calls ``clear()``.

    Returns:
        Operation: The operation.
    """

    def apply(registry: Registry) -> None:
        """Clear ``registry``."""
        registry.clear()

    return apply


def op_replace_all(*pairs: tuple[int, str]) -> Operation:
    """Build an operation that calls ``replace_all`` with ``pairs``.

    Args:
        pairs: Replacement pairs.

    Returns:
        Operation: The operation.
    """

    def apply(registry: Registry) -> None:
        """Replace the contents of ``registry`` with ``pairs``."""
        registry.replace_all(pairs)

    return apply


def test_link_sets_both_directions() -> None:
    """After ``link(l, r)`` both lookups and both membership checks see the pair."""
    # Arrange
    registry: Registry = CrossReferenceRegistry()

    # Act
    registry.link(1, "a")

    # Assert
    assert registry.right_of(1) == "a"
    assert registry.left_of("a") == 1
    assert registry.has_left(1) is True
    assert registry.has_right("a") is True


def test_absent_values_return_none_and_false() -> None:
    """Values that hold no pair give ``None`` lookups and ``False`` membership."""
    # Arrange
    registry = make_registry((1, "a"))

    # Act
    results = (
        registry.right_of(2),
        registry.left_of("b"),
        registry.has_left(2),
        registry.has_right("b"),
    )

    # Assert
    assert results == (None, None, False, False)


@pytest.mark.parametrize(
    ("seed", "link", "former_lefts", "former_rights"),
    [
        pytest.param([(1, "old")], (1, "new"), [], ["old"], id="left-only"),
        pytest.param([(2, "a")], (1, "a"), [2], [], id="right-only"),
        pytest.param([(1, "old"), (2, "a")], (1, "a"), [2], ["old"], id="both"),
    ],
)
def test_link_evicts_prior_partner(
    seed: list[tuple[int, str]],
    link: tuple[int, str],
    former_lefts: list[int],
    former_rights: list[str],
) -> None:
    """``link`` removes any pair holding either value, leaving exactly the new pair."""
    # Arrange
    registry = make_registry(*seed)

    # Act
    registry.link(*link)

    # Assert
    assert registry.snapshot() == [link]
    # Each evicted partner must be absent from its own side.
    for left in former_lefts:
        assert registry.has_left(left) is False, f"left {left!r} still linked"
    for right in former_rights:
        assert registry.has_right(right) is False, f"right {right!r} still linked"
    assert_invariant(registry)


def test_relink_existing_pair_is_noop() -> None:
    """Linking a pair that already exists changes neither contents nor order."""
    # Arrange
    registry = make_registry((1, "a"), (2, "b"), (3, "c"))
    before = registry.snapshot()

    # Act
    registry.link(1, "a")

    # Assert
    assert registry.snapshot() == before
    assert len(registry) == 3


@pytest.mark.parametrize(
    ("left", "right"),
    [pytest.param(None, "a", id="left"), pytest.param(1, None, id="right")],
)
def test_link_rejects_none(left: int | None, right: str | None) -> None:
    """``link`` raises ``ValueError`` for a ``None`` argument and changes nothing."""
    # Arrange
    registry: CrossReferenceRegistry[int | None, str | None] = CrossReferenceRegistry()
    registry.link(9, "z")
    before = registry.snapshot()

    # Act / Assert
    with pytest.raises(ValueError, match="None"):
        registry.link(left, right)
    assert registry.snapshot() == before


def test_unlink_left_present_and_absent() -> None:
    """``unlink_left`` returns the removed partner, or ``None`` with no change."""
    # Arrange
    registry = make_registry((1, "a"), (2, "b"))

    # Act
    removed = registry.unlink_left(1)
    snapshot_after_removal = registry.snapshot()
    missing = registry.unlink_left(1)

    # Assert
    assert removed == "a"
    assert registry.has_right("a") is False
    assert snapshot_after_removal == [(2, "b")]
    assert missing is None
    assert registry.snapshot() == snapshot_after_removal


def test_unlink_right_present_and_absent() -> None:
    """``unlink_right`` returns the removed partner, or ``None`` with no change."""
    # Arrange
    registry = make_registry((1, "a"), (2, "b"))

    # Act
    removed = registry.unlink_right("b")
    snapshot_after_removal = registry.snapshot()
    missing = registry.unlink_right("b")

    # Assert
    assert removed == 2
    assert registry.has_left(2) is False
    assert snapshot_after_removal == [(1, "a")]
    assert missing is None
    assert registry.snapshot() == snapshot_after_removal


def test_clear_empties_registry() -> None:
    """``clear`` removes every pair from both sides."""
    # Arrange
    registry = make_registry((1, "a"), (2, "b"))

    # Act
    registry.clear()

    # Assert
    assert len(registry) == 0
    assert registry.snapshot() == []
    assert [registry.has_left(1), registry.has_left(2)] == [False, False]
    assert [registry.has_right("a"), registry.has_right("b")] == [False, False]


def test_replace_all_sets_pairs_in_input_order() -> None:
    """``replace_all`` replaces the contents with the input pairs in input order."""
    # Arrange
    registry = make_registry((9, "z"), (1, "a"))

    # Act
    registry.replace_all([(3, "c"), (1, "x"), (2, "y")])

    # Assert
    assert registry.snapshot() == [(3, "c"), (1, "x"), (2, "y")]
    assert registry.has_left(9) is False
    assert registry.has_right("a") is False
    assert_invariant(registry)


def test_replace_all_accepts_generator() -> None:
    """``replace_all`` reads a single-pass generator once and stores every pair."""
    # Arrange
    registry: Registry = CrossReferenceRegistry()

    def generate() -> Iterator[tuple[int, str]]:
        """Yield two pairs once."""
        yield (1, "a")
        yield (2, "b")

    # Act
    registry.replace_all(generate())

    # Assert
    assert registry.snapshot() == [(1, "a"), (2, "b")]


@pytest.mark.parametrize(
    ("pairs", "offending"),
    [
        pytest.param([(1, "a"), (7, "b"), (7, "c")], 7, id="duplicate-left"),
        pytest.param([(1, "a"), (2, "dup"), (3, "dup")], "dup", id="duplicate-right"),
        pytest.param([(1, "a"), (4, "p"), (4, "p")], 4, id="repeated-pair"),
        pytest.param([(1, "a"), (None, "b")], None, id="none-left"),
        pytest.param([(1, "a"), (2, None)], None, id="none-right"),
    ],
)
def test_replace_all_rejects_invalid_input(
    pairs: list[tuple[int | None, str | None]], offending: int | str | None
) -> None:
    """Non-injective or ``None``-bearing input raises and leaves the registry unchanged."""
    # Arrange
    registry: CrossReferenceRegistry[int | None, str | None] = CrossReferenceRegistry()
    registry.link(9, "z")
    before = registry.snapshot()

    # Act / Assert
    with pytest.raises(ValueError, match=re.escape(repr(offending))):
        registry.replace_all(pairs)
    assert registry.snapshot() == before


def test_snapshot_order_rules() -> None:
    """Existing left values keep their position; new and re-added left values append."""
    # Arrange
    registry = make_registry((1, "a"), (2, "b"), (3, "c"))

    # Act
    registry.link(1, "x")
    after_rebind = registry.snapshot()
    registry.link(4, "d")
    after_new = registry.snapshot()
    registry.unlink_left(2)
    registry.link(2, "e")
    after_readd = registry.snapshot()
    registry.link(5, "c")
    after_right_eviction = registry.snapshot()

    # Assert
    assert after_rebind == [(1, "x"), (2, "b"), (3, "c")]
    assert after_new == [(1, "x"), (2, "b"), (3, "c"), (4, "d")]
    assert after_readd == [(1, "x"), (3, "c"), (4, "d"), (2, "e")]
    assert after_right_eviction == [(1, "x"), (4, "d"), (2, "e"), (5, "c")]


def test_snapshot_is_isolated() -> None:
    """A returned snapshot is independent of the registry in both directions."""
    # Arrange
    registry = make_registry((1, "a"))
    first = registry.snapshot()

    # Act
    first.append((2, "b"))
    second = registry.snapshot()
    registry.link(3, "c")

    # Assert: the appended item stayed in ``first``, and the later link reached
    # neither earlier list.
    assert first == [(1, "a"), (2, "b")]
    assert second == [(1, "a")]
    assert registry.snapshot() == [(1, "a"), (3, "c")]


@pytest.mark.parametrize(
    "pairs",
    [
        pytest.param([(1, 10), (2, 20)], id="int"),
        pytest.param([("a", "A"), ("b", "B")], id="str"),
    ],
)
def test_snapshot_json_round_trip(pairs: list[tuple[int | str, int | str]]) -> None:
    """A snapshot of ``int`` or ``str`` keys round-trips through JSON as lists."""
    # Arrange
    registry: CrossReferenceRegistry[int | str, int | str] = CrossReferenceRegistry()
    registry.replace_all(pairs)
    snapshot = registry.snapshot()

    # Act
    decoded = json.loads(json.dumps(snapshot))

    # Assert
    assert decoded == [[left, right] for left, right in snapshot]


def test_len_counts_pairs() -> None:
    """``len`` counts pairs and does not grow when a link evicts a pair."""
    # Arrange
    registry: Registry = CrossReferenceRegistry()
    empty_len = len(registry)

    # Act
    registry.link(1, "a")
    registry.link(2, "b")
    two_len = len(registry)
    registry.link(1, "b")

    # Assert
    assert (empty_len, two_len, len(registry)) == (0, 2, 1)


@pytest.mark.parametrize(
    ("operations", "expected"),
    [
        pytest.param(
            [op_link(1, "a"), op_link(1, "b")], [(1, "b")], id="link-evict-left"
        ),
        pytest.param(
            [op_link(1, "a"), op_link(2, "a")], [(2, "a")], id="link-evict-right"
        ),
        pytest.param(
            [op_link(1, "a"), op_link(2, "b"), op_link(1, "b")],
            [(1, "b")],
            id="link-evict-both",
        ),
        pytest.param(
            [op_link(1, "a"), op_link(2, "b"), op_link(1, "a")],
            [(1, "a"), (2, "b")],
            id="relink-noop",
        ),
        pytest.param(
            [op_link(1, "a"), op_link(2, "b"), op_unlink_left(1), op_unlink_left(5)],
            [(2, "b")],
            id="unlink-left",
        ),
        pytest.param(
            [
                op_link(1, "a"),
                op_link(2, "b"),
                op_unlink_right("b"),
                op_unlink_right("q"),
            ],
            [(1, "a")],
            id="unlink-right",
        ),
        pytest.param(
            [op_link(1, "a"), op_clear(), op_link(2, "a")],
            [(2, "a")],
            id="clear-then-link",
        ),
        pytest.param(
            [op_link(9, "z"), op_replace_all((1, "a"), (2, "b")), op_link(3, "a")],
            [(2, "b"), (3, "a")],
            id="replace-all-then-link",
        ),
    ],
)
def test_operation_sequences_preserve_invariant(
    operations: list[Operation], expected: list[tuple[int, str]]
) -> None:
    """The one-to-one invariant holds after every step of each operation sequence."""
    # Arrange
    registry: Registry = CrossReferenceRegistry()

    # Act / Assert: apply each step and check the invariant immediately after it.
    for operation in operations:
        operation(registry)
        assert_invariant(registry)

    # Assert
    assert registry.snapshot() == expected
