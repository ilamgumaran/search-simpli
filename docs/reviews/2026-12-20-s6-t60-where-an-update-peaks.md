**MAY MERGE AS A RECORD WITH FOLLOW-UPS.**

# Review of S6-T60: where an update peaks, a parse that builds no tree, one decode per open (20 Dec 2026)

The measurement is right, and I could repeat it on bases of my own. Commit 1's test is sound for what S6-T59's R1 asked. The order of ruling 17 stands. But two of the orchestrator's rulings would send the builds wrong, and one figure the order leans on describes a build nobody will make:

- **R1 (high).** Ruling 16 tells the no-tree parse to end its per-element scratch with `.free_all`. Measured, that makes the parse five times slower: 23.7 to 122.7 ms at 80,000 waiting entries. One open goes from 58.5 to 164.1 ms (48-byte paths) and from 80.4 to 186.9 ms (110-byte paths). Every open and every update's parse would pay about 100 ms.
- **R2 (medium).** The Report's and the Validation's "both" figures include c5 and c6: 92.2 and 106.5 MiB on the builder's bases. Rulings 12 and 17 keep c5 and c6 out, so the two planned builds together reach **105.4 and 127.9 MiB** on the same bases (101.5 and 124.0 on mine). Once the no-tree parse is in, c5 and c6 are worth **13 MiB more at 48-byte paths and 22 MiB more at 110**. Ruling 12's "0 MiB more than them at 110" holds only without the no-tree parse.
- **R3 (medium).** Ruling 13 cannot be met as written. The S6-T38 sweep the first build must pass "unedited" fails the candidates on a count bar, not on a leak. The bar is `good + failing >= 200`, and it sits exactly at the head's own count (100 failing points). Any change that takes an allocation out of the call's arena before the publish fails it (100 + 90 with the four candidates). The engine already has the seam the build needs: `apply.test_build_blocks_allocator`, with S6-T36 ruling 27's leak test and failing sweep.

**Before the merge.** Apply corrections K1 to K12 below. They touch only `docs/tasks/S6-T60.md`, so the stamp `d51d3c47…` does not move. Replace rulings 13 and 16 with the guards below (FB and SB), and amend ruling 12's last sentence (R2), so the record does not send a build the wrong way.

**What follows the merge, in order:**

1. The first build: c1+c2+c4+c8 on the blocks seam, with guards FB1 to FB8.
2. The second build: the no-tree parse, with guards SB1 to SB9, in a separate package.
3. c5 and c6, designed safely (they own their allocator by argument, with no module global), measured after build 2.
4. One decode in an open (engineering; P5).

## Findings

**R1 (high; run).** `.free_all` on the no-tree parse's per-element scratch arena gives every element's arena back to the page allocator. Each of the 80,000 elements then takes about three page-allocator calls.

- The scratch's backing is asked 90,060 times for 30,000 entries, against 64 with `.retain_capacity` and 24 for the head's tree parse.
- Measured, ReleaseFast, nine rounds interleaved:

  | entries | tree (head) | no-tree, `.retain_capacity` | no-tree, `.free_all` |
  | --- | --- | --- | --- |
  | 80,000 | 25.4 ms | 23.7 | 122.7 |
  | 160,000 | 50.6 | 46.7 | 256.2 |

- In the library, one open: 58.5 to 164.1 ms (48-byte paths) and 80.4 to 186.9 ms (110-byte paths).
- The refusal that `.retain_capacity` swallows is harmless. When the reset's one consolidating allocation is refused, the arena keeps its last node, `reset` returns `false`, and the next element allocates as it needs. The result is complete and correct (V6).
- **Do:** replace ruling 16 with SB2 and SB3: keep `.retain_capacity`, say in a comment why its `false` is ignored, and restate R1 (iii)'s expectation for scratch refusals. Add test RV3, which fails on a per-element backing allocation.

**R2 (medium; run).** The two planned builds reach 105.4 and 127.9 MiB, not 92.2 and 106.5. The Report's "both" is the patch with every candidate, c5 and c6 included (its rows `both+all:a:n` in `out/pb-w80000.jsonl`).

- Neither the Report nor the Validation measured the patch with c1+c2+c4+c8 only. My runs, update (a) with no handle, absolute peak MiB:

  | base | c1+c2+c4+c8 + no-tree | the same + c5 + c6 |
  | --- | --- | --- |
  | builder's `w80000` | 105.4 | 92.1 |
  | builder's `w80000p110` | 127.9 | 106.3 |
  | my 48-byte base | 101.5 | 88.2 |
  | my 110-byte base | 124.0 | 102.4 |

- **Do:**
  - Correct the words (K2, K3, K5, K7, K11, K12).
  - Ruling 12's last sentence becomes: "…and 0 MiB more than them at 110 without the no-tree parse; with it, 13 MiB more at 48-byte paths and 22 at 110 (the review)."
  - File c5 and c6 as a later task with a safe design (point 2).

**R3 (medium; run).** I ran the whole suite on a tree with a print in that sweep:

- the head: `good 100, failing 100, after a scratch file 84`;
- `SS_CAND=c1,c2,c4,c8`: `good 100, failing 90, after a scratch file 74`, which fails `good + failing >= 200`.

V2's failure is this bar. The sweep fails only the call's arena, so it cannot see a page-backed buffer leak at all.

