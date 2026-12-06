#!/usr/bin/env python3
"""Write the invented folder of the local-context judged set (S7-T1, plan "local context retrieval", 6 Dec 2026).

A second folder, independent of `scripts/gen_text_search_corpus.py` (nothing is
imported from it; the 181 questions are not touched). It stands for a small boat
club and one member family: `club/` (membership list, moorings table, committee
minutes, a maintenance log, safety notices, the booking page's logs, a little
source code and configuration) and `home/` (the family's notes, lists, bills and
a few notes in Tamil). The two top folders hold deliberately parallel facts, with
different values, for the path-prefix cases.

**Invented content only.** Every name, firm, address and number is invented.
Phone numbers are in the 01632 960xxx range set aside for drama; web addresses
end in `.invalid`; no real place is named.

What is not file bytes is in a *plan* that `build_plan()` returns and
`write_corpus()` applies:

- **modification times**: every path has a time (seconds since the epoch, a date
  in 2025 or 2026, drawn from the seed) or `None`, meaning "a host that recorded
  no time". A file's time is never earlier than the latest full date written in its
  text, and the newer copy of a pair of copies is newer (`PAIRS`); Five paths have `None`; on disk they get the fixed time
  `NO_TIME_ON_DISK` (1 Jan 2000) and the plan says so;
- **two unreadable files**, written and then `chmod 000` (`restore_permissions`
  makes the folder removable again; every caller that writes the folder must call
  it when done, also when it fails);
- **two large files** (`LARGE`), generated line by line from the seed and written
  straight to disk, never held whole in memory: `club/logs/booking-2026.log`
  (11 MiB, over the engine's 10 MiB default cap) and `club/logs/pontoon-sensor.log`
  (3 MiB). Each has sentinel lines that occur nowhere else: on the first line, on
  the line holding byte offset size/2, and on the last line; the 3 MiB file has a
  fourth whose line holds byte offset 1,048,576 with bytes on both sides of it;
- **two files that are not text**: `club/photos/slipway.bin` (2,048 bytes with NUL
  bytes; the engine skips a `.bin` by its extension) and `club/slipway/slipway-survey.txt`
  (a text name over bytes that are not text: NUL bytes and invalid UTF-8, with one
  ASCII line inside).

Six files have Tamil names. Two of them hold a vowel sign with a canonical
decomposition: one name is written in composed form (NFC), one in decomposed form
(NFD), each built here with `unicodedata.normalize`. No two names differ only by
normalization or only by letter case (macOS would treat them as one file).

Deterministic: the same seed writes the same bytes. Standard library only; runs
under Python 3.9 and 3.11.

Usage:

    python3 scripts/gen_local_context_corpus.py OUT_DIR
        # writes the folder; OUT_DIR must not exist or must be empty. Two files
        # are left unreadable: run `--restore OUT_DIR` before deleting the folder
    python3 scripts/gen_local_context_corpus.py --restore OUT_DIR
    python3 scripts/gen_local_context_corpus.py --digest
        # prints the file count, byte counts and the folder digest
"""

from __future__ import annotations

import calendar
import hashlib
import os
import random
import re
import sys
import time
import unicodedata
import zlib
from pathlib import Path
from typing import Dict, Iterator, List, NamedTuple, Optional

SEED = 4417
NO_TIME_ON_DISK = 946684800  # 1 Jan 2000, for a path whose plan time is None

LARGE_BOOKING = "club/logs/booking-2026.log"
LARGE_SENSOR = "club/logs/pontoon-sensor.log"
LARGE: Dict[str, int] = {LARGE_BOOKING: 11 * 1024 * 1024, LARGE_SENSOR: 3 * 1024 * 1024}
EDGE_OFFSET = 1048576  # the 3 MiB file's fourth sentinel line holds this byte

BIN_PATH = "club/photos/slipway.bin"
SURVEY_PATH = "club/slipway/slipway-survey.txt"
NOT_TEXT = (SURVEY_PATH,)  # a text name over bytes that are not text (the `.bin` is skipped by its extension)
RAW_TEXT = ("home/ta/" + unicodedata.normalize("NFD", "கோழி-குழம்பு.md"),)  # written as given, not composed
UNREADABLE = ("club/finance/treasurer-private.md", "home/health/clinic-letter.txt")
NO_TIME = (
    "club/maintenance/old-fuel-log.txt",
    "club/safety/notices/notice-09-ladder.txt",
    "club/NOTES",
    "home/notes/loft-boxes.txt",
    "home/lists/old-wishes.txt",
)


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def nfd(text: str) -> str:
    return unicodedata.normalize("NFD", text)


# The Tamil names (ruling 3). `form` is the form the name is written in on disk.
# The two with a decomposable vowel sign (U+0BCA and U+0BCB) are built explicitly.
TAMIL_DIR = "home/ta/"
TAMIL_NAMES: Dict[str, Dict[str, str]] = {
    "grocery": {"name": nfc("மளிகை-பட்டியல்.txt"), "form": "either"},
    "rasam": {"name": nfc("கொள்ளு-ரசம்.md"), "form": "NFC"},  # U+0BCA composed
    "kuzhambu": {"name": nfd("கோழி-குழம்பு.md"), "form": "NFD"},  # U+0BCB decomposed
    "medicine": {"name": nfc("நினைவூட்டல்-மருந்து.txt"), "form": "either"},
    "school": {"name": nfc("பள்ளி-நினைவூட்டல்.md"), "form": "either"},
    "tea": {"name": nfc("தேநீர்-குறிப்பு.txt"), "form": "either"},
}


def tamil_path(key: str) -> str:
    return TAMIL_DIR + TAMIL_NAMES[key]["name"]


# ---------------------------------------------------------------------------
# Planted files: the cases cite their lines.
# ---------------------------------------------------------------------------

PLANTED: Dict[str, str] = {}


def plant(path: str, text: str) -> None:
    assert path not in PLANTED, path
    PLANTED[path] = text


plant("club/committee/minutes-2026-03.md", """\
# Committee minutes, 12 March 2026

Present: Oriel Dunmore (chair), Hallam Pryor, Maren Quillan, Garrick Tolliver, Isolde Marsh.
Apologies: Perrin Halloran.

## 1. Minutes of the last meeting

Agreed as a true record.

## 2. Treasurer's report

Balance at the bank 8,412 pounds. Mooring renewals are 31 paid, 5 outstanding.

## 3. Dinghy park

The two derelict dinghies in row C get a notice; if unclaimed by 30 April they go to the skip.

## 4. Pontoon gate

The latch on the pontoon gate is worn and the gate swings open in a westerly.
Agreed to order a stainless latch from Quillet and Varn Chandlers, 31 pounds 40, to be fitted by Hallam Pryor.
Proposed Hallam Pryor, seconded Oriel Dunmore.

## 5. Any other business

None.

Next meeting: 9 April 2026, 7:30 pm in the clubhouse.
""")

plant("club/committee/minutes-2026-04.md", """\
# Committee minutes, 9 April 2026

Present: Oriel Dunmore (chair), Hallam Pryor, Maren Quillan, Isolde Marsh, Perrin Halloran.
Apologies: Garrick Tolliver.

## 1. Minutes of the last meeting

Agreed as a true record.

## 2. Pontoon gate

The new latch was fitted by Hallam Pryor on 2 April and works, but the hinge pin on the pontoon gate is loose.
Tollow Boatyard quoted 85 pounds to weld it. Deferred to May until a second quote arrives.

## 3. Dinghy park

Both dinghies were claimed; no skip needed.

## 4. Regatta

Marshals are needed for the first Saturday in July. Isolde Marsh will draw up the rota.

Next meeting: 14 May 2026, 7:30 pm in the clubhouse.
""")

plant("club/committee/minutes-2026-05.md", """\
# Committee minutes, 14 May 2026

Present: Oriel Dunmore (chair), Hallam Pryor, Maren Quillan, Isolde Marsh, Garrick Tolliver.

## 1. Minutes of the last meeting

Agreed as a true record.

## 2. Regatta

The marshals' rota is agreed. Two more rescue boat drivers are still needed.

## 3. Secretary's note in Tamil

செயலாளர் குறிப்பு: அடுத்த கூட்டம் ஜூன் பத்தாம் தேதி.

## 4. Any other business

The kettle in the galley is replaced.
""")

