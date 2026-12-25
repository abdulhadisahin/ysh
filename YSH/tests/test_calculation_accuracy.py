"""Independent accuracy checks of the calculation engines (no screen, no database).

Every reference value here comes from a route that does not use the program's own arithmetic: a separate
Colebrook solver (bisection), the exact SI Darcy-Weisbach / Hagen-Poiseuille equations, the standard library's
``statistics`` regression, closed-form algebra, published chart values, or numbers worked out by hand (the
derivation is in the comment next to each literal).

The project assumptions choose the straight-pipe and local-loss coefficients. The default (exact SI, 6.3777e6 and
6377.7, derived from g) is checked against the independent equations below to 1e-12. The workbook's rounded
coefficients (6.4e6 and 6400, ``EXCEL_ASSUMPTIONS``) are about 0.35 % above the exact SI ones; every case here is
also run with them and that ratio is pinned on purpose: if it ever changes, the results of every project that
uses the workbook method change with it.
"""
from __future__ import annotations

import math
import random
import statistics

import pytest
from pytest import approx

from core.local_loss_item import LocalLossItem
from core.pipe_size import PipeSize
from core.pump_reference import PumpReference
from engineering.fire.calculators import calculate_foam_system, calculate_hazen_williams
from engineering.fire.enums import FoamMixtureBasis, HWApplicability
from engineering.fire.models import FoamSystemInput, HazenWilliamsInput
from engineering.assumptions import EXCEL_ASSUMPTIONS, LOSS_EXCEL, CalculationAssumptions
from engineering.head_loss.calculator import DischargeHeadLossCalculator
from engineering.head_loss.friction_factor import turbulent_friction_factor
from engineering.head_loss.models import DischargeHeadLossInput
from engineering.head_loss.pressure import pressure_equivalent_bar
from engineering.pipe_design.calculator import PipeDesignCalculator
from engineering.pipe_design.models import PipeDiameterInput, WallThicknessInput
from engineering.pipe_design.selection import actual_velocity
from engineering.suction_npsh.calculator import SuctionNPSHCalculator
from engineering.suction_npsh.models import ENPYInput, SuctionNPSHInput
from engineering.transfer_pump.calculator import TransferPumpCalculator
from engineering.transfer_pump.capacity_basis import resolve_fuel_capacity
from engineering.transfer_pump.models import TransferPumpInput
from engineering.transfer_pump.v2_calculator import calculate_design
from engineering.transfer_pump.v2_models import CapacityStatus, TransferPumpDesignInput
from database.library_database import LibraryDatabase
from engineering import seawater_properties as sw
from repositories.material_repository import MaterialRepository
from services.material_service import MaterialService
from engineering.units import convert_flow_rate, convert_kinematic_viscosity, convert_length, convert_pressure
from engineering.validation import ValidationError, ValidationIssue
from engineering.warning_rules import evaluate_npsh, evaluate_velocity

G = 9.80665
# Exact SI constants of the two loss equations written with Q in m³/h and D in mm:
#   h_pipe = 8 f L Q² / (π² g D⁵)  ->  8 / (π² g 3600²) x 1e15 = 6.3777e6
#   h_local = 8 K Q² / (π² g D⁴)   ->  8 / (π² g 3600²) x 1e12 = 6377.7
SI_PIPE_COEFFICIENT = 8 / (math.pi ** 2 * G * 3600 ** 2) * 1e15
SI_LOCAL_COEFFICIENT = 8 / (math.pi ** 2 * G * 3600 ** 2) * 1e12
YSH_OVER_SI = 6.4e6 / SI_PIPE_COEFFICIENT  # 1.0034955
# The workbook's rounded coefficients with the standard g: what the program used before the project assumptions existed.
WORKBOOK = CalculationAssumptions(gravity_m_s2=G, loss_method=LOSS_EXCEL)


def colebrook_reference(reynolds: float, relative_roughness: float) -> float:
    """Colebrook-White by bisection of 1/sqrt(f) + 2 log10(e/3.7D + 2.51/(Re sqrt(f))) = 0."""
    def residual(f: float) -> float:
        return 1 / math.sqrt(f) + 2 * math.log10(relative_roughness / 3.7 + 2.51 / (reynolds * math.sqrt(f)))
    low, high = 1e-4, 1.0
    assert residual(low) * residual(high) < 0
    for _ in range(200):
        middle = (low + high) / 2
        low, high = (low, middle) if residual(low) * residual(middle) <= 0 else (middle, high)
    return (low + high) / 2


def si_velocity(flow_m3h: float, diameter_mm: float) -> float:
    return flow_m3h / 3600 / (math.pi * (diameter_mm / 1000) ** 2 / 4)


def hydraulic(diameter=100.0, flow=36.0, nu=1e-6, length=50.0, roughness=0.045, head=0.0, items=(), assumptions=WORKBOOK):
    """The workbook method by default (the 0.35 % ratio below is its signature); pass ``DEFAULT_ASSUMPTIONS`` for exact SI."""
    return DischargeHeadLossCalculator().calculate(
        DischargeHeadLossInput(diameter, flow, nu, length, roughness, head, list(items)), assumptions=assumptions)


def for_reynolds(reynolds: float, relative_roughness: float = 0.0, diameter=100.0, flow=36.0):
    """A hydraulic case whose Reynolds number and e/D are exactly the requested ones."""
    nu = si_velocity(flow, diameter) * diameter / 1000 / reynolds
    return hydraulic(diameter, flow, nu, 50.0, relative_roughness * diameter)


# --------------------------------------------------------------------------------------------- friction factor

REYNOLDS_GRID = (2300, 2301, 3000, 4000, 5e3, 1e4, 3e4, 1e5, 3e5, 1e6, 1e7, 1e8, 1e9)
ROUGHNESS_GRID = (0, 1e-7, 1e-6, 1e-5, 1e-4, 5e-4, 1e-3, 5e-3, 1e-2, 5e-2, 0.1)


