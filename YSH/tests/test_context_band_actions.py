"""In the real window (needs Tk): the top band keeps its three ways of changing the choice on one row, under both boxes."""

# ruff: noqa: F401, F811
from __future__ import annotations

import pytest

from i18n.translator import Translator

from .test_fire_phase5cd_navigation import application, shell

TR = Translator("tr").translate
PAGES = ("pipe_design", "discharge_head_loss", "suction_npsh")


def _band(window, module, *, open_: bool):
    """Put the page's band into the wanted state. The window is shared by all tests of this module and a band keeps its state
    between them, so the state is set, never toggled blindly."""
    window._root.deiconify()
    window._root.update()
    panel = window._pages[module]._engineering_panel
    if panel._editor_open != open_:
        panel._toggle_editor()
    window._root.update()
    return panel


@pytest.mark.parametrize("module", PAGES)
def test_the_buttons_share_one_row_under_both_boxes(shell, module) -> None:
    panel = _band(shell, module, open_=True)
    assert panel.editor.winfo_manager() == "grid"
    buttons = [panel.project_button, panel.override_button]
    if hasattr(panel, "project_fluid"):
        buttons.append(panel.project_fluid)
    assert all(button.master is panel.actions for button in buttons)
    assert [str(button.cget("text")) for button in buttons[:2]] == [TR("engineering.edit_project"), TR("engineering.edit_module")]
    if len(buttons) == 3:
        assert str(buttons[2].cget("text")) == TR("engineering.use_project")
    assert int(panel.actions.grid_info()["row"]) > int(panel.material_box.grid_info()["row"])
    assert panel.edit_toggle.cget("text") == TR("disclosure.change_close")
    assert panel.material_hint.cget("text") == TR("engineering.material_hint")
    _band(shell, module, open_=False)


@pytest.mark.parametrize("module", PAGES)
def test_closing_the_band_folds_the_buttons_again(shell, module) -> None:
    _band(shell, module, open_=True)
    panel = _band(shell, module, open_=False)
    assert panel.editor.winfo_manager() == ""
    assert panel.edit_toggle.cget("text") == TR("disclosure.change_open")


@pytest.mark.parametrize("module", PAGES)
def test_the_boxes_fit_their_text_and_the_note_sits_beside_the_material_box(shell, module) -> None:
    panel = _band(shell, module, open_=True)
    assert panel.fluid_box.grid_info()["sticky"] == "w" and panel.material_box.grid_info()["sticky"] == "w"
    assert int(panel.fluid_box.cget("width")) == int(panel.material_box.cget("width"))
    assert 24 <= int(panel.fluid_box.cget("width")) <= 52
    assert int(panel.material_hint.grid_info()["column"]) == int(panel.material_box.grid_info()["column"]) + 1
    _band(shell, module, open_=False)
