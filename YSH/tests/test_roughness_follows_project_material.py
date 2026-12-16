"""Changing the project's pipe material moves a library-filled roughness (ε); a typed value is never overwritten.

Reported on the hand test of 57542cf: Proje Ayarları ST37 -> AISI 304L left ε at 0,045 in Emme and Basma
("Güncel Değil") because only density and viscosity have an update button. The controller is driven here with
plain page doubles so the test needs no Tk window.
"""
from types import SimpleNamespace

import pytest

from database.library_database import LibraryDatabase
from services.engineering_catalog_service import EngineeringCatalogService
from ui.engineering_context_controller import FIELD_MAP, EngineeringContextController

from .test_project_engineering_context import chosen


class Var:
    """The few StringVar methods the controller uses."""

    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def _page():
    page = SimpleNamespace(
        _fields={key: Var() for mapping in FIELD_MAP.values() for key in mapping.values()},
        _viscosity_unit=Var("cSt"), _material=Var(), _material_ids={}, _materials=None,
        _source_mode="material", _source=Var(), _roughness_source_mode="material", _roughness_source=Var(),
        _engineering_context_stale=False, _formula_steps=lambda: (),
    )
    page._set_source_mode = lambda reset_value=True: None
    page._load_materials = lambda: None
    page._set_roughness_source = lambda reset_value=True: None
    return page


@pytest.fixture
def setup(tmp_path):
    database = LibraryDatabase(tmp_path / "library.db")
    database.initialize()
    catalog = EngineeringCatalogService(database)
    pages = {module: _page() for module in FIELD_MAP}
    window = SimpleNamespace(_pages=pages, _system_context=None, _fire_workspace=None)
    window._apply_system_context = lambda context: setattr(window, "_system_context", context)
    window._locked_project_family = lambda: "fuel"
    window._translate = lambda key, **kwargs: key
    window._mark_workspace_dirty = lambda: None
    controller = object.__new__(EngineeringContextController)
    controller.window, controller.catalog = window, catalog
    controller.links, controller.step_cache, controller.suppress = {}, {}, False
    controller.module_contexts, controller._module_dialogs, controller.hydraulic_modules = {}, {}, set()
    return controller, catalog, pages


MODULES = tuple(FIELD_MAP)


def _epsilon(controller, module):
    return controller.read(module, "absolute_roughness")


def _type_epsilon(controller, pages, module, text):
    """What typing into the ε box does: the value changes and the page's write trace tells the controller."""
    pages[module]._fields[FIELD_MAP[module]["absolute_roughness"]].set(text)
    controller.edited(module, "absolute_roughness")


@pytest.mark.parametrize("module", MODULES)
def test_library_epsilon_moves_with_the_material(setup, module):
    controller, catalog, _pages = setup
    controller.apply(chosen(catalog, surface="CARBON_NEW"))
    assert _epsilon(controller, module) == .045
    controller.apply(chosen(catalog, surface="STAINLESS_NEW"))
    assert _epsilon(controller, module) == .015
    link = controller.links[module]["absolute_roughness"]
    assert link.status == "LINKED" and not link.stale
    controller.apply(chosen(catalog, surface="CARBON_NEW"))
    assert _epsilon(controller, module) == .045 and controller.links[module]["absolute_roughness"].status == "LINKED"


@pytest.mark.parametrize("module", MODULES)
def test_typed_epsilon_is_never_overwritten(setup, module):
    controller, catalog, pages = setup
    controller.apply(chosen(catalog, surface="CARBON_NEW"))
    _type_epsilon(controller, pages, module, "0,1")
    controller.apply(chosen(catalog, surface="STAINLESS_NEW"))
    assert _epsilon(controller, module) == .1
    assert controller.links[module]["absolute_roughness"].status == "STALE"


@pytest.mark.parametrize("module", MODULES)
def test_record_without_a_value_does_not_keep_the_old_metals_epsilon(setup, module):
    controller, catalog, _pages = setup
    controller.apply(chosen(catalog, surface="STAINLESS_NEW"))
    assert _epsilon(controller, module) == .015
    controller.apply(chosen(catalog, surface="CARBON_CORRODED"))  # a record exists but carries no value
    assert _epsilon(controller, module) is None
    assert controller.links[module]["absolute_roughness"].status == "SOURCE_REQUIRED"
    controller.apply(chosen(catalog, surface="CARBON_NEW"))
    assert _epsilon(controller, module) == .045


@pytest.mark.parametrize("module", MODULES)
def test_value_typed_under_a_valueless_record_stays(setup, module):
    controller, catalog, pages = setup
    controller.apply(chosen(catalog, surface="CARBON_CORRODED"))
    _type_epsilon(controller, pages, module, "0,5")
    controller.apply(chosen(catalog, surface="STAINLESS_NEW"))
    assert _epsilon(controller, module) == .5


@pytest.mark.parametrize("module", MODULES)
def test_material_without_a_roughness_record_clears_a_library_epsilon(setup, module):
    controller, catalog, pages = setup
    controller.apply(chosen(catalog, surface="STAINLESS_NEW"))
    assert _epsilon(controller, module) == .015
    controller.apply(chosen(catalog, surface="STAINLESS_NEW").changed(surface_profile_id=None))
    assert _epsilon(controller, module) is None
    assert "absolute_roughness" not in controller.links[module]
    controller.apply(chosen(catalog, surface="CARBON_NEW"))  # choosing a recognised material fills it again
    assert _epsilon(controller, module) == .045


@pytest.mark.parametrize("module", MODULES)
def test_material_without_a_record_keeps_a_typed_epsilon(setup, module):
    controller, catalog, pages = setup
    controller.apply(chosen(catalog, surface="STAINLESS_NEW"))
    _type_epsilon(controller, pages, module, "0,2")
    controller.apply(chosen(catalog, surface="STAINLESS_NEW").changed(surface_profile_id=None))
    assert _epsilon(controller, module) == .2

