# Part b: the store

**Status: Proposed.** Part of the [design](README.md). Nobody has run this design. The sizes marked S6-T68 were measured there on prototypes; the rest is arithmetic.

## What it is for

The store is the folder of files an index lives in. It must open fast, survive a crash at any moment, and never show a half-made state. All of that works today. Two things do not: every small change writes everything again, and every new kind of data has so far cost a **one-way step**: once a phone's index is written the new way, an older library cannot open it.
There have been four such steps. This part designs the **last one that every phone must take**: a list of contents in which later kinds of data can be added without another.

## What exists today

One *generation* is a set of files named with its number, and `MANIFEST`, which names the current one ([manifest](../../manifest-format-v2.md), [life of a generation](../../generation-lifecycle.md)).

| File | Holds | Read when |
| --- | --- | --- |
| `MANIFEST` (`HYBMAN02`) | counts, lengths and checksums of the others; `meta`, a JSON text with roots, chunkers **and the waiting list** | open |
| `documents-N.hybseg` (record v5) | file table, passages with their text | open, as a mapping |
| `lexical-N.hyblex` (`HYBLEX04`) | lengths, dictionary, lists, positions, offsets | open, as a mapping |
| `source-N.hybsrc` (`HYBSRC02`) | the bytes no passage holds, line maps, SHA-256 | first `read_span` or `outline` |
| `state-N.hybstate` (`HYBSTA03`) | what the next update must know; **the waiting list again** | updates only |
| `filenames-N.hybseg`, `filename-lexical-N.hyblex` | the optional file-name channel | first such question |
| `profile-N.hybprf` | one record a file: kind, dates, headings | first `profile` |
| `WRITER.LOCK`, `INDEX-STATE.json` | one writer at a time; a pointer, also a floor for the next number | updates |

**Publishing** ([`publication.zig`](../../../zig/src/core/publication.zig)): write and sync each new file under a temporary name, give it its name, sync the folder, replace `MANIFEST` by renaming, sync again, write the pointer, prune. A crash at any point leaves the old state or the new one.

**"An update equals a fresh build, byte for byte"**, except recorded times and moves in the state. It is the strongest test the project has.

**What it costs:** 166.9 MB for one changed file at 100,000 read files ([baseline](../../measured-baseline.md), S7-T3). 24.4 MB on the phone-shaped base (1,700 read files, 80,000 waiting), 79 % of it the waiting list ([S6-T58](../../tasks/S6-T58.md)). An update that changes nothing writes nothing ([S6-T56](../../tasks/S6-T56.md)).

**How one-way steps happen:** a reader refuses a manifest flag it does not know. The profile section escaped that by being named in `meta`, where unknown keys are ignored. That trick shows the way.

## The design: the next format, once

### 1. A table of sections

`MANIFEST` keeps its first 12 bytes, so that every library shipped so far refuses it as it refuses any newer index (`UnsupportedFlags`, checked in `decodeV2` before anything else is read), not as damage.

| Offset | Size | Field |
| ---: | ---: | --- |
| 0 | 8 | magic `HYBMAN02` |
| 8 | 2 | version `2` |
| 10 | 2 | flags: bit 10 (`0x0400`) `section_table`; all other bits zero |
| 12 | 8 | generation |
| 20 | 2 | table format, `1` |
| 22 | 2 | size of one entry, `64` |
| 24 | 4 | number of entries, at most 256 |
| 28 | 4 | bytes of names |
| 32 | 4 | bytes of `meta` |
| 36 | 4 | passages |
| 40 | 4 | files in the file table |
| 44 | 12 | reserved, zero |
| 56 | 8 | XXH3-64 of everything else |

Then the entries, the names, `meta`. One **entry**, 64 bytes:

| Offset | Size | Field |
| ---: | ---: | --- |
| 0 | 2 | kind (table below) |
| 2 | 1 | class: 0 `required`, 1 `kept`, 2 `derived` |
| 3 | 1 | reserved |
| 4 | 4 | segment number; `0` until segments exist |
| 8 | 4 + 2 + 2 | file name: offset, length; reserved |
| 16 | 8 | number of the generation that **wrote** the file |
| 24 | 8 | bytes |
| 32 | 8 | checksum, as the section's own header has it |
| 40 | 8 + 8 | two counts, meaning by kind (words and postings, for example) |
| 56 | 8 | reserved |

**The three classes are the point of the format:**

