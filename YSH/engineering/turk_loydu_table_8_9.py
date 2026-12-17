"""Türk Loydu Askeri Gemi Kuralları (Ocak 2022), Cilt E, Kısım 107, Bölüm 8, Tablo 8.9 (s. 8-18).

"Coefficients A, B for determining the allowable stress σperm". Madde 2.3.1 (s. 8-17): the allowable stress is
the lowest of the values that follow from the specified minimum tensile strength (÷ A) and the minimum yield
stress or 0,2 % proof stress (÷ B), for design temperatures up to 350 °C. Pipe classes I, II and III are
assigned by Table 8.1 (s. 8-5). The six rows were read from TL's published copy of the rules and match this
table cell for cell. D243 uses only B (σ = Rp0,2 / B); A is shown for information.
"""

from __future__ import annotations

from dataclasses import dataclass

TABLE_8_9_SOURCE = "Türk Loydu Askeri Gemi Kuralları, Ocak 2022, Cilt E, Kısım 107, Bölüm 8, Tablo 8.9 (s. 8-18)"


@dataclass(frozen=True, slots=True)
class Table89Row:
    material: str
    class_i_a: str
    class_i_b: str
    class_ii_iii_a: str
    class_ii_iii_b: str


TABLE_8_9_ROWS = (
    Table89Row("Alaşımsız ve alaşımlı karbon çeliği", "2,7", "1,6", "2,7", "1,8"),
    Table89Row("Haddelenmiş ve dövme paslanmaz çelik", "2,4", "1,6", "2,4", "1,8"),
    Table89Row("Çelik, akma mukavemeti > 400 N/mm²", "3,0", "1,7", "3,0", "1,8"),
    Table89Row("Kır dökme demir", "-", "-", "11,0", "-"),
    Table89Row("Nodüler dökme demir", "-", "-", "5,0", "3,0"),
    Table89Row("Çelik döküm", "3,2", "-", "4,0", "-"),
)

TABLE_8_9_FOOTNOTE = "Akma mukavemeti > 400 N/mm² çelik için ölçüt, 20°C'deki asgari akma mukavemeti veya %0,2 uzama sınırıdır."

STAINLESS_ROW = 1
CARBON_STEEL_ROW = 0
HIGH_STRENGTH_ROW = 2
HIGH_STRENGTH_ABOVE_MPA = 400.0
# Families the table does not cover (it lists steels and cast irons only); anything else it cannot place is "undetermined".
NOT_COVERED_FAMILIES = frozenset({"CUNI_9010", "CUNI_7030", "COPPER", "ALUMINIUM_BRASS", "GRE", "HDPE", "PVC"})

ROW = "row"
NOT_COVERED = "not_covered"
UNDETERMINED = "undetermined"


@dataclass(frozen=True, slots=True)
class Table89View:
    """Which row of the table the project's material belongs to and which B cell equals the B in use."""

    status: str  # ROW | NOT_COVERED | UNDETERMINED
    row: int | None = None
    b_cells: tuple[bool, bool] = (False, False)  # (class I B, class II/III B) equals the B in use
    b_outside_table: bool = False  # a row was found but the B in use is none of its B values


def cell_value(cell: str) -> float | None:
    """The number in a table cell ("1,8" -> 1.8); None for a dash."""
    text = cell.strip().replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def view_for(family_key: str | None, yield_mpa: float | None, safety_factor: float | None) -> Table89View:
    """Place the material (by its pipe-material family) in the table and mark the B cell equal to ``safety_factor``."""
    if family_key == "STAINLESS":
        row = STAINLESS_ROW
    elif family_key == "CARBON_STEEL":
        row = HIGH_STRENGTH_ROW if yield_mpa is not None and yield_mpa > HIGH_STRENGTH_ABOVE_MPA else CARBON_STEEL_ROW
    elif family_key in NOT_COVERED_FAMILIES:
        return Table89View(NOT_COVERED)
    else:
        return Table89View(UNDETERMINED)
    chosen = TABLE_8_9_ROWS[row]
    cells = tuple(
        safety_factor is not None and (value := cell_value(text)) is not None and abs(value - safety_factor) < 1e-9
        for text in (chosen.class_i_b, chosen.class_ii_iii_b)
    )
    return Table89View(ROW, row, cells, b_outside_table=safety_factor is not None and not any(cells))  # type: ignore[arg-type]