**Do:**
- Take the four buffers from `buildBlocksAllocator()`, the existing seam (FB2).
- Extend S6-T36 ruling 27's (a) and (b) to an update that makes all four buffers (FB5).
- Route the seam through the sweep's own failing allocator, so its failure points count again (FB6).
- Ruling 13's "unedited" becomes "its assertions unedited, the seam added".

**R4 (low; run).** Commit 1's test catches the review's plant (P1) and a `pending` tree kept in the caller's allocator (P2). It misses:

- a tree kept for `unchunked` (P3): its `meta` has waiting entries only;
- a scratch never given back (P6, V4).

It catches a stray copy of every path (P4) and a list allocated twice over (P5) only because the arena's block size steps over its bound in this configuration. In my three-list configuration the same measure gives 1.619 times the result's bytes for the head and for P4 alike.

**Do:** with the no-tree build, tests RV1 (two measures, three lists) and RV2 (a counted page allocator under the scratch when the hook is unset). Table in point 6.

**R5 (low; read).** The Validation's V2 says c4's `defer allocator.free(heads)` "frees an arena block … a no-op". It does not. Under c4, `stateRefs` is given the page allocator, so the `defer` frees a page block on every way out. V2 also leaves its failing assertion unnamed; R3 names it. **Do:** K9, K10.

**R6 (low; run).** The Report's words:

- the patch alone "lowers a writing update by 4.8 MiB" (V5): inside the spread;
- "both" is not said to include c5 and c6;
- `.free_all` is called "one more allocation per element".

**Do:** K1 to K8.

**R7 (info; read and run).** Part C, one decode in an open, is engineering, not the maintainer's. What the open verifies of the file does not change (point 5). **Do:** build it last, binding the copy where the decode is made, not by pointer arithmetic (P5).

## Point 1: the measurement, re-measured

**My bases.** Built through `ss_apply_changes` by my own generator (`SCRATCH/s6t60r/drv/rgen.py`, `rbase.py`):

- root `orchard`; invented syllables, seed 6061;
- 1,700 read files of 800 to 3,400 bytes in 120 folders;
- 80,000 waiting entries in 1,300 folders;
- `keep_generations` 1; built with the head's ReleaseFast library.

| base | path bytes (min / mean / max) | MANIFEST | state | documents | lexical | file names | file-name lexical | profile | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `r48` | 45 / 48.0 / 51 | 9,188,584 | 9,981,359 | 3,642,456 | 1,748,076 | 106,046 | 28,881 | 277,064 | 69,748 |
| `r110` | 107 / 110.0 / 113 | 14,148,584 | 14,941,359 | 3,642,456 | 1,748,076 | 106,046 | 28,881 | 277,064 | 69,748 |

**How I measured:**

