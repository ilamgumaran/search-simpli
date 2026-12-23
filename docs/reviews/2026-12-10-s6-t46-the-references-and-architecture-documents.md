**Result: MAY MERGE WITH FOLLOW-UPS.** Before the merge: R1 to R5 (five Medium findings, each a sentence to paste; documents only, so the source digest stays the same). After the merge, or in S6-T47: R6 to R15 (Low).

# Review of S6-T46: the references and the architecture documents

Reviewer: Opus 5.5, 10 Dec 2026, on `task/S6-T46` at `9447a9a8` (merge base and `origin/main`: `4befaf4c`). This review is
documents only. I read the whole diff against `main`: 15 files, 260 lines added and 78 removed. I read the audit's
findings D17, D18, D21 to D24, D26 to D30, D37 to D40 and D42, and its "Could not determine" list. I checked each changed
statement against the code at this head. I built nothing and ran no test suite. "By reading" marks what I did not run.

## The sixteen findings

| Finding | Result | Where (this head) |
|---|---|---|
| D17 | Closed, but thin (R2, R13). The three functions and the iOS target are added. The rows name request fields but not refusals or the scope fields, and `ss_profile`'s "or `null`" reads as a `NULL` return. The iOS sentence is true. | `docs/zig-engine-api.md` 93 to 95, 117 |
| D18 | Closed, but one sentence is false (R3, R4, R14). The three methods are added, the memory model is restated (true), and MCP and HTTP are struck. The statistics are listed as both done (96) and still remaining (82, 91). | `docs/zig-rpc-service.md` 33, 82, 86, 91, 96 |
| D21 | Closed and true. `git log -1 9f3bb63c` is 3 Dec 2026, and at that commit the contract is 2.11.0 and the pubspec is 0.13.0. | `docs/profile.md` 3 |
| D22 | Closed and true. `11c9dfaa` is the 10 Dec merge of pull request 29, and the proposal file exists. | `docs/evidence-pack-replay.md` 4 to 7 |
| D23 | Closed and true. `core.zig` lines 628 to 690 hold 62 imports of `*.zig` (39 files and 23 tests) plus `@import("profile")`: 40 files, 23 tests, 63 names. | `docs/core-api.md` 23 |
| D24 | Closed and true. The sentence is dropped. | `docs/tool-protocol.md` 9 |
| D26 | Closed, but one sentence is false (R1, R10). The section, the target marking and the twelve names are right. "The same answers over the C ABI" is not. | `docs/architecture.md` 37 to 84, 165 |
| D27 | Closed, but one sentence is false (R5) and one is too strong (R6). Every command exists. The phrase limit is true (R7). | `zig/README.md` |
| D28 | Closed and true. The v2 note is right (`docs/lexical-segment-format-v4.md` lines 8 to 12). The anchor resolves, and the line-map coding sits under "Layout (little-endian)" (`docs/source-section-v1.md` lines 50 to 53), so the builder was right against the audit's `#lines`. | `docs/lexical-segment-format-v2.md` 6 to 9; `docs/documents-v5-source-v2-format.md` 44 |
| D29 | Closed and true (v3 "Deliberate limitations", lines 208 to 213). | `docs/postings-design.md` 3 |
| D30 | Closed, and every figure equals its Merge section. The header's claim about the source of the figures is not true for S6-T32, and S6-T38's measure is not named (R12). | `docs/measured-baseline.md` 143 to 149, 497, 643 |
| D37 | Closed and true for the writers and the envelope (`ops/ops.zig` 320, 411, 466, 527, 690, 1486). "Operations call them" takes in `apply.parseRequest`, which operations do not call (R8). | `docs/layers.md` 70 to 81; `docs/core-api.md` 264 to 270 |
| D38 | Closed and true (`zig/src/ops/service.zig`). | `docs/authorization.md` 103 |
| D39 | Closed and true, but incomplete. Sixteen scripts and five tests import `ctypes` (R9). | `docs/layers.md` 96 to 98 |
| D40 | Closed. Every row is true by reading. `.gitignore` is missing, and the closing status sentence can now say more (R11, question 6). | `docs/architecture.md` 51 to 80 |
| D42 | Closed and true. The commands exist and the anchor resolves. | `docs/tool-protocol.md` 11 to 27 |

