# Hardware adaptation: knowing the machine, and the switch that turns it off

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build.

## 1. The rule before everything else

**The answer is the same, byte for byte, with adaptation on or off.** Same results, same order, same scores. The same files for a full build. After updates the same *content*, but not always the same files, since adaptation may choose when segments are merged. Only time, memory and energy may differ.

So there are two kinds of settings, and they never mix:

| Kind | Examples | Who sets it |
| --- | --- | --- |
| **Neutral**: cannot change an answer | Which kernel runs, threads, read-ahead, buffer sizes, order in which blocks are read, when segments are merged | Adaptation may |
| **Effort**: can change an answer | Candidates kept, depth of a vector search, a shorter deadline, fewer partitions, a smaller model | Only the request, by name. **Adaptation never touches it** |

A tuner that lowers quality on slow phones would make the same question give different answers and no one would be told. If a device cannot do the asked effort in time, it says so in the
answer ([coverage](distributed-search.md#8-what-the-asker-is-told-when-part-of-the-network-did-not-answer)).

## 2. The switch

`adapt = off | static | measured`, settable in the library's open call, on the command line and by an environment variable. The first that is present, in that order, wins.

| Value | What happens |
| --- | --- |
| `off` | The general engine: one path per kernel, for the lowest processor of the platform, one thread, fixed sizes. Nothing is detected and nothing stored |
| `static` | Features are read at start; paths and sizes come from a table in the source. No measuring, no file. **Proposed default** |
| `measured` | As `static`, then a short measurement chooses where the table is unsure. Kept in one small file |

`off` must stay good by itself. It is what all others are compared with, what a fault report is repeated under, and what an implementer builds first. Today's engine is in effect `off`: fixed vector
widths in `fastmem.zig`, `pattern.zig`, `postings.zig`, `source.zig` and `fuzzy.zig`, the baseline processor of each platform (`zig/build.zig`), no detection, no
product threads. A target: **`off` is never slower than today's release.**

Any one choice can also be fixed by hand (`kernel.dot = plain`), to find a fault.

## 3. What is detected

| What | How | Used for | Trust |
| --- | --- | --- | --- |
| Processor features | Ask the system: `sysctlbyname("hw.optional.arm.…")` on Apple; `getauxval` on Android and Linux; `cpuid` on x86-64 | Kernel choice | Good, but tested by a self-check, since Android's own guide says the values are sometimes wrong ([research 3](research.md#3-code-paths-chosen-at-run-time)) |
| **Not** the processor's name | | | Names age. Our check: Zig 0.16.0 calls a 2026 Mac processor "apple_m1" and misses a feature it has ([check](zig-feasibility.md#2-knowing-the-processor)) |
| Large and small cores | `hw.perflevel…` on Apple; core capacity files on Linux and Android | Number of threads | Medium |
| Cache sizes, line and page size | System calls | Block sizes | Medium |
| Memory, and the app's limit | System calls; what the host says | Buffers, number of open segments | **The host knows better.** It can give a budget, and the budget wins |
| Memory pressure, heat, low-power mode | Told by the host | Stop extra threads, delay merging | Only from the host |
| Storage: flash or disk, speed | A few timed reads in `measured` | Read-ahead, block order | Low; caches hide the truth |
| Power and network | Told by the host | When to merge, copy, publish cards | Only from the host |

**Graphics and neural processors are left out.** They are reached only through each platform's own frameworks, their arithmetic does not promise equal bits, and starting them costs more than one small search. A host may use them to *make* vectors. This is by reasoning, not by test. It is said of one question on a phone: for batches of questions on a server, two papers of 2026 dispute it (the [five-year review](reviews/2026-12-24-five-year-durability.md), which read their abstracts only).

The library starts no detection that needs a permission, writes nothing outside its own folder, and sends nothing anywhere.

## 4. How a path is chosen

1. **At build.** Each kernel is compiled several times from one source, for a few levels per platform: 64-bit ARM plain, with dot product, with matrix multiply; x86-64 v2, v3 and v4. One plain version always exists, and it is the definition of the right answer.
2. **At start.** Drop levels the processor lacks. For the rest, run a **self-check**: a few hundred fixed inputs, compared with the plain version. One difference removes that level for this run and puts a
   line into the report.
3. **By table** (`static`). Take the level the table prefers.
4. **By measurement** (`measured`). Time the remaining levels on data of realistic size, in turns, several rounds. Take the best **only if it beats the plain version by more than the noise,
   first value 5 %.** Otherwise plain. Limit: 50 ms in all, not at first launch, not on low power, and never while a question waits.
5. **Kept** with a fingerprint: library version, system version, features. If any part differs, measure again. The file is only a hint. Damaged or missing, it is `static`.

A choice is made **once per process**, not per question. That keeps one run explainable.

**Threads.** Default is one. More only if the host says how many. A phone app has its own work, and small cores often cost less energy for background jobs. In a server the operator sets it. The result cannot depend on
which thread ends first, because parts are joined by the same total order as instances ([rule](distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact)). **Many cores are a small network:** the same merge core serves both.

**Rejected.** Compiling on the device: forbidden to apps on some platforms, slow to start, and hard to test. Learning all the time from live questions: the machine's state would leak into
behaviour, and no fault could be repeated. Picking the widest instructions always: on some processors they slow the rest ([research 3](research.md#3-code-paths-chosen-at-run-time)).

## 5. How sameness is guaranteed

- Kernels work on **whole numbers** wherever possible: decoding, comparing, counting, dot products of 8-bit vectors. There, all versions are exactly equal.
- **Floating point** is used for the score, one document at a time, in a stated order. No kernel may reorder a sum of floats. If 32-bit float vectors are compared, the order of the sum (for
  example eight running sums, joined in a fixed way) is part of the scoring version, and every version of the kernel follows it.
- No fused multiply-add unless the specification says so. It rounds differently.
- No platform logarithm in scoring ([why](zig-feasibility.md#4-the-same-score-on-every-machine)).
- **The gate:** for every kernel and level, random inputs against plain. For the whole engine, the conformance questions under `off`, `static`, `measured`, and each level forced: all answers compared byte for byte, and all files of a full build. After updates the answers must equal those of a fresh build.

## 6. What is optimised for

One figure cannot be best in everything, so an objective is named: `latency` (default for a person waiting), `throughput` (servers), `frugal` (energy and memory first, default for background work on a phone).

| Objective | Measured by | A change is accepted if |
| --- | --- | --- |
| Latency | p50, p95 and p99 of the question set, warm and cold | p95 better beyond noise, p99 not worse |
| Throughput | Questions per second at a fixed p99 | More, at the same p99 |
| Frugal | Highest memory, processor time, bytes read and written | Less, with p95 within a stated limit |

**Energy** cannot be read exactly from inside an app. Processor time and bytes are the stand-in, and the report calls them that.

## 7. Where time is likely to be found

Not guesses to build on; places to **measure** first, from the project's own figures ([measured baseline](../measured-baseline.md), a Mac under load):

| Work | Today | Might be helped by |
| --- | --- | --- |
| Words in more than 10 % of 100,000 files | 0.77 ms p50 | Skipping by upper bounds, a **data** change, not hardware |
| `scan` over 100,000 files | about 800 ms | Threads; wider compare |
| `find` | up to 27 ms | Threads; skipping |
| Full build of 100,000 files | 7.2 s (7 December, files not yet in memory; out of date) | Threads; faster hashing |
| Exact vector scan | Small sets only today | Dot-product instructions: 2.1 times in a small check **on numbers of 8 bits**; the vectors stored today are binary32, for which nothing was measured ([here](zig-feasibility.md#3-several-versions-of-one-kernel)) |

**The honest expectation:** for word search on one device, better data layout will bring more than processor tricks. Hardware paths matter most for vectors, scanning, hashing and building.
The maintainer's first point is met either way, but its largest gains may not come from where the name suggests.

## 8. Scripts and reports

To build, following the repository's habit of plain Python scripts with no packages:

- `searchd hardware` prints what was detected, which level each kernel uses and why, and what was dropped by the self-check. With `--json` for machines. No serial number, host name, user name or path.
- `searchd hardware --measure` runs the measurement and prints all timings, the plain ones too.
- `scripts/adapt_equal.py` runs the question set under every setting and level and compares bytes. A release gate.
- `scripts/adapt_gain.py` runs the timing under `off`, `static`, `measured` in turns, and prints a table per objective. It uses the project's present timing rule ([roles](../process/ROLES.md)).
- A **device table** in the repository: one row per real device tried, with the date, the report and the gain. A row is a measurement, never a guess. Processors not in it use `static`.

## 9. In a network

An instance's card gives a rough speed class and whether it is on power. Routers use it to give a slow member a smaller part, and mergers to choose their width. A device's exact hardware
report stays at home: it is close to a fingerprint of the person.

## 10. What would stop this

If `static` is not at least 10 % better than `off` on any question class that matters on a real phone, only the kernels for vectors stay, and `measured` is not built. If keeping the
answers equal costs more than the gain, the path is dropped. The switch, the report and the gate are worth building in any case.
