"""Pure approved calculations for pipe diameter and wall thickness."""
from __future__ import annotations
import math
from collections.abc import Sequence
from core.pipe_size import PipeSize
from engineering.pipe_design.models import PipeDiameterInput,PipeDiameterResult,WallThicknessInput,WallThicknessResult
from engineering.pipe_design.validation import validate_diameter_input,validate_wall_input
class PipeDesignCalculator:
    """Executes formulas without database, service, or UI dependencies."""
    def calculate_diameter(self,value:PipeDiameterInput)->PipeDiameterResult:
        """Calculate D = sqrt(4Q/(V*pi)) using SI flow rate."""
        validate_diameter_input(value);flow_m3s=value.flow_rate_m3h/3600;diameter=math.sqrt((4*flow_m3s)/(value.design_velocity_mps*math.pi));return PipeDiameterResult(diameter,diameter*1000)
    def recommend_dn(self,result:PipeDiameterResult,pipe_sizes:Sequence[PipeSize], *, flow_rate_m3h: float | None = None, maximum_velocity_mps: float | None = None)->PipeDiameterResult:
        """Recommend the first suitable distinct nominal DN.

        A DN can have many EN 10220 wall-thickness rows.  The row with the
        largest inside diameter represents the nominal size for this selection;
        actual wall selection remains a separate engineering decision.

        Batch callers may additionally check actual velocity at full precision.
        The existing single-calculation call and its formula remain unchanged.
        """
        if maximum_velocity_mps is not None:
            validate_diameter_input(PipeDiameterInput(flow_rate_m3h,maximum_velocity_mps))
        representatives: dict[str, PipeSize] = {}
        for item in pipe_sizes:
            existing = representatives.get(item.nominal_diameter.casefold())
            if existing is None or item.inside_diameter_mm > existing.inside_diameter_mm:
                representatives[item.nominal_diameter.casefold()] = item
        ordered=sorted(representatives.values(),key=lambda item:item.outside_diameter_mm)
        if not ordered:
            result.warnings.append("pipe_size_library_empty")
            return result
        from engineering.pipe_design.selection import actual_velocity
        matching=[item for item in ordered if item.inside_diameter_mm>=result.diameter_mm
                  and (maximum_velocity_mps is None or actual_velocity(flow_rate_m3h,item.inside_diameter_mm)<=maximum_velocity_mps)]
        if not matching:
            result.warnings.append("no_suitable_dn")
            return result
        recommended=matching[0]
        result.minimum_matching_dn=recommended.nominal_diameter;result.recommended_dn=recommended.nominal_diameter;result.recommended_inside_diameter_mm=recommended.inside_diameter_mm;result.recommended_outside_diameter_mm=recommended.outside_diameter_mm;result.recommended_wall_thickness_mm=recommended.wall_thickness_mm
        return result
    def calculate_wall_thickness(self,value:WallThicknessInput)->WallThicknessResult:
        """Calculate approved allowable stress, base thickness, bend, and final thickness."""
        validate_wall_input(value)
        sigma = value.yield_strength_mpa / value.safety_factor
        return wall_from_stress(
            value.outside_diameter_mm, value.design_pressure_bar, sigma,
            value.weld_factor, value.corrosion_allowance_mm,
            value.bend_allowance_enabled, value.bend_radius_mm,
        )


def wall_from_stress(
    outside_diameter_mm: float, design_pressure_bar: float, allowable_stress_mpa: float,
    weld_factor: float, corrosion_allowance_mm: float, bend_enabled: bool,
    bend_radius_mm: float | None,
) -> WallThicknessResult:
    """Shared legacy arithmetic for validated dimensions and allowable stress.

    This function introduces no classification rule or factor. Callers own input
    validation; operation order exactly matches the pre-V2 implementation.
    """
    s0 = (outside_diameter_mm * design_pressure_bar) / ((20 * allowable_stress_mpa * weld_factor) + design_pressure_bar)
    return _wall_from_base(s0, outside_diameter_mm, allowable_stress_mpa, corrosion_allowance_mm, bend_enabled, bend_radius_mm)


def _wall_from_base(
    s0: float, outside_diameter_mm: float, allowable_stress_mpa: float, corrosion_allowance_mm: float,
    bend_enabled: bool, bend_radius_mm: float | None,
) -> WallThicknessResult:
    bend = 0.0 if not bend_enabled else .4 * (outside_diameter_mm / bend_radius_mm) * s0
    return WallThicknessResult(allowable_stress_mpa, s0, bend, corrosion_allowance_mm, s0 + corrosion_allowance_mm + bend)


def with_typed_base_wall(result: WallThicknessResult, s0: float, value: WallThicknessInput) -> WallThicknessResult:
    """The same calculation continued from a hand-entered s0: b and s follow from it, the calculated s0 is kept."""
    typed = _wall_from_base(s0, value.outside_diameter_mm, result.allowable_stress_mpa, value.corrosion_allowance_mm,
                            value.bend_allowance_enabled, value.bend_radius_mm)
    typed.calculated_base_wall_thickness_mm = result.base_wall_thickness_mm
    return typed
