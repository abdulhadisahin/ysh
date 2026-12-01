from database.library_database import LibraryDatabase
from engineering.catalog_seeds import fluid_seeds, rule_seeds

REMOVED = {"RMA_20", "RME_180", "RMG_380", "RMK_500"}


def test_seeds_no_longer_contain_removed_grades():
    assert not {r.code.rsplit("_", 1)[0] for r in fluid_seeds()} & REMOVED
    assert not {r.fluid_group for r in fluid_seeds()} & {"HEAVY_FUEL"}
    assert not [r for r in rule_seeds() if "HEAVY_FUEL" in r.code]


def test_fresh_library_has_no_residual_fuel_grades_or_heavy_fuel_rules(tmp_path):
    db = LibraryDatabase(tmp_path / "library.db")
    db.initialize()
    with db.connection() as c:
        codes = {r[0] for r in c.execute("SELECT code FROM fluids")}
        rules = [r[0] for r in c.execute("SELECT code FROM engineering_rules WHERE code LIKE '%HEAVY_FUEL%'")]
    assert not codes & REMOVED and not rules
