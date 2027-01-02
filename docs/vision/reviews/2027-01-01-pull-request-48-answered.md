# Pull request 48 answered: who may say a file's label when a folder is walked

**Status: Proposed; nothing here is adopted, registered, designed or decided.** Written 1 January 2027 for [S8-T86](../../tasks/S8-T86.md) by Claude Opus 5.6. It answers the reviewer's page [a folder walk is not an authority for access rights](../research-track/independent/2027-01-01-folder-policy-authority.md), which is not edited.

*(run)* was seen on a built engine, package 0.14.12, over invented files. *(code)* was read in its source. *(model)* is a program on invented cases. *(reasoning)* is none of these. *(the page)* is the reviewer's. No web page was opened. Lines are those of `f7538ced`.

A **label** is one of a file's `required_labels`: who does not hold it does not see the file. A **walk** is a folder's update, `index --update`. A **batch** is what a host sends through `apply_changes`.

## In short

**The page is right in its main point.** A walk cannot know which old file a new path was, so it cannot know the file's label.

1. **Right:** VQ-465 (b) alone leaves a renamed file open, and one that was deleted and came back. Its proof holds as worded, and its table can be made again to the last digit *(model)*.
2. **Wrong in part, two sentences of 42:** the order of work it calls the author's is the orchestrator's. And (b) is not "necessary", since VQ-465 has two other answers.
3. **Today's engine, the folder's door** *(run)*: nine cases, and after each of them everybody finds a file that a batch had labelled.
4. **Today's engine, a host's door** *(run)*: a detected rename carries passages and never a label. So the pairing by sorted names, which leaks in the page's model, gives no label to the wrong file here.
5. **Two things the page does not name were found beside it** *(run)*:
   - A batch says a label for a file the engine cannot read at that moment. The label is not held, **the old text stays open to everybody,** and the report does not say so.
   - A writer that may only write under its own labels is refused when it drops a label, **and can still drop it in two steps.**
6. **The maintainer's to decide:** VQ-465, which was open before, and two new questions, VQ-466 and VQ-467. Nothing is mended here.

## The description, whole

> S8-T85 confirms a normal update can erase a file's label, and recovery can drop other roots. I agree VQ-465 must come first; VQ-465(b) alone is insufficient for object-level policy because a folder rename is remove + add. Distinguish path and object rights, explicit grants and unknown policy.
>
> The docs-only note proves indistinguishability of equal-byte rename histories and exhausts 50,362 invented worlds: sorted pairing leaks 61,754 path instances; conservative union has no leaks in this limited model but suppresses 143,650 public path instances. Explicit authoritative mapping is exact by construction. Not engine measurements. Includes reproducible code, prior art, smaller unmanaged/host-managed separation, a targeted next test and acceptance gates. Please independently reproduce, test the repair candidate against rename/delete/readd and other root recovery before recommending it, and ask the maintainer to settle ownership. No decisions or format changes implied.

## First finding: a label is said and not held

*(run)*. A host root, a whole index, nothing damaged.

1. A host sends `fern.md` by path, with no label. Everybody finds it.
2. It sends the file again and says `required_labels: ["staff"]`. At that moment the engine cannot read the file.
3. The batch is published: exit 0, a new generation, `unreadable: 1`, the file named under `unreadable_paths`. Nothing says that the label was not taken.
4. **An asker without the label still finds the old text and the name.** A later batch of another file changes nothing.
5. Once the file can be read and is sent again with the label, it is hidden.

| Before | Said in the change | Why it could not be read | Door | Without a label | With `staff` | With `crew` |
| --- | --- | --- | --- | --- | --- | --- |
| no label | `staff` | mode 000 | `searchd apply` | **found, listed** | found | **found** |
| no label | `staff` | mode 000 | `serve` | **found, listed** | found | **found** |
| no label | `staff` | mode 000 | `mcp` | **found, listed** | found | not asked |
| no label | `staff` | the file is gone | `searchd apply` | **found, listed** | found | **found** |
| no label | `staff` | not UTF-8 | `searchd apply` | **found, listed** | found | **found** |
| `staff` | `crew` | mode 000 | `searchd apply` | hidden | **found** | hidden |
| `staff` | an empty set | mode 000 | `searchd apply` | hidden | found | hidden |

In the last row the old label stays too, which is the safe side.

