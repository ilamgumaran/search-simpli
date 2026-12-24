# T-05. One digest of score bits for each machine

- **Tool:** TB-05 of the [tools to build](../test-plan/to-build.md)
- **State:** Proposed, not started
- **Ready:** yes
- **Depends on:** nothing
- **Waits for it:** A2, then F1, F2, and every new processor
- **Needs from the maintainer:** nothing
- **Size:** S: about 150 lines, and 50 in the test app (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges, and runs it on the phones
- **What moves:** nothing. A test program, a step of the checks, a page of the test app
- **Phone:** yes, to have the first digests; nothing is released by it

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

The whole plan of comparing scores from two machines rests on both computing the same bits. That was tried on a few builds and never on a real phone or in the shipped libraries (VQ-04). One short number for each machine, the same everywhere, answers it.

## What

1. A program that walks a made range, from a seed: counts, lengths, averages, frequencies, weights, `k1`, `b`, with the corners forced; computes today's `scoring.bm25Contribution` and the logarithm in it; feeds the bits, in a written order, to one SHA-256. It prints the digest of all, and one for each 65,536 inputs, so that a difference can be found.
2. A second digest over all scores of D-J2, asked of a real index.
3. A step in the checks for Linux x86-64 and one for macOS arm64, in Debug, `ReleaseFast` and `ReleaseSmall`. **The first run only reports.** The logarithm of the platform is not promised to be equal; where it differs, that is the answer to VQ-04 and the ground of A2's own logarithm.
4. A page in the example app (`bindings/dart/search_simpli/example`) that shows the digest as text.
5. A list of the operations the range covers. It is the guard against a digest that is equal because it covers too little (F-85).

## Not in this task

Our own logarithm (A2). Any demand that today's digests be equal.

## Acceptance

1. Two runs on one machine give one digest; the list of parts is kept with it.
2. Ten planted faults, each at one operation or one rare length, change it, ten of ten. One of them: two factors regrouped.
3. The digests of six builds on two processors stand in the Report, equal or not, with the first part that differs.
4. The orchestrator has read it on the iPhone and the Android phone.

## Tests to write

VT-BITS-01 in its first form (equal bits; made range and D-J2), reporting only. A2 makes it a gate.

**Tools needed first:** none.

## Stop and ask

- A difference inside one machine between build modes, in anything but the logarithm: that would be new, and touches today's engine.

## For the tester

- Your own ten faults, with one at a length the range visits once.
- Another seed, to see that the digest is a property of the range and not of luck.
- Is the program itself compiled as the library is? A test built in another mode proves nothing about the shipped file.

## On a phone

The digest on both phones, copied by hand. No bar.

## Risks

- **Most likely to go wrong:** the range is walked by code the compiler folds or widens differently from the library's loop.
- Helps against F-02 and F-85.

## Least sure of

Whether the checks can run `ReleaseSmall` for all targets in a bearable time.
