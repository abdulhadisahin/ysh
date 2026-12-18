"""Check that the Turkish program shows Turkish everywhere.

It opens the program on a temporary data folder (your real projects and settings are NOT touched), looks at every page of a
fuel, a fire and a seawater project, the calculated example project, the empty pages after pressing every "Hesapla" button,
every library window and category, the project settings, the history, the new-project window, the menus, the tooltips and the
message boxes, collects each text they show, and reports the ones that read as English, show a translation key, or still hold
an unfilled {placeholder}. The catalogues are checked on their own as well (``--statik``, no window needed).

Usage (from the repository root, with the project's venv):
    python YSH\\tools\\turkce_denetimi.py [cikti_klasoru]         whole audit (about a minute; do not touch the mouse)
    python YSH\\tools\\turkce_denetimi.py --statik [cikti_klasoru]  catalogues only

Writes turkce_denetimi_raporu.txt (what to fix) and turkce_denetimi_tum_metinler.txt (every interface text seen, for reading)
to the output folder. Exit code 0 = nothing to fix, 1 = something to fix, 3 = the audit itself did not finish.
"""
from __future__ import annotations

import os
import re
import sys
import tempfile
import traceback
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))

from tools.turkce_siniflandirma import Shown, catalog_findings, code_tokens, collect_texts, judge, library_findings  # noqa: E402

SECONDS = 240
STATIC_ONLY = "--statik" in sys.argv
_ARGS = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
OUT = Path(_ARGS[0] if _ARGS else "turkce_denetimi").resolve()
SHOWN: dict[str, list[Shown]] = {}  # scenario name -> every text seen there
NOTES: list[str] = []  # steps that could not be done (the audit goes on)
MESSAGES_SEEN: list[Shown] = []
ERRORS: list[str] = []  # exceptions that reached the window's callback handler (the program would show 'Beklenmeyen hata')
TOOLTIPS: list[tuple[object, object]] = []


def prefixes() -> set[str]:
    from i18n.messages_tr import MESSAGES

    return {key.split(".", 1)[0] for key in MESSAGES}


def static_findings() -> list[tuple[str, str, str]]:
    """Texts of the Turkish catalogue that read as English or show a key."""
    from i18n.messages_tr import MESSAGES

    return catalog_findings(MESSAGES, prefixes())


def factory_findings() -> list[tuple[str, str, str, str]]:
    """Factory records of a fresh library database whose text is still English after the Turkish display mapping."""
    return library_findings(prefixes())


def ascii_phrases(unique: dict[tuple[str, str], list[str]]) -> list[str]:
    """Texts of two or more words without a single Turkish letter: mostly fine (Boru, Debi), now and then English."""
    out = []
    for (kind, text), _where in unique.items():
        if kind in ("cell", "list_item", "note"):
            continue
        words = [w for w in text.replace("/", " ").split() if w.isalpha() and len(w) > 2]
        if len(words) >= 2 and text.isascii() and not any(ch.isdigit() for ch in text):
            out.append(text)
    return sorted(set(out))


