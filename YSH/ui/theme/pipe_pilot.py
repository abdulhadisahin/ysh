"""Isolated Pipe visual-pilot tokens on the existing ttk theme; no engineering meaning."""
from __future__ import annotations

from types import MappingProxyType
from tkinter import ttk

from ui.theme import colors, typography
from ui.theme.spacing import XS, SM, MD

# One shared module identity (sea blue); modules are told apart by tab and page title, never by colour.
MODULE_ACCENTS = MappingProxyType({
    'pipe_design': '#1E7FE0', 'transfer_pump': '#1E7FE0',
    'discharge_head_loss': '#1E7FE0', 'suction_npsh': '#1E7FE0',
})
PIPE_ACCENT = MODULE_ACCENTS['pipe_design']
PIPE_DARK = '#1766C4'
PIPE_SOFT = '#FFF8DC'
PIPE_BORDER = '#F0D77A'
PIPE_WORKSPACE = '#F1F7FA'
PIPE_INPUT_BORDER = '#D6E3EA'
PIPE_LIGHT_BLUE = '#EFF6FF'
PIPE_HOVER = '#1A6FCB'


def configure_key_metric(style: ttk.Style, name: str, surface: str = colors.KEY_RESULT_SURFACE,
                         border: str = colors.KEY_RESULT_BORDER, text: str = colors.NAVY) -> None:
    """A main result: a strong box with one large number (yellow like the workbook's result cells; red for a bad value)."""
    style.configure(name+'.TFrame', background=surface, bordercolor=border, lightcolor=surface, darkcolor=surface,
                    borderwidth=1, relief='solid')
    style.configure(name+'Accent.TFrame', background=text, width=5)
    style.configure(name+'Label.TLabel', background=surface, foreground=text, font=typography.METRIC_LABEL)
    style.configure(name+'Value.TLabel', background=surface, foreground=text, font=typography.KEY_RESULT)
    style.configure(name+'Unit.TLabel', background=surface, foreground=text, font=typography.KEY_RESULT_UNIT)


def configure_pipe_pilot(style: ttk.Style) -> None:
    """Register only Pipe-prefixed surfaces, controls and actions in the shared theme."""
    style.configure('PipePage.TFrame', background=PIPE_WORKSPACE)
    style.configure('PipePageHeader.TFrame', background=PIPE_WORKSPACE)
    style.configure('PipePageTitle.TLabel', background=PIPE_WORKSPACE, foreground=colors.NAVY,
                    font=typography.PAGE_TITLE)
    style.configure('PipePageDescription.TLabel', background=PIPE_WORKSPACE,
                    foreground=colors.TEXT_SECONDARY, font=typography.MUTED)
    style.configure('PipeInputCard.TFrame', background=colors.WHITE, bordercolor=PIPE_INPUT_BORDER,
                    borderwidth=1, relief='solid')
    style.configure('PipeInputCardTitle.TLabel', background=colors.WHITE,
                    foreground=colors.NAVY, font=typography.SECTION_TITLE)
    style.configure('PipeInputCardContent.TFrame', background=colors.WHITE)
    style.configure('PipeGroup.TFrame', background=colors.WHITE, borderwidth=0, relief='flat')
    style.configure('PipeSection.TFrame', background=colors.WHITE, bordercolor=PIPE_INPUT_BORDER,
                    borderwidth=1, relief='solid', padding=(MD, SM))
    style.configure('PipeGroupTitle.TLabel', background=colors.WHITE, foreground=PIPE_DARK,
                    font=typography.BODY_BOLD)
    style.configure('PipeField.TLabel', background=colors.WHITE, foreground=colors.TEXT_PRIMARY,
                    font=typography.BODY)
    style.configure('PipeInputValue.TLabel', background=colors.WHITE, foreground=colors.NAVY,
                    font=typography.RESULT_TECHNICAL)
    style.configure('PipeUnit.TLabel', background=colors.WHITE, foreground=colors.TEXT_MUTED,
                    font=typography.MUTED)
    style.configure('PipeInfo.TLabel', background=PIPE_LIGHT_BLUE, foreground=colors.INFO,
                    font=typography.MUTED, padding=XS)
    style.configure('PipeSourceWarning.TLabel', background=colors.WARNING_SURFACE,
                    foreground=colors.GOLD_DARK, font=typography.MUTED, padding=XS)
    style.configure('PipeError.TLabel', background=colors.ERROR_SURFACE, foreground=colors.ERROR,
                    font=typography.MUTED, padding=XS)
    style.configure('PipeChoice.TRadiobutton', background=colors.WHITE, foreground=colors.TEXT_PRIMARY,
                    font=typography.BODY)
    style.map('PipeChoice.TRadiobutton', background=[('active', PIPE_LIGHT_BLUE)],
              foreground=[('disabled', colors.TEXT_MUTED)])
    style.configure('PipeStage.TLabel', background=PIPE_WORKSPACE, foreground=PIPE_DARK,
                    font=typography.SUBSECTION_TITLE)
    style.configure('PipeResultCard.TFrame', background=PIPE_SOFT, bordercolor=PIPE_BORDER,
                    borderwidth=1, relief='solid')
    style.configure('PipeResultAccent.TFrame', background=PIPE_ACCENT, width=4)
    style.configure('PipeResultCardTitle.TLabel', background=PIPE_SOFT, foreground=PIPE_DARK,
                    font=typography.SECTION_TITLE)
    style.configure('PipeResultCardContent.TFrame', background=PIPE_SOFT)
    style.configure('PipeMetricLabel.TLabel', background=PIPE_SOFT, foreground=colors.TEXT_SECONDARY,
                    font=typography.METRIC_LABEL)
    configure_key_metric(style, 'PipeResultMetric')
    style.configure('PipeSupportingValue.TLabel', background=PIPE_SOFT, foreground=colors.NAVY,
                    font=typography.RESULT_TECHNICAL)
    style.configure('PipeSecondaryMetric.TLabel', background=PIPE_SOFT, foreground=PIPE_DARK,
                    font=typography.RESULT_SECONDARY)
    style.configure('Pipe.TEntry', padding=(SM, XS), fieldbackground=colors.WHITE,
                    foreground=colors.TEXT_PRIMARY, bordercolor=PIPE_INPUT_BORDER)
    style.map('Pipe.TEntry', bordercolor=[('invalid', colors.ERROR), ('focus', PIPE_ACCENT), ('disabled', colors.DIVIDER)],
              fieldbackground=[('invalid', colors.ERROR_SURFACE)])
    style.configure('Pipe.TCombobox', padding=(SM, XS), fieldbackground=colors.WHITE,
                    foreground=colors.TEXT_PRIMARY, bordercolor=PIPE_INPUT_BORDER)
    style.map('Pipe.TCombobox', fieldbackground=[('readonly', colors.WHITE), ('disabled', colors.SURFACE_ALT)],
              foreground=[('readonly', colors.TEXT_PRIMARY), ('disabled', colors.TEXT_MUTED)],
              bordercolor=[('focus', PIPE_ACCENT)])
    style.configure('PipeSecondary.TButton', padding=(MD, SM), background=colors.WHITE,
                    bordercolor=PIPE_INPUT_BORDER, foreground=colors.NAVY, font=typography.BODY)
    style.map('PipeSecondary.TButton', background=[('active', PIPE_SOFT)],
              foreground=[('disabled', colors.TEXT_MUTED)])
