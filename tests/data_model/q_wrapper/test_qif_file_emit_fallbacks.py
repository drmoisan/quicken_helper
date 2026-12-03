"""Fallback emitter tests for ``QuickenFile.emit_section``, ``emit_qif``, and ``to_dict``.

``emit_section`` tolerates several emitter shapes through a best-effort helper. The
stub classes below each present one shape, so every test drives the helper through
the public ``emit_section`` entry point. ``to_dict`` is exercised with stub items
only; the serialization of each value object is asserted in its own test module.
"""

from __future__ import annotations

import io
from typing import TYPE_CHECKING, cast

import pytest

from quicken_helper.data_model.interfaces import QuickenSections
from quicken_helper.data_model.q_wrapper.q_file import QuickenFile

if TYPE_CHECKING:
    from quicken_helper.data_model.interfaces import (
        HasEmitQifWithHeader,
        IAccount,
        ICategory,
        ITag,
        ITransaction,
        RecursiveDictStr,
    )


def emit_all(items: list[object]) -> str:
    """Run ``QuickenFile.emit_section`` over stub items.

    Args:
        items: Stub objects exposing one emitter shape each.

    Returns:
        str: The newline-joined section text.
    """
    return QuickenFile().emit_section(cast("list[HasEmitQifWithHeader]", items))


class NoEmitter:
    """Stub with no recognized emitter method; ``emit_section`` must reject it."""


class BadSignatureCallable:
    """Callable whose ``__signature__`` is not a ``Signature``.

    ``inspect.signature`` raises ``TypeError`` for it, which sends the helper down
    its no-signature call paths. ``mode`` selects how the call responds:
    ``"keyword"`` accepts ``with_header``; ``"no_args"`` rejects keywords and
    answers a bare call; ``"broken"`` rejects keywords and raises
    ``AttributeError`` on a bare call.
    """

    __signature__ = "not a signature"

    def __init__(self, mode: str) -> None:
        """Store the response mode.

        Args:
            mode: One of ``"keyword"``, ``"no_args"``, or ``"broken"``.
        """
        self.mode = mode

    def __call__(self, *args: object, **kwargs: object) -> str:
        """Respond according to the configured mode.

        Args:
            *args: Positional arguments (must be empty).
            **kwargs: Keyword arguments; ``with_header`` in keyword mode.

        Returns:
            str: A marker naming the call path taken.

        Raises:
            TypeError: When keywords are given outside keyword mode.
            AttributeError: For a bare call in broken mode.
        """
        # Route by mode: keyword mode answers the keyword call; other modes
        # reject keywords so the helper retries with a bare call.
        if self.mode == "keyword":
            return f"keyword:{kwargs['with_header']}"
        if kwargs:
            raise TypeError("keywords not accepted")
        if self.mode == "broken":
            raise AttributeError("no bare call")
        return "no_args"


class BadSignatureItem:
    """Item whose ``emit_qif`` is a ``BadSignatureCallable`` and whose ``to_qif`` is normal."""

    def __init__(self, mode: str) -> None:
        """Attach a bad-signature emitter.

        Args:
            mode: Response mode passed to ``BadSignatureCallable``.
        """
        self.emit_qif = BadSignatureCallable(mode)

    def to_qif(self) -> str:
        """Return the fallback marker used after a broken ``emit_qif``.

        Returns:
            str: ``"to_qif"``.
        """
        return "to_qif"


class PositionalEmitter:
    """Emitter that takes ``with_header`` positionally."""

    def emit_qif(self, flag: bool) -> str:
        """Return the received flag.

        Args:
            flag: The positional header flag.

        Returns:
            str: ``positional:<flag>``.
        """
        return f"positional:{flag}"


class PositionalRejectingEmitter:
    """Emitter with an optional positional parameter that rejects a supplied value."""

    def emit_qif(self, flag: object = None) -> str:
        """Reject a positional value and answer a bare call.

        Args:
            flag: Must be ``None``.

        Returns:
            str: ``"bare"``.

        Raises:
            TypeError: When a value is supplied.
        """
        if flag is not None:
            raise TypeError("no positional value")
        return "bare"


class TwoArgumentEmitter:
    """Emitter whose ``emit_qif`` needs two positionals, so the helper falls back to ``emit``."""

    def emit_qif(self, first: object, second: object) -> str:
        """Return both arguments (never reached through ``emit_section``).

        Args:
            first: First positional value.
            second: Second positional value.

        Returns:
            str: Both values joined.
        """
        return f"{first}{second}"

    def emit(self) -> str:
        """Return the fallback marker.

        Returns:
            str: ``"two_argument_fallback"``.
        """
        return "two_argument_fallback"


class NoArgumentEmitter:
    """Emitter that takes no parameters."""

    def emit_qif(self) -> str:
        """Return a fixed marker.

        Returns:
            str: ``"no_argument"``.
        """
        return "no_argument"


class OutOnlyEmitter:
    """Emitter that writes to a required keyword-only ``out`` buffer."""

    def emit_qif(self, *, out: io.StringIO) -> None:
        """Write a marker to ``out``.

        Args:
            out: Destination buffer.
        """
        out.write("out_only")


class OutAndHeaderEmitter:
    """Emitter that requires both ``out`` and ``with_header`` as keywords."""

    def emit_qif(self, *, out: io.StringIO, with_header: bool) -> None:
        """Write the header flag to ``out``.

        Args:
            out: Destination buffer.
            with_header: Header flag.
        """
        out.write(f"out_header:{with_header}")


