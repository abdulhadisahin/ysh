"""Immutable presentation model and snapshot-only adapter for engineering reports."""
from __future__ import annotations

from dataclasses import asdict, dataclass, fields, replace
from datetime import datetime
import json
from typing import TypeAlias

from engineering.formula.models import FormulaStep, ordered_steps
from engineering.manual_values import MANUAL_SOURCE_NOTE, STEPS as MANUAL_STEPS
from engineering.precision import format_scientific
from engineering.provenance import SourceReference
from engineering.snapshots.model_text import model_version_text
from engineering.snapshots.models import CalculationSnapshot
from engineering.snapshots.serialization import decode
from engineering.pipe_design.standard_names import standard_name
from engineering.pipe_design.wall_selection import MANUAL, WALL_NOTES
from reporting.transfer_graph import TransferGraph, frozen_transfer_graph
from engineering.validation import ValidationIssue
from i18n.validation import render_validation_issue
from i18n.translator import Translator
from i18n.messages_tr import MESSAGES as _MESSAGE_KEYS  # TR/EN key sets are identical
from i18n.catalog_text import fluid_display_name
from i18n.material_label import material_label

# Frozen rule nodes whose status says a rule is missing or lacks a verified source.
RULE_STATUSES = ('SOURCE_REQUIRED', 'RULE_NOT_CONFIGURED', 'BLOCKED_APPLICABILITY')
RULE_ITEMS = ('manufacturing_tolerance', 'minimum_wall', 'allowable_stress', 'wall_standard')
# Statuses listed as one row per rule item (a found standard wall is listed too).
RULE_ROW_STATUSES = RULE_STATUSES + ('MATCH',)

Scalar: TypeAlias = str | float | int | bool
_TR = Translator('tr').translate
MODULES = {'pipe_design': 'Boru Tasarımı', 'transfer_pump': 'Yakıt Transfer Tulumbası',
           'discharge_head_loss': 'Tulumba Basma Yük Kaybı',
           'suction_npsh': 'Tulumba Emme Yük Kaybı ve ENPY',
           'fire_foam_system': _TR('fire.history.foam'),
           'fire_hazen_williams': _TR('fire.history.hw')}


@dataclass(frozen=True, slots=True)
class ReportField:
    """Unrounded frozen scalar and its human-readable presentation identity."""
    label: str
    symbol: str
    value: Scalar
    unit: str = ''
    source: str = ''


@dataclass(frozen=True, slots=True)
class ReportManualValue:
    """A step value the user entered by hand, with the calculated value it replaced."""
    label: str
    symbol: str
    calculated: Scalar | None
    used: Scalar
    unit: str


@dataclass(frozen=True, slots=True)
class ReportAssumption:
    """A calculation assumption of the project that differs from the default, with the default it replaced (shown as text)."""
    label: str
    value: str
    unit: str
    default: str


@dataclass(frozen=True, slots=True)
class ReportSource:
    """Available frozen provenance fields, with no inferred verification."""
    rows: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class ReportWarning:
    severity: str
    message: str
    context: str = ''


@dataclass(frozen=True, slots=True)
class EngineeringReport:
    """Complete deterministic renderer input, independent of current application state."""
    snapshot_id: str
    module: str
    stage: str
    created_at: datetime
    identification: tuple[ReportField, ...]
    inputs: tuple[ReportField, ...]
    selections: tuple[ReportField, ...]
    formulas: tuple[FormulaStep, ...]
    results: tuple[ReportField, ...]
    warnings: tuple[str, ...]
    sources: tuple[ReportSource, ...]
    metadata: tuple[ReportField, ...]
    language: str = 'tr'
    module_code: str = ''
    project_name: str | None = None
    system_family: str | None = None
    revision: str | None = None
    primary_result: ReportField | None = None
    warning_items: tuple[ReportWarning, ...] = ()
    engineering_basis_json: str | None = None
    transfer_graph: TransferGraph | None = None
    transfer_details: tuple[ReportField, ...] = ()
    manual_values: tuple[ReportManualValue, ...] = ()
    assumptions: tuple[ReportAssumption, ...] = ()
    pipe_material: str = ''

    def to_json(self) -> str:
        """Serialize without display rounding or mutable references."""
        return json.dumps(asdict(self), ensure_ascii=False, sort_keys=True, separators=(',', ':'), default=lambda value: value.isoformat() if hasattr(value, 'isoformat') else str(value), allow_nan=False)


