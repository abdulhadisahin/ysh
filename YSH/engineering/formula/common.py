"""Small adapters for values already supplied by result models."""
from engineering.formula.models import FormulaStep, FormulaVariable, SelectionReason
from engineering.manual_values import MANUAL_SOURCE_NOTE, ManualApplied
from engineering.provenance import EngineeringValue, OverridePolicy, SourceReference, SourceType


def reason_for(source: SourceReference) -> SelectionReason:
    """Map only known origins; other explicit configurations remain configured."""
    return SelectionReason.__members__.get(source.source_type.value, SelectionReason.CONFIGURED)


def variable(symbol: str, value: float, unit: str = "", *,
             source: SourceReference | None = None,
             reason: SelectionReason | None = None,
             key: str | None = None) -> FormulaVariable:
    """Wrap a raw number without conversion or computation."""
    return FormulaVariable(symbol=symbol, value=value, unit=unit,
                           terminology_key=key or f"engineering.{symbol}",
                           source=source, reason=reason)


def used(symbol: str, value: float, unit: str = "", *,
         source: SourceReference | None = None, key: str | None = None) -> EngineeringValue:
    """Reuse Phase 2 for directly configured values, without inventing defaults."""
    return EngineeringValue(used_value=value, unit=unit, symbol=symbol,
                            terminology_key=key or f"engineering.{symbol}",
                            source=source or SourceReference(source_type=SourceType.USER_INPUT),
                            override_policy=OverridePolicy.USER_INPUT)


def step(step_id: str, symbol: str, value: float, unit: str, formula: str,
         variables: tuple[FormulaVariable, ...], order: int, **kwargs: object) -> FormulaStep:
    """Create an explanation whose substitution binds symbols to supplied values."""
    return FormulaStep(step_id=step_id, title_key=f"engineering.{symbol}",
                       formula_text=formula, variables=variables,
                       result_value=value, result_unit=unit, result_symbol=symbol,
                       display_order=order, **kwargs)


def manual_used(applied: ManualApplied) -> EngineeringValue:
    """A hand-entered step value: the calculated value is the recommendation, the entry is the override."""
    source = SourceReference(source_type=SourceType.USER_INPUT, notes=MANUAL_SOURCE_NOTE)
    if applied.calculated is None or applied.calculated == applied.value:
        # Nothing to compare with (or identical): shown as the user's own value, with the reason in the report.
        return EngineeringValue(used_value=applied.value, unit=applied.unit, symbol=applied.symbol, source=source,
                                override_policy=OverridePolicy.USER_INPUT, selection_reason=applied.reason)
    return EngineeringValue(used_value=applied.value, unit=applied.unit, symbol=applied.symbol, source=source,
                            override_policy=OverridePolicy.SUGGESTED, recommended_value=applied.calculated,
                            override_reason=applied.reason)


def manual_for(result: object, *keys: str) -> tuple[EngineeringValue, ...]:
    """The hand-entered values of a result that belong to one step, ready for that step's used values."""
    applied = getattr(result, "metadata", {}).get("manual", ())
    return tuple(manual_used(item) for item in applied if item.key in keys)
