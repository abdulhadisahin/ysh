"""One-line material labels: never repeat a name, and show well-known equivalent designations."""
from i18n.material_label import ALIASES, _code, _repeats, _shown, material_label  # noqa: F401  (material_label is re-exported)


def legacy_material_label(name, designation):
    """The label earlier versions showed (stored English text, name repeated).

    A page saves the label of the chosen material; a project saved then still has to find its material.
    """
    name = str(name or '').strip()
    designation = str(designation or '').strip()
    if not designation or _code(designation) == _code(name):
        designation = ALIASES.get(_code(name), '')
    return f'{name} ({designation})' if designation else name


def saved_material_label(saved, labels, legacy):
    """The label to show for a saved one: unchanged when it still exists, else the same material under today's label.

    ``labels`` maps today's labels to material ids, ``legacy`` maps the labels of earlier versions to the same ids.
    """
    if saved in labels or saved not in legacy:
        return saved
    return next((label for label, identifier in labels.items() if identifier == legacy[saved]), saved)


def material_choice_label(record, translate=None):
    """Full name for a material list: ``P235TR2, TS EN 10216-1`` (just the name when one repeats the other)."""
    name, designation = _shown(translate, getattr(record, 'name', ''), getattr(record, 'designation', ''))
    if not name or _code(name) == _code(designation) or _repeats(name, designation):
        return designation or name
    return f'{name}, {designation}'
