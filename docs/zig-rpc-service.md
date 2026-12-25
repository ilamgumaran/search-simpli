# Zig JSON-RPC search service

Status: implemented in `zig/src/ops/service.zig`, `zig/src/interfaces/rpc.zig`, and the `searchd serve` command.

## Live persistent demo

With Zig 0.16.0:

```sh
cd zig
# init-demo publishes generation 1, so into a fresh directory: over an
# existing /tmp/searchd-demo it is refused (StaleGeneration, S6-T21);
# the demo already there serves as it is.
zig build run -- init-demo /tmp/searchd-demo
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"index_status","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"search_knowledge","params":{"query":"BM25 ranking","retrieval_mode":"lexical","path_prefix":"guides/","top_k":1}}' \
  '{"jsonrpc":"2.0","id":3,"method":"search_knowledge","params":{"query":"hybrid ranking","retrieval_mode":"hybrid","path_prefix":"guides/","query_vector":[1,0],"candidate_k":2,"top_k":1}}' \
  | zig build run -- serve /tmp/searchd-demo
```

`init-demo` exercises the real writer lease, immutable section encoders, manifest, and atomic publisher. `serve` opens `MANIFEST`, maps the documents and lexical sections (S6-T35) and allocates the decoded dictionary and workspaces from declared counts, then serves newline-delimited JSON-RPC 2.0 on standard input/output.

## Methods

The first four match the Python reference:

- `search_knowledge`
- `read_chunk`
- `list_sources`
- `index_status`

Contract 2.0.0 (S3-T4) adds the folder-knowledge methods `find`, `outline`, `read_span`, `list_files`, `roots`, and `apply_changes` only under `serve --allow-write` (`docs/tool-protocol.md` has every parameter; `contracts/tool-request.schema.json` version 2 has the request shapes of the methods to 2.0.0). Contract 2.10.0 (S6-T24) adds `scan` ([scan](scan.md)), and contract 2.11.0 (S6-T28) adds `profile` and `folder_profile` ([profile](profile.md)); all three are read-only, take the same scope as the other reads, have their request and result schemas in `contracts/tools/` (`scan.request.schema.json`, `profile.request.schema.json`, `folder_profile.request.schema.json` and the matching `.result` files; `contracts/tool-request.schema.json` lists only the 2.0.0 methods), and are dispatched in `rpc.zig` to the same `ops.zig` functions the C ABI's `ss_scan`, `ss_profile` and `ss_folder_profile` call. Their results are produced by `zig/src/ops/ops.zig`, the same code the C ABI and `searchd <command> --json` use, so the three are byte-identical (the parity tests: `tests/test_folder_surfaces.py` for the CLI and the server, `bindings/dart/search_simpli/test/parity_test.dart` for all three with the Dart binding).

```sh
searchd apply /tmp/folders --changes changes.json
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"roots","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"find","params":{"query":"tide table","page_size":3}}' \
  | searchd serve /tmp/folders --roots school,home
```

### Scope from the command line

`serve <dir> [--roots a,b] [--labels l1,l2] [--allow-write] [--allow-file-reads]`. `--roots` bounds every request's roots (a request's `roots` narrows them, never widens them); `--labels` are the trusted principal labels, and once given a request may not state `principal_labels` (`-32602`). Without `--labels` the raw service keeps accepting a request's `principal_labels`, bounded as before (at most 64, 1–256 bytes each, no NUL or line break, no repeats). `index_status` counts over that scope only (S3-T3's whole-index counts are gone); `read_chunk` and `list_sources` go through it too, and `search_knowledge` takes the scoped path when roots are named.

### Writes

`apply_changes` publishes one new generation into the served directory under `WRITER.LOCK` (unless it changes nothing: then the generation stays and the report ends with `"published": false`) and, when it publishes, the server reopens the index before the next request, so reads see the new generation; after an update that kept its generation the server does not reopen (S6-T56). A generation published by another process is followed too: before each request the server checks `MANIFEST` and reopens when it was replaced, and answers `-32005` "index not available" while the index is gone ([mcp-server](mcp-server.md), [generation lifecycle](generation-lifecycle.md)). Another writer holding the lock answers `-32006`; a stale `expect_generation` `-32602` "Invalid params: stale: generation is M"; `file` changes need `--allow-file-reads`.

Responses preserve the common evidence contract: chunk id, path/line citation, content, fused score, component ranks/scores, index generation/analyzer/model metadata, and the grounding policy.

## Search parameters

| Parameter | Meaning |
|---|---|
| `query` | required query text |
| `retrieval_mode` | `lexical`, `vector`, or `hybrid`; default `hybrid` |
| `query_vector` | required for vector/hybrid when the snapshot has vector dimensions |
| `top_k` | final result count, 1–100; default 5 |
| `candidate_k` | maximum candidates retained independently from each channel, at least `top_k`, at most 10,000; default 100 |
| `path_prefix` | optional path scope applied before lexical/semantic ranks |

