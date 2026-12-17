"""The sidebar's project list: one two-line card per project, the name over the time it was last changed."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from tkinter import font as tkfont
from tkinter import ttk

from ui.theme import colors, typography
from ui.widgets.scrollable_frame import ScrollableFrame
from ui.widgets.tooltip import Tooltip

ACTIVE_TAG = "active_project"  # the tag the main window gives the card of the open project
ELLIPSIS = "…"
BAR_WIDTH = 4  # accent bar on the open project's card
PAD_X = 10
PAD_Y = 8
LINE_GAP = 1

DrawCall = tuple[str, tuple[float, ...], dict[str, object]]


def modified_text(moment: datetime) -> str:
    """The card's second line, in the local time zone: day.month.year · hour:minute."""
    return moment.astimezone().strftime("%d.%m.%Y · %H:%M")


def elide(text: str, measure: Callable[[str], int], limit: int) -> str:
    """``text`` cut to fit ``limit`` pixels, ending in an ellipsis when something had to go."""
    if measure(text) <= limit:
        return text
    low, high = 0, len(text)
    while low < high:  # the longest start of the text that still fits together with the ellipsis
        middle = (low + high + 1) // 2
        if measure(text[:middle].rstrip() + ELLIPSIS) <= limit:
            low = middle
        else:
            high = middle - 1
    return text[:low].rstrip() + ELLIPSIS


@dataclass(frozen=True)
class Metrics:
    """The two text lines' heights, which fix how tall one card is."""

    name_line: int
    date_line: int

    @property
    def card_height(self) -> int:
        return 2 * PAD_Y + self.name_line + LINE_GAP + self.date_line


@dataclass
class _Card:
    name: str
    modified: str
    active: bool


