"""Hand-entered intermediate values: model, calculators, services, formula steps and project data."""
from dataclasses import fields
import json

import pytest

from core.local_loss_item import LocalLossItem
from engineering.formula.discharge import hydraulic_steps
from engineering.formula.suction import suction_steps
from engineering.head_loss.calculator import DischargeHeadLossCalculator
from engineering.head_loss.models import DischargeHeadLossInput
from engineering.manual_values import (
    FRICTION_FACTOR, LOCAL_LOSS, NO_MANUAL_VALUES, PIPE_LOSS, RELATIVE_ROUGHNESS, REYNOLDS,
    SUCTION_PRESSURE_HEAD, VAPOUR_PRESSURE_HEAD, VELOCITY, ManualValue, ManualValues,
)
from engineering.provenance import OverridePolicy
from engineering.formula.models import FormulaStep
from engineering.snapshots.serialization import canonical, decode
from engineering.suction_npsh.calculator import SuctionNPSHCalculator
from engineering.suction_npsh.models import ENPYInput, SuctionNPSHInput
from engineering.validation import ValidationError
from services.discharge_head_loss_service import DischargeHeadLossService
from services.suction_npsh_service import SuctionNPSHService
from .test_discharge_v2_phase8 import inputs as discharge_inputs
from .test_suction_v2_phase9 import enpy_input, suction_input

REASON = "Moody diyagramından okundu"
ITEMS = [LocalLossItem("bend", 4, 0.5)]
BASE = DischargeHeadLossInput(254.0, 532.0, 3e-6, 343.0, 0.015, 17.0, ITEMS)


def manual(**values: float) -> ManualValues:
    return ManualValues(tuple(ManualValue(key, value, REASON) for key, value in values.items()))


def used_numbers(result: object) -> dict[str, float]:
    return {f.name: getattr(result, f.name) for f in fields(result)
            if f.name not in ("metadata", "warnings", "messages", "flow_regime")}


# --- the model --------------------------------------------------------------------------------

def test_a_reason_is_required_and_trimmed() -> None:
    assert ManualValue(FRICTION_FACTOR, 0.017, "  Moody  ").reason == "Moody"
    for reason in ("", "   ", None):
        with pytest.raises(ValidationError) as error:
            ManualValue(FRICTION_FACTOR, 0.017, reason)  # type: ignore[arg-type]
        assert error.value.issue.code == "manual_reason_required"


@pytest.mark.parametrize("key,bad,code", [
    (FRICTION_FACTOR, 0, "greater_than_zero"), (FRICTION_FACTOR, -0.01, "greater_than_zero"),
    (REYNOLDS, 0, "greater_than_zero"), (VELOCITY, float("nan"), "valid_number"),
    (PIPE_LOSS, -1, "zero_or_greater"), (LOCAL_LOSS, float("inf"), "valid_number"),
    (RELATIVE_ROUGHNESS, True, "valid_number"),
])
def test_values_are_validated_by_the_step(key: str, bad: object, code: str) -> None:
    with pytest.raises(ValidationError) as error:
        ManualValue(key, bad, REASON)  # type: ignore[arg-type]
    assert error.value.issue.code == code


def test_zero_is_allowed_where_a_loss_can_be_zero() -> None:
    assert ManualValue(PIPE_LOSS, 0, REASON).value == 0.0
    assert ManualValue(RELATIVE_ROUGHNESS, 0, REASON).value == 0.0
    assert ManualValue(SUCTION_PRESSURE_HEAD, 0, REASON).value == 0.0


def test_unknown_step_is_rejected() -> None:
    with pytest.raises(ValueError):
        ManualValue("hhat", 1.0, REASON)


def test_set_is_immutable_and_replaces_by_step() -> None:
    first = manual(f=0.017)
    second = first.with_value(ManualValue(FRICTION_FACTOR, 0.02, REASON))
    assert first.get("f").value == 0.017 and second.get("f").value == 0.02 and len(second) == 1
    assert not second.without("f") and not NO_MANUAL_VALUES
    with pytest.raises(AttributeError):
        first.anything = 1  # type: ignore[attr-defined]
    assert hash(first) == hash(manual(f=0.017)) and first == manual(f=0.017)


