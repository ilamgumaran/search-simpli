# Incremental indexing and publication

Status (rewritten for S1-T4, `docs/tasks/S1-T4.md` criterion 4): the shipped,
tested incremental path is native — `searchd index --update` and
`ss_index_folder(..., "update": true)`, implemented in
`zig/src/core/indexer.zig`'s `indexFolderIncremental` (S1-T3,
`docs/tasks/S1-T3.md`). It reuses lexical work (tokenized chunks), not
embeddings: this path is lexical-only (`embedding_model_id: "none"`), same as
`searchd index`'s full rebuild. A separate, older Python-side incremental
path (`search.py index --incremental-from`) still exists for the
vector/embedding pipeline and is described at the end of this document; the
two are independent systems that happen to share the word "incremental".

## The native path: `searchd index --update` / `ss_index_folder`

```sh
searchd index ./my-notes --out .search/native-index --update
# {"generation":2,"analyzer_id":"analyzer-v2","added":0,"changed":1,
#  "removed":0,"unchanged":11,"budget_exhausted":0,"too_large":0,
#  "unreadable":0,"too_large_paths":[],"unreadable_paths":[],
#  "not_read":{"image":2},"documents":12,"terms":233,"postings":410}
```

The same operation is exposed through the C ABI as
`ss_index_folder(dir_path, folder_path, "{\"update\":true}")`
(`zig/include/search_simpli.h`) and bound in Dart as
`SearchSimpli.indexFolder` (`bindings/dart/search_simpli/`).

### What "incremental" reuses

Every candidate file (the same walk, text rule and ignore rules as a full
rebuild, `indexer.walkFolder`; see "Which files are read" below) is still **read and SHA-256 hashed on every
run** — a hash requires the bytes — but only a file whose hash changed since
the last published generation is re-chunked and re-tokenized. An unchanged
file's chunks are carried as the previous generation's documents (S3-T2:
with their exact token ordinals and spans), not re-chunked or re-analyzed.

**What a generation carries and what it builds (S4-T11).** The sections a
generation writes are byte for byte what a full index of the same files
writes (tested after every step of `apply_test.zig`'s parity cases, by a
seeded randomized test in `incremental_indexing_test.zig`, and at 10,000
files by `scripts/s4t11_budgets.py compare`), but an unchanged file is not
rebuilt into them:

- *Lexical section.* `apply.buildPositionalMerged` builds only the changed
  files' documents fresh (the full-build path, `buildPositionalFresh`), then
  `mergeCarried` merges that small index with the previous generation's
  decoded one: the two dictionaries by bytes in one walk, each carried
  posting with its document number remapped and its term frequency and
  section-4 ordinal bytes unchanged (a whole term's run copied at once when
  no removed, moved or fresh document touches it), and each document's
  section-5 offset table copied. A previous term left with no posting drops
  out; a moved file's postings are re-sorted into their new place. Nothing
  is transposed back to tokens and nothing carried is re-sorted or
  re-encoded. A previous `HYBLEX01` generation (no positions) is still
  re-tokenized once, which upgrades it.
- *Source section.* An unchanged file's record (SHA-256, line map, encoding
  byte) is copied from the previous section (`source.carriedRecord`, its map
  bounded by its varints), which the writer opened and checked
  (`source.openTable` since S4-T14: the section checksum, computed once,
  against the manifest; the files table; each map's varint bounds; not each
  map against its bytes); its bytes are still copied whole, and only a fresh
  or changed file is hashed and scanned. The reader's per-call SHA-256 check
  (S4-T10) still catches a file whose bytes no longer match, and its
  per-file line-map check (S4-T14) a carried map that disagrees with its
  bytes, for that one file.
