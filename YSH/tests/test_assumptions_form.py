"""What the Hesap Kabulleri window shows and refuses; no Tk needed."""
from __future__ import annotations

import math

import pytest

from engineering.assumptions import (
    DEFAULT_ASSUMPTIONS,
    EXCEL_ASSUMPTIONS,
    LOSS_EXCEL,
    LOSS_SI,
    CalculationAssumptions,
)
from ui.assumptions_form import AssumptionsForm, coefficient_text


def test_the_window_opens_on_the_default_set_and_shows_its_coefficients() -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    assert form.texts["gravity"] == "9,80665" and form.method == LOSS_SI
    assert form.row_is_default("gravity") and form.is_default() and not form.changed() and form.problem() is None
    assert coefficient_text(form.coefficients(LOSS_SI)) == ("6.377,71", "6.377.707,02")
    assert coefficient_text(form.coefficients(LOSS_EXCEL)) == ("6.400,00", "6.400.000,00")


def test_gravity_is_typed_with_a_comma_or_a_point_and_the_si_coefficient_follows_it() -> None:
    for text in ("9,81", "9.81"):
        form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
        form.edit("gravity", text)
        assert form.parsed() == CalculationAssumptions(9.81, LOSS_SI)
        assert not form.row_is_default("gravity") and form.changed()
        assert form.coefficients(LOSS_SI)[0] == pytest.approx(8e12 / 3600 ** 2 / (math.pi ** 2 * 9.81), rel=1e-14)
        assert form.coefficients(LOSS_EXCEL) == (6400.0, 6.4e6)  # the workbook numbers do not depend on g


def test_the_default_typed_in_another_notation_is_not_a_change() -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    form.edit("gravity", "9.80665")
    assert not form.changed() and form.row_is_default("gravity")


@pytest.mark.parametrize("text,code", [("", "required"), ("abc", "valid_number"), ("9,8,1", "valid_number"),
                                       ("20", "assumption_gravity_range"), ("8,99", "assumption_gravity_range"),
                                       ("0", "assumption_gravity_range"), ("-9,8", "assumption_gravity_range")])
def test_unusable_gravity_is_named_and_cannot_be_applied(text: str, code: str) -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    form.edit("gravity", text)
    issue = form.problem()
    assert issue is not None and issue.code == code and issue.field_key == "assumption.gravity"
    assert form.changed() and not form.row_is_default("gravity")
    assert coefficient_text(form.coefficients(LOSS_SI)) == ("—", "—")
    assert form.coefficients(LOSS_EXCEL) == (6400.0, 6.4e6)  # still a fixed number, whatever is typed
    with pytest.raises(ValueError):
        form.parsed()


def test_the_range_issue_carries_the_limits_for_the_message() -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    form.edit("gravity", "20")
    assert dict(form.problem().params) == {"minimum": 9.0, "maximum": 10.0}


def test_the_workbook_button_sets_both_entries_and_all_defaults_returns() -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    form.use_workbook()
    assert form.texts["gravity"] == "9,81" and form.method == LOSS_EXCEL
    assert form.is_workbook() and form.parsed() == EXCEL_ASSUMPTIONS and form.changed() and not form.is_default()
    form.reset_all()
    assert form.is_default() and not form.changed()


def test_a_project_on_the_workbook_set_is_not_changed_until_the_entries_differ() -> None:
    form = AssumptionsForm(EXCEL_ASSUMPTIONS)
    assert form.texts["gravity"] == "9,81" and form.method == LOSS_EXCEL and form.is_workbook() and not form.changed()
    form.reset_all()
    assert form.changed() and form.parsed() == DEFAULT_ASSUMPTIONS
    form.choose_method(LOSS_EXCEL)
    form.reset_row("gravity")
    assert form.parsed() == CalculationAssumptions(9.80665, LOSS_EXCEL)


def test_a_method_the_program_does_not_know_is_refused() -> None:
    with pytest.raises(ValueError):
        AssumptionsForm(DEFAULT_ASSUMPTIONS).choose_method("HAALAND")


# -- the wanted ENPY margin and the CuNi10Fe allowable stress ------------------------------------------------------------

def test_the_new_rows_start_at_their_defaults_and_are_shown_without_a_trailing_zero() -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    assert form.texts == {"gravity": "9,80665", "npsh_margin": "0", "cuni_stress": "68"}
    assert form.row_is_default("npsh_margin") and form.row_is_default("cuni_stress")


def test_typing_the_margin_and_the_stress_changes_the_set_and_marks_only_their_rows() -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    form.edit("npsh_margin", "0,5")
    form.edit("cuni_stress", "72.5")
    assert form.parsed() == CalculationAssumptions(npsh_margin_m=0.5, cuni_stress_mpa=72.5) and form.changed()
    assert not form.row_is_default("npsh_margin") and not form.row_is_default("cuni_stress") and form.row_is_default("gravity")
    form.reset_row("npsh_margin")
    assert form.texts["npsh_margin"] == "0" and form.parsed().cuni_stress_mpa == 72.5


@pytest.mark.parametrize("row,text,code", [("npsh_margin", "-1", "assumption_npsh_margin_range"),
                                           ("npsh_margin", "25", "assumption_npsh_margin_range"),
                                           ("cuni_stress", "10", "assumption_cuni_stress_range"),
                                           ("cuni_stress", "500", "assumption_cuni_stress_range"),
                                           ("cuni_stress", "", "required"), ("npsh_margin", "abc", "valid_number")])
def test_each_row_is_checked_against_its_own_limits(row: str, text: str, code: str) -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    form.edit(row, text)
    assert form.row_problem(row).code == code and form.problem().code == code
    assert all(form.row_problem(other) is None for other in ("gravity", "npsh_margin", "cuni_stress") if other != row)


def test_the_first_problem_in_window_order_is_the_one_shown() -> None:
    form = AssumptionsForm(DEFAULT_ASSUMPTIONS)
    form.edit("cuni_stress", "5")
    form.edit("gravity", "20")
    assert form.problem().field_key == "assumption.gravity"


def test_all_defaults_and_the_workbook_button_leave_the_new_rows_alone() -> None:
    form = AssumptionsForm(CalculationAssumptions(9.81, "EXCEL", 1.0, 70.0))
    assert form.texts == {"gravity": "9,81", "npsh_margin": "1", "cuni_stress": "70"} and form.is_workbook() and not form.changed()
    form.reset_all()
    assert form.parsed() == DEFAULT_ASSUMPTIONS and form.is_default()
    form.edit("cuni_stress", "70")
    form.use_workbook()
    assert form.parsed() == CalculationAssumptions(9.81, "EXCEL", 0.0, 70.0) and form.is_workbook()
