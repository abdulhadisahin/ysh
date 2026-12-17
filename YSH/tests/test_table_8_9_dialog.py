"""The safety factor table window (needs Tk): the project's row and the B in use are marked, no warning text is shown."""

# ruff: noqa: F401, F811
from __future__ import annotations

import tkinter as tk

import pytest

from engineering.turk_loydu_table_8_9 import view_for
from i18n.translator import Translator
from ui.dialogs.turk_loydu_table_8_9_dialog import TurkLoyduTable89Dialog
from ui.pages import pipe_design_page as pipe_page_module

from .test_fire_phase5cd_navigation import application, shell

TR = Translator("tr").translate


def _walk(widget: tk.Misc):
    for child in widget.winfo_children():
        yield child
        yield from _walk(child)


def _texts(window: tk.Misc) -> list[str]:
    return [str(w.cget("text")) for w in _walk(window) if w.winfo_class() == "TLabel"]


def _buttons(window: tk.Misc) -> list[str]:
    return [str(w.cget("text")) for w in _walk(window) if w.winfo_class() == "TButton"]


def _styled(window: tk.Misc, style: str) -> list[tk.Misc]:
    return [w for w in _walk(window) if w.winfo_class() in {"TLabel", "TFrame"} and str(w.cget("style")) == style]


def _open(shell, view, factor, name="") -> tk.Toplevel:
    dialog = TurkLoyduTable89Dialog(shell._root, TR, material_name=name, view=view, safety_factor=factor)
    shell._root.update()
    return dialog._dialog


def test_the_projects_row_and_the_b_in_use_are_marked_and_nothing_warns(shell) -> None:
    window = _open(shell, view_for("STAINLESS", 190.0, 1.8), 1.8, "AISI 316L")
    texts = _texts(window)
    assert "Malzeme: AISI 316L" in texts and "Kullanılan B: 1,80" in texts
    assert TR("table89.source") in texts and TR("table89.legend.row") in texts
    assert len(_styled(window, "Table89RowName.TLabel")) == 1
    assert [w.cget("text") for w in _styled(window, "Table89RowName.TLabel")] == ["Haddelenmiş ve dövme paslanmaz çelik"]
    assert len(_styled(window, "Table89Match.TFrame")) == 2  # the marked B cell and its legend swatch
    assert [w.cget("text") for w in _styled(window, "Table89MatchValue.TLabel")] == ["1,8"]
    assert "—" in texts and _buttons(window) == [TR("table89.close")]
    assert not any("doğrulama" in text.lower() or "doğrulaması" in text.lower() for text in texts)
    window.destroy()


def test_a_material_the_table_does_not_cover_marks_nothing_and_says_so(shell) -> None:
    window = _open(shell, view_for("CUNI_9010", None, 1.8), 1.8, "CuNi10Fe1Mn")
    texts = _texts(window)
    assert TR("table89.not_covered") in texts
    assert not _styled(window, "Table89RowName.TLabel") and not _styled(window, "Table89Match.TFrame")
    assert TR("table89.legend.row") not in texts
    window.destroy()


def test_a_hand_typed_b_is_reported_next_to_the_marked_row(shell) -> None:
    window = _open(shell, view_for("CARBON_STEEL", 235.0, 1.75), 1.75, "P235TR2")
    assert TR("table89.b_outside", value="1,75") in _texts(window)
    assert len(_styled(window, "Table89RowName.TLabel")) == 1 and not _styled(window, "Table89MatchValue.TLabel")
    window.destroy()


def test_no_material_chosen_says_so_and_still_shows_the_table(shell) -> None:
    window = _open(shell, view_for(None, None, None), None)
    texts = _texts(window)
    assert TR("table89.no_material") in texts and TR("table89.undetermined") in texts
    assert "Çelik döküm" in texts and not any(text.startswith("Kullanılan B") for text in texts)
    window.destroy()


def test_the_close_button_closes_the_window(shell) -> None:
    window = _open(shell, view_for(None, None, None), None)
    button = next(w for w in _walk(window) if w.winfo_class() == "TButton")
    button.invoke()
    shell._root.update()
    assert not window.winfo_exists()


def test_the_page_passes_the_material_the_yield_strength_and_the_b_in_use(shell, monkeypatch: pytest.MonkeyPatch) -> None:
    page = shell._pipe_design_page
    calls: list[dict] = []
    monkeypatch.setattr(pipe_page_module, "TurkLoyduTable89Dialog", lambda *args, **kwargs: calls.append(kwargs))
    page._source.set("Manuel")
    page._fields["sf"].set("1,6")
    page._fields["rp"].set("")
    page._open_table_8_9()
    assert calls[-1]["material_name"] == "" and calls[-1]["safety_factor"] == pytest.approx(1.6)
    assert calls[-1]["view"].status == "undetermined"
    page._fields["sf"].set("")
    page._open_table_8_9()
    assert calls[-1]["safety_factor"] is None
