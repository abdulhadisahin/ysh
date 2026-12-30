"""Tkinter page for suction-line loss and ENPY/NPSH calculations."""

from __future__ import annotations
from ui.material_labels import legacy_material_label, material_label, saved_material_label
from ui.widgets.module_visuals import apply_module_visuals

import tkinter as tk
from ui.widgets.input_guidance import localize_guidance
from ui.widgets.advanced_group import AdvancedGroup
from ui.widgets.inline_validation import ANY, NON_NEGATIVE, FieldRule, attach_rules
from ui.widgets.numeric_input import numeric_entry
from ui.manual_entry import ManualEntrySet, edits_number
from ui.widgets.manual_value_block import ManualValueBlock
from engineering.assumptions import DEFAULT_ASSUMPTIONS, CalculationAssumptions
from engineering.manual_values import ENPY_STEPS, HYDRAULIC_STEPS
from ui.widgets.local_loss_toolbar import layout_local_loss_toolbar
import logging
from collections.abc import Callable
from tkinter import messagebox, ttk
from uuid import UUID, uuid4
from dataclasses import replace

from engineering.head_loss.v2_models import DischargeLocalLoss
from engineering.suction_npsh.v2_models import ENPYV2Input, SuctionV2Input
from engineering.pipe_design.transfer import PipeTransferProjectState
from engineering.pipe_design.transfer_serialization import transfer_from_workspace, transfer_to_dict
from services.suction_workflow import SuctionWorkflow
from services.pipe_source_discovery import PipeSourceDiscovery
from ui.pages.discharge_pipe_source import PipeSourcePanel
from ui.widgets.reflow_damper import ReflowDamper

from core.local_loss_item import LocalLossItem
from core.engineering_context import FLUID_SYSTEMS
from engineering.input_parsing import parse_engineering_float
from engineering.validation import ValidationError, ValidationIssue
from engineering.warning_rules import evaluate_npsh, evaluate_npsh_margin, evaluate_velocity
from i18n.translator import Translator
from i18n.validation import render_validation_issue
from ui.formatting import format_input_number, format_scientific, format_small_number, format_user_number
from ui.dialogs.local_loss_item_dialog import LocalLossItemDialog
from ui.widgets.scrollable_treeview import ScrollableTreeview
from ui.widgets.formula_view import FormulaReferencePanel, FormulaSection
from ui.widgets.engineering_warning_panel import EngineeringWarningPanel
from ui.widgets.engineering_components import EmptyState
from ui.widgets.rounded_button import ADD_BUTTON_PALETTE, CLEAR_ALL_BUTTON_PALETTE, DELETE_BUTTON_PALETTE, EDIT_BUTTON_PALETTE, FORMULA_BUTTON_PALETTE, NEUTRAL_BUTTON_PALETTE, SUCTION_PRIMARY_PALETTE, create_rounded_button
from ui.widgets.cards import CalculationCard, InputCard, ResultCard, ResultMetric, SectionHeader


from ui.widgets.calculation_presentation import calculation_button as create_rounded_button, set_result_state


# What the suction-loss and ENPY calculations accept in each field; the entries are marked red against these limits.
INPUT_RULES = {
    "diameter": FieldRule("field.pipe_inside_diameter"), "flow": FieldRule("field.flow_rate"),
    "viscosity": FieldRule("field.kinematic_viscosity"), "length": FieldRule("field.pipe_length", NON_NEGATIVE),
    "roughness": FieldRule("field.roughness", NON_NEGATIVE),
    "pressure": FieldRule("field.suction_pressure", NON_NEGATIVE), "vapour": FieldRule("field.vapour_pressure", NON_NEGATIVE),
    "density": FieldRule("field.fluid_density"), "height": FieldRule("field.static_suction_height", ANY),
    "required": FieldRule("field.npsh_required", ANY, optional=True),
}


