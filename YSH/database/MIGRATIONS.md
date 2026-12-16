# D243 V2 database migrations

Phase 3 adds schema only. Runtime paths remain `ApplicationPaths` paths under
`%LOCALAPPDATA%/YSH/data`. Tests supply temporary paths; this work does not open,
upgrade, or rewrite real runtime databases or source-tree legacy `.db` files.

## Transaction and version contract

`BaseDatabase.initialize()` starts `BEGIN IMMEDIATE` before inspecting schema,
serializing concurrent initializers. `migrations.migrate()` uses a savepoint and
ordered N -> N+1 functions. The entire upgrade is atomic, including first-time
version-table creation. Version advances only after each successful step. Any
failure rolls back every step in that initialization and raises `MigrationError`
with the database/version and original exception. Do not use `executescript`
inside a migration: SQLite may implicitly commit the surrounding transaction.

Both databases retain a single-row `schema_version(version INTEGER NOT NULL)`
format. Multiple records, negative/noninteger versions and newer versions are
rejected without changing the database. Already-current databases are untouched;
seeds are not reapplied on each reopen.

## Libraries: baseline (version 16)

The library has **no upgrade chain**. `database/library_schema.py` creates every
table, index and factory seed in its final form in one atomic step
(`create_library_schema`), and `LibraryDatabase.create_schema` publishes version 16
after it. A library file older than version 16 (or an unversioned legacy file with
tables) is **retired** by `LibraryDatabase.initialize()`: it is moved, not deleted, to
`…\YSH\backups\libraries-v<old>-<time>.db` and a new library is created. Edits the
user made in an old library are therefore not carried over. A library with a newer
version is rejected without being touched.

Tables created by the baseline besides the three base tables (`materials`,
`engineering_constants`, `pump_references`), `pipe_standards`, `pipe_sizes` and
`corrosion_allowance_circuits`, are the empty-at-creation relations below, the
catalog tables (`fluid_specifications`, `material_surfaces`, `engineering_rules`),
the completion tables (`fluid_catalog_profiles`, `operating_fluid_properties`,
`mechanical_grades`, `mechanical_grade_properties`, `fluid_aliases`) and their seeds.
Materials are seeded on first use by `MaterialService._seed()`.

A later schema change adds a numbered step after the baseline (see the developer guide).
The current library version is **21**: step 17 (`add_d243_seawater_rule`) inserts the factory D243
seawater velocity criterion `D243_SEAWATER_MAX` (3 m/s, project seawater document, Table 4) with
`INSERT OR IGNORE`, so a version 16 library is upgraded in place and keeps the user's edits. Step 18
(`add_factory_lists`) adds `pump_references.factory_key`, the `local_loss_components` table and the factory
lists of `core/factory_defaults.py` (ten reference ships of the project's Table 5; four local-loss components
with their K), again with `INSERT OR IGNORE` and unique `factory_key` indexes: a ship or component the user
already stored under a factory name is kept, and nothing the user deleted comes back on a later start. Step 19
(`add_aisi_316`) inserts the factory material AISI 316 (EN 1.4401, Rp0,2 205 MPa; data in `core/factory_defaults.py`) with
`INSERT OR IGNORE`, only into a library that already holds materials: an empty material table is filled on first use by
`MaterialService._seed`, whose list contains the same record (fixed id), so a new library gets it exactly once.
Step 20 (`add_vapor_pressure`) inserts the four reference vapour-pressure records (`F76`, `F44`, `WATER`, `SEAWATER`;
`property_name` `vapor_pressure`, Pa at 20 °C, no stored default) with `INSERT OR IGNORE` into the library's existing fluids: a fluid the
user deleted is not recreated, and a record the user changed or deleted is not brought back on a later start. They only feed the gray
information line beside Pb on the suction page; the program never fills Pb from them.
Step 21 (`add_roughness_table`) writes the Hydraulic Institute roughness table (Table 3.A.1, updated 2024-07-19): two new surface records
(`CUNI_7030_NEW`, `ALUMINIUM_BRASS_DRAWN`), the table's fiberglass value for `GRE_NEW` (it had none) and the table as a cross-check note on the factory
records it confirms. A record that still has its original note and value is completed; a changed value or note, and a record the user deleted,
stay as they are. It also inserts seven hydraulic example materials (`core/hydraulic_materials.py`: galvanized steel, copper, aluminium brass, GRE,
HDPE, PVC, cast iron; no strength value) with `INSERT OR IGNORE`, only into a library that already holds materials (a new file gets them from
`MaterialService`); one the user deletes does not come back.
`BASELINE_VERSION` stays 16; only a library older than 16 is retired to `backups`.

New tables (all initially empty):

