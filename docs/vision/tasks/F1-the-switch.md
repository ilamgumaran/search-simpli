# F1. A switch for what the processor can do

- **Step:** F1 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for VD-11, VD-12
- **Depends on:** nothing
- **Needs from the maintainer:** [VD-11](../decisions.md) (which mode by default; written on `static`), VD-12 (may tuning lower the effort on weak devices; written on *never by itself*)
- **Size:** M: about 500 lines, and TB-15's 300 of scripts (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** `ss_configure`, `ss_machine_report`, `searchd hardware`, how the natives are built, the package number. Each is the maintainer's
- **Phone:** yes, both

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Newer processors compare or multiply many numbers at once. The engine is built for the oldest one it supports and uses none of it. This step makes nothing faster. It builds the switch, the proof that every setting gives the same bytes, and the report that says what is used and why. Only then may a faster path be added.

## What

By [the machine](../design/machine.md). `core/kernels/` with plain versions that are the definition; `core/machine.zig`, one table a process: mode, detection by asking the system, a self-check of each kernel on 256 fixed inputs; `build.zig` compiles the folder once a level. `scripts/adapt_equal.py`: every setting, equal bytes, and from then on a gate of each release. It touches `fastmem.zig` and `build.zig` and can run beside the store's and the evidence's steps.

## Tests named in the plan

VT-MACH-01 (every byte equal under every setting, on both phones too), VT-MACH-02 (`off` against the release before: no cell fails), VT-MACH-03 (a wrong kernel and a lying feature are caught). Tool: TB-15, to be built with it.

## What must be designed before this is cut in detail

- What happens when a feature's instruction ends the process inside the self-check (F-98)? A check cannot return from that. Is there a list of what is never tried, and who keeps it?
- How do the natives' reproducible bytes and digests live with several objects a platform?
- Which kernels exist without F2? With the plain ones alone, is there anything to switch?

## Least sure of

Whether it is worth building. For word search the design expects near nothing from wide instructions; only vectors and `scan` may gain.
