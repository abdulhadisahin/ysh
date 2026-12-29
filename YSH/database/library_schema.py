"""Baseline schema of the engineering library: every table, index and factory seed in its final form.

The library has no upgrade chain. A library file written by an older build is retired (moved to the
backups folder) by ``LibraryDatabase.initialize`` and a fresh one is created from this module.
A future change adds a numbered step in ``LibraryDatabase.create_schema`` after this baseline.
"""
from __future__ import annotations

import sqlite3
from dataclasses import fields, replace
from datetime import datetime, timezone
from typing import get_type_hints
from uuid import UUID, uuid4, NAMESPACE_URL, uuid5

from database.asme_b36_19_pipe_size_seed import SOURCE as ASME_SOURCE, STANDARDS as ASME_STANDARDS
from database.en_10220_pipe_size_seed import (
    EN_10220_DESCRIPTION, EN_10220_STANDARD, EN_10220_STANDARD_CODE, iter_en_10220_pipe_sizes,
)
from core.hydraulic_materials import hydraulic_reference_materials
from engineering.catalog import EngineeringRule, FluidSpecification, MaterialSurface
from engineering.catalog_completion import (
    FluidCatalogProfile, MechanicalGrade, MechanicalGradeProperty, OperatingFluidProperty,
)
from engineering.catalog_completion_seeds import FLUID_IDENTITIES, REQUIREMENTS, mechanical_seeds, operating_seeds
from engineering.catalog_seeds import (PROFILES, SURFACE_DEFAULT_NOTE, fluid_seeds, identity, rule_seeds,
                                        surface_seeds)
from core.factory_defaults import (AISI_316_DESCRIPTION, AISI_316_ID, AISI_316_NAME, AISI_316_ROUGHNESS_MM,
                                   AISI_316_SOURCE, AISI_316_YIELD_MPA, FACTORY_LOSS_COMPONENTS, FACTORY_SHIPS,
                                   LISTED_SHIPS, LOSS_SOURCE, RETIRED_FACTORY_SHIPS)
from engineering.provenance import SourceType, VerificationStatus

# Values come only from controlled domain enums, never user-provided SQL.
_SOURCE_TYPES = ", ".join(f"'{item.value}'" for item in SourceType)
_VERIFICATION = ", ".join(f"'{item.value}'" for item in VerificationStatus)
_STATUS = f"verification_status TEXT CHECK(verification_status IN ({_VERIFICATION}))"

BASE_TABLES = """
    CREATE TABLE materials (
      id TEXT PRIMARY KEY, name TEXT NOT NULL, designation TEXT NOT NULL COLLATE NOCASE UNIQUE,
      standard TEXT NOT NULL DEFAULT '', yield_strength_mpa REAL, roughness_mm REAL NOT NULL,
      description TEXT NOT NULL DEFAULT '', source TEXT NOT NULL, is_system INTEGER NOT NULL,
      created_at TEXT NOT NULL, modified_at TEXT NOT NULL);
    CREATE TABLE engineering_constants (
      id TEXT PRIMARY KEY, key TEXT NOT NULL COLLATE NOCASE UNIQUE, display_name TEXT NOT NULL, value REAL NOT NULL,
      unit TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '', source TEXT NOT NULL,
      is_system INTEGER NOT NULL, created_at TEXT NOT NULL, modified_at TEXT NOT NULL);
    CREATE TABLE pump_references (
      id TEXT PRIMARY KEY, ship_name TEXT NOT NULL COLLATE NOCASE UNIQUE,
      fuel_capacity_m3 REAL NOT NULL, pump_capacity_m3h REAL NOT NULL,
      description TEXT NOT NULL DEFAULT '', source TEXT NOT NULL,
      created_at TEXT NOT NULL, modified_at TEXT NOT NULL);
    CREATE TABLE pipe_standards (
      id TEXT PRIMARY KEY, code TEXT NOT NULL COLLATE NOCASE UNIQUE, display_name TEXT NOT NULL,
      description TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT '', is_active INTEGER NOT NULL DEFAULT 1,
      created_at TEXT NOT NULL, modified_at TEXT NOT NULL);
    CREATE TABLE pipe_sizes (
      id TEXT PRIMARY KEY, standard_id TEXT NOT NULL REFERENCES pipe_standards(id),
      nominal_diameter TEXT NOT NULL COLLATE NOCASE, outside_diameter_mm REAL NOT NULL,
      wall_thickness_mm REAL NOT NULL, inside_diameter_mm REAL NOT NULL, description TEXT NOT NULL DEFAULT '',
      is_system INTEGER NOT NULL, created_at TEXT NOT NULL, modified_at TEXT NOT NULL,
      UNIQUE(standard_id, nominal_diameter, outside_diameter_mm, wall_thickness_mm));
    CREATE TABLE corrosion_allowance_circuits (
      id TEXT PRIMARY KEY, code TEXT NOT NULL COLLATE NOCASE UNIQUE, display_name TEXT NOT NULL,
      default_corrosion_allowance_mm REAL NOT NULL, description TEXT NOT NULL DEFAULT '',
      is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, modified_at TEXT NOT NULL);
"""

