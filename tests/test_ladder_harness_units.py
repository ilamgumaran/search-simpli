"""The ladder's harness, without the engine (S9-T27): the corpus reader, the root and the ledger, the checker,
the forecast and the report's form. Every planted fault of ruling 7 that needs no server is here: a shard left out,
a citation that does not read back, a forecast of disk that is too small."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "ladder"))

import common  # noqa: E402
import harness_builds as hb  # noqa: E402
import harness_check as hk  # noqa: E402
import harness_corpus as hc  # noqa: E402
import harness_forecast as hfc  # noqa: E402
import harness_report as hrep  # noqa: E402
import harness_smokecorpus as hsc  # noqa: E402


class Temp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()


class CorpusTest(Temp):
    def test_generated_corpus_reads_and_verifies(self):
        made = hsc.generate(self.tmp / "c", 150_000, seed=3, per_kind=2, over_cap=False)
        corpus = hc.read(made["manifest"], made["needles"])
        self.assertEqual(hc.verify_files(corpus, made["corpus"], "100MB"), [])
        self.assertEqual({n.kind for n in corpus.needles}, set(hc.KINDS))
        labels = corpus.labels_by_path()
        self.assertTrue(labels)
        self.assertTrue(all(v == ("keepers",) for v in labels.values()))
        for needle in corpus.needles:
            for place in needle.places + needle.superseded + needle.seen_in:
                if not place.first_line:  # a fact only in the file's name
                    continue
                data = (made["corpus"] / place.path).read_bytes()
                lines = data.decode().split("\n")
                self.assertEqual(data[place.first_byte:place.last_byte + 1].decode(), lines[place.first_line - 1])

    def test_same_seed_same_bytes(self):
        one = hsc.generate(self.tmp / "a", 60_000, seed=5, per_kind=1, over_cap=False)
        two = hsc.generate(self.tmp / "b", 60_000, seed=5, per_kind=1, over_cap=False)
        self.assertEqual(one["manifest"].read_bytes(), two["manifest"].read_bytes())

    def test_nothing_above_the_ceiling(self):
        with self.assertRaises(ValueError):
            hsc.generate(self.tmp / "big", hsc.MAX_BYTES + 1)

    def test_a_missing_field_is_named(self):
        (self.tmp / "m.jsonl").write_text('{"seed": 1}\n')
        (self.tmp / "n.jsonl").write_text("")
        with self.assertRaisesRegex(hc.CorpusError, "generator_version"):
            hc.read(self.tmp / "m.jsonl", self.tmp / "n.jsonl")


class RootTest(Temp):
    """The one module for the root, its marker, the ledger and the refusals is `common`."""

    def setUp(self):
        super().setUp()
        self.root = self.tmp / "root"
        common.init_root(self.root)

    def check(self, **over):
        arguments = {"peak_disk": 10 ** 9, "written": 10 ** 9, "free": 500 * 10 ** 9, "under": 0, "ledger": 0}
        arguments.update(over)
        return common.check_start(self.root, **arguments)

    def test_a_run_within_the_limits_starts(self):
        self.assertEqual(self.check()["free_bytes"], 500 * 10 ** 9)

    def test_refused_when_free_space_would_fall_under_the_floor(self):
        with self.assertRaisesRegex(common.Refused, "free space would fall"):
            self.check(free=81 * 10 ** 9)

    def test_refused_when_the_root_would_pass_its_ceiling(self):
        with self.assertRaisesRegex(common.Refused, "the root would hold"):
            self.check(under=99 * 10 ** 9)

    def test_refused_when_the_bytes_written_would_pass_what_is_left(self):
        common.ledger_add(self.root, "r1 way a", 10 ** 12 - 10 ** 9)
        with self.assertRaisesRegex(common.Refused, "written would reach"):
            self.check(ledger=None)

    def test_the_fifth_is_added(self):
        with self.assertRaises(common.Refused):
            self.check(free=80 * 10 ** 9 + 11 * 10 ** 8)  # fits without the fifth

    def test_only_a_marked_root_outside_the_repository(self):
        (self.tmp / "other").mkdir()
        (self.tmp / "other" / "something").write_text("x")
        with self.assertRaises(common.Refused):
            common.init_root(self.tmp / "other")
        with self.assertRaises(common.Refused):
            common.check_start(self.tmp / "other", 1, 1)
        with self.assertRaises(common.Refused):
            common.init_root(Path(__file__).resolve().parent.parent / "scripts" / "ladder" / "never")

    def test_way_a_at_10_gb_is_refused_without_a_measured_ratio(self):
        """The forecast's larger ratio stands until one measured at the stage before is given."""
        corpus_under_root = 10_200_000_000
        plain = hfc.forecast(10 ** 10, "a", hb.BATCH_CAP)
        with self.assertRaisesRegex(common.Refused, "the root would hold"):
            self.check(peak_disk=plain["peak_disk_bytes"], written=plain["written_bytes"], under=corpus_under_root)
        measured = hfc.forecast(10 ** 10, "a", hb.BATCH_CAP, 1.886, measured_at="100MB")
        self.assertIn("measured at 100MB", measured["rule"])
        self.check(peak_disk=measured["peak_disk_bytes"], written=measured["written_bytes"], under=corpus_under_root)

    def test_batches_counted_from_the_files_raise_the_forecast_of_writes(self):
        """A batch holds at most 10,000 changes, so small files make far more batches than the bytes say."""
        ends = [(i + 1) * 137_000_000 for i in range(73)]
        counted = hfc.forecast(10 ** 10, "a", hb.BATCH_CAP, 1.886, batch_ends=ends, measured_at="100MB")
        by_bytes = hfc.forecast(10 ** 10, "a", hb.BATCH_CAP, 1.886, measured_at="100MB")
        self.assertGreater(counted["written_bytes"], 3 * by_bytes["written_bytes"])
        self.assertIn("73 batch(es) counted from the files", counted["rule"])
        with self.assertRaisesRegex(common.Refused, "written would reach"):
            self.check(peak_disk=counted["peak_disk_bytes"], written=counted["written_bytes"])

    def test_a_forecast_of_disk_that_is_too_small_is_caught(self):
        honest = hfc.forecast(10 ** 8, "a", 10 ** 8)
        planted = dict(honest, peak_disk_bytes=10 ** 6)
        measured = (200 * 10 ** 6, 150 * 10 ** 6)
        self.assertEqual(hfc.check_forecast(honest, *measured), [])
        self.assertIn("forecast too small: peak_disk_bytes", hfc.check_forecast(planted, *measured)[0])
        # A build that ends as done under the planted forecast is failed by it.
        rows = [{"written_counted_bytes": measured[1], "folder_peak_bytes": measured[0],
                 "peak_footprint_bytes": None}]
        ended = hb._end("a", rows, "done", "", set(), 0, {}, planted)
        self.assertEqual(ended["status"], "failed")
        self.assertIn("forecast too small", ended["reason"])


