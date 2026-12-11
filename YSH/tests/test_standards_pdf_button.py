"""The EN 10220 / ISO 4200 button of the Pipe Design tab: a bundled PDF opened in the system viewer."""
from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from i18n.messages_en import MESSAGES as EN
from i18n.messages_tr import MESSAGES as TR
from i18n.translator import Translator
from ui import standard_documents
from ui.standard_documents import STANDARDS_PDF_NAME, open_document, standards_pdf_path
from ui.theme.spacing import MD, SM
from ui.widgets.cards import SectionHeader

ROOT = Path(__file__).resolve().parents[1]


def test_the_pdf_lives_in_the_bundled_resources_folder_of_source_and_exe(tmp_path):
    assert STANDARDS_PDF_NAME == 'EN_10220_ISO_4200.pdf'
    assert standards_pdf_path(tmp_path) == tmp_path / 'resources' / 'standards' / STANDARDS_PDF_NAME
    assert standards_pdf_path().parts[-3:] == ('resources', 'standards', STANDARDS_PDF_NAME)
    spec = (ROOT.parent / 'build' / 'ysh.spec').read_text(encoding='utf-8')
    assert '(str(application_root / "resources"), "resources")' in spec  # the whole folder goes into the exe
    assert (ROOT / 'resources' / 'standards' / 'README.txt').is_file()


def test_a_missing_file_is_reported_and_nothing_is_started(tmp_path, monkeypatch):
    started = []
    monkeypatch.setattr(os, 'startfile', started.append, raising=False)
    assert open_document(tmp_path / 'yok.pdf') == 'message.standards_pdf_missing' and started == []


def test_an_existing_file_goes_to_the_default_viewer(tmp_path, monkeypatch):
    pdf = tmp_path / STANDARDS_PDF_NAME
    pdf.write_bytes(b'%PDF-1.4\n')
    started = []
    monkeypatch.setattr(os, 'startfile', started.append, raising=False)
    assert open_document(pdf) is None and started == [str(pdf)]


def test_a_viewer_that_cannot_be_started_is_reported(tmp_path, monkeypatch):
    pdf = tmp_path / STANDARDS_PDF_NAME
    pdf.write_bytes(b'%PDF-1.4\n')

    def refuse(_path):
        raise OSError('no association')
    monkeypatch.setattr(os, 'startfile', refuse, raising=False)
    assert open_document(pdf) == 'message.standards_pdf_failed'


def test_the_page_button_opens_the_pdf_or_shows_the_reason(monkeypatch, tmp_path):
    import importlib
    import sys
    import tkinter
    from ui.pages.pipe_design_page import PipeDesignPage
    if not callable(getattr(PipeDesignPage, '_open_standards_pdf', None)) or not isinstance(PipeDesignPage, type):
        pytest.skip('Tk is replaced by a mock in this run')
    standard_documents = importlib.import_module('ui.standard_documents')  # the module the page imports (other tests reload it)
    shown, opened = [], []
    fake_box = SimpleNamespace(showwarning=lambda title, message, **options: shown.append((title, message)))
    monkeypatch.setitem(sys.modules, 'tkinter.messagebox', fake_box)
    monkeypatch.setattr(tkinter, 'messagebox', fake_box, raising=False)
    monkeypatch.setattr(standard_documents, 'standards_pdf_path', lambda root=None: tmp_path / STANDARDS_PDF_NAME)
    page = SimpleNamespace(_translate=Translator('tr').translate)
    monkeypatch.setattr(standard_documents, 'open_document', lambda path: opened.append(path))
    PipeDesignPage._open_standards_pdf(page)
    assert opened == [tmp_path / STANDARDS_PDF_NAME] and shown == []
    monkeypatch.setattr(standard_documents, 'open_document', lambda path: 'message.standards_pdf_missing')
    PipeDesignPage._open_standards_pdf(page)
    assert shown and str(tmp_path / STANDARDS_PDF_NAME) in shown[0][1] and shown[0][0] == 'EN 10220 / ISO 4200 (PDF)'


def test_the_button_sits_in_the_page_header_and_is_not_one_of_the_project_controls():
    source = (ROOT / 'ui' / 'pages' / 'pipe_design_page.py').read_text(encoding='utf-8')
    assert 'self._header.set_action(self._translate("pipe.open_standards_pdf"), self._open_standards_pdf)' in source
    assert 'self._header.set_action_text(self._translate("pipe.open_standards_pdf"))' in source  # follows the language
    assert 'self._widgets.append(self._header' not in source


def test_header_text_wraps_beside_the_button():
    if not isinstance(SectionHeader, type) or isinstance(SectionHeader.__mro__[1], type) and 'Mock' in SectionHeader.__mro__[1].__name__:
        pytest.skip('Tk is replaced by a mock in this run')

    class Label:
        def configure(self, **options):
            self.wraplength = options['wraplength']
    header = SectionHeader.__new__(SectionHeader)
    header._title, header._description = Label(), Label()
    header._action = None
    header._fit_text(SimpleNamespace(width=900))
    assert header._title.wraplength == 900 - SM
    header._action = SimpleNamespace(winfo_reqwidth=lambda: 200)
    header._fit_text(SimpleNamespace(width=900))
    assert header._title.wraplength == 900 - SM - 200 - MD == header._description.wraplength


def test_texts_exist_in_both_languages_and_name_the_file_path():
    for messages in (TR, EN):
        assert messages['pipe.open_standards_pdf'] == 'EN 10220 / ISO 4200 (PDF)'
        for key in ('message.standards_pdf_missing', 'message.standards_pdf_failed'):
            assert '{path}' in messages[key]
