"""Wall-thickness selection behaviour of the Pipe Design page.

After the minimum wall is calculated, the page lists the nearest standard walls that are not below it. The
user either keeps the recommended (thinnest adequate) wall or types a manual one; the final wall is what is
published to the hydraulic pages and what the report shows. Engineering rules live in
``engineering.pipe_design.wall_selection``; this controller only connects them to the page, which owns the
inputs, the wall result and the publication chain.
"""
from __future__ import annotations

from engineering.input_parsing import parse_engineering_float
from engineering.pipe_design.selection import actual_velocity
from engineering.pipe_design.wall_selection import MANUAL, MODES, RECOMMENDED, WallChoice, WallOptions, choose_wall
from engineering.pipe_design.wall_standards import cuni_pipe, is_cuni10, nearest_cuni_pipe
from engineering.validation import ValidationError, ValidationIssue
from ui.formatting import format_input_number, format_user_number
from ui.widgets.wall_selection_panel import WallPanelView, WallRowView, WallSelectionPanel

_SAME_WALL_MM = 1e-6
_PANEL_COLUMNS = 4


class WallChoiceController:
    """State, validation and publication of the final wall for one ``PipeDesignPage``."""

    def __init__(self, page) -> None:
        self._page = page
        self.panel: WallSelectionPanel | None = None
        self.panel_row = 3
        self.reset()

    # ----- state ---------------------------------------------------------------------------------
    def reset(self) -> None:
        """Forget the options and the applied choice (page cleared)."""
        self.options: WallOptions | None = None
        self.choice: WallChoice | None = None
        self.mode = RECOMMENDED       # applied choice (kept across recalculations)
        self.manual_mm: float | None = None  # applied manual value
        self.ui_mode = RECOMMENDED    # radio button as it shows now (manual may be typed but not applied yet)
        self.notice = ''
        self.error = ''

    def invalidate(self) -> None:
        """The wall result is gone: drop what was derived from it, keep the user's preference."""
        self.options = None
        self.choice = None
        self.notice = self.error = ''
        self.render()

    def export(self) -> dict[str, object]:
        return {'wall_options': self.options.to_dict() if self.options else None,
                'wall_choice': self.choice.to_dict() if self.choice else None,
                'wall_choice_mode': self.mode, 'wall_manual_mm': self.manual_mm}

    def load(self, state: dict[str, object]) -> None:
        """Restore the saved options and preference; projects saved before this feature get options computed."""
        self.reset()
        saved = state.get('wall_options')
        try:
            self.options = WallOptions.from_dict(saved) if isinstance(saved, dict) else None
        except (KeyError, TypeError, ValueError):
            self.options = None
        mode = state.get('wall_choice_mode')
        self.mode = mode if mode in MODES else RECOMMENDED
        manual = state.get('wall_manual_mm')
        self.manual_mm = float(manual) if isinstance(manual, (int, float)) and not isinstance(manual, bool) else None
        if self.options is None and self._page._wall_result:
            self.options = self._compute_options()
        self.ui_mode = self.mode
        self._resolve()
        self.notice = ''

    def prepare(self) -> None:
        """After a wall calculation: options, final wall and frozen trace, before anything is published."""
        self.notice = self.error = ''
        self.options = self._compute_options()
        self.ui_mode = self.mode
        self._resolve()
        self._sync_trace()

    # ----- engineering glue ------------------------------------------------------------------------
    def _designation(self) -> str | None:
        """Designation of the selected library material (``None`` for a manual strength)."""
        page = self._page
        if not page._using_library_source():
            return None
        material_id = page._material_ids.get(page._material.get())
        if material_id is None:
            return None
        try:
            return page._service.get_material(material_id).designation
        except (LookupError, ValueError, ValidationError):
            return None

    def _compute_options(self) -> WallOptions | None:
        """Nearest adequate standard walls for the current wall result and entered outside diameter."""
        page = self._page
        if not page._wall_result:
            return None
        try:
            return page._service.wall_options(
                page._wall_result['final_wall_thickness_mm'], page._number('da'),
                standard_code=page._selected_pipe_standard_code(), designation=self._designation(),
                family=getattr(page, '_wall_project_family', lambda: None)(),
                design_pressure_bar=page._number('pc'))
        except (ValidationError, ValueError, LookupError, KeyError):
            return None

    def _resolve(self) -> None:
        """Turn the applied preference into the final wall; an invalid manual value reverts to recommended."""
        if self.options is None:
            self.choice = None
            return
        try:
            self.choice = choose_wall(self.options, self.mode, self.manual_mm)
        except ValidationError:
            self.mode, self.manual_mm, self.ui_mode = RECOMMENDED, None, RECOMMENDED
            self.notice = self._page._t('wall.choice.manual_reset')
            self.choice = choose_wall(self.options, RECOMMENDED)

    def calculation_result(self):
        """The cached wall calculation result (rebuilt from saved state after a load)."""
        from engineering.pipe_design.models import PipeDesignCalculationResult, WallThicknessResult
        page = self._page
        cached = getattr(page, '_wall_formula_result', None)
        if cached is None or cached.wall_thickness is None or cached.wall_thickness.to_dict() != page._wall_result:
            cached = PipeDesignCalculationResult(wall_thickness=WallThicknessResult.from_dict(page._wall_result))
            cached.trace['allowable_stress_rule'] = getattr(page, '_wall_stress_basis', {})
            cached.trace['wall_standard'] = getattr(page, '_wall_standard_basis', {})
            page._wall_formula_result = cached
        return cached

    def _sync_trace(self) -> None:
        """Freeze the choice into the calculation result, so the snapshot and the report carry it."""
        if not self._page._wall_result:
            return
        trace = self.calculation_result().trace
        choice = self.choice
        if choice is None:
            trace.pop('wall_choice', None)
            return
        frozen = {'wall_choice_mode': choice.mode}
        if choice.mode == MANUAL and not choice.listed:
            frozen['wall_choice_note'] = 'wall.choice.report_unlisted'
        trace['wall_choice'] = frozen

    # ----- user actions --------------------------------------------------------------------------
    def on_mode(self, mode: str) -> None:
        """"Use recommended" applies at once; "Manual" only opens the entry (the value is applied explicitly)."""
        if self.options is None or mode not in MODES:
            return
        self.notice = self.error = ''
        self.ui_mode = mode
        if mode == RECOMMENDED:
            self.mode, self.manual_mm = RECOMMENDED, None
            self._resolve()
            self._publish()
            return
        start = self.manual_mm if self.manual_mm is not None else (
            self.choice.wall_mm if self.choice else self.options.options[0].wall_mm if self.options.options else None)
        self.render(manual_text='' if start is None else format_input_number(start))

    def on_pick(self, wall_mm: float) -> None:
        """Clicking a listed value copies it into the manual entry (still applied with "Apply")."""
        if self.options is None:
            return
        self.error = ''
        self.ui_mode = MANUAL
        self.render(manual_text=format_input_number(wall_mm))

    def on_apply(self, text: str) -> None:
        """Validate the typed wall against the minimum and the outside diameter, then make it final."""
        if self.options is None:
            return
        self.notice = ''
        try:
            value = parse_engineering_float(text, field_name='wall', field_key='field.wall_thickness')
            choose_wall(self.options, MANUAL, value)
        except ValidationError as error:
            issue = error.issue
            if issue.code == 'wall_below_minimum':
                issue = ValidationIssue(issue.code, issue.field_key, {'minimum': format_user_number(issue.params['minimum'])})
            from i18n.validation import render_validation_issue
            self.error = render_validation_issue(issue, self._page._translator_proxy())
            self.ui_mode = MANUAL
            self.render(manual_text=text)
            return
        self.error = ''
        self.mode, self.manual_mm, self.ui_mode = MANUAL, value, MANUAL
        self._resolve()
        self._publish()

    def _publish(self) -> None:
        """A changed final wall: republish the pipe selection (downstream links turn stale) and record a snapshot."""
        page = self._page
        if not page._wall_result:
            return
        self._sync_trace()
        page._notify_pipe_selection()
        page._update_wall_summary()
        page._refresh_formula_panel()
        choice = self.choice
        if choice is not None:
            page._message.set(page._t('wall.choice.applied', value=format_user_number(choice.wall_mm),
                                      mode=page._t('wall.choice.mode_' + choice.mode.lower())))
        self.render()
        from services.snapshot_events import notify_success
        notify_success(page, 'wall', self.calculation_result(), selection=getattr(page, '_formula_selection', None))
        page._mark_dirty()

    def _cuni_size(self):
        """The CuNi10Fe size to offer when the entered outside diameter is not one (a steel size, usually), else None."""
        page = self._page
        designation = self._designation()
        if designation is None or not is_cuni10(designation):
            return None
        try:
            outside = page._number('da')
            sizes = page._service.pipe_sizes_for(page._selected_pipe_standard_code())
        except (ValidationError, ValueError, LookupError):
            return None
        if cuni_pipe(outside) is not None:
            return None
        nominal = next((size.nominal_diameter for size in sizes if abs(size.outside_diameter_mm - outside) <= 0.05), None)
        return nearest_cuni_pipe(outside, nominal)

    def use_cuni_size(self) -> None:
        """The offered CuNi10Fe outside diameter replaces the entered one and the wall is calculated again."""
        size = self._cuni_size()
        if size is not None:
            self._page._fields['da'].set(format_input_number(size[1]))
            self._page._calculate_wall()

    # ----- view ----------------------------------------------------------------------------------
    def build_panel(self, parent) -> WallSelectionPanel:
        """Create the card (hidden until a wall is calculated) in the wall form."""
        self.panel = WallSelectionPanel(parent, self._page._translate, on_mode=self.on_mode,
                                        on_apply=self.on_apply, on_pick=self.on_pick,
                                        on_suggestion=self.use_cuni_size)
        self.panel.grid(row=self.panel_row, column=0, columnspan=_PANEL_COLUMNS, sticky='ew', pady=(12, 0))
        self.panel.grid_remove()
        return self.panel

    def move_panel(self, row: int, pad: int) -> None:
        """Move the card to a grid row (the wall workspace reflows); a hidden card stays hidden."""
        self.panel_row = row
        if self.panel is not None and self.panel.winfo_manager():
            self.panel.grid_configure(row=row, column=0, columnspan=_PANEL_COLUMNS, sticky='ew', padx=0, pady=(pad, 0))

    def _velocity(self, inside_mm: float) -> tuple[str, str]:
        """(actual-velocity text, warning) from the diameter-stage flow and design velocity, when entered."""
        page = self._page
        try:
            flow, design = page._number('q'), page._number('v')
            actual = actual_velocity(flow, inside_mm)
        except (ValidationError, ValueError):
            return '', ''
        text = f"{page._t('wall.choice.velocity')}: {format_user_number(actual)} m/s"
        warning = (page._t('wall.choice.velocity_exceeds', actual=format_user_number(actual),
                           design=format_user_number(design)) if actual > design * (1 + 1e-9) else '')
        return text, warning

    def render(self, manual_text: str | None = None) -> None:
        """Draw the card from the current state; hidden while there is no wall result."""
        panel, page = self.panel, self._page
        if panel is None:
            return
        options, choice = self.options, self.choice
        if not page._wall_result or options is None:
            panel.grid_remove()
            return
        t, fmt = page._t, format_user_number
        rows = []
        for index, option in enumerate(options.options):
            tags = []
            if index == 0:
                tags.append(t('wall.choice.tag_recommended'))
            if choice is not None and abs(option.wall_mm - choice.wall_mm) <= _SAME_WALL_MM:
                tags.append(t('wall.choice.tag_selected'))
            if option.standard:
                tags.append(option.standard)
            rows.append(WallRowView(option.wall_mm, fmt(option.wall_mm), fmt(option.inside_diameter_mm),
                                    fmt(max(0.0, option.margin_mm)), ' · '.join(tags)))
        messages: list[tuple[str, str]] = []
        if self.error:
            messages.append(('error', self.error))
        if self.notice:
            messages.append(('warning', self.notice))
        detail = ''
        if choice is not None:
            velocity, warning = self._velocity(choice.inside_diameter_mm)
            detail = ' · '.join(part for part in (
                f"{t('wall.choice.inside')}: {fmt(choice.inside_diameter_mm)} mm",
                t('wall.choice.mode_' + choice.mode.lower()), velocity) if part)
            if warning:
                messages.append(('warning', warning))
            if choice.mode == MANUAL and not choice.listed:
                messages.append(('warning', t('wall.choice.unlisted')))
        elif not rows:
            detail = t('wall.choice.minimum_handed_over', value=fmt(options.minimum_mm))
        size = self._cuni_size()
        kind = 'error' if any(k == 'error' for k, _ in messages) else 'warning' if messages else ''
        view = WallPanelView(
            minimum_text=f"{fmt(options.minimum_mm)} mm",
            basis_text=(t('wall.choice.floor_governs', value=fmt(options.floor_mm)) if options.floor_governs
                        else t('wall.choice.floor_unknown') if options.floor_mm is None else ''),
            rows=tuple(rows), empty_text='' if rows else t('wall.choice.none'),
            suggestion_text='' if size is None else t('wall.choice.cuni_size', dn=size[0], value=format_input_number(size[1])),
            suggestion_button='' if size is None else t('wall.choice.cuni_size_use', value=format_input_number(size[1])),
            mode=self.ui_mode, manual_text=panel.manual_text() if manual_text is None else manual_text,
            selected_text=f"{fmt(choice.wall_mm)} mm" if choice is not None else t('wall.choice.not_selected'),
            selected_label_key='wall.choice.selected_manual' if choice is not None and choice.mode == MANUAL else 'wall.choice.selected',
            detail_text=detail, message_text='\n'.join(text for _, text in messages), message_kind=kind)
        panel.grid(row=self.panel_row, column=0, columnspan=_PANEL_COLUMNS, sticky='ew', pady=(12, 0))
        panel.render(view)
