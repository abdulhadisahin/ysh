"""Formula display: Turkish subscript words in Turkish, English untouched, symbols neutral."""
from __future__ import annotations

from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from reporting.equations import MATHTEXT_LINES, SUBSCRIPT_WORDS, localize_symbols, localized_mathtext
from reporting.formula_card import render_formula_card


def test_language_probe_key_exists_in_both_catalogs() -> None:
    assert TR["formula.symbol_language"] == "tr"
    assert EN["formula.symbol_language"] == "en"


def test_turkish_display_replaces_every_english_subscript_word() -> None:
    for source, mathtext in MATHTEXT_LINES.items():
        turkish = localized_mathtext(mathtext, "tr")
        for word, names in SUBSCRIPT_WORDS.items():
            assert r"\mathrm{%s}" % word not in turkish, (source, word)
        assert localized_mathtext(mathtext, "en") == mathtext
    assert r"\mathrm{müs}" in localized_mathtext(MATHTEXT_LINES["σallow = Rp0.2 / B"], "tr")
    assert r"\mathrm{adet}" in localized_mathtext(MATHTEXT_LINES["Ktotal = Σ(quantity × K)"], "tr")


def test_localized_equations_still_render_as_cards_with_turkish_letters() -> None:
    for source, mathtext in MATHTEXT_LINES.items():
        card = render_formula_card("Deneme", [localized_mathtext(mathtext, "tr")])
        assert card is not None and card.width <= 480, source


def test_plain_text_symbols_follow_the_language_but_english_is_unchanged() -> None:
    assert localize_symbols("σallow = 68 MPa", "tr") == "σmüs = 68 MPa"
    assert localize_symbols("Qpump = m × Vfuel + b", "tr") == "Qtulumba = m × Vyakıt + b"
    assert localize_symbols("V̄fuel − Q̄pump", "tr") == "V̄yakıt − Q̄tulumba"
    assert localize_symbols("Ktotal = Σ(quantity × K)", "tr") == "Ktoplam = Σ(adet × K)"
    assert localize_symbols("hhat = hf + hL", "tr") == "hhat = hf + hL"
    assert localize_symbols("ΔENPY = ENPYm − NPSHr", "tr") == "ΔENPY = ENPYm − ENPYg"   # required ENPY: g = gerekli
    assert localize_symbols("ΔENPY = ENPYm − NPSHr", "en") == "ΔENPY = ENPYm − NPSHr"
    assert "ENPY_g" in localized_mathtext(MATHTEXT_LINES["ΔENPY = ENPYm − NPSHr"], "tr")
    assert "NPSH_r" in localized_mathtext(MATHTEXT_LINES["ΔENPY = ENPYm − NPSHr"], "en")
    # descriptions and prose are never touched
    assert localize_symbols("Estimated pump capacity", "tr") == "Estimated pump capacity"
    for text in ("σallow = 68 MPa", "Qpump | pump capacity | m³/h"):
        assert localize_symbols(text, "en") == text