TABLES: dict[str, str] = {
    "sources": f"""
        id TEXT PRIMARY KEY NOT NULL,
        source_type TEXT NOT NULL CHECK(source_type IN ({_SOURCE_TYPES})),
        source_organization TEXT, document TEXT, part TEXT, section TEXT, article TEXT,
        table_reference TEXT, formula_reference TEXT, revision TEXT,
        effective_date TEXT, verification_date TEXT, {_STATUS}, notes TEXT,
        created_at TEXT NOT NULL, modified_at TEXT NOT NULL
    """,
    "rule_sets": f"""
        id TEXT PRIMARY KEY NOT NULL, code TEXT NOT NULL COLLATE NOCASE,
        name TEXT NOT NULL, organization TEXT, revision TEXT, effective_date TEXT,
        {_STATUS}, source_id TEXT REFERENCES sources(id),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
        created_at TEXT NOT NULL, modified_at TEXT NOT NULL, UNIQUE(code, revision)
    """,
    "systems": """
        id TEXT PRIMARY KEY NOT NULL, code TEXT NOT NULL COLLATE NOCASE UNIQUE,
        name_tr TEXT NOT NULL, name_en TEXT,
        is_factory INTEGER NOT NULL DEFAULT 0 CHECK(is_factory IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
    """,
    "circuits": """
        id TEXT PRIMARY KEY NOT NULL, system_id TEXT NOT NULL REFERENCES systems(id),
        code TEXT NOT NULL COLLATE NOCASE, name_tr TEXT NOT NULL, name_en TEXT,
        is_factory INTEGER NOT NULL DEFAULT 0 CHECK(is_factory IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
        UNIQUE(system_id, code)
    """,
    "fluids": """
        id TEXT PRIMARY KEY NOT NULL, code TEXT NOT NULL COLLATE NOCASE UNIQUE,
        name_tr TEXT NOT NULL, name_en TEXT,
        is_factory INTEGER NOT NULL DEFAULT 0 CHECK(is_factory IN (0, 1)),
        is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
    """,
    "fluid_properties": f"""
        id TEXT PRIMARY KEY NOT NULL, fluid_id TEXT NOT NULL REFERENCES fluids(id),
        property_name TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL,
        reference_temperature_c REAL, source_id TEXT REFERENCES sources(id),
        {_STATUS}, created_at TEXT NOT NULL, modified_at TEXT NOT NULL
    """,
    "material_properties": f"""
        id TEXT PRIMARY KEY NOT NULL, material_id TEXT NOT NULL REFERENCES materials(id),
        property_name TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL,
        reference_temperature_c REAL, source_id TEXT REFERENCES sources(id),
        rule_set_id TEXT REFERENCES rule_sets(id), {_STATUS},
        created_at TEXT NOT NULL, modified_at TEXT NOT NULL
    """,
    "pipe_standard_metadata": """
        standard_id TEXT PRIMARY KEY NOT NULL REFERENCES pipe_standards(id),
        standard_family TEXT, source_id TEXT REFERENCES sources(id)
    """,
    "pipe_size_metadata": """
        pipe_size_id TEXT PRIMARY KEY NOT NULL REFERENCES pipe_sizes(id),
        nps TEXT, schedule TEXT, manufacturing_tolerance REAL, tolerance_unit TEXT,
        source_id TEXT REFERENCES sources(id)
    """,
    "engineering_constant_metadata": """
        constant_id TEXT PRIMARY KEY NOT NULL REFERENCES engineering_constants(id),
        source_id TEXT REFERENCES sources(id), rule_set_id TEXT REFERENCES rule_sets(id),
        system_id TEXT REFERENCES systems(id), circuit_id TEXT REFERENCES circuits(id),
        selection_reason TEXT
    """,
    "corrosion_allowance_sources": """
        corrosion_circuit_id TEXT PRIMARY KEY NOT NULL REFERENCES corrosion_allowance_circuits(id),
        source_id TEXT REFERENCES sources(id), rule_set_id TEXT REFERENCES rule_sets(id),
        circuit_id TEXT REFERENCES circuits(id)
    """,
}

