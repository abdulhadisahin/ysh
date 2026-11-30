"""Open the real app with a throw-away data folder and save a PNG of every tab.

Usage (from the repository root, with the project's venv):
    python YSH\\tools\\ekran_goruntuleri.py [cikti_klasoru]

Your real projects/settings are NOT touched: LOCALAPPDATA is redirected to a
temporary folder. Needs Pillow (ImageGrab). Do not move the mouse or cover the
window while it runs (about 30-60 seconds).
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))

TMP = tempfile.mkdtemp(prefix="ysh_shots_")
os.environ["LOCALAPPDATA"] = TMP  # isolate all user data

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "ekran_goruntuleri").resolve()
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "rapor.txt"
_lines: list[str] = []


def log(message: str) -> None:
    print(message)
    _lines.append(message)
    LOG.write_text("\n".join(_lines), encoding="utf-8")


try:  # sharp, correctly positioned screenshots on high-DPI Windows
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

# Never block on a modal message box while unattended.
for _name in ("showinfo", "showwarning", "showerror"):
    setattr(messagebox, _name, lambda *a, **k: log(f"[messagebox.{_name}] {a[1:2]}") or "ok")
for _name in ("askyesno", "askokcancel", "askretrycancel"):
    setattr(messagebox, _name, lambda *a, **k: False)

from YSH.app import YSHApplication  # noqa: E402
from YSH.ui.workspace_navigation import FAMILIES, MODULES  # noqa: E402

FAMILY_NAMES = {"fuel": "yakit", "seawater": "deniz_suyu", "fire": "yangin"}
_failures = 0


def shot(root: tk.Tk, name: str) -> None:
    root.update_idletasks()
    root.update()
    time.sleep(0.4)
    root.update()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    box = (x, y, x + root.winfo_width(), y + root.winfo_height())
    path = OUT / f"{name}.png"
    ImageGrab.grab(bbox=box).save(path)
    log(f"OK   {path.name}")


def run_tour(app: YSHApplication) -> None:
    global _failures
    window = app._main_window
    root = app._root
    try:
        root.state("zoomed")
    except tk.TclError:
        root.geometry("1600x950+0+0")
    root.lift()
    root.attributes("-topmost", True)
    root.update()
    shot(root, "00_acilis")
    for number, family in enumerate(FAMILIES, start=1):
        try:
            window._create_project(f"Deneme {family}", "", "", family)
            window._show_family(family)
            root.update()
        except Exception:
            _failures += 1
            log(f"FAIL proje/aile {family}\n{traceback.format_exc()}")
            continue
        host = window._fire_workspace.host if family == "fire" else window._page_host
        for key in MODULES[family]:
            name = f"{number:02d}_{FAMILY_NAMES[family]}_{key}"
            try:
                tab = host._page_keys.get(key)
                if tab is None or host.tab(tab, "state") != "normal":
                    log(f"SKIP {name} (sekme yok / kapali)")
                    continue
                host.select(tab)
                root.update()
                shot(root, name)
            except Exception:
                _failures += 1
                log(f"FAIL {name}\n{traceback.format_exc()}")
    log(f"\nBitti. Hata sayisi: {_failures}. Klasor: {OUT}")
    root.after(300, root.destroy)


_original_mainloop = tk.Tk.mainloop


def _patched_mainloop(self, *args, **kwargs):  # noqa: ANN001
    app = _APP[0]

    def start() -> None:
        try:
            run_tour(app)
        except Exception:
            log(f"FAIL tur\n{traceback.format_exc()}")
            self.destroy()

    self.after(1500, start)
    self.after(180_000, lambda: (log("ZAMAN ASIMI: 180 sn"), self.destroy()))
    return _original_mainloop(self, *args, **kwargs)


_APP: list[YSHApplication] = []

if __name__ == "__main__":
    tk.Tk.mainloop = _patched_mainloop  # type: ignore[assignment]
    application = YSHApplication()
    _APP.append(application)
    log(f"Gecici veri klasoru: {TMP}")
    application.run()
    log("Uygulama kapandi.")
    sys.exit(1 if _failures else 0)
