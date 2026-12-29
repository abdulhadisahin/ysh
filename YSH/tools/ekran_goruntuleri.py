"""Open the real app with a throw-away data folder and save a PNG of every tab.

Usage (from the repository root, with the project's venv):
    python YSH\\tools\\ekran_goruntuleri.py [cikti_klasoru]
    python YSH\\tools\\ekran_goruntuleri.py --kilavuz [cikti_klasoru]

Without options every tab, its scrolled bottom (*_alt) and the main dialogs are
saved, with rapor.txt (default folder: ekran_goruntuleri). With --kilavuz only the
PNGs docs/KULLANIM_KILAVUZU.md links to are saved (default folder: docs/ekranlar),
and no rapor.txt is written; a linked image that could not be made is a failure.

Your real projects/settings are NOT touched: LOCALAPPDATA is redirected to a
temporary folder. Needs Pillow (ImageGrab). Do not move the mouse or cover the
window while it runs (about 30-60 seconds).

Ana pencere ekranın alt şeridine uzanmaz; etkinleştirilmemiş Windows'un filigranı görüntüye girmez.
"""
from __future__ import annotations

import os
import re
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

MANUAL_ONLY = "--kilavuz" in sys.argv[1:]  # only the user manual's images, no rapor.txt
_POSITIONAL = [arg for arg in sys.argv[1:] if arg != "--kilavuz"]
if any(arg.startswith("--") for arg in _POSITIONAL):
    print("Kullanim: python YSH\\tools\\ekran_goruntuleri.py [--kilavuz] [cikti_klasoru]")
    raise SystemExit(2)
MANUAL = ROOT / "docs" / "KULLANIM_KILAVUZU.md"
_DEFAULT_OUT = ROOT / "docs" / "ekranlar" if MANUAL_ONLY else Path("ekran_goruntuleri")
OUT = Path(_POSITIONAL[0] if _POSITIONAL else _DEFAULT_OUT).resolve()
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "rapor.txt"
_lines: list[str] = []
# --kilavuz: names (without .png) of every "ekranlar/....png" the user manual links to.
WANTED = (frozenset(re.findall(r"ekranlar/([^)\s]+?)\.png", MANUAL.read_text(encoding="utf-8")))
          if MANUAL_ONLY else None)
_saved: set[str] = set()


def log(message: str) -> None:
    print(message)
    _lines.append(message)
    if not MANUAL_ONLY:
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

FAMILY_TITLES = {"fuel": "Yakıt", "seawater": "Deniz Suyu", "fire": "Yangın"}  # shown in the project list
FAMILY_NAMES = {"fuel": "yakit", "seawater": "deniz_suyu", "fire": "yangin"}
_failures = 0


def _settle(root: tk.Misc) -> None:
    root.update_idletasks()
    root.update()
    time.sleep(0.4)
    root.update()


def _save(image, name: str) -> None:  # noqa: ANN001
    """Write ``name``.png; with --kilavuz only the images the user manual links to."""
    if WANTED is not None and name not in WANTED:
        log(f"--   {name} (kilavuzda yok, kaydedilmedi)")
        return
    path = OUT / f"{name}.png"
    image.save(path)
    _saved.add(name)
    log(f"OK   {path.name}")


def _grab(box: tuple[int, int, int, int], name: str) -> None:
    _save(ImageGrab.grab(bbox=box), name)


def shot(root: tk.Tk, name: str) -> None:
    _settle(root)
    x, y = root.winfo_rootx(), root.winfo_rooty()
    _grab((x, y, x + root.winfo_width(), y + root.winfo_height()), name)


def scroll_into_view(root: tk.Misc, canvas: tk.Canvas, widget: tk.Misc, offset: int = 12) -> None:
    """Scroll ``canvas`` so ``widget`` starts ``offset`` pixels below the canvas top."""
    canvas.yview_moveto(0.0)
    _settle(root)
    top = widget.winfo_rooty() - canvas.winfo_rooty() + canvas.canvasy(0)
    region = canvas.bbox("all")
    total = (region[3] - region[1]) if region else 1
    canvas.yview_moveto(max(0.0, (top - offset) / max(total, 1)))


WATERMARK_STRIP = 190  # bottom of the screen (an unactivated Windows draws its notice there)


