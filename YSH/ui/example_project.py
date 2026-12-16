"""A demonstration project that fills all four calculation tabs, so a new person sees a finished chain at once.

It uses only what a person could do by hand: create a project (with F-76 as its fluid, like the New Project dialog),
type values, calculate, link Basma and Emme to the Pipe Design result, and save. Nothing here changes a formula or
a library. Each tab is filled on its own: one that fails is reported and the others still carry their values.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from uuid import uuid4

from core.factory_defaults import FACTORY_LOSS_COMPONENTS
from core.local_loss_item import LocalLossItem

LOGGER = logging.getLogger(__name__)

NAME_KEY = "example.project.name"
DESCRIPTION_KEY = "example.project.description"
FAMILY = "fuel"
FLUID_CODE = "F76"

# Values for demonstration only (the project description says so); they follow the user guide's worked examples.
PIPE_FIELDS = {"q": "120", "v": "2,0", "da": "168,3", "pc": "16", "sf": "1,8", "wf": "1,0", "c": "1"}
PIPE_MATERIAL = "316L"
PIPE_BEND_MODE = "D3"
TRANSFER_DESIGN = {"volume": "480", "target_time": "4"}
TRANSFER_115 = {"volume": "480", "nominal": "120"}
# The program never fills density or viscosity from the library (it only shows the recorded range), so the example
# types them the way a person does: F-76 at 838 kg/m3 (the default of its 800-876 range) and 3,0 cSt.
FLUID_UNITS = {"viscosity": "cSt"}
DISCHARGE_FIELDS = {"l": "85", "h": "12", "nu": "3,0", "fluid_density": "838"}
DISCHARGE_LOSSES = (("elbow_90", 6), ("butterfly_valve", 2), ("tee", 1))
SUCTION_FIELDS = {"length": "12", "height": "1,5", "pressure": "1,013", "vapour": "100", "viscosity": "3,0", "density": "838"}
SUCTION_UNITS = {"pressure": "bar", "vapour": "Pa"}
SUCTION_LOSSES = (("elbow_90", 2), ("butterfly_valve", 1))

TAB_ORDER = ("pipe_design", "transfer_pump", "discharge_head_loss", "suction_npsh")
TAB_TITLE_KEYS = {"pipe_design": "page.pipe.tab", "transfer_pump": "page.transfer.tab",
                  "discharge_head_loss": "page.discharge.tab", "suction_npsh": "page.suction.tab"}


@dataclass(slots=True)
class ExampleReport:
    """What happened: the project name, whether it exists, and the tabs that could not be filled."""
    name: str = ""
    created: bool = False
    saved: bool = False
    failed: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return self.created and self.saved and not self.failed


def loss_items(selection: tuple[tuple[str, int], ...]) -> dict[str, LocalLossItem]:
    """Local-loss rows built from the factory components (name and K as the library lists them)."""
    components = {component.key: component for component in FACTORY_LOSS_COMPONENTS}
    return {str(uuid4()): LocalLossItem(components[key].name, quantity, components[key].k_coefficient)
            for key, quantity in selection}


def unique_name(base: str, taken: set[str]) -> str:
    """``base``, or ``base (2)``, ``base (3)`` ... when the name is already used (case-insensitive)."""
    used = {name.casefold() for name in taken}
    if base.casefold() not in used:
        return base
    number = 2
    while f"{base} ({number})".casefold() in used:
        number += 1
    return f"{base} ({number})"


class ExampleProject:
    """Create and fill the example project in the main window."""

    def __init__(self, window: object) -> None:
        self._window = window
        self._failed: list[str] = []

    # --- naming -------------------------------------------------------------------------------------------------
    def _translate(self, key: str) -> str:
        return self._window._translate(key)

    def _taken_names(self) -> set[str]:
        service = getattr(self._window, "_project_persistence_service", None)
        names: set[str] = set()
        for project in service.get_all_projects() if service is not None else ():
            names.add(str(project.display_name))
        return names

    def name(self) -> str:
        return unique_name(self._translate(NAME_KEY), self._taken_names())

    # --- the whole run ------------------------------------------------------------------------------------------
    def build(self) -> ExampleReport:
        window = self._window
        report = ExampleReport(name=self.name())
        if getattr(window, "_project_persistence_service", None) is None:
            report.failed.append("project")
            return report
        context = self._fluid_context()
        if not window._create_project(report.name, self._translate(DESCRIPTION_KEY), "", FAMILY):
            report.failed.append("project")
            return report
        report.created = True
        controller = getattr(window, "_engineering_context_controller", None)
        if context is not None and controller is not None:
            self._step("context", lambda: controller.apply(context))
        for key, fill in (("pipe_design", self._fill_pipe), ("transfer_pump", self._fill_transfer),
                          ("discharge_head_loss", self._fill_discharge), ("suction_npsh", self._fill_suction)):
            self._step(key, lambda key=key, fill=fill: (self._open_tab(key), fill()))
        adopt = getattr(controller, "adopt_page_material", None)
        if adopt is not None:  # the material chosen on the tabs becomes the project's material too (Proje Ayarları)
            self._step("project", adopt)
        self._open_tab(TAB_ORDER[0])
        report.saved = bool(window._save_project())
        report.failed = list(self._failed)
        return report

    def _step(self, key: str, action: Callable[[], object]) -> None:
        try:
            action()
        except Exception:
            LOGGER.exception("Example project: %s could not be filled", key)
            self._failed.append(key)

    def _page(self, key: str) -> object:
        return self._window._pages[key]

    def _open_tab(self, key: str) -> None:
        host = self._window._page_host
        tab = host._page_keys.get(key)
        if tab is not None:
            host.select(tab)
            self._window._root.update_idletasks()

    def _fluid_context(self) -> object | None:
        """The project context with F-76, built like the New Project dialog builds it."""
        controller = getattr(self._window, "_engineering_context_controller", None)
        if controller is None:
            return None
        try:
            from engineering.system_context import ContextReference, SystemContext
            fluid = next(row for row in controller.catalog.project_fluids(FAMILY) if row.code == FLUID_CODE)
            return SystemContext().changed(fluid=ContextReference(
                id=fluid.id, code=fluid.code, name_tr=fluid.name_tr, name_en=fluid.name_en))
        except Exception:
            LOGGER.exception("Example project: F-76 is not offered as a project fluid")
            return None

    # --- the four tabs ------------------------------------------------------------------------------------------
    def _fill_pipe(self) -> None:
        page = self._page("pipe_design")
        page._source_box.current(0)  # material library, not manual
        page._set_source_mode()
        label = next((text for text in page._material_ids if PIPE_MATERIAL in text), None)
        if label is None:
            raise LookupError(f"material {PIPE_MATERIAL} is not in the library")
        page._material.set(label)
        page._load_selected_material()
        for key in ("q", "v"):
            page._fields[key].set(PIPE_FIELDS[key])
        page._calculate_diameter()
        for key in ("da", "pc", "sf", "wf", "c"):
            page._fields[key].set(PIPE_FIELDS[key])
        page._select_bend_mode(PIPE_BEND_MODE, preserve_manual=False)
        page._calculate_wall()
        if not page._wall_result:
            raise RuntimeError(page._message.get())

    def _fill_transfer(self) -> None:
        page = self._page("transfer_pump")
        panel = page._design_panel
        for key, value in TRANSFER_DESIGN.items():
            panel._fields[key].set(value)
        panel.calculate()
        if getattr(panel, "_last_result", None) is None:
            raise RuntimeError(panel._error.get())
        scenario = page._discharge_115
        for key, value in TRANSFER_115.items():
            scenario.fields[key].set(value)
        scenario.calculate()
        if scenario.result is None:
            raise RuntimeError(scenario.message.get())

    def _link_pipe_source(self, page: object) -> None:
        """Take diameter and flow from the Pipe Design result, as a person does with the source choice."""
        panel = page._pipe_source_panel
        panel._mode_box.current(1)
        panel._choose_mode()
        if not page._workflow.pipe_fields_readonly:
            raise RuntimeError("the Pipe Design result could not be linked")

    def _use_library_roughness(self, page: object) -> None:
        label = next((text for text in page._material_ids if PIPE_MATERIAL in text), None)
        if label is None:
            raise LookupError(f"material {PIPE_MATERIAL} is not in the library")
        page._material.set(label)
        page._load_selected_roughness()

    def _fill_discharge(self) -> None:
        page = self._page("discharge_head_loss")
        self._link_pipe_source(page)
        for key, value in DISCHARGE_FIELDS.items():
            page._fields[key].set(value)
        page._viscosity_unit.set(FLUID_UNITS["viscosity"])
        self._use_library_roughness(page)
        page._items.clear()
        page._items.update(loss_items(DISCHARGE_LOSSES))
        page._refresh()
        page._invalidate_result()
        page._calculate()
        if getattr(page, "_last_result", None) is None:
            raise RuntimeError(page._result_summary.get())

    def _fill_suction(self) -> None:
        page = self._page("suction_npsh")
        self._link_pipe_source(page)
        for key, value in SUCTION_FIELDS.items():
            page._fields[key].set(value)
        page._pressure_unit.set(SUCTION_UNITS["pressure"])
        page._vapour_unit.set(SUCTION_UNITS["vapour"])
        page._viscosity_unit.set(FLUID_UNITS["viscosity"])
        self._use_library_roughness(page)
        page._items.clear()
        page._items.update(loss_items(SUCTION_LOSSES))
        page._refresh_losses()
        page._invalidate_hydraulics(force=True)
        page._calculate_all()
        if getattr(page, "_last_loss", None) is None:
            raise RuntimeError("the suction-line loss was not calculated")
        if getattr(page, "_last_enpy", None) is None:
            raise RuntimeError("ENPY was not calculated")
