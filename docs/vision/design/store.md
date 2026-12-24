# Part b: the store

**Status: Proposed.** Part of the [design](README.md). Nobody has run this design. The sizes marked S6-T68 were measured there on prototypes; the rest is arithmetic.

## What it is for

The store is the folder of files an index lives in. It must open fast, survive a crash at any moment, and never show a half-made state. All of that works today. Two things do not: every small change writes everything again, and every new kind of data has so far cost a **one-way step**: once a phone's index is written the new way, an older library cannot open it.
Eight flag bits have been added since the first `HYBMAN02`, in six versions of the format (2.1 to 2.6), and each was such a step. This part designs a list of contents that ends these steps **for one cause: adding a new kind of data**. It does not end them for the other cause, a changed form of data every reader needs; and six of the eight were of that sort. What is promised and what is not stands [below](#what-the-step-promises-and-what-not).

## What exists today

One *generation* is a set of files named with its number, and `MANIFEST`, which names the current one ([manifest](../../manifest-format-v2.md), [life of a generation](../../generation-lifecycle.md)).

| File | Holds | Read when |
| --- | --- | --- |
| `MANIFEST` (`HYBMAN02`) | counts, lengths and checksums of the others; `meta`, a JSON text with roots, chunkers **and the waiting list** | open |
| `documents-N.hybseg` (record v5) | file table, passages with their text | open, as a mapping |
| `lexical-N.hyblex` (`HYBLEX04`) | lengths, dictionary, lists, positions, offsets | open, as a mapping |
| `source-N.hybsrc` (`HYBSRC02`) | the bytes no passage holds, line maps, SHA-256 | first `read_span` or `outline` |
| `state-N.hybstate` (`HYBSTA03`) | what the next update must know; **the waiting list again** | updates only |
| `filenames-N.hybseg`, `filename-lexical-N.hyblex` | the optional file-name channel | first such question |
| `profile-N.hybprf` | one record a file: kind, dates, headings | first `profile` |
| `WRITER.LOCK`, `INDEX-STATE.json` | one writer at a time; a pointer, also a floor for the next number | updates |

**Publishing** ([`publication.zig`](../../../zig/src/core/publication.zig)): write and sync each new file under a temporary name, give it its name, sync the folder, replace `MANIFEST` by renaming, sync again, write the pointer, prune. A crash at any point leaves the old state or the new one.

**"An update equals a fresh build, byte for byte"**, except recorded times and moves in the state. It is the strongest test the project has.

**What it costs:** 166.9 MB for one changed file at 100,000 read files ([baseline](../../measured-baseline.md), S7-T3; measured **before** S6-T39 and later changes to the write path, and not taken again. That every section is written whole has not changed, so the size of an index is still the size of a change). 24.4 MB on the phone-shaped base (1,700 read files, 80,000 waiting), 79 % of it the waiting list ([S6-T58](../../tasks/S6-T58.md)). An update that changes nothing writes nothing ([S6-T56](../../tasks/S6-T56.md)).

**How one-way steps happen:** a reader refuses a manifest flag it does not know. The eight ([`manifest.zig`](../../../zig/src/core/manifest.zig), `flag_…`):

| Cause | Flags |
| --- | --- |
| A present section written in a **new form** | `xxh3_sections`, `lexical_v3`, `text_once`, `lexical_v4`, `state_v3`, `catalog_v6` |
| A **new kind** of section | `filename_sections`, `state_section` |

The profile section, a new kind too, escaped by being named in `meta`, where unknown keys are ignored. That trick shows the way for the second cause only.

**How old generations go:** a caller may say `keep_generations: N`, any whole number from 1 ([`lifecycle.zig`](../../../zig/src/core/lifecycle.zig), `pruneSupersededWithSource`). The current generation stays, and the newest `N − 1` older ones that are complete, which means that their documents file and their lexical file exist. All other section files with a lower number go. Without the option nothing is ever removed. There is no upper limit. The phone app says 2. No call opens an older generation: they are kept for a reader that has read `MANIFEST` and not yet opened its files.

## The design: the next format

### 1. A table of sections

`MANIFEST` keeps its first 12 bytes, so that every library shipped so far refuses it as it refuses any newer index (`UnsupportedFlags`, checked in `decodeV2` before anything else is read), not as damage.

| Offset | Size | Field |
| ---: | ---: | --- |
| 0 | 8 | magic `HYBMAN02` |
| 8 | 2 | version `2` |
| 10 | 2 | flags: bit 10 (`0x0400`) `section_table`; all other bits zero |
| 12 | 8 | generation |
| 20 | 2 | table format, `1` |
| 22 | 2 | size of one entry, `64` |
| 24 | 4 | number of entries, at most 256. A publish that would need more is refused before anything is written, and the generation before stays |
| 28 | 4 | bytes of names |
| 32 | 4 | bytes of `meta` |
| 36 | 4 | passages |
| 40 | 4 | files in the file table |
| 44 | 12 | reserved, zero |
| 56 | 8 | XXH3-64 of everything else |

Then the entries, the names, `meta`. One **entry**, 64 bytes:

| Offset | Size | Field |
| ---: | ---: | --- |
| 0 | 2 | kind (table below) |
| 2 | 1 | class: 0 `required`, 1 `kept`, 2 `derived` |
| 3 | 1 | reserved |
| 4 | 4 | segment number; `0` until segments exist |
| 8 | 4 + 2 | file name: offset, length |
| 14 | 2 | **form**: the version of this section's own format, by kind (documents 5, lexical 4, state 4, …) |
| 16 | 8 | number of the generation that **wrote** the file |
| 24 | 8 | bytes |
| 32 | 8 | checksum, as the section's own header has it |
| 40 | 8 + 8 | two counts, meaning by kind (words and postings, for example) |
| 56 | 8 | reserved |

**The three classes are the point of the format, for new kinds:**

| Class | A reader that does not know the kind | A writer that does not know it | For |
| --- | --- | --- | --- |
| `required` | refuses to open | refuses to update | data without which an answer would be wrong |
| `kept` | opens; a question that needs it is refused by name | **refuses to update**, since it would lose data that cannot be made again | values, vectors |
| `derived` | opens, ignores it | updates and **leaves it out** | anything that can be worked out again |

An unknown kind with an unknown class counts as `required`. (File systems use such three-way marks; from memory, not looked up for this draft.)

**A known kind in an unknown form** is met by the same three classes, before one byte of the file is read. `required`: the open is refused, and the error names kind and form (`UnsupportedSectionForm: lexical 5, this library reads up to 4`). `kept`: the index opens, and an update is refused. `derived`: ignored, and left out at the next update. Today a new form of the state section gives an older reader `BadMagic`, which is the word for damage, and a host that repairs damage would then do the wrong thing.

**What happens to a question that needs a section this library cannot read,** such as one with a vector:

- A library that knows the kind but not the form refuses it by name.
- A library that does not even know the kind cannot tell that the question needs it. For filters, facets and order there is no danger: these are new fields of the request, and unknown fields are refused. **For vectors there is.** `ss_query` and `search_knowledge` have always taken a vector and a mode. What they do today over an index that stores no vectors (`hybrid.searchSparseTraced`, `ops.queryVector`, `abi.queryImpl`):

| Mode | With a vector | Without one |
| --- | --- | --- |
| `hybrid` (the default) | searches by words, with the warning `vector_ignored`: "this snapshot stores no vectors" | searches by words |
| `vector` | **an empty list**, with the same warning | **an empty list and no word about it** |
| `lexical` | searches by words; `vector_ignored`: the mode is lexical | searches by words |

  Over an index with vectors of kind 12 the first warning would be untrue, and the empty lists would say "nothing is like this" where nobody looked. So the library of B1, which is out before any vectors, gets one more rule: *an index with a `kept` kind I do not know refuses the mode `vector`, with a vector or without, and the mode `hybrid` when a vector comes with it* ([VD-81](../decisions.md)). `hybrid` without a vector, which is what a host gets that says nothing, goes on by words. Over an index of today nothing changes. Libraries before B1 refuse such a folder altogether.

**Kinds.** The first library to write the table writes only 1 to 7.

| Kind | Name | Class | Written from |
| ---: | --- | --- | --- |
| 1–7 | documents, lexical, source, names, names-lexical, state, profile | required; but **state: kept**, since only an update reads it, and profile: derived | the step itself; **the files' own formats do not change**, but for one shorter record in the state (section 3), which is a new form, `HYBSTA04` |
| 8, 9 | waiting-base, waiting-delta | required, **but read at first use and not at open** ([table](#a-lost-or-damaged-list)) | only if d3 is chosen (below) |
| 10, 11 | values, side-values | kept | phase 2 ([part e](commerce.md)) |
| 12 | vectors | kept | phase 1 ([part d](evidence.md)) |
| 13 | passage-keys: 8 bytes a passage | derived | when collapsing copies is used and is too slow |
| 14 | bounds | derived | phase 2 or 7, on a measure |
| 15 | label-counts | derived | on a measure |
| 16 | origin | kept | when a host gives the index an identity (phase 6) |
| 17 | removed (deletion marks) | required | with segments only |

A reader checks at open: the table's bounds, names safe and different, no kind twice in one segment, the required kinds present, each file's length, each header against its entry. Then the sections' own checks, as today.

### What the step promises, and what not

Said for a library from B1 on, the older one, that meets an index written by a newer one:

| The newer library added or changed | The older one |
| --- | --- |
| A kind of class `derived` | opens, searches, updates, and drops it |
| A kind of class `kept` | opens and searches; refuses to update |
| The form of the state section | the same: opens and searches; refuses to update |
| **The form of documents, lexical, source or names; a kind of class `required`; more than one segment** | **refuses to open. One-way, as before; only the error is now a clear one** |

And for every library before B1 the table itself is one-way.

(Source and names could be `kept` too. Then an index whose name section alone has a new form would open, and every search in `both` would fail. A host handles "does not open" better than "half of it works", so they are `required`.)

So this is not "the last step". Looking back, two of the eight would have been free for reading, the two new kinds; one more, `state_v3`, would have left search working; and five would have been one-way in this format too. Nobody can say how many such changes will come. Two are thinkable today: a lexical form with a way to skip in long lists, and whatever S6-T48 (on its branch, not merged) teaches about reading lists where they lie.

**What can be done against the rest: old and new side by side.** A new form may be written as a **new kind beside the old one** for a stated number of releases. The old kind stays `required`, the new one is `derived`; new readers prefer the new one. After the stated releases the old kind is no longer written, and that release is the one-way step, taken when hardly any phone still has a library from before.

- **For how long:** two releases of the package, as a working assumption ([VD-80](../decisions.md)).
- **For which sections:** the state and the names. Not documents, lexical and source: there a new form stays a one-way step, asked for by its name, with its gain measured first.
- **What it costs:** the section twice on disk and in every change that touches it. On the phone-shaped base the index after B1 is about 11.9 MB *(arithmetic, section 3)*: state 6.7, documents 3.4, lexical 1.3, source and names under 0.2 together ([S6-T58](../../tasks/S6-T58.md) for the last four). So the state, the case this was written for, is **over half** of that index: for two releases a small change would write about 18.6 MB and not 11.9. That is dear and bearable, and it ends. The first text said "documents and lexical are nearly the whole index". That holds where most files are read, and not on this phone; there they stay out because they grow with every file whose text is fetched, and the state does not.
- **What it buys, for the state:** less than for a `required` section. An older library opens and searches an index whose state has a new form in any case, and only refuses to update. With the old state beside it, it updates too.
- **Who decides:** the task that changes a form says in its first line which of the two ways it takes.

### 2. A file may stay when its bytes stay

Each entry names the generation that wrote its file. So a new generation **may name an old file** if the bytes would be the same. This is new; today every file is written again.

- **Who keeps:** an update, and only an update. It compares length and checksum of the new bytes with the entry of the generation before. Equal: it names the old file and writes nothing. When the change can only touch the waiting list (no read file added, changed or removed), documents, lexical, source and names are not even built.
- **Who never keeps:** a fresh build, an import, and an update that could not open the generation before because a file of it is gone (today's `recovered: "missing_section"`). They write every file anew.
- **What is checked before a file is kept.** First, as today, the update opens the generation before and computes the whole checksum of its documents, lexical, source and state files (`apply.zig`, `openPrevious`); one that is wrong refuses the update. Names and profile are not checked so: today an update that finds them wrong makes them again (`buildFilenames`, `loadProfileSection`), and that stays: a names or profile file is kept only if its whole checksum was computed in this update and is right. Then, right before `MANIFEST` is renamed, each kept file is opened once more and its length and header are compared with the entry. If that fails, the publish fails, and the file is not touched.
- **What a damaged kept file leads to.** Every generation that names it is refused: at open by its checksum, as today (documents and lexical), or at the first use. An update refuses as well. The way out in the same folder is a fresh build, which now writes everything anew. As the first text had it, `fresh` compared the new bytes with the *entry*, found them equal, kept the damaged file, and the index stayed refused. A later step that wants to keep a file without reading it (to save time on a phone) gives up the first check and must say so.
- **Pruning** must know what older generations still use, or it takes a file away from a reader ([S6-T68](../../tasks/S6-T68.md), finding T4). Today's rule cannot: a generation without a `documents-N` of its own is not complete by it, so it is not kept, and its files go. The new rules are the next section.
- **The floor for the next number** counts every name of the shape `name-N.hyb…`, whatever its kind (S6-T68, finding T3).

### 2a. Which generations stay, once files are shared

**This is new behaviour in a place where a fault loses data.** The option and its meaning for a host stay: `keep_generations` is any whole number from 1, and without it nothing is removed. How a kept generation is known, and what goes, changes. The first text of this section lost files in four ways; the [third reading](../reviews/2026-12-23-third-reading-corrections-and-retention.md) found them with a model. **The rules below are run as a model in the repository's checks** ([`test_vision_retention_model.py`](../../../tests/test_vision_retention_model.py)), the old ones beside them. No engine code exists.

**The rules** (working assumptions). Rules 1 to 5 were ruled by the orchestrator. **Rules 6 to 9 are the author's additions, each for a loss that 1 to 5 leave open, and wait for a ruling.**

1. **An older generation stays only by its saved table.** The file `manifest-N.hybman` holds the bytes of the `MANIFEST` of generation `N`. A generation is *complete* if that file decodes, carries the number `N`, and names files that all exist with the length it gives. There is no second way to count as complete.
2. **Every writer saves the `MANIFEST` it replaces, every time:** update, fresh build, import, with any `keep_generations` and without it. A `MANIFEST` that cannot be decoded has no number to save it under; that generation could not be opened either.
3. **Only an update keeps files** (section 2).
4. **A failed publish removes only what it created itself,** by a list it holds, and never by the names in the `MANIFEST` it meant to publish.
5. **A saved table that cannot be read ends its own generation and nothing else.** Its table file is removed, and the search goes on with the next older one.
6. *(added)* **The saved copy may have the form of today.** An import still writes a `MANIFEST` without a table. It is saved byte for byte like any other.
7. *(added)* **An update that had to do without the generation before keeps nothing** (section 2).
8. *(added)* **Once the renaming of `MANIFEST` was tried, a failed publish removes nothing.** The call may say "failed" when the name has changed.
9. *(added)* **Want is not damage.** If a table cannot be read because the process has no memory or no free handle, the prune removes nothing this time and counts one failure, as today's does. A read error of the disk, or "not permitted", does count as a table that cannot be read (rule 5); otherwise one bad sector would again stop removal for ever.

**What a prune removes** (after a successful publish, still under `WRITER.LOCK`, as now):

```
stay    = the files the new MANIFEST names
        + for the newest N − 1 complete older generations: the files each names, and its table file
remove  = every regular file in the folder named name-K.hyb… with K below the current number, not in `stay`
order   : table files first, then a sync of the folder, then sections, then a sync
```

It reads tables from the newest down and stops when it has N − 1. A removal that fails is counted and tried again by the next prune, as now. The shape of the name takes in kinds this library does not know, so a `derived` section left out by an older writer does not stay behind for ever.

*Why a file, and not a list in `meta`:* `keep_generations` has no upper limit, and without it generations stay for ever, so the list would grow in the file that every open reads. The list would have to be copied right from each `MANIFEST` to the next, and one fault would lose all of it. A table file is written once and never changed. *Why not a hard link:* publishing uses temporary files and renames alone, so that it works alike everywhere; another way (`O_TMPFILE`) was once refused inside an Android app's folder.

**What each rule costs or loses.**

| Rule | Cost |
| --- | --- |
| 1 | **At the first publish by a library with tables, older generations from before have no saved table: they are not counted, and with the option their files go at that prune.** Only the one just replaced is saved (rules 2 and 6) and stays, as it does today |
| 2 | One more small file and its sync in every write, also with `keep_generations: 1`, where the prune takes it away again |
| 3 | A fresh build writes all it wrote before |
| 4, 8 | Files with a number above the current one may lie there until the next successful publish with the option |
| 5 | One older generation, which may still have been whole but for its table. A reader that has read its `MANIFEST` and not yet opened its files gets `FileNotFound` and tries again. The current generation is not touched. **It is said:** the report of the write counts it (`lost_generations`), and `index_status` names every saved table it cannot read while one lies there (`unreadable_tables`) |
| 9 | One prune left out |

Damage that rule 1 does not see: a file of the right length with a wrong body. Such an older generation takes one of the N − 1 places and cannot be opened. A prune that computed every checksum would read the whole index at each change.

**The first publish over a folder from before, for a reader** that holds one of the generations that go:

- *macOS, Linux, Android, iOS:* a handle that is open answers on; its files are open or mapped, and only the names go. A reader that has read the old `MANIFEST` and not yet opened its files fails with `FileNotFound`; a second try reads the new one. That is today's behaviour after any prune ([life of a generation](../../generation-lifecycle.md#a-reader-holding-an-older-generation)).
- *Windows:* not tested by the project. If the system refuses to remove a file that is open, the removal is counted and tried again by the next prune.
- *An older library:* its way back ends at that publish in any case, since it refuses the new `MANIFEST` and has no call that opens an older generation.

**What today's code does at the four places,** read in `zig/src/core/` and not run. All four must change in B1.

| Place | Function | Today | With kept files |
| --- | --- | --- | --- |
| Publish | `publication.publishDecoded` | Writes every section under a new name, looks at each again, syncs, renames `MANIFEST`. Saves nothing of the old one | Rule 2; the last check of kept files |
| Prune | `lifecycle.pruneSupersededWithSource` | An older generation is complete if `documents-N` and `lexical-N` exist, whether it was ever published or not | Rules 1, 5, 9 |
| Import | `importer.importJsonKeeping`, then `lifecycle.publishSerializedKeeping` (with a name channel `publishSerializedWithFilenameKeeping`) | The same publish and prune under the lock. A `MANIFEST` it cannot decode counts as absent (`generation_alloc.requireAboveFloor`) | Rules 2, 6 |
| Cleanup | the `errdefer` lines of `publishDecoded` | On an error before `MANIFEST` is known to be renamed: removes each section the *new* `MANIFEST` names that it has come to. All are new today, so nothing is lost | Rule 4. By names, a full disk would take the current generation's documents |

For rule 8: `writeAtomicIdentified` looks at `MANIFEST` after renaming it, and if it does not find its own file (a failing `stat`, or a second hard link to it, made by a backup tool in that moment) it writes once more. Should that second write fail, it returns an error although the new `MANIFEST` stands, and the cleanup then removes the sections it names. That is possible today, needs two faults at once, and was read and not tried.

**What a reader of an old generation sees:** just what it sees today. A handle that is open holds its files open or mapped, and answers from them also after their names are gone. A reader that has read `MANIFEST` of generation `G` and not yet opened its files finds all of them as long as `G` is kept, *also the ones older than `G`*; otherwise the open fails with `FileNotFound`, and a second try reads the new `MANIFEST`. No file is ever changed in place.

**A crash between two steps:**

| Dead after | On disk | The next open | The next write |
| --- | --- | --- | --- |
| some new sections | files above the current number | the old generation | takes a higher number; its prune removes them once they are below the current one |
| `manifest-N.hybman` | the table file of the still current generation | the old generation | finds it, compares the bytes, goes on; other bytes are written again |
| the check of the kept files | the same | the same | the same |
| a failed publish, in its cleanup | some of its own files | the old generation | the same as in the first row |
| the renaming of `MANIFEST`, before the sync | the old one or the new one, by the file system | whichever it is, whole: every file of both exists | as usual |
| before or during the prune | too many files | the new generation | its prune removes them |
| the tables' removal, before the sections' | sections no table names | the new generation | they go |

**The scan** (`lifecycle.scan`) counts by the same tables: a file with a lower number that the current table names is *current*, one that a kept table names is *superseded*, one that none names is an *orphan*.

**An older library in the same folder** keeps none of these rules. Its import replaces a `MANIFEST` with a table without saving it, and its prune goes by documents and lexical, so files that kept generations share go. The current generation is whole after it, and the next write by a newer library goes on from there ([F-109](../failure-register.md#inside-one-engine-added-by-the-design)).

**A folder that is synced after all** has no rule here. A writer on a copy where a file of a kept generation has not yet arrived takes that generation for incomplete and removes the rest of it, and the removal travels back. In the reader's model two of three possible sets of late files led to it. The current generation is not touched. It matters more than today, since one file now serves many generations: [F-105](../failure-register.md#inside-one-engine-added-by-the-design), [VQ-304](../open-questions.md#questions-of-the-design). The rule for a host stays: never in a synced folder.

**What the model says.** Files as names in a dictionary; a death after every step, a failure at every step with its cleanup and a death inside that, a removal that fails; `keep_generations` 1, 2, 3, 20 and none, changed between calls; files shared by up to thirty generations; writes by an older library; damage to a table, to a kept file and to `MANIFEST`; a file that is lost. In the long run of 23 December 2026, 2,685,646 publishes under rules 1 to 9 showed no fault: the current generation never lost a file, no kept one lost a file its table names, nothing that looked complete was not, and what no table names was gone after two prunes. Rules 1 to 5 alone, in 2,697,810 publishes, still failed through the four gaps that 6 to 9 close. The first text, in 2,296,092, showed all seven kinds of fault the model looks for. **What it does not show:** two writers at once, a file system that reorders renames, times, and whether the code will do what the rules say.

What it gives, *arithmetic* on the phone-shaped base: a change of waiting entries alone writes the state, about 6.7 MB (80,000 × 84 bytes, section 3; 9.9 MB with today's record), and not 24.4 MB. With d3 it writes about 0.3 MB. For shops it gives a new price list without touching the text ([part e](commerce.md)).

### 3. The waiting list, once

The list of files whose names are known and whose text is not. S6-T68 measured the designs. **The maintainer has not chosen.** Both, drawn into this format:

| | **ds**: only in the state section | **d3**: a base file and one file of changes |
| --- | --- | --- |
| Where | `state-N` as today; S6-T68 left `HYBSTA03` unchanged | kinds 8 and 9; the state no longer holds waiting files |
| Entry | 124 bytes at 48-byte paths | 71 bytes (S6-T68, d2's form), base and delta alike |
| In `MANIFEST` | `pending_counts`: one row for each pair of root and label set `{root_id, required_labels, count}` | the same |
| One change writes (60,000 waiting) | 12.6 MB | 5.2 to 5.5 MB |
| App cycle, 60,000 / 80,000 with 240-byte paths | 43 / 84 ms (today 128 / 343) | 41–42 / 73–76 ms |
| Highest memory, same two | 104 / 186 MiB (today 114 / 233) | 117 / 207–209 MiB |
| Open | 1.5 ms (today 34 / 92) | 1.5 ms |
| Lines of code | 250 to 500 | 900 to 1,500 |
| Folding | none | the delta is folded into a new base above max(1,024, count / 8) changes |
| Update equals fresh build, byte for byte | **yes** | for all other files; for the list only the **content** is equal |

(All figures S6-T68, prototypes, a Mac, except the entry sizes.) **This design's working choice: ds writes, and the reader knows both from its first day** ([VD-51](../decisions.md)). Then d3, if ever wanted, comes with a writer only and no second one-way step for any phone that has this library or a newer one.

**Plain ds misses the roadmap's own measure, by a little.** On the phone-shaped base the copy in `MANIFEST` is 9.30 MB of the 24.43 (116 bytes × 80,000, [S6-T58](../../tasks/S6-T58.md)). Taking it out leaves **15.1 MB, where "under 15" is asked** *(arithmetic; the same sum gives 12.6 MB at 60,000, which is what S6-T68 measured)*.
S6-T68 did not say so, as it measured other sizes.

**The cure, inside the same one-way step:** a third, shorter record in the state section, for waiting files. The 76-byte record of `HYBSTA03` holds a SHA-256, a count of passages and a chunker, all empty for a file never read. The waiting form (flag bit 7, section magic `HYBSTA04`, form 4 in the table), 36 bytes: `root_id u32, flags u32, size u64, mtime_ms i64, label_count u32, path_length u32, moved_from_length u32`.
40 bytes less an entry: **about 11.9 MB** for the small change, 84 bytes an entry, still equal to a fresh build. It costs perhaps 80 to 120 lines *(guess)*. Nobody has run it. It needs the maintainer's word with the choice itself ([VD-62](../decisions.md)). Below, "ds" means ds with this record unless a figure is marked S6-T68.

- **What reading d3 costs now:** the reader and checker of kinds 8 and 9 with test files made by a script, perhaps 300 to 400 lines *(guess)* that no phone uses at first. Against INV-09 (complexity earned by measurement) that is a small debt, taken to avoid a step that cannot be taken back.
- **If ds alone is chosen:** these lines go; d3 later is a second one-way step (its kinds are `required`).
- **If d3 is chosen now:** the state section loses its waiting records; three more crash tests; the app's highest memory stays about today's.
- **If "leave it" is chosen:** the table still stands without it, but then the step brings a phone too little. In that case, wait with the table until phase 2 needs it.

**What stays in `MANIFEST`:** the lists `skipped` and `unchunked` of its `meta` (files too large or unreadable; blank files). They are short in the folders seen so far, and nobody has counted them on a phone. If a folder has ten thousand unreadable files, they are a megabyte there, as today.

#### A lost or damaged list

What happens to each call, for a library from B1 on. *(A working assumption, with [VD-51](../decisions.md). The first text gave kinds 8 and 9 the class `required` and also said that a missing file does not refuse the open; both can be true only if the open does not look at the file.)*

| The file of the list | Open | Search | Listing, and status with names | Update |
| --- | --- | --- | --- | --- |
| **ds**, `state-N` missing | opens | answers | refused by name; the counts stay: "80,000 known, list lost" | writes everything anew and says `recovered: "missing_section"`; the new list holds only what that call named |
| **ds**, `state-N` damaged | opens | answers | refused by name | refused by name (`apply.openPrevious` sums the file); the way out is a fresh build |
| **ds**, state in an unknown form | opens (class `kept`) | answers | refused by name | refused by name |
| **d3**, kind 8 or 9 missing | opens | answers | refused by name; the counts stay | **refused by name**; the way out is a fresh build |
| **d3**, kind 8 or 9 damaged | opens | answers | refused by name | refused by name |
| **d3**, kind 8 or 9 in an unknown form | **refused**, with kind and form | – | – | refused |
| **d3**, and the library does not know the kinds (VD-51 answered *no*) | **refused**, with kind and class | – | – | refused |

- **The open reads only the table's entries** for kinds 8 and 9: class, form, name, length as written. It does not open the files. Their presence, length and checksum are looked at when the first call needs a name from the list.
- **No search reads the list,** in any mode: what a search says of waiting files are the counts in `MANIFEST`. So nothing wrong with the list can touch an answer or its coverage.
- An error is one of three words: missing, damaged, or *newer than this library*. A host may repair the first two and must not repair the third.
- A library from before B1 refuses the folder in every row, since it does not know the table.

### 4. Counts per set of labels

Needed to weigh words without betraying hidden documents ([VD-03](../decisions.md), VQ-24). Today `scope.Statistics` works them out at the first such question: a table of sets × words. It takes 8.6 to 13.1 ms at 48,000 files; the whole first search after an open, with roots named, 15 to 25 ms ([review of S6-T54](../../reviews/2026-12-18-s6-t54-what-the-text-is-made-of.md)).

**Kind 15, only when a measure asks:** header 48 bytes; the sets (root ordinal u16, packed labels); for each set its passages u32 and total length u64; then **sparse** lists, one for each set but the largest: (word ordinal gap, count), both varints. The largest set's counts are the dictionary's minus the sum of the others, so an index with one set stores nothing.
**Built when** *this table* takes over 50 ms on a real phone or server (today a quarter of that on a Mac, so nothing presses), or when cards are published (phase 6). Until then it stays worked out in memory. Above 64 sets a root: as today, counted exactly.

### 5. Origin

A generation number orders one index's states. For several instances two more facts are needed: whose index, and which owner's term. **Kind 16**, 64 bytes: magic and version (16), partition id (16 random bytes, **given by the host**, never made by the core; in a message it is a name in text, so these bytes in hexadecimal after a kind and a colon), owner's key (32); `term` and `sequence` stand in the entry's two counts, and sequence = generation.
A lone phone has none. Its files stay equal between two builds, as they could not with a random number inside.

### 6. Bounds

For each list of 128 postings or more, one row for each block of 128: last passage (gap), bytes, largest count, smallest length. With any `k1 ≥ 0` and `0 ≤ b ≤ 1` the part of a word grows with its count and falls with the length, so `part(largest count, smallest length)`, rounded up, bounds the block for **any** plan. *Computed plainly in binary32 this corner is not always a bound: it can lie a few units below a real score, so it needs a fixed margin ([HYP-1](../research-track/hyp-1-bounds-for-any-plan.md), [VQ-341](../open-questions.md)).* Its own file, so that the lists stay as they are.
*Arithmetic:* 48,000 files with 6.2 million postings (S6-T56) give at most about 48,000 blocks, about 6 bytes each, 0.3 MB of a 133 MB index.
**Not built in phase 2 by default.** Lists have no way to skip today and nobody has measured a need at the project's sizes; a question with facets must visit every match anyway; and a phone's lists are short. The measures that start it are in [part e](commerce.md) and [part i](instance-among-others.md).

### 7. Segments

Reserved by the segment column and kind 17, designed in [part g](small-writes.md), built only if VD-08's second trigger comes. An index with more than one segment is one-way for older libraries. **A phone with one segment never meets that step.**

## How an older folder is read

- All readers stay: `HYBMAN01`, `HYBMAN02` flags 0 to 9, every section format. The first update writes one whole generation the new way; the old stays whole until `MANIFEST` is replaced.
- `import-json` keeps writing what it writes today, byte for byte. New with B1: it first saves the `MANIFEST` it replaces (2a, rule 2).
- `MANIFEST` in a synced folder may arrive before its files. As today, that is refused and then right once they land ([F-64](../failure-register.md)).

## What is one-way for an index on a phone

| Step | One-way? |
| --- | --- |
| The section table, with ds and the reader of d3 | **Yes, for every library before it** |
| Values, vectors, origin | No for reading, from B1's library on. An older library cannot *update* such an index |
| A new form of the state section | No for reading; yes for updating |
| A new form of documents, lexical, source or names | **Yes, each time**, unless old and new are written side by side for a while |
| Passage keys, bounds, label counts | No, both ways |
| d3's writer later | No, if VD-51 is taken as recommended |
| Segments | Yes, and only for an index that uses them |

**The way back, and two doors that stay open.** After the step, a library from before B1:

- **refuses the folder in every call that opens it or updates it,** by name, and changes nothing. That includes a full rebuild into the same folder: also with `fresh`, `apply.zig` reads the present `MANIFEST` first. So "a fresh index" means **a new folder, or this one emptied by the host**. The phone app does that today: on `UnsupportedFlags` it discards its index folder and feeds a new one.
- **does overwrite it in one call: `ss_import_json`** (and `searchd import-json`, `init-demo`). The importer asks only that its number be above all numbers in the folder, and there a `MANIFEST` it cannot decode counts as absent (`generation_alloc.requireAboveFloor`). It then puts its own in place: the newer index is lost to every reader, though its section files stay. **Libraries already out cannot be mended, and nothing in this design stops them.** From B1 on the importer should tell "newer than I am" from "damaged" and refuse the first; that changes what a call promises, so it is a question ([VD-82](../decisions.md)).

What the host and its user see, step by step: [moving an index](moving-an-index.md).

*Which hosts can meet either,* read in the phone app's source: it calls no import, and asks only in the mode for words, never with a vector. So neither door touches it. A host that imports JSON over a folder it also updates, or that brings vectors of its own, can.

**What a host can do about the door that stays open:** ship one library in one app, as the phone app does, so that no older one ever meets the folder; and where several programs share a folder (a server and a command line of another age), bring all to B1 before the first one writes, or import only into a new folder.

## Concurrency

As today: one writer behind `WRITER.LOCK`; any number of readers, each keeping its generation through open files and mappings; the core never waits for a reader.

## What it costs, and what it should give

| What | Today | After | Kind |
| --- | --- | --- | --- |
| One change, 60,000 waiting | 19.6 MB, 90 ms | 12.6 MB, 36 ms (plain ds); about 10.2 MB with the short record | S6-T68, prototype; arithmetic |
| One change on the phone base, 80,000 waiting | 24.4 MB | 15.1 MB plain, about 11.9 MB with the short record | S6-T58; arithmetic |
| Waiting entries alone, 80,000 | the same | about 6.7 MB (ds), 0.3 MB (d3) | Arithmetic |
| Open | 34 ms | 1.5 ms | S6-T68 |
| `MANIFEST` size | up to megabytes | about 1.2 KB with one root; 114 bytes more for each further root and 57 for each pair of root and label set; about 100 bytes for each file listed under `skipped` or `unchunked` | Arithmetic: 64 + 7 × 64 + 167 for names + 502 for `meta` as `searchd index` writes it with one root and one count. No list of older generations is in it |
| A saved table for each older generation kept (2a) | none | the size of its `MANIFEST`: 1.2 KB each, so 1.2 KB at `keep_generations: 2` and 23 KB at 20. **With ten thousand files under `skipped` it is 1.0 MB each**: 1.0 MB at 2, 19 MB at 20, and each change writes that megabyte twice, once as `MANIFEST` and once as the saved copy. Without the option they stay for ever, as the sections do today | Arithmetic: 1,181 bytes + 100 for each file listed |
| Library | | +10 to 20 KB | Guess |
| One changed file at 100,000 read files | 166.9 MB (7 December, not retaken) | **the same** | Not helped before segments |

## What could go wrong

[F-55 to F-58, F-64, F-70](../failure-register.md). New: [F-86](../failure-register.md#inside-one-engine-added-by-the-design) (a kept file pruned while named), F-87 (a `derived` section goes stale), F-88 (a class chosen wrongly, so that an old reader gives a wrong answer instead of refusing), F-105 to F-109 (retention: a synced folder, a failed publish, a damaged kept file, a table that cannot be read, an older library's import).

**What guards against F-87.** A `derived` section is right only for the documents it was made from. Three things keep it so. An older writer builds its table from the kinds it knows and copies no entry it does not know. The entry carries the length and the checksum of the file, and the reader compares both with the file itself: that finds a file put under the wrong entry. And a writer that *keeps* a derived file (section 2) may do so only if the files it was made from are kept in the same step. The third is a rule for the writer, so it has a test.

No section header of today holds the number of its generation, and the formats do not change, so there is no number to compare. **A new `derived` kind can do better:** its header carries the checksums of the files it was made from (kinds 13 to 15), and then a reader can check the third thing too, against the table's own entries.

## How it is proven

1. Every section file of an update equals a fresh build's, byte for byte (ds). `MANIFEST` equal after generation numbers are set aside.
2. All answers of the conformance sets equal before and after, over the six fixture folders of older formats.
3. A crash at each step of publishing, by the present method of fault injection, with kept files included; then open, search, update.
4. A test library that knows one kind less, against an index with a `required`, `kept` and `derived` unknown kind: refuse, read-only, read and write. And an old `derived` file put back **with** its own old entry (VT-STORE-06).
5. **Retention, twice.** First the model of the rules, which runs today. Then the engine through the same cases: the reader's seven, the four of rules 6 to 9, and random sequences with `keep_generations` 1, 2, 3, 20 and none through thirty generations. After each prune, exactly the files of the generations that stay are there, and each of those can be opened from its table. A process killed between any two steps, a fault at each, and a cleanup killed halfway.
6. **On the phone-shaped base**: bytes of one small change under 15 MB, highest memory of update and open not higher than 0.13.24, open not slower, answers equal. *Stop:* memory or opening worse. That is the measure of the roadmap's phase 4, first step.

## What it needs from the maintainer

VD-08 as assumed; the waiting-list choice of S6-T68; [VD-51](../decisions.md) (reader of d3 from the start), [VD-52](../decisions.md) (the table with three classes), [VD-62](../decisions.md) (the short record), [VD-80](../decisions.md) (how long an old form is written beside a new one), [VD-81 and VD-82](../decisions.md) (two refusals that change what a call promises, for libraries from B1 on), [VD-97](../decisions.md#asked-after-the-outside-review) (a write into a folder that is synced), [VD-86](../decisions.md) (the new pruning).

## Alternatives refused

- **One more flag bit for each addition,** as eight times before. Each is one-way for every phone.
- **The files of older generations listed in `meta`,** as the first text of this part had it, "at most 8, as now". There is no such limit today, and the list belongs to the generation it speaks of (section 2a).
- **Generations from before the table counted by today's rule,** with a mark in the header for where tables began (`table_since`). A dead write from before passed as a generation, and each import set the mark anew above generations that share files (third reading, finding 1).
- **All new sections in `meta` as JSON keys,** as the profile. Works, but then no reader can be told "you must not ignore this". An ignored filter shows wrong results.
- **One database file (SQLite or another).** A dependency in the base mode (INV-06), and the crash-safe publish is already won.
- **All later layouts fixed now, to the byte.** They would be guessed without a user. The table fixes the *rule of extension* and only what is needed is laid out.
- **Values updated in place inside a file.** The first draft of the vision has it. A reader could see half a price, and a crash could leave one. A small file written anew and named by the manifest gives the same with today's safety.
- **A random identity in every index.** It ends "two builds, same bytes".

## Weakest point, by its author

The three classes are easy to state and easy to choose wrongly for a new kind, and only a review stands against that. And 2a now has nine rules where today has one. They were found one by one, by readers and by a model, which says that there may be a tenth. The gain of kept files for the *usual* phone cycle is small: there some text does change each time, and the text's sections are then written whole.
