"""Mark a numeric entry while its text cannot be calculated, and say why in one line.

This is a presentation layer only: it reads the entry's text, never changes a value, and uses the same parser
and the same messages as the calculation buttons, so the entry and *Hesapla* cannot disagree.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import SimpleNamespace
import tkinter as tk

from engineering.input_parsing import parse_engineering_float
from engineering.validation import ValidationError, ValidationIssue
from i18n.validation import render_validation_issue
from ui.widgets.tooltip import Tooltip

POSITIVE = "positive"
NON_NEGATIVE = "non_negative"
ANY = "any"
PAUSE_MS = 600  # how long typing must rest before a wrong value is marked


@dataclass(frozen=True, slots=True)
class FieldRule:
    """What the calculation accepts in one field.

    ``field_key`` names the field in the message (a function when the name depends on a mode),
    ``minimum`` is POSITIVE (> 0), NON_NEGATIVE (>= 0) or ANY, ``optional`` allows an empty field and
    ``active`` skips the check while the field does not apply.
    """
    field_key: str | Callable[[], str]
    minimum: str = POSITIVE
    optional: bool = False
    active: Callable[[], bool] | None = None


def find_issue(text: str, rule: FieldRule) -> ValidationIssue | None:
    """Return the issue the calculation would raise for this text, or None when it is acceptable."""
    key = rule.field_key() if callable(rule.field_key) else rule.field_key
    try:
        value = parse_engineering_float(text, field_name=key, field_key=key, allow_empty=rule.optional)
    except ValidationError as error:
        return error.issue
    if value is None:
        return None
    if rule.minimum == POSITIVE and value <= 0:
        return ValidationIssue("greater_than_zero", key)
    if rule.minimum == NON_NEGATIVE and value < 0:
        return ValidationIssue("zero_or_greater", key)
    return None


class InlineValidator:
    """Set the ttk ``invalid`` state of one entry (red border and pale fill) and show the reason below it.

    Only what the person typed is checked: a field they never touched stays neutral, a value set by the
    program (loading a project, a clear button) resets the mark, and a value that becomes valid loses it
    at once. A wrong value is marked after typing rests for ``PAUSE_MS`` or when the entry loses focus.
    """

    def __init__(self, entry: tk.Misc, variable: tk.Variable, rule: FieldRule, translate: Callable[..., str]) -> None:
        self._entry = entry
        self._variable = variable
        self._rule = rule
        self._translate = translate
        self.issue: ValidationIssue | None = None
        self._edited = False
        self._typing = False
        self._timer: str | None = None
        self._hint = Tooltip(entry, self.message, wraplength=280)
        entry.bind("<Key>", self._key_down, add="+")
        entry.bind("<KeyRelease>", self._key_up, add="+")
        for event in ("<<Paste>>", "<<Cut>>"):
            entry.bind(event, self._edit_command, add="+")
        entry.bind("<FocusOut>", self._left, add="+")
        entry.bind("<Destroy>", self._cancel, add="+")
        variable.trace_add("write", self._written)

    def message(self) -> str:
        """The reason in the active language; empty while the value is acceptable."""
        if self.issue is None:
            return ""
        return render_validation_issue(self.issue, SimpleNamespace(translate=self._translate))

    def _find(self) -> ValidationIssue | None:
        if self._rule.active is not None and not self._rule.active():
            return None
        if str(self._entry.cget("state")) == "disabled":
            return None
        text = self._variable.get()
        if not text.strip() and not self._edited:
            return None
        return find_issue(text, self._rule)

    def _key_down(self, _event: object = None) -> None:
        self._typing = True

    def _key_up(self, _event: object = None) -> None:
        self._typing = False

    def _edit_command(self, _event: object = None) -> None:
        self._typing = True
        self._entry.after_idle(self._key_up)

    def _written(self, *_args: object) -> None:
        if not self._typing:
            self._reset()  # set by the program, not typed
            return
        self._edited = True
        self._cancel()
        if self._find() is None:
            self._apply(None)
        else:
            self._timer = self._entry.after(PAUSE_MS, self._after_pause)

    def _after_pause(self) -> None:
        self._timer = None
        self._apply(self._find())

    def _left(self, _event: object = None) -> None:
        self._typing = False  # Tab moves focus before the key is released, so the release never reaches this entry
        self._cancel()
        self._hint.hide()
        if self._edited:
            self._apply(self._find(), show=False)

    def _cancel(self, _event: object = None) -> None:
        if self._timer is not None:
            try:
                self._entry.after_cancel(self._timer)
            except tk.TclError:
                pass
            self._timer = None

    def _reset(self) -> None:
        self._cancel()
        self._edited = False
        self._apply(None)

    def _has_focus(self) -> bool:
        try:
            return self._entry.focus_get() is self._entry
        except (KeyError, tk.TclError):
            return False

    def _apply(self, issue: ValidationIssue | None, *, show: bool = True) -> None:
        self.issue = issue
        try:
            self._entry.state(["invalid" if issue is not None else "!invalid"])
        except tk.TclError:
            return
        if issue is None:
            self._hint.hide()
        elif show and self._has_focus():
            self._hint.show_now()


def attach_rules(entries: Mapping[str, tk.Misc], variables: Mapping[str, tk.Variable],
                 rules: Mapping[str, FieldRule], translate: Callable[..., str]) -> dict[str, InlineValidator]:
    """Attach one validator to every entry that has a rule; the keys are the page's own field keys."""
    return {key: InlineValidator(entries[key], variables[key], rule, translate)
            for key, rule in rules.items() if key in entries}
