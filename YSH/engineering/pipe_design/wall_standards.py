"""Explicit, scope-limited wall rules. Minimums are never nominal stock sizes."""
from dataclasses import dataclass
import re
from uuid import UUID

from engineering.assumptions import CUNI_STRESS_DEFAULT_MPA
from engineering.pipe_design.validation import _positive

TL_DOCUMENT = 'Türk Loydu Kısım 107, Bölüm 8 (Ocak 2022)'
TL_URL = 'https://www.turkloydu.org/pdf-files/turk-loydu-kurallari/cilt-e/chapter-107-naval-ship-technology-ship-operation-installations-and-auxiliary-systems-2022-JAN.pdf'
ISO_URL = 'https://cdn.standards.iteh.ai/samples/9985/a31e6a223a8f4108810f38151c202552/ISO-4200-1991.pdf'


@dataclass(frozen=True)
class ScopedWallMaterial:
    """Wall-only reference identity; no invented yield strength or roughness."""
    name: str
    designation: str
    standard: str
    source: str
    id: UUID
    yield_strength_mpa: float | None = None


def cuni_wall_material():
    from uuid import NAMESPACE_URL, uuid5
    return ScopedWallMaterial('CuNi10Fe1Mn', 'CW352H',
        TL_DOCUMENT+' / Tablo 8.8', TL_URL,
        uuid5(NAMESPACE_URL,'d243:wall-reference:tl107:2022:CuNi10Fe'))


# Austenitic stainless pipe materials of the library (AISI 316L / 1.4404, AISI 304L / 1.4307, AISI 316 / 1.4401).
# TL Table 8.6 is titled "Minimum wall thicknesses for austenitic stainless steel pipes", so it is not limited to the L grades.
STAINLESS_CODES = frozenset({'316L', 'AISI316L', '14404', '304L', 'AISI304L', '14307', '316', 'AISI316', '14401'})


def material_code(designation):
    return re.sub(r'[^A-Z0-9]', '', designation.upper())


def is_cuni10(designation):
    return material_code(designation) in {'CUNIFE10', 'CUNI10FE', 'CUNI10FE1MN', 'CW352H'}


# The project families that offer CuNi10Fe (fire-water projects do not). The same material carries the same 68 MPa and the same
# EEMUA wall series in each of them.
CUNI_FAMILIES = frozenset({'seawater', 'fuel'})


def auxiliary_cuni_stress(designation, family, stress_mpa=CUNI_STRESS_DEFAULT_MPA):
    """68 MPa (the default) is already the allowable stress (DPO Standard), not a strength to divide by B.

    ``stress_mpa`` is the value of the project's calculation assumptions; only the default is the DPO Standard value, a different one
    is the person's own assumption and is named so in the source and the note.

    The user confirms that this application's seawater family is auxiliary
    seawater, and asked for the same material to be selectable in a fuel
    project: fuel uses the same value. No design temperature is asked, so the
    value is the user's criterion and never presented as a verified TL
    temperature selection.
    """
    if family not in CUNI_FAMILIES or not is_cuni10(designation):
        return None
    default = stress_mpa == CUNI_STRESS_DEFAULT_MPA
    return {'value_mpa': float(stress_mpa), 'mode': 'DIRECT_ALLOWABLE',
            'source': 'DPO Standardı' if default else 'Hesap Kabulleri', 'table': '8.8', 'publication_date': None,
            'verification_date': None, 'url': TL_URL, 'tl_temperature_verified': False,
            # i18n key: the Formula window and the Word report show it translated as the source note.
            'scope': 'pipe.cuni_direct_user' if default else 'pipe.cuni_direct_assumption'}