- On a Mac: ReleaseFast libraries of my own tree copies (the head's is `cmp`-equal to the committed macOS native), Zig 0.16.0.
- One new process per run, on a new `cp -c` clone.
- Footprint from `proc_pid_rusage` (v4): the lifetime maximum, and the interval maximum reset before each stage (`proc_reset_footprint_interval`). This gives each stage's own highest point in one process.
- The process at rest, library loaded: 13.6 MiB.
- My builds: `head`; `v17` (0.13.17, `7e9c6647`); `cand` (the builder's `mkcand.py` on the head, switched by `SS_CAND`); `nt2` (the builder's `mknotree.py` on top, my tree identical to the builder's `both` by `diff -r`, plus Part C behind `SS_PARTC` and the reset mode read once from `SS_FREEALL`).

**Update (a), one waiting entry becomes a read file, no handle held.** Absolute peak MiB, median (min to max):

| base | head | c1+c2+c4+c8 | no-tree | both (c1+c2+c4+c8 + no-tree) | the same + c5 + c6 | 0.13.17 | load, runs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| mine, 48 bytes | 130.0 (129.0 to 131.3) | 111.2 | 130.6 (129.4 to 131.9) | 101.5 | 88.2 | 220.5 | 4.0 to 5.4, 8 runs (0.13.17 and the c5/c6 column: 2.2 to 3.0 and 1.7 to 2.2, 3 runs) |
| mine, 110 bytes | 167.9 (167.4 to 169.1) | 125.4 | 167.9 | 123.9 | 102.4 | 267.9 | as above |
| builder's `w80000` (clone) | 132.0 (132.0 to 132.8) | 115.2 | 127.1 (127.1 to 132.5) | 105.4 | 92.1 | | 3.5 to 4.4, 3 runs, the builder's `udrive.py` |
| builder's `w80000p110` (clone) | 169.4 | 129.4 | 169.4 | 127.9 | 106.3 | | as above |
| Report (48 / 110) | 132.1 / 169.4 | 115.3 / 129.3 | 127.3 / no change | not measured | 92.2 / 106.5 (its "both") | 222.0 / 264.8 | |

**What this shows:**

- The Report's head, candidate and patch figures reproduce on its bases to 0.1 MiB.
- On mine they are 1 to 3 % lower, the same shape.
- The patch alone on `w80000` sits at 127.1 in two runs of three and 132.5 in the third, as V5 found. On my base it does nothing.
- Update times (8 runs, load 4.0 to 5.4): head 143.6 and 197.6 ms; candidates 145.4 and 195.9; no-tree 142.2 and 192.8; both 142.6 and 194.8. All equal within the spread.

**One open's own highest point.** MiB above the process at rest, and the open's time. Seven runs, load 3.0 to 3.3; the time medians are in the table.

| base | 0.13.17 | head | no-tree (`.retain_capacity`) | no-tree with `.free_all` | no-tree + one decode |
| --- | --- | --- | --- | --- | --- |
| mine, 48 bytes | 96.3 / 59.7 ms | 100.5 / 59.6 ms | **28.7** / 58.5 ms | 28.7 / **164.1 ms** | 28.7 / 49.3 ms |
| mine, 110 bytes | 105.7 / 81.6 ms | 114.7 / 82.0 ms | **38.2** / 80.4 ms | 38.2 / **186.9 ms** | 38.2 / 67.5 ms |
| Report (48 bytes) | 95.9 | 100.2 | 28.3 | | |

The bar of S6-T59's ruling 21 (one open's own peak not above 0.13.17's) is met: 28.7 against 96.3, and 38.2 against 105.7. The head is above 0.13.17 by 4.2 and 9.0 MiB, as S6-T59 measured.

I did not rebuild the instrumented tree. The per-stage readings in point 4 locate the highest point independently: with a handle held, the head's highest stage is the update, and with the candidates it is the next open.

## Point 2: the first build, c1+c2+c4+c8

**Each free against every later use**, read in `buildGeneration` (`apply.zig` 4411 to 4876), `stateRefs` and `incremental_state.encodePayload`:

| candidate | buffer | last reader | dead at the free? | every path | error paths as patched |
| --- | --- | --- | --- | --- | --- |
| c1 | `meta_without_profile` (only when `profile_encoded != null`) | `withProfileMeta` (copies it) | yes; `meta` is the new buffer | the same on a second root, a rebuild (`options.fresh`) and `buildDetached`. The kept update returns at `apply.zig` 1448, before `buildGeneration`. The prune runs after the publish | leaks if `withProfileMeta` fails |
| c2 | the payload of `encodeSectionRefs`, and `encodePayload`'s own string table and lists | `encodeBinaryV3` (copies it) | yes | as c1 | none: `defer`, and `encodePayload` frees its own on every way out |
| c4 | `state_refs` and `heads` | `encodeSectionRefs` / the `refs` loop | yes; the refs point at `retained` paths, which they do not own | as c1 | `heads`: none (`defer` on the page allocator, R5). `state_refs` leaks if the state encode fails |
| c8 | `pending`, `unchunked` | `writeMetaPending` (the only readers; `grep` in the function) | yes; the entries' strings are not owned | as c1 | leaks on every `try` between the first append (4506) and the free after `meta`: the chunk loop, the lexical build, the encoders, the profile |

All four are dead where they are freed, on every path that reaches the free. The scratch patches' only faults are their error paths (V2) and the global hook shape. Their saving at 80,000 entries: 130.0 to 111.2 and 167.9 to 125.4 MiB (mine); 132.0 to 115.2 and 169.4 to 129.4 (the builder's bases). The time does not move.

**c5 and c6 (V1).** They are worth a safe design, after the no-tree parse and not before:

| update (a) peak MiB | without the no-tree parse | with it |
| --- | --- | --- |
| c1+c2+c4+c8, mine 48 / 110 | 111.2 / 125.3 | 101.5 / 124.0 |
| + c5 | | 91.2 / 113.7 |
| + c6 | | 91.3 / 109.0 |
| + c5 + c6 | 111.2 / 125.4 | 88.2 / 102.4 |
| with a handle held, c1+c2+c4+c8 + no-tree → + c5 + c6 | | 124.1 → 110.7 / 155.9 → 134.4 |

Without the no-tree parse the tree phase is the highest point, so freeing the previous state's files and lists does not lower it. With the parse in, it does: 13 MiB at 48-byte paths, 22 at 110.

A safe design is not the scratch's:

- the decoded state carries the allocator its `files` came from;
- `parseMeta` takes the lists' allocator as an argument;
- `applyParsed` frees both after the keep block on the paths where it made them, and on every error path;
- no module global.

Measure it as its own task.

### The first build's guards (rulings the build task can lift)

- **FB1. Scope.** Only the four buffers of c1, c2, c4 and c8, written anew, not copied from the scratch patches. No c3 (it saves nothing), no c5 or c6, no change to `parseMeta`. Every published byte equal to the head's.
- **FB2. The allocator: the existing seam, by argument.**
  - Each buffer is taken from `buildBlocksAllocator()`: in a release build the page allocator, chosen at compile time; in a test build `apply.test_build_blocks_allocator`, S6-T36 ruling 27.
  - `stateRefs` takes that allocator as an argument.
  - `incremental_state` gets `encodeSectionRefsScratch(allocator, scratch, state, refs)`, the payload in `scratch` and the section in `allocator`. `encodeSectionRefs(allocator, state, refs)` stays as `encodeSectionRefsScratch(allocator, allocator, state, refs)` for its three test callers.
  - No new module global, no environment, nothing set at run time.
- **FB3. Where each free goes:**
  - **c8.** Declare the lists, then at once `errdefer pending.deinit(blocks);` and `errdefer unchunked.deinit(blocks);`. Every append takes `blocks`. Right after `meta` is made: `pending.deinit(blocks); pending = .empty;` and the same for `unchunked`, so the `errdefer`s are no-ops after it.
  - **c1.** `const meta = if (profile_encoded) |bytes| blk: { const first = try manifest.writeMetaPending(blocks, …); defer blocks.free(first); break :blk try manifest.withProfileMeta(allocator, first, …); } else try manifest.writeMetaPending(allocator, …);` The `defer` frees `first` when the block is left, on success and on error alike. **Not** a `defer` at function scope: that would keep it to the end of the write, which is the fault FB4 must catch.
  - **c4.** In `stateRefs`: `heads` from `blocks` with `defer blocks.free(heads)`; `refs` from `blocks` with `errdefer blocks.free(refs)`. At the call site: `const state_encoded = blk: { const refs = if (source_encoded) |b| try stateRefs(blocks, b, …) else &.{}; defer if (source_encoded != null) blocks.free(refs); break :blk try incremental_state.encodeSectionRefsScratch(allocator, blocks, …, refs); };`
  - **c2.** In `encodeSectionRefsScratch`: `const payload = try encodeBinaryRefs(scratch, state, refs); defer scratch.free(payload); return state_section.encodeBinaryV3(allocator, payload);`
- **FB4. Test "the four write buffers are given back before the manifest is bound".**
  - Add one test hook, `apply.test_at_manifest_bind: ?*const fn () void`, a comptime `builtin.is_test` branch called just before `manifest_buffer` is allocated: the write's highest point.
  - The test is an update over a folder with waiting entries, an empty file (an `unchunked` entry), a root that retains its source (c4) and the profile on (c1), with `BlockSeams` set to S6-T36's `Tally`.
  - It asserts that `tally.live` read in the hook is 0. Before writing that assertion, show the head's reading in the Report: expected 0, since `build_arena`, `token_arena` and the interner are released by then. Not measured by me.
  - It asserts that each of the four buffers was made, by a test-only counter per buffer (the pattern of `write_scratch.test_files_made`), and that `tally.live` is 0 after the call.
  - **Plants that must fail it:** c8's free moved to a function-scope `defer`; c1's free removed; c4's `refs` freed after `manifest_bind`.
- **FB5. Test "each allocation in the blocks of such an update fails in turn".**
  - S6-T36 ruling 27 (b)'s loop over a `FailingAllocator` on the seam, under a `DebugAllocator`, on the same update as FB4. Every outcome is `OutOfMemory`, nothing is left live, and `checked.deinit() == .ok`.
  - **Plants that must fail it:** c8's two `errdefer`s removed; c1's block `defer` removed.
  - The same for (a)'s refused build: a refusal after the lists are made, as `refusedBatch` does, with a waiting entry in the batch.
- **FB6. The S6-T38 sweep (`write_scratch_test`, rulings 10 and 16).**
  - Set `apply.test_build_blocks_allocator` (with `lexical_segment.test_encoder_lists_allocator`, as `BlockSeams` does) to the attempt's own `failing_allocator.allocator()`, so that every allocation of the write is a failure point.
  - Print `good`, `failing` and `failed_with_scratch`.
  - Leave every assertion as it is. The bar `>= 200` then holds with a margin, where at the head it holds at exactly 200.
- **FB7. Bytes and figures.**
  - Bytes: the Validation's six kinds and 36-step sequences give 0 differences against the head. Add a base with profile off (c1's other branch) and one with no retaining root (c4's other branch).
  - Update (a) at 80,000 waiting entries, 48 and 110 bytes, no handle and a handle held: at most the scratch patch's figure plus 2 %. On my bases that is 111.2 and 125.4, so at most 113.4 and 127.9.
  - The update's time not above the head's by more than 3 %, over 8 interleaved rounds.
  - Every Zig, C ABI, Python and Dart suite green.
- **FB8. A package of its own** (0.13.19), with an app pin. Hosts that write gain 17 to 42 MiB at the write's highest point (one waiting entry becomes a read file, 80,000 entries, a Mac).

## Point 3: the no-tree parse

**Read against `std.json`** (Zig 0.16.0, `static.zig`, `dynamic.zig`, `Scanner.zig`). The head parses with `parseFromSliceLeaky(Envelope, …, .{ .ignore_unknown_fields = true })`. That resolves to `max_value_len = meta.len` and `allocate = .alloc_if_needed`, the options the patch passes.

| point | the head (tree) | the patch | same? |
| --- | --- | --- | --- |
| a known top-level key given twice | struct parse, `duplicate_field_behavior = .@"error"` → `DuplicateField` → `InvalidMeta`, whatever the values, `null` included | `seen[k]` refuses the second, `null` included | yes |
| an unknown top-level key, given twice or deeply nested | `skipValue`, no check | `skipValue` | yes |
| a key given twice inside a value | `Value.jsonParse` → `getOrPut` → `DuplicateField` (default options) | the same function on each element and small field | yes |
| an escaped key (`"pend\u0069ng"`) | decoded before the match | `nextAllocMax(.alloc_if_needed)` decodes it | yes |
| numbers | `Value.parseFromNumberSlice`: integer if it looks like one and fits `i64`, else `number_string` or `float`; `-0` is a float | the same function, per element | yes |
| strings: escapes, surrogates, invalid UTF-8, control bytes | the scanner refuses or decodes | the same scanner | yes |
| `null` | `?Value` null is absent; a `Value` `.null` field is refused by the checks | `null` for a list or `readable` is absent; the small fields are read as `Value` | yes |
| trailing bytes | `try scanner.next()` returns `SyntaxError` before the `assert(.end_of_document)` | explicit `end_of_document` check | yes |
| a cut document | `UnexpectedEndOfInput` | the same | yes |
| nesting depth | no limit but memory (the scanner's bit stack, `Value`'s explicit stack) | the same, per element | yes |
| document size | `max_value_len = meta.len` | `meta.len` | yes |
| the order of refusals | every refusal is `InvalidMeta` (or `OutOfMemory`), so an earlier refusal in the stream changes nothing | | yes |

**The differential campaign.** My own driver (`SCRATCH/s6t60r/drv/rdiff5.zig`):

- the head's parse kept as `parseMetaTree`;
- a reflection walk compares every field of `Meta`;
- the scratch of both parses is a counting allocator that fills freed memory with 0xAA. After every parse it must hold nothing, and a result that pointed into the freed scratch would read the fill;
- ReleaseSafe, Zig 0.16.0.

The inputs are of my own kinds, not the builder's or the Validation's byte mutations of seed metas:

- **Hand-made (114), aimed at the points above:** a key twice at the top level (both lists, a list then `null`, `null` then a list, `readable`, an unknown key) and inside an element, an unknown object, a `readable` object; escaped keys at both levels; near names; unknown fields of every shape; 13 kinds of `size` (`1.0`, `1e3`, `-1`, `-0`, `0`, `007`, `2^63 - 1`, `2^63`, `2^64 - 1`, beyond, a string, `true`, `null`, `[]`); surrogates lone, paired and doubled; `\u0000`; raw control bytes; overlong, CESU, out-of-range and `FF` bytes; empty strings; `null` and wrong types in each position; a trailing and a leading comma; 27 top-level shapes; nesting of 1,000 and 100,000 levels in an unknown key, inside an element, at the top and in `readable`; an 8 MiB path; a 300,000-entry list.
- **Every cut** of an 817-byte meta with all three lists, escapes, labels and a profile binding, alone and closed by `]}`, `}]}` and `"}]}` (3,269).
- **240,000 generated metas**, seed `0x2A5E0B5E`. A structure-aware generator: random field order; fields left out; keys given twice; escaped and near-name keys; values of the wrong type; deep unknown values; random escapes, UTF-8 (valid and not) and numbers from 37 edge literals; invalid white space. One input in three then gets a token-level mutation of my own kinds: a cut at a byte, a structural character removed or doubled, the whole wrapped, bytes before or after it, a colon and a comma traded, a closing bracket of the other kind.

| inputs | parsed by both, field-equal | refused by both | differences | scratch left non-empty |
| --- | --- | --- | --- | --- |
| hand-made 114 | 38 | 76 | 0 | 0 |
| cuts 3,269 | 81 | 3,188 | 0 | 0 |
| generated 160,000 | 55,499 | 104,501 | 0 | 0 |
| generated and mutated 80,000 | 2,929 | 77,071 | 0 | 0 |
| **243,383** | **58,547** | **184,836** | **0** | **0** |

**The campaign can see a difference.** I ran 40,000 generated inputs against two plants in a copy of the patch:

- `readable` given twice allowed: 27 differences (1 hand-made, 26 generated);
- an integral float `size` accepted: 28 differences (3 hand-made, 25 generated).

**Memory layout.**

- Every string of the result is a `dupe` into the caller's allocator: chunkers, roots, labels, entries, `reason`, `readable`.
- Each list is allocated exactly in the caller's allocator and copied out of `collected`, which lives on the scratch's backing and is freed by `defer`.
- Nothing points into `small` or the per-element arena. The poisoned scratch would have shown it, in 243,383 inputs.
- The patch's `lists_allocator` (c6's global) must not survive into the build (SB1).

