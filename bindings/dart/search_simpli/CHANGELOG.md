# Changelog

## 0.14.12 (S6-T94; contract 2.13.0 unchanged; patch: under `collapse` = `exact`, a copy whose small body score is lost beside its title part is left out again; no contract word, format or API change)

**What changes for a host.** With `collapse` = `exact` under `content`, a copy
whose small body score is lost beside its title part now leaves the page and is
named in the kept result's `also_in`. Before, such a copy stayed on the page as a
result of its own, with an empty `also_in`. No contract word changes.

**What it costs.** At 100,000 files a `both` question is slower than with 0.14.11:
+0.039 ms (+4.9 %) on common words and +0.056 ms (+2.8 %) on a whole question,
beside a control build that never runs the changed line, at +0.040 ms and
+0.071 ms. These are from one laptop-class host, on invented files. There is no
phone, Linux or Windows figure.

## 0.14.11 (S6-T91; contract 2.13.0 unchanged; patch: the fold and fuzzy groups' check for a passage in scope no longer decodes a whole list; no format or API change)

A `content` or `both` question with fold or fuzzy groups asks, for the words
it looks at, whether any passage the caller may see holds them. That check now
reads a word's list only up to the first such passage, where it decoded the
whole list. Under `both`, on an index whose dictionary is encoded, its answer is
also kept for the call, so the check of unmatched words does not read the list
again.

The figures below are from one laptop-class host, on invented files, beside
package 0.14.10, medians. There is no phone, Linux or Windows figure.

- **On an index of a million passages** (1 GB of text), whole questions go from
  22.95 to 16.85 ms in `both` (-26.6 %) and from 31.38 to 25.78 ms in `content`
  (-17.9 %). Under a path prefix of few files: -38.3 % and -9.9 %. Under a root
  that does not exist: -16.1 % and +0.5 %.
- **At 100,000 files** a whole `both` question in one folder is 15.5 % shorter,
  and a handle's first question 2 to 3 % shorter. A `both` question of common
  words under a root that does not exist is 4 to 6 % shorter. The other cells
  are within 3.5 % either way.
- **Memory.** The peak memory of the run on the million passages is 0.8 % higher
  (one run).
- **Answers.** No answer, score, warning or refusal changes on an index as it was
  published, or as damaged before the open: no difference in 30,000 calls on
  ordinary indexes and in 71,688 outcomes on damaged ones. The index files are
  unchanged, and so are contracts 2.13.0.
- **Where bytes change under an open handle, which a host must never do**
  (`docs/generation-lifecycle.md`). A later call may refuse where 0.14.10
  answered, answer where it refused, give another answer or another error (in
  the test, 83 of the 111,714 calls made after such a change, and 1,244 of
  112,575 with the cache of decoded lists cut to 8 KiB, so that lists are read
  from the file again).

## 0.14.10 (S6-T90; contract 2.13.0 unchanged; patch: a word's rarity is worked out once a question, and the check for a passage in scope no longer decodes a whole list; no format or API change)

Two changes to the work a `content`, `both` or `find` question does for each
word. The score formula's logarithm, which `content` and `find` took again for
every passage, is taken once a word. The check that a word has a passage the caller may see now
reads the word's list only up to the first such passage, where it decoded the
whole list.

The figures below are from one laptop-class host, on invented files, timing the
library call alone (`ReleaseFast`), beside package 0.14.9.

- **What is faster.** At 100,000 files, a `content` question of common words is
  25 to 30 % shorter (770 to 540 microseconds for a word in over a tenth of the
  files). On an index of a million passages (1 GB of text), whole questions are
  about 20 % shorter in `both` (6 to 24 % by question) and 16 to 32 % shorter in
  `content`. A `find` of common words is 2 to 3 % shorter.
- **What is not changed in time.** A handle's first question, `filename`
  questions, questions of rare words, and `both` questions where the lists they
  read fit the cache of decoded lists (at 100,000 files `both` did not change).
- **Memory.** The memory a handle holds does not rise.
- **Answers.** No answer, score, warning or refusal changes on an index as it was
  published, or as damaged before the open. The index files are unchanged, and so
  are contracts 2.13.0.
- **Where bytes change under an open handle, which a host must never do**
  (`docs/generation-lifecycle.md`). A later call may differ from 0.14.9 in any
  way (an answer where there was a refusal, a refusal where there was an answer,
  another answer, other words), for any caller, because the two packages read
  different lists again. With lists that all fit the cache of decoded lists, only
  refusals in other words were met.

## 0.14.9 (S6-T89; contract 2.13.0 unchanged; patch: a handle's first question no longer looks up most file-name words in the dictionary of the texts; no format or API change)

The first question of a handle that needs the map of the fold groups' keys
looked up every word of the file names and folders in the dictionary of the
texts before it made the map. It now works out the word's key first and looks
the word up only where the two differ. For an index that keeps no file-name text
of its own (record v6), the names it reads are also no longer compared with
themselves. No answer and no refusal changes, and the index files are written
byte for byte as before.

- **What is faster.** The first question of a freshly opened handle. The
  tester's figures: 100,000 invented files on a Mac (`ReleaseFast`, warm file
  cache, a fresh handle a sample, medians), for one who sees everything, beside
  the code before this change (package 0.14.6). Where the file names are not
  words of the texts: both fields 79 to 50 ms, content 57 to 28.5 ms, file name
  20.2 to 19.2 ms. Where they are: both fields 50 to 41.5 ms, content 36.4 to
  28.5 ms, file name 11.9 to 11.3 ms.
- **For one who sees only a part** the same work is gone from the first
  question. Beside package 0.14.8 (the tester's medians, 100,000 invented files,
  a fresh handle a sample, 14 samples a cell): the first content question 60.5
  to 32 ms where the file names are not words of the texts and 40 to 32 ms where
  they are; both fields 79.7 to 50.4 ms and 51 to 42 ms. For one who sees
  everything the figures beside 0.14.8 are the same as those above, beside
  0.14.6, within about 1 ms.
- **What does not change.** The same question asked again, the memory a handle
  holds, and every answer and refusal the tester compared, on damaged indexes
  and on bytes changed under an open handle too. An index of a record older than
  v6 keeps its comparison of the stored file-name text.

## 0.14.8 (S6-T88; contract 2.13.0 unchanged; patch: a question or `find` counts a term's documents when the term is first asked, not every term at the first call; no format or API change)

For a request that hides some document, the first question or `find` of a handle
used to build the whole statistics table, reading every list. It now makes the
table's groups from the records, counts each term from its own list when the term
is first asked, and keeps the count on the handle. The table is no larger than
before. On an index as it was published, or damaged when it is opened, no answer
and no refusal changes: 23,004 answers, 4,168 `status` and other calls over RPC
and 48,913 outcomes on damaged indexes are those of 0.14.7.

- **Who gains.** A caller who sees only a part, on a freshly opened handle. On a
  Mac (`ReleaseFast`, invented files, one in ten hidden, medians), at 15,000 and
  100,000 files: the first question 29.6 to 9.1 ms and 198 to 62 ms; the first
  `find` of words 51 to 30 ms and 339 to 203 ms; 50 questions in a row 46 to
  28 ms and 320 to 195 ms. The handle holds 1.6 instead of 2.1 MiB and 8.5
  instead of 11.3 MiB after the first question.
- **What moves: the first `status` after a question, once a handle.** 1.5 to
  14 ms and 6.0 to 91 ms, which is what a `status` alone costs. The second is as
  before. A `status` over a narrower scope (a root named, as RPC and MCP allow,
  or a label held) builds the whole table that once: 1.6 to 15 ms and 6.3 to
  95 ms, then as before.
- **What moves: the first `profile` or `folder_profile` after a question,** by one
  who sees a part, counts the other terms: `folder_profile` 34 to 48 ms and 209
  to 297 ms.
- **What moves: a later question of words not asked before** counts them then:
  0.27 to 0.29 ms and 2.22 to 2.31 ms; the tenth question 0.15 to 0.17 ms and
  1.68 to 1.78 ms. Common words cost more: the tester measured 5.22 to 6.21 ms
  for two very common words at 100,000 files, about 1.0 ms more, once a term.
- **Where a call would refuse.** An index on which a later walk is known to
  refuse is handled as before. A count that fails, by a changed list or a want
  of memory, is the call's refusal; before, a `find` went on with the count its
  table held, or with the dictionary's own where a count failed. Act on it as
  on those named at the end of the next point: on `SS_ERR_INTERNAL` or
  `SS_ERR_CORRUPT_SNAPSHOT`, close the handle and open again.
- **Where bytes change under an open handle, which a host must never do**
  (`docs/generation-lifecycle.md`). The handle reads its lists at other times
  than at 0.14.7, so a later call can differ from that of 0.14.7 in four ways:

  | A later call | When |
  |---|---|
  | answers where it refused | a question or a `find` of one who sees a part, where a list it does not ask is bad |
  | refuses where it answered | a `status` after a question, which now reads the lists; a question or a `find` over a term whose list the handle had cached and whose documents it had not counted when the bytes changed |
  | answers, but not the same | scores, from a term first asked after the change; a `status` with another count; a `profile` or `folder_profile` with its terms in another order |
  | refuses in other words | also with another code from `find`: `SS_ERR_CORRUPT_SNAPSHOT: InvalidPositions` where it was `SS_ERR_INTERNAL: InvalidPosting`, for example |

  A `profile` or `folder_profile` after a question refuses where it answered
  only for want of memory: it reads every list in both versions. An answer
  carries no sign that it differs. Do not tell `SS_ERR_INTERNAL` and
  `SS_ERR_CORRUPT_SNAPSHOT` apart here: on either, close the handle and open
  again. Act on other refusals by their code, as the header says.

## 0.14.7 (S6-T86; contract 2.13.0 unchanged; patch: `profile` and `folder_profile` build no statistics table for a request that hides nothing; no format or API change)

A request that may see every document now takes each term's document count from
the dictionary, as a question and `find` have since 0.14.4; before, `profile`
and `folder_profile` built the statistics table for every caller. On an index
as it was published, or damaged when it is opened, no answer and no refusal
changes: on invented indexes of several shapes, the repository's older-format
fixtures and 152 damaged indexes, 20,260 lines of responses and refusal texts
are byte for byte those of 0.14.6.

- **Where bytes change under an open handle, which a host must never do**
  (`docs/generation-lifecycle.md`). After a profile, later calls read the
  handle's lists at other times than at 0.14.6. So on a list, a dictionary entry
  or a label that changes under an open handle, 2,394 of the 598,143 lines of a
  test differed: some later calls refuse that answered (672 questions and 120
  `status` calls), some name another error or give other terms, scores or
  results, and one kind answers that refused (288 lines). That kind: after a
  `profile` or `folder_profile` whose roots are all allowed, and which itself
  refused on a changed list, a question that names fewer than all roots, by one
  who sees no file, on an index whose every file requires a label, answers with
  no result where it refused. No result is the right answer for that caller. It happens because a profile now leaves the
  label sets on the handle, so it also opens the case that 0.14.5 lists under
  "Not covered" (a question that names roots, by one who sees nothing).

- **Who gains.** A host that calls `ss_profile` or `ss_folder_profile` (also
  `profile` and `folder-profile` on the command line, RPC and MCP) on a freshly
  opened handle, by a caller who sees every document. On a Mac (`ReleaseFast`,
  invented files, medians), the first call: `folder_profile` 53 to 32 ms at
  15,000 files and about 340 to 210 ms at 100,000; `profile` 46 to 25 ms and
  about 310 to 180 ms. A second call, and a caller who sees only a part, are as
  before.
- **What moves, and to which call.** The table that such a profile left behind
  is no longer there for the next caller who sees only a part. That caller's
  first question then takes 29 ms instead of 8 at 15,000 files (194 instead of
  56 at 100,000), its first `find` 50 instead of 29 ms (332 instead of 190),
  its first `status` 13.5 instead of 1.4 ms (88 instead of 6); `roots` is as
  before. The table is built by that caller instead, once a handle, at about what
  the profile had saved (less for `status`).
- **One case moves for good.** A caller who sees no file at all builds no table,
  so after another caller's profile its repeated questions and `find`s no longer
  find one: 0.4 instead of 0.17 ms and 0.25 instead of 0.07 ms at 15,000 files,
  5.7 instead of 1.2 ms and 4.5 instead of 0.5 ms at 100,000, each call, and its
  first `status` 8 instead of 4 ms at 100,000, as on a handle never asked for a
  profile.
- **Tests.** One more, in `profile_service_test.zig`: 1,022 Zig tests (1,013
  passed, 9 skipped).

## 0.14.6 (S6-T84; contract 2.13.0 unchanged; patch: `scan` over an index does less before its clock starts; no answer, format or API change)

`scan` looks each file of its list up after the last one found, and sorts the
list only where it is out of order. No page, cursor, count, order or refusal
changes: responses on invented indexes, refusals among them, are byte for byte
those of 0.14.5: 14,824 of the builder's, and 319,664 of the tester's over both
source layouts.

- **Who gains.** A host that calls `scan` on an open handle over a large index,
  most where paths are long or the time budget is small. On a Mac
  (`ReleaseFast`, invented files, a second call by one who sees everything,
  medians of 9): paths of 40 bytes, 7.0 ms to 5.1 ms at 10,000 files and 75 ms
  to 51 ms at 100,000; of 255 bytes, 17 to 6 ms and 208 to 64 ms; paths shaped
  as folders and names, 6.9 to 5.5 ms and 77 to 62 ms; two roots, 7.4 to 5.4 ms
  and 76 to 60 ms. With a 1 ms budget at 100,000 files of 255-byte paths, the
  whole call goes from 163 ms to 18 ms. An index in the first source layout
  gains more: 40.2 to 8.4 ms where the second goes 33.6 to 8.4 (100,000 files
  of 40-byte paths, a 1 ms budget).
- **Where it helps less or not.** A file is still searched for where the one
  before it in the list is not before it in the index: where files the caller
  may not see lie between, and where the list's order is not the index's. Roots
  such as `a` and `a-b` put the list out of order, and files with no passage
  can put it so; it is then sorted as before, after one pass that finds that
  out. With every second file hidden from the caller, every file is searched for
  as before; a full scan of 100,000 files is still about 1 ms faster there (39.6
  to 38.5 ms). The shape that is slower is every second file hidden **and** the
  list out of order: 0.3 to 1.2 ms at 100,000 files and 0.1 ms at 10,000.
  `find` builds no such list and is unchanged.
- **Tests.** `zig/src/core/scan_list_test.zig`: both source layouts, lists in
  order and out of it, several roots, bare legacy paths beside others, appended
  files and files the section does not hold. 1,021 Zig tests (1,012 passed, 9
  skipped) in Debug and `ReleaseFast`, `test-abi` 30/30, 129 Dart, 2,116 Python
  (11 skipped).

## 0.14.5 (S6-T79; contract 2.13.0 unchanged; patch: two walks left out after an open; no answer, format or API change)

`ss_roots` no longer counts what it never wrote: the terms and postings of its
scope. A question or `ss_find` by a principal whose labels see no passage builds
no statistics table.

- **Who gains.** A host that asks for the roots as one who sees part of the
  index, then a question: the roots call reads no list. On a Mac, 15,000
  invented files, two in three labelled, that call goes from about 14 ms to
  under 1 ms before any table is built. And where every file requires a label,
  the first question of a caller who holds none, after one by a caller who sees
  everything, goes from about 20 ms to under 1 ms, once a handle. With no
  earlier call on the handle, the first question of one who sees nothing goes
  from about 27 ms to under 8 ms and its first `ss_find` from about 53 ms to
  about 34 ms, except where the limit under "Not covered" applies.
- **What is dearer.** Each later question of one who sees nothing is about 0.2
  to 0.3 ms dearer than at 0.14.4 on the 15,000 files, and a repeated `ss_find`
  about 0.2 ms: there is no table to read from. The extra is a pass over the
  passages and grows with them. From about the 84th to the 91st such question
  on one handle (about the 100th repeated `ss_find`) the handle has cost more
  than at 0.14.4. And a wait has moved. The table that the question of one who
  sees nothing built at 0.14.4 is now built by the next question or `ss_find`
  of a caller who sees a part of the index, or by the next `ss_folder_profile`
  of any caller. On 15,000 files, each with one of two labels, a question by a
  holder of one of them goes from about 0.2 ms to about 22 ms, or
  `ss_folder_profile` from about 16 to about 38 ms. The sums are equal: the
  wait is moved and not saved.
- **Not covered; these behave as at 0.14.4.** A scope that sees nothing by the
  roots it names; an index with a record that requires no label; records that
  require more than 64 different label sets; an index where a later walk
  refuses. And until a content question or `ss_find` whose roots are all
  allowed, or a content question with no `roots` option, has been asked on the
  handle: an `ss_find`, or a question that names roots, whose roots are not all
  allowed, because the caller lacks a root's own label or the call does not
  name every root. The first
  `ss_find` of one who sees nothing still walks the position lists, about 32 ms
  on the 15,000 files, as in every version. A status of the default scope
  between a question and a question by one who sees less still walks the lists,
  and that question builds the table after it, as at 0.14.4.

No refusal of an index that is damaged when it is opened is lost (on an index
where a later walk refuses, `ss_roots` counts as before and no table is left
out). Lists that change under an open handle, which a host must never allow
(`docs/generation-lifecycle.md`), are read by fewer calls: `ss_roots` no longer
reads them (except where a later walk refuses), and a question by one who sees
nothing reads only those of its own words. Such a call no longer refuses a
change in a list it does not read. The natives were made again.

Tests: the NFC timing test takes its whole measurement up to three times and
passes if one holds every bound; no bound moved. It is not shown to cure the
failure seen on a hosted runner, which could not be made here.

## 0.14.4 (S6-T78; contract 2.13.0 unchanged; patch: the work of the first calls after an open; no answer, format or API change)

**The calls right after `ss_open` read the lists less often.** Four changes:

- `ss_status` and `ss_roots` over a scope that sees no passage (the scope with no
  root and no label, where every file requires a label) read no list. A host
  that asks for status right after it opens such an index gains.
- The terms and postings of the scope with no root and no label are counted once
  a handle; later `ss_status` and `ss_roots` calls of that scope read the kept
  numbers. A host that polls status gains. The kept counts are those of the
  generation the handle opened. A first `ss_status` or `ss_roots` on a handle
  where another call is making a first load does not wait for it: it keeps no
  counts and costs what it did.
- Where one root has more than 64 label sets, a status after a question counts
  its passages the way a status before a question does.
- A content query or `ss_find` of a request that may see every document builds no
  statistics table. It gains on its first question and its first find; also on an
  index where no file requires a label, there its first find. Where the records
  require more than 64 different label sets, the table is built as before.

The last of these has costs. On a handle that serves a principal who sees
everything and then one who sees less, the second pays for the table when it
first asks; the two together pay what they paid before. And after requests only
by principals who see everything, an `ss_status` or `ss_roots` call over a partly
hidden scope walks the lists as it does before any question, until something
builds the table. A folder profile (`ss_folder_profile`, `folder_profile`)
builds the table for every caller, so after a question by one who sees
everything its first call pays for the table; the two together pay what they
paid before. And with exactly 64 label sets, the first question of one who sees
less costs about 2 ms more, once a handle (26.04 to 27.75 ms on 15,000 files).

No refusal of a damaged index is lost: `ss_open` notes a term that is not UTF-8,
which the later walks refuse and the open accepts, and on such an index no walk
and no table is left out. The natives were made again.

## 0.14.3 (S6-T74, S9-T21; contract 2.13.0 unchanged; patch: the number `ss_import_json` returns for a payload it cannot take; no API change)

**A malformed import is an invalid argument, as `search_simpli.h` says.**
`ss_import_json` now answers -1 (`SS_ERR_INVALID_ARGUMENT`) where the caller's
JSON or metadata cannot be read or is not of the interchange's shape. Sixteen
errors answer -1 that did not. Thirteen answered -7 (`SS_ERR_INTERNAL`):
`SyntaxError`, `UnexpectedEndOfInput`, `UnexpectedToken`, `MissingField`,
`UnknownField`, `DuplicateField`, `InvalidCharacter`, `InvalidNumber`,
`Overflow`, `InvalidUtf8`, `UnsupportedFilenamePolicy`, `InvalidFilenamePath` and
`InconsistentLabels`. Three answered -3 (`SS_ERR_CORRUPT_SNAPSHOT`), so a C
caller that read -3 after an import now reads -1: `GenerationZero`,
`InvalidCitation` and `InvalidIdentifier`. The words of `ss_last_error` are
unchanged, and so is every other door: Dart drops the number, the command line
and the servers do not use it. A failed write still answers what it did.

Two sentences of documentation were made true to the code as it is:
`search_simpli.h` on the four folder members, which `ss_query` does send under
`search_field` `filename` and `both`; `docs/zig-rpc-service.md` on when a bad
`query_vector` is refused. The engine's tests now run the specification's vectors
for three kinds (`number`, `contribution`, `cut`), which changes no byte of an
answer. The natives were made again.

## 0.14.2 (S6-T72; contract 2.13.0 unchanged; patch: a change to tests and test builds only; no API change)

**Nothing a released build does changes.** No answer, format, contract, option,
default or timing of a released build moves. Four tests of the engine asked the
system whether the ranges of a write's scratch files were still mapped, long
after some of them were given back, when a later mapping may have had their
addresses; such a test could fail with the engine right. Test builds now count the
living scratch mappings instead, and every scratch range is unmapped through one
function, which in a released build is the same unmap as before. The tests no
longer ask the system whether a range is gone: an unmap that is counted and not
made would not be seen by them. The natives were
rebuilt, because the source they are built from changed, and came out byte for
byte those of 0.14.1; only the source stamp moved.

## 0.14.1 (S6-T69; contract 2.13.0 unchanged; patch: where some file or root requires a label, `ss_status` before the first scored query is 1.6 to 4.6 times as long in 0.14.0 as it is now, on a Mac; no API change)

**Had back, for an index with required labels.** `ss_status` and `ss_roots`
count only what their scope sees (with nothing given: every root, no label).
Where it hides something and no scored query has run
on the handle, the count is made by walking the whole dictionary, on every call. Since 0.13.25 that walk decoded each posting list
and was 1.4 to 2.4 times as long as in 0.13.24 (six indexes with a label on one
file in ten, up to 25.8 ms at 24,000 files, on a Mac). **0.13.25's entry did not
say this.** The walk now decodes one posting at a time against one bit for each
passage, with every check it made before, and keeps nothing after the call.
No answer, format, option or default changes.

The first `ss_status` of a handle, medians in ms, 0.13.24 / 0.14.0 / 0.14.1, on
a Mac (not a phone), invented text:

| files | label on one in ten, ASCII | one in ten, Tamil | every file, ASCII | every file, Tamil |
|---|---|---|---|---|
| 1,700 | 0.86 / 1.69 / 0.97 | 0.58 / 1.44 / 0.90 | 1.35 / 2.20 / 0.93 | 0.93 / 1.74 / 0.88 |
| 15,000 | 9.45 / 16.48 / 8.50 | 5.31 / 8.44 / 4.35 | 17.97 / 23.72 / 8.04 | 10.65 / 13.70 / 4.11 |
| 24,000 | 16.60 / 26.09 / 13.17 | 7.80 / 13.09 / 6.47 | 40.16 / 41.82 / 12.76 | 23.84 / 29.56 / 6.43 |

