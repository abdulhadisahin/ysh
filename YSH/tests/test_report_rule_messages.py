"""Word report: rule warnings name their item, English notes are translated, references stay short."""
from __future__ import annotations

import re
import zipfile
from dataclasses import asdict
from io import BytesIO

import pytest

from engineering.module_registry import ModuleCode
from engineering.pipe_design.calculator import PipeDesignCalculator
from engineering.pipe_design.models import PipeDesignCalculationResult, WallThicknessInput
from engineering.pipe_design.rules import ManufacturingToleranceRule, MinimumWallRule
from engineering.pipe_design.v2_calculator import PipeDesignV2Calculator
from engineering.provenance import SourceReference, SourceType, VerificationStatus
from engineering.snapshots.builders import build_pipe_v2_snapshot, build_snapshot
from engineering.system_context import SystemContext
from i18n.catalog_text import catalog_text
from i18n.translator import Translator
from reporting.models import adapt_snapshot
from reporting.word_renderer import render_word
from services.discharge_source_adapter import WALL_NOTES
from tests.test_pipe_design_v2 import candidate, request

GENERIC = {'Kaynak Gerekli', 'Kural yapılandırılmadı', 'Source required', 'Rule not configured'}
UNVERIFIED = SourceReference(source_type=SourceType.ENGINEERING_REFERENCE,
                             verification_status=VerificationStatus.UNVERIFIED)


def v2_report(language, *, sourced):
    used = request(**({'tolerance_rule': ManufacturingToleranceRule(10, lambda base, a: a / (100 - a) * base, UNVERIFIED),
                      'minimum_wall_rule': MinimumWallRule(1.5, UNVERIFIED)} if sourced else {}))
    pipe = PipeDesignV2Calculator().calculate(used, [candidate(od=110, wall=4, inside=101)])
    return adapt_snapshot(build_pipe_v2_snapshot(pipe, used, context=SystemContext()), language)


def wall_report(language, material=None):
    wall_input = WallThicknessInput(219.1, 16.0, 235.0, 1.8, 1.0, 1.0)
    result = PipeDesignCalculationResult(
        wall_thickness=PipeDesignCalculator().calculate_wall_thickness(wall_input),
        trace={'wall_input': asdict(wall_input), 'bend_state': wall_input.bend_state.value,
               **({'material': material} if material else {})})
    from engineering.pipe_design.wall_standards import recommend_wall
    result.trace['wall_standard'] = recommend_wall(
        result.wall_thickness.final_wall_thickness_mm, 'P235TR2', 219.1, 'fuel', ())
    return adapt_snapshot(build_snapshot(ModuleCode.PIPE_DESIGN, 'wall', result, context=SystemContext()), language)


@pytest.mark.parametrize('language', ['tr', 'en'])
@pytest.mark.parametrize('sourced', [False, True])
def test_rule_warnings_name_the_item_and_never_repeat_the_status(language, sourced):
    rules = [w for w in v2_report(language, sourced=sourced).warning_items if w.severity in ('INFO', 'SOURCE_REQUIRED')
             and w.context != 'Boru Tasarımı' and ' · ' in w.context]
    assert len(rules) == 2
    for warning in rules:
        assert warning.message not in GENERIC and len(warning.message) > 30
        assert warning.severity == ('SOURCE_REQUIRED' if sourced else 'INFO')
    assert {w.context.split(' · ')[1] for w in rules} == (
        {'Üretim toleransı', 'Asgari et kalınlığı'} if language == 'tr' else {'Manufacturing tolerance', 'Minimum wall thickness'})


def test_rule_rows_are_listed_per_item_without_a_nameless_status_row():
    rows = v2_report('tr', sourced=False).selections
    labels = [row.label for row in rows]
    assert 'Kural kontrol durumu' not in labels
    assert {'Üretim toleransı', 'Asgari et kalınlığı'} <= set(labels)


def test_wall_standard_source_required_names_the_missing_nominal_wall():
    warnings = [w for w in wall_report('tr').warning_items if w.severity == 'SOURCE_REQUIRED']
    assert len(warnings) == 1
    assert warnings[0].context == 'Boru Tasarımı · Standart et kalınlığı'
    assert 'standart et kalınlığı' in warnings[0].message and warnings[0].message not in GENERIC


@pytest.mark.parametrize('stored', [
    'Stored library dimensions; verification is not inferred.',
    'Applied PipeSelection geometry; source verification not supplied.',
    *WALL_NOTES.values()])
def test_english_source_notes_have_a_turkish_display_text(stored):
    turkish = catalog_text(Translator('tr').translate, stored)
    assert turkish != stored and not re.search(r'\b(the|is|not|and|wall)\b', turkish)
    assert catalog_text(Translator('en').translate, stored) == stored


def test_word_report_shows_no_english_library_note_in_turkish():
    from engineering.snapshots.builders import build_pipe_v2_snapshot
    used = request()
    source = SourceReference(source_type=SourceType.PIPE_STANDARD, verification_status=VerificationStatus.UNVERIFIED,
                             notes='Stored library dimensions; verification is not inferred.')
    pipe = candidate(od=110, wall=4, inside=101)
    pipe = type(pipe)(**{**{f: getattr(pipe, f) for f in pipe.__dataclass_fields__}, 'dimension_source': source})
    result = PipeDesignV2Calculator().calculate(used, [pipe])
    report = adapt_snapshot(build_pipe_v2_snapshot(result, used, context=SystemContext()), 'tr')
    text = ' '.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', zipfile.ZipFile(BytesIO(render_word(report))).read('word/document.xml').decode()))
    assert 'verification is not inferred' not in text


def test_references_show_a_short_hyperlink_instead_of_the_raw_url():
    report = v2_report('tr', sourced=False)
    archive = zipfile.ZipFile(BytesIO(render_word(report)))
    xml = archive.read('word/document.xml').decode()
    text = ' '.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', xml))
    assert 'https://' not in text and 'turkloydu.org' in text and '<w:hyperlink' in xml
    assert 'turkloydu.org/pdf-files/' in archive.read('word/_rels/document.xml.rels').decode()


@pytest.mark.parametrize('language', ['tr', 'en'])
def test_library_material_standard_is_listed_once(language):
    material = {'designation': 'P235TR2', 'standard': 'EN 10216-1:2013 (TS EN 10216-1)',
                'source': 'EN 10216-1:2013 Table 5', 'yield_strength_mpa': 235.0}
    report = wall_report(language, material)
    kind = Translator(language).translate('formula2.source_type.MATERIAL_STANDARD')
    rows = [source for source in report.sources if any(value.endswith(kind) for _, value in source.rows)]
    assert len(rows) == 1
