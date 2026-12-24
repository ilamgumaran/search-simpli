#!/usr/bin/env python3
"""Answer a plan over a catalogue by the dullest walk there is (S9-T7).

The vision's tool T-13, its third part. Read every record, throw out, sort,
count. No index and no shortcut. It is written from parts 2, 4, 5 and 7 of the
draft specification (docs/vision/spec) and the sections "Records" and "The
declaration" of docs/vision/design/commerce.md, so that it can be compared with
another program that does the same.

ONE VALUE FOR EACH NAME (VQ-113). A record holds at most one value of a field.
A declaration with `many` is refused.

It answers plans with neither word groups nor a vector (SPEC-PLAN-09: every
document that passes, score 0): filters, order, one group cap, facets, `k` and
later pages. A plan with words, weights or vectors is refused.

What stands in for what the text asks of a whole system:

- The answer is that of one instance holding these records alone. `at_asker` is
  checked and then left to the asker (SPEC-PLAN-18).
- The key of a record is its `path`, one for each record, so the hash, the side
  and the passage never have to break a tie.
- The cursor in `cursor`, given back in the plan's `after`, is the walk's own
  form: the place (the order values and the key) and the groups shown. It has no
  `plan_id` and no digests, and it assumes that the asker read every hit.

No fraction is made anywhere. A number written with a point or an exponent is
read by its digits: it is the whole number it equals (SPEC-PLAN-17), or it is
kept as text.

Usage:
    python3 scripts/plain_walk.py CATALOGUE PLAN
CATALOGUE is in the form `scripts/gen_catalogue.py` writes, PLAN is one JSON
object. The answer is JSON on standard output. Exit 2 for what is refused.
"""
import json
import re
import sys
from pathlib import Path

# SPEC-DATA-07 and part 2, section 3: whole numbers end at 2^53 - 1.
LIMIT = 2 ** 53 - 1
# Part 2, section 3: the kinds, and those that are compared as numbers.
NUMBER_KINDS = ("whole", "decimal", "day", "instant")
KINDS = ("tag",) + NUMBER_KINDS + ("yes_no",)
# Part 4, section 5: the operators.
BOUND_OPERATORS = ("below", "above", "at_most", "at_least")
OPERATORS = ("is", "in", "not_in") + BOUND_OPERATORS + ("starts_with", "exists")
# Part 4, section 2: the fields of a plan.
PLAN_FIELDS = ("scoring", "collection", "fields_version", "analyzer", "cutter", "k", "k1", "norms", "groups",
               "title_part", "vector", "filters", "order", "group_cap", "at_asker", "facets",
               "counts_version", "after", "extra")
REQUIRED_FIELDS = ("scoring", "collection", "fields_version", "analyzer", "cutter", "k")
SCORING = "bm25-w1"
# The two spellings of the default of `k1`, 1.2 as binary32 (part 4, section 1).
DEFAULT_K1 = ("1.2", "1.2000000476837158")
# SPEC-MERGE-17.
CURSOR_GROUPS = 1000


class Refused(ValueError):
    """What the walk will not answer, with the specification's name for it."""

    def __init__(self, kind: str, message: str):
        super().__init__(f"{kind}: {message}")
        self.kind = kind


def invalid(message: str) -> Refused:
    return Refused("invalid", message)


# --- reading JSON without a fraction ----------------------------------------


class NotWhole(str):
    """A JSON number that is no whole number, kept as it was written."""


def number_of(text: str):
    """The whole number a JSON number with a point or an exponent equals
    (SPEC-PLAN-17: 1 and 1.0 are one value), or else its text."""
    sign, whole, part, power = re.fullmatch(r"(-?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?", text).groups()
    digits = int(whole + (part or ""))
    shift = int(power or "0") - len(part or "")
    if digits == 0:
        return 0
    if shift > 100 or -shift > len(whole + (part or "")):
        return NotWhole(text)
    if shift < 0:
        digits, rest = divmod(digits, 10 ** -shift)
        if rest:
            return NotWhole(text)
    else:
        digits *= 10 ** shift
    return -digits if sign else digits


