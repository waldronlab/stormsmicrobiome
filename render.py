"""Render a checklist YAML file as the Excel and Word files people download.

    python render.py storms.yaml [--outdir DIR] [--excel-only]

writes <standard>_Excel_<version>.xlsx and <standard>_Word_<version>.docx,
e.g. STORMS_Excel_1.03.xlsx and STORMS_Word_1.03.docx. The layout follows the
published STORMS 1.03 files: the same seven columns, a row per section heading,
and blank response columns with a Yes/No/NA drop-down in the Excel file.
Text only; the published files' bold and hyperlinks inside guidance are not kept.

STREAMS is distributed as Excel only: `render.py streams.yaml --excel-only`
writes STREAMS_Excel_1.0.xlsx in the same layout, with the column labels from
streams.yaml. Unlike the published STREAMS sheet it has a "Version:" row above
the labels and the drop-down.
"""

import argparse
import re
import zipfile
from pathlib import Path

import docx
import openpyxl
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.worksheet.datavalidation import DataValidation

import checklist

RESPONSES = "Yes,No,NA"
FONT = "Arial"

# Column widths of the published STORMS 1.03 files, columns A:G.
EXCEL_WIDTHS = [12.5, 31.2, 60.0, 15.3, 49.2, 14.5, 31.5]
# Fractions of the table width. As published, except that Number, Yes/No/NA and
# Comments are wide enough for the longest word of their bold labels (0.53, 0.70
# and 0.75 inches) plus cell margins, so no label breaks inside a word.
WORD_WIDTHS = [0.076, 0.106, 0.304, 0.095, 0.230, 0.093, 0.096]
WORD_TABLE_WIDTH = 9.9  # inches, as published; fits inside 0.5 inch margins
# Excel row heights in points. Every item row is one line high, so long text is cut off
# at the cell edge (wrapped, so it never spills into the next cell); select the
# rows and autofit their height to read it all. 12.75 is Excel's height for one
# line of Arial 10; at the published 15.75 the top of the second line shows.
LINE_HEIGHT = 12.75
SECTION_HEIGHT = 18.0


def column_labels(doc):
    labels = list(doc["columns"].values())
    if len(labels) != len(EXCEL_WIDTHS):
        raise ValueError(f"expected {len(EXCEL_WIDTHS)} columns, got {len(labels)}")
    return labels


def file_names(doc):
    return (
        f"{doc['standard']}_Excel_{doc['version']}.xlsx",
        f"{doc['standard']}_Word_{doc['version']}.docx",
    )


def table_rows(doc):
    """Rows below the column labels: ("section", title) or ("item", item, cells)."""
    rows = []
    cells = iter(checklist.definition_rows(doc))
    for section in doc["sections"]:
        next(cells)
        rows.append(("section", section["title"]))
        for item in section["items"]:
            rows.append(("item", item, next(cells)))
    return rows


