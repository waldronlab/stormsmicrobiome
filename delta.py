"""Write the report comparing a derived checklist with the checklist it extends.

    python delta.py streams.yaml storms.yaml [-o STREAMS-vs-STORMS.md]

For every item of the derived checklist that names sources in `derived_from`,
the report says whether its title, recommendation and guidance are the same as
the sources' or changed, and shows both texts where they differ. It then lists
the new items, the merges, the splits, and the base items with no descendant.
Each difference has an empty Decision cell, for use on a copy when deciding
which changes the base checklist adopts; the file itself is generated.
"""

import argparse
import difflib
import re
from pathlib import Path

import checklist

FIELDS = ["title", "recommendation", "guidance"]
SAME, STYLE, CHANGED, ADDED, REMOVED = "same", "style only", "changed", "added", "removed"
# Below this share of common words, two texts are shown whole, without marking.
MARK_FROM = 0.4
# A sentence counts as carried over at this share of common words, if long enough.
SENTENCE_RATIO = 0.8
SENTENCE_WORDS = 6


def normalise(text):
    """Text without case, punctuation or the &/and distinction."""
    return re.sub(r"[^a-z0-9]+", " ", text.lower().replace("&", " and ")).strip()


def status(old, new, style=False):
    """How one field of an item compares with the same field of one source.

    With style, texts that differ only in case and punctuation are STYLE; this
    is for titles, where a lost symbol cannot change the meaning.
    """
    if old == new:
        return SAME
    if not old:
        return ADDED
    if not new:
        return REMOVED
    if style and normalise(old) == normalise(new):
        return STYLE
    return CHANGED


def field_status(item, sources, field):
    """One status for a field against all its sources: same if it equals any of them."""
    new = item.get(field, "")
    olds = [s.get(field, "") for s in sources]
    if not new:
        return REMOVED if any(olds) else SAME
    statuses = [status(old, new, style=field == "title") for old in olds]
    for value in (SAME, STYLE, CHANGED):
        if value in statuses:
            return value
    return ADDED


def _words(text):
    return re.findall(r"\S+|\n", text)


