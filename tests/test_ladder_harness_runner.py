"""The sampler and the build runner (S9-T27). Without the engine the runner is driven by a stub; the run through
the real engine is skipped when `searchd` or the library is absent (LADDER_TEST_SEARCHD, LADDER_TEST_LIB, or the
repository's zig/zig-out)."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "ladder"))

import harness_builds as hb  # noqa: E402
import harness_check as hk  # noqa: E402
import harness_corpus as hc  # noqa: E402
import harness_doors as hd  # noqa: E402
import harness_sampler as hs  # noqa: E402
import harness_smokecorpus as hsc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SEARCHD = Path(os.environ.get("LADDER_TEST_SEARCHD") or ROOT / "zig" / "zig-out" / "bin" / "searchd")
_SUFFIX = "dylib" if sys.platform == "darwin" else "so"
_TARGET = "aarch64-macos" if sys.platform == "darwin" else "x86_64-linux"
LIBRARY = Path(os.environ.get("LADDER_TEST_LIB")
               or ROOT / "zig" / "zig-out" / "lib" / _TARGET / ("libsearch_simpli." + _SUFFIX))


class Temp(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()


class SamplerTest(Temp):
    def test_the_kinds_of_an_index_folder(self):
        for name, kind in (("documents-3.hybseg", "documents"), ("lexical-12.hyblex", "lexical"),
                           ("filename-lexical-2.hyblex", "filename_lexical"), ("MANIFEST", "manifest"),
                           ("ss-tmp-0123456789abcdef.part", "scratch"), ("notes.txt", "other")):
            self.assertEqual(hs.kind_of(name), kind, name)

    @unittest.skipUnless(sys.platform == "darwin", "the process counters are macOS's")
    def test_counts_what_a_child_and_its_child_cost(self):
        code = ("import subprocess, sys\n"
                "block = bytes(1) * (64 * 1024 * 1024)\n"
                "subprocess.run([sys.executable, '-c', 'sum(range(3000000))'])\n"
                "with open(sys.argv[1], 'xb') as f:\n"
                "    f.write(bytes(4 * 1024 * 1024)); f.flush(); __import__('os').fsync(f.fileno())\n"
                "sum(range(3000000))\n")
        target = self.tmp / "out" / "documents-1.hybseg"
        target.parent.mkdir()
        costs = hs.run_sampled([sys.executable, "-c", code, target], self.tmp, folders=[target.parent],
                               interval=0.02)
        self.assertEqual(costs["returncode"], 0, costs["stderr"])
        self.assertGreaterEqual(costs["written_bytes_logical"], 4 * 1024 * 1024)
        self.assertGreaterEqual(costs["peak_footprint_bytes"], 60 * 1024 * 1024)
        self.assertGreater(costs["cpu_seconds"], 0.01)
        self.assertLess(costs["cpu_seconds"], 60)
        self.assertGreaterEqual(costs["processes"], 2)
        self.assertEqual(costs["peak_disk_by_kind"]["documents"], 4 * 1024 * 1024)

    @unittest.skipIf(sys.platform == "darwin", "macOS measures these")
    def test_elsewhere_the_counters_are_named_not_measured_and_never_zero(self):
        costs = hs.run_sampled([sys.executable, "-c", "pass"], self.tmp)
        self.assertIsNone(costs["written_bytes_logical"])
        self.assertIsNone(costs["peak_footprint_bytes"])
        self.assertIn(hs.NOT_ELSEWHERE, costs["unmeasured"])


STUB = '''#!{python}
# A stand-in for searchd: `index` takes files in name order up to --max-total-bytes and never more, as the engine's
# folder command does; `list-files` lists what it took.
import json, os, sys
args = sys.argv[1:]
if args[0] == "index":
    folder, out = args[1], args[args.index("--out") + 1]
    limit = int(args[args.index("--max-total-bytes") + 1]) if "--max-total-bytes" in args else 10 ** 12
    os.makedirs(out, exist_ok=True)
    taken, used = [], 0
    for name in sorted(os.listdir(folder)):
        size = os.path.getsize(os.path.join(folder, name))
        if used + size <= limit:
            taken.append(name)
            used += size
    number = len([n for n in os.listdir(out) if n.startswith("documents-")]) + 1
    with open(os.path.join(out, "documents-%d.hybseg" % number), "wb") as f:
        f.write(bytes(used))
    with open(os.path.join(out, "stub-list-%d.json" % number), "w") as f:
        json.dump(taken, f)
    if "--update" in args:
        print(json.dumps({{"too_large_paths": [], "unreadable_paths": [], "not_read": {{}}}}))
    else:
        print("indexed")
else:
    out = args[1]
    number = len([n for n in os.listdir(out) if n.startswith("documents-")])
    taken = json.load(open(os.path.join(out, "stub-list-%d.json" % number)))
    print(json.dumps({{"files": [{{"path": n, "status": "indexed", "chunks": 1}} for n in taken], "next_cursor": None}}))
'''


class RunnerTest(Temp):
    def setUp(self):
        super().setUp()
        self.corpus = self.tmp / "corpus"
        self.corpus.mkdir()
        self.sizes = {}
        for i in range(4):
            (self.corpus / ("f%d.txt" % i)).write_text("x" * 1000)
            self.sizes["f%d.txt" % i] = 1000
        self.stub = self.tmp / "searchd-stub"
        self.stub.write_text(STUB.format(python=sys.executable))
        self.stub.chmod(self.stub.stat().st_mode | stat.S_IXUSR)

    def test_a_folder_run_that_stands_still_is_no_progress_and_not_done(self):
        build = hb.run_way_c(self.stub, self.tmp / "idx", self.corpus, self.sizes, self.sizes, self.tmp,
                             limit_bytes=2500)
        self.assertEqual(build["status"], "failed")
        self.assertIn("no progress: run 2", build["reason"])
        self.assertEqual([r["new_indexed_bytes"] for r in build["rows"]], [2000, 0])
        self.assertEqual(build["owed_bytes_left"], 2000)
        self.assertGreater(build["written_total_bytes"], 2000)

    def test_a_bulk_build_that_leaves_files_out_has_failed(self):
        build = hb.run_way_b(self.stub, self.tmp / "idx", self.corpus, self.sizes, self.sizes, self.tmp,
                             max_total_bytes=10 ** 6, filename_index=False)
        self.assertEqual((build["status"], build["indexed_files"]), ("done", 4))
        build = hb.run_way_b(self.stub, self.tmp / "idx2", self.corpus, self.sizes, self.sizes, self.tmp,
                             max_total_bytes=3000, filename_index=False)
        self.assertEqual((build["status"], build["owed_bytes_left"]), ("failed", 1000))

    def test_a_batch_that_indexes_nothing_new_ends_way_a_as_failed(self):
        files = [hc.FileLine(n, s, "", "100MB", "eligible") for n, s in self.sizes.items()]

        def refuse_all(argv, _run_dir, folders=(), **_kwargs):
            spec = json.loads(Path(argv[2]).read_text())
            report = {"generation": 1, "documents": 0,
                      "unreadable_paths": [{"root_id": "ladder", "path": p} for p, _ in spec["files"]],
                      "request_bytes": 77}
            return {"stdout": json.dumps(report), "stderr": "", "returncode": 0, "written_bytes_logical": 10,
                    "written_bytes_device": 0, "peak_scratch_bytes": 0, "peak_disk_bytes": 0,
                    "peak_footprint_bytes": None, "seconds": 0.1, "cpu_seconds": None}

        with mock.patch.object(hs, "run_sampled", refuse_all):
            build = hb.run_way_a(Path("lib"), self.stub, self.tmp / "idx", self.corpus, files, self.sizes, {},
                                 self.tmp, batch_bytes=2000)
        self.assertEqual(build["status"], "failed")
        self.assertIn("no progress: batch 1", build["reason"])
        self.assertEqual(len(build["rows"]), 1)
        self.assertEqual(build["left_out"]["f0.txt"], "unreadable")
        self.assertEqual(build["rows"][0]["request_bytes"], 77)

    def test_pruned_files_are_counted_from_the_listings(self):
        shown = hb.written_of({"documents-1.hybseg": (50, 1), "MANIFEST": (5, 1)},
                              {"documents-2.hybseg": (70, 2), "MANIFEST": (6, 2)})
        self.assertEqual(shown, {"listing_written_bytes": 76, "pruned_files": 1, "pruned_bytes": 50})


@unittest.skipUnless(SEARCHD.is_file() and LIBRARY.is_file(),
                     "the engine is not built: searchd and the library are needed")
class EngineTest(Temp):
    def test_the_three_ways_and_the_gates_on_a_tiny_corpus(self):
        made = hsc.generate(self.tmp / "c", 120_000, seed=4, per_kind=1, over_cap=False)
        corpus = hc.read(made["manifest"], made["needles"])
        eligible = {f.path: f.bytes for f in corpus.eligible_files("100MB")}
        sizes = {f.path: f.bytes for f in corpus.files}
        labels = corpus.labels_by_path()
        a = hb.run_way_a(LIBRARY, SEARCHD, self.tmp / "ia", made["corpus"], corpus.files, eligible, labels,
                         self.tmp, batch_bytes=60_000)
        self.assertEqual(a["status"], "done", a["reason"])
        self.assertEqual(hk.silently_missing(eligible, set(a["indexed_paths"]), a["left_out"]), [])
        self.assertGreater(len(a["rows"]), 1)
        b = hb.run_way_b(SEARCHD, self.tmp / "ib", made["corpus"], eligible, sizes, self.tmp, 10 ** 7)
        self.assertEqual(b["status"], "done", b["reason"])
        c = hb.run_way_c(SEARCHD, self.tmp / "ic", made["corpus"], eligible, sizes, self.tmp, limit_bytes=60_000)
        self.assertIn("no progress", c["reason"])
        question = next(n for n in corpus.needles if n.kind == "identifier")
        answer = hk.results_of(hd.cli_query(SEARCHD, self.tmp / "ib", question.question))
        self.assertTrue(answer)
        check = hk.check_answer(made["corpus"], question, answer, {}, eligible=set(eligible))
        self.assertEqual((check["citation_unreadable"], check["verdict"]), ([], "whole"))
        direct = hk.results_of(hd.direct_search(SEARCHD, made["corpus"], question.question))
        self.assertTrue(hk.same_plan(answer, direct))


if __name__ == "__main__":
    unittest.main()
