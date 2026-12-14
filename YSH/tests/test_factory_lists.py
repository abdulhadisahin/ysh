"""Factory ships and factory local-loss components: seeded, editable, restorable, never re-added by a reopen."""
from __future__ import annotations

import sqlite3
import statistics
from contextlib import closing
from pathlib import Path

import pytest

from core.factory_defaults import FACTORY_LOSS_COMPONENTS, FACTORY_SHIPS
from database.library_database import LibraryDatabase
from engineering.validation import ValidationError
from repositories.local_loss_component_repository import LocalLossComponentRepository
from repositories.pump_reference_repository import PumpReferenceRepository
from services.local_loss_component_service import LocalLossComponentService
from services.pump_reference_service import PumpReferenceService

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def library(tmp_path):
    database = LibraryDatabase(tmp_path / "libraries.db")
    database.initialize()
    return database


@pytest.fixture
def ships(library):
    return PumpReferenceService(PumpReferenceRepository(library))


@pytest.fixture
def components(library):
    return LocalLossComponentService(LocalLossComponentRepository(library))


def by_name(items, name):
    return next(item for item in items if item.ship_name == name) if hasattr(items[0], "ship_name") \
        else next(item for item in items if item.name == name)


def test_a_new_library_holds_the_ten_reference_ships_of_the_project_table(ships):
    stored = ships.get_all_references()
    assert len(stored) == 10 and all(item.factory_key for item in stored)
    assert {item.ship_name for item in stored} == {ship.name for ship in FACTORY_SHIPS}
    alemdar = by_name(stored, "TCG Alemdar")
    assert (alemdar.fuel_capacity_m3, alemdar.pump_capacity_m3h) == (376.47, 32.0)
    assert alemdar.source == "D243 Tablo 5" and "14 bar" in alemdar.description


def test_the_ships_reproduce_the_regression_of_the_project_document(ships):
    fuel = [item.fuel_capacity_m3 for item in ships.get_all_references()]
    pump = [item.pump_capacity_m3h for item in ships.get_all_references()]
    slope, intercept = statistics.linear_regression(fuel, pump)
    assert round(slope, 4) == 0.0582 and round(intercept, 4) == 5.9436
    assert round(statistics.correlation(fuel, pump) ** 2, 4) == 0.7743


def test_a_new_library_holds_the_four_local_loss_components(components):
    stored = {item.name: item.k_coefficient for item in components.get_all()}
    assert stored == {"Kelebek Valf": 2.15, "90° Dirsek (r = 2D)": 0.50, "45° Dirsek": 0.27, "T Bağlantı": 0.70}
    assert all(item.factory_key and item.source == "D243 Tablo 7–10" for item in components.get_all())


def test_a_library_of_the_previous_version_gets_the_lists_and_keeps_the_users_ships(tmp_path):
    class Previous(LibraryDatabase):
        SCHEMA_VERSION = 17

    path = tmp_path / "libraries.db"
    Previous(path).initialize()
    with closing(sqlite3.connect(path)) as c:
        assert not c.execute("SELECT 1 FROM sqlite_master WHERE name='local_loss_components'").fetchone()
        c.execute("INSERT INTO pump_references (id,ship_name,fuel_capacity_m3,pump_capacity_m3h,description,source,"
                  "created_at,modified_at) VALUES ('11111111-1111-1111-1111-111111111111','tcg alemdar',500,40,'kendi','User','2026-01-01T00:00:00+00:00','2026-01-01T00:00:00+00:00')")
        c.execute("INSERT INTO pump_references (id,ship_name,fuel_capacity_m3,pump_capacity_m3h,description,source,"
                  "created_at,modified_at) VALUES ('22222222-2222-2222-2222-222222222222','Benim Gemim',100,10,'','User','2026-01-01T00:00:00+00:00','2026-01-01T00:00:00+00:00')")
        c.commit()
    LibraryDatabase(path).initialize()
    stored = PumpReferenceService(PumpReferenceRepository(LibraryDatabase(path))).get_all_references()
    assert len(stored) == 11  # nine factory ships + the user's two; the user's "tcg alemdar" is not overwritten
    own = by_name(stored, "tcg alemdar")
    assert (own.fuel_capacity_m3, own.pump_capacity_m3h, own.factory_key) == (500, 40, None)
    assert len(LocalLossComponentService(LocalLossComponentRepository(LibraryDatabase(path))).get_all()) == 4
    with closing(sqlite3.connect(path)) as c:
        assert c.execute("SELECT version FROM schema_version").fetchone()[0] == LibraryDatabase.SCHEMA_VERSION


def test_a_reopen_does_not_bring_back_what_the_user_deleted(tmp_path):
    path = tmp_path / "libraries.db"
    database = LibraryDatabase(path)
    database.initialize()
    service = PumpReferenceService(PumpReferenceRepository(database))
    service.delete_reference(by_name(service.get_all_references(), "TVEG").id)
    LibraryDatabase(path).initialize()
    assert "TVEG" not in {item.ship_name for item in service.get_all_references()}