def source_rows(source: SourceReference, language: str = 'tr') -> tuple[tuple[str, str], ...]:
    """Translate source labels while retaining its established PDF audit detail."""
    tr = Translator(language).translate
    from engineering.source_verification import source_label_key
    rows = []
    for field in fields(source):
        value = getattr(source, field.name)
        if value is None or value == '':
            continue
        if field.name == 'source_type':
            key = source_label_key(source)
            value = tr(key) if key == 'sourceaudit.dpo' else value.value + ' · ' + tr(key)
        elif field.name == 'verification_status':
            value = value.value + ' · ' + tr('formula2.verification_status.' + value.value)
        elif field.name == 'notes' and value in _MESSAGE_KEYS:
            value = tr(value)  # a note stored as an i18n key
        rows.append((tr('formula2.source.' + field.name), str(value)))
    return tuple(rows)


OPERATOR_SIGNS = {'<=': '≤', '>=': '≥'}


def frozen_material(snapshot: CalculationSnapshot) -> dict | None:
    """The library material this calculation used (its Rp0,2 or its roughness); None when those values were typed by hand."""
    return _find_frozen(snapshot.evidence['facts'], lambda key, value: key in ('used_material', 'material') and isinstance(value, dict)
                        and (value.get('name') or value.get('designation')))


def material_name(material: dict, tr=None) -> str:
    """The name the screens show. Calculations saved before 30.12.2026 hold only the designation."""
    return material_label(material.get('name') or material.get('designation'), material.get('designation'), tr)


