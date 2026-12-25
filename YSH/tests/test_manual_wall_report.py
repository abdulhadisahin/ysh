"""Hand-test findings on a manual wall: the label says it is manual, the report agrees with the screen, no English text."""
from __future__ import annotations

from dataclasses import asdict, replace
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document

from engineering.module_registry import ModuleCode
from engineering.pipe_design.calculator import PipeDesignCalculator
from engineering.pipe_design.models import PipeDesignCalculationResult, WallThicknessInput
from engineering.pipe_design.v2_calculator import PipeDesignV2Calculator
from engineering.pipe_design.wall_standards import recommend_wall
from engineering.snapshots.builders import build_snapshot
from engineering.system_context import SystemContext
from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from reporting.models import adapt_snapshot
from reporting.word_renderer import render_word
from services.discharge_source_adapter import apply_recommended_wall
from tests.test_pipe_design_v2 import candidate, request


def wall_report(language, *, mode='MANUAL', wall=4.5, designation='316L', listed=False, status='MATCH'):
    used = request(standard_code='EN_10220', flow_rate_m3_h=30)
    base = PipeDesignV2Calculator().calculate(used, [candidate(7.1, od=88.9, inside=74.7, dn='DN80', standard_code='EN_10220')])
    state = {'wall_result': True, 'fields': {'da': '88,9'}, 'wall_choice': {'wall_mm': wall, 'mode': mode}}
    selection = replace(apply_recommended_wall(base, state), revision=4)
    wall_input = WallThicknessInput(88.9, 16.0, 235.0, 1.8, 1.0, 1.0)
    standard = {**recommend_wall(2.0, designation, 88.9, 'fuel', ()), 'status': status}
    choice = {'wall_choice_mode': mode}
    if mode == 'MANUAL' and not listed:
        choice['wall_choice_note'] = 'wall.choice.report_unlisted'
    result = PipeDesignCalculationResult(
        wall_thickness=PipeDesignCalculator().calculate_wall_thickness(wall_input),
        trace={'wall_input': asdict(wall_input), 'bend_state': wall_input.bend_state.value,
               'wall_standard': standard, 'wall_choice': choice})
    snapshot = build_snapshot(ModuleCode.PIPE_DESIGN, 'wall', result, context=SystemContext(), selection=selection)
    return adapt_snapshot(snapshot, language)


def rows(report, label):
    return [row for row in report.selections if row.label == label]


def word_cells(report):
    document = Document(BytesIO(render_word(report)))
    return [' | '.join(cell.text for cell in row.cells) for table in document.tables for row in table.rows]


@pytest.mark.parametrize('language', ['tr', 'en'])
def test_a_manual_wall_is_labelled_manual_and_a_recommended_one_recommended(language) -> None:
    messages = TR if language == 'tr' else EN
    manual = wall_report(language)
    recommended = wall_report(language, mode='RECOMMENDED', wall=2.0)
    assert [row.value for row in rows(manual, messages['report.field.manual_wall'])] == [4.5]
    assert not rows(manual, messages['report.field.selected_wall'])
    assert [row.value for row in rows(recommended, messages['report.field.selected_wall'])] == [2.0]
    assert not rows(recommended, messages['report.field.manual_wall'])


def test_the_two_wall_labels_say_different_things() -> None:
    for messages in (TR, EN):
        assert messages['wall.choice.selected_manual'] != messages['wall.choice.selected']
        assert messages['report.field.manual_wall'] == messages['wall.choice.selected_manual']


def test_the_source_line_of_a_manual_wall_is_turkish_in_a_turkish_report() -> None:
    text = '\n'.join(word_cells(wall_report('tr')))
    assert 'Pipe Design' not in text and 'Boru Tasarımı · Kullanıcının Boru Tasarımı' in text
    assert 'Pipe Design · ' in '\n'.join(word_cells(wall_report('en')))


def test_the_tl_minimum_is_reported_like_the_screen_and_not_as_an_unconfigured_rule() -> None:
    report = wall_report('tr')
    minimum = rows(report, TR['report.rule.item.minimum_wall'])
    assert [row.value for row in minimum] == [TR['pipe.minimum_basis'].format(table='8.6', value='2,00')]
    text = '\n'.join(word_cells(report))
    assert 'Asgari et kalınlığı kuralı tanımlı değil' not in text and 'asgari sınır uygulanmadı' not in text
    assert 'TL Kısım 107 (Ocak 2022), Tablo 8.6: minimum 2,00 mm.' in text
    assert 'Üretim toleransı kuralı tanımlı değil' in text  # the tolerance rule really is missing


def test_the_english_report_states_the_tl_minimum_with_a_decimal_point() -> None:
    report = wall_report('en')
    assert [row.value for row in rows(report, EN['report.rule.item.minimum_wall'])] == [EN['pipe.minimum_basis'].format(table='8.6', value='2.00')]


def test_a_material_without_a_tl_minimum_keeps_the_unconfigured_rule_note() -> None:
    text = '\n'.join(word_cells(wall_report('tr', designation='P235TR2')))
    assert 'Asgari et kalınlığı kuralı tanımlı değil' in text and 'TL Kısım 107' not in text


def test_a_manual_wall_outside_the_standard_list_does_not_also_say_standard_found() -> None:
    manual = wall_report('tr')
    assert not rows(manual, TR['report.rule.item.wall_standard'])
    assert [row.value for row in rows(manual, TR['report.field.wall_choice_note'])] == [TR['wall.choice.report_unlisted']]
    listed = wall_report('tr', listed=True)
    assert [row.value for row in rows(listed, TR['report.rule.item.wall_standard'])] == ['MATCH']
    recommended = wall_report('tr', mode='RECOMMENDED', wall=2.0)
    assert [row.value for row in rows(recommended, TR['report.rule.item.wall_standard'])] == ['MATCH']


from types import SimpleNamespace  # noqa: E402

from engineering.pipe_design.wall_selection import MANUAL, RECOMMENDED  # noqa: E402
from tests.test_wall_selection import page_and_controller, service  # noqa: E402,F401


def test_the_selection_card_names_a_manual_wall_manual(page_and_controller) -> None:
    page, controller = page_and_controller
    views = []
    controller.panel = SimpleNamespace(manual_text=lambda: '', grid=lambda **_: None, grid_remove=lambda: None, render=views.append)
    controller.render()
    assert views[-1].selected_label_key == 'wall.choice.selected'
    controller.on_mode(MANUAL)
    controller.on_apply('4,5')
    assert views[-1].selected_label_key == 'wall.choice.selected_manual'
    controller.on_mode(RECOMMENDED)
    assert views[-1].selected_label_key == 'wall.choice.selected'


def test_the_wall_card_headline_uses_the_same_two_labels() -> None:
    source = (Path(__file__).resolve().parents[1] / 'ui' / 'pages' / 'pipe_design_page.py').read_text(encoding='utf-8')
    assert "'wall.choice.selected_manual' if choice.mode == 'MANUAL' else 'wall.choice.selected'" in source
