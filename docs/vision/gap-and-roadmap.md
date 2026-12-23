# From today's engine to the vision

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build. The engine is described as of `main` at `1071e383`
(package 0.13.22, contracts 2.12.0), 23 December 2026.

## 1. What is there

A single-node engine in Zig with no other packages, about 2.1 MB as a library ([README](../../README.md)), with a Python reference that defines behaviour. It serves a command line, JSON over standard input, a local HTTP port, MCP with 12 tools, and a C interface with a Dart binding
([core API](../core-api.md)). It is careful: checksums, whole-state publishing, one writer, rights before ranking, equal bytes tested at every change.

**It is a sound leaf.** It has nothing yet of a network, little of commerce, and a costly small write.

## 2. Part by part

| Part | Where | Today | Verdict |
| --- | --- | --- | --- |
| Words: analyser, folding, Tamil | `zig/src/core/fold.zig`, [`fold-groups-v3`](../fold-groups-v3.md) | Good; groups depend on local words | **Extend**: the planner makes the groups |
| Spelling | `fuzzy.zig`, [`fuzzy-v1`](../fuzzy-v1.md) | Only when no passage holds the word | **Extend**: in the planner, also for rare words |
| BM25 | `scoring.zig` | 32-bit, logarithm inside; `CorpusStatistics` lets a caller supply counts | **Extend**: weights from the plan. The hook is there |
| Title and file-name fields | `title_field.zig`, `filename_field.zig` | Own counts and own rule | **Rewrite the rule** as plan weights, or keep as an older scoring version |
| Skipping by upper bounds | none | All postings read | **New**, with the segment format |
| Vectors | `hybrid.zig` | Exact scan and RRF; not for `searchd`-built indexes | **Extend**: CAP-21, 8-bit codes, fusion at the asker |
| `find`, `scan`, `outline`, `profile` | `find.zig`, `pattern.zig`, `profile.zig` | Good on one device | **Keep.** `find` and `scan` merge by path order; the same merge core can carry them |
| Rights | `scope.zig`, [authorization](../authorization.md) | Labels, before ranking; counts of the visible part only | **Keep**; **new**: proven identity of the asker |
| Segments and checks | `lexical_segment.zig`, `source.zig`, `manifest.zig` | Immutable, checksummed, mapped | **Keep the idea; new version** with bounds and values |
| Update | `apply.zig` (5,068 lines), `publication.zig` | Writes a whole generation | **Rewrite**: small segments, deletion marks, merging |
| Opening | `snapshot_open.zig` | One generation | **Extend**: several segments |
| Result and coverage | [`contracts/`](../../contracts/) | Closed schemas; `truncated`, `pending_files`; no instance | **Extend**: origin, coverage; a major step of the contracts |
| Typed values, filters, facets, sort, synonyms | none | | **New** |
| Merge core | `BoundedTop` in `hybrid.zig` for one list | | **New**, small |
| Cards, routing, ownership, copies | none | | **New** |
| Processor paths | Fixed `@Vector` widths | No detection, one thread | **New**, small ([adaptation](hardware-adaptation.md)) |
| Interfaces | `abi.zig`, `cli.zig`, `rpc.zig`, `mcp.zig` | | **Keep, extend**. The C functions stay |
| Python reference | `src/search_platform/` | Defines behaviour | **Keep**; gets the merge rules and planner first |
| Tests and measures | `tests/`, `scripts/`, `benchmarks/` | Many, exact | **Keep**; add "one against many" |

**Is it a rewrite?** The brief allows one. The recommendation is **no**: rewrite the write path and the title rule, extend the rest. The parts that would be thrown away are the ones that took longest to get right. A fresh start would
spend a year reaching today's care. If phase 4 shows that `apply.zig` cannot be changed step by step, it is written anew **beside** the old one, tested against it, and then replaces it.

**Figures that press** (all from [measured baseline](../measured-baseline.md) unless named; a Mac under load; a rerun on a quiet one is owed):

| Figure | Why it matters |
| --- | --- |
| One small change at 100,000 files writes 166.9 MB; `index --update` 1,979 ms | Rules out frequent writes and copying. Phase 4 |
| At 10,000 files an apply takes 56 ms; ten make the folder grow from 17.8 to 196.2 MB | Same |
| A word in more than 10 % of 100,000 files: 0.77 ms p50 | Already fast. The network's cost will be the network |
| `searchd query` as a new process: 196 to 214 ms at 100,000 files | A held-open service is needed for a leaf |
| Full build of 100,000 files: 7.2 s, 1.47 GB at the highest point | Too much memory for a phone at that size |
| An update's highest point: 92.3 MiB at 80,000 waiting files ([S6-T63](../tasks/S6-T63.md)) | Shows what careful work already brought down |

## 3. A conflict to settle first

The project's invariant INV-09 says that complexity is **earned by measurement and not added in anticipation**, and the [roadmap](../roadmap.md) allows shards and copies only when one node cannot do it. **This vision anticipates.** That is a true conflict, and only the
maintainer can settle it ([capability process](../capability-process.md)).

**Proposal:** design ahead, build by proof. The documents may describe the whole. Each phase is built only if the one before it met its measure. INV-09 stays as it is, and phases 6 to 8 are its test. Phase 3 is allowed early for one reason: it is small, useful on one device, and
fixes the rules that would be dear to change later. ([VD-02](decisions.md))

## 4. The phases

Each delivers something usable by itself. No dates: with one maintainer and agents a date would be invented. "Stop" is meant: if it happens, the work is reported and the next step asked for.

### Phase 0: ground

