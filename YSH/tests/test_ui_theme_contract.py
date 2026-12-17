"""Semantic contracts for the Phase-1 YSH ttk visual design system."""

from __future__ import annotations

from pathlib import Path

from ui.theme import colors


ROOT = Path(__file__).resolve().parents[1]


def test_design_system_exposes_the_d243_semantic_palette() -> None:
    """D243 keeps the navy / white / gold decisions centralized."""
    assert colors.NAVY == "#102B46"
    assert colors.DEEP_NAVY == "#091B2D"
    assert colors.NAVY_TEXT == "#152B3F"
    assert colors.GOLD == "#F2B705"
    assert colors.PIPE == colors.GOLD
    assert colors.TRANSFER == colors.GOLD
    assert colors.DISCHARGE == colors.NAVY
    assert colors.SUCTION == "#35698F"
    assert colors.APP_BACKGROUND == "#EEF2F5"
    assert colors.SECONDARY_SURFACE == "#F4F6F8"
    assert colors.CARD_SURFACE == "#FFFFFF"
    assert colors.BORDER == "#D3DAE1"
    assert colors.STRONG_BORDER == "#A9B7C4"
    assert colors.ERROR == "#E52B32"
    assert colors.TEXT_PRIMARY != colors.BACKGROUND


def test_ttk_styles_cover_tabs_buttons_and_project_identity() -> None:
    """The shared style layer defines visual behavior for main-shell semantics."""
    source = (ROOT / "ui/theme/styles.py").read_text(encoding="utf-8")
    for style_name in (
        "Primary.TButton", "Secondary.TButton", "Success.TButton",
        "Warning.TButton", "Danger.TButton", "Neutral.TButton",
    ):
        assert style_name in source
    assert 'background=[("selected", colors.PRIMARY)' in source
    assert "Vertical.TScrollbar" in source
    assert "WarningCard.TLabelframe" in source
    assert "CriticalResultMetric" in source
    assert "UnavailableResultMetric" in source


def test_theme_defines_the_existing_shell_and_sidebar_style_hooks() -> None:
    """Shell composition uses explicit native-ttk styles instead of defaults."""
    source = (ROOT / "ui/theme/styles.py").read_text(encoding="utf-8")

    for style_name in (
        "HeaderBrand.TFrame",
        "HeaderUtility.TFrame",
        "Ribbon.TFrame",
        "CommandGroup.TFrame",
        "CommandGroupTitle.TLabel",
        "SidebarPanel.TFrame",
        "SidebarActions.TFrame",
        "SidebarSearchLabel.TLabel",
        "ActiveProject.TFrame",
        "ActiveProjectTitle.TLabel",
        "ActiveProjectName.TLabel",
    ):
        assert style_name in source


def test_theme_uses_navy_structure_and_native_input_state_treatment() -> None:
    """The final shell refinement avoids default ttk chrome without new widgets."""
    source = (ROOT / "ui/theme/styles.py").read_text(encoding="utf-8")

    assert 'style.configure("Header.TFrame", background=colors.HEADER_SURFACE)' in source
    assert 'style.configure("Ribbon.TFrame", background=colors.HEADER_SURFACE)' in source
    assert "foreground=colors.GOLD" in source
    assert 'style.configure("Status.TFrame", background=colors.NAVY)' in source
    assert 'style.configure("YSH.TNotebook.Tab", background=colors.NAVY' in source
    assert 'style.map("TEntry", bordercolor=[("invalid", colors.ERROR), ("focus", colors.PRIMARY)' in source
    assert 'fieldbackground=[("readonly", colors.SURFACE_ALT)' in source


