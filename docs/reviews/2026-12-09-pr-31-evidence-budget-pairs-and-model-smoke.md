**Result: do not merge** as one change: the per-case budget comparison and its unit test could go in with follow-ups (after S6-T40, see section 5), but the model smoke should not go in before the maintainer answers pull request 29's open questions.

# Review of pull request #31: paired evidence budgets and a local-model smoke (9 Dec 2026)

**What was reviewed.** Commit `feffce02` (one commit on `main` at `1b6d86d0`), checked out on branch `verify/pr-31`:
five files, +358/−7 ([docs/evidence-pack-replay.md](../evidence-pack-replay.md), +54; `scripts/evidence_model_smoke.py`, new,
166; `scripts/evidence_pack_replay.py`, +41; `tests/test_evidence_model_smoke.py`, new, 54; `tests/test_evidence_pack_replay.py`,
+50). Read against [the review of #30](2026-12-09-pr-30-offline-evidence-pack-replay.md), the note as corrected at #30's merge
(`1b6d86d0`), the review of #29 (branch `verify/pr-29`, "For the owner"), the S7 plan (D1 to D10 and the baseline section's last
bullet), `docs/process/ROLES.md`, [local-context-score](../local-context-score.md) (LCS, the held-out rule) and the parallel task
S6-T40 (branch `task/S6-T40`). Everything below was run on macOS arm64, Python 3.9.6, Zig 0.16.0, `searchd` built ReleaseFast in
the pull request's worktree (sha256 `273e3fdb…fac6b63`). Nothing was downloaded; no model or model server was run. Written by an
independent reviewer agent (Opus 5.5) at the orchestrator's request; nothing in the pull request was changed.

**The pull request in three sentences.** It adds to the replay report (schema `evidence-pack-replay-v2`) a `paired_prefix` block
that packs each tuning answer at 6,000 and 4,096 bytes and counts lost required parts, complete cases lost, forbidden support
dropped or added, known-incomplete cases and those without any coverage disclosure, with a list of changed tuning ids; and a
stubbed unit test of `main()` for the #30 review's two safety properties. It adds a separate script that checks a GGUF's
SHA-256, starts a user-supplied `llama-server` on loopback, sends six invented English/Tamil requests at both budgets, and grades
exact values, citations and abstentions. The note gains a section with a Linux replay run and one CPU smoke run of
Qwen2.5-0.5B-Instruct through llama.cpp.

**Why not as one.** The replay part reproduces here byte for byte, sends only tuning cases, and publishes no held-out
information; its figures are right but, by construction, say nothing the #30 report did not (finding 5). The model smoke is a
different thing: it brings a named model, a model server and model-run instructions into the repository and its note, which is
the maintainer's open question 1 and 2 of the #29 review, and which the corrections made at #30's merge took out of the note
(finding 1). Its grading also rewards a wrong behaviour at the smaller budget (finding 3). The two parts separate cleanly
(section 8). Separately, the safety tests overlap S6-T40, which pins the same guarantees better, and the two conflict as text
(finding 2). GitHub's checks are red on a timing test this change does not touch (finding 9).

## The claims, checked

