"""Styles of the small tag that says whether a result box is calculated or entered by hand; presentation only."""
from __future__ import annotations

from tkinter import ttk

from ui.theme import colors, typography
from ui.theme.pipe_strip import PILLS


def configure_manual_chip(style: ttk.Style) -> None:
    """The colour carries the meaning (gold = entered by hand), the word carries it for everyone."""
    tag = {"font": typography.MUTED, "padding": (8, 1), "anchor": "center"}
    for name, kind in (("Calculated", "Neutral"), ("Manual", "Warning")):
        foreground, background = PILLS[kind]
        style.configure(f"ManualChip{name}.TLabel", background=background, foreground=foreground, **tag)
    style.configure("ManualChipBanner.TLabel", background=PILLS["Warning"][1], foreground=PILLS["Warning"][0],
                    font=typography.BODY, padding=(10, 2))
    style.configure("ManualNote.TLabel", background=colors.CARD_SURFACE, foreground=colors.TEXT_MUTED, font=typography.MUTED)
