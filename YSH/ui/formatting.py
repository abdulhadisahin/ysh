"""User-facing numeric formatting for the Turkish D243 interface."""

from __future__ import annotations

import re

from engineering.precision import format_engineering_value, format_scientific, format_small_number


DISPLAY_DECIMAL_PLACES = 2


def format_user_number(value: object) -> str:
    """Format a finite engineering value for display without altering its value.

    The application keeps full precision in calculation and persistence layers.
    This presentation helper alone applies the D243 two-decimal Turkish format.
    """
    formatted = format_engineering_value(value, DISPLAY_DECIMAL_PLACES)
    integer, fraction = formatted.split(".", 1)
    grouped_integer = f"{int(integer):,}".replace(",", ".")
    return f"{grouped_integer},{fraction}"


__all__ = ["DISPLAY_DECIMAL_PLACES", "format_input_number", "format_scientific", "format_small_number", "format_user_number"]

_DECIMAL_TEXT = re.compile(r"[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d+)?")


def format_input_number(value: object) -> str:
    """Text for an entry field or label that shows a number as typed, with a decimal comma.

    Full precision is kept (no rounding, no digit grouping), so the text can be edited and
    parsed back. Text that is not a plain number is returned unchanged; None becomes ''.
    """
    if value is None or isinstance(value, bool):
        return "" if value is None else str(value)
    text = repr(value) if isinstance(value, float) else str(value)
    stripped = text.strip()
    if _DECIMAL_TEXT.fullmatch(stripped) and not ("," in stripped and "." in stripped):
        shown = stripped.replace(".", ",")
        # ".123" / "-,5" are valid input; show them as "0,123" / "-0,5" (same value).
        return re.sub(r"^([+-]?),", r"\g<1>0,", shown)
    return text