def test_the_user_can_change_add_and_delete_ships_and_the_factory_ones_come_back(ships):
    first, second, *_ = ships.get_all_references()
    first.pump_capacity_m3h = 99
    first.ship_name = "Yeni Ad"
    ships.update_reference(first)
    ships.delete_reference(second.id)
    ships.create_reference("Benim Gemim", 100, 10)
    assert ships.restore_factory_references() == 10
    stored = ships.get_all_references()
    assert len(stored) == 11
    assert by_name(stored, first_name := next(ship.name for ship in FACTORY_SHIPS if ship.key == first.factory_key)).pump_capacity_m3h \
        == next(ship.pump_capacity_m3h for ship in FACTORY_SHIPS if ship.key == first.factory_key)
    assert "Yeni Ad" not in {item.ship_name for item in stored} and first_name
    assert by_name(stored, second.ship_name).factory_key == second.factory_key
    assert by_name(stored, "Benim Gemim").factory_key is None


def test_restoring_adopts_a_ship_the_user_stored_under_a_factory_name_and_skips_a_clash(ships):
    kept = ships.get_all_references()
    target = by_name(kept, "TVEG")
    ships.delete_reference(target.id)
    ships.create_reference("tveg", 1, 1)  # same name, no factory key
    other = by_name(ships.get_all_references(), "TCG Alemdar")
    other.ship_name = "Başka Ad"
    ships.update_reference(other)
    ships.create_reference("tcg ALEMDAR", 5, 5)  # holds the factory name of a renamed factory ship
    assert ships.restore_factory_references() == 9  # the clash is skipped, never overwritten
    stored = ships.get_all_references()
    adopted = by_name(stored, "TVEG")
    assert (adopted.fuel_capacity_m3, adopted.pump_capacity_m3h, adopted.factory_key) == (233.8, 20.0, "tveg")
    assert by_name(stored, "tcg ALEMDAR").factory_key is None and by_name(stored, "Başka Ad").factory_key == other.factory_key


def test_local_loss_components_can_be_changed_added_deleted_and_restored(components):
    valve = by_name(components.get_all(), "Kelebek Valf")
    components.update(valve, "Kelebek Vana", 3, "benim")
    components.delete(by_name(components.get_all(), "T Bağlantı").id)
    components.create("Süzgeç", 4.5)
    assert components.restore_factory() == 4
    stored = components.get_all()
    assert {item.name: item.k_coefficient for item in stored} == {
        "Kelebek Valf": 2.15, "90° Dirsek (r = 2D)": 0.5, "45° Dirsek": 0.27, "T Bağlantı": 0.7, "Süzgeç": 4.5}
    assert by_name(stored, "Süzgeç").factory_key is None
    assert by_name(stored, "Kelebek Valf").factory_key == "butterfly_valve"


@pytest.mark.parametrize("name,k,code", [("", 1, "required"), ("Kelebek Valf", 1, "duplicate_component"),
                                         ("kelebek valf", 1, "duplicate_component"), ("Yeni", -1, "zero_or_greater"),
                                         ("Yeni", float("nan"), "valid_number")])
def test_component_validation(components, name, k, code):
    with pytest.raises(ValidationError) as error:
        components.create(name, k)
    assert error.value.issue.code == code


def test_a_component_may_keep_its_own_name_when_edited(components):
    elbow = by_name(components.get_all(), "45° Dirsek")
    assert components.update(elbow, "45° Dirsek", 0.3).k_coefficient == 0.3
    assert by_name(components.get_all(), "45° Dirsek").factory_key == "elbow_45"


def test_factory_data_matches_the_project_documents():
    assert [(item.name, item.k_coefficient) for item in FACTORY_LOSS_COMPONENTS] == [
        ("Kelebek Valf", 2.15), ("90° Dirsek (r = 2D)", 0.50), ("45° Dirsek", 0.27), ("T Bağlantı", 0.70)]
    assert len({ship.key for ship in FACTORY_SHIPS}) == len(FACTORY_SHIPS) == 10
    assert not any("TF-2000" in ship.name for ship in FACTORY_SHIPS)  # the ship being designed is no reference


def test_pages_and_dialog_use_the_component_list():
    dialog = (ROOT / "ui/dialogs/local_loss_item_dialog.py").read_text(encoding="utf-8")
    assert "components:object|None=None" in dialog and "action.edit_component_list" in dialog
    for page in ("discharge_head_loss_page", "suction_npsh_page"):
        source = (ROOT / f"ui/pages/{page}.py").read_text(encoding="utf-8")
        assert source.count("components=self._service.local_loss_components") == 2
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert app.count("local_loss_components=self._local_loss_component_service") == 2
    transfer = (ROOT / "ui/pages/transfer_pump_page.py").read_text(encoding="utf-8")
    assert "restore_factory_references()" in transfer and "self._restore_button" in transfer
