"""Styles of the Türk Loydu Table 8.9 (safety factor) window; presentation only."""
from __future__ import annotations

from tkinter import ttk

from ui.theme import colors, typography


def configure_table_89(style: ttk.Style) -> None:
    """Quiet table: muted A columns, strong B columns, the project's row and the B in use in the accent colour."""
    surface = colors.WHITE
    style.configure("Table89.TFrame", background=surface)
    style.configure("Table89Row.TFrame", background=colors.INFO_SURFACE)
    style.configure("Table89Match.TFrame", background=surface, bordercolor=colors.INFO, borderwidth=2, relief="solid")
    style.configure("Table89Line.TFrame", background=colors.DIVIDER)
    style.configure("Table89Strong.TFrame", background=colors.STRONG_BORDER)
    style.configure("Table89Swatch.TFrame", background=colors.INFO_SURFACE, bordercolor=colors.INFO, borderwidth=1, relief="solid")
    style.configure("Table89Body.TLabel", background=surface, foreground=colors.TEXT_PRIMARY, font=typography.BODY)
    style.configure("Table89Muted.TLabel", background=surface, foreground=colors.TEXT_SECONDARY, font=typography.MUTED)
    style.configure("Table89Head.TLabel", background=surface, foreground=colors.TEXT_PRIMARY, font=typography.BODY_BOLD)
    style.configure("Table89HeadMuted.TLabel", background=surface, foreground=colors.TEXT_MUTED, font=typography.BODY)
    style.configure("Table89Cell.TLabel", background=surface, foreground=colors.TEXT_PRIMARY, font=typography.BODY)
    style.configure("Table89CellMuted.TLabel", background=surface, foreground=colors.TEXT_MUTED, font=typography.BODY)
    style.configure("Table89RowCell.TLabel", background=colors.INFO_SURFACE, foreground=colors.TEXT_PRIMARY, font=typography.BODY)
    style.configure("Table89RowCellMuted.TLabel", background=colors.INFO_SURFACE, foreground=colors.TEXT_MUTED, font=typography.BODY)
    style.configure("Table89RowName.TLabel", background=colors.INFO_SURFACE, foreground=colors.INFO, font=typography.BODY_BOLD)
    style.configure("Table89RowNote.TLabel", background=colors.INFO_SURFACE, foreground=colors.INFO, font=typography.MUTED)
    style.configure("Table89MatchValue.TLabel", background=surface, foreground=colors.INFO, font=typography.BODY_BOLD)
    style.configure("Table89Pill.TLabel", background=colors.INFO_SURFACE, foreground=colors.INFO, font=typography.BODY, padding=(10, 4))
