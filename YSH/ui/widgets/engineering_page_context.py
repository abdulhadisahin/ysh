"""Compact project-linked engineering identity; overrides require an explicit action."""
import tkinter as tk
from tkinter import ttk, messagebox
from i18n.catalog_text import catalog_text
from ui.fluid_labels import fluid_label,fluid_labels
from ui.formatting import format_input_number
from ui.widgets.choice_width import choice_width

def rule_summary(rule,tr):
    """Present recorded limits and sources without inferring missing metadata."""
    lo,hi=(rule.hard_min,rule.hard_max) if rule.rule_nature=='HARD_LIMIT' else (rule.recommended_min,rule.recommended_max)
    bounds=('≥ '+format_input_number(lo) if lo is not None else '')+(' · ' if lo is not None and hi is not None else '')+('≤ '+format_input_number(hi) if hi is not None else '')
    source=' · '.join(str(catalog_text(tr,value)) for value in (rule.source_authority,rule.source_document,rule.source_edition,rule.source_clause) if value)
    scope=tr('engineering.scope.'+rule.applicability) if rule.applicability else tr('engineering.scope_unrecorded')
    if rule.applicability and scope=='engineering.scope.'+rule.applicability:scope=rule.applicability
    from engineering.source_verification import record_evidence,evidence_rows
    proof=record_evidence(rule)
    metadata='\n'+' · '.join(label+': '+value for label,value in evidence_rows(proof.payload(),tr)) if proof else ''
    return (catalog_text(tr,rule.name)+': '+bounds+' '+rule.unit+' · '+tr('engineering.nature.'+rule.rule_nature)+'\n'+
            tr('engineering.source')+': '+(source or tr('engineering.status.SOURCE_REQUIRED'))+' · '+scope+' · '+
            tr('engineering.verification.'+rule.verification)+metadata)

