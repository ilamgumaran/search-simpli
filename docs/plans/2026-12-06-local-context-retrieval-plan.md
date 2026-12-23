# Local context retrieval: review of the proposal and the work order (6 Dec 2026)

**Status:** review and plan, written by the build-machine orchestrator (Claude
Fable 5.2) on the maintainer's instruction of 6 Dec 2026: read the proposal he
added through another agent, review and enhance it, then carry it out with
smaller models building and validating and a larger one reviewing. The proposal
is [local-context-retrieval-review](../proposals/local-context-retrieval-review.md),
merged to `main` unchanged with this document; its header says "not approved for
implementation", which was true when it was written. What is adopted, changed
and still open is said here. Facts checked in the repository are marked
*checked*; everything else is a proposal until its task merges.

This plan continues the [objective plan](2026-11-16-objective-plan.md) and its
section H; it does not replace either, nor the
[implementation specification of 22 Nov](2026-11-22-text-search-implementation-spec.md).

## The proposal in five lines

1. Given a question and allowed folders, return the smallest set of verifiable
   passages, with exact locations and a statement of what was and was not
   searched. No model, no service.
2. Draft A: text first. Scope and mode (a single file, a folder, an index when
   one exists), typed filters, navigation kept apart from evidence, coverage
   and freshness reported, large files not silently cut, decidable gates.
3. Draft B: PDF text layers and word-processor documents, then text
   recognition, through an optional separate extractor; the core stays
   dependency-free.
4. Production code in Zig and Rust only; Rust first as a separate extraction
   helper and as a benchmark harness, never a second scoring core.
5. Benchmark before building; delta sections, another index back end,
   approximate vector search and model re-ranking are deferred until a
   measured target is missed.

## Verdict

**Adopt its direction and its order.** It agrees with the priority of 22 Nov
(text first, simple matching first, other formats after) and with every
invariant as written. It is a proposal about gates and seams more than about
features, which is the right shape. Eleven points need changing before any of
it is built; each is below with the reason. None reverses the proposal.

## What the proposal did not know or got wrong (each checked)

