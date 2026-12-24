#!/usr/bin/env python3
"""Answer a plan over a catalogue by the dullest walk there is (S9-T7).

The vision's tool T-13, its third part. Read every record, throw out, sort,
count. No index and no shortcut. It is written from parts 2, 4, 5 and 7 of the
draft specification (docs/vision/spec) and the sections "Records" and "The
declaration" of docs/vision/design/commerce.md, so that it can be compared with
another program that does the same. After the first comparison with the
specification's model it was changed where it had misread the text; the exact
forms are those of spec/schemas/search.schema.json (the Report of
docs/tasks/S9-T7.md lists each change).

ONE VALUE FOR EACH NAME (VQ-113). A record holds at most one value of a field.
A declaration with `many` is refused.

The limits of size, depth and half surrogates (SPEC-MSG-03 and 04) are a
message's: the walk asks them of its plan file, though inside a `search` a plan
stands one level down.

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

A number of JSON is read as part 8 says (SPEC-MSG-05): the binary64 number
nearest to what is written. Where that is whole, it is the whole number; else
the text is kept. Only the reader (`number_of`, `binary32_units`) touches a
fraction: what the walk compares, sorts and counts is whole numbers and texts.

Usage:
    python3 scripts/plain_walk.py CATALOGUE PLAN
CATALOGUE is in the form `scripts/gen_catalogue.py` writes, PLAN is one JSON
object. The answer is JSON on standard output. Exit 2 for what is refused.
"""
import json
import re
import struct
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
# A binary32 number is a whole count of 2^-149; so are these (see `binary32_units`).
UNIT_BITS = 149
# The default of `k1`, 1.2 as binary32: 10066330 / 2^23.
DEFAULT_K1_UNITS = 10066330 * 2 ** (UNIT_BITS - 23)
# SPEC-MERGE-17.
CURSOR_GROUPS = 1000
# SPEC-MSG-03: the largest message, and how deep a value may stand (the top is 0).
MESSAGE_BYTES = 1 << 20
NESTING = 32


class Refused(ValueError):
    """What the walk will not answer, with the specification's name for it."""

    def __init__(self, kind: str, message: str):
        super().__init__(f"{kind}: {message}")
        self.kind = kind


def invalid(message: str) -> Refused:
    return Refused("invalid", message)


def cannot(message: str) -> Refused:
    """Well formed, and this collection cannot carry it out (V-PLAN-032, 035, 040)."""
    return Refused("cannot_run_plan", message)


# --- reading JSON -------------------------------------------------------------


class NotWhole(str):
    """A JSON number whose value is not whole, kept as it was written."""


def number_of(text: str):
    """SPEC-MSG-05: the value of a number is the binary64 number nearest to what
    is written, ties to even. A whole value is that whole number (7, 7.0 and
    70e-1 are one), at most 2^53 - 1 either way; else the text is kept."""
    value = float(text)
    if value in (float("inf"), float("-inf")):
        raise invalid("a number too large for binary64")  # SPEC-MSG-02
    if not value.is_integer():
        return NotWhole(text)
    if abs(int(value)) > LIMIT:
        raise invalid("a whole number beyond 2^53 - 1")  # SPEC-MSG-05
    return int(value)