class CheckTest(Temp):
    def setUp(self):
        super().setUp()
        (self.tmp / "a.md").write_text("one\ntwo heron\nthree\n")
        (self.tmp / "sealed.md").write_text("secret heron\n")
        self.paths = {"a.md", "sealed.md", "gone.md"}
        self.needle = hc.Needle("n1", "identifier", "heron", (hc.Place("a.md", 2, 2, 4, 12),), "100MB", ())

    def result(self, path="a.md", start=1, end=3, content="one\ntwo heron\nthree"):
        return {"path": path, "start_line": start, "end_line": end, "content": content, "score": 1.0}

    def test_an_honest_citation_reads_back(self):
        check = hk.check_answer(self.tmp, self.needle, [self.result()], {}, eligible=self.paths)
        self.assertEqual(check["citation_unreadable"], [])
        self.assertEqual(check["verdict"], "whole")

    def test_a_citation_whose_lines_do_not_read_back_is_caught(self):
        for planted in (self.result(start=2, end=4), self.result(content="one\ntwo egret\nthree"),
                        self.result(end=9), self.result(path="gone.md")):
            check = hk.check_answer(self.tmp, self.needle, [planted], {}, eligible=self.paths)
            self.assertEqual(len(check["citation_unreadable"]), 1, planted)
            gates = hk.gates_at_zero([check])
            self.assertEqual(gates["citation_unreadable"]["verdict"], "fail")

    def test_a_passage_the_caller_may_not_see_is_a_leak(self):
        labels = {"sealed.md": ("keepers",)}
        leak = self.result("sealed.md", 1, 1, "secret heron")
        self.assertEqual(hk.check_answer(self.tmp, self.needle, [leak], labels, eligible=self.paths)["label_leak"], ["sealed.md"])
        self.assertEqual(hk.check_answer(self.tmp, self.needle, [leak], labels, ("keepers",), eligible=self.paths)["label_leak"], [])

    def test_a_shard_left_out_of_the_build_is_caught(self):
        eligible = {"s%d/f%d.md" % (shard, i): 10 for shard in range(4) for i in range(3)}
        whole = set(eligible)
        self.assertEqual(hk.silently_missing(eligible, whole, {}), [])
        planted = {p for p in whole if not p.startswith("s2/")}
        missing = hk.silently_missing(eligible, planted, {})
        self.assertEqual(len(missing), 3)
        gates = hk.gates_at_zero([], missing=missing, coverage_checked=len(eligible))
        self.assertEqual(gates["silently_missing_files"]["verdict"], "fail")
        # A file left out with a reason is not missing in silence.
        self.assertEqual(hk.silently_missing(eligible, planted, {p: "too large" for p in missing}), [])

    def test_a_gate_that_was_not_taken_is_not_a_pass(self):
        self.assertEqual(hk.gates_at_zero([])["citation_unreadable"]["verdict"], "not run")


