"""Designed formula cards: navy title, gold divider with a helm wheel, bold italic serif equations.

Pure rendering (Matplotlib MathText glyph outlines + Pillow); no Tk import, so it can be
tested headless.  Fraction bars are drawn in gold, every other glyph in navy, matching the
supplied artwork in ``resources/formulas``.
"""
from __future__ import annotations

import io
import math
import re
from functools import lru_cache

NAVY = (0, 21, 53)
GOLD = (193, 137, 2)

_TITLE_FONT_CANDIDATES = ("segoeuib.ttf", "SegoeUIB.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf")
_MATHTEXT_RC = {
    "mathtext.fontset": "custom",
    "mathtext.rm": "STIXGeneral:bold",
    "mathtext.it": "STIXGeneral:italic:bold",
    "mathtext.bf": "STIXGeneral:bold",
    "mathtext.cal": "STIXGeneral:italic:bold",
    "mathtext.default": "it",
}
_SUPERSAMPLE = 4


def turkish_title(text: str) -> str:
    """Drop a leading ``1. `` stage number and set the rest in Title Case (Turkish aware)."""
    text = re.sub(r"^\s*\d+\.\s*", "", text).strip()
    small = {"ve", "ile", "of", "and", "the", "/"}
    words = []
    for index, word in enumerate(text.split()):
        lowered = word.replace("I", "ı").replace("İ", "i").lower()
        if index and lowered in small:
            words.append(lowered)
            continue
        if word.isupper() and len(word) <= 4 and any(c.isdigit() for c in word):
            words.append(word)
            continue
        if word.isupper() and word.replace(".", "").isalpha() and len(word) <= 4 and word in {"ENPY", "NPSH"}:
            words.append(word)
            continue
        head = lowered[:1]
        head = {"i": "İ", "ı": "I"}.get(head, head.upper())
        words.append(head + lowered[1:])
    return " ".join(words)


@lru_cache(maxsize=32)
def _load_title_font(size: int):
    from PIL import ImageFont

    try:
        import matplotlib
        import os

        bundled = os.path.join(matplotlib.get_data_path(), "fonts", "ttf", "DejaVuSans-Bold.ttf")
    except Exception:
        bundled = "DejaVuSans-Bold.ttf"
    for name in (*_TITLE_FONT_CANDIDATES[:3], bundled):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _spaced(mathtext: str) -> str:
    """Give ``=``, ``+`` and a binary ``-`` the breathing room the artwork has."""
    # \sum is drawn as the oversized display operator; the plain capital sigma matches the artwork.
    spaced = mathtext.replace(r"\sum", r"\Sigma").replace("=", r"\;=\;").replace("+", r"\;+\;")
    return re.sub(r"(?<![\^{(])-", r"\;-\;", spaced)


