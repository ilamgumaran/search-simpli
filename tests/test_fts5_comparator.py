"""S7-T4: SQLite FTS5 as a comparator beside `searchd`, and the harness that runs both.

What is tested (no test asserts a time or a size): on a tiny generated folder the comparator finds the passage a
hand-made request names; a request is read as the engine reads it (every word quoted, any word may match, FTS5 syntax in a
request is text); a delete, a rename and a change are honoured by an update from the folder, and an index updated
through a change list answers as one built fresh from the changed folder; the comparator's passages are the engine's
(`run_check`, with a built `searchd`) and a build whose passages are made to differ is reported as an error; a
comparator session past its time limit is killed and reported; the adapter's operations hold for both engines in
`--quick` (each cell has n, the percentiles, the load, a label and its engine), and a rerun starts no child. SQLite in
this Python must have FTS5: if it does not, the setup fails and says so (nothing is skipped for it). The tests that need
`searchd` find it as `test_measured_baseline` does (`SEARCHD_BINARY`, or a build; `SEARCH_SIMPLI_NO_ZIG=1` skips). All
content is invented."""

import base64
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import fts5_comparator as fc  # noqa: E402
import measured_baseline as mb  # noqa: E402
import slices_shape  # noqa: E402

FILES = {
    "notes/harbour.txt": "The ferry leaves the harbour at nine.\nBring a lantern for the walk home.\n",
    "notes/garden.txt": "Plant the beans in May.\nWater the beans twice a week.\nThe orchard gate sticks.\n",
    "notes/kitchen.md": "# Soup\n\nSimmer the barley with the leeks.\n\n## Bread\n\nKnead the dough twice.\n",
    "deep/er/quarry.txt": "Slate from the quarry went by cart to the harbour.\n",
    "tamil.txt": "கணினி பயிற்சி\nகோழி குழம்பு\n",
}


def make_folder(path: Path, files=None) -> Path:
    for name, text in (files or FILES).items():
        target = path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return path


def answers(index: Path, requests) -> dict:
    conn = fc.open_index(index)
    try:
        return {r: [(x["chunk_id"], x["citation"]["path"], x["content"], round(x["score"], 9))
                    for x in fc.search(conn, r)["results"]] for r in requests}
    finally:
        fc.close_index(conn, index)


