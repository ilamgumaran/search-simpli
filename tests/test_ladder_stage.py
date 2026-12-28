"""The ladder's corpus and harness joined, and the stage driver (S9-T28).

Corpora of some hundred kilobytes (the generator's `--scale`) in a temporary folder. Without the engine the driver
is run with a stand-in for `searchd`; the run of every step through the real engine is skipped when `searchd` or
the library is absent (LADDER_TEST_SEARCHD, LADDER_TEST_LIB, or the repository's zig/zig-out). Offline.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "ladder"))
sys.path.insert(0, str(REPO / "scripts"))

import common  # noqa: E402
import gen_corpus  # noqa: E402
import harness_apply_child as child  # noqa: E402
import harness_builds as hb  # noqa: E402
import harness_check as hk  # noqa: E402
import harness_corpus as hc  # noqa: E402
import harness_sampler as hs  # noqa: E402
import harness_stage as stage  # noqa: E402

SCALE, WORDS = 200, 20_000
_SUFFIX = "dylib" if sys.platform == "darwin" else "so"
_TARGET = "aarch64-macos" if sys.platform == "darwin" else "x86_64-linux"
SEARCHD = Path(os.environ.get("LADDER_TEST_SEARCHD") or REPO / "zig" / "zig-out" / "bin" / "searchd")
LIBRARY = Path(os.environ.get("LADDER_TEST_LIB")
               or REPO / "zig" / "zig-out" / "lib" / _TARGET / ("libsearch_simpli." + _SUFFIX))


class Temp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()


class LadderCorpusTest(Temp):
    """The harness reads the generator's corpus as it is written."""

    def setUp(self):
        super().setUp()
        gen_corpus.generate(self.tmp / "c", 100 * common.MB // SCALE, scale=SCALE, commit="test", vocabulary=WORDS)
        self.corpus = hc.read(self.tmp / "c" / "manifest.jsonl", self.tmp / "c" / "needles.jsonl")

    def test_kinds_stages_asker_and_the_older_places(self):
        by_kind = {n.kind: n for n in self.corpus.needles}
        self.assertEqual(set(by_kind), set(hc.KINDS))
        self.assertEqual({n.stage for n in self.corpus.needles}, {"100MB"})
        self.assertEqual(by_kind["labelled"].asker, (gen_corpus.LABEL,))
        self.assertEqual(by_kind["identifier"].asker, ())
        self.assertTrue(by_kind["changed"].superseded)
        self.assertTrue(by_kind["unanswerable"].seen_in)
        self.assertEqual(len(self.corpus.offered_files("100MB")), len(self.corpus.files))

    def test_labels_come_from_the_manifest_s_file_lines(self):
        labels = self.corpus.labels_by_path()
        self.assertEqual(set(labels.values()), {(gen_corpus.LABEL,)})
        self.assertEqual(set(labels), {f.path for f in self.corpus.files if f.path.startswith("restricted/")})
        # Planted: a labelled file that no needle names is still guarded.
        lines = (self.tmp / "c" / "manifest.jsonl").read_text().splitlines()
        plain = next(i for i, line in enumerate(lines[1:], 1) if '"track":"natural"' in line and "labels" not in line)
        record = dict(json.loads(lines[plain]), labels=["other"])
        lines[plain] = json.dumps(record)
        (self.tmp / "c" / "planted.jsonl").write_text("\n".join(lines) + "\n")
        planted = hc.read(self.tmp / "c" / "planted.jsonl", self.tmp / "c" / "needles.jsonl")
        self.assertEqual(planted.labels_by_path()[record["path"]], ("other",))

    def test_a_fact_in_a_file_s_name_is_found_by_the_file(self):
        needle = next(n for n in self.corpus.needles if n.kind == "filename_only")
        path = needle.places[0].path
        hit = {"path": path, "start_line": 3, "end_line": 9}
        self.assertEqual(hk.places_found(needle, [hit], 10), 1)
        self.assertEqual(hk.places_found(needle, [dict(hit, path="natural/other.md")], 10), 0)

    def test_the_identifier_needle_s_answer_is_the_pump(self):
        rows = [json.loads(line) for line in (self.tmp / "c" / "needles.jsonl").read_text().splitlines()]
        for row in (r for r in rows if r["kind"] == "identifier"):
            place = row["places"][0]
            line = (self.tmp / "c" / "corpus" / place["path"]).read_bytes()[place["first_byte"]:
                                                                          place["last_byte"] + 1].decode()
            self.assertIn("The service tag of the %s pump is " % row["answer"], line)
            self.assertNotIn("QXL-", row["answer"])

    def test_the_header_names_the_python(self):
        self.assertRegex(self.corpus.header["python_version"], r"^\d+\.\d+")


class ControlOutcomeTest(unittest.TestCase):
    """The reason the engine gives for a control, held against the manifest's."""

    LINES = [hc.FileLine("controls/%s" % s, 0 if s == "empty" else 9, "", "100MB", s) for s in
             ("over_limit", "not_utf8", "unsupported_pdf", "binary_image", "empty", "unreadable")]

    def outcomes(self, indexed=(), reasons=None, not_read=None):
        return hk.control_outcomes(self.LINES, set(indexed), {"controls/empty": 0}, reasons or {}, not_read)

    def test_the_folder_command_s_answers(self):
        given = {"controls/over_limit": "too_large", "controls/not_utf8": "unreadable",
                 "controls/unreadable": "unreadable"}
        out = self.outcomes(["controls/empty"], given, {"document": 1, "binary": 1})
        self.assertEqual(out["counted"], 1)  # the empty file, which the engine lists as indexed
        self.assertEqual([r["path"] for r in out["controls"] if not r["agrees"]], ["controls/empty"])

    def test_a_control_indexed_as_text_or_left_out_for_another_reason_is_counted(self):
        given = {"controls/over_limit": "unreadable", "controls/unreadable": "left_out_by_host",
                 "controls/unsupported_pdf": "invalid_utf8", "controls/binary_image": "invalid_utf8"}
        out = self.outcomes(["controls/not_utf8", "controls/empty"], given)
        wrong = {r["path"] for r in out["controls"] if not r["agrees"]}
        self.assertEqual(wrong, {"controls/over_limit", "controls/not_utf8", "controls/unsupported_pdf",
                                 "controls/binary_image", "controls/empty"})

    def test_a_count_of_not_read_that_does_not_match_is_counted(self):
        given = {"controls/over_limit": "too_large", "controls/not_utf8": "unreadable",
                 "controls/unreadable": "unreadable"}
        out = self.outcomes(["controls/empty"], given, {"document": 2})
        self.assertEqual(out["counted"], 3)  # the empty, the PDF (2 for 1) and the image (none counted)


class PlanTest(unittest.TestCase):
    """Two answers held against each other (ruling 9)."""

    @staticmethod
    def answer(*scored):
        return [[path, 1, 2, score] for path, score in scored]

    def test_same_order_and_differ(self):
        one = self.answer(("a", 3.0), ("b", 2.0), ("c", 2.0), ("d", 1.0))
        self.assertEqual(hk.compare_plans(one, list(one)), "same")
        swapped = self.answer(("a", 3.0), ("c", 2.0), ("b", 2.0), ("d", 1.0))
        self.assertEqual(hk.compare_plans(one, swapped), "order")
        # Equal scores across the tenth place: which of them is inside is order alone, seen in the deeper answers.
        self.assertEqual(hk.compare_plans(one, swapped, k=2), "order")
        for planted in (self.answer(("a", 3.0), ("b", 2.0), ("c", 2.0), ("d", 1.5)),  # another score
                        self.answer(("a", 3.0), ("b", 2.0), ("e", 2.0), ("d", 1.0)),  # another file
                        self.answer(("b", 2.0), ("a", 3.0), ("c", 2.0), ("d", 1.0))):  # another order of unequals
            self.assertEqual(hk.compare_plans(one, planted), "differ", planted)
        lines = [list(r) for r in one]
        lines[0][2] = 3  # other lines of the same file at the same score: its own name, and not "same"
        self.assertEqual(hk.compare_plans(one, lines), "other_passage")

    def test_what_differs_is_counted_by_kind_and_the_first_written_whole(self):
        one, other = self.answer(("a", 3.0)), self.answer(("b", 3.0))
        out = hk.plan_summary([("n1", "name", one, one), ("n2", "name", one, other), ("n3", "name", one, other)])
        self.assertEqual((out["compared"], out["same"], out["differ"], out["differ_by_kind"]), (3, 1, 2, {"name": 2}))
        self.assertEqual(out["first_of_each_kind"]["differ: name"], {"needle": "n2", "one": one, "other": other})


class HostLeavesOutTest(Temp):
    def test_a_file_the_host_cannot_read_is_left_out_and_named(self):
        (self.tmp / "a.txt").write_text("text\n")
        left = []
        request = child.request_of(self.tmp, [["a.txt", []], ["gone.txt", []]], left)
        self.assertEqual(([c["path"] for c in request["changes"]], left), (["a.txt"], ["gone.txt"]))


GROWS = """#!{python}
import sys, threading
if sys.argv[1] == "index":
    held = []
    for _ in range(100):
        held.append(bytes([1]) * (4 * 1024 * 1024))
        threading.Event().wait(0.01)
    threading.Event().wait(30)
"""


class MemoryLineTest(Temp):
    def test_a_child_past_the_line_is_killed(self):
        """The footprint is given by a stand-in, so that this runs on every system."""
        usage = {"footprint": 5 * 10 ** 9, "lifetime_footprint": 5 * 10 ** 9, "resident": 1, "cpu_seconds": 0.0,
                 "read_bytes": 0, "written_bytes": 0, "logical_written_bytes": 0}
        code = "import threading; threading.Event().wait(30)"
        with mock.patch.object(hs, "usage_of", lambda pid: dict(usage)):
            costs = hs.run_sampled([sys.executable, "-c", code], self.tmp, memory_line=10 ** 9, timeout_s=60)
        self.assertTrue(costs["stopped_at_memory_line"])
        self.assertNotEqual(costs["returncode"], 0)
        self.assertLess(costs["seconds"], 20)

    @unittest.skipUnless(sys.platform == "darwin", "the physical footprint is measured on macOS only")
    def test_a_build_that_grows_past_a_small_line_is_stopped_and_reported_so(self):
        stub = self.tmp / "grows"
        stub.write_text(GROWS.format(python=sys.executable))
        stub.chmod(stub.stat().st_mode | stat.S_IXUSR)
        (self.tmp / "corpus").mkdir()
        build = hb.run_way_b(stub, self.tmp / "idx", self.tmp / "corpus", {"f": 10}, {"f": 10}, self.tmp, 10 ** 6,
                             memory_line=100 * 1024 * 1024, timeout_s=60)
        self.assertEqual(build["status"], hb.STOPPED)
        self.assertEqual((build["stopped"]["batch"], build["stopped"]["indexed_bytes"]), (1, 0))
        self.assertGreater(build["stopped"]["highest_footprint_bytes"], 100 * 1024 * 1024)
        self.assertLess(build["stopped"]["highest_footprint_bytes"], 400 * 1024 * 1024)
        self.assertTrue(build["under_16_gib"])
        self.assertEqual(build["owed_bytes_left"], 10)


# A stand-in for searchd that takes every file, for the driver without the engine.
STAND_IN = """#!{python}
import json, os, sys
args = sys.argv[1:]
if args[0] == "index":
    folder, out = args[1], args[args.index("--out") + 1]
    os.makedirs(out, exist_ok=True)
    taken = []
    for top, _dirs, names in os.walk(folder):
        taken += [os.path.relpath(os.path.join(top, n), folder) for n in names if "controls" not in top]
    number = len([n for n in os.listdir(out) if n.startswith("documents-")]) + 1
    with open(os.path.join(out, "documents-%d.hybseg" % number), "wb") as f:
        f.write(bytes(1000))
    with open(os.path.join(out, "list-%d.json" % number), "w") as f:
        json.dump(sorted(taken), f)
    print(json.dumps({{"too_large_paths": [], "unreadable_paths": [], "not_read": {{}}}}))
else:
    out = args[1]
    number = len([n for n in os.listdir(out) if n.startswith("documents-")])
    with open(os.path.join(out, "list-%d.json" % number)) as f:
        taken = json.load(f)
    print(json.dumps({{"files": [{{"path": n, "status": "indexed", "chunks": 1}} for n in taken]}}))
"""


def run_stage(*arguments) -> tuple:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = stage.main([str(a) for a in arguments])
    return code, out.getvalue() + err.getvalue()


class Driven(Temp):
    def setUp(self):
        super().setUp()
        if shutil.disk_usage(str(self.tmp)).free < common.FREE_RESERVE + 2 * common.GB:
            self.skipTest("rule L4 refuses to write on a host this full")
        self.root = self.tmp / "root"
        patch = mock.patch.object(gen_corpus, "current_commit", lambda: "test")
        patch.start()
        self.addCleanup(patch.stop)

    def step(self, name, run, *more, ok=True):
        code, text = run_stage(name, "--root", self.root, "--run", run, *more)
        if ok:
            self.assertEqual(code, 0, "%s: %s" % (name, text))
        else:
            self.assertEqual(code, 2, "%s was not refused: %s" % (name, text))
        return text

    def corpus(self, run, way, searchd, lib, *more, ok=True):
        return self.step("corpus", run, "--init-root", "--stage", "100MB", "--way", way, "--searchd", searchd,
                         "--lib", lib, "--scale", SCALE, "--vocabulary", WORDS, *more, ok=ok)


class DriverTest(Driven):
    def setUp(self):
        super().setUp()
        self.searchd = self.tmp / "searchd"
        self.searchd.write_text(STAND_IN.format(python=sys.executable))
        self.searchd.chmod(self.searchd.stat().st_mode | stat.S_IXUSR)
        self.lib = self.tmp / "lib"
        self.lib.write_text("no library is called by way b")

    def test_settings_are_written_once_and_read_by_every_step(self):
        self.corpus("one", "b", self.searchd, self.lib, "--memory-line", 2 ** 34, "--oracle-per-kind", 2)
        run = self.root / "runs" / "one"
        settings = json.loads((run / "settings.json").read_text())
        self.assertEqual((settings["stage"], settings["way"], settings["memory_line_bytes"],
                          settings["oracle_per_kind"]), ("100MB", "b", 2 ** 34, 2))
        self.assertIn("not run twice", self.corpus("one", "b", self.searchd, self.lib, ok=False))
        self.assertIn("run `validate` first", self.step("build", "one", ok=False))
        self.step("validate", "one")
        self.assertIn("takes no --memory-line", self.step("build", "one", "--memory-line", 5, ok=False))
        self.step("build", "one")
        self.assertIn("build.json already", self.step("build", "one", ok=False))
        self.assertIn("validate.json already", self.step("validate", "one", ok=False))
        built = json.loads((run / "build.json").read_text())
        self.assertEqual(built["build"]["status"], "done", built["build"]["reason"])
        ledger = (self.root / common.LEDGER).read_text()
        self.assertIn('"what": "corpus 100MB-seed20261227"', ledger)
        self.assertIn('"what": "one way b"', ledger)

        self.step("report", "one")
        report = json.loads((run / "report" / "report.json").read_text())
        self.assertEqual(report["gates_at_zero"]["difference_from_exact_plan"]["verdict"], "not run")
        self.assertEqual(report["gates_at_zero"]["silently_missing_files"]["verdict"], "pass")
        self.assertIn("a test at", report["mark"])
        self.assertNotIn(str(self.tmp), (run / "report" / "report.md").read_text())

        # A second run of the stage finds the corpus and does not make it again.
        self.corpus("two", "b", self.searchd, self.lib)
        self.assertFalse(json.loads((self.root / "runs" / "two" / "corpus.json").read_text())["made"])
        self.step("validate", "two")
        self.step("build", "two")
        self.assertIn("two runs of one way", self.step("report", "two", "--with", "one", ok=False))
        self.corpus("other-seed", "c", self.searchd, self.lib, "--rare-share", 0.3)
        self.step("validate", "other-seed")
        self.step("build", "other-seed")
        self.assertIn("they are not one stage", self.step("report", "two", "--with", "other-seed", ok=False))

        # A file of the corpus that changed after the build: the check holds the folder to the manifest first.
        changed = next(p for p in sorted((self.root / "100MB-seed20261227" / "corpus" / "natural").rglob("*"))
                       if p.is_file())
        original = changed.read_bytes()
        changed.write_bytes(original + b"added\n")
        self.assertIn("the corpus is not the manifest's", self.step("check", "two", ok=False))
        self.assertIn("the corpus is not the manifest's", self.step("load", "two", ok=False))
        changed.write_bytes(original)

        # A binary that changed since the run was set up is refused.
        self.searchd.write_text(self.searchd.read_text() + "# changed\n")
        self.assertIn("not the one the run was set up with", self.step("control", "two", ok=False))

    def test_the_rare_share_names_the_folder(self):
        self.assertEqual(gen_corpus.default_name("10GB", 7), "10GB-seed7")
        self.assertEqual(gen_corpus.default_name("10GB", 7, 0.05), "10GB-seed7-rare0.05")


@unittest.skipUnless(SEARCHD.is_file() and LIBRARY.is_file(),
                     "the engine is not built: searchd and the library are needed")
class EngineStageTest(Driven):
    def test_every_step_of_ways_a_and_b_and_the_report(self):
        fast = ["--rates", 20, "--seconds", 1, "--library-seconds", 1, "--oracle-per-kind", 1]
        for run, way in (("a", "a"), ("b", "b")):
            self.corpus(run, way, SEARCHD, LIBRARY, *fast)
            self.step("validate", run)
            self.step("build", run)
            self.step("check", run)
        self.step("load", "a")
        self.step("control", "a")
        self.corpus("c", "c", SEARCHD, LIBRARY, *fast)
        self.step("validate", "c")
        self.step("build", "c")
        self.step("check", "c")
        self.step("report", "a", "--with", "b", "c")
        report = json.loads((self.root / "runs" / "a" / "report" / "report.json").read_text())
        # Whether every expected file is among the first ten is the engine's ranking, not the driver's: not held here.
        mechanical = {k: v for k, v in report["gates_at_zero"].items() if k != "expected_place_missing"}
        self.assertEqual({k: (v["count"], v["verdict"]) for k, v in mechanical.items()},
                         {k: (0, "pass") for k in mechanical})
        self.assertEqual(len(mechanical), 4)
        self.assertGreater(report["gates_at_zero"]["expected_place_missing"]["over"], 0)
        plan = report["figures"]["exact_plan"]
        self.assertGreater(plan["way a against way b, every question no label guards"]["compared"], 10)
        self.assertEqual(plan["way b against the search without an index"]["compared"], len(hc.KINDS))
        self.assertEqual([b["way"] for b in report["builds"]], ["a", "b", "c"])
        # The command printed for the report is one that names every run again when it is run.
        printed = next(c for c in report["commands"] if " report --root LADDER_ROOT --run a" in c)
        parsed = stage.parser().parse_args(printed.split()[2:])
        self.assertEqual((parsed.run, parsed.with_runs), ("a", ["b", "c"]))
        self.assertGreater(report["builds"][0]["rows"][0]["request_bytes"], 0)


if __name__ == "__main__":
    unittest.main()
