# ADR 0008 · How the library is built: the machine outliner and the read path

**Status:** Accepted, 4 Dec 2026: candidate F (the Decision below). Proposed as the decision note of [S6-T29](../tasks/S6-T29.md), Part 1, 3 Dec 2026, corrected and re-stated in
rework 1 (Part A, untimed; Part B, the route's own timing, 3 Dec, 18:17 to 18:35), and corrected in rework 2
(untimed: wording, and the suites on F's binaries). The choice was the maintainer's. In Part 1 nothing that
shipped changed (Part 2 made F what ships: the Decision below):
- the committed natives, `zig/build.zig`'s defaults, `tool/build_native.sh`, the contracts and the timing rule were
  as on `main` (`28592b6`);
- every candidate was built in a scratch `git archive`, and its changes are kept as patches in
  [`scripts/prototypes/s6t29/`](../../scripts/prototypes/s6t29/);
- the evidence is in [`docs/evidence/s6-t29/`](../evidence/s6-t29/).

How each claim is known:
- *shown*: a build or a run, untimed;
- *measured*: S6-T29's timed sets, taken on 3 Dec 2026, 16:06 to 17:06, behind S6-T14's gate (600 gates
  passed, none refused, no sleep in the window);
- *argued*: reasoned, not run.

## Decision (4 Dec 2026)

**The maintainer's words:** "go with the speed-optimised build". That is **F**: the whole library ReleaseFast,
stripped. Its cost was put to him with the choice: each native about 0.75 to 0.82 MB larger.

What it changed ([S6-T29](../tasks/S6-T29.md), Part 2):
- `zig/build.zig` strips the library, `searchd` and `fastmem` under ReleaseFast (`f.patch`, as Part 1 built it), and
  `tool/build_native.sh` builds ReleaseFast. No engine, contract, format, C ABI, Dart API or answer changed.
- The three natives were rebuilt; each is byte for byte Part 1's F build of `28592b6`: macOS 2,012,824 B, Android
  2,042,152 B, iOS framework binary 1,989,984 B (+769,584, +820,192 and +749,000 B). Dart 0.13.1; contracts 2.11.0.
- The release suites, CI's release job and the guard loops run ReleaseFast; ReleaseSmall is no longer run by default
  ([`ROLES.md`](../process/ROLES.md)). Builds under the timing rule are made ReleaseFast from this task.
- `tests/test_query_latency.py`'s `MAX_GROWTH` went from 9.0 to 12.0 (section 7's "If F"; the runs and margin are
  beside the constant); in rework 1, 6 Dec, `benico` and `hybrid retrieval` got their own growth bounds, 3.0 and 7.0, which the
  shipped and unfixed code's runs separate widely; the 2 ms bound at 10k separates all four queries).

**Not adopted:** nothing in section 6. Proposals A, B and C stay proposals: the maintainer chose the build, not a
change to the rule. The recommendation below (section 4) stays as it was written for the choice.

**F's own A/A** (section 8): taken in Part 2 on 6 Dec 2026 (set AF, runs 91 to 95, 09:35 to 09:41, 75 gates passed and
none refused, no sleep inside). **0, 0 and 0 false fails of 166** in its three arrangements, so no cell repeats, and
every variant answered alike. In F the rule's noise, measured on identical bytes, is as low as O's and below S's 1, 2
and 0. **Below the threshold it is not quiet:** in one arrangement a byte-identical build (Faa1, the head) was above every other variant in 3 or more of 5 runs on 22 of the 55 timing-10k cells, by +0.0 to +4.9 % against `main`, every one under the threshold T. Band excursions (tabulated, never failing), prose / tamil /
timing: 0 / 2 / 22, 3 / 1 / 0 and 1 / 0 / 0 in the three arrangements.

## 1. The question

The library ships ReleaseSmall. In that mode LLVM's machine outliner moves repeated instruction sequences into
shared `OUTLINED_FUNCTION_*` bodies. Its choices are global: a change anywhere in the build moves them in
read-path functions the change never touched.

S6-T28's feature failed the timing rule on 43 of 166 cells, and on 6 after its rework. Two code-size controls do
not reproduce the effect. This note asks two questions: how should the library be built, and what should the rule
ask?

## 2. The candidates (shown)

Each is a way of building the same sources. All were built for three trees:
- A = `1046936`, before S6-T28;
- B = `bf54bd3`, S6-T28 before its rework;
- C = `28592b6`, `main`.

