"""Wall-thickness choice: nearest adequate standard walls, recommended / manual pick, and downstream use."""
from __future__ import annotations

import math
from uuid import uuid4

import pytest

from engineering.pipe_design.wall_selection import (
    MANUAL, RECOMMENDED, StandardWall, WallOptions, choose_wall, round_up_2, wall_options)
from engineering.validation import ValidationError
from services.pipe_design_service import PipeDesignService

ROWS = tuple(StandardWall(t, 'ISO 4200', '1') for t in (1.6, 2.0, 2.6, 3.6, 5.0))


def test_three_nearest_walls_at_or_above_the_minimum_in_ascending_order():
    result = wall_options(2.0, 48.3, standard_walls=ROWS)
    assert [o.wall_mm for o in result.options] == [2.0, 2.6, 3.6]  # equal to the minimum is adequate
    assert [round(o.margin_mm, 9) for o in result.options] == [0.0, 0.6, 1.6]
    assert result.options[0].inside_diameter_mm == pytest.approx(48.3 - 4.0)


def test_walls_below_the_minimum_are_never_offered_and_fewer_than_three_are_fine():
    result = wall_options(3.0, 48.3, standard_walls=ROWS)
    assert [o.wall_mm for o in result.options] == [3.6, 5.0]
    assert wall_options(9.0, 48.3, standard_walls=ROWS).options == ()


def test_repeated_thicknesses_are_listed_once_and_walls_without_a_bore_are_dropped():
    rows = ROWS + (StandardWall(2.6, 'Other', '2'), StandardWall(30.0, 'Absurd'))
    result = wall_options(2.1, 48.3, standard_walls=rows)
    assert [o.wall_mm for o in result.options] == [2.6, 3.6, 5.0]
    assert result.options[0].standard == 'ISO 4200'  # deterministic: first source in sorted order


def test_code_minimum_raises_the_governing_minimum():
    result = wall_options(1.9, 48.3, floor_mm=2.5, standard_walls=ROWS)
    assert result.minimum_mm == 2.5 and result.floor_governs
    assert [o.wall_mm for o in result.options] == [2.6, 3.6, 5.0]
    assert not wall_options(2.9, 48.3, floor_mm=2.5, standard_walls=ROWS).floor_governs


def test_recommended_is_the_thinnest_adequate_wall_and_none_when_nothing_fits():
    result = wall_options(2.1, 48.3, standard_walls=ROWS)
    choice = choose_wall(result, RECOMMENDED)
    assert (choice.mode, choice.wall_mm, choice.listed, choice.standard) == (RECOMMENDED, 2.6, True, 'ISO 4200')
    assert choose_wall(wall_options(9.0, 48.3, standard_walls=ROWS), RECOMMENDED) is None


def test_manual_wall_accepts_any_value_not_below_the_minimum():
    result = wall_options(2.1, 48.3, standard_walls=ROWS)
    listed = choose_wall(result, MANUAL, 3.6)
    assert listed.listed and listed.standard == 'ISO 4200'
    free = choose_wall(result, MANUAL, 4.2)
    assert not free.listed and free.standard == '' and free.inside_diameter_mm == pytest.approx(48.3 - 8.4)
    assert choose_wall(result, MANUAL, 2.1).margin_mm == pytest.approx(0.0)  # exactly the minimum


@pytest.mark.parametrize('manual,code', [(None, 'required'), (0, 'greater_than_zero'), (-1, 'greater_than_zero'),
                                          (float('nan'), 'valid_number'), (float('inf'), 'valid_number'),
                                          (2.0, 'wall_below_minimum'), (24.15, 'wall_exceeds_outside'),
                                          (30.0, 'wall_exceeds_outside')])
def test_manual_wall_rejects_invalid_values_with_semantic_codes(manual, code):
    result = wall_options(2.1, 48.3, standard_walls=ROWS)
    with pytest.raises(ValidationError) as caught:
        choose_wall(result, MANUAL, manual)
    assert caught.value.issue.code == code


def test_below_minimum_error_quotes_the_minimum_rounded_up():
    result = wall_options(2.7634, 48.3, standard_walls=ROWS)
    with pytest.raises(ValidationError) as caught:
        choose_wall(result, MANUAL, 2.76)  # would be accepted if the quoted minimum were rounded down
    assert caught.value.issue.params == {'minimum': 2.77}
    assert round_up_2(2.77) == 2.77 and round_up_2(2.7701) == 2.78


