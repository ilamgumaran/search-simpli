# The MCP server (`searchd mcp`)

Status: implemented (S3-T6, contract 2.0.0). CAP-19 FR-24, realizing
[CAP-13](requirements/cap-13-mcp-adapter.md). Code: `zig/src/interfaces/mcp.zig`; the
results come from `zig/src/ops/ops.zig`, the same code the RPC server, the CLI
`--json` and the C ABI answer through.

`searchd mcp` serves one published index to one Model Context Protocol host
over stdio. A desktop agent (or any MCP client) gets the read tools of the
[tool protocol](tool-protocol.md), described by the schemas in
[`contracts/tools/`](../contracts/tools/) ([tool schemas](tool-schemas.md)),
and the indexed files as read-only resources.

## Launching it

```sh
searchd mcp <index-dir> [--roots a,b] [--labels l1,l2] [--baseline] [--allow-write] [--allow-file-reads]
```

A host starts the binary as a child process and talks to it on its stdin and
stdout. A typical host configuration entry (the exact file and key names are
the host's own; the shape below is the common one):

```json
{
  "mcpServers": {
    "family-folder": {
      "command": "/path/to/searchd",
      "args": ["mcp", "/path/to/index", "--roots", "school,home"]
    }
  }
}
```

The index is any directory `searchd index` or `searchd apply` published
(`index` builds one from a folder; `apply` from host-fed changes,
[implementation §6](folder-knowledge-implementation.md)). The server opens
the current generation at start; if it cannot, it prints one line on stderr
and exits 1. It exits 0 when the host closes its stdin.

**It answers from the generation that is published now (S6-T31).** Before each
message the server asks the file system, with one `stat` of `MANIFEST` by path,
whether the file it opened is still the one in the folder (inode, size and
modification time in nanoseconds; recorded for the generation it opened, checked with a `stat` before and after the open, and the open is repeated, three times in all, if a publish landed during it).
If another process published a generation, or removed a file by publishing one
without it, the server opens the published generation before it answers, so
a removed file is no longer readable through `read_span`, `resources/read`,
`find`, `scan`, `search_knowledge` or `profile`, and a cursor or resource page
taken from the earlier generation is refused as stale. A response is answered
from one generation, the one current when its request was taken. When the index
is gone (no `MANIFEST`, no folder) or cannot be opened, the server closes the
generation it held and answers every `tools/call` with an `isError` result
holding `{"code":-32005,"message":"index not available: no MANIFEST in the index
folder; publish the index, then ask again"}` (or `the index could not be opened
(<error name>)`, `the index could not be read (<error name>)` (the `stat` failed for a reason other than a missing file) or `the index changed while it was being opened` in place of the first words), and `resources/list` and
`resources/read` with the same error as a JSON-RPC error; `initialize`, `ping`,
`tools/list` and notifications still answer. A `MANIFEST` whose `stat` is unchanged is trusted once it is more than 2 seconds old; within 2 seconds of its modification time the server also compares its bytes with those it recorded, so within 2 seconds of the published file's modification time a change of the file's bytes is noticed at the next request (what is not covered, including a same-identity swap during one open and a server clock ahead of the file system's timestamps, is in [generation lifecycle](generation-lifecycle.md)). While the index is not available `searchd mcp` still answers `-32601` for a method it does not know, as it does with the index there, and `index_status` answers the error rather than `ready: false`; `searchd serve` (standard input and `--http`) has no method that needs no index, so it answers every well-formed request, `ping` and an unknown method included, `-32005` first. The server sends no `notifications/resources/list_changed` when the published generation changes (`listChanged` is false): a client that cached `resources/list` keeps its copy. The next message tries again, so
publishing the index brings the answers back. For an index made by `searchd index`, "publish the index" means running `searchd index <folder> --out <index>` into the same index folder again; `searchd apply` onto a folder whose `MANIFEST` is gone is refused (`changes[0] names an undeclared root`). *Dated line, 1 January 2027 ([S8-T83](tasks/S8-T83.md), ruling 22): that holds only for a batch of files whose root it does not declare; a lone `remove_root` or an empty list is published, with 0 documents. Today a batch that declares it is published, and the index then holds that batch alone; see [the answer to pull request 46](vision/reviews/2027-01-01-pull-request-46-answered.md). What a batch should do there is open ([VQ-405](vision/open-questions.md)).* A server never creates an index that was not there when it started: `apply_changes` on a write-enabled server whose index is gone is refused with the same error. `searchd serve` (standard input
and `--http`) does the same, with the error as its JSON-RPC error. A library
handle (`ss_open`) is not a server: it keeps the generation it opened and the
host reopens it ([generation lifecycle](generation-lifecycle.md)).

| Flag | Effect |
| --- | --- |
| `--roots a,b` | Only these roots are visible, to every tool and resource. A call's own `roots` may narrow this, never widen it. Without it, every root. |
| `--labels l1,l2` | The principal's labels: a file whose root or own `required_labels` are not all held is invisible (and indistinguishable from an absent one). Without it, no labels: labelled files are invisible. |
| `--baseline` | CAP-13's read-only baseline: `tools/list` lists exactly `search_knowledge`, `read_chunk`, `list_sources`, `index_status`; no other tool and no resources (the `resources/*` methods are `-32601`). Cannot be combined with `--allow-write`. |
| `--allow-write` | Adds `apply_changes` (host-fed changes, one new generation per call, or none when the call changes nothing: the report then ends with `"published": false`). The server reads the new generation before the next message and does not reopen after a call that kept its generation. With `--roots` or `--labels` the server is a scoped writer (S4-T2): every change must name one of those roots and carry labels the principal holds; it cannot declare or change roots (`roots` must be empty), cannot read files (a `file` change is refused even with `--allow-file-reads`), cannot change a file's labels and cannot move or remove a file it cannot see. Each such call answers `invalid_argument` and publishes nothing. Without `--roots` and `--labels`, `--allow-write` is an index-administration grant. |
| `--allow-file-reads` | Lets `apply_changes` read `file` changes from disk (only with `--allow-write`); otherwise only `content_base64` changes are accepted. |

A usage error (an unknown flag, `--baseline --allow-write`,
`--allow-file-reads` alone, an empty list item) prints one line on stderr and
exits 2.

## The stdio contract

- **Framing.** Newline-delimited JSON-RPC 2.0, as MCP's stdio transport
  specifies: one message per line, UTF-8, no embedded newline. The server
  writes nothing but protocol messages to stdout; stderr carries only the
  start-up failure above or a fatal I/O error. Blank lines are ignored; a trailing CR
  is tolerated. A line of 8 MiB (8,388,608 bytes) or more is answered `-32700` (id null; the
  message gives the limit in bytes and says to split the batch or send it another
  way: S6-T32, the same text and limit as `searchd serve`) and skipped. A
  batch the engine accepts can be larger than a line (file bytes are base64: a
  line holds about 6 MiB of file content). Measured peak resident size depends on the shape of the request, not only on its length, and a write's peak follows the whole index, not the size of the write, because every update that changes something rebuilds and publishes a complete new generation (one that changes nothing writes nothing, since 2.12.0) (the update design: [S7-T3](tasks/S7-T3.md); S6-T34 made the peak smaller, below; S6-T37 made an update's smaller again: a write maps the previous generation's section files instead of reading them, so the twelfth 2,000-file slice onto 22,000 files rises 155 MiB where it rose 240, and it still grows with the index). Two shapes were measured, both on macOS arm64, ReleaseFast. One large file of random words of 4 to 9 letters (one 6 MiB file, 8,388,000 characters of base64) peaked at 239.8 MiB on `serve` and on `mcp` onto a small index, and at 532.8 MiB for the third distinct such file onto the 30 MiB of section files the first two made: 11 to 18 times the section files of the generation it lands on. Many small files in slices (a Python process calling the library, 2,000 new files of 1 to 3 KB a call, the folder growing to 24,000 files) peaked at 904.7 MiB at the twelfth call before S6-T34 (903.2 MiB measured again, 9.7 times the 93 MiB of section files the call wrote, growing by 65 to 77 MiB per slice) and peaks at 326.5 MiB with it (3.5 times those files; footprint, a Python process that itself holds 38 MiB; measured on the committed library, three runs). The peak grows by about 20 MiB per slice of 2,000 small files on average (17.3 MiB over slices 2 to 12 and 21.5 over slices 13 to 24 of one run), single slices by up to about 40; it was 577.7 MiB at 48,000 files. A line of 7,468,330 bytes holding 1,000 files of 5.5 KB peaked at 141.0 MiB on `searchd mcp` and 166.0 MiB on `searchd serve` (measured before S6-T33). The figure depends on how many distinct words the text has (ten repeated words: 151.4 MiB for the 6 MiB file; the S6-T32 validator's text: 432.6 MiB, both before S6-T33). **What stays in a server (`serve`, `serve --http`, `mcp`) after a write is the served generation and the 8 MiB request buffer, and no more** (S6-T33, by the measurements below): the write's working memory (the parsed request, the copy of it, the index being built) and the previous generation's memory come from an allocator that unmaps on free (`std.heap.page_allocator`), the request's arena is freed before the reload, and the reload frees the old generation, so none of it stays in the process. **A process that calls the library keeps no more, since S6-T34.** Until then the core took its build scratch from Zig's `smp_allocator`, which does not give its slabs back, and a library host with nothing open held 242 MiB after 24,000 files in slices of 2,000 (about 15 MiB per slice); the scratch now comes from memory that is unmapped when the write ends, and the same host stands 22.9 MiB above where it began after twelve slices (60.8 MiB against 37.9 MiB before the first). **A handle is the exception that is the host's choice:** what `ss_open` loads is unmapped at `ss_close` (S6-T34; an open and a close after each of eight slices left a Python process at 61.0 MiB, 954.7 before, and a Dart one at 224.4 MiB, 996.8 before), but **an open handle holds the decoded dictionary and posting lists and maps the two large section files instead of reading them** (S6-T35; macOS arm64, physical footprint of a fresh process after `ss_open`): **211.5 MiB at 24,000 small files of invented words with a number** (almost every term occurs once, the case that holds most; 299.3 MiB before the mapping, section files 92.9 MiB), **29.5 MiB at 24,000 files of Zipf-weighted words, as in text** (91.1 before; section files 66.7 MiB) and 344.4 MiB at 2,000 files of 20 to 60 KB (488.5 before). It still grows with the index: by 0.43 MiB for each MiB of section files on the text-like corpus and 2.3 on the term-heavy one (8.7 MiB per 1,000 files; the dictionary, which grows with the number of distinct terms, is what is left), and the mapped pages are counted in the resident size `ps` shows (the open reads them once for the checksum) and not in the physical footprint, as measured on macOS (not measured on a phone, Linux or Android). With one handle kept open across twelve slices of 2,000 term-heavy files a Python process peaked at 520.2 MiB at the twelfth slice (600.4 before) and held 271.9 MiB after it (359.4); the Dart figures (531.2 and 771.9 MiB) were not measured again. Under memory pressure the system may drop the mapped pages and a later query faults them back (+1 ms on a 31 ms pass of 200 queries with the file cache warm; with a cold cache the storage's read time, not measured). Never let anything rewrite, truncate, restore or sync an index's files in place while a handle is open or while a write is running (S6-T37) (close it first; keep the index on storage that stays): on Linux and Android a truncation can end the process with a bus error and a rewrite in place may be read unchecked (from POSIX, not measured), a read error of the storage ends the process (from the mapping's semantics; not measured) (also inside `ss_open`), and on macOS one measurement of a truncation and a same-length rewrite changed no answer ([generation lifecycle](generation-lifecycle.md)); on a phone, under a file protection class that locks with the screen, a handle open at the lock may end the process at its next read (not measured). `ss_close` twice, or any use of a handle after `ss_close`, is undefined (it now usually faults, where it used to abort), and a host that keeps one open across its writes pays that as well. Measured on `serve` and `mcp`: 20 writes of the same 6 MiB file left the process at 69.7 MiB after the first and 69.9 MiB after the twentieth; five different 6 MiB files left it at 69.7, 126.2, 181.3, 235.6 and 289.1 MiB after each; 200 reads after the last write changed it by 0.4 MiB; the library host in slices of 2,000 files stood at 60.8 MiB after 24,000 files (S6-T34; 242 MiB after S6-T33), where `main` before S6-T33 stood at 1,786 MiB after 20,000 and passed 1,900 MiB in the next call. What stays, measured before S6-T35, was three to five times the size of the generation's section files on disk, plus 8 MiB (in memory, same shapes); since the two large section files are mapped, a server's footprint after its queries is 2.3 times the section files on the term-heavy corpus (213.7 to 214.4 MiB for 92.9 MiB at 24,000 files, `serve` and `mcp`), 0.5 on text-like words (32.3 MiB for 66.7) and 2.4 on 2,000 large files (347.7 for 144.5), measured with no write. Before S6-T33 five different 6 MiB files left the server at 2,358 MiB and twenty identical writes at 311 MiB, because `malloc` kept the freed blocks. **A write over `serve` pays for its fresh pages:** on a 20,002-document index adding one file took 60.5 ms with this change against 46.4 ms before (median of five alternating pairs of 50 writes, the answer read in chunks: +14.1 ms, +30 %), and the first read after the reload 0.6 ms more (6.55 against 5.93 ms), because the pages the write and the reload map are new to the process (9,284 minor page faults a write against 552), where the C allocator reused warm ones; later reads are the same. A process that calls `ss_apply_changes` pays too: one small file onto 20,002 documents took 43.8 ms against 39.5 ms before (about +12 %, 6,583 page faults a call against 76); growing slices were not slower. **A host can plan with this:** a write-enabled server (or a process that calls `ss_apply_changes`) needs memory for the served generation (by corpus, above: 0.5 to 2.4 times its section files since S6-T35, plus the process's own base; three to five times before) and, while a write runs, for that write's peak, which is 3.5 times the section files of the generation it lands on for slices of small files (326.5 MiB at 24,000 files, growing by about 20 MiB on average for each further slice of 2,000, single slices up to about 40) and for one 6 MiB file of random words, which is a fresh build, about 270 MiB before S6-T36 (17 times; S6-T34's figure, for another text and the whole process) and 76 to 86 MiB over the start of a library call with it (S6-T36: macOS arm64, a Python host, this generator; 130 to 151 MiB without it, the same text); larger files cost more, and **a host bounds the text it hands to one call**: the first write of 2,000 files of 20 to 60 KB each (about 80 MB of text in one call, onto an almost empty index) peaked at 1,819.5 MiB, which was the fresh build's peak (S6-T36 brought it to 878 to 898 MiB over the start of the call, macOS arm64, 1,450 to 1,464 MiB without it; it still follows the text handed in), while the same files at 500 a call over six calls ended at 805.8 MiB against 1,738.7 MiB before; the peak grows with the whole index, because the previous generation's files are read whole, and **no upper bound is known**: a first scan of a large folder in slices needs memory in proportion to the folder (about 0.33 GB at 24,000 small files, and more beyond: not measured past that, and not measured on Linux or Android). After a write on a server or in a library host only the generation stays (and an open handle, above), and the size does not climb across writes beyond the index's own growth. Split it, use `searchd apply`, or `file` changes
  with `--allow-file-reads`. Batches (a JSON array) are not part of MCP: `-32600`.
- **Protocol revision.** Pinned: **`2025-11-25`** (`mcp.protocol_version`).
  `initialize` answers it whatever revision the client asked for (MCP's
  negotiation: the client disconnects if it cannot use it). The capabilities
  are `tools` (no list changes) and, outside `--baseline`, `resources` (no
  subscriptions, no list changes); `serverInfo` is `search-simpli` with the
  contract version; `instructions` summarize the search → read → cite loop
  ([the skill](../skills/folder-knowledge/SKILL.md) has the full text).
- **Lifecycle.** Before `initialize` only `ping` and `initialize` are
  answered; anything else is `-32600`. A second `initialize` is `-32600`.
  `notifications/initialized` is accepted; `notifications/cancelled` is
  accepted and ignored (each request is answered before the next line is
  read, so nothing is ever in flight); other notifications, and responses a
  client sends, are ignored. Request ids must be strings or integers.
- **Methods.** `initialize`, `ping`, `tools/list`, `tools/call`,
  `resources/list`, `resources/read`, `resources/templates/list`. Any other
  method is `-32601`. `params`, when present, must be an object (`-32602`).

### Tools

`tools/list` returns one page (a `cursor` is refused, `-32602`): the eleven
read tools in this order, `search_knowledge`, `read_chunk`, `list_sources`,
`index_status`, `find`, `outline`, `read_span`, `list_files`, `scan` (S6-T24,
[scan](scan.md); not in `--baseline`), `profile` and `folder_profile`
(S6-T28, contract 2.11.0, [profile](profile.md); not in `--baseline`), then
`apply_changes` with `--allow-write`. Each descriptor has `name`, `title`,
`description`, `inputSchema` (the tool's
`contracts/tools/<tool>.request.schema.json`, the same JSON value, built
into the binary at compile time), `outputSchema` (its `result` schema) and
`annotations` (`readOnlyHint` true and `openWorldHint` false for the reads;
`apply_changes` is destructive).

`tools/call` takes `name` and `arguments` (an object; absent means `{}`).

- **A result** carries the operation's canonical JSON, exactly what
  `searchd serve` returns as `result` for the method of the same name with
  the same params (and what the CLI's `--json` and the C ABI return for the
  folder operations), twice: as `structuredContent`, and serialized in the
  one `text` content block. `isError` is false. `search_knowledge`'s result
  ends, since S6-T26, with `warnings`, the array the C ABI's `ss_query`
  reports for the same request.
- **A refusal by the operation** (an unknown field, a value out of range, a
  stale cursor, an unknown or hidden file, a span over its limits) is a tool
  result with `isError: true` and one `text` block holding the RPC server's
  error object for the same request, for example
  `{"code":-32602,"message":"Invalid params: unknown field \"bogus\""}`
  (`-32602` invalid, `-32004` not found, `-32005` over a limit, or the index cannot serve the request, `-32006`
  writer busy, `-32603` internal). No `structuredContent` then.
- **A protocol error** is a JSON-RPC error: an unknown tool, or one the mode
  does not list (`apply_changes` without `--allow-write`, `find` under
  `--baseline`), is `-32602` "Unknown tool: <name>"; a missing `name` or
  non-object `arguments` is `-32602`.
- **The scope is never the caller's** (CAP-13 FR-13): a call whose arguments
  carry `principal_labels` or `query_vector` is refused (`isError`, `-32602`)
  before anything runs. An index with vectors therefore answers
  `search_knowledge` in `lexical` mode only (vector and hybrid need a
  `query_vector`, which a caller may not supply here); the family indexes
  have no vectors, where every mode is lexical.

### Resources

Indexed files whose bytes the index retained, outside `--baseline`:

- `resources/templates/list`: one template, `search://{root_id}/{path}`.
  Both parts are percent-encoded (every byte outside RFC 3986's unreserved
  set; the path keeps its slashes): `school/week 7.md` is
  `search://school/week%207.md`.
- `resources/list`: the visible indexed files with retained bytes, by root
  then path, 100 per page; `nextCursor` is opaque (a stale or malformed one
  is `-32602`). Each entry has `uri`, `name` (the path), `title`
  (`root/path`), `mimeType` (`text/markdown` for `.md`/`.markdown`, else
  `text/plain`) and `size` (the retained bytes).
- `resources/read` `{uri}`: the whole file as one text content, read through
  `read_span`'s limits (one span from line 1 to the last line, no context):
  the original bytes (CRLF, missing final newline and all), except that a
  leading UTF-8 BOM is not part of line 1, as in `read_span`. A file over
  400 lines or 256 KiB is `-32005` naming the limits (read it in spans with
  `read_span`); a hidden, unknown or not retained file is `-32002`
  "Resource not found" alike, with `data: {uri}`; a URI that is not
  `search://{root_id}/{path}` is `-32602`.

## What it never does

- **No network.** stdio only; it opens no socket (the loopback HTTP of
  `searchd serve --http` is not offered here).
- **No model, no generation.** It returns indexed text and citations; it
  never writes an answer (INV-01).
- **No writes without `--allow-write`**, and then only `apply_changes`,
  inside `--roots`; no file is read from disk unless `--allow-file-reads`.
  The read tools and resources read only bytes the index retained.
- **No caller-supplied principal or vector**; no widening of `--roots`.
- **No other operation**: no shell, no file browsing outside the index, no
  prompts, no sampling, no subscriptions.

## The baseline mode

`--baseline` is CAP-13 as first proposed: the four FR-07 operations,
read-only, with the trusted principal from the command line. It is the mode
to give an agent that only needs ranked, cited passages; the default mode
adds CAP-19's exact finding (`find`), document structure (`outline`), exact
spans (`read_span`), the file listing (`list_files`) and the resources.

## Checks

- `tests/mcp_client.py <searchd> <index-dir>`: a standard-library MCP client
  that runs the conformance sequence (handshake, ping, cancellation of
  nothing, `tools/list`, `tools/call` for every tool, resources, a malformed
  line, an unknown method, a refused write) and prints one line per check.
- `tests/test_mcp.py`: the conformance run, the three modes, the schemas,
  parity with `searchd serve` for every fixture judgment and for one request
  per tool with no optional field (100% equal, any mismatch fails), the
  command-line scope, resources, writes and framing.
- `scripts/mcp_overhead.py`: the adapter overhead over the direct Zig call
  and the start-up time (S3-T6's Report has the numbers).
