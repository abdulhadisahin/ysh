"""Friction factor, relative roughness and viscosity are written with their significant digits (display only)."""
from __future__ import annotations

import pytest

from engineering.head_loss.calculator import DischargeHeadLossCalculator
from engineering.head_loss.models import DischargeHeadLossInput
from engineering.precision import format_scientific, format_small_number
from core.local_loss_item import LocalLossItem
from reporting.models import format_number
from reporting.word_presentation import ReportLanguage
from tools.word_denetimi import is_shown, screen_numbers
from ui.formatting import format_user_number
from ui.widgets import formula_steps


@pytest.mark.parametrize("value, text", [
    (7.0895e-05, "7,09 × 10⁻⁵"), (5.9055e-05, "5,91 × 10⁻⁵"), (3e-06, "3,00 × 10⁻⁶"), (9.996e-05, "1,00 × 10⁻⁴"),
    (0.000999, "9,99 × 10⁻⁴"), (0.001, "0,00100"), (0.02508, "0,0251"), (0.01554, "0,0155"), (0.0079, "0,00790"),
    (0.5, "0,500"), (0.0, "0"), (-0.02508, "-0,0251"),
])
def test_small_numbers_keep_three_significant_digits(value, text) -> None:
    assert format_small_number(value) == text


def test_scientific_form_and_separator() -> None:
    assert format_scientific(7.0895e-05) == "7,09 × 10⁻⁵"
    assert format_scientific(7.0895e-05, 4, ".") == "7.090 × 10⁻⁵"
    assert format_scientific(1.5e-10) == "1,50 × 10⁻¹⁰"
    with pytest.raises(Exception):
        format_small_number(float("nan"))


def test_the_two_decimal_format_is_what_made_the_values_unreadable() -> None:
    assert format_user_number(0.02508) == "0,03" and format_user_number(7.0895e-05) == "0,00"


def test_formula_steps_write_f_with_digits_and_small_values_as_powers_of_ten() -> None:
    assert formula_steps.number(0.02508, "f") == "0,0251"
    assert formula_steps.number(2e-6) == "2,00 × 10⁻⁶"
    assert formula_steps.number(0.5814, "hL") == "0,58"  # other results keep the two-decimal rule


def test_word_reports_use_the_same_written_form_in_both_languages() -> None:
    turkish, english = ReportLanguage("tr"), ReportLanguage("en")
    assert turkish.number(7.0895e-05) == "7,09 × 10⁻⁵" and english.number(7.0895e-05) == "7.09 × 10⁻⁵"
    assert turkish.number(0.02508) == "0,0251"
    assert format_number(7.0895e-05) == "7,090 × 10⁻⁵"


def test_the_word_audit_reads_the_written_form_as_one_number_that_matches_the_screen() -> None:
    found = screen_numbers([format_small_number(7.0895e-05), format_small_number(0.02508)])
    assert (7.09e-05, 7) in [(round(value, 12), decimals) for value, decimals in found] or any(abs(v - 7.09e-05) < 1e-12 for v, _ in found)
    assert is_shown(7.0895e-05, found) and is_shown(0.02508, found)
    assert not any(abs(value - 10) < 1e-9 for value, _ in found)  # the "10" of "× 10" is not a number of its own


def test_the_pages_show_the_values_the_calculation_gives() -> None:
    """Purifier suction line of the project calculation document: f 0,0251 and k/Di 7,09 × 10⁻⁵ (not 0,03 and 0,00)."""
    result = DischargeHeadLossCalculator().calculate(DischargeHeadLossInput(
        211.58, 42.0, 3e-6, 135.0, 0.015, 5.0, [LocalLossItem("toplam", 1, 103.2)]))
    assert format_small_number(result.friction_factor) == "0,0251"
    assert format_small_number(result.relative_roughness) == "7,09 × 10⁻⁵"
