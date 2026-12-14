"""Transfer tab: two mode cards, the folded reference ships, notes in the result cards, and no link to other tabs."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from core.factory_defaults import FACTORY_SHIPS
from engineering.transfer_pump.v2_models import TransferPumpMode
from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from i18n.translator import Translator
from ui.widgets.advanced_group import AdvancedGroup

from .test_user_friendly_layout import widget_classes_or_skip

ROOT = Path(__file__).resolve().parents[1]

NEW_KEYS = (
    'transfer.mode.card.DESIGN', 'transfer.mode.card.EMPIRICAL', 'transfer.design.note', 'transfer.empirical.note',
    'transfer.references.fold_open', 'transfer.references.fold_close',
    'transfer.references.summary_factory', 'transfer.references.summary_custom',
)


def test_texts_exist_in_both_languages_and_the_old_help_paragraphs_are_gone() -> None:
    assert all(key in TR and key in EN for key in NEW_KEYS)
    assert '{count}' in TR['transfer.references.summary_factory'] and '{count}' in EN['transfer.references.summary_custom']
    assert not any(key.startswith('transfer.mode.help') for key in (*TR, *EN))
    assert TR['transfer.design.inputs'] == 'TASARIM GİRDİLERİ' and TR['transfer.design.results'] == 'TASARIM SONUCU'
    assert TR['transfer.design.note'] == 'Varsayılan tasarım marjı uygulanmaz.'


# --- the card selector -----------------------------------------------------------------------------------

def cards_widget(selected: int = 0):
    widget_classes_or_skip()
    from ui.widgets.mode_cards import ModeCards
    chosen: list[int] = []
    widget = ModeCards.__new__(ModeCards)
    widget._on_select = chosen.append
    widget._selected, widget._hover, widget._focused, widget._stacked = selected, None, None, None
    widget._cards = tuple(SimpleNamespace(edge=MagicMock(), accent=MagicMock(), body=MagicMock(), title=MagicMock(), hint=MagicMock())
                          for _ in range(2))
    widget.columnconfigure = MagicMock()
    return widget, chosen


def style_of(part) -> str:
    return part.configure.call_args.kwargs['style']


def test_the_chosen_card_is_marked_and_the_other_is_not() -> None:
    widget, _ = cards_widget(selected=1)
    widget._paint()
    first, second = widget._cards
    assert style_of(first.edge) == 'ModeCardEdge.TFrame' and style_of(second.edge) == 'ModeCardEdgeSelected.TFrame'
    assert style_of(second.body) == 'ModeCardBodySelected.TFrame' and style_of(first.title) == 'ModeCardTitle.TLabel'
    assert style_of(second.accent) == 'ModeCardAccentSelected.TFrame'


def test_hover_and_focus_outline_an_unchosen_card_but_never_hide_the_choice() -> None:
    widget, _ = cards_widget(selected=0)
    widget._set_hover(1)
    assert style_of(widget._cards[1].edge) == 'ModeCardEdgeHover.TFrame'
    assert style_of(widget._cards[0].edge) == 'ModeCardEdgeSelected.TFrame'
    widget._set_hover(None)
    widget._set_focus(1)
    assert style_of(widget._cards[1].edge) == 'ModeCardEdgeHover.TFrame'


def test_choosing_another_card_calls_back_once_and_the_same_card_not_at_all() -> None:
    widget, chosen = cards_widget(selected=0)
    widget._choose(0)
    assert chosen == []
    widget._choose(1)
    assert chosen == [1] and widget.selected == 1
    widget._choose(1)
    assert chosen == [1]


def test_restoring_a_state_selects_without_calling_back() -> None:
    widget, chosen = cards_widget()
    widget.select(1)
    widget.select(7)  # out of range: ignored
    assert widget.selected == 1 and chosen == []


@pytest.mark.parametrize('width,stacked', [(500, True), (700, False), (1, False)])
def test_cards_stack_instead_of_wrapping_when_they_do_not_fit(width: int, stacked: bool) -> None:
    widget, _ = cards_widget()
    widget.winfo_width = lambda: width
    for card in widget._cards:
        card.edge.winfo_reqwidth.return_value = 300  # two cards of 300 and a 10 px gap need 610
    widget._arrange(force=True)
    for index, card in enumerate(widget._cards):
        options = card.edge.grid.call_args.kwargs
        assert (options['row'], options['column']) == ((index, 0) if stacked else (0, index))


# --- the page --------------------------------------------------------------------------------------------

def page_with(**attributes):
    widget_classes_or_skip()
    from ui.pages.transfer_pump_page import TransferPumpPage
    page = TransferPumpPage.__new__(TransferPumpPage)
    page._translate = Translator('tr').translate
    for name, value in attributes.items():
        setattr(page, name, value)
    return page


def record(ship, **changes):
    values = dict(ship_name=ship.name, fuel_capacity_m3=ship.fuel_capacity_m3, pump_capacity_m3h=ship.pump_capacity_m3h, factory_key=ship.key)
    values.update(changes)
    return SimpleNamespace(**values)


def test_the_folded_line_says_factory_list_while_nothing_was_changed() -> None:
    page = page_with(_all_references=[record(ship) for ship in FACTORY_SHIPS])
    assert page._references_summary() == '10 gemi · fabrika listesi'


@pytest.mark.parametrize('change', ['edited', 'added', 'deleted', 'renamed'])
def test_the_folded_line_says_customised_once_the_list_differs(change: str) -> None:
    records = [record(ship) for ship in FACTORY_SHIPS]
    if change == 'edited':
        records[0] = record(FACTORY_SHIPS[0], pump_capacity_m3h=99.0)
    elif change == 'renamed':
        records[0] = record(FACTORY_SHIPS[0], ship_name='Başka ad')
    elif change == 'added':
        records.append(SimpleNamespace(ship_name='Yeni gemi', fuel_capacity_m3=100.0, pump_capacity_m3h=10.0, factory_key=None))
    else:
        records.pop()
    page = page_with(_all_references=records)
    assert page._references_summary() == f'{len(records)} gemi · özelleştirilmiş liste'


def test_both_ways_of_calculating_are_one_line_each_and_the_chosen_one_is_marked() -> None:
    chosen = SimpleNamespace(selected=None, texts=None)
    chosen.select = lambda index: setattr(chosen, 'selected', index)
    chosen.set_texts = lambda options: setattr(chosen, 'texts', list(options))
    page = page_with(_mode_cards=chosen, _calculation_mode=TransferPumpMode.DESIGN)
    page._load_calculation_modes()
    assert chosen.texts == [('Tasarım Kapasitesi', 'Hacim ve süreden gerekli debi'),
                            ('Ampirik Kapasite Tahmini', 'Referans gemilere göre tahmini kapasite')]
    assert chosen.selected == 0
    page._calculation_mode = TransferPumpMode.EMPIRICAL
    page._load_calculation_modes()
    assert chosen.selected == 1


def test_the_reference_section_belongs_to_the_estimate_only() -> None:
    shown = {}

    class Part:
        def __init__(self, name):
            self.name = name
        def grid(self, **_kw): shown[self.name] = True
        def grid_remove(self): shown[self.name] = False

    page = page_with(_mode_cards=SimpleNamespace(select=lambda _i: None), _design_panel=Part('design'), _upper=Part('upper'),
                     _reference_section=Part('references'), _refresh_formula_panel=lambda: None,
                     _calculation_mode=TransferPumpMode.DESIGN)
    page._show_calculation_mode()
    assert shown == {'design': True, 'upper': False, 'references': False}
    page._calculation_mode = TransferPumpMode.EMPIRICAL
    page._show_calculation_mode()
    assert shown == {'design': False, 'upper': True, 'references': True}


def test_choosing_a_card_changes_the_mode_and_marks_the_project_changed() -> None:
    events = []
    page = page_with(_mode_cards=SimpleNamespace(select=lambda _i: None), _design_panel=MagicMock(), _upper=MagicMock(),
                     _reference_section=MagicMock(), _refresh_formula_panel=lambda: None,
                     _calculation_mode=TransferPumpMode.DESIGN, _mark_dirty=lambda: events.append('dirty'))
    page._choose_calculation_mode(1)
    assert page._calculation_mode is TransferPumpMode.EMPIRICAL and events == ['dirty']
    page._choose_calculation_mode(0)
    assert page._calculation_mode is TransferPumpMode.DESIGN and events == ['dirty', 'dirty']


# --- the folded line reuses the Advanced group with its own words ----------------------------------------

def test_the_advanced_group_can_carry_its_own_button_words_and_summary_style() -> None:
    widgets = (MagicMock(),)
    with patch('ui.widgets.advanced_group.ttk') as fake_ttk:
        fake_ttk.Button.side_effect = lambda *a, **k: MagicMock()
        fake_ttk.Label.side_effect = lambda *a, **k: MagicMock()
        group = AdvancedGroup(MagicMock(), 0, Translator('tr').translate, widgets, lambda: '10 gemi · fabrika listesi', columns=2,
                              labels=('transfer.references.fold_open', 'transfer.references.fold_close'),
                              summary_style='TransferPageDescription.TLabel')
    assert fake_ttk.Label.call_args.kwargs['style'] == 'TransferPageDescription.TLabel'
    assert group.button.configure.call_args.kwargs['text'] == 'Referans gemiler ve regresyon ▸'
    assert group.summary_label.configure.call_args.kwargs['text'] == '10 gemi · fabrika listesi'
    group.toggle()
    assert group.button.configure.call_args.kwargs['text'] == 'Referans gemiler ve regresyon ▾'
    assert widgets[0].grid.called


# --- the Transfer result stays on its own tab ------------------------------------------------------------

@pytest.mark.parametrize('page', ['pipe_design_page', 'discharge_head_loss_page', 'suction_npsh_page'])
def test_no_other_calculation_tab_reads_the_transfer_pump_result(page: str) -> None:
    source = (ROOT / 'ui' / 'pages' / f'{page}.py').read_text(encoding='utf-8')
    assert 'transfer_pump' not in source and 'TransferPump' not in source
