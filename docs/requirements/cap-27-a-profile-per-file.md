# CAP-27 — A profile per file: what each file holds, stored or computed

Status: Implemented on `task/S6-T28` (S6-T28 Part 2), verified; timed 3 Dec 2026 at `bf54bd3`, set A failing 43 of 166 cells; rework 4 took the profile's analysis out of LLVM's machine outliner's reach, and at `4bf9cb6` 6 of 166 fail; 117 read-path functions still differ from `main`'s (rework 5); verified PASS WITH FINDINGS on rework 4; the maintainer accepted the six cells on 3 Dec 2026 as a known shortfall; merged 3 Dec 2026 as `9f3bb63` · accepted as design
by the orchestrator's rulings P1 to P14 of 30 Nov 2026 (recorded for the maintainer's review), designed in
[ADR 0007](../decisions/0007-a-profile-per-file.md), built by [S6-T28](../tasks/S6-T28.md) Part 2 (the note's **2a**
only, ruling P1); the user document is [profile](../profile.md). Not Validated

**Numbering.** On `main` at `1046936`, the highest ids are CAP-25, FR-42, NFR-20 and CFT-36 (the register says new
conflicts append as CFT-37). The open branch `task/S6-T27` adds a record CAP-26 with three functional and one
non-functional requirement and no conflict; its numbers are taken although it is not merged (ruling P14). So this
record takes **CAP-27**, **FR-46** to **FR-50**, **NFR-22** to **NFR-24** and **CFT-37** to **CFT-41**.

## 1. Proposal

