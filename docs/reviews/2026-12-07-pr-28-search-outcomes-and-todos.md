# Review of pull request #28: the search outcome and four local-context follow-ups (7 Dec 2026)

**What was reviewed.** Commits `64e5e841` and `48a3edd6` (branch `review/search-outcomes-and-todos`, head
`48a3edd6`) on `main` at `34de1c4c`: a new document,
[2026-12-07-search-outcomes-and-todos.md](2026-12-07-search-outcomes-and-todos.md) (126 lines: an
end-to-end outcome and four items LC-01 to LC-04 with exit checks), and 13 lines in `IMPROVEMENT-BOARD.md`
(a section with a table of the same four items, "proposed, unclaimed"). Documents only. `main` has since
moved to `c2e34f40` (S6-T33 merged; [S6-T34](../tasks/S6-T34.md) filed); this review reads both. Every
statement of the pull request about the repository was checked against the file and line named below.
Written by an independent reviewer agent (Opus 5.5) at the orchestrator's request; the author is another
agent; nothing here was changed in the pull request.

## Result: merge with follow-ups

Three before the merge (text only; they can be made in the merge itself), the rest after it:

1. **Before.** The sentence "[S6-T33] separately owns resident-memory growth across writes" (document,
   line 30) is false on `main` since `c2e34f40`: S6-T33 is merged, and the peak of one write and what a
   library host keeps are [S6-T34](../tasks/S6-T34.md)'s. Replace it (wording in Q5).
2. **Before.** The board section either goes, or is rewritten as pointers: each row names the S7 task
   or maintainer question that owns it (S7-T5 and S7-B1; D9, D10, S6-T34 and S7-T4; D7; D6, D7 and
   CAP-21) and says it is not open for a separate claim. As written, "proposed, unclaimed" invites a
   second builder onto work the S7 orchestrator has already planned, the rows skip the board's item
   template, and they sit above the board's own rules, outside its lettered sections (Q4).
3. **Before.** The "1.1–1.3 direct searches" figure links to the measured baseline, which does not state
   it; it is the S7-T3 reviewer's arithmetic ([S7-T3](../tasks/S7-T3.md), Verdict, "Index or no
   index"), repeated in the plan. Link that.
4. **After.** Fold what is new in LC-01 to LC-04 into the plan and the task files, as "For the
   orchestrator" says, and keep the board from becoming a second queue beside
   [03-next](../journey/03-next.md) and the plan.

The document is careful and mostly right. Its numbers are true and its four items match the plan's
direction. Most of what it asks for is already planned or already put to the maintainer. What it adds that
the plan lacks is small but real: metadata-only changes count as changes for D9; a rewrite arm with its own
candidate budget; identifiers, dates, units and negation protected from rewriting; and the coverage and
freshness wording of LC-01. Its main gap is the phone (Q2).

## What was run

| Command (from the worktree root) | Outcome |
| --- | --- |
| `git diff origin/main...HEAD --stat` | 2 files, +139: the document (126) and the board (13) |
| `python3 -I scripts/check_no_home_paths.py` | exit 0, no output |
| `python3 -I scripts/check_requirements.py` | OK, exit 0 |
| `python3 -I scripts/check_layers.py` | OK (49 files, 706 tests, API 116 names in 26 namespaces) |
| `SEARCH_SIMPLI_NO_ZIG=1 python3 -m unittest tests.test_privacy -v` | 2 tests, OK |
| `git grep -nP ' +$' -- '*.md' '*.py'` | no match |
| A link check in scratch (relative targets exist; GitHub heading slugs) | the 8 relative targets of the document, the board's link to it and its 4 anchors resolve |
| `curl` of the two external links | both 200; the SQLite page has the anchor `the_automerge_configuration_option`; the turbopuffer page is about multi-query and rank fusion |
| `git merge-tree --write-tree origin/main HEAD` | tree `6cb4579c`, exit 0: no conflict |
| GitHub, without signing in: runs of the branch, then the run's jobs | run 47835173638 (`checks`, `pull_request`, head `48a3edd6`): **success**; jobs `checks`, `native-linux`, `native-linux-release`, `unicode-13-goldens` all success |

No checker reads the board or the review folder (the workflows and `scripts/` were searched); only the
home-path check and `tests/test_privacy.py` read every tracked file.

## Answers

