"""Collision-safe editable DOCX export from the frozen report model."""
from pathlib import Path
import re


def _safe_name(name):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]','_',name).strip(" ._")


def default_word_filename(report):
    project=report.project_name or "Proje"
    return _safe_name(f"D243_{project}_{report.module}_{report.created_at.astimezone():%Y%m%d}")+'.docx'


def default_combined_filename(project_name, created_at, label="Birlesik_Hesap_Raporu"):
    return _safe_name(f"D243_{project_name or 'Proje'}_{label}_{created_at:%Y%m%d}")+'.docx'


def _write_unique(data, output):
    target=Path(output)
    if target.suffix.lower()!='.docx':target=target.with_suffix('.docx')
    for index in range(10000):
        candidate=target if not index else target.with_name(f"{target.stem}_{index}{target.suffix}")
        try:stream=candidate.open('xb')
        except FileExistsError:continue
        try:
            with stream:stream.write(data)
        except BaseException:
            candidate.unlink(missing_ok=True);raise
        return candidate
    raise FileExistsError('Word report name collision limit reached')


def export_word(report, output):
    from reporting.word_renderer import render_word
    return _write_unique(render_word(report),output)


def export_combined_word(stages, language, output, *, project_name=None, system_family=None, created_at=None):
    from reporting.word_renderer import render_combined_word
    return _write_unique(render_combined_word(stages,language,project_name=project_name,system_family=system_family,created_at=created_at),output)