| Table | Purpose / foreign keys |
| --- | --- |
| sources | Phase 2 source categories, organization/document/part/section/article, table/formula references, revision, effective/verification dates, verification status and notes |
| rule_sets | Versioned code/revision identity, organization, activity and verification; source_id -> sources |
| systems | Future bilingual system identities and factory/activity flags |
| circuits | Future bilingual circuit identities; system_id -> systems; code unique within a system |
| fluids | Future bilingual fluid identities and factory/activity flags |
| fluid_properties | Named numeric property, exact unit, optional temperature in deg C; fluid_id -> fluids, source_id -> sources |
| material_properties | Mechanical properties, allowable stress or roughness by property name/unit/optional temperature; material_id -> materials, source_id -> sources, rule_set_id -> rule_sets |
| pipe_standard_metadata | standard_id -> pipe_standards (one-to-one); optional standard family and source_id -> sources |
| pipe_size_metadata | pipe_size_id -> pipe_sizes (one-to-one); optional NPS, Schedule, tolerance and tolerance unit, source_id -> sources |
| engineering_constant_metadata | constant_id -> engineering_constants (one-to-one); source_id -> sources, rule_set_id -> rule_sets, system_id -> systems, circuit_id -> circuits; selection rationale |
| corrosion_allowance_sources | corrosion_circuit_id -> corrosion_allowance_circuits (one-to-one); source_id -> sources, rule_set_id -> rule_sets, circuit_id -> circuits |

These sidecar relations avoid changing existing positional repository inserts.
Engineering criteria continue to use existing `engineering_constants` values;
there is no competing constants/value table. Phase 2 enums define the permitted
source/status SQL CHECK values. Unknown metadata is NULL, including verification
status. A document's presence does not imply verification. Rule revisions share
a code but have distinct IDs; known `(code, revision)` pairs are unique. SQLite
allows multiple NULL revisions because unknown revision is not an asserted fact.

Foreign keys are enabled on every BaseDatabase connection. New foreign keys
use SQLite's default NO ACTION: referenced data cannot be silently removed.
New activity/factory flags have boolean CHECK constraints. New dates are nullable
ISO date TEXT (application boundary: `date.isoformat()`); new timestamps require
explicit ISO UTC-aware values following existing application conventions. No
existing timestamp or date is reinterpreted or backfilled.

### Explicit indexes

Each index supports an otherwise-unindexed foreign-key lookup/deletion check:

| Index | Table.column |
| --- | --- |
| idx_rule_sets_source | rule_sets.source_id |
| idx_fluid_properties_fluid | fluid_properties.fluid_id |
| idx_fluid_properties_source | fluid_properties.source_id |
| idx_material_properties_material | material_properties.material_id |
| idx_material_properties_source | material_properties.source_id |
| idx_material_properties_rule | material_properties.rule_set_id |
| idx_pipe_standard_metadata_source | pipe_standard_metadata.source_id |
| idx_pipe_size_metadata_source | pipe_size_metadata.source_id |
| idx_constant_metadata_source | engineering_constant_metadata.source_id |
| idx_constant_metadata_rule | engineering_constant_metadata.rule_set_id |
| idx_constant_metadata_system | engineering_constant_metadata.system_id |
| idx_constant_metadata_circuit | engineering_constant_metadata.circuit_id |
| idx_corrosion_sources_source | corrosion_allowance_sources.source_id |
| idx_corrosion_sources_rule | corrosion_allowance_sources.rule_set_id |
| idx_corrosion_sources_circuit | corrosion_allowance_sources.circuit_id |

Other new foreign keys are covered by primary/unique indexes, including the
leading system_id in circuits' unique(system_id, code). No speculative active-flag
indexes are added.

## Projects: unversioned -> global version 1

Existing `projects`, `calculations`, and `project_states` survive unchanged.
`schema_version` is the only new table. `project_states.schema_version` continues
to describe the serialized payload and is never updated by database migration.

For genuinely older project tables, missing descriptive/timestamp columns are
added without dropping the table, and a legacy `project_id` column can be renamed
to `id`. Extra columns and stable IDs are retained. Missing timestamps stay empty
(the existing legacy convention); no verification/current timestamp is invented.
A missing stable identifier or name causes rollback and a clear migration error.
Current three-table project databases require no column changes.

## Seeds and deferred work

The baseline seeds EN 10220 and the ASME B36.19M SCH 10S/5S pipe sizes, the three
corrosion-allowance circuits, the engineering catalog (fluids, surfaces, rules,
operating points, mechanical grade) in their final, verified form. No systems,
circuits, tolerances or K values are inserted. A local-loss library is deferred:
current K values remain user/project-state content.

## Verification

Tests cover the fresh baseline (tables, indexes, seed counts, foreign keys), its
atomic rollback and retry, the retirement of older libraries (`test_upgrade_backup`),
the project-database upgrade from unversioned tables, source/status constraints,
versioned rules, foreign keys, exact index inventory, reopening, concurrent
initialization, unsupported/ambiguous versions and missing steps.
