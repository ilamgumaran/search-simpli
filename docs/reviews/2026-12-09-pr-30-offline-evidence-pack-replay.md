**Result: merge with follow-ups**

# Review of pull request #30: offline evidence packing on the S7 tuning corpus (9 Dec 2026)

**What was reviewed.** Commit `8b3ae611` (branch `review/offline-evidence-pack-replay`), one commit on `main` at
`f0ff5023`: three new files, 329 lines ([docs/evidence-pack-replay.md](../evidence-pack-replay.md), 75;
`scripts/evidence_pack_replay.py`, 170; `tests/test_evidence_pack_replay.py`, 84). Read against the S7 plan, `ROLES.md`,
[local-context-score](../local-context-score.md) (LCS), `scripts/local_context_score.py` (the scorer it imports), the S7-T2
baseline in `docs/evidence/s7-t2/baseline.json`, the proposal of pull request #29 (branch
`review/s7-t5-evidence-and-answer-replay`) and its review (branch `verify/pr-29`). Everything below was run on macOS arm64,
Python 3.9.6, Zig 0.16.0, `searchd` built ReleaseFast in the pull request's worktree (sha256 `db37b305…e247a2`). Written by an
independent reviewer agent (Opus 5.5) at the orchestrator's request; nothing in the pull request was changed.

