"""The Word report shows the right numbers, in Turkish, and nothing that belongs to the program's insides. No window needed.

Layer 3 of the test plan. The numbers of each report are recomputed here from the report's OWN inputs with the independent
references of ``test_calculation_accuracy`` (a bisection Colebrook solver, closed-form algebra), so a number can be wrong neither in the
calculation, nor in the frozen snapshot, nor in the report model, nor in the Word table. What the screen shows next to the Word report is
checked on the real program by ``tools/word_denetimi.py``.
"""
from __future__ import annotations

import math
from io import BytesIO

import pytest
from docx import Document

from reporting.models import adapt_snapshot
from reporting.word_presentation import ReportLanguage
from reporting.word_renderer import render_word
from tools.word_denetimi import docx_texts, is_shown, screen_numbers, turkish_findings

from .test_calculation_accuracy import colebrook_reference
from .test_fire_phase4_snapshot_history import foam, hw
from .test_report_content import representative_snapshots
from engineering.snapshots.fire import build_fire_snapshot

REL = 1e-9


@pytest.fixture(scope="module")
def reports():
    return {(s.module_code.value, s.stage): adapt_snapshot(s, "tr") for s in representative_snapshots()}


def by_symbol(fields) -> dict[str, float]:
    """The first row of each symbol: the ones with a prefix (the regression sample points "A · ...") come after the main inputs."""
    values: dict[str, float] = {}
    for field in fields:
        if field.symbol:
            values.setdefault(field.symbol, field.value)
    return values


def docx_of(report):
    return Document(BytesIO(render_word(report)))


def table_rows(document) -> list[list[str]]:
    return [[cell.text for cell in row.cells] for table in document.tables for row in table.rows]


# ---------------------------------------------------------------------------------------------- recomputation from the report's inputs

def test_discharge_report_numbers_follow_from_the_reports_own_inputs(reports) -> None:
    report = reports[("discharge_head_loss", "hydraulics")]
    given, shown = by_symbol(report.inputs), by_symbol(report.results)
    flow, diameter, nu, k, length, k_total, head = (given[s] for s in ("Q", "Di", "ν", "k", "L", "Ktotal", "Hgeo"))
    velocity = flow / 3600 / (math.pi * (diameter / 1000) ** 2 / 4)
    reynolds = velocity * diameter / 1000 / nu
    friction = colebrook_reference(reynolds, k / diameter)
    # the coefficients are report inputs now; they must be the exact SI ones for g = 9,80665 (the project default)
    cl, cf = given["Cl"], given["Cf"]
    assert cl == pytest.approx(8e12 / (3600 ** 2 * math.pi ** 2 * 9.80665), rel=1e-12) and cf == pytest.approx(1000 * cl, rel=1e-12)
    pipe = cf * friction * length * flow ** 2 / diameter ** 5
    local = cl * k_total * flow ** 2 / diameter ** 4
    expected = {"V": velocity, "Re": reynolds, "f": friction, "hf": pipe, "hL": local, "hhat": pipe + local, "Hs": head + pipe + local}
    for symbol, value in expected.items():
        assert shown[symbol] == pytest.approx(value, rel=1e-7), symbol


def test_suction_report_numbers_follow_from_the_reports_own_inputs(reports) -> None:
    report = reports[("suction_npsh", "enpy")]
    given, shown = by_symbol(report.inputs), by_symbol(report.results)
    flow, diameter, nu, k, length, k_total = (given[s] for s in ("Q", "Di", "ν", "k", "L", "Ktotal"))
    pressure, vapour, density, g, height, required = (given[s] for s in ("PE", "Pb", "ρ", "g", "HEgeo", "NPSHr"))
    velocity = flow / 3600 / (math.pi * (diameter / 1000) ** 2 / 4)
    friction = colebrook_reference(velocity * diameter / 1000 / nu, k / diameter)
    cl, cf = given["Cl"], given["Cf"]
    assert cl == pytest.approx(8e12 / (3600 ** 2 * math.pi ** 2 * g), rel=1e-12) and cf == pytest.approx(1000 * cl, rel=1e-12)
    loss = cf * friction * length * flow ** 2 / diameter ** 5 + cl * k_total * flow ** 2 / diameter ** 4
    enpy = pressure / (density * g) - vapour / (density * g) - height - loss
    assert shown["he"] == pytest.approx(loss, rel=1e-7)
    assert shown["ENPYm"] == pytest.approx(enpy, rel=1e-9)
    assert shown["ΔENPY"] == pytest.approx(enpy - required, rel=1e-9)


