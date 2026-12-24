"""S8-T2: the test vectors of the draft specification, `docs/vision/spec/`.

Every vector is run through the small reference model beside them; every message
schema is checked by the model's validator and by the repository's own
(`search_platform.schema_check`); random trees are compared with one sort written
here a second time, with exact fractions in place of floating point; and the
rules in the text are checked to have a number, a word of force and a test.

One author wrote the text, the vectors, the model and this file. What passes here
shows that they agree with each other, not that they are right. The one part that
was not his is today's Python reference (`TodayTests`)."""

import copy
import importlib.util
import json
import math
import random
import re
import shutil
import sys
import tempfile
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
SPEC = REPO / "docs" / "vision" / "spec"

from src.search_platform import core  # noqa: E402
from src.search_platform.schema_check import check_schema, validate  # noqa: E402


def _load(name):
    path = SPEC / "reference" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name if name == "model" else f"vision_spec_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# `doors.py` imports `model` by its bare name; it is there only while it loads.
_before = sys.modules.get("model")
m = _load("model")
sys.modules["model"] = m
doors = _load("doors")
if _before is None:
    del sys.modules["model"]
else:
    sys.modules["model"] = _before

FILES = sorted((SPEC / "vectors").glob("*.json"))
VECTORS = [v for f in FILES for v in json.loads(f.read_text(encoding="utf-8"))["vectors"]]


# ------------------------------------------------------- the second reader --

def second_score(plan, document, passage, with_title):
    """The score by exact fractions, each step rounded in whole numbers (doors.py)."""
    near = lambda x: Fraction(doors.nearest(x))
    total = Fraction(0)
    for group in plan["groups"]:
        parts = [doors.exact_contribution(w["weight"], passage["fields"][w["field"]]["counts"][w["term"]],
                                          passage["fields"][w["field"]]["length"], plan["norms"][w["field"]]["average"],
                                          plan["norms"][w["field"]]["b"], plan["k1"])
                 for w in group["words"] if passage["fields"].get(w["field"], {"counts": {}})["counts"].get(w["term"])]
        if parts:
            total = near(total + Fraction(max(parts)))
    if not with_title:
        return float(total)
    title, held = plan["title_part"], document["title"]
    part, covered = Fraction(0), 0
    for group in plan["groups"]:
        parts = [doors.exact_contribution(w["weight"], held["counts"][w["term"]], held["length"], title["average"],
                                          title["b"], plan["k1"]) for w in group["title"] if held["counts"].get(w["term"])]
        if parts:
            part, covered = near(part + Fraction(max(parts))), covered + 1
    share = near(Fraction(covered, title["asked"]))
    return float(near(total + near(Fraction(title["weight"]) * near(part * share))))


def side_of(document):
    """What tells two copies with unlike side values apart (SPEC-DATA-17)."""
    return m.digest(document["side"])[:32] if document.get("side") else ""


def one_sort(plan, partitions, labels=()):
    """The answer of one index holding everything: score all, sort once, walk down.
    Returns [(key, passage, partition, score, also)]."""
    plan = m.full_plan(plan)
    found = []
    for partition in partitions:
        for d in partition["documents"]:
            if any(label not in labels for label in d["labels"]) or not m._passes(d, plan["filters"]):
                continue
            rows = []
            in_title = [any(d.get("title") and d["title"]["counts"].get(w["term"]) for w in g["title"]) for g in plan["groups"]]
            for n, p in enumerate(d["passages"]):
                in_body = [any(p["fields"].get(w["field"], {"counts": {}})["counts"].get(w["term"]) for w in g["words"])
                           for g in plan["groups"]]
                if all(g["need"] != "must" or b or t for g, b, t in zip(plan["groups"], in_body, in_title)):
                    rows.append([second_score(plan, d, p, False), n, any(in_body), p])
            if not rows:
                continue
            hits = [r for r in rows if r[2]] or ([rows[0]] if any(in_title) or not plan["groups"] else [])
            if hits and any(in_title):
                top = max(r[0] for r in hits)
                chosen = next(r for r in hits if r[0] == top)
                chosen[0] = second_score(plan, d, chosen[3], True)
            found += [(d, n, partition["partition"], score) for score, n, _, _ in hits]

    def place(row):
        d, n, name, score = row
        out = []
        for e in plan["order"] + ([] if {"by": "score"} in plan["order"] else [{"by": "score"}]):
            if e["by"] == "score":
                out.append(-Fraction(score))
            elif e["by"] == "score_step":
                out.append(-math.floor(doors.nearest(Fraction(score) / Fraction(e["step"]))) if score else 0)
            else:
                have = {**d["values"], **d.get("side", {})}.get(e["name"])
                out.append((have is None, 0 if have is None else have if e["direction"] == "ascending" else -have))
        return out + [d["key"].encode(), d["hash"], side_of(d), n]

    found.sort(key=lambda row: (place(row), row[2].encode()))
    out, seen, used = [], {}, Counter(dict(map(tuple, plan["after"]["groups"])) if plan["after"] else {})
    start = None
    if plan["after"]:
        at = plan["after"]["place"]
        start = [(-v if e["by"] != "value" else (v is None, 0 if v is None else v if e["direction"] == "ascending" else -v))
                 for e, v in zip(m._entries(plan, "words"), at["order"])] + [at["key"].encode(), at["hash"], at["side"] or "", at["passage"]]
    for row in found:
        d, n, name, score = row
        one = (d["key"], d["hash"], side_of(d), n)
        if one in seen:
            seen[one].append(name)
            continue
        also = seen[one] = []
        if start is not None and place(row) <= start:
            continue
        cap = plan["group_cap"]
        group = None if cap is None else d["key"] if cap["by"] == "document" else d["values"].get(cap["by"])
        if len(out) == plan["k"] or (group is not None and used[group] >= cap["most"]):
            continue
        if group is not None:
            used[group] += 1
        out.append((d["key"], n, name, score, also))
    return out


def flat(joined, channel=0):
    """A joined answer in the shape `one_sort` gives."""
    return [(h["key"], h["passage"], h["partition"], h["score"], h["also_at"]) for h in joined["lists"][channel]["hits"]]


# ------------------------------------------------------------ running a tree --

def run_tree(plan, partitions, tree, labels=(), silent=None):
    """`tree` nests lists of partition names: a name is a leaf's partition, a list is a
    merger over its members. `silent` maps a name to the state its parent counts."""
    by_name = {p["partition"]: p for p in partitions}
    if isinstance(tree, str):
        if silent and tree in silent:
            how = silent[tree]
            return m.missing_part(tree, how["state"], how.get("bound", m.score_bound(plan)), how.get("basis", "plan"))
        return m.search_partition(plan, by_name[tree], labels)
    parts = []
    for child in tree:
        part = run_tree(plan, partitions, child, labels, silent)
        parts.append(part if "coverage" in part else {"coverage": part})
    return m.merge(plan, parts, [sorted(names_of(child)) for child in tree])


def names_of(tree):
    return [tree] if isinstance(tree, str) else [n for child in tree for n in names_of(child)]


def merge_two_caps_inside(plan, partitions, tree):
    """The wrong way, kept to show that it is wrong: both caps at every level."""
    def cut(hits):
        kept, seen = [], set()
        for h in m.first_k({**m.full_plan(plan), "k": 1000}, "words", hits):
            if h["hash"] not in seen:
                seen.add(h["hash"])
                kept.append(h)
        return kept[:plan["k"]]
    if isinstance(tree, str):
        whole = m.search_partition({**plan, "k": 1000, "group_cap": None}, next(p for p in partitions if p["partition"] == tree))
        return cut([{**h, "group": g} for h in whole["lists"][0]["hits"]
                    for d in next(p for p in partitions if p["partition"] == tree)["documents"] if d["key"] == h["key"]
                    for g in [m.group_of(m.full_plan(plan), d)]])
    return cut([h for child in tree for h in merge_two_caps_inside(plan, partitions, child)])


