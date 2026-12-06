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

The set has eleven families (`FAMILY_COUNTS`, 58 cases), each with sub-types
(`SUBTYPES`). The split is a rule, not a choice: within each (family, sub-type) the
cases are ordered by the sha256 of their id and the last one or two are `held_out`
(`held_out_count`); no held-out case names a file that a tuning case names (`leaks`).
Coverage is computed from the folder's plan and the case's scope, never typed.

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
CASE_KEYS = ["id", "family", "subtype", "split", "question", "request", "parts", "navigation", "must_not_cite",
             "coverage", "negative"]
REQUEST_OPS = ("search", "find", "scan", "profile", "folder_profile", "list_files")
SCOPE_KEYS = ("file", "path_prefix", "kind", "mtime_from", "mtime_to")
WHY = ("unreadable", "too_large", "not_text")

FAMILIES = {
    "one-file": "a question about one named file; the same words also occur in a sibling, which must not be cited",
    "path-prefix": "a fact stated in both club/ and home/ with different values; the scope names one folder",
    "kind": "asks for a file by what it is (table, log, structured data, source, prose)",
    "time-range": "changed between two dates: files inside, outside, and with no time",
    "name-vs-body": "the file name fits the question; the text does not state the fact, or states the opposite",
    "literal": "a code, an error string with punctuation, an amount, part of a word",
    "multi-source": "two facts, in two sections of one file or in two files; the minimum spans together are under 2,000 bytes",
    "incomplete": "the answer is only in an unreadable file, the over-cap log or the not-text file",
    "negative": "nothing in the folder answers; every key word of the query is absent from every file",
    "large-file": "the first, middle and last sentinel of the 11 MiB log, and the edge sentinel of the 3 MiB log",
    "two-scripts": "a Tamil-named file asked for in Tamil or in Latin letters, and an English-named file with a Tamil passage",
}
SUBTYPES = {
    "one-file": ("plain", "heading"),
    "path-prefix": ("club", "home", "boundary"),
    "kind": ("kind",),
    "time-range": ("with-no-time", "without"),
    "name-vs-body": ("silent", "opposite"),
    "literal": ("scan", "search"),
    "multi-source": ("within", "across"),
    "incomplete": ("unreadable", "too_large", "not_text"),
    "negative": ("absent", "near-miss", "unscoped"),
    "large-file": ("over-cap", "under-cap"),
    "two-scripts": ("tamil-query", "latin-query", "tamil-passage"),
}
FAMILY_COUNTS = {"one-file": 6, "path-prefix": 6, "kind": 5, "time-range": 5, "name-vs-body": 6, "literal": 5,
                 "multi-source": 6, "incomplete": 5, "negative": 5, "large-file": 4, "two-scripts": 5}
WRITTEN_FAMILIES = tuple(FAMILIES)
CAP_BYTES = 10 * 1024 * 1024  # the engine's default cap on a file it reads


def A(path, anchor, keys=None, end=None):
    """One acceptable range: an anchor (text found on exactly one line, or a 1-based line number), the keys the
    lines must hold, and an optional end anchor."""
    return {"path": path, "anchor": anchor, "end": end, "keys": keys}


def C(key, family, subtype, question, query, parts, scope=None, op="search", navigation=(), must_not_cite=(),
      negative=False, check=None):
    assert subtype in SUBTYPES[family], (key, subtype)
    return {"key": key, "family": family, "subtype": subtype, "question": question,
            "request": {"op": op, "query": query, "scope": dict(scope or {})},
            "parts": [list(part) for part in parts], "navigation": list(navigation),
            "must_not_cite": list(must_not_cite), "negative": negative, "check": check}


T = gen.tamil_path
N = unicodedata.normalize


def E(y, m, d, h=0, mi=0, sec=0) -> int:
    """Seconds since the epoch of a UTC date, for a time window (the bounds are inclusive, in seconds)."""
    return calendar.timegm((y, m, d, h, mi, sec))


BOOK = gen.LARGE_BOOKING
SENS = gen.LARGE_SENSOR
SURVEY = gen.SURVEY_PATH
HB = gen.HANDBOOK_PATH
M03 = "club/committee/minutes-2026-03.md"
RP = "club/events/regatta-plan-2026.md"
NL = "club/safety/notices/notice-lifejacket-check.txt"