def once_each(pairs: list) -> dict:
    """An object with a name twice would lose one of the two in silence."""
    out = dict(pairs)
    if len(out) != len(pairs):
        raise invalid("a name stands twice in one object")
    return out


def no_constant(text: str):
    raise invalid(f"{text} is no JSON number")


def read_json(text: str):
    try:
        return json.loads(text, parse_float=number_of, parse_constant=no_constant, object_pairs_hook=once_each)
    except Refused:
        raise
    except (ValueError, RecursionError) as fault:
        raise invalid(f"not JSON: {fault}")


# --- values -------------------------------------------------------------------


def is_whole(value) -> bool:
    return type(value) is int and -LIMIT <= value <= LIMIT


def is_text(value) -> bool:
    if type(value) is not str:
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def is_value(value) -> bool:
    return is_text(value) or type(value) is bool or is_whole(value)


def is_of_kind(value, kind: str) -> bool:
    if kind == "tag":
        return is_text(value)
    if kind == "yes_no":
        return type(value) is bool
    return is_whole(value)


def tag_bytes(text: str) -> bytes:
    """Part 2, section 3: a tag is compared by its bytes, nothing folded."""
    return text.encode("utf-8")


def same_value(held, asked) -> bool:
    """SPEC-PLAN-14: by the exact kind and value; the tag `1` is not the number 1."""
    if type(held) is not type(asked):
        return False
    if type(held) is str:
        return tag_bytes(held) == tag_bytes(asked)
    return held == asked


def name_of(value) -> str:
    """SPEC-PLAN-17: the name of a group, and of a counted value (SPEC-MERGE-15)."""
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is int:
        return str(value)
    return value


# --- the catalogue ------------------------------------------------------------


def check_declaration(declaration) -> dict:
    """Name to field, from the object of line 1 (commerce, "The declaration")."""
    if type(declaration) is not dict or type(declaration.get("fields")) is not list:
        raise invalid("the declaration is an object with a list of fields")
    fields = {}
    for field in declaration["fields"]:
        if type(field) is not dict or not is_text(field.get("name")) or field.get("type") not in KINDS:
            raise invalid("a field has a name and a type of part 2")
        if field.get("many"):
            raise invalid(f"field {field['name']}: one value for each name (VQ-113), no `many`")
        if field["type"] == "decimal" and not (is_whole(field.get("scale")) and field["scale"] >= 0):
            raise invalid(f"field {field['name']}: a decimal has its scale in the declaration")  # SPEC-DATA-07
        if field["name"] in fields:
            raise invalid(f"field {field['name']} is declared twice")
        fields[field["name"]] = field
    if sum(bool(field.get("group")) for field in fields.values()) > 1:
        raise invalid("two fields are declared as the group")
    return fields


def check_records(records: list, fields: dict) -> list:
    """(path, values) of each record. A missing value is a name left out."""
    out, seen = [], set()
    for record in records:
        if type(record) is not dict or record.get("op") != "put_record":
            raise invalid("every line below the declaration is a put_record")
        path, values = record.get("path"), record.get("values")
        if not is_text(path) or not path or type(values) is not dict:
            raise invalid("a record has a path and values")
        if path in seen:
            raise invalid(f"the path {path} stands twice")
        seen.add(path)
        for name, value in values.items():
            if name not in fields or not is_of_kind(value, fields[name]["type"]):
                raise invalid(f"record {path}: the value of {name} does not fit the declaration")
        out.append((path, values))
    return out


def read_catalogue(data: bytes) -> tuple:
    """(declaration, records) from the bytes of a file of JSON lines."""
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    if not lines:
        raise invalid("the catalogue is empty: line 1 is the declaration")
    try:
        texts = [line.decode("utf-8") for line in lines]
    except UnicodeDecodeError:
        raise invalid("the catalogue is not UTF-8")
    return read_json(texts[0]), [read_json(text) for text in texts[1:]]


# --- the plan -----------------------------------------------------------------


