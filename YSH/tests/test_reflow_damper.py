"""A responsive page must not answer its own layout change forever (seen: Discharge, workspace 1209 px)."""
from __future__ import annotations

from pathlib import Path

import pytest

from ui.widgets import reflow_damper
from ui.widgets.reflow_damper import ReflowDamper

ROOT = Path(__file__).resolve().parents[1]


def test_a_change_right_after_a_change_at_the_same_width_is_blocked(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = [100.0]
    monkeypatch.setattr(reflow_damper.time, "monotonic", lambda: clock[0])
    damper = ReflowDamper()
    assert damper.blocks(1209) is False  # nothing changed yet
    damper.changed(1209)
    clock[0] += 0.04
    assert damper.blocks(1209) is True  # the 40 ms answer of the page to its own change


def test_another_width_or_a_later_moment_reflows_normally(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = [100.0]
    monkeypatch.setattr(reflow_damper.time, "monotonic", lambda: clock[0])
    damper = ReflowDamper()
    damper.changed(1209)
    clock[0] += 0.04
    assert damper.blocks(1300) is False  # a real resize
    clock[0] += reflow_damper.WINDOW_SECONDS
    assert damper.blocks(1209) is False  # a new result or a language change, long after


@pytest.mark.parametrize("name", ["discharge_head_loss_page", "suction_npsh_page", "transfer_pump_page"])
def test_the_pages_that_choose_a_layout_from_requested_widths_use_the_damper(name: str) -> None:
    source = (ROOT / f"ui/pages/{name}.py").read_text(encoding="utf-8")
    assert "ReflowDamper()" in source
    assert "available_width is not None and self._reflow_damper.blocks(width)" in source
    assert source.index("self._reflow_damper.blocks(width)") < source.index("self._reflow_damper.changed(width)")
