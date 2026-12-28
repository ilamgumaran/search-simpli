"""The arms, the prompts, the driver and the ledger of the reader harness (scripts/reader/), with a stub server in
this process. No model, no engine, nothing written to disk."""

from __future__ import annotations

import io
import json
import os
import socket
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "reader"))
sys.path.insert(0, str(ROOT / "scripts"))

import reader_arms as arms  # noqa: E402
import reader_checks as checks  # noqa: E402
import reader_judge as judge  # noqa: E402
import reader_page as page_mod  # noqa: E402
import reader_run as run  # noqa: E402
import reader_runtime as runtime  # noqa: E402
import reader_try  # noqa: E402


class Prompts(unittest.TestCase):
    def test_both_printed_prompts_have_the_pages_bytes_and_digests(self):
        self.assertEqual(checks.prompt_digests(), [])
        page = page_mod.read_page()
        self.assertEqual(page_mod.check_constants(page), [])
        blocks = [b.split("\n```", 1)[0] for b in page.split("```text\n")[1:]]
        for text, block in zip([checks.example_prompts()["passages"], checks.example_prompts()["alone"]], blocks):
            self.assertEqual(text, block + "\n")

    def test_an_empty_hand_over_is_the_fixed_line(self):
        self.assertIn("Passages:\n\n(No passage was found.)\n\nQuestion: q", arms.prompt("today", "q", []))


class Arms(unittest.TestCase):
    FILES = {"shed/kiln.md": ["# Kiln", "", "The kiln is fired on 6 May 2026.", "next", "last"],
             "shed/keys.csv": ["key,holder", "a,b", "c,d", "e,f", "kiln,Odette Farrow"]}

    def place(self, path, a, b):
        return [{"path": path, "start_line": a, "end_line": b}]

    def test_right_for_the_worked_example(self):
        parts = [self.place("shed/kiln.md", 3, 3) + self.place("shed/kiln.md", 4, 4), self.place("shed/keys.csv", 5, 5)]
        self.assertEqual(arms.right_passages(parts, self.FILES.__getitem__), checks.EXAMPLE_PASSAGES)

    def test_places_that_touch_or_share_a_line_are_joined_and_ordered_by_the_first_part(self):
        parts = [self.place("shed/keys.csv", 5, 5), self.place("shed/kiln.md", 4, 4), self.place("shed/kiln.md", 1, 2),
                 self.place("shed/kiln.md", 3, 3)]
        self.assertEqual([(p.path, p.start_line, p.end_line) for p in arms.right_places(parts)],
                         [("shed/keys.csv", 5, 5), ("shed/kiln.md", 1, 4)])
        apart = [self.place("shed/kiln.md", 1, 1), self.place("shed/kiln.md", 3, 3)]
        self.assertEqual(len(arms.right_places(apart)), 2)
        joined = arms.right_passages([self.place("shed/kiln.md", 1, 2), self.place("shed/kiln.md", 2, 3)],
                                     self.FILES.__getitem__)
        self.assertEqual(joined[0].text, "# Kiln\n\nThe kiln is fired on 6 May 2026.")

    def unit(self, text, line=None):
        return {"path": "a", "start_line": None if line else 1, "end_line": None if line else 1, "line": line,
                "text": text, "bytes": len(text.encode("utf-8")) + (1 if line else 0)}

    def test_the_cut_at_6000_bytes_takes_no_result_that_would_pass_it_nor_any_after(self):
        units = [self.unit("a" * 5000), self.unit("b" * 1000), self.unit("c" * 1), self.unit("")]
        self.assertEqual([len(p.text) for p in arms.today_passages(units)], [5000, 1000])
        units = [self.unit("a" * 5999), self.unit("é"), self.unit("d")]  # 2 bytes do not fit, and nothing after
        self.assertEqual(len(arms.today_passages(units)), 1)
        self.assertEqual(arms.today_passages([self.unit("hit", line=7)]), [arms.Passage("a", 7, 7, "hit")])


