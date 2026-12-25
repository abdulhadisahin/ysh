"""Put the two projects of the project calculation document into the real program, so they can be tried by hand.

The document (fuel system, F-76, 3 cSt, 316L) has a purifier feed pump and a transfer pump. This tool types the document's
values into the Basma (discharge) and Emme (suction / ENPY) tabs of two new fuel projects, exactly as a person would, presses
Hesapla, reads what the pages show, compares it with the calculation engines (page wiring) and with the numbers printed in
the document, saves the projects and opens them again.

Values: wherever the printed document contradicts itself, the numbers that reproduce the document's own totals are typed
(Basma of the purifier D = 264,65 mm, Emme of the transfer pump 10 T connections). Pipe Design and Transfer Pump tabs are
left empty: the document pages do not show their inputs.

Usage (from the repository root, with the project's venv; do not touch the mouse, about one minute):
    python YSH\\tools\\belge_projeleri.py --veri <klasor>                  test on a COPY of the data folder
        (<klasor>\\YSH\\data\\projects.db and libraries.db must be a copy; the real data is not touched)
    python YSH\\tools\\belge_projeleri.py --gercek --yedek <klasor>        the real data: projects.db is copied to <klasor> first,
        then EVERY other project is deleted and the two document projects are created

Writes belge_projeleri_raporu.txt to the output folder (--cikti, default: belge_projeleri_cikti).
Exit code 0 = done and clean, 1 = something to look at, 3 = the tool did not finish.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import traceback
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))

SECONDS = 240
FAMILY = "fuel"
COMPONENT_ORDER = ("butterfly_valve", "elbow_90", "elbow_45", "tee")  # Kelebek Valf, 90° Dirsek, 45° Dirsek, T Bağlantı
VISCOSITY_CST = "3,0"  # 3 cSt = 3e-6 m2/s, the document's F-76 value
PRESSURE_BAR = "1,013"  # PE = 101 300 Pa
VAPOUR_PA = "100"  # Pb
DOCUMENT_ROUGHNESS_MM = 0.015  # 316L, as the library lists it
PRESSURE_PA = 101_300.0
VAPOUR_PRESSURE_PA = 100.0


@dataclass(frozen=True, slots=True)
class Line:
    """One pipe line: typed values (text, as a person types them) and what the document prints for it."""
    label: str
    diameter: str
    flow: str
    length: str
    height: str
    counts: tuple[int, int, int, int]
    printed: dict[str, float] = field(default_factory=dict)  # h, Hs, P (bar) or ENPYM (m) from the document


@dataclass(frozen=True, slots=True)
class DocumentProject:
    name: str
    description: str
    density: str
    suction: Line
    discharge: Line


PROJECTS = (
    DocumentProject(
        name="Belge - Pürifayer besleme tulumbası",
        description=("Proje hesap belgesi, Tablo 8 (emiş) ve Tablo 9 (basma). Emme: D 211,58 mm, 42 m³/h, 135 m, yükseklik 5 m. "
                     "Basma: D 264,65 mm (belgedeki sonuçları bu çap veriyor; belgenin D kutusu 211,58 yazıyor), 245 m, yükseklik 35 m. "
                     "F-76, 3 cSt, 845 kg/m³, 316L (ε 0,015 mm). Tüm hatlarda 20 kelebek valf, 60 dirsek 90°, 60 dirsek 45°, 20 T."),
        density="845",
        suction=Line("Emme", "211,58", "42", "135", "5", (20, 60, 60, 20), {"h": 0.67}),
        discharge=Line("Basma", "264,65", "42", "245", "35", (20, 60, 60, 20), {"h": 0.29, "Hs": 35.29, "P": 2.93}),
    ),
    DocumentProject(
        name="Belge - Transfer tulumbası",
        description=("Proje hesap belgesi, Tablo 7 (basma) ve Tablo 8 (emme) ile ENPY sayfası. D 254 mm, 532 m³/h. "
                     "Emme: 50 m, yükseklik 4 m, 10 kelebek valf, 15 dirsek 90°, 15 dirsek 45°, 10 T (belgenin sonucunu bu adetler veriyor). "
                     "Basma: 343 m, yükseklik 17 m, 25 kelebek valf, 60 dirsek 90°, 60 dirsek 45°, 20 T. "
                     "F-76, 3 cSt, 830 kg/m³, 316L (ε 0,015 mm)."),
        density="830",
        suction=Line("Emme", "254", "532", "50", "4", (10, 15, 15, 10), {"h": 19.14, "ENPYM": -10.713}),
        discharge=Line("Basma", "254", "532", "343", "17", (25, 60, 60, 20), {"h": 59.578, "Hs": 76.57, "P": 6.23}),
    ),
)


def number(text: str) -> float:
    return float(text.replace(",", "."))


def loss_selection(counts: tuple[int, int, int, int]) -> tuple[tuple[str, int], ...]:
    return tuple(zip(COMPONENT_ORDER, counts))


def total_k(counts: tuple[int, int, int, int]) -> float:
    """Sum of quantity x K of the four factory components (the document's sigma K)."""
    from core.factory_defaults import FACTORY_LOSS_COMPONENTS

    coefficients = {component.key: component.k_coefficient for component in FACTORY_LOSS_COMPONENTS}
    return sum(quantity * coefficients[key] for key, quantity in loss_selection(counts))


def engine_values(project: DocumentProject, assumptions=None) -> dict[str, dict[str, float]]:
    """What the calculation engines give for the typed values, without any window (the page wiring is checked against this).

    ``assumptions`` are the project's calculation assumptions (the program default when omitted); the documents themselves
    were worked with the workbook method, ``EXCEL_ASSUMPTIONS``.
    """
    from engineering.assumptions import DEFAULT_ASSUMPTIONS
    assumptions = assumptions or DEFAULT_ASSUMPTIONS
    from core.factory_defaults import FACTORY_LOSS_COMPONENTS
    from core.local_loss_item import LocalLossItem
    from engineering.head_loss.calculator import DischargeHeadLossCalculator
    from engineering.head_loss.models import DischargeHeadLossInput
    from engineering.head_loss.pressure import pressure_equivalent_bar
    from engineering.suction_npsh.calculator import SuctionNPSHCalculator
    from engineering.suction_npsh.models import ENPYInput

    components = {component.key: component for component in FACTORY_LOSS_COMPONENTS}
    viscosity = number(VISCOSITY_CST) * 1e-6
    found: dict[str, dict[str, float]] = {}
    for line in (project.suction, project.discharge):
        items = [LocalLossItem(components[key].name, quantity, components[key].k_coefficient) for key, quantity in loss_selection(line.counts)]
        result = DischargeHeadLossCalculator().calculate(DischargeHeadLossInput(
            number(line.diameter), number(line.flow), viscosity, number(line.length), DOCUMENT_ROUGHNESS_MM, number(line.height), items), assumptions=assumptions)
        values = {"v": result.flow_velocity_m_s, "Re": result.reynolds_number, "f": result.friction_factor,
                  "hl": result.local_loss_m, "hbs": result.pipe_friction_loss_m, "h": result.total_hydraulic_loss_m}
        if line is project.discharge:
            values["Hs"] = result.system_head_m
            values["P"] = pressure_equivalent_bar(number(project.density), result.system_head_m, assumptions)
        else:
            enpy = SuctionNPSHCalculator().calculate_enpy(ENPYInput(
                suction_line_loss_m=result.total_hydraulic_loss_m, suction_pressure_pa=PRESSURE_PA, vapour_pressure_pa=VAPOUR_PRESSURE_PA,
                density_kg_m3=number(project.density), static_suction_height_m=number(line.height), npsh_required_m=None), assumptions=assumptions)
            values["ENPYM"] = enpy.enpym_available_m
        found[line.label] = values
    return found


# ---------------------------------------------------------------------------------------------- the real window

def fill_discharge(window, helper, project: DocumentProject) -> dict[str, float]:
    from ui.example_project import loss_items

    line = project.discharge
    page = window._pages["discharge_head_loss"]
    helper._open_tab("discharge_head_loss")
    panel = page._pipe_source_panel
    if page._workflow.pipe_fields_readonly:  # typed by hand, not taken from Pipe Design
        panel._mode_box.current(0)
        panel._choose_mode()
    for key, value in (("d", line.diameter), ("q", line.flow), ("l", line.length), ("h", line.height),
                       ("nu", VISCOSITY_CST), ("fluid_density", project.density)):
        page._fields[key].set(value)
    page._viscosity_unit.set("cSt")
    helper._use_library_roughness(page)
    page._items.clear()
    page._items.update(loss_items(loss_selection(line.counts)))
    page._refresh()
    page._invalidate_result()
    page._calculate()
    result = getattr(page, "_last_result", None)
    if result is None:
        raise RuntimeError(page._result_summary.get())
    pressure = getattr(page._pressure_panel, "pressure_bar", None)
    return {"v": result.flow_velocity_m_s, "Re": result.reynolds_number, "f": result.friction_factor, "hl": result.local_loss_m,
            "hbs": result.pipe_friction_loss_m, "h": result.total_hydraulic_loss_m, "Hs": result.system_head_m,
            **({"P": float(pressure)} if pressure is not None else {}), "roughness": number(page._fields["k"].get())}


def fill_suction(window, helper, project: DocumentProject) -> dict[str, float]:
    from ui.example_project import loss_items

    line = project.suction
    page = window._pages["suction_npsh"]
    helper._open_tab("suction_npsh")
    panel = page._pipe_source_panel
    if page._workflow.pipe_fields_readonly:
        panel._mode_box.current(0)
        panel._choose_mode()
    for key, value in (("diameter", line.diameter), ("flow", line.flow), ("length", line.length), ("height", line.height),
                       ("pressure", PRESSURE_BAR), ("vapour", VAPOUR_PA), ("viscosity", VISCOSITY_CST), ("density", project.density)):
        page._fields[key].set(value)
    page._pressure_unit.set("bar")
    page._vapour_unit.set("Pa")
    page._viscosity_unit.set("cSt")
    helper._use_library_roughness(page)
    page._items.clear()
    page._items.update(loss_items(loss_selection(line.counts)))
    page._refresh_losses()
    page._invalidate_hydraulics(force=True)
    page._calculate_all()
    loss, enpy = getattr(page, "_last_loss", None), getattr(page, "_last_enpy", None)
    if loss is None or enpy is None:
        raise RuntimeError("Emme / ENPY hesaplanamadi")
    return {"v": loss.flow_velocity_m_s, "Re": loss.reynolds_number, "f": loss.friction_factor, "hl": loss.local_loss_m,
            "hbs": loss.pipe_friction_loss_m, "h": loss.total_hydraulic_loss_m, "ENPYM": enpy.enpym_available_m,
            "roughness": number(page._fields["roughness"].get())}


def typed_values(window) -> dict[str, str]:
    """What the two pages hold now (to compare after the project is opened again)."""
    discharge, suction = window._pages["discharge_head_loss"], window._pages["suction_npsh"]
    values = {f"basma.{key}": discharge._fields[key].get() for key in ("d", "q", "l", "h", "nu", "fluid_density", "k")}
    values.update({f"emme.{key}": suction._fields[key].get() for key in ("diameter", "flow", "length", "height", "pressure", "vapour", "viscosity", "density", "roughness")})
    values["basma.satir"] = str(sorted((item.quantity, item.k_coefficient) for item in discharge._items.values()))
    values["emme.satir"] = str(sorted((item.quantity, item.k_coefficient) for item in suction._items.values()))
    return values


def build_project(window, project: DocumentProject, reset) -> dict[str, object]:
    """Create one project, fill Basma and Emme, calculate, save. Returns what the pages showed and which steps failed."""
    from ui.example_project import ExampleProject

    helper = ExampleProject(window)
    reset()
    if not window._create_project(project.name, project.description, "", FAMILY):
        raise RuntimeError(f"{project.name}: proje olusturulamadi")
    window._show_family(FAMILY)
    controller = getattr(window, "_engineering_context_controller", None)
    context = helper._fluid_context()
    failed: list[str] = []
    if context is not None and controller is not None:
        try:
            controller.apply(context)
        except Exception:  # noqa: BLE001
            failed.append("akiskan baglami: " + traceback.format_exc(limit=3).replace("\n", " | ")[:300])
    shown: dict[str, dict[str, float]] = {}
    for label, fill in (("Basma", fill_discharge), ("Emme", fill_suction)):
        try:
            shown[label] = fill(window, helper, project)
        except Exception:  # noqa: BLE001
            failed.append(f"{label}: " + traceback.format_exc(limit=4).replace("\n", " | ")[:400])
    adopt = getattr(controller, "adopt_page_material", None)
    if adopt is not None:
        try:
            adopt()
        except Exception:  # noqa: BLE001
            failed.append("malzeme: " + traceback.format_exc(limit=3).replace("\n", " | ")[:300])
    typed = typed_values(window)
    saved = bool(window._save_project())
    return {"id": window._active_project.id if window._active_project is not None else None, "shown": shown, "typed": typed,
            "saved": saved, "failed": failed}


# ---------------------------------------------------------------------------------------------- report

def compare(engine: dict[str, dict[str, float]], shown: dict[str, dict[str, float]]) -> list[str]:
    """Page vs engine: the page must show what the engine gives for the typed values (anything else is a wiring fault)."""
    findings = []
    for label, values in engine.items():
        page_values = shown.get(label, {})
        for key, expected in values.items():
            if key not in page_values:
                findings.append(f"{label}: sayfada {key} yok")
            elif abs(page_values[key] - expected) > 1e-6 * max(1.0, abs(expected)):
                findings.append(f"{label}: {key} sayfada {page_values[key]!r}, motorda {expected!r}")
        if abs(page_values.get("roughness", DOCUMENT_ROUGHNESS_MM) - DOCUMENT_ROUGHNESS_MM) > 1e-12:
            findings.append(f"{label}: pürüzlülük kütüphaneden {page_values['roughness']} geldi, belgede {DOCUMENT_ROUGHNESS_MM}")
    return findings


def table(project: DocumentProject, engine: dict[str, dict[str, float]], shown: dict[str, dict[str, float]]) -> list[str]:
    lines = []
    for line in (project.suction, project.discharge):
        page_values = shown.get(line.label) or engine[line.label]
        lines.append(f"  {line.label}: D {line.diameter} mm, Q {line.flow} m3/h, L {line.length} m, yukseklik {line.height} m, "
                     f"K {total_k(line.counts):.2f}")
        lines.append(f"    v {page_values['v']:.4f} m/s   Re {page_values['Re']:,.0f}   f {page_values['f']:.5f}   "
                     f"h_l {page_values['hl']:.4f}   h_BS {page_values['hbs']:.4f}   h {page_values['h']:.4f} m")
        for key, printed in line.printed.items():
            if key in page_values:
                app = page_values[key]
                unit = "bar" if key == "P" else "m"
                lines.append(f"    {key:5s}: uygulama {app:.4f} {unit}   belge {printed} {unit}   fark {app - printed:+.4f} ({(app - printed) / abs(printed) * 100:+.2f} %)")
    return lines


def write_report(out: Path, state: dict[str, object]) -> int:
    out.mkdir(parents=True, exist_ok=True)
    lines = ["BELGE PROJELERI", f"  veri: {state.get('mod')}", ""]
    if state.get("yedek"):
        lines += [f"  yedek: {state['yedek']}", ""]
    lines += [f"SILINEN PROJELER ({len(state['removed'])}): " + (", ".join(state["removed"]) or "-"), ""]
    problems = len(state["errors"]) + len(state["notes"]) + len(state["logs"])
    for item in state["projects"]:
        lines += [f"PROJE: {item['name']}   (kaydedildi: {item['saved']})", *item["table"]]
        for heading, key in (("Sayfa motordan farkli", "wiring"), ("Yeniden acinca girdiler degisti", "reopen"), ("Yapilamayan adimlar", "failed")):
            lines += [f"  {heading}: {len(item[key])}", *(f"    {text}" for text in item[key])]
            problems += len(item[key])
        problems += 0 if item["saved"] else 1
        lines.append("")
    lines += [f"H. YAKALANMAYAN HATALAR: {len(state['errors'])}", *(f"  {text}" for text in state["errors"][:20]), ""]
    lines += [f"L. PROGRAMIN GUNLUGUNE YAZDIGI HATALAR: {len(state['logs'])}", *(f"  {text}" for text in state["logs"][:20]), ""]
    lines += [f"M. ACILAN MESAJ KUTULARI (bilgi): {len(state['boxes'])}", *(f"  {text}" for text in state["boxes"][:20]), ""]
    lines += [f"E. YAPILAMAYAN ADIMLAR: {len(state['notes'])}", *(f"  {text}" for text in state["notes"][:20])]
    (out / "belge_projeleri_raporu.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines), flush=True)
    return 1 if problems else 0


# ---------------------------------------------------------------------------------------------- run

def backup_projects(source: Path, folder: Path) -> Path:
    """Copy projects.db (with its journal files, if any) to ``folder``; stop unless the copy is complete."""
    if not source.is_file():
        raise FileNotFoundError(f"projects.db yok: {source}")
    folder.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm", "-journal"):
        file = source.with_name(source.name + suffix)
        if file.is_file():
            shutil.copy2(file, folder / file.name)
    copied = folder / source.name
    if not copied.is_file() or copied.stat().st_size != source.stat().st_size:
        raise RuntimeError("yedek eksik, hicbir sey silinmedi")
    return copied


def run(args: argparse.Namespace, out: Path) -> None:
    state: dict[str, object] = {"mod": "KOPYA (gercek veri degil)" if args.veri else "GERCEK VERI", "removed": [], "projects": [],
                                "boxes": [], "dialogs": [], "logs": [], "errors": [], "notes": []}
    if args.veri:
        os.environ["LOCALAPPDATA"] = str(Path(args.veri).resolve())
    import tkinter as tk

    from paths import ApplicationPaths
    from tools.pencere_ortak import install_guards, settle

    if args.gercek:
        copied = backup_projects(ApplicationPaths().projects_database_path, Path(args.yedek).resolve())
        state["yedek"] = str(copied)
        print(f"Yedek alindi: {copied}", flush=True)

    def save_json(code: int) -> None:
        out.mkdir(parents=True, exist_ok=True)
        (out / "belge_projeleri.json").write_text(json.dumps(state, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        os._exit(code)

    install_guards(state)

    from YSH.app import YSHApplication

    def scenario(app: YSHApplication) -> None:
        window, root = app._main_window, app._root
        persistence = window._project_persistence_service
        handler = root.report_callback_exception

        def remember(exception_type, value, trace) -> None:
            tail = "".join(traceback.format_exception(exception_type, value, trace)).strip().splitlines()[-4:]
            state["errors"].append(" | ".join(line.strip() for line in tail)[:420])
            handler(exception_type, value, trace)

        root.report_callback_exception = remember
        root.deiconify()
        root.after(SECONDS * 1000, lambda: (state["notes"].append("zaman asimi"), save_json(3)))
        settle(root)

        def reset() -> None:
            window._active_project = None
            persistence.close()
            window._clear_all_pages()
            settle(root)

        reset()
        existing = [(str(project.display_name), project.id) for project in persistence.get_all_projects()]
        state["removed"] = [name for name, _ in existing]
        for _, identifier in existing:
            persistence.delete(identifier)
        window._refresh_projects()
        settle(root)

        for project in PROJECTS:
            engine = engine_values(project)
            built = build_project(window, project, reset)
            settle(root)
            item = {"name": project.name, "saved": built["saved"], "failed": list(built["failed"]),
                    "wiring": compare(engine, built["shown"]), "reopen": [], "table": table(project, engine, built["shown"])}
            if built["id"] is not None:
                reset()
                window._activate_project(persistence.get_project(built["id"]), quiet=True)
                settle(root)
                after = typed_values(window)
                item["reopen"] = [f"{key}: yazilan {built['typed'][key]!r}, acilinca {after.get(key)!r}"
                                  for key in built["typed"] if after.get(key) != built["typed"][key]]
            state["projects"].append(item)
        window._refresh_projects()
        settle(root)
        save_json(write_report(out, state))

    original_mainloop = tk.Tk.mainloop
    holder: list[YSHApplication] = []

    def patched_mainloop(self: tk.Tk, *arguments: object, **keywords: object) -> None:
        def start() -> None:
            try:
                scenario(holder[0])
            except SystemExit:
                raise
            except Exception:
                state["notes"].append("arac cokti: " + traceback.format_exc()[-800:])
                out.mkdir(parents=True, exist_ok=True)
                (out / "belge_projeleri_raporu.txt").write_text("ARAC TAMAMLANAMADI\n" + "\n".join(state["notes"]), encoding="utf-8")
                print("\n".join(state["notes"]), flush=True)
                save_json(3)

        self.after(1500, start)
        return original_mainloop(self, *arguments, **keywords)

    tk.Tk.mainloop = patched_mainloop  # type: ignore[assignment]
    application = YSHApplication()
    holder.append(application)
    application.run()
    save_json(0)


def main() -> int:
    parser = argparse.ArgumentParser(description="Belge projelerini programa yazar.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--veri", help="veri klasorunun KOPYASI (icinde YSH\\data\\projects.db); gercek veriye dokunulmaz")
    mode.add_argument("--gercek", action="store_true", help="gercek veri: once yedek, sonra tum projeleri siler")
    parser.add_argument("--yedek", help="--gercek ile: projects.db'nin yedeginin yazilacagi klasor")
    parser.add_argument("--cikti", default="belge_projeleri_cikti")
    args = parser.parse_args()
    if args.gercek and not args.yedek:
        parser.error("--gercek ile --yedek <klasor> gerekir")
    run(args, Path(args.cikti).resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
