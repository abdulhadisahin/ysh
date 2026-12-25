"""Behaviour of the result boxes that can be typed over; no display needed."""
import pytest

from engineering.manual_values import ManualApplied, ManualValues
from engineering.validation import ValidationError
from ui.manual_entry import ManualEntry, ManualEntrySet, edits_number, format_step


def shown() -> ManualEntry:
    entry = ManualEntry("f")
    entry.show_result(0.0155, None)
    return entry


def test_a_calculated_box_shows_the_result_and_is_not_manual() -> None:
    entry = shown()
    assert (entry.manual, entry.text, entry.calculated, entry.note) == (False, "0,0155", 0.0155, None)


def test_typing_makes_the_box_manual_from_the_first_key() -> None:
    entry = shown()
    entry.edit("0")
    assert entry.manual and entry.text == "0" and entry.note == "0,0155"


def test_leaving_the_box_empty_or_with_the_calculated_value_goes_back_to_calculated() -> None:
    for typed in ("", "   ", "0,0155", "0.0155", " 0,0155 "):
        entry = shown()
        entry.edit(typed)
        assert entry.settle() is True and not entry.manual and entry.text == "0,0155", typed


def test_a_different_value_stays_manual_when_leaving_the_box() -> None:
    entry = shown()
    entry.edit("0,017")
    assert entry.settle() is False and entry.manual and entry.text == "0,017"


def test_a_half_typed_number_is_not_judged_while_the_box_is_left() -> None:
    entry = shown()
    entry.edit("0,")
    entry.settle()
    assert entry.manual and entry.text == "0,"


def test_restore_returns_to_the_calculated_text() -> None:
    entry = shown()
    entry.edit("0,017")
    entry.restore()
    assert not entry.manual and entry.text == "0,0155"


def test_a_manual_box_keeps_its_number_when_the_result_is_cleared_and_shown_again() -> None:
    entry = shown()
    entry.edit("0,017")
    entry.clear_result()
    assert entry.manual and entry.text == "0,017" and entry.calculated is None and entry.note is None
    entry.show_result(0.017, 0.0155)
    assert entry.manual and entry.text == "0,017" and entry.note == "0,0155"


def test_a_calculated_box_is_emptied_when_the_result_is_cleared() -> None:
    entry = shown()
    entry.clear_result()
    assert (entry.manual, entry.text, entry.calculated) == (False, "", None)


def test_restore_without_a_displayed_result_empties_the_box() -> None:
    entry = ManualEntry("f")
    entry.edit("0,02")
    entry.restore()
    assert not entry.manual and entry.text == ""


def test_numbers_are_read_with_comma_or_point_and_wrong_ones_name_their_box() -> None:
    entry = ManualEntry("hL")
    entry.edit("12,5")
    assert entry.parsed() == 12.5
    entry.edit("12.5")
    assert entry.parsed() == 12.5
    entry.edit("abc")
    with pytest.raises(ValidationError) as error:
        entry.parsed()
    assert error.value.issue.field_key == "result.local_loss"


def test_unknown_step_is_rejected() -> None:
    with pytest.raises(ValueError):
        ManualEntry("hhat")


def test_small_numbers_use_three_significant_digits() -> None:
    assert format_step("f", 0.0251234) == "0,0251"
    assert format_step("k_Di", 7.09e-5) == "7,09 × 10⁻⁵"
    assert format_step("hf", 9.1123) == "9,11"


# --- the set ----------------------------------------------------------------------------------

def a_set() -> ManualEntrySet:
    boxes = ManualEntrySet(("V", "Re", "k_Di", "f", "hf", "hL"))
    boxes.show_result({"V": 0.5, "Re": 1e5, "k_Di": 6e-5, "f": 0.0155, "hf": 9.0, "hL": 49.0})
    return boxes


def test_the_set_collects_only_manual_boxes_with_the_one_reason() -> None:
    boxes = a_set()
    boxes.entries["f"].edit("0,017")
    boxes.entries["hL"].edit("40")
    boxes.reason = "Moody diyagramından okundu"
    values = boxes.manual_values()
    assert [(v.key, v.value, v.reason) for v in values] == [
        ("f", 0.017, "Moody diyagramından okundu"), ("hL", 40.0, "Moody diyagramından okundu")]
    assert boxes.count == 2


