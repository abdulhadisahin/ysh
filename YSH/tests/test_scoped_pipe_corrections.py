"""Scoped UI/source corrections: no new DN or warning thresholds."""
from dataclasses import replace
from uuid import uuid4

import pytest

from engineering.pipe_design.models import WallThicknessInput, WallThicknessResult
from engineering.pipe_design.wall_standards import (
    auxiliary_cuni_stress, minimum_wall, recommend_wall, verified_nominal_walls,
)
from services.pipe_design_service import PipeDesignService
from i18n.translator import Translator


@pytest.mark.parametrize('designation',['CuNiFe10','CuNi10Fe'])
@pytest.mark.parametrize('diameter',[20.,108.,159.,508.])
def test_cuni_allowable_stress_is_direct(material_service,pipe_size_service,engineering_constant_service,designation,diameter):
    material=material_service.create_material(name='Alloy '+str(uuid4()),designation=designation,yield_strength_mpa=200.,roughness_mm=.0015)
    service=PipeDesignService(material_service,pipe_size_service,engineering_constant_service)
    result=service.calculate(wall=WallThicknessInput(diameter,8.,200.,1.8,1.,.5),material_id=material.id,
                             system_family='seawater')
    assert result.wall_thickness.allowable_stress_mpa==68.
    assert result.wall_thickness.base_wall_thickness_mm==diameter*8/(20*68+8)
    rule=result.trace['allowable_stress_rule']
    assert rule['source']=='DPO Standardı' and not rule['tl_temperature_verified']
    # Only EEMUA 144 ODs have a recorded nominal wall; others (e.g. 20 mm) stay unresolved.
    assert result.wall_thickness.selected_standard_wall_thickness_mm=={108.:3.,159.:3.,508.:8.5}.get(diameter)
    from engineering.formula.pipe import legacy_pipe_steps
    stress=next(s for s in legacy_pipe_steps(result) if s.step_id=='pipe.stress')
    assert stress.formula_text=='σallow = σCuNi'  # symbolic: the value is a bound variable, so a changed assumption never contradicts the text
    assert [(v.symbol,v.value,v.unit) for v in stress.variables]==[('σCuNi',68.,'MPa')]


def test_stress_scope_and_other_materials_unchanged():
    assert auxiliary_cuni_stress('316L','seawater') is None
    assert auxiliary_cuni_stress('CuNi10Fe','fire') is None and auxiliary_cuni_stress('CuNi10Fe',None) is None
    assert auxiliary_cuni_stress('P235TR2','fuel') is None
    for family in ('seawater','fuel'):  # a fuel project takes the same value (the user asked for CuNi10Fe to be selectable there)
        direct=auxiliary_cuni_stress('CuNi10Fe',family)
        assert direct['value_mpa']==68 and direct['source']=='DPO Standardı' and not direct['tl_temperature_verified']


def test_scoped_cuni_choice_needs_no_invented_library_properties(material_service,pipe_size_service,engineering_constant_service):
    service=PipeDesignService(material_service,pipe_size_service,engineering_constant_service)
    before=tuple(m.to_dict() for m in material_service.get_all_materials())
    from engineering.pipe_design.wall_standards import cuni_wall_material
    reference=cuni_wall_material()
    assert reference not in service.get_all_materials(system_family='fire') and reference not in service.get_all_materials()
    assert reference in service.get_all_materials(system_family='fuel')
    assert reference in service.get_all_materials(system_family='seawater')
    result=service.calculate(wall=WallThicknessInput(159,8,None,1.8,1,.5),material_id=reference.id,system_family='seawater')
    assert result.wall_thickness.allowable_stress_mpa==68
    assert result.trace['allowable_stress_rule']['source']=='DPO Standardı'
    assert tuple(m.to_dict() for m in material_service.get_all_materials())==before


def test_minimum_is_not_nominal_and_exact_unrounded_comparison():
    records=verified_nominal_walls('316L',168.3,'seawater')
    assert minimum_wall('CuNi10Fe',159)==(2.5,'8.7')
    assert minimum_wall('CuNi10Fe',168.3)==(None,'8.7')  # Never bridge table gaps.
    # TL Table 8.7 (copper alloys) wins over the project document's 4 mm for DN250/DN300.
    assert [minimum_wall('CuNi10Fe',od)[0] for od in (219.1,267,273,323.9,368)]==[3.,3.,3.5,3.5,3.5]
    for required,expected in [(2.299999999999,2.6),(2.6,3.2),(3.199999999999,3.2),(3.2,4.5)]:
        basis=recommend_wall(required,'316L',168.3,'seawater',records)
        assert basis['nominal_wall_mm']==expected
        assert basis['nominal_wall_mm']>required
        assert basis['nominal_wall_mm']>=basis['minimum_wall_mm']
    assert recommend_wall(2,'CuNi10Fe',168.3,'seawater',records)['nominal_wall_mm'] is None
    assert recommend_wall(2,'316L',168.3,'fuel',records)['nominal_wall_mm'] is None
    assert not verified_nominal_walls('CuNi10Fe',168.3,'seawater')
    assert not verified_nominal_walls('316L',159,'seawater')


def test_legacy_null_wall_round_trip():
    result=WallThicknessResult(100,1,0,1,2)
    assert WallThicknessResult.from_dict(result.to_dict())==result
    invalid=result.to_dict();invalid['allowable_stress_mpa']=None
    with pytest.raises(TypeError):WallThicknessResult.from_dict(invalid)


