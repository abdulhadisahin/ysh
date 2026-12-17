"""The one-line pipe source strip (Boru): what it says in each state, with the real handlers and display-free widgets."""
from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

import pytest

from engineering.pipe_design.rules import DesignStatus
from engineering.pipe_design.transfer import revise_selection
from i18n.translator import Translator
from services.discharge_workflow import DischargeWorkflow
from ui.pages.discharge_pipe_source import DischargePipeSourcePanel

from .test_discharge_v2_phase8 import page_stub, panel_stub, revised, source, workflow

TR = Translator("tr").translate
# A result with an open check (here: a missing source) says so in its summary; the shared test source only lacks configured rules,
# which the strip does not mention.
OPEN_CHECK = " · " + TR("pipe_strip.provisional")


def _shown(panel: DischargePipeSourcePanel) -> tuple[str, str]:
    """The summary text and style the strip would draw now."""
    return panel._summary_label.options["text"], panel._summary_label.options["style"]


def _pill(panel: DischargePipeSourcePanel) -> tuple[str, str]:
    return panel._status_label.options["text"], panel._status_label.options["style"]


def test_without_any_pipe_design_result_the_strip_says_so_and_has_no_status_tag() -> None:
    panel = panel_stub(page_stub())
    panel.render()
    assert _shown(panel) == (TR("discharge.pipe.no_available"), "PipeStripHint.TLabel")
    assert panel._status_label.visible is False and panel._editor.visible is False and panel._goto_button.visible is True
    assert panel._mode_box.enabled is False  # the Pipe Design option cannot be chosen yet


def test_with_results_but_typing_by_hand_the_strip_asks_for_the_values_below() -> None:
    page = page_stub()
    panel = panel_stub(page)
    page._workflow.publish(source())
    panel.render()
    assert _shown(panel) == (TR("pipe_strip.manual_hint"), "PipeStripHint.TLabel")
    assert _pill(panel) == (TR("pipe_strip.pill.MANUAL"), "PipeStripPillNeutral.TLabel")
    assert panel._source_box.visible is False  # the result list appears only while one is chosen or in use
    assert panel._mode_box.enabled is True and panel._goto_button.visible is False


def test_choosing_pipe_design_with_several_results_shows_the_list_and_asks_for_one() -> None:
    page = page_stub()
    panel = panel_stub(page)
    page._workflow.publish(source())
    page._workflow.publish(source(selection_id=uuid4(), flow_rate_m3_h=50))
    panel._mode_box.current(1)
    panel._choose_mode()
    assert panel._source_box.visible is True
    assert _shown(panel) == (TR("discharge.pipe.select_source"), "PipeStripError.TLabel")


def test_a_current_link_shows_the_values_and_a_green_tag_without_actions() -> None:
    page = page_stub()
    panel = panel_stub(page)
    page._workflow.state = workflow().state
    panel.render()
    assert _shown(panel) == ("Di 101,00 mm · Q 20,00 m³/h", "PipeStripSummary.TLabel")
    assert _pill(panel) == (TR("pipe_strip.pill.LINKED_SYNCED"), "PipeStripPillSuccess.TLabel")
    assert panel._source_box.visible is True
    assert [panel._buttons[key].visible for key in ('update', 'keep')] == [False, False]


def test_a_verified_source_has_no_rule_check_note() -> None:
    page = page_stub()
    panel = panel_stub(page)
    flow = DischargeWorkflow()
    item = source(status=DesignStatus.SUCCESS)
    flow.publish(item)
    flow.link(item.selection_id)
    page._workflow.state = flow.state
    panel.render()
    assert _shown(panel) == ("Di 101,00 mm · Q 20,00 m³/h", "PipeStripSummary.TLabel")