| | How | What it takes |
| --- | --- | --- |
| **S** | ReleaseSmall, as today | nothing |
| **F** | the whole library ReleaseFast | `-Doptimize=ReleaseFast` and strip. Unstripped, the iOS link fails: `std.debug` pulls in an undefined `__dyld_get_image_header_containing_address` |
| **M** | the read path's 28 files ReleaseFast, the rest ReleaseSmall | each read-path core file its own Zig module; the root and `operations` ReleaseFast too, because standard-library code takes the root module's mode (`std-mode-probe.txt`) |
| **O** | ReleaseSmall with the outliner off | Zig's bitcode compiled again by Zig's own clang through LLVM's Oz pipeline with `-mno-outline`, then linked as before (`o.patch`) |
| *Sr* | *not a candidate:* O's route with the outliner left on | `o.patch` with O's flags less `-mno-outline`. Built to tell the route's effect from the outliner's (rework 1, V3) |

O is two changes at once: the bitcode route, and the outliner off. Sr has the first without the second. Rework 1's
Part B timed Sr beside S and O ([`orders-rework1.txt`](../../scripts/prototypes/s6t29/orders-rework1.txt),
[`timing-rework1/`](../evidence/s6-t29/timing-rework1/)): O's speed-up and its writer cost are both the outliner
being off; the route alone is no faster than S (section 4).

Ways tried to turn the outliner off that Zig 0.16 refuses (`outliner-probe.txt`):
- `-mllvm -enable-machine-outliner=never`, `-mno-outline` and `-fno-outline`;
- a CPU feature (none exists);
- `@setOptimizeMode` (not a builtin);
- link-time optimization on Mach-O ("LTO requires using LLD").

All candidates agree on what they produce (shown, `answers.txt`, `prepare-check.txt`):
- every answer is the same in every mode and tree;
- every index file of a tree is byte for byte the same whichever mode's `searchd` writes it.

## 3. The candidates in one table

The size row is for 28592b6's natives against the committed ones. The speed row is 28592b6 in the mode against
28592b6 as committed: the median d% per cell group, over corpora, across 166 cells.

| | S (today) | F | M | O | *Sr (route only; C only)* |
| --- | --- | --- | --- | --- | --- |
| macOS dylib | 1,243,240 B | +769,584 | +751,648 | −1,040 | 0 |
| iOS framework binary | 1,240,984 B | **+749,000** | +714,760 | −3,056 | not built |
| Android `.so` | 1,221,960 B | **+820,192** | +793,824 | +22,832 | not built |
| zipped iOS / Android: deflate size, *argued* to be what a download grows by, not measured | 631,976 / 663,229 B | +295,075 / +312,348 | +290,032 / +307,476 | −32,470 / −29,375 | not built |
| `__text` (macOS) | 768,016 B | +867,152 | +830,828 | **+112,636 (+14.7 %)** | +4,300 |
| outlined functions (A/B/C) | 2,662 / 3,066 / 2,944 | 0 | 378 / 507 / 384 (outside the read path) | 20 / 23 / 23 | — / — / 2,944 |
| read-path functions whose code differs from A: B / C | **142 / 117** | 16 / 16 | 20 / 16 | 15 / 15 | not built for A, B |
| read-path functions whose code differs from S (C) | — | — | — | — | **219 of 632** |
| never-run code alone: cells slower by T, worst control / `main2` (rework 1, V2) | 19 / 1 (S6-T28's `ci`, `main2`) | 3 / 1 | 8 / 0 | **21** / 6 | not measured |
| speed vs S: faster / within / slower cells | — | 96 / 70 / 0 | 95 / 71 / 0 | 66 / 100 / 0 (set R: 67 / 99 / 0) | 5 / 150 / **11** |
| opens vs S | — | −32.0 to −37.3 % | −32.8 to −37.9 % | −1.0 to −2.3 % | −0.2 to +1.4 % |
| warm queries and finds vs S (group medians) | — | −24.8 to −62.3 % | −26.6 to −60.4 % | −5.3 to −24.7 % | −1.4 to **+4.6 %** |
| writer, full build vs S | — | −22.5 to −38.6 % | −22.8 to −39.5 % | **+3.1 to +4.5 %** (set WR: +3.5 to +5.3 %) | −0.9 to +0.3 % |
| writer, one-file update vs S | — | −7.2 to −13.2 % | −10.0 to −12.5 % | −0.4 to −5.4 % | +0.3 to +4.4 % |
| the rule on the pair, B / C vs A (of 166) | **43 / 6** (S6-T28) | 0 / 1 | 0 / 0 | 3 / **13** | not built |
| A/A: false fails in each of 3 arrangements (one set each) | 1, 2, 0 | **0, 0, 0** (Part 2, set AF, 6 Dec) | not run | **0, 0, 0** | not run |
| suites against the mode's own binaries (rework 1, V4; rework 2, V9) | pass | pass, but for **one Python latency guard** | not run | **pass** | not run |
| `check_native.sh` | pass | pass | pass | pass | not run |
| layer rule (`check_layers.py`) | pass | pass | **377 problems** | pass | as O (the same patch; not run) |

Notes on the table:
- **"Within"** includes every cell under about 10 µs, where the rule's T is its 10 µs floor.
- **Speed** is from `speed-<mode>.txt`.
- **The writer** is from `writer.txt`. A second S build from its own archive timed beside the others came out
  within −0.9 to 0.0 % on full builds and −0.3 to +2.7 % on updates.
- **Sr's column** is untimed (`route-check.txt`): its dylib is the same size as S's, and only `__text` (+4,300 B)
  and `__eh_frame` (+8 B) differ. Its timed cells are from rework 1's sets R and WR, where S, a second S (S2,
  the same bytes), Sr and O were timed together. In set R, S2 against S moved 3 cells (1 faster, 2 slower), group
  medians −1.0 to +1.2 %; in WR, wS2 was within −1.6 to +1.1 % of wS.
