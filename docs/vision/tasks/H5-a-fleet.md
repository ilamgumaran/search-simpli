# H5. A fleet that loses machines every day

- **Step:** H5 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for H4, G4, VD-13, and a service that says who owns what
- **Depends on:** H4, G4
- **Needs from the maintainer:** [VD-13](../decisions.md) (split by document; written on yes); the machines
- **Size:** L; not estimated
- **Who:** as H4, and someone who runs systems at night
- **What moves:** the whole of phase 7
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

At this size something is always broken. Writes must not be lost, answers must say what is missing, and ten times the data must not mean ten times the machines asked. If the last fails, the honest product is a network of a stated size.

## What

Copies sent as segments, one owner a part with a term that only grows, versions side by side, less important work refused first ([copies and their age](../design/instance-among-others.md#copies-and-their-age)).

## Tests named in the plan

VT-NET-18 (1 % killed at any time for 24 hours, **no confirmed write lost**), VT-NET-19 (machines asked as the data grows tenfold: flat within 20 % for questions with a required word), VT-NET-20 (overload), VT-NET-21 (two versions side by side), VT-NET-22 (two owners with one term, wild clocks, a backup brought back).

## What must be designed before this is cut in detail

- A question to more than 1,000 instances, if the fleet is larger ([VQ-311](../open-questions.md)).
- The two messages that carry a segment, and what is checked on arrival.
- The service that decides who owns a part: a proven one, chosen by somebody who has run one.
- What "confirmed" means, to the reader and to the disk.

## Least sure of

Everything. Nothing of it was run, and most of it lies outside this engine.
