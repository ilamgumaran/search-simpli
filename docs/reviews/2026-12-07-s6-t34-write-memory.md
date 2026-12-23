# Review of S6-T34: what one write needs at its peak and what a library host keeps (7 Dec 2026)

**What was reviewed.** Branch `task/S6-T34` at `c0cf7609` against `main` at `1b403cf4`: the four
steps (`e5d9883c` scratch off `smp_allocator`, `63e52031` the handle on the page allocator,
`658d03da` the streamed merge, `8eea5852` the libraries) and `c0cf7609` (documents, Report).
Read whole: [the task file](../tasks/S6-T34.md) (rulings 1 to 20, the stop-point report, steps 1 to
4, "Final (head)", the follow-ups), `git diff origin/main..HEAD -- zig` (1,129 added lines), and
beyond the diff `zig/src/core/apply.zig` (`openPrevious`, `buildPositionalMerged`,
`buildPositionalFresh`, `mergeCarried`, `mergeStreamed`, `buildGeneration`, the publish order),
`zig/src/core/lexical_segment.zig` (`inspectV3`, `decodeWith`, `decodeV3`, `validateIndexMarked`,
`encodeV3AllocMarked`, `Stream`, `writeHeaderV4`, `sealV4`), `lexical_build.zig`,
`analyzer_v2.zig`, `interfaces/abi.zig`, `postings.decodeList`, `source.varintsEnd`,
[lexical-segment-format-v4.md](../lexical-segment-format-v4.md) and v3,
[incremental-indexing.md](../incremental-indexing.md), [generation-lifecycle.md](../generation-lifecycle.md),
[ROLES.md](../process/ROLES.md), `CONTRIBUTING.md`, and [S4-T13](../tasks/S4-T13.md) (ruling 2 and its
plants). Reviewed on macOS arm64 with Zig 0.16.0, `SEARCH_SIMPLI_LIBRARY_PATH` unset, in a worktree
of the head; plants and two scratch tests in a detached copy of the head, removed afterwards. Written
by the reviewer (Opus 5.5). The validator's measurements and byte comparison run separately and are
not repeated here.

## Result: PASS WITH FINDINGS

The streamed merge is the same function as the reference merge for every input it is given: I
found no input, by reading, on which `mergeStreamed` and `mergeCarried` followed by
`encodeV3AllocMarked` write different bytes or refuse differently (Q1), and a scratch test of the
shapes the branch's randomized test cannot produce (shared prefixes over the 255-byte cap, a term
frequency of 300, posting gaps of 100 documents, non-ASCII text, a 400-byte token, files of several
chunks, moves to earlier paths) found no difference in 15 rounds. Every check of the old
validation is still made before the generation is published, and the two that are not walked hold
for any previous section that passed `Stream.verify` (Q2). The reference path is reachable only
from tests (Q3). The five faults I planted in the streamed path each fail tests, including three
that write a well-formed but wrong section (Q6). Nothing in the change needs a capability document
or a contract version (Q8).

What is wrong is in the documents: the new section of `docs/incremental-indexing.md` says what is
held "at the peak, which is the merge" and names two things that are never live together, and the
builder's own figures put the head's peak after the merge (R1). The public header and the engine API
document still say every byte the library allocates comes from `malloc` (R2). The rest are small.

**Before the merge:** R1 (one paragraph of `docs/incremental-indexing.md`; no native rebuild).
**May follow:** R2 to R8.

## What was run

| Command | Outcome |
| --- | --- |
| `python3 -I scripts/check_layers.py` | OK: 49 files in layers, 83 files hold 710 tests, the public core API 116 names in 26 namespaces |
| `python3 -I scripts/check_requirements.py` | OK, exit 0 |
| `python3 -I scripts/check_no_home_paths.py` | exit 0, no output |
| `python3 -I scripts/check_test_counts.py --run` (Debug) | OK: 6 steps, 710 tests; core 318 pass, operations 9, interfaces 51, tests 322 (313 pass, 9 skip), fastmem 6, profile 4. Debug's testing allocator reported no leak |
| `zig build test-abi` (in `zig/`) | `abi_test: 26/26 checks passed` |
| Five plants, each alone, `zig build test` (Debug) in the scratch copy | each fails tests: table under Q6 |
| A counting wrapper over the page allocator in the write path (scratch) | Q7's table |
| Scratch test "the two paths agree on long shared prefixes, large tf, wide gaps, unicode, multi-chunk files and moves to earlier paths" | 3 seeds, 5 rounds each, 300 to 337 documents: no difference; the whole suite still passed beside it |

Not run (as briefed): the Python suite, the timing, the byte comparison of the validator.

## Q1. Is the streamed merge the same function as the old one, for every input?

