# T-12. Bytes by owner, and pressure from trimming

- **Tool:** TB-12 of the [tools to build](../test-plan/to-build.md)
- **State:** Proposed, not started
- **Ready:** waits for S6-T48 merged or refused, since it counts what that task keeps
- **Depends on:** nothing
- **Waits for it:** B3, then F3 and the long run
- **Needs from the maintainer:** nothing
- **Size:** S: about 200 lines (a guess). Test code, never in a library
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. Test code
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

B3 lets a host say how much memory an open index may keep. That is only worth something if the engine's own count is true. In S6-T48 the cache counted 8 MiB while the process held 485.6 MiB, because each small list took a whole 16 KiB from the system; its tester found it, the builder's tests had not. So a second count is needed that asks the allocator and the system, and not the engine.

## What

1. An allocator that wraps the real one and adds up bytes asked, bytes really taken (whole pages where the allocator beneath gives pages), and the highest point, for three owners: base, kept, question.
2. A comparison of its sum with the process's physical footprint, with the difference printed.
3. A program with eight threads that ask questions with known answers while one more trims, or, before B3, opens and closes handles. It checks each answer against the one from a quiet run.
4. Random refusals of memory at the *n*-th request, for every *n* of one question.

## Not in this task

`ss_trim` and the budgets (B3).

## Acceptance

1. After opening D-PROSE 24,000 the sum by owner is within 1 MiB of the footprint's growth, or the difference is explained by name.
2. The planted fault is caught: a list that is never given back; and the fault of S6-T48, small lists each on a page of their own.
3. A question of each class with memory refused at each request ends in `OUT_OF_MEMORY` or `CAPACITY`, frees everything once, and the handle answers the next one.

## Tests to write

Its own. It is the tool behind VT-MEM-02, VT-MEM-03, VT-MEM-04 and VT-MACH-07.

**Tools needed first:** none.

## Stop and ask

- A second release of one block in today's engine when memory is refused.
- The footprint and the sum cannot be brought together within 5 MiB.

## For the tester

- Which memory never goes through this allocator? Mapped files, the threads' own stacks, the C library.
- Run it over an index of 48,000 files with words of natural frequency: a cache behaves otherwise there than on the evenly spread words.
- A thread checker cannot be built with Zig 0.16.0 on the project's Mac. Say what stands in its place, and try the Linux checks.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** the measuring build behaves unlike the shipped one, which uses another allocator beneath.
- Helps against F-63 and F-89.

## Least sure of

Whether owners can be told apart from outside, without a parameter in every call.