def test_colebrook_matches_an_independent_solver_over_the_whole_working_range() -> None:
    worst = 0.0
    for reynolds in REYNOLDS_GRID:
        for roughness in ROUGHNESS_GRID:
            program = turbulent_friction_factor(reynolds, roughness)  # must converge everywhere, never raise
            reference = colebrook_reference(reynolds, roughness)
            worst = max(worst, abs(program - reference) / reference)
    assert worst < 1e-9


@pytest.mark.parametrize("reynolds,roughness,published", [
    (1e5, 0.0, 0.0180),      # Moody chart, smooth pipe
    (1e5, 1e-3, 0.0222),
    (1e6, 1e-3, 0.0199),
    (1e6, 1e-4, 0.0134),
])
def test_colebrook_reproduces_moody_chart_points(reynolds: float, roughness: float, published: float) -> None:
    assert turbulent_friction_factor(reynolds, roughness) == approx(published, abs=6e-5)


def test_colebrook_limits_are_the_smooth_and_the_fully_rough_pipe() -> None:
    # fully rough (von Kármán): 1/sqrt(f) = -2 log10(e/3.7D) when Re -> infinity
    rough = 1 / (-2 * math.log10(0.05 / 3.7)) ** 2
    assert turbulent_friction_factor(1e12, 0.05) == approx(rough, rel=2e-4)
    # smooth pipe stays close to the Blasius correlation (valid for 4e3 < Re < 1e5)
    assert turbulent_friction_factor(5e4, 0.0) == approx(0.316 / 5e4 ** 0.25, rel=0.03)


def test_friction_factor_falls_with_reynolds_and_rises_with_roughness() -> None:
    for roughness in (0, 1e-4, 1e-3, 1e-2):
        values = [turbulent_friction_factor(re, roughness) for re in (4e3, 1e4, 1e5, 1e6, 1e7, 1e8)]
        assert values == sorted(values, reverse=True)
    for reynolds in (1e4, 1e5, 1e7):
        values = [turbulent_friction_factor(reynolds, rr) for rr in ROUGHNESS_GRID]
        assert values == sorted(values)


# --------------------------------------------------------------------------------------------- flow regimes

def test_regime_boundaries_and_continuity_of_the_friction_factor() -> None:
    below = for_reynolds(2299.999)
    assert below.flow_regime == "Laminar" and below.friction_factor == approx(64 / 2299.999)
    at_start = for_reynolds(2300.0)
    assert at_start.flow_regime == "Transitional"
    assert at_start.friction_factor == approx(64 / 2300, rel=1e-9)   # the blend starts on the laminar curve
    middle = for_reynolds(3150.0, 1e-4)
    laminar, turbulent = 64 / 3150, colebrook_reference(3150, 1e-4)
    assert middle.friction_factor == approx(laminar + (turbulent - laminar) * 0.5, rel=1e-9)
    just_below = for_reynolds(3999.999, 1e-4)
    at_end = for_reynolds(4000.0, 1e-4)
    assert just_below.flow_regime == "Transitional" and at_end.flow_regime == "Turbulent"
    assert just_below.friction_factor == approx(at_end.friction_factor, rel=1e-6)  # no jump into turbulence
    assert at_end.friction_factor == approx(colebrook_reference(4000, 1e-4), rel=1e-9)


def test_transitional_flow_is_flagged_and_laminar_or_turbulent_flow_is_not() -> None:
    flagged = lambda r: ValidationIssue("transitional_flow_regime") in r.warnings  # noqa: E731
    assert flagged(for_reynolds(3000)) and not flagged(for_reynolds(1500)) and not flagged(for_reynolds(1e5))


def test_laminar_flow_follows_hagen_poiseuille() -> None:
    # 50 cSt fuel, DN50, 3 m³/h: laminar. Exact SI: h_f = 32 nu L v / (g D²)
    result = hydraulic(diameter=50, flow=3.0, nu=5e-5, length=40, roughness=0.045)
    velocity = si_velocity(3.0, 50)
    assert result.flow_regime == "Laminar" and result.reynolds_number < 2300
    exact = 32 * 5e-5 * 40 * velocity / (G * 0.05 ** 2)
    assert result.pipe_friction_loss_m == approx(exact * YSH_OVER_SI, rel=1e-9)


# --------------------------------------------------------------------------------------------- head loss vs. SI

CASES = [  # diameter mm, flow m³/h, nu m²/s, length m, roughness mm, K items
    (25, 2.0, 1e-6, 10, 0.045, ()),
    (50, 20.0, 1.2e-6, 35, 0.045, (LocalLossItem("a", 3, 0.5), LocalLossItem("b", 2, 1.5))),
    (100, 36.0, 1e-6, 50, 0.045, (LocalLossItem("c", 1, 10.0),)),
    (150, 300.0, 2.5e-6, 120, 0.1, (LocalLossItem("d", 4, 0.3),)),
    (254, 532.0, 1e-6, 343, 0.0457, (LocalLossItem("e", 1, 113.95),)),
    (400, 1200.0, 6e-6, 800, 0.15, ()),
    (600, 5000.0, 1e-6, 2000, 1.5, (LocalLossItem("f", 7, 0.9),)),
    (80, 0.5, 1e-6, 5, 0.0015, ()),   # polymer pipe, very slow flow
]


