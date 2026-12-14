"""The example project: values, naming, order of work and failure handling (a display-free check)."""
from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import MagicMock

import pytest

from engineering.transfer_pump.discharge_scenario import calculate_discharge_115
from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from ui import example_project as example
from ui.example_project import ExampleProject, ExampleReport, loss_items, unique_name
from ui.pages import discharge_head_loss_page, suction_npsh_page, transfer_pump_design
from ui.widgets import transfer_discharge_scenario
from ui.widgets.inline_validation import find_issue


# --- values -----------------------------------------------------------------------------------------------------

def test_loss_rows_use_the_factory_components_and_the_approved_counts() -> None:
    discharge = list(loss_items(example.DISCHARGE_LOSSES).values())
    assert [(item.name, item.quantity, item.k_coefficient) for item in discharge] == [
        ("90° Dirsek (r = 2D)", 6, 0.50), ("Kelebek Valf", 2, 2.15), ("T Bağlantı", 1, 0.70)]
    assert sum(item.subtotal_k for item in discharge) == pytest.approx(8.0)
    suction = list(loss_items(example.SUCTION_LOSSES).values())
    assert [(item.quantity, item.k_coefficient) for item in suction] == [(2, 0.50), (1, 2.15)]


def test_every_typed_value_passes_the_inline_rules_of_its_page() -> None:
    def accepted(values, rules, unchecked=()):
        for key, text in values.items():
            if key in unchecked:
                continue
            assert find_issue(text, rules[key]) is None, (key, text)
    accepted(example.TRANSFER_DESIGN, transfer_pump_design.INPUT_RULES)
    accepted(example.TRANSFER_115, transfer_discharge_scenario.INPUT_RULES)
    accepted(example.DISCHARGE_FIELDS, discharge_head_loss_page.INPUT_RULES, unchecked=("fluid_density",))  # density has no rule here
    accepted(example.SUCTION_FIELDS, suction_npsh_page.INPUT_RULES)


def test_the_fluid_is_typed_the_way_a_person_does_because_the_program_never_fills_it() -> None:
    """The hand test showed an empty viscosity (the library only gives a range), so Basma and Emme type both values."""
    assert (example.DISCHARGE_FIELDS["nu"], example.DISCHARGE_FIELDS["fluid_density"]) == ("3,0", "838")
    assert (example.SUCTION_FIELDS["viscosity"], example.SUCTION_FIELDS["density"]) == ("3,0", "838")
    assert example.FLUID_UNITS == {"viscosity": "cSt"}


def test_the_transfer_numbers_tell_the_story_the_description_promises() -> None:
    volume, hours = float(example.TRANSFER_DESIGN["volume"]), float(example.TRANSFER_DESIGN["target_time"])
    assert volume / hours == pytest.approx(float(example.PIPE_FIELDS["q"].replace(",", ".")))  # same 120 m3/h as the pipe
    result = calculate_discharge_115(float(example.TRANSFER_115["volume"]), float(example.TRANSFER_115["nominal"]))
    assert result.scenario_flow_m3_h == pytest.approx(138.0)


def test_the_example_is_labelled_as_demonstration_data_in_both_languages() -> None:
    for catalogue in (TR, EN):
        assert catalogue[example.NAME_KEY] and catalogue[example.DESCRIPTION_KEY]
        assert "{tabs}" in catalogue["example.project.partial"]
    assert "gerçek gemi verisi değildir" in TR[example.DESCRIPTION_KEY]
    assert set(example.TAB_TITLE_KEYS) == set(example.TAB_ORDER)
    for key in example.TAB_TITLE_KEYS.values():
        assert key in TR and key in EN


# --- naming ---------------------------------------------------------------------------------------------------

def test_a_taken_name_gets_the_next_free_number() -> None:
    assert unique_name("Örnek proje", set()) == "Örnek proje"
    assert unique_name("Örnek proje", {"Örnek proje"}) == "Örnek proje (2)"
    assert unique_name("Örnek proje", {"Örnek proje", "örnek PROJE (2)"}) == "Örnek proje (3)"
    assert unique_name("Örnek proje", {"Başka"}) == "Örnek proje"


# --- the run ----------------------------------------------------------------------------------------------------

