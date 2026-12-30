"""Editable Word report renderer consuming only an immutable EngineeringReport."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from urllib.parse import urlparse

from reporting.equations import MATHTEXT_LINES, localize_symbols, localized_mathtext
from reporting.word_presentation import ReportLanguage, basis_explanations, USER_SOURCE_KEYS

SOURCE_LABEL = "Kaynak / doğrulama"
NAVY = "102B46"
CYAN = "1766C4"
GOLD = "F2B705"
GOLD_SOFT = "FFF8DC"


_INTERNAL_ID=re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")  # a stored identity, never for a reader

def _cell_shading(cell, fill: str) -> None:
    props = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd"); shading.set(qn("w:fill"), fill); props.append(shading)


def _repeat_header(row) -> None:
    props = row._tr.get_or_add_trPr(); marker = OxmlElement("w:tblHeader"); marker.set(qn("w:val"), "true"); props.append(marker)


def _no_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def _page_field(paragraph, instruction: str) -> None:
    run = paragraph.add_run(); begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    text = OxmlElement("w:instrText"); text.set(qn("xml:space"), "preserve"); text.text = instruction
    separate = OxmlElement("w:fldChar"); separate.set(qn("w:fldCharType"), "separate")
    value = OxmlElement("w:t"); value.text = "1"
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    for item in (begin, text, separate, value, end): run._r.append(item)


class Sym(str):
    """A symbol cell: written with real subscript runs (language set by render_word)."""
    language = "tr"


class Link(tuple):
    """A cell with text and a clickable link; only the host name is printed, never the long address."""
    def __new__(cls, text, url): return super().__new__(cls, (text, url))


def _add_hyperlink(paragraph, url):
    """Append a short clickable host label; the full address is the link target."""
    host = (urlparse(url).hostname or url).removeprefix("www.")
    link = OxmlElement("w:hyperlink"); link.set(qn("r:id"), paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True))
    run = OxmlElement("w:r"); props = OxmlElement("w:rPr")
    color = OxmlElement("w:color"); color.set(qn("w:val"), "0563C1")
    underline = OxmlElement("w:u"); underline.set(qn("w:val"), "single")
    size = OxmlElement("w:sz"); size.set(qn("w:val"), "16")
    for node in (color, size, underline): props.append(node)
    text = OxmlElement("w:t"); text.text = host
    run.append(props); run.append(text); link.append(run); paragraph._p.append(link)


def _symbol(value: str) -> str:
    return Sym(value) if value else value


def _write_runs(paragraph, text, language, size=None, bold=False):
    from reporting.word_presentation import symbol_segments
    for part, sub in symbol_segments(text, language):
        run = paragraph.add_run(part)
        if sub: run.font.subscript = True
        if size: run.font.size = Pt(size)
        if bold: run.bold = True


WIDTHS = {2: (6.5, 10.5), 3: (3.2, 8.3, 5.5), 4: (6.6, 2.4, 4.2, 3.8), 5: (4.8, 2.0, 2.8, 2.0, 5.4)}


def _fix_widths(table, widths):
    layout = OxmlElement("w:tblLayout"); layout.set(qn("w:type"), "fixed"); table._tbl.tblPr.append(layout)
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = Cm(width)


def _table(document, headers, rows, widths=None, language="tr", highlight_first=False):
    table = document.add_table(rows=1, cols=len(headers)); table.style = "Table Grid"
    table.autofit = True; _repeat_header(table.rows[0])
    borders=OxmlElement("w:tblBorders")
    for edge in ("top","left","bottom","right","insideH","insideV"):
        item=OxmlElement("w:"+edge);item.set(qn("w:val"),"single");item.set(qn("w:sz"),"4");item.set(qn("w:color"),"D9D9D9");borders.append(item)
    table._tbl.tblPr.append(borders)
    def pad(cell):
        margins=OxmlElement("w:tcMar")
        for side,value in (("top","90"),("left","110"),("bottom","90"),("right","110")):
            node=OxmlElement("w:"+side);node.set(qn("w:w"),value);node.set(qn("w:type"),"dxa");margins.append(node)
        cell._tc.get_or_add_tcPr().append(margins)
    for index, title in enumerate(headers):
        cell = table.rows[0].cells[index]; cell.text = str(title); _cell_shading(cell, NAVY)
        pad(cell)
        for run in cell.paragraphs[0].runs: run.bold = True; run.font.color.rgb = RGBColor(255,255,255)
    for row_index,values in enumerate(rows):
        cells = table.add_row().cells; _no_split(table.rows[-1])
        for index, value in enumerate(values):
            if isinstance(value, Link):
                cells[index].text = value[0]
                paragraph = cells[index].add_paragraph(); _add_hyperlink(paragraph, value[1])
            elif isinstance(value, Sym):
                cells[index].text = ""; _write_runs(cells[index].paragraphs[0], str(value), language)
            else: cells[index].text = str(value if value is not None else "—")
            cells[index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            pad(cells[index])
            if highlight_first and row_index==0:
                _cell_shading(cells[index],GOLD_SOFT)
                for run in cells[index].paragraphs[0].runs: run.bold = True
            elif row_index%2:_cell_shading(cells[index],"F3F7FA")
            for paragraph in cells[index].paragraphs:paragraph.paragraph_format.space_after=Pt(2)
    widths = widths or WIDTHS.get(len(headers))
    if widths and len(widths) == len(headers): _fix_widths(table, widths)
    return table


INTERNAL_FORMULA = re.compile(r"formula2\.[\w.]+")
# The designed artwork and the formula cards share one scale, so equations have the same size on the page.
FORMULA_CM_PER_PX = 0.006
CARD_EQUATION_PX = 190.0   # Matplotlib type size that matches the artwork's lettering at that scale
CARD_MAX_WIDTH_PX = 1800
MAX_FORMULA_CM = 13.0


def _formula_line(step, tr):
    """The stored equation as the reader sees it: catalog keys are translated, an unknown key is no equation."""
    text = step.formula_text or ""
    if INTERNAL_FORMULA.fullmatch(text):
        if text in MATHTEXT_LINES: return text
        shown = tr(text)
        return "" if shown == text else shown
    return text


def _step_shown(step, line):
    """A step earns its place with variables, a substitution or a real equation (never a bare symbol or note)."""
    if step.variables or step.reference_variables or step.substitution: return True
    return bool(line) and (line in MATHTEXT_LINES or "=" in line)


def _asset_png(step):
    """Audited navy/gold artwork for this stored step (never quarantined ones), without its empty margins."""
    try:
        from ui.formula_asset_policy import step_asset_names
        from ui.assets import formula_asset_path
        from PIL import Image
        for name in step_asset_names(step):
            path = formula_asset_path(name)
            if not path or not path.exists(): continue
            image = Image.open(path).convert("RGBA")
            sheet = Image.new("RGBA", image.size, (255, 255, 255, 255)); sheet.alpha_composite(image)
            sheet = sheet.convert("RGB")
            ink = sheet.convert("L").point(lambda value: 255 if value < 240 else 0)   # the artwork carries a faint haze
            sheet.paste((255, 255, 255), mask=ink.point(lambda value: 255 - value))     # that is not content: make it white
            box = ink.getbbox()
            if box: sheet = sheet.crop(box)
            padded = Image.new("RGB", (sheet.width + 40, sheet.height + 40), (255, 255, 255)); padded.paste(sheet, (20, 20))
            output = BytesIO(); padded.save(output, "PNG")
            return output.getvalue(), padded.width * FORMULA_CM_PER_PX
    except Exception: return None
    return None


def _card_png(title, line, language):
    """Navy/gold formula card (the application's own design) for an equation that has no stored artwork."""
    try:
        from reporting.formula_card import render_formula_card, turkish_title
        from PIL import Image
        lines = []
        for part in str(line).split("\n"):
            mathtext = MATHTEXT_LINES.get(part)
            lines.append(localized_mathtext(mathtext, language) if mathtext else ("text", localize_symbols(part, language)))
        card = render_formula_card(turkish_title(title), lines, equation_px=CARD_EQUATION_PX, max_width=CARD_MAX_WIDTH_PX)
        if card is None: return None
        sheet = Image.new("RGB", (card.width + 40, card.height + 40), (255, 255, 255))
        sheet.paste(card, (20, 20), card)
        output = BytesIO(); sheet.save(output, "PNG")
        return output.getvalue(), sheet.width * FORMULA_CM_PER_PX
    except Exception: return None


def _formula_block(document, step, line, title, language):
    """One formula, always in the navy/gold design: the audited artwork, else a card drawn from the same sources."""
    found = _asset_png(step) or (_card_png(title, line, language) if line else None)
    if found is None: return None
    png, width_cm = found
    paragraph = document.add_paragraph(); paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6); paragraph.paragraph_format.space_after = Pt(8)
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(BytesIO(png), width=Cm(min(max(width_cm, 4.5), MAX_FORMULA_CM)))
    return paragraph


