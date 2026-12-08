**PASS WITH FINDINGS**: review of S6-T36, the peak of a fresh build (Opus 5.5, 8 Dec 2026)

**What was reviewed.** Branch `task/S6-T36` at `6827a5c8` (unchanged while I worked) against its merge base and the `main` it was built from, `19fc0859`. Read whole: [the task file](../tasks/S6-T36.md) (rulings 1 to 22, the stop-point report with tables A to F and D1 to D3, "After the rulings 10 to 22" with ruling 11's table); `git diff 19fc0859..6827a5c8 -- zig` (two files, `zig/src/core/apply.zig` and `zig/src/core/lexical_segment.zig`; `zig/src/interfaces/abi.zig` is not changed, and the new Zig test is in `apply.zig`); each changed function whole with its callers: `decodeStrictBase64` and its one caller in the request parser, `buildGeneration` (the chunk loop to the return of `Built`), `buildPositionalMerged`, `buildPositionalFresh`, `encodeV3AllocMarked` and its callers (`buildGeneration`, `filename_field.buildFromCatalogAs`, `importer`, tests); the Zig 0.16 standard library's `ArenaAllocator.reset`/`deinit`/`alloc`, `PageAllocator`, `Allocator.free` and `base64.Decoder`; `tests/test_library_memory.py`'s three new tests; the changelog's 0.13.4 entry and the changed sentences of `docs/incremental-indexing.md`, `docs/mcp-server.md`, `docs/zig-engine-api.md`; `docs/process/ROLES.md`.

**`main` moved while I worked.** `origin/main` was `19fc0859` at my fetch and is now `5f83cf80` (S6-T35 merged: an open index maps its two section files; it also takes version 0.13.4). This review is of the branch against `19fc0859`; what the newer `main` means for the merge is R1.

**What was run** (macOS arm64, 48 GiB, swap 23,188 of 24,576 MB used, load 3.0 to 6.1; Zig 0.16.0; `SEARCH_SIMPLI_LIBRARY_PATH` unset): probes through `ctypes` with `main`'s committed macOS library (sha256 `adaf9021…`, the same the stop point names) and the head's (`1ac2ef04…`); the Zig suite through `python3 -I scripts/check_test_counts.py --run` (Debug) in a detached scratch copy of the head, clean and with three plants; one ReleaseFast library of one plant; the three new memory tests once on the head; the hygiene checks. Largest process: the Zig suite, 1.15 GB maximum resident (`/usr/bin/time -l`). `pgrep -l searchd` printed nothing at the end; the scratch copy was removed with `git worktree remove --force`.

## 1. Every release in ruling 11's table

I read each block's every reader in the head and the standard library's release path. **No use after a release, no double free and no leak on any path I could find**, including the error paths (each block has a `defer` that runs on every exit; each explicit early release resets the variable to empty, so the `defer` that follows frees nothing twice).

- **The interner's superseded tables** (`buildGeneration`, `apply.zig` 3522 to 3523, 3637). The table is a `StringHashMapUnmanaged(void)` grown by `getOrPut(std.heap.page_allocator, …)`: a growth allocates the new table, rehashes and frees the old through the same allocator, so the old one is unmapped at once. Who holds into it across a doubling: no one. The keys are slices into `build_arena` (the `dupe` at 3638), not into the table, and what the token lists keep is `gop.key_ptr.*` (the key's value, a slice), copied out before the next `getOrPut`. The table is read in one place, that loop. Dead when released: yes.
- **The interner's last table** (3729 to 3730, and the `defer` at 3523). `interned.deinit(page_allocator)` after the file loop, then `interned = .empty`; on every error return inside the loop (`TooManyLabels`, `InvalidSourceSection`, `OutOfMemory`) the `defer` frees it; after the explicit release the `defer` frees an empty map. No later line names `interned`. A failed growth leaves the old table in place and the `defer` frees it. Measured: eight refusals inside `buildGeneration` (a file whose labels and its root's pass 64, after 3,000 files are chunked and interned) leave the process at 22.0 to 22.1 MiB on the head and on `main` (footprint before, after the first, after the eighth: head 22.0, 22.1, 22.1 and 21.9, 22.0, 22.0; `main` 22.1, 22.1, 22.1 twice), and the same error message on both.
- **The tokens and the one copy of each term** (`build_arena`, 3524 to 3526, reset at 3759). Everything that points into it: the `.fresh` slices in `sources.items` and, through them, `names` and `terms[].term` of the fresh build, and the fresh terms of `mergeCarried`'s result; `mergeStreamed` reads them and returns bytes from `allocator`. After the reset: `sources.items` is named nowhere (its one reader is line 3732), `merged_lexical` is read only as three integers taken before it (3734 to 3736), and `lexical_encoded` is a copy in `allocator` (both arms: `encodeV3AllocMarked` copies into `output`; `mergeStreamed` allocates its `output` from `allocator`, 2971). What `Built` returns (3878 to 3893) is encoded bytes, `state_roots` and `state_files` from `allocator`: no term, token or index. Not in the arena: the documents (`span.text` and ids from `allocator`), the file-name sections (`buildFilenames` re-reads `documents.items`), the profile (its own scratch and `allocator`), the source and state sections, and the tokens of a re-tokenized carried document (`tokenizePositioned(allocator, …)`, 3664), which live in the call's arena as before. Dead when released: yes. `reset(.free_all)` is `deinit` plus `.init` in Zig 0.16 (`ArenaAllocator.zig` 136 to 141): every node is `rawFree`d to the page allocator, that is unmapped, so the memory goes back to the system.
- **`id_by_name`** (`buildPositionalFresh`, 2156 to 2157, released at 2191 to 2192). Read only in the token loop (2177). After it `names` (whose items are the arena's term slices) and `ids` carry everything. `deinit` sets the map undefined and the next line re-initialises it, so the `defer` deinitialises an empty map. Dead when released: yes. The two dictionaries are still both built, one after the other (ruling 11 says so).
- **The 4-byte ids and 8-byte pairs.** Nothing is packed: `Pair` is two `u32` fields (document, ordinal), the same widths the 12-byte `Occurrence` had; the term id is a separate `u32` array. Bounds: the document index is below `sources.len`, checked against `maxInt(u32)` in `buildPositionalMerged` (2091); the ordinal is below `tokens.len`, checked at 2172; the term id below `names.items.len`, checked at 2179; `bucket_start` and `fill` went from `usize` to `u32` and hold counts up to `token_total`, checked against `maxInt(u32)` at 2165 before anything is counted. So no field can overflow; the casts are `@intCast` after a check (checked again in Debug). At the engine's limits (10,000 changes, 10 MiB a file) a library call carries at most about 100 GiB, which no host can build; the check at 2165 is a new refusal (more than 4,294,967,295 tokens) under the name `TermCountOverflow`, which reaches the C ABI as the generic internal error, and which the doc comment states. **Order:** the old counting sort read the occurrences in the order they were appended (document ascending, ordinal ascending) and placed each at `fill[rank]`; the new one reads `ids` in the same order (appended in the same loop) and places `(document, ordinal)` the same way, so each bucket's order is identical, and equal keys keep their order (stable). The posting count is now counted bucket by bucket instead of over the flat array; with no empty bucket (every term has an occurrence) the two counts are equal. `ids` are read in the bucket count (2212) and the placement loop (2221) only, then freed (2228 to 2229).
- **`encodeV3AllocMarked`'s three lists** (`lexical_segment.zig` 1513 to 1546). `lengths`, `coded`, `dictionary` from `page_allocator`, each with a `defer … deinit(tmp)` immediately after its declaration, so freed on every return, the validation refusals at 1500 to 1508 included (they come before any allocation) and an `OutOfMemory` from any `append`. `output` is the only block from the caller's allocator and is filled by `@memcpy` before the return. Correct.
- **`decodeStrictBase64`** (`apply.zig` 322 to 348). Equally strict, by reading and by test. By reading: the text is refused unless its length is a multiple of 4 (324) and `Decoder.decode` accepts it; when it does, the decoded size is `3 * len / 4` less the trailing `=`, so the full re-encoding is exactly `text.len` bytes long; each block of 768 input bytes is a multiple of 3, so its encoding has no padding and is the same bytes as the corresponding 1,024-byte stretch of the full encoding; only the last block is padded, as the whole is. The blocks cover the text completely, so "every block equals its stretch" is "the encoding equals the text". The slice `text[at / 3 * 4 ..][0..encoded.len]` is always in bounds for that reason. By test: fifteen inputs, each as `content_base64` of one `add` on a fresh index, through `main`'s library and the head's: the empty string, `QQ==`, `QR==` (non-canonical trailing bits), `QQ=` (length not a multiple of 4), `Q!==` (outside the alphabet), `QQ==QQ==` (padding inside), `QQ` (no padding), URL-safe characters, a space inside, `Q===`, `====`, 768 bytes (one whole block), 772 bytes (ends inside the second block), the same with non-canonical trailing bits, and 1,537 bytes with a `*` at character 1,100 (second block). **Same accept or refuse and the same message on both** (accepted: empty, `QQ==`, 768 and 772 bytes; every other refused with `SS_ERR_INVALID_ARGUMENT: changes[0].content_base64 is not strict base64`), and the accepted ones wrote byte-identical generations.

## 2. The paths the comparison may not have reached

Not in the builder's list and through the changed functions: an empty batch; a batch of only deletes; files with no tokens; one enormous token; a file at the size limit; Tamil text with composed and decomposed forms; duplicate paths in one call; a build refused in the middle; file-name sections through the library; `HYBLEX01`. The three I judged riskiest, and two more because they were cheap, were run as one probe script through `main`'s library and the head's, every file of the index folder by sha256 after every call, the whole result (reports without the time, errors, hashes) compared as one JSON file:

- **A build refused in the middle** (50 files chunked, then a file whose labels and its root's pass 64; then the same root's 50 files built; then the refusal again over the built index; then an update): the same error on both, and identical files after every call. Repeated eight times in one process at 3,000 files: no growth on either (section 1).
- **Rare text**: an empty batch on an empty and on a built index; a batch of only deletes, down to an empty index and back; an empty file, punctuation only, whitespace only, a one-byte file; one 9 MiB token and the same with a tail changed; a file of 10,484,736 bytes of 4,096-byte tokens; Tamil words NFC and NFD, the vowel signs of கொ and கோ written as two signs, Latin NFD, a byte-order mark, in Markdown with headings and in `.txt`; duplicate paths in one call (two adds, two changes, an add and a remove); a 300-section Markdown file, a move, a change to the same bytes. **23 scenarios, every file of every generation identical.**
- **File-name sections through the library** (the Report says this is not reachable through the C ABI; it is: `filename_index` is an option of `ss_apply_changes` and `ss_index_folder`, the header's "Contract 2.2.0" note says so): the same 23 scenarios with `{"filename_index":true}`, which writes `filenames-N.hybseg` and `filename-lexical-N.hyblex`: **identical**. See R4.
- **`HYBLEX01` previous generation** (a mixed fresh build: the batch's tokens from `build_arena` and every carried document re-tokenized into the call's arena): not compared with `main` by sha256 (no fixture); the Zig test "S4-T11 ruling 2: a HYBLEX01 previous generation takes the fresh path and upgrades" (`zig/src/tests/apply_test.zig` 1177) goes through exactly this path and checks parity with a fresh index, and passes in Debug on the head.
- **An allocation failure inside the build:** no test. The suite has no failing-allocator test over `applyChanges` or `buildGeneration` (`FailingAllocator` is used in `profile_section.zig`, `query_one_shot_test.zig` and `state_v3_test.zig` only), and one would not reach the new blocks anyway, which come from `std.heap.page_allocator` directly and not from the allocator a test passes. See R2.

## 3. The page allocator as the home of large tables

- **Peak.** A page-allocator block is rounded up to whole pages (16 KiB on macOS and iOS, 4 or 16 KiB on Android and Linux): at most one page more per block, and the change adds a handful of blocks per build (the interner's table, the arena's nodes, `ids`, the encoder's three lists). A table just past a power of two costs the same as before: the hash map doubles at the same load in both designs, and during the doubling old and new are both alive in both; the difference is after it, when the old table is unmapped instead of kept. So the peak at a doubling is not above `main`'s at the same point; I did not measure a corpus placed just past a doubling (not checked).
- **Time.** About 23 doublings for 2^23 slots, three small lists per encode, a geometric number of arena nodes (each new node is 1.5 times the previous size plus the request, `ArenaAllocator.zig` 514 to 517): a few tens of `mmap`/`munmap` per build. The pages touched are the same pages the arena (itself over the page allocator in both hosts since S6-T33 and S6-T34) touched. That fits the builder's 0.98 to 1.02. I did not time it (the validator reruns the measurements).
- **Other targets.** No new mechanism: `std.heap.page_allocator` already backed the call's arena in the library and `buildPositionalFresh`'s scratch (S6-T34) on every target. Linux and Android: `mmap`/`munmap`, `mremap` for a growing list (`PageAllocator.realloc`); macOS and iOS: a list that grows past its pages is allocated anew and copied. Mappings alive at once: a few dozen at most, far below Linux and Android's default limit of 65,530. iOS ends a process at its memory limit whatever the allocator; what the change does there is give memory back earlier, which is the point.
- **Refusal.** `PageAllocator.map` returns null when the system refuses; `Allocator` turns that into `error.OutOfMemory`, the same error the arena gave, which every caller already propagates (`try`). No crash path is added.

## 4. The new tests

**The Zig test** (`apply.zig` 3021): 40 rounds of 0 to 60 documents of 0 to 40 words from twelve words (Tamil among them), a number attached now and then, built by `buildPositionalFresh` and by `lexical_build.buildPositional`, encoded and compared byte for byte. It holds the compact layout's equality with the reference on short documents. It cannot see: anything of `buildGeneration` (the interner, `build_arena` and its reset: it calls `buildPositionalFresh` directly); documents longer than 40 words or more than 60 documents; leaks (its arena is over `std.testing.allocator`, but the blocks it should free come from the page allocator); the `u32` limits.

**The Python tests** (`LibraryMemoryTest`, three): bounds halfway between the head's worst and `main`'s best (318, 168, 158 MiB). Run once here on the head under a load of 6.1: 236.4, 134.8 and 126.3 MiB, all three pass, with margins of 82, 33 and 32 MiB. A 5 ms sample can only read below the true peak, so load makes a false pass more likely than a false failure; with `main` at 383.8 and more against 318 a false pass on `main` would need a 66 MiB miss. I expect them not to flap; they hold the peak of the chosen shapes, not the slope (ruling 15).

**Plants** (each in the scratch copy, Debug, `python3 -I scripts/check_test_counts.py --run`):

| plant | what | Zig suite | the new S6-T36 test |
| --- | --- | --- | --- |
| NONE | the head as it is | 704 of 713 pass, 9 skip: OK | passes |
| 1, use after release | `build_arena.reset(.free_all)` moved before the lexical encode | **249 crash** (segmentation faults: core 39, operations 5, interfaces 42, tests 163) | passes (it does not go through `buildGeneration`) |
| 2, silent order change | in the placement loop, a document of more than 64 tokens laid out last ordinal first | **50 crash** (`integer overflow` in the position deltas: core 5, operations 5, tests 40) | **passes** (no document over 40 words) |
| 3, leak on an error path | `defer interned.deinit(page_allocator)` removed (the table freed on success only) | **nothing fails**: 704 pass, OK | passes |

Plant 3 is real: built as a ReleaseFast library and run through my refusal probe, the process went from 22.1 MiB to 39.2 after the first refusal and 158.3 after the eighth (17 MiB per refused build at 3,000 files; twice), where the head stays at 22.1. No Python test reaches it either: `test_eight_failed_writes_of_1_mib_do_not_grow_the_process` is refused at parsing (an undeclared root), before `buildGeneration`. Findings R2 (plant 3) and R3 (plant 2: caught only by Debug's overflow checks elsewhere; in ReleaseFast the same plant would wrap and write different bytes).

## 5. Debug as the safety net (ruling 12)

True, and stronger than the builder says for the page-allocator blocks. `Allocator.free` writes `undefined` (0xAA in Debug) over a block before freeing it in Debug whatever the allocator (`mem/Allocator.zig` 443 to 449), and the page allocator then unmaps it, in every build mode: a read of a released interner table, id array or list faults. `reset(.free_all)` calls `rawFree` directly (no 0xAA) but its child is the page allocator, so the nodes are unmapped as well: plant 1 is 249 segmentation faults, not a silent wrong answer. One limit: an address freed by `munmap` can be handed out again by a later `mmap`; Zig's page allocator hints each new mapping away from the last one (`PageAllocator.zig` 37 to 42, 113 to 155) so reuse is unlikely but not excluded. In ReleaseFast the same bug would mostly crash rather than write wrong bytes, which on the phone is the better failure. Leaks are the gap: Debug sees nothing a page-allocator block keeps (R2).

## 6. The read path (ruling 16)

In `lexical_segment.zig` every hunk is inside `encodeV3AllocMarked`: no type, constant, helper or struct layout changes (`ByteList` is the same alias, `postings.appendVarint` is unchanged and only called with another allocator). `encodeV3AllocMarked` is reached from the writers only (`buildGeneration`, `filename_field.buildFromCatalogAs` through `encodeV3Alloc`, `importer`, tests); no query, open or `Stream` path calls it. In `apply.zig` the three changed functions are on the write path. **No function a query can reach is changed. On substance the timing rule is not owed;** ruling 16's text ("if a file on the read path changes") makes it owed by the letter, because the file holds the reader. That is the orchestrator's call; I would record it as not owed, with this paragraph.

## 7. The claims

- **The changelog's 0.13.4 entry**: each figure has its corpus, host and measure (over the start of a call in a Python host; the generator named), and the ranges agree with the Report (10,000 files 241 to 253 against 384 to 392; 24,000 files 593 against 1,123 with the cap raised; 2,000 larger files 897 against 1,454; one file 129 to 143 and 119 to 131). What is not changed is stated: the peak still follows the folder, the 10,000-change cap, the open handle, a whole generation per update, the read path.
- **Ruling 15's two aims** (48,000 small or 2,000 larger files under 400 MiB; the peak growing by less than the text) are in the Report in a line of their own ("Ruling 15: carried") and the changelog says neither is met. Nothing claims them.
- **The twelfth slice, 264.7 against 239.8.** The Report says where it gives the figure that it is measured another way from S6-T34's 326.5 (a host holding 438 MiB before the call, over the call's start). The changelog gives "240 MiB over the start of its call (265 on 0.13.3)" without that sentence, a few lines above 0.13.3's own "903 to about 326 MiB" for the same slice (R6).
- **Ruling 11's three things not done** (the text beside the passages; the two dictionaries both built; the lexical build's other scratch freed at return) are in the Report's table and in "What was not done". The changelog's "what a phase no longer needs is freed when the phase ends" says more than the change does (R6). No document says the three are done.
- **Other sentences**: the 10,000-file head figure is "243 to 253" in `docs/incremental-indexing.md` and `docs/zig-engine-api.md`, "241 to 253" in the changelog and 240.8 to 253.3 in the test's comment; the new paragraph of `docs/zig-engine-api.md` sits under the heading "C ABI conformance harness" and quotes the refusal as "changes over the 10000-change batch cap" where the message is "N changes is over the 10000-change batch cap"; `docs/mcp-server.md` sets S6-T34's 270 MiB (other text, whole process) beside this task's 81.5 MiB (this generator, over the call's start) and does say "130 MiB without it, the same text"; the changelog's "fresh builds from 1 MiB to 80 MB" compared went to 96 MB (Zipf, 48,000 files) and the 1 MiB ones only in the Debug run. All in R6.
- **The Report itself**: in ruling 13 and ruling 20 the diffstat has been pasted into `INDEX-STATE.json` and `PROJECT-STATE.md` (task file lines 613 to 615 and 703 to 705) (R5); "Not reached: the library with file-name sections on (the C ABI has no such option)" is not right (R4).

## 8. Hygiene and checks

`python3 -I scripts/check_no_home_paths.py`: nothing (and again after adding this review). `check_layers.py`: OK (83 files, 713 tests). `check_requirements.py`: OK. `source_digest.py`: `180719cb…aa6c`, equal to `native/SOURCE-SHA256`. Nothing under `contracts/`, `tests/fixtures/`, `zig/include/`, `zig/tests/` or `zig/src/interfaces/` changed against `19fc0859`; the header is unchanged. No instrumentation in the engine: no `SNAP`, `memtag`, `SS_EXP`, `getenv`, counter or `std.debug.print` added, no `stages.mark` or `stages.sub` added. `git grep -nP ' +$' -- '*.md' '*.py' '*.zig'`: nothing. The Zig suite (Debug) on the head: 713 listed, 713 ran, 704 pass, 9 skip.

## 9. What comes next

**The bounded design** (runs flushed to scratch files and merged; the Report's 100 to 150 MiB flat, 10 to 25 % more time, 16 to 43 % more bytes written, all estimates) is sound from the code in its main point: the rank is a total order on term bytes, so runs sorted by bytes and merged by bytes give the same dictionary; because runs are cut between documents in document order, a term's postings from several runs concatenate in order and a (term, document) pair's positions are in one run; the offsets table is document-major and can be written as documents come. What its task file should require:

1. A run boundary only between documents, and the budget's floor stated as the largest document's structures (one 10 MiB line is one passage, about a million tokens).
2. How the header and the XXH3 are written: `checksum.compute` hashes the header before the payload (`checksum.zig` 46 to 58) and the header holds every region's length, so either a sizing pass over the runs before the write, or the payload written and then read back to hash; and the dictionary region comes before the postings region whose per-term lengths it holds. `mergeStreamed` still allocates its whole output (`apply.zig` 2971), so (b) is new work.
3. Byte identity by sha256 against `main` and against this head on every path of ruling 13, with a budget small enough in the tests (one document per run, say) that the existing suites go through the merge.
4. Whether an update's batch is bounded too: `mergeCarried` and `mergeStreamed` hold every fresh token of the batch, so a bounded fresh build alone leaves a large update unbounded.
5. Scratch files: where (inside the index folder, under the writer's lease), removed on every error path and found and removed after a crash (an app ended at its limit mid-build), a test for each; bytes written measured, not estimated.
6. A leak and allocation-failure test over the build (R2) before more blocks move to the page allocator or to files.
7. The head's peak located again by phase before the design is chosen: the Report gives the phases of `main` only, so it is not shown where the head peaks now.

**Cheaper steps between this change and that one, worth doing first** (estimates from the Report's table C, `main`'s code at 24,000 small files, not measured on the head):

- The fresh path's encode fused with its layout: write the dictionary, postings and positions from `order`, `names`, `sorted` and `bucket_start` directly, instead of materialising `terms` (40 bytes a term, about 138 MiB at 3.6 million terms), `all_postings` (about 28 MiB) and the copies of positions and offsets (about 13 MiB), which are alive at the peak. No format change, byte identity testable against `encodeV3Alloc` exactly as the new test does. Likely the largest single gain left in memory.
- `rank` and `fill` released after the placement loop (about 28 MiB at 3.6 million terms; the Report's "other scratch").
- One dictionary: the interner's map holds the `u32` id as its value and the token lists become id arrays, so `id_by_name` (and its phase) and the 24-byte `PositionedToken` (83 MiB) shrink to 4 bytes a token plus the offsets table built while tokenizing.
- The text beside the passages for a `local` root (46 MiB at 24,000 for `searchd index`).

None of these makes the peak independent of the folder; together they would lower the slope that sets the consumer's slice cap, at no scratch-file cost. I would do the first two before the bounded design.

## Findings

**R1 (Medium, before the merge).** `main` moved to `5f83cf80` (S6-T35 merged) during the review. `git merge-tree --write-tree origin/main 6827a5c8` reports eight conflicts: the changelog, the four committed natives, `native/SOURCE-SHA256`, `docs/mcp-server.md` and `tests/test_library_memory.py`; the two Zig files merge cleanly. S6-T35 takes 0.13.4, and its entry gives what a process with one handle open holds now (211.5 MiB at 24,000 small files of this generator, 299.3 on 0.13.3), so this entry's "An open handle still holds the decoded index (about 348 MiB at 24,000 small files)" will be wrong on `main`. The combination (mapped previous sections from S6-T35, earlier releases from S6-T36) has not been built or tested. To close: renumber, rewrite that bullet, rebuild and restamp the natives on the merged tree, and run the Zig suite, `test-abi`, the library memory tests and at least the update comparisons of ruling 13 (slices and the 6,000-file updates) on the merged tree before the merge.

**R2 (Medium, may follow).** No test can catch a leak or an allocation failure in the blocks this change moved to the page allocator. Evidence: plant 3 (`buildGeneration`, `apply.zig` 3523, the `defer` removed) passes all 713 Zig tests and no Python test reaches a refusal inside `buildGeneration`; built, it leaks 17 MiB per refused build at 3,000 files (22.1 to 158.3 MiB over eight). The same holds for `ids`, `id_by_name`, the encoder's lists and `build_arena`. The code as it is does not leak (measured flat). To close: a library memory test like `test_eight_failed_writes…` whose batch is refused inside the build (a file whose labels and its root's pass 64, after a few thousand files), and, for the Zig side, the page-allocator blocks taken from an allocator the tests can set (to `std.testing.allocator` for leak checks and to a `FailingAllocator` sweep over a small `applyChanges`).

**R3 (Low, may follow).** The new Zig test is blind to long documents and many documents. Evidence: plant 2 (`buildPositionalFresh`, the placement loop at `apply.zig` 2218 to 2226) passes it; only Debug's overflow checks in 50 other tests catch the plant, and in ReleaseFast it would write different bytes silently. To close: rounds with documents of hundreds to thousands of tokens, terms repeated within a document, and more than 256 documents.

**R4 (Low, before the merge: a sentence).** The Report says the library with file-name sections on "is not reachable through the C ABI": `filename_index` is an option of `ss_apply_changes` and `ss_index_folder` (`zig/include/search_simpli.h`, the "Contract 2.2.0" note; `abi.zig` `IndexFolderOptions` and `ops.applyOptions`). I ran 23 scenarios with it through both libraries: identical. To close: correct the sentence in ruling 13 and in "What was not done".

**R5 (Low, before the merge).** Two places in the Report have the diffstat pasted into a file name: `INDEX-STATE.json` in ruling 13 and `PROJECT-STATE.md` in ruling 20 (`docs/tasks/S6-T36.md` 613 to 615, 703 to 705). To close: restore the two names.

**R6 (Low, may follow; at the renumbering if convenient).** Document wording: the 10,000-file head figure is 243 to 253 in two documents and 241 to 253 in the changelog (240.8 to 253.3 measured); the changelog's twelfth slice (240, "265 on 0.13.3") lacks the Report's note that it is measured another way from 0.13.3's 326; "what a phase no longer needs is freed when the phase ends" overstates (ruling 11's not-done items); `docs/zig-engine-api.md`'s new paragraph is under the "C ABI conformance harness" heading and misquotes the refusal; "fresh builds from 1 MiB to 80 MB" understates the range compared. To close: one consistent figure, the measuring note beside the slice figure, "much of what a phase no longer needs", the paragraph moved under its own heading with the message as written.

## Not checked

- The validator's ground: the peaks, the times and the byte comparisons of rulings 13 and 14 were not rerun by me, beyond the probes above and the three memory tests once.
- `searchd` (any probe through the command line; I used the libraries only), Linux, Android and iOS builds and behaviour (section 3 is from the code).
- A corpus placed just past a hash-table doubling; the time of the page allocator's `mmap`/`munmap`.
- `zig build test-abi`, the ReleaseFast run of the Zig suite, the whole Python suite, `dart analyze` and `dart test`, `check_native.sh`.
- The merged tree with S6-T35 (R1).
- An update over a real `HYBLEX01` generation against `main` by sha256 (only the Zig test's parity).
- The five-run timing rule (not run, as asked).

## Second look (8 Dec 2026, at `35c07e67`)

**NOT YET.** The rework is sound where I could test it: the seam is test-only, every block is freed with the allocator it was made with, the new tests catch the plants they were written for and one of my two, and the merge keeps S6-T35's tests, sentences and changelog entry (except one decorator line, S2). But GitHub's `native-linux` job (Linux x86_64, Debug) fails its Zig step on this head (S1, High) and `main` is green. That must be found and fixed first, whatever its cause. S2 and S3 are one line and a few figures each, and can go with that fix.

Reviewer: Opus 5.5, second look. Branch `verify/S6-T36-review` fast-forwarded from `e1c7bed1` to `35c07e67` (`origin/task/S6-T36`; `origin/main` `3932c652` is its ancestor). Zig 0.16.0, `SEARCH_SIMPLI_LIBRARY_PATH` unset. macOS arm64, 1-minute load 2.6 to 3.9, swap 26.1 to 26.2 GB used of 27.6. The plants ran in a detached scratch worktree of the head, each with its own empty `--cache-dir` and `--global-cache-dir`, through `python3 -I scripts/check_test_counts.py --run -- --cache-dir … --global-cache-dir …` (Debug). That is about 157 s a run, and the largest process was 1.19 GB maximum resident (the compiler). No corpus was built. The CI facts are from GitHub's public API: job and step names, conclusions and times. The step's log cannot be read without signing in.

### 1. The seam

- **Test builds only. By reading:** `buildBlocksAllocator()` (`apply.zig` 3540) and `encoderListsAllocator()` (`lexical_segment.zig` 1497) are `inline fn`s whose read of the `pub var` sits inside `if (@import("builtin").is_test)`. That condition is known at compile time, and Zig does not analyse the branch it rules out, so outside a test build the variable is never referenced and never emitted.
- **Test builds only. By build:**
  - I built `zig build lib -Doptimize=ReleaseFast` from this tree, and again from a scratch copy with both seams deleted and the two call sites naming `std.heap.page_allocator`.
  - The macOS dylib, the iOS dylib and the x86_64-linux `.so` are byte-identical (`cmp`) with and without the seams. **So the builder's claim is confirmed for those three; Android was not checked (no NDK here).**
  - The static archives differ. They carry debug information, and the line numbers moved; I did not examine this further.
  - The unstripped macOS static archive has no symbol named `test_build_blocks_allocator` or `test_encoder_lists_allocator`, against 107 symbols of `apply.`.
  - The macOS library I built is byte-identical to the committed `native/macos-arm64/libsearch_simpli.dylib`.
- **Reachable from outside?** The variables are `pub` in the core module's internal namespace (`core.apply`, `core.lexical_segment`, which `core.zig` 630 and 657 make public for the tests). They are not in the curated `api` (`core.zig` 370 to 385 names `applyChanges` and `Options` only), not `export`ed, not in the header, and named in no document but the task file. A Zig program that imported the core and set one in a non-test build would change nothing, because the read is not compiled.
- **Every block named goes through the seam, and is freed with the allocator it was made with.**
  - `blocks` is computed once (`apply.zig` 3611) and used for every `getOrPut` (3727), the `defer interned.deinit(blocks)` (3613) and the explicit release (3819).
  - `build_arena` is `ArenaAllocator.init(blocks)`, so its nodes, its `reset(.free_all)` (3849) and its `deinit` all go to that child.
  - The interned keys and the token lists are allocated in `build_arena` and never freed one by one.
  - `tmp` is computed once (`lexical_segment.zig` 1525) and used for every `ensureTotalCapacity`, append and `deinit` of `lengths`, `coded` and `dictionary`. Only `output` comes from `allocator`, and it is copied into before the return.
  - I found no free through another allocator. My plant 3 (below) shows that the tests turn such a mismatch into failures and a crash.
- **Not behind the seam** (not this task's ruling, but named in R2): `buildPositionalFresh`'s `ids`, `id_by_name`, `names`, `rank`, `bucket_start`, `fill`, `sorted` and `positions` still name `std.heap.page_allocator` (`scratch`) directly. Of these, `ids` and the early release of `id_by_name` are new in this task (S5).
- **Restore.** (a) and (c) call `BlockSeams.set` and then immediately `defer saved.restore()`. (b) does the same inside the loop body, so the restore runs at every iteration's end, at the `break` and on every error return. One test cannot leave its allocator to the next.

### 2. The new tests, and the plants

**What each asserts.**

- **(a)** (`apply_test.zig` 2959). Both seams are set to a tallying allocator over a `DebugAllocator`. A build of 12 files finishes, and then a build refused at a 13th file (40 + 40 labels) runs.
  - After each build, the live bytes through the seam must be 0, and the `DebugAllocator` must report no leak.
  - The refused half's two other assertions, `tally.allocations > finished_allocations / 2` and `tally.peak > 4096`, read counters that keep counting across both builds. The finished build already satisfies them, so they do not show that the refused build reached the interner (S4).
  - Plant 1 shows that it does reach it: the table leaks there when the `defer` is removed.
- **(b)** (2987). A `FailingAllocator` over a `DebugAllocator` is set as both seams. `fail_index` goes 0, 1, 2 … over a build of 3 files of 12 distinct words. Each run must end in `OutOfMemory` with allocated bytes equal to freed bytes.
  - **It knows when it has failed every allocation** because the loop ends only at the first run in which no failure was induced (`!has_induced_failure`). At that point `fail_index` has passed the number of allocations made through the seam, so each index below that number was failed once.
  - The count is found, not assumed: 9 here, with `failed_runs >= 6` asserted and a guard of 10,000.
  - Resizes and remaps are never failed (`resize_fail_index` is left at its default). A refused grow falls back to an allocation, so it adds no error path.
  - At this shape the 9 cover the table's growths (to 64 slots), the arena's node or nodes and the three encoder lists. Paths that only a large build takes, such as an arena node grown in place, are not reached.
- **(c)** (3022). The same tally, over 6 files of 5,000 distinct terms. The most bytes alive at once through the seams must be under 5,600,000. I measured 2,998,206 over 20 allocations, as the Report says.
  - **What it can see.** The figure counts requested bytes, not pages, and the corpus is fixed. A plant that keeps every outgrown table (the builder's 8,260,395) is caught with 2.6 MB to spare. A plant that keeps only one outgrown table (at most half the final table, about 0.55 MB at 65,536 slots) would pass. So the test holds "the tables are not all kept", not "each one is freed".
  - **What could make it flap.** Nothing random or timed goes into it. It does depend on which in-place resizes the backing allocator grants: under my Linux-like imitation it read 2,977,726 (−0.7 %). So the Report's "the figures do not depend on the machine" is not exact (S6), but the margin is about 100 times that movement.
- **Ruling 28** (`apply.zig` 3058). 30 documents of 65 to 200 tokens and one of 70,500, from a 300-word vocabulary, are built by `buildPositionalFresh`. Every term's (document, ordinal) list is computed from the token sequence. The test then compares the dictionary order, the document lengths, each posting's document and frequency, and every decoded position, consumes section 4 exactly, and asserts that an ordinal above 65,535 was read.

**Plants** (Zig suite, Debug, 724 tests):

| plant | result | the tests that fail |
| --- | --- | --- |
| NONE, the head | 715 pass, 9 skip, OK; (b) prints 9 allocations, (c) 2,998,206 over 20 | none |
| 1. `defer interned.deinit(blocks)` removed (the first look's plant 3, which failed nothing then) | 713 pass, 2 fail | **ruling 27 (a) and (b)**, by name |
| 2. ordinals reversed in documents over 64 tokens (the first look's plant 2, which the then-new test missed) | 664 pass, 51 crash (core 6, operations 5, tests 40) | **ruling 28 crashes by name** (abort, integer overflow) with 50 others |
| 3 (mine). the explicit release frees with `std.heap.page_allocator` named directly, not `blocks` (an allocator mismatch that release builds would never show) | 712 pass, 2 fail, 1 crash | **ruling 27 (a) and (c) fail, (b) crashes** (`panic: incorrect alignment`) |
| 4 (mine). `_ = build_arena.reset(.free_all)` removed (the tokens and terms kept until the call ends) | 715 pass, OK; (c) still 2,998,206 | **none**: no Zig test holds the reset (S5); the Python bounds were not run with it |
| imitation (not a plant): the three seam tests' `DebugAllocator` backed by a Linux-like page allocator (4 KiB rounding; `resize` never moves; `remap` always succeeds, moving the block when it grows) | 715 pass, OK; (c) 2,977,726; no block was moved | none |

The Report's own plant counts are one short in two rows. With the defer removed it says "712 pass, 2 fail" (my run: 713 + 2 + 9 = 724), and with the encoder's defer removed "711 pass, 3 fail" (S6).

### 3. The merge with S6-T35

- **The changelog.** `git diff origin/main HEAD -- bindings/dart/search_simpli/CHANGELOG.md` shows only the added 0.13.5 entry. The 0.13.4 entry is word for word `main`'s.
- **The version.** `pubspec.yaml` says 0.13.5. No 0.13.4 remains for this task's entry (the only "about 348 MiB" left is in an older entry).
- **`docs/mcp-server.md`.** The diff against `main` is the one paragraph. Every S6-T35 sentence (the open handle's 211.5, 29.5 and 344.4 MiB, the mapping cautions, the server footprints since S6-T35) is still there. Only this task's two clauses changed (the 6 MiB file and the 2,000-file first write).
- **`tests/test_library_memory.py`.** S6-T35's constants and tests are all present. **One line of S6-T35 is lost:**
  - On `main`, `test_an_open_handle_on_24000_small_files_holds_under_the_bound` carries `@unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", …)` (`main`'s line 426).
  - On the head (line 497) it has none. The resolution gave that decorator to the first of this task's three tests, which then has it once, correctly, but the S6-T35 test lost it.
  - `git diff origin/main HEAD` hides this, because it reads as pure additions.
  - It changes nothing on CI today, because the class is skipped wherever `library_path()` is None, that is off macOS arm64 without `SEARCH_SIMPLI_LIBRARY_PATH`. But it is S6-T35's line (S2).
- **The write path after a fresh build through a handle.** The merge touched no line of `apply.zig` or `lexical_segment.zig` (`git diff --name-only 5c772770 c0fb5102 -- zig`: the header, `core.zig`, `engine.zig`, `mapped_sections_test.zig`, `publication.zig`, `snapshot_open.zig`, `abi.zig`, `nfr13_arena_test.zig`).
  - The writer reads the previous generation through `openPrevious` (`apply.zig` 1350 to 1360), not through a mapping. This task's diff changes no open function.
  - The previous generation's data and this task's `build_arena` never alias. The carried tokens come from `allocator`, and the fresh ones from `build_arena`.
  - So this change does not reach the mapped path. Not run: an update through a library host that keeps a handle open, on the merged tree.

### 4. The findings, one by one

- **R1:** closed in part.
  - Done: `main` merged; renumbered to 0.13.5; natives rebuilt. My macOS build equals the committed one (`cmp`); the stamp `a6adf9c8…3fbf` equals `source_digest.py`; the example's Android copy equals the package's (`cmp`).
  - The builder ran the suites and ruling 26 on the merged tree (not rerun by me, beyond the Debug Zig suite).
  - Not closed: GitHub's Linux Debug job is red on the merged tree (S1), and one S6-T35 line was lost (S2).
- **R2:** closed for ruling 27's three blocks. Plants 1 and 3 fail named tests, and the builder's plants A and the encoder defer do too (not rerun by me). Closed in part against R2's own text: `ids` and `id_by_name` are not behind the seam, and the arena's reset is held by no test (S5).
- **R3:** closed. Ruling 28's test crashes by name under plant 2 in Debug (mine). The builder's ReleaseFast "fails by name" was not checked.
- **R4:** closed. The Report's ruling 13 note and "What was not done" now say the option is in `ss_apply_changes` and `ss_index_folder`, and cite the 23 scenarios.
- **R5:** closed. `INDEX-STATE.json` (ruling 13) and `PROJECT-STATE.md` (ruling 20) read as names again.
- **R6:** closed.
  - The 10,000-file head figure is "241 to 253" in the changelog and all three documents.
  - The twelfth slice says how it is measured, and that 0.13.3's 326 was measured differently.
  - "Freed when the phase ends" is replaced by the list of blocks and what is not freed.
  - "96 MB".
  - The cost paragraph sits under "### Allocation and errors" (`docs/zig-engine-api.md` 106). It quotes "N changes is over the 10000-change batch cap", which is the code's `"{d} changes is over the {d}-change batch cap"` (`apply.zig` 402) with the cap filled in.
- **V1:** closed on what is shown. The retake gives 1.011, 1.025 and 1.003 at load 3.17, 3.03 and 2.95, all at most 1.05, and the medians are within each set's spread. **The validator's 1.059 at load 8 is outweighed, not explained:** nothing isolates its cause, no allocation count was needed or taken, and the retake is one set per corpus at a lower load. I did not time anything.
- **V2:** closed. Ruling 27 (c) fails under the validator's plant A (the builder's run; not rerun by me). My plants 1 and 3 show the leak and mismatch checks work.
- **V3:** closed. Ruling 28's test holds a document of 70,500 tokens and asserts an ordinal above 65,535. Plant C was not rerun by me.
- **V4:** closed in part (S3).
- **V5:** closed. My NONE run prints the two `failed command … --listen=-` lines, for `core` and `tests`, whose tests write to standard error, and ends `17/17 steps succeeded; 715/724 tests passed (9 skipped)`. That `main` prints them too is the builder's run (not checked by me).

### 5. The documents on the merged tree

- **Every figure has its corpus and its source in the Report.** The library table matches the Report's runs as follows.
  - 10,000 files: 384 to 399 against 241 to 253.
  - 24,000 files: 1,117 to 1,125 against 593 to 596.
  - One file in one line: 194 to 219 against 129 to 144.
  - With line breaks, the 0.13.4 side: 184 to 210.
  - The `searchd` figures: 1,122 to 599, 1,476 to 899, and 1,198 at 48,000.
  - Times 1.01, 1.03 and 1.00: ruling 29.
  - The twelfth slice, 240 against 265: ruling 25.
  - The open-handle bullet gives S6-T35's 211.5 and 29.5 MiB and says they are S6-T35's. They match its 0.13.4 entry and test constants.
- **Three ranges are narrower than "every run taken"**, which the changelog and the three documents now claim (S3):
  - 2,000 files of 20 to 60 KB on 0.13.5 is "878 to 897", but the validator measured 898.4.
  - The same on 0.13.4 is "1,454 to 1,464", but the validator measured 1,450.0.
  - One file with line breaks on 0.13.5 is "119 to 131", but the validator measured 132.4 and 133.3 (V4 named this one).
- **The "0.13.4" column is not all measured on today's `main`.** Ruling 31 asked for the ranges to hold the builders', the validator's and the rework's runs together, and the first two sets were taken on `19fc0859` (0.13.3).
  - From there come the low ends 384 (10,000 files) and 184 (line breaks), and the 6 MiB file's 130.
  - The Zipf figures (435 to 373 and 866 to 745, `searchd`) were not taken again at all.
  - S6-T35 did not move a fresh build's peak: ruling 25's `searchd` figures reproduce to 0.1 MiB. So nothing is wrong in substance, but the column's label says more than was measured (S3).
- **Ruling 15's two aims are not claimed.** The entry says plainly that 48,000 small or 2,000 larger files do not fit 400 MiB and that the peak grows with the text.
- **The moved paragraph** is under "Allocation and errors", and its quotation is the code's (section 4, R6).
- **Not checked:** the slope sentences ("13 times", "8 times") were not recomputed on the merged tree.

### 6. Hygiene and checks

- `check_no_home_paths.py`: nothing.
- `check_layers.py`: OK (84 files, 724 tests).
- `check_requirements.py`: OK.
- `source_digest.py`: `a6adf9c81a78f6bcfb01d40a7d70978e4d40de81daf119003e82e365a0143fbf`, equal to `native/SOURCE-SHA256`.
- `git grep -nP ' +$' -- '*.md' '*.py' '*.zig'`: nothing.
- `check_test_counts.py --run` (Debug, on the head's content in the scratch copy, the plant table's NONE): OK, 724 tests, 715 pass, 9 skip.
- `git diff origin/main HEAD -- contracts tests/fixtures fixtures zig/include zig/tests zig/src/interfaces`: empty.
- No instrumentation in the engine source. No `SNAP`, `memtag`, `SS_EXP`, `getenv`, counter, `stages` mark or print was added under `zig/src/core`. The only prints added are the two report lines of tests (b) and (c), in `apply_test.zig`, as other tests there print.

### 7. Answer

**This head may not merge to `main` as it is.** First, S1 must be found and fixed, with GitHub's checks green on the new head. S2 and S3 should go with that fix: one line and a few figures. S4 to S6 may follow in their own task. They belong with ruling 33's follow-ups and the first look's section 9 (the bounded build, `rank` and `fill` freed early).

### 8. Why GitHub's Linux Debug job fails (by reading and by imitation; not found)

**The facts I could read** (public API):

- Run 48085265699, job `native-linux` (ubuntu-24.04): the step "Zig engine tests, each step's total against the listing" (`check_test_counts.py --run -- -j2`) failed after 209 s.
- `native-linux-release` (the same Zig suites in ReleaseFast on the same target), `checks` and `unicode-13-goldens` passed.
- The same Debug step took 345 s on `3932c652` (`main`) and on `5f83cf80`, and 375 s on `dd0dcf44`.
- The ReleaseFast step varied from 272 to 530 s over those four heads, **so 209 s is not by itself proof that the step stopped partway.**
- In the eight failed runs before this one that I listed (S6-T32 to S6-T35, 7 Dec), every failing step was a Python step, never this Zig step, so it is not a known flake in that sample.
- The rework's only engine changes are the two seams and the four tests (`dd0dcf44` was green in all jobs). So the failure is Debug-only, Linux-x86_64-only, and in or reached by those.

**Each candidate:**

- **A compile error on x86_64-linux in Debug.** Ruled out. I cross-compiled all six test binaries in Debug for `x86_64-linux-gnu` here, in the scratch copy with the run steps replaced by installs: all succeed. Each took 2 to 3 s and 223 to 306 MB, against about 5 s and 975 MB for the LLVM compile of `core` on macOS. That points to Zig's self-hosted x86_64 backend there, which is not proven. The ReleaseFast job also compiled the same sources.
- **Page size.** Ruled out as far as imitated. The tests' `DebugAllocator` uses its own 128 KiB page (`max(page_size_max, 128 KiB)`) on both targets, so its size classes, and which blocks are "large", are the same on both.
- **`mremap` behind `remap` and `resize`.** Ruled out as far as imitated. My Linux-like backing allocator (4 KiB rounding; `remap` that always succeeds and moves; `resize` that never moves) passed all 724 tests, and no seam block was ever moved. The engine's own use of the page allocator on Linux (outside the seam) is unchanged from `dd0dcf44`, which was green.
- **Test (b)'s allocation count by target.** Ruled out in practice. The count is found by the loop, not fixed, and the 9 allocations of its shape are all in the `DebugAllocator`'s small classes, which are identical on both targets. `failed_runs >= 6` holds with room.
- **Test (c)'s bound.** Possible but unlikely. The figure depends only on which in-place resizes are granted (−0.7 % under the imitation) against a margin of 2.6 MB.
- **A Debug-only check: overflow, `unreachable`, or a leak report.** Possible, but I found no path. The tally's `live -= …` would overflow only on a free of a block not made through it, and plant 3 shows that this ends as a crash. I found no path in the diff that branches on the target, so no Linux-only mismatch between the seam and the page allocator.
- **Stack depth.** Ruled out as a change of this rework. It adds no stack array; `decodeStrictBase64`'s 1 KiB buffer was already in `dd0dcf44`.
- **Time.** Ruled out. No test asserts a time, and the four tests take well under a second here.
- **S6-T35's Debug panic on a failed `munmap`.** Ruled out by reading. It fires only for ranges `snapshot_open` mapped. This change never frees those, and the writer reads the previous generation through `openPrevious` (section 3).
- **The self-hosted x86_64 backend.** **Possible, and the only difference I could not imitate.** It compiles Debug on x86_64-linux only, while ReleaseFast and every macOS build use LLVM. The new constructs it compiles are where I would look first: a global `?std.mem.Allocator` read inside an `inline fn` under `builtin.is_test`, and a hand-written allocator vtable in a test.
- **A flake in an existing test.** Possible, but not seen in the sample above.

**What would settle it:**

- The failing step's log, read by someone signed in. `check_test_counts.py` prints the whole `zig build test` output unbuffered, and Zig names every failed or crashed test with its message. That one read decides the case.
- Failing that, one CI run of a scratch branch whose `build.zig` sets `.use_llvm = true` on the test compiles. If it is green, it is the backend; if it is red, it is the code.
- Tests (b) and (c) already print their count and figure, so the log will also show whether Linux's figures differ.

### New findings

**S1 (High, before the merge).** GitHub's `native-linux` job fails on `35c07e67`: the Zig Debug step, after 209 s. Every other job passes, `main` is green, and `dd0dcf44` (before the rework) was green. By reading and by imitation (section 8) I could not find the cause: compile, page size, `mremap`, the allocation count, stack depth, time and S6-T35's unmap are ruled out as far as described, and the self-hosted x86_64 Debug backend or an undetected Debug-only check remain. To close: read the step's log, fix what it names (in a test or in the seam), and get GitHub's checks green on the new head. If it is the backend, a workaround in the test, or `use_llvm`, needs the orchestrator's ruling.

**S2 (Low, before the merge).** The merge dropped S6-T35's `@unittest.skipUnless(platform.system() == "Darwin" and platform.machine() == "arm64", …)` from `test_an_open_handle_on_24000_small_files_holds_under_the_bound` (`tests/test_library_memory.py` 497; `main` 426). The diff against `main` reads as pure additions and does not show it. To close: put the line back above that test.

**S3 (Low, before the merge, with S1's fix).** The library ranges claim "every run taken" but leave out three of the validator's runs. 2,000 larger files on 0.13.5 should read 878 to 898, and on 0.13.4 1,450 to 1,464; one file with line breaks on 0.13.5 should read 119 to 133. These appear in the changelog and in `docs/incremental-indexing.md`, `docs/zig-engine-api.md` and `docs/mcp-server.md` wherever they appear. Separately, the column headed "0.13.4" ("before is the library of 0.13.4") holds runs of 0.13.3 (`19fc0859`): the low ends 384 and 184, and the 6 MiB file's 130. The Zipf `searchd` figures were taken only on 0.13.3. To close: widen the three ranges, and say "0.13.4, with runs of 0.13.3 (whose fresh build is the same code)", or give only ruling 25's runs in that column.

**S4 (Low, may follow).** Ruling 27 (a)'s refused half asserts `tally.allocations > finished_allocations / 2` and `tally.peak > 4096` (`apply_test.zig` 2980 and 2981). Both counters keep counting across the two builds, and the finished build already satisfies them, so neither shows that the refused build allocated through the seam. Plant 1 shows that it does. To close: take a fresh `Tally` (or the counts at that point) for the refused build and assert on its own figures.

**S5 (Low, may follow).** Two things are not held by any Zig test. First, the release of `build_arena` at the encoded lexical section: plant 4 removes the reset and every test passes, because test (c)'s peak comes before it; whether the Python bounds would see it was not run. Second, `buildPositionalFresh`'s `ids` (new in this task) and `id_by_name` (released early by this task) take `std.heap.page_allocator` directly, so their leaks and allocation failures are still invisible to tests, as R2 said of them. To close: put `buildPositionalFresh`'s scratch behind the same seam, and in test (c) assert the seam's live bytes just after the lexical encode (or count the arena's bytes freed by the reset).

**S6 (Low, may follow: the Report's words).** In the rework's plant table, "712 pass, 2 fail" should read 713 (with the 9 skips, 724), and "711 pass, 3 fail" should read 712. "The figures do not depend on the machine" for test (c) should read "depend only on which in-place resizes the allocator grants: 2,977,726 under a Linux-like page allocator, 2,998,206 here".

### Not checked

- Why the Linux Debug job fails (S1): the step's log could not be read without signing in; there is no Linux and no Rosetta on this machine, so no x86_64 binary was run.
- The Android library built with and without the seams (no NDK); the iOS framework's binary; `check_native.sh`; `dart analyze` and `dart test`.
- `zig build test-abi`, the ReleaseFast Zig suite, `tests/test_library_memory.py` and the whole Python suite: not run, as asked. Plant 4 was not tried against the Python memory bounds.
- The builder's plants A, C and the encoder's `defer`, and plant 2 in ReleaseFast: not rerun.
- Ruling 26's byte comparisons, ruling 25's peaks and ruling 29's times: not rerun. No corpus was built.
- That `origin/main` prints the two `failed command` lines (V5): the builder's run.
- An update through a library host that keeps a handle open, on the merged tree.
- The slope sentences ("13 times", "8 times") on the merged tree.

## Third look (8 Dec 2026, at `133525c7`)

**MAY MERGE WITH FOLLOW-UPS**, on one condition: GitHub's checks must be green on `133525c7`. I did not read that run; the orchestrator does. The follow-ups are S5 (carried by ruling 39) and T1 to T3 below, all Low.

Reviewer: Opus 5.5, third look. `verify/S6-T36-review` was fast-forwarded from `f7d40da2` to `133525c7` (`origin/task/S6-T36`); `origin/main` `3932c652` is its ancestor. I read only what changed since `35c07e67`: rulings 34 to 39, the Report's "Rework 2" and "Rework 3", and the diff of `scripts`, `tests`, `zig`, `bindings` and the four documents. Zig 0.16.0, `SEARCH_SIMPLI_LIBRARY_PATH` unset, macOS arm64, load 2 to 3. I made 12 unauthenticated requests to GitHub's public API, with no token.

### 1. S1 as recorded (ruling 35)

- **The facts are as stated.**
  - `git diff 35c07e67 a35fc276 -- zig` is empty.
  - Each run's `head_sha` and `conclusion` from the API:
    - 48085265699: `35c07e67`, failure.
    - 48089646228: `a35fc276`, success.
    - 48093599276, 48093607657, 48093614185, 48093625081, 48093629615 and 48093637320: `a35fc276`, on branches `task/S6-T36-repeat-1` to `-6`, all success.
    - 48093697929: `ce6d5c31`, success.
  - In three of the green runs I read the jobs (48089646228, 48093637320 and 48093697929). In each, `native-linux` ran its Zig step "Zig engine tests, each step's total against the listing", and the step succeeded, so these runs did not pass by skipping it.
  - That step took 312 s, 211 s and 305 s in those runs. A green run took 211 s, so the failed run's 209 s does not show the step stopped partway.
  - Every pseudo-random generator in `zig/src` takes a fixed seed (grep). So the test runner's per-run `--seed` does not explain one failure in nine.
- **What the record establishes.** On byte-identical Zig sources, one run failed and the next eight passed. That makes a deterministic failure of this code on GitHub's Linux x86_64 Debug runner very unlikely.
- **What the record does not establish.**
  - Why the run failed.
  - That the failure is not this change's doing. An intermittent failure in one of the four new tests, or one reached through the two seams, would look exactly like this.
  - That the failure was a test failure rather than a Debug safety check catching a real defect. ROLES.md's own Debug/ReleaseFast rule records that a Debug check can catch what release builds hide.
  - Also, the six repeat runs started within ten seconds of one another, so they are less independent than six runs on six days.
- **Ruling 35 is true and, with ruling 34, sufficient.** It does not soften any of this ("not explained, and is not excused"). It also names the mechanism that will settle the question: the next occurrence on any branch annotates its test.
- **The rule of 6 Dec 2026.** That rule asks for the run on the head to be green, or for the merge message to say which step failed and why that is not the change's doing.
  - A green run on `133525c7` meets its letter.
  - The earlier red run is not on the head, so the rule does not require it to be explained. It also cannot be explained as "not the change's doing", because the record does not show that.
  - **I would merge on a green `133525c7`.** I would also have the merge message say, in one line, that run 48085265699 on `35c07e67` failed the Linux Debug Zig step, that the cause is unknown, and that ruling 35 records it. That is not required, but it keeps the record where whoever reads `main`'s history will find it.

### 2. Ruling 34's script change

- **Outside GitHub Actions the output is unchanged.**
  - By reading: every new line in `main()` runs only when `GITHUB_ACTIONS == "true"`. The only other changes are an `import os` and an import of `ci_annotations`, which already existed.
  - `python3 -I scripts/check_test_counts.py --run` (Debug) gives `OK (6 steps, 724 tests …)` and exits 0. Its output contains no `::` line.
  - I saved that real log and ran `--log` on it with `GITHUB_ACTIONS=true` and without. The two outputs are byte-identical (`cmp`), with no annotation.
  - I made a failing variant of the log: one test failure inserted, and the summary set to `1 fail`. On that variant, the script at `35c07e67` and the head's script give byte-identical output and the same exit code.
- **The exit code depends on what it did before.**
  - `failed` is the old condition word for word, and it alone decides `return 1`.
  - `build_failed` and the annotations only decide whether `::` lines are printed.
  - `annotate` runs inside `try … except Exception`, which prints a `::warning` instead.
  - The new parsing therefore cannot turn a pass into a failure or a failure into a pass.
  - One consequence (T2): under `--log`, a log whose totals match but which shows a failed test exits 0, as before, and still prints its `::error` annotations.
- **The messages are escaped.**
  - Every annotation goes through `ci_annotations.line`. The message passes through `escape_data` (`%`, CR and LF become `%25`, `%0D` and `%0A`). The title passes through `escape_property` (`:` and `,` escaped as well).
  - So a test's output cannot start a new line, and so cannot start a new workflow command. A `::` inside the message is data, after the command's own `::`.
  - By hand I passed a test named `x.test.evil%0A::warning::y`, with body lines carrying CR, `::add-mask::` and `%0A`. Each came out as a single line with `%25`, `%0A` and `%3A` in place.
  - `MESSAGE_MAX` cuts before escaping, so an escaped message can run past 3,000 characters (each line break becomes three). The tests measure the unescaped message, as ruling 34 asked. This is harmless.
  - The zig output that `--run` passes through unescaped (it may itself contain `::` lines) is older than this task and is not changed here.
- **The tests bite.**
  - Plant: in a scratch copy of the head (`git archive`), `annotate` returns `[]` at its first line. The tests import the script from their own repository's `scripts/`, so I ran them from the copy.
  - Result: 10 of 13 fail (9 failures, 1 error). The three that pass are the negative tests (no `GITHUB_ACTIONS`, the same output either way, and a passing run). They should pass under this plant.
- **Runs on the head.**
  - `python3 -m unittest tests.test_check_test_counts_annotations tests.test_check_test_counts`: 28 tests, OK.
  - The new file alone: 13 tests, OK.
  - With `-I` the `tests.` module path does not resolve, so these ran as the workflow runs them, without `-I`.

### 3. S2, S3, S4 and S6

- **S2: closed.**
  - `git diff origin/main HEAD -- tests/test_library_memory.py` adds lines only: `--numstat` gives 71 added, 0 removed.
  - The decorator sits above `test_an_open_handle_on_24000_small_files_holds_under_the_bound` (line 497), as on `main` (line 426).
  - The Report says 70 added (T1).
- **S3: closed.** I checked each changed number against the validator's items 3 and 5 and ruling 25's runs, rounded to the MiB:
  - 2,000 larger files, head: 878 to 898. The validator's highest is 898.4 and ruling 25's lowest is 877.6.
  - 2,000 larger files, before: 1,450 to 1,464. The validator's lowest is 1,450.0 and ruling 25's highest is 1,463.9.
  - Line breaks, head: 119 to 133. The validator's highest is 133.3 and ruling 25's lowest is 118.8.
  - The same three figures are in the changelog, `docs/incremental-indexing.md`, `docs/zig-engine-api.md` and `docs/mcp-server.md`, and no old figure remains.
  - The other ranges also hold every run: 10,000 files 241 to 253 against 384 to 399, one line 129 to 144 against 194 to 219, line breaks before 184 to 210, and 6 MiB 76 to 86 against 130 to 151.
  - **The wording is now true as written.**
    - The column reads "before: runs on 0.13.4 and on 0.13.3", and the documents say the same.
    - The validator's "before" was `19fc0859`, which is 0.13.3, and ruling 25's was `main`, which is 0.13.4.
    - The Zipf 435 and 866 are named as 0.13.3 only.
    - The remaining "0.13.4" mentions in the 0.13.5 entry are true of 0.13.4: the twelfth slice's 265 (ruling 25: 264.7 on `main`), the times (ruling 29, against `main`) and "48,000 … not run on 0.13.4".
  - One line of the changelog is now unwrapped (cosmetic).
- **S4: closed, by reading.**
  - Test (a) asserts `tally.live == 0` between the two builds, then zeroes `allocations` and `peak`.
  - The refused half then asserts `allocations > 6`, `peak > 4096` and `live == 0`. All three are the refused build's own counts, since nothing is alive at the reset.
  - I did not rerun the builder's plant of the interner's `defer`. Its report (fails at the refused half's `live` assertion, line 2986) is consistent with the code.
- **S6: closed.**
  - The plant rows now read 713 and 712. With the fails and the 9 skips, each makes 724.
  - Test (c)'s sentence now gives 2,977,726 under the Linux-like allocator and 2,998,206 on macOS, as in my predecessor's section 2.
  - The encoder row's "(the second look's count)" is the second look's arithmetic, not its run (T3).

### 4. Nothing else moved

- **`git diff 35c07e67..HEAD --stat`** touches 11 files:
  - The Zig change is `zig/src/tests/apply_test.zig` only.
  - Under `bindings/`, only `CHANGELOG.md` changed (ruling 37 asked for it). No native, no stamp, no Dart code.
  - Nothing under `contracts/`, `fixtures/`, `zig/include`, `zig/src/core` or `.github/`.
- **The source digest:** `source_digest.py` gives `a6adf9c81a78f6bcfb01d40a7d70978e4d40de81daf119003e82e365a0143fbf`, equal to `native/SOURCE-SHA256`.
- **The checkers:**
  - `check_no_home_paths.py` (after `git add`): nothing.
  - `check_layers.py`: OK (84 files, 724 tests).
  - `check_requirements.py`: OK.
  - The trailing-space `git grep`: nothing.

### New findings

- **T1 (Low, may follow; the Report's words).** Ruling 36's paragraph in "Rework 3" says the diff against `main` of `tests/test_library_memory.py` is "70 lines added, 0 removed". It is 71 added and 0 removed. The point of the check (no removed line) holds.
- **T2 (Low, may follow; no action needed).** Under `GITHUB_ACTIONS=true`, `--log` on a log that records a failing test but whose totals match prints `::error` annotations while the script exits 0. The exit code is unchanged from before, and the workflow uses `--run`, where the annotations follow the exit status of `zig build test`. Recorded so that nobody reads an annotation on a green `--log` step as a contradiction.
- **T3 (Low, may follow; the Report's words).** The plant row for the encoder's `defer` says "712 pass, 3 fail (the second look's count)". The second look did not run that plant: it corrected the count by arithmetic (724 − 9 − 3). The figure is right, but the attribution is not.

### Not checked

- GitHub's checks on `133525c7`: the orchestrator reads them.
- The failing step's log of run 48085265699 (needs a sign-in), and the cause of S1.
- The jobs of the five other repeat runs: I read their run conclusions only.
- The interner-`defer` plant against the new test (a), rerun by me: not done (by reading only).
- The ReleaseFast Zig suite, `tests/test_library_memory.py` and the whole Python suite: not run, as asked.
- The documents' unchanged figures beyond the ranges named in section 3.