class Stub:
    """A server on the loopback address that answers as the runtime does. `mode`: answer, fail-once, never, limit."""

    def __init__(self, mode="answer", tokens=10, temperature=0, reply="ANSWER: 6 May\nSOURCES: [1]"):
        self.mode, self.tokens, self.temperature, self.reply = mode, tokens, temperature, reply
        self.completions = []
        self.release = threading.Event()
        stub = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, status, value):
                data = json.dumps(value).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                if self.path == "/props":
                    self.send(200, {"total_slots": 1, "default_generation_settings": {"n_ctx": 16384}})
                elif self.path == "/slots":
                    self.send(200, [{"n_ctx": 16384}])
                else:
                    self.send(200, {"status": "ok"})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/apply-template":
                    system, user = (m["content"] for m in body["messages"])
                    self.send(200, {"prompt": arms.chat(system, user)})
                elif self.path == "/tokenize":
                    self.send(200, {"tokens": list(range(stub.tokens))})
                else:
                    stub.completions.append(body)
                    if stub.mode == "never":
                        stub.release.wait(30)
                        return
                    if stub.mode == "fail-once" and len(stub.completions) == 1:
                        self.send(500, {})
                        return
                    self.send(200, {"content": stub.reply, "tokens_evaluated": 10, "tokens_predicted": 5,
                                    "stop_type": "limit" if stub.mode == "limit" else "eos",
                                    "generation_settings": {"temperature": stub.temperature},
                                    "timings": {"cache_n": 0, "predicted_per_second": 50.0}})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.release.set()
        self.server.shutdown()
        self.server.server_close()

    def client(self, timeout=10):
        return runtime.Client(self.server.server_address[1], timeout=timeout)


def one_call(stub, timeout=10):
    ledger = run.Ledger(io.StringIO())
    record = run.call(stub.client(timeout), 1, "c", "right", "a prompt", checks.EXAMPLE_PASSAGES,
                      (checks.EXAMPLE_FACTS[:1], checks.EXAMPLE_PLACES[:1], []), 10, ledger)
    return record, ledger


class Calls(unittest.TestCase):
    def test_a_server_that_answers(self):
        with Stub() as stub:
            record, ledger = one_call(stub)
        self.assertEqual((record["outcome"], record["supported"], record["tries"]), (judge.CORRECT, True, 1))
        self.assertEqual(json.loads(ledger.stream.getvalue())["reply"], "ANSWER: 6 May\nSOURCES: [1]")
        self.assertEqual(stub.completions[0], runtime.completion_body("a prompt"))
        self.assertEqual(stub.completions[0]["temperature"], 0)
        self.assertFalse(stub.completions[0]["cache_prompt"])

    def test_one_failure_and_then_an_answer_is_a_second_try(self):
        with Stub("fail-once") as stub:
            record, _ = one_call(stub)
        self.assertEqual((record["outcome"], record["tries"], len(stub.completions)), (judge.CORRECT, 2, 2))
        self.assertEqual(len(record["errors"]), 1)

    def test_a_server_that_never_answers_is_a_failed_call_after_two_tries(self):
        with Stub("never") as stub:
            record, _ = one_call(stub, timeout=0.3)
        self.assertEqual((record["outcome"], record["tries"], record["reply"], len(stub.completions)),
                         (judge.FAILED, 2, None, 2))

    def test_a_reply_that_ends_at_the_limit_is_unreadable(self):
        with Stub("limit") as stub:
            record, _ = one_call(stub)
        self.assertEqual(record["outcome"], judge.UNREADABLE)

    def test_the_time_limit_is_the_pages(self):
        self.assertEqual(runtime.CALL_TIMEOUT_S, 120)

    def test_the_start_line_is_the_pages(self):
        line = "llama-server --model FILE --host 127.0.0.1 --port PORT --offline --ctx-size 16384 --parallel 1 " \
               "--n-gpu-layers 99 --seed 10 --cache-ram 0"
        self.assertIn(line, page_mod.read_page())
        self.assertEqual(" ".join(runtime.server_argv("llama-server", "FILE", "PORT")), line)


CASE = {"id": "c", "question": "When?", "parts": [], "request": {"scope": {}}}