REF_TR = (("Tables ", "Tablolar "), ("Table ", "Tablo "), (" and ", " ve "), ("distillates", "distilatlar"),
          ("Standard wall series", "Standart et kalınlığı serisi"), ("Dimension tables", "Boyut tabloları"),
          ("Typical maximum velocity table", "Tipik azami hız tablosu"), ("Density Eqs.", "Yoğunluk denk."),
          ("viscosity Eqs.", "viskozite denk."), ("NPSH margin", "ENPY payı"), ("Section", "Bölüm"),
          ("series", "seri"), ("Part 107 Ch.8 (Jan 2022)", "Kısım 107 Bölüm 8 (Ocak 2022)"),
          ("Chapter 11 - Fire Fighting Ships (2019)", "Bölüm 11 – Yangın Söndürme Gemileri (2019)"),
          ("Pipe Frictional Losses", "Boru Sürtünme Kayıpları"), ("Data Tool", "Veri Aracı"),
          ("Product Guide", "Ürün Kılavuzu"), ("brochure", "broşür"), ("Thermophysical Properties Library", "Termofiziksel Özellikler Kütüphanesi"),
          ("Seawater system design (cites", "Deniz suyu sistem tasarımı (atıf:"), ("seawater system design (cites", "deniz suyu sistem tasarımı (atıf:"))


