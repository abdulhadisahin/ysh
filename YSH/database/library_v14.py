"""Data-only upgrade: 316L strength 190 MPa (EN 10216-5 / EN 10217-7) and clearer pipe-standard names."""
import sqlite3

from database.asme_b36_19_pipe_size_seed import SCH10S_CODE, SCH10S_NAME, SCH5S_CODE, SCH5S_NAME
from database.en_10220_pipe_size_seed import EN_10220_STANDARD, EN_10220_STANDARD_CODE

SS316L_YIELD_MPA = 190.0
SS316L_SOURCE = "EN 10216-5 / EN 10217-7 (1.4404)"
SS316L_DESCRIPTION = ("X2CrNiMo17-12-2 (1.4404): minimum Rp0,2 190 MPa at 20 °C in EN 10216-5 and EN 10217-7 "
                      "(solution annealed). ASTM A312 TP316L lists 170 MPa; use the value of the standard the pipe is bought to.")

_RENAMES = ((EN_10220_STANDARD_CODE, "EN 10220", EN_10220_STANDARD),
            (SCH10S_CODE, "ASME B36.19 SCH 10S", SCH10S_NAME),
            (SCH5S_CODE, "ASME B36.19 SCH 5S", SCH5S_NAME))


def create_v14_schema(connection: sqlite3.Connection) -> None:
    """Set the untouched factory 316L to 190 MPa and rename the three factory pipe standards."""
    # Untouched factory row only: a user-edited 316L keeps its own value.
    connection.execute(
        "UPDATE materials SET yield_strength_mpa=?, source=?, "
        "description=CASE WHEN description='' THEN ? ELSE description END "
        "WHERE name='AISI 316L' COLLATE NOCASE AND is_system=1 AND yield_strength_mpa=195",
        (SS316L_YIELD_MPA, SS316L_SOURCE, SS316L_DESCRIPTION))
    for code, old, new in _RENAMES:
        connection.execute("UPDATE pipe_standards SET display_name=? WHERE code=? COLLATE NOCASE AND display_name=?",
                           (new, code, old))