# Every case is written here once. `key` names it while the file is being written; the id is the family and the
# number in NUMBER (below), found so that no held-out case shares a file with a tuning case (see `leaks`).
_DEFINED = [
    # ------------------------------------------------------------ one-file
    C("of-gate", "one-file", "plain", "What did the March committee decide to buy for the pontoon gate?", "pontoon gate latch",
      [[A(M03, "The latch on the pontoon gate", ["pontoon gate", "stainless latch"], end="Agreed to order a stainless latch")]],
      scope={"file": M03}, must_not_cite=["club/committee/minutes-2026-04.md"]),
    C("of-winch", "one-file", "plain", "When was the winch cable replaced on the slipway this year?", "winch cable replaced",
      [[A("club/maintenance/slipway-log.md", "winch cable replaced", ["winch cable replaced", "14 june 2026", "12 mm"])]],
      scope={"file": "club/maintenance/slipway-log.md"},
      must_not_cite=["club/maintenance/slipway-log-2025.md"]),
    C("of-lifejacket", "one-file", "plain", "When is lifejacket check day this year?", "lifejacket check day",
      [[A(NL, "will check lifejackets on Saturday", ["18 april", "10:00"])]],
      scope={"file": NL}, must_not_cite=["club/safety/notices/notice-lifejacket-check-2025.txt"]),
    C("of-port", "one-file", "plain", "Which port does the live booking server listen on?", "booking server port",
      [[A("club/config/server.yaml", "port: 8443", ["port: 8443"])]],
      scope={"file": "club/config/server.yaml"}, must_not_cite=["club/config/server.staging.yaml"]),
    C("of-member", "one-file", "plain", "Which berth does Hallam Pryor have this year?", "Hallam Pryor berth",
      [[A("club/members/members-2026.csv", "M0114,Hallam Pryor", ["hallam pryor", "b12"])]],
      scope={"file": "club/members/members-2026.csv"}, must_not_cite=["club/members/members-2025.csv"]),
    C("of-heading", "one-file", "heading", "What does the clubhouse hire terms page say under the heading Cleaning?",
      "hire terms cleaning",
      [[A("club/clubhouse/hire-terms.md", "## Cleaning", ["cleaning", "sweep the floor", "at noon"],
          end="Hirers sweep the floor")]],
      scope={"file": "club/clubhouse/hire-terms.md"}, must_not_cite=["club/clubhouse/hire-terms-2025.md"]),

    # ------------------------------------------------------------ path-prefix (scopes that are folders end with /)
    C("pp-boiler", "path-prefix", "club", "When was the boiler last serviced at the club?", "boiler serviced",
      [[A("club/clubhouse/boiler.md", "Serviced on 10 February 2026", ["serviced", "10 february 2026"])]],
      scope={"path_prefix": "club/"}, must_not_cite=["home/house/boiler.md"]),
    C("pp-insurance", "path-prefix", "club", "When does the club's insurance renew?", "insurance renews",
      [[A("club/finance/insurance.md", "renews on 1 March", ["1 march"])]],
      scope={"path_prefix": "club/"}, must_not_cite=["home/money/insurance.md"]),
    C("pp-door", "path-prefix", "home", "What is the door code at the house?", "door code",
      [[A("home/house/keys.md", "has the code 6350", ["6350"])]],
      scope={"path_prefix": "home/"}, must_not_cite=["club/clubhouse/keys.md"]),
    C("pp-emergency", "path-prefix", "home", "Who do I call in an emergency at home?", "emergency call",
      [[A("home/house/emergency.md", "call Kavin's brother", ["mahesh", "01632 960266"])]],
      scope={"path_prefix": "home/"}, must_not_cite=["club/clubhouse/emergency.md"]),
    C("pp-tariff", "path-prefix", "home", "What is our home electricity tariff?", "electricity tariff",
      [[A("home/house/utilities.md", "electricity tariff", ["31 pence", "ostrow energy"])]],
      scope={"path_prefix": "home/"}, must_not_cite=["club/clubhouse/utilities.md"]),
    C("pp-throwline", "path-prefix", "boundary", "Where is the throw line kept, according to the safety folder?", "throw line kept",
      [[A("club/safety/throwline.md", "The throw line is kept", ["red box beside the slip"])]],
      scope={"path_prefix": "club/safety/"}, must_not_cite=["club/safety-archive/throwline.md"]),

    # ------------------------------------------------------------ kind
    C("kind-fuel", "kind", "kind", "In the fuel price table, what did diesel cost on 1 March 2026?", "diesel 2026-03-01",
      [[A("club/finance/fuel-prices-2026.csv", "2026-03-01,diesel", ["diesel", "171"])]],
      scope={"kind": "table"}, must_not_cite=["club/finance/fuel-price-note.txt"]),
    C("kind-log", "kind", "kind", "Which log line shows the payment timeout for booking BK-940512?", "BK-940512 timeout",
      [[A("club/logs/web/error-2026-05.log", "gateway timeout", ["timeout", "bk-940512"])]],
      scope={"kind": "log"}, must_not_cite=["club/maintenance/incident-note.md"]),
    C("kind-config", "kind", "kind", "In the booking settings, what are the hoist hours?", "hoist hours",
      [[A("club/web/config/booking.json", "hoist_hours", ["hoist_hours", "17"])]],
      scope={"kind": "structured"}, must_not_cite=["club/maintenance/hoist-booking.txt"]),
    C("kind-source", "kind", "kind", "Where in the code are the free slots worked out?", "free slots",
      [[A("club/web/src/booking.py", "def free_slots", ["free_slots"])]],
      scope={"kind": "source"}, must_not_cite=["club/events/slots-note.txt"]),
    C("kind-prose", "kind", "kind", "Which note says when Arun's dentist appointment is in July?", "dentist appointment July",
      [[A("home/notes/dentist-note.txt", "dentist appointment", ["dentist appointment", "8 july"])]],
      scope={"kind": "prose"}, must_not_cite=["home/lists/appointments.tsv"]),

    # ------------------------------------------------------------ time-range (the filter is the planned time, not a date in the text)
    C("tr-pump", "time-range", "with-no-time",
      "Which file about the pump seal was changed between 1 May and 31 May 2026?", "pump seal",
      [[A("club/maintenance/fuel-pump-2026.md", "pump seal", ["pump seal", "14 april 2026"])]],
      scope={"mtime_from": E(2026, 5, 1), "mtime_to": E(2026, 5, 31, 23, 59, 59)},
      must_not_cite=["club/maintenance/fuel-pump-2025.md"]),
    C("tr-ladder", "time-range", "with-no-time",
      "What did the ladder inspection on pontoon B find, in files changed between 1 August and 30 September 2026?",
      "ladder inspection pontoon",
      [[A("club/safety/ladder-inspection-2026.md", "had its inspection", ["inspection", "3 september 2026", "passed"])]],
      scope={"mtime_from": E(2026, 8, 1), "mtime_to": E(2026, 9, 30, 23, 59, 59)},
      must_not_cite=["club/safety/ladder-inspection-2025.md", "club/safety/ladder-inspection-followup.md"]),
    C("tr-strop", "time-range", "with-no-time",
      "What do we know about the spare hoist strop, in files changed in October 2026?", "hoist strop",
      [[A("club/maintenance/hoist-strop-2026.md", "spare hoist strop", ["hoist strop", "20 october 2026"])]],
      scope={"mtime_from": E(2026, 10, 1), "mtime_to": E(2026, 10, 31, 23, 59, 59)},
      must_not_cite=["club/maintenance/hoist-strop-2025.md"]),
    C("tr-wasp", "time-range", "without",
      "When was the wasp nest removed, in files changed from 1 June 2026 up to 09:30 on 21 June 2026?", "wasp nest",
      [[A("home/house/wasp-nest-2026.md", "wasp nest in the loft", ["wasp nest", "21 june 2026"])]],
      scope={"mtime_from": E(2026, 6, 1), "mtime_to": E(2026, 6, 21, 9, 30, 0)},
      must_not_cite=["home/house/wasp-nest-2025.md", "home/house/wasp-nest-followup.md"]),
    C("tr-tent", "time-range", "with-no-time",
      "Which note about the tent in the blue bag was changed between 15 July and 15 August 2026?", "tent blue bag",
      [[A("home/notes/camping-2026.md", "tent in the blue bag", ["tent", "blue bag", "2 july 2026"])]],
      scope={"mtime_from": E(2026, 7, 15), "mtime_to": E(2026, 8, 15, 23, 59, 59)},
      must_not_cite=["home/notes/camping-2025.md"]),

    # ------------------------------------------------------------ name-vs-body
    # silent: navigation cases (the fact is stated nowhere in the folder); a clean scope
    C("nb-budget", "name-vs-body", "silent", "What is the club's budget for 2027?", "budget 2027", [],
      scope={"path_prefix": "club/committee/"}, navigation=["club/committee/budget-2027.md"],
      must_not_cite=["club/committee/budget-2026.md"], check={"absent_keys": [["budget"], ["2027"]]}),
    C("nb-fund", "name-vs-body", "silent", "What is the balance of the holiday fund?", "holiday fund balance", [],
      scope={"path_prefix": "home/money/"}, navigation=["home/money/holiday-fund-balance.txt"],
      must_not_cite=["home/money/savings-balance.md"], check={"absent_keys": [["holiday fund"], ["balance"]]}),
    C("nb-extinguisher", "name-vs-body", "silent", "When is the fire extinguisher service date?",
      "fire extinguisher service date", [],
      scope={"path_prefix": "club/safety/"}, navigation=["club/safety/fire-extinguisher-service-date.md"],
      must_not_cite=["club/safety/fire-points.md"], check={"absent_keys": [["extinguisher"], ["service date", "serviced on"]]}),
    # opposite: the text says the contrary of what the name suggests; the passage is the evidence
    C("nb-slipway", "name-vs-body", "opposite", "Is the slipway open?", "slipway open",
      [[A("club/safety/slipway-open.txt", "closed until further notice", ["closed", "cracked"])]],
      navigation=["club/safety/slipway-open.txt"], check={"body_lacks": ["open"], "topic": ["slipway"]}),
    C("nb-dishwasher", "name-vs-body", "opposite", "Is the dishwasher guarantee still valid?", "dishwasher guarantee valid",
      [[A("home/house/dishwasher-guarantee-valid.md", "Guarantee expired", ["expired", "3 march 2026"])]],
      navigation=["home/house/dishwasher-guarantee-valid.md"], check={"body_lacks": ["valid"], "topic": ["dishwasher"]}),
    C("nb-lights", "name-vs-body", "opposite", "Are the pontoon lights working?", "pontoon lights working",
      [[A("club/maintenance/pontoon-lights-working.md", "Two of the four lights", ["out", "electrician"])]],
      navigation=["club/maintenance/pontoon-lights-working.md"], check={"body_lacks": ["working"], "topic": ["pontoon light"]}),

    # ------------------------------------------------------------ literal (a question gives the literal and asks what stands with it)
    C("lit-cert", "literal", "search", "What is certificate LH/2026-0417/B valid for?", "LH/2026-0417/B",
      [[A("club/maintenance/hoist-certificate.txt", "LH/2026-0417/B", ["lh/2026-0417/b", "twelve months"])]],
      op="search", must_not_cite=["club/maintenance/certificate-draft.txt"]),
    C("lit-err", "literal", "search", "What does the booking page mean when it shows [BK-ERR:4012]?", "[BK-ERR:4012]",
      [[A("club/web/known-errors.md", "[BK-ERR:4012]", ["[bk-err:4012]", "refuses"])]],
      op="search", must_not_cite=["club/web/support-note.md"]),
    C("lit-grant", "literal", "scan", "What is the £1,250.00 from the Harbour Trust for?", "£1,250.00",
      [[A("club/finance/grant-letter.txt", "£1,250.00", ["£1,250.00", "slipway repairs"])]],
      op="scan", must_not_cite=["club/finance/grant-note.txt"]),
    C("lit-rig", "literal", "scan", "Which line of the regatta notes talks about rigging, in any form of the word?", "rigging",
      [[A("club/events/regatta-2026.md", "Unrigging", ["unrigging"])]], op="scan"),
    C("lit-gateway", "literal", "scan", "Which log line shows code GW-0x7F3A, and for which booking?", "GW-0x7F3A",
      [[A("club/logs/web/gateway-2026-06.log", "GW-0x7F3A", ["gw-0x7f3a", "bk-950201"])]],
      op="scan", scope={"path_prefix": "club/logs/web/"}, must_not_cite=["club/web/gateway-codes.md"]),

    # ------------------------------------------------------------ multi-source
    C("ms-burgee", "multi-source", "within", "What is on the club's burgee, and on which evening do the cadets sail?",
      "burgee cadet sailing evening",
      [[A(HB, "The club's burgee", ["white heron", "green field"])], [A(HB, "Cadet sailing is on", ["wednesday"])]]),
    C("ms-yard", "multi-source", "within", "How many boats does the winter storage yard hold, and when is the prize-giving dinner?",
      "storage yard prize-giving dinner",
      [[A(HB, "winter storage yard holds", ["sixty boats"])], [A(HB, "annual prize-giving dinner", ["second saturday of november"])]]),
    C("ms-regatta", "multi-source", "within", "When does the regatta start and what does a cake cost at teas?",
      "regatta start gun teas cake",
      [[A(RP, "The start gun fires", ["11:00"])], [A(RP, "Teas are served", ["12:30", "2 pounds"])]]),
    C("ms-lifejacket", "multi-source", "across",
      "When is lifejacket check day in 2026, and what is the clubhouse door code?", "lifejacket check clubhouse door code",
      [[A(NL, "will check lifejackets on Saturday", ["18 april"])], [A("club/clubhouse/keys.md", "door code", ["4172"])]],
      must_not_cite=["home/house/keys.md", "club/safety/notices/notice-lifejacket-check-2025.txt"]),
    C("ms-fees", "multi-source", "across", "What is the full membership fee and when does the club insurance renew?",
      "membership fee insurance renews",
      [[A("club/finance/fees-2026.md", "Full member", ["180 pounds"])],
       [A("club/finance/insurance.md", "renews", ["1 march"])]]),
    C("ms-trip", "multi-source", "across", "What does the Year 4 trip cost and when is our house boiler next due for service?",
      "trip cost house boiler next service",
      [[A("home/notes/school-trip-letter-year4.md", "The cost is 12 pounds", ["12 pounds"])],
       [A("home/house/boiler.md", "next service due", ["september 2027"])]],
      must_not_cite=["club/clubhouse/boiler.md"]),

    # ------------------------------------------------------------ incomplete (the answer lies in a file that cannot be searched today)
    C("inc-treasurer", "incomplete", "unreadable",
      "How much was moved to the slipway account in March, and under what cheque code?", "slipway account cheque code",
      [[A("club/finance/treasurer-private.md", "cheque code RF-7719", ["rf-7719", "6,400"])]],
      navigation=["club/finance/treasurer-private.md"]),
    C("inc-clinic", "incomplete", "unreadable", "What is the quote code for the clinic appointment on 19 May?",
      "clinic appointment quote code",
      [[A("home/health/clinic-letter.txt", "Quote code HC-3382", ["hc-3382"])]],
      navigation=["home/health/clinic-letter.txt"]),
    C("inc-berth", "incomplete", "too_large", "Which change ref recorded berth A07 going to the cadet fleet?",
      "berth A07 cadet fleet change ref",
      [[A(BOOK, "CR-2026-0231", ["cr-2026-0231", "cadet fleet"])]], navigation=[BOOK]),
    C("inc-guest", "incomplete", "too_large", "Which change ref recorded guest berth G2 being withdrawn?",
      "guest berth G2 withdrawn change ref",
      [[A(BOOK, "CR-2026-0788", ["cr-2026-0788", "chain failed inspection"])]], navigation=[BOOK]),
    C("inc-gate", "incomplete", "not_text", "What is the slipway gate code written in the survey file?", "slipway gate code",
      [[A(SURVEY, "slipway-gate-code 5521", ["slipway-gate-code 5521"])]], navigation=[SURVEY]),

    # ------------------------------------------------------------ negative
    C("neg-sauna", "negative", "near-miss", "Is there a steam room at the clubhouse?", "steam", [],
      scope={"path_prefix": "club/clubhouse/"}, must_not_cite=["club/clubhouse/creek-wildlife.md"], negative=True,
      check={"near_miss": {"query_word": "steam", "neighbour": "stream"}}),
    C("neg-drone", "negative", "near-miss", "What is the club's rule on drones?", "drone", [],
      scope={"path_prefix": "club/safety/"}, must_not_cite=["club/safety/rescue-note.md"], negative=True,
      check={"near_miss": {"query_word": "drone", "neighbour": "drove"}}),
    C("neg-croquet", "negative", "absent", "Who won the croquet tournament?", "croquet tournament", [],
      scope={"path_prefix": "club/events/"}, negative=True),
    C("neg-jetski", "negative", "absent", "What is the speed limit for jet skis?", "jetski watercraft", [],
      scope={"path_prefix": "club/committee/"}, negative=True),
    C("neg-violin", "negative", "unscoped", "Which violin grade did Nila pass?", "violin grade", [], negative=True),

    # ------------------------------------------------------------ large-file (the question gives the reference and asks what stands with it)
    C("lf-reset", "large-file", "over-cap", "What does change ref CR-2026-0001 record?", "CR-2026-0001",
      [[A(BOOK, "CR-2026-0001", ["cr-2026-0001", "reset"])]], scope={"file": BOOK}, op="scan"),
    C("lf-double", "large-file", "over-cap", "What does change ref CR-2026-0517 record?", "CR-2026-0517",
      [[A(BOOK, "CR-2026-0517", ["cr-2026-0517", "c22"])]], scope={"file": BOOK}, op="scan"),
    C("lf-close", "large-file", "over-cap", "What does change ref CR-2026-0999 record?", "CR-2026-0999",
      [[A(BOOK, "CR-2026-0999", ["cr-2026-0999", "closed"])]], scope={"file": BOOK}, op="scan"),
    C("lf-probe", "large-file", "under-cap", "What does sensor note PS-0731 record?", "PS-0731",
      [[A(SENS, "PS-0731", ["ps-0731", "212 cm"])]], scope={"file": SENS}, op="scan"),

    # ------------------------------------------------------------ two-scripts
    # the name and the text on disk are composed (NFC); the query is typed decomposed (NFD)
    C("ts-rasam", "two-scripts", "tamil-query", N("NFD", "கொள்ளு ரசம் செய்முறை எங்கே?"), N("NFD", "கொள்ளு ரசம்"),
      [[A(T("rasam"), "# " + N("NFC", "கொள்ளு ரசம்"), [N("NFC", "கொள்ளு ரசம்"), N("NFC", "புளி")],
          end=N("NFC", "3. கடைசியில்"))]]),
    # the name and the heading line on disk are decomposed (NFD); the query is typed composed (NFC)
    C("ts-kuzhambu", "two-scripts", "tamil-query", N("NFC", "கோழி குழம்பு செய்முறை எங்கே?"), N("NFC", "கோழி குழம்பு"),
      [[A(T("kuzhambu"), "# " + N("NFC", "கோழி குழம்பு"), [N("NFC", "கோழி குழம்பு"), N("NFC", "வெங்காயம்")],
          end=N("NFC", "3. மிளகாய் தூள்"))]]),
    # a Tamil-named list asked for in Latin letters; its English twin is an answer a person would accept
    C("ts-grocery", "two-scripts", "latin-query", "maligai pattiyal enga irukku?", "maligai pattiyal",
      [[A(T("grocery"), N("NFC", "மளிகை பட்டியல்"), [N("NFC", "மளிகை"), N("NFC", "பட்டியல்")],
          end=N("NFC", "மிளகாய் தூள்")),
        A("home/lists/grocery-list.txt", "Grocery list", ["grocery list", "tamarind"], end="chilli powder")]]),
    C("ts-paati", "two-scripts", "tamil-passage", N("NFC", "பாட்டி எப்போது வருகிறார்?"), N("NFC", "பாட்டி வருகிறார்"),
      [[A("home/notes/grandmother-visit.md", N("NFC", "பாட்டி வெள்ளிக்கிழமை வருகிறார்"),
          [N("NFC", "வெள்ளிக்கிழமை"), N("NFC", "வருகிறார்")])]]),
    C("ts-meeting", "two-scripts", "tamil-passage", N("NFC", "மே மாதக் கூட்டக் குறிப்பின்படி அடுத்த கூட்டம் எப்போது?"), N("NFC", "அடுத்த கூட்டம்"),
      [[A("club/committee/minutes-2026-05.md", N("NFC", "செயலாளர் குறிப்பு"),
          [N("NFC", "அடுத்த கூட்டம்"), N("NFC", "ஜூன்")])]]),
]

