"""Which kind of pipe a library material is (a metal, a plastic or cast iron).

The project asks for ONE pipe material, a library material such as AISI 304L, ST37 or CuNi10Fe1Mn. What
depends on the kind of pipe is derived from that choice, so nothing is asked twice:

* the roughness record of the Hydraulic Institute table (``surface_code``), and
* the material name the seawater velocity rules are written for (``rule_material``).

A material that is not recognised has no family. Nothing is guessed then: no roughness record is linked
(the roughness is typed on the calculation page) and no material-specific velocity rule applies.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from engineering.pipe_design.wall_standards import STAINLESS_CODES, is_cuni10, material_code


@dataclass(frozen=True, slots=True)
class MaterialFamily:
    """One kind of pipe metal and what the application links to it."""
    key: str
    surface_code: str | None   # ``MaterialSurface.code`` of the roughness record (None: the catalog has none)
    rule_material: str | None  # ``EngineeringRule.material`` the velocity rules are written for (None: no such rule)


STAINLESS = MaterialFamily('STAINLESS', 'STAINLESS_NEW', None)
CARBON_STEEL = MaterialFamily('CARBON_STEEL', 'CARBON_NEW', None)
CUNI_9010 = MaterialFamily('CUNI_9010', 'CUNI_9010_NEW', 'Cu-Ni 90/10')
CUNI_7030 = MaterialFamily('CUNI_7030', 'CUNI_7030_NEW', 'Cu-Ni 70/30')
GALVANIZED = MaterialFamily('GALVANIZED', 'GALVANIZED_NEW', 'Galvanized Steel')
COPPER = MaterialFamily('COPPER', 'COPPER_DRAWN', 'Copper')
ALUMINIUM_BRASS = MaterialFamily('ALUMINIUM_BRASS', 'ALUMINIUM_BRASS_DRAWN', 'Aluminium Brass')
GRE = MaterialFamily('GRE', 'GRE_NEW', None)
HDPE = MaterialFamily('HDPE', 'HDPE_NEW', None)
PVC = MaterialFamily('PVC', 'PVC_NEW', None)
CAST_IRON = MaterialFamily('CAST_IRON', 'CAST_IRON_NEW', None)

FAMILIES = (STAINLESS, CARBON_STEEL, CUNI_9010, CUNI_7030, GALVANIZED, COPPER, ALUMINIUM_BRASS, GRE, HDPE, PVC, CAST_IRON)
# The families offered to a fuel project (the others stay out of its lists; presentation only, see services/library_scope).
FUEL_FAMILIES = frozenset({'STAINLESS', 'CARBON_STEEL'})

# Lower-case letters and digits only, so 'AISI 304L', 'aisi-304l' and 'Galvanizli' compare the same way.
_STAINLESS = re.compile(r'^(aisi|ss|uns)?(30\d|31\d|32\d|34\d)[lh]?$|^14[345]\d\d$|^s(30|31|32|34)\d{3}$|^x\d+crni')
_CARBON = re.compile(r'^st\d{2,3}$|^p\d{3}[a-z0-9]*$|^s\d{3}[a-z][a-z0-9]*$|^(a106|a53|api5l)|^(ts)?en1021[67][12]$|^en10255$|^din2448$')
_CUNI_9010 = {'c70600', 'cuni9010'}
_CUNI_7030 = re.compile(r'^cuni30|^cuni7030$|^cw354h$|^c71500$')
_COPPER = {'copper', 'bakir', 'cudhp', 'cuetp', 'cw024a', 'cw004a', 'c12200'}
_ALUMINIUM_BRASS = re.compile(r'albrass|aluminiumbrass|aluminyumpirinc|^cuzn20al2$|^cw702r$|^c68700$')
# 'gre' must not start another word (grey cast iron); GRE/GRP/FRP stand alone or spell out glass-reinforced.
_GRE = re.compile(r'^(gre|grp|frp)(?![a-z])|glassreinforced|fib(er|re)glass|camelyaf')
_HDPE = re.compile(r'hdpe|polyethylene|polietilen|^pe(63|80|100)(?!\d)')
_PVC = re.compile(r'pvc')
_CAST_IRON = re.compile(r'castiron|dokme|dokum|ductile|^engj[ls]')


def _plain(text) -> str:
    """Lower-case letters and digits; Turkish letters lose their marks (ç→c, ş→s, İ/ı→i)."""
    decomposed = unicodedata.normalize('NFKD', str(text or '').replace('ı', 'i').replace('İ', 'I'))
    return re.sub(r'[^a-z0-9]', '', decomposed.casefold())


def family_of(*texts) -> MaterialFamily | None:
    """The family of a library material, from its name and designation; None when it is not recognised."""
    given = [str(t) for t in texts if t and str(t).strip()]
    plain = [_plain(t) for t in given]
    if any(material_code(t) in STAINLESS_CODES or _STAINLESS.search(p) or 'stainless' in p or 'paslanmaz' in p or 'inox' in p
           for t, p in zip(given, plain)):
        return STAINLESS
    if any(is_cuni10(t) or p in _CUNI_9010 or p.startswith('cuni9010') for t, p in zip(given, plain)):
        return CUNI_9010
    if any(_CUNI_7030.search(p) for p in plain):
        return CUNI_7030
    if any('galvan' in p for p in plain):
        return GALVANIZED
    if any(p in _COPPER for p in plain):
        return COPPER
    if any(_ALUMINIUM_BRASS.search(p) for p in plain):
        return ALUMINIUM_BRASS
    if any(_GRE.search(p) for p in plain):
        return GRE
    if any(_HDPE.search(p) for p in plain):
        return HDPE
    if any(_PVC.search(p) for p in plain):
        return PVC
    if any(_CAST_IRON.search(p) for p in plain):
        return CAST_IRON
    if any(_CARBON.search(p) or 'carbonsteel' in p or 'karboncelik' in p for p in plain):
        return CARBON_STEEL
    return None
