"""The sidebar's project cards: the list's behaviour without a window, then the real list in the real window (needs Tk)."""

# ruff: noqa: F401, F811
from __future__ import annotations

import re
import tkinter as tk
from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from ui.theme import colors
from ui.widgets.project_card_list import (
    ACTIVE_TAG, BAR_WIDTH, ELLIPSIS, Metrics, ProjectCardList, ProjectCardRows, elide, modified_text,
)

from .test_fire_phase5cd_navigation import application, shell

CARD = Metrics(name_line=16, date_line=14).card_height  # 2 * 8 + 16 + 1 + 14


def measure(text: str) -> int:
    """Seven pixels a letter, so cut points can be worked out by hand."""
    return len(text) * 7


class Bare(ProjectCardRows):
    """The rows with a pretend view: two whole cards fit, and scrolling just moves the top."""

    def __init__(self) -> None:
        super().__init__(Metrics(name_line=16, date_line=14))
        self.top = 0.0
        self.scrolled: list[float] = []

    def _changed(self) -> None:
        pass

    def _view_top(self) -> float:
        return self.top

    def _view_height(self) -> int:
        return 2 * CARD + 10

    def _scroll_to(self, fraction: float) -> None:
        self.scrolled.append(fraction)
        self.top = fraction * len(self._cards) * CARD


def filled(count: int = 3, *, active: str | None = None) -> Bare:
    rows = Bare()
    for number in range(count):
        iid = f"p{number}"
        rows.insert("", "end", iid=iid, values=(f"Proje {number}", f"1{number}.12.2026 · 10:00"),
                    tags=(ACTIVE_TAG,) if iid == active else ())
    return rows


def card_calls(calls, index: int):
    """The drawing calls that belong to the card at this place in the list."""
    return [call for call in calls if index * CARD <= call[1][1] < (index + 1) * CARD]


def test_the_time_reads_day_month_year_then_hour_and_minute() -> None:
    assert modified_text(datetime(2026, 12, 7, 9, 5)) == "07.12.2026 · 09:05"


def test_a_name_that_fits_is_kept_and_a_longer_one_ends_in_an_ellipsis() -> None:
    assert elide("kısa", measure, 100) == "kısa"
    assert elide("A" * 20, measure, 100) == "A" * 13 + ELLIPSIS  # 14 signs of 7 pixels: the most that fit
    assert elide("ab cd ef gh", measure, 49) == "ab cd" + ELLIPSIS  # no space left hanging before the ellipsis
    assert elide("abc", measure, 3) == ELLIPSIS


def test_rows_answer_the_treeview_calls_the_main_window_uses() -> None:
    rows = filled(3)
    assert rows.get_children() == ("p0", "p1", "p2")
    assert rows.exists("p1") and not rows.exists("zz")
    assert rows.item("p1", "values") == ("Proje 1", "11.12.2026 · 10:00")
    assert rows.selection() == ()
    rows.selection_set("p1")
    assert rows.selection() == ("p1",)
    with pytest.raises(KeyError):
        rows.selection_set("zz")
    rows.selection_remove("p0")
    assert rows.selection() == ("p1",)
    rows.selection_remove("p1")
    assert rows.selection() == ()


def test_deleting_the_selected_or_hovered_card_clears_it() -> None:
    rows = filled(3)
    rows.selection_set("p1")
    rows.hover(CARD + 5)
    rows.delete("p1")
    assert rows.selection() == () and rows.get_children() == ("p0", "p2")
    assert rows.hover(None) is False  # nothing was left hovered


def test_the_selected_card_is_dark_and_the_open_project_has_the_accent_bar() -> None:
    rows = filled(3, active="p0")
    rows.selection_set("p0")
    calls = rows.plan_drawing(266, measure)
    selected = card_calls(calls, 0)
    assert [c[2]["fill"] for c in selected if c[0] == "rectangle"] == [colors.SECONDARY, colors.SHELL_CYAN]
    assert [c[1][2] for c in selected if c[0] == "rectangle"] == [266, BAR_WIDTH]
    assert [c[2]["fill"] for c in selected if c[0] == "text"] == [colors.ON_ACCENT, colors.HEADER_MUTED_TEXT]
    assert not [c for c in selected if c[0] == "line"]  # the dark card needs no divider
    plain = card_calls(calls, 1)
    assert [c[2]["fill"] for c in plain if c[0] == "rectangle"] == [colors.SURFACE]
    assert [c[2]["fill"] for c in plain if c[0] == "text"] == [colors.TEXT_PRIMARY, colors.TEXT_SECONDARY]
    assert [c[2]["fill"] for c in plain if c[0] == "line"] == [colors.DIVIDER]


