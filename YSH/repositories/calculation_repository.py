"""SQLite repository for calculations owned by projects."""
from __future__ import annotations
import json
import sqlite3
from datetime import datetime
from uuid import UUID
from core.calculation import Calculation
from database.project_database import ProjectDatabase
class CalculationRepository:
    """Persists module-specific calculation data with relational project ownership."""
    def __init__(self,database:ProjectDatabase)->None:
        """Create the repository with the project database."""
        self._database=database
    def append_snapshot(self, snapshot: object) -> None:
        """Insert once using a namespaced UUID key; one row per snapshot."""
        from engineering.snapshots.models import CalculationSnapshot
        if not isinstance(snapshot,CalculationSnapshot) or snapshot.project_id is None:
            raise ValueError("A project-owned calculation snapshot is required")
        payload=json.loads(snapshot.to_json())
        timestamp=snapshot.created_at.isoformat()
        key=f"snapshot:{snapshot.module_code.value}:{snapshot.snapshot_id}"
        with self._database.connection() as connection:
            connection.execute(
                "INSERT INTO calculations (id,project_id,calculation_type,module_version,created_at,modified_at,input_data_json,result_data_json,trace_data_json) VALUES (?,?,?,?,?,?,?,?,?)",
                (str(snapshot.snapshot_id),str(snapshot.project_id),key,"snapshot-1",timestamp,timestamp,
                 "{}",json.dumps({"snapshot":payload},ensure_ascii=False,allow_nan=False),"{}"))

    def get_snapshot_records(self, project_id: UUID) -> tuple[Calculation, ...]:
        """Read only namespaced history rows for the requested project."""
        with self._database.connection() as connection:
            rows=connection.execute(
                "SELECT * FROM calculations WHERE project_id=? AND calculation_type LIKE 'snapshot:%' ORDER BY created_at DESC,id DESC",
                (str(project_id),)).fetchall()
        return tuple(self._map(row) for row in rows)

    @staticmethod
    def _map(row:sqlite3.Row)->Calculation:
        return Calculation(id=UUID(row["id"]),project_id=UUID(row["project_id"]),calculation_type=row["calculation_type"],created_at=datetime.fromisoformat(row["created_at"]),inputs=json.loads(row["input_data_json"]),outputs={"results":json.loads(row["result_data_json"]),"trace":json.loads(row["trace_data_json"])})