def test_unknown_mode_is_rejected():
    with pytest.raises(ValidationError):
        choose_wall(wall_options(2.1, 48.3, standard_walls=ROWS), 'OTHER')


def test_options_round_trip_through_saved_state():
    result = wall_options(2.1, 48.3, floor_mm=2.0, standard_walls=ROWS)
    assert WallOptions.from_dict(result.to_dict()) == result


@pytest.fixture
def service(material_service, pipe_size_service, engineering_constant_service):
    return PipeDesignService(material_service, pipe_size_service, engineering_constant_service)


def test_service_lists_library_walls_of_the_selected_standard_for_the_outside_diameter(service, pipe_size_service):
    result = service.wall_options(2.2, 88.9, standard_code='EN_10220')
    library = sorted({s.wall_thickness_mm for s in pipe_size_service.get_pipe_sizes_for_standard('EN_10220')
                      if abs(s.outside_diameter_mm - 88.9) <= 0.05 and s.wall_thickness_mm >= 2.2})
    assert [o.wall_mm for o in result.options] == library[:3]
    assert all(o.inside_diameter_mm == pytest.approx(88.9 - 2 * o.wall_mm) for o in result.options)
    assert result.floor_mm is None


def test_service_without_matching_outside_diameter_offers_nothing(service):
    assert service.wall_options(2.2, 90.0, standard_code='EN_10220').options == ()


def test_service_cuni_uses_only_the_eemua_series_and_never_the_library(service):
    result = service.wall_options(1.0, 88.9, designation='CW352H', family='seawater', design_pressure_bar=10.0)
    assert [o.wall_mm for o in result.options] == [2.5]  # EEMUA 234/1 16 bar: 88.9 mm -> 2.5 mm
    assert 'EEMUA' in result.options[0].standard
    assert result.floor_mm == 2.0  # TL Table 8.7, copper alloy, 88.9-108 mm
    assert result.minimum_mm == 2.0
    off_table = service.wall_options(1.0, 90.0, designation='CW352H', family='seawater', design_pressure_bar=10.0)
    assert off_table.options == ()  # not in the CuNi table; the steel library is not used for CuNi
    at_18_bar = service.wall_options(1.0, 88.9, designation='CW352H', family='seawater', design_pressure_bar=18.0)
    assert ['20 bar' in o.standard for o in at_18_bar.options] == [True]
    assert service.wall_options(1.0, 88.9, designation='CW352H', family='seawater', design_pressure_bar=21.0).options == ()


def test_service_stainless_uses_the_iso_4200_rows(service):
    result = service.wall_options(2.2, 88.9, designation='316L', family='seawater', design_pressure_bar=10.0)
    assert [o.wall_mm for o in result.options] == [2.3, 2.9, 3.2]
    assert result.options[0].standard == 'ISO 4200:1991' and result.floor_mm == 2.0


def _state(wall_choice=None, nominal=3.0):
    return {'wall_result': {'final_wall_thickness_mm': 2.0}, 'fields': {'da': '88,9'},
            'wall_standard_basis': {'nominal_wall_mm': nominal, 'nominal_standard': 'ISO 4200:1991'},
            **({'wall_choice': wall_choice} if wall_choice is not None else {})}


def test_adapter_prefers_the_users_final_wall_over_the_table_nominal():
    from services import discharge_source_adapter as adapter

    class Selection:
        selected_standard_id = uuid4()
        selected_standard_code = 'EN_10220'
        flow_rate_m3_h = 100.0

    import dataclasses

    @dataclasses.dataclass
    class Fake(Selection):
        selected_pipe: object = None
        actual_velocity_m_s: float = 0.0

    base = Fake()
    chosen = adapter.apply_recommended_wall(base, _state({'mode': 'MANUAL', 'wall_mm': 4.5, 'inside_diameter_mm': 79.9}))
    assert chosen.selected_pipe.wall_thickness_mm == 4.5
    assert chosen.selected_pipe.inside_diameter_mm == pytest.approx(88.9 - 9.0)
    assert chosen.actual_velocity_m_s == pytest.approx(100.0 / 3600 / (math.pi / 4 * 0.0799 ** 2))
    fallback = adapter.apply_recommended_wall(base, _state())
    assert fallback.selected_pipe.wall_thickness_mm == 3.0  # no user choice: the table nominal as before
    skipped = adapter.apply_recommended_wall(base, _state({'mode': 'RECOMMENDED', 'wall_mm': None}, nominal=None))
    assert skipped.selected_pipe.wall_thickness_mm == _state()['wall_result']['final_wall_thickness_mm']  # no standard wall: the calculated minimum


