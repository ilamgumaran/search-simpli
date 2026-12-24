# Can Zig do this? Checked against Zig 0.16.0

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build.

All checks were made on **23 December 2026** with Zig 0.16.0 on one Mac (Apple M5 Pro, 6 and 12 cores, macOS 26.6.2). The programs are small and were not added to the repository, as this task is
documents only; the parts that matter are shown. The machine was busy with other work, so **times are rough**; equal or unequal outputs are not affected by that. "Source" means the file of Zig's
standard library in the 0.16.0 download. [Release notes](https://ziglang.org/download/0.16.0/release-notes.html) were read the same day. **Newer versions exist:** by the [five-year review](reviews/2026-12-24-five-year-durability.md), 0.17.0 came on 2 October 2026 and 0.17.1 a month later. Nothing on this page was run with them.

## 1. The short answer

**Yes for the engine. Not yet for the network's outer edge.** The core, the merge logic, the hardware paths and the small builds for phones, servers and the web all work today. Encrypted server connections, many
thousand connections at once, and a settled standard library do not. The design avoids those by keeping input and output out of the core.

| The design needs | Zig 0.16.0 | Verdict |
| --- | --- | --- |
| Several versions of a kernel in one binary | By one object per processor level. No feature in the language for it | **Works**, checked (3) |
| Vector code that is explicit | `@Vector`, used by the engine already | **Works**, checked (3) |
| Knowing the processor at run time | Standard library goes by a list of names; wrong here | **Own code needed**, checked (2) |
| Equal scores everywhere | Not with `@log`; yes with basic arithmetic | **Needs a rule**, checked (4) |
| Many questions at once, time limits, cancelling | `std.Io.Threaded` | **Works**, checked (5). A connect with a time limit panics |
| Tens of thousands of connections in one process | `std.Io.Evented` | **Missing** for networking (5) |
| Encryption, server side; QUIC | TLS client only | **Missing** (5) |
| Signatures, hashes | Ed25519, SHA-2, BLAKE3, ML-DSA, ML-KEM in the standard library | **Present** in source; no outside audit looked for |
| Android, iOS, Linux, WebAssembly | Compiles from one machine | **Works**, checked (7) |
| Stability over years | Before 1.0, changes in each version | **Risk** (8) |

## 2. Knowing the processor

A program built for the baseline asked `std.zig.system.resolveTargetQuery` where it runs, and the system was asked directly:

```text
$ zig build-exe detect.zig -O ReleaseSafe -mcpu=baseline … && ./detect
built for apple_m1; running on apple_m1
  neon: built=true here=true      dotprod: built=true here=true
  i8mm: built=false here=false    …
$ sysctl machdep.cpu.brand_string hw.optional.arm.FEAT_I8MM
Apple M5 Pro    1
```

**Wrong name and a missing feature.** The cause is in the source: `std/zig/system/darwin/macos.zig` has a fixed list of processor families and returns nothing for one it does not know. The caller then
uses the baseline. For a compiler this is harmless. For choosing a path it is not. So the engine asks the system for **features** itself (about one page of code per system), and
[never relies on names](hardware-adaptation.md#3-what-is-detected).

## 3. Several versions of one kernel

One source file with an 8-bit dot product was compiled twice, once for a generic ARM processor and once with dot-product instructions, each exporting its own name. A third program asked the
system for the feature and chose:

```text
$ zig build-obj kernel.zig -O ReleaseFast -target aarch64-macos -mcpu=generic  -femit-bin=k-plain.o
$ zig build-obj kernel.zig -O ReleaseFast -target aarch64-macos -mcpu=apple_m1 -femit-bin=k-dot.o
$ zig build-exe dispatch.zig k-plain.o k-dot.o -lc -O ReleaseFast && ./dispatch
FEAT_DotProd=true FEAT_I8MM=true chosen=dot_dotprod
  plain:   total 5551629, best of 15 472 us for 20000 vectors
  dotprod: total 5551629, best of 15 225 us for 20000 vectors
```

Equal totals, 2.1 times faster, 20,000 invented vectors of 384 bytes. The fast version needed one line of inline assembly. The engine's build already makes separate objects for some modules,
so the pattern is not new to it. Function versions inside the language are a [proposal](https://github.com/ziglang/zig/issues/1018), accepted but not built.

**One function for many widths** was checked too: the same source specialised at compile time, counting a byte in 8 MiB:

```text
width 1: count 32626, 2350 us    width 8: 539 us    width 16: 346 us    width 32: 288 us    width 64: 308 us
```

All counts equal. Two lessons. The plain loop is about 8 times slower: the release notes say that automatic vectorising of loops is **turned off** in 0.16.0 because of a fault in LLVM 21, so vector code must be written out. And **which width is fastest depends on the machine and its load**: in our run width 32 won (288 µs
against 308 for width 64); the independent reader's run, on the same model of machine, gave width 64 (206 against 229). So a table or a measurement must choose, with a margin for noise, and a difference this small must not decide.

## 4. The same score on every machine

A digest over many scores and their parts was printed by each build of the same source:

| Build | `@log` of 32-bit floats | `1 + (N − df + 0.5) / (df + 0.5)` | the rest of BM25 | our own logarithm |
| --- | --- | --- | --- | --- |
| macOS, Debug | `96492feb…` | `8e740f36…` | `e4be6377…` | `949c4ce8…` |
| macOS, ReleaseSafe, ReleaseFast, ReleaseSmall | **`e0b81545…`** | `8e740f36…` | `e4be6377…` | `949c4ce8…` (ReleaseFast) |
| WebAssembly, ReleaseFast, run in the system's JavaScript engine | `96492feb…` | `8e740f36…` | `e4be6377…` | `949c4ce8…` |

**The logarithm differs, the four basic operations do not.** In the release builds the linker took `logf` from macOS; the others used Zig's own. For N = 100,000 and each df from 1 to 100,000, against
a third logarithm made of basic operations in 64 bits, Zig's differs in the last bit for 7,250 values, macOS's for 39.

What it means:

- The engine's `scoring.zig` and `title_field.zig` use `@log` in 32 bits; `profile.zig` uses it in 64. Two builds may give a score with a different last bit. On one device nobody notices. **In a network, equal scores would not be equal.**
- The libraries the package ships for macOS and iOS contain their own `logf` (seen with `nm`), so they are probably alike. Whether `searchd` or the Android library is, was **not checked**.
- The cure is in the design: the asker computes the weights once and sends them ([one ruler](distributed-search.md#3-one-ruler-the-plan-travels-with-the-question)). Then only one machine takes the logarithm. As a second
  guard, the specification can give a logarithm made of basic operations; the one tried has 15 lines.
- IEEE 754 does not require correct rounding of a logarithm ([Zimmermann and others](https://homepages.loria.fr/PZimmermann/papers/glibc242.pdf) [search]), so this holds for every language, not only Zig.

**What was not shown:** a difference in the engine's own answers. The check ran a copy of the formula.

**Not run:** x86-64. This machine has nothing to run it with, but the repository's own checks run on x86-64 Linux, where the *ranks* already equal the Mac's on every cell ([evaluation](../evaluation.md)). Scores are not compared there. The digest can be added to that run now (phase 0). The basic operations are fixed by IEEE 754 there too, if the compiler does not fuse them. It must be tested before phase 3 ends.

## 5. Networking

**What works.** Eight invented leaves on the local machine, two of which never answer in time; an asker with 200 ms:

```text
$ ./fan
answered in 202 ms; missing: leaf-2 leaf-5
all cancelled after 203 ms
```

The program is about 60 lines with `std.Io.Select`, one task per leaf and one for the time. The late reads were cancelled cleanly. (The silent leaves were tasks in the same process. A dead or sleeping machine was not tried.) So scatter, gather, deadline and "who is missing" can be written plainly.

**What does not:**

- `connect` with a time limit **panics**. The option exists, and the program stops with
  `panic: TODO implement netConnectIpPosix with timeout` (`std/Io/Threaded.zig`, line 12077). The way round is a second task that cancels it, as above.
- `Io.Threaded` uses a thread per waiting task. Fine for a width of 100. Not for a helper with 10,000 phones connected.
- `Io.Evented`, meant for that, has **no networking**. On Linux and Apple systems its network functions return "unavailable"; in the BSD version several are `@panic("TODO")` (source: `Uring.zig`, `Dispatch.zig`,
  `Kqueue.zig`). The release notes call it experimental.
- **TLS: client only.** `std/crypto/tls/` has a `Client.zig` and no server. We found no QUIC.
- A name lookup cannot be cancelled on some systems (comments in the source).

**What we do.** The core never opens a socket. Transport is supplied from outside, in this order:

1. **On a phone:** the app's own networking (Dart, Swift, Kotlin), which also has the system's rules on power and permission. The engine gives and takes bytes.
2. **On a server, first:** plain local connections behind an ordinary proxy that does encryption and holds thousands of connections.
3. **Later:** Zig's own, when it has what is needed. Looked at again with every Zig version.

Rejected: writing a TLS server or QUIC ourselves (dangerous work, and not search); taking a C library for it into the base build (against INV-06 for the base mode; possible as an option).

## 6. The merge itself

```text
$ zig build-exe merge.zig -O ReleaseSafe … && ./merge
400 random trees: sending k, 0 wrong; sending k/2, 28 wrong
$ ./mergecap          # the same with at most two results per group
400 random trees: sending k, 0 wrong; sending k/2, 29 wrong
```

**Two caps, and page two** (second pass; 10 leaves, 300 invented documents, k = 20, groups made common on purpose):

```text
$ zig build-exe caps.zig -O ReleaseSafe … && ./caps
400 trees, k=20: both caps in the tree 13 wrong; content cap last, at the asker over 2k: 0 wrong, 0 too short (asker must fetch more)
page two: cursor alone 398 wrong; cursor with the groups already shown 0 wrong
```

The first and third figures confirm the independent reader's finding (16 and 400 wrong in the reader's own program). The other two are the rules the design now uses. **Not covered by any of these runs:** copies of different age, where one document has two scores.

In the first two runs each tree had 1 to 60 leaves with up to 80 results, few different scores (so many ties), documents present on several leaves, groups of 2 to 9 joined in random order. The result was compared with one global sort, including the origin. **It supports the argument in
[distributed search](distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact); it is not a proof, and the program is a sketch.** The real test belongs in the conformance suite.

## 7. Where it runs

The program of section 5 (network, tasks, time limits), and the score program, compiled on the Mac without any other tool:

| Target | Compiles | Size, `ReleaseSmall`, stripped | Run |
| --- | --- | --- | --- |
| `aarch64-linux-android` | Yes | 147 KB | No device used |
| `x86_64-linux-musl` | Yes | 151 KB | No |
| `x86_64-linux-gnu`, `aarch64-linux-musl`, `x86_64-macos` | Yes (scores) | | No |
| `aarch64-ios` | Object file only (scores); a program needs Apple's SDK | | No |
| `wasm32-wasi` | Yes | 46 KB | No |
| `wasm32-freestanding` | Yes, if the program does not touch the standard error output | | **Yes**, section 4 |

The engine itself already ships for 64-bit ARM on Android, iOS and macOS, at about 2.1 MB each ([README](../../README.md)). A web build of the whole engine was not tried: files, memory mapping and threads
differ there, and it has its own item in the [objective plan](../plans/2026-11-16-objective-plan.md) (F). 32-bit ARM phones were not tried.

## 8. The risks of the language

| Risk | Ground | What limits it |
| --- | --- | --- |
| Each version breaks code | Before 1.0; 0.16.0 moved all of networking and files to `Io` | One fixed version (as now, 0.16.0 exactly). An upgrade is its own task. The core uses little of the standard library |
| Compiler faults | The notes: a project "may require participating in the development process". The repository has met one kind: code layout moved timing ([S6-T28](../tasks/S6-T28.md)) | Golden files, byte comparison, several build modes |
| Debug and release differ | Section 4 | Conformance in all modes |
| Few people know it | Not measured | The specification: others can use what they know |
| No large outside audit of its cryptography that we know of | [not verified] | Use the system's or the proxy's encryption for transport |

**What speaks for it.** The engine exists, about 59,000 lines in `zig/src/core/` with its tests, no other packages, one C interface, 2 MB, a memory budget that is visible in the code, every phone reachable from one
machine. Changing the language would cost all that and give back mainly networking, which the design keeps outside anyway.

**Alternatives looked at, by reasoning and not by test.** *Rust*: mature networking and TLS, a search library of quality (Tantivy); more dependencies, and a full rewrite. *C or C++*: every tool; memory faults in a program that reads
strangers' bytes. *Go or Java*: comfortable servers; too large inside a phone app. **Recommendation: Zig for the core and the merge. Any language for the transport and the services around it.**

**What would change our mind.** Two compiler faults in a year that give wrong results in release builds; or a version upgrade that takes more than a month; or phase 7 needing the network inside the
process while Zig still has none.

## 9. What another language must offer

To implement the [specification](specification-outline.md), not to copy our code:

- 32-bit IEEE 754 addition, subtraction, multiplication and division, rounded to nearest, **without** hidden fusing or higher precision;
- unsigned 64-bit whole numbers, exact (in JavaScript: `BigInt`, or typed arrays with care);
- full control over bytes, and the Unicode tables of the stated version, not those of the platform;
- SHA-256, and a signature for signed realms (Ed25519 is what was looked at here; which signature is not chosen: [VQ-109](open-questions.md));
- a way to stop work at a time limit;
- to be an embedded instance: a C interface, or bytes in and out.

Threads, vector instructions and memory mapping are **not** needed. They only make it fast.
