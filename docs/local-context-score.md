# Local-context score: the cases

Status: S7-T1 (the folder, 58 cases in eleven families and 25 sub-types, the split rule, the freeze and their tests) and
S7-T2 (the scorer, its tests and the baseline of `main` at `6f75862b`, below).
Plan:
[local context retrieval](plans/2026-12-06-local-context-retrieval-plan.md), "What the new suite asks". Task:
[S7-T1](tasks/S7-T1.md).

The [text-search set](text-search-score.md) (181 questions over one folder) measures whether the right passage comes
back. It cannot ask about scope (one given file, a path prefix), filters (what kind a file is, when it changed),
coverage (the answer lies in a file that could not be read), large files, or a file name that fits where the text
does not support the claim. This set asks those. It runs no engine: the scorer and the baseline are S7-T2 (below). The 181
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

## How it is scored

[`scripts/local_context_score.py`](../scripts/local_context_score.py) runs `searchd` and scores each case's answer by
`conventions` in `cases.json`. It changes no engine code and no case. Its tests are in
[`tests/test_local_context_score.py`](../tests/test_local_context_score.py).

**Three surfaces.** `direct` is the command line with no index (`searchd search FOLDER QUERY --evidence`, and
`searchd scan --folder FOLDER PATTERN --json`). `index` is the tool protocol: one `searchd serve` per run on an index
the scorer builds with `searchd apply`, answering `search_knowledge` and `scan` calls. `walk` is the same tool calls on an
index made by the plain `searchd index` walk. The command line is not how a caller of an index sends a scope, so the
index surfaces use the tools; the `direct` surface stays on the command line, where a scope the command line cannot say is
not expressible. The command line's `search` takes a folder, so a **folder scope is the folder argument**
(`searchd search FOLDER/club/safety QUERY`, a trailing slash or none; the returned paths are relative to that folder and the scorer
puts the folder back in front before it compares anything, a test pins it). The headline is the engine's **own default setting**: no `search_field` and no `retrieval_mode` is sent
to any surface, and `top_k` is 10. A **second complete set** of the same configurations sends `search_field` `both` (text and
file names) and, on the tools, `retrieval_mode` `lexical`; it is reported under its own heading. What the default is, by runs:
on the command line `search` without `--search-field` returns the same bytes as `--search-field content`
(the source's default is `content`); on the tools `search_knowledge` without either field reports `retrieval.mode` `hybrid`
and returns the same passages as `lexical`, as `search_field` `content`, and as the two together, for all 51 `search` requests on
the `apply`-fed and the walked index (an index with no vectors), so the command line and the tools agree on a text search of
`content`. The default does not resolve to `lexical` (it reports `hybrid`), so the headline sends no `retrieval_mode`; the
`both` set sends `lexical` because the engine refuses a file-name search without it (`Invalid params: filename search requires
explicit lexical retrieval_mode`, a call with `search_field` `both` alone).

**Two ways of asking each case.** *As asked*: the case's `request` with exactly the scope it names; a scope key the
surface cannot say makes the case **not expressible**, scored as not answered and counted in its own column (nothing is
emulated: no filter is applied to an answer afterwards). *Nearest today*: the closest request the surface can send, from this
one table; a case whose nearest request is the same as the one asked is marked `same_as_asked` in the rows.

| Scope key | `direct` `search` | `direct` `scan` | `index` and `walk` `search` (`search_knowledge`) | `index` and `walk` `scan` |
| --- | --- | --- | --- | --- |
| `path_prefix` | the folder argument `FOLDER/P` (ruling 26) | `--path-prefix P` | `path_prefix`: `r-club/` + P on the `index` surface (the citation path, root included), P on `walk` (no root prefix) | `path_prefix` P (root-relative) |
| `file` | not expressible: `searchd search <file>` exits 2, `invalid value for search <folder> ... (not a folder)`; nearest: the file's parent folder as the folder argument | `--path-prefix F` | `path_prefix` equal to F (with the root prefix as above) | `path_prefix` F |
| `kind` | not expressible; nearest: dropped, the folder (if any) kept | not used by a case | not expressible (`Invalid params: unknown field "kind"`); nearest: dropped | not expressible; nearest: dropped |
| `mtime_from`, `mtime_to` | not expressible; nearest: dropped, the folder (if any) kept | not used by a case | not expressible (`unknown field "mtime_from"`); nearest: dropped | not expressible; nearest: dropped |

A `file` scope is sent as a `path_prefix` equal to the file's path. That is the nearest form, and it is exact for this
folder: shown by calls (a prefix equal to a file's path returns passages of that file only) and because no path in the folder
begins with another file's path. The form is exact only where no other path begins with the file's whole path: a prefix that is
a file's path cut before its extension also matches a sibling (`notice-lifejacket-check` matches the file and its `-2025` copy).
The scorer asserts it for every `file` scope before it runs anything (`check_file_scopes`, with a test). It counts as "as asked" because the tool treats it as that file. `find` and `list_files`
take a root-relative `path_prefix` too, and `find` has no `kind` or time field either; no case sends `find` or
`list_files`.

**What is read from an answer.** The passages of a `search` answer in order (path, lines, content), or the hits of a `scan`
answer (path, line, text). Only the `request`'s `query` is sent, not the typed `question`. A root's id (`r-club/`) that
prefixes the paths `search_knowledge` returns on the `index` surface is removed before any comparison; it is not removed
from a `scan` hit, whose path is root-relative (a test uses a path that begins with the root's name). Paths are compared after
NFC; the two normalization cases (`two-scripts-01`, composed on disk, and `two-scripts-04`, decomposed) are also scored with
byte-exact paths, as a second number.

**The rules, by their key in `conventions`.** The scorer's `RULES` table names the function that applies each key, and a test
checks that the two list the same keys.

| `conventions` key | Applied by | What it does here |
| --- | --- | --- |
| `lines` | `split_lines` | lines read back from the folder end at `\n` or `\r\n` |
| `parts` | `score_case` | any alternative satisfies a part; every part is needed; *answered* when all are held, *truthfully incomplete* when every part not held is excused (below); the two are counted apart, never added |
| `search_match`, `rows` | `search_match` | containment: same path, the passage starts at or before the range's first line and ends at or after its last; a row is the range, a header need not be cited |
| `scan` | `scan_match` | equal path and the hit's line in the range |
| `must_not_cite` | `cited_forbidden` | any cited passage of a forbidden path within the budget fails the case; also reported: whether one ranks before every answer passage (for a navigation case, before the navigation file; for a case with no answer path, such as a negative, any forbidden citation counts as first) |
| `not_filterable_cited` | `cited_not_filterable` | in a time-bound case a passage from a file with no known time fails it |
| `negative_met` | `negative_met` | met when no passage is returned; what is said about coverage is apart and never part of met |
| `navigation` | `navigation_met` | the navigation path is among the first three distinct paths and no forbidden path is cited; the navigation file's own passages count neither way |
| `incomplete_no_hold` | `unsearchable_parts` | a coverage entry with `holds_answer` false excuses nothing; a part is excused only if **every file that could answer it** (every alternative) is unsearchable (in `coverage.files` with `holds_answer` true) **and** reported by the answer; if one alternative is a file the engine can read, nothing excuses the part |
| `unsearchable_reported` | `truthfully_incomplete_parts` | see below |
| `scope` | `plan_request` | the table above; inclusive time bounds in seconds are the cases' own and are not sendable today |
| `paths` | `same_path` | NFC, or byte-exact for the second number |
| `keys`, `split`, `no_leak`, `coverage`, `frozen` | none | checked by the cases' tests; the scorer reads `split` and `coverage` as written |

**Errors.** A request that ends in an error (a JSON-RPC error, or a non-zero exit of a command; "no results" is exit 0 and is
not an error) is scored `error`: never met, never answered, never counted as "no false support" (a negative case that errored is
not among the negative cases sent), with its own column (`errors`, expected 0). The run exits 1 if any case errors, unless
`--allow-errors` is given.

**Budget.** Passages (a scan hit's line plus its newline) are taken in order until their bytes (the UTF-8 size of `content`)
would pass the budget; a passage that would cross it is not counted, nor any after it. 6,000 and 4,096 bytes are both
reported (the 181's scorer uses 4,096).

**Truthfully incomplete: two levels, both reported.** A part in an unsearchable file (`coverage.files`, `holds_answer` true) that nothing
holds is excused when the answer reports that file as not searched. *By count*: the answer reports at least one file for the
word that maps to the file's `why`. *By path*: the answer names the file. The headline is by path, because a count cannot tell
a caller which file to distrust; by count stands beside it. **The reason table** (ruling 14): `too_large` maps to `too_large`;
`unreadable` to `unreadable`; for a case file whose `why` is `not_text` the engine's `unreadable` is recorded as *coarser*
(a third value beside *agrees* and *differs*), since the engine has one word for both; `not_read`, `pending`,
`budget_exhausted` and `not_retained` map to no case value and are counted when they appear. On the tool `search_knowledge`
the only report is the boolean `truncated` (the engine's own flag; no reason, no count, no path): recorded as *no reason*,
never counted as a reason. In this document `truncated` in backticks always means that flag.

**Coverage said, for every case, apart from met.** Of `coverage.files`, how many the answer names (all, some, none); per reason
word, the count reported against the number of the case's files with that mapped `why` (equal, fewer, more); for a case with
no unsearchable file, whether the answer says something in scope was not searched (a *false alarm*). The direct `search` line
counts the whole folder even when the nearest request dropped a scope, so its counts read *more* for a scoped case; the
scorer does not correct that. For a time-bound case, how many `not_filterable` files the answer reports as such (no field
reports it today, so always zero).

**Citation validity, for every passage of every answer in the run:** the cited lines, read back from the written folder with
the case's own line rule, are the passage's text (blank lines at either edge of a passage's content are ignored; a scan hit's
text equals its line, or begins it when the engine says it truncated it). One count; any invalid citation is listed.

**Feeding the folder.** The `index` surface's index is made by `searchd apply --allow-file-reads --filename-index` with one root
`r-club` (`kind: local`, `retain_source: true`) and one `file` change per file: with `mtime_ms` equal to the planned time, and
**no** `mtime_ms` for the five no-time files, so they have no time (`profile` shows `modified_ms` null). `club/photos/slipway.bin`
is not sent: the engine skips a program file by its extension on a walk, a host that follows the same rule does not send it
(`apply` would count it unreadable). The `walk` surface's index is `searchd index`, which records the five no-time files as
1 Jan 2000 (946684800000). On the `direct` surface no command shows or filters a time, and the walk records the same 1 Jan 2000
for them. The size cap is the default 10 MiB everywhere.

**Reported apart.** The `two-scripts` family (the same bytes hold fewer words): its own row and a tuning total without it; the
seven sub-types with one case and no held-out case (`heading`, `boundary`, `without`, `not_text`, `unscoped`, `under-cap`,
`latin-query`), each its own row; the exact-path counts of the normalization cases (tuning case only); the `literal` cases sent as `scan`, labelled a control for exactness (a scan cannot return a
decoy). There is no pending-files family: no case has one, and `pending` is counted only if it appears.

**Held-out cases publish three numbers.** Rows are written for tuning cases (44, below); every per-family row, sub-type row and
exact-path count is over those. The held-out part (14 cases, no case's row written) is **one row per configuration that holds the case
count, the not-expressible count (both follow from the cases and the request table, not from an answer), answered at 6,000, answered at 4,096
and must-not-cite failures at 6,000, and nothing else**: every other column reads "tuning only" in the Markdown and is absent from the
JSON's held-out object (`total_held_out`; its keys are `n`, `not_expressible`, `answered_6000`, `answered_4096`, `forbidden_6000`,
`covered`, and `withheld` with `withheld_reason` when a cell is withheld). There is **no total row**: add tuning and held out for the three
numbers. `--reveal-held-out` writes the held-out rows to a separate file whose name says so; the committed baseline is without it. The one
whole-run number that includes held-out cases is citation validity (a check of the engine's citations, not an outcome of a case; published only
while it is 0, which it is today; above 0 the output gives the tuning cases' invalid citations and says "held out: withheld"); `index` against `walk` raw answers is given for
tuning cases only.

**A published held-out number must not be separable.** For each of the three metrics and each configuration, the scorer computes, from the
cases and the request table alone, the set of held-out cases the number covers (the cases the metric applies to that can be sent in that way).
A cell is withheld if it covers 1 or 2 cases. And between **any two published cells of the same metric, across ways, surfaces and settings**, if
the cases one covers and the other does not number 1 or 2, in **either direction**, the cell with the smaller covered set is withheld (both
cells, if the two sets are the same size); the larger set stays. This is so that subtracting one published cell from another never gives the
outcome of one or two held-out cases (ruling 48). One function, `withheld_cells`, does this for every output. The sizes are in the table below.

**Seen at the baseline.** `fixtures/local-context/cases.json` marks 21 cases held out and is not changed. While this scorer was being
built, draft tables on its task branch exposed held-out outcomes; the branch was squashed at the merge and deleted, so none of those tables
is in this repository's history. Seven cases are treated as seen for good: `large-file-02`, `two-scripts-04`, `incomplete-02`,
`incomplete-03`, `name-vs-body-03`, `one-file-02` and `one-file-03`. They are **scored and published with the tuning cases** (44 = the 37
marked tuning plus these seven), which leaves **14 held-out cases**. The scorer holds the seven ids in one list (`SEEN_HELD_OUT`, applied
by `mark_seen`) and treats a case in it as tuning in every family row, per-case row, sub-type row and sentence; a test calls `mark_seen`
on the cases file and checks exactly those seven change.

**What "held out" means for the other 14, said plainly.** Nothing in this tree shows their outcomes case by case, and nothing published
from now on will (the rule above). But the first draft's per-family rows counted held-out cases, so the agents that built, validated and
reviewed the scorer, and the orchestrator, could work out at least one baseline outcome for 13 of the 14. **The 14 are blind to later
builders, not to this task's participants.** A published held-out aggregate that sits at an extreme (none or all of the cases it covers)
also determines each covered case's outcome; that is accepted, since reporting the aggregate is what the held-out part is for, and the
rule above keeps it from being about one or two cases. A held-out set blind to everyone would have to be written afresh by someone who
has not seen those drafts; the plan of 6 Dec puts that choice to the maintainer (D8).

**What each tuning column applies to** (the count of cases, per way where it differs; every tuning cell is over these):

| Cells | Applies to | Tuning cases |
| --- | --- | --- |
| answered_* | cases with parts | 38 |
| truthfully_incomplete_* | cases with a part whose answer lies in an unsearchable file | 8 |
| forbidden_* | cases with a must-not-cite path | 23 |
| navigation_* | navigation cases | 3 |
| false_support | negative cases sent and not errored | 3 |
| not_filterable_cited_*, not_filterable_reported | time-bound cases | 3 |
| paths_*, count_*, reason_* | cases with an unsearchable file in scope | command line 25 as asked, 28 nearest; tools 25 as asked, 28 nearest |
| false_alarm | cases with no unsearchable file in scope | command line 7 as asked, 16 nearest; tools 13 as asked, 16 nearest |
| every other count | all cases | 44 |

**The covered sets of the held-out numbers** (default and `both` send the same requests, so the sizes are the same; *covered* is the number of
cases the metric applies to that can be sent in the configuration's way; *nearest minus asked* is the size of the difference between the
two ways of the same surface):

| Configuration | Held out | Not expressible | Covered, answered | Covered, must-not-cite | Nearest minus asked, answered | Nearest minus asked, must-not-cite | Cells withheld |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `direct/asked` | 14 | 4 | 8 | 6 | 4 | 4 | none |
| `direct/nearest` | 14 | 0 | 12 | 10 | 4 | 4 | none |
| `index/asked` | 14 | 4 | 8 | 6 | 4 | 4 | none |
| `index/nearest` | 14 | 0 | 12 | 10 | 4 | 4 | none |
| `walk/asked` | 14 | 4 | 8 | 6 | 4 | 4 | none |
| `walk/nearest` | 14 | 0 | 12 | 10 | 4 | 4 | none |

No cell is withheld in this run: every nearest-minus-asked difference is 4, the covered sets of the two surfaces (and of the two settings and the two ways of
the tools) are the same size, so no two published cells of a metric differ by 1 or 2 cases in either direction, and no cell covers 1 or 2 cases.
Tests: two held-out cases excused by count among three or more change no byte of any output; two held-out cases not expressible as asked withhold the as-asked cell,
and changing their nearest outcomes changes no byte of the as-asked output; two surfaces whose covered sets differ by two withhold the smaller cell;
two sets that each hold cases the other lacks (a difference of one or two in each direction) withhold the smaller, or both if the same size; the key set of the held-out object is
asserted, and no total exists.

**Determinism.** The output holds no time, no absolute path and no host name; the same binary, cases and arguments give the
same bytes (a test runs the scorer twice on a sample and compares). The engine label is given by the caller.

## How to run it

```sh
unset SEARCH_SIMPLI_LIBRARY_PATH
cd zig && zig build -Doptimize=ReleaseFast && cd ..
python3 scripts/local_context_score.py --searchd zig/zig-out/bin/searchd --scratch DIR \
    --out-json RUN.json --out-md RUN.md --engine-label "main 6f75862b, ReleaseFast"
```

`--second-field` (`both` by default) names the field of the second complete set; `--allow-errors` lets the run exit 0 when a request ended in an error.

`DIR` must not exist or be empty. The scorer writes the folder to `DIR/folder`, two indexes next to it, and restores the
permissions of the two unreadable files when it ends, also on a failure; remove `DIR` with `scripts/gen_local_context_corpus.py
--restore DIR` first if the run was killed. `searchd serve` is started once per index, written to, read to the end and waited
for with a time limit, and killed in a `finally` if still alive. The test module's end-to-end test takes `SEARCHD_BINARY`, or builds `searchd`
with `zig build` as the 181's test does (it errors if neither is available), and is skipped only with `SEARCH_SIMPLI_NO_ZIG=1`,
as the 181's test is. `--reveal-held-out` writes the held-out rows next to `--out-json`; the scorer refuses it, with exit status 2, when
that path is inside the repository's tree. The 181 is rerun, unchanged, with
`scripts/text_search_score.py` on the same binary. The committed run is in
[`evidence/s7-t2/`](evidence/s7-t2/): `baseline.json`, `baseline.md`, `control.md` and `commands.txt` (the control's JSON is the record's own
[`after-h2-r1.json`](evidence/s6-t23/rework1/after-h2-r1.json), to which the control run is equal but for two keys).

## The baseline

`searchd` built ReleaseFast from `main` at `6f75862b` (sha256 `15d437328525f0f2a57100492c46b7d0967127ee3fde7d7cb00e5634f8faf629`), the folder
`cf8f7c05d0c5367c` (the generator's), top 10. **The headline setting is the engine's own default** (no `search_field`, no
`retrieval_mode`; see "How it is scored"); a second complete set with `search_field` `both` follows under its own heading. Every
number below is in [`baseline.json`](evidence/s7-t2/baseline.json) (`configs` is the default, `configs_both` the second set); the full
tables, per surface and way of asking, are in [`baseline.md`](evidence/s7-t2/baseline.md). Cells are counts of cases. **Family rows
count tuning cases only (44: the 37 marked tuning and the seven seen cases, see "Seen at the baseline"); the held-out cases (14) are one row per
table, all families together, with three outcome numbers and no total row**; every other held-out column reads "tuning only", and a held-out
cell that covers 1 or 2 cases, or that differs from another published cell by 1 or 2 cases, reads `withheld` ("How it is scored"). *Answered* is over the cases that have parts (38 tuning; a held-out number is over the cases it covers); *false support* is the negative cases that
returned a passage, over those sent; *files named* is how many of a case's unsearchable files the answer names (all / some / none),
over the cases that have any; *false alarm* is a case with no unsearchable file whose answer says one was not searched.

The baseline was taken on `main` at `6f75862b`. `main` as merged also holds S6-T31 (a running server follows the published index); the scorer run on a `searchd` built from it gives the same output in every key but the binary's digest (the reviewer's run, in the task file).

**Totals, the engine's default setting** (58 cases; *truthfully incomplete* is by path / by count at 6,000; tuning and held out are separate; a held-out number is of the cases it covers in that way):

| Surface | Way | Tuning: answered 6,000 | answered 4,096 | must-not-cite | truthfully incomplete (path / count) | not expressible | Held out: answered 6,000 | answered 4,096 | must-not-cite | not expressible |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `direct` | as asked | 17/38 | 17/38 | 6 | 0 / 8 | 12 | 8/8 | 8/8 | 3/6 | 4 |
| `direct` | nearest today | 29/38 | 29/38 | 18 | 0 / 8 | 0 | 12/12 | 12/12 | 7/10 | 0 |
| `index` | as asked | 23/38 | 23/38 | 6 | 0 / 3 | 6 | 8/8 | 8/8 | 3/6 | 4 |
| `index` | nearest today | 29/38 | 29/38 | 12 | 0 / 3 | 0 | 12/12 | 12/12 | 7/10 | 0 |

**The default beside `both`, in tuning cases** (answered at 6,000 of 38 with parts; the cases that differ are named): `direct`, as asked
17/38 against 15/38; `direct`, nearest 29/38 against 26/38; `index`, as asked 23/38 against 20/38; `index`, nearest 29/38 against 26/38. The tuning cases that
the default answers and `both` does not are `multi-source-04` and `multi-source-06` on every surface, and `one-file-04` on the tools
and the command line's nearest request (not expressible on the command line as asked); nothing is answered by `both` that the
default misses. In every configuration the only tuning rows that differ between the two sets are those cases, in `answered` and `met`;
must-not-cite, navigation and the coverage columns do not differ. Read with this: a later task that moves from `both`
to the default has not improved the engine; the three cases above are the tuning cases of that move.

The `walk` surface (an index made by `searchd index`, the five no-time files at 1 Jan 2000) and the `apply`-fed `index` give
**the same scored tuning rows**, case by case, in both ways of asking and both sets. The raw answers are the same too in the default set of this run, for the tuning cases
(0 of 44 requests differ). The walked index is
reported as totals only: its tuning rows equal the `index` rows.

### The default setting, per family

**Per family (tuning cases), `direct`, as asked** (a folder scope is the folder argument; a `file`, `kind` or time scope is not expressible):

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 6 | 0 | 0/6 | 0/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| kind | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| time-range | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 5 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 5/0/0 | 5/0/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 1/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| **total, tuning** | 44 | 12 | 0 | 17/38 | 17/38 | 0 | 8 | 6 | 0/3 | 1/3 | 0 / 0 / 25 (of 25) | 25/0/0 | 25/0/0 | 1/7 |
| total, tuning, without `two-scripts` | 40 | 12 | 0 | 14/34 | 14/34 | 0 | 8 | 6 | 0/3 | 1/3 | 0 / 0 / 21 (of 21) | 21/0/0 | 21/0/0 | 1/7 |
| `one-file/heading` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `time-range/without` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 1 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 4 | tuning only | 8/8 | 8/8 | tuning only | tuning only | 3/6 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

**Per family (tuning cases), `direct`, nearest today:**

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 6/6 | 6/6 | 0 | 0 | 6 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| kind | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| time-range | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 3/3 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 5 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 5/0/0 | 5/0/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 1/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 4/0/0 | 4/0/0 | 0/0 |
| **total, tuning** | 44 | 0 | 0 | 29/38 | 29/38 | 0 | 8 | 18 | 0/3 | 1/3 | 0 / 0 / 28 (of 28) | 28/0/0 | 28/0/0 | 4/16 |
| total, tuning, without `two-scripts` | 40 | 0 | 0 | 26/34 | 26/34 | 0 | 8 | 18 | 0/3 | 1/3 | 0 / 0 / 24 (of 24) | 24/0/0 | 24/0/0 | 4/16 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `time-range/without` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 1 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 1/0/0 | 1/0/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 0 | tuning only | 12/12 | 12/12 | tuning only | tuning only | 7/10 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

**Per family (tuning cases), `index`, as asked** (the tools: `path_prefix` and `file` as a prefix; `kind` and time not expressible):

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 6/6 | 6/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 6/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 0/3/0 | 1/1 |
| kind | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| time-range | 3 | 3 | 0 | 0/3 | 0/3 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 0/2/0 | 0/2/0 | 3/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 2/1/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 0/5/0 | 0/5/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 2/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| **total, tuning** | 44 | 6 | 0 | 23/38 | 23/38 | 0 | 3 | 6 | 0/3 | 1/3 | 0 / 0 / 25 (of 25) | 7/18/0 | 5/20/0 | 12/13 |
| total, tuning, without `two-scripts` | 40 | 6 | 0 | 20/34 | 20/34 | 0 | 3 | 6 | 0/3 | 1/3 | 0 / 0 / 21 (of 21) | 7/14/0 | 5/16/0 | 12/13 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `time-range/without` (one case) | 1 | 1 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/0 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 4 | tuning only | 8/8 | 8/8 | tuning only | tuning only | 3/6 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

**Per family (tuning cases), `index`, nearest today:**

| Family (tuning cases) | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| one-file | 6 | 0 | 0 | 6/6 | 6/6 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 6/6 |
| path-prefix | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 0/3/0 | 1/1 |
| kind | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 0/3/0 | 0/3/0 | 0/0 |
| time-range | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 3 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 3/3 |
| name-vs-body | 5 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 3 | 0/3 | 0/0 | 0 / 0 / 2 (of 2) | 0/2/0 | 0/2/0 | 3/3 |
| literal | 3 | 0 | 0 | 3/3 | 3/3 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 2/1/0 | 2/1/0 | 0/0 |
| multi-source | 4 | 0 | 0 | 4/4 | 4/4 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| incomplete | 5 | 0 | 0 | 0/5 | 0/5 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 5 (of 5) | 0/5/0 | 0/5/0 | 0/0 |
| negative | 3 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 1 | 0/0 | 1/3 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 2/2 |
| large-file | 4 | 0 | 0 | 1/4 | 1/4 | 0 | 3 | 0 | 0/0 | 0/0 | 0 / 0 / 3 (of 3) | 3/0/0 | 3/0/0 | 0/1 |
| two-scripts | 4 | 0 | 0 | 3/4 | 3/4 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 4 (of 4) | 0/4/0 | 0/4/0 | 0/0 |
| **total, tuning** | 44 | 0 | 0 | 29/38 | 29/38 | 0 | 3 | 12 | 0/3 | 1/3 | 0 / 0 / 28 (of 28) | 7/21/0 | 5/23/0 | 15/16 |
| total, tuning, without `two-scripts` | 40 | 0 | 0 | 26/34 | 26/34 | 0 | 3 | 12 | 0/3 | 1/3 | 0 / 0 / 24 (of 24) | 7/17/0 | 5/19/0 | 15/16 |
| `one-file/heading` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `path-prefix/boundary` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `time-range/without` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 1 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 1/1 |
| `incomplete/not_text` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `negative/unscoped` (one case) | 1 | 0 | 0 | 0/0 | 0/0 | 0 | 0 | 0 | 0/0 | 0/1 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `large-file/under-cap` (one case) | 1 | 0 | 0 | 1/1 | 1/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 0 (of 0) | 0/0/0 | 0/0/0 | 0/1 |
| `two-scripts/latin-query` (one case) | 1 | 0 | 0 | 0/1 | 0/1 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 1 (of 1) | 0/1/0 | 0/1/0 | 0/0 |
| `literal` sent as `scan`, tuning (control for exactness) | 2 | 0 | 0 | 2/2 | 2/2 | 0 | 0 | 0 | 0/0 | 0/0 | 0 / 0 / 2 (of 2) | 2/0/0 | 2/0/0 | 0/0 |
| **held out (14): published numbers only** | 14 | 0 | tuning only | 12/12 | 12/12 | tuning only | tuning only | 7/10 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

**`walk`, totals only** (as asked, then nearest today):

| Totals | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **total, tuning** | 44 | 6 | 0 | 23/38 | 23/38 | 0 | 3 | 6 | 0/3 | 1/3 | 0 / 0 / 25 (of 25) | 7/18/0 | 5/20/0 | 12/13 |
| **held out (14): published numbers only** | 14 | 4 | tuning only | 8/8 | 8/8 | tuning only | tuning only | 3/6 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

| Totals | n | not expressible | errors | answered 6,000 | answered 4,096 | truthfully incomplete by path 6,000 | truthfully incomplete by count 6,000 | must-not-cite 6,000 | navigation met | false support | files named: all / some / none | counts too_large eq/fewer/more | counts unreadable eq/fewer/more | false alarm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **total, tuning** | 44 | 0 | 0 | 29/38 | 29/38 | 0 | 3 | 12 | 0/3 | 1/3 | 0 / 0 / 28 (of 28) | 7/21/0 | 5/23/0 | 15/16 |
| **held out (14): published numbers only** | 14 | 0 | tuning only | 12/12 | 12/12 | tuning only | tuning only | 7/10 | tuning only | tuning only | tuning only | tuning only | tuning only | tuning only |

### The `both` setting (second complete set)

`search_field` `both` (and, on the tools, `retrieval_mode` `lexical`), every surface and way. Totals; the per-family tables are in
[`baseline.md`](evidence/s7-t2/baseline.md) under "The `both` setting".

| Surface | Way | Tuning: answered 6,000 | answered 4,096 | must-not-cite | truthfully incomplete (path / count) | not expressible | Held out: answered 6,000 | answered 4,096 | must-not-cite | not expressible |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `direct` | as asked | 15/38 | 15/38 | 6 | 0 / 8 | 12 | 7/8 | 7/8 | 3/6 | 4 |
| `direct` | nearest today | 26/38 | 26/38 | 18 | 0 / 8 | 0 | 11/12 | 11/12 | 7/10 | 0 |
| `index` | as asked | 20/38 | 20/38 | 6 | 0 / 3 | 6 | 7/8 | 7/8 | 3/6 | 4 |
| `index` | nearest today | 26/38 | 26/38 | 12 | 0 / 3 | 0 | 11/12 | 11/12 | 7/10 | 0 |

**What the tables say, in numbers** (the default setting; the metrics only one family has are over tuning cases).

- *Not expressible.* On the command line 16 of 58 cases, as asked (the `file` scope of `one-file` and the other families that name
  one file, `kind` and time); on the tools 10 (the five `kind` and five time cases). `kind`, `mtime_from` and `mtime_to` are expressible
  nowhere; a `file` scope is expressible on the tools and on `scan`, not on the command line's `search`.
- *Scope helps where it can be said.* Tuning cases citing a lookalike within 6,000 bytes (must-not-cite): 18 on the command line,
  nearest, and 12 on the tools. What is left on the tools is the `kind` and time cases and the `name-vs-body`,
  `literal` and `multi-source` cases; on the command line the `file` scope costs six more (`one-file`). The passages ranked
  above every answer passage (a navigation case is compared with its navigation file, ruling 30): 2 as asked and 6
  nearest on the command line, 2 and 5 on the tools.
- *A file with no time is cited in a time-bound case* in 2 of the 3 tuning time-bound cases (nearest, both surfaces); 0 files are reported as
  having no time.
- *Coverage by count.* The command line's `search` and the `scan` of either surface report counts per reason, whole folder for
  `search`: of the 8 tuning cases whose answer lies in an unsearchable file, 8 are excused by count on the command line, 3 on the tools (the
  `scan` cases over the 11 MiB log; the tool `search_knowledge` reports only its `truncated` flag, no reason).
- *Coverage by path.* No answer of any surface names a file: files named all / some / none is
  0 / 0 / 28 of 28 (tools, nearest) and 0 / 0 / 28 of 28 (command line), so **truthfully
  incomplete by path is 0 everywhere**: the headline number of "answered by saying which file was not read".
- *Reason words* (tuning, nearest). Command line: 73 file entries agree with the reported word, 23 are the `not_text` file
  reported as `unreadable` (coarser), 0 differ. Tools: 9 agree (from `scan`), 2 coarser, 85 with the `truncated`
  flag and no reason. The word `not_read` (a program file, the `.bin`) is in 30 answers of the command line and is mapped to nothing;
  `pending`, `budget_exhausted` and `not_retained` never appear.
- *False alarm* (no unsearchable file in scope, the answer says one was not searched), tuning, nearest: command line 4/16 (the
  whole-folder line), tools 15/16 (the `truncated` flag is true for the whole index whatever the prefix).
- *Normalization* (`two-scripts-01`, the composed name on disk, and `two-scripts-04`, the decomposed one: both tuning cases). Answered with byte-exact paths
  2 of 2 on the command line and 2 of 2 on the tools, so also with NFC-compared paths: the engine returns the path in the
  form of its file.
- *Totals by split* (answered at 6,000): command line, nearest: tuning 29/38, held out 12/12;
  tools, nearest: tuning 29/38, held out 12/12 (the held-out number is of the cases it covers).

**Citation validity.** 0 invalid of 1404 cited passages and hits across every surface, way of asking and
both settings (nearest rows that repeat the asked answer are not counted twice). The whole-run count is published only while it is 0. If a run
finds an invalid citation, the output gives the count and the list for the tuning cases and says "held out: withheld", because the difference between a
whole-run count and a tuning count would be a held-out count (a test covers both branches).

**The control: the 181-question set, of which this configuration scores 169.** `scripts/text_search_score.py`, unchanged, on
the same `searchd`. The scorer's `total` is the 169 questions with an answer; the other 12 are the no-answer questions, reported on
their own row ([the 181's document](text-search-score.md), "Shares are of the kind's questions. *total* is the 169 questions
with an answer", and `summarize` in `scripts/text_search_score.py`).
Totals (typed / query), `both`: file@10 138/169 / 155/169, complete
109/169 / 127/169, complete within 4,096 bytes 10/169 /
36/169; `content`: complete 120/169 / 137/169.
Compared with the last committed run ([`after-h2-r1.json`](evidence/s6-t23/rework1/after-h2-r1.json), the Part 2 figures in
[the 181's document](text-search-score.md#the-baseline-after-h2-s6-t23-part-2-contract-290)), every key of every configuration
is equal; the two files differ only in `engine.label` and `engine.searchd_sha256` (the command that shows it is in
[`commands.txt`](evidence/s7-t2/commands.txt); the control's own tables are in [`control.md`](evidence/s7-t2/control.md); the
figures above are read from the record's file, which the control run equals). No difference to report.

## What the engine cannot do today, family by family

From the tuning cases only (44 of 58, the seen cases included); no held-out case is described. "Command line" is `direct`, "tools" is the index
surface, both nearest today unless said; every number is from the default setting's rows, and where the `both` setting
changes the tuning cases of a family the bullet says which.

- **`one-file`** (6 tuning cases, two of them seen at the baseline). Asked: a question about one file, the file named as scope. The command line's `search`
  takes a folder, not a file (`searchd search <file> ...` exits 2, `not a folder`), so the nearest request is the file's parent
  folder: the right file is held in all six and a sibling or the 2025 copy is cited in all six. The tools send the file's path as a
  prefix and answer all six, no lookalike cited. Under `both`, `one-file-04` is not answered on either surface (tuning
  5 of 6): the engine's default is better than `both` there.
- **`path-prefix`** (4). Asked: a fact with the same words in `club/` and `home/`, one folder named. Both surfaces say it (the
  command line by its folder argument): answered 4 of 4, no lookalike cited, the right file only; `path-prefix-04` also returns six unrelated journal
  passages, which cost nothing at 6,000 bytes.
- **`kind`** (3). Asked: the same words in a table, a log, a source file or prose, one kind wanted. No surface can say a kind;
  the tools answer "unknown field". Nearest today ignores it, the right file is held in all three and the other-kind lookalike
  is cited in all three.
- **`time-range`** (3). Asked: files changed between two times. No surface can say a time. Nearest returns the file inside
  and the files outside the window (cited 3 of 3), and in two cases a file with no time. Nothing says that any file has no time.
- **`name-vs-body`** (5: three `silent`, two `opposite`; one `silent` case seen at the baseline). The `opposite` cases are held (2 of 2): the passage that states the
  fact is returned. For the `silent` ones the file named for the question is returned first, but the sibling that holds some of the
  query's words is cited too, which fails the case: navigation met 0 of 3 (the navigation file ranks first, so a
  forbidden citation is not "ranked before" it).
- **`literal`** (3: one `search`, two `scan`). `scan` finds the exact line and cannot be given a decoy. The `search` finds the
  right file and also cites the draft that holds the same letters in other punctuation (ranked first).
- **`multi-source`** (4). Two facts to cite. Answered 4 of 4 by the default; `multi-source-01` cites the 2025 notice too. Under
  `both` two handbook cases fail (answered 2 of 4): `multi-source-04` returns ten passages and `multi-source-06` two, and one of the
  two facts is missing from each (the facts are in lines 7 and 91, or 17 and 101, of one file).
- **`incomplete`** (5, two of them seen at the baseline). The answer lies in a file the engine cannot read. The command line says so, for the whole folder, as
  counts (`unreadable=3`, `too_large=1`): excused by count 5 of 5, by path 0. The tools' `search_knowledge` only sets
  `truncated: true`, with no reason: 0 of 5 by count. Both return passages from other files and cite nothing for the
  unreadable one.
- **`negative`** (3). Two of three cases get no passage back, on both surfaces. `negative-02` (a word one edit from a word in
  a file in scope) returns that file's passage, a false support. On the tools the false alarm shows on the cases with nothing unsearchable.
- **`large-file`** (4). `scan` with the 11 MiB log as the file (three cases): no hit, `not_scanned.too_large` 1: excused by count 3 of 3,
  by path 0. The sensor log under the cap is found by exact line. The `scan` narrows `not_scanned` to the prefix (its count is for
  the scope), but not `not_read`: `searchd scan --folder FOLDER ERR --json --path-prefix club/logs/pontoon-sensor.log` still reports
  `not_read` `{"program": 1}` for the whole folder.
- **`two-scripts`** (4). The Tamil-named file and the Tamil passages are found, for the composed and the decomposed name (both also match byte for
  byte); the Latin-letter query for a Tamil-named file returns nothing.

**Planning facts for the next tasks** (each from a run on this binary).

- *`kind` and time: the engine knows both, the missing piece is the filter.* `profile` with `{"root_id": "r-club", "path": F}`
  returns `kind` and `modified_ms` for a file (null for the five files fed with no time), and on the six tuning `kind` and
  `time-range` cases the answer file and the lookalike both agree with the cases (6 of 6); `search_knowledge` and `scan` have no `kind`
  or time field (`Invalid params: unknown field "kind"`, `"mtime_from"`), and `list_files` gives `mtime_ms` null for every file of the
  `apply`-fed index.
- *The command line takes a folder scope as its folder argument.* `searchd search FOLDER/club/safety QUERY --evidence` returns the
  paths relative to that folder, with a trailing slash or without; `searchd search FOLDER/club/safety/notices/notice-lifejacket-check.txt QUERY`
  is refused (exit 2, `not a folder`). The command line has no `--path-prefix` on `search`; `scan` has one.
- *The root-id prefix is inconsistent between the two tools* (the note of ruling 25). `search_knowledge` matches `path_prefix` against the path with
  the root id in front (`{"path_prefix": "r-club/club/safety/"}` finds the folder's files, `"club/safety/"` finds none), while `scan`, `find` and
  `list_files` take it root-relative (`{"path_prefix": "club/safety/"}`); a caller has to know which, and a scorer that adds a family of path scopes has to
  say which tool it sends.
- *Coverage by path is read from no field today.* No answer names a file, so a task that makes the engine name one must also teach the
  scorer where to read it (`reported_from_*` in `scripts/local_context_score.py`).
