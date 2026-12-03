# ADR 0008 · How the library is built: the machine outliner and the read path

**Status:** Proposed. Decision note of [S6-T29](../tasks/S6-T29.md), Part 1, 3 Dec 2026. The choice is the
maintainer's. Nothing that ships has changed:
- the committed natives, `zig/build.zig`'s defaults, `tool/build_native.sh`, the contracts and the timing rule are
  as on `main` (`28592b6`);
- every candidate was built in a scratch `git archive`, and its changes are kept as patches in
  [`scripts/prototypes/s6t29/`](../../scripts/prototypes/s6t29/);
- the evidence is in [`docs/evidence/s6-t29/`](../evidence/s6-t29/).

How each claim is known:
- *shown*: a build or a run, untimed;
- *measured*: S6-T29's timed sets, taken on 3 Dec 2026, 16:06 to 17:06, behind S6-T14's gate (600 gates
  passed, none refused, no sleep in the window);
- *argued*: reasoned, not run.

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

| | S (today) | F | M | O |
| --- | --- | --- | --- | --- |
| iOS framework binary | 1,240,984 B | **+749,000** | +714,760 | −3,056 |
| Android `.so` | 1,221,960 B | **+820,192** | +793,824 | +22,832 |
| zipped iOS / Android (what a download grows by) | 631,976 / 663,229 B | +295,075 / +312,348 | +290,032 / +307,476 | −32,470 / −29,375 |
| `__text` (macOS) | 768,016 B | +867,152 | +830,828 | **+112,636 (+14.7 %)** |
| outlined functions (A/B/C) | 2,662 / 3,066 / 2,944 | 0 | 378 / 507 / 384 (outside the read path) | 20 / 23 / 23 |
| read-path functions whose code differs from A: B / C | **142 / 117** | 16 / 16 | 20 / 16 | 15 / 15 |
| speed vs S: faster / within / slower cells | — | 96 / 70 / 0 | 95 / 71 / 0 | 66 / 100 / 0 |
| opens vs S | — | −32.0 to −37.3 % | −32.8 to −37.9 % | −1.0 to −2.3 % |
| warm queries and finds vs S (group medians) | — | −24.8 to −62.3 % | −26.6 to −60.4 % | −5.3 to −24.7 % |
| writer, full build vs S | — | −22.5 to −38.6 % | −22.8 to −39.5 % | **+3.1 to +4.5 %** |
| writer, one-file update vs S | — | −7.2 to −13.2 % | −10.0 to −12.5 % | −0.4 to −5.4 % |
| the rule on the pair, B / C vs A (of 166) | **43 / 6** (S6-T28) | 0 / 1 | 0 / 0 | 3 / **13** |
| A/A: false fails in each of 3 arrangements | 1, 2, 0 | not run | not run | **0, 0, 0** |
| `check_native.sh` | pass | pass | pass | pass |
| layer rule (`check_layers.py`) | pass | pass | **377 problems** | pass |

Notes on the table:
- **"Within"** includes every cell under about 10 µs, where the rule's T is its 10 µs floor.
- **Speed** is from `speed-<mode>.txt`.
- **The writer** is from `writer.txt`. A second S build from its own archive timed beside the others came out
  within −0.9 to 0.0 % on full builds and −0.3 to +2.7 % on updates.

## 4. Recommendation: O, if the maintainer accepts pinning its build; otherwise S

O keeps the library as light as it is today. It removes the outliner from the read path: no read-path function
calls an outlined body. Between trees, its read path moves as little as F's does: 15 functions against S's 117 to
142.

It is also faster than today on every judged cell or within T of it:
- 66 cells faster, 0 slower;
- warm queries and finds 5 to 25 % faster by group median;
- opens 1 to 2 % faster.

Its measurements are the quietest of the two modes in which an A/A was taken: no false fail in any of its three
arrangements, against 1, 2 and 0 in S.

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
- **The writer's full build is 3.1 to 4.5 % slower** (+29 to +51 ms on the three 10k corpora). One-file updates
  are not slower.
