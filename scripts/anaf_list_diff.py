#!/usr/bin/env python3
# /// script
# dependencies = ["openpyxl", "xlrd"]
# ///
"""Compare two ANAF lists of public entities and keep the source links that a list change would break.

Usage: uv run scripts/anaf_list_diff.py OLD NEW [--release TAG] [--write]
  OLD, NEW   the two list files (.xls or .xlsx); the file name holds the date (DDMMYYYY)
  --release  the git tag whose data/consolidated/institutii.csv was built from OLD (default: none, no drop proposals)
  --write    append the proposed rows to curation/aliases.csv and curation/merges.csv (rows that are in a file already are skipped)

Without --write the script prints the diff and the proposed rows and changes nothing.
Run order after a new list: build, run this script with --write, build again.

Rename rule: a former ANAF name becomes the `former_name` alias of the same CIF. The linker reads such an alias as an
exact name and as a canonical name. The script skips a rename when the old name folds to the new name, and when another
ANAF record of the same county has the old folded name (that would make a tie).

Merge rule: a source-only record that is new in this build merges into the renamed record (`A<cif>`) or into the record
with a dropped CIF (`S<cif>`). R, G, P records: the release lists their ids in `A<cif>`. D records: a Linker of the old list
links the name to that CIF. `consolidate.py` runs a merge row with an `S` target after the SEAP step (a second pass).
With --write the script appends the alias rows and the merge rows that are not in the files already.
"""
import argparse
import csv
import datetime
import io
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import consolidate as c  # noqa: E402

ROOT = c.ROOT
ALIAS_FIELDS = ["institution_id", "alias", "kind", "basis", "status"]
MERGE_FIELDS = ["id", "kind", "target_id", "checked_at", "evidence", "new_name"]


def list_date(path):
    """'lista_ep_portal_01112026.xls' -> '01.11.2026'; the file stem when it holds no date."""
    m = re.search(r"(\d{2})(\d{2})(\d{4})$", Path(path).stem)
    return f"{m.group(1)}.{m.group(2)}.{m.group(3)}" if m else Path(path).stem


def read_list(path):
    """The rows of one list file as {cif: row}, through the reader of consolidate.py."""
    saved = c.ANAF_LIST
    c.ANAF_LIST = Path(path)
    try:
        return {r["cif"]: r for r in c.load_anaf()}
    finally:
        c.ANAF_LIST = saved
        c.PROVENANCE.clear()


def diff_lists(old, new):
    """-> {added: [cif], dropped: [cif], renamed: [(cif, old, new)], changed: {field: [cif]}} for two {cif: row}."""
    out = {"added": sorted(set(new) - set(old)), "dropped": sorted(set(old) - set(new)), "renamed": [], "changed": {}}
    for cif in sorted(set(old) & set(new)):
        if old[cif]["name"] != new[cif]["name"]:
            out["renamed"].append((cif, old[cif]["name"], new[cif]["name"]))
        for f in ("county", "uat", "address", "cif_tva", "parent_cifs"):
            if old[cif][f] != new[cif][f]:
                out["changed"].setdefault(f, []).append(cif)
    return out


def rename_rows(renamed, new, old, old_date, new_date, existing=()):
    """The alias rows for the renamed CIFs -> (rows, skipped [(cif, old name, new name, reason)]).
    `existing` is a set of (institution_id, folded alias) that the file holds already."""
    owners = {}
    for cif, row in new.items():
        owners.setdefault((c.fold(row["county"]), c.fold(row["name"])), set()).add(cif)
    rows, skipped = [], []
    for cif, old_name, new_name in renamed:
        key = c.fold(old_name)
        if key == c.fold(new_name):
            skipped.append((cif, old_name, new_name, "same folded name"))
        elif owners.get((c.fold(new[cif]["county"]), key), set()) - {cif}:
            skipped.append((cif, old_name, new_name, "another record of the county has the old name"))
        elif ("A" + cif, key) in existing:
            skipped.append((cif, old_name, new_name, "row in the file already"))
        else:
            rows.append({"institution_id": "A" + cif, "alias": c.squash(old_name), "kind": "former_name",
                         "basis": f"ANAF list of {old_date}; the list of {new_date} names it '{c.squash(new_name)}'",
                         "status": "reviewed"})
    return rows, skipped


def old_linker(old):
    """A Linker built from the rows of the OLD list: it says which old CIF a source name linked to."""
    return c.Linker([dict(r) for r in old.values()])


