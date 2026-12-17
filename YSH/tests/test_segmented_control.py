"""The Manual / Pipe Design switch (needs Tk): same questions as a read-only combobox, plus switched-off options."""
from __future__ import annotations

import tkinter as tk

import pytest

from ui.widgets.segmented_control import SegmentedControl


@pytest.fixture
def root():
    try:
        window = tk.Tk()
    except tk.TclError:
        pytest.skip("no display")
    window.withdraw()
    yield window
    window.destroy()


def _control(root, calls):
    control = SegmentedControl(root, ("Manuel", "Boru Tasarımı"), lambda: calls.append(control.current()))
    control.grid()
    root.update()
    return control


def test_current_selects_without_calling_the_command(root) -> None:
    calls: list[int] = []
    control = _control(root, calls)
    assert control.current() == 0
    assert control.current(1) == 1 and control.current() == 1
    assert calls == []


def test_a_click_selects_and_calls_the_command_once_only_on_a_change(root) -> None:
    calls: list[int] = []
    control = _control(root, calls)
    second = control.winfo_children()[1]
    second.event_generate("<Button-1>")
    second.event_generate("<Button-1>")
    assert control.current() == 1 and calls == [1]


def test_a_switched_off_option_ignores_clicks_and_keys(root) -> None:
    calls: list[int] = []
    control = _control(root, calls)
    control.set_enabled(1, False)
    second = control.winfo_children()[1]
    second.event_generate("<Button-1>")
    first = control.winfo_children()[0]
    first.event_generate("<Right>")
    assert control.current() == 0 and calls == [] and control.is_enabled(1) is False
    control.set_enabled(1, True)
    second.event_generate("<Button-1>")
    assert control.current() == 1 and calls == [1]


def test_configure_values_replaces_the_texts_and_keeps_the_selection(root) -> None:
    control = _control(root, [])
    control.current(1)
    control.configure(values=("Manual", "Pipe Design"))
    assert [label.cget("text") for label in control.winfo_children()] == ["Manual", "Pipe Design"]
    assert control.current() == 1
    assert isinstance(control.configure(), dict)  # a plain query still answers like any frame
