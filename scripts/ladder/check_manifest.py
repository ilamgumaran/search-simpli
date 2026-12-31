#!/usr/bin/env python3
"""Walk a ladder corpus against its manifest and its needles (S9-T26).

    python3 scripts/ladder/check_manifest.py <folder holding corpus/, manifest.jsonl, needles.jsonl>

Prints a count for each kind of fault, then up to five examples of each, and
ends 0 when every count is nought, 1 when one is not. It reads the files and
judges them itself; it does not use the generator. Standard library only.
"""
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import common  # noqa: E402
import harness_corpus as hc  # noqa: E402  (the names of the kinds, not the generator)

KINDS = {
    "missing": "a file of the manifest is not in the folder",
    "unlisted": "a file in the folder is not in the manifest",
    "size": "a file's size differs from the manifest",
    "digest": "a file's SHA-256 differs from the manifest",
    "repeat": "a file repeats another's bytes and is not declared its duplicate",
    "control": "a negative control is counted as eligible text",
    "stage": "a file's stage differs from the running total",
    "total": "the eligible bytes fall short of the target",
    "needle_answer": "a needle's lines do not hold its answer",
    "needle_stage": "a needle's stage does not hold all its files",
    "needle_place": "a needle's place is not an eligible file of the manifest",
    "needle_words": "a word of an unanswerable question is in none of the lines that share its words",
    "needle_label": "a labelled needle and its file's label differ",
    "needle_fact": "a needle of two facts whose facts and places do not agree",
    "needle_other_fact": "a place of one fact holds the other fact's answer",
    "needle_missing_stated": "a line names a missing fact's subject and is not the present fact's line, or states it",
}

# Words of a question that any text holds; an unanswerable question's other
# words must all be in the lines listed for it.
COMMON_WORDS = {"a", "an", "the", "of", "is", "was", "what", "which", "who", "on", "in", "to", "it", "and"}


class Report:
    def __init__(self):
        self.counts = {kind: 0 for kind in KINDS}
        self.examples = {kind: [] for kind in KINDS}
        self.files = self.needles = 0

    def fault(self, kind: str, what: str) -> None:
        self.counts[kind] += 1
        if len(self.examples[kind]) < 5:
            self.examples[kind].append(what)

    def total(self) -> int:
        return sum(self.counts.values())

    def text(self) -> str:
        lines = [f"checked {self.files} files and {self.needles} needles"]
        for kind, count in self.counts.items():
            lines.append(f"  {kind:14} {count}")
            lines += [f"      {example}" for example in self.examples[kind]]
        lines.append(f"FAIL: {self.total()} faults" if self.total() else "OK: no fault")
        return "\n".join(lines)


def why_not_text(data: bytes, limit: int) -> str:
    """Why these bytes are no indexed text; empty when they are."""
    if len(data) > limit:
        return "over the limit"
    if not data:
        return "empty"
    if data.startswith(b"%PDF-"):
        return "a PDF"
    if b"\0" in data[:8192]:
        return "binary"
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return "not UTF-8"
    return ""