@pytest.mark.parametrize("diameter,flow,nu,length,roughness,items", CASES)
def test_every_stage_agrees_with_exact_si_darcy_weisbach(diameter, flow, nu, length, roughness, items) -> None:
    result = hydraulic(diameter, flow, nu, length, roughness, 0.0, items)
    velocity = si_velocity(flow, diameter)
    reynolds = velocity * diameter / 1000 / nu
    assert result.flow_velocity_m_s == approx(velocity, rel=1e-12)
    assert result.reynolds_number == approx(reynolds, rel=1e-12)
    assert result.relative_roughness == approx(roughness / diameter, rel=1e-12)
    if result.flow_regime == "Turbulent":
        assert result.friction_factor == approx(colebrook_reference(reynolds, roughness / diameter), rel=1e-9)
    si_pipe = result.friction_factor * (length / (diameter / 1000)) * velocity ** 2 / (2 * G)
    si_local = sum(i.quantity * i.k_coefficient for i in items) * velocity ** 2 / (2 * G)
    assert result.pipe_friction_loss_m == approx(si_pipe * YSH_OVER_SI, rel=1e-12)
    assert result.local_loss_m == approx(si_local * YSH_OVER_SI, rel=1e-12)
    assert 1.0030 < result.pipe_friction_loss_m / si_pipe < 1.0040 if si_pipe else True
    assert result.total_hydraulic_loss_m == approx(result.pipe_friction_loss_m + result.local_loss_m, rel=1e-14)
    assert result.metadata["audit"]["si_dynamic_pipe_m"] == approx(si_pipe, rel=1e-12)


def test_hand_worked_turbulent_case() -> None:
    # DN100 (Di 100 mm), 36 m³/h, nu = 1 cSt, 50 m, steel k = 0.045 mm
    #   V  = 0.01 m³/s / 0.00785398 m² = 1.2732395 m/s        Re = V D / nu = 127 323.95
    #   e/D = 4.5e-4 -> Colebrook f = 0.019501922             h_f = 6.4e6 f L Q² / D⁵ = 0.80878372 m
    result = hydraulic()
    assert result.flow_velocity_m_s == approx(1.27323954, rel=1e-8)
    assert result.reynolds_number == approx(127323.954, rel=1e-8)
    assert result.friction_factor == approx(0.0195019223, rel=1e-8)
    assert result.pipe_friction_loss_m == approx(0.808783721, rel=1e-8)
    assert result.friction_factor == approx(colebrook_reference(result.reynolds_number, 4.5e-4), rel=1e-9)


def test_validated_excel_case() -> None:
    # Recorded workbook case: D 254 mm, Q 532 m³/h, L 343 m, f 0.0153374, K 113.95 (see 05_CALCULATION_SPECIFICATION)
    d, q, length, f, k = 254, 532, 343, 0.0153374, 113.95
    assert 6400 * k * q ** 2 / d ** 4 == approx(49.588697543072, rel=1e-12)
    assert 6.4e6 * f * length * q ** 2 / d ** 5 == approx(9.013231371893, rel=1e-12)


def test_local_loss_sums_quantity_times_k_and_scales_with_flow_squared_and_d_to_the_fourth() -> None:
    items = (LocalLossItem("elbow", 3, 0.5), LocalLossItem("valve", 2, 1.5), LocalLossItem("unused", 0, 99.0))
    base = hydraulic(items=items)
    assert base.local_loss_coefficient_total == approx(3 * 0.5 + 2 * 1.5)
    assert base.local_loss_m == approx(4.5 * si_velocity(36, 100) ** 2 / (2 * G) * YSH_OVER_SI, rel=1e-12)
    assert hydraulic(flow=72.0, items=items).local_loss_m == approx(4 * base.local_loss_m, rel=1e-12)
    assert hydraulic(diameter=200.0, items=items).local_loss_m == approx(base.local_loss_m / 16, rel=1e-12)
    # local loss depends on neither viscosity, length nor roughness
    other = hydraulic(nu=7e-6, length=900, roughness=2.0, items=items)
    assert other.local_loss_m == approx(base.local_loss_m, rel=1e-12)
    assert hydraulic().local_loss_m == 0 and hydraulic().local_loss_coefficient_total == 0


def test_straight_pipe_loss_is_proportional_to_length_and_zero_for_zero_length() -> None:
    one, three = hydraulic(length=50), hydraulic(length=150)
    assert three.pipe_friction_loss_m == approx(3 * one.pipe_friction_loss_m, rel=1e-12)
    assert hydraulic(length=0).pipe_friction_loss_m == 0


def test_system_head_is_static_head_plus_losses_including_negative_static_head() -> None:
    items = (LocalLossItem("v", 2, 4.0),)
    for head in (-6.0, 0.0, 17.0, 120.0):
        result = hydraulic(head=head, items=items)
        assert result.system_head_m == approx(head + result.pipe_friction_loss_m + result.local_loss_m, rel=1e-14)


def test_realistic_random_inputs_always_give_finite_positive_results() -> None:
    rng = random.Random(243)
    for _ in range(1500):
        diameter = 10 ** rng.uniform(math.log10(10), math.log10(1500))
        flow = 10 ** rng.uniform(-1, 4.5)
        nu = 10 ** rng.uniform(-6.3, -3.3)            # water ... heavy fuel oil at low temperature
        result = hydraulic(diameter, flow, nu, rng.uniform(0, 3000), rng.uniform(0, 3.0), rng.uniform(-10, 100),
                           [LocalLossItem("x", rng.randint(0, 20), rng.uniform(0, 12))])
        values = (result.flow_velocity_m_s, result.reynolds_number, result.friction_factor,
                  result.pipe_friction_loss_m, result.local_loss_m, result.total_hydraulic_loss_m, result.system_head_m)
        assert all(math.isfinite(v) for v in values), (diameter, flow, nu)
        assert result.friction_factor > 0 and result.total_hydraulic_loss_m >= 0
        assert result.flow_regime in {"Laminar", "Transitional", "Turbulent"}


