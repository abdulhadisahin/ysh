"""Native project-context inheritance and frozen engineering-basis integration."""
from uuid import uuid4
import json
import pytest
from dataclasses import replace
from .test_fire_phase5cd_navigation import application, shell
from .test_project_engineering_context import chosen
from ._tk_geometry import settle_geometry
from engineering.catalog_seeds import identity
from i18n.messages_tr import MESSAGES as TR
from i18n.messages_en import MESSAGES as EN


def project(w):
    assert w._create_project('Engineering '+str(uuid4()), '', '', 'fuel')
    return w._engineering_context_controller


def test_context_applies_only_empty_fields_and_explicit_updates(shell):
    w=shell;c=project(w);page=w._pages['discharge_head_loss']
    page._fields['nu'].set('');page._fields['k'].set('')
    context=chosen(c.catalog)
    c.apply(context)
    assert c.read('discharge_head_loss','kinematic_viscosity') is None
    assert c.links['discharge_head_loss']['kinematic_viscosity'].status=='SOURCE_REQUIRED'
    assert c.read('discharge_head_loss','absolute_roughness')==.045
    page._fields['k'].set('.1')
    assert c.links['discharge_head_loss']['absolute_roughness'].status=='OVERRIDE'
    assert json.loads(w._system_context.engineering_defaults_json)=={}
    c.apply(context.changed(surface_profile_id=identity('surface:STAINLESS_NEW')))
    assert c.read('discharge_head_loss','absolute_roughness')==.1
    assert c.links['discharge_head_loss']['absolute_roughness'].status=='STALE'
    c.action('discharge_head_loss','absolute_roughness','keep')
    assert c.read('discharge_head_loss','absolute_roughness')==.1
    c.action('discharge_head_loss','absolute_roughness','update')
    assert c.read('discharge_head_loss','absolute_roughness')==.1
    assert c.links['discharge_head_loss']['absolute_roughness'].status=='OVERRIDE'
    c.action('discharge_head_loss','absolute_roughness','reference')
    assert c.read('discharge_head_loss','absolute_roughness')==.015
    assert c.links['discharge_head_loss']['absolute_roughness'].status=='LINKED'


def test_changing_the_project_material_moves_the_library_epsilon_on_both_pages(shell):
    w=shell;c=project(w);modules=('discharge_head_loss','suction_npsh')
    c.apply(chosen(c.catalog))
    assert [c.read(m,'absolute_roughness') for m in modules]==[.045,.045]
    c.apply(chosen(c.catalog,surface='STAINLESS_NEW'))
    assert [c.read(m,'absolute_roughness') for m in modules]==[.015,.015]
    assert [c.links[m]['absolute_roughness'].status for m in modules]==['LINKED','LINKED']


def test_suction_page_shows_the_recorded_vapour_pressure_and_never_fills_pb(shell):
    w=shell;c=project(w);page=w._pages['suction_npsh']
    before=page._fields['vapour'].get()
    c.apply(chosen(c.catalog))
    w._root.update()
    shown=page._vapour_hint.get()
    assert '100 Pa (0,001 bar)' in shown and '20 °C' in shown and 'D243' in shown
    assert page._fields['vapour'].get()==before  # information only: the user types Pb
    c.apply(chosen(c.catalog,fuel='DMA'))
    w._root.update()
    assert page._vapour_hint.get()==''  # no usable value is recorded for this fluid


def test_project_defaults_roundtrip_and_calculation_overrides_are_local(shell):
    w=shell;c=project(w);c.apply(chosen(c.catalog))
    page=w._pages['discharge_head_loss'];page._fields['k'].set('.1')
    assert c.catalog.references(w._system_context)['absolute_roughness']['default_value']==.045
    c.action('discharge_head_loss','absolute_roughness','project')
    assert c.catalog.references(w._system_context)['absolute_roughness']['default_value']==.1
    state=w._export_all_page_states();service=w._project_persistence_service
    service.save(state);identifier=w._active_project.id
    reopened,_=service.open(identifier)
    w._activate_project(reopened);w._root.update()
    assert w._locked_project_family()=='fuel'
    assert w._system_context.fluid.code=='F76'
    assert w._engineering_context_controller.read('discharge_head_loss','absolute_roughness')==.1
    assert w._export_all_page_states()['engineering_links']==state['engineering_links']


@pytest.mark.parametrize('size',[(1100,700),(1440,900)])
@pytest.mark.parametrize('language',['tr','en'])
def test_context_dialog_geometry_and_localized_contract(shell,size,language):
    from ui.dialogs.project_engineering_context import ProjectEngineeringContextDialog
    from i18n.translator import Translator
    w=shell;c=project(w);c.apply(chosen(c.catalog));old=w._translate
    w._translate=Translator(language).translate
    dialog=None
    try:
        root=w._root;root.deiconify();root.geometry(f'{size[0]}x{size[1]}')
        dialog=ProjectEngineeringContextDialog(w);settle_geometry(root,dialog.window,dialog.selection)
        for widget in dialog.window.winfo_children():
            assert widget.winfo_x()>=0
            assert widget.winfo_x()+widget.winfo_width()<=dialog.window.winfo_width()
        assert dialog.window.winfo_width()<=size[0] and dialog.window.winfo_height()<=size[1]
        assert 'system_family' not in dialog.variables
        # The applied-values table was removed from project settings.
        assert not hasattr(dialog,'tree')
    finally:
        if dialog:dialog.window.destroy()
        w._translate=old


