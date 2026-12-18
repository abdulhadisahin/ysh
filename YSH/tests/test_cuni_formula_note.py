"""CuNi10Fe1Mn: the 16 bar / 38 °C note is the σallow step's source note (Formula window and Word)."""
from io import BytesIO
from uuid import uuid4

import pytest
from docx import Document

from i18n.translator import Translator
from reporting.models import adapt_snapshot
from reporting.word_renderer import render_word
from ui.widgets.formula_steps import source_rows
from .test_fire_phase5cd_navigation import application, shell  # noqa: F401  (fixtures)

TR_NOTE = Translator('tr').translate('pipe.cuni_direct_user')
EN_NOTE = Translator('en').translate('pipe.cuni_direct_user')


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


def seawater_project(w):
    """As the New Project dialog creates it: canonical seawater fluid and the SEA_WATER system."""
    from engineering.system_context import ContextReference, SystemContext
    from services.system_context_service import DEFAULT_SYSTEMS, reference
    assert w._create_project(f'CuNi not {uuid4()}', '', '', 'seawater')
    controller = w._engineering_context_controller
    fluid = next(r for r in controller.catalog.selectable_fluids('seawater') if r.code == 'SEAWATER')
    context = SystemContext().changed(fluid=ContextReference(id=fluid.id, code=fluid.code, name_tr=fluid.name_tr, name_en=fluid.name_en))
    controller.apply(context.changed(system=reference(next(row for row in DEFAULT_SYSTEMS if row.code == 'SEA_WATER'))))
    w._show_family('seawater')
    w._root.update()


def calculate_cuni(w, pressure_bar):
    pipe = w._pipe_design_page
    pipe._source_box.current(0)
    pipe._set_source_mode()
    pipe._material.set(next(label for label in pipe._material_ids if 'CW352H' in label))
    pipe._load_selected_material()
    pipe._fields['da'].set('159')
    pipe._fields['pc'].set(pressure_bar)
    pipe._calculate_wall()
    w._root.update()
    assert pipe._wall_result
    return pipe


def stress_notes(pipe, language):
    step = next(s for s in pipe._formula_steps() if s.step_id == 'pipe.stress')
    tr = Translator(language).translate
    return [text for source in step.sources for label, text in source_rows(source, tr)
            if label == tr('formula2.source.notes')]


@pytest.mark.parametrize('pressure_bar,standard_wall', [('8', '3,00 mm'), ('18', '—')])
def test_cuni_note_is_the_stress_step_source_note_in_the_formula_window(shell, pressure_bar, standard_wall):
    w = shell
    seawater_project(w)
    pipe = calculate_cuni(w, pressure_bar)
    assert pipe._wall_nominal_value.get() == standard_wall  # 18 bar: no 16 bar series wall, no error
    assert '16 bar' in TR_NOTE and '38 °C' in TR_NOTE
    assert TR_NOTE in stress_notes(pipe, 'tr')  # the σ step also lists the material standard source
    assert EN_NOTE in stress_notes(pipe, 'en')
    # The real Formula window, σ step, every disclosure open.
    pipe._open_formula_step('pipe.stress')
    w._root.update()
    panel = pipe._formula_panel
    try:
        assert panel._focus_step_ids == ('pipe.stress',) and panel._single_view  # the per-result button shows only that formula
        for disclosure in [d for d in descendants(panel._dialog) if type(d).__name__ == 'DetailDisclosure']:
            if not disclosure.expanded:
                disclosure.toggle()
        w._root.update()
        texts = [str(widget.cget('text')) for widget in descendants(panel._dialog) if widget.winfo_class() == 'TLabel']
        assert any(TR_NOTE in text for text in texts)
        assert not any('Annealed CuNi10Fe' in text for text in texts)
    finally:
        panel._close_dialog()


def test_word_report_shows_the_translated_cuni_note(shell):
    w = shell
    seawater_project(w)
    pipe = calculate_cuni(w, '8')
    snapshot = pipe._word_snapshot
    assert snapshot is not None
    for language, note in (('tr', TR_NOTE), ('en', EN_NOTE)):
        document = Document(BytesIO(render_word(adapt_snapshot(snapshot, language))))
        text = '\n'.join([p.text for p in document.paragraphs] +
                         [cell.text for table in document.tables for row in table.rows for cell in row.cells])
        assert note in text, language
        assert 'pipe.cuni_direct_user' not in text and 'Annealed CuNi10Fe' not in text


def fuel_project(w):
    """As the New Project dialog creates a fuel project."""
    assert w._create_project(f'CuNi fuel {uuid4()}', '', '', 'fuel')
    w._show_family('fuel')
    w._root.update()


def test_cuni_can_be_chosen_and_calculated_in_a_fuel_project(shell):
    """The user asked for CuNiFe to be selectable in a fuel system: same material, same 68 MPa, the Word report cites its sources."""
    w = shell
    fuel_project(w)
    pipe = calculate_cuni(w, '8')  # picks the CW352H entry of the material list: fails if a fuel project does not offer it
    assert pipe._cuni_direct_value == 68
    assert pipe._wall_nominal_value.get() == '3,00 mm'  # the EEMUA 16 bar series, as in a seawater project
    assert TR_NOTE in stress_notes(pipe, 'tr')
    snapshot = pipe._word_snapshot
    assert snapshot is not None
    document = Document(BytesIO(render_word(adapt_snapshot(snapshot, 'tr'))))
    text = '\n'.join([p.text for p in document.paragraphs] +
                     [cell.text for table in document.tables for row in table.rows for cell in row.cells])
    assert TR_NOTE in text and 'TS EN 12449' in text and 'Tablo 8.8' in text
