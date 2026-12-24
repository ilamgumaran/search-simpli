# B1b. The waiting list in one place, and a clean-up that reads tables

- **Step:** B1 of the [order of work](../design/order.md), second of three parts with one release ([B1a](B1a-section-table-and-readers.md), [B1c](B1c-the-switch-one-way.md))
- **State:** Proposed, not started
- **Ready:** waits for B1a
- **Depends on:** B1a
- **Tools first:** T-08, T-09
- **Needs from the maintainer:** what B1a needs, nothing more
- **Size:** M to L: about 600 lines (a guess; 500 before the clean-up after a failed publish came in)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing a shipped library does. The new form is written **only when a test asks for it**
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task). Decisions and what else they would mean: the table of [B1a](B1a-section-table-and-readers.md). **Which files stay: by [the seven rules in B1a](B1a-section-table-and-readers.md#the-rules-for-which-files-stay), not by section 2a of the design as it stood; the design's text follows in S8-T7.**

## Why

The list of files that are known by name only is written twice at every change, once in `MANIFEST` and once in the state file. On the phone's shape that is 79 % of the 24.4 MB one small change writes (S6-T58). This task writes it once. It also builds the clean-up of old generations anew, because B2 will let one generation use another's files, and today's clean-up would take such a file away. **The clean-up is the most dangerous change in this whole plan: its first design lost files when a reader modelled it, its present rules have been run only as a model, and a fault in it loses data.**

## What

By [the store](../design/store.md), section 3, and the seven rules in B1a. All behind a switch that only tests can turn.

**Part 1. Where the list is used, then stop.** Today these read `Folder.pending`, filled from `meta` by `scope.zig`: `service.completeness` and what stands beside it in `ops/service.zig`, `ops.listFiles`, `filename_response.zig`'s count of pending files, and in the writer `apply.loadPrevious` and `apply.buildGeneration`. Report for each: does it need the names, or a number? Those that need a number take it from `pending_counts`; the others read the state section at first use, through `scope.Loads`.

**Part 2. The writer of the list, once.** In `core/apply.zig` (`stateRefs`, `buildGeneration`), `core/incremental_state.zig` and `core/manifest.zig` (`writeMetaPending`): waiting files go only into the state section, as the short record; `meta` gets `pending_counts`, one row for each pair of root and set of labels.

**Part 3. The writer of the table.** `MANIFEST` with entries for kinds 1 to 7, `table_since` carried on from the generation before.

**Part 4. The table files, by every writer.** `manifest-N.hybman` is saved before `MANIFEST` is replaced, in `core/publication.zig`, in the one place that all go through (`publishDecoded`): updates, fresh builds and `importer.importJsonKeeping`. No path replaces `MANIFEST` without it.

**Part 5. The clean-up, two of them.** (a) *After a failed publish:* by the list of files this write has put in place (`landed` in `publishDecoded` is nearly that list), in place of the names in the new `MANIFEST`. (b) *Of old generations:* `lifecycle.pruneSupersededWithSource` and `lifecycle.scan` work by the table files; the floor in `generation_alloc.highestAbove` counts every name of the shape `name-N.hyb…`. Table files go first, then the folder is synced, then the sections. A table that cannot be read: its generation is not retained, its file goes, the status says so. Compared with the model, state by state.

**Part 6. The fresh build keeps nothing** (`indexer.buildFolderDetached` and the rebuild in one folder): it is the way out of a damaged kept file, so it writes all files anew. A test holds it.

Traps, from S6-T68's test and the source:

- The clean-up of a failed publish goes today by the names in the `MANIFEST` it meant to publish (the `errdefer` lines of `publishDecoded`). That is right while every file is new. With one kept file, a full disk at the state file would delete the current documents.
- With `keep_generations: 2` the rule "what the current `MANIFEST` names stays" takes away a file that the kept older generation names (T4). It was built and run there, and it failed.
- `highestAbove` does not count source and profile files today, and would not count a new kind: a file left by a killed writer then has the number the next writer wants, and the folder refuses every update (T3).
- `pending_counts` has a row for each different set of labels: 400 sets made 26.8 KB (T8). Say what happens at 10,000 sets.
- A table that cannot be read must cost its own generation and nothing else: not the current one, and not removal for ever. Today's `scan` and prune have no word for "this one is lost"; the status gets one.

## Not in this task

Keeping an unchanged file in the shipped writer (B2); here only a test writer does it, so that the prune is tried on shared files. Turning the switch (B1c). d3's writer. A change of what `keep_generations` means to a host.

## Acceptance

1. VT-STORE-04: with the switch on, an update equals a fresh build byte for byte in every section file, on the folders of the update tests, D-PROSE 12,000 and D-PHONE; `MANIFEST` equal with numbers set aside.
2. VT-STORE-07: a fault and a kill at every numbered step of a publish, **with changes that keep files as well**: the old state or the new one, the next update works, and nothing is left after two prunes. A failed publish has removed no file it did not create.
3. **The cases of B1a's model, the same ones, against the engine:** a crash after every step; `keep_generations` 1, 2, 3, 20 and none; shared files; a reader on an old generation; an older library's import; a damaged table; a damaged kept file. After each the folder holds exactly the files the model says.
4. VT-STORE-11: thirty generations, a test writer that shares files up to 25 back, `keep_generations` 1, 2, 3, 20 and none and changed between calls, an import and a killed write of an older library among them. Each generation that stays opens from its own table and answers as when it was current.
5. VT-STORE-10: without a state file, search works and the status names the lost list with its number.
6. Every answer equal with the switch on and off, `index_status` and `list_files` in full, hidden files included.
7. With the switch off every published byte equals `main`'s.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-STORE-04 | differential | made in the tests; D-PROSE 12,000; D-PHONE |
| VT-STORE-07, VT-STORE-11 | crash | made in the tests; the numbered steps of T-09 |
| VT-STORE-10 | unit | D-PHONE, state removed |

**Tools needed first:** TB-08 ([T-08](T-08-phone-shaped-index.md)), TB-09 ([T-09](T-09-faults-for-kept-files.md)).

## Stop and ask

- The Zig and the model disagree in one state. Neither is right until the orchestrator has said which.
- Any case where the clean-up removes a file that the current `MANIFEST` or a readable table of a retained generation still names.
- An answer needs the names where the design gives only a number.
- An update of 80,000 waiting files needs more memory than `main`'s.

## For the tester

- **The seven failures of the third reading, each shown not to happen,** now in the engine: (1) the leftover of an older library's killed write counted as a generation; (2) an import that does not save the table it replaces; (3) a generation counted as complete with its state file gone; (4) a fresh build that keeps a damaged file; (5) the clean-up of a failed publish deleting files of the current generation; (6) one unreadable table that blocks all removal; (7) a file that arrives late in a synced folder. For the seventh there is no rule: show what happens, and that it is said.
- **Crash points and sequences of your own, not the numbered ones and not the model's:** kill the process from outside at random times, a thousand times, with a reader opening the folder all the while. Then count files by hand from the tables. The numbered steps are the builder's idea of where a crash can be.
- **The disk's order.** After a rename and before the sync either order can be on the disk. Try both for the pair *table file, `MANIFEST`* and the pair *table files, sections*.
- **Two different libraries take turns** on one folder: `main` before B1 (must refuse), this one with the switch off over a folder written with it on. Does the second refuse, go on in the new form, or go back? Say what it does and whether that is meant.
- **`keep_generations`** of 1 after 20, of 20 after 1, and left out after 2. A generation number near the largest one.
- **Files that are not ours** beside the index: `notes-7.hybx`, a folder named `state-3.hybstate`, a link. None may be removed.
- **Planted faults:** the clean-up forgets one kept file; removes a table after its sections; stops at an unreadable table; a failed publish removes by names; an import saves no table; the floor skips profile files.
- **Shapes:** nothing waiting; only waiting files; 200,000 waiting; 400 label sets; a root removed.
- **The first status after an open**, by time and memory: it is now the first reader of the state file.

## On a phone

Nothing: a shipped library does not take this path before B1c.

## Risks

- **Most likely to go wrong:** a generation that should stay loses one file, and nobody notices until a slow reader opens it.
- Can cause F-86, F-59 and F-104. Prepares the closing of F-57.

## Least sure of

Whether the switch can be kept honest. Code that only tests reach can work there and fail in a real run; B1c's first part therefore repeats the crash tests with the switch gone.