- **Never-run code alone** is from `moves.txt`: each mode's own `main` against builds of `main` plus never-run
  blocks, and against `main2`, the same bytes built again. S's figures are S6-T28's first set.

## 4. Recommendation (re-stated in rework 1): O if size decides; F if a read path the rule can judge decides; otherwise S

**Re-stated after rework 1** (measured: sets R and WR, `timing-rework1/`; untimed: `moves.txt`). Part 1 recommended
O. The rework shows what O's gains and costs come from, and what O does not fix. Each of the first three points
rests on one timed set (R or WR), consistent in size with Part 1's sets O and W (rework 2, V8):
- **O's speed-up is the outliner off, in one set.** Against Sr, O is faster on 69 cells and slower on 1 (prose
  `find phrase bottle and orchard`, +9.3 %, a cell that also failed S's A/A at +10.2 %). Its group medians are
  −8.5 to −23.8 % on queries and finds.
- **The route alone gives no speed.** Sr against S: 5 cells faster, 11 slower, 150 within. Its slower cells are
  6 prose `warm filename` cells (+4.6 to +6.6 %), 3 prose `warm both`, 1 prose find and tamil-10k's open (+1.4 %).
  Group medians are −1.4 to +4.6 %. That is above S2's noise (1 faster, 2 slower) and outside what the orders
  expected (within noise).
- **O's writer cost is the outliner off, in one set.** On full builds, wSr is within −0.9 to +0.3 % of wS, while
  wO is +3.1 to +6.2 % slower than wSr (set W gave wO +3.1 to +4.5 % against wS). On one-file updates, wO against
  wSr (−7.0 % prose, −5.9 % timing) is inflated by wSr's slow prose updates in runs 84 and 85. Against wS it is
  −2.9 % and −3.7 %, about twice the spread between two S builds (wS2 against wS, −1.6 to +0.4 %).
- **The same prose cells move with layout in S, O and M, not in F** (rework 2, V8). The layout-only evidence is
  the never-run controls, which change no read-path code. Counted as prose `warm filename` and `warm both` cells
  slower by T (`moves.txt`):
  - O: `OciB` 15 and `OciC` 4;
  - S: `Sci` 6, and S6-T28's `ci` 7 and 6;
  - M: `MciC` 2;
  - F: none (`Fcl` 0, `Fci` 0, in one set).

  The route alone (Sr) also moves these cells, but Sr changes the code of 219 read-path functions, so it cannot
  tell layout from code.

What follows:
- **If size decides,** O is still this note's choice. It keeps today's natives, and it is faster than S on 66
  to 67 cells and slower on none in both timed sets. Its costs are below, and it needs its build pinned.
