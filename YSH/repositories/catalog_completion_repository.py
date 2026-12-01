"""Typed access to scoped catalog additions, independent of legacy properties."""
from repositories._v2_base import _Repository
from engineering.catalog_completion import FluidCatalogProfile, OperatingFluidProperty, MechanicalGrade, MechanicalGradeProperty

class CompletionRepository(_Repository):
    """Base for the scoped catalogue-completion tables."""
    def get_all(self):
        """Return every record of the table."""
        return self._list()

class FluidCatalogProfileRepository(CompletionRepository):
    """Per-fluid catalogue profile records."""
    _table='fluid_catalog_profiles'; _model=FluidCatalogProfile; _key='fluid_id'

class OperatingFluidPropertyRepository(CompletionRepository):
    """Published density and viscosity points at operating conditions."""
    _table='operating_fluid_properties'; _model=OperatingFluidProperty

class MechanicalGradeRepository(CompletionRepository):
    """Mechanical material grades."""
    _table='mechanical_grades'; _model=MechanicalGrade

class MechanicalGradePropertyRepository(CompletionRepository):
    """Thickness-dependent strength values of mechanical grades."""
    _table='mechanical_grade_properties'; _model=MechanicalGradeProperty
