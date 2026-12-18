"""A calculation that has no flow velocity (wall thickness, pump design) must not become "engineering context changed" just because
velocity rules exist for its module: it never evaluated one. Found by the save / open audit, where a project that was opened
unchanged showed "yeniden hesaplayın" on Pipe Design and Transfer Pump. No window needed."""
from __future__ import annotations

import json
from types import SimpleNamespace as NS

import pytest

import importlib

from ui.engineering_context_controller import EngineeringContextController, snapshot_velocity

controller_module = importlib.import_module(EngineeringContextController.__module__)

RULE = NS(code="D243_FUEL_VELOCITY", parameter="flow_velocity")


def snapshot(code: str, *, velocity: float | None, rules: list[dict], symbol_on_result: bool = False):
    basis = json.dumps({"rules": rules})
    if velocity is None:
        step = NS(engineering_basis_json=basis, variables=[], result_symbol="s0", result_value=3.1)
    elif symbol_on_result:
        step = NS(engineering_basis_json=basis, variables=[], result_symbol="V", result_value=velocity)
    else:
        step = NS(engineering_basis_json=basis, variables=[NS(symbol="V", value=velocity)], result_symbol="s0", result_value=0)
    return NS(module_code=NS(value=code), formula_steps=[step], evidence={})


@pytest.fixture
def controller(monkeypatch) -> EngineeringContextController:
    monkeypatch.setattr(controller_module, "record_payload", lambda record: {"code": record.code, "parameter": record.parameter})
    instance = EngineeringContextController.__new__(EngineeringContextController)
    instance.family = lambda: "fuel"
    instance.context_for = lambda _module: object()
    instance.catalog = NS(matching_rules=lambda _context, _family, _module: [RULE])
    return instance


def test_the_velocity_of_a_frozen_calculation_is_read_where_each_module_keeps_it() -> None:
    assert snapshot_velocity(snapshot("pipe_design", velocity=1.5, rules=[])) == 1.5
    assert snapshot_velocity(snapshot("discharge_head_loss", velocity=2.5, rules=[], symbol_on_result=True)) == 2.5
    assert snapshot_velocity(snapshot("pipe_design", velocity=None, rules=[])) is None
    assert snapshot_velocity(snapshot("transfer_pump", velocity=None, rules=[])) is None


def test_rules_that_were_never_applied_do_not_make_a_calculation_changed(controller) -> None:
    wall = snapshot("pipe_design", velocity=None, rules=[])
    assert controller.rules_changed(wall, "pipe_design") is False
    assert controller.rules_changed(snapshot("transfer_pump", velocity=None, rules=[]), "transfer_pump") is False


def test_a_calculation_with_a_velocity_still_notices_a_changed_rule_set(controller) -> None:
    frozen = [{"code": "D243_FUEL_VELOCITY", "parameter": "flow_velocity", "observed_value": 1.5, "status": "OK"}]
    assert controller.rules_changed(snapshot("pipe_design", velocity=1.5, rules=frozen), "pipe_design") is False
    assert controller.rules_changed(snapshot("pipe_design", velocity=1.5, rules=[]), "pipe_design") is True   # a rule was added since
    other = [{"code": "OLDER_RULE", "parameter": "flow_velocity", "observed_value": 1.5, "status": "OK"}]
    assert controller.rules_changed(snapshot("pipe_design", velocity=1.5, rules=other), "pipe_design") is True


def test_nothing_is_changed_without_a_family_or_a_calculation(controller) -> None:
    controller.family = lambda: None
    assert controller.rules_changed(snapshot("pipe_design", velocity=1.5, rules=[]), "pipe_design") is False
    controller.family = lambda: "fuel"
    assert controller.rules_changed(None, "pipe_design") is False