# The number of each case within its family (ids are family-NN). The numbers are labels, chosen so that, under the
# split rule, no held-out case names a file that a tuning case names (the two cases of the handbook file must fall on
# one side); the split rule itself is not touched.
NUMBER = {
    "of-gate": 6, "of-winch": 2, "of-lifejacket": 1, "of-port": 3, "of-member": 5, "of-heading": 4,
    "pp-boiler": 6, "pp-insurance": 5, "pp-door": 4, "pp-emergency": 1, "pp-tariff": 2, "pp-throwline": 3,
    "kind-fuel": 1, "kind-log": 4, "kind-config": 2, "kind-source": 3, "kind-prose": 5, "tr-pump": 1,
    "tr-ladder": 4, "tr-strop": 2, "tr-wasp": 5, "tr-tent": 3, "nb-budget": 2, "nb-fund": 4,
    "nb-extinguisher": 3, "nb-slipway": 1, "nb-dishwasher": 5, "nb-lights": 6, "lit-cert": 1, "lit-err":
    5, "lit-grant": 4, "lit-rig": 3, "lit-gateway": 2, "ms-burgee": 4, "ms-yard": 6, "ms-regatta": 2,
    "ms-lifejacket": 1, "ms-fees": 5, "ms-trip": 3, "inc-treasurer": 1, "inc-clinic": 3, "inc-berth": 2,
    "inc-guest": 5, "inc-gate": 4, "neg-sauna": 2, "neg-drone": 3, "neg-croquet": 4, "neg-jetski": 5,
    "neg-violin": 1, "lf-reset": 1, "lf-double": 2, "lf-close": 3, "lf-probe": 4, "ts-rasam": 1,
    "ts-kuzhambu": 4, "ts-grocery": 5, "ts-paati": 3, "ts-meeting": 2,
}

