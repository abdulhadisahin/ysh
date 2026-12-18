"""Real-window checks found by the save / open audit (``tools/kaydet_ac_denetimi.py``): runs only where Tk and the production
shell exist (the user's PC). The display-free parts are in ``test_save_open_integrity.py`` and
``test_no_code_hidden_in_comments.py``."""
from __future__ import annotations

from tkinter import messagebox

import pytest

import tkinter

REAL_TK = str(getattr(tkinter, "__file__", "")).replace("\\", "/").endswith("tkinter/__init__.py")
pytestmark = pytest.mark.skipif(not REAL_TK, reason="needs real Tk and the production shell")

from .test_fire_phase5cd_navigation import application, shell  # noqa: E402,F401  (fixtures)
from ui.example_project import ExampleProject  # noqa: E402


@pytest.fixture(autouse=True)
def no_blocking_dialogs(monkeypatch):
    shown = []
    for name in ("showerror", "showwarning", "showinfo"):
        monkeypatch.setattr(messagebox, name, lambda *args, _name=name, **kwargs: shown.append((_name, args)))
    monkeypatch.setattr(messagebox, "askyesno", lambda *args, **kwargs: True)
    return shown


def reopen(window) -> None:
    project = window._active_project
    assert window._save_project()
    window._clear_all_pages()
    assert window._activate_project(project, quiet=True)
    window._root.update_idletasks()


@pytest.mark.parametrize("module", ["suction_npsh", "discharge_head_loss"])
def test_the_system_fluid_of_a_page_survives_save_and_open(shell, module) -> None:
    window = shell
    assert ExampleProject(window).build().complete
    page = window._pages[module]
    code = next(code for code in page._warning_fluid_codes.values() if code)
    page._set_warning_fluid(code)
    assert page._selected_warning_fluid() == code
    reopen(window)
    assert window._pages[module]._selected_warning_fluid() == code


def test_the_context_band_names_the_project_fluid_the_way_the_list_does(shell) -> None:
    """After opening a project the fluid box shows the Turkish list text, never the stored English name."""
    window = shell
    assert ExampleProject(window).build().complete
    reopen(window)
    for module in ("discharge_head_loss", "suction_npsh"):
        panel = window._pages[module]._engineering_panel
        shown = panel.fluid_box.get()
        assert "Naval Distillate" not in shown
        assert shown in panel.fluid_choices, (shown, tuple(panel.fluid_choices))


def test_a_band_rebuilt_with_the_context_unchanged_corrects_a_fluid_text_that_is_not_in_its_list(shell) -> None:
    window = shell
    assert ExampleProject(window).build().complete
    panel = window._pages["suction_npsh"]._engineering_panel
    correct = panel.fluid_box.get()
    panel.fluid_box.set("NATO F-76 Naval Distillate")      # what a list built before the language was set would have left
    panel.refresh("")
    assert panel.fluid_box.get() == correct


def test_opening_an_unchanged_project_marks_no_page_as_changed(shell) -> None:
    """A project saved right after its calculations must not say "engineering context changed" when it is opened."""
    window = shell
    assert ExampleProject(window).build().complete
    reopen(window)
    assert [m for m, page in window._pages.items() if getattr(page, "_engineering_context_stale", False)] == []