| Class | A reader that does not know the kind | A writer that does not know it | For |
| --- | --- | --- | --- |
| `required` | refuses to open | refuses to update | data without which an answer would be wrong |
| `kept` | opens; a question that needs it is refused by name | **refuses to update**, since it would lose data that cannot be made again | values, vectors |
| `derived` | opens, ignores it | updates and **leaves it out** | anything that can be worked out again |

An unknown kind with an unknown class counts as `required`. So one-way steps end for all additions of the second and third class. A phone that goes back to the library before finds an index it can still open. (File systems use such three-way marks; from memory, not looked up for this draft.)

**Kinds.** The first library to write the table writes only 1 to 7.

| Kind | Name | Class | Written from |
| ---: | --- | --- | --- |
| 1–7 | documents, lexical, source, names, names-lexical, state, profile | required, except profile: derived | the step itself; **the files' own formats do not change**, but for one shorter record in the state (section 3) |
| 8, 9 | waiting-base, waiting-delta | required | only if d3 is chosen (below) |
| 10, 11 | values, side-values | kept | phase 2 ([part e](commerce.md)) |
| 12 | vectors | kept | phase 1 ([part d](evidence.md)) |
| 13 | passage-keys: 8 bytes a passage | derived | when collapsing copies is used and is too slow |
| 14 | bounds | derived | phase 2 or 7, on a measure |
| 15 | label-counts | derived | on a measure |
| 16 | origin | kept | when a host gives the index an identity (phase 6) |
| 17 | removed (deletion marks) | required | with segments only |

A reader checks at open: the table's bounds, names safe and different, no kind twice in one segment, the required kinds present, each file's length, each header against its entry. Then the sections' own checks, as today.

### 2. A file may stay when its bytes stay

Each entry names the generation that wrote its file. So a new generation **may name an old file** if the bytes would be the same. This is new; today every file is written again.

- The writer compares length and checksum of the new bytes with the previous entry. Equal: keep the old file, write nothing. When the change can only touch the waiting list (no read file added, changed or removed), documents, lexical, source and names are not even built.
- Before `MANIFEST` is renamed, each kept file is opened and its length and header checksum are checked once more.
- **Pruning** needs to know what older generations still use, or it takes a file away from a reader ([S6-T68](../../tasks/S6-T68.md), finding T4). So `meta` gets `kept`: for each older generation still kept (at most 8, as now) its number and its file numbers per kind. About 100 bytes a generation. Prune removes a section file only if its number is below the current one and no kept generation names it. Files above the current number are crash leftovers, treated as now.
- **The floor for the next number** counts every kind's file names, not only documents and lexical (S6-T68, finding T3).

