#!/usr/bin/env python3
"""S6-T28 Part 2 (CAP-27): the profile fixtures, one invented file per kind and per edge, with the expected record
of each.

The files are ADR 0007 section 4.1's twenty (`scripts/prototypes/s6t28/profile_v1.py`, `FIXTURES`), with the
orchestrator's rulings applied (P6 `months`, P7 `title`, P8 the two list fixtures), and two more edges for those
rulings: `notes/months.txt` (more than 24 months, so `months_more` is not 0) and `notes/front.md` (front matter and
no heading, so the title is the first line after it).

The expected records are the prototype's rules as accepted in Part 1, with P6 and P7, written once before the engine
and the Python reference were built; the tests compare both against them, field by field. `modified_ms` is `null`
here (a test sets or ignores the files' times); `terms` are scored with the twenty-two files as the one visible scope
(the chunk counts of the reference chunker, as the engine's BM25 uses).

Usage:

    python3 scripts/gen_profile_fixtures.py --write    # fixtures/profile/folder/ and fixtures/profile/expected.jsonl
    python3 scripts/gen_profile_fixtures.py --check    # exit 1 when either differs from what this script writes
"""

from __future__ import annotations

import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "prototypes" / "s6t28"))

import profile_v1  # noqa: E402

FOLDER = ROOT / "fixtures" / "profile" / "folder"
EXPECTED = ROOT / "fixtures" / "profile" / "expected.jsonl"


def _months_text() -> bytes:
    lines = [f"Meter read on {year}-{month:02d}-0{1 + (month % 7)}."
             for year in (2024, 2025, 2026) for month in range(1, 13) if (year, month) <= (2026, 2)]
    return ("\n".join(lines[:26]) + "\n").encode("utf-8")


EXTRA: list[tuple[str, bytes, str]] = [
    ("notes/months.txt", _months_text(), "edge (P6): 26 distinct months, so the earliest 2 are counted in months_more"),
    ("notes/front.md", b"---\ntitle: kept out\nowner: someone\n---\n\nAll the plant pots go in the shed by October.\n"
     b"The hose stays out.\n", "edge (P7, P11): front matter and no heading; the title is the first line after it"),
]


def fixtures() -> list[tuple[str, bytes, str]]:
    return list(profile_v1.FIXTURES) + EXTRA


def expected() -> list[dict]:
    items = fixtures()
    files = {path: data for path, data, _ in items}
    statistics = profile_v1.statistics_of(files)
    hashes = collections.Counter(hashlib.sha256(b).hexdigest() for b in files.values())
    out = []
    for path, data, what in sorted(items, key=lambda item: item[0].encode("utf-8")):
        record = profile_v1.record(path, data, modified_ms=None,
                                   same_as=hashes[hashlib.sha256(data).hexdigest()] - 1, statistics=statistics)
        out.append({"fixture": what, "rule": profile_v1.decide(path, data)["rule"], "record": record})
    return out


def render() -> str:
    return "".join(profile_v1.canonical(item) + "\n" for item in expected())


def main(argv: list[str]) -> int:
    if argv == ["--write"]:
        for path, data, _ in fixtures():
            target = FOLDER / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        EXPECTED.write_text(render(), encoding="utf-8")
        print(f"wrote {len(fixtures())} files under {FOLDER.relative_to(ROOT)} and {EXPECTED.relative_to(ROOT)}")
        return 0
    if argv == ["--check"]:
        bad = [path for path, data, _ in fixtures() if (FOLDER / path).read_bytes() != data]
        on_disk = sorted(p.relative_to(FOLDER).as_posix() for p in FOLDER.rglob("*") if p.is_file())
        if on_disk != sorted(path for path, _, _ in fixtures()):
            bad.append("the folder's file list")
        if EXPECTED.read_text(encoding="utf-8") != render():
            bad.append(str(EXPECTED.relative_to(ROOT)))
        for item in bad:
            print(f"differs: {item}", file=sys.stderr)
        return 1 if bad else 0
    print(__doc__.split("Usage:")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
