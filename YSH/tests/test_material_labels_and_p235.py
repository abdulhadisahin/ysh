from ui.material_labels import material_label
from engineering.pipe_design.wall_standards import cuni_wall_material, is_cuni10


def test_labels_never_repeat_and_show_equivalents():
    assert material_label('ST37', 'ST37') == 'ST37'
    assert material_label('AISI 316L', 'AISI 316L') == 'AISI 316L (1.4404)'
    assert material_label('P235TR2', 'TS EN 10216-1') == 'P235TR2 (TS EN 10216-1)'
    m = cuni_wall_material()
    assert material_label(m.name, m.designation) == 'CuNi10Fe1Mn (CW352H)' and is_cuni10(m.designation)


def test_fresh_library_seeds_p235tr2_and_steel_yield(tmp_path):
    from database.library_database import LibraryDatabase
    from repositories.material_repository import MaterialRepository
    from services.material_service import MaterialService
    db = LibraryDatabase(tmp_path / 'a.db'); db.initialize()
    got = {m.name: m for m in MaterialService(MaterialRepository(db)).get_all_materials()}
    assert got['P235TR2'].yield_strength_mpa == 235 and got['P235TR2'].roughness_mm == .045
    assert got['ST37'].yield_strength_mpa == 235 and got['ST52'].yield_strength_mpa == 355
    assert got['AISI 316L'].yield_strength_mpa == 190 and got['AISI 304L'].yield_strength_mpa == 180
    assert all(got[name].description and got[name].source for name in ('ST37', 'ST52', 'AISI 316L', 'AISI 304L'))


def test_selection_lists_show_the_full_material_name():
    from types import SimpleNamespace as R
    from ui.material_labels import material_choice_label
    assert material_choice_label(R(name='P235TR2', designation='TS EN 10216-1')) == 'P235TR2, TS EN 10216-1'
    assert material_choice_label(R(name='ST37', designation='ST37')) == 'ST37'
    assert material_choice_label(R(name='AISI 316L', designation='AISI316L')) == 'AISI316L'


def test_catalog_offers_cuni_reference_for_project_settings(tmp_path):
    from database.library_database import LibraryDatabase
    from services.engineering_catalog_service import EngineeringCatalogService
    from engineering.pipe_design.wall_standards import cuni_wall_material
    from services.library_scope import material_relevant
    db = LibraryDatabase(tmp_path / 'c.db'); db.initialize()
    catalog = EngineeringCatalogService(db)
    ref = cuni_wall_material()
    assert any(r.id == ref.id for r in catalog.material_records)
    assert material_relevant('seawater', ref.name, ref.designation) and material_relevant('fuel', ref.name, ref.designation)
    assert not material_relevant('fire', ref.name, ref.designation)
