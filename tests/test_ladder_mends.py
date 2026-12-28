"""The mends after the Test of S9-T28 (rulings 34 to 45). Invented data, stand-ins for the engine, offline.

Where the engine is stood in for: `searchd` is a small program (`index` and `list-files`), way a's child is another,
`serve` is a server in this process, and the command line and the search without an index are replaced in the driver.
"""

from __future__ import annotations

import contextlib
import http.server
import io
import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_ladder_stage as base  # noqa: E402  (its helpers; its test classes are not taken in by name)

common, hb, hk, hc, hs, stage = base.common, base.hb, base.hk, base.hc, base.hs, base.stage
import harness_doors as hd  # noqa: E402
import harness_load as hl  # noqa: E402
import preflight  # noqa: E402

REPO = base.REPO

# Way a's child, stood in: it "indexes" what it is given into list-<n>.json, which the stand-in searchd lists.
CHILD = """
import json, os, sys
spec = json.load(open(sys.argv[1]))
index, drop_at_once, drop_later = spec["index"], {drop_at_once!r}, {drop_later!r}
number = len([n for n in os.listdir(index) if n.startswith("documents-")]) + 1
held = json.load(open(os.path.join(index, "list-%d.json" % (number - 1)))) if number > 1 else []
if number > 1:
    held = [p for p in held if p not in drop_later]
held += [p for p, labels in spec["files"] if not labels and p not in drop_at_once and not p.startswith("controls")]
open(os.path.join(index, "documents-%d.hybseg" % number), "wb").write(bytes(1000))
json.dump(held, open(os.path.join(index, "list-%d.json" % number), "w"))
print(json.dumps({{"documents": len(held), "generation": number, "request_bytes": 1}}))
"""


