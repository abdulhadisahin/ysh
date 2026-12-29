"""Hand-test findings: contradictory report rows, raw codes, clipped tabs and library columns."""
from __future__ import annotations

import re
import zipfile
from dataclasses import asdict, replace
from io import BytesIO

import pytest

from engineering.module_registry import ModuleCode
from engineering.pipe_design.calculator import PipeDesignCalculator
from engineering.pipe_design.models import PipeDesignCalculationResult, WallThicknessInput
from engineering.pipe_design.standard_names import STANDARD_NAMES, standard_name
from engineering.pipe_design.v2_calculator import PipeDesignV2Calculator
from engineering.pipe_design.wall_standards import recommend_wall
from engineering.snapshots.builders import build_snapshot
from engineering.system_context import SystemContext
from i18n.translator import Translator
from reporting.models import adapt_snapshot
from reporting.word_presentation import ReportLanguage
from reporting.word_renderer import render_word
from services.discharge_source_adapter import apply_recommended_wall
from tests.test_pipe_design_v2 import candidate, request


def published(*, wall=4.5, outside='88,9', standard_status=None):
    used = request(standard_code='EN_10220', flow_rate_m3_h=30)
    base = PipeDesignV2Calculator().calculate(
        used, [candidate(7.1, od=88.9, inside=74.7, dn='DN80', standard_code='EN_10220')])
    state = {'wall_result': True, 'fields': {'da': outside}, 'wall_choice': {'wall_mm': wall, 'mode': 'MANUAL'}}
    return replace(apply_recommended_wall(base, state), revision=4), standard_status


def wall_report(language, *, match=False):
    selection, _ = published()
    wall_input = WallThicknessInput(88.9, 16.0, 235.0, 1.8, 1.0, 1.0)
    standard = recommend_wall(4.5, 'P235TR2', 88.9, 'fuel', ())
    if match:
        standard = {**standard, 'status': 'MATCH', 'nominal_wall_mm': 4.5}
    result = PipeDesignCalculationResult(
        wall_thickness=PipeDesignCalculator().calculate_wall_thickness(wall_input),
        trace={'wall_input': asdict(wall_input), 'bend_state': wall_input.bend_state.value, 'wall_standard': standard})
    snapshot = build_snapshot(ModuleCode.PIPE_DESIGN, 'wall', result, context=SystemContext(), selection=selection)
    return adapt_snapshot(snapshot, language)


def rows(report, label):
    return [row for row in report.selections if row.label == label]


def test_the_replaced_library_wall_is_not_listed_next_to_the_chosen_wall():
    report = wall_report('tr')
    assert [row.value for row in rows(report, 'Manuel et kalınlığı')] == [4.5]  # the helper's wall is typed by the user
    assert not rows(report, 'Tavsiye edilen et kalınlığı')
    assert [row.value for row in rows(report, 'Anma çapı')] == ['DN80']


def test_standard_and_revision_are_readable_values():
    report = wall_report('tr')
    assert [row.value for row in rows(report, 'Boru standardı')] == ['EN 10220 / ISO 4200']
    assert [row.value for row in rows(report, 'Boru seçimi revizyonu')] == ['4']


def test_found_standard_wall_is_one_named_row_without_a_raw_status_code():
    report = wall_report('tr', match=True)
    assert [row.value for row in rows(report, 'Standart et kalınlığı')] == ['MATCH']
    assert 'MATCH' not in [row.value for row in rows(report, 'Hesap durumu')]
    assert ReportLanguage('tr').status('MATCH') == 'Standart listede bulundu'
    assert ReportLanguage('en').status('MATCH') == 'Found in the standard list'


@pytest.mark.parametrize('language', ['tr', 'en'])
def test_word_text_has_no_raw_codes_or_decimal_revision(language):
    xml = zipfile.ZipFile(BytesIO(render_word(wall_report(language, match=True)))).read('word/document.xml').decode()
    text = ' '.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', xml))
    for raw in ('MATCH', 'EN_10220', 'NO_PIPE_CANDIDATE', 'SOURCE_REQUIRED', 'RULE_NOT_CONFIGURED'):
        assert raw not in text
    assert 'EN 10220 / ISO 4200' in text and not re.search(r'revision\D*4[.,]00|revizyonu\D*4,00', text, re.I)


