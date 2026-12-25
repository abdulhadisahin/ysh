"""Check the Word reports of the real program: the numbers are the numbers on the screen, and the text is Turkish.

It runs the real program on a temporary data folder (your real projects and settings are NOT touched), builds the calculated
example project and one project each for fuel, seawater and fire whose inputs are all filled, presses every "Hesapla", and then
presses the real Word buttons of every tab (and "Tüm Hesaplar (Word)") with the save dialog answered by a file in the output
folder, so the real export code runs and no Windows dialog opens. Every file written is opened again and checked:

  F  the file exists, opens as a Word document and names the project
  T  every paragraph and table cell is Turkish: no English words, no raw message keys, no open {placeholders}, no None / nan
  N  every number of the report's results, and G every number of its inputs, is shown on the screen of that tab
     (to the number of decimals the screen shows)
  B  the combined report holds the numbers of the single reports

Usage (from the repository root, with the project's venv; do not touch the mouse, about two minutes):
    python YSH\\tools\\word_denetimi.py [cikti_klasoru]

Writes word_raporu.txt and the Word files (cikti_klasoru\\word) to the output folder. Exit code 0 = nothing to fix, 1 = something to
fix, 3 = the audit did not finish.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))

from tools.pencere_ortak import fill_generic, install_guards, page_roots, press_calculate, settle, walk  # noqa: E402

SECONDS = 420
SECTIONS = (  # key, heading
    ("dosya", "F. WORD DOSYASI: ACILMADI / BOS / PROJE ADI YOK / HIC DOSYA YAZILMADI"),
    ("turkce", "T. WORD METNINDE TURKCE OLMAYAN SOZ, ACIK ANAHTAR YA DA YER TUTUCU"),
    ("sayi", "N. RAPORUN SONUC SAYISI, O SEKMENIN EKRANINDA YOK"),
    ("girdi", "G. RAPORUN GIRDI SAYISI, O SEKMENIN EKRANINDA YOK"),
    ("birlesik", "B. BIRLESIK RAPORDA, TEK RAPORUN SAYISI YOK"),
)

# ---------------------------------------------------------------------------------------------- pure helpers (no Tk)

SUPERSCRIPT_DIGITS = str.maketrans("⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹", "-+0123456789")
SCREEN_NUMBER = re.compile(r"(?<![\w.,])[-+]?\d[\d.]*(?:,\d+)?(?:[eE][+-]?\d+| × 10[⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+)?")
GROUPED = re.compile(r"^[-+]?\d{1,3}(?:\.\d{3})+$")
SUSPECT = re.compile(r"\b(?:None|nan|NaN|inf|Traceback)\b|object at 0x|\{[a-zA-Z_][a-zA-Z0-9_]*\}")


def screen_numbers(texts: list[str]) -> list[tuple[float, int]]:
    """Every number a screen shows as (value, decimals shown). A Turkish text writes 1.013,25 (grouped) and 0,015 (comma decimal);
    a lone 1.013 can be either, so both readings are kept."""
    found: list[tuple[float, int]] = []
    for text in texts:
        for token in SCREEN_NUMBER.findall(text):
            mantissa, exponent, written = re.fullmatch(
                r"(.*?)(?:[eE]([+-]?\d+)| × 10([⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+))?", token.rstrip(".")).groups()
            if written:  # 7,09 × 10⁻⁵
                exponent = written.translate(SUPERSCRIPT_DIGITS)
            power = int(exponent) if exponent else 0
            try:
                if "," in mantissa:
                    whole, _, fraction = mantissa.partition(",")
                    readings = [(float(whole.replace(".", "") + "." + fraction), len(fraction))]
                elif "." in mantissa:
                    readings = [(float(mantissa), len(mantissa.rsplit(".", 1)[1]))]
                    if GROUPED.match(mantissa):
                        readings.append((float(mantissa.replace(".", "")), 0))
                else:
                    readings = [(float(mantissa), 0)]
            except ValueError:
                continue
            found.extend((value * 10.0 ** power, max(0, decimals - power)) for value, decimals in readings)
    return found


def is_shown(value: float, shown: list[tuple[float, int]]) -> bool:
    """Is the number on the screen, rounded the way the screen rounds it (to the decimals it shows)?"""
    for number, decimals in shown:
        if abs(number - value) <= 0.5 * 10.0 ** -decimals * (1 + 1e-9) + abs(value) * 1e-12:
            return True
    return False


def docx_texts(path: Path) -> list[str]:
    """Every paragraph, table cell, header and footer of a Word file, each once, in reading order."""
    from docx import Document

    document = Document(str(path))
    found: list[str] = []

    def take(text: str) -> None:
        text = text.strip()
        if text and text not in found:
            found.append(text)

    for section in document.sections:
        for part in (section.header, section.footer, section.first_page_header, section.first_page_footer):
            for paragraph in part.paragraphs:
                take(paragraph.text)
    for paragraph in document.paragraphs:
        take(paragraph.text)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                take(cell.text)
    return found


def turkish_findings(texts: list[str]) -> list[str]:
    """Texts that do not belong in a Turkish report, each with what is wrong."""
    from tools.turkce_siniflandirma import judge

    problems: list[str] = []
    for text in texts:
        verdict = judge(text)
        reasons = []
        if verdict.english:
            reasons.append("Ingilizce: " + ", ".join(verdict.english))
        if verdict.shown_key:
            reasons.append("anahtar: " + verdict.shown_key)
        if verdict.open_placeholder:
            reasons.append("yer tutucu: " + verdict.open_placeholder)
        suspect = SUSPECT.search(text)
        if suspect:
            reasons.append("sorunlu: " + suspect.group(0))
        if reasons:
            problems.append(f"{'; '.join(reasons)}  <-  {text[:110]!r}")
    return problems


def numeric_fields(fields) -> list[tuple[str, float, str]]:
    """(label, value, unit) of every report field that holds a number (a yes / no is not one)."""
    found = []
    for field in fields:
        if field is None or isinstance(field.value, bool) or not isinstance(field.value, (int, float)):
            continue
        found.append((str(field.label), float(field.value), str(field.unit)))
    return found


# The formulas and the report work in Pa; the pages take pressures in the unit the user picks (default bar), so a pressure may stand on the
# screen as value/1e5 (bar) or value/1e3 (kPa). The calculation assumptions (g and the head-loss coefficients Cl and Cf) are not asked for on
# the pages: their screen is the Hesap Kabulleri window, so a number of those inputs counts as shown when that window shows it.
PRESSURE_FACTORS = (1.0, 1e-3, 1e-5)
ASSUMPTION_LABELS = ("Yük kaybı katsayısı", "Head-loss coefficient")


def shown_in_some_unit(value: float, unit: str, shown: list[tuple[float, int]]) -> bool:
    factors = PRESSURE_FACTORS if unit.strip() == "Pa" else (1.0,)
    return any(is_shown(value * factor, shown) for factor in factors)


def is_assumption_field(label: str, unit: str) -> bool:
    """g (m/s²) and the two head-loss coefficients: the inputs whose screen is the assumptions window, not the page."""
    return unit.strip() == "m/s²" or any(name in label for name in ASSUMPTION_LABELS)


def missing_on_screen(fields, shown: list[tuple[float, int]], assumptions_shown: list[tuple[float, int]] | None = None) -> list[str]:
    """Numbers of the fields that the page (and, for the assumptions, the Hesap Kabulleri window) does not show."""
    missing = []
    for label, value, unit in numeric_fields(fields):
        if shown_in_some_unit(value, unit, shown):
            continue
        if assumptions_shown is not None and is_assumption_field(label, unit) and is_shown(value, assumptions_shown):
            continue
        missing.append(f"{label} = {value:.10g} {unit}".strip())
    return missing


# ---------------------------------------------------------------------------------------------- orchestrator

def orchestrate(out: Path) -> int:
    out.mkdir(parents=True, exist_ok=True)
    data = Path(tempfile.mkdtemp(prefix="ysh_word_"))
    command = [sys.executable, str(Path(__file__).resolve()), "--asama", "calis", "--veri", str(data), "--cikti", str(out)]
    print("word denetimi: calisiyor ...", flush=True)
    failed: list[str] = []
    result: dict = {}
    try:
        completed = subprocess.run(command, timeout=SECONDS + 60, capture_output=True, text=True, encoding="utf-8", errors="replace")
        file = out / "calis.json"
        if file.exists():
            result = json.loads(file.read_text(encoding="utf-8"))
        if completed.returncode not in (0, 1) or not result:
            failed.append(f"cikis kodu {completed.returncode}\n{(completed.stderr or '')[-1500:]}")
    except subprocess.TimeoutExpired:
        failed.append("zaman asimi")
    return write_report(out, result, failed)


def write_report(out: Path, result: dict, failed: list[str]) -> int:
    findings = {key: list(result.get("findings", {}).get(key, [])) for key, _ in SECTIONS}
    logs, dialogs = result.get("logs", []), result.get("dialogs", [])
    boxes = result.get("boxes", [])
    lines = ["WORD RAPOR DENETIMI", *(f"  {line}" for line in result.get("info", [])), ""]
    for key, heading in SECTIONS:
        lines += [f"{heading}: {len(findings[key])}", *(f"  {line}" for line in findings[key][:80])]
        if len(findings[key]) > 80:
            lines.append(f"  ... ve {len(findings[key]) - 80} satir daha")
        lines.append("")
    errors = result.get("errors", [])
    lines += [f"H. YAKALANMAYAN HATALAR: {len(errors)}", *(f"  {e}" for e in errors[:20]), ""]
    lines += [f"L. PROGRAMIN GUNLUGUNE YAZDIGI HATALAR: {len(logs)}", *(f"  {text}" for text in logs[:20]), ""]
    lines += [f"W. ACILAN DOSYA PENCERELERI (kaydetme istekleri bir dosyayla yanitlandi, digerleri iptal): {len(dialogs)}"]
    lines += [f"  {text}" for text in dialogs[:40]]
    lines += ["", f"M. ACILAN MESAJ KUTULARI (bilgi): {len(boxes)}", *(f"  {box}" for box in boxes[:40])]
    notes = result.get("notes", [])
    lines += ["", f"E. YAPILAMAYAN ADIMLAR: {len(notes)}", *(f"  {n}" for n in notes[:40])]
    if failed:
        lines += ["", "DENETIM TAMAMLANAMADI:", *failed]
    (out / "word_raporu.txt").write_text("\n".join(lines), encoding="utf-8")
    problems = sum(len(v) for v in findings.values()) + len(errors) + len(logs)
    summary = "   ".join(f"{key}: {len(findings[key])}" for key, _ in SECTIONS)
    print(f"{summary}   H: {len(errors)}   L: {len(logs)}   (yapilamayan adim: {len(notes)})", flush=True)
    print(f"Rapor: {out / 'word_raporu.txt'}", flush=True)
    if failed:
        return 3
    return 1 if problems else 0


# ---------------------------------------------------------------------------------------------- the program

def run_phase(data: str, out: Path) -> None:
    os.environ["LOCALAPPDATA"] = data
    import tkinter as tk

    from reporting.models import adapt_snapshot
    from reporting.word_presentation import ReportLanguage
    from tools.turkce_siniflandirma import collect_texts

    state: dict[str, object] = {"findings": {key: [] for key, _ in SECTIONS}, "info": [], "notes": [], "errors": [],
                                "boxes": [], "dialogs": [], "logs": []}
    word_dir = out / "word"
    word_dir.mkdir(parents=True, exist_ok=True)
    current: dict[str, str] = {"label": "x", "name": ""}
    running: dict[str, object] = {}  # "app": the application the scenario drives
    counter = [0]

    def save_json(code: int) -> None:
        out.mkdir(parents=True, exist_ok=True)
        (out / "calis.json").write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        os._exit(code)

    def save_path(kwargs: dict[str, object]) -> str:
        counter[0] += 1
        safe = re.sub(r"[^A-Za-z0-9_-]+", "_", str(current["label"]))
        return str(word_dir / f"{counter[0]:02d}_{safe}.docx")

    install_guards(state, save_path=save_path)

    from YSH.app import YSHApplication

    def step(name: str, action) -> object:
        try:
            return action()
        except Exception as error:  # noqa: BLE001
            state["notes"].append(f"{name}: {type(error).__name__}: {error}")  # type: ignore[union-attr]
            state["notes"].append(traceback.format_exc(limit=4).replace("\n", " | ")[:500])  # type: ignore[union-attr]
            return None

    def add(key: str, project: str, lines: list[str]) -> None:
        state["findings"][key].extend(f"[{project}] {line}" for line in lines)  # type: ignore[index]

    def info(text: str) -> None:
        state["info"].append(text)  # type: ignore[union-attr]

    def screen_texts(widget) -> list[str]:
        texts = [item.text for item in collect_texts(widget)]
        for child in walk(widget):
            try:
                if child.winfo_class() in ("TEntry", "Entry", "TSpinbox", "Spinbox", "TCombobox"):
                    texts.append(str(child.get()))
            except Exception:  # noqa: BLE001
                continue
        return texts

    def new_files() -> list[Path]:
        return sorted(word_dir.glob("*.docx"))

    def export(label: str, action) -> Path | None:
        """Run the real Word action (a button) and return the file it wrote, if any."""
        before = set(new_files())
        current["label"] = label
        action()
        after = [path for path in new_files() if path not in before]
        return after[0] if after else None

    def check_file(project: str, label: str, path: Path | None, report=None) -> list[str]:
        """F and T checks of one written file; returns its texts."""
        if path is None:
            add("dosya", project, [f"{label}: Word dugmesi basildi ama dosya yazilmadi"])
            return []
        try:
            texts = docx_texts(path)
        except Exception as error:  # noqa: BLE001
            add("dosya", project, [f"{label}: {path.name} Word belgesi olarak acilamadi ({type(error).__name__})"])
            return []
        if not texts:
            add("dosya", project, [f"{label}: {path.name} bos"])
        joined = "\n".join(texts)
        name = getattr(report, "project_name", None) or current.get("name")
        if name and name not in joined:
            add("dosya", project, [f"{label}: proje adi ({name!r}) Word metninde yok"])
        add("turkce", project, [f"{label}: {line}" for line in turkish_findings(texts)])
        return texts

    def assumption_numbers() -> list[tuple[float, int]]:
        """What the Hesap Kabulleri window of the open project shows: opened like a person would, read, and closed again."""
        app = running["app"]
        window = app._main_window
        window._open_assumptions()
        settle(app._root)
        dialog = window._assumptions_dialog
        if dialog is None:
            return []
        try:
            return screen_numbers(screen_texts(dialog.window))
        finally:
            dialog.cancel()
            settle(app._root)

    def check_numbers(project: str, label: str, report, screen: list[str], texts: list[str]) -> None:
        shown = screen_numbers(screen)
        window_shown = step("hesap kabulleri penceresi", assumption_numbers) or []
        add("sayi", project, [f"{label}: {line}" for line in missing_on_screen((*report.results, report.primary_result), shown, window_shown)])
        add("girdi", project, [f"{label}: {line}" for line in missing_on_screen(report.inputs, shown, window_shown)])
        language = ReportLanguage(report.language)
        joined = "\n".join(texts)
        for field in (*report.results, report.primary_result):
            if field is not None and not isinstance(field.value, bool) and isinstance(field.value, (int, float)):
                if language.number(field.value) not in joined:
                    add("dosya", project, [f"{label}: sonuc '{field.label}' ({language.number(field.value)}) Word metninde yok"])

    def scenario(app: YSHApplication) -> None:
        running["app"] = app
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

        def reset() -> None:
            window._active_project = None
            persistence.close()
            window._clear_all_pages()
            settle(root)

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
            info(f"{name}: {combos} secim, {entries} kutu, {ticks} isaret dolduruldu")

        def fuel_tabs(project: str) -> dict[str, list[str]]:
            """Export every tab's report; returns each exported report's texts, by label."""
            written: dict[str, list[str]] = {}
            for module, page in window._pages.items():
                if page not in page_roots(window):
                    continue
                snapshot = getattr(page, "_word_snapshot", None)
                button = getattr(page, "_word_button", None)
                if snapshot is None or button is None or str(button.cget("state")) == "disabled":
                    info(f"{project}: {module}: Word dugmesi kapali (bu sekmede guncel hesap yok)")
                    continue
                report = adapt_snapshot(snapshot, "tr")
                label = f"{project}-{module}"
                path = export(label, button.invoke)
                texts = check_file(project, label, path, report)
                if texts:
                    check_numbers(project, label, report, screen_texts(page), texts)
                    written[label] = texts
                    info(f"{project}: {module}: Word yazildi ({len(texts)} metin, {len(report.results)} sonuc, {len(report.inputs)} girdi)")
            return written

        def combined(project: str, singles: dict[str, list[str]]) -> None:
            label = f"{project}-birlesik"
            path = export(label, window._export_combined_word)
            texts = check_file(project, label, path)
            if not texts:
                return
            joined = "\n".join(texts)
            language = ReportLanguage("tr")
            for module, page in window._pages.items():
                snapshot = getattr(page, "_word_snapshot", None)
                if snapshot is None or page not in page_roots(window):
                    continue
                report = adapt_snapshot(snapshot, "tr")
                missing = [f"{field.label} = {language.number(field.value)}" for field in (*report.results, report.primary_result)
                           if field is not None and isinstance(field.value, (int, float)) and not isinstance(field.value, bool)
                           and language.number(field.value) not in joined]
                add("birlesik", project, [f"{module}: {line}" for line in missing])
            info(f"{project}: birlesik rapor yazildi ({len(texts)} metin)")

        def fire_tabs(project: str) -> None:
            workspace = window._fire_workspace
            for kind, view in tuple(workspace.views.created.items()):
                snapshot = view.model.snapshots[kind]
                if snapshot is None or view.model.results[kind] is None:
                    info(f"{project}: yangin {kind}: guncel hesap yok")
                    continue
                report = adapt_snapshot(snapshot, "tr")
                label = f"{project}-{kind}"
                path = export(label, view.word)
                texts = check_file(project, label, path, report)
                if texts:
                    check_numbers(project, label, report, screen_texts(view), texts)
                    info(f"{project}: yangin {kind}: Word yazildi ({len(texts)} metin, {len(report.results)} sonuc, {len(report.inputs)} girdi)")

        for name, family, maker in (("Ornek proje", "fuel", make_example),
                                    ("Denetim yakit", "fuel", lambda: make_generic("fuel", "Denetim yakit")),
                                    ("Denetim deniz suyu", "seawater", lambda: make_generic("seawater", "Denetim deniz suyu")),
                                    ("Denetim yangin", "fire", lambda: make_generic("fire", "Denetim yangin"))):
            def cycle(name=name, family=family, maker=maker) -> None:
                maker()
                project = window._active_project
                if project is None:
                    raise RuntimeError("etkin proje yok")
                label = project.display_name
                current["name"] = project.name
                info(f"{label}: {press_calculate(window)} Hesapla dugmesine basildi")
                settle(root)
                if family == "fire":
                    fire_tabs(label)
                else:
                    singles = fuel_tabs(label)
                    combined(label, singles)

            step(f"proje {name}", cycle)
        if not new_files():
            add("dosya", "genel", ["hic Word dosyasi yazilmadi"])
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
    parser.add_argument("cikti", nargs="?", default="word_denetimi")
    parser.add_argument("--asama", choices=("calis",))
    parser.add_argument("--veri")
    parser.add_argument("--cikti", dest="cikti_flag")
    args = parser.parse_args()
    if args.asama:
        run_phase(args.veri, Path(args.cikti_flag or args.cikti).resolve())
        return 0
    return orchestrate(Path(args.cikti).resolve())


if __name__ == "__main__":
    sys.exit(main())
