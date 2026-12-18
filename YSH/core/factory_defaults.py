"""Factory lists shipped with every copy of the application.

Both lists come from the D243 project calculation documents. The user may change, add and delete
records afterwards; ``factory_key`` ties a stored record to its factory original so the factory values
can be restored. The data lives here, in one place, for the schema step and for the restore action.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import NAMESPACE_URL, uuid5

SHIP_SOURCE = "D243 Tablo 5"
SHIP_LIST_SOURCE = "D243 gemi listesi"
LOSS_SOURCE = "D243 Tablo 7–10"


@dataclass(frozen=True, slots=True)
class FactoryShip:
    """One reference ship of the fuel transfer pump comparison table."""
    key: str
    name: str
    fuel_capacity_m3: float
    pump_capacity_m3h: float
    design_pressure_bar: float | None = None
    source: str = SHIP_SOURCE

    @property
    def description(self) -> str:
        """Table note kept with the record (decimal comma, as the project documents write it); empty when not known."""
        if self.design_pressure_bar is None:
            return ""
        return f"Sistem dizayn basıncı {self.design_pressure_bar:g}".replace(".", ",") + " bar."


@dataclass(frozen=True, slots=True)
class FactoryLossComponent:
    """One local-loss component (fitting or valve) with its K coefficient."""
    key: str
    name: str
    k_coefficient: float
    description: str = ""


# Tablo 5 without its first row: TF-2000 HSHM is the ship being designed, not a reference. TVEG of that table is
# the same ship as TCG UFUK below (233,8 m³ / 20 m³/h) and left the list; it is counted once.
TABLE_5_SHIPS: tuple[FactoryShip, ...] = (
    FactoryShip("g_class_frigate", "G Sınıfı Fırkateyn", 716.5, 45.0, 3.5),
    FactoryShip("barbaros_class_frigate", "Barbaros Sınıfı Fırkateyn", 422.4, 29.5, 2.5),
    FactoryShip("ada_class_corvette", "Ada Sınıfı Korvet", 222.15, 20.0, 2.5),
    FactoryShip("i_class_frigate", "İ Sınıfı Fırkateyn", 331.86, 35.0, 2.5),
    FactoryShip("tcg_alemdar", "TCG Alemdar", 376.47, 32.0, 14.0),
    FactoryShip("tcg_akin", "TCG Akın", 256.47, 25.0, 14.0),
    FactoryShip("logistic_support_ship", "Lojistik Destek Gemisi", 282.35, 10.0, 4.0),
    FactoryShip("tcg_kilic", "TCG Kılıç", 89.42, 6.6, 1.5),
    FactoryShip("a_class_minelayer", "A Sınıfı Mayın Gemisi", 44.5, 9.6, 3.1),
)

# Ships added to the empirical list on 18.12.2026 (library step 22), written as the user typed them. The system
# design pressure of these ships is not known, so their note stays empty.
LISTED_SHIPS: tuple[FactoryShip, ...] = tuple(
    FactoryShip(key, name, fuel, pump, None, SHIP_LIST_SOURCE) for key, name, fuel, pump in (
        ("tepe_class_hshm", "TEPE SINIFI HSHM", 1144.0, 110.0),
        ("tcg_ufuk", "TCG UFUK", 233.8, 20.0),
        ("tcg_akar", "TCG AKAR", 12000.0, 500.0),
        ("tcg_ybkg", "TCG YB.K.G.", 11300.0, 500.0),
        ("tcg_derya", "TCG DERYA", 12050.0, 400.0),
        ("tcg_uae", "TCG Ü.A.E.", 4800.0, 300.0),
        ("tcg_yzbgd", "TCG YZB. G.D.", 4800.0, 300.0),
        ("tcg_albhb", "TCG ALB.H.B.", 2000.0, 150.0),
        ("tcg_yzbit", "TCG YZB.İ.T.", 2000.0, 150.0),
    ))

FACTORY_SHIPS: tuple[FactoryShip, ...] = TABLE_5_SHIPS + LISTED_SHIPS

# A factory ship that left the list. A library that still holds it unchanged drops it (library step 22); an edited one stays
# as the user's own record.
RETIRED_FACTORY_SHIPS: tuple[FactoryShip, ...] = (FactoryShip("tveg", "TVEG", 233.8, 20.0, 2.5),)

FACTORY_LOSS_COMPONENTS: tuple[FactoryLossComponent, ...] = (
    FactoryLossComponent("butterfly_valve", "Kelebek Valf", 2.15),
    FactoryLossComponent("elbow_90", "90° Dirsek (r = 2D)", 0.50),
    FactoryLossComponent("elbow_45", "45° Dirsek", 0.27),
    FactoryLossComponent("tee", "T Bağlantı", 0.70),
)

# AISI 316 (EN 1.4401) pipe material, added by library step 19. The record is defined once so that a new library
# (seeded on first use) and an upgraded one (step 19) hold the very same material.
AISI_316_ID = uuid5(NAMESPACE_URL, "d243:material:AISI316")
AISI_316_NAME = "AISI 316"
AISI_316_YIELD_MPA = 205.0
AISI_316_ROUGHNESS_MM = 0.015  # same stainless value as AISI 304L and AISI 316L
AISI_316_SOURCE = "EN 10216-5 / EN 10217-7 (1.4401)"
AISI_316_DESCRIPTION = (
    "X5CrNiMo17-12-2 (1.4401), UNS S31600: minimum Rp0,2 205 MPa at 20 °C in EN 10216-5 and EN 10217-7 "
    "(solution annealed). Not a low-carbon grade (C up to 0,07 %); 1.4404 (AISI 316L) is the low-carbon version. "
    "ASTM A249 TP316 lists 205 MPa as well; use the value of the standard the pipe is bought to.")