plant("club/maintenance/slipway-log.md", """\
# Slipway log 2026

- 20 January 2026: slipway scrubbed and the green weed cleared by the volunteers.
- 3 March 2026: two concrete planks near the top edge patched with quick-set mortar.
- 22 April 2026: handrail repainted white.
- 14 June 2026: winch cable replaced, 12 mm galvanised, fitted by Tollow Boatyard, invoice FB-2291.
- 9 August 2026: lamp on the slipway post replaced.
- 5 October 2026: the slipway was closed for two days for the autumn spring tides.
""")

plant("club/maintenance/slipway-log-2025.md", """\
# Slipway log 2025

- 11 February 2025: slipway scrubbed and the green weed cleared by the volunteers.
- 3 May 2025: winch cable replaced, 10 mm galvanised, fitted by Tollow Boatyard, invoice FB-1874.
- 17 July 2025: two concrete planks near the top edge patched.
- 28 September 2025: handrail repainted white.
- 12 November 2025: the slipway was closed for a day after the gale.
""")

plant("club/safety/notices/notice-lifejacket-check.txt", """\
LIFEJACKET CHECK DAY

Pellan Creek Boat Club will check lifejackets on Saturday 18 April 2026, 10:00 to 13:00, at the clubhouse.
Bring your lifejacket. Gas cylinders are replaced free; a new automatic lifejacket is 64 pounds.
Questions to the safety officer, Perrin Halloran, 01632 960118.
""")

plant("club/safety/notices/notice-lifejacket-check-2025.txt", """\
LIFEJACKET CHECK DAY

Pellan Creek Boat Club will check lifejackets on Saturday 12 April 2025, 09:30 to 12:30, at the clubhouse.
Bring your lifejacket. Gas cylinders are replaced free; a new automatic lifejacket is 59 pounds.
Questions to the safety officer, Perrin Halloran, 01632 960118.
""")

plant("club/config/server.yaml", """\
# booking server: the live page of Pellan Creek Boat Club
host: booking.pellancreek.invalid
port: 8443
workers: 4
database: /var/lib/booking/live.db
log_file: /var/log/booking/live.log
""")

plant("club/config/server.staging.yaml", """\
# booking server: the test copy used before each release
host: booking-test.pellancreek.invalid
port: 9443
workers: 1
database: /var/lib/booking/test.db
log_file: /var/log/booking/test.log
""")

plant("home/notes/school-trip-letter-year4.md", """\
# School trip letter, Year 4

Dear parents,

Year 4 will visit the heritage railway. Trip date: Thursday 21 May.
Bring a packed lunch and a water bottle. The coach leaves at 8:45 and is back at 3:15.
The cost is 12 pounds, paid on the school app by 8 May.

Mrs Carrow, Year 4
""")

plant("home/notes/school-trip-letter-year6.md", """\
# School trip letter, Year 6

Dear parents,

Year 6 will spend a day at the outdoor centre. Trip date: Tuesday 9 June.
Bring a packed lunch, a waterproof coat and spare socks. The coach leaves at 8:15 and is back at 4:00.
The cost is 22 pounds, paid on the school app by 22 May.

Mr Ledger, Year 6
""")

plant("home/notes/grandmother-visit.md", """\
# Paati's visit

Paati stays with us for the week. We need clean sheets on the sofa bed and a second pillow.

பாட்டி வெள்ளிக்கிழமை வருகிறார். அவருக்கு ஒரு தலையணை வேண்டும்.

Pick her up from the bus station; she carries a small blue bag.
""")

# --- the Tamil-named files: short invented notes -------------------------------

plant(tamil_path("grocery"), """\
மளிகை பட்டியல்

அரிசி
பருப்பு
புளி
உப்பு
தேங்காய் எண்ணெய்
மிளகாய் தூள்
""")

plant(tamil_path("rasam"), """\
# கொள்ளு ரசம்

தேவையான பொருட்கள்: கொள்ளு, புளி, தக்காளி, பூண்டு, மிளகு, சீரகம்.

1. கொள்ளுவை வேக வைக்கவும்.
2. புளியைக் கரைத்து ஊற்றவும்.
3. கடைசியில் உப்பு சேர்க்கவும்.
""")

plant(tamil_path("kuzhambu"), nfd("""\
# கோழி குழம்பு

தேவையான பொருட்கள்: கோழி, வெங்காயம், தக்காளி, மிளகாய் தூள், உப்பு.

1. வெங்காயத்தை வதக்கவும்.
2. தக்காளியையும் கோழியையும் சேர்க்கவும்.
3. மிளகாய் தூள் போட்டு வேக வைக்கவும்.
"""))

plant(tamil_path("medicine"), "நாளை காலை மருந்து சாப்பிட வேண்டும்.\n")

plant(tamil_path("school"), """\
# பள்ளி நினைவூட்டல்

வெள்ளிக்கிழமை பள்ளிக்கு நீச்சல் உடை கொண்டு போக வேண்டும்.
""")

plant(tamil_path("tea"), "தேநீர் தூள் தீர்ந்துவிட்டது. கடையில் வாங்க வேண்டும்.\n")

# English twin of the grocery list: the same kind of file, another script.
plant("home/lists/grocery-list.txt", """\
Grocery list

rice
lentils
tamarind
salt
coconut oil
chilli powder
""")

# --- files that stand for the plan's special cases ----------------------------

plant("club/finance/treasurer-private.md", """\
# Treasurer's private note

Reserve fund: 6,400 pounds moved to the slipway account on 4 March, cheque code RF-7719.
Not for the newsletter until the AGM.
""")

plant("home/health/clinic-letter.txt", """\
Harbourside Clinic, appointment letter

Appointment 19 May at 10:15 with Dr Orsel, room 4. Quote code HC-3382 at the desk.
Bring the green folder.
""")

plant("club/NOTES", """\
things to remember
buy blue paint for the dinghy park signs
ask about the spare hoist strop
""")

plant("club/maintenance/old-fuel-log.txt", """\
fuel pontoon log, old
March: pump seal changed
April: hose swapped for a longer one
""")

plant("club/safety/notices/notice-09-ladder.txt", """\
LADDER NOTICE

The ladder at the end of pontoon B is for emergencies only. Do not use it to board.
Inspection of the ladder is due each September.
""")

plant("home/notes/loft-boxes.txt", """\
loft: three boxes of school books, one of old cables, the tent in the blue bag
""")

plant("home/lists/old-wishes.txt", """\
old wish list: a kite, a torch, walking boots
""")

# Parallel facts (path-prefix cases): the same kind of fact in club/ and home/, different values.
plant("club/clubhouse/boiler.md", """\
# Clubhouse boiler

Serviced on 10 February 2026 by Brennow Heating; next service due February 2027.
Pressure should read 1.2 bar when cold.
""")

plant("home/house/boiler.md", """\
# Boiler

Serviced on 21 September 2026 by Wenlow Heating; next service due September 2027.
Pressure should read 1.0 bar when cold.
""")

plant("club/clubhouse/keys.md", """\
# Clubhouse keys

The clubhouse door code is 4172. The key box for the rescue boat is behind the bar.
""")

plant("home/house/keys.md", """\
# House keys

The key safe by the back door has the code 6350. The shed key is on the hook in the pantry.
""")

plant("club/finance/insurance.md", """\
# Club insurance

The club's boat insurance renews on 1 March each year. Policy number PC-52210.
""")

plant("home/money/insurance.md", """\
# Home insurance

The house insurance renews on 14 August each year. Policy number HM-80931.
""")

# --- path-prefix: three more parallel facts (club/ and home/, different values) -----------------

plant("club/clubhouse/emergency.md", """\
# Emergency numbers

In an emergency at the club call the harbourmaster, Garrick Tolliver, on 01632 960177.
The coastguard liaison desk answers on 01632 960199.
""")

plant("home/house/emergency.md", """\
# Emergency numbers

In an emergency at home call Kavin's brother, Mahesh, on 01632 960266.
The plumber's out-of-hours line is 01632 960287.
""")

plant("club/clubhouse/wifi.txt", "Clubhouse wifi name: PellanGuest\nWifi password: anchorline47\n")
plant("home/house/wifi.txt", "Home wifi name: NilaArun\nWifi password: mangotree2026\n")

plant("club/clubhouse/utilities.md", """\
# Utilities

The electricity tariff is 27 pence per unit with Marrow Power.
The meter is in the boiler cupboard.
""")

plant("home/house/utilities.md", """\
# Utilities

The electricity tariff is 31 pence per unit with Ostrow Energy.
The meter is under the stairs.
""")

