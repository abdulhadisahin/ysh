"""Real-window check of the calculation assumptions: the pages calculate with the project's, drop a result the change makes
stale, and the project file keeps them. Runs only where Tk and the production shell exist (the user's PC); it uses its own data
folder, so nothing of the person's is touched.
"""
from __future__ import annotations

from uuid import uuid4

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
    assert state["assumptions"] == {"gravity_m_s2": 9.81, "loss_method": "EXCEL", "npsh_margin_m": 0.0, "cuni_stress_mpa": 68.0}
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


def row(dialog, name):
    return dialog.number_rows[name]


def test_the_window_opens_on_the_projects_assumptions(shell) -> None:
    dialog = opened(shell)
    assert dialog.window.title() == "Hesap Kabulleri"
    assert row(dialog, "gravity").text.get() == "9,80665" and dialog.method.get() == "SI"
    assert row(dialog, "npsh_margin").text.get() == "0" and row(dialog, "cuni_stress").text.get() == "68"
    for name in ("gravity", "npsh_margin", "cuni_stress"):
        assert row(dialog, name).chip.cget("text") == "Varsayılan" and str(row(dialog, name).reset.cget("state")) == "disabled"
    assert dialog.coefficients["SI"].cget("text") == "Cl = 6.377,71 · Cf = 6.377.707,02"
    assert dialog.coefficients["EXCEL"].cget("text") == "Cl = 6.400,00 · Cf = 6.400.000,00"
    assert str(dialog.ok_button.cget("state")) == "normal" and not dialog.problem.grid_info()  # the problem line is not in the layout
    dialog.cancel()


def test_each_row_has_its_label_unit_and_the_cuni_series_is_only_an_info_line(shell) -> None:
    dialog = opened(shell)
    assert row(dialog, "gravity").label.cget("text") == "Yerçekimi ivmesi (g)"
    assert row(dialog, "npsh_margin").label.cget("text") == "İstenen emniyet payı (ENPYm − NPSHr)"
    assert row(dialog, "cuni_stress").label.cget("text") == "CuNi10Fe izin verilen gerilme"
    assert row(dialog, "gravity").unit.cget("text") == "m/s²"
    assert row(dialog, "npsh_margin").unit.cget("text") == "m" and row(dialog, "cuni_stress").unit.cget("text") == "MPa"
    assert "16 bar" in dialog.cuni_series.cget("text")
    assert set(dialog.number_rows) == {"gravity", "npsh_margin", "cuni_stress"}   # no editable row for the 16 bar series
    dialog.cancel()


def test_typing_shows_the_change_but_nothing_is_applied_before_tamam(shell) -> None:
    dialog = opened(shell)
    row(dialog, "gravity").text.set("9.81")
    shell._root.update()
    assert row(dialog, "gravity").chip.cget("text") == "Değiştirildi" and str(row(dialog, "gravity").reset.cget("state")) == "normal"
    assert row(dialog, "npsh_margin").chip.cget("text") == "Varsayılan"      # only the typed row is marked
    assert dialog.coefficients["SI"].cget("text") != "Cl = 6.377,71 · Cf = 6.377.707,02"
    assert shell._assumptions == DEFAULT_ASSUMPTIONS
    dialog.cancel()
    assert shell._assumptions == DEFAULT_ASSUMPTIONS


def test_tamam_applies_to_the_project_the_pages_and_the_project_file(shell) -> None:
    dialog = opened(shell)
    row(dialog, "gravity").text.set("9,81")
    row(dialog, "npsh_margin").text.set("0,5")
    row(dialog, "cuni_stress").text.set("72,5")
    dialog.method.set("EXCEL")
    dialog._method_chosen()
    dialog.apply()
    expected = CalculationAssumptions(9.81, "EXCEL", 0.5, 72.5)
    assert shell._assumptions == expected and shell._assumptions_dialog is None
    assert shell._pages["discharge_head_loss"]._assumptions == expected
    assert shell._pages["pipe_design"]._assumptions == expected
    assert shell._export_all_page_states()["assumptions"] == {"gravity_m_s2": 9.81, "loss_method": "EXCEL", "npsh_margin_m": 0.5, "cuni_stress_mpa": 72.5}


