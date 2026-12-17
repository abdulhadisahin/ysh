"""Styles of the one-line pipe source strip (Discharge and Suction pages); presentation only."""
from __future__ import annotations

from tkinter import ttk

from ui.theme import colors, typography
from ui.theme.pipe_pilot import PIPE_INPUT_BORDER


def configure_pipe_strip(style: ttk.Style) -> None:
    """A white bar with a hairline border; the status is a tinted tag whose colour carries the meaning."""
    style.configure("PipeStrip.TFrame", background=colors.WHITE, bordercolor=PIPE_INPUT_BORDER, borderwidth=1, relief="solid")
    style.configure("PipeStripInner.TFrame", background=colors.WHITE)
    style.configure("PipeStripCaption.TLabel", background=colors.WHITE, foreground=colors.TEXT_SECONDARY, font=typography.MUTED)
    style.configure("PipeStripSummary.TLabel", background=colors.WHITE, foreground=colors.TEXT_PRIMARY, font=typography.BODY)
    style.configure("PipeStripHint.TLabel", background=colors.WHITE, foreground=colors.TEXT_SECONDARY, font=typography.BODY)
    style.configure("PipeStripError.TLabel", background=colors.WHITE, foreground=colors.ERROR, font=typography.BODY)
    tag = {"font": typography.BODY, "padding": (10, 2)}
    style.configure("PipeStripPillSuccess.TLabel", background=colors.SUCCESS_SURFACE, foreground=colors.SUCCESS, **tag)
    style.configure("PipeStripPillWarning.TLabel", background=colors.WARNING_SURFACE, foreground=colors.GOLD_DARK, **tag)
    style.configure("PipeStripPillNeutral.TLabel", background=colors.SURFACE_ALT, foreground=colors.TEXT_SECONDARY, **tag)