| # | Proposal | In the repository | Change |
| --- | --- | --- | --- |
| E1 | A4 asks for a new labelled suite of "at least 48 cases" as the first gate. | A judged set already exists: 181 frozen questions in 16 kinds over a generated 270-file folder, with negatives, Tamil, stale copies, two-passage and two-file questions, scored end to end and within a byte budget ([text-search-score](../text-search-score.md), S6-T22). It has no held-out split, and no question about scope, filters, coverage or large files. | Keep the 181 as the **no-loss control**, untouched. Build the new suite only for what the 181 cannot ask (below), with its own folder so the control's scores do not move. |
| E2 | "A fixed 1,500-token budget." | The engine has no tokenizer and must not gain one (INV-06); tokens differ by model and by script. The existing score uses 4,096 bytes. | Budgets are in **bytes**: 6,000 (about 1,500 tokens of English) is the gate; 4,096 is reported beside it for continuity. Tamil is reported separately because the same bytes hold fewer words. |
| E3 | A2: "adopt explicit, typed filters for relative path prefix, source kind, and mtime range". | `path_prefix` is already a request field of `search_knowledge`, `find` and `scan`, and `scan` has `name_glob` (*checked*: `contracts/`, [scan](../scan.md)). A profile's `kind` exists (CAP-27) but is not a filter. `mtime_ms` is stored only when the caller of `apply_changes` sends it; the consumer app sends none, so its index has no modification times. | New work is the **kind** and **mtime** filters only. A file with no recorded time is neither inside nor outside a time range: it is counted in the answer as `not_filterable`, never silently kept or dropped. |
| E4 | A1: "an explicit regular file is a one-source scope". | `searchd search` refuses a path that is not a folder (usage error, exit 2; *checked*: [direct-search](../direct-search.md)). | New behaviour, in the capability below. |
| E5 | A3: dispositions per path (searched, excluded, pending, unreadable, oversized, changed during read). | Most exist, under different names per operation: `too_large`, `unreadable`, `budget_exhausted`, `not_read` on a direct search's stderr line; `not_scanned`, `pending_files`, `stopped` in `scan`; `pending` and `truncated` in `index_status`. | One vocabulary, mapped from the existing names, additive; no old field renamed. |
| E6 | A3a: do not sample or drop the tail of a large file. | A file over `max_file_bytes` (10 MiB by default) is not read at all; it is reported `too_large` (*checked*: `zig/src/core/apply.zig`). Nothing is cut silently today; a large file is skipped loudly. | The work is reading such a file in bounded blocks. The gate's sentinel test (first, middle, last) stands. |
| E7 | B1: the extractor is "an optional separately installed native Rust adapter" spoken to over pipes. | A helper process cannot be started on iOS, and the one consumer app already extracts PDF text and recognised text itself and feeds text through `apply_changes`. | The seam is a **data contract first**: ordered text units with typed locators, accepted by `apply_changes` from any producer. The Rust helper is one producer, for the command line and desktop. The host stays a producer on phones. Otherwise the same PDF would be cited two ways. |
| E8 | B2: "local image OCR ... using that same adapter". | The Zig-and-Rust constraint leaves no mature recogniser I know of that reads Tamil; the common ones are C++ (not allowed in production by the constraint). *Not checked beyond my own knowledge; the spike must look.* | Recognition stays with the host's platform recogniser, through the same contract, until a Rust recogniser passes the gold set. Put to the maintainer (D2). |
| E9 | First prototype: `lopdf` for PDF. | *Not checked by a run.* A PDF's text with positions and reading order asks more of a parser than its objects; a Tamil text layer often maps glyphs to characters badly. | The spike's gate names Tamil and two-column files explicitly and expects "needs recognition" or "text not reliable" as truthful outcomes. A parser is chosen by the gold set, not named in advance. |
| E10 | Performance protocol: Linux x86_64 and macOS arm64 separately, 20 or more cold and warm runs per cell, no stable regression over 10 % at p95. | Timing here is taken on one Mac; the only Linux machine is GitHub's shared runner. The project already has a stricter rule: five-run medians against placement controls with T the larger of 0.010 ms and 1 % ([ROLES](../process/ROLES.md)), and same-build runs differ by up to about 5 %. Cold disk needs `purge`, which needs the maintainer. | Keep the existing timing rule as the gate for the text path. The proposal's protocol is used for the **baseline tables** (p50, p95, memory, bytes read and written). Linux is correctness plus coarse figures, marked as from a shared runner. "Cold" means a new process with a warm file cache unless the maintainer runs `purge`. |
| E11 | Comparators: ripgrep, SQLite FTS5, Tantivy. | On the build machine: no Rust toolchain, no ripgrep binary; Python's `sqlite3` has FTS5 (3.51.0; *checked*). The proposal's own table says Tantivy is measured "if native update/write or memory costs fail a target". | FTS5 first (standard library, no install). ripgrep and Tantivy wait for the maintainer's word on installing them (D1); Tantivy is not needed until a write or memory target is missed. |

Smaller points:

- "At least five more fully supported held-out cases" is a threshold on a
  suite that does not exist yet. It is restated when the suite's held-out part
  has a baseline (step 6 of the capability process: no fabricated number).
  **Restated 6 Dec 2026, from the [S7-T2](../tasks/S7-T2.md) baseline:** the
  held-out part is 14 cases (seven of the 21 were exposed while the scorer
  was built and are scored with tuning). Of its 12 cases with an answer to
  find, every one the engine can be asked about today is already answered
  (8 of 8 as asked, 12 of 12 with the scope dropped or widened), so
  "answered" can only rise by making the 4 that cannot be asked askable, and
  "five more" cannot be met. The held-out judgement is therefore stated on
  two published numbers: **answered as asked over all 12, counting a case
  that cannot be asked as not answered (8 of 12 today)**, and **must-not-cite
  failures over the 10 cases that have such a path, each sent the nearest way
  the engine can say it (7 of 10 today)**. The thresholds on them are set in
  S7-T5's gate, which is the maintainer's to approve. Coverage, navigation,
  false support and the time measures are judged on the 44 tuning cases only;
  a held-out coverage number ("files named: all", under the same publishing
  rule) is to be added to the scorer before S7-T5's coverage work is judged.
