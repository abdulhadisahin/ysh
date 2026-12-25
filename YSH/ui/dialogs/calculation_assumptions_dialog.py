"""The Hesap Kabulleri window: gravity and the head-loss coefficient method of the open project.

The window edits a copy (``AssumptionsForm``); the project changes only when Tamam is pressed, through the main window's
``_change_assumptions``, which hands the new set to the pages and marks the project changed.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from engineering.assumptions import LOSS_EXCEL, LOSS_SI
from engineering.validation import ValidationIssue
from i18n.validation import render_validation_issue
from ui.assumptions_form import AssumptionsForm, coefficient_text
from ui.formatting import format_input_number
from ui.theme.spacing import LG, MD, SM, XS
from ui.widgets.numeric_input import numeric_entry

_METHODS = ((LOSS_SI, "assumptions.method.si", "assumptions.method.si.note"),
            (LOSS_EXCEL, "assumptions.method.excel", "assumptions.method.excel.note"))


class CalculationAssumptionsDialog:
    """Edit the project's calculation assumptions; nothing is applied before Tamam."""

    def __init__(self, owner) -> None:
        self.owner = owner
        self._translate = owner._translate
        self.form = AssumptionsForm(owner._assumptions)
        self._syncing = False
        self.window = window = tk.Toplevel(owner._root)
        window.transient(owner._root)
        window.resizable(False, False)
        window.protocol("WM_DELETE_WINDOW", self.cancel)
        frame = ttk.Frame(window, style="Dialog.TFrame", padding=LG)
        frame.grid(sticky="nsew")
        frame.columnconfigure(0, weight=1)

        self.intro = ttk.Label(frame, style="DialogHint.TLabel", wraplength=560, justify="left")
        self.intro.grid(row=0, column=0, sticky="w")

        self.general_title = ttk.Label(frame, style="DialogTitle.TLabel")
        self.general_title.grid(row=1, column=0, sticky="w", pady=(MD, XS))
        line = ttk.Frame(frame, style="Dialog.TFrame")
        line.grid(row=2, column=0, sticky="w")
        self.gravity_label = ttk.Label(line, style="DialogHint.TLabel")
        self.gravity = tk.StringVar(value=self.form.gravity_text)
        self.gravity_entry = numeric_entry(line, textvariable=self.gravity, justify="right")
        self.gravity_unit = ttk.Label(line, style="DialogHint.TLabel")
        self.chip = ttk.Label(line, width=12)
        self.gravity_reset = ttk.Button(line, command=self.reset_gravity)
        self.gravity_reset.ysh_compact = True
        self.gravity_label.grid(row=0, column=0, sticky="w")
        self.gravity_entry.grid(row=0, column=1, padx=(SM, 0))
        self.gravity_unit.grid(row=0, column=2, sticky="w", padx=(6, 0))
        self.chip.grid(row=0, column=3, padx=(SM, 0))
        self.gravity_reset.grid(row=0, column=4, padx=(SM, 0))

        self.loss_title = ttk.Label(frame, style="DialogTitle.TLabel")
        self.loss_title.grid(row=3, column=0, sticky="w", pady=(MD, XS))
        self.method = tk.StringVar(value=self.form.method)
        self.methods: dict[str, ttk.Radiobutton] = {}
        self.coefficients: dict[str, ttk.Label] = {}
        loss = ttk.Frame(frame, style="Dialog.TFrame")
        loss.grid(row=4, column=0, sticky="ew")
        loss.columnconfigure(1, weight=1)
        for row, (code, _label, _note) in enumerate(_METHODS):
            button = ttk.Radiobutton(loss, variable=self.method, value=code, command=self._method_chosen)
            value = ttk.Label(loss, style="DialogHint.TLabel")
            button.grid(row=row, column=0, sticky="w", pady=(0, XS))
            value.grid(row=row, column=1, sticky="e", padx=(LG, 0), pady=(0, XS))
            self.methods[code], self.coefficients[code] = button, value
        self.preset = ttk.Button(frame, command=self.use_workbook)
        self.preset.grid(row=5, column=0, sticky="w", pady=(SM, 0))

        self.problem = ttk.Label(frame, style="StatusError.TLabel", wraplength=560, justify="left", padding=(SM, XS))
        self.problem.grid(row=6, column=0, sticky="ew", pady=(MD, 0))
        self.report_note = ttk.Label(frame, style="DialogHint.TLabel", wraplength=560, justify="left")
        self.report_note.grid(row=7, column=0, sticky="w", pady=(MD, 0))

        actions = ttk.Frame(frame, style="Dialog.TFrame")
        actions.grid(row=8, column=0, sticky="ew", pady=(MD, 0))
        actions.columnconfigure(0, weight=1)
        self.reset_all_button = ttk.Button(actions, command=self.reset_all, style="Neutral.TButton")
        self.cancel_button = ttk.Button(actions, command=self.cancel, style="Neutral.TButton")
        self.ok_button = ttk.Button(actions, command=self.apply, style="Success.TButton")
        self.reset_all_button.grid(row=0, column=0, sticky="w")
        self.cancel_button.grid(row=0, column=1, padx=(SM, 0))
        self.ok_button.grid(row=0, column=2, padx=(SM, 0))

        self.gravity.trace_add("write", self._gravity_typed)
        window.bind("<Return>", self.apply)
        window.bind("<Escape>", self.cancel)
        self.refresh_texts()
        register = getattr(owner, "register_localizable", None)
        if callable(register):
            register(self)
        window.after_idle(self._bring_to_front)

    # -- showing ---------------------------------------------------------------------------------------------------
    def refresh_texts(self) -> None:
        """Texts (and the values that depend on them) in the active language; the entries are left as typed."""
        tr = self._translate
        self.window.title(tr("assumptions.title"))
        self.intro.configure(text=tr("assumptions.intro"))
        self.general_title.configure(text=tr("assumptions.section.general"))
        self.gravity_label.configure(text=tr("assumptions.gravity"))
        self.gravity_unit.configure(text=tr("assumptions.gravity.unit"))
        self.gravity_reset.configure(text=tr("assumptions.gravity.reset"))
        self.loss_title.configure(text=tr("assumptions.section.loss"))
        for code, label, note in _METHODS:
            self.methods[code].configure(text=f"{tr(label)} — {tr(note)}")
        self.preset.configure(text=tr("assumptions.preset.excel"))
        self.report_note.configure(text=tr("assumptions.note.report"))
        self.reset_all_button.configure(text=tr("assumptions.reset_all"))
        self.cancel_button.configure(text=tr("common.cancel"))
        self.ok_button.configure(text=tr("assumptions.ok"))
        self._refresh()

    def _refresh(self) -> None:
        """Bring the chip, the coefficient texts, the buttons and the problem line in step with the form."""
        form, tr = self.form, self._translate
        default = form.gravity_is_default()
        self.chip.configure(text=tr("assumptions.chip.default" if default else "assumptions.chip.changed"),
                            style="ManualChipCalculated.TLabel" if default else "ManualChipManual.TLabel")
        self.gravity_reset.configure(state="disabled" if default else "normal")
        for code, _label, _note in _METHODS:
            cl, cf = coefficient_text(form.coefficients(code))
            self.coefficients[code].configure(text=tr("assumptions.coefficients", cl=cl, cf=cf))
        self.preset.configure(state="disabled" if form.is_workbook() else "normal")
        self.reset_all_button.configure(state="disabled" if form.is_default() else "normal")
        issue = form.problem()
        if issue is None:
            self.problem.grid_remove()
            self.ok_button.configure(state="normal")
        else:
            params = {key: format_input_number(value) for key, value in (issue.params or {}).items()}
            shown = ValidationIssue(issue.code, issue.field_key, params or None)
            self.problem.configure(text=render_validation_issue(shown, type("T", (), {"translate": tr})()))
            self.problem.grid()
            self.ok_button.configure(state="disabled")

    def _sync(self) -> None:
        """The form changed by a button: show it in the entry and the radio buttons."""
        self._syncing = True
        try:
            self.gravity.set(self.form.gravity_text)
            self.method.set(self.form.method)
        finally:
            self._syncing = False
        self._refresh()

    # -- editing -----------------------------------------------------------------------------------------------------
    def _gravity_typed(self, *_args: object) -> None:
        if self._syncing:
            return
        self.form.edit_gravity(self.gravity.get())
        self._refresh()

    def _method_chosen(self) -> None:
        self.form.choose_method(self.method.get())
        self._refresh()

    def reset_gravity(self) -> None:
        self.form.reset_gravity()
        self._sync()

    def use_workbook(self) -> None:
        self.form.use_workbook()
        self._sync()

    def reset_all(self) -> None:
        self.form.reset_all()
        self._sync()

    # -- finishing -------------------------------------------------------------------------------------------------
    def apply(self, _event: object | None = None) -> str:
        """Tamam: refuse unusable entries, change the project only when something differs, then close."""
        if self.form.problem() is not None:
            self._refresh()
            return "break"
        if self.form.changed():
            self.owner._change_assumptions(self.form.parsed())
        self.close()
        return "break"

    def cancel(self, _event: object | None = None) -> str:
        self.close()
        return "break"

    def close(self) -> None:
        unregister = getattr(self.owner, "unregister_localizable", None)
        if callable(unregister):
            unregister(self)
        if getattr(self.owner, "_assumptions_dialog", None) is self:
            self.owner._assumptions_dialog = None
        try:
            self.window.grab_release()
        except tk.TclError:
            pass
        self.window.destroy()

    def _bring_to_front(self) -> None:
        """No taskbar button: keep it in front and modal so the main window cannot hide it."""
        try:
            if not self.window.winfo_exists():
                return
            self.window.lift()
            self.window.focus_force()
            self.window.grab_set()
            self.gravity_entry.focus_set()
        except tk.TclError:
            pass
