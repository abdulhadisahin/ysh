"""Tk sürümü / tema karşılaştırması: aynı küçük deney Python 3.14 (Tk 9.0) ve 3.13 (Tk 8.6) ile çalıştırılır.

YSH'ye hiç dokunmaz, yalnızca standart kütüphane kullanır (pip gerekmez). Boş pencerede düz etiketlerin
boyutlandırma ve kaydırma süresini ölçer; uygulamanın yavaşlığının Tk'den mi uygulamadan mı geldiğini ayırır.

Kullanım (depo kökünden):
    py -3.14 YSH\\tools\\tk_karsilastirma.py [--dpi-farkinda] [rapor.txt]
    py -3.13 YSH\\tools\\tk_karsilastirma.py [--dpi-farkinda] [rapor.txt]
Çalışırken fareye dokunmayın (yaklaşık 1 dakika).
"""
from __future__ import annotations

import sys
import time
import tkinter as tk
from tkinter import ttk

DPI_AWARE = "--dpi-farkinda" in sys.argv[1:]
_ARGS = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
REPORT = _ARGS[0] if _ARGS else None
if DPI_AWARE:
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

LINES: list[str] = []


def log(text: str = "") -> None:
    LINES.append(text)
    print(text, flush=True)


def settle(root: tk.Misc) -> None:
    root.update_idletasks()
    root.update()


def resize_ms(root: tk.Tk, top: tk.Toplevel) -> tuple[float, float]:
    width, height = top.winfo_width(), top.winfo_height()
    times: list[float] = []
    for delta in (30, 60, 30, 0, 30, 60, 30, 0):
        started = time.perf_counter()
        top.geometry(f"{width + delta}x{height}")
        settle(root)
        times.append((time.perf_counter() - started) * 1000)
    return sum(times) / len(times), max(times)


def scroll_ms(root: tk.Tk, canvas: tk.Canvas) -> tuple[float, float]:
    times: list[float] = []
    for direction in [1] * 8 + [-1] * 8:
        started = time.perf_counter()
        canvas.yview_scroll(direction, "units")
        settle(root)
        times.append((time.perf_counter() - started) * 1000)
    return sum(times) / len(times), max(times)


def populate(parent: tk.Misc, kind: str, count: int, columns: int = 12) -> None:
    for index in range(count):
        text = f"Etiket {index} uzunca bir metin"
        if kind == "tk.Label":
            widget: tk.Misc = tk.Label(parent, text=text)
        elif kind == "ttk.Label":
            widget = ttk.Label(parent, text=text)
        else:  # a page-like mix of ttk widgets
            widget = (ttk.Label(parent, text=text), ttk.Entry(parent, width=14), ttk.Button(parent, text="Hesapla"),
                      ttk.Combobox(parent, values=("a", "b"), width=12))[index % 4]
        widget.grid(row=index // columns, column=index % columns, padx=2, pady=2)


def case_resize(root: tk.Tk, title: str, kind: str, count: int) -> None:
    top = tk.Toplevel(root)
    top.geometry("1422x825+20+20")
    frame = ttk.Frame(top)
    frame.pack(fill="both", expand=True)
    populate(frame, kind, count)
    settle(root)
    mean, worst = resize_ms(root, top)
    top.destroy()
    settle(root)
    log(f"  boyutlandırma  {title:<34} ortalama {mean:6.0f} ms   en büyük {worst:6.0f} ms")


def case_scroll(root: tk.Tk, title: str, kind: str, count: int) -> None:
    top = tk.Toplevel(root)
    top.geometry("1100x700+20+20")
    canvas = tk.Canvas(top, highlightthickness=0)
    canvas.pack(side="left", fill="both", expand=True)
    content = ttk.Frame(canvas)
    canvas.create_window((0, 0), window=content, anchor="nw")
    populate(content, kind, count, columns=2)  # two columns: far taller than the window, so every step really moves
    settle(root)
    canvas.configure(scrollregion=canvas.bbox("all"))
    settle(root)
    mean, worst = scroll_ms(root, canvas)
    moved = canvas.yview()[0] == 0.0 and canvas.yview()[1] < 0.9  # down 8 steps then up 8: back at the top, content longer than the window
    top.destroy()
    settle(root)
    log(f"  kaydırma       {title:<34} ortalama {mean:6.0f} ms   en büyük {worst:6.0f} ms   (içerik pencereden uzun: {'evet' if moved else 'HAYIR, ölçüm geçersiz'})")


def main() -> None:
    root = tk.Tk()
    root.geometry("300x100+0+0")
    style = ttk.Style(root)
    log("TK KARŞILAŞTIRMASI")
    log(f"  Python {sys.version.split()[0]}, Tk {root.tk.call('info', 'patchlevel')}, DPI farkında: {'evet' if DPI_AWARE else 'hayır'}, "
        f"Tk ölçeği {float(root.tk.call('tk', 'scaling')):.3f}, ekran {root.winfo_screenwidth()}x{root.winfo_screenheight()}")
    log(f"  Temalar: {', '.join(style.theme_names())}")
    settle(root)
    log("")
    log("Boş pencere (içerik yok)")
    case_resize(root, "boş", "ttk.Label", 0)
    for theme in [name for name in ("clam", "vista") if name in style.theme_names()]:
        style.theme_use(theme)
        log("")
        log(f"Tema: {theme}")
        case_resize(root, "700 ttk.Label", "ttk.Label", 700)
        case_resize(root, "160 karışık ttk (sayfa gibi)", "mix", 160)
        case_scroll(root, "300 ttk.Label", "ttk.Label", 300)
        case_scroll(root, "160 karışık ttk (sayfa gibi)", "mix", 160)
    log("")
    log("Klasik tk (ttk değil)")
    case_resize(root, "700 tk.Label", "tk.Label", 700)
    case_scroll(root, "300 tk.Label", "tk.Label", 300)
    root.destroy()
    if REPORT:
        with open(REPORT, "w", encoding="utf-8") as handle:
            handle.write("\n".join(LINES) + "\n")
        print(f"Rapor yazıldı: {REPORT}")


if __name__ == "__main__":
    main()