So it is no longer than in 0.13.24 in ten of the twelve cells; at 1,700 files with
a label on one in ten it is still 0.11 and 0.32 ms longer. The first scored query
is as it was in 0.14.0.

**Two cases the figures above do not cover** (the tester's figures, a Mac, 15,000
files):

- **A call that names roots** (`ss_roots` with `roots`, `index_status` with
  `roots`) hides the other roots, so it takes the walk with no label anywhere.
  It is faster than in 0.14.0 and still slower than in 0.13.24: `ss_roots` with
  one of two unlabelled roots named, second call, 2.85 / 10.60 / 7.93 ms
  (0.13.24 / 0.14.0 / 0.14.1).
- **A root with more than 64 label sets** has the time back only until the first
  scored query. After it the statistics hold no counts for that root, and a
  status costs what it did in 0.14.0: with 200 labels, 8.35 ms before the first
  query and 34.33 ms after it, on every call.

Otherwise, once a query has loaded the statistics, the count comes from them, as
before. A query that names no root does not load them where nothing in the index
requires a label. One root with more than 64 label sets has the lists decoded
again for every call that hides something, whichever roots it names. A call
whose scope hides nothing never took the walk and is not changed.

## 0.14.0 (S6-T27; contract 2.13.0; minor: two optional query fields)

`SearchSimpli.query` gains `perFile` and `collapse`
([CAP-26](../../../docs/requirements/cap-26-passages.md) FR-43 to FR-45). The
package accepts exactly contract 2.13.0, so it is a minor version. With
neither argument, or with `perFile: 1` and `collapse: Collapse.none`, the
request and the answer are byte for byte 0.13.25's. No C ABI symbol is added:
the exported names are the same 21.

- **`perFile`** (1 to 5, default 1): under `SearchField.both`, a file gives up
  to that many passages, each with a body score at least half its best
  passage's, directly after the file's first result; each carries
  `SearchResultItem.sameFileRank` (1 for the first). `topK` counts results.
  Accepted under `content` and `filename`, where it changes nothing. Outside
  1 to 5 it is refused (`SearchSimpliException`, "per_file must be 1..5").