- **If the aim is the one S6-T28 raised, a read path the timing rule can judge,** the evidence no longer
  supports O over F:
  - in O, never-run code still moves up to 21 cells, and the pair fails 13;
  - in F, never-run code moves 1 to 3 cells, and the pair fails 0 and 1 (the 1 is FC, whose bytes are FB's);
  - M moves 0 to 8 cells and fails 0 and 0, but M breaks the layer rule.

  **F rests on less evidence than O** (rework 2, V9):
  - F has one pair set and no A/A;
  - O has an A/A (three arrangements) and a second timed set (R).

  Before choosing F on this ground, the maintainer may want F's own A/A or a second F pair set: about 8 to 11
  minutes of runs on a quiet machine, not measured here. On F's binaries the suites pass, except one Python
  latency guard, whose threshold would need re-setting (§7).
  F's costs are its phone size (below) and nothing fragile in its build.
- **If neither cost is accepted,** keep S, with section 6's Proposal A for the rule.

The choice is the maintainer's. Part 1's reasoning follows, corrected where rework 1 changed it.

O keeps the library as light as it is today. It removes the outliner from the read path: no read-path function
calls an outlined body. Between trees, its read path's *instructions* move as little as F's do: 15 functions
against S's 117 to 142. Its read path's *speed* still moves under unrelated code (below, and section 5).

It is also faster than today on every judged cell or within T of it:
- 66 cells faster, 0 slower;
- warm queries and finds 5 to 25 % faster by group median;
- opens 1 to 2 % faster.

Its A/A had no false fail in any of its three arrangements, against 1, 2 and 0 in S. That is one set in each
mode, and the three arrangements reuse the same 25 processes, so it does not show that O is quieter than S.

**What O does not do (rework 1, V2; measured, `moves.txt`).** O stops the outliner changing the read path's
instructions. It does not stop placement moving the read path's speed:
- in set O, `OciB`, which is 1046936 plus never-run blocks in the writer's `walkAndApply` (off the read path), is
  slower than `Omain` by at least T on 21 cells;
- 15 of the 21 are prose `warm filename` and `warm both` cells, by up to +9.2 %;
- `OciC` moves 10 cells, and `Omain2`, the same bytes as `Omain` built again, moves 6.

Neither the stability table (it compares instructions with addresses taken out) nor the A/A (identical bytes)
can show this. F's controls move 1 to 3 cells and M's 0 to 8 (section 5).

**What O is (rework 1, V3).** O is the bitcode route and the outliner off together. Sr, the route with the
outliner on, differs from S in 219 of the read path's 632 functions. Timed (above), the route alone is no faster
than S and slower on 11 cells; O's speed-up and writer cost both come from the outliner being off (one set each,
consistent with Part 1).

**Its costs, said plainly:**
- **The build is fragile.** O is a two-stage build through behaviour Zig 0.16.0 has but does not promise:
  - `getEmittedLlvmBc` gives the *unoptimized* module (`-femit-llvm-bc` is byte for byte `--verbose-llvm-bc`,
    whatever the help says);
  - a `.bc` file is accepted as a C source in `addCSourceFile`;
  - clang's `-mno-outline`, `-Oz`, `-fvectorize`, `-fslp-vectorize`, `-funroll-loops` and
    `-Xclang -fmerge-functions` are passed through.

  Any Zig release may change one of these.
- **The route is not exactly ReleaseSmall.** The same route with the outliner left on (Sr) is not byte for byte S:
  - `__text` is 4,300 B larger;
  - 219 read-path functions have different code;
  - seven small standard-library functions are no longer inlined (`route-check.txt`).

  So O is "Oz through clang", not "Zig's ReleaseSmall minus the outliner".
- **`__text` is 14.7 % larger** (+112,636 B on macOS, +110,920 B on iOS, +95,500 B on Android). The Apple files
  are not larger, because S's symbol table spent about 112 KB naming its 2,944 outlined bodies. The Android `.so`
  is 22,832 B larger. All three are 29 to 35 KB smaller zipped.
- **The writer's full build is 3.1 to 4.5 % slower** (+29 to +51 ms on the three 10k corpora; +3.5 to +5.3 % in
  set WR). One-file updates are not slower: −0.3 to −3.7 % against wS in set WR, about twice two S builds'
  spread. Set WR, one set, puts the full-build cost on the outliner being off, not on the route.
- **It does not settle S6-T28's cells.** In O the rule still fails 13 cells of 28592b6 against 1046936 (section
  5). On every one of them O is still 2.2 to 17.5 % faster than today's library.