def _ref_text(value, english):
    if english: return value
    for source, target in REF_TR: value = value.replace(source, target)
    return value


def _logo(document):
    """D243 patch at the top right of the first page; silently skipped if the resource is absent."""
    try:
        from ui.assets import branding_asset_path, D243_LOGO_SMALL
        path = branding_asset_path(D243_LOGO_SMALL)
        if not path: return
        paragraph = document.add_paragraph(); paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.add_run().add_picture(str(path), width=Cm(2.6))
    except Exception: return


def _rule(paragraph, color=GOLD, size="18"):
    """Gold rule under a heading (identity accent)."""
    border = OxmlElement("w:pBdr"); line = OxmlElement("w:bottom")
    for key, value in (("val", "single"), ("sz", size), ("space", "4"), ("color", color)): line.set(qn("w:" + key), value)
    border.append(line); paragraph._p.get_or_add_pPr().append(border)


def _banner(paragraph):
    """Navy title band with a gold underline: the report's visible identity block."""
    pPr = paragraph._p.get_or_add_pPr()
    shade = OxmlElement("w:shd")
    for key, value in (("val", "clear"), ("color", "auto"), ("fill", NAVY)): shade.set(qn("w:" + key), value)
    pPr.append(shade)
    paragraph.paragraph_format.left_indent = Cm(0.2); paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(10)
    for run in paragraph.runs: run.font.color.rgb = RGBColor.from_string("FFFFFF")
    _rule(paragraph, GOLD, "36")


