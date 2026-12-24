"""Tests of `scripts/held_out_keeper.py` (task S9-T1). Every case here is made up by this file."""

import contextlib
import hashlib
import io
import itertools
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import held_out_keeper as keeper  # noqa: E402

SCRIPT = ROOT / "scripts" / "held_out_keeper.py"
COMMIT = "0123abc"
# Marks that stand in every made question, answer and path; none may come out of the tool.
MARKS = ("QMARK", "AMARK", "PMARK")
KINDS = ("facts", "one-fact", "other-words", "tables", "nothing")

# The scorer of the tests: the outcomes are written into each made case.
SCORER = """
import json, sys
request = json.load(sys.stdin)
print(json.dumps({"results": {c["id"]: c["made_outcomes"] for c in request["cases"]}}))
"""


# A scorer that holds the cases, has started a process of its own, says both on its two outputs, and does not answer.
WAITING = """
import json, os, signal, subprocess, sys, time
if sys.argv[2:] == ["deaf"]:
    signal.signal(signal.SIGTERM, signal.SIG_IGN)  # its child inherits this
request = sys.stdin.read()
print(request, flush=True)
print(request, file=sys.stderr, flush=True)
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
with open(sys.argv[1] + ".part", "w") as handle:
    json.dump([os.getpid(), child.pid], handle)
os.replace(sys.argv[1] + ".part", sys.argv[1])
time.sleep(60)
"""

# A scorer that leaves a process of its own behind, with none of the scorer's outputs, and ends normally.
LEAVING = """
import json, subprocess, sys
request = json.load(sys.stdin)
quiet = subprocess.DEVNULL
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], stdin=quiet, stdout=quiet, stderr=quiet)
with open(sys.argv[1], "w") as handle:
    handle.write(str(child.pid))
print(json.dumps({"results": {c["id"]: c["made_outcomes"] for c in request["cases"]}}))
"""


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def wait_for(condition, seconds=20):
    end = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > end:
            return False
        time.sleep(0.01)
    return True


def made_case(number, kind, groups=()):
    outcomes = {str(b): [(number + i) % 3 != 0, (number + i) % 4 == 0] for i, b in enumerate(keeper.BUDGETS)}
    case = {"id": f"made-{number:03d}", "kind": kind, "question": f"QMARK{number} where is the spare oar?",
            "answers": [f"AMARK{number} on the blue hook"], "paths": [f"PMARK{number}/shed/list.txt"],
            "made_outcomes": outcomes}
    if groups:
        case["groups"] = list(groups)
    return case


def thirty():
    return [made_case(n, KINDS[n % 5], ("tamil",) if n % 4 == 0 else ()) for n in range(30)]


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()
        self.scorer = self.tmp / "scorer.py"
        self.scorer.write_text(SCORER, encoding="utf-8")
        self.count = 0

    def fresh(self):
        self.count += 1
        folder = self.tmp / f"set-{self.count}"
        folder.mkdir()
        return folder

    def write(self, path, value):
        path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
        return path

    def frozen(self, cases=None):
        folder = self.fresh()
        source = self.write(folder / "cases.json", {"cases": thirty() if cases is None else cases})
        record, outside = folder / "record.json", folder / "kept.json"
        keeper.freeze(source, record, outside)
        return record, outside

    def run_keeper(self, record, outside, attempt=1, scorer=None, commit=COMMIT):
        return keeper.run(record, outside, commit, attempt, "tester",
                          scorer or [sys.executable, str(self.scorer)])

    def command(self, *words):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, words)], capture_output=True, text=True,
                              check=False)

    def assert_clean(self, text, *more):
        for mark in MARKS + tuple(more):
            self.assertNotIn(mark, text)


