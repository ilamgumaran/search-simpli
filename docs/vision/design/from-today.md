# From today's files to the design

**Status: Proposed.** Part of the [design](README.md). For each file under `zig/src/`: what stays, moves, is new, or goes, and in which step of [the order](order.md). "Today" is package 0.13.24. Steps in brackets come only if their trigger is met.

## Core

| File | What happens | Step |
| --- | --- | --- |
| `scoring.zig` | `bm25Contribution` becomes the reference used by tests; the hot path moves to `kernel_bm25.zig`. Vector comparison moves to `kernels/`. Rank fusion stays | A1, C4 |
| **`kernel_bm25.zig`** | New: `Term.prepare`, `Term.part` (from `title_field.Bm25Term`) | A1 |
| **`plan.zig`, `planner.zig`, `plan_math.zig`** | New | A2 |
| **`leaf.zig`** | New: the one loop | A2 |
| **`ranked.zig`, `merge.zig`** | New: lists, `BoundedTop` from `hybrid.zig`, join | A3, E1 |
| `postings.zig` | Dictionary and cursors stay (S6-T48's form). `SparseScorer`, `Grouping` go into `leaf.zig` | A2 |
| `hybrid.zig` | `Document`, `inScope` stay. `searchSparseTraced`, `TopK` go to `leaf`, `merge`. The dense path stays for vectors | A2 to C4 |
| `fuzzy.zig`, `fold.zig`, `verb_forms.zig` | Rules stay. `compute` is split: *asking the index* (behind `Counts`) and *choosing* (planner). `scorerTerms` goes | A2; `fuzzy-v2` D7 |
| `title_field.zig` | Tables stay. `Bm25Term`, `Titled` go to kernel and leaf. A record's own title: D1 | A2, D1 |
| `filename_field.zig` | Catalogue and section stay. `scoreQuery`, `rankChannels`, `merge` and `fuse` go: `both` is the plan of `content` with one hit a file, `filename` a plan over names. What stays beside them: the report of `both` ([its table](plan-and-scoring.md#both-and-filename-as-plan-and-loop)) | A2 |
| `engine.zig` | `queryTraced`, `queryFieldsTraced`, `computeGroups` shrink to: plan, run, finish. Budgets, trim | A2, B3 |
| `scope.zig` | Stays; implements `Counts` | A2 |
| **`budget.zig`** | New | B3 |
| `manifest.zig` | Readers of all old forms stay. New: section table, classes, forms, `pending_counts`. The writer of flags 0 to 9 stays for `import-json` only | B1 |
| `state_section.zig`, `incremental_state.zig` | `HYBSTA03` stays readable; `HYBSTA04` adds the short record for waiting files (ds); it is a new form of the section. `INDEX-STATE.json` stays as the number floor. (With d3: records of waiting files leave) | B1 |
| **`pending_section.zig`** | New: reader and checker of the d3 form, writer not used | B1, if VD-51 |
| `apply.zig` | Kept files, by updates only and never by `fresh` or after a lost file; the path "no text touched"; later records, values, [segments] | B2, D1, [G] |
| `publication.zig` | Saves the replaced `MANIFEST` first, for every writer, the importer too; its cleanup goes by a list of what it created (B1). Renames only new files into place; checks kept ones (B2) | B1, B2 |
| `lifecycle.zig` | Prunes and scans by the saved tables of the generations that stay (`manifest-N.hybman`) and by nothing else, before any writer shares a file ([store, 2a](store.md#2a-which-generations-stay-once-files-are-shared)) | B1 |
| `generation_alloc.zig` | Floor from every name of the shape `name-N.hyb…`; a `MANIFEST` of a newer format is no longer taken for an absent one ([VD-82](../decisions.md)) | B1 |
| `snapshot_open.zig` | Opens by table; kinds by class | B1 |
| `segment_v5.zig`, `segment.zig`, `lexical_segment.zig`, `lexical_build.zig`, `source.zig`, `source_v2.zig` | **Formats unchanged.** Read-only additions: a file's bounds by section | none |
| `profile.zig`, `profile_section.zig` | Stay. A small table (kind, time) for filters | C1 |
| `find.zig` | Stays. `sharedLines` used by the pack | C2 |
| **`passages.zig`, `pack.zig`, `coverage.zig`** | New (the first from S6-T27) | C2 |
| **`vectors_section.zig`** | New | C4 |
| **`values.zig`, `facets.zig`** | New | D1 to D4 |
| **`kernels/`, `machine.zig`** | New | F1, F2 |
| `scan.zig`, `pattern.zig`, `fastmem.zig` | Stay; their fixed widths become the plain level of kernels | F2 |
| `indexer.zig` | Stays; analysing files on several threads | F3 |
| `importer.zig`, `analysis.zig`, `benchmark.zig` | Stay as they are | none |
| `analyzer_v2.zig`, `nfc.zig`, `unicode_tables.zig`, `chunker.zig`, `chunker_md.zig`, `checksum.zig`, `write_scratch.zig` | Stay as they are | none |
| `core.zig` | Names of the new files | each |

## Operations, interfaces and new layer

| File | What happens | Step |
| --- | --- | --- |
| **`ops/search_response.zig`, `ops/generation.zig`, `ops/line_protocol.zig`, `ops/server_options.zig`** | New, all moved out of `rpc.zig` and `cli.zig` ([which part where](interfaces.md#one-operation-one-place)) | A0 |
| `ops/filename_response.zig` | Stays; its names are mapped to one coverage vocabulary | C1 |
| `ops/ops.zig`, `ops/report.zig` | Stay; status by counts | B2 |
| **`ops/pack.zig`, `ops/records.zig`, `ops/set.zig`, `ops/hardware.zig`** | New | C2, D1, E2, F1 |
| `interfaces/abi.zig`, `cli.zig`, `rpc.zig`, `mcp.zig`, `main.zig` | Additions of [part j](interfaces.md); three debts paid | A0 on |
| **`net/`** (`node`, `router`, `card`, `message`) | New layer, a build option | H |
| `scripts/check_layers.py` | New files; `net` layer; no sockets or clocks in core | A0, H |

## Contracts

| Contract | Change | Step |
| --- | --- | --- |
| C header | Additions only | B3 on |
| `search_knowledge`, `find`, `scan`, `outline`, `read_span`, `list_files`, `evidence` | **No change** of shape | |
| Scores, by rounding; now and then the place of two results that nearly tie ([how far](plan-and-scoring.md#how-far-a-score-moves-and-how-far-it-may)) | Once | A2 |
| `index_status` | Option `waiting: "counts"`; `pending_counts` | B2 |
| `evidence_pack`, records, filter, facets, order, group, set, hardware | New schemas under `contracts/tools/` | C to F |
| Manifest document | New chapter: section table | B1 |
| `core-api.md` | `plan`, `leaf`, `merge` added; `SparseScorer` leaves | A2 |

## What is one-way for an index on a phone

| Change | Direction |
| --- | --- |
| **B1, the section table with the waiting list once** | **One-way.** After it a new kind of data needs no such step; a new form of a file every reader needs still does. After the first update by the new library, an older one refuses the folder by name (`UnsupportedFlags`). The way back is a fresh index **in a new folder, or in this one after the host has emptied it**: a rebuild into the folder as it is reads the present `MANIFEST` first and is refused too. One call of an older library does not refuse but overwrites: `ss_import_json` ([store](store.md#what-is-one-way-for-an-index-on-a-phone)) |
| A new form of documents, lexical, source or names, whenever one comes | One-way each time, unless both forms are written for a while ([VD-80](../decisions.md)) |
| A new form of the state section | An older library with the table opens and searches, and refuses to update |
| A0 to A3, B3, C1 to C3, E, F | Nothing on disk |
| B2, kept files | Inside B1's form; must be **read** by B1's library already, so its reader **and its pruning** ship with B1 |
| C4 vectors, D values | Older libraries *with the table* open and search; they refuse to update, and refuse a question that brings a vector or asks in the mode `vector` ([VD-81](../decisions.md)) |
| d3 instead of ds | Inside B1 if VD-51 is yes; otherwise a second one-way step |
| [Segments, removal marks] | One-way, only for an index that uses them |

Index-size and speed effects are in each part. The app's own rule stays: a new library goes to the phone only after its update was tried on a copy of a real folder.

## Tests

All present tests stay. Those that name `SparseScorer`, `Titled` or `filename_field.merge` directly move to `leaf` with A2. The fixture folders of older formats stay for good; B1 adds one.

## Weakest point, by its author

`apply.zig` has 5,197 lines and is touched by B2, D1 and G. This table says "kept files" in a line; whoever does it will find the most work there.
