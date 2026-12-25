"""The CuNi10Fe allowable stress is a Hesap Kabulleri value: the service, the formula text and the Word report follow it."""
from __future__ import annotations

from uuid import uuid4

import pytest

from engineering.assumptions import CUNI_STRESS_DEFAULT_MPA, DEFAULT_ASSUMPTIONS, CalculationAssumptions
from engineering.formula.pipe import legacy_pipe_steps
from engineering.module_registry import ModuleCode
from engineering.pipe_design.models import WallThicknessInput
from engineering.pipe_design.wall_standards import auxiliary_cuni_stress
from engineering.snapshots.builders import build_snapshot
from reporting.models import adapt_snapshot
from services.pipe_design_service import PipeDesignService

from .test_assumptions_report import CONTEXT, word_rows


def wall_result(material_service, pipe_size_service, engineering_constant_service, assumptions, diameter=159.):
    """The CuNi10Fe designation exists once per database, so a second call in the same test reuses the first material."""
    existing = [m for m in material_service.get_all_materials() if m.designation == "CuNi10Fe"]
    material = existing[0] if existing else material_service.create_material(
        name="Alloy " + str(uuid4()), designation="CuNi10Fe", yield_strength_mpa=200., roughness_mm=.0015)
    service = PipeDesignService(material_service, pipe_size_service, engineering_constant_service)
    return service.calculate(wall=WallThicknessInput(diameter, 8., 200., 1.8, 1., .5), material_id=material.id,
                             system_family="seawater", assumptions=assumptions)


def test_the_helper_labels_the_default_as_the_standard_and_a_changed_value_as_the_users_assumption() -> None:
    default = auxiliary_cuni_stress("CuNi10Fe", "seawater")
    assert default["value_mpa"] == 68. and default["source"] == "DPO Standardı" and default["scope"] == "pipe.cuni_direct_user"
    changed = auxiliary_cuni_stress("CuNi10Fe", "seawater", 72.5)
    assert changed["value_mpa"] == 72.5 and changed["source"] == "Hesap Kabulleri" and changed["scope"] == "pipe.cuni_direct_assumption"
    assert auxiliary_cuni_stress("316L", "seawater", 72.5) is None and auxiliary_cuni_stress("CuNi10Fe", "fire", 72.5) is None


def test_the_service_uses_the_assumed_stress_for_the_wall(material_service, pipe_size_service, engineering_constant_service) -> None:
    default = wall_result(material_service, pipe_size_service, engineering_constant_service, DEFAULT_ASSUMPTIONS)
    higher = wall_result(material_service, pipe_size_service, engineering_constant_service, CalculationAssumptions(cuni_stress_mpa=80.))
    assert default.wall_thickness.allowable_stress_mpa == 68.
    assert higher.wall_thickness.allowable_stress_mpa == 80.
    assert higher.wall_thickness.base_wall_thickness_mm == pytest.approx(159. * 8 / (20 * 80 + 8))
    assert higher.wall_thickness.base_wall_thickness_mm < default.wall_thickness.base_wall_thickness_mm
    assert higher.trace["allowable_stress_rule"]["source"] == "Hesap Kabulleri"


def test_the_formula_text_stays_true_for_any_value_because_the_value_is_a_bound_variable(
        material_service, pipe_size_service, engineering_constant_service) -> None:
    result = wall_result(material_service, pipe_size_service, engineering_constant_service, CalculationAssumptions(cuni_stress_mpa=80.))
    stress = next(step for step in legacy_pipe_steps(result) if step.step_id == "pipe.stress")
    assert stress.formula_text == "σallow = σCuNi"
    assert [(v.symbol, v.value, v.unit) for v in stress.variables] == [("σCuNi", 80., "MPa")]


def test_the_report_names_a_changed_stress_and_stays_silent_for_the_default(
        material_service, pipe_size_service, engineering_constant_service) -> None:
    def snapshot(assumptions):
        result = wall_result(material_service, pipe_size_service, engineering_constant_service, assumptions)
        return build_snapshot(ModuleCode.PIPE_DESIGN, "wall", result, context=CONTEXT)

    quiet = adapt_snapshot(snapshot(DEFAULT_ASSUMPTIONS), "tr")
    assert quiet.assumptions == ()
    used = adapt_snapshot(snapshot(CalculationAssumptions(cuni_stress_mpa=80.)), "tr")
    assert [(row.value, row.unit, row.default) for row in used.assumptions] == [("80", "MPa", "68")]
    assert ["CuNi10Fe izin verilen gerilme" in row[0] or "CuNi" in row[0] for row in word_rows(used) if row[1:2] == ["80"]] == [True]
    assert CUNI_STRESS_DEFAULT_MPA == 68.