- **Its read path still moves with placement.** Never-run code alone moves up to 21 cells in O (above), more than
  in F or M.

**What would have to be pinned or checked to ship O** (argued; none of it built in this task):
1. `build.zig` would carry the route as `o.patch` does, on by default for ReleaseSmall, and the exact Zig version
   in one place that `build_native.sh` checks before it builds.
2. `check_native.sh` would refuse a native holding any `OUTLINED_FUNCTION_*` symbol on the read path. Today O
   holds 20 to 23 outlined bodies, all outside the read path, so the check would count read-path callers as
   `readpath.py` does, or allow a fixed small number.
3. A route check in CI: Sr, the same route with the outliner on, stays within a stated distance of Zig's own
   ReleaseSmall (`__text` and outlined count), so a Zig upgrade that changes what the bitcode is shows up at
   once.
4. Reproducibility stays as shown: three O builds from separate archives and caches are byte-identical
   (`aa-builds.txt`).
5. The natives' `SOURCE-SHA256` and the Part 2 task would be redone. Any Zig upgrade would re-run items 2 and 3
   before the natives are rebuilt.
6. **The suites run against the binaries that ship** (rework 1, V4). `zig build test -Doptimize=ReleaseSmall`
   and `zig build test-abi` compile through Zig's own pipeline, not the route, so with O shipped they would not
   test the shipped code. What would be needed:
   - the release test step and `test-abi`'s static library built through the route;
   - until then, the way rework 1 ran them (`scripts/prototypes/s6t29/v4/suites_on_built.sh`,
     `suites-on-O.txt`):
     - the Python suites with `SEARCH_SIMPLI_LIBRARY_PATH` and `SEARCHD_BINARY` set to the route-built dylib and
       `searchd`;
     - the Dart package's tests with `SEARCH_SIMPLI_LIBRARY_PATH` set;
     - `zig/tests/abi_test.c` compiled with `zig cc` and linked against the route-built dylib.

   On O's build of 28592b6 all of them pass (shown, under load): Python 707 OK, Dart 122, the ABI harness 26 of
   26. How each was tied to O's binaries (corrected in rework 2, V7):
   - *Python, library:* a `sitecustomize` hook shows that the one process that loads it, the unittest runner
     where every test runs, loaded O's dylib (sha256 `1b278885…`). The 21 other processes are Python children.
   - *Python, `searchd`:* `SEARCHD_BINARY` named O's (`b83195e0…`). The hook cannot see `searchd`, which is not
     Python. `searchd_dependence.sh` shows what rests on it: in the 13 modules that read `SEARCHD_BINARY`, 147
     tests run with it and 68 without it, so 79 ran only on O's `searchd`.
   - *Dart:* only the library is O's, shown by `DYLD_PRINT_LIBRARIES`. `parity_test.dart` and
     `conformance_test.dart` build a Debug `searchd` from source, and `old_library_test.dart` builds its own
     library.
   - *The ABI harness:* `DYLD_PRINT_LIBRARIES` shows O's dylib.

   `zig build test` itself, the Zig unit tests, was not run through the route: its test binaries are built by
   Zig from source, and the route has no test step.

**If the maintainer does not want a build that leans on unpromised behaviour, keep S.** S6-T28's lesson then
stands: every feature meets the outliner. Section 6's rule changes are worth more under S than under O.

**F instead?** F is the fastest by far: queries and finds 25 to 62 % faster, opens a third faster, full writer
builds 22 to 39 % faster. Its read path is as stable as O's, and it needs no fragile route. Its phone cost:
- **+749,000 B on the iOS framework binary** and **+820,192 B on the Android `.so`**, an installed native about
  60 % larger;
- **about +295 to +312 KB on each app download** (argued from deflate size; no app store's processing was
  measured).

The engine's objective is a light library. The current answers are already in the tens to hundreds of
microseconds. On speed alone, this note does not find F worth the growth. Rework 1 adds a second reason for F:
its read path is the one the timing rule can judge with the least placement noise (above). If the maintainer
weighs that, and speed, over 0.75 to 0.82 MB a native, F is what the evidence supports.

**M** gives F's speed at F's size. Its file split also breaks the layer rule: `check_layers.py` reports 377
problems on M (`m-layers.txt`). Shipping M would need:
- 23 new modules, which `docs/layers.md` and the checker would have to allow;
- core files importing `core`;
- `core.api` namespaces that are no longer files of the root;
- a test build that reaches the moved tests.

