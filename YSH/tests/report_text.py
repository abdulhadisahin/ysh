"""Plain text of a rendered Word report (paragraphs and table cells in document order)."""
from io import BytesIO

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph

from reporting.word_renderer import render_word


def docx_text(data: bytes) -> str:
    """Return the visible body text of a .docx file, tables included."""
    document = Document(BytesIO(data))
    parts = []
    for child in document.element.body.iterchildren():
        if child.tag.endswith('}p'):
            parts.append(Paragraph(child, document).text)
        elif child.tag.endswith('}tbl'):
            for row in Table(child, document).rows:
                parts.extend(cell.text for cell in row.cells)
    return '\n'.join(parts)


def word_text(report) -> str:
    """Render the report to Word and return its text."""
    return docx_text(render_word(report))