# PK/UNIQUE indexes already cover parent IDs, codes, and circuits.system_id.
# Each explicit index supports one otherwise-unindexed foreign-key lookup.
INDEXES: dict[str, tuple[str, str]] = {
    "idx_rule_sets_source": ("rule_sets", "source_id"),
    "idx_fluid_properties_fluid": ("fluid_properties", "fluid_id"),
    "idx_fluid_properties_source": ("fluid_properties", "source_id"),
    "idx_material_properties_material": ("material_properties", "material_id"),
    "idx_material_properties_source": ("material_properties", "source_id"),
    "idx_material_properties_rule": ("material_properties", "rule_set_id"),
    "idx_pipe_standard_metadata_source": ("pipe_standard_metadata", "source_id"),
    "idx_pipe_size_metadata_source": ("pipe_size_metadata", "source_id"),
    "idx_constant_metadata_source": ("engineering_constant_metadata", "source_id"),
    "idx_constant_metadata_rule": ("engineering_constant_metadata", "rule_set_id"),
    "idx_constant_metadata_system": ("engineering_constant_metadata", "system_id"),
    "idx_constant_metadata_circuit": ("engineering_constant_metadata", "circuit_id"),
    "idx_corrosion_sources_source": ("corrosion_allowance_sources", "source_id"),
    "idx_corrosion_sources_rule": ("corrosion_allowance_sources", "rule_set_id"),
    "idx_corrosion_sources_circuit": ("corrosion_allowance_sources", "circuit_id"),
}

MODELS = {"fluid_specifications": FluidSpecification, "material_surfaces": MaterialSurface,
          "engineering_rules": EngineeringRule}
COMPLETION_MODELS = {"fluid_catalog_profiles": FluidCatalogProfile, "operating_fluid_properties": OperatingFluidProperty,
                     "mechanical_grades": MechanicalGrade, "mechanical_grade_properties": MechanicalGradeProperty}
_CATALOG_FOREIGN_KEYS = {
    "fluid_specifications": ", FOREIGN KEY(fluid_id) REFERENCES fluids(id)",
    "material_surfaces": ", FOREIGN KEY(material_id) REFERENCES materials(id)",
    "engineering_rules": ", FOREIGN KEY(profile_id) REFERENCES rule_sets(id)",
}
_COMPLETION_FOREIGN_KEYS = {
    "fluid_catalog_profiles": ", FOREIGN KEY(fluid_id) REFERENCES fluids(id)",
    "operating_fluid_properties": ", FOREIGN KEY(fluid_id) REFERENCES fluids(id)",
    "mechanical_grades": "",
    "mechanical_grade_properties": ", FOREIGN KEY(grade_id) REFERENCES mechanical_grades(id)",
}
_SEED_TIMESTAMP = "2026-11-17T00:00:00+00:00"
_CORROSION_CIRCUITS = (("FUEL", "Yakıt Devresi", 1.0), ("SEA_WATER", "Deniz Suyu Devresi", 3.0),
                       ("BOILER_BLOWDOWN", "Kazan Blöf Devresi", 1.5))


