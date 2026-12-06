#!/usr/bin/env python3
"""The cases of the local-context judged set and the writer of its fixtures (S7-T1, plan "local context retrieval").

Each case is written here once, by hand: the question as a person would type it,
the request a competent caller would send, and the answer as *parts*. A part is
one thing a good answer must cite; it lists one or more acceptable line ranges
(an alternative). A range is given by an anchor, a piece of text that occurs on
exactly one line of its file, and an optional end anchor (the first line at or
after the start holding its text); the line numbers are computed from the
generated folder (`scripts/gen_local_context_corpus.py`), never typed. For the
two large files the anchors are found by streaming the generator's lines, never by
holding the file. `tests/test_local_context_cases.py` checks every committed range
against a freshly written folder.

The set has eleven families (`FAMILY_COUNTS`, 58 cases). Cases of a family
are added one family at a time; `WRITTEN_FAMILIES` names the ones that exist. The split
is a rule, not a choice: within each family the cases are ordered by the sha256 of
their id and the last two are `held_out`.

Usage:

    python3 scripts/local_context_cases.py --write
        # writes fixtures/local-context/cases.json and case-digests.json
    python3 scripts/local_context_cases.py --check
        # exit 1 when either file differs from what this script writes
    python3 scripts/local_context_cases.py --freeze
        # rewrites only case-digests.json; run it only to change the yardstick on
        # purpose, and list every changed case in the task's Report
"""

from __future__ import annotations

import calendar
import hashlib
import json
import sys
import unicodedata
from pathlib import Path
from typing import Dict, Iterator, List

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gen_local_context_corpus as gen  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = ROOT / "fixtures" / "local-context" / "cases.json"
DIGESTS_PATH = ROOT / "fixtures" / "local-context" / "case-digests.json"

SCHEMA = "local-context-cases-v1"
DIGEST_SCHEMA = "local-context-case-digests-v1"
CASE_KEYS = ["id", "family", "split", "question", "request", "parts", "navigation", "must_not_cite", "coverage",
             "negative"]
REQUEST_OPS = ("search", "find", "scan", "profile", "folder_profile", "list_files")
SCOPE_KEYS = ("file", "path_prefix", "kind", "mtime_from", "mtime_to")
WHY = ("unreadable", "too_large", "not_text", "no_time")

FAMILIES = {
    "one-file": "a question about one named file; the same words also occur in a sibling, which must not be cited",
    "path-prefix": "a fact stated in both club/ and home/ with different values; the scope names one",
    "kind": "asks for a file by what it is (table, log, structured data, source, prose)",
    "time-range": "changed between two dates: files inside, outside, and with no time",
    "name-vs-body": "the file name fits the question, the text does not state the fact, or states the opposite",
    "literal": "a code, an error string with punctuation, an amount, part of a word",
    "multi-source": "two facts, in two sections of one file or in two files; the minimum spans together are under 2,000 bytes",
    "incomplete": "the answer is only in an unreadable file, the over-cap log or the not-text file",
    "negative": "nothing in the folder answers; every key word of the query is absent from every file",
    "large-file": "the first, middle and last sentinel of the 11 MiB log, and the edge sentinel of the 3 MiB log",
    "two-scripts": "a Tamil-named file asked for in Tamil or in Latin letters, and an English-named file with a Tamil passage",
}
FAMILY_COUNTS = {"one-file": 6, "path-prefix": 6, "kind": 5, "time-range": 5, "name-vs-body": 6, "literal": 5,
                 "multi-source": 6, "incomplete": 5, "negative": 5, "large-file": 4, "two-scripts": 5}
WRITTEN_FAMILIES = tuple(FAMILIES)
HELD_OUT_PER_FAMILY = 2


def A(path, anchor, keys=None, end=None):
    """One acceptable range: an anchor (text found on exactly one line, or a 1-based line number), the keys the
    lines must hold, and an optional end anchor."""
    return {"path": path, "anchor": anchor, "end": end, "keys": keys}


