"""Uygulamanın takılmasını ölçer: donma anlarında ana iş parçacığının hangi kodda olduğunu yazar.

Kullanım (depo kökünden, projenin venv'i ile):
    python YSH\\tools\\performans_olc.py --senaryo [--veri KLASOR] [rapor.txt]
        Uygulamayı kendisi sürer (sekmeler, Basma hesabı, formül paneli, tuş vuruşları, pencere boyutlandırma,
        boşta bekleme), her adımın süresini ve donmaları yazar. Dokunmayın; yaklaşık 1 dakika sürer.
    python YSH\\tools\\performans_olc.py --elle [--sure SN] [--veri KLASOR] [rapor.txt]
        Uygulamayı normal açar; siz kullanın (takıldığını gördüğünüz işlemleri yapın), pencereyi kapatınca
        (ya da --sure dolunca) rapor yazılır. Varsayılan kip budur.
    python YSH\\tools\\performans_olc.py --profil [--sure SN] [--veri KLASOR] [rapor.txt]
        cProfile ile işlev bazlı süre dökümü (uygulamayı 2-3 kat yavaşlatır; yalnızca sıralama için).
    python YSH\\tools\\performans_olc.py --teshis [--dpi-farkinda] [--veri KLASOR] [rapor.txt]
        Pencere boyutlandırmanın Tk içinde neden yavaş olduğunu arar: boş pencere taban çizgisi, <Configure> olay sayımı,
        bölge bölge gizleyerek hangi parçanın maliyeti taşıdığı, Hesapla'nın dağılım çubuğuyla/çubuksuz süresi.
        --dpi-farkinda: süreci DPI farkında başlatır (Windows'un pencereyi büyütmesi maliyeti etkiliyor mu diye).

Gerçek projeleriniz/ayarlarınız KULLANILMAZ: LOCALAPPDATA geçici bir klasöre (ya da --veri ile verdiğiniz
KOPYA klasöre) yönlendirilir; gerçek %LOCALAPPDATA% verilirse araç durur. Ölçüm uygulamanın kodunu değiştirmez.
"""
from __future__ import annotations

import argparse
import os
import platform
import sys
import tempfile
import time
import traceback
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "YSH"))
sys.path.insert(0, str(ROOT))

_parser = argparse.ArgumentParser(description="YSH performans ölçümü")
_parser.add_argument("rapor", nargs="?", default="performans_raporu.txt")
_kind = _parser.add_mutually_exclusive_group()
_kind.add_argument("--senaryo", action="store_true", help="otomatik senaryo")
_kind.add_argument("--elle", action="store_true", help="elle kullanım (varsayılan)")
_kind.add_argument("--profil", action="store_true", help="cProfile dökümü")
_kind.add_argument("--teshis", action="store_true", help="Tk içindeki boyutlandırma maliyetini ara")
_parser.add_argument("--dpi-farkinda", action="store_true", help="süreci DPI farkında başlat (yalnızca deney)")
_parser.add_argument("--veri", help="LOCALAPPDATA gibi davranacak KOPYA klasör (varsayılan: geçici boş klasör)")
_parser.add_argument("--sure", type=float, default=0.0, help="saniye sonra kendiliğinden kapat")
ARGS = _parser.parse_args()

_real = os.environ.get("LOCALAPPDATA", "")
if ARGS.veri:
    _data = Path(ARGS.veri).resolve()
    if _real and _data == Path(_real).resolve():
        raise SystemExit("--veri gerçek %LOCALAPPDATA% olamaz: bir KOPYA klasör verin.")
    if not _data.is_dir():
        raise SystemExit(f"--veri klasörü yok: {_data}")
    os.environ["LOCALAPPDATA"] = str(_data)
else:
    os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="ysh_perf_")

if ARGS.dpi_farkinda:  # must happen before the first window exists
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

import tkinter as tk  # noqa: E402
from tkinter import messagebox, ttk  # noqa: E402

from YSH.tools.performans_cekirdek import LagStats, StallSampler, StepResult, WheelLog, build_report  # noqa: E402

T_START = time.perf_counter()
from YSH.app import YSHApplication  # noqa: E402

T_IMPORTED = time.perf_counter()
BEAT_MS = 16