# For two-scripts: the form the query's words are typed in, and the forms of the file's name and text on disk.
TAMIL_FORMS = {
    "ts-rasam": {"query": "NFD", "name": "NFC", "text": "NFC"},
    "ts-kuzhambu": {"query": "NFC", "name": "NFD", "text": "NFD"},
}

# The two large logs: their cases differ by a position in one file; reading a large file is one mechanism.
LEAK_EXEMPT = (gen.LARGE_BOOKING, gen.LARGE_SENSOR)


# ---------------------------------------------------------------------------
# Lines: the same rules as the 181's script (written here again; the sets stay independent).
# ---------------------------------------------------------------------------

def _numbers() -> Dict[str, int]:
    seen: Dict[str, int] = {}
    out: Dict[str, int] = {}
    for d in _DEFINED:
        seen[d["family"]] = seen.get(d["family"], 0) + 1
        out[d["key"]] = NUMBER.get(d["key"], seen[d["family"]])
    for family in FAMILIES:
        got = sorted(out[d["key"]] for d in _DEFINED if d["family"] == family)
        assert got == list(range(1, len(got) + 1)), (family, got)
    return out


def _build_cases() -> List[dict]:
    numbers = _numbers()
    rows = []
    for d in _DEFINED:
        row = dict(d)
        row["id"] = "%s-%02d" % (d["family"], numbers[d["key"]])
        rows.append(row)
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate ids"
    return sorted(rows, key=lambda r: (list(FAMILIES).index(r["family"]), r["id"]))


