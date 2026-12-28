"""The one reader of a corpus's manifest and needles file (S9-T27).

Both files are written by `gen_corpus.py` (the fields are on
`docs/ladder/README.md`), and by `harness_smokecorpus.py` for the tests. Every
assumption about a field name, a stage name or a kind name is in this module.

The manifest is JSON lines: a header line, then a line a file. The needles
file is JSON lines: a line a needle. Line numbers start at 1 and both ends of a
range are included; byte offsets start at 0 and both ends are included.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import NamedTuple

import common

HEADER = {"generator_version": "generator_version", "seed": "seed", "track_shares": "track_shares", "commit": "commit"}
FILE = {"path": "path", "bytes": "bytes", "sha256": "sha256", "stage": "stage", "status": "status"}
NEEDLE = {"id": "id", "kind": "kind", "question": "question", "places": "places", "stage": "stage", "asker": "asker"}
PLACE = {"path": "path", "first_line": "first_line", "last_line": "last_line",
         "first_byte": "first_byte", "last_byte": "last_byte"}
ELIGIBLE = "eligible"  # the value of `status` for a file that should be indexed; any other value is the reason
KINDS = ("identifier", "name", "two_files", "changed", "unanswerable", "filename_only", "labelled")
# Kinds of two different facts, both needed, planted only when asked for. In the last, one of the two is in no file.
# The other kinds of two places state one fact twice.
FACT_KINDS = ("two_facts_one_name", "two_facts_two_names", "two_facts_one_missing")
STAGE_BYTES = dict(common.STAGES)


class CorpusError(ValueError):
    pass


class FileLine(NamedTuple):
    path: str
    bytes: int
    sha256: str
    stage: str
    status: str
    labels: tuple = ()  # what a caller must hold to see the file

    @property
    def eligible(self) -> bool:
        return self.status == ELIGIBLE


class Place(NamedTuple):
    path: str
    first_line: int
    last_line: int
    first_byte: int
    last_byte: int


class Needle(NamedTuple):
    id: str
    kind: str
    question: str
    places: tuple
    stage: str
    asker: tuple  # labels of the caller who may see it; () for anyone
    superseded: tuple = ()  # `changed`: the older places
    seen_in: tuple = ()  # `unanswerable`: lines that hold the words and do not answer
    answer: str = ""


class Corpus(NamedTuple):
    header: dict
    files: list
    needles: list
    manifest_sha256: str
    needles_sha256: str

    def eligible_files(self, stage: str) -> list:
        return [f for f in self.files if f.eligible and within(f.stage, stage)]

    def offered_files(self, stage: str) -> list:
        return [f for f in self.files if within(f.stage, stage)]

    def stage_needles(self, stage: str) -> list:
        return [n for n in self.needles if within(n.stage, stage)]

    def labels_by_path(self) -> dict:
        """path -> labels a caller needs, from the manifest's file lines."""
        return {f.path: f.labels for f in self.files if f.labels}


def unlisted_files(corpus: Corpus, folder: Path) -> list:
    """Files under the folder that no line of the manifest names."""
    listed = {f.path for f in corpus.files}
    found = []
    for top, _dirs, names in os.walk(str(folder)):
        for name in names:
            relative = os.path.relpath(os.path.join(top, name), str(folder)).replace(os.sep, "/")
            if relative not in listed:
                found.append(relative)
    return sorted(found)


def stage_bytes(stage: str) -> int:
    if stage not in STAGE_BYTES:
        raise CorpusError("unknown stage name %r" % stage)
    return STAGE_BYTES[stage]


def within(stage_of_item: str, stage: str) -> bool:
    return stage_bytes(stage_of_item) <= stage_bytes(stage)


def _lines(path: Path):
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                yield number, json.loads(line)
            except ValueError as exc:
                raise CorpusError("%s line %d is not JSON: %s" % (Path(path).name, number, exc))


def _need(record: dict, names: dict, what: str, optional=()) -> dict:
    out = {}
    for meaning, name in names.items():
        if name not in record:
            if meaning in optional:
                out[meaning] = None
                continue
            raise CorpusError("%s has no field %r" % (what, name))
        out[meaning] = record[name]
    return out


def _places(records, needle_id) -> tuple:
    out = []
    for place in records:
        p = _need(place, PLACE, "a place of needle %r" % needle_id)
        out.append(Place(p["path"], int(p["first_line"]), int(p["last_line"]),
                         int(p["first_byte"]), int(p["last_byte"])))
    return tuple(out)


def read(manifest: Path, needles: Path) -> Corpus:
    manifest, needles = Path(manifest), Path(needles)
    records = list(_lines(manifest))
    if not records:
        raise CorpusError("the manifest is empty")
    _need(records[0][1], HEADER, "the manifest's first line")
    header = dict(records[0][1])
    files = []
    seen = set()
    for number, record in records[1:]:
        got = _need(record, FILE, "manifest line %d" % number)
        if got["path"] in seen:
            raise CorpusError("manifest names %r twice" % got["path"])
        seen.add(got["path"])
        files.append(FileLine(got["path"], int(got["bytes"]), got["sha256"], got["stage"], got["status"],
                              tuple(record.get("labels", ()))))
    out_needles = []
    ids = set()
    for number, record in _lines(needles):
        got = _need(record, NEEDLE, "needles line %d" % number, optional=("asker",))
        if got["id"] in ids:
            raise CorpusError("needle id %r twice" % got["id"])
        ids.add(got["id"])
        asker = got["asker"]
        if asker is not None and not isinstance(asker, dict):
            raise CorpusError("needle %r: asker is not an object with labels" % got["id"])
        out_needles.append(Needle(got["id"], got["kind"], got["question"], _places(got["places"], got["id"]),
                                  got["stage"], () if asker is None else tuple(asker["labels"]),
                                  _places(record.get("superseded", ()), got["id"]),
                                  _places(record.get("seen_in", ()), got["id"]), str(record.get("answer", ""))))
    return Corpus(header, files, out_needles, hashlib.sha256(manifest.read_bytes()).hexdigest(),
                  hashlib.sha256(needles.read_bytes()).hexdigest())


def verify_files(corpus: Corpus, folder: Path, stage: str) -> list:
    """The stage's manifest lines that the folder does not hold byte for byte, as (path, why)."""
    wrong = []
    for line in corpus.offered_files(stage):
        path = Path(folder) / line.path
        if not path.is_file():
            wrong.append((line.path, "missing"))
            continue
        try:
            data = path.read_bytes()
        except OSError:
            if line.status != "unreadable":
                wrong.append((line.path, "cannot be read"))
            continue
        if len(data) != line.bytes or hashlib.sha256(data).hexdigest() != line.sha256:
            wrong.append((line.path, "bytes differ"))
    return wrong