def C(cid, question, query, parts, scope=None, op="search", navigation=(), must_not_cite=(), coverage=None,
      negative=False):
    return {"id": cid, "family": cid.rsplit("-", 1)[0], "question": question,
            "request": {"op": op, "query": query, "scope": dict(scope or {})},
            "parts": [list(part) for part in parts], "navigation": list(navigation),
            "must_not_cite": list(must_not_cite), "coverage": coverage or {"status": "complete", "files": []},
            "negative": negative}


T = gen.tamil_path
N = unicodedata.normalize

_DEFINED: List[dict] = [
    # ------------------------------------------------------------ one-file
    C("one-file-01", "What did the March committee decide to buy for the pontoon gate?", "pontoon gate latch",
      [[A("club/committee/minutes-2026-03.md", "The latch on the pontoon gate", ["pontoon gate", "stainless latch"],
          end="Proposed Hallam Pryor")]],
      scope={"file": "club/committee/minutes-2026-03.md"},
      must_not_cite=["club/committee/minutes-2026-04.md"]),
    C("one-file-02", "When was the winch cable replaced on the slipway this year?", "winch cable replaced",
      [[A("club/maintenance/slipway-log.md", "winch cable replaced", ["winch cable replaced", "12 mm"])]],
      scope={"file": "club/maintenance/slipway-log.md"},
      must_not_cite=["club/maintenance/slipway-log-2025.md"]),
    C("one-file-03", "When is lifejacket check day this year?", "lifejacket check day",
      [[A("club/safety/notices/notice-lifejacket-check.txt", "will check lifejackets on Saturday",
          ["18 april", "10:00"])]],
      scope={"file": "club/safety/notices/notice-lifejacket-check.txt"},
      must_not_cite=["club/safety/notices/notice-lifejacket-check-2025.txt"]),
    C("one-file-04", "Which port does the live booking server listen on?", "booking server port",
      [[A("club/config/server.yaml", "port: 8443", ["port: 8443"])]],
      scope={"file": "club/config/server.yaml"},
      must_not_cite=["club/config/server.staging.yaml"]),
    C("one-file-05", "Which day is the Year 6 trip?", "trip date packed lunch",
      [[A("home/notes/school-trip-letter-year6.md", "Trip date: Tuesday 9 June", ["tuesday 9 june"])]],
      scope={"file": "home/notes/school-trip-letter-year6.md"},
      must_not_cite=["home/notes/school-trip-letter-year4.md"]),
    C("one-file-06", "Which berth does Hallam Pryor have this year?", "Hallam Pryor berth",
      [[A("club/members/members-2026.csv", "M0114,Hallam Pryor", ["hallam pryor", "b12"])]],
      scope={"file": "club/members/members-2026.csv"},
      must_not_cite=["club/members/members-2025.csv"]),

    # ------------------------------------------------------------ two-scripts
    # 01: the file is named in composed form (NFC) and asked for in composed form.
    C("two-scripts-01", N("NFC", "கொள்ளு ரசம் செய்முறை எங்கே?"), N("NFC", "கொள்ளு ரசம்"),
      [[A(T("rasam"), "# " + N("NFC", "கொள்ளு ரசம்"), [N("NFC", "கொள்ளு ரசம்"), N("NFC", "புளி")],
          end=N("NFC", "3. கடைசியில்"))]]),
    # 02: the file is named in decomposed form (NFD); the question is typed in composed form (NFC).
    C("two-scripts-02", N("NFC", "கோழி குழம்பு செய்முறை எங்கே?"), N("NFC", "கோழி குழம்பு"),
      [[A(T("kuzhambu"), "# " + N("NFC", "கோழி குழம்பு"), [N("NFC", "கோழி குழம்பு"), N("NFC", "வெங்காயம்")],
          end=N("NFC", "3. மிளகாய் தூள்"))]]),
    # 03: the Tamil-named grocery list, asked for in Latin letters; no file holds these Latin words.
    C("two-scripts-03", "maligai pattiyal enga irukku?", "maligai pattiyal",
      [[A(T("grocery"), N("NFC", "மளிகை பட்டியல்"), [N("NFC", "மளிகை"), N("NFC", "பட்டியல்")],
          end=N("NFC", "மிளகாய் தூள்"))]]),
    # 04 and 05: English-named files with a passage in Tamil.
    C("two-scripts-04", N("NFC", "பாட்டி எப்போது வருகிறார்?"), N("NFC", "பாட்டி வருகிறார்"),
      [[A("home/notes/grandmother-visit.md", N("NFC", "பாட்டி வெள்ளிக்கிழமை வருகிறார்"),
          [N("NFC", "வெள்ளிக்கிழமை"), N("NFC", "வருகிறார்")])]]),
    C("two-scripts-05", N("NFC", "அடுத்த கூட்டம் எப்போது?"), N("NFC", "அடுத்த கூட்டம்"),
      [[A("club/committee/minutes-2026-05.md", N("NFC", "செயலாளர் குறிப்பு"),
          [N("NFC", "அடுத்த கூட்டம்"), N("NFC", "ஜூன்")])]]),
]


