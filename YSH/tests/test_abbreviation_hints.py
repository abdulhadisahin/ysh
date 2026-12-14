"""Bare abbreviations on the calculation pages carry a short hint; names already spelled out do not."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from ui.widgets import input_guidance

NEW_KEYS = ('guidance.sum_k', 'guidance.npsh_margin', 'guidance.rp02', 'guidance.optional_npshr')


class FakeWidget:
    def __init__(self, name):
        self.name, self.options = name, {}

    def configure(self, **options):
        self.options.update(options)


class FakeEmptyState:
    def set_content(self, *_args):
        pass

    def bind(self, *_args, **_kwargs):
        pass


def pairs_for(module, page):
    with patch.object(input_guidance, 'Tooltip', lambda widget, text, **_kwargs: SimpleNamespace(text=text, set_text=lambda value: None)):
        input_guidance.localize_guidance(page, module, lambda key: f'<{key}>')
    return [(widget.name, key) for widget, key in page._guidance_widgets]


def widgets(*names):
    return {name: FakeWidget(name) for name in names}


def test_pipe_page_explains_rp02_next_to_its_value_and_its_source() -> None:
    w = widgets('v', 'r', 'rp', 'source')
    page = SimpleNamespace(_field_labels={'v': (w['v'],), 'r': (w['r'],), 'rp': (w['rp'],)}, _source_label=w['source'],
                           _pipe_result_empty_state=FakeEmptyState())
    assert pairs_for('pipe', page) == [('v', 'guidance.velocity'), ('r', 'guidance.bend_radius'),
                                       ('rp', 'guidance.rp02'), ('source', 'guidance.rp02')]


def test_discharge_page_explains_sum_k_in_the_toolbar_and_the_result_list() -> None:
    w = widgets('h', 'rough', 'toolbar_k', 'speed', 'result_k')
    page = SimpleNamespace(_field_label_h=w['h'], _active_roughness_label=w['rough'], _k_total_context_label=w['toolbar_k'],
                           _supporting_metric_widgets=[(None, w['speed'], 'result.flow_velocity'), (None, w['result_k'], 'result.local_loss_coefficient')],
                           _result_empty_state=FakeEmptyState())
    names = pairs_for('discharge', page)
    assert ('toolbar_k', 'guidance.sum_k') in names and ('result_k', 'guidance.sum_k') in names
    assert ('speed', 'guidance.sum_k') not in names


def test_suction_page_explains_sum_k_the_margin_and_the_optional_required_enpy() -> None:
    w = widgets('height', 'required', 'toolbar_k', 'detail_k', 'detail_margin', 'detail_other')
    page = SimpleNamespace(_field_label_height=(w['height'],), _field_label_required=(w['required'],), _k_total_context_label=w['toolbar_k'],
                           _detail_labels=[(w['detail_other'], 'result.reynolds_number'), (w['detail_k'], 'result.local_loss_coefficient'),
                                           (w['detail_margin'], 'result.npsh_margin')], _result_empty_state=FakeEmptyState())
    names = pairs_for('suction', page)
    assert ('required', 'guidance.optional_npshr') in names
    assert ('toolbar_k', 'guidance.sum_k') in names and ('detail_k', 'guidance.sum_k') in names
    assert ('detail_margin', 'guidance.npsh_margin') in names
    assert ('detail_other', 'guidance.sum_k') not in names


@pytest.mark.parametrize('key', NEW_KEYS)
def test_hints_exist_in_both_languages_and_stay_short(key) -> None:
    for catalogue in (TR, EN):
        text = catalogue[key]
        assert text and text != key and len(text) <= 120 and '\n' not in text


def test_hints_name_the_symbol_they_explain() -> None:
    assert TR['guidance.sum_k'].startswith('ΣK') and EN['guidance.sum_k'].startswith('ΣK')
    assert TR['guidance.rp02'].startswith('Rp0,2') and EN['guidance.rp02'].startswith('Rp0.2')
    assert 'ENPYg' in TR['guidance.optional_npshr'] and 'NPSHr' in EN['guidance.optional_npshr']
    assert 'ENPYg' in TR['guidance.npsh_margin']
