"""Load the formula drawing library in small pieces while the user is idle.

The first formula window used to freeze for seconds, because Matplotlib and its fonts were imported at that moment. The pieces
are loaded on the window's own loop, one at a time and only when mouse and keyboard rest: a second thread would compete with
every Tk call. A formula window opened earlier just loads the rest itself.
"""
from __future__ import annotations

import importlib
import logging
import os
import tkinter as tk
from pathlib import Path

MODULES = (
    "numpy.linalg", "numpy.ma", "packaging.version", "pyparsing", "dateutil.rrule", "kiwisolver", "matplotlib",
    "matplotlib.font_manager", "matplotlib.textpath", "matplotlib.patches", "matplotlib.image", "matplotlib.legend",
    "matplotlib.axes", "matplotlib.figure", "matplotlib.backends.backend_agg",
)
TICK_MS = 250
IDLE_TICKS = 4  # one second without mouse or keyboard before each run of pieces


def use_bundled_fonts(folder: Path) -> None:
    """Let Matplotlib list only its own fonts, once, in ``folder``; call before Matplotlib is imported.

    Formulas and charts use Matplotlib's own fonts. Without this it reads every font of the computer, and in the exe at every
    start, because PyInstaller gives it a new empty settings folder each time.
    """
    os.environ["MPL_IGNORE_SYSTEM_FONTS"] = "1"
    os.environ["MPLCONFIGDIR"] = str(folder)


class FormulaPreload:
    def __init__(self, root: tk.Misc) -> None:
        self._root = root
        self._steps = [*(lambda name=name: importlib.import_module(name) for name in MODULES), self._draw_once]
        self._quiet = 0
        self._pointer: tuple[int, int] | None = None
        self._key = root.bind("<KeyPress>", self._busy, add="+")
        self._button = root.bind("<ButtonPress>", self._busy, add="+")
        root.after(TICK_MS, self._tick)

    @staticmethod
    def _draw_once() -> None:
        from reporting.formula_card import _equation_image
        _equation_image("x", 20.0)  # reads the fonts

    def _busy(self, _event: object | None = None) -> None:
        self._quiet = 0

    def _tick(self) -> None:
        pointer = self._root.winfo_pointerxy()
        if pointer != self._pointer:
            self._pointer = pointer
            self._quiet = 0
        self._quiet += 1
        if self._quiet > IDLE_TICKS:
            step = self._steps.pop(0)
            try:
                step()
            except Exception:  # noqa: BLE001  (the first formula window reports a real problem)
                logging.getLogger(__name__).info("Formula drawing could not be prepared in advance.", exc_info=True)
                self._steps.clear()
        if self._steps:
            self._root.after(TICK_MS, self._tick)
        else:
            self._root.unbind("<KeyPress>", self._key)
            self._root.unbind("<ButtonPress>", self._button)
