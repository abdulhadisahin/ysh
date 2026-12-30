"""Add one new fuel project that holds the values of the user's Excel workbook (checked and approved on 30.12.2026).

The tool types the workbook's values into the four tabs as a person would, presses Hesapla, compares what the pages show
with the numbers of the workbook, saves the project and opens it again. It only ADDS a project: no other project is
opened, changed or deleted, and a name that is already used becomes "... (2)".

Workbook rows: Ana Dolum Hattı (680 m³/h, 5 m/s, 273,05 mm, 16 bar, R = 750 mm); 6654 ton of fuel; Tulumba Basma and
Tulumba Emme sheets (D 254 mm, 532 m³/h). The project uses the workbook's calculation assumptions (g = 9,81, 6400).

Usage (from the repository root, with the project's venv, while the program is CLOSED; about half a minute):
    python YSH\\tools\\excel_projesi.py --veri <klasor>              on a folder that is not the real data (may be empty)
    python YSH\\tools\\excel_projesi.py --gercek --yedek <klasor>    the real data; projects.db is copied to <klasor> first

Writes excel_projesi_raporu.txt to --cikti (default: excel_projesi_cikti in the temporary folder).
Exit code 0 = done and clean, 1 = something to look at, 3 = the tool did not finish.
"""
from __future__ import annotations

import argparse
import os
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))

from tools.belge_projeleri import DocumentProject, Line, backup_projects, fill_discharge, fill_suction, typed_values  # noqa: E402

SECONDS = 180
NAME = "Excel örneği - MUGEM yakıt sistemi"
DESCRIPTION = ("Excel çalışma kitabındaki örnek değerler (30.12.2026 hesap onayı). Boru Tasarımı: ana dolum hattı. "
               "Transfer: 6654 ton yakıt, 12 saatte boşaltma. Basma ve Emme: iç çap 254 mm, 532 m³/h. "
               "Hesap Kabulleri: Excel çalışma kitabı değerleri.")
PIPE = {"q": "680", "v": "5", "da": "273,05", "pc": "16", "rp": "190", "sf": "1,8", "wf": "1", "c": "1", "r": "750"}
PIPE_STANDARD = "ASME_B36_19_SCH10S"
FUEL_TON = "6654"
FUEL_M3 = "8016,87"
TARGET_HOURS = "12"
PUMPS = DocumentProject(
    name=NAME, description=DESCRIPTION, density="830",
    suction=Line("Emme", "254", "532", "50", "4", (10, 15, 15, 10)),
    discharge=Line("Basma", "254", "532", "343", "17", (25, 60, 60, 20)),
)
# (what, workbook value, allowed relative difference). The friction factor differs by method: the workbook uses Haaland,
# the program Colebrook-White (+1,3 % on f), so the values that contain the pipe friction get a wider limit.
EXPECTED = {
    "Gerekli iç çap [mm]": (219.3174881, 1e-6),
    "Minimum et kalınlığı [mm]": (3.352963, 1e-6),
    "12 saatte boşaltma debisi [m³/h]": (668.07, 1e-4),
    "%115 debi [m³/h]": (768.28, 1e-4),
    "Basma yerel kayıp [m]": (49.58869754, 1e-6),
    "Basma sürtünme kaybı [m]": (9.013266277, 0.015),
    "Basma toplam kayıp [m]": (58.60196382, 0.003),
    "Hs [m]": (75.60196382, 0.003),
    "Basınç [bar]": (6.155739, 0.003),
    "Emme toplam kayıp [m]": (18.74282391, 0.003),
    "ENPY [m]": (-10.314, 0.003),
}


def differences(shown: dict[str, float]) -> list[str]:
    """Values that are missing or further from the workbook than the limit."""
    found = []
    for name, (expected, limit) in EXPECTED.items():
        if name not in shown:
            found.append(f"{name}: sayfada yok")
        elif abs(shown[name] - expected) > limit * abs(expected):
            found.append(f"{name}: program {shown[name]:.6g}, Excel {expected:.6g}")
    return found


def fill_pipe(window, helper) -> dict[str, float]:
    page = window._pages["pipe_design"]
    helper._open_tab("pipe_design")
    if not page._select_pipe_standard(PIPE_STANDARD):
        raise LookupError(f"boru standardı bulunamadı: {PIPE_STANDARD}")
    page._source_box.current(0)
    page._set_source_mode()
    page._material.set(next(text for text in page._material_ids if "316L" in text))
    page._load_selected_material()
    for key in ("q", "v"):
        page._fields[key].set(PIPE[key])
    page._calculate_diameter()
    if float(page._fields["rp"].get().replace(",", ".")) != 190.0:  # the library value was changed: type the workbook's
        page._source_box.current(1)
        page._set_source_mode()
        page._fields["rp"].set(PIPE["rp"])
    page._select_bend_mode("MANUAL", preserve_manual=False)
    for key in ("da", "pc", "sf", "wf", "c", "r"):
        page._fields[key].set(PIPE[key])
    page._calculate_wall()
    if not page._wall_result:
        raise RuntimeError(page._message.get())
    return {"Gerekli iç çap [mm]": float(page._diameter_result["diameter_mm"]),
            "Minimum et kalınlığı [mm]": float(page._wall_result["final_wall_thickness_mm"])}