# --- kind: an answer file of one kind, and a file of another kind with the same words -----------

plant("club/finance/fuel-prices-2026.csv", """\
date,fuel,price_pence
2026-02-01,petrol,158
2026-03-01,diesel,171
2026-03-01,petrol,163
2026-04-01,diesel,169
""")

plant("club/finance/fuel-price-note.txt", """\
Fuel price note

On 2026-03-01 the diesel at the fuel pontoon cost 171 pence a litre, the dearest of the year so far.
The treasurer will review the pump price again in the summer.
""")

plant("club/logs/web/error-2026-05.log", """\
2026-05-02T10:02:11Z INFO booking id=BK-940500 member=M0120 status=confirmed
2026-05-03T09:14:02Z ERROR payment gateway timeout for booking BK-940512 (card declined twice)
2026-05-03T09:14:40Z INFO retry queued for booking BK-940512
2026-05-04T18:30:09Z WARN slow response from the tide service
2026-05-06T07:45:51Z INFO booking id=BK-940544 member=M0131 status=confirmed
""")

plant("club/maintenance/incident-note.md", """\
# Incident note

Booking BK-940512 failed in May with a payment gateway timeout. The member rebooked by phone.
""")

plant("club/maintenance/hoist-booking.txt", """\
Hoist booking

Members may book the hoist for hours between 9 and 17. The hoist hours are fixed by the harbourmaster.
""")

plant("club/events/slots-note.txt", """\
Slots note

Free slots on the hoist are shown on the board each Monday. Ask the secretary if you cannot see free slots.
""")

plant("home/notes/dentist-note.txt", """\
Dentist note

Arun's dentist appointment is on 8 July at 3:30 at the Harbourside Clinic. Please bring the red folder.
""")

plant("home/lists/appointments.tsv",
      "who\twhat\twhen\nArun\tdentist appointment\t8 July 3:30\nNila\teye test\t14 September 4:00\n"
      "Kavin\tphysiotherapy\t2 June 6:15\n")

# --- time-range: files inside and outside a window, and a file that has no planned time --------

for _path, _text in (
    ("club/maintenance/fuel-pump-2026.md", "# Fuel pump\n\nThe pump seal on the fuel pontoon was changed on 14 April 2026.\n"),
    ("club/maintenance/fuel-pump-2025.md", "# Fuel pump\n\nThe pump seal on the fuel pontoon was changed on 10 April 2025.\n"),
    ("club/safety/ladder-inspection-2026.md",
     "# Ladder inspection\n\nThe ladder at the end of pontoon B had its inspection on 3 September 2026 and passed.\n"),
    ("club/safety/ladder-inspection-2025.md",
     "# Ladder inspection\n\nThe ladder at the end of pontoon B had its inspection on 12 September 2025; a loose rung was noted.\n"),
    ("club/maintenance/hoist-strop-2026.md",
     "# Hoist strop\n\nThe spare hoist strop was bought on 20 October 2026 and hangs by the hoist.\n"),
    ("club/maintenance/hoist-strop-2025.md",
     "# Hoist strop\n\nThe worn hoist strop was cut up on 18 March 2025.\n"),
    ("home/house/wasp-nest-2026.md", "# Wasp nest\n\nA wasp nest in the loft was removed on 21 June 2026 by the pest man.\n"),
    ("home/house/wasp-nest-2025.md", "# Wasp nest\n\nA wasp nest by the shed was removed on 4 July 2025 by the pest man.\n"),
    ("home/notes/camping-2026.md", "# Camping\n\nWe packed the tent in the blue bag for the July trip on 2 July 2026.\n"),
    ("home/notes/camping-2025.md", "# Camping\n\nWe packed the tent in the blue bag for the July trip on 19 July 2025.\n"),
):
    plant(_path, _text)

plant("club/safety/ladder-inspection-followup.md",
      "# Ladder inspection, follow-up\n\nThe ladder inspection on pontoon B was repeated on 14 September 2026 by the safety officer.\n")
plant("home/house/wasp-nest-followup.md",
      "# Wasp nest, follow-up\n\nThe pest man came back on 15 June 2026 to look at the wasp nest in the loft.\n")

# The planned times of those ten files (the other files' times are drawn from the seed).
FIXED_TIMES = {
    "club/maintenance/fuel-pump-2026.md": (2026, 5, 20), "club/maintenance/fuel-pump-2025.md": (2025, 4, 10),
    "club/safety/ladder-inspection-2026.md": (2026, 9, 3), "club/safety/ladder-inspection-2025.md": (2025, 9, 12),
    "club/maintenance/hoist-strop-2026.md": (2026, 10, 20), "club/maintenance/hoist-strop-2025.md": (2025, 3, 18),
    "home/house/wasp-nest-2026.md": (2026, 6, 21), "home/house/wasp-nest-2025.md": (2025, 7, 4),
    "home/notes/camping-2026.md": (2026, 8, 3), "home/notes/camping-2025.md": (2025, 7, 19),
    # texts that carry a date inside a window while their time lies after it
    "club/safety/ladder-inspection-followup.md": (2026, 10, 12), "home/house/wasp-nest-followup.md": (2026, 7, 2),
    # the newest statements on their subjects
    "club/safety/slipway-open.txt": (2026, 11, 28), "club/maintenance/pontoon-lights-working.md": (2026, 11, 12),
    "home/house/dishwasher-guarantee-valid.md": (2026, 11, 3),
    # files the windows must not catch: the unreadable ones, the not-text ones and the large logs
    "club/finance/treasurer-private.md": (2026, 3, 5), "home/health/clinic-letter.txt": (2026, 4, 2),
    "club/slipway/slipway-survey.txt": (2026, 11, 10), LARGE_BOOKING: (2026, 11, 20), LARGE_SENSOR: (2026, 11, 21),
}

# Older copy -> newer copy: the older has the earlier planned time.
PAIRS = [
    ("club/members/members-2025.csv", "club/members/members-2026.csv"),
    ("club/maintenance/slipway-log-2025.md", "club/maintenance/slipway-log.md"),
    ("club/safety/notices/notice-lifejacket-check-2025.txt", "club/safety/notices/notice-lifejacket-check.txt"),
    ("club/maintenance/fuel-pump-2025.md", "club/maintenance/fuel-pump-2026.md"),
    ("club/safety/ladder-inspection-2025.md", "club/safety/ladder-inspection-2026.md"),
    ("club/maintenance/hoist-strop-2025.md", "club/maintenance/hoist-strop-2026.md"),
    ("home/house/wasp-nest-2025.md", "home/house/wasp-nest-2026.md"),
    ("home/notes/camping-2025.md", "home/notes/camping-2026.md"),
    ("club/clubhouse/hire-terms-2025.md", "club/clubhouse/hire-terms.md"),
    ("club/safety-archive/throwline.md", "club/safety/throwline.md"),
]

# --- name-vs-body: the name fits the question; the text does not state the fact, or states the opposite ---

plant("club/committee/budget-2027.md", "# Budget 2027\n\nThe committee has not yet discussed next year. This page is a placeholder.\n")
plant("home/money/holiday-fund-balance.txt", "Holiday fund\n\nTo be filled in after the statement arrives.\n")
plant("club/safety/fire-extinguisher-service-date.md", "# Extinguisher service\n\nThe service date is to be agreed with the supplier.\n")
plant("club/safety/fire-points.md", "# Fire points\n\nThe fire extinguisher is by the bar door and a second one is in the boat store.\n")
plant("club/committee/budget-2026.md", "# Budget 2026\n\nThe committee set the budget for the year at 9,400 pounds.\n")
plant("home/money/savings-balance.md", "# Savings\n\nThe savings balance is 2,310 pounds in the red account.\n")
plant("club/safety/slipway-open.txt",
      "SLIPWAY\n\nNotice of 28 November 2026: the slipway is closed until further notice because the ramp is cracked.\n")
plant("home/house/dishwasher-guarantee-valid.md",
      "# Dishwasher\n\nGuarantee expired: the two-year guarantee ended on 3 March 2026.\n")
plant("club/maintenance/pontoon-lights-working.md",
      "# Pontoon lights\n\nTwo of the four lights are out; the electrician comes on Friday.\n")

# --- literal: strings a word search would split or miss; a decoy holds the same tokens ----------

