"""A small reference model of the draft specification (docs/vision/spec/).

It is the first reader of the test vectors, written to be read and not to be
fast. Python 3.9 or later, standard library only. It is not the engine and no
product code uses it. It proves that the text, the vectors and this file agree
with each other. It does not prove that any of them is right: one author wrote
all three.

The parts, in order: numbers, JSON, schemas, words, the check of a plan and of
a message, scoring, the order, the first k, a leaf, a merger, counts, coverage,
pages, the asker. The names SPEC-... are the rules of ../*.md.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import struct
import unicodedata
from collections import Counter
from pathlib import Path

PROTOCOL = "0.3"
SCORING = "bm25-w1"
WHOLE_LIMIT = 2**53 - 1          # SPEC-MSG-05: the largest whole number a message holds
COUNT_LIMIT = 2**32 - 1          # SPEC-SCORE-04: the largest count or length
MESSAGE_BYTES = 1 << 20          # SPEC-MSG-03: the largest message
NESTING = 32
ALSO_AT_LIMIT = 8                # SPEC-ANSWER-08
MISSING_LIMIT = 32               # SPEC-ANSWER-14
CURSOR_GROUPS = 1000             # SPEC-MERGE-17
CURSOR_BYTES = 1 << 18           # SPEC-MERGE-17: of its canonical form
WHOLE_DIGITS = 16                # no whole number of 2^53 - 1 or less has more
SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"


# SPEC-MSG-13: how a parent counts the partitions of a child that refused.
STATE_OF_REFUSAL = {"busy": "refused", "no_retry_busy": "refused", "not_allowed": "refused", "too_expensive": "refused",
                    "no_depth": "refused", "unknown_partition": "refused", "invalid": "refused",
                    "cannot_run_plan": "mismatch", "cannot_speak": "mismatch", "too_old": "too_old", "no_time": "late"}


class Refused(Exception):
    """A refusal: one of the codes of SPEC-MSG-12, and a reason for people."""

    def __init__(self, code: str, reason: str):
        super().__init__(f"{code}: {reason}")
        self.code, self.reason = code, reason


# ------------------------------------------------------------------ numbers --
# Python computes in binary64. For + - * / a binary64 result rounded once more
# to binary32 is the correctly rounded binary32 result, because 53 bits are more
# than twice 24 bits plus two. `tests/test_vision_spec_vectors.py` checks it
# against exact fractions.

def f32(x: float) -> float:
    """The nearest binary32 number, ties to even, held in a Python float."""
    return struct.unpack("<f", struct.pack("<f", x))[0]


def bits(x: float) -> str:
    """The eight hexadecimal digits of a binary32 number."""
    return struct.pack(">f", x).hex()


def from_bits(text: str) -> float:
    return struct.unpack(">f", bytes.fromhex(text))[0]


def add(a: float, b: float) -> float: return f32(a + b)
def sub(a: float, b: float) -> float: return f32(a - b)
def mul(a: float, b: float) -> float: return f32(a * b)
def div(a: float, b: float) -> float: return f32(a / b)


def is_binary32(x: float) -> bool:
    try:
        return math.isfinite(x) and f32(x) == x
    except OverflowError:
        return False


# --------------------------------------------------------------------- JSON --

def _object(pairs: list) -> dict:
    names = [name for name, _ in pairs]
    if len(set(names)) != len(names):
        raise Refused("invalid", "a field name stands twice in one object")
    return dict(pairs)


def _constant(name: str) -> None:
    raise Refused("invalid", f"{name} is not a number of JSON")


def _digits(text: str) -> int:
    """A number written without a point or an exponent. One with too many digits is
    refused before it is read: some versions of Python raise an error at 4,300 digits."""
    if len(text.lstrip("-")) > WHOLE_DIGITS:
        raise Refused("invalid", "a whole number beyond 2^53 - 1")
    return int(text)


def read_json(data: bytes) -> object:
    """SPEC-MSG-02 to SPEC-MSG-05: strict JSON, or a refusal. A number whose value is
    whole comes back as a whole number, however it was written: 7, 7.0 and 70e-1."""
    if len(data) > MESSAGE_BYTES:
        raise Refused("invalid", "the message is too large")
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_object, parse_constant=_constant, parse_int=_digits)
    except (ValueError, RecursionError) as error:          # both the errors of UTF-8 and of JSON are ValueErrors
        raise Refused("invalid", "not JSON in UTF-8") from error
    return _settled(value, 0)


def _settled(value: object, depth: int) -> object:
    if depth > NESTING:
        raise Refused("invalid", "nested too deeply")
    if isinstance(value, str):
        if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise Refused("invalid", "half of a surrogate pair")
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise Refused("invalid", "a number too large")
        if value.is_integer():
            return _settled(int(value), depth)
    elif isinstance(value, int) and not isinstance(value, bool) and abs(value) > WHOLE_LIMIT:
        raise Refused("invalid", "a whole number beyond 2^53 - 1")
    elif isinstance(value, dict):
        return {_settled(name, depth + 1): _settled(member, depth + 1) for name, member in value.items()}
    elif isinstance(value, list):
        return [_settled(member, depth + 1) for member in value]
    return value


def canonical(value: object) -> str:
    """SPEC-MSG-07: the one spelling of a value, for hashes and signatures.
    A number is written as the 16 hexadecimal digits of its binary64 form, so
    that 7, 7.0 and 70e-1 are one number in every language."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (int, float)):
        return struct.pack(">d", float(value) + 0.0).hex()      # + 0.0 makes -0 into 0
    if isinstance(value, str):
        out = ['"']
        for c in value:
            if c in '"\\':
                out.append("\\" + c)
            elif ord(c) < 0x20:
                out.append(f"\\u{ord(c):04x}")
            else:
                out.append(c)
        return "".join(out) + '"'
    if isinstance(value, list):
        return "[" + ",".join(canonical(v) for v in value) + "]"
    if isinstance(value, dict):
        names = sorted(value, key=lambda name: name.encode("utf-8"))
        return "{" + ",".join(canonical(n) + ":" + canonical(value[n]) for n in names) + "}"
    raise TypeError(type(value))


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ schemas --

_loaded: dict = {}


def schema(name: str) -> dict:
    if name not in _loaded:
        _loaded[name] = json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))
    return _loaded[name]


def _is(value: object, kind: str) -> bool:
    number = isinstance(value, (int, float)) and not isinstance(value, bool)
    return {"null": value is None, "boolean": isinstance(value, bool), "string": isinstance(value, str),
            "array": isinstance(value, list), "object": isinstance(value, dict), "number": number,
            "integer": number and (isinstance(value, int) or value.is_integer())}[kind]


def _same(a: object, b: object) -> bool:
    return isinstance(a, bool) == isinstance(b, bool) and a == b


