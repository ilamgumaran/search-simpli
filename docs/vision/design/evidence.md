# Part d: evidence for language models (phase 1)

**Status: Proposed.** Part of the [design](README.md). Nobody has run this design. It must agree with the capability draft S7-T5 when that is written; it is an input to it, not a replacement.

## What it is for

A language model answers from the text it is given. It needs little text, the right text, whole enough to understand, with its place, and a plain word about what was *not* looked at. Today an app gets ten passages and puts such a packet together itself. This part adds **one call**: questions and a number of bytes go in; a packet of passages with
their sources and an honest account of the search comes out. The engine calls no model (INV-01).

## What exists today

| Piece | Where | What is missing |
| --- | --- | --- |
| Ranked passages with path and lines | `ops.searchKnowledge`, `ss_query` | No byte limit: `top_k` is the only size control ([baseline](../../measured-baseline.md), section 8) |
| Passage by id with its neighbours' ids | [`ops.evidence`](../../../zig/src/ops/ops.zig), `ss_evidence` | The neighbours are not joined |
| Several passages of a file, exact copies joined | S6-T27, **on its branch, not merged** (`core/passages.zig`) | Stopped: about 6 % slower with the options off. As asked by plain query it brought 8 of 11 two-passage cases, up from 0 |
| Kind, dates, modification time of each file | `profile-N.hybprf`, [profile](../../profile.md) | Cannot be used as a filter |
| What was not searched | `pending_files`, `truncated`, `not_scanned`, `too_large`, `unreadable`, … | Different names in each operation |
| Vectors | exact scan and rank fusion in `hybrid.zig` | Only for imported indexes. [CAP-21](../../requirements/cap-21-host-supplied-vectors.md) is a proposal |

Measured: facts within 6,000 bytes: 29 of 38 on the tuning half and 12 of 12 held out ([local-context score](../../local-context-score.md)).

## The design

### The call

`evidence_pack` (operation), `ss_evidence_pack(handle, request_json, vectors, vectors_len)`. A new name; no present call changes ([VD-54](../decisions.md)). Files: `core/pack.zig` (choosing and joining), `core/passages.zig` from S6-T27 (copies), `core/coverage.zig` (the account), `ops/pack.zig` (JSON).

**In:**

| Field | Default | Limits | Meaning |
| --- | --- | --- | --- |
| `questions` | required | 1 to 8; each non-empty UTF-8 | text; if the index has vectors, `vector: i` points to row *i* of `vectors` with `embedding_model_id` |
| `max_bytes` | 6,000 | 256 to 262,144 | UTF-8 bytes of passage text, the rule of the 58-case scorer |
| `max_passages` | 40 | 1 to 200 | |
| `filter` | none | below | |
| `per_file` | 3 | 1 to 5 | most passages from one file before joining |
| `copies` | `join` | `join`, `keep` | exact copies, spaces ignored |
| `navigation` | 5 | 0 to 20 | files whose *name* fits, in a list of their own, outside the budget |
| `require_complete` | false | | see below |

**Filter:** `roots`, `paths` (exact, at most 1,000), `path_prefix` (whole folder names: `club/safety` does not take in `club/safety-archive`), `kinds` (the profile's eight), `modified_from`, `modified_to`. A file with no known time does **not** pass a time filter, and is counted as `unknown_time`. A filter that this index cannot apply is an error, never left out.

**Out** *(invented example)*:

```json
{"generation": 41, "plan_id": "…", "bytes": 5812, "envelope_bytes": 8120,
 "passages": [
   {"n": 1, "root_id": "family", "path": "school/spring-letter.md", "start_line": 4, "end_line": 31,
    "text": "…", "for": [0], "channels": ["words"], "joined": 2, "also_in": ["old/spring-letter.md"], "cut": false}],
 "files_by_name": [{"path": "school/dates.md"}],
 "left_out": {"by_budget": 7, "best_left_out_rank": 9, "by_per_file": 2},
 "coverage": {"files_known": 1900, "searched": 1742, "waiting": 150, "too_large": 3, "unreadable": 0,
              "budget_exhausted": 0, "not_text": 5, "known_from": "walk", "filtered_out": 0, "unknown_time": 0,
              "channels": {"words": "exact", "meaning": {"with_vector": 0}}, "complete": false},
 "says": {"rule": "partial-1", "text": "Searched 1,742 of 1,900 files. 150 files are known by name only; their text is not on this device. …"},
 "warnings": []}
```

### Structures in memory

```
Pick     { passage u32, file u32, rank u16, question u8, channel u8, score f32 }        16 bytes
Piece    { file u32, start u32, end u32, first_pick u16, picks u16, bytes u32 }         20 bytes
Coverage { u32 × 8 counts, flags }                                                      40 bytes
```

At most 8 questions × 2 channels × 200 picks × 16 = 51 KB. The text is borrowed from the mapping until the answer is written.

### The steps

1. **Rights and filter first.** Scope as today. Kind and time come from the profile section through one table `file → (kind u8, modified i64 or unknown)`, 9 bytes a file, made at first use. The result is a bit for each file. Nothing outside it can take a place anywhere.
2. **A plan for each question** ([part a](plan-and-scoring.md)); all from the same counts.
3. **Lists.** For each question and channel the best 200, with at most `per_file` a file inside the bounded top (the cap of [part e](commerce.md), group = file). A further passage of a file must reach half of that file's best score (S6-T27's rule).
4. **Join the channels** by rank (`rrf_k` 60) if there are two *(VD-14, VD-60)*.
5. **Copies:** passages equal after joining white space become one; the others are named in `also_in` (at most 20, and a count).
6. **Take turns among the questions:** best of the first, best of the second, …, then the second ones. A passage wanted by two questions appears once and names both.
7. **Pack.** Take the next pick. Its cost is the number of **new** bytes: if it touches or overlaps a chosen piece of the same file (`next.start ≤ piece.end + 1`), only the new lines count and the two become one piece (`find.sharedLines` finds the shared lines). Fits: take it. Does not fit: leave it, try the next, at most 16 tries; then stop. One piece is never cut, with one exception: the very first pick is larger than the whole budget. Then the lines around the best line are kept and `cut` is true.
8. **Order:** by the best rank inside each piece. So **any beginning of the list is a usable smaller packet**, and a host that counts in tokens drops pieces from the end until its own count fits.
9. **Coverage and the sentence.**

