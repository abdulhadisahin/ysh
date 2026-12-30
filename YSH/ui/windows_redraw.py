"""Stop Windows from repainting a whole window at every size change.

Tk registers its window classes with CS_HREDRAW and CS_VREDRAW: whenever a window or a frame changes size, Windows throws its
picture away and every label, box and button inside is drawn again (about 1 ms each, a third of a second for one step of a
window resize). Tk widgets already redraw themselves when their own size changes, so the flags only cost time.
"""
from __future__ import annotations

import logging
import tkinter as tk

GCL_STYLE = -26
CS_VREDRAW, CS_HREDRAW = 0x0001, 0x0002


def keep_picture_on_resize(root: tk.Misc) -> bool:
    """Clear the two flags for this program's Tk windows, open ones and later ones; False where it does not apply."""
    try:
        if root.tk.call("tk", "windowingsystem") != "win32":
            return False
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.GetClassLongW.argtypes = [wintypes.HWND, ctypes.c_int]
        user32.GetClassLongW.restype = wintypes.DWORD
        user32.SetClassLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
        user32.SetClassLongW.restype = wintypes.DWORD
        root.update_idletasks()
        for handle in (int(root.wm_frame(), 16), root.winfo_id()):  # TkTopLevel (the outer window) and TkChild (all the rest)
            if handle:
                style = user32.GetClassLongW(handle, GCL_STYLE)
                user32.SetClassLongW(handle, GCL_STYLE, style & ~(CS_HREDRAW | CS_VREDRAW))
        return True
    except Exception:  # noqa: BLE001  (only speed is lost)
        logging.getLogger(__name__).info("The window classes were left as Tk made them.", exc_info=True)
        return False