## Findings

### R1 (Medium): `docs/architecture.md` line 47 says the twelve tools give "the same answers over the C ABI, JSON-RPC and MCP"

This is false for the C ABI:

- The header has no `list_sources` (`zig/include/search_simpli.h`; its functions are listed below).
- `ss_query`, `ss_evidence` and `ss_status` differ in shape from `search_knowledge`, `read_chunk` and `index_status` (`docs/zig-engine-api.md` lines 82 to 84).
- `roots` is a JSON-RPC method and a C function, but not an MCP tool (`rpc.zig` line 607; `mcp.zig` `tools`).

An integrator binding the C ABI from this sentence would look for functions that do not exist. Sources: `zig/src/interfaces/mcp.zig` lines 17 to 23 and 98 to 111, `rpc.zig` lines 577 to 612, `abi.zig` lines 463 to 482, and the header lines 261 to 941. Corrected paragraph:

```markdown
**The tools an LLM or agent sees.** Twelve MCP tools (`zig/src/interfaces/mcp.zig`, `tools`), each with a request and a result schema in `contracts/tools/`: eleven reads, `search_knowledge`, `read_chunk`, `list_sources`, `index_status`, `find`, `outline`, `read_span`, `list_files`, `scan`, `profile` and `folder_profile`, and one write, `apply_changes`, listed only when the server is started with `--allow-write` (`--baseline` lists the first four only). `searchd serve` answers the same twelve as JSON-RPC methods, and `roots` (`zig/src/interfaces/rpc.zig`). The C ABI has `ss_find`, `ss_scan`, `ss_outline`, `ss_profile`, `ss_folder_profile`, `ss_read_span`, `ss_list_files`, `ss_roots` and `ss_apply_changes`, with the same JSON (`zig/src/ops/ops.zig`). In place of `search_knowledge`, `read_chunk` and `index_status` it has `ss_query`, `ss_evidence` and `ss_status`, in the shapes [zig-engine-api](zig-engine-api.md) gives. It has no `list_sources`. [Tool protocol](tool-protocol.md) and [tool schemas](tool-schemas.md) have every parameter.
```

### R2 (Medium): `docs/zig-engine-api.md` lines 93 to 95 do not describe the three new functions to the standard of the others

The functions from 2.0.0 have a row and a subsection, "Contract 2.0.0", that gives the envelope, the `NULL` and `ss_last_error()` failure, and the error codes. That subsection speaks of "the six new functions", so it does not cover these three. Three problems:

- The rows give no refusals.
- `ss_scan`'s request list leaves out `roots`, `principal_labels`, `path_prefix` and `max_hits_per_file`.
- `ss_profile`'s "or `null` with the warning `not_profiled`" can be read as the function returning `NULL`. In fact the function returns JSON and its `profile` field is `null`.

Ownership is covered: the three rows sit above `ss_free`'s row ("any function above that returns JSON"), and "Allocation and errors" says every string comes from `malloc`. Source: the header, lines 758 to 839. Corrected rows:

```markdown
| `ss_scan(handle, request)` | 2.10.0 (S6-T24): the lines of the handle's indexed files that hold a literal or match a pattern (the regex subset of [decision 0006](decisions/0006-pattern-search.md)), in `root_id`, path and line order, paged; not ranked. Request: `pattern` (required), `mode`, `case`, `whole_word`, `roots`, `principal_labels`, `path_prefix`, `name_glob`, `context_lines`, `max_hits_per_file`, `page_size`, `cursor`, `time_budget_ms`. Result: the envelope (with `source` after `request`), `case_applied`, `hits`, `files_matched`, `files_scanned`, `files_capped`, `bytes_scanned`, `pending_files`, `not_scanned`, `not_read`, `truncated`, `stopped`, `next_cursor`. `NULL` with `SS_ERR_INVALID_ARGUMENT` (a field out of range, a pattern outside the subset, a stale, foreign or malformed cursor) or `SS_ERR_CAPACITY` (no readable source; one line outlasting `time_budget_ms`). See [scan](scan.md). |
| `ss_profile(handle, request)` | 2.11.0 (S6-T28): after the envelope, `profile`: one file's `profile-v1` record (kind, bytes, lines, scripts, title, headings, terms, dates, numbers, table shape, modified time, content hash, `same_as`), or `null` with the warning `not_profiled` for a pending file or one whose bytes the index does not keep (the call still returns JSON). Request: `root_id` and `path` (required), `roots`, `principal_labels`. `NULL` with `SS_ERR_NOT_FOUND` for an unknown or hidden file, as `ss_outline`. See [profile](profile.md). |
| `ss_folder_profile(handle, request)` | 2.11.0 (S6-T28): counts over the files `ss_list_files` gives for the same scope, after the envelope: `files`, `not_profiled` (with the warning `not_profiled` when not 0), `kinds`, `scripts`, `folders`, `dates`, `terms` (20), `copies`. Request: `roots`, `path_prefix`, `principal_labels`. `NULL` with `SS_ERR_INVALID_ARGUMENT` for an unknown field. See [profile](profile.md). |
```

### R3 (Medium): two documents say every request shape is in `contracts/tool-request.schema.json`, and the three new methods are not there

`docs/zig-rpc-service.md` line 33 now names `scan`, `profile` and `folder_profile` right after the claim that `contracts/tool-request.schema.json` version 2 has "every request shape". `docs/tool-protocol.md` line 3 makes the same claim; that line is unchanged, but it is in a changed file. The schema's method enum ends at `apply_changes`, and it has not changed since 1 Nov 2026 (`1f050aba`). The three new shapes are in `contracts/tools/{scan,profile,folder_profile}.{request,result}.schema.json`. Corrected clause for `docs/zig-rpc-service.md` line 33, after "take the same scope as the other reads,":

```markdown
have their request and result schemas in `contracts/tools/` (`scan.request.schema.json`, `profile.request.schema.json`, `folder_profile.request.schema.json` and the matching `.result` files; `contracts/tool-request.schema.json` lists only the 2.0.0 methods),
```

For `docs/tool-protocol.md` line 3, change the end of the status line to:

```markdown
… and contract 2.10.0 (S6-T24) adds `scan` and 2.11.0 (S6-T28) `profile` and `folder_profile`; the Python reference keeps the four methods below. The request shapes of the methods to 2.0.0 are in `contracts/tool-request.schema.json` (version 2); every method's request and result schema is in `contracts/tools/`.
```

### R4 (Medium): `docs/zig-rpc-service.md` lists the statistics as done and as still remaining (D18 not wholly closed)

Line 96 says the visible-scope statistics are done (S3-T3). Line 91 still lists "filter-aware statistics", and line 82 says "label-aware lexical statistics ... still remain". The audit asked for this item to be struck. Since S3-T3, BM25 counts over the roots and labels a request may see; only a path prefix leaves the statistics alone (`docs/authorization.md` line 102: "A path prefix still narrows candidates only, never statistics"). Corrected line 91:

```markdown
- authenticated identity-to-label derivation and tenant isolation;
```

Corrected last sentence of line 82:

```markdown
Authentication, identity-derived labels, tenant isolation and audit logs still remain. Since S3-T3, BM25 counts over the roots and labels a request may see; a path prefix narrows candidates, not statistics ([authorization](authorization.md)).
```

### R5 (Medium): `zig/README.md` line 29 says CONTRIBUTING "lists every check the repository runs"

That is not true today. `CONTRIBUTING.md` line 41 describes `checks.yml` only, and line 97 says the Dart binding is "not in CI". The `native-package.yml` workflow is named in no document (audit D6, which S6-T47 owns). Corrected:

```markdown
[CONTRIBUTING](../CONTRIBUTING.md) lists the checks to run before a change; CI runs `.github/workflows/checks.yml` and `.github/workflows/native-package.yml`.
```

