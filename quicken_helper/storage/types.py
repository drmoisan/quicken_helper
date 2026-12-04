"""The exact-decimal money column type.

``ExactDecimal(precision, scale)`` stores money without binary floating point:
``NUMERIC(precision, scale)`` on PostgreSQL and fixed-point decimal text on
SQLite (SQLAlchemy's plain ``Numeric`` stores a binary float on SQLite). Binding
accepts only ``Decimal`` values that fit the column exactly; anything that would
need rounding is rejected instead of stored.
"""

from __future__ import annotations

from decimal import Context, Decimal, Inexact, InvalidOperation
from typing import TYPE_CHECKING, Any

from sqlalchemy import Numeric, String
from sqlalchemy.types import TypeDecorator

from quicken_helper.storage.errors import InvalidMoneyValueError

if TYPE_CHECKING:
    from sqlalchemy.engine import Dialect
    from sqlalchemy.types import TypeEngine


class ExactDecimal(TypeDecorator[Decimal]):
    """Money column: ``NUMERIC(p, s)`` on PostgreSQL, decimal text on SQLite.

    Binding rules: ``None`` binds as SQL ``NULL``; any non-``Decimal`` value
    (``float``, ``int``, ``bool``, ``str``) raises ``TypeError``; NaN, infinity,
    a value that needs rounding at ``scale``, and a value with more than
    ``precision - scale`` integer digits raise ``InvalidMoneyValueError``. The
    value is quantized to ``scale`` with the ``Inexact`` trap enabled, so
    ``Decimal("1.1")`` at scale 2 is stored and read back as ``Decimal("1.10")``.

    Attributes:
        precision: Total significant digits.
        scale: Digits after the decimal point.
    """

    impl = Numeric
    cache_ok = True

    def __init__(self, precision: int, scale: int) -> None:
        """Create the type.

        Args:
            precision: Total significant digits (at least 1).
            scale: Digits after the decimal point (0 to ``precision``).

        Raises:
            ValueError: When the precision or scale is out of range.
        """
        if precision < 1 or not 0 <= scale <= precision:
            raise ValueError(
                "ExactDecimal requires precision >= 1 and 0 <= scale <= precision"
            )
        super().__init__(precision, scale, asdecimal=True)
        self.precision = precision
        self.scale = scale

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        """Return ``String`` on SQLite and ``Numeric(p, s)`` elsewhere.

        Args:
            dialect: The SQLAlchemy dialect.

        Returns:
            TypeEngine[Any]: The dialect-specific implementation type.
        """
        # SQLite has no exact decimal type; text keeps every digit.
        if dialect.name == "sqlite":
            return dialect.type_descriptor(String())
        return dialect.type_descriptor(
            Numeric(self.precision, self.scale, asdecimal=True)
        )

    def quantize(self, value: Decimal) -> Decimal:
        """Return ``value`` quantized to the column scale without rounding.

        Args:
            value: The money value.

        Returns:
            Decimal: The value with exactly ``scale`` fractional digits.

        Raises:
            InvalidMoneyValueError: For NaN, infinity, a value that needs
                rounding, or a value that exceeds the precision.
        """
        if not value.is_finite():
            raise InvalidMoneyValueError("Money value must be finite")
        context = Context(prec=self.precision, traps=[Inexact, InvalidOperation])
        try:
            quantized = value.quantize(Decimal(1).scaleb(-self.scale), context=context)
        except Inexact:
            raise InvalidMoneyValueError(
                f"Money value needs rounding at scale {self.scale}"
            ) from None
        except InvalidOperation:
            raise InvalidMoneyValueError(
                f"Money value exceeds precision {self.precision}"
            ) from None
        return quantized

    def process_bind_param(
        self, value: object, dialect: Dialect
    ) -> str | Decimal | None:
        """Validate and convert a bound value.

        Args:
            value: The value bound to the column.
            dialect: The SQLAlchemy dialect.

        Returns:
            str | Decimal | None: Fixed-point text on SQLite, the quantized
            ``Decimal`` elsewhere, or ``None`` for SQL ``NULL``.

        Raises:
            TypeError: When ``value`` is not a ``Decimal`` (or ``None``).
            InvalidMoneyValueError: When the value does not fit exactly.
        """
        if value is None:
            return None
        if not isinstance(value, Decimal):
            raise TypeError(
                f"ExactDecimal accepts Decimal values only, not {type(value).__name__}"
            )
        quantized = self.quantize(value)
        # SQLite receives positional text (never exponent form); other
        # dialects receive the Decimal for their NUMERIC column.
        if dialect.name == "sqlite":
            return format(quantized, "f")
        return quantized

    def process_result_value(self, value: object, dialect: Dialect) -> Decimal | None:
        """Convert a stored value back to ``Decimal``.

        Args:
            value: The value read from the database.
            dialect: The SQLAlchemy dialect.

        Returns:
            Decimal | None: The money value, or ``None`` for SQL ``NULL``.
        """
        if value is None:
            return None
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))
