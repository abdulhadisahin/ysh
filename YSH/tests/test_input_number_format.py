"""Numbers shown in entry fields and labels use a decimal comma; typed input stays tolerant."""

import pytest

from engineering.input_parsing import parse_engineering_float
from ui.formatting import format_input_number


@pytest.mark.parametrize('value,expected', [
    (139.7, '139,7'), (16.0, '16,0'), (0.0015, '0,0015'), (1e-05, '1e-05'), (3, '3'),
    ('139.7', '139,7'), ('139,7', '139,7'), (' 1.80 ', '1,80'), ('', ''), (None, ''),
    ('abc', 'abc'), ('1.234,5', '1.234,5'), ('P235', 'P235'),
    ('.123', '0,123'), (',5', '0,5'), ('-.5', '-0,5'),
])
def test_format_input_number(value, expected):
    assert format_input_number(value) == expected


@pytest.mark.parametrize('value', [139.7, 16.0, 0.0015, 190.0, 68.0])
def test_displayed_text_parses_back_to_the_same_number(value):
    assert parse_engineering_float(format_input_number(value), field_name='x') == value


def test_dot_and_comma_input_are_both_accepted():
    assert parse_engineering_float('1.5', field_name='x') == parse_engineering_float('1,5', field_name='x') == 1.5