- *Filename sections (S4-T13).* When the update keeps every path, in order,
  with its labels (compared with the previous generation's body documents),
  the previous `filename-lexical-N.hyblex` is copied byte for byte after its
  size, checksum (against its header and the manifest), kind and counts are
  checked, and only the catalog is re-encoded (`filename_field.carryLexical`,
  `buildCarried`; `docs/filename-field-format-v1.md`). A rename, add, remove
  or label change, or a previous section that fails a check, takes the full
  build.
- *Documents section, state, manifest.* Encoded whole from the carried and
  fresh records, as before.

**The writer's open of the previous generation (S4-T13, S4-T14).** `apply.openPrevious`
computes each section's checksum once and compares it with the manifest's,
decodes the documents section, decodes the lexical section without its
positions walk, and opens the source section with its files table walked and
each line map bounded by its varints (S4-T14; S4-T13 still checked every map
against its bytes).
The positions walk was a second check of bytes the checksum covers: a
carried posting's section-4 bytes are copied, not interpreted, by
`mergeCarried`, and a positions run that a wrong writer could still have
sealed is refused by the merge's checked walk (`InvalidLexicalSection`) or by
the new section's own validation (`InvalidPositions`) before anything is
published. S4-T13 kept the line-map walk, about 10.4 ms of the open's 21 ms
on the 10,000-file corpus, because the reader then refused a section with one
bad map whole. Since S4-T14 the reader checks a map where it reads the file
and refuses only that file, so the walk went (`docs/source-section-v1.md`,
"The writer's guard (S4-T13, S4-T14)"): `open_previous` 20.7 → 10.9 ms off
and 10.7 on, one changed file 68.4 → 59.0 ms off and 78.0 → 69.2 ms on (p50
of ten, `ReleaseSmall`).

**The documents pass and `loadPrevious` (S4-T16).** Every generation `buildGeneration` has written since S3-T3 (`b18c2bd`), including `searchd index`, lists its files in record-path order with each file's records together, and writes its recovery state in the same order; `import-json` generations may be unsorted and take the fallback. The writer relies on that, checking it every time:

- *The previous documents by range.* `PreviousDocs.build` makes one pass over the decoded records: each path's records are one range `[first, end)` when consecutive runs ascend strictly by bytes and no path starts a second run. A generation that breaks either keeps the list of indices per path the writer used before, with the same results.
- *`loadPrevious`.* The work table and `work.initial` are sized for the state's files and filled in the same step. While the state's records ascend strictly, one forward walk over the runs answers whether a record has previous chunks (compares, not a hash lookup per record). When that walk matched every previous path, the loop that rebuilds files the state does not name is skipped: every pass of it would have stopped at its first check. A state that misses a path, or one out of order, runs the loop and looks a record up only when its entry has no chunker.
- *The order of the files.* When the state's records ascend, each file still under the key and the very record slice the state put takes its state position; the batch's added, moved and re-put files are sorted and merged in (`orderedFiles`). Keys are unique, so this is the sort of every file, which any other state still takes.
- *The source section.* A file looked up under its own path advances one cursor over the previous source section's table (both in path order) instead of a binary search per file; a moved or renamed file's previous path, and a section opened without record offsets, keep `Section.find`.
- *The documents section.* `segment.encodeAllocV4` validates every record once, sizes an exact buffer and writes (the writer had validated every record twice, through `encodedLengthV4` and again inside `encodeV4`). Every record is still encoded from its fields; carrying an unchanged record's bytes was measured and not taken (below 1 ms to gain at 10k).
- *What it saved* (10,000-file timing corpus, one changed file, `ReleaseSmall`, `scripts/s4t4_budgets.py profile`, p50 of ten, two interleaved runs, stage timers on in every build): `load_previous` 5.64–5.73 → 1.95–2.01 ms, `build_documents` 10.73–10.84 → 2.96–3.00 ms, the documents encode 3.96–4.08 → 3.67–3.72 ms (the three together 20.41–20.56 → 8.61–8.73 ms); the call's stages 58.41–58.53 → 46.77–46.95 ms with the filename channel off and 67.32–68.10 → 55.70–55.89 ms on (`docs/tasks/S4-T16.md`).

On S4-T1's 10,000-file timing corpus (one changed file, `ReleaseSmall`,
`scripts/s4t4_budgets.py profile`, p50 of ten) `build_lexical` went from
33.8 ms to 4.9 ms and `encode_sections` from 35.7 ms to 23.1 ms (source line
maps 10.9 → 0.35 ms, SHA-256 2.7 → 0.03 ms); the whole call from 122.1 ms to
77.8 ms with the filename channel off and from 140.0 ms to 96.0 ms with it
on (`scripts/s4t4_budgets.py budgets`, p50 of five; `docs/tasks/S4-T11.md`).
What remains is mostly reading and checking the previous generation (about
24–26 ms), building the documents (about 10 ms), encoding and validating the
lexical section (about 16 ms) and the publish. There are still no delta
segments, no merge policy and no query-time segment fan-out — see "What
this is not" below.

Per-file state (path, SHA-256 hex, byte size) persists beside `MANIFEST` in
`<dir>/INDEX-STATE.json` (`incremental_state.zig`), written only *after* the
new generation has already published successfully through the same atomic
path a full rebuild uses (`lifecycle.publishSerialized` →
`publication.writeAtomicFile`, `docs/publication-recovery.md`) — a crash
between publish and this write just costs the next run its skip
optimization for every file, never correctness (`incremental_state.zig`'s
doc comment). `lifecycle.scan`'s recovery scanner knows this file by name
and never counts it as an operator-facing anomaly
(`docs/generation-lifecycle.md`).

