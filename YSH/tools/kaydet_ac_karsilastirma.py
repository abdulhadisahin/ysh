"""Tk-free comparison helpers of the save / open audit (``kaydet_ac_denetimi.py``).

They only compare plain data, so they are tested without a window (``tests/test_kaydet_ac_karsilastirma.py``).
"""
from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterable, Mapping

MISSING = "(yok)"
# a date or a clock time a result may print ("18.12.2026 09:15", "2026-12-18T09:15:00+03:00", "09:15:07"): different on every run
_VOLATILE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:[+-]\d{2}:\d{2}|Z)?"
                       r"|\d{1,2}[./]\d{1,2}[./]\d{4}(?:[ ,]+\d{1,2}:\d{2}(?::\d{2})?)?"
                       r"|\b\d{1,2}:\d{2}:\d{2}\b")


def normalize(value: object) -> object:
    """The form a value has after it went through the project database: JSON lists, text ids, no tuples."""
    return json.loads(json.dumps(value, ensure_ascii=False, default=str))


def mask_volatile(text: str) -> str:
    """Hide dates and clock times, which differ on every run and are not part of a calculation."""
    return _VOLATILE.sub("<zaman>", text)


def diff(before: object, after: object, path: str = "") -> list[str]:
    """Every place where two JSON-like values differ, as ``path: before -> after`` lines (empty = equal)."""
    here = path or "(kok)"
    if isinstance(before, Mapping) and isinstance(after, Mapping):
        lines: list[str] = []
        for key in sorted({*before, *after}, key=str):
            lines += diff(before.get(key, MISSING), after.get(key, MISSING), f"{path}.{key}" if path else str(key))
        return lines
    if isinstance(before, (list, tuple)) and isinstance(after, (list, tuple)):
        lines = []
        for index in range(max(len(before), len(after))):
            lines += diff(before[index] if index < len(before) else MISSING,
                          after[index] if index < len(after) else MISSING, f"{path}[{index}]")
        return lines
    if type(before) is type(after) and before == after:
        return []
    return [f"{here}: {_short(before)} -> {_short(after)}"]


def diff_texts(before: Iterable[tuple[str, str]], after: Iterable[tuple[str, str]]) -> list[str]:
    """Texts (kind, text) seen only before or only after, ignoring order and masking dates and times."""
    first = Counter((kind, mask_volatile(text)) for kind, text in before)
    second = Counter((kind, mask_volatile(text)) for kind, text in after)
    lines = [f"sadece once  [{kind}] {_short(text)}" for (kind, text), count in sorted((first - second).items()) for _ in range(count)]
    lines += [f"sadece sonra [{kind}] {_short(text)}" for (kind, text), count in sorted((second - first).items()) for _ in range(count)]
    return lines


def _short(value: object, limit: int = 90) -> str:
    text = value if value is MISSING else repr(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"
