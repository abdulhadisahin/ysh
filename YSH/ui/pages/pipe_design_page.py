"""TTK page for Version 1 pipe design."""
from __future__ import annotations
from ui.material_labels import material_choice_label, material_label
import math
import logging
import tkinter as tk
from ui.widgets.input_guidance import localize_guidance
from uuid import UUID
from collections.abc import Callable
from tkinter import ttk
from ui.widgets.advanced_group import AdvancedGroup
from ui.widgets.inline_validation import NON_NEGATIVE, FieldRule, attach_rules
from ui.widgets.numeric_input import numeric_entry, numeric_pair
from engineering.assumptions import CUNI_STRESS_DEFAULT_MPA, DEFAULT_ASSUMPTIONS, CalculationAssumptions
from engineering.pipe_design.models import PipeDiameterInput, WallThicknessInput
from engineering.input_parsing import parse_engineering_float
from engineering.manual_values import BASE_WALL, WALL_STEPS, ManualApplied
from ui.manual_entry import ManualEntrySet
from ui.widgets.manual_value_block import ManualValueBlock
from engineering.pipe_material_family import family_of
from engineering.turk_loydu_table_8_9 import view_for
from core.bend_radius import (
    BEND_RADIUS_MODES,
    DEFAULT_BEND_RADIUS_MODE,
    automatic_bend_radius_mm,
    bend_radius_mode,
    bend_mode_from_state,
    bend_radius_ratio,
)
from core.engineering_context import LINE_ROLES, warning_fluid_for_circuit
from engineering.warning_rules import evaluate_velocity, MAN_EVERLLENCE_SOURCE_ID
from engineering.pipe_design.rules import evaluate_fuel_velocity_criterion
from ui.formatting import format_input_number, format_user_number
from i18n.translator import Translator
from i18n.validation import render_validation_issue
from engineering.validation import ValidationError, ValidationIssue
from services.pipe_design_service import PipeDesignService
from services.pipe_size_service import PipeSizeService
from ui.widgets.formula_view import FormulaReferencePanel, FormulaSection
from ui.widgets.engineering_warning_panel import EngineeringWarningPanel
from ui.widgets.engineering_components import EmptyState
from ui.widgets.rounded_button import RoundedButtonPalette, RoundedImageButton
from ui.dialogs.turk_loydu_table_8_9_dialog import TurkLoyduTable89Dialog
from ui.widgets.cards import (
    CalculationCard,
    InputCard,
    ResultCard,
    SectionHeader,
    SurfaceCard,
)
from ui.theme import colors
from ui.theme.spacing import MD, SM, LG
from ui.theme import pipe_pilot as pilot

from ui.widgets.calculation_presentation import calculation_button, set_result_state
from ui.pages.pipe_wall_choice import WallChoiceController


_DN_WARNING_TRANSLATION_KEYS = {
    "no_suitable_dn": "pipe.warning.no_suitable_dn",
    "pipe_size_library_empty": "pipe.warning.pipe_size_library_empty",
    "selected_standard_empty": "pipe.warning.selected_standard_empty",
}

# Wall form grid: up to three input-group columns plus one spare column that takes the slack.
_WALL_COLUMNS = 4
# Wall inputs folded behind "Gelişmiş": an error in one of them opens the fold.
_FOLDED_WALL_FIELDS = frozenset({"field.safety_factor", "field.weld_factor", "field.corrosion_allowance", "field.bend_radius"})

_PIPE_BUTTON_PALETTE = RoundedButtonPalette(
    normal=(pilot.PIPE_DARK, pilot.PIPE_ACCENT),
    hover=(colors.NAVY, pilot.PIPE_ACCENT),
    pressed=(colors.NAVY, pilot.PIPE_DARK),
    disabled=("#5E7181", colors.STRONG_BORDER),
    focus_border=pilot.PIPE_ACCENT,
)
_PIPE_NEUTRAL_BUTTON_PALETTE = RoundedButtonPalette(
    normal=(colors.CARD_SURFACE, colors.STRONG_BORDER),
    hover=(colors.SECONDARY_SURFACE, colors.STRONG_BORDER),
    pressed=("#E4EAF2", colors.BORDER),
    disabled=(colors.SECONDARY_SURFACE, colors.BORDER),
    focus_border=colors.NAVY,
)
_PIPE_FORMULA_BUTTON_PALETTE = RoundedButtonPalette(
    normal=(colors.FORMULA_SOFT, colors.FORMULA),
    hover=(colors.PIPE_HOVER_SOFT, colors.FORMULA),
    pressed=(colors.PIPE_PRESSED_SOFT, colors.PIPE_DEEP),
    disabled=("#F4F0E7", "#D8CFBA"),
    focus_border=colors.FORMULA,
)
_PIPE_RECOMMENDED_BUTTON_PALETTE = RoundedButtonPalette(
    normal=(colors.CARD_SURFACE, pilot.PIPE_BORDER),
    hover=(pilot.PIPE_SOFT, pilot.PIPE_DARK),
    pressed=(colors.PIPE_PRESSED_SOFT, pilot.PIPE_DARK),
    disabled=(colors.SECONDARY_SURFACE, colors.BORDER),
    focus_border=pilot.PIPE_DARK,
)