A full rebuild (`searchd index` without `--update`, `ss_index_folder` with
`"update": false`/omitted, `indexer.indexFolder`) writes `INDEX-STATE.json`
too, for exactly the files it indexed (S1-T5 criterion 2) — so the *first*
`--update`/`opts.update: true` run after a full rebuild reports every
untouched file `unchanged`, not `added`; before this it re-read and
re-chunked everything the very next run and called that `added`, which is
what the round-B non-blocking finding (`docs/tasks/S1-T4.md`) flagged. A file
left out of a full rebuild by `max_total_bytes` (see Caps below) gets no
state entry — nothing was read for it this run — so it looks new to the
next `--update` the same as if the folder had just grown that file.

### Caps, and why the report has both `unchanged` and `budget_exhausted`

Two independent caps, both overridable (`--max-file-bytes`/
`--max-total-bytes`, or `opts.max_file_bytes`/`opts.max_total_bytes` on
`ss_index_folder`; defaults 10 MiB / 512 MiB):

- **`max_file_bytes`** — a file larger than this is never read. It is
  **tombstoned**, not carried forward: counted (and named, in
  `too_large_paths`) under `too_large`, its `INDEX-STATE.json` entry is
  dropped, and any chunks it contributed to a previous generation do not
  appear in the new one. This is a deliberate policy choice, the same one a
  deleted file gets, not an accident.
- **`max_total_bytes`** — once this many bytes have been read from disk in
  *this run*, every remaining candidate file is left out of this generation
  and reported as `budget_exhausted`, a field distinct from `unchanged` (a
  file whose hash genuinely matched the previous run) — the two used to be
  the same `skipped` number, which meant a caller could not tell "this run
  finished, nothing changed" from "this run gave up partway through" by the
  report alone (round-B non-blocking finding, `docs/tasks/S1-T3.md`). On
  `--update`/`opts.update: true` (`indexFolderIncremental`) a left-over
  file's previous chunks (if any) are carried forward unchanged, and it is
  eligible again on the next run. A full rebuild (`indexFolder`, S1-T5
  criterion 1) enforces the same cap but has no previous generation to
  carry anything forward from: a left-over file there is simply absent from
  the new generation — the same outcome as a file over `max_file_bytes`,
  just reported under a different field so a caller can still tell "skipped
  for good, over the cap" from "skipped for now, try `--update` again".

A file that is merely **unreadable this run** (stat failure, a transient I/O
error, or invalid UTF-8) is a third, different outcome: it is counted under
`unreadable` (and named in `unreadable_paths`), but its previous chunks *are*
carried forward, exactly like `budget_exhausted` — availability is favored
over freshness for a file that might come back on the next run. The
"Previous chunks" and "State entry" columns below describe `--update` runs;
a full rebuild has neither to keep. The table:

| Outcome | Counted as | Previous chunks | State entry |
|---|---|---|---|
| Hash unchanged | `unchanged` | kept (reused, not re-chunked) | kept (re-appended as-is) |
| Left over by `max_total_bytes` | `budget_exhausted` | kept | kept |
| Stat/read/UTF-8 failure this run | `unreadable` | kept | kept |
| Over `max_file_bytes` | `too_large` | **dropped** | **dropped** |
| No longer present in the walk | `removed` | dropped | dropped |
| Now not read (a name outside the 19 extensions whose bytes turned binary; since 2.9.0) | `removed`, and its kind under `not_read` | dropped | dropped |
| New or hash changed | `added` / `changed` | re-chunked | replaced |

Every one of `too_large`/`unreadable` now comes with a path array
(`too_large_paths`/`unreadable_paths`) rather than a bare count — S1-T4
criterion 3.

### Which files are read (contract 2.9.0, S6-T23)

Before 2.9.0 the walk read a file only when its extension was one of 19
(`.md`, `.txt`, `.py`, …). Since 2.9.0 (`text-sniff-v1`,
[decision 0005](decisions/0005-which-files-are-text.md),
[CAP-24](requirements/cap-24-which-files-are-text.md)) it reads a file when its
bytes are text, with any extension or none (`README`, `TODO`, `.csv`, `.log`,
`.yaml`, `.ini`, …). In walk order, for each regular file:

1. A path with a component starting with `.`, or naming `.git`, `.search`,
   `.zig-cache`, `__pycache__`, `node_modules` or `zig-out`, is not walked and
   not counted (unchanged).
