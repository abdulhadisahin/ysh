"""System head breakdown: how much of Hs is static height, pipe friction and local losses (presentation only)."""
from __future__ import annotations

import math
from uuid import uuid4

import pytest

from core.head_breakdown import FRICTION, LOCAL, STATIC, head_breakdown
from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR

TEXT_KEYS = ('result.head_breakdown', 'result.head_static', 'result.head_friction', 'result.head_local', 'result.head_share')


def test_the_three_shares_add_up_to_one_and_keep_their_order() -> None:
    shares = head_breakdown(12.0, 1.28, 0.33)
    assert [share.key for share in shares] == [STATIC, FRICTION, LOCAL]
    assert sum(share.fraction for share in shares) == pytest.approx(1.0)
    assert [share.value_m for share in shares] == [12.0, 1.28, 0.33]
    assert shares[0].fraction == pytest.approx(12.0 / 13.61)


def test_a_zero_term_stays_in_the_list_with_a_zero_share() -> None:
    shares = head_breakdown(10.0, 0.0, 0.0)
    assert [share.fraction for share in shares] == [1.0, 0.0, 0.0]


def test_a_rounding_residue_below_zero_counts_as_zero() -> None:
    shares = head_breakdown(-1e-12, 2.0, 1.0)
    assert shares[0].value_m == 0.0 and shares[0].fraction == 0.0


@pytest.mark.parametrize(
    'values',
    [(-0.5, 1.0, 1.0), (1.0, -1.0, 0.0), (0.0, 0.0, 0.0), (math.nan, 1.0, 1.0), (1.0, math.inf, 1.0), (1.0, None, 1.0), (True, 1.0, 1.0), ('3', 1.0, 1.0)],
)
def test_values_that_cannot_be_drawn_give_no_bar(values: tuple[object, ...]) -> None:
    assert head_breakdown(*values) == ()


def test_texts_exist_in_both_languages() -> None:
    assert all(key in TR and key in EN for key in TEXT_KEYS)
    assert '{percent}' in TR['result.head_share'] and '{percent}' in EN['result.head_share']
    assert TR['result.head_share'].startswith('%')


def test_percent_uses_one_decimal_with_a_decimal_comma() -> None:
    from ui.widgets.head_breakdown_bar import percent_text

    assert percent_text(0.882) == '88,2'
    assert percent_text(0.0) == '0,0'
    assert percent_text(1.0) == '100,0'


# --- on the Basma page (Tk: runs on Windows) ---------------------------------------------------------------
from .test_fire_phase5cd_navigation import application, shell  # noqa: E402,F401


def _calculated_page(window):
    assert window._create_project('Head ' + str(uuid4()), '', '', 'fuel')
    page = window._pages['discharge_head_loss']
    page._source_mode = 'manual'
    page._source.set(window._translate('message.manual_source'))
    page._set_source_mode(reset_value=False)
    for key, value in dict(d='100', q='20', nu='4', l='10', k='.015', h='12').items():
        page._fields[key].set(value)
    page._calculate()
    return page


def test_basma_page_shows_the_bar_for_a_current_result_and_hides_it_when_inputs_change(shell) -> None:
    page = _calculated_page(shell)
    bar = page._head_breakdown
    result = page._last_result
    assert bar.winfo_manager() == 'grid'
    assert [share.key for share in bar.shares] == [STATIC, FRICTION, LOCAL]
    assert bar.shares[1].value_m == pytest.approx(result.pipe_friction_loss_m)
    assert bar.shares[2].value_m == pytest.approx(result.local_loss_m)
    assert sum(share.value_m for share in bar.shares) == pytest.approx(result.system_head_m)
    page._fields['q'].set('25')
    assert bar.shares == () and not bar.winfo_manager()


def test_the_legend_names_every_part_in_words_with_value_and_percent(shell) -> None:
    page = _calculated_page(shell)
    texts = [label.cget('text') for label in page._head_breakdown._items.values()]
    assert texts[0].startswith('Statik yükseklik\n12') and ' m · %' in texts[0]
    assert texts[1].startswith('Sürtünme\n') and texts[2].startswith('Lokal kayıplar\n')