def problems(value: object, node: dict, root: dict, at: str = "$") -> list:
    """What is wrong with `value` under a schema, as a list of sentences. Only the
    keywords these schemas use. A node with the title `binary32` also asks that
    the number is exactly a binary32 number (SPEC-MSG-06)."""
    if "$ref" in node:
        node = root["$defs"][node["$ref"].rsplit("/", 1)[1]]
    if "type" in node:
        kinds = node["type"] if isinstance(node["type"], list) else [node["type"]]
        if not any(_is(value, kind) for kind in kinds):
            return [f"{at}: not {' or '.join(kinds)}"]
    out = []
    if "const" in node and not _same(value, node["const"]):
        out.append(f"{at}: not {node['const']!r}")
    if "enum" in node and not any(_same(value, option) for option in node["enum"]):
        out.append(f"{at}: not one of {node['enum']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value < node.get("minimum", value) or value > node.get("maximum", value):
            out.append(f"{at}: out of range")
        elif node.get("title") == "binary32" and not is_binary32(value):
            out.append(f"{at}: not exactly a binary32 number")
    if isinstance(value, str):
        if not node.get("minLength", 0) <= len(value) <= node.get("maxLength", len(value)):
            out.append(f"{at}: length")
        # `$` is the end of the text, as in JavaScript; Python's own also stands before a last U+000A.
        if "pattern" in node and not re.search(re.sub(r"\$$", r"\\Z", node["pattern"]), value):
            out.append(f"{at}: form")
    if isinstance(value, list):
        if not node.get("minItems", 0) <= len(value) <= node.get("maxItems", len(value)):
            out.append(f"{at}: number of items")
        if node.get("uniqueItems") and len({canonical(item) for item in value}) != len(value):
            out.append(f"{at}: an item twice")
        for i, item in enumerate(value):
            out += problems(item, node.get("items", {}), root, f"{at}[{i}]")
    if isinstance(value, dict):
        out += [f"{at}: {name} is missing" for name in node.get("required", []) if name not in value]
        known, other = node.get("properties", {}), node.get("additionalProperties", True)
        for name, member in value.items():
            if name in known:
                out += problems(member, known[name], root, f"{at}.{name}")
            elif other is False:
                out.append(f"{at}: {name} is not known")
            elif isinstance(other, dict):
                out += problems(member, other, root, f"{at}.{name}")
    return out


# -------------------------------------------------------------------- words --

_SELECTORS = re.compile("[\ufe00-\ufe0f\U000e0100-\U000e01ef]")


def words(text: str) -> list:
    """SPEC-TEXT-03 to SPEC-TEXT-06: the analyser `analyzer-v2`. The categories are
    this Python's, not the tables of Unicode 13.0.0 the rule names; the vectors use
    only characters on which the two agree."""
    def kind(c: str) -> str:
        category = unicodedata.category(c)
        if category[0] == "L" or category in ("Nd", "Nl", "No"):
            return "letter"
        if category in ("Mn", "Mc"):
            return "mark"
        return "joiner" if c in "\u200c\u200d" else "other"

    def fold(c: str) -> str:
        for mapped in (c.casefold(), c.lower()):
            if len(mapped) == 1:
                return mapped
        return c

    text = _SELECTORS.sub("", unicodedata.normalize("NFC", text))
    kinds = [kind(c) for c in text] + ["other"]
    out, word = [], ""
    for i, c in enumerate(text):
        inside = kinds[i] == "mark" or (kinds[i] == "joiner" and kinds[i + 1] in ("letter", "mark"))
        if kinds[i] == "letter" or (word and inside):
            word += fold(c)
        elif word:
            out.append(word)
            word = ""
    return out + ([word] if word else [])


def cutter_of(name: str, cut_as: str | None = None) -> str:
    """SPEC-PASS-02: which cutter `folder-v1` takes for one document. `name` is what the
    document is called at its source, before a key is made from it; `cut_as` what its owner
    says, and the only thing a copy goes by."""
    if cut_as is not None:
        return cut_as
    before, _, ending = name.rsplit("/", 1)[-1].rpartition(".")
    return "md-section-v1" if before and ending.lower() in ("md", "markdown") else "line-window-v1"


# --------------------------------------------------------- plans and messages --

PLAN_DEFAULTS = {"k1": 1.2000000476837158, "norms": {}, "groups": [], "title_part": None, "vector": None,
                 "filters": [], "order": [{"by": "score"}], "group_cap": None, "at_asker": None, "facets": [],
                 "counts_version": None, "after": None}


def full_plan(plan: dict) -> dict:
    """SPEC-PLAN-02: every default written out."""
    whole = {**PLAN_DEFAULTS, **plan}
    whole["groups"] = [{"need": "should", "words": [], "title": [], **g} for g in whole["groups"]]
    whole["order"] = [({"direction": "ascending", **e} if e.get("by") == "value" else dict(e)) for e in whole["order"]]
    whole["facets"] = [{"own_filter": "counts", "ranges": None, **f} for f in whole["facets"]]
    if whole["vector"] is not None:
        whole["vector"] = {"form": "whole", **whole["vector"]}
    return whole


def plan_id(plan: dict) -> str:
    """SPEC-PLAN-03."""
    return digest(full_plan(plan))


def check_plan(plan: dict, can: dict | None = None) -> None:
    """SPEC-PLAN: raise `Refused` unless this plan can be run in full. `can` is what the
    instance has: `me`, `scorings`, `options`, `limits`, and `collections`, by name, each a
    declaration as in schemas/collection.schema.json."""
    def no(reason: str, code: str = "invalid") -> None:
        raise Refused(code, reason)

    root = schema("search")
    wrong = problems(plan, root["$defs"]["plan"], root)
    if wrong:
        no(wrong[0])
    plan = full_plan(plan)
    title = plan["title_part"]
    titled = 0
    for group in plan["groups"]:
        if not group["words"] and not group["title"]:
            no("a group without a word")
        named = [(w["field"], w["term"]) for w in group["words"]]
        named_title = [w["term"] for w in group["title"]]
        if len(set(named)) != len(named) or len(set(named_title)) != len(named_title):
            no("one word twice in a group")
        for field, _ in named:
            if field not in plan["norms"]:
                no(f"no norm for the field {field}")
        titled += bool(named_title)
    if titled and title is None:
        no("title words without a title part")
    if title is not None and title["asked"] < titled:
        no("the title part asks fewer words than it names")
    for norm in list(plan["norms"].values()) + ([title] if title else []):
        if 0 < norm["b"] < 2.0**-20:
            no("b is neither 0 nor at least 2^-20")
    if 0 < plan["k1"] < 2.0**-20:
        no("k1 is neither 0 nor at least 2^-20")
    seen = [(e["by"], e.get("name")) for e in plan["order"]]
    if len(set(seen)) != len(seen):
        no("one order entry twice")
    for entry in plan["order"]:
        if (entry["by"] == "value") != ("name" in entry) or (entry["by"] == "score_step") != ("step" in entry):
            no("an order entry lacks its part or has another's")
        if entry["by"] != "value" and "direction" in entry:
            no("only a value has a direction: a score runs from the highest down")
    for f in plan["filters"]:
        if (f["op"] in ("in", "not_in")) != isinstance(f["to"], list):
            no("a list where one value belongs, or the other way round")
        if f["op"] in ("below", "above", "at_most", "at_least") and not _is(f["to"], "integer"):
            no("a comparison needs a whole number")
        if f["op"] == "exists" and not isinstance(f["to"], bool):
            no("exists needs yes or no")
        if f["op"] == "starts_with" and not (isinstance(f["to"], str) and f["to"]):
            no("starts_with needs a text that is not empty")
    for facet in plan["facets"]:
        if facet["ranges"] is not None and len(facet["ranges"]) > facet["most"]:
            no("a facet of ranges lists them all, so most is not below their number")
        for low, below in facet["ranges"] or []:
            if low is None and below is None or None not in (low, below) and low >= below:
                no("a range that holds nothing, or everything")
    if plan["vector"] is not None and not all(may_stand(v, plan["vector"]["form"]) for v in plan["vector"]["values"]):
        no("a number this form of vector does not hold")
    if plan["at_asker"] is not None and plan["at_asker"]["show"] > plan["k"]:
        no("the asker would show more than the plan brings")
    if plan["after"] is not None:
        if plan["vector"] is not None:
            no("a cursor goes on in the list of words; a plan with a vector has none")
        if plan["after"]["plan_id"] != plan_id({**plan, "after": None}):
            no("the cursor belongs to another plan")
        entries, place = _entries(plan, "words"), plan["after"]["place"]["order"]
        if len(place) != len(entries) or not all(map(_fits, entries, place)):
            no("the cursor's place does not fit the order")
        rows, cap = plan["after"]["groups"], plan["group_cap"]
        if rows and cap is None:
            no("groups in the cursor of a plan without a cap")
        if not all(isinstance(name, str) and _is(shown, "integer") and 1 <= shown <= cap["most"] for name, shown in rows):
            no("a group in the cursor is not a name and a number from 1 to the cap's most")
        if len({name for name, _ in rows}) != len(rows):
            no("one group twice in the cursor")
        if cursor_bytes(plan["after"]) > CURSOR_BYTES:
            no("the cursor is too long")
    if can is None:
        return
    def cannot(reason: str) -> None:
        no(reason, "cannot_run_plan")
    if plan["scoring"] not in can["scorings"]:
        cannot("this scoring is not known here")
    declared = can["collections"].get(plan["collection"])
    if declared is None:
        cannot("this collection is not known here")
    if plan["fields_version"] != declared["fields_version"]:
        cannot("the collection's fields are declared in another version")
    if plan["analyzer"] != declared["analyzer"] or plan["cutter"] != declared["cutter"]:
        cannot("the words or passages of this collection are made otherwise")
    if plan["k"] > can["limits"]["k"]:
        no("k is above this instance's limit", "too_expensive")
    options = set(can["options"])
    for name in plan["norms"]:
        if name not in declared["fields"]:
            cannot(f"no field {name}")
    if title is not None and title["field"] != declared.get("title_field"):
        cannot("no such title field")
    if plan["vector"] is not None and ("vectors" not in options or plan["vector"]["model"] != declared.get("model")
                                       or plan["vector"]["form"] != declared.get("vector_form")):
        cannot("no vectors of this model in this form")
    if plan["facets"] and "facets" not in options:
        cannot("no facets here")
    values = declared["values"]
    needed = [f["value"] for f in plan["filters"]] + [f["value"] for f in plan["facets"]]
    ordered = [e["name"] for e in plan["order"] if e["by"] == "value"]
    if plan["group_cap"] and plan["group_cap"]["by"] != "document":
        needed.append(plan["group_cap"]["by"])
    if (needed or ordered) and "values" not in options:
        cannot("no values here")
    for name in needed + ordered:
        if name not in values:
            cannot(f"no value {name}")
    if plan["group_cap"] and values.get(plan["group_cap"]["by"], {"side": False})["side"]:
        cannot("a group may not be a side value: two copies could disagree")
    for name in ordered:
        if values[name]["kind"] not in ("whole", "decimal", "day", "instant"):
            cannot(f"{name} has no order")
    kinds = {"whole": "integer", "decimal": "integer", "day": "integer", "instant": "integer", "yes_no": "boolean",
             "tag": "string"}
    for f in plan["filters"]:
        asked = f["to"] if isinstance(f["to"], list) else [f["to"]]
        if f["op"] != "exists" and not all(_is(v, kinds[values[f["value"]]["kind"]]) for v in asked):
            cannot(f"{f['value']} is of another kind")
        if f["op"] == "starts_with" and kinds[values[f["value"]]["kind"]] != "string":
            cannot(f"{f['value']} has no beginning")
        if f["op"] in ("below", "above", "at_most", "at_least") and kinds[values[f["value"]]["kind"]] != "integer":
            cannot(f"{f['value']} has no order")
    for f in plan["facets"]:
        if f["ranges"] is not None and kinds[values[f["value"]]["kind"]] != "integer":
            cannot(f"{f['value']} has no order, so no ranges")


def cursor_bytes(cursor: dict) -> int:
    """SPEC-MERGE-17: the length that counts. A cursor's JSON has another length in every
    language; its canonical form has one."""
    return len(canonical(cursor).encode("utf-8"))


def labels_digest(labels: list) -> str:
    """SPEC-PLAN-21: under which labels a list was begun, without naming them."""
    return digest(sorted(set(labels), key=lambda label: label.encode("utf-8")))


def _fits(entry: dict, value: object) -> bool:
    """SPEC-PLAN-21: may this stand at the place of this order entry? Only a value may be absent."""
    if entry["by"] == "score":
        return _is(value, "number") and value >= 0 and is_binary32(value)
    return _is(value, "integer") or (value is None and entry["by"] == "value")


BY_PLAN = ("search", "fetch")                    # SPEC-RIGHTS-05: a right for these names their plan
BY_COLLECTION = ("words", "cards", "changes")    # and for these it names none
TIMED = ("search", "fetch", "words")             # SPEC-MSG-14: the messages that carry `time_ms`


def check_right(message: dict, can: dict | None, now: int | None) -> None:
    """SPEC-RIGHTS-05: what a right must fit, for every message that carries one."""
    kind, right = message["type"], message["rights"]
    wide = kind == "search" and message["reach"] == "wide"
    if right is None:
        if wide or can is None or not can.get("anyone_may_ask"):
            raise Refused("not_allowed", "no right came with the message")
        return
    if kind not in right["allows"]:
        raise Refused("not_allowed", "the right does not allow this message")
    collection = message["plan"]["collection"] if kind == "search" else message["collection"]
    if right["plan_id"] != (message["plan_id"] if kind in BY_PLAN else None) or right["collection"] != collection:
        raise Refused("not_allowed", "the right is for another question")
    if now is not None and right["ends"] <= now:
        raise Refused("not_allowed", "the right has ended")
    if can is not None and can.get("me") and can["me"] not in right["for"]:
        raise Refused("not_allowed", "the right names other instances")
    if wide and not right["wide"]:
        raise Refused("not_allowed", "no right to a wide question")


def check_message(data: bytes, can: dict | None = None, now: int | None = None) -> dict:
    """SPEC-MSG: the checks of an arriving message, in their fixed order. Returns the
    message, or raises `Refused`. `now` is the receiver's clock, in milliseconds, used
    for nothing but the end of a right. `can` may say `anyone_may_ask`, as the card
    does; without it a message without a right is refused.

    SPEC-MSG-21: whatever arrives, nothing but `Refused` comes out. The net below is for
    what nobody thought of; the tests run `_checked` without it."""
    try:
        return _checked(data, can, now)
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError, ValueError) as error:
        raise Refused("invalid", "a check of this message could not be made") from error


