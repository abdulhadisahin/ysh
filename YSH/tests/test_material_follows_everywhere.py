"""The pipe material is asked once: a choice on any page reaches Proje Ayarları and the other pages.

Reported on the hand test: the material picked on Boru Tasarımı and on Basma left Proje Ayarları at "Seçilmedi", and
Basma asked for the material again to get ε. The controller is driven with plain page doubles (no Tk window).
"""
from types import SimpleNamespace

import pytest

from database.library_database import LibraryDatabase
from engineering.system_context import SystemContext
from repositories.material_repository import MaterialRepository
from services.engineering_catalog_service import EngineeringCatalogService
from services.material_service import MaterialService
from ui.engineering_context_controller import FIELD_MAP, MATERIAL_PAGES, EngineeringContextController
from ui.material_labels import material_label


class Var:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class Service:
    def __init__(self):
        self.dirty, self.cleaned = False, 0

    @property
    def is_dirty(self):
        return self.dirty

    def mark_dirty(self):
        self.dirty = True

    def mark_clean(self):
        self.dirty = False
        self.cleaned += 1


@pytest.fixture
def setup(tmp_path):
    database = LibraryDatabase(tmp_path / "library.db")
    database.initialize()
    materials = MaterialService(MaterialRepository(database))
    catalog = EngineeringCatalogService(database)
    labels = {material_label(m.name, m.designation): m.id for m in materials.get_all_materials()}
    log = []
    pages = {}
    for module in MATERIAL_PAGES:
        page = SimpleNamespace(
            _material=Var(), _material_ids=dict(labels), _materials=materials, _engineering_context_stale=False,
            _formula_steps=lambda: (), _viscosity_unit=Var("cSt"),
            _fields={key: Var() for mapping in FIELD_MAP.values() for key in mapping.values()},
            _source_mode="material", _source=Var(), _roughness_source_mode="material", _roughness_source=Var(),
        )
        page._set_source_mode = lambda reset_value=True: None
        page._load_materials = lambda: None
        page._set_roughness_source = lambda reset_value=True: None
        page._using_library_source = lambda: True
        page._load_selected_material = lambda module=module: log.append(("load", module))
        pages[module] = page
    # Boru Tasarımı does not offer the hydraulic examples (they carry no strength value)
    from core.hydraulic_materials import HYDRAULIC_MATERIAL_IDS
    pages["pipe_design"]._material_ids = {k: v for k, v in labels.items() if v not in HYDRAULIC_MATERIAL_IDS}
    service = Service()
    window = SimpleNamespace(_pages=pages, _system_context=SystemContext(), _fire_workspace=None,
                             _project_persistence_service=service)
    window._apply_system_context = lambda context: setattr(window, "_system_context", context)
    window._locked_project_family = lambda: "fuel"
    window._translate = lambda key, **kwargs: key
    window._mark_workspace_dirty = lambda: service.mark_dirty()
    controller = object.__new__(EngineeringContextController)
    controller.window, controller.catalog = window, catalog
    controller.links, controller.step_cache, controller.suppress = {}, {}, False
    controller.module_contexts, controller._module_dialogs, controller.hydraulic_modules = {}, {}, set()
    return SimpleNamespace(controller=controller, window=window, pages=pages, labels=labels, log=log,
                           catalog=catalog, service=service)


def label_of(setup, name):
    return next(label for label in setup.labels if label.startswith(name))


def choose(setup, module, name):
    setup.pages[module]._material.set(label_of(setup, name))
    setup.controller.material_chosen(module)


def epsilon(setup, module):
    return setup.controller.read(module, "absolute_roughness")


@pytest.mark.parametrize("module", MATERIAL_PAGES)
def test_a_choice_on_any_page_reaches_project_settings_and_the_other_pages(setup, module):
    choose(setup, module, "AISI 304L")
    context = setup.window._system_context
    material = next(r for r in setup.catalog.material_records if r.name == "AISI 304L")
    assert context.material_id == material.id
    assert context.surface_profile_id == setup.catalog.surface_for_material(material).id
    wanted = label_of(setup, "AISI 304L")
    assert [setup.pages[m]._material.get() for m in MATERIAL_PAGES] == [wanted] * 3
    # the roughness follows without a second selection and stays "Standart" (library) on both hydraulic pages
    assert epsilon(setup, "discharge_head_loss") == epsilon(setup, "suction_npsh") == .015
    assert setup.pages["discharge_head_loss"]._source_mode == "material"
    assert setup.pages["suction_npsh"]._roughness_source_mode == "material"


def test_choosing_another_material_replaces_the_first_everywhere(setup):
    choose(setup, "pipe_design", "AISI 304L")
    choose(setup, "suction_npsh", "ST37")
    assert setup.window._system_context.material_id == next(r.id for r in setup.catalog.material_records if r.name == "ST37")
    assert all(setup.pages[m]._material.get() == label_of(setup, "ST37") for m in MATERIAL_PAGES)
    assert epsilon(setup, "discharge_head_loss") == epsilon(setup, "suction_npsh") == .045


def test_the_page_that_was_used_is_not_reloaded_and_boru_tasarimi_loads_its_strength(setup):
    choose(setup, "discharge_head_loss", "ST37")
    assert ("load", "pipe_design") in setup.log and ("load", "discharge_head_loss") not in setup.log


def test_the_same_material_again_changes_nothing(setup):
    choose(setup, "pipe_design", "AISI 304L")
    before = setup.window._system_context
    setup.service.dirty = False
    choose(setup, "discharge_head_loss", "AISI 304L")
    assert setup.window._system_context is before and not setup.service.dirty