def program(path: Path, text: str) -> Path:
    path.write_text("#!%s\n%s" % (sys.executable, text) if not text.startswith("#!") else text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


class WayA(base.Temp):
    """Ruling 35: what the index holds is asked of the index."""

    def run_a(self, drop_at_once=(), drop_later=(), labels=None):
        corpus = self.tmp / "corpus"
        corpus.mkdir()
        files = []
        for i in range(4):
            (corpus / ("f%d.txt" % i)).write_text("x" * 100)
            files.append(hc.FileLine("f%d.txt" % i, 100, "", "100MB", "eligible"))
        eligible = {f.path: f.bytes for f in files}
        child = self.tmp / "child.py"
        child.write_text(CHILD.format(drop_at_once=list(drop_at_once), drop_later=list(drop_later)))
        searchd = program(self.tmp / "searchd", base.STAND_IN.format(python=sys.executable))
        with mock.patch.object(hb, "CHILD", child):
            build = hb.run_way_a(self.tmp / "lib", searchd, self.tmp / "idx", corpus, files, eligible, labels or {},
                                 self.tmp, batch_bytes=200)
        return build, hk.silently_missing(eligible, set(build["indexed_paths"]), build["left_out"])

    def test_files_dropped_before_the_call(self):
        build, missing = self.run_a(drop_at_once=["f1.txt"])
        self.assertEqual((build["status"], missing), ("failed", ["f1.txt"]))

    def test_files_removed_by_a_later_batch(self):
        build, missing = self.run_a(drop_later=["f0.txt"])
        self.assertEqual((build["status"], missing), ("failed", ["f0.txt"]))

    def test_a_labelled_file_that_list_files_cannot_show_is_allowed_for_by_name(self):
        build, missing = self.run_a(labels={"f2.txt": ("x",)})
        self.assertEqual((build["status"], missing, build.get("labelled_by_name")), ("done", [], 1))


class Late(unittest.TestCase):
    """Ruling 36."""

    def test_a_late_answer_is_judged(self):
        judged = []

        def classify(record, result):
            judged.append(record["id"])
            return "wrong", "planted"

        for service in (3.0, 9.0):  # late; and still out when the run's grace is over
            del judged[:]
            clock = hl.VirtualClock()
            records = hl.drive(hl.schedule(["n"], 1.0, 1.0, 1), hl.VirtualTransport(clock, lambda item: service),
                               {"n": {}}, clock, deadline=1.0, grace=5.0, classify=classify)
            self.assertEqual([r["outcome"] for r in records], ["too_late"])
            self.assertEqual(judged, [records[0]["id"]], "a late answer reached no gate")


class Counts(unittest.TestCase):
    """Ruling 34."""

    def test_one_place_of_two_is_enough_for_the_gate_and_both_is_a_figure(self):
        def check(expected, found):
            return {"expected": expected, "found_at": {"10": found}, "verdict": "whole" if found == expected
                    else "part" if found else "wrong", "citations": 0, "citation_unreadable": [], "label_leak": []}

        checks = [check(2, 2), check(2, 1), check(2, 0), check(1, 1), check(1, 0)]
        self.assertEqual(hk.gates_at_zero(checks)["expected_place_missing"]["count"], 2)
        self.assertEqual(hk.both_places(checks), {"answers": 3, "both": 1})


class Rules(base.Temp):
    """Rulings 38 and 43: the root."""

    def root(self):
        root = self.tmp / "root"
        common.init_root(root)
        return root

    def test_a_marked_root_without_a_ledger_and_a_negative_line_are_refused(self):
        root = self.tmp / "root"
        root.mkdir()
        (root / common.MARKER).write_text("made by hand\n")
        with self.assertRaisesRegex(common.Refused, "ledger"):
            common.ledger_total(root)
        (root / common.LEDGER).write_text('{"what": "x", "bytes_written": -5}\n')
        with self.assertRaisesRegex(common.Refused, "cannot be read"):
            common.ledger_total(root)

    def test_another_spelling_of_the_repository_is_the_repository(self):
        other = Path(str(REPO).swapcase())
        if not other.exists():
            self.skipTest("this file system tells letter cases apart")
        with self.assertRaisesRegex(common.Refused, "outside the repository"):
            common.require_outside_repository(other / "anywhere")

    def test_a_linked_folder_under_the_root_is_refused(self):
        root = self.root()
        (self.tmp / "elsewhere").mkdir()
        os.symlink(self.tmp / "elsewhere", root / "runs")
        with self.assertRaisesRegex(common.Refused, "link"):
            common.require_marker(root)
        with self.assertRaisesRegex(common.Refused, "link"):
            common.bytes_under(root)

    def test_the_write_limit_counts_what_this_run_has_written(self):
        root = self.root()
        common.ledger_add(root, "before", 600 * common.GB)
        corpus = self.tmp / "corpus"
        corpus.mkdir()
        files = [hc.FileLine("f%d" % i, 100, "", "100MB", "eligible") for i in range(8)]
        calls = []

        def run(argv, out_dir, **kwargs):
            calls.append(1)
            return {"written_bytes_logical": 100 * common.GB, "returncode": 0, "stderr": "",
                    "stdout": json.dumps({"documents": 1, "generation": len(calls)})}

        listed = {f.path: 1 for f in files}
        with mock.patch.object(hs, "run_sampled", run), mock.patch.object(hb, "list_files", lambda *a: listed):
            build = hb.run_way_a(self.tmp / "lib", self.tmp / "searchd", self.tmp / "idx", corpus, files,
                                 {f.path: 100 for f in files}, {}, self.tmp, batch_bytes=100, root=root,
                                 forecast={"peak_disk_bytes": 1, "written_bytes": 300 * common.GB})
        self.assertLessEqual(len(calls), 5, "%d batches ran past a limit of 1 TB with 600 GB written before" % len(calls))
        self.assertEqual(build["status"], "failed")
        self.assertIn("refused before batch", build["reason"])

    def test_an_eligible_file_listed_with_no_passage_is_not_indexed(self):
        corpus = self.tmp / "corpus"
        corpus.mkdir()
        for name in ("a", "b"):
            (corpus / name).write_text("x" * 100)
        text = base.STAND_IN.format(python=sys.executable)
        text = text.replace('"chunks": 1}', '"chunks": 0 if n == "b" else 1}')
        searchd = program(self.tmp / "searchd", text)
        build = hb.run_way_b(searchd, self.tmp / "idx", corpus, {"a": 100, "b": 100}, {"a": 100, "b": 100},
                             self.tmp, 10 ** 6, filename_index=False)
        self.assertEqual((build["status"], build["indexed_paths"]), ("failed", ["a"]))


class Preflight(base.Temp):
    """Ruling 42."""

    def test_10_gb_at_the_measured_ratio_is_refused_as_the_driver_refuses_it(self):
        root = self.tmp / "root"
        lines = []
        with contextlib.redirect_stdout(io.StringIO()) as out:
            try:
                status = preflight.main(["--root", str(root), "--init-root", "--stage", "10GB",
                                         "--index-ratio", "1.886"])
            except SystemExit:
                self.fail("the preflight cannot make the root it needs")
        lines = out.getvalue()
        self.assertEqual(status, 1, lines)
        self.assertIn("way a REFUSED: all bytes written", lines)


class GrowingSearch(base.Temp):
    """Ruling 41c."""

    @unittest.skipUnless(sys.platform == "darwin", "the physical footprint is measured on macOS only")
    def test_the_search_without_an_index_is_stopped_at_the_line(self):
        stub = program(self.tmp / "grows", base.GROWS.format(python=sys.executable).replace('"index"', '"search"'))
        with self.assertRaisesRegex(RuntimeError, "memory line"):
            hd.direct_search(stub, self.tmp, "q", memory_line=100 * 1024 * 1024, run_dir=self.tmp, timeout_s=60)


class Engine:
    """A stand-in for `serve`, the command line and the search without an index, over one corpus: by default every
    question is answered with its expected places, read from the files."""

    def __init__(self, root: Path):
        top = next(p for p in root.iterdir() if (p / "needles.jsonl").is_file())
        self.corpus = hc.read(top / "manifest.jsonl", top / "needles.jsonl")
        self.folder = top / "corpus"
        self.by_question = {n.question: n for n in self.corpus.needles}
        self.serve_adds, self.line_adds, self.asked = {}, [], []

    def answer(self, question: str, labels=()) -> dict:
        needle = self.by_question[question]
        results = []
        if all(label in labels for label in needle.asker):
            for place in needle.places:
                text = (self.folder / place.path).read_text(encoding="utf-8-sig")
                first, last = place.first_line or 1, place.last_line or 1  # a fact in a file's name has no line
                lines = text.splitlines()[first - 1:last]
                results.append({"path": place.path, "start_line": first, "end_line": last,
                                "content": "\n".join(lines).strip(), "score": 1.0})
        return {"results": results}

    @contextlib.contextmanager
    def serve(self, *_args, **_kwargs):
        engine = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                params = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["params"]
                result = engine.answer(params["query"], params.get("principal_labels", ()))
                result.update(engine.serve_adds)
                body = json.dumps({"jsonrpc": "2.0", "id": 1, "result": result}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield mock.Mock(port=server.server_address[1])
        finally:
            server.shutdown()
            server.server_close()

    def line(self, _searchd, _index, question, *_args, **_kwargs):
        return {"results": self.answer(question)["results"] + self.line_adds}

    def direct(self, _searchd, _folder, question, *_args, **kwargs):
        self.asked.append(kwargs)
        return {"results": self.answer(question)["results"] + self.line_adds}


class Reports(base.Driven):
    """Rulings 37, 40, 41, 43 to 45, through the driver."""

    def setUp(self):
        super().setUp()
        self.searchd = program(self.tmp / "searchd", base.STAND_IN.format(python=sys.executable))
        self.lib = self.tmp / "lib"
        self.lib.write_text("no library is called")
        child = self.tmp / "child.py"
        child.write_text(CHILD.format(drop_at_once=[], drop_later=[]))
        patch = mock.patch.object(hb, "CHILD", child)
        patch.start()
        self.addCleanup(patch.stop)

    def built(self, run, way, *more):
        self.corpus(run, way, self.searchd, self.lib, *more)
        self.step("validate", run)
        self.step("build", run)
        return self.root / "runs" / run

    def checked(self, run, engine=None):
        engine = engine or Engine(self.root)
        with mock.patch.object(hd, "Serve", engine.serve), mock.patch.object(hd, "cli_query", engine.line), \
                mock.patch.object(hd, "direct_search", engine.direct), \
                mock.patch.object(hd, "mcp_one_call", lambda *a: {"initialized": True, "tool_call_answered": True}):
            self.step("check", run)
        return engine

    def report(self, run, *more):
        self.step("report", run, *more)
        folder = self.root / "runs" / run / "report"
        return json.loads((folder / "report.json").read_text()), (folder / "report.md").read_text()

    def verdicts(self, data):
        gates = {name: gate["verdict"] for name, gate in data["gates_at_zero"].items()}
        plan = {g["gate"]: g for g in data["plan_gates"]}
        return gates, plan["correctness"]

    def test_way_b_alone_is_not_judged_and_never_failed_for_a_gate_not_run(self):
        self.built("b", "b")
        engine = self.checked("b")
        data, _page = self.report("b")
        gates, correctness = self.verdicts(data)
        self.assertEqual(gates["label_leak"], "not run")
        self.assertEqual((correctness["verdict"], "label_leak" in correctness["why"]), ("not judged", True),
                         correctness)
        self.assertIn("way a against way b", " ".join(data["unmeasured"]))
        settings = json.loads((self.root / "runs" / "b" / "settings.json").read_text())
        self.assertEqual({k.get("memory_line") for k in engine.asked}, {settings["memory_line_bytes"]})

    def test_the_reason_a_way_was_not_run_and_what_is_said_of_mcp(self):
        self.built("b", "b")
        self.checked("b")
        try:
            data, page = self.report("b", "--not-run", "a", "not run: refused by the limit on bytes written (forecast)")
        except SystemExit:
            self.fail("the report takes no reason for a way not run")
        self.assertIn("refused by the limit on bytes written", page)
        self.assertIn("only that a reply came", page)
        self.assertIn("way a: not run: refused", " ".join(data["unmeasured"]))

    def test_way_a_built_and_not_checked(self):
        self.built("a", "a")
        self.built("b", "b")
        self.checked("b")
        data, _page = self.report("b", "--with", "a")
        gates, correctness = self.verdicts(data)
        self.assertEqual({gates[g] for g in ("citation_unreadable", "label_leak", "expected_place_missing",
                                             "difference_from_exact_plan")}, {"not run"}, gates)
        self.assertEqual(correctness["verdict"], "not judged")
        unmeasured = " ".join(data["unmeasured"])
        self.assertIn("run a (way a) has no check", unmeasured)
        self.assertIn("way a against way b", unmeasured)

    def test_the_serve_door_is_held_against_the_command_line(self):
        self.built("b", "b")
        engine = Engine(self.root)
        engine.line_adds = [{"path": "natural/none.md", "start_line": 1, "end_line": 1, "content": "x", "score": 0.5}]
        self.checked("b", engine)
        data, _page = self.report("b")
        gates, correctness = self.verdicts(data)
        self.assertEqual(gates["difference_from_exact_plan"], "fail")
        self.assertEqual(correctness["verdict"], "fail")

    def test_the_leak_gate_reads_the_whole_answer(self):
        self.built("a", "a")
        engine = Engine(self.root)
        labelled = sorted(engine.corpus.labels_by_path())[0]
        engine.serve_adds = {"warnings": ["beside the results: %s" % labelled]}
        self.checked("a", engine)
        data, _page = self.report("a")
        self.assertGreater(data["gates_at_zero"]["label_leak"]["count"], 0)

    def test_the_answer_of_a_labelled_question_is_a_leak_to_one_without_the_label(self):
        self.built("a", "a")
        engine = Engine(self.root)
        secrets = [json.loads(line) for line in
                   (engine.folder.parent / "needles.jsonl").read_text().splitlines()]
        engine.serve_adds = {"match_sections": [n["answer"] for n in secrets if n["kind"] == "labelled"]}
        self.checked("a", engine)
        data, _page = self.report("a")
        self.assertGreater(data["gates_at_zero"]["label_leak"]["count"], 0)

    def test_a_file_the_manifest_does_not_name(self):
        self.corpus("b", "b", self.searchd, self.lib)
        self.step("validate", "b")
        extra = next(self.root.glob("100MB-*")) / "corpus" / "added.txt"
        extra.write_text("added after the validator\n")
        code, text = base.run_stage("build", "--root", self.root, "--run", "b")
        self.assertEqual((code, "does not name" in text), (2, True), text)
        extra.rename(self.tmp / "added.txt")
        self.step("build", "b")
        (self.tmp / "added.txt").rename(extra)
        self.assertIn("does not name", self.step("check", "b", ok=False))

    def test_settings_changed_between_steps(self):
        run = self.built("b", "b")
        settings = json.loads((run / "settings.json").read_text())
        settings["oracle_per_kind"] = 0
        (run / "settings.json").write_text(json.dumps(settings))
        self.assertIn("did not read the settings", self.step("report", "b", ok=False))

    def test_the_controls_ledger_line_is_what_it_wrote(self):
        run = self.built("b", "b")
        counts = iter((10 ** 9, 3 * 10 ** 9))
        with mock.patch.object(hs, "usage_of", lambda pid: {"logical_written_bytes": next(counts)}):
            self.step("control", "b")
        written = json.loads((run / "control.json").read_text())["build"].get("written_bytes")
        self.assertEqual(written, 2 * 10 ** 9)
        lines = [json.loads(line) for line in (self.root / common.LEDGER).read_text().splitlines()]
        self.assertEqual(lines[-1], {"what": "b fts5", "bytes_written": 2 * 10 ** 9})

    def test_one_run_at_a_time_under_a_root(self):
        import fcntl
        self.built("b", "b")
        with open(self.root / ".ladder-lock", "a+") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            text = self.corpus("two", "b", self.searchd, self.lib, ok=False)
        self.assertIn("another run holds the lock", text)
        self.corpus("three", "b", self.searchd, self.lib)  # released: no stale lock is left to remove


class Children(base.Driven):
    """Ruling 39."""

    def stub(self, on_index: str):
        text = base.STAND_IN.format(python=sys.executable)
        text = text.replace('if args[0] == "index":\n', 'if args[0] == "index":\n' + on_index)
        return program(self.tmp / "searchd", text)

    def set_up_run(self, on_index, *more):
        lib = self.tmp / "lib"
        lib.write_text("no library is called")
        self.corpus("b", "b", self.stub(on_index), lib, *more)
        self.step("validate", "b")
        return self.root / "runs" / "b"

    def ended_in_words(self, run, word):
        try:
            code, text = base.run_stage("build", "--root", self.root, "--run", "b")
        except RuntimeError as exc:
            self.fail("the driver ended in a traceback: %r" % exc)
        self.assertEqual(code, 0, text)
        build = json.loads((run / "build.json").read_text())["build"]
        self.assertEqual(build["status"], "failed")
        self.assertIn(word, build["reason"])
        self.assertIn(word, text)
        self.assertIn('"what": "b way b"', (self.root / common.LEDGER).read_text())
        self.assertIn("there is no index to ask", self.step("check", "b", ok=False))

    def test_a_child_that_dies(self):
        run = self.set_up_run("    os.kill(os.getpid(), 9)\n")
        self.ended_in_words(run, "signal SIGKILL")

    def test_a_child_that_hangs_past_its_limit(self):
        run = self.set_up_run("    import threading; threading.Event().wait(60)\n", "--process-timeout", 1)
        self.ended_in_words(run, "ran past its limit of 1 s")

    def test_the_driver_ended_while_a_child_runs(self):
        pid_file = self.tmp / "child.pid"
        self.set_up_run("    import signal, threading\n"
                        "    open(%r, 'w').write(str(os.getpid()))\n"
                        "    os.kill(os.getppid(), signal.SIGTERM)\n"
                        "    threading.Event().wait(60)\n" % str(pid_file))
        done = subprocess.run([sys.executable, stage.__file__, "build", "--root", str(self.root), "--run", "b"],
                              capture_output=True, text=True, timeout=60)
        child = int(pid_file.read_text())
        try:
            os.kill(child, 0)
        except ProcessLookupError:
            pass
        else:
            os.kill(child, signal.SIGKILL)
            self.fail("the engine child ran on after its driver was ended")
        self.assertEqual(done.returncode, 3, done.stderr)
        self.assertIn("SIGTERM", done.stderr)
        self.assertIn("the driver ended by a signal", (self.root / common.LEDGER).read_text())


if __name__ == "__main__":
    unittest.main()
