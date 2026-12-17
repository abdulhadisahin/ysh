"""A small choice between a few options, drawn as one bordered strip (the selected option is tinted).

It answers the same two questions a read-only combobox does, so a caller can swap one for the other:
``current()`` is the index of the selected option and ``current(index)`` selects one without calling the command;
only a click or the keyboard calls ``command``.
"""
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable, Sequence
from tkinter import font as tkfont

from ui.theme import colors, typography

_PAD_X = 10
_PAD_Y = 3


class SegmentedControl(tk.Frame):
    """Two or three side-by-side options; one is selected, any option can be switched off."""

    def __init__(self, parent: tk.Misc, values: Sequence[str], command: Callable[[], None] | None = None) -> None:
        # The frame's own background shows between the options and around them: that is the 1 px border.
        super().__init__(parent, background=colors.STRONG_BORDER, padx=1, pady=1, takefocus=0)
        self._command = command
        self._values: tuple[str, ...] = ()
        self._labels: list[tk.Label] = []
        self._enabled: list[bool] = []
        self._selected = 0
        self._bold = tkfont.Font(root=self, font=typography.BODY_BOLD)
        self.configure(values=values)

    def configure(self, cnf: dict | None = None, **options: object) -> object:  # type: ignore[override]
        """``values=`` replaces the option texts; everything else is the frame's own."""
        values = options.pop("values", None)
        if cnf and "values" in cnf:
            cnf = dict(cnf)
            values = cnf.pop("values")
        result = super().configure(cnf, **options) if (values is None or cnf or options) else None
        if values is not None:
            self._set_values(tuple(str(value) for value in values))
        return result

    config = configure

    def current(self, index: int | None = None) -> int:
        """The selected option's index; with ``index`` it selects that option (no command call)."""
        if index is not None and 0 <= index < len(self._labels):
            self._selected = index
            self._paint()
        return self._selected

    def set_enabled(self, index: int, enabled: bool) -> None:
        """Switch one option on or off; a switched-off option shows muted and ignores clicks and keys."""
        if 0 <= index < len(self._enabled) and self._enabled[index] != enabled:
            self._enabled[index] = enabled
            self._paint()

    def is_enabled(self, index: int) -> bool:
        return 0 <= index < len(self._enabled) and self._enabled[index]

    def _set_values(self, values: tuple[str, ...]) -> None:
        if values == self._values and self._labels:
            return
        keep = self._enabled if len(self._enabled) == len(values) else [True] * len(values)
        for label in self._labels:
            label.destroy()
        self._values, self._labels, self._enabled = values, [], list(keep)
        self._selected = min(self._selected, max(0, len(values) - 1))
        for index, text in enumerate(values):
            label = tk.Label(self, text=text, padx=_PAD_X, pady=_PAD_Y, borderwidth=0, takefocus=1,
                             highlightthickness=1, highlightbackground=colors.WHITE, highlightcolor=colors.INFO)
            label.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 1, 0))
            # The selected text is bold and wider: reserve that width for every option so nothing shifts.
            self.columnconfigure(index, minsize=self._bold.measure(text) + 2 * (_PAD_X + 1))
            label.bind("<Button-1>", lambda _event, i=index: self._choose(i))
            label.bind("<space>", lambda _event, i=index: self._choose(i))
            label.bind("<Return>", lambda _event, i=index: self._choose(i))
            label.bind("<Left>", lambda _event, i=index: self._step(i, -1))
            label.bind("<Right>", lambda _event, i=index: self._step(i, 1))
            label.bind("<Enter>", lambda _event, i=index: self._hover(i, True))
            label.bind("<Leave>", lambda _event, i=index: self._hover(i, False))
            self._labels.append(label)
        self._paint()

    def _choose(self, index: int) -> None:
        if not self._enabled[index]:
            return
        changed = index != self._selected
        self._selected = index
        self._paint()
        if changed and self._command is not None:
            self._command()

    def _step(self, index: int, direction: int) -> str:
        target = index + direction
        if 0 <= target < len(self._labels) and self._enabled[target]:
            self._choose(target)
            self._labels[target].focus_set()
        return "break"

    def _hover(self, index: int, inside: bool) -> None:
        if self._enabled[index] and index != self._selected:
            self._labels[index].configure(background=colors.SURFACE_ALT if inside else colors.WHITE)

    def _paint(self) -> None:
        for index, label in enumerate(self._labels):
            if index == self._selected:
                look = {"background": colors.INFO_SURFACE, "foreground": colors.INFO, "font": typography.BODY_BOLD}
            elif self._enabled[index]:
                look = {"background": colors.WHITE, "foreground": colors.TEXT_SECONDARY, "font": typography.BODY}
            else:
                look = {"background": colors.WHITE, "foreground": colors.TEXT_MUTED, "font": typography.BODY}
            label.configure(cursor="hand2" if self._enabled[index] and index != self._selected else "",
                            takefocus=1 if self._enabled[index] else 0, highlightbackground=look["background"], **look)
