"""The minimum wall thickness of the pipe design (s = s0 + c + b) can be typed by hand."""
from __future__ import annotations

import pytest

from engineering.formula.pipe import legacy_pipe_steps
from engineering.manual_values import MINIMUM_WALL, NO_MANUAL_VALUES, ManualValue, ManualValues
from engineering.pipe_design.models import PipeDesignCalculationResult, WallThicknessInput, WallThicknessResult
from engineering.provenance import OverridePolicy
from engineering.validation import ValidationError
from services.pipe_design_service import PipeDesignService

REASON = "Proje belgesindeki değer"


def typed(value: float, reason: str = REASON) -> ManualValues:
    return ManualValues((ManualValue(MINIMUM_WALL, value, reason),))


@pytest.fixture
def service(material_service, pipe_size_service, engineering_constant_service) -> PipeDesignService:
    return PipeDesignService(material_service, pipe_size_service, engineering_constant_service)


def wall_input() -> WallThicknessInput:
    return WallThicknessInput(273.05, 16.0, 190.0, 1.8, 1.0, 1.0)


def test_without_a_typed_value_the_result_and_its_saved_data_are_unchanged(service) -> None:
    plain = service.calculate(wall=wall_input())
    explicit = service.calculate(wall=wall_input(), manual=NO_MANUAL_VALUES)
    assert plain.wall_thickness == explicit.wall_thickness
    assert set(plain.wall_thickness.to_dict()) == {
        "allowable_stress_mpa", "base_wall_thickness_mm", "bend_allowance_mm", "corrosion_allowance_mm",
        "final_wall_thickness_mm", "selected_standard_wall_thickness_mm"}
    assert plain.wall_thickness.manual_reason is None and plain.wall_thickness.calculated_wall_thickness_mm is None


def test_a_typed_minimum_replaces_s_and_keeps_the_steps_before_it(service) -> None:
    plain = service.calculate(wall=wall_input()).wall_thickness
    result = service.calculate(wall=wall_input(), manual=typed(9.5)).wall_thickness
    assert result.final_wall_thickness_mm == 9.5
    assert result.calculated_wall_thickness_mm == plain.final_wall_thickness_mm and result.manual_reason == REASON
    assert (result.allowable_stress_mpa, result.base_wall_thickness_mm, result.bend_allowance_mm, result.corrosion_allowance_mm) == (
        plain.allowable_stress_mpa, plain.base_wall_thickness_mm, plain.bend_allowance_mm, plain.corrosion_allowance_mm)


def test_a_typed_minimum_can_be_smaller_than_the_calculated_one(service) -> None:
    plain = service.calculate(wall=wall_input()).wall_thickness
    result = service.calculate(wall=wall_input(), manual=typed(plain.final_wall_thickness_mm / 2)).wall_thickness
    assert result.final_wall_thickness_mm == plain.final_wall_thickness_mm / 2


def test_the_standard_wall_recommendation_continues_from_the_typed_minimum(service, material_service) -> None:
    material = material_service.get_all_materials()[0]
    inputs = WallThicknessInput(88.9, 10.0, None, 1.8, 1.0, 1.0)
    plain = service.calculate(wall=inputs, material_id=material.id, system_family="fuel")
    big = service.calculate(wall=WallThicknessInput(88.9, 10.0, None, 1.8, 1.0, 1.0), material_id=material.id,
                            system_family="fuel", manual=typed(6.0))
    assert plain.trace["wall_standard"]["nominal_wall_mm"] < 6.0
    assert big.trace["wall_standard"]["nominal_wall_mm"] >= 6.0
    assert big.wall_thickness.selected_standard_wall_thickness_mm == big.trace["wall_standard"]["nominal_wall_mm"]


def test_the_typed_data_survives_saving_and_loading(service) -> None:
    result = service.calculate(wall=wall_input(), manual=typed(9.5))
    again = WallThicknessResult.from_dict(result.wall_thickness.to_dict())
    assert again == result.wall_thickness
    whole = PipeDesignCalculationResult.from_dict(result.to_dict())
    assert whole.wall_thickness == result.wall_thickness


def test_an_old_saved_result_without_the_fields_still_loads() -> None:
    old = {"allowable_stress_mpa": 100.0, "base_wall_thickness_mm": 1.0, "bend_allowance_mm": 0.0,
           "corrosion_allowance_mm": 1.0, "final_wall_thickness_mm": 2.0, "selected_standard_wall_thickness_mm": None}
    loaded = WallThicknessResult.from_dict(old)
    assert loaded.manual_reason is None and loaded.final_wall_thickness_mm == 2.0


@pytest.mark.parametrize("bad,code", [(0.0, "greater_than_zero"), (-1.0, "greater_than_zero"), (float("nan"), "valid_number")])
def test_the_minimum_must_be_a_positive_number(bad: float, code: str) -> None:
    with pytest.raises(ValidationError) as caught:
        ManualValue(MINIMUM_WALL, bad, REASON)
    assert caught.value.issue.code == code


def test_a_reason_is_required() -> None:
    with pytest.raises(ValidationError) as caught:
        ManualValue(MINIMUM_WALL, 3.0, " ")
    assert caught.value.issue.code == "manual_reason_required"


def step_of(result, step_id: str):
    return next(step for step in legacy_pipe_steps(result) if step.step_id == step_id)


def test_the_wall_step_shows_the_typed_value_the_calculated_one_and_the_reason(service) -> None:
    plain = service.calculate(wall=wall_input())
    result = service.calculate(wall=wall_input(), manual=typed(9.5))
    (value,) = [v for v in step_of(result, "pipe.wall").used_values if v.symbol == "s"]
    assert (value.used_value, value.recommended_value, value.override_reason) == (9.5, plain.wall_thickness.final_wall_thickness_mm, REASON)
    assert value.override_policy is OverridePolicy.SUGGESTED
    assert step_of(result, "pipe.wall").result_value == 9.5
    assert all(v.symbol != "s" for v in step_of(plain, "pipe.wall").used_values)


def test_a_typed_value_equal_to_the_calculated_one_is_shown_as_the_users_own(service) -> None:
    plain = service.calculate(wall=wall_input())
    same = service.calculate(wall=wall_input(), manual=typed(plain.wall_thickness.final_wall_thickness_mm))
    (value,) = [v for v in step_of(same, "pipe.wall").used_values if v.symbol == "s"]
    assert value.override_policy is OverridePolicy.USER_INPUT and value.selection_reason == REASON


def test_the_snapshot_and_the_word_report_carry_the_typed_minimum(service) -> None:
    from engineering.snapshots.builders import build_snapshot
    from engineering.snapshots.models import ModuleCode
    from .test_manual_values import _word_text
    from .test_system_context_phase12 import context
    plain = service.calculate(wall=wall_input())
    result = service.calculate(wall=wall_input(), manual=typed(9.5))
    snapshot = build_snapshot(ModuleCode.PIPE_DESIGN, "wall", result, context=context())
    report, document = _word_text(snapshot)
    assert [(m.symbol, m.used, m.reason) for m in report.manual_values] == [("s", 9.5, REASON)]
    assert report.manual_values[0].calculated == plain.wall_thickness.final_wall_thickness_mm
    assert "Elle Değiştirilen Değerler" in [p.text for p in document.paragraphs]
    plain_report, plain_document = _word_text(build_snapshot(ModuleCode.PIPE_DESIGN, "wall", plain, context=context()))
    assert plain_report.manual_values == () and "Elle Değiştirilen Değerler" not in [p.text for p in plain_document.paragraphs]
