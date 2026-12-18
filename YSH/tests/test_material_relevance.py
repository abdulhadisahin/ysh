from services.library_scope import material_relevant

def test_cuni_is_offered_to_seawater_and_fuel_projects_but_not_fire():
    assert material_relevant('fuel', 'Cu-Ni 90/10', 'x') and material_relevant('fuel', 'CuNi10Fe1Mn', 'CW352H')
    assert not material_relevant('fuel', 'CuNi30Fe', 'CW354H') and not material_relevant('fuel', 'Cu-Ni 70/30')  # 70/30 stays out of fuel
    assert not material_relevant('fire', 'CuNi10Fe', '') and not material_relevant('fire', 'Cu-Ni 90/10')
    assert material_relevant('seawater', 'Cu-Ni 90/10')
    assert material_relevant('fuel', 'AISI 316L', 'AISI 316L')
    assert material_relevant(None, 'Cu-Ni 90/10')