class Window:
    def __init__(self, existing=(), create_ok=True, save_ok=True, controller=True):
        self.events = []
        self._project_persistence_service = SimpleNamespace(get_all_projects=lambda: [SimpleNamespace(display_name=n) for n in existing])
        self._engineering_context_controller = SimpleNamespace(apply=lambda context: self.events.append(("apply", context)),
            catalog=SimpleNamespace(project_fluids=lambda family: [SimpleNamespace(
                id=uuid4(), code="F76", name_tr="NATO F-76", name_en="NATO F-76")])) if controller else None
        self._page_host = SimpleNamespace(_page_keys={k: f"tab-{k}" for k in example.TAB_ORDER},
                                          select=lambda tab: self.events.append(("tab", tab)))
        self._root = SimpleNamespace(update_idletasks=lambda: None)
        self._pages = {k: object() for k in example.TAB_ORDER}
        self._create_ok, self._save_ok = create_ok, save_ok

    def _translate(self, key):
        return TR[key]

    def _create_project(self, name, description, notes, family):
        self.events.append(("create", name, description, notes, family))
        return self._create_ok

    def _save_project(self):
        self.events.append(("save",))
        return self._save_ok


def builder(window, fail=()):
    run = ExampleProject(window)
    for key, method in (("pipe_design", "_fill_pipe"), ("transfer_pump", "_fill_transfer"),
                        ("discharge_head_loss", "_fill_discharge"), ("suction_npsh", "_fill_suction")):
        def fill(key=key):
            window.events.append(("fill", key))
            if key in fail:
                raise RuntimeError("boom")
        setattr(run, method, fill)
    return run


def kinds(window):
    return [event[0] if event[0] != "fill" else f"fill:{event[1]}" for event in window.events if event[0] != "tab"]


def test_the_project_is_created_with_f76_then_the_four_tabs_are_filled_in_order_and_saved_last() -> None:
    window = Window()
    report = builder(window).build()
    assert kinds(window) == ["create", "apply", "fill:pipe_design", "fill:transfer_pump", "fill:discharge_head_loss",
                             "fill:suction_npsh", "save"]
    assert window.events[0] == ("create", "Örnek proje", TR[example.DESCRIPTION_KEY], "", "fuel")
    context = next(event[1] for event in window.events if event[0] == "apply")
    assert context.fluid.code == "F76"
    assert report.complete and report.name == "Örnek proje"


def test_each_tab_is_opened_before_it_is_filled_and_the_first_tab_is_shown_at_the_end() -> None:
    window = Window()
    builder(window).build()
    tabs = [event[1] for event in window.events if event[0] == "tab"]
    assert tabs == [f"tab-{key}" for key in example.TAB_ORDER] + ["tab-pipe_design"]


def test_a_failing_tab_is_reported_and_the_others_are_still_filled_and_saved() -> None:
    window = Window()
    report = builder(window, fail=("transfer_pump", "suction_npsh")).build()
    assert report.failed == ["transfer_pump", "suction_npsh"] and report.created and report.saved and not report.complete
    assert kinds(window)[-1] == "save" and "fill:discharge_head_loss" in kinds(window)


def test_the_name_avoids_an_existing_project() -> None:
    window = Window(existing=("Örnek proje", "Örnek proje (2)"))
    assert builder(window).build().name == "Örnek proje (3)"
    assert window.events[0][1] == "Örnek proje (3)"


def test_nothing_is_filled_when_the_project_cannot_be_created() -> None:
    window = Window(create_ok=False)
    report = builder(window).build()
    assert report.failed == ["project"] and not report.created
    assert kinds(window) == ["create"]


def test_without_a_context_controller_the_project_is_still_filled() -> None:
    window = Window(controller=False)
    report = builder(window).build()
    assert "apply" not in kinds(window) and report.complete


def test_a_save_that_does_not_happen_is_not_called_complete() -> None:
    window = Window(save_ok=False)
    report = builder(window).build()
    assert report.created and not report.saved and not report.complete


# --- what each tab is asked to do --------------------------------------------------------------------------------

class Var:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def hydraulic_page(fields, last_attr, linked=True):
    log = []
    panel = SimpleNamespace(_mode_box=SimpleNamespace(current=lambda index: log.append(("mode", index))),
                            _choose_mode=lambda: log.append(("choose",)))
    page = SimpleNamespace(_pipe_source_panel=panel, _workflow=SimpleNamespace(pipe_fields_readonly=linked),
        _fields={key: Var() for key in fields}, _material_ids={"AISI 316L (X)": 1, "Other": 2}, _material=Var(),
        _load_selected_roughness=lambda: log.append(("roughness", page._material.get())), _items={"old": 1},
        _pressure_unit=Var(), _vapour_unit=Var(), _viscosity_unit=Var(), log=log)
    setattr(page, last_attr, None)
    return page


