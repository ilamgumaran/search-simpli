**MAY MERGE WITH FOLLOW-UPS.**

# Review of S6-T56: an update that changes nothing writes nothing (18 Dec 2026)

No real change was kept wrongly in any of my cases, and no host is misled about the generation. I ran 51 steps in 26 cases of my own, each on the head and on 0.13.15 over clones of the same folder:

- **30 steps were kept.** In each one the folder's listing did not move. 0.13.15's write of the same step differs from the kept generation only in the definition's fields (FR-51).
- **21 steps were published.** Each one is byte-identical to 0.13.15's write, file for file.
- **The ten surviving plants.** The same 51 steps on a build with all ten of them applied at once (o01, o02, o09, o13–o17, o19, o23) give the same sides and the same bytes. Each of those terms is a second check of a fact that another term or the writer already fixes (table below).

The servers reload only after a publish. An outside writer's generation is still caught before the next request.

The figures are on a 48,000-file base of my own, warm, with 8 interleaved rounds after one discarded:

- an empty host batch takes 31.0 ms against 239.1 ms (13 %);
- a walk with nothing changed takes 785.5 ms against 1,002.4 ms;
- every peak is lower;
- the kept update writes 0 bytes where 0.13.15 writes 139.4 MB.

What is wrong is all in the words:

- **R1.** A kept report can say `roots_removed: 1`.
- **R2.** The new sentence about `WRITER.LOCK` says it "is only opened". It is opened for writing, so a read-only lock fails as before.
- **R3.** Six sentences still say every update publishes. The header's sentence tells a library host to close and reopen after every `ss_apply_changes`. After a kept update that costs about 31 ms at 48,000 files and buys nothing.

**Before the merge.** Corrections (1) to (4) below. None of those files is covered by the stamp, so `d4f70c03…` does not move.

**Follow-ups.** Corrections (5) to (7), which are in the stamp, go with the next Zig change, together with R4 to R8.

**What was reviewed.** Branch `verify/S6-T56-r1` at the task head `538548ea`, against `main` at `7ff55b0e` (0.13.15).

- **Read whole:** the task file (rulings 1 to 31, the three Reports, Validation 1), the diff of `apply.zig`, `indexer.zig`, `ops.zig`, `rpc.zig`, `mcp.zig`, `abi.zig`, `cli.zig`, the header, the schema, the Dart binding, `folders.py`, `kept_generation_test.zig`, `fold_test.zig`, and the CAP-28 record.
- **Read for the claims:** `applyParsed` (lines 869–1499), `loadPrevious`, `detectRenames`, `orderedFiles`, and `buildGeneration` (lines 4350–4815), to find what each byte of a generation depends on. Also `manifest.zig` (the v2 layout, `Meta`, `PendingEntry`), `incremental_state.zig` (`refers`, `encodePointer`), `rpc.zig`'s `Current.refresh` (S6-T31), and `fold.zig` `finishPiece`.
- **Built** in SCRATCH-R, each with its own cache folders:
  - a ReleaseFast library and `searchd` from the head (the library is `cmp`-equal to the committed macOS native);
  - the same from a detached worktree of `7ff55b0e`;
  - two plant trees: `all10`, with the ten surviving terms removed, and `dbg`, the head with a print at each `return false` of `keepsGeneration`;
  - the k3 plant of Part 0.

## Findings

### R1, low: a kept report can count a root removal (measured)

My case C01 sends one batch on a host base. The batch removes a root that holds no file (`remove_root box`), then names a path in that root. The root comes back as it was.

The update is kept, which is right: generation 1, listing unchanged, 0.13.15's write differs only in the definition's fields. But the report says `"roots_removed":1` next to `"published":false` (`SCRATCH-R/res/cases1.jsonl`, case C01, step 1). Three places say a kept report's `roots_removed` is 0:

- the changelog's 0.13.16 entry;
- FR-54's acceptance text in `cap-28-…md`;
- the header's comment on `ss_index_folder` (`search_simpli.h` lines 691–693).