def _heading_bar(style):
    """Gold bar to the left of every first-level heading."""
    pPr = style.element.get_or_add_pPr(); border = OxmlElement("w:pBdr"); line = OxmlElement("w:left")
    for key, value in (("val", "single"), ("sz", "36"), ("space", "6"), ("color", GOLD)): line.set(qn("w:" + key), value)
    border.append(line); pPr.append(border)


def _new_document(language):
    """A4 document with the D243 styles, header, footer and logo; returns (document, ReportLanguage, translate)."""
    ui = ReportLanguage(language); tr = ui.tr; doc = Document()
    section = doc.sections[0]; section.page_width=Cm(21); section.page_height=Cm(29.7)
    section.top_margin=Cm(1.8); section.bottom_margin=Cm(1.7); section.left_margin=Cm(2); section.right_margin=Cm(2)
    normal = doc.styles["Normal"]; normal.font.name="Aptos"; normal.font.size=Pt(10); normal.font.color.rgb=RGBColor.from_string(NAVY)
    for style_name,size in (("Title",22),("Heading 1",14),("Heading 2",11)):
        style=doc.styles[style_name]; style.font.name="Aptos Display"; style.font.size=Pt(size); style.font.bold=True; style.font.color.rgb=RGBColor.from_string(NAVY)
    _heading_bar(doc.styles["Heading 1"]); doc.styles["Heading 1"].font.color.rgb=RGBColor.from_string(CYAN)
    header=section.header.paragraphs[0]; header.text="D243  |  "+tr("report.title"); header.runs[0].bold=True; header.runs[0].font.color.rgb=RGBColor.from_string(CYAN)
    footer=section.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT; footer.add_run("D243  ·  "+tr("word.page")+" "); _page_field(footer,"PAGE")
    _logo(doc)
    return doc, ui, tr


def _write_head(doc, report, ui, tr):
    """Title, introduction and the project / calculation identity table of one report."""
    title=doc.add_paragraph(style="Title"); title.add_run("D243 — "+tr("report.title")); _banner(title)
    doc.add_paragraph(tr("word.intro",module=ui.text(report.module)))
    doc.add_heading(tr("report.project"),1)
    identity=[]
    if report.project_name: identity.append((tr("report.project"),ui.plain(report.project_name)))
    if report.system_family: identity.append((tr("report.family"),tr("word.family."+report.system_family)))
    identity.append((tr("report.module"),ui.text(report.module)))
    identity.append((tr("report.field.date"),report.created_at.astimezone().strftime("%Y-%m-%d %H:%M")))
    context_keys={tr("report.field.system"),tr("report.field.circuit"),tr("report.field.fluid")}
    identity.extend((ui.text(field.label),ui.plain(field.value)) for field in report.identification
                    if field.label in context_keys and field.value not in (None,""))
    if report.revision is not None:identity.append((tr("report.revision"),ui.text(report.revision)))
    _table(doc,(tr("report.parameter"),tr("report.value")),identity)


def _write_vessels(doc, step, graph, ui, tr, language):
    """The reference ships of the regression, one row per ship: name, fuel capacity, pump capacity (with units)."""
    ships={}
    for item in step.reference_variables: ships.setdefault(item.context,[]).append(f"{ui.number(item.value)} {ui.text(item.unit)}")
    paragraph=doc.add_paragraph(style="Heading 3"); paragraph.add_run(tr("word.graph.references"))
    _table(doc,(tr("word.reference_vessel"),tr("word.vessel.fuel"),tr("word.vessel.pump")),
        [(ui.plain(name),*values) for name,values in ships.items()],widths=(8.0,4.5,4.5),language=language)
    sources=dict.fromkeys(ui.text(point.source) for point in graph.references if point.source) if graph else ()
    if sources: doc.add_paragraph(tr("report.source")+": "+", ".join(sources))


