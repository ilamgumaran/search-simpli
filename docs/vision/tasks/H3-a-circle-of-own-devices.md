# H3. A person's own devices

- **Step:** H3 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for H2, a host app that carries messages, VQ-109 answered, and F-110 designed
- **Depends on:** H2
- **Needs from the maintainer:** a limit for battery and bytes a day (he has set none); [VD-16, VD-91, VD-92, VD-93](../decisions.md); devices; a security reader from outside
- **Size:** L, most of it in the host app (a guess; not estimated by the design)
- **Who:** builder Sonnet 5.6, in the simulator only; tester Opus 5.6 writes the run book; devices by the orchestrator and the maintainer
- **What moves:** the first real use of the messages: from here on they can only be changed with a version
- **Phone:** yes: this is a test on phones

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

The note is on the laptop and the question on the phone. Two to ten devices of one person answer together, those that are off are named, and a stranger gets a refusal and nothing else.

## What

By [the example](../design/instance-among-others.md#two-instance-example-invented): a circle, a helper that holds copies as files and indexes them itself, erasing that is confirmed.

## Tests named in the plan

VT-NET-12 (10,000 questions with devices switched off at random: no wrong coverage), VT-NET-13 (copies: out of order, twice, damaged, erased), VT-NET-14 (battery and bytes of a day), VT-NET-15 (a security review from outside, no open finding rated high).

## What must be designed before this is cut in detail

- **Erasing for certain** ([F-110](../failure-register.md#found-by-the-outside-review-open-before-the-network), [VD-92](../decisions.md)): how the store ends one kept generation at once, how it learns of open handles in other processes, and whether a handle has a longest life.
- **The age after a restart** ([F-113](../failure-register.md#found-by-the-outside-review-open-before-the-network), [VD-91](../decisions.md)): which systems' stopwatches go on through sleep.
- The host's part: H0's paper trial says what it is. Pairing, waking, carrying.
- Keys: making, losing, taking back a stolen phone's.
- What a phone may do while its app is closed, by each system's rules of that day.

## Least sure of

Whether an iPhone can be a useful member at all, since it answers only while the app is open.
