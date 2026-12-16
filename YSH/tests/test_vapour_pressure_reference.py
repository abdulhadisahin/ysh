"""Pb information line: reference vapour-pressure records, library step 20 and the gray hint text.

The records only describe a value. They carry no default, stay out of ``references`` and never fill a field.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import replace
from types import SimpleNamespace

import pytest

from database.library_database import LibraryDatabase
from engineering.catalog import FluidSpecification
from engineering.catalog_seeds import fluid_seeds, identity
from engineering.system_context import ContextReference, SystemContext
from i18n import messages_en, messages_tr
from i18n.catalog_text import PAIRS, catalog_text
from services.engineering_catalog_service import EngineeringCatalogService

CODES = ("F76", "F44", "WATER", "SEAWATER")


def _rows():
    return {r.code: r for r in fluid_seeds() if r.property_name == "vapor_pressure"}


@pytest.fixture
def catalog(tmp_path):
    database = LibraryDatabase(tmp_path / "library.db")
    database.initialize()
    return EngineeringCatalogService(database)


def _fluid(catalog, code):
    return next(f for f in catalog.fluid_records if f.code == code)


def _context(catalog, code):
    fluid = _fluid(catalog, code)
    return SystemContext(fluid=ContextReference(id=fluid.id, code=fluid.code, name_tr=fluid.name_tr, name_en=fluid.name_en))


# ---- the records -----------------------------------------------------------------------------------------------

def test_only_the_four_fluids_with_a_usable_value_have_a_record():
    assert set(_rows()) == {c + "_VAPOR_PRESSURE" for c in CODES}


def test_records_describe_a_value_and_never_offer_a_default():
    for row in _rows().values():
        assert row.unit == "Pa" and row.reference_temperature_c == 20
        assert row.default_value is None and row.default_method == "SOURCE_REQUIRED"
        assert row.is_factory and row.source_authority and row.source_document and row.source_note
        assert row.verification != "VERIFIED"  # no frozen source evidence is registered for them
        assert any(v is not None for v in (row.source_nominal, row.source_min, row.source_max))


def test_values_match_the_researched_sources():
    rows = _rows()
    assert rows["F76_VAPOR_PRESSURE"].source_nominal == 100.0  # the project's own document
    assert (rows["F44_VAPOR_PRESSURE"].source_min, rows["F44_VAPOR_PRESSURE"].source_max) == (74.0, 138.0)
    assert rows["WATER_VAPOR_PRESSURE"].source_nominal == pytest.approx(2339.3, abs=0.5)  # ITTC 2.3393 kPa
    sea = rows["SEAWATER_VAPOR_PRESSURE"]
    assert sea.source_nominal == pytest.approx(2291.4, abs=0.5) and sea.reference_salinity_g_kg == 35.16504


def test_a_record_joins_the_fluid_and_group_of_its_density_record():
    density = {r.fluid_id: r for r in fluid_seeds() if r.property_name == "density"}
    for row in _rows().values():
        assert row.fluid_id == identity("fluid:" + row.code.removesuffix("_VAPOR_PRESSURE"))
        assert row.fluid_group == density[row.fluid_id].fluid_group and row.name == density[row.fluid_id].name
        assert row.id == identity("property:" + row.code.removesuffix("_VAPOR_PRESSURE") + ":vapor_pressure")


def test_every_library_text_has_a_turkish_translation():
    tr = lambda k: messages_tr.MESSAGES.get(k, k)
    known = {english for english, _ in PAIRS}
    for row in _rows().values():
        assert row.source_note in known
        assert catalog_text(tr, row.source_note) != row.source_note
    assert catalog_text(tr, _rows()["F76_VAPOR_PRESSURE"].source_document) == "D243 proje hesap belgesi"


@pytest.mark.parametrize("value", (0, -1.0))
def test_a_non_positive_vapour_pressure_is_refused(value):
    row = _rows()["F76_VAPOR_PRESSURE"]
    with pytest.raises(ValueError):
        replace(row, source_nominal=value)
    with pytest.raises(ValueError):
        replace(row, source_nominal=None, source_min=value)


def test_the_other_property_checks_are_unchanged():
    row = _rows()["F76_VAPOR_PRESSURE"]
    with pytest.raises(ValueError):
        replace(row, default_value=100.0)  # SOURCE_REQUIRED cannot carry a default
    assert isinstance(row, FluidSpecification)


# ---- library: new file and step 20 -------------------------------------------------------------------------------

def _stored(path):
    with closing(sqlite3.connect(path)) as c:
        return {code: (nominal, low, high) for code, nominal, low, high in c.execute(
            "SELECT code, source_nominal, source_min, source_max FROM fluid_specifications WHERE property_name='vapor_pressure'")}


def test_a_new_library_holds_the_records(tmp_path):
    path = tmp_path / "libraries.db"
    LibraryDatabase(path).initialize()
    assert _stored(path) == {"F76_VAPOR_PRESSURE": (100.0, None, None), "F44_VAPOR_PRESSURE": (None, 74.0, 138.0),
                             "WATER_VAPOR_PRESSURE": (2339.3, None, None), "SEAWATER_VAPOR_PRESSURE": (2291.4, None, None)}


class Previous(LibraryDatabase):
    """A library of the version before the vapour-pressure step."""
    SCHEMA_VERSION = 19


def _previous_library(tmp_path):
    path = tmp_path / "libraries.db"
    Previous(path).initialize()
    with closing(sqlite3.connect(path)) as c:  # the version 19 file had none of these rows
        c.execute("DELETE FROM fluid_specifications WHERE property_name='vapor_pressure'")
        c.commit()
    return path


def test_an_existing_library_gets_the_records_once_and_keeps_its_own_edits(tmp_path):
    path = _previous_library(tmp_path)
    assert _stored(path) == {}
    LibraryDatabase(path).initialize()
    assert len(_stored(path)) == 4
    with closing(sqlite3.connect(path)) as c:
        assert c.execute("SELECT version FROM schema_version").fetchone()[0] == LibraryDatabase.SCHEMA_VERSION
        c.execute("UPDATE fluid_specifications SET source_nominal=123 WHERE code='F76_VAPOR_PRESSURE'")
        c.execute("DELETE FROM fluid_specifications WHERE code='WATER_VAPOR_PRESSURE'")
        c.commit()
    LibraryDatabase(path).initialize()  # the step ran once: the edit stays and the deleted record is not brought back
    stored = _stored(path)
    assert stored["F76_VAPOR_PRESSURE"][0] == 123.0 and "WATER_VAPOR_PRESSURE" not in stored


def test_a_fluid_the_user_deleted_is_not_recreated(tmp_path):
    path = _previous_library(tmp_path)
    with closing(sqlite3.connect(path)) as c:
        c.execute("PRAGMA foreign_keys=OFF")
        c.execute("DELETE FROM fluid_specifications WHERE fluid_id=(SELECT id FROM fluids WHERE code='F44')")
        c.execute("DELETE FROM fluids WHERE code='F44'")
        c.commit()
    LibraryDatabase(path).initialize()
    assert set(_stored(path)) == {"F76_VAPOR_PRESSURE", "WATER_VAPOR_PRESSURE", "SEAWATER_VAPOR_PRESSURE"}


# ---- catalog service -----------------------------------------------------------------------------------------------

def test_the_record_never_reaches_the_value_references(catalog):
    for code in CODES:
        references = catalog.references(_context(catalog, code))
        assert "vapor_pressure" not in references and {"density", "kinematic_viscosity"} <= set(references)
        assert "vapor_pressure" not in catalog.hydraulic_references(_context(catalog, code))


def test_the_catalog_returns_the_record_or_nothing(catalog):
    f76 = catalog.vapor_pressure(_fluid(catalog, "F76").id)
    assert f76["source_nominal"] == 100.0 and f76["unit"] == "Pa" and f76["default_value"] is None
    for code in ("DMA", "DMZ", "DMB", "CONTROL_AIR", "STARTING_AIR"):
        assert catalog.vapor_pressure(_fluid(catalog, code).id) is None
    assert catalog.vapor_pressure(None) is None


def test_a_record_without_any_value_or_of_an_inactive_fluid_is_not_offered(catalog):
    f76 = _fluid(catalog, "F76")
    catalog.property_records = tuple(replace(r, source_nominal=None, source_min=None, source_max=None)
                                     if r.code == "F76_VAPOR_PRESSURE" else r for r in catalog.property_records)
    assert catalog.vapor_pressure(f76.id) is None
    water = _fluid(catalog, "WATER")
    catalog.fluid_records = tuple(f for f in catalog.fluid_records if f.id != water.id)
    assert catalog.vapor_pressure(water.id) is None


# ---- the gray line ---------------------------------------------------------------------------------------------------

def _hint(catalog, code, language="tr", **overrides):
    """The text the band shows for a fluid; the widget method is called without building any window."""
    from ui.widgets.engineering_page_context import EngineeringPageContext
    messages = (messages_tr if language == "tr" else messages_en).MESSAGES
    tr = lambda key, **kw: messages[key].format(**kw) if kw else messages[key]
    panel = EngineeringPageContext.__new__(EngineeringPageContext)
    panel.controller = SimpleNamespace(catalog=catalog)
    return panel._vapour_hint_text(replace(_context(catalog, code), **overrides), tr)


def test_f76_line_is_short_and_states_pa_and_bar(catalog):
    assert _hint(catalog, "F76") == ("Bu akışkanın buhar basıncı yaklaşık 100 Pa (0,001 bar), 20 °C’de. "
                                     "Kaynak: D243 proje hesap belgesi. Ayrıntı: Kütüphane.")


def test_f44_shows_the_range(catalog):
    assert _hint(catalog, "F44") == ("Bu akışkanın buhar basıncı yaklaşık 74–138 Pa (0,00074–0,00138 bar), 20 °C’de. "
                                     "Kaynak: EPA AP-42 (Jet A); NAP (JP-5). Ayrıntı: Kütüphane.")


def test_water_lines_and_english(catalog):
    assert _hint(catalog, "WATER").startswith("Bu akışkanın buhar basıncı yaklaşık 2339 Pa (0,0234 bar), 20 °C’de. Kaynak: ITTC 7.5-02-01-03.")
    assert _hint(catalog, "SEAWATER").startswith("Bu akışkanın buhar basıncı yaklaşık 2291 Pa (0,0229 bar)")
    assert _hint(catalog, "F76", "en") == ("The vapour pressure of this fluid is about 100 Pa (0,001 bar), at 20 °C. "
                                           "Source: D243 project calculation document. Details: Library.")


@pytest.mark.parametrize("code", ("DMA", "DMZ", "DMB", "CONTROL_AIR", "STARTING_AIR"))
def test_fluids_without_a_record_show_nothing(catalog, code):
    assert _hint(catalog, code) == ""


def test_no_fluid_chosen_shows_nothing(catalog):
    assert _hint(catalog, "F76", fluid=None) == ""


def test_a_stored_unit_is_converted_and_a_unit_that_is_unknown_shows_nothing(catalog):
    rows = tuple(replace(r, unit="kPa", source_nominal=0.5) if r.code == "F76_VAPOR_PRESSURE" else r for r in catalog.property_records)
    catalog.property_records = rows
    assert _hint(catalog, "F76").startswith("Bu akışkanın buhar basıncı yaklaşık 500 Pa (0,005 bar)")
    catalog.property_records = tuple(replace(r, unit="psi") if r.code == "F76_VAPOR_PRESSURE" else r for r in rows)
    assert _hint(catalog, "F76") == ""


def test_a_user_edited_source_label_is_shown_unchanged(catalog):
    catalog.property_records = tuple(replace(r, source_document="Tedarikçi SDS") if r.code == "F76_VAPOR_PRESSURE" else r
                                     for r in catalog.property_records)
    assert "Kaynak: Tedarikçi SDS." in _hint(catalog, "F76")


def test_the_new_message_keys_exist_in_both_languages():
    keys = ("engineering.vapour_hint_value", "engineering.vapour_hint_range", "engineering.vapour_hint_source")
    assert all(k in messages_tr.MESSAGES and k in messages_en.MESSAGES for k in keys)
    assert set(messages_tr.MESSAGES) == set(messages_en.MESSAGES)


def test_the_library_row_shows_the_recorded_value_not_source_required(catalog):
    """Reported on the hand test: the row said 'Kaynak Gerekli' while the 100 Pa only showed in the detail panel."""
    from ui.dialogs.engineering_library_workspace import property_value_text, record_label
    translate = lambda key, **kwargs: messages_tr.MESSAGES.get(key, key)
    rows = {r.code: r for r in catalog.property_records if r.property_name == "vapor_pressure"}
    assert property_value_text(rows["F76_VAPOR_PRESSURE"], translate) == "100,0 Pa"
    assert property_value_text(rows["F44_VAPOR_PRESSURE"], translate) == "74,0 … 138,0 Pa"
    assert property_value_text(rows["WATER_VAPOR_PRESSURE"], translate) == "2339,3 Pa"
    assert "100,0 Pa @ 20,0 °C" in record_label(rows["F76_VAPOR_PRESSURE"], translate)
    assert "Kaynak Gerekli" not in record_label(rows["F76_VAPOR_PRESSURE"], translate)


def test_a_property_without_any_number_still_says_source_required(catalog):
    from ui.dialogs.engineering_library_workspace import property_value_text
    translate = lambda key, **kwargs: messages_tr.MESSAGES.get(key, key)
    empty = replace(next(r for r in catalog.property_records if r.property_name == "vapor_pressure"),
                    source_min=None, source_max=None, source_nominal=None)
    assert property_value_text(empty, translate) == "Kaynak Gerekli"
    assert property_value_text(replace(empty, source_max=7.0), translate) == "≤ 7,0 Pa"
    assert property_value_text(replace(empty, source_min=2.0), translate) == "≥ 2,0 Pa"


# ---- the viscosity line (same idea: information only) -------------------------------------------------------------------

def _viscosity_hint(catalog, code, language="tr", **overrides):
    from ui.widgets.engineering_page_context import EngineeringPageContext
    messages = (messages_tr if language == "tr" else messages_en).MESSAGES
    tr = lambda key, **kw: messages[key].format(**kw) if kw else messages[key]
    panel = EngineeringPageContext.__new__(EngineeringPageContext)
    panel.controller = SimpleNamespace(catalog=catalog)
    return panel._viscosity_hint_text(replace(_context(catalog, code), **overrides), tr)


def test_the_viscosity_line_states_the_recorded_range_and_never_a_value(catalog):
    """Reported on the hand test: nothing told the user what viscosity to expect; the program does not pick one (temperature)."""
    assert _viscosity_hint(catalog, "F76") == "Bu akışkanın kinematik viskozitesi 1,7–4,3 cSt aralığındadır (40 °C’de)"
    assert _viscosity_hint(catalog, "F44") == "Bu akışkanın kinematik viskozitesi en çok 7 cSt olabilir (-20 °C’de)"
    assert _viscosity_hint(catalog, "F76", "en") == "The kinematic viscosity of this fluid is between 1,7 and 4,3 cSt (at 40 °C)"


def test_the_viscosity_line_is_empty_without_a_fluid_or_a_recorded_range(catalog):
    assert _viscosity_hint(catalog, "F76", fluid=None) == ""
    assert _viscosity_hint(catalog, "CONTROL_AIR") == ""


def test_library_values_are_shown_as_recorded_not_rounded_to_two_decimals():
    """Reported on the hand test: the GRE roughness 0,005 mm read "0,01" in the detail panel (twice the real value)."""
    from ui.dialogs.engineering_library_workspace import exact_number
    assert exact_number(0.005) == "0,005"
    assert exact_number(0.015) == "0,015"
    assert exact_number(0.0015) == "0,0015"
    assert exact_number(0.00152) == "0,00152"
    assert exact_number(838.0) == "838"
    assert exact_number(2339.3) == "2339,3"
    assert exact_number(0.1 + 0.2) == "0,3"  # no binary noise
