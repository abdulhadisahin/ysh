"""Accepted display equations, shared without importing Tk widgets."""
_REQUIRED_WALL = r"s = \max\left(s_0+c+b+s_{\mathrm{tol}},\ s_{\mathrm{min}}\right)"

MATHTEXT_LINES = {
    "Qm³/s = Qm³/h / 3600": r"Q_{\mathrm{m^3/s}} = \frac{Q_{\mathrm{m^3/h}}}{3600}",
    "D = √((4 × Qm³/s) / (π × V))": r"D = \sqrt{\frac{4Q_{\mathrm{m^3/s}}}{\pi V}}",
    "σallow = Rp0.2 / B": r"\sigma_{\mathrm{allow}} = \frac{R_{p0.2}}{B}",
    "s0 = (da × pc) / ((20 × σallow × v) + pc)": r"s_0 = \frac{d_a p_c}{(20\sigma_{\mathrm{allow}}v)+p_c}",
    "b = 0.4 × (da / R) × s0": r"b = 0.4\left(\frac{d_a}{R}\right)s_0",
    "s = s0 + c + b": r"s = s_0 + c + b",
    "Qpump = m × Vfuel + b": r"Q_{\mathrm{pump}} = mV_{\mathrm{fuel}} + b",
    "m = Σ((Vfuel − V̄fuel)(Qpump − Q̄pump)) / Σ(Vfuel − V̄fuel)²": r"m = \frac{\sum((V_{\mathrm{fuel}}-\bar{V}_{\mathrm{fuel}})(Q_{\mathrm{pump}}-\bar{Q}_{\mathrm{pump}}))}{\sum(V_{\mathrm{fuel}}-\bar{V}_{\mathrm{fuel}})^2}",
    "b = Q̄pump − m × V̄fuel": r"b = \bar{Q}_{\mathrm{pump}} - m\bar{V}_{\mathrm{fuel}}",
    "t = Vfuel / Qpump": r"t = \frac{V_{\mathrm{fuel}}}{Q_{\mathrm{pump}}}",
    "V = 4Q / (πDi²)": r"V = \frac{4Q}{\pi D_i^2}",
    "Re = VDi / ν": r"Re = \frac{VD_i}{\nu}",
    "k/Di = k / Di": r"k/D_i = \frac{k}{D_i}",
    "Ktotal = Σ(quantity × K)": r"K_{\mathrm{total}} = \sum(\mathrm{quantity}\cdot K)",
    "hL = 6400 × Ktotal × Q² / Di⁴": r"h_L = \frac{6400K_{\mathrm{total}}Q^2}{D_i^4}",
    "hf = 6.4 × 10⁶ × f × L × Q² / Di⁵": r"h_f = \frac{6.4\times10^6fLQ^2}{D_i^5}",
    "hhat = hf + hL": r"h_{\mathrm{hat}} = h_f + h_L",
    "Hs = Hgeo + hhat": r"H_s = H_{\mathrm{geo}} + h_{\mathrm{hat}}",
    "he = hf + hL": r"h_e = h_f + h_L",
    "ENPYm = PE/(ρg) − Pb/(ρg) − HEgeo − he": r"ENPY_m = \frac{P_E}{\rho g} - \frac{P_b}{\rho g} - H_{E\mathrm{geo}} - h_e",
    "ΔENPY = ENPYm − NPSHr": r"\Delta ENPY = ENPY_m - NPSH_r",
    "σallow = 68 MPa": r"\sigma_{\mathrm{allow}} = 68\,\mathrm{MPa}",
    "1/√f = −2 log10(k/(3.7Di) + 2.51/(Re√f))":
        r"\frac{1}{\sqrt{f}} = {-2}\log_{10}\left(\frac{k}{3.7D_i}+\frac{2.51}{Re\sqrt{f}}\right)",
    "Qgerekli = Vtransfer / tdef": r"Q_{\mathrm{required}} = \frac{V_{\mathrm{transfer}}}{t_{\mathrm{target}}}",
    "ttransfer = Vtransfer / Qtulumba": r"t_{\mathrm{transfer}} = \frac{V_{\mathrm{transfer}}}{Q_{\mathrm{pump}}}",
    "Qsolution = A × q": r"Q_{\mathrm{solution}} = A\cdot q",
    "Qfoam = Cfoam × Qsolution": r"Q_{\mathrm{foam}} = C_{\mathrm{foam}}\cdot Q_{\mathrm{solution}}",
    "Qwater = (1 - Cfoam) × Qsolution": r"Q_{\mathrm{water}} = (1-C_{\mathrm{foam}})\cdot Q_{\mathrm{solution}}",
    "Vfoam = Qfoam × t": r"V_{\mathrm{foam}} = Q_{\mathrm{foam}}\cdot t",
    "rHW = 605000 × Q^1.85 / (CHW^1.85 × Di^4.87)":
        r"r_{\mathrm{HW}} = \frac{605000\,Q^{1.85}}{C_{\mathrm{HW}}^{1.85}D_i^{4.87}}",
    "ΔpHW = rHW × L": r"\Delta p_{\mathrm{HW}} = r_{\mathrm{HW}}L",
    # Wall thickness with the configured tolerance and minimum (the stored step text is a catalog key,
    # the displayed lines are its Turkish and English translations).
    "formula2.required_wall": _REQUIRED_WALL,
    "s = max(s0 + c + b + uygulanan tolerans, yapılandırılmış minimum)": _REQUIRED_WALL,
    "s = max(s0 + c + b + applied tolerance, configured minimum)": _REQUIRED_WALL,
}


