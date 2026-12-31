# Incremental updates: what a change should write and read

**Status: Proposed. Nothing here is adopted or built.** Part of the [design](README.md). Written 31 December 2026 for [S8-T56](../../tasks/S8-T56.md) by Claude Opus 5.6, against package 0.14.11. It goes further than step 2 of [small writes](small-writes.md) and differs from it in places it names.

Marks: *(code)* read in today's engine; *(measured size)* the size of a file that exists; *(measured)* taken by a run whose record is named; *(model)* arithmetic of [`update_cost_model.py`](../../../scripts/research/update_cost_model.py) on measured sizes, **no measurement of an engine**; *(arithmetic)*; *(reasoning)*.

## In short

1. Today one changed file writes the whole index: 238.7 MB at the ladder's 100 MB stage, 2,355.9 MB at 1 GB *(model; at 1 GB also measured)*. It reads nearly all of it too.
2. **Proposed: today's index stays as it is, and a second, small index of the same form lies beside it.** It holds every file changed since, and is written whole at each update. A short list says which files of the large one no longer count. `MANIFEST` binds all three.
3. One changed file then writes 3.8 MB and 11.9 MB, the large rewrites spread in *(model)*. About half of that is the rewrite of the large part, once in 120 and in 384 updates.
4. **All seven sections go into the small part,** the list of read files and the file names among them. Any one left whole would follow the library again.
5. A file is marked dead **as a whole and never passage by passage**. No stale passage can then live on beside a new version.
6. **First step: a question over two parts answers bit for bit as over one.** It needs no form on disk and no decision. It saves nothing, and all the rest falls if it fails.
7. A third part between the two brings 11.9 MB to 2.5 MB *(model)*. The form should allow it from the start; the writer need not make it.
8. Eight segments, merged by the rule as drawn, write **more** than two parts at 1 GB: 30.1 MB *(model)*.
9. What gets worse: a question joins two parts, and removed text stays on the disk until the large part is rewritten.
10. Five questions go to the maintainer: [VQ-399 to VQ-403](../open-questions.md#questions-of-the-design).

## What today's engine does

**No update carries a wrong answer that this reading found.** One documented difference from a fresh index stands [below](#the-exceptions).

`applyParsed` in [`apply.zig`](../../../zig/src/core/apply.zig) takes the writer's lock, opens the last generation (`openPrevious`), makes tables of all files (`loadPrevious`), applies the changes, writes everything (`buildGeneration`) and publishes (`publication.publishDecoded`). Only named files are analysed. Then all is written *(code)*.

| File | Holds | 100 MB stage | 1 GB stage, way a | One changed file today |
| --- | --- | ---: | ---: | --- |
| `documents` | Every passage's text, lines, id, labels; the table of files | 115,369,744 | 1,160,510,580 | **Read and written whole** (`segment.inspect`, `segment_v5.encodeStreamed`) |
| `lexical` | The words and their lists, places, lengths | 69,190,034 | 669,928,759 | **Read and written whole**, and 0.72 of its size again as scratch (`mergeStreamedMode`) |
| `source` | What no passage holds of a file; line maps; SHA-256 | 2,147,666 | 21,696,694 | **Both**, records carried (`source_v2.encodeMarked`) |
| `profile` | Kind, dates, headings of a file | 910,870 | 9,158,339 | **Both**, fields carried (`profile_section.encode`) |
| `filenames` | The catalogue of names, each tied to a passage's number | 615,941 | 6,241,048 | **Written whole**, not read (`buildFilenames`) |
| `filename-lexical` | The names' words | 122,472 | 1,112,646 | **Both**: copied when paths and labels stay (`carryLexical`). Else made anew from every name, and not read |
| `state` | A record of each file read, for the writer only | 262,633 | 2,656,281 | **Both** (`decodeSectionInto`, `encodeSectionRefsScratch`) |
| `MANIFEST` | Names and checksums of the others, roots, names that wait or were left out | 991 | 992 | **Both** |
| `INDEX-STATE.json` | A pointer | 94 | 94 | **Written** (`savePointer`) |
| **Together** | | **188,620,445** | **1,871,305,433** | |

All sizes are *(measured size)*. 100 MB: 7,288 files, 101,314 passages ([S9-T28](../../tasks/S9-T28.md)). 1 GB: 73,773 files, 1,036,061 passages ([the stage's page](../../../benchmarks/ladder/1gb/README.md)). The model counts each byte once; the code reads some files twice.

Three more facts the design leans on *(code)*:

- **The number of a passage is its place in path order.** A file that sorts first moves every number, so every list of the words is written anew. That is why nothing can stay today.
- **A root's labels are packed into each passage's record** (`scope.packLabels`). One label on a root touches all its files.
- **An open reads `documents` and `lexical` whole for their checksums** (`snapshot_open.loadEngine`): 1,830.4 MB at 1 GB *(measured size)*, after every update that a host wants to see.

## What "incremental" must mean

Rules that a test can hold. "Follows the change" means: ten times the library, the same change, about the same figure.

| | Rule | Today |
| --- | --- | --- |
| I1 | **Analysis** follows the change: only the text of changed files is cut and analysed | **Met** through `apply_changes` |
| I2 | **Nothing changed, nothing written** | **Met** ([CAP-28](../../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md)) |
| I3 | **Bytes written** by an ordinary update follow the changes since the last fold, never the library | No: all |
| I4 | With every fold spread in, the mean may grow with the **square root** of the library, and no faster | No: with the library |
| I5 | **A fold** may write the library. It is rare, it is announced, and a host can choose its hour | No: every update is one |
| I6 | **Bytes read** at an update follow the change. A search in a sorted table is allowed | No: nearly all |
| I7 | **Memory** at an update follows the change; at a fold it has a stated limit | No: tables over all files, and about 2.3 MiB for each 1,000 files ([what an update holds](../../incremental-indexing.md#what-an-update-holds-in-memory-s6-t34)) |
| I8 | **Time** at an update follows I3, I6 and I7. Not modelled here | No |
| I9 | **A question** pays for the parts there are, at most a fixed number, and never for how many updates there have been | **Met**: one part |
| I10 | **An open** reads what is new to this handle, and a head that does not grow with names that wait, names left out, blank files or roots | No |
| I11 | **No record of an untouched file changes,** wherever the changed file sorts | No |

**The folder command breaks I6 in any shape.** `searchd index --update` reads and hashes every file of the folder, since a time stamp decides nothing *(code, `indexFolderIncremental`)*. At 1 GB that is 1,000 MB of the user's files. Only a host that names its changes gets an update whose reading follows them. This design leaves that open.

## The shapes

A **part** is a small index: all seven sections, complete in itself, never changed once written. The **base** is the largest part. A **fold** writes several parts as one.

| | Shape | An update | A fold |
| --- | --- | --- | --- |
| **(a)** | Today | Writes all | Every update |
| **(b)** | **Two parts:** a base and one small part | Writes the small part whole, with all files changed since the last fold | At about √(2·N·k) files in the small part (N files, k changed at once): [HYP-2](../research-track/hyp-2-a-small-delta.md)'s rule |
| **(c)** | **Segments,** eight at most | Writes a new segment with the changed files | Merges by the rules [as drawn](small-writes.md#merging), or by levels |
| **(d)** | **Three parts:** a base, a middle and a small one | As (b) | The small part into the middle one, that one more seldom into the base. It is (b) done twice |

(d) was not in the brief. It is the simplest thing between (b) and (c): the same writer and the same join, one part more.

### Section by section

**One answer serves nearly all sections: a part holds its own.** Then a place inside a section never needs to know another part. Four things want an answer of their own.

| Section | (b) two parts | (c) and (d) | Its own answer? |
| --- | --- | --- | --- |
| `documents` | Changed files' passages in the small part. The base's file stays | One for each part | No |
| `lexical` | Its own words, lists and numbers, which count inside the part | One for each part | No. A word is looked up once in each part |
| `source` | Its own records | One for each part | No |
| `profile` | Its own records | One for each part | No |
| `filenames`, `filename-lexical` | Its own catalogue. An entry names a passage of the same part | One for each part | No. About 100 bytes a file against the state's 36 *(measured size)*: it must not be forgotten |
| `state` | **A state for each part.** A record finds its file by a place in *its own part's* `source`, 36 bytes, today's form | One for each part | **Yes.** [Small writes](small-writes.md#on-disk) has one state for the whole index: then 2.66 MB are written at each change, 73,773 records for one file |
| **Which files are dead** | One list for each older part: the file's place in its table of files, and in its state | The same | **Yes, new** ([below](#the-list-of-dead-files)) |
| **A root's labels** | In `MANIFEST` only. A record keeps the file's own labels | The same | **Yes.** Left in the records, one label writes the whole root in every shape |
| **Names that wait, were left out, are blank** | In the state of the part that holds them; `MANIFEST` keeps counts for each set of labels, as [the store](store.md#4-counts-per-set-of-labels) has them | The same | **Yes.** Left in `MANIFEST`, 143 bytes a left-out name *(measured size)* are written at each update and read at each open |
| `MANIFEST` | Names the parts, lists, roots, next free numbers | The same | About 2 KB |

### What each change does

For (b). In (c) and (d) "the small part" is the newest one.

| Change | Written | Read, beside `MANIFEST` and the last small part | What a fresh index has |
| --- | --- | --- | --- |
| **Added**, wherever it sorts | The small part, `MANIFEST` | Is the path in the base? | The same files. No other file's record moves |
| **Text changed** | The same, and the list of dead files | Its old record in the base | The new version once |
| **Removed** | If in the base: the list alone. If in the small part: that part without it | Its old record | Nothing of it |
| **Renamed** | The file whole in the small part under its new path, its old place in the list | Its passages in the base, if the host did not send the text | New path, new passage ids |
| **100 at once** | One small part, once | 100 lookups | |
| **A label on a root** | `MANIFEST` | Nothing | The same rights |
| **A label on a file** | As a changed text; the text is carried | As a rename | The same rights |

**A question** looks each word up in both parts, scores in each, and joins ([exactness](#exactness)). Each part has its first-use tables. What that costs in time is not known.

**An old reader** keeps its files by its mapping, as today. The base is one file for all generations between two folds, so it costs nothing more. After a fold the old base stays until the last handle on it closes: up to 1,871 MB more at 1 GB, as after every update today.

### The fold, and what bounds it

**A fold is today's update.** The base is "the generation before", the small part's files are "the batch". The merge that writes the lists in order exists and is tested *(code, `mergeStreamedMode`)*. So no second way of writing is needed.

[Pull request 40's answer](../reviews/2026-12-28-pull-request-40-answered.md) asks for a limit in bytes, apart for each cost. At 1 GB:

| What | One fold | Source |
| --- | ---: | --- |
| Written | 2,355.9 MB | *(model; batch 8 of way a wrote the same)* |
| Of it scratch | 484.6 MB | *(measured, batch 8 less its generation)* |
| Read | 1,882.8 MB | *(model)* |
| Highest memory | at most 1,336 MiB, a 63.5 MB request among it | *(measured, batch 8, the whole process)* |
| Kept for old readers | 1,871.3 MB | *(measured size)* |
| Time | 5.4 s for batch 8, with 47 MB of new text *(measured)*; about 4.0 s without *(arithmetic, [the stage page's line](../../../benchmarks/ladder/1gb/README.md#way-as-seconds-about-30-to-65-minutes))* | One laptop. A phone's is not known |

**So a fold's memory has no fixed limit in (b), (c) or (d).** It grows with the library, more slowly than a fresh build's 5,789 MiB. Only more bases of a bounded size change that: the units of pull request 40. They come last here, and only when a measured limit fails.

### Where a shape cannot keep answers equal

None of (b), (c), (d) forces an unequal answer *(reasoning)*. Two easy savings would, and are refused:

- **New passages with the last numbers.** The order of equal scores would change ([refused before](small-writes.md#alternatives-refused)).
- **Dead files left in the counts** until the next fold. The same passage would score differently.

## The list of dead files

[Small writes](small-writes.md#on-disk) drew a bit for each passage, and beside them corrections: how often each word of a removed passage must be subtracted. This design proposes less.

**A list of files, not of passages.** A file lies wholly in one part. So a dead file is one place in that part's table of files. About 6 bytes *(an assumption of the model)* and not 130 KB of bits at each update at 1 GB *(arithmetic: 1,036,061 / 8)*. A reader makes the bits in memory at the open.

**Two places for each file.** Readers know the table of files, the writer knows the state. A blank file whose text is not kept has no entry in the first, only in the second. So the list holds both, and "none" for a missing one.

**No corrections stored, at first.** Today's engine already counts a word over just the passages an asker may see (`scope.documentFrequency`, `Statistics`), exactly, from the word's list. **A dead file is a file that nobody may see.** Its passages belong to no group that counts. Then the same code gives the count of a fresh index *(reasoning)*.

- *What it costs:* the quick way for an asker who sees everything (`Folder.hidesNothing`) falls away in a part with dead files. The count is then taken from the list and not from the word's entry. A question reads that list anyway to score.
- *Where it could hurt:* near spellings and verb forms ask of many words whether any live passage holds them. `heldInScope` stops at the first *(code)*, so only words that live in dead files alone are read through.
- **Not timed.** If step 1 shows it too slow, stored corrections come back, with [VQ-212](../open-questions.md) and HYP-2's step 2c.

## Three ways for a record to find its file

Asked by [the answer to two later comments](../reviews/2026-12-31-two-later-comments-answered.md#three-ways-for-a-record-to-find-its-file). Records of **untouched** files that change *(model)*:

| Change | Place in the whole index (today) | A record that stands alone | **Place in its own part** |
| --- | ---: | ---: | ---: |
| A file that sorts first, 100 MB / 1 GB | 7,288 / 73,773 | 0 | **0** |
| A file that sorts last | 0 | 0 | **0** |
| A file removed, on average | 3,644 / 36,886 | 0 | **0** |
| A file renamed, on average | 2,429 / 24,591 | 0 | **0** |
| A fold | — | 0 | All in the folded parts, and they are written anyway |
| Bytes a record | 36 | 76 and the path | **36** |

**Proposed: the third, without a new kind of record.** The state lies in its part, so the record need not name the part. That settles the "lasting number" which [pull request 43's answer](../reviews/2026-12-30-pull-request-43-answered.md#what-the-incremental-design-should-take-from-the-page-and-the-comment) puts before any layout: a place in a file that never changes lasts as long as the file.

**Shared words, roots and label sets** are numbered inside a part as well. Nothing outside reads those numbers.

**A part's identity.** A number that only rises, never used again; the next free one is in `MANIFEST`. Each entry of the table holds the checksum of its file, and a list of dead files holds the checksum of the `documents` file it speaks of. So a list can never be read against another part. A fold writes the new part and drops the old ones **in the same `MANIFEST`**.

**No pages and no journal.** One small part, written whole, comes first. A journal would have to earn its recovery.

## Exactness

**The rule: an updated index answers every question as a fresh index of the same files: the same results, order, bits of the scores, ranks and citations.** Its files differ; its answers do not.

### The exceptions

All stand today:

- The state's history: where a file came from, a time the host gave, the generation's number. **What must agree:** root, path, size, hash, status, chunker, number of passages, labels.
- A file that could not be read this time keeps its old text; a fresh index has none.
- An import keeps the order of its input for equal scores until its first update.
- **A host's `move` between two kinds of file.** `move` takes no content and keeps the passages, by [its contract](../../folder-knowledge-implementation.md). If `a.md` becomes `a.txt`, the passages stay cut as Markdown *(code, `buildGeneration` carries `file.chunker`)*. A fresh index cuts them by lines. The next time the host names the file it is cut anew. Found in this reading; **no test of it was found, and no engine was asked.** It is [VQ-403](../open-questions.md#questions-of-the-design).

### One live version of each file

*(Asked by a later comment of the reviewer on pull request 44, 31 December 2026.)*

**His fact is right.** `chunker.chunkId` is the first 20 hex digits of a SHA-256 over path, first line, last line and text *(code)*. Two versions of one file with other text have other ids. So a check that no id lives twice cannot see an old passage beside a new version.

**The invariant is one of files:** *for each file key, which is root and path, the live passages are exactly those of the one version that `MANIFEST` and the state bind. If they bind none, there is none.*

**Today gives it free.** `buildGeneration` writes from one table with one entry a path (`work.files`), documents and state from the same pass. The table of files must rise strictly, so a path cannot stand in it twice ([record v5](../../documents-v5-source-v2-format.md#file-table)).

**Parts must add it, before `MANIFEST` is renamed.** Not as a hope that an answer would show it: in the probe of [pull request 44's answer](../reviews/2026-12-31-pull-request-44-answered.md#planted-faults) one more live version seldom changed one.

| Check at publication | (b) | (c), (d) |
| --- | --- | --- |
| **V1.** Every path in the new part is looked up in each older part. Found there means dead there | One lookup a file of the small part | One for each older part |
| **V2.** Every path the update removed, or renamed away, is dead in each older part and absent from the new one | The same | The same |
| **V3.** In the new part each file's passages, counted in `documents`, are the number in its state record; the SHA-256 in `source` is the state's | The small part only | The new part only |
| **V4.** Live files, live passages and their summed lengths, by adding up the parts less the dead, equal the last generation's figures with this update's changes applied | From the parts' heads and the lists | The same |
| **V5.** After a fold: the live paths before and after are the same list, and nothing is dead | At a fold | At every merge |

A check that fails ends the update. Nothing is published, and the last generation stays.

| The comment's case | In parts | Which check sees a slip |
| --- | --- | --- |
| **A replacement with no passages** | The new part holds a state record with 0 passages, and a table entry if the text is kept. The old place is dead | V1 over the *state*, V3, V4 |
| **A removal** | The old place is dead | V2, V4 |
| **A label changed on a root** | `MANIFEST` alone. No file gets a second version | V4. A test: no record repeats a root's label |
| **A rename onto an occupied path** | One new file; **two** dead places, the old path's and the old text's at the new path | V1 for the second, V2 for the first, V4 |

**Marking by file ends the counterexample itself:** the list has no way to say "the second passage is dead and the first is not". What is left to go wrong is a whole old file left alive, and V1 looks for just that.

**In a test,** a separate reader of the files, sharing no code with the writer, lists path, hash and passage ids of every live file and compares them with a fresh index's list after every change.

### What else must hold

| What | (a) today | (b), (c), (d) must state | Which test of today would notice a break |
| --- | --- | --- | --- |
| **Order of equal scores, `content`** | The passage's number, which is path order | The **whole record path as one string of bytes**, then the place in the file. Never the root apart, never a part's number | "S4-T16 rulings 2-4" and "S4-T11 ruling 2" compare files, so **none for parts**. New |
| **`both`, `filename`** | Record path | The same | None for parts |
| **The best passage of a file** | The smaller passage id | The same. Ids do not depend on parts | — |
| **`find`** | Root, then path, line, number | The same, over the joined list | None for parts |
| **`scan`, `list_files`** | Path order; a cursor names its generation | A merge of the parts' tables by path | None for parts |
| **Counts over what the asker may see** | Passages, words, lengths; in titles and file names each their own | Summed over parts as whole numbers, dead files out, before any division | "a hidden label domain inside one root is indistinguishable from absent in every payload" ([`apply_test.zig`](../../../zig/src/tests/apply_test.zig)): the pattern to copy |
| **Titles** | Made in memory from the paths (`title_field.derive`) | One for each part; files and lengths summed. The title's part is added to the file's best passage inside its part | None for parts |
| **File names** | Their own words and counts | The same way | "S4-T13 ruling 4", for files |
| **Folded, near and verb forms** | From the one dictionary | The candidates are the union over parts of words with a live passage. Any limit on their number falls **after** the union | None for parts |
| **Hidden or dead** | Hidden is left out before any offer | Dead is asked at the same place, before any offer, and left out of the counts | The label test, for hidden |
| **A file in one part** | — | **All passages of a file in one part:** its best passage and title are decided before the cut | V1 |
| **Join** | One list | Each channel's list joined over parts, then ranked, then fused **once**. The other channel's score comes from the passage's own part | VT-SEG-01, not written |
| **`collapse`** | Asks again, deeper, until enough are left | Over the joined list, not in one part. `also_in` looks in all parts | None for parts |
| **An import** | Order of the input; the first update writes path order | **An import stays one part. Its first update is a fold,** and ties move then, once, as today | "S4-T16 ruling 2: … records are out of path order", for files |

**Inside the engine** a result carries a passage's number (`document_index`). In parts it is a pair, part and number. No answer shows it today, and none should.

**A handle held open** goes on with its generation. That is so today.

## Safety

**Today's way is enough, and no second one is added:** new files are written and synced, the folder is synced, `MANIFEST` is renamed, the folder is synced ([publication](../../publication-recovery.md)). A file is never changed in place.

| Shape | Written before `MANIFEST` | What `MANIFEST` binds |
| --- | --- | --- |
| (a) | All seven sections | Each by name, length and checksum |
| (b), update | The small part's seven files, the base's list of dead files, the saved `manifest-N` | The same, **and the base's files, which stay** |
| (b), fold | As (a) | One part, no list |
| (c), (d) | The new part, the list of each part that lost a file; at a merge the merged part | All parts and lists |

- **A crash before the rename:** the last generation is whole. New files lie there unnamed; the next prune takes them, as now.
- **After it:** the new one is whole. All its files were there before.
- **A crash while the first small part is added** is no special case: the base is not touched.
- **State and searchable part come from one `MANIFEST`.** The state is never believed alone. So it is today.
- **Pruning** needs [the nine rules](store.md#2a-which-generations-stay-once-files-are-shared): files are now shared by generations. Today's prune would remove the base, since it knows an old generation only by its own `documents-N` *(code)*. **Without those rules (b) loses data.**
- **What gets weaker.** Today an update reads the last generation whole and so finds a damaged file. An update that reads little does not. The base is then looked at by name, length and head, and in full at each open and each fold. That is [VQ-402](../open-questions.md#questions-of-the-design).
- **After a power cut** on an Apple device [VQ-342](../open-questions.md) stays open. It weighs more: one base serves hundreds of generations.

## The model

[`update_cost_model.py`](../../../scripts/research/update_cost_model.py), with [its test](../../../tests/test_research_update_cost_model.py). All *(model)*. MB are decimal.

**Written for one update, the mean, with every fold spread in** (in brackets: of it, folds). No fold is left owed, but in the column "as drawn".

*100 MB stage: 7,288 files*

| Change | today | two parts | three parts | eight, merged as drawn | eight at most, by levels |
| --- | ---: | ---: | ---: | ---: | ---: |
| one file added, sorts last | 238.7 | 3.8 (2.0) | 1.2 (0.797) | 3.2 (3.1) | 0.546 (0.480) |
| one file added, sorts first | 238.7 | 3.8 (2.0) | 1.2 (0.797) | 3.2 (3.1) | 0.546 (0.480) |
| one file's text changed | 238.7 | 3.8 (2.0) | 1.2 (0.797) | 3.2 (3.1) | 0.556 (0.483) |
| one file removed | 238.6 | 2.0 (2.0) | 0.418 (0.414) | 3.1 (3.1) | 0.120 (0.109) |
| one file renamed | 238.7 | 3.8 (2.0) | 1.2 (0.797) | 3.2 (3.1) | 0.556 (0.483) |
| 100 files changed at once | 238.7 | 39.8 (19.9) | 27.9 (18.7) | 20.9 (17.8) | 27.2 (21.1) |
| one label changed on a whole root | 238.7 | 0.002 | 0.002 | 0.002 | 0.002 |

*1 GB stage: 73,773 files*

| Change | today | two parts | three parts | eight, merged as drawn | eight at most, by levels |
| --- | ---: | ---: | ---: | ---: | ---: |
| one file added, sorts last | 2,355.9 | 11.9 (6.1) | 2.5 (1.7) | 30.1 (30.1) | 0.675 (0.594) |
| one file added, sorts first | 2,355.9 | 11.9 (6.1) | 2.5 (1.7) | 30.1 (30.1) | 0.675 (0.594) |
| one file's text changed | 2,355.9 | 11.9 (6.1) | 2.5 (1.7) | 30.1 (30.1) | 0.740 (0.611) |
| one file removed | 2,355.9 | 6.1 (6.1) | 0.882 (0.871) | 30.1 (30.1) | 0.194 (0.140) |
| one file renamed | 2,355.9 | 11.9 (6.1) | 2.5 (1.7) | 30.1 (30.1) | 0.740 (0.611) |
| 100 files changed at once | 2,355.9 | 120.3 (62.0) | 55.4 (37.4) | 48.3 (45.3) | 39.2 (31.7) |
| one label changed on a whole root | 2,355.9 | 0.002 | 0.002 | 0.002 | 0.002 |

The ladder has one root, so "a whole root" is the library. The small figure holds only if a root's labels leave the records. Else every column is today's.

**Read for one update, the mean, without the folds** *(1 GB; at 100 MB a tenth to a quarter of it)*

| Change | today | two parts | three parts | eight, merged as drawn | eight at most, by levels |
| --- | ---: | ---: | ---: | ---: | ---: |
| one file added, sorts last or first | 1,864.0 | 30.1 | 25.6 | 24.4 | 27.1 |
| one file's text changed | 1,865.1 | 30.1 | 25.6 | 24.4 | 27.2 |
| one file removed | 1,864.0 | 24.4 | 24.4 | 24.4 | 24.4 |
| one file renamed | 1,864.0 | 30.1 | 25.6 | 24.4 | 27.2 |
| 100 files changed at once | 1,866.4 | 81.0 | 42.5 | 25.8 | 34.4 |

24.35 MB of each is one thing: the base's state and its table of sources, read whole to find a path. At 100 MB it is 2.41 of 4.2 MB for a changed text. [Step 4](#a-path-of-steps) takes that out.

**The fold alone, and what a question joins** *(one file's text changed)*

| | Parts at most | Updates between two folds of everything, 100 MB / 1 GB | One such fold writes, 100 MB / 1 GB |
| --- | ---: | ---: | ---: |
| today | 1 | 1 / 1 | 238.7 / 2,355.9 |
| two parts | 2 | 120 / 384 | 238.7 / 2,355.9 |
| three parts | 3 | 576 / 2,704 | 238.7 / 2,355.9 |
| eight, as drawn | 8 (mean 7) | no fixed cycle | 190.9 / 1,884.7, its largest merge |
| eight at most, by levels | 8 | 2,187 / 16,384 | 238.7 / 2,355.9 |

### What the figures say

- **Two parts bring nearly all of it:** 62 and 198 times less than today for one changed text.
- **The 100 at once is the weak row:** 6 and 20 times. A hundred files are 2.5 MB of index.
- **The worst update is as large as today's,** in every shape. It comes once in hundreds and not each time.
- **The rule of merging matters more than the number of parts.** As drawn, eight segments write 30.1 MB for a change at 1 GB. With single changes the rule "more than eight: merge the four smallest" soon takes in large ones. By levels eight would write 0.7 MB.
- **A short run hides that.** The registered program [`delta_model.py`](../../../scripts/research/delta_model.py), unchanged, gives eight segments 0.57 MB a change at 48,000 files after 20,000 updates and 1.17 MB after 48,000; two parts take 0.90. HYP-2's page rests on the 20,000 *(run for this design)*. It is the second point of pull request 40's answer: count what is still owed.
- **The same file again and again,** the best case, writes 0.033 MB at both sizes until something else changes.

### What it was held against

| | Model | Measured |
| --- | ---: | ---: |
| The whole index, 1 GB | 1,871,305,433 | the sum of the files |
| Batch 8 wrote | 2,355.9 MB | 2,355.9. **Taken as input:** scratch is 0.7234 of the lexical file |
| Batch 7 wrote, by that ratio | 2,245.4 MB | 2,245.4. **A true check** |
| State less 36 bytes a file | 265 and 453 bytes | a head and shared words |

### What it assumes

| Assumption | Value | If it is wrong |
| --- | --- | --- |
| Word lists cost more a file in a tiny part | 1.5 times. A guess: from 1 GB to 100 MB it is 1.05 *(measured size)* | At 3 times, two parts write 4.7 and 14.5 MB, not 3.8 and 11.9 |
| A fold's trigger | √(2·N·k) files | Twice as late: about 14.6 MB at 1 GB, and half as many folds *(arithmetic)* |
| A part's fixed bytes; an entry in `MANIFEST`; a dead file | 1,024; 64; 6 | Kilobytes |
| Every file has the mean size, and none changes twice between folds | — | Files that change often make it cheaper. **Large files that change often make it dearer** |
| Eight as drawn: how long the stream runs | Each file twice, on average | Longer is dearer still |

### The phone's shape

1,700 read files and 80,000 names that wait. Sizes from [S6-T58](../../tasks/S6-T58.md), 7 December 2026, not taken again.

| One text changed | Written *(model)* |
| --- | ---: |
| Today | 25.3 MB (its page measured files of 24.4) |
| Two parts, names still in `MANIFEST` | 9.8 MB |
| **Two parts, names in the parts' states** | **0.38 MB** |

**There the names that wait are the cost,** as [the store](store.md#3-the-waiting-list-once) says. The small part helps the phone only together with that.

## A path of steps

Smallest first. Gains are for one changed text, 100 MB / 1 GB, *(model)*.

| Step | What changes | Sections | Gain | Needs |
| --- | --- | --- | --- | --- |
| **1. A question over two parts** | The engine opens two ordinary indexes and a list of dead files given in memory, and answers as one. Tests only; no door leads to it | Reads all, writes none | **None.** It shows whether answers stay equal and what a question pays | Nothing of the maintainer. It is [G1](../tasks/G1-several-segments-read.md) without its form |
| **2. The form** | [B1's table](store.md#1-a-table-of-sections) with part numbers in use; the list of dead files; names that wait and are left out in the state; a root's labels in `MANIFEST`; the nine rules for old files. The writer still makes one part | `MANIFEST`, `state`, `documents`, both name files, the list | **None on the ladder.** On the phone 9.3 of 25.3 MB: `MANIFEST`'s copy of the names. A root's label: 0.002 MB | **A one-way form: VD-08, [VQ-400](../open-questions.md#questions-of-the-design)** |
| **3. The writer makes a small part** | Update = today's update, run on the small part. Fold = today's update, run on the base. V1 to V5 before the rename | All seven, in the small part | **238.7 → 3.8, 2,355.9 → 11.9 MB** | [VQ-399](../open-questions.md#questions-of-the-design), [VQ-401](../open-questions.md#questions-of-the-design), [VQ-402](../open-questions.md#questions-of-the-design) |
| **4. A path is found without reading the tables whole** | A sparse key every so many files in the table of files and the state | `source`, `state`, `documents`' table | Reading: 4.2 → 1.8, 30.1 → 5.7 MB *(arithmetic)*. **Writing: none** | A new form of these sections. Cheapest if it goes with step 2 |
| **5. An open reads what is new** | A host's handle that goes to the next generation keeps the base it has checked | None | 184.6 and 1,830.4 MB less read at such an open *(measured size)*. **Writing: none** | A call, so a contract word. Not asked yet |
| **6. A third part** | (d) | None new | 3.8 → 1.2, 11.9 → 2.5 MB | Nothing, if step 2 allows more than two. A question's cost from step 1 |
| **7. Bases of a bounded size** | A fold touches one of several bases | None new | Not modelled here. [Pull request 40's answer](../reviews/2026-12-28-pull-request-40-answered.md#the-byte-model-made-again) has a model | A measured limit that failed |

**Which is first, and why.** Step 1. It is the only one that can refute the whole, it is one-way for nobody, and it gives the figure that all later choices lack: what a question pays for a second part.

**The simplest thing that already makes an update's cost follow the change** is steps 1 to 3 together: a second index of today's own form beside the first, and a list of what is dead. No smaller step does it. Keeping unchanged files (B2) saves nothing here for a changed text, since a changed text changes every section. Splitting the documents alone would still write the lists: 1,195 of 2,356 MB *(arithmetic)*.

### What proves each step, and what would stop it

| Step | Proof, by what the test holds | Stop |
| --- | --- | --- |
| 1 | Any split of a set of files into two parts, with any files dead, answers as a fresh index: `content`, `both`, `filename`, `find`, `scan`, `list_files`, every set of labels, near and verb forms, `collapse`, two channels from an import. Roots whose names begin alike (`a`, `a-b`). A word that lives in dead files only. Short, rare questions **timed by themselves** | One unequal answer with no named exception. Or a **whole** question more than 15 % slower at 1 GB ([small writes](small-writes.md#what-a-search-pays)' own mark). Rare ones are reported apart: one took 0.05 ms at 1 GB *(measured)*, and a second look-up can double that and still be small |
| 2 | A new library reads an old index with the same answers. An old library refuses the new form by name. Every answer that counts or names waiting, left-out and blank files is unchanged, for each set of labels. The retention model with the engine's own writer. The head read at an open does not grow with 80,000 names | An open slower than today on the phone's shape. A fault in retention |
| 3 | **After every single change** of a random run, not after each hundred: answers equal a fresh index's, and the separate reader finds one live version a file. The [cases below](#the-seven-cases-as-rules). A kill at each step of an update, the first small part and a fold, with readers beside it. Bytes written and read **of untouched files** counted | Less than ten times less written at 1 GB ([small writes](small-writes.md#what-a-search-pays)' own stop). The phone's shape worse than after step 2 |
| 4 | Bytes read for one change are the same at 7,288 and 73,773 files, but for a few pages | The gain is not seen in time |
| 5 | A damaged base is still refused by a fresh open. The handle that goes on never mixes two bases | — |
| 6 | As 3, with three parts | Two parts are enough on a real library |

**The test itself:** the oracle gets operations and not rows, shares no helper with the engine, and is first shown planted faults. Among them: a dead file left alive, one passage of it left alive, a fold that forgets the list, a count that keeps a dead file, a part's number that decides a tie.

**A gate on bytes names** where `MANIFEST` and the root lie, how many files an update takes, and where the changed files lie. It counts all bytes an update writes, not one section's. A load with files that change often is run twice: those files side by side, and spread. Whether a base is split by range or by stripe (step 7) is tried on such a load.

### The seven cases as rules

| Case | Rule | Written |
| --- | --- | --- |
| **1. A file that sorts first among 100,000** | No record, number or byte of another file changes. Equal scores come out as in a fresh index | The small part, `MANIFEST` |
| **2. The first file removed** | The same | The base's list, `MANIFEST` |
| **3. A rename from one part to another** | The old place dies and the new file lives in one `MANIFEST`. No reader sees both or neither | The small part, the list, `MANIFEST` |
| **4. A rename onto an occupied path** | The file there is replaced, as today *(code)*. Two places die. **The report stays as today:** one `moved`, no `removed`. A rename of a missing file is refused (`move_source_unknown`) and changes nothing. A file added between two others moves neither | The same |
| **5. The last witness revoked** | When the only file with a word loses its label, or its root gets one, the word is unknown to whoever may not see it: no near form, no count | A file's label: as a changed text. A root's: `MANIFEST` |
| **6. A fold while readers hold the old manifest** | Their handle answers on, bit for bit. Every file their `MANIFEST` names stays until the prune, and by the mapping after it | The new base. The old one stays: 1,871.3 MB at 1 GB |
| **7. Names left out, and what every open reads** | The four causes, waiting, left out, blank, roots, are answered and counted as today for each asker. The open reads counts and no names | The names once, in one part's state |

A file replaced twice between folds stands once, since the small part is written whole. Removed and added again: the old place stays dead.

## Beside HYP-2

[HYP-2](../research-track/hyp-2-a-small-delta.md) asks whether shape (b) saves enough on a phone's read text, with marks fixed before any run. **Nothing of it is changed or judged here.**

- This model is **not** its step 2a. It has other sizes, a fold that carries scratch, and no corrections.
- Its steps 2a, 2c and 2d are models and can run now. Its prototype, two indexes made by today's builder and joined, is nearly step 1 here. **One piece of work could serve both,** if its marks are read as registered.
- They differ in one thing: HYP-2 counts stored corrections (2c), and this design first tries without. If 2c fails, step 1 still stands. If step 1 finds counting too slow, 2c's figure decides.
- **Proposed:** step 1 now; the form (step 2) only after HYP-2 has its verdict.

## What it costs, and what gets worse

- **Removed text stays in the base** until a fold. Today it goes with the last old generation. A host that must erase starts a fold. When it is gone, and what a person is told, are [VQ-08](../open-questions.md) and VD-92.
- **A question** pays for a second part. The short and rare one pays most, in proportion.
- **One update in hundreds** takes as long as every update today.
- **The strongest test goes:** "equal to a fresh build, byte for byte" holds only right after a fold. A comparison of answers and the separate reader take its place.
- **`apply.zig`** learns to work on a part. Size not guessed here.

## What it needs from the maintainer

[VQ-399](../open-questions.md#questions-of-the-design) the shape, VQ-400 the form on disk, VQ-401 who starts a fold and its limit, VQ-402 which check an update may leave out, VQ-403 a rename between kinds of file. Asked before, and not again: [VQ-343](../open-questions.md) (its half on shapes gets its real sizes here; its target stays open), VQ-28 (a real library), VQ-395 (the 10 GB stage), VQ-342, VQ-08, VD-08, VD-51, VD-52, VD-62.

## Every point, and where it is answered

| Point | Answered |
| --- | --- |
| **[Pull request 40](../reviews/2026-12-28-pull-request-40-answered.md#what-thursdays-design-should-take-from-the-page), 3.** The list of read files needs a small part first | [Section by section](#section-by-section): a state for each part |
| 1. One large and one small part first, units only when a limit fails | [A path of steps](#a-path-of-steps): 3 before 6 before 7 |
| 2. Count the folds still owed | [The model](#the-model): spread, none owed; [what a short run hides](#what-the-figures-say) |
| 4. Four times the units: half the writing, a quarter of the fold, four times the lookups | Left open, because units are step 7. Their model stands in that answer |
| 5. A fold's limit in bytes, apart for each cost | [The fold](#the-fold-and-what-bounds-it), VQ-401. A limit of memory is left open, because only units give one |
| 6. Range or stripe is tried on a gathered load | [The test itself](#what-proves-each-step-and-what-would-stop-it). Not decided |
| 7. Counts, titles, names, word forms over two parts | [What else must hold](#what-else-must-hold), step 1 |
| 8. Short, rare questions timed by themselves | Step 1's proof |
| **[Pull request 43](../reviews/2026-12-30-pull-request-43-answered.md#what-the-incremental-design-should-take-from-the-page-and-the-comment), 2.** A lasting number, or a record that stands alone, before any layout | [Three ways](#three-ways-for-a-record-to-find-its-file) |
| 3. The five small files, the names above all | [Section by section](#section-by-section): every one has its small part |
| 1. State and searchable part by one record | [Safety](#safety) |
| 4. The simplest shape first, for the list as for the text | [The shapes](#the-shapes) |
| 5. Page copy before a journal | [Three ways](#three-ways-for-a-record-to-find-its-file): neither at first |
| 6. What a gate names | [The test itself](#what-proves-each-step-and-what-would-stop-it) |
| 7. Files that change often, side by side and spread | The same |
| 8. The oracle | The same |
| 9. Three rules before the first test | [Case 4](#the-seven-cases-as-rules) |
| 10. Less writing does not shorten the reading; left-out names in `MANIFEST` | I6, I10, steps 2 and 4 |
| **[Two later comments](../reviews/2026-12-31-two-later-comments-answered.md#what-s8-t56-should-take), 1.** Three ways, counting untouched records | [Three ways](#three-ways-for-a-record-to-find-its-file) |
| 2. A part's identity | The same |
| 3. Shared words, roots, labels; ties free of a part's number | The same; [what else must hold](#what-else-must-hold) |
| 4. The seven cases | [The seven cases](#the-seven-cases-as-rules) |
| 5. Which fields of the state must agree | [The exceptions](#the-exceptions) |
| 6. What every open reads | I10, [case 7](#the-seven-cases-as-rules). The checksum of the base at each open is step 5 |
| **[Pull request 44](../reviews/2026-12-31-pull-request-44-answered.md#what-s8-t56-should-take), 1.** The order key of each way of asking | [What else must hold](#what-else-must-hold) |
| 2. A file in one part | The same |
| 3. Hidden and dead left out before any offer; one live version | The same; [one live version](#one-live-version-of-each-file) |
| 4. Join, rank, fuse once; `collapse` | [What else must hold](#what-else-must-hold) |
| 5. An import | The same |
| **A later comment on pull request 44** (31 December 2026): one live version for each *file* and not each passage id, checked at publication | [One live version of each file](#one-live-version-of-each-file) |
| **[The inventory](../reviews/2026-12-27-two-comments-on-the-100-gb-plan-answered.md#the-largest-things-open), 1.** Work that follows the change | [The rules](#what-incremental-must-mean). Memory of an update and the folder command are left open, because neither is measured or modelled here |
| 2. A fold with bounded memory | **Left open,** because no shape here gives it but step 7 |
| 3. The state of files already read; marks of a bit a passage | A state for each part; [a list of files](#the-list-of-dead-files) |
| 4. Titles, names, word forms, and a change of label | [What else must hold](#what-else-must-hold); a root's labels in `MANIFEST` |

## Not checked, and least certain

- **What a question pays** for a second part and for counting past dead files. Nothing here is timed. It could turn the choice.
- **The word lists of a tiny part.** 1.5 is a guess.
- **Real changes.** The model takes files of one size, each changed once. A large file edited all day is the dear case and is not in it.
- **That labels can leave the records** without a leak was reasoned from `scope.zig` and `hidesNothing`. It touches rights and wants a reader of its own.
- **Near spellings and verb forms over two parts** were read in outline, not line by line. A limit inside them that falls before the union would break the rule.
- **Memory of an update** in (b): the tables over all files must go. How was not worked out.
- **The 1,336 MiB** are for a batch of 3,778 files. A fold of 384 was not measured.
- **The `move` between kinds of file** was read and not run.
- Only the ladder's invented corpus was sized, with one root and files of one kind of size. [VQ-28](../open-questions.md) asks for a real library.
- In `apply.zig` the path of an update was read whole; the rest of the engine was read where a sentence needed it.