def check_members(thing, needed: tuple, allowed: tuple, what: str) -> None:
    """SPEC-PLAN-04: what is not defined is refused."""
    if type(thing) is not dict:
        raise invalid(f"{what} is an object")
    for name in needed:
        if name not in thing:
            raise invalid(f"{what} lacks {name}")
    for name in thing:
        if name not in needed + allowed:
            raise invalid(f"{what} has {name}, which is not defined")


def check_list(thing, fewest: int, most: int, what: str) -> list:
    if type(thing) is not list or not fewest <= len(thing) <= most:  # SPEC-PLAN-22
        raise invalid(f"{what} is a list of {fewest} to {most}")
    return thing


def check_count(thing, most: int, what: str) -> int:
    if type(thing) is not int or not 1 <= thing <= most:  # SPEC-PLAN-22
        raise invalid(f"{what} is a whole number from 1 to {most}")
    return thing


def kind_of(name, fields: dict) -> str:
    # The text does not say what a plan with an undeclared name gets; refused here.
    if type(name) is not str or name not in fields:
        raise invalid(f"the collection declares no value {name!r}")
    return fields[name]["type"]


def check_filter(one, fields: dict) -> dict:
    check_members(one, ("value", "op", "to"), (), "a filter")
    kind, op, to = kind_of(one["value"], fields), one["op"], one["to"]
    if op not in OPERATORS:
        raise invalid(f"no operator {op!r}")  # SPEC-PLAN-04
    if op == "is":
        if not is_value(to):
            raise invalid("`is` takes one value")
    elif op in ("in", "not_in"):
        if not all(is_value(item) for item in check_list(to, 1, 256, f"`to` of `{op}`")):
            raise invalid(f"`{op}` takes values")
    elif op in BOUND_OPERATORS:
        if kind not in NUMBER_KINDS or not is_whole(to):
            raise invalid(f"`{op}` takes a whole number and a value compared as a number")
    elif op == "starts_with":
        if kind != "tag" or not is_text(to) or not to:  # SPEC-PLAN-25
            raise invalid("`starts_with` takes a text that is not empty, of a tag")
    elif type(to) is not bool:
        raise invalid("`exists` takes true or false")
    return one


def check_step(step) -> None:
    """A step is above 0; its range is not written in the parts read."""
    if type(step) is int and step > 0:
        return
    if type(step) is NotWhole and not step.startswith("-"):
        return
    raise invalid("a step is a number above 0")


def check_order(order, fields: dict) -> list:
    """SPEC-PLAN-15 and SPEC-PLAN-16."""
    seen = []
    for entry in check_list(order, 1, 8, "order"):
        by = entry.get("by") if type(entry) is dict else None
        if by == "score":
            check_members(entry, ("by",), (), "an order by score")
        elif by == "score_step":
            check_members(entry, ("by", "step"), (), "an order by score_step")
            check_step(entry["step"])
        elif by == "value":
            check_members(entry, ("by", "name"), ("direction",), "an order by value")
            if kind_of(entry["name"], fields) in ("tag", "yes_no"):
                raise invalid("no order by a tag or a yes_no")  # SPEC-PLAN-16
            if entry.get("direction", "rising") not in ("rising", "falling"):
                raise invalid("a direction is rising or falling")
        else:
            raise invalid(f"no order by {by!r}")
        one = (by, entry.get("name"))
        if one in seen:
            raise invalid("an entry of the order stands twice")  # SPEC-PLAN-15
        seen.append(one)
    return order


def check_cap(cap, fields: dict):
    """SPEC-PLAN-17."""
    if cap is None:
        return None
    check_members(cap, ("by", "most"), (), "group_cap")
    check_count(cap["most"], 100, "`most` of group_cap")
    if cap["by"] != "document":
        kind_of(cap["by"], fields)
        if fields[cap["by"]].get("side"):
            raise invalid("group_cap is not by a side value")
    return cap