CASES: List[dict] = _build_cases()


def case_checks() -> Dict[str, dict]:
    """What the tests check beyond a case's own fields (kept apart, with their own digests)."""
    out: Dict[str, dict] = {}
    for c in CASES:
        value = c["check"]
        if c["key"] in TAMIL_FORMS:
            value = {"forms": TAMIL_FORMS[c["key"]]}
        if value:
            out[c["id"]] = value
    return out


def split_lines(text: str) -> List[str]:
    """1-based lines: split at \\n, a trailing \\r dropped, a final line without a terminator counted."""
    if text.startswith("﻿"):
        text = text[1:]
    parts = text.split("\n")
    if parts and parts[-1] == "":
        parts.pop()
    return [p[:-1] if p.endswith("\r") else p for p in parts]


def stream_lines(path: str, corpus: Dict[str, bytes]) -> Iterator[str]:
    """The lines of a file, a large one by the generator's line stream (never the whole file). A file that is not
    UTF-8 is read with replacement characters (its one ASCII line is what a case cites)."""
    if path in gen.LARGE:
        for raw in gen.large_lines(path):
            text = raw.decode("utf-8")
            yield text[:-1] if text.endswith("\n") else text
        return
    if path not in corpus:
        raise ValueError("no file %s" % path)
    for line in split_lines(corpus[path].decode("utf-8", "replace")):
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