class Whole(Base):
    def test_freeze_split_run_on_thirty_made_cases_twice(self):
        folder = self.fresh()
        source = self.write(folder / "cases.json", {"cases": thirty()})
        record, outside = folder / "record.json", folder / "kept.json"

        split = self.command("split", "--cases", source)
        self.assertEqual(split.returncode, 0, split.stderr)
        self.assertEqual(split.stdout.count(" held_out\n"), 20)
        self.assert_clean(split.stdout)

        froze = self.command("freeze", "--cases", source, "--record", record, "--outside", outside)
        self.assertEqual((froze.returncode, froze.stdout),
                         (0, "held_out_keeper: froze 30 cases: 10 tuning, 20 held out\n"), froze.stderr)
        public = json.loads(record.read_text(encoding="utf-8"))
        held = [x for x in public["cases"] if x["split"] == "held_out"]
        self.assertEqual((len(held), len(public["tuning_cases"])), (20, 10))
        for case in thirty():
            holds = f"QMARK{case['id'][5:].lstrip('0') or '0'} " in record.read_text(encoding="utf-8")
            self.assertEqual(holds, case["id"] not in {x["id"] for x in held}, case["id"])
        self.assertTrue(all("sha256" not in x for x in public["cases"] if x["split"] == "tuning"))
        self.assertEqual(outside.stat().st_mode & 0o077, 0)

        outputs = []
        for attempt in (1, 2):
            ran = self.command("run", "--record", record, "--outside", outside, "--commit", COMMIT,
                               "--attempt", attempt, "--who", "tester", "--scorer", sys.executable, self.scorer)
            self.assertEqual(ran.returncode, 0, ran.stderr)
            self.assert_clean(ran.stdout + ran.stderr, str(folder), *(x["id"] for x in held))
            outputs.append(ran.stdout.split("\n", 1)[1])
        self.assertEqual(outputs[0], outputs[1])

        # The totals are those of the rows, counted here by themselves.
        rows = json.loads((folder / "kept.json.attempt-1.rows.json").read_text(encoding="utf-8"))["rows"]
        self.assertEqual(set(rows), {x["id"] for x in held})
        for budget in keeper.BUDGETS:
            pairs = [row[str(budget)] for row in rows.values()]
            won, lost = pairs.count([True, False]), pairs.count([False, True])
            self.assertIn(f"  budget {budget}: won {won}, lost {lost}, equal {20 - won - lost};", outputs[0])
        log = [json.loads(x) for x in (folder / "kept.json.log.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(x["attempt"], x["commit"], x["who"], sorted(x)) for x in log],
                         [(n, COMMIT, "tester", ["attempt", "commit", "date", "who"]) for n in (1, 2)])

    def test_split_is_by_digest_of_the_id_in_each_kind(self):
        for count, tuning in ((1, 0), (2, 1), (3, 1), (4, 1), (5, 2), (72, 24), (36, 12), (24, 8)):
            cases = [{"id": f"c-{n}", "kind": "k"} for n in range(count)]
            split = keeper.split_of(cases)
            order = sorted(split, key=lambda i: hashlib.sha256(i.encode()).hexdigest())
            self.assertEqual([split[i] for i in order], ["tuning"] * tuning + ["held_out"] * (count - tuning))
            self.assertEqual(keeper.split_of(list(reversed(cases))), split)


class Figures(Base):
    """The printed text and the lost lists against figures that are set down here, not asked of the tool."""

    # For each kind, its held-out cases in the order of the digest of their ids; a row for each budget.
    # W: only the new way is complete, L: only the old way, E: both or neither.
    MADE = {"alpha": (12, ("WWWWWLEE", "LWWWWWWE", "LLWEEEEE")),
            "beta": (9, ("LWLEEE", "WWWLEE", "EWWWWL")),
            "gamma": (6, ("EWLL", "LEEE", "WEEE"))}
    TAMIL = {"alpha": 3, "beta": 2, "gamma": 1}  # that many of each kind's first
    BUDGETS = (2000, 6000, 20000)
    # (won, lost, equal) for each budget, counted from the rows above by hand.
    TOTALS = (("all", 18, ((7, 5, 6), (9, 3, 6), (6, 3, 9))),
              ("kind alpha", 8, ((5, 1, 2), (6, 1, 1), (1, 2, 5))),
              ("group tamil", 6, ((4, 1, 1), (4, 2, 0), (3, 2, 1))),
              ("kind beta", 6, ((1, 2, 3), (3, 1, 2), (4, 1, 1))),
              ("kind gamma", 4, ((1, 2, 1), (0, 1, 3), (1, 0, 3))))

    def made(self):
        cases, lost = [], {str(b): [] for b in self.BUDGETS}
        for kind, (count, rows) in self.MADE.items():
            ids = sorted((f"{kind}-{n}" for n in range(count)), key=lambda i: hashlib.sha256(i.encode()).hexdigest())
            tuning = count - len(rows[0])
            for place, identity in enumerate(ids):
                held = place - tuning
                outcomes = {}
                for budget, row in zip(self.BUDGETS, rows):
                    letter = row[held] if held >= 0 else "E"
                    outcomes[str(budget)] = {"W": [True, False], "L": [False, True],
                                             "E": [held % 2 == 0] * 2}[letter]
                    if held >= 0 and letter == "L":
                        lost[str(budget)].append(identity)
                case = {"id": identity, "kind": kind, "made_outcomes": outcomes}
                if 0 <= held < self.TAMIL[kind]:
                    case["groups"] = ["tamil"]
                cases.append(case)
        return cases, {budget: sorted(ids) for budget, ids in lost.items()}

    def ends(self, won, lost, equal):
        """The two ends of the interval by the closed form over the numbers of won and lost draws."""
        n, ways = won + lost + equal, {}
        for a in range(n + 1):
            for b in range(n + 1 - a):
                count = (math.factorial(n) // (math.factorial(a) * math.factorial(b) * math.factorial(n - a - b))
                         * won ** a * lost ** b * equal ** (n - a - b))
                ways[a - b] = ways.get(a - b, 0) + count

        def point(share):
            seen = 0
            for total in sorted(ways):
                seen += ways[total]
                if seen * 1000 >= n ** n * share:
                    return total
        return point(25), point(975)

    def test_whole_text_and_lost_lists(self):
        cases, lost = self.made()
        record, outside = self.frozen(cases)
        expected = [f"held_out_keeper: attempt 1 at commit {COMMIT}", "held-out cases: 18"]
        for name, size, counts in self.TOTALS:
            expected.append(f"{name} ({size} cases)")
            for budget, (won, lost_count, equal) in zip(self.BUDGETS, counts):
                line = f"  budget {budget}: won {won}, lost {lost_count}, equal {equal}"
                if name == "all":
                    low, high = self.ends(won, lost_count, equal)
                    line += (f"; difference {100 * (won - lost_count) / size:+.1f} points, "
                             f"95 % interval {100 * low / size:+.1f} to {100 * high / size:+.1f}")
                expected.append(line)
        self.assertEqual(self.run_keeper(record, outside), "\n".join(expected))
        rows = json.loads(outside.with_name("kept.json.attempt-1.rows.json").read_text(encoding="utf-8"))
        self.assertEqual(rows["lost"], lost)


class Digests(Base):
    def test_two_freezes_of_the_same_cases_have_no_salt_in_common(self):
        salts = []
        for _ in range(2):
            _, outside = self.frozen()
            salts.append({e["id"]: e["salt"] for e in json.loads(outside.read_text(encoding="utf-8"))["cases"]})
        self.assertEqual(set(salts[0]), set(salts[1]))
        # The same ids and cases both times: a salt that follows from either would come again.
        self.assertFalse(set(salts[0].values()) & set(salts[1].values()))

    def test_digest_is_over_sixteen_salt_bytes_and_the_case(self):
        record, outside = self.frozen()
        public = {x["id"]: x.get("sha256") for x in json.loads(record.read_text(encoding="utf-8"))["cases"]}
        entries = json.loads(outside.read_text(encoding="utf-8"))["cases"]
        self.assertEqual(len({e["salt"] for e in entries}), len(entries))
        for entry in entries:
            salt = bytes.fromhex(entry["salt"])
            self.assertEqual(len(salt), 16)
            text = json.dumps(entry["case"], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
            self.assertEqual(public[entry["id"]], hashlib.sha256(salt + text).hexdigest())
        # A guess of the whole case, without the salt, matches no digest.
        guesses = {hashlib.sha256(keeper.canonical(c)).hexdigest() for c in thirty()}
        self.assertFalse(guesses & set(public.values()))

    def test_lines_in_another_order_are_the_same_set(self):
        record, outside = self.frozen()
        for path in (record, outside):
            value = json.loads(path.read_text(encoding="utf-8"))
            value["cases"].reverse()
            self.write(path, value)
        self.assertIn("held-out cases: 20", self.run_keeper(record, outside))


class Faults(Base):
    """A fault is planted in a frozen set; the run refuses it, uses no attempt and repeats nothing of a case."""

    def refused(self, change, words):
        record, outside = self.frozen()
        public = json.loads(record.read_text(encoding="utf-8"))
        kept = json.loads(outside.read_text(encoding="utf-8"))
        change(public, kept)
        self.write(record, public)
        self.write(outside, kept)
        with self.assertRaises(keeper.KeeperError) as caught:
            self.run_keeper(record, outside)
        self.assertIn(words, str(caught.exception))
        self.assert_clean(str(caught.exception))
        self.assertFalse(outside.with_name("kept.json.log.jsonl").exists())
        return str(caught.exception)

    def test_case_changed_after_the_freeze(self):
        def change(public, kept):
            kept["cases"][3]["case"]["answers"] = ["AMARK on the red hook"]
            kept["cases"][7]["case"]["question"] = "QMARK changed too"
        message = self.refused(change, "differs from its frozen digest")
        ids = sorted(x["id"] for x in json.loads(self.tmp.joinpath("set-1", "record.json").read_text())["cases"]
                     if x["split"] == "held_out")
        self.assertIn(f"case {ids[3]} ", message)  # the first that differs, and only that one
        self.assertNotIn(ids[7], message)

    def test_salt_left_out(self):
        self.refused(lambda p, k: k["cases"][0].pop("salt"), "has no salt")
        self.refused(lambda p, k: k["cases"][0].update(salt=""), "has no salt")
        self.refused(lambda p, k: k["cases"][0].update(salt="00" * 15), "has no salt")

    def test_case_missing_twice_or_unknown(self):
        self.refused(lambda p, k: k["cases"].pop(), "is missing")
        self.refused(lambda p, k: k["cases"].append(k["cases"][0]), "twice")
        self.refused(lambda p, k: k["cases"][0].update(id="QMARK-not-there"), "no held-out case")

    def test_record_changed_after_the_freeze(self):
        def held(public):
            return [x for x in public["cases"] if x["split"] == "held_out"]

        self.refused(lambda p, k: held(p)[0].update(split="tuning"), "split is not the rule's")
        self.refused(lambda p, k: held(p)[0].update(groups=["other"]), "kind or groups")

        def drop_from_both(public, kept):
            # A kind of 6 loses its last held-out case in the split's order, so the split still follows the rule.
            mine = [x for x in held(public) if x["kind"] == "facts"]
            gone = max(mine, key=lambda x: hashlib.sha256(x["id"].encode()).hexdigest())["id"]
            public["cases"] = [x for x in public["cases"] if x["id"] != gone]
            kept["cases"] = [x for x in kept["cases"] if x["id"] != gone]
        self.refused(drop_from_both, "not the one that was frozen")

    def test_third_attempt(self):
        record, outside = self.frozen()
        self.run_keeper(record, outside, 1)
        with self.assertRaisesRegex(keeper.KeeperError, "this one is number 2"):
            self.run_keeper(record, outside, 1)
        self.run_keeper(record, outside, 2)
        for attempt, words in ((3, "no third"), (2, "no third"), (1, "no third")):
            log = outside.with_name("kept.json.log.jsonl")
            before = log.read_bytes()
            with self.assertRaises(keeper.KeeperError) as caught:
                self.run_keeper(record, outside, attempt)
            self.assertRegex(str(caught.exception), "no third|left files")
            self.assertEqual(log.read_bytes(), before, words)

    def test_third_attempt_is_refused_by_the_log_alone(self):
        record, outside = self.frozen()
        log = outside.with_name("kept.json.log.jsonl")
        log.write_text('{"attempt":1}\n{"attempt":2}\n', encoding="utf-8")
        for attempt in (1, 2, 3):
            with self.assertRaisesRegex(keeper.KeeperError, "no third"):
                self.run_keeper(record, outside, attempt)

    def test_an_emptied_log_does_not_give_an_attempt_twice(self):
        record, outside = self.frozen()
        self.run_keeper(record, outside, 1)
        outside.with_name("kept.json.log.jsonl").write_bytes(b"")
        with self.assertRaisesRegex(keeper.KeeperError, "left files"):
            self.run_keeper(record, outside, 1)

    def test_interrupted_and_failing_runs_have_used_their_attempt(self):
        record, outside = self.frozen()
        bad = self.tmp / "bad.py"
        bad.write_text("import sys\nsys.stderr.write(sys.stdin.read())\nsys.exit(3)\n", encoding="utf-8")
        with self.assertRaisesRegex(keeper.KeeperError, "status 3; the attempt is used") as caught:
            self.run_keeper(record, outside, 1, [sys.executable, str(bad)])
        self.assert_clean(str(caught.exception))
        self.assertIn("QMARK", outside.with_name("kept.json.attempt-1.scorer-stderr").read_text(encoding="utf-8"))
        with self.assertRaisesRegex(keeper.KeeperError, "holds 1 attempt; this one is number 2$"):
            self.run_keeper(record, outside, 1)
        with mock_interrupt():
            with self.assertRaises(KeyboardInterrupt):
                self.run_keeper(record, outside, 2)
        with self.assertRaisesRegex(keeper.KeeperError, "no third"):
            self.run_keeper(record, outside, 2)

    def test_a_program_that_cannot_be_found_uses_no_attempt(self):
        record, outside = self.frozen()
        log = outside.with_name("kept.json.log.jsonl")
        for program in (str(self.tmp / "no-such-program"), "no-such-program-anywhere", str(self.tmp), str(self.scorer)):
            with self.assertRaisesRegex(keeper.KeeperError, "cannot be found; no attempt is used"):
                self.run_keeper(record, outside, 1, [program])
            self.assertFalse(log.exists(), program)
        self.run_keeper(record, outside, 1)

    def test_a_program_that_starts_and_fails_uses_its_attempt(self):
        for text, words in (("raise SystemExit(1)", "status 1; the attempt is used$"),
                            ("print('no JSON')", "each key once; the attempt is used$"),
                            ("print('{}')", "of each held-out case; the attempt is used$")):
            record, outside = self.frozen()
            with self.assertRaisesRegex(keeper.KeeperError, words):
                self.run_keeper(record, outside, 1, [sys.executable, "-c", text])
            log = outside.with_name("kept.json.log.jsonl").read_text(encoding="utf-8")
            self.assertEqual(len(log.splitlines()), 1, text)

    def test_the_help_of_run_says_when_an_attempt_is_used(self):
        shown = " ".join(self.command("run", "--help").stdout.split())
        self.assertIn("An attempt is used from the moment its line is in the log: also when the run is interrupted, "
                      "when the scorer ends with an error, and when its answer has the wrong form.", shown)

    def test_torn_log_is_refused(self):
        record, outside = self.frozen()
        outside.with_name("kept.json.log.jsonl").write_text('{"attempt":1}', encoding="utf-8")
        with self.assertRaisesRegex(keeper.KeeperError, "torn"):
            self.run_keeper(record, outside, 2)

    def test_run_without_a_commit(self):
        record, outside = self.frozen()
        for commit in (None, "", "HEAD", "abc", "QMARK-question"):
            with self.assertRaisesRegex(keeper.KeeperError, "names its commit"):
                self.run_keeper(record, outside, commit=commit)
        ran = self.command("run", "--record", record, "--outside", outside, "--attempt", 1, "--who", "t",
                           "--scorer", "x")
        self.assertEqual(ran.returncode, 2)
        self.assertFalse(outside.with_name("kept.json.log.jsonl").exists())

    def test_no_writing_inside_the_repository(self):
        folder = self.fresh()
        source = self.write(folder / "cases.json", {"cases": thirty()})
        inside = ROOT / "tests" / "never-written-kept.json"
        other = self.fresh()
        (other / ".git").mkdir()
        link = folder / "link.json"
        link.symlink_to(inside)
        for place in (inside, ROOT / "never-written.json", other / "kept.json", link,
                      folder / ".." / other.name / "kept.json"):
            with self.assertRaisesRegex(keeper.KeeperError, "inside the repository"):
                keeper.freeze(source, folder / "record.json", place)
            with self.assertRaisesRegex(keeper.KeeperError, "inside the repository"):
                self.run_keeper(folder / "record.json", place)
            self.assertFalse((folder / "record.json").exists())
        self.assertFalse(inside.exists())

    def test_rows_through_a_link_into_the_repository(self):
        record, outside = self.frozen()
        inside = ROOT / "tests" / "never-written-rows.json"
        outside.with_name("kept.json.attempt-1.rows.json").symlink_to(inside)
        with self.assertRaisesRegex(keeper.KeeperError, "inside the repository"):
            self.run_keeper(record, outside)
        self.assertFalse(inside.exists())

    def test_a_frozen_set_is_not_written_over(self):
        folder = self.fresh()
        source = self.write(folder / "cases.json", {"cases": thirty()})
        keeper.freeze(source, folder / "record.json", folder / "kept.json")
        before = (folder / "kept.json").read_bytes()
        for record, outside in (("record.json", "kept.json"), ("new.json", "kept.json"), ("record.json", "new2.json")):
            with self.assertRaisesRegex(keeper.KeeperError, "never written over"):
                keeper.freeze(source, folder / record, folder / outside)
        self.assertEqual((folder / "kept.json").read_bytes(), before)
        self.assertFalse((folder / "new2.json").exists())
        # A record that cannot be written leaves no outside file behind.
        with self.assertRaisesRegex(keeper.KeeperError, "folder is not there"):
            keeper.freeze(source, folder / "no-folder" / "record.json", folder / "new3.json")
        self.assertFalse((folder / "new3.json").exists())


class Signals(Base):
    """A keeper of this test's own is signalled while its scorer holds the cases."""

    def signalled(self, number, *scorer_words, whole_group=False):
        record, outside = self.frozen()
        waiting, pids = self.tmp / f"waiting-{self.count}.py", self.tmp / f"pids-{self.count}.json"
        waiting.write_text(WAITING, encoding="utf-8")

        def defaults():  # a test run in the background may hand down "ignored"
            signal.signal(signal.SIGINT, signal.SIG_DFL)
            signal.signal(signal.SIGTERM, signal.SIG_DFL)

        words = [sys.executable, SCRIPT, "run", "--record", record, "--outside", outside, "--commit", COMMIT,
                 "--attempt", "1", "--who", "tester", "--scorer", sys.executable, waiting, pids, *scorer_words]
        with subprocess.Popen([str(w) for w in words], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                              preexec_fn=defaults, start_new_session=True) as tool:
            self.addCleanup(tool.kill)
            self.assertTrue(wait_for(pids.exists), "the scorer did not start")
            started = json.loads(pids.read_text(encoding="utf-8"))
            if whole_group:  # a group of this test's own: the keeper leads it
                os.killpg(tool.pid, number)
            else:
                tool.send_signal(number)
            out, err = tool.communicate(timeout=30)
        gone = wait_for(lambda: not any(alive(pid) for pid in started))
        if not gone:
            for pid in filter(alive, started):
                os.kill(pid, signal.SIGKILL)
        self.assertTrue(gone, "the scorer, or what it started, outlived the keeper")
        self.assert_clean(out + err, str(self.tmp), "made-0", "Traceback")
        self.assertEqual(len(outside.with_name("kept.json.log.jsonl").read_text(encoding="utf-8").splitlines()), 1)
        self.assertEqual(sorted(p.name for p in outside.parent.iterdir()),
                         ["cases.json", "kept.json", "kept.json.log.jsonl", "record.json"])
        return tool.returncode, out, err

    def test_sigterm(self):
        self.assertEqual(self.signalled(signal.SIGTERM), (-signal.SIGTERM, "", ""))

    def test_sigkill(self):
        self.assertEqual(self.signalled(signal.SIGKILL), (-signal.SIGKILL, "", ""))

    def test_a_scorer_that_ignores_sigterm(self):
        self.assertEqual(self.signalled(signal.SIGTERM, "deaf"), (-signal.SIGTERM, "", ""))

    def test_the_keepers_whole_group_killed(self):
        self.assertEqual(self.signalled(signal.SIGKILL, whole_group=True), (-signal.SIGKILL, "", ""))

    def test_sigint(self):
        self.assertEqual(self.signalled(signal.SIGINT),
                         (130, "", "held_out_keeper: interrupted; an attempt whose line is in the log is used\n"))


class Guard(Base):
    """The guard's program alone, and what the keeper tells it at a normal end."""

    def guarded(self, after):
        target = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
        self.addCleanup(target.wait)
        self.addCleanup(target.kill)
        subprocess.run([sys.executable, "-I", "-S", "-c", keeper.GUARD], input=f"{target.pid}\n".encode() + after,
                       check=True, timeout=20)
        return target

    def test_no_byte_kills_the_group(self):
        self.assertEqual(self.guarded(b"").wait(timeout=20), -signal.SIGKILL)

    def test_the_byte_lets_the_group_live(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.guarded(b".").wait(timeout=0.5)

    def test_after_a_normal_end_what_the_scorer_left_lives_on(self):
        record, outside = self.frozen()
        leaving, pid_file = self.tmp / "leaving.py", self.tmp / "left.pid"
        leaving.write_text(LEAVING, encoding="utf-8")
        self.run_keeper(record, outside, scorer=[sys.executable, str(leaving), str(pid_file)])
        left = int(pid_file.read_text(encoding="utf-8"))
        killed = wait_for(lambda: not alive(left), 0.5)
        if not killed:
            os.kill(left, signal.SIGKILL)
        self.assertFalse(killed)


class FailedFreeze(Base):
    def source(self):
        folder = self.fresh()
        return folder, self.write(folder / "cases.json", {"cases": thirty()})

    def refused_at_the_record(self, source, record, outside):
        with self.assertRaises(keeper.KeeperError) as caught:
            keeper.freeze(source, record, outside)
        self.assertEqual(str(caught.exception), "the record cannot be written in the record's folder; "
                                                "the outside file made by this freeze is taken away")
        self.assertFalse(outside.exists())

    def test_a_record_that_cannot_be_made(self):
        folder, source = self.source()
        self.refused_at_the_record(source, folder / ("r" * 300), folder / "kept.json")  # a name too long to be made
        self.assertEqual([p.name for p in folder.iterdir()], ["cases.json"])
        keeper.freeze(source, folder / "record.json", folder / "kept.json")  # nothing is in the way of the next one

    def test_a_record_that_cannot_be_written_whole(self):
        folder, source = self.source()
        real, calls = keeper.os.fsync, []

        def full(fd):
            calls.append(fd)
            if len(calls) == 2:  # the outside file is the first, the record the second
                raise OSError("disk full")
            real(fd)

        keeper.os.fsync = full
        try:
            self.refused_at_the_record(source, folder / "record.json", folder / "kept.json")
        finally:
            keeper.os.fsync = real
        self.assertEqual([p.name for p in folder.iterdir()], ["cases.json"])

    def test_an_interrupt_at_either_write_leaves_no_file(self):
        for at in (1, 2):  # the outside file is the first, the record the second
            folder, source = self.source()
            real, calls = keeper.os.fsync, []

            def interrupt(fd):
                calls.append(fd)
                if len(calls) == at:
                    raise KeyboardInterrupt
                real(fd)

            keeper.os.fsync = interrupt
            try:
                with self.assertRaises(KeyboardInterrupt):
                    keeper.freeze(source, folder / "record.json", folder / "kept.json")
            finally:
                keeper.os.fsync = real
            self.assertEqual([p.name for p in folder.iterdir()], ["cases.json"], at)

    def test_a_record_that_another_made_meanwhile_stays(self):
        folder, source = self.source()
        real = keeper._create

        def create(path, *rest):
            if path.name == "record.json":
                path.write_text("another's", encoding="utf-8")
            real(path, *rest)

        keeper._create = create
        try:
            self.refused_at_the_record(source, folder / "record.json", folder / "kept.json")
        finally:
            keeper._create = real
        self.assertEqual((folder / "record.json").read_text(encoding="utf-8"), "another's")


class CasesInATree(Base):
    WARNING = ("held_out_keeper: warning: the cases file is inside a git working tree; "
               "one commit of it ends the blindness\n")

    def freeze_in(self, source):
        folder = self.fresh()
        return self.command("freeze", "--cases", source, "--record", folder / "record.json",
                            "--outside", folder / "kept.json")

    def test_a_warning_and_the_freeze_goes_on(self):
        tree = self.fresh()
        (tree / ".git").mkdir()
        (tree / "deep").mkdir()
        inside = self.write(tree / "deep" / "cases.json", {"cases": thirty()})
        link = self.tmp / "link.json"
        link.symlink_to(inside)
        for source in (inside, link):
            done = self.freeze_in(source)
            self.assertEqual((done.returncode, done.stderr), (0, self.WARNING))
            self.assert_clean(done.stdout)

    def test_no_warning_outside_a_tree(self):
        done = self.freeze_in(self.write(self.fresh() / "cases.json", {"cases": thirty()}))
        self.assertEqual((done.returncode, done.stderr), (0, ""))


class TuningCases(Base):
    REFUSAL = "the record's tuning cases differ from their frozen digest"

    def public(self, record):
        return json.loads(record.read_text(encoding="utf-8"))

    def test_an_edit_after_the_freeze_is_refused_and_uses_no_attempt(self):
        record, outside = self.frozen()
        frozen = self.public(record)
        edits = (lambda t: t[0].update(question="changed"), lambda t: t.pop(), lambda t: t.append(t[0]),
                 lambda t: t[0].update(question="\udce9"))
        for edit in edits:
            public = json.loads(json.dumps(frozen))
            edit(public["tuning_cases"])
            record.write_text(json.dumps(public), encoding="utf-8")
            with self.assertRaisesRegex(keeper.KeeperError, self.REFUSAL):
                self.run_keeper(record, outside)
        self.write(record, {k: v for k, v in frozen.items() if k != "tuning_cases"})
        with self.assertRaisesRegex(keeper.KeeperError, self.REFUSAL):
            self.run_keeper(record, outside)
        self.assertFalse(outside.with_name("kept.json.log.jsonl").exists())
        frozen["tuning_cases"].reverse()  # another order is the same cases
        self.write(record, frozen)
        self.run_keeper(record, outside)

    def test_the_digest_cannot_be_renewed_or_left_out(self):
        record, outside = self.frozen()
        frozen = self.public(record)
        public = json.loads(json.dumps(frozen))
        public["tuning_cases"][0]["question"] = "changed"
        public["tuning_sha256"] = keeper._tuning_digest(public["tuning_cases"])
        for changed in (public, {k: v for k, v in frozen.items() if k != "tuning_sha256"}):
            self.write(record, changed)
            with self.assertRaisesRegex(keeper.KeeperError, "not the one that was frozen"):
                self.run_keeper(record, outside)

    def test_a_record_without_the_digest_is_read_and_told(self):
        record, outside = self.frozen()
        public, kept = self.public(record), json.loads(outside.read_text(encoding="utf-8"))
        # As frozen before there was a digest of the tuning cases: the outside file covers the lines alone.
        del public["tuning_sha256"]
        lines = json.dumps(sorted(public["cases"], key=lambda x: x["id"]), ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode()
        kept["record_sha256"] = hashlib.sha256(lines).hexdigest()
        self.write(record, public)
        self.write(outside, kept)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertIn("held-out cases: 20", self.run_keeper(record, outside))
        self.assertEqual(err.getvalue(), "held_out_keeper: note: this record holds no digest of its tuning cases; "
                                         "an edit of them is not seen\n")


@contextlib.contextmanager
def mock_interrupt():
    real = keeper._scored

    def stop(*args, **kwargs):
        raise KeyboardInterrupt

    keeper._scored = stop
    try:
        yield
    finally:
        keeper._scored = real


class Totals(Base):
    def sets(self, *texts):
        return [frozenset(t) for t in texts]

    def test_what_lays_a_total_open(self):
        self.assertFalse(keeper.lays_open(self.sets("abcdef")))
        self.assertTrue(keeper.lays_open(self.sets("ab")))
        self.assertTrue(keeper.lays_open(self.sets("abcdef", "abcde")))          # total less a kind: one case
        self.assertTrue(keeper.lays_open(self.sets("abcdefg", "abc", "de")))
        self.assertFalse(keeper.lays_open(self.sets("abcdefghi", "abc", "def")))
        # No two of these differ by 1 or 2 alone, yet group - kind - kind is the one case g.
        self.assertTrue(keeper.lays_open(self.sets("abc", "def", "abcdefg")))
        self.assertTrue(keeper.lays_open(self.sets("abcdefghijklm", "abc", "def", "abcdefg")))
        # Overlap: {abcd} + {defg} - {abcefg} = 2 * d.
        self.assertTrue(keeper.lays_open(self.sets("abcd", "defg", "abcefg")))

    def brute(self, published):
        """Every whole-number combination with small factors: is there one that rests on 1 or 2 cases?"""
        cases = sorted(frozenset().union(*published))
        for factors in itertools.product(range(-2, 3), repeat=len(published)):
            weights = [sum(f for f, s in zip(factors, published) if case in s) for case in cases]
            if 1 <= sum(1 for w in weights if w) < 3:
                return True
        return False

    def test_published_groups_lay_nothing_open(self):
        import random
        rng = random.Random(9)
        for _ in range(150):
            lines = [{"id": f"c{n}", "kind": rng.choice("klm"),
                      "groups": rng.sample(["g", "h"], rng.randrange(3))} for n in range(rng.randrange(1, 14))]
            published, withheld = keeper.published_groups(lines)
            sets = [s for _, s in published]
            if sets:
                self.assertFalse(self.brute(sets), lines)
            if len(lines) < 3:
                self.assertEqual(published, [])
            self.assertEqual(len(published) + len(withheld),
                             1 + len({x["kind"] for x in lines}) + len({g for x in lines for g in x["groups"]}))

    def test_small_kind_and_what_would_give_it_away_are_withheld(self):
        lines = [{"id": f"c{n}", "kind": kind, "groups": []}
                 for n, kind in enumerate(["big"] * 8 + ["mid"] * 4 + ["small"] * 2)]
        results = {x["id"]: {str(b): [True, False] for b in keeper.BUDGETS} for x in lines}
        text = keeper.report(lines, results, COMMIT, 1)
        self.assertIn("all (14 cases)", text)
        self.assertIn("kind big (8 cases)\n  budget 2000: won 8", text)
        self.assertIn("kind mid (4 cases): withheld", text)  # 14 - 8 - 4 would be the 2
        self.assertIn("kind small (2 cases): withheld", text)
        self.assertEqual(text.count("won "), 6)

    def test_two_cases_publish_no_count(self):
        lines = [{"id": f"c{n}", "kind": "k", "groups": []} for n in range(2)]
        results = {x["id"]: {str(b): [True, False] for b in keeper.BUDGETS} for x in lines}
        text = keeper.report(lines, results, COMMIT, 1)
        self.assertNotIn("won", text)
        self.assertNotIn("interval", text)
        self.assertIn("all (2 cases): withheld", text)

    def test_no_outcome_of_a_case_is_in_the_output(self):
        record, outside = self.frozen()
        text = self.run_keeper(record, outside)
        for line in json.loads(record.read_text(encoding="utf-8"))["cases"]:
            self.assertNotIn(line["id"], text)
        self.assertNotIn("True", text)
        self.assertNotIn("False", text)


class Interval(unittest.TestCase):
    def test_ten_cases_by_hand(self):
        # 3 won, none lost: the sum is Binomial(10, 0.3). P(0) = 0.0282 >= 0.025, so the low end is 0.
        # Cumulative: 0.0282, 0.1493, 0.3828, 0.6496, 0.8497, 0.9527, 0.9894; 0.975 is first passed at 6.
        self.assertEqual(keeper.interval(3, 0, 7), (0, 6))
        # 5 won: Binomial(10, 0.5): 1, 11, 56 of 1024 -> low 2; 968, 1013 of 1024 -> high 8.
        self.assertEqual(keeper.interval(5, 0, 5), (2, 8))
        self.assertEqual(keeper.interval(0, 5, 5), (-8, -2))
        self.assertEqual(keeper.interval(0, 0, 10), (0, 0))
        self.assertEqual(keeper.interval(10, 0, 0), (10, 10))

    def test_ten_cases_every_draw_counted(self):
        weight = {1: 3, 0: 6, -1: 1}
        ways = {}
        for draw in itertools.product((1, 0, -1), repeat=10):
            ways[sum(draw)] = ways.get(sum(draw), 0) + math.prod(weight[d] for d in draw)
        self.assertEqual(keeper.interval(3, 1, 6), self.points(ways, 10 ** 10))

    def points(self, ways, draws):
        def point(share):
            seen = 0
            for total in sorted(ways):
                seen += ways[total]
                if seen * 1000 >= draws * share:
                    return total
        return point(25), point(975)

    def test_160_cases_by_the_multinomial_formula(self):
        for won, lost, equal in ((30, 12, 118), (0, 0, 160), (90, 70, 0), (17, 1, 142)):
            ways = {}
            for a in range(161):
                for b in range(161 - a):
                    c = 160 - a - b
                    count = (math.factorial(160) // (math.factorial(a) * math.factorial(b) * math.factorial(c))
                             * won ** a * lost ** b * equal ** c)
                    if count:
                        ways[a - b] = ways.get(a - b, 0) + count
            self.assertEqual(sum(ways.values()), 160 ** 160)
            self.assertEqual(keeper.interval(won, lost, equal), self.points(ways, 160 ** 160), (won, lost, equal))


class NothingComesOut(Base):
    def test_twenty_and_more_bad_inputs(self):
        folder = self.fresh()
        good = self.write(folder / "cases.json", {"cases": thirty()})
        record, outside = self.frozen()

        def raw(name, data):
            path = folder / name
            path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
            return path

        def cases(name, *items):
            return self.write(folder / name, {"cases": list(items)})

        base = made_case(1, "facts")
        kept = outside.read_text(encoding="utf-8")
        script = lambda name, text: [sys.executable, str(raw(name, text))]  # noqa: E731
        freezes = [
            raw("a.json", "QMARK not json"),
            raw("b.json", b"\xff\xfe QMARK"),
            raw("c.json", '{"cases": [{"id": "x", "kind": "k", "q": "QMARK", "q": "AMARK"}]}'),
            raw("d.json", '{"cases": [{"id": "x", "kind": "k", "q": NaN, "QMARK": 1}]}'),
            raw("e.json", '{"cases": [{"id": "x", "kind": "k", "q": "QMARK \\udce9"}]}'),
            raw("f.json", "[" * 100000 + "QMARK"),
            raw("g.json", '["QMARK"]'),
            cases("h.json", "QMARK"),
            cases("i.json", dict(base, id="QMARK where is it?")),
            cases("j.json", dict(base, id=["PMARK"])),
            cases("k.json", dict(base, kind="AMARK kind")),
            cases("l.json", dict(base, groups="PMARK")),
            cases("m.json", dict(base, groups=[{"q": "QMARK"}])),
            cases("n.json", base, base),
            folder / "PMARK-not-there.json",
            folder,
        ]
        calls = [lambda p=p: keeper.freeze(p, folder / "r.json", folder / "o.json") for p in freezes]
        calls += [
            lambda: keeper.freeze(good, folder / "PMARK-no-folder" / "r.json", folder / "o2.json"),
            lambda: keeper.freeze(good, folder / "r3.json", folder / "PMARK-no-folder" / "o.json"),
            lambda: self.run_keeper(folder / "PMARK.json", outside),
            lambda: self.run_keeper(raw("r4.json", '{"QMARK": 1}'), outside),
            lambda: self.run_keeper(record, raw("o4.json", kept[:-40])),
            lambda: self.run_keeper(record, raw("o5.json", kept.replace("spare oar", "other oar"))),
            lambda: self.run_keeper(record, folder / "PMARK-kept.json"),
            lambda: self.run_keeper(record, outside, commit="QMARK"),
            lambda: keeper.run(record, outside, COMMIT, 1, "QMARK who", ["x"]),
            lambda: self.run_keeper(record, outside, "AMARK"),
        ]
        # Each of these reaches the scorer, so each has a set of its own.
        for name, text in (("s1.py", "print('QMARK not json')"),
                           ("s2.py", "import sys; print(sys.stdin.read())"),
                           ("s3.py", "import json,sys; r=json.load(sys.stdin); raise ValueError(r['cases'])"),
                           ("s4.py", "print('{\"results\": {\"PMARK\": 1}}')")):
            r, o = self.frozen()
            calls.append(lambda r=r, o=o, c=script(name, text): self.run_keeper(r, o, scorer=c))
        r, o = self.frozen()
        calls.append(lambda r=r, o=o: self.run_keeper(r, o, scorer=[str(folder / "PMARK-no-program")]))
        self.assertGreaterEqual(len(calls), 20)

        for number, call in enumerate(calls):
            self.assert_nothing_in(call, folder, number)

    def assert_nothing_in(self, call, folder, number):
        """Runs a call that must be refused and looks at the output, the exception and the locals of the tool's frames."""
        out, err, error = io.StringIO(), io.StringIO(), None
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                call()
            except keeper.KeeperError as caught:  # not assertRaises: it throws the traceback away
                error = caught
        self.assertIsNotNone(error, number)
        self.assertIsNone(error.__context__, number)
        self.assertIsNone(error.__cause__, number)
        frames = [f for f, _ in traceback.walk_tb(error.__traceback__) if f.f_code.co_filename == keeper.__file__]
        self.assertTrue(frames, number)
        # What the caller passed in (`args`, `kwargs`) is the caller's already; everything else is looked at.
        local = " ".join(repr(v) for frame in frames for k, v in frame.f_locals.items() if k not in ("args", "kwargs"))
        shown = "".join(traceback.format_exception(type(error), error, error.__traceback__))
        self.assert_clean(out.getvalue() + err.getvalue() + str(error) + repr(error) + local)
        self.assertNotIn(str(folder), str(error), number)
        self.assertNotIn("json.decoder", shown, number)
        return str(error)

    def test_an_unforeseen_fault_says_only_its_type(self):
        folder = self.fresh()
        source = self.write(folder / "cases.json", {"cases": thirty()})
        real = keeper.secrets.token_bytes

        def fail(_):
            raise ValueError("QMARK AMARK PMARK, as a library message might")

        keeper.secrets.token_bytes = fail
        try:
            message = self.assert_nothing_in(
                lambda: keeper.freeze(source, folder / "r.json", folder / "o.json"), folder, "freeze")
        finally:
            keeper.secrets.token_bytes = real
        self.assertEqual(message, "internal error (ValueError)")

    def test_command_line_repeats_nothing(self):
        record, outside = self.frozen()
        for words in (["QMARK"], ["run", "--attempt", "AMARK"], ["freeze", "--PMARK"], ["split"],
                      ["split", "--cases", "PMARK", "QMARK"],
                      ["run", "--record", record, "--outside", outside, "--commit", "QMARK", "--attempt", "1",
                       "--who", "t", "--scorer", "AMARK"],
                      ["run", "--record", record, "--outside", outside, "--commit", COMMIT, "--attempt", "1",
                       "--who", "t", "--scorer"],
                      ["split", "--cases", self.tmp / "PMARK"]):
            done = self.command(*words)
            self.assertEqual(done.returncode, 2, words)
            self.assert_clean(done.stdout + done.stderr, str(self.tmp), "Traceback")


if __name__ == "__main__":
    unittest.main()
