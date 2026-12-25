"""Real-window check of the calculation assumptions: the pages calculate with the project's, drop a result the change makes
stale, and the project file keeps them. Runs only where Tk and the production shell exist (the user's PC); it uses its own data
folder, so nothing of the person's is touched.
"""
from __future__ import annotations

import pytest

import tkinter

from engineering.assumptions import DEFAULT_ASSUMPTIONS, EXCEL_ASSUMPTIONS, CalculationAssumptions

REAL_TK = str(getattr(tkinter, "__file__", "")).replace("\\", "/").endswith("tkinter/__init__.py")
pytestmark = pytest.mark.skipif(not REAL_TK, reason="needs real Tk and the production shell")

from .test_fire_phase5cd_navigation import application, shell  # noqa: E402,F401  (fixtures)
from .test_manual_value_block_realtk import filled_page, filled_suction, no_blocking_dialogs  # noqa: E402,F401


def test_the_basma_page_calculates_with_the_project_assumptions_and_drops_a_stale_result(shell) -> None:
    page = filled_page(shell)
    default_local = page._last_result.local_loss_m
    shell._change_assumptions(EXCEL_ASSUMPTIONS)
    assert getattr(page, "_last_result", None) is None  # the shown result no longer matches the assumptions
    page._calculate()
    result = page._last_result
    assert result.metadata["local_loss_coefficient"] == 6400.0
    assert result.local_loss_m == pytest.approx(default_local * 6400.0 / DEFAULT_ASSUMPTIONS.local_loss_coefficient, rel=1e-12)


def test_the_pressure_line_names_the_g_in_use(shell) -> None:
    page = filled_page(shell)
    assert "9,80665" in page._pressure_panel.reason.get()
    shell._change_assumptions(EXCEL_ASSUMPTIONS)
    page._calculate()
    assert "9,81" in page._pressure_panel.reason.get() and "9,80665" not in page._pressure_panel.reason.get()


def test_the_emme_page_uses_g_and_the_coefficients_of_the_project(shell) -> None:
    page = filled_suction(shell)
    default_pe = page._last_enpy.suction_pressure_head_m
    shell._change_assumptions(CalculationAssumptions(9.81, "EXCEL"))
    assert getattr(page, "_last_loss", None) is None and getattr(page, "_last_enpy", None) is None
    page._calculate_all()
    assert page._last_loss.metadata["local_loss_coefficient"] == 6400.0
    assert page._last_enpy.suction_pressure_head_m == pytest.approx(default_pe * 9.80665 / 9.81, rel=1e-12)


def test_the_project_file_keeps_the_assumptions_and_a_new_project_starts_from_the_default(shell) -> None:
    shell._change_assumptions(EXCEL_ASSUMPTIONS)
    state = shell._export_all_page_states()
    assert state["assumptions"] == {"gravity_m_s2": 9.81, "loss_method": "EXCEL"}
    shell._clear_all_pages()
    assert shell._assumptions == DEFAULT_ASSUMPTIONS
    shell._load_all_page_states(state)
    assert shell._assumptions == EXCEL_ASSUMPTIONS
    assert shell._pages["discharge_head_loss"]._assumptions == EXCEL_ASSUMPTIONS
    assert shell._pages["suction_npsh"]._assumptions == EXCEL_ASSUMPTIONS


# -- the window --------------------------------------------------------------------------------------------------------

def opened(shell):
    shell._open_assumptions()
    shell._root.update()
    return shell._assumptions_dialog


def test_the_project_menu_names_the_window_and_opens_it_once(shell) -> None:
    index = 3
    assert shell._project_menu.entrycget(index, "label") == shell._translate("assumptions.menu") == "Hesap kabulleri…"
    first = opened(shell)
    shell._open_assumptions()
    assert shell._assumptions_dialog is first
    first.cancel()
    assert shell._assumptions_dialog is None


def test_the_window_opens_on_the_projects_assumptions(shell) -> None:
    dialog = opened(shell)
    assert dialog.window.title() == "Hesap Kabulleri"
    assert dialog.gravity.get() == "9,80665" and dialog.method.get() == "SI"
    assert dialog.chip.cget("text") == "Varsayılan" and str(dialog.gravity_reset.cget("state")) == "disabled"
    assert dialog.coefficients["SI"].cget("text") == "Cl = 6.377,71 · Cf = 6.377.707,02"
    assert dialog.coefficients["EXCEL"].cget("text") == "Cl = 6.400,00 · Cf = 6.400.000,00"
    assert str(dialog.ok_button.cget("state")) == "normal" and not dialog.problem.grid_info()  # the problem line is not in the layout
    dialog.cancel()


def test_typing_shows_the_change_but_nothing_is_applied_before_tamam(shell) -> None:
    dialog = opened(shell)
    dialog.gravity.set("9.81")
    shell._root.update()
    assert dialog.chip.cget("text") == "Değiştirildi" and str(dialog.gravity_reset.cget("state")) == "normal"
    assert dialog.coefficients["SI"].cget("text") != "Cl = 6.377,71 · Cf = 6.377.707,02"
    assert shell._assumptions == DEFAULT_ASSUMPTIONS
    dialog.cancel()
    assert shell._assumptions == DEFAULT_ASSUMPTIONS


def test_tamam_applies_to_the_project_the_pages_and_the_project_file(shell) -> None:
    dialog = opened(shell)
    dialog.gravity.set("9,81")
    dialog.method.set("EXCEL")
    dialog._method_chosen()
    dialog.apply()
    assert shell._assumptions == CalculationAssumptions(9.81, "EXCEL")
    assert shell._assumptions_dialog is None
    assert shell._pages["discharge_head_loss"]._assumptions == CalculationAssumptions(9.81, "EXCEL")
    assert shell._export_all_page_states()["assumptions"] == {"gravity_m_s2": 9.81, "loss_method": "EXCEL"}


def test_the_workbook_button_and_reset_all_move_both_entries(shell) -> None:
    dialog = opened(shell)
    dialog.preset.invoke()
    assert dialog.gravity.get() == "9,81" and dialog.method.get() == "EXCEL" and str(dialog.preset.cget("state")) == "disabled"
    dialog.reset_all_button.invoke()
    assert dialog.gravity.get() == "9,80665" and dialog.method.get() == "SI" and str(dialog.reset_all_button.cget("state")) == "disabled"
    dialog.gravity_entry.delete(0, "end")
    dialog.gravity_entry.insert(0, "9,7")
    dialog.gravity_reset.invoke()
    assert dialog.gravity.get() == "9,80665"
    dialog.cancel()


def test_unusable_gravity_is_explained_and_tamam_is_closed(shell) -> None:
    dialog = opened(shell)
    dialog.gravity.set("20")
    shell._root.update()
    assert dialog.problem.grid_info() and "9" in dialog.problem.cget("text") and "10" in dialog.problem.cget("text")
    assert str(dialog.ok_button.cget("state")) == "disabled"
    dialog.apply()
    assert shell._assumptions == DEFAULT_ASSUMPTIONS and shell._assumptions_dialog is dialog
    dialog.gravity.set("abc")
    assert "geçerli bir sayı" in dialog.problem.cget("text")
    dialog.cancel()


def test_a_changed_window_drops_the_shown_result_of_the_pages(shell) -> None:
    page = filled_page(shell)
    dialog = opened(shell)
    dialog.preset.invoke()
    dialog.apply()
    assert getattr(page, "_last_result", None) is None
