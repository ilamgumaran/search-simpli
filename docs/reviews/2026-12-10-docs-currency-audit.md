# Documentation currency audit, 10 Dec 2026

Read on branch `verify/docs-audit-2026-12-10`, made from `origin/main` at `7cec7d9a`. Nothing but this file was changed.
**The overall state.** An integrator can rely on `docs/generation-lifecycle.md`, `docs/mcp-server.md`,
`docs/direct-search.md`, the C header's comments on `ss_open` and `ss_apply_changes`, the Dart doc comments of `open` and
`applyChanges`, and the Dart `CHANGELOG.md`. These say what package 0.13.8 does, including the duties S6-T35 to S6-T39
added: mapped files must not be changed in place, `ss-tmp-*.part` names, free space for one generation, no iCloud
Drive. The same duties are missing from `ss_index_folder`'s comment, from the Dart `indexFolder` comment and from the Dart
package README. An app that builds its index with `indexFolder(update: true)` runs the same write path, and none of those
three tells it any of this (D14, D15).
The reference documents for the C ABI and JSON-RPC (`zig-engine-api.md`, `zig-rpc-service.md`) stop at contract 2.9.0.
They do not list `scan`, `profile` or `folder_profile`.
A newcomer gets a working five-minute start, and every relative link in the front-door and integrator files resolves
(one broken anchor elsewhere, D28).
But the documents that claim to be current trail the code by one to four weeks: `PROJECT-STATE.md` keeps everything
after S6-T29 in a single 18 KB line, `03-next.md`'s live queue says "Updated: 2026-07-31" and lists merged work as
ready to build, and `CONTRIBUTING.md` describes the roles before series S7 and says the Dart suite is not in CI.
The README's size and tool counts are older than the code.
Format documents, the layer document and `scripts/check_layers.py` agree with the code. The 116 names in 26 namespaces
of `docs/core-api.md` match the checker's own count, and the checker's generated table matches `docs/layers.md`.
The older plans and ADRs mostly keep the status they had when they were written.

Severity: **High**, an integrator or newcomer would do something wrong; **Medium**, misleading; **Low**, a stale detail.
Line numbers are those of `7cec7d9a`.

## 1. The front door

**D1** (Low). `README.md` line 7: "nine tools". `contracts/tools/` holds 12 tools (24 schemas), and
`zig/src/interfaces/mcp.zig` `tools` (line 98) lists the same 12. `docs/tool-schemas.md` lines 3 to 4 say twelve.
`docs/plans/2026-11-16-objective-plan.md` line 75 also says nine. *Fix:* say twelve (eleven reads and `apply_changes`).

**D2** (Medium). `README.md` lines 120 to 124 give the arm64 libraries as 1,989,984 B (iOS), 2,012,824 B (macOS) and
2,042,152 B (Android), from S6-T29 (Dart 0.13.1), as today's sizes. The natives committed at `7cec7d9a` (0.13.8) are
2,055,552 B (`native/ios-arm64/search_simpli.framework/search_simpli`), 2,094,840 B (macOS) and 2,104,928 B (Android).
No document records the 0.13.8 sizes. *Fix:* give the sizes of the committed natives with their package version, or
say which version the figures belong to.

**D3** (Medium). `README.md` lines 116 to 149, "What is measured": no link to `docs/measured-baseline.md` (S7-T3, the
newest measurement). The section does not say that one changed file publishes a whole new generation: 166.9 MB written
at 100,000 files (`docs/measured-baseline.md` section 7.1). Nothing points to the write's memory and disk needs
(S6-T34 to S6-T39). The direct-search limits (lines 130 to 132) come from S6-T2's `ReleaseSmall` build
(`docs/direct-search.md` line 79), yet the README presents them unqualified. *Fix:* link the baseline, state the
update cost and the host duties' home (`generation-lifecycle.md`), and name the build that the direct-search figures
come from.

**D4** (Low). `README.md` line 91, the command-line row, lists `index`, `query`, `evidence`, `find`, `outline`,
`read-span`, `list-files`, `apply`. `zig/src/interfaces/cli.zig` also has `scan`, `profile`, `folder-profile`, `status`,
`import-json`, `init-demo` and `benchmark`. `scan` and `profile` are user-facing tools from contracts 2.10 and 2.11.
*Fix:* add them, or say that the row is a sample.