# ------------------------------------------------- one function for each kind --

def refusal_of(call):
    try:
        call()
    except m.Refused as error:
        return error.code
    return None


def run_number(i):
    if "decimal" in i:
        value = json.loads(i["decimal"])
        return {"accepted": m.is_binary32(value), "bits": m.bits(value) if m.is_binary32(value) else None}
    return {"bits": m.bits(m.f32(i["count"]))}


def run_contribution(i):
    return {"bits": m.bits(m.contribution(*(m.from_bits(i["weight"]), i["count"], i["length"], m.from_bits(i["average"]),
                                            m.from_bits(i["b"]), m.from_bits(i["k1"]))))}


def run_score(i):
    return {"bits": m.bits(m.score_from_evidence(i["plan"], i["evidence"]))}


def run_step(i):
    return {"step": math.floor(m.div(m.from_bits(i["score"]), m.from_bits(i["width"])))}


def run_bound(i):
    return {"bits": m.bits(m.score_bound(i["plan"]))}


def run_words(i):
    return {"words": m.words(i["text"])}


def run_canonical(i):
    """The form and hash of a text, or the refusal of a text that no receiver reads."""
    try:
        value = m.read_json(i["json"].encode("utf-8"))
    except m.Refused:
        return {"refused": refusal_of(lambda: m.read_json(i["json"].encode("utf-8")))}
    return {"canonical": m.canonical(value), "sha256": m.digest(value)}


def run_plan_id(i):
    return {"plan_id": m.plan_id(i["plan"])}


def shown(hits):
    return [[h["key"], h["passage"], h["partition"], m.bits(h["score"])] for h in hits]


def run_tree_vector(i):
    joined = run_tree(i["plan"], i["partitions"], i["trees"][0], i.get("labels", ()), i.get("silent"))
    out = []
    for tree in i["trees"]:
        other = run_tree(i["plan"], i["partitions"], tree, i.get("labels", ()), i.get("silent"))
        out.append(other)
        if other != joined:
            return {"trees_agree": False}
    page = m.finish(i["plan"], joined)
    result = {"trees_agree": True, "hits": shown(page["hits"]), "why_not_exact": page["why_not_exact"]}
    if "coverage" in i.get("report", []):
        result["coverage"] = {"known": m.known(joined["coverage"]), **joined["coverage"]}
        result["missing_could_change"] = page["missing_could_change"]
    if "also_at" in i.get("report", []):
        result["also_at"] = [h["also_at"] for h in page["hits"]]
    if "facets" in i.get("report", []):
        result["facets"] = joined["facets"]
    if "two_caps_inside" in i.get("report", []):
        result["two_caps_inside"] = shown(merge_two_caps_inside(i["plan"], i["partitions"], i["trees"][0]))
    return result


def run_pages(i):
    plan, before, pages = i["plan"], None, []
    for n in range(i["pages"]):
        partitions = i["later_partitions"] if n and "later_partitions" in i else i["partitions"]
        joined = run_tree(plan, partitions, i["tree"])
        page = m.finish(plan, joined, before)
        pages.append({"hits": shown(page["hits"]), "why_not_exact": page["why_not_exact"]})
        plan, before = m.next_plan(plan, page, joined), page["remember"]
        if plan is None:
            break
    return {"pages": pages}


def run_askers(i):
    """One plan and one state of the data, asked with several rights."""
    out = []
    for labels in i["askers"]:
        joined = run_tree(i["plan"], i["partitions"], i["tree"], labels)
        out.append({"hits": shown(m.finish(i["plan"], joined)["hits"]), "undisclosed": joined["coverage"]["undisclosed"],
                    "documents_known": joined["coverage"]["documents_known"], "data_digest": joined["coverage"]["data_digest"]})
    return {"answers": out}


def run_fetch(i):
    i = m.read_json(json.dumps(i, ensure_ascii=False).encode("utf-8"))       # as it would arrive: 0.0 is 0
    sent, missing = m.serve_fetch(i["partitions"], i["labels"], i["hits"], i["bytes_at_most"])
    return {"sent": [[s["partition"], s["key"], s["passage"], s["text"]] for s in sent],
            "missing": [[s["partition"], s["key"], s["passage"], s["reason"]] for s in missing]}


def run_cut(i):
    """Part 13, by today's Python reference: the model has no cutter. The expected lines were written by hand."""
    cutter = m.cutter_of(i.get("name", i["key"]), i.get("cut_as"))           # SPEC-PASS-02: from the name, never from a made key
    path = {"md-section-v1": "x.md", "line-window-v1": "x.txt"}[cutter]
    out = [[first, last, len(text)] + [text] * ("text" in i.get("report", []))
           for first, last, text, *_ in core.file_chunks(path, i["text"])]
    return {"passages": out}


def run_cover(i):
    parts = [run_tree(i["plan"], i["partitions"], tree) for tree in i["children"]]
    return {"refused": refusal_of(lambda: m.merge(i["plan"], parts, i["covers"]))}


def run_children(i):
    """What a parent makes of what its children sent: a message, a text that is none, or null for silence."""
    sent = [None if a is None else (a if isinstance(a, str) else json.dumps(a, ensure_ascii=False)).encode("utf-8") for a in i["answers"]]
    joined, states = m.join_children(i["plan"], i["covers"], sent, i["fresh"], i.get("id"))
    page, coverage = m.finish(i["plan"], joined), joined["coverage"]
    result = {"states": states, "hits": shown(page["hits"]), "count": {s: coverage[s] for s in m.STATES if coverage[s]},
              "missing": [[row["partition"], row["state"]] for row in coverage["missing"]], "missing_could_change": page["missing_could_change"]}
    if "why_not_exact" in i.get("report", []):
        result["why_not_exact"] = page["why_not_exact"]
    return result


def run_unlike(i):
    """Lists given by hand, for what an honest leaf never sends."""
    parts = []
    for partition in i["partitions"]:
        part = m.search_partition(i["plan"], partition)
        for change in i["changes"]:
            if change["partition"] == partition["partition"]:
                for hit in part["lists"][0]["hits"]:
                    hit.update(change["hit"])
        parts.append(part)
    joined = m.merge(i["plan"], parts)
    return {"hits": shown(joined["lists"][0]["hits"]), "why_not_exact": joined["lists"][0]["why_not_exact"]}


def run_plan(i):
    return {"refused": refusal_of(lambda: m.check_plan(i["plan"], i.get("can")))}


def message_bytes(i):
    if "text" in i:
        return i["text"].encode("utf-8")
    if "bytes" in i:
        return bytes.fromhex(i["bytes"])
    if "spaces" in i:
        return b" " * i["spaces"] + json.dumps(i["message"]).encode("utf-8")
    return json.dumps(i["message"], ensure_ascii=False).encode("utf-8")


def run_message(i):
    return {"refused": refusal_of(lambda: m.check_message(message_bytes(i), i.get("can"), i.get("now")))}


def run_recompute(i):
    given = m.from_bits(i["claimed"])
    return {"agrees": m.score_from_evidence(i["plan"], i["evidence"]) == given}


def run_fresh(i):
    return {"state": m.freshness(i["fresh"], i["row"])}


def run_erase(i):
    return m.serve_erase(i["keys"], i["kept"], i["current"], i["retained"], i["handles"])


def run_beat(i):
    """One plan over one state of the data, asked with several values of `beat`."""
    out = [m.merge(i["plan"], [m.search_partition(i["plan"], p, beat=beat) for p in i["partitions"]]) for beat in i["beats"]]
    return {"one_digest": len({j["coverage"]["data_digest"] for j in out}) == 1, "hits": [shown(j["lists"][0]["hits"]) for j in out]}


def run_state(i):
    return {"state": m.STATE_OF_REFUSAL[i["code"]]}