It buys nothing F does not, so this note does not recommend it.

## 5. What the rule says on the pair in each mode (measured)

The pair is bf54bd3 and 28592b6, each judged against 1046936, all three built in the mode. The controls are
sized in that mode: 1,000-block rates, scaled, and built once more where they missed; all are within 160 B of
target except one at −352 B (`controls.txt`).

| Mode | B vs A | C vs A |
| --- | ---: | ---: |
| S (S6-T28's sets) | 43 | 6 |
| F | 0 | 1 |
| M | 0 | 0 |
| O | 3 | 13 |

- **F.** B and C are one binary in F, so FC's one failing cell (tamil-10k `find phrase டூகனை சேகணம் சூகஞம்`,
  +2.5 %) is the rule's own noise. FB, the same bytes, passes it.
- **O.** C's 13 cells (corrected in rework 1, V1):
  - 11 prose-10k warm cells, 6 `warm both` and 5 `warm filename`, at +5.3 to +8.0 % (10.1 to 17.2 µs past the
    controls);
  - 1 prose-10k find, `phrase you get bowls`, at +24.7 %;
  - 1 tamil-10k `warm both டூகனை`, at +3.4 %.

  All 13 are among the 43 that bf54bd3 failed in S. On every one of them OC is still 2.2 to 17.5 % faster than
  S, the library that ships today: they fail because 1046936 in O is faster still.

  Against 1046936 in O, both B and C are slower on prose `warm filename` (group medians +5.4 % and +5.9 %) and
  `warm both` (+2.9 % and +5.3 %). F and M show no such step: −1.2 to −0.2 % on those two groups. (F's
  `warm content`, +0.9 %, is the one prose group above zero in either.)

  The A/A in O fails no cell, but the A/A uses identical bytes, so it measures run noise, not placement. In the
  same set, never-run code alone moves the same kind of cells (rework 1, V2; `moves.txt`, each against its
  mode's `main`, cells slower by T):

  | Mode | `main2` (same bytes) | controls | of which prose `warm filename` / `both` |
  | --- | ---: | --- | --- |
  | O | 6 | `OclB` 1, `OciB` **21**, `OclC` 2, `OciC` 10 | 0, **15**, 0, 4 |
  | F | 1 | `Fcl` 2, `Fci` 3 | 0, 0 |
  | M | 0 | `MclB` 3, `MciB` 4, `MclC` 1, `MciC` 8 | 0, 0, 0, 2 |
  | S, S6-T28's first set | 1 | `cl` 10, `ci` 19 | 1, 7 |
  | S, S6-T28 rework 4 | 2 | `cl` 5, `ci` 7 | 1, 6 |

  So the 13 cells are either S6-T28's filename-path code costing about 5 % under Oz (hidden by ReleaseFast's
  inlining), or placement. `OciB`, with no read-path change at all, moves 15 cells of the same kind by up to
  +9.2 %, so the rows lean towards placement at least as much as towards code cost. *Not known*: no run here
  tells the two apart. The route does not explain them either way: A, B and C all went through it.
- **S6-T28's merge decision** (the maintainer accepted its six cells) is not reopened by any of this. O would
  show a different set of cells, prose ones, as that change's cost.

## 6. What the note proposes about the rule (ruling 6; not adopted)

The numbers are from [`rule6.txt`](../evidence/s6-t29/rule6.txt) and
[`rule6-repeats.txt`](../evidence/s6-t29/rule6-repeats.txt). They cover every set of timed rows in the repository
from S6-T20 on, and S6-T29's.

**6.1 A control that reproduces the outliner's reach.** None was built. The synthetic blocks of `make_control.py`
change their own function and push code down, but they do not give the outliner new sequences to share across
the read path. That is the effect S6-T28 met: 117 to 142 read-path functions changed code in S, against 15 to 16
in O and F.

A control that could reproduce it is `main` plus a never-run *copy of the head's changed functions* under other
names (argued). The outliner would see the same new instruction sequences as the head without any of them being
called.

Not measured:
- whether such a copy moves the read path as the head does (`readpath.py` against the control would show it
  untimed);
- whether its cells "fail" where the head's do.

Under O or F the outliner's reach goes away: no read-path function calls an outlined body. Under O, a control
still has to bracket placement, which moves up to 21 cells there. In F it moved 1 to 3, in one set (rework 2,
V10).

**6.2 What the A/A numbers support.** False fails per arrangement, under the rule as it is (166 judged cells):