def test_discharge_links_the_pipe_source_types_its_values_and_calculates_with_the_library_roughness() -> None:
    page = hydraulic_page(("l", "h", "d", "q", "k", "nu", "fluid_density"), "_last_result")
    page._refresh = lambda: page.log.append(("refresh",))
    page._invalidate_result = lambda: page.log.append(("invalidate",))
    page._result_summary = Var("summary")
    def calculate():
        page.log.append(("calculate",))
        page._last_result = object()
    page._calculate = calculate
    window = Window(); window._pages["discharge_head_loss"] = page
    ExampleProject(window)._fill_discharge()
    assert page.log[:2] == [("mode", 1), ("choose",)]
    assert (page._fields["l"].get(), page._fields["h"].get()) == ("85", "12")
    assert (page._fields["nu"].get(), page._fields["fluid_density"].get(), page._viscosity_unit.get()) == ("3,0", "838", "cSt")
    assert ("roughness", "AISI 316L (X)") in page.log and page.log[-1] == ("calculate",)
    assert [item.quantity for item in page._items.values()] == [6, 2, 1]  # the old row was replaced


def test_a_pipe_source_that_does_not_link_is_a_failure_not_a_silent_manual_value() -> None:
    page = hydraulic_page(("l", "h"), "_last_result", linked=False)
    window = Window(); window._pages["discharge_head_loss"] = page
    with pytest.raises(RuntimeError):
        ExampleProject(window)._fill_discharge()


def test_suction_sets_units_values_losses_and_calculates_everything_once() -> None:
    page = hydraulic_page(("length", "height", "pressure", "vapour", "diameter", "flow", "roughness", "viscosity", "density"), "_last_loss")
    page._refresh_losses = lambda: page.log.append(("refresh",))
    page._invalidate_hydraulics = lambda force=False: page.log.append(("invalidate", force))
    def calculate_all():
        page.log.append(("calculate",))
        page._last_loss = object()
        page._last_enpy = object()
    page._calculate_all = calculate_all
    window = Window(); window._pages["suction_npsh"] = page
    ExampleProject(window)._fill_suction()
    assert (page._pressure_unit.get(), page._vapour_unit.get(), page._viscosity_unit.get()) == ("bar", "Pa", "cSt")
    assert [page._fields[k].get() for k in ("length", "height", "pressure", "vapour", "viscosity", "density")] == [
        "12", "1,5", "1,013", "100", "3,0", "838"]
    assert page.log[-1] == ("calculate",) and page.log.count(("calculate",)) == 1
    assert [item.quantity for item in page._items.values()] == [2, 1]
    del page._last_enpy
    page._calculate_all = lambda: setattr(page, "_last_loss", object())  # the loss works but ENPY does not
    with pytest.raises(RuntimeError, match="ENPY"):
        ExampleProject(window)._fill_suction()


def test_transfer_fills_the_design_and_the_115_block_and_reports_an_empty_result() -> None:
    panel = SimpleNamespace(_fields={"volume": Var(), "target_time": Var()}, _error=Var("no"), calculate=MagicMock())
    scenario = SimpleNamespace(fields={"volume": Var(), "nominal": Var()}, result=None, message=Var("none"), calculate=MagicMock())
    page = SimpleNamespace(_design_panel=panel, _discharge_115=scenario)
    window = Window(); window._pages["transfer_pump"] = page
    with pytest.raises(RuntimeError):  # the design panel produced no result
        ExampleProject(window)._fill_transfer()
    panel._last_result = object()
    with pytest.raises(RuntimeError):  # the 115 block produced no result
        ExampleProject(window)._fill_transfer()
    scenario.result = object()
    ExampleProject(window)._fill_transfer()
    assert [panel._fields[k].get() for k in ("volume", "target_time")] == ["480", "4"]
    assert [scenario.fields[k].get() for k in ("volume", "nominal")] == ["480", "120"]


def test_pipe_design_uses_the_library_material_and_the_manual_worked_example() -> None:
    log = []
    page = SimpleNamespace(_source_box=SimpleNamespace(current=lambda index: log.append(("source", index))),
        _set_source_mode=lambda: log.append(("mode",)), _material_ids={"AISI 316L (X)": 1}, _material=Var(),
        _load_selected_material=lambda: log.append(("load", page._material.get())),
        _fields={k: Var() for k in example.PIPE_FIELDS}, _calculate_diameter=lambda: log.append(("diameter",)),
        _select_bend_mode=lambda code, preserve_manual: log.append(("bend", code, preserve_manual)),
        _wall_result={}, _message=Var("message"))
    def wall():
        log.append(("wall",))
        page._wall_result = {"ok": 1}
    page._calculate_wall = wall
    window = Window(); window._pages["pipe_design"] = page
    ExampleProject(window)._fill_pipe()
    assert log == [("source", 0), ("mode",), ("load", "AISI 316L (X)"), ("diameter",), ("bend", "D3", False), ("wall",)]
    assert {k: v.get() for k, v in page._fields.items()} == example.PIPE_FIELDS
    page._material_ids = {"Other": 1}
    with pytest.raises(LookupError):
        ExampleProject(window)._fill_pipe()


