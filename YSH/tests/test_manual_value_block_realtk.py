"""Real-window check of the boxes that can be typed over: runs only where Tk and the production shell exist (the user's PC).

Typing in a result box makes it manual from the first key, the next calculation uses the typed number, a hand-entered
value without a reason is refused, and the project file keeps what was typed. Nothing here touches the person's data:
the fixture uses its own data folder.
"""
from __future__ import annotations

from tkinter import messagebox

import pytest

import tkinter

REAL_TK = str(getattr(tkinter, "__file__", "")).replace("\\", "/").endswith("tkinter/__init__.py")
pytestmark = pytest.mark.skipif(not REAL_TK, reason="needs real Tk and the production shell")

from .test_fire_phase5cd_navigation import application, shell  # noqa: E402,F401  (fixtures)

REASON = "Moody diyagramından okundu"


@pytest.fixture(autouse=True)
def no_blocking_dialogs(monkeypatch):
    shown = []
    for name in ("showerror", "showwarning", "showinfo"):
        monkeypatch.setattr(messagebox, name, lambda *args, _name=name, **kwargs: shown.append((_name, args)))
    monkeypatch.setattr(messagebox, "askyesno", lambda *args, **kwargs: True)
    return shown


def filled_page(window):
    page = window._pages["discharge_head_loss"]
    panel = page._pipe_source_panel
    if page._workflow.pipe_fields_readonly:
        panel._mode_box.current(0)
        panel._choose_mode()
    page._source_box.current(1)
    page._select_source_mode()
    for key, value in (("d", "254"), ("q", "532"), ("l", "343"), ("h", "17"), ("nu", "3"), ("k", "0,015"),
                       ("fluid_density", "830")):
        page._fields[key].set(value)
    page._viscosity_unit.set("cSt")
    page._calculate()
    assert getattr(page, "_last_result", None) is not None, page._message.get()
    return page


def test_calculated_boxes_show_the_result_and_say_so(shell) -> None:
    page = filled_page(shell)
    row = page._manual_block._rows["f"]
    assert row.text.get() == page._manual_boxes.entries["f"].text != ""
    assert row.chip.cget("text") == "Hesaplanan"
    assert not page._manual_boxes.count


def test_typing_makes_the_box_manual_at_once_and_the_banner_counts_it(shell) -> None:
    page = filled_page(shell)
    block = page._manual_block
    block._rows["f"].text.set("0,017")
    assert block._rows["f"].chip.cget("text") == "Manuel"
    assert block._banner.cget("text") == "1 değer elle değiştirildi"
    assert page._manual_boxes.entries["f"].manual
    assert getattr(page, "_last_result", None) is None  # the shown result is no longer current


def test_a_hand_entered_value_needs_a_reason_and_is_then_used(shell) -> None:
    page = filled_page(shell)
    calculated = page._last_result.friction_factor
    block = page._manual_block
    block._rows["f"].text.set("0,017")
    page._calculate()
    assert getattr(page, "_last_result", None) is None
    assert "gerekçe" in page._message.get().casefold()
    block._reason.set(REASON)
    page._calculate()
    result = page._last_result
    assert result.friction_factor == 0.017 and result.pipe_friction_loss_m != 0
    assert block._rows["f"].chip.cget("text") == "Manuel"
    assert str(round(calculated, 4)).replace(".", ",")[:5] in block._rows["f"].note.cget("text")
    (applied,) = result.metadata["manual"]
    assert (applied.key, applied.reason) == ("f", REASON)


def test_restoring_goes_back_to_calculated_and_the_next_calculation_is_the_old_one(shell) -> None:
    page = filled_page(shell)
    calculated = page._last_result.friction_factor
    block = page._manual_block
    block._rows["f"].text.set("0,017")
    block._reason.set(REASON)
    page._calculate()
    block._rows["f"].restore.invoke()
    assert block._rows["f"].chip.cget("text") == "Hesaplanan" and not page._manual_boxes.count
    page._calculate()
    assert page._last_result.friction_factor == calculated and "manual" not in page._last_result.metadata


def test_the_project_file_keeps_the_typed_value_and_the_reason(shell) -> None:
    page = filled_page(shell)
    block = page._manual_block
    block._rows["hL"].text.set("40")
    block._reason.set(REASON)
    state = page.export_state()
    assert state["manual"] == {"reason": REASON, "values": {"hL": "40"}}
    page.clear_state()
    assert not page._manual_boxes.count and block._rows["hL"].text.get() == ""
    page.load_state(state)
    assert block._rows["hL"].chip.cget("text") == "Manuel" and block._rows["hL"].text.get() == "40"
    assert block._reason.get() == REASON