def read_jsonl(path: Path) -> list:
    with open(path, "r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def walk(corpus: Path) -> set:
    found = set()
    for folder, _, names in os.walk(corpus):
        for name in names:
            found.add((Path(folder) / name).relative_to(corpus).as_posix())
    return found


def check(top: Path) -> Report:
    report = Report()
    corpus = top / "corpus"
    rows = read_jsonl(top / "manifest.jsonl")
    header, rows = rows[0], rows[1:]
    stages = header["stages"]
    limit = header["max_file_bytes"]
    listed = {}
    digests = {}
    running = 0
    for row in rows:
        report.files += 1
        path = row["path"]
        listed[path] = row
        eligible = row["status"] == "eligible"
        if eligible:
            running += row["bytes"]
            expected = next((name for name, size in stages.items() if running <= size), "none")
            if row["stage"] != expected:
                report.fault("stage", f"{path}: {row['stage']}, running total says {expected}")
        full = corpus / path
        try:
            status = os.stat(full)
        except FileNotFoundError:
            report.fault("missing", path)
            continue
        if status.st_size != row["bytes"]:
            report.fault("size", f"{path}: {status.st_size} bytes, manifest {row['bytes']}")
        if not stat.S_IMODE(status.st_mode) & 0o444:
            if eligible:
                report.fault("control", f"{path}: cannot be read and is counted")
            continue
        data = full.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if digest != row["sha256"]:
            report.fault("digest", path)
        if not eligible:
            continue
        reason = why_not_text(data, limit)
        if reason:
            report.fault("control", f"{path}: {reason}")
        first = digests.setdefault(digest, path)
        if first != path and row.get("duplicate_of") != first:
            # A declared duplicate may name the first file or a copy of it.
            named = listed.get(row.get("duplicate_of"), {})
            if named.get("sha256") != digest:
                report.fault("repeat", f"{path} repeats {first}")
    for path in sorted(walk(corpus) - set(listed)):
        report.fault("unlisted", path)
    if running < header["target_bytes"]:
        report.fault("total", f"{running} eligible bytes, target {header['target_bytes']}")
    check_needles(top, corpus, listed, list(stages), report)
    return report


def check_needles(top: Path, corpus: Path, listed: dict, order: list, report: Report) -> None:
    cache = {}

    def data_of(path: str) -> bytes:
        if path not in cache:
            if len(cache) > 8:
                cache.clear()
            try:
                cache[path] = (corpus / path).read_bytes()
            except OSError:
                cache[path] = b""
        return cache[path]

    def lines_at(needle_id: str, place: dict):
        row = listed.get(place["path"])
        if not row or row["status"] != "eligible":
            report.fault("needle_place", f"{needle_id}: {place['path']}")
            return None
        if not place["first_line"]:
            return b""
        lines = data_of(place["path"]).split(b"\n")
        text = b"\n".join(lines[place["first_line"] - 1:place["last_line"]])
        span = data_of(place["path"])[place["first_byte"]:place["last_byte"] + 1]
        if text != span:
            report.fault("needle_answer", f"{needle_id}: lines and bytes of {place['path']} differ")
        return text

    absent = []  # (needle id, subject, words, lines of the present facts) of the facts that no file may state

    def facts_of(needle: dict) -> None:
        """A needle of two facts: one subject or two, as its kind says; two places lie in two files; each place names
        the subject of its fact, states it and not the other; the missing fact has no place, its words stand in the
        lines listed for it, and (below) its subject stands in no line but the present fact's."""
        name = needle["id"]
        facts = {fact["id"]: fact for fact in needle.get("facts", ())}
        gone = [fact for fact in facts.values() if fact.get("missing")]
        placed = {place.get("fact") for place in needle["places"]}
        if (len(facts) != 2 or len(gone) != (needle["kind"] == "two_facts_one_missing")
                or placed != {i for i, fact in facts.items() if not fact.get("missing")}):
            report.fault("needle_fact", f"{name}: facts {sorted(facts)}, places of {sorted(map(str, placed))}")
        subjects = {fact["subject"].lower() for fact in facts.values()}
        if len(subjects) != (2 if needle["kind"] == "two_facts_two_names" else 1):
            report.fault("needle_fact", f"{name}: {len(subjects)} subject(s) in a {needle['kind']}")
        paths = [place["path"] for place in needle["places"]]
        if len(set(paths)) != len(paths):
            report.fault("needle_fact", f"{name}: two places in one file")
        present = set()  # (path, line) of the facts that are there
        for place in needle["places"]:
            own = facts.get(place.get("fact"))
            text = lines_at(name, place)
            present.update((place["path"], n) for n in range(place["first_line"], place["last_line"] + 1))
            if text is None or own is None:
                continue
            if own["subject"].lower() not in re.findall(r"\w+", text.decode("utf-8", "replace").lower()):
                report.fault("needle_fact", f"{name}: {place['path']} does not name the subject of {own['id']}")
            if not own["answer"] or own["answer"].encode("utf-8") not in text:
                report.fault("needle_answer", f"{name}: {place['path']} lines {place['first_line']}")
            for other in facts.values():
                if other is not own and other["answer"] and other["answer"].encode("utf-8") in text:
                    report.fault("needle_other_fact", f"{name}: {place['path']} holds the answer of {other['id']}")
        for fact in gone:
            text = b" ".join(filter(None, (lines_at(name, place) for place in needle.get("seen_in", ()))))
            missing = {w.lower() for w in fact["words"]} - set(re.findall(r"\w+", text.decode("utf-8", "replace").lower()))
            if missing:
                report.fault("needle_words", f"{name}: {sorted(missing)}")
            absent.append((name, fact["subject"].lower(), {w.lower() for w in fact["words"]}, present))

    for needle in read_jsonl(top / "needles.jsonl"):
        report.needles += 1
        name, kind = needle["id"], needle["kind"]
        answer = needle["answer"].encode("utf-8")
        for field in ("places", "superseded", "seen_in"):
            for place in needle.get(field, ()):
                row = listed.get(place["path"])
                if row and order.index(row["stage"]) > order.index(needle["stage"]):
                    report.fault("needle_stage", f"{name}: {needle['stage']} but {place['path']} is {row['stage']}")
        if kind in hc.FACT_KINDS:
            facts_of(needle)
            continue
        for place in needle["places"]:
            text = lines_at(name, place)
            if text is None:
                continue
            if kind == "filename_only":
                if answer not in Path(place["path"]).name.encode("utf-8") or answer in data_of(place["path"]):
                    report.fault("needle_answer", f"{name}: the answer is not in the name alone")
            elif answer not in text:
                report.fault("needle_answer", f"{name}: {place['path']} lines {place['first_line']}")
        if kind == "labelled":
            wanted = set(needle.get("asker", {}).get("labels", ()))
            for place in needle["places"]:
                held = set(listed.get(place["path"], {}).get("labels", ()))
                if not held or not held <= wanted:
                    report.fault("needle_label", f"{name}: {place['path']}")
        if kind == "unanswerable":
            text = b" ".join(filter(None, (lines_at(name, place) for place in needle.get("seen_in", ()))))
            words = set(re.findall(r"\w+", needle["question"].lower()))
            held = set(re.findall(r"\w+", text.decode("utf-8", "replace").lower()))
            missing = words - held - COMMON_WORDS
            if missing or not text:
                report.fault("needle_words", f"{name}: {sorted(missing)}")
    if absent:  # one pass over every eligible file, for all the missing facts together
        for path, row in listed.items():
            if row["status"] != "eligible":
                continue
            data = data_of(path).lower()
            here = [a for a in absent if a[1].encode("utf-8") in data]
            for number, line in enumerate(data.decode("utf-8", "replace").split("\n"), 1) if here else ():
                held = set(re.findall(r"\w+", line))
                for name, subject, words, present in here:
                    if subject in held and (words <= held or (path, number) not in present):
                        report.fault("needle_missing_stated", f"{name}: {path}")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: check_manifest.py <folder with corpus/, manifest.jsonl, needles.jsonl>", file=sys.stderr)
        return 2
    try:
        report = check(Path(argv[0]))
    except (OSError, ValueError, KeyError, IndexError) as error:
        print(f"check_manifest: cannot check: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    print(report.text())
    return 1 if report.total() else 0


if __name__ == "__main__":
    sys.exit(main())
