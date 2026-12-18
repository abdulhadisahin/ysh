"""The pure part of the Turkish audit: what it calls English, a shown key or an open placeholder, and what it collects."""
from __future__ import annotations

import pytest

from i18n.messages_tr import MESSAGES as TR
from types import SimpleNamespace

from i18n.catalog_text import catalog_text
from i18n.translator import Translator
from tools.turkce_siniflandirma import (catalog_findings, code_tokens, collect_texts, english_words, judge, library_findings,
                                         record_findings, shown_key)

PREFIXES = {key.split(".", 1)[0] for key in TR}


@pytest.mark.parametrize("text", ["Hesapla", "Boru iç çapı", "Deniz Suyu Soğutma", "Hazen-Williams", "NPSH marjı",
                                  "EN 10220 / ISO 4200 (PDF)", "Tab / Shift+Tab: hücreler; Enter: alt satır", "{value} mm"])
def test_turkish_texts_and_allowed_names_pass(text: str) -> None:
    assert not judge(text.replace("{value}", "12"), PREFIXES)


@pytest.mark.parametrize("text", ["Calculate the result", "Select a fluid", "Source required", "Error", "Fuel Delivery", "Pump"])
def test_english_texts_are_reported(text: str) -> None:
    assert judge(text, PREFIXES).english


def test_a_translation_key_that_reaches_the_screen_is_reported() -> None:
    assert shown_key("Servis: engineering.select.service", PREFIXES) == "engineering.select.service"
    assert shown_key("libraries.db dosyası", PREFIXES) == ""  # a file name is not a key
    assert judge("engineering.select.service", PREFIXES).shown_key


def test_an_unfilled_placeholder_is_reported() -> None:
    assert judge("Di {diameter} mm", PREFIXES).open_placeholder == "{diameter}"
    assert not judge("Di 134,50 mm", PREFIXES)


def test_a_cited_document_title_may_stay_english() -> None:
    assert not judge("Kaynak: Subsea Environmental Factors for Fastener Design.", PREFIXES)


def test_a_turkish_sentence_with_one_borrowed_word_is_not_reported() -> None:
    assert english_words("Çıkış filter") == ("filter",)
    assert not judge("Çıkış filter", PREFIXES)


def test_the_whole_turkish_catalogue_passes_its_own_audit() -> None:
    flagged = {key: judge(text, PREFIXES).reasons() for key, text in TR.items() if isinstance(text, str) and judge(text, PREFIXES)
               and not judge(text, PREFIXES).open_placeholder}
    assert not flagged, flagged


class Fake:
    """Just enough of a Tk widget for the collector."""

    def __init__(self, cls: str, path: str, children=(), **options) -> None:
        self._cls, self._path, self._children, self._options = cls, path, list(children), options

    def __str__(self) -> str:
        return self._path

    def winfo_class(self) -> str:
        return self._cls

    def winfo_children(self):
        return self._children

    def cget(self, name: str):
        if name not in self._options:
            raise KeyError(name)
        return self._options[name]

    def getvar(self, name: str):
        return self._options["vars"][name]

    def tabs(self):
        return list(self._options["tabs"])

    def tab(self, tab_id: str, _option: str):
        return self._options["tabs"][tab_id]

    def get_children(self, _parent: str):
        return list(self._options["rows"])

    def item(self, iid: str, _option: str):
        return self._options["rows"][iid]

    def heading(self, column: str, _option: str):
        return self._options["headings"][column]


def test_the_collector_reads_captions_choices_tabs_headings_and_cells() -> None:
    tree = Fake("Treeview", ".t", columns=("a", "b"), headings={"a": "Ad", "b": "Değer"}, rows={"1": ("NATO F-76", "0,85")})
    book = Fake("TNotebook", ".n", tabs={"t1": "Boru Tasarımı", "t2": "Pump"})
    box = Fake("TCombobox", ".c", values=("Standart", "Manuel"), text="")
    label = Fake("TLabel", ".l", text="", textvariable="v", vars={"v": "Hazır"})
    root = Fake("Tk", ".", [Fake("TButton", ".b", text="Hesapla"), box, book, tree, label])
    shown = collect_texts(root)
    texts = {(item.kind, item.text) for item in shown}
    assert ("text", "Hesapla") in texts and ("choice", "Standart") in texts and ("choice", "Manuel") in texts
    assert ("tab", "Boru Tasarımı") in texts and ("tab", "Pump") in texts
    assert ("heading", "Ad") in texts and ("heading", "Değer") in texts
    assert ("cell", "NATO F-76") in texts and ("text", "Hazır") in texts
    assert all(item.is_data for item in shown if item.kind == "cell")


