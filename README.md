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

## Tests

`uv run pytest`. The Word comparison needs [pandoc](https://pandoc.org).

The generated Word table equals the published one in every cell but one: item 4.16 says "non-polar" in the published Word file and "non polar" in the published Excel file, which `storms.yaml` follows ([#7](https://github.com/waldronlab/stormsmicrobiome/issues/7)).

## Roadmap

Planned work is tracked in the [issues](https://github.com/waldronlab/stormsmicrobiome/issues). The recommended order is set out in [#1](https://github.com/waldronlab/stormsmicrobiome/issues/1):

1. Done: v1.03 as YAML ([#1](https://github.com/waldronlab/stormsmicrobiome/issues/1)) with permanent item ids ([#2](https://github.com/waldronlab/stormsmicrobiome/issues/2)).
2. Generate the Excel and Word files from the YAML on each release ([#5](https://github.com/waldronlab/stormsmicrobiome/issues/5)).
3. STREAMS as YAML, each item pointing to the STORMS items it derives from, with a generated report of the differences ([#6](https://github.com/waldronlab/stormsmicrobiome/issues/6)).
4. Content fixes to v1.03 ([#7](https://github.com/waldronlab/stormsmicrobiome/issues/7)), released as the next version.
5. Later: a versioning policy ([#3](https://github.com/waldronlab/stormsmicrobiome/issues/3)) and an extension mechanism for domain-specific checklists ([#4](https://github.com/waldronlab/stormsmicrobiome/issues/4)).

## STORMS or STREAMS?

**STREAMS** (Standards for Technical Reporting in Environmental and host-Associated Microbiome Studies) is a separate checklist based on STORMS. It adapts and extends STORMS for environmental, non-human-host and synthetic microbiome studies.

- **Use STORMS** for human and clinical microbiome research.
- **Use STREAMS** for environmental, non-human-host or synthetic microbiome studies.

STREAMS links:

- Website: <https://streamsmicrobiome.org>
- Publication: *Nature Microbiology* (2025), <https://doi.org/10.1038/s41564-025-02186-2>
- Guidelines (`STREAMS_Guidelines_v1.0.xlsx`): <https://doi.org/10.5281/zenodo.15014818>
- Workshop report (June 2024): <https://doi.org/10.5281/zenodo.13829669>

STREAMS is maintained by its own authors and versioned independently (currently v1.0). See [#6](https://github.com/waldronlab/stormsmicrobiome/issues/6) for plans to document how the two checklists relate.

## License

The checklist content (`storms.yaml`, `tests/fixtures/`, and the published files under `versions/`) is licensed **CC BY 4.0** by its authors ([`LICENSE-CC-BY-4.0`](LICENSE-CC-BY-4.0)); reuse requires attribution to the Zenodo deposit, [10.5281/zenodo.5714305](https://doi.org/10.5281/zenodo.5714305). The code is licensed **MIT**. See [`LICENSE`](LICENSE).
