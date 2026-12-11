"""A fitting or valve of the local-loss list: a name and its K coefficient."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class LocalLossComponent:
    """One catalog entry; ``factory_key`` marks a record that has a factory original."""
    name: str
    k_coefficient: float
    description: str = ""
    source: str = "User"
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=_now)
    modified_at: datetime = field(default_factory=_now)
    factory_key: str | None = None
