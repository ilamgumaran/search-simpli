# Review of pull request #26: the semantic evidence cache proposal and its Zig replay (6 Dec 2026)

**What was reviewed.** Commit `692f34f7` (branch `review/semantic-cache-replay`):
[docs/proposals/semantic-evidence-cache.md](../proposals/semantic-evidence-cache.md)
(68 lines) and `benchmarks/semantic-cache/replay.zig` (182 lines), merged as a
record in `23986302`; and the orchestrator's review of it in
[the plan of 6 Dec](../plans/2026-12-06-local-context-retrieval-plan.md),
"The second proposal: a semantic evidence cache" (C1 to C6, the addition to
S7-T3, D6), commit `5e3a84c2`. Reviewed on `main` at `5e3a84c2`, on macOS arm64
with Zig 0.16.0. Written by an independent reviewer agent (Opus 5.5) at the
maintainer's request.

## Result: the merge stands, with follow-ups

Nothing in the two files is wrong enough to revert: the replay builds, passes
and prints the document's table exactly on a second platform; the proposal's
claims about this repository are true at the commits it pins, with one
mislabelled link; it asks for nothing on the answer path. The follow-ups are
documents only: two sentences in the proposal about what the replay's tests do
not show, one line saying CI does not run it, one test line made safe in
ReleaseFast, and two corrections to the orchestrator's section (C1 and C3/D6),
which carry the recommendation the maintainer is asked to decide on.

## What was run

| Command (from the worktree root) | Outcome on macOS arm64 |
| --- | --- |
| `zig fmt --check benchmarks/semantic-cache/replay.zig` | no output, exit 0 |
| `zig test benchmarks/semantic-cache/replay.zig` | `All 6 tests passed.` |
| `zig test -O ReleaseFast benchmarks/semantic-cache/replay.zig` | `All 6 tests passed.` |
| `zig run -O ReleaseFast benchmarks/semantic-cache/replay.zig` | see below, exit 0 |

```
Synthetic shadow replay: 21 requests, 2 seeded entries
mode,hits,hard_mismatches,insufficient_spans
exact,1,0,0
similarity_only,19,18,16
guarded_shadow,3,0,0
```

This is the document's table (lines 58 to 64) exactly. Counted in the source:
21 cases (`replay.zig:58` to `:78`), 2 entries (`:45` to `:55`). Recomputed by
hand from the vectors: similarity only misses `low_similarity` (best cosine
0.0995) and `invalid_vector` (zero vector), so 19 hits; every hit but
`exact_repeat` is ineligible, so 18 hard mismatches; `different_model` and
`different_budget` are judged to need span 1, which entry 1 holds, so 16 are
missing evidence. Guarded: `exact_repeat` (cosine 1), `paraphrase` (0.99504
to entry 1) and `scope_two_paraphrase` (0.99598 to entry 2), so 3.

Repository checks on `main` at `5e3a84c2`: `python3 -I scripts/check_layers.py`
OK (83 files, 680 tests); `python3 -I scripts/check_requirements.py` OK;
`python3 -I scripts/check_no_home_paths.py` exit 0, no output;
`git grep -nP ' +$' -- '*.md' '*.py'` no match (the `.zig` file has none
either). GitHub's `checks` run on the branch head `692f34f7` is 47704650073
(run 662, `pull_request`): completed, success; on `main` at `5e3a84c2`, run
47709441840 (run 666): success.

## Plants (each undone with `git checkout -- benchmarks/semantic-cache/replay.zig`; `git status --short` empty after each)

| # | Fault planted | Tests that failed (Debug) | Printed table |
| --- | --- | --- | --- |
| 1 | Similarity before the partition: guarded mode picks the nearest entry over all entries, then refuses it if ineligible | `independent fixture outcomes` (expected 3, found 1); `scope is filtered before scoring` (Debug: panic on `.?`, which aborts the run; ReleaseFast: "slices differ ... (0x0)") | guarded 1,0,0 |
| 2 | `model` dropped from the key comparison | `independent fixture outcomes` (exact expected 1, found 2); `hard guards fail closed individually` | exact 2,0,0; guarded **4,0,0** |
| 3 | A `null` key on the request accepted | `independent fixture outcomes`; `hard guards fail closed individually` | exact 2,0,1; guarded 4,0,1 |
| 4 | Cutoff 0.95 lowered to 0.5 | **none** | unchanged |
| 5 | Cutoff 0.11, and the cached entry's `covered` no longer checked (planted together) | **none** | unchanged |

