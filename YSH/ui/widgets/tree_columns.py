"""Content-aware Treeview column widths: headings and cell texts are not cut while the text is of normal length."""
from __future__ import annotations

from tkinter import font as tkfont
from ui.theme import typography

COLUMN_CAP = 420
COLUMN_MARGIN = 34  # cell padding plus the heading padding on both sides


def fitted_width(base: int, heading_px: int, cell_px: list[int], cap: int = COLUMN_CAP, margin: int = COLUMN_MARGIN) -> int:
    """The designed width, widened to the longest heading or cell text (never narrower, never above the cap)."""
    return max(base, min(cap, max([heading_px, *cell_px]) + margin))


def fit_tree_columns(tree, base_widths: dict[str, int]) -> None:
    """Widen the listed columns of an already filled tree; narrower designs stay as they were."""
    body = tkfont.Font(tree, font=typography.BODY)
    bold = tkfont.Font(tree, font=typography.BODY_BOLD)
    items = tree.get_children()
    for column, base in base_widths.items():
        cells = [body.measure(str(tree.set(item, column))) for item in items]
        tree.column(column, width=fitted_width(base, bold.measure(str(tree.heading(column, "text"))), cells))