def test_the_workbook_button_and_reset_all_move_the_gravity_and_the_method_only(shell) -> None:
    dialog = opened(shell)
    row(dialog, "npsh_margin").text.set("2")
    row(dialog, "cuni_stress").text.set("70")
    dialog.preset.invoke()
    assert row(dialog, "gravity").text.get() == "9,81" and dialog.method.get() == "EXCEL" and str(dialog.preset.cget("state")) == "disabled"
    assert row(dialog, "npsh_margin").text.get() == "2" and row(dialog, "cuni_stress").text.get() == "70"   # the preset leaves them alone
    dialog.reset_all_button.invoke()
    assert row(dialog, "gravity").text.get() == "9,80665" and dialog.method.get() == "SI" and str(dialog.reset_all_button.cget("state")) == "disabled"
    assert row(dialog, "npsh_margin").text.get() == "0" and row(dialog, "cuni_stress").text.get() == "68"
    row(dialog, "gravity").entry.delete(0, "end")
    row(dialog, "gravity").entry.insert(0, "9,7")
    row(dialog, "gravity").reset.invoke()
    assert row(dialog, "gravity").text.get() == "9,80665"
    dialog.cancel()


def test_each_row_resets_alone(shell) -> None:
    dialog = opened(shell)
    row(dialog, "npsh_margin").text.set("2")
    row(dialog, "cuni_stress").text.set("70")
    row(dialog, "npsh_margin").reset.invoke()
    assert row(dialog, "npsh_margin").text.get() == "0" and row(dialog, "cuni_stress").text.get() == "70"
    assert row(dialog, "cuni_stress").chip.cget("text") == "Değiştirildi"
    dialog.cancel()


def test_unusable_numbers_are_explained_and_tamam_is_closed(shell) -> None:
    dialog = opened(shell)
    row(dialog, "gravity").text.set("20")
    shell._root.update()
    assert dialog.problem.grid_info() and "9" in dialog.problem.cget("text") and "10" in dialog.problem.cget("text")
    assert str(dialog.ok_button.cget("state")) == "disabled"
    dialog.apply()
    assert shell._assumptions == DEFAULT_ASSUMPTIONS and shell._assumptions_dialog is dialog
    row(dialog, "gravity").text.set("abc")
    assert "geçerli bir sayı" in dialog.problem.cget("text")
    row(dialog, "gravity").text.set("9,81")
    row(dialog, "cuni_stress").text.set("500")
    assert "20" in dialog.problem.cget("text") and "200" in dialog.problem.cget("text") and str(dialog.ok_button.cget("state")) == "disabled"
    row(dialog, "cuni_stress").text.set("68")
    row(dialog, "npsh_margin").text.set("-1")
    assert "20" in dialog.problem.cget("text") and str(dialog.ok_button.cget("state")) == "disabled"
    row(dialog, "npsh_margin").text.set("0")
    assert not dialog.problem.grid_info() and str(dialog.ok_button.cget("state")) == "normal"
    dialog.cancel()


def test_a_changed_window_drops_the_shown_result_of_the_pages(shell) -> None:
    page = filled_page(shell)
    dialog = opened(shell)
    dialog.preset.invoke()
    dialog.apply()
    assert getattr(page, "_last_result", None) is None


def test_the_pipe_page_shows_and_uses_the_assumed_cuni_stress(shell) -> None:
    from engineering.pipe_design.wall_standards import cuni_wall_material
    assert shell._create_project("Hesap kabulleri " + str(uuid4()), "", "", "seawater")
    page = shell._pages["pipe_design"]
    alloy = cuni_wall_material()
    page._load_materials()
    page._source_box.current(0)
    page._set_source_mode()
    page._material.set(next(label for label, identity in page._material_ids.items() if identity == alloy.id))
    page._load_selected_material()
    assert page._rp_entry.get() == "68,00" and page._source_box.get() == shell._translate("pipe.cuni_stress_source")
    for key, value in {"da": "159", "pc": "8", "sf": "1.8", "wf": "1", "c": ".5"}.items():
        page._fields[key].set(value)
    page._calculate_wall()
    assert page._wall_result["allowable_stress_mpa"] == 68
    default_wall = page._wall_result["base_wall_thickness_mm"]  # s0; "calculated_wall_thickness_mm" exists only for a typed wall
    shell._change_assumptions(CalculationAssumptions(cuni_stress_mpa=80.0))
    assert page._rp_entry.get() == "80,00" and page._source_box.get() == shell._translate("pipe.cuni_stress_source_assumption")
    assert not page._wall_result                      # the wall shown was made with 68: it is dropped until recalculated
    page._calculate_wall()
    assert page._wall_result["allowable_stress_mpa"] == 80
    assert page._wall_result["base_wall_thickness_mm"] == pytest.approx(159.0 * 8 / (20 * 80 + 8))
    assert page._wall_result["base_wall_thickness_mm"] < default_wall
    shell._change_assumptions(DEFAULT_ASSUMPTIONS)
    assert page._rp_entry.get() == "68,00" and page._source_box.get() == shell._translate("pipe.cuni_stress_source")
