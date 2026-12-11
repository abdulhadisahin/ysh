"""Factory lists shipped with every copy of the application.

Both lists come from the D243 project calculation documents. The user may change, add and delete
records afterwards; ``factory_key`` ties a stored record to its factory original so the factory values
can be restored. The data lives here, in one place, for the schema step and for the restore action.
"""
from __future__ import annotations

from dataclasses import dataclass

SHIP_SOURCE = "D243 Tablo 5"
LOSS_SOURCE = "D243 Tablo 7–10"


@dataclass(frozen=True, slots=True)
class FactoryShip:
    """One reference ship of the fuel transfer pump comparison table."""
    key: str
    name: str
    fuel_capacity_m3: float
    pump_capacity_m3h: float
    design_pressure_bar: float

    @property
    def description(self) -> str:
        """Table note kept with the record (decimal comma, as the project documents write it)."""
        return f"Sistem dizayn basıncı {self.design_pressure_bar:g}".replace(".", ",") + " bar."


@dataclass(frozen=True, slots=True)
class FactoryLossComponent:
    """One local-loss component (fitting or valve) with its K coefficient."""
    key: str
    name: str
    k_coefficient: float
    description: str = ""


# Tablo 5 without its first row: TF-2000 HSHM is the ship being designed, not a reference. The regression
# of the project document (y = 0,0582x + 5,9436; R² = 0,7743) is exactly the fit of the ten ships below.
FACTORY_SHIPS: tuple[FactoryShip, ...] = (
    FactoryShip("g_class_frigate", "G Sınıfı Fırkateyn", 716.5, 45.0, 3.5),
    FactoryShip("barbaros_class_frigate", "Barbaros Sınıfı Fırkateyn", 422.4, 29.5, 2.5),
    FactoryShip("ada_class_corvette", "Ada Sınıfı Korvet", 222.15, 20.0, 2.5),
    FactoryShip("i_class_frigate", "İ Sınıfı Fırkateyn", 331.86, 35.0, 2.5),
    FactoryShip("tcg_alemdar", "TCG Alemdar", 376.47, 32.0, 14.0),
    FactoryShip("tcg_akin", "TCG Akın", 256.47, 25.0, 14.0),
    FactoryShip("logistic_support_ship", "Lojistik Destek Gemisi", 282.35, 10.0, 4.0),
    FactoryShip("tveg", "TVEG", 233.8, 20.0, 2.5),
    FactoryShip("tcg_kilic", "TCG Kılıç", 89.42, 6.6, 1.5),
    FactoryShip("a_class_minelayer", "A Sınıfı Mayın Gemisi", 44.5, 9.6, 3.1),
)

FACTORY_LOSS_COMPONENTS: tuple[FactoryLossComponent, ...] = (
    FactoryLossComponent("butterfly_valve", "Kelebek Valf", 2.15),
    FactoryLossComponent("elbow_90", "90° Dirsek (r = 2D)", 0.50),
    FactoryLossComponent("elbow_45", "45° Dirsek", 0.27),
    FactoryLossComponent("tee", "T Bağlantı", 0.70),
)
