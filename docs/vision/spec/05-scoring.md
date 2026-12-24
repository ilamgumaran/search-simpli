# Part 5. Scoring: `bm25-w1`

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

A score is the number that decides which result stands first. Two devices that never met must give the same document the same number, to the last bit, or a list joined from both would be out of order without anyone noticing. So this
part is a recipe and not a description: which numbers go in, which of `+ − × ÷` comes when, and how each result is rounded. How rare a word is has been worked out beforehand by the one who asks, and comes in as a finished **weight**. The place that holds the documents needs no logarithm.

## 1. Numbers

**SPEC-SCORE-01.** The score of a passage MUST be computed from the plan's numbers and the passage's own counts and lengths with addition, subtraction, multiplication and division alone (assumes VD-03 as recommended).
*Why:* these four are defined to the last bit by IEEE 754; logarithms and powers are not, and differ between libraries.
*Test:* V-CON-001, `test_the_model_equals_exact_fractions`.

**SPEC-SCORE-02.** An implementation MUST do the operations in the order this part writes them, and MUST NOT fuse, regroup, prepare or replace any of them, unless the bits of the result are the same for every permitted input.
*Why:* each other order we tried changes the last bit of some scores ([section 5](#5-the-doors-counted)).
*Test:* V-CON-011 to V-CON-028, `test_every_other_order_of_operations_differs_somewhere`.

**SPEC-SCORE-03.** The result of every single operation MUST be the nearest IEEE 754 binary32 number, ties to even.
*Why:* a wider number kept between two steps gives another last bit.
*Test:* V-CON-014 to V-CON-016, `test_the_model_equals_exact_fractions`, which rounds in whole numbers and shares no floating point with the model.

**SPEC-SCORE-04.** A count or a length MUST be a whole number from 0 to 4,294,967,295 and MUST become binary32 in one rounding to nearest, ties to even; what would be larger is stored as that largest number.
*Why:* above 2^24 not every whole number has a binary32 form; and below 2^53 a way through binary64 gives the same bits, so this limit makes both ways right.
*Test:* V-CON-007, V-CON-008, V-NUM-011 to V-NUM-016.

**SPEC-SCORE-05.** An implementation MUST refuse, as `invalid`, a plan with a number outside the ranges of [part 4](04-plan.md).
*Why:* inside them nothing overflows and no step gives a subnormal number, which some processors silently turn into 0.
*Test:* V-CON-009, V-CON-010, V-PLAN-024, V-PLAN-026, V-PLAN-028, `test_no_step_leaves_the_normal_numbers_at_the_corners_of_the_plan`.

## 2. One word in one field

**SPEC-SCORE-06.** The part of a word that stands `N` times in a field of length `L` MUST be computed from its weight `W`, the field's average `A` and `b`, and the plan's `k1`, in these steps:

```text
s = k1 + 1        u = 1 − b         v = b × L         w = v ÷ A        norm   = u + w
x = N × s         top = W × x       y = k1 × norm                      bottom = N + y
part = top ÷ bottom
```

*Why:* this is the order of today's engine (`zig/src/core/scoring.zig`), so the change to weights in the plan need not move its answers for any other reason.
*Test:* V-CON-001 to V-CON-008, V-CON-011 to V-CON-028; each expected value was made with exact fractions, not by the model.

Three things follow. More of the same word helps less and less. A long field counts less than a short one, as far as `b` says. And no part can exceed `W × (k1 + 1)`, which [section 4](#4-steps-bounds-vectors) uses.

## 3. One passage

**SPEC-SCORE-07.** From each group of the plan only the word with the largest part MUST count, never the sum.
*Why:* `boot`, `boots` and a corrected `boost` are one wish of the asker, not three. Today's folding groups do the same.
*Test:* V-SCO-001.

**SPEC-SCORE-08.** The best parts of the groups MUST be added one after another, in the plan's order of groups, starting from 0, whatever order the implementation read the words in.
*Why:* `(a + b) + c` and `a + (b + c)` differ in the last bit about one time in three.
*Test:* V-SCO-001 to V-SCO-009.

**SPEC-SCORE-09.** When the plan has a title part, the title's best parts MUST be added in the same way with the title's own weights, average and `b`, and the title's score is `T × (sum × (covered ÷ asked))`, where `covered` is the number of groups found in the title and `T` and `asked` stand in the plan (assumes VD-22 as recommended, option A).
*Why:* the share `covered ÷ asked` is what puts the file named by the whole question above files that share one word; it cannot be had from weights alone.
*Test:* V-SCO-010 to V-SCO-015; the last three of them change if the weight is multiplied before the share.

**SPEC-SCORE-11.** The hits of a document MUST be its passages that hold a word of the plan and satisfy every `must` group, each passage with its own score; the title's score is added as the last step to the best of them, the earliest if several tie; and if only the title holds a word, the document's first passage that satisfies the plan is the one hit.
*Why:* every hit must point at a place that can be read. Adding the title to all passages would fill a list with one file.
*Test:* V-SCO-012, V-TREE-015, V-TREE-016, V-TREE-051, V-TREE-052.

## 4. Steps, bounds, vectors

**SPEC-SCORE-10.** The coarse step of a score MUST be the largest whole number not above the rounded quotient `score ÷ step`.
*Why:* near an edge the rounded and the exact quotient fall on different sides. One of them has to be the rule; the rounded one is what every machine has at hand.
*Test:* V-STEP-001 to V-STEP-007, V-TREE-007.

**SPEC-SCORE-12.** The bound of a plan MUST be computed as follows, and an implementation that skips work with any bound MUST make sure that no score it leaves out could be above it: for each group take the largest `W × (k1 + 1)` of its words, add these up in order; do the same for the title words and multiply by `T`; add both; multiply by `1 + 2^-16`.
*Why:* the parts are rounded, so a sum of rounded parts may stand a hair above the sum of their limits; a bound a hair too low loses a right result.
*Test:* V-BND-001 to V-BND-003, `test_no_score_is_above_its_bound`.

The margin is by arithmetic: at most some 150 roundings lie between a bound and a score, each at most 2^-24 of the value; 150 × 2^-24 is less than 2^-16 = 256 × 2^-24.

**SPEC-SCORE-13.** In the form `whole` the score in a list of vectors MUST be the exact sum of the products of whole numbers from −127 to 127, for vectors of the model and length the plan names.
*Why:* whole numbers have no rounding, so every kernel gives one answer. −128 is left out because it breaks common fast paths.
*Test:* V-COVER-013, V-PLAN-030, V-PLAN-060, V-TREE-027.

**SPEC-SCORE-16.** In the form `binary32` each number MUST be 0 or of a size from 2^-40 to 2^10, and the score MUST be computed in these steps, each product and each sum rounded by rule 03, where `n` is the length and `m` the largest multiple of 8 not above it:

```text
s0 … s7 = 0          for i = 0 … m − 1:  s(i mod 8) = s(i mod 8) + a(i) × b(i)
total = ((s0 + s4) + (s2 + s6)) + ((s1 + s5) + (s3 + s7))
                     for i = m … n − 1:  total = total + a(i) × b(i)
```

*Why:* a sum of rounded numbers depends on its order, so one order is the rule. This one lets a processor work on eight numbers at once. Below 2^-40 a product could become so small that some processors turn it into 0.
*Test:* V-MSG-056, V-PLAN-059, V-PLAN-061, V-TREE-041, `test_vectors_in_binary_form_equal_exact_fractions`.

**Two forms, each exact by its own rule.** A collection declares one (SPEC-DATA-16), and lists of the two are never joined. Whole numbers take a quarter of the room and need no care about order; what they lose in quality is not measured here. Which of the two *this project's* engine stores is the maintainer's decision ([VD-58](../decisions.md)).

How a model's output becomes these numbers, whether it is brought to length 1, and that a number closer to 0 than 2^-40 is written as 0, is part of the **model's identity**. Two instances whose vectors were made otherwise have two models. Today's engine works out a cosine, with a root and a division, for each comparison; under this text vectors are brought to length 1 once, by whoever makes them.

**SPEC-SCORE-14.** A planner SHOULD weigh a word by `ln(1 + (n − d + 0.5) ÷ (d + 0.5))`, with `n` passages and `d` of them holding the word, rounded once to binary32; give every member of a group the `d` of its most frequent member; and halve the weight of a guessed spelling that is two letters off.
*Why:* this is today's ranking, and it was measured. It is not a MUST, because two planners may weigh differently and still each get one exact answer.
*Test:* `test_a_plan_of_weights_with_the_title_part_keeps_todays_order`.

**SPEC-SCORE-15.** Two scores MUST be called equal only when their 32 bits are equal, and a comparison of implementations MUST NOT allow a tolerance.
*Why:* a tolerance hides exactly the fault this part exists to prevent.
*Test:* V-SCO-005, V-SCO-007, V-SCO-009; every vector of the kinds `contribution`, `score`, `step` and `bound` compares eight hexadecimal digits.

## 5. The doors, counted

[`reference/doors.py`](reference/doors.py) draws 100,000 invented inputs from a fixed seed and computes each twice: as written above, and as a programmer in good faith might. How many differ in the last bits:

| Done otherwise | Differ, of 100,000 | Closed by |
| --- | ---: | --- |
| Everything in binary64, rounded at the end | 40,909 | 03 |
| Three to six words added in the opposite order | 35,219 | 08 |
| The weight multiplied last, as `src/search_platform/core.py` does today | 33,930 | 06 |
| Words summed in binary64, rounded at the end | 26,843 | 03 |
| Title: `(sum × covered) ÷ asked` | 19,908 | 09 |
| Title: weight multiplied before the share | 19,514 | 09 |
| A fused multiply-add in `bottom` | 16,187 | 02 |
| `W × (k1 + 1)` prepared once per word | 8,149 | 02 |
| `b ÷ A` prepared once per field | 6,745 | 02 |
| Multiplied by `1 ÷ A` | 6,723 | 02 |
| Coarse step from the exact quotient, ordinary scores | 0 | 10 |
| The same, 796 scores that lie on an edge | 342 of 796 | 10 |
| Counts up to 2^64 through binary64 first | 0 found | 04 |

The shares depend on the inputs drawn and say nothing about real text. That a door exists does not. The last row is a warning about the method: a double rounding of a large count is possible by reasoning, and 100,000 random draws did not meet one. The limit of rule 04 closes that door by arithmetic, not by the run.

**Two more languages, once.** The 28 vectors of kind `contribution` and 20,000 more inputs from `doors.py` were also computed by hand-written programs outside this repository: in Zig 0.16.0 with the expression of today's `scoring.zig`, the weight given (built as `Debug` and as `ReleaseFast`), and in JavaScript with the steps of rule 06. **None of the 20,028 differed**, in either. That covers one
part of a score, not sums or titles, on one arm64 Mac. Another kind of processor gives the same bits by the promise of IEEE 754; here it was not run.

## If VD-22 is decided otherwise

Option B makes the title one more field of `words`. Then rule 09 and `title_part` go, rule 11 loses its title clauses, a leaf gives the title's hit to the passage in some other stated way, and V-SCO-010 to V-SCO-015, V-TREE-015, V-TREE-016 are withdrawn. The outline's record says the control row `c02` of the judged set then loses its first place.

**If VD-03 is decided otherwise** (rarity worked out at each leaf), this part falls as a whole: scores of two leaves could not be compared.

## What changed from the outline

- "From left to right" is replaced by named steps; the outline's formula could be read in two ways.
- Vectors in `binary32` are a second named form since suite 0.2; the outline had whole numbers only.
- `score_step` is defined on the rounded quotient. The outline did not say which.
- Ranges for all numbers are new, and so is the safety margin of the bound; the outline only said "rounded up".

**Weakest point, by its author.** The constants of the ranges are chosen, not measured: wide enough for any plan I could think of and narrow enough for the corner test. And everything ran on one kind of processor.