def test_project_data_round_trips_and_drops_damaged_entries() -> None:
    original = manual(f=0.017, hL=12.5)
    state = json.loads(json.dumps(original.to_state()))
    assert ManualValues.from_state(state) == original
    damaged = {"f": {"value": 0.017, "reason": REASON}, "hf": {"value": "x", "reason": REASON},
               "hL": {"value": 3, "reason": ""}, "zzz": {"value": 1, "reason": REASON}, "Re": 5}
    assert ManualValues.from_state(damaged) == manual(f=0.017)
    assert not ManualValues.from_state(None) and not ManualValues.from_state([1, 2])


# --- the hydraulic calculator -----------------------------------------------------------------

def test_without_hand_entered_values_nothing_changes() -> None:
    plain = DischargeHeadLossCalculator().calculate(BASE)
    assert used_numbers(DischargeHeadLossCalculator().calculate(BASE, NO_MANUAL_VALUES)) == used_numbers(plain)
    assert "manual" not in plain.metadata


def test_friction_factor_replaces_the_step_and_everything_after_it() -> None:
    plain = DischargeHeadLossCalculator().calculate(BASE)
    result = DischargeHeadLossCalculator().calculate(BASE, manual(f=0.017))
    assert result.friction_factor == 0.017
    from engineering.assumptions import DEFAULT_ASSUMPTIONS
    expected_pipe = DEFAULT_ASSUMPTIONS.pipe_loss_coefficient * 0.017 * 343.0 * 532.0 ** 2 / 254.0 ** 5
    assert result.pipe_friction_loss_m == expected_pipe
    assert result.local_loss_m == plain.local_loss_m
    assert result.total_hydraulic_loss_m == expected_pipe + plain.local_loss_m
    assert result.system_head_m == 17.0 + result.total_hydraulic_loss_m
    # the steps before it stay as calculated
    assert (result.flow_velocity_m_s, result.reynolds_number, result.relative_roughness) == (
        plain.flow_velocity_m_s, plain.reynolds_number, plain.relative_roughness)
    (applied,) = result.metadata["manual"]
    assert (applied.key, applied.value, applied.calculated, applied.reason) == (
        "f", 0.017, plain.friction_factor, REASON)


def test_each_step_feeds_only_the_steps_after_it() -> None:
    plain = DischargeHeadLossCalculator().calculate(BASE)
    velocity = DischargeHeadLossCalculator().calculate(BASE, manual(V=1.0))
    assert velocity.flow_velocity_m_s == 1.0
    assert velocity.reynolds_number == 1.0 * (0.254) / 3e-6          # Re follows the entered velocity
    assert velocity.local_loss_m == plain.local_loss_m                # hL does not use V
    reynolds = DischargeHeadLossCalculator().calculate(BASE, manual(Re=50000.0))
    assert reynolds.flow_velocity_m_s == plain.flow_velocity_m_s and reynolds.reynolds_number == 50000.0
    assert reynolds.friction_factor != plain.friction_factor          # f follows the entered Re
    relative = DischargeHeadLossCalculator().calculate(BASE, manual(k_Di=1e-3))
    assert relative.relative_roughness == 1e-3 and relative.friction_factor > plain.friction_factor
    pipe = DischargeHeadLossCalculator().calculate(BASE, manual(hf=5.0))
    assert pipe.pipe_friction_loss_m == 5.0 and pipe.friction_factor == plain.friction_factor
    assert pipe.total_hydraulic_loss_m == 5.0 + plain.local_loss_m
    local = DischargeHeadLossCalculator().calculate(BASE, manual(hL=2.0))
    assert local.local_loss_m == 2.0 and local.pipe_friction_loss_m == plain.pipe_friction_loss_m
    assert local.total_hydraulic_loss_m == plain.pipe_friction_loss_m + 2.0


