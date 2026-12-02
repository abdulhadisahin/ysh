"""Shared catalog selectors. Material identity and surface condition are separate."""
import tkinter as tk
from tkinter import ttk
from i18n.catalog_text import catalog_text
from ui.fluid_labels import fluid_labels
from ui.material_labels import material_choice_label
from engineering.system_context import SystemContext,ContextReference
from services.library_scope import material_relevant,profile_relevant
from ui.formatting import format_input_number

SERVICES=('', 'DIESEL_FUEL_DELIVERY','DIESEL_FUEL_SUCTION','SEA_WATER_COOLING','FRESH_WATER_COOLING','LUBE_OIL')

class EngineeringSelectionForm(ttk.Frame):
    def __init__(self,parent,catalog,translate,context=None,*,module=None,family=None,mechanical_row=False):
        super().__init__(parent)
        self.catalog=catalog;self.tr=translate;self.variables={};self.boxes={};self.labels={};self.choices={};self.family=family
        self.columnconfigure(1,weight=1)
        fixed_line=module in ('discharge_head_loss','suction_npsh')
        fields=('fluid','material','surface','profile') if fixed_line else ('fluid','material','surface','service','profile')
        if mechanical_row:fields=fields[:2]+('mechanical',)+fields[2:]  # right under the pipe material it belongs to
        seawater=context is not None and context.system is not None and context.system.code=='SEA_WATER'
        if seawater:
            if module is not None:fields+=('strength_material',)
        for row,name in enumerate(fields):
            self.labels[name]=ttk.Label(self);self.labels[name].grid(row=row,column=0,sticky='w',padx=(0,10),pady=2)
            self.variables[name]=tk.StringVar()
            box=(ttk.Entry(self,textvariable=self.variables[name],width=12) if name in ('fluid_temperature_c','fluid_salinity_g_kg')
                 else ttk.Combobox(self,textvariable=self.variables[name],state='readonly',width=36))
            box.grid(row=row,column=1,sticky='ew',pady=2);self.boxes[name]=box
        self.boxes['material'].bind('<<ComboboxSelected>>',self._material_changed)
        self.load(context or SystemContext())
    def _display_choices(self,raw_values,fallback=None):
        """Map Turkish display label -> stored (English) value; the stored value is what gets saved.

        ``fallback`` formats a raw value that has no translation. Two stored values with the
        same display label stay distinguishable by appending the stored text.
        """
        choices={}
        for raw in dict.fromkeys(raw_values):
            shown=catalog_text(self.tr,raw)
            if shown==raw and fallback is not None:shown=fallback(raw)
            if shown in choices or shown==self.tr('engineering.none'):shown=f'{shown} ({raw})'
            choices[shown]=raw
        return choices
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
        if 'strength_material' in self.boxes:
            self._set('strength_material',{none:None,**{material_choice_label(r):r.id for r in self.catalog.material_records if material_relevant(self.family,r.name,r.designation)}},context.material_id)
        if 'fluid_temperature_c' in self.boxes:
            for name in ('fluid_temperature_c','fluid_salinity_g_kg'):
                value=getattr(context,name)
                self.variables[name].set('' if value is None else format_input_number(value))
        surface=next((r for r in self.catalog.surface_records if r.id==context.surface_profile_id),None)
        material=surface.material_name if surface else None
        family=self.family
        self._set('material',{none:None,**self._display_choices(r.material_name for r in self.catalog.surface_records if r.material_name==material or material_relevant(family,r.material_name,r.name))},material)
        self._surfaces(context.surface_profile_id)
        if 'service' in self.boxes:
            services={none:None,**{self.tr('engineering.service.'+code):code for code in SERVICES if code}}
            if context.service and context.service not in SERVICES:services[context.service]=context.service
            self._set('service',services,context.service or None)
        self._set('profile',{none:None,**{r.name:r.id for r in self.catalog.profile_records if r.id==context.rule_set_id or profile_relevant(family,r.name)}},context.rule_set_id)
        for name,label in self.labels.items():label.configure(text=self.tr('engineering.select.'+name))
    def _surfaces(self,selected=None):
        material=self.choices['material'].get(self.variables['material'].get())
        records=[record for record in self.catalog.surface_records if record.material_name==material]
        labels=self._display_choices((record.surface_condition for record in records),lambda raw:raw.replace('_',' ').title())
        label_of={raw:label for label,raw in labels.items()}
        choices={self.tr('engineering.none'):None}
        for record in records:
            label=label_of[record.surface_condition]
            if label in choices:label=f'{label} · {record.name}'  # same condition twice for one material
            choices[label]=record.id
        self._set('surface',choices,selected)
    def _material_changed(self,event=None):
        self._surfaces()
        # A sole profile is unambiguous, never synthesize a roughness value.
        if len(self.choices['surface'])==2:self.variables['surface'].set(tuple(self.choices['surface'])[1])
    def value(self):
        chosen=lambda name:self.choices[name].get(self.variables[name].get())
        fluid=next((r for r in self.catalog.fluid_records if r.id==chosen('fluid')),None)
        surface=next((r for r in self.catalog.surface_records if r.id==chosen('surface')),None)
        optional={name:chosen(name) or '' for name in ('service','line_type') if name in self.variables}
        if 'strength_material' in self.variables:
            optional['material_id']=chosen('strength_material')
        if 'fluid_temperature_c' in self.variables:
            from engineering.input_parsing import parse_engineering_float
            for name in ('fluid_temperature_c','fluid_salinity_g_kg'):
                text=self.variables[name].get().strip()
                optional[name]=parse_engineering_float(text,field_name=name) if text else None
        optional.update(fluid_temperature_c=None,fluid_salinity_g_kg=None)
        return self.context.changed(fluid=ContextReference(id=fluid.id,code=fluid.code,name_tr=fluid.name_tr,name_en=fluid.name_en) if fluid else None,
            surface_profile_id=surface.id if surface else None,rule_set_id=chosen('profile'),**optional)
