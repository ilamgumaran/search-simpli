# THE REPORT STANDS WITH CORRECTIONS: review of S6-T38's stop point, what a write holds and how long it takes (9 Dec 2026)

**What was reviewed.** Branch `task/S6-T38` at `5f3f83e6` (the task file only; nothing in the engine
changed), in the worktree `verify/S6-T38-review`. Read whole: [the task file](../tasks/S6-T38.md)
(rulings 1 to 8, the stop point, the Report); [S6-T37](../tasks/S6-T37.md)'s "Merge", its ruling 4
table of proposals and its ruling 5; `docs/process/ROLES.md`; `docs/generation-lifecycle.md`;
`exph.patch` and `exphb.patch` in full, `exphbf.patch` against `exphb.patch` (it adds a footprint line at
every stage mark and nothing else), `timers.patch`'s added lines; `dictbench.zig`; the builder's
`drive.py`, `lib2.py`, `common.py`, `cliseries.py`, `fpstages.py`, `cmpexp.py`. In the code:
`apply.zig` (`openPrevious`, `mergeStreamed` whole, the documents encode call in `buildGeneration`),
`lexical_segment.Stream` (`open`, `next`'s first checks, `finish`, `verify`, `rewind`),
`publication.publishWithProfileRecorded` and `writeAtomicFileRecorded`, `manifest.validateSnapshot`,
`snapshot_open.zig` (`OpenBlock`, `loadEngine`, `openScopedFrom`, `close`), `postings.TermEntry` and
`Posting`. Not read: the instrumentation patch (ruling 2), `source_v2`, `scope.Folder.build`.
macOS arm64, Zig 0.16.0, `SEARCH_SIMPLI_LIBRARY_PATH` unset, ReleaseFast. Written by the reviewer
(Opus 5.5).

**In short.** The figures the Report gives trace to its result files, and the files that
experiments write are byte-identical to `main`'s, as claimed. My own builds of `main` and `exphb`
give the same results. But the 5 ms sampler misses short peaks. Both experiments move the peak into a
short phase (the slice's own fresh lexical build), so the Report's rises for (h)+(b), and its slice 2
figures for every library, are too low. The kernel's own maximum (method under section 1) gives
**(h)+(b) removes 64 / 57 / 124 MiB at slice 12 and 166 at slice 24**, not 74 / 60 / 148 and 176
(R1). The recommendation puts (w), the change to the publish, first as "the precondition of both".
The experiments show it is not: both ran through the **unchanged** publish, which writes a section it
is given as a read-only mapping of a scratch file. Their measured gains and time costs are those of
that design, and (w) is only an optimisation that saves the second write (R2). On time, the Report
missed a lever that is measured here: `Stream.verify` does again exactly what the merge's own pass over
the previous section does. Skipping it takes **-59 ms (-11 %) at slice 12 and -93 ms (-11 %) at slice
24** off the term-heavy write, with identical files and an unchanged peak. It saves about nothing on
natural text (R4). The term-heavy series is the worst case. The consumer app's own figures resemble
the Zipf series, where the open holds 29.5 MiB and the verify costs 2 % (R3).

## 1. Are the measurements real and correctly read?

**Traced to the result files** (`<scratch>/results`, the builder's scratch). Each figure was read
from the JSON or stderr file by a script in my scratch. The baseline at slices 2, 12 and 24,
term-heavy (`r1-plain-small-1/2.json`): rise 50.5 / 50.6, 155.2 / 155.2, 304.9 / 304.9 MiB; write
276 / 256, 565 / 555, 836 / 851 ms. My refits give the lines: rise 27.33 + 6.099 and 28.07 + 6.078
MiB per 1,000 files (R² 0.996); write 263.2 + 12.633 and 226.8 + 14.241 ms (R² 0.991 / 0.982;
"13.4" is their mean). The open: 2.98 + 22.80 ms per million terms (R² 0.997) and -0.13 + 58.66 MiB
per million terms (R² 1.000); 421.2 MiB and 165.8 / 170.7 ms at slice 24 (7,180,004 terms, 48,000
documents). Timing medians over five runs (`r1-{plain,exph,exphb}-*-1..5.json`): 548 / 632 / 586 at
slice 12 and 836 / 942 / 957 at slice 24 (term-heavy); 262 / 265 / 276 (Zipf); 1,046 / 1,123 /
1,157 (larger files). All as written. The stage parts at slice 24 (`r1-timers-small-1.err`) are as the
second agent corrected them. The previous-generation pass is 142.7 ms (`open_previous` 134.8,
of which `lexical_decode` 108.1). The lexical build is 455.8 ms (fresh part 65.5, merge 348.2,
offsets 30.1). The publish is 45.9 ms (files written 33.8). The total is 822.6 ms.

**Byte identity**, recomputed from the stored `sha` fields: `plainH` against `instrH`, `exphH` and
`exphbH` gives 144 of 144 files equal (term-heavy, 24 slices × 6 files), 72 of 72 (Zipf) and 72 of 72
(larger files) for each of the three. `searchd`, `cli-main-*` against `cli-exphb-*`: 72 of 72 on each
corpus, every step `rc` 0. The sha fields cover the newest generation's five sections and `MANIFEST`
at every slice. **Confirmed.**

**What "the open holds" is.** In `lib2.py` it is the footprint with the handle open less the
footprint just before `ss_open`. The mapped sections are not in it. It is the decoded state: the
`OpenBlock` (`TermEntry` 40 bytes × terms, `Posting` 8 bytes × postings, documents, lengths) and the
arena's decoded term text. By the Report's arithmetic it is 274 + 84 MiB of dictionary (85 %), 55 of
postings (13 %) and 5.5 of documents. So mostly the dictionary, yes. It is what a handle holds
while it is open, not the open's own highest point, which was not measured (R8).

**`exph` 113.6 / 222.9 and `exphb` 83.8 / 79.5 / 128.9 / 129.2: why the two `exphb` runs differ.**
Under `main` and `exph` the highest point is the end of the build (`state_encode`, held until the
publish), and every 5 ms sample sees it. `exph`'s five runs at slice 12 are 113.6 to 113.7. Under
`exphb`, the fresh lexical build of the slice (`build_lexical.encode`, `exphbf`'s stage marks: 87
over the start at slice 12, 135 at 24) is the highest point, and it is a transient tens of
milliseconds long. Whether a 5 ms sampler lands on its top is chance. The builder's five `exphb` runs
at slice 12 are 83.8, 79.5, 79.5, 79.5, 87.2. On the larger files they are 75.8, 79.8, 76.9, 95.7 and
93.9. The Report shows runs 1 and 2 only. Slice 2 has the same problem on every library: its highest
point is inside the fresh build, and ruling 2's own instrumented table gives 55.6 there where ruling
1 gives 50.5.

**The rerun.** I built two detached worktrees at `f0ff5023` in `<review-scratch>`: `main`, and
`exphb.patch` applied (it applied cleanly). Each was built ReleaseFast with its own empty
`--cache-dir` and `--global-cache-dir`. I also built `exph` the same way to check 113.6 / 222.9. I
copied the builder's `drive.py`, `lib2.py` and `common.py`. `drive.py` and the generators are
unchanged. `lib2.py` gains one field, `kmax_rise_mib`. Before each call it resets the kernel's
interval maximum of the footprint (`proc_rlimit_control(pid, RLIMIT_FOOTPRINT_INTERVAL = 4,
RESET = 1)`). After the call it reads `ri_interval_max_phys_footprint` (`proc_pid_rusage`
`RUSAGE_INFO_V4`) less the level before. A probe in scratch shows the reset works. A 300 MiB
transient, touched and released, read back as an interval maximum of 308.2 MiB. After a reset the
maximum read 8.1, and a later 100 MiB transient read 108.1. `T38_SPILL=<review-scratch>/spill`.
`uptime` at the start was 4.41 3.85 3.10 and at the end of the runs 3.21 3.09 3.00 (1-minute load
2.8 to 4.5 over every run). `vm.swapusage`: total 38912 MB, used 37458 to 37498 MB, free 1414 to
1454 MB. The largest process was 1,368.5 MiB (a hashed 24-slice run of `main`), under 1.9 GB.

Term-heavy series, slice 12 (and 2, 24). "Sampler" is the builder's 5 ms figure; "kernel" is the
interval maximum. Each run is one library child.

| | Report (run 1 / run 2) | rerun, sampler | rerun, kernel |
| --- | --- | --- | --- |
| `main` slice 12 rise, MiB | 155.2 / 155.2 | 155.2, 155.3, 155.2 | 155.3, 155.3 |
| `main` slice 12 write, ms | 565 / 555 (median of five 548) | 536, 537, 540 | (same calls) |
| `exphb` slice 12 rise, MiB | 83.8 / 79.5 | 79.5, 80.5, 83.4 (hashed 88.0) | **91.1, 91.0** |
| `exphb` slice 12 write, ms | 586 (median of five) | 619, 579, 594 (hashed 586) | (same calls) |
| slice 2 rise, `main` / `exphb`, MiB | 50.5 / 44.3 | 50.6, 49.3 / 49.6, 44.5, 44.2 | **55.7 / 55.7** |
| `exph` slice 12 / 24 rise, MiB | 113.6 / 222.9 | 113.7 / 222.9 | 113.7 / 223.0 |
| `exphb` slice 24 rise, MiB | 128.9 / 129.2 | 132.6 | **139.3** |
| `main` slice 24 rise, MiB / write, ms | 304.9 / 836 | 304.9 / 944 (one run) | 305.0 |
| open at slice 12, `main`: ms / MiB held | 87.5 / 211.6 | 85.0, 86.9, 88.0 / 211.6, 211.7 | |
| sha256, `main` against `exphb`, 12 slices × 6 files | identical | **72 of 72 equal** | |

The same kernel measure on the other two series, at slices 2 and 12, one run each (`rv3`):

| kernel rise, MiB | `main` | `exph` | `exphb` |
| --- | --- | --- | --- |
| Zipf slice 2 / 12 | 38.4 / 129.0 | 36.3 / 113.6 | 36.3 / 72.0 |
| larger files slice 2 / 12 | 97.2 / 225.4 | 97.2 / 140.5 | 97.2 / 101.2 |

**What follows (R1).** The kernel figures change some of the Report's numbers. The removals at slice
12 are, for (h): 41.6 / 15.4 / 84.9 MiB (term-heavy / Zipf / larger files), which the Report has
right. For (h)+(b): **64.3 / 57.0 / 124.2** (-41 %, -44 %, -55 %), not 74 / 60 / 148. At slice 24,
(h)+(b) removes **165.7** (-54 %), not 176. (b)'s own part on top of (h) is 22.7 / 41.6 / 39.3 at
slice 12 and 83.7 at slice 24, not 32 / 45 / 60 and 94.

The ratios of ruling 5 (slice 12 over slice 2; slice 24 over slice 12) are these:

- `main`: 2.79 / 1.96 term-heavy, 3.36 Zipf, 2.32 larger files (the Report gives 3.07, 3.81 and 2.64).
- (h): 2.04 / 1.96, 3.13, 1.45.
- (h)+(b): **1.63 / 1.53, 1.98, 1.04** (the Report gives 1.83 / 1.58, 2.09, 0.97).

With (g)'s estimate (-14 and -35 MiB from `exphbf`'s stage marks) the term-heavy series would be
about 77 / 104 MiB, ratios about 1.4 / 1.35 (estimated). Zipf would be about 59, ratio about 1.6
(estimated). The direction of every conclusion is unchanged. The sizes are not, and the next task's
acceptance figures must be taken with the kernel's maximum, not a sampler.

## 2. What the experiments actually do

**`exph`** (`mergeStreamed` only, plus `t38_spill.zig`). The three part buffers become three files
(`dict.spill`, `coded.spill`, `pos.spill`) written through one 256 KiB buffer each. The section is
assembled into a fourth file, `lexical.out`: header first, then the lengths, then the three parts
read back through read-only mappings (each unmapped after its copy), then section 5. An XXH3 state
is fed as bytes go out, and the checksum is written last with an 8-byte positional write. The file
is mapped read-only and returned as `Streamed.encoded` (the slice is `@constCast`). The offsets walk
(`validateOneByteOffsets`) and then the **unchanged** publish read it through the mapping:
`validateSnapshot` checksums it, and `writeAtomicFileRecorded` writes it into the publish's own
temporary file, syncs and links it. The publish therefore re-reads the spilled section whole, but
through a clean file mapping, which is not footprint (the probe in the Report; and the removal equals
the merged output to 0.1 MiB in my kernel runs: 41.6 against 41.5, 82.0 against 82.0, 84.9 against
84.9). **The measured gain is the design's**, and what was measured is a design in its own right:
*spill to a scratch file and hand the publish a mapping*, with the publish unchanged.

**`exphb`** adds `segment_v5.encodeStreamed`. It is `encodeAlloc`'s refusal checks first, then the
header (checksum zero), the file table (built in memory) and the records, each **re-encoded** from
`documents.items` into one reusable block and written through the buffer, with the checksum patched
at offset 48. The Report says plainly that it does not range-copy. It is a fair stand-in for "the
documents section's bytes are never held whole", which is what lowers the peak. It is not a stand-in
for carrying ranges, whose memory gain is (g)'s and whose time gain is at most the documents' encode
(11 to 19 ms).

**What a real build must add, and how each moves the figures:**

- *Checksum while writing; header patched last*: already in both, and in the measured time.
- *Sync order*: the scratch files are never synced. With the publish unchanged none needs to be (the
  publish syncs its own copy), so the figures stand. Under (w) the builder's file is synced and the
  publish's second write goes. That saves about 15 ms (lexical) and 17 ms (documents) at slice 24
  on this Mac, by the "files written" timer pro rata (estimated).
- *Failure cleanup*: none. The files are overwritten by the next call, and the mappings are released
  only at the next call's merge (`releaseOutput`), so they outlive the call. A product must unmap
  before it returns (S6-T37's `anyMapped` checks) and remove its scratch files on every exit. Time:
  a few unlinks (not measured).
- *Location*: an environment variable outside the index (`T38_SPILL`). Without it the write fails.
  A product would put the files in the index folder (the one directory the engine knows is writable;
  no wider host duty) under fixed names held under `WRITER.LOCK`, so that the next writer overwrites
  what a killed one left. Deleting them is a new deletion, which the lifecycle document says the
  engine does not do unasked: a ruling.
- *A phone's storage*: the scratch files are written in addition to the generation. At slice 24
  term-heavy that is 86 MB of section, about 78 MB of parts and 97 MB of documents against a 194 MB
  generation. At slice 12 of Zipf it is about 16 + 11 + 49 MB against 70. So each write writes about
  twice the bytes until (w). Whether the system writes a file deleted within a second out to flash is
  not measured on any phone.
- *Clean file pages outside the footprint on iOS and Android*: assumed as for S6-T35 and S6-T37 (the
  same kernel family on iOS), and not measured.

## 3. The time side

**Where a late write goes** (term-heavy, slice 24, timers run 1, 822.6 ms): the lexical build is
455.8 (55 %): fresh 65.5, merge 348.2 and offsets 30.1. The previous-generation pass is 142.7
(17 %), of which `lexical_decode` is 108.1 (13 %). The documents built take 134.5 (16 %, mostly the
slice's own), the encode 25.7, the publish 45.9 (files written 33.8) and the prune 6.1. The second
agent's corrections are right. On the **Zipf series at slice 12** (253.4 ms) the shape is different:
documents built 104.4 (41 %, the slice's own, flat), merge and offsets 65.3, publish 26.7,
previous-generation pass 16.7 (verify 6.1, 2 %).

**What `lexical_decode` is.** `Stream.verify` is `while (next) {}; finish(); rewind()`. The merge
then calls `next` over every term of the same stream again, with the same checks. It is not "a
re-verification of what the checksum proved" (the Report's reason). It is a second identical pass,
there so that a malformed previous section is refused before the merge starts. **Measured here**
(`nover.patch`: the one call removed, so `finish` is not called either; five interleaved runs each,
loads 2.9 to 4.5):

| series | slice | `main` median (range), ms | without the verify, ms | change | files |
| --- | --- | --- | --- | --- | --- |
| term-heavy | 12 | 530 (518-542) | 471 (463-486) | -59 (-11.2 %) | 144 of 144 equal (24 slices) |
| term-heavy | 24 | 827 (811-940) | 733 (723-791) | -93 (-11.3 %) | |
| Zipf | 12 | 269 (257-295) | 266 (255-273) | -3 (-1.2 %, noise) | 72 of 72 equal |
| larger files (3 runs) | 12 | 1,036 (1,015-1,063) | 952 (945-960) | -83 (-8.1 %) | not hashed |

The kernel peaks are unchanged to 0.1 MiB. A real change would call `finish` after the merge. What
needs a ruling is which error a checksum-valid but malformed previous section gets, and when. Since
S4-T13 the reader already accepts that only a wrong writer makes such a section.

**What would lower a late write's time, in order of size:**

1. **A tiered index**: a write adds a small segment, and segments are merged later. This removes the
   merge, the verify and most of the publish from an ordinary write, leaving roughly the slice's own
   work (about 200 to 250 ms of the 823; estimated). Queries then read several segments, and a merge
   write costs what a write costs now or more, which must run off the thread that draws the screen.
   **This is a format and design change and the maintainer's decision.**
2. **A merge that copies unchanged runs** (the dictionary entries between two fresh insertions, the
   coded lists whose documents kept their order). It is bounded by renumbering: documents are numbered
   in path order, so every new path shifts the number of every later document and the first gap of
   each later list. In the term-heavy series (about one posting per term) almost every entry would
   still be rewritten. The gain is unknown. It needs a scratch experiment before a task (up to part of
   the merge's 348 ms).
3. **Dropping the duplicate verify**: -11 % measured above on term-heavy and larger files, about
   nothing on natural text. Size S.

The host's levers do not lower the time but take it off the screen's thread: the call run on a
background isolate, and opening once per scan instead of after every slice. Smaller slices cut only
the slice's own part (about 220 of 823 ms at slice 24), and the part that grows with the index is
paid again by every extra write.

**Is "the write's time grows with the index" inherent?** Yes, in a design that rewrites the whole
generation at every write: the bytes checksummed, copied and written grow with the index. What can
fall is the slope, not its existence. The parts that are pure byte work (the publish's validation and
write, 42 ms at slice 24 against 2 at slice 2) are about 0.9 ms per 1,000 files on this Mac's page
cache, against 13.4 for the whole write. The Mac's sync figures (1.8 ms for 194 MB of files;
directory syncs timed at 0.001 ms) say only that macOS's plain `fsync` costs little here. A phone's
flash, and Android's full-barrier `fsync`, are not measured (R9).

## 4. The open

**Is (o) the right design?** For a handle's memory on text with many distinct terms, yes. Holding
the dictionary front-coded in the mapping and searching it through a sparse index built at open in
one pass is the standard answer, and the Report's (o) is that. The alternatives:

- **(o) as written**: the sparse index is built at open (one pass: 40.5 ms in `dictbench` for 6.93
  million terms, 7.5 MiB). No format change. Lookups cost a binary search over the anchors plus up to
  31 front-coded entries.
- **A stored block index**: the open builds nothing and lookups cost the same. It is a format change
  and the maintainer's decision.
- **A compact decoded table**: entries of 12 to 16 bytes instead of 40, the text decoded as now. It
  would save about 160 to 200 MiB of the 421 at slice 24 (estimated) and keeps array iteration. It
  touches the same twenty files, so it is no cheaper to build.
- The postings (55 MiB at slice 24) can stay coded in the mapping only if every reader of
  `.postings` decodes per term. That cost grows with the term's document frequency and was not
  measured.

**Is `dictbench` a fair estimate?** For memory, yes: it is arithmetic of the same entry sizes, and
the open's total (421.2) is measured. For time, no:

- Its decode (A) takes 141 to 200 ms, longer than the engine's whole open (166 ms, which also
  checksums 183 MB and decodes 48,000 documents). So it cannot apportion the open, and the Report's
  "about 70 to 110 ms with (o)" has no sound basis. The open's own parts were not timed (R5).
- It measures exact lookups only, from a warm heap buffer, not from a cold mapping. The costs (o)
  could raise are the functions that walk every term: the prefix range, `fuzzy`, `fold`, `scope`'s
  statistics and the file-name checks. Each walk becomes a front-coded decode, about 40 ms per pass
  at 7 million terms in the stand-in, against an array walk. Neither cost was measured.
- An exact lookup is sub-microsecond to a few microseconds either way, and nothing for a query.

**Does it matter for the app?** On the Zipf series the open holds 29.5 MiB at 24,000 files (1.2 MiB
per 1,000 files, the documents table) and takes 19 ms. The open exceeds the write's rise only on
the term-heavy series. The app's reopen, 4 to 25 ms over twelve slices (the orchestrator's figure in
*Why*), matches Zipf's 2 to 19 ms, not term-heavy's 7 to 87 (R3). **The reopen's share of the app's
cost per write** is 25 of about 445 ms at the twelfth slice, about 6 % (from the app's figures). On
the engine's series it is 19 / (262 + 19) = 7 % on Zipf at slice 12, and 87 / (548 + 87) = 14 % at 12
and 166 / (836 + 166) = 17 % at 24 on term-heavy. The open's hold does not overlap the write's rise
(the app closes the handle around the write). It is, however, what the app holds while it answers
queries, so on term-rich text it is the app's resting memory, not a transient. One number from the
phone says which case the family is in: `ss_status`'s `terms` on the real library.

## 5. The recommendation

The Report recommends, for memory, (w) with (h), then (b), then (g); for time, nothing from the five,
and (o) for the open. **I agree with the order (h), (b), (g) on memory, and not with putting (w)
first.** (w) is the highest-risk change of the five: the publish is where "a reader sees the old
generation or the new, never a part" is made. The experiments got all of (h)'s and (b)'s memory gain
without it, through the unchanged publish, at a measured time cost of +3 to +15 % on term-heavy text,
+5 % on Zipf and -1 to +11 % on larger files (the builder's five-run medians of (h)+(b), slices 2 to 24). (w) would
recover the second write (about 30 ms at slice 24, estimated) at that risk. It belongs after the phone
shows the time matters and the bytes written matter. I also disagree that "none lowers the time": the
duplicate verify does, measured, though only on text with many distinct terms.

**Not knowing whether the phone closes the app for memory or for an unresponsive main thread.** The
cheapest lever for time is in the app, not the engine. The engine's write on natural text is about
250 ms at 22,000 files, 41 % of it the slice's own chunking. No engine task here halves that, and a
background isolate removes it from the screen's thread whatever its length (the app's code was not
read for this review). For memory, the one engine task with a large measured effect on the app-like
text is spill-and-map: -57 MiB of 129 at slice 12 on Zipf, about +5 % time. So I would build
**E1 first** and ask the app for the background call alongside it.

**The single measurement from the phone that would change this order** is the termination reason as
the phone records it: a JetsamEvent report naming the app at its memory limit, or a watchdog
(`0x8badf00d`) or hang report. Record it with the app's footprint at its highest point and whether
that point was during the write or just after the reopen. Watchdog: the app change first, E2 only if
the library is term-rich, and E1 waits. Jetsam during the write: E1. Jetsam after the reopen on a
term-rich library: (o)-class work first, preceded by timing the open's parts.

## 6. The Report as a document

- **Mislabelled or unsupported:**
  - (h)+(b)'s rises are measured but under-read (R1).
  - (o)'s open time "70 to 110 ms" is an estimate without a sound basis (R5).
  - "(w) is the precondition of both" is contradicted by the experiments themselves (R2).
  - The reason given for the verify's cost is not the reason (R4).
  - The publish's 6 % share and the sync figures are the Mac's (R9).
- **Against rulings 1 to 7:**
  - Ruling 1's "what the handle holds" is a held amount, not the open's highest point (R8).
  - Ruling 5 asks for the aim "to be turned into acceptance figures at the stop point". The Report
    gives expected figures but no proposed acceptance figures, and no measuring method that would
    make them reliable (R7).
  - Ruling 7: `dictbench`'s rerun has no load or swap line beside it (R10).
  - Rulings 2, 3, 4 and 6 are answered as asked (ruling 2 not rerun here).
- **"Not done, and why" is not complete.** It does not say:
  - that a 5 ms sampler misses the experiments' peaks;
  - that the experiments keep their scratch mappings past the call's return;
  - that no series was compared with the app's own figures;
  - that the open's highest point was not measured;
  - that the time levers in the merge were not looked at.

## Findings

- **R1 (High). The experiments' rises and every slice 2 rise are under-read by the 5 ms sampler.**
  The kernel's interval maximum gives (h)+(b) at slice 12: 91.0 / 72.0 / 101.2 MiB (term-heavy /
  Zipf / larger files), and 139.3 at slice 24. Slice 2 is 55.7 / 38.4 / 97.2 on every library. So
  (h)+(b) removes 64 / 57 / 124 and 166 MiB (-41 %, -44 %, -55 %, -54 %), not 74 / 60 / 148 and 176,
  and its ratios are 1.63 / 1.53 term-heavy, 1.98 Zipf and 1.04 larger files. `exph`'s and `main`'s
  figures stand to 0.1 MiB. The next task's acceptance must be measured with the kernel's maximum
  (`proc_rlimit_control(pid, 4, 1)` before the call, `ri_interval_max_phys_footprint` after).
- **R2 (High). (w) is not a precondition of (h) or (b).** Both experiments run through the unchanged
  publish (a scratch file handed over as a read-only mapping). The measured memory gains and time
  costs are those of that design, which leaves the publish and its atomicity exactly as they are. The
  Report's first task, "(w) with (h), L, risk high", should be "(h)+(b) as spill-and-map, M, the
  publish untouched". (w) is a later optimisation, about 30 ms at slice 24 and half the bytes written
  (estimated).
- **R3 (Medium). The series that drive the headline are the worst case, not the app's.** The app's
  figures in *Why* resemble the Zipf series: 3.5 MiB and 6.8 ms per 1,000 files, reopen 4 to 25 ms,
  against Zipf's 4.9 MiB, 6.0 ms and 2 to 19 ms, and term-heavy's 6.1, 13.4 and 7 to 87 (inferred
  from the orchestrator's figures; not measured in the app). On Zipf the open holds 29.5 MiB, the
  verify is 2 % and the slice's own chunking is 41 % of the write. (o)'s premise, that the open is
  above the write, holds on term-heavy text only.
- **R4 (Medium). A measured time lever was missed.** `lexical_decode` is a second identical pass of
  `Stream.next` over the previous section, not a re-check of the checksum. Skipping it saves 59 ms
  (-11 %) at slice 12 and 93 ms (-11 %) at 24 on term-heavy text, 83 ms (-8 %) at 12 on larger files,
  and nothing measurable on Zipf. Files are identical and the peak is unchanged (five interleaved runs
  each, three on larger files).
- **R5 (Medium). (o)'s time figures rest on a stand-in that cannot carry them.** `dictbench`'s
  decode is slower than the engine's whole open. Its lookups are exact matches from a warm heap. The
  walks over every term, and the on-demand postings, were not measured. Before (o) is ruled, time
  the open's parts in the engine and the query functions that walk the dictionary.
- **R6 (Low). (g)'s after-figures should be restated on R1's base**: about 77 / 104 MiB term-heavy
  (ratios about 1.4 / 1.35) and about 59 on Zipf (about 1.6), all estimated.
- **R7 (Low). Ruling 5's acceptance figures are not proposed**, nor is how to measure them.
- **R8 (Low). "Open holds" is a held amount, not the open's highest point**, which was not measured.
- **R9 (Low). The publish's share and its sync times are this Mac's.** Plain `fsync` here took 1.8 ms
  for 194 MB, and the directory-sync timer reads 0.001 ms. A phone's sync of the whole generation at
  every write, and the doubled bytes of spill-and-map, are not measured.
- **R10 (Low).** `dictbench`'s rerun has no load or swap line (ruling 7). The experiments keep their
  scratch mappings until the next call (a product must release them before returning). "Not done"
  is missing the items in section 6.

### For the ruling

Not an engine task, and cheaper than all of them: the app runs `ss_apply_changes` off the screen's
thread, opens once per scan, and records the termination reason, its peak footprint and `terms` on
the phone.

| order | engine task | figure it moves, and by how much | size | risk to the index's integrity | tests it must have |
| --- | --- | --- | --- | --- | --- |
| E1 | **(h) + (b documents) as spill-and-map**: the merge's parts, the merged section and the documents section written through a bounded writer (streaming XXH3, header patched last) to fixed-name scratch files in the index folder; the publish **unchanged**, given read-only mappings; scratch unmapped and removed on every exit; the source section's streaming with it | kernel rise at slice 12: -64 / -57 / -124 MiB (term-heavy / Zipf / larger files; -41 / -44 / -55 %); slice 24 -166 (-54 %). Measured with the builder's patches, kernel maximum, one run each. Write time +3 to +15 % / +5 % / -1 to +11 % (measured, the builder's five-run medians of `exphb`, slices 2 to 24). Bytes written about doubled until (w) | M | low to medium: the publish and its atomicity are untouched; a wrong streamed encoding is self-consistent, so byte identity is the guard; a kill leaves scratch files the next writer overwrites (deleting them needs a ruling) | byte identity against `encodeAlloc` and the in-memory merge over `apply_test`, `compat_*`, `write_mapping_test`'s sixteen combinations and the three series; a failing seam at each scratch step (create, write, positional write, map) leaving the previous generation whole and no scratch file; a refused mapping falling back to the in-memory path; a real killed writer, then a write that succeeds; buffer edges at 0 and ±1; no mapping left after the call; the memory test measured by the kernel's maximum; Debug and ReleaseFast |
| E2 | **The duplicate verify removed**: `finish` checked after the merge's own pass; the refusal for a malformed, checksum-valid previous section ruled | write -59 ms (-11 %) at slice 12, -93 ms (-11 %) at 24, term-heavy; -83 ms (-8 %) larger files; about 0 on Zipf (measured, scratch, 5 / 5 / 3 interleaved runs); peak unchanged; files identical | S | low: read side of the write, output unchanged for every valid previous section | the existing damaged-section write tests (same error, or the ruled one); a section that `finish` refuses; byte identity over the three series |
| E3 | **Chosen by the phone**: jetsam after the reopen on a term-rich library: (o), after timing the open's parts and the dictionary walks; jetsam in the write after E1: (g) and the per-file tables (i); watchdog: nothing more from the engine (a tiered index is a format change, the maintainer's) | (o): the handle's hold 421 to about 20 MiB at 48,000 term-heavy files (estimated); (g): about -14 / -35 MiB (estimated) | L to XL / L | (o) high, every query function; (g) high, `buildGeneration`'s central loop | (o): the timing rule of `ROLES.md` with the behaviour control; (g): as the Report lists |

### Not checked

- The instrumented attribution of ruling 2 was not rerun, and `instrumentation.patch` was not read.
- No Debug build, no Zig, ABI or Python suite was run (nothing in the engine changed).
- `searchd` was not rerun. Its byte identity and peaks are from the stored run files.
- Timing sets: I ran no five-run set of `main` against `exph` or `exphb`. My single runs agree with
  the builder's medians within its ranges. Only `nover`'s sets are mine.
- Larger files without the verify: not hashed. `nover` as a whole: no Debug run, and no damaged-input
  test.
- `dictbench` was not rerun.
- Whether any write test depends on the verify's errors being raised before the merge.
- `scope.Folder.build`, `fuzzy`, `fold` and the prefix range: what each would cost under (o).
- The app's code: whether the call runs on the main isolate.
- Anything on iOS, Android or Linux, including whether a deleted scratch file reaches flash.
- The open's own highest point.