def merge_rows(changed, old, new, release, current, old_date, new_date, today, linker=None):
    """The proposed merge rows for the renamed and dropped CIFs -> list of dicts (fields of curation/merges.csv).
    `changed` is {cif: kind}, kind `renamed` or `dropped`. `release` and `current` are lists of CSV rows (dicts).
    A source-only record of `current` that is NEW (its id is not an id of the release, and no merged id of it) merges into
    `A<cif>` (renamed) or `S<cif>` (dropped), when (a) for R, G, P: the release lists its id in `roepas_ids`,
    `registrul_nums` or `posturi_slugs` of `A<cif>`; (b) for D: `linker` (see old_linker) links its name and county to that
    CIF by a merging tier; (c) for D and the dropped CIFs only, when (b) does not cover it: its county and folded name equal
    the old ANAF name (exact, or the same `prep` key)."""
    cur = {r["id"]: r for r in current}
    heir = {}
    for r in current:
        for m in (r.get("merged_ids") or "").split(" | "):
            if m:
                heir[m] = r
    rel = {r["id"]: r for r in release}
    rel_ids = set(rel)
    for r in release:
        rel_ids.update(m for m in (r.get("merged_ids") or "").split(" | ") if m)
    is_new = lambda r: r["id"] not in rel_ids and not r["cif"]
    by_name, newd = {}, []
    for r in current:
        if is_new(r) and r["id"].startswith("D"):
            newd.append(r)
            by_name.setdefault((c.fold(r["county"]), c.fold(r["name"])), []).append(r)
            by_name.setdefault((c.fold(r["county"]), c.prep(r["name"])[1]), []).append(r)
    by_cif = {}
    if linker is not None:
        for r in newd:
            tier, idx, _, _ = linker.link(r["county"] or "", r["name"])
            if tier in ("exact", "canonical", "unit", "tokens"):
                by_cif.setdefault(linker.anaf[idx[0]]["cif"], []).append(r)
    rows = []
    for cif, kind in sorted(changed.items()):
        target = cur.get(("A" if kind == "renamed" else "S") + cif)
        if not target:
            continue
        a, recs = rel.get("A" + cif), []
        if a:
            ids = ["R" + x for x in (a["roepas_ids"] or "").split(" | ") if x]
            ids += ["G" + x for x in (a["registrul_nums"] or "").split(" | ") if x]
            ids += ["P" + x for x in (a["posturi_slugs"] or "").split(" | ") if x]
            recs += [cur.get(i) or heir.get(i) for i in ids]
            slugs = {x for x in (a["posturi_slugs"] or "").split(" | ") if x}
            recs += [r for r in current if slugs & set((r["posturi_slugs"] or "").split(" | "))]
            recs = [r for r in recs if r and is_new(r)]
        recs += by_cif.get(cif, [])
        if kind == "dropped":
            key = c.fold(old[cif]["county"])
            recs += by_name.get((key, c.fold(old[cif]["name"])), []) + by_name.get((key, c.prep(old[cif]["name"])[1]), [])
        seen = set()
        for rec in recs:
            if rec["id"] in seen or rec["id"] == target["id"] or rec["cif"]:
                continue
            seen.add(rec["id"])
            what = "renames it" if kind == "renamed" else "drops it"
            rows.append({"id": rec["id"], "kind": "merge", "target_id": target["id"], "checked_at": today,
                         "evidence": f"ANAF list of {old_date} held CIF {cif} ({c.squash(old[cif]['name'])}); "
                                     f"the list of {new_date} {what}; this source row linked to it before",
                         "new_name": ""})
    return rows


def existing_merge_ids(path):
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as fh:
        return {r["id"] for r in csv.DictReader(fh)}


def existing_aliases(path):
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as fh:
        return {(r["institution_id"], c.fold(r["alias"])) for r in csv.DictReader(fh)}


def append_rows(path, fields, rows):
    """Append `rows` to the CSV at `path` (the header exists). Keeps the line ending of the file."""
    if not rows:
        return
    text = path.read_text(encoding="utf-8")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writerows(rows)
    path.write_text(text + ("" if text.endswith("\n") else "\n") + buf.getvalue(), encoding="utf-8")


def git_csv(tag):
    text = subprocess.check_output(["git", "-C", str(ROOT), "show", f"{tag}:data/consolidated/institutii.csv"], text=True)
    return list(csv.DictReader(io.StringIO(text)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--release")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    old, new = read_list(args.old), read_list(args.new)
    od, nd = list_date(args.old), list_date(args.new)
    d = diff_lists(old, new)
    print(f"rows {od}: {len(old)}; {nd}: {len(new)}")
    print(f"added {len(d['added'])}, dropped {len(d['dropped'])}, renamed {len(d['renamed'])}")
    for f, v in d["changed"].items():
        print(f"changed {f}: {len(v)}")
    for cif in d["dropped"]:
        print(f"  - {cif} {old[cif]['county']} {old[cif]['name']}")
    rows, skipped = rename_rows(d["renamed"], new, old, od, nd, existing_aliases(c.CURATED_ALIASES))
    print(f"\nalias rows proposed: {len(rows)}; skipped renames: {len(skipped)}")
    for r in rows:
        print(f"  + {r['institution_id']},{r['alias']}  ->  {r['basis'].split(chr(39))[1]}")
    for cif, o, n, why in skipped:
        print(f"  skip {cif} {o!r} -> {n!r}: {why}")
    merges = []
    if args.release:
        current = list(csv.DictReader(c.OUT_DIR.joinpath("institutii.csv").open(encoding="utf-8", newline="")))
        changed = {**{cif: "dropped" for cif in d["dropped"]}, **{cif: "renamed" for cif, _, _ in d["renamed"]}}
        merges = merge_rows(changed, old, new, git_csv(args.release), current, od, nd,
                            datetime.date.today().isoformat(), old_linker(old))
        have = existing_merge_ids(c.CURATED_MERGES)
        merges = [m for m in merges if m["id"] not in have]
    print(f"\nmerge rows proposed: {len(merges)}")
    for r in merges:
        print(f"  + {r['id']},merge,{r['target_id']}")
    if args.write:
        append_rows(c.CURATED_ALIASES, ALIAS_FIELDS, rows)
        append_rows(c.CURATED_MERGES, MERGE_FIELDS, merges)
        print(f"\nwrote {len(rows)} rows to {c.CURATED_ALIASES} and {len(merges)} rows to {c.CURATED_MERGES}")


if __name__ == "__main__":
    main()