- **Why** *(code)*. An unreadable file is carried as it was, with its old labels (`apply.zig`, 1272–1277, 2053–2055). The labels of the change go only into the list of files not indexed in full (622–624). One sign shows: `truncated` is true for the asker with `staff` and false for the one without *(run)*. So the one who is shown too much is not told.
- **Who can meet it.** A host that sends files by path, with file reads allowed. A walk says no labels, and a writer with a scope may not send by path.
- **What the words say today.** [`apply_changes`' page](../../folder-knowledge-implementation.md), 473–474: the file's "previous chunks are kept". Of its labels, nothing.
- **Beside it, and documented.** A change refused for a wrong `sha256`, a wrong size or bytes that are not UTF-8 also leaves the old text with its old labels *(run)*. There the report names the file under `rejected`, and the page says that the change is rejected.
- **Not run:** the library's door, `ss_apply_changes`. It calls the same function *(code)*.

It is asked as [VQ-466](../open-questions.md).

## Second finding: a writer with a scope takes a label off in two steps

*(run)*. `serve --labels staff --allow-write`, on a file that a trusted host had labelled `staff`.

| What the writer sends | Result | Without a label, after |
| --- | --- | --- |
| the file again, no label | refused: "restricted writers cannot change file label policy" | hidden |
| remove, and add under the old name, one batch | refused, the same | hidden |
| remove, then add under the old name, **two batches** | both published | **found** |
| remove, and add under a **new** name, one batch; also through `mcp` | published, `moved: 1` | **found** |

And what such a writer cannot do: with `--labels crew`, on the file labelled `staff`, both a remove and a move are refused, "unknown or unauthorized write path" *(run, `mcp`)*.

- **Who can meet it.** A host that gives a model or a tool a writer with `--labels`. The writer can read the text it opens, so it could also copy it under another name. What is lost is the protection against a slip: a rename written as remove and add drops the label.
- **What the words say today.** [Authorization](../../authorization.md), line 72: such a writer "cannot change a file's `required_labels`", and "the trusted host decides roots, labels and file reads". By the letter an added file is a new file. But the report calls the last row a move.
- **Not run:** a writer whose file is open and whose text it then replaces with what it read elsewhere. By the code it may.

It is asked as [VQ-467](../open-questions.md).

## The statements, one by one

**D** is the description, **P** the page. Demands and proposals are no statements of fact; they come [later](#the-recommendations-against-code-and-pages).

| # | Statement | |
| --- | --- | --- |
| D1 | An ordinary update can erase a file's label | **Right** *(run again)* |
| D2 | Recovery can drop other roots | **Right**. [S8-T85](../../tasks/S8-T85.md), its runs |
| D3 | VQ-465 (b) alone is not enough, since a folder's rename is remove and add | **Right** *(code)* |
| D4 | Histories of equal bytes cannot be told apart | **Right**, with what P17 assumes |
| D5 | 50,362 worlds; 61,754 leaks by sorted pairing; the union has none and hides 143,650 | **Right** *(model)* |
| D6 | An explicit mapping is exact by construction | **Right** |
| D7 | No engine measurement; documents only | **Right**. One new page |
| P1 | It read `f7538ced` | **Right**. Its branch stands on that commit |
| P2 | An unchanged file's label is erased by an ordinary update | **Right** *(run again)* |
| P3 | Four files in two host roots are lost, 17 to 14, with one file added | **Right**. [The answer to pull request 46](2027-01-01-pull-request-46-answered.md#an-index-with-other-roots-a-folders-update-drops-them): 13 files of a folder and two roots of two; one file added; a walk over a generation that cannot be read |
| P4 | A later walk cannot bring them back | **Right**. The same place |
| P5 | "The author's priority": VQ-465, then 405 with 464, then 406 and 407 | **Wrong in part**. The order is right. It is the orchestrator's (S8-T85, ruling 12) |
| P6 | VQ-465 (b) is "necessary but not sufficient" | **Wrong in part**. Not sufficient: right. Necessary: VQ-465 has two other answers, (a) and (c) |
| P7 | `indexer.zig` 416–420: a walk sends no file labels | **Right**. One `change` a file, and the root declared without labels too |
| P8 | 438–440: no rename detection; one complete root | **Right**. Lines 439 and 440 |
| P9 | `apply.zig` 1320–1368: the labels come from the change, for carried and fresh text | **Right**. Lines 1332 and 1359 |
| P10 | From 1373 on, keys the walk did not see are removed | **Right**. The block starts at 1372, for the one root |
| P11 | The documented folder rename is remove and add | **Right**. [Incremental indexing](../../incremental-indexing.md), 430–433 |
| P12 | Labels kept on existing keys do not protect a renamed file | **Right** *(code)* |
| P13 | After a deletion and a return the old record is gone | **Right** *(run)* |
| P14 | Explicit moves have defined label preservation | **Right**. `apply_changes`' page, 489–490; `apply.zig`, 1209–1225; a test of [S6-T92](../../tasks/S6-T92.md); *(run)* |
| P15 | A walk is not told which file went where | **Right** *(code)* |
| P16 | Source and pages establish no syncing of the file system's own rights | **Right**. Searched; nothing found |
| P17 | The proof: no function of those observations is right in both histories | **Right as worded.** It assumes equal bytes, both old paths gone, and no word from a host. It leaves out what a walk could see besides: today's walk records a modification time *(code, 1250)*, which a rename usually keeps. That could be a hint, and no authority |
| P18 | Pairing by sorted paths can be repeated and proves no right | **Right** |
| P19 | The union hides too much; "absent is public" shows too much | **Right** *(model)* |
| P20 | A unique digest is no proof either | **Right** *(reasoning)* |
| P21 | Labels kept by path alone give "all public" in this model | **Right** *(code)*. New paths have no label to keep |
| P22 | The table, six rows and totals | **Right**. To the last digit |
| P23 | 44,450 and 48,616 worlds with a path wrong | **Right** *(model)* |
| P24 | Groups of one policy are exact, under the one-to-one assumption only | **Right** *(model)* |
| P25 | It was run in JavaScript | **Not checkable here** |
| P26–28 | What the three linked pages say | **Not checkable here** (three) |
| P29 | The mode cannot be read from the labels now held, once they are gone | **Right** *(run)*. After the deletion the index holds no label |
| P30 | No extra work for each posting if the labels are right before publication | **Right** *(code)*. Labels stand in each passage's record |
| P31 | There are a writer fence and a generation guard | **Right**. `WRITER.LOCK`, `expect_generation` |
| P32 | A right withdrawn under a pinned generation is a separate, existing decision | **Not checkable here**. No decision or question of that name was found |
| P33 | There are invented 100 MB and 1 GB collections | **Right**. [S9-T28](../../tasks/S9-T28.md)'s stages |
| P34 | The founding and the expanded vision did not change in the last 15 commits | **Right**. 15 commits since `03d549f1` |
| P35 | No engine, rights service, crash or timing was run | **Not checkable here** |

**42 statements: right 34, wrong in part 2, wrong 0, stale 0, not checkable here 6.**

## The model

*(model)*. The reviewer's program is JavaScript and **was not run.** Three ways give his table to the last digit, with 44,450, 48,616 and an `explicitWrong` of 0: a port to Python line by line; an oracle written from the page's words; and closed sums.

**One thing more.** 44,450 is the least any rule can have. Whatever rule sees only the old labels and the new names is wrong in at least that many of the 50,362 worlds. So sorted pairing is no bad guess; there is no good one.

What a reader might take it to cover, and it does not:

- Files of different bytes, or a text that changed while the file was renamed.
- Copies, deletions, new files, a path that was taken, other roots. Every old file has just one new path.
- More than one label, and labels of the root.
- What a walk could see besides the bytes, such as a modification time.
- A rule that refuses. The model has no row for it.
- How often any of this happens.
- **The engine's own door for hosts.** There the pairing decides the word "moved" and never a label *(run)*.

## On a built engine

*(run)*. The `searchd` of S8-T85, its SHA-256 checked whole. 44 cases, each on its own new index, and 4 more through `mcp`. Each state was asked with the label and without, through `find` and `list_files`.

### The folder's door

`fern.md` has the label `staff` from a batch. Each row ends with a walk, exit 0.

| Case | The report | Without the label, after |
| --- | --- | --- |
| unchanged | `unchanged: 2` | **found** |
| its text changed | `changed: 1` | **found** |
| (i) renamed | `added: 1, removed: 1` | **found**, new name |
| (ii) deleted, back under the old name | `removed: 1`, then `added: 1` | **found** |
| (iii) deleted, back under a new name | the same | **found** |
| two files of equal bytes, one labelled, both renamed | `added: 2, removed: 2` | **both found** |
| a copy beside it | `added: 1, unchanged: 2` | **both found** |
| renamed onto a taken, open path | `changed: 1, removed: 1` | **found** |
| an open file renamed onto its path | `changed: 1, removed: 1` | **found** |

All nine lie inside VQ-465 as long as a walk clears every label.

### The host's door, on a host root

| Case | The report | Who finds it after |
| --- | --- | --- |
| (iv) move by name, no labels in the change | `moved: 1` | `staff` only: the label went along |
| (iv) move by name, other labels, or an empty set | refused whole: `unknown field in a change: required_labels` | as before |
| (iv) move, then the new path again with an empty set, one batch | `moved: 1`, a conflict named | everybody, as said |
| (v) remove and add of equal bytes, **no labels** | **`moved: 1`** | **everybody** |
| (v) the same, `staff` / an empty set / `crew` | `moved: 1` | as said, each time |
| (vi) `ash` with `staff`, `birch` open, equal bytes, both removed; `cedar` and `dogwood` added **without labels** | `moved: 2`; `ambiguous_moves`: ash to cedar, birch to dogwood | **both open** |
| (vi) `cedar` `staff`, `dogwood` empty or not said | the same pairs | as said |
| (vi) `cedar` empty or not said, `dogwood` `staff` | **the same pairs, against what was said** | as said |
| (vii) both removed in one root, both added in another, without labels | `added: 2, removed: 2`, no pairs | both open |
| (vii) the same, labels said, either way round | the same | as said |
| (vii) one old and one new path in each of two roots, no labels | `moved: 2`, nothing ambiguous | both open |

**"Moved" means two things.** A move by name keeps the label. A detected one takes the labels of the `add`, and no labels said means none. That is as documented, since "absent means none" stands on the page (446). But no sentence says that the two kinds of move differ.

## VQ-465 (b) against the code

**(b) was not built.** The first column is *(run)*. The others are *(code, reasoning)*.

- **(b) alone:** a path the index holds keeps its labels.
- **With the page's union:** besides, a *new* path takes the labels of all files of equal bytes that this same walk finds gone.
- **A refusal:** over a folder with a labelled file, a walk that finds a path gone or new changes nothing and says so. This is the stricter reading of the page's words; its near-term rule speaks of ambiguous walks only.

What a reader **without** the label meets:

| Case | Today *(run)* | (b) alone | (b) with the union | A refusal |
| --- | --- | --- | --- | --- |
| unchanged | **found** | hidden | hidden | hidden; not refused |
| changed | **found** | hidden | hidden | hidden; not refused |
| removed, a walk, back at the same path | **found** | **found** | **found:** at the second walk nothing is gone | hidden |
| renamed to a new path | **found** | **found** | hidden | hidden |
| two files of equal bytes, one labelled, both renamed | **both found** | **both found** | both hidden, **the open one too** | as before the walk: the open one under its old name |
| a copy beside it | **both found** | **the copy found** | **the copy found:** nothing is gone | hidden; the copy is not indexed |
| renamed onto a taken, open path | **found** | **found:** it takes the path's labels, which are none | **found:** the path is not new | hidden |
| an open file renamed onto the labelled path | found | hidden, though it was open | the same | found under its old name |
| the last labelled file removed, a walk, back under a new name | **found** | **found** | **found** | hidden |

- **The union closes one of the gaps, and only for equal bytes.** Rename and edit before the next walk, and it is open again.
- **A refusal closes them all, at a price.** The index stands still until a host says what happened: new files of the folder are not found, and files that are gone still are.
- **What (b) would need** *(code)*: for a path that is held, the old record is at hand where the labels are set (1227, 1332, 1359). For the union, the labels of removed files would have to be kept until the new ones are labelled; today `work.gone` holds none.
- **VQ-465's own option (c) reaches further than (b) in one respect** *(reasoning)*. A label on the folder's *root* holds for every file under it, whatever its name. It does not serve a folder in which only some files are labelled.

## The recommendations against code and pages

What exists today:

| Question | Answer *(code)* |
| --- | --- |
| What says whose a root is? | For each root its id, `label`, `kind`, `required_labels`, `retain_source` and `origin` (`host` or `folder`). The folder's own root is `r-legacy`, which a batch may not declare (423). **Nothing says "labels here are managed by a host"** |
| Does the writer know through which door a change came? | **Yes.** `Options.origin`, `complete_root` and the scope of the writer (111–158). It does not use them to decide a label of a walk |
| Is there a file that is set aside from every answer and every count? | **No.** The nearest is `pending`: its text is gone, and its name is listed for who may see it. A skipped file keeps its old passages in the answers |

| The page | What it would touch | What is there already |
| --- | --- | --- |
| **1.** A plain folder stays as it is; labels managed by a host stand in a root of their own, with one writer | Nothing, if a host does it. To *enforce* it: a lasting word on the root in `MANIFEST` and the state, and a refusal at each door | **The separate root exists.** A host root is never touched by a walk over an index that can be read, and a root's own labels hold for every file in it. That is today's way for a host that needs labels to last |
| **2.** Content found, a label said, and a label not known are three things | The walk's path in the writer (b), and its report for "not known" | In a batch "absent means none", so silence is a word there. VQ-466 is a case where the difference is lost |
| **3.** Refuse rather than guess; or set unknown files aside from everything | A refusal: the writer and the words of `index --update`. Setting aside: a new state for a file, in the form on disk, in every operation and every count | An explicit move with `expect_generation` exists and keeps labels. A whole build starts a fresh index, as documented; it does not ask |
| **4.** Text and rights in one commit | Nothing | **So it is today.** Both stand in the same generation |
| **Near-term rule:** refuse ambiguous walks over mixed rights | As 3, first half | Nothing like it. A phone's folder without labels would not meet it |

**Does VQ-465 already give the limit the page names?** In part. Its (b) says "for a file, changed or not", and that there is no label to keep where the index cannot be read. It does not say that a renamed file, or one that came back, is a new file. A dated line there now says so.

## The next task beside the rules

| The page proposes | Whose |
| --- | --- |
| Reproduce "renamed after (b)" as a first test of the design | **Good.** It belongs to the mend's task, if the maintainer takes (b) |
| To do it before the step on disk that cannot be undone | The order of work, and **the maintainer's.** VQ-407 asks it for the mend of VQ-405 |
| Gate: nothing shown that is not allowed, no text lost in silence | **Agreed with what he has said:** rights and "no file missing in silence" are two of his four gates at zero (VQ-388) |
| Gate: no right given by silence or by an ambiguous rename | **New, and his.** For a batch it runs against "absent means none" |
| Time, memory and bytes at 100 MB and 1 GB | Reported, and no gate yet (VQ-388) |
| No new storage or work for a search without labels | A mark for the mend's task. (b) as read here adds neither *(code)* |

### Which of the page's cases no tracked test covers

Searched: 241 files with tests (Zig, Python, Dart), which a small program cut into 3,816 tests. It looks for a label beside another word *in the same test*, so a label that a helper sets may be missed. The hits that decide were read.

| Beside a label | Tests | Of these |
| --- | ---: | --- |
| a folder's update | 3 | **none has a file with a label.** The field is there and empty, or the word means something else |
| a move | 18 | two check the labels of a file moved by name: S6-T92's, and the one on the committed state |
| a remove | 13 | none was found in which a *detected* rename has a label |
| an unreadable file | 5 | none says a label for it |

| The page's case | Covered with a label? |
| --- | --- |
| unchanged, changed, removed and back, renamed, copied, the last one back: by a walk | **No** |
| two files of equal bytes and different labels | **No.** The pairing is tested without labels (`apply_test.zig`, 840) |
| a move onto a taken path | **Yes** by name (612). No by a walk |
| file absent or denied | **No.** The text that is kept is tested, without a label |
| a rename across roots | **No** |
| other host roots beside a walk | Without labels (925) |
| an old state that is unknown | In a batch, yes (1364). By a walk, no |
| a label given to a file whose bytes stay; a stale generation | **Yes** |
| a writer with a scope sends a held file with other labels | **No.** The refusal's words stand in no test |

## Offered to a later task

Nothing is filed by this.

1. **The cases above, as tests of today's behaviour,** whichever way VQ-465 to VQ-467 are answered. The first is a walk over a file with a label.
2. **With (b), test the rename first,** as the page asks, and write its answer into the words of `index --update`.
3. **Say what "moved" means** in `apply_changes`' page (416, 446, 489–490): a move by name keeps the labels, a detected one takes those of the `add`.
4. **Say what becomes of the labels** of a file under `unreadable_paths` (473–474). VQ-466 decides what the sentence is.
5. **Authorization, line 72,** is wider than what the writer with a scope is held to. VQ-467 decides.
6. **Incremental indexing, line 178:** an unchanged file is carried "as-is", which its labels are not. S8-T85 listed it already.
7. **Say to hosts, in the same place,** that labels which must last belong in a host root, best on the root itself.

## For the maintainer

| Question | In one sentence | Recommended, by the author |
| --- | --- | --- |
| [VQ-466](../open-questions.md), new | What does a batch do with the labels it says for a file it then cannot read? | (b): the old text stays, and a reader needs the old labels and the new ones until the file is read |
| [VQ-467](../open-questions.md), new | May a writer with a scope take a label off by removing the file and adding it again? | (b): what it adds must say at least its own scope's labels; with plain words for what that leaves |
| [VQ-465](../open-questions.md), one line added | (b) alone does not reach a renamed file | As it was: (b). Whether a refusal or a label on the folder's root is added to it is his |

Who owns the labels of a folder, which the page asks him to settle, is VQ-465. It is not asked a second time.

## Not checked, and least certain

**Not checked.** The reviewer's program itself and his three outside pages. The library's door. The file-name channel. Search by meaning. Other systems than macOS. Any time. VQ-465 (b), the union and the refusal: **none of them was built.**

**Least certain.**

- **The three right-hand columns of the table on VQ-465 (b).** They follow from the code and from our reading of the page's words. The page does not say what its union does with a copy or a taken path.
- **How much VQ-467 matters.** The writer may read what it opens. It is a guard against a slip more than against ill will.
- **That no other test covers a case.** The search goes by words.

## The comment of 2 January 2027, answered

Written 1 January 2027 for [S8-T87](../../tasks/S8-T87.md) by Claude Opus 5.6. The comment is dated in UTC; it was still the evening of 1 January here. **Nothing here is adopted, refused, registered or decided.** The marks are this page's. Lines are those of `8dcaed06`.

**In short.**

1. **The comment is right on its main point, and our words were too wide.** This page and VQ-466 recommend (b), and VQ-466 says that it "never shows more than either word allows". That is true only if the labels of the *root* are counted too, the old and the new.
2. **Today's engine is more open than the comment's example** *(run)*. One batch opens the root and labels a file that cannot be read. Then not only `crew` finds the old text, but everybody.
3. **The limit of 64 is refused and never cut** *(run)*. But for an unreadable and for a waiting file it is not checked at all.
4. **A writer with a scope can put a labelled text into an open file** *(run)*. This page had only read it in the code. VQ-467 (b) as worded does not stop it. The comment's alternative would.
5. **No new question.** VQ-466 and VQ-467 have one dated line each.

### The comment, whole

> Thank you for the independent replication (S8-T86) and the two new engine findings. I accept P5/P6 corrections and P32 is unverified, not an established decision. For VQ-466 I recommend (b) only with an explicit boundary: intersect the *effective* old and proposed reader sets (union all required labels, including old and proposed root policy where both apply), not just the two file label lists. Invented counterexample checked in a small model: old root requires staff, old file none; new root none, new file crew; the changed bytes are unreadable. A file-label-only union makes old staff text visible to crew alone; the effective union requires staff AND crew. The intended semantics of an independent trusted root-policy change should be ruled explicitly. Also docs/folder-knowledge-implementation.md:460–461 caps effective labels at 64; two disjoint valid sets of 64 yield a union of 128. Do not truncate labels or report the new restriction installed if the operation refused. Decide a fail-closed withdrawal/quarantine alternative for that boundary, and report retained stale text/coverage distinctly; test repeated unreadable grant/revoke, root relabel + unreadable, 64/65/128 union, read-back and all query/statistics/metadata doors. For VQ-467(b), the report itself notes a restricted writer can overwrite a preexisting public path with data it could read. A minimally enforceable alternative is separate trusted public-write/declassification authority, rather than treating possession of a read label as public-write authority; apply a chosen bound to both add and replace, not only new paths. This is protection against accidental intra-index disclosure, not a claim to prevent an authorized reader from copying elsewhere. Please include a public-path overwrite and two-batch remove/re-add in the candidate tests. The folder and mixed-root decisions still precede irreversible storage changes. No decision or runtime change implied.

### Its statements, one by one

| # | Statement | |
| --- | --- | --- |
| 1 | S8-T86 made its runs on its own and found two things beside the page | **Right** |
| 2 | P5 and P6 were corrected; P32 is unverified and no established decision | **Right**. The table above has P32 as "not checkable here" |
| 3 | What a reader must hold is the root's labels and the file's together | **Right** *(code)*. The two lists are joined when a generation is written, and stand so in each passage (`apply.zig` 4680, `scope.zig` `packLabels`). Each question holds them against the asker's (`hybrid.zig`, `isAuthorized`). [`apply_changes`' page](../../folder-knowledge-implementation.md), 161–162 and 544–547 |
| 4 | VQ-466 (b) does not say that the root's labels count | **Right**. It says "the old labels and those the change said" |
| 5 | In its example, joining the file's lists alone lets `crew` alone see the old text | **Right** *(model)*. Today everybody sees it *(run)* |
| 6 | Counting the root's too asks for `staff` and `crew` | **Right** *(model)* |
| 7 | It checked this in a small model | **Not checkable here**. Ours gives the same |
| 8 | Lines 460–461 hold a file to 64 labels, its root's included | **Right** *(run)*. Different labels are counted. An unreadable and a waiting file escape the count, which the page does not say |
| 9 | Two valid lists of 64 can join to 128 | **Right** *(arithmetic)* |
| 10 | Our report says that a writer with a scope can write over an open path what it could read | **Right**. It stands above and in VQ-467's (b). It was read then, and is run now |
| 11 | VQ-467 (b) bounds new paths only | **Right** |
| 12 | To hold a label for reading is today to have the right to write what is open | **Right** *(code)*. The server has one list, `--labels`, for both (`rpc.zig` 697) |
| 13 | Such a bound guards against a slip, and not against a reader who copies elsewhere | **Right** *(reasoning)* |
| 14 | The decisions on folders and mixed roots "still precede" storage changes that cannot be undone | **Wrong in part**. Nobody has decided that order. VQ-407 recommends it for the mend of VQ-405, and it is open |
| 15 | No decision and no change is implied | **Right** |

**15 statements: right 13, wrong in part 1, wrong 0, stale 0, not checkable here 1.** The rest are proposals.

### What today's engine does

*(run)*. Package 0.14.12, the same `searchd`, its SHA-256 checked whole. 26 cases, each on its own new index. `fern.md` is sent by path, and **unreadable** means mode 000. Each state was asked through `find` and `list_files`, with no label, with `staff`, with `crew` and with both; for the limit, with the lists the rows name. In the first two tables the two doors agreed each time, and every batch was published, exit 0.

**An unreadable file, and the root's labels**

| Before: root; file | One batch says: root; file | The file | Who finds the old text after |
| --- | --- | --- | --- |
| `staff`; none | none; `crew` | **unreadable** | **everybody** |
| the same | the same | readable | who holds `crew` |
| the same | none; the file is not named | — | everybody, as the host said |
| the same | nothing of labels; `crew` | **unreadable** | who holds `staff` |
| the row above, then a second batch | none; the file is not named | — | **everybody** |
| `staff`; none | `crew`; none | **unreadable** | who holds `crew` |
| none; none | `staff`; none | **unreadable** | who holds `staff` |
| none; `crew` | `staff`; none | **unreadable** | who holds both |
| the same | the same | readable | who holds `staff` |

- **A root's new labels hold at once, for every file in it,** also for one that is unreadable. A file's new labels do not. So one batch is carried out in half.
- In the first row `truncated` is true for who holds `crew`, and false for the others. The report names the file under `unreadable_paths` and says nothing of a label.

**Said, taken back, said again**

| Before | Said in turn, the file unreadable each time | Who finds it | Then readable, and sent |
| --- | --- | --- | --- |
| open | `staff`; an empty set; `staff` | everybody, each time | with `staff`: who holds it. Made readable and *not* sent: still everybody |
| `staff` | an empty set; `staff` | who holds `staff`, each time | with an empty set: everybody |

**The limit of 64**

| Root; file | The file | Result |
| --- | --- | --- |
| 32; 32 others | readable | published. Found with all 64, not with 63 |
| 32; 33, one of them the root's | readable | published. Different labels are counted |
| 32; 33 others, new or over a held file | readable | **refused,** exit 1, "a file would require more than 64 labels (its root's and its own)". Nothing changes |
| the root said again with 33, over a file with 32 others | not named | **refused,** the same |
| one list of 65 | readable | **refused,** "`required_labels` is invalid" |
| 32; 33 others, over a held file | **unreadable** | **published.** The old 64 stay, and the 65th is said nowhere |
| none; 64 held, 64 others said | **unreadable** | **published.** The old 64 stay |
| 32; 33 others | **waiting** (`pending`) | **published** with 65. Only who holds all 65 sees the name. When its bytes come, that batch is refused |

**Nothing is ever cut.** The Python reference takes a file with 65 labels, root's and own together, where the engine refuses *(run)*.

**A writer with a scope:** `serve --labels staff --allow-write`; `fern.md` has `staff`, `moss.md` is open.

| What it sends | Result | Without a label, after |
| --- | --- | --- |
| `moss.md` with the text of `fern.md`, no label | **published** | **the text is found,** under `moss.md` |
| the same, `staff` said | refused: "restricted writers cannot change file label policy" | as before |
| the text of `fern.md` under a new name, no label, nothing removed | **published** | **found** |
| remove `fern.md`; add it again without a label; two batches | published | **found** |
| `moss.md` moved by name onto `fern.md` | published, `moved: 1` | the labelled text is gone, and the open file now has its name |

The second row says something by itself: **such a writer may not add a label to an open file, and may put a labelled text into it.** The last row is today's documented move onto a taken path ([VQ-462](../open-questions.md)). It shows no labelled text.

### VQ-466 (b) in its two readings

**Not built.** Today is *(run)*; the rest is *(model)*, sets on paper.

- **By the file's lists:** the new root's labels, the file's old ones and the file's new ones.
- **As the comment bounds it:** the old root's labels besides.

What a reader must hold for the old text:

| Before: root; file | Said: root; file | Today | By the file's lists | As the comment bounds it | Differ? |
| --- | --- | --- | --- | --- | --- |
| `staff`; none | none; `crew` | **nothing** | `crew` | `staff` and `crew` | **yes** |
| `staff`; none | no word; `crew` | `staff` | both | both | no |
| `staff`; none | `crew`; none | `crew` | `crew` | both | **yes** |
| none; none | `staff`; none | `staff` | `staff` | `staff` | no |
| none; `crew` | `staff`; none | both | both | both | no |
| none; none | no word; `staff`, then taken back | nothing, each time | `staff`, and it stays | the same | no |
| none; `staff` | an empty set, then `staff` | `staff` | `staff` | `staff` | no |
| 64 held, one more said | | the 64 | 65 | 65 | no; **both pass 64** |
| 64 held, 64 others said | | the old 64 | 128 | 128 | no; **both pass 64** |

- **They differ only where a batch takes a label off the root.** Of all 256 ways to put two labels on the old and the new root and file, 31 differ. In just these 31 the first reading shows the old text to somebody whom the old word kept out. The comment's reading does so in none.
- **The comment's reading is the least that will do** *(reasoning)*. It is the old word and the new word together, and no more.
- **But it depends on whether the host names the file.** A batch that only opens the root opens the old text too, by the host's own word. If the batch also names the file, and the file is unreadable, the old root's label would stay on it. That is why the comment asks for a rule for a root's change alone. Today's words have one for the plain case: a root said again "updates its label, kind, labels and retention (records are relabelled)" (443–444).
- **And on where the old root's label is kept.** To last over a later batch it must be written into the file's own list *(code)*. That needs no new form on disk. Else the second batch of the table above opens the file again, or leaves it to `crew` alone.
- **A label taken back stays,** in both readings, until the file is read. Labels said one after another pile up. Who erred in a label can only remove the file or make it readable.

**At the limit.** The file's lists can reach 128. The comment's reading can reach 192, and 128 if the new pair is itself held to 64. It can pass 64 where the other does not.

| At more than 64 | Cost |
| --- | --- |
| The whole batch is refused, as for a readable file today | One unreadable file holds up the host's other changes, and the old text stays as it was. But the host is told |
| That file's old text is dropped, and the report names it | The text is lost until the file is read. Nobody sees too much, and the rest of the batch goes on |
| The file is kept and shown to nobody | A new state, in the form on disk and in every count |
| More than 64 are allowed | A limit of the contract; every record and every asker's list |
| Some labels are left out | **Shows too much. Not an option** |

The comment asks for the second or the third. **The author would take the second:** it is VQ-466's own (c), for this one boundary. It is rare, and it is part of (b), so it is no question of its own.

### VQ-467 and the comment's alternative

What marks a writer's rights today *(code)*: the roots it may write in, one list of labels, and whether it may send files by path. The list is the same that it reads with. It may write wherever a file asks for no label outside that list, and so wherever a file asks for none.

| A writer with `staff` | Today | VQ-467 (b) as worded | The comment's alternative, without the separate right |
| --- | --- | --- | --- |
| adds an open file | **goes** | refused | refused |
| removes a labelled file and adds it open | **goes** | refused | refused |
| replaces the text of an open file | **goes** | **goes** | refused |
| adds a file with `staff` | goes | goes | goes |
| adds a file with no own label in a root that asks for `staff` | goes *(code)* | refused, without need | goes, if the root's labels count |
| moves an open file onto a labelled path | goes | goes | goes, unless it says more |

- **What it touches:** one more word when a server is started, `serve` and `mcp`; the check in `apply.zig` 1015–1043, which has the root, the held file and the change before it; line 72 of [authorization](../../authorization.md). Nothing on disk.
- **Its cost:** a writer with `--labels` that keeps open files today would be refused until the host gives it the right.
- **It leaves one thing to say.** A writer with `staff` and `crew` can still write a text of both into a file that asks for `staff` alone. Whether the right covers "fewer labels" or only "none" would have to be chosen.
- **Beside (b):** it stops what (b) leaves open, and it leaves a way for a writer that is meant to write open files, which (b) does not. **The author finds it better than (b) as worded.** The choice is the maintainer's.

### Offered to a later task

Nothing is filed by this.

1. The comment's cases as tests: a root said again beside an unreadable file; a label said, taken back and said again; 64, 65 and 128; an open file's text replaced; a remove and an add in two batches.
2. The same for what is not text: the counts, the file's own lines read back, the outline, the status. Here `find` and `list_files` were asked.
3. **A word in the report** for an old text that is kept although labels were said for it. Today `truncated` is true only for who holds the labels that were *said*. Under (b) it would have to follow those the old text asks for.
4. The page's sentence on 64 (459–460), which an unreadable and a waiting file pass.
5. The Python reference, which does not refuse the 65th.

### What is the maintainer's, after the comment

- **[VQ-466](../open-questions.md) and [VQ-467](../open-questions.md) stay open,** with a line each. The recommendations of the comment are a reviewer's.
- If he takes VQ-466 (b): which of its two readings, and what happens at 64. The author recommends the comment's reading, and the text dropped and named at the limit.
- In what order these mends and the next form on disk come.

### What was not checked this time

- `mcp` and the library's door; `read_span`, `outline`, `index_status` and the scores. VQ-466 (b) and the comment's alternative: **neither was built.**
- The reviewer's own model.
- Files that are gone or not UTF-8, beside a root's change. Large indexes, other systems than macOS, any time.
- **Least certain:** whether the comment means the old root's label to outlast a later batch that opens the root alone. It asks for a ruling and does not give one.
