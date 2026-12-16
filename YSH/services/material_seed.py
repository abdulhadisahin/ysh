"""Factory steel descriptions and the P235TR2 and AISI 316 records used to seed the material library."""
from uuid import NAMESPACE_URL, uuid5

from core.factory_defaults import (AISI_316_DESCRIPTION, AISI_316_ID, AISI_316_NAME, AISI_316_ROUGHNESS_MM,
                                   AISI_316_SOURCE, AISI_316_YIELD_MPA)
from core.material import Material

P235TR2_DESCRIPTION = (
    'EN 10216-1:2013, material number 1.0255, seamless non-alloy steel tube, delivery condition TR2. '
    'Yield 235 MPa is ReH minimum for wall thickness up to 16 mm (Table 5); it is 225 MPa for 16-40 mm and '
    '215 MPa for 40-60 mm, so use a lower value for thicker walls. Roughness 0.045 mm is the commercial steel value. '
    'TS EN 10216-1 national adoption not verified.')

# name -> (description, source)
STEEL_DESCRIPTIONS = {
    'ST37': ('DIN 1629 St 37.0 seamless tube (replaced by EN 10216-1 P235TR2); minimum yield 235 MPa. For thicker walls use a lower value: '
             'S235JR (St 37-2) is 225 MPa for 16-40 mm and 215 MPa above 40 mm. Roughness 0.045 mm is the commercial steel value.',
             'DIN 1629 / EN 10025-2 (secondary sources)'),
    'ST52': ('DIN 1629 St 52.0 seamless tube (replaced by EN 10216-3 P355N); minimum yield 355 MPa. For thicker walls use a lower value: '
             'St 52-3 / S355J2 is 345 MPa for 16-40 mm and 335 MPa for 40-63 mm. Roughness 0.045 mm is the commercial steel value.',
             'DIN 1629 / DIN 17100 (secondary sources)'),
    'AISI 316L': ('X2CrNiMo17-12-2 (1.4404): minimum Rp0,2 190 MPa at 20 °C in EN 10216-5 and EN 10217-7 '
                  '(solution annealed). ASTM A312 TP316L lists 170 MPa; use the value of the standard the pipe is bought to.',
                  'EN 10216-5 / EN 10217-7 (1.4404)'),
    'AISI 304L': ('X2CrNi18-9 (1.4307): minimum Rp0,2 180 MPa at 20 °C in EN 10216-5 and EN 10217-7 '
                  '(solution annealed). ASTM A312 TP304L lists 170 MPa; use the value of the standard the pipe is bought to.',
                  'EN 10216-5 / EN 10217-7 (1.4307)'),
}


def p235tr2_material() -> Material:
    """The factory P235TR2 (EN 10216-1) pipe material with a fixed identity."""
    return Material(name='P235TR2', designation='TS EN 10216-1', standard='EN 10216-1:2013 (TS EN 10216-1)',
                    yield_strength_mpa=235.0, roughness_mm=0.045, description=P235TR2_DESCRIPTION,
                    source='EN 10216-1:2013 Table 5', is_system=True, id=uuid5(NAMESPACE_URL, 'd243:material:P235TR2'))


def aisi316_material() -> Material:
    """The factory AISI 316 (EN 1.4401) pipe material with a fixed identity (see library step 19)."""
    return Material(name=AISI_316_NAME, designation=AISI_316_NAME, yield_strength_mpa=AISI_316_YIELD_MPA,
                    roughness_mm=AISI_316_ROUGHNESS_MM, description=AISI_316_DESCRIPTION, source=AISI_316_SOURCE,
                    is_system=True, id=AISI_316_ID)