def scalar(value):
    """Convert a catalog dataclass value to its SQLite representation."""
    if isinstance(value, (UUID, datetime)):
        return value.isoformat() if isinstance(value, datetime) else str(value)
    return int(value) if isinstance(value, bool) else value


def insert(connection: sqlite3.Connection, table: str, row) -> None:
    """Insert one catalog dataclass row; an existing row is left untouched."""
    names = [item.name for item in fields(row)]
    connection.execute(f'INSERT OR IGNORE INTO {table} ({",".join(names)}) VALUES ({",".join("?" for _ in names)})',
                       tuple(scalar(getattr(row, name)) for name in names))


def create_library_schema(connection: sqlite3.Connection) -> None:
    """Create every library table and index and insert all factory seeds (no ``executescript``)."""
    for statement in BASE_TABLES.split(";"):
        if statement.strip():
            connection.execute(statement)
    _seed_pipe_sizes(connection)
    _seed_corrosion_circuits(connection)
    for table, definition in TABLES.items():
        connection.execute(f"CREATE TABLE {table} ({definition})")
    for name, (table, column) in INDEXES.items():
        connection.execute(f"CREATE INDEX {name} ON {table} ({column})")
    _create_catalog(connection)
    _create_completion(connection)
    _seed_asme_pipe_sizes(connection)


def _seed_pipe_sizes(connection: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc).isoformat()
    standard_id = str(uuid4())
    connection.execute(
        "INSERT INTO pipe_standards (id, code, display_name, description, source, is_active, created_at, modified_at) "
        "VALUES (?, ?, ?, ?, ?, 1, ?, ?)",
        (standard_id, EN_10220_STANDARD_CODE, EN_10220_STANDARD, EN_10220_DESCRIPTION, "EN 10220", now, now))
    connection.executemany(
        "INSERT INTO pipe_sizes (id, standard_id, nominal_diameter, outside_diameter_mm, wall_thickness_mm, "
        "inside_diameter_mm, description, is_system, created_at, modified_at) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?)",
        [(str(uuid4()), standard_id, dn, od, wall, inside, EN_10220_DESCRIPTION, now, now)
         for dn, od, wall, inside in iter_en_10220_pipe_sizes()])


def add_d243_seawater_rule(connection: sqlite3.Connection) -> None:
    """Step 17: the factory D243 seawater velocity criterion (3 m/s, project document). Idempotent."""
    for row in rule_seeds():
        if row.code == "D243_SEAWATER_MAX":
            insert(connection, "engineering_rules", row)