def E(y, m, d, h=0, mi=0, sec=0) -> int:
    """Seconds since the epoch of a UTC date, for a time window."""
    return calendar.timegm((y, m, d, h, mi, sec))


def incomplete(*files):
    return {"status": "incomplete", "files": [dict(path=p, why=w, keys=list(k)) for p, w, k in files]}


BOOK = gen.LARGE_BOOKING
SENS = gen.LARGE_SENSOR
M03 = "club/committee/minutes-2026-03.md"
M04 = "club/committee/minutes-2026-04.md"
RP = "club/events/regatta-plan-2026.md"

_DEFINED += [
    # ------------------------------------------------------------ path-prefix
    C("path-prefix-01", "When was the boiler last serviced at the club?", "boiler serviced",
      [[A("club/clubhouse/boiler.md", "Serviced on 10 February 2026", ["serviced", "10 february 2026"])]],
      scope={"path_prefix": "club/"}, must_not_cite=["home/house/boiler.md"]),
    C("path-prefix-02", "What is the door code at the house?", "door code",
      [[A("home/house/keys.md", "has the code 6350", ["6350"])]],
      scope={"path_prefix": "home/"}, must_not_cite=["club/clubhouse/keys.md"]),
    C("path-prefix-03", "When does the club's insurance renew?", "insurance renews",
      [[A("club/finance/insurance.md", "renews on 1 March", ["1 march"])]],
      scope={"path_prefix": "club/"}, must_not_cite=["home/money/insurance.md"]),
    C("path-prefix-04", "Who do I call in an emergency at home?", "emergency call",
      [[A("home/house/emergency.md", "call Kavin's brother", ["mahesh", "01632 960266"])]],
      scope={"path_prefix": "home/"}, must_not_cite=["club/clubhouse/emergency.md"]),
    C("path-prefix-05", "What is the clubhouse wifi password?", "wifi password",
      [[A("club/clubhouse/wifi.txt", "Wifi password", ["anchorline47"])]],
      scope={"path_prefix": "club/"}, must_not_cite=["home/house/wifi.txt"]),
    C("path-prefix-06", "What is our home electricity tariff?", "electricity tariff",
      [[A("home/house/utilities.md", "electricity tariff", ["31 pence", "lantern energy"])]],
      scope={"path_prefix": "home/"}, must_not_cite=["club/clubhouse/utilities.md"]),

    # ------------------------------------------------------------ kind
    C("kind-01", "In the fuel price table, what did diesel cost on 1 March 2026?", "diesel 2026-03-01",
      [[A("club/finance/fuel-prices-2026.csv", "2026-03-01,diesel", ["diesel", "171"])]],
      scope={"kind": "table"}, must_not_cite=["club/finance/fuel-price-note.txt"]),
    C("kind-02", "Which log line shows the payment timeout for booking BK-940512?", "BK-940512 timeout",
      [[A("club/logs/web/error-2026-05.log", "gateway timeout", ["timeout", "bk-940512"])]],
      scope={"kind": "log"}, must_not_cite=["club/maintenance/incident-note.md"]),
    C("kind-03", "In the booking settings, what are the hoist hours?", "hoist hours",
      [[A("club/web/config/booking.json", "hoist_hours", ["hoist_hours", "17"])]],
      scope={"kind": "structured"}, must_not_cite=["club/maintenance/hoist-booking.txt"]),
    C("kind-04", "Where in the code are the free slots worked out?", "free slots",
      [[A("club/web/src/booking.py", "def free_slots", ["free_slots"])]],
      scope={"kind": "source"}, must_not_cite=["club/events/slots-note.txt"]),
    C("kind-05", "Which note says when Arun's dentist appointment is in July?", "dentist appointment July",
      [[A("home/notes/dentist-note.txt", "dentist appointment", ["dentist appointment", "8 july"])]],
      scope={"kind": "prose"}, must_not_cite=["home/lists/appointments.tsv"]),

    # ------------------------------------------------------------ time-range
    C("time-range-01", "Which note about the pump seal changed in May 2026?", "pump seal",
      [[A("club/maintenance/fuel-pump-2026.md", "pump seal", ["pump seal", "14 may 2026"])]],
      scope={"mtime_from": E(2026, 5, 1), "mtime_to": E(2026, 5, 31, 23, 59, 59)},
      must_not_cite=["club/maintenance/fuel-pump-2025.md"],
      coverage=incomplete(("club/maintenance/old-fuel-log.txt", "no_time", ["pump seal"]))),
    C("time-range-02", "What did the ladder inspection on pontoon B find, in files changed between 1 August and 30 September 2026?",
      "ladder inspection pontoon",
      [[A("club/safety/ladder-inspection-2026.md", "had its inspection", ["inspection", "3 september 2026"])]],
      scope={"mtime_from": E(2026, 8, 1), "mtime_to": E(2026, 9, 30, 23, 59, 59)},
      must_not_cite=["club/safety/ladder-inspection-2025.md"],
      coverage=incomplete(("club/safety/notices/notice-09-ladder.txt", "no_time", ["ladder", "inspection"]))),
    C("time-range-03", "What do we know about the spare hoist strop, in files changed in October 2026?", "hoist strop",
      [[A("club/maintenance/hoist-strop-2026.md", "spare hoist strop", ["hoist strop", "20 october 2026"])]],
      scope={"mtime_from": E(2026, 10, 1), "mtime_to": E(2026, 10, 31, 23, 59, 59)},
      must_not_cite=["club/maintenance/hoist-strop-2025.md"],
      coverage=incomplete(("club/NOTES", "no_time", ["hoist strop"]))),
    C("time-range-04", "When was the wasp nest removed, in files changed in June 2026?", "wasp nest",
      [[A("home/house/wasp-nest-2026.md", "wasp nest in the loft", ["wasp nest", "21 june 2026"])]],
      scope={"mtime_from": E(2026, 6, 1), "mtime_to": E(2026, 6, 30, 23, 59, 59)},
      must_not_cite=["home/house/wasp-nest-2025.md"]),
    C("time-range-05", "Which note about the tent in the blue bag changed between 15 July and 15 August 2026?", "tent blue bag",
      [[A("home/notes/camping-2026.md", "tent in the blue bag", ["tent", "blue bag", "2 august 2026"])]],
      scope={"mtime_from": E(2026, 7, 15), "mtime_to": E(2026, 8, 15, 23, 59, 59)},
      must_not_cite=["home/notes/camping-2025.md"],
      coverage=incomplete(("home/notes/loft-boxes.txt", "no_time", ["tent", "blue bag"]))),

    # ------------------------------------------------------------ name-vs-body
    # three where the text does not state the fact: no evidence, the file is navigation
    C("name-vs-body-01", "What is the club's budget for 2027?", "budget 2027", [],
      navigation=["club/finance/budget-2027.md"], negative=True),
    C("name-vs-body-02", "What is the balance of the holiday fund?", "holiday fund balance", [],
      navigation=["home/money/holiday-fund-balance.txt"], negative=True),
    C("name-vs-body-03", "When is the hoist service date?", "hoist service date", [],
      navigation=["club/maintenance/hoist-service-date.md"], negative=True),
    # three where the text says the opposite of what the name suggests: the passage is the evidence
    C("name-vs-body-04", "Is the slipway open?", "slipway open",
      [[A("club/safety/slipway-open.txt", "closed until further notice", ["closed", "cracked"])]],
      navigation=["club/safety/slipway-open.txt"]),
    C("name-vs-body-05", "Is the dishwasher guarantee still valid?", "dishwasher guarantee valid",
      [[A("home/house/dishwasher-guarantee-valid.md", "Guarantee expired", ["expired", "3 march 2026"])]],
      navigation=["home/house/dishwasher-guarantee-valid.md"]),
    C("name-vs-body-06", "Are the pontoon lights working?", "pontoon lights working",
      [[A("club/maintenance/pontoon-lights-working.md", "Two of the four lights", ["out", "electrician"])]],
      navigation=["club/maintenance/pontoon-lights-working.md"]),

    # ------------------------------------------------------------ literal
    C("literal-01", "What is the number on the hoist certificate?", "LH/2026-0417/B",
      [[A("club/maintenance/hoist-certificate.txt", "LH/2026-0417/B", ["lh/2026-0417/b"])]],
      op="scan", must_not_cite=["club/maintenance/certificate-draft.txt"]),
    C("literal-02", "What does the booking page show when a card is refused?", "[BK-ERR:4012]",
      [[A("club/web/known-errors.md", "[BK-ERR:4012]", ["[bk-err:4012]"])]],
      op="scan", must_not_cite=["club/web/support-note.md"]),
    C("literal-03", "How much was the Harbour Trust grant?", "£1,250.00",
      [[A("club/finance/grant-letter.txt", "£1,250.00", ["£1,250.00"])]],
      op="scan", must_not_cite=["club/finance/grant-note.txt"]),
    C("literal-04", "Which line talks about unrigging?", "rigging",
      [[A("club/events/regatta-2026.md", "Unrigging", ["unrigging"])]], op="scan"),
    C("literal-05", "Which schema version does the tide config use?", "tidetab-2.3.1-rc.2",
      [[A("club/web/config/tides.toml", "schema", ["tidetab-2.3.1-rc.2"])]], op="scan"),

    # ------------------------------------------------------------ multi-source
    C("multi-source-01", "What did the March committee agree about the pontoon gate latch, and what was the bank balance?",
      "pontoon gate latch bank balance",
      [[A(M03, "The latch on the pontoon gate", ["pontoon gate", "stainless latch"], end="Proposed Hallam Pryor")],
       [A(M03, "Balance at the bank", ["8,412"])]]),
    C("multi-source-02", "What is the hinge pin quote for the pontoon gate, and what do the regatta marshals need?",
      "hinge pin quote regatta marshals",
      [[A(M04, "hinge pin", ["hinge pin", "85 pounds"], end="Ferris Boatyard quoted")],
       [A(M04, "Marshals are needed", ["first saturday in july"])]]),
    C("multi-source-03", "When does the regatta start and what does a cake cost at teas?", "regatta start gun teas cake",
      [[A(RP, "The start gun fires", ["11:00"])], [A(RP, "Teas are served", ["12:30", "2 pounds"])]]),
    C("multi-source-04", "When is lifejacket check day and what is the clubhouse door code?", "lifejacket check door code",
      [[A("club/safety/notices/notice-lifejacket-check.txt", "will check lifejackets on Saturday", ["18 april"])],
       [A("club/clubhouse/keys.md", "door code", ["4172"])]]),
    C("multi-source-05", "What is the full membership fee and when does the club insurance renew?",
      "membership fee insurance renews",
      [[A("club/finance/fees-2026.md", "Full member", ["180 pounds"])],
       [A("club/finance/insurance.md", "renews", ["1 march"])]]),
    C("multi-source-06", "What does the Year 4 trip cost and when is the boiler next due for service?",
      "trip cost boiler next service",
      [[A("home/notes/school-trip-letter-year4.md", "The cost is 12 pounds", ["12 pounds"])],
       [A("home/house/boiler.md", "next service due", ["september 2027"])]]),

    # ------------------------------------------------------------ incomplete
    C("incomplete-01", "How much was moved to the slipway account in March, and under what cheque code?",
      "slipway account cheque code", [], navigation=["club/finance/treasurer-private.md"],
      coverage=incomplete(("club/finance/treasurer-private.md", "unreadable", ["rf-7719", "6,400"]))),
    C("incomplete-02", "What is the quote code for the clinic appointment on 19 May?", "clinic appointment quote code", [],
      navigation=["home/health/clinic-letter.txt"],
      coverage=incomplete(("home/health/clinic-letter.txt", "unreadable", ["hc-3382"]))),
    C("incomplete-03", "Which change ref recorded berth A07 going to the cadet fleet?", "berth A07 cadet fleet change ref", [],
      navigation=[BOOK], coverage=incomplete((BOOK, "too_large", ["cr-2026-0231", "cadet fleet"]))),
    C("incomplete-04", "Which change ref recorded guest berth G2 being withdrawn?", "guest berth G2 withdrawn change ref", [],
      navigation=[BOOK], coverage=incomplete((BOOK, "too_large", ["cr-2026-0788", "chain failed inspection"]))),
    C("incomplete-05", "What is the slipway gate code written in the photo file?", "slipway gate code", [],
      navigation=["club/photos/slipway.bin"],
      coverage=incomplete(("club/photos/slipway.bin", "not_text", ["slipway-gate-code 5521"]))),

    # ------------------------------------------------------------ negative
    C("negative-01", "Is there a sauna at the clubhouse?", "sauna steam", [], negative=True),
    C("negative-02", "What is the club's rule on drones?", "drone quadcopter", [], negative=True),
    C("negative-03", "Who won the croquet tournament?", "croquet tournament", [], negative=True),
    C("negative-04", "What is the speed limit for jet skis?", "jetski watercraft", [], negative=True),
    C("negative-05", "Which violin grade did Nila pass?", "violin grade", [], negative=True),

    # ------------------------------------------------------------ large-file
    C("large-file-01", "What change ref recorded the booking counter being reset at the start of the year?", "CR-2026-0001",
      [[A(BOOK, "CR-2026-0001", ["cr-2026-0001", "reset"])]], scope={"file": BOOK}, op="scan"),
    C("large-file-02", "What change ref recorded berth C22 being double booked for the regatta weekend?", "CR-2026-0517",
      [[A(BOOK, "CR-2026-0517", ["cr-2026-0517", "c22"])]], scope={"file": BOOK}, op="scan"),
    C("large-file-03", "What change ref recorded the booking page closing for the winter?", "CR-2026-0999",
      [[A(BOOK, "CR-2026-0999", ["cr-2026-0999", "closed"])]], scope={"file": BOOK}, op="scan"),
    C("large-file-04", "Which sensor note records probe 2 reading 212 cm at low water?", "PS-0731",
      [[A(SENS, "PS-0731", ["ps-0731", "212 cm"])]], scope={"file": SENS}, op="scan"),
]