plant("club/maintenance/hoist-certificate.txt", "Hoist certificate\n\nCertificate no. LH/2026-0417/B, valid for twelve months from issue.\n")
plant("club/maintenance/certificate-draft.txt", "Certificate draft\n\nDraft numbering LH 2026 0417 B, not issued.\n")
plant("club/web/known-errors.md", "# Known errors\n\nThe page shows [BK-ERR:4012] when the card gateway refuses a payment.\n")
plant("club/web/support-note.md", "# Support note\n\nBK ERR 4012 means the card was refused; ring the secretary.\n")
plant("club/finance/grant-letter.txt", "Harbour Trust grant letter\n\nThe grant for the slipway repairs is \u00a31,250.00, paid in two halves.\n")
plant("club/finance/grant-note.txt", "Grant note\n\nThe trust paid 1,250.00 pounds to the club account in two halves.\n")

# --- one-file (heading), path-prefix (boundary) --------------------------------------------------

plant("club/clubhouse/hire-terms.md", """\
# Clubhouse hire terms

## Deposit

A deposit of 50 pounds is taken when the clubhouse is booked and returned after the check.

## Cleaning

Hirers sweep the floor, wipe the tables and take their rubbish home. Cleaning is checked by the steward at noon.

## Keys

Keys are collected from the steward and returned the same evening.
""")

plant("club/clubhouse/hire-terms-2025.md", """\
# Clubhouse hire terms

## Deposit

A deposit of 40 pounds is taken when the clubhouse is booked and returned after the check.

## Cleaning

Hirers sweep the floor and take their rubbish home. Cleaning is checked by the steward at nine the next morning.

## Keys

Keys are collected from the steward and returned the same evening.
""")

plant("club/safety/throwline.md", "# Throw line\n\nThe throw line is kept in the red box beside the slip. Check the coil each month.\n")
plant("club/safety-archive/throwline.md", "# Throw line (old page)\n\nThe throw line is kept in the boat store. Check the coil each year.\n")

# --- negative: near misses (a word one edit away from a query word) -------------------------------

plant("club/clubhouse/creek-wildlife.md", "# Creek wildlife\n\nPlease do not disturb the fauna on the mud banks at low water.\n")
plant("club/safety/rescue-note.md", "# Rescue note\n\nThe rescue boat drove out to the bar twice in May.\n")

# --- literal in a log folder, and the same literal outside it -------------------------------------

plant("club/logs/web/gateway-2026-06.log", """\
2026-06-01T07:55:02Z INFO booking id=BK-950188 member=M0109 status=confirmed
2026-06-02T08:11:40Z ERROR gateway code GW-0x7F3A refused the card for booking BK-950201
2026-06-02T08:12:15Z INFO retry queued for booking BK-950201
2026-06-03T12:40:09Z INFO booking id=BK-950230 member=M0127 status=confirmed
""")
plant("club/web/gateway-codes.md", "# Gateway codes\n\nGW-0x7F3A means the card issuer refused the payment; ring the secretary.\n")

# --- multi-source: two sections of one file ------------------------------------------------------

plant("club/events/regatta-plan-2026.md", """\
# Regatta plan 2026

## Start

The start gun fires at 11:00 from the committee boat.

## Teas

Teas are served from 12:30 in the clubhouse; a cake costs 2 pounds.

## Prizes

The Pellan Cup goes to the fastest dinghy in the cadet class.
""")


# ---------------------------------------------------------------------------
# Filler: fixed pools and a seeded generator per group.
# ---------------------------------------------------------------------------

FIRST = ["Oriel", "Perrin", "Maren", "Garrick", "Isolde", "Corin", "Lowena", "Edmund", "Tegan", "Rhodri",
         "Bertram", "Nell", "Alaric", "Sorrel", "Kenver", "Morwen", "Tristan", "Elowen", "Jago", "Demelza",
         "Piran", "Wenna", "Casper", "Ysella", "Brannoc"]
LAST = ["Dunmore", "Quillan", "Tolliver", "Marsh", "Halloran", "Carrick", "Venning", "Lowdon", "Trewin",
        "Ashgrove", "Pellow", "Rudd", "Kitto", "Sparrow", "Hendra", "Brook", "Lanyon", "Fenwick"]
BOATS = ["Curlew", "Dunlin", "Shearwater", "Petrel", "Merlin", "Ketch Ada", "Windrush", "Little Tern",
         "Sandpiper", "Fulmar", "Gannet", "Teal", "Osprey", "Kittiwake", "Redshank", "Plover"]


def rng_for(name: str) -> random.Random:
    return random.Random(SEED * 100003 + zlib.crc32(name.encode("utf-8")))


def phone(rng: random.Random) -> str:
    return "01632 960%03d" % rng.randint(0, 999)


def people(rng: random.Random, n: int, avoid=("Hallam Pryor",)) -> List[str]:
    out: List[str] = []
    while len(out) < n:
        name = rng.choice(FIRST) + " " + rng.choice(LAST)
        if name not in out and name not in avoid:
            out.append(name)
    return out


def members_csv(year: int) -> str:
    rng = rng_for("members")
    names = people(rng, 40)
    berths = ["%s%02d" % (rng.choice("ABC"), n) for n in range(1, 41)]
    rng.shuffle(berths)
    rows = ["member_id,name,class,berth,boat,joined,phone"]
    for i, name in enumerate(names):
        cls = rng.choice(["Full", "Full", "Family", "Junior", "Cadet"])
        rows.append("M%04d,%s,%s,%s,%s,%d,%s" % (101 + i, name, cls, berths[i], rng.choice(BOATS),
                                                  rng.randint(2009, 2025), phone(rng)))
    forced = "M0114,Hallam Pryor,Full,%s,Windrush,2014,01632 960145" % ("B12" if year == 2026 else "B07")
    rows.insert(14, forced)
    if year == 2025:
        rows = [r for r in rows if not r.startswith("M0140,")]
    return "\n".join(rows) + "\n"


