"""The Pipe result cards open the existing formula view at the step behind the result."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from ui.pages.pipe_design_page import PipeDesignPage
from ui.widgets.formula_view import FormulaReferencePanel

ROOT = Path(__file__).resolve().parents[1]


def _panel(expanded: bool, single: bool = False) -> tuple[FormulaReferencePanel, list]:
    calls: list = []
    panel = FormulaReferencePanel.__new__(FormulaReferencePanel)
    panel._expanded = expanded
    panel._single_view = single
    panel._focus_step_ids = ()
    panel._flip = lambda: calls.append(("flip", panel._focus_step_ids))
    panel._show = lambda: calls.append(("show", panel._focus_step_ids))
    return panel, calls


def test_open_step_opens_a_closed_view_on_that_one_formula() -> None:
    panel, calls = _panel(expanded=False)
    panel.open_step("pipe.wall")
    assert calls == [("flip", ("pipe.wall",))]


def test_open_step_on_an_open_view_redraws_it_for_that_one_formula() -> None:
    panel, calls = _panel(expanded=True)
    panel.open_step("pipe.D")
    assert calls == [("show", ("pipe.D",))]


def test_page_button_opens_the_view_of_every_formula() -> None:
    panel, calls = _panel(expanded=False)
    panel._focus_step_ids = ("pipe.D",)
    panel.toggle()
    assert calls == [("flip", ())]


def test_page_button_widens_a_single_formula_instead_of_closing_it() -> None:
    panel, calls = _panel(expanded=True, single=True)
    panel._focus_step_ids = ("pipe.D",)
    panel.toggle()
    assert calls == [("show", ())]


def test_page_button_closes_the_all_formulas_view() -> None:
    panel, calls = _panel(expanded=True, single=False)
    panel.toggle()
    assert calls == [("flip", ())]


def test_open_steps_shows_the_formulas_of_one_calculation() -> None:
    panel, calls = _panel(expanded=False)
    panel.open_steps(("pipe.stress", "pipe.s0", "pipe.wall"))
    assert calls == [("flip", ("pipe.stress", "pipe.s0", "pipe.wall"))]


def test_page_action_targets_the_step_and_needs_a_result() -> None:
    opened: list[str] = []
    page = SimpleNamespace(_diameter_result={}, _wall_result={},
                           _formula_panel=SimpleNamespace(open_step=opened.append))
    PipeDesignPage._open_formula_step(page, "pipe.D")
    assert opened == []
    page._diameter_result = {"diameter_mm": 50.0}
    PipeDesignPage._open_formula_step(page, "pipe.D")
    assert opened == ["pipe.D"]


def test_wall_button_opens_only_the_wall_calculation_formulas() -> None:
    opened: list[tuple] = []
    page = SimpleNamespace(_wall_result={}, _formula_panel=SimpleNamespace(open_steps=opened.append))
    PipeDesignPage._open_wall_formulas(page)
    assert opened == []
    page._wall_result = {"final_wall_thickness_mm": 4.5}
    PipeDesignPage._open_wall_formulas(page)
    assert opened == [("pipe.stress", "pipe.s0", "pipe.c", "pipe.b", "pipe.wall")]


def test_both_result_cards_wire_their_own_calculation() -> None:
    source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")
    assert 'self._open_formula_step("pipe.D")' in source
    assert 'command=self._open_wall_formulas' in source


def test_each_result_value_links_to_its_own_step() -> None:
    source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")
    built = source.split("def _build", 1)[1].split("def _create_formula_toggle", 1)[0]
    for step_id in ("pipe.D", "pipe.stress", "pipe.s0", "pipe.b", "pipe.c", "pipe.wall"):
        assert f'"{step_id}"' in built
    assert '"pipe.Di"' not in built  # the standard-table look-up has no formula step


def test_label_is_turkish_first_and_in_both_catalogs() -> None:
    assert TR["action.step_by_step"] == "Formül"
    assert EN["action.step_by_step"] == "Formula"
    assert set(TR) == set(EN)
