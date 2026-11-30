import sqlite3
from database.library_v15 import create_v15_schema
from database.asme_b36_19_pipe_size_seed import iter_sch10s_pipe_sizes, iter_sch5s_pipe_sizes
from engineering.formula.pipe import _standard_label


def test_asme_dn125_is_141_3():
    for it in (iter_sch10s_pipe_sizes, iter_sch5s_pipe_sizes):
        row = next(r for r in it() if r[0] == "DN125")
        assert row[1] == 141.3 and row[3] == round(141.3 - 2 * row[2], 6)


def test_v15_updates_untouched_rows_only():
    c = sqlite3.connect(":memory:")
    c.executescript("""CREATE TABLE materials(name,is_system,yield_strength_mpa,source,description);
    CREATE TABLE pipe_standards(id,code);
    CREATE TABLE pipe_sizes(standard_id,nominal_diameter,outside_diameter_mm,wall_thickness_mm,inside_diameter_mm,is_system);
    INSERT INTO materials VALUES('AISI 304L',1,190,'x',''),('Other',1,190,'x','');
    INSERT INTO pipe_standards VALUES('a','ASME_B36_19_SCH10S');
    INSERT INTO pipe_sizes VALUES('a','DN125',139.7,3.404,132.892,1),('a','DN150',168.3,3.404,161.492,1);""")
    create_v15_schema(c)
    assert c.execute("SELECT yield_strength_mpa,source FROM materials WHERE name='AISI 304L'").fetchone()[0] == 180
    assert c.execute("SELECT yield_strength_mpa FROM materials WHERE name='Other'").fetchone()[0] == 190
    assert c.execute("SELECT outside_diameter_mm,inside_diameter_mm FROM pipe_sizes WHERE nominal_diameter='DN125'").fetchone() == (141.3, 134.492)


def test_standard_label_readable():
    assert _standard_label("ASME_B36_19_SCH10S") == "ASME B36.19M SCH 10S"
