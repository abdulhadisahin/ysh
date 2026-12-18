"""Pure helpers of the Turkish audit (no Tk): what counts as English, a shown message key or an unfilled placeholder.

``turkce_denetimi.py`` collects every text the window shows and asks :func:`judge` about each of them.
"""
from __future__ import annotations

import dataclasses
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import Enum

# English words that are not Turkish words (so a Turkish sentence never trips on them). Technical abbreviations and proper
# names (NPSH, AISI, NATO, Hazen-Williams ...) are not words of this list on purpose: they are allowed to stay as they are.
ENGLISH_WORDS = frozenset("""
the and with without for from this that these those your you please yes are were been being have had will would should
about above after again against because before below between both during each other over same some such than then there
their them they through under until upon very what when where which while who whom whose why into onto out off
select selected choose chosen enter entered type value values unit units input inputs output outputs result results
calculate calculated calculation calculations compute computed error errors warning warnings info information message
success failed failure invalid required missing optional available unavailable current stale update updated keep kept
open close closed save saved load loaded delete deleted remove removed add added edit edited clear cleared apply applied
cancel confirm continue back next previous finish start stop reset refresh reload export import print preview copy paste
default defaults custom manual automatic standard standards library libraries project projects system systems setting
settings report reports history record records table tables list lists name names description notes note title label
source sources reference references revision version status state states active inactive enabled disabled verified
unverified verification factory user users pipe pipes pump pumps fluid fluids fuel water seawater fresh cooling delivery
suction discharge flow flows rate head loss losses pressure temperature velocity viscosity density roughness friction
diameter wall thickness length height depth width material materials surface condition conditions design designed
minimum maximum average nominal actual theoretical allowable stress strength yield safety tolerance allowance corrosion
bend radius weld joint valve valves fitting fittings elbow strainer filter tank vessel level static dynamic total
limit limits range ranges rule rules profile profiles scope service line lines circuit circuits family
page pages tab tabs window windows dialog menu toolbar button buttons field fields column columns row rows
file files folder folders path format language english turkish help about license
welcome loading running done ready waiting busy
linked unlinked link links applied changed change changes difference differences
only all none any every more less most least first last
typical depends depending depend based according using used use uses side sides guidance guide recommended recommendation
product engine classification internal criterion criteria taken lower higher upper other reduce rolled specification
specifications cites cited document documents chapter section clause edition copper nickel steel iron brass aluminium
aluminum galvanized stainless carbon plastic cast drawn frictional institute hydraulic tool data updated auxiliary
average where which
""".split())

# Words that are English in one use and Turkish in another stay out of ENGLISH_WORDS above; these are the near misses worth
# remembering when the list is extended: not, can, has, set, top, end, red, an, as, is, on, or, to, at, in, us, so, do.

# Phrases that are meant to stay as they are: keyboard keys and the titles of cited documents.
# Titles of cited publications and names of organisations stay as published (longest first).
ALLOWED_PHRASES = (
    "Hydraulic Institute Data Tool, Fluid Flow - Pipe Frictional Losses",
    "Copper Development Association - Copper-Nickel Seawater System Design",
    "Subsea Environmental Factors for Fastener Design",
    "Seawater Thermophysical Properties Library - Tables",
    "Wärtsilä 31 Product Guide",
    "copper.org",
    "Hydraulic Institute Data Tool",
    "Hydraulic Institute",
)
KEY_NAMES = re.compile(r"\b(?:Shift|Ctrl|Alt|Tab|Enter|Esc|Delete|Del|Space)\b")

KEY_LIKE = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+")
# An identifier such as FRESH_WATER or HARD_LIMIT is a code, not a word; it is reported apart (``code_tokens``).
CODE_TOKEN = re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")
OPEN_PLACEHOLDER = re.compile(r"\{[a-zA-Z_][a-zA-Z0-9_]*\}")
WORD = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüÂâÎîÛû]+")


@dataclass(frozen=True, slots=True)
class Verdict:
    """Why a shown text looks wrong."""

    english: tuple[str, ...] = ()
    shown_key: str = ""
    open_placeholder: str = ""

    def __bool__(self) -> bool:
        return bool(self.english or self.shown_key or self.open_placeholder)

    def reasons(self) -> str:
        parts = []
        if self.english:
            parts.append("Ingilizce sozcuk: " + ", ".join(self.english))
        if self.shown_key:
            parts.append("ceviri anahtari gorunuyor: " + self.shown_key)
        if self.open_placeholder:
            parts.append("doldurulmamis yer tutucu: " + self.open_placeholder)
        return "; ".join(parts)


def code_tokens(text: str) -> tuple[str, ...]:
    """Identifiers such as ``FRESH_WATER`` that the screen shows as they are stored."""
    return tuple(dict.fromkeys(CODE_TOKEN.findall(text)))


