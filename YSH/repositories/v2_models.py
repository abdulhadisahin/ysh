"""Small immutable records for V2 tables; no database or UI dependencies."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from engineering.provenance import SourceReference, VerificationStatus


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, slots=True, kw_only=True)
class SourceRecord:
    """A stored source reference."""
    reference: SourceReference
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=_now)
    modified_at: datetime = field(default_factory=_now)


@dataclass(frozen=True, slots=True, kw_only=True)
class RuleSet:
    """A rule set (organisation, revision and verification status)."""
    code: str
    name: str
    organization: str | None = None
    revision: str | None = None
    effective_date: date | None = None
    verification_status: VerificationStatus | None = None
    source_id: UUID | None = None
    is_active: bool = True
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=_now)
    modified_at: datetime = field(default_factory=_now)


@dataclass(frozen=True, slots=True, kw_only=True)
class System:
    """A system such as fuel or fire."""
    code: str
    name_tr: str
    name_en: str | None = None
    is_factory: bool = False
    is_active: bool = True
    id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True, slots=True, kw_only=True)
class Circuit:
    """A circuit of a system."""
    system_id: UUID
    code: str
    name_tr: str
    name_en: str | None = None
    is_factory: bool = False
    is_active: bool = True
    id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True, slots=True, kw_only=True)
class Fluid:
    """A fluid with its Turkish and English names."""
    code: str
    name_tr: str
    name_en: str | None = None
    is_factory: bool = False
    is_active: bool = True
    id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True, slots=True, kw_only=True)
class FluidProperty:
    """A fluid property value with unit, source and verification status."""
    fluid_id: UUID
    property_name: str
    value: float
    unit: str
    reference_temperature_c: float | None = None
    source_id: UUID | None = None
    verification_status: VerificationStatus | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=_now)
    modified_at: datetime = field(default_factory=_now)


@dataclass(frozen=True, slots=True, kw_only=True)
class MaterialProperty:
    """A material property value with unit, source, rule set and verification status."""
    material_id: UUID
    property_name: str
    value: float
    unit: str
    reference_temperature_c: float | None = None
    source_id: UUID | None = None
    rule_set_id: UUID | None = None
    verification_status: VerificationStatus | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=_now)
    modified_at: datetime = field(default_factory=_now)


@dataclass(frozen=True, slots=True, kw_only=True)
class PipeStandardMetadata:
    """Metadata of a pipe standard."""
    standard_id: UUID
    standard_family: str | None = None
    source_id: UUID | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class PipeSizeMetadata:
    """Metadata of a pipe size."""
    pipe_size_id: UUID
    nps: str | None = None
    schedule: str | None = None
    manufacturing_tolerance: float | None = None
    tolerance_unit: str | None = None
    source_id: UUID | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class EngineeringConstantMetadata:
    """Metadata of an engineering constant."""
    constant_id: UUID
    source_id: UUID | None = None
    rule_set_id: UUID | None = None
    system_id: UUID | None = None
    circuit_id: UUID | None = None
    selection_reason: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrosionSourceLink:
    """Source link of a corrosion-allowance circuit."""
    corrosion_circuit_id: UUID
    source_id: UUID | None = None
    rule_set_id: UUID | None = None
    circuit_id: UUID | None = None