def test_calculation_pages_share_neutral_surfaces_and_module_result_accents() -> None:
    """Cross-page polish keeps cards calm while primary metrics retain identity."""
    source = (ROOT / "ui/theme/styles.py").read_text(encoding="utf-8")

    for style_name in (
        "InputCard.TLabelframe",
        "CalculationCard.TLabelframe",
        "ResultCard.TLabelframe",
        "TransferResultMetric",
        "TransferSecondaryMetric",
        "DischargeResultMetric",
        "DischargeLossMetric",
        "SuctionResultMetric",
        "SuctionLossMetric",
        "Transfer.Treeview",
        "Discharge.Treeview",
        "Suction.Treeview",
        "EngineeringDetails.TFrame",
    ):
        assert style_name in source
    assert "colors.CARD_SURFACE, colors.BORDER, colors.TEXT_SECONDARY" in source
    for style_name in (
        "PrimaryCalculate.TButton",
        "Transfer.Primary.TButton",
        "Discharge.Primary.TButton",
        "Suction.Primary.TButton",
    ):
        assert style_name in source


def test_result_metric_preserves_units_and_quiets_unavailable_placeholders() -> None:
    """Shared metrics keep engineering quantities coupled without false success color."""
    source = (ROOT / "ui/widgets/cards.py").read_text(encoding="utf-8")

    assert "self._unit_label.grid(row=1, column=2" in source
    assert 'style=f"{normal_style_prefix}Accent.TFrame"' in source
    assert 'self._value_variable.trace_add("write", self._refresh_value_style)' in source
    assert 'style_prefix = "UnavailableResultMetric"' in source


def test_main_window_retains_project_commands_and_list_bindings() -> None:
    """Visual changes do not replace verified project-management workflows."""
    source = (ROOT / "ui/main_window.py").read_text(encoding="utf-8")
    for callback in (
        "self._open_new_project", "self._open_project", "self._save_project",
        "self._delete_project", "self._refresh_projects",
    ):
        assert callback in source
    assert "on_open=self._open_selected_project" in source and "on_delete=self._delete_project" in source
    assert "tags=(ACTIVE_TAG,)" in source
    cards = (ROOT / "ui/widgets/project_card_list.py").read_text(encoding="utf-8")
    for event in ("<Double-Button-1>", "<Return>", "<Delete>"):
        assert event in cards
    assert 'ACTIVE_TAG = "active_project"' in cards
    assert '"menu.file.save_project_as"' in source
    assert '"menu.file.close_project"' in source


def test_ui_phase_one_does_not_introduce_ttkbootstrap_or_engineering_logic() -> None:
    """The design phase remains a safe native-ttk presentation change."""
    source = (ROOT / "ui/theme/styles.py").read_text(encoding="utf-8")
    manifests = "\n".join(
        (ROOT.parent / "pyproject.toml").read_text(encoding="utf-8")
        for _ in [None]
    )
    assert "ttkbootstrap" not in source.casefold()
    assert "ttkbootstrap" not in manifests.casefold()


def test_pipe_button_prototype_has_complete_native_ttk_states() -> None:
    """Pipe-only modern buttons retain an accessible state-map contract."""
    source = (ROOT / "ui/theme/styles.py").read_text(encoding="utf-8")

    assert '"PipePrimary.TButton"' in source
    assert '"PipeNeutral.TButton"' in source
    for state in ('("disabled",', '("pressed",', '("active",'):
        assert state in source
    assert "focusthickness=1" in source
    assert "padding=(16, 8)" in source


def test_pipe_image_button_prototype_keeps_live_text_and_four_surface_states() -> None:
    """Rounded Pipe surfaces are image-backed without rasterizing translations."""
    widget_source = (ROOT / "ui/widgets/rounded_button.py").read_text(encoding="utf-8")
    page_source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")

    assert "class RoundedImageButton(ttk.Button)" in widget_source
    assert "compound=\"center\"" in widget_source
    assert "transparency_set" in widget_source
    for state in ("normal", "hover", "pressed", "disabled"):
        assert state in widget_source
    helper_source = (ROOT / "ui/widgets/calculation_presentation.py").read_text(encoding="utf-8")
    assert "RoundedImageButton(" in helper_source
    assert "calculation_button(" in page_source
    assert "_PIPE_BUTTON_PALETTE" in page_source
    assert "_PIPE_NEUTRAL_BUTTON_PALETTE" in page_source
    assert "_PIPE_FORMULA_BUTTON_PALETTE" in page_source
    assert "Çapı Hesapla" not in widget_source
    assert "Calculate Diameter" not in widget_source