def check_facet(facet, fields: dict) -> dict:
    """SPEC-PLAN-19, 23, 24."""
    check_members(facet, ("value", "most", "counted", "adds_up"), ("own_filter", "ranges"), "a facet")
    kind = kind_of(facet["value"], fields)
    most = check_count(facet["most"], 1000, "`most` of a facet")
    if facet["counted"] not in ("documents", "groups"):
        raise invalid("a facet counts documents or groups")
    if facet["counted"] == "groups" and not any(field.get("group") for field in fields.values()):
        raise invalid("the collection declares no group to count")
    if type(facet["adds_up"]) is not bool:
        raise invalid("adds_up is true or false")
    if facet.get("own_filter", "counts") not in ("counts", "left_out"):
        raise invalid("own_filter is counts or left_out")
    ranges = facet.get("ranges")
    if ranges is None:
        return facet
    if kind in ("tag", "yes_no"):
        raise invalid("no ranges of a tag or a yes_no")  # SPEC-PLAN-24
    check_list(ranges, 0, 100, "ranges")
    if len(ranges) > most:
        raise invalid("more ranges than `most`")  # SPEC-PLAN-24
    for pair in ranges:
        low, high = check_list(pair, 2, 2, "a range")
        if not all(end is None or is_whole(end) for end in pair):
            raise invalid("the ends of a range are whole numbers or null")
        if low is None and high is None:
            raise invalid("a range open at both ends")  # SPEC-PLAN-24
        if low is not None and high is not None and low >= high:
            raise invalid("a range that holds nothing")  # SPEC-PLAN-24
    return facet


def check_cursor(cursor, order: list, cap) -> None:
    """SPEC-PLAN-21, as far as the walk's own cursor has what it speaks of."""
    check_members(cursor, ("place", "groups"), (), "a cursor")
    place = cursor["place"]
    check_members(place, ("order", "key"), (), "a place")
    if not is_text(place["key"]):
        raise invalid("the key of a place is a text")
    for entry, value in zip(order, check_list(place["order"], len(order), len(order), "the order values")):
        if entry["by"] == "value":
            if not (value is None or is_whole(value)):
                raise invalid("the place of a value is a whole number or null")
        elif not (is_whole(value) and value >= 0):
            raise invalid("the place of a score or a step is 0 or more")
    names = []
    for row in check_list(cursor["groups"], 0, CURSOR_GROUPS, "the groups of a cursor"):
        name, number = check_list(row, 2, 2, "a group of a cursor")
        if cap is None or not is_text(name) or name in names:
            raise invalid("the groups of the cursor do not fit the cap")
        check_count(number, cap["most"], "the number of a shown group")
        names.append(name)


def check_plan(plan, fields: dict) -> dict:
    """The plan with the defaults of part 4, section 2 written out (SPEC-PLAN-02)."""
    check_members(plan, REQUIRED_FIELDS, PLAN_FIELDS, "the plan")  # SPEC-PLAN-04
    if plan["scoring"] != SCORING:
        raise Refused("cannot_run_plan", f"no scoring {plan['scoring']!r}")  # SPEC-PLAN-05
    # SPEC-PLAN-06 cannot be checked: the file names no collection and no version.
    if not is_text(plan["collection"]) or not 1 <= len(plan["collection"]) <= 128:
        raise invalid("collection is a name of 1 to 128 characters")
    if not all(is_text(plan[name]) and plan[name] for name in ("analyzer", "cutter")):
        raise invalid("analyzer and cutter are names")
    if type(plan["fields_version"]) is not int or plan["fields_version"] < 1:
        raise invalid("fields_version is a whole number from 1")
    check_count(plan["k"], 1000, "k")  # SPEC-PLAN-07

    k1 = plan.get("k1")
    if ("k1" in plan and not (type(k1) is NotWhole and k1 in DEFAULT_K1)) or plan.get("norms", {}) != {} \
            or plan.get("groups", []) != [] or plan.get("title_part") is not None or plan.get("vector") is not None:
        raise Refused("not_in_this_walk", "a plan with words, weights or a vector")
    if plan.get("counts_version") is not None and not is_text(plan["counts_version"]):
        raise invalid("counts_version is a name")
    at_asker = plan.get("at_asker")
    if at_asker is not None:  # SPEC-PLAN-18: checked, and left to the asker
        check_members(at_asker, ("show",), ("cap",), "at_asker")
        check_count(at_asker["show"], plan["k"], "`show`")
        if at_asker.get("cap") is not None:
            check_members(at_asker["cap"], ("by", "most"), (), "the cap at the asker")
            if at_asker["cap"]["by"] != "hash":
                raise invalid("the cap at the asker is by hash")
            check_count(at_asker["cap"]["most"], 100, "`most` of the cap at the asker")

    out = {"k": plan["k"]}
    out["filters"] = [check_filter(one, fields) for one in check_list(plan.get("filters", []), 0, 32, "filters")]
    out["order"] = check_order(plan.get("order", [{"by": "score"}]), fields)
    out["group_cap"] = check_cap(plan.get("group_cap"), fields)
    out["facets"] = [check_facet(one, fields) for one in check_list(plan.get("facets", []), 0, 16, "facets")]
    out["after"] = plan.get("after")
    if out["after"] is not None:
        check_cursor(out["after"], out["order"], out["group_cap"])
    return out


