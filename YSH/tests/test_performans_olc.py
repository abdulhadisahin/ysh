"""Performance probe (headless parts): stall sampling, heartbeat statistics and the written report."""
from __future__ import annotations

import sys
import threading
import time

from YSH.tools.performans_cekirdek import (
    LagStats,
    StallSampler,
    StepResult,
    WheelLog,
    build_report,
    chain_description,
    is_repo_frame,
    leaf_description,
    short_file,
    stack_of,
)

REPO = "C:\\Users\\x\\ysh\\YSH\\ui\\pages\\discharge_head_loss_page.py"
STACK = (
    ("C:\\Python314\\Lib\\tkinter\\__init__.py", 100, "put"),
    ("C:\\Users\\x\\ysh\\YSH\\ui\\widgets\\rounded_button.py", 411, "_create_surface"),
    (REPO, 270, "_render_result"),
    ("C:\\Users\\x\\ysh\\YSH\\tools\\performans_olc.py", 50, "step"),
    ("C:\\Python314\\Lib\\tkinter\\__init__.py", 1500, "mainloop"),
)


def test_only_the_applications_own_code_counts_as_repo_code() -> None:
    assert is_repo_frame(REPO)
    assert is_repo_frame("/home/u/ysh/YSH/ui/main_window.py")
    assert not is_repo_frame("C:\\Python314\\Lib\\tkinter\\__init__.py")
    assert not is_repo_frame("C:\\x\\.venv314\\Lib\\site-packages\\YSH\\thing.py")
    assert not is_repo_frame("C:\\Users\\x\\ysh\\YSH\\tools\\performans_olc.py")
    assert short_file(REPO) == "ui/pages/discharge_head_loss_page.py"


def test_leaf_names_the_nearest_application_line_and_the_tk_call_below_it() -> None:
    assert leaf_description(STACK) == "ui/widgets/rounded_button.py:411 _create_surface  →  put"
    assert leaf_description(STACK[1:]) == "ui/widgets/rounded_button.py:411 _create_surface"
    assert leaf_description(STACK[:1]) == "Tk / Python içi (put)"
    assert chain_description(STACK) == "ui/widgets/rounded_button.py:_create_surface  ←  ui/pages/discharge_head_loss_page.py:_render_result"
    assert "Tk kendi işini yapıyor" in chain_description(STACK[:1])


def test_a_stall_is_sampled_only_after_the_loop_has_been_silent_long_enough() -> None:
    now = [100.0]
    sampler = StallSampler(1, stall_s=0.05, interval_s=0.01, clock=lambda: now[0], frames_getter=lambda: {1: sys._getframe()})
    sampler.label = "Basma: Hesapla"
    assert not sampler.sample_once()
    now[0] += 0.049
    assert not sampler.sample_once()
    now[0] += 0.002
    assert sampler.sample_once() and sampler.sample_once()
    assert sampler.total_ms() == 20.0
    assert sampler.by_label() == [("Basma: Hesapla", 20.0)]
    sampler.beat()
    assert not sampler.sample_once()


def test_a_missing_main_thread_frame_records_nothing() -> None:
    now = [0.0]
    sampler = StallSampler(1, clock=lambda: now[0], frames_getter=lambda: {})
    now[0] = 10.0
    assert not sampler.sample_once() and sampler.total_ms() == 0


def test_the_background_thread_catches_a_blocked_main_thread() -> None:
    sampler = StallSampler(threading.main_thread().ident, stall_s=0.02, interval_s=0.005)
    sampler.start()
    try:
        deadline = time.perf_counter() + 0.25
        while time.perf_counter() < deadline:  # the main thread is busy and sends no heartbeat
            pass
    finally:
        sampler.stop()
    assert sampler.samples and sampler.total_ms() > 0
    assert any("test_performans_olc" in text or "Tk / Python" in text or "pytest" in text for text, _ in sampler.by_leaf())


