"""Tests for the lazy attribute access of the ``quicken_helper.gui_viewers`` package.

The package exposes ``App`` only on access, so importing the package does not import
Tk. A stub module replaces ``quicken_helper.gui_viewers.app`` in ``sys.modules``, so
no Tk window is created and ``detect_system_font_scale`` is never called (F11).
"""

from __future__ import annotations

import sys
from types import ModuleType

import pytest

import quicken_helper.gui_viewers as gui_viewers


class StubApp:
    """Placeholder class exposed as ``App`` by the stub application module."""


def test_lazy_app_attribute_returns_app_class(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Accessing ``App`` imports the application module and returns its ``App`` class."""
    # Arrange
    stub_module = ModuleType("quicken_helper.gui_viewers.app")
    monkeypatch.setattr(stub_module, "App", StubApp, raising=False)
    monkeypatch.setitem(sys.modules, "quicken_helper.gui_viewers.app", stub_module)

    # Act
    app_class = gui_viewers.App

    # Assert
    assert app_class is StubApp


def test_unknown_attribute_raises_attribute_error() -> None:
    """Any other missing attribute raises ``AttributeError`` naming the attribute."""
    # Arrange
    package = gui_viewers

    # Act / Assert
    with pytest.raises(AttributeError, match="NoSuchAttribute"):
        _ = package.NoSuchAttribute
