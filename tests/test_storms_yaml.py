import csv
import os
import re
from pathlib import Path

import pytest

import checklist

ROOT = Path(__file__).parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "storms-1.03-checklist.csv"
N_DEFINITION = len(checklist.FIELDS)


@pytest.fixture(scope="module")
def doc():
    return checklist.load(ROOT / "storms.yaml")


@pytest.fixture(scope="module")
def sheet():
    with open(FIXTURE, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_header(doc, sheet):
    assert doc["standard"] == "STORMS"
    assert doc["version"] == "1.03"
    assert sheet[0][:2] == ["Version:", doc["version"]]
    assert sheet[1] == list(doc["columns"].values())
    assert list(doc["columns"])[:N_DEFINITION] == checklist.FIELDS


def test_counts(doc):
    assert len(doc["sections"]) == 6
    assert len(checklist.items(doc)) == 69


def test_ids_unique_and_well_formed(doc):
    ids = [item["id"] for item in checklist.items(doc)]
    assert len(ids) == len(set(ids))
    for i in ids:
        assert re.fullmatch(r"storms:\d{4}", i), i


def test_ids_as_assigned_in_1_03(doc):
    """Ids never change: 1.03 assigned storms:0001 to storms:0069 in document order."""
    by_number = {item["number"]: item["id"] for item in checklist.items(doc)}
    assert by_number["1.0"] == "storms:0001"
    assert by_number["1.2"] == "storms:0003"
    assert by_number["4.1"] == "storms:0018"
    assert by_number["4.10"] == "storms:0027"
    assert by_number["4.12"] == "storms:0029"
    assert by_number["17.0"] == "storms:0069"


def test_numbers_are_unique_strings(doc):
    numbers = [item["number"] for item in checklist.items(doc)]
    assert all(isinstance(n, str) for n in numbers)
    assert len(numbers) == len(set(numbers))
    assert "4.10" in numbers and "4.1" in numbers
    assert "1.0" in numbers


def test_number_sequence(doc, sheet):
    """Written out by hand, so a display-text bug cannot hide in both YAML and fixture."""
    expected = (
        "1.0 1.1 1.2 1.3 2.0 2.1 3.0 3.1 3.2 3.3 3.4 3.5 3.6 3.7 3.8 3.9 "
        "4.0 4.1 4.2 4.3 4.4 4.5 4.6 4.7 4.8 4.9 4.10 4.11 4.12 4.13 4.14 4.15 4.16 "
        "5.0 6.0 6.1 7.0 7.1 7.2 7.3 7.4 7.5 7.6 7.7 7.8 7.9 8.0 8.1 8.2 8.3 8.4 8.5 "
        "9.0 10.0 10.1 10.2 10.3 10.4 11.0 12.0 13.0 13.1 13.2 14.0 "
        "15.0 15.1 15.2 16.0 17.0"
    ).split()
    assert [item["number"] for item in checklist.items(doc)] == expected
    assert [row[0] for row in sheet[2:] if row[1]] == expected


def test_item_fields(doc):
    allowed = {"id", "number", "title", "indented", "recommendation", "source", "guidance"}
    for item in checklist.items(doc):
        assert set(item) <= allowed, item["id"]
        assert isinstance(item["indented"], bool), item["id"]
        for field in ("id", "number", "title", "recommendation", "source"):
            assert isinstance(item[field], str) and item[field], (item["id"], field)


def test_rebuilt_columns_equal_fixture(doc, sheet):
    """Done criterion for sitting 1: columns A:E rebuilt from the YAML equal the sheet."""
    published = [row[:N_DEFINITION] for row in sheet[2:]]
    rebuilt = checklist.definition_rows(doc)
    assert len(rebuilt) == len(published)
    for r, (got, want) in enumerate(zip(rebuilt, published), start=3):
        assert len(got) == len(want) == N_DEFINITION, f"row {r}"
        for col, (g, w) in enumerate(zip(got, want)):
            assert g == w, f"cell {'ABCDE'[col]}{r}"


def test_response_columns_empty(sheet):
    assert all(row[5:] == ["", ""] for row in sheet[2:])


@pytest.mark.skipif(
    not os.environ.get("STORMS_XLSX"),
    reason="set STORMS_XLSX to the path of STORMS_Excel_1.03.xlsx",
)
def test_against_workbook(doc, sheet):
    """Check the fixture and the indented flags against the published workbook."""
    import convert

    rows = convert.read_sheet(os.environ["STORMS_XLSX"])
    assert [[c.strip() for c in r] for r in rows] == sheet
    indented = [r[1] != r[1].lstrip() for r in rows[2:] if any(c.strip() for c in r[1:])]
    assert indented == [item["indented"] for item in checklist.items(doc)]