| Set | Mode | Controls | False fails |
| --- | --- | --- | --- |
| S6-T29 AS | S | 3 | 1, 2, 0 (no cell in two arrangements) |
| S6-T29 AO | O | 3 | 0, 0, 0 |
| `main2` as the head inside S6-T20, T21, T21 retake, T23, T24, T25, T25 retake, T28, T28 rework 4 | S | 2 (`cl`, `ci`) | 3, 3, 0, 0, 0, 1, 0, 0, 1 |

So a byte-identical build "fails" 0 to 3 cells of 166 in S, about 1 in a typical set, and 0 in O.

The false fails are not small differences. In S6-T29's S arrangements they are +5.8 to +10.2 %, 13.6 to 133.3 µs
past the controls. A higher threshold therefore barely helps (`rule6.txt`):

| Threshold | S6-T29 A/A in S | in-set A/As | S6-T28 B / rework 4 | O pair B / C | F pair B / C |
| --- | --- | --- | --- | --- | --- |
| max(10 µs, 1 %), today | 1, 2, 0 | 3, 3, 0, 0, 0, 1, 0, 0, 1 | 43 / 6 | 3 / 13 | 0 / 1 |
| max(10 µs, 2 %) | 1, 2, 0 | 1, 3, 0, 0, 0, 1, 0, 0, 0 | 42 / 3 | 2 / 12 | 0 / 0 |
| max(10 µs, 3 %) | 1, 2, 0 | 0, 2, 0, 0, 0, 0, 0, 0, 0 | 40 / 2 | 2 / 12 | 0 / 0 |
| max(20 µs, 1 %) | 0, 2, 0 | 1, 2, 0, 0, 0, 1, 0, 0, 1 | 29 / 3 | 0 / 1 | 0 / 0 |

What the numbers support is that **repetition** separates noise from effect. They are consistent with it but do
not show it: there are two independent same-build pairs (rework 2, V10):
- no cell failed in two of the six S6-T29 A/A arrangements;
- the same builds timed twice share no failing cell:
  - S6-T21's first set and its retake: 1 and 1, none in common;
  - S6-T25's: 1 and 5, none in common;
  - S6-T29's FB and FC, the same bytes: 0 and 1.
- S6-T28's real effects did repeat. Its two heads (bf54bd3 and rework 4) share four tamil-10k cells. All 13 of
  O's C cells are among bf54bd3's 43 in S.

**How much this rests on (rework 1, V5).** Only two of these are independent pairs of sets of the same build:
S6-T21's first set and its retake, and S6-T25's. FB and FC share one set's `main` and control rows. The A/A
arrangements reuse the same 25 processes, and across all six arrangements Saa2's two prose finds fail twice,
both times as the head. On the effect side there are also two pairs, both of different builds. And S6-T25's retake
failed 5 cells for an unchanged build, above the in-set A/A rate of 0 to 3.

One cell is a habitual false fail: prose-10k `find words the within` failed in five judgements, three of them of
identical builds (`rule6-repeats.txt`).

**Proposal A (argued; consistent with two independent same-build pairs, not shown by them): a cell fails only
if it fails in two independent sets of five runs.**
- The second set is taken only for the cells that failed the first, so it costs one more set when anything fails
  and nothing otherwise.
- What it would have said:
  - S6-T21 and S6-T25 S4 pass (no common cell), where the rule as it is sent each to the maintainer;
  - S6-T20, T23 and T24 pass, as they did;
  - S6-T28 cannot be re-judged, because each head was timed once.
- A habitual cell such as prose `find words the within` will repeat under A more often than chance suggests.
- If the maintainer wants it adopted, a few more A/A pairs of sets would test it.

**Proposal B: keep T as it is.** Raising the percentage to 2 or 3 % removes few false fails, because they are
larger than that. A 20 µs floor removes 12 of O's 13 C cells but only 14 of bf54bd3's 43 in S:
29 still fail.

**Proposal C: report the mode's A/A rate beside every verdict.** 0 to 3 in S (5 in S6-T25's retake of an
unchanged build), 0 in O from one set. A verdict
of one or two failing cells is then read against it.

**6.3 What a feature task should be asked to show** (argued):
- the rule on the pair, as now, with three controls;
- any failing cell retaken once in a second set, and failing only if it repeats (Proposal A);
- under S, `readpath.py`'s count of read-path functions whose code moved, untimed, beside the timing. The count
  says whether the outliner is the likely cause before anyone reads a microsecond.