**The old contract** (`mergeCarried`, `apply.zig:2315-2556`, then `encodeV3AllocMarked`,
`lexical_segment.zig:1499-1588`):

- *Document map.* `new_of_old[old]` is the new index of a carried document, `none` for a removed
  or replaced one; a document carried twice or out of range is `InvalidLexicalSection`
  (`apply.zig:2338-2355`). Fresh document *i* gets `new_of_fresh[i]`. Lengths are copied or the
  token count; the average is the same `f32` expression as the builder's (`apply.zig:2357`).
- *Fresh index.* `buildPositionalFresh` over the fresh documents only, in a scratch arena
  (`apply.zig:2361-2365`): terms deduplicated and sorted strictly by bytes, postings in document
  order, section 4 term-major.
- *Terms.* The previous and the fresh dictionaries are merged by `std.mem.order`
  (`apply.zig:2381-2387`): a term only in the batch is copied with its documents remapped
  (`2390-2403`); a previous term keeps the postings of carried documents, remapped, re-sorted by new
  index when a move changed their order (`2437-2450`; the keys are distinct because the map is
  injective, so the unstable sort has no equal keys), and for a term in both, merged with the fresh
  postings by new index (`2451-2473`; carried and fresh new indices are disjoint, so there is no
  tie). A term with no posting left is dropped (`2478-2479`). Positions are carried as the posting's
  own bytes, counted by `skipVarintsChecked` (ordinals are relative to their document, so they need
  no change); section 4 is the concatenation in output posting order. The "whole" fast path
  (`2411-2430`) copies the same bytes as one run.
- *End checks.* Both section-4 cursors at their ends (`2485`); section 5 walked with
  `offsetTableStarts` for every previous document (removed ones included) and copied per output
  document (`2489-2508`); a pairs-coded previous section is transcoded (`2509-2544`).
- *Encoding.* `validateIndexMarked`, then the term entries front-coded against the previous
  *written* term with the shared prefix capped at 255, df and coded length as varints, the coded
  list as `(gap << 1) | (tf == 1)` then tf, the header with `term_text_bytes` the sum of written
  term lengths, the checksum last.

**Where the streamed path does each** (`mergeStreamed`, `apply.zig:2693-2957`): the document map,
lengths and average are the same statements (`2700-2734`); the fresh index is the same call
(`2741`); the previous terms come from `Stream.next` (`lexical_segment.zig:1366-1403`), which
rebuilds each term from the front coding exactly as `decodeV3` does (`1225-1264`) and decodes its
list with the same `decodeList`; the term merge, the kept list, its sort and the interleave are the
same statements (`apply.zig:2778-2842`, against `2381-2475`); a term with no posting is not written
(`2843`); the entry is encoded with the encoder's own expressions, against the last written term
(`2843-2877` against `lexical_segment.zig:1523-1545`); the end checks are the same (`2881`,
`2887-2900`); section 5 is copied per output document straight into the section (`2933-2946`);
the header is `writeHeaderV4` (`lexical_segment.zig:1462-1482`), the same fields in the same order
as `encodeV3AllocMarked`'s v4 header, and `sealV4` the same checksum call.

**The cases asked about**, each by reading:

| case | old | streamed |
| --- | --- | --- |
| term only in the previous section | `order == .lt` branch, kept postings | same branch (`2798`) |
| term only in the batch | `.gt` branch | same (`2786-2797`) |
| term in both | `.eq`: kept and fresh interleaved | same, `shared` (`2801`, `2821-2842`) |
| every posting of a term dropped | skipped at `2479`; front coding continues from the last written term | not written (`2843`); `last_term` and `term_count` untouched, so the same |
| document replaced, same or different terms | old document `none`, new one fresh | same map |
| removals from the middle | `new_of_old` shifts every later index | same |
| moves (reorder) | `in_order` false, `pdq` by new index | same |
| last term | loop ends when both dictionaries are exhausted | `Stream.next` returns null at `term_count`; same loop condition |
| empty batch (all carried) | fresh index empty, merge copies | same |
| empty previous section | no carried document: fresh build | same (`buildPositionalMerged`, `2078`) |
| previous `HYBLEX01`/`02`/`03` | decoded, `mergeCarried`, transcode for pairs | same: the stream is opened only for `HYBLEX04` (`1422`) |
| `HYBLEX04` previous | decoded, `mergeCarried` | streamed |
| skip or block structures at the seam | none in the format ("No skip data, block maxima or per-block offsets", lexical-segment-format-v3.md) | none |
| equal keys | none: terms deduplicated on each side, documents distinct | none |

