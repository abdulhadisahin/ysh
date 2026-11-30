"""Data-only upgrade: add the ASME B36.19M SCH 10S and SCH 5S pipe standards (idempotent)."""
import sqlite3
from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid5

from database.asme_b36_19_pipe_size_seed import SOURCE, STANDARDS


def create_v13_schema(connection: sqlite3.Connection) -> None:
    """Insert the ASME B36.19M SCH 10S / 5S standards and sizes; existing rows are left untouched."""
    now = datetime.now(timezone.utc).isoformat()
    for code, name, description, sizes in STANDARDS:
        connection.execute(
            "INSERT OR IGNORE INTO pipe_standards(id,code,display_name,description,source,is_active,created_at,modified_at) "
            "VALUES(?,?,?,?,?,1,?,?)",
            (str(uuid5(NAMESPACE_URL, f"d243:pipe-standard:{code}")), code, name, description, SOURCE, now, now))
        standard_id = connection.execute(
            "SELECT id FROM pipe_standards WHERE code=? COLLATE NOCASE", (code,)).fetchone()[0]
        connection.executemany(
            "INSERT OR IGNORE INTO pipe_sizes(id,standard_id,nominal_diameter,outside_diameter_mm,wall_thickness_mm,"
            "inside_diameter_mm,description,is_system,created_at,modified_at) VALUES(?,?,?,?,?,?,?,1,?,?)",
            [(str(uuid5(NAMESPACE_URL, f"d243:pipe-size:{code}:{dn}")), standard_id, dn, od, wall, inside, description, now, now)
             for dn, od, wall, inside in sizes()])