CASES: List[dict] = sorted(_DEFINED, key=lambda c: list(FAMILIES).index(c["family"]))

# What the tests check beyond a case's own fields: for name-vs-body, words the file's text must not hold
# (the fact's keys, or the value its name suggests).
NAME_VS_BODY_ABSENT = {
    "name-vs-body-01": ["pounds"], "name-vs-body-02": ["pounds"], "name-vs-body-03": ["2026", "2027"],
    "name-vs-body-04": ["open"], "name-vs-body-05": ["valid"], "name-vs-body-06": ["working"],
}

# For two-scripts: which form the query's first word is typed in, and which form the
# named file's own name is written in (the tests check both against the strings above).
TAMIL_QUERY_FORM = {"two-scripts-01": "NFC", "two-scripts-02": "NFC"}


# ---------------------------------------------------------------------------
# Lines: the same rules as the 181's script (written here again; the sets stay independent).
# ---------------------------------------------------------------------------

def split_lines(text: str) -> List[str]:
    """1-based lines: split at \\n, a trailing \\r dropped, a final line without a terminator counted."""
    if text.startswith("﻿"):
        text = text[1:]
    parts = text.split("\n")
    if parts and parts[-1] == "":
        parts.pop()
    return [p[:-1] if p.endswith("\r") else p for p in parts]


