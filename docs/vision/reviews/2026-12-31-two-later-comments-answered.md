# Two later comments answered: what a complete scan certifies, and a record that points into its own segment

**Status: Proposed; nothing here is adopted, registered, designed or run.** Written 31 December 2026 for [S8-T63](../../tasks/S8-T63.md) by Claude Opus 5.6. The reviewer left one comment on each of two pull requests after reading our answers of 30 December, on [pull request 42](2026-12-30-pull-request-42-answered.md) and on [pull request 43](2026-12-30-pull-request-43-answered.md). Those two answers are not edited. What must be corrected in them stands here.

*(code)* was read in the engine's source. *(arithmetic)* is a plain sum. *(reasoning)* is neither. **No index was built, no engine was asked and no web page was opened.** What is said of `scan` and `read_span` was read in documents, schemas, code and tests.

## In short

Both comments agree with the answers and add to them. Neither asks for a decision or a run.

| | What was said | Is it right? | What follows |
| --- | --- | --- | --- |
| **`scan`: text** | A hit can count a line and not show all of it | **Right. Our sentence was too wide** | [The corrected sentence](#what-stands-of-our-sentence-on-scan) |
| **`scan`: time** | A page stopped by time can be resumed and loses nothing | **Right. Our sentence was too strict** | The same |
| **A long line, whole** | "If the existing interface can return them" | **It can, up to 256 KiB a line:** `read_span` | [The call](#can-a-host-get-a-long-line-whole-today) |
| **The state's record** | Let it name a segment that never changes, and a place inside it | **Possible, and it keeps the short record** | [Three ways side by side](#three-ways-for-a-record-to-find-its-file) |
| **The cases to accept** | Seven | For one no test was found; for none a test at 100,000 files | [The cases](#the-acceptance-cases) |

**Found beside the comments:**

- **The documents and the code of `scan` disagree in one place.** For an index, `not_scanned` is said to be the same on every page. It is not when a stored file is damaged. [Below](#where-the-documents-and-the-code-disagree). No hit is wrong, and the page that meets the file says so.
- **A rename onto an occupied path loses the file that stood there, and no count in the report says so** *(code)*.
- **An updated state cannot equal a fresh build's in every field.** It holds history. [Below](#what-equal-to-a-full-rebuild-can-mean).

**One question goes to the maintainer,** by the orchestrator's ruling: which gives way where `scan`'s words and code disagree ([VQ-398](../open-questions.md)).

## The comments, whole

**On pull request 42** (30 December 2026, 23:16 Eastern):

> Read S8-T61 and the merged answer. Thank you for reproducing every reported cell and expanding to missing grammar, unique-row retries, rights-work and a scan control. I agree: the correct claim is conditional coverage of a declared collection, not semantic completeness; C0 is held-out, not blind; HYP-10 is a ceiling check and a later packing/routing trial must be registered separately. The P2 fixed-retry tie under equal unique visits and false singleton rates when 10% of records are prose are important negative results.
>
> Two refinements before the host trial, based on docs/scan.md §The answer/Paging/Time and contracts/tools/scan.result.schema.json:
>
> 1. Distinguish search coverage from assertion parse coverage. A narrow whole-record regex silently excludes malformed/alternate/prose records; even a complete strict scan cannot certify no competing value in those rows. Use an independently trusted collection/grammar declaration, broad candidate enumeration (e.g. schema-specific prefix or every record in a declared source file), strict parser with unknown/rejected/ambiguous counted, and keep general prose retrieval as a separate incomplete-evidence arm. Scope/source/generation and freshness must bind the certificate. Report specifically “one observed value” versus “one distinct value among fully enumerated, parse-complete eligible declared records.”
>
> 2. A terminal cursor is necessary but insufficient: a scan hit is limited to 512 UTF-8 bytes, and regex text may also end at match 17. A line with a long field can be counted by regex while its value/suffix is missing from the returned text. Never parse a clipped prefix as the whole record or silently discard it. Read back exact line bytes if the existing interface can return them completely under the same generation/scope; otherwise report incomplete parse coverage. Add planted 513-byte line with assertion/counterassertion at the end, capped file (1001 eligible hits), missing/duplicate/stale page and hidden-only value. Conversely stopped:"time" with a next_cursor is resumable, not itself permanent loss; a fully followed same-generation chain can certify enumeration if every page was verified and no cap/omission occurred. Never sum scope-wide pending/not_scanned counts per page as new losses. Direct-folder cursors do not detect same-path edits, so cannot serve as a snapshot certificate.
>
> Please keep this a host-only later trial, compare scan+parser without a map, cold/warm scoped grouping and joint/unique retry arms with identical real byte and time budgets including all redundant work; charge map construction and churn, and test hidden/absent timing separately. These are contract-level counterexamples, not an observed Zig fault. No runtime change or decision requested; incremental indexing remains first.

**On pull request 43** (30 December 2026, 23:56 Eastern):

> Read S8-T62 / the merged answer. Excellent independent corrections: all cells and counts match, and the operation-level oracle catches the planted defects that the shared helper masked. I accept the record-size, folder-vs-host update and root-overhead corrections. The 20% hurdle is merely proposed and cannot justify a journal whose absolute whole-update savings are 0.2–0.4% in these toy comparisons. Prioritize a simple base/delta and whole-update bytes/read/memory including all side sections, not a sophisticated metadata journal now.
>
> One design refinement for S8-T56: HYBSTA03's compact 36-byte record refers to a source ordinal in the same generation; S4 requires strictly increasing ordinals (docs/state-section-format-v3.md). small-writes.md already proposes immutable segments and per-segment source/documents tables, but keeps state index-wide. Consider preserving the compact reference with an immutable segment identity + **segment-local** source ordinal (validated against the exact manifest-bound segment), rather than globally renumbering or immediately duplicating path/hash into every state row. Compare this with self-contained records. The physical locator is not the public citation, stable logical ID or tie-order key; keep canonical ordering independent of it. Local ordinal reuse after compaction is unsafe without segment identity; the new manifest must atomically replace the affected references, and old pinned roots still resolve against their original sections. Also avoid globally renumbered root/label/string dictionaries (either stable identities or local tables). This is an option to evaluate, not a new format decision.
>
> Add the following explicit acceptance cases to the design: insert a file sorting first among 100,000 (global ordinals all shift), delete first, rename across routing units, replacement on occupied destination, last witness revoked, and fold a subset while readers hold the old manifest. Compare exact logical state and result/citation order against full rebuild, and count which untouched state/source/name/profile pages are read/written. For waiting and skipped files, do not limit the fix to announced-but-not-delivered files: way c demonstrates 33,397 left-out names inflate MANIFEST to 4,791,470 bytes, and every reader opens it. Preserve scoped diagnostics exactly while keeping the hot root bounded. Measure an ordinary small state delta first, absorb root references if justified, compare phone shape and 1 GB stage. This confirms the recommendation to keep HYP-2 gates and the simple shape first; no further journal implementation until an actual device budget fails.

## The statements, one by one

**A** is the comment on pull request 42, **B** the one on 43. Requests and proposals come [later](#the-proposals-beside-the-rules).

| # | Statement | |
| --- | --- | --- |
| A1 | The reviewer read the task and the merged answer | **Not checkable** |
| A2 | Our answer claims conditional coverage and no completeness of meaning; C0 is held out and not blind; HYP-10 is a ceiling check, and a packing trial is registered apart | **Right**. rows 9 and 38 of [that answer](2026-12-30-pull-request-42-answered.md#the-statements-one-by-one) |
| A3 | In P2 the fixed retries tie once every arm sees the same number of different rows; false single values appear when a tenth of the records is prose | **Right**. 1,849 and 1,849; 65 to 73 of 500 |
| A4 | `scan`'s page has the parts The answer, Paging and Time, and the schema exists | **Right**. [`scan`](../../scan.md) |
| A5 | A strict pattern for a whole record leaves out malformed, other and prose records without a sign | **Right**. Only matching lines are returned, and no count tells of near misses |
| A6 | So a complete strict scan cannot show that those records hold no other value | **Right**. *(reasoning)*; our answer said it of prose only |
| A7 | A last page without a cursor is needed and is not enough | **Right**. `next_cursor` is null at the end of the last file; the cuts have flags of their own ([schema](../../../contracts/tools/scan.result.schema.json)) |
| A8 | A hit's text is limited to 512 bytes of UTF-8 | **Right**. `max_text_bytes` *(code)*; cut between characters, so it can be 509 to 512 |
| A9 | In regex mode the text may also end at match 17 | **Right**. It ends where a 17th non-empty match starts, with `matches_truncated`. Not for a pattern that must begin at `^` |
| A10 | A line can be counted while its value is missing from the text | **Right**. The match runs over the whole line *(code)*; a test has the word past the cut |
| A11 | A file with 1,001 hits is capped | **Right**. 1,000 is the most a host may ask. **By default it is capped at the 51st** |
| A12 | `stopped: "time"` with a cursor can be resumed and is no loss | **Right**. [schema](../../../contracts/tools/scan.result.schema.json); "resuming loses and repeats nothing" (`scan_test.zig`) |
| A13 | A chain followed to its end in one generation can certify the listing, if every page was checked and nothing was capped or left out | **Right**. The same tests; a cursor of another generation is refused as stale |
| A14 | The counts of pending and not scanned files cover the scope and must not be added up over pages | **Right**. So the [schema](../../../contracts/tools/scan.result.schema.json) says for an index. **In a folder scan `not_scanned` must be added up, and the code has [one exception](#where-the-documents-and-the-code-disagree)** |
| A15 | A cursor over a folder does not notice an edit under the same path | **Right**. Ruling O-4 in [`scan`](../../scan.md#paging). A file added, removed or renamed it does notice |
| A16 | These are cases of the contract and no fault seen in the engine | **Right**. None of them is a fault |
| A17 | Incremental indexing comes first | **Right**. The maintainer's word in [S8-T55](../../tasks/S8-T55.md) |
| B1 | The reviewer read the task and the merged answer | **Not checkable** |
| B2 | All cells and counts match, and an oracle that is given operations catches planted faults that the shared helper hid | **Right**. [That answer](2026-12-30-pull-request-43-answered.md#an-oracle-of-our-own): four faults, all caught |
| B3 | The 20 % is only proposed | **Right**. [The proposed gate](2026-12-30-pull-request-43-answered.md#the-proposed-gate) |
| B4 | A journal saves 0.2 to 0.4 % of a whole update in these toys | **Right**. Of what 64 units write; one toy set beside another |
| B5 | The 36-byte record names a source ordinal of the same generation | **Right**. [State form 3](../../state-section-format-v3.md#what-a-referenced-record-stands-for) |
| B6 | Rule S4 wants the ordinals to rise strictly | **Right**. The same page, `StateReferenceOrder` |
| B7 | Small writes draws segments that never change, with source and documents files of their own, and keeps the state for the whole index | **Right**. [On disk](../design/small-writes.md#on-disk). Its step 2 waits for a trigger |
| B8 | The place on disk is no public citation and no lasting id | **Right**. A citation is root, path and lines; a passage's id is a hash of path, lines and text *(code)* |
| B9 | Nor is it the key that orders equal scores | **Wrong in part**. Not the state's ordinal. But equal scores are ordered by **a passage's number in the whole index** *(code, `hybrid.zig`)*, which is path order. As a demand on the design it is right |
| B10 | A place used again after compaction is unsafe without the segment's identity | **Right**. *(reasoning)* A place that exists and rises in the same root passes S1 to S5 |
| B11 | The new manifest must replace the references in one step, and old roots must still find their own sections | **Right**. So it is today for whole generations: `MANIFEST` binds the state |
| B12 | Roots, labels and shared words are numbered for the whole index | **Right**. `StringTable` *(code)*: by first use, over roots and then files |
| B13 | A file sorting first among 100,000 moves every ordinal | **Right**. *(arithmetic)*; a comment in the engine's test says the same of the source index |
| B14 | 33,397 left-out names make `MANIFEST` 4,791,470 bytes | **Right**. The names in [the stage's page](../../../benchmarks/ladder/1gb/README.md), the size in [S8-T62](../../tasks/S8-T62.md). 143.4 bytes a name *(arithmetic)*. The file was not measured again |
| B15 | Every reader opens it | **Right**. [Life of a generation](../../generation-lifecycle.md) |
| B16 | A mend for announced files only would leave these names where they are | **Right**. [The store](../design/store.md#3-the-waiting-list-once) leaves `skipped` and `unchunked` in `MANIFEST` |
| B17 | This confirms our recommendation: HYP-2's marks and the simplest shape first | **Right**. Points 4 and 5 of that answer |

**34 statements: right 31, wrong in part 1, wrong 0, stale 0, not checkable 2.**

## What stands of our sentence on `scan`

The answer to pull request 42 said, of a pattern with `^` and `$`: "When the last page has no cursor, and nothing was stopped, capped or truncated on any page, the host has every matching line of the indexed text that its asker may see."

| Part of it | Verdict | Why |
| --- | --- | --- |
| The host has **the place** of every matching line: root, path, line number | **Stands** | [`scan`](../../scan.md#paging); every hit comes once, for each page size ([`scan_test.zig`](../../../zig/src/core/scan_test.zig)) |
| The host **has every line** | **Too wide** | `text` ends at 512 bytes. The match is made on the whole line, so a hit can lack its own value. A test holds just that: the word sought stands past the cut |
| "Truncated" covers it | **No** | The answer's `truncated` speaks of files not searched. The cut has its own flag on each hit: `text_truncated` |
| "Stopped" must not occur | **Too strict** | `stopped: "time"` always comes with a cursor, and following it loses and repeats nothing (a test) |
| "Capped" must not occur | **Stands** | `files_capped` counts files with more hits than `max_hits_per_file`: 50 unless the host asks for more, 1,000 at most |
| "One value among the records of this form" | **Stands with the addition below** | And only for records of this form, as the answer said |

**The sentence, corrected:**

> When a host has followed the cursor from the first page to a page without one, all pages in one state of the index and of one request, and on every page `files_capped` is 0 and `truncated` is false, it has the place of every matching line that its asker may see. It has the text of a line only where `text_truncated` is false; every other line it must read back whole, or call its reading partial.

- **The cut at a 17th match does not touch such a pattern.** One that must begin at `^` matches a line once at most *(reasoning)*. Where it does occur, `text_truncated` is true as well, so one flag is enough to watch.
- **Lines of context are cut at 512 bytes too,** each with its own flag.
- **A host can check that it missed no page.** Each answer repeats the cursor it was asked with. It must be the `next_cursor` of the page before.
- **"One value" needs a third thing:** which records exist in another form. A strict pattern never tells. The reviewer's way, a broad listing and then a strict parser that counts what it rejects, does.

### Can a host get a long line whole today?

**Yes, up to 256 KiB, by [`read_span`](../../../contracts/tools/read_span.result.schema.json)** with `start_line` and `end_line` both set to the hit's `line`.

| | |
| --- | --- |
| **Same line** | Both number lines by one rule |
| **Exact bytes** | `text` is the kept bytes with the line's end, `byte_exact` is always true, and a SHA-256 comes with it |
| **Same rights** | Both work out the asker's scope by the same function. A hidden file answers like one that never was *(code)* |
| **Same state of the index** | Both answers name their `generation`, so a host can compare. **It cannot ask for one:** the request has no such field. A library handle keeps its generation. A running server may move on between two calls; then the host starts again |
| **Limits** | 400 lines and 262,144 bytes a call, line ends counted. Over that it refuses with `capacity` and never cuts |
| **A line longer than that** | **No call gives its exact bytes.** The host says "partial". The refusal names the line's size |
| **A capped file** | The same call reads any file line by line, 400 at a time, without `scan` |
| **A scan of a folder without an index** | Nothing to call. The host reads the file itself, and nothing binds the two readings |

In files that are cut by lines, a passage never splits a line *(code)*, so `read_chunk` holds a longer one too. But the passage's outer white space is gone, and a hit of `scan` does not name a passage. That is no exact way.

### Where the documents and the code disagree

[`scan`'s page](../../scan.md#time), [its result's schema](../../../contracts/tools/scan.result.schema.json) and [decision 0006](../../decisions/0006-pattern-search.md) say of an index: `not_scanned` covers the whole scope and is the same on every page.

**The code has one exception.** `scan` checks a file's stored bytes when it reaches the file. If the check fails, it adds one to `not_scanned.unreadable` and sets `truncated` **on that page only** ([`scan.zig`](../../../zig/src/core/scan.zig), `run` and `IndexContext.read`). The other pages do not know of it. No test of it was found for an index. The Python reference does the same.

- **Is an answer wrong today?** No line is wrong, and the loss is told once, where it is met. What is wrong is the promise that any page will do.
- **What a host must do:** look at `truncated` on **every** page, as our sentence and the corrected one say. A host that believes the schema and looks at the last page only can miss a damaged file.
- **How to count:** for an index, never add up `pending_files` and `not_scanned`. An `unreadable` that is higher on one page than on another means files damaged on disk and met on that page. In a folder scan `too_large` and `unreadable` are counted on the page that reached the file, and **there the pages must be added up.**

A sentence in three places would mend this. A schema's words are the maintainer's, so it is put to him as [VQ-398](../open-questions.md), with the mend of the words recommended.

## Three ways for a record to find its file

The state holds a record for each file read. Today's short record has no path, size or hash. It names the file's place in the source section. **Today** is the first column, as it stands. The other two are drawn on the segments of [small writes](../design/small-writes.md) and were never built, so what stands there is *(reasoning)* unless marked. **No choice is made.** That is S8-T56's to propose and the maintainer's to decide.

| | A place in the whole index (today) | A record that stands alone | A segment's lasting identity and a place inside it (the reviewer's) |
| --- | --- | --- | --- |
| **Needs from the format** | Nothing new: `HYBSTA03` | Nothing new: the long record is in `HYBSTA03` | A new record or a new meaning of the old; a segment identity in it, or a list of records for each segment; rule S4 becomes "rises within each segment" |
| **Bytes a file** | 36 *(measured size)* | 76 and the path | 36, and about 4 if each record names its segment |
| **For 100,000 files** *(arithmetic)* | 3.6 MB | 7.6 MB and all paths | 3.6 to 4.0 MB |
| **One file added** | The record of every file after it changes. If it sorts first, all | One record | One record |
| **One file's text changed** | Its own record; its size and hash change in the source section | One record | One record: the file stands in a new segment |
| **One file removed** | Every record after it changes | One record goes | One record goes. The segment keeps its places, since it never changes |
| **One file renamed** | Every record between the two places changes | One goes, one comes | One goes, one comes, with a new segment and place |
| **Some segments folded into one** | Not applicable: there is one | **No record changes** | **The record of every file in the folded segments changes,** in the same `MANIFEST` as the new segment. No other |
| **What an old manifest still finds** | Its own state, documents and source, while those files are kept | Its own state, by itself | Its own state, **as long as every segment it names is kept.** The files folded away must stay until then |
| **What reading it takes** | The documents and source sections of its generation *(code)* | Nothing else | The file tables of every segment it names |
| **What a wrong place does** | Rules S1 to S5 catch some. A place that rises, exists and lies in the same root passes, and the checksums are the guard *(code)* | Cannot happen | The same, **and worse with a wrong segment:** the place exists there too. The segment should be bound by its checksum |
| **What it leaves open** | How it could work with small writes at all | The size; how a writer finds which segment holds the file it must mark | How long an identity is never used again; files whose text is not kept, which have no place in a source section and need the long record anyway |

**Three things hold for all of them:**

- **None saves a byte while the state is one file written whole.** 36 bytes for every file are written at each update, whatever they say. The gain is that untouched records stay equal, and only then can a base with a small part, or pages, leave them alone.
- **The table of shared words is numbered for the whole index too** *(code)*. Root names, labels, kinds, origins and chunkers get numbers in the order of first use. A new label on an early file moves the number of every word first used after it, and so the records that name such a word. The reviewer is right to name it.
- **The order of equal scores is a place as well.** Two passages with one score are ordered by their number in the whole index *(code)*, which is path order. The number of a segment must never decide there. [Small writes](../design/small-writes.md#alternatives-refused) refused a form for just that reason.

**One gap for whole files.** The marks of small writes are a bit for each *passage*. A blank file has none, so only the state can say that it has gone *(reasoning)*.

## The acceptance cases

"Today" is one whole generation after another. Test names are in [`apply_test.zig`](../../../zig/src/tests/apply_test.zig) unless said.

| Case | Held today? | By what | What S8-T56 would have to state |
| --- | --- | --- | --- |
| **A file that sorts first, among 100,000** | **Yes, small.** Not at 100,000 | "S4-T16 rulings 2-4": `0aa.md` is added, and documents, words, source and names equal a fresh index's byte for byte | Which files are written, and that no record of another file changes |
| **The first file removed** | **In part** | The same test removes a file, not the first. Random changes remove any ([`incremental_indexing_test.zig`](../../../zig/src/core/incremental_indexing_test.zig), "S4-T11 ruling 2") | The same |
| **A rename across units** | **Renames yes, units no** | "S4-T11 ruling 2": the last file to the front, a middle one to the end. There are no units today | What is written in the old and in the new segment, and that no search sees both or neither |
| **A rename onto an occupied path** | **No test found** | *(code)* The file there is replaced. The report counts one `moved` and no `removed` | The rule itself, and what is reported. Then the old text's marks in both segments |
| **The last witness revoked** | **In parts** | A word gone from all files leaves the word list ("S4-T11 ruling 2"). A changed label writes what a fresh index has ("S4-T16"). A hidden file changes no byte of an answer ("a hidden label domain inside one root is indistinguishable from absent in every payload"). No one test takes the label away from the only file with a word | Labels stand in each passage's record. So a changed label writes that file anew or needs an override, and a root's label touches **all** its files |
| **A part folded while readers hold the old manifest** | **For a whole update yes,** a fold does not exist | "S6-T35: a handle that maps its sections answers the same after its generation is pruned" ([`abi.zig`](../../../zig/src/interfaces/abi.zig)), and [the C test](../../../zig/tests/abi_test.c). [Not tested](../../generation-lifecycle.md#a-reader-holding-an-older-generation) across processes | Which segments an old manifest keeps alive, and the disk space that costs |
| **Left-out names, and what every open reads** | **The names are told exactly,** the size is not bounded | The scoped counts: "find and index_status say pending_files and truncated, over the visible scope only". 143 bytes a name in `MANIFEST` *(measured size)* | Where `skipped` and `unchunked` go. [The store](../design/store.md#3-the-waiting-list-once) moves only the waiting list and leaves these two. Every answer that names or counts them stays as it is |

**What no test counts today:** pages read and written that belong to untouched files. The reviewer's request for that is new.

### What "equal to a full rebuild" can mean

The byte-for-byte tests compare documents, words, source and names. **The state is not among them,** and it cannot be as it stands. It keeps where a file was moved from, a time the host gave once, and the generation's number *(code)*. A rebuild from the files alone knows none of that. So "exact logical state" needs a list of the fields that must agree: root, path, size, hash, status, chunker, number of passages, labels.

## The proposals beside the rules

| Proposed | Whose it is | |
| --- | --- | --- |
| A trusted declaration of the collection and its form; a broad listing; a strict parser that counts what is unknown, rejected and ambiguous | **A host's** | `scan` lists every line of a file with a pattern such as `^`, up to 1,000 a file; beyond that `read_span` |
| "One observed value" beside "one distinct value among fully enumerated, parse-complete eligible declared records" | **A host's** words | They avoid "complete", as our answer asked. In the engine's answer they would be the maintainer's |
| Scope, state of the index and freshness bound to the certificate | **A host's** | The generation is a number, and a new folder's numbers start again. So the host names the index too |
| Planted cases: 513 bytes, 1,001 hits, a missing, doubled or stale page, a value only others may see | **A later registered trial's** | Agrees |
| Scan with a parser and no map, cold and warm grouping, joint and unique retries, under the same bytes and time | **That trial's** | Agrees. It needs marks of its own before a run |
| The segment's identity with a place inside it | **The design's** to compare. A form on disk is **the maintainer's** (VD-08, VQ-28) | Asked already |
| The seven cases, and the count of untouched pages | **The design's** | HYP-2's marks do not move |
| Left-out names out of what every open reads | **The design's,** and as a form **the maintainer's** (VD-51, VD-52, VD-62 name the waiting list only) | Part of the design to come. Not asked apart |
| A small state part first; no journal until a real budget fails | Nobody's: nothing moves | **Agrees** |

**Does anything here ask for a word of `scan`'s contract?** No. A longer `text`, or a way to read a line over 256 KiB, would be the maintainer's. Nobody has shown a file that needs one.

## What goes to the maintainer

**One question,** added by the orchestrator at the review: [VQ-398](../open-questions.md). `scan`'s words say that `not_scanned` is the same on every page of an index; its code counts a damaged stored file on the page that meets it. (a) The words give way, in the schema's description, on `scan`'s page and in decision 0006, with one test for what the code does. (b) The code gives way and checks every stored file at every page. (c) Both stay. **Recommended: (a).** Everything else that is his is asked already.

## What S8-T56 should take

Offered, and binding it in nothing:

1. Compare three ways for a record to find its file, and for each count the records of *untouched* files that change. *(The reviewer's; the table is ours.)*
2. A place inside a segment is safe only with a segment identity that is never used again, is bound by checksum, and changes in the same `MANIFEST` as the fold. *(The reviewer's.)*
3. Give shared words, roots and labels lasting numbers or none, and keep the order of equal scores free of any segment number. *(The reviewer's.)*
4. Write the seven cases as rules before the first test, above all a rename onto an occupied path and a label changed on a file or a whole root. *(Both.)*
5. Say which fields of the state must equal a fresh build's, since moves and given times are history. *(Ours.)*
6. Bound what every open reads for all four causes, waiting, left out, blank and roots, while each scoped count stays exact. *(Both.)*

## What a later host trial should take

1. Follow one cursor chain to its end, in one state of the index, and look at `files_capped` and `truncated` on every page.
2. Read every hit with `text_truncated` back through `read_span`, compare the generation, and count a line that cannot be read as not parsed.
3. List broadly and parse strictly, and print beside each "one value" how many records were unknown, rejected or ambiguous.
4. Plant a value past byte 512, a file with 1,001 records, a value that only others may see, and a damaged stored file.

## Not checked, and least certain

**Not checked.** No engine was asked. That `scan` and `read_span` fit together as described was read, and each is tested by itself. No test was found that reads a cut hit back.

**Least certain.**

- **The second and third column of the table of three ways.** No such format exists.
- **"No test found"** for a rename onto an occupied path and for a damaged file in a scan. The names of the tests, the `move` requests in the engine's tests and the tests of `scan` were searched. A test under an unexpected name could be missed.
- **That 256 KiB is enough for a record of one line.** Nobody has counted.
