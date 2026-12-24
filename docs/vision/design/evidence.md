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
| `max_bytes` | 6,000 | 256 to 262,144 | UTF-8 bytes of passage text ([what is counted](#what-a-byte-count-holds)), the rule of the 58-case scorer |
| `max_passages` | 40 | 1 to 200 | most pieces in the answer, counted **after** joining |
| `filter` | none | below | |
| `per_file` | 3 | 1 to 5 | most passages from one file **for one question,** before joining. Eight questions can so bring 24 |
| `copies` | `join` | `join`, `keep` | exact copies, spaces ignored |
| `navigation` | 5 | 0 to 20 | files whose *name* fits, in a list of their own, outside the budget |
| `require_complete` | false | | see below |

**Filter:** `roots`, `paths` (exact, at most 1,000), `path_prefix` (whole folder names: `club/safety` does not take in `club/safety-archive`), `kinds` (the profile's eight), `modified_from`, `modified_to`. A file with no known time does **not** pass a time filter, and is counted as `unknown_time`. A filter that this index cannot apply is an error, never left out.

**Out** *(invented example)*:

```json
{"generation": 41, "plan_id": "…", "bytes": 5812, "envelope_bytes": 8120,
 "passages": [
   {"n": 1, "root_id": "family", "path": "school/spring-letter.md", "start_line": 4, "end_line": 31,
    "text": "…", "for": [0], "channels": ["words"], "joined": 2, "cut": false, "file_state": "searched",
    "also_in": [{"root_id": "family", "path": "old/spring-letter.md", "start_line": 2, "end_line": 15, "of": [4, 17]}], "also_in_more": 0}],
 "files_by_name": [{"path": "school/dates.md"}],
 "left_out": {"by_budget": 7, "by_count": 0, "line_too_long": 0, "not_tried": 0, "by_per_file": 2, "best_left_out_rank": 9},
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
3. **Lists.** For each question and channel the best 200, with at most `per_file` a file inside the bounded top (the cap of [part e](commerce.md), group = file). In the channel of words a further passage of a file must reach half of that file's best score (S6-T27's rule). Equal scores stand by root, path and first line, as in every list.
4. **Join the channels** by rank (`rrf_k` 60) if there are two *(VD-14, VD-60)*, and keep again at most `per_file` a file. Equal sums: the better rank among the words goes first, a passage without one last; then root, path, first line. Now each question has one list without ties.
5. **Take turns among the questions,** in the order the request gives them: the best of the first, the best of the second, …, then the second ones. This makes one row of picks. A passage wanted by two questions stands in it once, at its first place, and names both in `for`; the second question gets nothing in its stead in that turn.
6. **Copies:** of picks whose text is equal after joining white space the first in the row stays. The others leave the row, are named in its [`also_in`](#what-also_in-holds), and their questions join its `for`.
7. **Pack,** by the [five rules below](#the-packing-in-rules-that-have-one-reading).
8. **Order:** each piece stands at the place of its earliest pick in the row. So **any beginning of the list is a usable smaller packet**, and a host that counts in tokens drops pieces from the end until its own count fits. (It need not be the packet that a smaller `max_bytes` would give.)
9. **Coverage, the sentence, and the warnings** a question of today gives (`query_term_unmatched`, `query_term_expanded`, …), each with the number of its question. A word that nothing holds is named also when other words brought passages.

Same request, same generation: same bytes.

#### The packing, in rules that have one reading

There is a set of chosen pieces, at first empty. No two pieces of one file touch or overlap; the rules keep it so. Go through the row, one pick after the other:

1. **Join with all it meets.** Take *every* chosen piece of the same file that the pick overlaps or touches (`next.start ≤ piece.end + 1` and the reverse). There may be none, one, or two and more. Pick and pieces become one piece from their first line to their last. (`find.sharedLines` finds the shared lines.)
2. **Its cost** is the bytes of the new piece less the bytes of the pieces it swallows. A pick that lies wholly in a chosen piece costs 0.
3. **It is taken** if the bytes chosen so far and its cost are at most `max_bytes`, and the number of pieces *after* the joining is at most `max_passages`. Otherwise it is left out, and nothing changes. It is counted under `by_count` if the number is too large, else under `by_budget`.
4. **As long as nothing is chosen,** a pick that is larger than `max_bytes` is shortened and not left out. Its *best line* is the one that holds the most different groups of the question's plan, the earliest of equals; for a pick that only the channel of meaning brought, its first line. Around it lines are added in turn, the next one below, then the next one above, as long as each fits; a side ends at its first line that does not fit or at the passage's end. `cut` is true. **If the best line alone is larger than `max_bytes`, the pick gives no text:** it is left out and counted under `line_too_long`. No line is ever divided.
5. **The end.** The row is through, or **16 picks one after the other** were left out. Each pick that is taken sets this count back to 0. What stands behind the end is counted under `not_tried`. A full number of pieces does not end it: a later pick may still join.

**A copy goes where its pick goes.** A pick that is left out, for the budget, the number of pieces, a too long line or behind the end, takes the copies named for it into the same count: a pick with two copies left out for the budget adds 3 to `by_budget`. Copies are no picks of the row, so they are no tries of rule 5.

**After a cut a copy stays only with the lines that repeat the piece.** Its text equals the pick's after joining white space. It stays in `also_in` only if it has lines that hold exactly the words of the part that was taken, counted from the start of the text: the first of those words begins a line of the copy and the last ends one. Those are then its first and last line, and `of` is the lines of the cut piece. A copy without such lines is left out and counted under `by_budget`, since the budget made the cut. Such a copy counts there and does not set `best_left_out_rank`, which speaks of picks of the row.

`by_per_file` counts what step 3 and 4 of the list above dropped for `per_file`. Every pick is so in a piece, in an `also_in`, or in exactly one of these counts. `best_left_out_rank` is the earliest place in the row that was left out.

#### What a byte count holds

A piece's text is its lines as the index keeps them, with one line break (one byte) *between* two lines and none after the last. `bytes` is the sum over all pieces of the UTF-8 bytes of that text, before JSON writes it. Nothing else counts to `max_bytes`: no path, no `also_in`, no space a host puts between two pieces. The whole answer's size is `envelope_bytes`.

#### What `also_in` holds

One entry for each copy: `root_id`, `path`, its own first and last line, and in `of` the lines of *this* piece it repeats. The line numbers may differ in count as well, since spaces and line breaks are ignored in the comparison. After a cut, its own lines are those that repeat the cut piece ([above](#the-packing-in-rules-that-have-one-reading)), never the whole copy. At most 20 stand there, in the order of the row; `also_in_more` counts the rest. **Copies are looked for only among the picks,** and picks come only from files the asker may see and the filter lets through (step 1). So no hidden copy can be named or counted, and the list does not claim to be complete.

#### Worked cases

Files `a`, `b` and `c` have lines of 9 bytes; ten lines are 9 × 10 + 9 breaks = 99 bytes. `a 1–10` means lines 1 to 10 of `a`. *(Run through a small model of the rules in Python, which also packed 200,000 random rows: no packet above a limit, no two pieces that touch, every pick accounted for. The model is not the engine and is not in the repository.)* The last three rows were worked out afterwards with a few lines of Python of their own, not with that model.

| Rule | Row of picks | Limits | Packet |
| --- | --- | --- | --- |
| `max_passages` | `a 1–10`, `b 1–10`, `a 11–12` | 1,000 bytes, **1** piece | `a 1–12`, 119 bytes. `b` would be a second piece: `by_count` 1. The third pick joins and is taken |
| Two pieces met | `a 1–10`, `a 21–30`, `b 1–10`, `a 8–22` | 400 bytes, 3 pieces | `a 1–30`, then `b 1–10`: 398 bytes. The last pick costs 299 − 99 − 99 = 101 and brings three pieces down to two |
| Bytes at the edge | `a 1–10`, `a 11–20` | 199 / 198 | 199: `a 1–20`, whose text is 199 bytes, since the break between the two now counts. 198: only `a 1–10`; `by_budget` 1 |
| First pick too large | `a 1–40`, best line 15 | 256 | `a 3–27`, 249 bytes, `cut`: 12 lines on each side; the 26th line would make 259 |
| Line too long | `n 1`, one line of 400 bytes; `b 1–10` | 256 | `b 1–10`; `line_too_long` 1. Without the second pick: no piece at all, and the sentence says that text was left out |
| Questions in turn | first: `a 1–10`, `b 1–10`; second: `b 1–10`, `c 1–10` | 1,000 | `a` for 0, `b` for 0 and 1, `c` for 1 |
| The 16 tries | a small pick, 15 too large, a small one, 15 too large, a small one | 300 | the three small ones; `by_budget` 30. With 16 too large in a row after the first: the end, `not_tried` 1 |
| Copies | `x 1–3`; `y 3–4` with the same words, broken into two lines | 1,000 | `x 1–3` with `also_in` `{y, 3, 4, of [1, 3]}` |
| A cut, and the copy has the lines | `a 1–40`, best line 15; `w 1–80`, the same words, one a line | 256 | `a 3–27`, 249 bytes, `cut`, with `also_in` `{w, 5, 54, of [3, 27]}` |
| A cut, and the copy has not | `a 1–40`, best line 15; `t 1–20`, the same words, two lines of `a` on each | 256 | `a 3–27`, `cut`, and no `also_in`: no line of `t` ends where line 27 of `a` ends. `by_budget` 1 |
| A left-out pick and its copy | `n 1`, the words of `a` on one line of 399 bytes; `a 1–40`, its copy | 256 | No piece; `line_too_long` 2. The copy, in short lines, could have been cut to fit, and is not: it went where the pick went. Whether it should stand for its pick is [VQ-328](../open-questions.md) |

### Tokens

The engine knows no tokeniser and will not (each model has another, and they change). Two ways, both cheap: `max_bytes` set by the host's own ratio, and the cut from the end described above. Each piece carries its byte count.

### What "complete" means

**On one device:** every file the index *knows of*, inside the caller's rights and filter, was searched in full in the word channel. In formula: `files_known = searched + waiting + too_large + unreadable + budget_exhausted + not_text`, and `complete` is true when all but `searched` are 0 **and none is unknown**, under a time filter `unknown_time` too, since such a file may belong to it. It never means "every file that exists".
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

A file under `unreadable` or `budget_exhausted` may still have passages of its text *before* the change; they are searched, and the file is counted in that state all the same, since its present text was not. **A piece from such a file says so:** its `file_state` is the file's state and not `searched`, and the sentence has a rule for it ("One passage is from an older text of a file that can no longer be read").

**Under a filter** the account speaks of the files the filter asks for, and there one count can be missing. `not_read` knows how many files of a root were not text; it knows neither their paths nor their times.

| Filter | `not_text` | Why |
| --- | --- | --- |
| none, or `roots` alone | the sum over the visible roots | it is kept for each root |
| `kinds` | 0 | the eight kinds are kinds of text. A file under another state than `searched` has no known kind: it stays in its state, and the answer is not complete |
| `paths`, `path_prefix`, `modified_from`, `modified_to` | **`null`, and `complete` is false;** 0 if the count of every root in question is 0 | Two folders with one picture each, one under `alpha/` and one under `beta/`, store the same number; the prefix `alpha/` needs two different answers. The engine cannot tell them apart, so it does not guess |

The sentence then says: "Files that are not text are not counted under this filter." So an answer under a path prefix is hardly ever `complete` in a folder with one picture, and `require_complete` refuses it: **it fails closed.** Storing one entry for each such file would mend it, at a price in every write: [VQ-321](../open-questions.md).

**An index that lacks the key** was walked by an older library, or last written by one: `not_text` is `null`, `complete` is false, and the sentence says "Files that are not text were not counted; index the folder again to know". An index in the oldest form (`HYBMAN01`) has no `meta`, and there `too_large`, `unreadable` and `budget_exhausted` are `null` too. **If a host names the files itself** (`apply_changes`, as the phone app), the engine never hears of a file the host left out. Then `known_from` is `host`, `not_text` is left out, and `complete` speaks of what the host named.

- `filtered_out` and `unknown_time` stand beside this sum: those files were not asked for.
- Complete is about **looking**, `left_out` is about **showing**. An answer can be complete with seven passages left out; the sentence says both.
- `require_complete: true` and not complete: an error `INCOMPLETE` with the coverage part, no passages (assumes VD-04 as recommended).
- Hidden files are not counted at all, not even as "some". Where the caller's rights are not known to cover everything, the answer says `undisclosed: possible`, **always**, whether or not anything was hidden (SPEC-ANSWER-16). It never says that something *was* hidden. The first text of this part made it a wish of the host; then its absence would have told something. **`none` is never said before step H2:** it needs an owner's declared list of labels (SPEC-RIGHTS-18), and no call of this engine takes one.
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
2. Facts within 2,000, 6,000 and 20,000 bytes against today's best way (ten passages cut to the same bytes), question by question, with a paired bootstrap over the cases. Beside it, reported and no bar: a stronger opponent, the ten passages *each with the passage before and after it*, joined and cut to the same bytes; and each kind of case, and the cases in Tamil, by themselves ([VD-99](../decisions.md#asked-after-the-outside-review)). **Pass:** better at 6,000 beyond the 95 % interval; at the other two not worse by more than 10 points, which is what 160 cases can show ([VD-83](../decisions.md)). *Stop:* no gain after two honest attempts; then ranking is the lack.
3. "Right silence" (no evidence exists) not worse, by [a rule that a script can check](../test-plan/data.md#a-case-without-an-answer).
4. Each brute-checked: never above `max_bytes`; every line, every `also_in` and every file name against a list of the files this asker may see, a list that comes from the maker of the test folder and not from the engine; no hidden path or count (compare with an index without those files); the sum of the states; every piece equals the lines of the text the index was made from, not of a file that has changed since; any beginning of the list is a valid packet.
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