def test_a_hand_entered_factor_wins_over_a_hand_entered_pipe_loss_chain() -> None:
    """hf entered by hand ignores f's effect on hf, but the f value is still reported as used."""
    result = DischargeHeadLossCalculator().calculate(BASE, manual(f=0.05, hf=7.0))
    assert result.friction_factor == 0.05 and result.pipe_friction_loss_m == 7.0
    assert [a.key for a in result.metadata["manual"]] == ["f", "hf"]


def test_calculated_value_of_a_step_follows_the_steps_before_it() -> None:
    """The comparison value of f is the one the calculator gives from the Re that is actually used."""
    result = DischargeHeadLossCalculator().calculate(BASE, manual(Re=50000.0, f=0.03))
    plain_at_50000 = DischargeHeadLossCalculator().calculate(BASE, manual(Re=50000.0))
    reynolds, factor = result.metadata["manual"]
    assert reynolds.calculated == DischargeHeadLossCalculator().calculate(BASE).reynolds_number
    assert factor.calculated == plain_at_50000.friction_factor


def test_a_factor_can_be_entered_where_colebrook_cannot_be_solved(monkeypatch: pytest.MonkeyPatch) -> None:
    """A value the user supplies is not blocked by the solver; without it the same input still fails."""
    def does_not_converge(*_args: object) -> float:
        raise ValueError("Colebrook-White friction factor did not converge.")
    monkeypatch.setattr("engineering.head_loss.calculator.turbulent_friction_factor", does_not_converge)
    with pytest.raises(ValidationError) as error:
        DischargeHeadLossCalculator().calculate(BASE)
    assert error.value.issue.code == "friction_factor_unavailable"
    result = DischargeHeadLossCalculator().calculate(BASE, manual(f=0.08))
    (factor,) = result.metadata["manual"]
    assert result.friction_factor == 0.08 and factor.calculated is None
    assert result.flow_regime == "Turbulent"


def test_the_transitional_warning_goes_away_when_the_factor_is_entered() -> None:
    transitional = DischargeHeadLossInput(100.0, 0.85, 1e-6, 10.0, 0.015, 0.0, [])
    plain = DischargeHeadLossCalculator().calculate(transitional)
    assert any(w.code == "transitional_flow_regime" for w in plain.warnings)
    entered = DischargeHeadLossCalculator().calculate(transitional, manual(f=0.03))
    assert not any(w.code == "transitional_flow_regime" for w in entered.warnings)


# --- ENPY -------------------------------------------------------------------------------------

def test_enpy_heads_are_replaced_and_the_rest_follows() -> None:
    value = ENPYInput(2.0, 120000.0, 3000.0, 850.0, 2.0, 3.0)
    plain = SuctionNPSHCalculator().calculate_enpy(value)
    result = SuctionNPSHCalculator().calculate_enpy(value, manual(PE=14.0, Pb=0.5))
    assert result.suction_pressure_head_m == 14.0 and result.vapour_pressure_head_m == 0.5
    assert result.enpym_available_m == 14.0 - 0.5 - 2.0 - 2.0
    assert result.npsh_margin_m == result.enpym_available_m - 3.0
    assert [a.calculated for a in result.metadata["manual"]] == [plain.suction_pressure_head_m, plain.vapour_pressure_head_m]
    assert "manual" not in plain.metadata


def test_combined_suction_calculation_hands_the_values_to_both_stages() -> None:
    value = SuctionNPSHInput(101.0, 20.0, 2e-6, 20.0, 0.015, ITEMS, 120000.0, 3000.0, 850.0, 2.0, 3.0)
    plain = SuctionNPSHCalculator().calculate(value)
    result = SuctionNPSHCalculator().calculate(value, manual(f=0.03, PE=15.0))
    assert result.metadata["head_loss"].friction_factor == 0.03
    assert result.suction_pressure_head_m == 15.0
    assert result.suction_line_loss_m != plain.suction_line_loss_m


