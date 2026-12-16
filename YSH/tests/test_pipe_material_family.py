"""One pipe material per project: its kind of metal gives the roughness record and the seawater rules' material."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from core.material import Material
from database.library_database import LibraryDatabase
from engineering.catalog_seeds import cuni_wartsila_rules, identity, rule_seeds, surface_seeds
from engineering.pipe_material_family import FAMILIES, family_of
from engineering.system_context import ContextReference, SystemContext
from repositories.material_repository import MaterialRepository
from services.engineering_catalog_service import EngineeringCatalogService
from services.material_service import MaterialService
from ui.widgets.engineering_selection import EngineeringSelectionForm


@pytest.fixture
def catalog(tmp_path):
    database = LibraryDatabase(tmp_path / "library.db")
    database.initialize()
    MaterialService(MaterialRepository(database))  # seeds the library materials
    return EngineeringCatalogService(database)


def _material(catalog, designation):
    return next(r for r in catalog.material_records if r.designation == designation)


@pytest.mark.parametrize("name,designation,key", [
    ("AISI 304L", "AISI 304L", "STAINLESS"), ("AISI 316L", "AISI 316L", "STAINLESS"), ("AISI 316", "AISI 316", "STAINLESS"),
    ("1.4307", "", "STAINLESS"), ("X2CrNi18-9", "", "STAINLESS"), ("X5CrNiMo17-12-2", "", "STAINLESS"),
    ("S31600", "", "STAINLESS"), ("Paslanmaz Çelik", "", "STAINLESS"),
    ("ST37", "ST37", "CARBON_STEEL"), ("ST52", "ST52", "CARBON_STEEL"), ("P235TR2", "TS EN 10216-1", "CARBON_STEEL"),
    ("P265GH", "", "CARBON_STEEL"), ("S355J2H", "", "CARBON_STEEL"), ("Karbon Çelik", "", "CARBON_STEEL"),
    ("CuNi10Fe1Mn", "CW352H", "CUNI_9010"), ("Cu-Ni 90/10", "", "CUNI_9010"), ("CuNi10Fe", "", "CUNI_9010"),
    ("CuNi30Mn1Fe", "CW354H", "CUNI_7030"),
    ("Galvanizli Çelik", "", "GALVANIZED"), ("Galvanized Steel", "", "GALVANIZED"), ("GALVANİZ BORU", "", "GALVANIZED"),
    ("Bakır", "", "COPPER"), ("Copper", "Cu-DHP", "COPPER"),
    ("Aluminium Brass", "CuZn20Al2", "ALUMINIUM_BRASS"),
    ("HDPE", "PE100", "HDPE"), ("PE100", "", "HDPE"), ("PVC-U", "", "PVC"), ("CPVC", "", "PVC"), ("GRE", "", "GRE"), ("GRP", "", "GRE"),
    ("GRE (glass-reinforced epoxy)", "", "GRE"), ("Cast Iron", "", "CAST_IRON"), ("Dökme Demir", "", "CAST_IRON"), ("Grey Cast Iron", "", "CAST_IRON"),
])
def test_metal_is_recognised_from_name_or_designation(name, designation, key):
    assert family_of(name, designation).key == key


@pytest.mark.parametrize("name,designation", [("Titanium Gr2", ""), ("P91", ""), ("", ""), ("Grey", ""), ("Rubber", "")])
def test_unknown_metal_has_no_family(name, designation):
    assert family_of(name, designation) is None


def test_families_point_at_records_the_catalog_really_has():
    surfaces = {s.code for s in surface_seeds()}
    rule_materials = {r.material for r in (*rule_seeds(), *cuni_wartsila_rules()) if r.material}
    for family in FAMILIES:
        assert family.surface_code is None or family.surface_code in surfaces
        assert family.rule_material is None or family.rule_material in rule_materials


def test_every_library_material_gets_its_roughness_record(catalog):
    expected = {"AISI 304L": "STAINLESS_NEW", "AISI 316L": "STAINLESS_NEW", "AISI 316": "STAINLESS_NEW",
                "ST37": "CARBON_NEW", "ST52": "CARBON_NEW", "TS EN 10216-1": "CARBON_NEW", "CW352H": "CUNI_9010_NEW",
                # the hydraulic reference examples (Hydraulic Institute table)
                "Galvanized Steel (hot-dip)": "GALVANIZED_NEW", "Cu-DHP (CW024A)": "COPPER_DRAWN",
                "CuZn20Al2As (CW702R)": "ALUMINIUM_BRASS_DRAWN", "GRE (glass-reinforced epoxy)": "GRE_NEW",
                "PE100 (HDPE)": "HDPE_NEW", "PVC-U": "PVC_NEW", "Cast Iron (asphalt dipped)": "CAST_IRON_NEW"}
    assert {m.designation for m in catalog.material_records} == set(expected)
    for designation, code in expected.items():
        assert catalog.surface_for_material(_material(catalog, designation)).code == code


def test_nothing_is_guessed_when_there_is_no_record(catalog):
    assert catalog.surface_for_material(None) is None
    assert catalog.surface_for_material(SimpleNamespace(name="Titanium Gr2", designation="")) is None
    assert catalog.surface_for_material(SimpleNamespace(name="CuNi30Mn1Fe", designation="CW354H")).code == "CUNI_7030_NEW"
    steel = _material(catalog, "ST37")
    catalog.surface_records = tuple(r for r in catalog.surface_records if r.code != "CARBON_NEW")  # the user deleted it
    assert catalog.surface_for_material(steel) is None


def _seawater_context(catalog, material, profile, *, surface=None):
    fluid = next(f for f in catalog.fluid_records if f.code == "SEAWATER")
    return SystemContext(fluid=ContextReference(id=fluid.id, code=fluid.code, name_tr=fluid.name_tr, name_en=fluid.name_en),
                         material_id=material.id if material else None,
                         surface_profile_id=identity("surface:" + surface) if surface else None,
                         rule_set_id=identity("profile:" + profile), line_type="DELIVERY")


def _codes(catalog, context):
    return {r.code for r in catalog.matching_rules(context, "seawater", "discharge_head_loss")}


def test_cuni_material_takes_the_cuni_velocity_rules(catalog):
    cuni = _material(catalog, "CW352H")
    assert "CUNI_9010" in _codes(catalog, _seawater_context(catalog, cuni, "CUNI_REFERENCE"))
    assert "WARTSILA_CUNI9010" in _codes(catalog, _seawater_context(catalog, cuni, "WARTSILA"))
    assert "CUNI_7030" not in _codes(catalog, _seawater_context(catalog, cuni, "CUNI_REFERENCE"))


@pytest.mark.parametrize("designation", ["AISI 304L", "AISI 316L", "AISI 316", "ST37"])
def test_other_metals_take_no_cuni_rule(catalog, designation):
    material = _material(catalog, designation)
    assert not _codes(catalog, _seawater_context(catalog, material, "CUNI_REFERENCE")) & {"CUNI_9010", "CUNI_7030"}
    assert not _codes(catalog, _seawater_context(catalog, material, "WARTSILA")) & {"WARTSILA_CUNI9010", "WARTSILA_GALVANIZED"}


def test_galvanized_material_added_by_the_user_takes_the_galvanized_rule(catalog):
    created = MaterialRepository(catalog.material_repository._database).create(
        Material(name="Galvanizli Çelik", designation="Galvanizli Çelik", yield_strength_mpa=235.0, roughness_mm=0.15))
    catalog.reload()
    assert catalog.surface_for_material(created).code == "GALVANIZED_NEW"
    assert "WARTSILA_GALVANIZED" in _codes(catalog, _seawater_context(catalog, created, "WARTSILA"))


def test_project_saved_with_only_a_roughness_record_still_matches_its_rules(catalog):
    assert "WARTSILA_GALVANIZED" in _codes(catalog, _seawater_context(catalog, None, "WARTSILA", surface="GALVANIZED_NEW"))


class _Variable:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value


def _form(catalog, context, label):
    """The selection form without a window: only what ``value()`` reads."""
    none = "Seçilmedi"
    form = EngineeringSelectionForm.__new__(EngineeringSelectionForm)
    form.catalog, form.context = catalog, context
    materials = {r.designation: r.id for r in catalog.material_records}
    form.choices = {"fluid": {none: None}, "profile": {none: None}, "material": {none: None, **materials}}
    form.variables = {"fluid": _Variable(none), "profile": _Variable(none), "material": _Variable(label)}
    return form


def test_choosing_a_material_sets_it_and_its_roughness_record(catalog):
    for designation, code in (("AISI 304L", "STAINLESS_NEW"), ("CW352H", "CUNI_9010_NEW"), ("ST37", "CARBON_NEW")):
        value = _form(catalog, SystemContext(), designation).value()
        assert value.material_id == _material(catalog, designation).id
        assert value.surface_profile_id == identity("surface:" + code)


def test_choosing_a_material_without_a_roughness_record_clears_the_old_one(catalog):
    created = MaterialRepository(catalog.material_repository._database).create(
        Material(name="Titanium Gr2", designation="Ti-Gr2", yield_strength_mpa=275.0, roughness_mm=0.0015))
    catalog.reload()
    old = SystemContext(material_id=_material(catalog, "ST37").id, surface_profile_id=identity("surface:CARBON_NEW"))
    value = _form(catalog, old, "Ti-Gr2").value()
    assert value.material_id == created.id and value.surface_profile_id is None


def test_clearing_the_material_clears_what_came_from_it(catalog):
    old = SystemContext(material_id=_material(catalog, "AISI 304L").id, surface_profile_id=identity("surface:STAINLESS_NEW"))
    value = _form(catalog, old, "Seçilmedi").value()
    assert value.material_id is None and value.surface_profile_id is None


def test_project_saved_before_keeps_its_roughness_record_when_no_material_is_chosen(catalog):
    old = SystemContext(surface_profile_id=identity("surface:GALVANIZED_NEW"))
    assert _form(catalog, old, "Seçilmedi").value() == old