- **Delivers:** decisions VD-01 to VD-10; the quiet rerun of the baseline; score digests of the shipped builds, compared ([finding](zig-feasibility.md#4-the-same-score-on-every-machine)); all 480 WANDS questions as a baseline.
- **Measure:** the numbers exist, on a named machine, with the scripts.
- **Stop:** the maintainer does not approve the direction.

### Phase 1: evidence for a language model, one instance

- **Delivers:** the planned S7-T5 and after: one coverage vocabulary, a byte budget, narrowing by file, kind and date, neighbours joined, doubles removed; the origin block with one instance in it.
- **Measure:** facts within 6,000 bytes above today's 29 of 38 and not under 12 of 12 held out, on a **larger** set made first; right silence not worse; `search_knowledge` not slower than the present timing rule allows.
- **Stop:** no gain on the new held-out set after two honest attempts. Then the lack is in ranking, and phase 2's vectors go first.

### Phase 2: commerce, one instance

- **Delivers:** records with declared values, filters, facets, sort, synonyms, variant groups, a new misspelling rule; host vectors (CAP-21); upper bounds in the lists.
- **Measure:** nDCG@10 on all of WANDS above phase 0 by more than its noise; no result that breaks a filter; p95 under 50 ms with three filters and five facets at 100,000 items on the project's Mac (a first target; phase 0's numbers may move it); a phone opens an index without values as fast as before.
- **Stop:** the library grows by more than a third, or a phone gets slower. Then commerce becomes an optional part of the build.

### Phase 3: several indexes, one answer, in one process

- **Delivers:** the plan with weights, the merge core, origin and coverage over several indexes **on one device**; first in the Python reference, then Zig; first pages of `spec/` with suites S2, S4, S5, S8. Useful at once: a phone or a Mac with several libraries gets one list.
- **Measure:** cut a collection into 1, 2, 7 and 50 parts: **equal, byte for byte**, to one index with the same plan; on ARM and on x86-64. Cost of 7 parts against 1 under 30 % (a first target).
- **Stop:** the title rule and folding groups cannot be put into weights without a loss of quality. Then [VQ-02](open-questions.md) goes to the maintainer: a new, simpler scoring, or class B.

### Phase 4: small writes

- **Delivers:** small segments, deletion marks, merging with a bound, one format step with a way back; sequence numbers; side values.
- **Measure:** one small change at 100,000 files writes **under 1 MB** (today 166.9) and is searchable in under 100 ms on the Mac; bytes written per byte changed over a month's changes under 10; answers equal to a fresh index's; search not more than 15 % slower at the bound; the crash tests of today pass.
- **Stop:** after merging, the gain over the present way is under tenfold.

### Phase 5: the machine

- **Delivers:** `off`, `static`, `measured`; the report; kernels for vectors, comparing and decoding; threads for build and scan when the host allows.
- **Measure:** all answers and files equal under all settings; a gain of 10 % or more on a named class on a real phone and on a server processor.
- **Stop:** as in [adaptation](hardware-adaptation.md#10-what-would-stop-this).
- May run beside phases 1 to 4: it touches only the lowest layer. The switch and the report can come first.

### Phase 6: a circle

- **Delivers:** two to ten devices of one person or family; a helper; cards; the transport in the host app; rights with a proven asker; erasure with confirmation.
- **Measure:** with devices switched off at random, no wrong coverage in 10,000 questions; equal answers when all are awake; battery and bytes per day under a limit the maintainer sets on a real phone; a stranger gets nothing.
- **Stop:** the phone's system allows too little for it to feel like one search, or the battery limit cannot be kept. Then the helper alone holds the copies, and devices only send.

### Phase 7: a fleet

- **Delivers:** owners, copies, takeover, trees, hedges, shedding, mixed versions. A **simulator** that runs the true merge and routing logic with a million invented leaves, before any real thousand.
- **Measure:** 1,000 real instances (many per machine) with 1 % killed at any time: coverage right, p99 within the budget, no confirmed write lost. **Leaves asked per question stays flat as the data grows tenfold.**
- **Stop:** it does not stay flat ([F-47](failure-register.md)). Then the honest product is a fleet of a stated size, and we state it.

### Phase 8: open federation

- Only if there are at least two independent parties who want it, and phases 6 and 7 passed. Class C merging, caps, vouching.
- **Stop is the default.** Nothing in phases 0 to 7 depends on it.

## 5. What a phone gets, phase by phase

The small first steps are not lost for the sake of the large ones:

| Phase | On one phone, alone |
| --- | --- |
| 1 | Better evidence for an on-device or remote model, with sources |
| 2 | Filter by kind and date, sort by date, better misspellings |
| 3 | One search over several libraries |
| 4 | A new note is findable at once, with little writing and battery |
| 5 | Less time and energy, if the measurement agrees |
| 6 | The home computer's files, from the sofa |

**Gates in every phase:** the library's size, time to open, memory at the highest point, time of the first question on a real phone. A phase that makes a lone phone worse does not pass.

## 6. Order, and what could change it

Phases 1 and 2 are first by the maintainer's word: LLM applications and general commerce. Phase 1 goes before 2 since it is planned already and fixes the coverage words. Phase 4 before 6 and 7, since copying whole generations is hopeless.
**If only one thing were built after phase 2, it should be phase 4:** it helps everyone, network or not.

**Present work goes on.** The queue in [next](../journey/03-next.md) keeps its place. Phases 1 and 2 take it up; nothing in it is dropped.

**Size, honestly.** Phases 1 to 5 are the kind of work this project has done. Phase 6 needs work in host apps too. Phase 7 needs machines, long tests and people who run systems at night. One maintainer with agents can build it and
simulate it. **Operating it is another matter**, and this plan does not pretend otherwise.