def _checked(data: bytes, can: dict | None, now: int | None) -> dict:
    message = read_json(data)
    if not isinstance(message, dict):
        raise Refused("invalid", "not an object")
    if not isinstance(message.get("protocol"), str) or not re.fullmatch(r"\d{1,4}\.\d{1,4}", message["protocol"]):
        raise Refused("invalid", "no protocol")
    if message["protocol"] != PROTOCOL:
        raise Refused("cannot_speak", "another protocol version")
    kind = message.get("type")
    if not isinstance(kind, str) or not re.fullmatch(r"[a-z_]{1,32}", kind) \
            or kind == "collection" or not (SCHEMAS / f"{kind}.schema.json").exists():
        raise Refused("invalid", "no such message")
    if kind == "search" and isinstance(message.get("plan"), dict):
        check_plan(message["plan"])                       # a clearer reason than the envelope's
    wrong = problems(message, schema(kind), schema(kind))
    if wrong:
        raise Refused("invalid", wrong[0])
    if kind == "answer":
        check_answer(message)
    if kind in ("hello", "instance_card") and message["protocol"] not in message["protocols"]:
        raise Refused("invalid", "the list of protocols does not hold the message's own")
    if kind == "refusal" and message["code"] == "cannot_speak" and not message["protocols"]:     # SPEC-MSG-09
        raise Refused("invalid", "cannot_speak names no protocol")
    if kind == "erased":                                  # SPEC-RIGHTS-14: each document has one fate
        fates = message["done"] + [row["key"] for row in message["kept"] + message["pending"]]
        if len(set(fates)) != len(fates):
            raise Refused("invalid", "one document both erased and not")
    if kind == "search":
        if message["plan_id"] != plan_id(message["plan"]):
            raise Refused("invalid", "plan_id is not this plan's")
        if len(set(message["cover"])) != len(message["cover"]):
            raise Refused("invalid", "one partition twice in the cover")
    if kind in BY_PLAN + BY_COLLECTION:
        check_right(message, can, now)
    if kind == "search" and message["plan"].get("after"):
        held = message["rights"]["labels"] if message["rights"] else []
        if message["plan"]["after"]["labels_digest"] != labels_digest(held):
            raise Refused("invalid", "the cursor was made under other labels")
    if kind in TIMED and message["time_ms"] == 0:
        raise Refused("no_time", "no time left")
    if kind == "search":
        check_plan(message["plan"], can)
    return message


# ------------------------------------------------------------------ scoring --

def contribution(weight: float, count: int, length: int, average: float, b: float, k1: float) -> float:
    """SPEC-SCORE-06: one word in one field. One operation a line, each rounded."""
    n, l = f32(count), f32(length)
    s = add(k1, 1.0)
    u = sub(1.0, b)
    v = mul(b, l)
    w = div(v, average)
    norm = add(u, w)
    x = mul(n, s)
    top = mul(weight, x)
    y = mul(k1, norm)
    bottom = add(n, y)
    return div(top, bottom)


def _best(group_words: list, holds, plan: dict, norm_of) -> float | None:
    """SPEC-SCORE-07: the largest contribution among a group's words, never the sum."""
    best = None
    for word in group_words:
        held = holds(word)
        if held is None:
            continue
        count, length = held
        norm = norm_of(word)
        part = contribution(word["weight"], count, length, norm["average"], norm["b"], plan["k1"])
        if best is None or part > best:
            best = part
    return best