- The proposal's A2 (several passages, exact copies) and A3 (zero evidence in
  a complete scope against an incomplete one) overlap H5 items 1, 3, 5 and 6
  of the 22 Nov specification. They are one piece of work, not two:
  [S6-T27](../tasks/S6-T27.md) (items 1 and 3) is built and verified, unmerged,
  and waits for the maintainer on its acceptance shortfall (D4).
- "Never let returned text trigger tool calls" is the consumer's duty; the
  engine's part is the skill text, which already says so.

## What the new suite asks (the first gate)

A second generated folder with its own seed, and questions in eleven families
the 181 cannot ask. Every case names the request a competent caller would send,
the spans a complete answer must hold, and the coverage statement a truthful
answer must carry.

| Family | Cases | What it shows |
| --- | ---: | --- |
| One given file | 6 | a statement inside a single named file, its siblings not read |
| Path prefix | 6 | the same fact in two folders; the scope picks one |
| Kind | 5 | "the spreadsheet", "the logs": a filter on what a file is |
| Time range | 5 | changed in a range of modification times, with files that have no time |
| Name against body | 6 | the file name fits, the text does not support the claim: navigation, not evidence |
| Literal and symbol | 5 | a code, an error string, punctuation |
| Several sources in a budget | 6 | two facts in two sections or files, within 6,000 bytes |
| Incomplete coverage | 5 | the answer lies in an unreadable, oversized or pending file: not a confirmed negative |
| Negative in a complete scope | 5 | nothing answers and everything was searched |
| Large file | 4 | first, middle and last sentinel of a file over the cap, and across a block edge |
| Tamil and English names | 5 | names in both scripts, composed and decomposed forms |