if ARGS.senaryo or ARGS.teshis:  # never block on a modal box while unattended
    for _name in ("showinfo", "showwarning", "showerror"):
        setattr(messagebox, _name, lambda *a, **k: "ok")
    for _name in ("askyesno", "askokcancel", "askretrycancel", "askyesnocancel"):
        setattr(messagebox, _name, lambda *a, **k: False)


def _count_widgets(widget: tk.Misc) -> int:
    return 1 + sum(_count_widgets(child) for child in widget.winfo_children())


def _gather_info(root: tk.Misc, started: dict[str, float]) -> dict[str, str]:
    info = {
        "Python": sys.version.split()[0],
        "Sistem": platform.platform(),
        "İşlemci": f"{platform.processor() or '?'} ({os.cpu_count()} mantıksal çekirdek)",
        "Tk": f"{root.tk.call('info', 'patchlevel')} (tkinter {tk.TkVersion})",
        "Ekran": f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}, Tk ölçeği {root.tk.call('tk', 'scaling')}",
        "Pencere": f"{root.winfo_width()}x{root.winfo_height()}",
        "Widget sayısı": str(_count_widgets(root)),
        "Açılış": ", ".join(f"{key} {value:.2f} sn" for key, value in started.items()),
    }
    try:
        import ctypes

        awareness = ctypes.c_int(-1)
        ctypes.windll.shcore.GetProcessDpiAwareness(0, ctypes.byref(awareness))
        names = {0: "DPI farkında değil (Windows pencereyi büyütür)", 1: "sistem DPI", 2: "monitör başına DPI"}
        info["DPI"] = f"{names.get(awareness.value, awareness.value)}, sistem DPI {ctypes.windll.user32.GetDpiForSystem()}"
    except Exception:
        pass
    return info


class Probe:
    """16 ms heartbeat on the Tk loop + the stall sampler; ``label`` says what the app was doing."""

    def __init__(self, root: tk.Misc, app: YSHApplication, auto_label: bool) -> None:
        self.root = root
        self.app = app
        self.auto_label = auto_label
        self.lag = LagStats()
        self.sampler = StallSampler()
        self.started: dict[str, float] = {"modüller": T_IMPORTED - T_START}
        self.info: dict[str, str] = {}
        self._t0 = time.perf_counter()
        self._last = self._t0
        self._beats = 0

    def start(self) -> None:
        self.started["pencere kurma"] = self._t0 - T_IMPORTED
        self.sampler.start()
        self.root.after(BEAT_MS, self._beat)
        self.root.after_idle(self._first_idle)
        self.root.after(2000, self._gather)

    def stop(self) -> float:
        self.sampler.stop()
        return time.perf_counter() - self._t0

    def _first_idle(self) -> None:
        self.started["ilk boşta"] = time.perf_counter() - T_START

    def _gather(self) -> None:
        try:
            self.info = _gather_info(self.root, self.started)
            self.root.after(20000, self._gather)
        except tk.TclError:
            pass

    def _tab_label(self) -> str:
        host = getattr(getattr(self.app, "_main_window", None), "_page_host", None)
        try:
            return str(host.tab(host.select(), "text")).strip() if host is not None else ""
        except Exception:
            return ""

    def _beat(self) -> None:
        now = time.perf_counter()
        gap_ms = (now - self._last) * 1000 - BEAT_MS
        self._last = now
        self.sampler.beat()
        self._beats += 1
        if self.auto_label and self._beats % 15 == 0:
            self.sampler.label = self._tab_label()
        self.lag.record(gap_ms, now - self._t0, self.sampler.label)
        try:
            self.root.after(BEAT_MS, self._beat)
        except tk.TclError:
            pass


def _settle(root: tk.Misc) -> None:
    for _ in range(3):
        root.update_idletasks()
        root.update()


def _wheel_step(frame, direction: int) -> None:  # noqa: ANN001
    """One classic wheel detent (+1 down, -1 up) through the page's own handler, as a real wheel event would reach it."""
    from types import SimpleNamespace

    was_active = frame._wheel_active
    frame._wheel_active = True
    try:
        frame.scroll_mousewheel(SimpleNamespace(delta=-120 * direction))
    finally:
        frame._wheel_active = was_active


