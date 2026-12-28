"""The calls of a try and the ledger: one line for each call, written as it ends."""

from __future__ import annotations

import hashlib
import json

import reader_arms as arms
import reader_checks as checks
import reader_judge as judge

WARMUP_PROMPT = arms.prompt("alone", "Who mends the lantern?", [])  # an invented question, thrown away


def case_order(ids) -> list:
    return sorted(ids, key=lambda i: i.encode("utf-8"))


def arm_order(pass_number: int, case_id: str, asked: list) -> list:
    """The arms of a case in the order of the SHA-256 of the pass, a tab, the id, a tab and the arm."""
    return sorted(asked, key=lambda arm: hashlib.sha256(
        ("%d\t%s\t%s" % (pass_number, case_id, arm)).encode("utf-8")).hexdigest())


class Ledger:
    def __init__(self, stream):
        self.stream = stream
        self.records = []

    def write(self, record: dict) -> None:
        self.records.append(record)
        self.stream.write(json.dumps(record, ensure_ascii=False) + "\n")
        self.stream.flush()


class Stop(Exception):
    """The run cannot go on: a check before the first call failed, or the runtime is gone. No call is made after
    it."""

    def __init__(self, check: str, failures: list):
        super().__init__("%s: %s" % (check, "; ".join(failures)))
        self.check, self.failures = check, failures


def prepare(cases: list, passages_of: dict) -> dict:
    """(case id, arm) -> prompt, for every call. Stops, before anything runs, on a forbidden mark."""
    marks = checks.no_marks(cases, passages_of)
    if marks:
        raise Stop("6 no forbidden mark", marks)
    questions = {c["id"]: c["question"] for c in cases}
    return {(cid, arm): arms.prompt(arm, questions[cid], passages) for (cid, arm), passages in passages_of.items()}


def run_pass(client, pass_number: int, cases: list, prompts: dict, passages_of: dict, truth: dict,
             ledger: Ledger, results: dict, alive=None) -> None:
    """One pass on a freshly started runtime. `truth` is case id -> (facts, places, wrong). `results` gets the
    checks of the runtime (checks 2 and 6). `alive` says whether the runtime is still there."""
    failures = checks.runtime_reports(client)
    results["2 runtime reports, pass %d" % pass_number] = failures
    long_ones, tokens = checks.prompt_lengths(client, prompts)
    results["6 no prompt too long, pass %d" % pass_number] = long_ones
    if failures or long_ones:
        raise Stop("2 or 6, pass %d" % pass_number, failures + long_ones)
    ledger.write({"record": "runtime", "pass": pass_number, "props": client.request("GET", "/props"),
                  "slots": client.request("GET", "/slots")})
    warm = client.call(WARMUP_PROMPT)
    if warm["response"] is None:
        raise Stop("warm up, pass %d" % pass_number, warm["errors"])
    hot = checks.temperature(warm["response"])
    results["2 temperature 0, pass %d" % pass_number] = hot
    if hot:
        raise Stop("2 temperature, pass %d" % pass_number, hot)
    ledger.write({"record": "warm-up", "pass": pass_number, "reply": warm["response"]["content"],
                  "generation_settings": warm["response"].get("generation_settings")})
    for cid in case_order(c["id"] for c in cases):
        for arm in arm_order(pass_number, cid, [a for a in arms.ARMS if (cid, a) in prompts]):
            call(client, pass_number, cid, arm, prompts[(cid, arm)], passages_of[(cid, arm)], truth[cid],
                 tokens[(cid, arm)], ledger, alive)


def call(client, pass_number: int, cid: str, arm: str, prompt: str, passages: list, truth: tuple,
         counted_tokens: int, ledger: Ledger, alive=None) -> dict:
    facts, places, wrong = truth
    done = client.call(prompt)
    response = done["response"]
    data = prompt.encode("utf-8")
    text = None if response is None else response["content"]
    stop = None if response is None else response.get("stop_type")
    result = judge.judge(text, stop == "limit", None if arm == "alone" else passages, facts, places, wrong)
    record = {
        "record": "call", "pass": pass_number, "case": cid, "arm": arm,
        "prompt_sha256": hashlib.sha256(data).hexdigest(), "prompt_bytes": len(data),
        "passages": len(passages), "passage_bytes": sum(len(p.text.encode("utf-8")) for p in passages),
        "prompt_tokens": None if response is None else response.get("tokens_evaluated"),
        "prompt_tokens_counted": counted_tokens,
        "cached_tokens": None if response is None else response.get("timings", {}).get("cache_n"),
        "answer_tokens": None if response is None else response.get("tokens_predicted"),
        "predicted_per_second": None if response is None else response.get("timings", {}).get("predicted_per_second"),
        "seconds": done["seconds"], "tries": done["tries"], "errors": done["errors"], "stop": stop, "reply": text}
    record.update(result)
    ledger.write(record)
    if response is None and alive is not None and not alive():
        # a dead runtime is no failed reply: nothing after it could be judged
        raise Stop("the runtime is still there, pass %d" % pass_number,
                   ["after a failed call it does not run or does not answer /health"])
    return record
