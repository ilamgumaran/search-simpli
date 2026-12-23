**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T61: four write buffers given back before an update's highest point (21 Dec 2026)

Head reviewed: `df6d6f50` (product code `7d3237cb` and `830184a2`, package `dec2e1c1`); `main` is `bdfdbcbb` (0.13.18).

Every free is reached on every way out, nothing is read after it is given back, and nothing is given back twice. I read each free against every path that reaches it (point 1). The three arenas of rework 1 are sound (point 2). The bytes promise holds by reading as well as by the validators' comparisons (point 4). My own builds reproduce the peaks to 0.1 MiB. Eight plants of my own are each caught by a named test (point 3). Nothing here is the maintainer's to decide (point 7).

Three things are not as the package or the tests put them:

- **R1 (low; run).** The update's time and faults do not quite "return to the head's". What remains grows with the length of the paths: about +0.7 % at 110-byte paths and +1.2 % at 240-byte paths, with faults 2.3 % and 2.8 % above the head's. It comes from c1's arena, and a scratch variant removes it. One sentence of the changelog says more than was measured.
- **R2 (low; read and run).** The lists' arenas are released by an `errdefer`, an explicit `deinit` and a re-`init`. That is correct, but it is not the idiom the same function already uses for `build_arena` and `token_arena`: `defer deinit` plus `reset(.free_all)`. That idiom is simpler and cannot leak on success.
- **R3 (low; run).** Ruling 5's exact counts also fail a safe change. Both lists in one arena reads "expected 13, found 12". The refused build's 15 catches nothing that the 13 does not, and its comment names a part that is not reached.

**Before the merge.** Apply C1 and C2 (words in `CHANGELOG.md` and `docs/measured-baseline.md`; neither file is in the stamp, so `309d38a3…` does not move) and K1 to K3 (`docs/tasks/S6-T61.md`). No product code or test changes before the merge.

**Follow-ups, in the next engine change that touches `buildGeneration`, in this order:** R2's idiom (no byte or figure changes), R3's comment and the refused build's count, then R1's sizing of `first`'s arena (to be measured).

## Findings

**R1 (low; run). The time and faults that remain grow with the length of the paths, from c1's arena.** In `buildGeneration` (`zig/src/core/apply.zig`), the block that makes `meta` with the profile on.

- **Measured.** Update (a), my own ReleaseFast builds of `bdfdbcbb` and `df6d6f50`, paired over the same rounds, 70 pairs per cell:
  - 48-byte paths: -0.07 %;
  - 110-byte paths: **+0.72 %** (ratio of the medians +1.05 %);
  - 240-byte paths: **+1.18 %** (43 of 70 slower).
  - Minor faults: +1.07 %, +2.28 % and +2.78 % (table in point 5).
- **Why.**
  - `first_arena` is new and empty. The `Allocating` writer behind `writeMetaPending` outgrows each of its nodes in turn. Zig 0.16's arena then cannot grow the node in place, because the page allocator does not remap on macOS. So it makes a new node of 1.5 × (previous node + request) and copies the buffer into it. The earlier nodes stay touched until `deinit`.
  - The head wrote the same text into the call's arena. That arena's last node is already large there, so the text grew in place.
  - The copies scale with the length of the text, and so with the paths' length.
  - The two lists' residue is fixed: it is in the +175 faults at 48 bytes.
- **Evidence for the cause.** A scratch variant `rwph` gives `first_arena` one node sized for the text up front: allocate an estimate (4 KiB + Σ(path + root id + 96 bytes) over the three lists), then free it at once. The writer then grows in place.
  - At 240-byte paths (30 rounds, load 3.0 to 4.7), faults: head 25,635, reworked 26,310, variant **25,612**.
  - Peak 188.0 MiB in both.
  - Paired time +0.93 % reworked, +0.52 % variant (inside the spread).
  - The variant is not run through the suite, and its bytes were not compared. It shows where the residue is; it is not a patch to take as it stands.
