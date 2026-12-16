"""The Excel and Word files rendered from storms.yaml match the published 1.03 files."""

import csv
import json
import re
import subprocess
import zipfile
from pathlib import Path

import docx
import openpyxl
import pytest
from docx.enum.section import WD_ORIENT

import checklist
import convert
import render

ROOT = Path(__file__).parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "storms-1.03-checklist.csv"
PUBLISHED_WORD = ROOT / "versions" / "1.03" / "STORMS_Word_1.03.docx"

# Cells where the published Word table differs from the published Excel sheet,
# which storms.yaml follows: (table row counting the header as 0, column) -> (Word, YAML).
WORD_EXCEPTIONS = {
    (36, 2): ("non-polar", "non polar"),  # 4.16, see #7
}


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    return render.render(ROOT / "storms.yaml", tmp_path_factory.mktemp("render"))


@pytest.fixture(scope="module")
def sheet():
    with open(FIXTURE, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_file_names(rendered):
    assert [p.name for p in rendered] == ["STORMS_Excel_1.03.xlsx", "STORMS_Word_1.03.docx"]


# Excel


@pytest.fixture(scope="module")
def ws(rendered):
    return openpyxl.load_workbook(rendered[0])["Checklist"]


def test_excel_only_checklist_sheet(rendered):
    assert openpyxl.load_workbook(rendered[0]).sheetnames == ["Checklist"]


def test_excel_numbers_are_text(ws):
    numbers = [c.value for c in ws["A"][2:] if ws.cell(c.row, 2).value]
    assert len(numbers) == 69
    assert all(isinstance(n, str) for n in numbers)
    assert all(ws.cell(c.row, 1).data_type == "s" for c in ws["A"][2:] if c.value)
    assert "4.10" in numbers and "4.1" in numbers and "1.0" in numbers
    assert ws["B1"].value == "1.03"


def test_excel_no_number_stored_as_text_warning(rendered):
    """Excel is told the text in A1:G77 is meant to be text, so it shows no green triangles."""
    with zipfile.ZipFile(rendered[0]) as z:
        xml = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    assert '<ignoredError sqref="A1:G77" numberStoredAsText="1"/>' in xml


def test_excel_rows_one_line_high(ws):
    """Long text is cut off at the cell edge: one-line rows, wrapped so nothing spills over."""
    items = [c.row for c in ws["B"][2:] if c.value]
    assert len(items) == 69
    for r in items:
        assert ws.row_dimensions[r].height == render.LINE_HEIGHT, f"row {r}"
        assert all(ws.cell(r, c).alignment.wrap_text for c in range(1, 8)), f"row {r}"


def test_excel_dropdown(ws):
    [dv] = ws.data_validations.dataValidation
    assert dv.type == "list"
    assert dv.formula1 == '"Yes,No,NA"'
    assert str(dv.sqref) == "F3:F77"


def test_excel_equals_fixture(rendered, sheet):
    """The whole sheet, read as displayed, equals the fixture; columns A:E are the definition."""
    rows = convert.read_sheet(rendered[0])  # display text, not trimmed
    assert len(rows) == len(sheet)
    for r, (got, want) in enumerate(zip(rows, sheet), start=1):
        for col, (g, w) in enumerate(zip(got, want)):
            assert g == w, f"cell {'ABCDEFG'[col]}{r}"


def test_excel_indentation(ws):
    doc = checklist.load(ROOT / "storms.yaml")
    indents = [ws.cell(c.row, 2).alignment.indent > 0 for c in ws["B"][2:] if c.value]
    assert indents == [item["indented"] for item in checklist.items(doc)]


# Word


def _text(node):
    """Plain text of pandoc JSON inlines and blocks."""
    if isinstance(node, list):
        return "".join(_text(n) for n in node)
    kind, content = node["t"], node.get("c")
    if kind == "Str":
        return content
    if kind in ("Space", "SoftBreak", "LineBreak"):
        return " "
    if kind in ("Para", "Plain"):
        return _text(content) + "\n"
    if kind in ("Strong", "Emph", "Underline"):
        return _text(content)
    if kind in ("Link", "Span"):
        return _text(content[1])
    raise ValueError(f"unexpected pandoc element {kind}")


def word_table(path):
    """The one table of a .docx as rows of whitespace-normalised cell text, via pandoc."""
    out = subprocess.run(
        ["pandoc", "-f", "docx", "-t", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    [table] = [b["c"] for b in json.loads(out)["blocks"] if b["t"] == "Table"]
    _attr, _caption, _colspecs, head, bodies, _foot = table
    rows = head[1] + [row for body in bodies for row in body[3]]
    return [
        [re.sub(r"\s+", " ", _text(cell[4])).strip() for cell in row[1]]
        for row in rows
    ]


def test_word_table_equals_published(rendered):
    got = word_table(rendered[1])
    want = word_table(PUBLISHED_WORD)
    assert len(got) == len(want) == 76
    differences = {}
    for r, (g_row, w_row) in enumerate(zip(got, want)):
        assert len(g_row) == len(w_row), f"row {r}: {len(g_row)} cells, published {len(w_row)}"
        for c, (g, w) in enumerate(zip(g_row, w_row)):
            if g != w:
                differences[(r, c)] = (w, g)
    assert set(differences) == set(WORD_EXCEPTIONS)
    for cell, (word, yaml_text) in WORD_EXCEPTIONS.items():
        published, generated = differences[cell]
        assert published.replace(word, yaml_text) == generated


def test_word_landscape(rendered):
    section = docx.Document(rendered[1]).sections[0]
    assert section.orientation == WD_ORIENT.LANDSCAPE
    assert section.page_width > section.page_height
