# D6. The shop's own order, synonyms, placed results

- **Step:** D6 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for D3, and an answer to VQ-206 for its first part
- **Depends on:** D3
- **Needs from the maintainer:** nothing yet. What a place is worth is for a shop to say
- **Size:** M: about 500 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** fields of the request, new reasons in the answer, contracts, the package number. Each is the maintainer's
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Before this task can start

| Question | What answers it |
| --- | --- |
| [VQ-206](../open-questions.md): the step is a share of the largest possible score, first value 1/20. Is one share right for short and long questions? | A run in Python over D-WANDS and an invented shop's figure: for each question, how many results share the first step, at four shares, by the question's length. It needs D2's order and no Zig of this task |
| What is a place worth to a shop: how much fitness may it give away for margin? | **A shop.** Nobody here can answer it. Until one does, VT-QUAL-11 reports and judges nothing, and no share can be called good |
| Who writes the synonyms, and in which languages? | The first host |

Synonyms and placed results wait for neither of these. The orchestrator may cut them off as a task of their own.

## Why

Among products that fit equally well, a shop wants its own order: margin, stock, season. It wants "sneaker" to find "trainer", and one product pinned for a week. All three can ruin a search if done by a mixed formula that nobody can explain; so here each one is a plain step with a reason shown beside the result.

## What

By [sorting beside relevance](../design/commerce.md#sorting-beside-relevance) and [words](../design/commerce.md#words); SPEC-SCORE-10.

1. **The share, measured, then stop** (first row above).
2. `score_step` made by `planner.zig` from the share; the plan carries only the number, and a leaf never sees the share. The reasons of a result show step, figure and score.
3. Synonyms: a file of rules from the host, at most 10,000, one word on each side; the planner adds members to a word's group with a weight and the reason `synonym`. The file's version stands in plan and answer.
4. Placed results: keys to pin or hide, applied by the asker at the end, each marked `placed`.

## Not in this task

Several words on one side of a synonym. A mixing formula. Learning from clicks. The misspelling rule (D7).

## Acceptance

1. VT-VALUE-10: one case written by hand for each rule, all as written; a placed result always marked, and never one the caller may not see.
2. From the reasons alone the tester can sort the page again and gets the same page.
3. VT-QUAL-11: for four shares, nDCG lost and places moved, on D-WANDS with an invented figure. **Reported, no bar.**
4. Without steps, synonyms and pins every answer byte-equal, and no cell of the five-run rule fails.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-VALUE-10 | unit | made cases, one a rule |
| VT-QUAL-11 | quality | D-WANDS, one half for choosing |

**Tools needed first:** none beyond D3's.

## Stop and ask

- Reasons that do not explain the order.
- A share is to be shipped as a default: that needs a shop's figure.

## For the tester

- **Synonyms in circles** (a to b, b to a, a to c), one to itself, one to a word nobody holds, 10,000 rules on one word, a rule whose word is also a near word.
- **Two pinned for one place; a pinned one that is hidden from the caller; pinned and hidden at once; pins on page 2.**
- **A question with one rare word:** how wide are its steps? The design's author fears that the shop's figure then rules the page. Look for the worst of the 480.
- **Planted fault:** the quotient not rounded to `f32` first (SPEC-SCORE-10); find a case where it moves a result.
- **Does a synonym push out a true hit?** Its weight 0.8 is a guess.

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** the step is chosen on an invented figure and then taken for proven.
- Can cause F-73's kind of surprise (an order nobody can explain).

## Least sure of

That the coarse step is the right idea at all. It is the design author's own rule, and he names it as his weakest.
