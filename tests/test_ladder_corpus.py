"""The ladder's corpus, its validator and its preflight (S9-T26).

Corpora of some hundred kilobytes in a temporary folder: the generator's
`--scale` divides the stages, the large files and the spacing of the planted
facts. Offline; builds no engine.
"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "ladder"))
sys.path.insert(0, str(ROOT / "scripts"))

import check_manifest  # noqa: E402
import common  # noqa: E402
import gen_corpus  # noqa: E402
import preflight  # noqa: E402
import text_stats  # noqa: E402

SCALE = 200  # the stages become 500 KB, 5 MB and 50 MB
SMALL = 250_000
STAGE = 100 * common.MB // SCALE
FIXED_DIGEST = "0a65b0bcc1f050bff4c3e5ce551d2074752395cd5b25806c28fef8fbc39c3a67"


def make(folder: Path, target: int, seed: int = gen_corpus.SEED) -> dict:
    return gen_corpus.generate(folder, target, seed=seed, scale=SCALE, commit="test", vocabulary=20_000)


def rows(folder: Path, name: str) -> list:
    with open(folder / name, encoding="ascii") as handle:
        return [json.loads(line) for line in handle]


def write_rows(folder: Path, name: str, records: list) -> None:
    with open(folder / name, "w", encoding="ascii") as handle:
        handle.write("".join(gen_corpus.line_of(record) for record in records))


def tree(folder: Path) -> str:
    """One digest over every readable file of a corpus folder and the needles."""
    digest = hashlib.sha256()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        digest.update(path.relative_to(folder).as_posix().encode())
        if path.name != "cannot-be-read.txt":
            digest.update(path.read_bytes())
    return digest.hexdigest()


def corpus_digest(top: Path) -> str:
    """Path, size and bytes of every file of `corpus/` in path order; the unreadable file's bytes left out."""
    digest = hashlib.sha256()
    corpus = top / "corpus"
    for path in sorted(p for p in corpus.rglob("*") if p.is_file()):
        digest.update(path.relative_to(corpus).as_posix().encode() + b"\0" + str(path.stat().st_size).encode()
                      + b"\0")
        if path.name != "cannot-be-read.txt":
            digest.update(path.read_bytes())
    return digest.hexdigest()


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.top = Path(cls.temp.name)
        cls.clean = cls.top / "clean"
        cls.report = make(cls.clean, STAGE)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_same_seed_same_bytes_other_seed_other_bytes(self):
        make(self.top / "again", STAGE)
        make(self.top / "other", STAGE, seed=7)
        self.assertEqual(tree(self.clean), tree(self.top / "again"))
        self.assertNotEqual(tree(self.clean), tree(self.top / "other"))

    def test_the_bytes_of_the_default_share_are_held_fixed(self):
        """The corpus of 100 MB of S9-T26's Report is made by the same rules; a change to them shows here first.
        Another share makes other bytes and says so in its header."""
        make(self.top / "fixed", SMALL)
        self.assertEqual(corpus_digest(self.top / "fixed"), FIXED_DIGEST)
        gen_corpus.generate(self.top / "share", SMALL, scale=SCALE, commit="test", vocabulary=20_000,
                            rare_share=0.3)
        self.assertNotEqual(corpus_digest(self.top / "share"), FIXED_DIGEST)
        header = rows(self.top / "share", "manifest.jsonl")[0]
        self.assertEqual(header["track_shares"], {"natural": 0.7, "rare": 0.3})
        eligible = [r for r in rows(self.top / "share", "manifest.jsonl")[1:] if r["status"] == "eligible"]
        rare = sum(r["bytes"] for r in eligible if r["track"] == "rare") / sum(r["bytes"] for r in eligible)
        self.assertGreater(rare, 0.2)
        with self.assertRaises(common.Refused):
            gen_corpus.generate(self.top / "all-rare", SMALL, scale=SCALE, rare_share=1.0)

    def test_a_smaller_target_is_a_prefix_of_a_larger_one(self):
        make(self.top / "small", SMALL)
        make(self.top / "large", STAGE + 300_000)  # past the first stage
        small = rows(self.top / "small", "manifest.jsonl")[1:]
        for larger in (self.clean, self.top / "large"):
            manifest = rows(larger, "manifest.jsonl")[1:]
            self.assertEqual(small, manifest[:len(small)])
        first = rows(self.clean, "manifest.jsonl")[1:]
        large = rows(self.top / "large", "manifest.jsonl")[1:]
        self.assertEqual(first, large[:len(first)])
        self.assertEqual(rows(self.clean, "needles.jsonl"),
                         rows(self.top / "large", "needles.jsonl")[:len(rows(self.clean, "needles.jsonl"))])

    def test_a_stage_holds_exactly_its_bytes(self):
        eligible = [r for r in rows(self.clean, "manifest.jsonl")[1:] if r["status"] == "eligible"]
        self.assertEqual(sum(r["bytes"] for r in eligible), STAGE)
        self.assertEqual({r["stage"] for r in eligible}, {"100MB"})
        self.assertEqual({r["track"] for r in eligible}, {"natural", "rare"})
        self.assertTrue(any(r.get("duplicate_of") for r in eligible))
        self.assertGreater(max(r["bytes"] for r in eligible), 9_800_000 // SCALE)

    def test_needles_of_every_kind_in_the_first_and_last_tenth(self):
        manifest = rows(self.clean, "manifest.jsonl")[1:]
        end, ends = 0, {}
        for record in manifest:
            if record["status"] == "eligible":
                end += record["bytes"]
                ends[record["path"]] = end
        needles = rows(self.clean, "needles.jsonl")
        self.assertEqual({n["kind"] for n in needles},
                         {"identifier", "name", "two_files", "changed", "unanswerable", "filename_only",
                          "labelled"})
        at = [ends[n["places"][0]["path"]] for n in needles if n["places"]]
        self.assertTrue(any(x <= STAGE // 10 for x in at))
        self.assertTrue(any(x >= STAGE * 9 // 10 for x in at))
        self.assertFalse((self.clean / "corpus" / "needles.jsonl").exists())
        self.assertEqual(len({n["id"] for n in needles}), len(needles))

    def test_controls_are_listed_with_reasons_and_not_counted(self):
        manifest = rows(self.clean, "manifest.jsonl")[1:]
        reasons = {r["path"]: r["status"] for r in manifest if r["status"] != "eligible"}
        self.assertEqual(sorted(reasons.values()),
                         ["binary_image", "empty", "not_utf8", "over_limit", "unreadable", "unsupported_pdf"])
        self.assertEqual(self.report["eligible_bytes"], STAGE)

    def test_the_clean_corpus_passes(self):
        report = check_manifest.check(self.clean)
        self.assertEqual(report.total(), 0, report.text())
        self.assertGreater(report.needles, 20)

    def test_nothing_is_written_over_and_the_ladder_stops_at_10_gb(self):
        with self.assertRaises(common.Refused):
            make(self.clean, STAGE)
        with self.assertRaises(common.Refused):
            gen_corpus.generate(self.top / "too-far", 10 * common.GB + 1, commit="test")
        self.assertFalse((self.top / "too-far").exists())


class PlantedFaults(unittest.TestCase):
    """Each fault the validator must see, planted on a copy of a clean corpus."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.top = Path(cls.temp.name)
        make(cls.top / "clean", SMALL)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.folder = self.top / self.id().rsplit(".", 1)[1]
        shutil.copytree(self.top / "clean", self.folder, copy_function=self.copy)
        self.manifest = rows(self.folder, "manifest.jsonl")

    @staticmethod
    def copy(source, target):
        """copytree cannot read the unreadable control; make it again."""
        if os.path.basename(source) == "cannot-be-read.txt":
            with open(target, "wb") as handle:
                handle.write(b"x" * os.stat(source).st_size)
            os.chmod(target, 0)
        else:
            shutil.copyfile(source, target)

    def plain(self):
        """Two ordinary eligible files that no needle names."""
        named = {p["path"] for n in rows(self.folder, "needles.jsonl")
                 for key in ("places", "seen_in", "superseded") for p in n.get(key, ())}
        found = [r for r in self.manifest[1:] if r["status"] == "eligible" and r["path"] not in named
                 and not r.get("duplicate_of")]
        return found[0], found[1]

    def assert_fails(self, kind):
        report = check_manifest.check(self.folder)
        self.assertGreater(report.counts[kind], 0, report.text())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(check_manifest.main([str(self.folder)]), 1)
        self.assertIn("FAIL", out.getvalue())
        return report

    def test_the_copy_passes(self):
        self.assertEqual(check_manifest.check(self.folder).total(), 0)

    def test_a_dropped_file(self):
        first, _ = self.plain()
        os.rename(self.folder / "corpus" / first["path"], self.folder / "set-aside")
        self.assertEqual(self.assert_fails("missing").counts["missing"], 1)

    def test_repeated_bytes(self):
        first, second = self.plain()
        data = (self.folder / "corpus" / first["path"]).read_bytes()
        (self.folder / "corpus" / second["path"]).write_bytes(data)
        second["sha256"], second["bytes"] = first["sha256"], first["bytes"]
        write_rows(self.folder, "manifest.jsonl", self.manifest)
        self.assertEqual(self.assert_fails("repeat").counts["repeat"], 1)

    def test_a_wrong_digest(self):
        first, _ = self.plain()
        path = self.folder / "corpus" / first["path"]
        path.write_bytes(path.read_bytes()[:-1] + b"!")
        report = self.assert_fails("digest")
        self.assertEqual((report.counts["digest"], report.counts["size"]), (1, 0))

    def test_a_wrong_size(self):
        first, _ = self.plain()
        first["bytes"] += 1
        write_rows(self.folder, "manifest.jsonl", self.manifest)
        self.assertEqual(self.assert_fails("size").counts["size"], 1)

    def test_a_control_counted_as_eligible(self):
        counted = 0
        for record in self.manifest[1:]:
            if record["status"] != "eligible":
                record["status"] = "eligible"
                counted += 1
        write_rows(self.folder, "manifest.jsonl", self.manifest)
        self.assertEqual(self.assert_fails("control").counts["control"], counted)

    def test_a_needle_whose_lines_do_not_hold_its_answer(self):
        needles = rows(self.folder, "needles.jsonl")
        next(n for n in needles if n["kind"] == "identifier")["answer"] = "QXL-99999-0000"
        write_rows(self.folder, "needles.jsonl", needles)
        self.assertEqual(self.assert_fails("needle_answer").counts["needle_answer"], 1)

    def test_a_needle_outside_its_stage(self):
        needle = next(n for n in rows(self.folder, "needles.jsonl") if n["places"])
        path = needle["places"][0]["path"]
        for record in self.manifest[1:]:
            if record["path"] == path:
                record["stage"] = "1GB"
        write_rows(self.folder, "manifest.jsonl", self.manifest)
        report = self.assert_fails("needle_stage")
        self.assertGreater(report.counts["stage"], 0)

    def test_an_unlisted_file_and_a_short_corpus(self):
        first, _ = self.plain()
        self.manifest.remove(first)
        self.manifest[0]["target_bytes"] = SMALL * 2
        write_rows(self.folder, "manifest.jsonl", self.manifest)
        report = self.assert_fails("unlisted")
        self.assertEqual((report.counts["unlisted"], report.counts["total"]), (1, 1))


class Preflight(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "root"

    def run_it(self, stage):
        lines = []
        status = preflight.run(self.root, stage, preflight.INDEX_RATIO, False, out=lines.append)
        return status, "\n".join(lines)

    def test_only_a_marked_root(self):
        self.root.mkdir()
        with self.assertRaises(common.Refused):
            self.run_it("100MB")
        (self.root / "a-file").write_text("x")
        with self.assertRaises(common.Refused):
            common.init_root(self.root)
        with self.assertRaises(common.Refused):
            common.resolve_root(str(ROOT / "scripts"))

    def test_it_prints_and_changes_nothing(self):
        common.init_root(self.root)
        before = sorted(os.listdir(self.root))
        status, text = self.run_it("1GB")
        self.assertIn(status, (0, 1))
        for word in ("free now", "forecast, not measured", "bytes written", "compiler", "FTS5", "ollama"):
            self.assertIn(word, text)
        self.assertNotIn(str(self.root), text)
        self.assertEqual(sorted(os.listdir(self.root)), before)

    def test_the_three_refusals_of_rule_l4(self):
        gb = common.GB
        fine = common.refusals(400 * gb, 0, 0, 10 * gb, 10 * gb)
        self.assertEqual(fine, [])
        self.assertIn("free space", common.refusals(90 * gb, 0, 0, 10 * gb, 10 * gb)[0])
        self.assertIn("under", common.refusals(90 * gb, 0, 0, 10 * gb, 10 * gb)[0])
        self.assertIn("root would hold", common.refusals(400 * gb, 95 * gb, 0, 10 * gb, 10 * gb)[0])
        self.assertIn("written would reach", common.refusals(400 * gb, 0, 995 * gb, 10 * gb, 10 * gb)[0])

    def test_the_ledger_counts_and_a_bad_line_is_no_nought(self):
        common.init_root(self.root)
        self.assertEqual(common.ledger_total(self.root), 0)
        common.ledger_add(self.root, "one", 5)
        common.ledger_add(self.root, "two", 7)
        self.assertEqual(common.ledger_total(self.root), 12)
        with open(self.root / common.LEDGER, "a") as handle:
            handle.write("not a line\n")
        with self.assertRaises(common.Refused):
            common.ledger_total(self.root)

    def test_the_forecast_grows_with_the_stage(self):
        small, large = preflight.forecast("1GB"), preflight.forecast("10GB")
        self.assertEqual((small["batches"], large["batches"]), (8, 73))  # 10,000 changes a batch at most
        self.assertGreater(large["disk"], 5 * small["disk"])
        natural = preflight.forecast("10GB", 1.82)
        self.assertTrue(900 * common.GB < natural["written"] < 1000 * common.GB)  # over the limit with a fifth


class Command(unittest.TestCase):
    def test_the_command_writes_under_a_marked_root_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "root"
            arguments = ["--root", str(root), "--target-bytes", "60000", "--scale", "200", "--name", "one"]
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(gen_corpus.main(arguments), 2)
            self.assertIn(common.MARKER, err.getvalue())
            self.assertFalse(root.exists())
            if shutil.disk_usage(temp).free < common.FREE_RESERVE + common.GB:
                self.skipTest("rule L4 refuses to write on a host this full")
            saved = gen_corpus.VOCABULARY, gen_corpus.current_commit
            gen_corpus.current_commit = lambda: "test"
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(gen_corpus.main(arguments + ["--init-root"]), 0)
            finally:
                gen_corpus.current_commit = saved[1]
            report = json.loads(out.getvalue())
            self.assertEqual(common.ledger_total(root), report["bytes_written"])


class Statistics(unittest.TestCase):
    def test_the_counts_and_the_slope(self):
        counts = sorted((int(10_000 / rank) or 1 for rank in range(1, 2001)), reverse=True)
        self.assertAlmostEqual(text_stats.slope(counts), -1.0, delta=0.05)
        with tempfile.TemporaryDirectory() as temp:
            make(Path(temp) / "c", 60_000)
            out = text_stats.measure(Path(temp) / "c")
            self.assertGreaterEqual(out["all"]["bytes"], 60_000)  # no stage: the last file is not cut
            self.assertEqual(out["all"]["files"], out["natural"]["files"] + out.get("rare", {}).get("files", 0))


if __name__ == "__main__":
    unittest.main()
