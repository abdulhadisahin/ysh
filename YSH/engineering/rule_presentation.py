"""Read frozen rule findings for UI/report presentation, never evaluate a rule."""
import json

from i18n.catalog_text import catalog_text


def _number(value, tr) -> str:
    """A bound or observed value as a person writes it: no trailing zeros, the language's decimal mark ("7,1", not "7.10000")."""
    text = f'{float(value):g}'
    return text.replace('.', ',') if tr('format.decimal_mark') == ',' else text


def _bounds(record) -> tuple:
    """The (low, high) bounds the rule judges the value by: hard limits for a hard limit, the recommended range otherwise."""
    if record['rule_nature'] == 'HARD_LIMIT':
        return record.get('hard_min'), record.get('hard_max')
    return record.get('recommended_min'), record.get('recommended_max')


def _headline(record, low, tr) -> str:
    """One sentence that says what is wrong with the value, in words (the colour is already in the badge)."""
    name = catalog_text(tr, record['name'])
    status = record['status']
    if status == 'SOURCE_REQUIRED':
        return tr('engineering.rule.headline.SOURCE_REQUIRED', name=name)
    value = record.get('observed_value')
    side = 'below' if low is not None and isinstance(value, (int, float)) and value < low else 'above'
    key = f'engineering.rule.headline.{side}.{status}'
    if status not in ('WARNING', 'OUT_OF_RANGE', 'CRITICAL'):
        return tr('engineering.rule.finding', name=name, status=tr('engineering.status.' + status))
    return tr(key, name=name)


def _reference(low, high, unit, tr) -> str:
    """The reference range in one phrase: "1 – 6 m/s", "en çok 7 m/s" or "en az 1 m/s"; empty when the rule has no bounds."""
    if low is not None and high is not None:
        return tr('engineering.reference.between', low=_number(low, tr), high=_number(high, tr), unit=unit)
    if high is not None:
        return tr('engineering.reference.max', high=_number(high, tr), unit=unit)
    if low is not None:
        return tr('engineering.reference.min', low=_number(low, tr), unit=unit)
    return ''


def _source(record, tr) -> str:
    """Authority, document, edition and clause joined by " · ", leaving out empty parts and a part that only repeats the previous one."""
    parts = []
    for name in ('source_authority', 'source_document', 'source_edition', 'source_clause'):
        text = str(catalog_text(tr, record.get(name) or '')).strip()
        if text and (not parts or text != parts[-1]):
            parts.append(text)
    return ' · '.join(parts)


def finding_text(finding, translate):
    tr = translate
    record = json.loads(finding.rule_record_json)
    low, high = _bounds(record)
    if finding.code == 'd243.pipe.velocity_max':
        headline = tr('pipe.warning.d243_velocity_max', limit=_number(finding.upper_bound, tr))
    else:
        headline = _headline(record, low, tr)
    unit = record['unit']
    lines = [headline, tr('engineering.used') + ': ' + _number(record['observed_value'], tr) + ' ' + unit]
    reference = _reference(low, high, unit, tr)
    if reference:
        lines.append(tr('engineering.reference') + ': ' + reference)
    lines.append(tr('engineering.nature.' + record['rule_nature']))
    source = _source(record, tr)
    if source:
        lines.append(tr('engineering.source') + ': ' + source)
    lines.append(tr('engineering.verification.' + record['verification']))
    if record.get('applicability'):
        lines.append(tr('engineering.applicability') + ': ' + tr('engineering.scope.' + record['applicability']))
    if record.get('notes'):
        lines.append(str(catalog_text(tr, record['notes'])))
    from engineering.source_verification import evidence_rows
    lines.extend(label + ': ' + value for label, value in evidence_rows(record.get('source_evidence'), tr))
    return '\n'.join(lines)
