"""The rounded button surfaces are drawn per row, with exactly the pixels the per-pixel rule gave."""
from __future__ import annotations

import pytest

from ui.widgets.rounded_geometry import inside_span, outside_pixels, surface_rows


def oracle_inside(x: int, y: int, width: int, height: int, radius: int) -> bool:
    """The original per-pixel rule (kept here as the independent reference)."""
    if x < 0 or y < 0 or x >= width or y >= height:
        return False
    nearest_x = min(max(x, radius), width - radius - 1)
    nearest_y = min(max(y, radius), height - radius - 1)
    return (x - nearest_x) ** 2 + (y - nearest_y) ** 2 <= radius**2


def oracle_pixel(x: int, y: int, width: int, height: int, radius: int, outside: str, fill: str, border: str) -> str:
    if not oracle_inside(x, y, width, height, radius):
        return outside
    if oracle_inside(x - 1, y - 1, width - 2, height - 2, max(radius - 1, 1)):
        return fill
    return border


SIZES = (1, 2, 3, 4, 5, 8, 9, 15, 20, 36, 37, 100)
RADII = (1, 2, 3, 5, 9, 12, 20)


@pytest.mark.parametrize("radius", RADII)
def test_a_row_is_exactly_the_interval_the_per_pixel_rule_gives(radius: int) -> None:
    for width in SIZES:
        for height in SIZES:
            for y in range(-1, height + 1):
                expected = [x for x in range(-1, width + 1) if oracle_inside(x, y, width, height, radius)]
                span = inside_span(y, width, height, radius)
                if not expected:
                    assert span is None, (width, height, radius, y)
                else:
                    assert span == (expected[0], expected[-1]), (width, height, radius, y)
                    assert expected == list(range(expected[0], expected[-1] + 1))


@pytest.mark.parametrize("radius", RADII)
def test_the_surface_rows_paint_every_pixel_with_the_old_colour(radius: int) -> None:
    for width in SIZES:
        for height in SIZES:
            rows = list(surface_rows(width, height, radius, "O", "F", "B"))
            assert len(rows) == height
            for y, runs in enumerate(rows):
                painted = [""] * width
                cursor = 0
                for start, end, color in runs:
                    assert start == cursor and end > start, (width, height, radius, y, runs)  # contiguous, no empty run
                    painted[start:end] = [color] * (end - start)
                    cursor = end
                assert cursor == width
                assert painted == [oracle_pixel(x, y, width, height, radius, "O", "F", "B") for x in range(width)], (width, height, radius, y)


def test_neighbouring_runs_of_one_colour_are_joined_and_a_typical_button_needs_few_runs() -> None:
    rows = list(surface_rows(180, 40, 9, "#EEF2F5", "#FFFFFF", "#102B46"))
    assert all(a[2] != b[2] for runs in rows for a, b in zip(runs, runs[1:], strict=False))
    assert max(len(runs) for runs in rows) <= 5
    assert sum(len(runs) for runs in rows) < 40 * 5


@pytest.mark.parametrize("radius", (2, 5, 9))
def test_the_transparent_corner_pixels_are_the_outside_pixels(radius: int) -> None:
    for width, height in ((36, 36), (120, 36), (190, 44), (9, 40)):
        expected = {(x, y) for y in range(height) for x in range(width) if not oracle_inside(x, y, width, height, radius)}
        found = list(outside_pixels(width, height, radius))
        assert len(found) == len(set(found)) and set(found) == expected
