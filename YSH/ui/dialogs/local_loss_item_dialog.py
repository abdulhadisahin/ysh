"""Modal editor for local hydraulic-loss rows."""
from __future__ import annotations
import math
import tkinter as tk
from tkinter import messagebox,ttk
from core.local_loss_item import LocalLossItem
from engineering.input_parsing import parse_engineering_float,parse_engineering_integer
from engineering.validation import ValidationError, ValidationIssue
from i18n.translator import Translator
from i18n.validation import render_validation_issue
from ui.theme.spacing import MD, SM
from ui.formatting import format_input_number
class LocalLossItemDialog:
    """Collects one validated local-loss component, optionally filled from the component list."""
    def __init__(self,parent:tk.Misc,item:LocalLossItem|None=None,translate:object|None=None,components:object|None=None)->None:
        """Create an add or edit dialog; ``components`` is the local-loss component list service, if any."""
        self._translate=translate or Translator("tr").translate;self.result:LocalLossItem|None=None;self._components=components
        self._dialog=tk.Toplevel(parent);self._dialog.transient(parent);self._dialog.title(self._translate("dialog.local_loss_item"))
        self._name=tk.StringVar(value="" if item is None else item.name);self._quantity=tk.StringVar(value="" if item is None else str(item.quantity))
        self._coefficient=tk.StringVar(value="" if item is None else format_input_number(item.k_coefficient))
        self._picked=tk.StringVar();self._catalog={}
        frame=ttk.Frame(self._dialog,style="Dialog.TFrame",padding=MD);frame.grid()
        first=0
        if components is not None:
            ttk.Label(frame,text=self._translate("field.catalog_component")).grid(row=0,column=0,sticky="w",pady=SM // 2)
            picker=ttk.Frame(frame,style="Dialog.TFrame");picker.grid(row=0,column=1,padx=(SM,0),pady=SM // 2,sticky="ew")
            self._picker=ttk.Combobox(picker,textvariable=self._picked,state="readonly",width=24);self._picker.pack(side="left")
            self._picker.bind("<<ComboboxSelected>>",self._pick)
            ttk.Button(picker,text=self._translate("action.edit_component_list"),command=self._edit_list,style="Neutral.TButton").pack(side="left",padx=(SM,0))
            self._load_catalog();first=1
        for row,(label,value) in enumerate(((self._translate("field.component"),self._name),(self._translate("field.quantity"),self._quantity),(self._translate("field.local_loss_k"),self._coefficient)),first):
            ttk.Label(frame,text=label).grid(row=row,column=0,sticky="w",pady=SM // 2);ttk.Entry(frame,textvariable=value,width=24 if components is None else 32).grid(row=row,column=1,padx=(SM,0),pady=SM // 2,sticky="w")
        ttk.Button(frame,text=self._translate("common.save"),command=self._save,style="Success.TButton").grid(row=first+3,column=1,sticky="e",pady=MD);self._dialog.grab_set();self._dialog.bind("<Return>",self._save);self._dialog.bind("<Escape>",self._cancel);self._dialog.protocol("WM_DELETE_WINDOW",self._cancel)
    def show(self)->LocalLossItem|None:
        """Wait for Save or Cancel."""
        self._dialog.wait_window();return self.result
    def _load_catalog(self)->None:
        """Fill the picker from the current component list, labelled with each K."""
        self._catalog={f"{c.name} (K = {format_input_number(c.k_coefficient)})":c for c in self._components.get_all()}
        self._picker.configure(values=tuple(self._catalog))
    def _pick(self,event:object|None=None)->None:
        """Copy the picked component's name and K into the entries; the quantity is the user's."""
        component=self._catalog.get(self._picked.get())
        if component is not None:self._name.set(component.name);self._coefficient.set(format_input_number(component.k_coefficient))
    def _edit_list(self)->None:
        """Open the component list window, then show its current content."""
        from ui.dialogs.local_loss_components_dialog import LocalLossComponentsDialog
        LocalLossComponentsDialog(self._dialog,self._components,translate=self._translate).show()
        self._dialog.grab_set();self._picked.set("");self._load_catalog()
    def _save(self,event:object|None=None)->str:
        try:
            name=self._name.get().strip()
            if not name: raise ValidationError(ValidationIssue("required","field.component"))
            quantity=parse_engineering_integer(self._quantity.get(),field_name="Yerel Kayıp Adedi",field_key="field.quantity")
            if quantity < 0: raise ValidationError(ValidationIssue("zero_or_greater","field.quantity"))
            coefficient=parse_engineering_float(self._coefficient.get(),field_name="Yerel Kayıp Katsayısı",field_key="field.local_loss_k")
            if not math.isfinite(coefficient) or coefficient < 0: raise ValidationError(ValidationIssue("zero_or_greater","field.local_loss_k"))
        except ValidationError as error:messagebox.showerror(self._translate("dialog.error"),render_validation_issue(error.issue,type("T",(),{"translate":self._translate})()),parent=self._dialog);return "break"
        self.result=LocalLossItem(name,quantity,coefficient);self._dialog.destroy();return "break"
    def _cancel(self,event:object|None=None)->str:self._dialog.destroy();return "break"