**D5** (Medium). `PROJECT-STATE.md` line 9 says the file "remains authoritative for exact current behavior and
commands". Its dated sections end at S6-T29 (line 18). S6-T30 to S6-T39 and S7-T1 to S7-T5 exist only inside the
"Last updated" paragraph, one line of about 18 KB (line 3). S6-T40 (merged 9 Dec) is not mentioned anywhere in the
file. *Fix:* split line 3 into dated sections, one per merged task, and add S6-T40.

**D6** (Medium). `CONTRIBUTING.md` line 97: "**Dart binding** (not in CI; run on a Mac)". The
`.github/workflows/native-package.yml` workflow runs `dart analyze lib test` and `dart test` on `macos-14`. It also runs
`tests.test_library_memory` and fails on any skip. It runs on every pull request that touches `zig/**`, `contracts/**`,
the Dart `tool/**` or that test. The steps were added on 7 Dec 2026 (commits `ce8cc81a`, S6-T33, and `658d03da`,
S6-T34). No document outside the task files names this workflow. *Fix:* describe the workflow beside `checks`: when it
runs, what it runs, and that a skip fails it.

**D7** (Medium). `CONTRIBUTING.md` lines 114 to 121: a builder and a verifier, and "the verifier ... merges to `main`
with `--no-ff`". From series S7, `docs/process/ROLES.md` line 52 has a builder, a validator (a different agent) and a
reviewer who writes the Verdict, and the orchestrator merges. Recent task files carry these roles (S6-T31 to S6-T39,
S7-T1 to S7-T4 State lines). *Fix:* describe the four roles and who merges, and point to the rule.

**D8** (Medium). `docs/journey/03-next.md` line 263 opens a second H1, "Next — the live queue", and line 265 says
"Updated: 2026-07-31. Keep this short and current." Its "Ready to build now" table (lines 299 to 306) lists S6-T31
(merged 6 Dec), S6-T30 ("Done") and the machine-outliner question (settled by S6-T29) as ready. The newest state
(S6-T34 to S6-T39, the next engine steps) sits in one cell of the S7 row (line 304). The opening order of work
(lines 3 to 17) is the plan of 16 Nov. *Fix:* date the queue, move finished rows out, and put "what is next" (after
S6-T39) at the top.

**D9** (Medium). `docs/README.md`, the document index. "Start here" (lines 7 to 33) does not link
`docs/core-api.md`, `docs/measured-baseline.md`, the S7 plan or `docs/process/ROLES.md`. Line 31 offers the October
quality plan for "the next quality improvements". "Persistence" (lines 64 to 74) lists documents v1 to v3, lexical v1 to
v3 and manifest v1 only. The formats written today are not linked: documents record v5 and source v2, lexical v4,
manifest v2.6, state v3, catalog v6 and the profile section. *Fix:* add the missing entries, mark the current format
of each section, and drop or date the October row.

**D10** (Low). `IMPROVEMENT-BOARD.md` lines 13 to 14 call the board "the full *what next*". Its own lines 44 to 45
say that the S7 plan "stays the one queue", and the README points to the objective plan. The board names S6 or S7 work
twice. *Fix:* say that the plans order the work and the board holds the unscheduled candidates.

**D11** (Low). `CONTRIBUTING.md` lines 132 to 133 (and `docs/journey/README.md`, "Ending") say an experiment that
changes a decision is recorded in `EXPERIMENTS.md`. The ledger's last entry is 14 Nov (line 927, S5-T12). The build-mode
decision (ADR 0008), the index-size steps, the FTS5 comparison and the write-path measurements of S6-T34 to S6-T39 are
not in it. *Fix:* add short entries that point to the task files, or say that task files are now the ledger.

**D12** (Low). `docs/journey/04-evolution.md`: the last dated entry is 13 Oct (line 230). Its rule is to record
direction changes. The objective plan (16 Nov), the maintainer's priority of 22 Nov, the model roles of 6 Dec and the
choice of `ReleaseFast` (ADR 0008) are not recorded. *Fix:* add one entry for each.