class PipeDesignPage(ttk.Frame):
    """Displays the pipe-diameter and wall-thickness workflow."""
    _assumptions = DEFAULT_ASSUMPTIONS  # the project's calculation assumptions (CuNi10Fe allowable stress); set by the main window
    def __init__(
        self,
        parent: tk.Misc,
        service: PipeDesignService,
        translate: Callable[[str], str] | None = None,
    ) -> None:
        """Build a service-backed calculation page."""
        self._translate = translate or Translator().translate
        super().__init__(parent, style="PipePage.TFrame", padding=12)
        self._service = service
        self._message = tk.StringVar(value=self._t("message.ready"))
        self._diameter_summary = tk.StringVar(value="—")
        self._diameter_value = tk.StringVar(value="—")
        self._diameter_standard = tk.StringVar(value="—")
        self._diameter_dn = tk.StringVar(value="—")
        self._recommended_outside_diameter = tk.StringVar(value="—")
        self._wall_summary = tk.StringVar(
            value=self._t("message.no_current_wall_calculation")
        )
        self._wall_value = tk.StringVar(value="—")
        self._manual_boxes = ManualEntrySet(WALL_STEPS)  # the minimum wall thickness s can be typed over
        self._wall_supporting = tk.StringVar(value="—")
        self._wall_allowable = tk.StringVar(value="—")
        self._wall_base = tk.StringVar(value="—")
        self._wall_bend = tk.StringVar(value="—")
        self._bend_ratio = tk.StringVar(value="")
        self._wall_corrosion = tk.StringVar(value="—")
        self._wall_standard_basis = {}
        self._wall_stress_basis = {}
        self._wall_choices = WallChoiceController(self)
        self._wall_standard_text = tk.StringVar(value="—")
        self._wall_nominal_value = tk.StringVar(value="—")
        self._fields = {key: tk.StringVar() for key in ("q","v","da","pc","rp","sf","wf","c","r")}
        self._bend = tk.BooleanVar()
        self._bend_mode = tk.StringVar(value="NO_BEND")
        self._bend_mode_labels: dict[str, str] = {}
        self._bend_mode_codes: dict[str, str] = {}
        self._manual_bend_radius_mm = ""
        self._last_bend_mode = DEFAULT_BEND_RADIUS_MODE
        self._source = tk.StringVar(value=self._t("selection.standard"))
        self._material = tk.StringVar()
        self._circuit = tk.StringVar()
        self._project_circuit_display = tk.StringVar(value=self._t('context.none.system'))
        self._line_role = tk.StringVar(value=self._t("message.select"))
        self._line_role_codes: dict[str, str] = {}
        self._circuit_codes: dict[str, str] = {}
        self._circuit_defaults: dict[str, float] = {}
        self._circuit_names: dict[str, str] = {}
        self._circuit_default_c = tk.StringVar(value="—")
        self._circuit_used_c = tk.StringVar(value="—")
        self._corrosion_allowance_override = False
        self._pipe_standard = tk.StringVar()
        self._pipe_standard_codes: dict[str, str] = {}
        self._pipe_standard_names: dict[str, str] = {}
        self._material_ids: dict[str, UUID] = {}
        self._diameter_result: dict[str, object] = {}
        self._diameter_warning_velocity_m_s: float | None = None
        self._diameter_warning_codes: list[str] = []
        self._engineering_findings = ()
        self._wall_result: dict[str, object] = {}
        self._formula_text = ""
        self._manual_da_override = False
        self._display_places = 2
        self._dirty_callback: Callable[[], None] | None = None
        self._suppress_dirty = True
        self._widgets: list[tk.Misc] = []
        self._entries: dict[str, tk.Misc] = {}
        # Keep a visible, parseable engineering default even if library-default
        # loading is temporarily unavailable during page construction.
        self._fields["wf"].set(format_input_number(1.0))
        self._fields["sf"].set(format_input_number(1.8))
        self._load_defaults()
        self._build()
        self._load_line_roles()
        self._load_bend_modes()
        self._load_pipe_standards()
        self._load_circuits()
        self._load_materials()
        self._set_source_mode()
        self.set_workspace_enabled(True)
        self._suppress_dirty = False
        for variable in (self._fields["q"], self._fields["v"], self._pipe_standard):
            variable.trace_add("write", self._on_part1_change)
        for variable in (
            self._fields["da"], self._fields["pc"], self._fields["rp"],
            self._fields["sf"], self._fields["wf"], self._fields["c"],
            self._fields["r"], self._bend, self._source, self._material,
            self._circuit, self._bend_mode,
        ):
            variable.trace_add("write", self._on_part2_change)
        self._fields["da"].trace_add("write", self._on_outside_diameter_change)
        self._fields["c"].trace_add("write", self._on_corrosion_allowance_change)
        self._fields["r"].trace_add("write", self._on_bend_radius_change)
    def set_dirty_callback(self, callback: Callable[[], None]) -> None:
        """Register the workspace callback used for genuine user edits."""
        self._dirty_callback=callback
    def _mark_dirty(self) -> None:
        if self._dirty_callback is not None:
            self._dirty_callback()

    def _wall_choice_event(self, action: str, *args: object) -> None:
        """Forward a page event to the wall-selection controller (a bare test page has none)."""
        controller = self.__dict__.get("_wall_choices")
        if controller is not None:
            getattr(controller, action)(*args)

    def _wall_choice_state(self) -> dict[str, object]:
        """The controller's saved state, or nothing on a bare test page."""
        controller = self.__dict__.get("_wall_choices")
        return controller.export() if controller is not None else {}

    def _on_part1_change(self,*_args:object)->None:
        if not self._suppress_dirty:
            self._diameter_result = {}
            self._diameter_warning_velocity_m_s = None
            self._diameter_warning_codes = []
            self._engineering_findings = ()
            if hasattr(self, "_warning_panel"):
                self._warning_panel.set_findings(())
            self._formula_text = ""
            self._message.set(self._t("message.ready"))
            self._update_diameter_summary()
            self._wall_choice_event("render")
            if hasattr(self, "_formula_panel"):
                self._refresh_formula_panel()
            self._mark_dirty()

    def _on_part2_change(self,*_args:object)->None:
        if not self._suppress_dirty:
            self.__dict__.pop("_formula_selection", None)
            self._wall_result = {}
            self._wall_choice_event("invalidate")
            self._formula_text = ""
            self._message.set(self._t("message.ready"))
            self._update_wall_summary()
            if hasattr(self, "_formula_panel"):
                self._refresh_formula_panel()
            self._mark_dirty()

    def _on_outside_diameter_change(self, *_args: object) -> None:
        """Track a genuine current-calculation outside-diameter override."""
        if not self._suppress_dirty:
            self._manual_da_override = True
            self._refresh_automatic_bend_radius()
        self._update_bend_ratio()

    def _on_bend_radius_change(self, *_args: object) -> None:
        """Retain only a Manual R entry as a manual bend-radius value."""
        if not self._suppress_dirty and self._selected_bend_mode_code() == "MANUAL":
            self._manual_bend_radius_mm = self._fields["r"].get()
        self._update_bend_ratio()

    def _update_bend_ratio(self) -> None:
        """Show R/da beside R; informational only, it never changes a result."""
        variable = self.__dict__.get("_bend_ratio")
        if variable is None:
            return
        text = ""
        if self._selected_bend_mode_code() != "NO_BEND":
            try:
                ratio = bend_radius_ratio(self._number("r"), self._number("da"))
            except (ValidationError, ValueError):
                ratio = None
            if ratio is not None:
                text = self._translate("pipe.bend_ratio", ratio=format_user_number(ratio))
                if ratio < 1.0:
                    text += "\n" + self._translate("pipe.bend_ratio_tight")
        variable.set(text)

    def _on_corrosion_allowance_change(self, *_args: object) -> None:
        """Keep a manual c entry local to the current calculation."""
        if not self._suppress_dirty:
            self._corrosion_allowance_override = True
            self._update_circuit_summary()
    def _set_widget_state(self, widget: tk.Misc, state: str) -> None:
        """Apply a Tk state to a widget and its descendants when supported."""
        try:
            widget.configure(state=state)
        except (AttributeError, tk.TclError):
            pass

        try:
            for child in widget.winfo_children():
                self._set_widget_state(child, state)
        except Exception:
            pass

    def set_workspace_enabled(self, enabled: bool) -> None:
        """Enable or disable the calculation page for project ownership."""
        state = "normal" if enabled else "disabled"
        for widget in getattr(self, "_widgets", []):
            self._set_widget_state(widget, state)
        panel = getattr(self, "_wall_panel", None)
        if panel is not None:
            panel.set_enabled(enabled)
    def export_state(self)->dict[str,object]:
        """Return every page-owned input, selection, result, and display state."""
        material_id = self._material_ids.get(self._material.get())
        return {
            "pipe_selection_id": str(self._source_selection_id) if getattr(self, "_source_selection_id", None) else None,
            "fields": {key: value.get() for key, value in self._fields.items()},
            "pipe_standard_code": self._selected_pipe_standard_code(),
            "circuit_code": self._selected_circuit_code(),
            "line_role": self._selected_line_role_code(),
            "corrosion_allowance_manual_override": self._corrosion_allowance_override,
            "bend_enabled": self._bend.get(),
            "bend_mode": self._selected_bend_mode_code(),
            "manual_bend_radius_mm": self._manual_bend_radius_mm,
            "source_mode": self._t("message.material_source") if self._using_library_source() else self._t("message.manual_source"),
            "material_id": None if material_id is None else str(material_id),
            "material_label": self._material.get(),
            "manual_outside_diameter_override": self._manual_da_override,
            "diameter_result": dict(self._diameter_result),
            "diameter_warning_velocity_m_s": self._diameter_warning_velocity_m_s,
            "wall_result": dict(self._wall_result),
            "manual": self._manual_boxes.to_state(),
            "wall_standard_basis": dict(self._wall_standard_basis),
            "wall_stress_basis": dict(self._wall_stress_basis),
            **self._wall_choice_state(),
            "message": self._message.get(),
            "formula_text": self._formula_text,
            "display_decimal_places": self._display_places,
            "batch_diameter_rows": self._batch_diameter.export_inputs(),
        }
    def load_state(self,state:dict[str,object])->None:
        """Restore saved page state without marking the workspace dirty."""
        self.__dict__.pop("_diameter_formula_result", None)
        self.__dict__.pop("_wall_formula_result", None)
        self.__dict__.pop("_formula_selection", None)
        try:
            self._source_selection_id = UUID(str(state["pipe_selection_id"])) if state.get("pipe_selection_id") else None
        except (ValueError, TypeError):
            self._source_selection_id = None
        standard_missing = False
        circuit_missing = False
        previous_suppress=self._suppress_dirty;self._suppress_dirty=True
        try:
            self._load_materials()
            fields=state.get("fields",{})
            if isinstance(fields,dict):
                for key,value in fields.items():
                    if key in self._fields:self._fields[key].set(format_input_number(value))
            self._bend.set(bool(state.get("bend_enabled",False)))
            saved_mode = state.get("bend_mode") if isinstance(state.get("bend_mode"), str) else None
            legacy_radius = fields.get("r", "") if isinstance(fields, dict) else ""
            saved_manual_radius = state.get("manual_bend_radius_mm")
            if saved_manual_radius is None and saved_mode in (None, "MANUAL"):
                saved_manual_radius = legacy_radius
            self._manual_bend_radius_mm = (
                str(saved_manual_radius) if isinstance(saved_manual_radius, (str, int, float)) else ""
            )
            self._select_bend_mode(
                bend_mode_from_state(saved_mode, self._bend.get(), radius_present=legacy_radius not in (None, "")),
                preserve_manual=False,
            )
            saved_standard = state.get("pipe_standard_code")
            standard_missing = isinstance(saved_standard, str) and bool(saved_standard.strip()) and not self._select_pipe_standard(saved_standard)
            if not isinstance(saved_standard, str) or not saved_standard.strip():
                self._select_pipe_standard(None)
            saved_circuit = state.get("circuit_code")
            circuit_missing = isinstance(saved_circuit, str) and bool(saved_circuit.strip()) and not self._select_circuit(saved_circuit, apply_default=False)
            if not isinstance(saved_circuit, str) or not saved_circuit.strip():
                self._select_circuit(None, apply_default=False)
            self._select_line_role(state.get("line_role") if isinstance(state.get("line_role"), str) else None)
            self._corrosion_allowance_override = bool(state.get("corrosion_allowance_manual_override", False))
            stored_source = str(state.get("source_mode", "Material Library"))
            manual_source = stored_source in {"Manual", "manual", "Manuel", self._t("message.manual_source")}
            self._source.set(self._t("message.manual_source" if manual_source else "selection.standard"))
            self._diameter_result = dict(state.get("diameter_result", {}))
            saved_velocity = state.get("diameter_warning_velocity_m_s")
            self._diameter_warning_velocity_m_s = float(saved_velocity) if isinstance(saved_velocity, (int, float)) and not isinstance(saved_velocity, bool) else None
            self._diameter_warning_codes = self._warning_codes_from_result()
            self._wall_result = dict(state.get("wall_result", {}))
            self._manual_boxes.load_state(state.get("manual"))
            self._wall_standard_basis = dict(state.get("wall_standard_basis", {}))
            self._wall_stress_basis = dict(state.get("wall_stress_basis", {}))
            self._manual_da_override = bool(state.get("manual_outside_diameter_override", False))
            self._display_places = 2
            saved_id = state.get("material_id")
            selected = ""
            if isinstance(saved_id, str):
                selected = next((label for label, identifier in self._material_ids.items() if str(identifier) == saved_id), "")
            self._material.set(selected)
            self._set_source_mode(reset_value=False)
            # Preserve the legacy reload boundary; translating a label must not refresh Rp0,2.
            if stored_source == "Material Library" and selected:
                self._load_selected_material()
            self._formula_text = str(state.get("formula_text", ""))
            self._wall_choice_event("load", state)
            self._message.set(
                self._t("validation.circuit_not_found") if circuit_missing else self._t("validation.pipe_standard_not_found")
                if standard_missing or circuit_missing
                else self._t("message.ready") if state.get("message", "Ready") == "Ready"
                else str(state["message"])
            )
            self._batch_diameter.load_inputs(state.get('batch_diameter_rows',[]))
        finally:self._suppress_dirty=previous_suppress
        self._update_diameter_summary()
        self._update_wall_summary()
        self._wall_choice_event("render")
        self._refresh_diameter_warning_message()
        self._evaluate_velocity_warning()
        self._refresh_formula_panel()
    def clear_state(self)->None:
        """Clear project-specific values and reload saved engineering defaults."""
        self._source_selection_id = None
        self._wall_standard_basis = {}
        self._wall_stress_basis = {}
        self._manual_boxes.reset()
        self._wall_choice_event("reset")
        self._batch_diameter.load_inputs([])
        previous_suppress=self._suppress_dirty;self._suppress_dirty=True
        try:
            for field in self._fields.values():field.set("")
            self._select_pipe_standard(None)
            self._select_circuit(None)
            self._select_line_role(None)
            self._bend.set(False);self._select_bend_mode("NO_BEND", preserve_manual=False);self._manual_bend_radius_mm="";self._source.set(self._t("selection.standard"));self._material.set("");self._message.set(self._t("message.ready"));self._diameter_result={};self._diameter_warning_velocity_m_s=None;self._diameter_warning_codes=[];self._wall_result={};self._formula_text="";self._manual_da_override=False;self._corrosion_allowance_override=False;self._load_defaults();self._set_source_mode()
        finally:self._suppress_dirty=previous_suppress
        self._update_diameter_summary()
        self._update_wall_summary()
        self._wall_choice_event("render")
        self._update_circuit_summary()

    def _clear_user_state(self) -> None:
        """Clear user values while retaining default constants and reporting dirtiness."""
        old_source = getattr(self, "_source_selection_id", None)
        self.clear_state()
        if old_source is not None and callable(getattr(self, "_source_removed", None)):
            self._source_removed(old_source)
        self._mark_dirty()
    def _load_defaults(self) -> None:
        """Load saved library constants into current-calculation UI fields."""
        try:
            values = self._service.get_current_constants()
            self._fields["pc"].set(format_input_number(values["design_pressure_bar"]))
            self._fields["sf"].set(format_input_number(values["safety_factor"]))
            self._fields["wf"].set(format_input_number(values["weld_factor"]))
            self._fields["c"].set(format_input_number(values["corrosion_allowance_mm"]))
            self._display_places = 2
        except ValueError as error:
            self._message.set(self._t("validation.unexpected_error"))
    def _build(self) -> None:
        """Compose the two-stage Pipe workflow from frame-based engineering surfaces."""
        self.columnconfigure(0, weight=1)
        self._header = SectionHeader(
            self,
            self._translate("page.pipe.title"),
            self._translate("page.pipe.description"),
            style="PipePageHeader.TFrame", title_style="PipePageTitle.TLabel",
            description_style="PipePageDescription.TLabel",
        )
        self._header.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        # A reference document, not a calculation control: it works without a project and is never disabled with the form.
        self._header.set_action(self._translate("pipe.open_standards_pdf"), self._open_standards_pdf)

        inputs = ttk.Frame(self, style="PipePage.TFrame")
        inputs.grid(row=1, column=0, sticky="ew")
        self._layout_container = inputs
        inputs.columnconfigure(0, minsize=420, weight=6)
        inputs.columnconfigure(1, minsize=300, weight=4)

        # Stable stage markers provide hierarchy without changing either
        # calculation workflow or the persisted state behind it.
        self._diameter_stage_label = ttk.Label(
            inputs,
            text=self._translate("pipe.stage.diameter"),
            style="PipeStage.TLabel",
        )
        self._diameter_stage_label.grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, SM)
        )

        self._diameter_inputs = SurfaceCard(
            inputs,
            self._translate("section.pipe_diameter_inputs"),
            style="PipeInputCard.TFrame",
            padding=(LG, MD),
            title_style="PipeInputCardTitle.TLabel",
            content_style="PipeInputCardContent.TFrame",
        )
        diameter_inputs = self._diameter_inputs
        self._diameter_inputs.columnconfigure(0, weight=1)
        diameter_inputs.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        diameter_form = diameter_inputs.content
        diameter_form.workspace_surface_role="input"
        self._diameter_form = diameter_form
        diameter_form.columnconfigure(1, weight=1)
        diameter_form.columnconfigure(3, weight=1)

        self._diameter_result_card = SurfaceCard(
            inputs,
            self._translate("result.calculated_diameter"),
            style="PipeResultCard.TFrame",
            title_style="PipeResultCardTitle.TLabel",
            content_style="PipeResultCardContent.TFrame",
            accent_style="PipeResultAccent.TFrame",
            padding=(10, 8),
        )
        diameter_result = self._diameter_result_card
        self._diameter_result_card.columnconfigure(0, weight=1)
        diameter_result.grid(row=1, column=1, sticky="nsew", padx=(6, 0))
        diameter_metrics = diameter_result.content
        diameter_metrics.columnconfigure(0, weight=0)
        diameter_metrics.columnconfigure(1, weight=0)
        self._diameter_key = self._key_box(diameter_metrics)
        self._diameter_key.grid(row=0, column=0, columnspan=2, sticky="w")
        self._diameter_metric_label = ttk.Label(
            self._diameter_key,
            text=self._translate("result.calculated_diameter"),
            style="PipeResultMetricLabel.TLabel",
        )
        self._diameter_metric_label.grid(row=0, column=0, columnspan=2, sticky="w")
        self._diameter_metric_value = ttk.Label(
            self._diameter_key,
            textvariable=self._diameter_value,
            style="PipeResultMetricValue.TLabel",
        )
        self._diameter_metric_value.grid(row=1, column=0, sticky="w")
        self._diameter_unit_label = ttk.Label(
            self._diameter_key,
            text="mm",
            style="PipeResultMetricUnit.TLabel",
        )
        self._diameter_unit_label.grid(row=1, column=1, sticky="sw", padx=(SM, 0))
        self._diameter_standard_label = ttk.Label(
            diameter_metrics,
            text=self._translate("field.pipe_standard"),
            style="PipeMetricLabel.TLabel",
        )
        self._diameter_standard_label.grid(row=2, column=0, sticky="w", pady=(8, 0))
        self._diameter_standard_value = ttk.Label(
            diameter_metrics,
            textvariable=self._diameter_standard,
            style="PipeSupportingValue.TLabel",
        )
        self._diameter_standard_value.grid(row=3, column=0, sticky="w")
        self._diameter_dn_label = ttk.Label(
            diameter_metrics,
            text=self._translate("result.recommended_nominal_size"),
            style="PipeMetricLabel.TLabel",
        )
        self._diameter_dn_label.grid(row=4, column=0, sticky="w", pady=(8, 0))
        self._diameter_dn_value = ttk.Label(
            diameter_metrics,
            textvariable=self._diameter_dn,
            style="PipeSecondaryMetric.TLabel",
        )
        self._diameter_dn_value.grid(row=5, column=0, sticky="w")
        self._recommended_outside_label = ttk.Label(
            diameter_metrics,
            text=self._translate("field.pipe_outside_diameter"),
            style="PipeMetricLabel.TLabel",
        )
        self._recommended_outside_label.grid(row=6, column=0, sticky="w", pady=(SM, 0))
        self._recommended_outside_value = ttk.Label(
            diameter_metrics,
            textvariable=self._recommended_outside_diameter,
            style="PipeSupportingValue.TLabel",
        )
        self._recommended_outside_value.grid(row=7, column=0, sticky="w")
        self._use_recommended_pipe_button = calculation_button(
            diameter_metrics,
            text=self._translate("action.use_recommended_pipe"),
            command=self._use_recommended_pipe,
            style="PipeRoundedNeutral.TButton",
            palette=_PIPE_RECOMMENDED_BUTTON_PALETTE,
            radius=7,
            horizontal_padding=14,
            vertical_padding=7,
            state="disabled",
        )
        self._use_recommended_pipe_button.grid(row=8, column=0, sticky="w", pady=(SM, 0))
        self._diameter_steps_button = calculation_button(
            diameter_metrics,
            text=self._translate("action.step_by_step"),
            command=lambda: self._open_formula_step("pipe.D"),
            style="PipeRoundedNeutral.TButton",
            icon_name="formula",
            state="disabled",
        )
        self._diameter_steps_button.grid(row=9, column=0, sticky="w", pady=(SM, 0))
        self._bind_step_link("pipe.D", self._diameter_metric_label, self._diameter_metric_value, self._diameter_unit_label)
        self._pipe_result_metrics=(self._diameter_key,self._diameter_standard_label,self._diameter_standard_value,self._diameter_dn_label,self._diameter_dn_value,self._recommended_outside_label,self._recommended_outside_value,self._use_recommended_pipe_button,self._diameter_steps_button)
        self._pipe_result_empty_state=EmptyState(diameter_metrics,"result",self._translate("guidance.empty.title"),self._translate("guidance.empty.pipe"),image_size=140);self._pipe_result_empty_state.grid(row=0,column=0,columnspan=2,sticky="nsew")

        self._wall_inputs = SurfaceCard(
            inputs,
            self._translate("section.wall_thickness_inputs"),
            style="PipeInputCard.TFrame",
            padding=(LG, MD),
            title_style="PipeInputCardTitle.TLabel",
            content_style="PipeInputCardContent.TFrame",
        )
        wall_inputs = self._wall_inputs
        self._wall_inputs.columnconfigure(0, weight=1)
        self._wall_stage_label = ttk.Label(
            inputs,
            text=self._translate("pipe.stage.wall"),
            style="PipeStage.TLabel",
        )
        self._wall_stage_label.grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(MD, SM)
        )
        wall_inputs.grid(row=4, column=0, columnspan=2, sticky="ew")
        wall_form = wall_inputs.content
        wall_form.workspace_surface_role="input"
        self._wall_form = wall_form
        for column in range(4):
            wall_form.columnconfigure(column, weight=0)
        wall_form.grid_anchor("w")

        material_group = ttk.Frame(wall_form, style="PipeGroup.TFrame")
        design_group = ttk.Frame(wall_form, style="PipeSection.TFrame", padding=(MD, SM))
        allowance_group = ttk.Frame(wall_form, style="PipeGroup.TFrame")
        self._wall_groups = (material_group, design_group, allowance_group)
        # Material first; safety/weld and allowance/bend groups follow below the "Gelişmiş" bar
        # (placed by _reflow_wall_workspace, which also keeps them folded).
        for group, row, column in ((material_group, 0, 0), (design_group, 3, 0), (allowance_group, 3, 1)):
            group.grid(row=row, column=column, sticky="nw", padx=(0, SM))
            group.columnconfigure(1, weight=1)

        pipe_group = ttk.Frame(material_group, style="PipeSection.TFrame", padding=(MD, SM))
        strength_group = ttk.Frame(material_group, style="PipeSection.TFrame", padding=(MD, SM))
        corrosion_group = ttk.Frame(allowance_group, style="PipeSection.TFrame", padding=(MD, SM))
        bend_group = ttk.Frame(allowance_group, style="PipeSection.TFrame", padding=(MD, SM))
        self._semantic_groups = {
            "pipe": pipe_group, "material": strength_group, "safety": design_group,
            "corrosion": corrosion_group, "bend": bend_group,
        }
        self._wall_group_keys = (
            "pipe.group.pipe_data", "pipe.group.strength", "pipe.group.safety",
            "pipe.group.corrosion", "pipe.group.bend",
        )
        for group, target_row in ((pipe_group, 0), (strength_group, 1),
                                  (corrosion_group, 0), (bend_group, 1)):
            group.grid(row=target_row, column=0, columnspan=2, sticky="nw",
                       pady=(MD if target_row else 0, 0))
            group.columnconfigure(1, weight=1)
        self._wall_group_labels = []
        for group, key in zip(self._semantic_groups.values(), self._wall_group_keys):
            label = ttk.Label(group, text=self._translate(key), style="PipeGroupTitle.TLabel")
            label.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, SM))
            self._wall_group_labels.append(label)

        labels = (
            (pipe_group, "da", "field.pipe_outside_diameter", " da", 1),
            (pipe_group, "pc", "field.design_pressure", " pc", 2),
            (strength_group, "rp", "field.yield_strength", "", 2),
            (design_group, "sf", "field.safety_factor", "", 1),
            (design_group, "wf", "field.weld_factor", " (v)", 2),
            (corrosion_group, "c", "field.corrosion_allowance", " c", 1),
            (bend_group, "r", "field.bend_radius_value", " R", 2),
        )
        self._field_labels: dict[str, tuple[ttk.Label, str, str]] = {}
        for parent, key, label_key, suffix, target_row in labels:
            label = ttk.Label(
                parent,
                text=f"{self._translate(label_key)}{suffix}",
                style="PipeField.TLabel",
            )
            label.grid(row=target_row, column=0, sticky="w", pady=3)
            self._field_labels[key] = (label, label_key, suffix)
            unit = {"da": "mm", "pc": "bar", "rp": "MPa", "c": "mm", "r": "mm"}.get(key, "")
            pair, entry = numeric_pair(parent, textvariable=self._fields[key], unit=unit,
                                       style="Pipe.TEntry", unit_style="PipeUnit.TLabel")
            pair.grid(row=target_row, column=1, columnspan=2, padx=(SM, 0), pady=3, sticky="w")
            self._widgets.append(entry)
            self._entries[key] = entry
            if key == "rp":
                self._rp_entry = entry
            if key == "r":
                self._bend_radius_entry = entry

        self._bend_mode_label = ttk.Label(
            bend_group,
            text=self._translate("field.bend_radius"),
            style="PipeField.TLabel",
        )
        self._bend_mode_label.grid(row=1, column=0, sticky="w", pady=3)
        self._bend_mode_box = ttk.Combobox(
            bend_group, textvariable=self._bend_mode, state="readonly", width=16, style="Pipe.TCombobox",
        )
        self._bend_mode_box.grid(row=1, column=1, sticky="w", padx=(SM, 0), pady=3)
        self._bend_mode_box.bind("<<ComboboxSelected>>", self._on_bend_mode_selected)
        self._widgets.append(self._bend_mode_box)
        self._bend_convention_label = ttk.Label(
            bend_group,
            text=self._translate("pipe.bend_radius_convention"),
            style="PipeField.TLabel",
            wraplength=250,
        )
        self._bend_convention_label.grid(row=3, column=0, columnspan=2, sticky="w", pady=(2, SM))

        self._bend_result_label = ttk.Label(bend_group, text=self._translate("result.bend_allowance"),
                                            style="PipeField.TLabel")
        self._bend_result_label.grid(row=4, column=0, sticky="w", pady=2)
        ttk.Label(bend_group, textvariable=self._wall_bend,
                  style="PipeInputValue.TLabel").grid(row=4, column=1, sticky="w", padx=(SM, 0))
        self._no_bend_note = ttk.Label(bend_group, text=self._translate("pipe.no_bend_note"),
                                      wraplength=270, style="PipeInfo.TLabel")
        self._no_bend_note.grid(row=5, column=0, columnspan=2, sticky="w", pady=2)
        self._bend_ratio_label = ttk.Label(bend_group, textvariable=self._bend_ratio,
                                           wraplength=270, style="PipeInfo.TLabel")
        self._bend_ratio_label.grid(row=6, column=0, columnspan=2, sticky="w", pady=2)

        self._circuit_label = ttk.Label(
            diameter_form, text=self._translate("pipe.project_context"), style="PipeField.TLabel"
        )
        self._circuit_label.grid(row=1, column=2, sticky="w", pady=3, padx=(MD, 0))
        self._project_circuit_label = ttk.Label(diameter_form,textvariable=self._project_circuit_display,
                                               style='PipeField.TLabel',wraplength=240)
        self._project_circuit_label.grid(row=1,column=3,sticky='w',padx=(SM,0),pady=3)

        self._pipe_standard_label = ttk.Label(
            diameter_form,
            text=self._translate("field.pipe_standard"),
            style="PipeField.TLabel",
        )
        self._pipe_standard_label.grid(row=1, column=0, sticky="w", pady=3)
        self._pipe_standard_box = ttk.Combobox(
            diameter_form,
            textvariable=self._pipe_standard,
            state="readonly",
            width=24, style="Pipe.TCombobox",
        )
        self._pipe_standard_box.grid(row=1, column=1, padx=(SM, 0), pady=3, sticky="w")
        self._pipe_standard_box.bind("<<ComboboxSelected>>", self._on_pipe_standard_selected)
        self._widgets.append(self._pipe_standard_box)

        for target_row, label_column, key, label_key, suffix in (
            (2, 0, "q", "field.flow_rate", " Q (m³/h)"),
            (2, 2, "v", "field.design_velocity", " V (m/s)"),
        ):
            label = ttk.Label(
                diameter_form,
                text=f"{self._translate(label_key)}{suffix}",
                style="PipeField.TLabel",
            )
            label.grid(row=target_row, column=label_column, sticky="w", pady=3, padx=((0 if label_column == 0 else MD), 0))
            self._field_labels[key] = (label, label_key, suffix)
            entry = numeric_entry(diameter_form, textvariable=self._fields[key], style="Pipe.TEntry")
            entry.grid(row=target_row, column=label_column + 1, padx=(SM, 0), pady=3, sticky="w")
            self._widgets.append(entry)
            self._entries[key] = entry

        self._source_label = ttk.Label(
            strength_group,
            text=self._translate("field.rp_source"),
            style="PipeField.TLabel",
        )
        self._source_label.grid(row=3, column=0, sticky="w", pady=3)
        self._source_box = ttk.Combobox(strength_group, textvariable=self._source, values=(self._translate("selection.standard"), self._translate("message.manual_source")), state="readonly", width=16, style="Pipe.TCombobox")
        self._source_box.grid(row=3, column=1, sticky="w", padx=(SM, 0), pady=3)
        self._source_box.bind("<<ComboboxSelected>>", lambda _: self._set_source_mode())
        self._material_label = ttk.Label(
            strength_group,
            text=self._translate("field.material"),
            style="PipeField.TLabel",
        )
        self._material_label.grid(row=1, column=0, sticky="w", pady=3)
        self._material_box = ttk.Combobox(strength_group, textvariable=self._material, state="readonly", width=24, style="Pipe.TCombobox")
        self._material_box.grid(row=1, column=1, sticky="w", padx=(SM, 0), pady=3)
        self._material_box.bind("<<ComboboxSelected>>", lambda _: self._load_selected_material())

        self._table_89_button = ttk.Button(
            design_group, text=self._translate("pipe.source_notes"), command=self._open_table_8_9
        )
        self._table_89_button.grid(row=4, column=0, columnspan=2, sticky="w", pady=(SM, 0))
        self._widgets.append(self._table_89_button)

        self._circuit_default_label = ttk.Label(corrosion_group, text=self._translate("result.default_corrosion_allowance"), style="PipeField.TLabel")
        self._circuit_default_label.grid(row=2, column=0, sticky="w", pady=(SM, 0))
        ttk.Label(corrosion_group, textvariable=self._circuit_default_c, style="PipeInputValue.TLabel").grid(row=2, column=1, sticky="w", padx=(SM, 0), pady=(SM, 0))

        self._corrosion_source_note = ttk.Label(corrosion_group,
            text=self._translate("pipe.corrosion_source_note"), wraplength=270, style="PipeInfo.TLabel")
        self._corrosion_source_note.grid(row=4, column=0, columnspan=2, sticky="w", pady=(4, 0))

        # Safety factor, weld factor, corrosion allowance and bend sit behind one "Gelişmiş" line
        # that keeps their current values in view.
        advanced_bar = ttk.Frame(wall_form, style="PipeInputCardContent.TFrame")
        advanced_bar.grid(row=1, column=0, columnspan=_WALL_COLUMNS, sticky="ew", pady=(MD, 0))
        advanced_bar.columnconfigure(1, weight=1)
        self._wall_advanced = AdvancedGroup(
            advanced_bar, 0, self._translate, (design_group, allowance_group),
            self._wall_advanced_summary, columns=2, summary_style="PipeUnit.TLabel")
        for key in ("sf", "wf", "c"):
            self._fields[key].trace_add("write", self._refresh_wall_advanced)
        self._bend_mode.trace_add("write", self._refresh_wall_advanced)
        wall_form.bind("<Configure>", self._fit_wall_notes, add="+")

        self._diameter_button = calculation_button(
            diameter_form,
            text=self._translate("calculation.calculate_diameter"),
            command=self._calculate_diameter,
            style="PipeRoundedPrimary.TButton",
            primary=True,
            palette=_PIPE_BUTTON_PALETTE,
            radius=7,
            horizontal_padding=16,
            vertical_padding=7,
            icon_name="calculate",
            icon_size=36,
        )
        diameter_button = self._diameter_button
        diameter_button.grid(row=4, column=0, columnspan=4, sticky="w", pady=(MD, 0))
        self._widgets.append(diameter_button)

        self._manual_block = ManualValueBlock(
            wall_form, self._manual_boxes, self._translate, self._manual_changed,
            frame_style="PipeInputCardContent.TFrame", label_style="PipeField.TLabel", unit_style="PipeUnit.TLabel")
        self._manual_block.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(MD, 0))
        action_row = ttk.Frame(wall_form, style="PipeInputCardContent.TFrame")
        self._wall_action_row = action_row
        action_row.grid(row=5, column=0, columnspan=3, sticky="w", pady=(MD, 0))
        self._wall_button = calculation_button(
            action_row,
            text=self._translate("calculation.calculate_wall_thickness"),
            command=self._calculate_wall,
            style="PipeRoundedPrimary.TButton",
            primary=True,
            palette=_PIPE_BUTTON_PALETTE,
            radius=7,
            horizontal_padding=16,
            vertical_padding=7,
            icon_name="calculate",
            icon_size=33,
        )
        wall_button = self._wall_button
        wall_button.pack(side="left")
        self._widgets.append(wall_button)
        self._clear_button = calculation_button(
            action_row,
            text=self._translate("common.clear"),
            command=self._clear_user_state,
            style="PipeRoundedNeutral.TButton",
            palette=_PIPE_NEUTRAL_BUTTON_PALETTE,
            radius=7,
            horizontal_padding=15,
            vertical_padding=7,
            icon_name="clear",
            icon_size=28,
        )
        clear_button = self._clear_button
        clear_button.pack(side="left", padx=(SM, 0))
        self._widgets.append(clear_button)

        self._wall_result_card = SurfaceCard(
            wall_form,
            self._translate("result.required_wall_thickness"),
            style="PipeResultCard.TFrame",
            title_style="PipeResultCardTitle.TLabel",
            content_style="PipeResultCardContent.TFrame",
            accent_style="PipeResultAccent.TFrame",
            padding=(10, 8),
        )
        wall_result = self._wall_result_card
        self._wall_result_card.grid(row=6, column=0, columnspan=_WALL_COLUMNS, sticky="ew", pady=(MD, 0))
        self._wall_result_card.bind("<Configure>", self._wrap_wall_result, add="+")
        wall_metrics = wall_result.content
        wall_metrics.columnconfigure(0, weight=0)
        wall_metrics.columnconfigure(1, weight=0)
        wall_metrics.columnconfigure(2, weight=1)  # a wide card or long note widens column 2, never the value column
        self._wall_key = self._key_box(wall_metrics)
        self._wall_key.grid(row=0, column=0, rowspan=2, columnspan=2, sticky="nw")
        self._wall_metric_label = ttk.Label(self._wall_key, text=self._translate("result.minimum_wall_thickness"), style="PipeResultMetricLabel.TLabel")
        self._wall_metric_label.grid(row=0, column=0, columnspan=2, sticky="w")
        self._wall_metric_value = ttk.Label(self._wall_key, textvariable=self._wall_value, style="PipeResultMetricValue.TLabel")
        self._wall_metric_value.grid(row=1, column=0, sticky="w")
        self._wall_unit_label = ttk.Label(self._wall_key, text="mm", style="PipeResultMetricUnit.TLabel")
        self._wall_unit_label.grid(row=1, column=1, sticky="sw", padx=(SM, 0), pady=(0, 6))
        self._wall_supporting_labels: list[ttk.Label] = []
        for row, key, value, step_id in (
            (2, "result.allowable_stress", self._wall_allowable, "pipe.stress"),
            (3, "result.base_wall_thickness", self._wall_base, "pipe.s0"),
            (4, "result.bend_allowance", self._wall_bend, "pipe.b"),
            (5, "field.corrosion_allowance", self._wall_corrosion, "pipe.c"),
        ):
            label = ttk.Label(wall_metrics, text=self._translate(key), style="PipeMetricLabel.TLabel")
            label.grid(row=row, column=0, sticky="w", pady=(SM if row == 2 else 2, 0))
            value_label = ttk.Label(wall_metrics, textvariable=value, style="PipeSupportingValue.TLabel")
            value_label.grid(row=row, column=1, sticky="e", padx=(MD, 0))
            self._bind_step_link(step_id, label, value_label)
            self._wall_supporting_labels.append(label)
        self._bind_step_link("pipe.wall", self._wall_metric_label, self._wall_metric_value, self._wall_unit_label)

        self._standard_wall_key = self._key_box(wall_metrics)
        self._standard_wall_key.grid(row=0, column=2, rowspan=2, sticky="nw", padx=(MD, 0))
        self._standard_wall_label = ttk.Label(self._standard_wall_key, text=self._t('pipe.standard_wall'), style='PipeResultMetricLabel.TLabel', wraplength=250)
        self._standard_wall_label.grid(row=0, column=0, sticky='w')
        self._standard_wall_value = ttk.Label(self._standard_wall_key, textvariable=self._wall_nominal_value, style='PipeResultMetricValue.TLabel')
        self._standard_wall_value.grid(row=1, column=0, sticky='w')
        self._standard_wall_details=ttk.Label(wall_metrics,textvariable=self._wall_standard_text,style='PipeSupportingValue.TLabel',wraplength=380)
        self._standard_wall_details.grid(row=6,column=0,columnspan=3,sticky='w',pady=(SM,0))
        self._wall_steps_button=calculation_button(wall_metrics,text=self._translate("action.step_by_step"),
            command=self._open_wall_formulas,style="PipeRoundedNeutral.TButton",
            icon_name="formula",state="disabled")
        self._wall_steps_button.grid(row=7,column=0,columnspan=3,sticky='w',pady=(SM,0))
        self._wall_metric_widgets=tuple(wall_metrics.winfo_children())
        self._wall_empty_result=ttk.Label(wall_metrics,text=self._t('guidance.empty.pipe_wall'),style='PipeMetricLabel.TLabel',wraplength=250)
        self._wall_empty_result.grid(row=0,column=0,columnspan=3,sticky='w',pady=8)

        # Under the result: the nearest standard walls and the user's final choice (hidden until a wall is calculated).
        self._wall_panel = self._wall_choices.build_panel(wall_form)
        self._widgets.append(self._wall_panel)

        from ui.widgets.batch_pipe_diameter import BatchPipeDiameterTable
        self._batch_diameter=BatchPipeDiameterTable(self,self._service,self._selected_pipe_standard_code,self._translate,self._mark_dirty)
        self._batch_diameter.grid(row=2,column=0,sticky='ew',pady=(12,0))
        self._pipe_standard.trace_add('write',self._batch_diameter.invalidate_results)
        message_label = ttk.Label(self, textvariable=self._message, wraplength=650)
        message_label.grid(row=3, column=0, sticky="w", pady=(8, 0))
        self._widgets.append(message_label)
        self._warning_panel = EngineeringWarningPanel(inputs, self._translate)
        self._warning_panel.grid(row=2, column=1, sticky="ew", padx=(SM // 2, 0), pady=(SM, 0))
        self._warning_panel.set_findings(())
        self._formula_panel = FormulaReferencePanel(
            self,
            self._formula_sections,
            self._translate,
            self._create_formula_toggle,
            lambda: bool(self._diameter_result or self._wall_result),
            step_provider=self._formula_steps,
            separate_window=True,
            module_key="pipe_design",
        )
        self._formula_panel.grid(row=4, column=0, sticky="ew", pady=(10, 0))
        self._responsive_layout_mode = ""
        self._layout_container.bind("<Configure>", self._on_layout_configure, add="+")
        self.after_idle(self._reflow_layout)
        self._sync_pipe_result_empty_state()
        self._validators = attach_rules(self._entries, self._fields, self._input_rules(), self._translate)

    def _input_rules(self) -> dict[str, FieldRule]:
        """What the two calculations accept in each field (the same limits as the calculation itself)."""
        return {
            "q": FieldRule("field.flow_rate"), "v": FieldRule("field.design_velocity"),
            "da": FieldRule("field.pipe_outside_diameter"), "pc": FieldRule("field.design_pressure"),
            "rp": FieldRule("field.yield_strength"), "sf": FieldRule("field.safety_factor"),
            "wf": FieldRule("field.weld_factor"), "c": FieldRule("field.corrosion_allowance", NON_NEGATIVE),
            "r": FieldRule("field.bend_radius", active=lambda: self._selected_bend_mode_code() == "MANUAL"),
        }

    @staticmethod
    def _key_box(parent: tk.Misc) -> ttk.Frame:
        """The box of a main result, the same as on the other calculation tabs."""
        return ttk.Frame(parent, style="PipeResultMetric.TFrame", padding=(10, 7))

    @staticmethod
    def _create_formula_toggle(
        parent: tk.Misc,
        text: str,
        command: Callable[[], None],
    ) -> RoundedImageButton:
        """Create the Pipe-only tertiary formula action without changing its command."""
        return calculation_button(
            parent,
            text=text,
            command=command,
            style="PipeRoundedFormula.TButton",
            palette=_PIPE_FORMULA_BUTTON_PALETTE,
            radius=7,
            horizontal_padding=15,
            vertical_padding=7,
            icon_name="formula",
            icon_size=36,
        )

    def _open_standards_pdf(self) -> None:
        """Open the bundled EN 10220 / ISO 4200 PDF in the system viewer; say plainly when it cannot be opened."""
        from tkinter import messagebox
        from ui.standard_documents import open_document, standards_pdf_path
        path = standards_pdf_path()
        problem = open_document(path)
        if problem is not None:
            messagebox.showwarning(self._translate("pipe.open_standards_pdf"), self._translate(problem, path=path), parent=self)

    def _open_table_8_9(self) -> None:
        """Open the reference table, marking the project's material and the B in use; it changes nothing."""
        record = self._selected_material_record()
        family = family_of(record.name, record.designation) if record is not None else None
        safety_factor = self._optional_number("sf")
        TurkLoyduTable89Dialog(
            self, self._translate,
            material_name=material_choice_label(record) if record is not None else "",
            view=view_for(family.key if family is not None else None, self._optional_number("rp"), safety_factor),
            safety_factor=safety_factor,
        )

    def _selected_material_record(self):  # noqa: ANN202
        """The library material chosen on this page; None while Rp0,2 is typed by hand or nothing is chosen."""
        if self._manual_source():
            return None
        material_id = self._material_ids.get(self._material.get())
        if material_id is None:
            return None
        try:
            return self._service.get_material(material_id)
        except LookupError:
            return None

    def _optional_number(self, key: str) -> float | None:
        """A page number, or None while the field is empty or not a valid number."""
        try:
            return self._number(key)
        except (ValidationError, ValueError, AssertionError):
            return None

    def _manual_source(self) -> bool:
        return self._source.get() in {"Manual", "Manuel", self._translate("message.manual_source")}

    def _on_layout_configure(self, event: tk.Event[tk.Misc]) -> None:
        """Reflow only when the live viewport can no longer fit the current cards."""
        self._reflow_layout(event.width)

    def _reflow_layout(self, available_width: int | None = None) -> None:
        """Select a content-measured Pipe layout without shrinking engineering controls."""
        width = available_width or self._layout_container.winfo_width()
        if width <= 1:
            return
        self._reflow_diameter_cards(width)
        self._reflow_wall_workspace(width)

    def _reflow_diameter_cards(self, available_width: int) -> None:
        """Stack the paired diameter cards only when their requested widths require it."""
        required_width = (
            self._diameter_inputs.winfo_reqwidth()
            + self._diameter_result_card.winfo_reqwidth()
            + SM
        )
        stacked = available_width < required_width
        mode = "diameter-stacked" if stacked else "diameter-wide"
        if getattr(self, "_diameter_layout_mode", "") == mode:
            return
        self._diameter_layout_mode = mode
        if stacked:
            self._layout_container.columnconfigure(0, minsize=0, weight=1)
            self._layout_container.columnconfigure(1, minsize=0, weight=0)
            self._diameter_inputs.grid_configure(
                row=1, column=0, columnspan=2, sticky="ew", padx=(0, 0)
            )
            self._diameter_result_card.grid_configure(
                row=2,
                column=0,
                columnspan=2,
                sticky="ew",
                padx=(0, 0),
                pady=(SM, 0),
            )
            self._warning_panel.grid_configure(row=3, column=0, columnspan=2, sticky="ew", padx=0, pady=(SM, 0))
            self._wall_stage_label.grid_configure(row=4, column=0, columnspan=2, sticky="w", pady=(MD, SM))
            self._wall_inputs.grid_configure(row=5, column=0, columnspan=2, sticky="ew", pady=0)
            return
        self._layout_container.columnconfigure(0, minsize=420, weight=6)
        self._layout_container.columnconfigure(1, minsize=300, weight=4)
        self._diameter_inputs.grid_configure(
            row=1, column=0, columnspan=1, sticky="nsew", padx=(0, SM // 2)
        )
        self._diameter_result_card.grid_configure(
            row=1, column=1, columnspan=1, sticky="nsew", padx=(SM // 2, 0), pady=0
        )
        self._warning_panel.grid_configure(row=2, column=1, columnspan=1, sticky="ew", padx=(SM // 2, 0), pady=(SM, 0))
        self._wall_stage_label.grid_configure(row=3, column=0, columnspan=2, sticky="w", pady=(MD, SM))
        self._wall_inputs.grid_configure(
            row=4, column=0, columnspan=2, sticky="ew", pady=0
        )

    def _reflow_wall_workspace(self, available_width: int) -> None:
        """Place the wall input groups: material first, then the folded groups below the "Gelişmiş" bar.

        The safety/weld and allowance/bend groups sit side by side when they fit and stack otherwise.
        The result card is never one of these columns: it sits under the inputs on a full-width row,
        so a long result (standard wall, source notes) cannot overflow.
        """
        material, design, allowances = self._wall_groups
        side_by_side_width = max(material.winfo_reqwidth(), design.winfo_reqwidth()) + allowances.winfo_reqwidth() + SM
        content_width = max(1, available_width - (MD * 2))
        mode = "wall-two-column" if content_width >= side_by_side_width else "wall-stacked"
        if getattr(self, "_wall_layout_mode", "") == mode:
            return
        self._wall_layout_mode = mode
        for column in range(_WALL_COLUMNS):
            self._wall_form.columnconfigure(column, minsize=0, weight=0)
        # The spare column takes the remaining width so the full-width rows fill the card.
        self._wall_form.columnconfigure(_WALL_COLUMNS - 1, weight=1)
        material.grid_configure(row=0, column=0, sticky="nw", padx=0, pady=0)
        if mode == "wall-two-column":
            design.grid_configure(row=3, column=0, sticky="nw", padx=(0, SM), pady=(SM, 0))
            allowances.grid_configure(row=3, column=1, sticky="nw", padx=0, pady=(SM, 0))
            next_row = 4
        else:
            design.grid_configure(row=3, column=0, sticky="nw", padx=0, pady=(SM, 0))
            allowances.grid_configure(row=4, column=0, sticky="nw", padx=0, pady=(SM, 0))
            next_row = 5
        self._wall_advanced.refresh()  # grid_configure above shows the groups again; keep them folded
        self._manual_block.grid_configure(
            row=next_row, column=0, columnspan=_WALL_COLUMNS, sticky="ew", pady=(MD, 0)
        )
        self._wall_action_row.grid_configure(
            row=next_row + 1, column=0, columnspan=_WALL_COLUMNS, sticky="w", pady=(MD, 0)
        )
        self._wall_result_card.grid_configure(
            row=next_row + 2, column=0, columnspan=_WALL_COLUMNS, sticky="ew", padx=0, pady=(MD, 0)
        )
        self._wall_choices.move_panel(next_row + 3, MD)

    def _wall_advanced_summary(self) -> str:
        """One line with the folded wall inputs, so a hidden value is never a surprise."""
        def value(key: str) -> str:
            return self._fields[key].get().strip() or "—"
        if self._selected_bend_mode_code() == "NO_BEND":
            bend = self._translate("pipe.bend_mode.NO_BEND")
        else:
            bend = self._translate("pipe.advanced_bend", mode=self._selected_bend_mode_label())
        return self._translate("pipe.advanced_summary", sf=value("sf"), wf=value("wf"), c=value("c"), bend=bend)

    def _refresh_wall_advanced(self, *_args: object) -> None:
        self._wall_advanced.refresh_summary()

    def _fit_wall_notes(self, event: tk.Event[tk.Misc]) -> None:
        """Wrap the wall notes and the folded summary to the card width, so a narrow window never clips them."""
        width = max(240, event.width - 2 * MD)
        self._wall_advanced.summary_label.configure(wraplength=max(160, width - 140))

    def _reveal_wall_field(self, field_key: str | None) -> None:
        """Open the fold when a folded input is the one that needs attention."""
        if field_key in _FOLDED_WALL_FIELDS:
            self._wall_advanced.expand()

    def _wrap_wall_result(self, event: tk.Event[tk.Misc]) -> None:
        """Wrap the long standard/source lines to the result card's live width."""
        width = max(240, event.width - 2 * MD)
        self._standard_wall_details.configure(wraplength=width)

    def refresh_texts(self) -> None:
        """Refresh Pipe Design labels without recreating inputs or result state."""
        self._batch_diameter.refresh_texts()
        self._manual_block.refresh_texts()
        localize_guidance(self, 'pipe', self._translate)
        self._table_89_button.configure(text=self._translate("pipe.source_notes"))
        self._header.set_content(self._translate("page.pipe.title"), self._translate("page.pipe.description"))
        self._header.set_action_text(self._translate("pipe.open_standards_pdf"))
        self._diameter_stage_label.configure(text=self._translate("pipe.stage.diameter"))
        self._wall_stage_label.configure(text=self._translate("pipe.stage.wall"))
        self._diameter_inputs.set_title(self._translate("section.pipe_diameter_inputs"))
        self._wall_inputs.set_title(self._translate("section.wall_thickness_inputs"))
        for label, key in zip(self._wall_group_labels, self._wall_group_keys):
            label.configure(text=self._translate(key))
        self._wall_advanced.refresh()
        self._standard_wall_label.configure(text=self._t('pipe.minimum_wall' if getattr(self,'_wall_standard_basis',{}).get('nominal_wall_mm') is None and getattr(self,'_wall_standard_basis',{}).get('minimum_wall_mm') is not None and self._wall_result and getattr(self,'_wall_standard_basis',{}).get('minimum_wall_mm')>=self._wall_result.get('final_wall_thickness_mm',0) else 'pipe.standard_wall'))
        self._corrosion_source_note.configure(text=self._translate("pipe.corrosion_source_note"))
        self._bend_result_label.configure(text=self._translate("result.bend_allowance"))
        self._no_bend_note.configure(text=self._translate("pipe.no_bend_note"))
        for label, key, suffix in self._field_labels.values():
            label.configure(text=f"{self._translate(key)}{suffix}")
        if getattr(self, '_cuni_direct_active', False):self._show_cuni_direct_stress(self._cuni_direct_value)
        self._bend_mode_label.configure(text=self._translate("field.bend_radius"))
        self._bend_convention_label.configure(text=self._translate("pipe.bend_radius_convention"))
        self._update_bend_ratio()
        self._diameter_button.configure(text=self._translate("calculation.calculate_diameter"))
        self._wall_button.configure(text=self._translate("calculation.calculate_wall_thickness"))
        self._clear_button.configure(text=self._translate("common.clear"))
        self._diameter_result_card.set_title(self._translate("result.calculated_diameter"))
        self._wall_result_card.set_title(self._translate("result.required_wall_thickness"))
        self._diameter_metric_label.configure(text=self._translate("result.calculated_diameter"))
        self._pipe_standard_label.configure(text=self._translate("field.pipe_standard"))
        self._diameter_standard_label.configure(text=self._translate("field.pipe_standard"))
        self._diameter_dn_label.configure(text=self._translate("result.recommended_nominal_size"))
        self._recommended_outside_label.configure(
            text=self._translate("field.pipe_outside_diameter")
        )
        self._use_recommended_pipe_button.configure(
            text=self._translate("action.use_recommended_pipe")
        )
        self._diameter_steps_button.configure(text=self._translate("action.step_by_step"))
        self._wall_steps_button.configure(text=self._translate("action.step_by_step"))
        self._wall_metric_label.configure(text=self._translate("result.minimum_wall_thickness"))
        for label, key in zip(
            self._wall_supporting_labels,
            (
                "result.allowable_stress",
                "result.base_wall_thickness",
                "result.bend_allowance",
                "field.corrosion_allowance",
            ),
        ):
            label.configure(text=self._translate(key))
        self._source_label.configure(text=self._translate("field.rp_source"))
        self._material_label.configure(text=self._translate("engineering.strength_material" if hasattr(self,"_engineering_panel") else "field.material"))
        self._circuit_label.configure(text=self._translate("pipe.project_context"))
        self._circuit_default_label.configure(text=self._translate("result.default_corrosion_allowance"))
        self._source_box.configure(values=(
            self._translate("selection.standard"),
            self._translate("message.manual_source"),
        ))
        was_manual = self._source.get() in {"Manual", "Manuel", self._translate("message.manual_source")}
        previous_suppress=self._suppress_dirty;self._suppress_dirty=True
        try:
            self._source.set(self._translate(
                "message.manual_source" if was_manual else "selection.standard"
            ))
        finally:
            self._suppress_dirty=previous_suppress
        bend_code = self._selected_bend_mode_code()
        previous_suppress=self._suppress_dirty;self._suppress_dirty=True
        try:
            self._load_bend_modes()
            self._select_bend_mode(bend_code, preserve_manual=False)
        finally:
            self._suppress_dirty=previous_suppress
        self._update_diameter_summary()
        self._update_wall_summary()
        self._wall_panel.refresh_texts()
        self._wall_choice_event("render")
        self._update_circuit_summary()
        self._load_line_roles()
        self._warning_panel.refresh_texts()
        self._evaluate_velocity_warning()
        self._refresh_diameter_warning_message()
        self._formula_panel.refresh_texts()

    def _load_bend_modes(self) -> None:
        """Expose stable D243 bend-mode codes through localized visible labels."""
        current = self._selected_bend_mode_code()
        self._bend_mode_labels.clear()
        self._bend_mode_codes.clear()
        for mode in BEND_RADIUS_MODES:
            label = self._translate(f"pipe.bend_mode.{mode.code}")
            self._bend_mode_labels[mode.code] = label
            self._bend_mode_codes[label] = mode.code
        self._bend_mode_box.configure(values=list(self._bend_mode_codes))
        self._select_bend_mode(current, preserve_manual=False)

    def _selected_bend_mode_code(self) -> str:
        """Resolve the visible selector value to its persistence-safe mode code."""
        selected = getattr(self, "_bend_mode", None)
        if selected is None:
            return DEFAULT_BEND_RADIUS_MODE
        value = selected.get()
        return getattr(self, "_bend_mode_codes", {}).get(value, value if value in {mode.code for mode in BEND_RADIUS_MODES} else DEFAULT_BEND_RADIUS_MODE)

    def _selected_bend_mode_label(self) -> str:
        mode = bend_radius_mode(self._selected_bend_mode_code())
        return getattr(self, "_bend_mode_labels", {}).get(mode.code, mode.label)

    def _select_bend_mode(self, code: str | None, *, preserve_manual: bool = True) -> None:
        """Set a mode and apply its deterministic R ownership rule."""
        mode = bend_radius_mode(code)
        previous = bend_radius_mode(getattr(self, "_last_bend_mode", DEFAULT_BEND_RADIUS_MODE))
        if preserve_manual and previous.is_manual:
            self._manual_bend_radius_mm = self._fields["r"].get()
        self._bend_mode.set(getattr(self, "_bend_mode_labels", {}).get(mode.code, mode.code))
        self._last_bend_mode = mode.code
        bend = self.__dict__.get("_bend")
        if bend is not None:
            bend.set(mode.applies)
        entry = getattr(self, "_bend_radius_entry", None)
        if entry is not None:
            entry.configure(state="normal" if mode.is_manual else "readonly" if mode.applies else "disabled")
        if mode.is_manual:
            if self._manual_bend_radius_mm:
                self._fields["r"].set(format_input_number(self._manual_bend_radius_mm))
        else:
            self._refresh_automatic_bend_radius()

    def _on_bend_mode_selected(self, _event: object | None = None) -> None:
        """Change the active R source without calculating wall thickness."""
        self._select_bend_mode(self._selected_bend_mode_code())

    def _refresh_automatic_bend_radius(self) -> None:
        """Refresh a read-only automatic R from the current authoritative da."""
        if self._selected_bend_mode_code() == "NO_BEND":
            self._fields["r"].set("")
            return
        if self._selected_bend_mode_code() == "MANUAL" or "r" not in self._fields:
            return
        try:
            da = self._number("da")
            radius = automatic_bend_radius_mm(self._selected_bend_mode_code(), da)
        except (ValidationError, ValueError):
            radius = None
        previous_suppress=self._suppress_dirty;self._suppress_dirty=True
        try:
            self._fields["r"].set("" if radius is None else format_input_number(format(radius, ".12g")))
        finally:
            self._suppress_dirty=previous_suppress

    def _load_pipe_standards(self) -> None:
        """Load active, human-readable standard names without exposing internal codes."""
        labels: list[str] = []
        self._pipe_standard_codes.clear()
        self._pipe_standard_names.clear()
        for standard in self._service.get_available_pipe_standards():
            label = standard.display_name
            if label in self._pipe_standard_codes:
                label = f"{label} ({standard.source})"
            labels.append(label)
            self._pipe_standard_codes[label] = standard.code
            self._pipe_standard_names[standard.code] = standard.display_name
        self._pipe_standard_box.configure(values=labels)
        self._select_pipe_standard(None)

    def _select_pipe_standard(self, code: str | None) -> bool:
        """Select a standard by stable code; legacy state intentionally uses EN 10220."""
        target_code = code or PipeSizeService.DEFAULT_STANDARD_CODE
        label = next(
            (candidate for candidate, candidate_code in self._pipe_standard_codes.items()
             if candidate_code == target_code),
            "",
        )
        self._pipe_standard.set(label)
        return bool(label)

    def _selected_pipe_standard_code(self) -> str | None:
        """Resolve the selected visible name to its stable standard code."""
        selected = getattr(self, "_pipe_standard", None)
        codes = getattr(self, "_pipe_standard_codes", {})
        return codes.get(selected.get()) if selected is not None else None

    def _selected_pipe_standard_name(self) -> str:
        code = self._selected_pipe_standard_code()
        return getattr(self, "_pipe_standard_names", {}).get(code or "", "—")

    def _on_pipe_standard_selected(self, _event: object | None = None) -> None:
        """Keep the explicit event binding; the traced variable owns invalidation."""

    def _load_circuits(self) -> None:
        """Retain legacy corrosion defaults without exposing a circuit selector."""
        self._circuit_codes.clear(); self._circuit_defaults.clear(); self._circuit_names.clear()
        labels: list[str] = []
        for circuit in self._service.get_active_corrosion_allowance_circuits():
            label = circuit.display_name
            if label in self._circuit_codes:
                label = f"{label} ({circuit.code})"
            labels.append(label)
            self._circuit_codes[label] = circuit.code
            self._circuit_defaults[circuit.code] = circuit.default_corrosion_allowance_mm
            self._circuit_names[circuit.code] = circuit.display_name
        self._select_circuit(None)

    def _selected_circuit_code(self) -> str | None:
        circuit = getattr(self, "_circuit", None)
        return getattr(self, "_circuit_codes", {}).get(circuit.get()) if circuit is not None else None

    def _selected_circuit_name(self) -> str:
        code = self._selected_circuit_code()
        return getattr(self, "_circuit_names", {}).get(code or "", "—")

    def _select_circuit(self, code: str | None, *, apply_default: bool = True) -> bool:
        """Select a stable code; only missing legacy state may default to FUEL."""
        target_code = code or "FUEL"
        label = next((name for name, candidate in self._circuit_codes.items() if candidate == target_code), "")
        self._circuit.set(label)
        if label and apply_default:
            default = self._circuit_defaults[target_code]
            self._fields["c"].set(format_input_number(default))
            self._corrosion_allowance_override = False
        self._update_circuit_summary()
        return bool(label)

    def _on_circuit_selected(self, _event: object | None = None) -> None:
        """A circuit switch deliberately loads its new authoritative default c."""
        previous_suppress=self._suppress_dirty;self._suppress_dirty=True
        try:
            self._select_circuit(self._selected_circuit_code())
        finally:
            self._suppress_dirty=previous_suppress
        self._on_part2_change()
        self._evaluate_velocity_warning()

    def _load_line_roles(self) -> None:
        """Retain stable codes and legacy labels for stored line-function metadata."""
        selected = self._selected_line_role_code()
        self._line_role_codes = {self._t("message.select"): ""}
        self._line_role_codes.update({role.turkish_label: role.code for role in LINE_ROLES})
        self._select_line_role(selected)

    def _selected_line_role_code(self) -> str | None:
        code = self._line_role_codes.get(self._line_role.get(), "")
        return code or None

    def _select_line_role(self, code: str | None) -> None:
        label = next((label for label, item_code in self._line_role_codes.items() if item_code == (code or "")), self._t("message.select"))
        self._line_role.set(label)


    def _evaluate_velocity_warning(self) -> None:
        """Re-evaluate advisory velocity context without changing a valid result."""
        findings = ()
        if self._diameter_result:
            system = warning_fluid_for_circuit(self._selected_circuit_code())
            role = self._selected_line_role_code()
            try:
                velocity = getattr(self, "_diameter_warning_velocity_m_s", None)
                if velocity is None:
                    velocity = parse_engineering_float(self._fields["v"].get(), field_name="Design Velocity", field_key="field.design_velocity")
            except ValidationError:
                velocity = None
            if velocity is not None:
                findings = evaluate_fuel_velocity_criterion(velocity)
            if system and role and velocity is not None:
                # Pipe does not adopt MAN project-guide velocity advice.
                # Preserve non-MAN findings and shared rules for other modules.
                findings += tuple(finding for finding in evaluate_velocity(system, role, velocity)
                                 if finding.source_id != MAN_EVERLLENCE_SOURCE_ID)
        provider=getattr(self,'_engineering_rule_provider',None)
        if self._diameter_result and callable(provider) and velocity is not None:
            projected=provider(velocity)
            if projected is not None:findings=projected
        self._engineering_findings = findings
        if hasattr(self, "_warning_panel"):
            self._warning_panel.set_findings(findings)

    def _update_circuit_summary(self) -> None:
        """Render default and actual c separately without recalculating anything."""
        code = self._selected_circuit_code()
        default = getattr(self, "_circuit_defaults", {}).get(code or "")
        default_var = getattr(self, "_circuit_default_c", None)
        used_var = getattr(self, "_circuit_used_c", None)
        if default_var is not None:
            default_var.set("—" if default is None else f"{format_user_number(default)} mm")
        if used_var is not None:
            raw = self._fields["c"].get().strip()
            try:
                used = parse_engineering_float(raw, field_name="c", field_key="field.corrosion_allowance")
                used_var.set("—" if used is None else f"{format_user_number(used)} mm")
            except ValidationError:
                used_var.set("—" if not raw else raw)

    def _load_materials(self) -> None:
        """Load material labels while retaining UUID identity separately."""
        labels=[]
        family=getattr(self,'_wall_project_family',lambda:None)()
        self._wall_material_family=family
        self._show_cuni_direct_stress(None)
        self._material_ids.clear()
        from engineering.pipe_design.wall_standards import CUNI_FAMILIES
        options={'system_family':family} if family in CUNI_FAMILIES else {}
        from core.hydraulic_materials import HYDRAULIC_MATERIAL_IDS
        for material in self._service.get_all_materials(**options):
            if material.id in HYDRAULIC_MATERIAL_IDS:continue  # hydraulic reference materials carry no strength value
            label=material_label(material.name,material.designation,self._translate)
            labels.append(label);self._material_ids[label]=material.id
        self._material_box.configure(values=labels)
    def _set_source_mode(self, reset_value: bool = True) -> None:
        """Toggle source controls without modifying any library record."""
        manual=self._manual_source()
        if manual:self._show_cuni_direct_stress(None)
        self._material_box.configure(state="disabled" if manual else "readonly")
        self._rp_entry.configure(state="normal" if manual else "readonly")
        if reset_value:
            self._fields["rp"].set("")
            self._message.set(self._t("message.ready"))
    def _load_selected_material(self) -> None:
        """Load the selected material yield strength into a readonly field."""
        material_id=self._material_ids.get(self._material.get())
        if material_id is None:return
        material=self._service.get_material(material_id)
        from engineering.pipe_design.wall_standards import auxiliary_cuni_stress
        direct=auxiliary_cuni_stress(material.designation,getattr(self,'_wall_project_family',lambda:None)(),self._assumptions.cuni_stress_mpa)
        self._show_cuni_direct_stress(direct['value_mpa'] if direct else None)
        if direct:
            stress=format_user_number(direct['value_mpa'])
            self._fields['rp'].set('');self._message.set(self._t('message.cuni_direct_stress' if direct['scope']=='pipe.cuni_direct_user' else 'message.cuni_direct_stress_assumption',stress=stress));return
        if material.yield_strength_mpa is None:
            self._fields["rp"].set("");self._message.set(self._translate("validation.material_yield_missing"));return
        self._fields["rp"].set(format_input_number(material.yield_strength_mpa));self._message.set(self._translate("message.ready"))
    def _show_cuni_direct_stress(self, value_mpa: float | None) -> None:
        """Show CuNi's direct allowable stress in the Rp0,2 row (``None`` restores the Rp0,2 row).

        Display only: the value lives in its own variable, so the Rp0,2 field, the saved
        state and the calculation input stay exactly as for any library material.
        """
        if not hasattr(self, '_rp_entry'):return
        label, key, suffix = self._field_labels['rp']
        self._cuni_direct_active = value_mpa is not None
        self._cuni_direct_value = value_mpa
        if value_mpa is not None:
            if not hasattr(self, '_cuni_stress_display'):
                self._cuni_stress_display = tk.StringVar(master=self)
                self._cuni_source_display = tk.StringVar(master=self)
            self._cuni_stress_display.set(format_user_number(value_mpa))
            self._cuni_source_display.set(self._t('pipe.cuni_stress_source' if value_mpa==CUNI_STRESS_DEFAULT_MPA else 'pipe.cuni_stress_source_assumption'))
            label.configure(text=self._t('pipe.cuni_allowable_stress'))
            self._rp_entry.configure(textvariable=self._cuni_stress_display)
            self._source_box.configure(textvariable=self._cuni_source_display, state='disabled')
            return
        label.configure(text=f"{self._translate(key)}{suffix}")
        self._rp_entry.configure(textvariable=self._fields['rp'])
        self._source_box.configure(textvariable=self._source, state='readonly')
    def _number(self, key: str) -> float:
        """Parse one page field using centralized decimal normalization."""
        labels = {
            "q": "Flow Rate", "v": "Design Velocity", "da": "Outside Diameter",
            "pc": "Design Pressure (bar)", "rp": "Yield Strength Rp0.2 (MPa)",
            "sf": "Safety Factor", "wf": "Weld Factor", "c": "Corrosion Allowance",
            "r": "Bend Radius",
        }
        field_keys = {
            "q": "field.flow_rate", "v": "field.design_velocity",
            "da": "field.pipe_outside_diameter", "pc": "field.design_pressure",
            "rp": "field.yield_strength", "sf": "field.safety_factor",
            "wf": "field.weld_factor", "c": "field.corrosion_allowance",
            "r": "field.bend_radius",
        }
        value = parse_engineering_float(self._fields[key].get(), field_name=labels[key], field_key=field_keys[key])
        assert value is not None
        return value

    def _calculate_diameter(self)->None:
        """Calculate operation 1 without validating wall-thickness fields."""
        try:
            standard_code = self._selected_pipe_standard_code()
            if standard_code is None:
                raise ValidationError(ValidationIssue("pipe_standard_required"))
            diameter_input = PipeDiameterInput(self._number("q"),self._number("v"))
            result=self._service.calculate(
                diameter=diameter_input,
                standard_code=standard_code,
            )
            if result.errors:
                self._diameter_result = {}
                self._diameter_warning_codes = []
                self._update_diameter_summary()
                self._message.set(self._t("validation.unexpected_error"));self._center_error_text=self._message.get();return
            assert result.diameter is not None
            self._diameter_result = result.diameter.to_dict()
            self._diameter_formula_result = result
            self._notify_pipe_selection()
            self._diameter_warning_velocity_m_s = diameter_input.design_velocity_mps
            self._diameter_warning_codes = self._warning_codes_from_result()
            self._update_diameter_summary()
            self._refresh_diameter_warning_message()
            self._evaluate_velocity_warning()
            self._refresh_formula_panel()
            from services.snapshot_events import notify_success
            notify_success(self,"diameter",result,selection=getattr(self,"_formula_selection",None))
        except ValidationError as error:
            self._diameter_result = {}
            self._diameter_warning_velocity_m_s = None
            self._diameter_warning_codes = []
            self._engineering_findings = ()
            if hasattr(self, "_warning_panel"):
                self._warning_panel.set_findings(())
            self._update_diameter_summary()
            self._message.set(render_validation_issue(error.issue, self._translator_proxy()))
            self._center_error_text = self._message.get()
        except ValueError:
            self._diameter_result = {}
            self._diameter_warning_velocity_m_s = None
            self._diameter_warning_codes = []
            self._engineering_findings = ()
            if hasattr(self, "_warning_panel"):
                self._warning_panel.set_findings(())
            self._update_diameter_summary()
            self._message.set(self._t("validation.unexpected_error"))
            self._center_error_text = self._message.get()
        finally:self._sync_pipe_result_empty_state()

    def _sync_pipe_result_empty_state(self)->None:
        """Keep a clean Pipe result card informative without masking validation."""
        if not hasattr(self,"_pipe_result_metrics") or not hasattr(self,"_pipe_result_empty_state"):return
        has_result=bool(self._diameter_result)
        set_result_state(getattr(self,"_diameter_result_card",None),has_result)
        if hasattr(self,"_diameter_steps_button"):self._diameter_steps_button.configure(state="normal" if has_result else "disabled")
        if hasattr(self,"_wall_empty_result"):self._update_wall_summary()
        has_error=hasattr(self,"_message") and self._message.get()!=self._t("message.ready")
        for widget in self._pipe_result_metrics:(widget.grid if has_result or has_error else widget.grid_remove)()
        (self._pipe_result_empty_state.grid_remove if has_result or has_error else self._pipe_result_empty_state.grid)()

    def _calculate_wall(self)->None:
        """Calculate operation 2 without requiring operation 1 inputs."""
        try:
            material_id=self._material_ids.get(self._material.get()) if self._using_library_source() else None
            if self._using_library_source() and material_id is None:raise ValidationError(ValidationIssue("selection_required", "field.material"))
            options={}
            family=getattr(self,'_wall_project_family',lambda:None)()
            if family is not None:options['system_family']=family
            options['assumptions']=self._assumptions
            strength=self._number('rp') if self._fields['rp'].get().strip() else None
            result=self._service.calculate(wall=WallThicknessInput(self._number("da"),self._number("pc"),strength,self._number("sf"),self._number("wf"),self._number("c"),self._bend.get(),self._number("r") if self._bend.get() else None),material_id=material_id,manual=self._manual_boxes.manual_values(),**options)
            if result.errors:
                self._message.set(self._t("validation.unexpected_error"))
                self._center_error_text = self._message.get()
                return
            assert result.wall_thickness is not None
            self._wall_result = result.wall_thickness.to_dict()
            self._wall_standard_basis = result.trace.get('wall_standard',{})
            self._wall_stress_basis = result.trace.get('allowable_stress_rule',{})
            self._wall_formula_result = result
            self._wall_choice_event("prepare")
            self._notify_pipe_selection()
            self._update_wall_summary()
            self._wall_choice_event("render")
            self._message.set(self._t("pipe.wall_calculated", value=format_user_number(result.wall_thickness.final_wall_thickness_mm)))
            issue=getattr(self,"_handover_issue",None)
            if issue is not None:  # say what is missing instead of leaving the other tabs empty without a word
                self._message.set(self._message.get()+" · "+self._t("pipe.handover_missing",reason=render_validation_issue(issue,self._translator_proxy())))
            self._refresh_formula_panel()
            from services.snapshot_events import notify_success
            notify_success(self,"wall",result,selection=getattr(self,"_formula_selection",None))
        except ValidationError as error:
            self._reveal_wall_field(error.issue.field_key)
            self._message.set(render_validation_issue(error.issue, self._translator_proxy()));self._center_error_text=self._message.get()
        except ValueError as error:self._message.set(self._t("validation.unexpected_error"));self._center_error_text=self._message.get()

    def _use_recommended_pipe(self) -> None:
        """Explicitly transfer only the recommended record's authoritative outside diameter."""
        diameter = self._recommended_outside_diameter_value()
        if diameter is None:
            return
        previous_suppress=self._suppress_dirty;self._suppress_dirty=True
        try:
            self._fields["da"].set(format_input_number(diameter))
            self._manual_da_override = False
        finally:
            self._suppress_dirty=previous_suppress
        self._refresh_automatic_bend_radius()
        if self._dirty_callback is not None:
            self._dirty_callback()

    def _recommended_outside_diameter_value(self) -> float | None:
        """Return the persisted library value only when the recommendation is current."""
        value = self._diameter_result.get("recommended_outside_diameter_mm")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        return float(value) if math.isfinite(value) and value > 0 else None

    def _formula_steps(self) -> tuple:
        """Explain cached service results; saved legacy output needs no live fields."""
        from engineering.formula.pipe import legacy_pipe_steps
        from engineering.snapshots.builders import pipe_material_source_steps
        from engineering.pipe_design.models import PipeDesignCalculationResult, PipeDiameterResult, WallThicknessResult
        steps = []
        if self._diameter_result:
            cached = getattr(self, "_diameter_formula_result", None)
            if cached is None or cached.diameter.to_dict() != self._diameter_result:
                cached = PipeDesignCalculationResult(diameter=PipeDiameterResult.from_dict(self._diameter_result))
            steps.extend(legacy_pipe_steps(cached))
        if self._wall_result:
            cached = getattr(self, "_wall_formula_result", None)
            if cached is None or cached.wall_thickness.to_dict() != self._wall_result:
                cached = PipeDesignCalculationResult(wall_thickness=WallThicknessResult.from_dict(self._wall_result))
                cached.trace['allowable_stress_rule']=getattr(self,'_wall_stress_basis',{})
                cached.trace['wall_standard']=getattr(self,'_wall_standard_basis',{})
            steps.extend(pipe_material_source_steps(legacy_pipe_steps(cached),cached))
        selection = getattr(self, "_formula_selection", None)
        if self._diameter_result or self._wall_result:
            from engineering.snapshots.builders import apply_selection_geometry
            return apply_selection_geometry(tuple(steps), selection)
        return tuple(steps)

    def _formula_sections(self) -> list[FormulaSection]:
        """Return static pipe reference plus any stored current calculation audit."""
        diameter_stage = self._translate("formula.stage.pipe_diameter")
        stress_stage = self._translate("formula.stage.allowable_stress")
        base_stage = self._translate("formula.stage.base_wall_thickness")
        bend_stage = self._translate("formula.stage.bend_allowance")
        required_stage = self._translate("formula.stage.required_wall_thickness")
        sections: list[FormulaSection] = [
            FormulaSection("FORMULA", "Qm³/s = Qm³/h / 3600\nD = √((4 × Qm³/s) / (π × V))", diameter_stage, "formula"),
            FormulaSection("VARIABLES", f"D | {self._translate('result.calculated_diameter')} | mm\nQ | {self._translate('field.flow_rate')} | m³/h\nV | {self._translate('field.design_velocity')} | m/s\nπ | {self._translate('formula.mathematical_constant')} | −", diameter_stage, "variables"),
            FormulaSection("CURRENT SUBSTITUTION", self._translate("message.available_after_calculation"), diameter_stage, "substitution"),
            FormulaSection("RESULT", self._translate("message.available_after_calculation"), diameter_stage, "result"),
            FormulaSection("FORMULA", "σallow = Rp0.2 / B", stress_stage, "formula"),
            FormulaSection("VARIABLES", f"σallow | {self._translate('result.allowable_stress')} | MPa\nRp0.2 | {self._translate('field.yield_strength')} | MPa\nB | {self._translate('field.safety_factor')} | −", "2. ALLOWABLE STRESS", "variables"),
            FormulaSection("CURRENT SUBSTITUTION", self._translate("message.available_after_wall_thickness_calculation"), stress_stage, "substitution"),
            FormulaSection("RESULT", self._translate("message.available_after_wall_thickness_calculation"), stress_stage, "result"),
            FormulaSection("FORMULA", "s0 = (da × pc) / ((20 × σallow × v) + pc)", base_stage, "formula"),
            FormulaSection("VARIABLES", f"s0 | {self._translate('result.base_wall_thickness')} | mm\nda | {self._translate('field.pipe_outside_diameter')} | mm\npc | {self._translate('field.design_pressure')} | bar\nv | {self._translate('field.weld_factor')} | −", "3. BASE WALL THICKNESS", "variables"),
            FormulaSection("CURRENT SUBSTITUTION", self._translate("message.available_after_wall_thickness_calculation"), "3. BASE WALL THICKNESS", "substitution"),
            FormulaSection("RESULT", self._translate("message.available_after_wall_thickness_calculation"), "3. BASE WALL THICKNESS", "result"),
            FormulaSection("FORMULA", "b = 0.4 × (da / R) × s0", bend_stage, "formula"),
            FormulaSection("VARIABLES", f"b | {self._translate('result.bend_allowance')} | mm\nR | {self._translate('field.bend_radius')} | mm\ns0 | {self._translate('result.base_wall_thickness')} | mm", "4. BEND ALLOWANCE", "variables"),
            FormulaSection("CURRENT SUBSTITUTION", self._translate("message.available_after_wall_thickness_calculation"), "4. BEND ALLOWANCE", "substitution"),
            FormulaSection("RESULT", self._translate("message.available_after_wall_thickness_calculation"), "4. BEND ALLOWANCE", "result"),
            FormulaSection("FORMULA", "s = s0 + c + b", required_stage, "formula"),
            FormulaSection("VARIABLES", f"s | {self._translate('result.required_wall_thickness')} | mm\nc | {self._translate('field.corrosion_allowance')} | mm\nb | {self._translate('result.bend_allowance')} | mm", "5. REQUIRED WALL THICKNESS", "variables"),
            FormulaSection("CURRENT SUBSTITUTION", self._translate("message.available_after_wall_thickness_calculation"), "5. REQUIRED WALL THICKNESS", "substitution"),
            FormulaSection("RESULT", self._translate("message.available_after_wall_thickness_calculation"), "5. REQUIRED WALL THICKNESS", "result"),
        ]
        if self._diameter_result:
            result = self._diameter_result
            sections[2] = FormulaSection("CURRENT SUBSTITUTION", f"Q = {format_input_number(self._fields['q'].get())} m³/h\nV = {format_input_number(self._fields['v'].get())} m/s\nD = √((4 × (Q / 3600)) / (π × V))", "1. PIPE DIAMETER", "substitution")
            sections[3] = FormulaSection("RESULT", f"{self._translate('result.calculated_diameter')} = {format_user_number(float(result['diameter_mm']))} mm", "1. PIPE DIAMETER", "result")
            if result.get("recommended_dn"):
                sections.append(FormulaSection("PIPE SIZE RECOMMENDATION", f"{self._translate('field.pipe_standard')} = {self._selected_pipe_standard_name()}\n{self._translate('result.recommended_nominal_size')} = {result['recommended_dn']}\n{self._translate('formula.pipe_size_recommendation_note')}\n{self._translate('field.pipe_outside_diameter')} = {result.get('recommended_outside_diameter_mm')} mm", "PIPE SIZE RECOMMENDATION", "note"))
        if self._wall_result:
            result = self._wall_result
            if getattr(self,'_wall_stress_basis',{}):
                sections[4]=FormulaSection('FORMULA','σallow = σCuNi',stress_stage,'formula')
                sections[5]=FormulaSection('VARIABLES',f"σallow | {self._translate('result.allowable_stress')} | MPa\nσCuNi | {self._translate('assumption.cuni_stress')} | MPa","2. ALLOWABLE STRESS",'variables')
            circuit_context = f"{self._translate('field.circuit')} = {self._selected_circuit_name()}\n{self._translate('result.default_corrosion_allowance')} = {self._circuit_default_c.get()}\n{self._translate('result.used_corrosion_allowance')} = {self._circuit_used_c.get()}"
            weld_factor = format_user_number(self._number("wf"))
            safety_factor = format_user_number(self._number("sf"))
            substitution = f"σallow = {format_user_number(result['allowable_stress_mpa'])} MPa\ns0 = {format_user_number(result['base_wall_thickness_mm'])} mm\nb = {format_user_number(result['bend_allowance_mm'])} mm\nc = {format_user_number(result['corrosion_allowance_mm'])} mm\nB = {safety_factor}\nv = {weld_factor}\n{circuit_context}"
            sections[6] = FormulaSection("CURRENT SUBSTITUTION", substitution, "2. ALLOWABLE STRESS", "substitution")
            sections[7] = FormulaSection("RESULT", f"{self._translate('result.allowable_stress')} = {format_user_number(result['allowable_stress_mpa'])} MPa", "2. ALLOWABLE STRESS", "result")
            sections[10] = FormulaSection("CURRENT SUBSTITUTION", substitution, "3. BASE WALL THICKNESS", "substitution")
            sections[11] = FormulaSection("RESULT", f"{self._translate('result.base_wall_thickness')} s0 = {format_user_number(result['base_wall_thickness_mm'])} mm", "3. BASE WALL THICKNESS", "result")
            bend_context = (
                f"{self._translate('field.bend_type')} = {self._selected_bend_mode_label()}\n"
                f"da = {format_user_number(self._number('da'))} mm\n"
                f"R = {format_user_number(self._number('r'))} mm\n"
                f"b = 0,4 × (da / R) × s0\n"
                f"b = {format_user_number(result['bend_allowance_mm'])} mm"
            )
            sections[14] = FormulaSection("CURRENT SUBSTITUTION", bend_context, "4. BEND ALLOWANCE", "substitution")
            sections[15] = FormulaSection("RESULT", f"{self._translate('result.bend_allowance')} b = {format_user_number(result['bend_allowance_mm'])} mm", "4. BEND ALLOWANCE", "result")
            sections[18] = FormulaSection("CURRENT SUBSTITUTION", substitution, "5. REQUIRED WALL THICKNESS", "substitution")
            sections[19] = FormulaSection("RESULT", f"{self._translate('result.required_wall_thickness')} = {format_user_number(result['final_wall_thickness_mm'])} mm", "5. REQUIRED WALL THICKNESS", "result")
            sections.append(FormulaSection("NOT", self._t("formula.weld_factor_reference_note"), required_stage, "note"))
            sections.append(FormulaSection("NOT", self._t("formula.safety_factor_reference_note"), required_stage, "note"))
            sections.append(FormulaSection("NOT", self._t("formula.bend_radius_convention_note"), bend_stage, "note"))
        return sections

    def _bind_step_link(self, step_id: str, *widgets: tk.Misc) -> None:
        """Let a result value open the formula view at the step that produced it."""
        for widget in widgets:
            widget.bind("<Button-1>", lambda _event: self._open_formula_step(step_id), add="+")
            widget.bind("<Enter>", lambda _event, w=widget: w.configure(
                cursor="hand2" if self._diameter_result or self._wall_result else ""), add="+")

    def _open_formula_step(self, step_id: str) -> None:
        """Open the existing formula view at the step behind the clicked result."""
        if self._diameter_result or self._wall_result:
            if step_id in ("pipe.b", "pipe.c") and step_id not in {s.step_id for s in self._formula_steps()}:
                step_id = "pipe.wall"  # no own step (no bend, or the plain corrosion allowance): c and b are listed there
            self._formula_panel.open_step(step_id)

    def _open_wall_formulas(self) -> None:
        """The wall card's Formül button: the formulas of the wall-thickness calculation only."""
        if self._wall_result:
            self._formula_panel.open_steps(("pipe.stress", "pipe.s0", "pipe.c", "pipe.b", "pipe.wall"))

    def _refresh_formula_panel(self) -> None:
        """Update an expanded formula reference after result-state changes."""
        if self._formula_panel.expanded:
            self._formula_panel.refresh()

    def _manual_changed(self, _key: str) -> None:
        """The base wall thickness s0 was typed over (or restored): the shown wall result is no longer current."""
        self._on_part2_change()

    def set_assumptions(self, assumptions: CalculationAssumptions) -> None:
        """The project's calculation assumptions changed; only a different CuNi10Fe allowable stress touches this page."""
        if assumptions == self._assumptions:
            return
        stress_changed = assumptions.cuni_stress_mpa != self._assumptions.cuni_stress_mpa
        self._assumptions = assumptions
        if stress_changed and (getattr(self, "_cuni_direct_active", False) or getattr(self, "_wall_stress_basis", None)):
            if getattr(self, "_cuni_direct_active", False):
                self._show_cuni_direct_stress(assumptions.cuni_stress_mpa)
            self._on_part2_change()

    def _show_manual_wall(self) -> None:
        """Show the calculated s0 in its box, or empty the box when no wall result is current (a typed value stays)."""
        if not hasattr(self, "_manual_block"):
            return
        result = self._wall_result
        if result:
            base, calculated = result["base_wall_thickness_mm"], result.get("calculated_base_wall_thickness_mm")
            applied = () if calculated is None else (ManualApplied(BASE_WALL, base, calculated),)
            self._manual_boxes.show_result({BASE_WALL: base}, applied)
        else:
            self._manual_boxes.clear_result()
        self._manual_block.refresh()

    def _update_wall_summary(self) -> None:
        """Render wall details from the stored authoritative wall result only."""
        self._show_manual_wall()
        set_result_state(getattr(self,"_wall_result_card",None),bool(getattr(self,"_wall_result",None)))
        if hasattr(self,"_wall_steps_button"):self._wall_steps_button.configure(state="normal" if self._wall_result else "disabled")
        if hasattr(self,'_wall_empty_result'):
            self._wall_empty_result.configure(text=self._t('guidance.empty.pipe_wall'))
            for widget in self._wall_metric_widgets:(widget.grid if self._wall_result else widget.grid_remove)()
            (self._wall_empty_result.grid_remove if self._wall_result else self._wall_empty_result.grid)()
        if not self._wall_result:
            if hasattr(self,'_wall_standard_text'):self._wall_standard_text.set('—')
            if hasattr(self,'_wall_nominal_value'):self._wall_nominal_value.set('—')
            self._wall_summary.set("—")
            self._wall_value.set("—")
            self._wall_supporting.set("—")
            self._wall_allowable.set("—")
            self._wall_base.set("—")
            self._wall_bend.set("—")
            if hasattr(self, "_wall_corrosion"):
                self._wall_corrosion.set("—")
            return
        result = self._wall_result
        basis=getattr(self,'_wall_standard_basis',{})
        nominal=basis.get('nominal_wall_mm')
        minimum=basis.get('minimum_wall_mm')
        # No verified nominal wall: show the TL minimum in the same slot, labelled as a minimum
        # (it is not a stock size). Only when it governs, i.e. is not below the calculated wall.
        fallback=nominal is None and minimum is not None and minimum>=result['final_wall_thickness_mm']
        shown=nominal if nominal is not None else minimum if fallback else None
        # The user's final wall (recommended or manual) replaces the table value in the headline slot.
        choice=getattr(getattr(self,'_wall_choices',None),'choice',None)
        if choice is not None:shown=choice.wall_mm
        if hasattr(self,'_standard_wall_label'):
            self._standard_wall_label.configure(text=self._t(('wall.choice.selected_manual' if choice.mode == 'MANUAL' else 'wall.choice.selected') if choice is not None else 'pipe.minimum_wall' if fallback else 'pipe.standard_wall'))
        if hasattr(self,'_wall_nominal_value'):self._wall_nominal_value.set('—' if shown is None else format_user_number(shown)+' mm')
        summary=(f"{format_user_number(nominal)} mm · {basis['nominal_standard']} · {self._t('pipe.table')} {basis['nominal_table']}"
                 if nominal is not None else self._t('pipe.nominal_unverified'))
        if nominal is not None and basis.get('nominal_note'):
            summary+='\n'+self._t(basis['nominal_note'])
        if choice is not None and (nominal is None or abs(choice.wall_mm-nominal)>1e-6):
            # The table nominal is not what was chosen: describe the choice instead of the table value.
            summary=f"{format_user_number(choice.wall_mm)} mm · {self._t('wall.choice.mode_'+choice.mode.lower())}"+(f" · {choice.standard}" if choice.standard else '')
        if minimum is not None:
            summary+='\n'+self._t('pipe.minimum_basis',value=format_user_number(minimum),table=basis['minimum_table'])
        else:summary+='\n'+self._t('pipe.minimum_unverified')
        stress_basis=getattr(self,'_wall_stress_basis',{})
        if stress_basis:
            summary+='\n'+self._t(stress_basis.get('scope') or 'pipe.cuni_direct_user')
        if hasattr(self,'_wall_standard_text'):self._wall_standard_text.set(summary)
        if hasattr(self, "_wall_corrosion"):
            value = result.get("corrosion_allowance_mm")
            self._wall_corrosion.set("—" if value is None else f"{format_user_number(value)} mm")
        self._wall_value.set(
            format_user_number(result['final_wall_thickness_mm'])
        )
        self._wall_allowable.set(
            f"{format_user_number(result['allowable_stress_mpa'])} MPa"
        )
        self._wall_base.set(
            f"{format_user_number(result['base_wall_thickness_mm'])} mm"
        )
        self._wall_bend.set(
            f"{format_user_number(result['bend_allowance_mm'])} mm"
        )
        self._wall_supporting.set(
            f"{self._t('result.allowable_stress')}: {format_user_number(result['allowable_stress_mpa'])} MPa\n{self._t('result.base_wall_thickness')}: {format_user_number(result['base_wall_thickness_mm'])} mm\n{self._t('result.bend_allowance')}: {format_user_number(result['bend_allowance_mm'])} mm"
        )
        self._wall_summary.set(
            f"{self._t('result.allowable_stress')}: {format_user_number(result['allowable_stress_mpa'])} MPa\n"
            f"{self._t('result.base_wall_thickness')}: {format_user_number(result['base_wall_thickness_mm'])} mm\n"
            f"{self._t('result.bend_allowance')}: {format_user_number(result['bend_allowance_mm'])} mm\n"
            f"{format_user_number(result['final_wall_thickness_mm'])} mm\n"
            f"{self._t('result.allowable_stress')}: {format_user_number(result['allowable_stress_mpa'])} MPa\n"
            f"{self._t('result.base_wall_thickness')}: {format_user_number(result['base_wall_thickness_mm'])} mm\n"
            f"{self._t('result.bend_allowance')}: {format_user_number(result['bend_allowance_mm'])} mm"
        )

    def _update_diameter_summary(self) -> None:
        """Render the stored library recommendation without duplicating DN state."""
        set_result_state(getattr(self,"_diameter_result_card",None),bool(getattr(self,"_diameter_result",None)))
        if not self._diameter_result:
            self._diameter_summary.set("—");getattr(self, "_diameter_value", self._diameter_summary).set("—");getattr(self, "_diameter_standard", self._diameter_summary).set("—");getattr(self, "_diameter_dn", self._diameter_summary).set("—");getattr(self, "_recommended_outside_diameter", self._diameter_summary).set("—")
            button = getattr(self, "_use_recommended_pipe_button", None)
            if button is not None: button.configure(state="disabled")
            return
        diameter = format_user_number(float(self._diameter_result["diameter_mm"]))
        recommended_dn = self._diameter_result.get("recommended_dn")
        getattr(self, "_diameter_value", self._diameter_summary).set(diameter)
        getattr(self, "_diameter_standard", self._diameter_summary).set(
            self._selected_pipe_standard_name()
        )
        getattr(self, "_diameter_dn", self._diameter_summary).set(recommended_dn if isinstance(recommended_dn, str) and recommended_dn else "—")
        recommended_outside = self._recommended_outside_diameter_value()
        getattr(self, "_recommended_outside_diameter", self._diameter_summary).set(
            "—" if recommended_outside is None else f"{format_user_number(recommended_outside)} mm"
        )
        button = getattr(self, "_use_recommended_pipe_button", None)
        if button is not None:
            button.configure(state="normal" if recommended_outside is not None else "disabled")
        if isinstance(recommended_dn, str) and recommended_dn:
            recommendation = f"{self._t('result.recommended_nominal_size')}: {recommended_dn}"
        else:
            recommendation = self._render_diameter_warning_message()
        self._diameter_summary.set(f"{diameter} mm\n{recommendation}")

    def _warning_codes_from_result(self) -> list[str]:
        """Return persisted DN warning codes from the current diameter result."""
        warnings = self._diameter_result.get("warnings", [])
        return [warning for warning in warnings if isinstance(warning, str)] if isinstance(warnings, list) else []

    def _render_diameter_warning_message(self) -> str:
        """Render the current semantic DN warning state with the active language."""
        if not self._diameter_warning_codes:
            return self._t("pipe.warning.recommendation_unavailable")
        return "; ".join(
            self._t(
                _DN_WARNING_TRANSLATION_KEYS.get(
                    warning_code,
                    "pipe.warning.recommendation_unavailable",
                )
            )
            for warning_code in self._diameter_warning_codes
        )

    def _refresh_diameter_warning_message(self) -> None:
        """Refresh a visible DN warning without recalculating the diameter."""
        if self._diameter_warning_codes:
            self._message.set(self._render_diameter_warning_message())

    def _t(self, key: str, **kwargs: object) -> str:
        """Resolve localized display text while supporting display-only test doubles."""
        return getattr(self, "_translate", Translator().translate)(key, **kwargs)

    def _translator_proxy(self) -> object:
        """Expose the page's active translation callable to the shared renderer."""
        return type("TranslatorProxy", (), {"translate": self._translate})()

    def _using_library_source(self) -> bool:
        """Return whether the source selector represents the library mode."""
        return self._source.get() not in {
            "Manual", "Manuel", self._translate("message.manual_source"), "manual"
        }

    def set_pipe_selection_listener(
        self, listener: Callable[[dict[str, object], bool, UUID | None], UUID | None],
        removed: Callable[[UUID], None],
    ) -> None:
        """Publish completed results through workspace orchestration, without changing formulas."""
        self._selection_listener = listener
        self._source_removed = removed

    def _notify_pipe_selection(self) -> None:
        self.__dict__.pop("_formula_selection", None)
        self._handover_issue = None
        listener = getattr(self, "_selection_listener", None)
        if not callable(listener):
            return
        try:
            self._source_selection_id = listener(
                self.export_state(), not self._using_library_source(),
                getattr(self, "_source_selection_id", None),
            )
        except ValidationError as error:
            # A diameter-only calculation can be valid while wall inputs are incomplete.
            # No source is fabricated and the last completed selection is retained.
            self._handover_issue = error.issue
        except Exception:
            logging.getLogger(__name__).exception("Unable to publish Pipe Design selection")
