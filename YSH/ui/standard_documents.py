"""Bundled reference PDFs that the pages open in the computer's own PDF viewer."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from paths import ApplicationPaths

STANDARDS_PDF_NAME = "EN_10220_ISO_4200.pdf"


def standards_pdf_path(resource_root: Path | None = None) -> Path:
    """Where the EN 10220 / ISO 4200 PDF lives, in the source tree and in the packaged application."""
    root = resource_root or ApplicationPaths().resource_root
    return root / "resources" / "standards" / STANDARDS_PDF_NAME


def open_document(path: Path) -> str | None:
    """Open a file with the system viewer; None when it was handed over, else the message key of the problem."""
    if not path.is_file():
        return "message.standards_pdf_missing"
    try:
        if hasattr(os, "startfile"):
            os.startfile(str(path))  # Windows: the default PDF viewer
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])
    except OSError:
        return "message.standards_pdf_failed"
    return None
