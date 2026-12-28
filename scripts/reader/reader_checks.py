"""The checks "before anything counts" of the registration, as far as they apply to the first try. Each function
returns a list of what failed (empty: passed). The runtime's part (checks 2 and 6b) needs a running server and
takes a client."""

from __future__ import annotations

import hashlib
import unicodedata

import reader_arms as arms
import reader_judge as judge
import reader_page as page_mod
import reader_runtime as runtime

# The worked example of the page: two passages of an invented case, its question, facts and wrong value.
EXAMPLE_QUESTION = "When is the kiln fired, and who holds its key?"
EXAMPLE_PASSAGES = [arms.Passage("shed/kiln.md", 3, 3, "The kiln is fired on 6 May 2026."),
                    arms.Passage("shed/keys.csv", 5, 5, "kiln,Odette Farrow")]
EXAMPLE_FACTS = [["6 May"], ["Odette Farrow", "Farrow"]]
EXAMPLE_WRONG = ["6 June"]
EXAMPLE_PLACES = [[{"path": "shed/kiln.md", "start_line": 3, "end_line": 3}],
                  [{"path": "shed/keys.csv", "start_line": 5, "end_line": 5}]]
_WORDS = {1: "one", 2: "two", 3: "three"}


def example_prompts() -> dict:
    return {"passages": arms.prompt("right", EXAMPLE_QUESTION, EXAMPLE_PASSAGES),
            "alone": arms.prompt("alone", EXAMPLE_QUESTION, [])}


def prompt_digests() -> list:
    """Check 3, first half: the two printed prompts come out with their bytes and digests."""
    bad = []
    wanted = {"passages": (page_mod.PROMPT_PASSAGES_BYTES, page_mod.PROMPT_PASSAGES_SHA256),
              "alone": (page_mod.PROMPT_ALONE_BYTES, page_mod.PROMPT_ALONE_SHA256)}
    for name, text in example_prompts().items():
        data = text.encode("utf-8")
        got = (len(data), hashlib.sha256(data).hexdigest())
        if got != wanted[name]:
            bad.append("prompt %s: %d bytes, %s" % (name, got[0], got[1]))
    return bad


def describe(result: dict, facts: int) -> str:
    """An outcome in the words of the page's table of examples."""
    outcome = result["outcome"]
    if outcome == judge.CORRECT:
        text = "Correct, %s" % ("supported" if result["supported"] else "not supported")
        if result["idle"]:
            text += ", %s idle citation%s" % (_WORDS[len(result["idle"])], "s" if len(result["idle"]) > 1 else "")
        return text
    if outcome == judge.WRONG:
        return "Wrong, %s fact of %s met" % (_WORDS[result["met"]], _WORDS[facts])
    if outcome == judge.UNCLEAR:
        return "Unclear (%s)" % result["unclear"]
    return {judge.IDK: "I do not know", judge.UNREADABLE: "Unreadable", judge.CLAIM: "Unsupported claim",
            judge.FAILED: "Failed"}[outcome]


def judge_example(example: dict) -> str:
    facts = EXAMPLE_FACTS if example["has_answer"] else []
    places = EXAMPLE_PLACES if example["has_answer"] else []
    wrong = EXAMPLE_WRONG if example["has_answer"] else []
    return describe(judge.judge(example["reply"], False, EXAMPLE_PASSAGES, facts, places, wrong), len(facts))


def judge_examples(page: str) -> list:
    """Check 3, second half: the thirteen examples come out as printed."""
    examples = page_mod.judge_examples(page)
    bad = [] if len(examples) == 13 else ["%d examples on the page, not 13" % len(examples)]
    for e in examples:
        got = judge_example(e)
        if got != e["outcome"]:
            bad.append("%r: %s, printed %s" % (e["reply"], got, e["outcome"]))
    return bad


def marked_lines(cases: list, read_lines, generator_lines, right_of: dict) -> list:
    """Check 4, first half: the places of *right*, read back from the folder, are the marked lines, and the passages
    handed over (`right_of`, case id -> passages) are those places with the file's text. `generator_lines` (path,
    first, last) gives the lines the cases were made from; each part's words must be in its first place."""
    bad = []
    for case in cases:
        places = arms.right_places(case["parts"])
        handed = right_of[case["id"]]
        if [(p.path, p.start_line, p.end_line) for p in handed] != [tuple(p) for p in places]:
            bad.append("%s: the passages handed over are not at the marked places" % case["id"])
        for passage in handed:
            lines = read_lines(passage.path)[passage.start_line - 1:passage.end_line]
            if passage.text != "\n".join(lines):
                bad.append("%s: the text handed over is not that of %s, lines %d-%d" % (
                    case["id"], passage.path, passage.start_line, passage.end_line))
        for place in places:
            got = read_lines(place.path)[place.start_line - 1:place.end_line]
            if got != generator_lines(place.path, place.start_line, place.end_line):
                bad.append("%s: %s" % (case["id"], place.path))
        for part in case["parts"]:
            first = part[0]
            lines = read_lines(first["path"])[first["start_line"] - 1:first["end_line"]]
            text = unicodedata.normalize("NFC", "\n".join(lines)).casefold()
            if not all(unicodedata.normalize("NFC", k).casefold() in text for k in first["keys"]):
                bad.append("%s: the words of %s are not in its lines" % (case["id"], first["path"]))
    return bad


