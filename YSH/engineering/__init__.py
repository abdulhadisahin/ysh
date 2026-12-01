"""Shared engineering infrastructure for YSH calculation modules."""

import sys

sys.modules.setdefault("engineering", sys.modules[__name__])

from .exceptions import (
    EngineeringError,
    EngineeringValidationError,
    UnitConversionError,
    UnsupportedUnitError,
)

__all__ = [
    "EngineeringError",
    "EngineeringValidationError",
    "UnitConversionError",
    "UnsupportedUnitError",
]