def binary32_units(number):
    """SPEC-MSG-06: a number is a binary32 number only if the binary64 number
    nearest to it is one. It is then given as a whole count of 2^-149, and
    otherwise as None."""
    value = float(number)
    try:
        held = struct.unpack("<f", struct.pack("<f", value))[0]
    except OverflowError:
        return None
    if held != value:
        return None
    top, bottom = value.as_integer_ratio()
    return top * (2 ** UNIT_BITS // bottom)


def once_each(pairs: list) -> dict:
    """An object with a name twice would lose one of the two in silence."""
    out = dict(pairs)
    if len(out) != len(pairs):
        raise invalid("a name stands twice in one object")
    return out


def no_constant(text: str):
    raise invalid(f"{text} is no JSON number")


def parse_json(text: str):
    """Strict JSON (SPEC-MSG-02 and 05), without the limits of a message."""
    try:
        return json.loads(text, parse_float=number_of, parse_int=number_of, parse_constant=no_constant,
                          object_pairs_hook=once_each)
    except Refused:
        raise
    except (ValueError, RecursionError) as fault:
        raise invalid(f"not JSON: {fault}")


def check_nested(value, depth: int) -> None:
    """SPEC-MSG-03 and 04, wherever a value or a name stands, also in `extra`."""
    if depth > NESTING:
        raise invalid("nested deeper than 32")
    if type(value) is str and not is_text(value):
        raise invalid("half of a surrogate pair")
    if type(value) is dict:
        for name, member in value.items():
            check_nested(name, depth + 1)
            check_nested(member, depth + 1)
    elif type(value) is list:
        for member in value:
            check_nested(member, depth + 1)


def read_json(text: str):
    """The text of a message or plan, read as part 8 says."""
    if len(text.encode("utf-8", "surrogatepass")) > MESSAGE_BYTES:  # before it is read as JSON
        raise invalid("over 1,048,576 bytes")
    value = parse_json(text)
    check_nested(value, 0)
    return value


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
    return parse_json(texts[0]), [parse_json(text) for text in texts[1:]]  # a catalogue is no message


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


def is_name(thing, most: int) -> bool:
    """A text of 1 to `most` characters (the exact form, search.schema.json)."""
    return is_text(thing) and 1 <= len(thing) <= most


def kind_of(name, fields: dict) -> str:
    if type(name) is not str or not re.fullmatch(r"[a-z][a-z0-9_.-]{0,63}", name):
        raise invalid(f"{name!r} is no name of a value")
    if name not in fields:
        raise cannot(f"the collection declares no value {name}")  # V-PLAN-032, V-PLAN-042
    return fields[name]["type"]


def check_filter(one, fields: dict) -> dict:
    check_members(one, ("value", "op", "to"), (), "a filter")
    kind, op, to = kind_of(one["value"], fields), one["op"], one["to"]
    if op not in OPERATORS:
        raise invalid(f"no operator {op!r}")  # SPEC-PLAN-04
    if op == "exists":
        if type(to) is not bool:
            raise invalid("`exists` takes true or false")
        return one
    items = check_list(to, 1, 256, f"`to` of `{op}`") if op in ("in", "not_in") else [to]
    if not all(is_value(item) and (type(item) is not str or len(item) <= 1024) for item in items):
        raise invalid(f"`to` of `{op}` is no value")
    if op in BOUND_OPERATORS:
        if not is_whole(to):
            raise invalid(f"`{op}` takes a whole number")
        if kind not in NUMBER_KINDS:
            raise cannot(f"a {kind} is not compared as a number")  # V-PLAN-036
    elif op == "starts_with":
        if not is_text(to) or not to:  # SPEC-PLAN-25
            raise invalid("`starts_with` takes a text that is not empty")
        if kind != "tag":
            raise cannot("`starts_with` is for a tag")  # SPEC-PLAN-25, V-PLAN-069
    elif not all(is_of_kind(item, kind) for item in items):
        raise cannot(f"{one['value']} is a {kind}")  # SPEC-PLAN-14, V-PLAN-035
    return one


def check_step(step) -> None:
    """A binary32 number (SPEC-MSG-06) from 2^-10 to 2^20 (the exact form)."""
    units = binary32_units(step) if type(step) in (int, NotWhole) else None
    if units is None or not 2 ** (UNIT_BITS - 10) <= units <= 2 ** (UNIT_BITS + 20):
        raise invalid("a step is a binary32 number from 2^-10 to 2^20")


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
                raise cannot("no order by a tag or a yes_no")  # SPEC-PLAN-16, V-PLAN-040
            # "rising by default" (SPEC-PLAN-15); the exact form's words for it.
            if entry.get("direction", "ascending") not in ("ascending", "descending"):
                raise invalid("a direction is ascending or descending")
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
            raise cannot("group_cap is not by a side value")  # V-PLAN-049
    return cap


def check_facet(facet, fields: dict) -> dict:
    """SPEC-PLAN-19, 23, 24."""
    check_members(facet, ("value", "most", "counted", "adds_up"), ("own_filter", "ranges"), "a facet")
    kind = kind_of(facet["value"], fields)
    most = check_count(facet["most"], 1000, "`most` of a facet")
    if facet["counted"] not in ("documents", "groups"):
        raise invalid("a facet counts documents or groups")
    if type(facet["adds_up"]) is not bool:
        raise invalid("adds_up is true or false")
    if facet.get("own_filter", "counts") not in ("counts", "left_out"):
        raise invalid("own_filter is counts or left_out")
    ranges = facet.get("ranges")
    if ranges is None:
        return facet
    check_list(ranges, 1, 100, "ranges")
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
    if kind in ("tag", "yes_no"):
        raise cannot("no ranges of a tag or a yes_no")  # SPEC-PLAN-24, V-PLAN-056
    return facet


def check_cursor(cursor, order: list, cap) -> None:
    """SPEC-PLAN-21, as far as the walk's own cursor has what it speaks of."""
    check_members(cursor, ("place", "groups"), (), "a cursor")
    place = cursor["place"]
    check_members(place, ("order", "key"), (), "a place")
    if not is_name(place["key"], 1024):
        raise invalid("the key of a place is a text")
    entries = entries_of(order)
    for entry, value in zip(entries, check_list(place["order"], len(entries), len(entries), "the order values")):
        if entry["by"] == "value":
            if not (value is None or is_whole(value)):
                raise invalid("the place of a value is a whole number or null")
        elif entry["by"] == "score":
            units = binary32_units(value) if type(value) in (int, NotWhole) else None
            if units is None or units < 0:
                raise invalid("the place of a score is a binary32 number of 0 or more")
        elif not (is_whole(value) and value >= 0):
            raise invalid("the place of a step is a whole number of 0 or more")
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
    # Form before scope, for the members the question of scope names; what stands inside them is not looked at.
    for name, kinds in (("groups", (list,)), ("norms", (dict,)), ("title_part", (dict, type(None))),
                        ("vector", (dict, type(None)))):
        if name in plan and type(plan[name]) not in kinds:
            raise invalid(f"{name} has not the form of the plan's schema")
    scoring = plan["scoring"]
    if type(scoring) is not str or not re.fullmatch(r"[a-z][a-z0-9.-]{0,63}", scoring):
        raise invalid("scoring is a name with a version")
    if scoring != SCORING:
        raise cannot(f"no scoring {scoring}")  # SPEC-PLAN-05
    # SPEC-PLAN-06 cannot be checked: the file names no collection and no version.
    if not all(is_name(plan[name], 128) for name in ("collection", "analyzer", "cutter")):
        raise invalid("collection, analyzer and cutter are names of 1 to 128 characters")
    if not is_whole(plan["fields_version"]) or plan["fields_version"] < 1:
        raise invalid("fields_version is a whole number from 1")
    if type(plan.get("extra", {})) is not dict:
        raise invalid("extra is an object")
    check_count(plan["k"], 1000, "k")  # SPEC-PLAN-07

    k1_units = DEFAULT_K1_UNITS
    if "k1" in plan:
        k1_units = binary32_units(plan["k1"]) if type(plan["k1"]) in (int, NotWhole) else None
        if k1_units is None:
            raise invalid("k1 is a binary32 number")  # SPEC-MSG-06: `1.2` is none
        if k1_units != 0 and not 2 ** (UNIT_BITS - 20) <= k1_units <= 2 ** (UNIT_BITS + 4):
            raise invalid("k1 is 0, or from 2^-20 to 16")  # the plan's schema
    if k1_units != DEFAULT_K1_UNITS or plan.get("norms", {}) != {} \
            or plan.get("groups", []) != [] or plan.get("title_part") is not None or plan.get("vector") is not None:
        raise Refused("not_in_this_walk", "a plan with words, weights or a vector")
    if plan.get("counts_version") is not None and not is_name(plan["counts_version"], 128):
        raise invalid("counts_version is a name")
    at_asker = plan.get("at_asker")
    if at_asker is not None:  # SPEC-PLAN-18: checked, and left to the asker
        check_members(at_asker, ("show", "cap"), (), "at_asker")
        check_count(at_asker["show"], plan["k"], "`show`")
        if at_asker["cap"] is not None:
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


def entries_of(order: list) -> list:
    """The plan's order, and the score after it when the plan does not name it:
    it stands in the comparing and in the cursor's place (SPEC-MERGE-02)."""
    return order if any(entry["by"] == "score" for entry in order) else order + [{"by": "score"}]


def place_of(order: list, values: dict) -> list:
    """The order values of one document; a score and a step are 0 (SPEC-PLAN-09)."""
    return [values.get(entry["name"]) if entry["by"] == "value" else 0 for entry in entries_of(order)]


def rank(order: list, place: list, key: str) -> tuple:
    """Where a place stands, as something to sort by (SPEC-MERGE-02)."""
    parts = []
    for entry, value in zip(entries_of(order), place):
        if value is None:
            parts.append((1, 0))  # without a value: after all that have one, either way
        elif entry["by"] != "value" or entry.get("direction") == "descending":
            parts.append((0, -value))  # a score and a step: highest first
        else:
            parts.append((0, value))
    # Then the key by its bytes, rising.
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

    start = None
    if after is not None:
        # A score of a place is compared as its count of 2^-149; the walk's own scores are all 0.
        place = [binary32_units(value) if entry["by"] == "score" else value
                 for entry, value in zip(entries_of(order), after["place"]["order"])]
        start = rank(order, place, after["place"]["key"])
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


def counted(facet: dict, cap, documents: list) -> int:
    """SPEC-PLAN-19: how many documents, or how many groups among them. The groups
    are those of the plan's cap; a document in no group, and every document of a
    plan without a cap, counts by itself (V-TREE-040)."""
    if facet["counted"] == "documents":
        return len(documents)
    units = set()
    for path, values in documents:
        group = None if cap is None else group_of(cap, path, values)
        units.add((True, path) if group is None else (False, group))
    return len(units)


def count_facet(facet: dict, filters: list, cap, records: list) -> dict:
    """One facet, over every document that passes: the cap, `k` and the page
    have no say (SPEC-PLAN-23)."""
    name = facet["value"]
    if facet.get("own_filter", "counts") == "left_out":
        filters = [one for one in filters if one["value"] != name]  # SPEC-PLAN-23
    documents = [(path, values) for path, values in records if passes(filters, values) and name in values]
    ranges, others = facet.get("ranges"), 0
    if ranges is not None:  # SPEC-PLAN-24: every range, in the plan's order, also with 0
        rows = []
        for number, (low, high) in enumerate(ranges):
            inside = [(path, values) for path, values in documents
                      if (low is None or values[name] >= low) and (high is None or values[name] < high)]
            rows.append([number, counted(facet, cap, inside)])
    else:
        by_name = {}
        for path, values in documents:
            by_name.setdefault(name_of(values[name]), []).append((path, values))  # SPEC-MERGE-15: once each
        rows = [[value, counted(facet, cap, of_it)] for value, of_it in by_name.items()]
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
    found = page(plan, records)
    out = {"hits": found.pop("hits"),
           "facets": [count_facet(facet, plan["filters"], plan["group_cap"], records) for facet in plan["facets"]]}
    out.update(found)
    return out


# --- a maker of plans ---------------------------------------------------------

# Taken in turn, so that a run of plans uses each of them.
MADE_ORDERS = (
    None,
    (("score",),),
    (("price", "ascending"),),
    (("price", "descending"),),
    (("stock", None),),
    (("stock", "descending"),),
    (("date", "ascending"),),
    (("date", "descending"),),
    (("score_step",), ("price", None)),
    (("price", None), ("date", "descending")),
    (("date", None), ("score",)),
    (("score_step",), ("stock", "descending"), ("price", "ascending")),
    (("stock", "ascending"), ("date", "ascending"), ("price", "descending"), ("score",)),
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
        plan = read_json(Path(arguments[1]).read_bytes().decode("utf-8"))  # the bytes as they are
        out = answer(declaration, records, plan)
    except (ValueError, OSError) as refusal:
        print(f"plain_walk: {refusal}", file=sys.stderr)
        return 2
    sys.stdout.buffer.write((json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