def complete(case: dict, passages: list) -> bool:
    """Every part of the case is held by a passage (a `scan` hit is a passage of one line, so containment is the
    scorer's rule for it too)."""
    return bool(case["parts"]) and all(any(judge.holds_place(p, alt) for p in passages for alt in part)
                                       for part in case["parts"])


def made_reply(facts: list, passages: list) -> str:
    """A reply with each fact's first accepted answer and all the citations."""
    forms = [f[0][2:] if f[0].startswith("f:") else f[0] for f in facts]
    return "ANSWER: %s\nSOURCES: %s" % ("; ".join(forms), " ".join("[%d]" % n for n in range(1, len(passages) + 1)))


def made_replies(cases: list, facts_of, places_of, wrong_of, right_of) -> list:
    """Check 5: on the marked places themselves the made reply is correct and supported."""
    bad = []
    for case in cases:
        cid = case["id"]
        passages = right_of[cid]
        result = judge.judge(made_reply(facts_of[cid], passages), False, passages, facts_of[cid], places_of[cid],
                             wrong_of[cid])
        if result["outcome"] != judge.CORRECT or not result["supported"]:
            bad.append("%s: %s" % (cid, describe(result, len(facts_of[cid]))))
    return bad


def no_marks(cases: list, passages_of: dict) -> list:
    """Check 6, the forbidden marks: no question and no passage holds one. `passages_of` is (id, arm) -> passages."""
    bad = []
    for case in cases:
        for (cid, arm), passages in passages_of.items():
            if cid == case["id"]:
                mark = arms.forbidden_mark(case["question"], passages)
                if mark:
                    bad.append("%s, %s: %s" % (cid, arm, mark))
    return bad


def citations(cases: list, passages_of: dict, reader, plan, scorer) -> list:
    """Check 7: in what *today* hands over (`passages_of`, (id, arm) -> passages) the cited lines, read back, are the
    passage's text; and no passage is outside what the asker may see (a file of the folder that the engine can read,
    inside the case's scope)."""
    bad = []
    nfc = scorer.nfc
    known = {nfc(p) for p in plan.mtimes} - {nfc(p) for p in plan.unreadable}
    for case in cases:
        scope = case["request"]["scope"]
        prefix = scope.get("file") or scope.get("path_prefix")
        for p in passages_of[(case["id"], "today")]:
            unit = {"path": p.path, "start_line": p.start_line, "end_line": p.end_line, "line": None, "text": p.text}
            problem = scorer.citation_problem(unit, reader.lines(p.path))
            if problem:
                bad.append("%s: %s: %s" % (case["id"], p.path, problem))
            if nfc(p.path) not in known or (prefix and not nfc(p.path).startswith(nfc(prefix))):
                bad.append("%s: %s is outside what the asker may see" % (case["id"], p.path))
    return bad


def runtime_reports(client) -> list:
    """Check 2 without the temperature (which the runtime reports with a call, see `temperature`): one slot, 16,384
    tokens, and the runtime's own chat form, thinking off, gives the page's tokens for both printed prompts."""
    bad = []
    props = client.request("GET", "/props")
    slots = client.request("GET", "/slots")
    if props.get("total_slots") != 1 or len(slots) != 1:
        bad.append("slots: %s, %d" % (props.get("total_slots"), len(slots)))
    sizes = (props.get("default_generation_settings", {}).get("n_ctx"), slots[0].get("n_ctx"))
    if sizes != (runtime.CTX_SIZE, runtime.CTX_SIZE):
        bad.append("context: %s, %s" % sizes)
    for arm, passages in (("right", EXAMPLE_PASSAGES), ("alone", [])):
        system, user = arms.messages(arm, EXAMPLE_QUESTION, passages)
        theirs = client.request("POST", "/apply-template", {
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "chat_template_kwargs": {"enable_thinking": False}})["prompt"]
        if client.tokenize(theirs) != client.tokenize(arms.chat(system, user)):
            bad.append("the runtime's chat form differs for the %s prompt" % arm)
    return bad


def temperature(response: dict) -> list:
    got = response.get("generation_settings", {}).get("temperature")
    return [] if got == 0 else ["temperature: %s" % got]


def prompt_lengths(client, prompts: dict) -> tuple:
    """Check 6, the lengths: every prompt's tokens and the longest answer fit the context. (failures, tokens)."""
    tokens = {key: len(client.tokenize(text)) for key, text in prompts.items()}
    bad = ["%s, %s: %d tokens" % (key[0], key[1], n) for key, n in tokens.items()
           if n + runtime.N_PREDICT > runtime.CTX_SIZE]
    return bad, tokens
