"""Validation and coordination of the local-loss component list."""
from __future__ import annotations

import math
from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID

from core.factory_defaults import FACTORY_LOSS_COMPONENTS
from core.local_loss_component import LocalLossComponent
from engineering.validation import ValidationError, ValidationIssue
from repositories.local_loss_component_repository import LocalLossComponentRepository


class LocalLossComponentService:
    """Lists, validates, saves and restores the local-loss components."""

    def __init__(self, repository: LocalLossComponentRepository) -> None:
        self._repository = repository

    def get_all(self) -> tuple[LocalLossComponent, ...]:
        """Return every component, ordered by name."""
        return self._repository.get_all()

    def create(self, name: str, k_coefficient: float, description: str = "") -> LocalLossComponent:
        """Validate and store a component of the user."""
        item = LocalLossComponent(name.strip(), k_coefficient, description.strip())
        self._validate(item)
        return self._repository.create(item)

    def update(self, item: LocalLossComponent, name: str, k_coefficient: float, description: str = "") -> LocalLossComponent:
        """Validate and store the edited values of a component; a factory component keeps its factory identity."""
        edited = replace(item, name=name.strip(), k_coefficient=k_coefficient, description=description.strip(),
                         modified_at=datetime.now(timezone.utc))
        self._validate(edited)
        return self._repository.update(edited)

    def delete(self, item_id: UUID) -> None:
        """Delete a component; a factory component can be restored."""
        self._repository.delete(item_id)

    def restore_factory(self) -> int:
        """Restore the factory components (edited ones return to their values, deleted ones come back)."""
        return self._repository.restore_factory(FACTORY_LOSS_COMPONENTS)

    def _validate(self, item: LocalLossComponent) -> None:
        if not item.name:
            raise ValidationError(ValidationIssue("required", "field.component"))
        if self._repository.name_exists(item.name, item.id):
            raise ValidationError(ValidationIssue("duplicate_component"))
        value = item.k_coefficient
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValidationError(ValidationIssue("valid_number", "field.local_loss_k"))
        if value < 0:
            raise ValidationError(ValidationIssue("zero_or_greater", "field.local_loss_k"))
