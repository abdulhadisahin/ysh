"""Factory hydraulic reference materials: one example of each kind of pipe that is not a steel (library step 21).

Core module, so the database layer and the material service share one definition without importing each other.
"""
from uuid import NAMESPACE_URL, uuid5

from core.material import Material


HYDRAULIC_SOURCE = 'Hydraulic Institute Data Tool, Table 3.A.1 (updated 2024-07-19)'
_HYDRAULIC_NOTE = (' Hydraulic reference material: it gives the roughness and the kind of pipe for the project, and no strength value is stored, '
                   'so it is not offered in Pipe Design (wall thickness). Confirm the roughness for the actual pipe.')
# key, name, designation, roughness mm, description
_HYDRAULIC_MATERIALS = (
    ('GALVANIZED', 'Galvanized Steel', 'Galvanized Steel (hot-dip)', 0.15,
     'Hot-dip galvanized carbon steel pipe. Roughness 0.15 mm: the HI table gives galvanized iron 0.152 mm.'),
    ('COPPER', 'Copper', 'Cu-DHP (CW024A)', 0.0015,
     'Drawn copper tube (Cu-DHP, CW024A). Roughness 0.0015 mm: the HI table value for brass or copper tubing.'),
    ('ALUMINIUM_BRASS', 'Aluminium Brass', 'CuZn20Al2As (CW702R)', 0.0015,
     'Aluminium brass tube (CuZn20Al2As, CW702R). Roughness 0.0015 mm: the HI table has no aluminium brass row; its brass or copper tubing value is used.'),
    ('GRE', 'GRE', 'GRE (glass-reinforced epoxy)', 0.005,
     'Glass-reinforced epoxy (GRP/GRE) pipe. Roughness 0.005 mm: the HI table value for fiberglass.'),
    ('HDPE', 'HDPE', 'PE100 (HDPE)', 0.00152,
     'PE100 polyethylene pipe. Roughness 0.00152 mm: the HI table has no polyethylene row; its drawn tubing (glass, brass, plastic) value is used.'),
    ('PVC', 'PVC', 'PVC-U', 0.00152,
     'Unplasticised PVC pipe. Roughness 0.00152 mm: the HI table has no PVC row; its drawn tubing (glass, brass, plastic) value is used.'),
    ('CAST_IRON', 'Cast Iron', 'Cast Iron (asphalt dipped)', 0.122,
     'Cast iron pipe, asphalt dipped. Roughness 0.122 mm: the HI table value for asphalt-dipped cast iron (uncoated cast iron is 0.26 mm).'),
)


def hydraulic_reference_materials() -> tuple[Material, ...]:
    """One factory example of each other kind of pipe, with fixed identities (see library step 21)."""
    return tuple(Material(name=name, designation=designation, yield_strength_mpa=None, roughness_mm=roughness,
                          description=description + _HYDRAULIC_NOTE, source=HYDRAULIC_SOURCE, is_system=True,
                          id=uuid5(NAMESPACE_URL, 'd243:material:hydraulic:' + key))
                 for key, name, designation, roughness, description in _HYDRAULIC_MATERIALS)


HYDRAULIC_MATERIAL_IDS = frozenset(material.id for material in hydraulic_reference_materials())
