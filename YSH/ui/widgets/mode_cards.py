"""Large selectable cards for a choice whose options each deserve a line of explanation."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk


@dataclass(frozen=True)
class _Card:
    edge: ttk.Frame
    accent: ttk.Frame
    body: ttk.Frame
    title: ttk.Label
    hint: ttk.Label

    def parts(self) -> tuple[tk.Misc, ...]:
        return (self.edge, self.accent, self.body, self.title, self.hint)


class ModeCards(ttk.Frame):
    """Exactly one of several cards is selected; side by side while they fit, stacked instead of wrapping text.

    The 2 px edge only changes colour, so choosing a card never moves the page. Clicking, Enter, Space and the
    arrow keys choose a card; the callback receives its index and is not called for the card already selected.
    """

    GAP = 10

    def __init__(self, parent: tk.Misc, count: int, on_select: Callable[[int], None], *, style: str = "") -> None:
        super().__init__(parent, style=style)
        self._on_select = on_select
        self._selected = 0
        self._hover: int | None = None
        self._focused: int | None = None
        self._stacked: bool | None = None
        self._cards = tuple(self._build_card(index) for index in range(count))
        self.bind("<Configure>", self._on_configure, add="+")
        self._paint()
        self._arrange(force=True)

    @property
    def selected(self) -> int:
        return self._selected

    def select(self, index: int) -> None:
        """Show a card as chosen without calling the callback (used when the page restores a state)."""
        if 0 <= index < len(self._cards):
            self._selected = index
            self._paint()

    def set_texts(self, options: Sequence[tuple[str, str]]) -> None:
        """Set each card's title and one-line hint (also after a language change)."""
        for card, (title, hint) in zip(self._cards, options):
            card.title.configure(text=title)
            card.hint.configure(text=hint)
        try:
            self.after_idle(self._arrange)
        except tk.TclError:
            pass

    # -- construction ----------------------------------------------------------------------------------

    def _build_card(self, index: int) -> _Card:
        edge = ttk.Frame(self, style="ModeCardEdge.TFrame", padding=2, takefocus=True)
        edge.columnconfigure(1, weight=1)
        accent = ttk.Frame(edge, style="ModeCardAccent.TFrame", width=4)
        accent.grid(row=0, column=0, sticky="ns")
        body = ttk.Frame(edge, style="ModeCardBody.TFrame", padding=(12, 10))
        body.grid(row=0, column=1, sticky="nsew")
        title = ttk.Label(body, style="ModeCardTitle.TLabel")
        title.grid(row=0, column=0, sticky="w")
        hint = ttk.Label(body, style="ModeCardHint.TLabel")
        hint.grid(row=1, column=0, sticky="w", pady=(2, 0))
        card = _Card(edge, accent, body, title, hint)
        for part in card.parts():
            part.configure(cursor="hand2")
            part.bind("<Button-1>", lambda _event, i=index: self._choose(i), add="+")
            part.bind("<Enter>", lambda _event, i=index: self._set_hover(i), add="+")
            part.bind("<Leave>", lambda _event: self._set_hover(None), add="+")
        edge.bind("<FocusIn>", lambda _event, i=index: self._set_focus(i), add="+")
        edge.bind("<FocusOut>", lambda _event: self._set_focus(None), add="+")
        for key in ("<Return>", "<space>"):
            edge.bind(key, lambda _event, i=index: self._choose(i), add="+")
        edge.bind("<Left>", lambda _event, i=index: self._choose(max(0, i - 1)), add="+")
        edge.bind("<Right>", lambda _event, i=index: self._choose(min(len(self._cards) - 1, i + 1)), add="+")
        return card

    # -- behaviour -------------------------------------------------------------------------------------

    def _choose(self, index: int) -> None:
        if index != self._selected:
            self.select(index)
            self._on_select(index)
        self._cards[index].edge.focus_set()

    def _set_hover(self, index: int | None) -> None:
        self._hover = index
        self._paint()

    def _set_focus(self, index: int | None) -> None:
        self._focused = index
        self._paint()

    def _paint(self) -> None:
        for index, card in enumerate(self._cards):
            selected = index == self._selected
            suffix = "Selected" if selected else ""
            edge = "ModeCardEdgeSelected" if selected else "ModeCardEdgeHover" if index in (self._hover, self._focused) else "ModeCardEdge"
            card.edge.configure(style=f"{edge}.TFrame")
            card.accent.configure(style=f"ModeCardAccent{suffix}.TFrame")
            card.body.configure(style=f"ModeCardBody{suffix}.TFrame")
            card.title.configure(style=f"ModeCardTitle{suffix}.TLabel")
            card.hint.configure(style=f"ModeCardHint{suffix}.TLabel")

    def _on_configure(self, event: tk.Event) -> None:
        if event.widget is self:
            self._arrange()

    def _arrange(self, force: bool = False) -> None:
        """Side by side while every card fits at its natural width; otherwise one under the other."""
        try:
            count = len(self._cards)
            needed = max(card.edge.winfo_reqwidth() for card in self._cards) * count + self.GAP * (count - 1)
            width = self.winfo_width()
            stacked = 1 < width < needed
            if stacked == self._stacked and not force:
                return
            self._stacked = stacked
            for column in range(count):
                self.columnconfigure(column, weight=0, uniform="")
            if stacked:
                self.columnconfigure(0, weight=1)
            for index, card in enumerate(self._cards):
                if stacked:
                    card.edge.grid(row=index, column=0, sticky="ew", padx=0, pady=(0 if index == 0 else self.GAP, 0))
                else:
                    self.columnconfigure(index, weight=1, uniform="modecards")
                    card.edge.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else self.GAP, 0), pady=0)
        except tk.TclError:
            return