def shot_section(root: tk.Misc, canvas: tk.Canvas, top: tk.Misc, bottom: tk.Misc,
                 frame: tk.Misc, name: str, pad: int = 8) -> None:
    """Save one page section, from ``top``'s top edge to ``bottom``'s bottom edge, ``frame`` wide.

    A section taller than the visible part of the page is stitched from several
    scroll positions, so nothing is cut off; the screen's bottom strip is skipped.
    """
    from PIL import Image

    scroll_into_view(root, canvas, top, offset=pad + 4)
    _settle(root)
    view_top = canvas.winfo_rooty()
    view_bottom = min(view_top + canvas.winfo_height(), root.winfo_screenheight() - WATERMARK_STRIP)
    x0 = max(frame.winfo_rootx() - pad, canvas.winfo_rootx())
    x1 = min(frame.winfo_rootx() + frame.winfo_width() + pad, canvas.winfo_rootx() + canvas.winfo_width())
    height = bottom.winfo_rooty() + bottom.winfo_height() - top.winfo_rooty() + 2 * pad
    image = Image.new("RGB", (x1 - x0, height), "white")
    covered = 0
    for _ in range(8):
        region_top = top.winfo_rooty() - pad
        y_a = max(region_top + covered, view_top)
        y_b = min(region_top + height, view_bottom)
        if y_b > y_a:
            image.paste(ImageGrab.grab(bbox=(x0, y_a, x1, y_b)), (0, y_a - region_top))
            covered = max(covered, y_b - region_top)
        if covered >= height:
            break
        # Bring the first missing row (minus a small overlap) to the top of the view.
        target = canvas.canvasy(0) + (region_top + covered - 20 - view_top)
        region = canvas.bbox("all")
        canvas.yview_moveto(max(0.0, target / max((region[3] - region[1]) if region else 1, 1)))
        _settle(root)
        if top.winfo_rooty() - pad == region_top:  # the page cannot scroll further
            break
    if covered < height:
        log(f"UYARI {name}: bolumun yalnizca {covered}/{height} pikseli alinabildi")
    _save(image.crop((0, 0, x1 - x0, max(covered, 1))), name)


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


def run_cuni_tour(app: YSHApplication) -> None:
    """Seawater project, Pipe Design: CuNi10Fe1Mn's wall inputs, then calculated (da 159, pc 8 bar)."""
    global _failures
    window = app._main_window
    root = app._root
    window._create_project("Deneme CuNi", "", "", "seawater")
    window._show_family("seawater")
    host = window._page_host
    tab = host._page_keys["pipe_design"]
    host.select(tab)
    root.update()
    page = window._pipe_design_page
    page._source_box.current(0)  # material library, not manual
    page._set_source_mode()
    cuni = next((label for label in page._material_ids if "CW352H" in label), None)
    if cuni is None:
        _failures += 1
        log("FAIL 13_boru_cuni (CuNi10Fe1Mn, CW352H listede yok)")
        return
    page._material.set(cuni)
    page._load_selected_material()
    page._wall_advanced.expand()  # the manual shows every wall input, so open "Gelişmiş"
    label = page._field_labels["rp"][0].cget("text")
    log(f"     CuNi satiri: '{label}' = {page._rp_entry.get()}")
    canvas = find_scroll_canvas(host.nametowidget(tab))
    # Wall inputs only (heading to the Calculate button), then inputs with the result card.
    shot_section(root, canvas, page._wall_stage_label, page._wall_action_row,
                 page._wall_inputs, "13_boru_cuni")
    page._fields["da"].set("159")
    page._fields["pc"].set("8")
    page._calculate_wall()
    log(f"     Hesap mesaji: {page._message.get()}")
    shot_section(root, canvas, page._wall_stage_label, page._wall_inputs,
                 page._wall_inputs, "13_boru_cuni_sonuc")
    canvas.yview_moveto(0.0)


