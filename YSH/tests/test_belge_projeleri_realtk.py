"""Real-window check of the document projects: runs only where Tk and the production shell exist (the user's PC).

The pages must show what the calculation engines give for the typed values, the projects must save, and a reopened
project must hold the same inputs. Nothing here deletes a project of the person: the fixture uses its own data folder.
"""
from __future__ import annotations

from tkinter import messagebox

import pytest

import tkinter

REAL_TK = str(getattr(tkinter, "__file__", "")).replace("\\", "/").endswith("tkinter/__init__.py")
pytestmark = pytest.mark.skipif(not REAL_TK, reason="needs real Tk and the production shell")

from .test_fire_phase5cd_navigation import application, shell  # noqa: E402,F401  (fixtures)
from tools.belge_projeleri import PROJECTS, build_project, compare, engine_values, typed_values  # noqa: E402


@pytest.fixture(autouse=True)
def no_blocking_dialogs(monkeypatch):
    shown = []
    for name in ("showerror", "showwarning", "showinfo"):
        monkeypatch.setattr(messagebox, name, lambda *args, _name=name, **kwargs: shown.append((_name, args)))
    monkeypatch.setattr(messagebox, "askyesno", lambda *args, **kwargs: True)
    return shown


def reset_of(window):
    def reset() -> None:
        window._active_project = None
        window._project_persistence_service.close()
        window._clear_all_pages()
        window._root.update_idletasks()
    return reset


@pytest.mark.parametrize("project", PROJECTS, ids=lambda project: project.name)
def test_pages_show_the_engine_values_save_and_reopen_unchanged(shell, no_blocking_dialogs, project) -> None:
    window = shell
    built = build_project(window, project, reset_of(window))
    assert built["failed"] == [], built["failed"]
    assert built["saved"]
    assert compare(engine_values(project), built["shown"]) == []
    assert not no_blocking_dialogs, no_blocking_dialogs
    reset_of(window)()
    window._activate_project(window._project_persistence_service.get_project(built["id"]), quiet=True)
    assert typed_values(window) == built["typed"]