def test_pipe_button_uses_isolated_teal_pilot_palette() -> None:
    """The primary Pipe action follows the D243 command hierarchy."""
    page_source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")
    widget_source = (ROOT / "ui/widgets/rounded_button.py").read_text(encoding="utf-8")

    assert 'normal=(pilot.PIPE_DARK, pilot.PIPE_ACCENT)' in page_source
    assert 'pressed=(colors.NAVY, pilot.PIPE_DARK)' in page_source
    assert "surface_rows(" in widget_source  # fill/border/outside per row: tests/test_rounded_geometry.py proves the pixels
    assert "radius=7" in page_source
    assert "horizontal_padding=16" in page_source
    assert "vertical_padding=7" in page_source


def test_pipe_hybrid_naval_button_pilot_preserves_three_action_levels() -> None:
    """Pipe alone uses solid-primary, neutral-secondary, and soft-formula controls."""
    page_source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")
    colors_source = (ROOT / "ui/theme/colors.py").read_text(encoding="utf-8")

    assert 'PIPE_ACTION_HOVER = "#163957"' in colors_source
    assert 'PIPE_ACTION_PRESSED = "#091B2D"' in colors_source
    assert 'normal=(colors.CARD_SURFACE, colors.STRONG_BORDER)' in page_source
    assert 'normal=(colors.FORMULA_SOFT, colors.FORMULA)' in page_source
    assert "focus_border=colors.FORMULA" in page_source
    assert "horizontal_padding=15" in page_source
    assert "vertical_padding=7" in page_source


def test_pipe_formula_toggle_uses_only_the_optional_tertiary_factory() -> None:
    """Only Pipe receives the outlined Formula toggle; other pages keep defaults."""
    pipe_source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")
    formula_source = (ROOT / "ui/widgets/formula_view.py").read_text(encoding="utf-8")

    assert "self._create_formula_toggle" in pipe_source
    assert 'style="PipeRoundedFormula.TButton"' in pipe_source
    assert "toggle_button_factory" in formula_source
    assert 'style="Secondary.TButton"' in formula_source


def test_pipe_primary_uses_compact_padding_and_readable_navy_action_text() -> None:
    """The navy primary action keeps light text and controlled dimensions."""
    styles_source = (ROOT / "ui/theme/styles.py").read_text(encoding="utf-8")
    page_source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")
    widget_source = (ROOT / "ui/widgets/rounded_button.py").read_text(encoding="utf-8")

    assert 'foreground=colors.ON_ACCENT' in styles_source.split(
        '"PipeRoundedPrimary.TButton"', 1
    )[1].split('"PipeRoundedNeutral.TButton"', 1)[0]
    assert "radius=7" in page_source
    assert "horizontal_padding=16" in page_source
    assert "horizontal_padding=15" in page_source
    assert "vertical_padding=7" in page_source
    assert "def _content_surface_dimensions" in widget_source
    assert "def _surface_dimensions_from_content" in widget_source
    assert "max(20, content_height + (vertical_padding * 2))" in widget_source
    assert "height = max(self.winfo_height(), self.winfo_reqheight(), 36)" not in widget_source


