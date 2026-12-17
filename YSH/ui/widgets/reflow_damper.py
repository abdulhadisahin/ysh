"""Stops a responsive layout from flipping back and forth at one width.

A page chooses wide / two-column / stacked cards from the cards' requested widths, and a card's requested width can
depend on the arrangement it is in (a narrower card wraps its text or stacks its metrics). Near a threshold the
page then answers its own change: wide asks for two columns, two columns ask for wide again, forty milliseconds
apart, for ever. A change that only undoes the previous change, at the same width and moments later, is that
answer; ignoring it settles the page in the arrangement it just reached. A resize, a new result or a language
change still reflows normally, because those arrive later or at another width.
"""
from __future__ import annotations

import time

WINDOW_SECONDS = 0.25


class ReflowDamper:
    """Remember the width and time of the last layout change made from a ``<Configure>`` event."""

    def __init__(self) -> None:
        self._width = 0
        self._at = 0.0

    def blocks(self, width: int) -> bool:
        """True when a layout change at ``width`` would follow the previous change at once, at the same width."""
        return width == self._width and time.monotonic() - self._at < WINDOW_SECONDS

    def changed(self, width: int) -> None:
        """Record that the layout has just changed at ``width``."""
        self._width = width
        self._at = time.monotonic()