def test_stack_of_walks_outwards_and_by_function_counts_each_function_once_per_sample() -> None:
    frames = stack_of(sys._getframe())
    assert frames[0][2] == "test_stack_of_walks_outwards_and_by_function_counts_each_function_once_per_sample"
    sampler = StallSampler(1, interval_s=0.01)
    sampler.samples[("a", STACK)] += 3
    sampler.samples[("b", STACK)] += 2
    by_function = dict(sampler.by_function())
    assert by_function["ui/pages/discharge_head_loss_page.py:_render_result"] == 50.0
    assert by_function["ui/widgets/rounded_button.py:_create_surface"] == 50.0
    assert not any(name.startswith("tools/") for name in by_function)
    assert dict(sampler.by_leaf()) == {"ui/widgets/rounded_button.py:411 _create_surface  →  put": 50.0}
    assert sampler.heaviest_stacks(1)[0][:2] == (30.0, "a")


def test_heartbeat_gaps_are_counted_by_threshold_and_the_worst_are_kept() -> None:
    lag = LagStats(worst_keep=3)
    for index, gap in enumerate((0, 3, 39, 40, 120, 300, 1200, 45)):
        lag.record(gap, index, f"adım {index}")
    assert lag.beats == 8
    assert lag.counts == {40: 5, 100: 3, 250: 2, 1000: 1}
    assert lag.max_ms == 1200
    assert [gap for gap, _, _ in lag.worst()] == [1200, 300, 120]
    lag.record(-5, 9)
    assert lag.max_ms == 1200


def test_the_report_has_every_section_and_names_the_slow_function() -> None:
    lag = LagStats()
    lag.record(300, 12.5, "Basma")
    sampler = StallSampler(1, interval_s=0.01)
    sampler.samples[("Basma", STACK)] += 30
    steps = [StepResult("Basma: Hesapla", 842.0, note="3 adım"), StepResult("kırık adım", 5.0, error="Traceback\nValueError: boom")]
    text = build_report({"Python": "3.14.2", "Tk": "9.0.1"}, lag, sampler, steps, (0.4, 8.0), 60.0)
    for part in ("PERFORMANS RAPORU", "SİSTEM", "Python: 3.14.2", "NABIZ", "≥250 ms: 1", "EN KÖTÜ ANLAR", "12.5 sn",
                 "DONMALARDA NE YAPILIYORDU", "rounded_button.py:411 _create_surface", "ADIMLAR", "842 ms  Basma: Hesapla",
                 "HATA", "ValueError: boom", "BOŞTA CPU", "%5"):
        assert part in text, part


def test_the_report_without_stalls_or_steps_still_reads() -> None:
    text = build_report({"Python": "3.14"}, LagStats(), StallSampler(1), [], None, 10.0)
    assert "Örneklenecek donma olmadı" in text and "ADIMLAR" not in text and "BOŞTA CPU" not in text


def test_wheel_log_separates_touchpad_sized_deltas_from_classic_detents() -> None:
    log = WheelLog()
    for index in range(30):
        handled = log.record(index * 0.010, -12.0, 0.4)
        log.settle(handled, 35.0 + index)
    for index in range(5):
        log.record(1.0 + index * 0.1, -120.0, 0.5)
    text = "\n".join(log.lines())
    assert "Olay sayısı: 35" in text
    assert "|delta| < 120: 30, = 120: 5, > 120: 0" in text
    assert "-12 ×30" in text and "-120 ×5" in text
    assert "Olaylar arası süre: ortanca" in text
    assert "Olaydan döngünün boşa düşmesine" in text  # only the 30 settled events are counted there
    assert log.count == 35


def test_wheel_log_is_silent_without_events_and_bounded() -> None:
    assert WheelLog().lines() == []
    log = WheelLog(keep=3)
    indexes = [log.record(index, 120.0, 0.1) for index in range(5)]
    assert indexes == [0, 1, 2, -1, -1]
    log.settle(-1, 5.0)  # an event that was not kept cannot be settled
    assert log.count == 3
