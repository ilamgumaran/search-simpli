# B2. A file whose bytes stay is not written again

- **Step:** B2 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for B1c released and read back on a phone, and VD-53
- **Depends on:** B1c
- **Tools first:** T-06, T-08, T-09
- **Needs from the maintainer:** [VD-53](../decisions.md): may the status give the number of waiting files without their names? Written on the recommendation, yes, as an option of the request. *No:* part 4 falls, and the first status after each open goes on reading the whole list; the rest stands
- **Size:** M: about 400 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges, and takes the phone figures
- **What moves:** the package number and the natives; one option of `index_status` (`waiting: "counts"`), so the contracts' minor number. No format: B1's readers know kept files. The option is the maintainer's
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task). **Which files stay: by [the nine rules in B1a](B1a-section-table-and-readers.md#the-rules-for-which-files-stay), which are those of the design's section 2a as S8-T7 wrote it.**

## Why

When only the list of waiting names changes, the text and the word lists stay the same to the last byte, and still they are written again. On the phone's shape such a change would write about 6.7 MB in place of 11.9 (arithmetic). For a shop it is the step that lets a price change leave the text alone. How often a phone's update touches waiting names only is not known (VQ-210); if it is seldom, a phone gains little, and the design says so.

## What

By [a file may stay when its bytes stay](../design/store.md#2-a-file-may-stay-when-its-bytes-stay) and the nine rules in B1a.

1. **What stays, then stop.** With B1c's library, for each named change of T-08: which section files come out equal byte for byte? A table in the Report. It says what the step can give before it is built.
2. The writer of **updates** (`apply.buildGeneration`, `publication.publishWithScratchRecorded`): a section whose length and checksum equal the previous entry's is not written; the entry names the old file and the generation that wrote it. If no read file is added, changed or removed, documents, lexical, source and names are not even built. **A fresh build, an import, and an update that could not open the generation before keep nothing.**
3. Before `MANIFEST` is renamed, each kept file is opened again and compared with its table entry: length and checksum. This second look does not see a damaged body. The first one does: an update opens the generation before and sums its documents, lexical, source and state files whole (`apply.openPrevious`), and refuses when one is wrong. Names and profile are not summed there today (`buildFilenames`, `loadProfileSection` make them again): **they are kept only if this update summed them whole.** A file that fails the check fails the publish and is not touched; the way out is a fresh build. A `derived` file (the profile) may be kept only when the files it was made from are kept in the same step: a rule no reader can check, so it gets a test.
4. `index_status` with `waiting: "counts"`, answered from `pending_counts` without reading the state file (`ops.indexStatus`, `service.completeness`; contract, tool schema). **`ss_status` takes no request,** so over the C interface, and so in Dart and in the phone app, the option can only come with an option of `ss_open_with` (B3) or with a new exported name. Ask at the start which; until it is there the phone's first status reads the whole list as today.

## Not in this task

Side values (D4). Changing a file in place, ever. d3's writer. Sharing between folders.

## Acceptance

1. VT-STORE-12: a change of waiting names only, on D-PHONE: under **7.5 MB** in all five runs.
2. VT-STORE-13: VT-STORE-07, VT-STORE-11 and VT-STORE-23 again, and every case of the retention model (VT-DOC-03), now with the engine's own writer sharing files; thirty generations, `keep_generations` 1, 2, 3, 20, none.
3. In VT-STORE-23, now with the engine's own writer: a byte of a kept file is damaged: the index is refused by name, a fresh build in the same folder writes every file anew, and it opens. A kept file is removed instead: the next update keeps nothing, writes everything and succeeds.
4. VT-STORE-14: the counted status equals the status by the whole list, for five sets of labels, and hidden entries are in neither.
5. An update still equals a fresh build, file by file, whatever name the file has. `MANIFEST` differs only in names and generation numbers.
6. A change of a read file is not slower and not larger in memory than B1c's, by the five-run rule.
7. VT-PHONE-01, and the bytes of a change of waiting names read on both phones.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-STORE-12 | time | D-PHONE, five runs |
| VT-STORE-13 | crash | made in the tests |
| VT-STORE-14 | differential | D-PHONE, five label sets |
| VT-PHONE-01 | device | D-PHONE |

**Tools needed first:** TB-09 with kept files ([T-09](T-09-faults-for-kept-files.md)), TB-08 ([T-08](T-08-phone-shaped-index.md)), TB-06 ([T-06](T-06-phone-measures.md)).

## Stop and ask

- One crash case leaves a mixed state.
- The previous generation was written by a library before B1, and something would have to be kept from it: ask whether that is worth a case of its own.
- Two files with equal length and checksum and unequal bytes are found by any means.

## For the tester

- **The seven failures of the third reading, each shown not to happen,** again, now that the engine's own writer shares files: (1) the leftover of an older library's killed write counted as a generation; (2) an import that does not save the table it replaces; (3) a generation counted as complete with its state file gone; (4) a fresh build that keeps a damaged file; (5) the clean-up of a failed publish deleting files of the current generation; (6) one unreadable table that blocks all removal; (7) a file that arrives late in a synced folder. For the seventh there is no rule (F-105, VQ-304): show what happens, and that it is said.
- **Crash points and sequences of your own,** and not the builder's list.
- **A kept file damaged on disk** after it was written: one byte, for each kind. Text, words, source and state: does every update refuse by name? Names and profile: is a new one written, and never the damaged one kept on? What does the open say, and does the fresh build really mend it, naming no old file?
- **A chain:** one file kept for thirty generations, then changed; then `keep_generations` lowered. Then a reader on the oldest.
- **Planted faults:** a kept profile after its documents changed (F-87); a kept file that the clean-up forgets (F-86); the check before the rename left out; a fresh build that keeps; a failed publish that removes by names, or after the renaming was tried; an update that lost a file and still keeps the others.
- **Rename of a read file; a file touched without a change; labels of a root changed; the same change twice.** Which files stay is not obvious in any of them.
- **The status by counts** with labels: ask as someone who may see nothing.

## On a phone

VT-PHONE-01, and one figure more: the bytes written by an update that touches waiting names only, under 7.5 MB.

## Risks

- **Most likely to go wrong:** a shared file is lost in the clean-up. It is what B1a's model and B1b's tests exist for.
- Can cause F-86 and F-87. Closes F-57 for changes of names.

## Least sure of

Its worth on a phone. VQ-210 asks for a week of counters in the app; without them the step rests on arithmetic for one kind of change.
