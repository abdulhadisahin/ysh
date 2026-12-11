"""SQLite repository for the local-loss component list (factory entries and the user's own)."""
from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from datetime import datetime, timezone
from uuid import UUID, uuid4

from core.factory_defaults import FactoryLossComponent, LOSS_SOURCE
from core.local_loss_component import LocalLossComponent
from database.library_database import LibraryDatabase

_INSERT = ("INSERT INTO local_loss_components (id, name, k_coefficient, description, source, factory_key, "
           "created_at, modified_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)")


class LocalLossComponentRepository:
    """Stores the local-loss components in the local library database."""

    def __init__(self, database: LibraryDatabase) -> None:
        self._database = database

    def create(self, item: LocalLossComponent) -> LocalLossComponent:
        """Persist a component."""
        with self._database.connection() as c:
            c.execute(_INSERT, (str(item.id), item.name, item.k_coefficient, item.description, item.source,
                                item.factory_key, item.created_at.isoformat(), item.modified_at.isoformat()))
        return item

    def get_all(self) -> tuple[LocalLossComponent, ...]:
        """Return the components ordered by name."""
        with self._database.connection() as c:
            rows = c.execute("SELECT * FROM local_loss_components ORDER BY name COLLATE NOCASE").fetchall()
        return tuple(self._map(row) for row in rows)

    def get_by_id(self, item_id: UUID) -> LocalLossComponent | None:
        """Return one component by identifier."""
        with self._database.connection() as c:
            row = c.execute("SELECT * FROM local_loss_components WHERE id=?", (str(item_id),)).fetchone()
        return self._map(row) if row else None

    def name_exists(self, name: str, excluded_id: UUID | None = None) -> bool:
        """Check a case-insensitive name conflict."""
        sql, values = "SELECT 1 FROM local_loss_components WHERE name=? COLLATE NOCASE", (name,)
        if excluded_id:
            sql, values = sql + " AND id != ?", (name, str(excluded_id))
        with self._database.connection() as c:
            return c.execute(sql, values).fetchone() is not None

    def update(self, item: LocalLossComponent) -> LocalLossComponent:
        """Persist edits to a component."""
        with self._database.connection() as c:
            c.execute("UPDATE local_loss_components SET name=?, k_coefficient=?, description=?, source=?, "
                      "modified_at=? WHERE id=?", (item.name, item.k_coefficient, item.description, item.source,
                                                   item.modified_at.isoformat(), str(item.id)))
        return item

    def delete(self, item_id: UUID) -> None:
        """Delete a component."""
        with self._database.connection() as c:
            c.execute("DELETE FROM local_loss_components WHERE id=?", (str(item_id),))

    def restore_factory(self, components: Iterable[FactoryLossComponent]) -> int:
        """Bring every factory component back to its factory values and return how many were restored.

        An edited one returns to its factory values, a deleted one is stored again, and a component the user
        stored under a factory name becomes that factory component. Components the user added are never
        touched. A factory name that another record of the user already holds is skipped.
        """
        now = datetime.now(timezone.utc).isoformat()
        restored = 0
        with self._database.connection() as c:
            for item in components:
                row = c.execute("SELECT id FROM local_loss_components WHERE factory_key=?", (item.key,)).fetchone()
                if row is None:
                    row = c.execute("SELECT id FROM local_loss_components WHERE name=? COLLATE NOCASE "
                                    "AND factory_key IS NULL", (item.name,)).fetchone()
                clash = c.execute("SELECT 1 FROM local_loss_components WHERE name=? COLLATE NOCASE AND id IS NOT ?",
                                  (item.name, row["id"] if row else None)).fetchone()
                if clash:
                    continue
                if row is None:
                    c.execute(_INSERT, (str(uuid4()), item.name, item.k_coefficient, item.description, LOSS_SOURCE,
                                        item.key, now, now))
                else:
                    c.execute("UPDATE local_loss_components SET name=?, k_coefficient=?, description=?, source=?, "
                              "factory_key=?, modified_at=? WHERE id=?", (item.name, item.k_coefficient,
                              item.description, LOSS_SOURCE, item.key, now, row["id"]))
                restored += 1
        return restored

    @staticmethod
    def _map(row: sqlite3.Row) -> LocalLossComponent:
        return LocalLossComponent(
            id=UUID(row["id"]), name=row["name"], k_coefficient=row["k_coefficient"], description=row["description"],
            source=row["source"], factory_key=row["factory_key"],
            created_at=datetime.fromisoformat(row["created_at"]), modified_at=datetime.fromisoformat(row["modified_at"]))
