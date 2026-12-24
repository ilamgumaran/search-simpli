# Third reading: the corrections and the retention design

**Who read.** The reader of the [second reading](2026-12-23-second-reading-spec-and-design.md), a model of another family than the author's (Claude Sonnet 5.6; the author of the corrections is Opus 5.6). 23 December 2026.

**What was read.** The corrections of [S8-T6](../../tasks/S8-T6.md) at `d7acd2ea`: its Report, `design/store.md` with section 2a, the test rows of B1 and B2, the places the Report names, and the code of today that 2a builds on (`lifecycle.zig`, `publication.zig`, `generation_alloc.zig`, parts of `apply.zig` and `importer.zig`).

**What was run.** Stated with each part. The Zig engine was neither built nor run.

## Verdict

**The corrections are good: fit after corrections, and the retention design is not yet safe to cut.** Of the 22 findings, 20 are mended, one is mended in part and one wrongly. The retention design never lost a file of the current generation, and table-era updates alone never lost one of a generation kept by its table; its second rule of completeness, and three things it does not say, break it.

## The retention design, modelled

A Python model of section 2a in scratch: the folder as names and contents, publish and prune as single steps (one file put, `MANIFEST` replaced, one file removed), a stop after any step, `keep_generations` 1, 2, 3, 20 and none, changed between calls, kept files shared across generations. Writers: B1's update; B1's `import-json` (old form), both without and with writing a table file; an older library's import, which prunes by today's rule. Exhaustive to 3 publishes (to 4 with `keep_generations` 2 and none), and 3,000 random sequences of 25 publishes for each set of writers: 481,071 publishes in all. Not modelled: two writers at once (the lock), errors of the disk.

### 1. High: rule 2 calls generations complete that are not (`design/store.md` 2a, "Complete", point 2)

"Below `table_since` and has `documents-N` and `lexical-N`" holds for more than generations from before the table.

- **A killed write of the older library, then the upgrade.** Publish; a second write killed after its documents and lexical files; B1's first update with `keep_generations: 2`. The leftover, never published, is the newest "complete" older generation. It stays, and **the generation really published before is removed**, under a reader that may hold its `MANIFEST`. (Today's rule has the same fault; the text says `table_since` guards against it.)
- **After any import, B1's own included.** The import writes the old form, so the next update sets `table_since` again, above generations that share files. Updates with `keep_generations` 2, 2, 2, 2; an import without the option; updates without it, then with 20: generation 2 counts as complete and its `state-2` is gone. It takes one of the places of the newest N − 1.
- **A killed B1 write below a reset `table_since`** counts as complete although it was never published.

Walks with an import that hit one of these: up to 2,457 of 3,000. **Mend:** drop rule 2. Every writer that replaces a `MANIFEST`, of either form, saves it as `manifest-N.hybman` when older generations are to stay; a generation is complete by its saved file alone. Older history of an upgraded folder is then given up once, which no reader opens. With this mend the model found nothing in 167,032 publishes, imports included. Add a killed old write and an import to VT-STORE-11; its "folder of the old form that goes over halfway" meets neither.

### 2. High: the import is not said to save the table it replaces (`store.md` 2a; "How an older folder is read")

`import-json` "keeps writing what it writes today". If B1's import replaces a `MANIFEST` with a table and saves no `manifest-N.hybman`, the generation just replaced is not complete and its files go, although `keep_generations: 2` promises it to a reader (3 publishes: update, update, import). **Mend:** say that every writer of `MANIFEST` saves it first (part of finding 1's mend).

### 3. High: a rebuild keeps a damaged file (`store.md` section 2)

A file is kept when the new bytes have the length and checksum **of the entry**, and before the rename only "length and header checksum" are looked at. A file whose body was damaged on disk has both. Today the open refuses it (`DocumentSectionChecksumMismatch`), and the way out in the same folder is a rebuild with `fresh`, which writes everything. Under section 2 that rebuild makes the same bytes, keeps the damaged file, and the index stays refused. **Mend:** `fresh` keeps no file; or a kept file's whole checksum is computed before it is named. A test row: damage a byte of a kept file, rebuild, open.

