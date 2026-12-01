"""Typed adapters for additive engineering catalogs; existing CRUD codec is reused."""
from repositories._v2_base import _Repository
from engineering.catalog import FluidSpecification,MaterialSurface,EngineeringRule

class CatalogRepository(_Repository):
    """Base for the additive engineering catalogue tables."""
    def get_all(self,*,active_only=False):
        """Return every record, or only the active ones."""
        return self._list('is_active=1' if active_only else '1=1')

class FluidSpecificationRepository(CatalogRepository):
    """Fluid specification limits and property records."""
    _table='fluid_specifications';_model=FluidSpecification
    def get_by_fluid(self,fluid_id):
        """Return the specification records of one fluid."""
        return self._list('fluid_id=?',(str(fluid_id),))

class MaterialSurfaceRepository(CatalogRepository):
    """Material surface conditions with their roughness."""
    _table='material_surfaces';_model=MaterialSurface

class EngineeringRuleRepository(CatalogRepository):
    """Engineering rules (limits and recommended ranges)."""
    _table='engineering_rules';_model=EngineeringRule
