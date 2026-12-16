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

import tkinter as tk  # noqa: E402
from tkinter import messagebox  # noqa: E402

from YSH.tools.performans_cekirdek import LagStats, StallSampler, StepResult, build_report  # noqa: E402

T_START = time.perf_counter()
from YSH.app import YSHApplication  # noqa: E402

T_IMPORTED = time.perf_counter()
BEAT_MS = 16

if ARGS.senaryo:  # never block on a modal box while unattended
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

    def repeated(self, name: str, actions) -> None:  # noqa: ANN001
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
        note = f"{len(times)} adım, ortalama {sum(times) / len(times):.0f} ms, en büyük {max(times):.0f} ms" if times else ""
        self.steps.append(StepResult(name, sum(times), note=note, error=error))
        self.probe.sampler.label = ""

    def sweep(self, name: str) -> None:
        width, height = self.root.winfo_width(), self.root.winfo_height()
        deltas = (0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 270, 240, 210, 180, 150, 120, 90, 60, 30, 0)
        self.repeated(name, [lambda d=d: self.root.geometry(f"{width + d}x{height}") for d in deltas])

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
        self.step("5 proje daha ekle", lambda: [window._create_project(f"Perf {uuid4().hex[:6]}", "", "", "fuel") for _ in range(5)])
        cpu0, wall0 = time.process_time(), time.perf_counter()
        self.probe.sampler.label = "boşta bekleme"
        while time.perf_counter() - wall0 < 8.0:
            root.update()
            time.sleep(0.02)
        self.idle = (time.process_time() - cpu0, time.perf_counter() - wall0)
        self.probe.sampler.label = ""


_original_mainloop = tk.Tk.mainloop
_STATE: dict[str, object] = {}


def _patched_mainloop(self, *args, **kwargs):  # noqa: ANN001
    app = _STATE["app"]
    if ARGS.profil:
        if ARGS.sure:
            self.after(int(ARGS.sure * 1000), self.destroy)
        return _original_mainloop(self, *args, **kwargs)
    probe = Probe(self, app, auto_label=not ARGS.senaryo)  # type: ignore[arg-type]
    _STATE["probe"] = probe
    probe.start()
    if ARGS.senaryo:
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


def _write(text: str) -> None:
    path = Path(ARGS.rapor).resolve()
    path.write_text(text, encoding="utf-8")
    print(text)
    print(f"Rapor yazıldı: {path}")


def main() -> None:
    tk.Tk.mainloop = _patched_mainloop  # type: ignore[assignment]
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
    print("Uygulama açılıyor… " + ("Senaryo otomatik çalışır, dokunmayın." if ARGS.senaryo else "Kullanın; kapatınca rapor yazılır."))
    application.run()
    probe: Probe = _STATE["probe"]  # type: ignore[assignment]
    total = probe.stop()
    scenario: Scenario | None = _STATE.get("scenario")  # type: ignore[assignment]
    _write(build_report(
        probe.info or {"Not": "Pencere 2 sn dolmadan kapandı; sistem bilgisi toplanamadı"},
        probe.lag, probe.sampler,
        scenario.steps if scenario else [], scenario.idle if scenario else None, total,
    ))


if __name__ == "__main__":
    main()