@lru_cache(maxsize=256)
def _equation_image(mathtext: str, size_px: float):
    """Render one MathText line as a tight RGBA image (navy glyphs, gold fraction bars).

    Cached by line and size (a card renders the same lines again whenever its page refreshes); callers only read the image.
    """
    import matplotlib
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import PathPatch, Rectangle
    from matplotlib.path import Path as MplPath
    from matplotlib.textpath import TextToPath
    from PIL import Image

    import logging

    noisy = [logging.getLogger(name) for name in ("matplotlib.mathtext", "matplotlib._mathtext")]
    levels = [log.level for log in noisy]
    for log in noisy:
        log.setLevel(logging.ERROR)  # the radical glyph pieces have no TeX name; harmless
    try:
        with matplotlib.rc_context(_MATHTEXT_RC):
            converter = TextToPath()
            glyph_info, glyph_map, rects = converter.get_glyphs_mathtext(
                FontProperties(size=converter.FONT_SCALE), f"${_spaced(mathtext)}$"
            )
    finally:
        for log, level in zip(noisy, levels):
            log.setLevel(level)
    scale = size_px / converter.FONT_SCALE
    sampled = scale * _SUPERSAMPLE
    glyph_paths = []
    for glyph_id, x, y, glyph_scale in glyph_info:
        verts, codes = glyph_map[glyph_id]
        if len(verts) == 0:
            continue
        verts = np.asarray(verts, dtype=float) * glyph_scale + (x, y)
        glyph_paths.append(MplPath(verts * sampled, codes))
    bar_rects = []
    for verts, _codes in rects:
        corners = verts[:4]
        left, right = min(v[0] for v in corners), max(v[0] for v in corners)
        low, high = min(v[1] for v in corners), max(v[1] for v in corners)
        bar_rects.append((left * sampled, low * sampled, right * sampled, high * sampled))
    xs, ys = [], []
    for path in glyph_paths:
        extents = path.get_extents()
        xs += [extents.x0, extents.x1]
        ys += [extents.y0, extents.y1]
    for x1, y1, x2, y2 in bar_rects:
        xs += [x1, x2]
        ys += [y1, y2]
    if not xs:
        return None
    margin = 2 * _SUPERSAMPLE
    x0, x1, y0, y1 = min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin
    width, height = max(1, math.ceil(x1 - x0)), max(1, math.ceil(y1 - y0))
    figure = Figure(figsize=(width / 100, height / 100), dpi=100)
    figure.patch.set_alpha(0.0)
    axes = figure.add_axes((0, 0, 1, 1))
    axes.set_xlim(x0, x0 + width)
    axes.set_ylim(y0, y0 + height)
    axes.axis("off")
    axes.patch.set_alpha(0.0)
    navy = tuple(c / 255 for c in NAVY)
    gold = tuple(c / 255 for c in GOLD)
    for path in glyph_paths:
        axes.add_patch(PathPatch(path, facecolor=navy, edgecolor="none", lw=0))
    for rx1, ry1, rx2, ry2 in bar_rects:
        is_fraction = not _is_radical_rule(rx1, ry1, rx2, ry2, glyph_paths)
        axes.add_patch(Rectangle((rx1, ry1), rx2 - rx1, ry2 - ry1,
                                 facecolor=gold if is_fraction else navy, edgecolor="none", lw=0))
    canvas = FigureCanvasAgg(figure)
    canvas.draw()
    image = Image.fromarray(np.asarray(canvas.buffer_rgba()).copy(), "RGBA")
    return image.resize((max(1, image.width // _SUPERSAMPLE), max(1, image.height // _SUPERSAMPLE)),
                        Image.LANCZOS)


def _is_radical_rule(x1: float, y1: float, x2: float, y2: float, glyph_paths) -> bool:
    """A square-root's top rule starts where the radical glyph ends and sits at its top."""
    thickness = y2 - y1
    for path in glyph_paths:
        e = path.get_extents()
        if abs(e.x1 - x1) <= max(2.0, thickness * 2) and e.y1 >= y2 - thickness * 3 and e.y0 < y1 - 4 * thickness:
            return True
    return False


@lru_cache(maxsize=16)
def _helm_wheel(diameter: int):
    """Gold ship's wheel (ring, eight spokes with handles), supersampled for clean edges."""
    from PIL import Image, ImageDraw

    s = diameter * _SUPERSAMPLE
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = s / 2
    r_out = s * 0.40
    ring = s * 0.045
    d.ellipse((c - r_out, c - r_out, c + r_out, c + r_out), outline=GOLD + (255,), width=round(ring * 1.4))
    r_in = s * 0.17
    d.ellipse((c - r_in, c - r_in, c + r_in, c + r_in), outline=GOLD + (255,), width=round(ring * 1.2))
    for k in range(8):
        a = math.radians(45 * k)
        ux, uy = math.cos(a), math.sin(a)
        d.line((c + ux * r_in, c + uy * r_in, c + ux * s * 0.485, c + uy * s * 0.485), fill=GOLD + (255,),
               width=max(2, round(ring)))
        d.ellipse((c + ux * s * 0.465 - ring, c + uy * s * 0.465 - ring,
                   c + ux * s * 0.465 + ring, c + uy * s * 0.465 + ring), fill=GOLD + (255,))
    d.ellipse((c - ring * 1.1, c - ring * 1.1, c + ring * 1.1, c + ring * 1.1), fill=GOLD + (255,))
    return img.resize((diameter, diameter), Image.LANCZOS)


@lru_cache(maxsize=256)
def _text_image(text: str, size_px: float):
    """A plain note line (for example the Moody result) in the same navy as the equations."""
    from PIL import Image, ImageDraw

    font = _load_title_font(max(11, round(size_px * 0.42)))
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    left, top, right, bottom = probe.textbbox((0, 0), text, font=font)
    image = Image.new("RGBA", (right - left + 4, bottom - top + 6), (0, 0, 0, 0))
    ImageDraw.Draw(image).text((2 - left, 3 - top), text, font=font, fill=NAVY + (255,))
    return image


def render_formula_card(title: str, equations: list, *, equation_px: float = 36.0,
                        max_width: int = 480):
    """Compose title, divider and equations; shrink the type until the card fits ``max_width``.

    ``equations`` holds MathText strings, or ``("text", note)`` tuples for plain lines.
    """
    from PIL import Image, ImageDraw

    size = float(equation_px)
    while True:
        lines = [_text_image(e[1], size) if isinstance(e, tuple) else _equation_image(e, size)
                 for e in equations]
        lines = [img for img in lines if img is not None]
        if not lines:
            return None
        content_width = max(img.width for img in lines)
        title_px = max(13, round(size * 0.6))
        title_font = _load_title_font(title_px)
        probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        left, top, right, bottom = probe.textbbox((0, 0), title, font=title_font)
        title_w, title_h = right - left, bottom - top
        card_width = max(content_width, title_w) + 12
        if card_width <= max_width or size <= 12:
            break
        size = max(12.0, size * (max_width / card_width) * 0.97)
    wheel_d = max(16, round(title_px * 1.25))
    gap = round(size * 0.28)
    rule_gap = round(size * 0.22)
    pad = 6
    height = pad + title_h + rule_gap + wheel_d + rule_gap + sum(img.height for img in lines) + gap * (len(lines) - 1) + pad
    card = Image.new("RGBA", (card_width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)
    y = pad
    draw.text(((card_width - title_w) / 2 - left, y - top), title, font=title_font, fill=NAVY + (255,))
    y += title_h + rule_gap
    span = max(round(card_width * 0.84), wheel_d * 3)
    x0 = (card_width - span) // 2
    mid = y + wheel_d // 2
    thick = max(2, round(size * 0.075))
    wheel_gap = round(wheel_d * 0.18)
    draw.rectangle((x0, mid - thick // 2, card_width // 2 - wheel_d // 2 - wheel_gap, mid - thick // 2 + thick - 1), fill=GOLD + (255,))
    draw.rectangle((card_width // 2 + wheel_d // 2 + wheel_gap, mid - thick // 2, x0 + span, mid - thick // 2 + thick - 1), fill=GOLD + (255,))
    card.alpha_composite(_helm_wheel(wheel_d), ((card_width - wheel_d) // 2, y))
    y += wheel_d + rule_gap
    for index, img in enumerate(lines):
        card.alpha_composite(img, ((card_width - img.width) // 2, y))
        y += img.height + (gap if index < len(lines) - 1 else 0)
    return card


def card_png_bytes(title: str, equations: list[str], **kwargs) -> bytes | None:
    """PNG bytes for the card (what ``tk.PhotoImage(data=...)`` consumes); the same card is drawn only once."""
    try:
        key = (title, tuple(equations), tuple(sorted(kwargs.items())))
        hash(key)
    except TypeError:
        return _card_png(title, tuple(equations), tuple(sorted(kwargs.items(), key=lambda item: item[0])))
    return _card_png_cached(key)


@lru_cache(maxsize=128)
def _card_png_cached(key: tuple) -> bytes | None:
    title, equations, kwargs = key
    return _card_png(title, equations, kwargs)


def _card_png(title: str, equations: tuple, kwargs: tuple) -> bytes | None:
    card = render_formula_card(title, list(equations), **dict(kwargs))
    if card is None:
        return None
    buffer = io.BytesIO()
    card.save(buffer, format="PNG")
    return buffer.getvalue()
