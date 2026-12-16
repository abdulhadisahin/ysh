"""Share of each term in the pump discharge head Hs = Hgeo + hf + hL (presentation only, no new engineering rule)."""
from __future__ import annotations

import math
from dataclasses import dataclass

STATIC = "static"
FRICTION = "friction"
LOCAL = "local"
KEYS = (STATIC, FRICTION, LOCAL)


@dataclass(frozen=True)
class HeadShare:
    """One term of the head: its value in metres and its fraction (0..1) of the total."""

    key: str
    value_m: float
    fraction: float


def head_breakdown(static_m: float, friction_m: float, local_m: float) -> tuple[HeadShare, ...]:
    """Return the three shares in the order static, friction, local; () when they cannot be drawn.

    Any value that is missing, not finite or negative, or a total of zero, gives () - the page then shows no bar
    instead of a misleading one. A rounding residue such as -1e-12 from ``Hs - total loss`` counts as 0.
    """
    values: list[float] = []
    for value in (static_m, friction_m, local_m):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return ()
        value = float(value)
        if -1e-9 < value < 0:
            value = 0.0
        if value < 0:
            return ()
        values.append(value)
    total = sum(values)
    if total <= 0:
        return ()
    return tuple(HeadShare(key, value, value / total) for key, value in zip(KEYS, values))