def moorings_tsv() -> str:
    rng = rng_for("moorings")
    rows = ["berth\tpier\tlength_m\tdepth_m\tholder\tfee_pounds"]
    holders = people(rng, 30)
    for i in range(1, 37):
        pier = "ABC"[(i - 1) // 12]
        holder = holders[i % 30] if i % 6 else "vacant"
        rows.append("%s%02d\t%s\t%.1f\t%.1f\t%s\t%d" % (pier, (i - 1) % 12 + 1, pier,
                                                          rng.choice([6, 7, 8, 9, 10]) + rng.choice([0, 0.5]),
                                                          rng.choice([1.5, 2.0, 2.5]), holder,
                                                          rng.choice([480, 520, 560, 610])))
    return "\n".join(rows) + "\n"


def waiting_csv() -> str:
    rng = rng_for("waiting")
    rows = ["position,name,boat_length_m,since"]
    for i, name in enumerate(people(rng, 12), 1):
        rows.append("%d,%s,%.1f,2026-%02d-%02d" % (i, name, rng.choice([5, 6, 7, 8]) + rng.choice([0, 0.5]),
                                                  rng.randint(1, 10), rng.randint(1, 28)))
    return "\n".join(rows) + "\n"


MINUTES_ITEMS = [
    "The bar takings for the month were 1,190 pounds, which is up on last year.",
    "The grass round the dinghy park is cut every second Saturday by a volunteer.",
    "A member asked for another bench on the quay; the chair will price two.",
    "The rescue boat engine was serviced and the log is in the clubhouse.",
    "The cadet sailing course has eleven places and eight names so far.",
    "The front window of the clubhouse needs new putty before the winter.",
    "Rubbish bins on the quay are to be emptied on Mondays and Fridays in summer.",
    "A thank-you card from the school sailing day was read out and pinned up.",
    "The slipway rota has two gaps in August; volunteers to tell the secretary.",
    "The kitchen fridge was swapped for a donated one and the old one taken away.",
    "The newsletter will go out on the first of the month, by email and on paper.",
    "A member's boat on pier C has a long mooring line that trails in the water.",
    "The fire extinguishers were checked and tagged.",
    "The hall hire rate is to stay the same for another year.",
    "The Christmas supper numbers are 54 so far; the cook needs final numbers by 1 December.",
]


def minutes_files() -> Dict[str, str]:
    rng = rng_for("minutes")
    committee = ["Oriel Dunmore (chair)", "Hallam Pryor", "Maren Quillan", "Garrick Tolliver", "Isolde Marsh",
                 "Perrin Halloran"]
    names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November"]
    out: Dict[str, str] = {}
    days = {1: 15, 2: 12, 3: 12, 6: 10, 7: 8, 8: 12, 9: 9, 10: 14, 11: 11}  # month -> day of that month's meeting
    for n in (1, 2, 6, 7, 8, 9, 10):  # months 3, 4 and 5 are written by hand above
        day = days[n]
        present = ", ".join(rng.sample(committee, 5))
        body = ["# Committee minutes, %d %s 2026" % (day, names[n - 1]), "", "Present: " + present + ".", ""]
        for k, item in enumerate(rng.sample(MINUTES_ITEMS, 4), 1):
            body += ["## %d. Item" % k, "", item, ""]
        body.append("Next meeting: %d %s 2026, 7:30 pm in the clubhouse." % (days[n + 1], names[n]))
        out["club/committee/minutes-2026-%02d.md" % n] = "\n".join(body) + "\n"
    out["club/committee/agm-2025.md"] = (
        "# Annual general meeting 2025\n\nThe chair thanked the volunteers. Subscriptions stay as they are.\n"
        "Oriel Dunmore was re-elected as chair, with the rest of the committee unchanged.\n")
    out["club/committee/constitution.md"] = (
        "# Constitution\n\n1. The club's purpose is to share sailing and boating on Pellan Creek.\n"
        "2. Any person over 16 may apply for full membership.\n3. The committee has six members.\n"
        "4. The AGM is held in the last week of October.\n")
    return out


NOTICES = [
    ("fuel-pontoon", "FUEL PONTOON", "The fuel pontoon is open on Saturdays and Sundays, 10:00 to 16:00. No smoking."),
    ("rescue-boat", "RESCUE BOAT", "The rescue boat launches from pier A. Two trained drivers must be on the rota."),
    ("tide-times", "TIDES", "Check the tide table on the clubhouse wall before taking a keelboat down the creek."),
    ("night-sailing", "NIGHT SAILING", "Lights must be shown from sunset. Tell the duty officer before you go out."),
    ("fire", "FIRE", "The fire point is by the clubhouse door. Do not leave the galley stove alone."),
    ("hoist", "BOAT HOIST", "Book the hoist two days ahead. Only trained members may operate it."),
    ("first-aid", "FIRST AID", "The first aid box is in the galley. Tell the secretary when you use anything from it."),
    ("dogs", "DOGS", "Dogs on a lead on the quay and the pontoons, please."),
    ("ladder", "LADDER", "The ladder at the end of pontoon B is for emergencies only."),
    ("children", "CHILDREN", "Children under 12 wear a buoyancy aid on the pontoons at all times."),
    ("weather", "WEATHER", "No launching on the dinghy ramp when the wind is above Force 6."),
    ("slipway", "SLIPWAY", "Rinse your trailer after use. The slipway is slippery when the weed is wet."),
]


def notice_files() -> Dict[str, str]:
    out = {}
    for n, (slug, title, body) in enumerate(NOTICES, 1):
        if slug == "ladder":
            continue  # written by hand above (notice-09-ladder.txt), a file with no time
        out["club/safety/notices/notice-%02d-%s.txt" % (n, slug)] = "%s\n\n%s\nSafety officer: Perrin Halloran.\n" % (
            title, body)
    out["club/safety/risk-assessment.md"] = (
        "# Risk assessment\n\n| Hazard | Control |\n| --- | --- |\n| Slipway weed | scrub twice a year |\n"
        "| Fuel pontoon | extinguisher, no smoking |\n| Cold water | buoyancy aids, rescue boat |\n")
    out["club/safety/lifejackets.md"] = (
        "# Lifejackets\n\nAutomatic lifejackets are serviced once a year. Children's ones are in the red locker.\n")
    return out


NEWS = [
    "The regatta entry list is open; please sign the sheet in the clubhouse.",
    "Thanks to everyone who helped with the spring clean of the clubhouse.",
    "The cadet course starts after the Easter holiday; parents are welcome to watch.",
    "A pair of oystercatchers is nesting on the far shingle; give them room.",
    "New hot water urn in the galley, bought with the raffle money.",
    "The quiz night was won by the team from pier B, by two points.",
    "Please return borrowed oars to the rack by the hoist.",
    "The car park gate is locked at 10 pm in the winter months.",
]


def newsletters() -> Dict[str, str]:
    rng = rng_for("news")
    out = {}
    for n in range(1, 7):
        items = rng.sample(NEWS, 3)
        out["club/events/newsletter-2026-%02d.md" % n] = "# Newsletter, month %d\n\n%s\n" % (
            n, "\n\n".join(items))
    out["club/events/regatta-2026.md"] = (
        "# Regatta 2026\n\nFirst Saturday in July. Entries close two weeks before.\nUnrigging of the cadet dinghies starts at 17:00.\n")
    out["club/events/supper-notice.txt"] = "Christmas supper: Saturday 12 December, 7 pm. Ask the cook for the menu.\n"
    return out


def small_logs() -> Dict[str, str]:
    """Server logs of the booking page: ten small ones (six this year, four of last)."""
    out = {}
    for (year, month) in [(2026, m) for m in range(1, 7)] + [(2025, m) for m in range(9, 13)]:
        rng = rng_for("log%d%02d" % (year, month))
        lines = []
        for i in range(60):
            day = 1 + i // 2
            lines.append("%d-%02d-%02dT%02d:%02d:%02dZ %s booking id=BK-%06d member=M%04d berth=%s%02d status=%s ms=%d" % (
                year, month, day, rng.randint(6, 21), rng.randint(0, 59), rng.randint(0, 59),
                rng.choice(["INFO", "INFO", "INFO", "WARN"]), rng.randint(1, 999999), rng.randint(101, 140),
                rng.choice("ABC"), rng.randint(1, 12), rng.choice(["confirmed", "confirmed", "waitlisted", "cancelled"]),
                rng.randint(8, 190)))
        folder = "club/logs/archive/2025/" if year == 2025 else "club/logs/web/"
        out["%saccess-%d-%02d.log" % (folder, year, month)] = "\n".join(lines) + "\n"
    return out


def maintenance_files() -> Dict[str, str]:
    rng = rng_for("maintenance")
    jobs = ["checked the mooring chain on pier %s", "replaced a cleat on berth %s", "greased the hoist wheels",
            "swept the quay after the gale", "topped up the sand bucket at %s", "cleared the drain by the galley",
            "tested the pontoon lights", "repaired a fender on pier %s"]
    lines = ["# Maintenance log 2026", ""]
    for i in range(70):
        job = rng.choice(jobs)
        if "%s" in job:
            job = job % rng.choice(["A", "B", "C"])
        lines.append("- %02d %s 2026: %s" % (rng.randint(1, 28), rng.choice(["Jan", "Feb", "Mar", "Apr", "May", "Jun"]), job))
    return {
        "club/maintenance/maintenance-log.md": "\n".join(lines) + "\n",
        "club/maintenance/boat-hoist.md": "# Boat hoist\n\nSafe working load 2 tonnes. Slings are checked every March.\n",
        "club/maintenance/fuel-pontoon.txt": "Fuel pontoon: pump serviced in the autumn; the hose is 12 m long.\n",
    }


def web_files() -> Dict[str, str]:
    out = {}
    out["club/web/README.md"] = (
        "# Booking page\n\nThe booking page lets members reserve a guest berth or the hoist.\n"
        "Run `python3 src/booking.py` with a config file from `config/`.\n")
    out["club/web/src/booking.py"] = '''\
"""The booking page's request handler (an invented sketch)."""

import json


def load_config(path):
    with open(path) as handle:
        return json.load(handle)


def free_slots(slots, taken):
    return [slot for slot in slots if slot not in taken]


def confirm(member_id, slot):
    return {"member": member_id, "slot": slot, "status": "confirmed"}
'''
    out["club/web/src/slots.py"] = '''\
"""Slot arithmetic for the hoist and the guest berths."""

HOUR = 60


def slot_length(kind):
    return {"hoist": 2 * HOUR, "guest": 24 * HOUR}[kind]
'''
    out["club/web/src/tides.js"] = '''\
// Tide helper for the booking page. Heights are invented.
function highWater(day) {
  return 4.2 + 0.3 * Math.sin(day / 7);
}

module.exports = { highWater };
'''
    out["club/web/config/booking.json"] = (
        '{\n  "slots_per_day": 12,\n  "hoist_hours": [9, 17],\n  "guest_berths": ["G1", "G2", "G3"],\n'
        '  "contact": "bookings@pellancreek.invalid"\n}\n')
    out["club/web/config/tides.toml"] = '[tides]\nsource = "tide-table.invalid"\nunit = "metres"\nschema = "tidetab-2.3.1-rc.2"\n'
    out["club/web/templates/page.html"] = (
        '<!doctype html>\n<html>\n<head><title>Book a berth</title></head>\n<body>\n'
        '<h1>Pellan Creek Boat Club</h1>\n<p>Choose a day and a slot.</p>\n</body>\n</html>\n')
    return out


def finance_files() -> Dict[str, str]:
    rng = rng_for("finance")
    rows = ["date,item,amount_pounds"]
    for i in range(36):
        rows.append("2026-%02d-%02d,%s,%d.%02d" % (rng.randint(1, 10), rng.randint(1, 28),
                                                  rng.choice(["rope", "paint", "fuel", "bar stock", "cleaning", "stationery",
                                                              "hoist inspection", "insurance excess"]),
                                                  rng.randint(5, 400), rng.choice([0, 20, 40, 50, 75, 99])))
    return {
        "club/finance/expenses-2026.csv": "\n".join(rows) + "\n",
        "club/finance/fees-2026.md": "# Fees 2026\n\nFull member 180 pounds, family 260, junior 60, cadet 35.\n",
    }


def clubhouse_files() -> Dict[str, str]:
    rng = rng_for("clubhouse")
    rota = ["date,duty_officer,bar"]
    for i in range(20):
        a, b = rng.sample(people(rng, 6), 2)
        rota.append("2026-%02d-%02d,%s,%s" % (5 + i // 7, 1 + (i * 4) % 28, a, b))
    stock = ["item\tcrates\tprice_pounds"]
    for item in ["lager", "bitter", "cider", "ginger beer", "crisps", "tea", "coffee"]:
        stock.append("%s\t%d\t%.2f" % (item, rng.randint(1, 9), rng.choice([1.2, 1.8, 2.5, 3.0, 3.6])))
    return {"club/clubhouse/rota.csv": "\n".join(rota) + "\n",
            "club/clubhouse/bar-stock.tsv": "\n".join(stock) + "\n"}


def letter_files() -> Dict[str, str]:
    """Welcome letters to new members, and the school's monthly newsletters for the family's folder."""
    rng = rng_for("letters")
    out = {}
    for n, name in enumerate(people(rng, 8), 1):
        out["club/members/letters/welcome-%02d.txt" % n] = (
            "Dear %s,\n\nWelcome to Pellan Creek Boat Club. Your berth will be confirmed by the harbourmaster "
            "within a week. The safety briefing is on the first Sunday of the month.\n\nIsolde Marsh, secretary\n"
            % name.split(" ")[0])
    for n in range(1, 7):
        topics = rng.sample(["The choir sang at the harvest assembly.", "Book fair next week in the hall.",
                             "Please label every coat and water bottle.", "The Year 3 class planted bulbs.",
                             "Football club moves to Wednesday after school.", "Lost property is in the office.",
                             "The art show opens on the last Friday of the month.", "Swimming starts for Year 4."], 3)
        out["home/school/newsletter-%02d.md" % n] = "# School newsletter %d\n\n%s\n" % (n, "\n\n".join(topics))
    for pier, text in (("A", "Pier A: berths A01 to A12, the deepest water, the rescue boat berth at the end."),
                       ("B", "Pier B: berths B01 to B12, the fuel pontoon and the emergency ladder."),
                       ("C", "Pier C: berths C01 to C12, the shallowest water; check the tide before you leave.")):
        out["club/moorings/pier-%s.txt" % pier] = text + "\n"
    return out


def contacts_tsv() -> str:
    rng = rng_for("contacts")
    rows = ["role\tname\tphone"]
    for role, name in zip(["chair", "secretary", "treasurer", "safety officer", "harbourmaster"],
                          ["Oriel Dunmore", "Isolde Marsh", "Maren Quillan", "Perrin Halloran", "Garrick Tolliver"]):
        rows.append("%s\t%s\t%s" % (role, name, phone(rng)))
    return "\n".join(rows) + "\n"


HOME_JOURNAL = [
    "Rained all morning. Nila and Arun built a den under the stairs.",
    "Arun lost a tooth at breakfast; the tooth fairy is on notice.",
    "Walked on the quay after tea and watched the boats come in on the tide.",
    "Kavin fixed the squeaky door. Anitha made a big pot of sambar.",
    "School photographs came home. Nila thinks hers is terrible.",
    "A heron stood in the creek for an hour, perfectly still.",
    "Bin day. The green bin lid has cracked again.",
    "Library books are due on Friday; Arun has not finished his.",
    "Cold snap; the garden tap is wrapped in an old towel.",
    "Paati rang and asked for a photograph of the new curtains.",
    "Football in the garden until it was too dark to see the ball.",
    "A parcel for next door came to us; delivered it after lunch.",
]


def home_files() -> Dict[str, str]:
    rng = rng_for("home")
    out = {}
    for n in range(1, 13):
        entries = rng.sample(HOME_JOURNAL, 3)
        out["home/notes/journal-2026-%02d.md" % n] = "# Journal, 2026-%02d\n\n%s\n" % (
            n, "\n".join("- %02d: %s" % (rng.randint(1, 28), e) for e in entries))
    for w in range(1, 7):
        items = rng.sample(["bread", "milk", "eggs", "bananas", "rice", "onions", "tomatoes", "yoghurt", "tea bags",
                            "apples", "carrots", "cheese", "oats", "butter"], 6)
        out["home/lists/shopping-2026-w%02d.txt" % w] = "\n".join(items) + "\n"
    out["home/lists/packing-list.txt"] = "swimming kit\nsun cream\ntowels\nbooks for the car\n"
    out["home/lists/birthday-list.txt"] = "Nila: 3 March\nArun: 28 July\nPaati: 19 November\n"
    rows = ["date,bill,amount_pounds"]
    for m in range(1, 11):
        rows.append("2026-%02d-05,electricity,%d.%02d" % (m, rng.randint(55, 120), rng.choice([0, 15, 30, 45, 80])))
        rows.append("2026-%02d-12,water,%d.%02d" % (m, rng.randint(24, 40), rng.choice([0, 10, 50])))
    out["home/money/bills-2026.csv"] = "\n".join(rows) + "\n"
    out["home/money/budget-2026.csv"] = "month,food,energy,fun\n" + "\n".join(
        "%s,%d,%d,%d" % (m, rng.randint(300, 420), rng.randint(90, 160), rng.randint(40, 120))
        for m in ["jan", "feb", "mar", "apr", "may", "jun"]) + "\n"
    out["home/money/receipts.txt"] = "washing machine receipt: keep until 2029\nnew school shoes, Arun: 31 pounds\n"
    out["home/money/tax-notes.md"] = "# Tax notes\n\nThe return is due on 31 January. Anitha keeps the papers in the blue file.\n"
    out["home/house/repairs.md"] = "# Repairs\n\n- the bathroom tap drips; washer ordered\n- a slate slipped by the chimney\n"
    out["home/house/bins.txt"] = "Black bin on Thursdays, green bin every other Monday.\n"
    out["home/health/vaccinations.md"] = "# Vaccinations\n\nArun: booster at 5 done. Nila: school nurse visit in spring.\n"
    out["home/car/car-notes.md"] = "# Car notes\n\nTyre pressure 32 psi front, 34 rear. The MOT is in the autumn.\n"
    out["home/trips/summer-2026.md"] = "# Summer trip\n\nA week by the sea with a cottage near a lighthouse. Travel by train.\n"
    out["home/recipes/dal.md"] = "# Dal\n\nBoil one cup of lentils with turmeric. Temper with mustard seeds and curry leaves.\n"
    out["home/recipes/pancakes.md"] = "# Pancakes\n\nOne cup of flour, one egg, one cup of milk. Rest for half an hour.\n"
    out["home/TODO"] = "ring the plumber\nbook the dentist\nrenew the library card\n"
    out["home/contacts.tsv"] = "name\tphone\nWenlow Heating\t01632 960233\nDr Orsel's desk\t01632 960402\n"
    return out


# ---------------------------------------------------------------------------
# The not-text file and the plan.
# ---------------------------------------------------------------------------

def bin_bytes() -> bytes:
    rng = rng_for("bin")
    data = bytearray(rng.getrandbits(8) for _ in range(2048))
    marker = b"\x00PHOTO-OF-THE-SLIP-LOOKING-NORTH\x00"
    data[1000:1000 + len(marker)] = marker
    for i in (0, 1, 2, 3, 500, 1500, 2047):
        data[i] = 0
    return bytes(data)


HANDBOOK_PATH = "club/history/club-handbook.md"
HANDBOOK_SENTENCES = [
    "Members are asked to keep the clubhouse tidy and to leave the galley as they found it.",
    "The committee meets in the clubhouse on the second weekday evening of most months.",
    "New members are introduced at the next open evening and are shown the safety equipment.",
    "A buoyancy aid must be worn on the pontoons by every child and by every adult in a dinghy.",
    "The harbourmaster decides where a visiting boat may lie and for how long.",
    "Subscriptions fall due at the start of the club year and a reminder goes out by post.",
    "Volunteers are the club's strength, and every member is asked to give two working days a year.",
    "Dogs are welcome on the quay on a lead but not in the galley.",
    "Ropes, fenders and lifejackets are stored in the boat store and signed out on the board.",
    "The bar is run by the members' rota and the profit goes towards the maintenance fund.",
    "Please park in the car park behind the clubhouse and leave the lane clear for the trailers.",
    "Racing is under the club's own sailing instructions, posted on the board before each race.",
    "The tide tables are pinned beside the door and a copy is kept on the booking page.",
    "Guests of members are welcome for a day and are asked to sign the visitors' book.",
    "The galley is stocked for race days and for the supper evenings in the winter months.",
    "Anyone who sees a boat adrift should tell the harbourmaster or a member of the committee at once.",
    "Moorings are let by the season and may not be lent without the harbourmaster's word.",
    "The newsletter goes to every member and carries the notices of the committee.",
    "Trailers are kept in the dinghy park and each is marked with its owner's sail number.",
    "The club has no paid staff; the stewards are volunteers who are thanked at the annual dinner.",
    "Complaints are best put in writing to the secretary, who brings them to the committee.",
    "Fuel is sold from the fuel pontoon during the hours posted at the pump.",
    "The noticeboard in the lobby holds the duty list, the tide tables and the weather forecast.",
    "Children under twelve must be with an adult when they are on the pontoons.",
    "Hot drinks are served from the galley hatch after each race and the mugs are washed by the crew.",
    "Training days for new helms run through the spring and are open to all members.",
    "The painting of the dinghy park signs is done each spring by a team of volunteers.",
    "Visitors from other clubs are welcome to race with a handicap agreed by the race officer.",
]
HANDBOOK_SECTIONS = [
    "Welcome", "Joining", "Using the pontoons", "Racing", "The clubhouse", "Moorings", "Volunteers",
    "Safety afloat", "Boats ashore", "The galley and the bar", "Training", "Notices and news",
]
HANDBOOK_FACTS = {
    # section number (1-based) -> the sentence that stands on its own line
    1: "The club's burgee is a white heron on a green field.",
    2: "The club's winter storage yard holds sixty boats, and the yard gate shuts at six in the evening.",
    11: "Cadet sailing is on Wednesday evenings, and the first cadet race is in the last week of April.",
    12: "The annual prize-giving dinner is held on the second Saturday of November at the Quayside hall.",
}


def handbook_text() -> str:
    """About 15,000 bytes of prose with headings; four planted sentences on lines of their own, two near the
    start and two near the end (the pairs are 1 with 11 and 2 with 12)."""
    rng = rng_for("handbook")
    out = ["# Pellan Creek Boat Club handbook", "",
           "This handbook is for members, new and old. It says how the club runs and what is asked of you.", ""]
    for n, title in enumerate(HANDBOOK_SECTIONS, 1):
        out += ["## %d. %s" % (n, title), ""]
        if n in HANDBOOK_FACTS:
            out += [HANDBOOK_FACTS[n], ""]
        for _ in range(3):
            out += [" ".join(rng.sample(HANDBOOK_SENTENCES, 4)), ""]
    text = "\n".join(out)
    assert 12000 <= len(text.encode("utf-8")) <= 20000, len(text.encode("utf-8"))
    return text


def survey_bytes() -> bytes:
    """A text-named file whose bytes are not text: NUL bytes and invalid UTF-8 round one ASCII line."""
    rng = rng_for("survey")

    def junk(n: int) -> bytes:
        return bytes((b if b not in (10, 13) else 1) for b in (rng.randrange(256) for _ in range(n)))

    head = b"SLIPWAY SURVEY\n" + b"\x00\xff\xfe\xc3\x28" + junk(300) + b"\n"
    mid = b"slipway-gate-code 5521 noted by the surveyor\n"
    tail = junk(200) + b"\x00\x80\xc0\xaf" + junk(300) + b"\n"
    return head + mid + tail


def build_corpus(seed: int = SEED) -> Dict[str, bytes]:
    """Every small file of the folder, path -> bytes, sorted by path (the two large files are not here)."""
    assert seed == SEED, "the pinned folder is of seed %d" % SEED
    files: Dict[str, str] = dict(PLANTED)

    def add(path: str, text: str) -> None:
        assert path not in files, path
        files[path] = text

    add("club/members/members-2026.csv", members_csv(2026))
    add("club/members/members-2025.csv", members_csv(2025))
    add("club/members/joining-form.md", "# Joining form\n\nName, address, boat, and the class of membership you want.\n"
                                        "Send it to the secretary with a cheque or ask for the bank details.\n")
    add("club/members/committee-contacts.tsv", contacts_tsv())
    add("club/moorings/moorings.tsv", moorings_tsv())
    add("club/moorings/mooring-rules.md", "# Mooring rules\n\nKeep your lines tidy and your fenders out. "
                                          "Tell the harbourmaster before you lend your berth.\n")
    add("club/moorings/waiting-list.csv", waiting_csv())
    for group in (minutes_files(), notice_files(), newsletters(), small_logs(), maintenance_files(), web_files(),
                  finance_files(), clubhouse_files(), home_files(), letter_files()):
        for path, text in group.items():
            add(path, text)
    add(HANDBOOK_PATH, handbook_text())
    encoded = {path: (text if path in RAW_TEXT else nfc(text)).encode("utf-8") for path, text in files.items()}
    encoded[BIN_PATH] = bin_bytes()
    encoded[SURVEY_PATH] = survey_bytes()
    return {path: encoded[path] for path in sorted(encoded)}


_MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December"]
# The forms of a full date that the generator writes (and that the rule on planned times looks for).
DATE_FORMS = (
    re.compile(r"\b(\d{1,2}) (%s) (\d{4})\b" % "|".join(_MONTH_NAMES)),
    re.compile(r"\b(\d{1,2}) (Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{4})\b"),
    re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)"),
)


def latest_date(text: str) -> Optional[int]:
    """Seconds since the epoch (00:00 UTC) of the latest full date written in the text, or None."""
    best: Optional[int] = None
    for form, regex in enumerate(DATE_FORMS):
        for m in regex.finditer(text):
            if form == 2:
                y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            else:
                y, d = int(m.group(3)), int(m.group(1))
                names = _MONTH_NAMES if form == 0 else [n[:3] for n in _MONTH_NAMES]
                mo = names.index(m.group(2)) + 1
            if not (1 <= mo <= 12 and 1 <= d <= 31):
                continue
            t = calendar.timegm((y, mo, d, 0, 0, 0))
            if best is None or t > best:
                best = t
    return best


NINE_THIRTY = 9 * 3600 + 30 * 60


class Plan(NamedTuple):
    files: Dict[str, bytes]           # every small file, as written
    mtimes: Dict[str, Optional[int]]  # every path (small and large): seconds since the epoch, or None
    unreadable: List[str]             # written, then chmod 000
    large: Dict[str, int]             # path -> exact size in bytes
    no_time_on_disk: int


def _fixed(spec) -> int:
    if len(spec) == 3:
        return calendar.timegm((spec[0], spec[1], spec[2], 9, 30, 0))
    return calendar.timegm(spec)


def build_plan(seed: int = SEED) -> Plan:
    files = build_corpus(seed)
    for path in NO_TIME + UNREADABLE:
        assert path in files, path
    end = calendar.timegm((2026, 11, 24, 23, 59, 59))
    mtimes: Dict[str, Optional[int]] = {}
    for path in sorted(list(files) + list(LARGE)):
        if path in NO_TIME:
            mtimes[path] = None
            continue
        if path in FIXED_TIMES:
            t = _fixed(FIXED_TIMES[path])
        else:
            if "2025" in path:
                lo, hi = calendar.timegm((2025, 1, 1, 0, 0, 0)), calendar.timegm((2025, 12, 31, 23, 59, 59))
            elif "2026" in path:
                lo, hi = calendar.timegm((2026, 1, 1, 0, 0, 0)), end
            else:
                lo, hi = calendar.timegm((2025, 1, 1, 0, 0, 0)), end
            rng = rng_for("mtime:" + path)
            t = rng.randint(lo, hi)
            latest = latest_date(files[path].decode("utf-8", "replace")) if path in files else None
            if latest is not None and t < latest + NINE_THIRTY:
                t = latest + NINE_THIRTY + rng.randint(0, 20 * 86400)
                t = min(t, max(end, latest + NINE_THIRTY))
        mtimes[path] = t
    for older, newer in PAIRS:
        assert older in files and newer in files, (older, newer)
        if mtimes[newer] <= mtimes[older]:
            assert newer not in FIXED_TIMES, (older, newer)
            mtimes[newer] = mtimes[older] + rng_for("pair:" + newer).randint(30, 120) * 86400
    for path, spec in FIXED_TIMES.items():
        assert path in mtimes, path
        latest = latest_date(files[path].decode("utf-8", "replace")) if path in files else None
        assert latest is None or mtimes[path] >= latest, path
    return Plan(files, mtimes, list(UNREADABLE), dict(LARGE), NO_TIME_ON_DISK)


# ---------------------------------------------------------------------------
# The large files: line by line from the seed.
# ---------------------------------------------------------------------------

SENTINELS: Dict[str, Dict[str, str]] = {
    LARGE_BOOKING: {
        "first": "NOTICE audit marker amberlight-first: the booking counter was reset to zero by the harbourmaster, change ref CR-2026-0001",
        "q1": "NOTICE audit marker driftnet-quarter: berth A07 was reassigned to the cadet fleet by the harbourmaster, change ref CR-2026-0231",
        "mid": "WARN audit marker hollowbell-middle: berth C22 was double booked for the regatta weekend and one booking moved, change ref CR-2026-0517",
        "q3": "WARN audit marker tidewall-threequarter: guest berth G2 was withdrawn after its chain failed inspection, change ref CR-2026-0788",
        "last": "NOTICE audit marker saltgrass-last: the booking page was closed for the winter by the harbourmaster, change ref CR-2026-0999",
    },
    LARGE_SENSOR: {
        "first": "NOTE marker driftwood-first: the sensor array was installed on pontoon A and calibrated, ref PS-0001",
        "mid": "NOTE marker coldtide-middle: depth probe 3 was replaced after it read 0 cm for two days, ref PS-0412",
        "edge": "NOTE marker blockedge-seam: probe 2 reported 212 cm at low water and was checked by hand with a pole, ref PS-0731",
        "last": "NOTE marker lastlight-final: the array was switched to winter mode, ref PS-0999",
    },
}
TAIL = 300
T0 = calendar.timegm((2026, 1, 1, 0, 0, 3))


def _stamp(t: int) -> str:
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % tuple(time.gmtime(t)[:6])


def _sentinel(path: str, which: str, t: int, total: int) -> bytes:
    base = "%s %s" % (_stamp(t), SENTINELS[path][which])
    if total <= len(base) + 1:
        return (base + "\n").encode("ascii")
    pad = total - len(base) - 6  # " pad=" + the pad + "\n"
    assert pad >= 0, (path, which, total, len(base))
    return (base + " pad=" + "." * pad + "\n").encode("ascii")


def large_lines(path: str, seed: int = SEED) -> Iterator[bytes]:
    """The lines (each ends with a newline) of a large file; the sizes and the sentinel positions are exact."""
    size = LARGE[path]
    sensor = path == LARGE_SENSOR
    rng = random.Random(seed * 1000 + (2 if sensor else 1))
    pending = [("mid", size // 2)] + ([("edge", EDGE_OFFSET)] if sensor else
                                       [("q1", size // 4), ("q3", 3 * size // 4)])
    pending.sort(key=lambda item: item[1])
    t = T0
    pos = 0
    first = _sentinel(path, "first", t, 0)
    yield first
    pos += len(first)
    count = 0
    while size - pos > TAIL:
        t += rng.randint(1, 900 if sensor else 360)
        count += 1
        if sensor:
            normal = "%s INFO probe=P%d depth_cm=%d temp_c=%.1f seq=%d\n" % (
                _stamp(t), rng.randint(1, 4), rng.randint(60, 340), rng.uniform(3, 19), count)
        else:
            normal = "%s %s booking id=BK-%06d member=M%04d berth=%s%02d status=%s ms=%d\n" % (
                _stamp(t), rng.choice(["INFO", "INFO", "INFO", "WARN"]), count, rng.randint(101, 140),
                rng.choice("ABC"), rng.randint(1, 12), rng.choice(["confirmed", "confirmed", "waitlisted", "cancelled"]),
                rng.randint(8, 190))
        raw = normal.encode("ascii")
        if pending and pos + len(raw) > pending[0][1] - 20:
            which, offset = pending.pop(0)
            raw = _sentinel(path, which, t, max(len(raw), offset - pos + 20))
        yield raw
        pos += len(raw)
    last = _sentinel(path, "last", t + 1, size - pos)
    assert len(last) == size - pos and not pending, (path, pos, size)
    yield last


def large_sha256(path: str) -> str:
    h = hashlib.sha256()
    for line in large_lines(path):
        h.update(line)
    return h.hexdigest()


def corpus_digest(plan: Optional[Plan] = None) -> str:
    """sha256 over every path (UTF-8, as written), its bytes (for a large file its size and the sha256 taken
    while streaming) and its planned time."""
    plan = plan or build_plan()
    h = hashlib.sha256()
    for path in sorted(plan.mtimes):
        h.update(path.encode("utf-8") + b"\0")
        if path in plan.large:
            h.update(("LARGE %d %s" % (plan.large[path], large_sha256(path))).encode("ascii"))
        else:
            h.update(plan.files[path])
        h.update(b"\0" + ("none" if plan.mtimes[path] is None else str(plan.mtimes[path])).encode("ascii") + b"\0")
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Writing and cleaning up.
# ---------------------------------------------------------------------------

def restore_permissions(out_dir) -> None:
    """Make the folder readable and removable again (directories rwx, files rw)."""
    out_dir = Path(out_dir)
    if not out_dir.exists():
        return
    for root, dirs, names in os.walk(str(out_dir)):
        os.chmod(root, 0o755)
        for name in names:
            full = os.path.join(root, name)
            if not os.path.islink(full):
                os.chmod(full, 0o644)


def make_unreadable(out_dir, plan: Optional[Plan] = None) -> None:
    plan = plan or build_plan()
    for path in plan.unreadable:
        os.chmod(str(Path(out_dir) / path), 0o000)


class Written(NamedTuple):
    plan: Plan
    unreadable: List[str]  # the paths made unreadable (relative, as in the plan)


def write_corpus(out_dir, seed: int = SEED) -> Written:
    out_dir = Path(out_dir)
    if out_dir.exists() and any(out_dir.iterdir()):
        raise SystemExit("refusing to write into a folder that is not empty: %s" % out_dir)
    plan = build_plan(seed)
    try:
        for path, data in plan.files.items():
            target = out_dir / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        for path in plan.large:
            target = out_dir / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(str(target), "wb") as handle:
                for line in large_lines(path, seed):
                    handle.write(line)
        for path, stamp in plan.mtimes.items():
            when = plan.no_time_on_disk if stamp is None else stamp
            os.utime(str(out_dir / path), (when, when))
        make_unreadable(out_dir, plan)
    except BaseException:
        restore_permissions(out_dir)
        raise
    return Written(plan, list(plan.unreadable))


def main(argv: List[str]) -> int:
    if argv == ["--digest"]:
        plan = build_plan()
        small = sum(len(v) for v in plan.files.values())
        print("files=%d small_files=%d small_bytes=%d large=%s folder_sha256=%s" % (
            len(plan.mtimes), len(plan.files), small, ",".join("%s:%d" % kv for kv in sorted(plan.large.items())),
            corpus_digest(plan)))
        return 0
    if len(argv) == 2 and argv[0] == "--restore":
        restore_permissions(argv[1])
        return 0
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__.split("Usage:")[1], file=sys.stderr)
        return 2
    written = write_corpus(Path(argv[0]))
    print("wrote %d files; %d left unreadable (run --restore before deleting)" % (
        len(written.plan.mtimes), len(written.unreadable)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