def adapt_snapshot(snapshot: CalculationSnapshot, language: str = 'tr') -> EngineeringReport:
    """Transform frozen evidence only; this function has no service/repository dependencies."""
    tr = Translator(language).translate
    steps = ordered_steps(snapshot.formula_steps)
    inputs: list[ReportField] = []
    selections: list[ReportField] = []
    warnings: list[str] = []
    sources: list[ReportSource] = []
    manual_values: list[ReportManualValue] = []
    manual_labels = {symbol: field_key for symbol, _unit, field_key, _zero in MANUAL_STEPS.values()}
    identification = [ReportField('Tarih / saat', '', snapshot.created_at.isoformat()),
                      ReportField('Snapshot kimliği', '', str(snapshot.snapshot_id)),
                      ReportField('Hesap türü', '', {'selection': 'Boru seçimi', 'hydraulics': 'Hidrolik', 'diameter': 'Çap', 'wall': 'Et kalınlığı'}.get(snapshot.stage, snapshot.stage.upper()))]
    if snapshot.project_id:
        identification.append(ReportField('Proje kimliği', '', str(snapshot.project_id)))
    for label, reference in zip(('Sistem', 'Devre', 'Akışkan'),
                                (snapshot.context.system, snapshot.context.circuit, snapshot.context.fluid)):
        if reference:
            identification.append(ReportField(label, '', (reference.name_en or reference.name_tr) if language == 'en' else fluid_display_name(getattr(reference,'code',None), reference.name_tr)))
    material = frozen_material(snapshot)
    if material:
        inputs.append(ReportField(tr('report.pipe_material'), '', material_name(material, tr), '',
                                  str(material.get('standard') or material.get('source') or '')))
    for step in steps:
        for variable in step.variables:  # reference ships are printed once, as a table in their step
            row = ReportField((variable.context + ' · ' if variable.context else '') + tr(variable.terminology_key), variable.symbol, variable.value, variable.unit)
            if row not in inputs:
                inputs.append(row)
            if variable.source_selection_id:
                selections.append(ReportField('Bağlı boru seçimi', variable.symbol,
                    f'{variable.source_selection_id} · Revizyon {variable.source_revision}'))
        for value in step.used_values:
            if value.source.notes == MANUAL_SOURCE_NOTE:  # printed in its own table, not as selection rows
                entry = ReportManualValue(tr(manual_labels.get(value.symbol or '', 'manual.chip.manual')), value.symbol or '',
                    value.recommended_value, value.used_value, value.unit)
                if entry not in manual_values:
                    manual_values.append(entry)
                continue
            selections.append(ReportField('Kaynak / doğrulama', value.symbol or '',
                ' · '.join(text for label, text in source_rows(value.source, language))))
            selections.append(ReportField(tr(value.terminology_key) if value.terminology_key else value.symbol or 'Kullanılan değer',
                                          value.symbol or '', value.used_value, value.unit))
            if value.recommended_value is not None:
                selections.append(ReportField('Önerilen değer', value.symbol or '', value.recommended_value, value.unit))
            if value.selection_reason:
                selections.append(ReportField('Seçim gerekçesi', value.symbol or '', value.selection_reason))
        if step.selection_reason:
            basis = ReportField('Seçim dayanağı', '', tr('formula2.reason.' + step.selection_reason.value))
            if basis not in selections:  # several steps can share one basis; print it once
                selections.append(basis)
        if step.check:
            warning = step.result_symbol + ': ' + tr('formula2.check.' + step.check.status.value)
            if step.check.reason_key:
                warning += ' · ' + tr(step.check.reason_key)
            if step.check.actual_value is not None and step.check.reference_value is not None:
                warning += f' ({format_number(step.check.actual_value)} {OPERATOR_SIGNS.get(step.check.operator, step.check.operator) or ""} {format_number(step.check.reference_value)})'
            warnings.append(warning)
        references = list(step.sources) + [v.source for v in step.variables + step.reference_variables if v.source]
        references += [v.source for v in step.used_values]
        if step.check and step.check.source:
            references.append(step.check.source)
        for reference in references:
            source = ReportSource(source_rows(reference, language))
            if source not in sources:
                sources.append(source)
    # Only explicitly labelled frozen facts are exported. No generic JSON/field-name dump.
    labels = {'bend_allowance_enabled': ('Bükme durumu', ''), 'bend_radius_mm': ('Bükme yarıçapı', 'mm'),
              'nominal_diameter': ('Anma çapı', ''), 'schedule': ('Schedule', ''),
              'standard_code': ('Boru standardı', ''), 'selected_standard_code': ('Boru standardı', ''),
              'outside_diameter_mm': ('Boru dış çapı', 'mm'), 'wall_thickness_mm': ('Tavsiye edilen et kalınlığı', 'mm'),
              'wall_choice_mode': ('Et kalınlığı seçimi', ''), 'wall_choice_note': ('Seçim notu', ''),
              'mode': ('Boru girdi modu', ''), 'kept_current': ('Mevcut değerler korundu', ''),
              'source_selection_id': ('Kaynak boru seçimi UUID', ''), 'source_revision': ('Kaynak boru revizyonu', ''),
              'observed_revision': ('Gözlenen revizyon', ''), 'selection_id': ('Boru seçimi UUID', ''),
              'revision': ('Boru seçimi revizyonu', ''), 'status': ('Hesap durumu', ''),
              'upstream_status': ('Kaynak boru uygunluk durumu', ''), 'material_id': ('Malzeme kimliği', '')}
    tl_minimum = tl_minimum_wall(snapshot)
    rule_nodes: set[int] = set()
    hidden_rows = [0]  # >0 while visiting a library candidate that a later wall choice replaced
    def visit(node: object) -> None:
        if isinstance(node, dict):
            if {'name', 'quantity', 'k_coefficient'} <= node.keys():
                selections.append(ReportField(tr('report.local_element')+': ' + node['name'], 'K', node['k_coefficient']))
                selections.append(ReportField(tr('report.local_quantity')+': ' + node['name'], '', node['quantity']))
            if 'source_type' in node:
                try:
                    source = ReportSource(source_rows(decode(SourceReference, node), language))
                    if source not in sources:
                        sources.append(source)
                except (ValueError, TypeError, KeyError):
                    pass
            if 'code' in node and 'field_key' in node and 'params' in node:
                warnings.append(render_validation_issue(ValidationIssue(**node), Translator(language)))
            if 'message_key' in node:
                key = node['message_key']
                try:
                    text = tr(key, **node.get('context', {}))
                except (KeyError, ValueError):
                    text = str(key)
                warnings.append(text)
            for key, value in node.items():
                if key in RULE_ITEMS and isinstance(value, dict) and value.get('status') in RULE_ROW_STATUSES and not hidden_rows[0]:
                    rule_nodes.add(id(value))
                    shown = value['status']
                    if key == 'minimum_wall' and tl_minimum:
                        # The wall page applies the TL table minimum; never report it as an unconfigured rule.
                        number = format_number(tl_minimum[0])
                        shown = tr('pipe.minimum_basis', table=tl_minimum[1], value=number.replace(',', '.') if language == 'en' else number)
                    elif key == 'wall_standard' and shown == 'MATCH' and _unlisted_manual_wall(node):
                        continue  # the user's own wall is not the table wall; the selection note says so
                    row = ReportField(tr('report.rule.item.' + key), '', shown)
                    if row not in selections:
                        selections.append(row)
                if key in labels and isinstance(value, (str, int, float, bool)) and not hidden_rows[0]:
                    label, unit = labels[key]
                    if key == 'wall_thickness_mm' and _is_manual_wall(node):
                        label = 'Manuel et kalınlığı'
                    if key in ('revision', 'source_revision', 'observed_revision') and isinstance(value, (int, float)):
                        value = str(int(value))
                    elif key in ('standard_code', 'selected_standard_code'):
                        value = standard_name(value)
                    elif key == 'nominal_diameter' and isinstance(value, str) and value.startswith('OD '):
                        try:
                            number = f'{float(value[3:].replace(",", ".")):g}'
                            value = 'OD ' + (number if language == 'en' else number.replace('.', ','))
                        except ValueError:
                            pass
                    if key == 'bend_allowance_enabled':
                        value = tr('report.bend_on') if value else tr('report.bend_off')
                    elif key == 'wall_choice_mode':
                        value = tr('wall.choice.tag_recommended' if value == 'RECOMMENDED' else 'wall.choice.mode_manual')
                    elif key == 'wall_choice_note':
                        value = tr(str(value))
                    elif key == 'mode':
                        if value in ('VOLUME', 'MASS'):
                            label = 'Kapasite giriş türü'
                        elif value not in ('MANUAL', 'LINKED'):
                            label = 'Hesap modu'
                        value = {'MANUAL': tr('source.state.manual'), 'LINKED': tr('source.state.linked')}.get(value, value)
                    if key == 'status' and (id(node) in rule_nodes or str(value) in RULE_STATUSES and any(
                            isinstance(item, dict) and item.get('status') in RULE_ROW_STATUSES and name in RULE_ITEMS
                            for name, item in node.items())):
                        continue  # rules are listed one by one, naming the item
                    if key == 'status' and str(value) in RULE_STATUSES:
                        label = 'Kural kontrol durumu'
                    row = ReportField(label, '', value, unit)
                    if row not in selections:
                        selections.append(row)
                replaced = key == 'candidate' and isinstance(node.get('selected_pipe'), dict)
                hidden_rows[0] += replaced
                visit(value)
                hidden_rows[0] -= replaced
        elif isinstance(node, list):
            for item in node:
                visit(item)
    is_fire = snapshot.module_code.value in ('fire_foam_system','fire_hazen_williams')
    if not is_fire:
        visit(snapshot.evidence['facts'])
    visit(snapshot.evidence.get('findings', []))
    for source in snapshot.evidence.get('finding_sources', []):
        sources.append(ReportSource(tuple((label, str(source[key])) for key, label in
            (('title', 'Doküman'), ('note', 'Notlar')) if source.get(key))))
    results = tuple(ReportField(tr(step.title_key), step.result_symbol, step.result_value, step.result_unit) for step in steps)
    report = EngineeringReport(str(snapshot.snapshot_id), tr({'pipe_design':'page.pipe.tab', 'transfer_pump':'page.transfer.tab', 'discharge_head_loss':'page.discharge.tab', 'suction_npsh':'page.suction.tab', 'fire_foam_system':'fire.history.foam', 'fire_hazen_williams':'fire.history.hw'}[snapshot.module_code.value]), snapshot.stage,
        snapshot.created_at, tuple(identification), tuple(inputs), tuple(dict.fromkeys(selections)), steps, results,
        tuple(dict.fromkeys(warnings)), tuple(sources),
        (ReportField('Snapshot şeması', '', snapshot.schema_version),
         ReportField('Hesap modeli', '', model_version_text(tr, snapshot.model_version)),
         ReportField('Bağlam revizyonu', '', snapshot.context.revision)))
    if is_fire:
        from reporting.fire import enrich_fire_report
        report = enrich_fire_report(snapshot, report, language)
    from reporting.presentation import finalize_report
    final=finalize_report(snapshot, report, language)
    return replace(final,transfer_graph=frozen_transfer_graph(snapshot),transfer_details=frozen_transfer_details(snapshot,language),
                   manual_values=tuple(manual_values),assumptions=frozen_assumptions(snapshot,language),
                   pipe_material=material_name(material, tr) if material else '')


