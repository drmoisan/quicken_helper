"""Headless tkinter stand-ins for GUI tab tests.

:func:`import_with_headless_tk` returns a fresh import of a tab module bound
to the typed stubs below, so a test can construct a tab, drive its handlers,
and inspect widget contents without a display. Every ``sys.modules`` entry and
package attribute it changes is restored by ``monkeypatch`` at teardown. This
is a plain helper module, not a ``conftest.py``; it defines no fixture.
"""

from __future__ import annotations

import importlib
import sys
import types
from collections.abc import Callable, Mapping

import pytest


class VarStub:
    """Stand-in for ``tk.StringVar`` and ``tk.BooleanVar``.

    Attributes:
        value: the current value.
        traces: ``(mode, callback)`` pairs registered through ``trace_add``;
            the callbacks are recorded, not called.
    """

    def __init__(self, master: object = None, value: object = "") -> None:
        """Store the initial value; ``master`` is accepted and ignored."""
        self.value: object = value
        self.traces: list[tuple[object, Callable[..., object]]] = []

    def get(self) -> object:
        """Return the current value."""
        return self.value

    def set(self, value: object) -> None:
        """Replace the current value."""
        self.value = value

    def trace_add(self, mode: object, callback: Callable[..., object]) -> None:
        """Record ``(mode, callback)`` in ``traces``; ``set`` does not call it."""
        self.traces.append((mode, callback))


class WidgetStub:
    """Stand-in for ttk widgets and the ``ttk.Frame`` base of a tab.

    Geometry, configuration, ``destroy``, and ``update_idletasks`` calls are
    accepted and ignored.

    Attributes:
        options: the keyword options given at construction.
        master: the first positional construction argument, or ``None``.
    """

    def __init__(self, *args: object, **kwargs: object) -> None:
        """Record construction options and the first positional argument as ``master``."""
        self.options: dict[str, object] = dict(kwargs)
        self.master: object = args[0] if args else None

    def destroy(self) -> None:
        """Accept a destroy call."""

    def update_idletasks(self) -> None:
        """Accept an update_idletasks call."""

    def pack(self, *args: object, **kwargs: object) -> None:
        """Accept a pack call."""

    def pack_forget(self) -> None:
        """Accept a pack_forget call."""

    def grid(self, *args: object, **kwargs: object) -> None:
        """Accept a grid call."""

    def columnconfigure(self, *args: object, **kwargs: object) -> None:
        """Accept a column configuration call."""

    def configure(self, *args: object, **kwargs: object) -> None:
        """Accept a configuration call."""


class TextStub(WidgetStub):
    """Stand-in for ``tk.Text`` that keeps its content as one string.

    Index arguments are ignored: ``delete`` clears everything and ``insert``
    appends. As in Tk, edits are ignored while the state is ``disabled``.

    Attributes:
        content: the current text.
        state: the last ``state`` option given to ``configure``.
        packed: whether the widget is currently packed.
    """

    def __init__(self, *args: object, **kwargs: object) -> None:
        """Create an empty, normal-state, unpacked text widget."""
        super().__init__(*args, **kwargs)
        self.content = ""
        self.state = "normal"
        self.packed = False

    def configure(self, *args: object, **kwargs: object) -> None:
        """Record a ``state`` option when one is given."""
        if "state" in kwargs:
            self.state = str(kwargs["state"])

    def insert(self, index: object, chars: object, *args: object) -> None:
        """Append ``chars`` unless the widget is disabled."""
        if self.state != "disabled":
            self.content += str(chars)

    def delete(self, index1: object, index2: object = None) -> None:
        """Clear the content unless the widget is disabled."""
        if self.state != "disabled":
            self.content = ""

    def get(self, index1: object = "1.0", index2: object = None) -> str:
        """Return the whole content."""
        return self.content

    def see(self, index: object) -> None:
        """Accept a scroll request; the content is not changed."""

    def pack(self, *args: object, **kwargs: object) -> None:
        """Mark the widget as packed."""
        self.packed = True

    def pack_forget(self) -> None:
        """Mark the widget as not packed."""
        self.packed = False


class ListboxStub(WidgetStub):
    """Stand-in for ``tk.Listbox`` with items, a selection, and bindings.

    Attributes:
        items: the displayed strings in order.
        selection: the selected indices.
        bindings: event sequence to callback.
    """

    def __init__(self, *args: object, **kwargs: object) -> None:
        """Create an empty listbox with no selection or bindings."""
        super().__init__(*args, **kwargs)
        self.items: list[str] = []
        self.selection: list[int] = []
        self.bindings: dict[str, Callable[[object], object]] = {}

    def insert(self, index: object, *elements: object) -> None:
        """Append each element as a string; the index is ignored."""
        self.items.extend(str(element) for element in elements)

    def get(self, first: int, last: object = None) -> str | tuple[str, ...]:
        """Return one item, or all items when ``last`` is given."""
        if last is None:
            return self.items[first]
        return tuple(self.items)

    def delete(self, first: object, last: object = None) -> None:
        """Remove every item and clear the selection."""
        self.items.clear()
        self.selection.clear()

    def bind(self, sequence: str, func: Callable[[object], object]) -> None:
        """Record the callback for ``sequence``."""
        self.bindings[sequence] = func

    def curselection(self) -> tuple[int, ...]:
        """Return the selected indices in ascending order."""
        return tuple(sorted(self.selection))

    def selection_set(self, first: int) -> None:
        """Select the item at ``first``."""
        self.selection.append(first)


