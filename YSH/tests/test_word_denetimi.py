"""The helpers of ``tools/word_denetimi.py`` (the Word report audit of the real window) do what the audit relies on. No window needed."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from docx import Document

from tools.word_denetimi import (SECTIONS, docx_texts, is_shown, missing_on_screen, numeric_fields, screen_numbers,
                                 turkish_findings, write_report)


def field(label, value, unit=""):
    return SimpleNamespace(label=label, value=value, unit=unit, symbol="")


# ---------------------------------------------------------------------------------------------- numbers on a Turkish screen

@pytest.mark.parametrize("text, expected", [
    ("127.323,95", [(127323.95, 2)]),                 # grouped with dots, decimal comma
    ("0,015", [(0.015, 3)]),
    ("DN 100", [(100.0, 0)]),
    ("-12,5 m", [(-12.5, 1)]),
    ("20,00 m³/h", [(20.0, 2)]),
    ("2e-06", [(2e-06, 6)]),                           # an exponent moves the decimals the screen shows
    ("7,09 × 10⁻⁵", [(7.09e-05, 7)]),                  # the written form of a small ratio: one number, not 7,09 and 10
    ("ν = 3,00 × 10⁻⁶ m²/s", [(3.0e-06, 8)]),
    ("DN100", []),                                     # a number glued to letters is a name, not a value
])
def test_screen_numbers_reads_turkish_number_text(text, expected) -> None:
    found = screen_numbers([text])
    assert len(found) == len(expected)
    for (value, decimals), (want, places) in zip(found, expected):
        assert value == pytest.approx(want, rel=1e-12) and decimals == places


def test_a_lone_thousands_group_is_read_both_ways() -> None:
    """1.013 is a whole number grouped by a dot on a Turkish screen but also a plain decimal: both must count as shown."""
    found = screen_numbers(["1.013"])
    assert (1.013, 3) in found and (1013.0, 0) in found
    assert is_shown(1013.0, found) and is_shown(1.013, found)


def test_a_number_inside_a_sentence_is_found_and_text_without_numbers_gives_none() -> None:
    assert screen_numbers(["Hız 0,69 m/s, Re 35.017,59"]) == [(0.69, 2), (35017.59, 2)]
    assert screen_numbers(["Hesapla", ""]) == []


# ---------------------------------------------------------------------------------------------- rounding the way the screen rounds

@pytest.mark.parametrize("value, shown, expected", [
    (0.01534, [(0.02, 2)], True),        # rounded to the 2 decimals the screen shows
    (0.03, [(0.02, 2)], False),          # off by more than half a unit of the last shown digit
    (35017.58923914089, [(35017.59, 2)], True),
    (35017.60, [(35017.59, 2)], False),
    (0.6934176, [(0.69, 2)], True),
    (0.7, [(0.69, 2)], False),
    (5.0, [], False),                    # nothing shown at all
])
def test_is_shown_follows_the_decimals_the_screen_prints(value, shown, expected) -> None:
    assert is_shown(value, shown) is expected


def test_a_neighbouring_number_does_not_stand_in_for_the_value() -> None:
    assert is_shown(0.0231, [(0.02, 2)]) and not is_shown(0.0231, [(0.03, 2)])
    assert is_shown(1013.25, [(1013.0, 0)]) and not is_shown(1013.75, [(1013.0, 0)])


# ---------------------------------------------------------------------------------------------- report fields

def test_numeric_fields_skip_text_yes_no_and_empty_fields() -> None:
    fields = [field("Hız", 0.69, "m/s"), field("Malzeme", "Çelik"), field("Korundu", True), None, field("Adet", 2, "")]
    assert numeric_fields(fields) == [("Hız", 0.69, "m/s"), ("Adet", 2.0, "")]


def test_missing_on_screen_names_each_number_the_screen_does_not_show() -> None:
    fields = [field("Hız", 0.6934176, "m/s"), field("Re", 35017.589, ""), field("hf", 0.1125, "m")]
    shown = screen_numbers(["0,69", "35.017,59"])
    assert missing_on_screen(fields, shown) == ["hf = 0.1125 m"]


def test_a_pressure_in_pa_may_stand_on_the_screen_in_bar_or_kpa() -> None:
    fields = [field("Emme haznesi mutlak basıncı", 101300.0, "Pa"), field("Buhar basıncı", 8550.0, "Pa"), field("Hazne", 120000.0, "Pa")]
    shown = screen_numbers(["1,013", "8,55", "120,0"])        # bar, bar, kPa
    assert missing_on_screen(fields, shown) == []
    assert missing_on_screen(fields, screen_numbers(["1,013", "9,55", "120,0"])) == ["Buhar basıncı = 8550 Pa"]


def test_only_pressures_get_other_units_and_gravity_is_not_a_free_pass() -> None:
    assert missing_on_screen([field("Yük", 101300.0, "m")], screen_numbers(["1,013"])) == ["Yük = 101300 m"]
    assert missing_on_screen([field("Yerçekimi ivmesi", 9.80665, "m/s²")], []) == ["Yerçekimi ivmesi = 9.80665 m/s²"]
    assert missing_on_screen([field("Hız", 9.80665, "m/s")], []) == ["Hız = 9.80665 m/s"]


def test_the_assumptions_are_checked_against_the_window_that_shows_them() -> None:
    from engineering.assumptions import DEFAULT_ASSUMPTIONS
    window = screen_numbers(["9,80665", "Cl = 6.377,71 · Cf = 6.377.707,02", "Cl = 6.400,00 · Cf = 6.400.000,00"])
    cl, cf = DEFAULT_ASSUMPTIONS.local_loss_coefficient, DEFAULT_ASSUMPTIONS.pipe_loss_coefficient
    gravity = field("Yerçekimi ivmesi", 9.80665, "m/s²")
    coefficients = [field("Yük kaybı katsayısı, yerel (Cl)", cl, ""), field("Yük kaybı katsayısı, boru (Cf)", cf, "")]
    assert missing_on_screen([gravity, *coefficients], [], window) == []
    # without the window nothing is exempt, and a number the window does not show is still a finding
    assert len(missing_on_screen([gravity, *coefficients], [])) == 3
    assert missing_on_screen([field("Yerçekimi ivmesi", 9.81, "m/s²")], [], window) == ["Yerçekimi ivmesi = 9.81 m/s²"]
    assert missing_on_screen([field("Yük kaybı katsayısı, yerel (Cl)", 6401.0, "")], [], window) == ["Yük kaybı katsayısı, yerel (Cl) = 6401"]
    # only the assumptions' own inputs may be matched by the window
    assert missing_on_screen([field("Hız", 9.80665, "m/s"), field("Yük", cl, "m")], [], window) == ["Hız = 9.80665 m/s", f"Yük = {cl:.10g} m"]
    assert missing_on_screen([gravity], screen_numbers(["9,80665"])) == []  # a page that shows it itself needs no window


# ---------------------------------------------------------------------------------------------- reading a Word file

def test_docx_texts_reads_paragraphs_tables_headers_and_footers_once_each(tmp_path) -> None:
    document = Document()
    document.sections[0].header.paragraphs[0].text = "Üst bilgi"
    document.sections[0].footer.paragraphs[0].text = "Alt bilgi"
    document.add_paragraph("Mühendislik Hesap Raporu")
    document.add_paragraph("Mühendislik Hesap Raporu")
    table = document.add_table(rows=2, cols=2)
    for number, text in enumerate(("Parametre", "Değer", "Hız", "0,69")):
        table.rows[number // 2].cells[number % 2].text = text
    path = tmp_path / "rapor.docx"
    document.save(path)
    found = docx_texts(path)
    assert sorted(found) == sorted(["Üst bilgi", "Alt bilgi", "Mühendislik Hesap Raporu", "Parametre", "Değer", "Hız", "0,69"])
    assert len(found) == len(set(found))


# ---------------------------------------------------------------------------------------------- Turkish judgement

def test_turkish_text_passes() -> None:
    assert turkish_findings(["Toplam basma yüksekliği", "Boru sürtünme kaybı", "0,69", "m³/h", "Çelik · P235TR2"]) == []


@pytest.mark.parametrize("text, reason", [
    ("The total head loss of the pipe", "Ingilizce"),
    ("None", "sorunlu"),
    ("Hız nan m/s", "sorunlu"),
    ("Traceback (most recent call last)", "sorunlu"),
    ("<object at 0x7f3a>", "sorunlu"),
    ("Debi {flow_rate} değeri", "yer tutucu"),
])
def test_what_does_not_belong_in_a_turkish_report_is_named(text, reason) -> None:
    problems = turkish_findings([text])
    assert len(problems) == 1 and reason in problems[0] and text[:20] in problems[0]


# ---------------------------------------------------------------------------------------------- the report file and exit codes

def read(out) -> str:
    return (out / "word_raporu.txt").read_text(encoding="utf-8")


def test_a_clean_run_writes_every_section_and_exits_0(tmp_path, capsys) -> None:
    code = write_report(tmp_path, {"info": ["3 rapor"], "findings": {}}, [])
    text = read(tmp_path)
    assert code == 0
    for _, heading in SECTIONS:
        assert f"{heading}: 0" in text
    assert "3 rapor" in text and "DENETIM TAMAMLANAMADI" not in text
    assert "dosya: 0   turkce: 0   sayi: 0   girdi: 0   birlesik: 0" in capsys.readouterr().out


@pytest.mark.parametrize("result", [
    {"findings": {"sayi": ["Hız = 0.69 m/s"]}},
    {"findings": {"birlesik": ["x"]}},
    {"errors": ["ValueError: boom"]},
    {"logs": ["ERROR something"]},
])
def test_any_finding_error_or_logged_error_exits_1(tmp_path, result) -> None:
    assert write_report(tmp_path, result, []) == 1


def test_dialogs_boxes_and_notes_are_information_only(tmp_path) -> None:
    code = write_report(tmp_path, {"dialogs": ["asksaveasfilename -> 01.docx"], "boxes": ["showinfo: Hazır"], "notes": ["Sekme yok"]}, [])
    text = read(tmp_path)
    assert code == 0 and "asksaveasfilename -> 01.docx" in text and "showinfo: Hazır" in text and "Sekme yok" in text


def test_a_run_that_did_not_finish_exits_3_and_says_why(tmp_path) -> None:
    assert write_report(tmp_path, {}, ["zaman asimi"]) == 3
    assert "DENETIM TAMAMLANAMADI" in read(tmp_path) and "zaman asimi" in read(tmp_path)


def test_a_long_list_of_findings_is_cut_and_counted(tmp_path) -> None:
    write_report(tmp_path, {"findings": {"turkce": [f"satir {i}" for i in range(100)]}}, [])
    text = read(tmp_path)
    assert "satir 79" in text and "satir 80" not in text and "... ve 20 satir daha" in text
