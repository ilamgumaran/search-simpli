# Part a: the plan and the scoring kernel

**Status: Proposed.** Part of the [design](README.md). Nobody has run this design. Nothing here binds a build.

## What it is for

Today the engine reads a question, decides on the spot which words count and how much, and scores as it goes. If two indexes do that, each decides by its own contents, and their scores cannot be compared.
This part takes the deciding out and writes it down once, as a **plan**: the words, their accepted spellings, and one number (a *weight*) for each. What is left is a small loop, the **kernel**, that needs only what is in the passage itself. The same plan gives the same
score for the same passage in any index and on any machine. On one phone it changes nothing a person sees; it removes one costly step from the inner loop.

## What exists today

| Piece | Where | What it does |
| --- | --- | --- |
| The BM25 formula | [`scoring.zig`](../../../zig/src/core/scoring.zig), `bm25Contribution` | Works out `idf` with `@log` **for every posting**, then the part of one word in one passage, in `f32` |
| The same, logarithm once per word | [`title_field.zig`](../../../zig/src/core/title_field.zig), `Bm25Term` | Holds `idf`; its test shows equal bits with `bm25Contribution` |
| Body scoring | [`postings.zig`](../../../zig/src/core/postings.zig), `SparseScorer` | Walks the lists together; adds the parts in the order the words are resolved |
| Groups (spelling, folded forms) | [`fuzzy.zig`](../../../zig/src/core/fuzzy.zig) `scorerTerms`, [`fold.zig`](../../../zig/src/core/fold.zig) `compute` and `merge` | Best member of a group counts, at one document frequency, the largest among the members. Member weights are 1.0 or 0.5 |
| Title part | `title_field.zig` `scoreQuery`, `Titled` | `2.5 × (sum of the title's word parts × share of the question's words found)`, added to the file's best passage |
| Two callers of all this | [`engine.zig`](../../../zig/src/core/engine.zig) `queryTraced` for `content`; [`filename_field.zig`](../../../zig/src/core/filename_field.zig) `scoreQuery`, `merge` for `both` | **Two separate loops** |
| Statistics of what the caller may see | [`scope.zig`](../../../zig/src/core/scope.zig) `visibleCollection`, `documentFrequency` | Counts per root and set of labels, up to 64 sets a root, then exact counting |
| Order of equal scores | [`hybrid.zig`](../../../zig/src/core/hybrid.zig), `TopK` | By `document_index` |

Measured: a word in more than 10 % of 100,000 files takes 770 µs at the median through `serve`, a word in 1 file 8.8 µs ([measured baseline](../../measured-baseline.md), section 7.3, S7-T3, a loaded Mac).

**Four things found while reading, which matter below:**

