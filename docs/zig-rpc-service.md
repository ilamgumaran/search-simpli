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

`init-demo` exercises the real writer lease, immutable section encoders, manifest, and atomic publisher. `serve` opens `MANIFEST`, allocates bounded workspaces from declared counts, validates and decodes both sections, then serves newline-delimited JSON-RPC 2.0 on standard input/output.

## Methods

The first four match the Python reference:

- `search_knowledge`
- `read_chunk`
- `list_sources`
- `index_status`

Contract 2.0.0 (S3-T4) adds the folder-knowledge methods `find`, `outline`, `read_span`, `list_files`, `roots`, and `apply_changes` only under `serve --allow-write` (`docs/tool-protocol.md` has every parameter; `contracts/tool-request.schema.json` version 2 every request shape). Their results are produced by `zig/src/ops/ops.zig`, the same code the C ABI and `searchd <command> --json` use, so the three are byte-identical (the parity tests: `tests/test_folder_surfaces.py` for the CLI and the server, `bindings/dart/search_simpli/test/parity_test.dart` for all three with the Dart binding).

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

`apply_changes` publishes one new generation into the served directory under `WRITER.LOCK` and, when it succeeds, the server reopens the index before the next request, so reads see the new generation. A generation published by another process is followed too: before each request the server checks `MANIFEST` and reopens when it was replaced, and answers `-32005` "index not available" while the index is gone ([mcp-server](mcp-server.md), [generation lifecycle](generation-lifecycle.md)). Another writer holding the lock answers `-32006`; a stale `expect_generation` `-32602` "Invalid params: stale: generation is M"; `file` changes need `--allow-file-reads`.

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

The service never invents or silently hashes a query vector. A caller or sidecar must embed the query using the model id reported by `index_status`, then supply exactly the recorded dimensions. Missing, nonnumeric, nonfinite, or wrong-sized vectors return JSON-RPC `-32602`.

Lexical mode needs no vector. A snapshot with zero vector dimensions safely reduces hybrid behavior to lexical retrieval.

This keeps model inference replaceable and prevents the Zig index format from depending on one neural runtime.

## Scope and security