Candidate depth is visible because it affects fusion. In the three-document demo, admitting a weak semantic rank 3 can narrowly help a lexical result; `candidate_k: 2` excludes that tail contribution and returns the document supported near the top of both channels.

## Query embedding boundary

The service never invents or silently hashes a query vector. A caller or sidecar must embed the query using the model id reported by `index_status`, then supply exactly the recorded dimensions. In `vector` or `hybrid` mode on an index with vectors, a missing, nonnumeric, nonfinite, or wrong-sized vector returns JSON-RPC `-32602`; lexical mode, and an index with zero vector dimensions, do not check `query_vector`.

Lexical mode needs no vector. A snapshot with zero vector dimensions safely reduces hybrid behavior to lexical retrieval.

This keeps model inference replaceable and prevents the Zig index format from depending on one neural runtime.

## Scope and security

- Path scope is applied before component rank assignment.
- `read_chunk` accepts the same optional path prefix; out-of-scope ids are indistinguishable from unknown ids.
- Unknown methods and parameters are rejected.
- There is no arbitrary file read, shell, or reindex RPC; the one write (`apply_changes`) exists only with `--allow-write`.
- **A request is shorter than 8 MiB (8,388,608 bytes)** (S6-T32; `rpc.max_line_bytes`, the one limit of `searchd serve` over standard input, of `searchd serve --http` (the body) and of `searchd mcp`). A line of that many bytes or more is answered with one `-32700` error (`id` null, the message gives the limit in bytes and says to split the request or send it another way), skipped up to its newline, and the next request is read; a last line with no newline is answered the same way and the server ends at the end of its input. Over `--http` a body of that size or more is answered with status **413** and the same error body, written before any of the body is read; the server then reads and drops up to 64 MiB of the body (or until the client closes, or sends nothing for the idle limit), closes that connection and goes on. Past 64 MiB of body the server stops reading and closes, so a client still sending may see a reset and not the 413. A connection that sends no byte for 30 seconds while the server reads its headers or its body is answered **408** (a JSON-RPC error body, `-32700`) where an answer can still be written, and closed; the server then accepts the next connection (it takes one at a time). A `Content-Length` larger than the body sent is the same case. The limit is 30 s and applies to each wait for bytes, not to a request as a whole: a client that sends one byte every 29 s keeps the connection (and, the server taking one connection at a time, every other client waiting) for as long as it likes, and N silent connections hold the server N times the limit; the listener is loopback only, so such a client is a process on the same machine. The environment variable `SEARCH_SIMPLI_HTTP_IDLE_MS` exists for tests: it takes a whole number of milliseconds from 1 to 600,000, anything else (empty, zero, negative, not a number, larger) means 30 seconds, and only this HTTP front end reads it. A body from 64 KiB up to the limit is answered with its own answer (before S6-T32 it was `-32700` "Parse error"). The batch caps of `apply_changes` (10,000 changes, 10 MiB a file, 512 MiB a batch) are per batch, not per line: file bytes travel as base64, so a line holds about 6 MiB of file content. A larger batch goes in several smaller requests, through `searchd apply`, as `file` changes with `--allow-file-reads` (a short line whatever the file's size), or through the library. Measured peak resident size depends on the shape of the request, not only on its length, and a write's peak follows the whole index, not the size of the write, because every update rebuilds and publishes a complete new generation (the update design: [S7-T3](tasks/S7-T3.md); S6-T34 made the peak smaller, below). Two shapes were measured, both on macOS arm64, ReleaseFast. One large file of random words of 4 to 9 letters (one 6 MiB file, 8,388,000 characters of base64) peaked at 239.8 MiB on `serve` and on `mcp` onto a small index, and at 532.8 MiB for the third distinct such file onto the 30 MiB of section files the first two made: 11 to 18 times the section files of the generation it lands on. Many small files in slices (a Python process calling the library, 2,000 new files of 1 to 3 KB a call, the folder growing to 24,000 files) peaked at 904.7 MiB at the twelfth call before S6-T34 (903.2 MiB measured again, 9.7 times the 93 MiB of section files the call wrote, growing by 65 to 77 MiB per slice) and peaks at 326.5 MiB with it (3.5 times those files; footprint, a Python process that itself holds 38 MiB; measured on the committed library, three runs). The peak grows by about 20 MiB per slice of 2,000 small files on average (17.3 MiB over slices 2 to 12 and 21.5 over slices 13 to 24 of one run), single slices by up to about 40; it was 577.7 MiB at 48,000 files. A line of 7,468,330 bytes holding 1,000 files of 5.5 KB peaked at 141.0 MiB on `searchd mcp` and 166.0 MiB on `searchd serve` (measured before S6-T33). The figure depends on how many distinct words the text has (ten repeated words: 151.4 MiB for the 6 MiB file; the S6-T32 validator's text: 432.6 MiB, both before S6-T33). **What stays in a server (`serve`, `serve --http`, `mcp`) after a write is the served generation and the 8 MiB request buffer, and no more** (S6-T33, by the measurements below): the write's working memory (the parsed request, the copy of it, the index being built) and the previous generation's memory come from an allocator that unmaps on free (`std.heap.page_allocator`), the request's arena is freed before the reload, and the reload frees the old generation, so none of it stays in the process. **A process that calls the library keeps no more, since S6-T34.** Until then the core took its build scratch from Zig's `smp_allocator`, which does not give its slabs back, and a library host with nothing open held 242 MiB after 24,000 files in slices of 2,000 (about 15 MiB per slice); the scratch now comes from memory that is unmapped when the write ends, and the same host stands 22.9 MiB above where it began after twelve slices (60.8 MiB against 37.9 MiB before the first). **A handle is the exception that is the host's choice:** what `ss_open` loads is unmapped at `ss_close` (S6-T34; an open and a close after each of eight slices left a Python process at 61.0 MiB, 954.7 before, and a Dart one at 224.4 MiB, 996.8 before), but **an open handle holds the decoded dictionary and posting lists and maps the two large section files instead of reading them** (S6-T35; macOS arm64, physical footprint of a fresh process after `ss_open`): **211.5 MiB at 24,000 small files of invented words with a number** (almost every term occurs once, the case that holds most; 299.3 MiB before the mapping (these figures, 211.5 and 91.1 before, are those of `tests/test_library_memory.py`; the S6-T35 Report's `measure_open.py` gave 211.4 and, for `main`, 91.2: two measurements, [S6-T35](tasks/S6-T35.md)), section files 92.9 MiB), **29.5 MiB at 24,000 files of Zipf-weighted words, as in text** (91.1 before; section files 66.7 MiB) and 344.4 MiB at 2,000 files of 20 to 60 KB (488.5 before). It still grows with the index: by 0.43 MiB for each MiB of section files on the text-like corpus and 2.3 on the term-heavy one (8.7 MiB per 1,000 files; the dictionary, which grows with the number of distinct terms, is what is left), and the mapped pages are counted in the resident size `ps` shows (the open reads them once for the checksum) and not in the physical footprint, as measured on macOS (not measured on a phone, Linux or Android). With one handle kept open across twelve slices of 2,000 term-heavy files a Python process peaked at 520.2 MiB at the twelfth slice (600.4 before) and held 271.9 MiB after it (359.4); the Dart figures (531.2 and 771.9 MiB) were not measured again. Under memory pressure the system may drop the mapped pages and a later query faults them back (+1 ms on a 31 ms pass of 200 queries with the file cache warm; with a cold cache the storage's read time, not measured). Never let anything rewrite, truncate, restore or sync an index's files in place while a handle is open or while a write is running (S6-T37) (close it first; keep the index on storage that stays): on Linux and Android a truncation can end the process with a bus error and a rewrite in place may be read unchecked (from POSIX, not measured), a read error of the storage ends the process (from the mapping's semantics; not measured) (also inside `ss_open`), and on macOS one measurement of a truncation and a same-length rewrite changed no answer ([generation lifecycle](generation-lifecycle.md)); on a phone, under a file protection class that locks with the screen, a handle open at the lock may end the process at its next read (not measured). `ss_close` twice, or any use of a handle after `ss_close`, is undefined (it now usually faults, where it used to abort), and a host that keeps one open across its writes pays that as well. Measured on `serve` and `mcp`: 20 writes of the same 6 MiB file left the process at 69.7 MiB after the first and 69.9 MiB after the twentieth; five different 6 MiB files left it at 69.7, 126.2, 181.3, 235.6 and 289.1 MiB after each; 200 reads after the last write changed it by 0.4 MiB; the library host in slices of 2,000 files stood at 60.8 MiB after 24,000 files (S6-T34; 242 MiB after S6-T33), where `main` before S6-T33 stood at 1,786 MiB after 20,000 and passed 1,900 MiB in the next call. What stays, measured before S6-T35, was three to five times the size of the generation's section files on disk, plus 8 MiB (in memory, same shapes); since the two large section files are mapped, a server's footprint after its queries is 2.3 times the section files on the term-heavy corpus (213.7 to 214.4 MiB for 92.9 MiB at 24,000 files, `serve` and `mcp`), 0.5 on text-like words (32.3 MiB for 66.7) and 2.4 on 2,000 large files (347.7 for 144.5), measured with no write. Before S6-T33 five different 6 MiB files left the server at 2,358 MiB and twenty identical writes at 311 MiB, because `malloc` kept the freed blocks. **A write over `serve` pays for its fresh pages:** on a 20,002-document index adding one file took 60.5 ms with this change against 46.4 ms before (median of five alternating pairs of 50 writes, the answer read in chunks: +14.1 ms, +30 %), and the first read after the reload 0.6 ms more (6.55 against 5.93 ms), because the pages the write and the reload map are new to the process (9,284 minor page faults a write against 552), where the C allocator reused warm ones; later reads are the same. A process that calls `ss_apply_changes` pays too: one small file onto 20,002 documents took 43.8 ms against 39.5 ms before (about +12 %, 6,583 page faults a call against 76); growing slices were not slower. **A host can plan with this:** a write-enabled server (or a process that calls `ss_apply_changes`) needs memory for the served generation (by corpus, above: 0.5 to 2.4 times its section files since S6-T35, plus the process's own base; three to five times before) and, while a write runs, for that write's peak, which is 3.5 times the section files of the generation it lands on for slices of small files (326.5 MiB at 24,000 files, growing by about 20 MiB on average for each further slice of 2,000, single slices up to about 40) and still 17 times for one 6 MiB file of random words (about 270 MiB: a fresh build's peak is unchanged); larger files cost more, and **a host bounds the text it hands to one call**: the first write of 2,000 files of 20 to 60 KB each (about 80 MB of text in one call, onto an almost empty index) peaked at 1,819.5 MiB, which is the fresh build's peak and which this change does not touch, while the same files at 500 a call over six calls ended at 805.8 MiB against 1,738.7 MiB before; the peak grows with the whole index, because the previous generation's files are read whole, and **no upper bound is known**: a first scan of a large folder in slices needs memory in proportion to the folder (about 0.33 GB at 24,000 small files, and more beyond: not measured past that, and not measured on Linux or Android). After a write on a server or in a library host only the generation stays (and an open handle, above), and the size does not climb across writes beyond the index's own growth. A request over `--http` with no `Content-Length`, or a chunked body, is read as an empty body and answered 200 `-32700` "Parse error". Over `--http`, the response buffer grows as needed (a `read_span` answer can hold 256 KiB).

Path prefix remains a caller-selected scope rather than authorization. Persisted document labels now filter both vector and lexical candidates, and raw search/read/list methods accept bounded internal principal labels. The LLM-facing gateway injects configured labels and rejects caller forgery. Authentication, identity-derived labels, tenant isolation and audit logs still remain. Since S3-T3, BM25 counts over the roots and labels a request may see; a path prefix narrows candidates, not statistics ([authorization](authorization.md)).

## Runtime ownership

The server opens the generation with `snapshot_open.openScopedWith` (`rpc.zig`): the workspaces are allocated from the manifest-declared counts, the dictionary and posting lists of a version 3 section stay encoded in the section and are decoded when a query asks (S6-T48; the memory figures above are from before it, [zig-engine-api.md](zig-engine-api.md) has the handle's), and since S6-T35 the two large section files (documents and lexical) are mapped read-only instead of read into memory; the mappings are released when the generation is closed, on a reload and at the end of the process. A mapping the system refuses is not an error: that section is read as before. Each request uses those structures plus a short-lived parsing arena. Since S6-T31 the server follows the index: before each request it checks `MANIFEST` and reopens when it was replaced (see "Writes" above). The mapped files must not change while the server runs ([generation lifecycle](generation-lifecycle.md); the memory figures are under "Scope and security" above). The current loop is single-threaded, which avoids workspace races and creates a clear baseline for later reader pools.

## Remaining production work

- plug in a real query-embedding sidecar/provider;
- authenticated identity-to-label derivation and tenant isolation;
- request/result size and deadline policy beyond the line limit;
- structured logs, metrics, and tracing;
- concurrent read workers with snapshot-safe workspaces.

Done since this list was written: MCP framing (`searchd mcp`, S3-T6, [MCP server](mcp-server.md)), HTTP framing (`searchd serve --http`, loopback only), and the visible-scope statistics (S3-T3, [authorization](authorization.md)).


## Opt-in filename field (source contract 1.3.0)

`search_knowledge.params.search_field` accepts `content` (default), `filename`
or `both`. Filename modes require explicit lexical retrieval and a snapshot
built with `--filename-index`; body-only snapshots return rebuild guidance.
New results include the two `match_sections` with actual terms and separate
filename/content citations. Default content responses retain their original
shape. Since S6-T26 every `search_knowledge` result, under each field, ends
with `warnings`, the array `ss_query` reports for the same request
([tool protocol](tool-protocol.md#search_knowledge)). Source/native package status and examples are in the
[implementation handoff](tasks/directory-filename-implementation.md).
