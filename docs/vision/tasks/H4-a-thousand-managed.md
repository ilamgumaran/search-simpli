# H4. A thousand managed instances

- **Step:** H4 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for H3, and 20 machines nobody has
- **Depends on:** H3
- **Needs from the maintainer:** the machines and their price; [VD-23](../decisions.md): if H0's numbers are bad, is "all are asked" acceptable? [VD-94](../decisions.md): 1,000 as the limit of one question
- **Size:** L; not estimated
- **Who:** builder Sonnet 5.6, one tester Opus 5.6, and a person who runs machines
- **What moves:** trees of several levels; nothing on a phone
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

A firm's thousand servers or devices, asked as one. Here it shows whether the arithmetic of trees holds on real wires, and whether the count of the missing stays right.

## What

Groups chosen so that each level's work stays bounded, by [the steps of a node](../design/instance-among-others.md#steps-of-a-node). In the simulator first, then 1,000 processes on at least 20 machines.

## Tests named in the plan

VT-NET-16 (the right count of the missing in 1,000 of 1,000 questions; work on each device within twice the arithmetic), VT-NET-17 (old maps, circles, a merger that dies).

## What must be designed before this is cut in detail

- **Anything above 1,000 instances** ([F-111](../failure-register.md#found-by-the-outside-review-open-before-the-network), [VD-94](../decisions.md), [VQ-311](../open-questions.md)): a right names each receiver, mergers counted, and 1,000 is the most. This step stays within it: the mergers are among the 1,000. Wider needs a written threat model first.
- Who keeps the map of a thousand, and how it changes.
- Installing, updating and watching them. None of it is in the design.
- A budget in money.

## Least sure of

That anyone wants it. No such user has asked.
