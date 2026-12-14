"""One line that folds rarely changed inputs away while still telling what they are set to."""
from __future__ import annotations

from collections.abc import Callable, Iterable
import tkinter as tk
from tkinter import ttk


class AdvancedGroup:
    """Show a 'Gelişmiş' button and a one-line summary in place of widgets that already sit in a grid.

    The folded widgets keep their variables and values, so nothing is lost; the summary keeps the
    important setting in view while the group is closed.
    """

    def __init__(self, parent: tk.Misc, row: int, translate: Callable[..., str],
                 widgets: Iterable[tk.Misc], summary: Callable[[], str], *, columns: int = 3,
                 labels: tuple[str, str] = ("disclosure.advanced_open", "disclosure.advanced_close"),
                 summary_style: str = "Info.TLabel") -> None:
        self._translate = translate
        self._widgets = tuple(widgets)
        self._summary = summary
        self._labels = labels
        self.expanded = False
        self.button = ttk.Button(parent, command=self.toggle)
        self.button.grid(row=row, column=0, sticky="w", pady=(8, 3))
        self.summary_label = ttk.Label(parent, style=summary_style)
        self.summary_label.grid(row=row, column=1, columnspan=max(1, columns - 1), sticky="w", padx=(8, 0), pady=(8, 3))
        self.refresh()

    def toggle(self) -> None:
        self.expanded = not self.expanded
        self.refresh()

    def expand(self) -> None:
        """Open the group, for example when one of the folded inputs needs attention."""
        if not self.expanded:
            self.expanded = True
            self.refresh()

    def refresh(self) -> None:
        """Apply the open/closed state and the current texts (also after a language change)."""
        for widget in self._widgets:
            (widget.grid if self.expanded else widget.grid_remove)()
        self.button.configure(text=self._translate(self._labels[1] if self.expanded else self._labels[0]))
        self.refresh_summary()

    def refresh_summary(self) -> None:
        """Update only the closed-state summary (called on every edit of a folded setting)."""
        try:
            text = "" if self.expanded else str(self._summary())
        except Exception:
            text = ""
        self.summary_label.configure(text=text)
        (self.summary_label.grid if text else self.summary_label.grid_remove)()
