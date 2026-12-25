"""In the real window (needs Tk): the project list's two empty states, and the way back from a typed ε to the standard one."""

# ruff: noqa: F401, F811
from __future__ import annotations

from uuid import uuid4

import pytest

from i18n.translator import Translator

from .test_fire_phase5cd_navigation import application, shell

TR = Translator("tr").translate


def test_a_search_without_a_match_says_so_and_can_be_cleared(shell) -> None:
    window = shell
    root = window._root
    root.deiconify()
    root.update()
    window._project_search.set("zzz-" + uuid4().hex)
    root.update()
    empty = window._project_empty_state
    assert empty.winfo_ismapped() and not window._project_tree_container.winfo_ismapped()
    assert empty._image_asset == "result"  # the picture says "Sonuç bulunamadı", not "Henüz proje yok"
    assert empty._title.cget("text") == TR("project.no_match.title")
    assert not empty._helper.grid_info()
    assert str(empty._action.cget("text")) == TR("project.no_match.clear")
    empty._action.invoke()
    root.update()
    assert window._project_search.get() == ""
    if window._projects_tree.get_children():
        assert window._project_tree_container.winfo_ismapped()
    else:
        assert empty._image_asset == "project" and empty._title.cget("text") == TR("project.empty.title")
        assert empty._helper.grid_info() and str(empty._action.cget("text")) == TR("menu.file.open_example")


def _library_material(page, load) -> str:
    """Pick the first material that has a roughness and return the value the page then shows."""
    for label in page._material_box["values"]:
        page._material.set(label)
        load()
        if page._fields[page_field(page)].get():
            return page._fields[page_field(page)].get()
    pytest.fail("no material with a roughness in the library")


def page_field(page) -> str:
    return "k" if "k" in page._fields else "roughness"


def test_basma_goes_back_from_a_typed_roughness_to_the_standard_one(shell) -> None:
    window = shell
    window._root.deiconify()
    window._root.update()
    page = window._pages["discharge_head_loss"]
    button = page._standard_roughness_button
    assert str(button.cget("state")) == "disabled"  # the standard value is in use: nothing to drop
    page._source_box.current(1)
    page._select_source_mode()
    assert str(button.cget("state")) == "normal"
    page._fields["k"].set("0,9")
    button.invoke()
    assert page._source_mode == "material" and str(button.cget("state")) == "disabled"
    assert page._source.get() == TR("selection.standard")
    if page._material_ids.get(page._material.get()) is None:
        assert page._fields["k"].get() == ""  # no material, so no standard value to show
    standard = _library_material(page, page._load_selected_roughness)
    page._source_box.current(1)
    page._select_source_mode()
    page._fields["k"].set("9,9")
    button.invoke()
    assert page._fields["k"].get() == standard and str(page._roughness_entry.cget("state")) == "normal"  # typing in it makes it manual


def test_emme_goes_back_from_a_typed_roughness_to_the_standard_one(shell) -> None:
    window = shell
    window._root.deiconify()
    window._root.update()
    page = window._pages["suction_npsh"]
    button = page._standard_roughness_button
    assert str(button.cget("state")) == "disabled"
    page._roughness_source_box.current(1)
    page._select_roughness_source()
    assert str(button.cget("state")) == "normal"
    page._fields["roughness"].set("0,9")
    button.invoke()
    assert page._roughness_source_mode == "material" and str(button.cget("state")) == "disabled"
    assert page._roughness_source.get() == TR("selection.standard")
    if page._material_ids.get(page._material.get()) is None:
        assert page._fields["roughness"].get() == ""
    standard = _library_material(page, page._load_selected_roughness)
    page._roughness_source_box.current(1)
    page._select_roughness_source()
    page._fields["roughness"].set("9,9")
    button.invoke()
    assert page._fields["roughness"].get() == standard and str(page._roughness_entry.cget("state")) == "normal"  # typing in it makes it manual
