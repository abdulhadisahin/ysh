"""Phase 2A contracts for standard-owned pipe-library geometry."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from core.pipe_size import PipeSize
from database.en_10220_pipe_size_seed import EN_10220_STANDARD_CODE
from database.library_database import LibraryDatabase
from repositories.pipe_size_repository import PipeSizeRepository
from services.pipe_size_service import PipeSizeService


def test_fresh_library_creates_and_seeds_the_en_10220_standard(
    library_database: LibraryDatabase, pipe_size_service: PipeSizeService
) -> None:
    """A new runtime database starts directly at the standard-aware schema."""
    with library_database.connection() as connection:
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(pipe_sizes)")}
        version = connection.execute("SELECT version FROM schema_version").fetchone()["version"]
    standard = pipe_size_service.get_standard_by_code(EN_10220_STANDARD_CODE)

    assert version == LibraryDatabase.SCHEMA_VERSION
    assert "standard_id" in columns
    assert standard.display_name == "EN 10220 / ISO 4200"
    assert pipe_size_service.get_pipe_sizes_for_standard(standard.id)


def test_standard_scoped_queries_do_not_mix_geometry_and_allow_same_dn(
    pipe_size_service: PipeSizeService,
) -> None:
    """The natural key is standard + DN + geometry, never globally DN-only."""
    alternate = pipe_size_service.create_standard(code="TEST_ALT", display_name="Test Alt")
    created = pipe_size_service.create_pipe_size(
        nominal_diameter="DN80", outside_diameter_mm=101.6,
        wall_thickness_mm=4.0, inside_diameter_mm=93.6, standard_id=alternate.id,
    )
    pipe_size_service.create_pipe_size(
        nominal_diameter="DN80", outside_diameter_mm=101.6,
        wall_thickness_mm=5.0, inside_diameter_mm=91.6, standard_id=alternate.id,
    )
    en_records = pipe_size_service.get_pipe_sizes_for_standard(EN_10220_STANDARD_CODE)
    alternate_records = pipe_size_service.get_pipe_sizes_for_standard(alternate.id)

    assert created.standard_id == alternate.id
    assert {item.standard_id for item in alternate_records} == {alternate.id}
    assert all(item.standard_id != alternate.id for item in en_records)
    assert len([item for item in alternate_records if item.nominal_diameter == "DN80"]) == 2


def test_repository_rejects_standardless_geometry(library_database: LibraryDatabase) -> None:
    """Only the service may apply the temporary Phase 2A EN 10220 default."""
    repository = PipeSizeRepository(library_database)
    with pytest.raises(ValueError, match="standard"):
        repository.create(PipeSize("DN900", 914.4, 10.0, 894.4))


def test_legacy_editor_create_defaults_to_en_10220(pipe_size_service: PipeSizeService) -> None:
    """No new visible selector is needed before Phase 2B."""
    created = pipe_size_service.create_pipe_size(
        nominal_diameter="DN900", outside_diameter_mm=914.4,
        wall_thickness_mm=10.0, inside_diameter_mm=894.4,
    )
    assert created.standard == "EN 10220 / ISO 4200"
    assert created in pipe_size_service.get_pipe_sizes_for_standard(EN_10220_STANDARD_CODE)