@pytest.mark.parametrize("field,value,issue", [
    ("inside_diameter_mm", 0, "greater_than_zero"), ("inside_diameter_mm", -5, "greater_than_zero"),
    ("flow_rate_m3h", 0, "greater_than_zero"), ("kinematic_viscosity_m2s", 0, "greater_than_zero"),
    ("pipe_length_m", -1, "zero_or_greater"), ("roughness_mm", -0.01, "zero_or_greater"),
    ("inside_diameter_mm", float("nan"), "valid_number"), ("flow_rate_m3h", float("inf"), "valid_number"),
    ("geodetic_head_m", float("nan"), "valid_number"), ("pipe_length_m", True, "valid_number"),
    ("roughness_mm", None, "valid_number"), ("kinematic_viscosity_m2s", "1e-6", "valid_number"),
])
def test_unusable_hydraulic_inputs_are_rejected_with_the_right_issue(field, value, issue) -> None:
    arguments = dict(inside_diameter_mm=100.0, flow_rate_m3h=36.0, kinematic_viscosity_m2s=1e-6, pipe_length_m=50.0,
                     roughness_mm=0.045, geodetic_head_m=0.0, local_loss_items=[])
    arguments[field] = value
    with pytest.raises(ValidationError) as error:
        DischargeHeadLossCalculator().calculate(DischargeHeadLossInput(**arguments))
    assert error.value.issue.code == issue


def test_zero_roughness_and_zero_length_are_valid() -> None:
    result = hydraulic(roughness=0.0, length=0.0)
    assert result.pipe_friction_loss_m == 0 and result.friction_factor == approx(colebrook_reference(result.reynolds_number, 0.0), rel=1e-9)


# --------------------------------------------------------------------------------------------- pressure equivalent

def test_pressure_equivalent_of_the_head_is_rho_g_h() -> None:
    # 850 kg/m³ fuel, Hs = 75.601928914965 m  ->  850 x 9.81 x 75.6019289 / 100 000 = 6.3040668 bar (workbook g = 9.81);
    # the project default is g = 9.80665
    assert pressure_equivalent_bar(850, 75.601928914965, EXCEL_ASSUMPTIONS) == approx(6.304066842574, rel=1e-12)
    assert pressure_equivalent_bar(1000, 10.0, EXCEL_ASSUMPTIONS) == approx(0.981, rel=1e-12)
    assert pressure_equivalent_bar(1000, 10.0) == approx(G * 10.0 * 1000 / 100_000, rel=1e-14)  # the default g
    assert pressure_equivalent_bar(850, 0.0) == 0
    for density, head in ((0, 10), (-5, 10), (float("nan"), 10), (850, float("inf"))):
        with pytest.raises(ValidationError):
            pressure_equivalent_bar(density, head)


# --------------------------------------------------------------------------------------------- suction / ENPY

def enpy(**changes):
    values = dict(suction_line_loss_m=0.8087837213999597, suction_pressure_pa=101325.0, vapour_pressure_pa=2339.0,
                  density_kg_m3=998.2, static_suction_height_m=2.0, npsh_required_m=None)
    values.update(changes)
    return SuctionNPSHCalculator().calculate_enpy(ENPYInput(**values))


def test_hand_worked_npsh_available() -> None:
    # Fresh water 20 °C, open tank at 1 atm, pump 2 m above the surface, 0.8088 m suction loss:
    #   PE/(rho g) = 101 325 / (998.2 x 9.80665) = 10.350906 m     Pb/(rho g) = 2 339 / 9 789.0 = 0.238942 m
    #   ENPY = 10.350906 - 0.238942 - 2 - 0.808784 = 7.303181 m
    result = enpy()
    assert result.suction_pressure_head_m == approx(10.350906159, rel=1e-9)
    assert result.vapour_pressure_head_m == approx(0.2389417173, rel=1e-9)
    assert result.enpym_available_m == approx(7.30318072, rel=1e-9)


def test_npsh_changes_one_to_one_with_each_term() -> None:
    base = enpy().enpym_available_m
    assert enpy(static_suction_height_m=-1.5).enpym_available_m == approx(base + 3.5)        # flooded suction adds head
    assert enpy(suction_line_loss_m=1.8087837213999597).enpym_available_m == approx(base - 1.0)
    extra_bar = 100000 / (998.2 * G)
    assert enpy(suction_pressure_pa=201325.0).enpym_available_m == approx(base + extra_bar)
    assert enpy(vapour_pressure_pa=102339.0).enpym_available_m == approx(base - extra_bar)
    assert enpy(density_kg_m3=1996.4).enpym_available_m == approx((101325 - 2339) / (1996.4 * G) - 2 - 0.8087837213999597)


def test_npsh_margin_and_warning_flags_at_the_boundaries() -> None:
    available = enpy().enpym_available_m
    assert enpy(npsh_required_m=available).npsh_margin_m == approx(0, abs=1e-12)
    assert enpy(npsh_required_m=available - 0.5).warnings == []
    below = enpy(npsh_required_m=available + 0.5)
    assert below.npsh_margin_m == approx(-0.5) and ValidationIssue("npsh_below_required") in below.warnings
    negative = enpy(static_suction_height_m=30.0)
    assert negative.enpym_available_m < 0 and ValidationIssue("negative_available_npsh") in negative.warnings
    assert enpy().npsh_margin_m is None


def test_the_warning_panel_requires_available_npsh_strictly_above_required() -> None:
    assert evaluate_npsh(5.0, None) == ()
    assert evaluate_npsh(5.01, 5.0) == ()
    assert [f.code for f in evaluate_npsh(5.0, 5.0)] == ["npsh.available_not_above_required"]   # equal is not enough
    assert [f.code for f in evaluate_npsh(4.0, 5.0)] == ["npsh.available_not_above_required"]


def test_combined_suction_calculation_equals_loss_plus_enpy_arithmetic() -> None:
    items = [LocalLossItem("strainer", 1, 3.0)]
    combined = SuctionNPSHCalculator().calculate(SuctionNPSHInput(
        100, 36, 1e-6, 12, 0.045, items, 101325.0, 2339.0, 998.2, 2.0, 4.0), assumptions=WORKBOOK)
    loss = hydraulic(length=12, items=items).total_hydraulic_loss_m
    assert combined.suction_line_loss_m == approx(loss, rel=1e-12)
    assert combined.enpym_available_m == approx((101325 - 2339) / (998.2 * G) - 2 - loss, rel=1e-12)
    assert combined.npsh_margin_m == approx(combined.enpym_available_m - 4.0)