def test_no_manual_box_means_no_values_and_no_reason_is_needed() -> None:
    assert not a_set().manual_values()


def test_a_manual_box_without_a_reason_is_refused_by_name() -> None:
    boxes = a_set()
    boxes.entries["f"].edit("0,017")
    with pytest.raises(ValidationError) as error:
        boxes.manual_values()
    assert error.value.issue.code == "manual_reason_required"


def test_a_wrong_number_is_reported_before_the_missing_reason() -> None:
    boxes = a_set()
    boxes.entries["f"].edit("abc")
    with pytest.raises(ValidationError) as error:
        boxes.manual_values()
    assert error.value.issue.code == "valid_number"


def test_a_value_the_step_cannot_take_is_refused() -> None:
    boxes = a_set()
    boxes.entries["f"].edit("0")
    boxes.reason = "x"
    with pytest.raises(ValidationError) as error:
        boxes.manual_values()
    assert error.value.issue.code == "greater_than_zero"


def test_show_result_gives_manual_boxes_their_calculated_note() -> None:
    boxes = a_set()
    boxes.entries["f"].edit("0,017")
    boxes.show_result({"f": 0.017, "hf": 10.0}, [ManualApplied("f", 0.017, 0.0155, "Moody")])
    assert boxes.entries["f"].text == "0,017" and boxes.entries["f"].note == "0,0155"
    assert boxes.entries["hf"].text == "10,00"


def test_project_file_round_trip_keeps_typed_text_and_the_reason_even_when_incomplete() -> None:
    boxes = a_set()
    boxes.entries["f"].edit("0,01")
    boxes.reason = ""
    state = boxes.to_state()
    assert state == {"reason": "", "values": {"f": "0,01"}}
    restored = ManualEntrySet(("V", "Re", "k_Di", "f", "hf", "hL"))
    restored.load_state(state)
    assert restored.entries["f"].manual and restored.entries["f"].text == "0,01" and restored.count == 1
    assert not restored.entries["hL"].manual


def test_loading_damaged_state_never_raises_and_resets() -> None:
    boxes = a_set()
    boxes.entries["f"].edit("0,01")
    for state in (None, [], "x", {"values": []}, {"values": {"zzz": "1", "f": 3, "hL": " "}, "reason": 5}):
        boxes.load_state(state)
        assert boxes.count == 0 and boxes.reason == ""


def test_reset_forgets_everything() -> None:
    boxes = a_set()
    boxes.entries["f"].edit("0,01")
    boxes.reason = "x"
    boxes.reset()
    assert boxes.count == 0 and boxes.reason == "" and boxes.entries["f"].text == ""
    assert isinstance(boxes.manual_values(), ManualValues)


@pytest.mark.parametrize("char,keysym", [("5", "5"), (",", "comma"), (".", "period"), ("-", "minus"), ("", "BackSpace"), ("", "Delete")])
def test_keys_that_change_a_number_make_a_standard_box_manual(char, keysym) -> None:
    assert edits_number(char, keysym)


@pytest.mark.parametrize("char,keysym", [("", "Left"), ("", "Right"), ("", "Tab"), ("\x03", "c"), ("\x16", "v"), ("a", "a"), ("", "Shift_L"), ("\r", "Return")])
def test_keys_that_only_move_or_copy_leave_a_standard_box_alone(char, keysym) -> None:
    assert not edits_number(char, keysym)


def test_clearing_only_some_boxes_keeps_the_result_of_the_others() -> None:
    boxes = ManualEntrySet(("V", "f", "PE"))
    boxes.show_result({"V": 2.0, "f": 0.02, "PE": 5.0})
    boxes.clear_result(("PE",))
    assert boxes.entries["V"].text and boxes.entries["f"].text and boxes.entries["PE"].text == ""
    boxes.clear_result()
    assert not any(entry.text for entry in boxes.entries.values())