def test_pipe_design_report_numbers_follow_from_the_reports_own_inputs(reports) -> None:
    report = reports[("pipe_design", "selection")]
    given, shown = by_symbol(report.inputs), by_symbol(report.results)
    flow, velocity, rp, safety, outside, pressure = (given[s] for s in ("Q", "V", "Rp0.2", "B", "da", "pc"))
    weld, corrosion = given["v"], given["c"]
    diameter = math.sqrt(4 * flow / 3600 / (velocity * math.pi)) * 1000
    allowable = rp / safety
    base = outside * pressure / (20 * allowable * weld + pressure)
    assert shown["D"] == pytest.approx(diameter, rel=1e-9)
    assert shown["σallow"] == pytest.approx(allowable, rel=1e-9)
    assert shown["s0"] == pytest.approx(base, rel=1e-9)
    assert shown["s"] == pytest.approx(base + corrosion + given["b"], rel=1e-9)
    assert shown["V"] == pytest.approx(flow / 3600 / (math.pi * (given["Di"] / 1000) ** 2 / 4), rel=1e-9)


def test_transfer_pump_report_numbers_follow_from_the_reports_own_inputs(reports) -> None:
    design = reports[("transfer_pump", "design")]
    given, shown = by_symbol(design.inputs), by_symbol(design.results)
    assert shown["Qgerekli"] == pytest.approx(given["Vtransfer"] / given["tdef"], rel=1e-12)
    assert shown["ttransfer"] == pytest.approx(given["Vtransfer"] / given["Qtulumba"], rel=1e-12)
    empirical = reports[("transfer_pump", "empirical")]
    given, shown = by_symbol(empirical.inputs), by_symbol(empirical.results)
    assert shown["Qpump"] == pytest.approx(given["m"] * given["Vfuel"] + given["b"], rel=1e-12)
    assert shown["ttransfer"] == pytest.approx(given["Vfuel"] / shown["Qpump"], rel=1e-12)


# ---------------------------------------------------------------------------------------------- the Word file itself

def test_every_numeric_result_stands_in_a_row_with_its_label_unit_and_the_right_number(reports) -> None:
    for key, report in reports.items():
        language = ReportLanguage(report.language)
        rows = table_rows(docx_of(report))
        for field in (*report.results, report.primary_result):
            if field is None or isinstance(field.value, bool) or not isinstance(field.value, (int, float)):
                continue
            number = language.number(field.value)
            matching = [row for row in rows if number in row and any(cell.startswith(field.label.split(" (")[0]) for cell in row)]
            assert matching, (key, field.label, number)
            assert all(field.unit in row for row in matching[:1]) or not field.unit, (key, field.label, field.unit)


def test_the_word_numbers_are_the_report_numbers_to_the_shown_decimals(reports) -> None:
    """The text rounds only for display: every shown number is the frozen value to the digits it prints."""
    for key, report in reports.items():
        language = ReportLanguage(report.language)
        for field in (*report.results, *report.inputs):
            if isinstance(field.value, bool) or not isinstance(field.value, (int, float)):
                continue
            printed = screen_numbers([language.number(field.value)])
            assert printed and is_shown(float(field.value), printed), (key, field.label, field.value, language.number(field.value))


def test_no_stored_identity_reaches_the_report(reports) -> None:
    import re

    identity = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
    for key, report in reports.items():
        text = "\n".join(c for row in table_rows(docx_of(report)) for c in row)
        assert not identity.search(text), (key, identity.search(text).group(0))


# ---------------------------------------------------------------------------------------------- Turkish

def fire_reports():
    return [adapt_snapshot(build_fire_snapshot(item), "tr") for item in (foam(), hw())]  # a foam override reason is text the user typed himself


def test_the_reports_of_every_module_are_turkish(reports, tmp_path) -> None:
    problems = []
    for key, report in {**reports, **{("fire", i): r for i, r in enumerate(fire_reports())}}.items():
        path = tmp_path / f"{key[0]}-{key[1]}.docx"
        path.write_bytes(render_word(report))
        # "Explicit ... test-..." are the source names the fire test fixtures invent; the program writes the user's own there.
        problems += [f"{key}: {line}" for line in turkish_findings(docx_texts(path)) if "test-" not in line and "Explicit" not in line]
    assert problems == [], "\n".join(problems)


