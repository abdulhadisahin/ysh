"""Save PNGs of the one-line pipe source strip (Boru) in each of its states, on the Discharge and Suction pages.

Usage (from the repository root, with the project's venv):
    python YSH\\tools\\boru_seridi_goruntuleri.py [cikti_klasoru]

For each page it saves the strip alone and, for the linked state, the whole window: no result yet, typing by hand,
linked and current, result changed, values kept, and the changed state again at the narrowest window. Your real
projects and settings are NOT touched (LOCALAPPDATA is redirected to a temporary folder). Needs Pillow (ImageGrab).
Do not move the mouse or cover the window while it runs (about 20 seconds).
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
import traceback
from dataclasses import replace
from pathlib import Path
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="ysh_boru_seridi_")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "boru_seridi").resolve()
OUT.mkdir(parents=True, exist_ok=True)

try:
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import tkinter as tk
from tkinter import messagebox

try:
    from PIL import ImageGrab
except ImportError:
    print("Pillow gerekli:  python -m pip install pillow")
    raise SystemExit(2)

for _name in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _name, lambda *a, **k: "ok")
messagebox.askyesnocancel = lambda *a, **k: False

from YSH.app import YSHApplication  # noqa: E402

# The app imports its modules as ``engineering...`` (YSH/ is on sys.path), not ``YSH.engineering...``. Loading both
# makes two copies of every class (two DesignStatus enums) and the type checks fail, so use the app's names.
from core.constants import WINDOW_MINIMUM_WIDTH  # noqa: E402
from engineering.pipe_design.rules import DesignStatus  # noqa: E402
from engineering.pipe_design.transfer import PipeTransferProjectState, revise_selection  # noqa: E402
from engineering.pipe_design.v2_models import PipeCandidate, PipeSelection  # noqa: E402

PAGES = (("discharge_head_loss", "basma"), ("suction_npsh", "emme"))
_failures = 0


def _settle(root: tk.Misc) -> None:
    root.update_idletasks()
    root.update()
    time.sleep(0.4)
    root.update()


def _selection() -> PipeSelection:
    pipe = PipeCandidate(id=UUID(int=2), standard_id=UUID(int=1), outside_diameter_mm=219.1, wall_thickness_mm=6.3,
                         inside_diameter_mm=206.5, nominal_diameter="DN200", nps="NPS 8", schedule="STD")
    return PipeSelection(selection_id=uuid4(), status=DesignStatus.SUCCESS, theoretical_internal_diameter_mm=200,
                         flow_rate_m3_h=25, design_velocity_m_s=2, selected_standard_id=pipe.standard_id,
                         selected_standard_code="EN 10220", candidate=pipe, selected_pipe=pipe,
                         material_id=UUID(int=10), fluid_id=UUID(int=11), system_id=UUID(int=12), circuit_id=UUID(int=13))


def _strip(root: tk.Tk, panel: tk.Misc, name: str) -> None:
    _settle(root)
    x, y = panel.winfo_rootx(), panel.winfo_rooty()
    ImageGrab.grab(bbox=(x - 10, y - 10, x + panel.winfo_width() + 10, y + panel.winfo_height() + 10)).save(OUT / f"{name}.png")
    print("OK  ", name)


def _window(root: tk.Tk, name: str) -> None:
    _settle(root)
    x, y = root.winfo_rootx(), root.winfo_rooty()
    ImageGrab.grab(bbox=(x, y, x + root.winfo_width(), y + min(root.winfo_height(), 520))).save(OUT / f"{name}.png")
    print("OK  ", name)


def run(app: YSHApplication) -> None:
    global _failures
    window, root = app._main_window, app._root
    root.state("normal")
    root.lift()
    root.attributes("-topmost", True)
    window._create_project("Boru seridi", "", "", "fuel")
    window._show_family("fuel")
    root.update()
    for key, label in PAGES:
        try:
            # Basma and Emme share one list of Pipe Design results: start each page from a project without any.
            window._pipe_sources.load(PipeTransferProjectState())
            root.update()
            host = window._page_host
            host.select(host._page_keys[key])
            root.update()
            page = window._pages[key]
            panel = page._pipe_source_panel
            _strip(root, panel, f"{label}_1_sonuc_yok")
            item = _selection()
            page._workflow.publish(item)
            panel.render()
            _strip(root, panel, f"{label}_2_elle_girilen")
            panel._mode_box.current(1)
            panel._choose_mode()
            _strip(root, panel, f"{label}_3_bagli_guncel")
            _window(root, f"{label}_3_bagli_guncel_pencere")
            bigger = PipeCandidate(id=UUID(int=3), standard_id=item.selected_standard_id, outside_diameter_mm=273.0,
                                   wall_thickness_mm=6.3, inside_diameter_mm=260.4, nominal_diameter="DN250",
                                   nps="NPS 10", schedule="STD")
            newer = replace(item, selected_pipe=bigger)
            page._workflow.publish(revise_selection(item, newer))
            panel.render()
            _strip(root, panel, f"{label}_4_sonuc_degisti")
            panel._keep()
            _strip(root, panel, f"{label}_5_korundu")
            width = root.winfo_width()
            root.geometry(f"{WINDOW_MINIMUM_WIDTH}x{root.winfo_height()}")
            _strip(root, panel, f"{label}_6_dar_pencere")
            root.geometry(f"{width}x{root.winfo_height()}")
            panel._update()
            _strip(root, panel, f"{label}_7_guncellendi")
        except Exception:
            _failures += 1
            print(f"FAIL {label}\n{traceback.format_exc()}")
    print(f"\nBitti. Hata sayisi: {_failures}. Klasor: {OUT}")
    root.after(300, root.destroy)


_original_mainloop = tk.Tk.mainloop
_APP: list[YSHApplication] = []


def _patched_mainloop(self, *args, **kwargs):  # noqa: ANN001
    def start() -> None:
        try:
            run(_APP[0])
        except Exception:
            print(f"FAIL tur\n{traceback.format_exc()}")
            self.destroy()

    self.after(1500, start)
    self.after(120_000, self.destroy)
    return _original_mainloop(self, *args, **kwargs)


if __name__ == "__main__":
    tk.Tk.mainloop = _patched_mainloop  # type: ignore[assignment]
    application = YSHApplication()
    _APP.append(application)
    application.run()
    sys.exit(1 if _failures else 0)
