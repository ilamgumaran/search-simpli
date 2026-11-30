# S6-T26 note: where a query's warnings reach today (ruling 1)

**State:** builder's note, 30 Nov 2026, read and measured on `main` at `da52150` ·
**Task:** [S6-T26](S6-T26.md) · **Capability:** [CAP-22](../requirements/cap-22-field-warnings.md)

Every line reference below is to `da52150`. Every "returns" is measured by the probe in
[`docs/evidence/s6-t26/part1/`](../evidence/s6-t26/part1/) unless it says "from the code".

## How it was measured

`probe.py.txt` generates an invented folder of three files (`dinosaur-trip.md`,
`garden/bean-diary.md`, `studio/kiln-log.md`), indexes it with `searchd index --filename-index`,
and asks four queries under `content`, `both` and `filename`, each with `top_k` 5 and
`retrieval_mode` `lexical`:

| Name | Query | Why |
| --- | --- | --- |
| unmatched | `museum qqzzxx` | `qqzzxx` is in no file |
| expanded | `dinosuar bones` | `dinosuar` is a misspelling fuzzy-v1 expands to `dinosaur` |
| grouped | `tomato` | the files hold only `tomatoes` |
| none | `trip dinosaur` | both words are in a chunk and in a file name |

It was run with `main`'s `ReleaseSmall` `searchd` and `main`'s `ReleaseSmall` library, which is
`cmp`-equal to the committed `native/macos-arm64/libsearch_simpli.dylib`. The Dart probe
(`probe_dart.dart.txt`) opens the same index through the package with its own committed library.
The answers are in `main-da52150.json` and `main-da52150-dart.json`, tabulated in
`main-da52150.txt`.

## What each interface returns today

`ss_query` (the reference for ruling 2), measured:

| Query | `content` | `both` | `filename` |
| --- | --- | --- | --- |
| unmatched | unmatched `qqzzxx` | unmatched `qqzzxx` | unmatched `museum`, unmatched `qqzzxx` |
| expanded | unmatched `dinosuar`, expanded `dinosuar` [`dinosaur`] | the same | unmatched `dinosuar`, unmatched `bones` |
| grouped | unmatched `tomato`, grouped `tomato` [`tomatoes`] | the same | unmatched `tomato` |
| none | `[]` | `[]` | `[]` |

A response with no warnings is **an empty list, `"warnings":[]`, always present**, under every
field (`report.zig:172` writes it for `content`; `filename_response.zig:199` for `both` and
`filename`). That is the shape ruling 2 asks every interface to have.

Every other interface, measured, for the same 12 requests:

| Interface | Operation (entry) | What it returns | Measured |
| --- | --- | --- | --- |
| C interface | `ss_query` | the warnings above | 12 of 12 |
| Dart binding | `SearchSimpli.query` (over `ss_query`, `search_simpli_base.dart:189`) | the same list, equal to `ss_query`'s in 12 of 12 | 12 of 12 |
| RPC, stdio | `searchd serve`, `search_knowledge` | no `warnings` key | 12 of 12 |
| RPC, HTTP | `searchd serve --http`, `search_knowledge` | no `warnings` key (the same handler, `main.zig:350`) | 12 of 12 |
| MCP | `searchd mcp`, `tools/call` `search_knowledge` | no `warnings` key in `structuredContent`, nor in the text block (equal to it in 12 of 12) | 12 of 12 |
| Command line | `query` (no `--json`) | the human list; stderr empty; exit 0 | 12 of 12 |
| | `query --json` | no `warnings` key | 12 of 12 |
| | `evidence`, `evidence --json` | no `warnings` key | 24 of 24 |
| | `search` (no `--json`) | the human list; stderr empty; exit 0 | 12 of 12 |
| | `search --json`, `search --evidence` | no `warnings` key | 24 of 24 |
| Python reference | `core.context_envelope` (`core.py:1845`), which the Python `tool_server.py` `search_knowledge` (`:86`) and `cli.py context` (`:99`) return | no `warnings` key | 24 of 24 |

`evidence --json` and `search --evidence --json` are accepted today (`cli.zig:484`,
`parseQueryFlags`, takes `--json` for `evidence`), and print what the form without `--json`
prints.