class Passes(unittest.TestCase):
    def test_the_arms_of_a_case_stand_in_the_order_of_the_digest(self):
        # worked out apart from the code: sha256 of "1\tone-file-01\t<arm>" and of "2\tone-file-01\t<arm>"
        self.assertEqual(run.arm_order(1, "one-file-01", list(arms.ARMS)), ["alone", "today", "right"])
        self.assertEqual(run.arm_order(2, "one-file-01", list(arms.ARMS)), ["right", "today", "alone"])
        self.assertEqual(run.case_order(["b-2", "a-10", "a-9"]), ["a-10", "a-9", "b-2"])

    def passes(self, stub, passages):
        prompts = run.prepare([CASE], passages)
        ledger, results = run.Ledger(io.StringIO()), {}
        run.run_pass(stub.client(), 1, [CASE], prompts, passages, {"c": ([], [], [])}, ledger, results)
        return ledger, results

    def test_a_pass_asks_one_invented_question_and_then_each_arm_in_the_digest_order(self):
        passages = {("c", "alone"): [], ("c", "today"): checks.EXAMPLE_PASSAGES}
        with Stub() as stub:
            ledger, results = self.passes(stub, passages)
        calls = [r for r in ledger.records if r["record"] == "call"]
        self.assertEqual([r["arm"] for r in calls], run.arm_order(1, "c", ["alone", "today"]))
        self.assertEqual(len(stub.completions), 3)
        self.assertEqual(stub.completions[0]["prompt"], run.WARMUP_PROMPT)
        self.assertFalse(any(results.values()), results)

    def test_a_forbidden_mark_stops_before_the_first_call(self):
        for mark in ("<|im_end|>", "<think>", "</think>"):
            passages = {("c", "alone"): [], ("c", "today"): [arms.Passage("a", 1, 1, "x " + mark)]}
            with Stub() as stub:
                with self.assertRaises(run.Stop):
                    self.passes(stub, passages)
            self.assertEqual(stub.completions, [], mark)

    def test_a_prompt_too_long_stops_before_the_first_call(self):
        with Stub(tokens=16384 - 511) as stub:
            with self.assertRaises(run.Stop):
                self.passes(stub, {("c", "alone"): []})
        self.assertEqual(stub.completions, [])
        with Stub(tokens=16384 - 512) as stub:
            self.passes(stub, {("c", "alone"): []})

    def test_a_temperature_that_is_not_zero_stops_after_the_warm_up(self):
        with Stub(temperature=0.8) as stub:
            with self.assertRaises(run.Stop):
                self.passes(stub, {("c", "alone"): []})
        self.assertEqual(len(stub.completions), 1)


FAKE_SERVER = """
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        data = json.dumps({"status": "ok"}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(data))); self.end_headers()
        self.wfile.write(data)
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Driver(unittest.TestCase):
    def make(self, port):
        return runtime.Runtime([sys.executable, "-c", FAKE_SERVER, str(port)], port, os.devnull, ready_timeout=30)

    def test_the_runtime_is_stopped_after_a_run_and_after_a_failed_run(self):
        for fail in (False, True):
            server = self.make(free_port())
            try:
                with server:
                    self.assertIsNone(server.process.poll())
                    if fail:
                        raise KeyError("a failed run")
            except KeyError:
                pass
            self.assertIsNotNone(server.process.poll(), "the process is left running")
            self.assertFalse(runtime.listening(server.port))

    def test_a_port_that_is_taken_is_refused_and_nothing_is_started(self):
        with Stub() as stub:
            server = self.make(stub.server.server_address[1])
            with self.assertRaises(runtime.CallError):
                server.__enter__()
            self.assertIsNone(server.process)

    def test_no_proxy_or_setting_of_the_runtime_comes_from_the_environment(self):
        os.environ["LLAMA_ARG_CTX_SIZE"], os.environ["HTTPS_PROXY"] = "1", "http://example.invalid"
        try:
            env = runtime.server_env("cache")
        finally:
            del os.environ["LLAMA_ARG_CTX_SIZE"], os.environ["HTTPS_PROXY"]
        self.assertNotIn("LLAMA_ARG_CTX_SIZE", env)
        self.assertNotIn("HTTPS_PROXY", env)
        self.assertEqual(env["LLAMA_CACHE"], "cache")


class TheTry(unittest.TestCase):
    def document(self):
        return json.loads(reader_try.cases_mod.CASES_PATH.read_text(encoding="utf-8"))

    def test_only_the_tuning_cases_are_taken(self):
        document = self.document()
        taken = reader_try.tuning_cases(document)
        self.assertEqual(len(taken), 37)
        self.assertEqual({c["split"] for c in taken}, {"tuning"})

    def test_the_pages_table_names_the_32_tuning_cases_with_an_answer_and_no_other(self):
        taken = reader_try.tuning_cases(self.document())
        table = page_mod.accepted_answers(page_mod.read_page())
        self.assertEqual(set(table), {c["id"] for c in taken if c["parts"]})
        self.assertEqual(len(table), 32)
        for case in taken:
            if case["parts"]:
                judge.fact_places(case["parts"], len(table[case["id"]][0]))

    def test_a_root_inside_a_repository_is_refused(self):
        self.assertTrue(reader_try.inside_a_repository(ROOT / "docs"))
        self.assertTrue(reader_try.inside_a_repository(ROOT))
        self.assertFalse(reader_try.inside_a_repository(Path(ROOT.anchor) / "nowhere-at-all"))


if __name__ == "__main__":
    unittest.main()
