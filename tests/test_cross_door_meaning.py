"""S9-T25: every known difference between the doors has a cause and a meaning.

`tests/cross_door_known.jsonl` says where and how two doors differ;
`tests/cross_door_meaning.json` says why and what it means for a caller. A row
of the table matches an entry whose `door`, `kind`, `path` (without the places
in a list) and `request` are among those its `match` names; a key it does not
name matches any. Every entry has exactly one row, every row has an entry, and
the counts in the table's head are the counts of the list. No engine, no doors:
two files are read."""

import collections
import copy
import json
import re
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
KNOWN = TESTS / "cross_door_known.jsonl"
TABLE = TESTS / "cross_door_meaning.json"

# in order of weight: an entry that fits two takes the first
MEANINGS = ("not-searched", "citation", "error", "answer", "scope", "form")
# S9-T20's groups; a further cause is named, with a sentence, in `new_causes`
CAUSES = tuple(f"D{n}" for n in range(1, 18))
KEYS = ("door", "kind", "path", "request")

WHAT_TO_DO = ("see 'When the test fails' in docs/tasks/S9-T25.md: give a new entry a row (tests/cross_door_meaning.json), "
              "take out a row nothing matches, then set the figures in the table's head")


def load() -> tuple:
    entries = [json.loads(line) for line in KNOWN.read_text(encoding="utf-8").split("\n") if line.strip()]
    return json.loads(TABLE.read_text(encoding="utf-8")), entries


def as_keyed(entry: dict) -> dict:
    return dict(entry, path=re.sub(r"\[\d+\]", "[*]", entry["path"]))


def matches(row: dict, entry: dict) -> bool:
    have = as_keyed(entry)
    return all(have[key] in values for key, values in row["match"].items())


def malformed(rows: list) -> list:
    """One line for each row that cannot be matched against the list."""
    out = []
    for n, row in enumerate(rows):
        missing = [key for key in ("cause", "meaning", "match", "sentence") if key not in row]
        if missing:
            out.append(f"row {n}: lacks {', '.join(missing)}")
            continue
        match = row["match"]
        if (not isinstance(match, dict) or not match or set(match) - set(KEYS)
                or any(not isinstance(v, list) or not v for v in match.values())):
            out.append(f"row {n}: match must name lists under {', '.join(KEYS)}, not {match!r}")
    return out


def problems(table: dict, entries: list) -> list:
    """What is wrong, one line each; nothing when the table holds the list."""
    rows = table["rows"]
    out = malformed(rows)
    if out:
        return out  # nothing can be matched before these are right
    causes = CAUSES + tuple(table["new_causes"])
    for name, sentence in table["new_causes"].items():
        if not sentence or name in CAUSES:
            out.append(f"new cause {name!r}: it needs a name of its own and a sentence")
    for n, row in enumerate(rows):
        if row["meaning"] not in MEANINGS:
            out.append(f"row {n}: unknown meaning {row['meaning']!r}")
        if row["cause"] not in causes:
            out.append(f"row {n}: unknown cause {row['cause']!r}")
        if not row["sentence"]:
            out.append(f"row {n}: no sentence")
    meanings, by_cause = collections.Counter(), collections.Counter()
    used = set()
    for entry in entries:
        found = [n for n, row in enumerate(rows) if matches(row, entry)]
        used.update(found)
        if len(found) != 1:
            out.append(f"entry {entry['request']} {entry['door']} {entry['path']} {entry['kind']}: "
                       f"{len(found)} rows {found}, not one")
        for n in found:
            meanings[rows[n]["meaning"]] += 1
            by_cause[rows[n]["cause"]] += 1
    out += [f"row {n} ({row['cause']}) matches no entry" for n, row in enumerate(rows) if n not in used]
    for n, row in enumerate(rows):
        if n not in used:
            continue
        taken = [as_keyed(entry) for entry in entries if matches(row, entry)]
        out += [f"row {n} ({row['cause']}): {key} {value!r} matches no entry" for key, values in row["match"].items()
                for value in values if all(entry[key] != value for entry in taken)]
    for head, names, counted in (("meaning", MEANINGS, meanings), ("cause", causes, by_cause)):
        told = table["counts"][head]
        for name in dict.fromkeys((*names, *told)):
            if told.get(name) != counted[name]:
                out.append(f"count of {head} {name}: the head says {told.get(name)}, the list has {counted[name]}")
    return out


class Meaning(unittest.TestCase):
    maxDiff = None  # every line is told

    def test_every_entry_has_one_cause_and_one_meaning(self):
        table, entries = load()
        self.assertTrue(entries)
        found = problems(table, entries)
        self.assertEqual([], found, f"{len(found)} problems; {WHAT_TO_DO}")

    def test_each_fault_is_named(self):
        table, entries = load()

        def planted(plant) -> str:
            t, e = copy.deepcopy(table), copy.deepcopy(entries)
            plant(t, e)
            return "\n".join(problems(t, e))

        def dropped(request: str, door: str, path: str, kind: str = "absent") -> dict:
            return {"request": request, "door": door, "against": "serve", "path": path, "kind": kind}

        def another(t, e, new: dict, gone: dict):
            """`new` joins the list and an entry like `gone` leaves it: no count moves."""
            e.remove(next(x for x in e if all(x[k] == v for k, v in gone.items() if k != "against")))
            e.append(new)

        first = table["rows"][0]
        told = table["counts"]["meaning"]["form"]
        plants = {
            "a new entry": (lambda t, e: e.append(dict(e[0], path="colour")), r"colour absent: 0 rows \[\], not one"),
            "a row removed": (lambda t, e: t["rows"].pop(0), r": 0 rows \[\], not one"),
            "a row doubled": (lambda t, e: t["rows"].append(first), r": 2 rows \[0, \d+\], not one"),
            "a meaning misspelt": (lambda t, e: t["rows"][0].update(meaning="not-serched"),
                                   r"row 0: unknown meaning 'not-serched'"),
            "a cause that is none": (lambda t, e: t["rows"][0].update(cause="D99"), r"row 0: unknown cause 'D99'"),
            "a row with nothing": (lambda t, e: t["rows"].append(dict(first, match={"door": ["c"], "path": ["colour"]})),
                                   r"matches no entry"),
            "a count changed": (lambda t, e: t["counts"]["meaning"].update(form=told + 1),
                                rf"count of meaning form: the head says {told + 1}, the list has {told}"),
            "an entry gone": (lambda t, e: e.pop(0), r"count of cause D\d+: the head says"),
            "another request, one gone": (
                lambda t, e: another(t, e, dropped("search-both", "c", "truncated"),
                                     dropped("search-hybrid", "c", "truncated")),
                r"entry search-both c truncated absent: 0 rows"),
            "another length, one gone": (
                lambda t, e: another(t, e, dropped("search-lexical", "cli", "results", "length"),
                                     dropped("search-no-top-k", "cli", "results", "length")),
                r"entry search-lexical cli results length: 0 rows"),
            "a key misspelt": (lambda t, e: t["rows"][0]["match"].update(doors=["c"]),
                               r"^row 0: match must name lists under"),
            "a value nothing has": (lambda t, e: t["rows"][0]["match"]["request"].append("no-such"),
                                    r"row 0 \(D1\): request 'no-such' matches no entry"),
        }
        for name, (plant, line) in plants.items():
            with self.subTest(name):
                self.assertRegex(planted(plant), line)


if __name__ == "__main__":
    unittest.main()
