"""Touchpad-sized wheel deltas must move the page; bookkeeping on every scroll step must stay cheap."""

from __future__ import annotations

from types import SimpleNamespace

from ui.widgets.scrollable_frame import ScrollableFrame

VIEWPORT = 800
CONTENT = 4000  # shown fraction 0.2


class FakeCanvas:
    """Just enough of a Tk canvas: a view window over CONTENT pixels that moveto clamps and rounds to whole pixels."""

    def __init__(self, first_px: int = 400, content: int = CONTENT) -> None:
        self.origin = first_px
        self.content = content
        self.moves: list[float] = []
        self.configured: list[tuple[int, int, int, int]] = []
        self.bbox_value = (0, 0, 1000, content)

    def yview(self) -> tuple[float, float]:
        shown = min(1.0, VIEWPORT / self.content)
        first = self.origin / self.content
        return first, first + shown

    def winfo_height(self) -> int:
        return VIEWPORT

    def yview_moveto(self, fraction: float) -> None:
        self.moves.append(fraction)
        self.origin = round(max(0.0, min(fraction, 1 - VIEWPORT / self.content)) * self.content)

    def bbox(self, _item: object) -> tuple[int, int, int, int]:
        return self.bbox_value

    def configure(self, **options: object) -> None:
        self.configured.append(options["scrollregion"])  # type: ignore[arg-type]


def make_frame(canvas: FakeCanvas | None = None, *, active: bool = True) -> ScrollableFrame:
    frame = object.__new__(ScrollableFrame)
    frame.canvas = canvas or FakeCanvas()
    frame._wheel_active = active
    frame._wheel_residual = 0.0
    frame._scrollregion = None
    frame._window = "window"
    return frame


def wheel(delta: int) -> SimpleNamespace:
    return SimpleNamespace(delta=delta)


def test_one_classic_detent_moves_a_tenth_of_the_viewport_like_tk_units() -> None:
    frame = make_frame()
    assert frame.scroll_mousewheel(wheel(-120)) == "break"
    assert frame.canvas.origin == 400 + VIEWPORT // 10
    frame.scroll_mousewheel(wheel(120))
    assert frame.canvas.origin == 400


def test_touchpad_sized_deltas_move_the_page_instead_of_being_dropped() -> None:
    frame = make_frame()
    for _ in range(10):
        frame.scroll_mousewheel(wheel(-12))  # a tenth of a detent each: 8 px
    assert len(frame.canvas.moves) == 10
    assert frame.canvas.origin == 400 + 80


def test_sub_pixel_remainders_are_carried_not_lost() -> None:
    frame = make_frame()
    for _ in range(12):
        frame.scroll_mousewheel(wheel(-5))  # 0.0417 detent = 3.33 px each, 40 px together
    assert abs(frame.canvas.origin - 400 - 40) <= 1


def test_reversing_direction_drops_the_pending_remainder() -> None:
    frame = make_frame()
    frame.scroll_mousewheel(wheel(-5))  # 3.33 px: moves 3, 0.33 pending (down)
    pending_down = frame._wheel_residual
    assert 0 < pending_down < 1
    frame.scroll_mousewheel(wheel(5))  # up: remainder must not offset the new direction
    assert frame._wheel_residual <= 0


def test_inactive_page_ignores_the_wheel() -> None:
    frame = make_frame(active=False)
    assert frame.scroll_mousewheel(wheel(-120)) is None
    assert frame.canvas.moves == []


def test_page_that_fits_the_window_does_not_move() -> None:
    frame = make_frame(FakeCanvas(first_px=0, content=VIEWPORT))
    assert frame.scroll_mousewheel(wheel(-120)) == "break"
    assert frame.canvas.moves == []


def test_page_stops_at_both_ends() -> None:
    frame = make_frame()
    for _ in range(100):
        frame.scroll_mousewheel(wheel(-120))
    assert frame.canvas.origin == CONTENT - VIEWPORT
    for _ in range(100):
        frame.scroll_mousewheel(wheel(120))
    assert frame.canvas.origin == 0