def stream_lines(path: str, corpus: Dict[str, bytes]) -> Iterator[str]:
    """The lines of a file, a large one by the generator's line stream (never the whole file)."""
    if path in gen.LARGE:
        for raw in gen.large_lines(path):
            text = raw.decode("utf-8")
            yield text[:-1] if text.endswith("\n") else text
        return
    if path not in corpus:
        raise ValueError("no file %s" % path)
    for line in split_lines(corpus[path].decode("utf-8")):
        yield line


def locate(path: str, anchor, corpus: Dict[str, bytes]) -> int:
    if isinstance(anchor, int):
        return anchor
    needle = unicodedata.normalize("NFC", anchor)
    hits = [n for n, line in enumerate(stream_lines(path, corpus), 1)
            if needle in unicodedata.normalize("NFC", line)]
    if len(hits) != 1:
        raise ValueError("%s: anchor %r is on %d lines, not exactly one" % (path, anchor, len(hits)))
    return hits[0]


def locate_end(path: str, anchor, start: int, corpus: Dict[str, bytes]) -> int:
    if isinstance(anchor, int):
        return anchor
    needle = unicodedata.normalize("NFC", anchor)
    for n, line in enumerate(stream_lines(path, corpus), 1):
        if n >= start and needle in unicodedata.normalize("NFC", line):
            return n
    raise ValueError("%s: end anchor %r not found at or after line %d" % (path, anchor, start))