1. **The two loops add in different orders.** Under `content` a grouped word is moved behind all ungrouped ones (`fuzzy.scorerTerms` appends the groups). Under `both` it stays in its place in the question. With three or more words the last bits of a score can differ between the two ([how far](#how-far-a-score-moves-and-how-far-it-may)). `both` adds in the question's order already.
2. **A path prefix changes the statistics under `both` and not under `content`.** `filename_field.scoreQuery` counts its passages with `hybrid.inScope`, which includes the prefix; `scope.visibleCollection` leaves the prefix out, as [`title-field-v1`](../../title-field-v1.md) says of the body and the title. So under `both` with a prefix, body and title parts are counted over two different collections and then added. `filename` counts its names inside the prefix too.
3. **Within one folder index the order of equal scores is already independent of the index.** Passages are stored in path order, and inside a file in the order they were cut ([record v5](../../documents-v5-source-v2-format.md)). So `document_index` order *is* (path, position in the file). It needs only to be written as such.
4. **Inside one file a tie is broken by a hash.** Both loops give the title's part to the file's best passage, and of two with one score to the one with the **smaller id** (`Titled.better`; `rankChannels`). An id is a hash, so this choice is neither early nor late. The specification says *the earliest* (SPEC-SCORE-11), which a reader understands and another program can repeat. That moves once, with A2.

## The design

### The plan, in memory

New core file `plan.zig`. A plan is one block, owned by the caller, never changed once made (assumes VD-03 as recommended).

```
Plan
  scoring        u16        1 = bm25-w1
  shared         Names      collection, fields_version, analyzer, cutter, counts_version: what a leaf must share
  k              u16        1..1000 (the C ABI keeps 1..100 for now)
  k_long         u16        the longer list for steps done only at the asker (first value 2k)
  channels       u8         bits: words, names, meaning
  k1             f32        1.2
  b              [3]f32     body, title, name. **Until D1 every plan made here has 0.75 in all three**
  average        [3]f32     mean length: body, title, name
  title_weight   f32        2.5; 0 = no title part
  asked          u16        number of groups of the question (the title part divides by it)
  groups         []Group
  members        []Member
  text           []u8       all words, end to end
  filter         ?Filter    commerce part, null today; roots, labels and prefix stand in `scope`
  order          []OrderKey empty = by score
  score_step     f32        0 = exact score
  group_cap      ?Cap       one hit a file for `both`; else null today
  after          ?Cursor    null = first page

Group   { first u32, count u16, need u8, flags u8 }                          8 bytes
Member  { text_start u32, text_length u16, reason u8, reserved u8,
          body f32, title f32, name f32 }                                   20 bytes
```

- `need`: `should` or `must`. Today every group is `should`.
- `reason`: typed, folded, verb form, near spelling, synonym. It exists for the explanation of a result and never touches the score. A message has no field for it: it stays with the asker, who made the plan, and is not part of the plan's id.
- **What a leaf may spend is not in the plan.** Time and budget stand beside it, in the request ([part i](instance-among-others.md#the-leafs-budget)), as in the specification's messages. Else a second try with more time would be another plan, and page two would not follow page one.
- `body`, `title`, `name`: **the finished weight** in that field: rarity × member weight. 0 means "do not look there".
- The plan carries what a leaf must share: `scoring`, collection, `fields_version`, `analyzer`, `cutter` and `counts_version`. A leaf with another one refuses (SPEC-PLAN-05, SPEC-PLAN-06). How the words were found (`fold-groups-v3`, `fuzzy-v1`, `title-field-v1`) concerns only the planner: it stands in the local report, and in a message under `extra`, which has no effect.

**Size** *(arithmetic)*: a question of 8 words with 3 members each: 8 × 8 + 24 × 20 + about 200 bytes of text + 80 fixed = about 830 bytes. It lives in the request's own memory, as the resolved words do today.

**Limits of a local plan** are the widths of its fields. Today a question has no limit of its own, so each is refused by a name (*new* names; none is a contract until A2's task moves one):

| Field | Largest | One more gives |
| --- | ---: | --- |
| groups of a question, `asked` | 65,535 | `QuestionTooManyWords` |
| members of one group | 65,535 | `GroupTooManyWords` |
| bytes of one word | 65,535 | `QuestionWordTooLong` |
| members, and bytes of text, in all | 2^32 − 1 | `PlanTooLarge` |
| `k` | 1,000 (the C ABI: 100, as now) | today's refusal of `top_k` |
| units, and units holding a word, in `Counts` | 2^32 − 1, and never more holding than there are | `CountsOutOfRange` |

They are checked while the plan is made, **before a list is opened**. The test build counts opened lists, and the count at a refusal is 0.

**A local plan is not a message's plan.** The same question can be a good plan here and have no form as a message:

| | Local plan (`plan.zig`) | Plan in a message ([part 4](../spec/04-plan.md)) |
| --- | --- | --- |
| Limits | the table above | 64 groups of 32 words in the text and 32 in the title, words of 1,024 characters, 32 filters |
| Roots, prefix | in `scope`, beside the plan | filters `in` on `root` and `starts_with` on `path` |
| Labels, time, budget | in `scope` and `limits` | in the envelope |
| `reason` of a member | there | not there |
| Fields | body, title, name | any the collection declares |
| Its id | none | the hash of the canonical form |

**One conversion each way,** in the test build from A2 and in the library from H1:

- **To a message.** It is refused as `invalid`, before anything is sent, with the name of the first thing that does not fit: a 65th group, a 33rd word, a word over 1,024 characters, a weight outside 2^-20 to 2^20. The last can happen: a word that stands in every one of more than about 520,000 passages weighs less than 2^-20, and from about 8.4 million on its weight is exactly 0 *(arithmetic)*. **Such a group is not left out in silence;** what becomes of it is open ([VQ-320](../open-questions.md)). So a local question of more than 64 words cannot be sent ([VQ-116](../open-questions.md)).
- **From a message.** First every check of part 4, then into the fields here. A plan that is in order there and names a field, a filter or an order this build does not have is refused as `cannot_run_plan`. A `b` that differs from field to field fits: that is why `b` has three places, though nothing in this engine sets them apart before D1.

### Making a plan

New core file `planner.zig`. It joins what `engine.queryTraced`, `engine.computeGroups` and `filename_field.scoreQuery` each do now.

```
make(allocator, question: Question, counts: Counts) !Plan
```

`Counts` is the only way the planner sees any index. Five calls, answered over **what the caller may see**:

| Call | Gives | Answered today by |
| --- | --- | --- |
| `collection(field)` | number of units (u64), total length (u64) | `scope.visibleCollection`; the title and name fields' own tables |
| `frequency(term, field)` | units holding the word | `scope.documentFrequency` |
| `key_mates(key)` | the dictionary's and titles' words with this folded key | `fold.KeyMap` |
| `verb_forms(term)` | candidate forms held | `verb_forms.zig` |
| `near(term, distance)` | all words within the distance, **uncut**, each with its frequency | the scan in `fuzzy.compute` |

For one index `Counts` is that index. For several it adds them up ([part f](several-indexes.md)). In a network it is a helper's summed cards ([part i](instance-among-others.md)). The planner does not know which.

Steps:

1. Analyse the text; keep each different word once, **in the order it first occurs**. This is the order of the groups and of every sum.
2. For each word: folded and verb forms (`fold-groups-v3`); if none, and nothing visible holds the word, near spellings (`fuzzy-v1`). The choice "the best three" is made here, over the summed counts.
3. A group's frequency is the largest among its members, per field, as today.
4. `weight = member_weight × idf(frequency, units)`, as `f32`.
5. Averages: `f32(total) / f32(units)`, the formula of `scope.zig` now.

**The logarithm.** `idf = ln x` with `x = 1 + (N − df + 0.5) / (df + 0.5)`. The argument is computed in `f32` as today, in this order: `N` and `df` to `f32`, subtract, add 0.5; `df` plus 0.5; divide; add 1. The logarithm is a **function of our own** in `plan_math.zig`. **The rule: it gives the binary32 number nearest to ln x, for every binary32 `x` from 1 to 2^33.** No other argument can come: `N` is under 2^32 and `df` is not above `N`; the planner refuses other counts.

*The algorithm.* All in `f64`, one operation after another as bracketed, no fused multiply-add:

1. Take `x` apart by its bits: `x = m × 2^e`, `m` from 1 to under 2. If the 23 bits of the fraction are `0x3504f3` or more, halve `m` and add 1 to `e`. Now `m` lies between about 0.707 and 1.414.
2. `g = m − 1`; `s = g / (2 + g)`; `z = s × s`.
3. `r = 0`; then ten times, from c10 down to c1: `r = z × (c + r)`.
4. `t = 2 × s`; `high = e × H`; `rest = t + (t × r + e × L)`; `h = high + rest`; `left = rest − (h − high)`.
5. If `left` is not 0 and the last bit of `h` is 0: `h` takes one step, the neighbour above if `left` is above 0, the one below if not.
6. Round `h` to `f32`.

| Constant | Bits (binary64) | | Constant | Bits |
| --- | --- | --- | --- | --- |
| H, the first part of ln 2 | `3fe62e42fef00000` | | L, the rest of it | `3dd473de6af278ed` |
| c1 = 1/3 | `3fd5555555555555` | | c6 = 1/13 | `3fb3b13b13b13b14` |
| c2 = 1/5 | `3fc999999999999a` | | c7 = 1/15 | `3fb1111111111111` |
| c3 = 1/7 | `3fc2492492492492` | | c8 = 1/17 | `3fae1e1e1e1e1e1e` |
| c4 = 1/9 | `3fbc71c71c71c71c` | | c9 = 1/19 | `3faaf286bca1af28` |
| c5 = 1/11 | `3fb745d1745d1746` | | c10 = 1/21 | `3fa8618618618618` |

*What was run* (23 December 2026, one Mac, arm64; none of it is the engine):

- In C, **all 276,824,065 arguments** beside a second way of about twice the digits: none wrong. The largest error is therefore half a unit in the last place of `f32`, that of rounding once. Before step 6 the value is off by at most 1.03 units of `f64`. The SHA-256 of all results in ascending order of `x`, four bytes each, lowest byte first, is `07ff90fdaf7f166ac3183fdcc4abfe79df0fc3538d14281900820342233f20ed`, the same from both ways. **A builder in any language has one number to reach.**
- Without step 5 two arguments come out wrong, `41178feb` and `4c5d65a5`: their logarithm lies so near the middle between two numbers that `f64` alone cannot tell the side.
- macOS's `logf` was not the nearest for 5,429 of them, and never off by more than one step.
- In Python, in the repository's checks: [`tests/test_vision_own_logarithm.py`](../../../tests/test_vision_own_logarithm.py), against 60 digits: the thirty hardest arguments, every power of two and its neighbours, every `df` of every `N` to 160, and 40,000 drawn ones; the four operations against exact fractions; planted faults.

*Not run:* the function in Zig; any other processor. Its Zig form is step A2's to write, and VT-BITS-02 compares the digest above on each target.

The specification asks only that the logarithm be rounded once, and lets two askers differ in the last bit (SPEC-SCORE-14); a plan names its weights, so nothing depends on it. **This engine keeps the stricter promise for itself** ([VQ-114](../open-questions.md)): two of its planners with the same counts make the same weights on any machine, and no scoring depends on the platform's `logf`, whose last bits [differed between two builds](../zig-feasibility.md#4-the-same-score-on-every-machine).

### The kernel

New core file `kernel_bm25.zig`, seeded from `Bm25Term`. For one word in one passage:

```
norm = (1 − b) + (b × length) / average
part = (weight × (tf × (k1 + 1))) / (tf + k1 × norm)
```

All in `f32`, evaluated exactly as bracketed, no fused multiply-add, `k1 + 1` worked out once. These are the operations and the order of `bm25Contribution` now.

**Moving the member's weight into the plan changes no bit.** Today a member's part is `m × ((idf × …) / …)`. In the plan it is `((m × idf) × …) / …`. All `m` in use are 1.0 or 0.5, and halving a binary number is exact. A later rule with, say, 0.8 is no trouble either: it has no "before" to equal.

**One loop for all callers.** `leaf.zig` holds `run(index, plan, scope, limits, out) !void`, where `limits` is the request's budget, zero for none:

1. Look each member's text up in this index's dictionary. Not there: drop it. A `must` group with no member left in the body and in the titles: the answer is empty (SPEC-PLAN-08: a title may meet it).
2. Open the lists (from the encoded lists after S6-T48, through its cursor).
3. Walk them together, one passage at a time, lowest first, as `SparseScorer.next`.
4. In the plan's group order: the group's best part (compare, keep the larger); add it to the sum, which starts at 0. **A `must` group of which this passage holds no word:** look whether the file's title holds one. If not, the passage is no hit and is left. (Step 1 asks only whether the *index* holds the word; this asks the passage, SPEC-PLAN-08.) The titles are read before the walk, so a plan with a `must` keeps for each titled file which groups its title holds.
5. Visible? Filter passed? As `hybrid.inScope` now, **before** it can take a place.
6. Offer to the bounded top (`hybrid.BoundedTop`, moved to the [merge core](several-indexes.md)).

**The title part** *(assumes VD-22 as recommended, option A)*, per file:

```
sum      = title parts of the groups found in the title, in group order, from 0
coverage = f32(groups found) / f32(asked)
title    = title_weight × (sum × coverage)
```

It is added to the file's best visible passage, **of several with that score the earliest**, or stands alone on the file's first visible passage that satisfies every `must` group. `Titled` does the same but for the tie (finding 4). It needs one thing of the store: **all passages of a file are in one index.** That holds today and is a rule from now on ([VD-13](../decisions.md): split by document).

**If VD-22 is decided as option B** (a new rule without coverage): `asked` and the multiplication by coverage go, about 30 lines fewer. The cost is not code: the title weight must be chosen again on the title questions and confirmed on held-out ones, and the order of results changes for good.

### The order of results

One comparison function, used by the leaf, the join and every merger:

`the entries of the plan's order, one after another → score, unless an entry was it → key, bytes → document hash → passage's number`

This is SPEC-MERGE-02. A shop's "step, then its own figure" is two entries of `order`. **The partition is not in it:** it chooses only which of two equal copies is kept. The key is the file's path, with its root before it where an index has more than one root. The hash decides only when two parts hold different states of one key. Within one index a key stands once, so it is never read there. `(key, position)` is what `document_index` means in a folder index now, so **no tie between two results moves** there. The tie *inside* a file, which passage gets the title's part, does (finding 4). In an index made by `import-json` the records may lie in any order; there an exact tie may change once.

### `both` and `filename`, as plan and loop

`content` is the plan above. The other two searches of today are plans of the same kind. The rules are those of [part 4, section 6](../spec/04-plan.md#6-the-questions-of-a-folder-of-files-written-as-plans); this is how the engine carries them out.

**`both`**

```
plan  = make(question) as for `content`: groups, body weights, title weights, title part
        + group_cap { by: document, most: 1 }
names = name_plan(question), only for the report (below)

for each file, its passages in the order of the index:
    best = none
    for each passage that passes roots, labels, prefix:
        s = sum of its groups' best parts, in the plan's order
        if s > best.s: best = this passage             # strictly: the earliest stays
    t = title part of the file, or 0
    if best:        offer (best.passage, best.s + t);  report.body.offer(file, best.s)
    else if t > 0:  offer (first visible passage, t)
offer keeps the best k by: score, then path, then place in the file
```

Two facts of the store make this one walk without a table for each file: a file's passages stand together, and the title part of a file is known before the walk (`title_field.scoreQuery` gives it for all files first). For an index whose files do not stand together (`import-json`; `Field.contiguous` is false) the loop keeps a table with one entry a file, as `rankChannels` does now with `slot_of_file`.

**`filename`**

```
names = for each different typed word, in order: weight = idf(files whose name holds it, all visible files)
for each file that passes roots, labels, prefix, and whose name holds a word:
    s = sum of the words' parts; tf, length and mean length are those of the name
    offer (first visible passage, s)
```

Same kernel, `k1`, `b` and order. The name is the last part of the path without its ending (`stem`), split by the index's own analyser. No spellings, folded forms or title part: a name search finds what was typed. **If no visible name holds any of the words, the answer is empty**; the loop is not run, since a plan without groups is a shelf that brings everything (SPEC-PLAN-09). The same holds for `content` and `both`.

**The name channel under `both` only reports.** Its scores never enter a sum, and no weight joins the two channels: that was so once (reciprocal ranks) and ended with S5-T2. What the answer says of a hit, and from where:

| In the answer | Is | Comes from |
| --- | --- | --- |
| `score` | The sum: body and title. Under `filename` the name's sum | the main list |
| `ranking.lexical.score`, `.rank` | The file's best passage **without** the title part; its place among the first `candidate_k` files ordered by that score, then path; `null` beyond | `report.body`, a second bounded top fed in the same walk |
| `ranking.filename.score`, `.rank` | The name's sum; its place among the first `candidate_k`, same order | `names`, run over the name lists |
| `ranking.title.score` | The title part, or `null` | the main list |
| `matched_in` | `content` if the body score is above 0, `filename` if the name's is | the two above |
| `match_sections.*.matched_terms` | The words **as typed**, each once, in order, that stand in the name or in this passage's text. A spelling that was found is not listed here; it stands in `warnings` | the texts of the hits, read again by `filename_response.zig` |
| `truncated`, `pending_files` | Of what the caller may see | the folder, as now |

So `candidate_k` changes what is reported and never what is found. `leaf.run` takes the two report tops as options that `content` leaves out; nothing of them stands in a plan or crosses to another instance. The memory for a question: 8 bytes for each of `candidate_k` files, twice: 1.6 KB at the default of 100 *(arithmetic)*.

**Where today's two loops differ,** all of it, and what the one loop does:

| | `content` today | `both` today | One loop |
| --- | --- | --- | --- |
| Body counts under a path prefix | all the caller may see | only inside the prefix; `filename` too | all the caller may see ([VD-50](../decisions.md)). **Moves `both` and `filename` with a prefix** |
| Grouped words in the sum | after all others | in their place | in their place. Moves `content` |
| Title words in the sum | in byte order | the same function | in the question's order. Moves both |
| Best passage of a file, on a tie | smaller id | smaller id | the earliest. Moves both |
| Results for one file | several | one | the cap in the plan |
| Order of equal scores | place in the index | path, then id | the one comparison below ([order](#the-order-of-results)); equal to both in a folder index |
| `score` in the answer | `1 / (60 + rank)`, also with words alone | the sum | **each stays as it is**; the writer of the answer does it, not the loop |
| `candidate_k` | cuts after the sum, never under `top_k` places | cuts no list; bounds the reported ranks | the same |
| Modes | words, vectors, both joined | words only, else `InvalidRetrievalMode` | the same refusal |
| `candidate_k` below `top_k` | allowed | `CandidateDepthTooSmall` | the same refusal |
| Index without name sections | searches | `FilenameIndexUnavailable` | the same refusal |
| Engine opened without its folder, so without a title field (only inside the library's own tests and tools) | no title part | reciprocal ranks of the two channels | no title part; **the old joining by rank goes** with `fuse` |

### Concurrency

A plan is read-only. Many threads may run one plan over many indexes. The kernel holds no state but its own cursors.

## What changes once, for one phone

| Change | Who sees it | Size |
| --- | --- | --- |
| Grouped words added in their place, not at the end (`content`) | Questions of three words or more, with a group that is not last | At most `n − 1` units in the last place for one score, `n` its parts ([proof](#how-far-a-score-moves-and-how-far-it-may)); 4 was seen with 7 ordinary words. Order changes between scores that lie that near |
| Title words added in question order, not byte order | Files whose title holds three or more of the words | At most `2m + 4` units, `m` the title's parts |
| Of two passages of one file with the same best score, the title's part goes to the earlier and no longer to the one with the smaller id | `content`: which of the two stands higher. `both`: which passage is cited | Exact ties in one file. **And, by rounding, two passages of one file that nearly tie:** if the first three rows turn their order, the title's whole part goes with it. In the Python reference: 4 of 1,211 places of `both` on J2's questions |
| Our own logarithm | Any score | A weight moves by one step where the platform's `logf` was not the nearest value; the score by at most `n + 2m + 2d + 6` units (below) |
| Statistics under `both` and `filename` with a path prefix follow the rule of `content` | These two with a prefix only | **A real change of scores and maybe of order.** It needs a decision: [VD-50](../decisions.md) |
| Ties in `import-json` indexes | Exact ties only | Rare |

They are taken **together, in one release,** so that scores move once.

## How far a score moves, and how far it may

The first text of this page said "the last bit or two", and step A2's bar was "4 units". Both were wrong: the outside review of 23 December showed a counterexample. This section is the bar's ground.

**Words.** `U` is the distance between neighbouring binary32 numbers at the largest of the scores compared. A *gap* is the exact difference of two scores divided by `U` (not a count of numbers between them: that count doubles where it crosses a power of two). `n` is the number of parts added into a score: one for each group of the plan the passage holds, and one more for the title's part, if it carries one. For two passages, the larger `n`.

**The bound for the order of adding.** *Two orders of the same parts differ by at most `n − 1` units; and if two passages change places, their old gap and their new gap together are at most `2(n − 1)`.*

*Proof.*

1. All parts are 0 or more. Rounding never turns the order of two numbers. So the running sums never fall, and none is above the last one, the score.
2. The first addition, to 0, is exact. There remain `n − 1` additions that round, and an addition of 0 does not.
3. One rounding errs by at most half the distance between neighbours at its own result. By 1 that is at most `U/2`. So a score lies at most `(n − 1)/2` units from the true sum of its parts.
4. The true sum does not depend on the order. So two orders of one passage differ by at most twice that: `n − 1` units.
5. Let A stand before B in the old order and behind B in the new: `A_old ≥ B_old`, `B_new ≥ A_new`. Then old gap + new gap = `(A_old − B_old) + (B_new − A_new)` = `(A_old − A_new) + (B_new − B_old)`, and by 4 each bracket is at most `n − 1`. ∎

A score with a title part is a sum of the body's parts in one of the two orders, and then the title's part, the same number in both. That is one more addition, which `n` counts.

*How near real numbers come.* Searches written by the review's verifier and run again for this text (Python and C, on formulas and not on the engine; their gaps count the numbers between two scores):

| Search | Result |
| --- | --- |
| Words that stand in nearly every passage, one rare word typed last, collections of 100,000 to 10 million (`worst.py`, 400 rounds) | Old and new gap together: 2 at 4 parts, 4 at 6, **6 at 7** (bound 12), 6 at 8, 10 at 12, 18 at 20, **33 at 35** (bound 68), 62 at 64 (bound 126). Single gaps over 4 from 7 parts on |
| Every passage that could exist for random ordinary questions, half their words grouped (`ordinary.c`) | One score moves by up to 2 units with 3 words, 3 with 5, 4 with 7. Some possible pair changes places in 62 of 4,000 questions of 3 words, 855 of 4,000 of 5, 572 of 600 of 7, 116 of 120 of 8; a gap over 4 in 2 of those 120 |
| 160 million random pairs of passages, 3 to 10 words (`reorder.c`) | 3 pairs changed places, none by more than 2 units together |

So a change of place is rare between any two passages drawn at random, and in a large collection with long questions it *will* happen. "Within 4 units" is certain for three parts only.

**The other causes.** The test build takes them one at a time, each beside the step before it. Each has its own allowance, worked out here before anything is run:

| Step of the test build | What moves | Allowance for one score | How it is had |
| --- | --- | --- | --- |
| **G.** Groups in their place (`content` only; under `both` and `filename` nothing may move) | The order of the body's parts | `n − 1` | The proof |
| **T.** Title in the question's order | The title's `m` parts, in another order; then the share, the title weight, the last addition | 0 for `m` up to 2 (one addition gives the same either way); else `2m + 4` | The sums differ by `m − 1` units of the title's sum. Seen as a share of the value that is at most `2(m − 1)` times 2^-24; two multiplications in each build add 4 of them; one such share is less than one unit. The last addition adds one unit; the rest is rounding up |
| **L.** Our own logarithm | Weights whose old logarithm was not the nearest. `d` is the most steps any weight moved, counted over all arguments before the run (macOS's `logf`: 1) | 0 if no weight of the question moved; else `n + 2m + 2d + 6` | A part moves by at most `2d + 4` shares of 2^-24 (its weight, and two operations in each build); the body's sums add `n − 1` units, the title's sum and its two multiplications `2m + 2`; rounded up |
| **I.** Tie inside a file: the earliest, not the smaller id | The title's part goes to another passage of the file | none: only for body scores with **equal bits** | SPEC-SCORE-11 |

For two passages that change places in a step, old gap and new gap together are at most the sum of their two allowances, by line 5 of the proof.

*Run for T and L* (`title_log2.c`, 10 million random scores for each number of title parts, 0 to 32): order moved one score by up to 4 units with 3 to 5 title parts, 6 with 7, 8 with 32; the logarithm, each weight moved by up to one step at random, by up to 7 units, 9 with 32 title parts. Never more than half of an allowance. They are safe and not tight.

**One effect no bound of rounding covers, found while writing this.** The title's part goes to the file's best passage. If two passages of one file lie within rounding of each other, step G or L can turn which is best, and the *whole* title part moves from one to the other: far more than some units. In 20 million invented pairs of near-alike passages of one file it happened to 1,278 with 3 words and 5,046 with 8, and exact ties were made or broken by rounding twice as often as that with 3 words and twelve times as often with 8 (`carrier.c`). So the comparison is made **twice**:

- **Files:** each file by its best score. Here the allowances hold as they stand, since a largest value moves no further than the values it is taken from.
- **Passages:** a pair where one passage gained or lost the title's part between two steps is explained if the two passages of *that file* had body scores within the step's allowance of each other, before and after. All such pairs stand in a list of their own.

**What the maintainer is asked** ([VD-95](../decisions.md)): is a change of order by rounding accepted once, however long the question? This text assumes yes. *The other way:* today's order of adding, plain words first and groups after, is kept as a second rule for ever. It costs a field in every plan and message, a second path in the loop, each scoring vector twice, and two indexes that must agree on the rule before their lists may be joined. It saves changes nobody can see: two passages whose scores agree in six digits change places.

## What it costs, and what it should give

| What | Figure | Kind |
| --- | --- | --- |
| Words in over 10 % of 100,000 files | 770 µs today; the logarithm per posting goes away | Measured today; **the gain is not known.** A first guess is 10 to 30 % |
| Common short questions | About equal: making the plan costs one small block | Guess |
| Library size | +10 to 20 KB for planner, own logarithm and one loop; minus the second loop in `filename_field.zig` | Guess |
| Memory for each question | Under 1 KB more | Arithmetic |
| Product lines | about 900 new, about 500 gone | Guess |

## What could go wrong

[F-02](../failure-register.md) (different bits), F-08 (a leaf expands words by itself: impossible here, since only the plan names words), F-09 (old counts), F-66 (a phone made worse). New: [F-84](../failure-register.md#inside-one-engine-added-by-the-design) (two loops remain and drift apart), F-85 (a score digest that proves the wrong thing).

## How it is proven

1. **The kernel alone** (step A1): today's loops call the prepared kernel. **All bytes of all answers equal** on the J2, 181-question and 58-case sets. Judged on the three host builds (Debug, `ReleaseFast`, `ReleaseSmall`), on macOS arm64 and on Linux x86-64; no phone. *Stop:* one byte of an answer differs, or the median gain on words in over 10 % of files is under 5 %, or another class of question is slower by the five-run rule. Then A1 ends without a merge and the kernel comes with A2. **That counts as A1 done** for every step that waits for A1.
2. **The plan** (step A2): old and new side by side on the same sets and on all 480 WANDS questions, each asked three times, as `content`, `both` and `filename`, whatever field its set uses. The causes are taken **one at a time**, in the order G, T, L, I of [the table above](#how-far-a-score-moves-and-how-far-it-may), each beside the step before.
   - **Every pair that changes places is listed** with its cause, its old and its new gap, its number of parts and its allowance; files and passages apart; pairs that a moved title part explains in a list of their own.
   - **For each question set is reported** how many pairs changed places, and how many files or passages came into or left the first ten.
   - Whatever changes places within the allowance of its step is explained. The allowances are not changed after the first run.
   - The report's own fields under `both` (`matched_in`, `matched_terms`, warnings) are equal; a rank differs only among files whose pair stands in the list.
   - *Stop:* a pair no cause explains, or a judged question worse: a complete answer lost in the two project sets, or a slice of the gate under its bar. WANDS is reported as nDCG@10 before and after, with its paired interval.
   **With a prefix,** the same questions are asked under the prefix of a folder that holds some of their answers, in two steps that keep the causes apart. First the test build makes its weights from counts *inside* the prefix, as `both` does today: the same allowances must hold here. If they do, the loop is right, and what moves next moves by the rule alone. Then the weights of VD-50: every change of place is listed, and the judged path-prefix cases say whether it is better ([VQ-202](../open-questions.md)).
3. **Quality gate**: `scripts/j2_gate.py`, 290 questions, passes; the two project sets lose no complete answer.
4. **Bits**: a digest of all scores of a fixed set (weights, parts, sums, as hexadecimal), equal on macOS arm64, Linux x86-64 (the repository's checks), an iPhone and an Android phone, and in debug, `ReleaseFast` and `ReleaseSmall`. *Stop:* a difference that the written order of operations does not explain.
5. **Same as the reference**: the Python reference makes the same plan (weights compared as bits) and the same scores.

## What it needs from the maintainer

VD-03, VD-22 (as assumed), [VD-50](../decisions.md): statistics under a path prefix, for `both` and `filename`; and [VD-95](../decisions.md): a change of order by rounding, once.

## Alternatives refused

- **Two orders in the plan, to keep every old bit.** Three words of history would then live in the format of every message for ever. The one-time change is rounding, bounded [above](#how-far-a-score-moves-and-how-far-it-may); its cost and the other way are put to the maintainer as [VD-95](../decisions.md).
- **Weights as whole numbers.** Equal bits without thought, but coarser, and a second scoring rule beside today's. The four operations are enough.
- **Scores worked out ahead and stored in the index** (impacts). Faster, and wrong the moment the average length or the counts change. It also ties the store to one rule.
- **The planner inside the leaf, with a switch.** That is today's shape. It cannot give one ruler.
- **`f64` for the sum.** Twice the memory for scores, another set of bits, and no question where `f32` was shown to be too coarse.

## Weakest point, by its author

How far rounding moves a score is proved now; how often it changes a list people see is not known before A2 counts it on the question sets, and the searches here ran formulas, not the engine. And the design keeps `f32` and today's odd title rule to protect today's order; a cleaner rule exists for whoever would pay a new round of judging.