def add_factory_lists(connection: sqlite3.Connection) -> None:
    """Step 18: factory reference ships and local-loss components. Idempotent; existing rows are kept.

    ``factory_key`` ties a stored record to its factory original, so the user can change or delete it and
    still restore it. A ship the user already stored under a factory name keeps its own values.
    """
    if "factory_key" not in {row[1] for row in connection.execute("PRAGMA table_info(pump_references)")}:
        connection.execute("ALTER TABLE pump_references ADD COLUMN factory_key TEXT")
    connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_pump_references_factory_key "
                       "ON pump_references (factory_key) WHERE factory_key IS NOT NULL")
    connection.execute("""CREATE TABLE IF NOT EXISTS local_loss_components (
      id TEXT PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, k_coefficient REAL NOT NULL,
      description TEXT NOT NULL DEFAULT '', source TEXT NOT NULL, factory_key TEXT,
      created_at TEXT NOT NULL, modified_at TEXT NOT NULL)""")
    connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_local_loss_components_factory_key "
                       "ON local_loss_components (factory_key) WHERE factory_key IS NOT NULL")
    now = datetime.now(timezone.utc).isoformat()
    connection.executemany(
        "INSERT OR IGNORE INTO pump_references (id, ship_name, fuel_capacity_m3, pump_capacity_m3h, description, "
        "source, created_at, modified_at, factory_key) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [(str(uuid4()), ship.name, ship.fuel_capacity_m3, ship.pump_capacity_m3h, ship.description, ship.source,
          now, now, ship.key) for ship in FACTORY_SHIPS])
    connection.executemany(
        "INSERT OR IGNORE INTO local_loss_components (id, name, k_coefficient, description, source, factory_key, "
        "created_at, modified_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(str(uuid4()), item.name, item.k_coefficient, item.description, LOSS_SOURCE, item.key, now, now)
         for item in FACTORY_LOSS_COMPONENTS])


def add_aisi_316(connection: sqlite3.Connection) -> None:
    """Step 19: the factory AISI 316 (EN 1.4401) pipe material. Idempotent; existing rows are kept.

    Only a library that already holds materials gets the row here. A library whose material table is still
    empty (a new file) is filled on first use by ``MaterialService``, whose list includes this record, so nothing
    is inserted for it. ``INSERT OR IGNORE`` keeps a material the user already stored under the same designation,
    and a record the user deletes is not brought back on a later start (the step runs once).
    """
    if connection.execute("SELECT 1 FROM materials LIMIT 1").fetchone() is None:
        return
    now = datetime.now(timezone.utc).isoformat()
    connection.execute(
        "INSERT OR IGNORE INTO materials (id, name, designation, standard, yield_strength_mpa, roughness_mm, "
        "description, source, is_system, created_at, modified_at) VALUES (?, ?, ?, '', ?, ?, ?, ?, 1, ?, ?)",
        (str(AISI_316_ID), AISI_316_NAME, AISI_316_NAME, AISI_316_YIELD_MPA, AISI_316_ROUGHNESS_MM,
         AISI_316_DESCRIPTION, AISI_316_SOURCE, now, now))


def add_vapor_pressure(connection: sqlite3.Connection) -> None:
    """Step 20: reference vapour-pressure records (information line beside Pb on the suction page). Idempotent.

    The records only describe a value; no default is stored, so the program never fills Pb from them. A fluid the
    user deleted gets nothing (no fluid is recreated), a record the user changed or deleted is not brought back on a
    later start (the step runs once), and ``INSERT OR IGNORE`` keeps anything already stored under the same code.
    """
    for row in fluid_seeds():
        if row.property_name != "vapor_pressure":
            continue
        found = connection.execute("SELECT id FROM fluids WHERE code=? COLLATE NOCASE",
                                   (row.code.rsplit("_VAPOR_PRESSURE", 1)[0],)).fetchone()
        if found is not None:
            insert(connection, "fluid_specifications", replace(row, fluid_id=UUID(found[0])))


# Roughness records the HI table adds in step 21 (a record the user deleted from the older ones is not brought back).
HI_TABLE_NEW_SURFACES = ("CUNI_7030_NEW", "ALUMINIUM_BRASS_DRAWN")


