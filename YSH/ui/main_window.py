"""Main Tkinter window for YSH."""

from __future__ import annotations

import logging
import math
import tkinter as tk
from dataclasses import replace
from collections.abc import Callable
from pathlib import Path
from tkinter import messagebox, ttk
from uuid import UUID
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engineering.pipe_design.v2_models import PipeSelection

from core.constants import (
    WINDOW_HEIGHT,
    WINDOW_MINIMUM_HEIGHT,
    WINDOW_MINIMUM_WIDTH,
    WINDOW_WIDTH,
)
from core.project import Project
from services.project_service import (
    ProjectConflictError,
    ProjectService,
    ProjectValidationError,
)
from services.material_service import MaterialService
from services.pipe_size_service import PipeSizeService
from services.engineering_constant_service import EngineeringConstantService
from services.corrosion_allowance_circuit_service import CorrosionAllowanceCircuitService
from services.pipe_design_service import PipeDesignService
from services.transfer_pump_service import TransferPumpService
from services.discharge_head_loss_service import DischargeHeadLossService
from services.suction_npsh_service import SuctionNPSHService
from services.project_persistence_service import ProjectPersistenceService
from engineering.validation import ValidationError, ValidationIssue
from i18n.validation import render_validation_issue
from ui.dialogs.material_library_dialog import MaterialLibraryDialog
from ui.dialogs.pipe_size_library_dialog import PipeSizeLibraryDialog
from ui.dialogs.constants_library_dialog import ConstantsLibraryDialog
from ui.dialogs.corrosion_allowance_circuit_library_dialog import CorrosionAllowanceCircuitLibraryDialog
from ui.pages.pipe_design_page import PipeDesignPage
from ui.pages.transfer_pump_page import TransferPumpPage
from ui.pages.discharge_head_loss_page import DischargeHeadLossPage
from ui.pages.suction_npsh_page import SuctionNPSHPage
from ui.dialogs.new_project_dialog import NewProjectDialog
from ui.dialogs.open_project_dialog import OpenProjectDialog
from ui.dialogs.save_project_as_dialog import SaveProjectAsDialog
from ui.widgets.project_summary import ProjectSummary
from ui.widgets.identity_stripe import IdentityStripe
from ui.widgets.status_bar import StatusBar
from ui.widgets.scrollable_frame import ScrollableFrame
from ui.widgets.scrollable_page_host import ScrollablePageHost
from ui.widgets.system_context_panel import SystemContextPanel
from ui.workspace_navigation import WorkspaceNavigation, FAMILIES, MODULES
from core.project_family import FAMILY_KEYS
from engineering.system_context import SystemContext
from services.system_context_service import SystemContextService
from ui.widgets.project_card_list import ACTIVE_TAG, ProjectCardList, modified_text
from ui.widgets.engineering_components import EmptyState
from ui.assets import d243_main_logo_path, ysh_ship_bottom_left_path, ysh_ship_top_right_path
from ui.widgets.asset_loader import AssetImageLoader
from ui.widgets.rounded_button import (
    ADD_BUTTON_PALETTE,
    DELETE_BUTTON_PALETTE,
    EDIT_BUTTON_PALETTE,
    HEADER_COMMAND_PALETTE,
    NEUTRAL_BUTTON_PALETTE,
    RoundedButtonPalette,
    create_rounded_button,
)
from ui.theme import apply_theme, colors
from ui.theme.spacing import LG, MD, SM, XL
from i18n.manager import LocalizationManager
from i18n.translator import Translator
from i18n.catalog_text import catalog_text
from YSH.product import PRODUCT_FULL_NAME, PRODUCT_SHORT_NAME, PRODUCT_VERSION

LOGGER = logging.getLogger(__name__)

SIDEBAR_LOGO_TARGET_SIZE = 213
SIDEBAR_WIDTH = 266
TOOLBAR_ICON_SIZE = 86  # plate ≈ 67 px wide: 10 % larger than the former 79/91 px icons
TOOLBAR_SQUARE_SIZE = 90
TOOLBAR_ICON_NAMES = {
    "new": "toolbar_new",
    "open": "toolbar_open",
    "save": "toolbar_save",
    "save_as": "toolbar_save_as",
    "delete": "toolbar_delete",
    "library_materials": "toolbar_materials",
    "library_fluids": "toolbar_fluids",
    "library_engineering_constants": "toolbar_constants",
    "library_standards": "toolbar_standards",
}

FILE_MENU_INDEX = {
    "new": 0,
    "open": 1,
    "save": 2,
    "save_as": 3,
    "close": 4,
    "delete": 5,
    "example": 6,
    "exit": 8,
}
MENU_CASCADE_INDEX = {"file": 0, "library": 1, "project": 2, "help": 3}
# Stages that make up the combined Word report, in tab order, and the tab title key of each module.
COMBINED_WORD_STAGES = (("pipe_design", "diameter"), ("pipe_design", "wall"),
                        ("transfer_pump", "design"), ("transfer_pump", "empirical"),
                        ("discharge_head_loss", "hydraulics"),
                        ("suction_npsh", "hydraulics"), ("suction_npsh", "enpy"))
TAB_DONE_MARK = "\u25cf "  # filled/hollow circles come from one font family, so both marks look alike
TAB_OPEN_MARK = "\u25cb "
COMBINED_WORD_TABS = {"pipe_design": "page.pipe.tab", "transfer_pump": "page.transfer.tab",
                      "discharge_head_loss": "page.discharge.tab", "suction_npsh": "page.suction.tab"}

