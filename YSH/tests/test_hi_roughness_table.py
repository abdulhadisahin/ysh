"""Hydraulic Institute roughness table (Table 3.A.1): the factory records, the example materials and library step 21.

The table is written into the library with its reference. A D243 value that the table confirms keeps its value and its
source; the table is added as a cross-check in the note. The example materials are hydraulic only (no strength value).
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from core.hydraulic_materials import HYDRAULIC_MATERIAL_IDS, hydraulic_reference_materials
from database.library_database import LibraryDatabase
from engineering.catalog_seeds import HI_CROSSCHECKS, HI_DOCUMENT, SURFACE_DEFAULT_NOTE, surface_seeds
from engineering.pipe_material_family import FAMILIES, family_of
from i18n.translator import Translator
from repositories.material_repository import MaterialRepository
from services.library_scope import material_relevant
from services.material_service import MaterialService

# Table 3.A.1 as read from https://datatool.pumps.org/fluid-flow-III/general (last updated July 19, 2024), absolute roughness in mm.
HI_TABLE_MM = {"commercial steel": 0.0457, "drawn tubing": 0.00152, "galvanized iron": 0.152, "cast iron uncoated": 0.26,
               "cast iron asphalt dipped": 0.122, "brass or copper": 0.0015, "fiberglass": 0.005, "stainless steel": 0.015}
# the roughness record of the project and the table row it is read from
SURFACE_ROW = {"CARBON_NEW": "commercial steel", "STAINLESS_NEW": "stainless steel", "GALVANIZED_NEW": "galvanized iron",
               "CUNI_9010_NEW": "brass or copper", "CUNI_7030_NEW": "brass or copper", "COPPER_DRAWN": "brass or copper",
               "ALUMINIUM_BRASS_DRAWN": "brass or copper", "HDPE_NEW": "drawn tubing", "PVC_NEW": "drawn tubing",
               "GRE_NEW": "fiberglass", "CAST_IRON_NEW": "cast iron asphalt dipped", "CAST_IRON_UNCOATED": "cast iron uncoated"}


def _surfaces():
    return {s.code: s for s in surface_seeds()}


# ---- the records -------------------------------------------------------------------------------------------------------

def test_every_value_agrees_with_its_row_of_the_table():
    surfaces = _surfaces()
    assert set(SURFACE_ROW) == set(surfaces) - {"CARBON_CORRODED"}
    for code, row in SURFACE_ROW.items():
        assert surfaces[code].roughness_mm == pytest.approx(HI_TABLE_MM[row], rel=0.02), code


def test_corroded_steel_has_no_value_because_the_table_has_none():
    assert _surfaces()["CARBON_CORRODED"].roughness_mm is None


def test_gre_takes_the_fiberglass_value_with_its_reference():
    gre = _surfaces()["GRE_NEW"]
    assert gre.roughness_mm == 0.005 and gre.verification == "RECOMMENDATION"
    assert gre.source_authority == "Hydraulic Institute" and gre.source_document == HI_DOCUMENT and "fiberglass" in gre.source_note


@pytest.mark.parametrize("code", ["CUNI_7030_NEW", "ALUMINIUM_BRASS_DRAWN"])
def test_new_records_say_that_the_table_has_no_row_of_that_alloy(code):
    record = _surfaces()[code]
    assert record.source_document == HI_DOCUMENT and "no" in record.source_note and "brass or copper tubing" in record.source_note


def test_d243_values_the_table_confirms_keep_their_source_and_name_the_table():
    surfaces = _surfaces()
    assert set(HI_CROSSCHECKS) == {"CARBON_NEW", "STAINLESS_NEW", "GALVANIZED_NEW", "CUNI_9010_NEW", "COPPER_DRAWN", "HDPE_NEW"}
    for code, text in HI_CROSSCHECKS.items():
        record = surfaces[code]
        assert record.source_authority == "D243 user-approved engineering reference" and record.source_document == ""
        assert record.source_note == SURFACE_DEFAULT_NOTE + " " + text and "Table 3.A.1" in record.source_note
    assert surfaces["CARBON_NEW"].roughness_mm == 0.045 and surfaces["GALVANIZED_NEW"].roughness_mm == 0.15  # unchanged


# ---- the example materials -----------------------------------------------------------------------------------------------

def test_one_example_of_each_other_kind_of_pipe():
    materials = hydraulic_reference_materials()
    assert len(materials) == 7 and {m.id for m in materials} == HYDRAULIC_MATERIAL_IDS
    assert {family_of(m.name, m.designation).key for m in materials} == {
        "GALVANIZED", "COPPER", "ALUMINIUM_BRASS", "GRE", "HDPE", "PVC", "CAST_IRON"}
    assert len({m.designation.casefold() for m in materials}) == 7  # the library keeps designations unique


def test_the_examples_carry_no_strength_and_the_roughness_of_their_record():
    surfaces = _surfaces()
    for material in hydraulic_reference_materials():
        record = surfaces[family_of(material.name, material.designation).surface_code]
        assert material.yield_strength_mpa is None and material.is_system and material.source
        assert material.roughness_mm == record.roughness_mm or material.roughness_mm == pytest.approx(record.roughness_mm, rel=0.02)
        assert "Pipe Design" in material.description


def test_every_family_points_at_a_record_that_has_a_value():
    surfaces = _surfaces()
    for family in FAMILIES:
        assert family.surface_code in surfaces and surfaces[family.surface_code].roughness_mm is not None


def test_a_new_library_holds_them_once(tmp_path):
    database = LibraryDatabase(tmp_path / "libraries.db")
    database.initialize()
    stored = [m.designation for m in MaterialService(MaterialRepository(database)).get_all_materials()]
    assert {m.designation for m in hydraulic_reference_materials()} <= set(stored) and len(stored) == len(set(stored)) == 13


# ---- who is offered what -------------------------------------------------------------------------------------------------

def test_fuel_projects_keep_their_steel_list_and_other_projects_see_the_examples():
    for material in hydraulic_reference_materials():
        names = (material.name, material.designation)
        assert not material_relevant("fuel", *names)
        assert material_relevant("seawater", *names) and material_relevant("fire", *names) and material_relevant(None, *names)
    for name in ("AISI 304L", "ST37", "P235TR2", "Titanium Gr2"):  # steels and anything not recognised stay offered
        assert material_relevant("fuel", name, name)
    assert not material_relevant("fire", "Cu-Ni 90/10") and material_relevant("seawater", "Cu-Ni 90/10")
    assert not material_relevant("fuel", "CuNi30Fe", "CW354H") and not material_relevant("fire", "CuNi30Fe", "CW354H")


def test_pipe_design_does_not_list_the_hydraulic_examples(tmp_path):
    from ui.pages.pipe_design_page import PipeDesignPage
    database = LibraryDatabase(tmp_path / "libraries.db")
    database.initialize()
    service = MaterialService(MaterialRepository(database))
    shown = {}
    page = SimpleNamespace(_wall_project_family=lambda: None, _show_cuni_direct_stress=lambda value: None, _material_ids={},
                           _translate=Translator("tr").translate,
                           _service=SimpleNamespace(get_all_materials=lambda **options: service.get_all_materials()),
                           _material_box=SimpleNamespace(configure=lambda **options: shown.update(options)))
    PipeDesignPage._load_materials(page)
    assert len(shown["values"]) == len(page._material_ids) == 6  # the six steels only
    assert not set(page._material_ids.values()) & HYDRAULIC_MATERIAL_IDS


# ---- library step 21 ---------------------------------------------------------------------------------------------------------

class Previous(LibraryDatabase):
    """A library of the version before the roughness table."""
    SCHEMA_VERSION = 20


def _previous_library(tmp_path, *, with_materials=True):
    """A version 20 file as an older build left it: the old surface rows, no example materials."""
    path = tmp_path / "libraries.db"
    Previous(path).initialize()
    with closing(sqlite3.connect(path)) as c:
        c.execute("DELETE FROM material_surfaces WHERE code IN ('CUNI_7030_NEW','ALUMINIUM_BRASS_DRAWN')")
        c.execute("UPDATE material_surfaces SET roughness_mm=NULL, source_authority='', source_document='', "
                  "verification='SOURCE_REQUIRED' WHERE code='GRE_NEW'")
        for code in (*HI_CROSSCHECKS, "GRE_NEW"):
            c.execute("UPDATE material_surfaces SET source_note=? WHERE code=?", (SURFACE_DEFAULT_NOTE, code))
        c.execute("DELETE FROM materials WHERE id IN (%s)" % ",".join("'%s'" % i for i in HYDRAULIC_MATERIAL_IDS))
        if with_materials:
            c.execute("INSERT OR IGNORE INTO materials (id, name, designation, standard, yield_strength_mpa, roughness_mm, description, "
                      "source, is_system, created_at, modified_at) VALUES ('st37', 'ST37', 'ST37', '', 235, 0.045, '', 'User', 0, 'x', 'x')")
        c.commit()
    return path


def _rows(path, sql):
    with closing(sqlite3.connect(path)) as c:
        return c.execute(sql).fetchall()


def test_an_existing_library_gets_the_table_and_the_examples(tmp_path):
    path = _previous_library(tmp_path)
    LibraryDatabase(path).initialize()
    seeds = _surfaces()
    stored = {code: (r, authority, document, note, verification) for code, r, authority, document, note, verification in _rows(
        path, "SELECT code, roughness_mm, source_authority, source_document, source_note, verification FROM material_surfaces")}
    assert stored["GRE_NEW"] == (0.005, "Hydraulic Institute", HI_DOCUMENT, seeds["GRE_NEW"].source_note, "RECOMMENDATION")
    assert stored["CUNI_7030_NEW"][0] == stored["ALUMINIUM_BRASS_DRAWN"][0] == 0.0015
    for code in HI_CROSSCHECKS:
        assert stored[code][3] == seeds[code].source_note and stored[code][1] == "D243 user-approved engineering reference"
    assert stored["CARBON_NEW"][0] == 0.045
    assert {r[0] for r in _rows(path, "SELECT id FROM materials")} == {str(i) for i in HYDRAULIC_MATERIAL_IDS} | {"st37"}
    assert _rows(path, "SELECT yield_strength_mpa FROM materials WHERE name='GRE'") == [(None,)]
    assert _rows(path, "SELECT version FROM schema_version") == [(LibraryDatabase.SCHEMA_VERSION,)]


def test_what_the_user_changed_is_not_touched(tmp_path):
    path = _previous_library(tmp_path)
    with closing(sqlite3.connect(path)) as c:
        c.execute("UPDATE material_surfaces SET roughness_mm=0.06 WHERE code='CARBON_NEW'")            # own value
        c.execute("UPDATE material_surfaces SET source_note='Tedarikçi değeri' WHERE code='STAINLESS_NEW'")  # own note
        c.execute("UPDATE material_surfaces SET roughness_mm=0.007 WHERE code='GRE_NEW'")               # own GRE value
        c.execute("DELETE FROM material_surfaces WHERE code='COPPER_DRAWN'")                           # deleted
        c.commit()
    LibraryDatabase(path).initialize()
    stored = {code: (r, note) for code, r, note in _rows(path, "SELECT code, roughness_mm, source_note FROM material_surfaces")}
    assert stored["CARBON_NEW"] == (0.06, SURFACE_DEFAULT_NOTE) and stored["STAINLESS_NEW"][1] == "Tedarikçi değeri"
    assert stored["GRE_NEW"][0] == 0.007 and stored["GRE_NEW"][1] == SURFACE_DEFAULT_NOTE
    assert "COPPER_DRAWN" not in stored


def test_the_step_runs_once_and_a_deleted_example_stays_deleted(tmp_path):
    path = _previous_library(tmp_path)
    LibraryDatabase(path).initialize()
    with closing(sqlite3.connect(path)) as c:
        c.execute("DELETE FROM materials WHERE name='PVC'")
        c.commit()
    LibraryDatabase(path).initialize()
    assert _rows(path, "SELECT count(*) FROM materials WHERE name='PVC'") == [(0,)]
    assert _rows(path, "SELECT count(*) FROM materials") == [(7,)]  # the six other examples and the user's ST37


def test_an_empty_material_table_is_left_to_the_first_use(tmp_path):
    path = _previous_library(tmp_path, with_materials=False)
    LibraryDatabase(path).initialize()
    assert _rows(path, "SELECT count(*) FROM materials") == [(0,)]  # MaterialService fills it with the examples included
    names = [m.name for m in MaterialService(MaterialRepository(LibraryDatabase(path))).get_all_materials()]
    assert names.count("GRE") == 1 and len(names) == 13


def test_a_material_the_user_stored_under_an_example_designation_is_not_overwritten(tmp_path):
    path = _previous_library(tmp_path)
    with closing(sqlite3.connect(path)) as c:
        c.execute("INSERT INTO materials (id, name, designation, standard, yield_strength_mpa, roughness_mm, description, source, "
                  "is_system, created_at, modified_at) VALUES ('own', 'Kendi PVC', 'PVC-U', '', NULL, 0.002, '', 'User', 0, 'x', 'x')")
        c.commit()
    LibraryDatabase(path).initialize()
    assert _rows(path, "SELECT name, roughness_mm FROM materials WHERE designation='PVC-U' COLLATE NOCASE") == [("Kendi PVC", 0.002)]


def test_every_note_the_table_adds_has_a_turkish_translation():
    from i18n import messages_tr
    from i18n.catalog_text import catalog_text
    tr = lambda key: messages_tr.MESSAGES.get(key, key)
    for code in ("GRE_NEW", "ALUMINIUM_BRASS_DRAWN", "CUNI_7030_NEW", *HI_CROSSCHECKS):
        note = _surfaces()[code].source_note
        assert catalog_text(tr, note) != note and "ε" in catalog_text(tr, note), code
