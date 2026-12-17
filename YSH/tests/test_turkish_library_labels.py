"""Factory names the library and the pickers show: Turkish on the screen, unchanged in the stored record."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from core.hydraulic_materials import hydraulic_reference_materials
from i18n.catalog_text import catalog_text
from i18n.translator import Translator
from ui.dialogs.engineering_library_workspace import EngineeringLibraryWorkspace, localized_library_value, record_label
from ui.material_labels import material_choice_label, material_label

TR = Translator("tr").translate


def _hydraulic(designation: str):
    return next(m for m in hydraulic_reference_materials() if m.designation == designation)


@pytest.mark.parametrize("designation, choice, label", [
    ("Cast Iron (asphalt dipped)", "Dökme Demir (asfalt kaplı)", "Dökme Demir (asfalt kaplı)"),
    ("Galvanized Steel (hot-dip)", "Galvanizli Çelik (sıcak daldırma)", "Galvanizli Çelik (sıcak daldırma)"),
    ("CuZn20Al2As (CW702R)", "Alüminyum Pirinç, CuZn20Al2As (CW702R)", "Alüminyum Pirinç (CuZn20Al2As (CW702R))"),
    ("Cu-DHP (CW024A)", "Bakır, Cu-DHP (CW024A)", "Bakır (Cu-DHP (CW024A))"),
])
def test_material_labels_are_turkish_and_never_repeat_the_name(designation: str, choice: str, label: str) -> None:
    material = _hydraulic(designation)
    assert material_choice_label(material, TR) == choice
    assert material_label(material.name, material.designation, TR) == label


def test_the_stored_material_is_not_changed_and_other_languages_keep_the_stored_text() -> None:
    material = _hydraulic("Cast Iron (asphalt dipped)")
    assert (material.name, material.designation) == ("Cast Iron", "Cast Iron (asphalt dipped)")
    assert material_choice_label(material, Translator("en").translate) == "Cast Iron (asphalt dipped)"
    assert material_choice_label(SimpleNamespace(name="P235TR2", designation="TS EN 10216-1"), TR) == "P235TR2, TS EN 10216-1"


def test_a_material_the_user_typed_is_never_translated() -> None:
    assert material_choice_label(SimpleNamespace(name="Galvanized Steel", designation="my own grade"), TR) == "Galvanizli Çelik, my own grade"
    assert material_choice_label(SimpleNamespace(name="My pipe", designation="X1"), TR) == "My pipe, X1"


def test_the_library_lists_show_the_turkish_names_of_rules_and_surfaces() -> None:
    surface = SimpleNamespace(name="Aluminium Brass / Drawn", roughness_mm=0.0015, material_name="Aluminium Brass",
                              surface_condition="NEW_DRAWN", verification="VERIFIED")
    window = SimpleNamespace(_controller=SimpleNamespace(category="material_surfaces"), _translate=TR)
    row = EngineeringLibraryWorkspace._catalog_row(window, surface)
    assert row[0] == "Alüminyum Pirinç / Çekme" and row[2] == "Alüminyum Pirinç" and row[3] == "Yeni, çekme"
    rule = SimpleNamespace(name="D243 Seawater Velocity Criterion", hard_min=None, hard_max=3.0, recommended_min=None,
                           recommended_max=3.0, unit="m/s", rule_nature="D243_CRITERION", source_authority="D243",
                           verification="VERIFIED")
    window = SimpleNamespace(_controller=SimpleNamespace(category="engineering_rules"), _translate=TR)
    assert EngineeringLibraryWorkspace._catalog_row(window, rule)[0] == "D243 Deniz Suyu Hız Kriteri"


def test_a_source_line_and_a_designation_in_the_library_are_turkish() -> None:
    reference = SimpleNamespace(source_type=SimpleNamespace(value="ENGINEERING_REFERENCE"), source_organization="D243",
                                document="D243 project calculation document", revision="")
    line = record_label(SimpleNamespace(reference=reference), TR)
    assert "D243 proje hesap belgesi" in line and "project" not in line
    assert localized_library_value("designation", "Cast Iron (asphalt dipped)", TR) == "Dökme Demir (asfalt kaplı)"
    assert localized_library_value("code", "FRESH_WATER", TR) == "FRESH_WATER"  # a code stays as stored


def test_the_rule_profiles_are_named_and_the_stored_codes_stay() -> None:
    assert catalog_text(TR, "TL_FFS") == "TL Yangın Söndürme Gemileri"
    assert catalog_text(TR, "D243") == "D243"


class _Var:
    def __init__(self) -> None:
        self.value = ""

    def set(self, value: str) -> None:
        self.value = value


class _Control:
    def __init__(self) -> None:
        self.options: dict = {}

    def configure(self, **kwargs: object) -> None:
        self.options.update(kwargs)


def _panel(rows: dict):
    from engineering.system_context import SystemContext
    from ui.widgets.system_context_panel import SystemContextPanel

    service = SimpleNamespace(systems=lambda: rows["system"], circuits=lambda _system_id: rows["circuit"],
                              fluids=lambda: rows["fluid"], issues=lambda _context: [])
    panel = SystemContextPanel.__new__(SystemContextPanel)
    panel._service, panel._translate, panel._context, panel._module_notice = service, TR, SystemContext(), ""
    panel._values = {key: _Var() for key in ("system", "circuit", "fluid")}
    panel._labels = {key: _Control() for key in panel._values}
    panel._selectors = {key: _Control() for key in panel._values}
    panel._status, panel._choices, panel.configure = _Control(), {}, lambda **kwargs: None
    panel.refresh_texts()
    return panel


def test_the_context_panel_shows_turkish_names_and_a_code_only_to_tell_equal_names_apart() -> None:
    def row(identity: int, code: str, name: str):
        return SimpleNamespace(id=identity, code=code, name_tr=name, name_en=name)

    panel = _panel({"system": [row(1, "FRESH_WATER", "Tatlı Su")], "circuit": [row(2, "CONTROL_AIR", "Control Air")],
                    "fluid": [row(3, "WATER", "Fresh Water"), row(4, "SEAWATER", "Seawater"), row(5, "WATER2", "Fresh Water")]})
    fluids = [label for label in panel._choices["fluid"] if panel._choices["fluid"][label] is not None]
    assert fluids == ["Tatlı Su", "Deniz Suyu", "Tatlı Su · WATER2"]
    assert [label for label in panel._choices["circuit"] if panel._choices["circuit"][label] is not None] == ["Kontrol Havası"]
    assert not any("[" in label for key in panel._choices for label in panel._choices[key])
