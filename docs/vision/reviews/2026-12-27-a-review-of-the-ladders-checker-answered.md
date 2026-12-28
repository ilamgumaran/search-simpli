# A review of the ladder's checker answered: four places where it would pass something it should not

**Status: Proposed; nothing here is adopted, registered or mended.** Written 27 December 2026 for [S8-T57](../../tasks/S8-T57.md) by Claude Opus 5.6. The comment is kept whole [below](#the-comment-whole). It reviews three tasks that lie on their own branches and are named here without a link: S9-T26 (the ladder's corpus), S9-T27 (its harness) and S9-T28 (the two joined, with a driver). All code of the ladder was read at commit `937bf249` of S9-T28's branch.

**Whose a figure is:** *(comment)* is the reviewer's. *(task file)* stands in the Report of S9-T26 or S9-T27. *(probe)* came out of a small program run for this page on invented inputs. *(code)* was read in the source. *(reasoning)* is none of these. **No engine was built or run, and no index was made.**

## In short

| | What was said | Is it right? | What follows |
| --- | --- | --- | --- |
| **1. Coverage** | A result that shares one line with a fact of three lines counts as holding it | **Yes** *(probe)* | A small mend. Today's corpus cannot show the fault: each of its facts is one line long |
| **2. Citation** | The gate is not exact to the byte | **Yes** *(probe)*, **and it errs the other way too:** it refuses correct passages | **The most urgent of the four.** The engine never returns a file's bytes, but a written form of them. The gate should hold exactly that form |
| **3. In time** | The report prints the share answered in time, also for wrong answers | **Yes** *(probe)*: 100 wrong answers print "100.00 %" | One more column, one clearer heading |
| **4. Exact plan** | An order that differs among equal scores is not called a difference | **Yes** *(probe)*, and the gate then says *pass* | The engine promises the same order with and without an index. So a changed order is a difference |

**The rest of the comment holds.** Of its 35 statements of fact 32 are right, 2 are wrong in part and 1 cannot be checked. [The table](#the-statements-one-by-one).

**One thing the comment does not say, and which comes first.** The checker takes white space off the *end* of a passage. The engine takes it off *both ends*. So a passage whose first line is blank does not "read back", though it is right. On text files made in memory by the ladder's own generator the checker refused **858 of 1,372** passages *(probe)*. A run at 100 MB with today's checker would very probably report citation failures that are not the engine's.

**What follows:** mend the checker in S9-T28 before its stage of 100 MB is run, or say in that report what each gate did not check. The proposals are [below](#the-mends-proposed-for-s9-t28). They change no gate and add none.

## The comment, whole

By the reviewer, 28 December 2026 at 02:42:16 UTC, [on pull request 39](https://github.com/ilamgumaran/search-simpli/pull/39#issuecomment-8137011957):

> ## Early independent review of S9-T26/T27/T28 (smoke only; before the 1/10 GB reports)
>
> S9-T26 measured 100,000,000 eligible bytes, 7,287 files, 188.6 MB index, 601 MiB peak and 2.61 s build; the sharply growing vocabulary makes the earlier straight-line forecast weaker. S9-T27 confirms capped folder resumption stalls; the new scheduled-arrival ledger accounts for all offers. Good separation from the unfinished joined stage. Before claiming a correctness gate from S9-T28's harness, please add these cheap planted faults against `scripts/ladder/harness_check.py` and the report:
>
> - **Complete fact coverage is not overlap.** `_overlaps` (lines 61–69 on task/S9-T28) accepts any shared line. Invented required span lines 10–12; returned line 10 only => `places_found=1` and `whole`, even if the actual fact is on line 12. Require full span coverage (union of authorized returned ranges if multiple passages are allowed); a filename-only result is navigation, not factual evidence. Plant an incomplete two/three-line span and two adjacent passages whose union really covers it.
> - **Byte citation gate is not byte-exact yet.** `read_back` (42–58) uses UTF-8 replacement and `rstrip()` both sides; an invented source ending in two spaces, result without them, passes. Use strict UTF-8 and exact byte spans or explicitly document the engine's canonicalization and report canonical-line equality separately from byte equality. Validate relative path is within corpus, local digest/snapshot, known manifest row, and explicitly detect unknown paths. Label-free arms may not count as passing the rights gate; `labels_given=False` disables it and should be reported not run. A stale result after change also needs a real generation/read-back check.
> - **On-time is not correct-complete.** `harness_load.account` already exposes `share_whole_by_deadline`, but `harness_report.py` prints `share_in_time_by_due`, including wrong/partial/unjudged. S9-T27's 6,000 offers at 100/s have 5,142 whole, 858 unjudged; 100% in time is timing only, not 99% correct-complete. Print the two distinct rates plus explicit answerable denominator and unknown/no-answer classification. Plant an on-time wrong and an unjudged case. Never exclude unknowns from all-offered accounting; do not assert correct abstention from retrieval overlap.
> - **Exact plan is exact order, not just tie membership.** S9-T28 `compare_plans` calls different ordered top-k results with equal scores `order` if found deeper; retain that diagnostic but do not call this fixed-plan equality. Compare the actual ordered IDs/spans/score bits and byte payloads, or report comparison limited to these fields and no exact conformance claim. If present engine's direct/indexed tie semantics intentionally differ, name that difference; do not equate it with a changed answer's correctness. `plan_summary.first_of_each_kind` may emit result rows only for the open invented ladder, never from a frozen held-out set.
>
> These are code-reading counterexamples, not a run of the engine or a new gate registration. Recommend B3 only after mending the checker or clearly scoping its reported gates. Review S8-T55 separately when its design begins; I agree to keep the 10 GB baseline alongside the design if the maintainer's measured safety caps allow, rather than treating 25 GB as a measured impossibility.

## The statements, one by one

Requests, conditions and rules of method are not in the table. File names are those of `scripts/ladder/` at `937bf249`.

| # | Statement | |
| --- | --- | --- |
| 1 | The three tasks have run a smoke only, no 1 or 10 GB | **Right.** Nothing over 100 MB; the Report of S9-T28 is still empty at that commit |
| 2 | S9-T26: 100,000,000 eligible bytes | **Right** *(task file)* |
| 3 | 7,287 files | **Right** *(task file)* |
| 4 | An index of 188.6 MB | **Right** *(task file: 188,611,934 bytes)* |
| 5 | A peak of 601 MiB | **Right** *(task file)*, one run |
| 6 | Built in 2.61 s | **Right** *(task file)*, the same one run |
| 7 | The vocabulary grows sharply, which weakens the straight-line forecast | **Right.** S9-T26 says so itself. Its ruling 15 adds: only the rare tenth of the text keeps growing; the natural part ends at 1.5 million words |
| 8 | S9-T27 confirms that a capped folder run stands still when repeated | **Right** *(task file)*. The limit was lowered to 32 MiB to show it |
| 9 | The ledger by the time due accounts for every offer | **Right** *(code)*: `account` stops if the outcomes do not add up |
| 10 | The joined stage was unfinished and kept apart | **Right** |
| 11 | `_overlaps` stands at lines 61 to 69 | **Right.** The function ends at 66; `places_found`, which uses it, begins at 69 |
| 12 | It accepts any shared line | **Right** *(probe)* |
| 13 | Lines 10 to 12 wanted, line 10 returned: `places_found` is 1, the verdict `whole` | **Right** *(probe)* |
| 14 | A result found by a file's name is a way to it, not evidence of a fact | **Right,** and the engine says the same in each such answer: `filename_matches_are_navigation`. The checker calls it `whole` |
| 15 | `read_back` stands at lines 42 to 58 | **Right** |
| 16 | It replaces bytes that are not UTF-8 | **Right** *(code, probe)* |
| 17 | It strips the end of both sides | **Right** *(code)* |
| 18 | A source ending in two spaces and a result without them pass | **Right** *(probe)*. But that result is what the engine is meant to return ([below](#a-is-a-passages-text-the-files-bytes)) |
| 19 | The gate is not exact to the byte | **Right** |
| 20 | It does not check that a path lies in the corpus | **Right** *(probe)*: `../outside.txt` and an absolute path read back |
| 21 | It does not hold the file against its digest or its line of the manifest | **Right** *(code)*. The `validate` step holds every digest once, before the build. A function that could do it again (`verify_files`) is called by a test only |
| 22 | An unknown path is not detected | **Right** *(probe)*: a file that is there and in no manifest reads back. A file that is not there is refused |
| 23 | `labels_given=False` switches the check of rights off | **Right** *(code)* |
| 24 | An arm without labels may count as passing that gate; it should be reported as not run | **Wrong in part.** It is reported so: with that arm alone the gate says *not run* *(probe)*. With a labelled arm beside it, only the labelled one's citations are counted. The report does not say which arms those were |
| 25 | A result gone stale after a change is not checked for real | **Right** *(code)*. The checker reads no generation, and there is no arm that changes files |
| 26 | `account` gives `share_whole_by_deadline` | **Right** *(code)*, line 168 |
| 27 | The report prints `share_in_time_by_due`, which holds wrong, partial and unjudged answers | **Right** *(code, probe)*. The counts of each stand in the same row, and the other share in the JSON file |
| 28 | 6,000 offers at 100 a second: 5,142 whole, 858 unjudged | **Right** *(task file)* |
| 29 | "100 % in time" there speaks of time only | **Right.** Whole and in time are 85.7 % of all offered *(probe)* |
| 30 | `compare_plans` calls lists `order` when their equal-scored results change places and are found deeper | **Right** *(probe)* |
| 31 | `first_of_each_kind` writes out rows of results | **Right** *(probe)*: the question's id, path, lines and score, no text |
| 32 | The ladder's questions are open and invented | **Right** *(rule L1, and the maintainer's word on VQ-389)* |
| 33 | 25 GB is no *measured* impossibility | **Right.** [Our page](2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md#in-short) calls it *scaled* |
| 34 | The maintainer's safety caps are *measured* | **Wrong in part.** The caps are there (100 GB of disk, about 1 TB written, one night). They are his word on a forecast, not a measurement |
| 35 | The four are read out of the code, not run | **Not checkable.** Nothing speaks against it. They are run now |

**Right 32, wrong in part 2, wrong 0, stale 0, not checkable 1.**

## The four counterexamples, run

Each input is invented and was handed to the function itself. "Now" is what the checker said.

### 1. A fact of several lines

The fact stands on lines 10 to 12; its answer is on line 12.

| Returned | Now | Should be |
| --- | --- | --- |
| Line 10 only (the comment's) | 1 place found, `whole`, gate *pass* | not found |
| Lines 1 to 10 | `whole`, *pass* | not found |
| Lines 1 to 10 and 12 to 14: line 11 is missing | `whole`, *pass* | not found |
| **Lines 10 to 11 and 12 to 14: together they cover it** | `whole`, *pass* | `whole`. Right, but for the wrong reason |
| Lines 1 to 9 and 13 to 20 | `wrong`, *fail* | the same |
| A fact of two lines (10, 11), line 11 returned | `whole` | not found |

**Confirmed.** Two things limit it:

- **In today's corpus every place is one line** *(code: `Group.lines` in `gen_corpus.py`; the harness's small corpus is the same)*, and the engine never cuts a line. There, to share a line is to hold it. So no figure of S9-T27 changes by this.
- It would bite with the first fact of two lines, and then without a sign.

### 2. A citation

| | Handed in | Now | Should be |
| --- | --- | --- | --- |
| a | Source ends in two spaces, the result has none (the comment's) | reads back | **reads back:** this is the engine's form |
| b | The result has blanks and empty lines at its end that the source has not | reads back | refused |
| c | The file holds the byte E9, the result the replacement mark U+FFFD | reads back | refused |
| d | The path `../outside.txt`; an absolute path | reads back | refused |
| e | A file in the folder that no manifest names | reads back | refused |
| f | A labelled file, spelled `restricted/./sealed.md`, for a caller without the label | reads back, **no leak counted** | refused. Spelled as in the manifest, the leak is counted |
| g | The cited line changed on disk after the answer | refused | refused |
| h | A correction was added below; the cited line stayed | reads back | the text is there, but the file is no longer the manifest's |
| i | **The first line is blank or indented; the engine's form of it** | **refused** | reads back |
| j | A file with CR LF ends, two lines; the engine's form | **refused** | reads back |
| k | Markdown with a byte order mark; the engine's form | **refused** | reads back |
| l | A form feed ends a line; the engine's form | **refused** | reads back |

**Confirmed, with one correction and one addition.**

- **The comment's own example (a) is no fault.** The engine takes white space off the ends by rule. The faults are b to f.
- **The checker is wrong in the other direction too (i to l).** This matters most in practice:

| Passages | Refused now | Refused by the form proposed below |
| --- | --- | --- |
| `.txt` made in memory by the ladder's generator, 150 files of 200 bytes to 20 KB: 1,372 | **858** (63 %) *(probe)* | 0 |
| The generator's five other plain kinds, 150 files each: 4,650 | 0 | 0 |
| The 318 passages of the repository's two golden files | 12 | 0 |

All 858 begin at a blank line between two paragraphs. (That this is also the number of unjudged questions in S9-T27 is chance.) The files were cut by the engine's written rule, written again for the probe; it gave the golden file's passages on all 56 files tried. **Why S9-T27 saw 0 of 71,087:** its own small corpus has no blank lines between paragraphs of its long files. **Not measured:** how many the ladder's Markdown would lose, and how many of these passages are among the first ten of an answer.

An unreadable citation also makes an answer `wrong` in the load table *(code: `_classifier`)*. So the share of whole answers would fall with it.

### 3. In time, and right

| Offered, all answered 2 ms after they were due | In time | Whole |
| --- | --- | --- |
| One wrong answer (planted) | 100 % | 0 % |
| One unjudged (planted) | 100 % | 0 % |
| One right, one wrong, one in part, one unjudged | 100 % | 25 % |
| 5,142 right and 858 unjudged | 100 % | 85.7 % |
| **100 wrong answers: the printed page says** | **100.00 %** | the page has no such column; `wrong` says 100 |

**Confirmed.** The column is headed "in time / offered" and does not claim more. But it is the only share on the page, so it is the one that will be quoted. **On the other side, 85.7 % would be unfair too:** those 858 questions have no answer in the corpus. Of the 5,142 that have one, all were whole and in time.

### 4. The exact plan

| Two answers | Now | Should be |
| --- | --- | --- |
| The same four results; two of equal score have changed places | `order`; the gate counts **0 differences, *pass*** | a difference |
| The same at the edge of the first places: one shows files a and b, the other a and c | `order` | a difference: **the reader sees another file** |
| The same path, lines and score, with another text | `same` | a difference |
| One file with two passages of equal score; each answer shows another of them | `differ` | see [below](#b-what-orders-results-of-equal-score) |

**Confirmed.** `order` is counted and printed beside the gate, as S9-T28's ruling 9 asks. It does not enter the gate.

## What the engine does, read and not run

### (a) Is a passage's text the file's bytes?

**Not always. It is a fixed form of them.** The rule is written: [SPEC-PASS-03, 07, 08 and 09](../spec/13-passages.md) and [the storage format](../../documents-v5-source-v2-format.md) ("Every chunker joins a chunk's lines with `\n` and strips the result"). The code agrees: `stripWhitespace`, `joinLines` and `chunkLines` in `zig/src/core/chunker.zig`, `withoutBom` in `chunker_md.zig`. The answer carries that text unchanged (`content` in `filename_response.zig`).

| What | The engine |
| --- | --- |
| White space at both ends of the **passage** | Taken off: 29 kinds of character, line ends among them |
| White space at the end of a **line inside** it | Kept |
| Line ends | Ten characters end a line, CR LF is one. Each becomes one LF |
| A byte order mark | Dropped in Markdown, kept in other text |
| The line numbers | Those of the window, **also where its first or last line is blank** |
| Bytes that are not UTF-8 | **Never replaced. The whole file is left out,** with a reason (`readChecked` and `invalid_utf8` in `apply.zig`) |

**So "exact to the byte" is the wrong gate for a passage, and "equal after a named form" is the right one.** That is the second of the two ways the comment offers. A byte gate would refuse correct passages. Two notes:

- **Named does not mean loose.** Nothing may be stripped from the *result*. It must equal the form exactly.
- **Exact bytes can be had,** by another operation: `read_span` gives lines as they are in the file ([source section](../../source-section-v1.md)). The harness does not call it.

### (b) What orders results of equal score?

| Asked for | Order at equal scores | Named in |
| --- | --- | --- |
| `both`, which the harness asks | the file's path, then the passage's id; one passage a file, at a tie the one with the smaller id | [the title field](../../title-field-v1.md), "Where the part goes"; `mergedBefore` in `filename_field.zig` |
| `content` | the passage's place in the index: files by path, then by line | `comesBefore` in `hybrid.zig`; [evaluation](../../evaluation.md), "document index in `searchd`" |

**With an index and without: the same, and a page promises it.** [Searching a folder directly](../../direct-search.md) and [CAP-20](../../requirements/cap-20-direct-folder-search.md) (FR-26) say that the answer is *byte for byte* that of an index of the folder. The search without an index builds the same sections in memory. **No page says they may differ.** The comment asked for the difference to be named if there is one: there is none by design. The only pages that name different orders speak of the engine and its Python reference.

**An index built in batches (way a) and one built from the folder (way b): nearly the same** *(code, reasoning)*.

- Files stand in the same order: way a puts `ladder/` before every path, which changes no order.
- **But a passage's id is made from its path, that prefix included** (`chunkId`). So where two passages *of one file* score alike, the two indexes may each show another one. That is innocent, and `compare_plans` calls it `differ`. S9-T28 stops and asks at such a difference.
- No page says so of these two.

## The mends, proposed for S9-T28

The smallest for each. **None is made here.** The gates stay the maintainer's five of 27 December 2026.

| | Mend | Tests to plant |
| --- | --- | --- |
| **1** | `places_found` counts a place when the lines of the results together hold **every** line of it. Only results that read back and that the caller may see count. The page calls a fact in a file's name "file found" | One line of three; two passages that cover it; two that leave a line out |
| **2a** | `read_back` decodes strictly, splits lines as `splitlines` does, drops the mark in Markdown, joins with LF, strips both ends of the **source** and asks for equality. Nothing is stripped from the result. The page names this form and says "equal in the engine's form", not "to the byte" | Rows b, c and i to l above |
| **2b** | A result's path must be, letter for letter, an eligible line of the manifest. Any other counts as an unreadable citation. `verify_files` is run once at the start of `check` and of `load` | Rows d to f; a file changed after the build |
| **2c** | The report says over which ways the gate on rights was taken | An arm without labels beside one with |
| **3** | The load table prints two shares: "answered in time, right or not / offered" and "whole and in time / offered". Beside them the number of offered questions that have an answer in the corpus. `unjudged` is called "no answer expected" | One wrong in time; one unjudged; one that has an answer and was never sent |
| **4a** | For way b against the search without an index, `order` counts as a difference in the gate. The label stays as the diagnosis | Two equal scores exchanged: the gate fails |
| **4b** | The text of a result, or its digest, is compared too. The page names the fields: path, lines, score, text | The same lines with another text |
| **4c** | For way a against way b, "another passage of the same file at the same score" gets its own count beside `order`. Neither is called equality | Two tied passages of one file |

**The forms of 1, 2a and 2b were tried in scratch** *(probe)* against every row of the tables of 1 and 2, and against the 6,022 passages of the generator's text: they judged each as the column "should be" asks. Row h is caught by `verify_files`, not by the form. Mends 2c, 3 and 4 were not tried.

**What stays open and needs no mend now.** A stale answer after a change: the ladder has no arm that changes files, S9-T27's ruling 18 names it as not done, and the report already says "stable updates: not run". `first_of_each_kind` may stay for the ladder. It should not be used on a held-out set, and nothing does so today.

**What the 100 MB report may say until they are made:**

| Until this is mended | It may say | It may not say |
| --- | --- | --- |
| 1 | Every planted fact's line was among the first ten results | That the checker would notice half a fact |
| 2 | How many citations the checker refused | That citations are exact to the byte; **nor that a refused one is a fault of the engine,** before it is looked at |
| 3 | The share answered in time, beside the counts of whole and unjudged | That this share is of right answers |
| 4 | Path, lines and score agree but for *n* orders of equal scores | "No difference from the exact plan", if *n* is above 0 |

## The comment's last sentence

The reviewer agrees to the 10 GB stage beside the design of incremental updates, if the caps allow. **This is recorded as the reviewer's view.** When 10 GB runs is the maintainer's question (VQ-395, on the branch of S8-T55), and this page does not answer it. The comment wants S8-T55 reviewed by itself once its design begins. Nothing follows from that now.

**No new question goes to the maintainer.** One point is the orchestrator's: S9-T28's ruling 9 calls a changed order "a finding, not a failure". Mend 4a would change that for way b against the search without an index, because there the engine promises the same bytes.

## What this agreement is worth

The comment was written by a model that read the code, and this page by another that ran it. Both looked at the same four places. The fault that matters most in practice, correct passages refused, was seen only when the functions were run. There may be more of that kind: the build runner, the sampler, the FTS5 arm and the driver were not probed.

**Least certain.**

- **How many citations the stage at 100 MB would lose.** The probe's files are the generator's text in sizes chosen here, not the ladder's own mix, and no question was asked.
- **That way a and way b differ only at tied passages of one file.** It is read out of the code. The stage itself will show it.
- **That Python's `splitlines` and `strip` stay the engine's rule.** They are so in Python 3.9, by the page's word. A later Python could know other white space.
