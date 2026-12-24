#!/usr/bin/env python3
"""The keeper of held-out cases (the vision's tool TB-04, task S9-T1).

    freeze --cases C --record R --outside O      salt and digest the held-out cases, once
    split  --cases C                             which case the rule holds out
    run    --record R --outside O --commit H --attempt N --who W --scorer PROG [ARG ...]

C is a JSON object {"cases": [...]}. A case is an object with an `id`, a `kind`, optionally `groups` (a list of further
public names, such as a language) and whatever else it holds: question, answers, lines. Ids, kinds and group names are
published; everything else of a held-out case stays in O, which lies outside every git working tree.

R is the public record: ids, kinds, groups, split, one SHA-256 over salt and case for each held-out case, and the tuning
cases whole, with one SHA-256 over them. O holds the held-out cases and their salts. Beside O the tool writes the log
(`O.log.jsonl`), the rows of each attempt (`O.attempt-N.rows.json`) and what the scorer said on its error output
(`O.attempt-N.scorer-stderr`). A freeze ended by a signal between its two writes (SIGTERM, SIGKILL, SIGHUP) leaves O, and
the next freeze refuses until a person takes it away.

The scorer is a program of the caller's. It gets {"commit": H, "budgets": [...], "cases": [...]} on its input and answers
{"results": {id: {budget: [new way complete, old way complete]}}}. It is trusted: it sees the held-out cases.

The scorer and what it starts run in a session of their own and are killed when the keeper is interrupted or ends by a
signal, SIGKILL too (by a second small process, the guard, that sees the keeper go). Not reached: a process of the
scorer's that leaves that process group, and any process if the guard is killed as well. After a normal end of the scorer
nothing is killed, so a process it started and left lives on.

An attempt is used from the moment its line is in the log: also when the run is interrupted, when the scorer ends with an
error, and when its answer has the wrong form.

The withholding of small totals looks at adding and subtracting, not at counting: when few cases are won, a total can
still fix a case of a small overlap (at the planned sizes S9-T1's tester found this for a total over two cases in 1.02 %
of runs at 2 % won, and in none from 10 % won).

What the tool prints or raises never holds a question, an answer, a path of a case or a path given to it. It keeps honest
people honest: whoever can open O can read it, and whoever can write the log can edit it.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import fcntl
import functools
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

RECORD_SCHEMA = "held-out-record-v1"
OUTSIDE_SCHEMA = "held-out-keeper-v1"
BUDGETS = (2000, 6000, 20000)
SALT_BYTES = 16
MAX_ATTEMPTS = 2
WITHHOLD_UNDER = 3  # as `local_context_score.py`: a total over 1 or 2 cases is withheld
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ID_MAX = 40
COMMIT = re.compile(r"[0-9a-f]{7,40}")
WHO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
# The guard of the scorer: it reads the scorer's process group, then waits. A byte says the keeper is done with the scorer;
# the end of the input without one says the keeper is gone, and the group is killed.
GUARD = """
import os, signal, sys
group = sys.stdin.buffer.readline()
if group[-1:].isspace() and not sys.stdin.buffer.read(1):  # a whole line, or no scorer was started
    try:
        os.killpg(int(group), signal.SIGKILL)
    except OSError:
        pass
