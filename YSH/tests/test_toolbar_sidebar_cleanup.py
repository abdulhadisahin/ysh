"""Approved Library PNGs and compact shell retain existing command safeguards."""
import hashlib
from uuid import uuid4
from tkinter import ttk

import pytest
from PIL import Image

from ui.assets import action_icon_path,action_icon_fit_mode
from ui.widgets.asset_loader import AssetImageLoader
from .test_fire_phase5cd_navigation import application,shell
from ._tk_geometry import settle_geometry

APPROVED={
    'library_materials':('boru_malzemeleri.png','742D0F8406D03A13CA9DF7EC37F10C2FF4DBE7099B3C34DCE426379087AE2C04'),
    'library_fluids':('akiskanlar.png','FEC37559C494C474ED55F53E22F44FA0D5BDA023D8AE9CC3769CE5F8F216F0CC'),
    'library_engineering_constants':('muhendislik_sabitleri.png','B21AD505E36F53C256AC8870C4DA486C48B186D06AFFADFE1477B0137935B9DD'),
    'library_standards':('standartlar.png','53915FA31D35ED648CF8682E03882A63414A9F706A038F0778FF5BD395EC1A0B'),
}


TOOLBAR_LIBRARY_FILES={
    'toolbar_materials':'btn_malzemeler.png','toolbar_fluids':'btn_akiskanlar.png',
    'toolbar_constants':'btn_sabitler.png','toolbar_standards':'btn_standartlar.png',
}
TOOLBAR_ICON_SIZE=86
TOOLBAR_SQUARE_SIZE=90


def command_buttons(commands):
    """The ribbon's command buttons, without the divider frame between Kaydet and Sil."""
    return [child for child in commands.winfo_children() if hasattr(child,'_square_size')]


def assert_compact_sidebar(window):
    for name in ('_family_selector','_family_frame','_sidebar_actions','_project_footer',
                 '_sidebar_new','_sidebar_open','_sidebar_save','_sidebar_delete','_sidebar_refresh'):
        assert not hasattr(window,name),name
    assert window._sidebar_logo.winfo_viewable()
    assert window._project_search_entry.winfo_viewable()
    visible=window._project_tree_container if window._projects_tree.get_children() else window._project_empty_state
    assert visible.winfo_viewable()
    sidebar=window._sidebar
    assert sidebar.grid_size()[1]==4
    gap=sidebar.winfo_rooty()+sidebar.winfo_height()-visible.winfo_rooty()-visible.winfo_height()
    assert 0<=gap<=20


@pytest.mark.parametrize('size',[(1100,700),(1440,900)])
@pytest.mark.parametrize('language',['tr','en'])
def test_sidebar_reflows_and_two_toolbar_groups_fit(shell,size,language):
    w=shell;root=w._root;old=w._localization.language
    try:
        w._localization.set_language(language);root.deiconify();root.geometry(f'{size[0]}x{size[1]}')
        settle_geometry(root,w._sidebar,w._toolbar_delete)
        assert_compact_sidebar(w)
        assert not hasattr(w,'_ribbon_help') and not hasattr(w,'_toolbar_about')
        # Five project commands plus the divider that sets Sil apart from Kaydet.
        assert len(command_buttons(w._ribbon_project))==5
        assert len(w._ribbon_project.winfo_children())==6
        assert len(w._ribbon_library.winfo_children())==4
        assert w._ribbon_divider.winfo_viewable()
        project_order=sorted(command_buttons(w._ribbon_project),key=lambda b:b.winfo_rootx())
        assert project_order[-1] is w._toolbar_delete
        assert project_order[-2].winfo_rootx()+project_order[-2].winfo_width()<=w._ribbon_divider.winfo_rootx()<=w._toolbar_delete.winfo_rootx()
        for commands in (w._ribbon_project,w._ribbon_library):
            group=commands._ribbon_group
            assert group.winfo_rootx()>=w._sidebar.winfo_rootx()+w._sidebar.winfo_width()
            assert group.winfo_rootx()+group.winfo_width()<=w._shell_header.winfo_rootx()+w._shell_header.winfo_width()
            for button in command_buttons(commands):
                assert button._square_size==TOOLBAR_SQUARE_SIZE
                assert button._icon_size==TOOLBAR_ICON_SIZE
                assert button._icon_only and ttk.Button.cget(button,'text')==''
                assert button.winfo_viewable() and button.cget('command')
        for button in (w._toolbar_materials,w._toolbar_fluids,w._toolbar_constants,w._toolbar_standards):
            path=action_icon_path(button._icon_name)
            assert path.name==TOOLBAR_LIBRARY_FILES[button._icon_name]
            assert action_icon_fit_mode(button._icon_name)=='canvas'
            with Image.open(path) as source:
                rendered=button._icon_image.rendered
                assert rendered.width()/rendered.height()==pytest.approx(source.width/source.height,rel=.02)
                ratio=min(TOOLBAR_ICON_SIZE/source.width,TOOLBAR_ICON_SIZE/source.height,1)
                assert (rendered.width(),rendered.height())==(
                    max(1,round(source.width*ratio)),max(1,round(source.height*ratio)))
                assert rendered.width()<=button.winfo_width()
                assert rendered.height()<=button.winfo_height()
        every=command_buttons(w._ribbon_project)+command_buttons(w._ribbon_library)
        assert len({(b._icon_image.rendered.width(),b._icon_image.rendered.height()) for b in every})==1
        buttons=list(w._ribbon_library.winfo_children())
        assert len({(b.winfo_width(),b.winfo_height(),b.winfo_rooty()) for b in buttons})==1
        assert all(a.winfo_rootx()+a.winfo_width()<=b.winfo_rootx() for a,b in zip(buttons,buttons[1:]))
        assert w._help_menu.entrycget(0,'command')
        assert w._help_menu.entrycget(0,'label')==w._translate('menu.help.about')
    finally:w._localization.set_language(old)


