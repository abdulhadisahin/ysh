import sqlite3

from database.library_v16 import create_v16_schema
from engineering.catalog_seeds import fluid_seeds, rule_seeds

REMOVED = {"RMA_20", "RME_180", "RMG_380", "RMK_500"}


def test_seeds_no_longer_contain_removed_grades():
    assert not {r.code.rsplit("_", 1)[0] for r in fluid_seeds()} & REMOVED
    assert not {r.fluid_group for r in fluid_seeds()} & {"HEAVY_FUEL"}
    assert not [r for r in rule_seeds() if "HEAVY_FUEL" in r.code]


def test_v16_removes_factory_rows_only():
    c = sqlite3.connect(":memory:")
    c.executescript("""
    CREATE TABLE fluids(id TEXT, code TEXT COLLATE NOCASE, is_factory INTEGER);
    CREATE TABLE fluid_specifications(code TEXT, fluid_id TEXT);
    CREATE TABLE fluid_aliases(alias TEXT, fluid_id TEXT);
    CREATE TABLE engineering_rules(code TEXT, is_factory INTEGER);
    INSERT INTO fluids VALUES('1','RMG_380',1),('2','DMA',1),('3','RMK_500',0);
    INSERT INTO fluid_specifications VALUES('RMG_380_DENSITY','1'),('DMA_DENSITY','2'),('USER','3');
    INSERT INTO fluid_aliases VALUES('rmg','1');
    INSERT INTO engineering_rules VALUES('EVERLLENCE_HEAVY_FUEL_SUCTION',1),('EVERLLENCE_HEAVY_FUEL_X',0),('D243_FUEL_MAX',1);
    """)
    create_v16_schema(c)
    assert [r[0] for r in c.execute("SELECT code FROM fluids ORDER BY code")] == ["DMA", "RMK_500"]
    assert [r[0] for r in c.execute("SELECT code FROM fluid_specifications ORDER BY code")] == ["DMA_DENSITY", "USER"]
    assert c.execute("SELECT count(*) FROM fluid_aliases").fetchone()[0] == 0
    assert [r[0] for r in c.execute("SELECT code FROM engineering_rules ORDER BY code")] == ["D243_FUEL_MAX", "EVERLLENCE_HEAVY_FUEL_X"]
    create_v16_schema(c)  # idempotent