def write_report(failed_run: str = "") -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    known = prefixes()
    everything = [*(item for items in SHOWN.values() for item in items), *MESSAGES_SEEN]
    unique: dict[tuple[str, str], list[str]] = defaultdict(list)
    first_seen: dict[tuple[str, str], Shown] = {}
    for scenario, items in SHOWN.items():
        for item in items:
            first_seen.setdefault((item.kind, item.text), item)
            places = unique[(item.kind, item.text)]
            if len(places) < 3 and scenario not in places:
                places.append(scenario)
    for item in MESSAGES_SEEN:
        unique[(item.kind, item.text)].append("messagebox")
    for widget, text in TOOLTIPS:
        try:
            text = text() if callable(text) else text
        except Exception:
            continue
        if isinstance(text, str) and text.strip():
            unique[("tooltip", text)].append(str(widget))
    static = static_findings()
    factory = factory_findings()
    data_hits, ui_hits = [], []
    for (kind, text), places in unique.items():
        verdict = judge(text, known)
        if not verdict:
            continue
        (data_hits if kind in ("cell", "list_item") else ui_hits).append((kind, text, verdict.reasons(), ", ".join(places[:3])))
    lines = ["TURKCE DENETIMI", f"gorunen metin: {len(everything)}  benzersiz: {len(unique)}  senaryo: {len(SHOWN)}", ""]
    lines += [f"A. KATALOGLAR (i18n/messages_tr.py): {len(static)} sorun"]
    lines += [f"  {key}: {text[:110]}  <- {why}" for key, text, why in static]
    lines += ["", f"A2. FABRIKA KAYITLARI (tum kutuphane kayitlari; Turkce gosterim eslemesinden sonra): {len(factory)} sorun"]
    lines += [f"  {group}.{name}: {shown[:110]}  <- {why}" for group, name, shown, why in factory]
    lines += ["", f"B. EKRANDA GORUNEN ARAYUZ METINLERI: {len(ui_hits)} sorun"]
    lines += [f"  [{kind}] {text[:110]}  <- {why}  ({where})" for kind, text, why, where in sorted(ui_hits)]
    lines += ["", f"C. KUTUPHANE KAYIT ADLARI / TABLO HUCRELERI: {len(data_hits)} (fabrika kayitlarinin Ingilizce adlari Turkcelestirilir; "
                  "kendi yazdiginiz adlar saymayin)"]
    lines += [f"  {text[:110]}  <- {why}  ({where})" for _kind, text, why, where in sorted(data_hits)[:300]]
    phrases = ascii_phrases(unique)
    lines += ["", f"D. TURKCE HARF ICERMEYEN COK SOZCUKLU METINLER (gozle bakin; cogu dogrudur): {len(phrases)}"]
    lines += [f"  {text[:120]}" for text in phrases[:250]]
    codes: dict[str, int] = defaultdict(int)
    variable_names = []
    for (kind_text, _places) in unique.items():
        kind, text = kind_text
        for token in code_tokens(text):
            if re.fullmatch(r"PY_VAR\d+", token):  # the name of a Tk variable, not a code of the program
                variable_names.append(first_seen[kind_text])
            else:
                codes[token] += 1
    lines += ["", f"F. KOD OLARAK GORUNEN SIMGELER (bilgi; hata sayilmaz, ekranda Turkce ad yerine kod gorunuyorsa duzeltilir): {len(codes)}"]
    lines += [f"  {token}  ({count} metin)" for token, count in sorted(codes.items())]
    lines += ["", f"G. TK DEGISKEN ADI OLARAK GORUNEN METINLER (ekranda 'PY_VAR12' gibi bir yazi varsa hatadir): {len(variable_names)}"]
    lines += [f"  [{item.kind}] {item.widget_class} {item.where}: {item.text}" for item in variable_names[:8]]
    lines += ["", f"H. YAKALANMAYAN HATALAR (program 'Beklenmeyen hata' penceresi gosterirdi): {len(ERRORS)}", *ERRORS[:20]]
    lines += ["", f"E. YAPILAMAYAN ADIMLAR: {len(NOTES)}", *(f"  {note}" for note in NOTES)]
    if failed_run:
        lines += ["", "DENETIM TAMAMLANAMADI:", failed_run]
    (OUT / "turkce_denetimi_raporu.txt").write_text("\n".join(lines), encoding="utf-8")
    interface = sorted({text for (kind, text) in unique if kind not in ("cell", "list_item")})
    (OUT / "turkce_denetimi_tum_metinler.txt").write_text("\n".join(interface), encoding="utf-8")
    problems = len(static) + len(factory) + len(ui_hits) + len(data_hits) + len(ERRORS)
    print(f"A. katalog sorunu: {len(static)}   A2. fabrika kaydi: {len(factory)}   B. ekran sorunu: {len(ui_hits)}   C. kayit adi: {len(data_hits)}   "
          f"H. yakalanmayan hata: {len(ERRORS)}   (yapilamayan adim: {len(NOTES)})", flush=True)
    print(f"Rapor: {OUT / 'turkce_denetimi_raporu.txt'}", flush=True)
    return 1 if problems else 0