def _write_body(doc, report, ui, tr):
    """Inputs, selections, results, formula steps, graph, warnings, sources and references of one report."""
    input_rows=list(report.inputs)+list(report.transfer_details)
    if input_rows:
        doc.add_heading(tr("report.inputs"),1)
        _table(doc,(tr("report.parameter"),tr("word.symbol"),tr("report.value"),tr("report.unit"),tr("report.source")),
            [(ui.label(f.label,f.symbol,f.unit),_symbol(f.symbol),ui.number(f.value),ui.text(f.unit),ui.source(f.source)) for f in input_rows],language=report.language)
    if report.selections:
        safe_selections=[f for f in report.selections if not any(token in f.label.casefold() for token in ("uuid","kimliği","identity","revision","schema","model"))
                         and not (isinstance(f.value,str) and _INTERNAL_ID.search(f.value))]  # "Bağlı boru seçimi | 03e96ad1-… · Revizyon 1"
        selection_rows=[(ui.label(f.label,f.symbol,f.unit),ui.source(f.value) if f.label==SOURCE_LABEL else ui.text(ui.number(f.value))) for f in safe_selections]
        selection_rows=[row for row in selection_rows if not (row[0]==SOURCE_LABEL and row[1]=='-') and not ui.unwanted(row[1])]
        if selection_rows:
            doc.add_heading(tr("report.selections"),1)
            _table(doc,(tr("report.parameter"),tr("report.value")),selection_rows)
    if report.manual_values:
        doc.add_heading(tr("report.manual_values"),1)
        _table(doc,(tr("report.parameter"),tr("word.symbol"),tr("report.manual_calculated"),tr("report.manual_used"),tr("report.unit")),
            [(ui.label(m.label,m.symbol,m.unit),_symbol(m.symbol),ui.number(m.calculated) if m.calculated is not None else "-",ui.number(m.used),ui.text(m.unit)) for m in report.manual_values],language=report.language)
    if report.assumptions:
        doc.add_heading(tr("report.assumptions"),1)
        _table(doc,(tr("report.parameter"),tr("report.value"),tr("report.unit"),tr("report.assumptions.default")),
            [(ui.plain(a.label),ui.plain(a.value),ui.plain(a.unit),ui.plain(a.default)) for a in report.assumptions],language=report.language)
    if report.engineering_basis_json:
        import json
        try: explanations=basis_explanations(json.loads(report.engineering_basis_json),report.language)
        except (ValueError,TypeError,KeyError): explanations=()
        for explanation in map(ui.text,explanations):
            if not ui.unwanted(explanation): doc.add_paragraph(explanation)

    if report.primary_result or report.results:
        doc.add_heading(tr("report.primary"),1)
        result_rows=[]
        if report.primary_result:
            field=report.primary_result; result_rows.append((ui.label(field.label,field.symbol,field.unit),_symbol(field.symbol),ui.number(field.value),ui.text(field.unit)))
        for field in report.results:
            if field is not report.primary_result and (not report.primary_result or (field.symbol,field.value,field.unit)!=(report.primary_result.symbol,report.primary_result.value,report.primary_result.unit)):
                result_rows.append((ui.label(field.label,field.symbol,field.unit),_symbol(field.symbol),ui.number(field.value),ui.text(field.unit)))
        _table(doc,(tr("report.parameter"),tr("word.symbol"),tr("report.value"),tr("report.unit")),result_rows,language=report.language,highlight_first=True)

    shown_steps=[]
    for step in report.formulas:
        line=_formula_line(step,tr)
        if _step_shown(step,line): shown_steps.append((step,line))
    if shown_steps:
        doc.add_heading(tr("report.steps"),1)
        for index,(step,line) in enumerate(shown_steps,1):
            title=ui.text(tr(step.title_key))
            doc.add_heading(f"{index}. {title}",2)
            _formula_block(doc,step,line,title,report.language)
            vars_rows=[(ui.label(tr(item.terminology_key),item.symbol,item.unit),_symbol(item.symbol),ui.number(item.value),ui.text(item.unit)) for item in step.variables]
            if vars_rows: _table(doc,(tr("report.parameter"),tr("word.symbol"),tr("report.value"),tr("report.unit")),vars_rows,language=report.language)
            if step.reference_variables: _write_vessels(doc,step,report.transfer_graph,ui,tr,report.language)
            if step.substitution:
                paragraph=doc.add_paragraph(); paragraph.paragraph_format.space_before=Pt(4)
                _write_runs(paragraph,re.sub(r"\d+\.\d+",lambda m:ui.number(float(m.group())),ui.text(step.substitution)),report.language)
            if step.result_value is not None:
                paragraph=doc.add_paragraph(f"{tr('report.result')}: {ui.number(step.result_value)} {ui.text(step.result_unit)}")
                paragraph.paragraph_format.space_before=Pt(4)

    graph=report.transfer_graph
    if graph:
        doc.add_heading(tr("word.graph.title"),1)
        from reporting.transfer_graph import render_transfer_graph
        image=render_transfer_graph(graph,tr); doc.add_picture(BytesIO(image),width=Cm(15.5))
        doc.add_paragraph(tr("word.graph.note"))
        stats=[(tr("word.transfer.equation"),f"Q = {ui.number(graph.slope)} V + {ui.number(graph.intercept)}"),
            (tr("word.transfer.average"),ui.number(graph.required_average_m3_h)+" m³/h" if graph.required_average_m3_h is not None else "—")]
        _table(doc,(tr("report.parameter"),tr("report.value")),stats)
    elif report.module_code=="transfer_pump" and report.stage=="empirical": doc.add_paragraph(tr("word.transfer.no_graph"))
    elif report.module_code=="transfer_pump": doc.add_paragraph(tr("word.transfer.design_note"))

    warning_rows=[]
    warning_items=[item for item in report.warning_items if item.severity!='STALE' and not ui.unwanted(ui.text(item.message))]
    for item in warning_items:
        warning_rows.append((ui.severity('INFO' if item.severity=='SOURCE_REQUIRED' else item.severity),ui.text(item.message),ui.text(item.context)))
    notes=[row for item,row in zip(warning_items,warning_rows) if item.severity in ('INFO','SOURCE_REQUIRED')]
    warning_rows=[row for item,row in zip(warning_items,warning_rows) if item.severity not in ('INFO','SOURCE_REQUIRED')]
    if warning_rows:
        doc.add_heading(tr("report.warnings"),1); _table(doc,(tr("report.status"),tr("report.message"),tr("report.context")),warning_rows)
    if notes:
        doc.add_heading(tr("word.checks_notes"),1); _table(doc,(tr("report.status"),tr("report.message"),tr("report.context")),notes)
    if report.sources:
        # One compact line per distinct origin; "entered by the user" is self-evident and is not repeated.
        type_label=tr('formula2.source.source_type'); own={tr(key).casefold() for key in USER_SOURCE_KEYS}; rows=[]
        status_label=tr('formula2.source.verification_status'); unverified=ui.status('UNVERIFIED').casefold()
        for source in report.sources:
            # "Unverified" is the default state of a source; the table lists only a positive verification result.
            values=[(label,text) for label,text in ((label,ui.text(value)) for label,value in source.rows)
                    if not (label==status_label and text.casefold()==unverified)]
            kind=next((value for label,value in values if label==type_label),'')
            detail=' · '.join(value for label,value in values if label!=type_label and value and value.casefold() not in own)
            if kind.casefold() in own and not detail: continue
            row=(kind or '—',detail or '—')
            if row not in rows: rows.append(row)
        if rows:
            doc.add_heading(tr("report.provenance"),1)
            _table(doc,(tr("report.source"),tr("word.source_detail")),rows,widths=(5.0,12.0))
    from reporting.reference_catalog import references_for
    refs=references_for(report.module_code,report.system_family,uses_cuni_direct_stress(report),uses_p235_steel(report))
    if refs:
        en=report.language=='en'
        doc.add_heading("References" if en else "Referanslar",1)
        _table(doc,("Document" if en else "Doküman","Table / clause" if en else "Tablo / madde","Used for" if en else "Kullanım","Basis" if en else "Dayanak"),
            [(Link(_ref_text(r.document,en),r.url) if r.url else _ref_text(r.document,en),_ref_text(r.table,en),r.use_en if en else r.use_tr,
              ("Primary" if r.basis=="primary" else "Secondary (quoted)") if en else ("Birincil" if r.basis=="primary" else "İkincil (alıntı)")) for r in refs],
            widths=(6.0,3.2,5.8,2.0))

