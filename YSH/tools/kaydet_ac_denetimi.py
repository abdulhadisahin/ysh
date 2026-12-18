"""Check that saving and opening a project loses and changes nothing.

It runs the real program twice on a temporary data folder (your real projects and settings are NOT touched):

  1. "yaz": builds the calculated example project and one project each for fuel, seawater and fire whose every input box,
     list and tick box is filled with a value of its own, presses every "Hesapla", saves, closes, opens the project again in
     the same session and compares what the pages show and what they would save with what was saved; presses every "Hesapla"
     again and compares the results; saves again and compares the two saved files.
  2. "oku": starts the program again (a new process, so nothing is left in memory), opens the same projects and compares the
     inputs, the saved state and the results of every "Hesapla" with what was written in step 1.

Usage (from the repository root, with the project's venv; do not touch the mouse, about two minutes):
    python YSH\\tools\\kaydet_ac_denetimi.py [cikti_klasoru]

Writes kaydet_ac_raporu.txt to the output folder. Exit code 0 = nothing to fix, 1 = something to fix, 3 = the audit did not finish.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
import tempfile
import traceback
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))

from tools.kaydet_ac_karsilastirma import diff, diff_texts, normalize  # noqa: E402

SECONDS = 420


def is_calculate_button(text: str) -> bool:
    """A button that ends in the verb: Hesapla, Çapı Hesapla, ENPY Hesapla. 'Tüm Hesaplar (Word)' is not one (it opens a save dialog)."""
    return text.strip().casefold().endswith("hesapla")


INPUT_CLASSES = ("TEntry", "Entry", "TSpinbox", "Spinbox")
SECTIONS = (  # key, heading
    ("girdi", "A. GIRDILER KAYDET -> KAPAT -> AC SONRASINDA DEGISTI (ayni oturum)"),
    ("kayit", "A2. KAYDEDILEN DOSYA ILE KAYIT ANINDAKI CANLI DURUM FARKLI"),
    ("durum", "A3. ACILAN SAYFALARIN KAYDETTIGI DURUM, KAYITLI DOSYADAN FARKLI"),
    ("sonuc", "B. YENIDEN HESAPLA SONUCLARI KAYIT ONCESINDEN FARKLI (ayni oturum)"),
    ("tekrar", "C. IKINCI KAYIT, ILKINDEN FARKLI"),
    ("surec_girdi", "D1. YENI SUREC: GIRDILER FARKLI"),
    ("surec_durum", "D2. YENI SUREC: KAYDEDILEN DURUM FARKLI"),
    ("surec_sonuc", "D3. YENI SUREC: HESAPLA SONUCLARI FARKLI"),
)


# ---------------------------------------------------------------------------------------------- orchestrator

def orchestrate(out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    data = Path(tempfile.mkdtemp(prefix="ysh_kaydet_ac_"))
    results: dict[str, dict] = {}
    failed: list[str] = []
    for phase in ("yaz", "oku"):
        command = [sys.executable, str(Path(__file__).resolve()), "--asama", phase, "--veri", str(data), "--cikti", str(out)]
        print(f"{phase}: calisiyor ...", flush=True)
        try:
            completed = subprocess.run(command, timeout=SECONDS + 60, capture_output=True, text=True, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            failed.append(f"{phase}: zaman asimi")
            break
        file = out / f"{phase}.json"
        if file.exists():
            results[phase] = json.loads(file.read_text(encoding="utf-8"))
        if completed.returncode not in (0, 1) or phase not in results:
            failed.append(f"{phase}: cikis kodu {completed.returncode}\n{(completed.stderr or '')[-1500:]}")
            break
    return write_report(out, results, failed)


def write_report(out: Path, results: dict[str, dict], failed: list[str]) -> int:
    findings: dict[str, list[str]] = {key: [] for key, _ in SECTIONS}
    info, notes, errors, logs, dialogs, boxes = [], [], [], [], [], Counter()
    for phase in ("yaz", "oku"):
        data = results.get(phase, {})
        logs += [f"[{phase}] {text}" for text in data.get("logs", [])]
        dialogs += [f"[{phase}] {text}" for text in data.get("dialogs", [])]
        boxes.update(f"[{phase}] {text}" for text in data.get("boxes", []))
        for key, lines in data.get("findings", {}).items():
            findings.setdefault(key, []).extend(lines)
        info += data.get("info", [])
        notes += [f"[{phase}] {note}" for note in data.get("notes", [])]
        errors += [f"[{phase}] {error}" for error in data.get("errors", [])]
    lines = ["KAYDET / AC DENETIMI", *(f"  {line}" for line in info), ""]
    for key, heading in SECTIONS:
        lines += [f"{heading}: {len(findings[key])}", *(f"  {line}" for line in findings[key][:60])]
        if len(findings[key]) > 60:
            lines.append(f"  ... ve {len(findings[key]) - 60} satir daha")
        lines.append("")
    lines += [f"H. YAKALANMAYAN HATALAR (program 'Beklenmeyen hata' penceresi gosterirdi): {len(errors)}", *(f"  {e}" for e in errors[:20]), ""]
    lines += [f"L. PROGRAMIN GUNLUGUNE YAZDIGI HATALAR (hesap/kayit sirasinda sessizce yutulan): {len(logs)}", *(f"  {text}" for text in logs[:20]), ""]
    lines += [f"W. ACILMAK ISTENEN DOSYA PENCERELERI (hepsi 'iptal' ile kapatildi, bilgi): {len(dialogs)}", *(f"  {text}" for text in dialogs[:10]), ""]
    lines += [f"M. ACILAN MESAJ KUTULARI (ayni metin bir kez, kac kez acildigiyla; bilgi): {sum(boxes.values())}"]
    lines += [f"  {count}x {box}" for box, count in boxes.most_common(30)]
    lines += ["", f"E. YAPILAMAYAN ADIMLAR: {len(notes)}", *(f"  {n}" for n in notes[:40])]
    if failed:
        lines += ["", "DENETIM TAMAMLANAMADI:", *failed]
    (out / "kaydet_ac_raporu.txt").write_text("\n".join(lines), encoding="utf-8")
    problems = sum(len(v) for v in findings.values()) + len(errors) + len(logs)
    summary = "   ".join(f"{key}: {len(findings[key])}" for key, _ in SECTIONS)
    print(f"{summary}   H: {len(errors)}   L: {len(logs)}   W: {len(dialogs)}   (yapilamayan adim: {len(notes)})", flush=True)
    print(f"Rapor: {out / 'kaydet_ac_raporu.txt'}", flush=True)
    if failed:
        return 3
    return 1 if problems else 0


# ---------------------------------------------------------------------------------------------- one phase of the program

def run_phase(phase: str, data: str, out: Path) -> None:
    os.environ["LOCALAPPDATA"] = data
    import tkinter as tk
    from tkinter import messagebox

    from services.engineering_warning_center import FAMILY_MODULES
    from tools.turkce_siniflandirma import collect_texts

    state: dict[str, object] = {"findings": {key: [] for key, _ in SECTIONS}, "info": [], "notes": [], "errors": [], "boxes": [], "dialogs": [], "logs": []}
    boxes: list[str] = state["boxes"]  # type: ignore[assignment]

    def save_json(code: int) -> None:
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{phase}.json").write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        os._exit(code)

    def note_box(*args: object, **kwargs: object) -> None:
        title = args[0] if args else kwargs.get("title")
        message = args[1] if len(args) > 1 else kwargs.get("message")
        boxes.append(f"{title}: {str(message)[:160]}".replace("\n", " "))

    for name in ("showinfo", "showwarning", "showerror"):
        setattr(messagebox, name, lambda *a, **k: (note_box(*a, **k), "ok")[1])
    for name in ("askyesno", "askyesnocancel", "askokcancel", "askretrycancel", "askquestion"):
        setattr(messagebox, name, lambda *a, **k: (note_box(*a, **k), True)[1])

    # A real Windows file dialog would wait for a person: every one is answered "cancelled" at once and only noted.
    from tkinter import filedialog

    def note_dialog(name: str, **kwargs: object) -> str:
        state["dialogs"].append(f"{name}: {kwargs.get('title')}")  # type: ignore[union-attr]
        return ""

    for name in ("asksaveasfilename", "askopenfilename", "askdirectory", "asksaveasfile", "askopenfile"):
        setattr(filedialog, name, lambda *a, _name=name, **k: note_dialog(_name, **k))
    filedialog.askopenfilenames = lambda *a, **k: (note_dialog("askopenfilenames", **k), ())[1]  # type: ignore[assignment]

    class RememberErrors(logging.Handler):
        """The program logs why a step failed (for example a history record); the audit report must carry the reason."""
        def emit(self, record: logging.LogRecord) -> None:
            if record.levelno < logging.ERROR:
                return
            tail = ""
            if record.exc_info and record.exc_info[1] is not None:
                lines = "".join(traceback.format_exception(*record.exc_info)).strip().splitlines()
                tail = " | " + " | ".join(line.strip() for line in lines[-5:])
            text = f"{record.name}: {record.getMessage()}{tail}"[:700]
            if text not in state["logs"]:  # type: ignore[operator]
                state["logs"].append(text)  # type: ignore[union-attr]

    logging.getLogger().addHandler(RememberErrors())

    from YSH.app import YSHApplication

    def settle(root: tk.Tk) -> None:
        for _ in range(4):
            root.update_idletasks()
            root.update()

    def walk(widget: tk.Misc):
        yield widget
        try:
            children = widget.winfo_children()
        except tk.TclError:
            return
        for child in children:
            yield from walk(child)

    def page_roots(window) -> list[tk.Misc]:
        """The pages a person can reach in the open project: the calculation tabs for fuel and seawater, the fire page for fire.
        The other family's pages exist in the window but are hidden (a fuel page cannot calculate in a fire project: its report
        family does not match), and the fire page exists in a new process only because the program reopens the last project."""
        family = window._project_persistence_service.active_system_family
        if family == "fire":
            fire = getattr(window, "_fire_workspace", None)
            return [fire] if fire is not None else []
        return [page for module, page in getattr(window, "_pages", {}).items() if family is None or module in FAMILY_MODULES[family]]

    def in_search_box(widget: tk.Misc) -> bool:
        """A table's search / filter box is a view setting, not project data: it is never saved and must not be typed into."""
        return "!tabletoolbar" in str(widget)

    def project_state(window) -> dict[str, object]:
        """What the pages would save, without the fire page's namespace for a fuel or seawater project (a page that exists only
        because of the process's history, see page_roots)."""
        state = window._export_all_page_states()
        if window._project_persistence_service.active_system_family != "fire":
            state = {key: value for key, value in state.items() if key != "fire_workspace"}
        return normalize(state)

    def read_inputs(window) -> dict[str, object]:
        """Every input box, drop-down, tick box and list row of the calculation pages, by widget path."""
        values: dict[str, object] = {}
        for page in page_roots(window):
            for widget in walk(page):
                try:
                    cls = widget.winfo_class()
                    if in_search_box(widget):
                        continue
                    if cls in INPUT_CLASSES or cls == "TCombobox":
                        values[f"{widget}|{cls}"] = widget.get()
                    elif cls in ("TCheckbutton", "Checkbutton", "TRadiobutton", "Radiobutton"):
                        values[f"{widget}|{cls}"] = "secili" if widget.instate(["selected"]) else "degil"
                    elif cls in ("Treeview", "TTreeview"):
                        values[f"{widget}|{cls}"] = [list(map(str, widget.item(row, "values"))) for row in widget.get_children("")]
                    elif cls == "Text":
                        values[f"{widget}|{cls}"] = widget.get("1.0", "end").strip()
                except Exception:  # noqa: BLE001  (one odd widget never stops the audit)
                    continue
        return values

    def read_results(window) -> list[tuple[str, str]]:
        found: list[tuple[str, str]] = []
        for page in page_roots(window):
            found += [(item.kind, item.text) for item in collect_texts(page)]
        return found

    def press_calculate(window) -> int:
        pressed = 0
        for page in page_roots(window):
            for widget in walk(page):
                try:
                    if widget.winfo_class() == "TButton" and is_calculate_button(str(widget.cget("text"))):
                        widget.invoke()
                        pressed += 1
                except Exception:  # noqa: BLE001
                    continue
        return pressed

    def set_entry(widget: tk.Misc, value: str) -> None:
        variable = str(widget.cget("textvariable"))
        if variable:
            widget.setvar(variable, value)
        else:
            widget.delete(0, "end")
            widget.insert(0, value)

    def fill_generic(window, root: tk.Tk) -> tuple[int, int, int]:
        """Give every free input a value of its own: drop-downs the other choice, tick boxes toggled, empty boxes a number."""
        combos = entries = ticks = 0
        for page in page_roots(window):
            for widget in list(walk(page)):
                try:
                    if widget.winfo_class() == "TCombobox" and str(widget.cget("state")) != "disabled":
                        choices = list(widget.cget("values") or ())
                        if len(choices) > 1:
                            widget.set(choices[1] if widget.get() == choices[0] else choices[0])
                            widget.event_generate("<<ComboboxSelected>>")
                            combos += 1
                            settle(root)
                except Exception:  # noqa: BLE001
                    continue
        for page in page_roots(window):
            for widget in list(walk(page)):
                try:
                    cls = widget.winfo_class()
                    if cls in INPUT_CLASSES and not in_search_box(widget) and str(widget.cget("state")) not in ("disabled", "readonly") and not widget.get().strip():
                        entries += 1
                        set_entry(widget, f"{3 + entries % 17},{entries % 9 + 1}5")
                    elif cls in ("TCheckbutton", "Checkbutton") and str(widget.cget("state")) != "disabled":
                        widget.invoke()
                        ticks += 1
                except Exception:  # noqa: BLE001
                    continue
        settle(root)
        return combos, entries, ticks

    def step(name: str, action) -> object:
        try:
            return action()
        except Exception as error:  # noqa: BLE001
            state["notes"].append(f"{name}: {type(error).__name__}: {error}")  # type: ignore[union-attr]
            state["notes"].append(traceback.format_exc(limit=4).replace("\n", " | ")[:500])  # type: ignore[union-attr]
            return None

    def add(key: str, project: str, lines: list[str]) -> None:
        state["findings"][key].extend(f"[{project}] {line}" for line in lines)  # type: ignore[index]

    def scenario(app: YSHApplication) -> None:
        window, root = app._main_window, app._root
        persistence = window._project_persistence_service
        handler = root.report_callback_exception

        def remember(exception_type, value, trace) -> None:
            tail = "".join(traceback.format_exception(exception_type, value, trace)).strip().splitlines()[-4:]
            state["errors"].append(" | ".join(line.strip() for line in tail)[:420])  # type: ignore[union-attr]
            handler(exception_type, value, trace)

        root.report_callback_exception = remember
        root.deiconify()
        root.after(SECONDS * 1000, lambda: (state["notes"].append("zaman asimi"), save_json(3)))  # type: ignore[union-attr]
        settle(root)
        expected_file = out / "beklenen.json"

        def reset() -> None:
            window._active_project = None
            persistence.close()
            window._clear_all_pages()
            settle(root)

        def read_state(project_id) -> dict[str, object]:
            state = dict(persistence._states.get(project_id) or {})  # noqa: SLF001
            if persistence.active_system_family != "fire":
                state.pop("fire_workspace", None)
            return normalize(state)

        def explain_stale(label: str, moment: str) -> None:
            """Why a page says 'engineering context changed' right after opening: what the program looked at to decide it."""
            controller = window._engineering_context_controller
            if persistence.active_system_family == "fire":
                return
            for module, page in window._pages.items():
                if module not in FAMILY_MODULES[persistence.active_system_family]:
                    continue
                if not getattr(page, "_engineering_context_stale", False):
                    continue
                links = {name: f"eski={link.stale}/kayip={link.source_missing}" for name, link in controller.links.get(module, {}).items()}
                snapshot = getattr(page, "_word_snapshot", None)
                try:
                    rules = controller.rules_changed(snapshot, module)
                except Exception as error:  # noqa: BLE001
                    rules = f"{type(error).__name__}"
                state["info"].append(  # type: ignore[union-attr]
                    f"{label} ({moment}): {module} 'degisti' diyor; formul adimi var={bool(page._formula_steps())}; "
                    f"kurallar degisti={rules}; hesap kaydi var={snapshot is not None}; baglantilar={links}")

        watch: dict[str, object] = {"on": False, "label": ""}

        def install_stale_watch() -> None:
            """Report which code marks a page 'engineering context changed' while a project is being opened."""
            for page in window._pages.values():
                cls = type(page)
                if cls.__dict__.get("_ysh_watch"):
                    continue

                def hook(self, name, value) -> None:
                    if name == "_engineering_context_stale" and value and watch["on"]:
                        frames = [f"{Path(f.filename).name}:{f.name}:{f.lineno}" for f in traceback.extract_stack(limit=12)[:-1]
                                  if "tkinter" not in f.filename and "kaydet_ac" not in f.filename]
                        module = next((m for m, p in window._pages.items() if p is self), "?")
                        line = f"{watch['label']}: {module} isaretleyen kod: " + " < ".join(reversed(frames[-7:]))
                        if line not in state["info"]:  # type: ignore[operator]
                            state["info"].append(line)  # type: ignore[union-attr]
                    object.__setattr__(self, name, value)

                cls.__setattr__ = hook  # type: ignore[assignment]
                cls._ysh_watch = True  # type: ignore[attr-defined]

        def reopen(project_id) -> None:
            project = persistence.get_project(project_id)
            window._clear_all_pages()
            settle(root)
            install_stale_watch()
            watch.update(on=True, label=f"{project.display_name} (acilirken)")
            try:
                opened = window._activate_project(project, quiet=True)
            finally:
                watch["on"] = False
            if not opened:
                raise RuntimeError("proje acilamadi")
            settle(root)
            explain_stale(project.display_name, "acildiktan sonra")

        if phase == "yaz":
            expected: list[dict[str, object]] = []

            def make_example() -> None:
                reset()
                window._open_example_project()
                settle(root)

            def make_generic(family: str, name: str) -> None:
                reset()
                if not window._create_project(name, "Açıklama: ışığın şiirsel çözümü", "Not: ğüşiöç", family):
                    raise RuntimeError("proje olusturulamadi")
                window._show_family(family)
                settle(root)
                combos, entries, ticks = fill_generic(window, root)
                state["info"].append(f"{name}: {combos} secim, {entries} kutu, {ticks} isaret dolduruldu")  # type: ignore[union-attr]

            for name, family, maker in (("Ornek proje", "fuel", make_example),
                                        ("Denetim yakit", "fuel", lambda: make_generic("fuel", "Denetim yakit")),
                                        ("Denetim deniz suyu", "seawater", lambda: make_generic("seawater", "Denetim deniz suyu")),
                                        ("Denetim yangin", "fire", lambda: make_generic("fire", "Denetim yangin"))):
                def project_cycle(name=name, family=family, maker=maker) -> None:
                    maker()
                    project = window._active_project
                    if project is None:
                        raise RuntimeError("etkin proje yok")
                    label = project.display_name
                    install_stale_watch()
                    watch.update(on=True, label=f"{label} (hesaplarken)")
                    try:
                        pressed = press_calculate(window)
                    finally:
                        watch["on"] = False
                    state["info"].append(f"{label}: {pressed} Hesapla dugmesine basildi")  # type: ignore[union-attr]
                    settle(root)
                    inputs0, results0 = read_inputs(window), read_results(window)
                    live = project_state(window)
                    if not window._save_project():
                        raise RuntimeError("kaydedilemedi")
                    saved = read_state(project.id)
                    state["info"].append(f"{label}: {len(inputs0)} girdi, {len(results0)} yazi okundu, kayit {len(json.dumps(saved))} bayt")  # type: ignore[union-attr]
                    add("kayit", label, diff(live, saved))
                    reopen(project.id)
                    add("girdi", label, diff(inputs0, read_inputs(window)))
                    add("durum", label, diff(saved, project_state(window)))
                    press_calculate(window)
                    settle(root)
                    add("sonuc", label, diff_texts(results0, read_results(window)))
                    window._save_project()
                    add("tekrar", label, diff(saved, read_state(project.id)))
                    expected.append({"label": label, "id": str(project.id), "inputs": inputs0, "results": results0, "saved": saved})

                step(f"proje {name}", project_cycle)
            expected_file.write_text(json.dumps(expected, ensure_ascii=False), encoding="utf-8")
        else:
            from uuid import UUID

            for item in json.loads(expected_file.read_text(encoding="utf-8")):
                def project_cycle(item=item) -> None:
                    label = item["label"]
                    reset()
                    reopen(UUID(item["id"]))
                    add("surec_girdi", label, diff(item["inputs"], read_inputs(window)))
                    add("surec_durum", label, diff(item["saved"], project_state(window)))
                    press_calculate(window)
                    settle(root)
                    add("surec_sonuc", label, diff_texts(item["results"], read_results(window)))

                step(f"proje {item['label']}", project_cycle)
        save_json(0)

    original_mainloop = tk.Tk.mainloop
    holder: list[YSHApplication] = []

    def patched_mainloop(self: tk.Tk, *args: object, **kwargs: object) -> None:
        def start() -> None:
            try:
                scenario(holder[0])
            except SystemExit:
                raise
            except Exception:
                state["notes"].append("denetim cokti: " + traceback.format_exc()[-800:])  # type: ignore[union-attr]
                save_json(3)

        self.after(1500, start)
        return original_mainloop(self, *args, **kwargs)

    tk.Tk.mainloop = patched_mainloop  # type: ignore[assignment]
    application = YSHApplication()
    holder.append(application)
    application.run()
    save_json(0)


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("cikti", nargs="?", default="kaydet_ac_denetimi")
    parser.add_argument("--asama", choices=("yaz", "oku"))
    parser.add_argument("--veri")
    parser.add_argument("--cikti", dest="cikti_flag")
    args = parser.parse_args()
    if args.asama:
        run_phase(args.asama, args.veri, Path(args.cikti_flag or args.cikti).resolve())
        return 0
    return orchestrate(Path(args.cikti).resolve())


if __name__ == "__main__":
    sys.exit(main())
