"""Styles of the one-line pipe source strip (Discharge and Suction pages); presentation only."""
from __future__ import annotations

from tkinter import ttk

from ui.theme import colors, typography
from ui.theme.pipe_pilot import PIPE_INPUT_BORDER

SUCCESS_TEXT = "#0B6B3A"  # the status green is too light for small text on its own tint (3.4:1); this one reads at 6.1:1
# Text colour and tint of each status tag: the colour carries the meaning, the word carries it for everyone.
PILLS = {
    "Success": (SUCCESS_TEXT, colors.SUCCESS_SURFACE),
    "Warning": (colors.GOLD_DARK, colors.WARNING_SURFACE),
    "Neutral": (colors.TEXT_SECONDARY, colors.SURFACE_ALT),
}


def configure_pipe_strip(style: ttk.Style) -> None:
    """A white bar with a hairline border; the status is a tinted tag whose colour carries the meaning."""
    style.configure("PipeStrip.TFrame", background=colors.WHITE, bordercolor=PIPE_INPUT_BORDER, borderwidth=1, relief="solid")
    style.configure("PipeStripInner.TFrame", background=colors.WHITE)
    style.configure("PipeStripCaption.TLabel", background=colors.WHITE, foreground=colors.TEXT_SECONDARY, font=typography.MUTED)
    style.configure("PipeStripSummary.TLabel", background=colors.WHITE, foreground=colors.TEXT_PRIMARY, font=typography.BODY)
    style.configure("PipeStripHint.TLabel", background=colors.WHITE, foreground=colors.TEXT_SECONDARY, font=typography.BODY)
    style.configure("PipeStripError.TLabel", background=colors.WHITE, foreground=colors.ERROR, font=typography.BODY)
    tag = {"font": typography.BODY, "padding": (10, 2)}
    for kind, (foreground, background) in PILLS.items():
        style.configure(f"PipeStripPill{kind}.TLabel", background=background, foreground=foreground, **tag)