## 7. What would change

- **If O:** `zig/build.zig` takes `o.patch`'s route for ReleaseSmall, and `build_native.sh` checks the Zig
  version. The three natives are rebuilt: −3 KB, −1 KB and +23 KB on disk; `__text` +95 to +113 KB.
  `check_native.sh` gains the outlined-body check; CI gains the route check. The documents to update are:
  - `docs/layers.md`: unchanged;
  - the build section of the README and `PROJECT-STATE.md`;
  - the timing rule's note that S6-T28's controls were built in S.
- **If F:** `-Doptimize=ReleaseFast` with strip in `build_native.sh` (`f.patch`), and natives about 750 to 820 KB
  larger each. The release suites move with it (rework 2, V9):
  - ROLES.md's "suites in Debug and in ReleaseSmall" becomes Debug and ReleaseFast;
  - the CI job `native-linux-release` becomes ReleaseFast: `zig build test`, `zig build test-abi`, the release
    `searchd` its Python suites and J2 run against;
  - so does the Debug job's filename-complexity guard loop (`for guard_mode in Debug ReleaseSmall`).

  Zig builds every one of these directly in ReleaseFast, so, unlike O's route, they test the code that ships
  with no extra step. On F's build of 28592b6 (shown, under load; `suites-on-F.txt`):
  - `zig build test -Doptimize=ReleaseFast`: 671 of 680 pass, 9 skipped, as in ReleaseSmall;
  - `test-abi`: 26 of 26;
  - the Dart package: 122;
  - the Python suites with F's dylib and `searchd`: 706 of 707. The one failure is
    `test_query_latency`'s growth guard for `the and of to in`: the 10k/1k ratio is 9.35 to 10.41 against its
    limit of 9.0, in four runs of four. F is faster at both sizes (10k 0.58 ms against S's 0.78), but faster at
    1k still, so the ratio rises. Shipping F would re-set that guard, as S4-T1 raised it from 8.0 to 9.0. S gives
    7.5 and O 8.1.
- **If S:** nothing changes in the build, and Proposal A (or C) becomes the rule's change.
- **The rule:** none of section 6 is adopted here.

## 8. What is not known

- Whether S6-T28's cells in O (section 5) are code cost or placement. Never-run code alone moves 15 cells of the
  same kind in O, so placement is at least as likely.
- Why the route alone (Sr) slows the prose `warm filename` cells by about 5 %: code or layout. It is the same
  family that never-run code moves. Not run: a control in Sr, or a second Sr build.
- Times on a clean machine. A system daemon (`fseventsd`) held about a whole core in all 600 gates (93 to 129 %
  CPU, median 99.8 %), and, by the verifier's reading of the gate logs, in every gated set since S6-T14 except
  S6-T23's and S6-T24's. The gate does not count it. It is the same for every variant within a Latin square.
- What an app download really grows by: the zipped sizes are deflate sizes, argued, not measured.
- Whether a never-run copy of real code reproduces the outliner's reach as a control (6.1).
- How O and F behave on a phone. Every number here is from macOS arm64: no timed run on iOS or Android.
- Whether a later Zig keeps the behaviours O relies on.
- The A/A rate in F and M: not run, as ruling 5 asks it only for S and the recommended candidate.
- **F's own A/A or a second F pair set** (rework 2, V9): not measured. F's case for "a read path the rule can
  judge" rests on one pair set. It would take about 8 to 11 minutes of runs on a quiet machine, if the maintainer
  wants it before choosing.
  - *Part 2 (after the choice of F):* F's A/A is no longer unknown. Set AF
    ([`part2/orders-aa.txt`](../../scripts/prototypes/s6t29/part2/orders-aa.txt);
    [`part2/aa/`](../evidence/s6-t29/part2/aa/)), 6 Dec 2026: 0, 0 and 0 failing cells of 166 in the three
    arrangements, none repeating. The band clause is noisy in F: in one arrangement a byte-identical build (Faa1, the head) was above every other variant in 3 or more of 5 runs on 22 of the 55 timing-10k cells, by +0.0 to +4.9 % against `main`, every one under the threshold T (band excursions 0 / 2 / 22, 3 / 1 / 0
    and 1 / 0 / 0, prose / tamil / timing). A verifier tabulating excursions in F should expect this. A second F pair
    set was not taken.
