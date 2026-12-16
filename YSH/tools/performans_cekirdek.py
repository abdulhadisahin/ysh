"""Performans ölçüm aracının Tk'ya bağlı olmayan kısmı: donma örnekleyici, gecikme istatistiği, yazılı rapor.

``performans_olc.py`` uygulamayı çalıştırır; burası "ana iş parçacığı o sırada ne yapıyordu" sorusunun
verisini toplar ve okunur bir rapora çevirir. Tk içermediği için başsız test edilebilir.
"""
from __future__ import annotations

import collections
import heapq
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

Frame = tuple[str, int, str]  # (dosya, satır, işlev); yığın "yapraktan çağırana" sıralıdır
MAX_DEPTH = 60
LAG_THRESHOLDS_MS = (40, 100, 250, 1000)
NOISE_FUNCTIONS = {"<module>", "main", "run", "mainloop", "_patched_mainloop"}


def _normal(filename: str) -> str:
    return filename.replace("\\", "/")


def is_repo_frame(filename: str) -> bool:
    """True for the application's own code (not Python, tkinter, site-packages or this tool)."""
    name = _normal(filename)
    return "/YSH/" in name and "/site-packages/" not in name and "/YSH/tools/" not in name


def short_file(filename: str) -> str:
    name = _normal(filename)
    return name.rpartition("/YSH/")[2] if "/YSH/" in name else name.rsplit("/", 1)[-1]


def stack_of(frame: object, limit: int = MAX_DEPTH) -> tuple[Frame, ...]:
    """Walk a live frame object outwards (leaf first)."""
    frames: list[Frame] = []
    while frame is not None and len(frames) < limit:
        code = frame.f_code  # type: ignore[attr-defined]
        frames.append((code.co_filename, frame.f_lineno, code.co_name))  # type: ignore[attr-defined]
        frame = frame.f_back  # type: ignore[attr-defined]
    return tuple(frames)


def leaf_description(stack: tuple[Frame, ...]) -> str:
    """Where the time went: the nearest application line, and the Tk/Python call below it if any."""
    if not stack:
        return "?"
    repo = next((frame for frame in stack if is_repo_frame(frame[0])), None)
    first = stack[0]
    if repo is None:
        return f"Tk / Python içi ({first[2]})"
    here = f"{short_file(repo[0])}:{repo[1]} {repo[2]}"
    return here if first is repo else f"{here}  →  {first[2]}"


def chain_description(stack: tuple[Frame, ...], depth: int = 6) -> str:
    """The application functions of one stack, innermost first."""
    names: list[str] = []
    for filename, _line, name in stack:
        if is_repo_frame(filename):
            label = f"{short_file(filename)}:{name}"
            if not names or names[-1] != label:
                names.append(label)
        if len(names) >= depth:
            break
    return "  ←  ".join(names) if names else "(uygulama kodu yok: Tk kendi işini yapıyor)"


class StallSampler:
    """While the Tk event loop is stuck, note what the main thread is doing, every ``interval_s``."""

    def __init__(
        self,
        main_thread_id: int | None = None,
        *,
        stall_s: float = 0.05,
        interval_s: float = 0.015,
        clock: Callable[[], float] = time.perf_counter,
        frames_getter: Callable[[], dict[int, object]] = sys._current_frames,
    ) -> None:
        self._main_id = main_thread_id if main_thread_id is not None else threading.main_thread().ident
        self._stall = stall_s
        self._interval = interval_s
        self._clock = clock
        self._frames = frames_getter
        self.last_beat = clock()
        self.label = ""
        self.samples: collections.Counter[tuple[str, tuple[Frame, ...]]] = collections.Counter()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def interval_ms(self) -> float:
        return self._interval * 1000

    def beat(self) -> None:
        self.last_beat = self._clock()

    def sample_once(self) -> bool:
        """Record the main thread's stack if the loop has been silent for ``stall_s``; True when recorded."""
        if self._clock() - self.last_beat < self._stall:
            return False
        frame = self._frames().get(self._main_id)
        if frame is None:
            return False
        self.samples[(self.label, stack_of(frame))] += 1
        return True

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="performans-ornekleyici", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)

    def _run(self) -> None:
        while not self._stop.wait(self._interval):
            try:
                self.sample_once()
            except Exception:  # the probe must never disturb the app
                pass

    def total_ms(self) -> float:
        return sum(self.samples.values()) * self.interval_ms

    def by_leaf(self) -> list[tuple[str, float]]:
        totals: collections.Counter[str] = collections.Counter()
        for (_label, stack), count in self.samples.items():
            totals[leaf_description(stack)] += count * self.interval_ms
        return totals.most_common()

    def by_function(self) -> list[tuple[str, float]]:
        """Every application function that was somewhere on the stack, with the stalled time it was part of."""
        totals: collections.Counter[str] = collections.Counter()
        for (_label, stack), count in self.samples.items():
            seen = {f"{short_file(f[0])}:{f[2]}" for f in stack if is_repo_frame(f[0]) and f[2] not in NOISE_FUNCTIONS}
            for key in seen:
                totals[key] += count * self.interval_ms
        return totals.most_common()

    def by_label(self) -> list[tuple[str, float]]:
        totals: collections.Counter[str] = collections.Counter()
        for (label, _stack), count in self.samples.items():
            totals[label or "(etiketsiz)"] += count * self.interval_ms
        return totals.most_common()

    def heaviest_stacks(self, top: int = 5) -> list[tuple[float, str, str]]:
        totals: collections.Counter[tuple[str, tuple[Frame, ...]]] = collections.Counter()
        for key, count in self.samples.items():
            totals[key] += count
        return [(count * self.interval_ms, label, chain_description(stack))
                for (label, stack), count in totals.most_common(top)]