- **Problem.** The index keeps no kind, script, date or modification time for any file
  ([ADR 0007 §1](../decisions/0007-a-profile-per-file.md#1-what-the-index-keeps-per-file-today-and-where-a-record-could-be-made)).
  "Which files are tables", "which files mention dates in March" and "what is in this folder" cannot be asked:
  0 of 19 such questions are answered today (ADR 0007 §9).
- **Who it serves:**
  - a human user: what a folder holds, before searching it;
  - an agent user: which files to read, and a one-line description of a file;
  - a contributor: one record, the same in the Python reference.
- **HIO tie:** the seam between the folder and the model. The model is told what kind of data each file holds.
- **One-line success notion:** "which files" questions answered exactly from profiles alone (ruling P9: at least
  17 of 19), and no answer an existing caller gets changes.

## 2. Motivating use case(s)

- Primary: [`UC-001`](../use-cases/uc-001-personal-files.md), personal files (tables of costs, logs, notes in two
  scripts).
- Also:
  - [`UC-004`](../use-cases/uc-004-mcp-external-agent.md): the MCP tools `profile` and `folder_profile`;
  - [`UC-007`](../use-cases/uc-007-family-folders-on-a-phone.md): on a phone through `ss_profile`,
    `ss_folder_profile` and the Dart methods.

## 3. Functional requirements (new)

| ID | Requirement (testable) | New / changes | Traces to |
|---|---|---|---|
| FR-46 | **The record, `profile-v1`.** Keys in this order: `root_id`, `path`, `kind`, `bytes`, `lines`, `scripts`, `title`, `headings`, `terms`, `dates`, `numbers`, `table`, `modified_ms`, `content_hash`, `same_as`. `kind` is one of `prose`, `markdown`, `table`, `structured`, `log`, `source`, `list`, `other-text`, by the decision list K1–K15 of ADR 0007 §3 over the file's first 65,536 bytes. Every other field follows ADR 0007 §4 with the rulings: `headings` in full, at most 12, each at most 120 code points (P5); `dates` is `{count, earliest, latest, ambiguous_dates, months, months_more}`, `months` the distinct `YYYY-MM` of unambiguous dates, ascending, at most the latest 24, `months_more` the count of earlier ones left out (P6); `title` the first heading, else the first non-empty line for `prose`, `markdown`, `list` and `other-text`, else `null` (P7). `terms` are the 12 analysed terms of highest tf × idf, tf the term's count over the file's chunks as the lexical section counts it, N and df the chunks visible to the request (roots ∩ labels; P4). `content_hash` is the source section's SHA-256, `null` for a file without a source record. `same_as` counts the other files in the request's scope with the same `content_hash`. | new | UC-001, UC-004, UC-007 |
| FR-47 | **`profile`**, a read-only operation on every interface: `searchd profile <dir> <root_id> <path>`, `ss_profile(handle, request_json)`, the RPC method and MCP tool `profile` (read-only; not in `--baseline`), Dart `SearchSimpli.profile`, and the Python reference. Request `{root_id, path, roots?, principal_labels?}` (`principal_labels` from a trusted caller only, as every scoped operation), unknown fields refused. The result is `{request, generation, scope, warnings, profile}` with the record of FR-46. A file the caller may not see, or that is not indexed, is `not_found` with the message `read_span` gives (`not indexed or not retained: <root_id>/<path>`). An indexed file that has no record (a pending file; a file without a source record in an index without the section) gives `profile: null` and the warning `not_profiled`. Schemas `contracts/tools/profile.{request,result}.schema.json`. | new | UC-001, UC-004, UC-007 |
| FR-48 | **`folder_profile`**, a read-only operation on every interface: `searchd folder-profile <dir>`, `ss_folder_profile`, RPC and MCP `folder_profile` (read-only), Dart `SearchSimpli.folderProfile`, the Python reference. Request `{roots?, path_prefix?, principal_labels?}`. Over the files `list_files` gives for the same scope (roots ∩ labels ∩ `path_prefix`), the result is `{request, generation, scope, warnings, files, not_profiled, kinds, scripts, folders, dates, terms, copies}`: `files` the profiled files; `not_profiled` the others, with the warning `not_profiled` when it is not 0; `kinds` a count for each of the eight kinds in FR-46's order; `scripts` the files by their first script, most files first, ties by name; `folders` the files by (`root_id`, first path component, `""` for a file at a root's top), in that byte order; `dates` `{files, earliest, latest}` over the files that hold an unambiguous date; `terms` the 20 terms of highest summed tf × idf, tf summed over the chunks of the files in scope, N and df as FR-46; `copies` `{files, groups}`, the files that have an exact copy in scope and the number of distinct contents they share. Schemas `contracts/tools/folder_profile.{request,result}.schema.json`. | new | UC-001, UC-004, UC-007 |
| FR-49 | **The stored section.** Every build and update through `apply` (`searchd index`, `--update`, `searchd apply`, `ss_index_folder`, `ss_apply_changes`) writes `profile-N.hybprf` (`HYBPRF01`, XXH3-64 checksummed), holding the fields that depend on the file alone (`kind`, `bytes`, `lines`, `scripts`, `title`, `headings`, `dates`, `numbers`, `table`, `modified_ms`) for every indexed file, retained or not, with no flag. The manifest binds it by name, length and checksum in a `profile` key of its meta, which older readers ignore. An unchanged file's record is carried; a changed file's is made again from the bytes the writer read; a removed file's is gone. An index without the section (built before the change, or by an import) gives records computed on request from the source section, `modified_ms` `null`. A file of a root whose bytes are not kept gets a stored record whose text fields hold only text the index already keeps for it as chunk text (ruling P11; §8, CFT-38). | new | UC-001, UC-007 |
| FR-50 | **The walk records the modification time.** A walk-built change (`searchd index`, `--update`, `ss_index_folder`) records each file's `mtime_ms` (`@divFloor` of the stat's nanoseconds by 1,000,000; no new system call) in the state section and in the stored record. It is never used to decide whether a file changed: every walked file is still read and hashed. A host's `apply` without `mtime_ms` records `null`, as today. `list_files` still writes `mtime_ms: null` (ruling P1). | changes FR-20 (what a walk records) | UC-001, UC-007 |