@pytest.mark.parametrize("field,value", [("suction_pressure_pa", -1.0), ("vapour_pressure_pa", -1.0),
                                          ("density_kg_m3", 0.0), ("density_kg_m3", float("nan")),
                                          ("static_suction_height_m", float("inf"))])
def test_unusable_enpy_inputs_are_rejected(field, value) -> None:
    arguments = dict(inside_diameter_mm=100, flow_rate_m3h=36, kinematic_viscosity_m2s=1e-6, pipe_length_m=12,
                     roughness_mm=0.045, local_loss_items=[], suction_pressure_pa=101325.0, vapour_pressure_pa=2339.0,
                     density_kg_m3=998.2, static_suction_height_m=2.0)
    arguments[field] = value
    with pytest.raises(ValidationError):
        SuctionNPSHCalculator().calculate(SuctionNPSHInput(**arguments))


# --------------------------------------------------------------------------------------------- pipe diameter

def test_required_diameter_hand_case_and_round_trip_to_the_design_velocity() -> None:
    # Q = 100 m³/h = 0.0277778 m³/s, V = 2 m/s: D = sqrt(4 x 0.0277778 / (2 pi)) = 0.1329808 m
    result = PipeDesignCalculator().calculate_diameter(PipeDiameterInput(100, 2))
    assert result.diameter_mm == approx(132.98076013, rel=1e-9)
    assert actual_velocity(100, result.diameter_mm) == approx(2.0, rel=1e-12)


def test_required_diameter_scales_with_the_square_root_of_flow_and_inverse_square_root_of_velocity() -> None:
    calculator = PipeDesignCalculator()
    base = calculator.calculate_diameter(PipeDiameterInput(80, 2.5)).diameter_mm
    assert calculator.calculate_diameter(PipeDiameterInput(320, 2.5)).diameter_mm == approx(2 * base, rel=1e-12)
    assert calculator.calculate_diameter(PipeDiameterInput(80, 10.0)).diameter_mm == approx(base / 2, rel=1e-12)


def test_the_recommended_dn_is_the_smallest_one_that_is_large_enough() -> None:
    sizes = [PipeSize(f"DN{n}", od, 3.0, od - 6.0) for n, od in
             ((25, 33.7), (32, 42.4), (40, 48.3), (50, 60.3), (65, 76.1), (80, 88.9), (100, 114.3), (125, 139.7), (150, 168.3))]
    calculator = PipeDesignCalculator()
    rng = random.Random(7)
    for _ in range(200):
        flow, velocity = rng.uniform(1, 200), rng.uniform(0.8, 4.0)
        required = calculator.calculate_diameter(PipeDiameterInput(flow, velocity))
        chosen = calculator.recommend_dn(required, sizes)
        if chosen.recommended_dn is None:
            assert required.diameter_mm > max(s.inside_diameter_mm for s in sizes)
            continue
        assert chosen.recommended_inside_diameter_mm >= required.diameter_mm
        smaller = [s for s in sizes if s.inside_diameter_mm < chosen.recommended_inside_diameter_mm]
        assert all(s.inside_diameter_mm < required.diameter_mm for s in smaller)


@pytest.mark.parametrize("flow,velocity", [(0, 2), (-1, 2), (10, 0), (10, -1), (float("nan"), 2), (10, float("inf"))])
def test_unusable_diameter_inputs_are_rejected(flow, velocity) -> None:
    with pytest.raises(ValidationError):
        PipeDesignCalculator().calculate_diameter(PipeDiameterInput(flow, velocity))


# --------------------------------------------------------------------------------------------- wall thickness

def wall(**changes):
    values = dict(outside_diameter_mm=273.05, design_pressure_bar=16.0, yield_strength_mpa=190.0, safety_factor=1.8,
                  weld_factor=1.0, corrosion_allowance_mm=1.0)
    values.update(changes)
    return PipeDesignCalculator().calculate_wall_thickness(WallThicknessInput(**values))


def test_hand_worked_wall_thickness_matches_the_recorded_specification_case() -> None:
    # 273.05 mm, 16 bar, Rp0.2 190 MPa, safety 1.8, weld 1.0, corrosion 1.0 mm (05_CALCULATION_SPECIFICATION.md):
    #   sigma = 190 / 1.8 = 105.556 MPa    s0 = 273.05 x 16 / (20 x 105.556 x 1.0 + 16) = 2.0538654 mm    s = 3.0538654 mm
    result = wall()
    assert result.allowable_stress_mpa == approx(190 / 1.8, rel=1e-12)
    assert result.base_wall_thickness_mm == approx(2.0538654409, rel=1e-10)
    assert result.final_wall_thickness_mm == approx(3.0538654409, rel=1e-10)
    assert result.bend_allowance_mm == 0


def test_wall_thickness_inverts_back_to_the_design_pressure() -> None:
    # s0 = D p / (20 sigma v + p)  <=>  p = 20 sigma v s0 / (D - s0)   (independent algebraic inverse)
    for diameter, pressure, strength, safety, weld in ((60.3, 10, 235, 1.5, 1.0), (273.05, 16, 190, 1.8, 0.85),
                                                      (508, 25, 355, 1.6, 1.0), (21.3, 40, 160, 1.8, 0.7)):
        result = wall(outside_diameter_mm=diameter, design_pressure_bar=pressure, yield_strength_mpa=strength,
                      safety_factor=safety, weld_factor=weld, corrosion_allowance_mm=0.0)
        recovered = 20 * (strength / safety) * weld * result.base_wall_thickness_mm / (diameter - result.base_wall_thickness_mm)
        assert recovered == approx(pressure, rel=1e-12)