class LagStats:
    """Event-loop heartbeat gaps: how late did each 16 ms heartbeat arrive."""

    def __init__(self, worst_keep: int = 15) -> None:
        self.beats = 0
        self.counts = {limit: 0 for limit in LAG_THRESHOLDS_MS}
        self.lost_ms = 0.0
        self.max_ms = 0.0
        self._keep = worst_keep
        self._worst: list[tuple[float, float, str]] = []

    def record(self, gap_ms: float, at_s: float, label: str = "") -> None:
        self.beats += 1
        gap_ms = max(0.0, gap_ms)
        self.max_ms = max(self.max_ms, gap_ms)
        if gap_ms < LAG_THRESHOLDS_MS[0]:
            return
        self.lost_ms += gap_ms
        for limit in LAG_THRESHOLDS_MS:
            if gap_ms >= limit:
                self.counts[limit] += 1
        item = (gap_ms, at_s, label)
        if len(self._worst) < self._keep:
            heapq.heappush(self._worst, item)
        elif item > self._worst[0]:
            heapq.heapreplace(self._worst, item)

    def worst(self) -> list[tuple[float, float, str]]:
        return sorted(self._worst, reverse=True)


@dataclass(frozen=True)
class StepResult:
    name: str
    ms: float
    note: str = ""
    error: str = ""


def _percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


class WheelLog:
    """What the wheel or touchpad really sent to the page, and how long the screen took to follow each event."""

    def __init__(self, keep: int = 50_000) -> None:
        self._keep = keep
        self._events: list[list[float]] = []  # [seconds, delta, handler ms, ms until the loop was idle again (-1 = unknown)]

    def record(self, at_s: float, delta: float, handler_ms: float) -> int:
        """Remember one event; the returned index lets ``settle`` add the redraw time later."""
        if len(self._events) >= self._keep:
            return -1
        self._events.append([at_s, delta, handler_ms, -1.0])
        return len(self._events) - 1

    def settle(self, index: int, idle_ms: float) -> None:
        if 0 <= index < len(self._events):
            self._events[index][3] = idle_ms

    @property
    def count(self) -> int:
        return len(self._events)

    def lines(self) -> list[str]:
        """The report block, or nothing when no wheel event reached a page."""
        events = self._events
        if not events:
            return []
        deltas = [abs(event[1]) for event in events]
        small = sum(1 for delta in deltas if delta < 120)
        exact = sum(1 for delta in deltas if delta == 120)
        large = len(deltas) - small - exact
        common = collections.Counter(int(event[1]) for event in events).most_common(6)
        out = ["TEKERLEK / DOKUNMATİK YÜZEY OLAYLARI (sayfa kaydırma işleyicisine ulaşanlar)"]
        out.append(f"  Olay sayısı: {len(events)} (ilkinden sonuncusuna {events[-1][0] - events[0][0]:.1f} sn)")
        out.append(f"  |delta| < 120: {small}, = 120: {exact}, > 120: {large}")
        out.append("  En sık delta değerleri: " + ", ".join(f"{value} ×{count}" for value, count in common))
        gaps = [(after[0] - before[0]) * 1000 for before, after in zip(events, events[1:], strict=False)]
        if gaps:
            out.append(f"  Olaylar arası süre: ortanca {_ms(_percentile(gaps, 0.5))}, %90 {_ms(_percentile(gaps, 0.9))}, en büyük {_ms(max(gaps))}")
        handler = [event[2] for event in events]
        out.append(f"  İşleyici süresi: ortalama {_ms(sum(handler) / len(handler))}, en büyük {_ms(max(handler))}")
        idle = [event[3] for event in events if event[3] >= 0]
        if idle:
            out.append(
                f"  Olaydan döngünün boşa düşmesine (ekranın güncellenmesine) kadar: "
                f"ortalama {_ms(sum(idle) / len(idle))}, %90 {_ms(_percentile(idle, 0.9))}, en büyük {_ms(max(idle))}"
            )
        return out