@pytest.mark.parametrize('language, word', [('tr', 'Doğrulanmadı'), ('en', 'Unverified')])
def test_sources_table_does_not_repeat_the_unverified_default(language, word):
    xml = zipfile.ZipFile(BytesIO(render_word(wall_report(language, match=True)))).read('word/document.xml').decode()
    text = ' '.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', xml))
    assert word.casefold() not in text.casefold()


def test_without_a_library_pipe_of_that_diameter_only_the_od_is_known():
    selection, _ = published(outside='100')
    assert selection.selected_pipe.nominal_diameter == 'OD 100'
    report_value = published(outside='88,9')[0].selected_pipe.nominal_diameter
    assert report_value == 'DN80'  # same outside diameter as the library pipe keeps its DN


@pytest.mark.parametrize('language,expected', [('tr', 'OD 88,9'), ('en', 'OD 88.9')])
def test_synthetic_od_name_uses_the_language_decimal_mark(language, expected):
    used = request(standard_code='EN_10220', flow_rate_m3_h=30)
    base = PipeDesignV2Calculator().calculate(used, [candidate(7.1, od=88.9, inside=74.7, dn='DN80', standard_code='EN_10220')])
    state = {'wall_result': True, 'fields': {'da': '88,9'}, 'wall_choice': {'wall_mm': 4.5, 'mode': 'MANUAL'}}
    selection = apply_recommended_wall(base, state)
    odd = replace(selection, selected_pipe=replace(selection.selected_pipe, nominal_diameter='OD 88.9'))
    wall_input = WallThicknessInput(88.9, 16.0, 235.0, 1.8, 1.0, 1.0)
    result = PipeDesignCalculationResult(
        wall_thickness=PipeDesignCalculator().calculate_wall_thickness(wall_input),
        trace={'wall_input': asdict(wall_input), 'bend_state': wall_input.bend_state.value})
    report = adapt_snapshot(build_snapshot(ModuleCode.PIPE_DESIGN, 'wall', result, context=SystemContext(), selection=odd), language)
    label = Translator(language).translate('report.field.nominal')
    assert [row.value for row in report.selections if row.label in ('Anma çapı', label)] == [expected]


def test_standard_names_match_the_library_seeds():
    from database.asme_b36_19_pipe_size_seed import STANDARDS
    from database.en_10220_pipe_size_seed import EN_10220_STANDARD, EN_10220_STANDARD_CODE
    seeded = {code: name for code, name, _description, _sizes in STANDARDS} | {EN_10220_STANDARD_CODE: EN_10220_STANDARD}
    assert seeded | {'CUNI_EEMUA_234': 'CuNi10Fe · EEMUA 234 (16 bar)'} == STANDARD_NAMES
    assert standard_name('SOME_NEW_CODE') == 'SOME NEW CODE' and standard_name(None) is None


def test_pipe_source_line_shows_the_standard_name_not_its_code():
    from ui.widgets.source_status import pipe_source_name
    text = pipe_source_name(lambda key: 'Rev.', 'EN_10220', 'OD 88.9', 4)
    assert text.startswith('EN 10220 / ISO 4200 · OD ') and 'EN_10220' not in text


def test_required_enpy_field_label_has_no_npsh_in_turkish():
    from i18n.messages_en import MESSAGES as EN
    from i18n.messages_tr import MESSAGES as TR
    assert 'NPSH' not in TR['field.npsh_required_optional'] and 'ENPYg' in TR['field.npsh_required_optional']
    assert 'NPSHr' in EN['field.npsh_required_optional']


def test_tab_padding_shrinks_only_when_titles_do_not_fit():
    from ui.widgets.scrollable_page_host import TAB_PADDING_MAX, TAB_PADDING_MIN, tab_padding
    widths = [100, 160, 150, 190]
    assert tab_padding(1000, widths) == TAB_PADDING_MAX
    narrow = tab_padding(760, widths)
    assert TAB_PADDING_MIN <= narrow < TAB_PADDING_MAX
    # With that padding the tabs fit in the width (two paddings and the edge allowance per tab)
    assert sum(widths) + len(widths) * (2 * narrow + 12) + 16 <= 760
    assert tab_padding(300, widths) == TAB_PADDING_MIN and tab_padding(0, widths) == TAB_PADDING_MAX


def test_library_columns_grow_to_their_content_but_never_shrink():
    from ui.widgets.tree_columns import COLUMN_CAP, fitted_width
    assert fitted_width(170, 90, [120, 150]) == 184
    assert fitted_width(200, 90, [120, 150]) == 200
    assert fitted_width(120, 40, [30]) == 120
    assert fitted_width(120, 900, [30]) == COLUMN_CAP
