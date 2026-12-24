# T-09. A fault at every step of a publish

- **Tool:** TB-09 of the [tools to build](../test-plan/to-build.md)
- **State:** Proposed, not started
- **Ready:** yes, for today's publishing; what is about table files and kept files is added in B1b
- **Depends on:** nothing
- **Waits for it:** B1b, B1c, then B2, D4, G3
- **Needs from the maintainer:** nothing
- **Size:** M: about 400 lines of Zig (a guess). Test code, never in a library
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing in a shipped build, which the tests show
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Today a publish has hooks at some of its steps, and tests that fail or kill at those. B1 lets a generation use files that an older one wrote, and a clean-up that forgets one of them loses data for good. That can only be trusted if *every* write, sync, rename and removal can be made to fail, by number, without anyone having to think of the step.

## What

1. One counter over all file operations of a publish and a prune, in `core/publication.zig` and `core/lifecycle.zig`, `core/apply.zig` and `core/write_scratch.zig`. Today's hooks (`publication.test_before_recheck`, `test_after_rewrite`, `test_atomic_hook`; `lifecycle.test_sweep_unlink_fails`; `apply.test_before_publish` and its neighbours; `write_scratch.test_at_point`) stay and are placed in the count.
2. Three things to do at step *n*: return an error of the system (full disk, input or output, no memory, no free file handle, not permitted), or do the step and still say "failed", end the process, or let a reader open the folder first.
3. A driver: run once to count the steps, then once for each step and kind; after each, open, ask, update, open again, and compare the folder's files with a list given by the caller.
4. A list of the steps by name, printed, so that a new file operation without a number is seen. The same names serve the retention model (`tests/test_vision_retention_model.py`, S8-T7), so that a case there and a case here are one case.

## Not in this task

The table files, the new prune (B1b). Any change of today's order of steps.

## Acceptance

1. On today's `main`, every step of `searchd index`, `--update`, `apply` and `import-json` on four folder shapes: afterwards the old state or the new one, whole, and the next update works. What is found is reported, not mended here.
2. The planted fault is caught: a prune that leaves one file, one that takes one too many, a failed publish that removes a file it did not create, and one that removes anything after the renaming of `MANIFEST` was tried.
3. A shipped build holds none of it: the natives' bytes are equal before and after, or the difference is named and ruled on.
4. The number of steps is the same in two runs.

## Tests to write

Its own; and VT-STORE-02 (crash, made in the tests) run through it. It is the tool behind VT-STORE-07, VT-STORE-11, VT-STORE-13 and VT-VALUE-07.

**Tools needed first:** none.

## Stop and ask

- A step where today's publishing leaves neither the old state nor the new one. That is a fault in what is shipped, and it comes before everything here.
- The counter cannot be kept out of a shipped build.

## For the tester

- End the process with a real signal from outside at random times for an hour, beside the numbered steps. S2-T5 was once refused for a fault that only a real process showed.
- A folder on a volume that is really full, not a pretended error.
- Remove the counter from one call on purpose: does the list show that a step is missing?
- Readers that hold the old generation open during it.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** operations through a memory map or a scratch file without a name are not counted.
- Helps against F-59, F-86 and F-104.

## Least sure of

How long a full run takes: steps, kinds and shapes multiply. It may need a short form for each push and a long one for a release.