class FailingOutEmitter:
    """Emitter whose ``out`` retry raises, so the helper moves to the next method."""

    def emit_qif(self, *, out: io.StringIO) -> None:
        """Raise on every call.

        Args:
            out: Destination buffer (unused).

        Raises:
            ValueError: Always.
        """
        raise ValueError(f"cannot write to {type(out).__name__}")

    def emit(self) -> str:
        """Return the fallback marker.

        Returns:
            str: ``"emit"``.
        """
        return "emit"


class NoneThenOutEmitter:
    """Emitter that returns ``None`` unless an ``out`` buffer is supplied."""

    def emit_qif(
        self, with_header: bool = False, out: io.StringIO | None = None
    ) -> None:
        """Write to ``out`` when given; otherwise return ``None``.

        Args:
            with_header: Header flag.
            out: Optional destination buffer.
        """
        if out is not None:
            out.write(f"buffered:{with_header}")


class NoneOutOnlyEmitter:
    """Emitter without ``with_header`` that returns ``None`` unless ``out`` is given."""

    def emit_qif(self, out: object = None) -> None:
        """Write to ``out`` only when it is a buffer.

        Args:
            out: Optional destination buffer.
        """
        if isinstance(out, io.StringIO):
            out.write("buffered_only")


class NoneRaisingOutEmitter:
    """Emitter that returns ``None`` and raises when retried with ``out``."""

    def emit_qif(self, out: object = None) -> None:
        """Raise when a buffer is supplied.

        Args:
            out: Optional destination buffer.

        Raises:
            ValueError: When ``out`` is a buffer.
        """
        if isinstance(out, io.StringIO):
            raise ValueError("retry failed")


class NonePlainEmitter:
    """Emitter that returns ``None`` and has no ``out`` parameter."""

    def emit_qif(self) -> None:
        """Return ``None``."""


class DictStub:
    """Item stub exposing ``to_dict`` for ``QuickenFile.to_dict``."""

    def __init__(self, label: str) -> None:
        """Store the label returned by ``to_dict``.

        Args:
            label: Text placed in the serialized dictionary.
        """
        self.label = label

    def to_dict(self) -> dict[str, RecursiveDictStr]:
        """Return a one-key dictionary.

        Returns:
            dict[str, RecursiveDictStr]: ``{"label": <label>}``.
        """
        return {"label": self.label}

    def emit_qif(self, *, with_header: bool = True) -> str:
        """Return the label with the header flag.

        Args:
            with_header: Header flag.

        Returns:
            str: ``<label>:<with_header>``.
        """
        return f"{self.label}:{with_header}"


def test_emit_section_skips_item_without_emitter() -> None:
    """An item with no emitter method raises ``AttributeError``."""
    # Arrange
    items: list[object] = [NoEmitter()]

    # Act / Assert
    with pytest.raises(AttributeError, match="does not implement an emit method"):
        emit_all(items)


@pytest.mark.parametrize(
    ("mode", "expected"),
    [("keyword", "keyword:True"), ("no_args", "no_args"), ("broken", "to_qif")],
)
def test_emit_section_handles_signature_failure(mode: str, expected: str) -> None:
    """A callable without a usable signature is called by keyword, bare, or skipped."""
    # Arrange
    items: list[object] = [BadSignatureItem(mode)]

    # Act
    result = emit_all(items)

    # Assert
    assert result == expected


def test_emit_section_calls_positional_and_no_argument_emitters() -> None:
    """Positional, positional-rejecting, and no-argument emitters are each called."""
    # Arrange
    items: list[object] = [
        PositionalEmitter(),
        PositionalRejectingEmitter(),
        NoArgumentEmitter(),
        TwoArgumentEmitter(),
    ]

    # Act
    result = emit_all(items)

    # Assert
    assert result.split("\n") == [
        "positional:True",
        "bare",
        "no_argument",
        "two_argument_fallback",
    ]


def test_emit_section_retries_with_out_buffer() -> None:
    """Emitters needing an ``out`` buffer, or returning ``None``, are retried with one."""
    # Arrange
    items: list[object] = [
        OutAndHeaderEmitter(),
        OutOnlyEmitter(),
        FailingOutEmitter(),
        NoneThenOutEmitter(),
        NoneOutOnlyEmitter(),
        NoneRaisingOutEmitter(),
        NonePlainEmitter(),
    ]

    # Act
    result = emit_all(items)

    # Assert
    assert result.split("\n") == [
        "out_header:True",
        "out_only",
        "emit",
        "buffered:False",
        "buffered_only",
        "",
        "",
    ]


def test_emit_qif_writes_accounts_and_transactions_sections() -> None:
    """``emit_qif`` emits the accounts and transactions sections when selected."""
    # Arrange
    quicken_file = QuickenFile(
        sections=QuickenSections.ACCOUNTS | QuickenSections.TRANSACTIONS,
        accounts=[cast("IAccount", DictStub("account"))],
        transactions=[cast("ITransaction", DictStub("txn"))],
    )

    # Act
    result = quicken_file.emit_qif()

    # Assert
    assert result == "account:True\ntxn:True"


def test_to_dict_serializes_sections() -> None:
    """``to_dict`` serializes the section mask and every item list."""
    # Arrange
    quicken_file = QuickenFile(
        sections=QuickenSections.TAGS,
        tags=[cast("ITag", DictStub("tag"))],
        categories=[cast("ICategory", DictStub("category"))],
        accounts=[cast("IAccount", DictStub("account"))],
        transactions=[cast("ITransaction", DictStub("txn"))],
    )

    # Act
    result = quicken_file.to_dict()

    # Assert
    assert result == {
        "sections": str(QuickenSections.TAGS),
        "tags": [{"label": "tag"}],
        "categories": [{"label": "category"}],
        "accounts": [{"label": "account"}],
        "transactions": [{"label": "txn"}],
    }
