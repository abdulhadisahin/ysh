"""Word report: translated formula keys, subscripts, one-time basis rows, warnings separated from notes."""
from datetime import datetime, timezone
from io import BytesIO
from docx import Document
from engineering.formula.models import FormulaStep
from reporting.models import EngineeringReport, ReportField, ReportWarning
from reporting.word_renderer import render_word


def build(language):
    steps = (FormulaStep(step_id='a', title_key='pipe.D', formula_text='D = √((4 × Qm³/s) / (π × V))', result_value=85.15, result_unit='mm', result_symbol='D', display_order=0,
                         variables=(), reference_variables=(), used_values=()),
             FormulaStep(step_id='b', title_key='pipe.wall', formula_text='formula2.required_wall', result_value=3.0, result_unit='mm', result_symbol='s', display_order=1,
                         variables=(), reference_variables=(), used_values=()),
             FormulaStep(step_id='c', title_key='pipe.c', formula_text='c', result_value=1.0, result_unit='mm', result_symbol='c', display_order=2,
                         variables=(), reference_variables=(), used_values=()),
             FormulaStep(step_id='d', title_key='pipe.b', formula_text='formula2.no_bend', result_value=0.0, result_unit='mm', result_symbol='b', display_order=3,
                         variables=(), reference_variables=(), used_values=()))
    return EngineeringReport(snapshot_id='x', module='Boru Tasarımı', stage='selection', created_at=datetime.now(timezone.utc), identification=(), inputs=(),
        selections=(ReportField('Seçim dayanağı', '', 'x'),), formulas=steps, results=(), warnings=(), sources=(), metadata=(), language=language,
        warning_items=(ReportWarning('INFO', 'Kural yapılandırılmadı', 'Boru Tasarımı'), ReportWarning('WARNING', 'Hız yüksek', 'Boru Tasarımı')))


def test_formula_keys_never_leak_and_steps_without_value_are_dropped():
    doc = Document(BytesIO(render_word(build('tr'))))
    text = '\n'.join(p.text for p in doc.paragraphs)
    assert 'formula2.' not in text and 'Bükme yok' not in text   # no raw keys, no "nothing to show" notes
    steps = [p.text for p in doc.paragraphs if p.style.name == 'Heading 2']
    assert len(steps) == 2 and steps[0].startswith('1.') and steps[1].startswith('2.')   # saved bare c / "no bend" steps are gone
    headings = [p.text for p in doc.paragraphs if p.style.name.startswith('Heading')]
    assert 'Mühendislik Uyarıları' in headings and 'Kontroller ve Notlar' in headings
    cells = ' '.join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    assert 'Kayıtlı durumun açıklaması mevcut değil' not in cells and 'Bilgi' in cells


def test_every_formula_is_a_designed_picture_never_plain_text():
    doc = Document(BytesIO(render_word(build('en'))))
    assert len(doc.inline_shapes) >= 2   # the audited artwork for D and a navy/gold card for the configured wall rule
    text = '\n'.join(p.text for p in doc.paragraphs)
    assert 'max(' not in text and '√' not in text   # no plain-text equation banners