def body_score(plan: dict, counts: list, lengths: dict) -> float:
    """SPEC-SCORE-08: the groups' best parts, added in the plan's order from 0.
    `counts` holds [group, word, count]; `lengths` the length of each field."""
    count_of = {(g, w): n for g, w, n in counts}
    total = 0.0
    for g, group in enumerate(plan["groups"]):
        def holds(word, g=g, group=group):
            n = count_of.get((g, group["words"].index(word)))
            return None if n is None else (n, lengths[word["field"]])
        best = _best(group["words"], holds, plan, lambda word: plan["norms"][word["field"]])
        if best is not None:
            total = add(total, best)
    return total


def title_score(plan: dict, counts: list, length: int) -> float:
    """SPEC-SCORE-09: the title part, with the share of the question's words in it."""
    title = plan["title_part"]
    count_of = {(g, w): n for g, w, n in counts}
    total, covered = 0.0, 0
    for g, group in enumerate(plan["groups"]):
        def holds(word, g=g, group=group):
            n = count_of.get((g, group["title"].index(word)))
            return None if n is None else (n, length)
        best = _best(group["title"], holds, plan, lambda word: title)
        if best is not None:
            total = add(total, best)
            covered += 1
    if not covered:
        return 0.0
    return mul(title["weight"], mul(total, div(f32(covered), f32(title["asked"]))))


def score_from_evidence(plan: dict, evidence: dict) -> float:
    """SPEC-ANSWER-07: what the asker recomputes from the counts in a hit."""
    def no(reason: str) -> None:
        raise Refused("invalid", reason)

    plan = full_plan(plan)
    _check_evidence(plan, evidence, no)
    score = body_score(plan, evidence["counts"], evidence["lengths"])
    if evidence["title_length"] is not None:
        score = add(score, title_score(plan, evidence["title_counts"], evidence["title_length"]))
    return score


def score_bound(plan: dict) -> float:
    """SPEC-SCORE-12: a number no score under this plan exceeds, whatever the data."""
    plan = full_plan(plan)
    s = add(plan["k1"], 1.0)
    body = title = 0.0
    for group in plan["groups"]:
        if group["words"]:
            body = add(body, max(mul(w["weight"], s) for w in group["words"]))
        if group["title"]:
            title = add(title, max(mul(w["weight"], s) for w in group["title"]))
    if plan["title_part"] is not None:
        body = add(body, mul(plan["title_part"]["weight"], title))
    return mul(body, 1.0 + 2.0**-16)


def may_stand(value: float, form: str) -> bool:
    """SPEC-SCORE-13, SPEC-SCORE-16: may this number stand in a vector of this form?"""
    if form == "whole":
        return _is(value, "integer") and abs(value) <= 127
    return is_binary32(value) and (value == 0 or 2.0**-40 <= abs(value) <= 2.0**10)


def nearness(asked: list, held: list, form: str) -> float:
    """The sum of the products of two vectors. `whole`: exact, in any order. `binary32`:
    eight running sums, joined in one fixed way, and what is over added one by one."""
    if form == "whole":
        return sum(a * b for a, b in zip(asked, held))
    sums, blocks = [0.0] * 8, len(asked) // 8 * 8
    for i in range(blocks):
        sums[i % 8] = add(sums[i % 8], mul(asked[i], held[i]))
    even = add(add(sums[0], sums[4]), add(sums[2], sums[6]))
    odd = add(add(sums[1], sums[5]), add(sums[3], sums[7]))
    total = add(even, odd)
    for i in range(blocks, len(asked)):
        total = add(total, mul(asked[i], held[i]))
    return total


# ---------------------------------------------------------------- the order --

def _entries(plan: dict, channel: str) -> list:
    """SPEC-MERGE-02: the plan's order, and after it the score when the plan does not name it.
    The plan itself is not changed, nor is its id."""
    if channel == "vectors":
        return [{"by": "score"}]
    entries = list(plan["order"])
    return entries if any(e["by"] == "score" for e in entries) else entries + [{"by": "score"}]


def place_of(plan: dict, channel: str, hit: dict) -> dict:
    """The place of a hit in the order, as a cursor carries it: no partition in it."""
    values = iter(hit["order_values"])
    order = []
    for entry in _entries(plan, channel):
        if entry["by"] == "score":
            order.append(hit["score"])
        elif entry["by"] == "score_step":
            order.append(math.floor(div(hit["score"], entry["step"])))        # SPEC-SCORE-10
        else:
            order.append(next(values))
    return {"order": order, "key": hit["key"], "hash": hit["hash"], "side": hit["side"], "passage": hit["passage"]}


def rank_of(plan: dict, channel: str, place: dict) -> tuple:
    """A tuple that sorts in the order of SPEC-MERGE-02: smaller stands higher."""
    out = []
    for entry, value in zip(_entries(plan, channel), place["order"]):
        if entry["by"] == "value":
            up = entry["direction"] == "ascending"
            out.append((1, 0) if value is None else (0, value if up else -value))
        else:
            out.append(-value)
    return (*out, place["key"].encode("utf-8"), place["hash"], place["side"] or "", place["passage"])


def identity(hit: dict) -> tuple:
    """SPEC-MERGE-03: what makes two hits one result."""
    return hit["key"], hit["hash"], hit["side"], hit["passage"]


def first_k(plan: dict, channel: str, hits: list) -> list:
    """SPEC-MERGE-03 to SPEC-MERGE-05, used alike by a leaf and by a merger: sort, drop
    doubles, drop what stands at or before the cursor's place, keep a group's cap, cut
    at k. A hit here names its partition directly (`partition`, and `also_at`)."""
    after, cap = plan["after"], plan["group_cap"]
    start = rank_of(plan, channel, after["place"]) if after else None
    shown = {name: n for name, n in after["groups"]} if after else {}
    single: dict = {}
    for hit in sorted(hits, key=lambda h: h["partition"].encode("utf-8")):
        first = single.setdefault(identity(hit), dict(hit))
        if first["partition"] != hit["partition"]:         # a double: only its place is noted
            places = {hit["partition"], *first["also_at"], *hit["also_at"]} - {first["partition"]}
            first["also_at"] = sorted(places, key=lambda p: p.encode("utf-8"))[:ALSO_AT_LIMIT]
    ranked = sorted(((rank_of(plan, channel, place_of(plan, channel, h)), h) for h in single.values()), key=lambda r: r[0])
    kept = []
    for rank, hit in ranked:
        if start is not None and rank <= start:
            continue
        if len(kept) == plan["k"]:
            continue
        group = hit["group"]
        if cap is not None and group is not None:
            if shown.get(group, 0) >= cap["most"]:
                continue
            shown[group] = shown.get(group, 0) + 1
        kept.append(hit)
    return kept


# ------------------------------------------------------------------- a leaf --

def values_of(document: dict) -> dict:
    """A document's values and side values: a plan names both alike."""
    return {**document["values"], **document.get("side", {})}


def side_digest(document: dict) -> str | None:
    """SPEC-DATA-17: which side values this copy has; None when it has none."""
    return digest(document["side"])[:32] if document.get("side") else None


def _passes(document: dict, filters: list) -> bool:
    """SPEC-PLAN-14: every filter holds; a document without the value fails."""
    for f in filters:
        have, to = values_of(document).get(f["value"]), f["to"]
        if f["op"] == "exists":
            if (have is not None) != to:
                return False
        elif have is None or not {
                "is": lambda: _same(have, to), "in": lambda: any(_same(have, v) for v in to),
                "not_in": lambda: not any(_same(have, v) for v in to),
                "starts_with": lambda: isinstance(have, str) and have.encode().startswith(to.encode()),
                "below": lambda: have < to, "above": lambda: have > to,
                "at_most": lambda: have <= to, "at_least": lambda: have >= to}[f["op"]]():
            return False
    return True


def value_name(value: object) -> str:
    """SPEC-PLAN-17: a value as the name of a group or of a counted row. One number has one
    name, whatever it was written as: 1, 1.0 and 1e0 are `1`, and -0 is `0`."""
    if isinstance(value, str):
        return value
    return ("true" if value else "false") if isinstance(value, bool) else str(int(value))


