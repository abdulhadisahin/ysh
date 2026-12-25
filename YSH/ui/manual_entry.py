"""Behaviour of the result boxes that can be typed over (no widgets, so it is tested without a display).

A box shows the calculated value of a step. The moment the user types in it the box becomes *manual*:
the typed number replaces the step on the next calculation, and the calculated value is kept as a note.
Leaving the box empty or typing the calculated value again returns it to *calculated*.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping

from engineering.input_parsing import parse_engineering_float
from engineering.manual_values import STEPS, ManualApplied, ManualValue, ManualValues
from ui.formatting import format_small_number, format_user_number

#: steps that are shown with three significant digits instead of the usual two decimals
SMALL_NUMBER_STEPS = frozenset({"k_Di", "f"})


def format_step(key: str, value: float) -> str:
    """The text a step value has on screen."""
    return format_small_number(value) if key in SMALL_NUMBER_STEPS else format_user_number(value)


#: characters a number box takes; typing any of them in a box that shows a standard value makes the box manual
NUMBER_CHARACTERS = frozenset("0123456789,.-+eE")


def edits_number(char: str, keysym: str) -> bool:
    """True when this key press changes the text of a number box (a digit or sign, BackSpace or Delete).

    Arrows, Tab, Ctrl+C and the like only move or copy, so they leave a standard value alone.
    """
    return keysym in ("BackSpace", "Delete") or (len(char) == 1 and char in NUMBER_CHARACTERS)


class ManualEntry:
    """State of one box: calculated until the user types in it."""

    __slots__ = ("key", "manual", "text", "calculated")

    def __init__(self, key: str) -> None:
        if key not in STEPS:
            raise ValueError(f"Unknown calculation step: {key!r}")
        self.key = key
        self.manual = False
        self.text = ""
        self.calculated: float | None = None

    def edit(self, text: str) -> None:
        """The user typed: the box is manual from the first keystroke on."""
        self.manual = True
        self.text = text

    def settle(self) -> bool:
        """The user left the box. An empty box, or the calculated value typed again, is calculated again.

        Returns True when the box went back to calculated.
        """
        if not self.manual:
            return False
        if not self.text.strip():
            self.restore()
            return True
        if self.calculated is not None:
            try:
                typed = self.parsed()
            except ValueError:
                return False
            if typed == self.calculated or self.text.strip() == format_step(self.key, self.calculated):
                self.restore()
                return True
        return False

    def restore(self) -> None:
        """Back to the calculated value (empty when no calculation is displayed)."""
        self.manual = False
        self.text = "" if self.calculated is None else format_step(self.key, self.calculated)

    def parsed(self) -> float:
        """The typed number; a ValidationError (a ValueError) says which box is wrong."""
        field_key = STEPS[self.key][2]
        value = parse_engineering_float(self.text, field_name=field_key, field_key=field_key)
        assert value is not None
        return value

    def show_result(self, used: float, calculated: float | None) -> None:
        """A calculation finished: a manual box keeps what was typed, a calculated one shows the result."""
        self.calculated = calculated if self.manual else used
        if not self.manual:
            self.text = format_step(self.key, used)

    def clear_result(self) -> None:
        """The displayed result is no longer current: a manual box keeps its typed number."""
        self.calculated = None
        if not self.manual:
            self.text = ""

    @property
    def note(self) -> str | None:
        """The calculated value a manual box replaced, as text, when it is known."""
        if self.manual and self.calculated is not None:
            return format_step(self.key, self.calculated)
        return None


class ManualEntrySet:
    """The boxes of one page and the one reason that goes with every hand-entered value of it."""

    def __init__(self, keys: Iterable[str]) -> None:
        self.entries: dict[str, ManualEntry] = {key: ManualEntry(key) for key in keys}
        self.reason = ""

    @property
    def count(self) -> int:
        """How many boxes are manual."""
        return sum(entry.manual for entry in self.entries.values())

    def manual_values(self) -> ManualValues:
        """What the next calculation uses. Raises ValidationError for a wrong number or a missing reason."""
        items = [ManualValue(entry.key, entry.parsed(), self.reason)
                 for entry in self.entries.values() if entry.manual]
        return ManualValues(tuple(items))

    def show_result(self, used: Mapping[str, float], applied: Iterable[ManualApplied] = ()) -> None:
        """Display a finished calculation: calculated boxes get the result, manual ones their calculated note."""
        calculated = {item.key: item.calculated for item in applied}
        for key, entry in self.entries.items():
            if key in used:
                entry.show_result(used[key], calculated.get(key))

    def clear_result(self, keys: Iterable[str] | None = None) -> None:
        """The displayed result is no longer current (only for these boxes, when given)."""
        for key in self.entries if keys is None else keys:
            self.entries[key].clear_result()

    def reset(self) -> None:
        """Forget everything typed (a new or cleared page)."""
        for entry in self.entries.values():
            entry.manual = False
            entry.text = ""
            entry.calculated = None
        self.reason = ""

    # --- project file ---------------------------------------------------------------
    def to_state(self) -> dict[str, object]:
        """What the project file keeps: the typed text of manual boxes and the reason, even when incomplete."""
        return {"reason": self.reason,
                "values": {key: entry.text for key, entry in self.entries.items() if entry.manual}}

    def load_state(self, state: object) -> None:
        """Restore a saved page; unknown or damaged entries are ignored."""
        self.reset()
        if not isinstance(state, Mapping):
            return
        reason = state.get("reason")
        self.reason = reason if isinstance(reason, str) else ""
        values = state.get("values")
        if isinstance(values, Mapping):
            for key, text in values.items():
                entry = self.entries.get(key)
                if entry is not None and isinstance(text, str) and text.strip():
                    entry.edit(text)

