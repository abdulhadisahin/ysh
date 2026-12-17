"""Table 8.9: the values match TL's table and the project's material is placed in the right row."""

from __future__ import annotations

import pytest

from engineering.pipe_material_family import FAMILIES
from engineering.turk_loydu_table_8_9 import (
    NOT_COVERED,
    NOT_COVERED_FAMILIES,
    ROW,
    TABLE_8_9_ROWS,
    UNDETERMINED,
    cell_value,
    view_for,
)


def test_table_values_equal_the_turk_loydu_table_cell_for_cell() -> None:
    """Read from TL Chapter 107 (January 2022), Table 8.9 on page 8-18: columns Class I A, B | Class II, III A, B."""
    printed = (
        ("Alaşımsız ve alaşımlı karbon çeliği", "2,7", "1,6", "2,7", "1,8"),
        ("Haddelenmiş ve dövme paslanmaz çelik", "2,4", "1,6", "2,4", "1,8"),
        ("Çelik, akma mukavemeti > 400 N/mm²", "3,0", "1,7", "3,0", "1,8"),
        ("Kır dökme demir", "-", "-", "11,0", "-"),
        ("Nodüler dökme demir", "-", "-", "5,0", "3,0"),
        ("Çelik döküm", "3,2", "-", "4,0", "-"),
    )
    assert tuple((r.material, r.class_i_a, r.class_i_b, r.class_ii_iii_a, r.class_ii_iii_b) for r in TABLE_8_9_ROWS) == printed


def test_cell_values_parse_with_a_decimal_comma_and_dashes_are_empty() -> None:
    assert cell_value("1,8") == 1.8 and cell_value("11,0") == 11.0
    assert cell_value("-") is None


def test_stainless_steel_is_the_second_row_and_the_default_b_marks_class_two_three() -> None:
    view = view_for("STAINLESS", 190.0, 1.8)
    assert (view.status, view.row, view.b_cells, view.b_outside_table) == (ROW, 1, (False, True), False)


def test_class_one_b_is_marked_when_it_is_the_value_in_use() -> None:
    assert view_for("STAINLESS", 190.0, 1.6).b_cells == (True, False)


def test_carbon_steel_moves_to_the_high_strength_row_above_400_mpa_only() -> None:
    assert view_for("CARBON_STEEL", 235.0, 1.8).row == 0
    assert view_for("CARBON_STEEL", 400.0, 1.8).row == 0
    assert view_for("CARBON_STEEL", 450.0, 1.7).row == 2
    assert view_for("CARBON_STEEL", None, 1.8).row == 0


def test_a_b_that_is_in_no_cell_of_the_row_is_reported_as_typed_by_hand() -> None:
    view = view_for("CARBON_STEEL", 235.0, 1.75)
    assert (view.row, view.b_cells, view.b_outside_table) == (0, (False, False), True)


def test_without_a_valid_b_nothing_is_marked_and_nothing_is_called_outside_the_table() -> None:
    view = view_for("STAINLESS", 190.0, None)
    assert (view.row, view.b_cells, view.b_outside_table) == (1, (False, False), False)


@pytest.mark.parametrize("family", sorted(NOT_COVERED_FAMILIES))
def test_non_steel_families_are_not_in_the_table(family: str) -> None:
    view = view_for(family, None, 1.8)
    assert (view.status, view.row) == (NOT_COVERED, None)


@pytest.mark.parametrize("family", [None, "", "GALVANIZED", "CAST_IRON"])
def test_unplaceable_materials_are_never_guessed(family: str | None) -> None:
    view = view_for(family, 235.0, 1.8)
    assert (view.status, view.row, view.b_cells) == (UNDETERMINED, None, (False, False))


def test_every_known_family_is_either_placed_not_covered_or_undetermined() -> None:
    placed = {"STAINLESS", "CARBON_STEEL"}
    unplaceable = {"GALVANIZED", "CAST_IRON"}
    assert {family.key for family in FAMILIES} == placed | unplaceable | NOT_COVERED_FAMILIES
