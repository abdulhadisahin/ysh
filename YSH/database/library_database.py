"""SQLite file of the per-user engineering library: baseline schema, retirement of older files."""

from __future__ import annotations

import logging
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from database.base_database import BaseDatabase
from database.library_schema import (add_aisi_316, add_cuni_pipe_sizes, add_d243_seawater_rule, add_factory_lists, add_roughness_table,
                                     add_vapor_pressure, create_library_schema, update_factory_ships)
from database.migrations import migrate
from paths import ApplicationPaths


class LibraryDatabase(BaseDatabase):
    """Creates the per-user editable engineering library from its baseline schema."""

    SCHEMA_VERSION = 23
    # The baseline is the first and only step: a library file older than this version is retired.
    BASELINE_VERSION = 16

    def __init__(self, database_path: Path | None = None) -> None:
        super().__init__(database_path or ApplicationPaths().libraries_database_path)

    def initialize(self) -> None:
        """Retire a library written by an older build, then create or open the current one."""
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        self._retire_older_library()
        super().initialize()

    def create_schema(self, connection: sqlite3.Connection) -> None:
        """Create the baseline in one atomic step; later schema changes are added as numbered steps."""
        migrate(connection, database="libraries", latest=self.SCHEMA_VERSION,
                steps={self.BASELINE_VERSION: create_library_schema, 17: add_d243_seawater_rule,
                       18: add_factory_lists, 19: add_aisi_316, 20: add_vapor_pressure, 21: add_roughness_table,
                       22: update_factory_ships, 23: add_cuni_pipe_sizes}, initial=self.BASELINE_VERSION - 1)

    def _retire_older_library(self) -> Path | None:
        """Move a library file older than the baseline into the backups folder; the next step creates a new one.

        Older libraries came from an upgrade chain that no longer exists. The file is kept, never deleted.
        """
        if not self._database_path.is_file():
            return None
        try:
            with closing(sqlite3.connect(self._database_path)) as probe:
                tables = {row[0] for row in probe.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                version = (probe.execute("SELECT version FROM schema_version").fetchone() or (0,))[0] \
                    if "schema_version" in tables else None
        except sqlite3.Error:
            return None
        if not tables - {"schema_version"}:
            return None  # an empty file is simply filled
        if version is not None and (type(version) is not int or version >= self.BASELINE_VERSION):
            return None  # current (or newer: rejected later by migrate without touching it)
        self.backup_directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = self.backup_directory / f"{self._database_path.stem}-v{version or 0}-{stamp}.db"
        shutil.move(str(self._database_path), target)
        for suffix in ("-wal", "-shm", "-journal"):
            Path(str(self._database_path) + suffix).unlink(missing_ok=True)
        logging.getLogger(__name__).warning("Retired the older library %s -> %s", self._database_path, target)
        return target
