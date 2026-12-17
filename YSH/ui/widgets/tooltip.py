"""Small, shared non-interactive tooltips for compact icon commands."""

from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
from tkinter import ttk


class Tooltip:
    """Show a short delayed description without taking keyboard focus."""

    def __init__(
        self,
        widget: tk.Misc,
        text: str | Callable[[], str],
        delay_ms: int = 550,
        *,
        wraplength: int = 0,
        position: Callable[[], tuple[int, int]] | None = None,
    ) -> None:
        """``position`` returns the screen point to show at, for a widget whose parts have their own hints."""
        self._widget = widget
        self._text = text
        self._delay_ms = delay_ms
        self._wraplength = wraplength
        self._position = position
        self._after_id: str | None = None
        self._window: tk.Toplevel | None = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def set_text(self, text: str | Callable[[], str]) -> None:
        """Keep a tooltip synchronized with localized native button text (or a function that returns it)."""
        self._text = text

    def show_now(self) -> None:
        """Show the tooltip at once, for a hint tied to what the person is doing rather than to hovering."""
        self._hide()
        self._show()

    def hide(self) -> None:
        self._hide()

    def restart(self) -> None:
        """Start the delay again, for a hint that moved to another part of the same widget."""
        self._schedule(None)

    def _schedule(self, _event: tk.Event[tk.Misc] | None) -> None:
        self._hide()
        self._after_id = self._widget.after(self._delay_ms, self._show)

    def _show(self) -> None:
        self._after_id = None
        text = self._text() if callable(self._text) else self._text
        if not text or not self._widget.winfo_exists():
            return
        try:
            window = tk.Toplevel(self._widget)
            window.wm_overrideredirect(True)
            window.attributes("-topmost", True)
            if self._position is None:
                x = self._widget.winfo_rootx() + 8
                y = self._widget.winfo_rooty() + self._widget.winfo_height() + 6
            else:
                x, y = self._position()
            window.wm_geometry(f"+{x}+{y}")
            ttk.Label(window, text=text, padding=(7, 3), style="Tooltip.TLabel", wraplength=self._wraplength).pack()
            if self._wraplength:
                window.update_idletasks()
                host=self._widget.winfo_toplevel()
                x=max(host.winfo_rootx()+4,min(x,host.winfo_rootx()+host.winfo_width()-window.winfo_reqwidth()-4))
                y=max(host.winfo_rooty()+4,min(y,host.winfo_rooty()+host.winfo_height()-window.winfo_reqheight()-4))
                window.wm_geometry(f"+{x}+{y}")
            self._window = window
        except tk.TclError:
            self._window = None

    def _hide(self, _event: tk.Event[tk.Misc] | None = None) -> None:
        if self._after_id is not None:
            self._widget.after_cancel(self._after_id)
            self._after_id = None
        if self._window is not None:
            self._window.destroy()
            self._window = None
