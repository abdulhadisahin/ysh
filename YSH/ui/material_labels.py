"""One-line material labels: never repeat a name, and show well-known equivalent designations."""
import re

from i18n.catalog_text import catalog_text

# Equivalent designations shown only when the record itself does not already carry one.
ALIASES = {'AISI316': '1.4401', 'AISI316L': '1.4404', 'AISI304L': '1.4307', 'CUNI10FE1MN': 'CW352H'}


def _code(text):
    return re.sub(r'[^A-Z0-9]', '', str(text or '').upper())


def _shown(translate, name, designation):
    """Both parts as the screen shows them (Turkish for factory records, unknown text untouched)."""
    return str(catalog_text(translate, str(name or '').strip())), str(catalog_text(translate, str(designation or '').strip()))


def _repeats(name, designation):
    """The designation already starts with the name: ``Cast Iron`` + ``Cast Iron (asphalt dipped)``."""
    return bool(name) and designation.casefold().startswith(name.casefold())


def material_label(name, designation, translate=None):
    name, designation = _shown(translate, name, designation)
    if not designation or _code(designation) == _code(name):
        designation = ALIASES.get(_code(name), '')
    elif _repeats(name, designation):
        return designation
    return f'{name} ({designation})' if designation else name


def material_choice_label(record, translate=None):
    """Full name for a material list: ``P235TR2, TS EN 10216-1`` (just the name when one repeats the other)."""
    name, designation = _shown(translate, getattr(record, 'name', ''), getattr(record, 'designation', ''))
    if not name or _code(name) == _code(designation) or _repeats(name, designation):
        return designation or name
    return f'{name}, {designation}'
