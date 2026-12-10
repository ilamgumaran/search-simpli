**Result: MAY MERGE WITH FOLLOW-UPS.** Before the merge: R1 (the note says the table's counts are pinned by the
end-to-end test; three of its columns are not; pin them or narrow the sentence). R2 to R7 may follow.

# Review of S6-T43: the budget comparison taken from pull request 31 (10 Dec 2026)

**What was reviewed.** Branch `task/S6-T43` at `9a0cc9ba` (four commits on `main` at `7cec7d9a`), in the worktree of branch
`verify/S6-T43-review1`: `scripts/evidence_pack_replay.py` (+42 / −2), `tests/test_evidence_pack_replay.py` (+108 / −2),
`docs/evidence-pack-replay.md` (a new section and one sentence), the plan's paragraph on pull request 31 (one sentence), the
task file. Read against [the review of pull request 31](2026-12-09-pr-31-evidence-budget-pairs-and-model-smoke.md), [the review
of pull request 30](2026-12-09-pr-30-offline-evidence-pack-replay.md) (its finding 4: the two safety properties),
[S6-T40](../tasks/S6-T40.md)'s rulings, `docs/process/ROLES.md`, and the pull request's own diff
(`git diff origin/main...origin/review/evidence-budget-pairs-and-model`, head `feffce02`, read only, never checked out).
Written by an independent reviewer agent (Opus 5.5). The validator's runs were not seen. Nothing was downloaded; no model of
any kind was run. Case ids only below.

**What was run.** macOS arm64, Zig 0.16.0, `zig build -Doptimize=ReleaseFast` in `zig/` (exit 0), then
`python3 -m unittest tests.test_evidence_pack_replay` with `SEARCHD_BINARY` naming that binary, through the gate: **26 tests,
OK, none skipped** (the end-to-end class ran against the real `searchd`). Three plants of my own in a detached worktree under
`<scratch>/` (NONE first: 26 OK), each alone, the same 26 tests with the engine; the worktree was removed with
`git worktree remove --force`. Everything else below is **by reading**.

| Plant (mine, each alone) | Tests that fail |
| --- | --- |
| NONE | none (26 OK) |
| P1 `changed_cases` loses its `lost or` term (a case that loses a part without changing completeness is not listed) | **none** |
| P2 `forbidden_support_dropped += old["forbidden_support"]` (every case forbidden at 6,000 counted as dropped) | **none** (on the real run the report would say 6 and 6 where the note says 0) |
| P3 the tuning guard moved after the skip of unanswered and errored rows | **none** |

## 1. Exactly what was to be taken, and nothing else?

**Yes.** Came over from the pull request: `paired_prefix` (name and place, `scripts/evidence_pack_replay.py:89-124`, called at
:179), the docstring line "Offline and tuning only" (:4), the schema name `-v2` (:185), the helper's `"files": []`
(`tests/test_evidence_pack_replay.py:32`) and the first test (:82-92). Changed: `baseline_bytes` / `candidate_bytes` become
`larger_bytes` / `smaller_bytes` (constants at :20); `complete_cases_lost` becomes four cells (:97-98, :109-111); the coverage
counters, `known_incomplete` and `retained_required_parts` are dropped; a tuning guard is added (:102-103); `changed_cases` also
lists a change of completeness and each entry carries both completeness values (:115-123); the first test no longer sets
`coverage.files` or `reported` and asserts the cell and the two sizes. Left: `scripts/evidence_model_smoke.py`, its test,
`test_replay_never_sends_blind_cases_…`, the pull request's imports and its note sections. A grep of the diff for model, smoke,
llama, gguf, qwen, download, hugging finds only the review's file name in two links, the plan's "(the model smoke was not)"
and the docstring's existing "No model": nothing names, runs or downloads a model. Credit is plain and fair: commit `792ef57b`
says "the design and the first test are that pull request's"; the note (:114-118) links the pull request and its review.

## 2. Each follow-up the review set for the comparison

- **Finding 5 (cannot show what it reports): done.** The note says the packs are nested and the two figures are zero
  whatever the data (:120-122), gives the 2,266-byte bound (:123-124), and `candidate_bytes` is gone. One sentence is wrong
  in its premise (R4).
- **Finding 6 (disclosure counters are not a pairing): done by taking the review's second option** (move them out); nothing
  remains to pin. The helper's `"files": []` is kept although nothing in the script reads `coverage.files` (`measure` reads
  only `not_filterable`, via `score.cited_not_filterable`). That is consistent enough: the ruling named it, and it makes the
  synthetic case the shape of a real fixture case (`score.unsearchable_parts` reads that key). Harmless; no finding.