**The specification's finding holds**, and is wider than it says: no interface but `ss_query`
and the Dart binding over it carries the warnings, under any field, and the command line's
`--json` outputs and its human outputs carry none either. `find` and `scan` are not queries in
this sense: they take no analysed terms and have their own `warnings` (`scan`'s
`pattern_matches_empty`); they are not in this task.

## Where the warnings are dropped (from the code)

The warnings are computed only from a `hybrid.Trace` (`hybrid.zig:362`), and only `ss_query`
creates one (`abi.zig:281` for `both`/`filename`, `abi.zig:332` for `content`). Every other
path passes no trace, and its writer has no warnings to write:

| Path | Where the trace is missing | Where the writer omits the field |
| --- | --- | --- |
| RPC, HTTP and MCP, `content` | `ops.zig:921` (`ScopedService.searchKnowledge(..., null)`) and `ops.zig:923` (`Service.searchKnowledge`, which is `searchKnowledgeTraced(..., null)`, `service.zig:107`) | `ops.zig:938`: `writeSearchResult(..., extras = null, folder_fields)`; the report tail is written only when `extras` is set (`ops.zig:1144`) |
| RPC, HTTP and MCP, `both`/`filename` | `ops.zig:910`: `queryFields`, which is `queryFieldsTraced(..., null)` (`engine.zig:153`) | `ops.zig:916`: `writeEvidence`, which passes `abi_report = null` (`filename_response.zig:22`), so `filename_response.zig:199` writes nothing |
| CLI `query`, `evidence`, `search`, `content` | `cli.zig:1030`, `cli.zig:1105`: `engine.queryOneShot`, which calls `queryTokenized` (`engine.zig:512`), that is `queryTraced(..., null)` | `cli.zig:1033` to `:1058` and `:1107` to `:1136`: the command line's own objects (`{query, analyzer_id, results}` and `{query, analyzer_id, evidence}`), with no `warnings` |
| CLI, `both`/`filename` | `cli.zig:1025`, `cli.zig:1100`: `queryFields` | `cli.zig:1026`, `:1101`: `writeEvidence` (as RPC), or `writeHuman` without `--json` |
| RPC and MCP dispatch | `rpc.zig:192` and `mcp.zig:362` call `ops.searchKnowledge`; HTTP reaches it through `rpc.Served.handle` (`main.zig:350`) | (as above) |
| Python reference | `core.search` computes the groups (`core.py:1783`, `_query_groups`) but returns only results | `context_envelope` (`core.py:1894`) has no `warnings` |

So the change needs no new computation in the core: the trace and the warnings writer exist.
Each path above must pass a trace and write the field.

## What the contracts and schemas say today

| Document | What it says | Change needed |
| --- | --- | --- |
| `contracts/tools/search_knowledge.result.schema.json:479` | `warnings`: an optional array ("Why a result list is empty or poor (when present)"), items `{code, message, term?, expansions?, members?}` with `additionalProperties: false`; not in `required` (`:534` to `:543`) | **None.** It already lists `warnings` with the shape `ss_query` writes. This file is also what `searchd mcp` advertises as the tool's `outputSchema` (`build.zig:124`, `mcp.zig:292`). |
| `contracts/tools/search_knowledge.request.schema.json` | the request | None. |
| `contracts/search-tool.schema.json:311` | `warnings` listed, optional (not in `required`, `:6`), items as above with the code `enum`; its description says "Contract 1.2.0, ss_query only … absent from JSON-RPC search_knowledge results" | **The description only**: it will be untrue. No field is added, renamed or moved. |
| `zig/include/search_simpli.h:360` | `ss_query`'s fields are the RPC result's "except that the service (and `searchd mcp`) add, since S3-T6, `root_id` and `section_path` … and `truncated` and `pending_files`" | A comment sentence: the RPC result will also end with `warnings`. No declaration. |
| `docs/fuzzy-v1.md:94`, `docs/fold-groups-v1.md:125` | "JSON-RPC `search_knowledge` results, MCP and the `searchd` commands (`query`, `evidence`, `search`) carry no warnings (the schema's rule since contract 1.2.0)" | Text: they will. |
| `skills/folder-knowledge/SKILL.md:24` | already tells a caller that "the warning `query_term_grouped` lists" a word's other forms, which the MCP tool it describes does not return today | Text: say what the warnings are and what to do with them. |

## What CAP-22 promised

