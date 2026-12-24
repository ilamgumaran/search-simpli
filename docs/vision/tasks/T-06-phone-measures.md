# T-06. The four figures of a phone

- **Tool:** TB-06 of the [tools to build](../test-plan/to-build.md)
- **State:** Proposed, not started
- **Ready:** yes
- **Depends on:** nothing
- **Tools first:** T-08 for the index it measures on; T-05 for the digest it shows
- **Waits for it:** A2, then B1, B2, B3, C2, C4, D1, D3, E2, F2
- **Needs from the maintainer:** nothing but half an hour with both phones, through the orchestrator
- **Size:** S: about 250 lines in the test app (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges, **and alone touches the phones**
- **What moves:** nothing in the library. A hidden page of the test app
- **Phone:** yes: it is the subject

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Every step promises that a phone does not get worse, and nobody can check it: the four figures (library bytes, open, highest memory, first question) are read by hand and differently each time. The [definitions](../test-plan/README.md#phones-working-definitions) are written and have not been tried once (VQ-301).

## What

1. A page of the example app that runs a named list: *open, first question, twenty questions, update, trim* (trim greyed out until B3), on an index copied into the app.
2. The clock of the app. Memory by the platform: `phys_footprint` and its peak on iOS, total PSS sampled 20 times a second on Android. Read before open, after open, after the first question, after twenty.
3. The result as text to be copied by hand, with the library's version and the digests of the answers. It sends nothing and shows neither question nor path.
4. Written steps for the orchestrator: how the process is ended and started ten times on each platform.
5. **The trial:** ten runs on each phone, with the library of `main`, twice on one day. The spread is the result. It says whether [the pass mark](../test-plan/README.md#phones-working-definitions) can be used: the two halves are one library against itself, and if their medians lie further apart than the share of [VD-96](../decisions.md#asked-after-the-outside-review), a tenth, the phone cannot tell.

## Not in this task

Any bar. A measurement on the family's own index. Automatic runs on a device.

## Acceptance

1. On a simulator and an emulator the page runs its list and the text is complete.
2. The planted fault is seen: a build that holds 20 MB more after opening.
3. The Report has the spread of ten runs, twice, for each figure and phone, and a proposal for the definitions if they do not work. No model, name or serial number in it.

## Tests to write

VT-PHONE-01 in its first form (device; D-PHONE), as a trial without a bar. A widget test for the page.

**Tools needed first:** TB-08 ([T-08](T-08-phone-shaped-index.md)), TB-05 ([T-05](T-05-digest-of-bits.md)).

## Stop and ask

- A permission or a private interface of the platform would be needed.
- The two halves of the trial differ by more than the change one wants to see: then the definitions go back to the orchestrator.

## For the tester

- Compare the app's memory figure with the platform's own tool on the simulator, once.
- Ask for the answers' digest after a wrong index was copied in: the page must say so.
- Leave the app in the background between two readings; turn the phone's language to Tamil: do the figures still print as plain digits?

## On a phone

All of it, by the orchestrator, from the written steps.

## Risks

- **Most likely to go wrong:** the spread is so wide that no step could ever fail. Better known now than after B1.
- Helps against F-63 and F-66.

## Least sure of

Whether PSS on Android can be sampled 20 times a second without changing what it measures.
