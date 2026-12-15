"""Catalog texts show Turkish labels but keep stored values; the wall result card never shares a column."""
from pathlib import Path

from i18n.translator import Translator
from i18n.catalog_text import catalog_text

ROOT = Path(__file__).resolve().parents[1]


def test_material_family_and_surface_condition_show_turkish_but_keep_stored_text() -> None:
    translate = Translator('tr').translate
    assert catalog_text(translate, 'Galvanized Steel') == 'Galvanizli Çelik'
    assert catalog_text(translate, 'Carbon Steel') == 'Karbon Çelik'
    assert catalog_text(translate, 'NEW') == 'Yeni'
    assert catalog_text(translate, 'SOME_CUSTOM') == 'SOME_CUSTOM'  # user text is never touched


def test_wall_result_card_sits_on_a_full_width_row_under_the_inputs() -> None:
    source = (ROOT / 'ui/pages/pipe_design_page.py').read_text(encoding='utf-8')
    reflow = source.split('def _reflow_wall_workspace', 1)[1].split('def _wrap_wall_result', 1)[0]
    assert 'result.grid_configure' not in reflow  # never one of the input-group columns
    assert 'self._wall_result_card.grid_configure(' in reflow
    assert 'columnspan=_WALL_COLUMNS, sticky="ew"' in reflow
