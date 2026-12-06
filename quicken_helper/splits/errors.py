"""Errors of the split review store and service.

Each error maps to one JSON-RPC error code in the sidecar:

- ``ReviewValidationError``: an invalid request value (-32602), with a short
  ``reason`` code such as ``unknown_category`` or ``invalid_tag``;
- ``ReviewStateError``: a request the current review state does not allow, or
  an unknown transaction, item, or split position (-32002);
- ``ReviewStorageError``: a database failure of a ready store (-32003).

A storage outage keeps its own ``StorageUnavailableError`` and is never
wrapped. No message holds a payee, a description, an amount, or a host path.
"""

from __future__ import annotations

__all__ = ["ReviewStateError", "ReviewStorageError", "ReviewValidationError"]


class ReviewValidationError(ValueError):
    """A review request carries an invalid value.

    Attributes:
        reason: A short machine-readable code of the rejected value.
    """

    def __init__(self, message: str, *, reason: str) -> None:
        """Store the message and the reason code.

        Args:
            message: A human-readable description without personal data.
            reason: The machine-readable reason code.
        """
        super().__init__(message)
        self.reason = reason


class ReviewStateError(Exception):
    """A review request does not fit the stored state.

    Raised for an unknown transaction key, item key, or split position, and
    for approving a flagged build that has no splits (SB12, SB21).
    """


class ReviewStorageError(Exception):
    """A database operation of the split review store failed.

    Raised by ``SplitReviewRepository`` for a ``sqlalchemy.exc.SQLAlchemyError``
    of a ready database; the original error is chained as ``__cause__``. The
    message never holds a statement, a parameter, or a host path.
    """