KINDS = {"cut": run_cut, "askers": run_askers, "fetch": run_fetch, "state": run_state, "fresh": run_fresh, "number": run_number, "contribution": run_contribution, "score": run_score, "step": run_step,
         "bound": run_bound, "words": run_words, "canonical": run_canonical, "plan_id": run_plan_id,
         "tree": run_tree_vector, "pages": run_pages, "cover": run_cover, "children": run_children, "unlike": run_unlike, "plan": run_plan,
         "message": run_message, "erase": run_erase, "beat": run_beat, "recompute": run_recompute}


# ---------------------------------------------------------------- the tests --

class VectorTests(unittest.TestCase):
    maxDiff = 4000

    def test_every_vector(self):
        self.assertGreater(len(VECTORS), 100)
        for v in VECTORS:
            with self.subTest(v["id"]):
                self.assertEqual(KINDS[v["kind"]](copy.deepcopy(v["input"])), v["expected"], v["about"])

    def test_ids_are_unique_and_the_form_is_closed(self):
        ids = [v["id"] for v in VECTORS]
        self.assertEqual(len(ids), len(set(ids)))
        for v in VECTORS:
            self.assertEqual(set(v), {"id", "kind", "rules", "about", "input", "expected"}, v["id"])

    def test_the_second_reader_agrees_on_every_exact_tree(self):
        n = 0
        for v in VECTORS:
            plan = v["input"].get("plan", {})
            if v["kind"] == "tree" and not (v["input"].get("silent") or plan.get("at_asker") or plan.get("vector")):
                i = v["input"]
                rows = one_sort(i["plan"], i["partitions"], i.get("labels", ()))
                self.assertEqual([[k, p, name, m.bits(s)] for k, p, name, s, _ in rows], v["expected"]["hits"], v["id"])
                n += 1
        self.assertGreater(n, 10)


