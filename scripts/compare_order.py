"""The order report and the fields that may differ, for `compare_answers.py`
(S9-T11, the vision's T-02; ruling 9). It imports nothing from that script.

`set_aside` blanks the value of each named JSON field of an answer;
`order_report` says, for answers that still differ, which places changed and
each pair that changed order, with both scores as numbers and as f32 bits and
their distance in units in the last place, pairs of one file apart from pairs
of two. `answers` is `{"A": ..., "B": ...}`, each with `items`: key to bytes.
"""

from __future__ import annotations

import json
import re
import struct
from typing import NamedTuple

# ------------------------------------------------- fields that may differ ----

_SPACE = re.compile(r"[ \t\r\n]*")


def field_spans(text: str, names) -> list[tuple[int, int]]:
    """Where the values of the fields in `names` stand in one JSON document,
    also inside the text block of an MCP tool result."""
    decoder, spans = json.JSONDecoder(), []

    def skip(i: int) -> int:
        return _SPACE.match(text, i).end()

    def walk(i: int, path: tuple) -> int:
        i = skip(i)
        if text[i] in "{[":
            table = text[i] == "{"
            i = skip(i + 1)
            while text[i] not in "}]":
                step = "[]"
                if table:
                    step, i = json.decoder.scanstring(text, i + 1)
                    i = skip(skip(i) + 1)
                if table and step in names:
                    end = decoder.raw_decode(text, i)[1]
                    spans.append((i, end))
                else:
                    end = walk(i, path + (step,))
                i = skip(end)
                if text[i] == ",":
                    i = skip(i + 1)
            return i + 1
        if text[i] == '"' and path == ("result", "content", "[]", "text"):
            inner, end = json.decoder.scanstring(text, i + 1)
            if inner[:1] in ("{", "["):
                at = string_offsets(text, i, end)
                spans.extend((at[s], at[e]) for s, e in field_spans(inner, names))
            return end
        return decoder.raw_decode(text, i)[1]

    walk(0, ())
    return spans


def string_offsets(text: str, start: int, end: int) -> list[int]:
    """For the JSON string literal text[start:end]: where each decoded
    character begins, and where the closing quote stands."""
    at, p = [], start + 1
    while p < end - 1:
        at.append(p)
        if text[p] != "\\":
            p += 1
        elif text[p + 1] != "u":
            p += 2
        else:
            pair = 0xD800 <= int(text[p + 2:p + 6], 16) < 0xDC00 and text[p + 6:p + 8] == "\\u" \
                and 0xDC00 <= int(text[p + 8:p + 12], 16) < 0xE000
            p += 12 if pair else 6
    at.append(p)
    return at


def set_aside(value: bytes, names) -> bytes:
    """The answer with the value of every field in `names` replaced by a mark;
    every other byte as it was. An answer that is not JSON stays whole."""
    if not names:
        return value
    text = value.decode("utf-8", "surrogateescape")
    body, mark, rest = text.partition("\n--stderr--\n")
    if body.lstrip()[:1] not in ("{", "["):
        return value
    try:
        spans = field_spans(body, set(names))
    except (ValueError, IndexError):
        return value
    for start, end in sorted(spans, reverse=True):
        body = body[:start] + "<may differ>" + body[end:]
    return (body + mark + rest).encode("utf-8", "surrogateescape")


def differs(answers: dict, key: str, names) -> bool:
    a, b = (answers[n].items.get(key) for n in ("A", "B"))
    return a is None or b is None or set_aside(a, names) != set_aside(b, names)


# ----------------------------------------------------------- order report ----


class Hit(NamedTuple):
    ident: object
    file: tuple
    label: str
    score: float


def float_bits(score: float) -> int:
    return struct.unpack(">I", struct.pack(">f", score))[0]


def ulps(x: float, y: float) -> int:
    """The distance of two f32 scores in units in the last place."""
    def place(bits: int) -> int:
        return -(bits & 0x7FFFFFFF) if bits & 0x80000000 else bits
    return abs(place(float_bits(x)) - place(float_bits(y)))


def hits_of(value: bytes) -> list[Hit] | None:
    """The ranked list an answer holds, or None where it holds none."""
    try:
        doc = json.loads(value.decode("utf-8").partition("\n--stderr--\n")[0])
        doc = doc.get("result", doc)
        doc = doc.get("structuredContent", doc)
        rows = next(doc[k] for k in ("results", "hits", "evidence") if k in doc)
        hits = []
        for row in rows:
            where = row.get("citation") or row
            # BM25 where the row has it: in `content` `score` is the fused rank's
            ranking = row.get("ranking") or {}
            if "lexical_score" in row:
                score = row["lexical_score"]
            elif ranking.get("lexical") and "filename" not in ranking:
                score = ranking["lexical"]["score"]
            else:
                score = row["score"]
            file = (row.get("root_id"), where["path"])
            lines = (where.get("start_line"), where.get("end_line"))
            label = f"{file[0] + ':' if file[0] else ''}{file[1]}:{lines[0]}-{lines[1]}"
            hits.append(Hit(row.get("chunk_id") or file + lines, file, label, float(score)))
        return hits
    except (ValueError, KeyError, TypeError, AttributeError, StopIteration):
        return None