"""


class KeeperError(Exception):
    """A refusal. Its message is made of fixed words, numbers, and names that the public record already holds."""


def _sealed(fn):
    """Lets nothing but a fresh KeeperError out: no library message, no chained exception, no frame that held a case."""
    @functools.wraps(fn)
    def call(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except KeeperError as error:
            failure = KeeperError(str(error))
        except Exception as error:
            failure = KeeperError(f"internal error ({type(error).__name__})")
        raise failure
    return call


# Files ------------------------------------------------------------------------------------------------------------------

def _no_duplicates(pairs):
    if len({k for k, _ in pairs}) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def _no_constant(_):
    raise ValueError("not a number of JSON")


def _parse(data: bytes, what: str, after: str = ""):
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_no_duplicates, parse_constant=_no_constant)
    except (ValueError, RecursionError):
        pass
    raise KeeperError(f"{what} is not UTF-8 JSON with each key once{after}")


def _read(path: Path, what: str):
    try:
        data = Path(path).read_bytes()
    except OSError:
        data = None
    if data is None:
        raise KeeperError(f"{what} cannot be read")
    return _parse(data, what)


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _writable(value) -> bool:
    """False for text that JSON can read and UTF-8 cannot write (half of a surrogate pair)."""
    try:
        canonical(value)
        return True
    except (ValueError, RecursionError):
        return False


def _in_git_tree(target: Path) -> bool:
    """True in this repository or any git working tree. Folders are compared as files, so another spelling of their names
    is no way in."""
    return any((folder / ".git").exists() or (folder.exists() and os.path.samefile(folder, ROOT))
               for folder in (target, *target.parents))


def _outside(path: Path) -> Path:
    """The resolved path, refused if it lies in this repository or in any git working tree (another checkout of the public
    repository is as public as this one)."""
    target = Path(path).resolve()
    if _in_git_tree(target):
        raise KeeperError("the outside place is inside the repository or another git working tree")
    return target


def _beside(outside: Path, suffix: str) -> Path:
    return _outside(outside.with_name(outside.name + suffix))


def _create(path: Path, data: bytes, mode: int, what: str) -> None:
    """Writes a new file; nothing is ever overwritten. A file that cannot be written whole is taken away again."""
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    except OSError:
        fd = None
    if fd is None:
        raise KeeperError(f"{what} cannot be made: it is there already, or its folder is not")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        os.unlink(str(path))  # O_EXCL: this call made it
        raise


def _pretty(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


# Cases and the split ----------------------------------------------------------------------------------------------------

def _name(value) -> bool:
    return isinstance(value, str) and len(value) <= ID_MAX and ID.fullmatch(value) is not None


def _check_public_fields(case, number: int) -> None:
    if not isinstance(case, dict):
        raise KeeperError(f"case number {number} is not an object")
    groups = case.get("groups", [])
    if not (_name(case.get("id")) and _name(case.get("kind"))):
        raise KeeperError(f"case number {number}: id and kind are lower-case letters, digits and hyphens, at most {ID_MAX}")
    if not (isinstance(groups, list) and all(_name(g) for g in groups) and len(set(groups)) == len(groups)):
        raise KeeperError(f"case number {number}: groups is a list of different names of the same form as a kind")


def read_cases(path: Path) -> list[dict]:
    top = _read(path, "the cases file")
    cases = top.get("cases") if isinstance(top, dict) else None
    if not isinstance(cases, list) or not cases:
        raise KeeperError("the cases file holds no list `cases`")
    for number, case in enumerate(cases, 1):
        _check_public_fields(case, number)
        if not _writable(case):
            raise KeeperError(f"case number {number} holds text that UTF-8 cannot write")
    if len({c["id"] for c in cases}) != len(cases):
        raise KeeperError("two cases have one id")
    return cases


def split_of(cases: list[dict]) -> dict[str, str]:
    """By digest of the id, in each kind by itself: a third (to the nearest case) tunes, the rest is held out."""
    kinds: dict[str, list[str]] = {}
    for case in cases:
        kinds.setdefault(case["kind"], []).append(case["id"])
    out = {}
    for ids in kinds.values():
        ids.sort(key=lambda i: hashlib.sha256(i.encode("utf-8")).hexdigest())
        tuning = (len(ids) + 1) // 3
        for place, identity in enumerate(ids):
            out[identity] = "tuning" if place < tuning else "held_out"
    return out


def case_digest(salt: bytes, case: dict) -> str:
    return hashlib.sha256(salt + canonical(case)).hexdigest()


# Freeze -----------------------------------------------------------------------------------------------------------------

@_sealed
def freeze(cases_path: Path, record_path: Path, outside_path: Path) -> tuple[int, int]:
    """Returns (tuning, held out)."""
    outside = _outside(outside_path)
    cases = sorted(read_cases(cases_path), key=lambda c: c["id"])
    if _in_git_tree(Path(cases_path).resolve()):
        print("held_out_keeper: warning: the cases file is inside a git working tree; one commit of it ends the blindness",
              file=sys.stderr)
    split = split_of(cases)
    record = {"schema": RECORD_SCHEMA, "cases": [], "tuning_cases": [c for c in cases if split[c["id"]] == "tuning"]}
    held = []
    for case in cases:
        line = {"id": case["id"], "kind": case["kind"], "groups": case.get("groups", []), "split": split[case["id"]]}
        if split[case["id"]] == "held_out":
            salt = secrets.token_bytes(SALT_BYTES)
            line["sha256"] = case_digest(salt, case)
            held.append({"id": case["id"], "salt": salt.hex(), "case": case})
        record["cases"].append(line)
    if not held:
        raise KeeperError("the rule holds no case out")
    record["tuning_sha256"] = _tuning_digest(record["tuning_cases"])
    if os.path.lexists(str(record_path)) or os.path.lexists(str(outside_path)):
        raise KeeperError("the record or the outside file is there already; a frozen set is never written over")
    kept = {"schema": OUTSIDE_SCHEMA, "record_sha256": _record_digest(record), "cases": held}
    record_bytes, kept_bytes = _pretty(record), _pretty(kept)
    if not Path(record_path).resolve().parent.is_dir():  # before the outside file is made, not after
        raise KeeperError("the record's folder is not there")
    _create(outside, kept_bytes, 0o600, "the outside file")
    try:
        _create(Path(record_path), record_bytes, 0o644, "the record")
    except BaseException as error:
        os.unlink(str(outside))  # made just above by this freeze, so never a file that was there before
        if not isinstance(error, Exception):
            raise
        raise KeeperError("the record cannot be written in the record's folder; "
                          "the outside file made by this freeze is taken away") from None
    return len(cases) - len(held), len(held)


def _record_digest(record: dict) -> str:
    """Over the public lines, in the order of their ids, so that a reordered file is the same record, and over the digest
    of the tuning cases if the record holds one (a record frozen before there was one does not)."""
    lines = sorted(record["cases"], key=lambda line: line["id"])
    covered = [lines, record["tuning_sha256"]] if "tuning_sha256" in record else lines
    return hashlib.sha256(canonical(covered)).hexdigest()


def _tuning_digest(cases) -> str | None:
    """Over the tuning cases in any order; None for what is no list that could have been frozen."""
    if not (isinstance(cases, list) and _writable(cases)):
        return None
    return hashlib.sha256(b"\n".join(sorted(canonical(case) for case in cases))).hexdigest()


# Check ------------------------------------------------------------------------------------------------------------------

def _read_record(path: Path) -> dict:
    record = _read(path, "the record")
    lines = record.get("cases") if isinstance(record, dict) else None
    if not isinstance(lines, list) or record.get("schema") != RECORD_SCHEMA:
        raise KeeperError("the record is not one of this tool's")
    for number, line in enumerate(lines, 1):
        _check_public_fields(line, number)
    if len({line["id"] for line in lines}) != len(lines):
        raise KeeperError("the record names one id twice")
    split = split_of(lines)
    if any(line.get("split") != split[line["id"]] for line in lines):
        raise KeeperError("the record's split is not the rule's")
    if "tuning_sha256" in record:
        digest = _tuning_digest(record.get("tuning_cases"))
        if digest is None or record["tuning_sha256"] != digest:
            raise KeeperError("the record's tuning cases differ from their frozen digest")
    return record


def _checked_cases(record: dict, outside: Path) -> list[tuple[dict, dict]]:
    """Every held-out case against its frozen digest, in the order of the ids; stops at the first that differs."""
    kept = _read(outside, "the outside file")
    entries = kept.get("cases") if isinstance(kept, dict) else None
    if not isinstance(entries, list) or kept.get("schema") != OUTSIDE_SCHEMA:
        raise KeeperError("the outside file is not one of this tool's")
    lines = sorted((x for x in record["cases"] if x["split"] == "held_out"), key=lambda x: x["id"])
    wanted = {line["id"] for line in lines}
    by_id: dict[str, dict] = {}
    for number, entry in enumerate(entries, 1):
        identity = entry.get("id") if isinstance(entry, dict) else None
        if not isinstance(identity, str) or identity not in wanted:
            raise KeeperError(f"entry number {number} of the outside file is no held-out case of the record")
        if identity in by_id:
            raise KeeperError(f"case {identity} is twice in the outside file")
        by_id[identity] = entry
    checked = []
    for line in lines:
        identity = line["id"]
        if identity not in by_id:
            raise KeeperError(f"case {identity} is missing from the outside file")
        salt, case = by_id[identity].get("salt"), by_id[identity].get("case")
        if not (isinstance(salt, str) and re.fullmatch(f"[0-9a-f]{{{2 * SALT_BYTES}}}", salt)):
            raise KeeperError(f"case {identity} has no salt of {SALT_BYTES} bytes")
        if not isinstance(case, dict) or case_digest(bytes.fromhex(salt), case) != line.get("sha256"):
            raise KeeperError(f"case {identity} differs from its frozen digest")
        if (case.get("id"), case.get("kind"), case.get("groups", [])) != (identity, line["kind"], line["groups"]):
            raise KeeperError(f"case {identity}: the record's kind or groups are not the case's")
        checked.append((line, case))
    if not lines or kept.get("record_sha256") != _record_digest(record):
        raise KeeperError("the record is not the one that was frozen with this outside file")
    return checked


# What may be published ----------------------------------------------------------------------------------------------------

def _rank(rows: list[list[int]]) -> int:
    matrix = [[Fraction(v) for v in row] for row in rows]
    rank = 0
    for column in range(len(matrix[0]) if matrix else 0):
        pivot = next((r for r in range(rank, len(matrix)) if matrix[r][column]), None)
        if pivot is None:
            continue
        matrix[rank], matrix[pivot] = matrix[pivot], matrix[rank]
        for r in range(rank + 1, len(matrix)):
            factor = matrix[r][column] / matrix[rank][column]
            matrix[r] = [a - factor * b for a, b in zip(matrix[r], matrix[rank])]
        rank += 1
    return rank


def lays_open(sets: list[frozenset]) -> bool:
    """True if adding and subtracting totals over these sets of cases can give a number that rests on 1 or 2 cases.

    Cases that lie in the same sets are one column (`atom`). Such a number exists for the atoms Z if the totals, without the
    columns of Z, have a smaller rank than with them."""
    atoms: dict[tuple, int] = {}
    for case in frozenset().union(*sets):
        signature = tuple(case in s for s in sets)
        atoms[signature] = atoms.get(signature, 0) + 1
    columns = sorted(atoms)
    rows = [[int(column[i]) for column in columns] for i in range(len(sets))]
    full = _rank(rows)
    small = [(i,) for i, c in enumerate(columns) if atoms[c] < WITHHOLD_UNDER]
    singles = [i for i, c in enumerate(columns) if atoms[c] == 1]
    small += list(combinations(singles, 2))
    return any(_rank([[v for i, v in enumerate(row) if i not in gone] for row in rows]) < full for gone in small)


def published_groups(lines: list[dict]) -> tuple[list[tuple[str, frozenset]], list[tuple[str, frozenset]]]:
    """(published, withheld), each a list of (name, ids), from the public record alone and never from an outcome. The total
    comes first, then kinds and groups from the largest; one is published only if nothing is laid open with those before.
    The three budgets cover the same cases, so one decision holds for all of them."""
    groups: dict[str, set] = {}
    for line in lines:
        groups.setdefault(f"kind {line['kind']}", set()).add(line["id"])
        for group in line["groups"]:
            groups.setdefault(f"group {group}", set()).add(line["id"])
    order = [("all", frozenset(line["id"] for line in lines))]
    order += sorted(((k, frozenset(v)) for k, v in groups.items()), key=lambda g: (-len(g[1]), g[0]))
    published, withheld = [], []
    for name, ids in order:
        # Without a total nothing is published: a set of fewer than 3 cases has no total to give.
        if (published or name == "all") and not lays_open([s for _, s in published] + [ids]):
            published.append((name, ids))
        else:
            withheld.append((name, ids))
    return published, withheld


def interval(won: int, lost: int, equal: int) -> tuple[int, int]:
    """The 95 % paired bootstrap interval of (won - lost), in cases: the 2.5 % and 97.5 % points of the sum of n draws with
    replacement from the n paired differences. Counted exactly over all n**n draws, which is what drawing 10,000 times
    approximates; so no seed, and two runs of one state give one interval."""
    n = won + lost + equal
    ways = {0: 1}
    for _ in range(n):
        after: dict[int, int] = {}
        for total, count in ways.items():
            for step, weight in ((1, won), (0, equal), (-1, lost)):
                if weight:
                    after[total + step] = after.get(total + step, 0) + count * weight
        ways = after
    draws, seen, low = n ** n, 0, None
    for total in sorted(ways):
        seen += ways[total]
        if low is None and seen * 1000 >= draws * 25:
            low = total
        if seen * 1000 >= draws * 975:
            return low, total
    raise KeeperError("no interval of no cases")


# Run ----------------------------------------------------------------------------------------------------------------------

def _take_attempt(log: Path, attempt: int, commit: str, who: str, unwritten: tuple[Path, ...]) -> None:
    """Adds the attempt's line before the scorer sees a case: a run that stops half-way has used its attempt."""
    try:
        fd = os.open(str(log), os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    except OSError:
        fd = None
    if fd is None:
        raise KeeperError("the log beside the outside file cannot be opened")
    with os.fdopen(fd, "r+b") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        data = handle.read()
        entries = data.split(b"\n")
        if entries.pop() != b"":
            raise KeeperError("the log's last line is torn; a person has to look at it")
        for number, entry in enumerate(entries, 1):
            parsed = _parse(entry, "a line of the log")
            if not isinstance(parsed, dict) or parsed.get("attempt") != number:
                raise KeeperError("the log's attempts are not numbered 1, 2")
        if len(entries) >= MAX_ATTEMPTS:
            raise KeeperError(f"the log holds {len(entries)} attempts; there is no third")
        if attempt != len(entries) + 1:
            held = f"{len(entries)} attempt{'' if len(entries) == 1 else 's'}"
            raise KeeperError(f"the log holds {held}; this one is number {len(entries) + 1}")
        if any(os.path.lexists(str(path)) for path in unwritten):
            raise KeeperError("this attempt has left files beside the outside file already")
        line = {"date": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                "commit": commit, "attempt": attempt, "who": who}
        handle.write(canonical(line) + b"\n")
        handle.flush()
        os.fsync(handle.fileno())


def _scored(scorer: list[str], request: bytes) -> subprocess.CompletedProcess:
    """Runs the scorer so that it does not outlive the keeper. The guard is there before the scorer is, and the scorer's
    group is named to it before the first case is sent."""
    with subprocess.Popen([sys.executable, "-I", "-S", "-c", GUARD], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, start_new_session=True, bufsize=0) as guard:
        with subprocess.Popen(scorer, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              start_new_session=True) as child:
            try:
                guard.stdin.write(f"{child.pid}\n".encode("ascii"))
                out, err = child.communicate(request)
            except BaseException:  # Ctrl-C reaches the keeper only: the scorer has a session of its own
                with contextlib.suppress(OSError):
                    os.killpg(child.pid, signal.SIGKILL)
                raise
        # Only after a normal end: on every other way out the guard sees its input end and kills.
        with contextlib.suppress(OSError):
            guard.stdin.write(b".")
    return subprocess.CompletedProcess(scorer, child.returncode, out, err)


def _results(output: bytes, ids: set) -> dict:
    answer = _parse(output, "the scorer's answer", "; the attempt is used")
    results = answer.get("results") if isinstance(answer, dict) else None
    budgets = {str(b) for b in BUDGETS}

    def good(row):
        return (isinstance(row, dict) and set(row) == budgets and
                all(isinstance(p, list) and len(p) == 2 and all(isinstance(v, bool) for v in p) for p in row.values()))

    if not (isinstance(results, dict) and set(results) == ids and all(good(row) for row in results.values())):
        raise KeeperError("the scorer's answer is not one pair of true or false for each budget of each held-out case; "
                          "the attempt is used")
    return results


def _counts(results: dict, ids: frozenset, budget: int) -> tuple[int, int, int]:
    pairs = [results[i][str(budget)] for i in ids]
    won = sum(1 for new, old in pairs if new and not old)
    lost = sum(1 for new, old in pairs if old and not new)
    return won, lost, len(pairs) - won - lost


def _points(cases: int, of: int) -> str:
    return f"{100 * cases / of:+.1f}"


def report(lines: list[dict], results: dict, commit: str, attempt: int) -> str:
    published, withheld = published_groups(lines)
    out = [f"held_out_keeper: attempt {attempt} at commit {commit}", f"held-out cases: {len(lines)}"]
    for name, ids in published:
        out.append(f"{name} ({len(ids)} cases)")
        for budget in BUDGETS:
            won, lost, equal = _counts(results, ids, budget)
            text = f"  budget {budget}: won {won}, lost {lost}, equal {equal}"
            if name == "all":
                low, high = interval(won, lost, equal)
                text += (f"; difference {_points(won - lost, len(ids))} points, "
                         f"95 % interval {_points(low, len(ids))} to {_points(high, len(ids))}")
            out.append(text)
    for name, ids in withheld:
        out.append(f"{name} ({len(ids)} cases): withheld, a total over 1 or 2 cases or one that lays such a total open")
    return "\n".join(out)


@_sealed
def run(record_path: Path, outside_path: Path, commit: str, attempt: int, who: str, scorer: list[str]) -> str:
    """One attempt. Returns what may be published; the rows go beside the outside file."""
    if not (isinstance(commit, str) and COMMIT.fullmatch(commit)):
        raise KeeperError("a run names its commit: 7 to 40 characters of 0-9 and a-f")
    if not (isinstance(who, str) and WHO.fullmatch(who)):
        raise KeeperError("--who is one word of at most 32 letters, digits, dots, hyphens and underlines")
    if attempt not in range(1, MAX_ATTEMPTS + 1):
        raise KeeperError(f"the attempt is 1 or {MAX_ATTEMPTS}; there is no third")
    if not scorer:
        raise KeeperError("a run names the scorer")
    outside = _outside(outside_path)
    record = _read_record(record_path)
    checked = _checked_cases(record, outside)
    if "tuning_sha256" not in record:
        print("held_out_keeper: note: this record holds no digest of its tuning cases; an edit of them is not seen",
              file=sys.stderr)
    log = _beside(outside, ".log.jsonl")
    rows_path = _beside(outside, f".attempt-{attempt}.rows.json")
    errors_path = _beside(outside, f".attempt-{attempt}.scorer-stderr")
    request = canonical({"commit": commit, "budgets": list(BUDGETS), "cases": [case for _, case in checked]})

    if shutil.which(scorer[0]) is None:  # before the log's line: no scorer sees a case, so nobody has looked
        raise KeeperError("the scorer's program cannot be found; no attempt is used")
    _take_attempt(log, attempt, commit, who, (rows_path, errors_path))
    try:
        done = _scored(scorer, request)
    except (OSError, ValueError):
        done = None
    if done is None:
        raise KeeperError("the scorer cannot be started; the attempt is used")
    if done.stderr:
        _create(errors_path, done.stderr, 0o600, "the scorer's error file")
    if done.returncode != 0:
        raise KeeperError(f"the scorer ended with status {done.returncode}; the attempt is used")
    lines = [line for line, _ in checked]
    results = _results(done.stdout, {line["id"] for line in lines})
    lost = {str(b): sorted(i for i, row in results.items() if row[str(b)] == [False, True]) for b in BUDGETS}
    rows = {"commit": commit, "attempt": attempt, "rows": results, "lost": lost}
    _create(rows_path, _pretty(rows), 0o600, "the rows")
    return report(lines, results, commit, attempt)


# Command line -------------------------------------------------------------------------------------------------------------

class _Parser(argparse.ArgumentParser):
    def error(self, message):  # argparse's own message repeats the argument, which may be anything
        self.print_usage(sys.stderr)
        print("held_out_keeper: the command line is not in this form (nothing of it is repeated)", file=sys.stderr)
        sys.exit(2)


def _parser() -> _Parser:
    parser = _Parser(prog="held_out_keeper", description="Keep the held-out cases.", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, options in (("freeze", ("cases", "record", "outside")), ("split", ("cases",)),
                          ("run", ("record", "outside", "commit", "attempt", "who"))):
        sub = commands.add_parser(name, allow_abbrev=False, description=None if name != "run" else (
            "An attempt is used from the moment its line is in the log: also when the run is interrupted, when the "
            "scorer ends with an error, and when its answer has the wrong form."))
        for option in options:
            sub.add_argument(f"--{option}", required=True, type=int if option == "attempt" else str)
        if name == "run":
            sub.add_argument("--scorer", nargs=argparse.REMAINDER, required=True, help="last: the program and its words")
    return parser


@_sealed
def _split_text(cases_path: Path) -> str:
    cases = read_cases(cases_path)
    split = split_of(cases)
    out = [f"{c['id']} {c['kind']} {split[c['id']]}" for c in sorted(cases, key=lambda c: c["id"])]
    for kind in sorted({c["kind"] for c in cases}):
        mine = [split[c["id"]] for c in cases if c["kind"] == kind]
        out.append(f"kind {kind}: {mine.count('tuning')} tuning, {mine.count('held_out')} held out")
    return "\n".join(out)


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "freeze":
            tuning, held = freeze(args.cases, args.record, args.outside)
            print(f"held_out_keeper: froze {tuning + held} cases: {tuning} tuning, {held} held out")
        elif args.command == "split":
            print(_split_text(args.cases))
        else:
            print(run(args.record, args.outside, args.commit, args.attempt, args.who, args.scorer))
    except KeeperError as error:
        print(f"held_out_keeper: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("held_out_keeper: interrupted; an attempt whose line is in the log is used", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
