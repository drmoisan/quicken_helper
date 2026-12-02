"""Tests for ``quicken_helper.utilities.excel_io.read_excel_df``.

``pandas.read_excel`` is replaced through ``monkeypatch`` on the ``pd`` module
object that ``excel_io`` uses, so no file is read.
"""

from __future__ import annotations

import pandas as pd
import pytest

from quicken_helper.utilities import excel_io


class ReaderStub:
    """Stand-in for ``pandas.read_excel`` that records calls and raises or returns.

    ``error`` is raised on every call when set; otherwise ``frame`` is returned.
    """

    def __init__(self, error: Exception | None, frame: pd.DataFrame) -> None:
        """Configure the stub.

        Args:
            error: Exception raised on each call, or ``None``.
            frame: DataFrame returned when ``error`` is ``None``.
        """
        self.error = error
        self.frame = frame
        self.calls: list[tuple[object, dict[str, object]]] = []

    def __call__(self, io: object, **kwargs: object) -> pd.DataFrame:
        """Record the call, then raise the configured error or return the frame.

        Args:
            io: Workbook source.
            **kwargs: Reader keyword arguments.

        Returns:
            pd.DataFrame: The configured frame.

        Raises:
            Exception: The configured error, when set.
        """
        self.calls.append((io, kwargs))
        if self.error is not None:
            raise self.error
        return self.frame


def test_read_excel_df_reraises_reader_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A ``TypeError`` that does not mention ``sheet_name`` is re-raised after one call."""
    # Arrange
    stub = ReaderStub(TypeError("unsupported workbook"), pd.DataFrame())
    monkeypatch.setattr(excel_io.pd, "read_excel", stub)

    # Act / Assert
    with pytest.raises(TypeError, match="unsupported workbook"):
        excel_io.read_excel_df("book.xlsx", sheet_name="Data")
    assert stub.calls == [("book.xlsx", {"sheet_name": "Data"})]


def test_read_excel_df_returns_reader_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader's DataFrame is returned when the call succeeds."""
    # Arrange
    frame = pd.DataFrame({"Amount": [1, 2]})
    stub = ReaderStub(None, frame)
    monkeypatch.setattr(excel_io.pd, "read_excel", stub)

    # Act
    result = excel_io.read_excel_df("book.xlsx")

    # Assert
    assert result is frame
    assert stub.calls == [("book.xlsx", {"sheet_name": 0})]