def test_a_changed_result_shows_an_amber_tag_the_new_size_and_both_actions() -> None:
    page = page_stub()
    panel = panel_stub(page)
    flow = workflow()
    flow.publish(revise_selection(source(), replace(source(), selected_pipe=replace(
        source().selected_pipe, nominal_diameter="TEST DN2", inside_diameter_mm=99))))
    page._workflow.state = flow.state
    panel.render()
    assert _pill(panel) == (TR("pipe_strip.pill.LINKED_STALE"), "PipeStripPillWarning.TLabel")
    assert _shown(panel) == ("TEST DN → TEST DN2", "PipeStripSummary.TLabel")
    assert [panel._buttons[key].visible for key in ('update', 'keep')] == [True, True]
    assert panel._status.get() == TR("discharge.pipe.status.LINKED_STALE")  # the full text stays in the tooltip


def test_a_revision_that_keeps_the_size_still_shows_the_applied_values() -> None:
    page = page_stub()
    panel = panel_stub(page)
    flow = workflow()
    flow.publish(revised(source()))
    page._workflow.state = flow.state
    panel.render()
    assert _shown(panel) == ("Di 101,00 mm · Q 20,00 m³/h", "PipeStripSummary.TLabel")
    assert _pill(panel)[1] == "PipeStripPillWarning.TLabel"


def test_keeping_the_current_values_changes_the_tag_text_but_stays_amber() -> None:
    page = page_stub()
    panel = panel_stub(page)
    flow = workflow()
    flow.publish(revised(source()))
    flow.keep_current()
    page._workflow.state = flow.state
    panel.render()
    assert _pill(panel) == (TR("pipe_strip.pill.kept"), "PipeStripPillWarning.TLabel")


@pytest.mark.parametrize("status", ["LINKED_SOURCE_MISSING", "LINKED_SOURCE_UNAVAILABLE"])
def test_a_lost_or_unusable_source_is_named_in_the_tag(status: str) -> None:
    page = page_stub()
    panel = panel_stub(page)
    flow = workflow()
    if status == "LINKED_SOURCE_MISSING":
        flow.remove(source().selection_id)
    else:
        flow.publish(revise_selection(source(), source(selected_pipe=None)))
    page._workflow.state = flow.state
    panel.render()
    assert _pill(panel) == (TR(f"pipe_strip.pill.{status}"), "PipeStripPillWarning.TLabel")


def test_the_long_texts_are_unchanged_for_the_tooltips_and_history() -> None:
    page = page_stub()
    panel = panel_stub(page)
    page._workflow.state = workflow().state
    panel.render()
    assert TR("selection.values") in panel._details.get() and "Di 101,00" in panel._details.get()


def test_a_problem_replaces_the_summary_until_the_next_render() -> None:
    page = page_stub()
    panel = panel_stub(page)
    page._workflow.state = workflow().state
    panel.render()
    panel._error.set("Bir sorun var.")
    panel._show_summary()
    assert _shown(panel) == ("Bir sorun var.", "PipeStripError.TLabel")
    panel._error.set("")
    panel._show_summary()
    assert _shown(panel)[1] == "PipeStripSummary.TLabel"


def test_every_pill_text_exists_in_both_languages() -> None:
    from engineering.pipe_design.transfer import PipeLinkStatus
    from i18n.messages_en import MESSAGES as EN
    from i18n.messages_tr import MESSAGES as TURKISH

    keys = [f"pipe_strip.pill.{status.value}" for status in PipeLinkStatus] + ["pipe_strip.pill.kept"]
    for key in keys + ["pipe_strip.mode.linked", "pipe_strip.manual_hint", "pipe_strip.provisional"]:
        assert TURKISH[key] and EN[key] and TURKISH[key] != key


class _Hint:
    """A tooltip that only remembers its text."""

    def __init__(self) -> None:
        self.text: str | None = None

    def set_text(self, text: str) -> None:
        self.text = text


def test_the_strip_is_always_one_line_high_because_the_summary_never_wraps() -> None:
    """A summary that wrapped would make the page taller on a narrow window, and a page whose height follows its
    width can start a layout loop (it did, on the Suction page)."""
    import inspect

    assert not hasattr(DischargePipeSourcePanel, "_fit_text")
    assert "<Configure>" not in inspect.getsource(DischargePipeSourcePanel)


