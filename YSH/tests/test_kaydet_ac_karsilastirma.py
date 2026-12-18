"""The comparison helpers of the save / open audit must see every kind of difference, and nothing else."""
from __future__ import annotations

from uuid import uuid4

from tools.kaydet_ac_karsilastirma import MISSING, diff, diff_texts, mask_volatile, normalize


def test_equal_documents_have_no_difference_even_after_the_database_round_trip() -> None:
    uid = uuid4()
    document = {"a": {"b": [1, 2.5, "ç"], "id": uid}, "t": (1, 2), "n": None, "ok": True}
    assert diff(normalize(document), normalize(document)) == []
    assert normalize(document)["t"] == [1, 2] and normalize(document)["a"]["id"] == str(uid)


def test_a_changed_value_is_named_with_its_path() -> None:
    before = {"discharge": {"fields": {"l": "85", "d": "105,3"}, "items": [{"name": "Vana", "k": 10.0}]}}
    after = {"discharge": {"fields": {"l": "85", "d": "105.3"}, "items": [{"name": "Vana", "k": 10.5}]}}
    assert diff(before, after) == ["discharge.fields.d: '105,3' -> '105.3'", "discharge.items[0].k: 10.0 -> 10.5"]


def test_a_lost_or_new_key_and_a_shorter_list_are_differences() -> None:
    assert diff({"a": 1, "b": 2}, {"a": 1}) == [f"b: 2 -> {MISSING}"]
    assert diff({"a": 1}, {"a": 1, "c": 3}) == [f"c: {MISSING} -> 3"]
    assert diff({"l": [1, 2, 3]}, {"l": [1, 2]}) == [f"l[2]: 3 -> {MISSING}"]


def test_a_value_that_changes_type_is_a_difference_but_equal_values_are_not() -> None:
    assert diff({"x": 1}, {"x": 1.0}) == ["x: 1 -> 1.0"]
    assert diff({"x": True}, {"x": 1}) == ["x: True -> 1"]
    assert diff({"x": "1"}, {"x": 1}) == ["x: '1' -> 1"]
    assert diff({"x": None}, {"x": None}) == [] and diff([], []) == [] and diff("a", "a") == []


def test_texts_are_compared_as_a_multiset_and_dates_are_masked() -> None:
    before = [("text", "Hesap Tarihi 18.12.2026 09:15"), ("text", "V = 1,27 m/s"), ("text", "V = 1,27 m/s")]
    after = [("text", "Hesap Tarihi 19.12.2026 10:02"), ("text", "V = 1,27 m/s")]
    assert diff_texts(before, after) == ["sadece once  [text] 'V = 1,27 m/s'"]
    assert diff_texts(after, before) == ["sadece sonra [text] 'V = 1,27 m/s'"]
    assert diff_texts(before, list(reversed(before))) == []


def test_only_dates_and_clock_times_are_masked_not_numbers() -> None:
    assert mask_volatile("2026-12-18T09:15:00+03:00") == "<zaman>"
    assert mask_volatile("18.12.2026 09:15") == "<zaman>" and mask_volatile("09:15:07") == "<zaman>"
    for text in ("Re = 127323,95", "f = 0,0195", "DN 100", "16 bar", "1,013", "12.5 m"):
        assert mask_volatile(text) == text


def test_the_report_counts_every_section_and_decides_the_exit_code(tmp_path) -> None:
    from tools.kaydet_ac_denetimi import SECTIONS, write_report

    clean = {"findings": {key: [] for key, _ in SECTIONS}, "info": ["Ornek proje: 40 girdi okundu"], "notes": [], "errors": [], "boxes": []}
    assert write_report(tmp_path, {"yaz": clean, "oku": clean}, []) == 0
    text = (tmp_path / "kaydet_ac_raporu.txt").read_text(encoding="utf-8")
    assert "A. GIRDILER KAYDET -> KAPAT -> AC SONRASINDA DEGISTI (ayni oturum): 0" in text and "Ornek proje: 40 girdi okundu" in text

    broken = {**clean, "findings": {**clean["findings"], "girdi": ["[Ornek proje] pipe_design.fields.q: '100' -> '10'"]}}
    assert write_report(tmp_path, {"yaz": broken, "oku": clean}, []) == 1
    assert "pipe_design.fields.q" in (tmp_path / "kaydet_ac_raporu.txt").read_text(encoding="utf-8")
    assert write_report(tmp_path, {"yaz": {**clean, "errors": ["KeyError"]}, "oku": clean}, []) == 1      # an uncaught error is a problem
    assert write_report(tmp_path, {"yaz": clean}, ["oku: zaman asimi"]) == 3                             # an unfinished audit is never "clean"
    assert "DENETIM TAMAMLANAMADI" in (tmp_path / "kaydet_ac_raporu.txt").read_text(encoding="utf-8")


def test_only_a_button_that_ends_in_the_verb_counts_as_calculate() -> None:
    """'Tüm Hesaplar (Word)' contains "hesapla" and opens a real save dialog: the audit must never press it."""
    from tools.kaydet_ac_denetimi import is_calculate_button

    for text in ("Hesapla", "Çapı Hesapla", "Et Kalınlığını Hesapla", "ENPY Hesapla", "Tüm Satırları Hesapla", " Hesapla "):
        assert is_calculate_button(text), text
    for text in ("Tüm Hesaplar (Word)", "Word Raporu Oluştur", "Hesaplanan", "Hesap Geçmişi", "Hesaplama Adımları", ""):
        assert not is_calculate_button(text), text


def test_the_report_shows_logged_errors_dialogs_and_counted_message_boxes(tmp_path) -> None:
    from tools.kaydet_ac_denetimi import SECTIONS, write_report

    clean = {"findings": {key: [] for key, _ in SECTIONS}, "info": [], "notes": [], "errors": [], "boxes": [], "dialogs": [], "logs": []}
    box = "Hesap Geçmişi: Hesap başarılı; tarihsel kayıt saklanamadı."
    quiet = {**clean, "dialogs": ["asksaveasfilename: Word Raporu Oluştur"], "boxes": [box] * 30}
    assert write_report(tmp_path, {"yaz": quiet, "oku": clean}, []) == 0        # a cancelled dialog and message boxes alone are only information
    text = (tmp_path / "kaydet_ac_raporu.txt").read_text(encoding="utf-8")
    assert "30x [yaz] " + box in text and text.count(box) == 1                 # one line with a count, not thirty lines
    assert "W. ACILMAK ISTENEN DOSYA PENCERELERI" in text and "Word Raporu Oluştur" in text

    logged = {**clean, "logs": ["ysh.main_window: Calculation succeeded but snapshot capture/persistence failed | sqlite3.IntegrityError"]}
    assert write_report(tmp_path, {"yaz": logged, "oku": clean}, []) == 1       # an error the program swallowed is a finding
    text = (tmp_path / "kaydet_ac_raporu.txt").read_text(encoding="utf-8")
    assert "L. PROGRAMIN GUNLUGUNE YAZDIGI HATALAR" in text and "sqlite3.IntegrityError" in text
