"""The Word report names the calculation assumptions a result was made with when they differ from the defaults."""
from __future__ import annotations

from io import BytesIO
from uuid import UUID

import pytest
from docx import Document

from engineering.assumptions import DEFAULT_ASSUMPTIONS, EXCEL_ASSUMPTIONS, LOSS_EXCEL, CalculationAssumptions
from engineering.module_registry import ModuleCode
from engineering.pipe_design.transfer import PipeInputState
from engineering.pipe_design.v2_calculator import PipeDesignV2Calculator
from engineering.snapshots.builders import build_snapshot
from engineering.system_context import ContextReference, SystemContext
from reporting.models import adapt_snapshot
from reporting.word_renderer import render_word
from services.discharge_head_loss_service import DischargeHeadLossService
from services.suction_npsh_service import SuctionNPSHService
from tools.word_denetimi import docx_texts, turkish_findings

from .test_discharge_v2_phase8 import inputs
from .test_engineering_library_phase13 import library  # noqa: F401  (fixture used by the pipe helpers)
from .test_pipe_design_v2 import candidate, request
from .test_suction_v2_phase9 import enpy_input, suction_input


CONTEXT = SystemContext(system=ContextReference(id=UUID(int=1), code="TEST", name_tr="Örnek Çalışma"),
                        fluid=ContextReference(id=UUID(int=2), code="TEST", name_tr="Deneme akışkanı"))


def linked_pipe() -> PipeInputState:
    pipe = PipeDesignV2Calculator().calculate(request(bend_allowance_enabled=False), [candidate(od=110, wall=4, inside=101)])
    return PipeInputState().link_to(pipe)


def discharge(assumptions: CalculationAssumptions):
    result = DischargeHeadLossService(object()).calculate_v2(inputs(linked_pipe(), assumptions=assumptions))
    return build_snapshot(ModuleCode.DISCHARGE, "hydraulics", result, context=CONTEXT)


def suction(assumptions: CalculationAssumptions):
    result = SuctionNPSHService(object()).calculate_v2(suction_input(linked_pipe(), assumptions=assumptions), enpy_input())
    return build_snapshot(ModuleCode.SUCTION_NPSH, "enpy", result, context=CONTEXT)


def word_rows(report) -> list[list[str]]:
    document = Document(BytesIO(render_word(report)))
    return [[cell.text for cell in row.cells] for table in document.tables for row in table.rows]


def heading_texts(report) -> list[str]:
    return [paragraph.text for paragraph in Document(BytesIO(render_word(report))).paragraphs]


@pytest.mark.parametrize("make", (discharge, suction), ids=("basma", "emme"))
def test_default_assumptions_add_no_table(make) -> None:
    report = adapt_snapshot(make(DEFAULT_ASSUMPTIONS), "tr")
    assert report.assumptions == () and "Hesap Kabulleri" not in heading_texts(report)


@pytest.mark.parametrize("make", (discharge, suction), ids=("basma", "emme"))
def test_the_workbook_assumptions_are_named_with_the_defaults_they_replace(make) -> None:
    report = adapt_snapshot(make(EXCEL_ASSUMPTIONS), "tr")
    assert [(a.label, a.value, a.unit, a.default) for a in report.assumptions] == [
        ("Yerçekimi ivmesi (g)", "9,81", "m/s²", "9,80665"),
        ("Yük kaybı katsayıları", "Yaklaşık değerler", "", "Tam SI")]
    assert "Hesap Kabulleri" in heading_texts(report)
    rows = word_rows(report)
    assert ["Parametre", "Değer", "Birim", "Varsayılan"] in rows
    assert ["Yerçekimi ivmesi (g)", "9,81", "m/s²", "9,80665"] in rows
    assert ["Yük kaybı katsayıları", "Yaklaşık değerler", "", "Tam SI"] in rows
    assert turkish_findings(["\n".join(" | ".join(row) for row in rows)]) == []


def test_only_what_differs_is_listed() -> None:
    gravity_only = adapt_snapshot(discharge(CalculationAssumptions(9.81)), "tr")
    assert [a.label for a in gravity_only.assumptions] == ["Yerçekimi ivmesi (g)"]
    method_only = adapt_snapshot(discharge(CalculationAssumptions(loss_method=LOSS_EXCEL)), "tr")
    assert [a.label for a in method_only.assumptions] == ["Yük kaybı katsayıları"]


def test_the_report_in_english_uses_a_decimal_point() -> None:
    report = adapt_snapshot(discharge(EXCEL_ASSUMPTIONS), "en")
    assert [(a.label, a.value, a.default) for a in report.assumptions] == [
        ("Gravitational acceleration (g)", "9.81", "9.80665"), ("Head-loss coefficients", "Approximate values", "Exact SI")]
    assert "Calculation Assumptions" in heading_texts(report)


def test_the_assumptions_are_frozen_with_the_calculation_not_read_from_today() -> None:
    snapshot = discharge(EXCEL_ASSUMPTIONS)
    assert adapt_snapshot(snapshot, "tr").assumptions == adapt_snapshot(snapshot, "tr").assumptions != ()
    assert snapshot.evidence["facts"]["input"]["assumptions"] == {"gravity_m_s2": 9.81, "loss_method": "EXCEL", "npsh_margin_m": 0.0, "cuni_stress_mpa": 68.0}