[CAP-22](../requirements/cap-22-field-warnings.md) §1 names the **agent user** first ("an LLM
caller needs to know a word was expanded or unmatched, whatever the field") and UC-002 ("an
agent reading the report"), but its requirement, FR-31, is about `ss_query` only, and §5 says
no result field is added. It did not promise warnings on the RPC, MCP or command line, and its
own inventory (S6-T5 Report §1) recorded that they carry none. An agent reaches the engine
through MCP or `serve`, so the user CAP-22 was written for never received them. This task
gives that user what §1 intended; CAP-22 gains a requirement for it (FR-42, the next free
number), and its §11 "no Python parity test" is revisited (ruling 5).

## Ruling 7: must the library's bytes change?

**No, by design; to be shown by `cmp` after the build.** The library's only query entry is
`ss_query`, and it already returns the warnings (above). Nothing it does changes. The changes are
on paths the library does not reach: `ops.searchKnowledge` (reached by `rpc.zig` and `mcp.zig`
only), `cli.zig` and `main.zig` (in `searchd` only), and a traced form of `engine.queryOneShot`
(called by `cli.zig` only). Three writers are shared with `ss_query` (`ops.writeSearchResult`,
`filename_response.writeEvidenceInternal`, `report.write`). They gain the warnings-only shape as
a compile-time choice, so that `ss_query`'s instance compiles from the same code as today. The
Zig sources and the header comment are inputs of `native/SOURCE-SHA256`, so the stamp moves. If
`cmp` shows the libraries' bytes changed anyway, the task takes the other branch of ruling 7:
rebuild, restamp, timing orders, and stop before any timed run.

## Ruling 4: which contract version step

**None: contracts stay 2.10.0, Dart 0.12.0.** The reasons:

1. No schema gains, loses, renames or moves a field (the table above). Ruling 4 asks for a
   minor step when a schema must gain an optional field; none must.
2. The library's contract (the C header's declarations, `ss_*` outputs, what `ss_version`
   names and the Dart package pins exactly) does not change. A step would make every Dart
   caller move to a package that differs only in its version string.
3. The precedent for additions to `searchd`'s own outputs is no step: S3-T6 added `root_id`,
   `section_path`, `truncated` and `pending_files` to the RPC and MCP `search_knowledge` result
   and its schema, and `contracts/CONTRACTS_VERSION` reads 2.0.0 both before it (`4b373d8`,
   S3-T4) and at it (`f66848f`).
   S6-T25 changed the command line's error lines with no step.

`search-tool.schema.json`'s `warnings` description is corrected as text, with a changelog
entry, and the version is not moved. **This is a choice the maintainer may reverse**: the other
reading is that changing what a schema says about a field is a contract change, which would make
it 2.11.0 and Dart 0.13.0. That step would change the library's bytes (`ss_version`'s string),
so it would also take the rebuild and timing branch of ruling 7. It is named in the Report.

## The shape after the change (rulings 2 and 3), for the build

- **RPC, HTTP, MCP** (`search_knowledge`): a `warnings` field last in the result (after
  `pending_files`; under `both`/`filename`, after `answer_policy`, where `ss_query` writes its
  own). It holds what `ss_query` gives for the same request: the same codes, fields, order and
  wording, `[]` when there are none. `request` and `profile` stay `ss_query`'s only. A request's
  `query_vector` that is not used is reported as `ss_query` reports a vector it does not use
  (`vector_ignored`).
- **Command line with `--json`** (`query`, `evidence`, `search`, `search --evidence`): the
  `warnings` field last. **Without `--json`:** standard output unchanged byte for byte. Each
  warning goes on standard error as one line, `warning: <code>: '<term>': <message>` (or
  `warning: <code>: <message>` for a warning with no term), with the term and the message
  cleaned as S6-T25 cleans a path. Exit codes unchanged. `evidence` prints JSON but takes
  `--json` as `query` does, so by ruling 3 read literally its output without `--json` does not
  change. That is a reading the maintainer may prefer otherwise (named in the Report).
- **Python reference:** `context_envelope` gains the same `warnings` (ruling 5), computed from
  the groups `search` already builds.

## Not changed

Results, their order and scores (ruling 6); which words are expanded or grouped; any warning
code (ruling 9). Go on to the build: the finding is right and the change is additive.
