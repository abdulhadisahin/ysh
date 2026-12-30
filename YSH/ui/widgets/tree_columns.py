"""Content-aware Treeview column widths.

Headings are never cut and cell texts are not cut while there is room. The room is the width the tree has right
now: when the columns want more than that, the columns with the most slack above their floor give way first (their
cell text is cut, the detail pane shows it in full); when the floors alone do not fit, the tree scrolls sideways
instead of hiding a column. The plan is redone whenever the tree is resized.
"""
from __future__ import annotations

from functools import lru_cache
from tkinter import font as tkfont

from ui.theme import typography

COLUMN_CAP = 420
COLUMN_MARGIN = 34  # cell padding plus the heading padding on both sides


def fitted_width(base: int, heading_px: int, cell_px: list[int], cap: int = COLUMN_CAP, margin: int = COLUMN_MARGIN) -> int:
    """The designed width, widened to the longest heading or cell text (never narrower, never above the cap)."""
    return max(base, min(cap, max([heading_px, *cell_px]) + margin))


def plan_widths(desired: dict[str, int], floors: dict[str, int], available: int | None) -> dict[str, int]:
    """Column widths for ``available`` pixels.

    ``desired`` is what the content wants and ``floors`` what a column keeps at least (its heading). Too wide: the
    column with the most slack above its floor gives up a pixel at a time. Room left over goes to the first column."""
    widths = dict(desired)
    if not available or available <= 1 or not widths:
        return widths
    excess = sum(widths.values()) - available
    while excess > 0:
        column = max(widths, key=lambda name: widths[name] - floors[name])
        if widths[column] <= floors[column]:
            break  # only the floors are left: the tree scrolls sideways
        widths[column] -= 1
        excess -= 1
    if excess < 0:
        widths[next(iter(widths))] -= excess  # a negative excess is free room
    return widths


def fit_tree_columns(tree, base_widths: dict[str, int]) -> None:
    """Size the listed columns of an already filled tree and keep them sized when the tree is resized."""
    if not base_widths:
        return
    body = tkfont.Font(tree, font=typography.BODY)
    bold = tkfont.Font(tree, font=typography.BODY_BOLD)
    items = tree.get_children()
    width_of = lru_cache(maxsize=None)(body.measure)  # a list repeats the same words in many rows
    desired: dict[str, int] = {}
    floors: dict[str, int] = {}
    for column, base in base_widths.items():
        heading = bold.measure(str(tree.heading(column, "text")))
        cells = [width_of(str(tree.set(item, column))) for item in items]
        desired[column] = fitted_width(base, heading, cells)
        floors[column] = fitted_width(base, heading, [])
    tree._fit_plan = (desired, floors)
    _apply(tree)
    if not getattr(tree, "_fit_bound", False):
        tree._fit_bound = True
        tree.bind("<Configure>", lambda event: _apply(tree, event.width), add="+")


def _apply(tree, available: int | None = None) -> None:
    plan = getattr(tree, "_fit_plan", None)
    if plan is None:
        return
    desired, floors = plan
    if available is None:
        available = tree.winfo_width()
    widths = plan_widths(desired, floors, available)
    for column, width in widths.items():
        tree.column(column, width=width, minwidth=min(width, floors[column]))