| # | Claim (document or description) | Result | This review's figure |
| --- | --- | --- | --- |
| 1 | Two replay reports byte-identical | confirmed on macOS arm64 | two runs into two empty folders: `cmp` equal, sha256 `16f685f2…1f240`; exit 0, 4.5 and 4.4 s, peak resident 57 MB |
| 2 | Engine `c71d54bd` | confirmed as equivalent | `git diff c71d54bd feffce02 -- zig` is empty: the head builds the same engine |
| 3 | Linux x86-64, Zig 0.16.0 ReleaseFast | not checked | macOS arm64 gives every count the same |
| 4 | 44 tuning cases; 32 direct and 38 indexed paired requests (70) | confirmed | `paired_cases` 32 / 38; `tuning_cases` 44 / 44 |
| 5 | The smaller prefix lost zero required parts | confirmed; implied by the #30 table (finding 5) | `lost_required_parts` 0 / 0; retained 21 / 27 |
| 6 | Changed no forbidden-support case | confirmed; "added" cannot happen (finding 5) | dropped 0 / 0, added 0 / 0; `changed_cases` empty on both surfaces |
| 7 | Both surfaces disclosed something on all 25 expressible known-incomplete cases | confirmed, but 20 of the 25 on the tool surface rest on the generic `truncated` flag alone (finding 6) | `cases_with_known_incomplete_coverage` 25 / 25, `cases_without_incomplete_disclosure` 0 / 0 |
| 8 | All 271 citations read back | confirmed | 132 + 139, `citations_invalid` 0 / 0 |
| 9 | Report holds aggregates and ids of public tuning cases only, never passage text | confirmed | `changed_cases` entries hold an id, counts and booleans; rows are tuning only; held-out audit (section 4) |
| 10 | "Tests exercise the replay entry point with a blind held-out case and a planted invalid citation" | confirmed, as a stubbed unit test | one test calls `main()` with a three-case synthetic fixture; no test runs the real `searchd` (finding 2) |
| 11 | Pins the #30 review's open safety checks | partly | the four #30 plants now fail a test (section 3); not end to end, and the invalid-citation check has no valid control (finding 2) |
| 12 | Six invented English/Tamil requests outside the frozen suites | confirmed | three questions per language over the same two passages; the strings occur nowhere else in the tree |
| 13 | The script verifies the GGUF SHA-256 before use | confirmed by reading and by the refusal run | a wrong file: exit 2, "model bytes do not match the pinned GGUF", before the server path is resolved or the log is created; no test pins it (finding 4) |
| 14 | Launches the supplied server on loopback only; records the executable digest | confirmed by reading | `--host 127.0.0.1`; the server's sha256 is computed after the run and printed, never compared with an expected value (finding 4) |
| 15 | Records the server's actual `usage.prompt_tokens` | confirmed by reading | a missing or non-positive count raises; a missing `usage` key raises `KeyError`, not the stated `ValueError` |
| 16 | Smoke: 585 English and 1,431 Tamil prompt tokens saved; one exact value lost in English; no grounded answer or correct abstention | **not reproduced here** (no model, by rule) | the table's arithmetic holds: 2,707 − 2,122 = 585; 6,152 − 4,721 = 1,431 |
| 17 | llama.cpp b12977, the pinned Hugging Face revision, the GGUF's digest | not checkable here | no network beyond two reads of GitHub's API |
| 18 | Twelve targeted tests pass | confirmed | 12, OK, with and without `SEARCH_SIMPLI_NO_ZIG=1` |
| 19 | No model dependency in CI | confirmed | the smoke's tests patch `request`; no test calls `main()` of the smoke or starts a process; CI's `checks` job passed |
| 20 | No model or download needed for default tests | confirmed | the script fetches nothing at all, in any mode (section 2) |

## 1. The five files, and what they rest on

- **`paired_prefix`** (+36 lines). For every expressible answer without an error it packs the same `answer["units"]` with
  `pack(..., "prefix")` at 6,000 and at 4,096 and applies `measure` to each. Coverage is read from the case (`coverage.files`
  non-empty = known incomplete) and from the same answer's `reported` (counts, paths or the tool's unreasoned flag = disclosed).
  It is added to each surface's block; the schema becomes `-v2`; nothing else in the report changes.
- **The comparison is fair.** One retrieval per case and surface, packed twice; the arms differ only in the cap. The coverage
  counters do not depend on the cap at all: they are a property of the search, placed inside the paired block.