def group_of(plan: dict, document: dict) -> str | None:
    """SPEC-PLAN-17: the group as text; None (no cap applies) when there is no value."""
    if plan["group_cap"] is None:
        return None
    by = plan["group_cap"]["by"]
    if by == "document":
        return document["key"]
    value = document["values"].get(by)
    return None if value is None else value_name(value)


def _find(words_of: list, held: dict) -> list:
    return [[w, held[word["term"]]] for w, word in enumerate(words_of) if held.get(word["term"])]


def word_hits(plan: dict, partition: str, document: dict) -> list:
    """SPEC-SCORE-11: the passages of one document that answer the plan, with scores."""
    values = [values_of(document).get(e["name"]) for e in plan["order"] if e["by"] == "value"]
    title = document.get("title") or {"length": 0, "counts": {}}
    title_counts = [[g, w, n] for g, group in enumerate(plan["groups"]) for w, n in _find(group["title"], title["counts"])]
    in_title = {g for g, _, _ in title_counts}
    found = []
    for number, passage in enumerate(document["passages"]):
        counts = []
        for g, group in enumerate(plan["groups"]):
            for w, word in enumerate(group["words"]):
                n = passage["fields"].get(word["field"], {"counts": {}})["counts"].get(word["term"])
                if n:
                    counts.append([g, w, n])
        matched = {g for g, _, _ in counts} | in_title
        if any(group["need"] == "must" and g not in matched for g, group in enumerate(plan["groups"])):
            continue
        fields = {word["field"] for group in plan["groups"] for word in group["words"]}
        lengths = {f: passage["fields"][f]["length"] for f in sorted(fields) if f in passage["fields"]}
        found.append({"number": number, "counts": counts, "lengths": lengths,
                      "score": body_score(plan, counts, lengths), "lines": passage.get("lines")})
    hits = [f for f in found if f["counts"]]
    if title_counts and found:
        # The part goes to the best passage, or to the first when the title alone matched.
        best = max(hits, key=lambda f: (f["score"], -f["number"])) if hits else found[0]
        if not hits:
            hits = [best]
        best["title"] = True
        best["score"] = add(best["score"], title_score(plan, title_counts, title["length"]))
    if not plan["groups"] and found:
        hits = [found[0]]                                                     # SPEC-PLAN-09
    return [{"key": document["key"], "hash": document["hash"], "side": side_digest(document), "passage": f["number"], "partition": partition,
             "score": f["score"], "order_values": values, "group": group_of(plan, document), "also_at": [],
             "lines": f["lines"],
             "evidence": {"counts": f["counts"], "lengths": f["lengths"],
                          "title_counts": title_counts if f.get("title") else [],
                          "title_length": title["length"] if f.get("title") else None}} for f in hits]


def vector_hits(plan: dict, partition: str, document: dict) -> list:
    """SPEC-SCORE-13 and SPEC-SCORE-16: every passage with a vector, by its nearness."""
    asked, form = plan["vector"]["values"], plan["vector"]["form"]
    if any(len(p["vector"]) != len(asked) for p in document["passages"] if p.get("vector")):
        raise Refused("cannot_run_plan", "the vectors are not of one length")
    return [{"key": document["key"], "hash": document["hash"], "side": side_digest(document), "passage": number, "partition": partition,
             "score": nearness(asked, passage["vector"], form), "order_values": [],
             "group": group_of(plan, document), "also_at": [], "lines": passage.get("lines"), "evidence": None}
            for number, passage in enumerate(document["passages"]) if passage.get("vector")]


def search_partition(plan: dict, partition: dict, labels: list = (), beat: float | None = None) -> dict:
    """What a leaf answers for one partition it holds. Rights and filters come first
    (SPEC-RIGHTS-01): a hidden document takes no part in anything below."""
    plan = full_plan(plan)
    name = partition["partition"]
    visible = [d for d in partition["documents"] if set(d["labels"]) <= set(labels)]
    passing = [d for d in visible if _passes(d, plan["filters"])]
    lists, matching = [], set()
    if plan["groups"] or plan["vector"] is None:
        hits = [h for d in passing for h in word_hits(plan, name, d)]
        matching |= {h["key"] for h in hits}
        if beat is not None:                               # SPEC-MERGE-13: strictly below may go
            first = _entries(plan, "words")[0]
            if first["by"] == "score":
                hits = [h for h in hits if h["score"] >= beat]
            elif first["by"] == "score_step":
                step = first["step"]
                hits = [h for h in hits if math.floor(div(h["score"], step)) >= math.floor(div(beat, step))]
        lists.append({"channel": "words", "hits": first_k(plan, "words", hits)})
    if plan["vector"] is not None:
        hits = [h for d in passing for h in vector_hits(plan, name, d)]
        if not plan["groups"]:
            matching |= {h["key"] for h in hits}
        lists.append({"channel": "vectors", "hits": first_k(plan, "vectors", hits)})
    for entry in lists:
        entry.update(merge="score", why_not_exact=[])
    declared = partition.get("label_list")                 # SPEC-ANSWER-16: from the right and this list alone
    told = "none" if declared is not None and set(declared) <= set(labels) else "possible"
    row = {k: partition[k] for k in ("partition", "owner", "served_by", "term", "sequence", "age_seconds")}
    mark = [name, partition["term"], partition["sequence"], "whole"]
    return {"lists": lists, "partitions": {name: row},
            "facets": [_leaf_facet(f, _counted(f, plan, name, visible, passing, matching), plan) for f in plan["facets"]],
            "coverage": {**empty_coverage(), "answered": 1, "undisclosed": told, "documents_known": len(visible),
                         "documents_covered": len(visible), "data_digest": f"{int(digest(mark), 16):064x}",
                         "oldest": {"partition": name, "age_seconds": partition["age_seconds"]}}}


# ------------------------------------------------------------------- counts --

def _counted(facet: dict, plan: dict, partition: str, visible: list, passing: list, matching: set) -> list:
    """SPEC-PLAN-23: the documents a facet counts. With `left_out` the filters on the
    facet's own value are not asked; the words, the other filters and the rights are."""
    if facet["own_filter"] == "counts":
        return [d for d in passing if d["key"] in matching]
    others = [f for f in plan["filters"] if f["value"] != facet["value"]]
    hits = word_hits if plan["groups"] or plan["vector"] is None else vector_hits
    return [d for d in visible if _passes(d, others) and hits(plan, partition, d)]


def _leaf_facet(facet: dict, documents: list, plan: dict) -> dict:
    counts: dict = {n: set() for n in range(len(facet["ranges"] or []))}      # SPEC-PLAN-24: also those with 0
    for d in documents:
        value = values_of(d).get(facet["value"])
        if value is None:
            continue
        if facet["ranges"] is None:
            names = [value_name(value)]
        else:
            names = [n for n, (low, below) in enumerate(facet["ranges"])
                     if (low is None or value >= low) and (below is None or value < below)]
        group = group_of(plan, d) if facet["counted"] == "groups" else None
        unit = (group is None, d["key"] if group is None else group)          # without a group: each counts by itself
        for name in names:
            counts.setdefault(name, set()).add(unit)
    return _cut_facet({v: [len(units), len(units)] for v, units in counts.items()}, 0, facet)


def _cut_facet(counts: dict, others: int, facet: dict, over: str = "all") -> dict:
    in_order = (lambda r: r[0]) if facet["ranges"] is not None else (lambda r: (-r[2], -r[1], r[0].encode("utf-8")))
    rows = sorted(([v, low, high] for v, (low, high) in counts.items()), key=in_order)
    others = max([others] + [high for _, _, high in rows[facet["most"]:]])
    return {"value": facet["value"], "counted": facet["counted"], "over": over, "counts": rows[:facet["most"]],
            "others_at_most": others}


def over_of(coverage: dict) -> str:
    """SPEC-ANSWER-18: do the counts of a facet speak of all that was asked?"""
    whole = coverage["map_complete"] and not any(coverage[state] for state in MISSING)
    return "all" if whole else "answered"


