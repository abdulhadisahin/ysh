"""Reports built from all five frozen calculation variants carry the frozen evidence (Word output)."""
from dataclasses import replace
from pathlib import Path
import json
import sys
from uuid import UUID

import pytest

from engineering.module_registry import ModuleCode
from engineering.pipe_design.transfer import PipeInputState
from engineering.pipe_design.v2_calculator import PipeDesignV2Calculator
from engineering.snapshots.builders import build_snapshot, build_pipe_v2_snapshot
from engineering.snapshots.models import CalculationSnapshot
from engineering.system_context import ContextReference, SystemContext
from engineering.transfer_pump.v2_models import TransferPumpDesignInput, TransferPumpEmpiricalInput
from reporting.models import adapt_snapshot
from reporting.word_presentation import ReportLanguage
from .report_text import word_text
from services.discharge_head_loss_service import DischargeHeadLossService
from services.suction_npsh_service import SuctionNPSHService
from .test_pipe_design_v2 import request, candidate
from .test_engineering_library_phase13 import library
from .test_discharge_v2_phase8 import inputs
from .test_suction_v2_phase9 import suction_input, enpy_input
from .test_transfer_pump_v2_phase10 import service


def representative_snapshots() -> tuple[CalculationSnapshot, ...]:
    """Use synthetic engineering fixtures and named frozen Turkish context."""
    context = SystemContext(system=ContextReference(id=UUID(int=1), code='TEST', name_tr='Örnek Çalışma ŞĞİıçöü'),
                            fluid=ContextReference(id=UUID(int=2), code='TEST', name_tr='Deneme akışkanı'))
    used = request(bend_allowance_enabled=False)
    pipe = PipeDesignV2Calculator().calculate(used, [candidate(od=110, wall=4, inside=101)])
    linked = PipeInputState().link_to(pipe)
    transfer = service()
    return (build_pipe_v2_snapshot(pipe, used, context=context),) + tuple(
        build_snapshot(module, stage, result, context=context)
        for module, stage, result in (
            (ModuleCode.TRANSFER_PUMP, 'design', transfer.calculate_v2(TransferPumpDesignInput(
                transfer_volume_m3=120.123456789, target_transfer_time_h=3, selected_pump_capacity_m3_h=45))),
            (ModuleCode.TRANSFER_PUMP, 'empirical', transfer.calculate_v2(TransferPumpEmpiricalInput(source_capacity=250))),
            (ModuleCode.DISCHARGE, 'hydraulics', DischargeHeadLossService(object()).calculate_v2(inputs(linked))),
            (ModuleCode.SUCTION_NPSH, 'enpy', SuctionNPSHService(object()).calculate_v2(suction_input(linked), enpy_input()))))


@pytest.fixture(scope='module')
def snapshots():
    return representative_snapshots()


@pytest.mark.parametrize('index', range(5))
def test_report_text_and_fidelity(snapshots, index):
    snapshot = snapshots[index]
    before = snapshot.to_json()
    report = adapt_snapshot(snapshot)
    text = word_text(report)
    assert report.module.upper() in text or report.module in text
    assert 'Örnek Çalışma ŞĞİıçöü' in text and 'None' not in text
    assert 'C:\\' not in text and '.venv' not in text
    assert [r.value for r in report.results] == [s.result_value for s in report.formulas]
    assert snapshot.to_json() == before
    assert json.loads(report.to_json())['results'][0]['value'] == report.results[0].value
    for result in report.results:
        assert ReportLanguage(report.language).number(result.value) in text
    if index == 0:
        assert 'Bükme yok' in text and ReportLanguage('tr').status(snapshot.evidence['facts']['selection']['status']) in text
    if index == 2:
        assert 'Ampirik referans gemi tahmini' in text
    if index in (3, 4):
        assert 'Bağlı' in text and 'Kaynak boru revizyonu' in text


def test_frozen_copy_and_library_project_mutation_isolation(snapshots, monkeypatch):
    snapshot = snapshots[0]
    report = adapt_snapshot(snapshot)
    expected = word_text(report)
    detached = snapshot.evidence
    detached['context']['system']['name_tr'] = 'Changed live project'
    detached['facts'].clear()
    def forbidden(*args, **kwargs):
        pytest.fail('Report generation called a live calculator or repository')
    from repositories.material_repository import MaterialRepository
    monkeypatch.setattr(MaterialRepository, 'get_all', forbidden, raising=False)
    monkeypatch.setattr(PipeDesignV2Calculator, 'calculate', forbidden)
    assert adapt_snapshot(CalculationSnapshot.from_payload(snapshot.to_payload())) == report
    assert word_text(adapt_snapshot(snapshot)) == expected


def test_persisted_report_survives_actual_library_and_project_changes(project_database, library):
    """Live SQLite source/material/project edits cannot replace frozen report evidence."""
    from services.snapshot_history_service import SnapshotHistoryService
    from repositories.calculation_repository import CalculationRepository
    from repositories.project_repository import ProjectRepository
    from services.project_service import ProjectService
    from engineering.provenance import EngineeringValue, OverridePolicy
    from engineering.pipe_design.v2_models import PipeProvenance
    lib, rows = library
    projects = ProjectService(ProjectRepository(project_database))
    project = projects.create_project('Original project')
    src = rows['sources'].reference
    velocity = EngineeringValue(used_value=2, recommended_value=1.5, unit='m/s', source=src,
        symbol='V', override_policy=OverridePolicy.SUGGESTED, override_reason='Frozen override reason')
    used = request(provenance=PipeProvenance(design_velocity=velocity))
    result = PipeDesignV2Calculator().calculate(used, [candidate(dimension_source=src)])
    context = SystemContext(system=ContextReference(id=UUID(int=1), code='TEST', name_tr='Frozen system'))
    snapshot = build_pipe_v2_snapshot(result, used, context=context, project_id=project.id)
    history = SnapshotHistoryService(CalculationRepository(project_database)); history.append(snapshot)
    expected = word_text(adapt_snapshot(snapshot))
    values = lib.form_values('sources', rows['sources'])
    values.update(document='Changed source', revision='NEW', source_organization='Changed organization')
    lib.save('sources', values, rows['sources'].id)
    values = lib.form_values('materials', rows['materials']); values['roughness_mm'] = 999
    lib.save('materials', values, rows['materials'].id)
    project.name = 'Changed live project'; projects.update_project(project)
    historical = history.list(project.id)[0]
    assert word_text(adapt_snapshot(historical)) == expected
    text = expected
    words = ReportLanguage('tr')
    assert 'Frozen override reason' in text and words.number(1.5) in text and words.number(2) in text
    assert words.status('USER_SUPPLIED') in text and 'Changed source' not in text
    assert 'Frozen system' in text and 'Changed live project' not in text


def test_long_provenance_splits_and_local_paths_are_redacted(snapshots):
    from reporting.models import ReportSource
    report = adapt_snapshot(snapshots[1])
    long = replace(report, sources=(ReportSource((('Notlar', 'Uzun kaynak açıklaması ' * 1000),
                                                  ('Dosya', r'C:\PrivateUser\secret.db'))),))
    text = word_text(long)
    assert 'Uzun kaynak açıklaması' in text
    assert 'PrivateUser' not in text and 'secret.db' not in text


