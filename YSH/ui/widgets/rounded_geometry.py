"""Row-by-row shape of the rounded button surfaces (no Tk), so a surface costs a few runs per row, not one test per pixel.

The rule is the one the buttons always used: a pixel is inside the rounded rectangle when its distance to the nearest point of the
inner rectangle (the shape shrunk by ``radius`` on every side) is at most ``radius``. Per row that is one interval, found with an
integer square root, so the result is exactly the per-pixel result.
"""
from __future__ import annotations

from collections.abc import Iterator
from math import isqrt

Run = tuple[int, int, str]  # (first x, x after the last, colour)


def inside_span(y: int, width: int, height: int, radius: int) -> tuple[int, int] | None:
    """The first and last x inside the rounded rectangle on row ``y``; None when the row has none."""
    if width <= 0 or height <= 0 or y < 0 or y >= height:
        return None
    nearest_y = min(max(y, radius), height - radius - 1)
    rest = radius * radius - (y - nearest_y) ** 2
    if rest < 0:
        return None
    reach = isqrt(rest)
    low, high = radius, width - radius - 1
    first = max(0, min(low, high) - reach)
    last = min(width - 1, high + reach)
    return (first, last) if first <= last else None


def surface_rows(width: int, height: int, radius: int, outside: str, fill: str, border: str) -> Iterator[list[Run]]:
    """For every row, the colour runs of the button surface: outside | border | fill | border | outside."""
    inner_radius = max(radius - 1, 1)
    for y in range(height):
        outer = inside_span(y, width, height, radius)
        if outer is None:
            yield [(0, width, outside)]
            continue
        first, last = outer
        inner = inside_span(y - 1, width - 2, height - 2, inner_radius)
        runs: list[Run] = []
        if first > 0:
            runs.append((0, first, outside))
        if inner is None:
            runs.append((first, last + 1, border))
        else:
            inner_first, inner_last = max(first, inner[0] + 1), min(last, inner[1] + 1)
            if inner_first > inner_last:
                runs.append((first, last + 1, border))
            else:
                if inner_first > first:
                    runs.append((first, inner_first, border))
                runs.append((inner_first, inner_last + 1, fill))
                if last > inner_last:
                    runs.append((inner_last + 1, last + 1, border))
        if last + 1 < width:
            runs.append((last + 1, width, outside))
        yield _merged(runs)


def _merged(runs: list[Run]) -> list[Run]:
    merged: list[Run] = []
    for start, end, color in runs:
        if merged and merged[-1][2] == color and merged[-1][1] == start:
            merged[-1] = (merged[-1][0], end, color)
        else:
            merged.append((start, end, color))
    return merged


def outside_pixels(width: int, height: int, radius: int) -> Iterator[tuple[int, int]]:
    """Every (x, y) outside the rounded rectangle (the corners), which a transparent surface must not paint."""
    for y in range(height):
        span = inside_span(y, width, height, radius)
        if span is None:
            yield from ((x, y) for x in range(width))
            continue
        yield from ((x, y) for x in range(span[0]))
        yield from ((x, y) for x in range(span[1] + 1, width))