class EngineeringPageContext(ttk.Frame):
    def __init__(self,parent,controller,module):
        super().__init__(parent)
        self.controller=controller;self.module=module;self.columnconfigure(0,weight=1)
        # Level 1: one line that always says what the calculation runs on. The choices (level 2) open on request.
        self.strip=ttk.Frame(self);self.strip.grid(row=0,column=0,sticky='ew');self.strip.columnconfigure(0,weight=1)
        self.context_line=ttk.Label(self.strip,anchor='w');self.context_line.grid(row=0,column=0,sticky='ew')
        self.edit_toggle=ttk.Button(self.strip,command=self._toggle_editor);self.edit_toggle.grid(row=0,column=1,sticky='e',padx=(8,0))
        self.editor=ttk.Frame(self);self.editor.columnconfigure(3,weight=1)  # spare width goes to the right of the note, not into the boxes
        self._editor_open=False
        self.fluid_label=ttk.Label(self.editor);self.fluid_label.grid(row=0,column=0,sticky='w',padx=(0,10))
        self.fluid_box=ttk.Combobox(self.editor,state='disabled',width=32);self.fluid_box.grid(row=0,column=1,sticky='w')
        self.material_label=ttk.Label(self.editor);self.material_label.grid(row=1,column=0,sticky='w',padx=(0,10),pady=(4,0))
        self.material_box=ttk.Combobox(self.editor,state='disabled',width=32);self.material_box.grid(row=1,column=1,sticky='w',pady=(4,0))
        # The material box is read-only: say once where it is changed (always true, with or without a per-calculation choice).
        self.material_hint=ttk.Label(self.editor,style='Info.TLabel');self.material_hint.grid(row=1,column=2,sticky='w',padx=(10,0),pady=(4,0))
        # One row for the three ways of changing the choice, so each reads as acting on the whole choice, not on one box.
        self.actions=ttk.Frame(self.editor);self.actions.grid(row=2,column=0,columnspan=4,sticky='w',pady=(8,0))
        self.project_button=ttk.Button(self.actions,command=controller.window._open_system_context);self.project_button.pack(side='left')
        self.override_button=ttk.Button(self.actions,command=lambda:controller.open_module_context(module));self.override_button.pack(side='left',padx=(8,0))
        self.surface=ttk.Label(self.editor,style='Info.TLabel',wraplength=650);self.surface.grid(row=3,column=0,columnspan=4,sticky='w',pady=(6,0))
        # Sources, limits and catalogue values are kept one click away so the band
        # stays short; the one-line state above always remains visible.
        self.details_toggle=ttk.Button(self.editor,command=self._toggle_details)
        self.details_toggle.grid(row=4,column=0,sticky='w',pady=(2,0))
        self.details=ttk.Frame(self.editor);self.details.columnconfigure(0,weight=1)
        self._details_open=False
        self.summary=ttk.Label(self.details,style='Info.TLabel',wraplength=650);self.summary.grid(row=0,column=0,sticky='ew')
        self.rules=ttk.Label(self.details,style='Info.TLabel',wraplength=650)
        self.rules.grid(row=1,column=0,sticky='ew')
        if module in ('discharge_head_loss','suction_npsh'):
            self._build_fluid_controls()
        self.bind('<Configure>',self._fit)
        self._initial_texts()
        self._apply_editor_visibility()

    def _toggle_editor(self):
        self._editor_open=not self._editor_open
        self._apply_editor_visibility()

    def _links_stale(self):
        links=self.controller.links.get(self.module,{})
        return any(link.stale for name,link in links.items() if name in ('density','kinematic_viscosity'))

    def _apply_editor_visibility(self):
        """Show the fluid/material choices only on request; a pending update/keep decision always stays in view."""
        if self._editor_open:self.editor.grid(row=1,column=0,sticky='ew',pady=(4,0))
        else:self.editor.grid_remove()
        if hasattr(self,'operating'):
            show=self._editor_open or self._links_stale()
            (self.guidance.grid if show else self.guidance.grid_remove)()
        try:
            tr=self.controller.window._translate
            self.edit_toggle.configure(text=tr('disclosure.change_close' if self._editor_open else 'disclosure.change_open'))
        except Exception:
            pass

    def _fluid_not_listed(self):
        """True when the page's fluid is set but is not among the fluids this page can offer."""
        try:
            context=self.controller.context_for(self.module)
            choices=getattr(self,'fluid_choices',None)
            return bool(hasattr(self,'operating') and choices is not None and self.controller.family() and context.fluid_id is not None
                        and context.fluid_id not in set(choices.values()))
        except Exception:
            return False

    def _refresh_line(self,tr,state_key):
        """The always-visible summary: fluid, pipe material and where the values come from."""
        none=tr('context.line.none')
        fluid=self.fluid_box.get().strip() or none
        if self._fluid_not_listed():fluid+=' '+tr('context.line.fluid_missing')
        material=self.material_box.get().strip() or none
        source=tr('context.line.'+state_key)
        self.context_line.configure(text=tr('context.line.fluid')+': '+fluid+'  ·  '+tr('context.line.material')+': '+material+'  ·  '+tr('context.line.source')+': '+source)

    def _toggle_details(self):
        self._details_open=not self._details_open
        if self._details_open:self.details.grid(row=5,column=0,columnspan=4,sticky='ew')
        else:self.details.grid_remove()
        self._refresh_details_toggle()

    def _refresh_details_toggle(self):
        try:
            tr=self.controller.window._translate
            self.details_toggle.configure(text=tr('engineering.details_hide' if self._details_open else 'engineering.details_show'))
        except Exception:
            pass

    def _initial_texts(self):
        """Label the band even before any project exists; refresh() takes over once a context loads."""
        self._refresh_details_toggle()
        try:
            tr=self.controller.window._translate
            self.fluid_label.configure(text=tr('engineering.select.fluid'))
            self.material_label.configure(text=tr('engineering.select.material'))
            self.material_hint.configure(text=tr('engineering.material_hint'))
            self.project_button.configure(text=tr('engineering.edit_project'))
            self.override_button.configure(text=tr('engineering.edit_module'))
            if hasattr(self,'operating'):
                self.project_fluid.configure(text=tr('engineering.use_project'))
            self._refresh_line(tr,'none')
        except Exception:
            return

    def _build_fluid_controls(self):
        """Fluid choice only: the user enters density/viscosity; no temperature or pressure is asked."""
        from ui.widgets.numeric_input import numeric_entry
        self.fluid_box.configure(state='readonly')
        self.operating=ttk.Frame(self);self.operating.grid(row=2,column=0,sticky='ew')
        # Operating conditions are no longer asked for; the variables stay empty so
        # a fluid is always applied without temperature, salinity or pressure.
        self.conditions={name:tk.StringVar(self) for name in ('temperature','salinity','pressure')}
        self._loading_conditions=False;self._shown_context=None
        self.fluid_box.bind('<<ComboboxSelected>>',self._fluid_selected)
        self.controller.window._pages[self.module]._fluid_preflight=self._apply_fluid
        self.operating.columnconfigure(2,weight=1)  # spare width goes to the hint, not between entry and hint
        self.project_fluid=ttk.Button(self.actions,command=self._project_fluid);self.project_fluid.pack(side='left',padx=(8,0))
        page=self.controller.window._pages[self.module]
        self.density_hint=getattr(page,'_density_hint',None) or tk.StringVar(self)
        page._density_hint=self.density_hint
        self.vapour_hint=getattr(page,'_vapour_hint',None) or tk.StringVar(self)
        page._vapour_hint=self.vapour_hint
        self.viscosity_hint=getattr(page,'_viscosity_hint',None) or tk.StringVar(self)
        page._viscosity_hint=self.viscosity_hint
        if self.module=='discharge_head_loss':
            self.density_label=ttk.Label(self.operating);self.density_label.grid(row=0,column=0,sticky='w',pady=(4,0))
            numeric_entry(self.operating,textvariable=page._fields['fluid_density']).grid(row=0,column=1,sticky='w',padx=6,pady=(4,0))
            ttk.Label(self.operating,textvariable=self.density_hint,style='Info.TLabel',wraplength=420).grid(row=0,column=2,sticky='w',pady=(4,0))
        self.guidance=ttk.Label(self.operating,style='Info.TLabel',wraplength=620);self.guidance.grid(row=1,column=0,columnspan=3,sticky='w',pady=(4,0))
        self.fluid_actions=ttk.Frame(self.operating);self.fluid_actions.grid(row=2,column=0,columnspan=3,sticky='w')
        self.update_fluid=ttk.Button(self.fluid_actions,command=lambda:self._link_action('update'));self.update_fluid.pack(side='left')
        self.keep_fluid=ttk.Button(self.fluid_actions,command=lambda:self._link_action('keep'));self.keep_fluid.pack(side='left',padx=6)

    def _fluid_selected(self,*_args):
        self._draft_changed()
        self._apply_fluid()

    def _density_hint_text(self,context,tr):
        """Information only: the recorded density range of the chosen fluid."""
        if context.fluid_id is None:return ''
        try:record=self.controller.catalog.references(context).get('density') or {}
        except Exception:return ''
        low,high=record.get('source_min'),record.get('source_max')
        if low is None and high is None:
            # Only seawater gets a quoted reference value; fresh water shows nothing.
            profile=self.controller.catalog.completion.profiles.get(context.fluid_id)
            kind=getattr(profile,'classification','')
            if kind=='SEA_WATER':return tr('engineering.density_hint_seawater')
            return ''
        temperature=record.get('reference_temperature_c')
        g=lambda v:None if v is None else format_input_number(format(float(v),'g'))
        low,high,temperature=g(low),g(high),g(temperature)
        at=' ('+tr('engineering.density_hint_at',t=temperature)+')' if temperature is not None else ''
        if low is not None and high is not None:text=tr('engineering.density_hint_range',low=low,high=high)
        else:text=tr('engineering.density_hint_max',high=high) if high is not None else tr('engineering.density_hint_min',low=low)
        return text+at

    def _viscosity_hint_text(self,context,tr):
        """Information only, like the density line: the recorded kinematic-viscosity range of the chosen fluid. The value is never
        filled in (it depends on the working temperature, which the program does not ask for); the user types it."""
        if context.fluid_id is None:return ''
        try:record=self.controller.catalog.references(context).get('kinematic_viscosity') or {}
        except Exception:return ''
        low,high=record.get('source_min'),record.get('source_max')
        if low is None and high is None:return ''
        temperature=record.get('reference_temperature_c')
        g=lambda v:None if v is None else format_input_number(format(float(v),'g'))
        low,high,temperature=g(low),g(high),g(temperature)
        at=' ('+tr('engineering.density_hint_at',t=temperature)+')' if temperature is not None else ''
        if low is not None and high is not None:text=tr('engineering.viscosity_hint_range',low=low,high=high)
        else:text=tr('engineering.viscosity_hint_max',high=high) if high is not None else tr('engineering.viscosity_hint_min',low=low)
        return text+at

    def _vapour_hint_text(self,context,tr):
        """Information only: the recorded vapour pressure of the chosen fluid, shown in Pa and bar (the Pb unit box
        starts at bar). Nothing is filled in; fluids without a record show nothing, and the library holds the details."""
        try:record=self.controller.catalog.vapor_pressure(context.fluid_id)
        except Exception:return ''
        if not record:return ''
        from engineering.units import convert_pressure
        try:
            nominal,low,high=(None if record.get(k) is None else convert_pressure(record[k],record.get('unit') or 'Pa','Pa')
                for k in ('source_nominal','source_min','source_max'))
        except (ValueError,TypeError):return ''
        pa=lambda v:format_input_number(format(float(v),'.4g'))
        bar=lambda v:format_input_number(format(convert_pressure(v,'Pa','bar'),'.3g'))
        temperature=record.get('reference_temperature_c')
        at=', '+tr('engineering.density_hint_at',t=format_input_number(format(float(temperature),'g'))) if temperature is not None else ''
        if low is not None and high is not None and low!=high:
            text=tr('engineering.vapour_hint_range',pa_low=pa(low),pa_high=pa(high),bar_low=bar(low),bar_high=bar(high),at=at)
        else:
            value=nominal if nominal is not None else low if low is not None else high
            if value is None:return ''
            text=tr('engineering.vapour_hint_value',pa=pa(value),bar=bar(value),at=at)
        source=catalog_text(tr,record.get('source_document') or '')
        return text+' '+tr('engineering.vapour_hint_source',source=source) if source else text

    def _link_action(self,action):
        for name in ('density','kinematic_viscosity'):
            link=self.controller.links.get(self.module,{}).get(name)
            if link and link.stale:self.controller.action(self.module,name,action)

    def _project_fluid(self):
        self.controller.use_project_fluid(self.module)

    def _apply_fluid(self):
        from engineering.input_parsing import parse_engineering_float
        try:
            if not self.controller.family():return True
            values={k:parse_engineering_float(v.get(),field_name=k) if v.get().strip() else None for k,v in self.conditions.items()}
            fluid_id=self.fluid_choices.get(self.fluid_box.get())
            if fluid_id is None and not any(v is not None for v in values.values()):
                # No offered fluid is picked: either none is chosen, or the project's own fluid is no longer in the
                # list (removed, inactive, no density data). Nothing can be bound then, so the typed density and
                # viscosity are used as entered instead of refusing to calculate.
                if self.module not in self.controller.hydraulic_modules:
                    self.controller.hydraulic_modules.add(self.module)
                    self.controller._apply_module_context(self.module,fluid_only=True)
                return True
            self.controller.select_fluid(self.module,fluid_id,values['temperature'],values['salinity'],values['pressure'])
            return True
        except ValueError as error:
            tr=self.controller.window._translate
            if 'fluid' in str(error).lower():text=tr('engineering.fluid_required')
            else:text=tr('engineering.action_unavailable')+'\n\n'+tr('engineering.action_detail',reason=str(error))
            messagebox.showerror(tr('engineering.context_title'),text,parent=self)
            return False

    def _draft_changed(self,*_args):
        if self._loading_conditions:return
        page=self.controller.window._pages[self.module]
        pressure=getattr(page,'_pressure_panel',None)
        if pressure is not None:pressure.clear()
        page._engineering_context_stale=True
        if hasattr(page,'_formula_panel'):page._formula_panel.refresh_post_tools()
        self.controller.window._mark_workspace_dirty()
    def _fit(self,event):
        for widget in (self.surface,self.summary,self.rules):widget.configure(wraplength=max(240,event.width-10))
    def refresh(self,text):
        c=self.controller;tr=c.window._translate;context=c.context_for(self.module)
        surface=next((r for r in c.catalog.surface_records if r.id==context.surface_profile_id),None)
        material=next((r for r in c.catalog.material_records if r.id==context.material_id),None)
        self.fluid_label.configure(text=tr('engineering.select.fluid'))
        self._refresh_details_toggle()
        self.material_label.configure(text=tr('engineering.select.material'))
        self.material_hint.configure(text=tr('engineering.material_hint'))
        fluids=c.catalog.selectable_fluids(c.family()) if hasattr(self,'operating') else c.catalog.fluid_records
        self.fluid_choices={label:fluid.id for label,fluid in fluid_labels(tr,fluids).items()}
        self.fluid_box.configure(values=tuple(self.fluid_choices),state='readonly' if hasattr(self,'operating') and c.family() else 'disabled')
        from services.library_scope import material_relevant
        from ui.material_labels import material_choice_label
        materials=tuple(material_choice_label(r,tr) for r in c.catalog.material_records if material_relevant(c.family(),r.name,r.designation))
        self.material_box.configure(values=materials)
        width=choice_width((*self.fluid_choices,*materials))  # both boxes as wide as their longest choice, not as the window
        self.fluid_box.configure(width=width);self.material_box.configure(width=width)
        changed=not hasattr(self,'operating') or self._shown_context!=context
        shown_fluid=next((label for label,identifier in self.fluid_choices.items() if identifier==context.fluid_id),
                         fluid_label(tr,context.fluid) if context.fluid else tr('engineering.none'))
        # The box always names the project's fluid the way the list does, also when the context did not change but the list was
        # rebuilt (a new process builds it before the language and the project are in place).
        if changed or self.fluid_box.get()!=shown_fluid:self.fluid_box.set(shown_fluid)
        if hasattr(self,'operating'):
            self._loading_conditions=True
            self.project_fluid.configure(text=tr('engineering.use_project'))
            self.density_hint.set(self._density_hint_text(context,tr))
            self.vapour_hint.set(self._vapour_hint_text(context,tr))
            self.viscosity_hint.set(self._viscosity_hint_text(context,tr))
            self.guidance.configure(text=tr('hydro.fluid.notice'))
            self.update_fluid.configure(text=tr('engineering.action.update'));self.keep_fluid.configure(text=tr('engineering.action.keep'))
            stale=any(link.stale for name,link in c.links.get(self.module,{}).items() if name in ('density','kinematic_viscosity'))
            (self.fluid_actions.grid if stale else self.fluid_actions.grid_remove)()
            if self.module=='discharge_head_loss':self.density_label.configure(text=tr('hydro.fluid.density_reference'))
            self._loading_conditions=False;self._shown_context=context
        # A project saved before the surface was derived from the material has only the roughness record: show its metal.
        self.material_box.set(material_choice_label(material,tr) if material else catalog_text(tr,surface.material_name) if surface else tr('engineering.none'))
        state=tr('engineering.status.OVERRIDE') if self.module in c.module_contexts else tr('engineering.status.LINKED') if context.fluid or surface or material else tr('engineering.status.MANUAL')
        surface_text=''
        if material and not surface:surface_text=tr('engineering.no_roughness_record')+' · '
        if surface:
            epsilon=format_input_number(surface.roughness_mm)+' mm' if surface.roughness_mm is not None else tr('engineering.status.SOURCE_REQUIRED')
            surface_text=tr('engineering.select.surface')+': '+(lambda raw,shown:shown if shown!=raw else raw.replace('_',' ').title())(surface.surface_condition,catalog_text(tr,surface.surface_condition))+' · ε: '+epsilon+' · '
        self.surface.configure(text=surface_text+state)
        self._refresh_line(tr,'override' if self.module in c.module_contexts else 'linked' if context.fluid or surface or material else 'none')
        if self.module=='discharge_head_loss':
            density=c.catalog.hydraulic_references(context).get('density')
            pressure=getattr(c.window._pages[self.module],'_pressure_panel',None)
            if pressure is not None:
                pressure.observe_fluid((context.fluid_id,context.fluid_temperature_c,context.fluid_salinity_g_kg,context.fluid_reference_pressure_mpa))
            if density:
                value=density.get('default_value')
                shown=format_input_number(value)+' '+density['unit'] if value is not None else tr('engineering.status.SOURCE_REQUIRED')
                temperature=density.get('reference_temperature_c')
                if temperature is not None:shown+=' @ '+format_input_number(temperature)+' °C'
                text=tr('engineering.density_reference')+': '+shown+'\n'+text
        fluid_profile=c.catalog.completion.profiles.get(context.fluid_id) if hasattr(self,'operating') and context.fluid_id else None
        if fluid_profile is not None:
            klass=fluid_profile.classification
            if klass=='SEA_WATER' and context.fluid_salinity_g_kg is None:text=tr('hydro.salinity_required')+'\n'+text
            elif klass in ('SEA_WATER','FRESH_WATER') and context.fluid_temperature_c is None:text=tr('hydro.temperature_required')+'\n'+text
        self.summary.configure(text=text)
        line={'discharge_head_loss':'DELIVERY','suction_npsh':'SUCTION'}.get(self.module)
        if line or c.family()=='seawater':
            details=[tr('engineering.module_line',line=tr('engineering.line.'+line))] if line else []
            if c.family():
                for rule in c.catalog.matching_rules(context,c.family(),self.module):
                    if rule.verification!='SOURCE_REQUIRED' and any(v is not None for v in (
                        rule.hard_min,rule.hard_max,rule.recommended_min,rule.recommended_max)):
                        details.append(rule_summary(rule,tr))
            self.rules.configure(text='\n'.join(details));self.rules.grid(row=1,column=0,sticky='ew')
        else:self.rules.grid_remove()
        self.project_button.configure(text=tr('engineering.edit_project'),state='normal' if c.family() else 'disabled')
        self.override_button.configure(text=tr('engineering.edit_module'))
        self._apply_editor_visibility()
        has_details=bool(str(self.summary.cget('text')).strip() or (self.rules.winfo_manager() and str(self.rules.cget('text')).strip()))
        if has_details:self.details_toggle.grid()
        else:
            self.details_toggle.grid_remove();self.details.grid_remove();self._details_open=False