### 4. High: what a failed publish may remove is not said (`store.md` 2 and 2a; `publication.zig`, `publishDecoded`)

Today a publish that fails before the rename removes **every** file its `MANIFEST` names (the `errdefer` lines): all are new. With kept files some are the current generation's. A full disk at the state write would then delete the current documents. **Mend:** one rule: a failed publish removes only files it created; a kept file that fails its last check fails the publish and is not touched. VT-STORE-07 would find the fault only if its changes keep files; say so there.

### 5. Medium: one table that cannot be read stops all removal for ever

"Nothing is removed this time" is every time for a bad sector under an old table. The folder grows by each change. Which tables a prune reads is also not said. **Mend:** read newest first and stop at N − 1 complete; a table N names no file above N, so files above the unreadable N can still be removed safely; report it in the status, not only as a count.

### 6. Low: a folder that is synced after all

A writer on a copy where a retained generation's file has not yet arrived removes that generation, and the removal travels back (2 of the 3 possible late sets in the model). Today's rule does the like. `moving-an-index.md` already tells hosts never to sync; one sentence in 2a would say why it matters more now.

### 7. Low: the size of a table file

It holds the whole `meta`, `skipped` and `unchunked` with it. "About 1.2 KB" is the small folder; ten thousand unreadable files make each about a megabyte, and without the option they are never removed.

## The 22 findings of the second reading

Run here: `tests.test_vision_spec_vectors` and `tests.test_vision_traceability`, 41 tests, pass; the earlier scripts, adapted to the new fields; 1,211 places of `both`, 188 of `filename`, 4 with another passage, as the Report says.

| # | Finding | Result | Seen or run |
| ---: | --- | --- | --- |
| 1 | "last one-way step" | Mended | `store.md`, `from-today.md`, the overview say "for new kinds" |
| 2 | `kept` table, "at most 8" | Mended; the new design has findings 1 to 5 above | model, 481,071 publishes |
| 3 | SPEC-ANSWER-13 | Mended; see finding 11 below | two askers: same digest, lists differ by labels, now said |
| 4 | two copies of one result | Mended | 4,500 trees: 0 differ from one sort; unlike side values: 0 of 1,666 and 0 of 1,696 depend on shape; pages 0 wrong of 1,200 |
| 5 | rights only for `search` | Mended | all five messages: ended, other collection, other plan, other receiver, no right are refused; `time_ms` 0 where carried |
| 6 | counts' "most" | Mended | 0 of 300 above the most over the parts that answered; `over` is `answered` in all 300 |
| 7 | `both`, `filename`, paths | Mended. A2 can be built from it | read against `filename_field.zig` (`merge`, `scoreQuery`, `rankChannels`, `fuse`) and `engine.zig`: no name-only file is listed by `both`, the name channel only reports, a prefix narrows its counts, `path_prefix` is matched with the root in front; the plan test compares whole-index questions only, the step's own test adds the prefix |
| 8 | differences of the two texts | Mostly mended; finding 12 below | the listed words searched for again |
| 9 | title's tie | Mended | conformance table and design part (a) |
| 10 | model and SPEC-ANSWER-16 | Mended | V-TREE-023 now expects `possible`: right, the partition declares no list of labels |
| 11 | cursor | Mended | null, a group twice, a yes/no, 0.1 refused |
| 12 | A0 | Mended | the three debts are the three of `check_layers.py` |
| 13 | states without source | Mended | `skipped` with its reason is in today's `meta`; `not_read` is a new key an older reader ignores |
| 14 | E1, E2 | Mended | source of the hash, calls, errors, cursor text |
| 15 | older library's import | Mended as said; see finding 9 below | |
| 16 | `kept` does not refuse | Mended as said; see finding 9 below | |
| 17 | F-P04's guard | **Mended wrongly** | finding 8 below |
| 18 | VD-37 | Mended | spec part 1 |
| 19 | three figures | Mended | each now with source and date |
| 20 | B3, C0 | Mended | lease and give back in one fixed order; C0's method; the arithmetic checked: 6.9 and 1,742 |
| 21 | rules without vector | Mended | the traceability tests pass; the rows not read one by one |
| 22 | small slips | Mended | |

