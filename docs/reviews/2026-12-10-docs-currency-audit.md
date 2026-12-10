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