- **`evidence_model_smoke.py`.** `fixtures()` builds two passages per language (`A` padded to at least 3,650 bytes, `B` to at least
  1,100) so that 4,096 admits `A` only and 6,000 admits both. Three questions per language: the value in `A`, the value in `B`, and
  a day that is in neither, labelled `INCOMPLETE`; the first two are labelled `COMPLETE`. `payload()` sends a system prompt asking
  for a JSON object and a user message with the coverage label, the question and the admitted passages as `[A]`, `[B]`.
  `grade()`, `run()` and `main()` are described in section 6.
- **Tests.** The replay module gains two tests (the paired block on one synthetic case; `main()` with stubs) and its `case()` helper
  gains `"files": []`. The smoke module has four tests on `fixtures`, `pack`, `payload`, `grade` and `run` with a patched `request`.

## 2. The runs on this Mac

**Replay.** The note's command, with scratch and report under `<scratch>/`, twice: exit 0, byte-identical reports (claim 1).
Every replay figure of the note and the description is the same here. The `budgets` block is unchanged from #30 (15 / 17 / 17
and 21 / 23 / 23 complete at 2,048 / 4,096 / 6,000).

**Tests.** `python3 -m unittest tests.test_evidence_pack_replay tests.test_evidence_model_smoke -v`: 12, OK, 0.003 s; the same
with `SEARCH_SIMPLI_NO_ZIG=1`: 12, OK. The note's own command for the replay module: 8, OK.

**The model smoke, what it would do.** It downloads nothing and names no URL in code. It reads the file given as `--model` and
compares its SHA-256 with the constant `74a4da8c…d7a9db` **before** anything else happens; on a mismatch it exits 2. Only then
does it resolve `--server` (any executable the user names; not pinned, its digest printed after the run), pick a free loopback port
by binding port 0 and closing it, create `--log` exclusively (`"xb"`: an existing file is refused with a traceback), and start
`<server> --host 127.0.0.1 --port <p> --alias qwen2.5-0.5b-instruct-q4_k_m-74a4da8cfdbc --model <path> --ctx-size 8192
--parallel 1 --threads 4 --n-gpu-layers 0`, with the server's output going to the log. It polls `/health` for up to 60 s, sends
twelve `POST /v1/chat/completions` (temperature 0, seed 7, 96 tokens at most), rejects a reply whose `model` is not the alias,
terminates the server, and prints a JSON report (`evidence-model-smoke-v1`: model and server digests, twelve rows) to standard
output. It writes only the log file. The download is left to the reader, from the two links in the note (Hugging Face, pinned to a
revision; a GitHub release tag).

**Run here without a model:** no arguments, exit 2 with argparse's usage; a 12-byte stand-in for the model, exit 2 with "model
bytes do not match the pinned GGUF", and no log file created. `--help` prints the module's one-line docstring. Nothing in the
default test run or CI can start a process or reach the network: the tests patch `request`, and the smoke's `main()` is called by
no test.

## 3. The new tests, and planted faults

Each fault was planted alone in a detached worktree under `<scratch>/`, then the pull request's twelve tests ran with
`SEARCH_SIMPLI_NO_ZIG=1`; S6-T40's test file (copied in, untracked) ran beside them in the same tree, its end-to-end class skipped
by the same variable, so no engine ran and no held-out outcome could exist. `git checkout -- .` between plants; the worktree was
removed at the end. Output shows test names only.