def test_the_summary_tooltip_has_the_whole_text_for_a_link_and_for_a_problem() -> None:
    page = page_stub()
    panel = panel_stub(page)
    panel._summary_hint = _Hint()
    page._workflow.state = workflow().state
    panel.render()
    assert panel._summary_hint.text == panel._details.get() and "Di 101,00" in panel._summary_hint.text
    panel._error.set("Bir sorun var.")
    panel._show_summary()
    assert panel._summary_hint.text == "Bir sorun var."
    panel._error.set("")
    panel._show_summary()
    assert panel._summary_hint.text == panel._details.get()


def test_typing_by_hand_has_no_summary_tooltip() -> None:
    page = page_stub()
    panel = panel_stub(page)
    panel._summary_hint = _Hint()
    page._workflow.publish(source())
    panel.render()
    assert panel._summary_hint.text == ""


def _luminance(colour: str) -> float:
    channels = [int(colour[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    red, green, blue = [value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4 for value in channels]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


@pytest.mark.parametrize("kind", ["Success", "Warning", "Neutral"])
def test_every_status_tag_text_is_readable_on_its_own_tint(kind: str) -> None:
    """The status green on its tint is only 3.4:1; small text needs at least 4.5:1."""
    from ui.theme.pipe_strip import PILLS

    foreground, background = PILLS[kind]
    lighter, darker = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    assert (lighter + 0.05) / (darker + 0.05) >= 4.5


def test_the_result_list_starts_with_the_size_and_the_revision_because_a_narrow_list_cuts_the_end() -> None:
    page = page_stub()
    panel = panel_stub(page)
    label = panel._label(source(), 1)
    assert label.startswith("1. TEST DN · " + TR("discharge.pipe.revision") + " ")
    assert label.endswith("TEST")  # the standard comes last


def test_the_strip_actions_get_a_compact_module_style_with_the_height_of_an_entry() -> None:
    from ui.theme.module_visuals import MODULES, configure_module_visuals
    from ui.theme.spacing import SM, XS

    class RecordingStyle:
        def __init__(self) -> None:
            self.configured: dict[str, dict] = {}

        def configure(self, name: str, **options: object) -> None:
            self.configured.setdefault(name, {}).update(options)

        def map(self, *_args: object, **_options: object) -> None:
            pass

    style = RecordingStyle()
    configure_module_visuals(style)
    for prefix, *_rest in MODULES.values():
        assert style.configured["Compact." + prefix + "Secondary.TButton"] == {"padding": (SM, XS)}


@pytest.mark.parametrize("status,open_check", [
    (DesignStatus.SUCCESS, False),
    (DesignStatus.RULE_NOT_CONFIGURED, False),  # tolerance / minimum-wall rules are unset in every project: nothing to act on
    (DesignStatus.SOURCE_REQUIRED, True),
    (DesignStatus.NO_STANDARD_WALL_MATCH, True),
])
def test_a_current_link_is_amber_with_a_note_only_for_a_real_open_check(status: DesignStatus, open_check: bool) -> None:
    """"Current" says the page equals the Pipe Design result. Only a check that is really open adds the note and turns the tag amber."""
    page = page_stub()
    panel = panel_stub(page)
    item = source(status=status)
    page._workflow.publish(item)
    page._workflow.link(item.selection_id)
    panel.render()
    base = "Di 101,00 mm · Q 20,00 m³/h"
    assert _shown(panel) == (base + (OPEN_CHECK if open_check else ""), "PipeStripSummary.TLabel")
    assert _pill(panel) == (TR("pipe_strip.pill.LINKED_SYNCED"), "PipeStripPill" + ("Warning" if open_check else "Success") + ".TLabel")
    assert (TR("discharge.pipe.provisional") in panel._details.get()) is open_check


def test_every_out_of_date_label_is_written_the_same_way() -> None:
    from i18n.messages_tr import MESSAGES
    stale = "Güncel değil"
    for key in ("source.state.stale", "fire.library.stale", "engineering.status.STALE", "center.status.STALE"):
        assert MESSAGES[key] == stale, key
    for key in ("discharge.pipe.status.LINKED_STALE", "fire.value.LINKED_STALE"):
        assert MESSAGES[key] == "Bağlı · " + stale, key
