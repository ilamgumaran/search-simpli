# D5. One line for a shoe in twelve sizes

- **Step:** D5 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for D3; its second part for VD-55
- **Depends on:** D3
- **Tools first:** T-13
- **Needs from the maintainer:** [VD-55](../decisions.md), for nested caps only (part 3)
- **Size:** M: about 400 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** fields of request and answer, contracts, the package number. Each is the maintainer's. For part 3 the specification too
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Before this task can start

| Question | What answers it |
| --- | --- |
| Nested caps ("two a seller, one a variant"): VD-55, [VQ-102](../open-questions.md) | The maintainer's yes, **and** a run in Python on 10,000 random trees against one sort. The run needs nothing and can be done at any time |
| A field with several values as a group (VQ-113) | D1's answer. If one value a name: nothing open |

Parts 1 and 2, one cap, wait for neither.

| Decision | Written on the recommendation | If the maintainer decides otherwise |
| --- | --- | --- |
| VD-55 | Nested caps may be applied in the tree. **The specification has one cap until this is answered** | *No:* part 3 falls. A shop that wants two caps asks for a longer list, and the second is applied by the asker |

## Why

A shoe in twelve sizes should not fill the first page twelve times. A cap says: at most one (or two) results of a product. It has to be right on page 2 as well, and the counts should be able to count shoes and not sizes.

## What

By [the top with a cap](../design/commerce.md#the-top-with-a-cap); SPEC-PLAN-17, SPEC-PLAN-18, SPEC-MERGE-04, SPEC-MERGE-07, SPEC-MERGE-17.

1. One cap in the leaf's top (`hybrid.BoundedTop`'s neighbour in `leaf.zig`): a full group replaces its own worst or lets the new one go. The same rule in `merge.join`. The asker's second cap over the longer list, and `cap_ran_out` when that runs out.
2. Facets that count groups: a bit for each pair of value and group seen, bounded by `question_bytes`; over it, `too_expensive`, never another number.
3. **Only after VD-55's yes and its run:** nested caps, with vectors in the specification first.

## Not in this task

Crossing caps in the tree: refused by the design with a reason (VD-24). Joining S6-T27's cap for each *file* with this one, unless the code is plainly the same: then ask.

## Acceptance

1. VT-VALUE-08: 10,000 random catalogues with groups of 1 to 40: the list, its pages and the counts of groups equal sorting everything; or the answer says `cap_ran_out`, and the plain sort shows that it did. **0 differ silently.** The leaf's list is the same with `at_asker` and without; `show` above `k` is refused.
2. VT-VALUE-09, only for part 3: 10,000 random trees with two and three nested caps, equal to one sort. One case that differs refutes the claim, and the part ends.
3. Questions without a cap: answers byte-equal, no cell of the five-run rule fails.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-VALUE-08 | property | 10,000 random catalogues |
| VT-VALUE-09 | property | 10,000 random trees (only for part 3) |

**Tools needed first:** TB-13 ([T-13](T-13-catalogues-and-plain-walk.md)).

## Stop and ask

- One list that differs and does not say so.
- Page 2 holds a group that page 1 filled.

## For the tester

- **Trees and caps with a sort of your own,** written before you read the builder's.
- **Ties inside a group and between groups;** a group with one item; every item in one group; items without a group, which SPEC-PLAN-17 puts in none and never holds back.
- **A group by a number** that one record writes 1 and another 1.0: one group.
- **Two groups with equal short hashes.** Make a pair on purpose: the text must decide.
- **Pages of one, a hundred times,** with a cap of 1 and of 3.
- **Counts of groups with the mark `left_out`,** at the edge of `question_bytes`.
- **Planted faults:** the full group drops the new item although it is better; the cap applied before rights.

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** pages: the state of all shown groups must travel in the cursor.
- Can cause F-05, F-19 and F-93.

## Least sure of

Nested caps. A theorem says they are exact, the author applied it, and it has been run only on the reference model, with the second cap added by the test: 500 random trees with two nested caps ([S9-T12](../../tasks/S9-T12.md)), not the engine.