- **Finding 8 (criteria and request errors unpinned): done** (:143-151, :153-158); the review's P3 and P4 now fail a test by
  the builder's table. Part of the criterion is still unpinned (R2).
- **The schema name.** `git grep` finds no reader of `evidence-pack-replay-v1` or `-v2` anywhere (no script, test, document
  or committed report; the report is printed, not committed). `-v1` never had a `paired_prefix` block, so the renamed fields
  break no reader of v1. The only collision is with the pull request's own `-v2`, a different shape under the same name (R6).

## 3. Is the comparison right?

- **Partition: yes.** :109-111 maps each of the four (complete at 6,000, complete at 4,096) pairs to one cell, and :106 counts
  the same rows; rows with no answer or an error are skipped (:104-105) before both. A case cannot error at one budget only:
  the error belongs to the one retrieval (`answer`), and both packs are cut from it (:107). Equal or swapped budgets cannot
  come from a caller: `LARGER, SMALLER = 6000, 4096` are constants, not parameters; swapping them would change the reported
  sizes, which the first test pins (:92).
- **`changed_cases`:** a case qualifies if it lost a part, changed completeness, forbidden support or "negative with
  passages" (:115-117). Each entry holds the id, the parts lost and three pairs of booleans (:118-123): ids plus that tuning
  case's two results, not ids only (R5; permitted for tuning cases, which are published with their results).
- **"Zero by construction": true.** `score.within_budget` (`scripts/local_context_score.py:265-274`) takes units in order and
  stops at the first that would cross the cap, so the 4,096 pack is a prefix of the 6,000 pack; `part_held`,
  `cited_forbidden`, `cited_not_filterable` (:277-279, :314-323) are "any unit", and `negative_with_passages` is "any unit",
  all monotone in the pack. Hence "only at the smaller" and "forbidden added" are 0 on real data, and the note says so
  plainly (:120-122).
- **What is concluded.** The note scopes the table as "tuning cases only" on one machine and engine (:128-129) and calls it a
  measurement, not a gate (:112-113); "At neither" is explained as every incomplete case, negatives and no-part cases
  included (:124-126). No sentence claims anything about the engine at large or about held-out cases. Two sentences are
  stronger than shown: ":122-123 'lost nothing' follows from the equal totals in the table above" (R4), and ":140-141 the
  counts are pinned by the end-to-end test" (R1). The plan's sentence (plan :363-365) is accurate; "none only at one of them"
  reads as a finding though half of it cannot be otherwise (R7).

## 4. The two safety properties

- **S6-T40's sixteen tests are unchanged.** The test file's diff removes two lines, both the `case()` helper (gaining
  `"split": "tuning"` and `"files": []`); no test body changes. 26 = 16 + 10 new.
- **Every path to `paired_prefix`:** one call, :179, on `rows` built at :160-168 from `cases`, which :133 filters to the tuning
  split after `mark_seen` (a seen case is published as tuning by ruling 37). A held-out case can reach it only if :133 is
  removed. Then the guard raises `ValueError` (:102-103), `main` catches it (:202-204) and prints only "evidence pack replay:
  only tuning cases may be compared" to standard error; no report is printed or written. The guard does **not** stop
  anything being sent: it runs after the surface's requests (:153-168). Sending is guarded by :133, which S6-T40's tests pin
  (the builder's plant 4). The guard also lets a non-tuning row with no answer or an error pass silently (P3; R3).
- **New output.** The end-to-end test (:416-432) asserts with fixed messages; its only `assertEqual` (:430) would print
  case ids, never text; it writes nothing beyond S6-T40's temporary directory, cleaned at class teardown. The unit tests use
  invented ids. The refusal test checks the message carries no path (:160-164). The report gains tuning ids and their
  booleans only.

## 5. The tests

- The builder's four plants each fail a named test (Report); the stubbed tests isolate the mapping from `pack` and `measure`
  (:94-99), which is the right way to test the "only at the smaller" cell, impossible with real packs: without it the
  fourth key of the mapping would never be exercised. The comment (:127) says so.
- **Gaps** (my plants): P1 and P2 pass all 26 tests, so the `lost` criterion of `changed_cases` and the "dropped" count are
  pinned by nothing, and the end-to-end test does not assert `lost_required_parts`, `forbidden_support_dropped` or
  `changed_cases == []`, three columns the note publishes (R1, R2). P3 passes (R3).
- `EXPECTED_CELLS`'s comment (:20) says "on the 44 tuning cases"; the cells cover the 32 and 38 paired cases (R5).

## 6. Does CI run the new tests?

**Yes, by reading.** `checks.yml:35-36` runs `discover -s tests` through `scripts/ci_unittest.py` with
`SEARCH_SIMPLI_NO_ZIG=1`: the ten unit tests run and the end-to-end class is skipped. `checks.yml:160-166` (native job) runs
the same discovery with `SEARCH_SIMPLI_NO_ZIG` and `SEARCHD_BINARY` unset, so the end-to-end class builds a Debug `searchd`
and runs; `checks.yml:294-300` runs it again against the ReleaseFast binary. `ci_unittest.py` passes the output through and
returns the command's status. Whether Linux gives `EXPECTED_CELLS` was not run here (pull request 31 reported a Linux run with
the same figures).

