"""The wanted ENPY safety margin (ENPYm − NPSHr) is a Hesap Kabulleri value: it adds a warning, never changes ENPYm itself."""
from __future__ import annotations

import pytest
from pytest import approx

from engineering.assumptions import DEFAULT_ASSUMPTIONS, CalculationAssumptions
from engineering.formula.suction import suction_steps
from engineering.formula.models import CheckStatus
from engineering.module_registry import ModuleCode
from engineering.snapshots.builders import build_snapshot
from engineering.warning_rules import evaluate_npsh_margin
from i18n.translator import Translator
from i18n.validation import render_validation_issue
from reporting.models import adapt_snapshot
from services.suction_npsh_service import SuctionNPSHService

from .test_assumptions_report import CONTEXT, linked_pipe, word_rows
from .test_calculation_accuracy import enpy
from .test_suction_v2_phase9 import enpy_input, suction_input

WANTED = CalculationAssumptions(npsh_margin_m=1.0)


def codes(result) -> list[str]:
    return [issue.code for issue in result.warnings]


def calculate(assumptions, **changes):
    from engineering.suction_npsh.calculator import SuctionNPSHCalculator
    from engineering.suction_npsh.models import ENPYInput
    values = dict(suction_line_loss_m=0.8087837213999597, suction_pressure_pa=101325.0, vapour_pressure_pa=2339.0,
                  density_kg_m3=998.2, static_suction_height_m=2.0, npsh_required_m=None) | changes
    return SuctionNPSHCalculator().calculate_enpy(ENPYInput(**values), assumptions=assumptions)


def test_with_no_wanted_margin_only_a_negative_margin_warns_as_before() -> None:
    available = enpy().enpym_available_m
    assert codes(calculate(DEFAULT_ASSUMPTIONS, npsh_required_m=available - 0.1)) == []
    assert codes(calculate(DEFAULT_ASSUMPTIONS, npsh_required_m=available + 0.1)) == ["npsh_below_required"]


def test_a_margin_between_zero_and_the_wanted_one_gets_its_own_warning_and_the_values_stay_unchanged() -> None:
    available = enpy().enpym_available_m
    short = calculate(WANTED, npsh_required_m=available - 0.3)
    assert codes(short) == ["npsh_margin_insufficient"]
    assert short.warnings[0].params == {"margin": approx(0.3), "wanted": 1.0}
    assert short.enpym_available_m == approx(available) and short.npsh_margin_m == approx(0.3)   # nothing is subtracted
    assert codes(calculate(WANTED, npsh_required_m=available - 1.0)) == []        # exactly the wanted margin is enough
    assert codes(calculate(WANTED, npsh_required_m=available - 2.0)) == []
    assert codes(calculate(WANTED, npsh_required_m=available + 0.2)) == ["npsh_below_required"]   # below NPSHr stays the critical one
    assert codes(calculate(WANTED)) == []                                         # no NPSHr typed: nothing to compare


def test_the_warning_text_names_the_margin_and_the_wanted_one_in_both_languages() -> None:
    available = enpy().enpym_available_m
    issue = calculate(WANTED, npsh_required_m=available - 0.3).warnings[0]
    tr = render_validation_issue(issue, Translator("tr"))
    en = render_validation_issue(issue, Translator("en"))
    assert "0,3" in tr and "1" in tr and "ENPY" in tr
    assert "0.3" in en and "1" in en and "margin" in en.lower()


@pytest.mark.parametrize("enpym,required,wanted,expected", [
    (6.0, 5.5, 1.0, ["npsh.margin_below_wanted"]), (6.0, 5.0, 1.0, []), (6.0, 4.0, 1.0, []),
    (6.0, 6.0, 1.0, []), (6.0, 7.0, 1.0, []), (6.0, None, 1.0, []), (6.0, 5.9, 0.0, [])])
def test_the_warning_rule_flags_only_between_zero_and_the_wanted_margin(enpym, required, wanted, expected) -> None:
    findings = evaluate_npsh_margin(enpym, required, wanted)
    assert [finding.code for finding in findings] == expected
    if findings:
        assert findings[0].actual_value == approx(enpym - required) and findings[0].lower_bound == wanted and findings[0].unit == "m"


def test_the_panel_texts_exist_in_both_languages() -> None:
    for language in ("tr", "en"):
        translate = Translator(language).translate
        for key in ("warning.npsh.margin_below_wanted", "warning.npsh.margin", "warning.npsh.margin_wanted"):
            assert translate(key) != key


def suction_result(assumptions, required_offset):
    service = SuctionNPSHService(object())
    loss = service.calculate_suction_loss_v2(suction_input(linked_pipe(), assumptions=assumptions))
    available = service.calculate_enpy_v2(loss, enpy_input(npsh_required_m=None, assumptions=assumptions)).enpym_available_m
    return service.calculate_enpy_v2(loss, enpy_input(npsh_required_m=available - required_offset, assumptions=assumptions))


def test_the_formula_check_compares_with_npshr_plus_the_wanted_margin() -> None:
    default = suction_steps(suction_result(DEFAULT_ASSUMPTIONS, 0.3))
    wanted = suction_steps(suction_result(WANTED, 0.3))
    check = lambda steps: next(step.check for step in steps if step.check is not None)
    assert check(default).status is CheckStatus.PASS and check(default).reason_key == "formula2.npsh_check"
    assert check(wanted).status is CheckStatus.WARNING and check(wanted).reason_key == "formula2.npsh_check_margin"
    assert check(wanted).reference_value == approx(check(default).reference_value + 1.0)
    enough = suction_steps(suction_result(WANTED, 1.5))
    assert check(enough).status is CheckStatus.PASS


def test_the_report_names_the_wanted_margin_for_the_suction_module_only() -> None:
    result = suction_result(WANTED, 0.3)
    report = adapt_snapshot(build_snapshot(ModuleCode.SUCTION_NPSH, "enpy", result, context=CONTEXT), "tr")
    assert [(row.value, row.unit, row.default) for row in report.assumptions] == [("1", "m", "0")]
    assert any("1" in row[1:2] and row[2:3] == ["m"] for row in word_rows(report))
    quiet = adapt_snapshot(build_snapshot(ModuleCode.SUCTION_NPSH, "enpy", suction_result(DEFAULT_ASSUMPTIONS, 0.3), context=CONTEXT), "tr")
    assert quiet.assumptions == ()
