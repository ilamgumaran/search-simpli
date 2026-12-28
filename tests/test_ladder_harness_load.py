"""The load generator's clock and its planted faults (S9-T27 ruling 7): a server that delays, refuses or drops,
a generator that is itself held up, and a repeated question counted as a new one."""

from __future__ import annotations

import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "ladder"))

import harness_load as hl  # noqa: E402

QUESTIONS = {"q%d" % i: {"params": {"query": "heron %d" % i}} for i in range(5)}


def virtual(held=0, rate=10.0, seconds=100.0, deadline=0.25):
    """The reviewer's ledger: 1,000 questions of 20 ms, `held` of them held 300 ms in the generator."""
    items = hl.schedule(list(QUESTIONS), rate, seconds, seed=1)
    every = len(items) // held if held else 0
    clock = hl.VirtualClock()
    records = hl.drive(items, hl.VirtualTransport(clock, lambda item: 0.020), QUESTIONS, clock, clients=1,
                       deadline=deadline, hold=(lambda r: 0.3 if every and r["id"] % every == 0 else 0))
    return hl.account(records, deadline)


class LedgerTest(unittest.TestCase):
    def test_a_generator_that_is_held_up_is_counted_from_the_time_due(self):
        clean = virtual()
        self.assertEqual(clean["share_in_time_by_due"], 1.0)
        planted = virtual(held=20)
        self.assertEqual(planted["offered"], 1000)
        self.assertEqual(planted["share_in_time_by_due"], 0.98)
        # The clock of the time sent hides it, which is why it is not the one used.
        self.assertEqual(planted["share_in_time_by_sent_not_used"], 1.0)
        self.assertLess(planted["share_in_time_by_due"], 0.99)
        self.assertEqual(planted["outcomes"]["too_late"], 20)

    def test_every_offered_question_has_one_outcome(self):
        row = virtual(held=20)
        self.assertEqual(sum(row["outcomes"].values()), row["offered"])

    def test_the_backlog_is_bounded_and_drops_are_counted(self):
        items = hl.schedule(list(QUESTIONS), 100.0, 2.0, seed=2)
        clock = hl.VirtualClock()
        records = hl.drive(items, hl.VirtualTransport(clock, lambda item: 1.0), QUESTIONS, clock, clients=1,
                           backlog=5, grace=1.0)
        row = hl.account(records)
        self.assertEqual(row["offered"], 200)
        self.assertGreater(row["outcomes"]["never_sent"], 150)
        self.assertEqual(sum(row["outcomes"].values()), 200)

    def test_a_repeated_question_counted_as_a_new_one_is_caught(self):
        items = hl.schedule(list(QUESTIONS), 10.0, 2.0, seed=1)
        self.assertEqual(hl.schedule_problems(items), [])
        self.assertEqual(sum(1 for i in items if i["repeat"]), 15)
        planted = [dict(i) for i in items]
        next(i for i in planted if i["repeat"])["repeat"] = False
        self.assertIn("repeated but counted as new", hl.schedule_problems(planted)[0])
        duplicate = [dict(i) for i in items]
        duplicate[3]["id"] = duplicate[2]["id"]
        self.assertIn("offered twice", hl.schedule_problems(duplicate)[0])


class Stub(BaseHTTPRequestHandler):
    mode = "ok"
    release = None

    def do_POST(self):  # noqa: N802 - the handler's name
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        number = body["id"]
        planted = number % 5 == 0
        if planted and self.mode == "delay":
            threading.Event().wait(0.3)
        if planted and self.mode == "drop":
            self.close_connection = True
            return
        if planted and self.mode == "refuse":
            answer = {"jsonrpc": "2.0", "id": number, "error": {"code": -32005, "message": "busy"}}
        else:
            answer = {"jsonrpc": "2.0", "id": number, "result": {"results": []}}
        data = json.dumps(answer).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_args):
        pass


class StubServerTest(unittest.TestCase):
    def run_load(self, mode):
        handler = type("H", (Stub,), {"mode": mode})
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            clock = hl.RealClock()
            items = hl.schedule(list(QUESTIONS), 100.0, 0.5, seed=3)
            records = hl.drive(items, hl.HttpTransport(clock, server.server_address[1]), QUESTIONS, clock,
                               clients=20, deadline=0.2)
            return hl.account(records, 0.2)
        finally:
            server.shutdown()
            server.server_close()

    def test_a_server_that_answers_is_whole(self):
        row = self.run_load("ok")
        self.assertEqual(row["outcomes"]["whole"], 50)

    def test_a_server_that_delays_is_counted_too_late(self):
        row = self.run_load("delay")
        self.assertEqual(row["outcomes"]["too_late"], 10)
        self.assertEqual(row["outcomes"]["whole"], 40)

    def test_a_server_that_refuses_is_counted_refused(self):
        row = self.run_load("refuse")
        self.assertEqual(row["outcomes"]["refused"], 10)

    def test_a_server_that_drops_is_counted_an_error(self):
        row = self.run_load("drop")
        self.assertEqual(row["outcomes"]["error"], 10)
        self.assertEqual(sum(row["outcomes"].values()), 50)


if __name__ == "__main__":
    unittest.main()
