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
# "Save changes?" (yes/no/cancel): answer No, so a navigation never stalls the tour.
messagebox.askyesnocancel = lambda *a, **k: False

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


def find_scroll_canvas(widget: tk.Misc) -> tk.Canvas | None:
    """Return the page's scrolling canvas (first ScrollableFrame below ``widget``).

    Matched by class name: the app imports ``ui.widgets`` and this tool ``YSH.ui.widgets``,
    which Python treats as two different classes.
    """
    pending = [widget]
    while pending:
        current = pending.pop(0)
        if type(current).__name__ == "ScrollableFrame":
            return current.canvas
        pending.extend(current.winfo_children())
    return None


def shot_page(root: tk.Tk, host: tk.Misc, tab: str, name: str) -> None:
    """Save the top of the page and, when it scrolls, its bottom as ``*_alt``."""
    shot(root, name)
    canvas = find_scroll_canvas(tab if isinstance(tab, tk.Misc) else host.nametowidget(tab))
    if canvas is None or canvas.yview() == (0.0, 1.0):
        return
    canvas.yview_moveto(1.0)
    shot(root, f"{name}_alt")
    canvas.yview_moveto(0.0)


def _toplevels(root: tk.Tk) -> list[tk.Misc]:
    return [w for w in root.winfo_children() if w.winfo_class() == "Toplevel" and w.winfo_exists()]


def shot_dialog(root: tk.Tk, name: str, opener, close: bool = True, target=None) -> None:  # noqa: ANN001
    """Open a dialog, save a PNG of the new window and close it.

    The capture is scheduled before ``opener`` runs, so modal dialogs that wait
    inside their constructor are photographed and released as well. ``target``
    returns the window to capture when it is not a new child of ``root``.
    """
    global _failures
    before = {str(w) for w in _toplevels(root)}
    done: list[bool] = []

    def capture() -> None:
        global _failures
        if target is not None:
            window = target()
            new = [window] if window is not None and window.winfo_viewable() else []
        else:
            new = [w for w in _toplevels(root) if str(w) not in before and w.winfo_viewable()]
        if not new:
            if len(done) < 10:  # wait up to ~3 s for slow dialogs
                done.append(False)
                root.after(300, capture)
                return
            _failures += 1
            log(f"FAIL {name} (pencere acilmadi)")
            return
        dialog = new[-1]
        try:
            dialog.attributes("-topmost", True)
            dialog.lift()
            shot(dialog, name)
        except Exception:
            _failures += 1
            log(f"FAIL {name}\n{traceback.format_exc()}")
        if close:
            for window in new:
                window.destroy()
        done.append(True)

    root.after(700, capture)
    try:
        opener()
    except Exception:
        _failures += 1
        log(f"FAIL {name} (acilis)\n{traceback.format_exc()}")
    # Non-modal dialogs: keep the event loop running until the capture ran.
    deadline = time.time() + 6
    while not (done and done[-1]) and time.time() < deadline and len(done) <= 10:
        root.update()
        time.sleep(0.05)


def run_dialog_tour(app: YSHApplication) -> None:
    """Pipe formula view (from the result cards) and the main dialogs, using a fuel project."""
    window = app._main_window
    root = app._root
    window._create_project("Deneme diyalog", "", "", "fuel")
    window._show_family("fuel")
    host = window._page_host
    host.select(host._page_keys["pipe_design"])
    root.update()
    page = window._pipe_design_page
    page._fields["q"].set("20")
    page._fields["v"].set("1,5")
    page._calculate_diameter()
    page._source.set("manual")
    for key, value in (("da", "60,3"), ("pc", "10"), ("rp", "180"), ("c", "1")):
        page._fields[key].set(value)
    page._calculate_wall()
    root.update()
    shot(root, "10_boru_sonuc")
    formula_dialog = lambda: page._formula_panel._dialog  # noqa: E731
    shot_dialog(root, "11_boru_adim_adim_s", lambda: page._open_formula_step("pipe.wall"),
                close=False, target=formula_dialog)
    shot_dialog(root, "12_boru_adim_adim_D", lambda: page._open_formula_step("pipe.D"),
                close=False, target=formula_dialog)
    if page._formula_panel.expanded:
        page._formula_panel._close_dialog()
    for name, opener in (
        ("20_kutuphane_malzemeler", window._open_material_library),
        ("21_kutuphane_akiskanlar", window._open_fluid_library),
        ("22_kutuphane_boru_standartlari", window._open_pipe_size_library),
        ("23_kutuphane_sabitler", window._open_constants_library),
        ("24_kutuphane_korozyon", window._open_corrosion_allowance_circuit_library),
    ):
        shot_dialog(root, name, opener)
        window._library_window = None
    shot_dialog(root, "30_proje_ayarlari", window._open_system_context)
    shot_dialog(root, "31_gecmis", window._open_calculation_history)
    window._save_project()  # a clean project opens New Project without the save question
    shot_dialog(root, "33_yeni_proje", window._open_new_project)
    shot_dialog(root, "32_uyari_merkezi", window._open_warning_center)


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
                shot_page(root, host, tab, name)
            except Exception:
                _failures += 1
                log(f"FAIL {name}\n{traceback.format_exc()}")
    try:
        run_dialog_tour(app)
    except Exception:
        _failures += 1
        log(f"FAIL diyalog turu\n{traceback.format_exc()}")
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
    self.after(300_000, lambda: (log("ZAMAN ASIMI: 300 sn"), self.destroy()))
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