Plants 1 to 3 are caught. Plants 4 and 5 are not: P3 and P4 below.

## Findings

**P1 (Medium), the plan, C1: the cost comparison that decides D6 rests on a
number from a repository a reader cannot open, and on an embedding cost
nothing here measured.** C1 cites "0.88 ms and 1.25 ms ... through the
binding" from the consumer app's task (private), and states "a local query
embedding costs milliseconds to tens of milliseconds" as fact. This repository
holds its own, stronger evidence for the first half: S6-T29 Part 2's same-build
A/A run through the C library (`scripts/prototypes/s6t9/bench.py`, one library,
one index, one process), `docs/evidence/s6-t29/part2/aa/aa-F-1.txt`, `main us`
column (median of five runs, ReleaseFast): warm queries 1.9 to 327.5 µs on
prose-10k, 2.0 to 535.0 µs on tamil-10k, 1.9 to 173.1 µs on timing-10k; but
also an open 3.4 to 7.3 ms, the first query after an open 2.1 to 6.7 ms, and
`find` up to 11.4 ms (prose-10k) and a first `find` up to 27.0 ms. For the
second half the repository says the opposite of measured:
`docs/neural-embedding-provider.md:100`, "query latency ... have not been
benchmarked". **Change:** in C1's "What is true", replace the consumer-app
figures with the engine's own (warm indexed queries on the three 10,000-file
corpora are 2 to 535 µs through the C library, ReleaseFast, S6-T29 Part 2 A/A,
`docs/evidence/s6-t29/part2/aa/aa-F-1.txt`; the cold path, an open and its
first query, is 2 to 7 ms each), keep the app's numbers as a second,
end-to-end point if wanted, and write the embedding half as "a local query
embedding has not been measured in this repository
(`docs/neural-embedding-provider.md`); it is expected to cost more than a warm
query". In the Consequence, "costs more" becomes "is expected to cost more;
S7-T3 or a one-off measurement of the existing provider decides it".

**P2 (Medium), the plan, C3 and D6: "nothing semantic can be measured before
that decision" conflates CAP-21 with a query embedding provider.** CAP-21 is
about document vectors in a `searchd`-built index
(`docs/requirements/cap-21-host-supplied-vectors.md`:10 to 14). The proposal
says, correctly, that query-to-query similarity needs neither document vectors
nor a new index format (proposal line 9). And a versioned local query
embedding provider already exists in the repository's reference: the gateway
of `docs/query-embedding-gateway.md` (PPMI and optional FastEmbed/BGE, with an
exact model fingerprint, `zig_gateway.py`). An offline measurement of what a
query embedding costs, or a shadow comparison on synthetic queries, needs no
CAP-21 decision and puts nothing in production. **Change:** C3's "What is
true" adds "The Python reference has a query-embedding gateway (PPMI, optional
FastEmbed/BGE), unmeasured for latency; production code is Zig and Rust only
(plan constraint 4)"; its Consequence becomes "Serving anything semantic waits
for CAP-21 and the language constraint; measuring a query embedding's cost
offline does not"; D6's "its semantic half needs CAP-21 decided first" becomes
"its semantic half cannot be served before CAP-21 is decided, though its cost
can be measured now".

**P3 (Low), the replay: the "hard mismatches" column is zero for the guarded
and exact modes by construction.** `replay()` counts a hard mismatch with
`!eligible(case.query, hit.query)` (`replay.zig:128`), the same predicate
`candidate()` filters on (`:100`). Plant 2 shows it: with `model` dropped from
the key, guarded mode served a wrong-model hit and still printed 0 hard
mismatches. The independent columns are the per-case `required` spans and the
golden counts. **Change:** add to the proposal after line 66: "The
hard-mismatch column uses the guard's own predicate, so it is zero for the
exact and guarded modes by construction; it measures only the similarity-only
control. The independent checks are the judged spans and the per-case tests."
(A code change, an independent per-case label of which entry a case may hit,
is better if the replay is ever extended; not needed for a parked proposal.)

