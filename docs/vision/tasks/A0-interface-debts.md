# A0. Interface debts paid

- **Step:** A0 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** yes
- **Depends on:** nothing
- **Tools first:** T-02, T-03
- **Needs from the maintainer:** nothing
- **Size:** M: about 500 lines moved, hardly any written (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** the package number and the natives, since `zig/src` changes. No contract, format, option or exported name
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

The engine has five front doors: the C interface, the Dart package, `serve`, `mcp` and the command line. Three of them borrow code from each other sideways, which the layer checker lists as *debts*. So a change in one door can change another unseen, and the evidence call (C2) and the set of indexes (E2) would each have to borrow the same way again. After this task every shared piece lies below the doors, in `ops/`. A user of the engine sees no difference; that is the point.

## What

**Part 1. The answers of today, kept.** With T-02 and T-03, record every door's whole answers of `main` for the four question sets and one request of each operation. Stop and report if two runs of `main` already differ in anything but a generation time: then the comparison has to learn what may differ first.

**Part 2. Four new files in `zig/src/ops/`**, by the table in [the interfaces](../design/interfaces.md#one-operation-one-place). Move, do not rewrite:

| New file | Takes | From | Used today by |
| --- | --- | --- | --- |
| `search_response.zig` | `parseMode`, `writeSearchResultValueWith`, `writeSearchResultValue`, `writeChunkFields` | `interfaces/rpc.zig` | `abi.zig` in `ss_query` (`queryImpl`), and `rpc.zig` |
| `generation.zig` | `Generation`, `ManifestIdentity`, `Current` | `interfaces/rpc.zig` | `mcp.zig` in `run`, `Session`; `rpc.zig` in `Served` |
| `line_protocol.zig` | `errorCodeOf`, `unavailable_code`, `max_line_bytes`, `large_request_bytes`, `lineTooLongMessage` | `interfaces/rpc.zig` | `mcp.zig` in `serveLine`, `runTool`, `run` |
| `server_options.zig` | `McpArgs` | `interfaces/cli.zig` | `mcp.zig` in `optionsOf`, `run`; `cli.zig` fills it |

Three traps, seen in the source:

- `ops/ops.zig` already has a `writeChunkFields` of its own. Compare the two first. If they write the same bytes, one stays; if not, both stay, each with a comment that says how they differ.
- `mcp.zig` also calls `cli.writePathFailure`. The design's table does not name it. It is part of the same debt, so it moves too: propose the place in the Report (`server_options.zig` is about options and may not be the right one).
- `ops/` reaches the core only through `core.api` (rule `API_FOLDERS` of `check_layers.py`). What `Current` and `Generation` use of the core must be in that list or be added to it, and `docs/core-api.md` follows.

**Part 3. The checker says so.** In `scripts/check_layers.py` take the three `debt` pairs out of `ALLOWED`; three pairs of kind `entry` remain (`main.zig` to `cli.zig`, `rpc.zig`, `mcp.zig`). Enter the four files, run `--write-doc` for `docs/layers.md`, and mend its text.

**Part 4. The tests move with their code.** The tests named `S6-T31: rpc.Current, …` in `rpc.zig` go with `Current`, except those that send a line through `handleLine`: they stay. `scripts/check_test_counts.py --run` shows the same sum over all steps as before, with some moved from `interfaces` to `operations`.

## Not in this task

A new operation. Any change of an error text or number. The three rules the design proposes for `core/` (no sockets, no clock, no environment): a later small task, since `scan`, `hybrid` and `apply` read a clock today.

## Acceptance

1. VT-DOOR-01: all answers equal byte for byte through all five doors, build before against build after, on D-J2, D-TEXT and D-LOCAL and one request of each operation. Shown by T-02 and T-03. And no word of any question in any log or report of the run (F-38).
2. VT-DOOR-02: `check_layers.py` green with three pairs in `ALLOWED`, all of kind `entry`, and no pair `cli` to `mcp`.
3. The number of Zig tests, summed over all steps, is not below today's; each test that moved is named in the Report.
4. VT-CUT-02: the vectors of [part 13](../spec/13-passages.md) through the reference, the engine and a third cutter written by the tester from the text alone; and 20,000 random texts through all three.
5. `ss_query`'s time: one gated run of the ordinary question classes against `main`; no cell beyond the rule. Only code is moved, but a moved result writer can be inlined otherwise.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-DOOR-01 | differential | D-J2, D-TEXT, D-LOCAL; one request of each operation |
| VT-DOOR-02 | unit | the source |
| VT-CUT-02 | vectors | the vectors of part 13; 20,000 random texts, new seed. **The tester's**, and not a condition for Parts 1 to 4 |

**Tools needed first:** TB-02 ([T-02](T-02-answer-comparer.md)), TB-03 ([T-03](T-03-doors-in-parallel.md)).

## Stop and ask

- A door cannot be freed without a change of contract, error number or text.
- One byte of an answer differs, and the cause is not a generation time.
- A piece borrowed from another door that neither the table nor this file names, beside `writePathFailure`.
- `S6-T27` or `S6-T48` (both on branches when this was written) merge meanwhile and touch the same functions: take `main` in, then ask whether to go on.

## For the tester

- **Requests of your own**, through each door: a null and an empty query, `top_k` 0 and 101, an unknown field, labels nobody holds, a root that does not exist, a query in Tamil and one with a letter of four bytes, a path with a line break.
- **A server that lives through changes.** `serve` and `mcp` over an index that another process publishes to, removes, and publishes again: the moved `Current` holds file handles, and a wrong lifetime shows only here. Watch the number of open files over 1,000 publishes.
- **Lines at the limit:** one byte under `max_line_bytes`, at it, over it, and a last line without its end, for `serve`, its HTTP form and `mcp`.
- **Planted faults:** put a debt back (the checker must name it); leave a pair in `ALLOWED` that no longer occurs (it must say so); make one door drop a warning; change one error number in `line_protocol.zig`. Each must be caught by a named check.
- **The third cutter** of VT-CUT-02: write it from part 13 before you look at `chunker.zig` or `core.py`, and write down every place where you had to guess (VQ-106).
- **Documents:** `docs/layers.md`, `docs/core-api.md`, `docs/mcp-server.md` and the header comments of the moved files: do they still describe where things are?

## On a phone

Nothing beyond the library's size, taken from the build.

## Risks

- **Most likely to go wrong:** the moved tests. A test that no root file reaches is not run, and nothing turns red; `check_test_counts.py` is the guard.
- Can cause F-13 (a door drops what was not searched) and F-38 (words of a question in a log). Closes neither by itself; it gives both a test.

## Least sure of

Whether `writeChunkFields` in the two places is one function or two. And 500 lines counts code only: the moved tests of `Current` are several hundred more.