def test_d243_gold_token_replaces_legacy_purple_formula_and_suction_chrome() -> None:
    """The shared D243 language avoids incompatible purple active controls."""
    colors_source = (ROOT / "ui/theme/colors.py").read_text(encoding="utf-8")
    styles_source = (ROOT / "ui/theme/styles.py").read_text(encoding="utf-8")

    assert 'PIPE = GOLD' in colors_source
    assert 'FORMULA = GOLD_DARK' in colors_source
    assert 'SUCTION = "#35698F"' in colors_source
    assert "TRANSFER = GOLD" in colors_source
    assert "DISCHARGE = NAVY" in colors_source
    for action_style in ("RoundedAdd.TButton", "RoundedEdit.TButton", "RoundedDelete.TButton"):
        assert action_style in styles_source


def test_module_rollout_uses_distinct_outlined_palettes_and_semantic_actions() -> None:
    """Module actions reuse rounded surfaces without changing shell controls."""
    rounded_source = (ROOT / "ui/widgets/rounded_button.py").read_text(encoding="utf-8")
    transfer = (ROOT / "ui/pages/transfer_pump_page.py").read_text(encoding="utf-8")
    discharge = (ROOT / "ui/pages/discharge_head_loss_page.py").read_text(encoding="utf-8")
    suction = (ROOT / "ui/pages/suction_npsh_page.py").read_text(encoding="utf-8")

    for palette in ("TRANSFER_PRIMARY_PALETTE", "DISCHARGE_PRIMARY_PALETTE", "SUCTION_PRIMARY_PALETTE"):
        assert palette in rounded_source
    for source, style in ((transfer, "TransferRoundedPrimary.TButton"), (discharge, "DischargeRoundedPrimary.TButton"), (suction, "SuctionRoundedPrimary.TButton")):
        assert style in source
        assert "RoundedFormula.TButton" in source
    for style in ("RoundedAdd.TButton", "RoundedEdit.TButton", "RoundedDelete.TButton", "RoundedNeutral.TButton"):
        assert style in transfer or style in discharge or style in suction


def test_suction_identity_uses_master_accent_and_formula_uses_gold() -> None:
    """Shared visual semantics no longer introduce purple controls."""
    rounded_source = (ROOT / "ui/widgets/rounded_button.py").read_text(encoding="utf-8")
    colors_source = (ROOT / "ui/theme/colors.py").read_text(encoding="utf-8")

    assert 'SUCTION = "#35698F"' in colors_source
    assert 'FORMULA = GOLD_DARK' in colors_source
    suction_palette = rounded_source.split("SUCTION_PRIMARY_PALETTE", 1)[1].split("ADD_BUTTON_PALETTE", 1)[0]
    assert "_module_palette('suction_npsh')" in suction_palette
    assert '"#2600FF"' not in suction_palette


def test_pipe_button_prototype_is_not_a_global_button_migration() -> None:
    """Only Pipe’s established actions receive the prototype styles."""
    source = (ROOT / "ui/pages/pipe_design_page.py").read_text(encoding="utf-8")

    assert 'style="PipeRoundedPrimary.TButton"' in source
    assert 'style="PipeRoundedNeutral.TButton"' in source
    assert "command=self._calculate_diameter" in source
    assert "command=self._calculate_wall" in source
    assert "command=self._clear_user_state" in source


def test_table_89_dialog_only_uses_styles_the_theme_defines() -> None:
    """Every Table89 style name the window builds (including the prefix + Muted combinations) is configured by the theme."""
    import re

    theme = (ROOT / "ui/theme/table_89.py").read_text(encoding="utf-8")
    dialog = (ROOT / "ui/dialogs/turk_loydu_table_8_9_dialog.py").read_text(encoding="utf-8")
    defined = set(re.findall(r'"(Table89[A-Za-z]*\.T(?:Label|Frame))"', theme))
    used = set(re.findall(r'"(Table89[A-Za-z]*\.T(?:Label|Frame))"', dialog))
    used |= {f"{prefix}{muted}.TLabel" for prefix in ("Table89RowCell", "Table89Cell") for muted in ("", "Muted")}
    assert used <= defined, sorted(used - defined)
    assert defined <= used, sorted(defined - used)
