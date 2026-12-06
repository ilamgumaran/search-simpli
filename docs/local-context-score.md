# Local-context score: the cases

Status: S7-T1, stop point 1 (6 Dec 2026). The folder, the case format, the split rule and the freeze are built; two
of the eleven families are written (`one-file`, 6 cases, and `two-scripts`, 5 cases: 11 of the 58). The other nine
are written after the first stop point, and this document is completed then. Plan:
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
| The tests | [`tests/test_local_context_cases.py`](../tests/test_local_context_cases.py) | 26 tests (25 run, 1 skipped until all families exist), about 8 seconds |
| The evidence | [`docs/evidence/s7-t1/plants.txt`](evidence/s7-t1/plants.txt) | each planted fault and the tests that failed |

**The folder** is a small boat club (`club/`: membership lists, a moorings table, committee minutes, a maintenance
log, safety notices, the booking page's logs, a little source code and configuration) and one member family
(`home/`: notes, lists, bills, and notes in Tamil). The two top folders hold deliberately parallel facts with
different values (a boiler service, a door code, an insurance renewal date), for the path-prefix cases. Every name,
firm, address and number is invented; phone numbers are in the 01632 960xxx range and web addresses end in
`.invalid`.

Shapes, as measured on the generator's plan:

- 146 paths: 144 small files (92,983 bytes together) and 2 large files; 91 under `club/`, 55 under `home/`; folders
  up to four deep;
- by type: 67 Markdown, 45 plain text, 12 `.log` (two of them the large files), 7 CSV, 4 TSV, 2 YAML, 2 Python,
  and one each of JSON, TOML, JavaScript, HTML and `.bin`; 2 files with no extension;
- 6 files with Tamil names (in `home/ta/`), and Tamil passages inside an English-named note and the May minutes;
- every path has a planned modification time (a date in 2025 or 2026) except five, which stand for a host that
  recorded no time; on disk those five get 1 Jan 2000 (946684800) and the plan says so;
- two unreadable files (`chmod 000`): `club/finance/treasurer-private.md` and `home/health/clinic-letter.txt`;
- two large files, written line by line from the seed and never held whole in memory: `club/logs/booking-2026.log`
  (11,534,336 bytes, over the engine's 10 MiB default cap) and `club/logs/pontoon-sensor.log` (3,145,728 bytes). Each
  has sentinel lines that occur nowhere else: on the first line, on the line holding byte offset size/2, and on the
  last line. The 3 MiB file has a fourth whose line holds byte 1,048,576 with bytes on both sides;
- one file that is not text, `club/photos/slipway.bin` (2,048 bytes with NUL bytes).

**Tamil names.** Two names hold a vowel sign with a canonical decomposition: `கொள்ளு-ரசம்.md` is written to disk in
composed form (NFC) and `கோழி-குழம்பு.md` in decomposed form (NFD). No two names differ only by normalization or only
by letter case, since macOS treats such names as one file. The tests compare names read from disk after normalizing both
sides, and check the form asked for against the generator's own strings.

## The families

The families and their sizes are fixed. "Written" says which exist at this stop point.

| Family | n | A case is | Written |
| --- | ---: | --- | --- |
| `one-file` | 6 | a question about one named file; the same words also occur in a sibling, which must not be cited | 6 |
| `path-prefix` | 6 | a fact stated in both `club/` and `home/` with different values; the scope names one | 0 |
| `kind` | 5 | asks for a file by what it is (table, log, structured data, source, prose) | 0 |
| `time-range` | 5 | "changed between two dates": files inside, outside, and with no time | 0 |
| `name-vs-body` | 6 | the file name fits the question, the text does not state the fact (three), or states the opposite of what the name suggests (three) | 0 |
| `literal` | 5 | a code, an error string with punctuation, an amount, part of a word | 0 |
| `multi-source` | 6 | two facts, in two sections of one file (three) or in two files (three); the minimum spans together are under 2,000 bytes | 0 |
| `incomplete` | 5 | the answer is only in an unreadable file (two), the over-cap log (two), the not-text file (one) | 0 |
| `negative` | 5 | nothing in the folder answers; every key word of the query is absent from every file | 0 |
| `large-file` | 4 | the first, middle and last sentinel of the 11 MiB log, and the edge sentinel of the 3 MiB log | 0 |
| `two-scripts` | 5 | a Tamil-named file asked for in Tamil (two, one by the other normalization form than its name on disk), in Latin letters (one), and an English-named file with a Tamil passage (two) | 5 |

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
| `coverage` | `{status, files}`: `complete`, or `incomplete` with a list of `{path, why}` where `why` is `unreadable`, `too_large`, `not_text` or `no_time` |
| `negative` | true when the right result is no evidence |

Line numbers are never typed. Each alternative is written in the script as an anchor text found on exactly one line
of its file, and the script computes the numbers. For the two large files the script finds anchors by streaming the
generator's lines, not by loading the file.

## How the judgments are kept honest

- The folder is the same on two runs and equals a pinned digest taken over every path, its bytes (for a large file
  its size and the sha256 taken while streaming) and its planned time; what is on disk equals the plan, including
  sizes, times and the large files' hashes.
- Family counts, ids, the key order, the split rule and (once all families exist) the totals of 58, 36 and 22.
- `cases.json` and `case-digests.json` are what the script writes now, and every case matches its frozen digest; any
  edit to any field of a case changes its digest.
- Every committed range, read back from a freshly written folder with the test's own line splitter, holds its keys,
  and every anchor occurs on exactly one line.
- Every `must_not_cite` file holds all the query's analyzer tokens (so the case can fail) and is not an answer file;
  a one-file case's scope is its answer file.
- Each sentinel occurs once, in its file only, and at the line holding the stated byte offset (read by offset on
  disk); the streaming locator finds each at the line the disk has.
- Tamil names: the composed and the decomposed form are the ones asked for, no two names collide under case or
  normalization folding (the check is itself tried on a planted pair), and exactly one case asks by the other form
  than the name on disk. A Latin-letter query's words occur in no file, as raw text or as tokens.
- The two unreadable files are mode 000 (unless the process is root), and `restore_permissions` makes the folder
  removable again; the module restores them in clean-up.
- Every phone number is 01632 960xxx and every web or mail address ends in `.invalid`.

Tests of ruling 7 that need a family not yet written (a negative case's words absent from every file, the
incomplete family's files, name against body) are added with those families.

## The split

Within each family the cases are ordered by the sha256 of their id; the last two are `held_out`, the rest `tuning`.
With all eleven families that is 36 tuning and 22 held out. A test recomputes it.

What this does and does not give: the cases were written by one builder who saw all of them, so "held out" is not
blind. It means that later builders and tuning runs are shown the held-out part as counts only. The rule stops a case
being moved between the parts by choice; it does not make the held-out part independent.

## Scoring and the baseline: S7-T2

Not here: S7-T2 adds the scorer, the baseline on `main` and the 181 rerun as the control.