def add_roughness_table(connection: sqlite3.Connection) -> None:
    """Step 21: the Hydraulic Institute roughness table and one example material of each other kind of pipe.

    * Two new roughness records (Cu-Ni 70/30, aluminium brass) are inserted.
    * A factory roughness record that still has its original note and value is completed: GRE (no value before) gets
      the table's fiberglass value, and the records the table confirms get the table written down as a cross-check.
      A record the user changed (another value or note) is not touched.
    * The factory hydraulic example materials (``hydraulic_reference_materials``) are inserted into a library that
      already holds materials; a new file gets them from ``MaterialService``. ``INSERT OR IGNORE`` keeps a material
      stored under the same designation, and one the user deletes is not brought back (the step runs once).
    """
    for seed in surface_seeds():
        if seed.code in HI_TABLE_NEW_SURFACES:
            insert(connection, "material_surfaces", seed)
            continue
        found = connection.execute("SELECT roughness_mm, source_note FROM material_surfaces WHERE code=?",
                                   (seed.code,)).fetchone()
        if found is not None and found[1] == SURFACE_DEFAULT_NOTE and found[0] in (None, seed.roughness_mm) \
                and seed.source_note != SURFACE_DEFAULT_NOTE:
            connection.execute(
                "UPDATE material_surfaces SET roughness_mm=?, source_authority=?, source_document=?, source_note=?, "
                "verification=?, modified_at=? WHERE code=?",
                (seed.roughness_mm, seed.source_authority, seed.source_document, seed.source_note, seed.verification,
                 datetime.now(timezone.utc).isoformat(), seed.code))
    if connection.execute("SELECT 1 FROM materials LIMIT 1").fetchone() is None:
        return
    now = datetime.now(timezone.utc).isoformat()
    for material in hydraulic_reference_materials():
        connection.execute(
            "INSERT OR IGNORE INTO materials (id, name, designation, standard, yield_strength_mpa, roughness_mm, "
            "description, source, is_system, created_at, modified_at) VALUES (?, ?, ?, '', NULL, ?, ?, ?, 1, ?, ?)",
            (str(material.id), material.name, material.designation, material.roughness_mm, material.description,
             material.source, now, now))


def _seed_corrosion_circuits(connection: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc).isoformat()
    connection.executemany(
        "INSERT INTO corrosion_allowance_circuits (id, code, display_name, default_corrosion_allowance_mm, "
        "description, is_active, created_at, modified_at) VALUES (?, ?, ?, ?, ?, 1, ?, ?)",
        [(str(uuid4()), code, name, value, "D243 varsayılan korozyon artımı.", now, now)
         for code, name, value in _CORROSION_CIRCUITS])


def _column_definitions(model) -> list[str]:
    types = get_type_hints(model)
    columns = []
    for item in fields(model):
        kind = "REAL" if "float" in str(types[item.name]) else "INTEGER" if types[item.name] is bool else "TEXT"
        constraint = " PRIMARY KEY NOT NULL" if item.name == "id" else " NOT NULL UNIQUE" if item.name == "code" else ""
        columns.append(f"{item.name} {kind}{constraint}")
    return columns


def _create_catalog(connection: sqlite3.Connection) -> None:
    for table, model in MODELS.items():
        connection.execute(f'CREATE TABLE {table} ({",".join(_column_definitions(model))}{_CATALOG_FOREIGN_KEYS[table]})')
    profile_ids = {}
    for profile in PROFILES:
        profile_id = identity("profile:" + profile)
        connection.execute("INSERT INTO rule_sets(id,code,name,is_active,created_at,modified_at) VALUES(?,?,?,1,?,?)",
                           (str(profile_id), "ENG_" + profile, profile, _SEED_TIMESTAMP, _SEED_TIMESTAMP))
        profile_ids[profile_id] = profile_id
    for row in fluid_seeds():
        fluid_code = row.code.rsplit("_" + row.property_name.upper(), 1)[0]
        found = connection.execute("SELECT id FROM fluids WHERE code=? COLLATE NOCASE", (fluid_code,)).fetchone()
        fluid_id = UUID(found[0]) if found else row.fluid_id
        if not found:
            connection.execute("INSERT INTO fluids(id,code,name_tr,name_en,is_factory,is_active) VALUES(?,?,?,?,1,1)",
                               (str(fluid_id), fluid_code, row.name, row.name))
        insert(connection, "fluid_specifications", replace(row, fluid_id=fluid_id))
    for row in surface_seeds():
        insert(connection, "material_surfaces", row)
    for row in rule_seeds():
        insert(connection, "engineering_rules", replace(row, profile_id=profile_ids[row.profile_id]))
    connection.execute("CREATE INDEX idx_fluid_specs_fluid ON fluid_specifications(fluid_id)")
    connection.execute("CREATE INDEX idx_engineering_rules_profile ON engineering_rules(profile_id)")