**D13** (Low). `docs/journey/README.md` line 49: "Pick work from `03-next.md`". The journey never names the objective
plan or the S7 plan, which `README.md` (line 156) and `CONTRIBUTING.md` (lines 122 to 124) give as the order of work.
*Fix:* name the plans first.

## 2. The integrator's documents

**D14** (High). The `ss_index_folder` comment in `zig/include/search_simpli.h` (the block above its declaration,
line 707) and the Dart `SearchSimpli.indexFolder` comment (`lib/src/search_simpli_base.dart` lines 572 to 593) do not
say what a write does to the index folder. With `update: true` the call goes through `apply.applyBatch`
(`zig/src/core/indexer.zig` line 397), the path of `ss_apply_changes`: it maps the previous generation, writes
`ss-tmp-<16 hex>.part` files, needs room for one generation, and can fail with `NoSpaceLeft`. A kill can leave those
names. The index must not be in a synced or backed-up folder while it writes. All of this is said only at
`ss_apply_changes` (header lines 887 to 912) and Dart `applyChanges` (lines 496 to 533). An app that builds its index
with `indexFolder` learns none of it from the function it calls. *Fix:* give `ss_index_folder` and `indexFolder` the
same paragraph, or a pointer to it that names the update case.

**D15** (High). `bindings/dart/search_simpli/README.md`, "`SearchSimpli` API" (lines 76 to 173) and "Known
limitations" (lines 369 to 385), say nothing a host must do or avoid. Not missing from it: nothing may change mapped
index files in place while a handle is open or a write runs; a write needs free space for one generation;
`ss-tmp-*.part` names belong to the engine; the index folder must not be in iCloud Drive or any synced folder. The
package README is the integrator's entry. These duties exist only in source doc comments, the header and
`CHANGELOG.md` 0.13.3 to 0.13.8. *Fix:* add a short "What the host must do" section that points to
`docs/generation-lifecycle.md`, "The rule for a host" and "Names that belong to no generation".

**D16** (Low). Header lines 887 to 890 at `ss_apply_changes` say the write puts the large sections in "unlinked scratch
files". The next sentence says that since 0.13.8 they are named files renamed into place. `docs/generation-lifecycle.md`
line 87 has the same heading and corrects it later in the paragraph. Only the three merge parts are unlinked now
(S6-T39). *Fix:* describe 0.13.8 first, and the merge parts as the only unlinked files.

**D17** (Medium). `docs/zig-engine-api.md`, "Functions" (lines 75 to 96), is what `README.md` line 96 points C ABI
readers to. The table has no `ss_scan` (contract 2.10.0), `ss_profile` or `ss_folder_profile` (2.11.0). All three are
exported by `zig/src/interfaces/abi.zig` and declared in the header. "Library builds" (lines 112 to 114) names three
targets. The `lib` step in `zig/build.zig` line 117 builds four, `aarch64-ios` included. *Fix:* add the three
functions and the iOS target.

**D18** (Medium). `docs/zig-rpc-service.md`, "Methods" (lines 24 to 33), lists the four reference methods and the
2.0.0 set. `zig/src/interfaces/rpc.zig` also dispatches `scan`, `profile` and `folder_profile`. "Runtime ownership"
(lines 84 to 86): "allocates section bytes ... once". Since S6-T35 the server maps the two large sections, and since
S6-T31 it reopens on a newer generation. "Remaining production work" (lines 88 to 96) lists "MCP or HTTP framing" and
"filter-aware statistics". `searchd mcp`, `serve --http` and S3-T3's visible-scope statistics exist. *Fix:* add the
three methods, restate the memory model, and strike the done items.

**D19** (Medium). `docs/publication-recovery.md` line 9: "Fully encode and validate document/vector, lexical, and
manifest bytes in memory". Since S6-T38 and S6-T39, a write over an existing index streams its lexical and documents
sections into named files that the publish renames. Only a later paragraph (line 62) says this. "Reader", lines 45 to
47 ("Read exactly the referenced ... files", "Decode ... into caller-owned workspaces"), predate S6-T35's mapping.
The crash matrix (line 58) speaks of two files; a generation has up to seven. *Fix:* restate the steps for the
streamed write and the mapped read, and point the matrix to `generation-lifecycle.md`'s file table.

