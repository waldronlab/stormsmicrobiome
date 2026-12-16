"""Read a checklist YAML file and lay it out as the published table."""

from pathlib import Path

import yaml

FIELDS = ["number", "title", "recommendation", "source", "guidance"]


def load(path):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def items(doc):
    return [item for section in doc["sections"] for item in section["items"]]


def definition_rows(doc):
    """The five definition columns, one row per section heading or item, in order.

    A section heading is its title in the first column with the rest empty.
    """
    rows = []
    for section in doc["sections"]:
        rows.append([section["title"]] + [""] * (len(FIELDS) - 1))
        for item in section["items"]:
            rows.append([item.get(field, "") for field in FIELDS])
    return rows