class SchemaTests(unittest.TestCase):
    def names(self):
        return sorted(p.name[:-len(".schema.json")] for p in (SPEC / "schemas").glob("*.schema.json"))

    def test_every_schema_is_understood_by_both_validators(self):
        self.assertEqual(len(self.names()), 17)
        for name in self.names():
            check_schema(m.schema(name))

    def test_every_message_has_a_good_example_and_both_validators_take_it(self):
        good = {}
        for v in VECTORS:
            if v["kind"] == "message" and "message" in v["input"]:
                message = v["input"]["message"]
                kind = message.get("type") if isinstance(message, dict) else None
                if kind not in self.names() or kind == "collection":
                    continue
                ours = [p for p in m.problems(message, m.schema(kind), m.schema(kind)) if "binary32" not in p]
                self.assertEqual(bool(ours), bool(validate(message, m.schema(kind))), v["id"])
                if v["expected"]["refused"] is None:
                    good[kind] = message
        self.assertEqual(set(good), set(self.names()) - {"collection"})

    def test_a_field_not_known_is_refused_in_every_message_and_allowed_in_extra(self):
        for v in VECTORS:
            if v["kind"] == "message" and v["expected"]["refused"] is None and "message" in v["input"]:
                message = copy.deepcopy(v["input"]["message"])
                message["surprise"] = 1
                raw = json.dumps(message).encode()
                self.assertEqual(refusal_of(lambda: m.check_message(raw, v["input"].get("can"), v["input"].get("now"))), "invalid")
                del message["surprise"]
                message["extra"] = {"surprise": 1}
                raw = json.dumps(message).encode()
                m.check_message(raw, v["input"].get("can"), v["input"].get("now"))

    def test_whatever_arrives_the_answer_is_a_message_or_a_refusal(self):
        """SPEC-MSG-21. Every good message, broken at every place by a value of every kind. Run
        without the net of `check_message`, so that a check that can fail is seen here."""
        strange = [None, True, -1, 0, 1.5, 0.1, 2**60, "", "\n", "x", [], [[]], {}, {"x": [None]}, ["x", 1]]

        def places(value, path=()):
            yield path
            for name, member in value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ():
                yield from places(member, path + (name,))

        question = next(v["input"]["plan"] for v in VECTORS if v["id"] == "V-COVER-001")

        def take(answer):
            """What an asker does next with an answer that is good by itself."""
            m.check_answer_to(answer, question, ["p1", "p2", "p3"], {"kind": "any"})
            m.finish(question, m.merge(question, [m.from_message(answer)], [["p1", "p2", "p3"]]))

        rng, tried, refused, with_plan, seen = random.Random(8), 0, 0, 0, Counter()
        for v in VECTORS:
            if v["kind"] != "message" or v["expected"]["refused"] is not None or "message" not in v["input"]:
                continue
            i, message = v["input"], v["input"]["message"]
            seen[message["type"]] += 1
            if seen[message["type"]] > 2:                  # two of each type say what there is to say
                continue
            for path in list(places(message))[1:]:
                for value in strange:
                    broken = copy.deepcopy(message)
                    inner = broken
                    for step in path[:-1]:
                        inner = inner[step]
                    if value == "x" and rng.random() < 0.5:
                        del inner[path[-1]]
                    else:
                        inner[path[-1]] = value
                    code = refusal_of(lambda: m._checked(json.dumps(broken).encode(), i.get("can"), i.get("now")))
                    tried, refused = tried + 1, refused + (code is not None)
                    if code is None and broken["type"] == "answer":
                        with_plan += refusal_of(lambda: take(broken)) is not None
        self.assertGreater(tried, 5000)
        self.assertGreater(refused, tried // 2)
        self.assertGreater(with_plan, 50)

    def test_a_number_no_parser_takes_is_refused_before_it_is_read(self):
        """SPEC-MSG-05, SPEC-MSG-21. From 3.11 on Python raises an error at 4,300 digits; before, it counts them all."""
        for text in ("7" * 17, "7" * 4301, "-" + "7" * 5000, "7" * 5000 + ".0", "7" * 5000 + "e-4999", "0." + "0" * 400 + "1e402"):
            self.assertIn(refusal_of(lambda: m.read_json(text.encode())), ("invalid", None), text[:20])
        self.assertEqual(refusal_of(lambda: m._digits("7" * 5000)), "invalid")
        self.assertEqual(m._digits("-9007199254740991"), -m.WHOLE_LIMIT)
        self.assertEqual([m.read_json(t.encode()) for t in ("7", "7.0", "70e-1", "-0.0")], [7, 7, 7, 0])
        self.assertTrue(all(isinstance(m.read_json(t.encode()), int) for t in ("7.0", "70e-1", "-0.0", "9007199254740991.0")))
        self.assertEqual(refusal_of(lambda: m.read_json(b"[" * 100000)), "invalid")

    def test_a_protocol_is_digits_of_ascii_on_both_sides_of_the_point(self):
        """S9-T9: V-MSG-120 has foreign digits on both sides, and so would pass a pattern mended on one only."""
        for protocol in ("0.\u0663", "\u0660.3", "00000.3", "0.3\n"):
            data = json.dumps({"type": "cancel", "protocol": protocol, "id": "q1"}).encode()
            self.assertEqual(refusal_of(lambda: m.check_message(data)), "invalid", ascii(protocol))

    def test_a_form_ends_where_the_text_ends(self):
        """`$` in a pattern: Python lets a U+000A stand after it, JavaScript does not."""
        self.assertEqual(refusal_of(lambda: m.check_message(b'{"type":"cancel","protocol":"0.3","id":"q1\\n"}')), "invalid")
        # A protocol's name, alone and in the list, by the model and by the repository's own reader of schemas.
        for of_type, vector in (("hello", "V-MSG-002"), ("refusal", "V-MSG-010")):
            good = next(v["input"]["message"] for v in VECTORS if v["id"] == vector)
            self.assertEqual(good["type"], of_type)
            rules = m.schema(of_type)
            self.assertEqual(validate(good, rules), [])
            for field, bad in (("protocol", "0.3\n"), ("protocols", ["0.3\n"])):
                with self.subTest(of_type=of_type, field=field):
                    message = {**good, field: bad}
                    self.assertNotEqual(m.problems(message, rules, rules), [], "the model")
                    self.assertNotEqual(validate(message, rules), [], "schema_check")

    def test_the_declarations_and_the_hashes_in_the_vectors_are_right(self):
        declared = {json.dumps(c) for v in VECTORS for c in (v["input"].get("can") or {"collections": {}})["collections"].values()}
        self.assertGreater(len(declared), 0)
        for text in declared:
            self.assertEqual(m.problems(json.loads(text), m.schema("collection"), m.schema("collection")), [])
        sent = [d for v in VECTORS if v["kind"] == "message" and isinstance(v["input"].get("message"), dict)
                and v["input"]["message"].get("type") == "changed" for d in v["input"]["message"]["documents"]]
        self.assertGreater(len(sent), 0)
        for d in sent:
            self.assertEqual(d["hash"], m.document_hash(d["fields"], d["values"]))

    def test_the_cutter_of_a_name_is_that_of_todays_reference(self):
        """SPEC-PASS-02: where the key is the path, nothing changed."""
        for name in ("a.md", "a.MD", "x/a.markdown", ".md", "x/.md", "a.md.txt", "md", "a.", "x.md/readme", "a b.Md", "notes", "a..md", "", "a.mar\u212Adown"):
            self.assertEqual(m.cutter_of(name), {core.MD_CHUNKER_ID: "md-section-v1", core.CHUNKER_ID: "line-window-v1"}[core.chunker_for_path(name)], name)

    def test_the_list_of_what_a_schema_lets_through_is_whole(self):
        """vectors/README.md: the plans and messages the schema passes and the rules refuse as `invalid`."""
        found = []
        plan_schema = {**m.schema("search")["$defs"]["plan"], "$defs": m.schema("search")["$defs"]}
        for v in VECTORS:
            if v["kind"] in ("plan", "message") and v["expected"]["refused"] == "invalid":
                value = v["input"].get(v["kind"])
                kind = value.get("type") if v["kind"] == "message" and isinstance(value, dict) else None
                rules = plan_schema if v["kind"] == "plan" else m.schema(kind) if kind in self.names() else None
                if value is not None and rules is not None and "spaces" not in v["input"] and not validate(value, rules):
                    found.append(v["id"])
        text = (SPEC / "vectors" / "README.md").read_text(encoding="utf-8")
        section = text.split("## What a schema alone lets through", 1)[1].split("\n## ", 1)[0]
        listed = []
        for first, last in re.findall(r"(V-[A-Z]+-\d+)(?: to (V-[A-Z]+-\d+))?", section):
            stem, start = first.rsplit("-", 1)
            listed += [f"{stem}-{n:03d}" for n in range(int(start), int((last or first).rsplit("-", 1)[1]) + 1)]
        self.assertEqual(sorted(found), sorted(listed))

    def test_every_refusal_has_a_state(self):
        codes = m.schema("refusal")["properties"]["code"]["enum"]
        self.assertEqual(set(codes), set(m.STATE_OF_REFUSAL))
        self.assertEqual({v["input"]["code"] for v in VECTORS if v["kind"] == "state"}, set(codes))

    def test_the_model_writes_answers_its_own_schema_takes(self):
        for v in VECTORS:
            if v["kind"] == "tree":
                i = v["input"]
                joined = run_tree(i["plan"], i["partitions"], i["trees"][0], i.get("labels", ()), i.get("silent"))
                raw = json.dumps(m.to_message(m.full_plan(i["plan"]), joined, "test:m", "q")).encode()
                m.check_message(raw)


class ArithmeticTests(unittest.TestCase):
    def test_the_model_equals_exact_fractions(self):
        rng = random.Random(3)
        for _ in range(3000):
            i = doors.draw(rng)
            self.assertEqual(m.contribution(*i), doors.exact_contribution(*i))
        for _ in range(3000):
            a, b = m.f32(rng.uniform(0, 90)), m.f32(rng.uniform(0.001, 90))
            A, B = Fraction(a), Fraction(b)
            self.assertEqual([m.add(a, b), m.mul(a, b), m.div(a, b)],
                             [doors.nearest(A + B), doors.nearest(A * B), doors.nearest(A / B)])

    def test_every_other_order_of_operations_differs_somewhere(self):
        found = dict(doors.measure(1000))
        for name in ("a count from 2^53 to 2^64 taken through binary64", "a count from 2^24 to 2^32 taken through binary64",
                     "the coarse step from an exact quotient, not a rounded one"):
            self.assertEqual(found.pop(name), 0)
        for name, n in found.items():
            self.assertGreater(n, 0, name)

    def test_no_step_leaves_the_normal_numbers_at_the_corners_of_the_plan(self):
        """SPEC-SCORE-05: within the ranges of a plan nothing overflows and nothing
        becomes subnormal, so a processor that flushes subnormals gives equal bits."""
        smallest, seen, steps = 2.0**-126, [], []
        real = m.f32
        def watch(x):
            y = real(x)
            seen.append(y)
            return y
        m.f32 = watch
        try:
            for weight in (2.0**-20, 2.0**20):
                for count in (1, m.COUNT_LIMIT):
                    for length in (1, m.COUNT_LIMIT):
                        for average in (2.0**-10, 2.0**32):
                            for b in (0.0, 2.0**-20, 1 - 2.0**-24, 1.0):
                                for k1 in (0.0, 2.0**-20, 16.0):
                                    part = m.contribution(weight, count, length, average, b, k1)
                                    for tw in (2.0**-20, 1024.0):
                                        for share in (m.div(1, 64), 1.0):
                                            total = part
                                            for _ in range(63):
                                                total = m.add(total, part)
                                            for x in (part, total):
                                                steps.append(m.div(m.add(total, m.mul(tw, m.mul(x, share))), 2.0**-10))
        finally:
            m.f32 = real
        self.assertTrue(all(y == 0 or smallest <= y < 2.0**127 for y in seen))
        self.assertLess(max(steps), 2.0**53)               # so a coarse step fits a message's whole number

    def test_vectors_in_binary_form_equal_exact_fractions(self):
        """SPEC-SCORE-16: eight running sums and their join, by exact fractions rounded in
        whole numbers; and another order gives other bits somewhere."""
        near = lambda x: Fraction(doors.nearest(x)) if x >= 0 else -Fraction(doors.nearest(-x))
        rng, other = random.Random(16), 0
        for _ in range(400):
            n = rng.choice((1, 7, 8, 9, 16, 23, 40))
            draw = lambda: m.f32(rng.choice((0.0, rng.uniform(-1, 1), rng.uniform(-1, 1), 2.0**-40, -1024.0)))
            a, b = [draw() for _ in range(n)], [draw() for _ in range(n)]
            parts = [near(Fraction(x) * Fraction(y)) for x, y in zip(a, b)]
            sums, whole = [Fraction(0)] * 8, n // 8 * 8
            for i in range(whole):
                sums[i % 8] = near(sums[i % 8] + parts[i])
            pair = lambda i: near(sums[i] + sums[i + 4])
            total = near(near(pair(0) + pair(2)) + near(pair(1) + pair(3)))
            straight = Fraction(0)
            for part in parts[whole:]:
                total = near(total + part)
            for part in parts:
                straight = near(straight + part)
            self.assertEqual(Fraction(m.nearness(a, b, "binary32")), total)
            other += straight != total
        self.assertGreater(other, 0)

    def test_no_score_is_above_its_bound(self):
        rng = random.Random(8)
        for _ in range(500):
            plan, partitions = invent(rng, 1)
            bound = m.score_bound(plan)
            for part in partitions:
                for d in part["documents"]:
                    for p in d["passages"]:
                        for f in p["fields"].values():           # the hardest case: many, in a short field
                            f["counts"] = {t: rng.choice((n, 1000, m.COUNT_LIMIT)) for t, n in f["counts"].items()}
                            f["length"] = 1
                for h in m.search_partition(plan, part)["lists"][0]["hits"]:
                    self.assertLessEqual(h["score"], bound)


WORDS = ("amber", "birch", "cedar", "delta", "ember", "fern")


def invent(rng, partitions=None, unlike_side_values=False):
    """An invented plan and invented documents, made so that ties, doubles and full
    groups are common."""
    average, b = m.f32(rng.choice((4.0, 6.5, 9.0))), rng.choice((0.0, 0.5, 0.75))
    groups = []
    for need in rng.sample(("should", "should", "should", "must"), rng.randint(1, 3)):
        terms = rng.sample(WORDS, rng.randint(1, 2))
        groups.append({"need": need, "words": [{"field": "body", "term": t, "weight": m.f32(rng.choice((0.7, 1.3, 2.0, 2.9)))} for t in terms],
                       "title": [{"term": t, "weight": m.f32(rng.choice((1.1, 2.3)))} for t in terms]})
    order = rng.choice(([{"by": "score"}], [{"by": "score_step", "step": 0.5}, {"by": "value", "name": "rank"}],
                        [{"by": "value", "name": "rank", "direction": "descending"}]))
    plan = {"scoring": "bm25-w1", "collection": "test", "fields_version": 1, "analyzer": "analyzer-v2", "cutter": "one",
            "k": rng.choice((1, 3, 5, 8)), "norms": {"body": {"average": average, "b": b}}, "groups": groups,
            "title_part": {"field": "name", "weight": 2.5, "average": 2.0, "b": 0.75, "asked": len(groups) + rng.randint(0, 1)},
            "order": order, "group_cap": rng.choice((None, {"by": "kind", "most": 1}, {"by": "kind", "most": 2}, {"by": "document", "most": 1})),
            "facets": [{"value": "kind", "most": 20, "counted": "documents", "adds_up": False}],
            "filters": rng.choice(([], [{"value": "rank", "op": "at_most", "to": 3}]))}
    names = [f"p{n:02d}" for n in range(partitions or rng.randint(1, 9))]
    out = {name: [] for name in names}
    for n in range(rng.randint(3, 30)):
        passages = []
        for _ in range(rng.randint(1, 3)):
            counts = {t: rng.randint(1, 3) for t in rng.sample(WORDS, rng.randint(0, 3))}
            passages.append({"fields": {"body": {"length": rng.choice((4, 6, 9)) + sum(counts.values()), "counts": counts}}, "lines": None})
        title = {t: 1 for t in rng.sample(WORDS, rng.randint(0, 2))}
        values = {"kind": rng.choice("abcd"), "rank": rng.randint(1, 4)}
        if rng.random() < 0.2:
            del values["kind"]
        d = {"key": f"d{n:03d}", "hash": f"{rng.randint(0, 9):032x}", "labels": rng.choice(([], [], [], ["staff"])),
             "values": values, "title": {"length": len(title) + 1, "counts": title}, "passages": passages}
        for name in rng.sample(names, min(len(names), rng.choice((1, 1, 1, 2, 3)))):
            copy_ = copy.deepcopy(d)
            if unlike_side_values:
                del copy_["values"]["rank"]
                copy_["side"] = {"rank": rng.randint(1, 4)}
            out[name].append(copy_)
    return plan, [{"partition": name, "owner": "test:o", "served_by": "test:s", "term": 1, "sequence": n + 1,
                   "age_seconds": n % 4, "documents": out[name]} for n, name in enumerate(names)]


def grow(rng, names):
    """A random tree over the names, in a random order."""
    nodes = list(names)
    rng.shuffle(nodes)
    while len(nodes) > 1:
        n = rng.randint(1, min(4, len(nodes)))
        nodes, taken = nodes[n:], nodes[:n]
        nodes.append(taken)
        rng.shuffle(nodes)
    return nodes[0] if isinstance(nodes[0], list) else [nodes[0]]


class TreeTests(unittest.TestCase):
    def test_any_tree_equals_one_sort(self):
        rng = random.Random(20261223)
        for n in range(120):
            plan, partitions = invent(rng)
            names = [p["partition"] for p in partitions]
            labels = rng.choice(((), ("staff",)))
            a, b = (run_tree(plan, partitions, grow(rng, names), labels) for _ in range(2))
            self.assertEqual(a, b, n)
            truth = one_sort(plan, partitions, labels)
            self.assertEqual([r[:4] for r in flat(a)], [r[:4] for r in truth], n)
            self.assertEqual([sorted(r[4])[:m.ALSO_AT_LIMIT] for r in truth], [r[4] for r in flat(a)], n)

    def test_an_honest_answer_passes_every_check(self):
        """SPEC-ANSWER-19, SPEC-ANSWER-20, SPEC-MERGE-18: over random trees, at every level and on
        two pages, no answer of an honest child is taken for a false one, and joining the
        messages gives what joining the parts gives."""
        def ask(plan, by_name, tree, silent):
            if isinstance(tree, str):
                joined = m.search_partition(plan, by_name[tree])
            else:
                covers = [sorted(names_of(child)) for child in tree]
                sent = [None if isinstance(child, str) and child in silent else ask(plan, by_name, child, silent) for child in tree]
                joined, states = m.join_children(plan, covers, sent, {"kind": "max_age", "seconds": 3})
                self.assertEqual(states, ["late" if raw is None else None for raw in sent])
            message = m.to_message(m.full_plan(plan), joined, "test:m", "q")
            m.check_answer_to(message, plan, sorted(names_of(tree)), {"kind": "any"})
            return json.dumps(message).encode()

        rng, pages = random.Random(81), 0
        for n in range(150):
            plan, partitions = invent(rng)
            by_name = {p["partition"]: p for p in partitions}
            tree, silent = grow(rng, by_name), set(rng.sample(sorted(by_name), 1)) if n % 3 == 0 else set()
            told = json.loads(ask(plan, by_name, tree, silent))
            joined = run_tree(plan, partitions, tree, silent={name: {"state": "late"} for name in silent})
            self.assertEqual(told, json.loads(json.dumps(m.to_message(m.full_plan(plan), joined, "test:m", "q"))))
            page = m.finish(plan, joined)
            if page["hits"]:
                pages += 1
                ask(m.next_plan(plan, page, joined), by_name, tree, set())
        self.assertGreater(pages, 50)

    def test_what_a_parent_cannot_see(self):
        """The limit named under SPEC-MERGE-08, kept as a test so that nobody forgets it: a child says
        that it skipped a part it never looked at, though the part holds a hit."""
        v = next(v for v in VECTORS if v["id"] == "V-COVER-001")
        plan, partitions = v["input"]["plan"], v["input"]["partitions"]
        lied = run_tree(plan, partitions, ["p1", "p2", "p3"], silent={"p3": {"state": "skipped"}})
        raw = json.dumps(m.to_message(m.full_plan(plan), lied, "test:m", "q")).encode()
        joined, states = m.join_children(plan, [["p1", "p2", "p3"]], [raw], {"kind": "any"})
        self.assertEqual(states, [None])
        self.assertEqual(m.finish(plan, joined)["missing_could_change"], "no")
        self.assertNotEqual(shown(joined["lists"][0]["hits"]), v["expected"]["hits"])

    def test_copies_with_unlike_side_values_give_one_answer_for_every_shape(self):
        """SPEC-MERGE-03, SPEC-DATA-17: two ages of a price in two partitions are two results."""
        rng, both_shown = random.Random(20261224), 0
        for n in range(150):
            plan, partitions = invent(rng, unlike_side_values=True)
            names = [p["partition"] for p in partitions]
            a, b = (run_tree(plan, partitions, grow(rng, names)) for _ in range(2))
            self.assertEqual(a, b, n)
            self.assertEqual([r[:4] for r in flat(a)], [r[:4] for r in one_sort(plan, partitions)], n)
            self.assertEqual(a["lists"][0]["why_not_exact"], [])
            hits = a["lists"][0]["hits"]
            both_shown += len({m.identity(h) for h in hits}) > len({(h["key"], h["hash"], h["passage"]) for h in hits})
        self.assertGreater(both_shown, 10)

    def test_a_list_of_groups_too_long_for_a_cursor_ends(self):
        """SPEC-MERGE-17."""
        plan, partitions = invent(random.Random(1), 1)
        plan = {**plan, "k": 1, "order": [{"by": "score"}], "group_cap": {"by": "document", "most": 1}, "groups": [], "filters": []}
        joined = run_tree(plan, partitions, ["p00"])
        page = m.finish(plan, joined)
        second = m.next_plan(plan, page, joined)
        rows = [[f"g{n:04d}", 1] for n in range(m.CURSOR_GROUPS)]
        second["after"]["groups"] = rows[1:]
        m.check_plan(m.next_plan(second, page, joined))
        second["after"]["groups"] = rows
        self.assertEqual(refusal_of(lambda: m.next_plan(second, page, joined)), "too_expensive")

    def test_a_cursor_too_long_for_a_message_ends(self):
        """SPEC-MERGE-17: 1,000 groups with the longest names in a script of three bytes a sign. The
        cursor that just fits goes into a message, also with every sign written as an escape."""
        plan, partitions = invent(random.Random(1), 1)
        plan = {**plan, "k": 1, "order": [{"by": "score"}], "group_cap": {"by": "document", "most": 1}, "groups": [], "filters": []}
        joined = run_tree(plan, partitions, ["p00"])
        page = m.finish(plan, joined)
        second = m.next_plan(plan, page, joined)
        long = [[f"{n:04d}" + "\u0b85" * 340, 1] for n in range(999)]
        self.assertGreater(len(json.dumps({**second["after"], "groups": long}, ensure_ascii=False).encode()), 1_000_000)
        with self.assertRaises(m.Refused) as refused:
            m.next_plan({**second, "after": {**second["after"], "groups": long}}, page, joined)
        self.assertEqual((refused.exception.code, "bytes" in refused.exception.reason), ("too_expensive", True))
        self.assertEqual(refusal_of(lambda: m.check_plan({**second, "after": {**second["after"], "groups": long}})), "invalid")
        rows, last = [], 0
        for n in range(999):
            rows.append([f"{n:04d}" + "\u0b85" * 340, 1])
            if m.cursor_bytes({**second["after"], "groups": rows}) > m.CURSOR_BYTES:
                break
            last = len(rows)
        fits = {**second, "after": {**second["after"], "groups": rows[:last]}}
        m.check_plan(fits)
        self.assertEqual(refusal_of(lambda: m.check_plan({**second, "after": {**second["after"], "groups": rows[:last + 1]}})), "invalid")
        self.assertGreater(last, 200)
        self.assertLess(len(json.dumps(fits).encode()), 3 * m.CURSOR_BYTES + 10_000)      # ASCII only: every sign an escape

    def test_half_of_k_is_wrong_somewhere(self):
        rng, wrong = random.Random(4), 0
        for _ in range(100):
            plan, partitions = invent(rng, 6)
            plan["k"] = 6
            parts = [m.search_partition({**plan, "k": 3}, p) for p in partitions]
            wrong += [r[:4] for r in flat(m.merge(plan, parts))] != [r[:4] for r in one_sort(plan, partitions)]
        self.assertGreater(wrong, 0)

    def test_pages_equal_one_long_list(self):
        """Pages one to three, each through another tree, equal the first 3k of one index."""
        rng, compared = random.Random(77), 0
        for _ in range(60):
            plan, partitions = invent(rng, 5)
            names = [p["partition"] for p in partitions]
            pages, now, before = [], plan, None
            for _ in range(3):
                joined = run_tree(now, partitions, grow(rng, names))
                page = m.finish(now, joined, before)
                self.assertEqual([w for w in page["why_not_exact"] if w != "cap_ran_out"], [])
                pages += [(h["key"], h["passage"], h["score"]) for h in page["hits"]]
                if not page["hits"]:
                    break
                now, before = m.next_plan(now, page, joined), page["remember"]
            truth = [(k, p, s) for k, p, _, s, _ in one_sort({**plan, "k": 3 * plan["k"]}, partitions)]
            self.assertEqual(pages, truth)
            compared += len(pages) > plan["k"]
        self.assertGreater(compared, 20)

    def test_what_a_cursor_must_hold(self):
        """Without the groups, or with the partition in the place, page two is wrong somewhere."""
        rng, no_groups, with_partition = random.Random(78), 0, 0
        for _ in range(200):
            plan, partitions = invent(rng, 5)
            tree = [p["partition"] for p in partitions]
            joined = run_tree(plan, partitions, tree)
            page = m.finish(plan, joined)
            if not page["hits"]:
                continue
            second = m.next_plan(plan, page, joined)
            right = flat(run_tree(second, partitions, tree))
            bare = copy.deepcopy(second)
            bare["after"]["groups"] = []
            no_groups += flat(run_tree(bare, partitions, tree)) != right
            # A place that also names the partition: a copy of the last hit in a later partition follows it.
            with_partition += bool(page["hits"][-1]["also_at"])
        self.assertGreater(no_groups, 0)
        self.assertGreater(with_partition, 0)

    def test_the_second_cap_at_the_asker_is_exact_or_says_so(self):
        rng, inside_wrong, short = random.Random(12), 0, 0
        for _ in range(100):
            plan, partitions = invent(rng, 6)
            plan.update(k=6, group_cap={"by": "kind", "most": 1} if rng.random() < 0.5 else {"by": "kind", "most": 2},
                        at_asker={"show": 3, "cap": {"by": "hash", "most": 1}})
            tree = grow(rng, [p["partition"] for p in partitions])
            page = m.finish(plan, run_tree(plan, partitions, tree))
            hash_of = {d["key"]: d["hash"] for p in partitions for d in p["documents"]}
            truth, seen = [], set()
            for key, passage, _, score, _ in one_sort({**plan, "k": 1000}, partitions):
                if hash_of[key] not in seen:
                    seen.add(hash_of[key])
                    truth.append((key, passage, score))
            got = [(h["key"], h["passage"], h["score"]) for h in page["hits"]]
            if page["why_not_exact"]:
                short += 1
                self.assertEqual(got, truth[:len(got)])
            else:
                self.assertEqual(got, truth[:3])
            inside = merge_two_caps_inside({**plan, "k": 3, "at_asker": None}, partitions, tree)
            inside_wrong += [(h["key"], h["passage"], h["score"]) for h in inside] != truth[:3]
        self.assertGreater(inside_wrong, 0)

    def test_the_score_to_beat_changes_nothing(self):
        rng = random.Random(31)
        for _ in range(80):
            plan, partitions = invent(rng, 4)
            first = m.search_partition(plan, partitions[0])
            hits = first["lists"][0]["hits"]
            if len(hits) < plan["k"]:
                continue
            beat = hits[-1]["score"]
            rest = [m.search_partition(plan, p, beat=beat) for p in partitions[1:]]
            whole = [m.search_partition(plan, p) for p in partitions[1:]]
            keep = lambda parts: [r[:4] for r in flat(m.merge(plan, parts))]
            self.assertEqual(keep([first] + rest), keep([first] + whole))

    def test_the_promise_of_equal_lists_needs_the_same_beat(self):
        """SPEC-ANSWER-13: one plan, one state, one right, nothing `partial`; two values of `beat`."""
        rng, unlike = random.Random(47), 0
        for _ in range(80):
            plan, partitions = invent(rng, 3)
            free = [m.search_partition(plan, p) for p in partitions]
            hits = m.merge(plan, free)["lists"][0]["hits"]
            if not hits:
                continue
            beat = hits[0]["score"]
            twice = [[m.search_partition(plan, p, beat=beat) for p in partitions] for _ in range(2)]
            self.assertEqual(m.merge(plan, twice[0]), m.merge(plan, twice[1]))
            whole, cut = m.merge(plan, free), m.merge(plan, twice[0])
            self.assertEqual(whole["coverage"]["data_digest"], cut["coverage"]["data_digest"])
            self.assertEqual(0, cut["coverage"]["partial"])
            unlike += flat(whole) != flat(cut)
        self.assertGreater(unlike, 0, "then `beat` need not stand in the promise")

    def test_hidden_documents_change_not_one_byte(self):
        rng = random.Random(55)
        for _ in range(80):
            plan, partitions = invent(rng, 4)
            tree = grow(rng, [p["partition"] for p in partitions])
            without = [{**p, "documents": [d for d in p["documents"] if not d["labels"]]} for p in partitions]
            told = [json.dumps(m.to_message(m.full_plan(plan), run_tree(plan, ps, tree), "test:m", "q")) for ps in (partitions, without)]
            self.assertEqual(*told)

    def test_the_flag_no_is_never_wrong(self):
        """Leave parts out. When the answer says their absence could not have changed it,
        the full answer must be the same."""
        rng, said_no = random.Random(91), 0
        for _ in range(250):
            plan, partitions = invent(rng, 4)
            plan["order"] = rng.choice(([{"by": "score"}], [{"by": "score_step", "step": 0.5}, {"by": "value", "name": "rank"}]))
            plan["k"] = 2
            out = partitions[-1]["partition"]
            top = max([h["score"] for h in m.search_partition({**plan, "k": 1000, "group_cap": None}, partitions[-1])["lists"][0]["hits"]] or [0.0])
            tree = [p["partition"] for p in partitions]
            joined = run_tree(plan, partitions, tree, silent={out: {"state": "late", "bound": top, "basis": "card"}})
            page = m.finish(plan, joined)
            self.assertNotEqual(page["missing_could_change"], "no")            # a part is missing, so never without a card
            if page["missing_could_change"] == "no_as_of_cards":
                said_no += 1
                self.assertEqual([r[:2] + (r[3],) for r in flat(joined)],
                                 [r[:2] + (r[3],) for r in flat(run_tree(plan, partitions, tree))])
        self.assertGreater(said_no, 10)

    def test_a_facet_without_its_own_filter_and_with_ranges(self):
        """SPEC-PLAN-23 and SPEC-PLAN-24 against a plain count over a search without the
        filter on that value."""
        rng = random.Random(67)
        for _ in range(150):
            plan, partitions = invent(rng, 1)
            plan["filters"] = [{"value": "rank", "op": rng.choice(("in", "not_in")), "to": rng.sample([1, 2, 3, 4], 2)},
                               {"value": "kind", "op": "not_in", "to": [rng.choice("abcd")]}]
            ranges = [[None, 2], [2, 4], [3, None]]
            plan["facets"] = [{"value": "rank", "most": 9, "counted": "documents", "adds_up": True, "own_filter": own, "ranges": how}
                              for own in ("counts", "left_out") for how in (None, ranges)]
            facets = m.search_partition(plan, partitions[0])["facets"]
            for facet, answer in zip(plan["facets"], facets):
                asked = [f for f in plan["filters"] if facet["own_filter"] == "counts" or f["value"] != "rank"]
                keys = {r[0] for r in one_sort({**plan, "k": 1000, "group_cap": None, "filters": asked}, partitions)}
                ranks = [d["values"]["rank"] for d in partitions[0]["documents"] if d["key"] in keys]
                if facet["ranges"] is None:
                    truth = {str(r): ranks.count(r) for r in set(ranks)}
                else:
                    truth = {0: sum(r < 2 for r in ranks), 1: sum(2 <= r < 4 for r in ranks), 2: sum(r >= 3 for r in ranks)}
                self.assertEqual({name: low for name, low, _ in answer["counts"]}, truth)
                self.assertTrue(all(low == high for _, low, high in answer["counts"]))

    def test_counts_hold_the_truth_between_least_and_most(self):
        rng = random.Random(66)
        for _ in range(200):
            plan, partitions = invent(rng, 5)
            plan["facets"][0]["most"] = rng.choice((1, 2, 3, 20))
            facet = run_tree(plan, partitions, grow(rng, [p["partition"] for p in partitions]))["facets"][0]
            truth = {}
            for p in partitions:
                for h in m.search_partition({**plan, "k": 1000, "group_cap": None}, p)["lists"][0]["hits"]:
                    kind = next(d for d in p["documents"] if d["key"] == h["key"])["values"].get("kind")
                    if kind is not None:
                        truth.setdefault(kind, set()).add(h["key"])
            listed = {row[0]: row[1:] for row in facet["counts"]}
            for kind, keys in truth.items():
                low, high = listed.get(kind, [0, facet["others_at_most"]])
                self.assertTrue(low <= len(keys) <= high, (kind, len(keys), low, high))


class TodayTests(unittest.TestCase):
    """Today's Python reference (`search_platform.core`) against a plan that carries its
    weights: the same order on J2's questions, but for scores that are all but equal."""

    @classmethod
    def setUpClass(cls):
        pack = REPO / "fixtures" / "j2"
        judgments = json.loads((pack / "judgments.json").read_text(encoding="utf-8"))
        cls.roots = tuple(judgments["roots"])
        cls.questions = [q["query"] for q in judgments["queries"] if q["mode"] == "knowledge"]
        with tempfile.TemporaryDirectory() as scratch:
            union = Path(scratch) / "union"
            for root in cls.roots:
                shutil.copytree(pack / root, union / root)
            cls.index = core.build_index(union, filename_index=True)
        cls.documents = {}
        for chunk in sorted(cls.index["chunks"], key=core._first_chunk_key):
            d = cls.documents.setdefault(chunk["path"], {
                "key": chunk["path"], "hash": "0" * 32, "labels": [], "values": {}, "passages": [], "ids": []})
            d["passages"].append({"fields": {"body": {"length": chunk["length"], "counts": dict(chunk["terms"])}}, "lines": None})
            d["ids"].append(chunk["id"])
        for path, tokens in core._title_fields(cls.index["chunks"], cls.roots).items():
            cls.documents[path]["title"] = {"length": len(tokens), "counts": dict(Counter(tokens))}
        chunks = cls.index["chunks"]
        cls.body_df = Counter(t for c in chunks for t in c["terms"])
        cls.title_df = Counter(t for d in cls.documents.values() for t in d["title"]["counts"])
        cls.average = sum(c["length"] for c in chunks) / len(chunks)
        cls.title_average = sum(d["title"]["length"] for d in cls.documents.values()) / len(cls.documents)

    def plan(self, question, k):
        """The planner of SPEC-SCORE-14, over today's groups."""
        terms = sorted(set(core.tokenize(question)))
        groups = core._query_groups(self.index["chunks"], self.index["chunks"], terms, self.roots, fold="FAST")
        idf = lambda df, count: math.log(1.0 + (count - df + 0.5) / (df + 0.5))
        out = []
        for term in terms:
            members = groups.get(term, ((term, 1.0),))
            side = {}
            for name, df_of, count, extra in (("words", self.body_df, len(self.index["chunks"]), {"field": "body"}),
                                              ("title", self.title_df, len(self.documents), {})):
                df = max(df_of.get(word, 0) for word, _ in members)
                side[name] = [{**extra, "term": word, "weight": m.f32(share * idf(df, count))} for word, share in members if df_of.get(word)]
            if side["words"] or side["title"]:
                out.append(side)
        return {"scoring": "bm25-w1", "collection": "j2", "fields_version": 1, "analyzer": "analyzer-v2", "cutter": "md-section-v1", "k": k,
                "norms": {"body": {"average": m.f32(self.average), "b": 0.75}}, "groups": out,
                "title_part": {"field": "name", "weight": 2.5, "average": m.f32(self.title_average), "b": 0.75, "asked": max(len(terms), 1)}}

    def test_a_plan_of_weights_with_the_title_part_keeps_todays_order(self):
        asked, compared, swapped = 0, 0, 0
        whole = {"partition": "all", "owner": "test:o", "served_by": "test:o", "term": 1, "sequence": 1, "age_seconds": 0,
                 "documents": list(self.documents.values())}
        cut = [{**whole, "partition": f"part-{n}", "documents": whole["documents"][n::7]} for n in range(7)]
        for question in self.questions:
            today = core.search(self.index, question, top_k=40, candidate_k=100, retrieval_mode="lexical", title_root_ids=self.roots)
            if not today:
                continue
            asked += 1
            score_of = {t["chunk_id"]: t["ranking"]["lexical"]["score"] for t in today}
            plan = self.plan(question, 10)
            m.check_plan(plan)
            ours = m.search_partition(plan, whole)["lists"][0]["hits"]
            self.assertEqual([(h["key"], h["passage"], h["score"]) for h in ours],
                             [r[:2] + (r[3],) for r in flat(m.merge(plan, [m.search_partition(plan, p) for p in cut]))])
            self.assertEqual(len(ours), min(10, len(today)), question)
            for h, t in zip(ours, today):
                mine, theirs = self.documents[h["key"]]["ids"][h["passage"]], t["chunk_id"]
                self.assertAlmostEqual(h["score"] / score_of[theirs], 1.0, delta=1e-6)
                compared += 1
                if mine != theirs:                         # only where today's own two scores are equal
                    swapped += 1
                    self.assertEqual(score_of[mine], score_of[theirs], question)
        # 23 Dec 2026: 280 questions with an answer, 1,362 places, 49 of them held by the other
        # of two passages with equal scores (conformance-of-today.md). Not fixed here: J2 may grow.
        self.assertGreater(asked, 200)
        self.assertGreater(compared, 1000)

    def test_a_plan_keeps_todays_order_for_both_and_for_filename(self):
        """`both`: the plan of `content` and one hit a document. `filename`: words in a field
        that stands once a document. The same files, scores and passages, but for passages of
        one file whose scores are equal (part 4, section 6)."""
        names = {r["path"]: r for r in self.index["filename_index"]["records"]}
        documents = [{**d, "passages": [{**p, "fields": {**p["fields"], **({"filename": {
            "length": names[path]["length"], "counts": dict(names[path]["terms"])}} if n == 0 else {})}} for n, p in enumerate(d["passages"])]}
            for path, d in self.documents.items()]
        whole = {"partition": "all", "owner": "test:o", "served_by": "test:o", "term": 1, "sequence": 1, "age_seconds": 0, "documents": documents}
        name_df = Counter(t for r in names.values() for t in r["terms"])
        name_average = m.f32(sum(r["length"] for r in names.values()) / len(names))
        seen = Counter()
        for question in self.questions:
            words = [t for t in dict.fromkeys(core.tokenize(question)) if name_df[t]]
            base = self.plan(question, 10)
            plans = {"both": {**base, "group_cap": {"by": "document", "most": 1}},
                     "filename": {**{k: base[k] for k in ("scoring", "collection", "fields_version", "analyzer", "cutter", "k")},
                                  "norms": {"filename": {"average": name_average, "b": 0.75}},
                                  "groups": [{"words": [{"field": "filename", "term": t, "weight": m.f32(
                                      math.log(1.0 + (len(names) - name_df[t] + 0.5) / (name_df[t] + 0.5)))}]} for t in words]}}
            for field, plan in plans.items():
                today = core.search(self.index, question, top_k=10, candidate_k=100, retrieval_mode="lexical",
                                    title_root_ids=self.roots, search_field=field)
                if not plan["groups"]:                     # no word of the question is held: an empty plan is a shelf
                    self.assertEqual(today, [])
                    continue
                m.check_plan(plan)
                ours = m.search_partition(plan, whole)["lists"][0]["hits"]
                self.assertEqual([h["key"] for h in ours], [t["citation"]["path"] for t in today], (field, question))
                for h, t in zip(ours, today):
                    self.assertAlmostEqual(h["score"] / t["score"], 1.0, delta=1e-6)
                    seen[field, "places"] += 1
                    seen[field, "other passage"] += self.documents[h["key"]]["ids"][h["passage"]] != t["chunk_id"]
        self.assertGreater(seen["both", "places"], 1000)
        self.assertGreater(seen["filename", "places"], 100)
        self.assertEqual(seen["filename", "other passage"], 0)
        type(self).seen = seen


class TextTests(unittest.TestCase):
    """The rules: SPEC-<PART>-<nn>, one sentence with a word of force, a reason, a test."""

    RULE = re.compile(r"^\*\*(SPEC-[A-Z]+-\d\d)\.\*\* (.+?)(?=^\*\*SPEC-|^## |\Z)", re.M | re.S)

    @classmethod
    def setUpClass(cls):
        cls.rules, cls.doubled = {}, []
        for path in sorted(SPEC.glob("[0-9][0-9]-*.md")):
            for name, body in cls.RULE.findall(path.read_text(encoding="utf-8")):
                if name in cls.rules:
                    cls.doubled.append(name)
                cls.rules[name] = body

    def test_every_rule_has_a_force_a_reason_and_a_test(self):
        self.assertGreater(len(self.rules), 100)
        self.assertEqual(self.doubled, [])
        for name, body in self.rules.items():
            self.assertRegex(body.split("*Why:*")[0], r"\b(MUST|SHOULD|MAY)\b", name)
            self.assertIn("*Why:*", body, name)
            self.assertIn("*Test:*", body, name)

    def test_rules_and_vectors_name_each_other(self):
        """What a rule lists under Test is exactly the vectors that name the rule."""
        by_rule = {}
        for v in VECTORS:
            for rule in v["rules"]:
                self.assertIn(rule, self.rules, v["id"])
                by_rule.setdefault(rule, set()).add(v["id"])
        for name, body in self.rules.items():
            test = body.split("*Test:*")[1].split("\n\n")[0]
            named = set()
            for first, last in re.findall(r"(V-[A-Z]+-\d{3})(?: to (V-[A-Z]+-\d{3}))?", test):
                kind, low = first.rsplit("-", 1)
                named |= {f"{kind}-{n:03d}" for n in range(int(low), int((last or first).rsplit("-", 1)[1]) + 1)}
            self.assertEqual(named, by_rule.get(name, set()), name)
            if not named and "not testable by vector" not in test and "`test_" not in test:
                self.fail(f"{name}: no vector, no test and no word that there is none")

    def test_a_rule_is_one_sentence(self):
        for name, body in self.rules.items():
            sentence = re.sub(r"```.*?```", "", body.split("*Why:*")[0], flags=re.S).strip()
            self.assertNotRegex(sentence, r"[.!?]\s+[A-Z`]", name)

    def test_every_rule_named_in_the_folder_exists(self):
        for path in list(SPEC.rglob("*.md")) + list(SPEC.rglob("*.py")):
            for name in re.findall(r"SPEC-[A-Z]+-\d\d", path.read_text(encoding="utf-8")):
                self.assertIn(name, self.rules, path.name)

    def test_every_test_named_in_the_text_exists(self):
        source = Path(__file__).read_text(encoding="utf-8")
        for path in SPEC.glob("*.md"):
            for name in re.findall(r"`(test_[a-z_]+)`", path.read_text(encoding="utf-8")):
                self.assertIn(f"def {name}(", source, path.name)


if __name__ == "__main__":
    unittest.main()