- **Do:**
  - (a) Before the merge, correct the changelog's sentence (C1) and add the 240-byte cell to `docs/measured-baseline.md` (C2). The words "the faults and the time return to the head's" are made false by the package's own figure: faults 19,396 to 19,838 at 110 bytes.
  - (b) Follow-up, measured as its own step: size `first`'s arena before the writer starts, for example from the lists' lengths as `rwph` does, or from the previous generation's `meta` length. The bar: update (a)'s faults within 0.5 % of the head's at 240-byte paths, with the same peak and the same bytes.

**R2 (low; read and run). The lists' arenas: correct, but not the shape this function already uses.** In `buildGeneration`, `pending_arena` and `unchunked_arena`.

- **The shape in the code.** An `errdefer x.deinit()` at function scope. After `meta`, `x.deinit(); x = .init(blocks); list = .empty;`. It is sound on every path:
  - `init` allocates nothing and cannot fail;
  - there is no `try` between a `deinit` and its re-`init`;
  - each `errdefer` reads the variable at the exit, so after the re-`init` it ends an empty arena.
  The validator's plants `twice` and `noerr` and my `q5` (only `unchunked`'s `errdefer` removed) are each caught by ruling 5.
- **The trap for the next editor.** If a later edit allocates from a list's arena after its release, that allocation is never given back on success. There is only an `errdefer`. It is a page-allocator leak on every update of a shipped build.
  - My plant `q3` (one 64-byte allocation from `pending_arena` after its re-`init`) is caught by five tests: ruling 4 and ruling 5, and S6-T36 ruling 27 (a), (b) and (c).
  - So the suite guards the trap today, but only for updates whose blocks run under a seam.
- **The simpler shape is already in this function.** `build_arena` and `token_arena` use `defer x.deinit()` plus `_ = x.reset(.free_all)` where they are released, with the comment "Releasing an arena already released does nothing". `ArenaAllocator.reset(.free_all)` is exactly `deinit(); state = .init` (`std/heap/ArenaAllocator.zig`, `reset`). So the change below keeps every free where it is, and changes no byte, no figure and no failure count.
- **Do (follow-up; it moves the stamp, so not now):**
  - old:
    ```zig
        var pending_arena = std.heap.ArenaAllocator.init(blocks);
        errdefer pending_arena.deinit();
        var unchunked_arena = std.heap.ArenaAllocator.init(blocks);
        errdefer unchunked_arena.deinit();
    ```
    new:
    ```zig
        var pending_arena = std.heap.ArenaAllocator.init(blocks);
        defer pending_arena.deinit();
        var unchunked_arena = std.heap.ArenaAllocator.init(blocks);
        defer unchunked_arena.deinit();
    ```
  - old:
    ```zig
        pending_arena.deinit();
        pending_arena = std.heap.ArenaAllocator.init(blocks);
        pending = .empty;
        unchunked_arena.deinit();
        unchunked_arena = std.heap.ArenaAllocator.init(blocks);
        unchunked = .empty;
    ```
    new:
    ```zig
        _ = pending_arena.reset(.free_all);
        pending = .empty;
        _ = unchunked_arena.reset(.free_all);
        unchunked = .empty;
    ```
  - Change the last sentence of the comment above the lists to: "Released (`reset(.free_all)`) right after `meta` is made; the function-scope `defer` then ends an empty arena, as `build_arena`'s does."

**R3 (low; run). Ruling 5's exact counts.**

- **The update's 13 is the one guard that sees where a buffer comes from.** The validator's `a8`, `a1`, `a2` and `a4` fail it: 10, 11, 7 and 11. Keep it.
- **It also fails a safe change.** My `q8` puts `unchunked`'s appends on `pending_arena`, one arena for both lists. That is a layout with the same frees, at worst a few page faults dearer. The suite fails at "expected 13, found 12" (the refused build reads 14).
  - The comment beside the number does tell its author why: it names the parts.
  - It will also move with any change to `encodePayload`'s working lists, to the writer's or `ArrayList`'s growth, or to Zig's arena node sizing. The count is of arena nodes, and a node is made only when the last one cannot be grown in place.
