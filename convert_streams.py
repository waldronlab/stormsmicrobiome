"""Convert the published STREAMS 1.0 workbook to streams.yaml and a text fixture.

    python convert_streams.py STREAMS_Guidelines_Zenodo.xlsx

reads the STREAMS_final sheet (Zenodo 10.5281/zenodo.15014818, md5
911e3eb733e1069fc4d7e40d7b2edefe) and writes streams.yaml and
tests/fixtures/streams-1.0-checklist.csv. The workbook is not kept in this
repository: only its STREAMS_final sheet is used.

The text comes from the workbook. The links to STORMS do not: DERIVED_FROM
below says which STORMS 1.03 items each STREAMS item derives from, by item
number so that it can be read against the two checklists. To correct a link,
edit DERIVED_FROM and run this again.
"""

import sys
from pathlib import Path

import checklist
import convert

HERE = Path(__file__).parent
YAML_PATH = HERE / "streams.yaml"
STORMS_PATH = HERE / "storms.yaml"
FIXTURE_PATH = HERE / "tests" / "fixtures" / "streams-1.0-checklist.csv"

SHEET = "STREAMS_final"
LAST_ROW = 74  # row 1 is the column labels; there is no version row
N_ITEMS = 67

# The date every link below was checked by a STORMS maintainer, or None while
# they are a draft.
DERIVED_FROM_REVIEWED = None

# STREAMS 1.0 number -> STORMS 1.03 numbers. Empty: new in STREAMS. More than
# one: a merge. A STORMS number under several STREAMS items: a split.
# A STORMS item is listed when the STREAMS item restates its requirement or
# carries its text, whatever the authors' Item Source label says. Not linked:
# STORMS 4.0, whose two guidance sentences on lab protocols are repeated in
# seven STREAMS items while its recommendation is in none.
DERIVED_FROM = {
    # Abstract
    "1.0": ["1.0"],
    "1.1": ["1.1"],
    "1.2": ["1.3"],
    "1.3": [],
    "1.4": ["1.2"],
    "1.5": [],
    # Introduction
    "2.0": ["2.0"],
    "2.1": ["2.1"],
    # Methods
    "3.0": ["3.0"],
    "3.1": [],
    "3.2": ["3.2"],
    "3.3": ["3.3", "3.7"],
    "3.4": [],
    "3.5": ["3.9"],
    "3.6": [],
    "3.7": ["4.1"],
    "3.8": ["3.4"],
    "3.9": ["3.6"],
    "4.0": ["4.3"],
    "4.1": ["4.2"],
    "4.2": ["4.4"],
    "4.3": [],
    "4.4": [],
    "4.5": ["4.5"],
    "4.6": ["4.6"],
    "5.0": ["4.7"],
    "5.1": ["4.8"],
    "6.0": [],
    "6.1": ["4.9"],
    "6.2": ["4.10"],
    "6.3": ["4.11", "4.12"],
    "6.4": ["4.15", "4.16"],
    "6.5": ["5.0"],
    "6.6": ["4.13"],
    "7.0": ["7.2"],
    "7.1": ["7.1"],
    "7.2": ["7.0"],
    "7.3": ["7.9"],
    "7.4": ["7.3"],
    "7.5": ["7.6"],
    "7.6": ["5.0", "6.0", "6.1"],
    "7.7": ["7.5"],
    "7.8": ["7.7"],
    "7.9": ["7.8"],
    "8.0": ["8.3"],
    "8.1": ["8.3"],
    "8.2": ["8.1"],
    "8.3": ["8.2"],
    "8.4": ["7.9", "8.4"],
    "8.5": ["8.0"],
    # Results
    "9.0": ["9.0"],
    "10.0": ["10.0", "10.1", "10.2", "10.3"],
    "10.1": ["10.3"],
    "10.2": ["10.4"],
    "10.3": ["10.4"],
    # Discussion
    "11.0": ["11.0"],
    "11.1": ["12.0"],
    "11.2": ["13.0"],
    "11.3": ["13.2"],
    "12.0": ["14.0"],
    "13.0": [],
    # Other information
    "14.0": ["15.1"],
    "14.1": ["15.0"],
    "15.0": ["15.2"],
    "16.0": ["8.5", "16.0", "17.0"],
    "17.0": [],
    "18.0": [],
}

HEADER_COMMENT = """\
# STREAMS guidelines 1.0, converted from the STREAMS_final sheet of
# STREAMS_Guidelines_Zenodo.xlsx (Zenodo 10.5281/zenodo.15014818).
# An unofficial conversion made by the STORMS maintainers to compare the two
# checklists. It is not a product of the STREAMS authors and they have not
# reviewed it; the published workbook is the authority.
# Text only: bold and hyperlink formatting in the workbook is not kept.
# id: permanent, never changed or reused.
# number: the citation label as the workbook displays it (1.0, 6.3).
# derived_from: ids of the STORMS 1.03 items the item derives from, assigned
#   here and not by the STREAMS authors. Empty: new in STREAMS. Several: a merge.
# derived_from_reviewed: the date a STORMS maintainer checked every derived_from
#   link, or null while they are a draft.
"""


def storms_ids():
    storms = checklist.load(STORMS_PATH)
    assert (storms["standard"], storms["version"]) == ("STORMS", "1.03")
    return {item["number"]: item["id"] for item in checklist.items(storms)}


def to_document(rows):
    header = [c.strip() for c in rows[0]]
    doc = {
        "standard": "STREAMS",
        "title": (
            "Standards for Technical Reporting in Environmental and host-Associated "
            "Microbiome Studies"
        ),
        "version": "1.0",
        "doi": "10.5281/zenodo.15014818",
        "citation": (
            "Kelliher J, Eloe-Fadrosh E. STREAMS Guidelines (1.0). Zenodo (2025). "
            "doi:10.5281/zenodo.15014818"
        ),
        "paper": "10.1038/s41564-025-02186-2",
        "license": "CC-BY-4.0",
        "extends": {"standard": "STORMS", "version": "1.03"},
        "derived_from_reviewed": DERIVED_FROM_REVIEWED,
        "columns": dict(zip(convert.FIELDS + ["response", "comments"], header)),
        "sections": [],
    }
    ids = storms_ids()
    serial = 0
    for raw in rows[1:]:
        cells = [c.strip() for c in raw]
        if not any(cells[1:]):
            doc["sections"].append({"title": cells[0], "items": []})
            continue
        serial += 1
        assert not cells[5] and not cells[6], f"response columns not empty: {cells}"
        assert raw[1] == raw[1].lstrip(), f"indented item: {cells[:2]}"
        number, title, recommendation, source, guidance = cells[:5]
        item = {
            "id": f"streams:{serial:04d}",
            "number": number,
            "title": title,
            "indented": False,
            "recommendation": recommendation,
            "source": source,
        }
        if guidance:
            item["guidance"] = guidance
        item["derived_from"] = [ids[n] for n in DERIVED_FROM[number]]
        doc["sections"][-1]["items"].append(item)
    assert serial == N_ITEMS == len(DERIVED_FROM), serial
    return doc


def main(xlsx):
    rows = convert.read_sheet(xlsx, sheet=SHEET, last_row=LAST_ROW)
    YAML_PATH.write_text(HEADER_COMMENT + convert.dump(to_document(rows)), encoding="utf-8")
    convert.write_fixture(rows, FIXTURE_PATH)


if __name__ == "__main__":
    main(sys.argv[1])