def test_bend_allowance_is_point_four_da_over_r_times_s0() -> None:
    plain = wall()
    bent = wall(bend_allowance_enabled=True, bend_radius_mm=3 * 273.05)       # R = 3 da -> b = 0.4 s0 / 3
    assert bent.bend_allowance_mm == approx(0.4 / 3 * plain.base_wall_thickness_mm, rel=1e-12)
    assert bent.final_wall_thickness_mm == approx(plain.final_wall_thickness_mm + bent.bend_allowance_mm, rel=1e-12)
    tight = wall(bend_allowance_enabled=True, bend_radius_mm=1.5 * 273.05)
    assert tight.bend_allowance_mm == approx(2 * bent.bend_allowance_mm, rel=1e-12)   # smaller radius, larger allowance


def test_wall_thickness_moves_in_the_physically_right_direction() -> None:
    base = wall().base_wall_thickness_mm
    assert wall(design_pressure_bar=20).base_wall_thickness_mm > base
    assert wall(outside_diameter_mm=323.9).base_wall_thickness_mm > base
    assert wall(yield_strength_mpa=355).base_wall_thickness_mm < base
    assert wall(safety_factor=2.4).base_wall_thickness_mm > base
    assert wall(weld_factor=0.7).base_wall_thickness_mm > base
    assert wall(corrosion_allowance_mm=3).final_wall_thickness_mm == approx(wall().final_wall_thickness_mm + 2)
    assert wall(corrosion_allowance_mm=3).base_wall_thickness_mm == base            # corrosion never feeds back into s0


@pytest.mark.parametrize("changes,issue", [
    ({"outside_diameter_mm": 0}, "greater_than_zero"), ({"design_pressure_bar": -1}, "greater_than_zero"),
    ({"yield_strength_mpa": None}, "required"), ({"yield_strength_mpa": 0}, "greater_than_zero"),
    ({"safety_factor": 0}, "greater_than_zero"), ({"weld_factor": 0}, "greater_than_zero"),
    ({"corrosion_allowance_mm": -0.1}, "zero_or_greater"), ({"design_pressure_bar": float("nan")}, "valid_number"),
    ({"bend_allowance_enabled": True, "bend_radius_mm": None}, "valid_number"),
    ({"bend_allowance_enabled": True, "bend_radius_mm": 0}, "greater_than_zero"),
])
def test_unusable_wall_inputs_are_rejected_with_the_right_issue(changes, issue) -> None:
    with pytest.raises(ValidationError) as error:
        wall(**changes)
    assert error.value.issue.code == issue


# --------------------------------------------------------------------------------------------- transfer pump

def references(points):
    return [PumpReference(f"ship{i}", fuel, pump) for i, (fuel, pump) in enumerate(points)]


def test_regression_hand_case() -> None:
    # (100, 20), (200, 30), (300, 40) lie on y = 0.1 x + 10; new ship 250 m³ -> 35 m³/h -> 250 / 35 = 7.142857 h
    result = TransferPumpCalculator().calculate(TransferPumpInput(250.0, references([(100, 20), (200, 30), (300, 40)])))
    assert result.regression_model.slope == approx(0.1) and result.regression_model.intercept == approx(10.0)
    assert result.regression_model.r_squared == approx(1.0)
    assert result.predicted_pump_capacity_m3h == approx(35.0)
    assert result.estimated_emptying_time_hours == approx(250 / 35)
    assert result.estimated_emptying_time_minutes == approx(250 / 35 * 60)
    assert result.warnings == []


def test_regression_matches_the_standard_library_on_random_reference_sets() -> None:
    rng = random.Random(12)
    for _ in range(100):
        count = rng.randint(2, 12)
        fuel = rng.sample(range(100, 5000, 10), count)
        points = [(x, 0.08 * x + 15 + rng.uniform(-8, 8)) for x in fuel]
        new = rng.uniform(min(fuel), max(fuel))
        result = TransferPumpCalculator().calculate(TransferPumpInput(new, references(points)))
        slope, intercept = statistics.linear_regression([p[0] for p in points], [p[1] for p in points])
        assert result.regression_model.slope == approx(slope, rel=1e-9)
        assert result.regression_model.intercept == approx(intercept, rel=1e-9, abs=1e-9)
        assert result.predicted_pump_capacity_m3h == approx(slope * new + intercept, rel=1e-9)
        if count > 2:
            correlation = statistics.correlation([p[0] for p in points], [p[1] for p in points])
            assert result.regression_model.r_squared == approx(correlation ** 2, rel=1e-9)
        assert result.estimated_emptying_time_hours == approx(new / result.predicted_pump_capacity_m3h, rel=1e-12)


def test_estimates_outside_the_reference_range_are_flagged() -> None:
    refs = references([(100, 20), (200, 30), (300, 40)])
    assert TransferPumpCalculator().calculate(TransferPumpInput(100.0, refs)).warnings == []        # edge is inside
    assert TransferPumpCalculator().calculate(TransferPumpInput(300.0, refs)).warnings == []
    assert ValidationIssue("estimate_extrapolation") in TransferPumpCalculator().calculate(TransferPumpInput(350.0, refs)).warnings


def test_unusable_regression_inputs_give_semantic_errors_not_numbers() -> None:
    calculator, refs = TransferPumpCalculator(), references([(100, 20), (200, 30)])
    assert calculator.calculate(TransferPumpInput(150.0, references([(100, 20)]))).predicted_pump_capacity_m3h is None
    assert calculator.calculate(TransferPumpInput(0.0, refs)).errors
    assert calculator.calculate(TransferPumpInput(float("nan"), refs)).errors
    assert calculator.calculate(TransferPumpInput(150.0, references([(100, 20), (100, 30)]))).errors     # same capacity twice
    falling = references([(100, 50), (200, 20)])                                                          # y = -0.3 x + 80
    assert calculator.calculate(TransferPumpInput(400.0, falling)).errors                                 # negative estimate


def design(volume, hours, selected=None):
    return TransferPumpDesignInput(transfer_volume_m3=volume, target_transfer_time_h=hours, selected_pump_capacity_m3_h=selected)


