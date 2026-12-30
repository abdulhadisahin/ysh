"""The main results of the four tabs stand out (user request of 30.12.2026): yellow boxes, and a red one for a bad ENPY."""
from __future__ import annotations

import pytest

from engineering.suction_npsh.calculator import SuctionNPSHCalculator
from engineering.suction_npsh.models import ENPYInput
from ui.example_project import ExampleProject

from .test_fire_phase5cd_navigation import application, shell  # noqa: F401


@pytest.fixture
def window(shell):  # noqa: F811
    report = ExampleProject(shell).build()
    assert report.complete, report.failed
    shell._root.update()
    return shell


def surface(metric) -> str:
    return str(metric.cget("style"))


def test_main_results_are_highlighted_and_supporting_values_are_not(window) -> None:
    transfer = window._pages["transfer_pump"]
    transfer._choose_calculation_mode(1)
    transfer._capacity.set("480")
    transfer._calculate()
    discharge, suction, pipe = (window._pages[key] for key in ("discharge_head_loss", "suction_npsh", "pipe_design"))
    assert surface(transfer._pump_result_metric) == surface(transfer._required_12h_metric) == "TransferResultMetric.TFrame"
    assert surface(discharge._system_metric) == surface(discharge._total_loss_metric) == "DischargeResultMetric.TFrame"
    assert surface(discharge._pressure_panel.metric) == "DischargeResultMetric.TFrame"
    assert surface(suction._enpy_metric) == surface(suction._suction_metric) == "SuctionResultMetric.TFrame"
    assert {surface(box) for box in (pipe._diameter_key, pipe._wall_key, pipe._standard_wall_key)} == {"PipeResultMetric.TFrame"}
    for metric in (transfer._emptying_result_metric, transfer._r_squared_metric, transfer._discharge_115.flow_metric):
        assert surface(metric) == "TransferSecondaryMetric.TFrame"  # the 115 % scenario is only extra information


def test_enpy_turns_red_when_it_is_not_enough_and_back(window) -> None:
    page = window._pages["suction_npsh"]
    window._page_host.select(window._page_host._page_keys["suction_npsh"])
    height = page._fields["height"].get()
    page._fields["height"].set("40")
    page._calculate_all()
    assert page._last_enpy.enpym_available_m < 0 and surface(page._enpy_metric) == "KeyErrorResultMetric.TFrame"
    page._fields["height"].set(height)
    page._calculate_all()
    assert page._last_enpy.enpym_available_m > 0 and surface(page._enpy_metric) == "SuctionResultMetric.TFrame"
    page._fields["required"].set("99")
    page._calculate_all()
    assert surface(page._enpy_metric) == "KeyErrorResultMetric.TFrame"  # below the required ENPY


def test_a_box_as_wide_as_its_text_keeps_the_label_on_one_line(window) -> None:
    window._page_host.select(window._page_host._page_keys["transfer_pump"])
    window._root.update()
    metric = window._pages["transfer_pump"]._discharge_115.time_metric
    assert int(str(metric._label.cget("wraplength"))) >= 320


def test_calculator_warnings_decide_the_colour() -> None:
    result = SuctionNPSHCalculator().calculate_enpy(ENPYInput(18.74, 101300.0, 100.0, 830.0, 4.0))
    assert [item.code for item in result.warnings] == ["negative_available_npsh"]