- **The refused build's 15 adds no guard.** None of c1, c2 or c4 is made before that refusal, which is `error.TooManyLabels` in the chunk loop (`apply.zig`, `labels` check). So the only buffers of this task in it are the list nodes, and the 13 already guards those.
- **Its comment is wrong in two places:**
  - "the lexical encoder's lists": `encodeV3AllocMarked` runs after the chunk loop, and the refusal comes before it;
  - "the waiting entry's list node is made" leaves out `unchunked`'s node. The first update of `failInTurn` adds `empty.txt`, so the refused update carries an unchunked entry ahead of `zzz-last.txt`. `q8` confirms it: the count falls to 14 when the two lists share a node.
- **Do (follow-up, test file only; not in the stamp):**
  - correct the comment: "the refused build's 15 are the list nodes of `pending` and `unchunked` (a carried empty file) and the chunk loop's blocks for the four new files (the interner's table, the build's and the token lists' arenas); the refusal is raised in the chunk loop, before the lexical build";
  - and either take the 15 apart by a counting probe, or assert `refused_runs >= 1` and keep the exact 13.

**R4 (info; run). For the next build: the arenas cost 0.7 MiB at 48-byte paths once the parse no longer peaks.** I put S6-T60's no-tree parse (its `notree.zig.txt`, unchanged) on the head, on the first build and on the rework, and measured update (a)'s highest point (8 rounds, load 2.5 to 3.0, MiB):

| base | head + no-tree | first build + no-tree | rework + no-tree |
| --- | --- | --- | --- |
| w80000 (48 B) | 128.7 | 105.6 | **106.3** |
| w80000p110 | 170.8 | 128.1 | 128.1 |
| w80000p240 | 246.3 | 187.9 | 188.0 |

- With the tree parse gone, the update's highest point at 48 bytes is the step that makes `meta`. There the rework's arenas still hold the copies of R1.
- SB8's bar ("update (a)'s highest point not above the build-1 head's") is unaffected.
- The S6-T60 review's 105.4 becomes about 106.3. R1 (b) would take back most of it.
- **Do:** nothing now. Name it in the no-tree build's task.

**R5 (info; run).** V3 of the first Validation stays the only error-path gap. My `q7` frees c4's `refs` after the state encode instead of by `defer`, so they leak if the encode fails. It **is** caught: ruling 5 ("expected 3984, found 3192" in bytes) and S6-T36 ruling 27 (b). The payload's six seam allocations come after `refs`, so failing them exercises the leak. Only c2's own free (`v-l2`) is unguarded: the one allocation after it, `encodeBinaryV3`'s, is the call's arena, and no test can fail that. **Do:** nothing; ruling 17 records it.

**R6 (info; read).** Two harmless details:

- `stages.mark("meta")` now also times the release of the list arenas (two `munmap` calls in a shipped build). The stage split moves by that much; no byte changes.
- `test_buffers_made`'s doc comment says each buffer is counted "with something in it". Only `pending` and `unchunked` check a length; `meta_first`, `heads` and `refs` are counted whenever their block is left.

**Do:** with R2, if at all.

## Point 1: each free against every later use

Read on the code as merged: `buildGeneration`, `stateRefs` (`apply.zig`), `encodeSectionRefsScratch` and `encodePayload` (`incremental_state.zig`), `writeMetaPending` and `withProfileMeta` (`manifest.zig`), `encodeBinaryV3` (`state_section.zig`).

| buffer | made | allocator | last reader | given back | escapes? |
| --- | --- | --- | --- | --- | --- |
| c8 `pending` | chunk loop, each waiting file | `pending_arena` over `blocks` | `writeMetaPending` (either branch) | `pending_arena.deinit()` right after `meta`; `errdefer` before | entries' strings are `file.rel` and `file.labels` (the call's), not the arena's; the list is read nowhere after (grep in the function) |
| c8 `unchunked` | chunk loop, each file with 0 chunks | `unchunked_arena` over `blocks` | `writeMetaPending` | as `pending` | as `pending` |
| c1 `first` | `writeMetaPending`, only when `profile_encoded != null` | `first_arena` over `blocks` | `withProfileMeta`, which copies it with `allocPrint` into the call's arena (always, no branch returns its input) | `defer` of the block: on success and on error alike | `meta` is the copy |
| c4 `heads` | `stateRefs` | `blocks` (by argument) | the `refs` loop | `defer` in `stateRefs`: every way out, `InvalidSourceSection` included | no |
| c4 `refs` | `stateRefs` | `blocks` | `encodeSectionRefsScratch` → `encodePayload` | `errdefer` in `stateRefs` (dead code today: nothing after it can fail); the call site's `defer if (source_encoded != null)`, registered after the `try`, so a failed `stateRefs` frees nothing twice | `.path` points at `retained` paths, which it does not own; `encodePayload` copies what it writes |
| c2 payload | `encodeBinaryRefs(scratch, …)`; also `encodePayload`'s string table, `label_refs`, `root_refs`, `file_refs`, `referenced` | `blocks` (`scratch`) | `encodeBinaryV3`, which copies it into a new buffer of `allocator` (`encodeForm`) | `defer scratch.free(payload)`; `encodePayload` frees its own lists by `defer` | the section is a copy |

