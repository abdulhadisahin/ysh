"""The Word report as the user asked for it on 29.12.2026: one line per reference ship, no scope table, no "source required" or "out of date"."""
from __future__ import annotations

from io import BytesIO

import pytest
from docx import Document

from reporting.word_presentation import ReportLanguage


@pytest.mark.parametrize('text,unwanted', [
    ('Kaynak Gerekli', True), ('Yoğunluk: Kaynak Gerekli', True), ('Girdi için kaynak doğrulaması gerekli.', True),
    ('Bağlı · Güncel değil', True), ('Üretim toleransı payı hesaba katılmadı.', False), ('Akış hızı referans aralığının üstünde.', False)])
def test_only_missing_source_and_out_of_date_lines_are_unwanted(text, unwanted):
    assert ReportLanguage('tr').unwanted(text) is unwanted


def test_an_out_of_date_link_is_still_named_as_linked():
    assert ReportLanguage('tr').source('Bağlı - Güncel değil') == 'Bağlı'


def test_every_ship_is_one_row_and_is_printed_once():
    from reporting.word_renderer import render_word
    from reporting.models import adapt_snapshot
    from .test_word_report_v21 import representative_snapshots
    report = adapt_snapshot(next(s for s in representative_snapshots() if s.stage == 'empirical'), 'tr')
    document = Document(BytesIO(render_word(report)))
    rows = [[cell.text for cell in row.cells] for table in document.tables for row in table.rows]
    for point in report.transfer_graph.references:
        found = [row for row in rows if row[0] == point.name]
        assert len(found) == 1 and len(found[0]) == 3
        assert found[0][1].endswith(' m³') and found[0][2].endswith(' m³/h')
