"""Tests for ``pack_widget`` and ``grid_widget`` in ``quicken_helper.gui_viewers.tk_protocols``.

Each wrapper must forward exactly the options that were given (non-``None``) to the
widget's ``pack`` or ``grid`` method. A recording stub stands in for the widget, so
no Tk window is created.
"""

from __future__ import annotations

from typing import Any

import pytest

from quicken_helper.gui_viewers.tk_protocols import grid_widget, pack_widget


class RecordingWidget:
    """Widget stub that records the keyword arguments of ``pack`` and ``grid``.

    Attributes:
        pack_calls: Keyword arguments per ``pack`` call.
        grid_calls: Keyword arguments per ``grid`` call.
    """

    def __init__(self) -> None:
        """Start with no recorded calls."""
        self.pack_calls: list[dict[str, object]] = []
        self.grid_calls: list[dict[str, object]] = []

    def pack(self, **kwargs: object) -> None:
        """Record a ``pack`` call."""
        self.pack_calls.append(kwargs)

    def grid(self, **kwargs: object) -> None:
        """Record a ``grid`` call."""
        self.grid_calls.append(kwargs)


@pytest.mark.parametrize(
    "options",
    [
        {},
        {"side": "left"},
        {"fill": "both"},
        {"expand": False},
        {"anchor": "nw"},
        {"padx": (2, 4)},
        {"pady": 3},
        {"ipadx": 0},
        {"ipady": 5},
        {"side": "top", "fill": "x", "expand": True, "padx": 1},
    ],
    ids=[
        "empty",
        "side",
        "fill",
        "expand",
        "anchor",
        "padx",
        "pady",
        "ipadx",
        "ipady",
        "combined",
    ],
)
def test_pack_widget_forwards_each_option(options: dict[str, Any]) -> None:
    """Only the given options reach ``widget.pack``, including falsy values such as 0 and False."""
    # Arrange
    widget = RecordingWidget()

    # Act
    pack_widget(widget, **options)

    # Assert
    assert widget.pack_calls == [options]
    assert widget.grid_calls == []


@pytest.mark.parametrize(
    "options",
    [
        {},
        {"row": 0},
        {"column": 2},
        {"rowspan": 1},
        {"columnspan": 3},
        {"sticky": "nsew"},
        {"padx": 4},
        {"pady": (1, 2)},
        {"ipadx": 6},
        {"ipady": 0},
        {"row": 1, "column": 0, "sticky": "w", "pady": 2},
    ],
    ids=[
        "empty",
        "row",
        "column",
        "rowspan",
        "columnspan",
        "sticky",
        "padx",
        "pady",
        "ipadx",
        "ipady",
        "combined",
    ],
)
def test_grid_widget_forwards_each_option(options: dict[str, Any]) -> None:
    """Only the given options reach ``widget.grid``, including a zero row or padding."""
    # Arrange
    widget = RecordingWidget()

    # Act
    grid_widget(widget, **options)

    # Assert
    assert widget.grid_calls == [options]
    assert widget.pack_calls == []