def test_approved_assets_are_not_edited_and_canvas_fit_keeps_full_image(shell):
    for key,(name,digest) in APPROVED.items():
        path=action_icon_path(key)
        assert path.name==name
        assert hashlib.sha256(path.read_bytes()).hexdigest().upper()==digest
        loaded=AssetImageLoader.load(shell._root,path,79,fit_mode=action_icon_fit_mode(key))
        with Image.open(path) as source:
            ratio=min(79/source.width,79/source.height,1)
            assert (loaded.rendered.width(),loaded.rendered.height())==(
                max(1,round(source.width*ratio)),max(1,round(source.height*ratio)))


@pytest.mark.parametrize('control,category',[
    ('_toolbar_materials','materials'),('_toolbar_fluids','fluids'),
    ('_toolbar_constants','constants'),('_toolbar_standards','pipe_standards')])
def test_library_buttons_use_existing_category_commands(shell,monkeypatch,control,category):
    seen=[]
    monkeypatch.setattr(shell,'_open_engineering_library',seen.append)
    getattr(shell,control).invoke()
    assert seen==[category]


def test_delete_button_preserves_no_selection_confirmation_and_dirty_guards(shell,monkeypatch):
    import ui.main_window as view
    w=shell;service=w._project_persistence_service
    infos=[];confirm=[]
    monkeypatch.setattr(view.messagebox,'showinfo',lambda *a,**k:infos.append(a))
    monkeypatch.setattr(view.messagebox,'askyesno',lambda *a,**k:confirm.append(a) or False)
    selection=w._projects_tree.selection()
    if selection:w._projects_tree.selection_remove(*selection)
    w._toolbar_delete.invoke()
    assert len(infos)==1 and not confirm
    assert w._create_project('Delete guard '+str(uuid4()),'','','fuel')
    project=w._active_project
    service.mark_dirty()
    monkeypatch.setattr(view.messagebox,'askyesnocancel',lambda *a,**k:None)
    w._toolbar_delete.invoke()
    assert service.get_project(project.id)==project and not confirm
    monkeypatch.setattr(view.messagebox,'askyesnocancel',lambda *a,**k:False)
    w._toolbar_delete.invoke()
    assert service.get_project(project.id)==project and len(confirm)==1
    monkeypatch.setattr(view.messagebox,'askyesno',lambda *a,**k:True)
    w._toolbar_delete.invoke()
    assert w._active_project is None
    assert project.id not in {p.id for p in service.get_all_projects()}


@pytest.mark.parametrize('family',['fuel','fire'])
def test_create_save_open_and_family_lock_need_no_sidebar_selector(shell,family):
    w=shell
    assert w._create_project('Compact family '+str(uuid4()),'Description','Legacy notes',family)
    project=w._active_project
    assert w._save_project()
    w._close_project();w._activate_project(project)
    assert w._family==family and w._locked_project_family()==family
    assert project.name in w._project_family_indicator['text']
    w._show_family('fire' if family=='fuel' else 'fuel')
    assert w._family==family
    assert not hasattr(w,'_family_selector')


def test_delete_confirmation_names_the_project_and_defaults_to_no(monkeypatch):
    """Sil removes the project selected in the list, so the question names it and Enter must not confirm."""
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from uuid import uuid4
    import ui.main_window as view
    from i18n.translator import Translator
    project_id=uuid4()
    tree=MagicMock()
    tree.selection.return_value=(str(project_id),)
    tree.item.return_value=('\u25cf Deneme F-76','2026-12-14 10:00')
    window=SimpleNamespace(_project_persistence_service=MagicMock(),_projects_tree=tree,_active_project=None,
        _root=object(),_translate=Translator('tr').translate)
    asked=[]
    monkeypatch.setattr(view.messagebox,'askyesno',lambda *a,**k:asked.append((a,k)) or False)
    assert view.MainWindow._delete_project(window)=='break'
    (title,message),options=asked[0]
    assert 'Deneme F-76' in message and '\u25cf' not in message
    assert 'geri alınamaz' in message
    assert options['default']=='no' and options['icon']=='warning'
    window._project_persistence_service.delete.assert_not_called()