class MessageBoxRecorder:
    """Records message-box calls; implements the tabs' ``MessageBoxAPI`` shape.

    Attributes:
        calls: (kind, title, message) tuples in call order.
        answer: the value ``askyesno`` returns.
    """

    def __init__(self, answer: bool = True) -> None:
        """Start with no calls and the given ``askyesno`` answer."""
        self.calls: list[tuple[str, str, str]] = []
        self.answer = answer

    def showinfo(self, title: str, message: str) -> None:
        """Record an information message."""
        self.calls.append(("showinfo", title, message))

    def showerror(self, title: str, message: str) -> None:
        """Record an error message."""
        self.calls.append(("showerror", title, message))

    def askyesno(self, title: str, message: str) -> bool:
        """Record a question and return the configured answer."""
        self.calls.append(("askyesno", title, message))
        return self.answer


class FileDialogStub:
    """Stand-in for ``tkinter.filedialog`` with configurable results.

    Attributes:
        open_result: the value ``askopenfilename`` returns.
        save_result: the value ``asksaveasfilename`` returns.
        calls: (function name, keyword options) tuples in call order.
    """

    def __init__(self, open_result: str = "", save_result: str = "") -> None:
        """Store the results; an empty string models a cancelled dialog."""
        self.open_result = open_result
        self.save_result = save_result
        self.calls: list[tuple[str, dict[str, object]]] = []

    def askopenfilename(self, **kwargs: object) -> str:
        """Record the call and return ``open_result``."""
        self.calls.append(("askopenfilename", kwargs))
        return self.open_result

    def asksaveasfilename(self, **kwargs: object) -> str:
        """Record the call and return ``save_result``."""
        self.calls.append(("asksaveasfilename", kwargs))
        return self.save_result


def _populate(module: types.ModuleType, attributes: Mapping[str, object]) -> None:
    """Assign each name-to-value entry of ``attributes`` onto ``module``."""
    # Assign by variable name so stub attributes need no attribute suppression.
    for name, value in attributes.items():
        setattr(module, name, value)


def _build_stub_modules(dialogs: FileDialogStub) -> dict[str, types.ModuleType]:
    """Build the stub ``tkinter`` package and its three submodules.

    Args:
        dialogs: supplies the file-dialog functions.

    Returns:
        Module name to stub module, for ``tkinter``, ``tkinter.ttk``,
        ``tkinter.filedialog``, and ``tkinter.messagebox``.
    """
    tk_module = types.ModuleType("tkinter")
    ttk_module = types.ModuleType("tkinter.ttk")
    filedialog_module = types.ModuleType("tkinter.filedialog")
    messagebox_module = types.ModuleType("tkinter.messagebox")
    # Every ttk widget the tabs construct shares one inert stub class.
    ttk_names = (
        "Frame",
        "LabelFrame",
        "Label",
        "Entry",
        "Button",
        "Checkbutton",
        "Radiobutton",
        "Combobox",
    )
    _populate(ttk_module, dict.fromkeys(ttk_names, WidgetStub))
    _populate(
        filedialog_module,
        {
            "askopenfilename": dialogs.askopenfilename,
            "asksaveasfilename": dialogs.asksaveasfilename,
        },
    )
    unused_box = MessageBoxRecorder()
    _populate(
        messagebox_module,
        {
            "showinfo": unused_box.showinfo,
            "showerror": unused_box.showerror,
            "askyesno": unused_box.askyesno,
        },
    )
    _populate(
        tk_module,
        {
            "StringVar": VarStub,
            "BooleanVar": VarStub,
            "Text": TextStub,
            "Listbox": ListboxStub,
            "Misc": WidgetStub,
            "ttk": ttk_module,
            "filedialog": filedialog_module,
            "messagebox": messagebox_module,
        },
    )
    return {
        "tkinter": tk_module,
        "tkinter.ttk": ttk_module,
        "tkinter.filedialog": filedialog_module,
        "tkinter.messagebox": messagebox_module,
    }


def import_with_headless_tk(
    monkeypatch: pytest.MonkeyPatch, module_name: str, dialogs: FileDialogStub
) -> types.ModuleType:
    """Return a fresh import of ``module_name`` bound to the headless tkinter stubs.

    The real module is imported first so that it and its dependencies stay
    cached with the real ``tkinter``. The stubs are then installed in
    ``sys.modules``, the cached target is removed, and the parent package
    attribute is registered for restoration, because the fresh import rebinds it.

    Args:
        monkeypatch: records every change for restoration at teardown.
        module_name: dotted name of the tab module.
        dialogs: file-dialog stub that the fresh module's ``filedialog`` uses.

    Returns:
        The freshly executed module.
    """
    real_module = importlib.import_module(module_name)
    # Install each stub module; teardown restores the real tkinter entries.
    for name, stub in _build_stub_modules(dialogs).items():
        monkeypatch.setitem(sys.modules, name, stub)
    monkeypatch.delitem(sys.modules, module_name)
    parent_name, _, attribute = module_name.rpartition(".")
    monkeypatch.setattr(sys.modules[parent_name], attribute, real_module)
    return importlib.import_module(module_name)
