"""Semantic validation primitives shared by YSH engineering boundaries."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    """Describe a validation failure without embedding display-language text."""

    code: str
    field_key: str | None = None
    params: Mapping[str, object] | None = None


class ValidationError(ValueError):
    """Raise one semantic validation issue across service and UI boundaries."""

    def __init__(self, issue: ValidationIssue) -> None:
        """Store the semantic issue without creating a user-facing sentence."""
        self.issue = issue
        super().__init__(issue.code)


def validate_finite_number(value: object, name: str) -> float:
    """Retain the established Engineering Core finite-number validation API."""
    from engineering.exceptions import EngineeringValidationError
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise EngineeringValidationError(f"{name} must be a finite number.")
    return float(value)


def validate_positive_number(value: object, name: str) -> float:
    """Validate an established positive-number contract."""
    result = validate_finite_number(value, name)
    if result <= 0: raise __import__("engineering.exceptions", fromlist=["EngineeringValidationError"]).EngineeringValidationError(f"{name} must be greater than zero.")
    return result


