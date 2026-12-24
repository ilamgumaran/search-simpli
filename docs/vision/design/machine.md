# Part h: the machine (phase 5)

**Status: Proposed.** Part of the [design](README.md). To the depth of data structures and calls. The rule it serves is in [hardware adaptation](../hardware-adaptation.md): speed may differ, answers may not.

## What it is for

The same library runs on a six-year-old phone and on a new server. Newer processors have instructions that compare or multiply many numbers at once. This part lets the engine use them where they are, prove on the spot that they give the same results, and be told to leave them alone.

## What exists today

One path for each platform's lowest processor ([`zig/build.zig`](../../../zig/build.zig)). Fixed vector widths in [`fastmem.zig`](../../../zig/src/core/fastmem.zig), [`pattern.zig`](../../../zig/src/core/pattern.zig), [`postings.zig`](../../../zig/src/core/postings.zig), [`source.zig`](../../../zig/src/core/source.zig), [`fuzzy.zig`](../../../zig/src/core/fuzzy.zig). No detection, no threads. `fastmem.zig` and `profile.zig` are already compiled as objects of their own, so the way to build one file for another level exists. A check gave 2.1 times for a dot product **of 8-bit numbers** with the newer instruction, which exists for them only (binary32, the form stored today, was not tried) ([feasibility 3](../zig-feasibility.md#3-several-versions-of-one-kernel)).

## The design

### Kernels

New folder `core/kernels/`, each file one kernel with a plain version that **is** the definition. A kernel takes slices and gives numbers; it knows nothing of indexes.

| Kernel | Signature in words | Used by | First? |
| --- | --- | --- | --- |
| `dot_i8` | two rows of signed bytes → i32 | vectors in the form `whole` ([SPEC-SCORE-13](../spec/05-scoring.md)) | 1, if VD-58 chooses it |
| `dot_f32` | two rows of f32 → f32, **in eight running sums**, joined as ((0+4)+(2+6))+((1+5)+(3+7)), the rest one by one | vectors in the form `binary32` ([SPEC-SCORE-16](../spec/05-scoring.md)) | 1, if VD-58 chooses it |
| `find_byte`, `find_pair` | bytes, needle → position | `scan`, line breaks | 2 |
| `skip_varints` | bytes, n → position after n numbers | lists, positions | 3 |
| `decode_block` | bytes → 128 numbers | lists | only with bounds |
| `sha256`, `xxh3` | bytes → digest | build, open | 4 |

The scoring kernel of [part a](plan-and-scoring.md) is **not** in this table. It works on one passage at a time in a fixed order; a wide version that gives the same bits is possible, and nobody has measured a need.

### Levels and choice

```
Level  { arm64_base, arm64_dot, arm64_i8mm, x86_64_v2, x86_64_v3, x86_64_v4 }        u8
Table  { one function pointer for each kernel; level_used [kernels]u8; why [kernels]u8 }   about 100 bytes
```

- `build.zig` compiles `kernels/` once for each level of the platform into its own object, with names ending in the level. The rest of the engine is built for the lowest, as now.
- `core/machine.zig` makes the table **once for the process**, at the first open or by `ss_configure`:
  1. mode: from the call, else the environment `SEARCH_SIMPLI_ADAPT`, else `static` *(assumes VD-11)*. `off`: all plain, done.
  2. **Detect** by asking the system: `sysctlbyname("hw.optional.arm.FEAT_DotProd")` and its like on Apple; `getauxval` on Android and Linux; `cpuid` with the check that the system saves the wide registers on x86-64.
  3. **Self-check**: for each allowed level each kernel runs on 256 fixed inputs (lengths 0 to 300, all alignments) and is compared with the plain one. A difference: the level is out for this kernel, `why = failed_check`. Under 1 ms *(guess)*.
  4. `static`: the table in the source names a level for each kernel and platform. `measured`: only among the levels left, only when the host allows it (`ss_configure({"measure": true})`), best of several rounds in turns, taken if over 5 % better than plain; at most 50 ms; kept in `machine-hint.json` in a folder the host names. Never in the index folder, which may be copied to another machine.
- Calls go through the table's pointer, for whole rows or blocks, never for one number. So the cost of the pointer is nothing beside the work.

### Threads

`threads` in the budgets of [part c](memory-and-handle.md). 1 unless the host says more; cut to what the memory limit allows. Used for: analysing files in a build (each file alone, joined in path order); `scan` over files; several indexes or segments in one question. One question over one index stays on one thread. Work is cut into numbered parts and results joined by number or by the total order, so **the count of threads cannot show in the answer or the files**.

### Objectives

`latency`, `throughput`, `frugal`: rows in the source table that choose sizes (read-ahead on or off, buffer sizes, threads for builds). They choose no scoring, no depth, no k *(VD-12)*.

### The report

`searchd hardware [--measure] [--json]` and `ss_machine_report()`: features found, levels built, the level used by each kernel and why, the self-check's result, the mode and where it came from. No name of the machine, no serial number, no user, no path.

### A machine never seen before

No table row: levels are allowed by *feature*, not by name, so a new processor uses the best level it reports and passes. A processor with something newer stays at the highest level we built. An unknown platform or a failed detection: plain. **Nothing depends on knowing the machine.**

### Tuning: scripts and rows

- `scripts/adapt_equal.py`: every setting and each forced level, all conformance questions, builds and updates: equal bytes. A gate for each release.
- `scripts/adapt_gain.py`: `off`, `static`, `measured` in turns, for each objective a table with p50, p95, p99, processor time, bytes.
- A row in the source table needs a run on a real device, kept under `docs/evidence/`. No guessed rows.

## What it costs, and what it should give

| What | Figure | Kind |
| --- | --- | --- |
| Dot product of 8-bit numbers (`dot_i8`) | 2.1 times | Measured in a small check, one Mac |
| Dot product of binary32 (`dot_f32`) | not known | Eight running sums let a wide instruction be used; nobody measured it |
| Word search on one device | near nothing from kernels | Reasoned: the time goes into lists and memory |
| `scan` over 100,000 files, 796 ms | perhaps 3 to 6 times with 8 threads | Guess |
| Build of 100,000 files, 7.2 s on 7 December from files not yet in memory (out of date) | perhaps 2 to 3 times with 4 threads; analysing is one part of it | Guess |
| Library | +10 to 30 KB for each extra level | Guess |

## What could go wrong

[F-02, F-60 to F-62, F-66](../failure-register.md). New: [F-98, F-99](../failure-register.md#inside-one-engine-added-by-the-design).

## How it is proven

1. `adapt_equal.py` finds no difference. *Stop:* one difference that cannot be explained and removed within the task: that level goes.
2. `off` is not slower than the release before.
3. `static` at least 10 % better than `off` on one named class of question on a real phone **or** a real server. *Stop:* neither: keep the vector kernel, the switch, the report and the gate; drop the rest, and do not build `measured`.
4. Random inputs: a million for each kernel and level, in the test build.

## What it needs from the maintainer

VD-11, VD-12, [VD-58](../decisions.md) (which form of vectors is stored). A phone and a server to measure on.

## Alternatives refused

- **Whole engine built for each level.** Two or three libraries in one app.
- **Choosing at each question.** More paths to explain, and the same machine would behave differently from minute to minute.
- **A thread pool inside the core that runs always.** A phone app then has threads it did not ask for.
- **Fused multiply-add for vectors.** Faster and slightly more exact, but the plain version would have to imitate it in software on older processors.

## Weakest point, by its author

The self-check compares 256 inputs. A processor or compiler fault outside them would pass. Only the large runs before a release stand behind it, and those run on the machines the project has.
