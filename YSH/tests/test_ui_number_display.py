"""Every number the interface shows uses a decimal comma; typed input stays tolerant.

Fields filled from defaults, the material/engineering library, the project context, a
saved project and an old project saved with decimal points must never show ``139.7``.
"""
import re
from uuid import uuid4

import pytest

from engineering.input_parsing import parse_engineering_float
from .test_fire_phase5cd_navigation import application, shell  # noqa: F401  (fixtures)
from .test_fire_phase5_live_ui import fill_view
from .test_project_engineering_context import chosen

DOTTED = re.compile(r'\d\.\d')
# A dotted quantity in a label: a number followed by a unit (identifiers such as
# "ASME B36.19M", "1.4307" or "Tablo 8.6" carry no unit and are not quantities).
DOTTED_QUANTITY = re.compile(r'(?<![\w.])\d+\.\d+(?=\s*(?:mm|MPa|bar|cSt|kg/m³|°C|g/kg|m/s|m³/h|m³)(?!\w))')


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


def dotted_entries(widget):
    """Entry texts (not combobox selections, which may name e.g. 'AISI 316L (1.4404)')."""
    return {str(w): w.get() for w in descendants(widget)
            if w.winfo_class() in ('TEntry', 'Entry', 'TSpinbox') and DOTTED.search(w.get())}


def dotted_labels(widget):
    return {str(w): str(w.cget('text')) for w in descendants(widget)
            if w.winfo_class() in ('TLabel', 'Label') and DOTTED_QUANTITY.search(str(w.cget('text')))}


def dotted_values(variables):
    return {name: var.get() for name, var in variables.items() if DOTTED.search(var.get())}


def dotted_copy(value):
    """An old project file: every decimal comma written as a decimal point."""
    if isinstance(value, dict):
        return {key: dotted_copy(item) for key, item in value.items()}
    if isinstance(value, list):
        return [dotted_copy(item) for item in value]
    if isinstance(value, str) and re.fullmatch(r'[+-]?\d+,\d+', value):
        return value.replace(',', '.')
    return value


def fuel_project(w, family='fuel'):
    assert w._create_project(f'Sayı gösterimi {family} {uuid4()}', '', '', family)
    w._show_family(family)
    w._root.update()
    return w._pages


def pipe_with_library_values(w):
    pipe = w._pipe_design_page
    pipe._fields['q'].set('20')
    pipe._fields['v'].set('1.5')  # typed with a decimal point: still accepted
    pipe._calculate_diameter()
    pipe._use_recommended_pipe()
    pipe._source_box.current(0)
    pipe._set_source_mode()
    pipe._material.set(next(label for label in pipe._material_ids if '316L' in label))
    pipe._load_selected_material()
    pipe._select_bend_mode('D3')
    w._root.update()
    return pipe


def test_pipe_defaults_library_material_recommended_pipe_and_bend_radius(shell):
    w = shell
    fuel_project(w)
    pipe = pipe_with_library_values(w)
    assert pipe._fields['rp'].get() == '190,0'  # 316L Rp0,2 from the material library
    assert pipe._fields['pc'].get() and pipe._fields['c'].get() and pipe._fields['da'].get()
    # What the user typed stays as typed while editing; everything the page wrote uses a comma.
    assert pipe._fields['v'].get() == '1.5'
    assert not {key: text for key, text in dotted_values(pipe._fields).items() if key != 'v'}
    assert set(dotted_entries(pipe).values()) <= {'1.5'}
    assert not dotted_labels(pipe)
    # The displayed text is parsed back to the same number the calculation uses.
    assert parse_engineering_float(pipe._fields['da'].get(), field_name='da') == pipe._recommended_outside_diameter_value()
    pipe._calculate_wall()
    assert pipe._wall_result


def test_large_automatic_bend_radius_is_not_thousands_grouped(shell):
    w = shell
    fuel_project(w)
    pipe = w._pipe_design_page
    for key, value in (('da', '508'), ('pc', '10'), ('rp', '190'), ('c', '1')):
        pipe._fields[key].set(value)
    pipe._source.set(pipe._translate('message.manual_source'))
    pipe._set_source_mode(reset_value=False)
    pipe._fields['rp'].set('190')
    pipe._select_bend_mode('D3')
    assert pipe._fields['r'].get() == '1524'  # not "1.524,00", which the parser rejects
    pipe._calculate_wall()
    assert pipe._wall_result