# --- services ---------------------------------------------------------------------------------

def test_discharge_service_uses_the_values_of_the_input() -> None:
    service = DischargeHeadLossService(object())
    plain = service.calculate_v2(discharge_inputs())
    entered = service.calculate_v2(discharge_inputs(manual=manual(f=0.03)))
    assert entered.friction_factor == 0.03 and entered.pipe_friction_loss_m != plain.pipe_friction_loss_m
    assert entered.input.manual == manual(f=0.03)
    assert used_numbers(service.calculate_v2(discharge_inputs())) == used_numbers(plain)


def test_suction_service_hands_hydraulic_and_enpy_values_to_their_stages() -> None:
    service = SuctionNPSHService(object())
    both = manual(f=0.03, PE=15.0, Pb=0.4)
    plain = service.calculate_v2(suction_input(), enpy_input())
    result = service.calculate_v2(suction_input(manual=both), enpy_input(manual=both))
    assert result.hydraulic.friction_factor == 0.03
    assert result.suction_pressure_head_m == 15.0 and result.vapour_pressure_head_m == 0.4
    assert plain.hydraulic.friction_factor != 0.03


def test_each_stage_reports_only_the_values_it_used() -> None:
    """The suction page shows the note "calculated: …" of a box from the stage that used it."""
    service = SuctionNPSHService(object())
    both = manual(f=0.03, PE=15.0, Pb=0.4)
    result = service.calculate_v2(suction_input(manual=both), enpy_input(manual=both))
    assert [applied.key for applied in result.hydraulic.metadata["manual"]] == ["f"]
    assert [applied.key for applied in result.metadata["manual"]] == ["PE", "Pb"]


# --- formula steps ----------------------------------------------------------------------------

def step_of(steps: tuple, step_id: str):
    return next(s for s in steps if s.step_id == step_id)


def test_formula_steps_show_the_entered_value_with_the_calculated_one_and_the_reason() -> None:
    service = DischargeHeadLossService(object())
    plain = service.calculate_v2(discharge_inputs())
    result = service.calculate_v2(discharge_inputs(manual=manual(f=0.03, hL=4.0)))
    steps = hydraulic_steps(result)
    (f_value,) = [v for v in step_of(steps, "discharge.f").used_values if v.symbol == "f"]
    assert f_value.used_value == 0.03 and f_value.recommended_value == plain.friction_factor
    assert f_value.override_policy is OverridePolicy.SUGGESTED and f_value.is_overridden
    assert f_value.override_reason == REASON
    (hl_value,) = [v for v in step_of(steps, "discharge.hL").used_values if v.symbol == "hL"]
    assert hl_value.used_value == 4.0 and hl_value.override_reason == REASON
    assert step_of(steps, "discharge.f").result_value == 0.03
    assert not [v for v in step_of(steps, "discharge.V").used_values]


def test_formula_steps_without_values_are_unchanged() -> None:
    service = DischargeHeadLossService(object())
    steps = hydraulic_steps(service.calculate_v2(discharge_inputs()))
    assert [s.step_id for s in steps if any(v.override_reason for v in s.used_values)] == []
    assert [v.symbol for v in step_of(steps, "discharge.f").used_values] == ["k"]


def test_a_value_equal_to_the_calculated_one_is_shown_as_the_users_own() -> None:
    service = DischargeHeadLossService(object())
    plain = service.calculate_v2(discharge_inputs())
    same = service.calculate_v2(discharge_inputs(manual=manual(f=plain.friction_factor)))
    (value,) = [v for v in step_of(hydraulic_steps(same), "discharge.f").used_values if v.symbol == "f"]
    assert value.override_policy is OverridePolicy.USER_INPUT and value.selection_reason == REASON


