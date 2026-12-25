"""Calculation assumptions (Hesap Kabulleri): g and the head-loss coefficient method reach every hydraulic result."""
from __future__ import annotations

import math
from dataclasses import replace

import pytest

from engineering.assumptions import (
    DEFAULT_ASSUMPTIONS, EXCEL_ASSUMPTIONS, GRAVITY_DEFAULT_M_S2, LOSS_EXCEL, LOSS_SI, CalculationAssumptions,
)
from engineering.formula.discharge import hydraulic_steps
from engineering.head_loss.calculator import DischargeHeadLossCalculator
from engineering.head_loss.models import DischargeHeadLossInput, LocalLossItem
from engineering.head_loss.pressure import pressure_equivalent_bar
from engineering.suction_npsh.models import ENPYInput
from engineering.suction_npsh.calculator import SuctionNPSHCalculator
from engineering.validation import ValidationError
from services.discharge_head_loss_service import DischargeHeadLossService
from services.suction_npsh_service import SuctionNPSHService
from .test_discharge_v2_phase8 import inputs
from .test_suction_v2_phase9 import enpy_input, suction_input


def loss_input() -> DischargeHeadLossInput:
    return DischargeHeadLossInput(101, 20, 2e-6, 20, .015, 2, [LocalLossItem("bend", 2, .5)])


def test_the_default_is_exact_si_with_the_standard_gravity() -> None:
    a = DEFAULT_ASSUMPTIONS
    assert a.gravity_m_s2 == GRAVITY_DEFAULT_M_S2 == 9.80665 and a.loss_method == LOSS_SI and a.is_default
    # Q m³/h -> m³/s, Di mm -> m:  hL = 8 K Q² / (π² g Di⁴)  ->  8e12 / (3600² π² g) = 6377,707
    assert a.local_loss_coefficient == pytest.approx(8e12 / (3600 ** 2 * math.pi ** 2 * 9.80665), rel=1e-14)
    assert a.local_loss_coefficient == pytest.approx(6377.707, abs=1e-3)
    assert a.pipe_loss_coefficient == pytest.approx(1000 * a.local_loss_coefficient, rel=1e-14)


def test_the_si_coefficient_follows_g_and_the_excel_one_does_not() -> None:
    si = CalculationAssumptions(gravity_m_s2=9.81)
    assert si.local_loss_coefficient == pytest.approx(DEFAULT_ASSUMPTIONS.local_loss_coefficient * 9.80665 / 9.81, rel=1e-14)
    excel = CalculationAssumptions(gravity_m_s2=9.78, loss_method=LOSS_EXCEL)
    assert (excel.local_loss_coefficient, excel.pipe_loss_coefficient) == (6400.0, 6.4e6)
    assert EXCEL_ASSUMPTIONS == CalculationAssumptions(9.81, LOSS_EXCEL) and not EXCEL_ASSUMPTIONS.is_default


@pytest.mark.parametrize("gravity", [0, -9.8, 8.99, 10.01, float("nan"), float("inf"), True, "9.8", None])
def test_an_invalid_gravity_is_refused(gravity) -> None:
    with pytest.raises(ValidationError):
        CalculationAssumptions(gravity_m_s2=gravity)


def test_an_unknown_method_is_refused() -> None:
    with pytest.raises(ValidationError):
        CalculationAssumptions(loss_method="HAALAND")


def test_payload_round_trip_and_missing_payload() -> None:
    changed = CalculationAssumptions(9.81, LOSS_EXCEL)
    assert CalculationAssumptions.from_payload(changed.to_payload()) == changed
    assert CalculationAssumptions.from_payload(None) is DEFAULT_ASSUMPTIONS
    assert CalculationAssumptions.from_payload({}) is DEFAULT_ASSUMPTIONS
    with pytest.raises(ValidationError):
        CalculationAssumptions.from_payload([1, 2])
    with pytest.raises(ValidationError):
        CalculationAssumptions.from_payload({"gravity_m_s2": 20})


def test_the_calculator_uses_the_coefficients_of_the_assumptions() -> None:
    value = loss_input()
    si = DischargeHeadLossCalculator().calculate(value)
    excel = DischargeHeadLossCalculator().calculate(value, assumptions=CalculationAssumptions(9.81, LOSS_EXCEL))
    k, q, d = 1.0, 20.0, 101.0
    assert excel.local_loss_m == pytest.approx(6400 * si.local_loss_coefficient_total * q ** 2 / d ** 4, rel=1e-13)
    assert si.local_loss_m == pytest.approx(DEFAULT_ASSUMPTIONS.local_loss_coefficient * si.local_loss_coefficient_total * q ** 2 / d ** 4, rel=1e-13)
    assert excel.pipe_friction_loss_m == pytest.approx(
        6.4e6 * excel.friction_factor * 20 * q ** 2 / d ** 5, rel=1e-13)
    assert si.local_loss_m / excel.local_loss_m == pytest.approx(DEFAULT_ASSUMPTIONS.local_loss_coefficient / 6400, rel=1e-13)
    assert k == 1.0


def test_the_calculated_loss_equals_the_dynamic_head_form_in_si() -> None:
    """hf + hL in SI equals (f L/Di + ΣK) V²/(2g): the coefficient is the same law, only rewritten."""
    result = DischargeHeadLossCalculator().calculate(loss_input())
    d, q = 0.101, 20 / 3600
    v = q / (math.pi * d * d / 4)
    expected = (result.friction_factor * 20 / d + result.local_loss_coefficient_total) * v * v / (2 * 9.80665)
    assert result.total_hydraulic_loss_m == pytest.approx(expected, rel=1e-12)


