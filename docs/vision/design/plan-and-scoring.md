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

**Three things found while reading, which matter below:**

1. **The two loops add in different orders.** Under `content` a grouped word is moved behind all ungrouped ones (`fuzzy.scorerTerms` appends the groups). Under `both` it stays in its place in the question. With three or more words the last bit of a score can differ between the two.
2. **A path prefix changes the statistics under `both` and not under `content`.** `filename_field.scoreQuery` counts its passages with `hybrid.inScope`, which includes the prefix; `scope.visibleCollection` leaves the prefix out, as [`title-field-v1`](../../title-field-v1.md) says of the body and the title. So under `both` with a prefix, body and title parts are counted over two different collections and then added.
3. **Within one folder index the order of equal scores is already independent of the index.** Passages are stored in path order, and inside a file in the order they were cut ([record v5](../../documents-v5-source-v2-format.md)). So `document_index` order *is* (path, position in the file). It needs only to be written as such.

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
  k1, b          f32, f32   1.2, 0.75
  average        [3]f32     mean length: body, title, name
  title_weight   f32        2.5; 0 = no title part
  asked          u16        number of groups of the question (the title part divides by it)
  groups         []Group
  members        []Member
  text           []u8       all words, end to end
  filter         ?Filter    commerce part, null today
  order          []OrderKey empty = by score
  score_step     f32        0 = exact score
  group_cap      ?Cap       null today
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

**Limits.** In memory none beyond `u32` counts: a local question is as long as it is today. Where a plan **arrives as bytes** (from phase 6), the limits are the specification's ([part 4](../spec/04-plan.md)): 64 groups of 32 words each, 32 filters and so on. A plan over one of them, or with a number outside its range there, is `invalid`, not `too_expensive`: that word is for a well-formed plan that costs too much *here*. So a local question of more than 64 words cannot be sent ([VQ-116](../open-questions.md)).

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

**The logarithm.** `idf = ln(1 + (N − df + 0.5) / (df + 0.5))`. The argument is computed in `f32`, as today. The logarithm itself is a **function of our own** in `plan_math.zig`, about 40 lines: take the number apart into exponent and fraction by its bits, then a fixed series of additions, multiplications and divisions in `f64`,
in a written order, rounded once to `f32`. The specification asks only that the logarithm be rounded once, and lets two askers differ in the last bit (SPEC-SCORE-14); a plan names its weights, so nothing depends on it. **This engine keeps the stricter promise for itself** ([VQ-114](../open-questions.md)): two of its planners with the same counts make the same weights on any machine, and no scoring depends on the platform's `logf`, whose last bits [differed between two builds](../zig-feasibility.md#4-the-same-score-on-every-machine).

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
4. In the plan's group order: the group's best part (compare, keep the larger); add it to the sum, which starts at 0.
5. Visible? Filter passed? As `hybrid.inScope` now, **before** it can take a place.
6. Offer to the bounded top (`hybrid.BoundedTop`, moved to the [merge core](several-indexes.md)).

**The title part** *(assumes VD-22 as recommended, option A)*, per file:

```
sum      = title parts of the groups found in the title, in group order, from 0
coverage = f32(groups found) / f32(asked)
title    = title_weight × (sum × coverage)
```

It is added to the file's best visible passage, or stands alone on the file's first passage, exactly as `Titled` does. It needs one thing of the store: **all passages of a file are in one index.** That holds today and is a rule from now on ([VD-13](../decisions.md): split by document).

**If VD-22 is decided as option B** (a new rule without coverage): `asked` and the multiplication by coverage go, about 30 lines fewer. The cost is not code: the title weight must be chosen again on the title questions and confirmed on held-out ones, and the order of results changes for good.

### The order of results

One comparison function, used by the leaf, the join and every merger:

`the entries of the plan's order, one after another → score, unless an entry was it → key, bytes → document hash → passage's number`

This is SPEC-MERGE-02. A shop's "step, then its own figure" is two entries of `order`. **The partition is not in it:** it chooses only which of two equal copies is kept. The key is the file's path, with its root before it where an index has more than one root. The hash decides only when two parts hold different states of one key. Within one index a key stands once, so it is never read there. `(key, position)` is what `document_index` means in a folder index now, so **no tie moves** there. In an index made by `import-json` the records may lie in any order; there an exact tie may change once.

### Concurrency

A plan is read-only. Many threads may run one plan over many indexes. The kernel holds no state but its own cursors.

## What changes once, for one phone

| Change | Who sees it | Size |
| --- | --- | --- |
| Grouped words added in their place, not at the end (`content`) | Questions of three words or more, with a group that is not last | Last bit or two of `f32`; order only between almost equal scores |
| Title words added in question order, not byte order | Files whose title holds three or more of the words | The same |
| Our own logarithm | Any score | The last bit, where the platform's `logf` was not the nearest value. How many: unknown, step A2 counts them |
| Body statistics under `both` with a path prefix follow the rule of `content` | `both` with a prefix only | **A real change of scores and maybe of order.** It needs a decision: [VD-50](../decisions.md) |
| Ties in `import-json` indexes | Exact ties only | Rare |

They are taken **together, in one release,** so that scores move once.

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

1. **The kernel alone** (step A1): today's loops call the prepared kernel. **All bytes of all answers equal** on the J2, 181-question and 58-case sets. *Stop:* one differing byte, or under 5 % gain on words in over 10 % of files *and* any other class slower beyond the timing rule. Then A1 is dropped and the kernel comes with A2.
2. **The plan** (step A2): old and new side by side on the same sets and on all 480 WANDS questions. For each question: equal list, equal order. Every pair that changed places must have had old scores within 4 units in the last place of each other, except the class "`both` with a prefix", listed apart. *Stop:* any other change of order.
3. **Quality gate**: `scripts/j2_gate.py`, 290 questions, passes; the two project sets lose no complete answer.
4. **Bits**: a digest of all scores of a fixed set (weights, parts, sums, as hexadecimal), equal on macOS arm64, Linux x86-64 (the repository's checks), an iPhone and an Android phone, and in debug, `ReleaseFast` and `ReleaseSmall`. *Stop:* a difference that the written order of operations does not explain.
5. **Same as the reference**: the Python reference makes the same plan (weights compared as bits) and the same scores.

## What it needs from the maintainer

VD-03, VD-22 (as assumed), and [VD-50](../decisions.md): statistics under a path prefix.

## Alternatives refused

- **Two orders in the plan, to keep every old bit.** Three words of history would then live in the format of every message for ever. The one-time change is below what anyone can see.
- **Weights as whole numbers.** Equal bits without thought, but coarser, and a second scoring rule beside today's. The four operations are enough.
- **Scores worked out ahead and stored in the index** (impacts). Faster, and wrong the moment the average length or the counts change. It also ties the store to one rule.
- **The planner inside the leaf, with a switch.** That is today's shape. It cannot give one ruler.
- **`f64` for the sum.** Twice the memory for scores, another set of bits, and no question where `f32` was shown to be too coarse.

## Weakest point, by its author

The claim that order changes only between almost equal scores rests on reading, not on a run. And the design keeps `f32` and today's odd title rule to protect today's order; a cleaner rule exists for whoever would pay a new round of judging.