def write_excel(doc, path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Checklist"
    labels = column_labels(doc)
    n_columns = len(labels)
    thin = Side(style="thin")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    wrap = Alignment(wrap_text=True, vertical="top")

    ws.append(["Version:", doc["version"]])
    ws.append(labels)
    for cell in ws[2]:  # left to Excel's height, so the labels show in full
        cell.font = Font(name=FONT, size=10, bold=True)
        cell.border = box
        cell.alignment = wrap
    for kind, *rest in table_rows(doc):
        if kind == "section":
            ws.append([rest[0]])
            ws.cell(ws.max_row, 1).font = Font(name=FONT, size=14, bold=True)
            ws.row_dimensions[ws.max_row].height = SECTION_HEIGHT
            continue
        item, cells = rest
        ws.append(cells + [""] * (n_columns - len(cells)))
        ws.row_dimensions[ws.max_row].height = LINE_HEIGHT
        for cell in ws[ws.max_row]:
            cell.border = box
            cell.alignment = wrap
        if item["indented"]:
            ws.cell(ws.max_row, 2).alignment = Alignment(wrap_text=True, vertical="top", indent=2)

    # Everything is text, so 4.10 cannot turn into the number 4.1.
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=n_columns):
        for cell in row:
            if cell.value == "":
                cell.value = None
            if cell.value is not None:
                if not isinstance(cell.value, str):
                    raise TypeError(f"{cell.coordinate}: expected text, got {cell.value!r}")
                cell.number_format = "@"
            if cell.font.name != FONT:
                cell.font = Font(name=FONT, size=10)

    response = openpyxl.utils.get_column_letter(labels.index(doc["columns"]["response"]) + 1)
    dv = DataValidation(type="list", formula1=f'"{RESPONSES}"', allow_blank=True)
    dv.add(f"{response}3:{response}{ws.max_row}")
    ws.add_data_validation(dv)

    for i, width in enumerate(EXCEL_WIDTHS, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width
    ws.freeze_panes = "A3"
    ws.print_title_rows = "1:2"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.gridLines = True
    ws.print_options.horizontalCentered = True
    wb.save(path)
    _ignore_numbers_stored_as_text(path, ws.dimensions)


def _ignore_numbers_stored_as_text(path, cells):
    """Stop Excel flagging item numbers such as 4.10 as "Number Stored as Text".

    openpyxl cannot write <ignoredErrors>, so add it to the saved sheet. It goes
    after the page setup elements, which openpyxl writes last for this sheet.
    """
    sheet = "xl/worksheets/sheet1.xml"
    with zipfile.ZipFile(path) as z:
        parts = {info: z.read(info) for info in z.infolist()}
    [info] = [i for i in parts if i.filename == sheet]
    xml = parts[info].decode("utf-8")
    if re.search(r"<(drawing|legacyDrawing|tableParts|extLst)\b", xml):
        raise ValueError(f"{sheet}: unexpected element after page setup")
    element = f'<ignoredErrors><ignoredError sqref="{cells}" numberStoredAsText="1"/></ignoredErrors>'
    parts[info] = xml.replace("</worksheet>", element + "</worksheet>").encode("utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for info, data in parts.items():
            z.writestr(info, data)


def _repeat_as_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def _set_text(cell, text, size=10, bold=False):
    """Fill a cell with one paragraph per line of text."""
    lines = text.split("\n") if text else [""]
    cell.paragraphs[0].text = ""
    for i, line in enumerate(lines):
        paragraph = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        run = paragraph.add_run(line)
        run.font.size = Pt(size)
        run.bold = bold or None


def write_word(doc, path):
    d = docx.Document()
    normal = d.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10)
    section = d.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = Inches(11), Inches(8.5)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Inches(0.5))

    title = d.add_paragraph()
    title.add_run(f"The {doc['standard']} checklist, version {doc['version']}").bold = True
    d.add_paragraph(f"{doc['title']}. {doc['citation']}. License: {doc['license']}.")

    labels = column_labels(doc)
    rows = table_rows(doc)
    table = d.add_table(rows=1 + len(rows), cols=len(labels))
    table.style = "Table Grid"
    table.autofit = False
    widths = [Inches(WORD_TABLE_WIDTH * f) for f in WORD_WIDTHS]
    for column, width in zip(table.columns, widths):
        column.width = width
    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width

    for cell, label in zip(table.rows[0].cells, labels):
        _set_text(cell, label, bold=True)
    _repeat_as_header(table.rows[0])
    for row, (kind, *rest) in zip(table.rows[1:], rows):
        if kind == "section":
            merged = row.cells[0].merge(row.cells[-1])
            _set_text(merged, rest[0], size=14, bold=True)
            continue
        _, cells = rest
        for cell, text in zip(row.cells, cells):
            _set_text(cell, text)
    d.save(path)


def render(yaml_path, outdir, word=True):
    """Write the files and return their paths: Excel, then Word unless word is False."""
    doc = checklist.load(yaml_path)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    xlsx, docx_name = file_names(doc)
    write_excel(doc, outdir / xlsx)
    if not word:
        return (outdir / xlsx,)
    write_word(doc, outdir / docx_name)
    return outdir / xlsx, outdir / docx_name


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("yaml", help="checklist YAML file, e.g. storms.yaml")
    parser.add_argument("--outdir", default=".", help="where to write the files (default: .)")
    parser.add_argument("--excel-only", action="store_true", help="do not write the Word file")
    args = parser.parse_args()
    for path in render(args.yaml, args.outdir, word=not args.excel_only):
        print(path)


if __name__ == "__main__":
    main()
