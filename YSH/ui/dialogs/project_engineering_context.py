"""Explicit project defaults and applied calculation values; never a family selector."""
import tkinter as tk
from tkinter import ttk,messagebox
from engineering.system_context import ContextReference
from engineering.catalog_seeds import identity
from dataclasses import replace
from ui.material_labels import material_choice_label

class ProjectEngineeringContextDialog:
    def __init__(self,window):
        self.owner=window;self.controller=window._engineering_context_controller;self.catalog=self.controller.catalog;self.tr=window._translate
        self.window=tk.Toplevel(window._root);self.window.title(self.tr('engineering.context_title'))
        self.window.geometry('940x420');self.window.minsize(760,360);self.window.transient(window._root)
        self.window.columnconfigure(0,weight=1)
        context=window._system_context
        self.header=ttk.Label(self.window,text=window._active_project.name+' · '+self.tr('project.family.'+self.controller.family()),style='Info.TLabel')
        self.header.grid(row=0,column=0,sticky='w',padx=12,pady=6)
        form=ttk.Frame(self.window,padding=(10,4));form.grid(row=1,column=0,sticky='ew');form.columnconfigure(0,weight=3);form.columnconfigure(1,weight=2)
        self.choices={};self.variables={}
        from ui.widgets.engineering_selection import EngineeringSelectionForm
        family=self.controller.family()
        left=ttk.LabelFrame(form,text=self.tr('engineering.section.fluid_material'),padding=8);left.grid(row=0,column=0,sticky='nsew',padx=(0,6));left.columnconfigure(0,weight=1)
        self.selection=EngineeringSelectionForm(left,self.catalog,self.tr,context,family=family,mechanical_row=True)
        self.selection.grid(row=0,column=0,sticky='ew')
        self.variables=self.selection.variables;self.choices=self.selection.choices
        from services.library_scope import scope_choices,material_relevant
        scope_codes=scope_choices(family,context.applicability_scope)
        # Only fire and seawater projects have rule scopes (TL_FFS, TL_LT500). A fuel project has
        # nothing to choose, so the panel is not shown and the stored scope is left untouched.
        scopes={self.tr('engineering.none'):'',**{self.tr('engineering.scope.'+v):v for v in scope_codes}}
        self.choices['applicability']=scopes
        self.variables['applicability']=tk.StringVar(value=next((label for label,value in scopes.items() if value==context.applicability_scope),context.applicability_scope))
        mechanical={self.tr('engineering.none'):None,**{material_choice_label(r):r for r in self.catalog.material_records if r.id==context.material_id or material_relevant(family,r.name,r.designation)}}
        self.choices['mechanical']=mechanical
        selected=next((label for label,record in mechanical.items() if record and record.id==context.material_id),next(iter(mechanical)))
        self.variables['mechanical'].set(selected);self.selection.boxes['mechanical'].configure(values=tuple(mechanical))
        if scope_codes:
            right=ttk.LabelFrame(form,text=self.tr('engineering.section.rules_scope'),padding=8);right.grid(row=0,column=1,sticky='nsew',padx=(6,0));right.columnconfigure(0,weight=1)
            ttk.Label(right,text=self.tr('engineering.applicability')).grid(row=0,column=0,sticky='w')
            ttk.Combobox(right,textvariable=self.variables['applicability'],values=tuple(scopes),width=34).grid(row=1,column=0,sticky='ew')
        else:
            left.grid_configure(columnspan=2,padx=0)
        buttons=ttk.Frame(form);buttons.grid(row=1,column=0,columnspan=2,sticky='e',pady=(6,0))
        ttk.Button(buttons,text=self.tr('engineering.reload'),command=self.reload).pack(side='left',padx=4)
        ttk.Button(buttons,text=self.tr('engineering.apply'),command=self.apply).pack(side='left',padx=4)
        actions=ttk.Frame(self.window,padding=8);actions.grid(row=2,column=0,sticky='new')
        ttk.Button(actions,text=self.tr('common.close'),command=self.window.destroy).pack(side='right')
        ttk.Label(self.window,text=self.tr('engineering.scope_notice' if scope_codes else 'engineering.scope_notice_short'),style='Info.TLabel',wraplength=890).grid(row=3,column=0,sticky='w',padx=12,pady=5)
        # The dialog has no taskbar button, so keep it modal and in front: the main
        # window cannot hide it and every error box is parented to it.
        self.window.bind('<Escape>',lambda _e:self.window.destroy())
        self.window.after_idle(self._bring_to_front)
    def _bring_to_front(self):
        try:
            if not self.window.winfo_exists():return
            self.window.lift();self.window.focus_force();self.window.grab_set()
        except tk.TclError:pass
    def apply(self):
        try:updated=self.selection.value()
        except ValueError:
            messagebox.showerror(self.tr('engineering.context_title'),self.tr('engineering.action_unavailable'),parent=self.window)
            return
        mechanical=self.choices['mechanical'].get(self.variables['mechanical'].get())
        surface=next((r for r in self.catalog.surface_records if r.id==updated.surface_profile_id),None)
        updated=updated.changed(material_id=mechanical.id if mechanical else surface.material_id if surface else None,
            applicability_scope=self.choices['applicability'].get(self.variables['applicability'].get(),self.variables['applicability'].get()))
        try:self.controller.apply(updated)
        except ValueError as error:
            key='engineering.fluid_required' if 'fluid' in str(error).lower() else 'engineering.action_unavailable'
            messagebox.showerror(self.tr('engineering.context_title'),self.tr(key),parent=self.window)
            self._bring_to_front()
    def reload(self):
        self.catalog.reload();self.selection.load(self.owner._system_context);self.controller.observe()
