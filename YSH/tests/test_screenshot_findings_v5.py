"""Problems found by looking at the V5 screenshots: cut texts, an English remnant and program keys."""
from __future__ import annotations

from pathlib import Path
import re
from types import SimpleNamespace

import pytest

from engineering.catalog_seeds import PROFILES
from engineering.pipe_design.wall_standards import verified_nominal_walls
from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from i18n.translator import Translator
from ui.dialogs.engineering_library_workspace import record_label
from ui.fluid_labels import is_internal_code
from ui.theme.library_visuals import pane_positions
from ui.widgets.engineering_components import EmptyState


def test_the_cuni_wall_source_is_turkish():
    row, _thicker = verified_nominal_walls('CuNi10Fe', 159, 'seawater', 12)
    assert row.standard == 'EEMUA 234/1 (2016), 16 bar (KME / Wieland kataloğu)'


@pytest.mark.parametrize('profile', PROFILES)
def test_a_rule_set_is_listed_by_its_name(profile):
    label = record_label(SimpleNamespace(code='ENG_' + profile, name=profile), Translator('tr').translate)
    assert label and 'ENG_' not in label and not is_internal_code(label)


def test_a_code_equal_to_the_designation_is_written_once():
    assert record_label(SimpleNamespace(code='P235TR2', designation='P235TR2')) == 'P235TR2'


def test_the_bend_radius_label_is_not_the_symbol_twice():
    assert (TR['field.bend_radius_value'], EN['field.bend_radius_value']) == ('Yarıçap', 'Radius')


def test_the_navigation_pane_takes_the_width_of_its_longest_name_within_a_quarter_of_the_window():
    assert pane_positions(1334, 290)[0] == 290
    assert pane_positions(1334, 100) == pane_positions(1334)
    for width in (960, 1068, 1334, 1900):
        left, second = pane_positions(width, 900)
        assert left <= max(250, round(width * .25)) and second - left >= 320


def test_the_empty_state_text_fits_a_padded_side_panel():
    class Label:
        def configure(self, **options): self.width = options['wraplength']
    source = Path(__file__).resolve().parents[1].joinpath('ui', 'main_window.py').read_text(encoding='utf-8')
    margin = int(re.search(r'text_margin=(\d+)', source).group(1))
    state = SimpleNamespace(_body=Label(), _helper=Label(), _text_margin=margin)
    EmptyState._fit_text(state, SimpleNamespace(width=220))
    assert state._body.width <= 220 - 24 - 24
