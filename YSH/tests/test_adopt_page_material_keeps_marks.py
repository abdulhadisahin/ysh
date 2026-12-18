"""Recording the material a page already uses as the project's material is not a change of what its results were computed with.
Found by ``test_save_open_realtk``: the example project (material chosen on the tabs, adopted at the end) was saved with Pipe Design,
Discharge and Suction marked "Mühendislik bağlamı değişti; yeniden hesaplayın". No window needed."""
from __future__ import annotations

from types import SimpleNamespace as NS

from ui.engineering_context_controller import EngineeringContextController


class Var:
    def __init__(self, value: str) -> None:
        self.value = value

    def get(self) -> str:
        return self.value

    def set(self, value: str) -> None:
        self.value = value


def page(label: str = "Çelik", *, stale: bool = False) -> NS:
    return NS(_material=Var(label), _material_ids={"Çelik": 1, "Bakır": 2}, _engineering_context_stale=stale)


def controller(pages: dict, *, material_id=None, on_chosen=None):
    marks: list[str] = []
    window = NS(_system_context=NS(material_id=material_id, surface_profile_id=None), _pages=pages,
                _project_persistence_service=NS(is_dirty=False, mark_clean=lambda: marks.append("clean")))
    instance = EngineeringContextController.__new__(EngineeringContextController)
    instance.window = window
    instance.family = lambda: "fuel"

    def chosen(module: str) -> None:
        for each in pages.values():                        # what apply() does: every page with a result is marked
            each._engineering_context_stale = True
        if on_chosen:
            on_chosen(pages)

    instance.material_chosen = chosen
    return instance, marks


def marks_of(pages: dict) -> dict[str, bool]:
    return {name: item._engineering_context_stale for name, item in pages.items()}


def four_pages(**stale: bool) -> dict:
    return {"pipe_design": page(stale=stale.get("pipe_design", False)), "transfer_pump": NS(_engineering_context_stale=False),
            "discharge_head_loss": page(), "suction_npsh": page(stale=stale.get("suction_npsh", False))}


def test_adopting_the_pages_own_material_leaves_every_page_unmarked() -> None:
    pages = four_pages()
    instance, marks = controller(pages)
    instance.adopt_page_material()
    assert marks_of(pages) == {"pipe_design": False, "transfer_pump": False, "discharge_head_loss": False, "suction_npsh": False}
    assert marks == ["clean"]                                                  # and the project stays "unchanged", as before


def test_a_page_that_was_already_marked_stays_marked() -> None:
    pages = four_pages(suction_npsh=True)
    instance, _ = controller(pages)
    instance.adopt_page_material()
    assert marks_of(pages)["suction_npsh"] is True and marks_of(pages)["pipe_design"] is False


def test_a_page_whose_material_was_changed_by_the_adoption_keeps_the_mark() -> None:
    pages = four_pages()
    instance, _ = controller(pages, on_chosen=lambda each: each["suction_npsh"]._material.set("Bakır"))
    instance.adopt_page_material()
    assert marks_of(pages) == {"pipe_design": False, "transfer_pump": False, "discharge_head_loss": False, "suction_npsh": True}


def test_a_project_that_already_has_a_material_is_left_alone() -> None:
    pages = four_pages()
    instance, marks = controller(pages, material_id=7)
    instance.adopt_page_material()
    assert marks_of(pages) == {"pipe_design": False, "transfer_pump": False, "discharge_head_loss": False, "suction_npsh": False}
    assert marks == []