def _find_frozen(node: object, accepts) -> object | None:
    """The first dict value stored under a key that ``accepts(key, value)``, searched through the frozen facts."""
    if isinstance(node, dict):
        for key, value in node.items():
            if accepts(key, value):
                return value
        for value in node.values():
            result = _find_frozen(value, accepts)
            if result is not None:
                return result
    elif isinstance(node, (list, tuple)):
        for value in node:
            result = _find_frozen(value, accepts)
            if result is not None:
                return result
    return None


def frozen_assumptions(snapshot: CalculationSnapshot, language: str) -> tuple[ReportAssumption, ...]:
    """The calculation assumptions the calculation was made with that differ from the defaults; nothing for a default set.

    g and the head-loss method belong to Basma and Emme, the wanted ENPY margin to Emme only, and the CuNi10Fe allowable stress to
    the wall calculation of Boru Tasarımı (its rule records that the value came from the assumptions).
    """
    if snapshot.module_code.value in ('fire_foam_system', 'fire_hazen_williams'):
        return ()
    from engineering.assumptions import CUNI_STRESS_DEFAULT_MPA, DEFAULT_ASSUMPTIONS, CalculationAssumptions
    from engineering.validation import ValidationError
    facts = snapshot.evidence.get('facts')
    tr = Translator(language).translate
    def decimal(number: float) -> str:
        """The number as typed: 68 not 68.0, comma in Turkish; every digit kept (repr), so 9.80665 is not rounded."""
        text = repr(float(number))
        text = text[:-2] if text.endswith('.0') else text
        return text.replace('.', ',') if language == 'tr' else text
    rows: list[ReportAssumption] = []
    payload = _find_frozen(facts, lambda key, value: key == 'assumptions' and isinstance(value, dict) and 'loss_method' in value)
    if payload is not None:
        try:
            used = CalculationAssumptions.from_payload(payload)
        except ValidationError:
            used = DEFAULT_ASSUMPTIONS
        if used.gravity_m_s2 != DEFAULT_ASSUMPTIONS.gravity_m_s2:
            rows.append(ReportAssumption(tr('assumption.gravity'), decimal(used.gravity_m_s2), 'm/s²', decimal(DEFAULT_ASSUMPTIONS.gravity_m_s2)))
        if used.loss_method != DEFAULT_ASSUMPTIONS.loss_method:
            rows.append(ReportAssumption(tr('assumption.loss_method'), tr('assumptions.method.' + used.loss_method.lower()), '',
                                         tr('assumptions.method.' + DEFAULT_ASSUMPTIONS.loss_method.lower())))
        if snapshot.module_code.value == 'suction_npsh' and used.npsh_margin_m != DEFAULT_ASSUMPTIONS.npsh_margin_m:
            rows.append(ReportAssumption(tr('assumption.npsh_margin'), decimal(used.npsh_margin_m), 'm',
                                         decimal(DEFAULT_ASSUMPTIONS.npsh_margin_m)))
    rule = _find_frozen(facts, lambda key, value: key == 'allowable_stress_rule' and isinstance(value, dict))
    if isinstance(rule, dict) and rule.get('scope') == 'pipe.cuni_direct_assumption' and rule.get('value_mpa') != CUNI_STRESS_DEFAULT_MPA:
        rows.append(ReportAssumption(tr('assumption.cuni_stress'), decimal(rule['value_mpa']), 'MPa', decimal(CUNI_STRESS_DEFAULT_MPA)))
    return tuple(rows)


