"""Save / open integrity of the project workspace (no screen needed).

What the user types is stored as one JSON document per project. These tests prove that the document comes back exactly
as it was saved, however many times it is saved and opened again, that every part of it is read back by the decoder that
owns it, and that a damaged or newer file is refused in a controlled way instead of half-loading.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import pytest

from database.project_database import ProjectDatabase
from engineering.pipe_design.transfer import PipeTransferProjectState
from engineering.pipe_design.transfer_serialization import transfer_from_workspace, transfer_to_dict
from engineering.system_context import ContextReference, SystemContext
from engineering.validation import ValidationError
from repositories.project_repository import ProjectRepository
from repositories.project_state_repository import ProjectStateRepository
from services.fire_workspace import FOAM_FIELDS, HW_FIELDS, FireWorkspace
from services.project_persistence_service import ProjectPersistenceService
from services.project_service import ProjectService
from ui.workspace_navigation import WorkspaceNavigation


def build(tmp_path: Path):
    database = ProjectDatabase(tmp_path / "projects.db")
    database.initialize()
    states = ProjectStateRepository(database)
    service = ProjectPersistenceService(ProjectService(ProjectRepository(database)), states)
    return service, states, database


def workspace_like_the_window(family: str = "fuel") -> dict[str, object]:
    """The same top-level shape ``MainWindow._export_all_page_states`` produces."""
    fire = FireWorkspace()
    navigation = WorkspaceNavigation(active_system_family=family)
    navigation.last_active_module_by_family.update({"fuel": "suction_npsh", "fire": "hw", "seawater": "discharge_head_loss"})
    return {
        "schema_version": 1,
        "pipe_design": {"fields": {"q": "100", "v": "2,5", "pc": "16", "da": "273,05"}, "material": str(uuid4()),
                        "bend": True, "notes": "Kuzey güverte — Ç, Ğ, İ, Ö, Ş, Ü ve ç, ğ, ı, ö, ş, ü"},
        "transfer_pump": {"mode": "VOLUME", "fields": {"fuel": "1.250,5", "time": "12"}},
        "discharge_head_loss": {"fields": {"d": "105,3", "q": "36", "l": "85", "k": "0,045"}, "source": "manual",
                                "material": "Karbon Çelik", "viscosity_unit": "cSt",
                                "items": [{"name": "Dirsek 90°", "quantity": 4, "k": 0.3}, {"name": "Vana", "quantity": 1, "k": 10.0}]},
        "suction_npsh": {"fields": {"flow": "36", "pressure": "1,013"}, "items": [{"name": "Süzgeç", "quantity": 1, "k": 3.0}]},
        "pipe_transfer": transfer_to_dict(PipeTransferProjectState()),
        "system_context": SystemContext().to_payload(),
        "fire_workspace": fire.export_state(),
        "navigation": navigation.to_payload(),
        "engineering_links": {},
    }


# ------------------------------------------------------------------------------------------ exact round trip

def test_a_saved_workspace_comes_back_exactly_after_close_and_reopen(tmp_path: Path) -> None:
    service, _states, _db = build(tmp_path)
    project = service.create_project("Yakıt transfer — Ağustos", "açıklama ş", "notlar ğ")
    state = workspace_like_the_window()
    service.save(state)
    service.close()
    opened, restored = service.open(project.id)
    assert opened.id == project.id and opened.name == "Yakıt transfer — Ağustos"
    assert restored == {**state, "schema_version": 1}
    assert service.is_dirty is False and service.active_project.id == project.id


def test_many_save_and_open_cycles_never_change_the_document(tmp_path: Path) -> None:
    service, states, _db = build(tmp_path)
    project = service.create_project("döngü")
    service.save(workspace_like_the_window())
    reference = states.get(project.id)
    for _ in range(12):
        service.close()
        _, restored = service.open(project.id)
        service.save(restored)
        assert states.get(project.id) == reference


AWKWARD = {  # short ids on purpose: pytest puts the id in an environment variable, and Windows refuses one over 32 767 characters
    "0.1+0.2": 0.1 + 0.2, "1e-300": 1e-300, "buyuk-sayi": 1.7976931348623157e308, "buyuk-tamsayi": 123456789012345678,
    "eksi-sifir": -0.0, "bos": "", "bosluklu": "  boşluklu  ", "satir-sekme": "satır\nsonu\tsekme",
    "turkce-harfler": "çğıöşü ÇĞİÖŞÜ", "japonca": "日本語", "200-bin-karakter": "x" * 200_000,
    "ic-ice-liste": [1, [2, [3, [4, [5]]]]], "ic-ice-sozluk": {"a": {"b": {"c": {"d": None}}}}, "dogru": True, "yok": None,
}


@pytest.mark.parametrize("value", list(AWKWARD.values()), ids=list(AWKWARD))
def test_awkward_values_survive_the_database_unchanged(tmp_path: Path, value) -> None:
    service, _states, _db = build(tmp_path)
    project = service.create_project("değerler")
    service.save({"pipe_design": {"fields": {"x": value}}})
    service.close()
    restored = service.open(project.id)[1]["pipe_design"]["fields"]["x"]
    assert restored == value and type(restored) is type(value)
    if isinstance(value, float):
        assert repr(restored) == repr(value)           # not one digit lost, sign of zero kept


def test_projects_with_the_same_content_stay_independent(tmp_path: Path) -> None:
    service, _states, _db = build(tmp_path)
    first = service.create_project("birinci")
    service.save(workspace_like_the_window())
    second = service.create_project("ikinci")
    changed = workspace_like_the_window()
    changed["discharge_head_loss"]["fields"]["l"] = "999"
    service.save(changed)
    assert service.open(first.id)[1]["discharge_head_loss"]["fields"]["l"] == "85"
    assert service.open(second.id)[1]["discharge_head_loss"]["fields"]["l"] == "999"


# ------------------------------------------------------------------------------------------ what the owners can read back

@pytest.mark.parametrize("family", ["fuel", "fire", "seawater"])
def test_every_namespace_of_a_saved_workspace_is_read_by_its_own_decoder(tmp_path: Path, family: str) -> None:
    service, _states, _db = build(tmp_path)
    project = service.create_project("çözücüler", system_family=family)
    state = workspace_like_the_window(family)
    service.save(state)
    service.close()
    restored = service.open(project.id)[1]
    assert transfer_to_dict(transfer_from_workspace(restored)) == state["pipe_transfer"]
    assert SystemContext.from_workspace(restored) == SystemContext()
    assert FireWorkspace.from_state(restored["fire_workspace"]).export_state() == state["fire_workspace"]
    navigation = WorkspaceNavigation.from_workspace(restored)
    assert navigation.active_system_family == family and navigation.to_payload() == state["navigation"]
    assert navigation.last_active_module_by_family == {"fuel": "suction_npsh", "fire": "hw", "seawater": "discharge_head_loss"}
    assert service.active_system_family == family


def test_a_filled_fire_workspace_round_trips_through_its_state() -> None:
    workspace = FireWorkspace()
    for kind, spec in (("foam", FOAM_FIELDS), ("hw", HW_FIELDS)):
        for index, name in enumerate(spec, start=1):
            workspace.set_field(kind, name, f"{index * 7},25")
    workspace.active = "hw"
    exported = workspace.export_state()
    again = FireWorkspace.from_state(json.loads(json.dumps(exported, ensure_ascii=False)))
    assert again.export_state() == exported
    assert again.fields == workspace.fields and again.active == "hw"
    assert again.results == {"foam": None, "hw": None}          # results are recalculated, never stored


def test_a_system_context_with_every_field_round_trips() -> None:
    context = SystemContext(
        system=ContextReference(id=uuid4(), code="FUEL_SYSTEM", name_tr="Yakıt sistemi", name_en="Fuel system"),
        fluid=ContextReference(id=uuid4(), code="DIESEL", name_tr="Dizel yakıt"),
        material_id=uuid4(), pipe_standard_id=uuid4(), rule_set_id=uuid4(), surface_profile_id=uuid4(),
        line_type="DELIVERY", applicability_scope="SHIP", revision=3)
    payload = json.loads(json.dumps(context.to_payload(), ensure_ascii=False))
    assert SystemContext.from_workspace({"system_context": payload}) == context


def test_an_old_project_without_the_newer_namespaces_opens_with_safe_defaults(tmp_path: Path) -> None:
    service, states, _db = build(tmp_path)
    project = service.create_project("eski")
    states.save(project.id, {"schema_version": 1, "discharge_head_loss": {"fields": {"d": "100", "q": "40"}}})
    service.close()
    _, restored = service.open(project.id)
    manual = transfer_from_workspace(restored)
    assert manual.discharge.manual_values.actual_internal_diameter_mm == 100 and manual.discharge.manual_values.flow_rate_m3_h == 40
    assert SystemContext.from_workspace(restored) == SystemContext()
    assert WorkspaceNavigation.from_workspace(restored).active_system_family == "fuel"
    assert FireWorkspace.from_state(restored.get("fire_workspace", {})).export_state()["fields"]["foam"]["protected_area_m2"] == ""


def test_a_project_that_was_never_saved_opens_empty_and_says_so(tmp_path: Path) -> None:
    service, states, database = build(tmp_path)
    project = ProjectService(ProjectRepository(database)).create_project("kayıtsız")
    assert states.get(project.id) is None and service.has_saved_state(project.id) is False
    assert service.open(project.id)[1] == {"schema_version": 1}


# ------------------------------------------------------------------------------------------ damaged and newer files

def test_a_newer_file_is_refused_and_leaves_the_current_project_open(tmp_path: Path) -> None:
    service, states, _db = build(tmp_path)
    current = service.create_project("açık")
    service.save(workspace_like_the_window())
    future = service.create_project("gelecek")
    states.save(future.id, {"schema_version": 2, "pipe_design": {}})
    service.open(current.id)
    with pytest.raises(ValidationError) as error:
        service.open(future.id)
    assert error.value.issue.code == "project_state_unsupported"
    assert service.active_project.id == current.id            # the refused project never became active


def test_a_damaged_state_row_raises_instead_of_loading_half_a_workspace(tmp_path: Path) -> None:
    service, _states, database = build(tmp_path)
    project = service.create_project("bozuk")
    service.save(workspace_like_the_window())
    with closing(sqlite3.connect(tmp_path / "projects.db")) as connection:
        connection.execute("UPDATE project_states SET state_json=? WHERE project_id=?", ('{"schema_version":1,"pipe_', str(project.id)))
        connection.commit()
    other = service.create_project("sağlam")
    service.save(workspace_like_the_window())
    with pytest.raises(ValueError):
        service.open(project.id)
    assert service.open(other.id)[1]["discharge_head_loss"]["items"][0]["name"] == "Dirsek 90°"   # the damage stays in its own project


DECODERS = {
    "pipe_transfer": lambda state: transfer_from_workspace(state),
    "system_context": lambda state: SystemContext.from_workspace(state),
    "fire_workspace": lambda state: FireWorkspace.from_state(state["fire_workspace"]),
}


@pytest.mark.parametrize("namespace,damage", [
    ("pipe_transfer", {"version": 99}), ("pipe_transfer", "metin"), ("pipe_transfer", {"version": 1, "discharge": "x"}),
    ("system_context", {"version": 2}), ("system_context", {"version": 1, "material_id": "bir-uuid-degil"}),
    ("system_context", "metin"), ("fire_workspace", {"version": 7}), ("fire_workspace", {"version": 1, "active": "yok"}),
])
def test_a_damaged_namespace_is_refused_by_its_own_decoder(namespace: str, damage) -> None:
    """The window validates every decoder before it touches a page; a damaged part must be an error, never a partial load."""
    state = {**workspace_like_the_window(), namespace: damage}
    DECODERS[namespace](workspace_like_the_window())                       # the undamaged workspace is accepted
    with pytest.raises((ValueError, TypeError, KeyError, AttributeError, ValidationError)):
        DECODERS[namespace](state)


# ------------------------------------------------------------------------------------------ project records

def test_the_project_record_and_its_state_leave_together(tmp_path: Path) -> None:
    service, states, _db = build(tmp_path)
    project = service.create_project("silinecek", "ö", "ü")
    service.save(workspace_like_the_window())
    service.delete(project.id)
    assert states.get(project.id) is None and service.active_project is None
    assert project.id not in {p.id for p in service.get_all_projects()}


def test_the_project_description_and_notes_keep_turkish_text(tmp_path: Path) -> None:
    service, _states, _db = build(tmp_path)
    project = service.create_project("Ad", "Açıklama: şişe, ığdır", "Not\nikinci satır")
    service.close()
    reread = service.get_project(project.id)
    assert (reread.description, reread.notes) == ("Açıklama: şişe, ığdır", "Not\nikinci satır")
    assert reread.created_at == project.created_at