def _wall_snapshot(choice):
    from dataclasses import asdict
    from engineering.module_registry import ModuleCode
    from engineering.pipe_design.calculator import PipeDesignCalculator
    from engineering.pipe_design.models import PipeDesignCalculationResult, WallThicknessInput
    from engineering.snapshots.builders import build_snapshot
    from engineering.system_context import SystemContext
    wall_input = WallThicknessInput(88.9, 10.0, 235.0, 1.8, 1.0, 1.0)
    result = PipeDesignCalculationResult(wall_thickness=PipeDesignCalculator().calculate_wall_thickness(wall_input),
                                         trace={'wall_input': asdict(wall_input), 'bend_state': wall_input.bend_state.value})
    if choice is not None:
        result.trace['wall_choice'] = choice
    return build_snapshot(ModuleCode.PIPE_DESIGN, 'wall', result, context=SystemContext())


@pytest.mark.parametrize('language,mode,note', [('tr', 'Önerilen', None), ('en', 'Recommended', None),
                                                ('tr', 'Manuel', 'Manuel değer standart listede yok.'),
                                                ('en', 'Manual', 'Manual value is not in the standard list.')])
def test_report_shows_how_the_wall_was_chosen(language, mode, note):
    from reporting.models import adapt_snapshot
    key = 'RECOMMENDED' if mode in ('Önerilen', 'Recommended') else 'MANUAL'
    frozen = {'wall_choice_mode': key, **({'wall_choice_note': 'wall.choice.report_unlisted'} if note else {})}
    report = adapt_snapshot(_wall_snapshot(frozen), language)
    rows = {(row.label, row.value) for row in report.selections}
    label = 'Et kalınlığı seçimi' if language == 'tr' else 'Wall thickness selection'
    assert (label, mode) in rows
    note_label = 'Seçim notu' if language == 'tr' else 'Selection note'
    assert ((note_label, note) in rows) is bool(note)
    assert not any(row.label == note_label for row in report.selections) or bool(note)


def test_report_without_a_choice_has_no_selection_rows():
    from reporting.models import adapt_snapshot
    report = adapt_snapshot(_wall_snapshot(None), 'tr')
    assert not any(row.label in ('Et kalınlığı seçimi', 'Seçim notu') for row in report.selections)


def _wall_dict(final_mm):
    """A complete serialized wall result whose final (required) wall is ``final_mm``."""
    from engineering.pipe_design.calculator import PipeDesignCalculator
    from engineering.pipe_design.models import WallThicknessInput
    data = PipeDesignCalculator().calculate_wall_thickness(WallThicknessInput(88.9, 10.0, 235.0, 1.8, 1.0, 1.0)).to_dict()
    data['final_wall_thickness_mm'] = final_mm
    return data


class _Var:
    def __init__(self):
        self.value = ''

    def set(self, value):
        self.value = value

    def get(self):
        return self.value


class _FakePage:
    """Just what the controller needs from PipeDesignPage; no Tk."""

    def __init__(self, service, wall_mm=2.2, outside='88,9'):
        from i18n.translator import Translator
        self._service = service
        self._translate = Translator('tr').translate
        self._wall_result = _wall_dict(wall_mm)
        self._fields = {'da': outside, 'pc': '16', 'q': '', 'v': ''}
        self._material, self._material_ids = _Var(), {}
        self._message = _Var()
        self._wall_standard_basis = self._wall_stress_basis = {}
        self.published, self.summaries, self.snapshots, self.dirty = 0, 0, [], 0
        self._snapshot_listener = lambda stage, result, selection, findings: self.snapshots.append((stage, result))

    def _t(self, key, **kwargs):
        return self._translate(key, **kwargs)

    def _translator_proxy(self):
        return type('Proxy', (), {'translate': self._translate})()

    def _number(self, key):
        from engineering.input_parsing import parse_engineering_float
        return parse_engineering_float(self._fields[key], field_name=key, field_key='field.flow_rate')

    def _using_library_source(self):
        return False

    def _selected_pipe_standard_code(self):
        return 'EN_10220'

    def _notify_pipe_selection(self):
        self.published += 1

    def _update_wall_summary(self):
        self.summaries += 1

    def _refresh_formula_panel(self):
        pass

    def _mark_dirty(self):
        self.dirty += 1


