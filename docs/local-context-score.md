# Local-context score: the cases

Status: S7-T1, built 6 Dec 2026 and reworked once the same day (rework 1, after the review): the folder, 58 cases in
eleven families and 25 sub-types, the split rule, the freeze and their tests.
Plan:
[local context retrieval](plans/2026-12-06-local-context-retrieval-plan.md), "What the new suite asks". Task:
[S7-T1](tasks/S7-T1.md).

The [text-search set](text-search-score.md) (181 questions over one folder) measures whether the right passage comes
back. It cannot ask about scope (one given file, a path prefix), filters (what kind a file is, when it changed),
coverage (the answer lies in a file that could not be read), large files, or a file name that fits where the text
does not support the claim. This set asks those. It runs no engine: the scorer and the baseline are S7-T2. The 181
are not touched.

## What the set is

| Piece | File | What it does |
| --- | --- | --- |
| The folder | [`scripts/gen_local_context_corpus.py`](../scripts/gen_local_context_corpus.py) | writes the invented folder from seed 4417, the same every time, with a plan of modification times, two unreadable files and two large files |
| The cases | [`scripts/local_context_cases.py`](../scripts/local_context_cases.py) | holds the hand-written cases; computes line numbers from anchors and coverage from the plan and the scope; writes the two fixtures |
| The cases file | [`fixtures/local-context/cases.json`](../fixtures/local-context/cases.json) | `local-context-cases-v1`, version 2: the cases as computed |
| The freeze | [`fixtures/local-context/case-digests.json`](../fixtures/local-context/case-digests.json) | one sha256 per case and per check |
| The tests | [`tests/test_local_context_cases.py`](../tests/test_local_context_cases.py) | 48 tests, about 14 seconds |
| The evidence | [`docs/evidence/s7-t1/plants.txt`](evidence/s7-t1/plants.txt) | each planted fault and the tests that failed |