def test_the_report_is_complete_only_when_everything_worked() -> None:
    assert ExampleReport("x", True, True, []).complete
    assert not ExampleReport("x", True, True, ["pipe_design"]).complete
    assert not ExampleReport("x", True, False, []).complete
    assert not ExampleReport().complete


# --- the entry points -------------------------------------------------------------------------------------------

def window_for_command(resolved=True):
    messages = []
    fake = SimpleNamespace(_resolve_unsaved_changes=lambda: resolved, _translate=lambda key, **kw: TR[key].format(**kw) if kw else TR[key],
                           _root=object(), _status_bar=SimpleNamespace(set_message=lambda text: messages.append(("status", text))))
    return fake, messages


def run_command(monkeypatch, fake, report=None, error=None):
    from ui import main_window
    shown = []
    monkeypatch.setattr(main_window.messagebox, "showwarning", lambda title, text, **kw: shown.append(("warning", text)))
    monkeypatch.setattr(main_window.messagebox, "showerror", lambda title, text, **kw: shown.append(("error", text)))
    built = []
    class Fake:
        def __init__(self, window):
            built.append(window)
        def build(self):
            if error:
                raise error
            return report
    import importlib
    # The command imports "ui.example_project" at call time; patch exactly the module object it will find.
    monkeypatch.setattr(importlib.import_module("ui.example_project"), "ExampleProject", Fake)
    main_window.MainWindow._open_example_project(fake)
    return shown, built


def test_the_command_does_nothing_when_an_unsaved_change_is_kept(monkeypatch) -> None:
    fake, _ = window_for_command(resolved=False)
    shown, built = run_command(monkeypatch, fake, report=ExampleReport("x", True, True, []))
    assert shown == [] and built == []


def test_the_command_says_when_the_example_is_ready(monkeypatch) -> None:
    fake, messages = window_for_command()
    shown, _ = run_command(monkeypatch, fake, report=ExampleReport("x", True, True, []))
    assert shown == [] and messages == [("status", TR["example.project.ready"])]


def test_the_command_names_the_tabs_that_could_not_be_filled(monkeypatch) -> None:
    fake, messages = window_for_command()
    shown, _ = run_command(monkeypatch, fake, report=ExampleReport("x", True, True, ["suction_npsh", "transfer_pump"]))
    assert shown == [("warning", TR["example.project.partial"].format(tabs=f"{TR['page.suction.tab']}, {TR['page.transfer.tab']}"))]
    assert messages == []


def test_an_unexpected_failure_is_a_message_not_a_crash(monkeypatch) -> None:
    fake, _ = window_for_command()
    shown, _ = run_command(monkeypatch, fake, error=RuntimeError("boom"))
    assert shown == [("error", TR["validation.unexpected_error"])]


def test_the_file_menu_lists_the_example_before_the_separator_and_exit() -> None:
    import re
    from pathlib import Path
    from ui.main_window import FILE_MENU_INDEX
    source = (Path(__file__).resolve().parents[1] / "ui" / "main_window.py").read_text(encoding="utf-8")
    body = source.split("def _create_menu_bar", 1)[1].split("menu_bar.add_cascade(label=self._translate(\"menu.file\")", 1)[0]
    items = re.findall(r"self\._file_menu\.(add_command|add_separator)\(", body)
    assert items.index("add_separator") == FILE_MENU_INDEX["example"] + 1 == FILE_MENU_INDEX["exit"] - 1
    assert len(items) == FILE_MENU_INDEX["exit"] + 1
    assert "menu.file.open_example" in body and "command=self._open_example_project" in body


def test_the_empty_state_can_offer_one_action_and_reuses_its_button() -> None:
    from unittest.mock import patch
    from ui.widgets.engineering_components import EmptyState
    if not isinstance(EmptyState, type) or not hasattr(EmptyState, "set_action"):
        pytest.skip("widget classes are mocked without a display")
    state = EmptyState.__new__(EmptyState)
    state._action = None
    state.grid_calls = []
    with patch("ui.widgets.engineering_components.ttk.Button") as button:
        first, second = MagicMock(), MagicMock()
        state.set_action("A", first)
        state.set_action("B", second)
    assert button.call_count == 1
    assert button.return_value.configure.call_args_list[-1].kwargs == {"text": "B", "command": second}
