"""Selection lists show Turkish labels but keep stored values; the wall result card never shares a column."""
from pathlib import Path

from i18n.translator import Translator
from ui.widgets.engineering_selection import EngineeringSelectionForm

ROOT = Path(__file__).resolve().parents[1]


def _form() -> EngineeringSelectionForm:
    form = EngineeringSelectionForm.__new__(EngineeringSelectionForm)
    form.tr = Translator('tr').translate
    return form


def test_material_labels_are_turkish_and_values_stay_stored_text() -> None:
    choices = _form()._display_choices(['Galvanized Steel', 'Carbon Steel', 'HDPE', 'Galvanized Steel'])
    assert choices == {'Galvanizli Çelik': 'Galvanized Steel', 'Karbon Çelik': 'Carbon Steel', 'HDPE': 'HDPE'}


def test_untranslated_surface_uses_title_fallback_and_new_is_turkish() -> None:
    choices = _form()._display_choices(['NEW', 'SOME_CUSTOM'], lambda raw: raw.replace('_', ' ').title())
    assert choices == {'Yeni': 'NEW', 'Some Custom': 'SOME_CUSTOM'}


def test_two_stored_values_with_the_same_label_stay_distinct() -> None:
    choices = _form()._display_choices(['Galvanized Steel', 'Galvanizli Çelik'])
    assert len(choices) == 2 and set(choices.values()) == {'Galvanized Steel', 'Galvanizli Çelik'}


def test_wall_result_card_sits_on_a_full_width_row_under_the_inputs() -> None:
    source = (ROOT / 'ui/pages/pipe_design_page.py').read_text(encoding='utf-8')
    reflow = source.split('def _reflow_wall_workspace', 1)[1].split('def _wrap_wall_result', 1)[0]
    assert 'result.grid_configure' not in reflow  # never one of the input-group columns
    assert 'self._wall_result_card.grid_configure(' in reflow
    assert 'columnspan=_WALL_COLUMNS, sticky="ew"' in reflow
