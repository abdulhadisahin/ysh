"""Wall-thickness choice: the nearest standard walls above the calculated minimum, and the user's final pick.

Pure functions and frozen records only (no UI, storage or services). The caller supplies the standard wall
values that exist for the entered outside diameter; this module keeps those that are adequate, orders them,
and checks the final wall the user settles on.

Rules:
* The governing minimum is the larger of the calculated wall and the Turk Loydu minimum (when known).
* A standard wall equal to the minimum is adequate (``>=``), a thinner one never is.
* A value is offered only when the inside diameter stays positive.
* "Recommended" is the thinnest adequate standard wall; "manual" is any value not below the minimum.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import math

from engineering.pipe_design.validation import _positive
from engineering.validation import ValidationError, ValidationIssue

OPTION_COUNT = 3
TOLERANCE_MM = 1e-9
LISTED_TOLERANCE_MM = 1e-6
RECOMMENDED = 'RECOMMENDED'
MANUAL = 'MANUAL'
CALCULATED = 'CALCULATED'  # hand-over only: no standard wall reaches the minimum, so the minimum itself is handed over
MODES = (RECOMMENDED, MANUAL)

# Fixed texts: report translation matches whole strings, so these must not be formatted per call.
WALL_NOTES = {
    RECOMMENDED: "Pipe Design recommended nominal wall and entered outside diameter.",
    CALCULATED: "Pipe Design calculated minimum wall and entered outside diameter.",
    MANUAL: "Pipe Design wall chosen by the user and entered outside diameter.",
}
FIELD_KEY = 'field.wall_thickness'


@dataclass(frozen=True, slots=True)
class StandardWall:
    """One standard wall thickness that exists for the outside diameter, with where it comes from."""
    wall_mm: float
    standard: str = ''
    table: str = ''
    note: str = ''


@dataclass(frozen=True, slots=True)
class WallOption:
    """An adequate standard wall and what it leaves over."""
    wall_mm: float
    inside_diameter_mm: float
    margin_mm: float
    standard: str = ''
    table: str = ''
    note: str = ''

    def to_dict(self) -> dict[str, object]:
        return {'wall_mm': self.wall_mm, 'inside_diameter_mm': self.inside_diameter_mm, 'margin_mm': self.margin_mm,
                'standard': self.standard, 'table': self.table, 'note': self.note}

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> 'WallOption':
        return cls(float(data['wall_mm']), float(data['inside_diameter_mm']), float(data['margin_mm']),
                   str(data.get('standard') or ''), str(data.get('table') or ''), str(data.get('note') or ''))


@dataclass(frozen=True, slots=True)
class WallOptions:
    """The governing minimum and the nearest adequate standard walls (at most ``OPTION_COUNT``)."""
    outside_diameter_mm: float
    calculated_wall_mm: float
    floor_mm: float | None
    minimum_mm: float
    options: tuple[WallOption, ...]

    @property
    def floor_governs(self) -> bool:
        """True when the code minimum is thicker than the calculated wall."""
        return self.floor_mm is not None and self.floor_mm > self.calculated_wall_mm + TOLERANCE_MM

    def to_dict(self) -> dict[str, object]:
        return {'outside_diameter_mm': self.outside_diameter_mm, 'calculated_wall_mm': self.calculated_wall_mm,
                'floor_mm': self.floor_mm, 'minimum_mm': self.minimum_mm,
                'options': [option.to_dict() for option in self.options]}

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> 'WallOptions':
        floor = data.get('floor_mm')
        return cls(float(data['outside_diameter_mm']), float(data['calculated_wall_mm']),
                   None if floor is None else float(floor), float(data['minimum_mm']),
                   tuple(WallOption.from_dict(item) for item in data.get('options') or ()))


@dataclass(frozen=True, slots=True)
class WallChoice:
    """The wall the user settled on, with the geometry that follows from it."""
    mode: str
    wall_mm: float
    inside_diameter_mm: float
    margin_mm: float
    listed: bool
    standard: str = ''
    table: str = ''

    def to_dict(self) -> dict[str, object]:
        return {'mode': self.mode, 'wall_mm': self.wall_mm, 'inside_diameter_mm': self.inside_diameter_mm,
                'margin_mm': self.margin_mm, 'listed': self.listed, 'standard': self.standard, 'table': self.table}


def round_up_2(value: float) -> float:
    """Round up to two decimals, so a quoted minimum is never below the real one."""
    return math.ceil(value * 100 - 1e-9) / 100


def wall_options(calculated_mm: float, outside_mm: float, *, floor_mm: float | None = None,
                 standard_walls: Iterable[StandardWall] = (), count: int = OPTION_COUNT) -> WallOptions:
    """The ``count`` thinnest standard walls that are not below the governing minimum.

    Repeated thicknesses (several schedules with the same wall) are listed once; the first row in
    (standard, table, thickness) order supplies the source. Thicker walls that would leave no bore are dropped.
    """
    _positive(calculated_mm, 'result.required_wall_thickness')
    _positive(outside_mm, 'field.pipe_outside_diameter')
    if floor_mm is not None:
        _positive(floor_mm, 'result.required_wall_thickness')
    minimum = max(float(calculated_mm), float(floor_mm or 0.0))
    seen: dict[float, StandardWall] = {}
    for row in sorted(standard_walls, key=lambda r: (r.wall_mm, r.standard, r.table, r.note)):
        wall = float(row.wall_mm)
        if not math.isfinite(wall) or wall <= 0 or wall < minimum - TOLERANCE_MM or outside_mm - 2 * wall <= 0:
            continue
        seen.setdefault(round(wall, 6), row)
    chosen = sorted(seen.values(), key=lambda r: r.wall_mm)[:max(0, count)]
    options = tuple(WallOption(float(r.wall_mm), outside_mm - 2 * float(r.wall_mm), float(r.wall_mm) - minimum,
                               r.standard, r.table, r.note) for r in chosen)
    return WallOptions(float(outside_mm), float(calculated_mm), None if floor_mm is None else float(floor_mm),
                       minimum, options)


def choose_wall(options: WallOptions, mode: str, manual_mm: float | None = None) -> WallChoice | None:
    """Resolve the user's choice; ``None`` when "recommended" is asked for but no standard wall is adequate.

    Raises ``ValidationError`` for an unknown mode, a missing/non-positive manual value, a manual value below the
    governing minimum (``params['minimum']`` is the minimum rounded up to 0,01 mm, as a number for the caller to
    format in the active language), or one that leaves no bore.
    """
    if mode == RECOMMENDED:
        if not options.options:
            return None
        first = options.options[0]
        return WallChoice(RECOMMENDED, first.wall_mm, first.inside_diameter_mm, first.margin_mm, True,
                          first.standard, first.table)
    if mode != MANUAL:
        raise ValidationError(ValidationIssue('selection_required', 'field.wall_selection_mode'))
    if manual_mm is None:
        raise ValidationError(ValidationIssue('required', FIELD_KEY))
    _positive(manual_mm, FIELD_KEY)
    wall = float(manual_mm)
    if wall < options.minimum_mm - TOLERANCE_MM:
        raise ValidationError(ValidationIssue('wall_below_minimum', FIELD_KEY,
                                              {'minimum': round_up_2(options.minimum_mm)}))
    inside = options.outside_diameter_mm - 2 * wall
    if inside <= 0:
        raise ValidationError(ValidationIssue('wall_exceeds_outside', FIELD_KEY))
    listed = next((o for o in options.options if abs(o.wall_mm - wall) <= LISTED_TOLERANCE_MM), None)
    return WallChoice(MANUAL, wall, inside, wall - options.minimum_mm, listed is not None,
                      listed.standard if listed else '', listed.table if listed else '')
