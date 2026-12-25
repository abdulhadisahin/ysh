"""Boru Tasarımı: safety, weld, corrosion and bend sit behind one "Gelişmiş" line with their values in view."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from engineering.assumptions import DEFAULT_ASSUMPTIONS
from engineering.validation import ValidationError, ValidationIssue
from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from i18n.translator import Translator
from ui.pages import pipe_design_page as module
from ui.pages.pipe_design_page import PipeDesignPage


class Var:
    def __init__(self, value=''):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def summary_page(language='tr', *, code='D3', label='3D', **values):
    fields = {'sf': '1,8', 'wf': '1,0', 'c': '1'}
    fields.update(values)
    return SimpleNamespace(_fields={key: Var(value) for key, value in fields.items()},
        _translate=Translator(language).translate,
        _selected_bend_mode_code=lambda: code, _selected_bend_mode_label=lambda: label)


def test_summary_names_the_four_folded_inputs_in_one_line() -> None:
    page = summary_page()
    assert PipeDesignPage._wall_advanced_summary(page) == 'Emniyet 1,8 · Kaynak 1,0 · Korozyon 1 mm · Bükme 3D'


def test_summary_without_bend_and_with_a_missing_value() -> None:
    page = summary_page(code='NO_BEND', label='Bükme yok', c='')
    assert PipeDesignPage._wall_advanced_summary(page) == 'Emniyet 1,8 · Kaynak 1,0 · Korozyon — mm · Bükme yok'


def test_summary_follows_the_language() -> None:
    page = summary_page('en', code='MANUAL', label='Manual')
    assert PipeDesignPage._wall_advanced_summary(page) == 'Safety 1,8 · Weld 1,0 · Corrosion 1 mm · Bend Manual'


def test_new_texts_exist_in_both_languages() -> None:
    for key in ('pipe.advanced_summary', 'pipe.advanced_bend'):
        assert key in TR and key in EN
    assert all('{' + name + '}' in TR['pipe.advanced_summary'] for name in ('sf', 'wf', 'c', 'bend'))


@pytest.mark.parametrize('key,opens', [
    ('field.safety_factor', True), ('field.weld_factor', True), ('field.corrosion_allowance', True),
    ('field.bend_radius', True), ('field.flow_rate', False), ('field.pipe_outside_diameter', False), (None, False)])
def test_only_errors_in_folded_inputs_open_the_fold(key, opens) -> None:
    page = SimpleNamespace(_wall_advanced=MagicMock())
    PipeDesignPage._reveal_wall_field(page, key)
    assert page._wall_advanced.expand.called is opens


def test_wall_calculation_opens_the_fold_when_a_folded_input_is_wrong() -> None:
    page = SimpleNamespace(_wall_advanced=MagicMock(), _fields={'rp': Var('')}, _message=Var(), _service=MagicMock(),
        _translate=Translator('tr').translate, _center_error_text='', _assumptions=DEFAULT_ASSUMPTIONS)
    page._using_library_source = lambda: False
    page._translator_proxy = lambda: SimpleNamespace(translate=page._translate)
    page._reveal_wall_field = lambda key: PipeDesignPage._reveal_wall_field(page, key)

    def number(key):
        if key == 'sf':
            raise ValidationError(ValidationIssue('required', 'field.safety_factor'))
        return 1.0
    page._number = number
    PipeDesignPage._calculate_wall(page)
    assert page._wall_advanced.expand.called
    assert 'Emniyet' in page._message.get()


def reflow_page(widths, advanced=None):
    groups = tuple(SimpleNamespace(winfo_reqwidth=lambda w=w: w, grid_configure=MagicMock()) for w in widths)
    return SimpleNamespace(_wall_groups=groups, _wall_form=MagicMock(), _wall_action_row=MagicMock(),
        _wall_result_card=MagicMock(), _wall_choices=MagicMock(), _wall_advanced=advanced or MagicMock(),
        _manual_block=MagicMock())


def test_folded_groups_sit_side_by_side_below_the_bar_when_they_fit() -> None:
    page = reflow_page((300, 260, 280))
    PipeDesignPage._reflow_wall_workspace(page, 1000)
    material, design, allowances = page._wall_groups
    assert page._wall_layout_mode == 'wall-two-column'
    assert material.grid_configure.call_args.kwargs['row'] == 0
    assert design.grid_configure.call_args.kwargs['row'] == allowances.grid_configure.call_args.kwargs['row'] == 3
    assert design.grid_configure.call_args.kwargs['column'] == 0 and allowances.grid_configure.call_args.kwargs['column'] == 1
    assert page._manual_block.grid_configure.call_args.kwargs['row'] == 4  # the box for s sits above the button
    assert page._wall_action_row.grid_configure.call_args.kwargs['row'] == 5


def test_folded_groups_stack_on_a_narrow_card() -> None:
    page = reflow_page((300, 260, 280))
    PipeDesignPage._reflow_wall_workspace(page, 600)
    _, design, allowances = page._wall_groups
    assert page._wall_layout_mode == 'wall-stacked'
    assert (design.grid_configure.call_args.kwargs['row'], allowances.grid_configure.call_args.kwargs['row']) == (3, 4)
    assert page._manual_block.grid_configure.call_args.kwargs['row'] == 5
    assert page._wall_action_row.grid_configure.call_args.kwargs['row'] == 6


def test_reflow_keeps_the_fold_closed_after_regridding() -> None:
    order = []
    advanced = MagicMock()
    advanced.refresh.side_effect = lambda: order.append('refresh')
    page = reflow_page((300, 260, 280), advanced)
    for group in page._wall_groups:
        group.grid_configure.side_effect = lambda **kwargs: order.append('grid')
    PipeDesignPage._reflow_wall_workspace(page, 1000)
    assert order.index('refresh') > max(i for i, item in enumerate(order) if item == 'grid')


def test_reflow_does_nothing_when_the_layout_mode_is_unchanged() -> None:
    page = reflow_page((300, 260, 280))
    PipeDesignPage._reflow_wall_workspace(page, 1000)
    page._wall_advanced.refresh.reset_mock()
    PipeDesignPage._reflow_wall_workspace(page, 1100)
    assert not page._wall_advanced.refresh.called


def test_the_bar_folds_exactly_the_two_groups_and_no_warning_label_is_left_on_the_page() -> None:
    source = open(module.__file__, encoding='utf-8').read()
    assert '_ab_source_status' not in source
    assert 'design_group, allowance_group' in source  # exactly the two groups behind the bar
