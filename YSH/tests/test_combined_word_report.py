"""One Word report for the four calculation tabs: stage order, gaps for stale or missing stages, and the main-window wiring."""
from __future__ import annotations

import zipfile
from datetime import datetime
from io import BytesIO
from types import SimpleNamespace

import pytest
from docx import Document

from engineering.module_registry import ModuleCode
from engineering.snapshots.builders import build_snapshot
from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from i18n.translator import Translator
from reporting.models import adapt_snapshot
from reporting.word_export import default_combined_filename, export_combined_word
from reporting.word_renderer import CombinedStage, render_combined_word, render_word
from services.discharge_head_loss_service import DischargeHeadLossService
from services.suction_npsh_service import SuctionNPSHService
from ui.main_window import COMBINED_WORD_STAGES, MainWindow
from engineering.transfer_pump.v2_models import TransferPumpDesignInput, TransferPumpEmpiricalInput
from .test_discharge_v2_phase8 import inputs
from .test_report_row_cleanup import wall_report
from .test_suction_v2_phase9 import enpy_input, suction_input
from .test_system_context_phase12 import context
from .test_transfer_pump_v2_phase10 import service as transfer_service


def frozen_snapshots() -> dict:
    """A real frozen snapshot for every stage of the four tabs (no tab is calculated twice)."""
    discharge = DischargeHeadLossService(object()).calculate_v2(inputs(None))
    suction = SuctionNPSHService(object())
    snapshots = {
        ('discharge_head_loss', 'hydraulics'): build_snapshot(ModuleCode.DISCHARGE, 'hydraulics', discharge, context=context()),
        ('suction_npsh', 'hydraulics'): build_snapshot(ModuleCode.SUCTION_NPSH, 'hydraulics', suction.calculate_suction_loss_v2(suction_input()), context=context()),
        ('suction_npsh', 'enpy'): build_snapshot(ModuleCode.SUCTION_NPSH, 'enpy', suction.calculate_v2(suction_input(), enpy_input(npsh_required_m=3)), context=context()),
        ('transfer_pump', 'design'): build_snapshot(ModuleCode.TRANSFER_PUMP, 'design', transfer_service().calculate_v2(TransferPumpDesignInput(transfer_volume_m3=120, target_transfer_time_h=3, selected_pump_capacity_m3_h=41)), context=context()),
        ('transfer_pump', 'empirical'): build_snapshot(ModuleCode.TRANSFER_PUMP, 'empirical', transfer_service().calculate_v2(TransferPumpEmpiricalInput(source_capacity=250)), context=context()),
    }
    return snapshots


def stage_entries(language: str, *, skip=()) -> tuple:
    tr = Translator(language).translate
    reports = {key: adapt_snapshot(snapshot, language) for key, snapshot in frozen_snapshots().items()}
    reports[('pipe_design', 'wall')] = wall_report(language, match=True)
    tabs = {'pipe_design': 'page.pipe.tab', 'transfer_pump': 'page.transfer.tab',
            'discharge_head_loss': 'page.discharge.tab', 'suction_npsh': 'page.suction.tab'}
    return tuple(CombinedStage(tr(tabs[module]), tr('history.stage.' + stage), None if (module, stage) in skip else reports.get((module, stage)))
                 for module, stage in COMBINED_WORD_STAGES)


def document_of(data: bytes) -> Document:
    return Document(BytesIO(data))


def text_of(data: bytes) -> str:
    document = document_of(data)
    cells = [cell.text for table in document.tables for row in table.rows for cell in row.cells]
    return '\n'.join([paragraph.text for paragraph in document.paragraphs] + cells)


@pytest.mark.parametrize('language', ['tr', 'en'])
def test_every_included_stage_has_its_own_section_in_tab_order(language) -> None:
    entries = stage_entries(language)
    data = render_combined_word(entries, language, project_name='Proje A', system_family='fuel', created_at=datetime(2026, 12, 11, 15, 30))
    document = document_of(data)
    titles = [p.text for p in document.paragraphs if p.style.name == 'Title']
    included = [entry for entry in entries if entry.report is not None]
    assert len(included) == 6 and titles[0].startswith('D243')
    assert titles[1:] == [f'{entry.tab} — {entry.stage}' for entry in included]
    assert len(titles) == 1 + len(included)
    text = text_of(data)
    assert 'Proje A' in text and '2026-12-11 15:30' in text and '6 / 7' in text


def test_a_stage_without_a_current_report_is_a_gap_in_the_contents_table_only() -> None:
    entries = stage_entries('tr', skip={('transfer_pump', 'empirical'), ('suction_npsh', 'hydraulics')})
    data = render_combined_word(entries, 'tr')
    document = document_of(data)
    contents = document.tables[1]
    status = {(row.cells[0].text, row.cells[1].text): row.cells[2].text for row in contents.rows[1:]}
    assert status[(TR['page.transfer.tab'], TR['history.stage.empirical'])] == TR['word.combined.missing']
    assert status[(TR['page.pipe.tab'], TR['history.stage.wall'])] == TR['word.combined.included']
    titles = [p.text for p in document.paragraphs if p.style.name == 'Title']
    assert f"{TR['page.transfer.tab']} — {TR['history.stage.empirical']}" not in titles
    assert len(titles) == 1 + 4


def test_the_approval_block_is_written_once_at_the_end() -> None:
    data = render_combined_word(stage_entries('tr'), 'tr')
    headings = [p.text for p in document_of(data).paragraphs if p.style.name == 'Heading 1']
    assert headings.count(TR['report.approval']) == 1 and headings[-1] == TR['report.approval']
    assert text_of(data).count(TR['word.frozen']) == 1


