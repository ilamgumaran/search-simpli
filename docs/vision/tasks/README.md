# The tasks

**Status: Proposed. No task below is started, and none is approved.** Part of the [draft vision](../README.md), cut from the [order of work](../design/order.md) and the [test plan](../test-plan/by-step.md) by task S8-T5.

## Rules for every task

A builder and a tester read this once; the files below do not repeat it.

- **A draft becomes a task** when the orchestrator files it in `docs/tasks/` under a series id. The draft is its first text; rulings, Report and Test are added there.
- **Hands.** Builder: Sonnet 5.6, in a worktree and branch of its own. Tester: one Opus 5.6, who starts from the commit and the file, not from the builder's words. The orchestrator rules at the stop points, reviews and merges. Only the orchestrator touches a phone. How it runs: [ROLES](../../process/ROLES.md).
- **A stop point** means: write the figures into the Report, push, end the turn, and wait for rulings.
- **Checks** are those of [CONTRIBUTING](../../../CONTRIBUTING.md): the Python and Zig suites in Debug and `ReleaseFast`, layers, test counts, requirements, home paths. VT-DOC-01, VT-DOC-02 and VT-QUAL-01 pass beside every step's own tests, and so does every test of an earlier step.
- **Time** is judged by the five-run rule: five gated runs on a quiet machine, orders written down before the first, `main` built twice as a control, a control with moved code, the load recorded. A cell fails only if the median difference is at least the larger of 0.010 ms and 1 %, and exceeds that of every control by as much. A failed cell is run once more.
- **Memory** is the physical footprint of the process (`proc_pid_rusage`, `ri_phys_footprint`), never the engine's own count of itself.
- **A Mac's figure is never written as a phone's.**
- **A shipped change of `zig/src`** brings new natives and a new package number. The number, and every format, contract, option and exported name, is the maintainer's to grant. A task names what it moves; anything it does not name is a reason to stop.
- **What is claimed is measured**, and every document that describes the changed thing is changed in the same task.
- **Sizes are guesses** in product lines, tests not counted: S under 300, M to 700, L above.
- **Names in a "What" are today's**, looked up in `main` at package 0.13.24. Line numbers are left out because they move. Names marked *new* do not exist yet and are the design's proposal.