**Widths.** A term in more than 65,535 documents, more than 2^31 positions or a document number
over 2^24: no width changes at those values in either path (varints of `u32`, counts in `usize`).
Both refuse more than 2^31 - 1 documents (`CountOverflow`; `2955` and `lexical_segment.zig:1501`),
which also keeps `delta << 1` inside `u32`. One difference that cannot be reached: more than 2^32 - 1
distinct terms would be `CountOverflow` in the old path (`lexical_segment.zig:518`) and an `@intCast`
in `writeHeaderV4` (`1469`) in the new (R7). The coded length of one term is cast to `u32` in both.

**The manifest.** `has_positions = true` (`apply.zig:3707`) and `lexical_v4 = lexical_one_byte`
(`3715`) replace expressions that were always true: every index this function builds has positions
at one byte per token (`buildPositionalFresh`, `2219`; `mergeCarried`, `2553`).

**Conclusion.** I found no input on which the two differ. The argument rests on: `Stream.next`
reproducing `decodeV3`'s term text and lists (same code, and the branch's flip test,
`lexical_segment.zig:1815`, 5,370 re-sealed flips, compares them term by term); the merge loop being
the reference's statements; the encoder's expressions copied for the entry, list and header; and
the previous section's bytes being immutable between `verify` and the merge (they are the write
arena's copy, `readWhole`, `apply.zig:1334-1339`). No divergence was found by reading, so there was
none to confirm; the scratch test above exercised the shapes the branch's test cannot reach.

## Q2. Is every validation check still made, on every path, before anything is published?

Every refusal below is raised inside `buildGeneration` (`apply.zig:3618`) or `openPrevious`, both
before `publishLeasedKeepingWithProfile` (`apply.zig:1284`); nothing reaches the disk on a refusal.

| old check | where it is now |
| --- | --- |
| manifest size and checksum of the section | unchanged, `apply.zig:1397`, `1399` |
| `inspect`: magic, version, flags, lengths and their sum, checksum, bounds, average | unchanged, `1414` (`lexical_segment.zig:1128-1186`) |
| `decodeWith` capacities (terms, postings, lengths) | `apply.zig:1424-1426`, in `decodeV3`'s order |
| `decodeV3`: lengths section | `Stream.open`, `lexical_segment.zig:1321-1345` |
| `decodeV3`: per term shared, suffix, text bound, order, df, coded length, list | `Stream.next`, `1366-1403` (same order, same errors), run whole by `verify` at open (`1414-1418`, called at `apply.zig:1432`) |
| `decodeV3`: dictionary, text, lists consumed exactly | `Stream.finish`, `1406-1409` |
| counts against the manifest | `apply.zig:1448-1454` (the header's counts for a stream) |
| merge: ordinals counted, both section 4 cursors at their ends, section 5 walked to its end | unchanged code in `mergeStreamed` (`2795`, `2808`, `2881`, `2887-2889`) |
| `validateIndexMarked` counts and average | `2734`, `2955`; terms over `u32` not checked (R7, unreachable) |
| pass "dictionary": non-empty, neighbours strictly rising, duplicates | per written term, `2843-2852` |
| pass "term_ranges": ranges inside, df equal to range | by construction (below) |
| pass "postings": document in range, tf at least 1 | `TermWriter.posting`, `2661-2671` |
| pass "posting_order": documents strictly rising in a term | `2667` |
| pass "positions": tf well-formed ordinals, rising, below the length, section exact | `ordinalsValid` per posting (`2626`, called at `2664`) over exactly the bytes `skipVarintsChecked` delimited, so the concatenation is exact |
| pass "positions": section 5 one-byte rules over the new lengths | `validateOneByteOffsets` over the written section 5, `2953` |
| `!sorted` gives `UnsortedTerms` before the positions walk | `2954` (overrides a positions refusal, as the old order did) |
| encoder: more than 2^31 documents, strict order, contiguous non-empty ranges | `2955`; order checked at `2851`; ranges by construction |

The refusals are held per pass and the earliest pass's is raised (`Refusals.first`, `2581-2586`),
in the order `validateIndexMarked` would have returned them; `mergeCarried`'s own refusals are raised
at once, as before; the documents section's refusal still comes first because the lexical refusal is
raised after `segment_v5.encodeAlloc` (`3608`, `3618`), where `encodeV3AllocMarked` was.

**The two passes not walked, for adversarial input.** (a) *df equal to the range, ranges contiguous
and non-empty:* the entry's df is the length of the list just written and the list is written
immediately after the previous one; an empty list writes no entry. This does not depend on the
previous section at all. (b) *no descending or duplicate pair:* the output is a merge of two
strictly increasing sequences. The fresh one is strictly increasing by construction (hash-map dedup,
sort by `.lt`). The previous one is strictly increasing because `Stream.verify` proved it on these
bytes: below the cap the first `shared` bytes are copied from the previous term and the next byte
must rise; at `shared == previous.len` the term is the previous plus a non-empty suffix; at the cap
the whole terms are compared (`lexical_segment.zig:1384-1390`). A section that is well-formed by its
checksum but wrong in content (descending terms re-sealed) is refused there with `UnsortedTerms`,
exactly where `decodeV3` refused it; the old path never reached `validateIndexMarked` with such a
section either. The construction argument is right. Both checks are kept as code anyway (`2849-2852`).

**Refused before, accepted now, or the reverse.** None that I could find. The new path allocates
less from the counts (no term or posting arrays sized by the manifest, no term text block), so an
inconsistent header that made the old path fail with `OutOfMemory` now fails with the count error
after the walk: the same section is refused either way. The fixed buffers' bounds (`2750-2752`) hold
for every verified section (17 bytes is the largest entry without its suffix: a shared length of at
most 255 in 2 bytes and three `u32` varints; `term_text_bytes` and `posting_count` are verified equal
to the sums by `finish`), so `FixedBytes`' `InvalidLexicalSection` cannot fire on a valid previous
section. The branch's 600 random re-sealed flips through both paths agree (361 refused alike, 239
merged to the same bytes, `apply_test.zig:2666`).