# --- the walk -----------------------------------------------------------------


def holds(one: dict, values: dict) -> bool:
    """Does one filter hold for one document? SPEC-PLAN-14, SPEC-PLAN-25."""
    name, op, to = one["value"], one["op"], one["to"]
    if name not in values:
        return op == "exists" and to is False  # SPEC-PLAN-14: a missing value fails all else
    held = values[name]
    if op == "exists":
        return to
    if op == "is":
        return same_value(held, to)
    if op == "in":
        return any(same_value(held, item) for item in to)
    if op == "not_in":
        return not any(same_value(held, item) for item in to)
    if op == "below":
        return held < to
    if op == "above":
        return held > to
    if op == "at_most":
        return held <= to
    if op == "at_least":
        return held >= to
    return tag_bytes(held).startswith(tag_bytes(to))  # SPEC-PLAN-25


def passes(filters: list, values: dict) -> bool:
    return all(holds(one, values) for one in filters)  # SPEC-PLAN-14


def place_of(order: list, values: dict) -> list:
    """The order values of one document; a score and a step are 0 (SPEC-PLAN-09)."""
    return [values.get(entry["name"]) if entry["by"] == "value" else 0 for entry in order]


def rank(order: list, place: list, key: str) -> tuple:
    """Where a place stands, as something to sort by (SPEC-MERGE-02)."""
    parts = []
    for entry, value in zip(order, place):
        if value is None:
            parts.append((1, 0))  # without a value: after all that have one, either way
        elif entry["by"] != "value" or entry.get("direction") == "falling":
            parts.append((0, -value))  # a score and a step: highest first
        else:
            parts.append((0, value))
    # The score that the rule adds is 0 for all; then the key by its bytes, rising.
    return (parts, key.encode("utf-8"))


def group_of(cap: dict, path: str, values: dict):
    """The group of a hit under the cap, or None (SPEC-PLAN-17)."""
    if cap["by"] == "document":
        return path
    if cap["by"] not in values:
        return None  # in no group, never held back
    return name_of(values[cap["by"]])


def page(plan: dict, records: list) -> dict:
    """The hits and the cursor. `plan` is checked, `records` are (path, values)."""
    order, cap, after = plan["order"], plan["group_cap"], plan["after"]
    found = []
    for path, values in records:  # SPEC-PLAN-09: each document that passes, once
        if passes(plan["filters"], values):
            place = place_of(order, values)
            found.append((rank(order, place, path), path, values, place))
    found.sort(key=lambda item: item[0])

    start = None if after is None else rank(order, after["place"]["order"], after["place"]["key"])
    shown = dict(after["groups"]) if after is not None else {}  # SPEC-MERGE-09
    hits, last = [], None
    for at, path, values, place in found:  # SPEC-MERGE-04: walk down, then cut at k
        if len(hits) == plan["k"]:
            break
        if start is not None and not at > start:
            continue  # SPEC-MERGE-09: strictly after the place
        group = None if cap is None else group_of(cap, path, values)
        if group is not None:
            if shown.get(group, 0) >= cap["most"]:
                continue
            shown[group] = shown.get(group, 0) + 1
        hits.append(path)
        last = {"order": place, "key": path}

    if last is None:
        return {"hits": hits, "cursor": None}  # SPEC-MERGE-09: no hit, the list has ended
    if len(shown) > CURSOR_GROUPS:  # SPEC-MERGE-17
        return {"hits": hits, "cursor": None, "cursor_ended": f"the list goes on: over {CURSOR_GROUPS} groups"}
    groups = [[name, shown[name]] for name in sorted(shown, key=lambda name: name.encode("utf-8"))]
    return {"hits": hits, "cursor": {"place": last, "groups": groups}}


