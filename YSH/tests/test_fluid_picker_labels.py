import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

from database.library_database import LibraryDatabase
from services.engineering_catalog_service import EngineeringCatalogService
from ui.fluid_labels import fluid_label, fluid_labels


def _fluid(name, code):
    return NS(name_tr=name, code=code, id=code)


def test_code_is_not_repeated_when_the_name_already_has_it():
    assert fluid_label(None, _fluid("NATO F-44 / JP-5", "F44")) == "NATO F-44 / JP-5"
    assert fluid_label(None, _fluid("NATO F-76 Naval Distillate", "F76")) == "NATO F-76 Naval Distillate"
    assert fluid_label(None, _fluid("ISO-F-DMA / MGO", "DMA")) == "ISO-F-DMA / MGO"


def test_code_is_added_only_to_tell_equal_names_apart():
    labels = fluid_labels(None, [_fluid("Diesel", "A1"), _fluid("Diesel", "B2"), _fluid("Other", "C3")])
    assert set(labels) == {"Diesel · A1", "Diesel · B2", "Other · C3"}


def test_fuel_picker_leaves_out_fluids_without_density_data():
    db = LibraryDatabase(Path(tempfile.mkdtemp()) / "library.db")
    db.initialize()
    catalog = EngineeringCatalogService(db)
    fuel = {f.code for f in catalog.selectable_fluids("fuel")}
    assert {"F76", "F44"} <= fuel
    assert not fuel & {"RMG_380", "RMK_500", "RME_180", "RMA_20"}  # removed from the library in schema v16
    assert {f.code for f in catalog.selectable_fluids("seawater")} == {f.code for f in catalog.project_fluids("seawater")}
    assert {f.code for f in catalog.selectable_fluids("fire")} == {f.code for f in catalog.project_fluids("fire")}


def test_a_program_key_is_never_shown_next_to_a_readable_name() -> None:
    from ui.fluid_labels import is_internal_code
    assert all(is_internal_code(code) for code in ("BLACK_WATER", "COMPRESSED_AIR", "ASME_B36_19_SCH10S", "EN_10220"))
    assert not any(is_internal_code(code) for code in ("F76", "F44", "DMA", "316L", "WATER", "", None))
    assert fluid_label(None, _fluid("Siyah Su", "BLACK_WATER")) == "Siyah Su"
    assert fluid_label(None, _fluid("Basınçlı Hava", "COMPRESSED_AIR")) == "Basınçlı Hava"
    assert fluid_label(None, _fluid("Diesel", "A1")) == "Diesel · A1"          # a short product code still adds information


def test_two_same_named_fluids_are_still_told_apart_even_by_a_program_key() -> None:
    labels = fluid_labels(None, [_fluid("Su", "GREY_WATER"), _fluid("Su", "BLACK_WATER")])
    assert sorted(labels) == ["Su · BLACK_WATER", "Su · GREY_WATER"]


def test_a_library_row_shows_the_readable_standard_and_no_program_key() -> None:
    from types import SimpleNamespace
    from ui.dialogs.engineering_library_workspace import record_label
    pipe = SimpleNamespace(standard="ASME_B36_19_SCH10S", nominal_diameter="DN 50", outside_diameter_mm=60.3, wall_thickness_mm=2.77, inside_diameter_mm=54.76)
    assert record_label(pipe).startswith("ASME B36.19M SCH 10S · DN 50")
    assert "ASME_B36_19" not in record_label(pipe)
    row = SimpleNamespace(code="BLACK_WATER", name_tr="Siyah Su", display_name=None)
    assert record_label(row) == "Siyah Su"
    unnamed = SimpleNamespace(code="ENG_D243", designation=None)
    assert record_label(unnamed) == "ENG_D243"          # with no readable name the key is the only identity, so it stays
