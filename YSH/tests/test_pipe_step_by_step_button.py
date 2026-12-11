"""The Pipe result cards open the existing formula view at the step behind the result."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from ui.pages.pipe_design_page import PipeDesignPage
from ui.widgets.formula_view import FormulaReferencePanel

ROOT = Path(__file__).resolve().parents[1]


def _panel(expanded: bool) -> tuple[FormulaReferencePanel, list]:
    calls: list = []
    panel = FormulaReferencePanel.__new__(FormulaReferencePanel)
    panel._expanded = expanded
    panel._dialog = None
    panel._steps = tuple(SimpleNamespace(step_id=i) for i in ("pipe.D", "pipe.stress", "pipe.wall"))

    def toggle() -> None:
        calls.append("toggle")
        panel._expanded = True

    panel.toggle = toggle
    panel._select_step = lambda index: calls.append(("select", index))
    return panel, calls


def test_open_step_opens_a_closed_view_and_selects_the_step() -> None:
    panel, calls = _panel(expanded=False)
    panel.open_step("pipe.wall")
    assert calls == ["toggle", ("select", 2)]


def test_open_step_on_an_open_view_only_moves_to_the_step() -> None:
    panel, calls = _panel(expanded=True)
    panel.open_step("pipe.D")
    assert calls == [("select", 0)]


def test_open_step_with_an_unknown_id_keeps_the_current_step() -> None:
    panel, calls = _panel(expanded=True)
    panel.open_step("pipe.unknown")
    assert calls == []


def test_page_action_targets_the_step_and_needs_a_result() -> None:
    opened: list[str] = []
    page = SimpleNamespace(_diameter_result={}, _wall_result={},
                           _formula_panel=SimpleNamespace(open_step=opened.append))
    PipeDesignPage._open_formula_step(page, "pipe.D")
    assert opened == []
    page._diameter_result = {"diameter_mm": 50.0}
    PipeDesignPage._open_formula_step(page, "pipe.D")
    assert opened == ["pipe.D"]


def test_both_result_cards_wire_their_own_step() -> None:
    source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")
    assert 'self._open_formula_step("pipe.D")' in source
    assert 'self._open_formula_step("pipe.wall")' in source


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
