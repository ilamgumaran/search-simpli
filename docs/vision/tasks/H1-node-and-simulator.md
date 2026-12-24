# H1. A node that a simulator can drive

- **Step:** H1 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for E2, H0's numbers, VD-59, VQ-310, VQ-329 and VQ-332
- **Depends on:** E2, H0
- **Needs from the maintainer:** [VD-59](../decisions.md) (written on: network logic is a build option and not in every phone); VD-07 (the core holds no socket, clock or thread)
- **Size:** L: 3,000 to 5,000 lines for all of `net/`, and 1,500 to 2,500 for the simulator (guesses). To be cut in several
- **Who:** builder Sonnet 5.6, one tester Opus 5.6, who writes the faults the simulator throws; the orchestrator reviews and merges
- **What moves:** a fourth layer `net/` as a build option; the layers' check; contracts for messages
- **Phone:** library bytes only

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Between machines everything can be late, lost, doubled or false. If the bookkeeping (whom we asked, who is missing, how much time is left) is a plain function from events to actions, a test can run ten thousand questions with every kind of bad luck on one machine, and repeat each of them.

## What

By [an instance among others](../design/instance-among-others.md): `net/node.zig`, `net/message.zig`, `net/router.zig`, `net/card.zig`; `ss_node_open`, `ss_node_event`, `ss_node_run`. The simulator (TB-18) drives the true code.

## Tests named in the plan

VT-NET-03 (the 155 vectors of the kinds `message`, `fetch` and `children`), VT-NET-04 (random bytes to every reader), VT-NET-05 (10,000 questions at 2 to 1,000 nodes: every sum of coverage right, lists equal to one sort), VT-NET-06 (same events, same actions), VT-NET-07 (a million invented leaves, for counting and memory; no right can name so many), VT-NET-23 (what a node writes down holds no word of a question; twenty planted faults are traced), VT-NET-24 (a refusal with nothing but its code), VT-NET-25 (a small test host sends no byte over an open or unproved connection), VT-PHONE-01 for the library's bytes. Tools: TB-01, TB-11, TB-18.

## What must be designed before this is cut in detail

- **Whether an answer carries a state for every partition** ([VQ-310](../open-questions.md), [F-112](../failure-register.md#found-by-the-outside-review-open-before-the-network)). The messages are fixed here, so this is the last cheap moment.
- The cut into tasks: messages; one node; the simulator; routing. The simulator first, since it judges the rest.
- The budgeted copy of the search loop, and its price for the one without a budget.
- Who writes the checker that knows the truth, if not the builder of the node?

## Least sure of

How much of the hard part is simply handed to the host.