def merge_facets(facet: dict, parts: list, over: str = "all") -> dict:
    """SPEC-MERGE-15: every count has a least and a most, over the parts that answered.
    What a part did not list may still be there, up to what that part says it left out."""
    counts = {n: [0, 0] for n in range(len(facet["ranges"] or []))}          # listed also when nobody answered
    for value in {row[0] for part in parts for row in part["counts"]}:
        rows = [next((r[1:] for r in part["counts"] if r[0] == value), [0, part["others_at_most"]]) for part in parts]
        low = sum(r[0] for r in rows) if facet["adds_up"] else max(r[0] for r in rows)
        counts[value] = [low, sum(r[1] for r in rows)]
    return _cut_facet(counts, sum(part["others_at_most"] for part in parts), facet, over)


# ----------------------------------------------------------------- coverage --

MISSING = ("partial", "not_asked", "too_old", "late", "unreachable", "refused", "mismatch", "invalid")
STATES = ("answered", "skipped") + MISSING


def freshness(fresh: dict, row: dict) -> str:
    """SPEC-RIGHTS-12: the state of a partition whose copy has this term, sequence and age. An
    age of None is not known (SPEC-RIGHTS-11), and passes no demand on the age."""
    if fresh["kind"] == "max_age":
        return "answered" if row["age_seconds"] is not None and row["age_seconds"] <= fresh["seconds"] else "too_old"
    if fresh["kind"] == "at_least" and row["partition"] in fresh["at_least"]:
        return "answered" if [row["term"], row["sequence"]] >= fresh["at_least"][row["partition"]] else "too_old"
    return "answered"


def older(age: int | None) -> tuple:
    """A key that sorts ages with the oldest first. One that is not known comes before all."""
    return (0, 0) if age is None else (1, -age)


def document_hash(fields: dict, values: dict) -> str:
    """SPEC-DATA-08."""
    return digest({"fields": fields, "values": values})[:32]


def empty_coverage() -> dict:
    return {**{state: 0 for state in STATES}, "documents_known": 0, "documents_covered": 0, "map_complete": True,
            "undisclosed": "none", "data_digest": "0" * 64, "oldest": None, "missing": [], "missing_bound": None}


def missing_part(partition: str, state: str, bound: float, basis: str = "plan", documents: int = 0) -> dict:
    """The coverage of one partition that gave no whole answer, as its parent counts it."""
    if state == "skipped":                                 # shown unable to match: not missing
        return {**empty_coverage(), "skipped": 1, "documents_known": documents}
    return {**empty_coverage(), state: 1, "documents_known": documents,
            "missing": [{"partition": partition, "state": state, "bound": bound, "basis": basis}],
            "missing_bound": {"bound": bound, "basis": basis}}


def merge_coverage(parts: list) -> dict:
    """SPEC-ANSWER-11: every number adds up; the lists and bounds take the first or the worst."""
    out = empty_coverage()
    for name in STATES + ("documents_known", "documents_covered"):
        out[name] = sum(p[name] for p in parts)
    out["map_complete"] = all(p["map_complete"] for p in parts)
    out["undisclosed"] = "possible" if any(p["undisclosed"] == "possible" for p in parts) else "none"
    out["data_digest"] = f"{sum(int(p['data_digest'], 16) for p in parts) % 2**256:064x}"
    ages = [p["oldest"] for p in parts if p["oldest"]]
    if ages:
        out["oldest"] = min(ages, key=lambda a: (older(a["age_seconds"]), a["partition"].encode("utf-8")))
    rows = [row for p in parts for row in p["missing"]]
    out["missing"] = sorted(rows, key=lambda r: r["partition"].encode("utf-8"))[:MISSING_LIMIT]
    bounds = [p["missing_bound"] for p in parts if p["missing_bound"]]
    if bounds:
        out["missing_bound"] = {"bound": max(b["bound"] for b in bounds),
                                "basis": "card" if any(b["basis"] == "card" for b in bounds) else "plan"}
    return out


def known(coverage: dict) -> int:
    return sum(coverage[state] for state in STATES)


def could_missing_change(plan: dict, hits: list, coverage: dict, wanted: int) -> str:
    """SPEC-ANSWER-15: `no`, `no_as_of_cards` or `yes`, worked out and never guessed.
    `hits` is the list shown, `wanted` how long it could be."""
    plan = full_plan(plan)
    if not coverage["map_complete"]:
        return "yes"
    if not any(coverage[state] for state in MISSING):
        return "no"
    worst, first = coverage["missing_bound"], _entries(plan, "words")[0]
    if plan["vector"] is not None:                         # the bound speaks of words alone
        return "yes"
    if worst is None or len(hits) < wanted or first["by"] == "value":
        return "yes"
    if first["by"] == "score_step":
        reaches = math.floor(div(worst["bound"], first["step"])) >= math.floor(div(hits[-1]["score"], first["step"]))
    else:
        reaches = worst["bound"] >= hits[-1]["score"]
    return "yes" if reaches else "no_as_of_cards" if worst["basis"] == "card" else "no"


# -------------------------------------------------------------- the text --

def serve_fetch(partitions: list, labels: list, hits: list, room: int) -> tuple:
    """SPEC-MSG-17: the passages a holder sends, and for each it does not send the reason.
    `labels` are those of the right that came with `fetch`, not those of the search."""
    held = {(p["partition"], d["key"]): d for p in partitions for d in p["documents"] if set(d["labels"]) <= set(labels)}
    sent, missing = [], []
    for hit in hits:
        document = held.get((hit["partition"], hit["key"]))
        passages = document["passages"] if document else []
        if document is None:
            why = "not_found"
        elif document["hash"] != hit["hash"]:
            why = "changed"
        elif hit["passage"] >= len(passages):
            why = "not_found"
        elif passages[hit["passage"]].get("text") is None:
            why = "no_text"
        elif len(passages[hit["passage"]]["text"].encode("utf-8")) > room:
            why = "no_room"
        else:
            text = passages[hit["passage"]]["text"]
            room -= len(text.encode("utf-8"))
            sent.append({**hit, "text": text})
            continue
        missing.append({"partition": hit["partition"], "key": hit["key"], "passage": hit["passage"], "reason": why})
    return sent, missing


def serve_erase(keys: list, kept: list, current: list, retained: list, handles: list) -> dict:
    """SPEC-RIGHTS-14: what a copy says about documents it was told to erase. `current` are the
    keys of the newest generation, `retained` and `handles` one list of keys for each older
    generation still stored and for each one still held open, `kept` those the law keeps."""
    out: dict = {"done": [], "kept": [], "pending": []}
    for key in keys:
        if key in kept:
            out["kept"].append({"key": key, "reason": "keep_until"})
        elif key in current:
            out["pending"].append({"key": key, "reason": "in_current_generation"})
        elif any(key in generation for generation in retained):
            out["pending"].append({"key": key, "reason": "in_retained_generation"})
        elif any(key in generation for generation in handles):
            out["pending"].append({"key": key, "reason": "in_open_handle"})
        else:
            out["done"].append(key)
    return out


# ----------------------------------------------------------------- a merger --

def merge(plan: dict, parts: list, covers: list | None = None) -> dict:
    """SPEC-MERGE-01: the first k of everything the children returned. `parts` are the
    answers of children, or only a coverage for a child that was silent. `covers` are
    the partitions the parent named to each child."""
    plan = full_plan(plan)
    if covers is not None:
        if len(parts) != len(covers):
            raise Refused("invalid", "not one answer, or silence, for each child that was asked")
        every = [p for cover in covers for p in cover]
        if len(set(every)) != len(every):
            raise Refused("invalid", "one partition was given to two children")
        for part, cover in zip(parts, covers):
            named = set(part.get("partitions", {})) | {m["partition"] for m in part["coverage"]["missing"]}
            if not named <= set(cover) or known(part["coverage"]) != len(cover):
                raise Refused("invalid", "a child answered for more or less than it was given")
    answers = [p for p in parts if "lists" in p]
    lists = []
    for channel in ["words"] * bool(plan["groups"] or plan["vector"] is None) + ["vectors"] * (plan["vector"] is not None):
        mine = [e for p in answers for e in p["lists"] if e["channel"] == channel]
        hits = [h for e in mine for h in e["hits"]]
        why = {code for e in mine for code in e["why_not_exact"]}
        groups: dict = {}
        for h in hits:
            groups.setdefault(identity(h), set()).add((h["group"], h["score"]))
        if any(len(g) > 1 for g in groups.values()):
            why.add("unlike_doubles")
        kinds = {e["merge"] for e in mine} or {"score"}
        if len(kinds) > 1:
            raise Refused("invalid", "lists of different classes do not join")
        lists.append({"channel": channel, "merge": kinds.pop(), "hits": first_k(plan, channel, hits),
                      "why_not_exact": sorted(why)})
    named = {p for e in lists for h in e["hits"] for p in [h["partition"], *h["also_at"]]}
    rows = {name: row for p in answers for name, row in p["partitions"].items() if name in named}
    coverage = merge_coverage([p["coverage"] for p in parts])
    return {"lists": lists, "partitions": rows, "coverage": coverage,
            "facets": [merge_facets(f, [p["facets"][i] for p in answers], over_of(coverage))
                       for i, f in enumerate(plan["facets"])]}


