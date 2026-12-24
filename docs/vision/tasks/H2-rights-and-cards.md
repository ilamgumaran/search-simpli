# H2. Rights that travel, and cards

- **Step:** H2 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for H1, VD-05, VD-06
- **Depends on:** H1
- **Needs from the maintainer:** [VD-05, VD-06](../decisions.md); a reader who knows signatures ([VQ-109](../open-questions.md)). Until then a stand-in for the signature
- **Size:** L: part of `net/`'s 3,000 to 5,000 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6, who writes the lying nodes; the orchestrator reviews and merges
- **What moves:** cards and rights in the messages; contracts
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

A machine that holds other people's documents must answer each asker only from what he may see, also when the question comes through a third one. And a card that helps to skip a part must not tell a stranger which words are in it.

## What

The right of [part 9](../spec/09-rights-ownership-freshness.md), checked at the leaf before ranking; passed on unchanged by a merger, who never uses his own; word counts by set of labels; a message without a right is refused unless the card says `anyone_may_ask`; cards by [the design](../design/instance-among-others.md#cards).

## Tests named in the plan

VT-NET-08 (six faults of a right, in every message that carries one: **0 documents of another's right in 10,000 questions**), VT-NET-09 (counts for each asker), VT-NET-10 (nothing lost by skipping with fresh cards), VT-NET-11 (nodes that lie).

## What must be designed before this is cut in detail

- Where an owner declares the closed list of labels his documents may need (SPEC-RIGHTS-18), and the refusal of a write outside it. No call of the engine takes such a list, so until then every answer says `undisclosed: possible`.
- The form of signature and key. Not chosen on purpose; the project has nobody who may choose it.
- Folders with rights of their own: is one label a root enough ([VQ-117](../open-questions.md))?
- What a card of rare words tells a stranger, measured, before cards are given to anyone.

## Least sure of

Whether a stand-in for signatures teaches anything about the real thing.
