"""The one reader of a corpus's manifest and needles file (S9-T27).

Both files are made by another task (S9-T26, its ruling 7), which fixes what
they hold and not the names of their fields. EVERY assumption about a field
name, a stage name or a kind name is in this module, so the two are joined by
changing it alone.

The manifest is JSON lines: a header line, then a line a file. The needles
file is JSON lines: a line a needle. Line numbers start at 1 and both ends of a
range are included; byte offsets start at 0 and both ends are included.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import NamedTuple

# Field names, the first of each tuple being what this harness writes.
HEADER = {"generator_version": "generator_version", "seed": "seed", "track_shares": "track_shares", "commit": "commit"}
FILE = {"path": "path", "bytes": "bytes", "sha256": "sha256", "stage": "stage", "status": "status"}
NEEDLE = {"id": "id", "kind": "kind", "question": "question", "places": "places", "stage": "stage", "asker": "asker"}
PLACE = {"path": "path", "first_line": "first_line", "last_line": "last_line",
         "first_byte": "first_byte", "last_byte": "last_byte"}
ELIGIBLE = "eligible"  # the value of `status` for a file that should be indexed; any other value is the reason
# Kind names, by the meaning the harness gives them.
KINDS = {"identifier": "identifier", "name": "name", "two_files": "two_files", "superseded": "superseded",
         "no_answer": "no_answer", "filename": "filename", "label": "label"}
STAGE_NAMES = {"smoke": 100_000_000}


class CorpusError(ValueError):
    pass


class FileLine(NamedTuple):
    path: str
    bytes: int
    sha256: str
    stage: str
    status: str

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
        """path -> labels a caller needs: the expected places of the needles that name an asker."""
        out: dict = {}
        for needle in self.needles:
            if needle.kind == KINDS["label"]:
                for place in needle.places:
                    out[place.path] = tuple(sorted(set(out.get(place.path, ())) | set(needle.asker)))
        return out


def stage_bytes(stage: str) -> int:
    if stage in STAGE_NAMES:
        return STAGE_NAMES[stage]
    match = re.fullmatch(r"(\d+)\s*(KB|MB|GB)", stage, re.IGNORECASE)
    if not match:
        raise CorpusError("unknown stage name %r" % stage)
    return int(match.group(1)) * {"KB": 10 ** 3, "MB": 10 ** 6, "GB": 10 ** 9}[match.group(2).upper()]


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


def read(manifest: Path, needles: Path) -> Corpus:
    manifest, needles = Path(manifest), Path(needles)
    records = list(_lines(manifest))
    if not records:
        raise CorpusError("the manifest is empty")
    header = _need(records[0][1], HEADER, "the manifest's first line")
    files = []
    seen = set()
    for number, record in records[1:]:
        got = _need(record, FILE, "manifest line %d" % number)
        if got["path"] in seen:
            raise CorpusError("manifest names %r twice" % got["path"])
        seen.add(got["path"])
        files.append(FileLine(got["path"], int(got["bytes"]), got["sha256"], got["stage"], got["status"]))
    out_needles = []
    ids = set()
    for number, record in _lines(needles):
        got = _need(record, NEEDLE, "needles line %d" % number, optional=("asker",))
        if got["id"] in ids:
            raise CorpusError("needle id %r twice" % got["id"])
        ids.add(got["id"])
        places = []
        for place in got["places"]:
            p = _need(place, PLACE, "a place of needle %r" % got["id"])
            places.append(Place(p["path"], int(p["first_line"]), int(p["last_line"]),
                                int(p["first_byte"]), int(p["last_byte"])))
        asker = got["asker"]
        asker = () if asker is None else ((asker,) if isinstance(asker, str) else tuple(asker))
        out_needles.append(Needle(got["id"], got["kind"], got["question"], tuple(places), got["stage"], asker))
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
        data = path.read_bytes()
        if len(data) != line.bytes or hashlib.sha256(data).hexdigest() != line.sha256:
            wrong.append((line.path, "bytes differ"))
    return wrong