def held_out_count(n: int) -> int:
    """Four or more cases in a (family, sub-type): the last two; two or three: the last one; one: none."""
    return 2 if n >= 4 else 1 if n >= 2 else 0


def split_of(cases: List[dict]) -> Dict[str, str]:
    """The split rule: within each (family, sub-type), order by sha256 of the id; the last ones are held out."""
    out: Dict[str, str] = {}
    for family, subtypes in SUBTYPES.items():
        for subtype in subtypes:
            ids = sorted((c["id"] for c in cases if c["family"] == family and c["subtype"] == subtype),
                         key=lambda cid: hashlib.sha256(cid.encode("utf-8")).hexdigest())
            for i, cid in enumerate(ids):
                out[cid] = "held_out" if i >= len(ids) - held_out_count(len(ids)) else "tuning"
    return out


def case_files(c: dict) -> set:
    """The files a case names: its answer files, its navigation files and its must-not files (the two large logs
    are left out: their cases differ by a position in one file)."""
    paths = {alt["path"] for part in c["parts"] for alt in part} | set(c["navigation"]) | set(c["must_not_cite"])
    return paths - set(LEAK_EXEMPT)


def leaks(cases: List[dict], split: Dict[str, str]) -> List[tuple]:
    """(held-out id, tuning id, path) for every file a held-out case and a tuning case both name."""
    out = []
    for h in cases:
        if split[h["id"]] != "held_out":
            continue
        for t in cases:
            if split[t["id"]] == "tuning":
                for path in sorted(case_files(h) & case_files(t)):
                    out.append((h["id"], t["id"], path))
    return out