The six wrong claims are put right where the Report says.

## New faults the mends brought in

### 8. Medium: the guard of a kept `derived` section does not exist (`store.md`, "What guards against F-87"; F-87)

"The reader compares both [generation and checksum] with the file's own header." No section header holds a generation: not `segment.Header`, `lexical_segment.Header`, `source.Header` or `state_section.Header`, and section 1 says the files' formats do not change. The checksum can be compared, the generation cannot. A builder must either drop half the guard or change formats. **Mend:** compare length and checksum; rely on the writer's rule and its test for the rest; say that a new `derived` kind carries in its header the checksums of the files it was made from, which a reader *can* check.

### 9. Medium: the question to the maintainer says what the two refusals do not do (`decisions.md`, "Asked for first", item 6)

"The two refusals stop an older library from replacing a newer index by an import, and from answering a vector question with words." They cannot: both are built into B1's library and later. `store.md` says so itself ("Libraries already out cannot be mended"). **Mend:** "stop a library from B1 on, older than the index, from ...; libraries already out can still import over it".

### 10. Medium: VD-80's recommendation leaves out the case it was made for

It writes old beside new "where the old form is under a tenth of the index". The state is 6.7 MB of the 11.9 MB of the phone shape (`store.md` section 3), and part b calls it bearable. Under VD-80 as worded a new state form is one-way. **Mend:** name the sections (state, names: yes; documents, words: no), or a figure in megabytes.

### 11. Low: the promise of equal lists fails with `beat` (SPEC-ANSWER-13, its *Why*)

Same `plan_id`, same `data_digest`, same labels, nothing `partial`: one search with `beat: null` answers two hits, the same with `beat: 3.0` answers one (SPEC-MERGE-13 allows it; run in the model, both `answered`). `beat` is in the envelope, not in the plan. **Mend:** "and the same `beat`"; and put the promise in a rule, since it stands only in a reason.

### 12. Low: the design's doubles leave out `side` (`several-indexes.md`, rule 3)

"The same `(key, document hash, passage)`"; SPEC-MERGE-03 has four parts. Folder files have no side values, so nothing is wrong until D4.

### 13. Low: the model lets a message without a right pass unless told otherwise

`rights: null` is accepted unless `can` holds `rights_needed`, a flag no schema of a card declares. SPEC-RIGHTS-05 makes null the exception; the model makes it the rule. **Mend:** refuse unless the owner lets anyone ask.

## The new decisions

| Id | Can the maintainer answer it? | True cost, what is missing |
| --- | --- | --- |
| VD-80 | Yes, after finding 10 | |
| VD-81, VD-82 | Yes, each row is clear | item 6 overstates them (finding 9) and bundles them with the format step: one "yes" would answer six things |
| VD-83 | Mostly | say in plain words that a change worse in several cases of a hundred can pass; 1,740 cases are by the file's own guess of minutes a case some 290 to 580 hours |
| VD-84 | Yes | the tester and the builders are agents on the same machine: a file there is kept from builders by instruction only. The row says "never by a builder" as if something enforced it |
| VD-85 | Yes | |
| "Asked for first" | | item 6 should also say that B1 brings new pruning where a fault loses data (2a) |

## What I could not check

The Zig engine was not built or run; the retention design has no code, so the model is of the text, with choices where the text is silent: the import's prune treats every lower generation as from before the table; a generation complete by rule 2 keeps the files of its own number. Not modelled: the lock between writers, disk errors, a file system that reorders renames. Figures of time and memory were not measured. The vectors were run, not read one by one; `by-rule.md`'s 43 rows without a vector, `seeing-inside.md` and `moving-an-index.md` were not checked against code. No phone, no second processor.