def uses_cuni_direct_stress(report) -> bool:
    """Did this report's wall calculation take the CuNi10Fe direct allowable stress? (read from the frozen formula steps)"""
    return any(source.notes in ("pipe.cuni_direct_user", "pipe.cuni_direct_assumption") for step in report.formulas for source in step.sources)


def uses_p235_steel(report) -> bool:
    """Is the report's pipe the P235 / S235 carbon steel that the project's fuel document describes?"""
    return any(grade in report.pipe_material.upper() for grade in ('P235', 'S235', 'ST37', '10216-1'))


def _write_approval(doc, tr):
    """Approval table and the frozen-data caption that close every report."""
    doc.add_heading(tr("report.approval"),1)
    _table(doc,(tr("report.checked"),tr("report.signature"),tr("report.date")),[("\n\n", "\n\n", "\n\n")])
    doc.add_paragraph(tr("word.frozen"),style="Caption")


def _to_bytes(doc) -> bytes:
    output=BytesIO(); doc.save(output); return output.getvalue()


def render_word(report) -> bytes:
    """Create an editable A4 DOCX from frozen report data; performs no engineering work."""
    doc, ui, tr = _new_document(report.language)
    _write_head(doc, report, ui, tr)
    _write_body(doc, report, ui, tr)
    _write_approval(doc, tr)
    return _to_bytes(doc)



