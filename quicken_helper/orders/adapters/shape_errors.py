"""Shape error and key-path helpers shared by the strict payload readers.

``UnknownShapeError`` is the single error a retailer payload reader raises
when a decoded value does not have the expected shape (spec rules P1 and P2).
``json_type_name``, ``key_path``, and ``index_path`` build the value-free
type names and key paths that the error and the shape report carry. The
module holds no reader; ``strict_readers`` re-exports every name, so callers
may import either module.
"""

from __future__ import annotations

from decimal import Decimal

__all__ = [
    "MISSING",
    "ROOT_PATH",
    "UnknownShapeError",
    "index_path",
    "json_type_name",
    "key_path",
]

ROOT_PATH = "$"
MISSING = "missing"


class UnknownShapeError(ValueError):
    """Raised when a decoded payload does not have the expected shape.

    Usage: raised by the readers of ``strict_readers``; the sidecar maps it to
    the ``unknown_shape`` task failure and stores a value-free shape report.

    Attributes:
        path: The key path of the offending value, for example
            ``$.orders[0].total``.
        expected: The expected type or form (``decimal``, ``date``, ``object``).
        found_type: The JSON type name found, or ``missing``.
    """

    def __init__(self, path: str, expected: str, found_type: str) -> None:
        """Create the error.

        Args:
            path: Key path of the offending value.
            expected: Expected type or form.
            found_type: JSON type name found, or ``missing``.
        """
        super().__init__(f"{path}: expected {expected}, found {found_type}")
        self.path = path
        self.expected = expected
        self.found_type = found_type


def json_type_name(value: object) -> str:
    """Return the JSON type name of a decoded value.

    Args:
        value: A value produced by ``decode_json``.

    Returns:
        str: ``null``, ``boolean``, ``number``, ``string``, ``array``, or
        ``object``; ``unknown`` for any other Python type.
    """
    # bool is checked before the numeric types because bool is a subclass of int.
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    # decode_json yields no binary floating-point number, only int and Decimal.
    if isinstance(value, int | Decimal):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "unknown"


def key_path(path: str, key: str) -> str:
    """Return the path of a key inside the object at ``path``.

    Args:
        path: Path of the enclosing object.
        key: The key name.

    Returns:
        str: ``<path>.<key>``.
    """
    return f"{path}.{key}"


def index_path(path: str, index: int) -> str:
    """Return the path of an element of the array at ``path``.

    Args:
        path: Path of the enclosing array.
        index: Zero-based element index.

    Returns:
        str: ``<path>[<index>]``.
    """
    return f"{path}[{index}]"