Same request, same generation: same bytes.

### Tokens

The engine knows no tokeniser and will not (each model has another, and they change). Two ways, both cheap: `max_bytes` set by the host's own ratio, and the cut from the end described above. Each piece carries its byte count.

### What "complete" means

**On one device:** every file the index *knows of*, inside the caller's rights and filter, was searched in full in the word channel. In formula: `files_known = searched + waiting + too_large + unreadable + budget_exhausted + not_text`, and `complete` is true when all but `searched` are 0 **and none is unknown**. It never means "every file that exists".
A file no one told the index about cannot be counted; the field `known_from` says whether a walk or the host gave the list, and at which generation.

#### What the index stores of files it did not search

Read in the source (`manifest.PendingEntry`, `apply.zig`, `indexer.zig`):

| State | Stored today | From C1 |
| --- | --- | --- |
| `searched` | in the file table; blank files under `unchunked` in `meta` | the same |
| `waiting` | `pending` in `meta` | with B1 in the state section, its counts in `MANIFEST` |
| `too_large`, `unreadable`, `budget_exhausted` (the run's own limit of bytes was reached first) | **yes**: `skipped` in `meta`, one entry a file with path, labels and `reason`, until the path changes again | the same |
| `not_text` (a picture, a program, a name on the list of kinds not read) | **no.** The walk counts them by kind for its report, and nothing is written | a new key `not_read` in `meta`: for each root the counts by kind, never a name, and the generation of the walk |
| `damaged` | no such state | **left out.** No file is damaged alone: a section with a wrong checksum fails the open, or `read_span`, as a whole. In a set of indexes that part is then `invalid` or `unreachable` ([part f](several-indexes.md)) |

`meta` is the right place for `not_read`: an older library ignores a key it does not know, so nothing is one-way and nothing waits for B1. The key goes with the root, and with the root's labels: who may not see the root is not told its counts. An update that is not a walk carries the key on as it is; an older library's update drops it.

A file under `unreadable` or `budget_exhausted` may still have passages of its text *before* the change; they are searched, and the file is counted in that state all the same, since its present text was not.

**An index that lacks the key** was walked by an older library, or last written by one: `not_text` is `null`, `complete` is false, and the sentence says "Files that are not text were not counted; index the folder again to know". An index in the oldest form (`HYBMAN01`) has no `meta`, and there `too_large`, `unreadable` and `budget_exhausted` are `null` too. **If a host names the files itself** (`apply_changes`, as the phone app), the engine never hears of a file the host left out. Then `known_from` is `host`, `not_text` is left out, and `complete` speaks of what the host named.

- `filtered_out` and `unknown_time` stand beside this sum: those files were not asked for.
- Complete is about **looking**, `left_out` is about **showing**. An answer can be complete with seven passages left out; the sentence says both.
- `require_complete: true` and not complete: an error `INCOMPLETE` with the coverage part, no passages (assumes VD-04 as recommended).
- Hidden files are not counted at all, not even as "some". Where the caller's rights are not known to cover everything, the answer says `undisclosed: possible`, **always**, whether or not anything was hidden (SPEC-ANSWER-16). It never says that something *was* hidden. The first text of this part made it a wish of the host; then its absence would have told something.
- **A question for a number or a full list** ("how many contracts end in May"): the engine cannot tell it from others. The sentence always ends: "These are the best passages, not a full list." The way to full lists is `find`, `scan`, and later typed values ([part e](commerce.md)).

**One vocabulary.** The six states of the sum are the only ones. The present names stay in their operations; a table in the contract maps each to one state. **They count files.** A network counts *partitions*, in ten other states ([part f](several-indexes.md#what-was-not-searched)); the two accounts stand side by side in an answer and are never added.

**The sentence** is made from the numbers by a small table of rules with ids, in English. A host may write its own from the id and the numbers.

### Meaning: host vectors

As [CAP-21](../../requirements/cap-21-host-supplied-vectors.md) proposes, in two calls (`ss_list_unembedded`, `ss_apply_vectors`), kind 12 `vectors` of [the store](store.md), class `kept`. Changes to that draft:

- **No one-way step** for reading: an older library that has the section table opens the index and searches by words; asked with a vector, or in the mode `vector` at all, it refuses ([VD-81](../decisions.md)).
- **A kept file:** attaching vectors writes only the vector file, the state and `MANIFEST`, not the whole generation again. That removes the main cost CAP-21 found in its own recommendation (125.9 MB for a one-file update in its example).
- **The form of the numbers** is one of the specification's two, `whole` or `binary32` ([part 5](../spec/05-scoring.md#4-steps-bounds-vectors)); which one is VD-58, and it is chosen before anyone has vectors to lose. This design assumes `binary32`, whose order of sums ([part h](machine.md)) is not today's. The host brings its vectors to length 1; the engine then multiplies and adds, with no root and no division.
- Size in `binary32`: 1,536 bytes a passage at 384 numbers (384 in `whole`): about as large again as the whole index (CAP-21, section D). So it is the app's choice, off by default.

## What it costs, and what it should give

| What | Figure | Kind |
| --- | --- | --- |
| More complete answers within 6,000 bytes | Two-passage cases 0 → 8 of 11 by query as asked | Measured, S6-T27, one kind of question |
| Loss | At ten results, extra passages pushed out 5 complete answers there; here joined pieces share a budget, so it may be less or more | Not known |
| Time | About a normal question + 0.1 ms; copies 1.7 to 3.4 ms for each MB of text compared | S6-T27 for copies; the rest a guess |
| Product lines | 900 to 1,200 | Guess |

**Copies are cheaper here than in S6-T27,** where all matches in scope were read. Only the picks are compared, at most 3,200 passages of about 1 KB: under 10 ms at the worst, usually a few hundred passages. If it still shows, `passage-keys` (kind 13).

## What could go wrong

[F-13](../failure-register.md) (missing in silence), F-24 (planted text), F-79 (vectors of two models). New: [F-91, F-92](../failure-register.md#inside-one-engine-added-by-the-design).

## How it is proven

1. **First a new held-out set of at least 160 cases** (step C0; how it is made stands in [data](../test-plan/data.md)); no one builds on it before it is frozen.
2. Facts within 2,000, 6,000 and 20,000 bytes against today's best way (ten passages cut to the same bytes), question by question, with a paired bootstrap over the cases. **Pass:** better at 6,000 beyond the 95 % interval; at the other two not worse by more than 10 points, which is what 160 cases can show ([VD-83](../decisions.md)). *Stop:* no gain after two honest attempts; then ranking is the lack.
3. "Right silence" (no evidence exists) not worse.
4. Each brute-checked: never above `max_bytes`; no hidden path or count (compare with an index without those files); the sum of the states; every piece equals the file's lines; any beginning of the list is a valid packet.
5. **Present calls untouched:** answers equal byte for byte and times within the timing rule. *Stop* otherwise.
6. Vectors apart, by CAP-21's section F: a judged set of paraphrases first; names and numbers not worse.

## What it needs from the maintainer

S7-T5's approval; [VD-54, VD-58, VD-60](../decisions.md); CAP-21's O-1 to O-6; whether S6-T27 is merged. If it is not, `passages.zig` comes with this part, used only by the new call, and the default path is not touched at all.

## Alternatives refused

- **Options on the present call.** Every default would have to stay off, and an unused option has already cost 6 %.
- **A callback to count tokens.** Dart calls it on the isolate that waits; JSON-RPC cannot. The cut from the end needs no callback.
- **Choosing by "best filling of the budget"** (a knapsack). A few bytes better filled, and a small change of the budget changes the whole packet.
- **Passages unlike each other** (diversity rules). Its weight would be tuned on questions we do not have. Joining copies does the clear part.
- **Summaries.** That is writing, not finding.

## Weakest point, by its author

The gain rests on 11 cases of one kind, and the rule "take turns among questions" on none. And the sentence for the model is written with care, but whether a model then answers more carefully was not tested by anyone here.