| Plant | #31's tests that fail | S6-T40's tests that fail |
| --- | --- | --- |
| NONE | none (12 OK) | none (16 OK, 4 skipped) |
| **#30's four** | | |
| Citation validity always true (`invalid += 0`) | `test_replay_never_sends_blind_cases_and_refuses_invalid_citations` | `test_a_citation_that_does_not_match_the_file_is_invalid_and_fails_the_run` (4 subcases) |
| A case with any must-not-cite path counts complete | `test_paired_prefix_reports_a_lost_part_and_dropped_forbidden_case` (incidentally: its one case has a forbidden path) | `test_a_case_with_a_must_not_cite_path_and_no_required_part_found_is_not_complete` |
| Held-out cases sent instead of tuning (`split != "tuning"`) | `test_replay_never_sends_blind_cases_…` | `test_only_tuning_cases_reach_the_engine_stubs` |
| Split filter removed (every case sent) | `test_replay_never_sends_blind_cases_…`, as an error: `StopIteration` from the stub's two-response iterator | `test_only_tuning_cases_reach_the_engine_stubs` |
| **Paired comparison** | | |
| P1 both arms packed at 6,000 | `test_paired_prefix_…` | none |
| P2 disclosure ignores the tool's `unreasoned` flag | **none** | none |
| P3 `changed_cases` lists only lost parts (forbidden or negative changes dropped) | **none** | none |
| P4 request errors counted as paired cases | **none** | none |
| **Model smoke** | | |
| S1 both arms of `run()` at 4,096 | **none** | none |
| S2 an abstention may carry citations | **none** | none |
| S3 extra citations accepted (`source in citations`) | **none** | none |
| S4 exact value compared trimmed and case-insensitive | **none** | none |
| S5 the GGUF checksum not checked (`if False:`) | **none** | none |
| S6 visibility ignored (a correct guess counts as supported) | `test_correct_guess_without_visible_evidence_is_not_grounded` | none |
| S7 coverage label always `COMPLETE` in the prompt | **none** | none |

P2 matters on the real run: with it planted, the tuning-only replay gives `cases_without_incomplete_disclosure` **20** on the tool
surface instead of 0 (direct unchanged at 0), and no test notices. The paired block's figures are pinned by no test that runs
the engine, in either branch.

## 4. The method, judged

**Held-out rule.** A script read the fixture's 14 blind held-out cases (the 21 marked minus the seven seen) and searched the five
changed files and both reports for each one's id, query, question and expected text: **0 matches**. Every id the reports list
(none, on this run) would be a tuning id: `paired_prefix` runs over `rows`, which hold only the cases `replay()` kept after
`mark_seen` and the split filter. The new replay test names one real id, `SEEN_HELD_OUT[0]`, by reference: a seen case that LCS
publishes with the tuning cases, so not blind; its other ids (`demo-tuning`, `demo-blind`) are invented. Nothing held out appears
in code, tests, note or reports.