def test_design_sizing_required_flow_time_and_the_equal_capacity_boundary() -> None:
    required = calculate_design(design(240.0, 12.0)).required_capacity.used_value
    assert required == approx(20.0)
    assert calculate_design(design(240.0, 12.0)).status is CapacityStatus.NO_SELECTED_PUMP
    for selected, status in ((20.0, CapacityStatus.ADEQUATE), (25.0, CapacityStatus.ADEQUATE),
                             (19.999, CapacityStatus.PUMP_CAPACITY_BELOW_REQUIRED)):
        result = calculate_design(design(240.0, 12.0, selected))
        assert result.status is status and result.transfer_time_h == approx(240.0 / selected)


def test_mass_input_uses_the_d243_fuel_density_and_the_twelve_hour_average() -> None:
    mass = resolve_fuel_capacity("MASS", 830.0)                  # 830 t / 0.83 t/m³ = 1000 m³
    assert mass.volume_m3 == approx(1000.0) and mass.required_capacity_12h_m3h == approx(1000.0 / 12)
    assert resolve_fuel_capacity("VOLUME", 480.0).required_capacity_12h_m3h == approx(40.0)
    for bad in (0, -3, float("nan"), True):
        with pytest.raises(ValidationError):
            resolve_fuel_capacity("MASS", bad)


# --------------------------------------------------------------------------------------------- fire

def test_foam_system_balance() -> None:
    # 210 m² x 5 L/(min m²) = 1050 L/min solution; 3 % concentrate = 31.5 L/min, water 1018.5 L/min; 30 min -> 945 L
    result = calculate_foam_system(FoamSystemInput(
        protected_area_m2=210, application_density_lpm_m2=5, application_duration_min=30, foam_fraction=0.03,
        mixture_basis=FoamMixtureBasis.CONCENTRATE_VOLUME_PER_SOLUTION_VOLUME))
    assert (result.solution_flow_lpm, result.foam_concentrate_flow_lpm, result.water_flow_lpm,
            result.foam_concentrate_volume_l) == (approx(1050), approx(31.5), approx(1018.5), approx(945))
    assert result.foam_concentrate_flow_lpm + result.water_flow_lpm == approx(result.solution_flow_lpm, rel=1e-14)


def test_hazen_williams_agrees_with_the_si_form_of_the_equation() -> None:
    # SI form: h/L = 10.67 Q^1.852 / (C^1.852 d^4.87)  (Q m³/s, d m); p = rho g h. The program's L/min-mm-bar
    # equation with exponent 1.85 must stay within 0.5 % of it (1000 L/min, DN100, C = 120: 0.0055625 bar/m).
    for flow_lpm, diameter_mm, c in ((1000, 100, 120), (2000, 105, 120), (600, 55.501, 100), (3500, 150, 140)):
        result = calculate_hazen_williams(HazenWilliamsInput(
            flow_lpm=flow_lpm, inside_diameter_mm=diameter_mm, pipe_length_m=100, hazen_williams_c=c,
            applicability=HWApplicability.WATER_ONLY))
        q = flow_lpm / 60000
        si_head_per_m = 10.67 * q ** 1.852 / (c ** 1.852 * (diameter_mm / 1000) ** 4.87)
        si_bar_per_m = 1000 * G * si_head_per_m / 1e5
        assert result.pressure_loss_per_m_bar == approx(si_bar_per_m, rel=0.005)
        assert result.total_pressure_loss_bar == approx(100 * result.pressure_loss_per_m_bar, rel=1e-12)
    assert calculate_hazen_williams(HazenWilliamsInput(
        flow_lpm=1000, inside_diameter_mm=100, pipe_length_m=1, hazen_williams_c=120,
        applicability=HWApplicability.WATER_ONLY)).pressure_loss_per_m_bar == approx(0.0055625005825, rel=1e-9)


def test_hazen_williams_loss_grows_with_flow_and_falls_with_diameter_and_c() -> None:
    def per_m(**changes):
        values = dict(flow_lpm=1000, inside_diameter_mm=100, pipe_length_m=10, hazen_williams_c=120,
                      applicability=HWApplicability.WATER_ONLY) | changes
        return calculate_hazen_williams(HazenWilliamsInput(**values)).pressure_loss_per_m_bar
    base = per_m()
    assert per_m(flow_lpm=2000) == approx(base * 2 ** 1.85, rel=1e-12)
    assert per_m(inside_diameter_mm=200) == approx(base / 2 ** 4.87, rel=1e-12)
    assert per_m(hazen_williams_c=60) == approx(base * 2 ** 1.85, rel=1e-12)


# --------------------------------------------------------------------------------------------- unit conversions

def test_unit_conversions_follow_their_exact_definitions() -> None:
    assert convert_pressure(1, "bar", "Pa") == 100000 and convert_pressure(250, "kPa", "bar") == approx(2.5)
    assert convert_pressure(1, "MPa", "bar") == approx(10) and convert_pressure(1, "N/mm2", "MPa") == approx(1)
    assert convert_length(250, "mm", "m") == approx(0.25) and convert_length(1.2, "m", "mm") == approx(1200)
    assert convert_flow_rate(3600, "m3/h", "m3/s") == approx(1) and convert_flow_rate(0.01, "m³/s", "m³/h") == approx(36)
    assert convert_kinematic_viscosity(1, "cSt", "m2/s") == approx(1e-6) and convert_kinematic_viscosity(5e-5, "m²/s", "cSt") == approx(50)


def test_unit_conversions_round_trip_and_reject_unknown_units() -> None:
    rng = random.Random(3)
    for convert, units in ((convert_pressure, ("Pa", "kPa", "MPa", "bar")), (convert_length, ("mm", "m")),
                           (convert_flow_rate, ("m³/h", "m³/s")), (convert_kinematic_viscosity, ("cSt", "m²/s"))):
        for _ in range(50):
            value, a, b = rng.uniform(1e-3, 1e6), rng.choice(units), rng.choice(units)
            assert convert(convert(value, a, b), b, a) == approx(value, rel=1e-12)
    for bad in (("psi", "bar"), ("bar", "mm"), ("", "bar")):
        with pytest.raises(Exception):
            convert_pressure(1, *bad)
    for bad in (float("nan"), float("inf"), "abc", None):
        with pytest.raises(Exception):
            convert_pressure(bad, "bar", "Pa")