class Scenario:
    def __init__(self, app: YSHApplication, probe: Probe) -> None:
        self.app, self.probe = app, probe
        self.root = app._root
        self.window = app._main_window
        self.steps: list[StepResult] = []
        self.idle: tuple[float, float] | None = None

    def step(self, name: str, action) -> None:  # noqa: ANN001
        self.probe.sampler.label = name
        started = time.perf_counter()
        error = ""
        try:
            action()
            _settle(self.root)
        except Exception:
            error = traceback.format_exc()
        self.steps.append(StepResult(name, (time.perf_counter() - started) * 1000, error=error))
        self.probe.sampler.label = ""

    def repeated(self, name: str, actions, prefix: str = "") -> None:  # noqa: ANN001
        """Time several small actions one by one (keystrokes, window sizes); report total, mean and worst."""
        self.probe.sampler.label = name
        times: list[float] = []
        error = ""
        for action in actions:
            started = time.perf_counter()
            try:
                action()
                _settle(self.root)
            except Exception:
                error = traceback.format_exc()
                break
            times.append((time.perf_counter() - started) * 1000)
        note = prefix + (f"{len(times)} adım, ortalama {sum(times) / len(times):.0f} ms, en büyük {max(times):.0f} ms" if times else "")
        self.steps.append(StepResult(name, sum(times), note=note, error=error))
        self.probe.sampler.label = ""

    def sweep(self, name: str) -> None:
        width, height = self.root.winfo_width(), self.root.winfo_height()
        deltas = (0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 270, 240, 210, 180, 150, 120, 90, 60, 30, 0)
        self.repeated(name, [lambda d=d: self.root.geometry(f"{width + d}x{height}") for d in deltas])

    def scrolling(self, name: str, key: str) -> None:
        """Ten wheel notches down and ten up on one page (what a mouse wheel does)."""
        host = self.window._page_host
        frame = host._page_keys[key]
        host.select(frame)
        _settle(self.root)
        top, bottom = frame.canvas.yview()
        actions = [lambda: _wheel_step(frame, 1)] * 10 + [lambda: _wheel_step(frame, -1)] * 10
        self.repeated(name, actions, prefix=f"sayfanın görünen oranı {bottom - top:.2f}; ")

    def typing(self, name: str, variable) -> None:  # noqa: ANN001
        self.repeated(name, [lambda text=text: variable.set(text) for text in ("2", "21", "213", "2135", "21355", "213550")])

    def basma(self) -> None:
        host = self.window._page_host
        page = self.window._pages["discharge_head_loss"]
        self.step("Basma sekmesine geç", lambda: host.select(host._page_keys["discharge_head_loss"]))

        def fill() -> None:
            page._source_mode = "manual"
            page._source.set(self.window._translate("message.manual_source"))
            page._set_source_mode(reset_value=False)
            for key, value in dict(d="100", q="20", nu="4", l="10", k=".015", h="12").items():
                page._fields[key].set(value)

        self.step("Basma: elle kaynak, girdileri yaz", fill)
        self.step("Basma: Hesapla (formül kapalı)", page._calculate)
        self.step("Basma: formül panelini aç", page._formula_panel.toggle)
        self.step("Basma: bir girdiyi değiştir (formül açık)", lambda: page._fields["q"].set("21"))
        self.step("Basma: Hesapla (formül açık)", page._calculate)
        self.typing("Basma: tuş vuruşları (formül açık)", page._fields["q"])
        self.step("Basma: formül panelini kapat", page._formula_panel.toggle)
        self.typing("Basma: tuş vuruşları (formül kapalı)", page._fields["q"])
        self.sweep("Basma: pencereyi boyutlandır")
        self.scrolling("Basma: kaydırma (10 aşağı, 10 yukarı)", "discharge_head_loss")

    def run(self) -> None:
        window, root = self.window, self.root
        self.step("proje oluştur (yakıt)", lambda: (window._create_project(f"Perf {uuid4().hex[:6]}", "", "", "fuel"), window._show_family("fuel")))
        host = window._page_host
        for key in list(host._page_keys):
            for visit in (1, 2):
                self.step(f"sekme '{key}' ({visit}. gösterim)", lambda k=key: host.select(host._page_keys[k]))
        try:
            self.basma()
        except Exception:
            self.steps.append(StepResult("Basma bölümü", 0.0, error=traceback.format_exc()))
        if "pipe_design" in host._page_keys:
            self.step("Boru Tasarımı sekmesine geç", lambda: host.select(host._page_keys["pipe_design"]))
            self.sweep("Boru Tasarımı: pencereyi boyutlandır")
            self.scrolling("Boru Tasarımı: kaydırma (10 aşağı, 10 yukarı)", "pipe_design")
        self.step("5 proje daha ekle", lambda: [window._create_project(f"Perf {uuid4().hex[:6]}", "", "", "fuel") for _ in range(5)])
        cpu0, wall0 = time.process_time(), time.perf_counter()
        self.probe.sampler.label = "boşta bekleme"
        while time.perf_counter() - wall0 < 8.0:
            root.update()
            time.sleep(0.02)
        self.idle = (time.process_time() - cpu0, time.perf_counter() - wall0)
        self.probe.sampler.label = ""


