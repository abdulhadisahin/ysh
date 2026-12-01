"""Reusable SQLite database infrastructure."""

from __future__ import annotations

import logging
import sqlite3
from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

BACKUPS_TO_KEEP = 5


class BaseDatabase(ABC):
    """Provides schema initialization and safe SQLite connections."""

    SCHEMA_VERSION: int | None = None

    def __init__(self, database_path: Path) -> None:
        """Configure the SQLite database file used by a concrete database."""
        self._database_path = database_path

    @property
    def backup_directory(self) -> Path:
        """Return the folder for pre-upgrade copies: the user ``backups`` folder next to ``data``."""
        parent = self._database_path.parent
        return (parent.parent if parent.name == "data" else parent) / "backups"

    def _backup_before_upgrade(self) -> Path | None:
        """Copy an existing, older database next to the user data before it is migrated.

        The backup is best effort: a failure is logged and never stops the application.
        Only the newest ``BACKUPS_TO_KEEP`` copies of this database are kept.
        """
        latest = self.SCHEMA_VERSION
        if latest is None or not self._database_path.is_file():
            return None
        try:
            with closing(sqlite3.connect(self._database_path)) as source:
                row = source.execute("SELECT version FROM schema_version").fetchone()
                version = row[0] if row else 0
                if type(version) is not int or version >= latest:
                    return None
                self.backup_directory.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                target = self.backup_directory / f"{self._database_path.stem}-v{version}-{stamp}.db"
                with closing(sqlite3.connect(target)) as copy:
                    source.backup(copy)
            pattern = f"{self._database_path.stem}-v*.db"
            for old in sorted(self.backup_directory.glob(pattern))[:-BACKUPS_TO_KEEP]:
                old.unlink(missing_ok=True)
            return target
        except (sqlite3.Error, OSError):
            logging.getLogger(__name__).warning(
                "Could not back up %s before the upgrade", self._database_path, exc_info=True)
            return None

    @property
    def database_path(self) -> Path:
        """Return the local path of the SQLite database file."""
        return self._database_path

    def initialize(self) -> None:
        """Create the database file and its schema when they do not exist."""
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        self._backup_before_upgrade()
        with self.connection() as connection:
            # Serialize schema inspection/upgrades and include DDL in the transaction.
            connection.execute("BEGIN IMMEDIATE")
            self.create_schema(connection)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a transaction-safe SQLite connection with foreign keys enabled."""
        connection = sqlite3.connect(self._database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @abstractmethod
    def create_schema(self, connection: sqlite3.Connection) -> None:
        """Create the database schema required by the concrete database."""
