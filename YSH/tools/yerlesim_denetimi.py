"""Check that the Basma, Emme and Transfer pages settle after they are shown, instead of laying themselves out for ever.

A page that chooses its arrangement from the size of its own widgets can answer its own change (wide asks for two
columns, two columns ask for wide again), and the window then never stops redrawing. Such a loop freezes the program
and hangs ``update()`` in tests. This tool shows every page at several window widths and in several pipe source states,
counts the ``<Configure>`` events, and stops a scenario that does not settle, with the event log that shows the cycle.

Usage (from the repository root, with the project's venv):
    python YSH\\tools\\yerlesim_denetimi.py [cikti_klasoru]                all scenarios, one process each
    python YSH\\tools\\yerlesim_denetimi.py cikti_klasoru emme:1246:bagli   one scenario (page:width:state), run here

Pages: basma, emme, transfer. States: bos (no Pipe Design result), bagli (linked to a result whose rule check is
incomplete, so its summary is long), degisti (the linked result changed). Exit code 0 = all settled, 1 = a scenario
failed or looped. Your real projects and settings are NOT touched (LOCALAPPDATA is redirected to a temporary folder).
Do not move the mouse or cover the window while it runs.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import traceback
from dataclasses import replace
from pathlib import Path
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[2]
PAGES = {"basma": "discharge_head_loss", "emme": "suction_npsh", "transfer": "transfer_pump"}
WIDTHS = (1246, 1300, 1400, 1446, 1600)
STATES = ("bos", "bagli", "degisti")
EVENT_LIMIT = 600  # a page that settles needs far fewer <Configure> events than this
SCENARIO_SECONDS = 90
LOOP_EXIT_CODE = 3


def scenarios() -> list[str]:
    """Every page at every width; only the pages with a pipe source strip need the three states."""
    return [f"{page}:{width}:{state}" for page in PAGES for width in WIDTHS
            for state in (STATES if page != "transfer" else STATES[:1])]


def drive(out: Path) -> int:
    """Run each scenario in its own process: a looping one is stopped there and the others still run."""
    out.mkdir(parents=True, exist_ok=True)
    failed = 0
    for spec in scenarios():
        try:
            result = subprocess.run([sys.executable, __file__, str(out), spec], timeout=SCENARIO_SECONDS,
                                    capture_output=True, text=True, encoding="utf-8", errors="replace")
        except subprocess.TimeoutExpired:
            print(f"ZAMAN ASIMI {spec}", flush=True)
            failed += 1
            continue
        lines = [line for line in result.stdout.splitlines() if line.strip()]
        print(lines[-1] if lines else f"?? {spec}", flush=True)
        if result.returncode:
            failed += 1
            if result.returncode != LOOP_EXIT_CODE:
                print((result.stderr or "")[-1500:], flush=True)
    print(f"\nBitti. Sorunlu senaryo sayisi: {failed}. Klasor: {out}", flush=True)
    return 1 if failed else 0


if len(sys.argv) < 3:
    sys.exit(drive(Path(sys.argv[1] if len(sys.argv) > 1 else "yerlesim_denetimi").resolve()))

# ---- one scenario, in its own process ---------------------------------------------------------------------------
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="ysh_yerlesim_")
OUT = Path(sys.argv[1]).resolve()
SPEC = sys.argv[2]
OUT.mkdir(parents=True, exist_ok=True)

# Unlike the image tool, this one does NOT make itself DPI aware: the program itself is not, and the layout loops seen so
# far happened at its real, scaled size (for example 1536x864 on a 1920x1080 screen at 125 %).
import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402

for _name in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _name, lambda *a, **k: "ok")
messagebox.askyesnocancel = lambda *a, **k: False

from YSH.app import YSHApplication  # noqa: E402

# The app imports its modules as ``engineering...`` (YSH/ is on sys.path), not ``YSH.engineering...``.
from core.constants import WINDOW_HEIGHT  # noqa: E402
from engineering.pipe_design.rules import DesignStatus  # noqa: E402
from engineering.pipe_design.transfer import revise_selection  # noqa: E402
from engineering.pipe_design.v2_models import PipeCandidate, PipeSelection  # noqa: E402

_EVENTS: list[str] = []
_T0 = time.perf_counter()
_CONTEXT: dict[str, object] = {}


def _selection(status: DesignStatus) -> PipeSelection:
    pipe = PipeCandidate(id=UUID(int=2), standard_id=UUID(int=1), outside_diameter_mm=219.1, wall_thickness_mm=6.3,
                         inside_diameter_mm=206.5, nominal_diameter="DN200", nps="NPS 8", schedule="STD")
    return PipeSelection(selection_id=uuid4(), status=status, theoretical_internal_diameter_mm=200,
                         flow_rate_m3_h=25, design_velocity_m_s=2, selected_standard_id=pipe.standard_id,
                         selected_standard_code="EN 10220", candidate=pipe, selected_pipe=pipe,
                         material_id=UUID(int=10), fluid_id=UUID(int=11), system_id=UUID(int=12), circuit_id=UUID(int=13))


def _report(header: list[str], verdict: str) -> None:
    (OUT / f"yerlesim_{SPEC.replace(':', '_')}.txt").write_text(
        "\n".join([*header, f"events={len(_EVENTS)}", *_EVENTS[:120]]), encoding="utf-8")
    print(verdict, flush=True)


def _header(root: tk.Tk) -> list[str]:
    return [f"scenario={SPEC}", f"screen={root.winfo_screenwidth()}x{root.winfo_screenheight()}",
            f"scaling={root.tk.call('tk', 'scaling')}", f"root={root.winfo_width()}x{root.winfo_height()}",
            f"geometry={root.geometry()}"]


def _stop_loop(root: tk.Tk, why: str) -> None:
    """The scenario did not settle: keep the log of the cycle and leave without waiting for the page."""
    _report([*_header(root), why], f"DONGU {SPEC}  ({why}; ilk olaylar: {OUT})")
    os._exit(LOOP_EXIT_CODE)


def _watch(root: tk.Tk, name: str, widget: tk.Misc) -> None:
    def log(event: tk.Event) -> None:
        if name == "root" and event.widget is not root:
            return
        page = _CONTEXT.get("page")
        strip = getattr(page, "_pipe_source_panel", None)
        strip_height = strip.winfo_height() if strip is not None else 0
        _EVENTS.append(f"{(time.perf_counter() - _T0) * 1000:8.0f} ms  {name:9s} {event.width}x{event.height}"
                       f"  mod={getattr(page, '_responsive_layout_mode', '')}  strip_h={strip_height}")
        if len(_EVENTS) > EVENT_LIMIT:
            _stop_loop(root, f"{EVENT_LIMIT} Configure olayindan sonra hala yerlesmedi")

    widget.bind("<Configure>", log, add="+")


def _settle(root: tk.Tk) -> None:
    for _ in range(3):
        root.update_idletasks()
        root.update()
        time.sleep(0.15)


def run(app: YSHApplication) -> None:
    page_name, width, state = (SPEC.split(":") + ["bos"])[:3]
    window, root = app._main_window, app._root
    root.state("normal")
    root.lift()
    root.attributes("-topmost", True)
    root.after(SCENARIO_SECONDS * 1000 - 15_000, lambda: _stop_loop(root, "zaman asimi"))
    window._create_project("Yerlesim", "", "", "fuel")
    window._show_family("fuel")
    root.geometry(f"{width}x{WINDOW_HEIGHT}")
    key = PAGES[page_name]
    host = window._page_host
    page = window._pages[key]
    _CONTEXT["page"] = page
    scroller = host._page_keys[key]
    targets = [("root", root), ("notebook", host), ("scroll", scroller), ("canvas", scroller.canvas),
               ("content", scroller.content), ("page", page)]
    for attribute, name in (("_pipe_source_panel", "strip"), ("_fluid_card", "fluid"), ("_losses_card", "losses"),
                            ("_results_card", "results"), ("_actions_card", "actions")):
        widget = getattr(page, attribute, None)
        if widget is not None:
            targets.append((name, widget))
    for name, widget in targets:
        _watch(root, name, widget)
    host.select(scroller)
    _settle(root)
    if state != "bos":
        panel = page._pipe_source_panel
        item = _selection(DesignStatus.RULE_NOT_CONFIGURED)
        page._workflow.publish(item)
        panel.render()
        panel._mode_box.current(1)
        panel._choose_mode()
        _settle(root)
        if state == "degisti":
            bigger = PipeCandidate(id=UUID(int=3), standard_id=item.selected_standard_id, outside_diameter_mm=273.0,
                                   wall_thickness_mm=6.3, inside_diameter_mm=260.4, nominal_diameter="DN250",
                                   nps="NPS 10", schedule="STD")
            page._workflow.publish(revise_selection(item, replace(item, selected_pipe=bigger)))
            panel.render()
            _settle(root)
    # What the failing test did last: refresh every text of the window, which lays the pages out again.
    window._refresh_all_localized_ui()
    _settle(root)
    _report(_header(root), f"TAMAM {SPEC}  ({len(_EVENTS)} olay, pencere {root.winfo_width()}x{root.winfo_height()})")
    root.after(200, root.destroy)


_original_mainloop = tk.Tk.mainloop
_APP: list[YSHApplication] = []


def _patched_mainloop(self: tk.Tk, *args: object, **kwargs: object) -> None:
    def start() -> None:
        try:
            run(_APP[0])
        except Exception:
            print(f"HATA {SPEC}\n{traceback.format_exc()}", flush=True)
            os._exit(1)

    self.after(1500, start)
    self.after(SCENARIO_SECONDS * 1000, lambda: os._exit(LOOP_EXIT_CODE))
    return _original_mainloop(self, *args, **kwargs)


tk.Tk.mainloop = _patched_mainloop  # type: ignore[assignment]
application = YSHApplication()
_APP.append(application)
application.run()
sys.exit(0)