def test_selection_wording_does_not_rename_sources():
    assert Translator('tr').translate('selection.standard')=='Standart'
    assert Translator('en').translate('selection.standard')=='Standard'
    assert 'Kütüphane' in Translator('tr').translate('result.source_library')


@pytest.mark.parametrize('value,status',[(7,'OK'),(7.1,'WARNING'),(7.7,'WARNING'),(7.71,'OUT_OF_RANGE'),(35,'CRITICAL'),(99,'CRITICAL')])
def test_historical_colour_thresholds_unchanged(value,status):
    from engineering.catalog_seeds import d243_rule
    from engineering.rule_evaluation import rule_status
    assert rule_status(d243_rule(),value)==status


def test_cuni10_nominal_wall_from_eemua_144_for_seawater_and_fuel():
    records=verified_nominal_walls('CuNi10Fe',159,'seawater')
    assert [r.thickness_mm for r in records]==[3.0]
    basis=recommend_wall(1.801754,'CuNi10Fe',159,'seawater',records)
    assert basis['nominal_wall_mm']==3.0 and basis['status']=='MATCH'
    assert basis['nominal_standard'].startswith('EEMUA 234')
    assert basis['nominal_note']=='pipe.nominal_secondary_source' and basis['nominal_publication_date']=='2016'
    assert basis['nominal_wall_mm']>=basis['minimum_wall_mm']==2.5
    # A wall at or above the table value gives no recommendation, never a guess.
    assert recommend_wall(3.0,'CuNi10Fe',159,'seawater',records)['nominal_wall_mm'] is None
    assert not verified_nominal_walls('CuNi10Fe',159,'fire')  # fire-water projects do not offer CuNi
    assert verified_nominal_walls('CuNi10Fe',159,'fuel')[0].thickness_mm==3.0  # a fuel project takes the same EEMUA series
    assert not verified_nominal_walls('CuNi10Fe',160,'seawater')


def test_cuni_only_the_16_bar_series_is_offered():
    from engineering.pipe_design.wall_standards import cuni_series
    assert cuni_series(None) == 16 and cuni_series(8) == 16 and cuni_series(16) == 16
    assert cuni_series(16.1) is None and cuni_series(18) is None and cuni_series(21) is None


def test_cuni_nominal_walls_16_bar_and_large_sizes():
    walls = lambda od, p=None: [r.thickness_mm for r in verified_nominal_walls('CuNi10Fe', od, 'seawater', p)]
    assert walls(159) == [3.0] and walls(159, 16) == [3.0] and walls(159, 18) == []
    assert walls(219.1) == [4.0] and walls(914) == [15.5] and walls(168.3) == []  # EEMUA 144 has no 168.3 mm pipe
    assert [r.standard for r in verified_nominal_walls('CuNi10Fe', 159, 'seawater', 12)][0].startswith('EEMUA 234/1 (2016), 16 bar')


# ---- CuNi10Fe in a fuel project (the same material, the same 68 MPa and the same EEMUA 16 bar series) -------------------------

@pytest.mark.parametrize('diameter',[108.,159.,508.])
def test_cuni_in_a_fuel_project_takes_the_same_direct_stress_and_nominal_wall(material_service,pipe_size_service,engineering_constant_service,diameter):
    from engineering.pipe_design.wall_standards import cuni_wall_material
    service=PipeDesignService(material_service,pipe_size_service,engineering_constant_service)
    reference=cuni_wall_material()
    results={family:service.calculate(wall=WallThicknessInput(diameter,8.,None,1.8,1.,.5),material_id=reference.id,system_family=family)
             for family in ('seawater','fuel')}
    fuel=results['fuel']
    assert not fuel.errors and fuel.wall_thickness.allowable_stress_mpa==68.
    assert fuel.wall_thickness.base_wall_thickness_mm==diameter*8/(20*68+8)
    assert fuel.trace['allowable_stress_rule']['source']=='DPO Standardı'
    assert fuel.wall_thickness.selected_standard_wall_thickness_mm=={108.:3.,159.:3.,508.:8.5}.get(diameter)
    assert fuel.wall_thickness==results['seawater'].wall_thickness  # one material, one result in either family


def test_cuni_in_a_fire_project_still_needs_a_yield_strength(material_service,pipe_size_service,engineering_constant_service):
    from engineering.pipe_design.wall_standards import cuni_wall_material
    service=PipeDesignService(material_service,pipe_size_service,engineering_constant_service)
    from services.material_service import MaterialValidationError
    with pytest.raises(MaterialValidationError):  # no 68 MPa outside the seawater and fuel families, and the reference holds no strength
        service.calculate(wall=WallThicknessInput(159,8,None,1.8,1,.5),material_id=cuni_wall_material().id,system_family='fire')


def test_a_steel_in_a_fuel_project_is_not_given_the_cuni_stress(material_service,pipe_size_service,engineering_constant_service):
    material=material_service.create_material(name='Steel '+str(uuid4()),designation='P235TR2',yield_strength_mpa=235.,roughness_mm=.045)
    service=PipeDesignService(material_service,pipe_size_service,engineering_constant_service)
    result=service.calculate(wall=WallThicknessInput(159,8,235.,1.8,1.,.5),material_id=material.id,system_family='fuel')
    assert result.wall_thickness.allowable_stress_mpa==pytest.approx(235/1.8) and 'allowable_stress_rule' not in result.trace