def test_clearing_the_page_forgets_what_was_typed(shell) -> None:
    page = filled_page(shell)
    block = page._manual_block
    block._rows["f"].text.set("0,017")
    block._reason.set(REASON)
    page._clear()
    assert not page._manual_boxes.count and block._reason.get() == "" and block._rows["f"].text.get() == ""


# --- typing in a box that shows a standard value ------------------------------------------------

from types import SimpleNamespace  # noqa: E402

ROUGHNESS_PAGES = (("discharge_head_loss", "_source_box", "k", "_select_source_mode", "_source_mode"),
                   ("suction_npsh", "_roughness_source_box", "roughness", "_select_roughness_source", "_roughness_source_mode"))


def key(char: str, keysym: str | None = None) -> SimpleNamespace:
    return SimpleNamespace(char=char, keysym=keysym or char)


def standard_roughness(page, field: str) -> str:
    for label in page._material_box["values"]:
        page._material.set(label)
        page._load_selected_roughness()
        if page._fields[field].get():
            return page._fields[field].get()
    pytest.fail("no material with a roughness in the library")


@pytest.mark.parametrize("module,box,field,select,mode", ROUGHNESS_PAGES, ids=("emme", "basma"))
def test_typing_in_the_standard_roughness_makes_it_manual_and_keeps_the_text(shell, module, box, field, select, mode) -> None:
    page = shell._pages[module]
    standard = standard_roughness(page, field)
    assert getattr(page, mode) == "material" and str(page._roughness_entry.cget("state")) == "normal"
    page._roughness_typed(key("", "Left"))  # moving the cursor is not typing
    assert getattr(page, mode) == "material"
    page._roughness_typed(key("5"))
    assert getattr(page, mode) == "manual" and getattr(page, box).current() == 1
    assert page._fields[field].get() == standard  # the standard text stays, to be edited in place
    assert str(page._material_box.cget("state")) == "disabled" and str(page._standard_roughness_button.cget("state")) == "normal"


@pytest.mark.parametrize("module,box,field,select,mode", ROUGHNESS_PAGES, ids=("emme", "basma"))
def test_the_standard_button_returns_a_typed_roughness_to_the_standard_value(shell, module, box, field, select, mode) -> None:
    page = shell._pages[module]
    standard = standard_roughness(page, field)
    page._roughness_typed(key("5"))
    page._fields[field].set("0,9")
    page._standard_roughness_button.invoke()
    assert getattr(page, mode) == "material" and page._fields[field].get() == standard
    assert str(page._roughness_entry.cget("state")) == "normal"


@pytest.mark.parametrize("module,box,field,select,mode", ROUGHNESS_PAGES, ids=("emme", "basma"))
def test_choosing_manual_in_the_box_still_empties_the_roughness(shell, module, box, field, select, mode) -> None:
    page = shell._pages[module]
    standard_roughness(page, field)
    getattr(page, box).current(1)
    getattr(page, select)()
    assert getattr(page, mode) == "manual" and page._fields[field].get() == ""


# --- the suction page: hydraulics and ENPY share one block ------------------------------------

def filled_suction(window):
    page = window._pages["suction_npsh"]
    panel = page._pipe_source_panel
    if page._workflow.pipe_fields_readonly:
        panel._mode_box.current(0)
        panel._choose_mode()
    page._roughness_source_box.current(1)
    page._select_roughness_source()
    for name, value in (("diameter", "254"), ("flow", "532"), ("viscosity", "3"), ("length", "343"), ("roughness", "0,015"),
                        ("pressure", "1"), ("vapour", "2000"), ("density", "830"), ("height", "2")):
        page._fields[name].set(value)
    page._viscosity_unit.set("cSt")
    page._calculate_all()
    assert getattr(page, "_last_enpy", None) is not None, page._message.get()
    return page


def test_suction_boxes_show_both_stages_and_say_calculated(shell) -> None:
    page = filled_suction(shell)
    for name in ("V", "Re", "k_Di", "f", "hf", "hL", "PE", "Pb"):
        assert page._manual_block._rows[name].text.get() != "", name
        assert page._manual_block._rows[name].chip.cget("text") == "Hesaplanan"


def test_typing_a_hydraulic_value_invalidates_both_stages_and_typing_an_enpy_value_only_the_second(shell) -> None:
    page = filled_suction(shell)
    block = page._manual_block
    block._rows["PE"].text.set("12")
    assert getattr(page, "_last_loss", None) is not None and getattr(page, "_last_enpy", None) is None
    assert block._rows["V"].text.get() != "" and block._rows["Pb"].text.get() == ""  # the first stage keeps its result
    block._rows["f"].text.set("0,017")
    assert getattr(page, "_last_loss", None) is None and block._rows["Re"].text.get() == ""


