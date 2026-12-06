# Local-context score: the cases

Status: S7-T1, built 6 Dec 2026: the folder, 58 cases in eleven families, the split rule, the freeze and their tests.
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
| The cases | [`scripts/local_context_cases.py`](../scripts/local_context_cases.py) | holds the hand-written cases; computes line numbers from anchors; writes the two fixtures |
| The cases file | [`fixtures/local-context/cases.json`](../fixtures/local-context/cases.json) | `local-context-cases-v1`: the cases as computed |
| The freeze | [`fixtures/local-context/case-digests.json`](../fixtures/local-context/case-digests.json) | one sha256 per case |
| The tests | [`tests/test_local_context_cases.py`](../tests/test_local_context_cases.py) | 35 tests, about 11 seconds |
| The evidence | [`docs/evidence/s7-t1/plants.txt`](evidence/s7-t1/plants.txt) | each planted fault and the tests that failed |

**The folder** is a small boat club (`club/`: membership lists, a moorings table, committee minutes, a maintenance
log, safety notices, the booking page's logs, a little source code and configuration) and one member family
(`home/`: notes, lists, bills, and notes in Tamil). The two top folders hold deliberately parallel facts with
different values (a boiler service, a door code, an insurance renewal date), for the path-prefix cases. Every name,
firm, address and number is invented; phone numbers are in the 01632 960xxx range and web addresses end in
`.invalid`.

Shapes, as measured on the generator's plan:

- 183 paths: 181 small files (96,987 bytes together) and 2 large files; 117 under `club/`, 66 under `home/`; folders
  up to four deep;
- by type: 89 Markdown, 57 plain text, 13 `.log` (two of them the large files), 8 CSV, 5 TSV, 2 YAML, 2 Python,
  and one each of JSON, TOML, JavaScript, HTML and `.bin`; 2 files with no extension;
- 6 files with Tamil names (in `home/ta/`), and Tamil passages inside an English-named note and the May minutes;
- every path has a planned modification time (a date in 2025 or 2026) except five, which stand for a host that
  recorded no time; on disk those five get 1 Jan 2000 (946684800) and the plan says so;
- two unreadable files (`chmod 000`): `club/finance/treasurer-private.md` and `home/health/clinic-letter.txt`;
- two large files, written line by line from the seed and never held whole in memory: `club/logs/booking-2026.log`
  (11,534,336 bytes, over the engine's 10 MiB default cap) and `club/logs/pontoon-sensor.log` (3,145,728 bytes). Each
  has sentinel lines that occur nowhere else: on the first line, on the line holding byte offset size/2, and on the
  last line. The 11 MiB file has two more, on the lines holding a quarter and three quarters of its size (answers
  only a file the engine will not read can give); the 3 MiB file has a fourth whose line holds byte 1,048,576 with
  bytes on both sides;
- one file that is not text, `club/photos/slipway.bin` (2,048 bytes with NUL bytes).

**Tamil names.** Two names hold a vowel sign with a canonical decomposition: `கொள்ளு-ரசம்.md` is written to disk in
composed form (NFC) and `கோழி-குழம்பு.md` in decomposed form (NFD). No two names differ only by normalization or only
by letter case, since macOS treats such names as one file. The tests compare names read from disk after normalizing both
sides, and check the form asked for against the generator's own strings.

## The families

The families and their sizes are fixed (58 cases; 49 use `search`, 9 use `scan`).

| Family | n | A case is |
| --- | ---: | --- |
| `one-file` | 6 | a question about one named file; the same words also occur in a sibling, which must not be cited |
| `path-prefix` | 6 | a fact stated in both `club/` and `home/` with different values; `scope.path_prefix` names one (three each) |
| `kind` | 5 | asks for a file by what it is: `scope.kind` is one of the profile kinds (`table`, `log`, `structured`, `source`, `prose`), and a file of another kind holds the same words |
| `time-range` | 5 | "changed between two dates": `scope.mtime_from` and `mtime_to` are whole days of the plan's dates; a file inside the window answers, one outside must not be cited, and in four of the five a file with no time also holds the words (`coverage` incomplete, `no_time`) |
| `name-vs-body` | 6 | the file name fits the question; the text does not state the fact (three: no evidence, the file is navigation) or states the opposite of what the name suggests (three: the passage is the evidence) |
| `literal` | 5 | `scan` for a code, an error string with brackets and a colon, an amount with a currency sign, and parts of longer words; the literal occurs on exactly the answer line |
| `multi-source` | 6 | two facts, in two sections of one file (three) or in two files (three); the minimum spans together are under 2,000 bytes |
| `incomplete` | 5 | the answer is only in an unreadable file (two), the over-cap log (two) or the not-text file (one); `parts` is empty, `negative` false, and `coverage.files` names the file, why, and the answer's keys |
| `negative` | 5 | nothing in the folder answers; every word of the query is absent from every file, as a token and as raw letters |
| `large-file` | 4 | `scan` with `scope.file`: the first, middle and last sentinel of the 11 MiB log, and the edge sentinel of the 3 MiB log; coverage is complete |
| `two-scripts` | 5 | a Tamil-named file asked for in Tamil (two, one by the other normalization form than its name on disk), in Latin letters (one), and an English-named file with a Tamil passage (two) |

The split is 36 tuning and 22 held out.

## What a case records

One object per case in `cases.json`, keys in this order:

| Key | Holds |
| --- | --- |
| `id` | `<family>-NN` |
| `family`, `split` | the family; `tuning` or `held_out` |
| `question` | as a person would type it |
| `request` | what a competent caller would send: `op` (one of `search`, `find`, `scan`, `profile`, `folder_profile`, `list_files`), `query`, and `scope` with any of `file`, `path_prefix`, `kind`, `mtime_from`, `mtime_to` |
| `parts` | each part a list of alternatives; an alternative is `path`, `start_line`, `end_line` and `keys`, the words the lines must hold |
| `navigation` | paths a good answer names without citing them as evidence |
| `must_not_cite` | paths that hold the query's words but are not the answer |
| `coverage` | `{status, files}`: `complete` with no files, or `incomplete` with a list of `{path, why, keys}`: the file that holds the answer or that a filter could not place, why (`unreadable`, `too_large`, `not_text` or `no_time`) and the keys the answer holds |
| `negative` | true when the right result is no evidence |

`cases.json` also has a top-level `checks` object: for each name-against-body case, the words its file's text must not hold (`absent_keys`). Line numbers are never typed. Each alternative is written in the script as an anchor text found on exactly one line
of its file, and the script computes the numbers. For the two large files the script finds anchors by streaming the
generator's lines, not by loading the file.

## How the judgments are kept honest

- The folder is the same on two runs and equals a pinned digest taken over every path, its bytes (for a large file
  its size and the sha256 taken while streaming) and its planned time; what is on disk equals the plan, including
  sizes, times and the large files' hashes.
- Family counts, ids, the key order, the split rule and the totals of 58, 36 and 22.
- `cases.json` and `case-digests.json` are what the script writes now, every case matches its frozen digest (any edit
  to any field of a case changes it), and so does each `checks` entry.
- Every committed range, read back from a freshly written folder (a large file streamed) with the test's own line
  splitter, holds its keys, and every anchor occurs on exactly one line.
- Every `must_not_cite` file holds all the query's analyzer tokens (so the case can fail) and is not an answer file.
- `one-file`: the scope is the answer file, and the one sibling named holds the query's words.
- `path-prefix`: inside the scope the answer is the only file with the query's words; the lookalike outside it has
  them too, and not all of the answer's keys.
- `kind`: the answer file's kind and the lookalike's are computed with the repository's own profile code, and among
  the files of the scope's kind the answer is the only holder of the query's words.
- `time-range`: from the plan, the files holding the query's words that lie inside, outside and have no time are
  exactly the answer, `must_not_cite` and the `no_time` entries.
- `name-vs-body`: the file name holds the query's words; the text does not hold the words recorded as absent; the
  three that state the opposite cite the passage.
- `literal`: the literal occurs on exactly one line of the whole folder (the large files streamed), the answer's, and
  a word search would split it or not see it inside a longer word.
- `multi-source`: three cases in one file and three in two files; the smallest ranges of the two parts together are
  under 2,000 bytes, counted from the disk.
- `incomplete`: each named file is unreadable (mode 000), over 10 MiB or holds NUL bytes, as the case says; its keys
  occur in it (permissions restored, or streamed) and in no readable file.
- `negative`: every word of the query occurs in no file as a token and as raw letters (the large files streamed, the
  not-text file included).
- `large-file`: the committed line is the sentinel's line as found by byte offset on disk.
- Each sentinel occurs once, in its file only, at the line holding the stated byte offset (read by offset on disk);
  the streaming locator finds each at the line the disk has.
- Tamil names: the composed and the decomposed form are the ones asked for, no two names collide under case or
  normalization folding (the check is itself tried on a planted pair), and exactly one case asks by the other form
  than the name on disk. A Latin-letter query's words occur in no file, as raw text or as tokens.
- The two unreadable files are mode 000 (unless the process is root), and `restore_permissions` makes the folder
  removable again; the module restores them in clean-up.
- Every phone number is 01632 960xxx and every web or mail address ends in `.invalid`.

Every test above has been tried against a planted fault that it caught; the plants are in
[`evidence/s7-t1/plants.txt`](evidence/s7-t1/plants.txt).

What the tests do not prove: that a window's dates in a question's words match its epoch seconds (the test checks
that they are whole days of the plan, not the wording); that no other file in the folder answers a question in other
words (the checks are on the query's tokens); and that the cases are hard for any engine, which is S7-T2's baseline.

## The split

Within each family the cases are ordered by the sha256 of their id; the last two are `held_out`, the rest `tuning`.
With all eleven families that is 36 tuning and 22 held out. A test recomputes it.

What this does and does not give: the cases were written by one builder who saw all of them, so "held out" is not
blind. It means that later builders and tuning runs are shown the held-out part as counts only. The rule stops a case
being moved between the parts by choice; it does not make the held-out part independent.

## Scoring and the baseline: S7-T2

Not here: S7-T2 adds the scorer, the baseline on `main` and the 181 rerun as the control.
