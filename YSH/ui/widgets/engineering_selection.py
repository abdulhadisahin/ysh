"""Shared catalog selectors. One pipe material (a library material); its roughness record and the rules' material follow from it."""
import tkinter as tk
from tkinter import ttk
from ui.fluid_labels import fluid_labels
from ui.material_labels import material_choice_label
from engineering.system_context import SystemContext,ContextReference
from services.library_scope import material_relevant,profile_relevant
from ui.formatting import format_input_number

SERVICES=('', 'DIESEL_FUEL_DELIVERY','DIESEL_FUEL_SUCTION','SEA_WATER_COOLING','FRESH_WATER_COOLING')

class EngineeringSelectionForm(ttk.Frame):
    def __init__(self,parent,catalog,translate,context=None,*,module=None,family=None):
        super().__init__(parent)
        self.catalog=catalog;self.tr=translate;self.variables={};self.boxes={};self.labels={};self.choices={};self.family=family
        self.columnconfigure(1,weight=1)
        fixed_line=module in ('discharge_head_loss','suction_npsh')
        fields=('fluid','material','profile') if fixed_line else ('fluid','material','service','profile')
        for row,name in enumerate(fields):
            self.labels[name]=ttk.Label(self);self.labels[name].grid(row=row,column=0,sticky='w',padx=(0,10),pady=2)
            self.variables[name]=tk.StringVar()
            box=(ttk.Entry(self,textvariable=self.variables[name],width=12) if name in ('fluid_temperature_c','fluid_salinity_g_kg')
                 else ttk.Combobox(self,textvariable=self.variables[name],state='readonly',width=36))
            box.grid(row=row,column=1,sticky='ew',pady=2);self.boxes[name]=box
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
        if 'fluid_temperature_c' in self.boxes:
            for name in ('fluid_temperature_c','fluid_salinity_g_kg'):
                value=getattr(context,name)
                self.variables[name].set('' if value is None else format_input_number(value))
        materials={material_choice_label(r):r.id for r in self.catalog.material_records
                   if r.id==context.material_id or material_relevant(self.family,r.name,r.designation)}
        self._set('material',{none:None,**materials},context.material_id)
        if 'service' in self.boxes:
            services={none:None,**{self.tr('engineering.service.'+code):code for code in SERVICES if code}}
            if context.service and context.service not in SERVICES:services[context.service]=context.service
            self._set('service',services,context.service or None)
        self._set('profile',{none:None,**{r.name:r.id for r in self.catalog.profile_records if r.id==context.rule_set_id or profile_relevant(self.family,r.name)}},context.rule_set_id)
        for name,label in self.labels.items():label.configure(text=self.tr('engineering.select.'+name))
    def value(self):
        chosen=lambda name:self.choices[name].get(self.variables[name].get())
        fluid=next((r for r in self.catalog.fluid_records if r.id==chosen('fluid')),None)
        material=next((r for r in self.catalog.material_records if r.id==chosen('material')),None)
        if material is not None:surface=self.catalog.surface_for_material(material)
        elif self.context.material_id is None:  # a project saved before the surface was derived keeps its roughness record
            surface=next((r for r in self.catalog.surface_records if r.id==self.context.surface_profile_id),None)
        else:surface=None
        optional={name:chosen(name) or '' for name in ('service','line_type') if name in self.variables}
        if 'fluid_temperature_c' in self.variables:
            from engineering.input_parsing import parse_engineering_float
            for name in ('fluid_temperature_c','fluid_salinity_g_kg'):
                text=self.variables[name].get().strip()
                optional[name]=parse_engineering_float(text,field_name=name) if text else None
        optional.update(fluid_temperature_c=None,fluid_salinity_g_kg=None)
        return self.context.changed(fluid=ContextReference(id=fluid.id,code=fluid.code,name_tr=fluid.name_tr,name_en=fluid.name_en) if fluid else None,
            material_id=material.id if material else None,surface_profile_id=surface.id if surface else None,
            rule_set_id=chosen('profile'),**optional)