def run_dialog_tour(app: YSHApplication) -> None:
    """Pipe formula view (from the result cards) and the main dialogs, using a fuel project.

    The pipe values are the user manual's worked example (section 2, steps 3 and 4):
    Q 120 m3/h, V 2,0 m/s; AISI 316L from the library, da 168,3 mm, 16 bar, safety
    factor 1,8, weld factor 1,0, corrosion 1 mm, bend radius 3D.
    """
    global _failures
    window = app._main_window
    root = app._root
    window._create_project("Deneme diyalog", "", "", "fuel")
    window._show_family("fuel")
    host = window._page_host
    tab = host._page_keys["pipe_design"]
    host.select(tab)
    root.update()
    page = window._pipe_design_page
    page._fields["q"].set("120")
    page._fields["v"].set("2,0")
    page._calculate_diameter()
    d = page._diameter_result
    log(f"     Cap: teorik {d.get('diameter_mm')} mm, onerilen {d.get('recommended_dn')}, "
        f"dis {d.get('recommended_outside_diameter_mm')} mm, ic {d.get('recommended_inside_diameter_mm')} mm")
    page._source_box.current(0)  # material library, not manual
    page._set_source_mode()
    candidates = [label for label in page._material_ids if "316L" in label]
    log(f"     316L adaylari: {candidates}")
    if not candidates:
        _failures += 1
        log("FAIL 10_boru_sonuc (316L malzeme listesinde yok)")
        return
    page._material.set(next((label for label in candidates if "AISI 316L" in label), candidates[0]))
    page._load_selected_material()
    page._wall_advanced.expand()  # the manual shows every wall input, so open "Gelişmiş"
    for key, value in (("da", "168,3"), ("pc", "16"), ("sf", "1,8"), ("wf", "1,0"), ("c", "1")):
        page._fields[key].set(value)
    # Bend radius chosen from the drop-down, as a user does.
    page._bend_mode_box.set(next(label for label, code in page._bend_mode_codes.items() if code == "D3"))
    page._on_bend_mode_selected()
    page._calculate_wall()
    root.update()
    w = page._wall_result
    log(f"     Malzeme: {page._material.get()}, Rp0,2 {page._fields['rp'].get()}, R {page._fields['r'].get()}")
    log(f"     Et: sigma_izin {w.get('allowable_stress_mpa')} MPa, temel {w.get('base_wall_thickness_mm')} mm, "
        f"bukme {w.get('bend_allowance_mm')} mm, korozyon {w.get('corrosion_allowance_mm')} mm, "
        f"gereken {w.get('final_wall_thickness_mm')} mm")
    log(f"     Hesap mesaji: {page._message.get()}")
    # Section 2 only: wall inputs and the wall-thickness result card with its Formula button.
    canvas = find_scroll_canvas(host.nametowidget(tab))
    shot_section(root, canvas, page._wall_stage_label, page._wall_inputs,
                 page._wall_inputs, "10_boru_sonuc")
    canvas.yview_moveto(0.0)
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
    shot_dialog(root, "32_hesap_kabulleri", window._open_assumptions)
    window._assumptions_dialog = None  # the shot closed the window itself
    window._save_project()  # a clean project opens New Project without the save question
    shot_dialog(root, "33_yeni_proje", window._open_new_project)


def fit_above_watermark(root: tk.Tk) -> None:
    """Screen-wide normal window whose client area ends WATERMARK_STRIP above the screen bottom.

    Windows keeps an invisible resize border left of the client area, so the window is
    moved left by that border: the client area then starts at x = 0, screen wide.
    """
    global _failures
    width, screen_height = root.winfo_screenwidth(), root.winfo_screenheight()
    bottom = screen_height - WATERMARK_STRIP
    root.state("normal")
    root.geometry(f"{width}x600+0+0")
    _settle(root)
    for _ in range(3):
        # Client-area offsets inside the window frame (invisible border; title bar and menu).
        # Read against the frame position, they do not depend on where the window is yet.
        border = root.winfo_rootx() - root.winfo_x()
        top = root.winfo_rooty() - root.winfo_y()
        root.geometry(f"{width}x{bottom - top}+{-border}+0")
        _settle(root)
        if root.winfo_rootx() == 0 and root.winfo_rooty() + root.winfo_height() == bottom:
            break
    else:
        _failures += 1
        log("FAIL pencere ekranin alt seridinin ustune yerlestirilemedi")
    log(f"     Pencere: {root.winfo_width()}x{root.winfo_height()}, istemci alani "
        f"x {root.winfo_rootx()}-{root.winfo_rootx() + root.winfo_width()}, "
        f"y {root.winfo_rooty()}-{root.winfo_rooty() + root.winfo_height()} "
        f"(ekran {width}x{root.winfo_screenheight()}, alt serit {WATERMARK_STRIP})")


def run_tour(app: YSHApplication) -> None:
    global _failures
    window = app._main_window
    root = app._root
    fit_above_watermark(root)
    root.lift()
    root.attributes("-topmost", True)
    root.update()
    shot(root, "00_acilis")
    for number, family in enumerate(FAMILIES, start=1):
        try:
            window._create_project(f"Deneme {FAMILY_TITLES[family]}", "", "", family)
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
        run_cuni_tour(app)
    except Exception:
        _failures += 1
        log(f"FAIL CuNi turu\n{traceback.format_exc()}")
    try:
        run_dialog_tour(app)
    except Exception:
        _failures += 1
        log(f"FAIL diyalog turu\n{traceback.format_exc()}")
    if WANTED is not None:
        for name in sorted(WANTED - _saved):
            _failures += 1
            log(f"FAIL {name} (kilavuzun bagladigi goruntu uretilemedi)")
        log(f"Kilavuz goruntuleri: {len(_saved)}/{len(WANTED)}")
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