- **`collapse`** (`Collapse.none`, the default, or `Collapse.exact`): results
  whose passages are equal once each run of tab, line feed, vertical tab, form
  feed, carriage return and space is one space (ends trimmed) collapse into
  the best-ranked one. Every result then carries `alsoIn` (a list of
  `AlsoInEntry`: `rootId`, `path`, `startLine`, `endLine`; at most 20, ordered
  by root, path and lines; only copies in the request's scope) and
  `alsoInMore` when there were more. The engine keeps fetching until `topK`
  distinct passages are found or the matches run out (lexical mode, or no
  query vector); with a query vector, within `candidateK`. Only passages
  whose text matched the query take part: under `filename` it has no effect,
  and a result found by its file name or title alone is never collapsed and
  never listed in `alsoIn` (its own is empty). Under one ranking channel a
  copy is always a passage whose text matched the query; with a query vector
  a result the vector channel ranked takes part too, and its copies need not
  match either channel.
- With both set, collapse comes first, then per file; a file's extra passages
  that tie on body score come in reading order.
- `SearchRequestEcho` gains `perFile` and `collapse`, set only when the
  request sent a value other than the default.
- `lib/src/bindings_generated.dart` was regenerated (`dart run ffigen`).

## 0.13.25 (S6-T48; contract 2.12.0 unchanged; patch: at 24,000 files an open handle holds 9.1 and 5.9 MiB where it held 212.0 and 37.3, on a Mac; the first query of a handle is 9 to 94 % longer and the first `find` 1.35 to 2.2 times; no API change)

**An open handle no longer holds the decoded dictionary and posting lists.** It maps the lexical section and decodes a term or a list when a call asks, with a cache of decoded lists in one region of at most 8 MiB, records included, returned at close. No answer, published byte or format changes. A term whose bytes are changed under an open handle so that they are no longer UTF-8 answers the section's error, and a posting list changed under it answers one where it would lead a read out of bounds. A file whose checksums are right and one of whose terms is not UTF-8 now answers `InvalidTerm` to calls that answered before; no build writes such a file. A list too long to find room in a full cache can empty much of it and still not be kept (one of 23,483 postings evicted 5,759 of 9,403 small lists); no answer changes. On a Mac (not a phone), 24,000 files of invented words: after an open 212.0 to 9.1 MiB on small files of mostly new terms and 37.3 to 5.9 MiB on text with natural word frequencies; the highest point after queries, finds and prefix finds of all kinds 300.6 to 97.9 MiB on the first and, on the second, 80 to 103 down to 54 to 84 MiB (it depends on the words asked). An open is not slower.

**What is slower, said plainly** (a Mac, against 0.13.24):
- the first query of a handle: 9 to 94 % longer, by the kind of text and call. With a label on one file in ten 13 to 24-25 ms (natural text) and 132-141 to 191-195 ms (mostly new terms); with no labels 7 to 9 ms and 121-136 to 142-148 ms, with or without file-name sections; words of even frequencies 5.7 to 11.1 ms;
- the first `find` of a handle: 1.35 to 2.2 times as long (24.7-26.5 to 34.3-36.6 ms natural, 45-50 to 97-101 ms mostly new terms);
- natural text, queries under 0.11 ms: up to 20 % longer the first time a word is asked and up to 17 % on repeats (some microseconds); a `find` of a two-word phrase about half as long again (some thousandths of a millisecond);
- mostly new terms, repeats of one word, two words, scoped, labelled and phrase calls: 23 to 27 % longer, a two-word phrase 66 % (about a microsecond each);
- a prefix `find`: of one letter 0.022-0.023 to 0.028-0.033 ms the first time and 0.006-0.007 to 0.016-0.022 ms repeated on natural text; on mostly new terms every length from one to four letters is 1.6 to 2.8 times as long (a mean of up to 0.41 ms);
- text of even word frequencies (12,000 files): repeats of one word and of a scoped query 14 and 16 % longer, a `find` of a two-word phrase 42 % longer the first time and 54 % on repeats, and a one-letter prefix 3.10 to 3.55 ms.

**An update with a handle open, and the open after it** (a Mac): the highest point of that sequence is 429 to 50 MiB at 24,000 small files of mostly new terms, 852 to 98 MiB at 48,000 and 73 to 58 MiB on text with natural word frequencies; the open after the write is 83 to 69 ms, 154 to 128 ms and 16 to 13 ms, and the write itself is not slower.

## 0.13.24 (S6-T66; contract 2.12.0 unchanged; patch: a first build from nothing is 20 to 46 % shorter through `searchd` and 10 to 41 % through this library's slices, on a Mac; no API change)

**What this is, and what it is not.** Three changes to how text becomes an index. A text that is ASCII throughout is split into words on a direct path. A build with no previous generation takes each word's number while it reads the chunks, and keeps no list of tokens beside them. The same build gives the chunker working memory that lives for one file. **No published byte, no answer, no contract and no C ABI symbol changed**: the exported names are the same 21, every file of a first build is byte-identical to the previous code's (six corpora, with and without file-name sections, through `searchd index` and through this library in slices of 2,000 files), and so are the answers (24 calls a corpus, 35 on the mixed one).

**What a host that builds from nothing gains** (a Mac, macOS arm64, ReleaseFast, interleaved runs of the previous code and this version, a new process and a new folder for each run, the sources read whole just before; medians; six invented corpora of Markdown files, 2,000 to 48,000 of them: four of ASCII text (N1 to N4), one where 30 % of the files are not ASCII (M2), one with over ten million distinct words (TH)). **Measured on this package's code against 0.13.23** (10 pairs): `searchd index` 4,109 to 2,598 ms on 48,000 ASCII files (-36.9 %) and 4,396 to 3,269 ms on M2 (-25.0 %), highest point 860 to 581 MiB and 797 to 553; this library in slices of 2,000, 9,133 to 7,682 ms on the ASCII files (-15.6 %) and 9,306 to 8,321 ms on M2 (-10.4 %, 95 % interval -1,070 to -881 ms: at least 10 % on the median only), highest point the same. **The other four corpora were measured before 0.13.23 was merged in** (against 0.13.22, medians of 10, 6 for the last slice figure), which changed updates and not first builds: `searchd index` 37, 46 and 44 % shorter on N1, N3 and N4 and 20 % on TH, highest point 33, 44 and 40 % and 9 % lower; slices 27, 41 and 37 % shorter and 10 % on TH, highest point the same or lower (26 % on N3, 22 % on N4).

**What an update gains**: only the faster splitting of ASCII text. An update that reads 1,000 new files over 20,000 waiting entries is 121 to 96 ms (20 % shorter), highest point unchanged (measured against 0.13.22). Against 0.13.23, updates of 20 waiting entries at 60,000 and one open are not changed; a handle at rest and the first query after an open were not changed against 0.13.22.

**One large file that is not LF Markdown** (a `.txt`, or CR LF text): the working memory of the last file is given back before the word index is built, so a first build does not hold that file's chunks twice. Against 0.13.23 (`searchd index --max-file-bytes 20000000`, 10 pairs): with a 12,000,000-byte `.txt` of short lines last of 201 files the highest point is 123 to 120 MiB (133 on the build without that step, measured before 0.13.23 was merged in), with a 10,000,000-byte `.txt` of prose 94 to 69 MiB.

**What gains nothing, said plainly.** **An update of a few small files** and **an open**: the same. **Text that is not ASCII** is split as before (its gain above comes from the second change). **No phone, Android, Linux or Windows was measured**: a Mac's figures are not a phone's.

**What changed**: `tokenizePositioned` (`zig/src/core/analyzer_v2.zig`) takes the direct path when no byte is 0x80 or above; `buildGeneration` (`zig/src/core/apply.zig`), when there is no previous generation, collects term numbers in the chunk loop (`ChunkTerms`) and gives the chunker a per-file arena (`Kept.borrow`, `zig/src/core/chunker.zig`, `chunker_md.zig`). Tests: the two tokenizer paths against each other, byte equality with the previous lexical build over random corpora, a bound on what is alive after the chunk loop, a bound on what the per-file arena holds, the same equality with the per-file arena poisoned, and that an update takes neither fresh-build path; no existing test changed.

## 0.13.23 (S6-T65; contract 2.12.0 unchanged; patch: an update of an index with many waiting entries is 7 to 10 ms shorter with 60,000 to 80,000 of them; no API change)

**What this is.** An update read the stored profile settings of the previous generation by going through the whole of that generation's metadata a second time. It now keeps that one value when it first reads the metadata, and reads it from there. **No published byte, no answer, no error for a damaged file, no contract and no C ABI symbol changed**: the exported names are the same 21, and on bases of 20,000, 60,000 and 80,000 waiting entries (and 80,000 with paths of 240 bytes) every published file and every answer of a removal, a waiting-to-read update and 2,000 added files equal 0.13.22's; 69 damaged and edited folders on the 20,000 and 60,000 bases give the same answers, errors and files.

**What a host that updates gains** (a Mac, macOS arm64, ReleaseFast through the library, 28 interleaved pairs a cell after one discarded, the 1-minute load 2.8 to 3.2; medians, with the paired median of the difference and its 95 % interval; 1,700 read files). 20 waiting entries removed: 102.2 to 95.2 ms at 60,000 waiting (-7.50 ms, -8.38 to -6.20), 128.9 to 119.4 ms at 80,000 (-9.57, -10.80 to -6.71). 20 waiting entries read: 107.6 to 100.3 ms (-6.65, -8.10 to -5.33), 133.6 to 124.9 ms (-9.68, -11.85 to -6.36).

**What gains nothing, said plainly.** **An open** is not faster, and its highest point and resting size do not change. **A fresh `searchd index`** of 48,000 small files is not slower (the 8 files equal); no gain is claimed, as a fresh index has no previous generation. **The highest point of an update** does not improve. In one of four cells (the removal at 60,000 waiting) it was first measured 0.05 MiB higher (+0.01 to +0.30 MiB, of 94 MiB). That is the measuring process, not the engine: its footprint before the call falls in two groups (about 28.1 and 28.4 MiB), and what the update adds is equal in both builds (65.91 MiB; +0.000, -0.002 to +0.002, 120 pairs, the tester's measurement). No phone, Android, Linux or Windows was measured: a Mac's figures are not a phone's.

**What changed**: the parse of the metadata keeps the text of the `profile` value and whether it was given twice (`zig/src/core/manifest.zig`); an update reads the profile binding from them (`zig/src/core/apply.zig`). Publishing still checks the whole metadata as before. Tests: the binding from the kept value equals the binding from the whole metadata over 1,651 inputs, a count of the scans an update makes, and the identity test now compares every field of the parsed metadata and fails to compile when a field is added without it.

## 0.13.22 (S6-T64; contract 2.12.0 unchanged; patch: one open of an index with many waiting entries is 16 to 20 % shorter with 80,000 of them; no API change)

**What this is, and what it is not.** An open from a folder decoded and checksummed `MANIFEST` twice: the bytes read, and then the copy of them it keeps. It now does it once, on the bytes read, and moves the decoded value onto the copy. The file is still read once, and what the open verifies of it does not change. **No published byte, no answer, no error for a damaged file, no contract and no C ABI symbol changed**: the exported names are the same 21, every file of an update is byte-identical to 0.13.21's (six update kinds on a base of 80,000 waiting entries, with and without `keep_generations: 2`, and a sequence of 36 mixed updates), answers are equal through this library's handles, and indexes written by pristine 0.13.10 to 0.13.17 are read in place with equal answers.

**What a host that opens gains** (a Mac, macOS arm64, ReleaseFast through the library, 40 interleaved pairs of 0.13.21 and this version after one discarded, a new process for each open with every file read whole just before, the 1-minute load 2.1 to 3.1; medians, with the paired median of the difference and its 95 % interval; 1,700 read files). One open's time: at 80,000 waiting entries **52.0 to 43.6 ms at paths of 48 bytes** (-8.45 ms, -8.55 to -8.35), **71.2 to 58.1 ms at 110** (-13.10, -13.35 to -12.90), **113.7 to 91.3 ms at 240** (-22.30, -22.45 to -21.85); 20,000 entries 14.3 to 12.2 ms (-2.10, -2.15 to -2.00); 154,386 entries 97.9 to 81.8 ms (-16.15, -16.55 to -16.00). A host's cycle (handle held, update, second open, close), which opens twice: 232.8 to 217.2 ms at 48 bytes (10 rounds; -16.1, -18.2 to -12.5), 483.3 to 438.5 ms at 240 (8 rounds; -42.3, -48.1 to -27.2). 200 updates with `keep_generations: 2`, each followed by an open and a close (6 pairs, 80,000 entries at 48 bytes): 35.64 to 33.97 s (paired -4.5 %, -5.2 to -4.4).

**What gains nothing, said plainly.** **An update** does not open a generation this way and is not faster (with and without a handle held, the paired differences' intervals hold zero). **The highest points and the handle at rest** do not change (within 0.2 MiB). **An index with no waiting entry** has a small `MANIFEST`: one open is 1.4 ms before and after. **No phone, Android, Linux or Windows was measured**: a Mac's figures are not a phone's.

**What changed**: `manifest.rebind` (`zig/src/core/manifest.zig`) moves every field of a decoded `Manifest` that points into its bytes to a copy of them, field by field; `loadEngine` (`zig/src/core/snapshot_open.zig`) uses it in place of the second decode. The opens over sections in memory, the open of the source section and the writer's reads decode as before. Tests: a walk over the type that fails when a field is not moved, an open with the freed read buffer poisoned, the count of decodes, and damaged files; no existing test changed.

## 0.13.21 (S6-T63; contract 2.12.0 unchanged; patch: an update of an index with many waiting entries holds 13 to 19 % less at its highest point with 80,000 of them; no API change)

**What this is, and what it is not.** An update over an existing index reads two things of the previous generation early and kept them to its end: the array of file records of the previous recovery state, and the three lists of the previous `meta` (`pending`, `unchunked`, `skipped`). Both are now given back once their last reader has run, before the new generation is built. **No published byte, no answer, no contract and no C ABI symbol changed**: the exported names are the same 21, every file of every generation is byte-identical to 0.13.20's (five bases of 20,000 to 154,386 waiting entries, six update kinds, with and without `keep_generations: 2`, and sixteen sequences of 36 mixed updates), answers through a handle held across an update and through one opened after it are equal, and indexes written by pristine 0.13.10 to 0.13.17 are read in place and updated to the same files.

**What a host that writes gains** (a Mac, macOS arm64, ReleaseFast through the library, interleaved runs of 0.13.20 and this version after one discarded, a new `cp -c` clone for each run with every file read whole just before, the 1-minute load 1.8 to 2.7; medians; 1,700 read files and 80,000 waiting entries; paths of 48, 110 and 240 bytes). The highest point (physical footprint) of one update that turns a waiting entry into a read file: **106.3 to 92.3 MiB at 48 bytes, 128.1 to 106.5 at 110, 187.9 to 152.1 at 240**; with a handle held by the host 128.6 to 114.5, 159.8 to 138.1, 239.4 to 203.6 (8 rounds; 30 without the handle). A host's cycle (handle held, update, second open, close; 8 rounds): highest point 127.9 to 113.9, 159.2 to 137.6, 238.9 to 202.9 MiB. Other kinds at 48 bytes (8 rounds): a waiting entry removed 105.8 to 92.2, a read file changed 106.5 to 92.3, ten of each 106.7 to 92.5, 5,000 new waiting entries 113.5 to 98.3. 200 updates with `keep_generations: 2` (8 pairs): highest point 109.3 to 95.4 MiB. **Time is not longer**: that update, paired median with its 95 % interval, +0.85 % (-1.22 to +1.65) at 48 bytes, -1.39 % (-2.44 to -0.50) at 110, -0.53 % (-0.92 to +1.14) at 240 (30 pairs each).

**What gains nothing, said plainly.** **An update with an empty list** does not change (92.0 to 92.1 MiB). **One open's highest point, a handle at rest and a second open with the first held** do not change (an open does not run this code). **No phone, Android, Linux or Windows was measured**: a Mac's figures are not a phone's.

**What changed**, in `applyParsed` (`zig/src/core/apply.zig`): the previous state's `files` array and the previous lists each come from an arena of their own over the allocator the build already takes its temporary blocks from, given back after the block that decides whether the generation is kept, and on every way out. `parseMeta` has a sibling, `parseMetaWith`, that takes where the arrays and the waiting entries' strings go; `incremental_state.decodeSectionInto` takes where the file array goes. The strings of `skipped` entries, and on an index with no bound state section those of `pending` and `unchunked`, are kept as before. Tests: the release, a run with freed memory poisoned, a failing-allocator sweep and two updates at once on two folders; one exact count of an earlier task moved from 12 to 15.

## 0.13.20 (S6-T62; contract 2.12.0 unchanged; patch: one open of an index with many waiting entries holds 56 to 65 % less at its highest point with 80,000 of them; no API change)

**What this is, and what it is not.** Every open and every update reads the manifest's `meta`, which lists the files known but not yet read (`pending`), the empty ones and the skipped ones. That parse built a JSON tree of the whole text beside its result. It now reads one entry at a time and builds no tree. **No published byte, no answer and no accepted or refused `meta` changed**: the two parses agree, refusals and error included, on 8,516 inputs in the test suite (hand-made ones, every cut of one manifest, 5,000 generated); every file of every generation is byte-identical to 0.13.19's (five bases of 20,000 to 154,386 waiting entries, six update kinds, with and without `keep_generations: 2`, and sixteen sequences of 36 mixed updates); indexes written by pristine 0.13.10 to 0.13.17 are read in place and updated to the same files. The exported names are the same 21.

**What a host gains** (a Mac, macOS arm64, ReleaseFast through the library, interleaved runs of 0.13.19 and this version after one discarded, medians; 1,700 read files and 80,000 waiting entries unless said; paths of 48, 110 and 240 bytes). **One open's highest point** (physical footprint of a new process): 110.7 to 38.8 MiB, 124.9 to 48.3, 154.7 to 68.2 (0.13.17: 106.4, 115.8, 135.7); 37.3 to 19.9 at 20,000 entries, 196.9 to 62.4 at 154,386 (48 bytes). **A second open with the first held**: 132.9 to 61.0, 156.5 to 80.0, 206.2 to 119.7. **One open's time**: 2 to 5 % shorter (54.7 to 52.5 ms at 48 bytes, 73.3 to 71.2 at 110, 116.5 to 113.8 at 240, the test's quiet runs; the build's own runs, taken while its suites ran, read 3 to 6 %). **The parse's own time**: 29.3 to 26.6 ms at 80,000 entries, 56.0 to 52.0 ms at 154,386. **An update** that turns a waiting entry into a read file: highest point 115.3 to 106.3 MiB at 48 bytes (137.5 to 128.5 with a handle held), 129.5 to 128.2 at 110, 188.0 to 188.0 at 240; an update with an empty list 115.2 to 92.1 MiB (48 bytes).

**What gains nothing, said plainly.** **A handle at rest is unchanged** (32.7, 42.2 and 62.0 MiB). **An index with no waiting entry** (1,700 read files; the small base) opens and updates as before. **At long paths an update's highest point does not fall**: it is at the end of the write, not in the parse; a host's cycle (handle held, update, second open, close) has its highest point at 139.4 to 128.0 MiB at 48 bytes, 163.2 to 159.2 at 110 and 238.9 to 238.9 at 240. **No phone, Android, Linux or Windows was measured**: a Mac's figures are not a phone's.

**What changed**, in `parseMeta` (`zig/src/core/manifest.zig`): the top level is read by `std.json.Scanner`; each entry of the three lists is one small value in an arena reset after it; the loop body of `parseFileList` is now `parseEntry`, unchanged in what it checks. Also, from S6-T61's review: in `buildGeneration` the two lists' arenas take the shape the build arena has, and the arena of the first copy of the manifest text is sized before the writer starts (no published byte moved). Tests: the identity test, three guards on what the parse holds (the result and little more; the scratch given back; fewer than 1,000 requests of its backing); in tests of earlier tasks, one sweep restated, one assertion put right and one exact count moved from 13 to 12.

## 0.13.19 (S6-T61; contract 2.12.0 unchanged; patch: an update that writes holds less memory at its highest point, 10 to 24 % less with 80,000 waiting entries; one open, a handle at rest and a host that only reads gain nothing; no API change)

**What this is, and what it is not.** An update's highest point of memory was the end of the write: four buffers that nothing reads any more were still alive in the call when the manifest was bound (S6-T60 found them). They are now given back where their last reader is done: the two lists of waiting and empty files that the manifest's text is made from, the first copy of that text (kept only when the profile is written), the references that tie the state section to the source section and the heads they are made from, and the state section's payload. **No published byte, no answer, no contract and no C ABI symbol changed**: the exported names are the same 21, and every file of every generation is byte-identical to 0.13.18's (the five bases of S6-T60 and its six update kinds, thirty cells, and sixteen sequences of 36 mixed updates with the profile on and off, with and without a root that keeps its source, with and without `keep_generations: 2` and the file-name index on and off: 1,534 files, none differs; indexes written by pristine 0.13.15 and 0.13.17 are read in place and updated to the same files as 0.13.18 writes; the answers of a handle held across an update and of one opened after it hash equal).

**What a host that writes gains** (a Mac, macOS arm64, ReleaseFast through the library, interleaved runs of 0.13.18 and this version after one discarded, a new `cp -c` clone for each run with every file read whole just before, the 1-minute load 3.6 to 5.3; medians; 1,700 read files and 80,000 waiting entries): the highest point of one update that turns a waiting entry into a read file (`ss_apply_changes`) is **132.3 to 115.3 MiB at paths of 48 bytes** (154.2 to 137.5 with a handle held by the host) and **170.8 to 129.5 MiB at paths of 110 bytes** (202.2 to 161.1 held). A waiting entry removed, a read file changed, ten of each in one update and 5,000 new waiting entries were measured for the first build of this package only (130.1, 130.4, 140.7 and 138.7 MiB to 115.0, 115.2, 115.3 and 120.5, 8 rounds; a removal that publishes saves 130 to 115 MiB, and one that changes nothing is kept and writes nothing, as in 0.13.16). An index of 20,000 read files with no waiting entry peaks 3 to 5 % lower in an update (78.7 to 75.5 MiB for a new file, first build).

**What does not change, said plainly.** **One open's own peak, a handle at rest and a second open with the first held do not change** (80,000 waiting entries: 110.6 and 110.7 MiB; at rest 32.6 and 32.7 MiB; the same at 20,000, 160,000 and 110-byte paths: first build; an open does not run the code that changed). **An update with an empty list does not change** (115.0 to 115.0 MiB): its highest point is not the end of a write. **The time of an update is the same within about 1 %**: the first version of this change made an update 1.6 to 3 % longer, from minor page faults (the page allocator cannot grow a block in place, so the first copy of the manifest text and the two lists, which grow by doubling, touched fresh pages at each doubling); they now grow in arenas over the same allocator, which takes back most of that cost; what remains grows with the length of the paths (the first copy of the manifest text is still moved as its arena grows: at 240-byte paths +1.2 % time and +2.8 % faults, 70 pairs, the review): paired median of 70 runs at 48-byte paths +0.15 % (132.3 to 132.9 ms, minor faults 16,332 to 16,509), of 210 runs at 110-byte paths +0.57 % (175.6 to 176.4 ms, faults 19,396 to 19,838; +0.98 % in the first 140, +0.24 % at a quiet load), and 200 updates one after another with `keep_generations: 2` (the library's calls only) 26.39 to 26.36 s in one run (+0.89 % paired over 9) and 27.01 to 27.04 s in another (-0.27 %). Bases with few files and no waiting entry: the times were equal within the spread (first build). **No phone, Android, Linux or Windows was measured**: a Mac's figures are not a phone's.

**What changed**, in `buildGeneration` and `stateRefs` (`zig/src/core/apply.zig`) and one new function, `incremental_state.encodeSectionRefsScratch`, which `encodeSectionRefs` now calls; every buffer is taken from the allocator the build already takes its other temporary blocks from (the system's pages in a shipped build; the first copy of the manifest text and the two lists through an arena over it), and each is given back on every way out of the function, an error included. Tests behind `builtin.is_test`: the allocator the blocks come from holds nothing when the manifest is bound, and each of the four buffers was made; every allocation of such an update (13 of them) and of a refused build with a waiting entry (15) is refused in turn and leaves nothing behind; the S6-T38 sweep's attempts now route the write's blocks through the attempt's failing allocator (no assertion changed).

## 0.13.18 (S6-T59; contract 2.12.0 unchanged; patch: an update holds less memory and is shorter on an index with many waiting entries, and an open handle of such an index holds about two thirds less; one open's own peak does NOT fall; no API change)

**What this is, and what it is not.** A waiting entry (declared with `pending`: known by name, size and time, its text not yet read) is kept in the manifest's `meta`. At 80,000 of them the manifest parse built a JSON tree of about 88 MB that stayed alive for as long as the index was open, and every update parsed the manifest more than once. Three changes, measured on a Mac (macOS arm64, ReleaseFast, through the library, warm, 8 interleaved rounds of `main` (0.13.17) and this version after one discarded, a new `cp -c` clone for each run with every file read whole just before, the 1-minute load 1.6 to 2.6; medians): (1) the manifest parse builds its tree in a scratch arena released when the parse returns, and copies every string it keeps; (2) an update reads and decodes `MANIFEST` once under the writer lease and hands the result on, instead of reading it again; (3) the prune after a publication uses the manifest the publication already decoded, so it decodes nothing again. **No published byte, no answer, no contract, no C ABI symbol changed**: the exported names are the same 21, and every file of every generation is byte-identical to 0.13.17's (84 cells, 2,492 file comparisons, none differ; 168 answer comparisons equal; pristine 0.13.15 and 0.13.17 indexes are read in place and updated to the same files).

**What a host gains.** At 80,000 waiting entries (paths of 48 bytes; the handle at rest is 69 % lower there, and 54 to 63 % lower at paths of 120 to 240 bytes): **the open handle at rest** 106.4 to 32.8 MiB (physical footprint after `ss_open` in a new process); **an update's peak** (one waiting entry becomes a read file, through `ss_apply_changes`) 223.4 to 132.3 MiB, and with a handle held by the host 319.3 to 154.6 MiB; **that update's time** 158.6 to 129.8 ms, and an `ss_apply_changes` with an empty list 83.6 to 66.1 ms (the median; one run of eight took 71.3); **a second open with the first held** peaks 26 to 36 % lower (21 % at 240-byte paths). **200 updates one after another** (`keep_generations: 2`, a reopen between, 80,000 waiting entries at the start): 42.5 to 35.4 s for the round, the library calls 31.8 to 24.6 s, the highest peak 224.9 to 134.1 MiB, the reopens 10.47 to 10.69 s (2 % longer, outside both spreads: an open takes about 1 to 2 % longer, below). On the long-name base (80,000 entries whose paths are about 150 bytes, 113 to 178) an update's peak is 294.8 to 202.1 MiB, and 405.9 to 239.6 MiB with a handle held. Where there are no waiting entries (bases of 1,700 and of 80,000 read files) nothing changes (the update peaks are equal to 0.1 MiB, the times within the spread).

**What does not fall, said plainly.** **One open's own peak does not fall, and it rises**: the strings are copied while the tree is still alive, so the rise is the bytes of the strings copied, about 0.08 MiB for each byte of strings per entry at 80,000 entries (the Validation's table: +3.0 % at 30-byte paths, +6.6 % at 90, +8.4 % at 120, +10.4 % at 160, +14.0 % at 240; the builder's cells: +4.1 % at the 48-byte base, 106 to 111 MiB, and +9.8 % at the 148-byte base, 121.7 to 133.6 MiB; +3.0 % at 20,000 entries, +4.4 % at 160,000, +4.0 % with escaped names); on an index of read files with no waiting entry it does not rise (0.0 %). **An open also takes about 1 to 2 % longer** (52.3 to 53.2 ms at 80,000 entries of 48-byte paths; +0.4 to +2.4 % on the bases measured): the time of the copies. **The highest point of a process's life, by how a host uses the library:** for a host that updates it falls (by 40 to 52 % with a handle held; 223.4 to 132.3 MiB at 48-byte paths and 294.8 to 202.1 at the 148-byte base, against an open of 106 to 134 MiB), and with two or more handles held it falls (by 21 to 66 % with two to eight handles). **The one pattern whose highest point rises is a process that opens one handle and never updates**: +3.5 % to +13.5 % (+4 to +18 MiB at 80,000 entries) for the length of one open (50 to 115 ms on a Mac), after which it holds 74 to 78 MiB less for as long as the handle is open. The rise would be removed by a parse that builds no tree; that is the next engine task, measured first. **No phone, Android, Linux or Windows** was measured.

**What changed**, in `parseMeta` (`zig/src/core/manifest.zig`), `applyParsed` and `openPrevious` (`zig/src/core/apply.zig`), `generation_alloc.nextFreeGenerationAbove`, `publication.publishDecoded` and `lifecycle.publishLeasedKeepingWithScratch`, with tests behind `builtin.is_test` that count the reads and decodes of `MANIFEST` in an update, check that the scratch is released and that nothing a result points to dies with it (a poisoning allocator, an allocation that fails at each step, eight threads), and refuse a file-name section grown by megabytes by its size before the keep check reads it (S6-T57's review R1; a grown word section is still read whole by the write that follows, as in 0.13.15, so only a grown catalog costs less). The Python reference builds no such tree and is unchanged.

## 0.13.17 (S6-T57; contract 2.12.0 unchanged; patch: an update that changes nothing no longer keeps an index whose file-name sections are damaged or absent; no API change)

**What 0.13.16 got wrong.** 0.13.16 keeps the current generation when an update changes nothing (`"published": false`). It decided from the manifest, the state, the changes handed in and the sections every update reads and checks before it decides (documents, words, state, source, profile), and it did not read the generation's two file-name section files. So an index with the file-name index on whose **file-name catalog** (`filenames-N.hybseg`) or **file-name word section** (`filename-lexical-N.hyblex`) was damaged (a byte changed, a byte cut) or absent was kept as it was by an update that changes nothing, where every update up to 0.13.15 built the catalog again from the documents and carried the word section only after checking its size and checksum, so any update mended it. A host that answers a file-name section it cannot read by declaring its roots again with nothing changed (an `ss_apply_changes` with an empty list, or an `ss_index_folder` with `update` over a folder that did not change) saw nothing published and the damage stay; a file-name search kept failing with the section's own error (`FilenameCatalogChecksumMismatch`, `FilenameLexicalSizeMismatch`, `FileNotFound`, and so on). No answer was wrong, because a search falls back to the text; what was lost is the repair.

**What a host sees now.** Such an update publishes the next generation, with both file-name sections whole, byte for byte what 0.13.15 wrote from the same folder (a damaged catalog or word section, a section absent, or a whole section of another index in its place). An index whose file-name sections are whole is kept exactly as in 0.13.16, and an index with the file-name index off is not asked anything new. Every other damaged file behaves as in 0.13.15 and 0.13.16 (a damaged documents, lexical, state, source or manifest file fails with the error it failed with, and an absent one is recovered as before, the report's `recovered` naming it; a damaged profile section or `INDEX-STATE.json` is written again, as before). **The cost of the check**, where the file-name index is on: one read of the two sections, 2.5 MB (2,493,203 bytes) at 48,000 files in a walk-built index and 2.7 MB (2,733,203 bytes) in a host-built one (nothing, with the index off); on a Mac, an update that changes nothing took 33.0 ms against 32.2 ms through `ss_apply_changes` with an empty list, and 856.1 against 857.1 ms in a walk, medians of 8 interleaved rounds after one discarded, 48,000 files of generated text, peak footprint unchanged to the 0.1 MiB (53.9 and 72.7 MiB).

**What changed**, in `keepsGeneration` (`zig/src/core/apply.zig`) and one function beside `carryLexical` (`filename_field.sectionsKept`); and, from S6-T56's review, tests and text only, with one exception that is code (the first commit also replaced the keep's eight flag terms with one comparison against `manifest.flagsOf`, which changes no behaviour): the header's sentence on `ss_apply_changes` (after an update that kept its generation a handle already answers it), the `roots_removed` sentence of `ss_index_folder`, the comment in `abi.zig` and the usage text of `searchd apply`, and a compile-time check that ties the manifest flags `keepsGeneration` requires to every flag the format has, so that a flag added later cannot let old bytes be kept. No format, contract or C ABI symbol changed. The Python reference holds no file-name section and no folder, so it has no such fault (a test says so).

## 0.13.16 (S6-T56; contract 2.12.0; minor change of behaviour: an update that changes nothing writes nothing and says so; a shorter update where nothing changed, measured on a Mac on generated text)

**What this is, and what it is not.** An update that changes nothing now writes nothing and says `"published": false`. It is the maintainer's decision of 18 Dec 2026 ("yes, an update that changes nothing should write nothing"). *Changes nothing* means the generation the update would publish differs from the current one only in its number, the names that carry it and the checksums that follow from them (the state section's header checksum, the manifest's binding of the state section, the manifest's own checksum, the one-line `INDEX-STATE.json`); no time is stored in any file. **A changed modification time counts as a change** (a file rewritten with the same bytes is still written), and so do a rename, a label, a root, an option that differs from the manifest's record (chunk sizes, the readable rule, the file-name channel, the analyzer), an index of an older form, and an `INDEX-STATE.json` that is missing or names another generation. When there is nothing, the call takes the writer lease, sweeps `ss-tmp-<16 hex>.part` leftovers and creates `WRITER.LOCK` if it was missing, as before, and creates, renames, removes and touches no other file; the report's `generation` is the one that stays current, its `added`, `changed`, `removed` and `moved` are 0, and so is `roots_removed`, unless the batch removed a root that a later change in the same batch brought back as it was (the count then says the removal), and it ends with `"published": false`, a field that is absent from the report of an update that wrote a generation (Dart: `ApplyChangesReport.published` and `IndexFolderReport.published`, a `bool`, `true` when the field is absent; no other signature and no C ABI symbol moved). **An update that keeps its generation creates and writes no file (the lock file `WRITER.LOCK` is opened for writing, as before, so it must already exist and be writable: a missing or read-only lock fails with `AccessDenied`, as in 0.13.15), so it now succeeds on an index folder the caller cannot write to (the validator's case: a folder of mode 555), where 0.13.15 failed with `AccessDenied`.** **Such an update no longer prunes**: `keep_generations` acts at the next update that publishes, and the report has no `pruned_files` or `prune_failures`. A caller that sends `expect_generation` takes the number from the report, not the last number plus one. **A walk still reads and hashes every file**, so its time falls by the write only; a host batch with an empty list falls the most. A running `serve` or `mcp` does not open the index again after an update that kept its generation. **No byte of an update that publishes changed, and no answer changed.** **No phone, Android, Linux or Windows** was measured, and nothing was measured on a real library: the figures are a Mac's (macOS arm64), warm, through the library and through `searchd`, on generated text, so they are not what a phone gives.
**The figures, each with its cell** (macOS arm64, 8 interleaved rounds of 0.13.15 and this version after one discarded, a new `cp -c` clone of the base for each run with every file read whole just before, the 1-minute load 1.6 to 2.6 at every start; medians with the range of the 8 runs; the base is 48,000 files of 1 to 3 KB of generated text of natural word frequencies, 31,369 terms, 6,175,417 postings, built by a walk for the walk's cells and by `apply_changes` for the others). **Nothing changed, 0.13.15 to this version:** `ss_apply_changes` with an empty list 269.3 ms (222.3 to 285.6) to 31.7 ms (30.9 to 32.8), peak footprint 73.60 to 53.90 MiB, 139,197,992 bytes written to none; `searchd apply` 277.7 to 35.8 ms (the process), 64.34 to 44.64 MiB; one `apply_changes` call through `serve --allow-write` 323.5 to 61.8 ms (the process, its start and one call), 120.77 to 101.09 MiB, and through `mcp --allow-write` 324.4 to 63.2 ms, 120.78 to 101.08 MiB; a walk with nothing changed, `ss_index_folder` with `update` 1,088.8 ms (1,075.8 to 1,263.9) to 844.3 ms (836.7 to 848.2), 109.10 to 72.78 MiB, 138,814,125 bytes written to none, and `searchd index --update` 981.2 to 724.0 ms, 99.84 to 63.47 MiB. **An update that changes something is the same as before:** one file changed through `ss_apply_changes` 282.5 ms (262.7 to 296.2) and 275.9 ms (259.5 to 302.6), 79.97 and 79.96 MiB; 2,000 files added 432.9 ms (419.6 to 470.4) and 434.0 ms (404.5 to 474.7), 119.19 and 119.21 MiB, 146,166,964 bytes both; one file changed in a walk 1,091.2 ms (1,069.9 to 1,120.9) and 1,105.4 ms (1,070.1 to 1,164.8), 109.13 and 109.09 MiB, 138,814,326 bytes both; every file of those three updates is byte-identical to 0.13.15's (`cmp`), and an update that kept its generation and one that was forced to write give the same answers to the same queries. The tests that made a generation by an update that changed nothing now change a file first.
**What changed**, in one function: `applyParsed` in `zig/src/core/apply.zig` compares the work it holds (roots, each file's record, the skipped list) with what the current generation records, under the lease and before anything is numbered or merged; where it cannot tell, it writes. The Python reference keeps its generation the same way, in the smallest way. **Not changed, and not claimed:** a walk's reading (about three quarters of its time); a host batch over a walk-built index still drops the readable rule (two writes for nothing); `max_chars` changed alone; the first query after an open, and what the app does with a kept generation, were not measured.

## 0.13.15 (S6-T55; contract 2.11.0; patch: a shorter first query after an open on text with accented Latin letters, measured on a Mac on generated text; no API change)

**What this is, and what it is not.** The first query after an open derives a fold key for every dictionary term and file-name token, once for each open handle. For a term with an accented letter the pass asked the allocator three times (each a new mapping, a fault and an unmap through the library's page allocator, 3.02 faults a term); those three buffers now come from a 512-byte stack buffer (it holds the normalised text and, four bytes each, the code points of the parts that can change: it serves a term whose accented letters lie among ASCII letters up to about 365 bytes, a term with nothing to decompose (Cyrillic, `ß`) up to 512, and a run of accented, Greek or Vietnamese letters with no ASCII letter only up to about 84 bytes, measured by the review) (`std.heap.stackFallback`, in `fold.zig`'s `appendPiecesFull` and `finishPiece`), and a term whose normalised form does not fit falls back to the allocator used before. **It was measured through the library on a Mac (macOS arm64), warm, on generated text** (invented words; none of it a real library), and **only text with accented Latin letters gains**: ASCII text and Tamil-script text are unchanged (the first query is within 0.4 %, the same page faults), and **no index byte and no answer changed**. **No phone, Android, Linux or Windows** was measured; a later query runs the changed functions too, for each query word with a non-ASCII letter (its key, the key of the term equal to it, and its verb-form word, through `malloc`), and a later query is not different on any base; the memory is not changed (the lifetime peak of the physical footprint over the open and the first query is equal to 0.1 MiB on every base).
**The figures, each with its cell** (macOS arm64, 16 interleaved rounds of 0.13.14 and this version after one discarded, a new `cp -c` clone for each run with every file read whole just before, the 1-minute load 2.6 to 3.6 at every start; medians; the first query is a misspelled word, which scans the fuzzy candidates and so needs the keys). **Accented Latin text, 12,000 files of 1 to 3 KB (32,496 terms, half of them with an accented letter):** the first query 75.1 to 13.2 ms (set B 72.2 to 12.7), 49,093 page faults to 281. **Mixed text, 6,000 files (87,140 terms: accented Latin letters, German, Turkish, Tamil words, digits, 15 % of the terms not ASCII):** 57.2 to 15.6 ms (set B 57.1 to 15.8), 34,386 faults to 243. **Accented Latin text, 48,000 files (126,705 terms, half accented):** 293.6 to 51.1 ms (set B 286.8 to 51.4). **Unchanged:** ASCII text of natural word frequencies, 48,000 files (66,740 terms) 6.80 to 6.82 ms (+0.4 %, 626 faults both); prose (`scripts/gen_prose_corpus.py`, 48,000 notes, 3,115 terms) 11.69 to 11.69 ms; Tamil script, 12,000 files (32,092 terms) 6.13 to 6.11 ms. A later query (the median of queries 11 to 23) is not different on any base by more than the spread of the runs, and `ss_open` is the same. The key map (keys, offsets and term numbers, by a hash) is equal on 15 bases, and 320 queries on each of 14 of them (accented words, their unaccented forms, capitals, misspellings, two-word queries) return the same bytes as 0.13.14's; a fresh build of three folders (one accented, one mixed, one ASCII) is byte for byte the same.
**What changed**, in two functions of `zig/src/core/fold.zig`, and the hint's tests (S6-T53's follow-up, tests only): the read-ahead hint's tests now see the argument list (address, length, advice) of the one line that makes the call, recorded by a replaceable function in a test build; the function called is chosen at compile time, so that line is the one a shipped build runs, but what the system receives in a shipped build cannot be seen by a test. Two tests: the key map over 3,000 accented terms makes fewer than one allocation for every ten terms, and a term of 600 bytes, which takes the fallback (counted through the allocator), gets the key written out by hand. **Not changed, and not claimed:** terms longer than the buffer serves still allocate as before, and a term still costs about 0.67 microseconds of normalisation on the accented path (a fast path for Latin letters was not built), ASCII terms still go through the pass, and an update still writes the whole index again.

## 0.13.14 (S6-T53; contract 2.11.0; patch: a shorter update and a shorter open where the index files are not in the system's file cache, measured on a Mac; no API change)

**What this is, and what it is not.** An update and an open of an index now tell the system, once the index's section files are mapped, that the whole of each will be read (`madvise`, `WILLNEED`; one function, `snapshot_open.adviseWillNeed`, every result ignored). The gain is **where the index files are not in the system's file cache, and it was measured only on a Mac (macOS arm64), on a new clone of the index (a new file whose blocks the system had recently read, not a disk that was never read)**. **A warm update gains nothing** (the files in the cache: -0.8 to +0.4 % at forty rounds in three cells; sixteen rounds cannot resolve 1 %), and **a warm open is about 3 % (2 to 5 ms) shorter**. **No memory** is gained or lost: the lifetime peak of the physical footprint and the peak resident size are equal to 0.1 MiB in every cell (both builds, medians of 16 runs). **No phone, no Android, no Linux, no Windows** was measured: the call is compiled for the macOS, iOS and Android natives of the package and for Linux in the build's own targets, and has been timed on a Mac only (GitHub's Linux jobs run its tests). No Dart API, C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed: every file of every generation is byte-identical to 0.13.13's, by sha256 (64 update scenarios on 6,000 small files through `searchd` and the library, the six older-format fixtures and the two judged folders; 29 steps of update chains with both analyzers, the chunker's parameters, a damaged profile section, an index of 0.13.9, a case rename, `--allow-file-reads`, `--keep-generations 1` and one file of 10,484,736 bytes; no difference), and 40 queries over each of two indexes (24,000 and 48,000 small files) return the same bytes through the new library as through 0.13.13's.
**The figures, each with its cell** (macOS arm64, 16 interleaved rounds of 0.13.13 and this version, two sets on separate starts, a new `cp -c` clone for each run, the 1-minute load 1.7 to 3.1 at every start, a base of N small files of 1 to 3 KB of invented words (term-heavy text, about 150 new terms a file; S6-T54's entry in `docs/measured-baseline.md` says what natural text gives); medians, seconds, set A then set B). **`ss_apply_changes` with nothing changed, cold:** 24,000 files 0.317 to 0.278 and 0.317 to 0.276 (12.2 and 13.1 % shorter); 48,000 files 0.622 to 0.544 and 0.640 to 0.549 (12.6 and 14.2 %); each outside the spread of the runs. **`ss_open`, cold:** 24,000 files 107.4 to 89.9 and 107.9 to 90.5 ms (16 %); 48,000 files 202.7 to 168.4 and 203.3 to 168.7 ms (17 %); outside the spread. **Warm** (the clone read whole just before): the update with nothing changed 24,000 files 0.262 to 0.252 and 0.283 to 0.280 s, 48,000 files 0.529 to 0.517 and 0.528 to 0.517 s, and with 2,000 new files onto 48,000 0.782 to 0.764 and 0.797 to 0.798 s (+0.1 %), all inside the spread; `ss_open` warm 80.3 to 77.7 and 79.9 to 77.8 ms at 24,000, 148.3 to 143.5 and 149.7 to 144.6 ms at 48,000 (2.6 to 3.4 % shorter, outside the spread). **The first query after an open is about 0.5 % longer than with 0.13.13 and the next twenty about 0.5 % shorter, and neither is the read-ahead's doing** (the validation's three sets of forty rounds, warm: +0.44 to +0.52 %, 0.5 to 1.1 ms of 108 to 215 ms, and 0.4 to 0.6 % shorter; the review's three sets, warm at 24,000 and 48,000 files and cold at 48,000: +0.60 to +0.66 %). A build of the same code whose advice the system refuses shows the same against 0.13.13 (+0.45 to +0.62 % in the review's sets), and this version against that build differs by -0.22, +0.05 and +0.31 % on the first query, none of them significant: the difference follows where the library's code is placed, not the hint. The open's gain is the hint's alone (against that build 3 % warm and 17 % cold). **Memory:** the lifetime peak of the physical footprint is the same to 0.1 MiB in every cell (96.9 MiB for the update at 48,000 files with nothing changed, 54.97 at 24,000, 160.3 with 2,000 new files; 225.9 and 438.4 for the open's cell), and the peak resident size the same to 0.1 MiB (321.4, 172.0, 386.9, 318.2 and 617.2); `tests.test_library_memory` passes.
**What changed**, in two call sites and one function: `apply.zig`'s `mapOrRead` advises each of the five sections an update maps of the previous generation, and `snapshot_open.zig`'s `mapSection` each of the two a handle maps; a section that is read and not mapped is not advised. A refused advice changes nothing: no error path, no log line. Four tests behind `builtin.is_test` count the calls, check the range and the advice the function hands to the system (the whole mapped range, `WILLNEED`; a range of no length makes no call; the system call's own argument list is not seen by a test, a follow-up), and show that a refusal changes no byte written and no answer. **Not changed, and not claimed:** an update still writes the whole index again, whatever it changes; no function a query runs changed. The 96,000-file base, a phone of any kind, Android's resident size (where a mapped file's clean pages count) and the library at 200 new files were not measured.

## 0.13.13 (S6-T52; contract 2.11.0; patch: an update holds less in memory, a host's by up to a quarter, the command line's by up to 56 %; no API change)

The three natives are rebuilt from the source of S6-T52 on 0.13.12. No Dart API, C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed: every file of every generation is byte-identical to 0.13.12's, by sha256 (Part 1's sixteen cells of an update at 24,000 and 48,000 small files through `searchd` and through the library, two runs each, 224 file comparisons; 64 update scenarios on 6,000 small files, the six older-format fixtures and the two judged folders; fresh builds of S6-T49's four shapes, 56 file comparisons; no difference).
**What a host gains, and what it does not.** A host that calls `ss_apply_changes` with the changed files only gains from two of the three changes (the work tables released at their last reader; the previous generation's profile section mapped, not read), and only where the update's peak lies in the load of the previous generation and the encode: `ss_apply_changes` with nothing changed or one changed file onto 48,000 small files peaks at 96.9 MiB against 128.6 (macOS arm64, the lifetime peak of the physical footprint, two runs, through a Python 3 `ctypes` driver whose own 13.5 MiB are inside both figures, so the library's own part is 83.4 against 115.1), and onto 24,000 at 54.9 against 67.9. **With 2,000 new files it gains little**: 160.3 MiB against 171.4 at 48,000 (121.4 against 127.2 at 24,000), because there the peak is in the lexical build, which runs before the tables are released, and the driver's 36.7 MiB are in both figures. The third change, an unchanged file's text released at its hash, serves the command line and a host that names its files by path: `searchd index --update` read every file of the folder to hash it and held the text to the end of the call. A host that hands the library the changed files only never held that text and gains nothing from it. A host that names unchanged files by path (`file` content with `allowFileReads`) under a root that retains source gains as the command line does: `searchd apply --allow-file-reads` with 6,000 small files each named again unchanged peaks at 16.2 MiB against 31.4 (the review's measure, two runs; 28.0 with the first two changes alone), and under a root that retains no source, which a `local` root is by default, the third change does not apply (25.4 against 28.7).
What changed, in `apply.zig`'s write only: (E2) `Work`'s three tables (`files`, `initial`, `order`) live in the page allocator instead of the call's arena, so that `initial` goes back to the system after the counts and the other two when the profile section's inputs have been copied out of them, and all three on every way out of the write, an error return included; (E3) the previous generation's profile section is mapped read-only like its four other sections, released with them before the publish, and read as before where a map cannot be made; (E1) a file whose hash equals the previous one has its text freed at once, where it is the arena's last allocation, and the update takes that file's record from the previous source section as it does for a file it did not read. E1 releases only where the previous source section is `HYBSRC02`, holds the file's record, and the record's length and digest equal what was read (the comparison the build made before it carried the record, now made at the hash); the host's bytes, a move, the older form of the section, a root that retains no source, and a length or digest that differs keep today's path.
**What a command-line user sees** (`searchd index --update`, the same machine and counting, two runs each, the task's own corpora of invented words, nearly every token a new term; each update proved to be one): 99.9 MiB against 227.1 at 48,000 small files with nothing changed or one file changed (50.3 against 113.6 at 24,000), 107.7 against 228.9 with 200 new files (54.8 against 115.4 at 24,000), 140.6 against 245.8 with 2,000 new files (93.6 against 146.2 at 24,000). A fresh build is not meant to change and is not above 0.13.12's: 565.4 MiB against 572.6 at 24,000 small files, 1,068.2 against 1,082.7 at 48,000, 721.0 against 721.9 at 2,000 files of 20 to 60 KB, 113.6 against 113.6 for one file of 10,484,736 bytes (`searchd index`, two runs each).
**Time:** seven interleaved warm runs each of 0.13.12 and this version, after a discarded pair, medians (0.13.12 / 0.13.13): `searchd` at 48,000 files, nothing changed 1.42 / 1.36 s, 2,000 new 1.68 / 1.65 s; the library (the whole process, driver included) 0.70 / 0.71 and 1.00 / 0.99 s; `searchd` at 24,000 files with 2,000 new 0.91 / 0.91 s; a fresh build of 24,000 small files 3.72 / 3.70 s; the one-minute load average was 1.9 to 2.6 at the start of every set (the fifteen-minute 3.2 to 3.5). **Bytes written are unchanged** in every cell (193,949,093 at 48,000 files with nothing changed through `searchd`, 193,949,016 through the library).
**Not changed, and not claimed:** an update still writes the whole index again, whatever it changes (193.9 MB at 48,000 small files, an update that changes nothing included), and still costs what the index costs, not what the batch costs: the peak above still follows the size of the index. The library accepts an empty batch and writes a whole generation for it. At 2,000 new files the next gain is before the lexical build (releasing what it no longer reads), not measured here. The 96,000-file base, the library in Debug, a Dart or Swift host's own footprint and a phone were not measured.
The read path: no function a query runs on an opened index changed, and opening an index for search reads and maps what it did (the changed functions are `applyParsed`, `loadPrevious` and its helpers, `loadProfileSection`, `PreviousMaps`, the file loop of the write and a function that decides the release; none is called by a query); `searchd search FOLDER QUERY` builds the folder in memory before it searches, so it runs the changed build, and its output is byte-identical to 0.13.12's (four queries over 6,000 small files; its time was not measured).

## 0.13.12 (S6-T51; contract 2.11.0; patch: a fresh build of large files peaks up to 15.4 % lower; no API change)

The three natives are rebuilt from the source of S6-T51 on 0.13.11. No Dart API, C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed: every file of every generation is byte-identical to 0.13.11's, by sha256 (four fresh shapes through `searchd` and through the library, an update of 2,000 small files onto 24,000, and the update scenarios on 6,000 small files with both analyzers and the file-name sections on and off; two small shapes again with a Debug build of each).
What changed, in `apply.zig`'s build only: the fresh documents' token lists are allocated in an arena of their own and released once the lexical build's occurrence pass has read them (the arena is handed down by argument; the spilled streamed merge of an update is given none, because it can fall back to the in-memory merge, which reads the lists again). The guard of the distinct-term count handed to the dictionary map is set at the map's real limit (1,717,986,918), so that a count the standard map cannot take is ignored and cannot reach its capacity function's panic (no caller can pass one today).
**What a host sees:** a lower peak where the text is large. `searchd index`, macOS arm64, the lifetime peak of the physical footprint, two runs, the task's own corpora (invented words, nearly every token a new term): 572.6 MiB against 574.4 at 24,000 small files (47,995,245 bytes of text); 1,082.7 against 1,145.2 at 48,000 small files (95,924,044 bytes); 721.9 against 853.7 at 2,000 files of 20 to 60 KB (79,155,672 bytes); 113.6 against 115.5 for one file of 10,484,736 bytes. Through the library the gain is the same as through `searchd` (scratch builds of the same source with the 10,000-change cap raised; the lifetime high-water of the process's footprint, which includes what the host holds before the call, so the difference is the figure; two or three runs each): 1.8 MiB lower at 24,000 small files (660.0 to 660.2 against 661.8 to 661.9), 62.4 lower at 48,000 (1,244.2 to 1,244.4 against 1,306.7), 131.9 lower at 2,000 files of 20 to 60 KB (837.0 to 837.1 against 968.9 to 969.0), 1.9 lower for the one file (162.6 against 164.5 to 164.6). 500 files of 20 to 60 KB (19.0 MiB of text) through the committed libraries, the highest 5 ms sample over the start of the call (a noisy measure: two sets of five runs each, by two agents): 163.2 to 180.9 and 165.3 to 171.6 MiB against 195.8 to 215.4 and 195.5 to 215.4. Build time did not rise (seven interleaved runs each, medians 3.65 against 3.69 s at 24,000 small files, 5.56 against 5.58 s at 2,000 larger files); the bytes written are unchanged.
**Not changed, and not claimed:** an update's peak is unchanged (146.7 against 146.6 MiB for 2,000 small files onto 24,000, seven interleaved runs each). An update still costs what the index costs, not what the batch costs: at 48,000 small files one that changes nothing peaks at 227.1 MiB, takes 1.56 s and writes 193.9 MB, the whole generation again, and 24 calls of 2,000 files write 12.5 times the bytes of one fresh build (the table is in `docs/zig-engine-api.md`). The peak of a fresh build still follows the size of what one call is handed (about 10 to 13 times the text for this text); an open handle holds what it held. `searchd search FOLDER QUERY` peaks where it did (689.6 MiB at 24,000 small files, both builds).
The read path: no function a query runs on an opened index changed; `searchd search FOLDER QUERY` builds the folder in memory before it searches, so it runs the changed build, and its output is byte-identical to 0.13.11's (seven interleaved runs each, medians 3.74 against 3.77 s).

## 0.13.11 (S6-T49; contract 2.11.0; patch: a fresh build peaks 4 to 22.5 % lower; no API change)

The three natives are rebuilt from the source of S6-T49 on 0.13.10. No Dart API, C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed: every file of every generation is byte-identical to 0.13.10's, by sha256 (four fresh shapes through `searchd` and the library, an update of 4,000 files onto 24,000, the twelve slices of 2,000 files, updates over 6,000 small files with the file-name sections on and off, the six older-format fixtures and the two judged folders; two small shapes again with a Debug build: the one file of 10,484,736 bytes and 6,000 small files).
What changed, in `apply.zig`'s build only: the lexical build's `rank` and `fill` arrays are freed after the placement loop; the tokenizer's and the profile's scratch arenas of the chunk loop are freed when the loop ends; the dictionary map is made once at the number of distinct terms the chunk loop's interner already holds (handed down by argument; zero means not known, and a wrong count changes memory only, never a byte).
**What a host sees:** a lower peak. `searchd index`, macOS arm64, the lifetime peak of the physical footprint, two runs, all four shapes of the task's own corpora (invented words, nearly every token a new term): 574.4 MiB against 598.8 at 24,000 small files (47,995,245 bytes of text); 1,145.2 against 1,198.2 at 48,000 small files; 853.7 against 899.2 at 2,000 files of 20 to 60 KB (79,155,672 bytes); 115.5 against 149.1 for one file of 10,484,736 bytes. A fresh build of 28,000 small files: 684.1 MiB against 712.5. The real incremental update (`searchd index --update`, 4,000 small files onto an index of 24,000, whose path runs through the merge functions): 211.0 MiB against 215.7. Through the library (a Python host, the footprint over the start of the call, the committed library; one file just under 10 MiB in the test's text): ten runs 102.3 to 113.2 MiB against three runs of 0.13.10's library 128.3 to 147.8; 2,000 files of 20 to 60 KB, three runs each: 841.2 to 846.0 against 875.5 to 902.2. Build time did not rise (seven interleaved runs each, medians 3.68 against 3.90 s at 24,000 small files, 5.62 against 5.82 s at 2,000 larger files, 4.42 against 4.58 s for the rebuild of 28,000 files onto the index of 24,000); the bytes written are unchanged.
**Not changed, and not claimed:** the peak still follows the size of what one call is handed (11 to 13 times the text for this text); an open handle holds what it held. The real update gains little (4.7 MiB, 2.2 %), and a one-file update or one that changes nothing peaks within 0.1 MiB of 0.13.10's. `searchd search FOLDER QUERY`, which builds the folder in memory and searches it in one process, peaks where it did (689.6 MiB at 24,000 small files, before and after: the review's one run each).
The read path: no function a query runs on an opened index changed; `searchd search FOLDER QUERY` builds the folder in memory before it searches, so it runs the changed build, and its output is byte-identical to 0.13.10's.

## 0.13.10 (S6-T45; contract 2.11.0; patch: a file put at the name of any temporary the publish renames is no longer published; no API change)

The three natives are rebuilt from the source of S6-T45 on 0.13.9. No Dart API, C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed: the generation files of every call are byte-identical to 0.13.9's (sha256 of every file after every call, the three series through the library: 216 files, 0 different).
What changed: 0.13.9 made a write refuse to publish a file put at a section temporary's name before the rename, for the two section files of a write over an existing index only; the publish's other temporaries (`MANIFEST`'s, the source, file-name, state and profile files', a section built in memory, the copy fallback's own, the `INDEX-STATE.json` pointer) were renamed by name and a same-size file put at one of them was published (the review's RV-T3: the write reported success, the next open and write failed with `BadMagic`). Now every temporary a write renames is held open from its sync until the look before `MANIFEST` is done (so that no other file can take its inode number, which some Linux file systems give to the next file at once: ext4 is what GitHub's Linux jobs on the first build of this change point to; nobody here ran Linux; at most seven descriptors are held at once besides the scratch's two and the lease, and a write needs up to six more free descriptors than 0.13.9 did (0.13.9: three with the scratch, two without, measured on a fixture); short of them it fails as before with the previous generation whole), its name must hold that file (inode, size, and no second name) just before the rename and the final name just after it; a file that is not the write's own is written over (a no-replace rename: unlinked first) and the bytes are written again from memory, once; a second mismatch fails the write with the error a failed rename gives (`FileNotFound` before the rename, `PathAlreadyExists` after it). For `MANIFEST`, a replacing rename, the second write replaces the foreign file atomically (no unlink while it could be the generation in force); after a second mismatch the foreign file is unlinked. A file renamed into place and replaced before `MANIFEST` is written (the review's RV-T2) is looked at again just before `MANIFEST` (one `stat` a file) and written again if it is not the write's own. A second name of the engine's file (a hard link, or a link at the temporary's name pointing to one) counts as another file (the validation's V4). The opt-in `SEARCH_SIMPLI_APPLY_STAGES` line gains counts when there is something to say: `sweep_removed`, `sweep_failed` (leftovers the sweep removed or could not remove) and `publish_copies` (files written again after a failed identity check); no path is printed. A write's report has no new field.
**What a host sees:** nothing but the closed windows. **For hosts.** The rule stands unchanged: nothing may delete or replace an `ss-tmp-*.part` file while a write may be running. The identity is checked, not the bytes: a file changed in place, or put at a canonical name or at `MANIFEST` after the last look, is found by the checksum `MANIFEST` records for it when that file is next read: the documents and lexical sections at the next open (which fails), the file-name sections at the open or the first file-name query, the source section at its first read (`read_span` and `outline` answer `CAPACITY`) and at the next write (which fails), the state section only at the next write (which fails), and the profile section at each use (a damaged one is ignored and the next write writes it anew); the write may have reported success. After a foreign file has taken `MANIFEST`'s name by its replacing rename, a write that then fails before its second rename leaves that file at the name and removes its own new sections: every open and write then fails until the index is rebuilt (no unlink is added: a restored manifest stays readable that way). The `INDEX-STATE.json` pointer is always a replacing rename and is written after `MANIFEST`, so a second mismatch there fails a write whose generation is already published. On the atomic route the size of a file's identity is the bytes written: a temporary made longer or shorter through its name after the write is a mismatch. `publish_copies` counts every file written again, including a named section whose temporary failed its first look or vanished before the rename, the pointer's rewrites, and it is recorded when the write fails too.

## 0.13.9 (S6-T41; contract 2.11.0; patch: a file swapped in at a section temporary's name is no longer published; no API change)

The three natives are rebuilt from the source of S6-T41 on 0.13.8. No Dart API, C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed.
What changed: the publish of a write over an existing index checked, before it synced a section's file, that the temporary's name still held the file the write made, and then renamed by name; a file put at the name after the check and before the rename was published as the section, the write reported success and the index could not be opened (found by S6-T39's review). The check now follows the sync, and after the rename the final name must hold the file the write made; if it holds another it is unlinked and the section is written from the mapping, so what is published is the write's own bytes. This is for the two section files of a write over an existing index only. A temporary's name deleted in that instant no longer fails the write: the section is written from the mapping and the write publishes; any other error of the rename fails the write cleanly (the folder as before, `MANIFEST` untouched).
**What a host sees:** nothing but the closed window. **For hosts.** The rule stands unchanged: nothing may delete or replace an `ss-tmp-*.part` file while a write may be running; from 0.13.9, for the two section files of a write over an existing index, a file put at the temporary's name up to the rename is never published (the engine publishes its own bytes); the publish's other temporaries of that name shape (the manifest's, the copy's own) are renamed by name without that check, and the duty is unchanged for every such name. The file's identity (inode and size) is checked, not its bytes: a published file or the manifest changed in place or replaced afterwards is found by the checksum `MANIFEST` records for it when that file is next read: the documents and lexical sections at the next open (which fails), the file-name sections at the open or the first file-name query, the source section at its first read (`read_span` and `outline` answer `CAPACITY`) and at the next write (which fails), the state section only at the next write (which fails), and the profile section at each use (a damaged one is ignored and the next write writes it anew); the write may have reported success. The next write removes up to 64 such names a write (the header and the binding's comment said "every" before). A caller's own manifest that binds a name of that shape keeps the file only while its generation is the current one.

## 0.13.8 (S6-T39; contract 2.11.0; patch: a write over an existing index needs its two large sections' space once, not twice, and writes them once for the publish; no API change)

The three natives are rebuilt from the source of S6-T39 on 0.13.7. No Dart API, C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed: the index files of every call are byte-identical to 0.13.7's on the term-heavy, natural-word-frequency and larger-files series (72 files compared in each, none different), and the 42 damage cases give 0.13.7's results.
What changed: the merged lexical section and the documents section are now written once, into files named `ss-tmp-` plus 16 lower-case hexadecimal digits plus `.part` in the index folder, and the publish syncs and renames that same file into place (0.13.7 copied them into a second temporary). The publish checks by inode and size that the name still holds the file it wrote; if not, it copies from the mapping as 0.13.7 did. Every temporary the engine creates now has that name shape. At the start of every write the engine removes the regular files of that shape that the current `MANIFEST` binds to no section, up to 64 per write (a kill leaves at most two, so the next write removes them) (never a link, a directory or an older bare 16-digit name).
**The space is needed once.** Measured on a Mac at the twelfth call, the free space the call needs is the new generation once: 97.5 MB at the twelfth call of 2,000 small files of the term-heavy series (the size of the generation the call writes; the validator measured 97.5 MB in two runs, the builder's sampler 92.2 MB in one run; 0.13.7: 189.7 MB), 69.9 MB on the natural series (builder's run and the reviewer's generation size; the validator measured 66.4 MB; 0.13.7: 134.5 MB) and 190.0 MB on the larger-files series (builder; the validator 190.2 MB, the reviewer's generation size 190.5 MB; 0.13.7: 379.9 MB); the halving against 0.13.7 stands in every run. Bytes written 136.7 against 228.9 MB, 80.9 against 145.4 MB, 270.5 against 460.5 MB. Memory by the kernel's per-call maximum and time are unchanged (timing on a loaded machine: pooled medians of 21 runs within 0.958 to 1.006 of 0.13.7's).
**For hosts.** A kill can leave up to two `ss-tmp-*.part` files, each as large as one section; the next write removes them. Nothing may delete or replace `ss-tmp-*.part` while a write may be running (a deleted file, or one replaced before the publish's identity check, makes the publish copy the section from the mapping; but a file swapped in at the name in the instant after that check and before the rename is published as it is, the write reports success and the index then cannot be opened (the reviewer's test, a 54-byte documents file: `DocumentSectionSizeMismatch` at the next open and the next write); 0.13.7's own temporary had the same window. From 0.13.9 that window is closed: see 0.13.9). The next write removes up to 64 such names, not every one (a kill leaves at most two). An index must not live in iCloud Drive or any folder a tool syncs or backs up while a write runs. On macOS and iOS the rename is a hard link plus an unlink, so a kill between them can leave a second link to a published section; the sweep removes only the name. The engine does not use `F_FULLFSYNC` and this release keeps that strength.

## 0.13.7 (S6-T38; contract 2.11.0; patch: an update over an existing index rises 41 to 55 % less over its level before the call, no API change)

The three natives are rebuilt from the source of S6-T38 on 0.13.6. No Dart API,
C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed: the
generation files a write produces are byte-identical to 0.13.6's, by sha256 of
every file after every call (the three series through the library and `searchd`,
updates over 6,000 small files through both with `keep_generations` 1, 2 and
unlimited and the file-name sections on and off, Tamil text composed and
decomposed, an update that removes every file, and the six older-format index
fixtures).
What changed: a write that updates an index no longer holds the new
generation's two large sections (the merged lexical section and the documents
section) whole in memory before it publishes. They are written, as they are
produced, to scratch files in the index folder that are unlinked as soon as
they are open (a writer that is killed leaves none) and mapped read-only for the
publish, which is unchanged; the mappings are released as soon as the publish
has read them. The write also walks the previous lexical section once, not
twice.
**A write over an existing index needs more free space than before.** While it
runs, the index folder holds the new generation's lexical and documents sections
twice (in the scratch files, and in the publish's own temporary file) where
0.13.6 held them once, so the write needs free space for those two sections
twice where 0.13.6 needed it once. The extra, measured on a Mac (macOS arm64,
the write's own count of the bytes it wrote to scratch): 92.2 MB at the twelfth
call of 2,000 small files of the term-heavy series (lexical section 43.6 MB,
documents 48.6 MB), about 190 MB at the twelfth call of the larger-files series
(89.0 and 100.9 MB), 183.3 MB at the twenty-fourth call of the term-heavy series.
On a disk with less free space than that, the publish can fail with
`NoSpaceLeft` where 0.13.6 succeeded; the C library reports it as
`SS_ERR_INTERNAL` with the error's name in the message (read from the code; not
run through the ABI on a full disk). Nothing is lost when it does: the previous
generation is whole, nothing is published, and no scratch file is left (it has no
name), so the next write may succeed once space is freed. The write does not
redo itself in memory after such a failure. **A host on a small disk should check
the free space of the index folder before a large write.** If a scratch cannot be
made, written (a full disk) or mapped, the section is built in memory as in
0.13.6 and the write succeeds; that fallback is separate from the failure above,
which comes at the publish, after the scratch was made.
The scratch mappings are covered by the warning of 0.13.6: nothing may rewrite,
truncate, restore or sync the index's files in place while a write is running,
and a read error of the storage on a mapped file ends the process. A kill, or
a failed unlink, between a scratch file's creation and its unlink can leave
one empty file with a 16-hexadecimal-digit name in the index folder; it never
holds data (`docs/generation-lifecycle.md`, "The files of a generation").
Which error a previous generation that is damaged **and** refused earlier for
another reason (for example, the other analyzer asked for) reports may differ from
0.13.6's; nothing is published in either case.
What does not change: the rise still grows with the number of files in the
index (the twelfth slice's rise over the second's is 1.63, 1.98 and 1.04 times
on the three series below, 2.79, 3.36 and 2.32 before; the twenty-fourth over the
twelfth 1.53 times on term-heavy text), and about 2.3 MiB per 1,000 files of
per-file bookkeeping is still built. Figures: macOS arm64, a Python host calling
`ss_apply_changes` in slices (`keep_generations` 2, a handle opened and closed
after each), the kernel's per-call footprint maximum over the footprint before
the call, two runs each:

| the rise of the call | 0.13.6 | 0.13.7 |
| --- | --- | --- |
| twelfth slice, term-heavy text | 155.3 MiB | 91.0 MiB |
| twelfth slice, natural word frequencies | 129.0 MiB | 72.0 MiB |
| twelfth slice, files of 20 to 60 KB | 225.4 MiB | 101.2 MiB |
| twenty-fourth slice, term-heavy text | 305.0 MiB | 139.3 MiB |

**The write's time against 0.13.6's** (the median wall time of a call over seven
runs, 0.13.6's library and 0.13.7's interleaved in one set; the same calls as
the table above; macOS arm64, ReleaseFast; three sets, each started at a
one-minute load average under 6, which rose to 8.4 during each set; the swap was
nearly full, 40.7 to 42.6 of 42 to 43 GB used, other work was running on the
machine). The ratio of 0.13.7's median to 0.13.6's, set by set:

| the call | set 1 | set 2 | set 3 | all 21 runs pooled |
| --- | --- | --- | --- | --- |
| twelfth slice, term-heavy text (0.13.6: 560 to 580 ms) | 0.958 | 0.957 | 1.172 | 0.989 |
| twenty-fourth slice, term-heavy text (0.13.6: 899 to 1,011 ms) | 0.908 | 0.989 | 0.894 | 0.959 |
| twelfth slice, natural word frequencies (0.13.6: 274 to 338 ms) | 1.108 | 0.990 | 0.811 | 0.979 |
| twelfth slice, files of 20 to 60 KB (0.13.6: 1,068 to 1,114 ms) | 0.976 | 1.009 | 1.044 | 1.009 |

Each ratio moved by 0.1 to 0.3 from one set to the next on this machine, and a
single call ran up to 1.5 to 2 times the median in both libraries, so the sets
are read together: no series is slower than 0.13.6 by more than its limit in
two of the three sets (limits: 1.10 for the twelfth term-heavy slice, 1.05 for
the others), the pooled medians are 0.96 to 1.01, and no systematic slowdown
was seen. Measured by an independent run (the validator of S6-T38) on the
branch's libraries; not measured on a phone, Linux or Android.

## 0.13.6 (S6-T37; contract 2.11.0; patch: an update over an existing index rises about 31 to 44 % less over its level before the call, no API change)

The three natives are rebuilt from the source of S6-T37 on 0.13.5. No Dart API,
C ABI, contract (`contracts/` stays 2.11.0), index format or answer changed: the
generation files a write produces are byte-identical to 0.13.5's, by sha256 of
every file after every call (the twelve slices of the three series through the
library and `searchd`, updates over 6,000 small files through the library and
`searchd` with `keep_generations` 1, 2 and unlimited and the file-name sections
on and off, and two fresh builds), and, in the Zig suite, with each combination
of the four previous sections' mappings refused.
What changed: a write that updates an index no longer reads the previous
generation's documents, lexical, source and state files whole into memory; it maps
them read-only and private, decodes from the mappings, and unmaps them when the
new generation is built and before it publishes (a mapping the system refuses is
read, as before, for that section). The merge also gives each of its three parts
back as it copies it into the lexical section. What does not change: the new
generation's bytes are still held whole before they are written, and about
2.3 MiB per 1,000 files of per-file and per-document tables are still built, so the
rise of a write still grows with the number of files in the index (the twelfth
slice's rise over the second's is about 3.1, 3.7 to 4.0 and 2.5 to 2.7 times on the
three series below, where on 0.13.5 it was about 3.8 to 4.2, 4.3 to 4.8 and 3.5
to 3.7; four runs each, the builder's two and the validator's two);
`searchd`'s own copy of each file it walks is still kept. Figures: macOS arm64, a
Python host calling `ss_apply_changes` in slices (`keep_generations` 2, a handle
opened and closed after each), the highest footprint during the twelfth call over the
footprint before it, two runs each (the same in both):

| the twelfth slice | 0.13.5 | 0.13.6 |
| --- | --- | --- |
| 2,000 files of 1 to 3 KB onto 22,000, words of a 40,000-word vocabulary each followed by a number | 240.3 MiB | 155.2 MiB |
| the same size, words drawn with natural frequencies | 187.0 MiB | 128.9 MiB |
| about 8 MiB in 210 files of 20 to 60 KB onto 2,318 files | 403.0 MiB | 225.4 MiB |

and the committed test (`tests/test_library_memory.py`, the first row's slice: 155.1 MiB
in three runs against 239.8 on 0.13.5) holds it under 180 MiB. `searchd index --update`, twelve steps of a
growing folder of the same three corpora, peaked at 205, 179 and 316 MiB where
it peaked at 290, 237 and 493 (one run). **The duty of a host grows by a sentence:**
never let anything rewrite, truncate, restore or sync an index's files in place
**while a handle is open or while a write is running** (`docs/generation-lifecycle.md`;
the header's wording, which cannot change in a patch, still names the handle). A
storage read error on a previous section during a write now ends the process where the read
returned an error before; the write is still atomic.

## 0.13.5 (S6-T36; contract 2.11.0; patch: a fresh build peaks about 33 to 47 % lower, no API change)

The three natives are rebuilt from the source of S6-T36 merged with S6-T35
(0.13.4). No Dart API, C ABI, contract (`contracts/` stays 2.11.0), index format
or answer changed: the generation files a write produces are byte-identical to
0.13.4's, by sha256 of every file of every generation (fresh builds from 1 MiB
to 96 MB of text through the library and `searchd`, the twelve slices of 2,000
files, and updates, deletions, renames, an update that changes nothing and a
batch of additions over 6,000 files, over indexes with older lexical sections,
and over the two judged folders: 0 differences; and again on the merged tree).
The build holds less at its peak. What changed: the interner's tables are
freed as each doubling outgrows them, and the last one when the files have been
read; the tokens and the one copy of each term are freed once the lexical
section is encoded; the lexical build's second dictionary is freed as soon as
the occurrences are laid out; an occurrence is a 4-byte term number and then an
8-byte pair where it was 12 bytes; and the encoder's three working lists and
the base64 re-check of each file no longer sit in the call's arena. What does
not change: the files' text is still held beside the passages cut from it, and
the lexical build's other scratch is freed when it returns. Figures: macOS
arm64, a Python host calling `ss_apply_changes` once on an empty index, the
highest footprint over the footprint at the start of the call, a range where
more than one run was taken (the builders', the validator's and the rework's;
"before" holds the runs on 0.13.4 and the earlier runs on 0.13.3, whose fresh
build is the same code);
the text is words of a 40,000-word vocabulary each followed by a number, so that
nearly every token is a new term (the worst case for an index):

| one call on an empty index | before: runs on 0.13.4 and on 0.13.3 | 0.13.5 |
| --- | --- | --- |
| 10,000 files of 1 to 3 KB (19.1 MiB of text) | 384 to 399 MiB | 241 to 253 MiB |
| 24,000 files of 1 to 3 KB (45.8 MiB; the call cap raised in a scratch build) | 1,117 to 1,125 MiB | 593 to 596 MiB |
| 2,000 files of 20 to 60 KB (75.5 MiB) | 1,450 to 1,464 MiB | 878 to 898 MiB |
| one file of 10,484,736 bytes, one line | 194 to 219 MiB | 129 to 144 MiB |
| the same with line breaks | 184 to 210 MiB | 119 to 133 MiB |

`searchd index` peaks lower in the same proportion (24,000 small files 1,122 to
599 MiB, 2,000 files of 20 to 60 KB 1,476 to 899, 48,000 small files 1,198 on
0.13.5, not run on 0.13.4: it would pass this machine's limit), and on text with
natural word frequencies by 14 % (24,000 files 435 to 373 MiB, 48,000 files 866
to 745; the 435 and 866 were measured on 0.13.3 only). The build takes the same time (median of seven interleaved runs of
`searchd index`, 0.13.5 against 0.13.4: 1.01 at 1,000 and 1.03 at 2,000 files of 20 to 60
KB, 1.00 at 24,000 small files) and writes the same bytes. The twelfth slice of 2,000 files onto
22,000 peaks at 240 MiB over the start of its call (265 on 0.13.4): the highest
footprint over the footprint at the start of the call, in a Python host that
holds 438 MiB before that call, the same way on both. 0.13.3's own figure for
that slice, 326 MiB, was the footprint of the whole process in a host that held
38 MiB before it, and is not comparable with these.

What a host does not gain:

- The peak still follows the folder: about 13 times the text handed in on that
  vocabulary (24.5 times before) and 8 times on text with natural word
  frequencies; a host still bounds the text it hands to one call. A fresh build
  of 48,000 small files or of 2,000 files of 20 to 60 KB does not fit 400 MiB,
  and the peak grows with the text. Both are for a later task (a build that
  flushes sorted runs to scratch files and merges them).
- One call still takes at most 10,000 changes (`SS_ERR_CAPACITY`).
- An open handle holds what 0.13.4 gave (the decoded dictionary and posting
  lists, and the two large section files mapped: 211.5 MiB at 24,000 small
  files of invented words with a number, 29.5 MiB at 24,000 files of
  Zipf-weighted words; S6-T35's figures, and the index this build writes is the
  same bytes), and an update still writes a whole generation.
- Reads: this change touched nothing on the read path.

## 0.13.4 (S6-T35; contract 2.11.0; patch: an open handle maps the two large section files instead of reading them, no API change)

The three natives are rebuilt from the source of S6-T35. No Dart API, C ABI,
contract (`contracts/` stays 2.11.0), index format or answer changed: every
answer is byte-identical to 0.13.3's on the judged index (543 answers), on nine
indexes of 6,000 to 48,000 small files and 2,000 large ones (1,143 answers
each, of which 762 are the same error answer on the indexes without file-name
sections: 381 content answers each) and on 100 file-name questions in `both` and `filename` over an index
with file-name sections (200 answers). `ss_open` maps the documents and
lexical section files read-only and private and decodes from the mappings (the
checksum check still runs, over the mapping, before anything is decoded);
`ss_close` unmaps them. If a mapping is refused (the call fails, the file
system does not support it, the address space is short) the open reads the
section whole, as 0.13.3 did, and answers the same.

What a host gains, by corpus (macOS arm64, physical footprint of a fresh
process, one `ss_open`, 0.13.3 in brackets):

- 24,000 small files of invented words with a number (almost every term occurs
  once, the case that holds most; section files 92.9 MiB): **211.5 MiB**
  (299.3);
- 24,000 small files of Zipf-weighted words, as in text (section files
  66.7 MiB): **29.5 MiB** (91.1); 48,000 such files 58.1 MiB (181.2);
- 2,000 files of 20 to 60 KB (section files 144.5 MiB): **344.4 MiB** (488.5).

A second harness (the validator's, in another Python process) read 1.9 MiB
higher on every row after the open: 213.3, 31.4 and 346.3 MiB held. The figures
above are the builder's, and the memory tests of `tests/test_library_memory.py`
give 211.5 and 29.5.

The process's lifetime maximum over an open, 181 questions, 200 queries and a
close is lower in every case (313.6 to 225.8 MiB at 24,000 term-heavy files),
`ss_open` is faster (five-run medians: 83.3 against 90.7 ms at 24,000
term-heavy files, 13.3 against 20.3 ms at 24,000 text-like ones), and the
servers gain the same (`searchd serve` and `mcp`: 302.0 to 214.2 MiB, 93.8 to
32.2 MiB). A host that keeps one handle open while it writes peaks at 520.2
MiB against 600.4 at the twelfth slice of 2,000 term-heavy files (a Python
process), and holds 271.9 against 359.4 after it. Reads: no cell failed the
five-run timing rule in two repeated sets of 200 queries on a 24,000-file index
(one cell failed in a set and a different one in its repeat, at 2 to 5 ms
where 1 % is 20 to 50 microseconds), and the median query on the 2,000-file large index is 0.9 % faster. On queries
that return much text the cost was measured and its cause was not isolated: the
builder's probe of one query that returns ten chunks (14,086 bytes, 0.25 ms)
gave +2 to 4 %; the validator's figure for the 20 longest answers of each set
(15.9 to 387 KB) is between -0.8 % and +0.5 % at the median.

What a host does not gain:

- A handle still grows with the number of distinct terms: the dictionary and
  the posting lists are decoded at open (2.3 MiB for each MiB of section files
  on the term-heavy corpus, 0.43 on the text-like one; 421 MiB at 48,000
  term-heavy files). Keeping them encoded is a task of its own.
- The fresh build's peak and a write's reads of the previous generation are
  unchanged (a write still reads the previous sections whole; mapping them
  there was sized in scratch and not built).
- The resident size `ps` shows does not fall: the open reads every mapped page
  once for the checksum and the system counts them as resident; the physical
  footprint leaves them out (measured on macOS). Whether the iOS memory limit
  counts them was not measured; nothing was measured on a phone, Linux or
  Android.
- Under memory pressure the system may drop the mapped pages and a later query
  faults them back: 1 ms on a 31 ms pass of 200 queries with the file cache
  warm (measured by remapping the pages); with a cold file cache it is the
  storage's read time for the pages the queries touch, not measured.

The rule that comes with a mapping: the engine never changes a file under one
(every writer writes a section to a new name and links it, and a prune only
unlinks; an unlinked file stays readable through its mapping, tested), and a
host must not either. **Never let anything rewrite, truncate, restore or sync
an index's files in place while a handle is open**: close the handle first; a
sync or backup tool must be pointed away from a live index folder or work on a
closed one; keep the index on storage that stays. What is known if it happens,
by platform: on macOS (measured, pages resident from the open's check), after a
truncation to half or an overwrite in place of the same length the handle went
on giving the same answers, with no error and no signal; under memory pressure,
when pages are dropped and read again, the outcome was not measured and may be a
fault or changed bytes. On Linux and Android (from POSIX and the Linux manual,
not measured) a truncation can end the process with a bus error on the next
read of a page past the new end, and an overwrite in place may be read as the
changed bytes, which are not checked again after the open. A read error of the
storage after the open ends the process (from the mapping's semantics; not
measured) where 0.13.3's read at open returned an error; at the open itself it may too, because the check reads through the
mapping. **On a phone**, under a file protection class that locks with the
screen, a handle that is open when the device locks may end the process at its
next read (not measured); the default class on iOS, which Apple names Protected Until First User
Authentication (`NSFileProtectionCompleteUntilFirstUserAuthentication`), keeps
a file readable after the first unlock until the device restarts, as Apple
documents it, so it does not lock a file again (not measured on a device). The engine does not set or check the class.
`docs/generation-lifecycle.md` says it in one paragraph. A mapping that the
system refuses for any reason, whatever its error, takes the fallback above and
never undefined behaviour; the mapped bytes are read-only in the types.

Measured on macOS arm64 only. The libraries' sizes: macOS 2,045,560 B (0.13.3:
2,029,144 B), Android 2,061,616 B (2,059,120 B), iOS framework binary 2,006,328 B
(2,006,320 B). `native/SOURCE-SHA256` is restamped; `tool/check_native.sh`
passes.

## 0.13.3 (S6-T34; contract 2.11.0; patch: a write peaks lower and a closed handle gives its memory back, no API change)

The three natives are rebuilt from the source of S6-T34. No Dart API, C ABI,
contract (`contracts/` stays 2.11.0), index format or answer changed: the
generation files a write produces are byte-identical to 0.13.2's (checked over
twelve slices of 2,000 files, updates, deletions, renames, an update that
changes nothing and a batch of pending entries only: 0 differences in 1,161
files). Three changes, each its own step of the task:

- The core's build scratch no longer comes from Zig's `smp_allocator` (which
  keeps its slabs), so a library host that applies a folder in slices keeps
  nothing: 22.9 MiB above where it began after twelve slices of 2,000 files
  (0.13.2: up to 202 MiB above in a host that starts with a slice of 2,000
  files, 25 above in one that starts with two small notes: what `smp_allocator`
  kept depended on how the host started).
- `ss_open`'s handle takes what it loads from memory that is unmapped at
  `ss_close`. A host that opens and closes a handle after each write held
  954.7 MiB after eight slices in a Python process (0.13.2: the same, it was
  not covered); it now holds 61.0 MiB (the start: 14.0 MiB). The same loop in a
  Dart process went 996.8 to 224.4 MiB after eight slices.
- The merge is streamed: the previous lexical section is read term by term and
  the merged section is written as it is merged, so the previous index is never
  decoded whole and the merged one never exists whole. The peak of one write of
  2,000 small files onto 22,000 files (the twelfth slice) goes from 903 to
  about 326 MiB of physical footprint (725 to 325 in a host that starts with
  two small notes), and the write takes 13 % less time over the twelve
  slices. Every check the whole-index validation made is kept; all but two as
  a walk of what is written (that a term's frequency equals the length of its
  list, and that the lists are contiguous, hold by the construction of the
  writer and are not walked); a damaged previous section is refused with the
  error it was.
  A previous section older than `HYBLEX04` goes through the earlier path.

What a host does not gain:

- The peak still grows with the index, by about 20 MiB for each further slice
  of 2,000 small files on average (17.3 MiB over slices 2 to 12 and 21.5 over
  slices 13 to 24 of one run; 0.13.2: 65 to 77 MiB), single slices by up to
  about 40; it was 577.7 MiB at 48,000 files. The previous generation's files
  are read whole and the new ones are held beside them. Under 10 MiB a slice
  would need those read in windows; it is not done.
- A fresh build's peak is unchanged: one 6 MiB file of random words peaks at
  about 270 MiB, as before, and the first write of 2,000 files of 20 to 60 KB
  each (about 80 MB of text in one call) peaked at 1,819.5 MiB (the same files
  at 500 a call over six calls: 805.8 MiB, 1,738.7 on 0.13.2). A host bounds
  the text it hands to one call.
- **An open handle holds the decoded index**, about 348 MiB at 24,000 small
  files (growing by about 25 MiB a slice of 2,000), so a host that keeps one
  handle open across its writes pays that on top of the write's peak (with a
  handle kept open the twelfth slice peaks at 602.7 MiB in a Python process and
  771.9 MiB in a Dart one, and the process holds 361.8 and 531.2 MiB after it).
  A host that must stay small closes the handle before it writes.
- Reads: no cell failed the five-run timing rule against 0.13.2, on a 340 KB
  index (181 questions) and on a 24,000-file index (182 queries); that is what
  was measured, not a proof that reads cost nothing. The update cells of the
  measured baseline are within 6 % of 0.13.2's in time (one validator cell at
  10,000 files read +5.0 %, inside its own spread) and use a third less memory
  at 100,000 files.
- `ss_close` twice on one handle, or a call on a handle after `ss_close`, is
  undefined, as before; the handle's pages are now unmapped at close, so it
  usually faults where it used to abort in `free`. The header and the engine
  API document say that a handle's memory and a write's no longer come from
  `malloc`.

Measured on macOS arm64 only; Linux and the phone are not measured. The
libraries' sizes: macOS 2,029,144 B (0.13.2: 2,012,824 B), Android 2,059,120 B
(2,045,112 B), iOS framework binary 2,006,320 B (1,989,984 B).
`native/SOURCE-SHA256` is restamped; `tool/check_native.sh` passes.

## 0.13.2 (S6-T33; contract 2.11.0; patch: the natives give a write's memory back, no API change)

The three natives are rebuilt from the source of S6-T33. No Dart API, C ABI,
contract (`contracts/` stays 2.11.0) or index format changed. `ss_apply_changes`,
`ss_index_folder` and `ss_import_json` now take the memory they need to parse
the request and build the generation from an arena over
`std.heap.page_allocator` and destroy it when the call returns, so it goes back
to the system; before, the C allocator kept it (on macOS `malloc` keeps freed
large blocks resident) and a host process that applied changes one call after
another grew without a level. Measured on macOS arm64 (a Python process calling
`ss_apply_changes` through `ctypes`, one 1 MiB file per call): twenty different
files took the process from 20.6 to 33.5 MiB (0.13.1: 1,794.5 MiB at the
twentieth call), twenty identical files from 20.8 to
29.6 MiB (0.13.1: 56.9 MiB); eight different files grew it by 10.3 to 10.4 MiB
in 20 runs (0.13.1: 407.0 to 407.1 MiB in 3).

What a library host still keeps: the core takes its build scratch from Zig's
`smp_allocator`, which does not give its slabs back, so a process that scans a
folder in slices of 2,000 files holds 96 MiB with nothing open after 12,000
files and 242 MiB after 24,000 (about 15 MiB per slice, rising with the largest
index written; 0.13.1: 1,786 MiB after 20,000 files). That scratch is not
changed here (S6-T34). What it costs: the fresh pages the arenas map are new to
the process, so one small file per `ss_apply_changes` call onto an index of
20,002 documents takes 43.8 ms against 39.5 ms in 0.13.1 (about +12 %, 6,583
page faults a call against 76); no call of the growing-slices scan was slower.
The libraries' sizes: macOS
2,012,824 B (unchanged), Android 2,045,112 B (+2,960 B over 2,042,152 B), iOS
framework binary 1,989,984 B (unchanged). `native/SOURCE-SHA256` is restamped;
`tool/check_native.sh` passes.

## 0.13.1 (S6-T29; contract 2.11.0; patch: the natives are built ReleaseFast, no API change)

The three natives are built `ReleaseFast`, stripped, instead of `ReleaseSmall`
([ADR 0008](../../../docs/decisions/0008-how-the-library-is-built.md),
candidate F, the maintainer's choice of 4 Dec 2026). No Dart API, C ABI,
contract (`contracts/` stays 2.11.0), index format or answer changed. Measured:
every answer on S6-T29 Part 1's three 10k corpora (timing, prose, Tamil) and
in the test suites is what 0.13.0 gives; the index the ReleaseFast `searchd`
writes for those corpora is byte for byte 0.13.0's (S6-T29 Part 2, `diff -r`);
and this library updates an index 0.13.0 wrote (S6-T29 Part 2's NFR-12 run).
That indexes of earlier libraries open and update as before is argued from
the unchanged format, not measured. The natives are
larger: macOS 2,012,824 B (+769,584 B over 0.13.0's 1,243,240 B), Android
2,042,152 B (+820,192 B over 1,221,960 B), iOS framework binary 1,989,984 B
(+749,000 B over 1,240,984 B); zipped (deflate level 6, not an app store's
measure) +295,075 B on iOS and +312,348 B on Android. On macOS arm64 (S6-T29
Part 1's timed sets F and W on the same three 10k corpora, against 0.13.0's
source as committed) warm queries and finds are 24.8 to 62.3 % faster by group median, opens 32.0 to
37.3 % faster and a full index build 22.5 to 38.6 % faster.
`native/SOURCE-SHA256` is restamped; `tool/check_native.sh` passes.

## 0.13.0 (S6-T28; contract 2.11.0; minor: two new methods)

`SearchSimpli.profile` and `SearchSimpli.folderProfile` (`ss_profile`,
`ss_folder_profile`, [CAP-27](../../../docs/requirements/cap-27-a-profile-per-file.md),
[ADR 0007](../../../docs/decisions/0007-a-profile-per-file.md),
[`docs/profile.md`](../../../docs/profile.md)): what one file holds, and what
the files in scope hold, without reading them; read-only. The package accepts
exactly contract 2.11.0 and requires the two new symbols, so it is a minor
version; nothing else changes.

- **`profile(rootId, path, {roots, principalLabels})`** → `ProfileResult`
  with `profile`: a `FileProfile` (`rootId`, `path`, `kind`, `bytes`,
  `lines`, `scripts` as `ScriptShare`, `title`, `headings`, `terms`, `dates`
  as `ProfileDates`, `plainNumbers`, `amounts`, `table` as `ProfileTable`,
  `modifiedMs`, `contentHash`, `sameAs`), or null with the warning
  `not_profiled` for a pending file. An unknown or hidden file throws
  `SearchSimpliException` with `SS_ERR_NOT_FOUND`, as `outline` does.
- **`folderProfile({roots, pathPrefix, principalLabels})`** →
  `FolderProfileResult` (`files`, `notProfiled`, `kinds`, `scripts`,
  `folders` as `FolderCount`, `datedFiles`, `earliest`, `latest`, `terms`,
  `copyFiles`, `copyGroups`).
- `terms` are scored over the caller's visible scope, so a hidden file
  changes no answer (a test compares an index with hidden files against one
  without them).
- Both results carry `warnings`. Besides `not_profiled`, either may carry
  `profile_section_unusable`: the index binds a profile section the library
  could not use (missing, cut, damaged or incomplete, judged whole for every
  file it holds), so the records were made from the index's stored text with
  `modifiedMs` null. The answers are otherwise those of an index without the
  section; the next update writes a sound one.
- An index the library writes now holds a profile section
  (`profile-N.hybprf`), and a folder walk records each file's modification
  time in the state section. Every existing answer is unchanged, and an
  older library opens, searches and updates such an index.

## Contract 2.10.0, unchanged (S6-T26): a query's warnings on every interface

No new package version: the library, its bytes and what this package reads
are unchanged, and `QueryResult.warnings` is what it was. `ss_query`'s
`warnings` are now also given by `searchd`'s other interfaces for the same
request ([CAP-22](../../../docs/requirements/cap-22-field-warnings.md) FR-42):
last in `search_knowledge`'s result on `serve` (stdio and `--http`) and `mcp`,
last in the `--json` output of `query`, `evidence` and `search`, and, without
`--json`, one `warning:` line each on stderr with stdout unchanged. The
`warnings` description in `contracts/search-tool.schema.json`, which said
"ss_query only", is corrected as text; no field is added, so the contract
version does not move.

Two things a caller should know:

- **Most queries now write to stderr.** Without `--json`, a query that
  succeeds and has a warning now writes `warning:` lines to stderr, where
  before nothing was written. The exit code and stdout are unchanged. A script
  that treats any stderr output as a failure now fails. The verifier's table
  had 172 of 225 `query` runs, 172 of 225 `evidence` runs and 144 of 189
  `search` runs doing this. A warning line that cannot be written is dropped
  and never changes the exit code (rework 1).
- **The version does not say whether warnings are present.** `ss_version`
  and MCP `serverInfo.version` read 2.10.0 both before and after this
  change. Look for the `warnings` field itself.

## 0.12.0 (S6-T24; contract 2.10.0; minor: one new method)

`SearchSimpli.scan` (`ss_scan`, [CAP-25](../../../docs/requirements/cap-25-pattern-search.md),
[decision 0006](../../../docs/decisions/0006-pattern-search.md),
[`docs/scan.md`](../../../docs/scan.md)): every line of the visible files that
holds an exact string or matches a pattern, line by line over the retained
source bytes, read-only. The package accepts exactly contract 2.10.0 and
requires the `ss_scan` symbol, so it is a minor version; nothing else changes.

- **`scan(pattern, {...})`** → `ScanResult` with `hits` (`ScanHit`: `rootId`,
  `path`, `line`, `text`, `textTruncated`, `matchOffsets`, `before`,
  `after`), `caseApplied`, `filesMatched`, `filesScanned`, `filesCapped`,
  `bytesScanned`, `pendingFiles`, `notScanned`, `truncated`, `stopped`,
  `nextCursor`. New enums `ScanMode`, `ScanCase`, `ScanStopped`; new class
  `ScanContextLine`.
- **`\w` and whole words** use the analyser's word code points: letters and
  digits by category and the marks Mn and Mc, so a Tamil word is one word,
  and `_` is not a word character (`tide_pool` holds the whole words `tide`
  and `pool`).
- **Refusals** carry `SS_ERR_INVALID_ARGUMENT` (a pattern outside the subset,
  a field out of range, a cursor from another generation or request) or
  `SS_ERR_CAPACITY` (a generation without source bytes; one line that alone
  takes longer than `timeBudgetMs`).
- A folder scan with nothing prepared is on the command line only
  (`searchd scan --folder`); the library scans an open index.

## 0.11.0 (S6-T23; contract 2.9.0; minor: an additive report field and more files read)

`indexFolder` (and `searchd index`, `--update`, `searchd search`) reads every
file whose bytes are text, with any extension or none, not only the 19
extensions it read before (`text-sniff-v1`,
[decision 0005](../../../docs/decisions/0005-which-files-are-text.md),
[CAP-24](../../../docs/requirements/cap-24-which-files-are-text.md)). The
package accepts exactly contract 2.9.0, so it is a minor version.

- **`IndexFolderReport.notRead`** (`Map<String, int>`) and `notReadTotal`:
  the files the walk did not read, counted by kind, without paths:
  `bad_name` (a name no record can hold, such as `a\rb.md` or macOS's `Icon\r`),
  `image`, `audio`, `video`, `archive`, `document`, `font`, `program`,
  `database` (by extension, never opened), `binary` (a name outside the 19
  extensions whose first 8,192 bytes hold a NUL or more than 1 % control
  bytes, such as backspace or BEL). Only non-zero kinds; empty when none, and
  when a report has no `not_read` field. `toJson` writes it.
- **More files are read.** `README`, `TODO`, `.csv`, `.tsv`, `.log`, `.ini`,
  `.xml`, `.sh` and every other text file are indexed. A file of one of the
  19 extensions is read exactly as before: indexed when its bytes are valid
  UTF-8, whatever NUL or control bytes it holds, so an update drops no file
  0.10.x indexed. Files that are not UTF-8, and UTF-16 or UTF-32 with a byte
  order mark, stay `unreadable`.
- **A name with a carriage return or line feed** is counted under
  `bad_name`. Before, such a name with one of the 19 extensions (`a\rb.md`)
  failed the whole call with `InvalidPath`; other such names (macOS's
  `Icon\r`) were never read.
- **An index built before 0.11.0** opens unchanged; its next update with
  `update: true` adds the newly readable files (`added`) without a rebuild.
  A generation 0.11.0 publishes names the rule in its manifest meta
  (`readable`); 0.10.x opens it unchanged (the key is ignored), and an
  update by 0.10.x drops the newly read files again.
- **Not changed.** No new call, option, error code or C ABI function;
  `applyChanges` reads what the host names, as before; the index format
  version is unchanged; on folders of the 19 extensions holding text, answers
  are byte-identical (the three 10k corpora: shown in
  `docs/evidence/s6-t23/part2/answers-and-old-indexes.txt`).
- **Natives rebuilt:** macOS 1,007,784 B (0.10.0: 1,007,096), Android
  976,312 B (968,048; the example's copy identical), iOS framework
  1,005,112 B (988,232). `SOURCE-SHA256` restamped.

## 0.10.0 (S6-T21; contract 2.8.0; minor: a refusal that was not there)

A caller's own generation number must now be above the highest generation the
directory has any trace of (decision 0004). `importSnapshotJson` (and
`searchd import-json`, `searchd index --generation N`, `searchd init-demo`)
with a number at or below it is refused, and nothing on disk changes (but for
one case: in a directory with no `WRITER.LOCK` yet, such as a copied one, taking
the lock creates it, empty, as for every refusal under the lock). Before,
a free number at or below the current generation was published and `MANIFEST`
went back to it. No new call, field, error code or C ABI function; contracts
stay 2.8.0 (the schema's `generation` gains a description); the index format
is unchanged; answers and the read path are unchanged. Minor, not patch, because a
payload that was published before can now be refused.

- **The refusal.** `importSnapshotJson` throws `SearchSimpliException` with
  `ss_import_json: StaleGeneration: generation N is not above M, the highest
  generation in this directory (traces: ...); publish a higher number`. The
  C code is `SS_ERR_INVALID_ARGUMENT` (-1); `code` is null, as for every
  import failure (`ss_import_json` spells its failures without the
  `SS_ERR_<CODE>` part, and this function does not pass the integer on).
  The floor `M` is named, so a caller can renumber even when `MANIFEST` is
  lost and `open` cannot tell it the current generation.
- **Where.** The check runs under `WRITER.LOCK`, just before the publish, so
  an import numbered from an open that another writer overtook (two rebuilds
  with `keep_generations: 1` publishing 10 and 11 while the import numbered
  10 waits) is refused, not published again. Shown in the engine's tests
  (`zig/src/tests/cli_test.zig`, `abi_index_folder_test.zig`).
- **What counts.** `MANIFEST`'s generation, `INDEX-STATE.json`'s, and every
  canonical section file (`documents-`, `lexical-`, `filenames-`,
  `filename-lexical-`, `state-`); a `MANIFEST` that cannot be decoded counts
  as absent, its section files still count. A number above the floor whose
  name is taken by something else (a `source-N.hybsrc` leftover) is still
  refused with `PathAlreadyExists`.
- **Not changed.** `indexFolder` without a number, `update` and
  `applyChanges` choose their own numbers and never meet this refusal.

## 0.9.6 (S6-T20; contract 2.8.0; patch: a fix)

A full rebuild (`indexFolder` without `update`; `searchd index` without
`--update` or `--generation`) now chooses its generation number after it
takes `WRITER.LOCK`, and publishes under the same lease, as `update` and
`applyChanges` already did. No API change: the same calls, JSON fields,
error codes and C ABI; contracts stay 2.8.0; the index format is unchanged;
with no other writer, a rebuild chooses the same number as before.

- **The fix.** Before, the number was chosen first and the lock taken
  later. Another process that published in between made the rebuild fail
  with `PathAlreadyExists` (`SearchSimpliException`, message
  `ss_index_folder: PathAlreadyExists`) or, when it had also pruned that
  number's files (`keep_generations: 1`), publish a generation number
  already used, with `MANIFEST` going back to it. Now a writer that tries
  to publish after the rebuild has chosen its number is refused with
  `WriterBusy` (`ss_index_folder: WriterBusy` for another `indexFolder`;
  the same refusal as before for one that starts while the rebuild builds),
  and one that published earlier is seen: the rebuild takes the next number
  above it. Shown in the engine's tests with the other writer run inside
  the rebuild (`zig/src/tests/cli_test.zig`), not through Dart.
- **Which error comes first.** When two refusals apply at once, the
  writer-lock one now comes first: a directory with no generation number
  left (`NoFreeGeneration`) whose lock another writer holds answers
  `ss_index_folder: WriterBusy`. `NoFreeGeneration` is also found after the
  folder's files are read, not before.
- **Not changed.** A number the caller gives (`searchd index --generation`,
  `importSnapshotJson`'s `generation`) is published as given; one whose section
  files exist is refused with `PathAlreadyExists` and publishes nothing,
  and a free one below the current generation still moves `MANIFEST` back.

## 0.9.5 (S6-T17; contract 2.8.0; patch: a fix)

A full rebuild (`indexFolder` without `update`; `searchd index` without
`--update` or `--generation`) no longer fails when another process publishes
while it reads `MANIFEST` to choose its generation number. No API change:
the same calls, JSON fields, error codes and C ABI; contracts stay 2.8.0;
the index format is unchanged; a rebuild that no publish crosses chooses
the same generation number as before.

- **The fix.** A full rebuild chooses its number before it takes
  `WRITER.LOCK`. It took the size of `MANIFEST` from one open of the file
  and read the bytes through a second open by name, as `open` did before
  0.9.3. A publish that replaced `MANIFEST` with a longer one between the
  two made the engine's choice fail with `Truncated`, which `indexFolder`
  throws as `SearchSimpliException` with the message
  `ss_index_folder: Truncated` (read from the C ABI's code; reproduced in the
  engine's tests, not through Dart). It now reads the file it measured
  (0.9.3's read), and goes on with a number above every generation on disk.
  Reproduced by tests that run the publish between the two steps
  (`zig/src/core/manifest_read_test.zig`).
- **Not changed.** The number is still chosen before the writer lock. A
  publish by another writer after that read and before the lock can still
  make the rebuild fail with `PathAlreadyExists`, or, when that writer also
  pruned the chosen number's files (`keep_generations: 1`), make it publish
  a generation number already used, with `MANIFEST` going back to it. As in
  0.9.4.

## 0.9.4 (S6-T9; contract 2.8.0; patch: index format, one way)

Carries 0.9.3's fix. A smaller index: the incremental state names each
file's record in the source section instead of repeating its path, size
and SHA-256
(`docs/state-section-format-v3.md`: `HYBSTA03`), and the file-name catalog
no longer stores the stem and chunk id it can derive
(`docs/filename-catalog-format-v6.md`: record v6); manifest v2.6, flag
bits 8 and 9. No API change: the same calls, JSON fields, error codes and C
ABI; contracts stay 2.8.0; every answer is the same.

- **Smaller.** Measured on 10,000-file corpora, one generation: the state
  section 62.9 % smaller on generated notes (970,159 → 360,159 B) and the
  file-name catalog 37.2 % (780,036 → 490,036 B); the whole index 6.2 %
  less on generated notes (14,612,980 → 13,712,980 B), 3.6 % on English
  prose, 2.5 % on Tamil; 1.89, 1.79 and 1.25 times the text it holds.
- **Speed** (the verifier's five gated runs against 0.9.2, macOS arm64):
  opening an index no slower than 0.9.2 by the timing rule on any of the
  six corpora measured; the first `searchField: filename` query after an
  open 13.3 % to 33.1 % faster and the first `both` 1.5 % to 10.6 %
  faster; the first publish from the previous format 2.5 % to 4.4 %
  faster, one-file updates after it 2.8 % to 3.8 % faster, planning an
  update −1.3 % to +1.1 %. Not met in that set: three warm `find` queries
  on the generated-notes corpus, +11.9 to +34.5 µs (+4.3 % to +5.3 %)
  against a noise threshold of 10.0 µs. A second five-run set measured the
  same three at −1.8 to −6.0 µs, and none of its 25 `find` queries
  failed; the maintainer accepted them.
- **Migration, one way (the fourth, after 0.8.1's, 0.9.1's and 0.9.2's).**
  This library opens every index an older one wrote and answers the same.
  The first publish under it (an update, `applyChanges`, `indexFolder`)
  rewrites the index in the new format, one whole generation. **After that
  first publish, an older library (0.9.3 and earlier) cannot open the
  index** (`open` throws `SearchSimpliException`, its message
  `ss_open: UnsupportedFlags`; the index is left as it was) **and must
  rebuild it from the files** into a fresh directory. **An index directory
  is never shared between devices running different library versions.** To
  be able to roll back, keep a copy of the index directory from before the
  upgrade, or rebuild with the older library.
- **Natives rebuilt** from the merged source (`native/SOURCE-SHA256`
  `4bba15ab…`): macOS arm64 1,006,456 B, Android arm64 966,800 B, iOS arm64
  framework binary 971,424 B.

## 0.9.3 (S6-T13; contract 2.8.0; patch: a fix)

An open no longer fails when another process publishes while it reads
`MANIFEST`. With pruning (`keep_generations: 1`) an open can still fail
with `FileNotFound` when a publish and its prune land while it reads, as it
already could before. No API change: the same calls, JSON fields, error
codes and C ABI; contracts stay 2.8.0; the index format is unchanged; an
open that no publish crosses answers as before.

- **The fix.** `open` took the size of `MANIFEST` from one open of the file
  and read the bytes through a second open by name. A publish that replaced
  `MANIFEST` with a longer one between the two made `open` throw
  `SearchSimpliException` with the message `ss_open: Truncated`, where
  opening again succeeded. It now reads the file it measured, so it opens
  the generation that was current when it began, whole. Reproduced by a
  test that runs the publish between the two steps
  (`zig/src/manifest_read_test.zig`).
- A damaged `MANIFEST` fails with the same error as before.

## 0.9.2 (S6-T8; contract 2.8.0; patch: index format, one way)

A smaller index: the highlight offsets `find` reads are stored at one byte
per token (`docs/lexical-segment-format-v4.md`: content lexical section
`HYBLEX04`, manifest v2.5, flag bit 7). No API change: the same calls, JSON
fields, error codes and C ABI; contracts stay 2.8.0; every answer is the
same, highlights included.

- **Smaller.** Measured on 10,000-file corpora, one generation: the
  highlight offsets take half the bytes (2,351,372 → 1,155,727 B on
  generated notes), the whole index 7.6 % less on generated notes
  (15,808,625 → 14,612,980 B), 9.2 % on English prose, 3.3 % on Tamil;
  2.01, 1.85 and 1.28 times the text it holds.
- **Speed** (the builder's runs, macOS arm64; the verifier's five
  decide): opening an index 1.5 % to 4.1 % faster, memory after open up to
  3.2 MB lower; `find` as fast or faster. The first publish from the
  previous format, once, and one-file updates after it within 2 % of
  0.9.1's (−0.8 % to +1.8 % and −2.1 % to +0.7 %). Some warm
  `searchField: both` queries on English prose move by 10 to 25 µs with
  the build's code placement.
- **Migration, one way (the third, after 0.8.1's and 0.9.1's).** This
  library opens every index an older one wrote and answers the same. The
  first publish under it (an update, `applyChanges`, `indexFolder`) rewrites
  the index in the new format. **After that first publish, an older library
  (0.9.1 and earlier) cannot open the index** (`open` throws
  `SearchSimpliException`, its message `ss_open: UnsupportedFlags`; the
  index is left as it was) **and must rebuild it from the files** into a
  fresh directory. **An index directory is never shared between devices
  running different library versions.** To be able to roll back, keep a copy
  of the index directory from before the upgrade, or rebuild with the older
  library. An index from an older library whose highlight offsets are
  damaged (one its own `find` already refuses) is refused at that first
  publish, even when the damaged file is being removed (the index is left as
  it was), and must be rebuilt from the files (`indexFolder` without
  `update`): where only a removed file's offset table was damaged, 0.9.1's
  incremental publish published over it (S6-T10's note).
- **Natives rebuilt** (`native/SOURCE-SHA256` `2e203ac5…`): macOS arm64
  990,040 B, Android arm64 959,584 B, iOS arm64 framework binary 970,992 B.

## 0.9.1 (S6-T7; contract 2.8.0; patch: index format, one way)

A smaller index: each file's text is stored once. The chunk records keep
their text; the source section keeps only the bytes no chunk holds, and
`readSpan` and `outline` rebuild a file from its chunks and those bytes and
check its SHA-256 (`docs/documents-v5-source-v2-format.md`: documents record
v5, source `HYBSRC02`, manifest v2.4, flag bit 6). No API change: the same
calls, JSON fields, error codes and C ABI; contracts stay 2.8.0; every answer
is the same.

- **Smaller.** Measured on 10,000-file corpora, one generation: the index is
  36 % smaller on generated notes (24,793,305 → 15,808,625 B), 35 % on
  English prose, 44 % on Tamil; 2.17, 2.04 and 1.33 times the text it holds.
- **Open and reads.** `open` takes what it took (within 1 %); memory after
  `open` is 0.5–0.7 MB lower; the first `readSpan` on a handle is 42–76 %
  faster (it no longer checks the whole text area). A later `readSpan` or
  `outline` of a 1.1 MB file costs about 2 % more CPU (the rebuild), of a
  typical file the same or less.
- **Migration, one way (the second, after 0.8.1's).** This library opens
  every index an older one wrote and answers the same. The first publish
  under it (an update, `applyChanges`, `indexFolder`) rewrites the index in
  the new format. **After that first publish, an older library (0.9.0 and
  earlier) cannot open the index** (`open` throws `SearchSimpliException`,
  its message `ss_open: UnsupportedFlags`; the index is left as it was)
  **and must rebuild it from the files** into a fresh directory. **An index
  directory is never shared between devices running different library
  versions.** To be able to roll back, keep a copy of the index directory
  from before the upgrade, or rebuild with the older library.
- **The first publish costs a little more, once.** It writes every file's
  record in the new format: measured +3.0 to +4.7 ms (+1.7 % to +2.1 %) on a
  one-file update of the 10,000-file corpora (the verifier measured −0.28 %
  to +1.11 %). Later one-file updates are 4–11 % faster than 0.9.0's (they
  write less; the verifier measured 2.2–13.3 % faster).
- **Kept whole.** A file with no chunk, or with a chunk that is not an exact
  span of its bytes, is kept whole in the source section, as before:
  correct, but not smaller. Every chunker joins a chunk's lines with a line
  feed, so a chunk of two or more lines in a file with CR LF, a lone CR or
  another line break (VT, FF, NEL, LS, PS and the like) is not exact and that
  file is kept whole; a one-line chunk in such a file is still exact. A
  Markdown file drops a leading byte-order mark from its chunks; any other
  file starting with the mark keeps it in its first chunk and is kept whole.
- **`importSnapshotJson` is unchanged** (it writes the older format).
- **Natives rebuilt:** macOS 988,952 B (0.9.0: 971,064), Android 952,384 B
  (936,032), iOS framework binary 953,488 B (935,440).

## 0.9.0 (S6-T5; contract 2.8.0; minor: additive report entries)

Warnings under every search field (`docs/requirements/cap-22-field-warnings.md`).
Code written for 0.8.x compiles and behaves the same against 0.9.0; a query
with `searchField: both` or `searchField: filename` now fills
`SearchKnowledgeResult.warnings`, which was always empty for them.

- **Contracts 2.8.0** (`contracts/CONTRACTS_VERSION`). As before the
  package accepts exactly its own contract version: a 2.7.0 library is
  refused at `open` with `ContractsVersionMismatchException`, and the
  natives move with the package.
- **`both`.** The warnings `content` gives for the same request, in the
  same order and words, except that a word a visible file's name holds is
  not `queryTermUnmatched`. `queryTermExpanded` and `queryTermGrouped`
  name the words `both` searched.
- **`filename`.** Only `queryTermUnmatched`, for a word no visible file
  name holds: file names are never expanded or grouped, so no other term
  warning can appear.
- **The label wall.** A word only hidden files or names hold is reported
  exactly as an absent word.
- **Unchanged:** `content` answers, every warning code and field, the C ABI
  signatures and the index format (no rebuild).

## 0.8.1 (S6-T4; contract 2.7.0; patch: index format, one way)

A smaller index: both lexical sections are written in lexical format v3
(`docs/lexical-segment-format-v3.md`) under manifest v2.3 (flag bit 5,
`docs/manifest-format-v2.md`). No API change: the same calls, JSON fields,
error codes and C ABI; contracts stay 2.7.0; every answer is the same.

- **Smaller and faster to open.** Measured on 10,000-file corpora: the index
  is 23 % smaller on generated notes, 22 % on English prose, 10 % on Tamil;
  `open` 17–26 % faster; 7–15 MB less memory after `open`. Updates take the
  same time after the first (below). Queries and `find` stay within the
  timing rule's median bar (+0.010 ms, or +1 %) on every measured request
  but two `find` requests on Tamil text of about 3 ms, 0.011–0.017 ms
  slower; Tamil warm queries of 3–8 µs measured about 0.1–0.3 µs slower.
  The maintainer accepted this cost of code placement (S6-T4).
- **Migration, one way.** This library opens every index an older one wrote.
  The first publish under it (an update, `applyChanges`, `indexFolder`) rewrites
  the index in the new format. **After that first publish, an older library
  cannot open the index** (`open` throws `SearchSimpliException`, its
  message `ss_open: UnsupportedFlags`) **and must rebuild it from the files** into a fresh
  directory. **An index directory is never shared between devices running
  different library versions.** To be able to roll back, keep a copy of the
  index directory from before the upgrade, or rebuild with the older
  library.
- **The first publish costs a little more, once.** It rebuilds the file-name
  section: measured +8.5 to +18.8 ms (+4.8 % to +8.3 %) on a one-file update
  of the 10,000-file corpora; later publishes cost what they did.
- **`importSnapshotJson` is unchanged** (it writes the older format, byte for
  byte as 0.8.0).
- **Natives rebuilt:** macOS 971,304 B (0.8.0: 954,088), Android 932,864 B
  (919,840), iOS framework binary 935,584 B (935,256).

## 0.8.0 (S5-T8; contract 2.7.0; minor: ranking change)

Fewer misleading verb-form hits (`fold-groups-v3`,
`docs/fold-groups-v3.md`). Code written for 0.7.x compiles and behaves the
same against 0.8.0, but a query no longer finds the verb forms of another
word. Misspelling tolerance is unchanged (`fuzzy-v1`).

- **Contracts 2.7.0** (`contracts/CONTRACTS_VERSION`). As before the
  package accepts exactly its own contract version: a 2.6.0 library is
  refused at `open` with `ContractsVersionMismatchException`, and the
  natives move with the package.
- **Verb forms of another word are left out.** For a short word that
  doubles its last letter (`hop`, `car`), its `-ed`, `-ing` and `-es`
  without the doubling are not searched (`hoped`, `hoping`, `hopes` are
  `hope`'s); and `hoping` or `caring` is not searched as `hop` or `car`.
- **The report.** `SearchRetrieval.foldPolicyId` is `"fold-groups-v3"`;
  `SearchRetrieval.fuzzyPolicyId` stays `"fuzzy-v1"`. There is no new
  warning code and no new field.
- **No index format change.** Nothing is stored in the index; every index
  a 0.7.x library wrote opens and answers under the new policy with no
  rebuild. No C ABI signature changed.

## 0.7.0 (S5-T5; contract 2.6.0; minor: ranking change)

Verb forms in the word-form groups (`fold-groups-v2`,
`docs/fold-groups-v2.md`). A query word of 4 to 49 letters a-z (after
folding) is also searched as its `-ing` and `-ed` verb forms that a chunk
in scope or a visible file's name holds (`paint`, `paints`, `painted`,
`painting`; `hop`, `hopped`, `hoping`; `tidy`, `tidied`). Code written for
0.6.x compiles and behaves the same against 0.7.0, but a query now also
finds the other verb forms of its words.

- **Contracts 2.6.0** (`contracts/CONTRACTS_VERSION`). As before the
  package accepts exactly its own contract version: a 2.5.0 library is
  refused at `open` with `ContractsVersionMismatchException`, and the
  natives move with the package.
- **The weights.** A word no chunk in scope and no visible file's name
  holds takes its forms at full weight (and `fuzzy-v1` does not also run
  on it). A word the files hold takes a form at half weight, and only when
  the form is held by no more chunks than the word itself, so a word's
  group never takes a document frequency above the word's own through its
  verb forms.
- **The report.** `SearchRetrieval.foldPolicyId` is `"fold-groups-v2"`.
  The forms are listed in the `queryTermGrouped` warning's
  `SearchWarning.members`, in the group's order; there is no new warning
  code and no new field.
- **No index format change.** Nothing is stored in the index and nothing
  is kept between queries; every index a 0.6.x library wrote opens and
  answers the same way. No C ABI signature changed.

## 0.6.0 (S5-T4; contract 2.5.0; minor: ranking change and additive result fields)

Query-side folding and light stemming (`fold-groups-v1`,
`docs/fold-groups-v1.md`). A query word is also searched as the words of
the files in scope, and of the visible file names, that share its fold
key: case and compatibility forms folded (full-width letters, ligatures,
`ß` as `ss`), accents dropped from Latin letters (`café` and `cafe`), an
English plural taken off (`boxes` and `box`, `ponies` and `pony`, with a
short keep list such as `glasses`), and seven Tamil plural and case
suffixes taken off while two Tamil letters stay. Code written for 0.5.x
compiles and behaves the same against 0.6.0, but a query now also finds
the other forms of its words.

- **Contracts 2.5.0** (`contracts/CONTRACTS_VERSION`). As before the
  package accepts exactly its own contract version: a 2.4.0 library is
  refused at `open` with `ContractsVersionMismatchException`, and the
  natives move with the package.
- **The members.** Every word that shares the key and is held by a chunk
  in scope (roots, labels and the path prefix), or by a visible file's
  name under the prefix. The typed word first, then the most chunks in
  scope, then bytes. A word only hidden chunks or files hold is never
  used or reported. There is no cap on the members.
- **The scoring.** The members score as one word, as fuzzy-v1's do: one
  document frequency (the largest of theirs), and each chunk adds its best
  member's part, every member weighted 1.0. A file's title part does the
  same over the names. `both` uses the same groups for its body and title
  parts; `filename` is never grouped. `fuzzy-v1` runs only on the words
  that have no group. A query with no group ranks exactly as under 0.5.x.
- **New, nullable:** `SearchRetrieval.foldPolicyId` (`"fold-groups-v1"`
  whenever the lexical channel ran under `content` or `both` on an
  `analyzer-v2` index), `SearchWarningCode.queryTermGrouped` and
  `SearchWarning.members`: a word with a group gets a `queryTermGrouped`
  warning with the other words searched (the word itself left out). An
  unmatched word keeps its `queryTermUnmatched` warning, and its
  `queryTermGrouped` warning follows it; the grouped warnings of words the
  files hold come after every unmatched word's, in query order.
- **`ascii-alnum-v1` indexes** are not grouped and carry no
  `foldPolicyId`.
- **No index format change.** Nothing is stored in the index: the key map
  is built from the dictionary and the file names at the first grouped
  query on a handle (kept with the handle, freed at close). Every index a
  0.5.x library wrote opens unchanged, and nothing is rebuilt. No C ABI
  signature changed.
- **Natives** rebuilt on the Mac: macOS 936,792 B (0.5.0: 884,632),
  Android 910,944 B (858,224), iOS framework binary 917,904 B (865,096);
  `native/SOURCE-SHA256` is `81f9c76b…`.

## 0.5.0 (S5-T3; contract 2.4.0; minor: ranking change and additive result fields)

Misspelling tolerance (`fuzzy-v1`, `docs/fuzzy-v1.md`). A query word that
no chunk in scope and no visible file's name holds, written in Latin
letters and at least 5 code points long, is also searched as up to 3
dictionary words within one edit (5 code points) or two (6 or more), an
edit being an insertion, a deletion, a substitution or a swap of two
neighbours (optimal string alignment). The first letter is kept. Code
written for 0.4.x compiles and behaves the same against 0.5.0, but a
query with a misspelt word now finds what the right word finds.

- **Contracts 2.4.0** (`contracts/CONTRACTS_VERSION`). As before the
  package accepts exactly its own contract version: a 2.3.0 library is
  refused at `open` with `ContractsVersionMismatchException`, and the
  natives move with the package.
- **The words kept.** Fewest edits first, then the most chunks in scope
  (roots and labels; a path prefix decides membership, not the count),
  then bytes. A word only hidden chunks or files hold is never used or
  reported. A file-name word no chunk holds counts as one chunk.
- **The scoring.** The kept words score as one word: one document
  frequency (the largest of theirs), and each chunk adds its best word's
  part, weighted 1.0 at one edit and 0.5 at two. A file's title part does
  the same over the names. `both` uses the same words for its body and
  title parts; `filename` is never expanded. A query with no such word
  ranks exactly as under 0.4.x.
- **New, nullable:** `SearchRetrieval.fuzzyPolicyId` (`"fuzzy-v1"`
  whenever the lexical channel ran under `content` or `both` on an
  `analyzer-v2` index), `SearchWarningCode.queryTermExpanded` and
  `SearchWarning.expansions`: the typed word keeps its
  `queryTermUnmatched` warning, and a `queryTermExpanded` warning with the
  words searched, best first, follows it.
- **`ascii-alnum-v1` indexes** are not expanded and carry no
  `fuzzyPolicyId`.
- **No index format change.** Nothing is stored: the words are found at
  query time from the dictionary the index already holds. Every index a
  0.4.x library wrote opens unchanged, and nothing is rebuilt. No C ABI
  signature changed.
- **Natives** rebuilt on the Mac: macOS 884,632 B (0.4.0: 866,168),
  Android 858,224 B (842,272), iOS framework binary 865,096 B (846,680);
  `native/SOURCE-SHA256` is `8f73bf9c…`.

## 0.4.0 (S5-T2; contract 2.3.0; minor: ranking change and additive result fields)

The title field (`title-field-v1`, `docs/title-field-v1.md`). A file's
folder names (relative to its root, never the root id) and its file stem,
tokenized with `analyzer-v2`, are a short field scored with BM25 (k1 1.2,
b 0.75) times its coverage of the query's distinct terms, weighted 2.5.
The part joins the lexical channel. Code written for 0.3.x compiles and
behaves the same against 0.4.0, but rankings change wherever a query word
names a folder or a file.

- **Contracts 2.3.0** (`contracts/CONTRACTS_VERSION`). As before the
  package accepts exactly its own contract version: a 2.2.0 library is
  refused at `open` with `ContractsVersionMismatchException`, and the
  natives move with the package.
- **`content` (the default).** With a lexical channel (`lexical` or
  `hybrid` mode), each file's title part is added to its best in-scope
  chunk (an exact tie goes to the smaller chunk id), or, when no chunk of
  the file matches the body, to its first chunk; the channel's
  `candidate_k` cut comes after the sum. `ranking.lexical.score` is the
  body score plus that part.
- **`both`.** A score-level merge, one result per file: the file's best
  body chunk's BM25 plus its title part, ordered by score, then path, then
  chunk id. `candidate_k` is still validated (≥ `topK`) but cuts no
  channel before the sum. `ranking.lexical.rank` and
  `ranking.filename.rank` stay positions within each channel's first
  `candidate_k`; the scores are reported whenever positive, and
  `matchedIn` names a channel that scored the file. `filename` is
  unchanged.
- **New, nullable:** `SearchRetrieval.titlePolicyId` (`"title-field-v1"`
  whenever the lexical channel ran under `content` or `both`) and
  `SearchResultItem.titleScore` (`ranking.title.score`). Under `content`
  only the chunk that received its file's part carries `ranking.title`;
  under `both` every result does, with a null score when the file's title
  took no part.
- **Scope.** The title statistics (file count, average length, document
  frequency) are over the files the request can see: roots and labels
  narrow them, a path prefix does not.
- **No index format change.** The field is derived from a generation's
  records at its first `content` or `both` query on a handle, once per
  opened generation, and never at `open`. Every index a 0.3.x library
  wrote opens unchanged, and nothing is rebuilt. No C ABI signature
  changed.
- **Natives** rebuilt on the Mac: macOS 866,168 B (0.3.12: 843,240),
  Android 842,272 B (806,544), iOS framework binary 846,680 B (807,624);
  `native/SOURCE-SHA256` is `62c37f1f…`.

## 0.3.12 (S4-T18; contract 2.2.0; patch: the library's `memcpy`, no format or API change)

The library's `memcpy`, `memmove` and `memset` copy 16 bytes at a time.
They were `compiler_rt`'s `ReleaseSmall` versions, which move one byte per
loop step. No Dart API, C ABI, contract (`contracts/` stays 2.2.0), index
format or result changed: every section a generation writes and every
query and `find` page are byte for byte what 0.3.11 writes and answers. An
index any 0.3.x library wrote opens and updates unchanged, and nothing is
rebuilt. The natives changed (rebuilt twice on the Mac, byte-identical;
their bytes differ from 0.3.11's, two of the sizes happen not to: macOS
843,240 B, as 0.3.11's; Android 806,544 B against 805,744 B; iOS framework
binary 807,624 B, as 0.3.11's); `native/SOURCE-SHA256` is `7a8f13ff…`.

- **What `memcpy` was and is, per target.** Zig 0.16 links its own
  `compiler_rt` into every shared library and executable. In `ReleaseSmall`
  that `memcpy`, `memmove` and `memset` are byte loops, and they were the
  library's on every target. Each copy cost about one cycle per byte
  (0.3.11 on the 10,000-file corpus: 9,273,775 B in 2.06 ms warm, 4.5 GB/s).
  The library now links its own `fastmem` object (`zig/src/fastmem.zig`)
  into the macOS dylib, the Android `.so`, the iOS framework and `searchd`.
  Its `memcpy`, `memmove` and `memset` are hidden and nothing new is
  exported. They move 16-byte vectors, use overlapping windows for short
  lengths and the last bytes, and are exact for overlapping `memmove`
  ranges in both directions. A `ReleaseSmall` build compiles this one
  object `ReleaseFast` and stripped: in `ReleaseSmall` the machine outliner
  gave `memcpy` a stack frame and turned its 2–32 byte paths into calls,
  and most of the library's copies are that short (`find` makes 56,424 of
  1–15 B). `compiler_rt`'s three are no longer in any
  artifact. Zeroing still calls `libSystem`'s `bzero` on macOS and iOS; on
  Android it goes through the library's `memset`. `strlen` stays
  `compiler_rt`'s (two call sites, request strings).
- **The iOS framework's link** localizes `compiler_rt.o`'s three symbols
  before Apple's linker sees them (`tool/build_native.sh`, `nmedit -R`).
  Without that step, Apple's linker refuses the duplicate definitions.
  `tool/check_native.sh` checks that `memcpy` in all three natives moves
  16-byte registers and has no byte loop. The 0.3.11 natives fail that
  check.
- **On the 10,000-file timing corpus** (`ReleaseSmall`, interleaved with
  0.3.11's source, p50; the second figure is the same source with symbols
  kept, a second code layout): one changed file 47.5–47.7 → 39.5–40.4 ms
  with filename search off and 56.6–56.9 → 49.3–49.6 ms with it on
  (47.5–48.5 → 40.0–41.0 and 56.3–57.1 → 48.9–49.7); the full build
  637.4 → 587.6 ms off and 651.8 → 604.3 ms on (7.8 % and 7.3 %); `find`
  3.43–3.45 → 3.01–3.04 ms (3.41–3.43 → 3.00–3.02); `search_knowledge`'s
  content query 0.399–0.401 → 0.139–0.142 ms (0.396–0.399 → 0.137–0.142);
  the first query after a cold open 0.087–0.090 → 0.058–0.061 ms for
  content, 3.80–3.84 → 3.22–3.25 ms for filename and 3.92–3.93 → 3.30–3.32
  ms for `both` (3.19–3.21 and 3.25–3.28 in the second layout); the
  documents section's 9,273,775 B copy 2.02–2.08 → 0.141–0.145 ms warm
  (4.5 → 64–66 GB/s) and 2.43–2.49 → 0.60–0.62 ms cold. `ss_open`, `read_span`
  and `outline` are where they were (numbers in `docs/tasks/S4-T18.md`).

## 0.3.11 (S4-T17; contract 2.2.0; patch: reader only, no format or API change)

`find` ranks its hits by sorting a list of positions and checks scope by
pointer, so its time no longer depends on where the compiler puts a byte
loop. No Dart API, C ABI, contract (`contracts/` stays 2.2.0), index format,
writer or result changed: every `find` page and every query answers byte for
byte as 0.3.10 does, every section a generation writes is what 0.3.10
writes; an index any 0.3.x library wrote opens and updates unchanged and
nothing is rebuilt. The natives changed (rebuilt twice on the Mac,
byte-identical: macOS 843,240 B, 16,704 B larger than 0.3.10's 826,536 B
unsigned, from the `ReleaseSmall` outliner's layout, not from code size:
`__text` grew 640 B; Android 805,744 B; iOS framework binary 807,624 B);
`native/SOURCE-SHA256` is `2c401431…`.

- **The ranking sorts 4-byte positions.** Every kept hit is still ranked
  in full (score, root, path, start line, record number: a total order),
  but the sort moves positions into the candidate list and each hit is then
  copied once in rank order. Sorting the 64-byte hit records themselves
  moved each one a byte at a time, and the `ReleaseSmall` outliner made that
  a call per byte in some builds (0.3.10's). The full order is kept, not a
  bounded top page: `files` lists every file in the order it first appears
  in the whole ranking.
- **Scope by pointer.** The per-posting scope check took the engine
  (464 B) and the request (184 B) by value and copied both for every
  posting it checked; it takes them by pointer now, and so does the prefix
  expansion's per-term check.
- **On the 10,000-file timing corpus** (`find` `the`, words, 20 a page,
  `ReleaseSmall`, p50 of 30, two interleaved runs, two processes per build
  and run): 7.78–7.83 ms (0.3.10 as shipped) and 7.03–7.13 ms (the same
  source with symbols kept, a second code layout) → **3.42–3.45 ms in both
  layouts**; `ss_open`, the reads, the queries and the first query after an
  open where they were; `find`'s NFR-13 peak at 15,000 files on one handle
  61,221,729 → 60,915,647 B (numbers in `docs/tasks/S4-T17.md`).

## 0.3.10 (S4-T16; contract 2.2.0; patch: writer only, no format or API change)

One changed file no longer re-does every unchanged file in the writer's
`loadPrevious`, its documents pass and the documents encode. No Dart API, C
ABI, contract (`contracts/` stays 2.2.0), index format, reader or result
changed: every section a generation writes is byte for byte what 0.3.9
writes for the same files, and every query and read answers as 0.3.9 does;
an index any 0.3.x library wrote opens and updates unchanged and nothing is
rebuilt. The natives changed (rebuilt twice on the Mac, byte-identical:
macOS 826,536 B, Android 804,560 B, iOS framework binary 807,088 B);
`native/SOURCE-SHA256` is `1a7887aa…`.

- **The previous documents by range.** A generation the writer wrote keeps
  each path's records together and in path order, so each path maps to one
  range of the previous section (checked in the one pass that builds the
  map; any other generation, such as an `import-json` one, takes the list
  per path as before).
- **One walk where there were lookups.** `loadPrevious` sizes its tables
  once, fills the chunker and initial tables in one step, answers "has
  previous records" by one forward walk when the state's records ascend,
  and skips the records-not-in-state loop when the walk has matched every
  path.
- **No sort and no search for unchanged files.** The documents pass places
  each file the state put, still under its key with the same record slice,
  by its state position and merges in only the added, moved and re-put
  files (the result is the sort's); a file's previous source entry comes
  from a cursor over the section's table, which is in the same order.
- **The documents section is validated once.** `segment.encodeAllocV4`
  validates and sizes in one walk, allocates exactly and writes; the
  writer had validated every record twice and walked the vectors three
  times. Every refusal keeps its name.
- **On the 10,000-file timing corpus** (`ReleaseSmall`, one changed file,
  stage timers on, p50 of ten, two interleaved runs): the three stages
  20.4–20.6 → 8.6–8.7 ms; the call's stages 58.4–58.5 → 46.8–47.0 ms with
  the filename channel off and 67.3–68.1 → 55.7–55.9 ms on; the full build,
  `ss_open`, the first query after an open, the queries and the reads where
  they were; NFR-13 at 15,000 files on one handle unchanged. `find` (`the`,
  words, 20 a page) measures 5.84 → 7.79 ms with its code unchanged: its
  sort swaps 64-byte hit records a byte at a time, and in this build the
  `ReleaseSmall` outliner turns each byte into a call; S4-T17 takes the fix
  (numbers in `docs/tasks/S4-T16.md`).

## 0.3.9 (S4-T15; contract 2.2.0; patch: reader only, no format or API change)

The `both` and filename queries keep a bounded top `candidate_k` per channel
instead of sorting every scored file. No Dart API, C ABI, contract
(`contracts/` stays 2.2.0), index format, writer or result changed: every
query answers byte for byte as 0.3.8 does, every section a generation writes
is what 0.3.8 writes; an index any 0.3.x library wrote opens and updates
unchanged and nothing is rebuilt. The natives changed (rebuilt twice on the
Mac, byte-identical: macOS 825,976 B, Android 798,960 B, iOS framework binary
806,416 B); `native/SOURCE-SHA256` is `1f27e1b1…`.

- **A bounded selection, the same order.** Each channel (the body's best
  chunk per file, and the file names) keeps its top
  `min(candidate_k, candidates)` in a heap under exactly the order the full
  sort used (score descending, then path bytes, then the chunk id). That
  order is total over a channel's candidates, so the kept list is the full
  sort's first `candidate_k`, element for element; the fusion (equal RRF,
  k = 60), the `top_k` cut and the hit order are untouched.
- **Identical results.** The query capture's 2,762 queries and, asking every
  query also as `filename` and `both` at eight depths over the 10,000-file
  corpus and the family fixture, 16,490 queries are byte-identical to
  0.3.8's; a random test compares the selection with the full sort over 30
  corpora (64,082 candidates).
- **On the 10,000-file timing corpus** (`ReleaseSmall`, warm p50, filename
  channel on, 20 interleaved rounds, two runs): the `both` query 3.25–3.48 →
  0.49–0.53 ms (the body sort alone had been 2.38 ms, the filename sort
  0.60 ms), and its spread over 20 rounds 0.10–0.24 → 0.02–0.04 ms; the
  filename query 0.77–0.83 → 0.25–0.27 ms; `ss_open`, `find`, the reads and
  the content query where they were; NFR-13 at 15,000 files on one handle
  `both` 58,866,083 → 57,696,077 B and filename 58,503,099 → 56,986,061 B
  peak (numbers in `docs/tasks/S4-T15.md`).

## 0.3.8 (S4-T14; contract 2.2.0; patch: reader and writer, no format or API change)

A source section's line map is checked where its file is read, not for the
whole folder at first use and not at the writer's open. No Dart API, C ABI,
contract (`contracts/` stays 2.2.0), index format or result for an
undamaged index changed: every section a generation writes is byte for byte
what 0.3.7 writes for the same files, and every `read_span`, `outline` and
query answers as 0.3.7 does; an index any 0.3.x library wrote opens and
updates unchanged and nothing is rebuilt. The natives changed (rebuilt twice
on the Mac, byte-identical: macOS 843,640 B, Android 805,632 B, iOS
framework binary 807,648 B); `native/SOURCE-SHA256` is `7e628aad…`.

- **First use checks the section, not every map.** The first `read_span` or
  `outline` on a handle still checks the section's size, header, files
  table and checksum over the streamed text (so `index_status` moves from
  `unverified` to `verified` or `unavailable` on the same evidence) and
  bounds every line map by its varints, but walks no map against its bytes
  and builds no sparse line index.
- **Each read checks its one file.** A file's first `read_span` or
  `outline` on a handle checks its line map and encoding byte against the
  bytes it has just read and hashed, once per file per handle (one bit per
  file: 1,256 B at 10,000 files). A map that disagrees answers `capacity`
  "re-index required: source section unavailable (InvalidLineMap)" for that
  file alone; every other file answers and `index_status` stays `verified`
  (0.3.7 refused every file). The first request to such a file answers that
  message even where the size limit would otherwise refuse the span.
- **The writer's open bounds the maps instead of walking them.** A
  checksum-valid map that disagrees with its bytes (only a wrong writer
  makes one) is carried as it is and costs its one file until an update
  changes that file.
- **On the 10,000-file timing corpus** (`ReleaseSmall`, p50): the first
  `read_span` on a cold handle 9.3–9.8 → 1.26 ms; the open of the previous
  generation 20.7 → 10.7–10.9 ms; one changed file 68.4 → 59.0 ms with the
  filename channel off and 78.0 → 69.2 ms with it on (two interleaved runs
  of five); a file's first read on a handle about 0.13 ms per MiB more
  (0.58 against 0.44 ms for a 1,133,158-byte file), later reads unchanged;
  the full 10k build within 1 %; `ss_open`, `find` and the queries where
  they were (numbers in `docs/tasks/S4-T14.md`).

## 0.3.7 (S4-T13; contract 2.2.0; patch: writer only, no format or API change)

The writer's open of the previous generation checks each section once, and
the filename channel carries its lexical section when no path changed. No
Dart API, C ABI, contract (`contracts/` stays 2.2.0), index format, reader
or result changed: every section a generation writes is byte for byte what
0.3.6 writes for the same files; an index any 0.3.x library wrote opens and
updates unchanged and nothing is rebuilt. The natives changed (rebuilt twice
on the Mac, byte-identical: macOS 843,992 B, Android 806,928 B, iOS
framework binary 808,184 B); `native/SOURCE-SHA256` is `9f013deb…`.

- **The previous lexical section is decoded without its positions walk.**
  Its checksum is still computed and compared with the manifest's. A
  carried posting's position bytes are copied, not interpreted, and a
  checksum-valid section whose positions are wrong (only a wrong writer
  makes one) is still refused before anything is published: by the merge's
  checked walk (`InvalidLexicalSection`, the S4-T12 end-of-walk checks, now
  reachable from a file) or by the new section's own validation
  (`InvalidPositions`).
- **The previous source section's checksum is computed once.** Its line
  maps are still checked against their bytes at the writer's open, so a
  checksum-valid section with a wrong line map refuses the update
  (`InvalidLineMap`, nothing published).
- **The filename channel's lexical section is carried** when the update
  keeps every path, in order, with its labels: the previous
  `filename-lexical-N.hyblex` is copied after its size, checksum, kind and
  counts are checked; only the catalog is re-encoded. A rename, add, remove
  or label change, or a previous section that fails a check, takes the full
  build.
- **On the 10,000-file timing corpus** (`ReleaseSmall`, p50): the open of
  the previous generation 26.3 → 21.6 ms off and 26.2 → 21.0 ms on; the
  filename build and its check 12.8 → 4.7 ms; one changed file 73.8 →
  68.2 ms with the filename channel off and 91.0 → 78.0 ms with it on (two
  interleaved runs of five); the full 10k build unchanged (within 0.2 %).
  `ss_open`, `find` and the queries are where they were (numbers in
  `docs/tasks/S4-T13.md`).

## 0.3.6 (S4-T12; contract 2.2.0; patch: writer only, no format or API change)

Writing a lexical section validates it once. No Dart API, C ABI, contract
(`contracts/` stays 2.2.0), index format, reader or result changed: every
section a generation writes is byte for byte what 0.3.5 writes for the same
files; an index any 0.3.x library wrote opens and updates unchanged and
nothing is rebuilt. The natives changed (rebuilt twice on the Mac,
byte-identical: macOS 826,696 B, Android 802,816 B, iOS framework binary
807,648 B); `native/SOURCE-SHA256` is `ccb31963…`.

- **One validation per lexical section written.** The writers sized the
  section with `encodedLength` and then wrote it with `encode`, and each
  ran the whole index check; they now call one function that checks once,
  sizes, allocates and writes. Every refusal keeps its name; `encode` on
  its own still refuses an invalid index.
- **No hash set for a sorted dictionary.** A positional (`HYBLEX02`)
  dictionary must be sorted, so its duplicate check is one pass over
  neighbours; `HYBLEX01` (`import-json`, the filename channel's section)
  keeps the hash set.
- **The merge's end-of-walk checks refuse in every build.** Two checks that
  were Debug asserts in front of the same refusal (dropped by
  `ReleaseSmall`) are now plain refusals (`InvalidLexicalSection`). No file
  reached them: the decoder refuses such a section first.
- **On the 10,000-file timing corpus** (`ReleaseSmall`, p50): the lexical
  section's encode in one changed file 15.9 ms → 8.8 ms; one changed file
  80.6 ms → 74.3 ms with the filename channel off and 98.9 ms → 92.3 ms
  with it on (a second run 79.7 → 74.3 and 98.0 → 92.2); the full 10k
  build about 2.5 % faster. `ss_open`, `find`, the content and filename
  queries are where they were; the warm `both` query measured 0.44 ms
  slower in this build with no reader changed (numbers and the reason in
  `docs/tasks/S4-T12.md`).

## 0.3.5 (S4-T11; contract 2.2.0; patch: writer only, no format or API change)

One changed file costs less to write. No Dart API, C ABI, contract
(`contracts/` stays 2.2.0), index format, reader or result changed: every
section a generation writes is byte for byte what a full index of the same
files writes, as before; an index any 0.3.x library wrote opens and updates
unchanged and nothing is rebuilt. The natives changed (rebuilt twice on the
Mac, byte-identical: macOS 826,936 B, Android 802,768 B, iOS framework
binary 807,320 B); `native/SOURCE-SHA256` is `4a0db851…`.

- **The lexical section is carried, not rebuilt.** `apply_changes` (and
  `searchd index --update`) used to turn every unchanged document's
  positions back into one entry per token, sort the whole corpus again and
  re-encode every posting. It now merges the previous dictionary with the
  changed files' terms by bytes, keeps each unchanged posting with its
  document number remapped, and copies its position bytes as they are.
  On the 10,000-file timing corpus the lexical build of one changed file
  went from 33.8 ms to 4.9 ms (p50).
- **The source section keeps each unchanged file's record.** The SHA-256,
  the line map and the encoding byte of a file whose bytes did not change
  are copied from the previous source section instead of being hashed and
  scanned again; the bytes are still copied whole. Source line maps
  10.9 ms → 0.35 ms, SHA-256 2.7 ms → 0.03 ms.
- **One changed file, 10,000 files, p50 of five:** 122.1 ms → 77.8 ms with
  the filename channel off, 140.0 ms → 96.0 ms with it on (NFR-12's bound
  is 200 ms). `ss_open`, the queries, `find` and the full build are where
  they were (the numbers are in `docs/tasks/S4-T11.md`).

## 0.3.4 (S4-T10; contract 2.2.0; patch: no format or API change)

`read_span` and `outline` hold only the file they answer about. No Dart
API, C ABI, contract (`contracts/` stays 2.2.0), index format, writer or
result changed; an index any 0.3.x library wrote opens unchanged and
nothing is rebuilt. The natives changed (rebuilt twice on the Mac,
byte-identical: macOS 826,376 B, Android 793,184 B, iOS framework binary
790,512 B); `native/SOURCE-SHA256` is `b19b2725…`.

- **One handle's peak live bytes.** The first `read_span` or `outline`
  used to read the whole source section (every retained file's bytes) and
  keep it for the life of the handle. It now keeps only the section's
  header, files table and line maps (1,009,678 B at 10,000 files), reads
  the text once through a buffer of at most 1 MiB to check the checksum
  and the line maps, and then each call reads its own file's bytes and
  checks them against the file's SHA-256 (a mismatch answers `CAPACITY`
  "re-index required: source section unavailable
  (SourceFileSha256Mismatch)"). Measured with the engine's
  capped-allocator test, every operation in turn on one handle, filename
  channel on, highest peak: 10,000 files 51,053,247 B before, 43,739,911 B
  after; 15,000 files 71,326,060 → 61,221,469 B; 20,000 files 93,656,572 →
  79,207,415 B. At 15,000 files every operation on one handle now stays
  under the 64 MiB workspace cap (NFR-13).
- **Time.** The first `read_span` after an open is faster (it no longer
  copies the text); a later `read_span` or `outline` reads one file from
  disk instead of memory; `ss_open`, `find`, the queries and one changed
  file stay where they were (the numbers are in `docs/tasks/S4-T10.md`).

## 0.3.3 (S4-T9; contract 2.2.0; patch: no format or API change)

The open holds only what it reads. No Dart API, C ABI, contract
(`contracts/` stays 2.2.0), index format or result changed; an index any
0.3.x library wrote opens unchanged and nothing is rebuilt. The natives
changed (rebuilt twice on the Mac, byte-identical: macOS 826,344 B, Android
788,000 B, iOS framework binary 789,840 B); `native/SOURCE-SHA256` is
`d1240609…`.

- **The open's peak live bytes.** `ss_open` used to take one arena request
  for the documents and lexical sections plus a reservation for the source
  section and the filename sections it does not read, and the arena sized
  that block at about 1.5 times the request. It now allocates one exact
  block from the C allocator for what it reads (the manifest, the two
  sections, the tables decoded from them), and the source section and the
  filename sections get one exact block each at their first use; `ss_close`
  frees them. Measured with the engine's capped-allocator test (filename
  channel on, peak live bytes): 10,000 files 50,128,018 B before,
  33,567,893 B after; 15,000 files 74,149,978 → 49,138,697 B; 20,000 files
  98,275,150 → 64,782,850 B. At 15,000 files every operation, each on its
  own handle, now stays under the 64 MiB workspace cap (NFR-13).
- **Time.** `ss_open` at 10,000 files, the first `read_span`, the first
  filename query and one changed file stay where they were (the numbers
  are in `docs/tasks/S4-T9.md`).

## 0.3.2 (S4-T6; contract 2.2.0; patch: no API change)

A crash in `searchd`, not in this package's library. No Dart API, C ABI or
contract changed (`contracts/` stays 2.2.0); the three native binaries are
byte-identical to 0.3.1's, rebuilt twice on the Mac (macOS 825,736 B,
Android 787,216 B, iOS framework binary 789,304 B); `native/SOURCE-SHA256`
changes (`7762a23a…`) because the sources it digests changed.

- **The crash.** A release build of `searchd serve --allow-write`
  (`ReleaseSmall`, `ReleaseFast`, `ReleaseSafe`) answered `apply_changes`
  and then died with signal 11 on the next call that loads a table lazily
  (`read_span`, `outline`, `find`, `search_knowledge`, `list_files`),
  without a reply. Since S4-T1 (0.2.1) the reloaded generation kept an
  allocator that pointed at a freed `ArenaAllocator`; Debug builds never
  reuse freed memory, so every Debug suite stayed green. `searchd mcp` held
  the same dangling pointer into a stack slot.
- **The fix.** The served generation owns an arena on the heap that never
  moves (`rpc.Generation`); a reload opens the new generation, then closes
  the old one, files included (the old reload also left the old
  generation's section files open, one set per write).
- **A release library's handle after a write on the same directory**
  (the contract, now stated in `search_simpli.h` and tested in Debug and
  `ReleaseSmall` by `zig/tests/abi_test.c`): a handle opened before
  `ss_apply_changes` / `SearchSimpli.applyChanges` on the same directory
  keeps answering the generation it opened, also after the write prunes
  that generation's files (`keepGenerations`); close it and open again to
  see the new generation. The library path never had the defect: the same
  test passes against the 0.3.1 library in both build modes.
- CI now runs the engine tests, the C ABI harness and the Python suites
  against a `ReleaseSmall` build too.
- **The stamp moved once, the binaries did not (S4-T8).** `tool/source_digest.py`
  no longer digests the engine's test files (`zig/src/**/*_test.zig`, 19 files;
  none is built into the libraries), so `native/SOURCE-SHA256` changes from
  `7762a23a…` to `00794146…` with the three binaries byte-identical to the
  ones above. A consumer that keys on the stamp treats `7762a23a…` and
  `00794146…` as the same core.

## 0.3.1 (S4-T4; contract 2.2.0; patch: no API change)

The cheaper edit. No Dart API, C ABI or contract changed (`contracts/` stays
2.2.0); the natives are rebuilt (`native/SOURCE-SHA256` `db21322e…`).

- **Recovery state: one copy, binary.** Each generation's bound state section
  `state-N.hybstate` is now the `HYBSTA02` binary form
  (`docs/state-section-format-v2.md`): 970,159 B on the 10k timing corpus
  against 2,522,562 B of JSON (`HYBSTA01`). `INDEX-STATE.json` becomes a
  version 3 pointer to it (generation, analyzer, section file name; 94 B
  against 2,522,530 B), so a generation writes 970,253 B of state instead of
  5,045,092 B. Writers still accept a full version 2 `INDEX-STATE.json` and a
  `HYBSTA01` section, so directories written by 0.2.x and 0.3.0 open and
  update (the first update writes the new forms).
- **One changed file in the 10k index** (`applyChanges`, `ReleaseSmall`, five
  runs, p50): 123.2 ms without filename search (0.3.0: 147.7 ms) and 141.6 ms
  with it (0.3.0: 172.0 ms). The filename sections are byte-identical to
  0.3.0's; `open` (7.12–7.23 ms against 7.19–7.22 ms) and filename queries
  (p50 0.026 ms at 10k over RPC) are unchanged.
- **Rollback rule:** a 0.3.0 library still opens and queries a directory 0.3.1
  has updated, but refuses to update it (`SS_ERR_CORRUPT_SNAPSHOT`,
  `InvalidStateSection`); a library older than 0.3.0 refuses it at `open`, as
  before. Keep the previous directory (or rebuild one with the older library)
  to roll back to; never roll the library back over a directory 0.3.1 has
  updated and keep writing to it.

## 0.3.0 (S4-T2, PR #21; contract 2.2.0; minor: new public API)

PR #21 (the filename channel, recovery bound to the commit point, scoped
writers) integrated onto main after S4-T1. Everything below is additive: code
written for 0.2.1 compiles and behaves the same against 0.3.0.

- **Contracts 2.2.0** (`contracts/CONTRACTS_VERSION`). As before the package
  accepts exactly its own contract version, so a 2.1.0 library is refused at
  `open` with `ContractsVersionMismatchException`; the natives move with the
  package.
- **Filename search (CAP-16, `filename-field-v1`), opt-in.** New:
  `SearchField` (`content`, `filename`, `both`), `query(searchField:)`
  (filename and both need `mode: RetrievalMode.lexical`; anything else throws
  `ArgumentError`), `SearchResultItem.matchedIn`, `.basename` and
  `.matchSections` (`MatchSection*`: separate filename and content
  citations), `SnapshotStatus.filenamePolicyId` (nullable; set on enabled
  directories only), `ApplyChangesOptions.filenameIndex` and
  `IndexFolderOptions.filenameIndex` (nullable: omitted keeps a directory's
  setting), and `SnapshotInterchangeV2`. The channel is chosen when a
  directory is created: pass `filenameIndex: true` to the first
  `applyChanges` (or `indexFolder`) on a new, empty directory; an existing
  directory needs a fresh one rebuilt from every file's bytes, then a switch.
  A value that differs from the directory's setting raises
  `FilenameSettingMismatch`; a filename query on a directory without the
  channel raises `FilenameIndexUnavailable`.
- **Index format: manifest v2.2** (`docs/manifest-format-v2.md`). A
  filename-enabled generation sets manifest v2 flag bit 3 (same magic and
  version; PR #21's interim `HYBMAN03` is not written or read). Every
  generation `applyChanges` or `indexFolder` writes also binds its recovery
  state as its own section, `state-N.hybstate` (flag bit 4), which only the
  next writer reads; `open` never does. Indexes written by 0.2.0 and 0.2.1
  open and update. **Rollback rule:** a library older than 0.3.0 refuses
  every folder generation 0.3.0 writes (`UnsupportedFlags`, bit 4, with or
  without filename search), so do not roll the library back over a
  directory 0.3.0 has updated: keep the previous directory (or rebuild one
  with the older library) to roll back to.
- **Scoped writers** (RPC/MCP servers started with `--roots`/`--labels`)
  cannot declare roots, change label policy or read files; trusted Dart and C
  callers are unaffected.

## 0.2.1 (S4-T1; contract 2.1.0; additive)

- **`SnapshotStatus.source`** (nullable `String`): the source section's state
  from `ss_status`, `absent`, `unverified`, `verified` or `unavailable`.
  `SearchSimpli.open` no longer reads or checks the source section (nor builds
  the statistics and position tables); the first `readSpan`, `outline` or
  `listFiles` that needs it does, so a damaged source section surfaces there
  as `SS_ERR_CAPACITY` ("re-index required: source section unavailable …"),
  not at `open`. No ABI function changed.
- **Contracts 2.1.0** (`contracts/CONTRACTS_VERSION`): the status schema
  gains `source`. As before, the package accepts exactly its own contract
  version, so a 2.0.0 library is refused with
  `ContractsVersionMismatchException`; the shipped native libraries are
  rebuilt at 2.1.0.
- **Index format** (manifest v2.1, `docs/manifest-format-v2.md`): generations
  written by this release use XXH3-64 section checksums. Indexes written by
  0.2.0 still open and update (the first update writes v2.1); a 0.2.0 library
  refuses a v2.1 index (`UnsupportedFlags`).

## 0.2.0 (S3-T8; contract 2.0.0; breaking: an old library is refused)

The folder-knowledge release (CAP-19, series S3). The package version moves
from 0.1.0 to 0.2.0 because a native library older than this release is now
refused. The three shipped native libraries (macOS arm64, Android arm64, iOS
arm64 framework, 16 KiB aligned) are rebuilt from the same source
(`native/SOURCE-SHA256`), and the details below (added by S3-T4) are what
changed.

- **Six new ABI functions** (`zig/include/search_simpli.h`, contract 2.0.0):
  `ss_find`, `ss_outline`, `ss_read_span`, `ss_list_files`, `ss_roots` and
  `ss_apply_changes`. The ten functions of contract 1.x keep their signatures.
- **Contracts 2.0.0** (`contracts/CONTRACTS_VERSION`), a major: new methods and
  result fields, old requests keep working.
- **New Dart methods** on `SearchSimpli`: `find`, `outline`, `readSpan`,
  `listFiles`, `roots`, and the static `SearchSimpli.applyChanges`
  (alongside `open`, `status`, `query`, `evidence` and the static
  `indexFolder`).
- **New exception behaviour:** `ContractsVersionMismatchException` is thrown by
  `SearchSimpli.open` and `SearchSimpli.applyChanges` when the library reports
  another contract version or lacks one of the six functions.

## Contract 2.0.0 (S3-T4)

- **Requires a native library at contract 2.0.0.** `SearchSimpli.open` and
  `SearchSimpli.applyChanges` throw `ContractsVersionMismatchException` for
  an older library (it reports another version, or lacks `ss_find`,
  `ss_outline`, `ss_read_span`, `ss_list_files`, `ss_roots` or
  `ss_apply_changes`).
- New: `find`, `outline`, `readSpan`, `listFiles`, `roots` on `SearchSimpli`,
  and the static `SearchSimpli.applyChanges`, with typed results
  (`FindResult`, `FindHit`, `OutlineResult`, `SpanResult`, `FileListResult`,
  `ListedFile`, `RootsResult`, `RootInfo`, `ApplyChangesReport`,
  `ApplyChangesOptions`, `FindMode`, `FileStatus`, `ResultScope`,
  `ResultWarning`). Each result keeps the engine's JSON as `json`.
- `query` and `evidence` take `roots`; evidence items carry `rootId`,
  `sectionPath` and `neighbours` (`EvidenceNeighbours`, `ChunkRef`).
- `SnapshotStatus` gains `files`, `pending`, `truncated`, `roots`,
  `pendingPaths`, `hasSource`, `hasPositions`, `chunkers`; its counts are
  now over the default scope (every root, no labels), so a labelled file is
  not counted.
- `SearchSimpliException.code`: the `SS_ERR_*` name in the message.
- Bindings regenerated from `zig/include/search_simpli.h` (`ffigen`);
  native libraries rebuilt.

The consumer app regenerates its `search/contracts` Dart types at its pin
bump to this contract.

## Contract 1.2.0 and earlier

See `PROJECT-STATE.md` and the task files in `docs/tasks/` (S1-T2 onwards).
