"""Shared catalog selectors. One pipe material (a library material); its roughness record and the rules' material follow from it."""
import tkinter as tk
from tkinter import ttk
from i18n.catalog_text import catalog_text
from ui.fluid_labels import fluid_labels
from ui.material_labels import material_choice_label
from engineering.system_context import SystemContext,ContextReference
from services.library_scope import material_relevant,profile_relevant
from ui.widgets.choice_width import choice_width

class EngineeringSelectionForm(ttk.Frame):
    def __init__(self,parent,catalog,translate,context=None,*,module=None,family=None):
        """The same three choices for the project and for every page; `module` is accepted so callers need not change."""
        super().__init__(parent)
        self.catalog=catalog;self.tr=translate;self.variables={};self.boxes={};self.labels={};self.choices={};self.family=family
        for row,name in enumerate(('fluid','material','profile')):
            self.labels[name]=ttk.Label(self);self.labels[name].grid(row=row,column=0,sticky='w',padx=(0,10),pady=2)
            self.variables[name]=tk.StringVar()
            box=ttk.Combobox(self,textvariable=self.variables[name],state='readonly',width=36)
            box.grid(row=row,column=1,sticky='w',pady=2);self.boxes[name]=box
        self.load(context or SystemContext())
    def _set(self,name,choices,selected):
        self.choices[name]=choices;self.boxes[name].configure(values=tuple(choices))
        self.variables[name].set(next((label for label,value in choices.items() if value==selected),next(iter(choices))))
    def load(self,context):
        self.context=context;none=self.tr('engineering.none')
        fluid_choices={none:None}
        seawater=context.system is not None and context.system.code=='SEA_WATER'
        for label,fluid in fluid_labels(self.tr,self.catalog.selectable_fluids(self.family) if self.family else self.catalog.project_fluids('seawater') if seawater else self.catalog.fluid_records).items():
            fluid_choices[label if label not in fluid_choices else label+' · '+fluid.code]=fluid.id
        self._set('fluid',fluid_choices,context.fluid_id)
        if seawater:self.boxes['fluid'].configure(state='disabled')
        materials={material_choice_label(r,self.tr):r.id for r in self.catalog.material_records
                   if r.id==context.material_id or material_relevant(self.family,r.name,r.designation)}
        self._set('material',{none:None,**materials},context.material_id)
        self._set('profile',{none:None,**{str(catalog_text(self.tr,r.name)):r.id for r in self.catalog.profile_records if r.id==context.rule_set_id or profile_relevant(self.family,r.name)}},context.rule_set_id)
        width=choice_width(label for choices in self.choices.values() for label in choices)  # one width: boxes fit their text, not the window
        for box in self.boxes.values():box.configure(width=width)
        for name,label in self.labels.items():label.configure(text=self.tr('engineering.select.'+name))
    def value(self):
        chosen=lambda name:self.choices[name].get(self.variables[name].get())
        fluid=next((r for r in self.catalog.fluid_records if r.id==chosen('fluid')),None)
        material=next((r for r in self.catalog.material_records if r.id==chosen('material')),None)
        if material is not None:surface=self.catalog.surface_for_material(material)
        elif self.context.material_id is None:  # a project saved before the surface was derived keeps its roughness record
            surface=next((r for r in self.catalog.surface_records if r.id==self.context.surface_profile_id),None)
        else:surface=None
        # Service and line type are not asked here; the project keeps whatever it already carries (old files).
        optional=dict(fluid_temperature_c=None,fluid_salinity_g_kg=None)
        return self.context.changed(fluid=ContextReference(id=fluid.id,code=fluid.code,name_tr=fluid.name_tr,name_en=fluid.name_en) if fluid else None,
            material_id=material.id if material else None,surface_profile_id=surface.id if surface else None,
            rule_set_id=chosen('profile'),**optional)