The count is what the batch did, so it is not false about the batch, but it is false against those three sentences. A host that acts on `roots_removed` would act on a root that is still there.

- **Do (before the merge):** corrections (1) and (2), in the changelog and FR-54.
- **Do (follow-up):** either zero the count when kept, or correct the header in the same words (7).

### R2, low: `WRITER.LOCK` must exist and be writable, not only exist (measured)

Ruling 28's sentence, in the changelog and FR-52, reads "(the lock file `WRITER.LOCK` is only opened, so it must already exist)". I ran it on clones in `SCRATCH-R/runs/ro1`, with the modes restored after:

| folder | head | 0.13.15 |
| --- | --- | --- |
| mode 555, nothing changed, `WRITER.LOCK` present and writable | ok, `published=false` | `AccessDenied` |
| mode 555, a real change | `AccessDenied` | `AccessDenied` (same words) |
| mode 555, no `WRITER.LOCK` | `AccessDenied` | `AccessDenied` |
| folder writable, `WRITER.LOCK` mode 444, nothing changed | `AccessDenied` | `AccessDenied` |
| mode 555, `searchd index --update`, nothing changed | ok, kept | `AccessDenied` |

So V1 holds (the folder may be read-only), but the lock is opened for writing.

- **Do (before the merge):** correction (3), in two places.

### R3, low: six sentences still say every update publishes (by reading; one cost measured)

These sentences still say every update publishes:

- `zig/include/search_simpli.h` lines 913–916 (`ss_apply_changes`): "Publish one new generation … Close and reopen any handle on `dir_path` afterwards to see it."
- `zig/src/interfaces/abi.zig` lines 518–519 (comment).
- `zig/src/interfaces/cli.zig` line 193 (the `apply` usage line).
- `docs/mcp-server.md` line 85: "because every update rebuilds and publishes a complete new generation".
- `bindings/dart/search_simpli/lib/src/search_simpli_base.dart` lines 607–608 (`indexFolder`): "atomically publishes (or re-publishes/updates)".

`docs/requirements/cap-23-….md` line 18 says the same, but it is a record and stays.

The header sentence has a cost. A library host that follows it after a kept update closes and reopens for nothing. On my base that is `ss_open` 25.2 ms plus the first query's 5.8 ms (below), where the handle it already held answered the same bytes.

- **Do (before the merge):** corrections (4a) and (4b) (not in the stamp).
- **Do (follow-up, with the next Zig change):** corrections (5) and (6) (in the stamp).

### R4, info: an index with no roots is never kept (measured)

An index made by `searchd apply` with `{"changes":[]}` into a new folder has no roots. Every later empty batch on it publishes again: generations 2, 3, 4 on the head, as on 0.13.15. This happens through the CLI and through the library (`SCRATCH-R/runs/cli1`, folders `i` and `l`).

With one root and no file, the second call is kept (folders `k`, `n`). The print plant (`dbg`) shows the term that refuses: `apply.zig` line 1571, the count of roots against the manifest's and the state's. I did not trace which of the three counts differs.

This errs toward writing, as FR-53 allows. It is not a harm, but it is a case the record calls "nothing" that writes.

- **Do (follow-up):** one line in CAP-28's list of "written although equal", or keep it, as the next change to `loadPrevious` decides.

### R5, info: FR-53's list of "written although equal" lacks a respaced pointer (measured)

Case C13 rewrites `INDEX-STATE.json` with the same values and other spacing. The next empty update publishes on both builds, because the test compares the pointer byte for byte with what the writer would write. That is the safe side, and it is right.

- **Do (follow-up):** name it in the list, with R4.

### R6, info: no guard ties `keepsGeneration`'s flag list to the manifest's flags (by reading)

The test refuses each older form by name (v2, xxh3, lexical v3 and v4, text once, state v3, positions, catalog v6). A future flag, or a change to an encoder that sets no flag, would let a kept generation carry the older bytes on.

This holds on 0.13.15 too, which also re-encodes carried sections and never re-tokenizes them. But since S6-T56, the "first update brings it up" path that a no-change update used to give is gone.

