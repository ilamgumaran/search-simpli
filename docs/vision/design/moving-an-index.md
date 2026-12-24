# Moving an index that is already on a phone

**Status: Proposed.** Part of the [design](README.md); belongs to [the store](store.md). What a host sees when the library under it changes. Read in this repository's source and in the phone app's; **nobody has tried any of it with B1, which does not exist.**

## Which steps touch an index on disk

Only B1, C4, D1 to D5 and G ([table](from-today.md#what-is-one-way-for-an-index-on-a-phone)). After all other steps the library can be put back at will. C1 adds a key to `meta` that an older library passes over and drops.

## The first update after B1

| Moment | On disk | What the user sees |
| --- | --- | --- |
| The new app starts and opens the old index | nothing changes. All old forms stay readable | search as before |
| It only searches, for days | nothing changes | the same |
| The first change that writes | a whole new generation in the new form, with the next number; the old one stays until the prune | one update takes as long as today's do; no message |
| The prune, at `keep_generations: 2` | the generation just replaced stays as the second one, by its saved `MANIFEST`, until the next update. All older ones go: they have no saved table ([store, 2a](store.md#2a-which-generations-stay-once-files-are-shared)) | nothing |

**Opening never converts.** So a user who tries the new app and goes back before any change lost nothing. The host should not force a write "to have it done".

**Space.** At rest today: two generations. On the phone's shape one is 24.4 MB ([S6-T58](../../tasks/S6-T58.md)), so 48.8. During the first update a new one of about 11.9 MB *(arithmetic)* comes on top, and scratch files without a name of the size of the new documents and word lists. After it 36.3 MB, after the second 23.8. **The free space needed at the highest point was not measured on this shape**; VT-STORE-22 does it. If there is too little, the write fails, says so (`NoSpaceLeft`), and the old index stays as it was; the host tries again at the next change.

## The app is put back to an older version

**One version back** *(if [VD-98](../decisions.md#asked-after-the-outside-review) is answered yes, on which this is written)*: the release before the switch reads the new form. It opens the index, answers the same, and at its next change writes a whole generation in today's form, as it always does; the next update of the app goes over again. Nothing is built anew. It works only over what B1c has written: **after B2** files are kept, and the release before B2 is B1c, which knows them.

**Further back:** after the first write in the new form a library from before B1 refuses to open the index: `ss_open: UnsupportedFlags`.

- **The present phone app is ready for this** (read in its source): it knows that very text, throws away its index folder, and feeds the files again from the copies it keeps. The user sees search with fewer results for as long as that takes, and the app's own words for it.
- **What is lost:** nothing the app keeps. Names of files whose text was never fetched come back with the next look at the folders.
- **A host that does not know the text** sees an open that fails for ever. The way out is a new or emptied folder; a rebuild into the same folder is refused as well.
- **From B1 on there is a second text:** `UnsupportedSectionForm`. A host must treat it like the first. It goes into the header file and the Dart package **with B1**, though nothing sends it yet, so that the app can know it before it is needed.
- `ss_import_json` of an older library overwrites instead of refusing, and no newer library can stop it. The phone app never calls it ([store](store.md#what-is-one-way-for-an-index-on-a-phone)).
- A test of the app uses flag bit 10 as "a bit no core has assigned". B1 takes bit 10, so that test needs another bit.

*Refused: a way back without a rebuild for libraries from before B1.* The files of the generation before the step still lie there until the second update, and so does the saved copy of its `MANIFEST`, which would revive it. But the changes since would be missing without a word, and the way would be open for one update only.

## An index folder that is synced or backed up

The index belongs to one device. In a folder that a cloud service copies, two devices write one `MANIFEST`, and today nothing looks for that ([F-64](../failure-register.md)). With B1 it gets worse: one device has the new app and writes the new form; the other, with the old one, refuses it, throws the folder away and builds its own; the service copies that back. Each undoes the other's work for as long as their versions differ. And between two devices of one version, a file of an older generation that arrives late makes the other remove that generation ([F-105](../failure-register.md#inside-one-engine-added-by-the-design)).

- **The rule for a host stays:** the index lies in the app's own space, never in a synced folder, and is left out of backups. An index of files the host still has can always be made again from them. That does not hold for records a host imported, for vectors a host gave, or for a file that is gone. A host that brings records or vectors keeps its own source of them, and whether an index that is the only copy is backed up or exported is [VQ-331](../open-questions.md).
- **What the engine adds.** The list of synced folders is the host's, since the engine is not to know names of services: `synced_paths`, at most 32 absolute paths. The index folder counts as synced if its real path is one of them or lies below one, compared by whole folder names.
  - **From B1b on, in every write that has a report** (`ss_apply_changes`, `ss_index_folder`): the request may carry `synced_paths`, and the report then has the warning `index_in_synced_folder`. *This is where it matters:* a host that writes first and asks for a status later, or never, would otherwise do the harm before it reads the warning. `ss_import_json` returns a number and no report, so it cannot say it; the header says so.
  - **From B1b on, in the status:** the request of `index_status` may carry the same list (`serve`, `mcp`, command line). `ss_status` takes no request, so in the C interface the list for it comes with the options of `ss_open_with`, which B3 brings ([part c](memory-and-handle.md)); until then a host of the C interface reads the warning in the report of its write.
  - **The write is done all the same.** Whether it should be refused is the maintainer's ([VD-97](../decisions.md#asked-after-the-outside-review)).
  - Without the list nothing is said. No list of such folders is ever complete.
- **A phone set up from a backup** brings either no index or an old one. Both are the cases above.

## What the host shows

| Case | Engine says | The host's sentence, a proposal |
| --- | --- | --- |
| Update as usual | nothing new | none |
| Older app over a newer index | `UnsupportedFlags` or `UnsupportedSectionForm` at open | "Search is being prepared again. Your files are not touched" |
| No space | `NoSpaceLeft` in the write's error | "Search could not take in the last changes: the phone is full" |
| Damaged | `SS_ERR_CORRUPT_SNAPSHOT` | as today: built anew |

The first and the last must not be told as one: the second line is not damage, and a host that reports it so sends people looking for a fault.

## How it is proven

VT-STORE-05 to VT-STORE-07, VT-STORE-21 and VT-STORE-22 on a Mac; VT-PHONE-02 on both phones, with the present app as "the old one" ([by step](../test-plan/by-step.md#b1-section-table-and-the-lean-list-one-way)).

## Weakest point, by its author

Only one host is known, and I read its source at one state. Another host may match on another text, or none.
