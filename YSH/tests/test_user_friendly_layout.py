"""Calmer pages: tab marks, one-line context, compact pipe source and the folded Advanced inputs."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from i18n.translator import Translator
from ui.main_window import COMBINED_WORD_STAGES, TAB_DONE_MARK, TAB_OPEN_MARK, MainWindow
from ui.widgets.advanced_group import AdvancedGroup

NEW_KEYS = (
    'context.line.fluid', 'context.line.material', 'context.line.source', 'context.line.linked',
    'context.line.override', 'context.line.none', 'disclosure.change_open',
    'disclosure.change_close', 'disclosure.advanced_open', 'disclosure.advanced_close',
    'discharge.pipe.goto', 'advanced.roughness_summary', 'advanced.roughness_summary_manual',
    'context.line.fluid_missing', 'engineering.action_detail', 'engineering.material_hint',
)


def test_new_texts_exist_in_both_languages() -> None:
    assert all(key in TR and key in EN for key in NEW_KEYS)
    assert '{source}' in TR['advanced.roughness_summary'] and '{source}' in EN['advanced.roughness_summary']
    assert '{material}' not in TR['advanced.roughness_summary_manual']


def test_the_band_buttons_say_what_they_change() -> None:
    """The opening button names the choice, its closing twin repeats the word, and the three ways of changing it are named by what they do."""
    assert 'selection' in EN['disclosure.change_open'] and 'selection' in EN['disclosure.change_close']
    assert TR['disclosure.change_open'] == 'Seçimi değiştir ▸' and TR['disclosure.change_close'] == 'Seçimi gizle ▾'
    assert TR['engineering.edit_project'] == 'Proje ayarlarını düzenle'
    assert TR['engineering.edit_module'] == 'Yalnızca bu hesap için değiştir'
    assert TR['engineering.use_project'] == 'Projedeki seçime dön'
    assert TR['engineering.edit_project'] != TR['engineering.use_project']  # the two used to read almost alike


# --- tab marks -------------------------------------------------------------------------------------------

def step(identifier):
    return SimpleNamespace(step_id=identifier)


class Page(SimpleNamespace):
    def _formula_steps(self):
        return self.steps


def tab_window(snapshots, pages, **extra):
    shown = {}
    host = SimpleNamespace(set_page_title=lambda key, title: shown.__setitem__(key, title))
    window = SimpleNamespace(_stage_snapshots=snapshots, _pages=pages, _page_host=host, _translate=Translator('tr').translate,
                             _tab_titles_shown=None, _tab_status_job='pending', **extra)
    return window, shown


def test_a_tab_is_open_until_its_stage_result_is_still_displayed() -> None:
    snapshots = {('pipe_design', 'diameter'): SimpleNamespace(formula_steps=(step('a'), step('b')))}
    page = Page(steps=(step('a'), step('b'), step('c')))
    window, _ = tab_window(snapshots, {'pipe_design': page})
    assert MainWindow._tab_mark(window, 'pipe_design') == TAB_DONE_MARK
    page.steps = (step('a'),)  # the page no longer shows the frozen result
    assert MainWindow._tab_mark(window, 'pipe_design') == TAB_OPEN_MARK
    page.steps = (step('a'), step('b'))
    page._engineering_context_stale = True
    assert MainWindow._tab_mark(window, 'pipe_design') == TAB_OPEN_MARK


def test_a_tab_without_any_snapshot_is_open_and_other_pages_carry_no_mark() -> None:
    window, _ = tab_window({}, {'pipe_design': Page(steps=())})
    assert MainWindow._tab_mark(window, 'pipe_design') == TAB_OPEN_MARK
    assert MainWindow._tab_mark(window, 'fire_workspace') == ''


def test_a_page_that_cannot_report_its_state_never_breaks_the_tab_title() -> None:
    class Broken(SimpleNamespace):
        def _formula_steps(self):
            raise RuntimeError('page is rebuilding')
    snapshots = {('pipe_design', 'diameter'): SimpleNamespace(formula_steps=(step('a'),))}
    window, _ = tab_window(snapshots, {'pipe_design': Broken()})
    assert MainWindow._tab_mark(window, 'pipe_design') == TAB_OPEN_MARK


def test_refresh_rewrites_only_captions_whose_mark_changed() -> None:
    snapshots = {('pipe_design', 'diameter'): SimpleNamespace(formula_steps=(step('a'),))}
    page = Page(steps=(step('a'),))
    window, shown = tab_window(snapshots, {'pipe_design': page, 'transfer_pump': SimpleNamespace(_design_panel=SimpleNamespace(_last_result=None), _empirical_v2_result=None)})
    MainWindow._refresh_tab_marks(window)
    assert shown['pipe_design'] == TAB_DONE_MARK + TR['page.pipe.tab']
    assert shown['transfer_pump'] == TAB_OPEN_MARK + TR['page.transfer.tab']
    assert window._tab_status_job is None
    shown.clear()
    MainWindow._refresh_tab_marks(window)
    assert shown == {}  # nothing changed, nothing rewritten
    page.steps = ()
    MainWindow._refresh_tab_marks(window)
    assert shown == {'pipe_design': TAB_OPEN_MARK + TR['page.pipe.tab']}


def test_edits_schedule_one_refresh_not_one_per_keystroke() -> None:
    calls = []
    root = SimpleNamespace(after=lambda delay, callback: calls.append(delay) or 'job')
    window = SimpleNamespace(_root=root, _tab_status_job=None)
    for _ in range(5):
        MainWindow._schedule_tab_status(window)
    assert calls == [300] and window._tab_status_job == 'job'


def test_every_module_with_a_tab_mark_has_its_stages_listed() -> None:
    modules = {module for module, _stage in COMBINED_WORD_STAGES}
    assert modules == {'pipe_design', 'transfer_pump', 'discharge_head_loss', 'suction_npsh'}


# --- folded Advanced inputs ------------------------------------------------------------------------------

def folded_group(summary=lambda: 'Pürüzlülük: Standart'):
    widgets = tuple(MagicMock() for _ in range(3))
    # The group builds its button and label from ttk; real Tk would create real widgets here, so ttk is replaced
    # explicitly and the tests behave the same with a real display, a stub or none.
    with patch('ui.widgets.advanced_group.ttk') as fake_ttk:
        fake_ttk.Button.side_effect = lambda *args, **kwargs: MagicMock()
        fake_ttk.Label.side_effect = lambda *args, **kwargs: MagicMock()
        group = AdvancedGroup(MagicMock(), 4, Translator('tr').translate, widgets, summary)
    return group, widgets


def test_advanced_group_starts_folded_and_keeps_a_summary_in_view() -> None:
    group, widgets = folded_group()
    assert all(widget.grid_remove.called and not widget.grid.called for widget in widgets)
    assert group.button.configure.call_args.kwargs['text'] == TR['disclosure.advanced_open']
    assert group.summary_label.configure.call_args.kwargs['text'] == 'Pürüzlülük: Standart'


def test_advanced_group_opens_and_closes_without_touching_values() -> None:
    group, widgets = folded_group()
    group.toggle()
    assert group.expanded and all(widget.grid.called for widget in widgets)
    assert group.button.configure.call_args.kwargs['text'] == TR['disclosure.advanced_close']
    assert group.summary_label.configure.call_args.kwargs['text'] == ''  # the values themselves are showing
    group.toggle()
    assert not group.expanded and group.summary_label.configure.call_args.kwargs['text'] == 'Pürüzlülük: Standart'


def test_a_failing_summary_never_breaks_the_page() -> None:
    def broken():
        raise ValueError('page is rebuilding')
    group, _ = folded_group(broken)
    assert group.summary_label.configure.call_args.kwargs['text'] == ''
    assert group.summary_label.grid_remove.called


def widget_classes_or_skip() -> None:
    """These tests build widget objects without a display; a blanket MagicMock tk stub has no real classes."""
    from tkinter import ttk
    if isinstance(ttk.Frame, MagicMock):
        pytest.skip('widget classes are mocks in this stub')


# --- one-line context ------------------------------------------------------------------------------------

def context_panel(fluid='NATO F-76', material='AISI 316L', stale=False, operating=True):
    widget_classes_or_skip()
    from ui.widgets.engineering_page_context import EngineeringPageContext
    panel = EngineeringPageContext.__new__(EngineeringPageContext)
    link = SimpleNamespace(stale=stale)
    panel.controller = SimpleNamespace(links={'suction_npsh': {'density': link}}, window=SimpleNamespace(_translate=Translator('tr').translate))
    panel.module = 'suction_npsh'
    panel.fluid_box, panel.material_box = MagicMock(), MagicMock()
    panel.fluid_box.get.return_value, panel.material_box.get.return_value = fluid, material
    panel.context_line, panel.edit_toggle, panel.editor = MagicMock(), MagicMock(), MagicMock()
    panel._editor_open = False
    if operating:
        panel.operating, panel.guidance = MagicMock(), MagicMock()  # the project-fluid button lives in the editor's own row
    return panel


def line_text(panel) -> str:
    return panel.context_line.configure.call_args.kwargs['text']


def test_the_context_line_names_fluid_pipe_and_source() -> None:
    panel = context_panel()
    tr = panel.controller.window._translate
    panel._refresh_line(tr, 'linked')
    assert line_text(panel) == 'Akışkan: NATO F-76  ·  Boru: AISI 316L  ·  Kaynak: proje ayarları'
    panel._refresh_line(tr, 'override')
    assert line_text(panel).endswith('Kaynak: bu hesaba özel')


def test_an_empty_choice_reads_as_not_selected() -> None:
    panel = context_panel(fluid='', material='  ')
    panel._refresh_line(panel.controller.window._translate, 'none')
    assert line_text(panel) == 'Akışkan: seçilmedi  ·  Boru: seçilmedi  ·  Kaynak: seçilmedi'


def test_the_choices_open_on_request_and_close_again() -> None:
    panel = context_panel()
    panel._apply_editor_visibility()
    assert panel.editor.grid_remove.called and not panel.editor.grid.called
    assert panel.edit_toggle.configure.call_args.kwargs['text'] == TR['disclosure.change_open']
    panel._toggle_editor()
    assert panel.editor.grid.called and panel._editor_open
    assert panel.edit_toggle.configure.call_args.kwargs['text'] == TR['disclosure.change_close']
    assert panel.guidance.grid.called
    panel._toggle_editor()
    assert panel.guidance.grid_remove.called


def test_a_pending_update_or_keep_decision_keeps_its_explanation_in_view() -> None:
    panel = context_panel(stale=True)
    panel._apply_editor_visibility()
    assert panel.editor.grid_remove.called  # the choices stay folded...
    assert panel.guidance.grid.called  # ...but the decision's help does not


def test_a_page_without_fluid_controls_only_folds_the_editor() -> None:
    panel = context_panel(operating=False)
    panel._toggle_editor()
    assert panel.editor.grid.called


# --- compact pipe source ---------------------------------------------------------------------------------

def source_panel(pending=False):
    widget_classes_or_skip()
    from ui.pages.discharge_pipe_source import DischargePipeSourcePanel
    panel = DischargePipeSourcePanel.__new__(DischargePipeSourcePanel)
    panel._translate = Translator('tr').translate
    panel._editor, panel._goto_button = MagicMock(), MagicMock()
    panel._pending_link = pending
    return panel


def test_without_a_pipe_design_result_the_card_points_to_the_next_step() -> None:
    panel = source_panel()
    panel._apply_editor(False)
    assert panel._editor.grid_remove.called and not panel._editor.grid.called
    assert panel._goto_button.grid.called


def test_with_results_the_manual_or_linked_choice_is_always_shown() -> None:
    """Reported on the hand test: linking meant first pressing 'Değiştir', then choosing 'Bağlı'. Nothing is hidden now."""
    for pending in (False, True):
        panel = source_panel(pending=pending)
        panel._apply_editor(True)
        assert panel._editor.grid.called and not panel._editor.grid_remove.called
        assert panel._goto_button.grid_remove.called


def test_the_strip_is_captioned_pipe_and_has_no_hide_button() -> None:
    import inspect
    widget_classes_or_skip()
    from ui.pages import discharge_pipe_source
    text = inspect.getsource(discharge_pipe_source.DischargePipeSourcePanel)
    assert '_toggle' not in text and 'disclosure.change' not in text and '_editor_open' not in text
    assert TR['discharge.pipe.section'] == 'Boru'


def test_the_shortcut_asks_the_window_to_show_pipe_design() -> None:
    panel = source_panel()
    panel.event_generate = MagicMock()
    panel._goto_pipe_design()
    panel.event_generate.assert_called_once_with('<<YSHShowPipeDesign>>', when='tail')


# --- Hesapla must not be refused over a fluid the page cannot offer ---------------------------------------

F76_ID = 'f76-id'


def calc_panel(monkeypatch, *, box, listed=True, hydraulic=False, select_error=None, context_fluid=F76_ID):
    widget_classes_or_skip()
    from ui.widgets import engineering_page_context as module
    from ui.widgets.engineering_page_context import EngineeringPageContext
    shown, calls = [], SimpleNamespace(select=[], bound=[])
    monkeypatch.setattr(module, 'messagebox', SimpleNamespace(showerror=lambda title, text, parent=None: shown.append(text)))

    def select_fluid(name, fluid_id, temperature, salinity, pressure):
        calls.select.append(fluid_id)
        if select_error:
            raise ValueError(select_error)

    panel = EngineeringPageContext.__new__(EngineeringPageContext)
    panel.module = 'discharge_head_loss'
    panel.operating = MagicMock()
    panel.fluid_box = MagicMock()
    panel.fluid_box.get.return_value = box
    panel.fluid_choices = {'NATO F-76 Naval Distillate': F76_ID} if listed else {}
    panel.conditions = {name: SimpleNamespace(get=lambda: '') for name in ('temperature', 'salinity', 'pressure')}
    panel.controller = SimpleNamespace(
        family=lambda: 'fuel', hydraulic_modules={'discharge_head_loss'} if hydraulic else set(), select_fluid=select_fluid,
        _apply_module_context=lambda name, fluid_only: calls.bound.append((name, fluid_only)),
        context_for=lambda name: SimpleNamespace(fluid=object() if context_fluid else None, fluid_id=context_fluid),
        window=SimpleNamespace(_translate=Translator('tr').translate))
    return panel, shown, calls


def test_a_listed_fluid_is_applied_before_calculating(monkeypatch) -> None:
    panel, shown, calls = calc_panel(monkeypatch, box='NATO F-76 Naval Distillate')
    assert panel._apply_fluid() is True
    assert calls.select == [F76_ID] and not shown


def test_a_project_fluid_missing_from_the_list_does_not_block_the_calculation(monkeypatch) -> None:
    panel, shown, calls = calc_panel(monkeypatch, box='Eski akışkan adı', listed=True)
    assert panel._apply_fluid() is True
    assert calls.select == [] and not shown  # nothing to bind, and no refusal
    assert calls.bound == [('discharge_head_loss', True)]  # typed density and viscosity are used as entered
    assert 'discharge_head_loss' in panel.controller.hydraulic_modules


def test_the_manual_path_binds_the_page_only_once(monkeypatch) -> None:
    panel, _, calls = calc_panel(monkeypatch, box='Seçilmedi', hydraulic=True, context_fluid=None)
    assert panel._apply_fluid() is True
    assert calls.bound == []


def test_a_fluid_the_project_cannot_use_says_so(monkeypatch) -> None:
    panel, shown, _ = calc_panel(monkeypatch, box='NATO F-76 Naval Distillate', select_error='Incompatible fluid')
    assert panel._apply_fluid() is False
    assert shown == [TR['engineering.fluid_required']]


def test_any_other_refusal_names_its_reason(monkeypatch) -> None:
    panel, shown, _ = calc_panel(monkeypatch, box='NATO F-76 Naval Distillate', select_error='Unsupported module override')
    assert panel._apply_fluid() is False
    assert shown[0].startswith(TR['engineering.action_unavailable'])
    assert shown[0].endswith('Ayrıntı: Unsupported module override')


def test_the_context_line_flags_a_fluid_that_is_not_in_the_list(monkeypatch) -> None:
    panel, _, _ = calc_panel(monkeypatch, box='Eski akışkan adı')
    panel.fluid_choices = {'Başka akışkan': 'other-id'}
    panel.context_line, panel.material_box = MagicMock(), MagicMock()
    panel.material_box.get.return_value = 'AISI 316L'
    tr = panel.controller.window._translate
    panel._refresh_line(tr, 'linked')
    assert line_text(panel).startswith('Akışkan: Eski akışkan adı (listede yok)  ·  Boru: AISI 316L')
    panel.fluid_box.get.return_value = 'NATO F-76 Naval Distillate'
    panel.fluid_choices = {'NATO F-76 Naval Distillate': F76_ID}
    panel._refresh_line(tr, 'linked')
    assert '(listede yok)' not in line_text(panel)


def test_advanced_group_expand_opens_once_and_is_idempotent() -> None:
    group, widgets = folded_group()
    group.expand()
    assert group.expanded and all(widget.grid.called for widget in widgets)
    calls = [widget.grid.call_count for widget in widgets]
    group.expand()
    assert group.expanded and [widget.grid.call_count for widget in widgets] == calls