def test_the_metadata_names_the_assumptions_used() -> None:
    result = DischargeHeadLossCalculator().calculate(loss_input(), assumptions=CalculationAssumptions(9.81, LOSS_EXCEL))
    assert result.metadata["gravity_m_s2"] == 9.81 and result.metadata["loss_method"] == LOSS_EXCEL
    assert (result.metadata["local_loss_coefficient"], result.metadata["pipe_loss_coefficient"]) == (6400.0, 6.4e6)


def test_pressure_and_enpy_use_the_same_g() -> None:
    assert pressure_equivalent_bar(850, 75.0) == 850 * 9.80665 * 75.0 / 100_000
    assert pressure_equivalent_bar(850, 75.0, EXCEL_ASSUMPTIONS) == 850 * 9.81 * 75.0 / 100_000
    value = ENPYInput(2.0, 120000, 3000, 850, 2, None)
    default = SuctionNPSHCalculator().calculate_enpy(value)
    other = SuctionNPSHCalculator().calculate_enpy(value, assumptions=CalculationAssumptions(9.81))
    assert default.metadata["gravity_m_s2"] == 9.80665 and other.metadata["gravity_m_s2"] == 9.81
    assert default.suction_pressure_head_m == 120000 / (850 * 9.80665)
    assert other.suction_pressure_head_m == 120000 / (850 * 9.81)


def test_the_discharge_service_chain_carries_the_assumptions() -> None:
    service = DischargeHeadLossService(object())
    default = service.calculate_v2(inputs())
    excel = service.calculate_v2(inputs(assumptions=EXCEL_ASSUMPTIONS))
    assert default.local_loss_m != excel.local_loss_m
    assert excel.metadata["local_loss_coefficient"] == 6400.0
    assert default.metadata["local_loss_coefficient"] == DEFAULT_ASSUMPTIONS.local_loss_coefficient


def test_the_suction_service_chain_carries_the_assumptions() -> None:
    service = SuctionNPSHService(object())
    default = service.calculate_v2(suction_input(), enpy_input())
    other = CalculationAssumptions(9.81, LOSS_EXCEL)
    excel = service.calculate_v2(suction_input(assumptions=other), enpy_input(assumptions=other))
    assert excel.hydraulic.metadata["local_loss_coefficient"] == 6400.0
    assert excel.hydraulic.local_loss_m != default.hydraulic.local_loss_m
    assert default.metadata["gravity_m_s2"] == 9.80665 and excel.metadata["gravity_m_s2"] == 9.81
    assert excel.enpym_available_m != default.enpym_available_m


def test_the_formula_steps_name_the_coefficients_and_bind_their_values() -> None:
    result = DischargeHeadLossService(object()).calculate_v2(inputs(assumptions=EXCEL_ASSUMPTIONS))
    steps = {step.step_id: step for step in hydraulic_steps(result)}
    assert steps["discharge.hL"].formula_text == "hL = Cl × Ktotal × Q² / Di⁴"
    assert steps["discharge.hf"].formula_text == "hf = Cf × f × L × Q² / Di⁵"
    bound = {v.symbol: v.value for step in steps.values() for v in step.variables}
    assert bound["Cl"] == 6400.0 and bound["Cf"] == 6.4e6


def test_replacing_a_field_keeps_the_object_frozen_and_validated() -> None:
    changed = replace(DEFAULT_ASSUMPTIONS, gravity_m_s2=9.81)
    assert changed.gravity_m_s2 == 9.81 and DEFAULT_ASSUMPTIONS.gravity_m_s2 == 9.80665
    with pytest.raises(ValidationError):
        replace(DEFAULT_ASSUMPTIONS, gravity_m_s2=0)


# -- the wanted ENPY margin and the CuNi10Fe allowable stress ------------------------------------------------------------

def test_the_new_assumptions_have_their_defaults_and_travel_in_the_payload() -> None:
    from engineering.assumptions import CalculationAssumptions, DEFAULT_ASSUMPTIONS
    assert DEFAULT_ASSUMPTIONS.npsh_margin_m == 0.0 and DEFAULT_ASSUMPTIONS.cuni_stress_mpa == 68.0 and DEFAULT_ASSUMPTIONS.is_default
    used = CalculationAssumptions(9.81, "EXCEL", 0.5, 72.5)
    assert used.to_payload() == {"gravity_m_s2": 9.81, "loss_method": "EXCEL", "npsh_margin_m": 0.5, "cuni_stress_mpa": 72.5}
    assert CalculationAssumptions.from_payload(used.to_payload()) == used and not used.is_default
    # a payload from before the two rows existed keeps working
    assert CalculationAssumptions.from_payload({"gravity_m_s2": 9.81, "loss_method": "EXCEL"}) == CalculationAssumptions(9.81, "EXCEL")


@pytest.mark.parametrize("field,value,code", [("npsh_margin_m", -0.1, "assumption_npsh_margin_range"),
                                              ("npsh_margin_m", 20.5, "assumption_npsh_margin_range"),
                                              ("cuni_stress_mpa", 19.0, "assumption_cuni_stress_range"),
                                              ("cuni_stress_mpa", 201.0, "assumption_cuni_stress_range"),
                                              ("npsh_margin_m", float("nan"), "valid_number"), ("cuni_stress_mpa", True, "valid_number"),
                                              ("cuni_stress_mpa", "68", "valid_number")])
def test_the_new_assumptions_refuse_unusable_numbers(field, value, code) -> None:
    from engineering.assumptions import CalculationAssumptions
    from engineering.validation import ValidationError
    with pytest.raises(ValidationError) as caught:
        CalculationAssumptions(**{field: value})
    assert caught.value.issue.code == code
    if code != "valid_number":
        assert set(caught.value.issue.params) == {"minimum", "maximum"}