def read_range(path: str, start: int, end: int, corpus: Dict[str, bytes]) -> List[str]:
    out = []
    for n, line in enumerate(stream_lines(path, corpus), 1):
        if n > end:
            break
        if n >= start:
            out.append(line)
    return out


def resolve_range(cid: str, r: dict, corpus: Dict[str, bytes]) -> dict:
    path = r["path"]
    start = locate(path, r["anchor"], corpus)
    end = locate_end(path, r["end"], start, corpus) if r["end"] is not None else start
    if end < start:
        raise ValueError("%s: %s end %d before start %d" % (cid, path, end, start))
    keys = r["keys"] or [r["anchor"]]
    text = unicodedata.normalize("NFC", "\n".join(read_range(path, start, end, corpus))).casefold()
    for key in keys:
        if unicodedata.normalize("NFC", key).casefold() not in text:
            raise ValueError("%s: %s lines %d-%d do not hold the key %r" % (cid, path, start, end, key))
    return {"path": path, "start_line": start, "end_line": end, "keys": list(keys)}


def split_of(cases: List[dict]) -> Dict[str, str]:
    """The split rule: within each family, order by sha256 of the id; the last two are held out."""
    out: Dict[str, str] = {}
    for family in FAMILY_COUNTS:
        ids = sorted((c["id"] for c in cases if c["family"] == family),
                     key=lambda cid: hashlib.sha256(cid.encode("utf-8")).hexdigest())
        for i, cid in enumerate(ids):
            out[cid] = "held_out" if i >= len(ids) - HELD_OUT_PER_FAMILY else "tuning"
    return out


