"""One stacked bar and a written legend: how much of the system head is static height, friction and local losses."""
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from core.head_breakdown import FRICTION, LOCAL, STATIC, HeadShare
from ui.formatting import format_input_number, format_user_number
from ui.theme import colors

BAR_HEIGHT = 18
SWATCH = 10
# Dark, mid and light: the three segments differ in lightness as well as in hue, and every one is also named in the legend.
SEGMENT_COLORS = {STATIC: colors.NAVY, FRICTION: colors.SHELL_CYAN, LOCAL: colors.GOLD}
LABEL_KEYS = {STATIC: "result.head_static", FRICTION: "result.head_friction", LOCAL: "result.head_local"}


def percent_text(fraction: float) -> str:
    """"%88,2" for 0.882 (one decimal, decimal comma)."""
    return format_input_number(f"{fraction * 100:.1f}")


class HeadBreakdownBar(ttk.Frame):
    def __init__(self, parent: tk.Misc, translate: Callable[..., str]) -> None:
        super().__init__(parent)
        self._tr = translate
        self._shares: tuple[HeadShare, ...] = ()
        self.columnconfigure(0, weight=1)
        self._title = ttk.Label(self, style="ResultMetricLabel.TLabel")
        self._title.grid(row=0, column=0, sticky="w")
        self._bar = tk.Canvas(self, height=BAR_HEIGHT, highlightthickness=0, bd=0, background=colors.BORDER)
        self._bar.grid(row=1, column=0, sticky="ew", pady=(4, 6))
        self._bar.bind("<Configure>", self._draw)
        self._legend = ttk.Frame(self)
        self._legend.grid(row=2, column=0, sticky="ew")
        self._items: dict[str, ttk.Label] = {}
        for column, key in enumerate((STATIC, FRICTION, LOCAL)):
            self._legend.columnconfigure(column, weight=1, uniform="head_share")
            cell = ttk.Frame(self._legend)
            cell.grid(row=0, column=column, sticky="nw", padx=(0 if column == 0 else 6, 0))
            tk.Frame(cell, width=SWATCH, height=SWATCH, background=SEGMENT_COLORS[key]).grid(row=0, column=0, sticky="nw", padx=(0, 4), pady=(3, 0))
            label = ttk.Label(cell, style="ResultMetricLabel.TLabel", justify="left")
            label.grid(row=0, column=1, sticky="w")
            self._items[key] = label
        self.refresh_texts()

    @property
    def shares(self) -> tuple[HeadShare, ...]:
        return self._shares

    def set_shares(self, shares: tuple[HeadShare, ...]) -> None:
        """Show the bar for these shares; no shares hide it."""
        self._shares = tuple(shares)
        self.refresh_texts()
        self._draw()
        (self.grid if self._shares else self.grid_remove)()

    def clear(self) -> None:
        self.set_shares(())

    def refresh_texts(self) -> None:
        self._title.configure(text=self._tr("result.head_breakdown"))
        by_key = {share.key: share for share in self._shares}
        for key, label in self._items.items():
            share = by_key.get(key)
            name = self._tr(LABEL_KEYS[key])
            label.configure(text=name if share is None else f"{name}\n{format_user_number(share.value_m)} m · {self._tr('result.head_share', percent=percent_text(share.fraction))}")

    def _draw(self, _event: object = None) -> None:
        self._bar.delete("all")
        width = self._bar.winfo_width()
        if not self._shares or width <= 1:
            return
        left, cumulative = 0, 0.0
        for share in self._shares:
            cumulative += share.fraction
            right = width if share is self._shares[-1] else round(width * cumulative)
            if share.fraction > 0 and right > left:
                self._bar.create_rectangle(left, 0, right, BAR_HEIGHT, fill=SEGMENT_COLORS[share.key], width=0)
            left = max(left, right)
