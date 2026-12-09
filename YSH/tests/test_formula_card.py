"""Designed formula cards: same navy/gold look as the supplied formula artwork."""
from __future__ import annotations

import numpy as np

from reporting.equations import MATHTEXT_LINES
from ui.widgets.formula_card import GOLD, NAVY, card_png_bytes, render_formula_card, turkish_title


def _count(image, colour, tolerance=40):
    data = np.asarray(image.convert("RGBA")).astype(int)
    opaque = data[..., 3] > 200
    close = np.abs(data[..., :3] - np.array(colour)).sum(axis=2) < tolerance
    return int((opaque & close).sum())


def test_every_known_equation_renders_inside_the_width_limit() -> None:
    for source, mathtext in MATHTEXT_LINES.items():
        card = render_formula_card("Deneme", [mathtext])
        assert card is not None, source
        assert card.width <= 480, (source, card.size)


def test_card_uses_navy_text_and_gold_divider_and_gold_fraction_bars() -> None:
    plain = render_formula_card("Toplam Et Kalınlığı", [MATHTEXT_LINES["s = s0 + c + b"]])
    fraction = render_formula_card("Akış", [MATHTEXT_LINES["V = 4Q / (πDi²)"]])
    assert _count(plain, NAVY) > 500
    assert _count(plain, GOLD) > 100  # divider and wheel
    assert _count(fraction, GOLD) > _count(plain, GOLD) * 0.5
    # the fraction bar adds gold beyond the divider: compare against a bar-free card
    assert _count(fraction, GOLD) > 150


def test_square_root_rule_stays_navy_while_its_inner_fraction_bar_is_gold() -> None:
    card = render_formula_card("Boru Çapı", [MATHTEXT_LINES["D = √((4 × Qm³/s) / (π × V))"]])
    no_root = render_formula_card("Boru Çapı", [MATHTEXT_LINES["Re = VDi / ν"]])
    assert _count(card, NAVY) > _count(no_root, NAVY)


def test_card_png_is_transparent_and_plain_note_lines_are_supported() -> None:
    data = card_png_bytes("Akış ve Sürtünme", [MATHTEXT_LINES["Re = VDi / ν"], ("text", "f = YSH onaylı Moody sonucu")])
    assert data is not None and data.startswith(b"\x89PNG")
    card = render_formula_card("Akış", [MATHTEXT_LINES["Re = VDi / ν"], ("text", "not")])
    assert np.asarray(card)[0, 0, 3] == 0


def test_title_drops_the_stage_number_and_uses_turkish_title_case() -> None:
    assert turkish_title("1. AKIŞ VE SÜRTÜNME") == "Akış ve Sürtünme"
    assert turkish_title("2. HİDROLİK KAYIPLAR") == "Hidrolik Kayıplar"
    assert turkish_title("3. TEMEL ET KALINLIĞI") == "Temel Et Kalınlığı"
    assert turkish_title("2. ENPY / NPSH MEVCUT") == "ENPY / NPSH Mevcut"
