"""Shared pipe source choices; discovery is independent of applied hydraulic values."""
from __future__ import annotations

from collections.abc import Callable
import logging
import tkinter as tk
from tkinter import ttk
from ui.widgets.tooltip import Tooltip
from uuid import UUID

from engineering.pipe_design.rules import DesignStatus
from engineering.pipe_design.transfer import PipeInputMode, PipeLinkStatus
from engineering.pipe_design.v2_models import PipeSelection
from engineering.validation import ValidationError
from i18n.validation import render_validation_issue
from services.discharge_workflow import DischargeWorkflow
from ui.formatting import format_input_number, format_user_number
from ui.theme.spacing import MD, SM
from ui.widgets.segmented_control import SegmentedControl
from ui.widgets.source_status import pipe_choice_name, pipe_source_name


# The manufacturing-tolerance and minimum-wall rules are not configured anywhere in the app, so every Pipe Design result carries
# "rule not configured" (the report names it). That is the normal state, not something to act on: the strip says nothing about it.
# Anything else that is open (a missing source, no standard wall, no candidate) is shown with the note and an amber tag.
QUIET_RULE_STATUSES = (DesignStatus.SUCCESS, DesignStatus.RULE_NOT_CONFIGURED)


def rule_check_open(snapshot) -> bool:
    """True when the applied Pipe Design result has an open check the user should know about."""
    return snapshot is not None and snapshot.upstream_status not in QUIET_RULE_STATUSES