def test_the_fire_foam_source_names_are_shown_in_turkish(tmp_path) -> None:
    report = adapt_snapshot(build_fire_snapshot(foam()), "tr")
    path = tmp_path / "foam.docx"
    path.write_bytes(render_word(report))
    text = "\n".join(docx_texts(path))
    assert "D243 Yangın Faz 0 — Kaynak Kararları" in text and "Anma hacimsel karışım esası" in text
    assert "Source Decisions" not in text and "Nominal volumetric" not in text


# ---------------------------------------------------------------------------------------------- warnings and their sources in the report

def with_findings(snapshot, findings):
    from dataclasses import replace

    from engineering.snapshots.serialization import canonical
    from engineering.warning_rules import SOURCE_REGISTRY

    evidence = dict(snapshot.evidence)
    evidence["findings"] = findings
    evidence["finding_sources"] = tuple(SOURCE_REGISTRY[f.source_id] for f in findings if f.source_id in SOURCE_REGISTRY)
    return replace(snapshot, evidence_json=canonical(evidence))


def word_text_of(snapshot, tmp_path) -> list[str]:
    path = tmp_path / "rapor.docx"
    path.write_bytes(render_word(adapt_snapshot(snapshot, "tr")))
    return docx_texts(path)


def discharge_snapshot():
    return next(s for s in representative_snapshots() if s.module_code.value == "discharge_head_loss")


def test_a_velocity_warning_reads_like_the_screen_in_turkish(tmp_path) -> None:
    from engineering.warning_rules import evaluate_velocity

    texts = word_text_of(with_findings(discharge_snapshot(), evaluate_velocity("DIESEL_FUEL", "DELIVERY", 3.9)), tmp_path)
    assert "Akış hızı, Dizel Yakıt Basma hatları için kullanılan referans aralığın üzerindedir." in texts
    assert "MAN / Everllence proje kılavuzu · Önerilen debi/hız aralığı; matematiksel geçerlilik sınırı değildir." in texts
    assert turkish_findings(texts) == []


def test_a_velocity_warning_below_the_range_says_below(tmp_path) -> None:
    from engineering.warning_rules import evaluate_velocity

    texts = word_text_of(with_findings(discharge_snapshot(), evaluate_velocity("SEA_WATER", "DELIVERY", 0.05)), tmp_path)
    assert any(t.startswith("Akış hızı, Deniz Suyu Basma") and t.endswith("altındadır.") for t in texts), texts
    assert turkish_findings(texts) == []


def test_an_npsh_warning_and_its_source_are_turkish_in_the_report(tmp_path) -> None:
    from engineering.warning_rules import evaluate_npsh

    texts = word_text_of(with_findings(discharge_snapshot(), evaluate_npsh(2.0, 5.0)), tmp_path)
    assert any("karşılamamaktadır" in t for t in texts)
    assert "ANSI/HI 9.6.1 ENPY ilkesi · NPSHr verilmişse mevcut NPSH, pompanın gerektirdiği NPSH değerini aşmalıdır." in texts
    assert turkish_findings(texts) == []


def test_every_message_key_a_warning_rule_can_carry_has_a_text_in_both_languages() -> None:
    """A finding is frozen with its own message key; a key missing from the catalogue shows in the Word file as the bare key.
    Only the rules that can fire count: the future material rules are inactive and are never evaluated."""
    from engineering.warning_rules import VELOCITY_RULES, evaluate_npsh
    from i18n.messages_en import MESSAGES as ENGLISH
    from i18n.messages_tr import MESSAGES as TURKISH

    keys = {rule.message_key for rule in VELOCITY_RULES if rule.active} | {finding.message_key for finding in evaluate_npsh(1.0, 5.0)}
    assert keys == {"warning.velocity.outside_recommended_range", "warning.npsh.available_not_above_required"}
    assert [k for k in keys if k not in TURKISH] == [] and [k for k in keys if k not in ENGLISH] == []


def test_every_engineering_source_is_shown_in_turkish() -> None:
    from engineering.warning_rules import SOURCE_REGISTRY
    from i18n.catalog_text import catalog_text
    from i18n.translator import Translator

    translate = Translator("tr").translate
    shown = [str(catalog_text(translate, text)) for source in SOURCE_REGISTRY.values() for text in (source.title, source.note)]
    assert turkish_findings(shown) == []