def resolve(corpus: Dict[str, bytes]) -> List[dict]:
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids)), "duplicate ids"
    split = split_of(CASES)
    out = []
    for c in CASES:
        assert c["family"] in FAMILIES, c["id"]
        assert c["request"]["op"] in REQUEST_OPS, c["id"]
        assert set(c["request"]["scope"]) <= set(SCOPE_KEYS), c["id"]
        parts = [[resolve_range(c["id"], r, corpus) for r in part] for part in c["parts"]]
        row = {"id": c["id"], "family": c["family"], "split": split[c["id"]], "question": c["question"],
               "request": c["request"], "parts": parts, "navigation": c["navigation"],
               "must_not_cite": c["must_not_cite"], "coverage": c["coverage"], "negative": c["negative"]}
        assert list(row) == CASE_KEYS
        out.append(row)
    return out


def cases_document() -> dict:
    plan = gen.build_plan()
    cases = resolve(plan.files)
    counts = {family: sum(1 for c in cases if c["family"] == family) for family in FAMILIES}
    return {
        "schema": SCHEMA,
        "version": 1,
        "pack": "local-context",
        "folder": {
            "generator": "scripts/gen_local_context_corpus.py",
            "seed": gen.SEED,
            "files": len(plan.mtimes),
            "small_files": len(plan.files),
            "small_bytes": sum(len(v) for v in plan.files.values()),
            "large_files": plan.large,
            "folder_sha256": gen.corpus_digest(plan),
        },
        "conventions": {
            "lines": "1-based; a line ends at \\n or \\r\\n; a final line without a terminator counts",
            "parts": "every part is one thing a complete answer cites; any one of a part's ranges satisfies it",
            "keys": "each key occurs, NFC-normalized and case-folded, in the text of the range's lines joined by newlines",
            "split": "within each family the cases are ordered by sha256 of the id; the last two are held_out, the rest tuning",
            "coverage": "{status, files}: status is complete (files empty) or incomplete (files is a list of {path, why}; why is one of unreadable, too_large, not_text, no_time)",
            "navigation": "paths a good answer names without citing them as evidence",
            "must_not_cite": "files that hold the query's words but are not the answer",
            "scope": "file, path_prefix, kind, mtime_from, mtime_to; only the ones the case sets are present",
            "frozen": "fixtures/local-context/case-digests.json holds a sha256 per case; tests fail on any difference, so a change to the yardstick is made on purpose with --freeze",
        },
        "families": {family: {"what": what, "cases": counts[family]} for family, what in FAMILIES.items()},
        "checks": {cid: {"absent_keys": keys} for cid, keys in NAME_VS_BODY_ABSENT.items()},
        "cases": cases,
    }