def fill_transfer(window, helper) -> dict[str, float]:
    from engineering.transfer_pump.capacity_basis import CAPACITY_MODE_MASS

    page = window._pages["transfer_pump"]
    helper._open_tab("transfer_pump")
    panel = page._design_panel
    panel._fields["volume"].set(FUEL_M3)
    panel._fields["target_time"].set(TARGET_HOURS)
    panel.calculate()
    if panel._last_result is None:
        raise RuntimeError(panel._error.get())
    scenario = page._discharge_115
    scenario.fields["volume"].set(FUEL_M3)
    scenario.fields["nominal"].set("668,07")
    scenario.calculate()
    if scenario.result is None:
        raise RuntimeError(scenario.message.get())
    page._choose_calculation_mode(1)
    page._capacity_mode.set(page._capacity_mode_labels[CAPACITY_MODE_MASS])
    page._capacity.set(FUEL_TON)
    page._calculate()
    resolution = page._capacity_resolution
    if resolution is None:
        raise RuntimeError(page._message.get())
    estimate = page._estimate_result
    return {"12 saatte boşaltma debisi [m³/h]": resolution.required_capacity_12h_m3h, "%115 debi [m³/h]": scenario.result.scenario_flow_m3_h,
            "Referans gemilere göre tahmini debi [m³/h]": estimate.predicted_pump_capacity_m3h,
            "Bu debiyle boşaltma süresi [saat]": estimate.estimated_emptying_time_hours}


def all_typed(window) -> dict[str, str]:
    """Every value the tool typed, to compare after the project is opened again."""
    pipe, transfer = window._pages["pipe_design"], window._pages["transfer_pump"]
    values = {f"boru.{key}": pipe._fields[key].get() for key in PIPE}
    values["boru.standart"] = str(pipe._selected_pipe_standard_code())
    values["transfer.kapasite"] = transfer._capacity.get()
    values["transfer.tur"] = transfer._selected_capacity_mode()
    values.update({f"transfer.{key}": transfer._design_panel._fields[key].get() for key in ("volume", "target_time")})
    values["kabuller"] = str(window._assumptions)
    return {**values, **typed_values(window)}


def build(window, settle, reset) -> dict[str, object]:
    """Create, fill, calculate and save the project; open it again and compare the typed values."""
    from engineering.assumptions import EXCEL_ASSUMPTIONS
    from ui.example_project import FAMILY, ExampleProject, unique_name

    helper = ExampleProject(window)
    reset()
    name = unique_name(NAME, helper._taken_names())
    if not window._create_project(name, DESCRIPTION, "", FAMILY):
        raise RuntimeError("proje oluşturulamadı")
    window._show_family(FAMILY)
    controller = window._engineering_context_controller
    context = helper._fluid_context()
    if context is not None:
        controller.apply(context)
    window._change_assumptions(EXCEL_ASSUMPTIONS)
    shown: dict[str, float] = {}
    failed: list[str] = []

    def discharge() -> dict[str, float]:
        page = fill_discharge(window, helper, PUMPS)
        return {"Basma yerel kayıp [m]": page["hl"], "Basma sürtünme kaybı [m]": page["hbs"], "Basma toplam kayıp [m]": page["h"],
                "Hs [m]": page["Hs"], "Basınç [bar]": page["P"]}

    def suction() -> dict[str, float]:
        page = fill_suction(window, helper, PUMPS)
        return {"Emme toplam kayıp [m]": page["h"], "ENPY [m]": page["ENPYM"]}

    for label, step in (("Boru Tasarımı", lambda: fill_pipe(window, helper)), ("Transfer", lambda: fill_transfer(window, helper)),
                        ("Basma", discharge), ("Emme", suction)):
        try:
            shown.update(step())
        except Exception:  # noqa: BLE001  (one tab that fails must not hide the others)
            failed.append(f"{label}: " + traceback.format_exc(limit=4).replace("\n", " | ")[:500])
    controller.adopt_page_material()
    helper._open_tab("pipe_design")
    typed = all_typed(window)
    saved = bool(window._save_project())
    identifier = window._active_project.id
    reset()
    window._activate_project(window._project_persistence_service.get_project(identifier), quiet=True)
    settle(window._root)
    after = all_typed(window)
    reopened = [f"{key}: yazılan {typed[key]!r}, açılınca {after.get(key)!r}" for key in typed if after.get(key) != typed[key]]
    return {"name": name, "shown": shown, "failed": failed, "saved": saved, "reopen": reopened, "excel": differences(shown)}