def _hide(widget: tk.Misc):  # noqa: ANN202
    """Take a widget out of its layout and return the function that puts it back (None when it cannot be hidden)."""
    manager = widget.winfo_manager()
    if manager == "grid":
        widget.grid_remove()
        return widget.grid
    if manager == "pack":
        info = {("in_" if key == "in" else key): value for key, value in widget.pack_info().items()}
        widget.pack_forget()
        return lambda: widget.pack(**info)
    if manager == "place":
        info = {("in_" if key == "in" else key): value for key, value in widget.place_info().items()}
        widget.place_forget()
        return lambda: widget.place(**info)
    if manager == "canvas":
        canvas = widget.master
        for item in canvas.find_all():
            if canvas.type(item) == "window" and str(canvas.itemcget(item, "window")) == str(widget):
                canvas.itemconfigure(item, state="hidden")
                return lambda: canvas.itemconfigure(item, state="normal")
    return None


class Diagnosis:
    """Where does a window resize spend its time inside Tk? Control windows, event counts, and hide-and-time bisection."""

    def __init__(self, app: YSHApplication, probe: Probe) -> None:
        self.app, self.probe = app, probe
        self.root = app._root
        self.window = app._main_window
        self.lines: list[str] = []
        self.events: dict[str, int] = {}
        self.counting = False

    def log(self, text: str = "") -> None:
        self.lines.append(text)
        print(text)

    def resize_times(self, widget: tk.Misc | None = None, steps: int = 4) -> list[float]:
        target = widget or self.root
        width, height = target.winfo_width(), target.winfo_height()
        times: list[float] = []
        for delta in (30, 60, 30, 0)[:steps]:
            started = time.perf_counter()
            target.geometry(f"{width + delta}x{height}")
            _settle(self.root)
            times.append((time.perf_counter() - started) * 1000)
        target.geometry(f"{width}x{height}")  # else the window grows from call to call until the screen stops it
        _settle(self.root)
        return times

    def baseline(self, widgets: int) -> None:
        top = tk.Toplevel(self.root)
        top.geometry("1422x825+40+40")
        frame = ttk.Frame(top)
        frame.pack(fill="both", expand=True)
        for index in range(widgets):
            ttk.Label(frame, text=f"Etiket {index} uzunca bir metin").grid(row=index // 12, column=index % 12, padx=2, pady=2)
        _settle(self.root)
        times = self.resize_times(top, 4)
        top.destroy()
        _settle(self.root)
        self.log(f"  Boş pencere, {widgets} etiketle: ortalama {sum(times) / len(times):.0f} ms, en büyük {max(times):.0f} ms")

    def census(self, action=None, label: str = "boyutlandırma") -> None:  # noqa: ANN001
        def count(event: tk.Event) -> None:
            if not self.counting:
                return
            try:
                key = f"{event.widget.winfo_class()}"
            except Exception:
                key = "?"
            self.events[key] = self.events.get(key, 0) + 1
            self.events["(toplam)"] = self.events.get("(toplam)", 0) + 1

        self.root.bind_all("<Configure>", count, add="+")
        self.events.clear()
        self.counting = True
        times = action() if action is not None else self.resize_times(steps=4)
        self.counting = False
        total = self.events.get("(toplam)", 0)
        self.log(f"  {len(times)} {label} adımında toplam {total} <Configure> olayı (adım başına {total / len(times):.0f}); süre ortalama {sum(times) / len(times):.0f} ms")
        ranked = sorted(((n, key) for key, n in self.events.items() if key != "(toplam)"), reverse=True)[:10]
        self.log("  En çok olay alan öğe sınıfları: " + ", ".join(f"{key} {n}" for n, key in ranked))

    def scroll_times(self, frame, notches: int = 10) -> list[float]:  # noqa: ANN001
        times: list[float] = []
        for direction in [1] * notches + [-1] * notches:
            started = time.perf_counter()
            _wheel_step(frame, direction)
            _settle(self.root)
            times.append((time.perf_counter() - started) * 1000)
        return times

    def _line(self, text: str, times: list[float]) -> float:
        mean = sum(times) / len(times)
        self.log(f"  {text}: ortalama {mean:.0f} ms, en büyük {max(times):.0f} ms ({len(times)} adım)")
        return mean

    @staticmethod
    def _image_widgets(widget: tk.Misc) -> tuple[list[tk.Misc], list[tk.Misc]]:
        """(rounded buttons, other widgets) that currently show a picture."""
        buttons: list[tk.Misc] = []
        others: list[tk.Misc] = []
        for child in widget.winfo_children():
            try:
                shown = str(child.cget("image"))
            except tk.TclError:
                shown = ""
            if shown:
                (buttons if hasattr(child, "_surface_images") else others).append(child)
            nested = Diagnosis._image_widgets(child)
            buttons += nested[0]
            others += nested[1]
        return buttons, others

    def scrolling(self, label: str, key: str) -> None:
        host = self.window._page_host
        frame = host._page_keys[key]
        host.select(frame)
        _settle(self.root)
        canvas, content = frame.canvas, frame.content
        top, bottom = canvas.yview()
        self.log(f"  {label}: sayfanın görünen oranı {bottom - top:.2f} (1,00 = kaydırılacak yer yok); sayfada {self._count(content)} öğe")
        if bottom - top >= 0.999:
            self.log("    Bu sayfa pencereye sığıyor; kaydırma ölçülemez.")
            return
        base = self._line("    kaydırma, olduğu gibi", self.scroll_times(frame))
        self.census(lambda: self.scroll_times(frame, 5), "kaydırma")
        content.unbind("<Configure>")
        try:
            self._line("    içerik <Configure> işleyicisi kapalıyken", self.scroll_times(frame))
        finally:
            content.bind("<Configure>", frame._update_scrollregion)
        buttons, others = self._image_widgets(content)
        for name, group in (("yuvarlak düğme resimleri kapalıyken", buttons), ("diğer resimler kapalıyken", others), ("tüm resimler kapalıyken", buttons + others)):
            saved: list[tuple[tk.Misc, object]] = []
            try:
                for widget in group:
                    saved.append((widget, widget.cget("image")))
                    widget.configure(image="")
                _settle(self.root)
                self._line(f"    {name} ({len(group)} öğe)", self.scroll_times(frame))
            finally:
                for widget, original in saved:
                    try:
                        widget.configure(image=original)
                    except tk.TclError:
                        pass
                _settle(self.root)
        self.log(f"    (olduğu gibi: {base:.0f} ms/adım; düğmeler resimsiz küçülür, yani bu bir deneydir)")

    def scroll_baseline(self, labels: int) -> None:
        from ui.widgets.scrollable_frame import ScrollableFrame

        top = tk.Toplevel(self.root)
        top.geometry("1100x700+60+60")
        frame = ScrollableFrame(top)
        frame.pack(fill="both", expand=True)
        for index in range(labels):
            ttk.Label(frame.content, text=f"Satır {index}: kaydırma deneyi için uzunca bir metin").grid(row=index // 3, column=index % 3, padx=4, pady=2, sticky="w")
        frame.set_wheel_active(True)
        _settle(self.root)
        self._line(f"  Boş pencerede {labels} etiketli aynı ScrollableFrame", self.scroll_times(frame))
        top.destroy()
        _settle(self.root)

    def descend(self, widget: tk.Misc, base_ms: float, depth: int = 0) -> None:
        if isinstance(widget, ttk.Notebook):
            try:
                widget = widget.nametowidget(widget.select())
            except Exception:
                return
        kids = [kid for kid in widget.winfo_children() if kid.winfo_ismapped() and kid.winfo_manager() in ("grid", "pack", "place", "canvas")]
        found: list[tuple[float, tk.Misc]] = []
        for kid in kids:
            try:
                restore = _hide(kid)
                if restore is None:
                    continue
                try:
                    _settle(self.root)
                    times = self.resize_times(steps=3)
                finally:
                    restore()
                    _settle(self.root)
            except Exception:
                self.log("  (bir bölge denenemedi: " + traceback.format_exc().strip().splitlines()[-1] + ")")
                continue
            found.append((base_ms - sum(times) / len(times), kid))
        found.sort(key=lambda item: item[0], reverse=True)
        indent = "  " * (depth + 1)
        for saved, kid in found[:6]:
            self.log(f"{indent}{saved:+7.0f} ms  gizlenince  {kid.winfo_class()} {kid}  ({kid.winfo_width()}x{kid.winfo_height()}, {self._count(kid)} öğe)")
        if found and found[0][0] > 0.15 * base_ms and depth < 5:
            self.descend(found[0][1], base_ms, depth + 1)

    @staticmethod
    def _count(widget: tk.Misc) -> int:
        return 1 + sum(Diagnosis._count(child) for child in widget.winfo_children())

    def calculate_with_and_without_bar(self, page) -> None:  # noqa: ANN001
        bar = getattr(page, "_head_breakdown", None)
        if bar is None:
            return
        real = bar.set_shares
        results: dict[str, list[float]] = {"çubuklu": [], "çubuksuz": []}
        for _ in range(3):
            for name in ("çubuklu", "çubuksuz"):
                bar.set_shares = real if name == "çubuklu" else (lambda shares: None)
                page._invalidate_result()
                _settle(self.root)
                started = time.perf_counter()
                page._calculate()
                _settle(self.root)
                results[name].append((time.perf_counter() - started) * 1000)
        bar.set_shares = real
        for name, values in results.items():
            self.log(f"  Hesapla ({name}): " + ", ".join(f"{value:.0f}" for value in values) + " ms")

    def run(self) -> None:
        window, root = self.window, self.root
        self.log("TEŞHİS: pencere boyutlandırma ve Hesapla")
        self.log("")
        self.log("1) Taban çizgisi: aynı bilgisayarda hiç uygulama içeriği olmayan pencere")
        self.baseline(0)
        self.baseline(700)
        window._create_project(f"Perf {uuid4().hex[:6]}", "", "", "fuel")
        window._show_family("fuel")
        host = window._page_host
        page = window._pages["discharge_head_loss"]
        host.select(host._page_keys["discharge_head_loss"])
        page._source_mode = "manual"
        page._source.set(window._translate("message.manual_source"))
        page._set_source_mode(reset_value=False)
        for key, value in dict(d="100", q="20", nu="4", l="10", k=".015", h="12").items():
            page._fields[key].set(value)
        page._calculate()
        _settle(root)
        times = self.resize_times(steps=4)
        base_ms = sum(times) / len(times)
        self.log("")
        self.log(f"2) Uygulama, Basma sekmesi, sonuç görünürken: boyutlandırma ortalama {base_ms:.0f} ms, en büyük {max(times):.0f} ms, toplam {self._count(root)} öğe")
        self.log("")
        self.log("3) <Configure> olayları (boyutlandırma sırasında kaç öğe haberdar ediliyor)")
        self.census()
        self.log("")
        self.log("4) Bölge bölge gizleyip boyutlandırma süresi (kazanç = gizlenince ne kadar ms azaldı; en çok kazandıran bölgeye inilir)")
        self.descend(root, base_ms)
        self.log("")
        self.log("5) Hesapla, dağılım çubuğuyla ve çubuksuz (formül kapalı)")
        self.calculate_with_and_without_bar(page)
        self.log("")
        self.log("6) Kaydırma (fare tekerleği: 10 adım aşağı, 10 yukarı)")
        self.scroll_baseline(300)
        self.scrolling("Basma", "discharge_head_loss")
        if "pipe_design" in host._page_keys:
            self.scrolling("Boru Tasarımı", "pipe_design")
        self.log("")
        self.log(f"ttk teması: {ttk.Style(root).theme_use()}; windowingsystem: {root.tk.call('tk', 'windowingsystem')}")


_original_mainloop = tk.Tk.mainloop
_STATE: dict[str, object] = {}


def _patched_mainloop(self, *args, **kwargs):  # noqa: ANN001
    app = _STATE["app"]
    if ARGS.profil:
        if ARGS.sure:
            self.after(int(ARGS.sure * 1000), self.destroy)
        return _original_mainloop(self, *args, **kwargs)
    probe = Probe(self, app, auto_label=not (ARGS.senaryo or ARGS.teshis))  # type: ignore[arg-type]
    _STATE["probe"] = probe
    probe.start()
    if ARGS.teshis:
        def go_diagnosis() -> None:
            diagnosis = Diagnosis(app, probe)  # type: ignore[arg-type]
            _STATE["diagnosis"] = diagnosis
            try:
                diagnosis.run()
            except Exception:
                diagnosis.lines.append("HATA\n" + traceback.format_exc())
            finally:
                try:
                    probe.info = _gather_info(self, probe.started)
                except Exception:
                    pass
                self.destroy()

        self.after(1500, go_diagnosis)
        self.after(420_000, lambda: self.destroy())  # safety stop
    elif ARGS.senaryo:
        def go() -> None:
            scenario = Scenario(app, probe)  # type: ignore[arg-type]
            _STATE["scenario"] = scenario
            try:
                scenario.run()
            except Exception:
                scenario.steps.append(StepResult("senaryo", 0.0, error=traceback.format_exc()))
            finally:
                try:
                    probe.info = _gather_info(self, probe.started)
                except Exception:
                    pass
                self.destroy()

        self.after(1500, go)
        self.after(240_000, lambda: self.destroy())  # safety stop
    elif ARGS.sure:
        self.after(int(ARGS.sure * 1000), self.destroy)
    return _original_mainloop(self, *args, **kwargs)


def _install_wheel_log(log: WheelLog) -> None:
    """Record each wheel event that reaches the visible page and how long the screen took to follow it."""
    from ui.widgets.scrollable_frame import ScrollableFrame

    original = ScrollableFrame.scroll_mousewheel

    def logged(self, event):  # noqa: ANN001, ANN202
        if not self._wheel_active:
            return original(self, event)
        started = time.perf_counter()
        result = original(self, event)
        index = log.record(started - T_START, float(getattr(event, "delta", 0)), (time.perf_counter() - started) * 1000)
        self.after_idle(lambda: log.settle(index, (time.perf_counter() - started) * 1000))
        return result

    ScrollableFrame.scroll_mousewheel = logged  # type: ignore[method-assign]


def _write(text: str) -> None:
    path = Path(ARGS.rapor).resolve()
    path.write_text(text, encoding="utf-8")
    print(text)
    print(f"Rapor yazıldı: {path}")


def main() -> None:
    tk.Tk.mainloop = _patched_mainloop  # type: ignore[assignment]
    wheel = WheelLog()
    if not (ARGS.senaryo or ARGS.teshis or ARGS.profil):
        _install_wheel_log(wheel)
    application = YSHApplication()
    _STATE["app"] = application
    print(f"Geçici/kopya veri klasörü: {os.environ['LOCALAPPDATA']}")
    if ARGS.profil:
        import cProfile
        import io
        import pstats

        profile = cProfile.Profile()
        profile.enable()
        try:
            application.run()
        finally:
            profile.disable()
        buffer = io.StringIO()
        stats = pstats.Stats(profile, stream=buffer)
        buffer.write("cProfile — kendi süresine göre ilk 30\n")
        stats.sort_stats("tottime").print_stats(30)
        buffer.write("\ncProfile — uygulama kodu, toplam süreye göre ilk 40\n")
        stats.sort_stats("cumulative").print_stats("YSH", 40)
        _write(buffer.getvalue())
        return
    print("Uygulama açılıyor… " + ("Senaryo/teşhis otomatik çalışır, dokunmayın." if ARGS.senaryo or ARGS.teshis else "Kullanın; kapatınca rapor yazılır."))
    application.run()
    probe: Probe = _STATE["probe"]  # type: ignore[assignment]
    total = probe.stop()
    scenario: Scenario | None = _STATE.get("scenario")  # type: ignore[assignment]
    diagnosis: Diagnosis | None = _STATE.get("diagnosis")  # type: ignore[assignment]
    prefix = "\n".join(diagnosis.lines) + "\n\n" if diagnosis else ""
    if wheel.count:
        prefix = "\n".join(wheel.lines()) + "\n\n" + prefix
    _write(prefix + build_report(
        probe.info or {"Not": "Pencere 2 sn dolmadan kapandı; sistem bilgisi toplanamadı"},
        probe.lag, probe.sampler,
        scenario.steps if scenario else [], scenario.idle if scenario else None, total,
    ))


if __name__ == "__main__":
    main()
