**MAY MERGE WITH FOLLOW-UPS**: R1 to R11 must be corrected before the merge (each is a sentence to paste, below); R12 to R17 may follow. Question 7 says how to keep the sentences that `main` gains before this branch merges.

# Review of S6-T47: the front door, the process and "what is next"

Reviewer: Opus 5.5, 10 Dec 2026, on `verify/S6-T47-review1` made from `origin/task/S6-T47` at `1fa31506`.
`origin/main` was at `4befaf4c` (the merge base) when this review ran. This is a documents-only task: no build and no test
suite was run here. "By reading" marks what I read but did not run.

## What I ran

- `git diff origin/main HEAD`: 21 files, all `.md`; none of the files that rulings 5 and 6 reserve for other tasks is touched.
- My own sentence and link check of `PROJECT-STATE.md` (a script in a scratch folder outside the repository). It splits
  `main`'s line 3 at every ". " into 52 pieces and looks for each, whitespace-normalised, in the new file: **0 of 52
  missing**. The other 2,077 lines of the old file: 0 missing. Link targets: 208 link occurrences (155 distinct targets)
  in the old file and 212 in the new; **0 targets with fewer occurrences**. The text added beyond the old sentences is the
  preamble, the new line 3, the headings and the S6-T40 entry. Nothing else is new.
- Links and anchors in the 21 changed files (my own script, GitHub heading slugs, inline code left out): **905 relative
  links, 0 bad**. None points at a task file that exists only on a branch (S6-T41, S6-T43, S6-T44, S6-T46 and S6-T47 are
  named, not linked). The builder's one "bad" link, `docs/decisions/0007-a-profile-per-file.md` line 163, is
  `` `[text](url)` `` inside inline code in a table cell. That line is unchanged from `main` (it was line 161 there). Confirmed.
- `python3 -I scripts/check_no_home_paths.py`: no output, exit 0. `python3 scripts/check_layers.py`: OK (50 files,
  747 tests). `python3 scripts/check_requirements.py`: OK. `git diff --check origin/main HEAD`: clean.
- `python3 -I bindings/dart/search_simpli/tool/source_digest.py` (it takes no arguments) prints
  `702cbccc…f9df76e36cdae70fce6ad9f160`. That equals `native/SOURCE-SHA256`.
- `stat -f %z` on the committed natives: 2,055,552 (iOS framework binary), 2,094,840 (macOS), 2,104,928 (Android).
  `pubspec.yaml` is 0.13.8.
- `git merge-tree --write-tree` of this head with `origin/task/S6-T41`, `S6-T43`, `S6-T44` and `S6-T46`: all four are
  clean. A three-way `git merge-file` trial on copies of `PROJECT-STATE.md` and `03-next.md` used an invented next-merge
  sentence written the way the orchestrator writes it. Both files conflict (question 7).
- Not run: `scripts/check_test_counts.py`. Without `--run` it needs a saved log, and building one is outside this review.

## The twenty-one findings