def test_an_open_project_that_is_not_selected_keeps_the_bar_on_a_soft_card() -> None:
    rows = filled(3, active="p2")
    rows.selection_set("p0")
    open_card = card_calls(rows.plan_drawing(266, measure), 2)
    assert [c[2]["fill"] for c in open_card if c[0] == "rectangle"] == [colors.PRIMARY_SOFT, colors.SHELL_CYAN]


def test_the_card_under_the_pointer_is_tinted_unless_it_is_selected() -> None:
    rows = filled(3)
    rows.selection_set("p0")
    assert rows.hover(CARD + 5) is True and rows.hover(CARD + 20) is False  # the same card: nothing to redraw
    calls = rows.plan_drawing(266, measure)
    assert [c[2]["fill"] for c in card_calls(calls, 1) if c[0] == "rectangle"] == [colors.SURFACE_ALT]
    rows.hover(5)  # now over the selected card, which stays dark
    assert [c[2]["fill"] for c in card_calls(rows.plan_drawing(266, measure), 0) if c[0] == "rectangle"] == [colors.SECONDARY]


def test_a_long_name_is_cut_to_the_width_and_the_hint_gives_it_whole() -> None:
    rows = Bare()
    whole = "Ana yakıt transfer hattı"
    rows.insert("", "end", iid="long", values=(whole, "17.12.2026 · 13:20"))
    rows.insert("", "end", iid="short", values=("abd", "17.12.2026 · 11:30"))
    calls = rows.plan_drawing(120, measure)  # 120 - 4 - 10 - 10 = 96 pixels for the text
    names = [c[2]["text"] for c in calls if c[0] == "text" and c[2]["font"] == "name"]
    assert names[0].endswith(ELLIPSIS) and measure(names[0]) <= 96 and names[1] == "abd"
    assert rows.hint() == ""  # the pointer is not on a card
    rows.hover(5)
    assert rows.hint() == whole
    rows.hover(CARD + 5)
    assert rows.hint() == ""  # a name that fits needs no hint
    rows.hover(5)
    assert rows.hint_bottom() == CARD
    rows.hover(None)
    assert rows.hint() == ""


def test_a_point_in_the_list_finds_its_card_whatever_the_scroll_position() -> None:
    rows = filled(3)
    assert rows.identify_row(5) == "p0" and rows.identify_row(CARD + 5) == "p1"
    rows.top = CARD  # scrolled by one card
    assert rows.identify_row(5) == "p1"
    assert rows.identify_row(10 * CARD) == ""  # below the last card


def test_arrow_keys_move_the_selection_and_scroll_it_into_view() -> None:
    rows = filled(5)
    rows.step(1)
    assert rows.selection() == ("p0",) and rows.scrolled == []  # already in view
    rows.step(1)
    rows.step(1)  # the third card does not fit in a view of two
    assert rows.selection() == ("p2",) and rows.scrolled == [pytest.approx(1 / 5)]
    rows.step(-len(rows.get_children()))  # Home
    assert rows.selection() == ("p0",) and rows.scrolled[-1] == 0
    rows.step(len(rows.get_children()))  # End
    assert rows.selection() == ("p4",) and rows.scrolled[-1] == pytest.approx(3 / 5)
    rows.step(1)
    assert rows.selection() == ("p4",)  # stays inside the list


def test_up_without_a_selection_starts_at_the_last_card_and_an_empty_list_does_nothing() -> None:
    rows = filled(3)
    rows.step(-1)
    assert rows.selection() == ("p2",)
    Bare().step(1)


def test_seeing_a_card_that_is_in_view_does_not_scroll() -> None:
    rows = filled(5)
    rows.see("p1")
    assert rows.scrolled == []


# --- the real list, in the real window --------------------------------------------------------


def _project(window, name: str):
    assert window._create_project(name, "", "", "fuel")
    window._root.update()
    return window._active_project