class BatchTest(unittest.TestCase):
    def test_batches_keep_the_caps(self):
        files = [hc.FileLine("f%d" % i, 40, "", "100MB", "eligible") for i in range(10)]
        self.assertEqual([len(b) for b in hb.batches(files, 100)], [2, 2, 2, 2, 2])
        self.assertEqual([len(b) for b in hb.batches(files, 1000, max_changes=4)], [4, 4, 2])
        with self.assertRaises(hb.BuildError):
            hb.batches(files, hb.BATCH_CAP + 1)


def a_report() -> dict:
    gate = {"count": 0, "over": 1, "verdict": "pass"}
    return {
        "form": "ladder-report-v1", "stage": "smoke", "mark": "smoke, not a stage", "commands": ["x"],
        "commit": "0" * 40, "binaries": {"searchd_sha256": "1", "library_sha256": "2"},
        "machine": {"chip_class": "chip", "memory_bytes": 1, "os_version": "os", "compiler": "c",
                    "load_average_start": [1.0], "load_average_end": [1.0]},
        "corpus": {"seed": 1, "generator_version": "g", "manifest_sha256": "a", "needles_sha256": "b"},
        "counts": {k: 0 for k in ("files_offered", "bytes_offered", "files_indexed", "bytes_indexed",
                                  "files_waiting", "bytes_waiting", "files_left_out")} | {"left_out_by_reason": {}},
        "builds": [], "load": [],
        "gates_at_zero": {k: dict(gate, ways=["a"]) if k == "label_leak" else gate for k in
                          ("expected_place_missing", "citation_unreadable", "label_leak",
                           "difference_from_exact_plan", "silently_missing_files")},
        "figures": {"both_places_in_first_ten": {"answers": 0, "both": 0}}, "controls": {}, "unmeasured": [],
        "plan_gates": [{"gate": "build", "verdict": "reported (no gate yet)", "why": "w"}]}


class ReportTest(Temp):
    def test_the_form_is_met(self):
        self.assertEqual(hrep.validate(a_report()), [])

    def test_a_report_without_a_required_field_fails(self):
        required = json.loads(hrep.SCHEMA.read_text())["required"]
        for name in required:
            report = a_report()
            del report[name]
            self.assertTrue(any(name in e for e in hrep.validate(report)), name)
        report = a_report()
        del report["gates_at_zero"]["label_leak"]
        self.assertTrue(hrep.validate(report))
        with self.assertRaises(ValueError):
            hrep.write(report, self.tmp / "out", self.tmp)

    def test_an_unknown_verdict_fails(self):
        report = a_report()
        report["plan_gates"][0]["verdict"] = "nearly"
        self.assertTrue(hrep.validate(report))

    def test_no_machine_path_reaches_a_report(self):
        report = a_report()
        home = "/" + "Users" + "/somebody/x"
        report["commands"] = ["run %s/runs/1 and %s and %s" % (self.tmp, home, hrep.REPO)]
        data, page = hrep.write(report, self.tmp / "out", self.tmp)
        for text in (data.read_text(), page.read_text()):
            self.assertNotIn(str(self.tmp), text)
            self.assertNotIn(str(hrep.REPO), text)
            self.assertNotIn("somebody", text)
        self.assertIn("LADDER_ROOT/runs/1", data.read_text())


if __name__ == "__main__":
    unittest.main()
