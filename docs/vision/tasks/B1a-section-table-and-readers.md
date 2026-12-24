# B1a. The table of sections, and every reader it needs

- **Step:** B1 of the [order of work](../design/order.md), first of three parts with one release ([B1b](B1b-one-waiting-list-and-prune.md), [B1c](B1c-the-switch-one-way.md))
- **State:** Proposed, not started
- **Ready:** waits for the choice of S6-T68, VD-08, VD-51, VD-52, VD-62, VD-81, VD-82, and S6-T48 merged or refused
- **Depends on:** nothing
- **Tools first:** T-10, T-11
- **Needs from the maintainer:** the choice of [S6-T68](../../tasks/S6-T68.md) and VD-08, VD-51, VD-52, VD-62, VD-81, VD-82 (table below), asked together
- **Size:** L: about 700 lines, 300 to 400 of them the reader of a later form (a guess; the design says 1,000 to 1,400 for all of B1)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** the package number and the natives; two new errors in the header and the Dart package (`UnsupportedSectionForm`; the refusal of VD-81). **Nothing is written in the new form.** Each of these is the maintainer's
- **Phone:** no; the phone reads B1c

Rules that hold for every task: [here](README.md#rules-for-every-task).

| Decision | Written on the recommendation | If the maintainer decides otherwise |
| --- | --- | --- |
| S6-T68's choice | *ds*: the waiting list once, in the state section | *d3:* its reader here becomes the main one, and B1b writes kinds 8 and 9. *Leave it:* the whole of B1 waits until phase 2 needs the table |
| [VD-08](../decisions.md) | No rewrite of the store now | A rewrite: B1 is replaced by a design that does not exist |
| VD-51 | The reader knows d3's base and changes from its first day | *No:* part 4 falls, 300 to 400 lines fewer; d3 later is a second one-way step |
| VD-52 | The table with three classes comes in the same release as the list | *The list alone:* a flag bit and 250 to 500 lines in all; B1a shrinks to the short record, and values and vectors each cost phones a step later |
| VD-62 | The short record of 36 bytes for waiting files | *No:* part 3 falls, and B1c's bar becomes "under 16 MB", since plain ds gives 15.1 (arithmetic) |
| VD-81 | A question with a vector over an unknown `kept` kind is refused | *Fall back:* the answer says the index has no vectors, which is untrue |
| VD-82 | An import does not replace a `MANIFEST` that is newer than the library | *As today:* part 5's second half falls |

## Why

Each time the engine learned to store something new, every phone took a step it could not take back: an older library no longer opened the index. That happened with eight flags in six versions of the format. This task gives the index a table of contents that says, for each piece, whether a reader who does not know it may go on. New kinds of data then stop locking older libraries out. It builds only the *reading* side. What it cannot read when it is released costs a second such step later, so it has to be complete.

## What

By [the next format](../design/store.md#the-design-the-next-format), sections 1 and 3, and [moving an index](../design/moving-an-index.md).

**Part 1. A model of the retention rule, run before any Zig. Then stop.** The rule for which files stay ([section 2a](../design/store.md#2a-which-generations-stay-once-files-are-shared)) was thought through and **never run**, and a fault in it loses data. In Python, tracked beside the tests: a folder as a set of names, a publish as its written list of steps, a crash after every step, `keep_generations` 1, 2, 20 and none and changed between calls, files kept from 1 to 25 generations back, table files damaged, missing or not readable, a folder that goes over from the old form halfway. After every state three questions: does the current generation open; does every generation that should stay open from its own table; is anything left that nobody will ever remove. Walk **all** states for small numbers of generations, and random ones for long runs. The Report says which sentences of the design were wrong. B1b's Zig is later compared with this model.

**Part 2. The table.** In `core/manifest.zig`: flag bit 10 (`0x0400`), header, entries of 64 bytes, names, classes, forms, `table_since`; read by `decodeV2` and `decode`. An unknown class counts as `required`. The checks at open are the design's: bounds, names safe and different, no kind twice in a segment, required kinds present, lengths, headers against entries. `validateSnapshotHeaders` and `snapshot_open.openScopedWith` take the names and lengths from the table. **The encoder exists for the tests only.**

**Part 3. The short record.** `core/state_section.zig` and `core/incremental_state.zig` read `HYBSTA04`, form 4: the 36-byte waiting record under flag bit 7 (`inspect`, `formOf`, `decodeSectionInto`, `decodeBinaryInto`).

**Part 4. The reader of d3.** *New* `core/pending_section.zig` for kinds 8 and 9, a base and one file of changes, with test files made by a script. No phone uses it at first. Report its true size (VQ-211).

**Part 5. What a library does with what it does not know.** An unknown `required` kind, or a known one in a higher form: refuse the open and name kind and form. `kept`: open, refuse the update; refuse a question with a vector (VD-81) at the door of `ss_query` (`queryImpl` in `abi.zig`) and in `ops.searchKnowledge`, where `vector_ignored` is made today. `derived`: open, update, leave it out. An import (`importer.importJsonKeeping`, `generation_alloc.requireAboveFloor` with `decodableManifestGeneration`) tells *newer than I am* from *damaged*, and refuses the first (VD-82). The new errors enter `errorCode` in `abi.zig`, `search_simpli.h` and the Dart package.

Traps, from S6-T68's test and the source:

- New errors reach the host as `SS_ERR_INTERNAL` unless they are entered in `errorCode` (S6-T68, T8). A host must be able to tell *newer* from *damaged*: it repairs the second.
- `lifecycle.zig` keeps the current files in arrays of eight, and seven names are in use (T8). More names pass the end.
- `decodableManifestGeneration` answers 0 for every `MANIFEST` it cannot decode, whatever the reason.

**Left out on purpose:** the warning `index_in_synced_folder` that [moving an index](../design/moving-an-index.md#an-index-folder-that-is-synced-or-backed-up) gives to B1. It needs a list from the host at open, and no call takes one before B3's `ss_open_with`. The orchestrator says where it goes.

## Not in this task

Writing the table, the list in one place or the short record in a shipped library (B1b behind a test switch, B1c for all). Pruning. Values, vectors, segments: only their numbers are kept free.

## Acceptance

1. The model's run is in the Report: states walked, crashes, and every rule that had to be mended, before the first commit that touches `zig/`.
2. VT-STORE-05, its first half: every kept older folder (`tests/fixtures/index-*` and six from T-10) opens and answers as before.
3. VT-STORE-06: three made folders with an unknown kind of each class; VT-STORE-20: a known kind one form higher, for each of the seven kinds.
4. VT-STORE-21, the half about this library: VD-81's and VD-82's refusals, and a *damaged* `MANIFEST` still replaced by an import as now.
5. VT-STORE-08: 10 million inputs or 8 hours, whichever is later, for each of: `MANIFEST` with a table, state in form 4, d3's base and its changes.
6. All answers and all published bytes equal to `main`'s, on the project's question sets and the folders the update tests make: nothing new is written.
7. The library grows by not more than 20 KB (the design's guess), and an open of an old folder is not slower by the five-run rule.
8. New format pages beside `docs/manifest-format-v2.md` and `docs/state-section-format-v3.md`, from which the tester can write a reader without the source.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-STORE-05 (old folders, new library), VT-STORE-06, VT-STORE-20, VT-STORE-21 (this library's half) | compatibility | D-DEVICE; made folders |
| VT-STORE-08 | fuzz | kept folders as seeds |

**Tools needed first:** TB-10 ([T-10](T-10-older-libraries.md)), TB-11 ([T-11](T-11-fuzzers.md)).

## Stop and ask

- After part 1, always. A rule of the design that the model breaks is mended by the orchestrator, not in the code.
- The reader of d3 passes 500 lines: VD-51 was recommended at 300 to 400.
- An older library, on a folder with the table, does anything but refuse by `UnsupportedFlags`.
- The table needs a field the design does not have.

## For the tester

- **Your own crash points in the model:** two crashes in a row; a crash during the clean-up that follows a crash; two writers one after the other with other `keep_generations`; a table file copied from another folder with a number that fits. The builder's model asks his questions, not yours.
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
- Can cause F-88 (a kind with the wrong class) and F-87. Helps against F-29, F-56 and F-103.

## Least sure of

Whether this part should be released a version *before* B1c. Then an app that goes back one version could still open the new form. The ruling is one release for all three; the question costs nothing to ask again.
