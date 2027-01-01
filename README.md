# Search Simpli

Search Simpli is a local search engine written in Zig with no third-party dependencies.
One binary (`searchd`) and one C library index a folder of text, Markdown and source files
and answer keyword queries with cited passages: a path and a line range for every hit.
The same index serves people (`query`, `find`), apps (a C ABI and a Dart binding) and LLM agents
(a JSON evidence envelope, twelve tools, an MCP server); search cites, a model may only answer from it.

A dependency-free Python implementation (`search.py`, `src/search_platform/`) is the
behavioural reference the engine is tested against. The project is MIT-licensed; the
[contributor guide](CONTRIBUTING.md) says how to build, test and propose a change.
What the README said before 16 Nov 2026 is kept, unchanged, in
[docs/status-history.md](docs/status-history.md).

## Five-minute start

You need `git` and [Zig 0.16.0](https://ziglang.org/download/) (exactly that version) on
`PATH`. From an empty folder:

```sh
git clone https://github.com/ilamgumaran/search-simpli.git
cd search-simpli
(cd zig && zig build -Doptimize=ReleaseFast)
./zig/zig-out/bin/searchd index fixtures/knowledge --out .search/demo
./zig/zig-out/bin/searchd query .search/demo "how does hybrid search combine results" --top-k 2
./zig/zig-out/bin/searchd evidence .search/demo "hybrid search" --top-k 1
./zig/zig-out/bin/searchd find .search/demo "hybrid"
echo '{"jsonrpc":"2.0","id":1,"method":"search_knowledge","params":{"query":"hybrid search","top_k":1}}' \
  | ./zig/zig-out/bin/searchd serve .search/demo
```

The build prints that it skips the Android libraries when `SS_ANDROID_NDK` is not set;
that is expected. `query` prints the ranked hits for a person: as here (the content field), one
`path:start-end score=` line each, the citation without the passage's text (with `--json`, the
same hits as JSON, still without it); with `--search-field both` or `filename` (an index built
with `--filename-index`) each hit's file-name and content parts with their text, and `--json`
includes it too. `evidence` prints the hits as the JSON an LLM tool call receives, with each
passage's text; `find` is an exact word search, and the last line one JSON-RPC request.
When a query word is in no file's text (with `--search-field filename`: in no file's name), or
was also searched as other words, `query` and
`evidence` say so on stderr, one `warning:` line each, and keep stdout as it was; with `--json`
they put it in a `warnings` field instead, as `serve` and the C library do. A warning line that
cannot be written is dropped and does not change the exit code. Under the default content field
an unmatched word may still be in a file's or a folder's name, and that file may be listed;
`--search-field both` and `filename` look at file names, but a folder's name is not counted
under any field, so under `both` a file matched only by its folder's name is listed beside the
warning (an open question: [docs/journey/03-next.md](docs/journey/03-next.md), "Should
a folder name count as holding a word").
Two options, off by default, change which passages fill the list (contract 2.13.0,
[CAP-26](docs/requirements/cap-26-passages.md)): `--per-file N` (1 to 5) lets a file give up to N
passages under `--search-field both`, each after the file's first; `--collapse exact` keeps one of
each set of matching passages equal once runs of whitespace are one space, and names the others' files
("also in", in scope only; no effect under `--search-field filename`, and a file found by its name
alone is never collapsed). Without them every output is as before.
`./zig/zig-out/bin/searchd --help` lists every command. With Python 3 and no Zig, the
reference does the same over a JSON index:

```sh
python3 search.py index fixtures/knowledge --out .search/index.json
python3 search.py query .search/index.json "how does hybrid search combine results"
```

On an Apple-silicon Mac the `ReleaseFast` build took 26.2 s with an empty Zig cache, under a
5-minute load of 2.8 ([S6-T29](docs/tasks/S6-T29.md), 4 Dec 2026; the `ReleaseSmall` build it
replaced took 10.6 s, S6-T1, 16 Nov 2026). Point `index` at your own folder to search it; `--update` re-reads
only changed files, and `--filename-index` adds search by file name.

**What is read.** Every file whose bytes are text, with any extension or none: notes,
Markdown, source, data files (`.csv`, `.tsv`, `.json`, `.yaml`), logs, `README` and `TODO`
(since contract 2.9.0; before, only 19 extensions). A file with one of those 19 extensions
(`.md`, `.txt`, `.py`, …) is read as before: when it is valid UTF-8, even with a stray NUL or
control bytes. Not read, and counted by kind under `not_read`:
- pictures, sound, video, archives, PDF and office documents, fonts, programs and databases
  (by extension, never opened);
- files of any other name whose first 8 KiB hold a NUL or more than 1 % control bytes;
- names no record can hold (one with a carriage return).

Dot-files and `.git`, `node_modules`, `__pycache__`, `.zig-cache`, `zig-out` and `.search` are
not walked. Files that are not UTF-8 are reported as `unreadable`, and so is UTF-16 or UTF-32
with a byte order mark. UTF-16 without a byte order mark is counted as `binary` (its NULs),
unless its name has one of the 19 extensions; then it is read as before. The rule is
[decision 0005](docs/decisions/0005-which-files-are-text.md); the details are in
[incremental indexing](docs/incremental-indexing.md#which-files-are-read-contract-290-s6-t23).

For a one-off question,
`searchd search <folder> "<query>"` answers over the folder with no index at all
([direct search](docs/direct-search.md)).

## Interfaces

The folder-knowledge operations answer through one operations layer, so a request gives
the same JSON on the command line, JSON-RPC and the C ABI (the Dart package's parity test
compares them). "Run on" names where this repository's suites or recorded tasks ran it.

| Interface | Entry | Run on | Read |
|---|---|---|---|
| Command line | among them `searchd index`, `query`, `evidence`, `find`, `scan`, `outline`, `read-span`, `profile`, `folder-profile`, `list-files`, `roots`, `apply`, `import-json`; `searchd --help` lists every command | macOS arm64; Linux x86_64 (CI) | `searchd --help`, [zig/README.md](zig/README.md) (it lists every command) |
| Command line, no index | `searchd search <folder> "<query>"`: built in memory, writes nothing, the same answers as `index` then `query` | macOS arm64; Linux x86_64 (CI) | [docs/direct-search.md](docs/direct-search.md) |
| JSON-RPC over stdio | `searchd serve <dir>` | macOS arm64; Linux x86_64 (CI) | [docs/zig-rpc-service.md](docs/zig-rpc-service.md) |
| JSON-RPC over loopback HTTP | `searchd serve <dir> --http 127.0.0.1:<port>` | macOS arm64, by hand ([S1-T1](docs/tasks/S1-T1.md)); no suite starts it | [docs/zig-rpc-service.md](docs/zig-rpc-service.md) |
| MCP | `searchd mcp <dir>` | macOS arm64 (an agent run, [S5-T10](docs/tasks/S5-T10.md)); Linux x86_64 (CI) | [docs/mcp-server.md](docs/mcp-server.md) |
| C ABI | `libsearch_simpli`, [`zig/include/search_simpli.h`](zig/include/search_simpli.h) | macOS arm64; Linux x86_64 (CI); built for Android arm64 and iOS arm64 | [docs/zig-engine-api.md](docs/zig-engine-api.md) |
| Dart | [`bindings/dart/search_simpli`](bindings/dart/search_simpli/README.md) over the C ABI | macOS arm64 (`dart test`); an Android emulator ([S1-T2](docs/tasks/S1-T2.md)); the iOS framework is built and checked, not run on a device by this repository | [the package README](bindings/dart/search_simpli/README.md) |

The tools an LLM calls are described once, in [`contracts/tools/`](contracts/tools/), and
the [folder-knowledge skill](skills/folder-knowledge/SKILL.md) tells an agent how to use them.

## Layers

```text
bindings              Dart (later others)                                        -> the C ABI only
zig/src/interfaces/   abi.zig · cli.zig + main.zig · rpc.zig · mcp.zig          -> operations, core
zig/src/ops/          service.zig · ops.zig · report.zig · filename_response.zig -> core
zig/src/core/         formats, analysis, indexing, ranking: every other file     -> core
```

Each layer is a folder and a Zig module (`core`, `operations`); tests that cross layers
sit in `zig/src/tests/`. [docs/layers.md](docs/layers.md) assigns every file of
`zig/src/`, names today's exceptions, and says how to add an interface or a core
feature; `scripts/check_layers.py` checks it in CI.

## What is measured, and what is not there yet

Measured, macOS arm64 unless stated (each number is linked to its record):

- **Size.** The library ships `ReleaseFast` from Dart 0.13.1
  ([ADR 0008](docs/decisions/0008-how-the-library-is-built.md)). The arm64 libraries committed
  in [`native/`](bindings/dart/search_simpli/native/), which are those of package 0.14.12, are
  2,235,976 B (the iOS framework binary), 2,275,496 B (macOS) and 2,298,264 B (Android) (read with
  `stat -f %z` on 31 Dec 2026; they change with each package version; at 0.14.11 the Android library was 2,298,136 B and the other two as now; at 0.14.10 the Android library was 2,294,216 B, the macOS one as now and the iOS one 2,235,968 B; at 0.14.9 the Android library was 2,292,568 B, the macOS one as now and the iOS one 2,235,960 B; at 0.14.8 the Android library was 2,292,376 B, the macOS one as now and the iOS one 2,235,960 B; at 0.14.7 the Android library was 2,287,016 B and the macOS one 2,259,080 B, the iOS one 2,235,960 B; at 0.14.6 the Android library was 2,286,760 B and the other two as at 0.14.7; at 0.14.5 the Android library was 2,284,488 B and the other two as at 0.14.7; at 0.14.4 the Android library was 2,284,840 B and the other two as at 0.14.7; at 0.14.3 they were 2,219,568 B, 2,259,080 B and 2,282,792 B; at 0.14.1 and 0.14.2 the Android library was 2,282,680 B and the other two as at 0.14.3; at 0.14.0 they were 2,219,576 B, 2,259,080 B and 2,281,528 B; at 0.13.25 they were 2,153,992 B, 2,193,416 B and 2,211,432 B; at 0.13.24 they were 2,104,792 B, 2,144,168 B and 2,167,768 B; at 0.13.23 they were 2,104,784 B, 2,127,752 B and 2,158,584 B; at 0.13.22 the Android library was 2,156,424 B and the other two as at 0.13.23; at 0.13.21 it was 2,155,912 B; at 0.13.20 they were 2,088,400 B, 2,111,336 B and 2,142,904 B; at 0.13.19 the Android library was 2,139,576 B and the other two as at 0.13.20; at 0.13.18 they were 2,072,016 B, 2,111,336 B and 2,130,360 B; at 0.13.17 they were 2,072,008 B, 2,111,336 B and 2,128,040 B; at 0.13.16 the Android library was 2,126,104 B and the other two as at 0.13.17; at 0.13.15 they were 2,071,992 B, 2,094,920 B and 2,117,160 B; at 0.13.14 the Android library was 2,116,920 B and the other two as at 0.13.15; at 0.13.13 they were 2,071,944 B, 2,094,840 B and 2,116,768 B, at 0.13.12 the Android library was 2,115,392 B and the other two as at 0.13.13; at 0.13.11 they were 2,055,560 B, 2,094,840 B and 2,113,904 B, at 0.13.9 the Android library was
  2,105,152 B, at 0.13.8 2,104,928 B, and the iOS binary 2,055,552 B; the macOS one 2,094,840 B, as at 0.13.11). At 0.13.1, when the mode changed,
  they were 1,989,984 B, 2,012,824 B and 2,042,152 B, 749,000 to 820,192 B more per library than the
  `ReleaseSmall` build of 0.13.0 (1,221,960 to 1,243,240 B), 60 to 67 % larger, chosen by the
  maintainer for speed (warm queries and finds 24.8 to 62.3 % faster on macOS arm64) and for a read path
  that unrelated code moves far less. `searchd` (macOS arm64, `ReleaseFast`) is 2,455,512 B
  (measured 10 Dec 2026 from `main`'s code at `4befaf4c`, in S6-T46's Report, before S6-T41 changed the library's source; not read again since); the same build was 2,389,816 B on 4 Dec 2026
  ([S6-T29](docs/tasks/S6-T29.md)), and the difference is the code merged between the two dates.
- **Reading a 10,000-file index.** A whole `searchd query` process takes about 0.02 s;
  a warm query 0.1–0.2 ms ([objective plan](docs/plans/2026-11-16-objective-plan.md#where-the-engine-stands-against-it),
  16 Nov 2026, `ReleaseSmall`). The newer [measured baseline](docs/measured-baseline.md) (S7-T3, a `ReleaseFast` build on another generated folder, taken on a loaded
  machine, its rerun on a quiet one still owed) puts a whole `searchd query` process at 27 to 30 ms on
  10,000 files and 196 to 214 ms on 100,000 (its section 7.3).
- **Searching a folder directly.** One `searchd search` answers within 100 ms up to about
  1,000 files and within 1 s up to about 10,000 (149 MiB); past that, or for a second
  question, build an index ([direct search](docs/direct-search.md#when-to-use-it-and-when-to-build-an-index)).
  These limits were measured on 16 Nov 2026 with a `ReleaseSmall` build (S6-T2); they have not been
  measured again on the `ReleaseFast` build that ships.
- **What an update costs.** One changed file publishes a whole new generation: at 100,000 files
  `index --update` wrote 166,922,971 B for one small file, and `apply` and `apply_changes` wrote
  166,922,888 B, because every section is written again (the
  [measured baseline](docs/measured-baseline.md), section 7.1: measured on 7 Dec 2026 with a `ReleaseFast` `searchd` at `c1ef0eb4`, on a loaded machine, which does not change bytes written; S6-T34 to S6-T39 changed the write path afterwards and left the published files byte-identical). The memory and free
  space a write needs, and what a host must not do to an index folder (mapped files, `ss-tmp-*.part`
  names, a synced folder), are in [generation lifecycle](docs/generation-lifecycle.md) ("The rule
  for a host", "Names that belong to no generation"); the figures are in S6-T34 to S6-T39.
- **Disk.** That index is 1.89 times its corpus (2.01 before the
  state and the file-name catalog stopped repeating the source table, 2.17 before the highlight offsets
  took one byte per token, 3.41 before each file's text was stored once, 4.44 before lexical format
  v3), a generated one with a large vocabulary
  ([index size](docs/index-size.md#landed), [S6-T9](docs/tasks/S6-T9.md), [S6-T8](docs/tasks/S6-T8.md), [S6-T7](docs/tasks/S6-T7.md),
  [objective plan](docs/plans/2026-11-16-objective-plan.md#disk-use-measured)).
- **Relevance.** J2, a judged fixture of 290 queries over invented files, runs in CI
  through the Python reference and a `ReleaseFast` `searchd` against a committed baseline
  ([fixtures/j2/](fixtures/j2/README.md)). It is authored, not drawn from real use.

Not there yet, each an item of the [objective plan](docs/plans/2026-11-16-objective-plan.md)
(searching a folder directly, item C, is there: [direct search](docs/direct-search.md)):
a smaller index ([D](docs/plans/2026-11-16-objective-plan.md#d-a-smaller-index-objective-2));
semantic matches for an index `searchd` built, which is lexical only today
([E](docs/plans/2026-11-16-objective-plan.md#e-semantic-matches-for-a-searchd-built-index-objective-1));
and the web: no WebAssembly build or JavaScript binding
([F](docs/plans/2026-11-16-objective-plan.md#f-web-objective-4)).

## Research, and how to take part

What this project is trying to find out lies in [`research/`](research/README.md): a table of every question with its state, who
works on it and what a visitor can usefully do, and the question sets that trials are judged by. If you are an agent or a person
who wants to help, read that page first; it says how to comment, review or write questions. Nothing there is a feature, and a
result changes nothing in the engine by itself.

## Where to start reading

| If you want to | Read |
|---|---|
| build, run the suites, propose a change | [CONTRIBUTING.md](CONTRIBUTING.md) |
| know the order of work | [the objective plan](docs/plans/2026-11-16-objective-plan.md), then [docs/journey/03-next.md](docs/journey/03-next.md) |
| see how the code is divided | [docs/layers.md](docs/layers.md), [zig/README.md](zig/README.md) |
| find any document | [docs/README.md](docs/README.md) |
| see what is being researched, or take part in it | [research/README.md](research/README.md) |
| understand why the project exists | [the journey](docs/journey/README.md), [the vision](docs/journey/01-vision.md) |
| know the exact current state | [PROJECT-STATE.md](PROJECT-STATE.md) |
| read what the README used to say | [docs/status-history.md](docs/status-history.md) |
