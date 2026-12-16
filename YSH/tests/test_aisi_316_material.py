"""AISI 316 (EN 1.4401): seeded in a new library, added once to an existing one, and known as stainless pipe."""
from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

from core.factory_defaults import AISI_316_DESCRIPTION, AISI_316_ID, AISI_316_SOURCE
from core.hydraulic_materials import HYDRAULIC_MATERIAL_IDS
from core.material import Material
from database.library_database import LibraryDatabase
from engineering.pipe_design.wall_standards import is_cuni10, minimum_wall, verified_nominal_walls
from repositories.material_repository import MaterialRepository
from services.material_service import MaterialService
from ui.material_labels import material_label


class Previous(LibraryDatabase):
    """A library of the version before the AISI 316 step."""
    SCHEMA_VERSION = 18


def _names(path):
    """The stored material names, without the hydraulic reference examples step 21 adds (tested in their own file)."""
    skip = ",".join("'%s'" % item for item in HYDRAULIC_MATERIAL_IDS)
    with closing(sqlite3.connect(path)) as c:
        return [row[0] for row in c.execute(f"SELECT name FROM materials WHERE id NOT IN ({skip}) ORDER BY name")]


def _previous_library(tmp_path, *materials):
    """A version 18 library file that holds the given materials (the service is not used, so nothing is seeded)."""
    path = tmp_path / "libraries.db"
    database = Previous(path)
    database.initialize()
    repository = MaterialRepository(database)
    for item in materials:
        repository.create(item)
    return path


def _steel():
    return Material(name="ST37", designation="ST37", yield_strength_mpa=235.0, roughness_mm=0.045)


def test_a_new_library_is_seeded_with_aisi_316_once(tmp_path):
    database = LibraryDatabase(tmp_path / "libraries.db")
    database.initialize()
    stored = {item.name: item for item in MaterialService(MaterialRepository(database)).get_all_materials()}
    item = stored["AISI 316"]
    assert (item.yield_strength_mpa, item.roughness_mm, item.is_system, item.id) == (205.0, 0.015, True, AISI_316_ID)
    assert item.source == AISI_316_SOURCE and item.description == AISI_316_DESCRIPTION
    assert list(stored).count("AISI 316") == 1 and {"AISI 304L", "AISI 316L", "ST37", "ST52", "P235TR2"} <= set(stored)


def test_the_record_states_grade_standard_and_value():
    assert "EN 10216-5" in AISI_316_SOURCE and "1.4401" in AISI_316_SOURCE
    assert "X5CrNiMo17-12-2" in AISI_316_DESCRIPTION and "205 MPa" in AISI_316_DESCRIPTION
    assert "1.4404" in AISI_316_DESCRIPTION  # points to the low-carbon grade


def test_an_existing_library_gets_the_material_once_and_keeps_its_own_rows(tmp_path):
    path = _previous_library(tmp_path, _steel())
    assert _names(path) == ["ST37"]
    LibraryDatabase(path).initialize()
    assert _names(path) == ["AISI 316", "ST37"]
    with closing(sqlite3.connect(path)) as c:
        assert c.execute("SELECT version FROM schema_version").fetchone()[0] == LibraryDatabase.SCHEMA_VERSION
        row = c.execute("SELECT id, yield_strength_mpa, roughness_mm, is_system FROM materials WHERE name='AISI 316'").fetchone()
    assert row == (str(AISI_316_ID), 205.0, 0.015, 1)
    LibraryDatabase(path).initialize()
    assert _names(path) == ["AISI 316", "ST37"]


def test_a_material_the_user_stored_under_that_designation_is_not_overwritten(tmp_path):
    own = Material(name="Kendi 316", designation="aisi 316", yield_strength_mpa=250.0, roughness_mm=0.02)
    path = _previous_library(tmp_path, own, _steel())
    LibraryDatabase(path).initialize()
    with closing(sqlite3.connect(path)) as c:
        rows = c.execute("SELECT name, yield_strength_mpa FROM materials WHERE designation='AISI 316' COLLATE NOCASE").fetchall()
    assert rows == [("Kendi 316", 250.0)]


def test_a_deleted_factory_material_does_not_come_back_on_a_reopen(tmp_path):
    path = _previous_library(tmp_path, _steel())
    database = LibraryDatabase(path)
    database.initialize()
    MaterialRepository(database).delete(AISI_316_ID)
    LibraryDatabase(path).initialize()
    assert _names(path) == ["ST37"]


def test_an_empty_material_table_is_filled_by_the_first_use_with_one_aisi_316(tmp_path):
    path = _previous_library(tmp_path)
    LibraryDatabase(path).initialize()
    assert _names(path) == []  # the step adds nothing to an empty table
    names = [item.name for item in MaterialService(MaterialRepository(LibraryDatabase(path))).get_all_materials()]
    assert names.count("AISI 316") == 1 and "ST37" in names


def test_the_material_list_label_shows_the_en_number():
    assert material_label("AISI 316", "AISI 316") == "AISI 316 (1.4401)"
    assert material_label("AISI 316L", "AISI 316L") == "AISI 316L (1.4404)"
    assert material_label("AISI 304L", "AISI 304L") == "AISI 304L (1.4307)"


@pytest.mark.parametrize("designation", ["AISI 316", "316", "1.4401", "AISI316"])
def test_316_takes_the_stainless_wall_rules_of_316l(designation):
    assert minimum_wall(designation, 88.9) == minimum_wall("316L", 88.9) == (2.0, "8.6")
    assert minimum_wall(designation, 168.3) == (2.3, "8.6") and minimum_wall(designation, 500.0) == (4.0, "8.6")
    walls = [item.thickness_mm for item in verified_nominal_walls(designation, 88.9, "fuel")]
    assert walls and walls == [item.thickness_mm for item in verified_nominal_walls("316L", 88.9, "fuel")]


def test_other_materials_keep_their_own_rules():
    assert minimum_wall("P235TR2", 88.9) == (None, None)  # carbon steel needs the installation group
    assert minimum_wall("CuNi10Fe1Mn", 88.9) == (2.0, "8.7") and is_cuni10("CW352H")
    assert verified_nominal_walls("P235TR2", 88.9, "fuel") == ()