class Nested:
    """A table-like widget with a vertical view and line scrolling."""

    def __init__(self, view: tuple[float, float]) -> None:
        self.view = view
        self.lines: list[int] = []

    def yview(self) -> tuple[float, float]:
        return self.view

    def yview_scroll(self, amount: int, what: str) -> None:
        assert what == "units"
        self.lines.append(amount)


def test_nested_table_collects_small_deltas_into_whole_lines() -> None:
    table = Nested((0.2, 0.6))
    for _ in range(4):
        assert ScrollableFrame.route_nested_mousewheel(wheel(-30), table) == "break"
    assert table.lines == [1]  # four quarter-detents make one line, not four lost events


def test_nested_table_at_its_boundary_hands_small_deltas_to_the_page() -> None:
    frame = make_frame()
    table = Nested((0.4, 1.0))  # already at the bottom
    table.master = None
    original = ScrollableFrame.nearest_page_host
    ScrollableFrame.nearest_page_host = classmethod(lambda cls, widget: frame)  # type: ignore[method-assign]
    try:
        assert ScrollableFrame.route_nested_mousewheel(wheel(-12), table) == "break"
    finally:
        ScrollableFrame.nearest_page_host = original  # type: ignore[method-assign]
    assert table.lines == []
    assert frame.canvas.origin == 400 + 8


class FakeWidget:
    """A widget tree node that counts the Tk round trips the wheel binding walk makes."""

    classes_asked = 0
    children_asked = 0

    def __init__(self, widget_class: str, *children: FakeWidget) -> None:
        self.widget_class = widget_class
        self.kids = list(children)
        self.bound: list[str] = []

    def winfo_class(self) -> str:
        FakeWidget.classes_asked += 1
        return self.widget_class

    def winfo_children(self) -> list[FakeWidget]:
        FakeWidget.children_asked += 1
        return list(self.kids)

    def bind(self, sequence: str, _callback: object, add: str = "") -> None:
        assert sequence == "<MouseWheel>" and add == "+"
        self.bound.append(sequence)


def test_wheel_binding_walk_asks_tk_about_each_widget_class_once() -> None:
    frame = make_frame()
    labels = [FakeWidget("TLabel") for _ in range(20)]
    entry = FakeWidget("TEntry")
    section = FakeWidget("TFrame", *labels, entry)
    root = FakeWidget("TFrame", section)
    FakeWidget.classes_asked = FakeWidget.children_asked = 0

    frame._bind_descendant_wheels(root)
    assert all(label.bound == ["<MouseWheel>"] for label in labels) and entry.bound == ["<MouseWheel>"]
    first_walk = FakeWidget.classes_asked

    FakeWidget.classes_asked = FakeWidget.children_asked = 0
    frame._bind_descendant_wheels(root)
    assert FakeWidget.classes_asked == 0, "a widget's class is asked of Tk once"
    assert FakeWidget.children_asked == 2, "only the containers are re-listed, so new children are still found"
    assert first_walk == 22


def test_wheel_binding_walk_still_finds_children_added_later() -> None:
    frame = make_frame()
    section = FakeWidget("TFrame", FakeWidget("TLabel"))
    root = FakeWidget("TFrame", section)
    frame._bind_descendant_wheels(root)
    late = FakeWidget("TButton")
    section.kids.append(late)
    frame._bind_descendant_wheels(root)
    assert late.bound == ["<MouseWheel>"]


def test_scrollregion_is_only_reconfigured_when_the_content_size_changes() -> None:
    frame = make_frame()
    frame.content = FakeWidget("TFrame")
    frame._update_scrollregion(None)  # type: ignore[arg-type]
    frame._update_scrollregion(None)  # type: ignore[arg-type]  # a pure scroll step moves the content, same size
    assert frame.canvas.configured == [(0, 0, 1000, CONTENT)]
    frame.canvas.bbox_value = (0, 0, 1000, CONTENT + 50)
    frame._update_scrollregion(None)  # type: ignore[arg-type]
    assert frame.canvas.configured[-1] == (0, 0, 1000, CONTENT + 50) and len(frame.canvas.configured) == 2