**The pull request in three sentences.** It adds a standard-library Python script that builds the S7 local-context folder and
an index, sends the 44 tuning cases as asked to the real `searchd` (command line and `serve`'s tool protocol), and packs each
answer's top-10 passages three ways (prefix, in-order backfill, exact-citation dedup plus backfill) at 2,048, 4,096 and 6,000
content bytes. It reports aggregate counts (complete evidence, parts found, forbidden support, negatives with passages,
passages, bytes, paired gains and losses against prefix) and a citation read-back count. Its document reports a Linux run and
recommends 4,096-byte prefix packing as the candidate for a later pinned-model replay.

**Why merge with follow-ups.** Every number reproduces here byte for byte, the script reuses the existing scorer's rules, it
sends nothing but tuning cases, and it changes no engine code, contract or fixture. What is wrong is the reading: the
4,096-byte "result" is an artefact already in the S7-T2 baseline, the dedup arm never had anything to remove, and the
document's last paragraph steps into questions the maintainer has not answered (finding 1 to 3). Those are text changes that
can be made in the merge. The test gaps (finding 4) are a follow-up.

## The claims, checked

| # | Claim (document or description) | Result | This review's figure |
| --- | --- | --- | --- |
| 1 | Standard-library Python; drives a real Zig `searchd` | confirmed | imports: `argparse`, `json`, `subprocess`, `sys`, `pathlib` and the repository's `local_context_score`; 34 processes started: 1 `apply`, 32 direct `search`/`scan`, 1 `serve` |
| 2 | Uses the existing as-asked scope planner | confirmed | `score.plan_request(surface, request, "asked")` only |
| 3 | No runtime defaults, contracts or frozen fixtures changed | confirmed | `git diff f0ff5023 HEAD --stat`: three new files, nothing else |
| 4 | No held-out requests, model calls or cache | confirmed | traced run: 0 held-out ids scored, 0 held-out queries sent, 0 network events (section 4) |
| 5 | 44 tuning cases per surface | confirmed | `tuning_cases` 44 and 44 |
| 6 | 32 expressible on the command line, 38 on indexed serve | confirmed | `paired_cases` 32 / 38; `not_expressible` 12 / 6 |
| 7 | Zero unexpected request errors | confirmed | `request_errors` 0 / 0 |
| 8 | 0 invalid of 271 citations checked | confirmed | 132 + 139 = 271, `citations_invalid` 0 / 0 |
| 9 | Prefix: 15 / 17 / 17 complete (command line), 21 / 23 / 23 (tool) at 2,048 / 4,096 / 6,000 | confirmed | identical |
| 10 | Prefix at 4,096 keeps the 6,000 complete and required-part counts | confirmed, but an artefact (finding 1) | parts 21 / 21 and 27 / 27 of 42 |
| 11 | 24.7 % / 23.3 % fewer aggregate content bytes at 4,096 than 6,000 | confirmed | 35,763 vs 47,504 (24.72 %); 38,664 vs 50,405 (23.29 %) |
| 12 | Six cases with known forbidden support per surface at 4,096 | confirmed | 6 / 6 (also 6 at 2,048 and 6,000); the same six ids on both surfaces |
| 13 | Backfill and dedup + backfill recover no part or case and use more bytes | confirmed; dedup vacuous (finding 2) | gains 0, losses 0 everywhere; dedup equals backfill in every cell |
| 14 | Two real replays byte-identical | confirmed on macOS arm64 | two runs into two empty folders: `cmp` equal, sha256 `7764a258…ce9ba` |
| 15 | Figures from Linux x86-64 | not checked (no Linux run here) | macOS arm64 gives every figure the same; only `searchd_sha256` differs by platform, as expected |
| 16 | Six new unit tests pass | confirmed | 6 run, OK |
| 17 | Targeted suite: 68 tests, one skipped | confirmed, suite inferred | `tests.test_evidence_pack_replay`, `tests.test_local_context_score`, `tests.test_privacy` with `SEARCH_SIMPLI_NO_ZIG=1`: 68, OK (skipped=1); with `SEARCHD_BINARY` set: 68, OK, none skipped. The description does not name the modules |
| 18 | Requirements, layer, privacy and whitespace checks pass | confirmed | section 5 |
| 19 | A nonempty scratch folder is refused without touching it | confirmed | exit 1, `--scratch must be empty or absent`, empty stdout; the one file's sha256 and mtime unchanged |
| 20 | "The Python driver uses the repo's existing standard-library scorer" | mostly | `measure` is a new composition of the scorer's functions with three small differences (finding 6); on this run it agrees with `score_case` on every case |
| 21 | Report "contains only aggregates" and hashes fixture, corpus and binary | confirmed | keys: `fixture_sha256`, `corpus_sha256` (`cf8f7c05…`, the generator's, as LCS), `searchd_sha256`, counts |
| 22 | "Check every retrieved citation against the fixture" | wording | read back from the written folder, as the scorer does, not from a fixture |

## 1. The three files, and what they rest on

- **Script.** `pack()` is the method (below). `measure()` scores one packed answer with the scorer's `part_held`,
  `cited_forbidden` and `cited_not_filterable`. `summarize()` adds paired gains and losses against prefix. `replay()` repeats
  the scorer's setup: `gen.build_plan`, `check_file_scopes`, `write_corpus`, the corpus digest checked against
  `cases.json`, `write_changes`, `searchd apply --allow-file-reads --filename-index`, then one `ask` per expressible case on the
  command line and one `serve_batch` for the tools, with citation read-back through `FolderReader` and `count_citations`.
  Permissions are restored in a `finally`.
- **Corpus and rules.** The folder and the 58 cases are S7-T1's (`fixtures/local-context/cases.json`, frozen by
  `case-digests.json`); the split and the seven seen cases are S7-T2's (`SEEN_HELD_OUT`, `mark_seen`; LCS :375-381). The script
  takes the cases with `split == "tuning"` after `mark_seen`: the 37 marked tuning and the seven seen, 44, as LCS says. The
  repository's rules allow scoring the tuning part in the open (LCS :357-366); the held-out part is published as three counts
  only. The script does not touch that part (section 4).
- **What it reproduces.** At 4,096 and 6,000 its complete counts equal the committed baseline's tuning `answered` (17/38 and
  23/38 as asked), its forbidden count the baseline's `forbidden_4096` and `forbidden_6000` (6 and 6), its
  negatives-with-passages the baseline's `false_support` (1 and 1). Most of its table restates S7-T2's published baseline (LCS
  :469-472); the new figures are the 2,048 column, the byte totals and the two other arms.

## 2. The runs on this Mac

