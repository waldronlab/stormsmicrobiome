"""streams.yaml equals the published STREAMS 1.0 sheet, links to STORMS 1.03, and renders."""

import csv
import os
import re
from pathlib import Path

import openpyxl
import pytest

import checklist
import convert
import convert_streams
import delta
import render

ROOT = Path(__file__).parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "streams-1.0-checklist.csv"
REPORT = ROOT / "STREAMS-vs-STORMS.md"
N_DEFINITION = len(checklist.FIELDS)


@pytest.fixture(scope="module")
def doc():
    return checklist.load(ROOT / "streams.yaml")


@pytest.fixture(scope="module")
def storms():
    return checklist.load(ROOT / "storms.yaml")


@pytest.fixture(scope="module")
def sheet():
    with open(FIXTURE, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


# streams.yaml


def test_header(doc, sheet, storms):
    assert doc["standard"] == "STREAMS"
    assert doc["version"] == "1.0"
    assert doc["extends"] == {"standard": storms["standard"], "version": storms["version"]}
    assert sheet[0] == list(doc["columns"].values())
    assert list(doc["columns"])[:N_DEFINITION] == checklist.FIELDS
    assert doc["columns"]["response"] == "Present in the manuscript? Yes/No/NA"


def test_counts(doc):
    assert [s["title"] for s in doc["sections"]] == [
        "Abstract", "Introduction", "Methods", "Results", "Discussion", "Other information",
    ]
    assert len(checklist.items(doc)) == 67


def test_ids(doc):
    ids = [item["id"] for item in checklist.items(doc)]
    assert ids == [f"streams:{n:04d}" for n in range(1, 68)]


def test_number_sequence(doc, sheet):
    """Written out by hand: every .0 is how the workbook displays a whole number."""
    expected = (
        "1.0 1.1 1.2 1.3 1.4 1.5 2.0 2.1 3.0 3.1 3.2 3.3 3.4 3.5 3.6 3.7 3.8 3.9 "
        "4.0 4.1 4.2 4.3 4.4 4.5 4.6 5.0 5.1 6.0 6.1 6.2 6.3 6.4 6.5 6.6 "
        "7.0 7.1 7.2 7.3 7.4 7.5 7.6 7.7 7.8 7.9 8.0 8.1 8.2 8.3 8.4 8.5 "
        "9.0 10.0 10.1 10.2 10.3 11.0 11.1 11.2 11.3 12.0 13.0 "
        "14.0 14.1 15.0 16.0 17.0 18.0"
    ).split()
    assert [item["number"] for item in checklist.items(doc)] == expected
    assert [row[0] for row in sheet[1:] if row[1]] == expected


def test_item_fields(doc):
    allowed = {
        "id", "number", "title", "indented", "recommendation", "source", "guidance",
        "derived_from",
    }
    for item in checklist.items(doc):
        assert set(item) <= allowed, item["id"]
        assert item["indented"] is False, item["id"]
        assert isinstance(item["derived_from"], list), item["id"]
        for field in ("id", "number", "title", "recommendation", "source"):
            assert isinstance(item[field], str) and item[field], (item["id"], field)


def test_rebuilt_columns_equal_fixture(doc, sheet):
    """Done criterion for sitting 3: columns A:E rebuilt from the YAML equal the sheet."""
    published = [row[:N_DEFINITION] for row in sheet[1:]]
    rebuilt = checklist.definition_rows(doc)
    assert len(rebuilt) == len(published) == 73
    for r, (got, want) in enumerate(zip(rebuilt, published), start=2):
        assert len(got) == len(want) == N_DEFINITION, f"row {r}"
        for col, (g, w) in enumerate(zip(got, want)):
            assert g == w, f"cell {'ABCDE'[col]}{r}"


def test_response_columns_empty(sheet):
    assert all(row[5:] == ["", ""] for row in sheet[1:])


@pytest.mark.skipif(
    "STREAMS_WORKBOOK" not in os.environ,
    reason="set STREAMS_WORKBOOK to the path of STREAMS_Guidelines_Zenodo.xlsx",
)
def test_against_workbook(doc, sheet):
    """The fixture and streams.yaml are what the converter makes from the published workbook."""
    rows = convert.read_sheet(
        os.environ["STREAMS_WORKBOOK"], sheet=convert_streams.SHEET,
        last_row=convert_streams.LAST_ROW,
    )
    assert [[c.strip() for c in r] for r in rows] == sheet
    assert convert_streams.to_document(rows) == doc


# derived_from


def test_derived_from_are_storms_ids(doc, storms):
    storms_ids = {item["id"] for item in checklist.items(storms)}
    for item in checklist.items(doc):
        links = item["derived_from"]
        assert len(links) == len(set(links)), item["id"]
        assert set(links) <= storms_ids, item["id"]


def test_derived_from_matches_converter_table(doc, storms):
    """streams.yaml was not edited by hand: its links are the converter's table."""
    number = {item["id"]: item["number"] for item in checklist.items(storms)}
    links = {i["number"]: [number[s] for s in i["derived_from"]] for i in checklist.items(doc)}
    assert links == convert_streams.DERIVED_FROM
    assert doc["derived_from_reviewed"] == convert_streams.DERIVED_FROM_REVIEWED


def test_known_links(doc, storms):
    """The relations found by reading the two checklists side by side (issue #6)."""
    number = {item["id"]: item["number"] for item in checklist.items(storms)}
    links = {i["number"]: [number[s] for s in i["derived_from"]] for i in checklist.items(doc)}
    assert links["6.4"] == ["4.15", "4.16"]
    assert links["6.3"] == ["4.11", "4.12"]
    assert links["8.0"] == links["8.1"] == ["8.3"]
    assert links["7.0"] == ["7.2"]
    assert links["1.4"] == ["1.2"]
    assert {"16.0", "17.0"} <= set(links["16.0"])
    assert links["18.0"] == []


# The report


def test_report_is_current(doc, storms):
    assert REPORT.read_text(encoding="utf-8") == delta.report(doc, storms), (
        "run: python delta.py streams.yaml storms.yaml"
    )


def test_compare(doc, storms):
    result = delta.compare(doc, storms)
    entries = {e["item"]["number"]: e for e in result["entries"]}
    assert len(entries) == 67
    assert entries["1.1"]["status"] == {
        "title": delta.STYLE, "recommendation": delta.SAME, "guidance": delta.SAME,
    }
    assert entries["6.3"]["status"]["title"] == delta.SAME  # same as 4.12, one of two sources
    assert entries["7.8"]["status"]["guidance"] == delta.ADDED
    assert entries["18.0"]["status"] == {}
    # Every STORMS item is a source, or is listed as having no descendant.
    sources = {s["id"] for e in result["entries"] for s in e["sources"]}
    orphans = {o["id"] for o in result["orphans"]}
    assert not sources & orphans
    assert sources | orphans == {item["id"] for item in checklist.items(storms)}
    splits = {s["number"]: [i["number"] for i in items] for s, items in result["splits"]}
    assert splits["8.3"] == ["8.0", "8.1"]  # Participant data access


def test_compare_needs_the_extended_version(doc, storms):
    with pytest.raises(ValueError, match="extends STORMS 1.03"):
        delta.compare(doc, dict(storms, version="1.04"))


def test_status():
    assert delta.status("Study Design", "Study design", style=True) == delta.STYLE
    assert delta.status("Bias and confounding", "Bias & confounding", style=True) == delta.STYLE
    assert delta.status("fewer than <5", "fewer than >5") == delta.CHANGED
    assert delta.status("a b", "a c") == delta.CHANGED
    assert delta.status("", "a") == delta.ADDED
    assert delta.status("a", "") == delta.REMOVED
    assert delta.status("", "") == delta.SAME


def test_field_status_of_a_merge():
    sources = [{"guidance": ""}, {"guidance": "g"}]
    assert delta.field_status({"guidance": "g"}, sources, "guidance") == delta.SAME
    assert delta.field_status({"guidance": "h"}, sources, "guidance") == delta.CHANGED
    assert delta.field_status({}, sources, "guidance") == delta.REMOVED
    assert delta.field_status({"guidance": "h"}, sources[:1], "guidance") == delta.ADDED
    assert delta.field_status({}, sources[:1], "guidance") == delta.SAME


def test_marked():
    old, new = delta.marked("stored and shipped to the lab", "transported or shipped to the lab")
    assert old == "<del>stored and</del> shipped to the lab"
    assert new == "<b>transported or</b> shipped to the lab"
    old, new = delta.marked("a | b\n\nc", "a | b\n\nc d")
    assert old == "a \\| b<br><br>c"
    assert new == "a \\| b<br><br>c <b>d</b>"
    assert delta.marked("nothing in common", "x <y> z") == ("nothing in common", "x &lt;y&gt; z")


# Excel


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    return render.render(ROOT / "streams.yaml", tmp_path_factory.mktemp("streams"), word=False)


def test_excel_only(rendered):
    assert [p.name for p in rendered] == ["STREAMS_Excel_1.0.xlsx"]
    assert [p.name for p in rendered[0].parent.iterdir()] == ["STREAMS_Excel_1.0.xlsx"]


def test_excel_equals_fixture(rendered, sheet):
    """Below the version row, the generated sheet read as displayed equals the fixture."""
    rows = convert.read_sheet(rendered[0], last_row=len(sheet) + 1)
    assert rows[0][:2] == ["Version:", "1.0"]
    assert rows[1:] == sheet


def test_excel_numbers_and_dropdown(rendered):
    ws = openpyxl.load_workbook(rendered[0])["Checklist"]
    numbers = [c.value for c in ws["A"][2:] if ws.cell(c.row, 2).value]
    assert len(numbers) == 67
    assert all(re.fullmatch(r"\d+\.\d", n) for n in numbers)
    assert ws["F2"].value == "Present in the manuscript? Yes/No/NA"
    [dv] = ws.data_validations.dataValidation
    assert str(dv.sqref) == "F3:F75"