**Smoke fixtures.** Invented (access codes `COPPER-72`, `MAPLE-35` in an invented building's notes) and separate: the strings
occur only in the new script and its test. They are not drawn from the 58 cases, the 181, or any frozen fixture.

**Fairness of the smoke's pairs.** Same question, passages, order, label and template at both budgets; order of the two calls
alternates by case. Fair, but by design the fixture places the boundary so that 4,096 must lose `B`: the token saving and the lost
value are built in, not measured. The note says so ("diagnoses the pipeline").

**The words against the code.**

- *Exact value* ("Correct raw values"): `answer_correct` = the parsed `answer` string equals the expected string byte for byte,
  whether or not the passage holding it was in the pack. Matches the note. Not pinned (S4).
- *Citation support* ("grounded answer"): the answer is exact **and** `citations == [source]` **and** the source passage was in the
  pack. Exactly one citation, spelled exactly `A` or `B`. Matches "a correct value with a valid citation". Extra citations are
  refused by code but not pinned (S3).
- *Qualified abstention*: `abstention_correct` = the case is not supported by the pack, the answer is `INCOMPLETE` when the case's
  label is `INCOMPLETE`, otherwise `ABSTAIN`, and no citation. This is label-echo: the model is told the label in the prompt.
  For the tail question at 4,096 the label is `COMPLETE` while the packer has dropped the passage that holds the answer, so the
  graded-correct reply is `ABSTAIN` ("complete coverage, not there"), which is false (finding 3).
- *Grounded 0, abstention 0*: the twelve rows (`format_valid` among them) are not published, so the reader cannot tell a model
  that answers wrongly from one whose JSON was fenced or whose citation read `[A]` (finding 7).

**What the paired block can show (finding 5).** `within_budget` keeps the longest fitting prefix, so the 4,096 pack is always a
prefix of the 6,000 pack; `part_held`, `cited_forbidden` and `negative_with_passages` can only grow with more passages. Hence
`forbidden_support_added` and any "gained" count are 0 by construction, and "lost zero parts" and "changed no forbidden-support
case" follow from the #30 table's equal aggregates (21 / 21, 27 / 27 parts; 6 / 6 forbidden). The ids list adds information only
when the aggregates differ. The coverage counters are not a pairing; on the tool surface 20 of the 25 "disclosures" are the
`truncated` flag alone (P2), which the note calls "a generic incomplete flag" but does not count; on the direct surface the counts
are whole-folder counts that `search` prints for any request. Nothing counts disclosure on the cases known to be complete (false
alarms), which the scorer does count (`false_alarm`).

**4,096.** The new text does not recommend 4,096, but the report names it `"candidate_bytes": 4096` against
`"baseline_bytes": 6000`, and the new section restates "lost zero parts" without the 2,266-byte bound the note gives in
the section above (:83: any cap from 2,266 up keeps every case complete).

## 5. Against S6-T40 (the parallel task)

`git diff 1b6d86d0 origin/task/S6-T40 -- tests scripts`: S6-T40 adds to the same test file a stub class driving `main()` on the
**real** fixture and the real generated corpus (six tests) and an end-to-end class against the real `searchd` (four tests,
skipped on `SEARCH_SIMPLI_NO_ZIG=1`). It changes no script.

| | #31 | S6-T40 |
| --- | --- | --- |
| What is observed | calls to `score.ask` and `score.tool_call` (mocks) on a three-case synthetic fixture | stubbed `ask`/`answer_from_tool` on the 58-case fixture; end to end, every case id passed to the real `ask` and `tool_call` **and every string handed to `searchd`** (`run` arguments, `serve_batch` parameters), compared with the queries of cases outside the tuning split, by id |
| Only tuning sent | ids asked equal `[demo-tuning, SEEN_HELD_OUT[0]]` | sent ids ⊆ the 44; none twice; sent + not expressible = 44; no non-tuning query left the script |
| Invalid citation fails | yes, but every citation in the test is invalid (the folder is never written), so a fault that made every citation invalid would pass | wrong text and wrong locator, each surface, counted and exit 1; plus a **valid** citation counted valid with exit 0 |
| Request error fails | no | yes, each surface |
| Scratch refusal | no | yes, folder and existing file, nothing written, no engine call |
| Real engine | no | yes (native jobs, `SEARCHD_BINARY`) |
| Paired block | one unit test | nothing (written before it) |

S6-T40 pins both guarantees better: it observes what actually leaves the script, on the real fixture, against the real engine,
with positive controls. #31's `test_replay_never_sends_blind_cases_…` adds one thing S6-T40 lacks, fixture independence (an
invented blind case), and nothing that S6-T40's tests do not already catch in the plants above.

**Where they conflict as text** (`git merge-tree --write-tree feffce02 origin/task/S6-T40`): two files. In the test file only the
import block (#31's `SimpleNamespace`, `patch`, `redirect_stdout` against S6-T40's `contextlib`, `os`, `shutil`, `subprocess`,
`mock`); the test bodies merge. In the note, #31 deletes the "Open after the merge" paragraph and adds "Tests exercise the replay
entry point…", while S6-T40 replaces the same paragraph with its "Tests (S6-T40, …)" paragraph. #31 leaves the plan's "Owed: a
test that runs `replay()` end to end" in place; S6-T40 updates it.

**Simplest way to keep the better of both:** merge S6-T40 first (filed for exactly this, with its own plants); then take from
#31 only `paired_prefix`, the `case()` helper's `"files": []` and `test_paired_prefix_…`, resolving the import block as the union;
drop `test_replay_never_sends_blind_cases_…` or keep it only with a valid-citation control; take S6-T40's paragraph in the note
and drop #31's sentence about tests. One more assertion in S6-T40's end-to-end test (the paired block: 0 lost, 0 / 0 without
disclosure) would catch P2.

