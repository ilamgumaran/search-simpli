# Incremental updates: what a change should write and read

**Status: Proposed. Nothing here is adopted or built.** Part of the [design](README.md). Written 31 December 2026 for [S8-T56](../../tasks/S8-T56.md) by Claude Opus 5.6, against package 0.14.11. It goes further than step 2 of [small writes](small-writes.md) and differs from it in places it names.

Marks: *(code)* read in today's engine; *(measured size)* the size of a file that exists; *(measured)* taken by a run whose record is named; *(model)* arithmetic of [`update_cost_model.py`](../../../scripts/research/update_cost_model.py) on measured sizes, **no measurement of an engine**; *(arithmetic)*; *(reasoning)*.

## In short

1. Today one changed file writes the whole index: 238.7 MB at the ladder's 100 MB stage, 2,355.9 MB at 1 GB *(model)*. It reads nearly all of it too.
2. **Proposed: today's index stays as it is, and a second, small index of the same form lies beside it.** It holds every file changed since, and is written whole at each update. A short list says which files of the large one no longer count. `MANIFEST` binds all three.
3. One changed file then writes 4.5 MB and 13.8 MB, the large rewrites spread in *(model)*. That misses the marks [small writes](small-writes.md) set ([below](#what-the-figures-say)). A little under half of it is the rewrite of the large part, once in 120 and in 384 updates.
4. **All seven sections go into the small part,** the list of read files and the file names among them. Any one left whole would follow the library again.
5. A file is marked dead **as a whole and never passage by passage**. So no single old passage can be left alive while the rest of its file is dead. A whole old file still could be, and [checks at publication](#one-live-version-of-each-file) look for that.
6. **First step: a question over two parts answers bit for bit as over one.** It needs no form on disk and no decision. It saves nothing, and all the rest falls if it fails.
7. A third part between the two brings 13.8 MB to 3.0 MB *(model)*. The form should allow it from the start; the writer need not make it.
8. Eight segments, merged by one reading of the rule as drawn, write **more** than two parts at 1 GB: 30.1 MB *(model)*.
9. What gets worse: a question joins two parts, and removed text stays on the disk until the large part is rewritten.
10. Five questions go to the maintainer: [VQ-399 to VQ-403](../open-questions.md#questions-of-the-design).

## What today's engine does

**No update was found to carry a wrong citation.** The differences from a fresh index that this reading and its [Test](../../tasks/S8-T56.md#test-opus-56-31-dec-2026) found stand [below](#the-exceptions).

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
| I10 | **An open** reads what is new to this handle, and a head that does not grow with names that wait, names left out, blank files or roots | No. **The design meets it for names, not for roots:** they still grow the head |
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

**A fold uses today's merge, and needs one new thing beside it.**

- *What exists:* the merge that writes the lists in order. It takes **one** earlier index and passages that were *just analysed* *(code, `mergeStreamedMode`, `buildGeneration`)*.
- *What does not:* carrying passages from a **second** earlier index. A file of the small part would otherwise have to be cut and analysed again from its bytes.
- *Who needs it:* a root that keeps no text (`retain_source: false`), since it has no such bytes. Also a rename and a new label on a file of the base, which carry its text into the small part.
- **Open:** what a fold does for a root that keeps no text, if that carrying is not built. [G2](../tasks/G2-removal-marks.md) names such roots as open too.

[Pull request 40's answer](../reviews/2026-12-28-pull-request-40-answered.md) asks for a limit in bytes, apart for each cost. At 1 GB:

| What | One fold | Source |
| --- | ---: | --- |
| Written | 2,355.9 MB | *(model; batch 8 of way a wrote the same)* |
| Of it scratch | 484.6 MB | *(measured, batch 8 less its generation)* |
| Read | 1,882.8 MB | *(model)* |
| Highest memory | 1,336 MiB for a batch of 3,778 files; 2,646 MiB for one of 10,000 | *(measured, batches 8 and 7, the whole process with its request)*. **A fold was not measured.** It takes 384 files with single changes, 3,800 with 100 at once, twice that at twice the limit |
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

**No corrections stored, at first.** Today's engine can count a word over just the passages an asker may see, from the word's list (`scope.documentFrequency`, `Statistics`). A dead file is a file that nobody may see. That gives the count of a fresh index **on one condition: in a part with dead files, no way out may use a stored number.** Today's code has such ways out, for speed, wherever nothing is hidden. Stored numbers hold the dead. One place forgotten gives a wrong score and no error.

| Stored number | Used today when *(code)* | In a part with dead files |
| --- | --- | --- |
| Average length and number of passages, head of `lexical` | No view is set | Never used. Summed over the live passages |
| A word's stored frequency | No view is set; also `topTerms` | Never used, `topTerms` included. Counted from the list |
| The way out of `visibleCollection` for no labels and no mask | Every question of a plain index | Closed: a view is always made |
| `RootMask.allowsEvery` | A request names all roots | Closed: all roots is not all passages |
| `Folder.hidesNothing` | An asker who sees everything | Says no |
| Titles: files, summed length, length of each list (`title_field.scoreQuery`) | No mask and no label | Counted over live files |
| File names: files, both summed lengths, length of each list (`filename_field.scoreQuery`) | The same | Counted over live files |
| Terms and postings in the head | `index_status`, the report of an update | Never used. How both are had instead is [open](#what-else-must-hold) for the report |
| The table of groups made at first use | A view is set | A dead passage is put in no group **and** is not taken for one that is counted alone |

`document_count` as the depth of the cut may stay: it is only larger. Step 1 plants [one fault for each row](#what-proves-each-step-and-what-would-stop-it).

- *What it costs:* the quick ways out fall away in a part with dead files. A question reads a word's list anyway to score.
- *Where it could hurt:* near spellings and verb forms ask of many words whether a live passage holds them. `heldInScope` stops at the first *(code)*. But for near spellings `fuzzy.scan` then asks `keyFrequency` of every word that is held, and that counts the **whole** list as soon as there is a view. With dead files there always is one. The table of counts made at the first question softens it; what that table costs at 1 GB is not known.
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

All stand today. They are the differences this reading and its Test found, and there may be more.

- The state's history: where a file came from, a time the host gave, the generation's number. **What must agree:** root, path, size, hash, status, chunker, number of passages, labels.
- A file that could not be read this time keeps its old passages; a fresh index has none. So do content refused for its hash, its size or its encoding, and files left over when a run reaches its limit of bytes (`max_total_bytes`). *A file over the limit for one file is dropped,* as in a fresh index.
- **An update with another `--max-chars`** keeps the old passages of untouched files, while `MANIFEST` names the new size for all. Known since [S6-T56](../../tasks/S6-T56.md). *(run, by the Test: one file had 1 passage after the update and 13 in a fresh index.)*
- An import keeps the order of its input for equal scores until its first update.
- **A host's `move` between two kinds of file.** `move` takes no content and keeps the passages, by [its contract](../../folder-knowledge-implementation.md). If `a.md` becomes `a.txt`, they stay cut as Markdown; a fresh index cuts them by lines. *(run, by [the Test](../../tasks/S8-T56.md#item-10-the-move), on package 0.14.11):*

  | | After the `move` | A fresh index |
  | --- | --- | --- |
  | Passages | 3, `md-section-v1` | 1, `line-window-v1` |
  | A question for two words | 2 results, lines 5–8 and 1–4 | 1 result, lines 1–11 |
  | `find` for one word | Score 1.709, with a section | 0.810, no section |

  Naming the file again, with the same bytes, cuts it anew. No citation is wrong. After such a move `list_files` names the old way of cutting and `outline` the new one. It is [VQ-403](../open-questions.md#questions-of-the-design).

### One live version of each file

*(Asked by a later comment of the reviewer on pull request 44, 31 December 2026.)*

**His fact is right.** `chunker.chunkId` is the first 20 hex digits of a SHA-256 over path, first line, last line and text *(code)*. Two versions of one file with other text have other ids. So a check that no id lives twice cannot see an old passage beside a new version.

**The invariant is one of files:** *for each file key, which is root and path, the live passages are exactly those of the one version that `MANIFEST` and the state bind. If they bind none, there is none.*

**Today gives it free.** `buildGeneration` writes from one table with one entry a path (`work.files`), documents and state from the same pass. The table of files must rise strictly, so a path cannot stand in it twice ([record v5](../../documents-v5-source-v2-format.md#file-table)).

**Parts must add it, before `MANIFEST` is renamed.** Not as a hope that an answer would show it: in the probe of [pull request 44's answer](../reviews/2026-12-31-pull-request-44-answered.md#planted-faults) one more live version seldom changed one.

| Check at publication | (b) | (c), (d) |
| --- | --- | --- |
| **V1.** Every path in the new part is looked up in each older part, **in its table of files and in its state.** Found there means dead there, in both | One lookup a file of the small part | One for each older part |
| **V2.** Every path the update removed, or renamed away, is dead in each older part, **in both tables,** and absent from the new one | The same | The same |
| **V3.** In the new part each file's passages, counted in `documents`, are the number in its state record; the SHA-256 in `source` is the state's | The small part only | The new part only |
| **V4.** Live files and live passages, added up over the parts less the dead, equal the last generation's with this update's changes applied | From the states and the lists | The same |
| **V5.** **At every update,** for every file of the new part: path, hash, status, number of passages and labels are what the last small part held, with this update's changes applied. A file this update names has the hash of the bytes it was given. A file that comes from the base has its last live record there, with the change asked for. At a fold the same over all live files, and nothing is dead | The small part; at a fold, the base | The new part; at a merge, the merged one |
| **V6.** The new list of dead files is the old list **and exactly the places this update names,** no other gone and no other come. **The two places of a dead file name the same path,** each looked up in its own table | The base's list | The list of each older part |
| **V7.** Each file of the new part has exactly the passages it should, **compared by id, in order.** *Cut in this update:* the ids of that cut, made from the bytes given. *Carried:* the ids of its last live version. *Carried to a new path:* those passages' ids, made anew with the new path. The id is **made from the record's own path, lines and text** and not read from it. Section, heading line and way of cutting are compared beside it | All files of the small part; at a fold, all that came from it | The new or merged part |
| **V8, one of rights.** In the new part each record's labels are the labels in the state | The small part; at a fold, all | The same |

A check that fails ends the update. Nothing is published, and the last generation stays.

**The slips that pass if a check is missing** *(reasoned by [the Test](../../tasks/S8-T56.md#test-second-look-opus-56-31-dec-2026) in two looks)*:

| Slip | Seen by |
| --- | --- |
| An older removal comes back while another file of the same size vanishes | V6 |
| A fold takes the base's old version of a changed file, state and passages alike | V5 |
| Old passages stand in the new part, in the right number: the reviewer's own case | V7 |
| A record keeps the file's old labels. It would show text to somebody who has lost the right to it | V8 |
| An *ordinary* update takes a file of the small part from the base again: old passages, old state, all in agreement | V5, at every update |
| The two places of a dead file name different files. A neighbour is dead for every question, and the old version lives | V6, V1, V2 |

**Why V7 compares ids and does not hash the file.** To put a file together from its passages and `source` and hash it proves little. Where passages do not fit the bytes, the writer stores the bytes whole beside them, and the hash is right whatever the passages say *(code, `source_v2.encodeMarked`, `rebuildInto`)*. Ids need no kept text, so V7 holds for a root that keeps none. It compares with **the cut itself,** not with the list the writer has put together.

**What an id does not cover.** It is made of path, lines and text *(code, `chunker.chunkId`)*. If only a heading higher up changes, from "Lamps" to "Lights", a passage further down keeps its id and gets another section. An old record there passes a check of ids alone. That is why V7 compares the section too. **No check compares the small part's word lists with its passages;** none does today.

**These checks are proposed for a writer that does not exist.** Two looks at them found six slips, and nothing shows that the list is complete. The guard that does not depend on it is the separate reader below, after every single change.

**What the checks read.** V4 counts passages from the state's records, which the lookup reads already, so the model has no line for it. It no longer sums lengths: the base's lengths have no index, and all would be read to a dead file's place, against I6. V5 and V7 compare with the last small part, which is read already, and for a carried file of the base with its own records. V5, V7 and V8 read back the part that was just written. That follows the changes since the last fold, and the model does not count it.

| The comment's case | In parts | Which check sees a slip |
| --- | --- | --- |
| **A replacement with no passages** | The new part holds a state record with 0 passages, and a table entry if the text is kept. The old place is dead | V1 in both tables, V3, V4, V5, V6; V7, which expects no id |
| **A removal** | The old place is dead, and stays so until a fold | V2 now, in both tables, V6 at each later update, V5 at the fold |
| **A label changed on a root** | `MANIFEST` alone. No file gets a second version | V6: no list changes. That no record repeats a root's label is held by a test. A label of a *file*: V5 and V8 |
| **A rename onto an occupied path** | One new file; **two** dead places, the old path's and the old text's at the new path | V1 for the second, V2 for the first, V6 for both; V7 for the carried passages, their ids made anew with the new path |

**Marking by file ends the counterexample itself:** the list has no way to say "the second passage is dead and the first is not". What is left to go wrong is a whole old file left alive (V1, V2, V6), or an old version written into the new part (V5, V7).

**In a test,** a separate reader of the files, sharing no code with the writer, lists path, hash, labels, sections and passage ids of every live file, the ids made from the text, and compares them with a fresh index's list after every change.

### What else must hold

| What | (a) today | (b), (c), (d) must state | Which test of today would notice a break |
| --- | --- | --- | --- |
| **Order of equal scores, `content`** | The passage's number, which is path order | The **whole record path as one string of bytes**, then the place in the file. Never the root apart, never a part's number | "S4-T16 rulings 2-4" and "S4-T11 ruling 2" compare files, so **none for parts**. New |
| **`both`, `filename`** | Record path | The same | None for parts |
| **The best passage of a file** | The smaller passage id | The same. Ids do not depend on parts | — |
| **`find`** | Root, then path, line, number | The same, over the joined list | None for parts |
| **`scan`, `list_files`** | Root, then path; a cursor names its generation | A merge of the parts' tables by root, then path. By the whole path it would differ where root names begin alike (`a`, `a-b`) | None for parts |
| **Counts over what the asker may see** | Passages, words, lengths; in titles and file names each their own | Summed over parts as whole numbers, dead files out, before any division. [No stored number](#the-list-of-dead-files) in a part with dead files | "a hidden label domain inside one root is indistinguishable from absent in every payload" ([`apply_test.zig`](../../../zig/src/tests/apply_test.zig)): the pattern to copy |
| **The number of different words** (`terms`) | The head | **A union, never a sum:** a word in both parts counts once, a word in dead files only not at all. **Open:** what the report of an update then holds for `terms` **and for `postings`,** which its contract asks for both. A union walks the whole dictionary, and I6 forbids it. How many postings a dead file had is stored nowhere by file | None for parts |
| **The shared count of a word group** | The largest count among its members | Each member is summed over the parts **first**, then the largest is taken. The other order gives another score | None for parts |
| **`read_chunk`, `evidence` by id** | The first record with the id, then "not found" if it is not visible | A passage whose text and lines did not change has **the same id** in the dead old version and in the live new one. The **live** record is looked for in every part before "not found" | None for parts. New, and among step 1's first |
| **`evidence`'s neighbours** | By number in the index | By number in the passage's own part, from a live record | None for parts |
| **`read_span`, `outline`, `profile`** | One file | The part where the file is live, the small one asked first | None for parts |
| **`profile.same_as`, `folder_profile.copies`** | Over all files | Over the live files of all parts | None for parts |
| **`folder_profile`'s kinds, dates, folders; `list_sources`** | Over all files | Joined over parts, without the dead | None for parts |
| **Top words of both profiles** | By frequency in the library | From frequencies summed over parts | None for parts |
| **`index_status`** | Heads, `chunkers`, `has_source` | Postings are a sum of live ones, counted past the dead; both numbers are open as above; the ways of cutting are a union, since a part without Markdown lists one | None for parts |
| **Warnings** ("no file has this word", "also searched as") | From the one index | From all parts together | None for parts |
| **`per_file`** | After the cut list is made | A file lies in one part, so it holds; applied after the join | None for parts |
| **Titles** | Made in memory from the paths (`title_field.derive`) | One for each part; files and lengths summed. The title's part is added to the file's best passage inside its part | None for parts |
| **File names** | Their own words and counts | The same way | "S4-T13 ruling 4", for files |
| **Folded, near and verb forms** | From the one dictionary | **The question that starts near forms has two halves:** does a visible passage hold the word, and does a visible *title*? Either stops them *(code, `fuzzy.triggers`)*. Both are asked over all parts, the titles of dead files left out. The candidates are the union over parts of words with a live passage, **and of words that only live titles hold.** A title's word is one only where no part has a live passage with it, or it would be offered twice. Any limit on their number falls **after** the union | None for parts |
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

- **A crash before the rename:** the last generation is whole. New files lie there unnamed. As today, a later prune takes them only when `keep_generations` is given, and only numbers below the new one; and a leftover with both large files counts as a kept generation *(code, `lifecycle`)*. The nine rules mend that, since they count complete generations only.
- **After it:** the new one is whole. All its files were there before.
- **A crash while the first small part is added** is no special case: the base is not touched.
- **State and searchable part come from one `MANIFEST`.** The state is never believed alone. So it is today.
- **Pruning** needs [the nine rules](store.md#2a-which-generations-stay-once-files-are-shared): files are now shared by generations. Today's prune would remove the base, since it knows an old generation only by its own `documents-N` *(code)*. **Without those rules (b) loses data.**
- **What gets weaker.** Today an update reads the last generation whole and so finds a damaged file. An update that reads little does not. The base is then looked at by name, length and head, and in full at each open and each fold. That is [VQ-402](../open-questions.md#questions-of-the-design).
- **After a power cut** on an Apple device [VQ-342](../open-questions.md) stays open. It weighs more: one base serves hundreds of generations.

## The model

[`update_cost_model.py`](../../../scripts/research/update_cost_model.py), with [its test](../../../tests/test_research_update_cost_model.py). All *(model)*. MB are decimal.

**Written for one update, the mean, with every fold spread in** (in brackets: of it, folds). No fold is left owed, but in the column "as drawn".

**"As drawn" is one reading.** [Small writes](small-writes.md#merging) says to merge "the smallest neighbours in size, so that together they are at most ten times the largest of them". That does not fix how many. *Four* is the choice of HYP-2's program, and it is taken here. The page also leaves merging to the host up to 16 segments.

*100 MB stage: 7,288 files*

| Change | today | two parts | three parts | eight, merged as drawn | eight at most, by levels |
| --- | ---: | ---: | ---: | ---: | ---: |
| one file added, sorts last | 238.7 | 4.5 (2.0) | 1.4 (0.926) | 3.2 (3.1) | 0.667 (0.583) |
| one file added, sorts first | 238.7 | 4.5 (2.0) | 1.4 (0.926) | 3.2 (3.1) | 0.667 (0.583) |
| one file's text changed | 238.7 | 4.5 (2.0) | 1.4 (0.926) | 3.2 (3.1) | 0.677 (0.586) |
| one file removed | 238.6 | 2.0 (2.0) | 0.418 (0.414) | 3.1 (3.1) | 0.120 (0.109) |
| one file renamed | 238.7 | 4.5 (2.0) | 1.4 (0.926) | 3.2 (3.1) | 0.677 (0.586) |
| 100 files changed at once | 238.7 | 46.4 (19.9) | 33.7 (21.6) | 20.9 (17.8) | 32.4 (24.5) |
| one label changed on a whole root | 238.7 | 0.002 | 0.002 | 0.002 | 0.002 |

*1 GB stage: 73,773 files*

| Change | today | two parts | three parts | eight, merged as drawn | eight at most, by levels |
| --- | ---: | ---: | ---: | ---: | ---: |
| one file added, sorts last | 2,355.9 | 13.8 (6.1) | 3.0 (1.9) | 30.1 (30.1) | 0.830 (0.727) |
| one file added, sorts first | 2,355.9 | 13.8 (6.1) | 3.0 (1.9) | 30.1 (30.1) | 0.830 (0.727) |
| one file's text changed | 2,355.9 | 13.8 (6.1) | 3.0 (1.9) | 30.1 (30.1) | 0.896 (0.744) |
| one file removed | 2,355.9 | 6.1 (6.1) | 0.882 (0.871) | 30.1 (30.1) | 0.194 (0.140) |
| one file renamed | 2,355.9 | 13.8 (6.1) | 3.0 (1.9) | 30.1 (30.1) | 0.896 (0.744) |
| 100 files changed at once | 2,355.9 | 139.5 (62.0) | 67.0 (43.2) | 48.3 (45.3) | 47.9 (40.2) |
| one label changed on a whole root | 2,355.9 | 0.002 | 0.002 | 0.002 | 0.002 |

The ladder has one root, so "a whole root" is the library. The small figure holds only if a root's labels leave the records. Else every column is today's.

**Read for one update, the mean, without the folds** *(1 GB; at 100 MB a tenth to a quarter of it)*

| Change | today | two parts | three parts | eight, merged as drawn | eight at most, by levels |
| --- | ---: | ---: | ---: | ---: | ---: |
| one file added, sorts last or first | 1,864.0 | 30.1 | 25.6 | 24.4 | 27.1 |
| one file's text changed | 1,865.1 | 30.1 | 25.6 | 24.4 | 27.2 |
| one file removed | 1,864.0 | 24.4 | 24.4 | 24.4 | 24.4 |
| one file renamed | 1,864.0 | 30.1 | 25.6 | 24.4 | 27.2 |
| 100 files changed at once | 1,866.4 | 81.0 | 42.5 | 25.8 | 32.7 |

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

- **Two parts bring most of it:** 53 and 171 times less than today for one changed text.
- **The 100 at once is the weak row:** 5 and 17 times. A hundred files are 2.5 MB of index.
- **The worst update is as large as today's,** in every shape. It comes once in hundreds and not each time.
- **The rule of merging matters more than the number of parts.** In this reading of the drawn rule eight segments write 30.1 MB for a change at 1 GB: with single changes, merging the four smallest of more than eight soon takes in large ones. Another reading would give another figure. By levels eight would write 0.9 MB.
- **A short run hides that.** The registered program [`delta_model.py`](../../../scripts/research/delta_model.py), unchanged, gives eight segments 0.57 MB a change at 48,000 files after 20,000 updates and 1.17 MB after 48,000; two parts take 0.90. HYP-2's page rests on the 20,000 *(run for this design)*. It is the second point of pull request 40's answer: count what is still owed.
- **The same file again and again,** the best case, writes about 0.04 MB at both sizes until something else changes.

**Held against the marks of [small writes](small-writes.md#what-a-search-pays), two parts miss two of them.**

| Its mark | Two parts | Three parts |
| --- | ---: | ---: |
| One change under 1 MB, at 100,000 files | 13.8 MB at 73,773 files | 3.0 MB |
| Under 10 bytes written for each byte changed | about 1,020 for a file of mean size; 326 at 100 MB | 221; 105 at 100 MB |
| Its stop: less than ten times less writing | Passed: 171 times | Passed |

Its marks were drawn for segments. By levels, eight meet the first (0.9 MB) and not the second.

**Its trigger.** That page builds nothing before a real library shows one small change that writes over 50 MB and an owner who feels it. No real library has shown that ([VQ-28](../open-questions.md)). The maintainer asked for this design on 27 December without waiting for it. Whether building waits is his.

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
| **A small part's scratch** | As today's update writes it: 0.72 of its word lists again, at any size, whenever that part was there before *(code: the scratch is made if there is a generation before)*. A part that begins, or a new segment, writes none *(measured: way a's first batch wrote 247.3 MB for 247.0)* | **Without it two parts write 3.8 and 11.9 MB, three 1.2 and 2.5.** That is a writer which builds a small part in memory, and it is not today's update |
| Word lists cost more a file in a tiny part | 1.5 times. A guess: from 1 GB to 100 MB it is 1.05 *(measured size)* | At 3 times, two parts write 6.0 and 18.3 MB, not 4.5 and 13.8 |
| A fold's trigger | √(2·N·k) files | Twice as late: 5.9 and 18.4 MB on the mean, and half as many folds |
| A part's fixed bytes; an entry in `MANIFEST`; a dead file | 1,024; 64; 6 | Kilobytes |
| The saved table of an old generation (`manifest-N`, in [the store](store.md#2a-which-generations-stay-once-files-are-shared)) | Left out | About 1 to 2 KB an update. With the names still in `MANIFEST` it would be megabytes |
| Every file has the mean size, and none changes twice between folds | — | Files that change often make it cheaper. **Large files that change often make it dearer** |
| Eight as drawn: a merged file's word lists | At the base's cost. Small and middle parts pay 1.5 times | Were every merge to pay 1.5: one text 3.9 and 37.5 MB for 3.2 and 30.1; 100 at once 25.3 and 59.4 for 20.9 and 48.3 *(arithmetic, by the Test)*. An upper bound at 1 GB. No conclusion turns |
| Left out: the paths in `documents`' table of files, read to find a path | — | 0.19 MB at 100 MB *(measured size, by the Test)*, about 2 MB at 1 GB, beside the 2.41 and 24.35 counted |
| Left out of the program's test: the scratch in "the same file again" | — | Taken out, no test fails. The figure is 0.04 MB |
| Eight as drawn: how long the stream runs | Each file twice, on average | Longer is dearer still |

### The phone's shape

1,700 read files and 80,000 names that wait. Sizes from [S6-T58](../../tasks/S6-T58.md), 7 December 2026, not taken again.

| One text changed | Written *(model)* |
| --- | ---: |
| Today | 25.3 MB (its page measured files of 24.4) |
| Two parts, names still in `MANIFEST` | 9.9 MB |
| **Two parts, names in the parts' states** | **0.40 MB** |

**There the names that wait are the cost,** as [the store](store.md#3-the-waiting-list-once) says. The small part helps the phone only together with that.

## A path of steps

Smallest first. Gains are for one changed text, 100 MB / 1 GB, *(model)*.

| Step | What changes | Sections | Gain | Needs |
| --- | --- | --- | --- | --- |
| **1. A question over two parts** | The engine opens two ordinary indexes and a list of dead files given in memory, and answers as one. Tests only; no door leads to it | Reads all, writes none | **None.** It shows whether answers stay equal and what a question pays | Nothing of the maintainer. It is [G1](../tasks/G1-several-segments-read.md) without its form |
| **2. The form** | [B1's table](store.md#1-a-table-of-sections) with part numbers in use; the list of dead files; names that wait and are left out in the state; a root's labels in `MANIFEST`; the nine rules for old files. The writer still makes one part | `MANIFEST`, `state`, `documents`, both name files, the list | **None on the ladder.** On the phone 9.3 of 25.3 MB: `MANIFEST`'s copy of the names. A root's label: 0.002 MB | **A one-way form: VD-08, [VQ-400](../open-questions.md#questions-of-the-design)** |
| **3. The writer makes a small part** | Update = today's update, run on the small part. Fold = today's merge, run on the base, **with passages carried from the small part**. V1 to V8 before the rename | All seven, in the small part | **238.7 → 4.5, 2,355.9 → 13.8 MB** | **New code: passages carried from a second earlier index** ([the fold](#the-fold-and-what-bounds-it)). [VQ-399](../open-questions.md#questions-of-the-design), [VQ-401](../open-questions.md#questions-of-the-design), [VQ-402](../open-questions.md#questions-of-the-design) |
| **4. A path is found without reading the tables whole** | A sparse key every so many files in the table of files and the state | `source`, `state`, `documents`' table | Reading: 4.2 → 1.8, 30.1 → 5.7 MB *(arithmetic)*. **Writing: none** | A new form of these sections. Cheapest if it goes with step 2 |
| **5. An open reads what is new** | A host's handle that goes to the next generation keeps the base it has checked | None | 184.6 and 1,830.4 MB less read at such an open *(measured size)*. **Writing: none** | A call, so a contract word. Not asked yet |
| **6. A third part** | (d) | None new | 4.5 → 1.4, 13.8 → 3.0 MB | Nothing, if step 2 allows more than two. A question's cost from step 1 |
| **7. Bases of a bounded size** | A fold touches one of several bases | None new | Not modelled here. [Pull request 40's answer](../reviews/2026-12-28-pull-request-40-answered.md#the-byte-model-made-again) has a model | A measured limit that failed |

**Which is first, and why.** Step 1. It is the only one that can refute the whole, it is one-way for nobody, and it gives the figure that all later choices lack: what a question pays for a second part.

**The simplest thing that already makes an update's cost follow the change** is steps 1 to 3 together: a second index of today's own form beside the first, and a list of what is dead. No smaller step does it. Keeping unchanged files (B2) saves nothing here for a changed text, since a changed text changes every section. Splitting the documents alone would still write the lists: 1,195 of 2,356 MB *(arithmetic)*.

### What proves each step, and what would stop it

| Step | Proof, by what the test holds | Stop |
| --- | --- | --- |
| 1 | Any split of a set of files into two parts, with any files dead, answers as a fresh index: `content`, `both`, `filename`, `find`, `scan`, `list_files`, every set of labels, near and verb forms, `collapse`, two channels from an import. Roots whose names begin alike (`a`, `a-b`). A word that lives in dead files only. Short, rare questions **timed by themselves** | One unequal answer with no named exception. Or a **whole** question more than 15 % slower at 1 GB. [Small writes](small-writes.md#what-a-search-pays) says "at most 15 % slower at 8 segments"; for two parts the same figure is a much weaker mark. Rare ones are reported apart: one took 0.05 ms at 1 GB *(measured)*, and a second look-up can double that and still be small |
| 2 | A new library reads an old index with the same answers. An old library refuses the new form by name. Every answer that counts or names waiting, left-out and blank files is unchanged, for each set of labels. The retention model with the engine's own writer. The head read at an open does not grow with 80,000 names | An open slower than today on the phone's shape. A fault in retention |
| 3 | **After every single change** of a random run, not after each hundred: answers equal a fresh index's, and the separate reader finds one live version a file. The [cases below](#the-seven-cases-as-rules). A kill at each step of an update, the first small part and a fold, with readers beside it. Bytes written and read **of untouched files** counted | Less than ten times less written at 1 GB ([small writes](small-writes.md#what-a-search-pays)' own stop; its marks are missed, [as said](#what-the-figures-say)). The phone's shape worse than after step 2 |
| 4 | Bytes read for one change are the same at 7,288 and 73,773 files, but for a few pages | The gain is not seen in time |
| 5 | A damaged base is still refused by a fresh open. The handle that goes on never mixes two bases | — |
| 6 | As 3, with three parts | Two parts are enough on a real library |

**The test itself:** the oracle gets operations and not rows, shares no helper with the engine, and is first shown planted faults. Among them: a dead file left alive, one passage of it left alive, a fold that forgets the list, a part's number that decides a tie, a word group's largest count taken inside each part, a dead record found first by its id.

**For stored numbers, one planted fault each,** in a part with dead files: (1) the average length and number of passages from the head; (2) a word's stored frequency in a score; (3) the same in `topTerms`; (4) the way out for no labels and no mask; (5) `allowsEvery` for a request that names all roots; (6) `hidesNothing` left true; (7) the stored totals and list lengths of titles; (8) those of file names; (9) `terms` and postings from the heads; (10) a dead passage counted alone beside the groups, and, apart from it, a dead passage put in a group that counts.

**For publication, one for each check V1 to V8,** the Test's six slips among them, and an old section under an unchanged id.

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
| **7. Names left out, and what every open reads** | The four causes, waiting, left out, blank, roots, are answered and counted as today for each asker. The open reads counts and no names. Roots still grow what it reads | The names once, in one part's state |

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
| 5. A fold's limit in bytes, apart for each cost | **Left open, because** no shape here but units bounds a fold. What one takes is told apart for each cost in [the fold](#the-fold-and-what-bounds-it); VQ-401 proposes a limit in files, and none in bytes |
| 6. Range or stripe is tried on a gathered load | [The test itself](#what-proves-each-step-and-what-would-stop-it). Not decided |
| 7. Counts, titles, names, word forms over two parts | [What else must hold](#what-else-must-hold), [the stored numbers](#the-list-of-dead-files), step 1 |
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
| 3. Shared words, roots, labels; ties free of a part's number | The same; [what else must hold](#what-else-must-hold), with the rules for what is no sum |
| 4. The seven cases | [The seven cases](#the-seven-cases-as-rules) |
| 5. Which fields of the state must agree | [The exceptions](#the-exceptions) |
| 6. What every open reads | Waiting, left-out and blank files: [case 7](#the-seven-cases-as-rules). **Roots: left open, because** they stay in `MANIFEST` with their labels and counts, 114 bytes a root and 57 a pair of root and label set ([the store](store.md#what-it-costs-and-what-it-should-give)). The checksum of the base at each open is step 5 |
| **[Pull request 44](../reviews/2026-12-31-pull-request-44-answered.md#what-s8-t56-should-take), 1.** The order key of each way of asking | [What else must hold](#what-else-must-hold) |
| 2. A file in one part | The same |
| 3. Hidden and dead left out before any offer; one live version | The same; [one live version](#one-live-version-of-each-file), V1 to V8 |
| 4. Join, rank, fuse once; `collapse` | [What else must hold](#what-else-must-hold) |
| 5. An import | The same |
| **A later comment on pull request 44** (31 December 2026): one live version for each *file* and not each passage id, checked at publication | [One live version of each file](#one-live-version-of-each-file), V1 to V8; the comment's own case is V7's. Not shown complete |
| **[The inventory](../reviews/2026-12-27-two-comments-on-the-100-gb-plan-answered.md#the-largest-things-open), 1.** Work that follows the change | [The rules](#what-incremental-must-mean). Memory of an update and the folder command are left open, because neither is measured or modelled here |
| 2. A fold with bounded memory | **Left open,** because no shape here gives it but step 7 |
| 3. The state of files already read; marks of a bit a passage | A state for each part; [a list of files](#the-list-of-dead-files) |
| 4. Titles, names, word forms, and a change of label | [What else must hold](#what-else-must-hold), [the stored numbers](#the-list-of-dead-files); a root's labels in `MANIFEST` |

## Not checked, and least certain

- **What a question pays** for a second part and for counting past dead files. Nothing here is timed. It could turn the choice.
- **That the checks at publication are complete.** They are proposed for a writer that does not exist, and two looks found six slips. The separate reader after every single change does not depend on them.
- **That the list of stored numbers is whole.** One place missed gives a wrong score and no error.
- **A fold for a root that keeps no text,** and what the report of an update says for `terms` and `postings`: open.
- **The word lists of a tiny part.** 1.5 is a guess.
- **Real changes.** The model takes files of one size, each changed once. A large file edited all day is the dear case and is not in it.
- **That labels can leave the records** without a leak was reasoned from `scope.zig` and `hidesNothing`. It touches rights and wants a reader of its own.
- **Near spellings and verb forms over two parts** were read in outline, not line by line. A limit inside them that falls before the union would break the rule.
- **Memory of an update** in (b): the tables over all files must go. How was not worked out.
- **A fold's memory** was not measured. The figures given are batches' of 3,778 and 10,000 files.
- Only the ladder's invented corpus was sized, with one root and files of one kind of size. [VQ-28](../open-questions.md) asks for a real library.
- In `apply.zig` the path of an update was read whole; the rest of the engine was read where a sentence needed it.