@pytest.mark.parametrize('family', ['fuel', 'seawater'])
def test_hydraulic_pages_library_roughness_and_project_context(shell, family):
    w = shell
    pages = fuel_project(w, family)
    for key in ('discharge_head_loss', 'suction_npsh'):
        page = pages[key]
        if page._material_ids:
            page._material.set(next(iter(page._material_ids)))
            page._load_selected_roughness()
    if family == 'fuel':
        controller = w._engineering_context_controller
        for key, names in (('discharge_head_loss', ('nu', 'k')), ('suction_npsh', ('viscosity', 'roughness'))):
            for name in names:
                if name in pages[key]._fields:
                    pages[key]._fields[name].set('')
        controller.apply(chosen(controller.catalog))
    w._root.update()
    for key in ('discharge_head_loss', 'suction_npsh'):
        assert not dotted_values(pages[key]._fields), key
        assert not dotted_entries(pages[key]), key
        assert not dotted_labels(pages[key]), key
    if family == 'fuel':
        roughness = pages['discharge_head_loss']._fields['k'].get()
        assert roughness and ',' in roughness


def test_saved_project_and_old_dotted_project_show_decimal_commas(shell):
    w = shell
    pages = fuel_project(w)
    pipe = pipe_with_library_values(w)
    pipe._fields['pc'].set('12.5')  # typed with a decimal point
    states = {key: page.export_state() for key, page in pages.items()}
    service = w._project_persistence_service
    service.save(w._export_all_page_states())
    reopened, _ = service.open(w._active_project.id)
    w._activate_project(reopened)
    w._root.update()
    assert w._pipe_design_page._fields['pc'].get() == '12,5'
    for key, page in w._pages.items():
        assert not dotted_values(page._fields) if hasattr(page, '_fields') else True, key
        assert not dotted_entries(page), key
    # An old project file written with decimal points loads with decimal commas.
    for key, page in w._pages.items():
        page.load_state(dotted_copy(states[key]))
    w._root.update()
    pipe = w._pipe_design_page
    assert pipe._fields['rp'].get() == '190,0'
    for key, page in w._pages.items():
        assert not dotted_entries(page), key
    legacy = dict(states['pipe_design'], fields=dict(states['pipe_design']['fields'], da='139.7'))
    pipe.load_state(legacy)
    assert pipe._fields['da'].get() == '139,7'
    assert parse_engineering_float(pipe._fields['da'].get(), field_name='da') == 139.7


def test_transfer_page_and_fire_views_after_old_dotted_state(shell):
    w = shell
    pages = fuel_project(w)
    transfer = pages['transfer_pump']
    design = transfer._design_panel
    design._fields['volume'].set('120,5')
    design._fields['target_time'].set('2,5')
    transfer._capacity.set('35,75')
    for key, var in transfer._discharge_115.fields.items():
        var.set('1,25')
    transfer.load_state(dotted_copy(transfer.export_state()))
    w._root.update()
    assert design._fields['volume'].get() == '120,5' and transfer._capacity.get() == '35,75'
    assert not dotted_values(design._fields) and not dotted_values(transfer._discharge_115.fields)
    assert not dotted_entries(transfer)
    fuel_project(w, 'fire')
    fire = w._fire_workspace
    fill_view(fire.views['foam'], ('210,5', '5', '30', '3'))
    fire.load_state(dotted_copy(fire.export_state()))
    w._root.update()
    view = fire.views['foam']
    assert view.variables[next(iter(view.spec))].get() == '210,5'
    assert not dotted_values(view.variables)
    assert not dotted_entries(view)


def test_library_windows_show_quantities_and_edit_values_with_comma(shell):
    w = shell
    fuel_project(w)
    w._open_material_library()
    w._root.update()
    library = w._library_window
    try:
        for category in [c.code for c in library._categories_in_scope()]:
            library.show_category(category)
            w._root.update()
            cells = [str(value) for iid in library._tree.get_children('')
                     for value in library._tree.item(iid, 'values')]
            assert not [cell for cell in cells if DOTTED_QUANTITY.search(cell)], category
            rows = library._tree.get_children('')
            if rows:  # the read-only detail pane of the first record
                library._tree.selection_set(rows[0])
                library._select_record()
                w._root.update()
                assert not dotted_entries(library), category
        # Seed records are read-only: edit a user record (typed with commas, saved, reopened).
        library.show_category('pump_references')
        library._new()
        values = {'ship_name': f'Sayı {uuid4()}', 'fuel_capacity_m3': '120,5', 'pump_capacity_m3h': '35,25'}
        for name, text in values.items():
            library._edit_vars[name].set(text)
        library._save()
        w._root.update()
        row = next(iid for iid in library._tree.get_children('')
                   if values['ship_name'] in ' '.join(map(str, library._tree.item(iid, 'values'))))
        library._tree.selection_set(row)
        library._select_record()
        library._edit()
        w._root.update()
        assert library._edit_vars['fuel_capacity_m3'].get() == '120,5'
        assert library._edit_vars['pump_capacity_m3h'].get() == '35,25'
        library._cancel()
    finally:
        library._close()
        w._library_window = None