@pytest.fixture
def page_and_controller(service):
    from ui.pages.pipe_wall_choice import WallChoiceController
    page = _FakePage(service)
    controller = WallChoiceController(page)
    page._wall_choices = controller
    controller.prepare()
    return page, controller


def test_controller_defaults_to_the_recommended_wall_and_freezes_it_in_the_trace(page_and_controller):
    page, controller = page_and_controller
    assert [o.wall_mm for o in controller.options.options] == [3.2, 3.6, 4.0]
    assert controller.choice.wall_mm == 3.2 and controller.choice.mode == RECOMMENDED
    assert controller.calculation_result().trace['wall_choice'] == {'wall_choice_mode': RECOMMENDED}
    saved = controller.export()
    assert saved['wall_choice']['wall_mm'] == 3.2 and saved['wall_choice_mode'] == RECOMMENDED
    assert page.published == 0 and page.snapshots == []  # calculating publishes through the page itself


def test_manual_wall_is_applied_explicitly_published_and_recorded(page_and_controller):
    page, controller = page_and_controller
    controller.on_mode(MANUAL)
    assert controller.choice.wall_mm == 3.2 and page.published == 0  # opening the entry changes nothing
    controller.on_apply('4,5')  # decimal comma, not in the library list
    assert (controller.choice.mode, controller.choice.wall_mm, controller.choice.listed) == (MANUAL, 4.5, False)
    assert page.published == 1 and [stage for stage, _ in page.snapshots] == ['wall'] and page.dirty == 1
    assert page.snapshots[0][1].trace['wall_choice'] == {'wall_choice_mode': MANUAL,
                                                         'wall_choice_note': 'wall.choice.report_unlisted'}
    assert controller.export()['wall_choice']['wall_mm'] == 4.5 and controller.export()['wall_manual_mm'] == 4.5
    controller.on_apply('3.6')  # a listed value typed by hand: no note
    assert controller.choice.listed and 'wall_choice_note' not in page.snapshots[-1][1].trace['wall_choice']
    controller.on_mode(RECOMMENDED)
    assert controller.choice.wall_mm == 3.2 and controller.manual_mm is None and page.published == 3


@pytest.mark.parametrize('text,fragment', [('2', 'en az 2,20 mm'), ('abc', 'geçerli bir sayı'), ('', 'gereklidir'),
                                           ('0', 'sıfırdan büyük'), ('45', 'dış çapın yarısından')])
def test_invalid_manual_wall_shows_a_message_and_changes_nothing(page_and_controller, text, fragment):
    page, controller = page_and_controller
    controller.on_mode(MANUAL)
    controller.on_apply(text)
    assert fragment in controller.error
    assert controller.choice.wall_mm == 3.2 and controller.mode == RECOMMENDED
    assert page.published == 0 and page.snapshots == []


def test_recalculation_keeps_a_still_valid_manual_wall_and_reverts_an_invalid_one(page_and_controller):
    page, controller = page_and_controller
    controller.on_apply('4,5')
    page._wall_result = _wall_dict(3.0)  # new minimum, manual 4,5 still adequate
    controller.prepare()
    assert controller.choice.mode == MANUAL and controller.choice.wall_mm == 4.5 and controller.notice == ''
    page._wall_result = _wall_dict(5.5)  # new minimum above the manual value
    controller.prepare()
    assert controller.choice.mode == RECOMMENDED and controller.choice.wall_mm == 5.6
    assert 'önerilen değere dönüldü' in controller.notice


def test_saved_state_restores_the_choice_and_old_projects_get_options(page_and_controller, service):
    from ui.pages.pipe_wall_choice import WallChoiceController
    page, controller = page_and_controller
    controller.on_apply('4,5')
    saved = controller.export()
    reopened = WallChoiceController(_FakePage(service))
    reopened.load(saved)
    assert reopened.options == controller.options and reopened.choice == controller.choice
    old = WallChoiceController(_FakePage(service))
    old.load({})  # a project saved before wall selection existed
    assert old.options is not None and old.choice.wall_mm == 3.2
    nothing = WallChoiceController(_FakePage(service))
    nothing._page._wall_result = {}
    nothing.load({})
    assert nothing.options is None and nothing.choice is None


def test_cleared_result_drops_options_but_keeps_the_manual_preference(page_and_controller):
    page, controller = page_and_controller
    controller.on_apply('4,5')
    controller.invalidate()
    assert controller.options is None and controller.choice is None and controller.mode == MANUAL
    controller.reset()
    assert controller.mode == RECOMMENDED and controller.manual_mm is None