def to_message(plan: dict, joined: dict, sender: str, question: str) -> dict:
    """The joined answer as the message `answer`: partitions stand once, in a table, and
    a hit points into it by number (SPEC-ANSWER-04)."""
    named = {p for e in joined["lists"] for h in e["hits"] for p in [h["partition"], *h["also_at"]]}
    table = sorted(named, key=lambda p: p.encode("utf-8"))
    at = {name: i for i, name in enumerate(table)}
    lists = []
    for e in joined["lists"]:
        hits = [{**{k: v for k, v in h.items() if k != "partition"}, "p": at[h["partition"]],
                 "also_at": [at[p] for p in h["also_at"]]} for h in e["hits"]]
        lists.append({"channel": e["channel"], "merge": e["merge"], "exact": not e["why_not_exact"],
                      "why_not_exact": e["why_not_exact"], "hits": hits})
    return {"type": "answer", "protocol": PROTOCOL, "id": question, "plan_id": plan_id(plan), "from": sender,
            "lists": lists, "partitions": [joined["partitions"][name] for name in table],
            "facets": joined["facets"], "coverage": {"known": known(joined["coverage"]), **joined["coverage"]}}


def _rising(names: list) -> bool:
    """Each once, sorted by their UTF-8 bytes."""
    return names == sorted(set(names), key=lambda p: p.encode("utf-8"))


def check_answer(message: dict) -> None:
    """SPEC-ANSWER-19: what is wrong with an answer by itself, whoever reads it. A schema
    cannot say these. What needs the question stands in `check_answer_to`."""
    def no(reason: str) -> None:
        raise Refused("invalid", reason)

    coverage = message["coverage"]
    _check_coverage(coverage, no)
    names = [row["partition"] for row in message["partitions"]]
    if not _rising(names):
        no("the partitions are not in order, or one stands twice")
    if len(names) > coverage["answered"] + coverage["partial"]:
        no("more partitions with hits than answered")
    if set(names) & {row["partition"] for row in coverage["missing"] if row["state"] != "partial"}:
        no("a partition with hits is reported as missing")
    if coverage["answered"] and any(older(row["age_seconds"]) < older(coverage["oldest"]["age_seconds"])
                                    for row in message["partitions"]):
        no("a partition with hits is older than the oldest")
    for facet in message["facets"]:
        if facet["over"] != over_of(coverage):
            no("a facet does not say what its counts are over")
        rows = facet["counts"]
        if not all(_is(low, "integer") and _is(high, "integer") and low <= high for _, low, high in rows):
            no("a count has no least and most, or the least is above the most")
        if len({(isinstance(name, str), name) for name, _, _ in rows}) != len(rows):
            no("one value counted twice in a facet")
    if len({entry["channel"] for entry in message["lists"]}) != len(message["lists"]):
        no("two lists of one channel")
    for entry in message["lists"]:
        if entry["exact"] == bool(entry["why_not_exact"]):
            no("exact and its reasons do not agree")
        if {"rescored": "rescored", "rank": "ranks_only"}.get(entry["merge"]) not in (None, *entry["why_not_exact"]):
            no("a list of another merge class does not say so")
        seen = set()
        for hit in entry["hits"]:
            if entry["channel"] == "words" and not (hit["score"] >= 0 and is_binary32(hit["score"])) \
                    or entry["channel"] == "vectors" and not (_is(hit["score"], "integer") or is_binary32(hit["score"])):
                no("a score of another kind than its list's")
            if (hit["evidence"] is None) != (entry["channel"] == "vectors"):
                no("evidence belongs to the list of words, and only there")
            places = [hit["p"], *hit["also_at"]]
            if places[-1] >= len(names) or any(a >= b for a, b in zip(places, places[1:])):
                no("a hit names no partition, one twice, or not the first by its bytes")
            if hit["lines"] is not None and hit["lines"][0] > hit["lines"][1]:
                no("the last line stands before the first")
            if identity(hit) in seen:
                no("one result twice in a list")
            seen.add(identity(hit))


def _check_coverage(coverage: dict, no) -> None:
    """The report of an answer: numbers that no search can have produced."""
    if coverage["known"] != known(coverage):
        no("the coverage does not add up")
    if coverage["documents_covered"] > coverage["documents_known"]:
        no("more documents covered than known")
    if not coverage["answered"] and coverage["data_digest"] != "0" * 64:
        no("a digest of the data of parts, and no part answered")
    if not coverage["answered"] + coverage["partial"] and (coverage["documents_covered"] or coverage["oldest"]):
        no("documents covered or a copy's age, and no part answered")
    if coverage["answered"] and not coverage["oldest"]:
        no("parts answered, and the oldest is not named")
    rows, count = coverage["missing"], Counter(row["state"] for row in coverage["missing"])
    missing = sum(coverage[state] for state in MISSING)
    if len(rows) != min(MISSING_LIMIT, missing) or any(n > coverage[state] for state, n in count.items()):
        no("the missing parts do not add up")
    if not _rising([row["partition"] for row in rows]):
        no("the missing parts are not in order, or one stands twice")
    worst = coverage["missing_bound"]
    if bool(missing) != (worst is not None):
        no("a bound for missing parts, and none is missing, or the other way round")
    if any(row["bound"] > worst["bound"] or (row["basis"], worst["basis"]) == ("card", "plan") for row in rows):
        no("the bound over all missing parts is weaker than that of one of them")


def check_answer_to(message: dict, plan: dict, cover: list, fresh: dict, question: str | None = None) -> None:
    """SPEC-ANSWER-20: does this answer fit what was asked? For whoever sent the question:
    the asker, or a merger to each of its children. `check_answer` comes first. `question` is
    the `id` the question had; who sent the answer the model cannot see."""
    def no(reason: str) -> None:
        raise Refused("invalid", reason)

    plan, coverage = full_plan(plan), message["coverage"]
    if question is not None and message["id"] != question:
        no("the answer is to another question")
    if message["plan_id"] != plan_id(plan):
        no("the answer names another plan")
    names = [row["partition"] for row in message["partitions"]]
    spoken = {*names, *(row["partition"] for row in coverage["missing"])}
    if coverage["oldest"]:
        spoken.add(coverage["oldest"]["partition"])
    if coverage["known"] != len(cover) or not spoken <= set(cover):
        no("the answer speaks of more or less than it was asked to cover")
    least = score_bound(plan)
    if any(row["basis"] == "plan" and row["bound"] < least for row in [*coverage["missing"], coverage["missing_bound"]] if row):
        no("a bound said to be the plan's is lower than the plan's own")
    aged = [coverage["oldest"]] if fresh["kind"] == "max_age" and coverage["oldest"] else []    # also a part without a hit
    if any(freshness(fresh, row) != "answered" for row in [*message["partitions"], *aged]):
        no("a copy older than was asked for was searched")
    channels = ["words"] * bool(plan["groups"] or plan["vector"] is None) + ["vectors"] * (plan["vector"] is not None)
    if [entry["channel"] for entry in message["lists"]] != channels:
        no("not the lists the plan asks for")
    for entry in message["lists"]:
        _check_list(plan, entry, no)
    if [(f["value"], f["counted"]) for f in message["facets"]] != [(f["value"], f["counted"]) for f in plan["facets"]]:
        no("not the facets the plan asks for")
    for asked, facet in zip(plan["facets"], message["facets"]):
        rows = [row[0] for row in facet["counts"]]
        if rows != list(range(len(asked["ranges"]))) if asked["ranges"] is not None \
                else len(rows) > asked["most"] or not all(isinstance(name, str) for name in rows):
            no("a facet lists something else than was asked")


