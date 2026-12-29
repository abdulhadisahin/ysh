"""What the user found in the hand check of 29.12.2026: CuNi results that could not be passed on, no CuNi size to recommend,
s0 that could not be typed, a reason asked for every change, and English catalogue texts in the formula window."""
from __future__ import annotations

from uuid import uuid4

import pytest

from engineering.pipe_design.wall_standards import CUNI10_PIPES, cuni_pipe, nearest_cuni_pipe, verified_nominal_walls


def walls(outside, pressure=None):
    return [(row.table, row.thickness_mm) for row in verified_nominal_walls('CuNi10Fe', outside, 'fuel', pressure)]


def test_cuni_offers_the_16_bar_wall_and_the_thicker_20_bar_one():
    assert walls(267., 16) == [('16 bar', 4.5), ('20 bar', 5.5)]
    assert walls(267., 18) == [('20 bar', 5.5)] and walls(267., 21) == []
    assert walls(108., 16) == [('16 bar', 3.)] and walls(108., 18) == [('20 bar', 3.)]


def test_a_steel_outside_diameter_points_to_the_cuni_size_of_the_same_dn():
    assert cuni_pipe(273.) is None and nearest_cuni_pipe(273.)[:2] == ('DN250', 267.)
    assert nearest_cuni_pipe(42.4, 'DN32')[1] == 38.  # by diameter alone DN40 would be nearer
    assert all(row[2] <= row[3] for row in CUNI10_PIPES)


import tkinter  # noqa: E402

REAL_TK = str(getattr(tkinter, "__file__", "")).replace("\\", "/").endswith("tkinter/__init__.py")
real_tk = pytest.mark.skipif(not REAL_TK, reason="needs real Tk and the production shell")

from .test_fire_phase5cd_navigation import application, shell  # noqa: E402,F401
from .test_manual_value_block_realtk import no_blocking_dialogs  # noqa: E402,F401


def cuni_page(shell, outside='273', pressure='16', family='fuel'):
    assert shell._create_project(f'CuNi {uuid4()}', '', '', family)
    shell._root.update()
    page = shell._pipe_design_page
    page._source_box.current(0)
    page._set_source_mode()
    page._material.set(next(label for label in page._material_ids if 'CW352H' in label))
    page._load_selected_material()
    for name, value in (('q', '428'), ('v', '2,5'), ('da', outside), ('pc', pressure)):
        page._fields[name].set(value)
    page._calculate_diameter()
    page._calculate_wall()
    assert page._wall_result, page._message.get()
    return page


@real_tk
@pytest.mark.parametrize('family', ['fuel', 'seawater'])
def test_a_cuni_result_reaches_the_other_tabs(shell, family):
    page = cuni_page(shell, '267', family=family)
    source, = shell._pipe_sources.available()
    assert (source.nominal_diameter, source.outside_diameter_mm, source.selected_wall_thickness_mm) == ('DN250', 267., 4.5)
    assert source.actual_internal_diameter_mm == 258. and source.flow_rate_m3_h == 428.
    assert page._handover_issue is None
    for key in ('discharge_head_loss', 'suction_npsh'):
        assert len(shell._pages[key]._pipe_source_panel.workflow.available_sources()) == 1


@real_tk
def test_without_a_standard_wall_the_calculated_minimum_is_passed_on_and_a_manual_wall_replaces_it(shell):
    page = cuni_page(shell)
    source, = shell._pipe_sources.available()
    assert source.selected_wall_thickness_mm == pytest.approx(page._wall_result['final_wall_thickness_mm'])
    panel = page._wall_choices.panel
    assert not panel._table.winfo_manager() and panel._suggestion.winfo_manager() == 'grid'
    page._wall_choices.on_apply('5,15')
    source, = shell._pipe_sources.available()
    assert source.actual_internal_diameter_mm == pytest.approx(262.7)


@real_tk
def test_the_offered_cuni_size_is_taken_with_one_click(shell):
    page = cuni_page(shell)
    page._wall_choices.panel._suggestion_button.invoke()
    assert page._fields['da'].get() == '267,0' and page._wall_choices.choice.wall_mm == 4.5
    assert not page._wall_choices.panel._suggestion.winfo_manager()


@real_tk
def test_the_cuni_standard_recommends_a_cuni_dn(shell):
    page = cuni_page(shell)
    code = 'CUNI_EEMUA_234'
    from engineering.pipe_design.models import PipeDiameterInput
    found = page._service.calculate(diameter=PipeDiameterInput(428., 2.5), standard_code=code).diameter
    assert (found.recommended_dn, found.recommended_outside_diameter_mm) == ('DN250', 267.)


@real_tk
def test_the_formula_window_names_catalogue_records_in_turkish(shell):
    from ui.widgets.formula_steps import _catalog_name
    assert [_catalog_name(shell._translate, text) for text in ('NEW_DRAWN', 'NATO F-76 Naval Distillate', 'Cu-Ni 90/10 / New Drawn')] == [
        'Yeni, çekme', 'NATO F-76', 'Cu-Ni 90/10 / Yeni Çekme']