# Subscript words of the display equations. The symbol identifiers (σallow, Qpump, ...) stay
# language-neutral in the engineering layer; only what the person reads is localized.
SUBSCRIPT_WORDS = {
    "allow": {"tr": "müs", "en": "allow"},
    "pump": {"tr": "tulumba", "en": "pump"},
    "fuel": {"tr": "yakıt", "en": "fuel"},
    "total": {"tr": "toplam", "en": "total"},
    "quantity": {"tr": "adet", "en": "quantity"},
    "foam": {"tr": "köpük", "en": "foam"},
    "solution": {"tr": "çözelti", "en": "solution"},
    "water": {"tr": "su", "en": "water"},
    "required": {"tr": "gerekli", "en": "required"},
    "target": {"tr": "hedef", "en": "target"},
}


def localized_mathtext(source: str, language: str) -> str:
    """Swap English subscript words inside a MathText source for the display language."""
    if language == "tr":
        source = source.replace("NPSH_r", "ENPY_g")  # ENPYm (mevcut) and ENPYg (gerekli)
    for word, names in SUBSCRIPT_WORDS.items():
        source = source.replace(r"\mathrm{%s}" % word, r"\mathrm{%s}" % names.get(language, names["en"]))
    return source


# Plain text is only touched where an English word follows a capital letter; the Turkish-named
# transfer symbols (Qgerekli, tdef, ...) and prose are left alone.
_SYMBOL_SUFFIX = {word: names for word, names in SUBSCRIPT_WORDS.items()
                  if word in ("allow", "pump", "fuel", "total", "foam", "solution", "water")}


def localize_symbols(text: str, language: str) -> str:
    """Display-only: σallow → σmüs, Qpump → Qtulumba ... in plain text (never used as a lookup key)."""
    import re

    if language == "en" or not text:
        return text
    text = re.sub(r"(?<![A-Za-z])NPSHr(?![A-Za-z])", "ENPYg", text)
    pattern = r"(?<=[A-Zσ\u0304])(%s)(?![A-Za-z])" % "|".join(_SYMBOL_SUFFIX)
    text = re.sub(pattern, lambda m: _SYMBOL_SUFFIX[m.group(1)].get(language, m.group(1)), text)
    return text.replace("Σ(quantity", "Σ(" + SUBSCRIPT_WORDS["quantity"].get(language, "quantity"))
