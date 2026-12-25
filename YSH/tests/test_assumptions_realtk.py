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