def english_words(text: str) -> tuple[str, ...]:
    """The English words in a text, in order of appearance and without repeats (codes are not words)."""
    found: list[str] = []
    for word in WORD.findall(OPEN_PLACEHOLDER.sub(" ", CODE_TOKEN.sub(" ", text))):
        lowered = word.lower()
        if lowered in ENGLISH_WORDS and lowered not in found:
            found.append(lowered)
    return tuple(found)


def shown_key(text: str, prefixes: Iterable[str]) -> str:
    """A translation key that reached the screen (``engineering.select.service``), or ''."""
    known = set(prefixes)
    for token in re.split(r"[\s,;:()\[\]]+", text):
        token = token.strip(".")
        if KEY_LIKE.fullmatch(token) and token.split(".", 1)[0] in known:
            return token
    return ""


def judge(text: str, prefixes: Iterable[str] = ()) -> Verdict:
    """Is this text fit for the Turkish window? An empty Verdict says yes.

    A single English word in a longer Turkish sentence is reported only when the sentence has no Turkish letter and
    no other Turkish word to hold it; a text made only of English words is always reported.
    """
    text = text.strip()
    for phrase in ALLOWED_PHRASES:
        text = text.replace(phrase, " ")
    text = KEY_NAMES.sub(" ", text).strip()
    if not text:
        return Verdict()
    english = english_words(text)
    if english:
        has_turkish_letter = any(ch in "çğıöşüÇĞİÖŞÜ" for ch in text)
        words = [w for w in WORD.findall(OPEN_PLACEHOLDER.sub(" ", CODE_TOKEN.sub(" ", text))) if len(w) > 2]
        mostly_english = len(english) * 2 >= len(words) or len(english) >= 2
        if mostly_english and not (has_turkish_letter and len(english) < 2):
            return Verdict(english=english, shown_key=shown_key(text, prefixes),
                           open_placeholder=(OPEN_PLACEHOLDER.search(text) or [""])[0])
    key = shown_key(text, prefixes)
    placeholder = (OPEN_PLACEHOLDER.search(text) or [""])[0]
    return Verdict(shown_key=key, open_placeholder=placeholder) if key or placeholder else Verdict()


# ---- collecting what a window shows -------------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Shown:
    """One text on the screen: where it is, what kind of place it is, and the text itself."""

    where: str
    kind: str
    text: str
    widget_class: str = ""

    @property
    def is_data(self) -> bool:
        """Names of records and typed values are the user's or the library's data, not interface text."""
        return self.kind in ("cell", "list_item")


def _words(value: object) -> list[str]:
    if isinstance(value, (list, tuple)):
        return [str(part) for part in value]
    return [str(value)] if value not in (None, "") else []


ENTRY_CLASSES = frozenset({"TEntry", "Entry", "TCombobox", "Combobox", "TSpinbox", "Spinbox"})


def collect_texts(widget) -> list[Shown]:
    """Every text under a widget: captions, shown values, list choices, headings, tabs, menus, titles and notes.

    The widget only needs the usual Tk methods; a call that raises is skipped, so one odd widget never stops the audit.
    """
    found: list[Shown] = []

    def call(name: str, *args, default=None):
        try:
            return getattr(widget, name)(*args)
        except Exception:
            return default

    where = str(widget)
    kind_class = str(call("winfo_class", default=""))

    def add(kind: str, value: object) -> None:
        for text in _words(value):
            if text.strip():
                found.append(Shown(where, kind, text, kind_class))

    if kind_class not in ENTRY_CLASSES:  # a box has no caption: Tk answers "text" with the name of its variable
        add("text", call("cget", "text", default=""))
    variable = call("cget", "textvariable", default="")
    if variable:
        add("text", call("getvar", str(variable), default=""))
    if kind_class in ("TCombobox", "Combobox"):
        add("choice", call("cget", "values", default=()))
    if kind_class in ("Toplevel", "Tk"):
        add("title", call("title", default=""))
    if kind_class == "Text":
        add("note", call("get", "1.0", "end", default=""))
    if kind_class in ("TNotebook", "Notebook"):
        for tab in call("tabs", default=()) or ():
            add("tab", call("tab", tab, "text", default=""))
    if kind_class in ("Treeview", "TTreeview"):
        for column in call("cget", "columns", default=()) or ():
            heading = call("heading", column, "text", default="")
            add("heading", heading)
        for item in call("get_children", "", default=()) or ():
            add("cell", call("item", item, "values", default=()))
    if kind_class == "Listbox":
        add("list_item", call("get", 0, "end", default=()))
    if kind_class == "Menu":
        last = call("index", "end", default=None)
        for index in range(last + 1 if isinstance(last, int) else 0):
            add("menu", call("entrycget", index, "label", default=""))
    for child in call("winfo_children", default=()) or ():
        found.extend(collect_texts(child))
    return found


