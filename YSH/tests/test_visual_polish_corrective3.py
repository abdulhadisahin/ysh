"""Shared transmission and compact Fire source controls; no engineering edits."""
import pytest
from tkinter import ttk

from ui.theme.spacing import SOURCE_FIELD_WIDTH, PANEL_TRANSMISSION_FACTOR
from .test_fire_phase5cd_navigation import application, shell
from .test_ui_consistency_phase7 import review_language, descendants, assert_horizontal_bounds


@pytest.mark.parametrize('size',[(1100,700),(1440,900)])
@pytest.mark.parametrize('language',['tr','en'])
def test_compact_fire_sources_and_actions(shell,size,language):
    w=shell;root=w._root;old=w._localization.language
    try:
        review_language(w,language);root.deiconify();root.geometry(f'{size[0]}x{size[1]}')
        w._show_family('fire',dirty=False);root.update()
        for kind in ('foam','hw'):
            page=w._fire_workspace;viewport=page.host._page_keys[kind]
            page.host.select(viewport);root.update();view=page.views[kind]
            library=view.library_panel
            if not library.details.expanded:library.details.toggle()
            root.update()
            for box in library.boxes.values():
                assert box.winfo_viewable()
                assert int(box.cget('width'))==SOURCE_FIELD_WIDTH
                assert box.winfo_width()==box.winfo_reqwidth()
            if kind=='hw':
                # Service / pipe-link choices were removed from the Hazen-Williams page.
                assert not view.link.winfo_ismapped()
            assert_horizontal_bounds(descendants(view),viewport.canvas)
        padding=ttk.Style(root).lookup('Compact.Fire.Secondary.TButton','padding')
        assert tuple(map(int,root.tk.splitlist(padding)))==(8,4)
    finally:w._localization.set_language(old)