def minimum_wall(designation, outside_mm):
    """Exact recorded diameter intervals; no interpolation across missing rows."""
    _positive(outside_mm, 'field.pipe_outside_diameter')
    if is_cuni10(designation):
        # TL Chapter 107 (Jan 2022) Table 8.7, copper-alloy column. The project seawater document
        # (Table 5) lists 4 mm for DN250/DN300; the TL text gives 3.0 / 3.5, and the TL text takes
        # precedence (source priority: TL first, project-document values only where TL is silent).
        rows = ((8,10,.8),(12,20,1.),(25,44.5,1.2),(50,76.1,1.5),
                (88.9,108,2.),(133,159,2.5),(193.7,267,3.),
                (273,457.2,3.5),(470,470,3.5),(508,508,4.))
        value = next((v for lo,hi,v in rows if lo <= outside_mm <= hi), None)
        return value, '8.7'
    if material_code(designation) in STAINLESS_CODES:
        rows = ((17.2,1.),(48.3,1.6),(88.9,2.),(168.3,2.3),(219.1,2.6),
                (273,2.9),(406,3.6),(float('inf'),4.))
        return next(v for hi,v in rows if outside_mm <= hi), '8.6'
    return None, None  # Steel needs the installation group in Tables 8.4/8.5.


@dataclass(frozen=True)
class NominalWall:
    """A verified material/OD/service-specific nominal table entry."""
    material: str
    outside_mm: float
    family: str
    thickness_mm: float
    standard: str
    table: str
    publication_date: str = '1991-02'
    url: str = ISO_URL
    status_note: str = ''


EEMUA_URL = 'https://www.kme.com/fileadmin/DOWNLOADCENTER/SPECIAL%20DIVISION/2%20Marine%20Applications/2%20Offshore/OSNA10_Offshore_2017.pdf'
# EEMUA 234/1 (2016) 90-10 Cu-Ni pipe, specified walls. Transcribed from the KME OSNA-10
# offshore catalogue (2017), which cites EEMUA 234 chapter 1; the same values
# appear in an EEMUA 144 supplier listing. The standard itself was not read.
# Catalogue note 4: for 159 mm and larger the wall may be up to 12.5 % below
# the specified value; this is NOT applied here (no thickness tolerance).
# Cross-checked against a second manufacturer table (Wieland Eucaro offshore
# brochure, 06/2015, citing EEMUA 144 Section 1/2): the 16 bar column agrees for
# every size. Sizes above 419 mm come from that brochure only.
# EEMUA 144 sizes have no 168.3 mm pipe: use 159 or 219.1.
# DN, outside diameter, 16 bar wall, 20 bar wall [mm]. The 20 bar column was checked on 29.12.2026 in two supplier tables
# (Cunimet, Shihang) and, for DN250/DN300, in the KME catalogue; they agree on every size.
CUNI10_PIPES = (
    ('DN10', 16., 2., 2.), ('DN15', 20., 2., 2.), ('DN20', 25., 2., 2.), ('DN25', 30., 2.5, 2.5), ('DN32', 38., 2.5, 2.5),
    ('DN40', 44.5, 2.5, 2.5), ('DN50', 57., 2.5, 2.5), ('DN65', 76.1, 2.5, 2.5), ('DN80', 88.9, 2.5, 2.5),
    ('DN100', 108., 3., 3.), ('DN125', 133., 3., 3.), ('DN150', 159., 3., 3.5), ('DN175', 193.7, 3., 3.5),
    ('DN200', 219.1, 4., 4.5), ('DN250', 267., 4.5, 5.5), ('DN300', 323.9, 5.5, 7.), ('DN350', 368., 6.5, 8.),
    ('DN400', 419., 7., 9.), ('DN450', 457.2, 8., 9.5), ('DN500', 508., 8.5, 11.), ('DN600', 610., 10.5, 13.),
    ('DN700', 711., 12., 15.), ('DN800', 813., 13.5, 17.), ('DN900', 914., 15.5, 19.),
)
# DN15, DN125 and DN175 are in supplier tables only, not in the KME / Wieland catalogues.
CUNI10_SUPPLIER_ONLY = frozenset({20., 133., 193.7})


def cuni_pipe(outside_mm, tolerance_mm=0.05):
    """The CuNi10Fe pipe size with this outside diameter, or None (a steel pipe's 273 mm is not a CuNi size)."""
    return next((row for row in CUNI10_PIPES if abs(row[1] - outside_mm) <= tolerance_mm), None)