def _ms(value: float) -> str:
    return f"{value:,.0f}".replace(",", ".") + " ms"


def build_report(
    info: dict[str, str],
    lag: LagStats,
    sampler: StallSampler | None,
    steps: list[StepResult],
    idle: tuple[float, float] | None,
    total_s: float,
) -> str:
    """The text the user pastes back: system, heartbeat statistics, what the stalls were made of, scenario steps."""
    out: list[str] = ["PERFORMANS RAPORU", "=" * 17, "", "SİSTEM"]
    out += [f"  {key}: {value}" for key, value in info.items()]
    out += ["", "NABIZ (olay döngüsü; 16 ms'de bir atması beklenir)"]
    out.append(f"  Ölçüm süresi: {total_s:.1f} sn, nabız sayısı: {lag.beats}")
    out.append("  Geç gelen nabızlar: " + ", ".join(f"≥{limit} ms: {lag.counts[limit]}" for limit in LAG_THRESHOLDS_MS))
    share = (lag.lost_ms / (total_s * 1000)) * 100 if total_s > 0 else 0.0
    out.append(f"  En büyük gecikme: {_ms(lag.max_ms)}; takılarak geçen süre: {_ms(lag.lost_ms)} (ölçüm süresinin %{share:.1f})")
    worst = lag.worst()
    if worst:
        out += ["", "EN KÖTÜ ANLAR (başlangıçtan sn, gecikme, o sırada açık olan sekme/adım)"]
        out += [f"  {at:7.1f} sn  {_ms(gap):>10}  {label or '-'}" for gap, at, label in worst[:12]]
    if sampler is not None and sampler.samples:
        out += ["", f"DONMALARDA NE YAPILIYORDU (toplam {_ms(sampler.total_ms())} örneklendi)"]
        out.append("  Tam o anda çalışan satır:")
        out += [f"    {_ms(ms):>10}  {text}" for text, ms in sampler.by_leaf()[:10]]
        out.append("  Çağrı zincirinde bulunan işlevler (çağıranlar dahil):")
        out += [f"    {_ms(ms):>10}  {text}" for text, ms in sampler.by_function()[:12]]
        out.append("  Hangi sekme/adımdayken:")
        out += [f"    {_ms(ms):>10}  {text}" for text, ms in sampler.by_label()[:8]]
        out.append("  En ağır çağrı zincirleri:")
        for ms, label, chain in sampler.heaviest_stacks(5):
            out.append(f"    {_ms(ms):>10}  [{label or '-'}]  {chain}")
    elif sampler is not None:
        out += ["", "DONMALARDA NE YAPILIYORDU", "  Örneklenecek donma olmadı (50 ms'yi aşan sessizlik yok)."]
    if steps:
        out += ["", "ADIMLAR (otomatik senaryo)"]
        for step in steps:
            flag = "HATA " if step.error else "     "
            note = f"  {step.note}" if step.note else ""
            out.append(f"  {flag}{_ms(step.ms):>10}  {step.name}{note}")
            if step.error:
                out.append("        " + step.error.strip().splitlines()[-1])
    if idle is not None:
        cpu_s, wall_s = idle
        pct = (cpu_s / wall_s) * 100 if wall_s > 0 else 0.0
        out += ["", "BOŞTA CPU", f"  {wall_s:.1f} sn boyunca hiçbir şeye dokunulmadığında: {cpu_s:.2f} sn CPU (tek çekirdeğin %{pct:.0f}'i)"]
    return "\n".join(out) + "\n"