def number(score: float) -> str:
    return f"{score!r} 0x{float_bits(score):08x}"


def order_of(old: list[Hit], new: list[Hit]) -> dict[str, list]:
    """What changed between two ranked lists. Places count from 1; `old` scores
    are those of the first build."""
    was = {h.ident: (i, h) for i, h in enumerate(old, 1)}
    now = {h.ident: (i, h) for i, h in enumerate(new, 1)}
    places = [i + 1 for i in range(max(len(old), len(new)))
              if i >= len(old) or i >= len(new) or old[i].ident != new[i].ident
              or float_bits(old[i].score) != float_bits(new[i].score)]
    found = {"places": places, "one file": [], "two files": [], "moved": [], "one list only": []}

    def pair(kind: str, x: Hit, y: Hit, x2: Hit, y2: Hit, at: str) -> None:
        found[kind].append(f"{at} {x.label} and {y.label}; old {number(x.score)} | {number(y.score)}, "
                           f"{ulps(x.score, y.score)} ulp; new {number(x2.score)} | {number(y2.score)}, "
                           f"{ulps(x2.score, y2.score)} ulp")

    both = [h for h in old if h.ident in now]
    for n, x in enumerate(both):
        for y in both[n + 1:]:
            if now[x.ident][0] > now[y.ident][0]:
                pair("one file" if x.file == y.file else "two files", x, y, now[x.ident][1], now[y.ident][1],
                     f"places {was[x.ident][0]},{was[y.ident][0]} -> {now[x.ident][0]},{now[y.ident][0]}:")
    gone = [h for h in old if h.ident not in now]
    come = [h for h in new if h.ident not in was]
    for x in list(gone):  # another passage of the same file took its place in the list
        y = next((h for h in come if h.file == x.file), None)
        if y:
            gone.remove(x)
            come.remove(y)
            found["one file"].append(f"place {was[x.ident][0]} -> {now[y.ident][0]}: {x.label} replaced by {y.label}; "
                                     f"old {number(x.score)}; new {number(y.score)}; {ulps(x.score, y.score)} ulp")
    for x in both:
        y = now[x.ident][1]
        if float_bits(x.score) != float_bits(y.score):
            found["moved"].append(f"place {was[x.ident][0]} -> {now[x.ident][0]}: {x.label}; old {number(x.score)}; "
                                  f"new {number(y.score)}; {ulps(x.score, y.score)} ulp")
    found["one list only"] = [f"old place {was[h.ident][0]}: {h.label} {number(h.score)}" for h in gone] \
        + [f"new place {now[h.ident][0]}: {h.label} {number(h.score)}" for h in come]
    return found


def order_report(answers: dict, may_differ, private, out) -> None:
    rows: dict[str, list[str]] = {"one file": [], "two files": [], "moved": [], "one list only": []}
    places, unlisted, agree, held = [], [], 0, []
    for key, old in answers["A"].items.items():
        if not differs(answers, key, may_differ):
            continue
        a, b = hits_of(old), hits_of(answers["B"].items.get(key, b""))
        found = order_of(a, b) if a is not None and b is not None else None
        if key in private:
            held.append(key + (": order or scores changed" if found and found["places"] else ": differs"))
        elif found is None:
            unlisted.append(key)
        elif not found["places"]:
            agree += 1
        else:
            places.append(f"{key}: places {', '.join(map(str, found['places']))}")
            for kind in rows:
                rows[kind] += [f"{key}: {line}" for line in found[kind]]
    print("order report: A is old, B is new; scores are f32; ulp is the distance in units in the last place", file=out)
    print("`cli query` in content gives the fused score only: its distances there are not BM25's", file=out)
    for title, lines in (("places changed", places), ("pairs of one file", rows["one file"]),
                         ("pairs of two files", rows["two files"]), ("scores that moved", rows["moved"]),
                         ("in one list only", rows["one list only"]),
                         ("differing answers with no ranked list on both sides", unlisted),
                         ("held-out answers, rows withheld", held)):
        print(f"{title}: {len(lines)}", file=out)
        for line in lines:
            print(f"  {line}", file=out)
    print(f"differing answers whose lists agree in order and scores: {agree}", file=out)
