"""Display labels for fluid pickers: the code is shown only when it adds information."""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable

from i18n.catalog_text import catalog_text

_INTERNAL_CODE = re.compile(r"[A-Z0-9]+(?:_[A-Z0-9]+)+")


def is_internal_code(code: object) -> bool:
    """True for a program key such as BLACK_WATER or ASME_B36_19_SCH10S, which tells the person nothing the name does not.

    Short product codes (F76, DMA, 316L) are not internal: people use them in conversation.
    """
    return bool(code) and _INTERNAL_CODE.fullmatch(str(code)) is not None


def _plain(text: object) -> str:
    return "".join(ch for ch in str(text).casefold() if ch.isalnum())


def fluid_label(translate: Callable[[str], str] | None, fluid: object) -> str:
    """Name of the fluid, with its code appended only when the name does not already contain it."""
    name = str(catalog_text(translate, fluid.name_tr))
    code = str(getattr(fluid, "code", "") or "")
    if not code or is_internal_code(code) or _plain(code) in _plain(name) or _plain(name) in _plain(code):
        return name
    return f"{name} · {code}"


def fluid_labels(translate: Callable[[str], str] | None, fluids: Iterable[object]) -> dict[str, object]:
    """Map unique labels to fluids; two fluids with the same label are told apart by their code."""
    labelled = [(fluid_label(translate, fluid), fluid) for fluid in fluids]
    counts: dict[str, int] = {}
    for label, _ in labelled:
        counts[label] = counts.get(label, 0) + 1
    result: dict[str, object] = {}
    for label, fluid in labelled:
        if counts[label] > 1 and str(fluid.code) not in label:  # an internal key is still the only way to tell two same-named fluids apart
            label = f"{label} · {fluid.code}"
        result[label] = fluid
    return result
