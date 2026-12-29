"""Wall-thickness selection card: the nearest standard values, "use recommended" or "manual", and the final pick.

A dumb view. The page works out the options, validates the choice and hands over a finished ``WallPanelView``
(every string already localized and formatted); the card only draws it and reports the user's actions.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk

from ui.theme.spacing import MD, SM
from ui.widgets.cards import SurfaceCard
from ui.widgets.numeric_input import numeric_entry

RECOMMENDED = 'RECOMMENDED'
MANUAL = 'MANUAL'


@dataclass(frozen=True, slots=True)
class WallRowView:
    """One listed standard wall, ready to draw."""
    wall_mm: float
    wall_text: str
    inside_text: str
    margin_text: str
    note_text: str


@dataclass(frozen=True, slots=True)
class WallPanelView:
    """Everything the card shows; ``message_kind`` is '', 'info', 'warning' or 'error'."""
    minimum_text: str
    basis_text: str = ''
    rows: tuple[WallRowView, ...] = ()
    empty_text: str = ''
    suggestion_text: str = ''
    suggestion_button: str = ''
    mode: str = RECOMMENDED
    manual_text: str = ''
    selected_text: str = ''
    selected_label_key: str = 'wall.choice.selected'
    detail_text: str = ''
    message_text: str = ''
    message_kind: str = ''


class WallSelectionPanel(SurfaceCard):
    """White decision card under the wall result: pick a listed value or type one."""

    def __init__(self, parent: tk.Misc, translate: Callable[..., str], *,
                 on_mode: Callable[[str], None], on_apply: Callable[[str], None],
                 on_pick: Callable[[float], None], on_suggestion: Callable[[], None]) -> None:
        super().__init__(parent, translate('wall.choice.title'), style='PipeInputCard.TFrame',
                         title_style='PipeInputCardTitle.TLabel', content_style='PipeInputCardContent.TFrame',
                         accent_style='PipeResultAccent.TFrame', padding=(10, 8))
        self._t = translate
        self._on_mode, self._on_apply, self._on_pick = on_mode, on_apply, on_pick
        self.mode = tk.StringVar(value=RECOMMENDED)
        self.manual = tk.StringVar()
        self._minimum = tk.StringVar(value='—')
        self._selected = tk.StringVar(value='')
        self._detail = tk.StringVar(value='')
        self._row_widgets: list[tk.Misc] = []
        self._enabled = True
        self._manual_mode = False
        body = self.content
        body.columnconfigure(1, weight=1)

        self._minimum_label = ttk.Label(body, text=translate('wall.choice.minimum'), style='PipeField.TLabel')
        self._minimum_label.grid(row=0, column=0, sticky='w')
        self._minimum_value = ttk.Label(body, textvariable=self._minimum, style='PipeInputValue.TLabel')
        self._minimum_value.grid(row=0, column=1, sticky='w', padx=(MD, 0))
        self._basis = ttk.Label(body, text='', style='PipeInfo.TLabel', wraplength=420)
        self._basis.grid(row=1, column=0, columnspan=2, sticky='w', pady=(SM, 0))

        self._table = ttk.Frame(body, style='PipeInputCardContent.TFrame')
        self._table.grid(row=2, column=0, columnspan=2, sticky='w', pady=(MD, 0))
        self._empty = ttk.Label(body, text='', style='PipeSourceWarning.TLabel', wraplength=420)
        self._empty.grid(row=3, column=0, columnspan=2, sticky='w', pady=(SM, 0))

        self._suggestion = ttk.Frame(body, style='PipeInputCardContent.TFrame')
        self._suggestion.grid(row=4, column=0, columnspan=2, sticky='w', pady=(SM, 0))
        self._suggestion_label = ttk.Label(self._suggestion, style='PipeField.TLabel')
        self._suggestion_label.grid(row=0, column=0, sticky='w')
        self._suggestion_button = ttk.Button(self._suggestion, style='PipeSecondary.TButton', command=on_suggestion)
        self._suggestion_button.grid(row=0, column=1, sticky='w', padx=(MD, 0))

        choice = ttk.Frame(body, style='PipeInputCardContent.TFrame')
        choice.grid(row=5, column=0, columnspan=2, sticky='w', pady=(MD, 0))
        self._recommended_button = ttk.Radiobutton(choice, text=translate('wall.choice.mode_recommended'),
            value=RECOMMENDED, variable=self.mode, style='PipeChoice.TRadiobutton',
            command=lambda: self._on_mode(RECOMMENDED))
        self._recommended_button.grid(row=0, column=0, columnspan=4, sticky='w')
        self._manual_button = ttk.Radiobutton(choice, text=translate('wall.choice.mode_manual'),
            value=MANUAL, variable=self.mode, style='PipeChoice.TRadiobutton',
            command=lambda: self._on_mode(MANUAL))
        self._manual_button.grid(row=1, column=0, sticky='w', pady=(SM, 0))
        self._entry = numeric_entry(choice, textvariable=self.manual, style='Pipe.TEntry')
        self._entry.grid(row=1, column=1, sticky='w', padx=(SM, 0), pady=(SM, 0))
        self._entry.bind('<Return>', lambda _event: self._apply())
        ttk.Label(choice, text='mm', style='PipeUnit.TLabel').grid(row=1, column=2, sticky='w', padx=(SM, 0), pady=(SM, 0))
        self._apply_button = ttk.Button(choice, text=translate('wall.choice.apply'), style='PipeSecondary.TButton',
                                        command=self._apply)
        self._apply_button.grid(row=1, column=3, sticky='w', padx=(MD, 0), pady=(SM, 0))

        self._selected_key = 'wall.choice.selected'
        self._selected_label = ttk.Label(body, text=translate(self._selected_key), style='PipeField.TLabel')
        self._selected_label.grid(row=6, column=0, sticky='w', pady=(MD, 0))
        self._selected_value = ttk.Label(body, textvariable=self._selected, style='PipeInputValue.TLabel')
        self._selected_value.grid(row=6, column=1, sticky='w', padx=(MD, 0), pady=(MD, 0))
        self._detail_label = ttk.Label(body, textvariable=self._detail, style='PipeUnit.TLabel', wraplength=420)
        self._detail_label.grid(row=7, column=0, columnspan=2, sticky='w')
        self._message = ttk.Label(body, text='', style='PipeInfo.TLabel', wraplength=420)
        self._message.grid(row=8, column=0, columnspan=2, sticky='w', pady=(SM, 0))
        self.bind('<Configure>', self._wrap, add='+')

    def _apply(self) -> None:
        self._on_apply(self.manual.get())

    def _wrap(self, event: tk.Event) -> None:
        width = max(240, event.width - 40)
        for label in (self._basis, self._empty, self._detail_label, self._message):
            label.configure(wraplength=width)

    def set_enabled(self, enabled: bool) -> None:
        """Follow the workspace: a disabled project keeps every control of the card disabled."""
        self._enabled = enabled
        self._sync_states()

    def _sync_states(self) -> None:
        base = 'normal' if self._enabled else 'disabled'
        manual = 'normal' if self._enabled and self._manual_mode else 'disabled'
        for button in (self._recommended_button, self._manual_button, self._suggestion_button):
            button.configure(state=base)
        self._entry.configure(state=manual)
        self._apply_button.configure(state=manual)

    def manual_text(self) -> str:
        """The text currently typed in the manual field."""
        return self.manual.get()

    def refresh_texts(self) -> None:
        """Re-translate the fixed labels; the page redraws the data through ``render``."""
        self.set_title(self._t('wall.choice.title'))
        self._minimum_label.configure(text=self._t('wall.choice.minimum'))
        self._recommended_button.configure(text=self._t('wall.choice.mode_recommended'))
        self._manual_button.configure(text=self._t('wall.choice.mode_manual'))
        self._apply_button.configure(text=self._t('wall.choice.apply'))
        self._selected_label.configure(text=self._t(self._selected_key))

    def render(self, view: WallPanelView) -> None:
        """Draw one view; user-typed text is only replaced when the page supplies new manual text."""
        self._minimum.set(view.minimum_text)
        self._basis.configure(text=view.basis_text)
        (self._basis.grid if view.basis_text else self._basis.grid_remove)()
        for widget in self._row_widgets:
            widget.destroy()
        self._row_widgets = []
        heads = ('wall.choice.col.wall', 'wall.choice.col.inside', 'wall.choice.col.margin', 'wall.choice.col.note')
        if view.rows:
            for column, key in enumerate(heads):
                head = ttk.Label(self._table, text=self._t(key), style='PipeUnit.TLabel')
                head.grid(row=0, column=column, sticky='w', padx=(0, MD))
                self._row_widgets.append(head)
            for index, row in enumerate(view.rows, start=1):
                for column, text in enumerate((row.wall_text, row.inside_text, row.margin_text, row.note_text)):
                    cell = ttk.Label(self._table, text=text, cursor='hand2',
                                     style='PipeInputValue.TLabel' if column == 0 else 'PipeField.TLabel')
                    cell.grid(row=index, column=column, sticky='w', padx=(0, MD), pady=1)
                    cell.bind('<Button-1>', lambda _event, wall=row.wall_mm: self._on_pick(wall))
                    self._row_widgets.append(cell)
        # an emptied frame keeps its old height, so a table without rows is taken out of the card
        (self._table.grid if view.rows else self._table.grid_remove)()
        self._suggestion_label.configure(text=view.suggestion_text)
        self._suggestion_button.configure(text=view.suggestion_button)
        (self._suggestion.grid if view.suggestion_text else self._suggestion.grid_remove)()
        self._empty.configure(text=view.empty_text)
        (self._empty.grid if view.empty_text else self._empty.grid_remove)()
        self.mode.set(view.mode)
        self.manual.set(view.manual_text)
        self._manual_mode = view.mode == MANUAL
        self._sync_states()
        self._selected.set(view.selected_text)
        self._selected_key = view.selected_label_key
        self._selected_label.configure(text=self._t(self._selected_key))
        self._detail.set(view.detail_text)
        style = {'error': 'PipeError.TLabel', 'warning': 'PipeSourceWarning.TLabel'}.get(view.message_kind, 'PipeInfo.TLabel')
        self._message.configure(text=view.message_text, style=style)
        (self._message.grid if view.message_text else self._message.grid_remove)()