def test_engineering_localization_keys_are_paired():
    keys={key for key in TR if key.startswith('engineering.')}
    assert keys=={key for key in EN if key.startswith('engineering.')}
    for key in keys:assert TR[key] and EN[key] and TR[key]!=key and EN[key]!=key

def test_calculation_freezes_actual_values_and_old_reports_ignore_library(shell,monkeypatch,tmp_path):
    from reporting.models import adapt_snapshot
    from ui.widgets.formula_steps import step_sections
    from .report_text import word_text
    w=shell;c=project(w);page=w._pages['discharge_head_loss']
    # Capture must fail this test immediately instead of opening a modal error.
    def fail(*args,**kwargs):pytest.fail('Snapshot capture failed')
    monkeypatch.setattr('ui.main_window.messagebox.showerror',fail)
    page._fields['nu'].set('');page._fields['k'].set('')
    c.apply(chosen(c.catalog))
    # Reconstruct a pre-v8 saved source link. Loading must retain it, while a
    # new calculation must flag its specification midpoint as stale operating data.
    from services.engineering_value_links import bind
    legacy={'version':1,'links':{'discharge_head_loss':{
        'kinematic_viscosity':bind(c.catalog.references(w._system_context)['kinematic_viscosity'],4).payload(),
        'absolute_roughness':c.links['discharge_head_loss']['absolute_roughness'].payload()}}}
    c.load(legacy)
    for key,value in {'d':'100','q':'25','l':'10','h':'5','nu':'4'}.items():page._fields[key].set(value)
    page._calculate();w._root.update()
    assert page._last_result
    snapshot=page._word_snapshot
    assert snapshot and w._word_is_current(page)
    basis=json.loads(snapshot.formula_steps[0].engineering_basis_json)
    value=next(v for v in basis['values'] if v['reference']['property_name']=='kinematic_viscosity')
    assert value['reference']['source_min']==1.7 and value['reference']['source_max']==4.3
    assert value['reference']['default_value']==3 and value['used_value']==4
    assert value['reference']['default_method']=='DERIVED_MIDPOINT' and value['status']=='STALE'
    assert value['is_override'] and value['pending']['verification']=='SOURCE_REQUIRED'
    assert value['reference']['source_document']=='MIL-DTL-16884R'
    assert any(s.key=='engineering_basis' for s in step_sections(snapshot.formula_steps[0],w._translate))
    report=adapt_snapshot(snapshot,language='en')
    assert report.engineering_basis_json==snapshot.formula_steps[0].engineering_basis_json
    roughness=next(row for row in report.inputs if row.symbol=='k')
    assert roughness.source==EN['source.state.library']
    text=word_text(report)
    assert 'MIL-DTL-16884R' in text and '1.7' in text and '4.3' in text
    from reporting.word_presentation import ReportLanguage
    ui=ReportLanguage('en');unit=value['reference'].get('unit','')
    # The Word report explains the derived midpoint and the used value in sentences instead of printing method/status codes.
    assert ui.tr('word.explain.midpoint',default=ui.number(3),unit=unit) in text
    assert ui.tr('word.explain.used',used=ui.number(4),unit=unit) in text
    assert any(v.source.source_type.value=='USER_INPUT' and not v.is_overridden for step in snapshot.formula_steps for v in step.used_values if v.symbol=='ν')
    frozen=snapshot.evidence_json
    c.catalog.property_records=tuple(replace(r,default_value=900,default_method='USER_DEFINED') if r.property_name=='density' else r for r in c.catalog.property_records)
    assert adapt_snapshot(snapshot,language='en')==report and snapshot.evidence_json==frozen
    c.apply(w._system_context.changed(surface_profile_id=identity('surface:STAINLESS_NEW')))
    assert not w._word_is_current(page)

def test_fire_rule_is_scope_specific_and_frozen(shell):
    from .test_fire_phase5_live_ui import fill_view
    from engineering.fire.hazen_williams_workflow import HWService
    w=shell;assert w._create_project('Fire basis '+str(uuid4()),'','','fire')
    c=w._engineering_context_controller
    context=chosen(c.catalog,fuel='WATER',profile='TL_FFS',line='DELIVERY')
    c.apply(context)
    assert w._fire_workspace.model.service is HWService.WATER
    view=w._fire_workspace.views['hw']
    # Q/Di yields just over 4 m/s; this is not a universal TL requirement.
    fill_view(view,('2000','100','150','120'));view.calculate()
    snapshot=w._fire_workspace.model.snapshots['hw']
    assert snapshot and not json.loads(snapshot.formula_steps[0].engineering_basis_json)['rules']
    c.apply(context.changed(applicability_scope='TL_FFS'))
    assert w._fire_workspace.model.results['hw'] is None
    view.calculate()
    snapshot=w._fire_workspace.model.snapshots['hw']
    assert snapshot
    basis=json.loads(snapshot.formula_steps[0].engineering_basis_json)
    rule=next(r for r in basis['rules'] if r['code']=='TL_FFS_DELIVERY')
    assert rule['status']=='OUT_OF_RANGE' and rule['applicability']=='TL_FFS'
    frozen=snapshot.evidence_json
    c.catalog.rule_records=tuple(replace(r,hard_max=5) if r.code=='TL_FFS_DELIVERY' else r for r in c.catalog.rule_records)
    c.observe()
    assert w._fire_workspace.model.results['hw'] is None
    assert not view.formula._post_word_available()
    assert snapshot.evidence_json==frozen
    c.catalog.reload()
