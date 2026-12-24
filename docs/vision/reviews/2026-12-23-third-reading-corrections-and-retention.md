# Third reading: the corrections and the retention design

**Who read.** The reader of the [second reading](2026-12-23-second-reading-spec-and-design.md), a model of another family than the author's (Claude Sonnet 5.6; the author of the corrections is Opus 5.6). 23 December 2026.

**What was read.** The corrections of [S8-T6](../../tasks/S8-T6.md) at `d7acd2ea`: its Report, `design/store.md` with section 2a, the test rows of B1 and B2, the places the Report names, and the code of today that 2a builds on (`lifecycle.zig`, `publication.zig`, `generation_alloc.zig`, parts of `apply.zig` and `importer.zig`).

**What was run.** Stated with each part. The Zig engine was neither built nor run.

## Verdict

**The retention design is not yet safe to cut.** It never lost a file of the current generation, and table-era updates alone never lost a file of a generation kept by its table. Its second rule of completeness, and two things it does not say, break it.

## The retention design, modelled

A Python model of section 2a in scratch: the folder as names and contents, publish and prune as single steps (one file put, `MANIFEST` replaced, one file removed), a stop after any step, `keep_generations` 1, 2, 3, 20 and none, changed between calls, kept files shared across generations. Writers: B1's update; B1's `import-json` (old form), both without and with writing a table file; an older library's import, which prunes by today's rule. Exhaustive to 3 publishes (to 4 with `keep_generations` 2 and none), and 3,000 random sequences of 25 publishes for each set of writers: 481,071 publishes in all. Not modelled: two writers at once (the lock), errors of the disk.

### 1. High: rule 2 calls generations complete that are not (`design/store.md` 2a, "Complete", point 2)

"Below `table_since` and has `documents-N` and `lexical-N`" holds for more than generations from before the table.

- **A killed write of the older library, then the upgrade.** Publish; a second write killed after its documents and lexical files; B1's first update with `keep_generations: 2`. The leftover, never published, is the newest "complete" older generation. It stays, and **the generation really published before is removed**, under a reader that may hold its `MANIFEST`. (Today's rule has the same fault; the text says `table_since` guards against it.)
- **After any import, B1's own included.** The import writes the old form, so the next update sets `table_since` again, above generations that share files. Updates with `keep_generations` 2, 2, 2, 2; an import without the option; updates without it, then with 20: generation 2 counts as complete and its `state-2` is gone. It takes one of the places of the newest N − 1.
- **A killed B1 write below a reset `table_since`** counts as complete although it was never published.

Walks with an import that hit one of these: up to 2,457 of 3,000. **Mend:** drop rule 2. Every writer that replaces a `MANIFEST`, of either form, saves it as `manifest-N.hybman` when older generations are to stay; a generation is complete by its saved file alone. Older history of an upgraded folder is then given up once, which no reader opens. With this mend the model found nothing in 167,032 publishes, imports included. Add a killed old write and an import to VT-STORE-11; its "folder of the old form that goes over halfway" meets neither.

### 2. High: the import is not said to save the table it replaces (`store.md` 2a; "How an older folder is read")

`import-json` "keeps writing what it writes today". If B1's import replaces a `MANIFEST` with a table and saves no `manifest-N.hybman`, the generation just replaced is not complete and its files go, although `keep_generations: 2` promises it to a reader (3 publishes: update, update, import). **Mend:** say that every writer of `MANIFEST` saves it first (part of finding 1's mend).

### 3. High: a rebuild keeps a damaged file (`store.md` section 2)

A file is kept when the new bytes have the length and checksum **of the entry**, and before the rename only "length and header checksum" are looked at. A file whose body was damaged on disk has both. Today the open refuses it (`DocumentSectionChecksumMismatch`), and the way out in the same folder is a rebuild with `fresh`, which writes everything. Under section 2 that rebuild makes the same bytes, keeps the damaged file, and the index stays refused. **Mend:** `fresh` keeps no file; or a kept file's whole checksum is computed before it is named. A test row: damage a byte of a kept file, rebuild, open.

### 4. High: what a failed publish may remove is not said (`store.md` 2 and 2a; `publication.zig`, `publishDecoded`)

Today a publish that fails before the rename removes **every** file its `MANIFEST` names (the `errdefer` lines): all are new. With kept files some are the current generation's. A full disk at the state write would then delete the current documents. **Mend:** one rule: a failed publish removes only files it created; a kept file that fails its last check fails the publish and is not touched. VT-STORE-07 would find the fault only if its changes keep files; say so there.

### 5. Medium: one table that cannot be read stops all removal for ever

"Nothing is removed this time" is every time for a bad sector under an old table. The folder grows by each change. Which tables a prune reads is also not said. **Mend:** read newest first and stop at N − 1 complete; a table N names no file above N, so files above the unreadable N can still be removed safely; report it in the status, not only as a count.

### 6. Low: a folder that is synced after all

A writer on a copy where a retained generation's file has not yet arrived removes that generation, and the removal travels back (2 of the 3 possible late sets in the model). Today's rule does the like. `moving-an-index.md` already tells hosts never to sync; one sentence in 2a would say why it matters more now.

### 7. Low: the size of a table file

It holds the whole `meta`, `skipped` and `unchunked` with it. "About 1.2 KB" is the small folder; ten thousand unreadable files make each about a megabyte, and without the option they are never removed.
