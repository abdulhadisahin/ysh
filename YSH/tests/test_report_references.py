from reporting.reference_catalog import references_for, REFERENCES

def test_stainless_fuel_pipe_has_no_cuni_reference():
    docs = ' '.join(r.document + r.table for r in references_for('pipe_design', 'fuel'))
    assert 'Table 8.8' not in docs and 'Wieland' not in docs and 'ISO 4200' in docs

def test_seawater_pipe_has_cuni_references():
    assert any('Table 8.8' in r.table for r in references_for('pipe_design', 'seawater'))

def test_every_reference_has_both_languages():
    assert all(r.use_tr and r.use_en and r.basis in ('primary', 'secondary') for r in REFERENCES)


# ---- CuNi10Fe in a fuel report ----------------------------------------------------------------------------------------------

def documents(family, uses_cuni=False):
    return ' '.join(r.document + ' ' + r.table for r in references_for('pipe_design', family, uses_cuni))


def test_a_fuel_report_cites_the_cuni_sources_only_when_its_pipe_is_cuni():
    steel = documents('fuel')
    assert 'Table 8.8' not in steel and 'Wieland' not in steel and 'EN 12449' not in steel and 'Tables 8.6, 8.7' not in steel
    cuni = documents('fuel', True)
    assert all(text in cuni for text in ('Tables 8.6, 8.7', 'Table 8.8', 'Wieland', 'EN 12449')) and 'ISO 4200' in cuni


def test_the_seawater_references_do_not_change():
    assert documents('seawater') == documents('seawater', True)
    assert 'Table 8.8' in documents('seawater') and 'EN 12449' in documents('seawater')


def test_fire_reports_never_cite_the_cuni_sources():
    assert not any('CuNi' in r.use_en for r in references_for('pipe_design', 'fire', True))


def fuel_pipe_report(material_service, pipe_size_service, engineering_constant_service, cuni):
    """A real Pipe Design wall report of a fuel project, as the Word button would write it."""
    from io import BytesIO
    from uuid import uuid4

    from docx import Document

    from engineering.module_registry import ModuleCode
    from engineering.pipe_design.models import WallThicknessInput
    from engineering.pipe_design.wall_standards import cuni_wall_material
    from engineering.snapshots.builders import build_snapshot
    from reporting.context import freeze_report_context
    from reporting.models import adapt_snapshot
    from reporting.word_renderer import render_word
    from services.pipe_design_service import PipeDesignService
    from engineering.system_context import SystemContext

    service = PipeDesignService(material_service, pipe_size_service, engineering_constant_service)
    if cuni:
        material_id, strength = cuni_wall_material().id, None
    else:
        material_id = material_service.create_material(name='Steel ' + str(uuid4()), designation='P235TR2',
                                                       yield_strength_mpa=235., roughness_mm=.045).id
        strength = 235.
    result = service.calculate(wall=WallThicknessInput(159, 8, strength, 1.8, 1., .5), material_id=material_id, system_family='fuel')
    snapshot = freeze_report_context(build_snapshot(ModuleCode.PIPE_DESIGN, 'wall', result, context=SystemContext()), system_family='fuel')
    document = Document(BytesIO(render_word(adapt_snapshot(snapshot, 'tr'))))
    return '\n'.join([p.text for p in document.paragraphs] + [c.text for t in document.tables for r in t.rows for c in r.cells])


def test_the_word_report_of_a_cuni_fuel_pipe_lists_the_cuni_sources(material_service, pipe_size_service, engineering_constant_service):
    text = fuel_pipe_report(material_service, pipe_size_service, engineering_constant_service, True)
    assert 'Boru malzemesi' in text and 'CuNi10Fe1Mn (CW352H)' in text
    assert 'σmüs' in text and 'DPO Standardı' in text and '68,00' in text  # the report shows the direct stress and where it comes from
    for cited in ('Tablolar 8.6, 8.7', 'Tablo 8.8', 'EEMUA 144', 'TS EN 12449'):
        assert cited in text, cited


def test_the_word_report_of_a_steel_fuel_pipe_is_unchanged(material_service, pipe_size_service, engineering_constant_service):
    text = fuel_pipe_report(material_service, pipe_size_service, engineering_constant_service, False)
    assert 'ISO 4200' in text and 'P235TR2' in text
    for cited in ('Tablolar 8.6, 8.7', 'Tablo 8.8', 'EEMUA 144', 'TS EN 12449', 'DPO'):
        assert cited not in text, cited