**P4 (Low), the replay: the cutoff is not tested.** No eligible pair sits near
0.95: the eligible cosines are 1, 0.99504, 0.99598 and 0, so every test passes
for any cutoff from 0.0995 (exclusive) to 0.99504 (plants 4 and 5). Likewise no
case has an uncovered cached entry, so dropping `cached.covered` (`:91`) is
not seen. **Change:** one sentence after the proposal's line 66: "No case sits
near the cutoff and no cached entry is incomplete, so the tests pass for any
cutoff between 0.1 and 0.995 and do not check the cached entry's coverage."
If the file is extended instead: a case with `.embedding = .{ 1, 0.4 }`
(eligible cosine 0.928) and `.required = null`, and the table updated, since
it is then a similarity-only hit too.

**P5 (Low), the replay: `.?` in a test is undefined behaviour in ReleaseFast.**
`replay.zig:155` and `:156` unwrap `candidate(...)` with `.?`. On a regression
that returns `null`, Debug panics and the remaining tests do not run; the
document's third command (`-O ReleaseFast`) reads garbage (plant 1: "slices
differ. first difference occurs at index 0 (0x0)") instead of failing
cleanly. **Change:** `const hit = candidate(.similarity_only, q, &cache) orelse return error.TestUnexpectedResult;`
then `hit.spans`, and the same for the guarded line.

**P6 (Low), the replay is run by nothing.** `benchmarks/` is in no step of
`zig/build.zig` and no step of `.github/workflows/checks.yml`;
`scripts/check_layers.py` reads `zig/src` only (`SRC = "zig/src"`, line 89;
`rglob`, line 846), so the S6-T15 rule that every Zig test is run by a step of
`zig build test` does not reach it, and `check_test_counts.py` compares only
those steps. This breaks no rule: 26 other standalone `.zig` files outside
`zig/` (`scripts/prototypes/`, `docs/evidence/`) are run by nothing either. It
can rot: `main` uses the 0.16 I/O API (`std.process.Init`,
`std.Io.File.stdout().writerStreaming`), which a Zig upgrade will move.
**Change (recommended):** one line after the proposal's command block: "Not
run by CI or by `zig build test`; last run by hand with Zig 0.16.0 on Linux
x86_64 and macOS arm64, 6 Dec 2026." A CI step (the two `zig test` commands in
`native-linux`) is the alternative; for a proposal that is parked it buys
little and adds a step to keep green.