- **Do (follow-up):** a comptime check or a test listing every `flag_*` of `manifest.zig` (`known_flags_v2`) against the ones `keepsGeneration` requires, so that a new flag fails a test until someone decides.

### R7, info: the ten surviving plants are second checks; keep them (measured and by reading)

See "The ten plants" below. No input needs any of the ten.

- **Do (follow-up, optional):** a one-line comment at each term saying which other term or which writer invariant makes it a second check. No test.

### R8, nit: `zig fmt` (by running)

`zig fmt --check zig/src/interfaces/abi.zig` fails on the head and passes on `main`: the new test's `var tmp` line has 8 spaces of indentation. `apply.zig` fails `zig fmt --check` on `main` as well; that is older. GitHub's workflows run no `zig fmt` check.

- **Do (follow-up):** `zig fmt` the file with the next Zig change.

## Is the test sound (item 1)

`kept_generation_test.zig` runs each case twice over the same bytes: once as the product runs it, and once on a copy with `apply.test_force_write` set. Its checks:

- **`kept`:** the listing (name, size, inode, mtime, ctime) is equal before and after. `expectDefinitionOnly` then compares the kept and the forced generation:
  - every numbered section file byte for byte;
  - the state section with bytes 24..32 and 40..48 masked, and the generation checked on each side;
  - the manifest field by field;
  - the meta with only `-N.` renamed;
  - the pointer with only the number and the state file's name changed.
- **`written`:** every file of the folder equals the forced write's file.

That is FR-51 as written. The switch skips only the `keep:` block (`apply.zig` line 1407), so the forced write is the head's own writer.

My own harness (`SCRATCH-R/drv/cases.py`, `h.py`) does the same check one level stronger: the "forced write" is 0.13.15's own library on a clone of the same folder. The definition-only diff masks the same offsets, and a self-test showed it flags a one-millisecond mtime change in three places (profile record, state entry, manifest payload) and passes a true nothing.

### The guards

What each term of `keepsGeneration` (`apply.zig` lines 1532–1639) guards, and what catches its removal. Plants o01 to o23 are the validator's; "C" cases are mine.