## 6. The model script, read line by line

- **Pinned:** the GGUF by SHA-256, checked before use (claim 13). **Not pinned:** the server executable (claim 14), its version
  (b12977 is named in the note, checked nowhere), the chat template the server applies, the tokenizer behind `prompt_tokens`.
- **Order of checks:** hash, then `resolve(strict=True)` of the server (a missing path is an uncaught `FileNotFoundError`), then the
  port (bound, closed, handed to the server: another process may take it first), then the log. The model is hashed through
  `args.model` and loaded through `args.model.resolve()`: the same file unless it is replaced in between.
- **Startup:** 120 polls of 0.5 s; a non-JSON `/health` body would raise outside the `except OSError`. Teardown terminates, waits
  10 s, kills. Sound.
- **`run()`:** a reply's content that is not JSON becomes `output = None` (graded format-invalid); `KeyError`/`IndexError` on a
  malformed reply are not caught. The two arms are not checked to differ (S1).
- **No test of `main()`:** the checksum refusal (S5) and the process handling are pinned by nothing.

## 7. The repository's checks, and CI

- `python3 -I scripts/check_no_home_paths.py`: exit 0, no output. `check_layers.py`: OK, exit 0 (Zig only). `check_requirements.py`:
  OK, exit 0. `git grep -nP ' +$'` on the five files at `feffce02`: nothing (exit 1).
- **GitHub's checks on `feffce02`** (run 48463493156, event `pull_request`), read without signing in: `checks` **success** (the
  whole Python suite with `SEARCH_SIMPLI_NO_ZIG=1`, so the twelve tests and the rest pass there), `unicode-13-goldens` success,
  `native-linux-release` success, **`native-linux` failure** at step 5, "Zig engine tests, each step's total against the listing"
  (`check_test_counts.py --run -- -j2`, Debug), later steps skipped. The failure annotation names one test:
  `nfc_timing_test.test.NFC time grows linearly with the length of one line (S1-T16)` in `run test core`. It is a wall-clock test
  (best of three, 256 KB against 1 MB; growth must stay under 5.0 where linear is 4.0, and each marked line within twice the plain
  one plus 2 ms) running beside the other test steps under `-j2` on a shared runner. The pull request changes no Zig, and the
  same engine passed the ReleaseFast job.
- **Reproduced locally?** No. `zig test src/core/nfc_timing_test.zig --test-filter 'NFC time grows linearly'` (Debug), twice:
  both tests pass, growth 3.95× and 3.87× / 3.85×. The step logs (which assertion failed, by how much) need a sign-in and were not
  read. The cause is a timing test's headroom on a loaded runner, not this change; a re-run is needed before any merge.
- The whole Python suite was not run here: CI's `checks` job ran it on this commit and passed. `check_test_counts.py --run` was not
  run (no Zig changed).

## 8. Claims about this repository, and whose decision

**Claims.**

- "Both use the same retrieved units and coverage envelope": true. "Known incomplete searches … are counted separately, not
  inferred from trimmed passages": true. "It lists affected public tuning IDs": true (none on this run).
- "Tests exercise the replay entry point with a blind held-out case and a planted invalid citation": true for a stubbed `main()`;
  deleting "Open after the merge" implies finding 4 of #30 is closed, which it is not end to end, and the plan still says it is
  owed (finding 2).
