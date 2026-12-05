"""A controllable clock for the orders tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

FIXED_TIME = datetime(2025, 6, 1, 12, 0, tzinfo=UTC)


class FakeClock:
    """A controllable clock that returns a fixed time until advanced.

    Usage: pass the instance wherever a ``Callable[[], datetime]`` clock is
    expected, and call ``advance`` to move time forward deterministically.

    Attributes:
        now: The current time returned by a call.
    """

    def __init__(self, now: datetime = FIXED_TIME) -> None:
        """Start the clock.

        Args:
            now: The initial time.
        """
        self.now = now

    def __call__(self) -> datetime:
        """Return the current time.

        Returns:
            The stored time.
        """
        return self.now

    def advance(self, seconds: int) -> None:
        """Move the clock forward.

        Args:
            seconds: The number of seconds to add.
        """
        self.now = self.now + timedelta(seconds=seconds)
