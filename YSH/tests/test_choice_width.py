"""Boxes in the top band and in the project settings fit their longest choice instead of filling the window."""
from __future__ import annotations

from ui.widgets.choice_width import choice_width


def test_a_box_fits_its_longest_choice_with_a_little_room() -> None:
    assert choice_width(["NATO F-76", "x" * 30]) == 32


def test_short_choices_still_get_a_usable_box() -> None:
    assert choice_width(["AISI 316L"]) == 24
    assert choice_width([]) == 24


def test_a_very_long_choice_cannot_stretch_the_box_across_the_window() -> None:
    assert choice_width(["x" * 200]) == 52
    assert choice_width(["x" * 200], high=46) == 46