**D20** (Medium). `docs/generation-lifecycle.md`. The status line (line 3) says "Nothing is deleted unless the caller
asks", with one exception, and line 125 says the one deletion policy "never deletes by 'unreferenced'". Since 0.13.8
the next write removes `ss-tmp-*.part` names that `MANIFEST` binds to no section; the same file's line 23 says so.
Line 7 says "up to six section files", but the table below it lists seven (`profile-N.hybprf` is the seventh). *Fix:* name the
temporaries sweep in the status line and at line 125, and say seven.

**D21** (Medium). `docs/profile.md` line 3: "built in S6-T28 Part 2 on `task/S6-T28` ...; not merged." S6-T28
merged 3 Dec 2026 as `9f3bb63` (`PROJECT-STATE.md` line 90), and `profile`/`folder_profile` ship in contract 2.11.0.
*Fix:* say merged, with the commit and the package.

**D22** (Low). `docs/evidence-pack-replay.md` lines 4 to 6 call pull request 29 "open". It merged as a record at
`11c9dfaa` (followed by `7cec7d9a`), as `docs/proposals/s7-t5-evidence-and-answer-replay.md`. *Fix:* link the
proposal file and say how it merged.

**D23** (Low). `docs/core-api.md` line 23: the internal part of the core module is "55 files". `zig/src/core/core.zig`
exports 63 names by `@import` (40 files and 23 tests). *Fix:* give today's count, or drop the number.

**D24** (Low). `docs/tool-protocol.md` line 9: "An MCP or HTTP adapter can map to the same methods later." Both exist
(`searchd mcp`, `searchd serve --http`); the same file's line 3 says so. *Fix:* drop the sentence.

**D25** (Low). `bindings/dart/search_simpli/README.md` lines 348 to 350 send the reader to an emulator-lock script under
the maintainer's home folder, in another workspace. A newcomer cannot run it, and it is a home path in a tracked file
(`CONTRIBUTING.md`, "Privacy"). *Fix:* drop the sentence or describe the lock in words.

## 3. The architecture documents

The format documents agree with the constants in the code. These are `HYBMAN02` (manifest minor 2.6), `HYBSEG01` (records v4,
v5, catalog v6), `HYBLEX01` to `HYBLEX04`, `HYBSRC01`/`HYBSRC02`, `HYBSTA01` to `HYBSTA03`, `HYBPRF01`, `fold-groups-v3`,
`fuzzy-v1`, `title-field-v1` and `filename-field-v1`. Each older document but one (D28) names what succeeded it.
`docs/layers.md`'s file table is generated from `scripts/check_layers.py`, which fails when the two differ, and it
passes at `7cec7d9a`.

**D26** (Medium). `docs/architecture.md`, "Option B: durable single-node Zig engine" (lines 37 to 95), describes the
engine in the present tense, and it is not the one built: "The Zig writer appends operations to a write-ahead log"
(line 49), WAL replay (line 84), HNSW and background compaction. The engine publishes whole generations with no
write-ahead log (`docs/incremental-indexing.md`, "What this is not"). A `searchd`-built index is lexical only (README
lines 145 to 147). The LLM interface (lines 118 to 125) lists four tools, where there are twelve. No section
describes the structure that exists: core, operations and interfaces; generations; the C ABI under the bindings.
`docs/measured-baseline.md` section 7.1 cites this file as "the documented design". *Fix:* mark Option B as the
target design. Add a short "as built" section that points to `layers.md`, `generation-lifecycle.md` and
`core-api.md`, and list the twelve tools.

**D27** (Medium). `zig/README.md`, which `README.md` (lines 91 and 157) points to for the command line and the code
layout. Line 3 still frames the folder as an engine "seed ... without pretending the durable engine already exists".
The feature list names `HYBLEX01` and `HYBMAN01` (lines 15 to 16). Line 69 says "Source contract is 1.3.0";
`contracts/CONTRACTS_VERSION` is 2.11.0. Line 78 lists "evolve `postings.zig` into a sorted dictionary, compressed
posting blocks" as next; `HYBLEX02` sorted the dictionary and `HYBLEX03` gap-codes the postings. Line 44 says
`zig build test` runs one step per folder and `fastmem`; `zig/build.zig` also runs the `profile` step. *Fix:* rewrite
the opening as the engine today, and drop or date the feature list and "next modules".

