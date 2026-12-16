# STORMS microbiome checklist

This repository versions **STORMS** (Strengthening The Organization and Reporting of Microbiome Studies), a reporting checklist for human microbiome research.

- Website: <https://stormsmicrobiome.org>
- Publication: Mirzayi C, Renson A, et al. Reporting guidelines for human microbiome research: the STORMS checklist. *Nature Medicine* 27, 1885–1892 (2021). <https://doi.org/10.1038/s41591-021-01552-x>
- Published checklist files: Zenodo, [10.5281/zenodo.5703116](https://doi.org/10.5281/zenodo.5703116) (concept DOI, always the latest version)

## Status

The current published version is **v1.03**. This repository is at an early stage. Its goal is to make the checklist easier to version, cite precisely, process with software, and extend for specific research areas.

## Contents

| Path | What it is |
|---|---|
| [`storms.yaml`](storms.yaml) | The checklist as YAML: STORMS 1.03 exactly as published, with a permanent id per item. This is the source for future versions. |
| [`versions/1.03/`](versions/1.03/) | The v1.03 checklist (Excel, Word) and analytical sample size flowcharts, exactly as published on Zenodo. See [`PROVENANCE.md`](versions/1.03/PROVENANCE.md) for DOIs, checksums and license. |
| [`render.py`](render.py) | Writes the Excel and Word files from the YAML. |
| [`tests/`](tests/) | Tests, including a text copy of the published Checklist sheet that `storms.yaml` and the generated Excel file must match cell for cell, and a comparison of the generated Word table with the published one. |
| [`convert.py`](convert.py), [`checklist.py`](checklist.py) | The one-off conversion from the 1.03 workbook, and a loader that lays the YAML out as the published table. |
| [`streams.yaml`](streams.yaml) | STREAMS 1.0 as YAML in the same form, each item listing the STORMS items it derives from. An unofficial conversion; see [STREAMS as YAML](#streams-as-yaml). |
| [`STREAMS-vs-STORMS.md`](STREAMS-vs-STORMS.md) | The generated comparison of STREAMS 1.0 with STORMS 1.03, written by [`delta.py`](delta.py). |
| [`convert_streams.py`](convert_streams.py) | The one-off conversion from the STREAMS workbook, with the table of links to STORMS items. |

## The YAML file

`storms.yaml` starts with a header: `standard`, `version`, `doi`, `citation`, `license`, and `columns`, the labels of the seven columns in the published spreadsheet. Then come `sections`, each with a `title` and its `items`. Each item has:

| Field | Meaning |
|---|---|
| `id` | Permanent identifier, such as `storms:0027`. It never changes and is never reused. Version 1.03 assigned `storms:0001` to `storms:0069` in document order; a new item takes the next free number wherever it goes, so the id says nothing about position. Refer to items by `id` in software. |
| `number` | The citation label, such as `"4.10"`. Always a quoted string, because YAML reads an unquoted `4.10` as the number 4.1. May change between versions. |
| `title` | The Item column. |
| `indented` | Whether the published Item cell was indented, marking a sub-item. |
| `recommendation` | The Recommendation column. |
| `source` | The Item Source column, as published (e.g. `STORMS`, `Modified STROBE`, `MIxS: ...`). |
| `guidance` | The Additional Guidance column; absent when that cell is empty. |

The file holds the checklist only. The Yes/No/NA and comments columns of the spreadsheet are an author's answers and are added when the checklist is rendered.

## Excel and Word files

`uv run python render.py storms.yaml` writes `STORMS_Excel_<version>.xlsx` and `STORMS_Word_<version>.docx` in the layout of the published files: the seven columns, a row per section, blank response columns, and a Yes/No/NA drop-down in the Excel file. Item numbers are stored as text, so 4.10 stays 4.10. The text is plain: bold and links inside guidance cells are not kept. The Excel file has no Consortium Members sheet.

The files are not committed. When a version tag such as `v1.03` is pushed, [CI](.github/workflows/ci.yml) runs the tests, renders both files and attaches them to the GitHub release; a tag with a suffix such as `v1.03-rc1` makes a pre-release.

## STREAMS as YAML

`streams.yaml` holds the STREAMS 1.0 guidelines, converted from the `STREAMS_final` sheet of the workbook on Zenodo ([10.5281/zenodo.15014818](https://doi.org/10.5281/zenodo.15014818)). It was made by the STORMS maintainers to compare the two checklists. It is not a product of the STREAMS authors, who have not reviewed it; the published workbook is the authority.

The file has the same form as `storms.yaml`, with ids `streams:0001` to `streams:0067`, and three additions:

| Field | Meaning |
|---|---|
| `extends` | The checklist and version STREAMS was based on: STORMS 1.03. |
| `derived_from` (per item) | The ids of the STORMS items the item derives from. An empty list means the item is new in STREAMS; several ids mean a merge; a STORMS id under several STREAMS items means a split. The STREAMS authors' own labels (`STORMS`, `Modified STORMS`, `STREAMS`) are kept in `source`, but they do not always match the text, so the links were assigned by reading both checklists. |
| `derived_from_reviewed` | The date a STORMS maintainer checked every link, or `null` while the links are a draft. |

The links are kept as a table of item numbers in `convert_streams.py`; to correct one, edit the table and run the converter again.

`uv run python delta.py streams.yaml storms.yaml` writes [`STREAMS-vs-STORMS.md`](STREAMS-vs-STORMS.md). For each STREAMS item it says whether the title, recommendation and guidance are the same as in the STORMS sources or changed, and shows both texts where they differ. It then lists the new items, the merges, the splits and the STORMS items with no descendant. Each difference has an empty decision cell, so a copy can serve as the worksheet for deciding which STREAMS changes STORMS adopts. The file itself is generated; decisions are recorded in the adoption issue.

`uv run python render.py streams.yaml --excel-only` writes `STREAMS_Excel_1.0.xlsx` in the layout described above, with STREAMS's own column labels. Unlike the published STREAMS sheet, it has a `Version:` row above the labels and the Yes/No/NA drop-down.

## Tests

`uv run pytest`. The Word comparison needs [pandoc](https://pandoc.org).

The STREAMS tests compare `streams.yaml` and the generated Excel file with a text copy of the `STREAMS_final` sheet, and fail if `STREAMS-vs-STORMS.md` is out of date. The workbook itself is not in the repository; only its `STREAMS_final` sheet is used. To check the text copy against it, download the workbook and run `STREAMS_WORKBOOK=/path/to/STREAMS_Guidelines_Zenodo.xlsx uv run pytest`.

The generated Word table equals the published one in every cell but one: item 4.16 says "non-polar" in the published Word file and "non polar" in the published Excel file, which `storms.yaml` follows ([#7](https://github.com/waldronlab/stormsmicrobiome/issues/7)).

## Roadmap

Planned work is tracked in the [issues](https://github.com/waldronlab/stormsmicrobiome/issues). The recommended order is set out in [#1](https://github.com/waldronlab/stormsmicrobiome/issues/1):

1. Done: v1.03 as YAML ([#1](https://github.com/waldronlab/stormsmicrobiome/issues/1)) with permanent item ids ([#2](https://github.com/waldronlab/stormsmicrobiome/issues/2)).
2. Generate the Excel and Word files from the YAML on each release ([#5](https://github.com/waldronlab/stormsmicrobiome/issues/5)).
3. Drafted: STREAMS as YAML, each item pointing to the STORMS items it derives from, with a generated report of the differences ([#6](https://github.com/waldronlab/stormsmicrobiome/issues/6)). The links await review.
4. Content fixes to v1.03 ([#7](https://github.com/waldronlab/stormsmicrobiome/issues/7)), released as the next version.
5. Later: a versioning policy ([#3](https://github.com/waldronlab/stormsmicrobiome/issues/3)) and an extension mechanism for domain-specific checklists ([#4](https://github.com/waldronlab/stormsmicrobiome/issues/4)).

## STORMS or STREAMS?

**STREAMS** (Standards for Technical Reporting in Environmental and host-Associated Microbiome Studies) is a separate checklist based on STORMS. It adapts and extends STORMS for environmental, non-human-host and synthetic microbiome studies.

- **Use STORMS** for human and clinical microbiome research.
- **Use STREAMS** for environmental, non-human-host or synthetic microbiome studies.

STREAMS links:

- Website: <https://streamsmicrobiome.org>
- Publication: *Nature Microbiology* (2025), <https://doi.org/10.1038/s41564-025-02186-2>
- Guidelines (`STREAMS_Guidelines_Zenodo.xlsx`): <https://doi.org/10.5281/zenodo.15014818>
- Workshop report (June 2024): <https://doi.org/10.5281/zenodo.13829669>

STREAMS is maintained by its own authors and versioned independently (currently v1.0). [`STREAMS-vs-STORMS.md`](STREAMS-vs-STORMS.md) sets out how the two checklists relate, item by item ([#6](https://github.com/waldronlab/stormsmicrobiome/issues/6)).

## License

The checklist content (`storms.yaml`, `tests/fixtures/`, and the published files under `versions/`) is licensed **CC BY 4.0** by its authors ([`LICENSE-CC-BY-4.0`](LICENSE-CC-BY-4.0)); reuse requires attribution to the Zenodo deposit, [10.5281/zenodo.5714305](https://doi.org/10.5281/zenodo.5714305). The STREAMS text in `streams.yaml`, `STREAMS-vs-STORMS.md` and `tests/fixtures/streams-1.0-checklist.csv` is likewise **CC BY 4.0** by the STREAMS authors; attribute it to their Zenodo deposit, [10.5281/zenodo.15014818](https://doi.org/10.5281/zenodo.15014818). The code is licensed **MIT**. See [`LICENSE`](LICENSE).