def test_a_hydraulic_example_reaches_the_hydraulic_pages_only(setup):
    choose(setup, "suction_npsh", "GRE")
    assert setup.window._system_context.material_id is not None
    assert setup.pages["discharge_head_loss"]._material.get() == label_of(setup, "GRE")
    assert setup.pages["pipe_design"]._material.get() == ""  # not offered there, left alone
    assert epsilon(setup, "discharge_head_loss") == epsilon(setup, "suction_npsh") == .005


def test_boru_tasarimi_in_manual_strength_mode_is_not_loaded(setup):
    setup.pages["pipe_design"]._using_library_source = lambda: False
    choose(setup, "suction_npsh", "AISI 304L")
    assert ("load", "pipe_design") not in setup.log


def test_project_settings_reach_the_pages(setup):
    material = next(r for r in setup.catalog.material_records if r.name == "AISI 304L")
    surface = setup.catalog.surface_for_material(material)
    setup.controller.apply(SystemContext().changed(material_id=material.id, surface_profile_id=surface.id))
    assert all(setup.pages[m]._material.get() == label_of(setup, "AISI 304L") for m in MATERIAL_PAGES)
    assert epsilon(setup, "discharge_head_loss") == .015


def test_a_typed_roughness_survives_a_material_change_made_on_a_page(setup):
    choose(setup, "pipe_design", "ST37")
    setup.pages["discharge_head_loss"]._fields["k"].set("0,1")
    setup.controller.edited("discharge_head_loss", "absolute_roughness")
    choose(setup, "suction_npsh", "AISI 304L")
    assert epsilon(setup, "discharge_head_loss") == .1
    assert epsilon(setup, "suction_npsh") == .015


def test_the_page_that_loaded_the_value_itself_is_not_marked_outdated(setup):
    """On a page the material box loads the roughness before the project hears of it: the value is already right."""
    choose(setup, "pipe_design", "ST37")
    page = setup.pages["discharge_head_loss"]
    page._material.set(label_of(setup, "AISI 304L"))
    page._fields["k"].set("0,015")  # what the page's own selection handler does
    setup.controller.edited("discharge_head_loss", "absolute_roughness")
    setup.controller.material_chosen("discharge_head_loss")
    link = setup.controller.links["discharge_head_loss"]["absolute_roughness"]
    assert link.status == "LINKED" and not link.stale
    assert epsilon(setup, "discharge_head_loss") == epsilon(setup, "suction_npsh") == .015


def test_an_unknown_label_or_no_project_changes_nothing(setup):
    setup.pages["discharge_head_loss"]._material.set("not a library material")
    setup.controller.material_chosen("discharge_head_loss")
    assert setup.window._system_context.material_id is None
    setup.window._locked_project_family = lambda: None
    choose(setup, "pipe_design", "ST37")
    assert setup.window._system_context.material_id is None


def test_a_project_opened_with_a_page_material_adopts_it_without_becoming_dirty(setup):
    setup.pages["pipe_design"]._material.set(label_of(setup, "AISI 304L"))
    setup.pages["discharge_head_loss"]._material.set(label_of(setup, "AISI 304L"))
    setup.controller.adopt_page_material()
    assert setup.window._system_context.material_id == next(r.id for r in setup.catalog.material_records if r.name == "AISI 304L")
    assert not setup.service.dirty and setup.service.cleaned == 1


def test_a_project_that_is_already_dirty_stays_dirty_after_adopting(setup):
    setup.service.dirty = True
    setup.pages["suction_npsh"]._material.set(label_of(setup, "ST37"))
    setup.controller.adopt_page_material()
    assert setup.service.dirty and setup.service.cleaned == 0


def test_a_project_with_its_own_roughness_record_is_not_changed_on_opening(setup):
    own = next(r for r in setup.catalog.surface_records if r.code == "CARBON_NEW")
    setup.window._system_context = SystemContext().changed(surface_profile_id=own.id)
    setup.pages["pipe_design"]._material.set(label_of(setup, "AISI 304L"))
    setup.controller.adopt_page_material()
    assert setup.window._system_context.material_id is None
    assert setup.window._system_context.surface_profile_id == own.id


def test_nothing_to_adopt_changes_nothing(setup):
    before = setup.window._system_context
    setup.controller.adopt_page_material()
    assert setup.window._system_context is before


def test_a_project_without_a_material_keeps_the_pages_in_standard_mode(setup):
    """Reported on the hand test: saving only the fluid in Proje Ayarları turned both pages to "Manuel", and they stayed there
    after the material was chosen on Boru Tasarımı."""
    from .test_project_engineering_context import chosen
    setup.controller.apply(chosen(setup.catalog).changed(surface_profile_id=None, material_id=None))
    assert setup.pages["discharge_head_loss"]._source_mode == "material"
    assert setup.pages["suction_npsh"]._roughness_source_mode == "material"
    choose(setup, "pipe_design", "AISI 304L")
    assert setup.pages["discharge_head_loss"]._source_mode == "material"
    assert setup.pages["suction_npsh"]._roughness_source_mode == "material"
    assert epsilon(setup, "discharge_head_loss") == epsilon(setup, "suction_npsh") == .015


def test_a_page_the_user_put_in_manual_mode_stays_manual(setup):
    for module, attribute in (("discharge_head_loss", "_source_mode"), ("suction_npsh", "_roughness_source_mode")):
        setattr(setup.pages[module], attribute, "manual")
    choose(setup, "pipe_design", "AISI 304L")
    assert setup.pages["discharge_head_loss"]._source_mode == "manual"
    assert setup.pages["suction_npsh"]._roughness_source_mode == "manual"
