"""ASME B36.19M stainless-steel pipe: SCH 5S and SCH 10S (DN / NPS, OD, wall).

Source of the values: the D243 pipe-diameter workbook table (SCH 5s / SCH 10s columns),
cross-checked against ASME B36.19M. Outside diameters of DN10-DN250 are the
workbook's. DN125 is kept at the workbook's 139.7 mm; ASME B36.19M lists NPS 5 as
141.3 mm, so confirm which one the project should use. DN300 and larger use the
standard ASME values.
"""
from __future__ import annotations

from collections.abc import Iterator

SCH10S_CODE = "ASME_B36_19_SCH10S"
SCH5S_CODE = "ASME_B36_19_SCH5S"
SCH10S_NAME = "ASME B36.19M SCH 10S"
SCH5S_NAME = "ASME B36.19M SCH 5S"
SOURCE = "ASME B36.19M"
DESCRIPTION_10S = "ASME B36.19M stainless steel pipe, schedule 10S (DN10-DN600)."
DESCRIPTION_5S = "ASME B36.19M stainless steel pipe, schedule 5S (DN10-DN600)."

# (DN, outside diameter mm, SCH 5S wall mm, SCH 10S wall mm)
_ROWS: tuple[tuple[str, float, float, float], ...] = (
    ("DN10", 17.15, 1.245, 1.651),
    ("DN15", 21.34, 1.651, 2.108),
    ("DN20", 26.67, 1.651, 2.108),
    ("DN25", 33.4, 1.651, 2.769),
    ("DN32", 42.16, 1.651, 2.769),
    ("DN40", 48.3, 1.651, 2.769),
    ("DN50", 60.33, 1.651, 2.769),
    ("DN65", 73.03, 2.108, 3.048),
    ("DN80", 88.9, 2.108, 3.048),
    ("DN90", 101.6, 2.108, 3.048),
    ("DN100", 114.3, 2.108, 3.048),
    ("DN125", 139.7, 2.769, 3.404),
    ("DN150", 168.3, 2.769, 3.404),
    ("DN200", 219.1, 2.769, 3.759),
    ("DN250", 273.05, 3.404, 4.191),
    ("DN300", 323.85, 3.962, 4.572),
    ("DN350", 355.6, 3.962, 4.775),
    ("DN400", 406.4, 4.191, 4.775),
    ("DN450", 457.2, 4.191, 4.775),
    ("DN500", 508.0, 4.775, 5.537),
    ("DN600", 609.6, 5.537, 6.35),
)


def _sizes(column: int) -> Iterator[tuple[str, float, float, float]]:
    for row in _ROWS:
        nominal, outside, wall = row[0], row[1], row[column]
        yield nominal, outside, wall, round(outside - 2 * wall, 6)


def iter_sch10s_pipe_sizes() -> Iterator[tuple[str, float, float, float]]:
    """Yield (DN, OD, wall, inside diameter) for SCH 10S."""
    return _sizes(3)


def iter_sch5s_pipe_sizes() -> Iterator[tuple[str, float, float, float]]:
    """Yield (DN, OD, wall, inside diameter) for SCH 5S."""
    return _sizes(2)


STANDARDS = (
    (SCH10S_CODE, SCH10S_NAME, DESCRIPTION_10S, iter_sch10s_pipe_sizes),
    (SCH5S_CODE, SCH5S_NAME, DESCRIPTION_5S, iter_sch5s_pipe_sizes),
)