## 7. What to say on pull request 31

S6-T43 takes this pull request's per-case comparison of the 4,096 and 6,000 byte budgets (`paired_prefix` and its first
test; the design is credited to this pull request), rewritten against `main` after S6-T40, with the follow-ups of its review:
fields renamed `larger_bytes` / `smaller_bytes`, the coverage counters left out, four cells that partition the paired cases,
a tuning-only guard, tests for each cell and an end-to-end check; the figures (32 / 38 paired, 17 / 23 complete at both, none
lost) are the same as here. What remains in this pull request is the local-model smoke (`scripts/evidence_model_smoke.py`, its
test and the note's model section) and its own safety tests, which S6-T40 supersedes. The smoke waits on the maintainer's
answer to pull request 29's first two questions (a model replay in the project at all; which model, local or hosted, who
pays), and if wanted should come back as its own pull request with its review's findings 3, 4 and 7 fixed. The pull request
can then be closed, or kept open only for that question. Note that its report schema `evidence-pack-replay-v2` now names a
different shape on `main`.

## Findings

- **R1. Medium: the note's claim that its counts are pinned is not shown for three columns** (`docs/evidence-pack-replay.md`
  :136-141; `tests/test_evidence_pack_replay.py:416-432`). The end-to-end test pins the four cells, the paired count and
  "added" 0; parts lost, forbidden dropped and "changed ids: none" are asserted nowhere, and P2 (dropped would read 6 and 6 on
  the real run) passes every test. **Before merge:** add `lost_required_parts == 0`, `forbidden_support_dropped == 0` and
  `changed_cases == []` per surface to the end-to-end test, or narrow the sentence to "the four cells are pinned".
- **R2. Low: the `lost` criterion of `changed_cases` is unpinned** (script :115; P1). Closes with one stubbed case that
  loses a part and stays incomplete at both budgets (and one forbidden at both, which also closes P2 by unit test).
- **R3. Low: the guard's order is unpinned, and it runs after the requests** (script :101-105, :179; P3). Moving the check
  after the skip lets a non-tuning row with no answer or an error pass silently, and no test notices: the refusal test
  (:160-164) uses answered rows only. Defence in depth only (:133 is what keeps held-out cases from the engine). Closes by
  adding a non-tuning row whose answer is `None` to the refusal test.
- **R4. Low: "'lost nothing' follows from the equal totals in the table above"** (note :122-123). The table above
  (:68-71) gives complete cases only; equal complete counts do not imply that an incomplete case lost no part. The equal
  part totals are in the report's `budgets` block (21 and 27 at both caps, by pull request 31's review), not in the note.
  Closes by citing those totals.
- **R5. Low: "the ids of tuning cases"** (note :28, :111-112; test :20). `changed_cases` carries each tuning case's parts
  lost and three pairs of booleans; the comment's "44" is the tuning total, not the paired 32 / 38. Closes by wording.
- **R6. Low: two shapes named `evidence-pack-replay-v2`** (script :185; pull request 31's branch). No reader exists in the
  tree, so nothing breaks now. Closes with a line on pull request 31 (section 7) or, if its reports are ever kept, a new name.
- **R7. Low: the plan's "none only at one of them"** (plan :364-365) reads as measured on both sides; one side is zero by
  construction. Optional: "none only at the larger (the reverse cannot happen)".

## Not checked

- The whole Python suite (the builder's Report gives 984, OK; the validator reruns it). `check_no_home_paths`, `check_layers`,
  `check_requirements` on the builder's commits (only on this review's commit).
- Linux x86-64, and the Debug `searchd` the native CI job builds, against `EXPECTED_CELLS`.
- GitHub's checks on the branch (no network).
- The builder's four plants (taken from the Report; the validator reruns plants).
- Whether `score.ask` or `serve_batch` writes any query string into the scratch folder (out of this change's scope; the
  script filter keeps held-out cases from reaching them).