The command of the document's "Run it", with the scratch and report paths moved under `<scratch>/`, twice: exit 0 both times,
about 4.3 s each, peak resident 57 MB. The two reports are byte-identical, and every figure in the document's table and in the
description is the same as on the author's Linux run. No figure differs between the platforms. The binary's sha256 differs, as
any two platforms' do; the document does not give the Linux one, so that line cannot be compared (finding 7).

The refusal: a folder holding one file gives exit 1 with `evidence pack replay: --scratch must be empty or absent`, nothing on
standard output, and the file unchanged (same sha256, size and mtime). The check runs before the `try`, so nothing is written
and no permission is restored on an unrelated folder.

## 3. The new tests, and planted faults

`python3 -m unittest tests.test_evidence_pack_replay -v`: 6 tests, OK. The document's own command (`discover -s tests -p
test_evidence_pack_replay.py`): 6, OK. All six test `pack`, `measure` and `summarize` on hand-made passages; **none calls
`replay()` or `main()`**, and none needs `searchd` or the corpus.

Each fault was planted alone in a detached worktree under `<scratch>/` and the six tests run:

| Plant | Tests that fail |
| --- | --- |
| Backfill budget off by one (`remaining = budget + 1`) | `test_bytes_and_scan_newline`, `test_paired_report_counts_gain_and_new_forbidden_independently` |
| Prefix budget off by one (`within_budget(units, budget + 1)`) | the same two |
| Backfill order reversed (`reversed(units)`) | `test_prefix_stops_and_backfill_keeps_order_and_citations`, `test_exact_duplicates_…`, `test_bytes_and_scan_newline` |
| Dedup key is the text alone | `test_exact_duplicates_do_not_spend_budget_but_other_citations_remain` |
| Dedup key is path and text (locator ignored) | the same one |
| Citation validity always true (`invalid += 0`) | **none** (a gap) |
| A case cited with a forbidden path counts as complete (`… or cited_forbidden(case, units)`) | `test_paired_report_counts_gain_and_new_forbidden_independently` |
| A case with any must-not-cite path counts as complete (`… or bool(case["must_not_cite"])`) | **none** (a gap) |
| Forbidden support ignores `must_not_cite` (not-filterable only) | `test_paired_report_counts_gain_and_new_forbidden_independently` |
| Held-out cases sent instead of tuning (`split != "tuning"`) | **none** (a gap) |
| Every case sent, held-out included (split filter removed) | **none** (a gap) |

The packing rules are well pinned. The guarantees the document leans on, that nothing held out is sent and that an invalid
citation makes the run fail, have no test (finding 4). The held-out plants were not run against the engine, so that no
held-out outcome would be seen.

## 4. The method, judged

**What the three policies are, as built.** *Prefix* is the scorer's `within_budget`: passages in rank order until the next
would pass the budget, then stop. *Backfill* skips a passage that does not fit and keeps going in rank order, so a later,
smaller passage can enter. *Dedup + backfill* is backfill that also skips a passage whose `(path, start_line, end_line, line,
text, truncated)` equals one already taken; the same text at another place is kept. None trims, reorders or merges a passage.
This is the first definition of a packing arm in the repository's orbit. The #29 review's first High finding was that
"compact pack" was undefined. It is now defined, but by this pull request's own document (:38-42) and code, not by #29's
proposal, which still does not define it. Whether these arms are the "compact packing" #29 meant is not said.

**Bytes.** Counted as the scorer counts them: the UTF-8 length of each passage's `content`, a scan hit's line plus one byte
for its newline (LCS :319-321). This is not "the engine's own budget": the engine has none, `top_k` is its only size control
(`docs/measured-baseline.md` :556). The document does not claim otherwise.

**"Complete evidence" and "required part".** Not the repository's gate as such, but composed from its functions:
complete = every part held by some alternative (`part_held`), which is the scorer's `answered`. Applied to the same answers,
the scorer's `score_case` and the script's `measure` agree on every case at 4,096 and 6,000 on both surfaces (answered 17 and
23, forbidden 6 and 6, not-filterable cited 0). The differences that could matter elsewhere are finding 6.

**Fairness.** The same answer object (one request per case and surface, one index) is packed by all three policies at all
three budgets, so the arms differ only in packing. That is fair. It also bounds what packing can show here: of 32 and 38
answers, the top-10 passages exceed 2,048 bytes in 9, 4,096 in 6 and 6,000 in 5 per surface. Packing can change nothing in the
others.

**"Prefix at 4,096 keeps the 6,000 counts" is an artefact.** For every case that is complete at all, the shortest complete
prefix is at most **2,266 bytes** (largest `multi-source-06`, 2,266; next 2,234; the other 15 command-line cases at 679 bytes
or less). So any budget of 2,266 or more keeps 17 and 23. 4,096 is not singled out by these data, and the byte saving is what
any lower cap gives on the six answers that exceed it. The equality of 4,096 and 6,000 is already in the S7-T2 baseline in
every row (LCS :469-472) and is the #29 review's finding 5 ("the cap decides no case at 4,096 or 6,000"). The new 2,048 column
shows where the cap first binds: two `multi-source` cases.

**Backfill and dedup.** The passages backfill adds (9, 7 and 3 per surface at the three budgets) hold no required part and no
forbidden path. Dedup equals backfill in every cell because the 70 answers hold **no exact-citation duplicate, and no
repeated text at any locator**. "Dedup recovered nothing" is true only because it had nothing to act on; this workload cannot
test it (finding 2).

**Forbidden support beside complete.** Two of the six cases with forbidden support (`literal-01`, `multi-source-01`) are also
counted complete, at every budget on both surfaces. The document says to read both counters (:47-48). The scorer's `met`
would count neither.

**Not expressible.** 12 command-line cases (the six `one-file`, three `kind`, three `time-range`) and 6 on the tools (the
`kind` and `time-range` ones) are not sent. They stay in the 38 of the complete count (the document says so, :60-61, as the
baseline does). They are absent from the byte totals and the paired counts, which are over the 32 and 38 answered cases.
The document does not say what the byte totals are over (finding 7).

**Tuning only, proved by a trace.** A copy of the script under `<scratch>/` was run with a Python audit hook logging every file
opened and every process started, and with `serve_batch` wrapped to log each query. Files of the repository opened: only
`fixtures/local-context/cases.json` and the `searchd` binary (plus the bytecode of the four scripts imported). Not opened:
`case-digests.json`, anything under `docs/evidence/`, any other fixture. 70 queries were sent (32 direct, 38 through `serve`);
none is a held-out case's query, and none falls outside the tuning queries. No held-out id is among the 44 rows scored on
each surface. No network event. The held-out cases are read into memory with the rest of `cases.json` and dropped by the
filter before anything is sent, as in the existing scorer. "Not sent or scored" (:32) is exact; "not read" would not be.

## 5. The repository's checks, and CI

- `python3 -I scripts/check_no_home_paths.py`: no output, exit 0. `check_layers.py`: OK, exit 0 (it covers `zig/src` only; a
  Python script under `scripts/` is outside it by design, `docs/layers.md` :88-90). `check_requirements.py`: OK, exit 0.
- `check_test_counts.py` compares the Zig test steps with the layer checker's listing. It needs `--run` (a full `zig build
  test`), which was not run here to keep load off this machine. It counts no Python test, so the new test file needs no
  listing. No document lists Python test modules or counts that this file would have to join.
- `git grep -nP ' +$'` on the three files: nothing.
- **CI runs the new tests.** The `checks` job runs `python3 -m unittest discover -s tests -v` with `SEARCH_SIMPLI_NO_ZIG=1`;
  discovery finds `test_evidence_pack_replay.py`. The tests need neither `searchd` nor the corpus, so they run there, and in
  both native jobs, and do not skip. CI never runs `replay()`: no test does.
- **GitHub's checks on `8b3ae611`:** run 48292553898 (`checks`, event `pull_request`) completed with **success** at
  11:46 UTC, all four jobs (`checks`, `unicode-13-goldens`, `native-linux`, `native-linux-release`) successful, read
  without signing in. Step logs were not read.

## 6. Claims about this repository

- "Changes no Zig behavior or frozen fixtures": true (diff). "Uses the existing S7-T2 tuning rules (44 cases, including seven
  previously seen)": true (LCS :375-381). "Prefix: existing scorer rule": true (`within_budget`). "A scan hit includes one
  byte for its newline, as in the existing scorer": true (`scan_units`). "Direct CLI and indexed tool protocol via `serve`,
  not an MCP transport run": true, and better worded than #29's "CLI and MCP" (#29 review finding 9).
- "The Python driver uses the repo's existing standard-library scorer": mostly (finding 6).
- "Check every retrieved citation against the fixture": the citations are read back from the generated folder, not a
  fixture (wording).
- "Known forbidden paths": in the report it is `must_not_cite` **or** a not-filterable file in a time-bound case. The
  document does not say the second is included. On this run no time-bound case is expressible, so it adds nothing.
- The run command: works as written, with Zig 0.16.0; the report and scratch paths are under `/tmp`, which this review
  replaced with its own scratch.
- "This is the retrieval-only first slice of the S7-T5 answer-replay proposal": #29 is unmerged and unapproved; the plan's
  S7-T5 is a capability draft, documents only (plan :125). See section 8.

## 7. Hygiene

- Standard library only; no network (trace); no model call; no cache.
- No home path, machine or user name in the three files. The only names are invented (`first.md`, `decoy.md`, `answer.md`,
  …) and the repository's own GitHub URL.
- Writes only inside `--scratch` (and Python's own bytecode cache). The report goes to standard output.
- Size and style: 170 lines against 1,163 for `local_context_score.py`; it reuses rather than copies. Its module docstring
  is two lines where its neighbours give usage and output; `--help` prints the two lines. Errors raised by the scorer as
  `SystemExit` (a failed `apply`, a file scope that is not exact) pass through `main`'s handler untouched, which still exits
  non-zero.
- Place: `docs/evidence-pack-replay.md` sits at the root of `docs/` and nothing links to it: not `docs/README.md`, the plan or
  LCS. The results it states have no evidence file under `docs/evidence/` and no task file, unlike S7-T2 to S7-T4; the
  Linux binary's hash is not recorded. Commit author is the maintainer's account with no `Co-Authored-By` line, as on #27 to
  #29.
- It claims more than it measured in one place: the recommendation (findings 1 and 3).

## 8. Whose decision

- **What #29 left to the maintainer** (its review, "For the owner"): whether a model-answer replay belongs in the evaluation
  at all (recommended: later, descriptive, gating nothing); local pinned weights or a hosted model, and who pays; whether an
  engine capability's acceptance may rest on model tokens or answers (recommended: no); D8, a held-out set written fresh
  before any task whose merge rests on a held-out gain.
- **What this pull request decides by being merged:** three things the #29 review left to the orchestrator: that a 2,048
  cell is reported, what a packing arm is (two arms, now in code), and where replay tooling lives (`scripts/`, a document at
  the root of `docs/`). Those are the orchestrator's to accept, and the tooling itself does nothing the maintainer must
  approve: no behaviour, no default, no gate.
- **What its text pre-empts.** "Next, use a held-out set and a pinned model to compare correct answers with valid support,
  qualified abstentions and actual prompt tokens" (:54-55), and "a candidate for a pinned-model replay" (:73-74). As merged
  prose these state the maintainer's open questions as the next step, and name a budget for that step that the data do not
  single out. "A tuning result cannot approve a new default" (:53) and "not changing the runtime default" (:74-75) are right,
  and nothing in the repository's code or plan changes.
- **Standing alone.** Its only link to #29 is the pull request's URL; it links to no file that exists only on #29's branch,
  imports nothing from it and runs without it. If #29 is never merged, the first paragraph's framing is all that is lost.

## Findings

1. **Medium: the recommendation is not supported by the data it cites** (document :70-75; description "Outcomes"). Every case
   complete at 6,000 is complete within its first 2,266 bytes, so any cap from 2,266 up keeps 17 and 23. That 4,096 equals
   6,000 is already in the S7-T2 baseline in every row (LCS :469-472) and in the #29 review (finding 5). The 24.7 % and 23.3 %
   are what any lower cap saves on the six answers per surface that exceed 4,096. Nothing here favours 4,096 over 2,300 or
   6,000. Before merge: say this in the document, and give the 2,266 figure, or drop the recommendation.
2. **Medium: the dedup arm was never exercised** (document :42, :68-69). The 70 answers contain no exact-citation duplicate and
   no repeated text at any locator, so dedup + backfill equals backfill in every cell by construction. "Recovered nothing" is
   vacuous for it. Before merge: one sentence saying so. Testing dedup needs a workload with repeats (the 181's stale copies, or
   S6-T27's several passages per file).
3. **Medium: its next step is the maintainer's open question, stated as settled** (document :3-5, :52-56, :73-74). It calls
   itself the first slice of #29's answer replay and names a held-out set, a pinned model and prompt tokens as next. #29 is
   open, and whether a model replay belongs in the plan, which model, who pays, whether tokens may gate, and D8 are all with
   the maintainer. Before merge: frame it as a retrieval-only measurement on the tuning cases that stands by itself, and make
   any model step conditional on his answers.
4. **Medium: no test runs `replay()`, so its two safety properties are untested.** Planted faults that send held-out cases
   (two variants) or make every citation valid pass all six tests, as does counting every case with a must-not-cite path as
   complete. A follow-up: an end-to-end test like `test_local_context_score`'s (skipped on `SEARCH_SIMPLI_NO_ZIG=1`, run in
   the native jobs with `SEARCHD_BINARY`) asserting the 44 tuning ids and nothing else, and a unit test of the exit status with
   a stubbed answer holding a bad citation.
5. **Low: the byte totals mix answers that need no packing.** Only 6 (4,096) and 5 (6,000) answers per surface exceed the cap.
   The aggregate saving is over 32 and 38 answers; the document does not give the per-answer count or the denominator.
6. **Low: `measure` is not quite the scorer's gate.** (a) The two normalization cases are scored byte-exact
   (`exact=True`), where the scorer's `answered` is NFC and the exact count is a second number (LCS :290-293). (b)
   `forbidden_support` folds `cited_not_filterable` into must-not-cite, which the scorer keeps apart; the document does not
   say so. (c) `negative_with_passages` is counted on the packed passages, where the scorer's `false_support` counts any
   passage returned; a negative whose first passage is larger than the budget would read as clean. None changes a number on
   this run (both normalization cases hold either way; no time-bound case is expressible; the one negative with passages is
   counted by both). `exact` passed to `cited_forbidden` is ignored by that function.
7. **Low: the record is thin.** The Linux run has no evidence file, no binary hash and no engine label in the report, so it
   cannot be compared with another platform's except by its counts. No index or plan links the document. "Against the
   fixture" (:44-45) means against the written folder.
8. **Low: commit metadata.** Agent-written, authored by the maintainer's account, no `Co-Authored-By` line (as #29 review
   finding 13).

### For the maintainer

Nothing in this pull request needs his decision to merge: it is a measurement script and a note, with no behaviour, default or
gate. What it touches that is his: the questions #29's review put to him (a model replay at all; local or hosted and who pays;
whether tokens may gate; D8) stay open. Finding 3's text change keeps the document from answering them for him. The
orchestrator's: whether to accept the two packing arms and the 2,048 cell as the repository's definitions, where this
document is linked from, and whether the before-merge text changes (findings 1 to 3) are made in the merge.

### Not checked

- The Linux x86-64 run itself; only that macOS arm64 gives the same figures.
- `python3 -I scripts/check_test_counts.py --run` (a full `zig build test`), not run to keep load off this machine; the pull
  request changes no Zig.
- The full `python3 -m unittest discover -s tests` suite on this Mac; only the three modules above.
- The step logs of run 48292553898 (job and step conclusions only).
- The existing scorer run end to end on this build; its `score_case` was applied to the replay's own answers instead, and its
  test module's end-to-end test passed with `SEARCHD_BINARY` set.
- The held-out plants against the engine (deliberately not run).
- Which modules the author's "targeted suite" was; the three above give 68 and one skip.