def _escape(text):
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([|*`~\\])", r"\\\1", text)


def _join(words):
    return re.sub(r" ?<br> ?", "<br>", " ".join(words))


def _plain(text):
    return _join("<br>" if w == "\n" else _escape(w) for w in _words(text))


def marked(old, new):
    """Both texts as table cells, with the words only in one of them marked."""
    a, b = _words(old), _words(new)
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if not old or not new or matcher.ratio() < MARK_FROM:
        return _plain(old), _plain(new)
    out_a, out_b = [], []
    for op, a0, a1, b0, b1 in matcher.get_opcodes():
        for out, words, tag, differs in (
            (out_a, a[a0:a1], "del", op in ("delete", "replace")),
            (out_b, b[b0:b1], "b", op in ("insert", "replace")),
        ):
            run = []
            for w in words + ["\n"]:  # the extra break closes the last run
                if w != "\n":
                    run.append(_escape(w))
                    continue
                if run:
                    text = " ".join(run)
                    out.append(f"<{tag}>{text}</{tag}>" if differs else text)
                    run = []
                out.append("<br>")
            out.pop()
    return _join(out_a), _join(out_b)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.;:?])\s+|\n+", text) if s.strip()]


def carried_sentences(item, others):
    """Sentences of item found nearly word for word in other items.

    Returns [(sentence, [numbers of the items that have it])].
    """
    found = []
    for field in ("recommendation", "guidance"):
        for sentence in sentences(item.get(field, "")):
            words = normalise(sentence).split()
            if len(words) < SENTENCE_WORDS:
                continue
            where = []
            for other in others:
                for f in ("recommendation", "guidance"):
                    if any(
                        difflib.SequenceMatcher(
                            None, words, normalise(s).split(), autojunk=False
                        ).ratio() >= SENTENCE_RATIO
                        for s in sentences(other.get(f, ""))
                    ):
                        where.append(other["number"])
                        break
            if where:
                found.append((sentence, where))
    return found


def compare(doc, base):
    """The comparison as data: one entry per item of doc, plus the base items left over."""
    extends = doc["extends"]
    if (base["standard"], base["version"]) != (extends["standard"], extends["version"]):
        raise ValueError(
            f"{doc['standard']} extends {extends['standard']} {extends['version']}, "
            f"got {base['standard']} {base['version']}"
        )
    by_id = {item["id"]: item for item in checklist.items(base)}
    entries = []
    descendants = {i: [] for i in by_id}
    for section in doc["sections"]:
        for item in section["items"]:
            sources = [by_id[i] for i in item["derived_from"]]
            for s in sources:
                descendants[s["id"]].append(item)
            entries.append({
                "section": section["title"],
                "item": item,
                "sources": sources,
                "status": {f: field_status(item, sources, f) for f in FIELDS} if sources else {},
            })
    return {
        "entries": entries,
        "splits": [(by_id[i], d) for i, d in descendants.items() if len(d) > 1],
        "orphans": [by_id[i] for i, d in descendants.items() if not d],
    }


def _anchor(doc, item):
    return f"{doc['standard'].lower()}-{item['number']}"


def _label(doc, item):
    return f"{doc['standard']} {item['number']} {item['title']}".replace("\n", " ")


def _numbers(items):
    return ", ".join(i["number"] for i in items)


def report(doc, base):
    result = compare(doc, base)
    entries = result["entries"]
    name, base_name = doc["standard"], base["standard"]
    full, base_full = f"{name} {doc['version']}", f"{base_name} {base['version']}"
    derived = [e for e in entries if e["sources"]]
    new = [e for e in entries if not e["sources"]]
    merges = [e for e in derived if len(e["sources"]) > 1]
    n_same = {f: sum(e["status"][f] == SAME for e in derived) for f in FIELDS}
    n_decide = sum(s not in (SAME, STYLE) for e in derived for s in e["status"].values())
    reviewed = doc.get("derived_from_reviewed")

    out = [
        f"# {full} compared with {base_full}",
        "",
        f"Generated by `delta.py` from `{name.lower()}.yaml` and `{base_name.lower()}.yaml`. "
        "Do not edit: the file is written again whenever either checklist changes, "
        "and a test fails if it is out of date. The Decision cells stay empty here, for "
        "use on a copy; decisions are recorded in the adoption issue, which links to "
        "the items below.",
        "",
        (
            f"The links from {name} items to {base_name} items (`derived_from`) were "
            f"reviewed on {reviewed}."
            if reviewed else
            f"**Draft.** The links from {name} items to {base_name} items (`derived_from`) "
            f"were assigned by the {base_name} maintainers from the text and have not been "
            f"reviewed. They are not the {name} authors' statement of where an item came from."
        ),
        "",
        "## Summary",
        "",
        f"- {full} has {len(entries)} items; {base_full} has {len(checklist.items(base))}.",
        f"- {len(derived)} {name} items derive from {base_name} items, {len(merges)} of them "
        f"from more than one (merges). {len(new)} are new.",
        f"- Of the {len(derived)}, the title is word for word a source's in {n_same['title']}, "
        f"the recommendation in {n_same['recommendation']} and the guidance in "
        f"{n_same['guidance']}.",
        f"- {len(result['splits'])} {base_name} items were split over several {name} items, "
        f"and {len(result['orphans'])} have no descendant.",
        f"- Rows that need a decision: {n_decide} fields that differ, {len(new)} new items and "
        f"{len(result['orphans'])} {base_name} items with no descendant.",
        "",
        "## How to read it",
        "",
        "Each field of an item is compared with the same field of its source items:",
        "",
        f"- **{SAME}**: word for word the text of a source.",
        f"- **{STYLE}** (titles only): differs only in capitals, punctuation or `&` for "
        "`and`. These get no row of their own; they are one decision about house style.",
        f"- **{CHANGED}**: the wording differs. In the tables, words only in {base_name} are "
        f"<del>struck through</del> and words only in {name} are <b>bold</b>; texts with "
        "little in common, and merges, are shown whole.",
        f"- **{ADDED}** / **{REMOVED}**: the source has no guidance and the item has, or the "
        "reverse.",
        "",
        "Decision: **adopt** (take the STREAMS text), **adapt** (take the idea, reword for "
        "human studies), or **n/a** (not applicable to human studies).",
        "",
        "## All items",
        "",
        f"| {name} | Item | Item Source (authors' label) | From {base_name} | Title | "
        "Recommendation | Guidance |",
        "|---|---|---|---|---|---|---|",
    ]
    for e in entries:
        item = e["item"]
        cells = [e["status"][f] for f in FIELDS] if e["sources"] else ["new", "", ""]
        out.append(
            f"| [{item['number']}](#{_anchor(doc, item)}) | {_plain(item['title'])} | "
            f"{_plain(item['source'])} | {_numbers(e['sources']) or 'none'} | "
            + " | ".join(cells) + " |"
        )

    out += ["", f"## Changes to {base_name} items", ""]
    section = None
    for e in derived:
        item, sources = e["item"], e["sources"]
        if e["section"] != section:
            section = e["section"]
            out += [f"### {section}", ""]
        out += [
            f'<a name="{_anchor(doc, item)}"></a>',
            f"#### {_label(doc, item)}",
            "",
            "From " + "; ".join(_label(base, s) for s in sources)
            + (" (merge)" if len(sources) > 1 else "")
            + f". Item Source in {name}: {_plain(item['source'])}.",
            "",
        ]
        unchanged = [f for f in FIELDS if e["status"][f] in (SAME, STYLE)]
        if unchanged:
            out += ["; ".join(f"{f}: {e['status'][f]}" for f in unchanged) + ".", ""]
        rows = [f for f in FIELDS if f not in unchanged]
        if not rows:
            continue
        out += [
            f"| Field | Change | {base_full} | {full} | Decision |",
            "|---|---|---|---|---|",
        ]
        for f in rows:
            new_text = item.get(f, "")
            if len(sources) == 1:
                old_cell, new_cell = marked(sources[0].get(f, ""), new_text)
            else:
                old_cell = "<br><br>".join(
                    f"**{s['number']}:** {_plain(s.get(f, '')) or '(none)'}" for s in sources
                )
                new_cell = _plain(new_text)
            out.append(
                f"| {f} | {e['status'][f]} | {old_cell or '(none)'} | "
                f"{new_cell or '(none)'} | |"
            )
        out.append("")

    out += [
        f"## New in {name}",
        "",
        f"Items with no {base_name} source.",
        "",
        "| Item | Recommendation | Item Source | Decision |",
        "|---|---|---|---|",
    ]
    for e in new:
        item = e["item"]
        out.append(
            f'| <a name="{_anchor(doc, item)}"></a>{_plain(_label(doc, item))} | '
            f"{_plain(item['recommendation'])} | {_plain(item['source'])} | |"
        )

    out += ["", "## Merges", "", f"| {name} item | {base_name} items |", "|---|---|"]
    for e in merges:
        out.append(
            f"| [{_plain(_label(doc, e['item']))}](#{_anchor(doc, e['item'])}) | "
            + "; ".join(_plain(_label(base, s)) for s in e["sources"]) + " |"
        )

    out += ["", "## Splits", "", f"| {base_name} item | {name} items |", "|---|---|"]
    for source, items in result["splits"]:
        out.append(
            f"| {_plain(_label(base, source))} | "
            + "; ".join(f"[{_plain(_label(doc, i))}](#{_anchor(doc, i)})" for i in items) + " |"
        )

    all_items = [e["item"] for e in entries]
    out += [
        "",
        f"## {base_name} items with no descendant",
        "",
        f"No {name} item derives from these. The third column lists sentences of the item "
        f"that still appear, nearly word for word, somewhere in {name}.",
        "",
        f"| {base_name} item | Recommendation | Sentences found in {name} | Decision |",
        "|---|---|---|---|",
    ]
    for source in result["orphans"]:
        found = "<br>".join(
            f"\"{_plain(sentence)}\" in {', '.join(where)}"
            for sentence, where in carried_sentences(source, all_items)
        )
        out.append(
            f'| <a name="{_anchor(base, source)}"></a>{_plain(_label(base, source))} | '
            f"{_plain(source['recommendation'])} | {found or 'none'} | |"
        )
    return "\n".join(out) + "\n"


def default_output(doc, base):
    return f"{doc['standard']}-vs-{base['standard']}.md"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("yaml", help="the derived checklist, e.g. streams.yaml")
    parser.add_argument("base", help="the checklist it extends, e.g. storms.yaml")
    parser.add_argument("-o", "--output", help="default: <standard>-vs-<base standard>.md")
    args = parser.parse_args()
    doc, base = checklist.load(args.yaml), checklist.load(args.base)
    path = Path(args.output or default_output(doc, base))
    path.write_text(report(doc, base), encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