- **It does not settle S6-T28's cells.** In O the rule still fails 13 cells of 28592b6 against 1046936 (section
  5).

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

**If the maintainer does not want a build that leans on unpromised behaviour, keep S.** S6-T28's lesson then
stands: every feature meets the outliner. Section 6's rule changes are worth more under S than under O.

**F instead?** F is the fastest by far: queries and finds 25 to 62 % faster, opens a third faster, full writer
builds 22 to 39 % faster. Its read path is as stable as O's, and it needs no fragile route. Its phone cost:
- **+749,000 B on the iOS framework binary** and **+820,192 B on the Android `.so`**, an installed native about
  60 % larger;
- **about +295 to +312 KB on each app download.**

The engine's objective is a light library. The current answers are already in the tens to hundreds of
microseconds. This note does not find that worth the growth, and recommends against F unless the maintainer
weighs speed over size.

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
- **O.** C's 13 cells are 12 prose-10k `warm filename` and `warm both` cells (+6 to +8 %, 10 to 17 µs past the
  controls) and one prose find. All 12 prose cells are among the 43 bf54bd3 failed in S.

  Against 1046936 in O, both B and C are slower on prose `warm filename` (group medians +5.4 % and +5.9 %) and
  `warm both` (+2.9 % and +5.3 %). F and M show no such step (−1.2 to +0.9 %).

  The A/A in O fails no cell, so the rule's noise in O does not explain them. Either S6-T28's filename-path code
  costs about 5 % on these cells when compiled through Oz and is hidden by ReleaseFast's inlining, or O places
  the code differently. *Not known*: no run here tells the two apart.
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

Under O or F the question mostly goes away: no read-path function calls an outlined body.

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

What does separate noise from effect is **repetition**:
- no cell failed in two of the six S6-T29 A/A arrangements;
- the same builds timed twice share no failing cell:
  - S6-T21's first set and its retake: 1 and 1, none in common;
  - S6-T25's: 1 and 5, none in common;
  - S6-T29's FB and FC, the same bytes: 0 and 1.
- S6-T28's real effects did repeat. Its two heads (bf54bd3 and rework 4) share four tamil-10k cells. bf54bd3's
  12 prose filename and both cells reappear, failing in O for 28592b6.

One cell is a habitual false fail: prose-10k `find words the within` failed in five judgements, three of them of
identical builds (`rule6-repeats.txt`).

**Proposal A (argued from those numbers): a cell fails only if it fails in two independent sets of five runs.**
- The second set is taken only for the cells that failed the first, so it costs one more set when anything fails
  and nothing otherwise.
- What it would have said:
  - S6-T21 and S6-T25 S4 pass (no common cell), where the rule as it is sent each to the maintainer;
  - S6-T20, T23 and T24 pass, as they did;
  - S6-T28 cannot be re-judged, because each head was timed once.

**Proposal B: keep T as it is.** Raising the percentage to 2 or 3 % removes few false fails, because they are
larger than that. A 20 µs floor removes 12 of O's 13 C cells but only 14 of bf54bd3's 43 in S:
29 still fail.

**Proposal C: report the mode's A/A rate beside every verdict.** 0 to 3 in S, 0 in O, from this task. A verdict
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
- **If F:** `-Doptimize=ReleaseFast` with strip in `build_native.sh`, and natives about 750 to 820 KB larger each.
- **If S:** nothing changes in the build, and Proposal A (or C) becomes the rule's change.
- **The rule:** none of section 6 is adopted here.

## 8. What is not known

- Whether S6-T28's prose filename and both cells in O (section 5) are code cost or placement.
- Whether a never-run copy of real code reproduces the outliner's reach as a control (6.1).
- How O and F behave on a phone. Every number here is from macOS arm64: no timed run on iOS or Android.
- Whether a later Zig keeps the behaviours O relies on.
- The A/A rate in F and M: not run, as ruling 5 asks it only for S and the recommended candidate.