### R6 (Low): `zig/README.md` line 71 is stronger than its source

The line says "the index must not live in a synced or backed-up folder". The source, `docs/generation-lifecycle.md` line 89, says: "A sync or backup tool must be pointed away from a live index folder, or work on a closed one". The backup wording is also an open question for the maintainer (S6-T39's Merge, "The maintainer's"). Corrected:

```markdown
- Nothing may change an index's files in place while a handle is open or a write runs: keep the index out of a folder a tool syncs, and let a backup tool read it only while no handle is open and no write runs ([generation-lifecycle](../docs/generation-lifecycle.md)).
```

### R7 (Low): `zig/README.md` line 68 is true, but names fewer entry points than share the behaviour

I repeated the builder's test with the builder's `searchd` (question 3). The two quoted queries behave as the line says. `searchd search` (no index), JSON-RPC `search_knowledge` and the MCP tool `search_knowledge` behave the same way. The C function `ss_query` reaches the same ranking by reading. Corrected:

```markdown
- **Quoted queries do not enforce phrase order in `query`, `evidence`, `search` (no index) or `search_knowledge` (JSON-RPC, MCP, and `ss_query` by reading).** The quotes are ignored: on a two-file test (one file with "quiet river", one with "river quiet") each returned both files, exactly as the unquoted query did. For an exact phrase use `find` (the command, the JSON-RPC method, the MCP tool or `ss_find`): a query in double quotes is a phrase there (`zig/src/core/find.zig`, line 17), and it returned only the file holding the words in order.
```

### R8 (Low): `docs/layers.md` lines 78 to 81, "and operations call them"

`apply.parseRequest` is not an `api` name. It is called only inside `apply.applyChanges` (`core/apply.zig` line 752), and `applyChanges` is what operations call. Corrected:

```markdown
… and parses the `apply_changes` request itself (`apply.parseRequest`, inside `apply.applyChanges`, which operations call); operations call those writers; see [core-api](core-api.md), "Names that look like internals".
```

### R9 (Low): `docs/layers.md` lines 96 to 98 name two scripts as if they were all of them

`git grep -l 'import ctypes' -- scripts tests` lists 16 scripts (among them `scripts/measured_baseline.py`, `scripts/qbench.py`, `scripts/slices_shape.py` and `scripts/source_read_parity.py`) and five tests. Corrected:

```markdown
… engine as a process (`searchd`), except that measurement scripts and some tests call the C ABI of the built library through `ctypes` (for example `scripts/capture_query_outputs.py`, `scripts/capture_find_pages.py`, `scripts/measured_baseline.py`; `git grep -l 'import ctypes' -- scripts tests` lists them). It is not part of this check.
```

### R10 (Low): `docs/architecture.md` line 39 places HTTP in `rpc.zig`

`rpc.zig` holds the methods and the line loop. The HTTP front end (the body limit, 413 and 408) is in `main.zig` (lines 299 to 310 and 486 onwards). Corrected clause:

```markdown
`rpc.zig` the JSON-RPC methods that `searchd serve` answers over standard input/output, or over loopback HTTP with `--http` (the HTTP front end is in `main.zig`),
```

### R11 (Low): the root table leaves out `.gitignore`, and its status sentence can say more

Add a row:

```markdown
| `.gitignore` | The files git leaves out. |
```

Replace line 80 with the facts from question 6:

```markdown
`evaluate.py`, `zig_gateway.py`, `embed_query.py`, `knowledge_tools.py`, `export_zig.py` and `benchmark_scale.py` have not changed since the first commit (12 Jul 2026). `export_zig.py` is run by `tests/test_interchange.py`, `tests/test_filename_cli.py` and `scripts/import_parity.py`. No test, script or workflow runs the other five. The modules four of them wrap are tested (`tests/test_evaluation.py`, `tests/test_zig_gateway.py`, `tests/test_embedding.py`, `tests/test_tool_server.py`), and `benchmark_scale.py` is self-contained and has no test. Whether those five stay at the root is the maintainer's question.
```

### R12 (Low): `docs/measured-baseline.md`'s dated note

- **The note's source.** Line 143 says "each figure below is quoted from the task's Merge section". S6-T32's Merge section gives no figure. The 8 MiB comes from `rpc.max_line_bytes` (`zig/src/interfaces/rpc.zig` line 441), as the Report says. Corrected line 144 start:

  ```markdown
  - [S6-T32](tasks/S6-T32.md) (merged 7 Dec; the limit is `rpc.max_line_bytes`, `zig/src/interfaces/rpc.zig` line 441): …
  ```

- **S6-T38's measure.** S6-T38's figures are "the kernel's per-call maximum" (its Merge section), which is not the measure S6-T37 used. Corrected start:

  ```markdown
  - [S6-T38](tasks/S6-T38.md) (merged 9 Dec): the rise at the twelfth call of 2,000 files, by the kernel's per-call maximum: …
  ```

- **S6-T36's tool.** The Merge section says S6-T36 was measured with `searchd`. Add "(`searchd`)" after "peak physical footprint".

- **Section 7.1's tense.** Line 497 still states the 1 MiB exit in the present tense ("reads ... exits") before the appended "done". Corrected start:

  ```markdown
  Before S6-T32, `searchd serve` read a request line into a 1 MiB buffer … and exited with `StreamTooLong` …
  ```

- **Figures that disagree between documents.** S6-T35's note quotes the Merge section's 211.4 and 91.2 MiB. `docs/zig-engine-api.md` line 111, `docs/zig-rpc-service.md` line 80 and the Dart `CHANGELOG.md` 0.13.4 entry give 211.5 and 91.1. Both pairs were measured (`docs/tasks/S6-T35.md` lines 503, 552 and 731), and the Merge section credits "the changelog's 0.13.4 entry" with figures the changelog does not hold. The note is a faithful quote, so it is not wrong. It does disagree with the two references (see the inconsistency list).

### R13 (Low): `docs/zig-engine-api.md` still has text from before 2.10.0

- **The conformance harness.** "C ABI conformance harness" (line 121) names checks up to 2.0.0. `zig/tests/abi_test.c` also checks `ss_scan`, `ss_profile` and `ss_folder_profile` (its lines 20 and 21, and 360 onwards). Add:

  ```markdown
  Since 2.10.0 and 2.11.0 it also checks `ss_scan` (with its error paths), `ss_profile` and `ss_folder_profile`.
  ```

- **The lexical versions.** Line 15 says `Engine.open` "decodes `HYBSEG01` and `HYBLEX01`". Readers take `HYBLEX01` to `HYBLEX04` (`docs/lexical-segment-format-v4.md` lines 11 and 12). Corrected:

  ```markdown
  … decodes the documents section (`HYBSEG01`) and the lexical section (`HYBLEX01` to `HYBLEX04`), …
  ```

### R14 (Low): `docs/zig-rpc-service.md` lines 86 and 22

- **Line 86.** It says the server "reopens on a newer generation". The server reopens when `MANIFEST` was replaced, whatever generation the new one holds (`rpc.zig` lines 96 to 130, the `MANIFEST` identity). The same file's "Writes" section says "when it was replaced". Corrected:

  ```markdown
  … before each request it checks `MANIFEST` and reopens when it was replaced (see "Writes" above).
  ```

- **Line 22.** "validates and decodes both sections" is unchanged, and it now disagrees with the new "Runtime ownership" paragraph. Corrected:

  ```markdown
  `serve` opens `MANIFEST`, maps the documents and lexical sections (S6-T35) and allocates the decoded dictionary and workspaces from declared counts, then serves …
  ```

### R15 (Low): the Report's link count

The Report says 126 links were checked. My script (in a scratch folder outside the repository) counts 142 relative links in the 15 changed files: 141 without the task file. All 142 resolve, anchors included. The Report should give the count its script printed and say which files it covered.

## Question 2: the two disagreements

- **(a) D40 and D42.** The audit has D40 as the root table (line 267) and D42 as the tool-protocol "Start" section (line 280). Ruling 1 lists ten numbers but gives descriptions for only nine, none for D42, so read in order its last description ("a table of the repository root") falls against D42. The builder did both, and both are closed.
- **(b) `status`.** The builder is right. `cli.zig`'s parser (lines 525 to 770) knows `help`, `demo`, `benchmark`, `init-demo`, `import-json`, `serve`, `mcp`, `index`, `query`, `evidence`, `search`, `find`, `scan`, `outline`, `profile`, `folder-profile`, `read-span`, `list-files`, `roots` and `apply`, and has no `status`. Line 1865 is `list-files`'s `--status` parameter. The audit's D4 is wrong on that one name, so the next task's README row should not list `status`.

## Question 3: phrase order

- **What the README says.** `zig/README.md` line 68 says what the builder measured and no more, and it is true. I repeated the test with the builder's `searchd` (2,455,512 bytes) on two invented files in a scratch folder.
- **The command line.** `searchd query '"quiet river"'` returned both files with the same scores as the unquoted query (0.016393 and 0.016129, lexical scores equal at 0.3646). `evidence` and `search` (no index) behaved the same. `searchd find '"quiet river"'` returned only the file with the words in order ("mode phrase, exact match yes"), and unquoted `find` returned both ("mode words").
- **JSON-RPC and MCP.** I ran these too. `search_knowledge` returned both files and `find` only the ordered one; the MCP tools behave the same, and `tools/list` without `--allow-write` lists eleven.
- **By reading.** `search_knowledge` (JSON-RPC, MCP, `ss_query`) ranks through the hybrid path, which holds no phrase logic (no file under `zig/src` but `find.zig` handles a quoted phrase). `find` (the command, the method, the MCP tool, `ss_find`) makes a double-quoted query a phrase (`find.zig` lines 17 and 325 to 330). R7 widens the sentence to the entry points I measured.

## Question 6: the five root scripts

All six root Python entry points other than `search.py` and `relevance_smoke.py` have one commit each: `b4227269`, 12 Jul 2026. Each wrapper is a three-line import of a module under `src/search_platform/`.

- **`evaluate.py`** runs `src.search_platform.evaluation.main`. No test, script or workflow runs the root file. The module is tested (`tests/test_evaluation.py`) and imported by the prototype packs under `scripts/prototypes/`. Named in `docs/evaluation.md` and `docs/cooccurrence-semantics.md`.
- **`zig_gateway.py`** runs `src.search_platform.zig_gateway.main`. The root file is not run. The module is tested (`tests/test_zig_gateway.py`, `tests/test_providers.py`). Named in `docs/query-embedding-gateway.md`, `docs/tool-protocol.md` and `docs/authorization.md`.
- **`embed_query.py`** runs `src.search_platform.embedding.main`. The root file is not run. The module is tested (`tests/test_embedding.py`), and `scripts/capture_query_outputs.py` uses `core.embed_query`. Named in `docs/python-zig-bridge.md`.
- **`knowledge_tools.py`** runs `src.search_platform.tool_server.main`. The root file is not run (the skill's `example_loop.py` does not use it). The module is tested (`tests/test_tool_server.py` and three more). It is the reference process in `docs/tool-protocol.md`'s "Start" section.
- **`benchmark_scale.py`** is self-contained over `core.build_index`. Nothing runs it. Its results are `benchmarks/python-scale-2026-07-12.json`, and it is named in `docs/scale-benchmark.md`.
- **For contrast, `export_zig.py`** (also untouched since July) is run by `tests/test_interchange.py`, `tests/test_filename_cli.py`, `tests/fixtures/gen_index_98c4a2b.sh` and `scripts/import_parity.py`.

**For the maintainer:** should the five root wrappers that nothing runs stay as entry points, with their modules kept tested, or be marked as history? This review does not recommend either.

## Inconsistencies for the next task (S6-T47 or a later one)

**Between two changed files:**

- **The S6-T35 footprint.** `docs/measured-baseline.md` line 145 gives 211.4 and 91.2. `docs/zig-engine-api.md` line 111 and `docs/zig-rpc-service.md` line 80 give 211.5 and 91.1 (R12).
- **The S6-T39 space figure.** `docs/zig-engine-api.md` line 113 gives "189.9 MB for larger files". `docs/measured-baseline.md` line 149 gives the Merge section's "190.0 to 190.5". Both come from `docs/tasks/S6-T39.md` (lines 308 and 391).
- **The shapes of the 2.10 and 2.11 methods.** `docs/zig-rpc-service.md` line 33 and `docs/tool-protocol.md` line 3 point to `contracts/tool-request.schema.json`, which lacks them (R3).

**A changed file against an unchanged one:**

- **The tool count.** `docs/architecture.md` (twelve) disagrees with `README.md` line 7 ("nine tools") and `docs/tool-schemas.md` line 3 ("nine tools; `scan` since 2.10.0 …"). This is the audit's D1, for S6-T47.
- **The command list.** `zig/README.md` line 41 gives nineteen commands; `README.md` line 91 gives eight (D4; leave out `status`).
- **The size of `searchd`.** `README.md` line 123 says 2,389,816 B. The builder measured 2,455,512 B under ruling 4 and wrote it into no document. S6-T47 owns the line.
- **The CI checks.** `zig/README.md` line 29 points to `CONTRIBUTING.md` for every check, and `CONTRIBUTING.md` line 97 still says the Dart binding is not in CI (D6; R5).
- **Backups.** `zig/README.md` line 71 says "backed-up". `docs/generation-lifecycle.md` line 89 and `docs/zig-engine-api.md` line 111 say "or work on a closed one" (R6; the maintainer's question from S6-T39).
- **The library's figures.** `bindings/dart/search_simpli/CHANGELOG.md`'s 0.13.4 entry (211.5, 91.1) disagrees with `docs/measured-baseline.md` line 145.

## Scope and hygiene (all run at `9447a9a8`)

- **Scope.** The diff touches the fourteen documents and the task file, nothing else. None of `docs/publication-recovery.md`, `docs/generation-lifecycle.md`, `zig/include/search_simpli.h` or the Dart README was touched. `README.md`, `CONTRIBUTING.md` and the plans were not touched either.
- **Names and paths.** No home path and no new real name. The one GitHub URL holding the owner's login (`docs/evidence-pack-replay.md` line 5) was already on `main`, and the diff only rewraps it.
- **Checks.** `python3 -I scripts/check_no_home_paths.py` exit 0. `python3 scripts/check_layers.py`: "OK (50 files in layers, 3 module roots, 6 allowed interface imports; 87 files hold 747 tests, ...; the public core API `api`: 116 names in 26 namespaces)". `python3 scripts/check_requirements.py`: OK. `git diff --check origin/main HEAD`: clean.
- **Source digest.** `python3 -I bindings/dart/search_simpli/tool/source_digest.py` prints `702cbccc0c6672050d5ec9dd1d903f15edde72f9df76e36cdae70fce6ad9f160`, which equals `native/SOURCE-SHA256`.
- **Links.** 142 relative links and anchors in the 15 changed files, all resolved (R15).
- **The two counts in `docs/core-api.md`.** The 63 names are the module root's internal names (40 files and 23 tests, line 23). The 116 names in 26 namespaces are `api`, as `check_layers.py`'s last line prints. They describe different things, as the text says.

## Not checked

- **Not run.** No build and no test suite. `ss_query`'s and `ss_scan`'s behaviour was checked by reading only, and the claim that each C refusal returns `NULL` rests on the header comments.
- **Partly checked.**
  - `docs/zig-rpc-service.md`'s claim that the mappings are released "at the end of the process": I read `snapshot_open.close`, but not the server's exit path.
  - The format documents beyond the lines changed and the headings cited.
  - The Dart package beyond its README's and CHANGELOG's lines named above.
  - `docs/mcp-server.md` and `docs/direct-search.md` beyond searching them for the tool count and phrase handling.
  - Section 7.1 of `docs/measured-baseline.md` beyond the sentences changed.
- **Taken as given.** The figures in the cited Merge sections (I checked the note against them, not against the measurements). Whether `native-package` is green, which needs GitHub.
