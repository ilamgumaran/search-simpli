# HYP-1, a second reading of the proof

**Status: Proposed research.** Written 31 December 2026 for [S8-T68](../../tasks/S8-T68.md). It reads the sketch in [HYP-1](hyp-1-bounds-for-any-plan.md) a second time and looks for a counter-example. The registered trial was not run and not judged. The registration is not changed. Nothing here is adopted.

**The reader is a model of the same family as the first author** (`claude-opus-5-6`, both times). The [track's own page](README.md#weakest-point) asks for a person or another family. This reading does not fill that place.

**Marks:** *(code)* read in the source. *(measured)* counted by a program of this task on invented numbers; never a run of the engine. *(arithmetic)* worked out by hand or by a few lines. *(reasoning)* argued, not run. `u` is 2^-24.

## In short

1. **For one word, the sketch holds.** The corner of a block, raised by `1 + 2^-20`, is never below the part of a posting of that block. No step has a gap. Three conditions are used and not said.
2. **No counter-example was found** in about 1,024 million corners *(measured)*. The worst fall was **7.849 u**. The proof allows 8.01 u, and 14.9 u are left after the margin. So the 8 is nearly reached: a margin of `1 + 2^-21` would not be covered by this proof.
3. **For a whole search, the margin alone is not enough.** The page's rules are needed too, and three rules are missing from its table: an order that begins with a value, a value that follows the score, and one result held in two partitions.
4. **The margin must stand on each word.** Put once on the finished sum, `1 + 2^-20` fails: a case with 11 groups is written out below. `1 + 2^-16` once on the finished sum is enough for 64 groups *(arithmetic)*.
5. **Nothing in today's engine is touched.** It skips by no bound *(code, searched)*.

## The claim, written out

**Numbers.** All are binary32. `fl` is one rounding to nearest, ties to even. A plan gives `W` (2^-20 to 2^20), `k1` (0, or 2^-20 to 16), `b` (0, or 2^-20 to 1) and `A` (2^-10 to 2^32), by [part 4](../spec/04-plan.md) of the specification. A posting has a count `N` from 1 and a length `L` from 0, whole numbers to 2^32 − 1.

**The part,** by SPEC-SCORE-06, each step rounded:

```text
n = fl(N)      l = fl(L)       s = fl(k1 + 1)
norm = fl(fl(1 − b) + fl(fl(b × l) ÷ A))                    y = fl(k1 × norm)
c(N, L) = fl( fl(W × fl(n × s)) ÷ fl(n + y) )
```

**Claim 1, one word.** Let a block have postings (N, L), with N* the largest count and L* the smallest length. Then for every plan in the ranges, and every posting of the block:

`c(N, L) ≤ fl( c(N*, L*) × (1 + 2^-20) )`

**Claim 2, one search.** A search that leaves out what such bounds rule out gives the list of a search that reads everything, bit for bit.

The sketch argues claim 1. Claim 2 rests on the table "The rest of a plan", which calls itself "arguments, not yet a tested whole".

**Where the page can be read in two ways**

| Words of the page | Reading one | Reading two | What follows |
| --- | --- | --- | --- |
| "every plan the specification allows" | Every `W`, `k1`, `b`, `A` | Also every order, cap, title and cursor | The proof covers the first. The second needs the rules below |
| "raise by `1 + 2^-20` a word", "one fixed margin" | On each word's bound, before adding | Once, on the sum | The first holds. The second fails |
| "In passage order, skip when the bound is at most the k-th score" | Passages are *visited* in that order | The *result* breaks ties in that order | Both are needed. With a value after the score the second is untrue |
| "largest count" | Of a posting that exists | Of the block, joined with a length from another posting | The second. The corner often has a count above its length, which no passage has |
| The margin "no larger than the plan's own `1 + 2^-16`" | A limit for the margin sought | A second margin that may be used instead | [VQ-341](../open-questions.md) keeps the two apart; the registered question does not |

## The steps

| # | Step of the sketch | Verdict | Reason, or the condition not stated |
| --- | --- | --- | --- |
| 1 | In real numbers the part never falls with N and never rises with L | **Holds** | Needs `y ≥ 0`, so `b ≤ 1`, `k1 ≥ 0`, `A > 0`. All in the ranges |
| 2 | The smallest length needs no margin | **Holds, condition not stated** | Each step keeps order because the other number in it is not negative: `b`, `A`, `k1`, and above all `W ≥ 0`. It holds even where numbers are very small. A weight below zero would turn it round; the page says that elsewhere |
| 3 | For one L, `y` and `s` are the same number for all N | **Holds** | The same operations on the same inputs. They are the *rounded* `y` and `s`; the "exact value" of step 4 is built from these |
| 4 | Four roundings depend on N; the part lies within `(1 ± u)³ ÷ (1 ∓ u)` of the exact value | **Holds, condition not stated** | Each rounding must be relative, so no step may be subnormal or overflow. The page checks the part only. Every step has to be checked: over the corners of the ranges the least step that is not 0 is 2^-61.9 and the largest 2^56.1 *(arithmetic)*, inside binary32's 2^-126 to 2^128 |
| 5 | The exact value rises with N | **Holds** | For the rounded counts. Rounding a count keeps order, so N* rounds to the largest. This answers the page's question 2 |
| 6 | `((1 + u) ÷ (1 − u))⁴ < 1 + 8.01 u` | **Holds** | It is `1 + 8u + 32u² + …`. *(arithmetic)* A slightly sharper form is `(1 + 2u)⁴`, since a rounding errs by at most `u ÷ (1 + u)` |
| 7 | Joined: from (N, L) to (N, L*) to (N*, L*) | **Holds** | Step 2, then steps 4 to 6 at L*. The pair (N, L*) need not exist as a posting; the formula is defined for it |
| 8 | `1 + 2^-20` is `1 + 16u`; after one rounding at least `1 + 14.9u` is left | **Holds, condition not stated** | The product must be rounded to **nearest** or upward, once. `(1 + 16u)(1 − u) > 1 + 14.9u` *(arithmetic)* |

**Verdict on the sketch: it holds, with the three conditions of steps 2, 4 and 8.** All three are true of the specification. They would stop being true with a weight below zero, a wider range of a number, or a processor told to round otherwise.

**The page's four points for a second reader**

| Point | Answer |
| --- | --- |
| 1. Too small or too large | Right. The page's "about 2^-66 and 2^25" is safe; I get 2^-61.9 and 2^24.1 for the part *(arithmetic)*. The steps before the part need the same check, and pass |
| 2. Counts above 2^24 | Right, by step 5 |
| 3. The engine's order of operations | The three places that compute a part (`bm25Contribution` and `Bm25Shared.contribution` in `scoring.zig`, `Bm25Term.contribution` in `title_field.zig`) have the order of SPEC-SCORE-06, in `f32` *(code)*. No source asks for a loosened or fused mode *(code, searched)*. The libraries are built for aarch64 and x86_64 only. **I did not look at machine code.** Two differences are named below |
| 4. A set of pairs (frontier) | Holds with the same margin *(arithmetic)*. A pair left out has a pair kept with a count no smaller and a length no larger. That is claim 1 with a block of two. It does not hold for pairs merged or stored coarser, unless counts are rounded up and lengths down |

**Two differences in the engine, both harmless to the proof**

- The engine works its weight out itself, and it can lie below the plan's 2^-20: a word in every one of a few million passages has a rarity near 2^-23, or exactly 0. Neither makes a step subnormal *(arithmetic)*.
- For a group of like words the engine multiplies the finished part by the member's weight: a fifth rounding that depends on N. If the raised bound is multiplied, order is kept and nothing is needed. If the multiplied corner is raised, 10.01 u are needed and 14.9 are there *(arithmetic)*.

## The rest of a plan

| Feature | Verdict | The condition the page does not state |
| --- | --- | --- |
| Best of a group | Holds | None |
| Sum in the plan's order | Holds | The bounds are raised **before** adding. A group the passage lacks adds a bound of 0 or more, which never lowers a rounded sum |
| Sum in another order | The page asks for a margin | `1 + 2^-20` a word covers it to **4 groups** and no further by this arithmetic: n groups need `(1 + 2u)^(n + 3)`, and at 5 that is 16 u. At 19 groups it fails in the case below. This matters for MaxScore, which adds in another order |
| Title | Holds with the page's condition | A smaller case than the page's stands below: counts 1 and 2 |
| Cap | Holds as stated | The k-th is that of the plan's `k`, not of `at_asker`'s smaller `show` *(reasoning)* |
| Equal scores | **Can be read wrongly** | "At most" is right only if nothing stands between the score and the passage's place in the order. With `order` = score, then a value, only "strictly below" is right. Passage order must be the order of key, hash, side and number |
| **An order that begins with a value** | **Missing** | A bound on the score says nothing there. Skip only where the value is worse, or is equal and the bound is too low. `beat` has this rule already (SPEC-MERGE-13); the page has not |
| **One result in two partitions** | **Missing** | The score to beat is counted after doubles are removed (SPEC-MERGE-03). With k = 2, one passage of score 9 held twice and another of 5, the "second best" is 9 and the 5 is lost *(this one case run; no search over partitions was)* |
| Next page | Holds as stated | None |
| Facets, totals | As the page says: no skipping | None |

## The search

Programs of this task, in Python, one process each. They share nothing with [bound_margin.py](../../../scripts/research/bound_margin.py) or the reference model. Each operation is done in binary64 and rounded once to binary32, which gives the right binary32 result for `+ − × ÷`. 60,000 random parts of the whole range were compared with a second way in whole numbers alone (seed 101): none differed.

A **corner** below is one computed corner, compared with the largest part of any posting it stands for. "Plain" is the corner without a margin: it must fail, or the search proves nothing.

| Program, one word | What it covers | Corners | Plain corner too low | Raised corner too low | Worst fall |
| --- | --- | ---: | ---: | ---: | ---: |
| **Every weight** | All 2^23 significands of `W`, counts 1 to 16 with every pair, six settings of `k1` and `norm` (0; 2^-20 and 1; 2^-12 and 1; 1.2 and 0.25; 1.2 and 1; 16 and 2^-10) | 805,306,368 | 43,126,009 | **0** | 3.25 u |
| **Every small block** | 10,000 plans (10 `k1`, 5 `b`, 5 averages, 40 weights, seed 202); counts and lengths 1 to 12; every block that can be made of them | 1,440,000 | 48,099 | **0** | 4.00 u |
| **Random, whole range** | Seed 303 | 5,000,000 | 477,157 | **0** | 4.30 u |
| Random, defaults, any corner | `k1` 1.2, `b` 0.75, averages 20 to 600, corner counts 700 to 60,000, half with a length to 40 | 5,000,000 | 259,147 | **0** | 4.30 u |
| Random, defaults, near passages that can exist | The posting's length is not below its count; the corner is up to 8 counts and 2 of length away | 5,000,000 | 5,767 | **0** | 3.12 u |
| **Aimed,** counts from 2^24 up | 1,000 plans, 100,000 neighbouring counts each (seed 505): steps just above a power of two, `N + y` on a tie | 100,000,000 | not counted | **0** | **7.849 u** |
| Aimed, counts from 2^22 | The same, `y` tiny | 100,000,000 | not counted | **0** | 5.856 u |
| Aimed, counts from 2^15 | The same, 2,048 counts each | 2,048,000 | not counted | **0** | 3.980 u |

*(All measured. The length alone never broke the order: 0 breaks in the small blocks and in the three random rows.)*

**The worst case in full.** `W = 0x1.04dcfap+2`, `k1 = 0x1.001918p+0`, `b = 1`, `A = 0x1.6e23ep+4`, L = 183. The count 134,427,392 gives `0x1.04e9c6p+3`. The count 134,593,296 gives `0x1.04e9bep+3`. The larger count has the smaller part, by 7.849 u. Raised, the bound holds.

**What that says**

- The earlier largest falls were 3.97 and 5.996 u. Random draws do not come near the edge: 5 million gave 4.30. Aimed ones came to 98 % of the proof's limit.
- With small counts I saw no fall above 4.00 u. That is a finding of the search and not a proof.
- With the defaults a fall needs a corner count of 794 or more *(arithmetic: the exact value rises by more than 8 u at each count before that)*. This confirms the tester's figure on the page.
- **With the defaults the plain corner is not so rarely wrong as an abstract corner.** With close counts and a short length it failed in 5 of 100 draws. Such a corner is ordinary: count and length come from different postings. For it to rule out a real posting, though, the posting must lie next to it, and then it was 1 in 870. The program of the registration draws no corner whose length is below its count in its default rows, so it does not see the first kind.

**Whole searches.** A second search was written that reads everything, and one that skips by raised corners under the page's rules and the added ones. Both lists were compared, scores by their bits.

| Set | Shapes | Searches | Passages skipped | Wrong lists |
| --- | --- | ---: | ---: | ---: |
| **One word, all listed** | 1 to 3 passages in every division into files; counts 0 to 3, lengths 3 and 4; 3 settings; title none, first or all; k 1 and 2; cap none, by file, by value; 4 orders; blocks of 1 and 3; first and next page | 1,194,552 | 119,789 | **0** |
| **Two words, all listed** | 1 and 2 passages; counts 0, 2, 3; one group, two groups, one of them `must`; the rest as above without the cap by value | 337,200 | 17,136 | **0** |
| **Random, larger** | Seed 809. 1 to 12 files of 1 to 5 passages; 1 to 6 groups of 1 to 3 words; blocks of 1 to 128; k to 10; many near-equal parts | 171,674 | 448,929 | **0** |

The four orders are: score; step, then value; score, then value; value, then score.

**The same searches with one rule broken on purpose** *(measured)*. A row that never fails would show that the set cannot see the fault.

| Rule broken | Wrong, one word | Wrong, two words | Wrong, random |
| --- | ---: | ---: | ---: |
| The plain corner | 2,352 of 596,304 | 24 of 337,200 | 458 of 171,674 |
| The score to beat may come from the same file | 5,856 of 399,744 | 0 of 172,080 | 132 of 85,888 |
| The k-th before the cap | 0 of 387,720 | 0 of 160,056 | 3,691 of 112,995 |
| Passages already shown raise the score to beat | 33,597 of 280,080 | 17,136 of 145,392 | 6,651 of 36,598 |
| "At most" with a value after the score | 8,075 of 149,076 | 0 of 84,300 | 57 of 28,565 |
| Skipping by score though a value comes first | 22,876 of 149,076 | 5,712 of 84,300 | 3,024 of 28,777 |

**The listed sets cannot see a fault of the cap.** Only the random set did.

**To do it again.** Every number is rounded to binary32 before use; "log-uniform" is a power of two with an evenly drawn exponent.

- *Random, whole range:* `W`, `k1`, `b` and `A` log-uniform over the plan's ranges, `k1` and `b` each 0 in one draw of ten. The corner's count and length are log-uniform to 2^32. The posting's count is less by up to 2^16, mostly by little. Its length is equal in 7 of 10 draws and else larger by up to 2^20.
- *Every small block:* ten `k1` (0, 2^-20, 2.03e-6, 2^-12, 2^-6, 0.5, 1.2, 2, 7.3, 16), five `b` (0, 2^-20, 0.3, 0.75, 1), five averages (2^-10, 1, 5.5, 200, 2^32), forty weights (2^-20, 1, the numbers next to 1 and 2, 3.7078, 2^20, and 34 drawn from 0.1 to 12).
- *Aimed:* `b` = 1; `W` from 0.5 to 6 % above a power of two; `k1` so that `k1 + 1` lies just above 1 or 2; counts just above 2^(24+m), m from 0 to 6, every second binary32 number; `A` chosen so that `y` is exactly 2^m, half the distance between neighbours. Then `N + y` is a tie each time and falls now up, now down. For smaller counts `y` cannot do that, and two of the eight u are lost.
- *Small trial runs before these* (seeds 404 and 606 among them) had the same outcome and are not counted.

## Counter-examples to the readings, smallest first

None of these is a counter-example to claim 1.

| # | What it refutes | The case |
| --- | --- | --- |
| 1 | The plain corner, in a whole search | One word, W = 3.707780361175537, `k1` = 0, k = 1. File one: a passage with count 3, score `0x1.da988ap+1`. File two: count 1, score `0x1.da988cp+1`. One block. The plain corner equals the first score, so the better second is skipped |
| 2 | The score to beat from the same file | One word, W = 2.6296582221984863, `k1` = `0x1.10eb98p-19`, `b` = `0x1.aeacc2p-1`, average 200, k = 1. One file, title count 1, title length 2, title average 2, title weight 64. Two passages of length 3, counts 1 and 2. The second is better. With the title added both make 170.92779541015625, so it is skipped and the first is shown |
| 3 | "At most" with `order` = score, then a value rising | One word as in 1, title weight 64. Two files alike, each one passage with count 1 and a title count of 1: both score 241.00572204589844. Values 0 and −1. The second must win and is skipped. Without a title the raised bound lies above the equal score, and hides the fault |
| 4 | Skipping by score with `order` = a value rising, then score | k = 1. File one: value 0, score 237.29794. File two: value −1, score 3.70778. The second must win and is skipped |
| 5 | `1 + 2^-20` **once, on the finished sum** | 11 groups of one word each, `k1` = `0x1.893116p-20`, `b` = 0. The first weight is `0x1.ffffdp+3`, the ten others `0x1.7fffep-19`. A passage with every count 7 scores `0x1.000024p+4`. The corner has every count 8: plain sum `0x1.000012p+4`, raised once `0x1.000022p+4`, **below the score**. Raised word by word: `0x1.000034p+4`, above it |
| 6 | `1 + 2^-20` a word, with the bounds **added in the opposite order** | As 5, with 19 groups. The score is `0x1.000044p+4`. The raised bounds added from the last to the first give `0x1.000042p+4`, **below it**. In the plan's order: `0x1.000054p+4` |

Cases 5 and 6, case 1's parts and the worst case (an earlier one of 7.834 u) were computed again in whole numbers alone, with the same bits. Case 5 is the smallest of the one construction tried, not the smallest there is.

**The factor `1 + 2^-16`, once, on the finished sum.** The parts need 8 u, up to 63 additions on both sides 126 u, the title's addition 2 u, the raising 1 u: 137 of 256 *(arithmetic)*. It holds for any order of adding. In cases 5 and 6 it holds by a wide way *(measured)*. So option (b) of VQ-341 is safe for a **sum of all groups**, and (a) for one word and for sums in the plan's order. A method that adds in another order needs both, or (b).

## What the registration would need, as a proposal

None of this is done here. Whether the page is changed, or a new registration made, is not mine to say.

1. **Say the conditions:** weights not below zero, no step subnormal or overflowing (all steps, not the part alone), rounding to nearest.
2. **Say where the margin stands:** on each word's bound, before adding.
3. **Add three rows** to "The rest of a plan": an order that begins with a value; a value after the score; doubles removed before the k-th is taken.
4. **Name the limit for another order of adding:** 4 groups with `1 + 2^-20` alone; beyond that `1 + 2^-16` on the sum.
5. **Aim some of the 10^8 parts.** Uniform draws reach about half of the proof's limit. Add counts from 2^24 with `N + y` on a tie, and default corners whose count is above their length.
6. **Break each rule on purpose** in the 10^5 whole searches, and count. At least three files or groups are needed before the cap can fail.
7. **Do not lower the margin** to `1 + 2^-21`: 7.849 u was seen and after its rounding only 7 u are sure. I did not show a case where it fails.

## Not checked, and least certain

- **Not run:** the engine; the machine code; the registered trial; the reference model; any time.
- **Doubles** across partitions, `at_asker`, vectors beside words, and a score to beat sent from another instance were reasoned about or left out. Of doubles only the one case above was run.
- **MaxScore itself** was not written. My skipping search tests one passage at a time and adds in the plan's order. A method with lists that bring no candidates has more ways to go wrong.
- **One field only** in my whole searches. A plan may name several, each with its own length and norm.
- **The same hand** wrote the search that reads everything and the one that skips. A rule of the specification misread would be wrong in both, and unseen.
- **Least certain:** that three missing rules are all. They were found by reading the plan's fields one after another, not by a method that cannot miss one.