# --------------------------------------------------------------------------------------------- warning thresholds

def test_velocity_thresholds_are_inclusive_at_both_bounds() -> None:
    from engineering.warning_rules import VELOCITY_RULES
    rules = [r for r in VELOCITY_RULES if r.lower_bound is not None and r.upper_bound is not None]
    assert rules, "the Everllence velocity rules must be present"
    for rule in rules:
        inside = (rule.lower_bound + rule.upper_bound) / 2
        assert evaluate_velocity(rule.system, rule.line_role, rule.lower_bound) == ()
        assert evaluate_velocity(rule.system, rule.line_role, rule.upper_bound) == ()
        assert evaluate_velocity(rule.system, rule.line_role, inside) == ()
        assert evaluate_velocity(rule.system, rule.line_role, rule.upper_bound * 1.001)
        assert evaluate_velocity(rule.system, rule.line_role, rule.lower_bound * 0.999)


# --------------------------------------------------------------------------------------------- data feeding the formulas

def test_factory_materials_carry_the_textbook_roughness_and_strength(tmp_path) -> None:
    """Roughness e and Rp0.2 are inputs of every hydraulic and wall calculation: a wrong value is a wrong result."""
    database = LibraryDatabase(tmp_path / "libraries.db")
    database.initialize()
    found = {m.name: m for m in MaterialService(MaterialRepository(database)).get_all_materials()}
    roughness_mm = {  # commercial steel 0.045 (Moody/Crane); drawn tubing 0.0015; stainless 0.015; HI Table 3.A.1 for the rest
        "P235TR2": 0.045, "ST37": 0.045, "ST52": 0.045, "AISI 304L": 0.015, "AISI 316": 0.015, "AISI 316L": 0.015,
        "Copper": 0.0015, "Aluminium Brass": 0.0015, "PVC": 0.00152, "HDPE": 0.00152, "GRE": 0.005,
        "Galvanized Steel": 0.15, "Cast Iron": 0.122,
    }
    assert set(roughness_mm) <= set(found)
    for name, expected in roughness_mm.items():
        assert found[name].roughness_mm == approx(expected, rel=1e-9), name
    strength_mpa = {  # EN 10216-1 (P235TR2 ReH 235), EN 10025 (S235 / S355), EN 10216-5 (1.4307 180, 1.4401 205, 1.4404 190)
        "P235TR2": 235.0, "ST37": 235.0, "ST52": 355.0, "AISI 304L": 180.0, "AISI 316": 205.0, "AISI 316L": 190.0,
    }
    for name, expected in strength_mpa.items():
        assert found[name].yield_strength_mpa == approx(expected, rel=1e-9), name
    for name in ("Copper", "Aluminium Brass", "PVC", "HDPE", "GRE", "Galvanized Steel", "Cast Iron"):
        assert found[name].yield_strength_mpa is None, name      # hydraulic reference materials never feed the wall formula
    assert all(0 < m.roughness_mm < 0.5 for m in found.values() if m.roughness_mm is not None)


def test_water_and_seawater_correlations_stay_on_the_published_values() -> None:
    # fresh water: CRC / IAPWS  998.21 kg/m³ and 1.002 mPa·s at 20 °C, 997.05 and 0.890 at 25 °C, 999.97 at 4 °C
    assert sw.density_kg_m3(20, 0) == approx(998.21, rel=3e-4)
    assert sw.density_kg_m3(25, 0) == approx(997.05, rel=3e-4)
    assert sw.density_kg_m3(4, 0) == approx(999.97, rel=3e-4)
    assert sw.dynamic_viscosity_pa_s(20, 0) * 1e3 == approx(1.002, rel=5e-3)
    assert sw.dynamic_viscosity_pa_s(25, 0) * 1e3 == approx(0.890, rel=5e-3)
    assert sw.kinematic_viscosity_cst(20, 0) == approx(1.004, rel=5e-3)
    # seawater 35 g/kg at 20 °C (Sharqawy, Lienhard and Zubair 2010 tables): about 1024.8 kg/m³, 1.08 mPa·s
    assert sw.density_kg_m3(20, 35) == approx(1024.8, rel=5e-4)
    assert sw.dynamic_viscosity_pa_s(20, 35) * 1e3 == approx(1.08, rel=1e-2)
    # salt raises density and viscosity; warming lowers both
    assert sw.density_kg_m3(20, 35) > sw.density_kg_m3(20, 0)
    assert sw.dynamic_viscosity_pa_s(20, 35) > sw.dynamic_viscosity_pa_s(20, 0)
    assert sw.dynamic_viscosity_pa_s(30, 35) < sw.dynamic_viscosity_pa_s(10, 35)


# ------------------------------------------------------------------------------------------ the default is exact SI

@pytest.mark.parametrize("diameter,flow,nu,length,roughness,items", CASES)
def test_the_default_assumptions_give_exactly_the_si_darcy_weisbach_losses(diameter, flow, nu, length, roughness, items) -> None:
    from engineering.assumptions import DEFAULT_ASSUMPTIONS
    result = hydraulic(diameter, flow, nu, length, roughness, 0.0, items, DEFAULT_ASSUMPTIONS)
    velocity = si_velocity(flow, diameter)
    assert result.pipe_friction_loss_m == approx(result.friction_factor * (length / (diameter / 1000)) * velocity ** 2 / (2 * G), rel=1e-12)
    assert result.local_loss_m == approx(sum(i.quantity * i.k_coefficient for i in items) * velocity ** 2 / (2 * G), rel=1e-12)
