from database.asme_b36_19_pipe_size_seed import iter_sch10s_pipe_sizes, iter_sch5s_pipe_sizes
from engineering.formula.pipe import _standard_label
from services.material_seed import STEEL_DESCRIPTIONS


def test_asme_dn125_is_141_3():
    for it in (iter_sch10s_pipe_sizes, iter_sch5s_pipe_sizes):
        row = next(r for r in it() if r[0] == "DN125")
        assert row[1] == 141.3 and row[3] == round(141.3 - 2 * row[2], 6)


def test_fresh_library_has_asme_dn125_141_3(tmp_path):
    from database.library_database import LibraryDatabase
    db = LibraryDatabase(tmp_path / "library.db")
    db.initialize()
    with db.connection() as c:
        rows = c.execute("SELECT s.outside_diameter_mm, s.inside_diameter_mm FROM pipe_sizes s JOIN pipe_standards p "
                         "ON p.id = s.standard_id WHERE s.nominal_diameter='DN125' AND p.code LIKE 'ASME_B36_19_SCH%'").fetchall()
    assert len(rows) == 2 and all(r[0] == 141.3 for r in rows)


def test_stainless_steel_sources_state_the_standard():
    assert "EN 10216-5" in STEEL_DESCRIPTIONS["AISI 304L"][1] and "180 MPa" in STEEL_DESCRIPTIONS["AISI 304L"][0]
    assert "EN 10216-5" in STEEL_DESCRIPTIONS["AISI 316L"][1] and "190 MPa" in STEEL_DESCRIPTIONS["AISI 316L"][0]


def test_standard_label_readable():
    assert _standard_label("ASME_B36_19_SCH10S") == "ASME B36.19M SCH 10S"
