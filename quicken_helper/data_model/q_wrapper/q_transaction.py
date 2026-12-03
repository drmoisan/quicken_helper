from __future__ import annotations

from _decimal import Decimal
from dataclasses import dataclass, field
from datetime import date
from functools import total_ordering
from typing import TYPE_CHECKING, Final

from quicken_helper.data_model.interfaces import (
    EnumClearedStatus,
    IAccount,
    IComparable,
    IEquatable,
    IHeader,
    ISecurity,
    ISplit,
    IToDict,
    ITransaction,
    RecursiveDictStr,
)

from . import qif_codes as emit_q
from .q_account import QAccount
from .q_security import QSecurity
from .qif_header import QifHeader

# sentinels for "not set"
_MISSING_SECURITY: Final[ISecurity] = QSecurity(
    "", Decimal(0), Decimal(0), Decimal(0), Decimal(0)
)
_MISSING_DATE: Final[date] = date(1900, 1, 1)
_MISSING_CLEARED: Final[EnumClearedStatus] = EnumClearedStatus.UNKNOWN


def _empty_splits() -> list[ISplit]:
    """Return a new empty split list for one transaction.

    The ``splits`` field uses this factory so that every instance owns its own
    list; no instance shares a list object with another.

    Returns:
        list[ISplit]: A new, empty list.
    """
    return []


