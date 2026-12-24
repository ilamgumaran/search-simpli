# T-01. The engine runs the specification's vectors

- **Tool:** TB-01 of the [tools to build](../test-plan/to-build.md)
- **State:** Proposed, not started
- **Ready:** yes (its first part; the later parts come with the steps that need them). It moves the natives' digest, so it lands with a step that makes the natives again ([VQ-324](../open-questions.md))
- **Depends on:** nothing
- **Waits for it:** A1, then A2, A3, C4, D2, D3, E1, E2
- **Needs from the maintainer:** nothing
- **Size:** S now, 150 lines of Zig; 600 to 900 by the end (a guess). Test code, never in a library
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A test program and a step of the repository's checks
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

The specification has 519 worked examples, *vectors*, and a small Python model passes all of them. The engine has never been asked one. So the text and the engine can drift apart and nobody would see it. This program reads the vectors and puts each to the engine's own function.

## What

By [how the vectors reach the engine](../test-plan/README.md#how-the-vectors-reach-the-engine).

1. A Zig test root of its own (`zig/src/tests/`, entered in `zig/build.zig` and in `BUILD_ROOTS` of `scripts/check_layers.py`) that reads the files of `docs/vision/spec/vectors/` from a path given by the build.
2. A table *kind → function*, with three outcomes: passed, failed, **not claimed**. For each kind not claimed the table names the step that brings it, and the report prints it with its count. All 23 kinds stand in the table, so a new kind in the files is an error and not a silence.
3. The first part claims `number` (16) and `contribution` (28), against `scoring.bm25Contribution` as it is today; A1 turns the second to the prepared kernel. And `cut` (60), against `chunker.chunkForPath`: it is a few lines and gives A1's VT-CUT-02 its engine half. The runner takes the folder of vectors as an argument, so it can also read a scratch file of random texts.
4. Numbers travel as the hexadecimal bits of a binary32 and are compared as bits. There is no tolerance anywhere.
5. The checks run it on macOS arm64 and on Linux x86-64.

## Not in this task

Plans, joins, states, messages: each comes with its step. A vector changed to fit the engine.

## Acceptance

1. 44 vectors of `number` and `contribution` pass in Debug, `ReleaseFast` and `ReleaseSmall`; all of `cut` pass or each difference is reported.
2. The sum of passed and not claimed equals the count in the files, printed by the program and compared by a test.
3. Two planted faults are caught: the last bit of one vector changed; one kind taken out of the table.
4. No line of the shipped library changes: the source digest of the natives is the same.

## Tests to write

VT-KERN-01 (vectors, D-VEC) is this program's first use, and belongs to A1. This task's own tests are the two planted faults, in Python beside the other tests of tools.

**Tools needed first:** none.

## Stop and ask

- The engine and a vector disagree. It is a finding about one of the two. Report it; change neither.
- A vector cannot be put to the engine without a change in the engine.

## For the tester

- Count the vectors by a script of your own and compare with the program's own sum.
- Damage a vectors file: half a line, a kind misspelt, a number written as a decimal. The run must fail and say which vector.
- Run it from another working directory, and from a checkout whose path holds a space.
- Read the turning of a vector into the engine's structure line by line. A mistake there can make a wrong engine pass.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** the reader of vectors grows into a second engine. Keep it a translator.
- Helps against F-67 and F-85. Can cause false trust, if a kind is claimed that is only half checked.

## Least sure of

Where `number` meets the engine at all: it is about writing binary32 numbers in JSON, which the engine does through the standard library.
