# quicken_helper/controllers/cross_reference_registry.py
"""In-memory one-to-one link store shared by the matching sessions.

``CrossReferenceRegistry`` holds pairs of hashable values under the rule that each
left value and each right value appears in at most one pair. ``MatchSession`` uses
it for bank-index to Excel-index pairings, and ``CategoryMatchSession`` uses it for
Excel-category to QIF-category mappings. The module depends only on the standard
library and performs no I/O.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable


class CrossReferenceRegistry[L: Hashable, R: Hashable]:
    """One-to-one link store between a left value space and a right value space.

    Purpose:
        Keep a set of ``(left, right)`` pairs in which every left value and every
        right value occurs at most once, with constant-time lookup in both
        directions and a plain-data snapshot for serialization.

    Responsibilities:
        Creates, removes, replaces, and looks up pairs, and rejects ``None`` values.
        It does not validate values against any domain list, persist state, or
        emit log records; callers own those concerns.

    Usage:
        Create an empty registry, call ``link`` and the ``unlink_*`` methods as
        pairs change, read with ``right_of``, ``left_of``, ``has_left``, and
        ``has_right``, and call ``snapshot`` for an ordered copy of the pairs.
        ``replace_all`` swaps the whole content after validating the input.

    High-level flow:
        ``link`` removes any pair that holds either value, then records the new
        pair in both internal dictionaries. Removal operations delete the entry
        from both dictionaries together.

    Invariants:
        ``_right_by_left`` and ``_left_by_right`` are exact inverses after every
        public operation, so ``len`` equals the size of each. Snapshot order is
        the insertion order of left values: rebinding an existing left value keeps
        its position, and a new or re-added left value is appended.

    Side effects:
        Mutation of the registry's own dictionaries only.

    Attributes:
        _right_by_left: Map from each linked left value to its right partner; its
            key order defines the snapshot order.
        _left_by_right: Map from each linked right value to its left partner.
    """

    def __init__(self) -> None:
        """Create an empty registry.

        Returns:
            None.
        """
        self._right_by_left: dict[L, R] = {}
        self._left_by_right: dict[R, L] = {}

    def link(self, left: L, right: R) -> None:
        """Create the pair ``(left, right)``, evicting any pair that holds either value.

        Linking a pair that already exists is a no-op, so contents and snapshot
        order are unchanged. When ``left`` already holds a pair, it keeps its
        snapshot position and only its partner changes.

        Args:
            left: Left value of the new pair; must not be ``None``.
            right: Right value of the new pair; must not be ``None``.

        Returns:
            None.

        Raises:
            ValueError: When ``left`` or ``right`` is ``None``; the registry is
                unchanged.
        """
        # Reject None before any change so a failed call leaves the store intact.
        if left is None or right is None:
            raise ValueError(
                f"link values must not be None: left={left!r}, right={right!r}"
            )
        # An identical existing pair needs no work and must not disturb the order.
        if left in self._right_by_left and self._right_by_left[left] == right:
            return
        # Evict the current partner of ``left`` from the right-side index; the
        # left key itself is reassigned below so it keeps its snapshot position.
        old_right = self._right_by_left.get(left)
        if old_right is not None:
            del self._left_by_right[old_right]
        # Evict the pair that currently holds ``right`` under another left value.
        old_left = self._left_by_right.pop(right, None)
        if old_left is not None:
            del self._right_by_left[old_left]
        self._right_by_left[left] = right
        self._left_by_right[right] = left

    def unlink_left(self, left: L) -> R | None:
        """Remove the pair that holds ``left``.

        Args:
            left: Left value whose pair is removed.

        Returns:
            R | None: The removed right partner, or ``None`` when ``left`` holds no
            pair (the registry is then unchanged).
        """
        right = self._right_by_left.pop(left, None)
        # Only a present pair has a right-side entry to delete.
        if right is not None:
            del self._left_by_right[right]
        return right

    def unlink_right(self, right: R) -> L | None:
        """Remove the pair that holds ``right``.

        Args:
            right: Right value whose pair is removed.

        Returns:
            L | None: The removed left partner, or ``None`` when ``right`` holds no
            pair (the registry is then unchanged).
        """
        left = self._left_by_right.pop(right, None)
        # Only a present pair has a left-side entry to delete.
        if left is not None:
            del self._right_by_left[left]
        return left

    def right_of(self, left: L) -> R | None:
        """Return the right partner of ``left`` without mutating the registry.

        Args:
            left: Left value to look up.

        Returns:
            R | None: The partner, or ``None`` when ``left`` holds no pair.
        """
        return self._right_by_left.get(left)

    def left_of(self, right: R) -> L | None:
        """Return the left partner of ``right`` without mutating the registry.

        Args:
            right: Right value to look up.

        Returns:
            L | None: The partner, or ``None`` when ``right`` holds no pair.
        """
        return self._left_by_right.get(right)

    def has_left(self, left: L) -> bool:
        """Return whether ``left`` holds a pair.

        Args:
            left: Left value to test.

        Returns:
            bool: ``True`` when ``left`` is linked.
        """
        return left in self._right_by_left

    def has_right(self, right: R) -> bool:
        """Return whether ``right`` holds a pair.

        Args:
            right: Right value to test.

        Returns:
            bool: ``True`` when ``right`` is linked.
        """
        return right in self._left_by_right

    def clear(self) -> None:
        """Remove every pair.

        Returns:
            None.
        """
        self._right_by_left.clear()
        self._left_by_right.clear()

    def replace_all(self, pairs: Iterable[tuple[L, R]]) -> None:
        """Replace the whole content with ``pairs`` after validating the input.

        The iterable is read once. Validation runs over the whole input before any
        change, so a rejected input leaves the registry unchanged. On success the
        contents equal the input pairs in input order.

        Args:
            pairs: ``(left, right)`` pairs; a single-pass iterator is accepted.

        Returns:
            None.

        Raises:
            ValueError: When a value is ``None``, a left value repeats, or a right
                value repeats (an identical repeated pair included). The message
                holds the ``repr`` of the first offending value in input order.
        """
        items = list(pairs)
        seen_left: set[L] = set()
        seen_right: set[R] = set()
        # Validate every pair in input order, checking the left value before the
        # right value, so the first offending value is the one reported.
        for left, right in items:
            if left is None:
                raise ValueError(f"replace_all left value must not be None: {left!r}")
            if left in seen_left:
                raise ValueError(f"replace_all repeated left value: {left!r}")
            if right is None:
                raise ValueError(f"replace_all right value must not be None: {right!r}")
            if right in seen_right:
                raise ValueError(f"replace_all repeated right value: {right!r}")
            seen_left.add(left)
            seen_right.add(right)
        self.clear()
        # Record each validated pair in input order; no eviction can occur.
        for left, right in items:
            self._right_by_left[left] = right
            self._left_by_right[right] = left

    def snapshot(self) -> list[tuple[L, R]]:
        """Return a new list of the pairs in left-value insertion order.

        Returns:
            list[tuple[L, R]]: A copy that later registry operations do not change
            and whose mutation does not change the registry.
        """
        return list(self._right_by_left.items())

    def __len__(self) -> int:
        """Return the number of pairs.

        Returns:
            int: Pair count.
        """
        return len(self._right_by_left)
