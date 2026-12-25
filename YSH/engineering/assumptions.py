"""Calculation assumptions (Hesap Kabulleri): the constants a project's hydraulic results depend on.

The assumptions belong to one project. A new project starts from ``DEFAULT_ASSUMPTIONS``; nothing here is read from a
library, so the same project always reproduces the same numbers.

``loss_method`` chooses the head-loss coefficients of  hL = Cl·ΣK·Q²/Di⁴  and  hf = Cf·f·L·Q²/Di⁵  (Q in m³/h, Di in mm,
L in m):

* ``SI``    - derived from g and π:  Cl = 8·10¹² / (π²·g·3600²) = 6377,7  and  Cf = 1000·Cl.
* ``EXCEL`` - the rounded workbook values Cl = 6400 and Cf = 6,4·10⁶; g does not enter them.

``npsh_margin_m`` is the safety margin the person wants between the available and the required ENPY (ΔENPY = ENPYm − NPSHr); the
default 0 m keeps the plain "ENPY must not be below NPSHr" check. ``cuni_stress_mpa`` is the allowable stress taken directly for
CuNi10Fe in the pipe wall calculation (default 68 MPa, the DPO Standard value). The 16 bar standard-wall series of CuNi is not an
assumption: it is the only series the program has.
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
NPSH_MARGIN_DEFAULT_M = 0.0
NPSH_MARGIN_MAXIMUM_M = 20.0
CUNI_STRESS_DEFAULT_MPA = 68.0
CUNI_STRESS_MINIMUM_MPA = 20.0
CUNI_STRESS_MAXIMUM_MPA = 200.0
_EXCEL_LOCAL = 6400.0
_EXCEL_PIPE = 6.4e6
# Q m³/h -> m³/s (3600), Di mm -> m (1000): 8 / (π² g) · 1000⁴ / 3600²
_SI_NUMERATOR = 8.0e12 / 3600.0 ** 2


def _checked(number: object, field_key: str, code: str, minimum: float, maximum: float) -> None:
    """A finite number inside its limits; the message names the limits."""
    if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
        raise ValidationError(ValidationIssue("valid_number", field_key))
    if not minimum <= number <= maximum:
        raise ValidationError(ValidationIssue(code, field_key, {"minimum": minimum, "maximum": maximum}))


@dataclass(frozen=True, slots=True)
class CalculationAssumptions:
    """The project's gravity, head-loss coefficient method, wanted ENPY margin and CuNi10Fe allowable stress."""
    gravity_m_s2: float = GRAVITY_DEFAULT_M_S2
    loss_method: str = LOSS_SI
    npsh_margin_m: float = NPSH_MARGIN_DEFAULT_M
    cuni_stress_mpa: float = CUNI_STRESS_DEFAULT_MPA

    def __post_init__(self) -> None:
        _checked(self.gravity_m_s2, "assumption.gravity", "assumption_gravity_range", GRAVITY_MINIMUM_M_S2, GRAVITY_MAXIMUM_M_S2)
        if self.loss_method not in LOSS_METHODS:
            raise ValidationError(ValidationIssue("assumption_loss_method_invalid", "assumption.loss_method"))
        _checked(self.npsh_margin_m, "assumption.npsh_margin", "assumption_npsh_margin_range", 0.0, NPSH_MARGIN_MAXIMUM_M)
        _checked(self.cuni_stress_mpa, "assumption.cuni_stress", "assumption_cuni_stress_range",
                 CUNI_STRESS_MINIMUM_MPA, CUNI_STRESS_MAXIMUM_MPA)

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
        return {"gravity_m_s2": self.gravity_m_s2, "loss_method": self.loss_method,
                "npsh_margin_m": self.npsh_margin_m, "cuni_stress_mpa": self.cuni_stress_mpa}

    @classmethod
    def from_payload(cls, payload: object) -> "CalculationAssumptions":
        """Restore saved assumptions; a missing or empty payload is the default set."""
        if not payload:
            return DEFAULT_ASSUMPTIONS
        if not isinstance(payload, dict):
            raise ValidationError(ValidationIssue("project_state_unsupported"))
        return cls(gravity_m_s2=payload.get("gravity_m_s2", GRAVITY_DEFAULT_M_S2),
                   loss_method=payload.get("loss_method", LOSS_SI),
                   npsh_margin_m=payload.get("npsh_margin_m", NPSH_MARGIN_DEFAULT_M),
                   cuni_stress_mpa=payload.get("cuni_stress_mpa", CUNI_STRESS_DEFAULT_MPA))


DEFAULT_ASSUMPTIONS = CalculationAssumptions()
EXCEL_ASSUMPTIONS = CalculationAssumptions(gravity_m_s2=9.81, loss_method=LOSS_EXCEL)
