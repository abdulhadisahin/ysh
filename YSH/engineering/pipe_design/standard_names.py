"""Readable names for stored pipe standard codes; the library keeps the raw codes."""

STANDARD_NAMES = {
    'EN_10220': 'EN 10220 / ISO 4200',
    'ASME_B36_19_SCH10S': 'ASME B36.19M SCH 10S',
    'ASME_B36_19_SCH5S': 'ASME B36.19M SCH 5S',
}


def standard_name(code):
    """Return the display name of a standard code; unknown codes lose only their underscores."""
    if not code:
        return code
    return STANDARD_NAMES.get(str(code)) or str(code).replace('_', ' ')