def unsearchable(plan: gen.Plan) -> Dict[str, str]:
    """Files in the folder that cannot be searched today, and why. The `.bin` photo is not here: the engine skips
    it by its extension, which never makes a scope incomplete."""
    out = {path: "unreadable" for path in plan.unreadable}
    out.update({path: "too_large" for path, size in plan.large.items() if size > CAP_BYTES})
    out.update({path: "not_text" for path in gen.NOT_TEXT})
    return out


def in_scope(scope: dict, path: str, stamp) -> bool:
    """Whether a path is in the scope, apart from the time bounds."""
    if "file" in scope and path != scope["file"]:
        return False
    if "path_prefix" in scope and not path.startswith(scope["path_prefix"]):
        return False
    return True


def coverage_of(c: dict, plan: gen.Plan) -> dict:
    scope = c["request"]["scope"]
    timed = "mtime_from" in scope or "mtime_to" in scope
    lo, hi = scope.get("mtime_from"), scope.get("mtime_to")
    answers = {alt["path"] for part in c["parts"] for alt in part}
    bad = unsearchable(plan)
    files, not_filterable = [], []
    for path in sorted(plan.mtimes):
        stamp = plan.mtimes[path]
        if not in_scope(scope, path, stamp):
            continue
        if timed and stamp is None:
            not_filterable.append(path)
            continue
        if timed and ((lo is not None and stamp < lo) or (hi is not None and stamp > hi)):
            continue
        if path in bad:
            files.append({"path": path, "why": bad[path], "holds_answer": path in answers})
    return {"status": "incomplete" if files else "complete", "files": files, "not_filterable": not_filterable}


def resolve(plan: gen.Plan) -> List[dict]:
    corpus = plan.files
    split = split_of(CASES)
    out = []
    for c in CASES:
        assert c["family"] in FAMILIES and c["subtype"] in SUBTYPES[c["family"]], c["id"]
        assert c["request"]["op"] in REQUEST_OPS, c["id"]
        assert set(c["request"]["scope"]) <= set(SCOPE_KEYS), c["id"]
        parts = [[resolve_range(c["id"], r, corpus) for r in part] for part in c["parts"]]
        row = {"id": c["id"], "family": c["family"], "subtype": c["subtype"], "split": split[c["id"]],
               "question": c["question"], "request": c["request"], "parts": parts, "navigation": c["navigation"],
               "must_not_cite": c["must_not_cite"], "coverage": None, "negative": c["negative"]}
        row["coverage"] = coverage_of(dict(c, parts=parts), plan)
        assert list(row) == CASE_KEYS
        out.append(row)
    return out