**The scratch on every path.**

- Hook set: R1 (iii)'s sweep sees it.
- Hook unset: nothing sees a leak today (V4, P6). RV2 does: a counted page allocator under the scratch in test builds when the hook is unset. It passes on the head and on the patch, and fails on P6 ("expected 80636608").
- `.free_all` (V6): R1 above.

### The second build's guards (rulings the build task can lift)

- **SB1. The parse.**
  - Written anew from the scratch patch's design: the top level by `std.json.Scanner` over the complete input; `manifest_meta`, `chunkers`, `roots`, `source_section_version` and `readable` as small `Value`s checked by the head's code; each element of the three lists as one `Value` in a per-element arena, checked by one shared per-element function (`parseFileList`'s body, not a copy of it).
  - The options `.{ .ignore_unknown_fields = true, .max_value_len = meta.len, .allocate = .alloc_if_needed }`.
  - A known key given twice refused, `null` included.
  - An explicit `end_of_document`.
  - No `lists_allocator` and no other module global.
- **SB2. The per-element arena** is reset with `.retain_capacity`, and its `false` return is ignored with a comment: the arena keeps its last node and the result is unaffected. **Not `.free_all`** (R1).
- **SB3. R1 (iii) restated** (the one test edit). A refusal of a scratch allocation ends in `OutOfMemory` or in the fixture's exact result (`expectSame`), with the scratch empty either way, and at least one refusal of the sweep ends in `OutOfMemory`. The result-side sweep and the `InvalidMeta` cases stay as they are.
- **SB4. The identity test in the suite.**
  - A test-only copy of the head's tree parse in a `_test.zig` file.
  - A fixed corpus: the hand-made inputs above, every cut of one meta, and 5,000 generated metas from a fixed seed.
  - Both parses compared by a reflection walk over `Meta`, refusals compared too.
  - Plant: a key given twice allowed for `readable` must fail it.
- **SB5. RV1** (extends commit 1's test). Hook unset; a meta of 20,000 waiting entries, 5,000 unchunked and 5,000 skipped ones with labels and reasons; two measures:
  - an arena over `Counting`: live at most twice the result's bytes plus 64 KiB;
  - `Counting` over an arena, the bytes the parse asks for: at most the result's bytes plus 64 KiB.

  Measured: the head 1.619 and 1.0000 times the result's 3,705,021 bytes; the no-tree parse 1.121 and 1.0000. Plants P1 to P5 must fail it.
- **SB6. RV2 (V4).**
  - In test builds, `scratchBacking()` returns a counted page allocator when the hook is unset: an atomic `test_page_live`, forwarding to the page allocator. A release build is unchanged, chosen at compile time.
  - The test parses the 20,000-entry meta and a cut of it, and requires `test_page_live` back at its value before each parse.
  - Plant P6 must fail it.
- **SB7. RV3.** The scratch's backing is asked fewer than 1,000 times for 30,000 entries: 24 for the head, 64 for the no-tree parse, 90,060 with `.free_all`. A per-element backing allocation must fail it.
- **SB8. Bars**, on a Mac, at 80,000 entries:
  - one open's own peak not above 0.13.17's at 48, 110 and 240-byte paths;
  - the parse's time not above the tree's (23.7 against 25.4 ms);
  - an open not longer than the head's (58.5 against 59.6 ms);
  - update (a)'s highest point not above the build-1 head's, with and without a handle;
  - R1 (iv)'s threads unchanged.
- **SB9. A package of its own**, after build 1.

## Point 4: the order, with the host's cycle

The cycle: a host holds handle `h0`, sends update (a) with `h0` held, opens `h1` with `h0` still held, then closes `h0`.

- My bases, five rounds interleaved, load 4.7 to 5.4.
- Each stage's own highest point from the interval maximum: MiB above the process at rest (13.6).
- The cycle's time is the sum of the three stages' medians.

| build | 48 bytes: open `h0`, update held, open `h1` held → **cycle's highest**, time | 110 bytes: the same |
| --- | --- | --- |
| head (0.13.18) | 100.5, 139.3, 123.1 → **139.3** (absolute 153.0), 254 ms | 114.7, 186.7, 146.7 → **186.7** (200.4), 345 ms |
| candidates first (c1+c2+c4+c8) | 100.5, 120.1, 123.1 → **123.1** (136.7), 253 ms | 114.7, 143.7, 146.7 → **146.7** (160.4), 346 ms |
| no-tree parse first | 28.7, 139.9, 51.2 → **139.9** (153.5), 247 ms | 38.2, 186.8, 70.2 → **186.8** (200.4), 340 ms |
| both | 28.7, 110.4, 51.3 → **110.4** (124.1), 247 ms | 38.2, 142.3, 70.2 → **142.3** (155.9), 342 ms |
| both + c5 + c6 (later, safe design) | 28.7, 97.0, 51.2 → **97.0** (110.7), 250 ms | 38.2, 120.8, 70.2 → **120.8** (134.4), 351 ms |

**On a phone the cycle's highest point is what ends a process.**

- The candidates first lower it by 16 and 40 MiB.
- The no-tree parse first lowers it by nothing, because the held update stays the highest stage.
- The parse first saves 6 ms of 254 and 5 of 345, about 2 %: the time of the two opens.

**The order of ruling 17 stands.**

**Two packages, not one:**

- Build 1's risk is in the bytes it publishes and in its error paths. Its tests are FB4 to FB7, and an app gains only in writes.
- Build 2's risk is in which metas every open and every update accepts. That is an identity risk for every host and every old index, and its tests are SB3 to SB7.
- Either one could be found wrong after a phone install. Two packages keep each one bisectable.

## Point 5: one decode in an open (Part C)

**What the second decode checks.** `loadEngine` reads `MANIFEST` once, through the handle whose `stat` sized the buffer (S6-T13). It decodes and checksums those bytes, which also checks the ids, counts and safe file names (`docs/publication-recovery.md`, step 2). It sizes the block from the counts, copies the bytes into the block, and decodes the copy again.

**What removing it leaves unchecked.** The second decode sees only a `@memcpy` of bytes the first decode already checked.

- A `MANIFEST` damaged between the two decodes cannot be: there is one read.
- A writer racing the reader is handled by the one read through the handle, and by the publish's replacing rename.
- The Validation's ten damaged files gave the same outcomes with and without it.

What it would guard is memory changed inside the process between a copy and a decode, which no document promises. **It is engineering.** What the open verifies of the file does not change. If the maintainer wants the open to re-verify what it keeps in memory, that is his to say, and I name it here only for completeness.

**Re-measured once** (seven runs, load 3.0 to 3.3; patch on the no-tree tree):

| base | open without / with one decode | the peak |
| --- | --- | --- |
| mine, 48 bytes | 58.5 / 49.3 ms (9.2 saved) | 28.7 both |
| mine, 110 bytes | 80.4 / 67.5 ms (12.9 saved) | 38.2 both |

The Report has 8.4 of 53 ms (48 bytes) and 23 of 117 (240 bytes).

**Design for its build.** Not the scratch's pointer arithmetic on every `[]const u8` of a decoded `Manifest` (V3). Either:

- **(a)** a function in `manifest.zig` that re-binds a decoded `Manifest` to a copy of its bytes. Its owner knows which fields point into the bytes. Test it with a reflection walk asserting that every non-empty slice of a decoded `Manifest` lies inside its bytes, for v1, v2 and v2 with file-name, state, profile and source bindings. Or
- **(b)** keep the read buffer as the engine's manifest bytes: no copy, the engine frees it at `close`.

Tests:

- the Validation's damaged-file cases and its answer hashes;
- the other callers of `loadEngine` (`loadEngineMemory`, `openSource`) left decoding as before, or covered by the same tests;
- the doc comment of `loadEngine` updated.

## Point 6: commit 1's test

**It asserts what R1 asked:**

- the hook unset;
- 20,000 waiting entries;
- an arena over `Counting`;
- live bytes at most twice the result's own plus 64 KiB.

**It runs on GitHub.** It is in `meta_release_test.zig`, which `core.zig` imports, so the `core` step runs it:

- in the engine job, Debug;
- in `native-linux-release`, ReleaseFast.

`check_test_counts.py --log` on my whole-suite log: `OK (6 steps, 846 tests…)`. On a Mac it passes in Debug and in ReleaseFast (both `837/846`, 9 skipped).

**Plants of my own** (`SCRATCH/s6t60r/drv/mkplants.py`, switched by `RV_PLANT` in a test build). Commit 1's test is run verbatim under another name with the proposed tests, `zig test` of one file:

| plant | commit 1's test | RV1 (two measures, three lists) | RV2 (scratch given back, hook unset) |
| --- | --- | --- | --- |
| none (head) | pass | pass (1.619 / 1.0000 × the result) | pass |
| P1 the review's: the scratch arena over the caller's allocator when unset | **fails** | **fails** (29.47 ×) | pass |
| P2 a `pending` tree kept in the caller's allocator | **fails** | **fails** (7.78 / 4.85 ×) | pass |
| P3 an `unchunked` tree kept | **passes (not caught)** | **fails** (2.95 / 1.98 ×) | pass |
| P4 a stray copy of every path | fails (by the arena's block step) | **fails** (asked 1.227 ×; the arena measure 1.619 ×, as the head) | pass |
| P5 each list allocated twice over | fails | **fails** (3.56 / 1.65 ×) | pass |
| P6 the scratch never given back when unset (V4) | **passes (not caught)** | pass | **fails** |

**The bound** (twice plus 64 KiB) catches a whole tree, about 1.1 KB an entry. A partial regression inside the result passes or fails by where the arena's block steps fall. The tighter measure (the bytes asked) has no such steps. A tree kept for one list is caught only if the test's meta has entries in that list. Hence SB5 and SB6, owed with build 2. Commit 1's test stays.

## Point 7: corrections (old text / new text; each old text occurs once in `docs/tasks/S6-T60.md`)

**K1** (V5)
- old: `(65 ms each, unchanged). The patch alone lowers a writing update by 4.8 MiB at w80000`
- new: `(65 ms each, unchanged). The patch alone lowers a writing update by nothing outside the spread at w80000 (127.3 in two runs of three, 132.8 in the third; nothing on the Validation's 48-byte base)`

**K2**
- old: `` `work` tables 39.5 + arena 40): "both" is 92.2 (-39.9) at w80000 and 106.5 (-62.9) at ``
- new: `` `work` tables 39.5 + arena 40): "both" (the patch with every candidate, c5 and c6 included) is 92.2 (-39.9) at w80000 and 106.5 (-62.9) at ``

**K3** (the ordered table, row 3)
- old: `| 3 | no-tree parse | 132.1 to 127.3 alone; to 92.2 with 1 and 2 | no change alone; 106.5 with 1 and 2 |`
- new: `| 3 | no-tree parse | 132.1 to 127.3 alone (inside the spread, Validation V5); to 105.4 with 1 only (the review); to 92.2 with 1 and 2 | no change alone; 127.9 with 1 only (the review); 106.5 with 1 and 2 |`

**K4** (row 2)
- old: `| 2 | c5+c6 (previous state`
- new: `| 2 | c5+c6, memory-unsafe as patched (Validation V1; rulings 12 and 17: not built as patched) (previous state`

**K5**
- old: `lowers the highest point further once the write end is lowered), then 4.`
- new: `lowers the highest point further once the write end is lowered: with 1 only, to 105.4 at w80000 and 127.9 at w80000p110 by the review's runs), then 4.`

**K6**
- old: `there (one more allocation per element) or change that test's expectation to "the result is`
- new: `there (measured by the review: the parse 23.7 to 122.7 ms and one open 58.5 to 164.1 ms at 80,000 entries; not to be used) or change that test's expectation to "the result is`

**K7**
- old: `at both lengths. Time: unchanged within noise (127 to 136 ms).`
- new: `at both lengths without the no-tree parse (with it, c5 and c6 take 13 MiB more at 48 bytes and 22 at 110: the review). Time: unchanged within noise (127 to 136 ms).`

**K8** (V6's advice)
- old: `` Do: use `.free_all` (the suite then equals the head ``
- new: `` Do (the review measured `.free_all` at about 100 ms more per parse at 80,000 entries and replaces this advice): use `.free_all` (the suite then equals the head ``

**K9** (V2)
- old: `` (`TestUnexpectedResult`; the trace does not name the line). That test sweeps a `FailingAllocator` ``
- new: `` (`TestUnexpectedResult`; the trace does not name the line; the review found it is `good + failing >= 200`: 100 + 90 with the candidates, 100 + 100 at the head). That test sweeps a `FailingAllocator` ``

**K10** (V2, `heads`)
- old: `frees an arena block that is probably not the last one (then a no-op that saves nothing)`
- new: ``frees a page block (under c4 `stateRefs` is given the page allocator; the review read it), on every way out``

**K11** (point 8 of the Validation)
- old: `97.2 / 120.9 both):`
- new: `97.2 / 120.9 both, the patch with every candidate, c5 and c6 included; with c1+c2+c4+c8 only the review measures 110.4 / 142.3 on its own bases):`

**K12**
- old: `| both | 97.2, 50.0, 97.2, 147.2 |`
- new: `| both (c5 and c6 included) | 97.2, 50.0, 97.2, 147.2 |`

Also correct the table row of the Validation's point 4:
- old: `` the `defer free(heads)` is probably a no-op on an arena (V2) ``
- new: `` the `defer free(heads)` frees a page block (the review) ``

**Rulings to replace (the orchestrator's text):**

- Ruling 12's last sentence: see R2.
- Ruling 13: FB2 to FB6.
- Ruling 16: SB2 and SB3.

Every other sentence I checked against my runs or the code holds:

- the base sizes against the folders;
- the open table;
- c3's no-op;
- the identity campaigns' counts;
- Part C's figures;
- V3, V4, V6's facts and V7.

## Point 8: hygiene

| check | result |
| --- | --- |
| trailers, `2a9556ac..4bd21376` (5 commits) | exactly one `Co-Authored-By:` each, no other trailer |
| files changed since `3b09e16c` | `docs/tasks/S6-T60.md`, `zig/src/core/meta_release_test.zig` only |
| stamp | `source_digest.py` = `native/SOURCE-SHA256` = `d51d3c476275a8a18358ddf5d4967ff3f589e2bd6865c38c963d10d61e09595b`; `tests.test_native_freshness` OK |
| checkers | `check_no_home_paths` silent; `check_requirements` OK; `check_layers` OK (91 files hold 846 tests); `git diff --check` clean |
| home paths, device or person names in the diff | none found (`grep` for scratch roots, home folders, device words) |
| whole Zig suite at `4bd21376`, Debug and ReleaseFast | `17/17 steps succeeded; 837/846 tests passed (9 skipped)` both; the two `failed command:` lines as on `main` (V7) |
| the macOS library | my ReleaseFast build of the head is `cmp`-equal to the committed native |
| GitHub | not read (no network); by the workflow file, the new test runs in two jobs (point 6) |

## What I ran

All in `SCRATCH/s6t60r`, through the gate, one at a time, on a Mac.

- **Trees:** tree copies by `git archive` of the head and of `7e9c6647`. The builder's `mkcand.py` and `mknotree.py`, copied, applied to my own copies. My `mkpartc.py`, `mkfreeall2.py` and `mkplants.py`. Each tree with its own Zig cache.
- **Bases:** my two (`rbase.py`), and clones of the builder's `w80000` and `w80000p110`.
- **Measurements, with their loads:**
  - `rcycle.py` and `rruns.py`: updates, opens and the cycle; sets `m1` (load 2.2 to 3.0), `m2` (1.7 to 2.2), `m3open` (3.0 to 3.3), `m4time` (4.0 to 5.4), `m5cycle` (4.7 to 5.4);
  - `rbruns.py`: the builder's bases (3.5 to 4.4);
  - `rbench.zig`: the parse's time (about 2.2).
- **The differential campaign:** `rdiff5.zig`, and its two plants.
- **The tests the review proposes:** `rv_tests2.zig`, on the head, the plants and the no-tree tree in both reset modes.
- **Whole Zig suites:** the head in Debug and ReleaseFast; the head and `SS_CAND=c1,c2,c4,c8`, each with a print in the S6-T38 sweep.
- **Results:** in `out/` and `res/`.

## What I did not do

- No phone and no other device. Every figure is a Mac's.
- No instrumented per-allocation ledger (the Report's ruling 5 table). The per-stage interval maxima are my check of where the peak is.
- No 240-byte or 160,000-entry base of my own.
- The first build's FB4 hook reading at the head was not run. Its expected 0 is by reading.
- No whole suite on plants P1 to P6. They were run against commit 1's test and the proposed tests only.
- No C ABI, Python or Dart suite: nothing they build changed.
- No answers compared for Part C (the Validation did).
- GitHub's runs of the branch not read.
- I deleted nothing.
