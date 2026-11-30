"""Opening the library at a category hidden for the project family must not crash."""
from types import SimpleNamespace
import tkinter as tk

from i18n.translator import Translator
from services.engineering_library_service import EngineeringLibraryService
from ui.dialogs.engineering_library_workspace import EngineeringLibraryWorkspace


def test_corrosion_in_a_fuel_project_opens_with_show_all(library_database):
    service = EngineeringLibraryService(library_database)
    root = tk.Tk()
    root.withdraw()
    window = None
    owner = SimpleNamespace(register_localizable=lambda _: None, unregister_localizable=lambda _: None)
    try:
        window = EngineeringLibraryWorkspace(root, service, Translator('tr').translate, owner,
                                             'corrosion', family='fuel')
        assert window._controller.category == 'corrosion'
        assert window._show_all.get()
        assert window._navigation.selection() == ('corrosion',)
    finally:
        if window is not None:
            window.destroy()
        root.destroy()