**D28** (Low). `docs/lexical-segment-format-v2.md` lines 3 to 6: "Written by `searchd index` (full and `--update`)".
It has no note that `HYBLEX03` (S6-T4) and `HYBLEX04` (S6-T8) replaced it for writing. The v1 and v3 documents do have
such notes. Also, `docs/documents-v5-source-v2-format.md` line 44 links `source-section-v1.md#line-maps`, an anchor that does not
exist (that file's sections are "Lines", "Layout", "Operations", "Reading", "Retention"). *Fix:* add "read only since
S6-T4", and point the link to `#lines`.

**D29** (Low). `docs/postings-design.md` line 3: "compression and top-k pruning remain". Postings are gap-coded
varints since `HYBLEX03`. *Fix:* say what remains (top-k pruning, block maxima).

**D30** (Medium). `docs/measured-baseline.md`. Its dated notes (lines 141 to 142) cover S6-T33 and S6-T34, but not
the later changes to what its tables measure. S6-T35 changed an open's memory, S6-T36 a fresh build's peak, S6-T37 and
S6-T38 an update's peak, and S6-T39 the space and bytes a write uses. Section 7.1 (line 490) states as today's
behaviour that `searchd serve` exits on a request of 1 MiB with no answer. S6-T32 (merged 7 Dec) raised the limit to
8 MiB, and `serve` now answers with an error and goes on. Section 11 (line 636) still lists S6-T32 as a follow-up.
*Fix:* add the dated notes in the same form and mark S6-T32 done.

## 4. The plans and the process

**D31** (Medium). `docs/plans/2026-11-16-objective-plan.md`, which `README.md` points to for the order of work and
for current numbers (lines 129 and 143 to 149). "Where the engine stands" (lines 61 to 80) is dated 16 Nov but reads
as the standing: disk "Gap, 4.4 times" (1.89 since S6-T9), core apart "holds in fact, not in structure" (B2 and B3
merged), "No `CONTRIBUTING.md`" (S6-T1), nine tools, and the path `zig/src/abi.zig`, which no longer exists. Row H2
(line 230) says "timing owed, not merged". S6-T23 merged 23 Nov. Line 246, "Paused for review ... Nothing in it is
built until the review is done", stands although H3 (S6-T24), H4 (S6-T28) and H5 item 6 (a) (S6-T26) are merged.
*Fix:* label the table "as of 16 Nov" with a row of today's state, mark H2 to H4 merged, and close the pause.

**D32** (Medium). `docs/plans/2026-11-22-text-search-implementation-spec.md` lines 3 to 4: "draft for review ...
**Nothing below is built.**" Steps H3, H4 and part of H5 were built from it and merged (S6-T24, S6-T28, S6-T26).
S6-T27 (H5 items 1 and 3) is built, and the S7 plan (line 81) says it is unmerged. *Fix:* give each step's state.

**D33** (Low). `docs/plans/2026-12-06-local-context-retrieval-plan.md`. The work table marks S7-T4 merged (line 124)
but not S7-T1 to S7-T3 (lines 121 to 123), which merged on 6 and 7 Dec. *Fix:* mark them.

**D34** (Low). `docs/plans/folder-knowledge-plan.md` line 3: "State: proposed, 2026-10-31". Series S3 is built and
merged (`PROJECT-STATE.md` lines 1460 to 1614). *Fix:* say done, with the series.

**D35** (Low). `docs/decisions/0001-zig-engine-boundary.md` line 3: "Status: proposed". The Zig engine is what ships.
ADRs 0003 to 0007 carry only "design note ... written ... before any code". `PROJECT-STATE.md` records 0005, 0006 and
0007 as accepted (lines 147, 167, 90), and their tasks merged. *Fix:* give each ADR an accepted or implemented line
with its task.

**D36** (Low). `docs/process/ROLES.md` lines 3 to 9, the opening paragraph. It refers the reader to another
repository's `ROLES.md`, which this public repository does not hold. It says an "Opus 5 tester ... merges to `main` with
`--no-ff`", and gives a check command without `scripts/check_test_counts.py`. It also names the pinned toolchain by a
path under a home folder. The S7 rule at line 52 overrides the roles for new tasks, but the opening reads as the rule.
*Fix:* restate the opening as today's loop, and point to the dated rules for history.

## 5. The core and the interfaces, as documented

`scripts/check_layers.py` enforces what `docs/layers.md` says about `zig/src/`: one-way imports, the module roots, the
`api`-only rule and every test reached. It does not check bindings or the Python reference, and `docs/layers.md`
lines 84 to 90 say so. Nothing checks the `bindings -> the C ABI only` line of the README's layer block (line 105); the
Dart package can call only the C ABI, by construction. No document describes the core as importing an interface. Three
places blur the line:

**D37** (Medium). `docs/layers.md` lines 70 to 72 make operations "the one seam ... the folder-knowledge operations
as canonical JSON". In the code, the core parses and writes that wire JSON itself: `zig/src/core/apply.zig`
`parseRequest` (line 371) parses the `apply_changes` request, and `find.writeFields`, `scan.writeJson`,
`source.writeSpanFields`, `source.writeOutlineFields`, `profile.writeRecord` and `apply.writeReportJson` are core API
names (`docs/core-api.md` lines 102 to 108). The follow-ups in `docs/core-api.md` (lines 232 to 271) list core work done
in operations, but not the contract's JSON kept in the core. *Fix:* say which JSON the core owns (the per-item fields
and the `apply_changes` request) and which the operations own, or file a task to move it.

