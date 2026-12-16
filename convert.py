"""Convert the published STORMS 1.03 workbook to storms.yaml and a text fixture.

One-off: storms.yaml is the source of truth from now on. Kept so the conversion
can be repeated and checked against STORMS_Excel_1.03.xlsx (Zenodo 5714305).

    python convert.py STORMS_Excel_1.03.xlsx

writes storms.yaml and tests/fixtures/storms-1.03-checklist.csv.
"""

import csv
import re
import sys
from pathlib import Path

import openpyxl
import yaml

HERE = Path(__file__).parent
YAML_PATH = HERE / "storms.yaml"
FIXTURE_PATH = HERE / "tests" / "fixtures" / "storms-1.03-checklist.csv"

SHEET = "Checklist"
LAST_ROW = 77  # rows below are empty
N_COLUMNS = 7  # A:G; columns H onwards are empty
FIELDS = ["number", "title", "recommendation", "source", "guidance"]  # A:E


def display_text(cell):
    """Return a cell's value as Excel displays it, untrimmed.

    Column A stores item numbers as numbers formatted "0.0" or "0.00", so
    4.10 is stored as 4.1. Only the displayed text tells them apart. A number
    in a "General" cell is shown as stored (the STREAMS workbook has these).
    """
    value = cell.value
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    fmt = cell.number_format
    if fmt == "General":
        text = repr(value)
        if not re.fullmatch(r"\d+(\.\d{1,2})?", text):
            raise ValueError(f"{cell.coordinate}: unexpected number {text}")
        return text
    match = re.fullmatch(r"0(?:\.(0+))?", fmt)
    if not match:
        raise ValueError(f"{cell.coordinate}: unexpected number format {fmt!r}")
    decimals = len(match.group(1) or "")
    return f"{value:.{decimals}f}"


def read_sheet(path, sheet=SHEET, last_row=LAST_ROW):
    """Return rows 1..last_row of a checklist sheet as untrimmed display text."""
    ws = openpyxl.load_workbook(path)[sheet]
    for row in ws.iter_rows(min_row=last_row + 1):
        for cell in row:
            if cell.value is not None:
                raise ValueError(f"unexpected content below row {last_row}: {cell.coordinate}")
    rows = []
    for row in ws.iter_rows(min_row=1, max_row=last_row):
        if any(c.value is not None for c in row[N_COLUMNS:]):
            raise ValueError(f"unexpected content right of column G in row {row[0].row}")
        rows.append([display_text(c) for c in row[:N_COLUMNS]])
    return rows


def item_id(serial):
    """Permanent id: namespace plus a serial number that carries no meaning.

    1.03 items get storms:0001 to storms:0069 in document order. Items added
    later take the next free number wherever they sit, so ids are not positions.
    """
    return f"storms:{serial:04d}"


def to_document(rows):
    version_label, version = rows[0][0].strip(), rows[0][1].strip()
    assert version_label == "Version:" and version == "1.03", rows[0]
    header = [c.strip() for c in rows[1]]
    doc = {
        "standard": "STORMS",
        "title": "Strengthening The Organization and Reporting of Microbiome Studies",
        "version": version,
        "doi": "10.5281/zenodo.5714305",
        "citation": (
            "Mirzayi C, Waldron L, Marques F. Reporting guidelines for human microbiome "
            "research: the STORMS checklist and analytical sample size flowchart (1.03). "
            "Zenodo (2021). doi:10.5281/zenodo.5714305"
        ),
        "paper": "10.1038/s41591-021-01552-x",
        "license": "CC-BY-4.0",
        "columns": dict(zip(FIELDS + ["response", "comments"], header)),
        "sections": [],
    }
    serial = 0
    for raw in rows[2:]:
        cells = [c.strip() for c in raw]
        if not any(cells[1:]):
            doc["sections"].append({"title": cells[0], "items": []})
            continue
        section = doc["sections"][-1]
        serial += 1
        assert not cells[5] and not cells[6], f"response columns not empty: {cells}"
        number, title, recommendation, source, guidance = cells[:5]
        item = {
            "id": item_id(serial),
            "number": number,
            "title": title,
            "indented": raw[1] != raw[1].lstrip(),
            "recommendation": recommendation,
            "source": source,
        }
        if guidance:
            item["guidance"] = guidance
        section["items"].append(item)
    return doc


class _Dumper(yaml.SafeDumper):
    pass


def _str(dumper, value):
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _str)


def dump(doc):
    return yaml.dump(doc, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=10_000)


def write_fixture(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([[c.strip() for c in r] for r in rows])


def main(xlsx):
    rows = read_sheet(xlsx)
    YAML_PATH.write_text(
        "# STORMS checklist 1.03, converted from STORMS_Excel_1.03.xlsx (Zenodo 5714305).\n"
        "# Text only: bold and hyperlink formatting in the workbook is not kept.\n"
        "# id: permanent, never changed or reused; new items take the next free number.\n"
        "# number: the citation label, which may change between versions.\n"
        "# indented: the Item cell starts with spaces (4, or 5 for 13.1 and 13.2).\n"
        + dump(to_document(rows)),
        encoding="utf-8",
    )
    write_fixture(rows, FIXTURE_PATH)


if __name__ == "__main__":
    main(sys.argv[1])
