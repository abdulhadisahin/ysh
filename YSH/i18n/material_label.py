"""The one-line name of a material, shared by the screens and the Word report."""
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
    """The designation already holds the name: ``Cast Iron`` + ``Cast Iron (asphalt dipped)``, ``HDPE`` + ``PE100 (HDPE)``."""
    return bool(name) and name.casefold() in designation.casefold()


def material_label(name, designation, translate=None):
    name, designation = _shown(translate, name, designation)
    if not designation or _code(designation) == _code(name):
        designation = ALIASES.get(_code(name), '')
    elif _repeats(name, designation):
        return designation
    return f'{name} ({designation})' if designation else name
