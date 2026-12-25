"""The Hesap Kabulleri window: gravity, the head-loss coefficient method, the wanted ENPY margin and the CuNi10Fe stress of the open project.

The window edits a copy (``AssumptionsForm``); the project changes only when Tamam is pressed, through the main window's
``_change_assumptions``, which hands the new set to the pages and marks the project changed.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from engineering.assumptions import LOSS_EXCEL, LOSS_SI
from engineering.validation import ValidationIssue
from i18n.validation import render_validation_issue
from ui.assumptions_form import CUNI_STRESS, GRAVITY, NPSH_MARGIN, AssumptionsForm, coefficient_text
from ui.formatting import format_input_number
from ui.theme.spacing import LG, MD, SM, XS
from ui.widgets.numeric_input import numeric_entry

_METHODS = ((LOSS_SI, "assumptions.method.si", "assumptions.method.si.note"),
            (LOSS_EXCEL, "assumptions.method.excel", "assumptions.method.excel.note"))


# row -> (label key, unit key). Each typed number has the same line: label, entry, unit, Varsayılan/Değiştirildi chip, ↺ button.
_ROWS = {GRAVITY: ("assumptions.gravity", "assumptions.gravity.unit"),
         NPSH_MARGIN: ("assumptions.npsh_margin", "assumptions.npsh_margin.unit"),
         CUNI_STRESS: ("assumptions.cuni_stress", "assumptions.cuni_stress.unit")}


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

        self.intro = ttk.Label(frame, style="DialogHint.TLabel", wraplength=640, justify="left")
        self.intro.grid(row=0, column=0, sticky="w")

        # Genel: g
        self.general_title = ttk.Label(frame, style="DialogTitle.TLabel")
        self.general_title.grid(row=1, column=0, sticky="w", pady=(MD, XS))
        self.number_rows: dict[str, _NumberRow] = {}
        self.number_rows[GRAVITY] = _NumberRow(self, frame, GRAVITY, grid_row=2)

        # Yük kaybı katsayıları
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

        # Emme / ENPY
        self.npsh_title = ttk.Label(frame, style="DialogTitle.TLabel")
        self.npsh_title.grid(row=6, column=0, sticky="w", pady=(MD, XS))
        self.number_rows[NPSH_MARGIN] = _NumberRow(self, frame, NPSH_MARGIN, grid_row=7)
        self.npsh_note = ttk.Label(frame, style="DialogHint.TLabel", wraplength=640, justify="left")
        self.npsh_note.grid(row=8, column=0, sticky="w", pady=(XS, 0))

        # Boru tasarımı
        self.pipe_title = ttk.Label(frame, style="DialogTitle.TLabel")
        self.pipe_title.grid(row=9, column=0, sticky="w", pady=(MD, XS))
        self.number_rows[CUNI_STRESS] = _NumberRow(self, frame, CUNI_STRESS, grid_row=10)
        self.cuni_series = ttk.Label(frame, style="DialogHint.TLabel", wraplength=640, justify="left")
        self.cuni_series.grid(row=11, column=0, sticky="w", pady=(XS, 0))

        self.problem = ttk.Label(frame, style="StatusError.TLabel", wraplength=640, justify="left", padding=(SM, XS))
        self.problem.grid(row=12, column=0, sticky="ew", pady=(MD, 0))
        self.report_note = ttk.Label(frame, style="DialogHint.TLabel", wraplength=640, justify="left")
        self.report_note.grid(row=13, column=0, sticky="w", pady=(MD, 0))

        actions = ttk.Frame(frame, style="Dialog.TFrame")
        actions.grid(row=14, column=0, sticky="ew", pady=(MD, 0))
        actions.columnconfigure(0, weight=1)
        self.reset_all_button = ttk.Button(actions, command=self.reset_all, style="Neutral.TButton")
        self.cancel_button = ttk.Button(actions, command=self.cancel, style="Neutral.TButton")
        self.ok_button = ttk.Button(actions, command=self.apply, style="Success.TButton")
        self.reset_all_button.grid(row=0, column=0, sticky="w")
        self.cancel_button.grid(row=0, column=1, padx=(SM, 0))
        self.ok_button.grid(row=0, column=2, padx=(SM, 0))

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
        self.loss_title.configure(text=tr("assumptions.section.loss"))
        self.npsh_title.configure(text=tr("assumptions.section.npsh"))
        self.npsh_note.configure(text=tr("assumptions.npsh_margin.note"))
        self.pipe_title.configure(text=tr("assumptions.section.pipe"))
        self.cuni_series.configure(text=tr("assumptions.cuni_series"))
        for number_row in self.number_rows.values():
            number_row.refresh_texts(tr)
        for code, label, note in _METHODS:
            self.methods[code].configure(text=f"{tr(label)} — {tr(note)}")
        self.preset.configure(text=tr("assumptions.preset.excel"))
        self.report_note.configure(text=tr("assumptions.note.report"))
        self.reset_all_button.configure(text=tr("assumptions.reset_all"))
        self.cancel_button.configure(text=tr("common.cancel"))
        self.ok_button.configure(text=tr("assumptions.ok"))
        self._refresh()

    def _refresh(self) -> None:
        """Bring the chips, the coefficient texts, the buttons and the problem line in step with the form."""
        form, tr = self.form, self._translate
        for row, number_row in self.number_rows.items():
            number_row.refresh_state(form.row_is_default(row), tr)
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
            # limits as the person would write them: "0 ve 20 m", "20 ve 200 MPa", "9 ve 10 m/s²" (no trailing ",0")
            params = {key: format_input_number(int(value) if isinstance(value, float) and value.is_integer() else value)
                      for key, value in (issue.params or {}).items()}
            shown = ValidationIssue(issue.code, issue.field_key, params or None)
            self.problem.configure(text=render_validation_issue(shown, type("T", (), {"translate": tr})()))
            self.problem.grid()
            self.ok_button.configure(state="disabled")

    def _sync(self) -> None:
        """The form changed by a button: show it in the entries and the radio buttons."""
        self._syncing = True
        try:
            for row, number_row in self.number_rows.items():
                number_row.text.set(self.form.texts[row])
            self.method.set(self.form.method)
        finally:
            self._syncing = False
        self._refresh()

    # -- editing -----------------------------------------------------------------------------------------------------
    def number_typed(self, row: str) -> None:
        if self._syncing:
            return
        self.form.edit(row, self.number_rows[row].text.get())
        self._refresh()

    def _method_chosen(self) -> None:
        self.form.choose_method(self.method.get())
        self._refresh()

    def reset_row(self, row: str) -> None:
        self.form.reset_row(row)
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
            self.number_rows[GRAVITY].entry.focus_set()
        except tk.TclError:
            pass


class _NumberRow:
    """One typed assumption on one line: label, entry, unit, Varsayılan/Değiştirildi chip and the ↺ button."""

    def __init__(self, dialog: CalculationAssumptionsDialog, parent: ttk.Frame, row: str, *, grid_row: int) -> None:
        self.row = row
        self.label_key, self.unit_key = _ROWS[row]
        self.frame = ttk.Frame(parent, style="Dialog.TFrame")
        self.frame.grid(row=grid_row, column=0, sticky="w")
        self.text = tk.StringVar(value=dialog.form.texts[row])
        self.label = ttk.Label(self.frame, style="DialogHint.TLabel", width=38)
        self.entry = numeric_entry(self.frame, textvariable=self.text, justify="right")
        self.unit = ttk.Label(self.frame, style="DialogHint.TLabel")
        self.chip = ttk.Label(self.frame, width=12)
        self.reset = ttk.Button(self.frame, command=lambda: dialog.reset_row(row))
        self.reset.ysh_compact = True
        self.label.grid(row=0, column=0, sticky="w")
        self.entry.grid(row=0, column=1, padx=(SM, 0))
        self.unit.grid(row=0, column=2, sticky="w", padx=(6, 0))
        self.chip.grid(row=0, column=3, padx=(SM, 0))
        self.reset.grid(row=0, column=4, padx=(SM, 0))
        self.text.trace_add("write", lambda *_args: dialog.number_typed(row))

    def refresh_texts(self, tr) -> None:
        self.label.configure(text=tr(self.label_key))
        self.unit.configure(text=tr(self.unit_key))
        self.reset.configure(text=tr("assumptions.gravity.reset"))

    def refresh_state(self, default: bool, tr) -> None:
        self.chip.configure(text=tr("assumptions.chip.default" if default else "assumptions.chip.changed"),
                            style="ManualChipCalculated.TLabel" if default else "ManualChipManual.TLabel")
        self.reset.configure(state="disabled" if default else "normal")