class WithFts5(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("CREATE VIRTUAL TABLE t USING fts5(x)")
        except sqlite3.OperationalError as error:
            self.fail("this Python's SQLite has no FTS5 (%s): the comparator cannot run here" % error)
        finally:
            conn.close()


class Request(unittest.TestCase):
    def test_words_are_cut_as_the_engine_cuts_them(self):
        self.assertEqual(fc.request_words('The "Harbour" lantern, the harbour!'), ["The", "Harbour", "lantern"])
        self.assertEqual(fc.request_words("don't re-use x_y"), ["don", "t", "re", "use", "x", "y"])
        self.assertEqual(fc.request_words("   ...  "), [])
        self.assertEqual(fc.request_words("கணினி பயிற்சி"), ["கணினி", "பயிற்சி"])  # marks stay in the word
        self.assertEqual(fc.request_words("Café"), ["Café"])  # NFC first

    def test_every_word_is_a_quoted_string_and_any_word_may_match(self):
        self.assertEqual(fc.match_expression('beans AND NOT "orchard" NEAR/3 gate*'),
                         '"beans" OR "AND" OR "NOT" OR "orchard" OR "NEAR" OR "3" OR "gate"')
        self.assertIsNone(fc.match_expression("!!!"))


class Answers(WithFts5):
    def build(self, files=None, **kw) -> Path:
        folder = make_folder(self.tmp / "folder", files)
        index = self.tmp / "index"
        report = fc.build(folder, index, **kw)
        self.report = report
        return index

    def test_the_passage_a_request_names_is_found(self):
        index = self.build()
        conn = fc.open_index(index)
        try:
            answer = fc.search(conn, "lantern")
            self.assertEqual([r["citation"]["path"] for r in answer["results"]], ["notes/harbour.txt"])
            top = answer["results"][0]
            self.assertEqual((top["citation"]["start_line"], top["citation"]["end_line"]), (1, 2))
            self.assertIn("Bring a lantern", top["content"])
            self.assertEqual(len(top["chunk_id"]), 20)
            self.assertGreater(top["score"], 0)
            both = fc.search(conn, "harbour barley")  # any word: passages of both
            self.assertEqual({r["citation"]["path"] for r in both["results"]},
                             {"notes/harbour.txt", "notes/kitchen.md", "deep/er/quarry.txt"})
            self.assertEqual(fc.search(conn, "qzxjvkw")["results"], [])
            self.assertEqual(fc.search(conn, "???")["results"], [])
            self.assertLessEqual(len(fc.search(conn, "the", top_k=2)["results"]), 2)
        finally:
            fc.close_index(conn, index)
        self.assertEqual(sorted(os.listdir(index)), ["passages.sqlite"])  # one file is what is left

    def test_the_passages_are_the_repository_splitters(self):
        index = self.build()
        from search_platform import core
        expected = set()
        for path in core._iter_text_files(self.tmp / "folder"):
            relative = path.relative_to(self.tmp / "folder").as_posix()
            for start, end, content, _s, _h, _c in core.file_chunks(relative, path.read_text(encoding="utf-8")):
                expected.add((core._chunk_id(relative, start, end, content), relative, start, end, content))
        self.assertEqual(set(fc.comparator_rows(index)), expected)
        self.assertEqual(self.report["passages"], len(expected))

    def test_a_file_over_the_engines_limit_is_not_indexed(self):
        files = dict(FILES)
        index = self.build(files)
        before = self.report["passages"]
        big = self.tmp / "folder" / "big.txt"
        big.write_text("zebra " * 1_900_000, encoding="utf-8")  # about 11 MB: over MAX_FILE_BYTES
        shutil.rmtree(str(index))
        report = fc.build(self.tmp / "folder", index)
        self.assertEqual(report["passages"], before)

    def test_fts5_syntax_in_a_request_is_text(self):
        index = self.build()
        conn = fc.open_index(index)
        try:
            for text in ('"', 'beans OR', "NOT", "(beans", "beans*", "col:beans", "NEAR(beans gate)", "beans'; DROP TABLE files; --"):
                fc.search(conn, text)  # none raises
            self.assertEqual([r["citation"]["path"] for r in fc.search(conn, "beans* AND")["results"]], ["notes/garden.txt"])
        finally:
            fc.close_index(conn, index)

    def test_the_tamil_marks_variant_keeps_a_word_whole(self):
        for tokenizer in ("unicode61", "tamil-marks"):
            folder = make_folder(self.tmp / ("f-" + tokenizer))
            index = self.tmp / ("i-" + tokenizer)
            fc.build(folder, index, tokenizer=tokenizer)
            conn = fc.open_index(index)
            try:
                found = [r["citation"]["path"] for r in fc.search(conn, "கோழி")["results"]]
            finally:
                fc.close_index(conn, index)
            self.assertEqual(found, ["tamil.txt"], tokenizer)

    def test_the_nosync_variant_is_recorded_and_used(self):
        index = self.build(sync="off")
        conn = fc.open_index(index)
        try:
            self.assertEqual(conn.execute("PRAGMA synchronous").fetchone()[0], 0)
        finally:
            fc.close_index(conn, index)
        conn = fc.open_index(self.build_again("full"))
        try:
            self.assertEqual(conn.execute("PRAGMA synchronous").fetchone()[0], 2)
            self.assertEqual(conn.execute("PRAGMA journal_mode").fetchone()[0], "wal")
            self.assertEqual(conn.execute("PRAGMA fullfsync").fetchone()[0], 0)
            self.assertEqual(conn.execute("PRAGMA checkpoint_fullfsync").fetchone()[0], 0)
        finally:
            fc.close_index(conn, self.tmp / "index2")

    def build_again(self, sync):
        index = self.tmp / "index2"
        fc.build(self.tmp / "folder", index, sync=sync)
        return index


class Updates(WithFts5):
    REQUESTS = ["harbour", "beans gate", "barley leeks", "walnut", "quarry cart", "lantern orchard", "twice"]

    def setUp(self):
        super().setUp()
        self.folder = make_folder(self.tmp / "folder")
        self.index = self.tmp / "index"
        fc.build(self.folder, self.index)

    def fresh(self) -> dict:
        shutil.rmtree(str(self.tmp / "fresh"), ignore_errors=True)
        fc.build(self.folder, self.tmp / "fresh")
        return answers(self.tmp / "fresh", self.REQUESTS)

    def change(self, relative: str, text: str) -> None:
        target = self.folder / relative
        target.write_text(text, encoding="utf-8")
        later = time.time() + 5
        os.utime(str(target), (later, later))

    def test_a_delete_and_a_rename_are_honoured_by_an_update_from_the_folder(self):
        (self.folder / "notes" / "garden.txt").unlink()
        (self.folder / "deep" / "er" / "quarry.txt").rename(self.folder / "deep" / "er" / "pit.txt")
        report = fc.run_update(self.index, folder=self.folder)
        self.assertEqual((report["added"], report["changed"], report["removed"]), (1, 0, 2))
        got = answers(self.index, self.REQUESTS)
        self.assertEqual(got, self.fresh())
        self.assertEqual(got["beans gate"], [])
        self.assertEqual([x[1] for x in got["quarry cart"]], ["deep/er/pit.txt"])

    def test_a_change_is_honoured_and_an_unchanged_folder_changes_nothing(self):
        self.change("notes/harbour.txt", "A walnut tree stands by the harbour.\n")
        report = fc.run_update(self.index, folder=self.folder)
        self.assertEqual((report["added"], report["changed"], report["removed"]), (0, 1, 0))
        self.assertEqual(answers(self.index, self.REQUESTS), self.fresh())
        again = fc.run_update(self.index, folder=self.folder)
        self.assertEqual((again["added"], again["changed"], again["removed"]), (0, 0, 0))

    def test_an_index_updated_through_a_change_list_answers_as_one_built_fresh(self):
        def content(text: str) -> str:
            return base64.b64encode(text.encode("utf-8")).decode("ascii")
        request = {"changes": [
            {"op": "change", "root_id": "r-legacy", "path": "notes/harbour.txt",
             "content_base64": content("A walnut tree stands by the harbour.\n")},
            {"op": "remove", "root_id": "r-legacy", "path": "notes/garden.txt"},
            {"op": "add", "root_id": "r-legacy", "path": "notes/new.txt", "content_base64": content("Lantern oil is in the shed.\nThe barley is in.\n")},
        ]}
        (self.folder / "notes" / "harbour.txt").write_text("A walnut tree stands by the harbour.\n", encoding="utf-8")
        (self.folder / "notes" / "garden.txt").unlink()
        (self.folder / "notes" / "new.txt").write_text("Lantern oil is in the shed.\nThe barley is in.\n", encoding="utf-8")
        request_file = self.tmp / "request.json"
        request_file.write_text(json.dumps(request), encoding="utf-8")
        done = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "fts5_comparator.py"), "update", str(self.index),
                               "--changes", str(request_file)], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        report = json.loads(done.stdout)
        self.assertEqual((report["added"], report["changed"], report["removed"]), (1, 1, 1))
        self.assertEqual(sorted(os.listdir(self.index)), ["passages.sqlite"])
        self.assertEqual(answers(self.index, self.REQUESTS), self.fresh())

    def test_the_session_answers_and_applies(self):
        adapter = mb.Fts5Adapter("fts5")
        session = adapter.open_session(self.index, 60, extra_args=("--allow-write",))
        try:
            method, params = adapter.session_call("folder", "search_knowledge", {"text": "lantern"})
            _elapsed, response = session.call(method, params)
            document = json.loads(response)
            self.assertEqual(document["result"]["results"][0]["citation"]["path"], "notes/harbour.txt")
            _elapsed, response = session.call("apply_changes", {"changes": [{"op": "remove", "root_id": "r", "path": "notes/harbour.txt"}]})
            self.assertEqual(json.loads(response)["result"]["removed"], 1)
            _elapsed, response = session.call(method, params)
            self.assertEqual(json.loads(response)["result"]["results"], [])
            _elapsed, response = session.call("nonsense", {})
            self.assertIn("error", json.loads(response))
        finally:
            usage = session.close()
        self.assertEqual(usage["returncode"], 0)
        self.assertEqual(sorted(os.listdir(self.index)), ["passages.sqlite"])

    def test_a_comparator_session_past_its_time_limit_is_killed_and_reported(self):
        adapter = mb.Fts5Adapter("fts5")
        session = adapter.open_session(self.index, 1)
        pid = session.proc.pid
        time.sleep(2.5)
        usage = session.close()
        self.assertTrue(usage["timed_out"])
        self.assertNotEqual(usage["returncode"], 0)
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)


    def serve_lines(self, lines):
        """Start `serve`, send each line, read one answer per line; returns (answers, the exit code after closing)."""
        proc = subprocess.Popen([sys.executable, "-I", str(ROOT / "scripts" / "fts5_comparator.py"), "serve", str(self.index)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out = []
            for line in lines:
                proc.stdin.write(line + b"\n")
                proc.stdin.flush()
                out.append(json.loads(proc.stdout.readline()))
            proc.stdin.close()
            code = proc.wait(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            proc.stdout.close()
            proc.stderr.close()
        return out, code

    def test_serve_answers_an_error_line_to_a_bad_request_and_goes_on(self):
        search = lambda top_k: json.dumps({"id": 7, "method": "search_knowledge",
                                           "params": {"query": "lantern", "top_k": top_k}}).encode()
        answers_, code = self.serve_lines([
            b"not json", b"[1, 2]", b'{"id": 1, "method": "nonsense"}', search(0), search(-1), b'{"id": 2, "method": "search_knowledge"}',
            search(3)])
        for answer in answers_[:6]:
            self.assertIn("error", answer, answer)
            self.assertNotIn("result", answer)
        self.assertEqual(answers_[2]["id"], 1)
        self.assertIn("top_k", answers_[3]["error"]["message"])
        self.assertEqual(answers_[6]["result"]["results"][0]["citation"]["path"], "notes/harbour.txt")
        self.assertEqual(code, 0)  # the session went on to the end of its input and left one file
        self.assertEqual(sorted(os.listdir(self.index)), ["passages.sqlite"])

    def test_a_database_is_ready_only_when_its_build_finished(self):
        self.assertTrue(mb.Fts5Adapter.ready(self.index))
        self.assertFalse(mb.Fts5Adapter.ready(self.tmp / "none"))
        # a build killed part way leaves a valid database without the row a finished build writes last
        half = self.tmp / "half"
        half.mkdir()
        conn = sqlite3.connect(str(fc.db_path(half)), isolation_level=None)
        fc.tune(conn, "full")
        fc.create(conn, "unicode61", "full")
        conn.close()
        self.assertTrue(fc.db_path(half).is_file())
        self.assertFalse(mb.Fts5Adapter.ready(half))
        with self.assertRaises(SystemExit):
            fc.open_index(half)
        fc.build(make_folder(self.tmp / "other"), self.tmp / "whole")
        self.assertTrue(mb.Fts5Adapter.ready(self.tmp / "whole"))


class SlicesShape(WithFts5):
    def test_the_comparator_slices_child_writes_every_file(self):
        out = slices_shape.run("fts5", self.tmp / "work", slices=2, files=5, library=None)
        self.assertEqual([s["slice"] for s in out["slices"]], [1, 2])
        conn = fc.open_index(self.tmp / "work" / "index")
        try:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM files").fetchone()[0], 10)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM passages").fetchone()[0], 10)
        finally:
            fc.close_index(conn, self.tmp / "work" / "index")
        self.assertEqual(sorted(os.listdir(self.tmp / "work" / "index")), ["passages.sqlite"])


@unittest.skipIf(os.environ.get("SEARCH_SIMPLI_NO_ZIG") == "1", "SEARCH_SIMPLI_NO_ZIG=1")
class WithEngine(WithFts5):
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


class PassageCheck(WithEngine):
    def setUp(self):
        super().setUp()
        self.folder = make_folder(self.tmp / "folder")
        self.engine_index = self.tmp / "engine"
        done = subprocess.run([str(self.binary), "index", str(self.folder), "--out", str(self.engine_index)],
                              capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.index = self.tmp / "index"
        fc.build(self.folder, self.index)

    def test_the_passages_are_the_engines_by_the_reader_and_by_serve(self):
        reader = fc.run_check(self.index, self.engine_index, self.binary, 1 << 30)
        self.assertEqual(reader["way"], "load_index")
        self.assertTrue(reader["equal"], reader)
        self.assertEqual(reader["comparator_passages"], reader["engine_passages"])
        served = fc.run_check(self.index, self.engine_index, self.binary, 1)
        self.assertEqual(served["way"], "list_sources+read_chunk")
        self.assertTrue(served["equal"], served)
        self.assertEqual(served["engine_passages"], reader["engine_passages"])

    def test_passages_made_to_differ_are_found_by_both_ways(self):
        conn = fc.open_index(self.index)
        conn.execute("UPDATE passages SET text = text || ' extra' WHERE path = 'notes/garden.txt'")
        conn.execute("DELETE FROM passages WHERE path = 'tamil.txt'")
        conn.close()
        for limit in (1 << 30, 1):
            report = fc.run_check(self.index, self.engine_index, self.binary, limit)
            self.assertFalse(report["equal"], limit)
            self.assertGreater(report["differ"] + report["only_in_engine"], 0, limit)

    def test_the_serve_way_finds_a_passage_whose_text_alone_differs(self):
        conn = fc.open_index(self.index)
        before = conn.execute("SELECT COUNT(*) FROM passages").fetchone()[0]
        conn.execute("UPDATE passages SET text = text || ' extra' WHERE path = 'notes/garden.txt'")
        conn.close()
        report = fc.run_check(self.index, self.engine_index, self.binary, 1)
        self.assertEqual(report["way"], "list_sources+read_chunk")
        self.assertEqual(report["comparator_passages"], before)
        self.assertFalse(report["equal"], report)
        self.assertGreater(report["differ"], 0, report)

    def test_the_serve_way_finds_one_passage_held_twice_and_another_missing(self):
        conn = fc.open_index(self.index)
        conn.execute("INSERT INTO passages(rowid, text, chunk_id, path, start_line, end_line) "
                     "SELECT (SELECT MAX(rowid) + 1 FROM passages), text, chunk_id, path, start_line, end_line FROM passages "
                     "WHERE path = 'notes/garden.txt'")
        conn.execute("DELETE FROM passages WHERE path = 'deep/er/quarry.txt'")  # one passage: the counts are equal again
        conn.close()
        report = fc.run_check(self.index, self.engine_index, self.binary, 1)
        self.assertEqual(report["comparator_passages"], report["engine_passages"], report)
        self.assertFalse(report["equal"], report)
        self.assertGreater(report["duplicates"], 0, report)
        self.assertGreater(report["only_in_engine"], 0, report)

    def test_a_comparator_build_whose_passages_differ_is_an_error_not_a_measurement(self):
        class Corrupting(mb.Fts5Adapter):
            def build(self, folder, index, tmp_dir):
                run = super().build(folder, index, tmp_dir)
                conn = sqlite3.connect(str(index / fc.DB_NAME))
                conn.execute("UPDATE passages SET text = text || ' changed' WHERE rowid = 1")
                conn.commit()
                conn.close()
                return run

        scratch = self.tmp / "scratch"
        ws = mb.Workspace(scratch, True)
        ws.prepare()
        make_folder(ws.folder("judged-text"))
        ws.stats_file("judged-text").write_text(json.dumps({"files": 5, "bytes": 1, "largest_file_bytes": 1}))
        runner = mb.Runner(self.binary, ws, self.tmp / "out", engines=("searchd", "fts5"))
        runner.adapters["fts5"] = Corrupting("fts5")
        runner.engine = runner.adapters["fts5"]
        record = runner.build_cell({"id": "fts5/build/judged-text", "group": "build", "folder": "judged-text", "runs": 1,
                                    "engine": "fts5"})
        self.assertFalse(record["passages_check"]["equal"])
        self.assertGreaterEqual(record["errors"], 1)
        honest = mb.Runner(self.binary, ws, self.tmp / "out2", engines=("searchd", "fts5"))
        honest.engine = honest.adapters["fts5"]
        record = honest.build_cell({"id": "fts5/build/judged-text", "group": "build", "folder": "judged-text", "runs": 1,
                                    "engine": "fts5"})
        self.assertTrue(record["passages_check"]["equal"])
        self.assertEqual(record["errors"], 0)
        self.assertEqual(record["passages_check"]["comparator_passages"], record["engine_report"]["passages"])


class QuickBothEngines(WithEngine):
    PATTERNS = ("build/f1000,fts5/build/f1000,start/process,fts5/start/process,"
                "update/f10000/one-small,fts5/update/f10000/one-small,update/f10000/one-rename,fts5/update/f10000/one-rename,"
                "apply/f10000/pct-delete,fts5/apply/f10000/pct-delete,applyserve/f10000/one-small,fts5/applyserve/f10000/one-small,"
                "answer/f1000/query/in-1-file,fts5/answer/f1000/query/in-1-file,"
                "answer/f1000/serve-search_knowledge/in-1-file,fts5/answer/f1000/serve-search_knowledge/in-1-file,"
                "applyserve-open/f10000/one-small,fts5-nosync/build/judged-text,fts5-tamil/build/judged-local,slices/*")

    def test_the_default_engine_list_is_the_engine_alone_and_ids_are_the_same(self):
        default = mb.all_cells(quick=True)
        both = mb.all_cells(quick=True, engines=("searchd", "fts5"))
        self.assertEqual([c["id"] for c in both[:len(default)]], [c["id"] for c in default])
        self.assertFalse([c for c in default if "engine" in c or c["group"] == "slices"])
        self.assertTrue(all(c["id"].startswith("fts5/") or c["id"] == "slices/fts5" for c in both[len(default):] if "engine" in c))
        every = mb.all_cells(quick=True, engines=mb.ENGINES)
        ids = [c["id"] for c in every]
        self.assertEqual(len(ids), len(set(ids)))
        for c in every:
            if c.get("engine") in ("fts5-nosync", "fts5-tamil"):
                self.assertIn(c["folder"], mb.JUDGED_FOLDERS)
        self.assertFalse([c for c in every if c.get("engine") and c["group"] in ("sample", "sharing", "growth", "floor", "keepgen")])
        self.assertFalse([c for c in every if c.get("engine") and c["group"] == "answer"
                          and (c["way"] not in ("query", "serve-search_knowledge") or c["kind"] == "scan")])

    def test_quick_run_both_engines_and_a_rerun_starts_no_child(self):
        tmp = tempfile.mkdtemp()
        scratch, out = Path(tmp) / "scratch", Path(tmp) / "out"
        base = ["--searchd", str(self.binary), "--scratch", str(scratch), "--out", str(out), "--quick",
                "--engines", "searchd,fts5,fts5-nosync,fts5-tamil", "--cells", self.PATTERNS]
        try:
            self.assertEqual(mb.main(base), 0)
            cells = json.loads((out / "results.json").read_text(encoding="utf-8"))["cells"]
            chosen = mb.select_cells(mb.all_cells(quick=True, engines=mb.ENGINES), self.PATTERNS)
            self.assertEqual(sorted(c["id"] for c in cells), sorted(c["id"] for c in chosen))
            engines_seen = set()
            for c in cells:
                engine = c.get("engine", "searchd")
                engines_seen.add(engine)
                self.assertEqual(c["id"].startswith(engine + "/") or c["id"] == "slices/fts5", engine != "searchd", c["id"])
                self.assertEqual(c["label"], "quick", c["id"])
                self.assertEqual(c["errors"], 0, c["id"])
                self.assertEqual(len(c["load_average_after"]), 3, c["id"])
                if c["group"] == "slices":
                    self.assertGreater(c["n"] if not c.get("not_measured") else 1, 0, c["id"])
                    if not c.get("not_measured"):
                        self.assertEqual(len(c["per_slice"]), 3)
                        self.assertEqual(c["per_slice"][0]["files"], 50)
                        self.assertIn("p95", c["per_slice"][0]["wall_ms"])
                    elif c["id"] == "slices/fts5":
                        self.fail("the comparator's slices need no library")
                    continue
                self.assertGreater(c["n"], 0, c["id"])
                if c["id"].startswith(("applyserve-open/", "fts5/applyserve/")):
                    # ruling 27: both session-write cells send one search before the timed change
                    self.assertTrue(c.get("first_request") or engine != "searchd", c["id"])
                    for run in c["runs"]:
                        self.assertGreater(run["unmeasured_first_request_ms"], 0, c["id"])
                stat = c["request_us"] if "request_us" in c else c["wall_ms"]
                for key in ("n", "p50", "p95", "min", "max"):
                    self.assertIn(key, stat, c["id"])
                if engine != "searchd" and c["group"] in ("build", "update", "apply"):
                    self.assertIn("sqlite_ms", c["comparator_clocks_ms"], c["id"])
                    self.assertIn("python_cut_ms", c["comparator_clocks_ms"], c["id"])
                if engine != "searchd" and c["group"] == "build":
                    self.assertTrue(c["passages_check"]["equal"], c["id"])
                    self.assertEqual(c["passages_check"]["comparator_passages"], c["engine_report"]["passages"])
                    self.assertEqual(list(c["index_sections_bytes"]), ["passages.sqlite"])
                if engine != "searchd" and c["group"] in ("update", "apply", "applyserve"):
                    self.assertGreater(c["bytes_written_to_index_dir"]["p50"], 0)
                    self.assertEqual(c["engine_report"]["added"] + c["engine_report"]["changed"] + c["engine_report"]["removed"] > 0,
                                     True, c["id"])
            self.assertEqual(engines_seen, {"searchd", "fts5", "fts5-nosync", "fts5-tamil"})
            tables = (out / "tables.md").read_text(encoding="utf-8")
            self.assertIn("## fts5 (a comparator", tables)
            self.assertIn("### Passages: each comparator build", tables)
            self.assertIn("### The consumer application's shape", tables)
            self.assertIn("| fts5/build/f1000 |", tables)
            starts = mb.CHILD_STARTS[0]
            self.assertEqual(mb.main(base), 0)
            self.assertEqual(mb.CHILD_STARTS[0], starts)
        finally:
            mb.main(["--searchd", str(self.binary), "--scratch", str(scratch), "--quick", "--clean"])
            shutil.rmtree(tmp, ignore_errors=True)

    def test_a_tamil_request_cell_says_what_unicode61_does_with_it(self):
        cells = mb.all_cells(quick=True, engines=mb.ENGINES)
        for c in cells:
            if c.get("engine") and c["group"] == "answer" and c["folder"] == "judged-local":
                self.assertIn("Tamil", c["note"])


if __name__ == "__main__":
    unittest.main()