class DischargePipeSourcePanel(ttk.Frame):
    """One line that says where the pipe values come from: typed by hand, or taken from a Pipe Design result.

    Left to right: the Manual / Pipe Design choice, the result to use (only while one is chosen or in use), a short
    summary of the values, the status tag, and the Update / Keep actions (only when the result changed). Without any
    Pipe Design result the line says so and offers the way to Pipe Design. Nothing is hidden behind a button, and the
    longer texts (revision, full status) are in the tooltips.

    The line is always one line high. The summary never wraps: on a narrow window the end of it is cut (the tooltip
    has all of it). A summary that wrapped would change the height of the page with its width, and a page whose height
    follows its width can start a layout loop.
    """

    def __init__(self, parent: tk.Misc, workflow: DischargeWorkflow,
                 translate: Callable[[str], str], changed: Callable[[bool], None]) -> None:
        """Build the strip for either owner (Discharge or Suction)."""
        super().__init__(parent, style="PipeStrip.TFrame", padding=(MD, SM))
        self.workflow = workflow
        self._translate = translate
        self._changed = changed
        self.source_factory: Callable[[PipeSelection | None], PipeSelection] | None = None
        self._selected_id: UUID | None = None
        self._pending_link = False
        self._source_ids: list[UUID] = []
        self._source = tk.StringVar()
        self._status = tk.StringVar()
        self._details = tk.StringVar()
        self._error = tk.StringVar()
        self._summary = ""
        self._summary_style = "PipeStripHint.TLabel"
        self.columnconfigure(3, weight=1)
        self._caption = ttk.Label(self, style="PipeStripCaption.TLabel")
        self._caption.grid(row=0, column=0, sticky="w", padx=(0, MD))
        self._mode_box = SegmentedControl(self, ("", ""), self._choose_mode)
        self._mode_box.grid(row=0, column=1, sticky="w", padx=(0, MD))
        self._editor = ttk.Frame(self, style="PipeStripInner.TFrame")
        self._source_box = ttk.Combobox(self._editor, textvariable=self._source, state="readonly", width=22)
        self._source_box.grid(row=0, column=0)
        self._source_box.bind("<<ComboboxSelected>>", self._choose_source)
        self._choice_hint = Tooltip(self._source_box, "", wraplength=280)
        self._summary_label = ttk.Label(self, style="PipeStripHint.TLabel", anchor="w")
        self._summary_label.grid(row=0, column=3, sticky="ew", padx=(0, MD))
        self._summary_hint = Tooltip(self._summary_label, "", wraplength=360)
        self._status_label = ttk.Label(self, style="PipeStripPillNeutral.TLabel")
        self._status_label.grid(row=0, column=4, sticky="e", padx=(0, SM))
        self._status_hint = Tooltip(self._status_label, "", wraplength=280)
        self._buttons: dict[str, ttk.Button] = {}
        self._action_hints = {}
        for column, (key, command) in enumerate((("update", self._update), ("keep", self._keep)), start=5):
            button = ttk.Button(self, command=command)
            button.ysh_compact = True  # as high as the other controls of the line, so the line keeps its height
            button.grid(row=0, column=column, sticky="e", padx=(0, SM))
            self._buttons[key] = button
            self._action_hints[key] = Tooltip(button, "", wraplength=280)
        self._goto_button = ttk.Button(self, command=self._goto_pipe_design)
        self._goto_button.ysh_compact = True
        self._goto_button.grid(row=0, column=7, sticky="e")
        self.refresh_texts()

    def refresh_texts(self) -> None:
        """Translate the strip without changing source, snapshots or calculations."""
        self._caption.configure(text=self._translate("discharge.pipe.section"))
        self._mode_box.configure(values=(self._translate("discharge.pipe.manual"),
                                        self._translate("pipe_strip.mode.linked")))
        for key, button in self._buttons.items():
            button.configure(text=self._translate(f"discharge.pipe.{key}"))
        self._goto_button.configure(text=self._translate("discharge.pipe.goto"))
        self.render()

    def render(self) -> None:
        """Render applied metadata, retaining historical details when stale/missing."""
        state = self.workflow.pipe_input
        linked = state.mode is PipeInputMode.LINKED
        pending = getattr(self, "_pending_link", False)
        self._mode_box.current(1 if linked or pending else 0)
        sources = self.workflow.available_sources()
        self._source_ids = [s.selection_id for s in sources]
        if (self._selected_id not in self._source_ids and state.snapshot
                and state.snapshot.source_selection_id in self._source_ids):
            self._selected_id = state.snapshot.source_selection_id
        labels = [self._label(s, index) for index, s in enumerate(sources, 1)]
        self._source_box.configure(values=labels)
        if self._selected_id in self._source_ids:
            self._source_box.current(self._source_ids.index(self._selected_id))
        else:
            self._selected_id = None
            self._source.set("")
        status = self._translate(f"discharge.pipe.status.{state.status.value}")
        if state.kept_current:
            status += " · " + self._translate("discharge.pipe.kept")
        self._status.set(status)
        snapshot = state.snapshot
        current = self.workflow.source(snapshot.source_selection_id) if snapshot else None
        details = "" if sources else self._translate("discharge.pipe.no_available")
        summary = self._translate("pipe_strip.manual_hint" if sources else "discharge.pipe.no_available")
        summary_style = "PipeStripHint.TLabel"
        if snapshot:
            values = snapshot.values
            name = pipe_source_name(self._translate, values.standard_code, values.nominal_diameter, snapshot.source_revision)
            selected = self.workflow.source(self._selected_id) if self._selected_id else None
            same = selected and selected.selection_id == snapshot.source_selection_id and selected.revision == snapshot.source_revision
            prefix = self._translate("selection.values") if same else self._translate("selection.applied") + ": " + name
            numbers = (f"Di {format_user_number(values.actual_internal_diameter_mm)} mm · "
                       f"Q {format_user_number(values.flow_rate_m3_h)} m³/h")
            details = f"{prefix} → {numbers}"
            if rule_check_open(snapshot):
                details += " · " + self._translate("discharge.pipe.provisional")
            if linked:
                summary, summary_style = numbers, "PipeStripSummary.TLabel"
                if (state.status is PipeLinkStatus.LINKED_STALE and current is not None
                        and self._nominal(current.nominal_diameter) != self._nominal(values.nominal_diameter)):
                    summary = f"{self._nominal(values.nominal_diameter)} → {self._nominal(current.nominal_diameter)}"
                if rule_check_open(snapshot):
                    summary += " · " + self._translate("pipe_strip.provisional")
        self._details.set(details)
        self._open_check = bool(linked and rule_check_open(snapshot))
        self._summary, self._summary_style = summary, summary_style
        selected = self.workflow.source(self._selected_id) if self._selected_id else None
        if hasattr(self, "_choice_hint"):
            self._choice_hint.set_text(self._translate("selection.pipe_preview", source=pipe_source_name(self._translate, selected.selected_standard_code, selected.nominal_diameter, selected.revision)) if selected else "")
            for action, hint in self._action_hints.items():
                hint.set_text(self._translate("selection.pipe_update" if action == "update" else "selection.keep"))
        self._buttons["update"].configure(state="normal" if current and current.selection_id in self._source_ids else "disabled")
        self._buttons["keep"].configure(state="disabled" if state.status in (
            PipeLinkStatus.MANUAL, PipeLinkStatus.LINKED_SYNCED) else "normal")
        stale = linked and state.status not in (PipeLinkStatus.MANUAL, PipeLinkStatus.LINKED_SYNCED)
        for action in ("update", "keep"):
            button = self._buttons[action]
            (button.grid if stale else button.grid_remove)()
        self._apply_editor(bool(sources))
        self._present(state, bool(sources), linked or pending)

    def _present(self, state, has_sources: bool, choosing: bool) -> None:
        """The parts that depend on the mode: the result list, the Pipe Design option, the status tag and the summary."""
        if has_sources and choosing:
            self._source_box.grid()
        else:
            self._source_box.grid_remove()
        self._mode_box.set_enabled(1, has_sources or state.mode is PipeInputMode.LINKED or getattr(self, "_pending_link", False))
        if has_sources or state.mode is PipeInputMode.LINKED:
            key = "kept" if state.kept_current else state.status.value
            current = "Warning" if self._open_check else "Success"  # "Current" is not "checked": the note says so
            kind = "Warning" if state.kept_current else {
                PipeLinkStatus.MANUAL: "Neutral", PipeLinkStatus.LINKED_SYNCED: current}.get(state.status, "Warning")
            self._status_label.configure(text=self._translate(f"pipe_strip.pill.{key}"), style=f"PipeStripPill{kind}.TLabel")
            self._status_label.grid()
        else:
            self._status_label.grid_remove()
        if hasattr(self, "_status_hint"):
            self._status_hint.set_text(self._status.get())
        self._show_summary()

    def _show_summary(self) -> None:
        """A problem the person must see replaces the summary until they act on it; the tooltip has the whole text."""
        error = self._error.get()
        self._summary_label.configure(text=error or self._summary,
                                      style="PipeStripError.TLabel" if error else self._summary_style)
        if hasattr(self, "_summary_hint"):
            linked = self.workflow.pipe_input.mode is PipeInputMode.LINKED
            self._summary_hint.set_text(error or (self._details.get() if linked else ""))

    @staticmethod
    def _nominal(value: object) -> str:
        text = str(value)
        return "OD " + format_input_number(text[3:]) if text.startswith("OD ") else text

    def _apply_editor(self, has_sources: bool) -> None:
        """Once there is a pipe result to link to, the result list can be shown; before that the strip says what to do
        next (go to Pipe Design) instead of showing an empty list."""
        if has_sources:
            self._editor.grid(row=0, column=2, sticky="w", padx=(0, MD))
            self._goto_button.grid_remove()
        else:
            self._editor.grid_remove()
            self._goto_button.grid()

    def _goto_pipe_design(self) -> None:
        """Ask the main window to show the Pipe Design tab (decoupled from the window object)."""
        self.event_generate("<<YSHShowPipeDesign>>", when="tail")

    def reset_choice(self) -> None:
        """Clear transient source-choice intent at project/page boundaries."""
        self._pending_link = False
        self._selected_id = None
        self._error.set("")
        self.render()

    def _label(self, source: PipeSelection, index: int) -> str:
        return f"{index}. "+pipe_choice_name(self._translate,source.selected_standard_code,source.nominal_diameter,source.revision)

    def _choose_source(self, _event: object = None) -> None:
        index = self._source_box.current()
        self._selected_id = self._source_ids[index] if index >= 0 else None
        if getattr(self, "_pending_link", False) or self.workflow.pipe_fields_readonly:
            self._link()  # A visible user choice is an explicit apply action.
        else:
            self.render()

    def _choose_mode(self, _event: object = None) -> None:
        if self._mode_box.current() == 1:
            sources = self.workflow.available_sources()
            if not sources:
                self._pending_link = False
                self._error.set(self._translate("discharge.pipe.no_available"))
                self.render()
                return
            if self._selected_id not in {s.selection_id for s in sources}:
                self._selected_id = sources[0].selection_id if len(sources) == 1 else None
            if self._selected_id is None:
                self._pending_link = True
                self._error.set(self._translate("discharge.pipe.select_source"))
                self.render()
            else:
                self._link()
        elif self.workflow.pipe_fields_readonly:
            self._pending_link = False
            self.workflow.manual()
            self._finish(True)
        else:
            self._pending_link = False
            self._error.set("")
            self.render()

    def _link(self) -> None:
        if self._selected_id is None:
            self._error.set(self._translate("discharge.pipe.select_source"))
            self.render()
            return
        try:
            self.workflow.link(self._selected_id)
            self._pending_link = False
            self._finish(True)
        except ValueError:
            self._error.set(self._translate("discharge.pipe.unavailable"))
            self.render()

    def _publish(self) -> None:
        if self.source_factory is None:
            return
        try:
            previous = self.workflow.source(self._selected_id) if self._selected_id else None
            selection = self.source_factory(previous)
            self.workflow.publish(selection)
            self._selected_id = selection.selection_id
            self._finish(False)
        except ValidationError as error:
            proxy = type("TranslatorProxy", (), {"translate": self._translate})()
            self._error.set(render_validation_issue(error.issue, proxy))
            self._show_summary()
        except Exception:
            logging.getLogger(__name__).exception("Unable to prepare discharge pipe source")
            self._error.set(self._translate("validation.unexpected_error"))
            self._show_summary()

    def _update(self) -> None:
        self.workflow.update()
        self._finish(True)

    def _keep(self) -> None:
        self.workflow.keep_current()
        self._finish(False)

    def _finish(self, inputs_changed: bool) -> None:
        self._error.set("")
        self.render()
        self._changed(inputs_changed)


# The old name remains an import-compatible alias for Phase 8 integrations.
PipeSourcePanel = DischargePipeSourcePanel
