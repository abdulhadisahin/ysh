"""Calculation assumptions (Hesap Kabulleri): the constants a project's hydraulic results depend on.

The assumptions belong to one project. A new project starts from ``DEFAULT_ASSUMPTIONS``; nothing here is read from a
library, so the same project always reproduces the same numbers.

``loss_method`` chooses the head-loss coefficients of  hL = Cl·ΣK·Q²/Di⁴  and  hf = Cf·f·L·Q²/Di⁵  (Q in m³/h, Di in mm,
L in m):

* ``SI``    - derived from g and π:  Cl = 8·10¹² / (π²·g·3600²) = 6377,7  and  Cf = 1000·Cl.
* ``EXCEL`` - the rounded workbook values Cl = 6400 and Cf = 6,4·10⁶; g does not enter them.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from engineering.validation import ValidationError, ValidationIssue

GRAVITY_DEFAULT_M_S2 = 9.80665
LOSS_SI = "SI"
LOSS_EXCEL = "EXCEL"
LOSS_METHODS = (LOSS_SI, LOSS_EXCEL)
GRAVITY_MINIMUM_M_S2 = 9.0
GRAVITY_MAXIMUM_M_S2 = 10.0
_EXCEL_LOCAL = 6400.0
_EXCEL_PIPE = 6.4e6
# Q m³/h -> m³/s (3600), Di mm -> m (1000): 8 / (π² g) · 1000⁴ / 3600²
_SI_NUMERATOR = 8.0e12 / 3600.0 ** 2


@dataclass(frozen=True, slots=True)
class CalculationAssumptions:
    """The project's gravity and head-loss coefficient method."""
    gravity_m_s2: float = GRAVITY_DEFAULT_M_S2
    loss_method: str = LOSS_SI

    def __post_init__(self) -> None:
        number = self.gravity_m_s2
        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
            raise ValidationError(ValidationIssue("valid_number", "assumption.gravity"))
        if not GRAVITY_MINIMUM_M_S2 <= number <= GRAVITY_MAXIMUM_M_S2:
            raise ValidationError(ValidationIssue("assumption_gravity_range", "assumption.gravity",
                                                  {"minimum": GRAVITY_MINIMUM_M_S2, "maximum": GRAVITY_MAXIMUM_M_S2}))
        if self.loss_method not in LOSS_METHODS:
            raise ValidationError(ValidationIssue("assumption_loss_method_invalid", "assumption.loss_method"))

    @property
    def local_loss_coefficient(self) -> float:
        """Cl of  hL = Cl·ΣK·Q²/Di⁴."""
        if self.loss_method == LOSS_EXCEL:
            return _EXCEL_LOCAL
        return _SI_NUMERATOR / (math.pi ** 2 * self.gravity_m_s2)

    @property
    def pipe_loss_coefficient(self) -> float:
        """Cf of  hf = Cf·f·L·Q²/Di⁵  (the local coefficient times 1000 for Di in mm and L in m)."""
        if self.loss_method == LOSS_EXCEL:
            return _EXCEL_PIPE
        return 1000.0 * self.local_loss_coefficient

    @property
    def is_default(self) -> bool:
        return self == DEFAULT_ASSUMPTIONS

    def to_payload(self) -> dict[str, Any]:
        return {"gravity_m_s2": self.gravity_m_s2, "loss_method": self.loss_method}

    @classmethod
    def from_payload(cls, payload: object) -> "CalculationAssumptions":
        """Restore saved assumptions; a missing or empty payload is the default set."""
        if not payload:
            return DEFAULT_ASSUMPTIONS
        if not isinstance(payload, dict):
            raise ValidationError(ValidationIssue("project_state_unsupported"))
        return cls(gravity_m_s2=payload.get("gravity_m_s2", GRAVITY_DEFAULT_M_S2),
                   loss_method=payload.get("loss_method", LOSS_SI))


DEFAULT_ASSUMPTIONS = CalculationAssumptions()
EXCEL_ASSUMPTIONS = CalculationAssumptions(gravity_m_s2=9.81, loss_method=LOSS_EXCEL)
