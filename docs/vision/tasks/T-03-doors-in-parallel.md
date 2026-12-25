# T-03. One request through all five doors

- **Tool:** TB-03 of the [tools to build](../test-plan/to-build.md)
- **State:** Filed as [S9-T20](../../tasks/S9-T20.md) (25 Dec 2026); built, tested, mended and merged the same day as `scripts/cross_door.py`. Proposed, not approved
- **Ready:** yes
- **Depends on:** nothing
- **Tools first:** T-02
- **Waits for it:** A0, then C3, E2
- **Needs from the maintainer:** nothing
- **Size:** M: about 300 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A script, a small Dart program beside the package's tests, and their tests
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

The same question can be asked through C, Dart, `serve`, `mcp` and the command line, and the answers should be one answer in five wrappings. If one door leaves out a warning, the user of that door is told less than the others, and today no test looks at all five at once. `bindings/dart/search_simpli/test/parity_test.dart` and `tests/test_folder_surfaces.py` look at parts of it.

## What

1. A request file, one JSON object a line: operation, arguments, and which doors can carry it. One line for each of today's operations ([the list](../design/today-and-later.md#every-operation)) and for each error a caller can cause.
2. A driver for each door. For C the shared library through `ctypes`, as `compare_answers.py` does; for Dart a program that reads the file and writes answers; for the others `searchd`.
3. One small table takes the wrapping off: the JSON-RPC envelope, the tool's `content`, the command line's exit code. **Each rule of it is listed in the output**, so that a reader sees what was not compared.
4. The result: for each request, equal in all doors, or which door differs and where.
5. A request that a door cannot say (a vector on the command line, for example) is *not expressible*, printed and counted.

## Not in this task

A repair of a difference it finds. The new operations (C3, E2 add their lines).

## Acceptance

1. On today's `main` each request is equal in all doors that carry it, or the difference is written into the Report with its cause. The orchestrator rules on each.
2. The planted fault is caught: a build in which one door drops a warning.
3. Every operation of `contracts/` has at least one request; a test compares the two lists.
4. All output is searched for the words of the questions in places other than the answers (F-38).

## Tests to write

Its own. It is the tool behind VT-DOOR-01 and VT-DOOR-03.

**Tools needed first:** TB-02 ([T-02](T-02-answer-comparer.md)), whose C driver is used again.

## Stop and ask

- The doors differ today. It is likely in at least one place. Report, do not mend.
- The Dart program would need a change in the package's public classes.

## For the tester

- A request of your own for each door, with an empty, a very long and a Tamil question, and one with a character of four bytes: escapes differ between writers of JSON.
- Numbers: does one door print `0.30000001` where another prints `0.3`? Compare bits after reading, and report the text difference too.
- A line over the limit of `serve`; a tool call with an unknown argument.
- Check the table of wrappings by hand: a rule too many there hides a fault for good.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** the wrapping table forgives too much.
- Helps against F-13 and F-38.

## Least sure of

Whether Dart runs in the repository's Linux checks without more work; its tests run on a Mac today, with the prebuilt library.