### Q1. Every claim about this repository, checked

The table is below ("The claims"). In short, 35 statements:

- 23 true;
- 2 out of date (S6-T33's role; the `34de1c4c` pin), and one more partly (the memory half of #29, now
  S6-T34's);
- 1 true but linked to the wrong source (1.1–1.3);
- 2 misleading (D1 to D10 called "decisions": they are open questions);
- 5 asked for as gates or work that already exist in whole or in part (direct/indexed parity, citation
  read-back, retention in the library, the reader on a retired generation, convergence with a fresh
  build);
- 1 leaning away from the plan's recommendation ("keep caching in shadow").

None is false at `34de1c4c`. Every link resolves. (This review's own links to S6-T34 resolve on `main`
at `c2e34f40` and after the merge, not on the pull request's base.)

### Q2. Is the outcome statement right and useful?

**It says the objective, adds to it soundly in two places, and leaves out the phone.** "Verifiable source
passages, with exact locations and an honest account of what was searched", local, no model in the
default path, text first: that is the 16 Nov objective and the 22 Nov priority, and almost word for word
the objective of the 6 Dec proposal ([local-context-retrieval-review](../proposals/local-context-retrieval-review.md),
line 4) that the plan adopted. Two additions are sound and worth keeping:

- *The same evidence semantics through the command line and an agent surface.* This is "keep the core
  separated from interfacing" stated as an outcome, and it is measured as missing today: on the 44
  tuning cases the command line answers 17 of 38 as asked and the tools 23
  ([PROJECT-STATE](../../PROJECT-STATE.md), line 3; [local-context-score](../local-context-score.md),
  "The baseline").
- *Published freshness against on-disk freshness*: an indexed answer is as fresh as its generation, not
  as the disk. True, and nowhere said this plainly.

What it leaves out, which the measured work shows matters most:

- **The consumer app and synced folders.** The 22 Nov priority is "the files on the device and in synced
  folders", "for the engine and for the app that ships on it"
  ([objective plan](../plans/2026-11-16-objective-plan.md), lines 12 to 17). The outcome speaks only of
  a caller with "an authorized file or folder" and of the command line and agents. The app does not
  search directly: it feeds text into a persistent index with one `apply_changes` call per slice of a
  shared folder of tens of thousands of files ([S6-T34](../tasks/S6-T34.md), "Why").
- **The memory one write needs.** On that slice shape the twelfth slice of 2,000 small files peaks at
  904.7 MiB, about ten times the generation's files, growing 65 to 76 MiB a slice (S6-T34, "Why",
  measured by S6-T33's validator). A phone ends an app that passes its limit. LC-02 is about *disk*
  ("Spend less disk on routine updates") and names peak RSS only as an FTS5 comparison column. On a
  phone, the memory of a write is the cost that decides first.
- **Coverage for an index the host feeds.** LC-01's coverage wording assumes the engine walked the
  folder. In an `apply_changes`-fed index the engine knows only what the host handed in. A synced file
  not yet downloaded, a file the host could not read, a kind it skipped: only the host can report
  these. The app also sends no modification times, so `mtime` is unknown for all of it (plan, E3).
- **Languages.** The 181 and the 58 both carry Tamil; the outcome does not mention a second script.

**Gates that are not measurable as written, already met, or in tension with what exists:**

- *Already met:* "parity of direct vs fresh indexed evidence" for text: `searchd search` is byte for byte
  `index` then `query`/`evidence` ([direct-search](../direct-search.md), lines 27 to 37; CAP-20,
  approved). "Citation read-back on the 58": 0 invalid of 1,404 at the baseline
  ([local-context-score](../local-context-score.md), line 651). Keep both as regression checks; they are
  not new gates.
- *Not measurable as written:* LC-02's "a write/memory target for any delta prototype" (no number, and
  no say on who sets it beyond "with the maintainer"); LC-03's exit check (it lists what to report, but
  gives no threshold for "value"); so LC-04's "only after LC-03 shows value" cannot be decided either.
  The review of #27 asked for the threshold to be set in the capability's gate, before the run
  ([review of #27](2026-12-06-pr-27-lexical-first-expansion.md), Q3).
- *In tension with an approved capability:* LC-01 says "direct search must report files that change
  during the read". CAP-20 promises a direct answer byte-identical to the indexed one. A
  changed-during-read disposition must go on the coverage channel (today's standard-error line, or a new
  field through S7-T5), never into the answer bytes. Otherwise the parity LC-01 also asks for breaks.
- *Frozen controls:* none is touched. LC-01 keeps the 181 unchanged; LC-03 keeps new tuning examples
  apart from the frozen controls. One omission: a rewrite gain judged on the held-out 14 needs D8(b)
  first (cases blind to everyone), or the gain is judged on cases whose outcomes were seen.
- *Pending decisions stated as settled:* the outcome's "prototype a separate Rust producer on desktop
  and let hosts supply equivalent units on mobile" and "Images/OCR follow" are D3, D1 and D2, all still
  the maintainer's. "No embedded model … on the default path" is weaker than the proposal's "No model,
  no service". The repository's own split is that the Zig engine holds no model on any path, and vectors
  come from the host (CAP-21) or from the query-embedding gateway outside the engine (plan, C3).

### Q3. The four items

**LC-01 (evidence and mode contract) — already covered by S7-T5 and S7-B1: fold in, with these
changes.** Its distinctions are right and hold together: navigation against evidence, no evidence
against not fully searched, published against on-disk freshness. They are the proposal's A1 to A3,
which S7-T5 drafts (plan, S7 table), with E3's `not_filterable` and E5's single vocabulary already
settled. New and worth a line in S7-T5's task file:

- whether navigation hits consume the evidence budget;
- a byte budget as a *request* field with an "omitted for budget" signal (today the engine has no byte
  budget, `top_k` only: [measured baseline](../measured-baseline.md), section 8; so this is a contract
  change and S7-T5's to propose);
- unknown `mtime` is neither a date nor a match (already E3);
- a changed-during-read disposition on the coverage channel only (CAP-20 parity, above);
- coverage reported by the host for an `apply_changes`-fed index (Q2).

The PDF and DOCX locator requirements do **not** belong in LC-01's exit check. Typed locators are
S7-B1's data contract. Text order and locator read-back on a format gold set are S7-B2's gate, which
waits for D1. Tying them to S7-T5's exit makes the text capability wait for an extractor that needs a
toolchain not yet allowed. Move "PDF page/table; DOCX paragraph/cell" and "do not change legacy line
numbers" (already in the proposal's B1) to S7-B1's draft. Drop "direct/indexed parity" and "citation
read-back" as new gates; they are met and stay as regression checks.

**LC-02 (update cost) — already covered by D9, D10, S6-T34 and S7-T4: fold in, with two additions.**

- *The no-op rescan* is D9(b), and *retention for the callers that lack it* is D10. Both are put to the
  maintainer (plan, "For the maintainer"); LC-02 calls them "existing decisions", which they are not.
- *The library* already takes `keep_generations`, and *a reader on a retired generation* is already
  documented ([generation-lifecycle](../generation-lifecycle.md), "A reader holding an older
  generation"). These parts are done for the existing paths.
- *Edits converging to a fresh build* is partly tested already (`zig/src/tests/apply_test.zig`, "S4-T11
  ruling 2: the carried merge writes a fresh build's lexical section at every step").
- *Delta index only after a target* is the plan's deferral (S7 table, "Deferred").

**S6-T34's acceptance figures are such targets for memory, not for disk.** Ruling 4 sets them: the
twelfth 2,000-file slice under 300 MiB at its peak, under 10 MiB more per slice, generation files
byte-identical to `main`'s, write time within 10 % on the baseline's update cells; ruling 6: the host
within 40 MiB of its size before the first slice. They are an orchestrator's ruling, reversible by the
maintainer, for the *current* format. Ruling 3(d) leaves a format change to the plan, and ruling 8
excludes D9 and D10. So:

- *S6-T34 lacks* a bytes-written target (one changed file on 100,000 still writes 166.9 MB) and the
  metadata-only-change rule.
- *LC-02 lacks* the memory peak of a write, the slice shape the phone uses, and what a library host
  keeps. Its exit check would accept a delta design that writes few bytes and still peaks at 900 MiB.

The two additions worth keeping:

1. **D9's capability treats a change in searchable metadata or coverage as a change.** This matters once
   the `mtime` filter exists.
2. **S7-T4 measures FTS5 on the slice shape too**: bytes written, peak memory and write-to-searchable
   time per 2,000-file slice, beside S6-T34's figures. That is the comparison that says whether a delta
   design is worth anything on a phone.

"Read p95 during bursts and merges" needs concurrent requests, which the harness does not run (measured
baseline, section 9). Leave it out of S7-T4's first cut.

**LC-03 (rewrite recall when lexical results fill top-k) — the maintainer's decision (D7): put to him
with this recommendation.** It does keep the existing controls frozen. Its four arms improve on the
measurement the review of #27 named. The arm with a separate candidate budget answers that review's
finding directly: the strict pass fills all ten slots on 154 of 181 typed questions, so alternates
are never consulted. Protecting identifiers, dates, units and negation is a good addition. The
recommendation: D7 stays "not now" until S7-T5's capability is approved, since #27 drops the title
channel S7-T5 is to decide. If he wants it, LC-03's arms are the gate's measurement, with four
changes:

- the "no rewrites" arm must return what `evidence` returns, title channel and word forms included.
  Otherwise the comparison measures #27's floor loss (file@1 73 against 97 typed), not rewriting;
- thresholds are set in the gate before any run;
- alternates come from a source fixed before scoring (#27 review, Q3(c));
- any held-out gain is judged on D8(b)'s blind cases.

**LC-04 (optional vectors against caching) — the maintainer's decision (D6, D7, CAP-21): put to him with
this recommendation.** Three separations match the plan:

- the rewrite table against document vectors: plan, C3 ("query-to-query similarity needs no document
  vectors"; CAP-21 is a different question);
- neither being an answer cache: the plan's standing rules for any cache;
- "measure embedding cost before proposing reuse": C1, where that cost is the missing number.

Two parts go further than the measured work supports. "Keep caching in shadow" presumes D6's second
option; the plan recommends parking. The measured baseline of 7 Dec says a running server answers in
microseconds, so a cache has no time to win on the text path (plan, "What the measured baseline
says"). And "future managed adapters" (cloud search with egress) are outside a light, local engine,
and outside the proposal itself ("No audio/video, cloud embeddings, or server infrastructure", B2).
The recommendation: behind LC-03 and CAP-21; caching parked (D6(a)); managed adapters dropped. The one
part to do now is offline and cheap: measure a local query embedding's cost (C1's missing number),
which the plan already allows.

### Q4. Does it follow the repository's own rules?

- **The board's item format: no.** The template (`IMPROVEMENT-BOARD.md`, "Item template") asks for
  `### <ID> — <title>` with Why, What, Exit check, HIO tie, Owner-type, Status, Owner and Links. The
  four items are rows of a table with three columns and no Status, Owner or Links field. The section
  sits between DS-00 and "How to use this board", outside the lettered sections A to G. There is no
  line in the board's change log.
- **Who may add, and "unclaimed".** Anyone may add a shaped item (rule 5), and "proposed" fits the
  legend ("shaped, has a why and an exit check, not started"). But "unclaimed" means open to a claim
  under rule 2. Each item is already the content of a planned S7 task or an open maintainer question, so
  a claim would run a second line of work beside the orchestrator's. ROLES says nobody edits the board
  for another orchestrator; these rows do not edit another's items, so no rule is broken, but they
  overlap them.
- **The review folder's conventions.** The name is right (date first). The header lacks what the other
  reviews give: who wrote it and on what (here only the `34de1c4c` pin), and a result line. The closest
  precedent, [the review of 11 Nov](2026-11-11-search-improvement-todos.md), says its items "do not
  allocate S-series, CAP or requirement identifiers" and points to a claim issue. This document
  allocates board identifiers (LC-01 to LC-04) without one.
- **Measured numbers with their source:** yes, but for the 1.1–1.3 link (follow-up 3). **Home paths:**
  none (checker exit 0). **Invented names only:** no names of people, folders or files at all; the two
  products named (SQLite FTS5, turbopuffer) are public references. **Trailing whitespace:** none.
- **Commits.** Both are authored by the maintainer's account with a one-line message and no
  `Co-Authored-By` line, the same as #27 (its review, Q12). Fix at integration if the rule for agent
  commits is to hold.
- **CI.** `checks` ran on the head (run 47835173638) and passed in all four jobs.

### Q5. Will it merge cleanly onto `c2e34f40`, and what becomes untrue there?

It merges cleanly: `git merge-tree` writes a tree with no conflict, and `34de1c4c..c2e34f40` touches
neither the board, the review folder nor the plan. Two statements are out of date the moment it lands:

- line 30, "S6-T33 separately owns resident-memory growth across writes". Suggested text: "S6-T33
  (merged 7 Dec) made a write's memory go back when the write ends; the peak of one write, about ten
  times the generation's files on the slice shape, and the build scratch a library host keeps are
  [S6-T34](../tasks/S6-T34.md)'s."
- line 4, "supplements the S7 work order at `34de1c4c`": true of when it was written; it should say the
  pin or be updated to the merge base. Nothing else it says was changed by S6-T33 or S6-T34. The
  measured baseline's own note of 7 Dec on its `applyserve` memory rows concerns figures the document
  does not use.

### Q6. What should change in the plan

See "For the orchestrator".

## The claims

"True" means checked at both `34de1c4c` and `c2e34f40` unless the column says otherwise. Paths are from
the repository root; "plan" is `docs/plans/2026-12-06-local-context-retrieval-plan.md`; "baseline" is
`docs/measured-baseline.md`; "#27 review" is `docs/reviews/2026-12-06-pr-27-lexical-first-expansion.md`.

| # | Where | Claim | Verdict | Shown by |
| --- | --- | --- | --- | --- |
| 1 | doc :3-4 | supplements the S7 work order at `34de1c4c` | out of date (pin; main is `c2e34f40`) | `git log origin/main` |
| 2 | doc :5 | it does not claim a task, approve a capability, change the queue or supersede the S7 gates | true of the document; the board rows overlap planned tasks (Q4) | — |
| 3 | doc :6 | numbers are from repository reports, not new runs | true | each number below |
| 4 | doc :26-27 | build cost about 1.1–1.3 direct searches across the generated workloads | true; **wrong source**: not stated in the baseline; S7-T3 Verdict (`docs/tasks/S7-T3.md`:875) and plan :273-275 | baseline :497-498, :515 hold the cells |
| 5 | doc :27-28 | 166.9 MB rewritten for one small edit at 100,000 small files | true (166,922,971 B) | baseline :205, :482 |
| 6 | doc :28-29 | 17.8 MB growing to 196 MB after ten writes without retention on a 10,000-file path | true (`searchd apply`) | baseline :471, :484 |
| 7 | doc :29-30 | timings from a loaded Mac, not product thresholds | true | baseline :1-20 (203 cells loaded; "sets no target") |
| 8 | doc :30-31 | S6-T33 separately owns resident-memory growth across writes | **out of date**: true at `34de1c4c` (S6-T33 "not started"); at `c2e34f40` merged, remainder carried to S6-T34 | `docs/tasks/S6-T33.md` header and "## Merge" on main; `docs/tasks/S6-T34.md` |
| 9 | doc :32 | the #27 review is independent | true | #27 review :11-12 |
| 10 | doc :33 | strict pass filled all ten slots on 154/181 typed questions | true | #27 review :29, :168 |
| 11 | doc :33-34 | including 10/10 typed synonym cases | true | #27 review :30, :169 |
| 12 | doc :34-35 | with no alternatives `expand` got 73 vs 97 file@1 (typed) against `evidence` | true (query forms 96 vs 130) | #27 review :164, :324 |
| 13 | doc :35-36 | neither number shows a vector model improves retrieval | true (nothing vector-based was measured) | #27 review :318-329 |
| 14 | doc :36-37 | the reviewer rebuilt all three natives byte-identically on that head | true | #27 review :100-108 |
| 15 | doc :37 | its source stamp and three API assertions still failed | true | #27 review :53-58 |
| 16 | doc :37-38 | do not merge as-is; recheck the head and follow the capability process if revived | true | #27 review :14, :348-361; plan :224-235 |
| 17 | doc :50 | duplicate handling: coordinate with S6-T27 | true (built, unmerged, D4) | plan :79-82, :210-213 |
| 18 | doc :62-63 | exit: direct vs fresh indexed parity | **already met** for text (byte for byte, CAP-20) | `docs/direct-search.md` :27-37 |
| 19 | doc :63-64 | exit: citation read-back on the 58-case suite | **already measured**: 0 invalid of 1,404 | `docs/local-context-score.md` :651 |
| 20 | doc :64 | the 58-case suite | true (44 tuning, 14 held out) | plan :107-111 |
| 21 | doc :64-65 | the 181-question control, legacy results unchanged | true (E1) | plan :46 |
| 22 | doc :66 | the work order's byte budgets and held-out reporting rules | true (E2; restated threshold) | plan :47, :60-77 |
| 23 | doc :68 | do not change legacy line numbers to represent pages | true: the proposal's B1, adopted | proposal :71; plan :36 |
| 24 | doc :72 | "D9/D10 … through the existing decisions" | **misleading**: D9 and D10 are open questions to the maintainer | plan :247-265 |
| 25 | doc :75 | extend retention across CLI, writable RPC/MCP and the library | **partly exists**: library and `searchd index` take `keep_generations`; CAP-23 (proposed) covers `searchd index`/`apply`; the gap is `apply_changes` of `serve`/`mcp` (D10) | baseline :484; `docs/generation-lifecycle.md` :60; `docs/requirements/README.md` :111, :176 |
| 26 | doc :76 | state what happens to a reader on a retained or retired generation | **already documented** for existing paths | `docs/generation-lifecycle.md` :77-83 |
| 27 | doc :80 | repeated add/edit/delete/rename converges to a fresh build | partly tested already (lexical section) | `zig/src/tests/apply_test.zig` :1088 |
| 28 | doc :82 | compare against SQLite FTS5 in S7-T4 | true as planned; no task file yet on main | plan :124; `git ls-tree origin/main docs/tasks/` |
| 29 | doc :85-89 | define the write/memory target with the maintainer before a delta experiment | consistent with the plan; **memory part out of date**: S6-T34 ruling 4 now states memory figures for the current design | plan :137-138, :289, :303; S6-T34 rulings 4, 6, 8 |
| 30 | doc :114 | document vectors are CAP-21 | true; CAP-21 proposed, not approved | `docs/requirements/cap-21-host-supplied-vectors.md` :3-5 |
| 31 | doc :113-115 | a query-to-query rewrite table is not document vectors; neither is an answer cache | true; the plan's own split | plan :186, :174-178 |
| 32 | doc :123 | keep semantic evidence caching in shadow | leans off the plan: D6 is open, its recommendation is to park; the measured baseline says no time to save | plan :216-223, :276-283 |
| 33 | doc :125-126 | do not change default ranking or approve CAP-21 here | true | — |
| 34 | board :41-43 | proposed, unclaimed items that cross-reference S7 work and "maintainer decisions" | S7 references true; "decisions" **misleading** (D1 to D10 undecided); "unclaimed" conflicts with planned owners (Q4) | plan :198-265 |
| 35 | board rows | LC-01 exit "existing relevance controls unchanged"; LC-02 "no-op preserves published bytes" | true as aims; the no-op one is D9(b) | plan :247-256 |

Links: the document's eight relative targets (the plan, the measured baseline, S6-T33, the #27 review,
the local-context score, the text-search score, CAP-21, the semantic-evidence-cache proposal), the
board's link to the document and its four anchors all resolve; the two external links answer 200, and the
SQLite anchor exists. Pull request #27: still open, unmerged, head `dad88b70`, untouched by this one.

## The four items

| Item | Recommendation |
| --- | --- |
| LC-01 evidence and mode contract | **Already covered by S7-T5 and S7-B1: fold in.** Into S7-T5's task file: navigation outside the evidence budget, a byte budget as a request field with an "omitted for budget" signal, changed-during-read on the coverage channel only (CAP-20 parity), host-reported coverage for an `apply_changes`-fed index. PDF/DOCX locators to S7-B1; gold-set read-back to S7-B2's gate. Parity and citation read-back stay as regression checks, not new gates. |
| LC-02 update cost | **Already covered by D9, D10, S6-T34 and S7-T4: fold in.** Add to D9's capability that a change in searchable metadata or coverage is a change. Add to S7-T4 the slice shape (bytes written, peak memory and write-to-searchable per 2,000-file slice, beside S6-T34). Leave concurrent "bursts and merges" for later. Ask the maintainer for a bytes-written target only when a format change is proposed. |
| LC-03 rewrite recall | **The maintainer's decision (D7): put to him with this recommendation.** Not now, until S7-T5 is approved. If yes, LC-03's four arms are the gate's measurement, with the "no rewrites" arm equal to `evidence`, thresholds set first, alternates from a fixed source, held-out gain on D8(b)'s blind cases. |
| LC-04 optional vectors and caching | **The maintainer's decision (D6, D7, CAP-21): put to him with this recommendation.** Behind LC-03 and CAP-21; caching parked (D6(a)), not "in shadow"; managed adapters dropped. Now: only the offline measurement of a local query embedding's cost. |

## For the orchestrator

**Act on:**

1. **Put the phone in the plan's outcome.** Add to the plan's "What the measured baseline says, 7 Dec",
   after "Memory follows the index": *"Since S6-T33 the memory of a write goes back when it ends, but its
   peak does not: on the consumer app's shape (one library call per 2,000-file slice) the twelfth slice
   peaks at 904.7 MiB ([S6-T34](../tasks/S6-T34.md)). On a phone this, not bytes written, is the first
   cost to meet; S6-T34's acceptance figures are the first memory target for a write, and any
   delta-section proposal is judged against the bytes written and peak memory measured after S6-T34,
   not before."*
2. **Get a phone figure before S6-T34's acceptance is judged.** Ruling 4's 300 MiB is not derived from a
   measured phone limit: the plan says "phone not yet measured" and S6-T34 says only that the limit is
   "well under" the straight line. Ask the app side for one measured peak on the iPhone during a slice
   scan, and say in S6-T34 whether 300 MiB stands against it.
3. **Add host-fed coverage to S7-T5's scope.** One line in the S7 table's S7-T5 row: *"Coverage of an
   index fed through `apply_changes` comes from the host (files not downloaded from a synced folder,
   unreadable, skipped by kind), carried by the engine in the same vocabulary; the engine does not
   claim coverage of files it was never handed."* E3 already says the app sends no times; this is the
   same fact for coverage.
4. **Fold LC-01's new points into S7-T5's task file** when it is written (the list under Q3), and LC-01's
   format points into S7-B1's.
5. **Fold LC-02's two additions:** the metadata-change rule into D9's wording for the maintainer, the
   slice-shape cells into S7-T4's task file.
6. **Add LC-03's four arms and LC-04's split to D7 and D6** as the shape of the measurement if he says
   yes. No new question to him; the existing ones gain a concrete gate.
7. **Re-put D9 and D10 to the maintainer** with S6-T34's exclusion noted. S6-T34 explicitly does not
   touch them; a rescan on every app launch still writes the whole index (166.9 MB at 100,000 files)
   until D9 is answered. No order change: S6-T34, then S7-T4, then S7-T5, as 03-next says.
8. **The board:** merge the document as a record; replace the board rows with pointers (follow-up 2) or
   drop them. One queue: the plan and 03-next.

**Do not act on:**

- *Managed search adapters* (LC-04). They are outside a light, local engine and outside the proposal
  itself (B2: no "cloud embeddings, or server infrastructure").
- *A shadow run of the semantic cache* (LC-04's "keep caching in shadow"). The 7 Dec baseline already
  answered C6: a running server answers in microseconds, and nothing has been measured that a cache
  would save.
- *A delta index or bounded Zig delta experiment* (LC-02). Deferred by the plan until a write target is
  missed; S6-T34's cheaper, format-preserving options come first (its ruling 3, (a) to (c)).
- *Float and int8 vector comparisons* (LC-04) before D7 and CAP-21. They build on a prototype whose
  floor is below `evidence` and whose expansion is rarely consulted.
- *Concurrent read p95 during write bursts* in S7-T4's first cut. The harness runs one request at a
  time; it is a harness change, worth doing after the quiet rerun that is already owed.
- *The PDF/DOCX gold-set gate as part of the text capability* (LC-01). It would hold S7-T5 behind D1.

## Not checked

- Whether an update today treats an `mtime`-only change as a change (relevant to LC-02's metadata rule):
  not read in the code.
- Whether any test asserts evidence-level convergence after rename and delete against a fresh build;
  only the lexical-section test was found.
- The external pages beyond their status, the SQLite anchor and a word count on the turbopuffer page.
- The pull request's own verification claims, beyond rerunning the link and whitespace checks.
- No engine build, suite run, timing or phone measurement: none was needed for a documents-only change.
- The step logs of the CI run (job conclusions only, read without signing in).
