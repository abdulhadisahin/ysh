"""Library lists: headings are never cut, long texts give way before a column leaves the window."""
from __future__ import annotations

import pytest

from ui.widgets import tree_columns
from ui.widgets.tree_columns import COLUMN_MARGIN, fit_tree_columns, plan_widths


def test_a_tree_with_room_keeps_what_the_content_wants_and_the_first_column_takes_the_rest():
    desired = {'name': 300, 'value': 120, 'source': 420}
    floors = {'name': 230, 'value': 100, 'source': 150}
    assert plan_widths(desired, floors, None) == desired and plan_widths(desired, floors, 1) == desired
    wide = plan_widths(desired, floors, 1000)
    assert sum(wide.values()) == 1000 and wide['value'] == 120 and wide['source'] == 420


def test_a_narrow_tree_cuts_the_columns_with_the_most_slack_first_and_never_below_a_floor():
    desired = {'name': 300, 'value': 120, 'source': 420}
    floors = {'name': 230, 'value': 100, 'source': 150}
    tight = plan_widths(desired, floors, 700)
    assert sum(tight.values()) == 700 and tight['value'] == 120 and tight['source'] < 420
    assert all(tight[name] >= floors[name] for name in tight)
    tightest = plan_widths(desired, floors, 450)  # the floors alone do not fit: scroll, never hide
    assert tightest == floors


@pytest.mark.parametrize('available', [150, 480, 520, 640, 800, 1400])
def test_the_plan_never_leaves_the_window_unless_the_floors_force_it(available):
    desired = {'a': 260, 'b': 90, 'c': 190, 'd': 420, 'e': 100}
    floors = {'a': 150, 'b': 60, 'c': 120, 'd': 150, 'e': 70}
    widths = plan_widths(desired, floors, available)
    assert sum(widths.values()) == max(available, sum(floors.values()))
    assert all(widths[name] >= floors[name] for name in widths)


class _Font:
    def __init__(self, *_args, **_kwargs):
        pass

    def measure(self, text):
        return 7 * len(text)


class _Tree:
    def __init__(self, headings, rows, width):
        self.headings, self.rows, self.width = headings, rows, width
        self.columns, self.bound = {}, []

    def heading(self, column, _option):
        return self.headings[column]

    def get_children(self):
        return range(len(self.rows))

    def set(self, item, column):
        return self.rows[item][column]

    def column(self, column, **options):
        self.columns.setdefault(column, {}).update(options)

    def winfo_width(self):
        return self.width

    def bind(self, sequence, command, add=None):
        self.bound.append((sequence, command))


def test_fitted_tree_keeps_each_heading_whole_and_resizes_with_the_window(monkeypatch):
    monkeypatch.setattr(tree_columns.tkfont, 'Font', _Font)
    tree = _Tree({'standard': 'Standart', 'dn': 'DN', 'rule': 'Kaynak Aralığı / Referans'},
                 [{'standard': 'ASME B36.19M SC', 'dn': '25', 'rule': 'TL Kısım 107'}] * 190, 1200)
    fit_tree_columns(tree, {'standard': 150, 'dn': 60, 'rule': 100})
    heading = 7 * len('Kaynak Aralığı / Referans') + COLUMN_MARGIN
    assert tree.columns['rule']['minwidth'] >= heading  # the heading is never cut, whatever the window does
    assert tree.columns['standard']['width'] >= 7 * len('ASME B36.19M SC') + COLUMN_MARGIN
    assert [sequence for sequence, _ in tree.bound] == ['<Configure>']
    fit_tree_columns(tree, {'standard': 150, 'dn': 60, 'rule': 100})  # a refill does not bind twice
    assert len(tree.bound) == 1
    narrow = type('Event', (), {'width': 330})()
    tree.bound[0][1](narrow)
    assert sum(item['width'] for item in tree.columns.values()) <= 330 or all(
        item['width'] == item['minwidth'] for item in tree.columns.values())