- Path scope is applied before component rank assignment.
- `read_chunk` accepts the same optional path prefix; out-of-scope ids are indistinguishable from unknown ids.
- Unknown methods and parameters are rejected.
- There is no arbitrary file read, shell, or reindex RPC; the one write (`apply_changes`) exists only with `--allow-write`.
- **A request is shorter than 8 MiB (8,388,608 bytes)** (S6-T32; `rpc.max_line_bytes`, the one limit of `searchd serve` over standard input, of `searchd serve --http` (the body) and of `searchd mcp`). A line of that many bytes or more is answered with one `-32700` error (`id` null, the message gives the limit in bytes and says to split the request or send it another way), skipped up to its newline, and the next request is read; a last line with no newline is answered the same way and the server ends at the end of its input. Over `--http` a body of that size or more is answered with status **413** and the same error body, written before any of the body is read; the server then reads and drops up to 64 MiB of the body (or until the client closes, or sends nothing for the idle limit), closes that connection and goes on. Past 64 MiB of body the server stops reading and closes, so a client still sending may see a reset and not the 413. A connection that sends no byte for 30 seconds while the server reads its headers or its body is answered **408** (a JSON-RPC error body, `-32700`) where an answer can still be written, and closed; the server then accepts the next connection (it takes one at a time). A `Content-Length` larger than the body sent is the same case. The limit is 30 s and applies to each wait for bytes, not to a request as a whole: a client that sends one byte every 29 s keeps the connection (and, the server taking one connection at a time, every other client waiting) for as long as it likes, and N silent connections hold the server N times the limit; the listener is loopback only, so such a client is a process on the same machine. The environment variable `SEARCH_SIMPLI_HTTP_IDLE_MS` exists for tests: it takes a whole number of milliseconds from 1 to 600,000, anything else (empty, zero, negative, not a number, larger) means 30 seconds, and only this HTTP front end reads it. A body from 64 KiB up to the limit is answered with its own answer (before S6-T32 it was `-32700` "Parse error"). The batch caps of `apply_changes` (10,000 changes, 10 MiB a file, 512 MiB a batch) are per batch, not per line: file bytes travel as base64, so a line holds about 6 MiB of file content. A larger batch goes in several smaller requests, through `searchd apply`, as `file` changes with `--allow-file-reads` (a short line whatever the file's size), or through the library. Measured peak resident size depends on the shape of the request, not only on its length, and a write's peak follows the whole index, not the size of the write (every update publishes a complete new generation: [S7-T3](tasks/S7-T3.md)): a line of 7,468,330 bytes holding 1,000 files of 5.5 KB peaked at 141.0 MiB on `searchd mcp` and 166.0 MiB on `searchd serve` (measured before S6-T33); one 6 MiB file (8,388,000 characters of base64; random words of 4 to 9 letters) onto a small index peaked at 239.8 MiB on `serve` and on `mcp`, the third distinct 6 MiB file onto a generation of 30 MiB at 532.8 MiB, and the twentieth onto one of about 300 MiB at 3,241 MiB (text of ten repeated words peaked at 151.4 MiB and the validator's text of S6-T32 at 432.6 MiB, both before S6-T33: the figure depends on how many distinct words the text has). **What stays after a write is the served generation and the 8 MiB request buffer, and no more** (S6-T33): the write's working memory (the parsed request, the copy of it, the index being built) and the previous generation's memory come from an allocator that unmaps on free (`std.heap.page_allocator`), the request's arena is freed before the reload, and the reload frees the old generation, so none of it stays in the process. Measured on `serve` and `mcp` (macOS arm64, ReleaseFast): 20 writes of the same 6 MiB file left the process at 69.7 MiB after the first and 69.9 MiB after the twentieth; 20 different 6 MiB files left it at 69.7, 126.2, 181.3, 235.6 and 289.1 MiB after the first five and 1,057 MiB after the twentieth (a served generation of about 300 MiB: three to five times the size of its section files); 200 reads after the last write changed it by 0.4 MiB. Before S6-T33 five different 6 MiB files left it at 2,358 MiB and twenty identical writes at 311 MiB, because `malloc` kept the freed blocks. **A host can plan with this:** a write-enabled server needs memory for the served generation (three to five times the size of its section files, plus 8 MiB) and, while a write runs, for that write's peak, which grows with the index (about 240 MiB for one 6 MiB file on a small index, and 11 to 18 times the generation it lands on in the runs above for a large one); after the write only the generation stays, and the size does not climb across writes beyond the index's own growth. A request over `--http` with no `Content-Length`, or a chunked body, is read as an empty body and answered 200 `-32700` "Parse error". Over `--http`, the response buffer grows as needed (a `read_span` answer can hold 256 KiB).

Path prefix remains a caller-selected scope rather than authorization. Persisted document labels now filter both vector and lexical candidates, and raw search/read/list methods accept bounded internal principal labels. The LLM-facing gateway injects configured labels and rejects caller forgery. Authentication, identity-derived labels, label-aware lexical statistics or tenant isolation, and audit logs still remain.

## Runtime ownership

The process allocates section bytes and engine workspaces once from manifest-declared counts. Each request uses those fixed arrays plus a short-lived parsing arena. The current loop is single-threaded, which avoids workspace races and creates a clear baseline for later reader pools.

## Remaining production work

- plug in a real query-embedding sidecar/provider;
- authenticated identity-to-label derivation and filter-aware statistics or tenant isolation;
- request/result size and deadline policy beyond the line limit;
- structured logs, metrics, and tracing;
- concurrent read workers with snapshot-safe workspaces;
- MCP or HTTP framing if stdin/stdout is not the chosen deployment surface.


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
