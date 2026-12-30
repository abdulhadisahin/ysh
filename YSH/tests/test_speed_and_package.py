"""Speed work and package cleaning before the V5 build (30.12.2026): only what was measured, no change in results."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from services.snapshot_history_service import SnapshotHistoryService
from ui import formula_preload

ROOT = Path(__file__).resolve().parents[2]


class Root:
    """The few calls the preload makes on the window, with a clock turned by hand."""

    def __init__(self) -> None:
        self.pointer, self.pending, self.bound = (0, 0), None, {}

    def after(self, _ms, callback):
        self.pending = callback

    def bind(self, sequence, callback, add=None):
        self.bound[sequence] = callback
        return sequence

    def unbind(self, sequence, _identifier):
        del self.bound[sequence]

    def winfo_pointerxy(self):
        return self.pointer

    def turn(self) -> None:
        callback, self.pending = self.pending, None
        callback()


@pytest.fixture
def loaded(monkeypatch):
    names: list[str] = []
    monkeypatch.setattr(formula_preload.importlib, "import_module", names.append)
    monkeypatch.setattr(formula_preload.FormulaPreload, "_draw_once", staticmethod(lambda: names.append("draw")))
    return names


def test_the_formula_library_waits_for_an_idle_user(loaded) -> None:
    root = Root()
    formula_preload.FormulaPreload(root)
    for step in range(20):  # the mouse never rests
        root.pointer = (step + 1, 0)
        root.turn()
    assert loaded == []
    for _ in range(formula_preload.IDLE_TICKS):
        root.turn()
    assert len(loaded) == 1
    root.bound["<KeyPress>"]()  # typing again
    for _ in range(formula_preload.IDLE_TICKS):
        root.turn()
    assert len(loaded) == 1


def test_the_preload_ends_and_leaves_nothing_behind(loaded) -> None:
    root = Root()
    formula_preload.FormulaPreload(root)
    while root.pending is not None:
        root.turn()
    assert loaded == [*formula_preload.MODULES, "draw"] and root.bound == {}


def test_a_missing_library_only_stops_the_preload(monkeypatch) -> None:
    def missing(name):
        raise ImportError(name)

    monkeypatch.setattr(formula_preload.importlib, "import_module", missing)
    root = Root()
    formula_preload.FormulaPreload(root)
    while root.pending is not None:
        root.turn()
    assert root.bound == {}


def test_a_history_record_is_decoded_once_and_again_when_it_differs(monkeypatch) -> None:
    calls = []
    monkeypatch.setattr("services.snapshot_history_service.CalculationSnapshot",
                        SimpleNamespace(from_payload=lambda payload: calls.append(payload) or object()))
    service, identifier = SnapshotHistoryService(None), uuid4()

    def record(value):
        return SimpleNamespace(id=identifier, outputs={"results": {"snapshot": {"value": value}}})

    first = service._decoded_record(record(1))
    assert service._decoded_record(record(1)) is first and len(calls) == 1
    assert service._decoded_record(record(2)) is not first and len(calls) == 2


def test_developer_files_stay_out_of_the_package() -> None:
    spec = (ROOT / "build" / "ysh.spec").read_text(encoding="utf-8")
    assert '{"tests", "tools"}' in spec and "excludes=unused_modules" in spec and "startswith(unused_data)" in spec
    program = [path for path in (ROOT / "YSH").rglob("*.py") if not {"tests", "tools"} & set(path.relative_to(ROOT / "YSH").parts)]
    for path in program:
        text = path.read_text(encoding="utf-8")
        assert "from tools" not in text and "import tools" not in text, path
