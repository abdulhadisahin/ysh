"""The local-loss component list: pick from it in the item dialog, change it in its own window."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from uuid import UUID

from core.local_loss_component import LocalLossComponent
from engineering.input_parsing import parse_engineering_float
from engineering.validation import ValidationError, ValidationIssue
from i18n.translator import Translator
from i18n.validation import render_validation_issue
from ui.formatting import format_input_number
from ui.theme.spacing import MD, SM


def _show_error(translate, error: ValidationError, parent: tk.Misc) -> None:
    messagebox.showerror(translate("dialog.error"),
                         render_validation_issue(error.issue, type("T", (), {"translate": translate})()), parent=parent)


class LocalLossComponentDialog:
    """Adds one component to the list or edits one."""

    def __init__(self, parent: tk.Misc, service: object, item: LocalLossComponent | None = None,
                 translate: object | None = None) -> None:
        self._translate = translate or Translator("tr").translate
        self._service, self._item = service, item
        self.result: LocalLossComponent | None = None
        self._dialog = tk.Toplevel(parent)
        self._dialog.transient(parent)
        self._dialog.title(self._translate("dialog.local_loss_component"))
        self._name = tk.StringVar(value="" if item is None else item.name)
        self._coefficient = tk.StringVar(value="" if item is None else format_input_number(item.k_coefficient))
        self._description = tk.StringVar(value="" if item is None else item.description)
        frame = ttk.Frame(self._dialog, style="Dialog.TFrame", padding=MD)
        frame.grid()
        fields = ((self._translate("field.component"), self._name, 30),
                  (self._translate("field.local_loss_k"), self._coefficient, 30),
                  (self._translate("library2.field.description"), self._description, 30))
        for row, (label, variable, width) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=SM // 2)
            entry = ttk.Entry(frame, textvariable=variable, width=width)
            entry.grid(row=row, column=1, padx=(SM, 0), pady=SM // 2)
            if row == 0:
                entry.focus_set()
        ttk.Button(frame, text=self._translate("common.cancel"), command=self._cancel,
                   style="Neutral.TButton").grid(row=3, column=0, pady=MD)
        ttk.Button(frame, text=self._translate("common.save"), command=self._save,
                   style="Success.TButton").grid(row=3, column=1, sticky="e", pady=MD)
        self._dialog.grab_set()
        self._dialog.bind("<Return>", self._save)
        self._dialog.bind("<Escape>", self._cancel)
        self._dialog.protocol("WM_DELETE_WINDOW", self._cancel)

    def show(self) -> LocalLossComponent | None:
        """Wait for Save or Cancel."""
        self._dialog.wait_window()
        return self.result

    def _save(self, event: object | None = None) -> str:
        del event
        try:
            name = self._name.get().strip()
            if not name:
                raise ValidationError(ValidationIssue("required", "field.component"))
            coefficient = parse_engineering_float(self._coefficient.get(), field_name="Yerel Kayıp Katsayısı",
                                                  field_key="field.local_loss_k")
            description = self._description.get()
            self.result = (self._service.create(name, coefficient, description) if self._item is None
                           else self._service.update(self._item, name, coefficient, description))
        except ValidationError as error:
            _show_error(self._translate, error, self._dialog)
            return "break"
        self._dialog.destroy()
        return "break"

    def _cancel(self, event: object | None = None) -> str:
        del event
        self._dialog.destroy()
        return "break"


class LocalLossComponentsDialog:
    """Lists the components with Add, Edit, Delete and the factory restore."""

    def __init__(self, parent: tk.Misc, service: object, translate: object | None = None) -> None:
        self._translate = translate or Translator("tr").translate
        self._service = service
        self._dialog = tk.Toplevel(parent)
        self._dialog.transient(parent)
        self._dialog.title(self._translate("dialog.local_loss_components"))
        self._dialog.minsize(520, 320)
        frame = ttk.Frame(self._dialog, style="Dialog.TFrame", padding=MD)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        self._tree = ttk.Treeview(frame, columns=("name", "k", "source"), show="headings", height=10,
                                  selectmode="browse")
        for key, label, width, anchor in (("name", self._translate("field.component"), 240, "w"),
                                          ("k", "K", 70, "e"),
                                          ("source", self._translate("field.source"), 130, "w")):
            self._tree.heading(key, text=label)
            self._tree.column(key, width=width, anchor=anchor)
        self._tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self._tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self._tree.configure(yscrollcommand=scroll.set)
        self._tree.bind("<Double-1>", self._edit)
        self._tree.bind("<Return>", self._edit)
        self._tree.bind("<Delete>", self._delete)
        actions = ttk.Frame(frame, style="Dialog.TFrame")
        actions.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(MD, 0))
        actions.columnconfigure(3, weight=1)
        for column, (key, command, style) in enumerate((("common.add", self._add, "Success.TButton"),
                                                         ("common.edit", self._edit, "Secondary.TButton"),
                                                         ("common.delete", self._delete, "Danger.TButton"))):
            ttk.Button(actions, text=self._translate(key), command=command, style=style).grid(
                row=0, column=column, padx=(0 if column == 0 else SM, 0))
        ttk.Button(actions, text=self._translate("action.restore_factory"), command=self._restore,
                   style="Neutral.TButton").grid(row=0, column=4, padx=(SM, 0))
        ttk.Button(actions, text=self._translate("common.close"), command=self._dialog.destroy,
                   style="Neutral.TButton").grid(row=0, column=5, padx=(SM, 0))
        self._dialog.bind("<Escape>", lambda _event: self._dialog.destroy())
        self._refresh()
        self._dialog.grab_set()

    def show(self) -> None:
        """Wait until the window is closed."""
        self._dialog.wait_window()

    def _refresh(self, select: UUID | None = None) -> None:
        for row in self._tree.get_children():
            self._tree.delete(row)
        user = self._translate("library2.manual_user")
        for item in self._service.get_all():
            self._tree.insert("", "end", iid=str(item.id), values=(
                item.name, format_input_number(item.k_coefficient), user if item.source in ("User", "USER_INPUT") else item.source))
        if select is not None and self._tree.exists(str(select)):
            self._tree.selection_set(str(select))

    def _selected(self) -> LocalLossComponent | None:
        chosen = self._tree.selection()
        return next((item for item in self._service.get_all() if str(item.id) == chosen[0]), None) if chosen else None

    def _add(self) -> None:
        created = LocalLossComponentDialog(self._dialog, self._service, translate=self._translate).show()
        self._dialog.grab_set()
        if created is not None:
            self._refresh(created.id)

    def _edit(self, event: object | None = None) -> str:
        del event
        item = self._selected()
        if item is not None:
            edited = LocalLossComponentDialog(self._dialog, self._service, item, translate=self._translate).show()
            self._dialog.grab_set()
            if edited is not None:
                self._refresh(edited.id)
        return "break"

    def _delete(self, event: object | None = None) -> str:
        del event
        item = self._selected()
        if item is not None and messagebox.askyesno(self._translate("dialog.delete_local_loss_component"),
                                                    self._translate("confirm.delete_local_loss_component"),
                                                    parent=self._dialog):
            self._service.delete(item.id)
            self._refresh()
        return "break"

    def _restore(self) -> None:
        if messagebox.askyesno(self._translate("dialog.restore_factory"),
                               self._translate("confirm.restore_factory_components"), parent=self._dialog):
            count = self._service.restore_factory()
            self._refresh()
            messagebox.showinfo(self._translate("dialog.restore_factory"),
                                self._translate("message.factory_restored", count=count), parent=self._dialog)
