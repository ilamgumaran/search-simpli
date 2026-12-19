# CAP-28 — An update that changes nothing writes nothing

Status: Accepted (orchestrator); not Validated · drafted in Part 1 of [S6-T56](../tasks/S6-T56.md) and corrected in Part 2 by
the orchestrator's rulings 11 to 26; implemented on `task/S6-T56` (code, tests, contracts 2.12.0, package 0.13.16). The maintainer
may overrule any ruling recorded here.

**Numbering.** On `main` at `7ff55b0e` the highest ids are CAP-27, FR-50, NFR-24 and CFT-41; the open branch `task/S6-T27` holds
CAP-26 and the requirements between (taken although not merged, as CAP-27's record did). So this record takes **CAP-28**,
**FR-51** to **FR-58**, **NFR-25** and **NFR-26**, and **CFT-42** to **CFT-47**. The register's rows came with Part 2, with this record; FR-58 was added by [S6-T57](../tasks/S6-T57.md).

## 1. Proposal

- **Problem.** Every update writes a whole new generation, and so does one that finds every file unchanged. Measured in Part 1 on
  generated text (48,000 files of 1,000 to 3,000 bytes, 31,369 terms, 6,175,417 postings, macOS arm64, 0.13.15, warm): an update with
  nothing changed writes 138.8 MB (a walk) or 139.2 MB (a host batch) in five or four new section files and two replaced control
  files, takes 0.94 to 1.05 s (a walk, which reads and hashes every file) or 0.27 to 0.33 s (a host batch), and leaves the folder
  one full index larger (so, with `keep_generations` unset, the default of the library and of the Dart binding, every launch of a host
  that looks at its folders adds 139 MB). In all of these cases the new sections are the old bytes: Part 1 compared the two
  generations file by file and found no difference outside the generation's own number, the file names that carry it and the
  checksums that follow from them.
- **Who it serves:** a human user (a folder that is looked at often does not grow) · an agent user (a host that checks its folders at
  every start is not made to open the index again and pay the first query's key pass again) · a contributor (one test, in the one
  core function, shared by every interface).
- **HIO tie:** the seam. A person or an agent asks "has anything changed?"; the engine answers by writing nothing, and says so.
- **One-line success notion:** "an update that changes nothing leaves the index folder exactly as it was, says so in its report,
  and every update that changes something writes the bytes it writes today."

## 2. Motivating use case(s)

- Primary use case: [`UC-007`](../use-cases/uc-007-family-folders-on-a-phone.md), family folders on a phone: the app looks at its
  folders at every start.
- Other affected use cases: [`UC-001`](../use-cases/uc-001-personal-files.md) (a folder indexed from a script or a scheduler),
  [`UC-004`](../use-cases/uc-004-mcp-external-agent.md) (`apply_changes` through MCP).

## 3. Functional requirements (new or changed)

| ID | Requirement (testable) | New / changes | Traces to |
|---|---|---|---|
| FR-51 | **The definition.** An update *changes nothing* when the generation it would publish differs from the current one only in (a) its own number, (b) the names that carry that number, (c) the checksums that follow from (a) and (b): the state section's header checksum, the manifest's binding of the state section, the manifest's own checksum, and the one-line `INDEX-STATE.json`. No time is stored in any file, so no field of a write's own is left over. Anything else is a change (a changed modification time with equal bytes, a rename, a label, an option that differs from the manifest's record, an older form of the index) and is written as today (ruling 12). The test of a case is to force the write and compare, section by section; the forced write is a test-build switch only, there is no force option in the product (ruling 19). | new | UC-007 |
| FR-52 | **A kept generation.** An update that changes nothing publishes nothing: no file of the index folder is created, renamed, removed or touched (listing equal in name, size, inode and modification time), `MANIFEST` and `INDEX-STATE.json` among them. The writer lease (`WRITER.LOCK`) is taken as today and the folder's leftovers (`ss-tmp-<16 hex>.part`) are swept as today, before the test (ruling 16); the listing is equal where `WRITER.LOCK` exists and no leftover was there. A kept update prunes nothing: `keep_generations` acts at the next update that publishes (ruling 15). An update that keeps its generation creates and writes no file (the lock file `WRITER.LOCK` is opened for writing, as before, so it must already exist and be writable: a missing or read-only lock fails with `AccessDenied`, as in 0.13.15), so it now succeeds on an index folder the caller cannot write to (the validator's case: a folder of mode 555), where 0.13.15 failed with `AccessDenied`. It holds on every update path: `ss_apply_changes`, `ss_index_folder` over an existing index, `searchd index --update`, `searchd apply`, `apply_changes` through `searchd serve --allow-write` and `searchd mcp --allow-write`, and what the Dart binding calls. A rebuild (`fresh`, `searchd index` without `--update`) is not an update and writes as today. | new | UC-007 |
| FR-53 | **One test, in the one core function.** `apply.zig`'s `applyParsed` (every path goes through it) decides after the changes have been applied to its table and before it merges, encodes or numbers anything. It calls a generation "nothing" only when it can show every term of FR-51; where it cannot tell, it writes (ruling 13: the cheap test, no second table; two conflicts that cancel out, and an `INDEX-STATE.json` that is missing or names another generation, are written although equal). The cases of the task's ruling 4 sit on the sides Part 1 measured (the Report's table); `ss_import_json`, `searchd import-json` and `init-demo` are not updates (ruling 11). | new | UC-007 |
| FR-54 | **The report says it.** The report of an update that kept its generation ends with `"published": false`; the field is **absent from every other report** (ruling 14). `generation` is the generation current after the call (the kept one). `documents`, `terms` and `postings` are the kept generation's, `recovered` is absent, `ms` is the call's time, `pruned_files` and `prune_failures` are not in the report (ruling 15); `added`, `changed`, `removed` and `moved` are 0, and so is `roots_removed`, unless the batch removed a root that a later change in the same batch brought back as it was (the count then says the removal; the review's case C01), and `unchanged` the files carried; `pending`, `rejected`, `conflicts`, `too_large`, `unreadable`, `budget_exhausted` and `bytes_read` are what the call found, as today. A caller that sends `expect_generation` takes the number from the report. Contract 2.11.0 to 2.12.0; the Dart `ApplyChangesReport` and `IndexFolderReport` gain `published`, a `bool`, `true` when absent; no other Dart signature and no ABI symbol moves. | new | UC-007 |
| FR-55 | **A running server does not reopen for a kept generation.** `serve` and `mcp` reload the index after an `apply_changes` only when it published (before: after every successful one). One condition, `ops.keptGeneration` (ruling 17). | changes `S4-T6`'s reload | UC-004 |
| FR-56 | **Every update that changes something publishes the bytes 0.13.15 publishes**, section for section. No format changes. The Python reference keeps its generation the same way, in the smallest way: `generation` stays and `published` is false when the roots, files and skipped list it holds are equal after the call (ruling 18). | new | INV-07 |
| FR-57 | **FR-49's "written by every build and update"** reads "written by every build and every update that publishes". | changes FR-49 | UC-001 |
| FR-58 | **A generation is kept only if the files the write before 0.13.16 checked or replaced pass those checks** (S6-T57; the definition of FR-51 read with this). A damaged or absent one is a change, or the error it was: the update publishes the generation 0.13.15 writes, byte for byte, or fails with the error 0.13.15 failed with. With the file-name index on, the file-name catalog (the manifest's size, checksum, record version and counts) and the file-name word section (`carryLexical`'s conditions: size, checksum, version, counts) must both be whole; 0.13.16 kept a generation whose file-name catalog or word section was damaged or absent, which every update before it mended. An index with every file whole is kept exactly as before. Its limit (S6-T57 rulings 10 and 11 and its review): a section is judged by the size and checksum its manifest records, as the write and the reader judge it, not against the documents; so a section that is a symbolic link to a whole copy is kept (0.13.15 wrote a regular file in the next generation, and 0.13.16 kept such a link for every section), and a section whose checksum, its record in the manifest and the manifest's own checksum were all made by hand to match other content is kept (for the catalog, a file-name search then fails with `FilenameCatalogMismatch`). | changes FR-51, FR-53 | INV-07 |

## 4. Non-functional impact

| ID | Requirement / impact | Target or constraint |
|---|---|---|
| NFR-25 | **Cost.** The time and the peak of the physical footprint of an update that changes nothing are not above 0.13.15's in any cell, on every path of FR-52. Measured by reading the stage line (warm, 48,000 files): the work before the test is 24 of 229 to 272 ms for a host batch (open the previous generation 15 ms, its state 6 ms, the changes 1 ms) and 740 of 1,030 ms for a walk (the walk's reading and hashing, which a kept generation does not shorten). | not above; a figure with what its text is made of |
| NFR-26 | **The test errs toward writing.** For every case the test calls "nothing", the forced write differs from the current generation only in FR-51's fields; the test never calls a change "nothing". | zero counter-examples across the task's cases; a planted fault per term of the test |

## 5. Contracts touched (CON)

- `contracts/tools/apply_changes.result.schema.json`: a `published` property (boolean, `false` only) and the description of
  `generation` ("the generation current after the call"); the docs of `ss_apply_changes` and `ss_index_folder` in
  `zig/include/search_simpli.h` and the generated Dart bindings' comments; `docs/tool-schemas.md`; the report writers
  (`apply.writeReportJson`, `abi.zig`, `cli.zig`).
- Backward compatibility: the field is added and is absent from a report of a generation written; a reader that ignores unknown
  fields is unaffected, and one that does not reads `published` as true when absent. No ABI symbol is added. Contracts 2.11.0 to
  2.12.0.

## 6. Invariant compliance (INV)

- INV-01 retrieval≠generation: N/A.
- INV-03 pre-rank authorization: a kept generation is the generation the caller could already read; a labels or roots change is a
  change (Part 1: both write).
- INV-06 dependency-free base: complies; no dependency.
- INV-07 versioned/checksummed formats: complies; no format changes (FR-56). The test never reads a section's content, only the
  manifest's flags and meta and the state section, which are already checksummed when read.
- INV-08 deterministic ordering: complies; no ordering changes.
- INV-09 complexity earned by measurement: 139 MB and 0.23 to 0.37 s (a host batch) written for nothing, measured in Part 1.
- INV-11: N/A.

## 7. Register updates (fill when consolidating — step 4)

- Done with Part 2 (ruling 22): the capability catalog row (CAP-28), FR-51 to FR-57, NFR-25 and NFR-26, CFT-42 to CFT-47 in
  `docs/requirements/README.md`, and the same requirements in `docs/recreation/specification.md`; `CONTRACTS_VERSION` 2.12.0
  (the contract is the existing tool schema, so no CON row is added).

## 8. Conflict check (step 5 — required)

Found by reading every place that assumes an update raises the generation or replaces `MANIFEST` (the Report's list of readers).

| CFT | Between | Tension | Resolution | Status |
|---|---|---|---|---|
| CFT-42 | FR-49 and FR-52 | "written by every build and update" against an update that writes no profile section | FR-57: "every update that publishes" | Resolved (scope) |
| CFT-43 | `docs/generation-lifecycle.md` ("every folder writer publishes") and FR-52 | the lifecycle table and rule say a writer publishes | the document says a writer publishes unless it changes nothing; the table of writers is kept | Resolved (document) |
| CFT-44 | `rpc.zig`, `mcp.zig` (a successful apply sets `reopen`) and FR-55 | a server reloads, and pays the first query's key pass again, for a generation that did not move | FR-55: `reopen` only after a published update (`ops.keptGeneration`); a test in each server (ruling 17) | Resolved |
| CFT-45 | CAP-23 / FR-32 / FR-33 (retention runs at publish) and FR-52 | a kept update has no publish, so `keep_generations` prunes nothing; before, an update with nothing changed pruned (measured: 15 files for `keep_generations` 1 over three generations) | ruling 15: a kept update prunes nothing and its report has no prune fields; the next update that publishes prunes. The maintainer's D10 (what retention should be) stays open beside it | Resolved (D10 stays open) |
| CFT-46 | the compatibility tests (`compat_98c4a2b_test.zig:207`, `compat_s6t7_test.zig:118`, `compat_s6t8_test.zig:137`, `compat_s6t9_test.zig:186`) and FR-52 | "the first update of an older index publishes the current format" is today a no-change update | an older format is a change (FR-51 (c) and Part 1: the profile section, the state section, the manifest meta differ); the test reads the manifest's flags | Resolved |
| CFT-47 | tests that made a generation by a no-change update (Python and Zig, listed in the task's Part 2 Report) | they expected generation N+1 | reworked to change a file first (ruling 19); no force option in the product | Resolved (tests) |

## 8b. Dependencies

- Depends on [S6-T55](../tasks/S6-T55.md) merged (its owed tests are Part 0 of S6-T56). No unbuilt capability.

## 9. Acceptance gate (step 6 — decidable before building)

Metric · baseline (0.13.15) · fixture · threshold · rule. Measured in the cells of the task's Report (one generated text of 48,000
files, one of 300 files with ASCII, accented Latin and Tamil words; a host-batch base of each).

- **Listing.** An update that changes nothing, on each of the six paths of FR-52: the listing of the index folder (name, size, inode,
  modification time of every entry) equal before and after. Threshold: equal. Rule: fail on any difference.
- **Forced write.** For every case the test calls "nothing", the write forced with 0.13.15: every section file byte-equal, the
  manifest, the state section and `INDEX-STATE.json` equal apart from FR-51's fields. Threshold: no other byte. Rule: fail on one.
- **Changes.** For every case that changes something, the bytes published equal 0.13.15's, section for section (cmp). Threshold:
  zero bytes.
- **Time and footprint.** Not above 0.13.15's on any cell of NFR-25 (medians of at least 8 interleaved rounds after one discarded,
  1-minute load under 6; the spread named). Rule: a cell above the spread of 0.13.15's fails.
- **Answers.** A set of queries (find, scan, query, evidence, list-files, roots, folder-profile) equal before and after, through a
  handle opened before the update, one opened after it and a running server; Part 1 measured the forced write: 53 of 53 equal once
  the generation number and the cursor's generation prefix are masked, so the one thing a reader sees change today is the number.
- **Planted faults.** NONE first, then one per term of the test, each in its own tree copy (a root's label not compared, a
  modification time not compared, the skipped list not compared, an option not compared with the manifest's record, an older
  form's marker not read, the pointer not read) and per report and server term (the field written on a published report, missing
  on a kept one, the server's condition removed): each fails a named test.
- `pending`: no phone or Android figure.

## 10. Evidence plan (step 8)

- Tests to add: one per case of the task's ruling 4 on both sides, in `zig/src/tests/` and the Python reference's own tests; the
  six paths' listing test; the reload test of FR-55.
- `EXPERIMENTS.md`: not planned. `PROJECT-STATE.md`: contract and package versions with Part 2.
- Status advances: proposed (this record) → approved → implemented → validated.

## 11. Open decisions

Ruled by the orchestrator in rulings 11 to 26 of [S6-T56](../tasks/S6-T56.md), recorded for the maintainer's review:

1. **The report's field:** `published`, `false` only, absent from every other report; `generation` is the generation current after
   the call (ruling 14). Contracts 2.12.0.
2. **A pointer that is missing or names another generation:** a change; the test reads `INDEX-STATE.json` (ruling 13).
3. **Retention on a kept generation:** none; the next update that publishes prunes (ruling 15). **D10, what retention should be,
   stays the maintainer's and open.**
4. **The sweep and the lock:** as today, the sweep before the test, the lock taken and created if absent (ruling 16).
5. **A host batch over a walked index drops `readable`:** left as it is, recorded (ruling 25); two writes for nothing.
6. **A walk skipping the read of a file whose size and modification time equal the recorded ones:** not part of this capability
   (FR-50 is the maintainer's decision; ruling 25).

## 12. Maintainer approval (step 6b — required before build)

- **The capability.** The maintainer decided on 18 Dec 2026 (on [the plan of 6 Dec](../plans/2026-12-06-local-context-retrieval-plan.md),
  D9): "yes, an update that changes nothing should write nothing".
- **The definition (FR-51) and the gate (section 9)** were accepted by the orchestrator in rulings 11 to 26 of S6-T56 under that
  decision, recorded here for the maintainer's review, who may overrule.
- Approver: accepted by the orchestrator in the rulings after Part 1 (rulings 11 to 26), recorded for the maintainer's review; the
  maintainer may overrule.
- Date: 2026-12-18.
- Commit: the commit that adds this record (S6-T56 Part 2, `task/S6-T56`).
- **FR-58** (S6-T57) was ruled by the orchestrator (ruling 7 of S6-T57) under the maintainer's decision of 18 Dec 2026 and is recorded for his review, who may overrule.
- Status: Accepted (orchestrator); not Validated.