What it gives, *arithmetic* on the phone-shaped base: a change of waiting entries alone writes the state, about 6.7 MB (80,000 × 84 bytes, section 3; 9.9 MB with today's record), and not 24.4 MB. With d3 it writes about 0.3 MB. For shops it gives a new price list without touching the text ([part e](commerce.md)).

### 3. The waiting list, once

The list of files whose names are known and whose text is not. S6-T68 measured the designs. **The maintainer has not chosen.** Both, drawn into this format:

| | **ds**: only in the state section | **d3**: a base file and one file of changes |
| --- | --- | --- |
| Where | `state-N` as today; S6-T68 left `HYBSTA03` unchanged | kinds 8 and 9; the state no longer holds waiting files |
| Entry | 124 bytes at 48-byte paths | 71 bytes (S6-T68, d2's form), base and delta alike |
| In `MANIFEST` | `pending_counts`: one row for each pair of root and label set `{root_id, required_labels, count}` | the same |
| One change writes (60,000 waiting) | 12.6 MB | 5.2 to 5.5 MB |
| App cycle, 60,000 / 80,000 with 240-byte paths | 43 / 84 ms (today 128 / 343) | 41–42 / 73–76 ms |
| Highest memory, same two | 104 / 186 MiB (today 114 / 233) | 117 / 207–209 MiB |
| Open | 1.5 ms (today 34 / 92) | 1.5 ms |
| Lines of code | 250 to 500 | 900 to 1,500 |
| Folding | none | the delta is folded into a new base above max(1,024, count / 8) changes |
| Update equals fresh build, byte for byte | **yes** | for all other files; for the list only the **content** is equal |

(All figures S6-T68, prototypes, a Mac, except the entry sizes.) **This design's working choice: ds writes, and the reader knows both from its first day** ([VD-51](../decisions.md)). Then d3, if ever wanted, comes with a writer only and no second one-way step for any phone that has this library or a newer one.

**Plain ds misses the roadmap's own measure, by a little.** On the phone-shaped base the copy in `MANIFEST` is 9.30 MB of the 24.43 (116 bytes × 80,000, [S6-T58](../../tasks/S6-T58.md)). Taking it out leaves **15.1 MB, where "under 15" is asked** *(arithmetic; the same sum gives 12.6 MB at 60,000, which is what S6-T68 measured)*.
S6-T68 did not say so, as it measured other sizes.

**The cure, inside the same one-way step:** a third, shorter record in the state section, for waiting files. The 76-byte record of `HYBSTA03` holds a SHA-256, a count of passages and a chunker, all empty for a file never read. The waiting form (flag bit 7, section magic `HYBSTA04`), 36 bytes: `root_id u32, flags u32, size u64, mtime_ms i64, label_count u32, path_length u32, moved_from_length u32`.
40 bytes less an entry: **about 11.9 MB** for the small change, 84 bytes an entry, still equal to a fresh build. It costs perhaps 80 to 120 lines *(guess)*. Nobody has run it. It needs the maintainer's word with the choice itself ([VD-62](../decisions.md)). Below, "ds" means ds with this record unless a figure is marked S6-T68.

- **What reading d3 costs now:** the reader and checker of kinds 8 and 9 with test files made by a script, perhaps 300 to 400 lines *(guess)* that no phone uses at first. Against INV-09 (complexity earned by measurement) that is a small debt, taken to avoid a step that cannot be taken back.
- **If ds alone is chosen:** these lines go; d3 later is a second one-way step (its kinds are `required`).
- **If d3 is chosen now:** the state section loses its waiting records; three more crash tests; the app's highest memory stays about today's.
- **If "leave it" is chosen:** the table still stands without it, but then the step brings a phone too little. In that case, wait with the table until phase 2 needs it.

**A lost or damaged list.** With ds a lost state section behaves as today: opening and searching work, an update recovers and says `recovered: "missing_section"`, and the *list* it writes then holds only what that call named. The counts in `MANIFEST` make the loss visible for the first time: `index_status` can say "80,000 known, list lost". With d3 a missing file must refuse the *listing* and not the open (S6-T68, T5).

### 4. Counts per set of labels

Needed to weigh words without betraying hidden documents ([VD-03](../decisions.md), VQ-24). Today `scope.Statistics` works them out at the first such question: a table of sets × words, 15 to 25 ms on the bases of the [baseline](../../measured-baseline.md).

**Kind 15, only when a measure asks:** header 48 bytes; the sets (root ordinal u16, packed labels); for each set its passages u32 and total length u64; then **sparse** lists, one for each set but the largest: (word ordinal gap, count), both varints. The largest set's counts are the dictionary's minus the sum of the others, so an index with one set stores nothing.
**Built when** the first question that hides something takes over 50 ms on a real phone or server, or when cards are published (phase 6). Until then it stays worked out in memory. Above 64 sets a root: as today, counted exactly.

### 5. Origin

A generation number orders one index's states. For several instances two more facts are needed: whose index, and which owner's term. **Kind 16**, 64 bytes: magic and version (16), partition id (16 random bytes, **given by the host**, never made by the core; in a message it is a name in text, so these bytes in hexadecimal after a kind and a colon), owner's key (32); `term` and `sequence` stand in the entry's two counts, and sequence = generation.
A lone phone has none. Its files stay equal between two builds, as they could not with a random number inside.

### 6. Bounds

For each list of 128 postings or more, one row for each block of 128: last passage (gap), bytes, largest count, smallest length. With any `k1 ≥ 0` and `0 ≤ b ≤ 1` the part of a word grows with its count and falls with the length, so `part(largest count, smallest length)`, rounded up, bounds the block for **any** plan. Its own file, so that the lists stay as they are.
*Arithmetic:* 48,000 files with 6.2 million postings (S6-T56) give at most about 48,000 blocks, about 6 bytes each, 0.3 MB of a 133 MB index.
**Not built in phase 2 by default.** Lists have no way to skip today and nobody has measured a need at the project's sizes; a question with facets must visit every match anyway; and a phone's lists are short. The measures that start it are in [part e](commerce.md) and [part i](instance-among-others.md).

### 7. Segments

Reserved by the segment column and kind 17, designed in [part g](small-writes.md), built only if VD-08's second trigger comes. An index with more than one segment is one-way for older libraries. **A phone with one segment never meets that step.**

## How an older folder is read

- All readers stay: `HYBMAN01`, `HYBMAN02` flags 0 to 9, every section format. The first update writes one whole generation the new way; the old stays whole until `MANIFEST` is replaced.
- `import-json` keeps writing what it writes today, byte for byte.
- `MANIFEST` in a synced folder may arrive before its files. As today, that is refused and then right once they land ([F-64](../failure-register.md)).

## What is one-way for an index on a phone

| Step | One-way? |
| --- | --- |
| The section table, with ds and the reader of d3 | **Yes. Once.** The fifth of the project |
| Values, vectors, origin | No for reading. An older library cannot *update* such an index |
| Passage keys, bounds, label counts | No, both ways |
| d3's writer later | No, if VD-51 is taken as recommended |
| Segments | Yes, and only for an index that uses them |

## Concurrency

As today: one writer behind `WRITER.LOCK`; any number of readers, each keeping its generation through open files and mappings; the core never waits for a reader.

## What it costs, and what it should give

| What | Today | After | Kind |
| --- | --- | --- | --- |
| One change, 60,000 waiting | 19.6 MB, 90 ms | 12.6 MB, 36 ms (plain ds); about 10.2 MB with the short record | S6-T68, prototype; arithmetic |
| One change on the phone base, 80,000 waiting | 24.4 MB | 15.1 MB plain, about 11.9 MB with the short record | S6-T58; arithmetic |
| Waiting entries alone, 80,000 | the same | about 6.7 MB (ds), 0.3 MB (d3) | Arithmetic |
| Open | 34 ms | 1.5 ms | S6-T68 |
| `MANIFEST` size | up to megabytes | under 2 KB | Arithmetic: 64 + 7 × 64 + names + `meta` |
| Library | | +10 to 20 KB | Guess |
| One changed file at 100,000 read files | 166.9 MB | **the same** | Not helped before segments |

## What could go wrong

[F-55 to F-58, F-64, F-70](../failure-register.md). New: [F-86](../failure-register.md#inside-one-engine-added-by-the-design) (a kept file pruned while named), F-87 (a `derived` section goes stale: a newer writer left it, an older one updated beside it), F-88 (a class chosen wrongly, so that an old reader gives a wrong answer instead of refusing).

**Why F-87 cannot happen by the rule:** an older writer builds a new table from the kinds it knows. It copies no unknown entry. A `derived` section is thus either named by the generation it was made for, or by none.

## How it is proven

1. Every section file of an update equals a fresh build's, byte for byte (ds). `MANIFEST` equal after generation numbers are set aside.
2. All answers of the conformance sets equal before and after, over the six fixture folders of older formats.
3. A crash at each step of publishing, by the present method of fault injection, with kept files included; then open, search, update.
4. A test library that knows one kind less, against an index with a `required`, `kept` and `derived` unknown kind: refuse, read-only, read and write.
5. Prune through ten generations with a base file five generations old, readers holding each kept one.
6. **On the phone-shaped base**: bytes of one small change under 15 MB, highest memory of update and open not higher than 0.13.24, open not slower, answers equal. *Stop:* memory or opening worse. That is the measure of the roadmap's phase 4, first step.

## What it needs from the maintainer

VD-08 as assumed; the waiting-list choice of S6-T68; [VD-51](../decisions.md) (reader of d3 from the start), [VD-52](../decisions.md) (the table with three classes as the last common one-way step), [VD-62](../decisions.md) (the short record).

## Alternatives refused

- **One more flag bit for each addition,** as four times before. Each is one-way for every phone.
- **All new sections in `meta` as JSON keys,** as the profile. Works, but then no reader can be told "you must not ignore this". An ignored filter shows wrong results.
- **One database file (SQLite or another).** A dependency in the base mode (INV-06), and the crash-safe publish is already won.
- **All later layouts fixed now, to the byte.** They would be guessed without a user. The table fixes the *rule of extension* and only what is needed is laid out.
- **Values updated in place inside a file.** The first draft of the vision has it. A reader could see half a price, and a crash could leave one. A small file written anew and named by the manifest gives the same with today's safety.
- **A random identity in every index.** It ends "two builds, same bytes".

## Weakest point, by its author

The three classes are easy to state and easy to choose wrongly for a new kind, and only a review stands against that. The gain of kept files for the *usual* phone cycle is small: there some text does change each time, and the text's sections are then written whole.