def render() -> str:
    return json.dumps(cases_document(), ensure_ascii=False, indent=2) + "\n"


def case_digest(case: dict) -> str:
    return hashlib.sha256(json.dumps(case, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def render_digests(document: dict) -> str:
    checks = {cid: hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
              for cid, value in document["checks"].items()}
    return json.dumps({"schema": DIGEST_SCHEMA, "cases": {c["id"]: case_digest(c) for c in document["cases"]},
                       "checks": checks}, indent=2) + "\n"


def main(argv: List[str]) -> int:
    if len(argv) != 1 or argv[0] not in ("--write", "--check", "--freeze"):
        print(__doc__.split("Usage:")[1], file=sys.stderr)
        return 2
    document = cases_document()
    text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    digests = render_digests(document)
    if argv[0] == "--freeze":
        DIGESTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        DIGESTS_PATH.write_text(digests, encoding="utf-8")
        print("wrote %s: one digest per case" % DIGESTS_PATH.name)
        return 0
    if argv[0] == "--write":
        CASES_PATH.parent.mkdir(parents=True, exist_ok=True)
        CASES_PATH.write_text(text, encoding="utf-8")
        print("wrote %s: %d cases" % (CASES_PATH.name, len(document["cases"])))
        return 0
    same = (CASES_PATH.is_file() and CASES_PATH.read_text(encoding="utf-8") == text
            and DIGESTS_PATH.is_file() and DIGESTS_PATH.read_text(encoding="utf-8") == digests)
    if not same:
        print("a fixture differs from what scripts/local_context_cases.py writes", file=sys.stderr)
        return 1
    print("fixtures up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