@dataclass(frozen=True)
class CombinedStage:
    """One calculation stage of one tab in the combined report; ``report`` is None when it is not included."""
    tab: str
    stage: str
    report: object | None = None


def _write_stage_head(doc, entry, ui, tr):
    """Title band and identity table of one included stage inside the combined report."""
    report = entry.report
    title = doc.add_paragraph(style="Title"); title.add_run(f"{entry.tab} — {entry.stage}"); _banner(title)
    doc.add_heading(tr("word.combined.stage_info"), 1)
    rows = [(tr("report.field.date"), report.created_at.astimezone().strftime("%Y-%m-%d %H:%M"))]
    context_keys = {tr("report.field.system"), tr("report.field.circuit"), tr("report.field.fluid")}
    rows.extend((ui.text(field.label), ui.plain(field.value)) for field in report.identification
                if field.label in context_keys and field.value not in (None, ""))
    if report.revision is not None: rows.append((tr("report.revision"), ui.text(report.revision)))
    _table(doc, (tr("report.parameter"), tr("report.value")), rows)


def render_combined_word(stages, language, *, project_name=None, system_family=None, created_at=None) -> bytes:
    """One editable A4 DOCX holding every included stage report of the four calculation tabs.

    Stages without a current report are left out; the engineering text of each
    included stage comes from the same frozen report model as the single-stage Word report."""
    stages = tuple(stages)
    doc, ui, tr = _new_document(language)
    included = [entry for entry in stages if entry.report is not None]
    title = doc.add_paragraph(style="Title"); title.add_run("D243 — " + tr("word.combined.title")); _banner(title)
    doc.add_paragraph(tr("word.combined.intro"))
    doc.add_heading(tr("report.project"), 1)
    identity = []
    if project_name: identity.append((tr("report.project"), ui.plain(project_name)))
    if system_family: identity.append((tr("report.family"), tr("word.family." + system_family)))
    identity.append((tr("report.field.date"), (created_at or datetime.now()).strftime("%Y-%m-%d %H:%M")))
    _table(doc, (tr("report.parameter"), tr("report.value")), identity)
    for entry in included:
        doc.add_page_break()
        _write_stage_head(doc, entry, ui, tr)
        _write_body(doc, entry.report, ui, tr)
    _write_approval(doc, tr)
    return _to_bytes(doc)
