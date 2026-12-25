"""The project carries its calculation assumptions: saved with it, restored from it, default when it has none."""
from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from engineering.assumptions import DEFAULT_ASSUMPTIONS, EXCEL_ASSUMPTIONS, CalculationAssumptions
from engineering.validation import ValidationError
from ui.main_window import MainWindow


class Page:
    """A page as the window sees it: state in and out, and the assumptions it was handed."""

    def __init__(self) -> None:
        self.assumptions = []
        self.loaded = False

    def export_state(self) -> dict:
        return {}

    def load_state(self, state: dict) -> None:
        self.loaded = True

    def clear_state(self) -> None:
        pass

    def set_assumptions(self, assumptions) -> None:
        self.assumptions.append(assumptions)


class PlainPage:
    """A page that does not calculate with the assumptions: it has no ``set_assumptions`` and is never told."""

    def export_state(self) -> dict:
        return {}

    def load_state(self, state: dict) -> None:
        pass

    def clear_state(self) -> None:
        pass


def window(assumptions=DEFAULT_ASSUMPTIONS) -> tuple[MainWindow, Page, Page]:
    shell = MainWindow.__new__(MainWindow)
    hydraulic, other = Page(), PlainPage()
    shell._pages = {"discharge_head_loss": hydraulic, "pipe_design": other}
    shell._assumptions = assumptions
    return shell, hydraulic, other


def test_the_project_file_always_names_its_assumptions() -> None:
    shell, _, _ = window()
    state = json.loads(json.dumps(shell._export_all_page_states()))
    assert state["assumptions"] == {"gravity_m_s2": 9.80665, "loss_method": "SI", "npsh_margin_m": 0.0, "cuni_stress_mpa": 68.0}
    shell, _, _ = window(EXCEL_ASSUMPTIONS)
    assert shell._export_all_page_states()["assumptions"] == {"gravity_m_s2": 9.81, "loss_method": "EXCEL", "npsh_margin_m": 0.0, "cuni_stress_mpa": 68.0}


def test_a_saved_project_restores_its_assumptions_and_tells_the_calculating_pages() -> None:
    saved, _, _ = window(CalculationAssumptions(9.81, "EXCEL"))
    payload = json.loads(json.dumps(saved._export_all_page_states()))
    shell, hydraulic, _ = window()
    shell._load_all_page_states(payload)
    assert shell._assumptions == CalculationAssumptions(9.81, "EXCEL")
    assert hydraulic.assumptions == [CalculationAssumptions(9.81, "EXCEL")] and hydraulic.loaded


def test_a_project_without_assumptions_opens_with_the_default_set() -> None:
    payload = window()[0]._export_all_page_states()
    payload.pop("assumptions")
    shell, hydraulic, _ = window(EXCEL_ASSUMPTIONS)  # whatever the previous project used does not carry over
    shell._load_all_page_states(payload)
    assert shell._assumptions is DEFAULT_ASSUMPTIONS and hydraulic.assumptions == [DEFAULT_ASSUMPTIONS]


@pytest.mark.parametrize("payload", [{"gravity_m_s2": 20}, {"loss_method": "HAALAND"}, [1], {"gravity_m_s2": "9,8"}])
def test_unusable_assumptions_are_refused_before_any_page_is_loaded(payload) -> None:
    state = window()[0]._export_all_page_states()
    state["assumptions"] = payload
    shell, hydraulic, _ = window()
    with pytest.raises(ValidationError):
        shell._load_all_page_states(state)
    assert not hydraulic.loaded and hydraulic.assumptions == [] and shell._assumptions is DEFAULT_ASSUMPTIONS


def test_clearing_the_pages_returns_to_the_default_set() -> None:
    shell, hydraulic, _ = window(EXCEL_ASSUMPTIONS)
    shell._clear_all_pages()
    assert shell._assumptions is DEFAULT_ASSUMPTIONS and hydraulic.assumptions == [DEFAULT_ASSUMPTIONS]


def test_a_change_reaches_the_calculating_pages_and_dirties_the_project() -> None:
    shell, hydraulic, _ = window()
    dirty = []
    shell._mark_workspace_dirty = lambda: dirty.append(True)
    shell._change_assumptions(EXCEL_ASSUMPTIONS)
    assert shell._assumptions == EXCEL_ASSUMPTIONS and hydraulic.assumptions == [EXCEL_ASSUMPTIONS] and dirty == [True]


def test_a_project_saved_before_the_margin_and_the_stress_existed_opens_with_their_defaults() -> None:
    old = {"gravity_m_s2": 9.81, "loss_method": "EXCEL"}
    shell, hydraulic, _ = window()
    state = shell._export_all_page_states()
    state["assumptions"] = old
    shell._load_all_page_states(state)
    assert shell._assumptions == CalculationAssumptions(9.81, "EXCEL", 0.0, 68.0)


@pytest.mark.parametrize("payload", [{"npsh_margin_m": -1}, {"npsh_margin_m": 99}, {"cuni_stress_mpa": 1}, {"cuni_stress_mpa": "68"}])
def test_an_unusable_margin_or_stress_is_refused_before_any_page_is_loaded(payload) -> None:
    state = window()[0]._export_all_page_states()
    state["assumptions"] = payload
    shell, hydraulic, _ = window()
    with pytest.raises(ValidationError):
        shell._load_all_page_states(state)
    assert not hydraulic.loaded and shell._assumptions is DEFAULT_ASSUMPTIONS