## 4. Non-functional impact

| ID | Requirement / impact | Target or constraint |
|---|---|---|
| NFR-22 | Deterministic and agreed. Two builds of one untouched folder give byte-identical profile sections; every list has a stated order and ties are broken by bytes; no clock, locale or seed enters a record apart from `modified_ms`. The Python reference gives the same JSON for `profile` and `folder_profile`, byte for byte, with `terms` on the footing BM25 has (an f64 tie could order two terms differently; ruling P13). | Tests: two builds compared; the fixtures' records field by field in Zig, Python and Dart; the reference against the engine on the fixtures, the P10 files and the judged folder. |
| NFR-23 | Nothing existing changes. Every answer an existing caller gets (ranked search, `find`, evidence, `read_span`, `outline`, `scan`, `list_files`, `index_status`, the reports of `index`, `--update` and `apply`) is byte-identical to `main`'s on the three 10k corpora, the judged set, the usage scenarios and the reference comparison. The 181 judged questions, their judgments and digests are untouched. In the index folder, `documents`, `lexical`, `source`, `filenames` and `filename-lexical` keep their bytes; the state section (the recorded times, same length) and `MANIFEST` (the `profile` key) change, and `profile-N.hybprf` is new. | Shown in the S6-T28 Report with `main`'s and the head's `searchd` on the same folders; the old-reader demonstration of ruling P2 with `main`'s `searchd`. |
| NFR-24 | What storing costs is measured on the real code, per corpus: the section's bytes and share of the index; the time added to a full build, a one-file update and an open (ruling P3). A build more than 15 % slower than `main`'s on any 10k corpus is listed as a shortfall for the maintainer, with where the time goes; no field is dropped to reach it. | Sizes in the Report (Part 2); times measured by the two timing runs of 3 Dec 2026 (set B): a full build +3.9 to +9.0 % over `main`'s at `bf54bd3`, +0.4 to +3.6 % at `4bf9cb6`, under the 15 % bar on every 10k corpus; a one-file update +1.0 to +5.7 % and an open +0.6 to +1.6 % at `4bf9cb6`. |
| NFR-05 / INV-03 | Labels and roots filter before any count. | The scope test: a hidden label domain is indistinguishable from an absent one in every `profile` and `folder_profile` payload, on every interface with a scope or a principal (ruling P4). |
| NFR-13 | Bounded workspaces. | A record is made from bytes already in memory; the head is at most 65,536 bytes; the section is read only by `profile` and `folder_profile`, never by an open. |
| NFR-01 / INV-06 | No dependency. | Zig standard library; Python standard library. |

## 5. Contracts touched (CON)

