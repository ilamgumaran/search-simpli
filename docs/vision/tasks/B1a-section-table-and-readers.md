# B1a. The table of sections, and every reader it needs

- **Step:** B1 of the [order of work](../design/order.md), first of three parts, **released one version before the switch** (a working assumption, VD-98) ([B1b](B1b-one-waiting-list-and-prune.md), [B1c](B1c-the-switch-one-way.md))
- **State:** Proposed, not started
- **Ready:** waits for the choice of S6-T68, VD-08, VD-51, VD-52, VD-62, VD-81, VD-82, VD-86, VD-98, and S6-T48 merged or refused
- **Depends on:** nothing
- **Tools first:** T-10, T-11
- **Needs from the maintainer:** the choice of [S6-T68](../../tasks/S6-T68.md) and VD-08, VD-51, VD-52, VD-62, VD-81, VD-82, VD-86, VD-98 (table below), asked together
- **Size:** L: about 700 lines, 300 to 400 of them the reader of a later form (a guess; the design says 1,000 to 1,400 for all of B1)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** the package number and the natives; two new errors in the header and the Dart package (`UnsupportedSectionForm`; the refusal of VD-81). **Nothing is written in the new form.** Each of these is the maintainer's
- **Phone:** one ordinary install, since it is released; no figures, since nothing is written in the new form. The phone reads B1c

