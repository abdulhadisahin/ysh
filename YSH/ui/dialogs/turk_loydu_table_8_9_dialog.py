"""Türk Loydu Table 8.9 (safety factors A and B): a quiet reference table that marks the project's material and the B in use."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from engineering.turk_loydu_table_8_9 import (
    NOT_COVERED,
    ROW,
    TABLE_8_9_FOOTNOTE,
    TABLE_8_9_ROWS,
    UNDETERMINED,
    Table89View,
)
from i18n.translator import Translator
from ui.formatting import format_user_number
from ui.theme.spacing import LG, MD, SM, XS

_DASH = "—"
_WRAP = 686
_NAME_WIDTH = 270
_VALUE_WIDTH = 104


class TurkLoyduTable89Dialog:
    """Reference only: it never changes the calculation, the typed B or the material."""

    def __init__(
        self,
        parent: tk.Misc,
        translate: Callable[..., str] | None = None,
        *,
        material_name: str = "",
        view: Table89View | None = None,
        safety_factor: float | None = None,
    ) -> None:
        self._tr = translate or Translator().translate
        self._material_name = material_name
        self._view = view or Table89View(UNDETERMINED)
        self._safety_factor = safety_factor
        dialog = self._dialog = tk.Toplevel(parent)
        dialog.title(self._tr("pipe.source_notes_title"))
        dialog.transient(parent)
        dialog.resizable(False, False)
        body = ttk.Frame(dialog, padding=LG, style="Table89.TFrame")
        body.pack(fill="both", expand=True)
        self._text(body, "table89.source", "Table89Muted.TLabel").pack(anchor="w")
        self._text(body, "table89.method", "Table89Body.TLabel").pack(anchor="w", pady=(SM, 0))
        self._text(body, "table89.classes", "Table89Muted.TLabel").pack(anchor="w", pady=(SM, 0))
        self._strip(body)
        self._table(body)
        self._legend(body)
        footnote = ttk.Label(body, text=TABLE_8_9_FOOTNOTE, wraplength=_WRAP, justify="left", style="Table89Muted.TLabel")
        footnote.pack(anchor="w", pady=(MD, 0))
        ttk.Button(body, text=self._tr("table89.close"), command=dialog.destroy).pack(anchor="e", pady=(MD, 0))
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.focus_set()

    def _text(self, parent: tk.Misc, key: str, style: str, **values: str) -> ttk.Label:
        return ttk.Label(parent, text=self._tr(key, **values) if values else self._tr(key), wraplength=_WRAP, justify="left", style=style)

    def _strip(self, parent: tk.Misc) -> None:
        """The project's material and the B in use, then one plain sentence when the table cannot place them."""
        strip = ttk.Frame(parent, style="Table89.TFrame")
        strip.pack(anchor="w", pady=(MD, 0))
        name = self._material_name
        pills = [self._tr("table89.material", name=name) if name else self._tr("table89.no_material")]
        if self._safety_factor is not None:
            pills.append(self._tr("table89.safety", value=format_user_number(self._safety_factor)))
        for column, text in enumerate(pills):
            ttk.Label(strip, text=text, style="Table89Pill.TLabel").grid(row=0, column=column, padx=(0, SM))
        status = self._view.status
        if status == NOT_COVERED:
            note = self._tr("table89.not_covered")
        elif status == UNDETERMINED:
            note = self._tr("table89.undetermined")
        elif self._view.b_outside_table and self._safety_factor is not None:
            note = self._tr("table89.b_outside", value=format_user_number(self._safety_factor))
        else:
            return
        ttk.Label(parent, text=note, wraplength=_WRAP, justify="left", style="Table89Muted.TLabel").pack(anchor="w", pady=(SM, 0))

    def _table(self, parent: tk.Misc) -> None:
        grid = ttk.Frame(parent, style="Table89.TFrame")
        grid.pack(fill="x", pady=(MD, 0))
        grid.columnconfigure(0, weight=1, minsize=_NAME_WIDTH)
        for column in range(1, 5):
            grid.columnconfigure(column, minsize=_VALUE_WIDTH)
        ttk.Label(grid, text=self._tr("table89.col.material"), style="Table89Head.TLabel", padding=(SM, XS)).grid(row=0, column=0, rowspan=2, sticky="sw")
        ttk.Label(grid, text=self._tr("table89.col.class_i"), style="Table89Head.TLabel", anchor="center", padding=(0, XS)).grid(row=0, column=1, columnspan=2, sticky="ew")
        ttk.Label(grid, text=self._tr("table89.col.class_ii_iii"), style="Table89Head.TLabel", anchor="center", padding=(0, XS)).grid(row=0, column=3, columnspan=2, sticky="ew")
        for column, (letter, basis, style) in enumerate(
            (("a", "a_basis", "Table89HeadMuted.TLabel"), ("b", "b_basis", "Table89Head.TLabel")) * 2, start=1
        ):
            text = f"{self._tr('table89.col.' + letter)}\n{self._tr('table89.col.' + basis)}"
            ttk.Label(grid, text=text, style=style, anchor="center", justify="center", padding=(0, XS)).grid(row=1, column=column, sticky="ew")
        self._line(grid, 2, "Table89Strong.TFrame")
        for index, data in enumerate(TABLE_8_9_ROWS):
            row = 3 + 2 * index
            highlighted = self._view.status == ROW and self._view.row == index
            self._name_cell(grid, row, data.material, highlighted)
            cells = ((data.class_i_a, False), (data.class_i_b, True), (data.class_ii_iii_a, False), (data.class_ii_iii_b, True))
            for column, (text, is_b) in enumerate(cells, start=1):
                matched = highlighted and is_b and self._view.b_cells[column // 2 - 1]
                self._value_cell(grid, row, column, text, highlighted, is_b, matched)
            if index < len(TABLE_8_9_ROWS) - 1:
                self._line(grid, row + 1, "Table89Line.TFrame")

    @staticmethod
    def _line(grid: tk.Misc, row: int, style: str) -> None:
        ttk.Frame(grid, height=1, style=style).grid(row=row, column=0, columnspan=5, sticky="ew")

    def _name_cell(self, grid: tk.Misc, row: int, text: str, highlighted: bool) -> None:
        if not highlighted:
            ttk.Label(grid, text=text, style="Table89Cell.TLabel", padding=(SM, SM)).grid(row=row, column=0, sticky="nsew")
            return
        cell = ttk.Frame(grid, style="Table89Row.TFrame")
        cell.grid(row=row, column=0, sticky="nsew")
        ttk.Label(cell, text=text, style="Table89RowName.TLabel", padding=(SM, SM, SM, 0)).pack(anchor="w")
        note = self._tr("table89.your_material")
        if self._material_name:
            note = f"{note}: {self._material_name}"
        ttk.Label(cell, text=note, style="Table89RowNote.TLabel", padding=(SM, 0, SM, SM)).pack(anchor="w")

    def _value_cell(self, grid: tk.Misc, row: int, column: int, text: str, highlighted: bool, is_b: bool, matched: bool) -> None:
        shown = _DASH if text == "-" else text
        muted = text == "-" or not is_b
        if matched:
            holder = ttk.Frame(grid, style="Table89Row.TFrame")
            holder.grid(row=row, column=column, sticky="nsew")
            ring = ttk.Frame(holder, style="Table89Match.TFrame")
            ring.pack(padx=SM, pady=XS)
            ttk.Label(ring, text=shown, style="Table89MatchValue.TLabel", anchor="center", padding=(MD, XS)).pack()
            return
        prefix = "Table89RowCell" if highlighted else "Table89Cell"
        style = f"{prefix}Muted.TLabel" if muted else f"{prefix}.TLabel"
        ttk.Label(grid, text=shown, style=style, anchor="center", padding=(0, SM)).grid(row=row, column=column, sticky="nsew")

    def _legend(self, parent: tk.Misc) -> None:
        legend = ttk.Frame(parent, style="Table89.TFrame")
        legend.pack(anchor="w", pady=(SM, 0))
        column = 0
        if self._view.status == ROW:
            ttk.Frame(legend, width=12, height=12, style="Table89Swatch.TFrame").grid(row=0, column=column, padx=(0, XS))
            ttk.Label(legend, text=self._tr("table89.legend.row"), style="Table89Muted.TLabel").grid(row=0, column=column + 1, padx=(0, MD))
            ttk.Frame(legend, width=12, height=12, style="Table89Match.TFrame").grid(row=0, column=column + 2, padx=(0, XS))
            ttk.Label(legend, text=self._tr("table89.legend.b"), style="Table89Muted.TLabel").grid(row=0, column=column + 3, padx=(0, MD))
            column += 4
        ttk.Label(legend, text=self._tr("table89.legend.dash"), style="Table89Muted.TLabel").grid(row=0, column=column)