if STATIC_ONLY:
    sys.exit(write_report())

# ---- the whole program, on a temporary data folder ---------------------------------------------------------------
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="ysh_turkce_")
import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402


def _note_box(title: object, message: object) -> None:
    MESSAGES_SEEN.append(Shown("messagebox", "title", str(title or "")))
    MESSAGES_SEEN.append(Shown("messagebox", "message", str(message or "")))


def _tell(*args: object, **kwargs: object) -> str:
    _note_box(args[0] if args else kwargs.get("title"), args[1] if len(args) > 1 else kwargs.get("message"))
    return "ok"


def _ask(*args: object, **kwargs: object) -> bool:
    _note_box(args[0] if args else kwargs.get("title"), args[1] if len(args) > 1 else kwargs.get("message"))
    return False


for _name in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _name, _tell)
for _name in ("askyesno", "askyesnocancel", "askokcancel", "askretrycancel", "askquestion"):
    setattr(messagebox, _name, _ask)

from ui.widgets.tooltip import Tooltip  # noqa: E402

_original_tooltip_init = Tooltip.__init__


def _remember_tooltip(self: Tooltip, widget: tk.Misc, text: object, *args: object, **kwargs: object) -> None:
    TOOLTIPS.append((widget, text))
    _original_tooltip_init(self, widget, text, *args, **kwargs)  # type: ignore[arg-type]


Tooltip.__init__ = _remember_tooltip  # type: ignore[method-assign]

from YSH.app import YSHApplication  # noqa: E402


def _settle(root: tk.Tk) -> None:
    for _ in range(3):
        root.update_idletasks()
        root.update()


def _see(name: str, widget: tk.Misc) -> None:
    SHOWN[name] = collect_texts(widget)


def _step(name: str, action) -> None:
    """Run one step; a failure is noted and the audit goes on."""
    try:
        action()
    except Exception as error:  # noqa: BLE001
        NOTES.append(f"{name}: {type(error).__name__}: {error}")
        NOTES.append(traceback.format_exc(limit=3).replace("\n", " | ")[:400])


def _new_tops(root: tk.Tk, known: set) -> list[tk.Toplevel]:
    return [w for w in root.winfo_children() if isinstance(w, tk.Toplevel) and w not in known]


def _trees(widget: tk.Misc) -> list[tk.Misc]:
    found = []
    for child in widget.winfo_children():
        try:
            if child.winfo_class() == "Treeview":
                found.append(child)
        except tk.TclError:
            pass
        found.extend(_trees(child))
    return found


