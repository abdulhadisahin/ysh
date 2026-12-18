"""Display precision utilities for engineering values."""

from __future__ import annotations

import math

from engineering.exceptions import EngineeringValidationError
from engineering.validation import validate_finite_number

DEFAULT_DECIMAL_PLACES: int = 6
SMALL_NUMBER_LIMIT: float = 1e-3  # below this a naturally small quantity is written as m × 10ⁿ
_SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def round_for_display(
    value: object,
    decimal_places: int = DEFAULT_DECIMAL_PLACES,
) -> float:
    """Round a finite engineering value only for user-facing display."""
    _validate_decimal_places(decimal_places)
    return round(validate_finite_number(value, "value"), decimal_places)


def format_engineering_value(
    value: object,
    decimal_places: int = DEFAULT_DECIMAL_PLACES,
) -> str:
    """Format a finite engineering value with a fixed number of decimals."""
    _validate_decimal_places(decimal_places)
    rounded_value = round_for_display(value, decimal_places)
    return f"{rounded_value:.{decimal_places}f}"


def _validate_decimal_places(decimal_places: object) -> None:
    if isinstance(decimal_places, bool) or not isinstance(decimal_places, int):
        raise EngineeringValidationError("decimal_places must be a non-negative integer.")
    if decimal_places < 0:
        raise EngineeringValidationError("decimal_places must not be negative.")


def format_scientific(value: object, significant: int = 3, decimal_separator: str = ",") -> str:
    """Write a finite value as ``7,09 × 10⁻⁵`` (``significant`` digits), for quantities too small for fixed decimals."""
    number = validate_finite_number(value, "value")
    mantissa, exponent = f"{number:.{significant - 1}e}".split("e")
    return f"{mantissa.replace('.', decimal_separator)} × 10{str(int(exponent)).translate(_SUPERSCRIPT)}"


def format_small_number(value: object, significant: int = 3, decimal_separator: str = ",") -> str:
    """Friction factor, relative roughness and the like: ``0,0251`` (three significant digits), ``7,09 × 10⁻⁵`` below 0,001.

    The two-decimal display of the other results would show 0,0251 as 0,03 and 7,09 × 10⁻⁵ as 0,00."""
    number = validate_finite_number(value, "value")
    if number == 0:
        return "0"
    magnitude = abs(number)
    if magnitude < SMALL_NUMBER_LIMIT:
        return format_scientific(number, significant, decimal_separator)
    places = max(0, significant - 1 - math.floor(math.log10(magnitude)))
    return f"{number:.{places}f}".replace(".", decimal_separator)