# ---- what can be checked without a window -------------------------------------------------------------------------

def catalog_findings(messages: dict, prefixes: Iterable[str]) -> list[tuple[str, str, str]]:
    """(key, text, why) for every Turkish catalogue text that reads as English or shows a key.

    A catalogue text holds {placeholders} on purpose, so an open placeholder is not a finding here.
    """
    known = set(prefixes)
    found = []
    for key, text in messages.items():
        if isinstance(text, str):
            verdict = judge(text, known)
            if verdict and not verdict.open_placeholder:
                found.append((key, text, verdict.reasons()))
    return found


# Fields of a record that hold a code or a value shown through its own translation key, never prose.
RECORD_SKIP = frozenset({"code", "id", "key", "url", "standard", "source_type", "parameter_type", "fluid_group", "line_type",
                         "rule_nature", "verification", "system_family", "parameter", "property_name", "default_method",
                         "name_en", "verification_status", "classification"})


def record_strings(record: object, *, skip: frozenset[str] = RECORD_SKIP) -> Iterator[tuple[str, str]]:
    """(field, text) for every text of a record, nested records included; codes and enums are left out."""
    if isinstance(record, str):
        yield "", record
        return
    if isinstance(record, Enum) or record is None or isinstance(record, (int, float, bool, bytes)):
        return
    if dataclasses.is_dataclass(record) and not isinstance(record, type):
        items = [(f.name, getattr(record, f.name, None)) for f in dataclasses.fields(record)]
    else:
        items = list(getattr(record, "__dict__", {}).items())
    for name, value in items:
        if name in skip or name.endswith("_id"):
            continue
        if isinstance(value, str):
            yield name, value
        else:
            yield from ((inner or name, text) for inner, text in record_strings(value, skip=skip))


def record_findings(groups: dict[str, Iterable], translate, display, prefixes: Iterable[str]) -> list[tuple[str, str, str, str]]:
    """(group, field, shown text, why) for records whose text still reads as English after ``display`` (``catalog_text``)."""
    known = set(prefixes)
    found: dict[tuple[str, str, str], str] = {}
    for group, rows in groups.items():
        for row in rows:
            for name, value in record_strings(row):
                if value:
                    shown = str(display(translate, value))
                    verdict = judge(shown, known)
                    if verdict:
                        found[(group, name, shown)] = verdict.reasons()
    return [(group, name, shown, why) for (group, name, shown), why in sorted(found.items())]


def library_findings(prefixes: Iterable[str]) -> list[tuple[str, str, str, str]]:
    """Records of a fresh library database (and the factory seeds) whose text is still English after the Turkish mapping.

    Every record the library can list is read (systems, fluids and their specifications, rules, profiles, sources, surfaces,
    pipe standards and sizes, materials, constants), so the detail pane of a record is covered as well as the list.
    """
    import tempfile
    from pathlib import Path

    from database.library_database import LibraryDatabase
    from engineering import catalog_seeds
    from i18n.catalog_text import CONSTANT_DISPLAY_KEYS, catalog_text
    from i18n.translator import Translator
    from repositories.engineering_constant_repository import EngineeringConstantRepository
    from repositories.material_repository import MaterialRepository
    from services.engineering_constant_service import EngineeringConstantService
    from services.engineering_library_service import EngineeringLibraryService
    from services.library_catalog import CATEGORIES
    from services.material_service import MaterialService

    database = LibraryDatabase(Path(tempfile.mkdtemp(prefix="ysh_turkce_kayit_")) / "libraries.db")
    database.initialize()
    library = EngineeringLibraryService(database)
    groups: dict[str, list] = {category.code: list(library.list_records(category.code, None)) for category in CATEGORIES}
    groups["malzemeler"] = list(MaterialService(MaterialRepository(database)).get_all_materials())
    groups["sabitler"] = list(EngineeringConstantService(EngineeringConstantRepository(database)).get_all_constants())
    groups["tohum-akiskan"] = list(catalog_seeds.fluid_seeds())
    groups["tohum-kural"] = list(catalog_seeds.rule_seeds())
    groups["tohum-yuzey"] = list(catalog_seeds.surface_seeds())
    translate = Translator("tr").translate

    def display(translate_, text):  # what the library list shows: the mapping, or the constant's own Turkish name
        return translate_("constant." + CONSTANT_DISPLAY_KEYS[text]) if text in CONSTANT_DISPLAY_KEYS else catalog_text(translate_, text)

    return record_findings(groups, translate, display, prefixes)
