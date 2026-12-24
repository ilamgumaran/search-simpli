# T-11. Random bytes for every reader

- **Tool:** TB-11 of the [tools to build](../test-plan/to-build.md)
- **State:** Proposed, not started
- **Ready:** yes, on today's readers. It moves the natives' digest, so it lands with a step that makes the natives again ([VQ-324](../open-questions.md))
- **Depends on:** nothing
- **Waits for it:** B1a, then D1, H1
- **Needs from the maintainer:** nothing
- **Size:** M: about 300 lines, then 50 for each reader (a guess). Test code, never in a library
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A test program
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

An index file can be damaged, cut short or put there by somebody else. The engine must then say so by name; it must not crash, read outside the file, or ask for all the memory there is. The tester of S6-T48 found places where a damaged word list ended the whole process, all of them behind a checksum he had made right again. Such faults are found by a machine that tries ten million variants, not by reading.

## What

1. **First try, half a day, then stop:** Zig 0.16.0's own fuzzing against a plain loop with mutations, on one reader. Report inputs a second, what each needs, whether it runs in the checks. The orchestrator chooses.
2. The frame: seeds from `tests/fixtures/index-*` and folders written by `main`; mutations (one bit, a byte, a length field set to 0, 1, its value plus one, the largest; a cut; two pieces swapped); **checksums made right again after the change**, for otherwise only the checksum is tested; a checking allocator with a limit tied to the input's size; a time limit for each input.
3. Today's readers, one after the other: `manifest.decode`, `state_section.inspect` with `incremental_state.decodeSectionInto`, the readers of documents, lexical, source, names and profile.
4. Every crash is kept as a small file and a unit test, named by its cause.

## Not in this task

Mending what it finds in shipped readers: each is reported, and the orchestrator files it. The readers of B1a and D1, which add themselves.

## Acceptance

1. The planted fault, a length read without its bound, is found within ten minutes in each of three readers.
2. 10 million inputs or 8 hours for each reader of `MANIFEST` and state, whichever is later; for the others one hour. An error by name or a right reading, each time; the count of each in the Report.
3. A seed gives the same inputs again.

## Tests to write

Its own; the kept crashes as unit tests. It is the tool behind VT-STORE-08, VT-VALUE-03 and VT-NET-04.

**Tools needed first:** none.

## Stop and ask

- A crash in a shipped reader. Report it the same day, before going on.
- Neither way reaches a hundred thousand inputs a minute.

## For the tester

- Read what the mutations never do: a length that is right in form and points into another section; a count that agrees with the size and not with the content.
- Bytes that are not UTF-8 where words are expected, past a right checksum: the fault of S6-T48.
- Is a wrong *reading* seen, or only a crash? A damaged file that opens and answers falsely is the worse case. Try twenty by hand.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** it runs for eight hours in the outer shell of the format and never gets inside.
- Helps against F-29 and F-30.

## Least sure of

Whether Zig's own fuzzing works on this version and this Mac; the thread checker of the same version could not be built here.