def test_an_input_box_shows_its_value_not_the_name_of_its_variable() -> None:
    # Tk answers cget("text") of an entry or combobox with the variable's name ("PY_VAR21"); that is no text on the screen.
    entry = Fake("TEntry", ".e", text="PY_VAR21", textvariable="v", vars={"v": "12,5"})
    box = Fake("TCombobox", ".c", text="PY_VAR39", textvariable="w", vars={"w": "Karbon Çelik"}, values=("Karbon Çelik",))
    label = Fake("TLabel", ".l", text="PY_VAR7")  # a caption that really shows a variable name is still reported
    texts = {(item.kind, item.text) for item in collect_texts(Fake("Tk", ".", [entry, box, label]))}
    assert ("text", "12,5") in texts and ("text", "Karbon Çelik") in texts
    assert ("text", "PY_VAR21") not in texts and ("text", "PY_VAR39") not in texts
    assert ("text", "PY_VAR7") in texts


def test_a_widget_that_cannot_be_read_is_skipped_not_fatal() -> None:
    class Broken(Fake):
        def winfo_children(self):
            raise RuntimeError("gone")

    assert [(item.kind, item.text) for item in collect_texts(Broken("TFrame", ".x", text="Hesapla"))] == [("text", "Hesapla")]


def test_menu_entries_are_collected() -> None:
    class Menu(Fake):
        def index(self, _end: str):
            return 1

        def entrycget(self, index: int, _option: str):
            return ("Dosya", "Çıkış")[index]

    assert {item.text for item in collect_texts(Menu("Menu", ".m"))} == {"Dosya", "Çıkış"}


def test_catalogue_findings_name_the_key_and_the_reason() -> None:
    found = catalog_findings({"a.good": "Hesapla", "a.bad": "Calculate the result", "a.open": "Di {d} mm"}, {"a"})
    assert [key for key, _text, _why in found] == ["a.bad"]


def test_factory_records_are_judged_after_their_turkish_display_mapping() -> None:
    translate = Translator("tr").translate
    rows = {"kural": [SimpleNamespace(name="D243 Fuel Velocity Criterion", notes="Typical maximum; depends on alloy"),
                      SimpleNamespace(name="Fresh Water", notes="")]}
    found = record_findings(rows, translate, catalog_text, PREFIXES)
    assert [(group, field) for group, field, _shown, _why in found] == [("kural", "notes")]  # the name has a Turkish display text


def test_a_code_is_not_an_english_word_but_is_reported_apart() -> None:
    assert not judge("FRESH_WATER · Tatlı Su", PREFIXES)
    assert code_tokens("FRESH_WATER · Tatlı Su; HARD_LIMIT") == ("FRESH_WATER", "HARD_LIMIT")
    assert judge("Fresh Water [WATER]", PREFIXES).english  # a name written out is still English


def test_a_record_scan_reads_nested_records_and_skips_codes() -> None:
    nested = SimpleNamespace(name="Seawater", reference=SimpleNamespace(document="Cooling water table", code="SEA_WATER_X"))
    found = record_findings({"x": [nested]}, Translator("tr").translate, catalog_text, PREFIXES)
    assert [(group, field) for group, field, _shown, _why in found] == [("x", "document")]


def test_every_factory_record_of_the_library_reads_turkish() -> None:
    """Rules, surfaces, materials, sources, standards, constants: the record the library lists or shows in its detail pane."""
    found = library_findings(PREFIXES)
    assert not found, "\n".join(f"{group}.{field}: {shown[:90]}" for group, field, shown, _why in found)