## Q3. The reference path

`Options.decode_previous_lexical` (`apply.zig:151`) is set only by tests (`apply_test.zig:2503`,
`2653`, `2698`). It is not reachable from the C ABI or the command line: `ss_apply_changes` builds its
options with `ops.applyOptions`, which accepts eight named keys only
(`zig/src/ops/ops.zig:1502-1528`); no interface constructs `apply.Options` otherwise.

The engine falls back by the section's version, decided once in `openPrevious` (`apply.zig:1422`):
`HYBLEX04` is streamed; `HYBLEX01` (no positions: fresh build), `HYBLEX02` and `HYBLEX03` are decoded
and merged by `mergeCarried` (with the pairs-to-one-byte transcode). The fallback is exercised with
**real older sections**: the committed fixtures of 98c4a2b (`HYBLEX02`), 62324f9 and a534678 go
through `apply.applyChanges` in `compat_s6t8_test.zig` (from line 137, "the first update of each
older index ... a fresh index's sections"; 168, "through apply_changes equals a fresh index"),
`compat_s6t7_test.zig:118` and `compat_98c4a2b_test.zig:207`, and the `HYBLEX01` case in
`apply_test.zig:1177`. Those compare against a fresh index, not against the streamed path (which
cannot read them).

If the two paths disagreed, the reference is the one to believe only by seniority; the real oracle
is a fresh build of the same files, which the older tests use (`expectFreshParity`, S4-T11's 90
random rounds in `incremental_indexing_test.zig`, S4-T16's every-kind-of-update test), and which now
all run on the streamed path. In the field nothing detects a disagreement: one path runs per write,
and a wrong but well-formed section passes every reader's check (R8).

## Q4. Memory and lifetimes

- **The step-1 sites.** Every scratch block is freed by the allocator that made it:
  `buildPositionalFresh` (`2123`), `mergeCarried` (`2318`), `mergeStreamed` (`2695`, all by `defer`,
  the fresh index in an arena destroyed at return), `lexical_build.buildPositional`,
  `publishWithProfileRecorded`'s metadata arena, `publishSerialized`'s floor check. Nothing returned
  from them points into scratch: `mergeStreamed` copies section 4 and the dictionary into the output
  (`2927-2930`) before its buffers go back, and the output is the write allocator's. The tokenizer
  returns only `allocator` memory (`analyzer_v2.zig:190-197`).
- **The 32 KiB stack buffer** (`analyzer_v2.zig:151`). A token run longer than the buffer goes to the
  page allocator (`StackFallbackAllocator`: an array grown past it is copied to the fallback); there is
  no recursion, and no thread in `zig/src` is spawned with a stack size. Platform defaults (not
  measured on a device): an iOS secondary thread 512 KiB, an Android pthread about 1 MiB; 32 KiB is a
  sixteenth of the smaller. The engine's deepest frame chain on those threads was not measured, so
  "safe" rests on the margin, not on a figure (Not checked).
- **Error paths of the streamed merge.** A refusal halfway returns through `try`; every scratch buffer
  is freed by `defer`; the output is allocated after the last fallible step (`2917`) and is the write
  arena's (applyChanges' allocator "should be an arena", `apply.zig:738`); the previous files were read
  with `readWhole` and are not held open; the stream's two term buffers are freed by the `defer` in
  `applyParsed` (`831`), and on an error inside `openPrevious` by its `errdefer` (`1421`, `1429`). The
  copies of the `Stream` value (`1433`, `1468`, `848`) share buffers but only one is deinitialised.
- **The handle after step 2** (`abi.zig:75`, `136`, `167-178`). `ss_close(NULL)` is a no-op and a
  failed `ss_open` returns NULL, as before. A second `ss_close` on the same handle was undefined before
  and is now: before, `free` of a freed block, which macOS usually reports and aborts on; now
  `closeWith` reads the `Handle` from a page already unmapped, a fault, unless a later mapping (a write
  makes about 100, Q7) reused the address, in which case it unmaps whatever is there. Use after close:
  before, stale memory often read "fine"; now usually a fault. The Dart binding cannot do either (it
  checks `_closed` before `ss_close`, `search_simpli_base.dart:529-532`); a C host can (R6). Reads on
  a handle still allocate from the C allocator; the lazy first-use loads go to the page allocator,
  which is thread-safe as the C allocator was; the arena is as thread-unsafe as before.

No allocation outlives its arena and none is freed by the wrong allocator.

## Q5. Concurrency and durability

Unchanged. The write takes `WRITER.LOCK` before reading anything (`apply.zig:794`); a second writer
gets `WriterBusy`. The previous generation is read whole into the write's own memory
(`readWhole`, `1351-1362`), not through any reader's handle and not mapped; the streamed merge reads
that copy. Publication (temp files, fsync, the manifest last, then pruning) is the same call after
`buildGeneration` returns (`1284`), so no generation is pruned while it is being merged from, and a
reader's handle holds its own decoded copy (the ABI test "a handle opened before ss_apply_changes ...
after the write and the pruning" passes).

## Q6. The tests

**Plants** (one at a time in the scratch copy, `zig build test`, Debug):

| plant in `mergeStreamed` | tests that fail |
| --- | --- |
| NONE | 0 (710 pass, 9 skip) |
| 1. drop the last kept posting of every carried term not in the batch | 18: S4-T11's random rounds against a fresh index, S6-T7, S3-T3, S4-T11, S4-T13 (2a, 2d, 3a), S4-T14, S4-T16, both S6-T34 two-path and flip tests, ... |
| 2. a removed document's posting carried under its old number | 37 (1 interfaces, 4 core, 32 tests) |
| 3. no remap for the previous section's last document | 31, and 4 crashes in `interfaces` (a reader on the wrong index) |
| 4. the walk of the written section 5 removed (`2953`) | 4: the S6-T34 flip test and three S6-T8 tests of damaged carried v4 tables |
| 5. the per-posting ordinal check removed (`ordinalsValid`) | 3: S4-T13 ruling 2(b), and both S6-T34 damage tests |

Plants 1 and 3 write a well-formed section that is wrong; they are caught by the byte comparisons
against a fresh build (which predate this task) and by the two-path test.

**What the randomized two-path test cannot produce** (`apply_test.zig:2408-2504`): words from a
40-word vocabulary with a number under 500 and 4 to 40 words a file, so no shared prefix near the
255-byte cap, no tf above 40 and no ordinal at or above 128 (one-byte varints only in section 4), no
posting gap of 64 or more (two-byte coded varints), no section-5 escapes, no non-ASCII text, one chunk
a file (a change never replaces several documents), moves only to later paths (`mv/` sorts after
`d0/`..`d2/`), one root and no labels, no round that changes every file, and no large counts. It does
produce removals from the middle, unchanged rewrites, terms that vanish, terms in both sides, pending
entries and empty rounds. The scratch test of the Result covered the first eight of those gaps with no
difference (R5).

**The memory tests** (`tests/test_library_memory.py`): the slice bound is 230 MiB against 183.8 on
the head and 410.0 on `main` (a margin of 46 MiB, 25 %); the handle bound 64 MiB against 13.2 and
865.8. Both fail on `main`'s library and pass with a margin; the slice test's margin is the thinner
and was measured on one machine. The child reads `rusage_info_v4` correctly (field 7 is
`ri_phys_footprint`, field 28 `ri_lifetime_max_phys_footprint`). **The workflow step**
(`.github/workflows/native-package.yml`, under `set -euo pipefail`) does what it says: the count of
`^    def test_` lines is 8, `grep -qx "Ran 8 tests in .*"` is anchored, and `grep -qx 'OK'` fails on
`OK (skipped=N)` and `OK (expected failures=N)`; a file with no test would stop the step at `grep -c`.

## Q7. Linux, Android, iOS

Nothing in the new code depends on macOS: no page-size constant, no mapping, `std.heap.page_allocator`
and `stackFallback` are portable, and Zig reads the page size at run time on Linux (4 KiB x86, 16 KiB
on newer Android). On Linux a grown block can be moved by `mremap`; on macOS it is copied (the counts
below: 37 of 64 `remap` calls refused on macOS).

**Counted** with a wrapper over the page allocator in every write-path site (`apply.zig`,
`analyzer_v2.zig`, `publication.zig`), Debug, 2,000 new files of 1 to 3 KB a slice:

| write | page-allocator allocations | of them under 16 KiB | under 4 KiB | live at most | live at the end |
| --- | --- | --- | --- | --- | --- |
| slice 1 (onto nothing) | 82 | 14 | 12 | 12 | 0 |
| slice 2 (onto 2,000) | 100 | 27 | 17 | 20 | 0 |
| slice 3 (onto 4,000) | 98 | 23 | 17 | 20 | 0 |
| slice 4 (onto 6,000) | 100 | 22 | 16 | 20 | 0 |
| one changed file (onto 8,000) | 31 | 23 | 23 | 19 | 0 |

None comes from the tokenizer for these files (the 32 KiB buffer holds a 1 to 3 KB file's scratch).
At a 16 KiB page, the small ones cost at most 27 × 16 KiB = 0.4 MiB over a whole write and at most 20
pages live at once: nothing that shows beside a peak of hundreds of MiB, on any of the three page
sizes. What the count does not show: the fixed buffers' bounds reserve more address space than they
touch (`coded` is bounded at 10 bytes a posting, `2751`); untouched pages are not in the footprint, and
iOS's address-space limit at 100,000 files was not checked.

## Q8. Contract and documents

**No capability document and no `CONTRACTS_VERSION` change** are needed by `CONTRIBUTING.md` ("A fix
that keeps every contract, format and ABI as it is needs none"): no field of `contracts/`, no C ABI
function and no format changes, and by Q1 no byte the engine writes can differ for any input, the
manifest included. The handle's allocator is internal (`ss_free` is still `free` for every returned
string).

**The new section of `docs/incremental-indexing.md` and the changelog.** True: the design sentence,
the streamed read and write, the fallback for sections older than `HYBLEX04`, the figures (they are
the Report's), "an open handle holds the decoded index". Not true or not shown:

- "What is still held at the peak, which is the merge: the previous documents and lexical files
  (read whole), the batch's fresh tokens, the new documents section and the merge's buffers." The
  merge's buffers are freed when `mergeStreamed` returns and the documents section is encoded after it
  (`apply.zig:3597`, `3608`): they are never live together. And the builder's step 4 says giving the
  previous lexical file (38.1 MiB) back after the merge lowered the peak from 326.4 to 318.5 MiB: had
  the peak been at the merge, it would not have moved at all; it moved by 8 because the head's peak is
  *after* the merge and the merge is about 8 MiB below it. "Lowered the peak by 8 MiB only, because the
  peak is at the merge" draws the opposite conclusion. The same two sentences are in the task file's
  step 4 and follow-ups (R1).
- Changelog, "Every check the whole-index validation made is kept, as a walk": two of them hold by
  construction and are not walked (the task file says so; the changelog does not). "Reads pay nothing
  (0 of 181 ...)": measured on a 340 KB index only (R4).
- Task file, step 3: `decodeV3`, `mergeCarried`, `encodeV3AllocMarked`, `validateIndexMarked` "run ...
  for a build with no carried document": for a `HYBLEX04` previous section with no carried document,
  `decodeV3` and `mergeCarried` do not run (the stream verifies, the fresh build is encoded); for
  `HYBLEX01`, `mergeCarried` does not run.
- The comment in `openPrevious` (`apply.zig:1436-1446`) still says `encodeAllocMarked` validates the
  merged index whole before anything is published; for every `HYBLEX04` previous section it is now
  `mergeStreamed`'s walk (R3).

**Where a host sees "an open handle holds the decoded index, about 348 MiB at 24,000 small files".**
In the package's changelog (bold), `docs/zig-rpc-service.md`, `docs/mcp-server.md` and the new section
of `docs/incremental-indexing.md`. Not where a library host reads the API: `ss_open`'s comment in
`zig/include/search_simpli.h`, `docs/zig-engine-api.md`, or `SearchSimpli.open`'s Dart documentation
(R2).

## Q9. Checks

All pass: see "What was run".

## Findings

**R1 (Low; before the merge).** The new section of `docs/incremental-indexing.md` (ruling 17's
deliverable) explains what is held "at the peak, which is the merge" with two things that are never
live together, and the step-4 figures place the head's peak after the merge (Q8, first item). The
follow-up (reading the previous sections in windows) is planned from this paragraph, so the
explanation matters more than its length. Closed by rewriting the paragraph from the code order (the
merge's buffers are given back before the documents section is encoded) and the step-4 figures (the
head's peak is late in the call, about 8 MiB above the merge), or by saying the peak's moment was not
measured; the orchestrator corrects the same sentences in the task file. No native rebuild.

**R2 (Low; may follow).** `zig/include/search_simpli.h:22-24` and `docs/zig-engine-api.md:108` say
every byte the library allocates, a handle's internal buffers included, comes from the C allocator.
Since this task a handle's buffers come from the page allocator (since S6-T33 a write's too); and
neither says what an open handle holds. A host that budgets with `malloc` statistics undercounts.
Closed by rewriting both sentences (`ss_free` is `free` for returned strings; the handle and the
write use their own mappings, returned at `ss_close` and at the end of the call) and adding the
handle's size to `ss_open`'s comment and the Dart `open`. The header is in the native digest, so it
goes with the next native rebuild.

**R3 (Low; may follow).** Two comments in `apply.zig` describe the path that no longer runs for
`HYBLEX04`: `openPrevious` (`1436-1446`, "`encodeAllocMarked` validates the merged index whole") and
`buildPositionalMerged`'s doc (`2071-2075`). `mergeStreamed` assumes section 5 at one byte per token
(`2887`; `Merged.oneByte` returns true for a stream, `2113`) while `Stream` takes `HYBLEX03` too
(`lexical_segment.zig:1322`); only the caller's version test (`1422`) keeps a pairs-coded section
away. Closed by correcting the comments and refusing (or asserting) anything but `HYBLEX04` at the
top of `mergeStreamed`.

**R4 (Low; may follow).** The changelog's "every check ... is kept, as a walk" and "reads pay
nothing" are wider than what was shown (Q8). Closed by the two qualifiers at the next changelog entry.

**R5 (Low; may follow).** The two-path test cannot produce the shapes listed under Q6. My scratch
test covered them with no difference, but it is not in the branch. Closed by adding such rounds (long
shared prefixes over 255 bytes, a term repeated over 128 times in a file, a word in every hundredth
file, non-ASCII text, a small `max_chars` so files have several chunks, moves to earlier paths) to the
two-path test.

**R6 (Low; may follow).** A second `ss_close` or a use after close by a C host changed from a usual
`malloc` abort or a stale read to a fault, or, if the address was mapped again, to unmapping or
reading another block (Q4). Undefined before and after; the Dart binding cannot do it. Closed by one
sentence in `ss_close`'s comment (a handle is closed exactly once, and no call may use it after).

**R7 (Low; may follow).** More than 2^32 - 1 distinct terms is `CountOverflow` on the reference path
and an unchecked `@intCast` in `writeHeaderV4` (`lexical_segment.zig:1469`) on the streamed one.
Unreachable in practice. Closed by one check beside `apply.zig:2955`.

**R8 (Low; may follow).** In the field nothing would notice the streamed path writing a well-formed
but wrong section (Q3); the tests are the only guard, and they do catch the three plants of that kind.
A Debug-only cross-check (merge both ways and compare) in the engine's own test builds would keep the
reference honest as the code moves. Optional.

## Not checked

- The validator's measurements, byte comparison, timing and the Python suite (as briefed); the
  native libraries' bytes and the Dart package's tests.
- `check_test_counts.py --run` in ReleaseFast (Debug only, as briefed); the plants in ReleaseFast.
- GitHub's checks on the branch.
- Any run on Linux, Android or iOS; the engine's stack depth on a phone's threads; iOS's address-space
  limit against the fixed buffers' reservations at 100,000 files.
- The page-allocator count for one large file (the 6 MiB shape), where the tokenizer's scratch goes
  past its 32 KiB.
- A term in more than 65,535 documents, more than 2^31 positions or a document number over 2^24 at
  run time: by reading only.

## Second look (reviewer, 7 Dec 2026, at `d9cfc3d6`)

**May merge with follow-ups:** R8 (carried, named in the task's follow-ups) and S1 (one figure of
the Report to correct); neither touches the code or the bytes.

Read: "Rulings 21 to 30", "Rework 1", the validator's V1 to V6, and `git diff 57bcf36f..d9cfc3d6`
whole (the branch fast-forwarded from my review commit to `d9cfc3d6`). Not reread: the libraries'
bytes (only the stamp against the digest) and the byte comparison (the builder reran it).

1. **The code** (`apply.zig`). The guard is the first statement of `mergeStreamed` after reading
   the header (`if (header.version != lexical_segment.version_v4) return error.UnsupportedVersion`),
   before any allocation, so nothing can leak on that path; `UnsupportedVersion` is the reader's
   error for a version it does not take (`inspect`); it cannot fire on a section the caller admitted,
   since `openPrevious` opens a `Stream` only for `HYBLEX04`. The term count goes through
   `std.math.cast(u32, ...)` and returns `CountOverflow` before the output is allocated; it is raised
   at once rather than after the documents section, as the old validation did, which matters only in
   a case nobody can reach. Nothing else in the merge changed (the rest of the code diff is the two
   comments and the new test "S6-T34 rework 3", which hands the merge a `HYBLEX03` section directly).
   No byte written can differ from the head I reviewed: the guard passes every admitted section and
   the cast does not change a value that fits.
2. **The new two-path test** ("S6-T34 rework 5") reaches every shape I listed: prefixes of 280, 300
   and 330 bytes, a word 200 and another 131 times in one file, `widegap` 70 documents apart, a
   400-byte token with 200 blanks and tabs, four scripts, a 60-line file (two chunks at the default
   1,600 characters), a move to a path that sorts first, two roots and a label. Still missing, as
   expected: counts beyond 65,535 documents or 2^24. Its "every file changed" round carries nothing,
   so it runs the fresh build on both sides, not the streamed merge; harmless, and the other three
   rounds of each seed do merge. **Plant 1** (`if (!shared and kept.items.len > 1) kept.items.len
   -= 1;` before the interleave, scratch copy, Debug): **19 tests fail** (1 core, 18 tests), the new
   rework-5 test among them with the two-path random test and the flip test. **NONE**: the head
   passes all 712 (item 5).
3. **R1, where the peak is.** True now. The rewritten section of `docs/incremental-indexing.md` and
   the corrected step-4 paragraph agree with the code order (the merge's buffers are freed when
   `mergeStreamed` returns; the documents section is encoded after `buildPositionalMerged`) and with
   the builder's stage-boundary figures: 318.5 MiB at the end of the merge, 266.2 after it returns,
   the call's highest 326.5 at the state section; the 8 MiB of step 4 is now explained the right way
   round (the late marks fall by the file's size and the merge's mark becomes the highest). What
   each part weighs at that mark is said to be unknown, which is honest.
4. **The other sentences.** The header (`search_simpli.h`, the allocation paragraph and `ss_close`)
   and `docs/zig-engine-api.md`: returned strings from `malloc`, a handle's snapshot and a write's
   memory from the library's own pages, returned at `ss_close` and when the call returns (true for
   all three writing functions: each builds its arena over `write_allocator`, `abi.zig:530`, `591`,
   `815`), the 348 MiB an open handle holds, double close and use after close undefined and now
   usually a fault. The Dart `open` doc says the same. The `openPrevious` comment and
   `buildPositionalMerged`'s doc name both merges correctly. The changelog's 0.13.3 entry: the two
   checks held by construction are named (a term's frequency equals its list's length; the lists are
   contiguous); reads read "no cell failed ... not a proof that reads cost nothing"; 13 %; growth
   "about 20 on average ..., single slices by up to about 40", 577.7 MiB at 48,000 files; the
   large-file shape (1,819.5 MiB) with "a host bounds the text it hands to one call"; V3's two
   starts. The two server documents carry the same growth, large-file and double-close sentences.
   I found no sentence in the rework that claims more than was measured, except S1.
5. **Checks.** `check_layers.py` OK (83 files hold 712 tests); `check_requirements.py` OK;
   `check_no_home_paths.py` exit 0; `check_test_counts.py --run` (Debug) OK, 6 steps, **712 tests**
   (core 319, operations 9, interfaces 51, tests 323 with 9 skips, fastmem 6, profile 4), the
   rework-5 test printing "12 rounds of wide shapes in 3 seeds, 174 files compared, no difference";
   `source_digest.py` prints `902a0648…3da82b`, equal to `native/SOURCE-SHA256`.

| finding | status |
| --- | --- |
| R1 where the peak is | closed |
| R2 the header and API document's allocation sentences; what a handle holds | closed |
| R3 stale comments; the `HYBLEX04` guard | closed |
| R4 the changelog's two claims | closed |
| R5 the shapes the random test missed | closed |
| R6 double close and use after close | closed |
| R7 the term count cast | closed |
| R8 a Debug-only cross-check of the two merges | carried (task follow-ups) |

**S1 (Low; may follow).** "Rework 1" says the reviewer's first plant makes **87** tests fail (1 core,
86 tests). Rerun here on `d9cfc3d6` with the same line it quotes, `zig build test`, Debug: **19**
(1 core, 18 tests); 18 at `c0cf7609` in my first look. The conclusion stands (the new test fails), the
figure does not; closed by correcting it or saying how 87 was counted.

**Not checked in this look:** the rebuilt libraries' bytes and `check_native.sh`; the Dart package's
analyze and tests; the builder's stage-boundary measurement itself (read, not rerun); the twelve-slice
peak and time after the rework; GitHub's checks; any platform but macOS arm64.
