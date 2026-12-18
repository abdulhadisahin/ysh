"""Project-family scoping for the engineering library (presentation only; no data changes)."""
from __future__ import annotations

FLUID_GROUPS = {'fuel': frozenset({'DIESEL_FUEL', 'AVIATION_FUEL'}),
                'fire': frozenset({'FRESH_WATER'}), 'seawater': frozenset({'SEA_WATER'})}
# Pipe materials/roughness, pipe standards, engineering rules, constants and sources stay
# visible for every family; only family-specific groups differ.
FAMILY_GROUPS = {
    'fuel': ('materials', 'fluids', 'pipes', 'engineering_rules', 'constants', 'pumps', 'sources', 'settings'),
    'seawater': ('materials', 'fluids', 'pipes', 'engineering_rules', 'constants', 'corrosion', 'sources', 'settings'),
    'fire': ('fire', 'materials', 'fluids', 'pipes', 'engineering_rules', 'constants', 'sources', 'settings'),
}
FLUID_CATEGORIES = frozenset({'fluids', 'fluid_properties', 'fluid_specifications'})


def scoped(family: str | None) -> bool:
    """True when the project family has its own library scope."""
    return family in FAMILY_GROUPS


def category_visible(family: str | None, category) -> bool:
    """True when the category belongs to the family's groups."""
    return not scoped(family) or category.group in FAMILY_GROUPS[family]


def visible_categories(family: str | None, categories) -> tuple:
    """Return the categories visible to the family."""
    return tuple(c for c in categories if category_visible(family, c))


def allowed_fluid_ids(family: str | None, specifications) -> frozenset | None:
    """Fluids whose every recorded group belongs to the family (same rule as project fluids)."""
    if not scoped(family):
        return None
    allowed = FLUID_GROUPS[family]
    groups: dict = {}
    for spec in specifications:
        groups.setdefault(spec.fluid_id, set()).add(spec.fluid_group)
    return frozenset(i for i, g in groups.items() if g and g <= allowed)


def row_visible(family: str | None, category: str, row, fluid_ids) -> bool:
    """True when a row belongs to the family (fluid groups and rule scope)."""
    if not scoped(family):
        return True
    if category in FLUID_CATEGORIES and fluid_ids is not None:
        identity = row.id if category == 'fluids' else getattr(row, 'fluid_id', None)
        return identity in fluid_ids
    if category == 'engineering_rules':
        group = getattr(row, 'fluid_group', '') or ''
        return getattr(row, 'system_family', '') in ('', family) and (not group or group in FLUID_GROUPS[family])
    return True


def material_relevant(family: str | None, *texts) -> bool:
    """Which pipe materials a project family is offered (presentation only; nothing is deleted).

    Seawater projects, and a call without a family, see every material. Fire (fresh water) projects see all but
    Cu-Ni. Fuel projects see carbon steel, stainless steel and Cu-Ni 90/10 (CuNi10Fe), and any material that is not
    recognised; Cu-Ni 70/30 is not offered to them.
    """
    if family == 'seawater' or not scoped(family):
        return True
    from engineering.pipe_design.wall_standards import CUNI_FAMILIES, material_code
    from engineering.pipe_material_family import CUNI_9010, FUEL_FAMILIES, family_of
    code = material_code(' '.join(str(t or '') for t in texts))
    kind = family_of(*texts)
    if 'CUNI' in code or 'CUPRONICKEL' in code:
        return family in CUNI_FAMILIES and kind is CUNI_9010

    return kind is None or family == 'fire' or kind.key in FUEL_FAMILIES


# Rule profiles and applicability scopes that make sense for each project family (selection filter only).
PROFILE_FAMILIES = {'D243': ('fuel', 'seawater', 'fire'), 'EVERLLENCE': ('fuel', 'seawater'), 'TL_FFS': ('fire',),
                    'TL_LT500': ('seawater',), 'CUNI_REFERENCE': ('seawater',), 'WARTSILA': ('seawater',)}
SCOPE_FAMILIES = {'TL_FFS': ('fire',), 'TL_LT500': ('seawater',)}


def profile_relevant(family, name) -> bool:
    """True when the rule profile applies to the family."""
    key = str(name or '').upper().replace('ENG_', '', 1)
    return not scoped(family) or key not in PROFILE_FAMILIES or family in PROFILE_FAMILIES[key]


def scope_relevant(family, scope) -> bool:
    """True when the applicability scope applies to the family."""
    return not scoped(family) or scope not in SCOPE_FAMILIES or family in SCOPE_FAMILIES[scope]


def scope_choices(family, current='') -> tuple[str, ...]:
    """Applicability scopes the user can pick for the family; the current value is always kept.

    Fuel projects have none, so their settings dialog shows no scope selector.
    """
    return tuple(code for code in SCOPE_FAMILIES if code == current or scope_relevant(family, code))