**Every way out between the making and the free:**

| path | c8 | c1 | c4 | c2 |
| --- | --- | --- | --- | --- |
| a `try` in the chunk loop, the lexical build, the encoders, the profile | `errdefer` ends both arenas | not made | not made | not made |
| `error.TooManyLabels` (the refused build, `.failed`) | `errdefer` (ruling 5's refused loop) | not made | not made | not made |
| `writeMetaPending` or `withProfileMeta` fails | `errdefer` | block `defer` | not made | not made |
| `stateRefs` fails | already released; `errdefer` ends empty arenas | released | `heads` by `defer`; `refs` not returned, `errdefer` | not made |
| the state encode fails | as above | released | call site's `defer` | `defer` |
| a later `try` (file names, `withState`, the manifest's bind) | empty arenas | released | released | released |
| success | arenas empty, not ended (nothing in them: R2) | released | released | released |
| the kept update (`published: false`) | never reached: `applyParsed` returns at the no-change check, before `buildGeneration` | | | |
| `options.fresh`, a second root, the profile off, no retaining root | the same frees; profile off: `first_arena` never made, `meta` in the call's arena; no retaining root: `state_refs = &.{}`, not freed (the `defer`'s condition) | | | |
| `buildDetached` | profile forced off; `Built` holds the call's buffers only | | | |

Nothing is read after it is given back; nothing is given back twice; nothing is left on any path. Plants `q1` (c4's `refs` freed before their reader), `q2` (the profile-off `meta` in an arena ended before the bind) and `q6` (`heads` freed before `refs` is filled) are the use-after-free forms; each crashes hundreds of tests (point 3).

## Point 2: the arenas of rework 1

- **Sound on every path.** See R2: there is no `try` between a `deinit` and its re-`init`, and each `errdefer` reads the variable at the exit. `first_arena` is the plain case: one `defer` in the block that makes it.
- **The simplest safe shape.** It is R2's: `defer` plus `reset(.free_all)`, the idiom of `build_arena` and `token_arena` a few lines below. It is a follow-up, not a fault.
- **Do they hold more at the highest point?** No. All three are ended before `stateRefs` runs, so at the manifest's bind they hold nothing.
  - Before that, they keep each node the buffer outgrew (R1), and that is the only cost. Measured: the peak is equal to the first build's at 48, 110 and 240-byte paths (point 5).
  - The validators read the peak as unchanged. That is right for these bases, but for a reason the code shows: until the no-tree parse lands, the highest point at 48 bytes is the manifest parse, not the end of the write. Once the parse is lowered, the arenas show 0.7 MiB at 48 bytes (R4).
- **The arenas over the test seam.**
  - `Tally` sees every node: each `alloc` and each in-place `resize` of a node through `rawResize`, which `Tally.resize` counts, and each `free` at `deinit` with the node's current size. It does not see the buffers inside a node, which is why the hook's reading is per node.
  - `FailingAllocator` fails node allocations. Its `resize_fail_index` is left at its default, so a node's in-place growth is never a failure point. Hence ruling 5's count is of nodes (R3).
  - Neither seam is changed by the arenas. Ruling 4's `tally.live == 0` at the bind and after the call still holds on the arena nodes. `q3` and `q4` prove the after-call reading sees a node left on success.

## Point 3: the tests

**Ruling 4** (the hook at the bind, the counters).

- What it pins is the right thing: nothing of the blocks is alive at the bind; each of the six frees ran; nothing is alive after the call.
- Its numbers are 2 (two writes) and 0.
- It cannot see an arena buffer by construction. Ruling 5's 13 does that.

**Ruling 5** (the 13 and the 15). R3: the 13 is the right guard, with a brittle side; the 15 is only the brittle side.

**Ruling 6's routing** (`write_scratch_test.zig`).

- The seams are set to the attempt's failing allocator for the call and put back before any `try`, so a failed assertion cannot leave them set.
- My run prints `100 good writes and 100 failing (84 of them after a scratch file was made)`, as at the head: the bar still sits at exactly 200 (V4).

**What wrong change still passes:**

- c2's free not by `defer` (`v-l2`; V3, R5);
- a buffer moved from an arena to `blocks` directly, the first build's shape (caught only by the count, for the wrong reason: a slower update, not a leak);
- any regression of time or faults, which no test measures (R1).

**My plants.** NONE first; each plant is in a tree of its own (`git archive df6d6f50`, `apply.zig` written anew by `SCRATCH/s6t61r/drv/plant2.py`) with its own Zig cache. Each ran the whole Zig suite through the gate, `zig build test --summary all`.

| plant | what it is | result | named tests that fail |
| --- | --- | --- | --- |
| none | `df6d6f50` as it is | 839/848 (9 skipped) | none; ruling 5 prints 13 and 15, the sweep 100/100/84 |
| q1 | c4's `refs` freed before `encodeSectionRefsScratch` reads them | 538/848, 300 crashed, 1 failed | `abi`, `field_warnings_test`, `mcp`, … (every test that writes with a retaining root) |
| q2 | profile off: `meta` made in an arena over the blocks that ends with its block (the manifest reads it later) | 809/848, 30 crashed | 30 tests in `compat_98c4a2b_test`, `compat_s6t7_test`, `compat_s6t8_test`, `compat_s6t9_test`, `direct_search_test`, `indexer`, `kept_generation_test`, `profile_service_test`, `state_v3_test`, `update_release_test` |
| q3 | one allocation from `pending_arena` after its re-`init` (a later edit; a leak on success) | 834/848, 5 failed | ruling 4, ruling 5, S6-T36 ruling 27 (a), (b), (c) |
| q4 | `encodeSectionRefsScratch(blocks, allocator, …)`: the section in the blocks, never given back | 834/848, 5 failed | ruling 4, ruling 5, S6-T36 ruling 27 (a), (b), (c) |
| q5 | only `unchunked_arena`'s `errdefer` removed | 838/848, 1 failed | ruling 5 ("expected 312, found 0": bytes allocated and freed) |
| q6 | `heads` freed before `refs` is filled from it | 511/848, 327 crashed, 1 failed | tests in 40 test modules, among them `apply_test` (52), `named_scratch_test` (36), `rpc` (20) |
| q7 | c4's `refs` freed after the encode, not by `defer` | 837/848, 2 failed | ruling 5 ("expected 3984, found 3192"), S6-T36 ruling 27 (b) |
| q8 | both lists in `pending_arena` (not a fault: a safe layout) | 838/848, 1 failed | ruling 5 ("expected 13, found 12"; refused 14): R3 |

Every fault plant fails a named test. The one that passes is the known V3 form, `v-l2`; I did not rerun it.

## Point 4: bytes and behaviour

What a comparison of files cannot show, read in the diff:

- **The order of operations is unchanged.** The meta, then the references, then the state section, then the file names, `withState`, the bind and the publish.
  - The arenas' release sits between `meta` and the references, where the first build's frees were.
  - `stateRefs` and the state encode moved into a labelled block, in the same order.
  - The lease, the publish (`publishLeasedKeepingWithScratch`) and the prune are after `buildGeneration` and untouched.
- **The same errors are reported.**
  - `stateRefs` can still return `InvalidSourceSection` or `OutOfMemory`, and the state encode `InvalidState` or `OutOfMemory`.
  - The refusal (`TooManyLabels` → `.failed` with its message) is unchanged, and it now releases the lists' nodes (ruling 5's refused loop).
  - The buffers now come from the page allocator instead of the call's arena, which in the library is itself over the page allocator. So an out-of-memory is the same error from a different allocation. A host that passes its own allocator sees fewer bytes asked of it, as S6-T36 already did for the interner.
- **No new capability, option or symbol.** The 21 exported names `cmp`-equal to 0.13.18's by `nm -gU` on my build.
  - The three test globals are read only inside comptime `is_test` branches.
  - `encodeSectionRefs` keeps its signature and is called only by tests.
  - The stamp's input set does not include tests, and the stamp equals `source_digest.py`.
- **I compared no files myself.** The validators' 57 + 24 cells and 32 sequences cover the profile off, no retaining root, two roots, `keep_generations: 2` and the file-name index on and off (in their Zig sequences), and old 0.13.15 and 0.13.17 indexes. My reading finds nothing that could make a byte differ: every buffer that is freed earlier is copied before its free (point 1).

## Point 5: the figures

My ReleaseFast libraries, built through the gate from `git archive` trees of `bdfdbcbb`, `e5e3b9cf` and `df6d6f50`. Their sha256 is `6251889f…0737`, `6eaaf542…4d6e` and `b48534b8…3f1c`. The first equals the committed 0.13.18 native and the third the committed 0.13.19 native.

The drivers are the validator's `run3.py` and `udrive_ru.py` and their `common.py`, copied unchanged. Each run makes a new `cp -c` clone read whole and starts a new process. The builds are interleaved, rotated and reversed in even rounds, with one run discarded first. Peak is the lifetime maximum footprint. Faults are `getrusage` minor faults over the call. Paired means each reworked run over the same round's head run, then the median. The bases are S6-T60's builder's (1,700 read files, 80,000 waiting entries), cloned by their real path; `PLEN` is as each base was made.

**Update (a), peak MiB [lowest-highest], 8 rounds:**

| base | head | first build | rework | load |
| --- | --- | --- | --- | --- |
| w80000 (48 B) | 132.1 [131.5-132.8] | 115.3 | **115.4** [115.3-115.5] | 4.9 to 5.0 |
| w80000p110 | 170.7 [169.4-171.7] | 129.5 | **129.4** [129.4-129.6] | 4.5 to 4.7 |
| w80000p240 | 246.2 [244.8-250.5] | 187.9 | **187.9** [187.9-188.0] | 5.5 to 5.8 |

**Update (a), time and faults, 70 pairs per cell (head against rework):**

| base | load | head ms | rework ms | paired median | ratio of medians | slower in | faults head → rework | peak head → rework |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| w80000 (48 B) | 1.7 to 2.0 | 133.2 | 132.9 | **-0.07 %** | -0.20 % | 35 of 70 | 16,333 → 16,508 (+1.07 %) | 132.3 → 115.3 |
| w80000p110 | 2.2 to 2.4 | 173.2 | 175.0 | **+0.72 %** | +1.05 % | 43 of 70 | 19,396 → 19,838 (+2.28 %) | 170.8 → 129.5 |
| w80000p240 | 1.8 to 2.5 | 264.1 | 267.2 | **+1.18 %** | +1.20 % | 43 of 70 | 25,598 → 26,310 (+2.78 %) | 247.9 → 187.9 |

The first build in my 8-round sets (load 4.5 to 5.8) read +2.17 %, +1.79 % and +2.91 % paired, with faults +12.8 %, +13.1 % and +16.7 %. The rework read +0.44 %, +1.42 % and +1.88 % in those same noisy sets. That is why the 70-pair sets are the figures.

**Are the package's words about time honest?**

- "The same within about 1 %" is honest for the two cells it names. My 110-byte cell, +0.72 %, sits with the validators' +0.57 % and +0.82 %, under ruling 15's bar of 1.0 %.
- At 240 bytes the time is +1.2 %, which is still "about 1 %" (that cell is not in the package's words).
- "The faults and the time return to the head's" is not right. The package's own figure is +2.3 % faults at 110 bytes, and the residue grows with the paths (R1, C1).

## Point 6: the package

- **Version and names.**
  - 0.13.19 in `pubspec.yaml`, the changelog's head entry, the README's sizes sentence and `docs/measured-baseline.md`.
  - `git grep` finds no other current-version string outside `docs/` and Markdown.
  - Contracts 2.12.0 (`contracts/CONTRACTS_VERSION`, no file of `contracts/` in the diff).
  - The 21 exported names.
- **Stamp.** `309d38a32b61dea0bd21f9f5f0d2b2ba171f1d8635082207430c4eaaf88a7cc5` = `source_digest.py`. My macOS build is `cmp`-equal to the committed native; the validator rebuilt all three natives `cmp`-equal.
- **The changelog's entry.**
  - It says what was measured, with each figure's cell, and says it is a Mac's: "No phone, Android, Linux or Windows was measured: a Mac's figures are not a phone's".
  - It keeps the first build's other-kind figures marked as the first build's.
  - Its "10 to 24 % less" holds for the four cells it names (-12.9, -10.8, -24.2 and -20.3 %).
  - Its one overstatement is C1.
- **`docs/measured-baseline.md`.** It carries the cells before and after. C2 adds the 240-byte cell.
- **Capability records.** No capability record changes. I found none that says when an update's working buffers are given back. The validators and the builder read the same.
- **The four suites on the head.**

  | suite | where | result |
  | --- | --- | --- |
  | Zig (`zig build test --summary all`) | tree `plant-none` | `17/17 steps succeeded; 839/848 tests passed (9 skipped)`; the two `failed command:` footer lines are `main`'s own (S6-T59 V2) |
  | `zig build test-abi --summary all` | the same tree | `8/8 steps succeeded` |
  | Python (`python3 -m unittest discover -s tests`) | my worktree, `SEARCHD_BINARY` a ReleaseFast `searchd` built from the head | `Ran 1001 tests in 302.173s`, `OK (skipped=1)` |
  | Dart (`flutter pub get --offline`, `dart analyze`, `flutter test`) | a tree copy | `No issues found!`; `+124: All tests passed!` |

- **The repository's checkers on the head.** `check_no_home_paths.py` silent; `check_requirements.py` OK; `check_layers.py` OK (91 files hold 848 tests).
- **Hygiene.**
  - The commits `bdfdbcbb..df6d6f50` carry exactly one `Co-Authored-By:` trailer each and no `Claude-Session:` line.
  - The diff touches only the files the rulings name, plus the task file.

## Point 7: whose decision

Nothing here is the maintainer's:

- no format step, contract, option, capability or symbol;
- nothing a publish or an open verifies changes;
- no promise moves except the changelog's own words on time (C1), which are the package's to state accurately, not a decision.

R1 (b) and R2 are engineering.

## Point 8: what comes next

- **The no-tree parse (SB1 to SB9).** Nothing in this build touches `manifest.zig`, `parseMeta` or the open, so SB1 to SB7 stand as written.
  - SB8's bar ("update (a)'s highest point not above the build-1 head's") is now this package. The expected figure with the parse is about 106.3 MiB at 48 bytes, not the 105.4 the S6-T60 review measured on the scratch patch (R4).
  - The no-tree build should name that cell and need not mend it. R1 (b) is the mend, and it is independent.
- **c5 and c6.** The arena shape does suit them where a buffer grows by doubling: the decoded state's `files` and the parse's lists are `ArrayList`s filled element by element. So it is the right default.
  - Two lessons from this build carry over. Size the arena's first node when the final size is known or cheap to estimate (R1). Use `defer` plus `reset(.free_all)` rather than `errdefer` plus re-`init` (R2).
  - Neither changes the S6-T60 review's design for c5 and c6 (an allocator by argument, no module global).

## Corrections

**C1** (`bindings/dart/search_simpli/CHANGELOG.md`, the 0.13.19 entry; before the merge)
- old: `they now grow in arenas over the same allocator and the faults and the time return to the head's:`
- new: `they now grow in arenas over the same allocator, which takes back most of that cost; what remains grows with the length of the paths (the first copy of the manifest text is still moved as its arena grows: at 240-byte paths +1.2 % time and +2.8 % faults, 70 pairs, the review):`

**C2** (`docs/measured-baseline.md`, the S6-T61 line; before the merge)
- old: `and was mended by arenas over the same allocator;`
- new: `and was mended by arenas over the same allocator; at 240-byte paths the reworked update is +1.18 % (70 pairs, load 1.8 to 2.5; faults 25,598 to 26,310; the review);`

**K1** (`docs/tasks/S6-T61.md`, the State line)
- old: `**State:** rework 1 validated 21 Dec 2026 (PASS); awaiting the review.`
- new: `**State:** reviewed 21 Dec 2026: MAY MERGE WITH FOLLOW-UPS ([the review](../reviews/2026-12-21-s6-t61-four-write-buffers-given-back.md): corrections C1 and C2 before the merge; R1 to R3 follow). Earlier: rework 1 validated 21 Dec 2026 (PASS); awaiting the review.`

**K2** (the Report's Rework 1, minor faults)
- old: `The arenas' blocks cost a few hundred faults more than the head's arena, which is the residue of the time.`
- new: `The arenas' blocks cost a few hundred faults more than the head's arena, which is the residue of the time (the review: it grows with the paths' length, +1.18 % and +2.8 % faults at 240-byte paths, from the first copy of the manifest text moved as its arena grows; R1).`

**K3** (the Report's Rework 1, the 15)
- old: `The 15 are not taken apart (a refusal after the new files are chunked and interned; no meta, state or payload is made before it).`
- new: `The 15 are not taken apart (a refusal after the new files are chunked and interned; no meta, state or payload is made before it; the review: they include \`unchunked\`'s node for the carried empty file, and the lexical encoder is not reached, R3).`

Every other sentence I checked holds against my runs or the code:

- the Report's and the Validations' peaks;
- the remake's soundness (Validation of rework 1, V3);
- the plant tables;
- the sweep's line;
- the stamp, the names and the suites.

## What I ran

All in `SCRATCH/s6t61r`, on a Mac (macOS arm64, Zig 0.16.0), heavy steps through the gate, one at a time.

- **Trees:** `git archive` copies of `bdfdbcbb`, `e5e3b9cf`, `df6d6f50`.
  - Each with its own Zig cache.
  - ReleaseFast libraries of the three, `cmp`-checked against the committed natives by sha256.
  - Three no-tree trees (`mknt.py`: S6-T60's `notree.zig.txt` read only, `manifest.zig` written anew).
  - The `rwph` variant (`first_arena` sized up front).
  - A ReleaseFast `searchd` of the head.
- **Measurements** (`drv/run3.py`, `udrive_ru.py`, `common.py`, copied from the validator; `summ.py`, `summ2.py` mine):
  - `p48`, `p110`, `p240` (peaks, 8 rounds, three builds, load 4.5 to 5.8);
  - `t48`, `t110`, `t240` (70 pairs, load 1.7 to 2.5);
  - `ph240` (30 rounds, three builds, load 3.0 to 4.7);
  - `nt48`, `nt110`, `nt240` (no-tree, 8 rounds, load 2.5 to 3.0).
  - One set (`nt48`, first try) stopped itself at load 6.93 and was rerun later at 2.75.
- **Plants:** `none` and `q1` to `q8` (`drv/plant2.py`, `drv/runplant.sh`), the whole Zig suite each; logs `res/plant-*.log`.
- **Suites:** Zig and `test-abi` in the `plant-none` tree; Python in my worktree with `PYTHONDONTWRITEBYTECODE=1`; Dart in a tree copy (`flutter pub get --offline`).
- **Checkers:** `check_no_home_paths.py`, `check_requirements.py`, `check_layers.py`, `git diff --check`, `source_digest.py`; `nm -gU` lists of the head and rework libraries.

## What I did not do

- No phone, no device, no Android or Linux run. Every figure is a Mac's.
- No byte comparison of my own: the validators' 81 cells and 32 sequences stand, and point 4 is by reading.
- No run of the other update kinds (b to f), the opens or a handle held for the rework (the arenas do not run in an open).
- No round of 200 updates.
- No whole suite on the `rwph` variant and no byte check of it: it locates R1's cost and is not a patch.
- No counting probe to take ruling 5's 15 apart (R3 says what it must contain by reading and by `q8`).
- `v-l2` not rerun (the validators' result stands).
- GitHub's runs of the branch not read (no network beyond `git` to `origin`).
- I deleted nothing.