class SuctionNPSHPage(ttk.Frame):
    """Collect suction inputs and delegate every calculation to the service."""

    _assumptions: CalculationAssumptions = DEFAULT_ASSUMPTIONS  # the project's; set by the main window

    def __init__(
        self,
        parent: tk.Misc,
        service: object,
        materials: object,
        constants: object,
        translate: Callable[[str], str] | None = None,
    ) -> None:
        """Create a calculation-first suction NPSH page."""
        self._translate = translate or Translator().translate
        super().__init__(parent, padding=12)
        self._service = service
        self._materials = materials
        self._constants = constants
        self._items: dict[str, LocalLossItem] = {}
        self._material_ids: dict[str, UUID] = {}
        self._fields = {
            key: tk.StringVar()
            for key in (
                "diameter", "flow", "viscosity", "length", "roughness",
                "pressure", "vapour", "density", "height", "required",
            )
        }
        self._viscosity_unit = tk.StringVar(value="cSt")
        self._warning_fluid = tk.StringVar(value=self._translate("message.select"))
        self._warning_fluid_codes: dict[str, str] = {}
        self._roughness_source_mode = "material"
        self._roughness_source = tk.StringVar(value=self._translate("selection.standard"))
        self._material = tk.StringVar()
        self._pressure_unit = tk.StringVar(value="bar")
        self._vapour_unit = tk.StringVar(value="Pa")  # vapour pressures are small (100 Pa ... 2.3 kPa); PE stays in bar
        self._loss_status_messages: list[ValidationIssue] = []
        self._enpy_status_messages: list[ValidationIssue] = []
        self._message = tk.StringVar(value="")
        self._result = tk.StringVar()
        self._suction_loss_summary = tk.StringVar(value="—")
        self._enpy_summary = tk.StringVar(value="—")
        self._k_total_summary = tk.StringVar(value="—")
        self._detail_values = {
            key: tk.StringVar(value="—")
            for key in ("flow_regime", "k_total", "npsh_margin")
        }
        # V, Re, k/Di, f, hf, hL of the suction line and PE/(ρg), Pb/(ρg) of the ENPY stage: boxes that can be typed over
        self._manual_boxes = ManualEntrySet(HYDRAULIC_STEPS + ENPY_STEPS)
        self._formula = tk.StringVar()
        self._dirty_callback: object | None = None
        self._suppress_dirty = True
        self._workflow = SuctionWorkflow()
        self._pipe_entries: dict[str, ttk.Entry] = {}
        self._enpy_entries: dict[str, ttk.Entry] = {}
        self._build()
        self._attach_validation()
        self._load_warning_fluids()
        self._load_materials()
        self._set_roughness_source()
        for key in ("diameter", "flow", "viscosity", "length", "roughness"):
            self._fields[key].trace_add("write", self._invalidate_hydraulics)
        for key in ("pressure", "vapour", "density", "height", "required"):
            self._fields[key].trace_add("write", self._invalidate_enpy)
        for variable in (
            *self._fields.values(), self._viscosity_unit, self._roughness_source,
            self._material, self._pressure_unit, self._vapour_unit,
        ):
            variable.trace_add("write", self._mark_dirty)
        self._warning_fluid.trace_add("write", self._on_warning_context_changed)
        self._suppress_dirty = False

    def _build(self) -> None:
        """Create the Suction/ENPY workflow with a measured responsive upper layout."""
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.columnconfigure(2, weight=1)
        top = ttk.Frame(self)
        top.grid(row=0, column=0, columnspan=3, sticky="ew")
        top.columnconfigure(0, weight=1)
        self._header = SectionHeader(top, self._translate("page.suction.title"), self._translate("page.suction.description"))
        self._header.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 10))
        self._pipe_source_panel = PipeSourcePanel(
            top, self._workflow, self._translate, self._pipe_source_changed)
        self._pipe_source_panel.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 8))
        self._fluid_card = InputCard(self, self._translate("section.suction_inputs"))
        fluid = self._fluid_card
        fluid.workspace_surface_role="input"
        fluid.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        for row, (key, label, suffix) in enumerate((
            ("diameter", "field.pipe_inside_diameter", " Di"),
            ("flow", "field.flow_rate", " Q"),
            ("viscosity", "field.kinematic_viscosity", ""),
            ("length", "field.pipe_length", " L"),
        )):
            label_widget = ttk.Label(fluid, text=f"{self._translate(label)}{suffix}")
            label_widget.grid(row=row, column=0, sticky="w", pady=3)
            setattr(self, f"_field_label_{key}", (label_widget, label, suffix))
            entry = numeric_entry(fluid, textvariable=self._fields[key])
            entry.grid(row=row, column=1, sticky="e", padx=(12, 0), pady=3)
            self._pipe_entries[key] = entry
            unit = {"diameter":"mm", "flow":"m³/h", "length":"m"}.get(key)
            if unit: ttk.Label(fluid, text=unit).grid(row=row, column=2, sticky="w", padx=8)
        self._viscosity_box = ttk.Combobox(
            fluid, textvariable=self._viscosity_unit, values=("cSt", "m²/s"),
            state="readonly", width=10,
        )
        self._viscosity_box.grid(row=2, column=2, sticky="w", padx=8)
        # Information only (set by the engineering band): recorded viscosity range of the chosen fluid; the user types the value.
        self._viscosity_hint = tk.StringVar(self)
        ttk.Label(fluid, textvariable=self._viscosity_hint, style="Info.TLabel", wraplength=230).grid(row=2, column=3, sticky="w", padx=(4, 0))
        self._viscosity_box.bind("<<ComboboxSelected>>", self._invalidate_hydraulics)
        self._roughness_source_label = ttk.Label(fluid, text=self._translate("field.roughness_source"))
        self._roughness_source_label.grid(row=5, column=0, sticky="w", pady=(10, 3))
        self._roughness_source_box = ttk.Combobox(
            fluid, textvariable=self._roughness_source,
            values=(self._translate("selection.standard"), self._translate("message.manual_source")), state="readonly", width=18,
        )
        self._roughness_source_box.grid(row=5, column=1, columnspan=2, sticky="w", padx=(12, 0), pady=(10, 3))
        self._roughness_source_box.bind("<<ComboboxSelected>>", self._select_roughness_source)
        self._material_label = ttk.Label(fluid, text=self._translate("selection.pipe_material"))
        self._material_label.grid(row=6, column=0, sticky="w", pady=3)
        self._material_box = ttk.Combobox(fluid, textvariable=self._material, state="readonly", width=34)
        self._material_box.grid(row=6, column=1, columnspan=2, sticky="w", padx=(12, 0), pady=3)
        self._material_box.bind("<<ComboboxSelected>>", self._load_selected_roughness)
        self._active_roughness_label = ttk.Label(fluid, text=self._translate("selection.absolute_roughness"))
        self._active_roughness_label.grid(row=7, column=0, sticky="w", pady=3)
        self._roughness_entry = numeric_entry(fluid, textvariable=self._fields["roughness"])
        self._roughness_entry.grid(row=7, column=1, sticky="e", padx=(12, 0), pady=3)
        self._roughness_unit_label = ttk.Label(fluid, text="mm")
        self._roughness_unit_label.grid(row=7, column=2, sticky="w", padx=8)
        self._roughness_entry.bind("<Key>", self._roughness_typed, add="+")
        self._roughness_entry.bind("<<Paste>>", self._roughness_edited, add="+")
        self._roughness_entry.bind("<<Cut>>", self._roughness_edited, add="+")
        self._standard_roughness_button = ttk.Button(
            fluid, text=self._translate("roughness.use_standard"), command=self._use_standard_roughness)
        self._standard_roughness_button.ysh_compact = True
        self._standard_roughness_button.grid(row=7, column=3, sticky="w", padx=(0, 8), pady=3)
        self._warning_fluid_label = ttk.Label(fluid, text=self._translate("field.system_fluid"))
        self._warning_fluid_label.grid(row=8, column=0, sticky="w", pady=3)
        self._warning_fluid_box = ttk.Combobox(fluid, textvariable=self._warning_fluid, state="readonly", width=22)
        self._warning_fluid_box.grid(row=8, column=1, columnspan=2, sticky="w", padx=(12, 0), pady=3)
        # Rarely changed settings (roughness source, material, roughness, service fluid) sit behind one line.
        self._advanced = AdvancedGroup(
            fluid, 4, self._translate,
            (self._roughness_source_label, self._roughness_source_box, self._material_label, self._material_box,
             self._active_roughness_label, self._roughness_entry, self._roughness_unit_label,
             self._standard_roughness_button),
            self._advanced_summary)
        for variable in (self._fields["roughness"], self._roughness_source, self._material):
            variable.trace_add("write", lambda *_args: self._advanced.refresh_summary())

        self._losses_card = InputCard(self, self._translate("section.local_losses"))
        losses = self._losses_card
        losses.grid(row=1, column=1, sticky="nsew", padx=6)
        losses.columnconfigure(0, weight=1)
        self._tree_container = ScrollableTreeview(losses, columns=("component", "quantity", "k", "total"), show="headings", height=5)
        self._tree = self._tree_container.tree
        self._tree.configure(style="Suction.Treeview")
        for column, label, width in (("component", self._translate("table.component"), 250), ("quantity", self._translate("table.quantity"), 80), ("k", "K", 100), ("total", self._translate("table.quantity_times_k"), 120)):
            self._tree.heading(column, text=label)
            self._tree.column(column, width=width, anchor="w")
        self._tree_container.grid(row=0, column=0, columnspan=4, sticky="nsew")
        self._local_loss_empty_state = EmptyState(losses, "local_loss", "Lokal kayıp elemanı eklenmedi", "Dirsek, vana, süzgeç veya diğer elemanları ekleyerek lokal kayıp hesabını oluşturabilirsiniz.", "Ekle komutunu kullanın.", image_size=150)
        self._local_loss_empty_state.grid(row=0, column=0, columnspan=4, sticky="nsew")
        self._local_loss_empty_state.grid_remove()
        self._tree.bind("<Double-1>", self._edit_loss)
        self._tree.bind("<Return>", self._edit_loss)
        self._tree.bind("<Delete>", self._delete_loss)
        self._loss_actions=ttk.Frame(losses)
        self._loss_actions.grid(row=1,column=0,columnspan=4,sticky='ew',pady=(8,0))
        self._loss_buttons = []
        for column, text_key, command, style, palette in ((0, "common.add", self._add_loss, "RoundedAdd.TButton", ADD_BUTTON_PALETTE), (1, "common.edit", self._edit_loss, "RoundedEdit.TButton", EDIT_BUTTON_PALETTE), (2, "common.delete", self._delete_loss, "RoundedDelete.TButton", DELETE_BUTTON_PALETTE), (3, "action.clear_all", self._clear_losses, "RoundedClearAll.TButton", CLEAR_ALL_BUTTON_PALETTE)):
            button = create_rounded_button(self._loss_actions, self._translate(text_key), command, style=style, palette=palette)
            self._loss_buttons.append((button, text_key))
        self._k_total_context=ttk.Frame(self._loss_actions)
        self._k_total_context_label=ttk.Label(self._k_total_context,text="ΣK:",style="ResultMetricLabel.TLabel")
        self._k_total_context_label.grid(row=0,column=0,sticky='w')
        self._k_total_context_value=ttk.Label(self._k_total_context,textvariable=self._k_total_summary,style="ResultMetricValue.TLabel")
        self._k_total_context_value.grid(row=0,column=1,sticky='w',padx=(8,0))
        layout_local_loss_toolbar(self._loss_actions,tuple(b for b,_ in self._loss_buttons),self._k_total_context)

        self._enpy_card = InputCard(self, self._translate("section.enpy_inputs"))
        enpy = self._enpy_card
        enpy.workspace_surface_role="input"
        enpy.grid(row=1, column=2, sticky="nsew", padx=(6, 0))
        self._enpy_card.configure(text=self._translate("section.enpy_calculation"))
        for row, (key, label, suffix) in enumerate((
            ("pressure", "field.suction_pressure", " PE"), ("vapour", "field.vapour_pressure", " Pb"),
            ("density", "field.fluid_density", " ρ"), ("height", "field.static_suction_height", " HEgeo"),
            ("required", "field.npsh_required_optional", ""),
        )):
            label_widget = ttk.Label(enpy, text=f"{self._translate(label)}{suffix}")
            label_widget.grid(row=row, column=0, sticky="w", pady=3)
            setattr(self, f"_field_label_{key}", (label_widget, label, suffix))
            entry = numeric_entry(enpy, textvariable=self._fields[key])
            entry.grid(row=row, column=1, sticky="e", padx=(12, 0), pady=3)
            self._enpy_entries[key] = entry
            unit = {"density":"kg/m³", "height":"m", "required":"m"}.get(key)
            if unit: ttk.Label(enpy, text=unit).grid(row=row, column=2, sticky="w", padx=8)
            if key == "density":
                # Information only (set by the engineering band): recorded density range of the chosen fluid.
                self._density_hint = tk.StringVar(self)
                ttk.Label(enpy, textvariable=self._density_hint, style="Info.TLabel", wraplength=230).grid(row=row, column=3, sticky="w", padx=(4, 0))
            if key == "vapour":
                # Information only (set by the engineering band): recorded vapour pressure of the chosen fluid.
                self._vapour_hint = tk.StringVar(self)
                ttk.Label(enpy, textvariable=self._vapour_hint, style="Info.TLabel", wraplength=230).grid(row=row, column=3, sticky="w", padx=(4, 0))
        for row, variable in ((0, self._pressure_unit), (1, self._vapour_unit)):
            box = ttk.Combobox(enpy, textvariable=variable, values=("Pa", "kPa", "bar"), state="readonly", width=10)
            box.grid(row=row, column=2, sticky="w", padx=8)
            box.bind("<<ComboboxSelected>>", self._invalidate_enpy)
        self._pressure_note = ttk.Label(
            enpy,
            text=self._translate("suction.pressure_note"),
            wraplength=320,
        )
        self._pressure_note.grid(row=5, column=0, columnspan=3, sticky="w", pady=(8, 0))

        self._results_card = ResultCard(self, self._translate("section.suction_results"))
        results = self._results_card
        results.grid(row=3, column=0, columnspan=3, sticky="nsew", pady=(12, 0))
        results.columnconfigure(0, weight=1)
        results.columnconfigure(1, weight=2)
        self._enpy_metric = ResultMetric(results, self._translate("result.available_npsh"), self._enpy_summary, "m", normal_style_prefix="SuctionResultMetric", error_style_prefix="KeyErrorResultMetric")
        self._enpy_metric.grid(row=0, column=0, sticky="w")
        self._suction_metric = ResultMetric(results, self._translate("result.suction_head_loss"), self._suction_loss_summary, "m", normal_style_prefix="SuctionResultMetric")
        self._suction_metric.grid(row=1, column=0, sticky="w", pady=(8, 0))
        self._result_empty_state = EmptyState(results, "result", self._translate("guidance.empty.title"), self._translate("guidance.empty.suction"), image_size=145)
        self._result_empty_state.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self._details_card = ttk.Frame(results, style="EngineeringDetails.TFrame", padding=(10, 8))
        self._details_card.columnconfigure(0, weight=1)
        self._details_card.columnconfigure(1, weight=1)
        self._details_title = ttk.Label(
            self._details_card,
            text=self._translate("section.calculation_details"),
            style="EngineeringDetailsTitle.TLabel",
        )
        self._details_title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 5))
        self._detail_labels: list[tuple[ttk.Label, str]] = []
        self._manual_block = ManualValueBlock(self._details_card, self._manual_boxes, self._translate, self._manual_changed)
        self._manual_block.grid(row=1, column=0, columnspan=2, sticky="ew")
        detail_specs = (
            ("flow_regime", "result.flow_regime"),
            ("k_total", "result.local_loss_coefficient"),
            ("npsh_margin", "result.npsh_margin"),
        )
        for index, (value_key, label_key) in enumerate(detail_specs):
            row = index // 2 + 2
            column = index % 2
            metric = ttk.Frame(self._details_card, style="EngineeringDetails.TFrame")
            metric.grid(row=row, column=column, sticky="ew", padx=(0 if column == 0 else 10, 0), pady=3)
            metric.columnconfigure(1, weight=1)
            label = ttk.Label(metric, text=self._translate(label_key), style="EngineeringDetailsLabel.TLabel")
            label.grid(row=0, column=0, sticky="w")
            ttk.Label(metric, textvariable=self._detail_values[value_key], style="EngineeringDetailsValue.TLabel").grid(row=0, column=1, sticky="e", padx=(8, 0))
            self._detail_labels.append((label, label_key))
        self._details_card.grid(row=0, column=1, rowspan=2, sticky="new", padx=(12, 0))
        self._details_card.grid_remove()
        self._result_fallback = ttk.Label(results, textvariable=self._result, style="Info.TLabel", justify="left", wraplength=640)
        self._result_fallback.grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self._result_fallback.grid_remove()
        self._warning_panel = EngineeringWarningPanel(results, self._translate)
        self._warning_panel.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self._warning_panel.set_findings(())
        self._message_label = ttk.Label(results, textvariable=self._message, style="Info.TLabel", wraplength=640)
        self._message_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self._formula_label = ttk.Label(results, textvariable=self._formula, justify="left", wraplength=640)
        self._formula_label.grid(row=5, column=0, columnspan=2, sticky="w", pady=(8, 0))
        results.bind("<Configure>", self._on_results_configure, add="+")
        # The command bar sits between the inputs and the results, so the user
        # reads inputs -> calculate -> result -> warnings top to bottom.
        self._actions_card = CalculationCard(self, self._translate("common.calculations"))
        actions = self._actions_card
        actions.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        self._calculate_loss_button = create_rounded_button(actions, self._translate("calculation.calculate"), self._calculate_all, style="SuctionRoundedPrimary.TButton", palette=SUCTION_PRIMARY_PALETTE, primary=True)
        self._calculate_loss_button.grid(row=0, column=0, sticky="w")
        self._clear_button = create_rounded_button(actions, self._translate("common.clear"), self._clear, style="RoundedNeutral.TButton", palette=NEUTRAL_BUTTON_PALETTE)
        self._clear_button.grid(row=0, column=1, sticky="w", padx=(8, 0))
        self._formula_panel = FormulaReferencePanel(self, self._formula_sections, self._translate, self._create_formula_toggle, lambda: hasattr(self, "_last_loss") or hasattr(self, "_last_enpy"), step_provider=self._formula_steps, separate_window=True, module_key="suction_npsh")
        self._formula_panel.grid(
            row=4, column=0, columnspan=3, sticky="ew", pady=(12, 0)
        )
        self._responsive_layout_mode = ""
        self._reflow_damper = ReflowDamper()
        self.bind("<Configure>", self._on_layout_configure, add="+")
        actions.bind("<Configure>", self._on_actions_configure, add="+")
        self.after_idle(self._reflow_layout)
        self._sync_result_empty_state()
        apply_module_visuals(self, "suction_npsh")

    def _attach_validation(self) -> None:
        """Mark a field red while its text could not be calculated (same limits as the calculations)."""
        entries = {**self._pipe_entries, **self._enpy_entries, "roughness": self._roughness_entry}
        self._validators = attach_rules(entries, self._fields, INPUT_RULES, self._translate)

    def _advanced_summary(self) -> str:
        """What the folded roughness settings currently say, so a hidden value is never a surprise."""
        value = self._fields["roughness"].get().strip() or "—"
        source = self._roughness_source.get().strip() or "—"
        if self._roughness_source_box.current() == 1:
            return self._translate("advanced.roughness_summary_manual", source=source, value=value)
        return self._translate("advanced.roughness_summary", source=source, material=self._material.get().strip() or "—", value=value)

    @staticmethod
    def _create_formula_toggle(parent: tk.Misc, text: str, command: Callable[[], None]) -> ttk.Button:
        """Create the Suction-only rounded tertiary Formula toggle."""
        return create_rounded_button(parent, text, command, style="RoundedFormula.TButton", palette=FORMULA_BUTTON_PALETTE, icon_name="formula", icon_size=36)

    def _on_layout_configure(self, event: tk.Event[tk.Misc]) -> None:
        """Reflow only after the live page viewport has a meaningful width."""
        self._reflow_layout(event.width)

    def _reflow_layout(self, available_width: int | None = None) -> None:
        """Choose wide, two-column, or stacked cards from requested widget sizes."""
        width = available_width or self.winfo_width()
        if width <= 1:
            return
        fluid = self._fluid_card
        losses = self._losses_card
        results = self._results_card
        enpy = self._enpy_card
        wide_width = sum(
            card.winfo_reqwidth() for card in (fluid, losses, enpy)
        ) + 24
        two_column_width = max(
            fluid.winfo_reqwidth() + enpy.winfo_reqwidth() + 12,
            losses.winfo_reqwidth(),
            results.winfo_reqwidth(),
            self._actions_card.winfo_reqwidth(),
        )
        content_width = max(1, width - 24)
        if content_width >= wide_width:
            mode = "wide"
        elif content_width >= two_column_width:
            mode = "two-column"
        else:
            mode = "stacked"
        if self._responsive_layout_mode == mode:
            return
        if available_width is not None and self._reflow_damper.blocks(width):
            return
        self._reflow_damper.changed(width)
        self._responsive_layout_mode = mode
        self._apply_responsive_layout(mode)

    def _apply_responsive_layout(self, mode: str) -> None:
        """Apply one normal-grid layout without recreating cards or their state.

        Reading order is always inputs, then the command bar, then results
        (with warnings directly under the numbers), then the formula view.
        """
        for column in range(3):
            self.columnconfigure(column, minsize=0, weight=0)
        fluid, losses, enpy = self._fluid_card, self._losses_card, self._enpy_card
        actions, results, formula = self._actions_card, self._results_card, self._formula_panel
        if mode == "wide":
            for column in range(3):
                self.columnconfigure(column, weight=1)
            fluid.grid_configure(row=1, column=0, columnspan=1, sticky="nsew", padx=(0, 6), pady=0)
            losses.grid_configure(row=1, column=1, columnspan=1, sticky="nsew", padx=6, pady=0)
            enpy.grid_configure(row=1, column=2, columnspan=1, sticky="nsew", padx=(6, 0), pady=0)
            actions.grid_configure(row=2, column=0, columnspan=3, sticky="ew", padx=0, pady=(12, 0))
            results.grid_configure(row=3, column=0, columnspan=3, sticky="nsew", padx=0, pady=(12, 0))
            formula.grid_configure(row=4, column=0, columnspan=3, sticky="ew", pady=(12, 0))
            return
        if mode == "two-column":
            self.columnconfigure(0, weight=1)
            self.columnconfigure(1, weight=1)
            fluid.grid_configure(row=1, column=0, columnspan=1, sticky="nsew", padx=(0, 6), pady=0)
            enpy.grid_configure(row=1, column=1, columnspan=1, sticky="nsew", padx=(6, 0), pady=0)
            self._losses_card.grid_configure(row=2, column=0, columnspan=2, sticky="nsew", padx=0, pady=(12, 0))
            actions.grid_configure(row=3, column=0, columnspan=2, sticky="ew", padx=0, pady=(12, 0))
            results.grid_configure(row=4, column=0, columnspan=2, sticky="nsew", padx=0, pady=(12, 0))
            formula.grid_configure(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 0))
            return
        self.columnconfigure(0, weight=1)
        fluid.grid_configure(row=1, column=0, columnspan=1, sticky="ew", padx=0, pady=0)
        losses.grid_configure(row=2, column=0, columnspan=1, sticky="ew", padx=0, pady=(12, 0))
        enpy.grid_configure(row=3, column=0, columnspan=1, sticky="ew", padx=0, pady=(12, 0))
        actions.grid_configure(row=4, column=0, columnspan=1, sticky="ew", padx=0, pady=(12, 0))
        results.grid_configure(row=5, column=0, columnspan=1, sticky="ew", padx=0, pady=(12, 0))
        formula.grid_configure(row=6, column=0, columnspan=1, sticky="ew", pady=(12, 0))

    def _on_results_configure(self, event: tk.Event[tk.Misc]) -> None:
        """Let status text use the result band's real width instead of a fixed wrap."""
        wrap = max(240, event.width - 48)
        for label in (self._message_label, self._formula_label, self._result_fallback):
            label.configure(wraplength=wrap)

    def _on_actions_configure(self, event: tk.Event[tk.Misc]) -> None:
        """Keep localized calculation actions inside their card instead of clipping."""
        buttons = (
            self._calculate_loss_button,
            self._clear_button,
        )
        required_width = sum(button.winfo_reqwidth() for button in buttons) + 16
        stacked = event.width < required_width
        if getattr(self, "_actions_stacked", None) == stacked:
            return
        self._actions_stacked = stacked
        for row, button in enumerate(buttons):
            if stacked:
                button.grid_configure(row=row, column=0, sticky="w", padx=0, pady=(0 if row == 0 else 6, 0))
            else:
                button.grid_configure(row=0, column=row, sticky="w", padx=(0 if row == 0 else 8, 0), pady=0)

    def refresh_texts(self) -> None:
        """Refresh suction/ENPY labels without altering staged calculation state."""
        localize_guidance(self, 'suction', self._translate)
        manual = self._roughness_source_mode == "manual"
        self._suppress_dirty = True
        try:
            self._roughness_source.set(self._translate(
                "message.manual_source" if manual else "selection.standard"
            ))
        finally:
            self._suppress_dirty = False
        self._pipe_source_panel.refresh_texts()
        self._header.set_content(self._translate("page.suction.title"), self._translate("page.suction.description"))
        self._fluid_card.configure(text=self._translate("section.suction_inputs"))
        self._losses_card.configure(text=self._translate("section.local_losses"))
        self._enpy_card.configure(text=self._translate("section.enpy_calculation"))
        self._results_card.configure(text=self._translate("section.suction_results"))
        self._actions_card.configure(text=self._translate("common.calculations"))
        for key in ("diameter", "flow", "viscosity", "length", "pressure", "vapour", "density", "height", "required"):
            label, text_key, suffix = getattr(self, f"_field_label_{key}")
            label.configure(text=f"{self._translate(text_key)}{suffix}")
        self._suction_metric.set_label(self._translate("result.suction_head_loss"))
        self._enpy_metric.set_label(self._translate("result.available_npsh"))
        self._roughness_source_label.configure(text=self._translate("field.roughness_source"))
        if getattr(self, "_advanced", None) is not None:
            self._advanced.refresh()
        self._material_label.configure(text=self._translate("selection.pipe_material"))
        self._active_roughness_label.configure(text=self._translate("selection.absolute_roughness"))
        self._standard_roughness_button.configure(text=self._translate("roughness.use_standard"))
        self._warning_fluid_label.configure(text=self._translate("field.system_fluid"))
        self._load_warning_fluids()
        self._warning_panel.refresh_texts()
        self._pressure_note.configure(text=self._translate("suction.pressure_note"))
        self._roughness_source_box.configure(values=(
            self._translate("selection.standard"),
            self._translate("message.manual_source"),
        ))
        self._tree.heading("component", text=self._translate("table.component"))
        self._tree.heading("quantity", text=self._translate("table.quantity"))
        self._tree.heading("total", text=self._translate("table.quantity_times_k"))
        for button, text_key in self._loss_buttons:
            button.configure(text=self._translate(text_key))
        self._calculate_loss_button.configure(text=self._translate("calculation.calculate"))
        self._clear_button.configure(text=self._translate("common.clear"))
        self._details_title.configure(text=self._translate("section.calculation_details"))
        for label, key in self._detail_labels:
            label.configure(text=self._translate(key))
        self._manual_block.refresh_texts()
        self._render_status()
        self._render_current_results()
        self._formula_panel.refresh_texts()

    def set_dirty_callback(self, callback: object) -> None:
        """Register the optional active-project dirty callback."""
        self._dirty_callback = callback

    def _load_warning_fluids(self) -> None:
        selected = self._selected_warning_fluid()
        self._warning_fluid_codes = {self._translate("message.select"): ""}
        self._warning_fluid_codes.update({item.turkish_label: item.code for item in FLUID_SYSTEMS})
        self._warning_fluid_box.configure(values=list(self._warning_fluid_codes))
        self._set_warning_fluid(selected)

    def _selected_warning_fluid(self) -> str | None:
        return self._warning_fluid_codes.get(self._warning_fluid.get(), "") or None

    def _set_warning_fluid(self, code: str | None) -> None:
        self._warning_fluid.set(next((label for label, item_code in self._warning_fluid_codes.items() if item_code == (code or "")), self._translate("message.select")))

    def _on_warning_context_changed(self, *_args: object) -> None:
        if not self._suppress_dirty:
            self._mark_dirty()
        self._evaluate_engineering_warnings()

    def _evaluate_engineering_warnings(self) -> None:
        """Combine independent advisory velocity and critical NPSH findings."""
        findings = []
        loss = getattr(self, "_last_loss", None)
        fluid = self._selected_warning_fluid()
        if loss is not None and fluid is not None:
            findings.extend(evaluate_velocity(fluid, "SUCTION", loss.flow_velocity_m_s))
        provider=getattr(self,'_engineering_rule_provider',None)
        if loss is not None and callable(provider):
            projected=provider(loss.flow_velocity_m_s)
            if projected is not None:findings=list(projected)
        enpy = getattr(self, "_last_enpy", None)
        if enpy is not None and enpy.npsh_margin_m is not None:
            required = enpy.enpym_available_m - enpy.npsh_margin_m
            findings.extend(evaluate_npsh(enpy.enpym_available_m, required))
            findings.extend(evaluate_npsh_margin(enpy.enpym_available_m, required, self._assumptions.npsh_margin_m))
        if hasattr(self, "_warning_panel"):
            self._warning_panel.set_findings(findings)

    def _mark_dirty(self, *_args: object) -> None:
        """Notify the active project only for genuine user-owned changes."""
        if not self._suppress_dirty and callable(self._dirty_callback):
            self._dirty_callback()

    def export_state(self) -> dict[str, object]:
        """Serialize page inputs without storing rendered stage-status text."""
        return {"fields": {key: value.get() for key, value in self._fields.items()}, "viscosity_unit": self._viscosity_unit.get(), "roughness_source": self._roughness_source_mode, "material": self._material.get(), "pressure_unit": self._pressure_unit.get(), "vapour_unit": self._vapour_unit.get(), "warning_fluid": self._selected_warning_fluid(), "items": [{"id": identifier, "name": item.name, "quantity": item.quantity, "k": item.k_coefficient} for identifier, item in self._items.items()], "result": self._result.get(), "formula": self._formula.get(), "manual": self._manual_boxes.to_state()}

    def load_state(self, state: dict[str, object]) -> None:
        """Restore saved page data without modifying shared materials."""
        self._suppress_dirty = True
        try:
            for field in self._fields.values():
                field.set("")
            for key, value in dict(state.get("fields", {})).items():
                if key in self._fields: self._fields[key].set(format_input_number(value))
            self._viscosity_unit.set(str(state.get("viscosity_unit", "cSt")));saved_source=str(state.get("roughness_source", "material"));self._roughness_source_mode="manual" if saved_source in {"manual","Manual"} else "material";self._roughness_source.set(self._translate("message.manual_source") if self._roughness_source_mode=="manual" else self._translate("selection.standard"));self._material.set(saved_material_label(str(state.get("material", "")), self._material_ids, getattr(self, "_material_legacy", {})));self._pressure_unit.set(str(state.get("pressure_unit", "bar")));self._vapour_unit.set(str(state.get("vapour_unit", "bar")) if self._fields["vapour"].get().strip() else "Pa")  # a saved unit only matters beside a typed Pb
            self._set_warning_fluid(state.get("warning_fluid") if isinstance(state.get("warning_fluid"),str) else None)
            self._items={str(item["id"]):LocalLossItem(str(item["name"]),int(item["quantity"]),float(item["k"])) for item in state.get("items", []) if isinstance(item,dict)};self._refresh_losses();self._set_roughness_source(reset_value=False);self._invalidate_hydraulics(force=True);self._set_status("loss",[]);self._set_status("enpy",[]);self._result.set(str(state.get("result", "")));self._formula.set(str(state.get("formula", "")));self._manual_boxes.load_state(state.get("manual"));self._manual_block.refresh();self._sync_detail_presentation()
            manual = transfer_from_workspace({"suction_npsh": state}).suction
            self._workflow.discovery.set_input("suction", manual)
            self._on_pipe_sources_changed()
            self._pipe_source_panel.reset_choice()
        finally:
            self._suppress_dirty = False

    def clear_state(self) -> None:
        """Clear this page to its normal project-free defaults."""
        self._suppress_dirty = True
        try:
            self._clear()
        finally:
            self._suppress_dirty = False

    def _load_materials(self) -> None:
        from services.library_scope import material_relevant
        self._material_ids.clear()
        self._material_legacy = {}
        labels: list[str] = []
        family = getattr(self, "_project_family", lambda: None)()
        for material in self._materials.get_all_materials():
            if not material_relevant(family, material.name, material.designation):
                continue
            label = material_label(material.name, material.designation, self._translate)
            labels.append(label)
            self._material_ids[label] = material.id
            self._material_legacy[legacy_material_label(material.name, material.designation)] = material.id
        self._material_box.configure(values=labels)

    def _set_roughness_source(self, _event: object | None = None, *, reset_value: bool = True) -> None:
        manual = self._roughness_source_mode == "manual"
        self._material_box.configure(state="disabled" if manual else "readonly")
        self._roughness_entry.configure(state="normal")
        self._standard_roughness_button.configure(state="normal" if manual else "disabled")
        if manual:
            if reset_value:
                self._fields["roughness"].set("")
        else:
            self._load_selected_roughness()
        self._invalidate_hydraulics()

    def _roughness_typed(self, event: object) -> None:
        """Typing in the box that shows the standard ε makes it manual at once, keeping the text to be edited in place."""
        if edits_number(getattr(event, "char", ""), getattr(event, "keysym", "")):
            self._roughness_edited(event)

    def _roughness_edited(self, _event: object | None = None) -> None:
        if self._roughness_source_mode == "manual":
            return
        self._roughness_source_box.current(1)
        self._roughness_source_mode = "manual"
        self._set_roughness_source(reset_value=False)

    def _select_roughness_source(self, _event: object | None = None) -> None:
        """Map a selected display value to the stable roughness-source state."""
        self._roughness_source_mode = "manual" if self._roughness_source_box.current() == 1 else "material"
        self._set_roughness_source()

    def _use_standard_roughness(self) -> None:
        """Drop a typed ε: the page returns to the standard value of the selected pipe material (none selected: empty)."""
        self._roughness_source_box.current(0)
        self._select_roughness_source()

    def _load_selected_roughness(self, _event: object | None = None) -> None:
        identifier = self._material_ids.get(self._material.get())
        if identifier is None:
            self._fields["roughness"].set("")
            return
        material = self._materials.get_material(identifier)
        if material.roughness_mm is None:
            self._fields["roughness"].set("")
            self._set_status("loss", [ValidationIssue("material_roughness_missing")])
            return
        self._fields["roughness"].set(format_input_number(material.roughness_mm))
        self._invalidate_hydraulics()

    def _refresh_losses(self) -> None:
        for row in self._tree.get_children():
            self._tree.delete(row)
        for identifier, item in self._items.items():
            self._tree.insert("", "end", iid=identifier, values=(item.name, item.quantity, format_input_number(item.k_coefficient), format_user_number(item.subtotal_k)))
        (self._tree_container.grid_remove if not self._items else self._tree_container.grid)()
        (self._local_loss_empty_state.grid if not self._items else self._local_loss_empty_state.grid_remove)()

    def _add_loss(self) -> None:
        item = LocalLossItemDialog(self, translate=self._translate, components=self._service.local_loss_components).show()
        if item is not None:
            self._items[str(uuid4())] = item
            self._refresh_losses()
            self._invalidate_hydraulics()
            self._mark_dirty()

    def _edit_loss(self, _event: object | None = None) -> str:
        selected = self._tree.selection()
        if not selected:
            return "break"
        identifier = selected[0]
        item = LocalLossItemDialog(self, self._items[identifier], translate=self._translate, components=self._service.local_loss_components).show()
        if item is not None:
            self._items[identifier] = item
            self._refresh_losses()
            self._tree.selection_set(identifier)
            self._invalidate_hydraulics()
            self._mark_dirty()
        return "break"

    def _delete_loss(self, _event: object | None = None) -> str:
        selected = self._tree.selection()
        if selected and messagebox.askyesno(self._translate("dialog.delete_local_loss"), self._translate("confirm.delete_local_loss"), parent=self):
            del self._items[selected[0]]
            self._refresh_losses()
            self._invalidate_hydraulics()
            self._mark_dirty()
        return "break"

    def _clear_losses(self) -> None:
        if self._items and messagebox.askyesno(self._translate("dialog.clear_local_losses"), self._translate("confirm.clear_local_losses"), parent=self):
            self._items.clear()
            self._refresh_losses()
            self._invalidate_hydraulics()
            self._mark_dirty()

    def _calculate_suction_loss(self) -> None:
        if hasattr(self,'_fluid_preflight') and not self._fluid_preflight():return
        """Calculate hydraulics without requiring pressure or NPSH inputs."""
        try:
            labels = {"diameter": "Pipe Inside Diameter (mm)", "flow": "Flow Rate", "viscosity": "Kinematic Viscosity", "length": "Pipe Length", "roughness": "Roughness (mm)"}
            field_keys = {"diameter": "field.pipe_inside_diameter", "flow": "field.flow_rate", "viscosity": "field.kinematic_viscosity", "length": "field.pipe_length", "roughness": "field.roughness"}
            number = lambda name: parse_engineering_float(self._fields[name].get(), field_name=labels[name], field_key=field_keys[name])
            material_id = self._material_ids.get(self._material.get()) if self._using_library_source() else None
            if self._using_library_source() and material_id is None:
                raise ValidationError(ValidationIssue("selection_required", "selection.pipe_material"))
            if self._using_library_source() and not self._fields["roughness"].get().strip():
                raise ValidationError(ValidationIssue("material_roughness_missing"))
            if not self._workflow.pipe_fields_readonly:
                self._workflow.edit_manual(diameter_mm=number("diameter"), flow_m3_h=number("flow"))
            else:
                self._sync_pipe_fields()
            value = SuctionV2Input(
                pipe_input=self._workflow.pipe_input, viscosity=number("viscosity"),
                viscosity_unit=self._viscosity_unit.get(), pipe_length_m=number("length"),
                roughness_mm=None if material_id else number("roughness"), material_id=material_id,
                local_losses=tuple(DischargeLocalLoss(item.name, item.quantity, item.k_coefficient)
                                   for item in self._items.values()),
                manual=self._manual_boxes.manual_values(), assumptions=self._assumptions,
            )
            result = self._service.calculate_suction_loss_v2(value)
        except ValidationError as error:
            self._result.set("")
            self._set_status("loss", [error.issue])
            return
        except Exception:
            logging.getLogger(__name__).exception("Suction-loss calculation failed")
            self._result.set("")
            self._set_status("loss", [ValidationIssue("unexpected_error")])
            return
        self.__dict__.pop("_last_enpy", None)
        self._last_loss = result
        loss = result
        format_value = format_user_number
        self._suction_loss_summary.set(format_value(loss.total_hydraulic_loss_m))
        self._k_total_summary.set(format_value(loss.local_loss_coefficient_total))
        self._enpy_summary.set("—")
        self._render_current_results()
        self._set_status("loss", loss.warnings)
        self._set_status("enpy", [])
        self._evaluate_engineering_warnings()
        self._formula.set("")
        self._mark_dirty()
        self._refresh_formula_panel()

        from services.snapshot_events import notify_success
        notify_success(self,"hydraulics",result)

    def _regime_text(self, regime: object) -> str:
        key = f"regime.{regime}"
        shown = self._translate(key)
        return str(regime) if shown == key else shown

    @staticmethod
    def _clean_number(value: object) -> str:
        """Drop binary float noise (163.10000000000002 -> 163.1) without rounding the value."""
        if value is None:
            return ""
        try:
            return format(float(value), ".12g")
        except (TypeError, ValueError):
            return str(value)

    def _calculate_all(self) -> None:
        """Single Calculate action: suction-line loss first, then ENPY."""
        self._calculate_suction_loss()
        if getattr(self, "_last_loss", None) is not None:
            self._calculate_enpy()

    def _calculate_enpy(self) -> None:
        if hasattr(self,'_fluid_preflight') and not self._fluid_preflight():return
        """Calculate ENPY using the current valid suction-line loss only."""
        loss = getattr(self, "_last_loss", None)
        if loss is None:
            self._set_status("enpy", [ValidationIssue("suction_loss_required_for_enpy")])
            return
        try:
            labels = {"pressure": "Suction Pressure (PE)", "vapour": "Vapour Pressure (Pb)", "density": "Fluid Density", "height": "Static Suction Height"}
            field_keys = {"pressure": "field.suction_pressure", "vapour": "field.vapour_pressure", "density": "field.fluid_density", "height": "field.static_suction_height"}
            number = lambda name: parse_engineering_float(self._fields[name].get(), field_name=labels[name], field_key=field_keys[name])
            value = ENPYV2Input(
                suction_pressure=number("pressure"), suction_pressure_unit=self._pressure_unit.get(),
                vapour_pressure=number("vapour"), vapour_pressure_unit=self._vapour_unit.get(),
                density_kg_m3=number("density"), static_suction_height_m=number("height"),
                npsh_required_m=parse_engineering_float(self._fields["required"].get(),
                    field_name="NPSH Required", allow_empty=True, field_key="field.npsh_required"),
                manual=self._manual_boxes.manual_values(), assumptions=self._assumptions,
            )
            result = self._service.calculate_enpy_v2(loss, value)
        except ValidationError as error:
            self._set_status("enpy", [error.issue])
            return
        except Exception:
            logging.getLogger(__name__).exception("ENPY calculation failed")
            self._set_status("enpy", [ValidationIssue("unexpected_error")])
            return
        self._last_enpy = result
        format_value = format_user_number
        self._enpy_summary.set(format_value(result.enpym_available_m))
        self._render_current_results()
        self._set_status("enpy", result.warnings)
        self._evaluate_engineering_warnings()
        self._formula.set("")
        self._mark_dirty()
        self._refresh_formula_panel()

        from services.snapshot_events import notify_success
        notify_success(self,"enpy",result)

    def _formula_steps(self) -> tuple:
        """Formula steps of the stored stage; identical to the frozen snapshot's by construction."""
        from engineering.snapshots.builders import suction_formula_steps
        enpy = getattr(self, "_last_enpy", None)
        return suction_formula_steps(enpy) or suction_formula_steps(getattr(self, "_last_loss", None))

    def _formula_sections(self) -> list[FormulaSection]:
        """Return static suction/ENPY reference and stored-result substitutions."""
        loss = getattr(self, "_last_loss", None)
        enpy = getattr(self, "_last_enpy", None)
        sections = [
            FormulaSection("FORMULA", f"V = 4Q / (πDi²)\nRe = VDi / ν\nk/Di = k / Di\nf = {self._translate('formula.approved_ysh_moody_result')}\nKtotal = Σ(quantity × K)\nhL = Cl × Ktotal × Q² / Di⁴\nhf = Cf × f × L × Q² / Di⁵\nhe = hf + hL", "1. SUCTION HYDRAULICS", "formula"),
            FormulaSection("VARIABLES", f"Di | {self._translate('field.pipe_inside_diameter')} | mm\nQ | {self._translate('field.flow_rate')} | m³/h\nν | {self._translate('field.kinematic_viscosity')} | m²/s\nL | {self._translate('field.pipe_length')} | m\nk | {self._translate('field.roughness')} | mm\nKtotal | {self._translate('formula.total_local_loss_coefficient')} | −\nCl | {self._translate('engineering.Cl')} | −\nCf | {self._translate('engineering.Cf')} | −\nhe | {self._translate('result.suction_head_loss')} | m", "1. SUCTION HYDRAULICS", "variables"),
            FormulaSection("CURRENT SUBSTITUTION", self._translate("message.available_after_suction_calculation"), "1. SUCTION HYDRAULICS", "substitution"),
            FormulaSection("RESULT", self._translate("message.available_after_suction_calculation"), "1. SUCTION HYDRAULICS", "result"),
            FormulaSection("FORMULA", f"ENPYm = PE/(ρg) − Pb/(ρg) − HEgeo − he\nΔENPY = ENPYm − NPSHr", "2. ENPY / NPSH AVAILABLE", "formula"),
            FormulaSection("VARIABLES", f"PE | {self._translate('field.suction_pressure')} | Pa\nPb | {self._translate('field.vapour_pressure')} | Pa\nρ | {self._translate('field.fluid_density')} | kg/m³\ng | {self._translate('formula.standard_gravity')} | m/s²\nHEgeo | {self._translate('field.static_suction_height')} | m\nENPYm | {self._translate('result.available_npsh')} | m\nNPSHr | {self._translate('field.npsh_required')} | m\nΔENPY | {self._translate('result.npsh_margin')} | m", "2. ENPY / NPSH AVAILABLE", "variables"),
            FormulaSection("NOTE", self._translate("formula.suction_enpy_note"), "2. ENPY / NPSH AVAILABLE", "note"),
            FormulaSection("CURRENT SUBSTITUTION", self._translate("message.available_after_enpy_calculation"), "2. ENPY / NPSH AVAILABLE", "substitution"),
            FormulaSection("RESULT", self._translate("message.available_after_enpy_calculation"), "2. ENPY / NPSH AVAILABLE", "result"),
        ]
        if loss is not None:
            sections[2] = FormulaSection("CURRENT SUBSTITUTION", f"ν = {format_scientific(loss.metadata['viscosity_m2s'])} m²/s\nCl = {format_user_number(loss.metadata['local_loss_coefficient'])}\nCf = {format_user_number(loss.metadata['pipe_loss_coefficient'])}\nRe = {format_user_number(loss.reynolds_number)}\nf = {format_small_number(loss.friction_factor)}\nhL = {format_user_number(loss.local_loss_m)} m\nhf = {format_user_number(loss.pipe_friction_loss_m)} m", "1. SUCTION HYDRAULICS", "substitution")
            sections[3] = FormulaSection("RESULT", f"{self._translate('result.suction_head_loss')} he = {format_user_number(loss.total_hydraulic_loss_m)} m", "1. SUCTION HYDRAULICS", "result")
        if enpy is not None:
            sections[7] = FormulaSection("CURRENT SUBSTITUTION", f"PE = {format_user_number(enpy.metadata['suction_pressure_pa'])} Pa\nPb = {format_user_number(enpy.metadata['vapour_pressure_pa'])} Pa\nHEgeo = {self._fields['height'].get()} m\nhe = {format_user_number(enpy.suction_loss_m)} m\nENPYm = PE/(ρg) − Pb/(ρg) − HEgeo − he", "2. ENPY / NPSH AVAILABLE", "substitution")
            sections[8] = FormulaSection("RESULT", f"{self._translate('result.available_npsh')} = {format_user_number(enpy.enpym_available_m)} m" + ("" if enpy.npsh_margin_m is None else f"\n{self._translate('result.npsh_margin')} = {format_user_number(enpy.npsh_margin_m)} m"), "2. ENPY / NPSH AVAILABLE", "result")
        return sections

    def set_assumptions(self, assumptions: CalculationAssumptions) -> None:
        """The project's calculation assumptions changed: both stages no longer match them."""
        if assumptions == self._assumptions:
            return
        self._assumptions = assumptions
        self._invalidate_hydraulics()

    def _invalidate_hydraulics(self, _event: object | None = None, *_args: object, force: bool = False) -> None:
        """Invalidate both calculation stages after a hydraulic input changes."""
        if self._suppress_dirty and not force:
            return
        self.__dict__.pop("_last_loss", None);self.__dict__.pop("_last_enpy", None);self.__dict__.pop("_loss_display", None)
        self._result.set("")
        self._suction_loss_summary.set("—")
        self._enpy_summary.set("—")
        self._k_total_summary.set("—")
        for detail_value in self._detail_values.values():
            detail_value.set("—")
        self._manual_boxes.clear_result()
        self._manual_block.refresh()
        self._sync_detail_presentation()
        self._formula.set("")
        self._set_status("loss", [])
        self._set_status("enpy", [])
        if hasattr(self, "_warning_panel"):
            self._warning_panel.set_findings(())
        self._mark_dirty()
        self._refresh_formula_panel()

    def _invalidate_enpy(self, _event: object | None = None, *_args: object) -> None:
        """Invalidate ENPY while retaining a still-valid hydraulic result."""
        if self._suppress_dirty:
            return
        self.__dict__.pop("_last_enpy", None)
        self._result.set(getattr(self, "_loss_display", ""))
        self._enpy_summary.set("—")
        self._manual_boxes.clear_result(ENPY_STEPS)
        self._manual_block.refresh()
        self._formula.set("")
        self._set_status("enpy", [])
        self._mark_dirty()
        self._refresh_formula_panel()

    def _refresh_formula_panel(self) -> None:
        """Update the expanded inline reference after state changes."""
        if self._formula_panel.expanded:
            self._formula_panel.refresh()

    def _render_current_results(self) -> None:
        """Render stored suction and ENPY results in the active language."""
        loss = getattr(self, "_last_loss", None)
        if loss is None:
            self._sync_detail_presentation()
            return
        value = format_user_number
        self._manual_boxes.show_result(
            {"V": loss.flow_velocity_m_s, "Re": loss.reynolds_number, "k_Di": loss.relative_roughness,
             "f": loss.friction_factor, "hf": loss.pipe_friction_loss_m, "hL": loss.local_loss_m},
            loss.metadata.get("manual", ()))
        self._detail_values["flow_regime"].set(self._regime_text(loss.flow_regime))
        self._detail_values["k_total"].set(value(loss.local_loss_coefficient_total))
        display = "\n".join((
            f"{self._translate('result.flow_velocity')}: {value(loss.flow_velocity_m_s)} m/s    "
            f"{self._translate('result.reynolds_number')}: {value(loss.reynolds_number)}    "
            f"{self._translate('result.flow_regime')}: {self._regime_text(loss.flow_regime)}",
            f"{self._translate('result.relative_roughness')}: {format_small_number(loss.relative_roughness)}    "
            f"{self._translate('result.friction_factor')}: {format_small_number(loss.friction_factor)}",
            f"{self._translate('result.pipe_friction_loss')}: {value(loss.pipe_friction_loss_m)} m    "
            f"{self._translate('result.local_loss_coefficient')}: {value(loss.local_loss_coefficient_total)}    "
            f"{self._translate('result.local_loss')}: {value(loss.local_loss_m)} m",
            f"{self._translate('result.suction_head_loss')}: {value(loss.total_hydraulic_loss_m)} m",
        ))
        enpy = getattr(self, "_last_enpy", None)
        if enpy is not None:
            self._manual_boxes.show_result(
                {"PE": enpy.suction_pressure_head_m, "Pb": enpy.vapour_pressure_head_m},
                enpy.metadata.get("manual", ()))
            self._detail_values["npsh_margin"].set(
                "—" if enpy.npsh_margin_m is None else f"{value(enpy.npsh_margin_m)} m"
            )
            display += "\n" + (
                f"{self._translate('result.suction_pressure_head')}: {value(enpy.suction_pressure_head_m)} m    "
                f"{self._translate('result.vapour_pressure_head')}: {value(enpy.vapour_pressure_head_m)} m\n"
                f"{self._translate('result.available_npsh')}: {value(enpy.enpym_available_m)} m"
                + ("" if enpy.npsh_margin_m is None else f"    {self._translate('result.npsh_margin')}: {value(enpy.npsh_margin_m)} m")
            )
        else:
            self._manual_boxes.clear_result(ENPY_STEPS)
            self._detail_values["npsh_margin"].set("—")
        self._manual_block.refresh()
        self._loss_display = display
        self._result.set(display)
        self._sync_detail_presentation()

    def _sync_detail_presentation(self) -> None:
        """Prefer structured live metrics while retaining persisted-text fallback."""
        if getattr(self, "_last_loss", None) is not None:
            self._details_card.grid()
            self._result_fallback.grid_remove()
        elif self._result.get().strip():
            self._details_card.grid_remove()
            self._result_fallback.grid()
        else:
            self._details_card.grid_remove()
            self._result_fallback.grid_remove()
        self._sync_result_empty_state()

    def _sync_result_empty_state(self) -> None:
        """Keep validation/warnings primary and otherwise guide an empty result card."""
        has_result = getattr(self, "_last_loss", None) is not None
        set_result_state(getattr(self,"_results_card",None),has_result or getattr(self,"_last_enpy",None) is not None)
        has_message = bool(self._loss_status_messages or self._enpy_status_messages)
        enpy = getattr(self, "_last_enpy", None)
        # Red when the pump cannot suck: ENPY is negative or below the required value (margin included).
        self._enpy_metric.set_state("error" if enpy is not None and enpy.warnings else "normal")
        for metric in (self._enpy_metric, self._suction_metric):
            (metric.grid if has_result or has_message else metric.grid_remove)()
        (self._result_empty_state.grid_remove if has_result or has_message else self._result_empty_state.grid)()

    def _using_library_source(self) -> bool:
        """Return whether the active roughness source is the material library."""
        return self._roughness_source_mode == "material"

    def _clear(self) -> None:
        self._workflow.manual(PipeTransferProjectState().suction.manual_values)
        self._pipe_source_panel.reset_choice()
        self._on_pipe_sources_changed()
        for field in self._fields.values():
            field.set("")
        self._items.clear()
        self._refresh_losses()
        self._material.set("")
        self._set_warning_fluid(None)
        self._viscosity_unit.set("cSt")
        self._roughness_source_mode = "material"
        self._roughness_source.set(self._translate("selection.standard"))
        self._pressure_unit.set("bar")
        self._vapour_unit.set("Pa")
        self._manual_boxes.reset()
        self._set_roughness_source()
        self._invalidate_hydraulics(force=True)
        self._mark_dirty()

    def _manual_changed(self, key: str) -> None:
        """A box was typed over (or restored): the stage that uses it, and what follows, is no longer current."""
        if key in ENPY_STEPS:
            self._invalidate_enpy()
        else:
            self._invalidate_hydraulics()

    def _set_status(self, stage: str, messages: list[ValidationIssue]) -> None:
        """Store semantic status separately for the hydraulic and ENPY stages."""
        if stage == "loss":
            self._loss_status_messages = list(messages)
        else:
            self._enpy_status_messages = list(messages)
        self._render_status()

    def _render_status(self) -> None:
        """Render current stage status without recalculating either stage."""
        messages = self._enpy_status_messages or self._loss_status_messages
        if not messages:
            self._message.set(self._translate("message.ready"))
            if hasattr(self, "_result_empty_state"):
                self._sync_result_empty_state()
            return
        self._message.set(
            "; ".join(
                render_validation_issue(message, self._translator_proxy())
                for message in messages
            )
        )
        if hasattr(self, "_result_empty_state"):
            self._sync_result_empty_state()

    def _translator_proxy(self) -> object:
        """Expose the active translator to the shared semantic issue renderer."""
        return type("TranslatorProxy", (), {"translate": self._translate})()

    def attach_pipe_sources(self, discovery: PipeSourceDiscovery) -> None:
        """Share discovery with Basma while retaining independent applied suction inputs."""
        self._workflow.discovery = discovery
        discovery.subscribe(self._on_pipe_sources_changed)
        self._on_pipe_sources_changed()

    def set_transfer_state(self, state: PipeTransferProjectState) -> None:
        """Restore exact applied values; no calculation or live-source refresh occurs."""
        self._workflow.state = state.refresh()
        self._on_pipe_sources_changed()

    def export_transfer_state(self) -> dict[str, object]:
        """Store Emme in the existing namespace, preserving Basma and source ownership."""
        if not self._workflow.pipe_fields_readonly:
            manual = transfer_from_workspace({"suction_npsh": self.export_state()}).suction
            current, parsed = self._workflow.pipe_input.manual_values, manual.manual_values
            if (current.flow_rate_m3_h, current.actual_internal_diameter_mm) != (
                parsed.flow_rate_m3_h, parsed.actual_internal_diameter_mm
            ):
                self._workflow.discovery.set_input("suction", manual)
        return transfer_to_dict(self._workflow.state)

    def _on_pipe_sources_changed(self) -> None:
        # Discovery only changes status. Keep results until an explicit input action.
        self._pipe_source_panel.render()
        self._sync_pipe_fields()

    def _pipe_source_changed(self, inputs_changed: bool) -> None:
        if inputs_changed:
            self._sync_pipe_fields(apply_manual=True)
            self._invalidate_hydraulics()
        self._mark_dirty()

    def _sync_pipe_fields(self, apply_manual: bool = False) -> None:
        previous = self._suppress_dirty
        self._suppress_dirty = True
        try:
            linked = self._workflow.pipe_fields_readonly
            if linked or apply_manual:
                values = self._workflow.pipe_input.used_values
                for key, value in (("diameter", values.actual_internal_diameter_mm),
                                   ("flow", values.flow_rate_m3_h)):
                    self._fields[key].set(format_input_number(self._clean_number(value)))
            for key in ("diameter", "flow"):
                self._pipe_entries[key].configure(state="readonly" if linked else "normal")
        finally:
            self._suppress_dirty = previous