def counted(facet: dict, group_field, documents: list) -> int:
    """SPEC-PLAN-19: how many documents, or how many groups among them."""
    if facet["counted"] == "documents":
        return len(documents)
    # A document without the group's value is in no group (SPEC-PLAN-17).
    return len({name_of(values[group_field]) for values in documents if group_field in values})


def count_facet(facet: dict, filters: list, group_field, records: list) -> dict:
    """One facet, over every document that passes: the cap, `k` and the page
    have no say (SPEC-PLAN-23)."""
    name = facet["value"]
    if facet.get("own_filter", "counts") == "left_out":
        filters = [one for one in filters if one["value"] != name]  # SPEC-PLAN-23
    documents = [values for _, values in records if passes(filters, values) and name in values]
    ranges, others = facet.get("ranges"), 0
    if ranges is not None:  # SPEC-PLAN-24: every range, in the plan's order, also with 0
        rows = []
        for number, (low, high) in enumerate(ranges):
            inside = [values for values in documents
                      if (low is None or values[name] >= low) and (high is None or values[name] < high)]
            rows.append([number, counted(facet, group_field, inside)])
    else:
        by_name = {}
        for values in documents:
            by_name.setdefault(name_of(values[name]), []).append(values)  # SPEC-MERGE-15: once each
        rows = [[value, counted(facet, group_field, of_it)] for value, of_it in by_name.items()]
        rows = [row for row in rows if row[1] > 0]
        # The most frequent first; the text names no tie rule: here by the name's bytes.
        rows.sort(key=lambda row: (-row[1], row[0].encode("utf-8")))
        if len(rows) > facet["most"]:
            others = rows[facet["most"]][1]  # no value left out has more than this
            rows = rows[:facet["most"]]
    return {"value": name, "counted": facet["counted"], "rows": rows, "others_at_most": others}


def answer(declaration: dict, records: list, plan: dict) -> dict:
    """What one instance holding these records answers to this plan."""
    fields = check_declaration(declaration)
    records = check_records(records, fields)
    plan = check_plan(plan, fields)
    group_field = next((name for name, field in fields.items() if field.get("group")), None)
    found = page(plan, records)
    out = {"hits": found.pop("hits"),
           "facets": [count_facet(facet, plan["filters"], group_field, records) for facet in plan["facets"]]}
    out.update(found)
    return out


# --- a maker of plans ---------------------------------------------------------

# Taken in turn, so that a run of plans uses each of them.
MADE_ORDERS = (
    None,
    (("score",),),
    (("price", "rising"),),
    (("price", "falling"),),
    (("stock", None),),
    (("stock", "falling"),),
    (("date", "rising"),),
    (("date", "falling"),),
    (("score_step",), ("price", None)),
    (("price", None), ("date", "falling")),
    (("date", None), ("score",)),
    (("score_step",), ("stock", "falling"), ("price", "rising")),
    (("stock", "rising"), ("date", "rising"), ("price", "falling"), ("score",)),
)
MADE_CAPS = (None, ("product", 1), ("product", 2), ("brand", 1), None, ("colour", 3), ("document", 1),
             ("size", 2), ("date", 1))


