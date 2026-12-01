"""Data-only upgrade: remove the four residual-fuel grades that had no density data, and their rules."""
import sqlite3

REMOVED_FLUID_CODES = ("RMA_20", "RME_180", "RMG_380", "RMK_500")
REMOVED_RULE_PREFIX = "EVERLLENCE_HEAVY_FUEL_"


def create_v16_schema(connection: sqlite3.Connection) -> None:
    """Delete RMA 20, RME 180, RMG 380, RMK 500 (factory rows only) and the heavy-fuel Everllence rules."""
    marks = ",".join("?" for _ in REMOVED_FLUID_CODES)
    ids = [row[0] for row in connection.execute(
        f"SELECT id FROM fluids WHERE code IN ({marks}) COLLATE NOCASE AND is_factory=1", REMOVED_FLUID_CODES)]
    if ids:
        id_marks = ",".join("?" for _ in ids)
        tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        for table in tables:
            columns = {row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')}
            if table != "fluids" and "fluid_id" in columns:
                connection.execute(f'DELETE FROM "{table}" WHERE fluid_id IN ({id_marks})', ids)
        connection.execute(f"DELETE FROM fluids WHERE id IN ({id_marks})", ids)
    connection.execute("DELETE FROM engineering_rules WHERE code LIKE ? AND is_factory=1", (REMOVED_RULE_PREFIX + "%",))