**D38** (Low). `docs/authorization.md` line 103: "In the core (`service.ScopedService`)". `service.zig` is in
operations (`zig/src/ops/service.zig`; `scripts/check_layers.py` `FILES`). *Fix:* say operations.

**D39** (Low). `docs/layers.md` lines 88 to 90: the Python reference "and the scripts beside it ... talks to the
engine only as a process". `scripts/capture_query_outputs.py` (`ss_open`, line 146) and
`scripts/capture_find_pages.py` (`ss_find`, line 89) call the C library through `ctypes`. *Fix:* say that some measurement scripts call the
C ABI.

## 6. Root-level leftovers

**D40** (Medium). No document maps the repository root. `README.md` lines 9 to 10 name `search.py` and
`src/search_platform/` only. These are not named there: `evaluate.py`, `zig_gateway.py`, `export_zig.py`, `embed_query.py`
and `knowledge_tools.py` (each a few lines that call into `src/search_platform/`), `benchmark_scale.py`,
`relevance_smoke.py`, the root package `search_platform/` ("Compatibility package for running the prototype
directly"), `src/__init__.py`, and `benchmarks/` (result files from July to October 2026). Each is explained only in
a topic document (`tool-protocol.md`, `query-embedding-gateway.md`, `python-zig-bridge.md`, `relevance-benchmark.md`).
None of them says whether the entry is maintained, kept as the reference, or historical. *Fix:* a short table in the
README or `CONTRIBUTING.md`: each root entry, what it is, and its status.

**D41** (Low). There are two files named `relevance_smoke.py`: the root one is the runner, and `scripts/relevance_smoke.py`
is a wrapper that forwards to it (its docstring). `CONTRIBUTING.md` lines 51 to 54 and the `checks` job call both,
with different arguments, and no document says they are the same program. *Fix:* say so where they are run.

**D42** (Low). `docs/tool-protocol.md` lines 11 to 16, "Start", launches the Python `knowledge_tools.py`. The
product's server, `searchd serve`, comes only in the status line. A newcomer cannot tell which of the two tool
processes is the one to use. *Fix:* start with `searchd serve`, and call the Python process the reference.

## Proposed fix tasks

Ordered by value. Each is one sitting for one builder.

1. **Host duties on every write entry (D14, D15, D16, D19, D20).** Give `ss_index_folder`'s header comment and the Dart
   `indexFolder` comment the write paragraph that `ss_apply_changes` has, with the update case named. Add a "What the
   host must do" section to the Dart package README. Correct the "unlinked" wording, restate the publication steps for
   the streamed write and the mapped read, and name the temporaries sweep in `generation-lifecycle.md`. The header is
   a digest input: the natives must be restamped, and `bindings_generated.dart` regenerated by `ffigen`, since it
   copies the header's comments.
2. **The C ABI and JSON-RPC references at contract 2.11.0 (D17, D18, D21, D22, D23, D24).** Add `ss_scan`,
   `ss_profile` and `ss_folder_profile` and the iOS target to `zig-engine-api.md`. Add the three methods to
   `zig-rpc-service.md`, restate its memory model and strike the work that is done. Mark `profile.md` merged, link the
   S7-T5 proposal from `evidence-pack-replay.md`, and correct the two small counts and the tool-protocol sentence.
3. **The front door (D1, D2, D3, D4, D5, D9).** README: twelve tools, the 0.13.8 native sizes, a link to the measured
   baseline with the update cost, the build mode of the direct-search figures, and the missing commands.
   `PROJECT-STATE.md`: line 3 split into dated sections, S6-T40 added. `docs/README.md`: the missing entries and the
   current formats.
4. **The contributor's process (D6, D7, D11, D12, D25, D36, D41).** `CONTRIBUTING.md`: the `native-package` workflow,
   the S7 roles and who merges, the two `relevance_smoke.py`, and where experiments are recorded now. The opening of
   `ROLES.md` restated. One entry each in `EXPERIMENTS.md` and `04-evolution.md`. The home-folder references removed
   from the Dart README and `ROLES.md`.
5. **What is next, in one place (D8, D10, D13, D31, D32, D33, D34, D35).** `03-next.md`'s live queue dated and
   emptied of merged rows, with "next after S6-T39" at the top. The objective plan's standing table labelled and
   brought up to date, H2 to H4 marked merged, and the pause closed. The implementation spec, the S7 table, the S3
   plan and the ADR status lines corrected. The board and the journey README point to the plans.
6. **Architecture as built, and the root (D26, D27, D28, D29, D30, D37, D38, D39, D40, D42).** `architecture.md`
   gets an "as built" section with Option B marked as target, and `zig/README.md` is rewritten as the engine of today.
   Also: the v2 lexical note and the broken anchor, the postings status, `measured-baseline.md`'s dated notes for
   S6-T32 and S6-T35 to S6-T39, the JSON ownership in `layers.md` and `core-api.md`, the two small layer wordings, and
   a table of the repository root.

## Could not determine

- **`searchd` is 2,389,816 B** (`README.md` line 124). No `searchd` is built in this worktree. A
  `zig build -Doptimize=ReleaseFast` and a `stat` settle it.
- **"Quoted queries do not enforce phrase order"** (`zig/README.md`, "Current limitations"): whether
  `search_knowledge`/`query` still ignore quotes after S3-T2 (which gave `find` phrases). A query with a quoted phrase
  on a built `searchd` settles it.
- **The README's read figures** (a `searchd query` process "about 0.02 s" at 10,000 files) against
  `measured-baseline.md`'s 27 to 30 ms. That baseline was taken on a loaded machine and its rerun is owed. The rerun
  (`scripts/measured_baseline.py ... --rerun-loaded`) settles whether the README is still right.
- **The direct-search limits under `ReleaseFast`** (README lines 130 to 132). `scripts/direct_search_crossover.py`
  run on today's build settles it.
- **Whether `native-package` is green, and whether it is required before a merge.** No network was used. The
  workflow's run list on GitHub settles it.

## Not audited

The task files and reviews, by instruction. Also not audited: `docs/evidence/`, `docs/research/`, `docs/requirements/`,
`docs/use-cases/`, `docs/recreation/`, `docs/testing/`, `docs/status-history.md` (history by design), and the October
search-quality documents beyond their status lines. `skills/folder-knowledge/SKILL.md` and the fixture READMEs had
their links followed only. The JSON schemas in `contracts/` were checked for the contract version and the tool names,
not field by field against the code. The Dart `CHANGELOG.md` was read for 0.13.1 to 0.13.8 only. The Python
reference's own doc comments were not read. The local `main` already carries a later merge (S6-T42, after
`7cec7d9a`) that this audit does not cover.
