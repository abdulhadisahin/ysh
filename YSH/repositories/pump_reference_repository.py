"""SQLite repository for saved fuel transfer pump references."""
from __future__ import annotations
import sqlite3
from collections.abc import Iterable
from datetime import datetime, timezone
from uuid import UUID, uuid4
from core.factory_defaults import FactoryShip, SHIP_SOURCE
from core.pump_reference import PumpReference
from database.library_database import LibraryDatabase
class PumpReferenceRepository:
    """Stores reference ships in the local library database."""
    def __init__(self,database:LibraryDatabase)->None:self._database=database
    def create(self,item:PumpReference)->PumpReference:
        """Persist a reference record."""
        with self._database.connection() as c:c.execute("INSERT INTO pump_references (id,ship_name,fuel_capacity_m3,pump_capacity_m3h,description,source,created_at,modified_at,factory_key) VALUES (?,?,?,?,?,?,?,?,?)",(str(item.id),item.ship_name,item.fuel_capacity_m3,item.pump_capacity_m3h,item.description,item.source,item.created_at.isoformat(),item.modified_at.isoformat(),item.factory_key))
        return item
    def get_all(self)->tuple[PumpReference,...]:
        """Return references ordered by ship name."""
        with self._database.connection() as c:rows=c.execute("SELECT * FROM pump_references ORDER BY ship_name COLLATE NOCASE").fetchall()
        return tuple(self._map(row) for row in rows)
    def get_by_id(self,item_id:UUID)->PumpReference|None:
        """Return one reference by identifier."""
        with self._database.connection() as c:row=c.execute("SELECT * FROM pump_references WHERE id=?",(str(item_id),)).fetchone()
        return self._map(row) if row else None
    def ship_name_exists(self,name:str,excluded_id:UUID|None=None)->bool:
        """Check a case-insensitive ship-name conflict."""
        sql="SELECT 1 FROM pump_references WHERE ship_name=? COLLATE NOCASE";values:tuple[str,...]=(name,)
        if excluded_id:sql+=" AND id != ?";values=(name,str(excluded_id))
        with self._database.connection() as c:return c.execute(sql,values).fetchone() is not None
    def update(self,item:PumpReference)->PumpReference:
        """Persist edits to a reference."""
        with self._database.connection() as c:c.execute("UPDATE pump_references SET ship_name=?,fuel_capacity_m3=?,pump_capacity_m3h=?,description=?,source=?,modified_at=? WHERE id=?",(item.ship_name,item.fuel_capacity_m3,item.pump_capacity_m3h,item.description,item.source,item.modified_at.isoformat(),str(item.id)))
        return item
    def delete(self,item_id:UUID)->None:
        """Delete a reference record."""
        with self._database.connection() as c:c.execute("DELETE FROM pump_references WHERE id=?",(str(item_id),))
    def restore_factory(self,ships:Iterable[FactoryShip])->int:
        """Bring every factory ship back to its factory values and return how many were restored.

        An edited factory ship returns to its factory values, a deleted one is stored again, and a ship the
        user stored under a factory name becomes that factory ship. Ships the user added are never touched. A
        factory name that another record of the user already holds is skipped.
        """
        now=datetime.now(timezone.utc).isoformat();restored=0
        with self._database.connection() as c:
            for ship in ships:
                row=c.execute("SELECT id FROM pump_references WHERE factory_key=?",(ship.key,)).fetchone()
                if row is None:row=c.execute("SELECT id FROM pump_references WHERE ship_name=? COLLATE NOCASE AND factory_key IS NULL",(ship.name,)).fetchone()
                if row is not None and c.execute("SELECT 1 FROM pump_references WHERE ship_name=? COLLATE NOCASE AND id!=?",(ship.name,row["id"])).fetchone():continue
                if row is None and c.execute("SELECT 1 FROM pump_references WHERE ship_name=? COLLATE NOCASE",(ship.name,)).fetchone():continue
                values=(ship.name,ship.fuel_capacity_m3,ship.pump_capacity_m3h,ship.description,SHIP_SOURCE)
                if row is None:c.execute("INSERT INTO pump_references (id,ship_name,fuel_capacity_m3,pump_capacity_m3h,description,source,created_at,modified_at,factory_key) VALUES (?,?,?,?,?,?,?,?,?)",(str(uuid4()),*values,now,now,ship.key))
                else:c.execute("UPDATE pump_references SET ship_name=?,fuel_capacity_m3=?,pump_capacity_m3h=?,description=?,source=?,modified_at=?,factory_key=? WHERE id=?",(*values,now,ship.key,row["id"]))
                restored+=1
        return restored
    @staticmethod
    def _map(row:sqlite3.Row)->PumpReference:return PumpReference(id=UUID(row["id"]),ship_name=row["ship_name"],fuel_capacity_m3=row["fuel_capacity_m3"],pump_capacity_m3h=row["pump_capacity_m3h"],description=row["description"],source=row["source"],created_at=datetime.fromisoformat(row["created_at"]),modified_at=datetime.fromisoformat(row["modified_at"]),factory_key=row["factory_key"])
