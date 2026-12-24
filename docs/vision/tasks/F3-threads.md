# F3. Several threads, the same answer

- **Step:** F3 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for F1, B3; for sets E2
- **Depends on:** F1, B3, E2
- **Needs from the maintainer:** nothing yet
- **Size:** M: about 500 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** the option `threads` gets values above 1; the package number. Each is the maintainer's
- **Phone:** yes, with 2 threads

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Building an index of many files, scanning all text, or asking ten libraries can use more than one core. Today everything runs on one. The answer and the files must not show how many were used, and a phone must not be ended because eight threads each took their memory.

## What

By [threads](../design/machine.md#threads): analysing files in a build, `scan` over files, several indexes in one question. One question over one index stays on one thread. Work is cut into numbered parts and joined by number or by the total order. The number is 1 unless the host says more, and is cut to what the memory limit allows. (The order of work names F1 and E2 as its needs; the limit it is cut to is B3's.)

## Tests named in the plan

VT-MACH-06 (1, 2, 3, 8, 16 threads: files and answers equal byte for byte), VT-MACH-07 (highest memory with 1, 2, 8 threads within one budget), VT-PHONE-01 with 2 threads. Tools: TB-12, TB-15.

## What must be designed before this is cut in detail

- Who makes the threads: the engine for one call, or the host? What if a phone's system ends the app during it?
- The lent tables of B3 with several takers inside one question.
- The project cannot build Zig 0.16.0's thread checker on its Mac. What finds a race then?
- The build maps files into memory while other threads write scratch: S6-T45's rules were written for one thread.

## Least sure of

The gain in a build. Analysing is one part of it, and the 7.2 s it was reckoned from are out of date.
