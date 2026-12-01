"""Tests for reusable engineering input validation."""

from __future__ import annotations

import math

import pytest

from engineering.exceptions import EngineeringValidationError
from engineering.validation import (
    validate_finite_number,
    validate_positive_number,
)


def test_positive_and_non_negative_values_are_valid() -> None:
    """Positive and zero-permitted values pass their matching validation rules."""
    assert validate_positive_number(0.1, "pressure") == pytest.approx(0.1)


def test_positive_value_rejects_zero_and_negative_values() -> None:
    """Positive-value validation rejects zero and negative values."""
    for value in (0.0, -1.0):
        with pytest.raises(EngineeringValidationError, match="greater than zero"):
            validate_positive_number(value, "pressure")


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf, True])
def test_finite_number_rejects_non_finite_and_boolean_values(value: object) -> None:
    """Non-finite values and booleans are not accepted as engineering numbers."""
    with pytest.raises(EngineeringValidationError):
        validate_finite_number(value, "value")


