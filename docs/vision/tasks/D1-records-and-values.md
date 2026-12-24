# D1. Records with declared values

- **Step:** D1 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for B1c, D0, VD-57, and answers to VQ-113 and VQ-119
- **Depends on:** B1c, D0
- **Tools first:** T-10, T-11, T-13
- **Needs from the maintainer:** [VD-57](../decisions.md); a word on VQ-113 (table below)
- **Size:** L: about 1,200 lines (a guess). Likely to be cut in two: records and title, then values
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges, and takes the phone figures
- **What moves:** section kinds 10 and 11 of B1's table, a kind of change `put_record`, a declaration in `meta`, contracts, the package number. Each is the maintainer's. Folders of files do not change
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Before this task can start

Both answers change what is written to disk. A builder who guesses writes a format.

| Question | What would answer it |
| --- | --- |
| **[VQ-113](../open-questions.md): may a record have several values of one name** (sizes 38 to 44)? The specification has one value a name; the design stores many, marked as this engine's own, and such a question then cannot be sent to another machine | The first real catalogue: count its fields with several values, and what its customers do with them. Without one: a yes or no from the maintainer, and if yes, four written rules, each with vectors: when is a filter "is 41" true; by which value does it sort; does one record count once for each value in a facet; what does a cap do with two groups. Recommended here, by this file's author: **one value first**, `many` refused at the declaration, and the form on disk (a start for each record's run) kept free for it |
| **[VQ-119](../open-questions.md): how is a record cut, and what does `record-v1` fix?** The vectors use the name; no text says what it means. The design says only "one passage, cut above 1,600 characters" | A written rule in the specification beside [part 13](../spec/13-passages.md), as for files: what is the record's text (title, text, the values marked `search`, in which order, joined by what), what is a line in it, where is it cut, does each piece carry the title. With about 15 vectors, and the kernel's tests. This can be done **now**, as a document task, by somebody other than D1's builder |
| Which form of the products did D0 choose as the thing to beat? | D0's ruling |

| Decision | Written on the recommendation | If the maintainer decides otherwise |
| --- | --- | --- |
| [VD-57](../decisions.md) | A shop's records live in an index of their own | *Mixed with files:* one average length for product texts and chapters; the title part, the coverage and every status need a case for both. A new design |
| [VD-08](../decisions.md)'s timing | B1's table is there, so values are one more kind | Without B1 this is another one-way step of its own |

## Why

A shop asks for "blue, under 100, in stock". Today the engine knows text and nothing else. This task lets a host hand over a record with a title and typed values, and stores the values so that later steps can filter, sort and count. What a customer sees from it already: with the declared title in place of a file name, better places for products, if the measurement says so.

## What

By [records](../design/commerce.md#records), [the declaration](../design/commerce.md#the-declaration) and [the file of values](../design/commerce.md#on-disk-hybval01-kinds-10-and-11-of-the-store).

1. `put_record` in `core/apply.zig` (`parseBody` and its table of allowed fields, `applyParsed`), one record one passage, cut by `record-v1`; the title goes to `core/title_field.zig` in place of the file's name; no lines, the result names the key.
2. The declaration in `meta` (`manifest.writeMeta`, `parseMetaWith`): at most 64 fields; a type never changes; new fields may come.
3. *New* `core/values.zig`: `HYBVAL01`, writer and reader; class `derived` or `kept`: **the state section holds the same values for updates, so `derived`** if a fresh build and an update can both make it again; say which in the format page, with the reason.
4. *New* `ops/records.zig`: the checks of a record, by name.
5. Format page, contracts, header, Dart, a small example.

## Not in this task

Filters, orders (D2), facets (D3), prices as a file of their own (D4). A field with several values, unless VQ-113 says so. Weights for each text field (VQ-207).

## Acceptance

1. VT-VALUE-01: 500 random changes on D-CAT 10,000: the update equals a fresh build byte for byte in every section.
2. VT-VALUE-02: each kind at its ends: whole numbers to 2^53 − 1 and below 0, a decimal with a point (refused), day and instant at their ends, an empty tag, a value of the wrong kind, a declaration that changes under its old version, also after a restart, one with an unknown member, one without its version, documents of two collections in one index. Refused by name, and nothing written. One key twice leaves one document.
3. VT-VALUE-03: 10 million inputs or 8 hours.
4. VT-QUAL-10: nDCG@10 on 480 questions with declared titles against D0's number: the lower end of the 95 % paired interval **above 0**. None of the 480 is held out, and nothing may be tuned on them here; the Report says so.
5. A folder of files: every answer and every published byte as before; open not slower by the five-run rule.
6. The bytes for 100,000 items with ten fields are in the Report beside the design's 2 to 3 MB.
7. VT-PHONE-01.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-VALUE-01 | differential | D-CAT 10,000 |
| VT-VALUE-02 | unit | made cases |
| VT-VALUE-03 | fuzz | made files |
| VT-QUAL-10 | quality | D-WANDS 480 |
| VT-PHONE-01 | device | D-PHONE |

**Tools needed first:** TB-10 ([T-10](T-10-older-libraries.md)), TB-11 ([T-11](T-11-fuzzers.md)), TB-13 ([T-13](T-13-catalogues-and-plain-walk.md)).

## Stop and ask

- An update that differs from a fresh build: the design's own reason to stop.
- The gain of the title is not above 0: then titles help less than thought, and D2 is judged by itself.
- A rule about a value that neither the design nor the specification has.
- The task passes 1,500 lines: cut it.

## For the tester

- **Records of your own:** no title; a title of 10,000 characters; text empty and values only; two records with one key in one batch; a record that becomes a file and the other way round; a path with `/../`; Tamil brands; the same tag in two spellings of its accent.
- **Update in every order:** a value removed; a field declared after 5,000 records; the last record of a brand removed (does the word leave the list of tags?).
- **B1's library over such a folder:** it must open, search and, by the class chosen, update or refuse. Try it with the real one.
- **Damage with checksums made right:** a tag number past the list, runs that fall, a width of 3, a generation of another text.
- **Planted faults:** a missing value read as 0; scale taken twice.
- **Memory** of a batch of 100,000 records beside a batch of as much text.
- **The claim "better places":** for which questions is it worse? Count them.

## On a phone

VT-PHONE-01 with a library that holds the new code, on an index of files: nothing may move but the library's size.

## Risks

- **Most likely to go wrong:** the format is fixed before a real catalogue was seen, and the first one has sizes.
- Can cause F-94 and F-88; prepares F-93.

## Least sure of

Everything about shops. No shop has asked, and all needs in the design are taken from what shops usually show.