| term | it stops a kept update when… | caught by |
| --- | --- | --- |
| `state_bound`, `current != 0`, generations equal | the generation is not the one the state binds | o17 survives (second check of `mf.state == null`); C16 (a trace of 7 above) keeps at 1, then publishes 8 on both builds |
| `!fresh`, `options.profile`, `held.profile != null` | a rebuild, or a profile not carried | o09 survives (second check); o07 caught (22 failed) |
| manifest form flags, vectors, embedding | an older form (CFT-46) | C18, C18b (an index written by 0.13.15 is kept: its form is current); older fixtures publish (validator) |
| analyzer | another analyzer | refused before (`AnalyzerMismatch`) |
| filename channel, `catalog_v6` | the channel switched | kept-generation test "the options…" |
| `hasSource == any_retain`, source version | retention changed | o15, o16 survive (second checks of the roots' `retain_source`, o05 caught) |
| readable rule | the readable option changed | o06 caught (22 failed) |
| chunkers (id, `max_chars`, `overlap_lines`), second chunker | the chunking options changed | o08 caught; C33 (`.md` to `.txt`, same bytes) publishes |
| roots in order (id, label, kind, required labels, retain, origin) | a root changed | o04, o05 caught; C02, C25 publish; C07 (same roots declared in reverse order) is kept, which is right (the order recorded is the index's, not the request's) |
| file count = order length | a file added or removed | o13 survives (second check: roots equal ⇒ every state entry was in the order) |
| per file: root, path, status, `fresh`, `moved_from`, size, mtime, labels, hash, recorded move, chunker | the file changed | o18 caught; o02, o23 survive (second checks); C03, C08–C11, C14, C15, C20, C21, C32 publish |
| pending entries carry no record | a pending file became a file | C04 kept (pending twice, same values) |
| `prev_record == record` | the record key moved | C11 (directory renamed) publishes |
| source record length and sha | the retained text differs | o19 survives (writer invariant) |
| profile record time = file time | the profile's time is stale | o14 survives (writer invariant) |
| skipped list: root, path, size, labels, reason, count | a skipped file changed | o12 caught; o20 now caught by ruling 27's test (line 623); C06, C30, C31 publish or keep as they should |
| pointer bytes = `encodePointer(...)` | the pointer is missing, stale or respaced | C13 publishes (R5) |
| outside the test: `recovered`, `options.generation`, `test_force_write` | a recovery or an imposed number | o01 survives (second check: `recovered` ⇒ no previous engine) |

### My cases (item 1: at least 15 of my own, head and 0.13.15)

Each step clones the folder twice by `cp -c -R` from its real path, runs the head on one clone and 0.13.15 on the other, and then checks each side:

- **K** (kept): the head's listing is unchanged, and 0.13.15's write differs only in FR-51's fields.
- **P** (published): both builds publish the same number, and every file is equal.

Rows: `SCRATCH-R/res/cases1.jsonl`, `cases2.jsonl`. Summary line: `steps=51 K=30 P=21 R=0 M=0 violations=0`.

| case | steps (side; generation before → head / 0.13.15) |
| --- | --- |
| C01 a root removed and brought back by a change in it | K 1→1/2 (R1); nothing: K |
| C02 the same, the root back without its label | P 1→2/2 |
| C03 a move and its move back | P 1→2/2 (the move's trace is a change); nothing: K |
| C04 a pending file removed and set again; pending twice | K; K |
| C05 remove + add with other bytes claiming the old hash; a change claiming its own old hash with other bytes | P (the removal is real); K (rejected) |
| C06 a skipped file: same; other labels; no size claim; cap 250, still over | K; P; P; K |
| C07 the roots declared in reverse order | K |
| C08 a walked file turns invalid UTF-8 | P; nothing: K |
| C09 a walked file turns binary | P; nothing: K |
| C10 an empty file touched | P; nothing: K |
| C11 a directory renamed | P; nothing: K |
| C12 a walk over a copy of the folder at another path, times kept | K (no folder path is recorded) |
| C13 the pointer respaced, same values | P (R5); nothing: K |
| C14 a file rewritten in NFD, time restored | P; nothing: K |
| C15 a root that does not retain: same bytes and time; time + 1 | K; P |
| C16 a stray `documents-7` trace | K 1→1/8; a real change: P 1→8/8; empty with `expect_generation` 8: K |
| C18 a walked index written by 0.13.15, first head update | K |
| C18b a host index written by 0.13.15, first head update | K |
| C20 a walked file replaced by a symbolic link | P; nothing: K |
| C21 a `file` change, same bytes: with its time; with none | K; P; again with none: K |
| C25 a root holding a skipped entry removed and brought back | P |
| C30 a walk cap changed, file still over; cap lifted | P (added); K; P |
| C31 a walk budget: same; raised; same again | K; P; K |
| C32 a `file` change with its labels reordered | same order: K; reversed: P |
| C33 `.md` renamed `.txt`, same bytes | P; nothing: K |
| C38 a change with a wrong size claim | K (rejected, `size_mismatch`) |

## The ten plants (item 2, V5)

The ten terms below were removed all at once, in `SCRATCH-R/plants/all10` (diff: `SCRATCH-R/res/plant-all10.diff`). That build, run as the head over my 51 steps, gives `steps=51 K=30 P=21 R=0 M=0 violations=0` (`SCRATCH-R/res/cases-all10.jsonl`), which matches the head step for step.

| plant | term | redundant by | kind |
| --- | --- | --- | --- |
| o01 | `recovered != null` | `recovered` is set only where `openPrevious` failed, so `previous_engine` is null and the `keep:` block is not entered | code |
| o09 | `options.fresh` | `fresh` skips `openPrevious`: no previous engine | code |
| o17 | `state_bound` | `openPrevious` returns state bytes exactly when `mf.state != null`, which the flags term already requires | code |
| o23 | a fresh file and its hash | `fresh` is set only on a new File with no `prev_record`, and `detectRenames` clears it only while setting `moved_from`. So fresh means `prev_record` null (refused) or `moved_from` set (refused) | code |
| o02 | a file's hash | with `fresh`, `moved_from` null and `prev_record == record`, the file is the carried one, whose hash is copied from the loaded state | code |
| o13 | `position == order.len` | roots equal to `meta.roots` ⇒ every state entry was appended to the order at load, and the loop walks them in that order | code |
| o14 | the profile record's time | the writer sets `modified_ms = file.mtime_ms` in the same write as the state's time | writer invariant |
| o15 | the source section's version | `hasSource ⇔ any retaining root ⇔ version 2` in the writer, and the roots' `retain_source` is compared | writer invariant |
| o16 | `hasSource` | the same | writer invariant |
| o19 | source record length and sha | a HYBSTA03 reference exists only when size = length and hash = sha (`refers`), and the writer builds records from bytes whose sha is the file's hash | writer invariant |

The six "code" terms cannot change a result. The four "writer invariant" terms matter only for a generation this writer did not make: a hand-edited, damaged or foreign one. There they err toward writing. Keep all ten as belts; they are cheap. No input needs a test for any of them, and I found none that would fail without one.

## What a host sees (item 3)

- **Library (`ss_apply_changes`, `ss_index_folder` update):** the report's `generation` is the current one. It ends with `"published":false` only when kept, with no `pruned_files` or `prune_failures`. A report that published has no `published` field.
- **`searchd apply`:** prints `published=false` last when kept. With `--json` it prints the field last.
- **Pruning:** a kept update with `keep_generations: 1` pruned nothing (gen 3 kept, listing equal). The next published update left only generation 4's files (`SCRATCH-R/runs/keep1`).
- **`expect_generation`:** a host that sends the reported number chains correctly (C16, the servers below). One that sends "last + 1" after a kept update gets `stale` (CFT-45 and the changelog say so).
- **Dart:** `published` is `json['published'] as bool? ?? true`, and `toJson` writes it only when false (by reading; the validator's o22 plant is caught by `index_recovery_test`).

## The servers (item 4, measured)

`searchd serve`, head, with its requests from a file (`SCRATCH-R/runs/srv1`), in this order:

1. `find` at gen 1.
2. Empty `apply_changes`: gen 1, `published:false`.
3. `find`: byte-equal to step 1.
4. A real change: gen 2, no `published` field.
5. `find` sees the new word.
6. Empty: gen 2, `published:false`.
7. `expect_generation` 3: `stale`.
8. A refused batch (an undeclared root).
9. `find`: still gen 2.

0.13.15 on the same file publishes gen 2 at step 2, and step 7's `expect` then differs. That is the chaining change, by design.

**An outside writer:** I ran `{ cat a; searchd apply …; cat b; } | serve`. The server's next request answered at the outside generation. Its following empty apply reported that generation as kept, and a `find` found the outside word. `Current.refresh` still runs before every request; the change (`rpc.zig` line 703, `mcp.zig` line 468) skips only the reload that follows its own kept apply.

**`searchd mcp`** (`SCRATCH-R/runs/mcp1`): the same sequence gives the same generations and `published` values, `stale` for a wrong `expect_generation`, and `resources/list` unchanged.

`ops.keptGeneration` tests whether the ok text ends with `,"published":false}`. It cannot be spoofed by a path or a word: the field before the closing brace is `postings` (a number), the fixed `recovered` string, or `published`.

## The read-only folder (item 5, V1)

See R2's table: V1 holds, and the sentence needs the lock's mode.

## The definition and the record (item 6)

`check_requirements.py` prints `Requirements register OK`.

- CAP-28's rows FR-51..57, NFR-25/26 and CFT-42..47 are in the register and the capability file.
- The approval block names the maintainer's decision and the orchestrator's rulings 11 to 26, and nobody approves in the maintainer's place.
- CFT-45 says a kept update prunes nothing and that D10 stays open; that matches what I measured.
- FR-56 ("every update that changes something publishes the bytes 0.13.15 publishes") holds in all 21 published steps of mine, byte for byte.
- R1 (FR-54), R2 (FR-52), R4 and R5 (FR-53) are the record's only gaps.

## Documents and changelog (item 7, ruling 24)

The 0.13.16 changelog entry, `zig/README.md` line 70 (ruling 29), the root `README.md`'s three sizes (`stat -f %z`: 2,126,104 / 2,111,336 / 2,072,008 B, equal to the files), `docs/zig-engine-api.md` line 127, `docs/incremental-indexing.md` line 487 and `docs/measured-baseline.md` line 169 say what is true. The rest is R1 to R3, with the text under "Corrections".

## The figures (item 8, measured)

**Base.** 48,000 files of Zipf-weighted invented words (`SCRATCH-R/drv/genz.py z 25000 31`, the S6-T54 validator's generator: 2 to 5 syllables, 1,000 to 3,000 bytes a file, 95,852,593 bytes in all). The index holds 31,350 terms and 6,232,544 postings. There are two forms of it, each a real folder checked by `ls -ld`:

- `b48a`: 0.13.15, six host batches of 9,000 `file` changes, one local root (no source section), generation 6, 133 MB of section files;
- `b48w`: 0.13.15, one walk, generation 1.

**Method** (`SCRATCH-R/drv/meas.py`, `m.py`):

- one process per run, on a new `cp -c -R` clone per run;
- the two builds in turn, their order reversed every other round;
- round 0 discarded, rounds 1 to 8 kept;
- the 1-minute load average read at each start: 2.09 to 2.38;
- "warm" means the process read every file of the clone (and, for the walk, of the folder) before the call;
- the peak is the process's lifetime peak physical footprint (`proc_pid_rusage`);
- "written" is the bytes of the files the call created or replaced, from a listing before and after.

The rows are in `SCRATCH-R/res/meas-a.jsonl`. Each cell gives the median (min to max) of 8:

| cell | 0.13.15 | head | head / 0.13.15 |
| --- | --- | --- | --- |
| empty host batch (`ss_apply_changes`, `{"changes":[]}`) onto `b48a`, warm: ms | 239.1 (223.4 to 244.1) | 31.0 (30.0 to 32.4) | 13.0 % |
| the same: peak, MiB | 74.2 | 54.6 | |
| the same: bytes written | 139,416,446 (4 created, 2 replaced) | 0 | |
| walk with nothing changed (`ss_index_folder`, `update: true`) on `b48w`, warm: ms | 1,002.4 (982.5 to 1,135.9) | 785.5 (780.9 to 827.6) | 78.4 % |
| the same: peak, MiB | 110.1 | 73.7 | |
| the same: bytes written | 139,032,594 (5 created, 2 replaced) | 0 | |
| empty host batch, no warm read by the process: ms | 277.1 (259.3 to 284.0) | 64.4 (63.6 to 67.6) | 23.2 % |
| the same: peak, MiB | 73.5 | 53.9 | |

NFR-25 holds in all four cells:

- the time and the peak are below 0.13.15's;
- the empty batch at 48,000 files takes 13 %, against the record's bar of at most a quarter.

The builder's "0.03 s against 0.27 s" is the same size as my 31.0 against 239.1 ms.

**The first query after a reopen (`reopen` cell, `b48a`, warm, 8 rounds).**

- **Before the update:** the process opens a handle and queries it twice, with three invented words of the generator's syllables (10 results).
- **The update:** an empty batch, which the head keeps and 0.13.15 publishes.
- **After it:** one query on the old handle, `ss_close`, `ss_open`, and two queries.

| step | 0.13.15 (forced write) | head (kept) |
| --- | --- | --- |
| a query on the handle held across the update, ms | 0.37 | 0.36 |
| `ss_open` after it, ms | 29.45 (29.05 to 32.92) | 25.15 (22.59 to 27.15) |
| the first query on the new handle, ms | 5.71 (5.68 to 6.18) | 5.79 (5.72 to 6.24) |
| its second query, ms | 0.16 | 0.16 |

After a kept update, the reopened handle's answer is byte-equal to the held handle's (head, 8 of 8 rounds). A library host that reopens anyway pays the open plus the first query's key pass, 30.9 ms here. A host that keeps its handle pays nothing. Hence R3's header correction.

**A cold kept update:** I cannot arrange one. Without `purge` or `sudo`, a `cp -c` clone shares its blocks with the base, whose pages are in the file cache, so a new clone per round is not cold. The "no warm read" row is the closest I can give: the process did not read the files first, but the system cache held them.

## Part 0 (item 9)

The four tests in `fold_test.zig` pass on the head (whole suite below). I rebuilt k3 (the buffer declared inside `if (!isAscii(piece))`) in its own tree:

- In Debug with `-fsanitize-thread`, the build fails (`sub-compilation of libtsan failed`).
- `-fstack-check` is not supported on this target.
- With ReleaseSafe and `-fstack-protector`, `fold_test.zig` passes 23 of 24. The one failure is `FileNotFound` for the Python mirror's golden file, because my copy held only `zig/`. All four S6-T56 tests pass.

So I agree with the builder and ruling 25: no test can see k3 without a hook in `fold.zig`, because the slot keeps its bytes after the scope ends and nothing poisons it.

- **Follow-up (optional):** a one-line comment at `fold.zig` line 409 saying the buffer must live in `finishPiece`'s outer scope, at its next change.

## Package and suites (item 10, by running at the head)

| check | result |
| --- | --- |
| `pubspec.yaml` | `version: 0.13.16`; outside `docs/`, `tests/` and the changelog, only `README.md` and `PROJECT-STATE.md` name 0.13.15, as history |
| `tool/source_digest.py` against `native/SOURCE-SHA256` | equal, `d4f70c03…e42` |
| `nm -gU` of the macOS native, head against 0.13.15 | the same 21 exported names |
| `zig build test` (Debug, through the gate) | `Build Summary: 17/17 steps succeeded; 822/831 tests passed (9 skipped)` |
| `zig build test-abi` | `abi_test: 26/26 checks passed`, `Build Summary: 8/8 steps succeeded` |
| Python suite (`SEARCHD_BINARY` = head `searchd`, through the gate) | `Ran 1000 tests in 298.355s`, `OK (skipped=1)` |
| `flutter pub get`, `dart analyze` | `No issues found!` |
| `dart test` (through the gate) | `+124: All tests passed!` |
| `python3 -m unittest tests.test_native_freshness` | `Ran 3 tests`, `OK` |
| `check_requirements.py`, `check_layers.py`, `check_no_home_paths.py` | OK; `check_layers: OK (… 89 files hold 831 tests …)`; prints nothing |
| `git diff --check 7ff55b0e 538548ea` | prints nothing |

## Hygiene (item 11, by running)

| check | result |
| --- | --- |
| commit trailers, `7ff55b0e..538548ea` (11 commits) | exactly one `Co-Authored-By` each, last line, no other trailer |
| home paths and personal names in the added lines | none found |

## Corrections (exact text)

**(1) R1, changelog 0.13.16 entry.** Old:

> its `added`, `changed`, `removed`, `moved` and `roots_removed` are 0

New:

> its `added`, `changed`, `removed` and `moved` are 0, and so is `roots_removed`, unless the batch removed a root that a later change in the same batch brought back as it was (the count then says the removal)

**(2) R1, FR-54 in `cap-28-…md`.** Old:

> `added`, `changed`, `removed`, `moved` and `roots_removed` are 0

New:

> `added`, `changed`, `removed` and `moved` are 0, and so is `roots_removed`, unless the batch removed a root that a later change in the same batch brought back as it was (the count then says the removal; the review's case C01)

**(3) R2, the changelog's 0.13.16 entry and FR-52, the same words in both.** Old:

> (the lock file `WRITER.LOCK` is only opened, so it must already exist)

New:

> (the lock file `WRITER.LOCK` is opened for writing, as before, so it must already exist and be writable: a missing or read-only lock fails with `AccessDenied`, as in 0.13.15)

**(4a) R3, `docs/mcp-server.md` line 85.** Old:

> because every update rebuilds and publishes a complete new generation

New:

> because every update that changes something rebuilds and publishes a complete new generation (one that changes nothing writes nothing, since 2.12.0)

**(4b) R3, `bindings/dart/search_simpli/lib/src/search_simpli_base.dart` line 608** (the doc comment of `indexFolder`). Old:

> publishes (or re-publishes/updates) a lexical-only snapshot into

New:

> publishes (or updates; an update that changes nothing publishes nothing and its [IndexFolderReport.published] is false) a lexical-only snapshot into

**(5) R3, follow-up, `search_simpli.h` lines 913–916.** Old:

> Publish one new generation in `dir_path` (created if missing) from host-fed changes, exactly as `searchd apply` does (docs/folder-knowledge-implementation.md section 6). Close and reopen any handle on `dir_path` afterwards to see it.

New:

> Publish one new generation in `dir_path` (created if missing) from host-fed changes, exactly as `searchd apply` does (docs/folder-knowledge-implementation.md section 6); since 2.12.0, changes that change nothing publish nothing and the report ends with "published": false. After a call that published, close and reopen any handle on `dir_path` to see it; after one that kept its generation, a handle open on it already answers it.

**(6) R3, follow-up, `abi.zig` lines 518–519 and `cli.zig` line 193.** In `abi.zig`, old:

> publish one new generation / in `dir_path` from host-fed changes.

New:

> publish one new generation / in `dir_path` from host-fed changes, or none when they change nothing (2.12.0).

In `cli.zig`'s usage (wrapped over lines 193–194; rewrap to the column), old:

> publish one new generation from host-fed changes

New:

> publish one new generation from host-fed changes (none when they change nothing)

**(7) R1, follow-up, `search_simpli.h` lines 691–693** (`ss_index_folder`). If the count is not zeroed, make the same change as (1) to "`added`, `changed`, `removed`, `moved` and `roots_removed` are 0". A walk removes no root by itself, so this is for consistency.

The task file's Reports and Validation 1 are records. They stay as written, and this review corrects them where it differs.

## What I did not check

- A phone, Android, Linux or Windows; a real library; a cold cache (no `purge`).
- The HTTP server (`serve --http`).
- Concurrent writers racing a kept update. I read that the lease and the sweep are unchanged; the validator ran the lock tests.
- The six older fixture indexes through my harness. C18 and C18b are 0.13.15's; the validator updated all six.
- GitHub's four jobs on the head.
- Which of the three root counts differs in R4.
- Cells of ruling 21 other than the two named: one changed file and 2,000 added files are the builder's and validator's rows only.

## For the maintainer

- An update that changes nothing now writes nothing. In my tests it never kept a real change, and every update that did change something wrote exactly what 0.13.15 writes.
- At 48,000 files, an empty update takes 0.03 s instead of 0.24 s, and a walk with nothing changed takes 0.79 s instead of 1.0 s. Neither writes the 139 MB it used to.
- A host should send the generation the report names as `expect_generation`, not the last one plus one.
- Before merging, fix four sentences in the changelog, the requirement record, the MCP document and one Dart comment. None of them moves the library's stamp.

## How each figure was made

Everything is in SCRATCH-R:

- **Builds:** `build/head` and `build/old` (logs `res/build-*.txt`); plants in `plants/all10`, `plants/dbg` and `plants/k3`, with diffs in `res/plant-*.diff`.
- **Cases:** `drv/cases.py`, `drv/h.py`, `drv/c.py`. Rows in `res/cases1.jsonl` and `res/cases2.jsonl`; for the plant, in `res/cases-all10.jsonl`.
- **Figures:** `drv/genz.py` (base), `drv/meas.py` and `drv/m.py` (runs), rows in `res/meas-a.jsonl`.
- **Servers, read-only folder, CLI:** `runs/srv1`, `runs/mcp1`, `runs/ro1`, `runs/cli1`, `runs/keep1`.
- **Suites:** `res/zigtest-head.txt`, `res/testabi-head.txt`, `res/pytest-head.txt`, `res/dart-*.txt`. Exports: `res/nm-*.txt`.