def test_a_stage_body_matches_its_single_report_rows() -> None:
    entries = stage_entries('tr')
    wall = next(entry for entry in entries if entry.stage == TR['history.stage.wall']).report
    combined = document_of(render_combined_word(entries, 'tr'))
    single = document_of(render_word(wall))
    rows = {cell.text for table in single.tables[1:] for row in table.rows for cell in row.cells if cell.text.strip()}
    cells = {cell.text for table in combined.tables for row in table.rows for cell in row.cells}
    assert rows and rows <= cells


def test_single_report_output_is_unchanged_by_the_shared_renderer_split() -> None:
    report = wall_report('tr', match=True)
    data = render_word(report)
    with zipfile.ZipFile(BytesIO(data)) as archive:
        body = archive.read('word/document.xml').decode('utf-8')
    assert TR['report.approval'] in body and TR['word.frozen'] in body
    assert TR['word.combined.stage_info'] not in body and TR['word.combined.title'] not in body


def test_nothing_included_still_renders_the_gap_table() -> None:
    entries = tuple(CombinedStage('Tab', 'Stage', None) for _ in range(3))
    text = text_of(render_combined_word(entries, 'tr'))
    assert text.count(TR['word.combined.missing']) == 3 and '0 / 3' in text


def test_export_never_overwrites_an_existing_file(tmp_path) -> None:
    entries = stage_entries('tr')
    name = default_combined_filename('A/B: proje', datetime(2026, 12, 11), 'Birlesik')
    assert name == 'D243_A_B_ proje_Birlesik_20261211.docx'
    first = export_combined_word(entries, 'tr', tmp_path / name)
    second = export_combined_word(entries, 'tr', tmp_path / name)
    assert first.name == name and second.name == name.replace('.docx', '_1.docx')
    assert document_of(first.read_bytes()).paragraphs


def test_combined_word_texts_exist_in_both_languages() -> None:
    keys = [key for key in TR if key.startswith('word.combined.')]
    assert len(keys) >= 12 and set(keys) == {key for key in EN if key.startswith('word.combined.')}


class Page(SimpleNamespace):
    def _formula_steps(self):
        return self.steps


def window(snapshots, pages, **extra):
    return SimpleNamespace(_stage_snapshots=snapshots, _pages=pages, _translate=Translator('tr').translate, **extra)


def test_main_window_reports_only_stages_whose_result_is_still_displayed() -> None:
    snapshots = frozen_snapshots()
    discharge = snapshots[('discharge_head_loss', 'hydraulics')]
    suction_loss, suction_enpy = snapshots[('suction_npsh', 'hydraulics')], snapshots[('suction_npsh', 'enpy')]
    pages = {
        'discharge_head_loss': Page(steps=discharge.formula_steps),
        'suction_npsh': SimpleNamespace(_last_loss=object(), _last_enpy=None),
        'pipe_design': Page(steps=()),
        'transfer_pump': SimpleNamespace(_design_panel=SimpleNamespace(_last_result=None), _empirical_v2_result=None),
    }
    from engineering.snapshots import builders
    shown = {id(pages['suction_npsh']._last_loss): suction_loss.formula_steps}
    original = builders.suction_formula_steps
    builders.suction_formula_steps = lambda result: shown.get(id(result), ())
    try:
        stages = MainWindow._combined_word_stages(window(snapshots, pages), 'tr')
    finally:
        builders.suction_formula_steps = original
    included = {(entry.tab, entry.stage) for entry in stages if entry.report is not None}
    assert included == {(TR['page.discharge.tab'], TR['history.stage.hydraulics']), (TR['page.suction.tab'], TR['history.stage.hydraulics'])}
    assert [(entry.tab, entry.stage) for entry in stages][0] == (TR['page.pipe.tab'], TR['history.stage.diameter'])
    assert len(stages) == len(COMBINED_WORD_STAGES) and suction_enpy is not None


def test_a_stale_engineering_context_removes_the_stage_from_the_report() -> None:
    snapshots = frozen_snapshots()
    discharge = snapshots[('discharge_head_loss', 'hydraulics')]
    page = Page(steps=discharge.formula_steps, _engineering_context_stale=True)
    stages = MainWindow._combined_word_stages(window(snapshots, {'discharge_head_loss': page}), 'tr')
    assert all(entry.report is None for entry in stages)


def test_a_changed_result_that_lost_its_steps_is_a_gap_and_a_project_switch_forgets_everything() -> None:
    snapshots = frozen_snapshots()
    discharge = snapshots[('discharge_head_loss', 'hydraulics')]
    stages = MainWindow._combined_word_stages(window(snapshots, {'discharge_head_loss': Page(steps=())}), 'tr')
    assert all(entry.report is None for entry in stages)
    owner = window(snapshots, {})
    MainWindow._clear_word_snapshots(owner)
    assert owner._stage_snapshots == {} and discharge is not None


def test_capture_records_the_snapshot_of_each_stage_for_the_combined_report(monkeypatch) -> None:
    stored = []
    snapshot = frozen_snapshots()[('discharge_head_loss', 'hydraulics')]
    monkeypatch.setattr('engineering.snapshots.builders.build_snapshot', lambda *a, **k: snapshot)
    owner = SimpleNamespace(_snapshot_history=SimpleNamespace(append=stored.append), _pages={}, _active_project=None,
                            _engineering_context_controller=None, _system_context=context(), _root=None,
                            _translate=Translator('tr').translate)
    owner._freeze_report_identity = lambda snap: snap
    monkeypatch.setattr(MainWindow, '_freeze_report_identity', staticmethod(lambda self, snap: snap))
    MainWindow._capture_calculation(owner, ModuleCode.DISCHARGE, 'hydraulics', object(), None, ())
    assert owner._stage_snapshots == {('discharge_head_loss', 'hydraulics'): snapshot} and stored == [snapshot]