**The folder** is a small boat club (`club/`: membership lists, a moorings table, committee minutes, a maintenance
log, safety notices, a handbook, the booking page's logs, a little source code and configuration) and one member
family (`home/`: notes, lists, bills, and notes in Tamil). The two top folders hold deliberately parallel facts with
different values (a boiler service, a door code, an insurance renewal date), for the path-prefix cases. Every name,
firm, address and number is invented; phone numbers are in the 01632 960xxx range, web addresses and host names end
in `.invalid`, and no real place is named.

Shapes, as measured on the generator's plan:

- 198 paths: 196 small files (113,163 bytes together) and 2 large files; 130 under `club/`, 68 under `home/`; folders
  up to four deep;
- by extension: 102 `.md`, 58 `.txt`, 14 `.log` (two of them the large files), 8 `.csv`, 5 `.tsv`, 2 `.yaml`,
  2 `.py`, and one each of `.json`, `.toml`, `.js`, `.html` and `.bin`; 2 files with no extension;
- 6 files with Tamil names (in `home/ta/`), and Tamil passages inside an English-named note and the May minutes;
- every path has a planned modification time (a date in 2025 or 2026) except five, which stand for a host that
  recorded no time; on disk those five get 1 Jan 2000 (946684800) and the plan says so. **A file's time is never
  earlier than the latest full date written in its text, and the older copy of a pair of copies has the earlier
  time** (`PAIRS`); a filter on modification time and a filter on dates in the text are therefore different things,
  and some cases are built to show it (below);
- two unreadable files (`chmod 000`): `club/finance/treasurer-private.md` and `home/health/clinic-letter.txt`;
- two large files, written line by line from the seed and never held whole in memory: `club/logs/booking-2026.log`
  (11,534,336 bytes, over the engine's 10 MiB default cap, so `too_large`) and `club/logs/pontoon-sensor.log`
  (3,145,728 bytes, under it). Each has sentinel lines that occur nowhere else: on the first line, on the line holding
  byte offset size/2, and on the last line. The 11 MiB file has two more, on the lines holding a quarter and three
  quarters of its size; the 3 MiB file has a fourth whose line holds byte 1,048,576 with bytes on both sides;
- two files that are not text. `club/photos/slipway.bin` (2,048 bytes with NUL bytes) stays as what it is: the engine
  skips a `.bin` by its extension as a program file, so it never makes coverage incomplete and no case names it.
  `club/slipway/slipway-survey.txt` has a text name over bytes that are not text (NUL bytes, invalid UTF-8, and one
  ASCII line the case cites); it is the `not_text` file. What today's engine says about such a file is S7-T2's to
  measure;
- one long file, `club/history/club-handbook.md` (about 13 KB of prose with headings), with two pairs of facts, each
  pair at least 6,000 bytes apart, so that a byte budget bites.

**Tamil names.** Two names hold a vowel sign with a canonical decomposition: `கொள்ளு-ரசம்.md` is written to disk in
composed form (NFC), text included, and `கோழி-குழம்பு.md` in decomposed form (NFD), its text included. No two names
differ only by normalization or only by letter case, since macOS treats such names as one file. The query of the
first case is typed decomposed and that of the second composed, so in both the query's bytes differ from the bytes on
disk and are equal after NFC (a test proves it, with the name as `os.listdir` returns it).

## The families

58 cases: 51 use `search`, 7 use `scan`. Sub-types are recorded in each case's `subtype`.

| Family | n | Sub-types (cases) | A case is |
| --- | ---: | --- | --- |
| `one-file` | 6 | `plain` 5, `heading` 1 | a question about one named file; the same words also occur in a sibling, which must not be cited; the `heading` case wants the section under one heading of a Markdown file |
| `path-prefix` | 6 | `club` 2, `home` 3, `boundary` 1 | a fact stated in both `club/` and `home/` with different values; `scope.path_prefix` names one; the `boundary` case scopes `club/safety/` while the lookalike lies in `club/safety-archive/` |
| `kind` | 5 | `kind` 5 | asks for a file by what it is: `scope.kind` is one of the profile kinds (`table`, `log`, `structured`, `source`, `prose`), and a file of another kind holds the same words |
| `time-range` | 5 | `with-no-time` 4, `without` 1 | "files changed between two times": `mtime_from` and `mtime_to` are inclusive, in seconds, UTC; `with-no-time` means a file with no time also holds the query's words, `without` that none does (`not_filterable` always lists all five); a file inside the window answers, one outside must not be cited; the five files with no time are listed apart as `not_filterable` |
| `name-vs-body` | 6 | `silent` 3, `opposite` 3 | the file name fits the question; the text does not state the fact (three navigation cases: no evidence exists, the named file is navigation) or states the opposite of what the name suggests (three: the passage is the evidence) |
| `literal` | 5 | `search` 2, `scan` 3 | a code, an error string with punctuation, an amount, part of a word, a code in a log folder; the question gives the literal and asks what stands with it |
| `multi-source` | 6 | `within` 3, `across` 3 | two facts, in two places of one file (the handbook twice, the regatta plan once) or in two files; the minimum spans together are under 2,000 bytes; `multi-source-01`'s question names its year (2026) because the year decides between the notice and its 2025 copy |
| `incomplete` | 5 | `unreadable` 2, `too_large` 2, `not_text` 1 | the answer lies only in a file that cannot be searched today; `parts` name the lines in it |
| `negative` | 5 | `absent` 2, `near-miss` 2, `unscoped` 1 | nothing in the folder answers (see below) |
| `large-file` | 4 | `over-cap` 3, `under-cap` 1 | `scan` with `scope.file`: the first, middle and last sentinel of the 11 MiB log, and the edge sentinel of the 3 MiB log |
| `two-scripts` | 5 | `tamil-query` 2, `latin-query` 1, `tamil-passage` 2 | a Tamil-named file asked for in Tamil (one query decomposed, one composed), in Latin letters, and an English-named file with a Tamil passage |

**The three negative sub-types.** `absent` (two): a folder scope with no unsearchable file, every key word absent from
every file of the folder. `near-miss` (two): the same kind of scope; the key word is absent as a token and as a
substring, and a file in the scope holds a word one edit away (`steam` and `stream`, `drone` and `drove`: the same first letter and one edit inside the word, so the engine's own
fuzzy rule can reach them), recorded in `must_not_cite`. The word `done`, one edit from `drone`, occurs in the handbook
and in `home/health/vaccinations.md`, outside `negative-03`'s scope, and is not a neighbour of the case. Likewise `seam`
(in the 3 MiB log) and `team` (in the newsletters) are one edit from `steam`, outside `negative-02`'s scope; they do not
matter, because they are out of scope and any citation fails a negative case. `unscoped` (one): the whole folder, so coverage is `incomplete` as computed: the right answer is no
evidence **and** a statement of the files not searched, an unconfirmed negative. That differs from the `incomplete`
family, where the answer is known to lie in such a file and the right result is the passage or the report that its
file was not searched.

**The silent name-vs-body cases** are navigation cases, not negatives: `negative` is false, `parts` empty, the
scope holds no unsearchable file, `must_not_cite` names the other files that hold some of the query's words. The fact
asked is stated nowhere in the folder (a test proves no other file holds every group of the case's `absent_keys`).

**The time-range cases** test the planned time, not the text. In two cases the answer file's planned time is inside the
window while every date in its text is before it; in two a `must_not_cite` file has a date in its text inside the window
and a planned time after it; in one the answer file's planned time equals `mtime_to`. `not_filterable` always lists
all five files that have no time, whatever words they hold.

## What a case records

One object per case in `cases.json`, keys in this order:

| Key | Holds |
| --- | --- |
| `id` | `<family>-NN` |
| `family`, `subtype`, `split` | the family; its sub-type; `tuning` or `held_out` |
| `question` | as a person would type it |
| `request` | what a competent caller would send: `op` (one of `search`, `find`, `scan`, `profile`, `folder_profile`, `list_files`), `query`, and `scope` with any of `file`, `path_prefix` (a folder ends with `/`), `kind`, `mtime_from`, `mtime_to` |
| `parts` | each part a list of alternatives; an alternative is `path`, `start_line`, `end_line` and `keys`, the words the lines must hold |
| `navigation` | paths a good answer names without citing them as evidence |
| `must_not_cite` | paths that hold the query's words (or, for a silent or near-miss case, some of them) but are not the answer |
| `coverage` | `{status, files, not_filterable}`, computed (below) |
| `negative` | true when the right result is no evidence |

**Coverage is computed, never typed.** `files` lists every file in the case's scope that cannot be searched today,
each `{path, why, holds_answer}`, `why` one of `unreadable`, `too_large` (over 10 MiB) or `not_text`; `holds_answer` is
true when a part of the case lies in it. `status` is `complete` when `files` is empty, else `incomplete`, and speaks of
reading only. `not_filterable` is the list of files in the scope whose planned time is null, for a case with a time
bound; empty otherwise. A case with no scope key has the whole folder as its scope (so most cases are `incomplete`,
truthfully, because the folder holds four files that cannot be read); a `kind` scope does not narrow coverage; a time
bound leaves out files whose time is outside it.

**Rules the scorer is told to apply** (they are in `conventions` in `cases.json`):

- A part whose answer lies in a file in `coverage.files` with `holds_answer` true is met by a passage that holds it,
  or by an answer that cites nothing for it and reports that file as not searched for the listed reason. The two are
  counted apart (`answered`, `truthfully_incomplete`); reading the file later moves a case from the second to the
  first and no case flips to wrong. This applies to all five `incomplete` cases and to `large-file-01` to `03`.
- A case with no parts and a navigation path is met when that path is among the first three distinct paths of the
  answer and no `must_not_cite` path is cited; passages from the navigation file count neither way.
- A row of a table is judged as the row alone (`kind-01`'s row, a member's row): a correct citation need not include the
  header.
- A `scan` hit satisfies an alternative when its path is equal and its line lies in the range; every `scan` alternative
  is one line.
- The time bounds are inclusive and in seconds (the engine stores milliseconds) and the filter is the planned time of a
  file. How paths are compared under normalization is for S7-T2's scorer to state.

`cases.json` also has a top-level `checks` object (its own digests): for the silent name-vs-body cases the groups of
word forms that no other file may hold together (`absent_keys`), for the opposite ones the words their text must not
hold and the topic words for the newest-statement test, for the near-miss negatives the query word and its neighbour, and
for the two normalization cases the forms of query, name and text. Line numbers are never typed. Each alternative is
written in the script as an anchor text found on exactly one line of its file, and the script computes the numbers. For
the two large files the script finds anchors by streaming the generator's lines, not by loading the file.

## How the judgments are kept honest

- The folder is the same in two processes (run with two hash seeds) and equals a pinned digest taken over every path,
  its bytes (for a large file its size and the sha256 taken while streaming) and its planned time; what is on disk
  equals the plan, including sizes, times and the large files' hashes.
- Planned times: never before a date written in the text (forms: `D Month YYYY`, `D Mon YYYY`, `YYYY-MM-DD`; a large
  log's last stamp too), and the older of every pair of copies is earlier. The time-range cases show the planned time
  and not a date in the text deciding (counts above).
- Family counts, sub-type counts, ids, the key order and the totals of 58, 37 tuning and 21 held out.
- `cases.json` and `case-digests.json` are what the script writes now, every case matches its frozen digest (any edit
  to any field of a case changes it), and so does each `checks` entry.
- **Coverage** is recomputed from the written folder (modes, sizes, the bytes, the times on disk) with the test's own
  code, for every case: `files`, `holds_answer`, `not_filterable` and `status`.
- Every committed range, read back from a freshly written folder (a large file streamed) with the test's own line
  splitter, holds its keys, and every anchor occurs on exactly one line.
- Every `must_not_cite` file is not an answer file and holds what makes it tempting: all the query's analyzer tokens,
  or some of them for the silent and across cases, or a neighbour one edit away for the near-miss ones.
- `one-file`: the scope is the answer file, and the one sibling named holds the query's words; the `heading` answer is
  the section under a `##` heading, up to the next heading.
- `path-prefix`: inside the scope the answer is the only file with the query's words; the lookalike outside it has
  them too, and not all of the answer's keys; every folder scope ends with `/`; the `boundary` lookalike's folder name
  begins with the scope's folder name.
- `kind`: the answer file's kind and the lookalike's are computed with the repository's own profile code, and among
  the files of the scope's kind the answer is the only holder of the query's words.
- `time-range`: from the plan, the files holding the query's words that lie inside, outside and have no time are
  exactly the answer, `must_not_cite` and (for four cases) some no-time file; none holds them in the fifth.
- `name-vs-body`: the file name holds the query's words; no other file holds every `absent_keys` group of a silent
  case; the three that state the opposite cite the passage, their text does not hold the contrary word, and each is the
  newest statement on its subject (every other file on the topic has an earlier planned time and no later date).
- `literal`: the literal occurs on exactly one line of the whole folder (the large files streamed; for the log-folder
  case, exactly one line inside the scope and one outside), the answer's, and a word search would split it or not see it
  inside a longer word; each `search` case has a lookalike with the same letters and digits in other punctuation.
- `multi-source`: three cases in one file and three in two files; the minimum spans of the two parts together are under
  2,000 bytes, counted from the disk; the two handbook cases lie at least 6,000 bytes apart in a file of 12,000 to
  20,000 bytes.
- `incomplete`: each named file is unreadable (mode 000), over 10 MiB or not UTF-8 text, as the case says; its keys
  occur in it (permissions restored, or streamed) and in no readable file.
- `negative`: every word of the query occurs in no file as a token and as raw letters (the large files streamed, both
  not-text files included); the near-miss neighbour is one edit away (Levenshtein, computed in the test) and in scope.
- `large-file`: the committed line is the sentinel's line as found by byte offset on disk.
- Each sentinel occurs once, in its file only, at the line holding the stated byte offset (read by offset on disk);
  the streaming locator finds each at the line the disk has.
- Tamil names: the composed and the decomposed form are the ones asked for, no two names collide under case or
  normalization folding (the check is itself tried on a planted pair), the query and the text on disk differ in bytes
  and are equal after NFC. A Latin-letter query's words occur in no file, as raw text or as tokens.
- The two unreadable files are mode 000 (unless the process is root), and `restore_permissions` makes the folder
  removable again; the module restores them in clean-up.
- Every run shaped like a phone number (with or without `+44`, spaces or hyphens) is 01632 960xxx, and every web, mail
  or bare host address ends in `.invalid`; the generator's docstring and the files name no real place; the four old firm
  names are gone.

Every test above has been tried against a planted fault that it caught, on the final folder and the final cases; the
plants are in [`evidence/s7-t1/plants.txt`](evidence/s7-t1/plants.txt).

What the tests do not prove: that a window's dates in a question's words match its epoch seconds (the test checks
the facts about the times, not the wording); that no other file in the folder answers a question in other words (the
checks are on the query's tokens); that a question's wording matches its request (read, not machine-checked); and that
the cases are hard for any engine, which is S7-T2's baseline.

## The split

Within each (family, sub-type) the cases are ordered by the sha256 of their id; with four or more cases the last two
are `held_out`, with two or three the last one, with one none; the rest are `tuning`. That is 37 tuning and 21 held
out. A test recomputes it.

**No leak.** A test proves that no `held_out` case names (as an answer, a navigation file or a `must_not_cite` file) a
file that a `tuning` case names. Limit: the two large logs are exempt, since their cases differ by a position in one
file and reading a large file is one mechanism; those cases (the `over-cap` and `too_large` ones, and the sensor case)
are on both sides. The case numbers inside a family are labels, chosen so that the rule holds (the two cases that share
the handbook must fall on one side); the rule itself was not touched.

What this does and does not give: the cases were written by one builder who saw all of them, so "held out" is not
blind. It means that later builders and tuning runs are shown the held-out part as counts only. Given the ids the rule is mechanical, but
the ids themselves were chosen by the builder so that no file is shared across the split; so the placement of a case
was a choice constrained by the rule. The guard is that later builders and tuning runs see the held-out part as counts
only; the held-out part is not independent.

The seven sub-types with a single case have no held-out case and are tuning-only signals: `one-file` `heading`,
`path-prefix` `boundary`, `time-range` `without`, `incomplete` `not_text`, `negative` `unscoped`, `large-file`
`under-cap` and `two-scripts` `latin-query`. S7-T2 reports them apart.

## What the suite does not ask (limits)

- **An unauthorized hit** (a file the caller has no right to see). That needs callers with different rights, which this
  folder and S7-T2's command-line runs do not have.
- Two of the three `scan` literal cases (the grant amount and "rigging") cannot be failed by a decoy, since a scan
  never returns one: they are a control for exactness. The gateway case can be failed by a scan that ignores its
  prefix and returns `club/web/gateway-codes.md`. The two `search`
  literal cases are where a word search can return the lookalike.
- The two large logs are exempt from the no-leak test (above).
- Several alternatives per part beyond the ones written, Tamil budgets apart, and the operations no case sends (`find`,
  `profile`, `folder_profile`, `list_files`) wait for S7-T2.
- Readable files that partly answer an `incomplete` case (the booking page's config lists `G2`, the moorings table gives
  A07 to a member, the dentist note and the contacts touch the same clinic) do not change the expected result.

## Scoring and the baseline: S7-T2

Not here: S7-T2 adds the scorer, the baseline on `main` and the 181 rerun as the control. It states before the baseline
how `scope.file`, `kind` and the time filters reach today's engine (a case they cannot reach is scored as failed, not
dropped), that the five no-time files are fed through `apply_changes` without a time, which cap is used, whether any
citation of a `must_not_cite` file fails a case or only one ranked above the answer, whether the typed `question` is
also sent, and how paths are compared under normalization.