| Finding | Result | File and line (this head) | Note |
| --- | --- | --- | --- |
| D1 | closed and true | `README.md` 7 | 12 tools in `contracts/tools/` and in `zig/src/interfaces/mcp.zig` `tools` (eleven read tools, plus `apply_changes` with `--allow-write`). |
| D2 | closed and true | `README.md` 120 to 127 | The sizes equal `stat` and the package is 0.13.8. They go stale when S6-T41 (0.13.9) merges (question 7). |
| D3 | closed, but a statement is false | `README.md` 131 to 147 | 7.3's figures and conditions are right. The update cost is dated 10 Dec, but it was measured 7 Dec (R5). The two read figures are not labelled with their build modes (R13). |
| D4 | closed and true; the audit was wrong | `README.md` 91 | Every command named is in `cli.zig`'s chain. `status` is a `list-files` parameter, not a command. |
| D5 | closed, but statements are false | `PROJECT-STATE.md` 3, 20, 26 | No sentence or link is lost. The S6-T40 entry is out of order (R2), the preamble points the wrong way (R3) and line 3 claims too much (R4). |
| D6 | closed, but a statement is false | `CONTRIBUTING.md` 111 to 121 | The workflow is described rightly. "The Dart steps in `658d03da`" is false (R6); there is also an omission (R15). |
| D7 | closed and true (one sentence thin) | `CONTRIBUTING.md` 130 to 146 | Matches `ROLES.md`'s rule of 6 Dec and the S7 plan's roles table. "A verifier who merged" is thin (R14). |
| D8 | closed, but thin | `docs/journey/03-next.md` 3 to 27, 291, 445 to 453 | The three rows moved byte for byte, and each is merged. The owner's list is incomplete (R9). The "Updated" date re-dates a July priority (R10). |
| D9 | closed, but a statement is false | `docs/README.md` 34 | The October plan's "its work was done as series S5 and S6" is false (R8). The other rows and formats are true by reading. |
| D10 | closed and true | `IMPROVEMENT-BOARD.md` 13 to 16 | |
| D11 | closed, but a figure is misplaced | `EXPERIMENTS.md` 979 | 4.44 was the figure *before* lexical v3 (R12). The rest is true by reading. |
| D12 | closed and true | `docs/journey/04-evolution.md` 234 to 250 | |
| D13 | closed and true | `docs/journey/README.md` 49 to 52 | |
| D25 | not closed (as ruling 5 says) | `bindings/dart/search_simpli/README.md` | It waits for S6-T41. |
| D31 | closed, but one statement is a decision | `docs/plans/2026-11-16-objective-plan.md` 63, 84 to 89, 239 to 241, 255 to 262 | H2 to H4 are true against the task files and `git log`. "The pause … is closed" has no source (R1). "Row" should be "block" (R17). |
| D32 | closed and true | `docs/plans/2026-11-22-text-search-implementation-spec.md` 3 to 9, 81 | S6-T27 "built and verified, not merged" is sourced by the S7 plan's D4. S6-T27's own State line still reads "filed" (that is another task's file). |
| D33 | closed and true (commits thin) | `docs/plans/2026-12-06-local-context-retrieval-plan.md` 121 to 123 | Only S7-T1 has a commit (R16). |
| D34 | closed and true | `docs/plans/folder-knowledge-plan.md` 3 | All eight S3 merges are dated 31 Oct in `git log`. |
| D35 | closed, but one line overstates | ADRs 0001, 0003 to 0007, line 3 | 0003 to 0006 are true. 0007 says "implemented" where only Part 2a was (R7). 0001's "implemented" is a record of fact. |
| D36 | closed, but misleading | `docs/process/ROLES.md` 1 to 23 | No other repository, person or home path is named in the opening. The dated rules are called "history", and the merge gate is missing (R11). |
| D41 | closed and true | `CONTRIBUTING.md` 58 to 61 | `cmp` says the two files differ. `scripts/relevance_smoke.py` (492 B) puts the root on the path and calls the root file's `main` (37,548 B); its docstring says so. |

## Findings

### R1 (High): the objective plan declares the pause of 22 Nov closed, and no document says who closed it

`docs/plans/2026-11-16-objective-plan.md` line 255: "**The pause of 22 Nov 2026 is closed.**" Nothing in the plans,
`PROJECT-STATE.md` or the review of 22 Nov records that the pause was closed. The only record is
[S6-T24](../tasks/S6-T24.md), "Why": "On 23 Nov the maintainer said to build this step, then pause." Later steps went on
from the specification. The builder may record that, but the sentence as written decides the pause's status, and
ruling 4 keeps that decision for the owner. Paste in place of the first sentence:

> **The pause of 22 Nov 2026 has no recorded end; work went on from the specification step by step:** on 23 Nov 2026 the maintainer said to build H3 and then pause ([S6-T24](../tasks/S6-T24.md), "Why"), and since then:

Then keep the rest of the paragraph ("H2 (S6-T23), H3 (S6-T24), … says where things stood then.") unchanged. Make the
same change in the implementation spec's State line (line 9): replace "the pause of which is closed" with "written
during the pause of 22 Nov, which has no recorded end".

### R2 (Medium): the S6-T40 entry is out of order, so S6-T39's "Before it" is now false

S6-T39 merged after S6-T40 on 9 Dec. `git log`: `c2f34356` "Merge S6-T40" at 22:51 (and again `ceeaf578`, 23:05),
then `3762c2f6` "Merge S6-T39" at 23:56. The new entry sits above S6-T39's entry. S6-T39's entry opens "Before it, 9 Dec:",
which now reads as "S6-T39 merged before S6-T40". It did not. The file says "newest first". Move the whole
`### 2026-12-09 — S6-T40: …` entry so that it sits **between** the S6-T39 entry and the S6-T38 entry. Make its first
words:

```
Earlier the same day [S6-T40](docs/tasks/S6-T40.md) merged, tests only: …
```

(The S6-T38 entry's "Earlier the same day" then stays true: S6-T38 merged at 10:23.)

### R3 (Medium): the preamble says the relative phrases refer to the entry below; they refer to the entry above

`PROJECT-STATE.md` line 20: 'so "Earlier the same day" and "Before it" refer to the entry below them'. In S6-T38's entry,
"Earlier the same day" means earlier than S6-T39, which is the entry *above* it. Paste in place of that clause:

> so "Earlier the same day", "Before it" and "The day before" at the start of an entry compare it with the entry above it (the later one).

Also, "into one dated entry per merged task" is not what the file holds. Some entries carry several tasks (for example
"2026-11-20 to 21 — S6-T20 to S6-T9"). Some are not merges ("Series S7 opened"; "S6-T28 Part 2 built; S6-T27 filed").
Replace it with "into 29 dated entries, one per merge or per day where the paragraph ran several together".

### R4 (Medium): line 3 says every merged task since 16 Nov has an entry; several do not

`PROJECT-STATE.md` line 3: "each merged task since 16 Nov 2026 has a dated entry under "Recent changes, newest first" below".
S6-T11 (merged 20 Nov, `7254da7d`) and S6-T12 (merged 20 Nov, `a92b02f6`) appear nowhere in the file. S6-T1, S6-T3, S6-T6
and S6-T10 do not appear in "Recent changes". Pull request 29 (merged 10 Dec, `11c9dfaa`) has no entry. Paste:

```
Last updated: 2026-12-10 ([S6-T42](docs/tasks/S6-T42.md) merged, the newest entry under "Recent changes, newest first" below, where the merges recorded on this line since 16 Nov 2026 are kept)
```

(The "add the next merge" instruction in line 20 then needs no change: the parenthesis becomes `<date> ([<task>](…) merged, the newest entry …`.)

### R5 (Medium): the README dates the update cost 10 Dec; it was measured 7 Dec, before S6-T34 to S6-T39

`README.md` line 144: "(the measured baseline, section 7.1; 10 Dec 2026)". The cells were taken by commit `c1ef0eb4`
(7 Dec 2026, 02:39 EST; `docs/measured-baseline.md`, opening; S7-T3 merged 7 Dec as `3abc574b`). The `searchd` was
`ReleaseFast` (baseline section 1). It was taken on a loaded machine, and the baseline says bytes written do not depend
on that load. The write path changed afterwards (S6-T34 to S6-T39), and their merge records say the files a write
publishes stayed byte-identical. Paste in place of the parenthesis:

```
(the [measured baseline](docs/measured-baseline.md), section 7.1: measured on 7 Dec 2026 with a `ReleaseFast` `searchd` at `c1ef0eb4`, on a loaded machine, which does not change bytes written; S6-T34 to S6-T39 changed the write path afterwards and left the published files byte-identical)
```

### R6 (Medium): `CONTRIBUTING.md` says the Dart steps were added in `658d03da`; they have run since 1 Nov

`CONTRIBUTING.md` lines 119 to 120: "The memory step was added on 7 Dec 2026 in `ce8cc81a` (S6-T33) and the Dart steps in
`658d03da` (S6-T34)." `git log origin/main -- .github/workflows/native-package.yml`: the file was created in `be795423`
(1 Nov 2026) already holding `setup-dart`, `dart pub get`, `dart analyze lib test` and `dart test`. `658d03da` changed
only the memory step's check: an expected failure now fails it too, and the test count is read from the file instead of
the fixed "6". The audit's D6 said the same thing, and the Report copies it without checking against `git log`. The old
"(not in CI)" was already wrong on 1 Nov. Paste:

> The workflow and its Dart steps have run since 1 Nov 2026 (`be795423`); the memory step was added on 7 Dec 2026 in `ce8cc81a` (S6-T33), and `658d03da` (S6-T34) made an expected failure or a test count other than the file's fail it.

Correct the Report's D6 row the same way.

### R7 (Medium): ADR 0007's later status says S6-T28 implemented it; S6-T28 built Part 2a only

`docs/decisions/0007-a-profile-per-file.md` line 3: "implemented by [S6-T28](../tasks/S6-T28.md) (merged 3 Dec 2026)".
The ADR splits the work into Part 2a (the record, `profile`, `folder_profile`) and Part 2b (`list_files` `with_profile`,
and the `file` object on `evidence` and `search_knowledge`) (lines 927 to 962). S6-T28 built "the note's 2a"
(`03-next.md` line 45; S6-T28 line 3269: "Next by the plan: the note's 2b"). The objective plan's row H4 (line 241) says
"first half". An integrator who reads "implemented" will look for the `file` object. Paste:

> **Later status (10 Dec 2026):** accepted 30 Nov 2026; its Part 2a (the record, `profile` and `folder_profile`) implemented by [S6-T28](../tasks/S6-T28.md) (merged 3 Dec 2026); Part 2b (`list_files` `with_profile`, the `file` object on `evidence` and `search_knowledge`) not built.

### R8 (Medium): `docs/README.md` calls the October quality plan done; its tasks are proposed and unclaimed

`docs/README.md` line 34: "(history: its work was done as series S5 and S6)". `docs/tasks/search-quality-follow-ups.md`
line 3: "Status: SQ-01 design reviewed; implementation tasks proposed / unclaimed". `IMPROVEMENT-BOARD.md` line 309: E-02
is "blocked (SQ-01 design reviewed; SQ-02 unclaimed, pending step-6b approval)". E-02 is still a row of "Ready to build
now" in `03-next.md`. Series S5 came from the review of 11 Nov, not from this plan. Paste as the row's first cell:

> Read the October 2026 quality plan (19 Oct 2026; its tasks SQ-01 to SQ-10 are proposed and unclaimed, and the order of work is the plans above)

### R9 (Medium): the list "open, the owner's" leaves out three open decisions

`docs/journey/03-next.md` line 22 (and the Report's "Marked 'open, the owner's'"). Each item on the list is open, and none
is decided anywhere I read (the S7 plan's "For the maintainer" D1 to D10; `cap-21` Proposed; CAP-23 "proposed, not
approved"; S6-T25 State "S4 held … waiting on the maintainer"; `cap-13` "*Validated* still needs a real agent"; the
objective plan line 298 and the spec line 637 on R09 and R10). Three open decisions are missing:

- E-01A's step-6b approval: `docs/requirements/cap-11-e01a-judgment-packs.md` §12, "Approver: Pending … Pending approval — not build-ready". `03-next.md` line 316 calls it "the blocking action, and it is a human one".
- SQ-02, the E-02 mechanics: `IMPROVEMENT-BOARD.md` line 309, "pending step-6b approval".
- The questions of pull request 29's review (a model replay at all, which model, who pays, whether tokens may gate). The S7 plan's "Packing decides no case …" paragraph says they "stay with the maintainer", and pull request 31's model smoke waits on them.

Paste at the end of the bullet, before its full stop:

> ; the step-6b approvals of E-01A ([judgment packs](../requirements/cap-11-e01a-judgment-packs.md), §12) and of SQ-02 (E-02, [the board](../../IMPROVEMENT-BOARD.md)); and the questions of pull request 29's review (a model stage, which model, who pays, whether tokens may gate), on which pull request 31's model smoke waits

### R10 (Medium): "Updated: 2026-12-10" re-dates a priority written on 31 Jul

`docs/journey/03-next.md` line 291 dates the whole live queue 10 Dec. That queue includes "The one thing that unblocks the
most: E-01", which was written under "Updated: 2026-07-31" and was not reviewed by this task. A date put on it reads as a
priority re-confirmed on 10 Dec. Ruling 4 keeps priorities for the owner and the plans. Paste:

> Updated: 2026-12-10 for "Ready to build now" only (it read 2026-07-31 before; the rows for merged tasks moved to "Done" below, and "What is next" at the top of this file says where the work stands). "The one thing that unblocks the most" below is as written on 2026-07-31; the plans order the work.

### R11 (Medium): the new opening of `ROLES.md` calls the dated rules "history" and leaves out the merge gate

`docs/process/ROLES.md` lines 3 to 4: "The dated rules below it are the history of how each part came to be and stay as
written". Several dated rules are still binding: `SEARCH_SIMPLI_LIBRARY_PATH` unset (30 Sep), the timing rules, and the rule
of 6 Dec (S6-T30), that GitHub's `checks` workflow is read before every merge. A newcomer reading "history" may take
them as superseded. The loop in items 1 to 5 also never says what happens before a merge, and that step was run on every
merge of 6 to 10 Dec (the S7 plan, "`main`'s checks (10 Dec)": "The rule of 6 Dec stands"). Paste in place of the first
sentence's second clause:

> The dated rules below stay in force and say why each was added;

and add as item 6:

```
6. **Before the merge**, whoever merges reads GitHub's `checks` workflow on the task branch's head and merges only when it is green, or says in the merge message which step failed and why that is not the change's doing ([rule of 2026-12-06 (S6-T30)](#rule-added-2026-12-06-s6-t30)).
```

### R12 (Low): `EXPERIMENTS.md` puts 4.44 at lexical format v3; it was the figure before v3

`EXPERIMENTS.md` line 979: "4.44 times the corpus at lexical format v3". `README.md` line 150: "4.44 before lexical format
v3". `docs/index-size.md` line 37: "Step 1 has landed: lexical v3, measured 3.41". Paste:

> - Index size: 4.44 times the corpus before lexical format v3 (16 Nov 2026) to 1.89 times after state and catalog stopped repeating the

### R13 (Low): the README's two `searchd` sizes and two read figures do not say they are alike in build and why they differ

`README.md` lines 128 to 130. Both `searchd` figures are macOS arm64 `ReleaseFast` (S6-T29 Report Part 2, 4 Dec;
S6-T46's Report, ruling 4, 10 Dec, a branch with no code change from `main` at `4befaf4c`). The sentence gives the mode
once, so a reader may doubt that the second figure is the same build. Paste:

```
`searchd` (macOS arm64, `ReleaseFast`) is 2,455,512 B (measured 10 Dec 2026 from `main`'s code at `4befaf4c`, in S6-T46's Report); the same build was 2,389,816 B on 4 Dec 2026 ([S6-T29](docs/tasks/S6-T29.md)), and the difference is the code merged between the two dates.
```

Lines 131 to 135 set 0.02 s (16 Nov, `ReleaseSmall`, the timing corpus) beside 27 to 30 ms (7 Dec, `ReleaseFast`, the
baseline's generated folder, loaded). Add "(`ReleaseSmall`)" after "16 Nov 2026" and "(a `ReleaseFast` build, another
generated folder)" after "(S7-T3". Without that, a reader sees a slowdown that nothing shows.

### R14 (Low): the roles as written and as run

`CONTRIBUTING.md` line 141: "(a builder and a verifier who merged)". [S6-T23](../tasks/S6-T23.md) was "merged to `main` by
the orchestrator". Paste: "(a builder and a verifier; its State line says who merged)". Two tasks of 6 to 10 Dec ran
with fewer roles: [S7-T3a](../tasks/S7-T3a.md) had one Opus look as validator and reviewer, and
[S6-T40](../tasks/S6-T40.md) was read by the orchestrator. Add to `ROLES.md` item 3, and to the CONTRIBUTING paragraph
after "none checks its own work":

> (each task file names its roles; for a small task without engine code the orchestrator has joined validation and review in one look, as for S7-T3a)

### R15 (Low): `CONTRIBUTING.md` does not say that a task branch without a pull request never runs `native-package`

The workflow's only event is `pull_request` (`.github/workflows/native-package.yml`, `on:`), and the repository's tasks
are merged from `task/<id>` branches. Paste after "(not on a push to `main`)":

> , nor on a push to a `task/**` branch, so a task merged without a pull request is not checked by it

### R16 (Low): the S7 table names S7-T1's commit but not the other three

`docs/plans/2026-12-06-local-context-retrieval-plan.md` lines 122 to 123. From `git log origin/main`: S7-T2 squashed as
`f6e2422c` (6 Dec), S7-T3 squashed as `3abc574b` (7 Dec), S7-T3a merged as `936dd989` (7 Dec). Paste
"(**merged 6 Dec**, `f6e2422c`)" and "(**merged 7 Dec**, `3abc574b`: … with S7-T3a, …, merged 7 Dec as `936dd989`)".

### R17 (Low): "the row "Since 16 Nov"" is a block after the table

`docs/plans/2026-11-16-objective-plan.md` line 63: replace 'in the row "Since 16 Nov" below the table' with 'in the
block "Since 16 Nov 2026" after the table'.

Not this task's (recorded only): `PROJECT-STATE.md`, `docs/tasks/S6-T8.md` and `docs/index-size.md` date S6-T8's merge
18 Nov. The merge commit `7c088a3f` is dated 2026-11-19 08:48 -0500. The new heading "2026-11-16 to 18" inherits that.

## Question 2: the form of the next entry

Here is a hypothetical next merge, written by the instruction of line 20. Line 3 becomes
`Last updated: 2026-12-11 ([S6-T44](docs/tasks/S6-T44.md) merged, the newest entry under …)`. Directly under the
preamble, above the S6-T42 entry, goes:

```
### 2026-12-11 — S6-T44: a write-level test for each of the merge's seven unpinned checks

[S6-T44](docs/tasks/S6-T44.md) merged: <what it did, the numbers, test file only>. Source: the task file, "Merge".
```

The form works. The S6-T42 entry below it opens `[S6-T42](…) merged:`, with no relative phrase, so nothing below needs
to change. The instruction is unambiguous once R3 says which way the relative phrases point. When two merges fall on one
day, the later one goes higher, and its successor below opens "Earlier the same day" (R2 is the case that shows this).

## Question 4: the list "open, the owner's"

Every item on it is open at this head; I found no source that decides any of them (sources in R9). It is missing E-01A's
and SQ-02's step-6b approvals and the questions of pull request 29's review (R9). D5 is the S7-T5 approval, which is
the owner's by the capability process. D8 carries a recommendation ("(a) now"), not a decision.

## Question 7: what the person merging must do

The four task branches merge with this branch without conflict (`git merge-tree`). The conflicts come from the
orchestrator's record commits on `main`, the ones that write each merge into line 3 of `PROJECT-STATE.md` and into the
"Local context retrieval" row of `03-next.md`. Merge `origin/main` into this branch (message from a file, never
`--no-edit`), then:

1. **`PROJECT-STATE.md`, one conflict, on line 3.** Keep this branch's line 3 and its "Recent changes" section. From
   `main`'s line 3, take every sentence that comes before `[S6-T42](docs/tasks/S6-T42.md) merged:`. Those are the new
   merges, in `main`'s order, newest first. Make each one a `### <date> — <task>: <what it did>` entry, directly below
   the preamble and above the S6-T42 entry. Its words stay as they are, except the opening relative phrase, which must
   compare it with the entry above it (R3). Then set line 3's parenthesis to the newest merge. Check it as this review did:
   every ". "-piece of `main`'s line 3 must appear in the result (0 missing).
2. **`docs/journey/03-next.md`, one conflict, in "Ready to build now".** The S7 row is unchanged on this branch, but it
   sits between two rows this branch removed. Take `main`'s S7 row whole. Do not restore the S6-T31, S6-T30 and
   machine-outliner rows: they are in "Done". Then, in "What is next" at the top, move each task that merged from "on
   their branches" to "Merged last", change the heading "(10 Dec 2026, after S6-T42 merged)" to the newest merge, and
   check that the S7 row and "What is next" say the same thing.
3. **If S6-T41 (package 0.13.9) merges first:** the README's native sizes (lines 121 to 124) and "package 0.13.8" become
   false. S6-T41's branch changes the Android library to 2,105,152 B. Read all three with `stat -f %z` after the merge,
   write them with "0.13.9", and keep the 0.13.8 and 0.13.1 figures as history. The source digest changes too.
4. **If S6-T46 merges first:** the README's `searchd` sentence may then link S6-T46's task file. `docs/measured-baseline.md`
   keeps sections 7.1 and 7.3 on S6-T46's branch, so the README's section numbers stay right.
5. **At this task's own merge:** remove S6-T47 (and any other merged task) from the "on their branches" bullet of
   `03-next.md`, and add this task's own entry to `PROJECT-STATE.md` in the form above.

## Not checked

- No build and no test suite. `check_test_counts.py` was not run. The `searchd` size 2,455,512 B was not measured here;
  I read it in S6-T46's Report on its branch.
- GitHub's runs of either workflow (no network beyond `git fetch`).
- Whether each format marked **current** in `docs/README.md` is what the writer writes today. I checked by reading the
  format documents and the magic constants (`HYBLEX04`, `HYBSTA03`, `HYBSRC02`, `HYBPRF01`), not the writer's code paths.
- Sentence-level meaning in `PROJECT-STATE.md` beyond verbatim presence. Every old sentence is present word for word. I
  did not reread all 52 for a changed neighbour that alters their sense, apart from the relative phrases in R2 and R3.
- November entries' dates beyond the `git log` list (S6-T2 to S6-T28 match it, apart from the S6-T8 day noted above).
- Whether the open items in R9 are all the owner's open decisions in the repository. I searched the plans, the board,
  `03-next.md` and the capability documents they link, not every requirement file.
- The bodies of ADRs 0001 and 0003 to 0006 beyond their status lines and what they implement.