- New schemas, beside the other tool schemas (CON-02's family): `contracts/tools/profile.request.schema.json`,
  `profile.result.schema.json`, `folder_profile.request.schema.json`, `folder_profile.result.schema.json`. No
  existing schema changes (ruling P1: `list_files`, `evidence` and `search_knowledge` are the later task's).
- C ABI: two new functions, `char *ss_profile(ss_handle *handle, const char *request_json)` and
  `char *ss_folder_profile(ss_handle *handle, const char *request_json)`, with `ss_find`'s memory and error
  conventions. The header gains a "Contract 2.11.0" paragraph. No existing declaration changes; no error code is
  added.
- Index format: a new optional section `profile-N.hybprf` and a new optional `profile` key in the manifest meta.
  No manifest flag bit: `main`'s reader refuses an unknown flag (`zig/src/core/manifest.zig` 481–482) and ignores an
  unknown meta key (`parseMeta`, 961–975), so the binding is a meta key (a departure from ADR 0007 §6, which
  proposed a flag bit).
- **Version: contracts 2.10.0 → 2.11.0, Dart 0.12.0 → 0.13.0** (ruling P14; moved up if S6-T27 merges first).
- Backward compatibility: a caller that calls neither operation sees no change. The Dart package accepts exactly its
  own contract version, as at every step. MCP `tools/list` and `searchd`'s usage text gain two entries each.

## 6. Invariant compliance (INV)

- INV-01 retrieval≠generation: complies; the record is derived by fixed rules, never written by a model.
- INV-02 citations: complies; a record names root and path.
- INV-03 pre-rank authorization: complies; roots and labels filter before every count and statistic (FR-46, FR-48).
- INV-04 chunker identity: N/A; `terms` use the chunks as indexed, under their recorded chunker.
- INV-06 dependency-free base: complies.
- INV-07 versioned/checksummed formats: complies; `HYBPRF01` carries a version and an XXH3-64 checksum, bound by
  the manifest by length and checksum; older readers ignore it, newer readers do without it.
- INV-08 deterministic ordering: complies; NFR-22.
- INV-09 complexity earned by measurement: complies; stored or computed was decided on ADR 0007 §5's measurements
  (ruling P2), and P3's costs are measured on the real code.
- INV-10: complies; each claim is marked shown or argued.
- INV-11: N/A.

## 7. Register updates (fill when consolidating — step 4)

- Capability catalog row (CAP-27): added.
- FR/NFR index rows added: FR-46 to FR-50, NFR-22 to NFR-24, with their rows in the specification's
  proposed-requirements appendix.
- Conflict rows added: CFT-37 to CFT-41.
- Contracts rows added: none (the tool schemas sit under CON-02's family, as `scan`'s do).

## 7b. Departures, for reviewers

Where this record departs from the specification's H4
([implementation specification](../plans/2026-11-22-text-search-implementation-spec.md#h4-a-profile-per-file)) or
from ADR 0007, and which ruling says so:

| # | Departure | From | Ruling |
| --- | --- | --- | --- |
| 1 | `dates` gains `months` and `months_more`. | H4's `profile-v1` (count, earliest, latest) | P6 |
| 2 | `title` is `null` for `structured`, `table`, `log` and `source` when there is no heading; for a file the Markdown chunker reads, the first non-empty line is taken after front matter. | H4 ("first heading; else first non-empty line") | P7, P11 |
| 3 | `terms`' N and df are the request's visible scope (roots ∩ labels), not "the index's own counts"; a `path_prefix` narrows the files summed, not the statistics. | H4 | P4 |
| 4 | `terms`' tf is the term's count over the file's chunks, as the lexical section counts it (lines two chunks share count twice; front matter, never chunked, not at all). | ADR 0007 §4 ("the count in the file") | P4, P11 (a reader without the source bytes has the chunks) |
| 5 | `terms` and `same_as` are computed on request; the stored section holds only the fields of the file alone. | H4 option (b), "one record per file" | P2 |
| 6 | `content_hash` comes from the source section, not the state section, and is `null` for a file without a source record. | H4 | P2, P11 |
| 7 | HTML is `source` (rule K4); H4 names no kind for a web page. | H4 | P13 |
| 8 | `scripts` uses a table of 69 Unicode block ranges for 33 scripts, not the Script property. | H4 ("by Unicode script block") | P13 |
| 9 | `folder_profile`'s "by top-level folder" is read as (`root_id`, first path component). | H4 | P13 |
| 10 | The Python reference agrees byte for byte on the stored fields (every field but `terms`, `modified_ms`, `content_hash` and `same_as`). `terms` can differ where a file in the scope has a chunk with no token: the reference's `FolderIndex._chunk` drops such a chunk and the engine keeps it, so N differs and two tied terms can order differently (2 of the 37 P10 files; older than this task, filed in `docs/journey/03-next.md`); and, in principle, where two f64 scores tie exactly. | H4 ("byte for byte") | P13; S6-T28 rework 2, ruling T8 (this row named only the f64 tie) |
| 11 | `list_files --with-profile`, `mtime_ms` as a number in `list_files`, and the `file` object on `evidence` and `search_knowledge` are not built here. | H4's interfaces | P1 |
| 12 | The section is bound by a manifest meta key, not a flag bit (§5). | ADR 0007 §6 | P2 (an older reader must open it) |
| 13 | A file of a root whose bytes are not kept has a stored record (it had none to a reader); its text fields hold only chunk text. | ADR 0007 §6, second table | P11 |

## 7c. Readings for reviewers

What the rules give that a reader may not expect. Each is the rule as written; none is tuned to a question (S6-T28
rework 2, ruling T9).

- **Dated diaries are `log`.** K7 counts a line that starts with a date (`2026-01-01:`, `2026-01-05  …`) as a log
  line, as it counts a line that starts with a time or a level. So a diary kept one dated line per day is `log`:
  in the judged folder `toolshare/logs/desk-*.txt`, `school/reading-log.txt` and
  `home/garden/garden-diary-2025.txt`. The verifier's question "which files are logs?" wanted a time or a level and
  missed these; for "which files are dated day by day" they are the right answer. The rule stays.
- **A table's shape comes from its head, its rows from the whole file.** `delimiter`, `columns` and `header` are
  read from the first 65,536 bytes; `rows` counts the whole file (ruling T4).
- **An extension can make a file `table` with no shape.** A `.csv` whose head yields no record (8 MB of `"`, say)
  is `table` by K8 with `table` null.
- **Script shares are rounded half up and never sum above 100** (ruling T7): at 101, the last listed share that
  was rounded up loses one.
- **A cut can leave an empty title or heading** (rework 3, ruling V4). The cut never parts a letter from its marks
  (ruling T7), so a first line, heading or header field that is one letter followed by 120 or more combining marks,
  or only marks, becomes `""`: neither the line nor `null`. The reference gives the same.
- **What the section's reader guards, and what it cannot** (rework 3, rulings V1 to V3). The reader refuses a
  section with a record out of range, an unknown header flag bit, a record path longer than 4,161 bytes, more
  records than its length can hold, or no record for an indexed file whose bytes the source section holds; it
  allocates at most about 234 times the section's length, and nothing for a section it refuses. A record that is
  in range but wrong cannot be told from a right one: the checksum the manifest binds is its only guard. The
  section is judged whole, once, for every file it holds, so a damaged record of a file a caller cannot see shows
  that caller the warning `profile_section_unusable`, where an index without that file would not. That is a
  statement about a damaged index, not about a file; `docs/authorization.md` lists it beside the timing channel.

## 8. Conflict check (step 5 — required)

Checked against the register on `main` at `1046936`.

- **CFT-37, CAP-27 ↔ [authorization](../authorization.md) / FR-19 (scope is not authorization; visible-scope
  statistics).** `terms` scored against the whole index's counts would carry hidden files' words into a visible
  file's payload through df (ADR 0007 §7: 13 of 263 judged files change when `paati/` is hidden). Resolved by ruling
  P4: N and df are the visible scope's, as search's; a hidden label domain is indistinguishable from an absent one in
  every payload; tested on every interface with a scope or a principal.
- **CFT-38, CAP-27 ↔ FR-25 / CAP-19 (`retain_source: false`).** A root whose bytes are not kept gives a reader no
  source record; a stored record could keep text the index does not. Resolved by ruling P11: the record's text
  fields (`title`, `headings`) hold only lines the index already keeps as chunk text, which a reader gets through
  search and evidence (the S6-T28 Report gives the file and line); `content_hash` is `null` for such a file, as a
  reader has no hash for it today.
- **CFT-39, CAP-27 ↔ NFR-03 / INV-08 and recorded index digests.** The walk's recorded time changes the state
  section and the `MANIFEST` of any walk-built index once, and a touch without a change of bytes changes them on the
  next update. Resolved by ruling P12: the times are the files', not the clock's, so two builds of an untouched folder
  stay identical; the time is never a change detector; the digests that change are listed in the Report.
- **CFT-40, CAP-27 ↔ CAP-23 / NFR-17 (retention).** `main`'s `searchd` does not know `profile-N.hybprf`, so when it
  updates and prunes an index that has the section, superseded profile files stay on disk until a newer engine
  publishes. Accepted with rationale: the leftovers are bounded by the generations `main` wrote, are never bound by a
  manifest, and the newer engine's prune removes every superseded `profile-N.hybprf`.
- **CFT-41, CAP-27 ↔ CAP-13 / NFR-09 (one request at a time).** On an index without the section, `folder_profile`
  reads and profiles every file in scope (67–395 ms over 10,000 files in ADR 0007 §5.3), holding the MCP server.
  Accepted with rationale: every index the engine writes after this change has the section, and the old-index path
  is the one-time cost ruling P2 names.

Considered, not conflicts:
- CAP-24: the walk's text rule decides which files exist to be profiled; unchanged.
- CAP-25 / NFR-20: `scan` is untouched; the record's text fields add nothing `scan` can reach.
- CAP-21: vectors are untouched; the profile section is carried like the other sections.

## 8b. Dependencies

- Depends on: CAP-19 (source section, scopes, the operations' envelope), CAP-24 (the walk), CAP-13 (the MCP
  adapter), and the judged folder of S6-T22 (the kind labels and the second question set).
- Is any acceptance criterion dependent on an unbuilt capability? No.

## 9. Acceptance gate (step 6 — decidable before building)

- **Kind (ruling 10, P10):** at least 95 % agreement on the judged folder against the labels committed in
  `5c3b422`; and at least 30 invented files the extension does not decide, with expected kinds committed before the
  rules run on them, every miss listed. Both are weak evidence: the labels are the builder's reading.
- **Fixtures:** the 20 invented files of ADR 0007 §4.1, P7 and P8 applied, field by field, in Zig, Python and Dart.
- **The second question set (P9):** the 19 questions, made by the generator and frozen with digests before the
  first scored run; at least 17 of 19 answered exactly from profiles alone; the no-answer question answered with
  nothing; every miss listed with its cause. Weak evidence by itself.
- **Unchanged answers (NFR-23):** byte-identical on the three 10k corpora, the judged set, the usage scenarios and
  the reference comparison; the 181 untouched.
- **Scope (CFT-37):** the hidden-versus-absent test on every interface with a scope or a principal.
- **Old readers and old indexes (FR-49):** `main`'s `searchd` opens, searches and updates an index with the
  section; the head opens an index without it.
- **Cost (NFR-24):** sizes measured in Part 2; times measured by the two timing runs of 3 Dec 2026 (set B meets the 15 % bar in both).

## 10. Evidence plan (step 8)

- **Tests:** the decision list and every field rule (Zig and Python); the fixtures; the P10 files; two builds
  identical; carried, recomputed and removed through `apply`; an index without the section; the scope test on every
  interface; the C ABI; Dart.
- Evidence under `docs/evidence/s6-t28/part2/`.
- `PROJECT-STATE.md`: contracts 2.11.0, Dart 0.13.0, `profile` and `folder_profile`.
- How status advances: Implemented on `task/S6-T28`, verified by the S6-T28 verifier; Validated is not claimed.

## 11. Open decisions

- **The later task (2b, ruling P1):** `list_files --with-profile`, `mtime_ms` as a number there, the `file` object on
  `evidence` and `search_knowledge`.
- **For the maintainer:** the build's added time, if any 10k corpus is over 15 % (NFR-24).
- Language beyond script, entities, model-written summaries, near copies, values read out of tables: left out, as
  H4 says.

## 12. Maintainer approval (step 6b — required before build)

- Approver: accepted by the orchestrator in the rulings after Part 1 (P1 to P14), recorded for the maintainer's
  review; the maintainer may overrule.
- Date: 2026-11-30.
- Commit: `3a6c61a` (the rulings, on `task/S6-T28`).
- Status: Accepted (orchestrator); not Validated.