# ---- the pipe material is named (user finding of 30.12.2026) ---------------------------------------------------------------

def library_material(database_path, name):
    from database.library_database import LibraryDatabase
    from repositories.material_repository import MaterialRepository
    from services.material_service import MaterialService

    database = LibraryDatabase(database_path)
    database.initialize()
    return next(item for item in MaterialService(MaterialRepository(database)).get_all_materials() if item.name == name)


def material_report(material, language='tr'):
    """A Discharge report whose roughness came from a library material, as the service freezes it."""
    from types import SimpleNamespace

    from engineering.head_loss.v2_models import DischargeLocalLoss, DischargeV2Input
    from engineering.module_registry import ModuleCode
    from engineering.pipe_design.transfer import PipeInputState, PipeValues
    from engineering.snapshots.builders import build_snapshot
    from engineering.system_context import SystemContext
    from reporting.context import freeze_report_context
    from reporting.models import adapt_snapshot
    from services.discharge_head_loss_service import DischargeHeadLossService

    value = DischargeV2Input(pipe_input=PipeInputState(manual_values=PipeValues(actual_internal_diameter_mm=101, flow_rate_m3_h=20)),
        kinematic_viscosity_m2s=2e-6, pipe_length_m=20, roughness_mm=None, material_id=material.id, geodetic_head_m=2,
        local_losses=(DischargeLocalLoss('TEST bend', 2, .5),))
    result = DischargeHeadLossService(SimpleNamespace(get_material=lambda _identifier: material)).calculate_v2(value)
    snapshot = freeze_report_context(build_snapshot(ModuleCode.DISCHARGE, 'hydraulics', result, context=SystemContext()), system_family='fuel')
    return adapt_snapshot(snapshot, language)


def test_the_report_names_the_pipe_material_once_and_first(tmp_path):
    report = material_report(library_material(tmp_path / 'l.db', 'AISI 316L'))
    row = report.inputs[0]
    assert (row.label, row.value, row.source) == ('Boru malzemesi', 'AISI 316L (1.4404)', 'EN 10216-5 / EN 10217-7 (1.4404)')
    assert not any(item.label in ('Malzeme', 'Malzeme standardı', 'Malzeme kaynağı') for item in report.selections)
    assert material_report(library_material(tmp_path / 'l.db', 'AISI 316L'), 'en').inputs[0].label == 'Pipe material'


def test_a_grade_whose_designation_is_a_standard_keeps_its_name(tmp_path):
    assert material_report(library_material(tmp_path / 'l.db', 'P235TR2')).inputs[0].value == 'P235TR2 (TS EN 10216-1)'


def test_a_calculation_saved_before_the_name_was_frozen_still_shows_its_material():
    from reporting.models import material_name
    assert material_name({'designation': 'AISI 316L', 'source': 'EN 10216-5'}) == 'AISI 316L (1.4404)'


def test_the_carbon_steel_sources_belong_to_a_carbon_steel_pipe_only():
    assert not any(grade in documents('fuel') for grade in ('P235', '10216-1', '10025'))
    cited = ' '.join(r.document + ' ' + r.table for r in references_for('pipe_design', 'fuel', uses_p235=True))
    assert 'TS EN 10216-1' in cited and '10025-2' in cited


def test_the_report_prints_the_local_time_of_the_calculation(tmp_path):
    """The record keeps UTC; the report shows the clock of the computer (it was three hours early in Türkiye)."""
    from dataclasses import replace
    from datetime import datetime, timedelta, timezone
    from io import BytesIO

    from docx import Document

    from reporting.word_renderer import render_word

    made = datetime(2026, 12, 30, 22, 30, tzinfo=timezone.utc)
    report = replace(material_report(library_material(tmp_path / 'l.db', 'AISI 316L')), created_at=made)
    cells = [c.text for t in Document(BytesIO(render_word(report))).tables[:2] for r in t.rows for c in r.cells]
    assert made.astimezone().strftime('%Y-%m-%d %H:%M') in cells
    if made.astimezone().utcoffset() == timedelta(hours=3):
        assert '2026-12-31 01:30' in cells