def report_lines(result: dict[str, object], before: list[str], after: list[str], state: dict[str, object]) -> tuple[list[str], int]:
    missing = [name for name in before if name not in after]
    checks = (("Excel ile uyuşmayan", result["excel"]), ("Yapılamayan sekmeler", result["failed"]), ("Yeniden açınca değişen girdiler", result["reopen"]),
              ("Eksilen projeler", missing), ("Hatalar", [*state["errors"], *state["logs"], *state["notes"]]))
    lines = [f"PROJE: {result['name']}   (kaydedildi: {'evet' if result['saved'] else 'HAYIR'})", ""]
    for name, value in result["shown"].items():
        expected = EXPECTED.get(name)
        lines.append(f"  {name}: program {value:.3f}" + (f"   Excel {expected[0]:.3f}" if expected else ""))
    lines += ["", f"Proje sayısı: önce {len(before)}, sonra {len(after)}"]
    for heading, items in checks:
        lines += [f"{heading}: {len(items)}", *(f"  {text}" for text in items)]
    lines += [f"Açılan mesaj kutuları (bilgi): {len(state['boxes'])}", *(f"  {text}" for text in state["boxes"])]
    clean = result["saved"] and not any(items for _, items in checks) and len(after) == len(before) + 1
    return lines, 0 if clean else 1


def run(args: argparse.Namespace, out: Path) -> None:
    if args.veri:
        os.environ["LOCALAPPDATA"] = str(Path(args.veri).resolve())
    import tkinter as tk

    from paths import ApplicationPaths
    from tools.pencere_ortak import install_guards, settle

    state: dict[str, object] = {"boxes": [], "dialogs": [], "logs": [], "errors": [], "notes": []}
    if args.gercek:
        print(f"Yedek alındı: {backup_projects(ApplicationPaths().projects_database_path, Path(args.yedek).resolve())}", flush=True)

    def finish(lines: list[str], code: int) -> None:
        out.mkdir(parents=True, exist_ok=True)
        (out / "excel_projesi_raporu.txt").write_text("\n".join(lines), encoding="utf-8")
        print("\n".join(lines), flush=True)
        os._exit(code)

    install_guards(state)
    from YSH.app import YSHApplication

    def scenario(app: YSHApplication) -> None:
        window, root = app._main_window, app._root
        persistence = window._project_persistence_service
        handler = root.report_callback_exception

        def remember(exception_type, value, trace) -> None:
            state["errors"].append("".join(traceback.format_exception(exception_type, value, trace))[-400:].replace("\n", " | "))
            handler(exception_type, value, trace)

        root.report_callback_exception = remember
        root.after(SECONDS * 1000, lambda: finish(["ARAÇ TAMAMLANAMADI: zaman aşımı"], 3))
        root.deiconify()
        settle(root)

        def reset() -> None:
            window._active_project = None
            persistence.close()
            window._clear_all_pages()
            settle(root)

        def names() -> list[str]:
            return [str(project.display_name) for project in persistence.get_all_projects()]

        before = names()
        result = build(window, settle, reset)
        window._refresh_projects()
        settle(root)
        finish(*report_lines(result, before, names(), state))

    holder: list[YSHApplication] = []
    original = tk.Tk.mainloop

    def patched(self: tk.Tk, *arguments: object, **keywords: object) -> None:
        def start() -> None:
            try:
                scenario(holder[0])
            except Exception:  # noqa: BLE001
                finish(["ARAÇ TAMAMLANAMADI", traceback.format_exc()[-1500:]], 3)

        self.after(1500, start)
        return original(self, *arguments, **keywords)

    tk.Tk.mainloop = patched  # type: ignore[assignment]
    application = YSHApplication()
    holder.append(application)
    application.run()


def main() -> int:
    parser = argparse.ArgumentParser(description="Excel çalışma kitabındaki örneği yeni proje olarak ekler.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--veri", help="gerçek veri olmayan bir klasör; gerçek veriye dokunulmaz")
    mode.add_argument("--gercek", action="store_true", help="gerçek veri: önce yedek, sonra yalnızca yeni proje eklenir")
    parser.add_argument("--yedek", help="--gercek ile: projects.db yedeğinin yazılacağı klasör")
    parser.add_argument("--cikti", default=str(Path(tempfile.gettempdir()) / "excel_projesi_cikti"))
    args = parser.parse_args()
    if args.gercek and not args.yedek:
        parser.error("--gercek ile --yedek <klasor> gerekir")
    run(args, Path(args.cikti).resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