def nearest_cuni_pipe(outside_mm, nominal=None):
    """The CuNi10Fe size to use in place of a steel outside diameter: the same DN when it is known, else the nearest one."""
    same = next((row for row in CUNI10_PIPES if nominal and row[0] == nominal), None)
    return same or min(CUNI10_PIPES, key=lambda row: abs(row[1] - outside_mm))


def recommend_wall(required_mm, designation, outside_mm, family, records=()):
    _positive(required_mm, 'result.required_wall_thickness')
    minimum, table = minimum_wall(designation, outside_mm)
    eligible = [r for r in records if material_code(r.material)==material_code(designation)
                and r.outside_mm==outside_mm and r.family==family
                and r.thickness_mm > required_mm
                and (minimum is None or r.thickness_mm >= minimum)]
    selected = min(eligible, key=lambda r:r.thickness_mm) if eligible and minimum is not None else None
    return {'minimum_wall_mm': minimum, 'minimum_standard': TL_DOCUMENT if table else None,
            'minimum_table': table, 'nominal_wall_mm': selected.thickness_mm if selected else None,
            'nominal_standard': selected.standard if selected else None,
            'nominal_table': selected.table if selected else None,
            'minimum_publication_date': '2022-01' if table else None,
            'nominal_publication_date': selected.publication_date if selected else None,
            'nominal_note': selected.status_note if selected else None,
            'verification_date': '2026-11-25',
            'minimum_url': TL_URL if table else None,
            'nominal_url': selected.url if selected else None,
            'status': 'MATCH' if selected else 'SOURCE_REQUIRED'}


def verified_nominal_walls(designation, outside_mm, family, design_pressure_bar=None):
    """ISO 4200:1991 Table 1, stainless ranges A/B/C/E/F/G only.

    Explicitly scoped subset of series-1 ODs. Never use this steel table for
    CuNi. Missing dimensions are unresolved, not rounded to another OD.
    Publication: February 1991; verification: 2026-11-25.
    """
    if is_cuni10(designation):
        # The families that offer CuNi (``CUNI_FAMILIES``), matching the CuNi allowable-stress scope.
        pipe = cuni_pipe(outside_mm) if family in CUNI_FAMILIES else None
        if pipe is None:
            return ()
        nominal, outside, wall_16, wall_20 = pipe
        source = 'üretici tabloları' if outside in CUNI10_SUPPLIER_ONLY else 'KME / Wieland kataloğu'
        # The 16 bar wall first; the thicker 20 bar wall serves a minimum (or a pressure) the 16 bar series does not reach.
        pressure = 0. if design_pressure_bar is None else design_pressure_bar
        series = [(16, wall_16)] if pressure <= 16 else []
        if pressure <= 20 and (not series or wall_20 != wall_16):
            series.append((20, wall_20))
        return tuple(NominalWall(designation, outside_mm, family, wall, f'EEMUA 234/1 (2016), {bar} bar ({source})', f'{bar} bar',
                                 publication_date='2016', url=EEMUA_URL, status_note='pipe.nominal_secondary_source')
                     for bar, wall in series)
    if family not in {'fuel','fire','seawater'} or material_code(designation) not in STAINLESS_CODES:
        return ()
    rows = {48.3:(1.6,2.,2.6,3.6,5.),60.3:(1.6,2.,2.3,2.9,4.,5.6),
            76.1:(1.6,2.3,2.6,2.9,5.,7.1),88.9:(2.,2.3,2.9,3.2,5.6,8.),
            114.3:(2.,2.6,2.9,3.6,6.3,8.8),139.7:(2.,2.6,3.2,4.,6.3,10.),
            168.3:(2.,2.6,3.2,4.5,7.1,11.),219.1:(2.,2.6,3.6,6.3,8.,12.5),
            273.:(2.,3.6,4.,6.3,10.,14.2)}
    return tuple(NominalWall(designation,outside_mm,family,t,'ISO 4200:1991','1')
                 for t in rows.get(outside_mm, ()))
