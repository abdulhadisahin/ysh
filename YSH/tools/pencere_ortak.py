"""Helpers shared by the audit tools that drive the real program window (kaydet_ac_denetimi, word_denetimi).

Everything here works on a running window of the program; nothing is imported at module level that needs Tk, so the module
can be read (and its pure helpers tested) where Tk is missing.

A tool that opens windows must never wait for a person: ``install_guards`` answers every message box and every file dialog
at once and records what was asked, and copies the errors the program logs into the tool's report.
"""
from __future__ import annotations

import logging
import traceback
from collections.abc import Callable, Iterator

INPUT_CLASSES = ("TEntry", "Entry", "TSpinbox", "Spinbox")


def is_calculate_button(text: str) -> bool:
    """A button that ends in the verb: Hesapla, Çapı Hesapla, ENPY Hesapla. 'Tüm Hesaplar (Word)' is not one (it opens a save dialog)."""
    return text.strip().casefold().endswith("hesapla")


def install_guards(state: dict[str, object], *, save_path: Callable[[dict[str, object]], str] | None = None) -> None:
    """Answer message boxes and file dialogs without a person, and note them in ``state`` (keys boxes, dialogs, logs).

    Message boxes answer "ok" / yes. File dialogs answer "cancelled" (empty text), except that a save dialog asks ``save_path``
    (given the dialog's keyword arguments) for the file to write, so the real export code can be run into a temporary folder.
    """
    from tkinter import filedialog, messagebox

    boxes: list[str] = state["boxes"]  # type: ignore[assignment]
    dialogs: list[str] = state["dialogs"]  # type: ignore[assignment]
    logs: list[str] = state["logs"]  # type: ignore[assignment]

    def note_box(*args: object, **kwargs: object) -> None:
        title = args[0] if args else kwargs.get("title")
        message = args[1] if len(args) > 1 else kwargs.get("message")
        boxes.append(f"{title}: {str(message)[:160]}".replace("\n", " "))

    for name in ("showinfo", "showwarning", "showerror"):
        setattr(messagebox, name, lambda *a, **k: (note_box(*a, **k), "ok")[1])
    for name in ("askyesno", "askyesnocancel", "askokcancel", "askretrycancel", "askquestion"):
        setattr(messagebox, name, lambda *a, **k: (note_box(*a, **k), True)[1])

    def answer(name: str, **kwargs: object) -> str:
        dialogs.append(f"{name}: {kwargs.get('title')}")
        if name == "asksaveasfilename" and save_path is not None:
            return save_path(kwargs)
        return ""

    for name in ("asksaveasfilename", "askopenfilename", "askdirectory", "asksaveasfile", "askopenfile"):
        setattr(filedialog, name, lambda *a, _name=name, **k: answer(_name, **k))
    filedialog.askopenfilenames = lambda *a, **k: (answer("askopenfilenames", **k), ())[1]  # type: ignore[assignment]

    class RememberErrors(logging.Handler):
        """The program logs why a step failed (for example a history record); the report must carry the reason."""

        def emit(self, record: logging.LogRecord) -> None:
            if record.levelno < logging.ERROR:
                return
            tail = ""
            if record.exc_info and record.exc_info[1] is not None:
                lines = "".join(traceback.format_exception(*record.exc_info)).strip().splitlines()
                tail = " | " + " | ".join(line.strip() for line in lines[-5:])
            text = f"{record.name}: {record.getMessage()}{tail}"[:700]
            if text not in logs:
                logs.append(text)

    logging.getLogger().addHandler(RememberErrors())


def settle(root) -> None:
    for _ in range(4):
        root.update_idletasks()
        root.update()


def walk(widget) -> Iterator:
    import tkinter as tk

    yield widget
    try:
        children = widget.winfo_children()
    except tk.TclError:
        return
    for child in children:
        yield from walk(child)


def page_roots(window) -> list:
    """The pages a person can reach in the open project: the calculation tabs of its family, or the fire page for fire.

    The other family's pages exist in the window but are hidden (a fuel page cannot calculate in a fire project: its report family
    does not match; the Transfer Pump tab is hidden in a seawater project), and the fire page exists in a new process only because
    the program reopens the last project at start."""
    from services.engineering_warning_center import FAMILY_MODULES

    family = window._project_persistence_service.active_system_family
    if family == "fire":
        fire = getattr(window, "_fire_workspace", None)
        return [fire] if fire is not None else []
    return [page for module, page in getattr(window, "_pages", {}).items() if family is None or module in FAMILY_MODULES[family]]


def in_search_box(widget) -> bool:
    """A table's search / filter box is a view setting, not project data: it is never saved and must not be typed into."""
    return "!tabletoolbar" in str(widget)


def in_calculated_values(widget) -> bool:
    """The step boxes (V, Re, f, hf ...) show results until a person types over them; opening a project clears results by design.
    A typed-over value is part of the saved state, which the save/open audit compares separately."""
    return "!manualvalueblock" in str(widget)


def press_calculate(window) -> int:
    pressed = 0
    for page in page_roots(window):
        for widget in walk(page):
            try:
                if widget.winfo_class() == "TButton" and is_calculate_button(str(widget.cget("text"))):
                    widget.invoke()
                    pressed += 1
            except Exception:  # noqa: BLE001  (one odd widget never stops an audit)
                continue
    return pressed


def set_entry(widget, value: str) -> None:
    variable = str(widget.cget("textvariable"))
    if variable:
        widget.setvar(variable, value)
    else:
        widget.delete(0, "end")
        widget.insert(0, value)


def fill_generic(window, root) -> tuple[int, int, int]:
    """Give every free input a value of its own: drop-downs the other choice, tick boxes toggled, empty boxes a number."""
    combos = entries = ticks = 0
    for page in page_roots(window):
        for widget in list(walk(page)):
            try:
                if widget.winfo_class() == "TCombobox" and str(widget.cget("state")) != "disabled":
                    choices = list(widget.cget("values") or ())
                    if len(choices) > 1:
                        widget.set(choices[1] if widget.get() == choices[0] else choices[0])
                        widget.event_generate("<<ComboboxSelected>>")
                        combos += 1
                        settle(root)
            except Exception:  # noqa: BLE001
                continue
    for page in page_roots(window):
        for widget in list(walk(page)):
            try:
                cls = widget.winfo_class()
                if cls in INPUT_CLASSES and not in_search_box(widget) and str(widget.cget("state")) not in ("disabled", "readonly") \
                        and not widget.get().strip():
                    entries += 1
                    set_entry(widget, f"{3 + entries % 17},{entries % 9 + 1}5")
                elif cls in ("TCheckbutton", "Checkbutton") and str(widget.cget("state")) != "disabled":
                    widget.invoke()
                    ticks += 1
            except Exception:  # noqa: BLE001
                continue
    settle(root)
    return combos, entries, ticks