def _texts(canvas: tk.Canvas) -> list[str]:
    return [canvas.itemcget(item, "text") for item in canvas.find_all() if canvas.type(item) == "text"]


def test_the_window_shows_each_project_as_its_name_over_its_date(shell) -> None:
    window = shell
    window._root.deiconify()
    window._root.update()
    name = "Kart " + uuid4().hex[:6]
    project = _project(window, name)
    cards = window._projects_tree
    assert isinstance(cards, ProjectCardList) and cards is window._project_tree_container
    texts = _texts(cards._canvas)
    assert project.display_name in texts
    assert re.fullmatch(r"\d\d\.\d\d\.\d{4} · \d\d:\d\d", texts[texts.index(project.display_name) + 1])
    assert cards.selection() == (str(project.id),)


def test_only_the_open_project_has_the_accent_bar(shell) -> None:
    window = shell
    window._root.deiconify()
    _project(window, "Önceki " + uuid4().hex[:6])
    current = _project(window, "Açık " + uuid4().hex[:6])
    cards = window._projects_tree
    canvas = cards._canvas
    bars = [item for item in canvas.find_all()
            if canvas.type(item) == "rectangle" and canvas.itemcget(item, "fill") == colors.SHELL_CYAN]
    assert len(bars) == 1
    index = cards.get_children().index(str(current.id))
    assert canvas.coords(bars[0])[1] == pytest.approx(index * cards._metrics.card_height)


def test_a_name_wider_than_the_sidebar_is_cut_with_an_ellipsis_but_kept_whole(shell) -> None:
    window = shell
    window._root.deiconify()
    project = _project(window, ("Çok uzun bir proje adı " * 2) + uuid4().hex[:6])
    cards = window._projects_tree
    cut = [text for text in _texts(cards._canvas) if text.endswith(ELLIPSIS)]
    assert any(project.display_name.startswith(text[:-1]) for text in cut)
    assert cards.item(str(project.id), "values")[0] == project.display_name


def test_clicking_a_card_selects_it_and_double_clicking_opens_it(shell, monkeypatch) -> None:
    window = shell
    window._root.deiconify()
    first = _project(window, "Bir " + uuid4().hex[:6])
    _project(window, "Iki " + uuid4().hex[:6])
    cards = window._projects_tree
    cards.see(str(first.id))
    window._root.update()
    index = cards.get_children().index(str(first.id))
    y = round(index * cards._metrics.card_height - cards._canvas.canvasy(0)) + 5
    opened = []
    monkeypatch.setattr(cards, "_on_open", lambda: opened.append(cards.selection()))
    cards._on_click(SimpleNamespace(y=y))
    assert cards.selection() == (str(first.id),)
    cards._on_double_click(SimpleNamespace(y=y))
    assert opened == [(str(first.id),)]
    cards._on_double_click(SimpleNamespace(y=10_000))  # below the last card: nothing to open
    assert len(opened) == 1


def test_the_list_reacts_to_the_keys_the_table_did(shell) -> None:
    canvas = shell._projects_tree._canvas
    for sequence in ("<Return>", "<KP_Enter>", "<Delete>", "<Up>", "<Down>", "<Home>", "<End>",
                     "<Button-1>", "<Double-Button-1>", "<MouseWheel>", "<Motion>"):
        assert canvas.bind(sequence), sequence


def test_the_scrollbar_appears_only_when_the_cards_do_not_fit(shell) -> None:
    root = shell._root
    root.deiconify()
    top = tk.Toplevel(root)
    try:
        top.geometry("280x200+0+0")
        cards = ProjectCardList(top, on_open=lambda: None, on_delete=lambda: None)
        cards.pack(fill="both", expand=True)

        def fill(first: int, last: int) -> None:
            for number in range(first, last):
                cards.insert("", "end", iid=f"p{number}", values=(f"Proje {number}", "01.01.2026 · 10:00"))
            top.update()

        fill(0, 2)
        assert not cards._scrollbar.grid_info()
        fill(2, 12)
        assert cards._scrollbar.grid_info()
        cards.delete(*cards.get_children()[2:])
        top.update()
        assert not cards._scrollbar.grid_info()
    finally:
        top.destroy()
