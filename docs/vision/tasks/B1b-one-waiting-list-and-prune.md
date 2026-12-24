# B1b. The waiting list in one place, and a clean-up that reads tables

- **Step:** B1 of the [order of work](../design/order.md), second of three parts with one release ([B1a](B1a-section-table-and-readers.md), [B1c](B1c-the-switch-one-way.md))
- **State:** Proposed, not started
- **Ready:** waits for B1a
- **Depends on:** B1a
- **Tools first:** T-08, T-09
- **Needs from the maintainer:** what B1a needs, nothing more
- **Size:** M: about 500 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing a shipped library does. The new form is written **only when a test asks for it**
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task). Decisions and what else they would mean: the table of [B1a](B1a-section-table-and-readers.md).

## Why

The list of files that are known by name only is written twice at every change, once in `MANIFEST` and once in the state file. On the phone's shape that is 79 % of the 24.4 MB one small change writes (S6-T58). This task writes it once. It also builds the clean-up of old generations anew, because B2 will let one generation use another's files, and today's clean-up would take such a file away. **The clean-up is the most dangerous change in this whole plan: nobody has run its rule but the model of B1a, and a fault in it loses data.**

## What

By [the store](../design/store.md), sections 2a and 3. All behind a switch that only tests can turn.

**Part 1. Where the list is used, then stop.** Today these read `Folder.pending`, filled from `meta` by `scope.zig`: `service.completeness` and what stands beside it in `ops/service.zig`, `ops.listFiles`, `filename_response.zig`'s count of pending files, and in the writer `apply.loadPrevious` and `apply.buildGeneration`. Report for each: does it need the names, or a number? Those that need a number take it from `pending_counts`; the others read the state section at first use, through `scope.Loads`.

**Part 2. The writer of the list, once.** In `core/apply.zig` (`stateRefs`, `buildGeneration`), `core/incremental_state.zig` and `core/manifest.zig` (`writeMetaPending`): waiting files go only into the state section, as the short record; `meta` gets `pending_counts`, one row for each pair of root and set of labels.

**Part 3. The writer of the table.** `MANIFEST` with entries for kinds 1 to 7, `table_since` carried on from the generation before.

**Part 4. The clean-up.** `manifest-N.hybman` is written before `MANIFEST` is replaced, in `core/publication.zig`. `lifecycle.pruneSupersededWithSource` and `lifecycle.scan` work by the tables; the floor in `generation_alloc.highestAbove` counts every name of the shape `name-N.hyb…`. Table files go first, then the folder is synced, then the sections. Compared with the model of B1a, state by state.

Traps, from S6-T68's test and the source:

- With `keep_generations: 2` the rule "what the current `MANIFEST` names stays" takes away a file that the kept older generation names (T4). It was built and run there, and it failed.
- `highestAbove` does not count source and profile files today, and would not count a new kind: a file left by a killed writer then has the number the next writer wants, and the folder refuses every update (T3).
- `pending_counts` has a row for each different set of labels: 400 sets made 26.8 KB (T8). Say what happens at 10,000 sets.
- When the clean-up cannot *read* a table file, it removes nothing. When the content is *damaged*, that generation does not count as complete. These two must not be one branch.

## Not in this task

Keeping an unchanged file (B2). Turning the switch (B1c). d3's writer. A change of what `keep_generations` means to a host.

## Acceptance

1. VT-STORE-04: with the switch on, an update equals a fresh build byte for byte in every section file, on the folders of the update tests, D-PROSE 12,000 and D-PHONE; `MANIFEST` equal with numbers set aside.
2. VT-STORE-07: a fault and a kill at every numbered step of a publish: the old state or the new one, the next update works, and nothing is left after it.
3. VT-STORE-11: thirty generations, a test writer that shares files up to 25 back, `keep_generations` 1, 2, 20 and none and changed between calls. After each publish the folder holds **exactly** the files that the model of B1a says, and each generation that stays opens from its own table and answers as when it was current.
4. VT-STORE-10: without a state file, search works and the status names the lost list with its number.
5. Every answer equal with the switch on and off, `index_status` and `list_files` in full, hidden files included.
6. With the switch off every published byte equals `main`'s.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-STORE-04 | differential | made in the tests; D-PROSE 12,000; D-PHONE |
| VT-STORE-07, VT-STORE-11 | crash | made in the tests; the numbered steps of T-09 |
| VT-STORE-10 | unit | D-PHONE, state removed |

**Tools needed first:** TB-08 ([T-08](T-08-phone-shaped-index.md)), TB-09 ([T-09](T-09-faults-for-kept-files.md)).

## Stop and ask

- The Zig and the model disagree in one state. Neither is right until the orchestrator has said which.
- Any case where the clean-up removes a file that some table in the folder still names.
- An answer needs the names where the design gives only a number.
- An update of 80,000 waiting files needs more memory than `main`'s.

## For the tester

- **Crash points of your own, not the numbered ones:** kill the process from outside at random times, a thousand times, with a reader opening the folder all the while. Then count files by hand from the tables. The numbered steps are the builder's idea of where a crash can be.
- **The disk's order.** After a rename and before the sync either order can be on the disk. Try both for the pair *table file, `MANIFEST`* and the pair *table files, sections*.
- **Two different libraries take turns** on one folder: `main` before B1 (must refuse), this one with the switch off over a folder written with it on. Does the second refuse, go on in the new form, or go back? Say what it does and whether that is meant.
- **`keep_generations`** of 1 after 20, of 20 after 1, and left out after 2. A generation number near the largest one.
- **Files that are not ours** beside the index: `notes-7.hybx`, a folder named `state-3.hybstate`, a link. None may be removed.
- **Planted faults:** the clean-up forgets one kept file; removes a table after its sections; counts an unreadable table as damaged; the floor skips profile files.
- **Shapes:** nothing waiting; only waiting files; 200,000 waiting; 400 label sets; a root removed.
- **The first status after an open**, by time and memory: it is now the first reader of the state file.

## On a phone

Nothing: a shipped library does not take this path before B1c.

## Risks

- **Most likely to go wrong:** a generation that should stay loses one file, and nobody notices until a slow reader opens it.
- Can cause F-86, F-59 and F-104. Prepares the closing of F-57.

## Least sure of

Whether the switch can be kept honest. Code that only tests reach can work there and fail in a real run; B1c's first part therefore repeats the crash tests with the switch gone.
