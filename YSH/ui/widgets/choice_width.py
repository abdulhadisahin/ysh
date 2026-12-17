"""Width, in characters, for a combobox that shows one of a known set of choices."""
from __future__ import annotations

from collections.abc import Iterable


def choice_width(labels: Iterable[str], *, low: int = 24, high: int = 52) -> int:
    """The longest label, kept between `low` and `high`, so a box fits its text instead of filling the window."""
    longest = max((len(str(label)) for label in labels), default=0)
    return max(low, min(high, longest + 2))
