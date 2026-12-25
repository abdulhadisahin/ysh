"""The intermediate values of a calculation page that can be typed over (widgets only; behaviour is in ui.manual_entry)."""
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk
from typing import NamedTuple

from engineering.manual_values import STEPS
from ui.manual_entry import ManualEntrySet
from ui.widgets.numeric_input import numeric_entry

REASON_SUGGESTIONS = (
    "manual.reason.suggestion.moody",
    "manual.reason.suggestion.document",
    "manual.reason.suggestion.manufacturer",
)


class _Look(NamedTuple):
    """The ttk styles of the card the block sits in (a result card and an input card use different surfaces)."""

    frame: str = "TFrame"
    label: str = "ResultMetricLabel.TLabel"
    unit: str = "ResultMetricLabel.TLabel"


class _Row:
    """The widgets of one step."""

    def __init__(self, parent: ttk.Frame, line: int, key: str, look: "_Look") -> None:
        self.key = key
        self.frame = ttk.Frame(parent, style=look.frame)
        self.frame.grid(row=line, column=0, sticky="ew", pady=(3, 0))
        self.frame.columnconfigure(0, weight=1)
        self.text = tk.StringVar()
        self.label = ttk.Label(self.frame, style=look.label)
        self.entry = numeric_entry(self.frame, textvariable=self.text, justify="right")
        self.unit = ttk.Label(self.frame, text=STEPS[key][1] or " ", style=look.unit, width=5)
        self.chip = ttk.Label(self.frame, width=11)
        self.label.grid(row=0, column=0, sticky="w")
        self.entry.grid(row=0, column=1, padx=(8, 0))
        self.unit.grid(row=0, column=2, sticky="w", padx=(6, 0))
        self.chip.grid(row=0, column=3, padx=(8, 0))
        self.note_line = ttk.Frame(self.frame, style=look.frame)
        self.note_line.grid(row=1, column=0, columnspan=4, sticky="e", pady=(2, 0))
        self.note = ttk.Label(self.note_line, style="ManualNote.TLabel")
        self.restore = ttk.Button(self.note_line)
        self.restore.ysh_compact = True
        self.note.grid(row=0, column=0, sticky="e")
        self.restore.grid(row=0, column=1, padx=(8, 0))


class ManualValueBlock(ttk.Frame):
    """One row per step, one reason for the hand-entered ones, and a banner that counts them.

    ``on_change`` is told which step changed (``None`` when it was the reason), so a two-stage page can
    invalidate only the stage that depends on it.
    """

    def __init__(self, parent: tk.Misc, boxes: ManualEntrySet, translate: Callable[..., str],
                 on_change: Callable[[str | None], None], *, frame_style: str = "TFrame",
                 label_style: str = "ResultMetricLabel.TLabel", unit_style: str | None = None) -> None:
        look = _Look(frame_style, label_style, unit_style or label_style)
        super().__init__(parent, style=frame_style)
        self._boxes = boxes
        self._translate = translate
        self._on_change = on_change
        self._busy = False
        self.columnconfigure(0, weight=1)
        self._banner = ttk.Label(self, style="ManualChipBanner.TLabel")
        self._banner.grid(row=0, column=0, sticky="e")
        self._rows = {key: _Row(self, 1 + index, key, look) for index, key in enumerate(boxes.entries)}
        reason_line = 1 + len(self._rows)
        self._reason_frame = ttk.Frame(self, style=frame_style)
        self._reason_frame.grid(row=reason_line, column=0, sticky="ew", pady=(8, 0))
        self._reason_frame.columnconfigure(1, weight=1)
        self._reason_label = ttk.Label(self._reason_frame, style=label_style)
        self._reason = tk.StringVar()
        self._reason_box = ttk.Combobox(self._reason_frame, textvariable=self._reason, width=30)
        self._reason_help = ttk.Label(self._reason_frame, style="ManualNote.TLabel", wraplength=300, justify="left")
        self._reason_label.grid(row=0, column=0, sticky="w")
        self._reason_box.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self._reason_help.grid(row=1, column=0, columnspan=2, sticky="w")
        for key, row in self._rows.items():
            row.text.trace_add("write", lambda *_a, key=key: self._typed(key))
            row.entry.bind("<FocusOut>", lambda _e, key=key: self._left(key), add="+")
            row.restore.configure(command=lambda key=key: self._restore(key))
        self._reason.trace_add("write", self._reason_typed)
        self.refresh_texts()

    # --- events ------------------------------------------------------------------------------
    def _typed(self, key: str) -> None:
        if self._busy:
            return
        self._boxes.entries[key].edit(self._rows[key].text.get())
        self._sync()
        self._on_change(key)

    def _left(self, key: str) -> None:
        if self._boxes.entries[key].settle():
            self.refresh()
            self._on_change(key)

    def _restore(self, key: str) -> None:
        self._boxes.entries[key].restore()
        self.refresh()
        self._on_change(key)

    def _reason_typed(self, *_args: object) -> None:
        if self._busy:
            return
        self._boxes.reason = self._reason.get()
        self._on_change(None)

    # --- showing the state ---------------------------------------------------------------------
    def refresh(self) -> None:
        """Show the state of the boxes: the typed texts, the tags, the notes, the banner and the reason line."""
        self._busy = True
        try:
            for key, row in self._rows.items():
                text = self._boxes.entries[key].text
                if row.text.get() != text:
                    row.text.set(text)
            if self._reason.get() != self._boxes.reason:
                self._reason.set(self._boxes.reason)
        finally:
            self._busy = False
        self._sync()

    def _sync(self) -> None:
        tr = self._translate
        for key, row in self._rows.items():
            entry = self._boxes.entries[key]
            row.chip.configure(text=tr("manual.chip.manual" if entry.manual else "manual.chip.calculated"),
                               style="ManualChipManual.TLabel" if entry.manual else "ManualChipCalculated.TLabel")
            if entry.manual:
                note = entry.note
                row.note.configure(text="" if note is None else tr("manual.calculated_value", value=note))
                row.note_line.grid()
            else:
                row.note_line.grid_remove()
        count = self._boxes.count
        if count:
            self._banner.configure(text=tr("manual.banner", count=count))
            self._banner.grid()
            self._reason_box.grid()
            self._reason_label.grid()
            self._reason_help.grid_remove()
        else:
            self._banner.grid_remove()
            self._reason_box.grid_remove()
            self._reason_label.grid_remove()
            self._reason_help.grid()

    def refresh_texts(self) -> None:
        """Translate every label (the language can change while the page is open)."""
        tr = self._translate
        for key, row in self._rows.items():
            symbol, _unit, field_key, _zero = STEPS[key]
            row.label.configure(text=f"{tr(field_key)} {symbol}")
            row.restore.configure(text=tr("manual.restore.calculated"))
        self._reason_label.configure(text=tr("manual.reason.label"))
        self._reason_help.configure(text=tr("manual.reason.help"))
        self._reason_box.configure(values=tuple(tr(key) for key in REASON_SUGGESTIONS))
        self._sync()
