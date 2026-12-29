"""Native save dialog for a frozen editable Word report."""
from tkinter import filedialog,messagebox
from engineering.snapshots.models import CalculationSnapshot


def save_snapshot_word(parent, snapshot: CalculationSnapshot | None, *, translate=None):
    from i18n.translator import Translator
    tr=translate or getattr(parent,'_translate',None) or getattr(parent,'tr',None) or Translator('tr').translate
    language=getattr(getattr(tr,'__self__',None),'language','tr')
    if snapshot is None:
        messagebox.showinfo(tr('word.export_title'),tr('report.no_snapshot'),parent=parent);return
    try:
        from reporting.models import adapt_snapshot
        from reporting.word_export import default_word_filename,export_word
        report=adapt_snapshot(snapshot,language)
        filename=filedialog.asksaveasfilename(parent=parent,title=tr('word.export_title'),defaultextension='.docx',
            filetypes=[('Word document','*.docx')],initialfile=default_word_filename(report))
        if not filename:return
        path=export_word(report,filename)
    except Exception:
        messagebox.showerror(tr('word.export_title'),tr('word.export_error'),parent=parent);return
    messagebox.showinfo(tr('word.export_title'),tr('word.export_success',path=path),parent=parent)


def save_combined_word(parent, stages, *, project_name=None, system_family=None, translate=None):
    """Save one Word report holding every current calculation of the four tabs."""
    import logging
    from datetime import datetime
    from i18n.translator import Translator
    tr=translate or getattr(parent,'_translate',None) or getattr(parent,'tr',None) or Translator('tr').translate
    language=getattr(getattr(tr,'__self__',None),'language','tr')
    stages=tuple(stages)
    included=sum(1 for entry in stages if entry.report is not None)
    if not included:
        messagebox.showinfo(tr('word.export_title'),tr('word.combined.none'),parent=parent);return
    try:
        from reporting.word_export import default_combined_filename,export_combined_word
        now=datetime.now()
        filename=filedialog.asksaveasfilename(parent=parent,title=tr('word.export_title'),defaultextension='.docx',
            filetypes=[('Word document','*.docx')],
            initialfile=default_combined_filename(project_name,now,tr('word.combined.file')))
        if not filename:return
        path=export_combined_word(stages,language,filename,project_name=project_name,system_family=system_family,created_at=now)
    except Exception:
        logging.getLogger(__name__).exception('Combined Word report export failed')
        messagebox.showerror(tr('word.export_title'),tr('word.export_error'),parent=parent);return
    message=tr('word.combined.success',path=path,included=included,total=len(stages))
    left_out=', '.join(f'{entry.tab} / {entry.stage}' for entry in stages if entry.report is None)
    if left_out:message+=tr('word.combined.left_out',names=left_out)
    messagebox.showinfo(tr('word.export_title'),message,parent=parent)