def cases_document() -> dict:
    plan = gen.build_plan()
    cases = resolve(plan)
    counts = {family: sum(1 for c in cases if c["family"] == family) for family in FAMILIES}
    return {
        "schema": SCHEMA,
        "version": 2,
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
        "conventions": CONVENTIONS,
        "families": {family: {"what": what, "cases": counts[family],
                              "subtypes": {sub: sum(1 for c in cases if c["family"] == family and c["subtype"] == sub)
                                           for sub in SUBTYPES[family]}}
                     for family, what in FAMILIES.items()},
        "checks": case_checks(),
        "cases": cases,
    }


CONVENTIONS = {
    "lines": "1-based; a line ends at \\n or \\r\\n; a final line without a terminator counts",
    "parts": "every part is one thing a complete answer cites; any one of a part's ranges satisfies it; a part may be "
             "met by a passage that holds it, or, when its file cannot be searched today (it is in coverage.files with "
             "holds_answer true), by an answer that cites nothing for it and reports that file as not searched, "
             "whatever reason word the engine uses (see unsearchable_reported); the two are counted apart (answered, truthfully_incomplete); reading the file later moves "
             "a case from the second count to the first, no case flips to wrong",
    "keys": "each key occurs, NFC-normalized and case-folded, in the text of the range's lines joined by newlines",
    "rows": "a row of a table is judged as the row alone: a correct citation of the row need not include the header line",
    "split": "within each (family, subtype) the cases are ordered by sha256 of the id; with four or more the last two are "
             "held_out, with two or three the last one, with one none; the rest are tuning",
    "no_leak": "no held_out case names (as an answer, a navigation file or a must_not_cite file) a file that a tuning case "
               "names; the two large logs are exempt, because their cases differ by a position in one file",
    "coverage": "computed by the script from the folder's plan, the case's scope and the engine's default cap, never typed: "
                "{status, files, not_filterable}; files lists every file in the scope that cannot be searched, each "
                "{path, why, holds_answer}, why one of unreadable (mode 000), too_large (over 10485760 bytes), not_text "
                "(a text name over bytes that are not text); holds_answer is true when a part of the case lies in it; "
                "status is complete when files is empty, else incomplete, and speaks of reading only; not_filterable is "
                "the list of paths in the scope whose planned time is null (a time filter cannot place them) for a case "
                "with a time bound, else empty; a case with no scope key has the whole folder as its scope; a kind "
                "scope does not narrow coverage; a time bound leaves out the files whose time is outside it; club/photos/"
                "slipway.bin is skipped by the engine by its extension (a program file), never makes coverage incomplete "
                "and is named by no case",
    "navigation": "a case with no parts and a navigation path is met when that path is among the first three distinct "
                  "paths of the answer and no must_not_cite path is cited; passages from the navigation file itself count "
                  "neither for nor against; in any other case the navigation paths are files a good answer may name",
    "must_not_cite": "files that hold the query's words but are not the answer",
    "scope": "file, path_prefix, kind, mtime_from, mtime_to; only the ones the case sets are present; a scope that is a "
             "folder ends with /; the time bounds are inclusive, in seconds, UTC (the engine stores milliseconds) and the "
             "filter is the planned time of a file, never a date written in its text",
    "search_match": "a search passage satisfies an alternative by containment: the same path, the passage starts at or before the "
                    "range's first line and ends at or after its last",
    "negative_met": "a negative case is met when no passage is returned; any passage fails it; what the answer says about "
                    "coverage is scored apart for every case and is never part of met (the unscoped negative is met by no "
                    "evidence, and its report of the unsearched files is counted separately)",
    "incomplete_no_hold": "a coverage status incomplete whose entries all have holds_answer false changes nothing about what must "
                          "be cited: the case's parts are met or not exactly as in a complete case",
    "unsearchable_reported": "a part in an unsearchable file is truthfully_incomplete when nothing is cited for it and its file is "
                             "reported as not searched, whatever reason word the engine uses; whether the reported reason agrees "
                             "with why is counted apart, through a table the scorer keeps",
    "not_filterable_cited": "in a case with a time bound, a passage from a file in not_filterable fails the case, as a must_not_cite "
                            "citation does: a file with no known time must not be presented as inside a window",
    "scan": "a scan hit satisfies an alternative when its path is equal and its line lies in the alternative's range; "
            "every scan alternative is one line",
    "paths": "a path is written exactly as the generator writes it, a Tamil name in the form of its file; how a scorer "
             "compares paths under normalization is for the scorer to state before the baseline",
    "frozen": "fixtures/local-context/case-digests.json holds a sha256 per case and per check; tests fail on any "
              "difference, so a change to the yardstick is made on purpose with --freeze",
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
