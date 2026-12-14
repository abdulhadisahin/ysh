"""Real-window check of the example project: runs only where Tk and the production shell exist (the user's PC).

The display-free logic is covered by ``test_example_project.py``; this file proves the page calls it makes
(source link, library material, calculations, save, reopen) work against the real pages and databases.
"""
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


def test_all_four_tabs_are_filled_calculated_saved_and_reload(shell, no_blocking_dialogs) -> None:
    window = shell
    report = ExampleProject(window).build()
    assert report.failed == [], report
    assert report.complete, report
    assert not no_blocking_dialogs, no_blocking_dialogs
    pages = window._pages
    assert pages["pipe_design"]._diameter_result and pages["pipe_design"]._wall_result
    transfer = pages["transfer_pump"]
    assert transfer._design_panel._last_result is not None
    assert transfer._discharge_115.result.scenario_flow_m3_h == pytest.approx(138.0)
    discharge, suction = pages["discharge_head_loss"], pages["suction_npsh"]
    assert getattr(discharge, "_last_result", None) is not None
    assert getattr(suction, "_last_loss", None) is not None and getattr(suction, "_last_enpy", None) is not None
    assert discharge._fields["fluid_density"].get() in {"838", "838,0"}  # F-76 from the library, not typed
    assert len(discharge._items) == 3 and len(suction._items) == 2
    project = window._active_project
    assert project is not None and project.display_name == report.name

    window._clear_all_pages()
    window._activate_project(project)
    assert discharge._fields["l"].get() == "85" and suction._fields["pressure"].get() == "1,013"
    assert len(discharge._items) == 3 and len(suction._items) == 2


def test_a_second_example_gets_its_own_name(shell, no_blocking_dialogs) -> None:
    first = ExampleProject(shell).build()
    second = ExampleProject(shell).build()
    assert first.complete and second.complete
    assert second.name == f"{first.name} (2)" or second.name != first.name


def test_the_empty_project_list_and_the_file_menu_offer_the_example(shell) -> None:
    from ui.main_window import FILE_MENU_INDEX
    menu = shell._file_menu
    assert menu.entrycget(FILE_MENU_INDEX["example"], "label") == shell._translate("menu.file.open_example")
    assert menu.entrycget(FILE_MENU_INDEX["exit"], "label") == shell._translate("menu.file.exit")
    action = shell._project_empty_state._action
    assert action is not None and action.cget("text") == shell._translate("menu.file.open_example")