def test_enpy_step_carries_the_entered_heads() -> None:
    service = SuctionNPSHService(object())
    both = manual(PE=15.0, Pb=0.4)
    result = service.calculate_v2(suction_input(), enpy_input(manual=both))
    symbols = [v.symbol for v in step_of(suction_steps(result), "suction.ENPYm").used_values]
    assert "PE/(ρg)" in symbols and "Pb/(ρg)" in symbols


def test_snapshot_serialization_keeps_the_entered_value_and_its_reason() -> None:
    service = DischargeHeadLossService(object())
    steps = hydraulic_steps(service.calculate_v2(discharge_inputs(manual=manual(f=0.03))))
    restored = tuple(decode(FormulaStep, json.loads(canonical(step))) for step in steps)
    assert restored == steps
    (value,) = [v for v in step_of(restored, "discharge.f").used_values if v.symbol == "f"]
    assert value.used_value == 0.03 and value.override_reason == REASON


# --- the report -------------------------------------------------------------------------------

def _word_text(snapshot, language="tr"):
    from io import BytesIO
    from docx import Document
    from reporting.models import adapt_snapshot
    from reporting.word_renderer import render_word
    report = adapt_snapshot(snapshot, language)
    document = Document(BytesIO(render_word(report)))
    return report, document


def _snapshot(result):
    from engineering.snapshots.builders import build_snapshot
    from engineering.snapshots.models import ModuleCode
    from .test_system_context_phase12 import context
    return build_snapshot(ModuleCode.DISCHARGE, "hydraulics", result, context=context())


def test_the_report_lists_hand_entered_values_in_their_own_table() -> None:
    service = DischargeHeadLossService(object())
    plain = service.calculate_v2(discharge_inputs())
    result = service.calculate_v2(discharge_inputs(manual=manual(f=0.03, hL=4.0)))
    report, document = _word_text(_snapshot(result))
    assert [(m.symbol, m.used, m.reason) for m in report.manual_values] == [
        ("f", 0.03, REASON), ("hL", 4.0, REASON)]
    assert report.manual_values[0].calculated == plain.friction_factor
    tables = [[[cell.text for cell in row.cells] for row in table.rows] for table in document.tables]
    manual_table = next(rows for rows in tables if rows[0][-1] == "Gerekçe" and rows[0][2] == "Hesaplanan")
    assert rows_symbols(manual_table) == ["f", "hL"]
    assert all(REASON in row[-1] for row in manual_table[1:])
    heading_texts = [p.text for p in document.paragraphs]
    assert "Elle Değiştirilen Değerler" in heading_texts


def rows_symbols(table: list[list[str]]) -> list[str]:
    return [row[1] for row in table[1:]]


def test_a_report_without_hand_entered_values_has_no_such_table() -> None:
    result = DischargeHeadLossService(object()).calculate_v2(discharge_inputs())
    report, document = _word_text(_snapshot(result))
    assert report.manual_values == ()
    assert "Elle Değiştirilen Değerler" not in [p.text for p in document.paragraphs]


def test_the_english_report_has_the_same_table() -> None:
    result = DischargeHeadLossService(object()).calculate_v2(discharge_inputs(manual=manual(f=0.03)))
    report, document = _word_text(_snapshot(result), "en")
    assert "Values Entered by Hand" in [p.text for p in document.paragraphs]
    assert report.manual_values[0].label == "Darcy friction factor"


def test_the_entered_value_is_not_repeated_as_selection_rows() -> None:
    result = DischargeHeadLossService(object()).calculate_v2(discharge_inputs(manual=manual(f=0.03)))
    report, _document = _word_text(_snapshot(result))
    labels = [field.label for field in report.selections]
    assert "Override gerekçesi" not in labels and "Önerilen değer" not in labels


def test_the_translations_exist_in_both_languages() -> None:
    from i18n.messages_en import MESSAGES as EN
    from i18n.messages_tr import MESSAGES as TR
    keys = [k for k in TR if k.startswith(("manual.", "report.manual", "field.manual", "validation.manual"))]
    assert len(keys) >= 16 and set(TR) == set(EN)