**P7 (Low), the proposal: the "Main CI" link is the task branch's run.**
`actions/runs/47698366605` is run 655 on `task/S6-T31` at `e37f352` (main's
commit then), event `push`, success. `main`'s own run of `e37f352` is
47698361082 (run 654), also success. **Change:** relabel it "CI on `e37f352`
(the S6-T31 branch's run)" or point it at run 47698361082.

**P8 (Info), the proposal's dated statements have moved on, as dated
statements do.** S7-T1 at `b69ccea`: true then (58 cases, 36 tuning and 22
held out, 35 tests passing, Validation and Verdict empty). Since then, on
`task/S7-T1`: validated, reviewed FAIL on `7b68f4e5` (R1, coverage), reworked,
reviewed PASS WITH FINDINGS on `08fee9d5`, rework 2 pending "before the
freeze" (`cf7f0b7b`). So "the frozen cases" (proposal line 7) are not frozen
yet. S6-T31 at `7ff0ea7`: `rpc.zig:114` is `pub const Current` at that commit,
true; S6-T31 is not merged (main's task file says "not started"; the branch
has validation commits after `7ff0ea7`). The proposal implies this ("Verify
merged behavior", "without waiting for that merge", "CI was still running")
but never says "not merged" in words; that run has since completed, success.
No change needed; neither misleads a reader who follows the pinned links.

**P9 (Info), placement.** `benchmarks/` is not new: before the merge it held
11 JSON measurement records (`git ls-tree e37f3524 benchmarks`). The replay is
the first source file there, and the only unmeasured thing among measurements;
standalone experiments have so far lived in `scripts/prototypes/`. Nothing in
`README.md`, `CONTRIBUTING.md` or `docs/README.md` maps `benchmarks/`, and
`docs/README.md` indexes neither proposal. No change required; if the file is
ever touched again, `scripts/prototypes/semantic-cache/` is the house place.

**P10 (Info), the replay against the document.** (a) `Key.model` is in the key
every mode shares, so an exact repeat under another embedding model misses
(`different_model`), although the document makes the embedding model a
semantic-only invariant (line 27, "Semantic candidates must share ...
embedding model") and the case's own judgment says the old span suffices:
stricter than the document, fails closed. (b) `covered` is a field of the
request, known before lookup; in a real request coverage is known only after
retrieval, which is why the document says never carry it. (c) The test "hard
guards fail closed individually" also passes `low_similarity` and
`invalid_vector`, which miss on the cutoff and the zero vector, not a guard;
"independent fixture outcomes" restates the table (a golden test, useful, not
independent). (d) `cosine` is sound: zero, NaN and infinite inputs give `null`
(`:84`, `:87`); a finite vector large enough to overflow its squared norm also
gives `null` (fails closed); no integer can overflow; Zig's ReleaseFast does
not relax float semantics, and the NaN test passes in it.

**P11 (Info), the commit.** `692f34f7` is authored and committed under the
maintainer's personal e-mail address (57 earlier commits, including the first
proposal's `e28353ca`, use it; the merge commits use the GitHub no-reply
address). Its message is one line, `bench: replay semantic evidence cache
decisions in Zig`, with no trailer: no `Co-Authored-By`, no `Claude-Session`.
The repository's rule for agent commits is one `Co-Authored-By` line; the merge
`23986302` and `5e3a84c2` carry one each. Reported as a fact; history is not
rewritten for it. No private data in either file; the names and questions are
invented. The Zig file is original (no copied header or code from another
project); MIT, the repository's licence, applies.

**P12 (Info), the design.** The hard rules are right and agree with this
repository's contracts: no change to the MCP wire, no LLM-facing tool, no
caller-supplied vector (`docs/mcp-server.md`:113, 150), a trusted principal
from the server's own flags (`--roots`, `--labels`), a snapshot identity
rather than a generation number (S6-T31's ruling 2 identity: inode, size,
nanosecond mtime of `MANIFEST`). Three holes for any later serving design:
(a) per-process byte and entry caps with LRU shared by partitions let one
scope's traffic evict, and so time, another's entries; caps should be per
partition only, or the process should serve one principal; (b) single-flight
must be keyed on the whole partition, not the query text; (c) a hit is faster
than a miss, which tells a caller that its own scope asked something similar
before; harmless for one local user, not for a host serving several. The
"First PR" (lines 41 to 45: uncached, exact and shadow variants, five mutation
checkpoints, server and host freshness, p50/p95, RSS, false-hit bounds) is far
larger than S7's "one behaviour" rule for a task, and assumes a Rust toolchain
(D1, undecided). If ever scheduled it should be split; the replay already
delivered its decision-rule part.

## The proposal's claims about this repository

| Claim | At `main` `5e3a84c2` | Evidence |
| --- | --- | --- |
| The plan of 6 Dec keeps 181 controls, 58 new cases, 6,000 bytes (4,096 reported), a typed extraction data contract | true | plan, E1, E2, E7, lines 46, 47, 52, 92 |
| Main was `e37f352`; the four commits since the review base were docs only | true | `git rev-list --count 1de5bde..e37f3524` = 4; `git diff --name-only` lists 8 documents, no code |
| S7-T1 at `b69ccea`: 58 cases, 36 / 22, 35 tests, Validation and Verdict blank | true at that head; stale since | `git show b69ccea:docs/tasks/S7-T1.md`, lines 116, 277; branch head `cf7f0b7b` (P8) |
| S7-T2 is the scorer and baseline | true | plan line 105 |
| "the frozen cases" | stale: not frozen yet | S7-T1 branch State line: "rework 2 ... before the freeze" |
| S6-T31 at `7ff0ea7` implements pre-request refresh; `rpc.zig#L114` | true at that commit; not merged, implied rather than said | `git show 7ff0ea7:zig/src/interfaces/rpc.zig` line 114; main's `docs/tasks/S6-T31.md:3` "not started" |
| Unavailable or unstable state refuses the old snapshot | true of the ruling and the branch | S6-T31 ruling 3; `IndexKeptChanging` at `7ff0ea7` |
| The app / ABI host needs its own guarantee | true | S6-T31 ruling 9; `docs/generation-lifecycle.md`:79 to 83 |
| CAP-21 is still proposed | true | `cap-21-host-supplied-vectors.md`:3 "Not approved" |
| The engine scores vectors on imported snapshots; native indexes are lexical-only | true | same file, lines 10 to 14 |
| "Main CI" run 47698366605 passed | false label | run 655, `task/S6-T31`, success (P7) |
| S7-T1 CI run 47701348112 passed | true | run 659, `task/S7-T1`, `b69ccea`, success |
| S6-T31 CI run 47703818869 still running | stale | run 661, `7ff0ea7`, now completed, success |
| No open PRs at the final check | not checked | a point in time |
| The replay is standalone, dependency-free, Zig 0.16.0 | true | imports `std` only; built with 0.16.0 |
| The table, "observed on Linux x86_64" | true, and reproduced on macOS arm64 | above |

## External sources

| Source as cited | Resolves to | Characterisation |
| --- | --- | --- |
| OpenAI prompt caching | OpenAI's prompt caching guide: "reuses work when requests share the same prompt prefix"; "the entire rendered prefix" must match; the model still generates | fair |
| RAGCache, arXiv 2404.12457 | "RAGCache: Efficient Knowledge Caching for Retrieval-Augmented Generation" (Jin et al.): caches intermediate states of retrieved knowledge in GPU and host memory | fair |
| CacheBlend, DOI 10.1145/3689031.3696098 | the DOI redirects to the ACM library, which refused the fetch (403); a search ties the DOI to "CacheBlend: Fast Large Language Model Serving for RAG with Cached Knowledge Fusion", EuroSys '25 (Yao et al.), reuse of precomputed KV caches of retrieved chunks | fair; the DOI page itself not read |
| RedisVL cache API | the RedisVL "LLM Cache" page: `SemanticCache(distance_threshold, ttl, filterable_fields, ...)` | fair |
| GPTCache `docs/configure_it.md` | GPTCache's configuration guide: similarity evaluators and `similarity_threshold`; nothing on eviction, expiration or metadata filters on that page | partly: the page shows similarity only (Info) |
| vCache (ICLR 2026) | "vCache: Verified Semantic Prompt Caching", ICLR 2026 (Schroeder et al.): an online-learned threshold per cached prompt with a user-set error bound | fair |
| Safe and Sufficient Caching (EMNLP Industry 2026) | "Safe and Sufficient Caching: Validated Evidence Reuse for Production Retrieval-Augmented Generation", EMNLP 2026 Industry Track, pp. 1272 to 1279 (Verma et al.): access and freshness as hard checks before utility ranking; caches evidence chunks with provenance, not answers | fair |

Read through a fetch tool's summary of each page, not the full papers; the two
2026 citations exist with the titles and venues cited.

## The orchestrator's section

The verdict, "sound and careful; not yet shown to be worth building. Recorded,
not scheduled", is a fair reading: the proposal itself is "Not approved to
build", says to stop after shadow evaluation when retrieval is sub-millisecond
and embedding dominates (line 43), and the standing rules adopted from it are
the right ones. Point by point:

- **C1:** the conclusion is probably right and the engine's own numbers make
  it stronger for warm queries, but its source is unreadable here and its
  embedding half is unmeasured. Correct as P1. It should also say that the
  cold path (an open and its first query, 2 to 7 ms) is where a long-running
  host's cache is not needed and a one-shot command's would not survive.
- **C2:** supported. Same answers across builds and runs: the `answers` column
  of the timing evidence (1 distinct digest per cell,
  `docs/evidence/s6-t29/part2/aa/aa-F-1.txt`); the parity tests
  (`docs/zig-rpc-service.md`:33); `tests/test_text_search_score.py`:137 and
  573; `zig/src/core/find_fixture_test.zig`:337 (which compares only the hit
  count). "The requests that are slow today are direct search and `scan`" is
  plausible; their timings were not checked here.
- **C3:** true of the Zig engine, overstated as a consequence. Correct as P2.
- **C4:** supported for the app's own changes (`generation-lifecycle.md`:83:
  the app reopens after each of its own changes); a publish by another process
  under an open handle is untested (line 80). "Already there" should read
  "already there for changes the app makes itself".
- **C5:** true (P6), and complete with "as many prototypes before it".
- **C6:** fair, and the S7-T3 addition is cheap and decides the question for
  any cache.
- **D6:** a fair question, but its recommendation carries P1 and P2's
  overstatements; once corrected it still recommends parking, on a measured
  and a stated-as-expected basis.

## Not checked

- The consumer app's 0.88 ms and 1.25 ms (a private repository).
- Whether any pull request was open at the proposal's final check.
- The CacheBlend DOI's landing page (403); identified by search instead.
- The full text of the seven external sources; each was read as a summary of
  its landing page.
- The timings of direct search and `scan` behind C2's last sentence.
- The replay on Linux x86_64 (the document's platform); only macOS arm64 here.
- The S6-T31 and S7-T1 branches beyond their State lines, Report counts and
  the cited line.