def make_plans(records: list, seed: int, count: int = 6) -> list:
    """`count` plans for the small catalogue of these records, by whole-number
    draws from `seed`, as the catalogue's maker draws. Same seed, same plans."""
    scripts = str(Path(__file__).resolve().parent)
    if scripts not in sys.path:
        sys.path.append(scripts)
    import gen_catalogue

    draw = gen_catalogue.Draw(seed)
    fields = {field["name"]: field for field in gen_catalogue.DECLARATION["fields"]}
    columns = {name: [one["values"][name] for one in records if name in one["values"]] for name in fields}

    def held(name: str):
        """A value the catalogue holds (a common one more often), or a stand-in."""
        if columns[name]:
            return columns[name][draw.below(len(columns[name]))]
        return "none" if fields[name]["type"] == "tag" else 0

    def make_filter(op: str) -> dict:
        if op in BOUND_OPERATORS:
            names = [name for name in fields if fields[name]["type"] in NUMBER_KINDS]
        elif op == "starts_with":
            names = [name for name in fields if fields[name]["type"] == "tag"]
        else:
            names = list(fields)
        name = names[draw.below(len(names))]
        if op == "exists":
            to = draw.percent(50)
        elif op in ("in", "not_in"):
            to = [held(name) for _ in range(draw.between(1, 4))]
        elif op == "starts_with":
            text = held(name) or "a"
            to = text[:draw.between(1, len(text))]
        else:
            to = held(name)
            if op != "is" and draw.percent(30):
                to = max(-LIMIT, min(LIMIT, to + draw.between(-1, 1)))
        return {"value": name, "op": op, "to": to}

    def make_order(shape) -> list:
        out = []
        for part in shape:
            if part[0] == "score":
                out.append({"by": "score"})
            elif part[0] == "score_step":
                out.append({"by": "score_step", "step": draw.between(1, 3)})
            else:
                entry = {"by": "value", "name": part[0]}
                if part[1] is not None:
                    entry["direction"] = part[1]
                out.append(entry)
        return out

    def make_facet(number: int) -> dict:
        name = list(fields)[number % len(fields)]
        facet = {"value": name, "most": draw.between(1, 6) if draw.percent(60) else 1000,
                 "counted": "groups" if draw.percent(40) else "documents", "adds_up": draw.percent(50)}
        if draw.percent(50):
            facet["own_filter"] = "left_out" if draw.percent(70) else "counts"
        if fields[name]["type"] in NUMBER_KINDS and draw.percent(60):
            low, high = sorted((held(name), held(name)))
            high = min(LIMIT, high + 1) if low == high else high
            low = max(-LIMIT, high - 1) if low == high else low
            facet["ranges"] = [[None, low], [low, high], [high, None], [low, None]][:draw.between(1, 4)]
            facet["most"] = max(facet["most"], len(facet["ranges"]))
        return facet

    plans = []
    for index in range(count):
        number = seed * count + index
        plan = {"scoring": SCORING, "collection": "shop", "fields_version": 1, "analyzer": "analyzer-v2",
                "cutter": "record-v1", "k": draw.between(1, 12) if draw.percent(75) else 1000}
        if number % 7:
            filters = [make_filter(OPERATORS[number % len(OPERATORS)])]
            while draw.percent(30) and len(filters) < 3:
                filters.append(make_filter(OPERATORS[draw.below(len(OPERATORS))]))
            plan["filters"] = filters
        order = MADE_ORDERS[number % len(MADE_ORDERS)]
        if order is not None:
            plan["order"] = make_order(order)
        cap = MADE_CAPS[(number // 2) % len(MADE_CAPS)]
        if cap is not None:
            plan["group_cap"] = {"by": cap[0], "most": cap[1]}
        if number % 3:
            facets = [make_facet(number)]
            if plan.get("filters") and draw.percent(50):
                # A facet on a filtered value, so that `own_filter` has work.
                facets.append(make_facet(list(fields).index(plan["filters"][0]["value"])))
            plan["facets"] = facets
        plans.append(plan)
    return plans


# --- the command line ---------------------------------------------------------


def main(argv=None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    if len(arguments) != 2 or any(one.startswith("-") for one in arguments):
        print("usage: plain_walk.py CATALOGUE PLAN", file=sys.stderr)
        return 2
    try:
        declaration, records = read_catalogue(Path(arguments[0]).read_bytes())
        plan = read_json(Path(arguments[1]).read_text(encoding="utf-8"))
        out = answer(declaration, records, plan)
    except (ValueError, OSError) as refusal:
        print(f"plain_walk: {refusal}", file=sys.stderr)
        return 2
    sys.stdout.buffer.write((json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
