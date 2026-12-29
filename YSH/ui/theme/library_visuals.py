"""Library-only master visual roles; no query, ownership or engineering policy."""
from tkinter import ttk
from ui.theme import colors, typography
from ui.theme.pipe_pilot import PIPE_INPUT_BORDER, PIPE_WORKSPACE
from ui.theme.spacing import XS, SM, MD

LIBRARY_ACCENT = colors.SEA_DARK
LIBRARY_SOFT = colors.GOLD_SOFT
PANE_WEIGHTS = (1, 6, 2)
NAVIGATION_WIDTH = (196, 250)
DETAIL_WIDTH = (320, 400)


def pane_positions(width: int, navigation_need: int = 0) -> tuple[int, int]:
    """Sash positions: navigation and details stay readable, the list gets every pixel that is left over.

    ``navigation_need`` is the width of the longest category name; a window with room for it shows it uncut."""
    left = min(NAVIGATION_WIDTH[1], max(NAVIGATION_WIDTH[0], round(width * 0.19)))
    left = max(left, min(navigation_need, round(width * 0.25)))
    detail = min(DETAIL_WIDTH[1], max(DETAIL_WIDTH[0], round(width * 0.27)))
    second = max(left + 320, width - detail)
    return left, min(second, width - 300)


def verification_role(status: object) -> str:
    """Present only an explicit verification status; absent status stays neutral."""
    return {'VERIFIED':'Verified', 'PARTIALLY_VERIFIED':'Warning', 'USER_SUPPLIED':'Info',
            'UNVERIFIED':'Warning', 'DEPRECATED':'Error'}.get(getattr(status,'value',status),'Muted')


def fire_source_role(status: object) -> str:
    """Style explicit Fire evidence without inferring or promoting verification."""
    return {'SOURCE_VERIFIED':'Verified', 'DERIVED_FROM_VERIFIED_RULE':'Verified',
            'SOURCE_VERIFIED_CONTEXT_DEPENDENT':'Info', 'WORKBOOK_REFERENCE_ONLY':'Info',
            'USER_PROJECT_ASSUMPTION':'Info', 'SOURCE_CONFLICT':'Warning',
            'SOURCE_IDENTIFIED_BUT_NOT_ACCESSIBLE':'Warning'}.get(getattr(status,'value',status),'Muted')


def configure_library_visuals(style: ttk.Style) -> None:
    """Register on explicit Library open, without restyling global defaults."""
    style.configure('Library.Workspace.TFrame',background=PIPE_WORKSPACE)
    style.configure('Library.Card.TFrame',background=colors.WHITE,padding=SM,
                    borderwidth=1,relief='solid',bordercolor=PIPE_INPUT_BORDER)
    style.configure('Library.Body.TFrame',background=colors.WHITE)
    style.configure('Library.Header.TFrame',background=colors.NAVY,padding=(MD,MD))
    style.configure('Library.Title.TLabel',background=colors.NAVY,foreground=colors.GOLD,font=typography.PAGE_TITLE)
    style.configure('Library.Subtitle.TLabel',background=colors.NAVY,foreground=colors.SHELL_CYAN_LIGHT,font=typography.MUTED)
    style.configure('Library.Heading.TLabel',background=colors.WHITE,foreground=colors.SEA_DARK,font=typography.SECTION_TITLE)
    style.configure('Library.Field.TLabel',background=colors.WHITE,foreground=colors.TEXT_SECONDARY,font=typography.MUTED)
    style.configure('Library.Value.TLabel',background=colors.WHITE,foreground=colors.TEXT_PRIMARY,font=typography.BODY)
    style.configure('Library.Section.TLabelframe',background=colors.WHITE,bordercolor=PIPE_INPUT_BORDER,
                    borderwidth=1,relief='solid',padding=SM)
    style.configure('Library.Section.TLabelframe.Label',background=colors.WHITE,foreground=LIBRARY_ACCENT,font=typography.BODY_BOLD)
    for control in ('TEntry','TCombobox'):
        style.configure('Library.'+control,padding=(SM,XS),fieldbackground=colors.WHITE,
                        foreground=colors.TEXT_PRIMARY,bordercolor=PIPE_INPUT_BORDER)
        style.map('Library.'+control,bordercolor=[('focus',LIBRARY_ACCENT)],
                  fieldbackground=[('disabled',colors.SURFACE_ALT),('readonly',colors.WHITE)],
                  foreground=[('disabled',colors.TEXT_MUTED),('readonly',colors.TEXT_PRIMARY)])
    style.configure('Library.Primary.TButton',padding=(MD,SM),background=LIBRARY_ACCENT,
                    foreground=colors.WHITE,font=typography.BODY_BOLD)
    style.map('Library.Primary.TButton',background=[('active',colors.NAVY),('disabled',colors.SURFACE_ALT)],
              foreground=[('disabled',colors.TEXT_MUTED)])
    style.configure('Library.Secondary.TButton',padding=(MD,SM),background=colors.WHITE,
                    foreground=colors.NAVY,bordercolor=PIPE_INPUT_BORDER,font=typography.BODY)
    style.map('Library.Secondary.TButton',background=[('active',LIBRARY_SOFT)],foreground=[('disabled',colors.TEXT_MUTED)])
    for role,surface,foreground in (('Verified',colors.SUCCESS_SURFACE,colors.SUCCESS),
        ('Warning',colors.WARNING_SURFACE,colors.GOLD_DARK),('Info',colors.INFO_SURFACE,colors.NAVY),
        ('Error',colors.ERROR_SURFACE,colors.CRITICAL_ENGINEERING),('Muted',colors.SURFACE_ALT,colors.TEXT_SECONDARY)):
        style.configure('Library.'+role+'.TLabel',background=surface,foreground=foreground,padding=XS,font=typography.MUTED)
    for tree,rowheight in (('Library.Data.Treeview',32),('LibraryNav.Treeview',30)):
        style.configure(tree,rowheight=rowheight,background=colors.WHITE,fieldbackground=colors.WHITE,
                        foreground=colors.TEXT_PRIMARY,font=typography.BODY,borderwidth=0)
        style.map(tree,background=[('selected',LIBRARY_SOFT)],foreground=[('selected',colors.NAVY)])
    style.configure('Library.Data.Treeview.Heading',background=colors.NAVY,
                    foreground=colors.WHITE,font=typography.BODY_BOLD,padding=(SM,SM))
    style.map('Library.Data.Treeview.Heading',background=[('active',colors.SEA_DARK)])
