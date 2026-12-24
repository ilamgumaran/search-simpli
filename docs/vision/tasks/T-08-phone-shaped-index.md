# T-08. An index shaped like the phone's

- **Tool:** TB-08 of the [tools to build](../test-plan/to-build.md)
- **State:** Filed as [S9-T2](../../tasks/S9-T2.md) (24 Dec 2026); built, tested and merged on 24 Dec 2026 as `scripts/gen_phone_shape.py`
- **Ready:** yes
- **Depends on:** nothing
- **Waits for it:** T-06 and A2 (for the phone figures; A2 is the first step that needs it), B1a to B1c, then B2, D3, G4
- **Needs from the maintainer:** nothing
- **Size:** S: about 200 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A script and its tests
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

The project's phone index is unlike all other test data: few files are read and very many are known only by name. On such an index one small change writes 24.4 MB, and 79 % of that is the list of names (S6-T58). Every task that measured it made its own copy in a scratch folder. The whole store phase is judged on this shape, so there must be one maker, kept, that gives the same bytes each time.

## What

1. `scripts/gen_phone_shape.py`: 1,700 read files and 80,000 waiting entries by default, both changeable; path names of the lengths S6-T58 gives, several roots, labels on some; all names invented. Text from `gen_prose_corpus.py`.
2. It writes the files and the requests for `searchd apply`, fed in slices as an app does. The index is then built by the engine under test and not by the script.
3. The named changes the store tests need: one small file changed; one waiting entry added, removed, turned into a read file; a rename; nothing changed.
4. Digests of the files and requests, kept in the test.

Ground: the Reports of `docs/tasks/S6-T58.md` and `docs/tasks/S6-T68.md`, which say how each of theirs was made and how it differs.

## Not in this task

A bar for any figure. A copy of anybody's real folder list.

## Acceptance

1. Two runs, and a run on Linux, give equal digests. The planted fault, a run whose digest differs the second time, is caught.
2. With package 0.13.24 one small change on it writes 24.4 MB within 5 %, and the waiting list's share of it is within 5 points of 79 % (S6-T58), or the Report says why not and what that means for B1's bar.
3. The lengths of its paths, their distribution and the number of label sets stand in the Report beside S6-T58's.

## Tests to write

Its own. D-PHONE is the data of VT-STORE-04, VT-STORE-09, VT-STORE-10, VT-STORE-12, VT-STORE-14, VT-STORE-22 and VT-PHONE-01.

**Tools needed first:** none.

## Stop and ask

- The figure of S6-T58 cannot be reached: B1's bar of 15 MB was set on it.

## For the tester

- Path names that no invented list has by chance: Tamil, accents in both spellings, 240 bytes, a name that begins with a dot.
- 60,000 and 100,000 waiting entries: does the cost of a change grow in a straight line?
- Search the output for anything that looks like a real place, person or device.

## On a phone

Nothing. The index is copied into the test app by T-06.

## Risks

- **Most likely to go wrong:** the shape is right in the mean and wrong in what costs: the longest paths and the label sets.
- Helps against F-57 and F-66.

## Least sure of

Whether 1,700 and 80,000 are still the family phone's numbers. They were read in December 2026.