2. A path no record can hold (a carriage return, line feed or NUL in it, not
   UTF-8, over 4,096 bytes) is `bad_name`. Before 2.9.0 such a name with one
   of the 19 extensions (`a\rb.md`) failed the whole walk with `InvalidPath`;
   any other such name (macOS's `Icon\r`) was never a candidate. Now it is
   skipped and counted.
3. An extension on the skip list is not opened, and is counted by kind:
   `image` (`.png`, `.svg`, …), `audio`, `video`, `archive`, `document`
   (`.pdf`, `.docx`, `.rtf`, …), `font`, `program`, `database`.
4. A name with one of the 19 extensions is read by the rule it had before
   2.9.0: indexed when its bytes are valid UTF-8, `unreadable` otherwise. A NUL
   or control bytes do not exclude it, so no file an older engine indexed is
   dropped by an update (S6-T23 rework 1, after the verifier's finding).
5. Any other name: the first 8,192 bytes decide, one read of its head in the
   walk. An empty file is text. A NUL, or more than 1 % control bytes, is
   `binary`. Tab, line feed, vertical tab, form feed, carriage return and
   escape are not control bytes here; backspace and BEL are. A UTF-16 or UTF-32
   byte order mark, or bytes that are not UTF-8, make the file `unreadable`;
   UTF-16 without a byte order mark holds NULs and is `binary`.

`not_read` counts the files of steps 2, 3 and 5 by kind, without paths, in the
report of a full run and of `--update` (`{}` when none). They are not in the
manifest's skipped list, never make a scope `truncated`, and a file that was
indexed and is now not read is `removed`.

**An index built before 2.9.0.** It opens and answers as before; a 2.9.0
reader needs nothing new in it. Its next `--update` reads the newly readable
files and adds them (counted under `added`), without a rebuild; files read
before keep their chunks when their bytes are unchanged (`unchanged`). A
generation published by a 2.9.0 walk names the rule in its manifest meta
(`"readable":{"id":"text-sniff-v1",…}`; [manifest-format-v2.md](manifest-format-v2.md)),
so an old index is the one without the key. A pre-2.9.0 reader ignores the
key and opens a 2.9.0 index unchanged. `ss_apply_changes` reads what the host
names, as before, and does not write the key. Shown by `indexer.zig`'s tests
"S6-T23: an index built before the rule takes the newly readable files at its
next update" and "S6-T23 rework 1: a known name with a stray NUL or control
bytes stays indexed across an update of an older index", and by
`compat_s6t9_test.zig`.

**Going back to an engine before 2.9.0.** It opens a 2.9.0 index and answers
from it unchanged. But its own next update (`--update`, `"update": true`)
walks by its old rule: every file outside the 19 extensions that 2.9.0 read
(`README`, `.csv`, `.log`, …) leaves the index, counted only as `removed`, with
no other reason given. The files come back at the next update by a 2.9.0
engine. Shown on the judged folder: 24 of 270 files removed, then added again
(`docs/evidence/s6-t23/part2/answers-and-old-indexes.txt`).

### Deletion, including the last file

A path that was previously indexed but no longer appears in the walk is
tombstoned and counted under `removed`. This includes the case where the
folder's **last** indexable file is deleted, or the folder was empty to
begin with (no candidate files at all): both publish an empty generation (0
documents/terms/postings) instead of failing. Before S1-T4 this returned
`error.NoDocuments`, which meant a folder that lost its last file could never
be updated again — the empty generation is just as real and queryable as any
other, and a file re-added later publishes normally on top of it.

### A `MANIFEST` whose section is missing: self-heal (S2-T5)

If `MANIFEST` exists but a section it names is missing or unreadable (a lost
file, or a crash that left a `MANIFEST` without its sections), `--update` /
`ss_index_folder` with `"update": true` does **not** treat that as "no
previous index" while trusting `INDEX-STATE.json` (which would mark every file
unchanged and publish an empty generation). It discards the state, re-indexes
every file, publishes a full next generation, and the report JSON carries the
additive field `"recovered": "missing_section"` (absent otherwise). A phone
with no human to delete the directory heals itself on the next import.

### A missing `MANIFEST` with `INDEX-STATE.json` present (S2-T12)

With no `MANIFEST` there is no previous engine, so the state file's "every file
unchanged" has nothing to refer to. `INDEX-STATE.json` is **not loaded**: every
file is re-indexed, a full generation is published, and the report carries
`"recovered": "missing_manifest"`. Before this, such an update published an
empty generation with exit 0 (and pruned older complete generations when
`keep_generations` was set). A directory with no `MANIFEST` **and** no state
file is simply new, and reports no `recovered`. An update publishes zero
documents only when the folder holds zero indexable files (`"documents": 0`,
no `recovered`). The one exception is a double fault: if the folder is empty
**and** a recovery was needed (`MANIFEST` or a section lost), the report says
both, `"documents": 0` with `recovered`, because the lost `MANIFEST` or
section is still worth knowing about.

Values of `"recovered"` (the field is absent on an ordinary run):

| Value | Meaning | Cost |
| --- | --- | --- |
| `missing_section` | `MANIFEST` exists but a section it names is missing or unreadable | every file is read, chunked and hashed again: the cost of a full index, not of an update |
| `missing_manifest` | no `MANIFEST`, but `INDEX-STATE.json` exists | same full re-index; with `keep_generations`, older generations are pruned only after the new full generation is published |

A corrupt `MANIFEST` or a checksum-failing section still fails with its own
error and publishes nothing. Dart: `IndexFolderReport.recovered`
(`IndexRecovery`, with an `unknown` fallback) and `recoveredRaw`.

### Fails closed on analyzer mismatch

`--update`/`opts.update: true` refuses to run (`error.AnalyzerMismatch`) if
`out_dir` already holds a generation published with a different
`analyzer_id`: mixing `analyzer-v1` (ASCII) and `analyzer-v2` (Unicode)
tokens in one lexical index would silently produce incoherent scoring rather
than a clean error.

### What an update holds in memory (S6-T34)

The design is unchanged: a generation is written whole, so every section is
produced again on every update that publishes (S6-T56: one that changes nothing writes nothing), and the previous generation's files are read
whole into the write's memory. What changed is what is held at once. The
previous lexical section is no longer decoded into arrays and the merged index
no longer exists whole: the previous section is read term by term, its carried
postings are merged with the batch's and written into the encoded section as
they are merged, and the checks the whole-index validation made are made on
that walk (a damaged previous section is refused with the error it has always
had; two of the checks, that a term's frequency equals the length of its list
and that the lists are contiguous, hold by construction of the writer and are
not walked; a section older than `HYBLEX04` still takes the decoding path,
which stays in the code and is tested against the streamed one byte for byte).
The files written are identical to what the earlier path wrote.

Where the peak falls, by the footprint read at each stage boundary of the
twelfth slice (22,000 files, 2,000 added; `SEARCH_SIMPLI_APPLY_STAGES` marks
with a counter of the footprint added in a scratch build): the previous files
are read whole (the footprint goes from 65 to 157 MiB with the request and
decoded documents), the batch's tokens are built (224.6 MiB), then the merge
runs with its own buffers and the encoded section (high-water mark 318.5 MiB
at the end of the merge, 277 to 318 MiB), and when the merge returns its
buffers are given back (266.2 MiB). Only then are the new documents section
(313.5 MiB), the source, the profile and the state encoded: the highest mark of
the call, **326.5 MiB, is after the merge, at the state section**, where the
previous files (read whole, still held), the new sections and the batch are all
live. The merge's buffers and the new documents section are never live
together. The merge's own mark is 8 MiB lower, which is why giving the
previous lexical file back after the merge lowered the peak by 8 MiB only (326.4
to 318.5 MiB: the merge's mark): the file is dead after the merge, so the
late marks fall by its size, and the merge's own mark becomes the highest. Measured on macOS arm64, a Python process
calling the library (physical footprint): 2,000 small files onto 22,000 peak at
326.5 MiB (903.2 before). The peak grows by about 20 MiB per further slice of
2,000 small files on average (17.3 over slices 2 to 12, 21.5 over slices 13 to
24 of one run; before, 65 to 77), single slices by up to about 40, and was
577.7 MiB at 48,000 files. The peak of a fresh build (no previous section) was
brought down by S6-T36 (macOS arm64, a Python host, the figure
is the highest footprint over the footprint at the start of the call; words
of a 40,000-word vocabulary each followed by a number, so that nearly every
token is a new term, the worst case for an index): 10,000 small files
(19.1 MiB of text) 241 to 253 MiB (384 to 399 before); one 6 MiB file 76 to 86
MiB (130 to 151 before); one file just under 10 MiB 129 to 144 MiB (194 to 219
before); 2,000 files of 20 to 60 KB each (75.5 MiB of text in one call) 878 to
898 MiB (1,450 to 1,464 before); "before" is the library's runs on 0.13.4 and the
earlier runs on 0.13.3 (the same fresh-build code), and the
ranges hold every run taken (the builders', the validator's and the rework's). It still follows the size of everything handed in, at about 13 times
the text on that vocabulary (the text was 24.5 times before) and 8 times on
text with natural word frequencies: a host still bounds the text it hands to
one call. **S6-T37 changed the update** (macOS arm64, the twelfth slice of 2,000 files onto 22,000, the highest footprint over the footprint before the call, a Python host calling the library): the previous generation's documents, lexical, source and state files are mapped read-only for the write instead of read whole (`apply.mapOrRead`; a mapping the system refuses is read), they are released before the new generation is published, and the merge gives each of its three parts back as it copies it. The rise is 155 MiB (240 before) on term-heavy text, 129 (187) on text with natural word frequencies and 225 (403) on files of 20 to 60 KB; `searchd index --update` peaks at 205, 179 and 316 MiB where it peaked at 290, 237 and 493 (the same three corpora, twelve steps of a growing folder; one run). Every generation file is byte-identical to the one written before. The rise still grows with the index, about 3.1, 3.7 to 4.0 and 2.5 to 2.7 times the second slice's at the twelfth on the three series (four runs each; before: 3.8 to 4.2, 4.3 to 4.8 and 3.5 to 3.7), because the new generation's bytes are held whole before they are written and about 2.3 MiB per 1,000 files of per-file and per-document tables are built; a host that must not grow at all would need the sections carried in ranges and written as they are produced: not done. What would bring the
growth under 10 MiB a slice, and lower the late marks, is (also) writing the outputs as they are produced:
not done in S6-T37, and done for the two large sections in S6-T38 (next paragraph). Memory goes back when the write ends (S6-T33, S6-T34) and, for a
handle, when it is closed; an open handle maps its two large section files (S6-T35) and keeps the dictionary and posting lists encoded (S6-T48, 0.13.25): after an open 9.1 MiB at 24,000 small files of invented words with a number and 5.9 MiB at 24,000 files of Zipf-weighted words, where 0.13.24, which held them decoded, took 212.0 and 37.3 (a Mac, physical footprint).

**S6-T38 changed the update again** (the kernel's per-call footprint figure, `RLIMIT_FOOTPRINT_INTERVAL` reset before the call and `ri_interval_max_phys_footprint` read after it, less the footprint before the call; macOS arm64, the same calls as above; two runs each): an update over an existing generation writes the new generation's two large sections, the merged lexical section and the documents section, to **unlinked scratch files in the index folder** as they are produced and hands the publish (unchanged) a read-only mapping of each, instead of holding each whole in memory. The rise of the twelfth slice is 91.0 MiB (155.3 before) on term-heavy text, 72.0 (129.0) on text with natural word frequencies and 101.2 (225.4) on files of 20 to 60 KB, 41, 44 and 55 % lower; the twenty-fourth slice of the term-heavy series 139.3 MiB (305.0), 54 % lower. The twelfth slice's rise over the second's is 1.63, 1.98 and 1.04 times (2.79, 3.36 and 2.32 before), and the twenty-fourth's over the twelfth's 1.53 times on term-heavy text (1.96 before): the rise still grows with the index, and the aim of 1.5 (a rise that does not grow with the index) is **not reached on term-heavy text** (1.63 at the twelfth slice over the second, 1.53 at the twenty-fourth over the twelfth) **nor on text with natural word frequencies** (1.98); it is reached on files of 20 to 60 KB (1.04). **In 0.13.7 the folder needed room for these sections twice, for the length of the write, where 0.13.6 needed it once (0.13.8 ends that, below):** at the twelfth slice of the term-heavy series the write holds 92.2 MB of scratch (the lexical section 43.6 MB, written from its three parts of 4.4, 25.1 and 9.7 MB, which are given back as they are copied, and the documents section 48.6 MB) and the publish then writes the same sections under their own names, so the folder holds up to about 184 MB more than the previous generation for the length of the publish; at the twenty-fourth slice 183.3 MB of scratch (lexical 86.0 MB from parts of 8.8, 47.8 and 20.5 MB, documents 97.3 MB) and about 367 MB. For the larger-files series the scratch at the twelfth slice is about 190 MB (the lexical section 89.0 MB, the documents 100.9 MB). A scratch file has no name from the moment it is open, so a writer that is killed after that leaves none (what a kill between creation and unlink, or inside the publish, can leave is in [generation lifecycle](generation-lifecycle.md), "Names that belong to no generation"); if a scratch cannot be made, written (a full disk) or mapped, the write is done in memory as before and succeeds. **A scratch that was made holds its space through the publish**, so on a disk with less free space than the figures above the publish can fail with `NoSpaceLeft` where 0.13.6 succeeded; nothing is published, the previous generation is whole and the next write may succeed once space is freed; the write does not redo itself in memory after such a failure, and a host on a small disk checks the free space of the index folder before a large write. The scratch mappings are covered by the warning on files under a mapping in the lifecycle document: a read error of the storage on one ends the process. Every generation file is byte-identical to the one 0.13.6 wrote. All figures are the kernel's, on this one machine; none is estimated, and the source and profile sections (0.9 and 3.3 MiB at the twelfth slice of the term-heavy series) are not spilled.

**S6-T39 (package 0.13.8) ends the doubled space and the second write of the two sections**: each keeps a name of the shape `ss-tmp-<16 hex>.part` from its creation, is written once by the merge, and is the file the publish syncs and renames into place. The space the twelfth call needs is the new generation once: the figures are 97.5 MB at the twelfth call of 2,000 small files of the term-heavy series (the size of the generation the call writes; the validator measured 97.5 MB in two runs, the builder's sampler 92.2 MB in one run; 0.13.7: 189.7 MB), 69.9 MB on the natural series (builder's run and the reviewer's generation size; the validator measured 66.4 MB; 0.13.7: 134.5 MB) and 190.0 MB on the larger-files series (builder; the validator 190.2 MB, the reviewer's generation size 190.5 MB; 0.13.7: 379.9 MB); the bytes written to storage 136.7 MB (228.9) and 270.5 MB (460.5); every generation file is byte-identical; a kill can leave up to two such files, which the next write removes ([generation lifecycle](generation-lifecycle.md), "Names that belong to no generation").

### What this is not

- No delta segments, write-ahead log, background compaction, or query-time
  segment fan-out. Every generation still writes whole sections (one
  lexical, one source, one documents section); an unchanged file is not
  re-chunked or re-tokenized, and since S4-T11 its postings, positions,
  offsets and source record are carried into them, not rebuilt (above).
- No vector/embedding reuse of any kind — this path never produces vectors
  (`embedding_model_id` is always `"none"`). The Python path below is where
  embedding reuse lives.
- No filesystem watcher, debounce, or connector change feed — every run is
  triggered explicitly (`searchd index --update` / `ss_index_folder`).
- No query-reader leases. Superseded generation files stay on disk exactly as
  a full rebuild's do unless the caller opts in to `keep_generations: N`
  (S2-T5; `docs/generation-lifecycle.md`).
- Crash recovery between a linked immutable section and the manifest swap
  has been exercised with a real `SIGKILL` mid-publication run against this
  exact code path (`docs/tasks/S1-T3.md`'s Report), recovered cleanly by the
  existing scanner and `generation_alloc.nextFreeGeneration`; there is no
  automated crash-injection *test* for it, only that one manual run.

### Chunkers and retained source (S3-T1)

Since S3-T1 a generation records which chunker made every chunk
(`md-section-v1` for `.md`/`.markdown`, `line-window-v1` for the rest;
[`manifest-format-v2.md`](manifest-format-v2.md),
[`segment-format-v4.md`](segment-format-v4.md)) and keeps every indexed file's
original bytes in a source section ([`source-section-v1.md`](source-section-v1.md)).
An update therefore:

- re-chunks a file whose bytes are unchanged when the chunker its extension
  selects differs from the one that made its previous chunks (a generation
  written before S3-T1 chunked Markdown by line windows), and reports it under
  `changed`;
- retains the bytes it read for every file it keeps; a file it carries without
  reading (unreadable this run, or over the run's byte budget) keeps its bytes
  from the previous source section when they were there, and its records are
  re-pointed at the new section;
- treats a lost `source-N.hybsrc` like a lost document or lexical section:
  `recovered: "missing_section"` and a full re-index.

The Python reference records the same per-chunk fields (`section_path`,
`heading_line`, `chunker`) and adds the Markdown chunker to its `chunking`
contract, so an index saved before S3-T1 no longer matches it and an
incremental build from it is refused with "chunker contract does not match"
(a full build is needed once).

### Roots, host-fed changes and INDEX-STATE v2 (S3-T3)

Since S3-T3 every generation is written by one core function,
`apply.applyChanges` / `apply.applyBatch` (`zig/src/core/apply.zig`;
[implementation §5–§6](folder-knowledge-implementation.md)). A request names
roots (`root_id`, `label`, `kind` local/icloud/host, `required_labels`,
`retain_source`, and for a `local` root the absolute `path` its `file`
changes must lie under) and up to 10,000 changes: `add`/`change` with exactly
one of strict `content_base64` or a confined `file` (with its `sha256`),
`remove`, `move` (`moved_from`), `pending` (a file named before its bytes
arrive: no chunks, listed by name) and `remove_root`. The engine checks
`expect_generation` first (`"stale: generation is M"`), refuses a malformed
or over-cap request whole, applies the changes in array order per path
(`conflicts`), pairs equal-content removes and adds into moves (sorted by
path, `ambiguous_moves`), publishes one generation through the same atomic
path as before (documents, lexical and source sections bound by the
manifest, with the roots, pending, unchunked and skipped files in its
`meta`), then writes `INDEX-STATE.json`.

`index_folder` is now a walk that builds such a batch: one `local` root
`r-legacy` (whose records keep their bare relative paths, so ids and
citations are unchanged), one `change` per candidate file read through the
walked folder, every root file the walk no longer sees removed, a byte budget
that leaves files `budget_exhausted` instead of refusing, and no rename
detection (its report has no `moved`; a rename stays `removed` + `added`).
Every report field above is unchanged, and so is each outcome in the table:
an unchanged hash keeps the chunks, a too-large file is tombstoned, an
unreadable or left-over file keeps its previous chunks. A `--update` over an
index that also holds host roots leaves them untouched and reports on its own
root only; a full rebuild (`--update` absent) starts a fresh index.

*Dated line, 1 January 2027 ([S8-T85](tasks/S8-T85.md)):* that host roots are
left untouched holds over an index that can be read. Over a generation that
cannot be read the folder's update publishes the folder alone, and every other
root is gone ([the runs](vision/reviews/2027-01-01-pull-request-46-answered.md#an-index-with-other-roots-a-folders-update-drops-them)).
What it should do there is open ([VQ-464](vision/open-questions.md)).

`INDEX-STATE.json` is version 2: `state_version`, `generation`,
`analyzer_id`, the roots, and per file `root_id`, `path`, `size`, `mtime_ms`,
`sha256` (null when unknown), `status` (`indexed` or `pending`), `chunker`,
`chunks`, `moved_from` and the file's own `required_labels`. Version 1
(entries `{path, hash, size}`) still loads, as root `r-legacy`. The state is
trusted only when its generation equals `MANIFEST`'s; after a crash between
the publication and the state write the writer rebuilds the file table from
the generation (hashes from the retained source), so a retried batch still
reports unchanged files as `unchanged`.

What an update costs now: the previous generation is read once (each
section's checksum computed once), carried documents keep their postings,
ordinals and offsets without being re-tokenized (`buildPositionalMerged`
yields the same bytes as a fresh positional build), and only changed files
are chunked and analysed; the lexical and source sections are still
rewritten whole (NFR-12 allows it). Measured on the 10k corpus (S3-T3
Report): one changed file 163 ms (ReleaseFast) and 215 ms (ReleaseSmall);
a full index through `apply_changes` 0.33 s / 144 MB peak.

## The Python path: `search.py index --incremental-from`

Separate, older system for the Python vector/embedding pipeline — still
real and still runs (see the "Reuse unchanged extraction and vectors" example
in the former root README, now [docs/status-history.md](status-history.md)), but not the same code, and not what
`searchd`/`ss_index_folder` use.

```sh
python3 search.py index ./knowledge \
  --incremental-from .search/index.previous.json \
  --out .search/index.next.json

# 5 must be above the highest generation /srv/search has any trace of
# (its current one or higher); import-json refuses it otherwise
# (StaleGeneration, S6-T21) and changes nothing.
python3 export_zig.py .search/index.next.json --generation 5 --out /tmp/generation-5.json
cd zig
zig build run -- import-json /srv/search /tmp/generation-5.json
```

The export writes `"analyzer_id": "ascii-alnum-v1"` unless given
`--analyzer analyzer-v2` (contract 1.1.0), in which case `import-json`
tokenizes with the same Unicode analyzer as the native path above.

Python reuses extracted chunks and vectors for unchanged files (matched by
SHA-256 content hash, the same idea as the native path above but computed
and stored independently); Zig still constructs a complete document/vector
and lexical section and atomically publishes it as one new generation
through `import-json` (the Zig update path since 0.13.16 publishes nothing when nothing changed) — there is no equivalent of the native path's
`--update` at the Zig layer here, because this route always hands Zig a
complete interchange document.

Incremental reuse fails closed if root, chunker, vector mode, neural model
id, or dimensions differ from the previous index; older indexes without
source hashes require one fresh build before they can become an incremental
base. For every current file: read bytes and hash; if the hash matches,
reuse extracted chunks and vectors; if changed or new, re-chunk/tokenize/
vectorize; recalculate required access labels even for reused content; omit
paths no longer present. The build report distinguishes reused, changed,
added, deleted, stale, relabeled, and newly embedded work.

**Model-specific reuse behavior:**

- **No vectors:** unchanged extraction is reused.
- **Hash mechanics:** unchanged stored vectors are reused; changed chunks
  recalculate locally.
- **Neural:** only changed/new chunks are sent as one document batch. A
  no-change or ACL-only build makes zero document-embedding calls, although
  the current CLI still initializes the provider and runs compatibility
  probes.
- **PPMI:** extraction can be reused, but any corpus content
  addition/change/deletion retrains the complete model and recomputes every
  vector because vocabulary axes and weights are corpus-global. A no-change
  build reuses the exact prior model.

**Read failures and deletion safety (Python path only):** if an existing
file is still present but temporarily unreadable or invalid UTF-8, the
Python incremental builder retains its prior chunks and hash, marks it
`stale`, and records the error — the native path's `unreadable` outcome
above was modeled on this same policy. A path that is truly absent is
deleted from the next index.

**What remains unimplemented, Python side:** no filesystem watcher or
connector change feed; no WAL/delta segments/tombstone file/background
compaction; no ACL-only segment patch (relabeling still publishes a full
snapshot); no generation-aware incremental interchange stream; no
query-reader leases or safe obsolete-generation deletion; provider
initialization happens before incremental compatibility is established, so
a no-change CLI run still pays model startup/probe cost; no configurable
policy for stale unreadable files (fixed at "retain and mark stale").