def _create_completion(connection: sqlite3.Connection) -> None:
    for table, model in COMPLETION_MODELS.items():
        columns = []
        for item in fields(model):
            kind = "REAL" if "float" in str(item.type) else "INTEGER" if item.type is bool else "TEXT"
            key = item.name == "id" or (table == "fluid_catalog_profiles" and item.name == "fluid_id")
            constraint = (" PRIMARY KEY NOT NULL" if key
                          else " UNIQUE NOT NULL" if item.name in ("code", "canonical_code") else "")
            columns.append(f"{item.name} {kind}{constraint}")
        connection.execute(f'CREATE TABLE {table} ({",".join(columns)}{_COMPLETION_FOREIGN_KEYS[table]})')
    connection.execute("CREATE TABLE fluid_aliases (alias TEXT PRIMARY KEY COLLATE NOCASE, "
                       "fluid_id TEXT NOT NULL REFERENCES fluids(id))")
    ids = {}
    for code, name_tr, name_en, classification, aliases in FLUID_IDENTITIES:
        found = connection.execute("SELECT id FROM fluids WHERE code=? COLLATE NOCASE", (code,)).fetchone()
        fluid_id = UUID(found["id"]) if found else identity("fluid:" + code)
        if not found:
            connection.execute("INSERT INTO fluids(id,code,name_tr,name_en,is_factory,is_active) VALUES(?,?,?,?,1,1)",
                               (str(fluid_id), code, name_tr, name_en))
        ids[code] = fluid_id
        insert(connection, "fluid_catalog_profiles", FluidCatalogProfile(
            fluid_id=fluid_id, canonical_code=code, classification=classification,
            operating_requirements=REQUIREMENTS[classification],
            concentration_basis="volume_percent" if code == "FOAM_SOLUTION" else ""))
        for alias in (*aliases, code):
            # A fluid code keeps its identity; an alias can never shadow another fluid's code.
            conflict = connection.execute("SELECT id FROM fluids WHERE code=? COLLATE NOCASE", (alias,)).fetchone()
            if conflict and conflict["id"] != str(fluid_id):
                continue
            connection.execute("INSERT OR IGNORE INTO fluid_aliases(alias,fluid_id) VALUES(?,?)", (alias, str(fluid_id)))
    for row in operating_seeds(ids):
        insert(connection, "operating_fluid_properties", row)
    grade, properties = mechanical_seeds()
    insert(connection, "mechanical_grades", grade)
    for row in properties:
        insert(connection, "mechanical_grade_properties", replace(row, grade_id=grade.id))


def _seed_asme_pipe_sizes(connection: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc).isoformat()
    for code, name, description, sizes in ASME_STANDARDS:
        standard_id = str(uuid5(NAMESPACE_URL, f"d243:pipe-standard:{code}"))
        connection.execute(
            "INSERT INTO pipe_standards(id,code,display_name,description,source,is_active,created_at,modified_at) "
            "VALUES(?,?,?,?,?,1,?,?)", (standard_id, code, name, description, ASME_SOURCE, now, now))
        connection.executemany(
            "INSERT INTO pipe_sizes(id,standard_id,nominal_diameter,outside_diameter_mm,wall_thickness_mm,"
            "inside_diameter_mm,description,is_system,created_at,modified_at) VALUES(?,?,?,?,?,?,?,1,?,?)",
            [(str(uuid5(NAMESPACE_URL, f"d243:pipe-size:{code}:{dn}")), standard_id, dn, od, wall, inside, description, now, now)
             for dn, od, wall, inside in sizes()])