def test_hand_entered_suction_values_are_used_by_their_stage_and_noted(shell) -> None:
    page = filled_suction(shell)
    plain = page._last_enpy.enpym_available_m
    block = page._manual_block
    block._rows["f"].text.set("0,017")
    block._rows["PE"].text.set("12")
    page._calculate_all()
    assert getattr(page, "_last_enpy", None) is None and "gerekçe" in page._message.get().casefold()
    block._reason.set(REASON)
    page._calculate_all()
    assert page._last_loss.friction_factor == 0.017
    assert page._last_enpy.suction_pressure_head_m == 12 and page._last_enpy.enpym_available_m != plain
    assert [a.key for a in page._last_loss.metadata["manual"]] == ["f"]
    assert [a.key for a in page._last_enpy.metadata["manual"]] == ["PE"]
    assert block._rows["PE"].chip.cget("text") == "Manuel" and block._rows["Pb"].chip.cget("text") == "Hesaplanan"


def test_the_suction_project_file_keeps_what_was_typed_and_clearing_forgets_it(shell) -> None:
    page = filled_suction(shell)
    block = page._manual_block
    block._rows["Pb"].text.set("0,3")
    block._reason.set(REASON)
    state = page.export_state()
    assert state["manual"] == {"reason": REASON, "values": {"Pb": "0,3"}}
    page.clear_state()
    assert not page._manual_boxes.count and block._rows["Pb"].text.get() == ""
    page.load_state(state)
    assert block._rows["Pb"].chip.cget("text") == "Manuel" and block._reason.get() == REASON


# --- Boru Tasarımı: the minimum wall thickness s -------------------------------------------------

def filled_pipe(window):
    page = window._pages["pipe_design"]
    page._source.set(page._t("message.manual_source"))
    page._set_source_mode()
    for name, value in (("da", "273,05"), ("pc", "16"), ("rp", "190"), ("sf", "1,8"), ("wf", "1"), ("c", "1")):
        page._fields[name].set(value)
    page._calculate_wall()
    assert page._wall_result, page._message.get()
    return page


def test_the_pipe_page_shows_the_calculated_minimum_wall_in_its_box(shell) -> None:
    page = filled_pipe(shell)
    row = page._manual_block._rows["s"]
    assert row.text.get() == page._manual_boxes.entries["s"].text != ""
    assert row.chip.cget("text") == "Hesaplanan" and not page._manual_boxes.count


def test_typing_the_minimum_wall_makes_it_manual_and_the_box_stays_while_the_result_goes(shell) -> None:
    page = filled_pipe(shell)
    block = page._manual_block
    block._rows["s"].text.set("9,5")
    assert block._rows["s"].chip.cget("text") == "Manuel" and block._banner.cget("text") == "1 değer elle değiştirildi"
    assert not page._wall_result  # the shown wall result is no longer current …
    assert block.winfo_manager() == "grid" and block._rows["s"].entry.winfo_manager() == "grid"  # … but the box being typed in stays


def test_a_typed_minimum_needs_a_reason_and_then_feeds_the_standard_wall_list(shell) -> None:
    page = filled_pipe(shell)
    calculated = page._wall_result["final_wall_thickness_mm"]
    block = page._manual_block
    block._rows["s"].text.set("9,5")
    page._calculate_wall()
    assert not page._wall_result and "gerekçe" in page._message.get().casefold()
    block._reason.set(REASON)
    page._calculate_wall()
    assert page._wall_result["final_wall_thickness_mm"] == 9.5
    assert page._wall_result["calculated_wall_thickness_mm"] == calculated and page._wall_result["manual_reason"] == REASON
    assert str(round(calculated, 2)).replace(".", ",") in block._rows["s"].note.cget("text")


def test_the_pipe_project_file_keeps_the_typed_minimum_and_clearing_forgets_it(shell) -> None:
    page = filled_pipe(shell)
    block = page._manual_block
    block._rows["s"].text.set("9,5")
    block._reason.set(REASON)
    page._calculate_wall()
    state = page.export_state()
    assert state["manual"] == {"reason": REASON, "values": {"s": "9,5"}}
    page.clear_state()
    assert not page._manual_boxes.count and block._rows["s"].text.get() == ""
    page.load_state(state)
    assert block._rows["s"].chip.cget("text") == "Manuel" and block._reason.get() == REASON
    assert page._wall_result["final_wall_thickness_mm"] == 9.5


def test_restoring_the_minimum_wall_goes_back_to_the_calculated_value(shell) -> None:
    page = filled_pipe(shell)
    calculated = page._wall_result["final_wall_thickness_mm"]
    block = page._manual_block
    block._rows["s"].text.set("9,5")
    block._reason.set(REASON)
    block._rows["s"].restore.invoke()
    assert block._rows["s"].chip.cget("text") == "Hesaplanan" and not page._manual_boxes.count
    page._calculate_wall()
    assert page._wall_result["final_wall_thickness_mm"] == calculated and "manual_reason" not in page._wall_result
