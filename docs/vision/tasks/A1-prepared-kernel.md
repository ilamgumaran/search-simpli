# A1. The scoring kernel, prepared once a word

- **Step:** A1 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** yes
- **Depends on:** nothing
- **Tools first:** T-01 (its first part), T-02
- **Needs from the maintainer:** nothing
- **Size:** S: about 150 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** the package number and the natives. No contract, format, option or exported name, and no answer
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

To score a passage the engine asks how rare a word is, and works out a logarithm for that. The rarity of a word does not change within one question, yet the logarithm is computed again for every passage that holds the word. For a word in more than a tenth of 100,000 files a question takes 770 µs at the median through `serve` ([measured baseline](../../measured-baseline.md), section 7.3, S7-T3, on a loaded Mac). How much of that the logarithm takes is not known; the design's guess is 10 to 30 %. If the gain is there, common words get faster and no answer changes; and the small function made here is the one all later scoring stands on.

## What

**Part 1. Measure, then stop.** In a scratch copy, prepare the word's rarity once and time the classes of question of the baseline at 100,000 files (D-TIMING). Report the gain for each class with controls, and a table of who calls the formula. Today these do:

| Caller | Function |
| --- | --- |
| Content search | `SparseScorer.contribution` in `core/postings.zig`, reached from `next`, `groupedAt`, `scoreOf` |
| `both` and `filename` | `scoreQuery` (twice) and `scoreBodyGroup` in `core/filename_field.zig` |
| `find` | `CorpusStatistics.contribution` in `core/scoring.zig`, called by `core/find.zig` |
| Title part | `Bm25Term` in `core/title_field.zig`, **already prepared** |
| Dense paths and tests | `scoreQuery` in `core/postings.zig` and `core/lexical_build.zig`; one loop in `core/hybrid.zig` |

**Part 2, after the rulings.** *New* file `core/kernel_bm25.zig`: `Bm25Term` moves there from `title_field.zig` and becomes the only place of the formula for prepared words. The first three callers above use it. `bm25Contribution` stays as the plain statement of the rule, for the dense paths and as the kernel's opponent in the tests. It follows [the kernel](../design/plan-and-scoring.md#the-kernel) and SPEC-SCORE-01 to SPEC-SCORE-06: every operation in `f32`, as bracketed, no fused multiply-add, the logarithm still the platform's `@log` (our own comes with A2).

Three traps, seen in the source:

- `SparseScorer` gets its `collection` and `document_frequencies` as fields **after** `init` (in `Engine.queryTraced`). A term prepared inside `init` would carry the wrong counts whenever something is hidden. Prepare after they are set, and make it impossible to forget.
- `bm25Contribution` gives 0 when `document_count` is 0. `Bm25Term.contribution` does not test that. The corner must give the same bits.
- `CorpusStatistics.contribution` asks its provider for the document frequency at every posting, so for `find` the saving is the provider's call as well, and the provider's answer must not change within the question.

**Part 3.** The runner of T-01 claims the kinds `contribution` and `number`, and `cut` against a scratch file of 20,000 random texts that the reference has cut (VT-CUT-02). This part is merged whatever becomes of part 2.

## Not in this task

The plan, the planner, our own logarithm (A2). A change in the order of any sum. Wide registers (F2). The dense paths.

## Acceptance

1. VT-KERN-01: all 44 vectors of the kinds `contribution` and `number`, bits equal, in Debug, `ReleaseFast` and `ReleaseSmall` on macOS arm64, and on Linux x86-64 in the repository's checks.
2. VT-KERN-02: 10 million draws against `bm25Contribution` and 100,000 against exact fractions: bits equal in every one, seeds in the test, corners forced in one draw of ten (count 0, average 0, `b` 0 and 1, `k1` 0, frequency equal to the count).
3. VT-KERN-03: every answer and every score equal byte for byte before and after, D-J2, D-TEXT, D-LOCAL, each question in `content`, `both` and `filename`, and through `find`. Shown by T-02.
4. VT-TIME-01: the median of words in more than 10 % of the files, D-TIMING at 100,000, at least 5 % lower by the five-run rule. No other cell fails.
5. VT-CUT-02: the vectors of [part 13](../spec/13-passages.md) and 20,000 random texts through the reference, the engine and the tester's own cutter. A difference is reported and does not hold up the kernel.
6. The memory of a question does not rise by more than 16 bytes a word (arithmetic from the struct, checked by a test on its size).

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-KERN-01 | vectors | D-VEC, 44 vectors |
| VT-KERN-02 | property | made draws |
| VT-KERN-03 | differential | D-J2, D-TEXT, D-LOCAL |
| VT-CUT-02 | vectors | the kind `cut` of D-VEC; 20,000 random texts, new seed. The builder's half is the runner; **the third cutter is the tester's** |
| VT-TIME-01 | time | D-TIMING, 100,000 files, a quiet Mac |

**Tools needed first:** TB-01, first part ([T-01](T-01-vector-runner.md)); TB-02 ([T-02](T-02-answer-comparer.md)).

## Stop and ask

- One bit of one score differs. Do not mend it by a tolerance.
- The common class gains less than 5 %, or any other class loses by the rule. Then the step ends here without a merge of part 2, **and counts as done** for every step that waits for A1: the kernel comes with A2, and the Report says what the logarithm really costs (VQ-200).
- `S6-T48` is about to merge: it changes `postings.zig`, `filename_field.zig` and `find.zig` in the same places. Ask for the order; the loser of the race pays with a rebase.

## For the tester

- **The third cutter** of VT-CUT-02: write it from part 13 before you look at `chunker.zig` or `core.py`, and write down every place where you had to guess (VQ-106).
- **Your own seeds** for VT-KERN-02, and three planted faults, each of which must fail it: the multiplication by `k1 + 1` regrouped, a fused multiply-add, the length's part worked out in `f64` and rounded late.
- **Hidden documents.** An index where some files need two labels, asked by someone with one: the prepared rarity must be that of the visible collection. A build that prepares inside `init` is the planted fault here.
- **One question, many words:** the same word typed twice, forty words, words of a group (`groupedAt`), a word absent from the body and present in a title. And two questions on one handle after each other with different labels: nothing prepared may stay from the first.
- **Corpora:** one file; an empty index; Tamil; words of 60 letters and more; a term in every file; a term in one.
- **Time:** five runs with controls, of all classes and not only the one that gains. The rare word (8.8 µs through `serve` today) is where a costly preparation would show. The first question of a new handle by itself.
- **What the documents will claim:** the gain as measured, with its class named; not "search is faster".

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** the gain is smaller than 5 %, since loading the lists and not the logarithm may be the cost. That is a result, not a failure.
- Can cause F-02 (one document, two scores) if one caller keeps the old formula. Helps against F-85.

## Least sure of

The 5 %. Nobody has taken the 770 µs apart, and they were measured on a loaded machine in an older package.
