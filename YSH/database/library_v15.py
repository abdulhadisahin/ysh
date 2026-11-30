"""Data-only upgrade: 304L strength 180 MPa (EN 10216-5) and ASME DN125 outside diameter 141.3 mm."""
import sqlite3

from database.asme_b36_19_pipe_size_seed import SCH10S_CODE, SCH5S_CODE

SS304L_YIELD_MPA = 180.0
SS304L_SOURCE = "EN 10216-5 / EN 10217-7 (1.4307)"
SS304L_DESCRIPTION = ("X2CrNi18-9 (1.4307): minimum Rp0,2 180 MPa at 20 \u00b0C in EN 10216-5 and EN 10217-7 "
                      "(solution annealed). ASTM A312 TP304L lists 170 MPa; use the value of the standard the pipe is bought to.")
ASME_DN125_OD_MM = 141.3


def create_v15_schema(connection: sqlite3.Connection) -> None:
    """Set the untouched factory 304L to 180 MPa and move ASME DN125 to OD 141.3 mm (factory rows only)."""
    # Untouched factory row only: a user-edited 304L keeps its own value.
    connection.execute(
        "UPDATE materials SET yield_strength_mpa=?, source=?, "
        "description=CASE WHEN description='' THEN ? ELSE description END "
        "WHERE name='AISI 304L' COLLATE NOCASE AND is_system=1 AND yield_strength_mpa=190",
        (SS304L_YIELD_MPA, SS304L_SOURCE, SS304L_DESCRIPTION))
    for code in (SCH10S_CODE, SCH5S_CODE):
        connection.execute(
            "UPDATE pipe_sizes SET inside_diameter_mm=ROUND(?-2*wall_thickness_mm,6), outside_diameter_mm=? "
            "WHERE nominal_diameter='DN125' AND is_system=1 AND outside_diameter_mm=139.7 AND standard_id="
            "(SELECT id FROM pipe_standards WHERE code=? COLLATE NOCASE)",
            (ASME_DN125_OD_MM, ASME_DN125_OD_MM, code))
