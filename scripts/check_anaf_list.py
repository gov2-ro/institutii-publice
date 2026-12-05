#!/usr/bin/env python3
"""Say whether data.gov.ro has a newer ANAF list of public entities than the one that consolidate.py reads.

Usage: python3 scripts/check_anaf_list.py [--download]
Makes one API call (CKAN package_show). Changes nothing unless you give --download.
Exit 0: our list is the newest. Exit 1: a newer list exists. Exit 2: an error.
--download saves the newest file to docs/reference/ under its published name and prints its SHA-256.
It never edits consolidate.py: set ANAF_LIST there yourself.
"""
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://data.gov.ro/api/3/action/package_show?id=listaentitatipublice"
UA = "institutii-publice-check"
FILE_DATE = re.compile(r"(\d{2})(\d{2})(\d{4})$")


def name_date(name):
    """'lista_ep_portal_01112026.xls' -> '2026-11-01'; None if the stem does not end in DDMMYYYY."""
    stem = re.sub(r"\.[A-Za-z0-9]+$", "", (name or "").strip())
    m = FILE_DATE.search(stem)
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None


def list_resources(package):
    """Resources of a package_show answer that have a URL, as dicts with file, date, url, size, created.
    The date is the one in the file name; `created` is the fallback."""
    out = []
    for r in package["result"]["resources"]:
        url = r.get("url") or ""
        if not url:
            continue
        file = url.rsplit("/", 1)[-1]
        created = (r.get("created") or "")[:10]
        out.append({"file": file, "date": name_date(file) or created, "url": url,
                    "size": r.get("size"), "created": r.get("created")})
    return sorted(out, key=lambda x: (x["date"], x["created"] or ""))


def compare(current_file, resources):
    """(status, newest). Status: 'current' if the newest list has the date of ours, else 'newer'."""
    if not resources:
        raise ValueError("no resource with a URL")
    newest = resources[-1]
    ours = name_date(current_file)
    if ours is None:
        raise ValueError(f"no date in the file name {current_file!r}")
    return ("current" if newest["date"] <= ours else "newer"), newest


def current_list_name():
    sys.path.insert(0, str(ROOT / "scripts"))
    import consolidate
    return consolidate.ANAF_LIST.name


def main(argv):
    download = "--download" in argv
    try:
        req = urllib.request.Request(API, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            package = json.load(resp)
        ours = current_list_name()
        status, newest = compare(ours, list_resources(package))
    except Exception as e:                      # network, JSON or shape errors: exit 2
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"input list : {ours} ({name_date(ours)})")
    print(f"newest list: {newest['file']} ({newest['date']})")
    print(f"url        : {newest['url']}")
    print(f"size       : {newest['size']}")
    print(f"created    : {newest['created']}")
    if not download:
        print("Our list is the newest." if status == "current" else "A newer list exists. Run with --download.")
        return 0 if status == "current" else 1
    target = ROOT / "docs/reference" / newest["file"]
    req = urllib.request.Request(newest["url"], headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = resp.read()
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if newest["size"] is not None and len(data) != int(newest["size"]):
        print(f"error: got {len(data)} bytes, metadata says {newest['size']}. File not saved.", file=sys.stderr)
        return 2
    target.write_bytes(data)
    print(f"saved      : {target} ({len(data)} bytes)")
    print(f"sha256     : {hashlib.sha256(data).hexdigest()}")
    if status == "newer":
        print(f"Next: set ANAF_LIST in scripts/consolidate.py to docs/reference/{newest['file']}, and the anaf copy_date in SOURCES.")
    return 1 if status == "newer" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
