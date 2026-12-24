# T-10. The last six libraries, and one that knows one kind less

- **Tool:** TB-10 of the [tools to build](../test-plan/to-build.md)
- **State:** Filed as [S9-T4](../../tasks/S9-T4.md) (24 Dec 2026), its first two parts; built, tested and merged on 24 Dec 2026 as `scripts/keep_libraries.py` (the six macOS libraries 0.13.19 to 0.13.24). The other parts are not started. Proposed, not approved
- **Ready:** yes, for the keeper of older libraries; the library that knows less comes with B1a's table
- **Depends on:** nothing
- **Waits for it:** B1a, B1c, then C4, D1, G1
- **Needs from the maintainer:** nothing; a folder outside the repository for the binaries, on the machine that tests
- **Size:** S: about 100 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A script, a build option of the tests, and their tests
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

B1 makes a step that older libraries cannot follow. They must say so and leave the folder alone, all of them, and not only the one that is on today's machine. To test this one needs the libraries themselves. And the promise that later additions no longer lock older libraries out can only be tried with a library that does not know the addition: so one is built with a gap on purpose.

## What

1. `scripts/keep_libraries.py`: takes the macOS library out of the history of `bindings/dart/search_simpli/native/macos-arm64/` at each of the last six package numbers, checks it by `ss_version`, writes it into a folder outside the repository, and keeps numbers, commits and digests in a tracked file.
2. One folder written by each of the six, from one small made corpus, with and without file-name sections.
3. With B1a: a build option of the tests that strikes one kind from the table of sections.

## Not in this task

Phones' libraries. Older folder formats, which `zig/src/tests/compat_*_test.zig` and `tests/fixtures/index-*` keep already.

## Acceptance

1. Six libraries open their own folders and today's `main` opens all six, with equal answers.
2. Run on a second machine, the keeper finds the same six by their digests.
3. The planted fault is caught, once part 3 exists: a library that opens a folder with a `required` kind it lacks.

## Tests to write

Its own. It is the tool behind VT-STORE-05, VT-STORE-06, VT-STORE-20, VT-STORE-21 and VT-VEC-03.

**Tools needed first:** none.

## Stop and ask

- A library of the history does not load on today's system.
- Less than six package numbers can be found.

## For the tester

- Load two libraries into one process: do they share a global? If so each needs a process of its own.
- Change one byte of a kept library: the keeper must refuse it.
- Ask an old library for a folder it cannot read and compare the folder before and after, byte for byte, times included.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** "the last six" moves with each release, and nobody moves the list. From B1a's release on that library is kept as well, as a seventh: it is the only older one that must *open* B1c's folder (VT-STORE-25).
- Helps against F-56, F-87, F-88 and F-103.

## Least sure of

Whether six is enough. The phone app went through more versions than that in a month.