@total_ordering
@dataclass
class QTransaction:
    """
    Represents a single QIF transaction.
    """

    # region Core Fields

    account: IAccount = field(default_factory=QAccount)
    type: IHeader = field(default_factory=lambda: QifHeader(code=""))
    date: date = field(default_factory=lambda: _MISSING_DATE)
    action_chk: str = ""
    amount: Decimal = Decimal(0)
    cleared: EnumClearedStatus = field(default_factory=lambda: _MISSING_CLEARED)
    payee: str = field(default_factory=str)
    memo: str = field(default_factory=str)
    category: str = field(default_factory=str)
    tag: str = field(default_factory=str)

    # endregion Core Fields

    # region Optional Fields With Sentinel Pattern

    splits: list[ISplit] = field(default_factory=_empty_splits)
    security: ISecurity = field(default_factory=lambda: _MISSING_SECURITY)

    def is_valid(self) -> bool:
        """Return True when the transaction carries the fields required for output.

        A transaction needs a real date and a non-zero amount. It also needs a
        category unless it holds splits, which then carry the categories.

        Returns:
            bool: True when the required fields are present.
        """
        # A blank top-level category is accepted when splits exist, because the
        # merge flow (apply_excel_splits with clear_top_category=True) clears the
        # category of every transaction that receives splits.
        return (
            self.date != _MISSING_DATE
            and self.amount != Decimal(0)
            and (self.category != "" or self.splits_exist())
        )

    def security_exists(self) -> bool:
        return self.security is not _MISSING_SECURITY

    def splits_exist(self) -> bool:
        """Return True when the transaction holds at least one split.

        Returns:
            bool: False for the default and for an explicit empty list.
        """
        return bool(self.splits)

    # endregion Optional Fields With Sentinel Pattern

    # region IEquatable

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ITransaction):
            return NotImplemented
        return (
            self.account == other.account
            and self.type == other.type
            and self.date == other.date
            and self.payee == other.payee
            and self.amount == other.amount
            and self.memo == other.memo
            and self.category == other.category
            and self.tag == other.tag
            and tuple(sorted(self.splits)) == tuple(sorted(other.splits))
        )

    def __hash__(self) -> int:
        # Required if you want to use instances in sets/dicts and keep it consistent with __eq__
        return hash(
            (
                self.account,
                self.type,
                self.date,
                self.payee,
                self.amount,
                self.memo,
                self.category,
                self.tag,
                tuple(sorted(self.splits)),
            )
        )

    # endregion IEquatable

    # region IComparable

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, ITransaction):
            return NotImplemented
        if self.date < other.date:
            return True
        elif self.date > other.date:
            return False
        elif self.payee < other.payee:
            return True
        elif self.payee > other.payee:
            return False
        elif self.amount < other.amount:
            return True
        elif self.amount > other.amount:
            return False
        elif self.category < other.category:
            return True
        elif self.category > other.category:
            return False
        elif self.tag < other.tag:
            return True
        elif self.tag > other.tag:
            return False
        elif self.memo < other.memo:
            return True
        elif self.memo > other.memo:
            return False
        return tuple(sorted(self.splits)) < tuple(sorted(other.splits))

    # endregion IComparable

    # region Parser/Emitter

    def emit_category(self) -> str:
        """Return the QIF Category line for this transaction."""
        code = emit_q.category().code
        category = "--Split--" if self.splits_exist() else (self.category or "")
        tag = (self.tag or "").strip()

        parts = [category]
        if tag:
            parts.append(tag)

        return f"{code}{'/'.join(parts)}"

    def emit_qif(self, with_account: bool = False, with_type: bool = False) -> str:
        """
        Returns the QIF representation of this transaction.
        """
        parts = [
            self.account.qif_entry(with_header=True) if with_account else "",
            self.type.code if with_type else "",
            f"{emit_q.date().code}{self.date.month}/{self.date.day}'{self.date:%y}",
            f"{emit_q.check_number().code}{self.action_chk}" if self.action_chk else "",
        ]
        if self.security_exists():
            parts.extend(
                [
                    (
                        f"{emit_q.name_security().code}{self.security.name}"
                        if self.security.name
                        else ""
                    ),
                    (
                        f"{emit_q.price_investment().code}{self.security.price}"
                        if self.security.price != 0
                        else ""
                    ),
                    (
                        f"{emit_q.quantity_shares().code}{self.security.quantity}"
                        if self.security.quantity != 0
                        else ""
                    ),
                    (
                        f"{emit_q.commission_cost().code}{self.security.commission}"
                        if self.security.commission != 0
                        else ""
                    ),
                    (
                        f"{emit_q.amount_transfered().code}{self.security.transfer_amount}"
                        if self.security.transfer_amount != 0
                        else ""
                    ),
                ]
            )
        parts.extend(
            [
                f"{emit_q.amount_transaction1().code}{self.amount}",
                f"{emit_q.amount_transaction2().code}{self.amount}",
                (
                    f"{emit_q.cleared_status().code}{self.cleared.value}"
                    if self.cleared != EnumClearedStatus.NOT_CLEARED
                    and self.cleared != EnumClearedStatus.UNKNOWN
                    else ""
                ),
                # self.cleared.emit_qif(),
                f"{emit_q.payee().code}{self.payee}" if self.payee else "",
                f"{emit_q.memo().code}{self.memo}" if self.memo else "",
                self.emit_category(),
            ]
        )

        lines = [p for p in parts if p]  # drop empties
        # A split block is written only when the transaction holds splits.
        if self.splits_exist():
            lines.extend(split.emit_qif() for split in self.splits)
        lines.append("^")
        return "\n".join(lines)

    # endregion Parser/Emitter

    def to_dict(self) -> dict[str, RecursiveDictStr]:
        """Return the flat legacy record of this transaction.

        The record is the shape that the legacy QIF and CSV writers, the Convert
        tab, and the category popout read. Keys whose value is at its default are
        omitted. Every value is text, except ``splits``, which is a list of split
        mappings.

        Keys:
            ``date`` (ISO text), ``amount``, and ``category`` always; ``payee``,
            ``memo``, ``tag``, and ``checknum`` (from ``action_chk``) when
            non-empty; ``account`` (account name) when the account is not the
            default; ``type`` (header code without ``!Type:``) when the header is
            set; ``cleared`` (``*`` or ``R``) for cleared and reconciled
            transactions; ``security``, ``price``, ``quantity``, ``commission``,
            and ``transfer_amount`` when a security exists and the value is set;
            ``splits`` when splits exist.

        Returns:
            dict[str, RecursiveDictStr]: The flat record.

        Raises:
            ValueError: If ``is_valid()`` is False.
        """
        if not self.is_valid():
            raise ValueError(
                "Invalid Transaction. Must have values for at least date, category, and amount to return a dictionary"
            )
        d: dict[str, RecursiveDictStr] = {
            "date": self.date.isoformat(),
            "amount": str(self.amount),
            "category": self.category,
        }
        # Copy each optional text field only when it is non-empty; the record key
        # differs from the attribute for the check number, which consumers read as
        # "checknum".
        for key, value in (
            ("payee", self.payee),
            ("memo", self.memo),
            ("tag", self.tag),
            ("checknum", self.action_chk),
        ):
            if value:
                d[key] = value
        if self.account != QAccount():
            d["account"] = self.account.name
        if self.type != QifHeader(code=""):
            d["type"] = self.type.code.removeprefix("!Type:")
        # Only cleared and reconciled transactions carry a status value; the
        # writers print any non-empty value on the C line.
        if self.cleared in (EnumClearedStatus.CLEARED, EnumClearedStatus.RECONCILED):
            d["cleared"] = self.cleared.value
        if self.security_exists():
            d.update(self._security_fields())
        if self.splits_exist():
            # Serialize each split as its own mapping for the writers' split loop.
            d["splits"] = [split.to_dict() for split in self.splits]
        return d

    def _security_fields(self) -> dict[str, RecursiveDictStr]:
        """Return the security name and its non-zero values as text.

        Returns:
            dict[str, RecursiveDictStr]: ``security`` when the name is non-empty,
            and ``price``, ``quantity``, ``commission``, ``transfer_amount`` when
            each is non-zero.
        """
        fields: dict[str, RecursiveDictStr] = {}
        if self.security.name:
            fields["security"] = self.security.name
        # Copy each numeric security value that is set, keyed by the legacy record name.
        for key, value in (
            ("price", self.security.price),
            ("quantity", self.security.quantity),
            ("commission", self.security.commission),
            ("transfer_amount", self.security.transfer_amount),
        ):
            if value != 0:
                fields[key] = str(value)
        return fields


if TYPE_CHECKING:
    _is_i_transaction: type[ITransaction] = QTransaction
    _is_IToDict: type[IToDict] = QTransaction
    _is_IEquatable: type[IEquatable] = QTransaction
    _is_IComparable: type[IComparable] = QTransaction