- "Offline and tuning only. No model, runtime feature, or held-out run" (the replay script's new docstring): true of that script.
- "Six invented cases outside the frozen suites": true. "Each pair has the same question, retrieval order, coverage label and
  prompt template": true. "The fixture tests … a qualified incomplete answer": true as label-echo (section 4).
- "Use the official Qwen2.5-0.5B-Instruct Q4_K_M GGUF … and llama.cpp b12977": the links' targets, the digest and the release
  were not checkable here. The script checks the first, not the second.

**Whose decision.**

- **What it takes from the maintainer.** The #29 review left him four questions: whether a model-answer replay belongs in the
  evaluation at all; local or hosted, and who pays; whether tokens may gate; D8. Merging the smoke answers the first in practice
  (a model replay script, tests and instructions in the repository, now) and the second in part (local Qwen2.5 0.5B, pinned by
  digest, at no cost). It gates nothing and leaves D8 alone: the smoke uses invented cases, the replay tuning cases only. Nothing
  in D1 to D10 is otherwise touched (no Rust, no engine change, no held-out gain claimed).
- **What it undoes of #30's merge corrections.** "Stands by itself": still true of the first section; the new heading joins a
  model run to it. **"Plans no model step": undone** — the Limit paragraph (:56-61) still says a model step "is not planned by
  this document" and "model work stays outside it", while :112-142 tell the reader which model and server to fetch and how to run
  them, and report a run. The note now contradicts itself. "4,096 not singled out": kept in words, weakened by the report's
  `candidate_bytes` naming and by restating the no-loss result without the 2,266 bound.
- **A clean split?** Yes. `evidence_model_smoke.py` imports `pack` from the replay script, not the other way round; its test file
  is separate; the note's :112-142 stand apart from :96-110 (with the heading shortened). The replay part alone needs neither the
  model nor llama.cpp.

## 9. Hygiene

- No home path, machine or user name in the five files; `/tmp/simpli-model-server.log` and `/path/to/…` are placeholders. The only
  external names are the two links.
- Commit `feffce02`: authored by the maintainer's account, no `Co-Authored-By` line, as on #27 to #30.
- File modes: all 100644, the new script with a shebang, as `evidence_pack_replay.py` (59 of 60 files under `scripts/` are 100644).
- No new Python dependency (standard library: `argparse`, `hashlib`, `http.client`, `json`, `socket`, `subprocess`, `time`). A new
  **external** dependency for anyone who runs the smoke: a model file from Hugging Face and a llama.cpp server build. Licences,
  from the reviewer's knowledge and not checked online: Qwen2.5-0.5B-Instruct is published under Apache-2.0; llama.cpp is MIT.
  Nothing is vendored, fetched or redistributed by the repository.
- Note :28 is one line of 126 characters in a file wrapped near 78. The smoke's report is printed, not committed; no evidence
  file under `docs/evidence/` holds either run.

## Findings

1. **High: the model smoke takes the maintainer's open question and undoes a merge correction** (note :94, :112-142;
   `scripts/evidence_model_smoke.py`; its test). Whether a model replay belongs in the project, and with which model, are #29's
   open questions 1 and 2; #30 was merged only after its note was corrected to plan no model step, and that sentence still stands
   at :58-61 beside instructions for one. Before merge: drop the smoke from this pull request (the split is clean); if the
   maintainer wants it, it comes back as its own pull request after he answers.
2. **Medium: the safety tests duplicate and conflict with S6-T40, and overstate what they close** (tests; main's note :94-96 deleted,
   :102-103). S6-T40 observes the strings that reach `searchd`, runs end to end, and has valid-citation, request-error and
   scratch-refusal tests; #31's stubbed test has none of those, and its invalid-citation check cannot tell "always invalid" from
   correct. The two branches conflict in the import block and the note's paragraph; the plan's "Owed" line is left stale. Before
   merge: merge S6-T40 first and rebase as section 5 says.
3. **Medium: the smoke scores a false "complete, not found" as a correct abstention** (`grade`, `fixtures`). At 4,096 the tail
   question keeps the label `COMPLETE` although the packer dropped the passage holding the answer; the prompt then instructs
   `ABSTAIN`, and `grade` counts it correct. A pack that drops passages should be disclosed to the model (the scorer already has a
   `budget_exhausted` word). Before any merge of the smoke: label a trimmed pack incomplete, and grade `INCOMPLETE` there.
