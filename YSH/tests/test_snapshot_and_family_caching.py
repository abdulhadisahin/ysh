"""Calculation snapshots decode their frozen steps once; the project family is read from the database once."""
from __future__ import annotations

from uuid import uuid4

from engineering.formula.models import FormulaStep
from engineering.snapshots import models as snapshot_models
from engineering.snapshots import serialization
from engineering.snapshots.models import _decoded_evidence
from .test_calculation_snapshots_phase14 import discharge_snapshot
from .test_project_persistence_workflow import _service


def test_type_hints_and_field_names_are_resolved_once_per_class(monkeypatch) -> None:
    snapshot, _result = discharge_snapshot()
    item = snapshot.evidence['steps'][0]
    serialization._type_hints.cache_clear()
    serialization._field_names.cache_clear()
    calls: list[object] = []
    real = serialization.get_type_hints
    monkeypatch.setattr(serialization, 'get_type_hints', lambda target: calls.append(target) or real(target))
    first = serialization.decode(FormulaStep, item)
    resolved_by_first = len(calls)
    assert resolved_by_first >= 1
    assert serialization.decode(FormulaStep, item) == first
    assert len(calls) == resolved_by_first  # a second decode resolves nothing again


def test_formula_steps_and_context_are_decoded_once_per_snapshot() -> None:
    snapshot, _result = discharge_snapshot()
    _decoded_evidence.cache_clear()
    steps = snapshot.formula_steps
    assert steps and all(isinstance(step, FormulaStep) for step in steps)
    assert snapshot.formula_steps is steps  # the same stored tuple, not decoded again
    context = snapshot.context
    assert snapshot.context is context
    info = _decoded_evidence.cache_info()
    assert info.misses == 1 and info.hits >= 2
    assert [step.step_id for step in steps] == [item['step_id'] for item in snapshot.evidence['steps']]
    assert snapshot_models._decoded_evidence is _decoded_evidence


class CountingStates:
    """The real repository, counting how often the stored state is read."""

    def __init__(self, inner) -> None:
        self.inner, self.reads = inner, 0

    def get(self, project_id):
        self.reads += 1
        return self.inner.get(project_id)

    def save(self, project_id, state) -> None:
        self.inner.save(project_id, state)

    def __getattr__(self, name):
        return getattr(self.inner, name)


def test_the_active_projects_family_is_read_from_the_database_once(tmp_path) -> None:
    service = _service(tmp_path)
    project = service.create_project('Family ' + str(uuid4()), system_family='fire')
    service._states = CountingStates(service._states)
    assert [service.active_system_family for _ in range(20)] == ['fire'] * 20
    assert service._states.reads <= 1  # created in this service: remembered; at most one read otherwise
    service.close()
    assert service.active_system_family is None
    reopened, state = service.open(project.id)
    reads = service._states.reads
    assert [service.active_system_family for _ in range(20)] == ['fire'] * 20
    assert service._states.reads == reads  # opening already read it
    state['pipe_design'] = {'fields': {'q': '25'}}
    service.save(state)
    assert service.active_system_family == 'fire'
    assert reopened.id == project.id


def test_deleting_a_project_forgets_its_family(tmp_path) -> None:
    service = _service(tmp_path)
    project = service.create_project('Gone ' + str(uuid4()), system_family='fire')
    assert project.id in service._families
    service.delete(project.id)
    assert project.id not in service._families and service.active_system_family is None
