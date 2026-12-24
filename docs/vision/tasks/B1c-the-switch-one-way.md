# B1c. ONE WAY: the shipped writer uses the new form

- **Step:** B1 of the [order of work](../design/order.md), last of three parts, released with B1b and **one version after B1a** (VD-98, a working assumption) ([B1a](B1a-section-table-and-readers.md), [B1b](B1b-one-waiting-list-and-prune.md)). **This is the part that cannot be taken back on a phone,** but by the one release that already reads the new form.
- **State:** Proposed, not started
- **Ready:** waits for B1a released and on both phones, B1b, and the maintainer's yes to the tester's report
- **Depends on:** B1a, B1b
- **Tools first:** T-06, T-08, T-10
- **Needs from the maintainer:** what B1a needs; and **a yes of its own before the release, given on the tester's report**. Written as if it comes. If it does not, B1a and B1b stay on `main` unused, and nothing is lost
- **Size:** S: about 100 lines, most of the work is measuring (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews, takes the phone figures, and merges only after the maintainer's word
- **What moves:** **the format on disk, for every index at its next change**; the package number, the natives, the header's text, the changelog
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task). Decisions and what else they would mean: the table of [B1a](B1a-section-table-and-readers.md). **Which files stay: by [the nine rules in B1a](B1a-section-table-and-readers.md#the-rules-for-which-files-stay); they are those of the design's section 2a as S8-T7 wrote it.**

## Why

One small change on the phone's shape writes 24.4 MB today (S6-T58). With the list written once, in the short record, about 11.9 MB is expected; that is arithmetic and not a measurement. Opening gets faster too: 34 to 1.5 ms at 60,000 waiting files in S6-T68's prototype on a Mac. The price is that an older library refuses the index after the first change, and the host then builds it anew.

## What

**Part 1. Everything measured with the switch on, then stop.** In scratch, before the switch is thrown: bytes, time and highest memory of the named changes of T-08 on D-PHONE, against `main`; the open; the highest use of space of the first update in the new form; the true size of `MANIFEST` (VQ-211).

**Part 2. The switch.** `apply.zig` (`applyParsed`, `buildGeneration`), `indexer.zig` (`buildFolderDetached`) and `publication.zig` write the new form always. The switch itself is removed. **Opening never converts** ([moving an index](../design/moving-an-index.md#the-first-update-after-b1)); an update that changes nothing still writes nothing. `import-json` goes on writing the sections and the `MANIFEST` it writes today, byte for byte, but saves the `MANIFEST` it replaces, as every writer does; and its own, in the old form, is saved by the next one.

**Part 3. The crash tests and the model's cases of B1b again,** now through the shipped path. The first update over an old folder is a case of its own: the one generation being replaced is saved in its old form and stays, as `keep_generations` asks; older ones from before the tables are not counted and go with the prune. A reader that holds one open: what does it see on each system?

**Part 4. The documents a host needs:** in the header, in `docs/generation-lifecycle.md`, `docs/incremental-indexing.md`, `docs/publication-recovery.md` and the changelog: what is one-way, when it happens, what an older library says, that a rebuild into the same folder is refused as well, that a released library's import still replaces the newer index and nothing in B1 can stop that, that the first change keeps the generation it replaces and gives up all older ones when `keep_generations` is set, that the index must not lie in a synced folder.

**Part 5. Both phones, then the maintainer.**

## Not in this task

Keeping unchanged files (B2). Counts in the status answer without the names (B2, VD-53). Any new kind of section.

## Acceptance

1. VT-STORE-09: one small change on D-PHONE under **15.0 MB** in all five runs (24.4 today). Time, open and highest memory of update and open not above 0.13.24's by the five-run rule.
2. VT-STORE-04, VT-STORE-07, VT-STORE-11, VT-STORE-23 and all cases of the retention model (VT-DOC-03) pass through the shipped path: among them a renaming that reports wrongly, want of memory in the prune, an import between two updates, and an update after a file was lost, which keeps nothing.
   At the upgrade with `keep_generations: 2` the replaced generation is still there and opens by its saved copy.
3. VT-STORE-05, both halves: the new library reads every older folder; each of the last six libraries released before B1a refuses the new folder by `UnsupportedFlags`, and the folder has not one byte changed.
4. VT-STORE-21: the last library before B1a, over the new folder: open, search, update, rebuild with `fresh` all refuse and change nothing. Its import does overwrite, since VD-82 binds only libraries from B1 on; what comes of it is written into the documents as it is, and after it, and after the next update by this library, the current generation is whole (F-109): tried with `keep_generations: 2` over kept files, made by B1b's test writer.
5. VT-STORE-22: the first update with the free space cut down step by step: `NoSpaceLeft`, the old index answers, nothing left but what the next prune removes. The highest point is in the Report and in the documents.
6. All answers equal to `main`'s on the four question sets and D-PHONE. VT-TIME-02 again: no cell fails.
7. VT-STORE-25: B1a's library, one version back, opens the new folder, answers the same, updates it in today's form, and this one goes over again.
8. VT-PHONE-01 and VT-PHONE-02 on both phones; VT-PHONE-02 with two older apps, the one with B1a's library and one from before it.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-STORE-09 | time | D-PHONE, five runs |
| VT-STORE-05, VT-STORE-21 (the older library's half) | compatibility | D-DEVICE; made folders |
| VT-STORE-25 | compatibility | made folders; D-PHONE |
| VT-STORE-22 | crash | D-PHONE, `keep_generations` 1 and 2 |
| VT-PHONE-01, VT-PHONE-02 | device | D-PHONE; an index of the test app |

**Tools needed first:** TB-06 ([T-06](T-06-phone-measures.md)), TB-08 ([T-08](T-08-phone-shaped-index.md)), TB-10 ([T-10](T-10-older-libraries.md)).

## Stop and ask

- 15.0 MB or more in one of the five runs.
- Memory or open worse by the rule: the design's own reason to stop.
- One older library that opens the folder, or changes a byte of it.
- Any torn state, once. Do not mend and go on: report.
- Always, before the merge: the maintainer's yes.

## For the tester

Your report goes to the maintainer as it is. Write its first page for him.

- **Make the four folders of a phone's life yourself:** an old index, the same after its first change, after its second, and an old library put back over each. Say in plain words what a user would see.
- **An app killed by the system** during the first update in the new form, at random, a hundred times, on D-PHONE.
- **A synced folder, tried by hand:** `MANIFEST` arrives before its files, and after them; two libraries that take turns. Damage must be named, never searched.
- **The seven failures of the third reading, each shown not to happen,** in the shipped library, with real older libraries where one takes part: (1) the leftover of an older library's killed write counted as a generation; (2) an import that does not save the table it replaces; (3) a generation counted as complete with its state file gone; (4) a fresh build that keeps a damaged file; (5) the clean-up of a failed publish deleting files of the current generation; (6) one unreadable table that blocks all removal; (7) a file that arrives late in a synced folder. For the seventh there is no rule (F-105, VQ-304): show what happens, and that it is said.
- **A folder that was half pruned** by the old library before the new one came; one with the leftover of the old one's killed write; one with five generations of the old library, of which only the newest may stay.
- **Prune with every `keep_generations`** over a folder that goes over halfway: 1, 2, 3, 20, none. Then crash points and sequences of your own.
- **Bytes counted by you,** from the files' sizes and the system's own counter, and not from the engine's report.
- **Corpora beyond the phone's shape:** nothing waiting, one file, 48,000 read files, 100,000 read files. Is any of them worse than before?
- **Planted faults:** the writer leaves the list in `meta` as well (bytes must catch it); the old-form copy not saved at the upgrade; an import that saves no table; opening converts the index (a folder's bytes before and after an open).
- **What will be claimed:** "about half the writing". For whom is it not? Say it: an index with all its files read gains nothing.

## On a phone

VT-PHONE-01: the four figures, old and new build in turns on one day. VT-PHONE-02: the new app over an old index (opening writes nothing, the first change writes once); then the app before put back (B1a's library: it opens the index and goes on); then an app from before B1a (it names a newer index, builds anew, loses nothing it keeps). By the orchestrator, on both phones, **before** the maintainer is asked.

## Risks

- **Most likely to go wrong:** not the bytes, but a host. Another app than the known one may meet `UnsupportedFlags` and show "damaged".
- Can cause F-103, F-104, F-86, F-64 (worse than before, when two devices with different versions share a folder) and F-66. Closes F-57 for the phone's shape and gives F-56 its test.

## Least sure of

Whether 11.9 MB is what a real phone writes. The size of `MANIFEST`'s other lists (`skipped`, `unchunked`) on a phone has never been counted.
