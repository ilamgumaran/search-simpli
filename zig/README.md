# The Zig engine

This folder holds the search engine: `searchd`, a command line that also serves JSON-RPC and MCP, and the C ABI library `search_simpli` that the Dart package and other hosts load. What it does, as of contract 2.11.0 (10 Dec 2026): it indexes a folder of text, Markdown and source files into immutable, checksummed generations, and answers lexical (BM25) queries, with a vector channel and reciprocal-rank fusion for an index that holds vectors, with cited evidence. [The architecture document](../docs/architecture.md), "As built", is the overview.

| Folder | Holds |
|---|---|
| `src/core/` | The core: formats, indexing, search, the writer. It knows no interface (module `core`). |
| `src/ops/` | Operations every interface calls (module `operations`, imports `core`). |
| `src/interfaces/` | The interfaces: `main.zig` and `cli.zig` are `searchd`, `rpc.zig` is `serve`, `mcp.zig` is `mcp`, `abi.zig` is the C ABI library. |
| `src/tests/` | Tests, benchmarks and tools that cross layers. |
| `include/` | `search_simpli.h`, the C ABI header. |
| `tests/` | `abi_test.c`, the C conformance harness. |

The layer rules are in [layers](../docs/layers.md); `scripts/check_layers.py` enforces them.

## Build and test

Use Zig 0.16.0, exactly.

```sh
cd zig
zig build test                       # the unit tests: one step each for core, operations, interfaces, tests, profile and fastmem
zig build test-abi                   # the C ABI conformance harness (tests/abi_test.c)
zig build -Doptimize=ReleaseFast     # searchd, in zig-out/bin/
zig build lib                        # the static and shared C libraries for macOS arm64, iOS arm64, Android arm64 and Linux x86_64, under zig-out/lib/<target>/
zig build run -- --help              # every command
```

`zig build lib` needs the iPhoneOS SDK (macOS with Xcode) for the iOS target and `SS_ANDROID_NDK` for the Android one; without them it skips those and says so. Shipped Dart libraries are built by `bindings/dart/search_simpli/tool/build_native.sh`. [CONTRIBUTING](../CONTRIBUTING.md) lists every check the repository runs.

## Use it

From the repository root, after a `ReleaseFast` build:

```sh
./zig/zig-out/bin/searchd index fixtures/knowledge --out .search/demo
./zig/zig-out/bin/searchd query .search/demo "how does hybrid search combine results" --top-k 2
./zig/zig-out/bin/searchd serve .search/demo     # JSON-RPC on standard input and output
```

`searchd --help` lists the commands: `index`, `query`, `evidence`, `find`, `scan`, `outline`, `read-span`, `profile`, `folder-profile`, `list-files`, `roots`, `apply`, `search` (no index), `import-json`, `serve`, `mcp`, `init-demo`, `demo` and `benchmark`. The references:

- C ABI: [zig-engine-api](../docs/zig-engine-api.md) and the header's comments.
- JSON-RPC: [zig-rpc-service](../docs/zig-rpc-service.md), [tool-protocol](../docs/tool-protocol.md); MCP: [mcp-server](../docs/mcp-server.md).
- Searching a folder with no index: [direct-search](../docs/direct-search.md).
- What a host must do about an index folder: [generation-lifecycle](../docs/generation-lifecycle.md).
- Formats: [docs/README.md](../docs/README.md), "Persistence".

A benchmark or tool of `src/core/` runs on its own, from the repository root:

```sh
zig run -OReleaseFast zig/src/core/find_bench.zig -- INDEX_DIR [MODE ...]
zig run -OReleaseFast zig/src/core/nfc_bench.zig -- FILE [RUNS]
zig run -OReleaseFast zig/src/core/nfc_dump.zig -- IN OUT
```

A benchmark of `src/tests/` imports the modules, so name them (`-lc` where the benchmark's own usage line has it; `scripts/mcp_overhead.py` builds this command):

```sh
zig run -lc -OReleaseFast --dep core --dep operations -Mroot=zig/src/tests/fold_bench.zig \
  --dep core -Moperations=zig/src/ops/operations.zig -Mcore=zig/src/core/core.zig -- INDEX
```

The same form runs `filename_bench.zig`, `fuzzy_bench.zig`, `title_field_bench.zig` and `mcp_bench.zig` (without `-lc`) with their own arguments.

## Limits that are still true

- **Quoted queries to `query`, `evidence` and `search_knowledge` do not enforce phrase order.** The quotes are ignored: on a two-file test (one file with "quiet river", one with "river quiet") `query '"quiet river"'` returned both files, exactly as the unquoted query did. For an exact phrase use `find` (or the `find` method), which returned only the file holding the words in order.
- An index that `searchd index` or `ss_index_folder` builds holds no vectors, so it answers lexically. A vector query needs a snapshot with vectors (from `import-json`) and a query vector that the caller supplies: the raw service never embeds text. `zig_gateway.py` at the repository root is the reference's text-only gateway ([query-embedding-gateway](../docs/query-embedding-gateway.md)); the neural evidence is diagnostic, not production-ready.
- Every write publishes a whole new generation: there is no write-ahead log or delta segment ([incremental-indexing](../docs/incremental-indexing.md)). The postings carry no skip data or block maxima ([postings-design](../docs/postings-design.md)).
- Nothing may change an index's files in place while a handle is open or a write runs; the index must not live in a synced or backed-up folder ([generation-lifecycle](../docs/generation-lifecycle.md)).
- Path scope, roots and labels narrow what a caller sees; they are not authentication ([authorization](../docs/authorization.md)).
- Measured on macOS arm64; Linux x86_64 runs the suites in CI; Android and iOS are built, not measured ([measured-baseline](../docs/measured-baseline.md)).