Rules that hold for every task: [here](README.md#rules-for-every-task).

| Decision | Written on the recommendation | If the maintainer decides otherwise |
| --- | --- | --- |
| S6-T68's choice | *ds*: the waiting list once, in the state section | *d3:* its reader here becomes the main one, and B1b writes kinds 8 and 9. *Leave it:* the whole of B1 waits until phase 2 needs the table |
| [VD-08](../decisions.md) | No rewrite of the store now | A rewrite: B1 is replaced by a design that does not exist |
| VD-51 | The reader knows d3's base and changes from its first day | *No:* part 4 falls, 300 to 400 lines fewer; d3 later is a second one-way step |
| VD-52 | The table with three classes comes in the same release as the list | *The list alone:* a flag bit and 250 to 500 lines in all; B1a shrinks to the short record, and values and vectors each cost phones a step later |
| VD-62 | The short record of 36 bytes for waiting files | *No:* part 3 falls, and B1c's bar becomes "under 16 MB", since plain ds gives 15.1 (arithmetic) |
| VD-81 | A library from B1 on refuses, over an unknown `kept` kind, the mode `vector` with a vector or without, and `hybrid` with one | *As today:* `hybrid` answers by words and says the index has no vectors, which is untrue; `vector` gives an empty list |
| VD-82 | An import by a library from B1 on does not replace a `MANIFEST` that is newer than itself. Libraries already released go on doing it; nothing here can stop them | *As today:* part 5's second half falls |
| VD-98 | This part is released by itself, one version before B1c | *One release for all three:* nothing here changes; B1c's VT-STORE-25 falls, and an app that goes back builds anew |
| VD-86 | Old files go by the nine rules below, and a file may be kept for the next generation | *No:* no file is ever kept. Part 1, B1b's parts 4 to 6 and B2 fall, and so does what D4 and C4 save |

## Why

Each time the engine learned to store something new, every phone took a step it could not take back: an older library no longer opened the index. That happened with eight flags in six versions of the format. This task gives the index a table of contents that says, for each piece, whether a reader who does not know it may go on. New kinds of data then stop locking older libraries out. It builds only the *reading* side. What it cannot read when it is released costs a second such step later, so it has to be complete.

### The rules for which files stay

The first text of the design's [section 2a](../design/store.md#2a-which-generations-stay-once-files-are-shared) **lost files of a generation that should stay**: a reader modelled it and ran 481,071 publishes. S8-T7 has rewritten that section. All three parts of B1, and B2, are written on its nine rules, which are working assumptions until [VD-86](../decisions.md) is answered. Its model ran 2,685,646 publishes under them and found no fault; rules 1 to 5 alone still lost files in five ways. **No engine code exists, and a model is not the engine.**

1. **An older generation stays only by its table file,** `manifest-N.hybman`: it decodes, carries the number *N*, and every file it names is there with the length it gives. Older generations from before the tables have none, are not counted, and go with the first prune.
2. **Every writer saves the `MANIFEST` it replaces, every time:** update, fresh build, import, with any `keep_generations` and without it.
3. **Only an update keeps files.** A fresh build and an import write everything.
4. **A failed publish removes only what it created itself,** by a list it holds, never by the names in the `MANIFEST` it meant to publish.
5. **A table that cannot be read ends its own generation and nothing else.** Its table file goes, then what no readable table and not the current `MANIFEST` names. The write's report counts it (`lost_generations`), the status names it (`unreadable_tables`).
6. **The saved copy may have today's old form.** An import still writes a `MANIFEST` without a table, and it is saved byte for byte like any other. So at the upgrade the one generation being replaced stays, and the older ones from before the tables go.
7. **An update that could not open the generation before keeps no file.**
8. **Once the renaming of `MANIFEST` was tried, a failed publish removes nothing.** The call may say "failed" when the name has changed.
9. **Want is not damage.** No memory or no free file handle: the prune removes nothing this time and counts one failure. A read error of the disk, or "not permitted", does count as a table that cannot be read.

**The prune's order:** table files, a sync of the folder, sections, a sync. No section header holds a generation number; a kept file is guarded by length and checksum.

## What

By [the next format](../design/store.md#the-design-the-next-format), sections 1 and 3, and [moving an index](../design/moving-an-index.md).

**Part 1. The model, extended to the steps the Zig code will take, and run. Then stop.** This is B1's first gate. `tests/test_vision_retention_model.py` (**VT-DOC-03**, passes today) holds the nine rules and the first text's beside them. First write down the exact order of single steps the code will have, from today's code: the publish (`publication.publishDecoded`: each section put, the look at what has landed, the folder's sync, `MANIFEST`, the sync again) with the table file's place in it; the clean-up of a failed publish (its `errdefer` lines, before the renaming of `MANIFEST` was tried and after); the prune (`lifecycle.pruneSupersededWithSource`); the import; the fresh build; the update that keeps files, as B2 will do it. Then extend the model to these sequences and run it:

- a crash after **every** step, and an error of the disk at every step;
- `keep_generations` 1, 2, 3, 20 and none, and changed between calls;
- kept files shared across generations, from 1 to 25 back;
- a reader on an old generation;
- an older library's import in the same folder, and its killed write before the upgrade;
- a damaged table; a damaged kept file; a kept file that is gone, then an update;
- a renaming of `MANIFEST` that is done and reported as failed;
- a table that cannot be read for want of memory or of a file handle, beside one that the disk will not read.

All sequences for small numbers of publishes, random ones for long runs. Checked after each: the current generation has all its files; so has each retained one, by its table; nothing looks complete that is not; what nobody names is gone after two prunes. The Report says how many sequences ran and which sentence of the rules had to change. **B1b runs the same cases against the engine.**

**Part 2. The table.** In `core/manifest.zig`: flag bit 10 (`0x0400`), header, entries of 64 bytes, names, classes, forms; read by `decodeV2` and `decode`. An unknown class counts as `required`. The checks at open are the design's: bounds, names safe and different, no kind twice in a segment, required kinds present, lengths, headers against entries. `validateSnapshotHeaders` and `snapshot_open.openScopedWith` take the names and lengths from the table. **The encoder exists for the tests only.**

**Part 3. The short record.** `core/state_section.zig` and `core/incremental_state.zig` read `HYBSTA04`, form 4: the 36-byte waiting record under flag bit 7 (`inspect`, `formOf`, `decodeSectionInto`, `decodeBinaryInto`).

**Part 4. The reader of d3.** *New* `core/pending_section.zig` for kinds 8 and 9, a base and one file of changes, with test files made by a script. No phone uses it at first. **The open reads only the table's entries for these kinds; the files are looked at when a call first needs a name from the list.** What each call does with a missing file, a damaged one and an unknown form: [the design's table](../design/store.md#a-lost-or-damaged-list), row by row. Report its true size (VQ-211).

**Part 5. What a library does with what it does not know.** An unknown `required` kind, or a known one in a higher form: refuse the open and name kind and form. `kept`: open, refuse the update; refuse the mode `vector`, with a vector or without, and `hybrid` with a vector (VD-81), at the door of `ss_query` (`queryImpl` in `abi.zig`) and in `ops.searchKnowledge`, where `vector_ignored` is made today. `derived`: open, update, leave it out. An import (`importer.importJsonKeeping`, `generation_alloc.requireAboveFloor` with `decodableManifestGeneration`) tells *newer than I am* from *damaged*, and refuses the first (VD-82). The new errors enter `errorCode` in `abi.zig`, `search_simpli.h` and the Dart package.

Traps, from S6-T68's test and the source:

- New errors reach the host as `SS_ERR_INTERNAL` unless they are entered in `errorCode` (S6-T68, T8). A host must be able to tell *newer* from *damaged*: it repairs the second.
- `lifecycle.zig` keeps the current files in arrays of eight, and seven names are in use (T8). More names pass the end.
- `decodableManifestGeneration` answers 0 for every `MANIFEST` it cannot decode, whatever the reason.

**Not here:** the warning `index_in_synced_folder`. It comes with B1b, whose prune is what can lose a late file.

## Not in this task

Writing the table, the list in one place or the short record in a shipped library (B1b behind a test switch, B1c for all). Pruning. Values, vectors, segments: only their numbers are kept free.

## Acceptance

1. The extended model passes in the suite, and its long run is in the Report: step sequences, crashes, cases, and every rule that had to be mended, before the first commit that touches `zig/`. Each of the third reading's seven failures is a case in it.
2. VT-STORE-05, its first half: every kept older folder (`tests/fixtures/index-*` and six from T-10) opens and answers as before.
3. VT-STORE-06: three made folders with an unknown kind of each class, and the fourth with an old `derived` file beside its own old entry; VT-STORE-20: a known kind one form higher, for each of the seven kinds.
4. VT-STORE-21, the half about this library: its own refusals by VD-81 and VD-82, and a *damaged* `MANIFEST` still replaced by an import as now. No document says that they stop a library already released.
5. VT-STORE-08: 10 million inputs or 8 hours, whichever is later, for each of: `MANIFEST` with a table, state in form 4, d3's base and its changes.
6. All answers and all published bytes equal to `main`'s, on the project's question sets and the folders the update tests make: nothing new is written.
7. VT-STORE-10, the half that needs no writer: every row of the design's table for kinds 8 and 9 and for the state in an unknown form, on made folders; a search reads the list's file not once.
8. The library grows by not more than 20 KB (the design's guess), and an open of an old folder is not slower by the five-run rule.
9. New format pages beside `docs/manifest-format-v2.md` and `docs/state-section-format-v3.md`, from which the tester can write a reader without the source.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-STORE-05 (old folders, new library), VT-STORE-06 (with the planted old pair), VT-STORE-20, VT-STORE-21 (this library's half) | compatibility | D-DEVICE; made folders |
| VT-STORE-10 (made folders; the state's half is B1b's) | unit | made folders |
| VT-STORE-08 | fuzz | kept folders as seeds |
| VT-DOC-03, extended to the steps of the code | model | made in the test, fixed seeds; the longer run with `VISION_RETENTION_LONG=1` |

**Tools needed first:** TB-10 ([T-10](T-10-older-libraries.md)), TB-11 ([T-11](T-11-fuzzers.md)).

## Stop and ask

- After part 1, always. A rule that the model breaks is mended by the orchestrator, not in the code.
- The design's section 2a and the nine rules above say different things. The design wins, and this file is mended first.
- The reader of d3 passes 500 lines: VD-51 was recommended at 300 to 400.
- An older library, on a folder with the table, does anything but refuse by `UnsupportedFlags`.
- The table needs a field the design does not have.

## For the tester

- **The seven failures of the third reading, each shown not to happen,** here in the model, in B1b and B1c in the engine: (1) the leftover of an older library's killed write counted as a generation; (2) an import that does not save the table it replaces; (3) a generation counted as complete with its state file gone; (4) a fresh build that keeps a damaged file; (5) the clean-up of a failed publish deleting files of the current generation; (6) one unreadable table that blocks all removal; (7) a file that arrives late in a synced folder. For the seventh there is no rule (F-105, VQ-304): show what happens, and that it is said.
- **Crash points and sequences of your own in the model:** two crashes in a row; a crash during the clean-up that follows a crash; writers in turn with other `keep_generations`; an import between two updates that keep files; a table file copied from another folder with a number that fits. The builder's model asks his questions, not yours. Write your sequences down before you read his.
- **The four rules added last,** 6 to 9: take each away in the model and see that a file is lost. A rule whose absence nothing shows is not tested.
- **Does the model take the code's steps?** Compare its list of steps with `publishDecoded` line by line. A model of a tidier program proves nothing.
- **Write a reader from the format page alone** and let it read a table the test encoder wrote. Everything you had to guess is a fault of the page.
- **Damage with the checksum made right again:** a name `../x`, a name twice, an entry count of 256 and 257, a file name that runs past the names, a length one too large, class 3, form 0, a kind in two segments, a table of format 2.
- **Planted faults:** an unknown class taken for `derived`; a `required` kind passed over; the class `kept` that lets an update through and loses the file.
- **The words a host sees** for each refusal, through C and Dart, compared with the header. The phone app matches one text today.
- **Memory:** entries times 64 bytes from a file that claims four thousand million of them.
- **Documents:** do the format pages say what older libraries do, and was it tried with a real one?

## On a phone

Nothing. The app's test that takes flag bit 10 for "a bit no core has assigned" must take another bit; that is a change in the app's repository.

## Risks

- **Most likely to go wrong:** the reader is released and lacks one case, which then costs phones a second step.
- Next to it: a retention rule that is right in the model and is not what the code does.
- Can cause F-88 (a kind with the wrong class) and F-87. Helps against F-29, F-56 and F-103.

## Least sure of

Whether the library of this part, released alone, does right over a folder that B1c has written: it reads the new form and writes today's (VT-STORE-25, in B1c, asks it). And whether a model finds what a disk does: it knows no errors of the disk, no file system that turns two renames round, and no two writers at once.