class MainWindow:
    """Creates and runs the primary YSH desktop window."""

    def __init__(
        self,
        root: tk.Tk,
        project_service: ProjectService,
        on_close: Callable[[], None],
        material_service: MaterialService | None = None,
        pipe_size_service: PipeSizeService | None = None,
        engineering_constant_service: EngineeringConstantService | None = None,
        corrosion_allowance_circuit_service: CorrosionAllowanceCircuitService | None = None,
        pipe_design_service: PipeDesignService | None = None,
        transfer_pump_service: TransferPumpService | None = None,
        discharge_head_loss_service: DischargeHeadLossService | None = None,
        suction_npsh_service: SuctionNPSHService | None = None,
        project_persistence_service: ProjectPersistenceService | None = None,
        localization: LocalizationManager | None = None,
    ) -> None:
        """Create the window and configure its layout and close lifecycle."""
        self._on_close = on_close
        self._project_service = project_service
        self._material_service = material_service
        self._pipe_size_service = pipe_size_service
        self._engineering_constant_service = engineering_constant_service
        self._corrosion_allowance_circuit_service = corrosion_allowance_circuit_service
        self._pipe_design_service = pipe_design_service
        self._transfer_pump_service = transfer_pump_service
        self._discharge_head_loss_service = discharge_head_loss_service
        self._suction_npsh_service = suction_npsh_service
        self._project_persistence_service = project_persistence_service
        self._localization = localization
        from engineering.system_context import SystemContext
        from services.system_context_service import SystemContextService
        self._system_context = SystemContext()
        self._system_context_service = SystemContextService()
        from engineering.assumptions import DEFAULT_ASSUMPTIONS
        self._assumptions = DEFAULT_ASSUMPTIONS
        self._localizable_components: list[object] = []
        self._translate = (
            localization.translate if localization is not None else Translator().translate
        )
        self._active_project: Project | None = None
        self._root = root
        self._root.title(self._window_title())
        self._root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self._root.minsize(WINDOW_MINIMUM_WIDTH, WINDOW_MINIMUM_HEIGHT)
        self._root.protocol("WM_DELETE_WINDOW", self._close)
        self._root.iconname(PRODUCT_SHORT_NAME)
        apply_theme(self._root)
        self._create_layout()
        self._refresh_projects()
        if self._localization is not None:
            self._localization.register(self._refresh_all_localized_ui)

    def _text(self, key: str, **values: object) -> str:
        """Return a translated UI string, including in isolated UI tests."""
        translator = getattr(self, "_translate", Translator().translate)
        return translator(key, **values)

    def _window_title(self) -> str:
        """Return the localized product title with an optional active project."""
        title = PRODUCT_FULL_NAME
        active_project = getattr(self, "_active_project", None)
        if active_project is not None:
            return f"{title} — {active_project.display_name}"
        return title

    def _refresh_window_title(self) -> None:
        """Apply the current localized product identity to the native window."""
        self._root.title(self._window_title())

    def _create_layout(self) -> None:
        self._root.columnconfigure(0, weight=0, minsize=SIDEBAR_WIDTH)
        self._root.columnconfigure(1, weight=1)
        self._root.rowconfigure(1, weight=1)
        self._create_menu_bar()

        header = ttk.Frame(self._root, style="Header.TFrame", padding=(MD, SM // 2, MD, SM // 2))
        header.grid(row=0, column=1, sticky="ew")
        self._shell_header = header
        header.columnconfigure(0, weight=1)
        IdentityStripe.attach(header, background=colors.HEADER_SURFACE)
        # Branding belongs to the Project panel; no oversized header lockup.
        if self._localization is not None:
            self._language_value = tk.StringVar(value=self._language_display_name())

        toolbar = ttk.Frame(header, style="Ribbon.TFrame")
        toolbar.grid(row=0, column=0, sticky="ew")
        self._ribbon_project = self._create_ribbon_group(toolbar, "ribbon.project")
        self._toolbar_new = self._create_header_button(self._ribbon_project, self._translate("action.new"), self._open_new_project, style="RoundedAdd.TButton", palette=ADD_BUTTON_PALETTE, icon_name="new")
        self._toolbar_new.pack(side="left")
        self._toolbar_open = self._create_header_button(self._ribbon_project, self._translate("action.open"), self._open_project, style="RoundedEdit.TButton", palette=EDIT_BUTTON_PALETTE, icon_name="open")
        self._toolbar_open.pack(side="left", padx=(SM, 0))
        self._toolbar_save = self._create_header_button(self._ribbon_project, self._translate("action.save"), self._save_project, style="RoundedAdd.TButton", palette=ADD_BUTTON_PALETTE, icon_name="save")
        self._toolbar_save.pack(side="left", padx=(SM, 0))
        self._toolbar_save_as = self._create_header_button(self._ribbon_project, self._translate("action.save_as"), self._save_project_as, style="RoundedNeutral.TButton", palette=NEUTRAL_BUTTON_PALETTE, icon_name="save_as")
        self._toolbar_save_as.pack(side="left", padx=(SM, 0))
        # Delete acts on the project selected in the list, not on the open one, so it stands apart.
        self._ribbon_divider = ttk.Frame(self._ribbon_project, style="RibbonDivider.TFrame", width=2)
        self._ribbon_divider.pack(side="left", fill="y", padx=LG, pady=SM)
        self._toolbar_delete = self._create_header_button(self._ribbon_project, self._translate("action.delete"), self._delete_project, style="RoundedDelete.TButton", palette=DELETE_BUTTON_PALETTE, icon_name="delete")
        self._toolbar_delete.pack(side="left")
        self._ribbon_library = self._create_ribbon_group(toolbar, "ribbon.data_library")
        self._toolbar_materials = self._create_header_button(self._ribbon_library, self._translate("menu.library.materials"), self._open_material_library, style="RoundedNeutral.TButton", palette=NEUTRAL_BUTTON_PALETTE, icon_name="library_materials")
        self._toolbar_materials.pack(side="left")
        self._toolbar_fluids = self._create_header_button(self._ribbon_library, self._translate("library2.category.fluids"), self._open_fluid_library, style="RoundedNeutral.TButton", palette=NEUTRAL_BUTTON_PALETTE, icon_name="library_fluids")
        self._toolbar_fluids.pack(side="left", padx=(SM, 0))
        self._toolbar_constants = self._create_header_button(self._ribbon_library, self._translate("menu.library.engineering_constants"), self._open_constants_library, style="RoundedNeutral.TButton", palette=NEUTRAL_BUTTON_PALETTE, icon_name="library_engineering_constants")
        self._toolbar_constants.pack(side="left", padx=(SM, 0))
        self._toolbar_standards = self._create_header_button(self._ribbon_library, self._translate("library2.category.pipe_standards"), self._open_pipe_size_library, style="RoundedNeutral.TButton", palette=NEUTRAL_BUTTON_PALETTE, icon_name="library_standards")
        self._toolbar_standards.pack(side="left", padx=(SM, 0))

        self._command_strip = toolbar
        self._header_group_layout = None
        header.bind('<Configure>', self._reflow_shell_header, add='+')
        self._header_ship_label=None;self._header_ship_pending=None
        if isinstance(self._root,tk.Misc):
            ttk.Style(self._root).configure('HeaderShip.TLabel',background=colors.HEADER_SURFACE,padding=0,borderwidth=0)
            self._header_ship_label=self._add_decorative_image(header,ysh_ship_top_right_path(),style='HeaderShip.TLabel',maximum_width=280,maximum_height=76)
            if self._header_ship_label is not None:self._header_ship_label.configure(takefocus=False)
            header.bind('<Configure>',self._update_header_artwork_visibility,add='+')

        workspace = ttk.Frame(self._root, style="Main.TFrame", padding=MD)
        workspace.grid(row=1, column=1, sticky="nsew")
        workspace.columnconfigure(0, weight=1)
        workspace.rowconfigure(0, weight=1)

        navigation = ttk.Frame(
            self._root,
            style="SidebarPanel.TFrame",
            padding=MD,
            width=SIDEBAR_WIDTH,
        )
        navigation.grid(row=0, column=0, rowspan=3, sticky="nsew")
        navigation.grid_propagate(False)
        self._sidebar = navigation
        navigation.columnconfigure(0, weight=1)
        navigation.rowconfigure(3, weight=1, minsize=120)
        self._sidebar_brand = ttk.Frame(navigation, style="Sidebar.TFrame")
        self._sidebar_brand.grid(row=0, column=0, sticky="ew")
        self._sidebar_brand.columnconfigure(0, weight=1)
        self._sidebar_logo_source_image: tk.PhotoImage | None = None
        self._sidebar_logo_image: tk.PhotoImage | None = None
        self._add_sidebar_logo(self._sidebar_brand)
        self._sidebar_title = ttk.Label(self._sidebar_brand, text=self._translate("project.projects"), style="SidebarTitle.TLabel")
        self._sidebar_title.grid(row=1, column=0, sticky="w", pady=(0, MD))
        self._project_search_label = ttk.Label(
            navigation,
            style="SidebarSearchLabel.TLabel",
        )
        self._project_search_label.grid(row=1, column=0, sticky="w")
        self._project_search = tk.StringVar()
        self._project_search.trace_add("write", lambda *_args: self._refresh_projects())
        self._project_search_entry = ttk.Entry(navigation, textvariable=self._project_search)
        self._project_search_entry.grid(row=2, column=0, sticky="ew", pady=(SM // 2, MD))

        content = ttk.Frame(workspace, style="Workspace.TFrame")
        content.grid(row=0, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(1, weight=1)
        self._project_status_strip = ttk.Frame(content, style='Workspace.TFrame')
        self._project_status_strip.grid(row=0, column=0, sticky='ew')
        self._project_status_strip.columnconfigure(0, weight=1)
        self._project_family_indicator = ttk.Label(self._project_status_strip, style='Info.TLabel', wraplength=450)
        self._project_family_indicator.grid(row=0, column=0, sticky='w', padx=SM, pady=(0, SM))
        self._project_family_indicator.grid_remove()

        # The list is its own container: one name for showing/hiding it, one for the calls that fill and select it.
        self._project_tree_container = self._projects_tree = ProjectCardList(
            navigation, on_open=self._open_selected_project, on_delete=self._delete_project,
        )
        self._project_tree_container.grid(row=3, column=0, sticky="nsew")
        self._project_empty_state = None
        # Headless test fixtures intentionally expose no Tk interpreter.
        if hasattr(navigation, "tk"):
            self._project_empty_state = EmptyState(
                navigation, "project", self._translate("project.empty.title"), self._translate("project.empty.body"),
                self._translate("project.empty.helper"), image_size=145, text_margin=56,
            )
            self._project_empty_state.set_action(self._translate("menu.file.open_example"), self._open_example_project)
            self._project_empty_state.grid(row=3, column=0, sticky="nsew")
            self._project_empty_state.grid_remove()
        self._navigation = WorkspaceNavigation()
        self._family = 'fuel'
        # Family belongs to project creation/persistence, not a second selector.
        self._family_parent = content
        self._workspace_row = 1
        self._page_host = ScrollablePageHost(content)
        self._page_host.grid(row=1, column=0, sticky="nsew")
        if getattr(self, "_system_context_service", None) is not None:
            self._context_panel = SystemContextPanel(
                content, self._system_context_service, self._translate,
                self._change_system_context, compact=True)
            # Preserve project context/state and services without a permanent strip.
            self._context_panel.grid(row=1, column=0, sticky="ew")
            self._context_panel.grid_remove()
            self._workspace_row = 1
            content.rowconfigure(1, weight=1)
            self.register_localizable(self._context_panel)
        self._page_host.bind('<<NotebookTabChanged>>', self._remember_module, add='+')
        self._page_host.bind('<<NotebookTabChanged>>', lambda _e: MainWindow._schedule_tab_status(self), add='+')
        self._root.bind('<<YSHShowPipeDesign>>', lambda _e: self._page_host.select_page('pipe_design'), add='+')
        self._refresh_family_selector()
        if self._pipe_design_service is not None:
            self._pipe_design_page = self._add_scrollable_page("pipe_design", self._translate("page.pipe.tab"),lambda parent:PipeDesignPage(parent,self._pipe_design_service, self._translate))
            self._pipe_design_page.set_dirty_callback(self._mark_workspace_dirty)
        if self._transfer_pump_service is not None and self._engineering_constant_service is not None:
            self._transfer_pump_page = self._add_scrollable_page("transfer_pump", self._translate("page.transfer.tab"),lambda parent:TransferPumpPage(parent,self._transfer_pump_service,self._engineering_constant_service, self._translate))
        if self._discharge_head_loss_service is not None and self._engineering_constant_service is not None:
            self._discharge_head_loss_page = self._add_scrollable_page("discharge_head_loss", self._translate("page.discharge.tab"),lambda parent:DischargeHeadLossPage(parent,self._discharge_head_loss_service,self._engineering_constant_service,self._material_service, self._translate))
        if self._suction_npsh_service is not None and self._engineering_constant_service is not None:
            self._suction_npsh_page = self._add_scrollable_page("suction_npsh", self._translate("page.suction.tab"),lambda parent:SuctionNPSHPage(parent,self._suction_npsh_service,self._material_service,self._engineering_constant_service, self._translate))

        from services.pipe_source_discovery import PipeSourceDiscovery
        self._pipe_sources = PipeSourceDiscovery()
        for page in (getattr(self, "_discharge_head_loss_page", None),
                     getattr(self, "_suction_npsh_page", None)):
            if page is not None:
                page.attach_pipe_sources(self._pipe_sources)
        if hasattr(self, "_pipe_design_page"):
            self._pipe_design_page.set_pipe_selection_listener(
                self._publish_pipe_selection, self._pipe_sources.remove)

        self._pages = {key: getattr(self, attribute) for key, attribute in (("pipe_design", "_pipe_design_page"), ("transfer_pump", "_transfer_pump_page"), ("discharge_head_loss", "_discharge_head_loss_page"), ("suction_npsh", "_suction_npsh_page")) if hasattr(self, attribute)}
        for page in self._pages.values():
            self.register_localizable(page)
        self._attach_dirty_callbacks()

        self._status_bar = StatusBar(self._root, self._translate)
        self._status_bar.grid(row=2, column=1, sticky="ew")
        self.register_localizable(self._status_bar)

    @staticmethod
    def _create_header_button(
        parent: tk.Misc,
        text: str,
        command: Callable[[], object],
        *,
        style: str,
        palette: RoundedButtonPalette,
        icon_name: str,
    ) -> tk.Widget:
        """Create one restrained command inside the unified D243 shell."""
        return create_rounded_button(
            parent,
            text,
            command,
            style="HeaderCommand.TButton",
            palette=HEADER_COMMAND_PALETTE,
            outside_background=colors.HEADER_SURFACE,
            # All nine toolbar icons share one asset geometry (same plate, same label
            # pill, same baseline), so one size serves the project and library groups.
            icon_name=TOOLBAR_ICON_NAMES.get(icon_name, icon_name),
            icon_only=True,
            tooltip_text=text,
            icon_size=TOOLBAR_ICON_SIZE,
            square_size=TOOLBAR_SQUARE_SIZE,
        )

    def _add_sidebar_logo(self, parent: ttk.Frame) -> None:
        """Load the approved compact logo once through the existing asset cache."""
        logo_path = d243_main_logo_path()
        if logo_path is None:
            return
        try:
            loaded = AssetImageLoader.load(self._root, logo_path, SIDEBAR_LOGO_TARGET_SIZE)
            if loaded is None:
                return
            self._sidebar_logo_source_image = loaded.source
            self._sidebar_logo_image = loaded.rendered
            self._sidebar_logo = ttk.Label(parent, image=self._sidebar_logo_image,
                                           style="SidebarLogo.TLabel",anchor='center',padding=0)
            self._sidebar_logo.grid(row=0, column=0, sticky='ew',pady=(SM, MD))
        except tk.TclError:
            LOGGER.warning("Unable to load optional D243 sidebar logo", exc_info=True)

    @staticmethod
    def _create_sidebar_button(
        parent: tk.Misc,
        text: str,
        command: Callable[[], object],
        *,
        style: str,
        palette: RoundedButtonPalette,
        icon_name: str,
    ) -> tk.Widget:
        """Create a project action on the navy sidebar, retaining icon geometry."""
        return create_rounded_button(
            parent,
            text,
            command,
            style="SidebarAction.TButton",
            palette=replace(palette, normal=(colors.SIDEBAR_SURFACE, colors.SIDEBAR_SURFACE),
                            hover=(colors.DEEP_NAVY, colors.SHELL_CYAN),
                            pressed=(colors.DEEP_NAVY, colors.SHELL_CYAN_DARK),
                            focus_border=colors.SHELL_CYAN),
            outside_background=colors.SIDEBAR_SURFACE,
            icon_name=icon_name,
            # Sidebar labels retain their readable native text lane while
            # giving the complete icon composition a six-pixel vertical margin.
            icon_size=32,
            fixed_icon_column=32,
            minimum_height=44,
            horizontal_padding=8,
        )

    def _add_decorative_image(
        self,
        parent: ttk.Frame,
        image_path: Path | None,
        *,
        maximum_width: int,
        maximum_height: int,
        style: str,
    ) -> ttk.Label | None:
        """Create a non-critical, proportionally scaled decorative image label."""
        photo_image = getattr(tk, "PhotoImage", None)
        if image_path is None or not callable(photo_image):
            return None
        try:
            image = photo_image(master=self._root, file=str(image_path))
            scale = max(
                1,
                math.ceil(
                    max(
                        image.width() / maximum_width,
                        image.height() / maximum_height,
                    )
                ),
            )
            scaled_image = image.subsample(scale, scale)
            label = ttk.Label(parent, image=scaled_image, style=style)
            if image_path == ysh_ship_top_right_path():
                self._header_ship_source_image = image
                self._header_ship_image = scaled_image
                self._header_ship_dimensions = (maximum_width, maximum_height)
            else:
                self._sidebar_ship_image = scaled_image
            return label
        except tk.TclError:
            LOGGER.warning(
                "Unable to load optional YSH decorative artwork: %s",
                image_path,
                exc_info=True,
            )
            return None

    def _update_header_artwork_visibility(self, event=None) -> None:
        """Artwork uses free header space without reserving layout or hitboxes."""
        if self._header_ship_label is None or self._header_ship_pending is not None:return
        self._header_ship_pending=self._shell_header.after_idle(self._place_header_ship)

    def _place_header_ship(self) -> None:
        self._header_ship_pending=None
        if self._header_ship_label is None:return
        header=self._shell_header
        rows={}
        for commands in (self._ribbon_project,self._ribbon_library):
            group=commands._ribbon_group
            if group.winfo_ismapped():rows.setdefault(group.winfo_y(),[]).append(group)
        for top,groups in sorted(rows.items()):
            right=max(group.winfo_rootx()+group.winfo_width()-header.winfo_rootx() for group in groups)
            free=header.winfo_width()-MD-right-SM
            height=min(76,max(group.winfo_height() for group in groups)-SM*2)
            if free<24 or height<12:continue
            self._resize_header_ship(min(280,free),height)
            y=min(group.winfo_rooty()-header.winfo_rooty() for group in groups)+SM
            self._header_ship_label.place(relx=1,x=-MD,y=y,anchor='ne',bordermode='outside')
            self._header_ship_label.lift()
            return
        self._header_ship_label.place_forget()

    def _resize_header_ship(self, maximum_width: int, maximum_height: int) -> None:
        """Scale the approved header ship proportionally for the available width."""
        if (
            self._header_ship_label is None
            or self._header_ship_source_image is None
            or self._header_ship_dimensions == (maximum_width, maximum_height)
        ):
            return
        image = self._header_ship_source_image
        scale = max(
            1,
            math.ceil(
                max(
                    image.width() / maximum_width,
                    image.height() / maximum_height,
                )
            ),
        )
        self._header_ship_image = image.subsample(scale, scale)
        self._header_ship_label.configure(image=self._header_ship_image)
        self._header_ship_dimensions = (maximum_width, maximum_height)


    def _create_ribbon_group(self, parent: tk.Misc, title_key: str) -> ttk.Frame:
        """Create one compact ribbon group using an existing command callback."""
        group = ttk.Frame(parent, style="CommandGroup.TFrame", padding=(0, 0))
        group.pack(side="left", padx=(0, LG), fill="y")
        # Group captions (PROJE / VERİ KÜTÜPHANESİ) are not shown; the label object
        # stays only so language refresh code keeps working.
        label = ttk.Label(group, text=self._translate(title_key), style="CommandGroupTitle.TLabel")
        commands = ttk.Frame(group, style="CommandGroupCommands.TFrame")
        commands.pack(anchor="w")
        group._ribbon_title_key = title_key  # type: ignore[attr-defined]
        group._ribbon_label = label  # type: ignore[attr-defined]
        commands._ribbon_group = group  # type: ignore[attr-defined]
        return commands

    def _reflow_shell_header(self, _event=None) -> None:
        """Wrap existing command groups within the right column; no new controls."""
        if not hasattr(self._root, 'tk'):
            return
        available = max(1, self._shell_header.winfo_width() - 2 * MD)
        groups = [commands._ribbon_group for commands in
                  (self._ribbon_project, self._ribbon_library)]
        row = column = used = 0
        positions = []
        for group in groups:
            width = group.winfo_reqwidth()
            if used and used + width > available:
                row += 1
                column = used = 0
            positions.append((row, column))
            used += width + SM
            column += 1
        layout = tuple(positions)
        if layout == self._header_group_layout:
            return
        self._header_group_layout = layout
        for group in groups:
            group.pack_forget()
        for group, (row, column) in zip(groups, positions):
            group.grid(row=row, column=column, sticky='nw', padx=(0, SM),
                       pady=(0, SM if row < positions[-1][0] else 0))

    def _add_scrollable_page(self,page_key:str,title:str,factory:Callable[[tk.Misc],tk.Misc])->tk.Misc:
        """Register every primary calculation page through the shared host."""
        return self._page_host.add_scrollable_page(title,factory,page_key)

    def register_localizable(self, component: object) -> None:
        """Register one live UI surface for the deterministic refresh transaction."""
        if component not in self._localizable_components:
            self._localizable_components.append(component)

    def unregister_localizable(self, component: object) -> None:
        """Remove a destroyed transient UI surface from the refresh transaction."""
        if component in self._localizable_components:
            self._localizable_components.remove(component)

    def _refresh_all_localized_ui(self) -> None:
        """Refresh every registered live surface without partial-refresh failure."""
        LOGGER.info("LOCALIZATION full refresh start: components=%d", len(self._localizable_components))
        try:
            self.refresh_texts()
            LOGGER.info("LOCALIZATION component refresh: MainWindow")
        except Exception:
            LOGGER.exception("LOCALIZATION component refresh failed: MainWindow")
        for refresh_shell in (self._refresh_menu_texts, self._refresh_notebook_tab_titles):
            try:
                refresh_shell()
            except Exception:
                LOGGER.exception("LOCALIZATION shell refresh failed: %s", refresh_shell.__name__)
        for component in tuple(self._localizable_components):
            refresh = getattr(component, "refresh_texts", None)
            if not callable(refresh):
                continue
            try:
                LOGGER.info("LOCALIZATION component refresh: %s", component.__class__.__name__)
                refresh()
            except Exception:
                LOGGER.exception("LOCALIZATION component refresh failed: %s", component.__class__.__name__)
        LOGGER.info("LOCALIZATION full refresh complete")

    def _language_display_name(self) -> str:
        """Return the current language's compact header-selector label."""
        language = self._localization.language if self._localization is not None else "en"
        return self._translate(
            "language.turkish" if language == "tr" else "language.english"
        )


    def refresh_texts(self) -> None:
        """Refresh visible navigation and registered pages without recreating them."""
        self._refresh_window_title()
        self._toolbar_new.configure(text=self._translate("action.new"))
        self._toolbar_open.configure(text=self._translate("action.open"))
        self._toolbar_save.configure(text=self._translate("action.save"))
        self._toolbar_save_as.configure(text=self._translate("action.save_as"))
        self._toolbar_delete.configure(text=self._translate("action.delete"))
        self._toolbar_materials.configure(text=self._translate("menu.library.materials"))
        self._toolbar_fluids.configure(text=self._translate("library2.category.fluids"))
        self._toolbar_constants.configure(text=self._translate("menu.library.engineering_constants"))
        self._toolbar_standards.configure(text=self._translate("library2.category.pipe_standards"))
        for commands in (
            self._ribbon_project,
            self._ribbon_library,
        ):
            group = commands._ribbon_group  # type: ignore[attr-defined]
            group._ribbon_label.configure(  # type: ignore[attr-defined]
                text=self._translate(group._ribbon_title_key)  # type: ignore[attr-defined]
            )
        for page in getattr(self,'_pages',{}).values():
            if hasattr(page,'_word_button'):page._word_button.configure(text=self._translate('action.word_current_result'))
        self._sidebar_title.configure(text=self._translate("project.projects"))
        self._project_search_label.configure(text=self._translate("project.search"))
        if getattr(self, "_project_empty_state", None) is not None:
            self._show_project_empty_state(self._project_search.get().strip())
        self._refresh_menu_texts()
        self._refresh_notebook_tab_titles()
        if hasattr(self, "_system_context"):
            MainWindow._apply_system_context(self, self._system_context)

    def _refresh_notebook_tab_titles(self) -> None:
        """Update existing tab captions without changing selected notebook state."""
        from engineering.module_registry import MODULES
        page_titles = {module.code.value: module.name_key for module in MODULES}
        selected_tab = self._page_host.select()
        shown = {}
        for page_name in getattr(self, "_pages", {}):
            title = MainWindow._tab_mark(self, page_name) + self._translate(page_titles[page_name])
            shown[page_name] = title
            self._page_host.set_page_title(page_name, title)
        self._tab_titles_shown = shown
        if selected_tab:
            self._page_host.select(selected_tab)
        MainWindow._refresh_family_selector(self)

    def _stage_is_current(self, module: str, stage: str) -> bool:
        """True while the frozen result of one stage is still what its page shows (nothing edited or stale since)."""
        snapshot = (getattr(self, '_stage_snapshots', None) or {}).get((module, stage))
        page = getattr(self, '_pages', {}).get(module)
        if page is None or snapshot is None or not snapshot.formula_steps or getattr(page, '_engineering_context_stale', False):
            return False
        shown = {step.step_id for step in MainWindow._stage_current_steps(page, module, stage)}
        return bool(shown) and all(step.step_id in shown for step in snapshot.formula_steps)

    def _tab_mark(self, page_name: str) -> str:
        """The mark in front of a tab title: done once it holds a current result, open while it has none."""
        if page_name not in COMBINED_WORD_TABS:
            return ''
        try:
            done = any(MainWindow._stage_is_current(self, module, stage)
                       for module, stage in COMBINED_WORD_STAGES if module == page_name)
        except Exception:
            LOGGER.debug('Tab status could not be read', exc_info=True)
            done = False
        return TAB_DONE_MARK if done else TAB_OPEN_MARK

    def _schedule_tab_status(self) -> None:
        """Refresh the tab marks once things settle (edits arrive key by key)."""
        root = getattr(self, '_root', None)
        if root is None or getattr(self, '_tab_status_job', None) is not None:
            return
        try:
            self._tab_status_job = root.after(300, lambda: MainWindow._refresh_tab_marks(self))
        except Exception:
            self._tab_status_job = None

    def _refresh_tab_marks(self) -> None:
        """Rewrite only the tab captions whose mark changed; the selected tab and page state stay untouched."""
        self._tab_status_job = None
        host = getattr(self, '_page_host', None)
        if host is None:
            return
        from engineering.module_registry import MODULES
        page_titles = {module.code.value: module.name_key for module in MODULES}
        shown = getattr(self, '_tab_titles_shown', None)
        if shown is None:
            shown = self._tab_titles_shown = {}
        for page_name in getattr(self, '_pages', {}):
            if page_name not in COMBINED_WORD_TABS or page_name not in page_titles:
                continue
            title = MainWindow._tab_mark(self, page_name) + self._translate(page_titles[page_name])
            if shown.get(page_name) != title:
                shown[page_name] = title
                host.set_page_title(page_name, title)

    def _export_all_page_states(self) -> dict[str, object]:
        """Collect page-owned persistence contracts into one V1 workspace."""
        state = {
            "schema_version": 1,
            **{
                key: page.export_state()
                for key, page in getattr(self, "_pages", {}).items()
            },
        }
        transfer = None
        for page in getattr(self, "_pages", {}).values():
            if hasattr(page, "export_transfer_state"):
                transfer = page.export_transfer_state()
        if hasattr(self, "_pipe_sources"):
            from engineering.pipe_design.transfer_serialization import transfer_to_dict
            transfer = transfer_to_dict(self._pipe_sources.state)
        if transfer is not None:
            state["pipe_transfer"] = transfer
        if hasattr(self, "_system_context"):
            state["system_context"] = self._system_context.to_payload()
        if hasattr(self, "_assumptions"):
            state["assumptions"] = self._assumptions.to_payload()
        if getattr(self,'_fire_workspace',None) is not None:
            state['fire_workspace']=self._fire_workspace.export_state()
        elif getattr(self,'_fire_pending_state',None):
            state['fire_workspace']=self._fire_pending_state
        if hasattr(self, '_navigation'):
            MainWindow._remember_module(self, dirty=False)
            state['navigation'] = self._navigation.to_payload()
        controller=getattr(self,'_engineering_context_controller',None)
        if controller is not None:state['engineering_links']=controller.payload()
        return state

    def _load_all_page_states(self, state: dict[str, object]) -> None:
        """Restore each registered page only after state validation succeeds."""
        if state.get("schema_version") != 1:
            raise ValidationError(ValidationIssue("project_state_unsupported"))
        locked = MainWindow._locked_project_family(self)
        if locked is not None and WorkspaceNavigation.from_workspace(state).active_system_family != locked:
            raise ValidationError(ValidationIssue('project_family_locked'))
        from engineering.pipe_design.transfer_serialization import transfer_from_workspace
        transfer = transfer_from_workspace(state)
        from engineering.system_context import SystemContext
        context = SystemContext.from_workspace(state)
        from engineering.assumptions import CalculationAssumptions
        assumptions = CalculationAssumptions.from_payload(state.get("assumptions"))  # a project without them is the default set
        fire_state=state.get('fire_workspace',{})
        if fire_state:
            from services.fire_workspace import FireWorkspace
            FireWorkspace.from_state(fire_state)
        navigation = WorkspaceNavigation.from_workspace(state)
        self._fire_pending_state=fire_state
        if getattr(self,'_fire_workspace',None) is not None:self._fire_workspace.load_state(fire_state)
        if hasattr(self, "_assumptions"):
            MainWindow._apply_assumptions(self, assumptions)
        for key, page in self._pages.items(): page.load_state(dict(state.get(key, {})))
        if hasattr(self, "_pipe_sources"):
            self._pipe_sources.load(transfer)
        else:
            for page in self._pages.values():
                if hasattr(page, "set_transfer_state"):
                    page.set_transfer_state(transfer)
        if hasattr(self, "_system_context") or "system_context" in state:
            MainWindow._apply_system_context(self, context)

        if hasattr(self, '_navigation'):
            self._navigation = navigation
            MainWindow._show_family(self, navigation.active_system_family, dirty=False, remember=False)
        controller=getattr(self,'_engineering_context_controller',None)
        if controller is not None:controller.load(state.get('engineering_links',{}))

    def _clear_all_pages(self) -> None:
        """Restore clean/default state on every primary calculation page."""
        controller=getattr(self,'_engineering_context_controller',None)
        if controller is not None:controller.clear()
        for page in getattr(self, "_pages", {}).values():
            page.clear_state()
        self._fire_pending_state={}
        if getattr(self,'_fire_workspace',None) is not None:self._fire_workspace.clear_state()
        if hasattr(self, "_pipe_sources"):
            from engineering.pipe_design.transfer import PipeTransferProjectState
            self._pipe_sources.load(PipeTransferProjectState())
        if hasattr(self, "_system_context"):
            from engineering.system_context import SystemContext
            MainWindow._apply_system_context(self, SystemContext())
        if hasattr(self, "_assumptions"):
            from engineering.assumptions import DEFAULT_ASSUMPTIONS
            MainWindow._apply_assumptions(self, DEFAULT_ASSUMPTIONS)

        if hasattr(self, '_navigation'):
            family = MainWindow._locked_project_family(self) or 'fuel'
            self._navigation = WorkspaceNavigation(active_system_family=family)
            MainWindow._show_family(self, family, dirty=False, remember=False)

    def _attach_dirty_callbacks(self) -> None:
        """Route page edits to optional project dirty tracking."""
        for page in self._pages.values():
            def changed(target=page):
                self._mark_project_dirty()
                target.after_idle(lambda:MainWindow._refresh_word_action(self,target))
            page.set_dirty_callback(changed)

    def _mark_project_dirty(self) -> None:
        """Mark only an active optional project dirty."""
        if self._project_persistence_service is not None and self._active_project is not None:
            self._project_persistence_service.mark_dirty()
            self._file_menu.entryconfigure(FILE_MENU_INDEX["save"], state="normal")

    def _create_menu_bar(self) -> None:
        menu_bar = tk.Menu(self._root)
        self._menu_bar = menu_bar
        self._file_menu = tk.Menu(menu_bar, tearoff=False)
        self._file_menu.add_command(
            label=self._translate("menu.file.new_project"),
            command=self._open_new_project,
        )
        self._file_menu.add_command(label=self._translate("menu.file.open_project"), command=self._open_project)
        self._file_menu.add_command(label=self._translate("menu.file.save_project"), command=self._save_project)
        self._file_menu.add_command(label=self._translate("menu.file.save_project_as"), command=self._save_project_as)
        self._file_menu.add_command(
            label=self._translate("menu.file.close_project"),
            command=self._close_project,
        )
        self._file_menu.add_command(label=self._translate("menu.file.delete_project"), command=self._delete_project)
        self._file_menu.add_command(label=self._translate("menu.file.open_example"), command=self._open_example_project)
        self._file_menu.add_separator()
        self._file_menu.add_command(label=self._translate("menu.file.exit"), command=self._close)
        menu_bar.add_cascade(label=self._translate("menu.file"), menu=self._file_menu)

        library_menu = tk.Menu(menu_bar, tearoff=False)
        library_menu.add_command(label=self._translate("menu.library.materials"), command=self._open_material_library)
        library_menu.add_command(label=self._translate("menu.library.pipe_sizes"), command=self._open_pipe_size_library)
        library_menu.add_command(
            label=self._translate("menu.library.engineering_constants"),
            command=self._open_constants_library,
        )
        library_menu.add_command(
            label=self._translate("menu.library.corrosion_allowance_circuits"),
            command=self._open_corrosion_allowance_circuit_library,
        )
        for category in ('fluids','engineering_rules','material_surfaces'):
            library_menu.add_command(label=self._translate('library2.category.'+category),
                command=lambda category=category:self._open_engineering_library(category))
        self._library_menu = library_menu
        menu_bar.add_cascade(label=self._translate("menu.library"), menu=library_menu)

        project_menu = tk.Menu(menu_bar, tearoff=False)
        project_menu.add_command(label=self._translate("menu.project.refresh"), command=self._refresh_projects)
        project_menu.add_command(label=self._translate("history.title"), command=self._open_calculation_history)
        project_menu.add_command(label=self._translate("context.open_editor"), command=self._open_system_context)
        project_menu.add_command(label=self._translate("assumptions.menu"), command=self._open_assumptions)
        project_menu.add_command(label=self._translate("word.combined.menu"), command=self._export_combined_word)
        self._project_menu = project_menu
        menu_bar.add_cascade(label=self._translate("menu.project"), menu=project_menu)

        help_menu = tk.Menu(menu_bar, tearoff=False)
        help_menu.add_command(label=self._translate("menu.help.about"), command=self._show_about)
        self._help_menu = help_menu
        menu_bar.add_cascade(label=self._translate("menu.help"), menu=help_menu)
        self._root.configure(menu=menu_bar)

    def _refresh_menu_texts(self) -> None:
        """Refresh the main menu shell without changing menu callbacks or state."""
        self._menu_bar.entryconfigure(MENU_CASCADE_INDEX["file"], label=self._translate("menu.file"))
        self._menu_bar.entryconfigure(MENU_CASCADE_INDEX["library"], label=self._translate("menu.library"))
        self._menu_bar.entryconfigure(MENU_CASCADE_INDEX["project"], label=self._translate("menu.project"))
        self._menu_bar.entryconfigure(MENU_CASCADE_INDEX["help"], label=self._translate("menu.help"))
        for index, key in (
            (FILE_MENU_INDEX["new"], "menu.file.new_project"),
            (FILE_MENU_INDEX["open"], "menu.file.open_project"),
            (FILE_MENU_INDEX["save"], "menu.file.save_project"),
            (FILE_MENU_INDEX["save_as"], "menu.file.save_project_as"),
            (FILE_MENU_INDEX["close"], "menu.file.close_project"),
            (FILE_MENU_INDEX["delete"], "menu.file.delete_project"),
            (FILE_MENU_INDEX["example"], "menu.file.open_example"),
            (FILE_MENU_INDEX["exit"], "menu.file.exit"),
        ):
            self._file_menu.entryconfigure(index, label=self._translate(key))
        self._library_menu.entryconfigure(0, label=self._translate("menu.library.materials"))
        self._library_menu.entryconfigure(1, label=self._translate("menu.library.pipe_sizes"))
        self._library_menu.entryconfigure(2, label=self._translate("menu.library.engineering_constants"))
        self._library_menu.entryconfigure(3, label=self._translate("menu.library.corrosion_allowance_circuits"))
        for index,category in enumerate(('fluids','engineering_rules','material_surfaces'),4):
            self._library_menu.entryconfigure(index,label=self._translate('library2.category.'+category))
        self._project_menu.entryconfigure(0, label=self._translate("menu.project.refresh"))
        self._project_menu.entryconfigure(1, label=self._translate("history.title"))
        self._project_menu.entryconfigure(2, label=self._translate("context.open_editor"))
        self._project_menu.entryconfigure(3, label=self._translate("assumptions.menu"))
        self._project_menu.entryconfigure(4, label=self._translate("word.combined.menu"))
        self._help_menu.entryconfigure(0, label=self._translate("menu.help.about"))
        self._root.configure(menu=self._menu_bar)
        update = getattr(self._root, "update_idletasks", None)
        if callable(update):
            update()

    def _open_material_library(self) -> None:
        """Open the service-backed material-library editor."""
        if callable(getattr(self, "_library_service_factory", None)):
            self._open_engineering_library("materials")
            return
        if self._material_service is not None:
            MaterialLibraryDialog(self._root, self._material_service, translate=self._translate, localization_owner=self)

    def _open_fluid_library(self) -> None:
        """Use the existing V6 engineering-library fluid category."""
        self._open_engineering_library('fluids')

    def _open_pipe_size_library(self) -> None:
        """Open the service-backed pipe-size-library editor."""
        if callable(getattr(self, "_library_service_factory", None)):
            self._open_engineering_library("pipe_standards")
            return
        if self._pipe_size_service is not None:
            PipeSizeLibraryDialog(self._root, self._pipe_size_service, translate=self._translate, localization_owner=self)

    def _open_constants_library(self) -> None:
        """Open the service-backed engineering-constants editor."""
        if callable(getattr(self, "_library_service_factory", None)):
            self._open_engineering_library("constants")
            return
        if self._engineering_constant_service is not None:
            ConstantsLibraryDialog(self._root, self._engineering_constant_service, translate=self._translate, localization_owner=self)

    def _open_corrosion_allowance_circuit_library(self) -> None:
        """Open the editable D243 circuit/corrosion-allowance library."""
        if callable(getattr(self, "_library_service_factory", None)):
            self._open_engineering_library("corrosion")
            return
        if self._corrosion_allowance_circuit_service is not None:
            CorrosionAllowanceCircuitLibraryDialog(self._root, self._corrosion_allowance_circuit_service, translate=self._translate, localization_owner=self)

    def _open_new_project(self) -> None:
        """Open the new-project dialog after resolving an active dirty state."""
        if not self._resolve_unsaved_changes():
            return
        try:
            dialog = NewProjectDialog(
                self._root,
                translate=self._translate,
                localization_owner=self,
            )
            metadata=dialog.show()
        except Exception:
            LOGGER.exception("Unable to display the New Project dialog.")
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )
            return
        if metadata is not None:
            created=self._create_project(*metadata)
            context=getattr(dialog,'engineering_context',None)
            controller=getattr(self,'_engineering_context_controller',None)
            if created and context is not None and controller is not None:
                controller.apply(context)
                self._save_project()

    def _open_example_project(self) -> None:
        """Create the demonstration project that fills all four tabs, after resolving an unsaved change."""
        if not self._resolve_unsaved_changes():
            return
        from ui.example_project import TAB_TITLE_KEYS, ExampleProject
        try:
            report = ExampleProject(self).build()
        except Exception:
            LOGGER.exception("Unable to create the example project.")
            messagebox.showerror(self._translate("dialog.error"), self._translate("validation.unexpected_error"), parent=self._root)
            return
        if report.failed and report.created:
            tabs = ", ".join(self._translate(TAB_TITLE_KEYS[key]) for key in report.failed if key in TAB_TITLE_KEYS)
            messagebox.showwarning(self._translate("dialog.warning"),
                                   self._translate("example.project.partial", tabs=tabs or "-"), parent=self._root)
        elif report.complete:
            self._status_bar.set_message(self._translate("example.project.ready"))

    def _open_project(self) -> None:
        if not self._resolve_unsaved_changes():
            return
        try:
            project_source = getattr(
                self,
                "_project_persistence_service",
                self._project_service,
            )
            if hasattr(project_source, "get_all_projects") and not project_source.get_all_projects():
                messagebox.showinfo(
                    self._text("dialog.information"),
                    self._text("message.no_projects_available"),
                    parent=self._root,
                )
                return
            dialog = OpenProjectDialog(
                self._root,
                project_source,
                self._text,
                self,
            )
            project = dialog.show()
        except Exception:
            LOGGER.exception("Unable to display the Open Project dialog.")
            messagebox.showerror(
                self._text("dialog.error"),
                self._text("validation.unexpected_error"),
                parent=self._root,
            )
            return
        if project is not None:
            self._activate_project(project)

    def _open_selected_project(self) -> str:
        """Open the selected project through the same transactional workflow."""
        selected = self._projects_tree.selection()
        if not selected:
            messagebox.showinfo(
                self._text("dialog.information"),
                self._text("message.select_project_to_open"),
                parent=self._root,
            )
            return "break"
        if not self._resolve_unsaved_changes():
            return "break"
        try:
            source = getattr(self, "_project_persistence_service", None) or self._project_service
            self._activate_project(source.get_project(UUID(selected[0])))
        except Exception:
            LOGGER.exception("Unable to open selected project.")
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )
        return "break"

    def _create_project(
        self,
        name: str,
        description: str,
        notes: str,
        system_family: str,
    ) -> bool:
        try:
            persistence = getattr(self, "_project_persistence_service", None)
            if persistence is None:
                raise RuntimeError("Project persistence is unavailable.")
            project = persistence.create_project(name, description, notes, system_family=system_family)
        except ProjectValidationError:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate(
                    "validation.required",
                    field_name=self._translate("field.project_name"),
                ),
                parent=self._root,
            )
            return False
        except ProjectConflictError:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.project_duplicate_name"),
                parent=self._root,
            )
            return False
        except ValueError:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )
            return False
        except Exception:
            LOGGER.exception("Unable to create a project.")
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )
            return False
        self._refresh_projects()
        self._clear_all_pages()
        self._activate_project(project, self._text("message.project_created"))
        return True

    def restore_project_session(self, settings) -> None:
        """Restore saved data once, after all application services are attached."""
        if getattr(self, "_session_restore_attempted", False):
            return
        self._session_restore_attempted = True
        self._session_settings = settings
        if self._active_project is not None:
            return
        try:
            identity = settings.session().get("last_project_id")
            if identity:
                project = self._project_persistence_service.get_project(UUID(identity))
                self._activate_project(project, quiet=True)
        except Exception:
            LOGGER.warning("Last project unavailable; retaining the no-project workspace.", exc_info=True)

    def _activate_project(
        self,
        project: Project,
        message: str | None = None,
        *, quiet: bool = False,
    ) -> bool:
        persistence = getattr(self, "_project_persistence_service", None)
        previous_project = self._active_project
        previous_state = self._export_all_page_states()
        self._session_loading = True
        try:
            if persistence is not None:
                has_saved_state = getattr(
                    persistence, "has_saved_state", lambda _project_id: True
                )(project.id)
                _, state = persistence.open(project.id)
                # Before the pages are loaded: the engineering context compares the rules of the last calculation of each page
                # with the rules now in force, and a calculation of the project that is being left says nothing about this one.
                MainWindow._clear_word_snapshots(self)
                if has_saved_state:
                    self._load_all_page_states(state)
                else:
                    self._clear_all_pages()
        except Exception:
            LOGGER.exception("Unable to load project '%s'.", project.id)
            try:
                if persistence is not None:
                    if previous_project is None:
                        persistence.close()
                    else:
                        persistence.open(previous_project.id)
                self._load_all_page_states(previous_state)
            except Exception:
                LOGGER.exception("Unable to restore the prior project workspace.")
            self._session_loading = False
            if not quiet:
                messagebox.showerror(
                    self._translate("dialog.error"),
                    self._translate("validation.unexpected_error"),
                    parent=self._root,
                )
            return False
        self._active_project = project
        MainWindow._refresh_family_selector(self)
        if hasattr(self, "_projects_tree"):
            search = getattr(self, "_project_search", None)
            if search is not None and search.get():
                search.set("")
            self._refresh_projects()
            self._select_project_row(project.id)
        self._refresh_window_title()
        if hasattr(self,'_project_summary'):self._project_summary.set_project(project)
        self._file_menu.entryconfigure(FILE_MENU_INDEX["close"], state="normal")
        self._file_menu.entryconfigure(FILE_MENU_INDEX["save"], state="disabled")
        self._status_bar.set_message(
            message or self._text("message.project_opened")
        )
        settings = getattr(self, "_session_settings", None)
        if settings is not None:
            tabs = settings.session().get("tabs", {})
            key = tabs.get(str(project.id)) if isinstance(tabs, dict) else None
            if isinstance(key, str) and key in MODULES[self._family]:
                host = self._page_host if self._family in ('fuel', 'seawater') else self._fire_workspace.host
                tab = host._page_keys.get(key)
                if tab is not None and host.tab(tab, 'state') == 'normal':
                    self._navigation.last_active_module_by_family[self._family] = key
                    self._show_family(self._family, dirty=False, remember=False)
            settings.remember(project.id)
        self._session_loading = False
        return True

    def _close_project(self) -> None:
        """Close the optional project without disabling calculations."""
        if not self._resolve_unsaved_changes():
            return
        self._active_project = None
        MainWindow._clear_word_snapshots(self)
        self._refresh_window_title()
        if hasattr(self,'_project_summary'):self._project_summary.clear()
        persistence = getattr(self, "_project_persistence_service", None)
        if persistence is not None:persistence.close()
        self._clear_all_pages()
        if hasattr(self, "_projects_tree"):
            self._refresh_projects()
        self._file_menu.entryconfigure(FILE_MENU_INDEX["close"], state="disabled")
        self._file_menu.entryconfigure(FILE_MENU_INDEX["save"], state="disabled")
        self._status_bar.set_message(self._text("message.project_closed"))

    def _mark_workspace_dirty(self) -> None:
        """Enable saving after a genuine calculation-page edit."""
        MainWindow._schedule_tab_status(self)
        if self._project_persistence_service is not None and self._active_project is not None:
            self._project_persistence_service.mark_dirty()
            self._file_menu.entryconfigure(FILE_MENU_INDEX["save"], state="normal")

    def _save_project(self) -> bool:
        """Persist the active pipe-design page through the workspace service."""
        if self._project_persistence_service is None or self._active_project is None:
            messagebox.showerror(self._translate("dialog.error"), self._translate("validation.project_selection_required"), parent=self._root)
            return False
        try:
            self._project_persistence_service.save(self._export_all_page_states())
        except ValidationError as error:
            messagebox.showerror(self._translate("dialog.error"), render_validation_issue(error.issue, type("T", (), {"translate": self._translate})()), parent=self._root)
            return False
        except Exception:
            LOGGER.exception("Unable to save project.")
            messagebox.showerror(self._translate("dialog.error"), self._translate("validation.unexpected_error"), parent=self._root)
            return False
        self._file_menu.entryconfigure(FILE_MENU_INDEX["save"], state="disabled")
        self._status_bar.set_message(self._translate("message.project_saved"))
        return True

    def _save_project_as(self) -> None:
        """Copy the current four-page workspace into a newly created project."""
        if self._project_persistence_service is None:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )
            return
        locked_family = MainWindow._locked_project_family(self)
        metadata = SaveProjectAsDialog(
            self._root,
            self._translate,
            self,
            locked_family=locked_family,
        ).show()
        if metadata is None:
            return
        name, description, notes, chosen_family = metadata
        family = locked_family or chosen_family
        state = self._export_all_page_states()
        navigation = WorkspaceNavigation.from_workspace(state)
        navigation.active_system_family = family
        state['navigation'] = navigation.to_payload()
        persistence = self._project_persistence_service
        previous_project = persistence.active_project
        previous_dirty = persistence.is_dirty
        project = None
        try:
            try:
                project = persistence.create_project(
                    name, description, notes, system_family=family)
                persistence.save(state)
            except Exception:
                # A failed copy must not leave the UI bound to a different family.
                if project is not None:
                    persistence.delete(project.id)
                    if previous_project is not None:
                        persistence.open(previous_project.id)
                        if previous_dirty:
                            persistence.mark_dirty()
                raise
        except ProjectValidationError:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate(
                    "validation.required",
                    field_name=self._translate("field.project_name"),
                ),
                parent=self._root,
            )
            return
        except ProjectConflictError:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.project_duplicate_name"),
                parent=self._root,
            )
            return
        except ValueError:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )
            return
        except Exception:
            LOGGER.exception("Unable to save the project as a new project.")
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )
            return
        self._active_project = project
        if hasattr(self, '_navigation'):
            self._navigation = navigation
            MainWindow._show_family(self, family, dirty=False, remember=False)
        MainWindow._clear_word_snapshots(self)
        self._refresh_projects()
        self._refresh_window_title()
        if hasattr(self,'_project_summary'):self._project_summary.set_project(project)
        self._file_menu.entryconfigure(FILE_MENU_INDEX["close"], state="normal")
        self._file_menu.entryconfigure(FILE_MENU_INDEX["save"], state="disabled")
        self._status_bar.set_message(self._translate("message.project_saved"))

    def _delete_project(self) -> str | None:
        """Confirm deletion of a selected project through persistence services."""
        if self._project_persistence_service is None:
            return "break"
        selected = self._projects_tree.selection()
        if not selected:
            messagebox.showinfo(
                self._translate("dialog.delete_project"),
                self._translate("validation.project_selection_required"),
                parent=self._root,
            )
            return "break"
        try:
            project_id = UUID(selected[0])
        except ValueError:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.project_selection_required"),
                parent=self._root,
            )
            return "break"
        if self._active_project is not None and self._active_project.id == project_id:
            if not self._resolve_unsaved_changes():
                return "break"
        name = self._projects_tree.item(selected[0], "values")[0]
        if not messagebox.askyesno(
            self._translate("dialog.delete_project"),
            self._translate("confirm.delete_project", name=name),
            icon="warning", default="no", parent=self._root,
        ):
            return "break"
        try:
            self._project_persistence_service.delete(project_id)
        except ProjectNotFoundError:
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.project_not_found"),
                parent=self._root,
            )
            return "break"
        except Exception:
            LOGGER.exception("Unable to delete project '%s'.", project_id)
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )
            return "break"
        if self._active_project is not None and self._active_project.id == project_id:
            self._active_project = None
            MainWindow._clear_word_snapshots(self)
            self._refresh_window_title()
            if hasattr(self,'_project_summary'):self._project_summary.clear()
            self._clear_all_pages()
            self._file_menu.entryconfigure(FILE_MENU_INDEX["close"], state="disabled")
            self._file_menu.entryconfigure(FILE_MENU_INDEX["save"], state="disabled")
        self._refresh_projects()
        self._status_bar.set_message(self._translate("message.project_deleted"))
        return "break"

    def _resolve_unsaved_changes(self) -> bool:
        """Resolve one dirty active project before a destructive navigation action."""
        persistence = getattr(self, "_project_persistence_service", None)
        if persistence is None or self._active_project is None or not persistence.is_dirty:
            return True
        choice = messagebox.askyesnocancel(
            self._translate("dialog.unsaved_changes"),
            self._translate("confirm.unsaved_changes"),
            parent=self._root,
        )
        if choice is None:
            return False
        return self._save_project() if choice else True

    def _refresh_projects(self) -> None:
        """Refresh only saved-project metadata without changing workspace state."""
        try:
            source = (
                getattr(self, "_project_persistence_service", None)
                or self._project_service
            )
            selected = getattr(self._projects_tree, "selection", lambda: ())()
            projects = (
                source.get_all_projects()
                if hasattr(source, "get_all_projects")
                else source.list_projects()
            )
            search = getattr(self, "_project_search", None)
            typed = "" if search is None else search.get().strip()
            query = typed.casefold()
            for item_id in self._projects_tree.get_children():
                self._projects_tree.delete(item_id)
            for project in projects:
                searchable = " ".join(
                    (project.display_name, project.description, project.notes)
                ).casefold()
                if not query or query in searchable:
                    self._add_project(project)
            is_empty = not self._projects_tree.get_children()
            tree_container = getattr(self, "_project_tree_container", None)
            empty_state = getattr(self, "_project_empty_state", None)
            if tree_container is not None:
                (tree_container.grid_remove if is_empty and empty_state is not None else tree_container.grid)()
            if empty_state is not None:
                if is_empty:
                    self._show_project_empty_state(typed)
                (empty_state.grid if is_empty else empty_state.grid_remove)()
            restored = bool(selected) and self._select_project_row(selected[0])
            if not restored and self._active_project is not None:
                self._select_project_row(self._active_project.id)
        except Exception:
            LOGGER.exception("Unable to refresh the saved project list.")
            messagebox.showerror(
                self._translate("dialog.error"),
                self._translate("validation.unexpected_error"),
                parent=self._root,
            )

    def _show_project_empty_state(self, typed: str) -> None:
        """Say why the list is empty: there is no project, or none matches what the search box holds."""
        empty_state = self._project_empty_state
        if typed:
            shown = typed if len(typed) <= 40 else typed[:39] + "…"
            empty_state.set_image("result")
            empty_state.set_content(self._translate("project.no_match.title"), self._translate("project.no_match.body", query=shown), "")
            empty_state.set_action(self._translate("project.no_match.clear"), self._clear_project_search)
        else:
            empty_state.set_image("project")
            empty_state.set_content(self._translate("project.empty.title"), self._translate("project.empty.body"), self._translate("project.empty.helper"))
            empty_state.set_action(self._translate("menu.file.open_example"), self._open_example_project)

    def _clear_project_search(self) -> None:
        self._project_search.set("")  # the search box's trace refreshes the list
        self._project_search_entry.focus_set()

    def _select_project_row(self, project_id: UUID | str) -> bool:
        """Restore an existing row's selection/focus without activating or loading it."""
        tree = self._projects_tree
        identifier = str(project_id)
        exists = getattr(tree, "exists", None)
        if not callable(exists) or not exists(identifier):
            return False
        for name in ("selection_set", "see"):
            action = getattr(tree, name, None)
            if callable(action):
                action(identifier)
        return True

    def _add_project(self, project: Project) -> None:
        self._projects_tree.insert(
            "",
            "end",
            iid=str(project.id),
            values=(project.display_name, modified_text(project.modified_at)),
            tags=(ACTIVE_TAG,) if self._active_project is not None and project.id == self._active_project.id else (),
        )

    def _show_about(self) -> None:
        messagebox.showinfo(
            self._translate("dialog.about_ysh"),
            self._translate("message.about_version", version=PRODUCT_VERSION)
            + "\n" + self._translate("message.about_ysh"),
            parent=self._root,
        )

    def _close(self) -> None:
        if not self._resolve_unsaved_changes():
            return
        self._on_close()
        self._root.destroy()


    def _publish_pipe_selection(
        self, state: dict[str, object], manual_material: bool, source_id: UUID | None,
    ) -> UUID:
        """Publish from a normal successful Pipe Design action, never from discovery/redraw."""
        from services.discharge_source_adapter import prepare_discharge_source
        previous = next((selection for selection in self._pipe_sources.state.selections
                         if selection.selection_id == source_id), None)
        selection = prepare_discharge_source(
            self._pipe_design_service, state, previous, manual_material=manual_material)
        context = getattr(self, "_system_context", None)
        if context is not None:
            from services.system_context_integration import contextualize_selection
            selection = contextualize_selection(selection, context, previous)
        self._pipe_sources.publish(selection)
        if hasattr(self, "_pipe_design_page"):
            self._pipe_design_page._formula_selection = selection
        self._mark_workspace_dirty()
        return selection.selection_id

    def set_library_service_factory(self, factory: Callable[[], object]) -> None:
        """Register deferred library composition without reading any dataset."""
        self._library_service_factory = factory

    @staticmethod
    def _word_is_current(page) -> bool:
        """Inspect frozen/current presentation data without resolving or calculating."""
        if getattr(page,'_engineering_context_stale',False):return False
        snapshot=getattr(page,'_word_snapshot',None)
        steps=page._formula_steps() if snapshot else ()
        return bool(snapshot and snapshot.formula_steps and steps and all(step in steps for step in snapshot.formula_steps))

    def _refresh_word_action(self,page) -> None:
        """Enable current-result export only while the captured steps remain displayed."""
        panel=getattr(page,'_formula_panel',None)
        if panel is not None and hasattr(panel,'_post_word_available'):
            panel.refresh_post_tools();return
        button=getattr(page,'_word_button',None)
        if button is None:return
        ready=MainWindow._word_is_current(page)
        button.configure(text=self._translate('action.word_current_result'),state='normal' if ready else 'disabled')

    def _clear_word_snapshots(self) -> None:
        """A project switch never offers another workspace's last report."""
        stage_snapshots=getattr(self,'_stage_snapshots',None)
        if stage_snapshots:stage_snapshots.clear()
        for page in getattr(self, '_pages', {}).values():
            if hasattr(page, '_word_button'):
                page._word_snapshot = None
                page._word_button.configure(state='disabled')

    def set_snapshot_history_service(self, service: object) -> None:
        """Attach successful-result listeners without reading project history."""
        from engineering.module_registry import ModuleCode
        self._snapshot_history = service
        for code,page in self._pages.items():
            def listener(stage,result,selection,findings,module=ModuleCode(code)):
                MainWindow._capture_calculation(self,module,stage,result,selection,findings)
            page._snapshot_listener = listener
            if hasattr(page, '_formula_panel'):
                from ui.dialogs.word_report import save_snapshot_word
                page._word_snapshot = None
                page._formula_panel.configure_post_tools(
                    on_history=self._open_calculation_history,
                    history_available=lambda:getattr(self,'_snapshot_history',None) is not None,
                    on_word=lambda target=page:save_snapshot_word(self._root,target._word_snapshot,translate=self._translate) if MainWindow._word_is_current(target) else None,
                    word_available=lambda target=page:MainWindow._word_is_current(target),
                    on_all_word=lambda:MainWindow._export_combined_word(self))
                page._word_button=page._formula_panel._word_button
            if code == 'transfer_pump' and hasattr(page,'_design_panel'):
                page._design_panel._snapshot_listener = listener
        fire=getattr(self,'_fire_workspace',None)
        if fire is not None:
            for view in tuple(fire.views.created.values()):view.formula.refresh_post_tools()

    def _freeze_report_identity(self, snapshot):
        """Freeze current project identity once, before capture/persistence."""
        from reporting.context import freeze_report_context
        project = getattr(self, '_active_project', None)
        family = MainWindow._locked_project_family(self) if project else None
        snapshot=freeze_report_context(snapshot, project_name=project.name if project else None,
                                     system_family=family)
        controller=getattr(self,'_engineering_context_controller',None)
        return controller.freeze(snapshot) if controller is not None else snapshot

    def _capture_calculation(self, module: object, stage: str, result: object,
                             selection: object, findings: tuple) -> None:
        """History failure never enters a page's engineering-error/invalidation path."""
        from engineering.snapshots.builders import build_snapshot
        try:
            project = getattr(self,'_active_project',None)
            controller=getattr(self,'_engineering_context_controller',None)
            context=controller.context_for(module.value) if controller is not None else self._system_context
            snapshot = build_snapshot(module,stage,result,context=context,
                                      project_id=project.id if project else None,
                                      selection=selection,findings=findings)
            snapshot = MainWindow._freeze_report_identity(self, snapshot)
            self._snapshot_history.append(snapshot)
            if getattr(self,'_stage_snapshots',None) is None:self._stage_snapshots={}
            self._stage_snapshots[(module.value,stage)]=snapshot
            MainWindow._schedule_tab_status(self)
            page = getattr(self, '_pages', {}).get(module.value)
            if page is not None and hasattr(page, '_word_button'):
                page._word_snapshot = snapshot
                page._word_button.configure(state='normal')
        except Exception:
            LOGGER.exception('Calculation succeeded but snapshot capture/persistence failed')
            messagebox.showerror(self._translate('history.title'),
                                 self._translate('history.persistence_failed'),parent=self._root)

    @staticmethod
    def _stage_current_steps(page, module: str, stage: str) -> tuple:
        """Formula steps the page would show for one stage right now; empty when that stage has no result."""
        from engineering.snapshots import builders
        if module=='transfer_pump':
            result=getattr(getattr(page,'_design_panel',None),'_last_result',None) if stage=='design' else getattr(page,'_empirical_v2_result',None)
            return builders.transfer_formula_steps(result)
        if module=='suction_npsh':
            return builders.suction_formula_steps(getattr(page,'_last_enpy' if stage=='enpy' else '_last_loss',None))
        return page._formula_steps()

    def _combined_word_stages(self, language: str) -> tuple:
        """Every stage of the four calculation tabs: a report when its frozen result is still displayed, else a gap."""
        from reporting.models import adapt_snapshot
        from reporting.word_renderer import CombinedStage
        snapshots=getattr(self,'_stage_snapshots',None) or {}
        stages=[]
        for module,stage in COMBINED_WORD_STAGES:
            snapshot=snapshots.get((module,stage))
            report=None
            if snapshot is not None and MainWindow._stage_is_current(self,module,stage):
                report=adapt_snapshot(snapshot,language)
            stages.append(CombinedStage(self._translate(COMBINED_WORD_TABS[module]),self._translate('history.stage.'+stage),report))
        return tuple(stages)

    def _export_combined_word(self) -> None:
        """One Word file with the current results of the four calculation tabs; stale or missing ones are listed as gaps."""
        from ui.dialogs.word_report import save_combined_word
        language=getattr(getattr(self._translate,'__self__',None),'language','tr')
        project=getattr(self,'_active_project',None)
        save_combined_word(self._root,MainWindow._combined_word_stages(self,language),
            project_name=project.name if project else None,
            system_family=MainWindow._locked_project_family(self) if project else None,
            translate=self._translate)

    def _open_calculation_history(self) -> None:
        """Open lazily; readonly history is independent from current editable page fields."""
        service=getattr(self,'_snapshot_history',None)
        if service is None:
            messagebox.showinfo(self._translate('history.title'),self._translate('history.unavailable'),parent=self._root)
            return
        window=getattr(self,'_history_window',None)
        if window is not None and window.winfo_exists():
            window.refresh();window.deiconify();window.lift()
            return
        from ui.dialogs.calculation_history import CalculationHistoryWindow
        self._history_window=CalculationHistoryWindow(self._root,service,
            lambda:self._active_project.id if self._active_project else None,self._translate,self)

    def _locked_project_family(self) -> str | None:
        """Use the persisted family, never the currently displayed module."""
        if getattr(self, '_active_project', None) is None:
            return None
        persistence = getattr(self, '_project_persistence_service', None)
        return persistence.active_system_family

    def _refresh_family_selector(self) -> None:
        active = getattr(self, '_active_project', None)
        # The project/family strip is shown only while a project is open; the removed
        # header warning indicators reserve no columns or padding.
        strip = getattr(self, '_project_status_strip', None)
        if strip is not None:
            (strip.grid if active else strip.grid_remove)()
        indicator = getattr(self, '_project_family_indicator', None)
        if indicator is not None:
            if active:
                indicator.configure(text=self._translate('project.family.context',
                    name=active.name, family=self._translate(FAMILY_KEYS[self._family])))
                indicator.grid()
            else:
                indicator.grid_remove()
        controller=getattr(self,'_engineering_context_controller',None)
        if controller is not None:controller.refresh_labels()
        MainWindow._refresh_pipe_project_identity(self)
        MainWindow._refresh_family_notice(self)


    def _refresh_pipe_project_identity(self) -> None:
        """Display the locked family and a validated circuit, without changing legacy inputs."""
        page=getattr(self,'_pipe_design_page',None)
        display=getattr(page,'_project_circuit_display',None)
        if display is None:return
        family=MainWindow._locked_project_family(self)
        if family is None:
            display.set(self._translate('context.none.system'))
            return
        text=self._translate(FAMILY_KEYS[family])
        context=self._system_context
        expected={'fuel':'FUEL','fire':'FIRE','seawater':'SEA_WATER'}[family]
        service=getattr(self,'_system_context_service',None)
        if service is not None and context.system is not None and context.system.code==expected:
            circuit=next((r for r in service.circuits(context.system_id) if r.id==context.circuit_id),None)
            if circuit is not None:
                language=getattr(getattr(self._translate,'__self__',None),'language','tr')
                text+=' · '+str(catalog_text(self._translate,(circuit.name_en if language=='en' else circuit.name_tr) or circuit.name_tr))
        display.set(text)


    def _refresh_family_notice(self) -> None:
        if not hasattr(self, '_family_notice'):
            return
        profile = self._system_context.system
        incompatible = profile is not None and (
            (self._family == 'fire' and profile.code.upper() == 'FUEL') or
            (self._family == 'fuel' and profile.code.upper() == 'FIRE'))
        if incompatible:
            self._family_notice.configure(text=self._translate('navigation.incompatible'))
            self._family_notice.grid()
        else:
            self._family_notice.grid_remove()

    def _select_family(self, _event=None) -> None:
        if MainWindow._locked_project_family(self) is not None:
            MainWindow._refresh_family_selector(self)
            return
        selector=getattr(self,'_family_selector',None)
        if selector is None:return
        index = selector.current()
        if index >= 0:
            self._show_family(tuple(FAMILIES)[index])

    def _remember_module(self, _event=None, *, dirty=True) -> None:
        if not hasattr(self, '_navigation'):
            return
        family = self._family
        host = self._page_host if family in ('fuel','seawater') else self._fire_workspace.host
        selected = host.select()
        key = next((key for key, tab in host._page_keys.items() if str(tab) == selected), None)
        settings = getattr(self, '_session_settings', None)
        if (settings is not None and self._active_project is not None
                and not getattr(self, '_session_loading', False) and key in MODULES[family]):
            settings.remember(self._active_project.id, key)
            dirty = False  # Tab preference is local, independent of project saves.
        if key in MODULES[family] and self._navigation.last_active_module_by_family[family] != key:
            self._navigation.last_active_module_by_family[family] = key
            if dirty:
                self._mark_workspace_dirty()

    def _show_family(self, family: str, *, dirty=True, remember=True) -> None:
        """Switch cached hosts only; engineering values and results are untouched."""
        if family not in FAMILIES:
            raise ValueError('Unknown system family')
        locked = MainWindow._locked_project_family(self)
        if locked is not None and family != locked:
            return
        changed = family != getattr(self, '_family', 'fuel')
        if remember:
            MainWindow._remember_module(self, dirty=False)
        if family == 'fire':
            if getattr(self, '_fire_workspace', None) is None:
                from ui.pages.fire_workspace_page import FireWorkspacePage
                self._fire_workspace = FireWorkspacePage(self._family_parent, self._translate,
                    sources=self._pipe_sources, context=lambda:self._system_context,
                    project=lambda:self._active_project.id if self._active_project else None,
                    on_snapshot=lambda snapshot:self._snapshot_history.append(snapshot),
                    prepare_snapshot=lambda snapshot:MainWindow._freeze_report_identity(self,snapshot),
                    on_history=self._open_calculation_history,
                    history_available=lambda:getattr(self,'_snapshot_history',None) is not None,
                    on_dirty=self._mark_workspace_dirty, state=getattr(self,'_fire_pending_state',{}),
                    library=getattr(self,'_library_service_factory',None))
                self.register_localizable(self._fire_workspace)
                self._fire_workspace.host.bind('<<NotebookTabChanged>>', self._remember_module, add='+')
            self._page_host.grid_remove()
            self._fire_workspace.grid(row=getattr(self, '_workspace_row', 1), column=0, sticky='nsew')
            host = self._fire_workspace.host
        else:
            if getattr(self,'_fire_workspace',None) is not None:
                self._fire_workspace.grid_remove()
            self._page_host.grid()
            host = self._page_host
            transfer=host._page_keys.get('transfer_pump')
            if transfer is not None:
                if family=='seawater':host.tab(transfer,state='hidden')
                elif host.tab(transfer,'state')=='hidden':
                    from engineering.module_registry import module_availability
                    enabled=next(item.enabled for item in module_availability(self._system_context)
                                 if item.definition.code.value=='transfer_pump')
                    host.tab(transfer,state='normal' if enabled else 'disabled')
        self._family = family
        if hasattr(self, '_navigation'):
            self._navigation.active_system_family = family
            key = self._navigation.last_active_module_by_family[family]
            tab = host._page_keys.get(key)
            if tab is not None and host.tab(tab, 'state') == 'normal':
                host.select(tab)
            if family == 'fire':
                self._fire_workspace.model.active = key
                self._fire_workspace.views[key]
        MainWindow._refresh_family_selector(self)
        if changed and dirty and hasattr(self, '_mark_workspace_dirty'):
            self._mark_workspace_dirty()

    def refresh_fire_library_choices(self) -> None:
        workspace=getattr(self,'_fire_workspace',None)
        if workspace is not None:workspace.refresh_library()

    def refresh_library_context_choices(self) -> None:
        """Refresh master choices after an explicit library refresh/close, preserving project truth."""
        MainWindow.refresh_fire_library_choices(self)
        service = getattr(self, "_system_context_service", None)
        if service is not None:
            try:
                service.reload()
                MainWindow._apply_system_context(self, self._system_context)
            except Exception:
                LOGGER.exception("Unable to refresh library context choices")
                messagebox.showerror(self._translate("library2.title"),
                                     self._translate("library2.error.storage"), parent=self._root)

    def _library_family(self):
        try:return self._locked_project_family()
        except AttributeError:return None

    def _open_engineering_library(self, category: str) -> None:
        """Reuse a single modeless workspace behind the existing Library commands."""
        from ui.dialogs.engineering_library_workspace import EngineeringLibraryWorkspace
        from services.engineering_library_service import LibraryError
        window = getattr(self, "_library_window", None)
        if window is not None and window.winfo_exists():
            if hasattr(window,'set_family'):window.set_family(MainWindow._library_family(self))
            window.show_category(category)
            return
        try:
            self._library_window = EngineeringLibraryWorkspace(
                self._root, self._library_service_factory(), self._translate, self, category,
                family=MainWindow._library_family(self))
        except LibraryError as error:
            messagebox.showerror(self._translate("library2.title"), self._translate(error.key), parent=self._root)

    def _open_system_context(self) -> None:
        """Keep critical optional context editable away from the main workspace."""
        if getattr(self,'_engineering_context_controller',None) is not None:
            if getattr(self,'_active_project',None) is None:
                messagebox.showinfo(self._translate('engineering.context_title'),self._translate('validation.project_selection_required'),parent=self._root)
                return
            from ui.dialogs.project_engineering_context import ProjectEngineeringContextDialog
            ProjectEngineeringContextDialog(self)
            return

        dialog=getattr(self,'_context_dialog',None)
        if dialog is not None and dialog.winfo_exists():dialog.lift();return
        dialog=self._context_dialog=tk.Toplevel(self._root)
        dialog.title(self._translate('context.open_editor'));dialog.transient(self._root)
        dialog.geometry('760x240');dialog.minsize(600,220)
        panel=self._context_editor=SystemContextPanel(dialog,self._system_context_service,
            self._translate,self._change_system_context)
        panel.pack(fill='both',expand=True,padx=12,pady=12);panel.load(self._system_context)
        panel.set_module_notice(self._context_panel._module_notice)
        panel.bind('<Configure>',lambda event:panel._status.configure(wraplength=max(160,event.width-24)),add='+')
        self.register_localizable(panel)
        def close():
            self.unregister_localizable(panel);dialog.destroy();self._context_editor=None
        dialog.protocol('WM_DELETE_WINDOW',close)

    def set_engineering_catalog_service(self, service):
        from ui.engineering_context_controller import EngineeringContextController
        self._engineering_context_controller=EngineeringContextController(self,service)

    def set_system_context_service(self, service: SystemContextService) -> None:
        """Attach the composed Phase 4 catalogs after initial window construction."""
        self._system_context_service = service
        if hasattr(self, "_context_panel"):
            self._context_panel.set_service(service)
        editor=getattr(self,'_context_editor',None)
        if editor is not None and editor.winfo_exists():editor.set_service(service)
        MainWindow._apply_system_context(self, self._system_context)

    def _open_assumptions(self) -> None:
        """The window of the project's calculation assumptions (one at a time)."""
        dialog = getattr(self, "_assumptions_dialog", None)
        if dialog is not None and dialog.window.winfo_exists():
            dialog.window.lift()
            return
        from ui.dialogs.calculation_assumptions_dialog import CalculationAssumptionsDialog
        self._assumptions_dialog = CalculationAssumptionsDialog(self)

    def _change_assumptions(self, assumptions) -> None:
        """The user edited the project's calculation assumptions: results are discarded and the project is dirty."""
        MainWindow._apply_assumptions(self, assumptions)
        self._mark_workspace_dirty()

    def _apply_assumptions(self, assumptions) -> None:
        """Hand the project's calculation assumptions to every page that calculates with them."""
        self._assumptions = assumptions
        for page in getattr(self, "_pages", {}).values():
            if hasattr(page, "set_assumptions"):
                page.set_assumptions(assumptions)

    def _change_system_context(self, context: SystemContext) -> None:
        MainWindow._apply_system_context(self, context)
        self._mark_workspace_dirty()

    def _apply_system_context(self, context: SystemContext) -> None:
        """Update metadata/navigation only; page inputs and results are untouched."""
        from engineering.module_registry import module_availability
        self._system_context = context
        service = getattr(self, "_system_context_service", None)
        availability = service.availability(context) if service else module_availability(context)
        host = getattr(self, "_page_host", None)
        notices = []
        for item in availability:
            if host is not None and hasattr(host, "set_page_enabled"):
                host.set_page_enabled(item.definition.code.value, item.enabled)
            if item.reason_key:
                notices.append(self._translate(item.definition.name_key) + ": " + self._translate(item.reason_key))
        if host is not None and getattr(self, '_family', None) == 'seawater':
            transfer=host._page_keys.get('transfer_pump')
            if transfer is not None:host.tab(transfer,state='hidden')
        if hasattr(self, "_context_panel"):
            self._context_panel.load(context)
            self._context_panel.set_module_notice("\n".join(notices))
        editor=getattr(self,"_context_editor",None)
        if editor is not None and editor.winfo_exists():
            editor.load(context);editor.set_module_notice("\n".join(notices))
        page = getattr(self, "_transfer_pump_page", None)
        if page is not None and hasattr(page, "set_project_context"):
            page.set_project_context(context)
        if getattr(self,'_fire_workspace',None) is not None:self._fire_workspace.observe()
        MainWindow._refresh_pipe_project_identity(self)
        MainWindow._refresh_family_notice(self)