def _check_list(plan: dict, entry: dict, no) -> None:
    channel, hits, cap = entry["channel"], entry["hits"], plan["group_cap"]
    if entry["merge"] != "score":                          # no question of this version asks for another
        no("a list of another merge class than was asked for")
    values = sum(e["by"] == "value" for e in _entries(plan, channel))
    if len(hits) > plan["k"]:
        no("a list longer than k")
    if any(len(hit["order_values"]) != values for hit in hits):
        no("a hit has not one value for each value in the order")
    ranks = [rank_of(plan, channel, place_of(plan, channel, hit)) for hit in hits]
    if plan["after"] is not None:
        ranks.insert(0, rank_of(plan, channel, plan["after"]["place"]))
    if entry["merge"] != "rank" and any(a >= b for a, b in zip(ranks, ranks[1:])):
        no("the hits are not in the plan's order, or one stands before the cursor's place")
    shown = Counter(dict(map(tuple, plan["after"]["groups"])) if plan["after"] else {})
    for hit in hits:
        group = hit["group"]
        if cap is None and group is not None or cap is not None and cap["by"] == "document" and group != hit["key"]:
            no("a hit in a group the plan does not make")
        shown[group] += 1
        if cap is not None and group is not None and shown[group] > cap["most"]:
            no("more hits of one group than the cap allows")
        if channel == "words":
            _check_evidence(plan, hit["evidence"], no)


def _check_evidence(plan: dict, evidence: dict, no) -> None:
    """The counts speak of words and fields of this plan. That the score comes out of them is
    SPEC-ANSWER-07: there the hit falls and not the whole answer."""
    for part, rows in (("words", evidence["counts"]), ("title", evidence["title_counts"])):
        if len({(g, w) for g, w, _ in rows}) != len(rows):
            no("one word counted twice in the evidence")
        if any(g >= len(plan["groups"]) or w >= len(plan["groups"][g][part]) or n == 0 for g, w, n in rows):
            no("the evidence names a word the plan does not have, or one that was not found")
    needed = {plan["groups"][g]["words"][w]["field"] for g, w, _ in evidence["counts"]}
    if not needed <= set(evidence["lengths"]) or not set(evidence["lengths"]) <= set(plan["norms"]):
        no("the evidence lacks the length of a field, or names one the plan does not have")
    if bool(evidence["title_counts"]) != (evidence["title_length"] is not None):
        no("words of a title without its length, or the other way round")


def drop_refused(plan: dict, message: dict) -> None:
    """SPEC-ANSWER-07 and list B of SPEC-ANSWER-20: a hit of words whose score its own counts
    do not give, or whose score is above the plan's bound, falls alone, and the list says
    `score_refused`. `check_answer_to` comes first."""
    most = score_bound(plan)
    for entry in message["lists"]:
        if entry["channel"] != "words":
            continue
        kept = [hit for hit in entry["hits"]
                if hit["score"] <= most and score_from_evidence(plan, hit["evidence"]) == hit["score"]]
        if len(kept) < len(entry["hits"]):
            why = sorted({*entry["why_not_exact"], "score_refused"})
            entry.update(hits=kept, why_not_exact=why, exact=False)


def from_message(message: dict) -> dict:
    """The other way round from `to_message`: a child's answer as `merge` takes it."""
    names = [row["partition"] for row in message["partitions"]]
    lists = [{"channel": e["channel"], "merge": e["merge"], "why_not_exact": e["why_not_exact"],
              "hits": [{**{k: v for k, v in h.items() if k != "p"}, "partition": names[h["p"]],
                        "also_at": [names[p] for p in h["also_at"]]} for h in e["hits"]]} for e in message["lists"]]
    return {"lists": lists, "partitions": {row["partition"]: row for row in message["partitions"]},
            "facets": message["facets"], "coverage": {k: v for k, v in message["coverage"].items() if k != "known"}}


def join_children(plan: dict, covers: list, messages: list, fresh: dict, question: str | None = None) -> tuple:
    """SPEC-MERGE-16 and SPEC-MERGE-18: what a parent makes of what its children sent, which is
    bytes, or None for a child that was silent. A child whose answer breaks a rule loses its
    own part and no other. Returns the joined answer and, for each child, the state its
    partitions got, or None when its answer was taken."""
    if len(covers) != len(messages):
        raise Refused("invalid", "not one answer, or silence, for each child that was asked")
    parts, states = [], []
    for cover, data in zip(covers, messages):
        state = "late"
        if data is not None:
            try:
                message = check_message(data)
                if message["type"] == "refusal":
                    state = STATE_OF_REFUSAL[message["code"]]
                elif message["type"] == "answer":
                    check_answer_to(message, plan, cover, fresh, question)
                    drop_refused(plan, message)
                    state = None
                else:
                    state = "invalid"
            except Refused:
                state = "invalid"
        states.append(state)
        parts.append(from_message(message) if state is None else
                     {"coverage": merge_coverage([missing_part(p, state, score_bound(plan)) for p in cover])})
    return merge(plan, parts, covers), states


# ------------------------------------------------------- pages and the asker --

def finish(plan: dict, joined: dict, before: dict | None = None) -> dict:
    """SPEC-MERGE-07: the asker's own step for the list of words: drop what an earlier
    page has shown, then the second cap over the longer list, then cut. `before` is what
    the asker remembers of its earlier pages; it never travels."""
    plan = full_plan(plan)
    entry = joined["lists"][0]
    at_asker = plan["at_asker"] or {"show": plan["k"], "cap": None}
    shown = set(before["shown"]) if before else set()
    seen = dict(before["seen"]) if before else {}
    why, out, used = set(entry["why_not_exact"]), [], 0
    for hit in entry["hits"]:
        if len(out) == at_asker["show"]:
            break
        used += 1
        if identity(hit) in shown:
            why.add("repeat_dropped")
            continue
        if at_asker["cap"]:
            name = hit["hash"]
            if seen.get(name, 0) >= at_asker["cap"]["most"]:
                continue
            seen[name] = seen.get(name, 0) + 1
        out.append(hit)
        shown.add(identity(hit))
    if len(out) < at_asker["show"] and len(entry["hits"]) == plan["k"]:
        why.add("cap_ran_out")                             # the tree may hold more
    if has_moved(plan, joined):
        why.add("moved")
    return {"hits": out, "why_not_exact": sorted(why), "used": used, "remember": {"shown": shown, "seen": seen},
            "missing_could_change": "yes" if "score_refused" in why          # SPEC-ANSWER-15
            else could_missing_change(plan, out, joined["coverage"], at_asker["show"])}


def next_plan(plan: dict, page: dict, joined: dict, labels: list = ()) -> dict | None:
    """SPEC-MERGE-09: the plan of the next page, or None when this one read no hit: then the
    list has ended. The cursor holds the place of the last hit read, the groups used up so
    far, the digest of the data that answered and that of the asker's `labels`.
    SPEC-MERGE-17: more groups or bytes than a cursor holds, and there is no next page
    although the list goes on; the reason says which of the two."""
    if not page["used"]:
        return None
    whole = full_plan(plan)
    groups = {name: n for name, n in whole["after"]["groups"]} if whole["after"] else {}
    if whole["group_cap"]:
        for hit in joined["lists"][0]["hits"][:page["used"]]:
            if hit["group"] is not None:
                groups[hit["group"]] = groups.get(hit["group"], 0) + 1
    if len(groups) > CURSOR_GROUPS:
        raise Refused("too_expensive", "more groups were shown than a cursor holds")
    base = {**whole, "after": None}
    cursor = {"plan_id": plan_id(base), "place": place_of(whole, "words", joined["lists"][0]["hits"][page["used"] - 1]),
              "groups": [[g, groups[g]] for g in sorted(groups, key=lambda g: g.encode("utf-8"))],
              "data_digest": joined["coverage"]["data_digest"], "labels_digest": labels_digest(labels)}
    if cursor_bytes(cursor) > CURSOR_BYTES:
        raise Refused("too_expensive", "the groups shown take more bytes than a cursor holds")
    return {**base, "after": cursor}


def has_moved(plan: dict, joined: dict) -> bool:
    """SPEC-MERGE-10: another digest than the first page's: the page is marked `moved`."""
    return plan["after"] is not None and plan["after"]["data_digest"] != joined["coverage"]["data_digest"]