def add_cuni_pipe_sizes(connection: sqlite3.Connection) -> None:
    """Step 23: CuNi10Fe pipe sizes as a pipe standard, so Pipe Design can recommend a CuNi DN (DN250 is 267 mm, not 273). Idempotent."""
    from engineering.pipe_design.standard_names import STANDARD_NAMES
    from engineering.pipe_design.wall_standards import CUNI10_PIPES
    code, now = "CUNI_EEMUA_234", datetime.now(timezone.utc).isoformat()
    if connection.execute("SELECT 1 FROM pipe_standards WHERE code=?", (code,)).fetchone():
        return
    description = "CuNi10Fe (90/10) boru, EEMUA 234/1 (2016), 16 bar serisi; değerler üretici tablolarından."
    standard_id = str(uuid5(NAMESPACE_URL, f"d243:pipe-standard:{code}"))
    connection.execute(
        "INSERT INTO pipe_standards(id,code,display_name,description,source,is_active,created_at,modified_at) "
        "VALUES(?,?,?,?,?,1,?,?)", (standard_id, code, STANDARD_NAMES[code], description, "EEMUA 234/1", now, now))
    connection.executemany(
        "INSERT INTO pipe_sizes(id,standard_id,nominal_diameter,outside_diameter_mm,wall_thickness_mm,"
        "inside_diameter_mm,description,is_system,created_at,modified_at) VALUES(?,?,?,?,?,?,?,1,?,?)",
        [(str(uuid5(NAMESPACE_URL, f"d243:pipe-size:{code}:{dn}")), standard_id, dn, od, wall, round(od - 2 * wall, 6), description, now, now)
         for dn, od, wall, _thicker in CUNI10_PIPES])


def update_factory_ships(connection: sqlite3.Connection) -> None:
    """Step 22: the factory reference ships become the 18 ships of the empirical list. Idempotent; the user's data is kept.

    * A ship the user stored under the name of a new factory ship (same ship, typed by hand) becomes that factory ship
      and keeps its own values, so a later "restore factory ships" knows it.
    * A new factory ship the library does not hold yet is inserted.
    * A factory ship that left the list (TVEG, the same ship as TCG UFUK) is removed when it still has its factory
      values; one the user changed stays as the user's own record, without a factory key.
    """
    now = datetime.now(timezone.utc).isoformat()
    for ship in LISTED_SHIPS:
        if connection.execute("SELECT 1 FROM pump_references WHERE factory_key=?", (ship.key,)).fetchone():
            continue
        own = connection.execute("SELECT id FROM pump_references WHERE ship_name=? COLLATE NOCASE AND factory_key IS NULL",
                                 (ship.name,)).fetchone()
        if own is not None:
            connection.execute("UPDATE pump_references SET factory_key=?, source=?, modified_at=? WHERE id=?",
                               (ship.key, ship.source, now, own[0]))
        else:
            connection.execute(
                "INSERT OR IGNORE INTO pump_references (id, ship_name, fuel_capacity_m3, pump_capacity_m3h, description, "
                "source, created_at, modified_at, factory_key) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (str(uuid4()), ship.name, ship.fuel_capacity_m3, ship.pump_capacity_m3h, ship.description, ship.source,
                 now, now, ship.key))
    for ship in RETIRED_FACTORY_SHIPS:
        row = connection.execute("SELECT id, fuel_capacity_m3, pump_capacity_m3h, description, ship_name FROM pump_references "
                                 "WHERE factory_key=?", (ship.key,)).fetchone()
        if row is None:
            continue
        unchanged = (row[1], row[2], row[3], row[4]) == (ship.fuel_capacity_m3, ship.pump_capacity_m3h, ship.description, ship.name)
        if unchanged:
            connection.execute("DELETE FROM pump_references WHERE id=?", (row[0],))
        else:
            connection.execute("UPDATE pump_references SET factory_key=NULL, modified_at=? WHERE id=?", (now, row[0]))
