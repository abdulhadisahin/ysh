"""A wrong number turns its entry red and says why; the marks use the calculations' own limits."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from engineering.head_loss.calculator import DischargeHeadLossCalculator
from engineering.head_loss.models import DischargeHeadLossInput
from engineering.pipe_design.models import PipeDiameterInput, WallThicknessInput
from engineering.pipe_design.validation import validate_diameter_input, validate_wall_input
from engineering.transfer_pump.discharge_scenario import calculate_discharge_115
from engineering.transfer_pump.v2_models import TransferPumpDesignInput
from engineering.validation import ValidationError
from i18n.messages_tr import MESSAGES as TR
from i18n.translator import Translator
from services.suction_npsh_service import SuctionNPSHService
from ui.pages import discharge_head_loss_page, suction_npsh_page, transfer_pump_design
from ui.pages.pipe_design_page import PipeDesignPage
from ui.widgets import transfer_discharge_scenario
from ui.widgets.inline_validation import (ANY, NON_NEGATIVE, PAUSE_MS, FieldRule, InlineValidator, attach_rules,
                                          find_issue)
from ui.widgets.tooltip import Tooltip

ROOT = Path(__file__).resolve().parents[1]


def pair(text: str, rule: FieldRule):
    issue = find_issue(text, rule)
    return None if issue is None else (issue.code, issue.field_key)


# --- the rule: same parser and limits as the calculation buttons -------------------------------------------

@pytest.mark.parametrize('text', ['12', '12,5', '12.5', ' 3 ', '1e3', '0,001'])
def test_acceptable_text_is_not_marked(text) -> None:
    assert find_issue(text, FieldRule('field.flow_rate')) is None


@pytest.mark.parametrize('text,code', [('abc', 'valid_number'), ('1,5.2', 'valid_number'), ('12x', 'valid_number'),
    ('1e999', 'valid_number'), ('0', 'greater_than_zero'), ('-3', 'greater_than_zero'), ('', 'required')])
def test_wrong_text_gives_the_calculations_issue(text, code) -> None:
    issue = find_issue(text, FieldRule('field.flow_rate'))
    assert (issue.code, issue.field_key) == (code, 'field.flow_rate')


def test_minimums_and_optional_fields() -> None:
    assert find_issue('0', FieldRule('field.pipe_length', NON_NEGATIVE)) is None
    assert find_issue('-1', FieldRule('field.pipe_length', NON_NEGATIVE)).code == 'zero_or_greater'
    assert find_issue('-5', FieldRule('field.geodetic_head', ANY)) is None
    assert find_issue('', FieldRule('field.npsh_required', ANY, optional=True)) is None
    assert find_issue('abc', FieldRule('field.npsh_required', ANY, optional=True)).code == 'valid_number'


def test_field_name_may_depend_on_a_mode() -> None:
    mode = {'key': 'field.fuel_capacity'}
    rule = FieldRule(lambda: mode['key'])
    assert find_issue('0', rule).field_key == 'field.fuel_capacity'
    mode['key'] = 'field.fuel_capacity_mass'
    assert find_issue('0', rule).field_key == 'field.fuel_capacity_mass'


# --- the validator: when it marks and when it stays quiet ----------------------------------------------------

class FakeEntry:
    def __init__(self, state='normal', focused=True):
        self.handlers, self.states, self.after_calls, self.cancelled, self.idle = {}, [], [], [], []
        self._state, self.focused = state, focused

    def bind(self, event, handler, add=None):
        self.handlers[event] = handler

    def cget(self, option):
        return self._state

    def after(self, ms, function):
        self.after_calls.append((ms, function))
        return f'timer{len(self.after_calls)}'

    def after_idle(self, function):
        self.idle.append(function)

    def after_cancel(self, timer):
        self.cancelled.append(timer)

    def state(self, flags):
        self.states.append(flags)

    def focus_get(self):
        return self if self.focused else None


class FakeVar:
    def __init__(self, value=''):
        self.value, self.callbacks = value, []

    def get(self):
        return self.value

    def trace_add(self, mode, callback):
        self.callbacks.append(callback)

    def set(self, value):
        self.value = value
        for callback in self.callbacks:
            callback()


def make(rule=None, text='', **options):
    entry, variable = FakeEntry(**options), FakeVar(text)
    with patch('ui.widgets.inline_validation.Tooltip') as tooltip:
        validator = InlineValidator(entry, variable, rule or FieldRule('field.flow_rate'), Translator('tr').translate)
    return validator, entry, variable, tooltip.return_value


def type_text(entry, variable, text):
    entry.handlers['<Key>']()
    variable.set(text)
    entry.handlers['<KeyRelease>']()


def rest(entry):
    entry.after_calls[-1][1]()


def test_wrong_text_is_marked_when_typing_rests_and_the_reason_is_shown() -> None:
    validator, entry, variable, hint = make()
    type_text(entry, variable, 'abc')
    assert entry.states == [] and entry.after_calls[-1][0] == PAUSE_MS
    rest(entry)
    assert entry.states[-1] == ['invalid'] and validator.issue.code == 'valid_number'
    hint.show_now.assert_called_once()


def test_correct_text_clears_the_mark_at_once() -> None:
    validator, entry, variable, hint = make()
    type_text(entry, variable, 'abc')
    rest(entry)
    type_text(entry, variable, '12,5')
    assert entry.states[-1] == ['!invalid'] and validator.issue is None
    hint.hide.assert_called()


def test_a_field_nobody_typed_in_stays_neutral() -> None:
    validator, entry, variable, hint = make()
    entry.handlers['<FocusOut>']()
    assert 'invalid' not in [flag for flags in entry.states for flag in flags]
    assert validator.issue is None


def test_a_typed_field_that_is_emptied_is_required() -> None:
    validator, entry, variable, hint = make()
    type_text(entry, variable, '5')
    type_text(entry, variable, '')
    rest(entry)
    assert validator.issue.code == 'required'


def test_a_value_set_by_the_program_resets_the_mark() -> None:
    validator, entry, variable, hint = make()
    type_text(entry, variable, 'abc')
    rest(entry)
    variable.set('1')  # loading a project or a clear button, not typing
    assert entry.states[-1] == ['!invalid'] and validator.issue is None
    variable.set('')
    assert validator.issue is None


def test_leaving_the_entry_marks_without_waiting_and_without_a_hint() -> None:
    validator, entry, variable, hint = make()
    type_text(entry, variable, 'abc')
    timer = f'timer{len(entry.after_calls)}'
    entry.handlers['<FocusOut>']()
    assert timer in entry.cancelled
    assert entry.states[-1] == ['invalid']
    hint.hide.assert_called()
    hint.show_now.assert_not_called()


def test_tabbing_away_does_not_leave_the_entry_in_typing_mode() -> None:
    validator, entry, variable, hint = make()
    entry.handlers['<Key>']()  # Tab pressed here, released in the next entry
    entry.handlers['<FocusOut>']()
    variable.set('')  # the program clears the field later (project switch)
    assert validator.issue is None and not entry.after_calls
    variable.set('abc')
    assert validator.issue is None


def test_pasting_counts_as_typing() -> None:
    validator, entry, variable, hint = make()
    entry.handlers['<<Paste>>']()
    variable.set('abc')
    assert entry.after_calls  # a check is scheduled
    for function in entry.idle:
        function()
    variable.set('abc')  # now a program write
    assert validator.issue is None


def test_a_rule_that_does_not_apply_or_a_disabled_entry_is_never_marked() -> None:
    validator, entry, variable, hint = make(FieldRule('field.bend_radius', active=lambda: False))
    type_text(entry, variable, 'abc')
    assert validator.issue is None and entry.states[-1] == ['!invalid']
    validator, entry, variable, hint = make(state='disabled')
    type_text(entry, variable, 'abc')
    assert validator.issue is None


def test_the_reason_is_the_calculations_message_in_the_active_language() -> None:
    validator, entry, variable, hint = make()
    assert validator.message() == ''
    type_text(entry, variable, '0')
    rest(entry)
    assert validator.message() == TR['validation.greater_than_zero'].format(field_name=TR['field.flow_rate'])


def test_destroying_the_entry_cancels_a_pending_check() -> None:
    validator, entry, variable, hint = make()
    type_text(entry, variable, 'abc')
    entry.handlers['<Destroy>']()
    assert entry.cancelled


def test_attach_rules_skips_fields_without_an_entry() -> None:
    with patch('ui.widgets.inline_validation.Tooltip'):
        found = attach_rules({'a': FakeEntry()}, {'a': FakeVar(), 'b': FakeVar()},
                             {'a': FieldRule('field.flow_rate'), 'b': FieldRule('field.flow_rate')}, Translator('tr').translate)
    assert set(found) == {'a'}


def test_a_tooltip_can_take_its_text_from_a_function_and_shows_nothing_when_it_is_empty() -> None:
    shown = {'text': 'neden'}
    with patch('ui.widgets.tooltip.tk.Toplevel'), patch('ui.widgets.tooltip.ttk.Label') as label:
        tooltip = Tooltip(MagicMock(), lambda: shown['text'])
        tooltip.show_now()
        assert label.call_args.kwargs['text'] == 'neden'
        label.reset_mock()
        shown['text'] = ''
        tooltip.show_now()
        label.assert_not_called()


# --- the marks use the calculations' own limits (a mark may never contradict Hesapla) --------------------------

def calculation_issue(call):
    try:
        call()
    except ValidationError as error:
        return error.issue.code, error.issue.field_key
    return None


def check_rule(rule, call_with, values=('0', '-1', '0,5', '2', 'abc', '')):
    for text in values:
        try:
            number = float(text.replace(',', '.'))
        except ValueError:
            continue  # unparsable text is rejected by the shared parser itself
        assert pair(text, rule) == calculation_issue(lambda: call_with(number)), (rule.field_key, text)


needs_real_page_class = pytest.mark.skipif(not hasattr(PipeDesignPage, '_input_rules'), reason='page classes are mocked without a display')


@needs_real_page_class
def test_pipe_rules_match_the_diameter_and_wall_validation() -> None:
    rules = PipeDesignPage._input_rules(SimpleNamespace(_selected_bend_mode_code=lambda: 'MANUAL'))
    check_rule(rules['q'], lambda n: validate_diameter_input(PipeDiameterInput(n, 2.0)))
    check_rule(rules['v'], lambda n: validate_diameter_input(PipeDiameterInput(120.0, n)))
    base = {'da': 168.3, 'pc': 16.0, 'rp': 170.0, 'sf': 1.8, 'wf': 1.0, 'c': 1.0, 'r': 500.0}
    for key in base:
        def wall(number, key=key):
            values = {**base, key: number}
            validate_wall_input(WallThicknessInput(values['da'], values['pc'], values['rp'], values['sf'], values['wf'],
                                                   values['c'], True, values['r']))
        check_rule(rules[key], wall)


@needs_real_page_class
def test_the_bend_radius_is_checked_only_for_a_manual_radius() -> None:
    for code, applies in (('MANUAL', True), ('D3', False), ('NO_BEND', False)):
        rules = PipeDesignPage._input_rules(SimpleNamespace(_selected_bend_mode_code=lambda code=code: code))
        assert rules['r'].active() is applies


def test_discharge_rules_match_the_head_loss_validation() -> None:
    rules = discharge_head_loss_page.INPUT_RULES
    base = {'d': 100.0, 'q': 120.0, 'nu': 3e-6, 'l': 50.0, 'k': 0.05, 'h': 10.0}
    for key in base:
        def validate(number, key=key):
            values = {**base, key: number}
            DischargeHeadLossCalculator._validate_input(DischargeHeadLossInput(
                values['d'], values['q'], values['nu'], values['l'], values['k'], values['h'], []))
        check_rule(rules[key], validate)


def test_suction_rules_match_the_hydraulic_and_enpy_validation() -> None:
    suction, discharge = suction_npsh_page.INPUT_RULES, discharge_head_loss_page.INPUT_RULES
    for suction_key, discharge_key in (('diameter', 'd'), ('flow', 'q'), ('viscosity', 'nu'), ('length', 'l'), ('roughness', 'k')):
        assert (suction[suction_key].field_key, suction[suction_key].minimum) == (discharge[discharge_key].field_key, discharge[discharge_key].minimum)
    base = {'pressure': 101325.0, 'vapour': 1000.0, 'density': 838.0, 'height': 1.5}
    for key in base:
        def validate(number, key=key):
            values = {**base, key: number}
            SuctionNPSHService._validate_enpy_values(values['pressure'], values['vapour'], values['density'], values['height'], None)
        check_rule(suction[key], validate)
    assert find_issue('', suction['required']) is None and find_issue('3,5', suction['required']) is None


def test_transfer_rules_match_the_design_and_115_validation() -> None:
    design = transfer_pump_design.INPUT_RULES
    check_rule(design['volume'], lambda n: TransferPumpDesignInput(transfer_volume_m3=n, target_transfer_time_h=4.0))
    check_rule(design['target_time'], lambda n: TransferPumpDesignInput(transfer_volume_m3=480.0, target_transfer_time_h=n))
    scenario = transfer_discharge_scenario.INPUT_RULES
    check_rule(scenario['volume'], lambda n: calculate_discharge_115(n, 120.0))
    check_rule(scenario['nominal'], lambda n: calculate_discharge_115(480.0, n))


# --- wiring ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('path,needle', [
    ('ui/pages/pipe_design_page.py', 'attach_rules(self._entries, self._fields, self._input_rules()'),
    ('ui/pages/discharge_head_loss_page.py', 'attach_rules({**self._entries,"k":self._roughness_entry},self._fields,INPUT_RULES'),
    ('ui/pages/suction_npsh_page.py', 'attach_rules(entries, self._fields, INPUT_RULES'),
    ('ui/pages/transfer_pump_design.py', 'attach_rules(self._entry_widgets, self._fields, INPUT_RULES'),
    ('ui/pages/transfer_pump_page.py', 'attach_rules({"capacity": self._capacity_entry}'),
    ('ui/widgets/transfer_discharge_scenario.py', 'attach_rules(self.entries,self.fields,INPUT_RULES')])
def test_every_numeric_page_attaches_its_rules(path, needle) -> None:
    assert needle in (ROOT / path).read_text(encoding='utf-8')


@pytest.mark.parametrize('path', ['ui/theme/styles.py', 'ui/theme/pipe_pilot.py', 'ui/theme/module_visuals.py'])
def test_the_entry_styles_know_the_invalid_state(path) -> None:
    source = (ROOT / path).read_text(encoding='utf-8')
    assert 'invalid' in source and 'ERROR_SURFACE' in source