class ProjectCardRows:
    """The cards, the selected one and the one under the pointer. None of it needs a window.

    The method names are the ``ttk.Treeview`` ones the main window already uses, so it
    and its tests treat this list like the table it replaces. A window supplies four
    things: ``_changed`` (something to redraw), ``_view_top`` and ``_view_height`` (the
    visible part, in pixels) and ``_scroll_to`` (move that part to a fraction of the list).
    """

    def __init__(self, metrics: Metrics) -> None:
        self._metrics = metrics
        self._cards: dict[str, _Card] = {}
        self._selected: str | None = None
        self._hovered: str | None = None
        self._shortened: frozenset[str] = frozenset()  # cards whose name the last drawing had to cut

    def _changed(self) -> None:
        raise NotImplementedError

    def _view_top(self) -> float:
        raise NotImplementedError

    def _view_height(self) -> int:
        raise NotImplementedError

    def _scroll_to(self, fraction: float) -> None:
        raise NotImplementedError

    def insert(self, parent: str, index: str, *, iid: str, values: tuple[str, str], tags: tuple[str, ...] = ()) -> None:
        """Add a card at the end; ``parent`` and ``index`` are only here to match ``ttk.Treeview.insert``."""
        name, modified = values
        self._cards[iid] = _Card(name, modified, ACTIVE_TAG in tags)
        self._changed()

    def delete(self, *iids: str) -> None:
        for iid in iids:
            del self._cards[iid]
            if self._selected == iid:
                self._selected = None
            if self._hovered == iid:
                self._hovered = None
        self._changed()

    def get_children(self) -> tuple[str, ...]:
        return tuple(self._cards)

    def exists(self, iid: str) -> bool:
        return iid in self._cards

    def item(self, iid: str, option: str) -> tuple[str, str]:
        """The card's ``values``: its name and its last-changed text."""
        if option != "values":
            raise ValueError(option)
        card = self._cards[iid]
        return card.name, card.modified

    def selection(self) -> tuple[str, ...]:
        return () if self._selected is None else (self._selected,)

    def selection_set(self, iid: str) -> None:
        if iid not in self._cards:
            raise KeyError(iid)
        self._selected = iid
        self._changed()

    def selection_remove(self, *iids: str) -> None:
        if self._selected in iids:
            self._selected = None
            self._changed()

    def identify_row(self, y: int) -> str:
        """The card at vertical position ``y`` of the visible part, or "" below the last one."""
        index = int((self._view_top() + y) // self._metrics.card_height)
        ids = tuple(self._cards)
        return ids[index] if 0 <= index < len(ids) else ""

    def see(self, iid: str) -> None:
        """Scroll by whole cards, just far enough to show all of this one."""
        height = self._metrics.card_height
        index = tuple(self._cards).index(iid)
        first = round(self._view_top() / height)
        shown = max(self._view_height() // height, 1)
        if index < first:
            target = index
        elif index >= first + shown:
            target = index - shown + 1
        else:
            return
        self._scroll_to(target / len(self._cards))

    def step(self, amount: int) -> None:
        """Select the card ``amount`` places further on (back when negative), staying inside the list."""
        ids = tuple(self._cards)
        if not ids:
            return
        current = ids.index(self._selected) if self._selected in self._cards else (-1 if amount > 0 else len(ids))
        target = ids[min(max(current + amount, 0), len(ids) - 1)]
        self.selection_set(target)
        self.see(target)

    def hover(self, y: int | None) -> bool:
        """Note the card under the pointer (``None``: it left the list); True when that changed."""
        iid = (self.identify_row(y) or None) if y is not None else None
        if iid == self._hovered:
            return False
        self._hovered = iid
        self._changed()
        return True

    def hint(self) -> str:
        """The whole name of the hovered card, when the card shows only the start of it."""
        card = self._cards.get(self._hovered) if self._hovered in self._shortened else None
        return card.name if card is not None else ""

    def hint_bottom(self) -> int:
        """Where the hovered card ends, in pixels from the top of the visible part."""
        index = tuple(self._cards).index(self._hovered)
        return round((index + 1) * self._metrics.card_height - self._view_top())

    def plan_drawing(self, width: int, measure: Callable[[str], int]) -> list[DrawCall]:
        """What to paint for a list ``width`` pixels wide: (canvas shape, coordinates, options) in order."""
        height = self._metrics.card_height
        text_left = BAR_WIDTH + PAD_X
        room = max(width - text_left - PAD_X, 1)
        date_top = PAD_Y + self._metrics.name_line + LINE_GAP
        calls: list[DrawCall] = []
        shortened: set[str] = set()
        for index, (iid, card) in enumerate(self._cards.items()):
            top = index * height
            chosen = iid == self._selected
            if chosen:
                fill, name_color, date_color = colors.SECONDARY, colors.ON_ACCENT, colors.HEADER_MUTED_TEXT
            else:
                name_color, date_color = colors.TEXT_PRIMARY, colors.TEXT_SECONDARY
                if card.active:
                    fill = colors.PRIMARY_SOFT
                elif iid == self._hovered:
                    fill = colors.SURFACE_ALT
                else:
                    fill = colors.SURFACE
            calls.append(("rectangle", (0, top, width, top + height), {"fill": fill, "outline": ""}))
            if card.active:
                calls.append(("rectangle", (0, top, BAR_WIDTH, top + height), {"fill": colors.SHELL_CYAN, "outline": ""}))
            shown = elide(card.name, measure, room)
            if shown != card.name:
                shortened.add(iid)
            calls.append(("text", (text_left, top + PAD_Y), {"anchor": "nw", "text": shown, "fill": name_color, "font": "name"}))
            calls.append(("text", (text_left, top + date_top), {"anchor": "nw", "text": card.modified, "fill": date_color, "font": "date"}))
            if not chosen:
                calls.append(("line", (0, top + height - 1, width, top + height - 1), {"fill": colors.DIVIDER}))
        self._shortened = frozenset(shortened)
        return calls


class ProjectCardList(ProjectCardRows, ttk.Frame):
    """The cards in a scrolling canvas. Enter or a double click opens the selected project, Delete deletes it."""

    def __init__(self, parent: tk.Misc, *, on_open: Callable[[], object], on_delete: Callable[[], object]) -> None:
        ttk.Frame.__init__(self, parent)
        self._fonts = {
            "name": tkfont.Font(root=self, font=typography.BODY_BOLD),
            "date": tkfont.Font(root=self, font=typography.MUTED),
        }
        ProjectCardRows.__init__(
            self, Metrics(self._fonts["name"].metrics("linespace"), self._fonts["date"].metrics("linespace"))
        )
        self._on_open, self._on_delete = on_open, on_delete
        self._width = 0
        self._draw_pending = False
        self._scrollbar_shown = False
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self._canvas = tk.Canvas(
            self, background=colors.SURFACE, highlightthickness=0, borderwidth=0, takefocus=True,
            width=100, height=120, yscrollincrement=self._metrics.card_height,  # one card per wheel notch
        )
        self._scrollbar = ttk.Scrollbar(self, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=self._on_scrolled)
        self._canvas.grid(row=0, column=0, sticky="nsew")
        self._scrollbar.grid(row=0, column=1, sticky="ns")
        self._scrollbar.grid_remove()  # shown only while the cards do not all fit
        for sequence, handler in (
            ("<Configure>", self._on_configure),
            ("<Button-1>", self._on_click),
            ("<Double-Button-1>", self._on_double_click),
            ("<Motion>", self._on_motion),
            ("<Leave>", self._on_leave),
            ("<MouseWheel>", self._on_wheel),
            ("<Return>", self._handled(lambda: self._on_open())),
            ("<KP_Enter>", self._handled(lambda: self._on_open())),
            ("<Delete>", self._handled(lambda: self._on_delete())),
            ("<Up>", self._handled(lambda: self.step(-1))),
            ("<Down>", self._handled(lambda: self.step(1))),
            ("<Home>", self._handled(lambda: self.step(-len(self._cards)))),
            ("<End>", self._handled(lambda: self.step(len(self._cards)))),
        ):
            self._canvas.bind(sequence, handler, add="+")
        self._hint = Tooltip(self._canvas, self.hint, position=self._hint_position)

    @staticmethod
    def _handled(action: Callable[[], object]) -> Callable[[tk.Event[tk.Misc]], str]:
        """A key handler that runs ``action`` and keeps Tk from also moving the keyboard focus."""

        def handler(_event: tk.Event[tk.Misc]) -> str:
            action()
            return "break"

        return handler

    def _changed(self) -> None:
        self._canvas.configure(scrollregion=(0, 0, max(self._width, 1), len(self._cards) * self._metrics.card_height))
        if not self._draw_pending:  # many changes in a row (a refresh) are painted once
            self._draw_pending = True
            self.after_idle(self._draw)

    def _view_top(self) -> float:
        return self._canvas.canvasy(0)

    def _view_height(self) -> int:
        return self._canvas.winfo_height()

    def _scroll_to(self, fraction: float) -> None:
        self._canvas.yview_moveto(fraction)

    def _draw(self) -> None:
        self._draw_pending = False
        if not self.winfo_exists() or self._width <= 1:  # the first <Configure> draws once there is a width
            return
        self._canvas.delete("all")
        for shape, coordinates, options in self.plan_drawing(self._width, self._fonts["name"].measure):
            if "font" in options:
                options = {**options, "font": self._fonts[str(options["font"])]}
            getattr(self._canvas, f"create_{shape}")(*coordinates, **options)

    def _on_configure(self, event: tk.Event[tk.Misc]) -> None:
        if event.width != self._width:  # names are cut to the width; a new height changes nothing drawn
            self._width = event.width
            self._changed()

    def _on_scrolled(self, first: str, last: str) -> None:
        self._scrollbar.set(first, last)
        needed = float(first) > 0.0 or float(last) < 1.0
        if needed != self._scrollbar_shown:
            self._scrollbar_shown = needed
            (self._scrollbar.grid if needed else self._scrollbar.grid_remove)()

    def _on_click(self, event: tk.Event[tk.Misc]) -> None:
        self._hint.hide()  # a click binding that names the button hides the tooltip's own <ButtonPress> one
        self._canvas.focus_set()
        iid = self.identify_row(event.y)
        if iid:
            self.selection_set(iid)

    def _on_double_click(self, event: tk.Event[tk.Misc]) -> None:
        self._hint.hide()
        iid = self.identify_row(event.y)
        if iid:  # Tk runs this instead of <Button-1> for the second press, so select here too
            self.selection_set(iid)
            self._on_open()

    def _on_motion(self, event: tk.Event[tk.Misc]) -> None:
        if self.hover(event.y):
            self._hint.restart()

    def _on_leave(self, _event: tk.Event[tk.Misc]) -> None:
        self.hover(None)

    def _on_wheel(self, event: tk.Event[tk.Misc]) -> str:
        """Scroll the list first, then the page once the list is at its end (as the tables do)."""
        return ScrollableFrame.route_nested_mousewheel(event, self._canvas) or "break"

    def _hint_position(self) -> tuple[int, int]:
        """Just under the hovered card, in screen coordinates."""
        bottom = min(self.hint_bottom(), self._canvas.winfo_height())
        return self._canvas.winfo_rootx() + BAR_WIDTH + PAD_X, self._canvas.winfo_rooty() + bottom + 2