def frozen_transfer_details(snapshot: CalculationSnapshot, language: str) -> tuple[ReportField,...]:
    """Expose only transfer inputs and outputs already frozen in snapshot facts."""
    if snapshot.module_code.value!='transfer_pump':return ()
    facts=snapshot.evidence['facts'].get('calculation') or {}
    source=facts.get('input') or {};resolution=facts.get('resolution') or {}
    tr=Translator(language).translate;rows=[]
    if source.get('source_capacity') is not None:
        unit='t' if source.get('capacity_input_mode')=='MASS' else 'm³'
        rows.append(ReportField(tr('word.transfer.source_capacity'),'',source['source_capacity'],unit))
    for key,label,unit in (('volume_m3','word.transfer.resolved_volume','m³'),):
        value=resolution.get(key)
        if value is not None:rows.append(ReportField(tr(label),'',value,unit))
    return tuple(rows)


def _is_manual_wall(candidate: dict) -> bool:
    """A pipe candidate whose wall the user typed in Pipe Design (not the recommended one)."""
    source = candidate.get('dimension_source')
    return isinstance(source, dict) and source.get('notes') == WALL_NOTES[MANUAL]


def _unlisted_manual_wall(trace: dict) -> bool:
    """The trace says the user's manual wall is not in the standard list."""
    choice = trace.get('wall_choice')
    return isinstance(choice, dict) and choice.get('wall_choice_mode') == MANUAL and bool(choice.get('wall_choice_note'))


def tl_minimum_wall(snapshot) -> tuple[float, str] | None:
    """(minimum mm, TL table) that a Pipe Design wall calculation recorded; None for other modules or no table value."""
    if snapshot.module_code.value != 'pipe_design':
        return None
    found: list[tuple[float, str]] = []
    def scan(node: object) -> None:
        if isinstance(node, dict):
            value, table = node.get('minimum_wall_mm'), node.get('minimum_table')
            if isinstance(value, (int, float)) and not isinstance(value, bool) and table:
                found.append((float(value), str(table)))
            for item in node.values():
                scan(item)
        elif isinstance(node, list):
            for item in node:
                scan(item)
    scan(snapshot.evidence.get('facts', {}))
    return found[0] if found else None


def format_number(value: Scalar) -> str:
    """Round only visible copies, preserving small engineering quantities."""
    if isinstance(value, bool):
        return 'Evet' if value else 'Hayır'
    if isinstance(value, (int, float)):
        if 0 < abs(value) < 1e-4:
            return format_scientific(value, 4)
        return (f'{value:.4g}' if 0 < abs(value) < 1 else f'{value:.2f}').replace('.', ',')
    return str(value)