4. **Medium: most of the smoke's scoring and its checksum are not pinned** (plants S1 to S5, S7). Comparing one budget with itself,
   abstentions with citations, extra citations, a loose exact-value match, the checksum removed and the label forced all pass
   every test; `main()` has no test. Before any merge of the smoke: tests for each, and a stubbed `main()` test of the checksum
   refusal.
5. **Low: the per-case pairing cannot show what it reports on this workload** (`paired_prefix`; note :96-110). Prefix packs are
   nested, so "added" counts are 0 by construction and "lost zero / changed none" follow from #30's equal aggregates. Before
   merge: one sentence saying so, the 2,266-byte bound beside it, and drop or rename `candidate_bytes`.
6. **Low: the disclosure counter is not a pairing and hides what disclosed** (note :108-110). On the tool surface 20 of 25
   rest on the generic `truncated` flag only (P2, uncaught by any test); direct-surface counts are whole-folder; no false-alarm
   count. Before merge: give the split (by reason / generic flag only) or move the counters out of `paired_prefix`; pin the figure
   in S6-T40's end-to-end test.
7. **Low: the smoke's figures have no record** (note :131-142). One run, rows unpublished (format validity, citations given),
   no evidence file, server digest not given, b12977 checked nowhere. "Never produced a grounded answer" cannot be told apart from
   a parsing artefact. For any later version: commit the JSON rows as evidence.
8. **Low: paired block's other counters unpinned** (plants P3, P4): `changed_cases` criteria and the skip of request errors.
   Follow-up: one unit test each.
9. **Low: GitHub's checks are red** (run 48463493156, `native-linux`, the S1-T16 NFC timing test), unrelated to this change and
   not reproduced locally. Before merge: a re-run green.
10. **Low: commit metadata.** Agent-written, authored by the maintainer's account, no `Co-Authored-By` line.

### For the maintainer

1. **A model replay in the project now?** (#29's question 1.) Options: (a) not now: #31 goes in without the smoke; (b) later, as
   its own pull request, optional and descriptive, gating nothing, after findings 3, 4 and 7 are fixed; (c) merge the smoke as it
   is. Recommendation: (a) now, (b) if you want it. A 0.5B model that gave no grounded answer in either language tells little
   about packing; the replay's span-based counts already measure what the engine controls.
2. **If a model is used: which, local or hosted, who pays?** (#29's question 2.) The pull request picks local Qwen2.5-0.5B,
   pinned by digest, free. Recommendation unchanged from #29's review: local weights pinned by digest until a budget and a payer
   are named; the size of the model is your call, and this one is too small to separate packing from model failure.
3. **Tokens as a gate?** (#29's question 3.) The pull request reports tokens and gates nothing. Recommendation: keep it so.
4. **D8.** Untouched by this pull request (tuning and invented cases only). Recommendation unchanged.

The orchestrator's, not the maintainer's: merging S6-T40 before any part of #31; whether the paired block (findings 5, 6) is worth
keeping at all on a workload where it is implied by the aggregates; the note's text changes; the CI re-run.

### Not checked

- The Linux x86-64 run itself; only that macOS arm64 gives the same replay figures.
- The model smoke's figures (no model, no server, by rule), the GGUF digest against Hugging Face, the pinned revision, whether
  llama.cpp release b12977 exists, and whether `llama-server` returns the alias in `model` (the script refuses any other).
- The licences of the model and of llama.cpp, online.
- The whole Python suite on this Mac (CI's `checks` job passed it on this commit); `check_test_counts.py --run`.
- The step logs of run 48463493156 (which assertion of the timing test failed, by how much).
- S6-T40's end-to-end class (skipped here by `SEARCH_SIMPLI_NO_ZIG=1`); the held-out plants were not run against the engine.
- The smoke's `main()` against a stand-in server (only its refusal paths were run).