def _see_with_rows(name: str, widget: tk.Misc, root: tk.Tk, *, limit: int = 14) -> None:
    """Read a window, then select some of the rows of each list in turn: the detail pane of a record shows other texts."""
    _see(name, widget)
    for tree in _trees(widget):
        rows = tree.get_children("")
        step = max(1, len(rows) // limit)
        for row in rows[::step][:limit]:
            try:
                tree.selection_set(row)
                tree.event_generate("<<TreeviewSelect>>")
                _settle(root)
            except tk.TclError:
                continue
            SHOWN[name].extend(item for item in collect_texts(widget) if not item.is_data)


def _calculate_buttons(widget: tk.Misc) -> list[tk.Misc]:
    found = []
    for child in widget.winfo_children():
        try:
            if child.winfo_class() == "TButton" and str(child.cget("text")).strip().casefold().endswith("hesapla"):
                found.append(child)
        except tk.TclError:
            pass
        found.extend(_calculate_buttons(child))
    return found


def run(app: YSHApplication) -> None:
    window, root = app._main_window, app._root
    handler = root.report_callback_exception

    def remember_error(exception_type: type, value: BaseException, trace: object) -> None:
        tail = "".join(traceback.format_exception(exception_type, value, trace)).strip().splitlines()[-4:]
        ERRORS.append("  " + " | ".join(line.strip() for line in tail)[:420])
        handler(exception_type, value, trace)

    root.report_callback_exception = remember_error
    root.deiconify()
    root.after(SECONDS * 1000, lambda: (write_report("zaman asimi"), os._exit(3)))

    def reset() -> None:
        window._active_project = None
        window._project_persistence_service.close()
        window._clear_all_pages()
        _settle(root)

    def project(family: str, name: str) -> None:
        reset()
        if not window._create_project(name, "", "", family):
            raise RuntimeError(f"{family} projesi olusturulamadi")
        window._show_family(family)
        _settle(root)

    _step("baslangic", lambda: (_settle(root), _see("baslangic", root)))
    _step("ornek proje", lambda: (window._open_example_project(), _settle(root), _see("ornek-proje", root)))

    def dialogs() -> None:
        def modal_closer(name: str, known: set) -> None:
            for top in _new_tops(root, known):
                _see_with_rows(name, top, root)
                top.destroy()

        def dialog(name: str, opener, *, modal: bool = False) -> None:
            known = set(root.winfo_children())
            if modal:
                root.after(900, lambda: modal_closer(name, known))
            opener()
            _settle(root)
            for top in _new_tops(root, known):
                _see_with_rows(name, top, root)
                top.destroy()

        _step("proje ayarlari", lambda: dialog("proje-ayarlari", window._open_system_context))
        _step("gecmis", lambda: dialog("gecmis", window._open_calculation_history))
        _step("hakkinda", lambda: window._show_about())
        _step("yeni proje", lambda: dialog("yeni-proje", window._open_new_project, modal=True))
        for label, opener in (("malzemeler", window._open_material_library), ("akiskanlar", window._open_fluid_library),
                              ("standartlar", window._open_pipe_size_library), ("sabitler", window._open_constants_library),
                              ("korozyon", window._open_corrosion_allowance_circuit_library)):
            _step(label, lambda label=label, opener=opener: dialog(label, opener))

        def libraries() -> None:
            from services.library_catalog import CATEGORIES

            window._open_engineering_library(CATEGORIES[0].code)
            _settle(root)
            library = window._library_window
            for category in CATEGORIES:
                _step("kutuphane " + category.code, lambda c=category.code: (library.show_category(c), _settle(root),
                                                                               _see_with_rows("kutuphane-" + c, library, root)))
            library.destroy()

        _step("kutuphane kategorileri", libraries)

    _step("pencereler", dialogs)

    for family, name in (("fuel", "Denetim yakit"), ("fire", "Denetim yangin"), ("seawater", "Denetim deniz suyu")):
        _step(family, lambda family=family, name=name: (project(family, name), _see(f"{family}-bos", root)))

        def press_all(family: str = family) -> None:
            for button in _calculate_buttons(root):
                try:
                    button.invoke()
                except tk.TclError:
                    pass
            _settle(root)
            _see(f"{family}-hesapla-bos", root)

        _step(family + " hesapla", press_all)

    os._exit(write_report())


_original_mainloop = tk.Tk.mainloop
_APP: list[YSHApplication] = []


def _patched_mainloop(self: tk.Tk, *args: object, **kwargs: object) -> None:
    def start() -> None:
        try:
            run(_APP[0])
        except SystemExit:
            raise
        except Exception:
            write_report(traceback.format_exc())
            os._exit(3)

    self.after(1500, start)
    return _original_mainloop(self, *args, **kwargs)


tk.Tk.mainloop = _patched_mainloop  # type: ignore[assignment]
application = YSHApplication()
_APP.append(application)
application.run()
sys.exit(0)
