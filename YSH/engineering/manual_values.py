"""Hand-entered intermediate values: the "Manuel" state of a calculation step.

A step of a calculation is *calculated* until the user types a number into its box.
That number replaces the step's value, the steps after it continue from it, and the
steps before it stay as calculated. Every hand-entered value carries a reason, and the
value the calculator would have produced is kept next to it, so a report can show both.

This module is pure domain code: no user interface, no storage, no formulas.
"""
from __future__ import annotations

import math
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from engineering.validation import ValidationError, ValidationIssue

# Hydraulic steps (discharge and suction share them) and the two ENPY heads.
VELOCITY = "V"
REYNOLDS = "Re"
RELATIVE_ROUGHNESS = "k_Di"
FRICTION_FACTOR = "f"
PIPE_LOSS = "hf"
LOCAL_LOSS = "hL"
SUCTION_PRESSURE_HEAD = "PE"
VAPOUR_PRESSURE_HEAD = "Pb"
# Pipe design: the minimum wall thickness s = s0 + c + b
MINIMUM_WALL = "s"

#: the steps of the hydraulic stage, in the order a page shows them (discharge and suction share them)
HYDRAULIC_STEPS = (VELOCITY, REYNOLDS, RELATIVE_ROUGHNESS, FRICTION_FACTOR, PIPE_LOSS, LOCAL_LOSS)
#: the two heads of the ENPY stage
ENPY_STEPS = (SUCTION_PRESSURE_HEAD, VAPOUR_PRESSURE_HEAD)
#: the one step of the pipe wall-thickness calculation that can be typed over
WALL_STEPS = (MINIMUM_WALL,)

#: key -> (symbol shown in formulas, unit, field key used in validation messages, zero allowed)
STEPS: Mapping[str, tuple[str, str, str, bool]] = {
    VELOCITY: ("V", "m/s", "result.flow_velocity", False),
    REYNOLDS: ("Re", "", "result.reynolds_number", False),
    RELATIVE_ROUGHNESS: ("k/Di", "", "result.relative_roughness", True),
    FRICTION_FACTOR: ("f", "", "result.friction_factor", False),
    PIPE_LOSS: ("hf", "m", "result.pipe_friction_loss", True),
    LOCAL_LOSS: ("hL", "m", "result.local_loss", True),
    SUCTION_PRESSURE_HEAD: ("PE/(ρg)", "m", "result.suction_pressure_head", True),
    VAPOUR_PRESSURE_HEAD: ("Pb/(ρg)", "m", "result.vapour_pressure_head", True),
    MINIMUM_WALL: ("s", "mm", "result.minimum_wall_thickness", False),
}

REASON_FIELD = "field.manual_reason"
#: i18n key stored as the note of a hand-entered value's source: how the report and the Formula window recognise it.
MANUAL_SOURCE_NOTE = "manual.source_note"


@dataclass(frozen=True, slots=True)
class ManualValue:
    """One hand-entered step value and why it was entered."""

    key: str
    value: float
    reason: str

    def __post_init__(self) -> None:
        if self.key not in STEPS:
            raise ValueError(f"Unknown calculation step: {self.key!r}")
        _, _, field_key, zero_allowed = STEPS[self.key]
        if (isinstance(self.value, bool) or not isinstance(self.value, (int, float))
                or not math.isfinite(self.value)):
            raise ValidationError(ValidationIssue("valid_number", field_key))
        if self.value < 0 or (self.value == 0 and not zero_allowed):
            raise ValidationError(ValidationIssue(
                "zero_or_greater" if zero_allowed else "greater_than_zero", field_key))
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValidationError(ValidationIssue("manual_reason_required", REASON_FIELD))
        object.__setattr__(self, "value", float(self.value))
        object.__setattr__(self, "reason", self.reason.strip())

    @property
    def symbol(self) -> str:
        return STEPS[self.key][0]

    @property
    def unit(self) -> str:
        return STEPS[self.key][1]


@dataclass(frozen=True, slots=True)
class ManualApplied:
    """What a calculation did with one hand-entered value (kept in the result's metadata)."""

    key: str
    value: float
    calculated: float | None
    reason: str

    @property
    def symbol(self) -> str:
        return STEPS[self.key][0]

    @property
    def unit(self) -> str:
        return STEPS[self.key][1]


@dataclass(frozen=True, slots=True)
class ManualValues:
    """Immutable set of hand-entered step values, at most one per step (the last one given for a step wins)."""

    items: tuple[ManualValue, ...] = ()

    def __post_init__(self) -> None:
        latest = {item.key: item for item in self.items}
        object.__setattr__(self, "items", tuple(latest.values()))

    def __bool__(self) -> bool:
        return bool(self.items)

    def __len__(self) -> int:
        return len(self.items)

    def __iter__(self) -> Iterator[ManualValue]:
        return iter(self.items)

    def __contains__(self, key: object) -> bool:
        return any(item.key == key for item in self.items)

    def get(self, key: str) -> ManualValue | None:
        return next((item for item in self.items if item.key == key), None)

    def with_value(self, item: ManualValue) -> "ManualValues":
        """Add or replace one step's hand-entered value."""
        return ManualValues(self.items + (item,))

    def without(self, key: str) -> "ManualValues":
        """Return the step to calculated."""
        return ManualValues(tuple(item for item in self.items if item.key != key))

    def pick(self, key: str, calculated: float | None) -> tuple[float, ManualApplied | None]:
        """Return the value a step uses, and the record of the hand-entered value if there is one."""
        item = self.get(key)
        if item is None:
            if calculated is None:
                raise ValueError(f"Step {key!r} has neither a calculated nor a hand-entered value")
            return calculated, None
        return item.value, ManualApplied(key, item.value, calculated, item.reason)

    # --- project file ---------------------------------------------------------------
    def to_state(self) -> dict[str, dict[str, object]]:
        """Plain data for the project file."""
        return {item.key: {"value": item.value, "reason": item.reason} for item in self}

    @classmethod
    def from_state(cls, state: object) -> "ManualValues":
        """Read plain data back; an entry that is damaged or unknown is dropped, never guessed."""
        if not isinstance(state, Mapping):
            return cls()
        items = []
        for key, entry in state.items():
            if key not in STEPS or not isinstance(entry, Mapping):
                continue
            try:
                items.append(ManualValue(key, entry.get("value"), entry.get("reason")))  # type: ignore[arg-type]
            except (ValidationError, ValueError, TypeError):
                continue
        return cls(tuple(items))


NO_MANUAL_VALUES = ManualValues()
