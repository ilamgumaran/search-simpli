"""S7-T3: the measured baseline's harness, its heavy-tailed generator and its request list.

No test here asserts a time or a size of the engine's output (a wall-clock number is never a test in this
repository). What is tested: the generator's bytes and the files ruling 2 names; the request list and each request's
document frequency against a count the test makes itself; the percentile function against values worked by hand; a
child that outlives its limit is killed and nothing is left running; a folder put back after each change; and, with a
built `searchd` (`SEARCHD_BINARY` names one; `SEARCH_SIMPLI_NO_ZIG=1` skips), one cell of each group run end to end in
quick mode on folders of a few dozen files, its output checked against a schema, and a rerun on the same output
directory that starts no child. The bands of requests, the load label, the trial rerun rule, the tables' filter and the
sample parser are tested on made-up values. All content is invented."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import gen_heavy_tail_corpus as heavy  # noqa: E402
import measured_baseline as mb  # noqa: E402


def tree_digest(folder: Path) -> str:
    h = hashlib.sha256()
    for directory, dirs, names in os.walk(str(folder)):
        dirs.sort()
        for name in sorted(names):
            full = os.path.join(directory, name)
            h.update(os.path.relpath(full, str(folder)).encode() + b"\0")
            with open(full, "rb") as handle:
                h.update(handle.read() + b"\0")
    return h.hexdigest()


class HeavyTail(unittest.TestCase):
    COUNT = 300

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.one, cls.two = Path(cls.tmp) / "one", Path(cls.tmp) / "two"
        cls.plan = heavy.write_corpus(cls.one, cls.COUNT)
        heavy.write_corpus(cls.two, cls.COUNT)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def sizes(self):
        out = {}
        for directory, _dirs, names in os.walk(str(self.one)):
            for name in names:
                full = os.path.join(directory, name)
                out[os.path.relpath(full, str(self.one))] = os.lstat(full).st_size
        return out

    def test_same_bytes_twice(self):
        self.assertEqual(tree_digest(self.one), tree_digest(self.two))

    def test_the_plan_is_the_files_on_disk(self):
        sizes = self.sizes()
        self.assertEqual(len(sizes), self.COUNT)
        self.assertEqual({p: s for p, s, _, _ in self.plan}, sizes)

    def test_the_tail_ruling_2_names(self):
        sizes = sorted(self.sizes().values())
        cap = 10 * 1024 * 1024
        over = [s for s in sizes if s > cap]
        just_under = [s for s in sizes if cap - 2048 <= s <= cap]
        several = [s for s in sizes if 2 * 1024 * 1024 <= s < cap - 2048]
        self.assertEqual(len(over), 2)
        self.assertTrue(all(s - cap <= 8192 for s in over))
        self.assertGreaterEqual(len(just_under), 2)
        self.assertGreaterEqual(len(several), 2)

    def test_most_files_are_a_few_kilobytes(self):
        sizes = sorted(self.sizes().values())
        self.assertLess(sizes[len(sizes) // 2], 8 * 1024)
        small = sum(1 for s in sizes if s < 16 * 1024)
        self.assertGreater(small, 0.9 * len(sizes))

    def test_a_mix_of_kinds_and_directories_of_uneven_depth_and_width(self):
        names = list(self.sizes())
        extensions = {n.rsplit(".", 1)[1] for n in names}
        self.assertIn("md", extensions)
        self.assertIn("txt", extensions)
        self.assertTrue(extensions & {"py", "zig", "c", "js"})
        depths = {n.count("/") for n in names}
        self.assertGreaterEqual(len(depths), 3)
        per_directory = {}
        for n in names:
            per_directory[n.rsplit("/", 1)[0] if "/" in n else ""] = per_directory.get(n.rsplit("/", 1)[0] if "/" in n else "", 0) + 1
        self.assertGreater(max(per_directory.values()), 3 * min(per_directory.values()))

    def test_markdown_has_headings(self):
        markdown = next(n for n in self.sizes() if n.endswith(".md") and self.sizes()[n] > 4096)
        self.assertIn("\n## ", (self.one / markdown).read_text(encoding="utf-8"))


class Requests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.folder = Path(cls.tmp) / "folder"
        done = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_timing_corpus.py"), str(cls.folder), "600",
                               "14400"], capture_output=True, text=True, timeout=120)  # positional arguments only
        assert done.returncode == 0, done.stderr
        cls.requests = mb.derive_requests(cls.folder)
        cls.texts = {str(p.relative_to(cls.folder)): p.read_text(encoding="utf-8").lower()
                     for p in cls.folder.rglob("*") if p.is_file()}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def count_word(self, word):
        pattern = re.compile(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(word))
        return sum(1 for text in self.texts.values() if pattern.search(text))

    def count_phrase(self, first, second):
        pattern = re.compile(r"(?<![a-z0-9])%s[^a-z0-9]+%s(?![a-z0-9])" % (re.escape(first), re.escape(second)))
        return sum(1 for text in self.texts.values() if pattern.search(text))

    def test_the_list_is_the_same_twice_and_in_known_bands(self):
        self.assertEqual(self.requests, mb.derive_requests(self.folder))
        self.assertGreaterEqual(len(self.requests), 15)
        self.assertTrue({r["band"] for r in self.requests} <= set(mb.BANDS))
        self.assertTrue({"in-1-file", "in-over-10pct", "in-no-file", "phrase", "never-together"}
                        <= {r["band"] for r in self.requests})
        self.assertEqual(len({r["id"] for r in self.requests}), len(self.requests))
        for band in mb.BANDS:
            self.assertLessEqual(sum(1 for r in self.requests if r["band"] == band), mb.PER_BAND[band])

    def test_every_request_has_the_document_frequency_its_label_claims(self):
        total = len(self.texts)
        for r in self.requests:
            if r["band"].startswith("in-") and r["band"] != "in-no-file":
                df = self.count_word(r["text"])
                self.assertEqual(df, r["df"], r["id"])
                self.assertEqual(mb.band_of(df, total), r["band"], r["id"])  # the band is by the number, not a word
            elif r["band"] == "phrase":
                first, second = r["words"]
                self.assertEqual(self.count_phrase(first, second), r["df"], r["id"])
                self.assertGreaterEqual(r["df"], 1, r["id"])  # the phrase occurs
                self.assertEqual([self.count_word(first), self.count_word(second)], r["df_words"])
            elif r["band"] == "never-together":
                first, second = r["words"]
                both = sum(1 for t in self.texts.values()
                           if re.search(r"(?<![a-z0-9])%s(?![a-z0-9])" % first, t)
                           and re.search(r"(?<![a-z0-9])%s(?![a-z0-9])" % second, t))
                self.assertEqual(both, 0, r["id"])
                self.assertEqual(r["df"], 0)
                self.assertTrue(all(self.count_word(w) >= 1 for w in (first, second)))
            else:
                self.assertEqual(self.count_word(r["text"]), 0, r["id"])
                self.assertEqual(r["df"], 0)

    def test_bands_are_in_order_of_frequency_and_never_filled_with_the_nearest_word(self):
        order = ("in-1-file", "in-2-to-0.5pct", "in-0.5-to-10pct", "in-over-10pct")
        present = [b for b in order if any(r["band"] == b for r in self.requests)]
        for lower, upper in zip(present, present[1:]):
            self.assertLess(max(r["df"] for r in self.requests if r["band"] == lower),
                            min(r["df"] for r in self.requests if r["band"] == upper))
        total = len(self.texts)
        self.assertEqual([mb.band_of(df, total) for df in (1, 2, 3, 4, 5, 6, 60, 61, 300)],
                         ["in-1-file", "in-2-to-0.5pct", "in-2-to-0.5pct", "in-0.5-to-10pct", "in-0.5-to-10pct",
                          "in-0.5-to-10pct", "in-0.5-to-10pct", "in-over-10pct", "in-over-10pct"])  # 0.5 % of 600 is 3


class Arithmetic(unittest.TestCase):
    def test_percentile_nearest_rank_worked_by_hand(self):
        # five values: rank ceil(0.5 * 5) = 3 -> the third; rank ceil(0.95 * 5) = 5 -> the fifth
        values = [40, 15, 50, 20, 35]
        self.assertEqual(mb.percentile(values, 0.5), 35)
        self.assertEqual(mb.percentile(values, 0.95), 50)
        # twenty values 1..20: rank 10 and rank ceil(19.0) = 19
        twenty = list(range(20, 0, -1))
        self.assertEqual(mb.percentile(twenty, 0.5), 10)
        self.assertEqual(mb.percentile(twenty, 0.95), 19)
        self.assertEqual(mb.percentile([7], 0.95), 7)
        self.assertEqual(mb.percentile([3, 9], 0.5), 3)
        with self.assertRaises(ValueError):
            mb.percentile([], 0.5)

    def test_summarize(self):
        self.assertEqual(mb.summarize([2, 4, 6, 8]), {"n": 4, "p50": 4, "p95": 8, "min": 2, "max": 8})
        self.assertEqual(mb.summarize([]), {"n": 0})

    def test_changed_bytes_counts_created_changed_and_removed_files(self):
        before = {"a": (10, 1), "b": (20, 1), "c": (30, 1)}
        after = {"a": (10, 1), "b": (25, 2), "d": (7, 3)}
        self.assertEqual(mb.changed_bytes(before, after), {"files": 2, "bytes": 32, "created": 1, "removed": 1})


class Children(unittest.TestCase):
    def test_a_child_past_its_limit_is_killed_reported_and_gone(self):
        result = mb.run_child([sys.executable, "-c", "import time; time.sleep(120)"], 0.5)
        self.assertTrue(result["timed_out"])
        self.assertNotEqual(result["returncode"], 0)
        self.assertLess(result["wall_ms"], 30_000)
        with self.assertRaises(ProcessLookupError):
            os.kill(result["pid"], 0)  # reaped: no such process

    def test_a_child_that_ends_is_measured(self):
        result = mb.run_child([sys.executable, "-c", "print('x' * 1000)"], 60)
        self.assertFalse(result["timed_out"])
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(result["stdout_bytes"], 1001)
        self.assertGreater(result["maxrss_bytes"], 0)
        self.assertGreaterEqual(result["wall_ms"], 0)

    @staticmethod
    def stand_in(body: str) -> Path:
        """An executable stand-in for `searchd` (a Python script that ignores its arguments)."""
        directory = Path(tempfile.mkdtemp())
        script = directory / "standin"
        script.write_text("#!%s\n%s" % (sys.executable, body), encoding="utf-8")
        script.chmod(0o755)
        return script

    def test_a_serve_session_that_outlives_its_limit_is_killed_by_the_sessions_own_timer(self):
        # the real ServeSession, with a stand-in that never answers (ends by itself after 20 s)
        script = self.stand_in("import time\ntime.sleep(20)\n")
        try:
            session = mb.ServeSession(script, Path("index"), 0.5)
            started = time.perf_counter()
            elapsed_us, response = session.call("tools/list", {})
            result = session.close()
            self.assertLess(time.perf_counter() - started, 10)  # killed at 0.5 s by the class's own timer
            self.assertEqual(response, b"")
            self.assertTrue(result["timed_out"])
            with self.assertRaises(ProcessLookupError):
                os.kill(session.proc.pid, 0)
        finally:
            shutil.rmtree(str(script.parent))

    def test_the_first_serve_request_is_not_counted(self):
        # a stand-in that answers its first request after 0.3 s and every other one after 0.02 s
        script = self.stand_in(
            "import sys, time, json\nn = 0\nfor line in sys.stdin:\n    n += 1\n"
            "    time.sleep(0.3 if n == 1 else 0.02)\n"
            "    sys.stdout.write(json.dumps({'jsonrpc': '2.0', 'id': n, 'result': {}}) + '\\n')\n    sys.stdout.flush()\n")
        tmp = Path(tempfile.mkdtemp())
        try:
            ws = mb.Workspace(tmp / "scratch", False)
            runner = mb.Runner(script, ws, tmp / "out")
            requests = [{"id": "r%d" % i, "text": "word%d" % i, "kind": "in-1-file"} for i in range(3)]
            out = runner.serve_requests("f1000", "search_knowledge", "in-1-file", requests, 2, tmp / "index", 6)
            self.assertEqual(out["n"], 6)  # 3 requests in 2 rounds; the unmeasured first one is not among them
            self.assertEqual(out["unmeasured_first_request"], 1)
            self.assertEqual(len(out["request_us_all"]), 6)
            self.assertLess(max(out["request_us_all"]), 250_000)  # none took the first request's 0.3 s
            self.assertEqual(out["errors"], 0)
        finally:
            shutil.rmtree(str(script.parent))
            shutil.rmtree(str(tmp), ignore_errors=True)


class Warmth(unittest.TestCase):
    def test_warm_status(self):
        self.assertTrue(mb.warm_status(0, 1_000_000, "index directory")["warm"])
        self.assertTrue(mb.warm_status(60_000, 100_000_000, "index directory")["warm"])  # under the floor
        self.assertTrue(mb.warm_status(5_000_000, 100_000_000, "index directory")["warm"])  # exactly 5 %
        self.assertFalse(mb.warm_status(5_000_001, 100_000_000, "index directory")["warm"])
        self.assertFalse(mb.warm_status(70_000, 100_000, "source folder")["warm"])  # above 5 % and above the floor
        self.assertIsNone(mb.warm_status(None, 1, "x")["warm"])

    def test_read_tree_reads_every_byte_once(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "a").mkdir()
            (tmp / "a" / "x").write_bytes(b"1" * 1000)
            (tmp / "y").write_bytes(b"2" * 24)
            self.assertEqual(mb.read_tree(tmp), 1024)
            self.assertEqual(mb.read_tree(tmp / "y"), 24)
        finally:
            shutil.rmtree(str(tmp))

    def test_common_prefix_and_suffix(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            old, new = tmp / "old", tmp / "new"
            old.write_bytes(b"AAAA" + b"x" * 10 + b"ZZZZZZ")
            new.write_bytes(b"AAAA" + b"y" * 12 + b"ZZZZZZ")
            got = mb.common_affixes(old, new)
            self.assertEqual((got["common_prefix"], got["common_suffix"], got["shared_bytes"]), (4, 6, 10))
            self.assertFalse(got["identical"])
            new.write_bytes(old.read_bytes())
            self.assertTrue(mb.common_affixes(old, new)["identical"])
            self.assertEqual(mb.common_affixes(old, new)["shared_bytes"], 20)
            old.write_bytes(b"abc")
            new.write_bytes(b"abcabc")  # prefix and suffix must not overlap each other
            self.assertEqual(mb.common_affixes(old, new)["shared_bytes"], 3)
            # across a block boundary
            old.write_bytes(b"a" * (3 << 20) + b"X" + b"b" * (2 << 20))
            new.write_bytes(b"a" * (3 << 20) + b"Y" + b"b" * (2 << 20))
            got = mb.common_affixes(old, new)
            self.assertEqual((got["common_prefix"], got["common_suffix"]), (3 << 20, 2 << 20))
        finally:
            shutil.rmtree(str(tmp))

    def test_df_profile_finds_the_widest_gap_from_counts(self):
        words = {}
        for i, df in enumerate([1] * 5 + [2] * 4 + [3] * 3 + [9] * 2 + [400] * 2):
            words["word%02d" % i] = df
        profile = mb.df_profile(1000, words, [])
        self.assertEqual(profile["widest_gap"], {"largest_df_below": 9, "smallest_df_above": 400,
                                                 "words_at_largest_df_below": 2, "words_at_smallest_df_above": 2})
        self.assertEqual(profile["bands"]["in-1-file"]["words"], 5)
        self.assertEqual(profile["bands"]["in-2-to-0.5pct"]["df_max"], 3)
        self.assertEqual(profile["bands"]["in-0.5-to-10pct"]["df_min"], 9)

    def test_cell_summary_drops_per_run_arrays(self):
        got = mb.cell_summary({"id": "x", "runs": [1], "request_us_all": [1.0], "n": 5, "wall_ms": {"p50": 1}})
        self.assertEqual(got, {"id": "x", "n": 5, "wall_ms": {"p50": 1}})

    def test_warm_column_in_the_tables(self):
        stat = {"n": 5, "p50": 1.0, "p95": 2.0, "min": 0.5, "max": 2.5}
        cell = {"id": "build/a", "group": "build", "label": "loaded", "n": 5, "errors": 0, "wall_ms": stat,
                "user_cpu_ms": stat, "sys_cpu_ms": stat, "peak_rss_bytes": stat, "index_bytes": stat,
                "load_average_before": [3.0, 3, 3], "load_average_after": [3.0, 3, 3],
                "warm": mb.warm_status(9_000_000, 10_000_000, "source folder"),
                "disk_read_bytes": {"p50": 9_000_000, "p95": 9_000_000, "min": 0, "max": 9_000_000, "n": 5}}
        text = mb.tables([cell], ["build/a"])
        self.assertIn("1 printed cells marked NOT WARM", text)
        self.assertIn("| NOT WARM |", text)
        self.assertNotIn("(baseline cells only)", text)


class Reviewers(unittest.TestCase):
    """Faults the review planted, each of which reached the tables with no failing test before."""

    def test_only_system_processes_are_named(self):
        self.assertEqual(mb.process_label("/System/Library/Frameworks/CoreServices.framework/fseventsd"), "fseventsd")
        self.assertEqual(mb.process_label("/usr/libexec/something"), "something")
        self.assertEqual(mb.process_label("/usr/sbin/cron"), "cron")
        self.assertEqual(mb.process_label("/sbin/launchd"), "launchd")
        for outside in ("/Applications/Some App.app/Contents/MacOS/Some App", "/usr/local/bin/tool", "/usr/bin/ssh",
                        "/opt/homebrew/bin/x", "/opt/other/bin/y", "x", "", "/Systemx/y"):
            self.assertEqual(mb.process_label(outside), "other", outside)
        for item in mb.busiest_processes(5):
            self.assertNotIn("/", item["name"])

    def test_the_unmeasured_request_of_a_process_cell_is_not_counted(self):
        counter = Path(tempfile.mkdtemp()) / "count"
        script = Children.stand_in(
            "import os, time\ncounter = %r\nif not os.path.exists(counter):\n    open(counter, 'w').close()\n"
            "    time.sleep(0.4)\n" % str(counter))
        tmp = Path(tempfile.mkdtemp())
        try:
            ws = mb.Workspace(tmp / "scratch", False)
            ws.prepare()
            runner = mb.Runner(script, ws, tmp / "out")
            requests = [{"id": "r%d" % i, "text": "word%d" % i, "kind": "in-1-file"} for i in range(3)]
            out = runner.process_requests("f1000", "query", "in-1-file", requests, 2, tmp / "index", tmp / "folder")
            self.assertEqual(out["n"], 6)  # 3 requests in 2 rounds; the unmeasured one is not among them
            self.assertEqual(len(out["runs"]), 6)
            self.assertLess(max(r["wall_ms"] for r in out["runs"]), 300)  # none took the first call's 0.4 s
            self.assertEqual(out["unmeasured_warmup_requests"], 1)
        finally:
            shutil.rmtree(str(script.parent))
            shutil.rmtree(str(counter.parent), ignore_errors=True)
            shutil.rmtree(str(tmp), ignore_errors=True)

    @unittest.skipUnless(sys.platform == "darwin", "the storage counters exist on macOS only")
    def test_a_finished_child_comes_back_with_its_storage_counters(self):
        result = mb.run_child([sys.executable, "-c", "print(1)"], 60)
        for key in ("disk_read_bytes", "disk_written_bytes", "logical_written_bytes"):
            self.assertIn(key, result)
            self.assertIsInstance(result[key], int)

    def test_a_cell_is_labelled_from_both_loads(self):
        tmp = Path(tempfile.mkdtemp())
        original = os.getloadavg
        calls = []
        try:
            def getload():
                calls.append(1)
                return (1.0, 1.0, 1.0) if len(calls) == 1 else (9.0, 9.0, 9.0)  # quiet at the start, busy at the end
            mb.os.getloadavg = getload
            ws = mb.Workspace(tmp / "scratch", False)
            runner = mb.Runner(Path(sys.executable), ws, tmp / "out")
            runner.build_cell = lambda cell: {"n": 1, "errors": 0}
            cell = {"id": "build/f1000", "group": "build", "folder": "f1000"}
            runner.run_cell(cell)
            self.assertEqual(json.loads(mb.cell_file(tmp / "out", cell["id"]).read_text())["label"], "trial")
            self.assertEqual(len(calls), 2)
        finally:
            mb.os.getloadavg = original
            shutil.rmtree(str(tmp), ignore_errors=True)

    def test_the_p50_column_holds_the_p50(self):
        def stat(p50, p95):
            return {"n": 5, "p50": p50, "p95": p95, "min": 0.5, "max": p95}
        base = {"label": "loaded", "n": 5, "errors": 0, "load_average_before": [3.0, 3, 3],
                "load_average_after": [3.0, 3, 3], "warm": {"warm": True}}
        build = dict(base, id="build/a", group="build", wall_ms=stat(111.0, 222.0), user_cpu_ms=stat(1.0, 2.0),
                     sys_cpu_ms=stat(1.0, 2.0), peak_rss_bytes=stat(1e6, 2e6), index_bytes=stat(10, 20))
        update = dict(base, id="update/a/x", group="update", wall_ms=stat(333.0, 444.0), peak_rss_bytes=stat(1e6, 2e6),
                      bytes_written_to_index_dir=stat(10, 20), files_touched=1, index_bytes_before=stat(10, 10),
                      index_bytes_after=stat(20, 20), generations_in_directory_after=[1, 2])
        answer = dict(base, id="answer/a/query/in-1-file", group="answer", wall_ms=stat(555.0, 666.0),
                      peak_rss_bytes=stat(1e6, 2e6), distinct_requests=3, way="query", kind="in-1-file")
        serve = dict(base, id="answer/a/serve-find/in-1-file", group="answer", request_us=stat(7.0, 9.0),
                     peak_rss_bytes_at_exit=5_000_000, resident_bytes_after_last_request=4_000_000, distinct_requests=3,
                     minimum_requests=200, way="serve-find", kind="in-1-file")
        text = mb.tables([build, update, answer, serve])
        header = None
        seen = {}
        for line in text.splitlines():
            if not line.startswith("|"):
                continue
            cols = [c.strip() for c in line.strip("|").split("|")]
            if cols[0] == "cell":
                header = cols
            elif header and header[1] != "file" and "---" not in line:  # not the index-size-by-section table
                seen[cols[0]] = dict(zip(header, cols))
        self.assertEqual(seen["build/a"]["wall p50"], "111.0")
        self.assertEqual(seen["build/a"]["p95"], "222.0")
        self.assertEqual(seen["update/a/x"]["wall p50"], "333.0")
        self.assertEqual(seen["update/a/x"]["p95"], "444.0")
        self.assertEqual(seen["answer/a/query/in-1-file"]["p50"], "555.0")
        self.assertEqual(seen["answer/a/query/in-1-file"]["p95"], "666.0")
        self.assertEqual(seen["answer/a/serve-find/in-1-file"]["p50"], "7.0")
        self.assertEqual(seen["answer/a/serve-find/in-1-file"]["p95"], "9.0")




class Mutations(unittest.TestCase):
    def test_every_change_is_put_back(self):
        tmp = tempfile.mkdtemp()
        try:
            folder = Path(tmp) / "folder"
            done = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_timing_corpus.py"), str(folder), "250",
                                   "6000"], capture_output=True, text=True, timeout=120)
            self.assertEqual(done.returncode, 0, done.stderr)
            before = tree_digest(folder)
            mtimes = {p: p.stat().st_mtime_ns for p in folder.rglob("*") if p.is_file()}
            for op in mb.UPDATE_OPS:
                if op == "one-large":
                    continue
                mutation = mb.Mutation(folder, op, quick=False)
                mutation.apply()
                if op in mb.HOST_OPS:  # the request a host would send for what was just done
                    request = mutation.request()
                    self.assertEqual(len(request["changes"]), len(mutation.targets))
                    self.assertEqual({c["op"] for c in request["changes"]}, {"remove" if op == "pct-delete" else "change"})
                if op != "nothing":
                    self.assertNotEqual(tree_digest(folder), before, op)
                mutation.revert()
                self.assertEqual(tree_digest(folder), before, op)
                self.assertEqual({p: p.stat().st_mtime_ns for p in folder.rglob("*") if p.is_file()}, mtimes, op)
        finally:
            shutil.rmtree(tmp)


class Cells(unittest.TestCase):
    def test_the_cell_table_and_the_pattern(self):
        cells = mb.all_cells(quick=False)
        ids = [c["id"] for c in cells]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual({c["group"] for c in cells}, {"build", "start", "update", "apply", "applyserve",
                                                       "keepgen", "sharing", "growth", "floor", "answer", "sample"})
        self.assertEqual(sum(1 for c in cells if c["group"] == "build"), 6)
        for group in ("build", "update", "apply", "applyserve", "keepgen"):
            self.assertTrue(all(c["runs"] == 5 for c in cells if c["group"] == group), group)
        self.assertEqual({c["op"] for c in cells if c["group"] in ("apply", "applyserve")},
                         {"one-small", "pct-change", "pct-delete"})
        serve = [c for c in cells if c.get("way", "").startswith("serve-")]
        self.assertTrue(all(c["min_requests"] == (100 if c["way"] == "serve-scan" else 200) for c in serve))
        process = [c for c in cells if c["group"] == "answer" and not c["way"].startswith("serve-")]
        self.assertTrue(all(c["min_requests"] == 20 for c in process))
        capped = {c["id"] for c in process if c.get("cap_requests")}
        self.assertEqual(capped, {"answer/f100000/search/%s" % b for b in mb.BANDS})  # ruling 14, and only these
        self.assertTrue(all(c["cap_requests"] == 5 for c in process if c.get("cap_requests")))
        picked = mb.select_cells(cells, "build/*,update/heavy/one-*")
        self.assertEqual({c["id"] for c in picked},
                         {i for i in ids if i.startswith("build/")} | {"update/heavy/one-small", "update/heavy/one-large",
                                                                       "update/heavy/one-rename"})
        self.assertEqual(mb.select_cells(cells, ""), cells)
        self.assertEqual(sum(1 for c in mb.all_cells(quick=True) if c["group"] == "build" and c["runs"] == 2), 6)

    def test_labels_by_load(self):
        self.assertEqual(mb.label_for(1.99, 0.5, 2.0, False), "baseline")
        self.assertEqual(mb.label_for(0.5, 2.0, 2.0, False), "loaded")
        self.assertEqual(mb.label_for(2.5, 0.1, 2.0, False), "loaded")
        self.assertEqual(mb.label_for(6.99, 6.99, 2.0, False), "loaded")
        self.assertEqual(mb.label_for(5.0, 7.0, 2.0, False), "trial")
        self.assertEqual(mb.label_for(7.5, 1.0, 2.0, False), "trial")
        self.assertEqual(mb.label_for(9.0, 9.0, 2.0, True), "quick")

    def test_a_cell_is_rerun_only_as_a_trial_and_only_when_asked(self):
        tmp = Path(tempfile.mkdtemp())
        loads = [(9.0, 9.0, 9.0)]
        original = os.getloadavg
        try:
            mb.os.getloadavg = lambda: loads[0]
            ws = mb.Workspace(tmp / "scratch", False)
            out = tmp / "out"
            runner = mb.Runner(Path(sys.executable), ws, out)
            calls = []
            runner.build_cell = lambda cell: calls.append(cell["id"]) or {"n": 1, "errors": 0}
            cell = {"id": "build/f1000", "group": "build", "folder": "f1000"}
            self.assertTrue(runner.run_cell(cell))
            self.assertEqual(json.loads(mb.cell_file(out, cell["id"]).read_text())["label"], "trial")
            self.assertFalse(runner.run_cell(cell))  # finished: skipped
            loads[0] = (1.0, 1.0, 1.0)
            self.assertFalse(runner.run_cell(cell))  # a trial is not rerun unless asked
            self.assertEqual(len(json.loads(mb.cell_file(out, cell["id"]).read_text())["busiest_processes_at_start"]) <= 2, True)
            runner.rerun_trials = True
            self.assertTrue(runner.run_cell(cell))
            self.assertEqual(json.loads(mb.cell_file(out, cell["id"]).read_text())["label"], "baseline")
            self.assertFalse(runner.run_cell(cell))  # a baseline cell is never rerun
            loads[0] = (3.0, 3.0, 3.0)
            runner.force = True
            runner.run_cell(cell)  # loaded
            runner.force = False
            self.assertEqual(json.loads(mb.cell_file(out, cell["id"]).read_text())["label"], "loaded")
            self.assertFalse(runner.run_cell(cell))  # a loaded cell is not rerun unless asked
            loads[0] = (1.0, 1.0, 1.0)
            runner.rerun_loaded = True
            self.assertTrue(runner.run_cell(cell))
            self.assertEqual(json.loads(mb.cell_file(out, cell["id"]).read_text())["label"], "baseline")
            self.assertEqual(len(calls), 4)
        finally:
            mb.os.getloadavg = original
            shutil.rmtree(str(tmp))

    def test_tables_print_baseline_cells_only_and_count_the_rest(self):
        def cell(cid, label):
            stat = {"n": 5, "p50": 1.0, "p95": 2.0, "min": 0.5, "max": 2.5}
            return {"id": cid, "group": "build", "label": label, "n": 5, "errors": 0, "wall_ms": stat,
                    "user_cpu_ms": stat, "sys_cpu_ms": stat, "peak_rss_bytes": stat, "index_bytes": stat,
                    "load_average_before": [1.0, 1, 1], "load_average_after": [1.0, 1, 1]}
        text = mb.tables([cell("build/a", "baseline"), cell("build/b", "trial"), cell("build/c", "trial"),
                          cell("build/e", "loaded"), cell("build/f", "loaded")],
                         ["build/a", "build/b", "build/c", "build/d", "build/e", "build/f"])
        self.assertIn("build/a", text)
        self.assertIn("| build/e |", text)
        self.assertNotIn("| build/b |", text)
        self.assertIn("1 baseline and 2 loaded cells printed", text)
        self.assertIn("2 cells still labelled trial", text)
        self.assertIn("1 planned cells not run", text)
        self.assertIn("Cells in this table: 1 baseline, 2 loaded; 1-minute load from 1.00 to 1.00", text)

    def test_busiest_processes_are_bare_names(self):
        found = mb.busiest_processes()
        self.assertLessEqual(len(found), 2)
        for item in found:
            self.assertNotIn("/", item["name"])


class Sampling(unittest.TestCase):
    REPORT = "\n".join([
        "Header", "Call graph:",
        "    100 Thread_1   DispatchQueue_1: com.apple.main-thread  (serial)",
        "      100 start  (in dyld) + 1  [0x1]",
        "        100 main  (in searchd) + 1  [0x2]",
        "          60 Io.Reader.takeDelimiter  (in searchd) + 1  [0x3]",
        "          30 service.Service.searchKnowledgeTraced  (in searchd) + 1  [0x4]",
        "          + 20 service.Service.searchKnowledgeTraced  (in searchd) + 2  [0x5]",
        "          10 json.Stringify.write  (in searchd) + 1  [0x6]",
        "", "Sort by top of stack"])

    def test_counts_are_inclusive_top_most_and_the_rest_is_other(self):
        groups = mb.SAMPLE_GROUPS["serve-search"]
        got = mb.parse_sample(self.REPORT, groups)
        self.assertEqual(got["total"], 100)
        self.assertEqual(got["groups"]["idle"], 60)
        self.assertEqual(got["groups"]["finding"], 30)  # the nested frame of the same name is not counted again
        self.assertEqual(got["groups"]["building_answer_json"], 10)
        self.assertEqual(got["other"], 0)

    def test_no_call_graph_is_zero(self):
        self.assertEqual(mb.parse_sample("nothing", mb.SAMPLE_GROUPS["serve-search"])["total"], 0)


@unittest.skipIf(os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1", "SEARCH_SIMPLI_NO_ZIG=1")
class QuickEndToEnd(unittest.TestCase):
    # one cell of each group, on folders of a few dozen files (the whole `--quick` run is a command in the document)
    PATTERNS = ("build/f1000,update/f10000/one-small,apply/f10000/one-small,applyserve/f10000/one-small,"
                "keepgen/f10000/one-small,start/process,sharing/f10000/one-small,sharing/f10000/first-file,growth/f10000/ten-apply,floor/serve,answer/f1000/query/in-1-file,answer/f1000/search/in-1-file,"
                "answer/f1000/serve-search_knowledge/in-1-file,answer/f1000/serve-find/in-over-10pct,"
                "answer/f1000/serve-scan/in-no-file")

    @classmethod
    def setUpClass(cls):
        override = os.environ.get("SEARCHD_BINARY")
        cls.binary_dir = tempfile.TemporaryDirectory()
        if override:
            cls.binary = Path(override)
            return
        if shutil.which("zig") is None:
            raise AssertionError("zig is not on PATH and SEARCHD_BINARY is not set")
        prefix = Path(cls.binary_dir.name) / "prefix"
        built = subprocess.run(["zig", "build", "--prefix", str(prefix)], cwd=ROOT / "zig",
                               capture_output=True, text=True, timeout=540)
        if built.returncode != 0:
            raise AssertionError("zig build failed:\n" + built.stderr)
        cls.binary = prefix / "bin" / "searchd"

    @classmethod
    def tearDownClass(cls):
        cls.binary_dir.cleanup()

    def test_quick_run_schema_and_rerun_starts_no_child(self):
        tmp = tempfile.mkdtemp()
        scratch, out = Path(tmp) / "scratch", Path(tmp) / "out"
        base = ["--searchd", str(self.binary), "--scratch", str(scratch), "--out", str(out), "--quick",
                "--cells", self.PATTERNS]
        try:
            self.assertEqual(mb.main(base), 0)
            document = json.loads((out / "results.json").read_text(encoding="utf-8"))
            cells = document["cells"]
            wanted = [c for c in mb.all_cells(quick=True) if c in mb.select_cells(mb.all_cells(quick=True),
                                                                                  self.PATTERNS)]
            self.assertEqual(sorted(c["id"] for c in cells), sorted(c["id"] for c in wanted))
            for c in cells:
                self.assertEqual(c["label"], "quick", c["id"])
                self.assertGreater(c["n"], 0, c["id"])
                self.assertEqual(c["errors"], 0, c["id"])
                self.assertEqual(len(c["load_average_after"]), 3, c["id"])
                self.assertTrue(c["started_utc"], c["id"])
                if c["group"] in ("sharing", "growth"):
                    continue  # no timing in these cells: sizes only (checked below)
                if c["group"] == "floor":
                    self.assertEqual(c["n"], len(c["request_us_all"]), c["id"])
                    continue
                stat = c["request_us"] if "request_us" in c else c["wall_ms"]
                for key in ("n", "p50", "p95", "min", "max"):
                    self.assertIn(key, stat, c["id"])
                self.assertLessEqual(stat["min"], stat["p50"])
                self.assertLessEqual(stat["p50"], stat["p95"])
                self.assertLessEqual(stat["p95"], stat["max"])
                if c["group"] in ("update", "apply", "applyserve", "keepgen"):
                    self.assertIn("changed", c["engine_report"])
                    self.assertIn("bytes_written_to_index_dir", c)
                    self.assertGreater(c["bytes_written_to_index_dir"]["p50"], 0)
                if c["group"] in ("apply", "applyserve"):
                    self.assertGreater(c["request_bytes"], 0)
            tables = (out / "tables.md").read_text(encoding="utf-8")
            # S7-T3a: the index size by section, one table, from the split each build cell holds.
            head, _, rest = tables.partition("### Index size by section")
            size_table, _, tail = rest.partition("\n### ")
            self.assertIn("| build/f1000 | documents-1.hybseg |", size_table)
            self.assertIn("| build/f1000 | **total** |", size_table)
            self.assertNotIn("not measured", size_table)
            tables = head + "### " + tail
            rows = [line for line in tables.splitlines() if line.startswith("| ") and "---" not in line
                    and not line.startswith("| cell")]
            self.assertEqual(len(rows), len(cells))
            self.assertTrue(all("| quick |" in line for line in rows))
            self.assertIn("quick", tables.splitlines()[0])
            # the folder is as it was after every update cell
            self.assertEqual(document["environment"]["quick"], True)
            groups = {c["group"] for c in cells}
            self.assertEqual(groups, {"build", "start", "update", "apply", "applyserve", "keepgen", "sharing", "growth", "floor",
                              "answer"})
            self.assertTrue(all(isinstance(c["warm"], dict) for c in cells))
            summary = json.loads((out / "results-summary.json").read_text(encoding="utf-8"))["cells"]
            self.assertTrue(all("runs" not in c and "request_us_all" not in c for c in summary))
            for sharing in [c for c in cells if c["group"] == "sharing"]:
                self.assertGreater(sharing["new_sections_bytes"], 0)
                self.assertLessEqual(sharing["shared_bytes"], sharing["new_sections_bytes"])
            growth = [c for c in cells if c["group"] == "growth"][0]
            self.assertEqual(len(growth["steps"]), growth["n"] + 1)
            self.assertGreater(growth["index_dir_bytes_after"], growth["index_dir_bytes_before"])
            self.assertEqual(growth["generations_after"][-1], growth["n"] + 1)
            starts = mb.CHILD_STARTS[0]
            self.assertEqual(mb.main(base), 0)  # a rerun: every cell is there, nothing is started
            self.assertEqual(mb.CHILD_STARTS[0], starts)
            self.assertEqual(json.loads((out / "results.json").read_text(encoding="utf-8"))["cells"], cells)
        finally:
            mb.main(["--searchd", str(self.binary), "--scratch", str(scratch), "--quick", "--clean"])
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