58 cases, split 60 / 40 by family into a **tuning** part and a **held-out**
part. The scorer prints the held-out part as counts only; a builder who changes
ranking never sees which held-out case failed. (As merged, 6 Dec 2026: 44
tuning and 14 held out, and three held-out numbers per configuration; see
[the score's document](../local-context-score.md), "Seen at the baseline".) Measures: required-span recall
within the budget, a named file within the first three, false support on
negatives, and citation validity (every returned citation read back from the
file). The baseline on `main` will fail whole families (one given file, kind,
time range, large file): that is what a baseline is for.

## The work, in order (series S7)

| Task | What | Changes the engine | Needs |
| --- | --- | --- | --- |
| S7-T1 (**merged 6 Dec**, `05d2d3e5`) | The new folder, the 58 cases, the freeze and their tests | no | nothing |
| S7-T2 (**merged 6 Dec**, `f6e2422c`) | The scorer for them and the baseline on `main`; the 181 rerun as the control | no | S7-T1 |
| S7-T3 (**merged 7 Dec**, `3abc574b`: [the baseline](../measured-baseline.md); with S7-T3a, the index size budget script, merged 7 Dec as `936dd989`) | The measured baseline: process and query time, peak memory, bytes read and written per update, index size at 1k, 10k and 100k files and a heavy-tailed mix; one changed file, 1 % churn, delete, rename | no (measured from outside) | a quiet, awake Mac |
| S7-T4 (**merged 7 Dec**: [the comparison](../engine-comparison-fts5.md)) | SQLite FTS5 comparator with the same passages and payload. First step: an engine adapter in the S7-T3 harness (it is written to `searchd`'s commands today), and a start-cost cell per engine. Also measured, from the review of 7 Dec (LC-02): the consumer app's shape, twelve slices of 2,000 new small files handed in one after another, with time, bytes written and peak memory per slice | no | S7-T3's corpora |
| S7-T5 | Capability draft: one given file, the `auto` mode, kind and time filters, navigation labelled apart from evidence, one coverage vocabulary (the proposal's A1 to A3). From the review of 7 Dec (LC-01): navigation results sit outside the evidence budget; a byte budget is a request field; "changed during the read" is reported beside the answer, so CAP-20's parity holds; coverage includes what only the host knows for an index fed by `apply_changes` (files not downloaded from a synced folder, unreadable, skipped by kind), reported by the host in a stated vocabulary; the same evidence through the command line and the agent tools (17 against 23 of 38 today) is a gate | documents only | S7-T2's baseline; the maintainer's approval (step 6b) before S7-T6 |
| S7-T6 onward | The capability built, one behaviour per task, each scored on the suite and the control | yes | S7-T5 approved; D4 for the passage parts |
| S7-L | Large files read in blocks (A3a): a note with measurements, then the build | yes | S7-T3 |
| S7-B1 | Capability draft: typed locators and text units in `apply_changes` (the data contract of E7), with the consumer app's extractor as the first producer | documents only | the maintainer's approval |
| S7-B2 | The Rust extraction spike for PDF text layers and word-processor documents, against an invented gold set | a separate helper, not the library | D1, S7-B1 |

S7-T1 to S7-T4 add no observable behaviour (a suite, a script, measurements),
so they do not need a capability document
([capability process](../capability-process.md), "When to short-circuit").
Everything from S7-T5 on does, and is not built before the maintainer has
approved its gate.

Deferred, as the proposal says: another index back end, delta sections (until
S7-T3 shows a missed write target), approximate vector search, sharding, file
watchers, automatic persistent indexing, model re-ranking. Semantics stay
under [CAP-21](../requirements/cap-21-host-supplied-vectors.md).

## Who does what in this series (the maintainer's rule of 6 Dec 2026)

| Role | Model | Does |
| --- | --- | --- |
| Orchestrator | Fable 5.2 | reviews the specifications and the outcomes, writes the plan, the task files and the rulings, merges |
| Builder | Sonnet 5.5 | implements one task |
| Validator | a different Sonnet 5.5 agent | reruns every suite and check from a clean tree, plants faults, recomputes every number the Report gives |
| Reviewer | Opus 5.5 | reads the diff, the rulings and the validator's results; looks for what is wrong in design, cases missed and claims not shown; writes the Verdict |

So that a smaller model can build well, a task in this series is cut small:
one behaviour, its files named, its tests named before the code, its
acceptance a command and a number.

## The second proposal: a semantic evidence cache (reviewed 6 Dec 2026)

[semantic-evidence-cache](../proposals/semantic-evidence-cache.md) arrived on
the branch `review/semantic-cache-replay` the same day, with a standalone
replay (`benchmarks/semantic-cache/replay.zig`). It is merged as a record,
unchanged, like the first. It asks for nothing to be built on the answer
path, and this plan schedules nothing from it yet.

**What it proposes, in three lines.** Keep, in memory in a long-running
host, the references (not the text) of the evidence a request returned; on a
later request in exactly the same scope, snapshot, policy and versions,
replay them (same query) or offer them as candidates (a similar query, by a
local query embedding), always re-read from the current snapshot and always
measured against a fresh search first. Its first step is a replay harness
only.

**Verdict: sound and careful; not yet shown to be worth building. Recorded,
not scheduled** (the independent review of 6 Dec agrees with the reading and
corrected C1, C3 and C4 below). What is right in it and adopted as standing rules for any
later cache: evidence references and never answers or text; the hard
partition before any similarity (snapshot identity, scope, filters, versions,
budget); never a coverage statement carried from another request; no stale
fallback when the index cannot be opened ([S6-T31](../tasks/S6-T31.md) is the
server half of that); a shadow run before any serving; an off switch.

**What it could not know, checked here:**

| # | Point | What is true | Consequence |
| --- | --- | --- | --- |
| C1 | Retrieval time is what a cache saves | This repository's own timing evidence ([S6-T29](../tasks/S6-T29.md), `docs/evidence/s6-t29/part2/aa/aa-F-1.txt`: ReleaseFast, through the C library, three 10,000-file corpora) has a warm query at 1.9 to 535 microseconds, and an open or the first query after it at 2 to 7 ms. What a local query embedding costs is **not measured here** ([neural-embedding-provider](../neural-embedding-provider.md) says its query latency has not been benchmarked); it is expected to cost more than a warm search | A similarity lookup is expected to cost more than the search it would avoid. The proposal says this itself ("if retrieval is already sub-millisecond and embedding dominates, stop after shadow evaluation"); on today's search numbers that is where it is expected to stop, and the embedding's cost is the number still missing |
| C2 | Exact replay | The same request on the same snapshot already returns the same bytes (the engine is deterministic, and the tests hold it). Replay must beat about 1 ms including re-reading the cited lines | Unlikely to win for indexed search. The requests that are slow today are the ones the proposal bypasses: direct search of a folder with no index, and `scan` |
| C3 | A query embedding provider | The repository has a query-embedding gateway outside the engine ([query-embedding-gateway](../query-embedding-gateway.md): PPMI, optionally a small neural model), and query-to-query similarity needs no document vectors, as the proposal says. [CAP-21](../requirements/cap-21-host-supplied-vectors.md) (document vectors supplied by the host) is a different question, still the maintainer's | An embedding's cost and the shadow comparison can be measured offline now. **Serving** anything semantic waits for CAP-21 and the language rule; the cache must not become the way that decision is taken |
| C4 | The handle a host holds | A library handle is one generation by design; the host reopens it. S6-T31 corrects the servers only | A host-side cache keys on the handle it holds. The proposal's "equivalent guarantee for the app" is the app's own reopen, which covers the changes the app makes itself ([generation-lifecycle](../generation-lifecycle.md), "In-process"); another process publishing under an open handle is not tested, and a host with such a writer has to add that check |
| C5 | The replay file | It is hand-set vectors and judgments (the document says so): it shows the decision rules, not a hit rate or a time | Kept under `benchmarks/` as an illustration. It is in no build step and no check counts its tests; it must not be cited as a measurement |
| C6 | Where repeated work really is | Not measured. Nobody has counted how often a host repeats a request, or how a request's time divides between search, reading the cited lines back and writing the envelope | One measurement is added to S7-T3 (below). It costs little and decides whether any cache, of any kind, has something to save |

**One addition to the work in order.** S7-T3 (the measured baseline) also
records, per request on both sets: the time in search, in reading the cited
lines back, and in writing the envelope; and the same for direct search and
`scan` on the generated folder. If the two slow paths (direct search, `scan`)
dominate a caller's time, the cheaper answer is the one already planned
(an index; block reading of large files in S7-L), not a cache.

## For the maintainer

- **D1.** May a Rust toolchain and ripgrep be installed on the build machine?
  Needed for S7-B2 and for the ripgrep and Tantivy comparators; not needed for
  S7-T1 to S7-T5.
- **D2.** Text recognition: stay with the host's platform recogniser through
  the data contract until a Rust recogniser passes the gold set (my
  recommendation), or relax the Zig-and-Rust constraint for a recognition
  helper?
- **D3.** E7: the extractor seam as a data contract first, the Rust helper as
  one producer. This changes the proposal's B1; it follows from phones not
  running helper processes.
- **D4 (decided 23 Dec 2026: merge with the shortfall recorded, after the branch is brought up to `main` and measured again).** [S6-T27](../tasks/S6-T27.md) (several passages per file, exact copies
  collapse) is verified and unmerged: three passages per file reach 7 of 11
  typed questions where the bar was 8. Merge with the shortfall recorded, or
  hold? The proposal's A2 builds on it.
- **D5.** The capability drafts (S7-T5, S7-B1) will come to you for the
  approval the process requires; an agent may not approve its own.
- **D6 (decided 23 Dec 2026: parked).** The semantic evidence cache: park it after this review (the
  recommendation: on today's search numbers there is little time for it to
  save; it cannot be served before CAP-21 is decided, though an embedding's
  cost can be measured offline now), or ask for the shadow replay on real
  evidence, with that cost measured, once S7-T3's numbers exist? The
  independent review of the pull request is
  [here](../reviews/2026-12-06-pr-26-semantic-evidence-cache.md); its
  follow-ups P3 to P7 are for the proposal's author.
- **D7 (decided 23 Dec 2026: not now; the pull request stays open and unmerged).** Query expansion (pull request 27: a new `searchd expand` command
  and 14 public core names, built as a prototype): does it belong in the work
  now? The independent review is
  [here](../reviews/2026-12-06-pr-27-lexical-first-expansion.md) and says do
  not merge as it stands: the suite is red in four tests, there is no
  capability document or approval, nothing measures the command, and the
  reviewer's own run of it on the 181 questions with no alternates scored
  below `evidence` (file at rank 1: 73 against 97 typed, 96 against 130 as
  queries). The recommendation: not now. If you want it, it goes through the
  capability process with the measurement the review names, beside S7-T5,
  because it drops the title channel that S7-T5 is to decide. The pull
  request stays open and unmerged until you say.
- **D8.** A held-out set that is blind to everyone. The 14 held-out cases
  of the local-context score are blind to later builders, but the agents
  that built and checked the scorer, and the orchestrator, saw draft tables
  from which baseline outcomes of 13 of them could be worked out
  ([S7-T2](../tasks/S7-T2.md), ruling 52). Options: (a) accept that, since
  the cases and their judgments are public anyway and what is protected is a
  later builder tuning against a known failure; (b) have a fresh agent that
  has read none of S7-T2's history write about 20 new held-out cases over
  the same folder, never scored in the open, before S7-T5's gate is judged.
  The recommendation: (a) now, and (b) before the first task whose merge
  depends on a held-out gain.
- **D9.** Should an update that changes nothing publish a generation? Today
  every update path writes a whole new generation, and so does an update
  that finds every file unchanged (four of its five section files come out
  byte-identical to the ones they replace:
  [the measured baseline](../measured-baseline.md), 7.1). No document decides
  it either way. Options: (a) leave it; (b) an update that finds nothing to
  change writes nothing and reports the generation it kept. The
  recommendation: (b), through the capability process, because a host that
  rescans on every launch otherwise rewrites the whole index each time
  (166.9 MB at 100,000 small files). Added 7 Dec from the review of
  pull request 28: "changes nothing" must be defined in the capability (a
  change in searchable metadata, a name or a time a filter reads, is a
  change; whether a changed modification time alone is one is not checked
  today). Put to the maintainer again on 7 Dec: [S6-T34](../tasks/S6-T34.md)
  does not take it.
- **D10.** Retention when the changes are handed in. `searchd apply` and the
  `apply_changes` tool of `serve` and `mcp` have no way to drop old
  generations: ten one-file updates took a 17.8 MB index to 196 MB. The
  library call and `searchd index` can be told how many to keep.
  [CAP-23](../requirements/cap-23-cli-generation-retention.md) (proposed, not
  approved) asks the retention question for the command line only. The
  recommendation: widen CAP-23's question to these two callers before it is
  approved, and approve it; it is the smallest change with the largest
  effect on disk that these tables show. Put to the maintainer again on 7 Dec
  with D9.

## What the measured baseline says, 7 Dec

From [S7-T3](../tasks/S7-T3.md) ([the document](../measured-baseline.md)).
Every time is a "loaded" figure (the machine's own services held the load at
about 3); sizes, bytes and memory do not depend on that.

- **An index pays for itself by about the second request.** On all six
  folders one build costs 1.1 to 1.3 searches without an index; a search
  without an index is 95 % building one in memory.
- **A running server has nothing for a cache to save** (the plan's C6). A
  request takes microseconds (about 8 for a word in one file at 100,000
  files, of which about 3.3 are the harness's own pipe round trip); there is
  no step that reads cited lines back; finding and building the answer are
  each about a third of the busy time. The slow paths are search without an
  index and `scan`, by hundreds to hundreds of thousands of times. So D6 (a
  semantic evidence cache) has no time to win on the text path as measured;
  what it could win is an embedding's cost, which these tables do not hold.
- **The cost that stands out is the update.** One changed file rewrites the
  whole index: 166.9 MB written at 100,000 small files, in 0.5 s when the
  changes are handed in and about 2 s when the folder is walked, with a peak
  of 0.9 to 1.6 GB of memory. This is the design
  ([incremental-indexing](../incremental-indexing.md)), and no write target
  exists yet to say it is missed. It is the number a write target should be
  set against (S7-T5's gate), and the reason for D9 and D10.
- **Memory follows the index, not the change.** A build peaks at 1.4 GB at
  100,000 small files and at 1.3 GB at 10,000 files with a heavy tail (111 MB
  of text); a one-file update peaks at 0.6 to 1.6 GB on those two folders,
  by path. A phone cannot give that. The consumer app's own figure is the
  one to watch there (its scan prints it; its 60,000-file scan peaked at 0.6
  to 0.95 GB on the Mac, phone not yet measured).
- **On a phone the update's memory decides before its disk** (added 7 Dec,
  after [S6-T33](../tasks/S6-T33.md) and the review of pull request 28). The
  consumer app hands in one slice of about 2,000 files per call while it
  reads a shared folder. After S6-T33 what stays after a call no longer
  climbs, but the peak of a call is about ten times the index's files:
  904.7 MiB at the twelfth slice (22,000 files indexed), 65 to 76 MiB more
  per slice, on a Mac. [S6-T34](../tasks/S6-T34.md) sets the first memory
  target for the present format (under 300 MiB at that point; that figure is
  the orchestrator's, not derived from a phone: one peak measured on the
  iPhone is wanted before the target is judged). Any proposal for a delta or
  segment format is judged against the figures measured after S6-T34, not
  against today's. **After S6-T34 (merged 7 Dec):** the twelfth slice peaks
  at 326.5 MiB and each further slice adds about 20 MiB on average (single
  slices to about 40; 577.7 MiB at 48,000 files), with the same bytes
  written. Two limits are left for a phone and neither is a write's merge:
  an open handle holds the whole index decoded (about 348 MiB at 24,000
  small files; [S6-T35](../tasks/S6-T35.md)), and a fresh build's peak
  follows the text handed to one call (1,819.5 MiB for about 80 MB of text).
  **After S6-T35 (merged 8 Dec):** an open handle maps its two section
  files; it holds 29.5 MiB at 24,000 files of text with natural word
  frequencies (91.2 before) and 211.4 at 24,000 term-heavy files (299.3):
  what is left is the dictionary decoded at open. **After
  [S6-T36](../tasks/S6-T36.md) (merged 8 Dec):** a fresh build peaks at
  598.8 MiB where it peaked at 1,122.0 (24,000 small files) and at 899.2
  where it peaked at 1,475.9 (2,000 larger files); the peak still grows
  with the text handed to one call. **After
  [S6-T37](../tasks/S6-T37.md) (merged 8 Dec):** a write over an existing
  index maps the previous generation; at the twelfth slice of 2,000
  files it rises 155.2 MiB where it rose 240.3 (term-heavy), 128.9 where
  it rose 187.0 (natural word frequencies); the rise still grows with
  the number of files. **After [S6-T38](../tasks/S6-T38.md) (merged
  9 Dec):** the write spills its large sections to scratch files; by
  the kernel's per-call maximum the same call rises 91.0 MiB where it
  rose 155.3 (term-heavy) and 72.0 where it rose 129.0 (natural word
  frequencies), and needs that space on disk twice while it runs.
  **After [S6-T39](../tasks/S6-T39.md) (merged 9 Dec):** the publish
  takes the merge's own file, so the write needs that space once (97.5
  MB against 189.7 at that call on term-heavy small files) and writes
  136.7 MB where it wrote 228.9; memory unchanged.
- **Not answered by these tables:** how often a host repeats a request; a
  cold file cache; Linux; several requests at once; absolute times (the
  rerun on a quiet machine).
- **Packing decides no case on the tuning cases above 2,266 bytes** (added
  9 Dec, pull request 30, merged with three text corrections after
  [its review](../reviews/2026-12-09-pr-30-offline-evidence-pack-replay.md);
  [the note](../evidence-pack-replay.md), `scripts/evidence_pack_replay.py`).
  On the 44 tuning cases as asked, prefix packing gives 15 / 17 / 17 complete
  on the command line and 21 / 23 / 23 through `serve`'s tools at 2,048 /
  4,096 / 6,000 content bytes; in-order backfill adds nothing; the
  exact-citation dedup arm had nothing to remove on this workload. It is a
  measurement and a script, not a gate, a default or a step of S7-T5; the
  questions of pull request 29 (a model replay at all, which model, who
  pays, whether tokens may gate, D8) stay with the maintainer. The test that
  runs `replay()` end to end and the stubbed-answer tests of its exit status
  exist (S6-T40; the review's finding 4).
  Pull request 31 (a per-case comparison of the 4,096 and 6,000 byte
  budgets, its own safety tests, and a local-model smoke) was reviewed
  9 Dec: [do not merge as one change](../reviews/2026-12-09-pr-31-evidence-budget-pairs-and-model-smoke.md);
  the per-case comparison could be taken after S6-T40 with follow-ups; the
  model smoke waits for the maintainer's answer to pull request 29's
  questions. The comparison was taken in
  [S6-T43](../tasks/S6-T43.md) (the model smoke was not): 17 and 23 cases
  complete at both budgets, none only at the larger (measured) and none only at the smaller (which cannot happen: the packs are nested), on the two surfaces.
- **`main`'s checks (10 Dec):** red from the documents-only merge of pull
  request 29 (`7cec7d9a`) on a wall-clock timing test that a loaded runner
  fails; [S6-T42](../tasks/S6-T42.md), merged the same day, makes the two
  tests read the thread's own processor time. The rule of 6 Dec stands:
  GitHub's checks are read before every merge.
- **Pull request 29 is merged as a record** (10 Dec, on the maintainer's
  word to merge what was ready):
  [the S7-T5 companion proposal](../proposals/s7-t5-evidence-and-answer-replay.md),
  with the three text corrections
  [its review](../reviews/2026-12-08-pr-29-s7-t5-evidence-and-answer-replay.md)
  set before the merge (the header, the date, the budget's unit). Nothing in
  it is adopted by the merge. Not adopted, and why: the "compact pack" arm
  and the baseline's budget are undefined (the review's finding 1); a model
  stage and gates on model tokens or answers (findings 3 and 4) wait for the
  maintainer's answers to the review's six questions; its section 3 restates
  D6 and D7, whose recommendations here are unchanged. What section 1 adds
  to the evidence contract is folded into S7-T5's task file when that task
  is filed (the review's section 3 lists it).

## What this document does not decide

The thresholds that need a baseline first (held-out gain, write and latency
targets, recognition quality); which parser the extraction helper uses; whether
any index change is needed at all.
