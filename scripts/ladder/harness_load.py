"""A load that keeps its own clock (S9-T27 rulings 6 and 7).

Questions are offered at a fixed rate from a seeded schedule made before the run. Every one has an id and a time it
is due; lateness is counted from that time, not from when it was sent. The generator keeps its own queue within a
bound and counts what it had to drop, and every offered question ends in exactly one outcome.

`drive` is one event loop for a real clock and for a test's virtual clock. A transport has `start(item, question)`
(returning a handle with `done()`, `answered` and `result`) and `wait(seconds)`.
"""

from __future__ import annotations

import ctypes
import http.client
import json
import random
import socket
import threading
import time

OUTCOMES = ("whole", "part", "wrong", "unjudged", "refused", "error", "too_late", "never_sent")
BACKLOG = 256
CLIENTS = 4
DEADLINE_S = 0.25


def schedule(needle_ids: list, rate: float, seconds: float, seed: int) -> list:
    """Items {id, needle, repeat, due}: due is seconds from the start; `repeat` says the needle was offered before."""
    rng = random.Random(seed)
    order = list(needle_ids)
    items, seen, position = [], set(), 0
    rng.shuffle(order)
    for number in range(int(round(rate * seconds))):
        if position >= len(order):
            rng.shuffle(order)
            position = 0
        needle = order[position]
        position += 1
        items.append({"id": number, "needle": needle, "repeat": needle in seen, "due": number / rate})
        seen.add(needle)
    return items


def schedule_problems(records: list) -> list:
    """What is wrong with a ledger of offered questions: an id twice, or a repeat counted as a new one."""
    problems, ids, seen = [], set(), set()
    for record in records:
        if record["id"] in ids:
            problems.append("id %s offered twice" % record["id"])
        ids.add(record["id"])
        was_seen = record["needle"] in seen
        if record["repeat"] != was_seen:
            problems.append("id %s: question %s %s" % (
                record["id"], record["needle"],
                "repeated but counted as new" if was_seen else "new but counted as a repeat"))
        seen.add(record["needle"])
    return problems


class RealClock:
    def __init__(self):
        self.start = time.monotonic()

    def now(self) -> float:
        return time.monotonic() - self.start

    def hold(self, seconds: float) -> None:
        threading.Event().wait(seconds)


class VirtualClock:
    def __init__(self):
        self.value = 0.0

    def now(self) -> float:
        return self.value

    def hold(self, seconds: float) -> None:
        self.value += seconds


LAST_WAIT_S = 30.0  # the longest the doors wait for one answer


def drive(items: list, transport, questions: dict, clock, clients: int = CLIENTS, backlog: int = BACKLOG,
          deadline: float = DEADLINE_S, grace: float = 5.0, classify=None, hold=None) -> list:
    """Offer `items`; return one record a question: id, needle, repeat, due, sent, answered, outcome, reason.

    `classify(item, result)` -> (outcome, reason) for an answer in time. `hold(item)` -> seconds the generator
    itself is held before it sends that item (a planted fault; None in a run)."""
    records = [{**item, "sent": None, "answered": None, "outcome": None, "reason": ""} for item in items]
    queue, inflight, position = [], {}, 0
    end = (items[-1]["due"] if items else 0.0) + grace
    while True:
        now = clock.now()
        while position < len(records) and records[position]["due"] <= now:
            record = records[position]
            if len(queue) >= backlog:
                record["outcome"], record["reason"] = "never_sent", "the generator's backlog was full"
            else:
                queue.append(record)
            position += 1
        for number, handle in list(inflight.items()):
            if handle.done():
                _finish(records[number], handle, deadline, classify)
                del inflight[number]
        if queue and len(inflight) < clients and now <= end:
            record = queue.pop(0)
            if hold is not None:
                seconds = hold(record)
                if seconds:
                    clock.hold(seconds)
            record["sent"] = clock.now()
            inflight[record["id"]] = transport.start(record, questions[record["needle"]])
            continue
        if now > end or (position >= len(records) and not queue and not inflight):
            break
        next_due = records[position]["due"] if position < len(records) else end
        transport.wait(max(0.0, min(next_due, end) - now), inflight)
    # An answer still out when the run ends is waited for, so that it is judged too (as too late).
    last = clock.now() + LAST_WAIT_S
    while inflight and clock.now() < last:
        for number, handle in list(inflight.items()):
            if handle.done():
                _finish(records[number], handle, deadline, classify)
                del inflight[number]
        if inflight:
            transport.wait(min(0.05, max(0.0, last - clock.now())), inflight)
    for record in records:
        if record["outcome"] is None:
            handle = inflight.get(record["id"])
            if handle is not None:
                record["outcome"], record["reason"] = "too_late", "no answer by the end of the run"
            else:
                record["outcome"], record["reason"] = "never_sent", "still queued at the end of the run"
    return records


def _finish(record: dict, handle, deadline: float, classify) -> None:
    record["answered"] = handle.answered
    kind, result = handle.result
    late = handle.answered - record["due"] > deadline
    if kind == "error":
        record["outcome"], record["reason"] = "error", result
    elif kind == "refused":
        record["outcome"], record["reason"] = "refused", result
    else:
        # Every answer that arrives is judged; that it was late is a matter of its time only.
        judged = classify(record, result) if classify else ("whole", "")
        if late:
            record["outcome"], record["reason"] = "too_late", "answered %.3f s after it was due" % (
                handle.answered - record["due"])
        else:
            record["outcome"], record["reason"] = judged


def percentile(values: list, fraction: float):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, int(-(-fraction * len(ordered) // 1)) - 1))]


def account(records: list, deadline: float = DEADLINE_S, answerable: set = None) -> dict:
    """Every offered question in one outcome, the latencies from the time due, and the share in time."""
    offered = len(records)
    outcomes = {name: 0 for name in OUTCOMES}
    for record in records:
        outcomes[record["outcome"]] += 1
    if sum(outcomes.values()) != offered:
        raise ValueError("the outcomes do not add up to the offered questions")
    answered = [r for r in records if r["answered"] is not None]
    from_due = [r["answered"] - r["due"] for r in answered]
    in_time = sum(1 for r in answered if r["answered"] - r["due"] <= deadline and r["outcome"] in
                  ("whole", "part", "wrong", "unjudged"))
    by_sent = sum(1 for r in answered if r["answered"] - r["sent"] <= deadline)
    whole = outcomes["whole"]
    return {"offered": offered, "distinct_questions": len({r["needle"] for r in records}),
            # How many of the offered questions have an answer in the corpus (None: not said by the caller).
            "offered_with_an_answer": None if answerable is None
            else sum(1 for r in records if r["needle"] in answerable),
            "repeats": sum(1 for r in records if r["repeat"]), "outcomes": outcomes,
            "answered": len(answered), "answered_in_time": in_time,
            "share_in_time_by_due": in_time / offered if offered else None,
            "share_in_time_by_sent_not_used": by_sent / offered if offered else None,
            "share_whole_by_deadline": whole / offered if offered else None,
            "latency_s": {"p50": percentile(from_due, 0.50), "p95": percentile(from_due, 0.95),
                          "p99": percentile(from_due, 0.99)},
            "queue_wait_s": {"p95": percentile([r["sent"] - r["due"] for r in answered], 0.95)},
            "problems": schedule_problems(records), "deadline_s": deadline}


class _Handle:
    def __init__(self):
        self.answered = None
        self.result = None
        self.finished = threading.Event()

    def done(self) -> bool:
        return self.finished.is_set()


class _Threaded:
    """A transport that runs `call(item, question)` -> (kind, result) in a thread of its own for each request."""

    def __init__(self, clock):
        self.clock = clock
        self.wake = threading.Event()

    def start(self, item: dict, question: dict) -> _Handle:
        handle = _Handle()

        def work():
            try:
                handle.result = self.call(item, question)
            except Exception as exc:  # noqa: BLE001 - any failure of one request is its outcome
                handle.result = ("error", "%s: %s" % (type(exc).__name__, str(exc)[:200]))
            handle.answered = self.clock.now()
            handle.finished.set()
            self.wake.set()

        threading.Thread(target=work, daemon=True).start()
        return handle

    def wait(self, seconds: float, inflight: dict) -> None:
        # In short steps: macOS lets a timed wait overshoot by about a tenth, up to 10 ms, and the generator would
        # send that much after the time due. The caller's loop asks again for what is left.
        self.wake.wait(min(seconds, max(seconds * 0.5, 0.001), 0.004))
        self.wake.clear()


class HttpTransport(_Threaded):
    """JSON-RPC over the loopback HTTP door of `searchd serve`; one connection a request, as the door takes them."""

    def __init__(self, clock, port: int, timeout: float = 30.0):
        super().__init__(clock)
        self.port, self.timeout = port, timeout

    def call(self, item: dict, question: dict):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=self.timeout)
        try:
            body = json.dumps({"jsonrpc": "2.0", "id": item["id"], "method": "search_knowledge",
                               "params": question["params"]}).encode("utf-8")
            connection.request("POST", "/", body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            data = json.loads(response.read())
        except (OSError, socket.timeout, http.client.HTTPException, ValueError) as exc:
            return "error", "%s: %s" % (type(exc).__name__, str(exc)[:200])
        finally:
            connection.close()
        if "error" in data:
            return "refused", str(data["error"].get("message", ""))[:200]
        return "answer", data.get("result", {})


class LibraryTransport(_Threaded):
    """`ss_query` on one handle from several threads: the header allows it ("a single ss_handle may be read
    concurrently from multiple threads: ss_status/ss_query/ss_evidence and the 2.0.0 read functions")."""

    def __init__(self, clock, lib_path: str, index: str):
        super().__init__(clock)
        lib = ctypes.CDLL(lib_path)
        lib.ss_open.argtypes = [ctypes.c_char_p]
        lib.ss_open.restype = ctypes.c_void_p
        lib.ss_close.argtypes = [ctypes.c_void_p]
        lib.ss_free.argtypes = [ctypes.c_void_p]
        lib.ss_last_error.restype = ctypes.c_char_p
        lib.ss_query.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t,
                                 ctypes.c_size_t, ctypes.c_char_p]
        lib.ss_query.restype = ctypes.c_void_p
        self.lib = lib
        self.handle = lib.ss_open(index.encode("utf-8"))
        if not self.handle:
            raise OSError("ss_open failed: %s" % lib.ss_last_error().decode("utf-8", "replace"))

    def call(self, item: dict, question: dict):
        params = dict(question["params"])
        query, top_k = params.pop("query"), params.pop("top_k", 10)
        pointer = self.lib.ss_query(self.handle, query.encode("utf-8"), None, 0, top_k,
                                    json.dumps(params).encode("utf-8"))
        if not pointer:
            return "refused", self.lib.ss_last_error().decode("utf-8", "replace")[:200]
        text = ctypes.string_at(pointer)
        self.lib.ss_free(pointer)
        return "answer", json.loads(text)

    def close(self) -> None:
        if self.handle:
            self.lib.ss_close(self.handle)
            self.handle = None


class VirtualTransport:
    """For tests: an answer arrives `service(item)` seconds after it is sent, on a virtual clock."""

    def __init__(self, clock: VirtualClock, service, result=("answer", {})):
        self.clock, self.service, self.result = clock, service, result

    class _Later:
        def __init__(self, clock, at, result):
            self.clock, self.at, self.result, self.answered = clock, at, result, at

        def done(self) -> bool:
            return self.clock.now() >= self.at - 1e-12

    def start(self, item: dict, question: dict):
        return self._Later(self.clock, self.clock.now() + self.service(item), self.result)

    def wait(self, seconds: float, inflight: dict) -> None:
        times = [h.at - self.clock.now() for h in inflight.values() if not h.done()]
        step = min([seconds] + times) if times else seconds
        self.clock.value += max(step, 1e-9)
