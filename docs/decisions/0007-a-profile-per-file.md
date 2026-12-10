# ADR 0007 · A profile per file: what each file holds, stored or computed

**Later status (10 Dec 2026):** accepted 30 Nov 2026; its Part 2a (the record, `profile` and `folder_profile`) implemented by [S6-T28](../tasks/S6-T28.md) (merged 3 Dec 2026); Part 2b (`list_files` `with_profile`, the `file` object on `evidence` and `search_knowledge`) not built.

**Status:** design note of [S6-T28](../tasks/S6-T28.md), Part 1. Written from `main` at `1046936` before any engine
code, on 30 Nov 2026. Plan step [H4](../plans/2026-11-22-text-search-implementation-spec.md#h4-a-profile-per-file).

- **Line numbers** are `main`'s at `1046936`.
- **How each claim is known:**
  - *read*: from the code;
  - *shown*: a run, with its evidence file in [`docs/evidence/s6-t28/part1/`](../evidence/s6-t28/part1/);
  - *measured*: a timed run;
  - *argued*.
- **Nothing in the engine changed.** No file under `zig/src/`, `contracts/`, `zig/include/`, `bindings/` or `src/`
  was changed.
- **The prototypes** are in [`scripts/prototypes/s6t28/`](../../scripts/prototypes/s6t28/), described in
  [section 10](#10-the-prototypes-what-they-do-and-what-they-cannot-show):
  - `profile_v1.py`: the rules;
  - `generator_kinds.py`: the judged folder's kinds, fixed before the rules ran;
  - `profile_bench.zig`: the cost at engine speed;
  - `build_times.py`: the base times;
  - `mtime_demo.py`: ruling 4;
  - `which_files.py`: ruling 9.

**The recommendation in one paragraph.** `profile-v1` is buildable as the specification draws it, with four
corrections (section 13):

- `terms` must be scored on the **visible scope's** statistics, as search is, not on "the index's own counts".
  The index's own counts reflect hidden files (shown).
- `terms` and `same_as` depend on the request's scope, so they are **computed on request** whatever else is stored.
- `dates` as `{count, earliest, latest}` cannot answer "which files mention a date in March" exactly (shown).
- `content_hash` and `modified_ms` are not where the specification says a reader can get them.

The decision list for `kind` agrees with the generator on **270 of 270** judged files, the first time it was run.
No disagreement.

**On stored or computed, the threshold splits.** The specification's rule stores the record if either test holds:
a 10k folder summary computed on request takes more than 250 ms, or the stored section costs less than 3 % of the
index. Measured on the three 10k corpora (the least of 7 runs):

| Corpus | Summary computed on request | Stored section's share of the index | The rule says |
| --- | ---: | ---: | --- |
| timing-10k | 66.7 ms | 5.52 % | computed |
| prose-10k | 163.1 ms | 2.19 % | stored |
| tamil-10k | 394.7 ms | 3.60 % | stored |

- A stored summary takes about 1 ms on every corpus.
- Storing adds 9.8 % to 25.5 % to a build's time.
- Storing adds under 0.2 % to a one-file update.

I recommend **stored, as an optional section**:

- it holds the fields that depend on the file alone;
- an index without it is answered by computing on request (section 6).

This is for the orchestrator to rule.

**On the modification time:**

- The walk can record it from the `stat` it already makes, with no new system call.
- The only output a caller gets that changes is `list_files`' `mtime_ms`, from `null` to a number.
- The index's `state` section and `MANIFEST` change bytes (same lengths); every other section is byte for byte
  the same (shown on all four folders).

**Part 2 should be two tasks** (section 12). The note stops here for the orchestrator.

## 1. What the index keeps per file today, and where a record could be made

**What a reader can see per file** (*read*):

- **Documents section**: one record per chunk, not per file (`hybrid.Document`, `zig/src/core/hybrid.zig` 7–30):
  - the path;
  - the chunk's lines;
  - the chunker;
  - the Markdown heading path.

  The judged folder has 270 files and 454 chunks (*shown*, `bench-profile.txt`).
- **Source section** (`HYBSRC02`, `zig/src/core/source.zig` 146–175), per file:
  - path, `line_count`, `sha256`;
  - where its bytes are, or the recipe to rebuild them from chunks;
  - the bytes come back through `Section.fileBytes` (321–330), which checks the SHA-256 at every read.

  A file of a root with `retain_source: false` has no source record:
  - only retained files are put into the section (`zig/src/core/apply.zig` 2923–2926);
  - `local` roots declared through `apply` are not retained by default (230–234);
  - `searchd index` retains (`zig/src/core/indexer.zig` 545).
- **State section** (`state-N.hybstate`), per file: hash, size, **`mtime_ms`**, status, chunker, moves
  (`zig/src/core/incremental_state.zig` 67–80). It is read **only by writers**: "An open never touches it"
  (`zig/src/core/state_section.zig` 1–10).
- **`list_files`** writes `mtime_ms: null` for every file:
  - `zig/src/ops/ops.zig` 551–554 (the doc comment) and 604–607;
  - the schema says `{"type": "null"}`, "Always null in contract 2.0.0"
    (`contracts/tools/list_files.result.schema.json` 109–111).

  Shown: `mtime-judged.txt`, step 4.

**What a reader cannot see.** There is no kind, script, date or number, and no modification time, for any index:

- `searchd index`'s walk sets no `mtime_ms` (`indexer.zig` 413–422).
- A host's `apply` may send one (`apply.zig` 438–441). It is kept in the state section (1162), which no reader
  opens.

**Where a record could be made** (*read*):

| Place | What is in hand | Cost and reach |
| --- | --- | --- |
| At the walk (`walkFolder`, `indexer.zig` 267–296) | Paths only. The file is stated for its size later, in apply (`apply.zig` 1084–1090). | Too early: the bytes are not read yet. |
| **At apply, per changed file** (`apply.zig` 1070–1186) | The bytes, read and hashed (`readChecked`, 1107), for every walked file, changed or not. | The one place where every file's bytes are in memory, retained or not. A carried file (same hash, same chunker, 1168–1181) keeps its record unchanged. |
| At publish (`apply.zig` 2835–2960, the source section's writer) | Retained files' bytes, and carried records. | Same reach as above for retained files. Nothing for a non-retained file. |
| **On request** (a reader) | `fileBytes` per file (`source.zig` 321), the dictionary and postings. | Only files with a source record. A non-retained root's files cannot be profiled. |

So (b), stored, made at apply, is the only way to profile a file of a non-retained root. Under (a), such a file has
no bytes and no hash for a reader (argued from the rows above).

## 2. The record: `profile-v1`

The record is the specification's, field by field (ruling 1), with key order:

```
root_id, path, kind, bytes, lines, scripts, title, headings, terms, dates, numbers, table,
modified_ms, content_hash, same_as
```

What `dates` is and where `terms` comes from are corrected in [section 13](#13-where-the-rulings-and-the-specification-do-not-fit-the-code).
JSON shape:

```json
{"root_id":"r-legacy","path":"data/costs.csv","kind":"table","bytes":155,"lines":4,
 "scripts":[{"script":"Latin","percent":100}],"title":"date,who,what,amount",
 "headings":["date","who","what","amount"],"terms":["amount","back","cleaner","…"],
 "dates":{"count":3,"earliest":"2026-01-15","latest":"2026-04-02","ambiguous_dates":0},
 "numbers":{"plain":1,"amounts":2},"table":{"delimiter":"comma","columns":4,"rows":3,"header":true},
 "modified_ms":null,"content_hash":"…64 hex…","same_as":0}
```

(The fixture `data/costs.csv`, from `fixtures.jsonl`; `terms` shortened here.)

## 3. `kind`: the decision list

### 3.1 The head

- **The head** is the first 65,536 bytes of the file after a UTF-8 byte-order mark, cut back to a code-point
  boundary.
- **When the file is longer:**
  - the head's last line is dropped (it may be cut);
  - a JSON or XML parse accepts a valid prefix.
- **Lines** are `str.splitlines` lines, as the engine numbers them (`core.line_starts`).
- **The kind tests read the head only.** Every other field reads the whole file.

### 3.2 The rules, in order (the first that holds decides)

| Rule | Holds when | Kind |
| --- | --- | --- |
| K1 | No non-blank line. | `other-text` |
| K2 | The first non-whitespace character is `{` or `[`, and the head is one complete RFC 8259 JSON value (a valid prefix of one when cut). | `structured` |
| K3 | At least 2 non-blank lines, each one complete JSON object or array (JSON lines). | `structured` |
| K4 | After an optional `<?xml …?>`, the head starts `<!doctype html` or `<html` (any case). | `source` (a web page) |
| K5 | The head starts with `<` and passes a shallow tag check: tags nest and close, one root, no text outside it; comments, CDATA, processing instructions and declarations are skipped. | `structured` |
| K6 | A table: see section 3.3. | `table` |
| K7 | A log: at least 2 stamped records, and stamped records are more than half of the records. A *record* is a non-blank line that does not start with whitespace. *Stamped* means it starts (after an optional `[`, `(` or `<`) with `YYYY-MM-DD` (or `/`, `.`), `HH:MM[:SS]`, a syslog `Mon dd hh:mm:ss`, or a level word: `TRACE` `DEBUG` `INFO` `NOTICE` `WARN` `WARNING` `ERROR` `ERR` `FATAL` `CRITICAL` `CRIT` `SEVERE`. Indented continuations (stack frames) do not count against it. | `log` |
| K8 | The extension, where the content gave no certain shape: see section 3.4. | as the table |
| K9 | The first non-blank line starts `#!`. | `source` |
| K10 | At least one ATX heading or code fence (`core._markdown_structure`), and at least 2 lines with Markdown syntax (heading, fence marker, list item, `[text](url)` link, pipe row). | `markdown` |
| K11 | At least 3 non-blank lines, and at least half are code lines. A *code line* starts with a keyword (`def `, `class `, `import `, …), ends with `;`, `{`, `}` or `):`, or holds ` = `, `==`, `=>`, `->`, `::`, `()` (`profile_v1.code_like`). | `source` |
| K12 | Key-value text. At least 3 non-comment lines, at least 80 % of them `key: value`, `key = value` or `[section]`. Also needs at least one `[section]` line, one `key = value` line, or a bare `key:` followed by an indented line. | `structured` |
| K13 | A list. At least 2 non-blank lines, at least 70 % of them items. An *item* holds a letter or digit, and is either a bullet (`-` `*` `+` `•` `N.` `N)`) or at most 60 code points not ending in `.` `!` `?` `…` `。` `।` `؟`. | `list` |
| K14 | Prose: letters (General_Category L or M) are at least a third of the head's non-space code points. | `prose` |
| K15 | Otherwise. | `other-text` |

### 3.3 K6, the table test

- **Delimiters** are tried in the order tab, comma, semicolon, pipe. The first that passes decides.
- **Records:**
  - tab, comma and semicolon records are RFC 4180 records: a `"` at a field's start quotes it, `""` inside is one
    quote, and a quoted field may span lines;
  - a pipe row is a line whose stripped text starts and ends with `|`.
- **c** is the most common field count. A tie goes to the larger count.
- **The test passes when** all three hold:
  - c is at least 2 for tab and pipe, and at least 3 for comma and semicolon, except 2 for comma in a `.csv`
    file;
  - at least 2 records have c fields;
  - those records are at least 80 % of all records.

### 3.4 K8, the extension tables

| Kind | Extensions and names |
| --- | --- |
| `markdown` | `.md` `.markdown` `.mdown` `.mkd` `.mkdn` |
| `structured` | `.json` `.jsonl` `.ndjson` `.geojson` `.yaml` `.yml` `.toml` `.ini` `.cfg` `.conf` `.properties` `.plist` `.xml` `.xsd` `.xsl` `.xslt` |
| `table` | `.csv` `.tsv` `.tab` `.psv` |
| `log` | `.log` |
| `source` | 68 extensions (`profile_v1.SOURCE_EXT`), and 12 names such as `Makefile` and `Dockerfile` |

### 3.5 Where the order matters

The content tests come before the extension, as the specification says ("from content first, extension second"):

- A `.md` file that is a pipe table under a title is a `table` (K6 before K8).
- A `.txt` log with stack traces is a `log` (K7).

### 3.6 Run over the judged folder

*Shown*, `kind-agreement.txt`:

- **Agreement: 270 of 270 (100.0 %)**, against labels written down before the rules were run:
  - the labels are in `generator-kinds.json`, committed in `5c3b422`;
  - `scripts/gen_text_search_corpus.py` has no kind field, so each filler function's kind and each of the 93
    planted files was labelled by reading, with the reason.
- **Disagreements: none.**
- **Which rule decided:**

  | Rule | Files |
  | --- | ---: |
  | K8 | 170 |
  | K13 | 41 |
  | K14 | 26 |
  | K7 | 20 |
  | K6 | 8 |
  | K2 | 2 |
  | K4 | 2 |
  | K5 | 1 |

**What the 100 % does and does not say** (argued):

- The judged folder is regular: 170 files are decided by their extension, and they are the generator's own
  Markdown, YAML and source files.
- The hard cases are fewer than ten files. They are:
  - the two `.md` pipe tables;
  - the `.txt` logs;
  - comma lists written as one sentence (prose);
  - `name: item` lists (list, not structured: K12 needs 80 % keys of the identifier shape and a section or
    assignment).

  They all fall the right way.
- The three 10k corpora are Markdown only, so they test nothing of `kind`.
- **Ruling 10, no tuning to the set.** The rules were written before the first run. That run gave 270 of 270
  (`kind-agreement-first-run.txt`). After it, two rules changed:
  - K13, an item must hold a letter or digit;
  - K14, a third of letters, not a half.

  They changed because of two invented fixtures (`misc/rule.txt`, `notes/dates.txt`, section 4), not because of
  a judged file. The judged result did not change.

### 3.7 Mixed files (ruling 2)

*Shown*, `kind-agreement.txt`. Each counted line of the head is claimed by one kind
(`profile_v1.line_claims`, the rule in its docstring):

- Headings, fence markers and a pipe table's separator row are not counted.
- In a file decided `source`, `structured` or `log`, every line belongs to that kind.

**4 files** have two kinds each claiming more than a third of the lines, all `list` + `prose` inside Markdown:

| File | Decided | Claims |
| --- | --- | --- |
| `archive/boiler-2025.md` | markdown | prose 3/5, list 2/5 |
| `home/house/boiler.md` | markdown | prose 4/7, list 3/7 |
| `toolshare/meetings/2026-05-committee.md` | markdown | list 3/5, prose 2/5 |
| `toolshare/meetings/2026-09-committee.md` | markdown | list 3/5, prose 2/5 |

No file mixes table with prose, or log with anything. Shares are not built (ruling 2).

## 4. Every other field's rule

**`bytes`, `lines`.**

- `bytes` is the file's size, a byte-order mark included.
- `lines` is the engine's line count (`len(core.line_starts(data)) - 1`):
  - CRLF counts as one line end;
  - a last line without a terminator counts.

  The source section already holds both (`source.zig` 146–159).

**`scripts`.**

- **Counted:** every code point of the whole file (after the byte-order mark) whose General_Category is L*, M*, Nl
  or No.
  - So: Nd digits, punctuation, symbols and ZWJ/ZWNJ do not count.
  - Neither do the generic combining blocks U+0300–036F, 1AB0–1AFF, 1DC0–1DFF, 20D0–20FF and FE20–FE2F, which
    belong to no one script.
  - Tamil vowel signs (Mc/Mn in 0B80–0BFF) count as Tamil.
- **Each counted code point** is placed by a fixed table of 69 Unicode block ranges into 33 scripts
  (`profile_v1.SCRIPT_BLOCKS`). Anything outside the table is `Other`.
- **Output:**
  - the top 3 scripts by count, ties broken by name;
  - `percent` is `(200·count + total) // (2·total)` (an integer, rounded half up);
  - the listed percents never sum above 100 (S6-T28 rework 2, ruling T7): rounding half up can make three shares
    sum to 101, never more; then the last listed share that was rounded up is lowered by one;
  - an empty list when nothing counts.
- **This is a block table, not the Unicode Script property.** The engine has no Script table
  (`zig/src/core/unicode_tables.zig` holds letter, digit, mark and fold tables only). A block table of 69 ranges is
  enough for "Latin, Tamil, Han, …" and needs no new generated table.

**`title`.**

- For a file with a Markdown extension, or decided `markdown`: the text of the first heading, by the outline's
  rules (`core._markdown_structure`: front matter skipped, ATX and Setext headings, not inside fences).
- Otherwise: the first non-blank line, stripped.
- At most 120 code points. `null` for an empty file.
- The cut never parts a letter from the marks that follow it (S6-T28 rework 2, ruling T7): while the first code
  point cut off is a mark (Mn, Mc), the cut moves back one code point, so a letter whose marks would be cut goes
  with them. Headings and keys are cut the same way.
- The specification's rule gives a JSON file the title `{` (fixture `data/plugs.json`). Section 13, item 8, asks
  whether `structured` and `table` should take `null` instead.

**`headings`.** At most 12, each at most 120 code points:

| Kind | What `headings` holds |
| --- | --- |
| `markdown` | Its heading texts. |
| `table` with a header row | The header's field names. |
| `structured` | JSON: the root object's keys. JSON lines: the first object's keys. XML: the names of the root's child elements. YAML, TOML, INI: the unindented keys and section names. |
| Everything else | An empty list. |

All lists are in the file's order. A Markdown file's headings and a table's header fields are kept as the file has
them, repeats too; a structured file's keys are listed once each, at their first appearance (S6-T28 rework 2,
ruling T7: this note said "without repeats" for every list, which the code and the reference never did for
headings).

**`dates`.**

- **Unambiguous shapes:**
  - `YYYY-MM-DD`;
  - `YYYY/MM/DD`;
  - `D[st|nd|rd|th] Month YYYY`;
  - `Month D[st|…], YYYY`.

  Months are English names, full or 3 letters, or `Sept`, in any case.
- **A date counts only if it is a valid calendar date** with a year from 1000 to 9999. `2026-02-30` and
  `31 Feb 2026` do not count.
- **Boundaries:** not after `[0-9A-Za-z_/.-]` (the ISO and slash forms) or `[0-9A-Za-z_]` (the month forms), and
  not before a digit.
- **Ambiguous shapes** are counted in `ambiguous_dates` and never read:
  - `D/D/YY`, `D/D/YYYY`, `D.D.YYYY`, `D-D-YYYY`;
  - D is 1 or 2 digits, both parts at most 31, at least one at most 12;
  - not inside an unambiguous date.
- **Output:** `{count, earliest, latest, ambiguous_dates}`, with `earliest` and `latest` as ISO dates. No locale
  hint (ruling 2, H4-Q3).

**`numbers`.**

- **Masked first:** date spans and `H:MM[:SS]` times are blanked.
- **A number** is a maximal run `\d+([.,]\d+)*` not touching a letter, a digit or `_`. So `1,234.50`, `2.3.1` and
  `48213` are each one number.
- **An amount** is a number with one of these next to it:
  - a currency sign before or after, with at most one space: `£ $ € ¥ ₹ ₩ ₽ ¢ ₺ ₪ ₫ ฿`;
  - a currency code from a list of 20 (GBP, USD, EUR, INR, …), set apart by one space.
- **Output:** `{plain, amounts}`.
- **The digits of an invalid date count as plain numbers.** `2026-02-30` is three numbers (fixture
  `notes/dates.txt`).

**`table`.**

- **Only for `kind = table`:** `{delimiter, columns, rows, header}`. `delimiter` is `tab`, `comma`, `semicolon` or
  `pipe`; `columns` is c.
- **Is the first row a header?**
  - For a pipe table: when the first row of c fields is not itself a separator row and the next record is a
    separator row (`:?-+:?` cells). (S6-T28 rework 2, ruling T1: without the first condition a table of separator
    rows only counted its first row both as the header and as a separator, and `rows` went below zero.)
  - Otherwise, all of these must hold:
    - the first record has c fields;
    - every field is non-empty;
    - none is a number or a date;
    - the fields are pairwise distinct;
    - none of them recurs in its column in the next 49 records of c fields (the code and the reference look at 49;
      S6-T28 rework 2, ruling T7, corrects this note's "50").
- **`rows`** is the records of the whole file with c fields, minus the header and the separator rows (S6-T28
  rework 2, ruling T4: the delimiter, c and the header come from the head; the rows are counted over the whole
  file in the pass over the body, a quoted line end kept inside its field).

**`terms`.**

- **Score:** the 12 analysed terms with the highest tf × idf:
  - tf is the count in the file (`core.tokenize`, the analyser);
  - idf is BM25's `ln(1 + (N − df + 0.5)/(df + 0.5))`, as `core._bm25_scores` and the engine use.
  - N and df are **chunk** counts over the request's visible scope (section 7).
- **Ties** go to the term's UTF-8 bytes.
- **A term must have at least two code points and hold a letter.** Digit runs (`06`, `2026`) and single letters
  are left out; the fixtures `logs/app.log` and `src/tool.py` show why.
- **Floating point:** `math.log` and Zig's `@log` are both IEEE f64. Two scores that differ only in the last ulp
  could order differently on two machines. The engine and the reference already rank BM25 in f64 against a golden
  file (`fixtures/bm25-golden.json`). The capability record names `terms` as the one field where ruling 8's byte
  identity rests on that same footing.

**`modified_ms`.** The file's modification time, in milliseconds since 1970, at the walk:

- Python: `st_mtime_ns // 10**6`; Zig: `@divFloor(ns, 1_000_000)`.
- `null` when the time is unknown (section 8).

**`content_hash`.** The lower-case hex SHA-256 of the file's bytes. It comes from the source section's `sha256`
(`source.zig` 159), which a reader has, not from the state section (section 13, item 3).

**`same_as`.** The count of *other* files in the request's scope with the same SHA-256 (section 7).

### 4.1 The fixture list and the expected record of each

*Shown*, `fixtures.jsonl`: one invented fixture per kind, plus the specification's edges, each with its full
expected record:

- the record checked field by field;
- the rule that decided it;
- `terms` from the fixtures' own statistics (one scope of 20 files).

| Fixture | For | `kind` (rule) | bytes / lines | `scripts` | headings | `dates` | numbers plain / amounts | `table` |
| --- | --- | --- | --- | --- | ---: | --- | --- | --- |
| `notes/plain.txt` | prose | prose (K14) | 139 / 3 | Latin 100 | 0 | 0, amb. 0 | 1 / 0 | – |
| `notes/week.md` | markdown | markdown (K8) | 101 / 10 | Latin 100 | 3 | 0, amb. 0 | 0 / 0 | – |
| `data/costs.csv` | table | table (K6) | 155 / 4 | Latin 100 | 4 | 3 (2026-01-15..2026-04-02) | 1 / 2 | comma 4×3, header |
| `data/quoted.csv` | edge: quoted newline, `""` | table (K6) | 75 / 5 | Latin 100 | 3 | 0 | 6 / 0 | comma 3×3, header |
| `data/plugs.json` | structured | structured (K2) | 89 / 6 | Latin 100 | 2 | 1 (2026-03-14) | 0 / 0 | – |
| `data/events.jsonl` | edge: JSON lines | structured (K3) | 142 / 3 | Latin 100 | 2 | 3 (2026-03-14..2026-03-15) | 0 / 0 | – |
| `config/site.yaml` | structured | structured (K8) | 71 / 5 | Latin 100 | 2 | 0 | 2 / 0 | – |
| `site/map.xml` | structured | structured (K5) | 118 / 5 | Latin 100 | 2 | 0 | 1 / 0 | – |
| `logs/app.log` | log | log (K7) | 108 / 3 | Latin 100 | 0 | 3 (2026-06-17) | 0 / 0 | – |
| `logs/trace.txt` | edge: log with Python and Java stack traces | log (K7) | 405 / 12 | Latin 100 | 0 | 5 (2026-06-17) | 3 / 0 | – |
| `src/tool.py` | source | source (K8) | 97 / 7 | Latin 100 | 0 | 0 | 0 / 0 | – |
| `lists/shop.txt` | list | list (K13) | 51 / 5 | Latin 100 | 0 | 0 | 0 / 0 | – |
| `notes/orders.md` | edge: Markdown that is mostly a table | table (K6) | 129 / 6 | Latin 100 | 3 | 2 (2026-07-03..2026-08-19) | 2 / 0 | pipe 3×2, header |
| `notes/mixed.txt` | edge: Tamil and Latin | list (K13) | 167 / 5 | Latin 59, Tamil 41 | 0 | 0 | 0 / 0 | – |
| `empty.txt` | edge: empty | other-text (K1) | 0 / 0 | – | 0 | 0 | 0 / 0 | – |
| `long/line.txt` | edge: one 200,002-byte line | prose (K14) | 200002 / 1 | Latin 100 | 0 | 0 | 0 / 0 | – |
| `misc/rule.txt` | other-text | other-text (K15) | 42 / 4 | – | 0 | 0 | 0 / 0 | – |
| `notes/dates.txt` | edge: every date shape, invalid and ambiguous dates | prose (K14) | 209 / 4 | Latin 100 | 0 | 5 (2026-03-14..2026-04-01), amb. 3 | 7 / 0 | – |
| `notes/windows.txt` | edge: BOM and CRLF | list (K13) | 46 / 3 | Latin 100 | 0 | 0 | 0 / 0 | – |
| `README` | prose, no extension | prose (K14) | 71 / 3 | Latin 100 | 0 | 0 | 0 / 0 | – |

**Two fixtures are judgement calls.** In Part 2 their expected values are set by the orchestrator, not by the
prototype:

- `notes/mixed.txt` is a `list`: five short lines. A reader might call it prose.
- `notes/windows.txt` is a `list`: three short lines without full stops.

## 5. Stored or computed: the measurements

### 5.1 How it was measured

- **The bytes** (*shown*, `sizes-*.txt`, `profile_v1.py sizes`):
  - the prototype's records over each folder;
  - the size each field takes in JSON (UTF-8) and in the proposed stored form (section 6).
- **The times** (*measured*, `bench-profile.txt`, `profile_bench.zig`):
  - every measure 7 times in turn, on the `awake` clock;
  - a measure is thrown out if the `boot` clock, which on macOS keeps running through a sleep, ran more than
    50 ms ahead of it;
  - none was thrown out.
- **`main`'s build and one-file update** (*measured*, `build-times.txt`, `build_times.py`): 5 runs each, with the
  same sleep check. None thrown out.
- **What the machine was doing:**
  - a MacBook Pro (Mac17,9, Apple M5 Pro), on mains power;
  - no user at it (`UserIsActive 0`);
  - load average 1.8 to 2.7 from other processes;
  - this session's own commands only;
  - no `caffeinate`.
  - The runs were at 18:14 to 18:18 on 30 Nov 2026; the wall clock before and after each folder is in the files.
- **"Least" is the least time; "spread" is (most − least)/least.**
- The 10k corpora and the judged folder are those of the earlier tasks, rebuilt in the scratch folder:
  - `gen_text_search_corpus.py` for the judged folder, its digest checked against `judgments.json`;
  - the three 10k corpora are `scripts/gen_timing_corpus.py`'s, `gen_prose_corpus.py`'s and
    `gen_tamil_timing_corpus.py`'s.

### 5.2 Bytes: each field, and the stored section's share of the index

Bytes per file, means over the files (*shown*). The JSON column is what a `profile` answer carries. The stored
column is the section of section 6, which leaves out what the generation already has (`bytes`, `lines`,
`content_hash`) and what depends on scope (`terms`, `same_as`):

| Field | judged JSON / stored | timing-10k JSON / stored | prose-10k JSON / stored | tamil-10k JSON / stored |
| --- | --- | --- | --- | --- |
| `root_id` | 21.0 / 0 | 21.0 / 0 | 21.0 / 0 | 21.0 / 0 |
| `path` | 35.6 / 0 | 31.0 / 0 | 42.8 / 0 | 31.0 / 0 |
| `kind` | 16.6 / 1.0 | 18.0 / 1.0 | 18.0 / 1.0 | 18.0 / 1.0 |
| `bytes` | 11.8 / 0 | 12.2 / 0 | 12.6 / 0 | 13.0 / 0 |
| `lines` | 10.3 / 0 | 10.3 / 0 | 10.7 / 0 | 10.3 / 0 |
| `scripts` | 45.0 / 3.0 | 45.0 / 3.0 | 45.0 / 3.0 | 45.0 / 3.0 |
| `title` | 34.7 / 24.6 | 27.9 / 17.9 | 27.4 / 17.4 | 44.2 / 34.2 |
| `headings` | 34.5 / 19.8 | 52.8 / 36.8 | 44.3 / 29.0 | 85.3 / 69.3 |
| `terms` | 107.5 / 0 | 123.3 / 0 | 124.3 / 0 | 372.3 / 0 |
| `dates` | 77.2 / 5.6 | 70.0 / 2.0 | 70.0 / 2.0 | 70.0 / 2.0 |
| `numbers` | 34.1 / 2.0 | 34.0 / 2.0 | 34.0 / 2.0 | 34.0 / 2.0 |
| `table` | 14.5 / 1.1 | 13.0 / 1.0 | 13.0 / 1.0 | 13.0 / 1.0 |
| `modified_ms` | 28.0 / 8.0 | 28.0 / 8.0 | 28.0 / 8.0 | 28.0 / 8.0 |
| `content_hash` | 82.0 / 0 | 82.0 / 0 | 82.0 / 0 | 82.0 / 0 |
| `same_as` | 12.0 / 0 | 12.0 / 0 | 12.0 / 0 | 12.0 / 0 |
| record offset | – / 4.0 | – / 4.0 | – / 4.0 | – / 4.0 |
| **record** | **566.1 JSON / 69.2 stored** | **581.6 / 75.7** | **585.9 / 67.4** | **880.1 / 124.5** |

The stored section's share of the index (the index is the sum of every file of the one generation):

| Folder | Files | Index bytes | Stored section | Share | Share without headings |
| --- | ---: | ---: | ---: | ---: | ---: |
| judged | 270 | 303,059 | 18,674 | 6.16 % | 4.49 % |
| timing-10k | 10,000 | 13,713,057 | 757,309 | 5.52 % | 2.91 % |
| prose-10k | 10,000 | 30,816,070 | 673,799 | 2.19 % | 1.28 % |
| tamil-10k | 10,000 | 34,633,445 | 1,245,486 | 3.60 % | 1.62 % |

**Cross-check.** The Zig prototype's own encoder gave 717,277 + 40,000 bytes of offsets for timing-10k:
757,277 bytes, 32 bytes under the Python count, the header (*shown*, `bench-profile.txt`).

**`headings` is the largest stored field, about half the section.** A ruling that drops it to a count (H4-Q1)
takes every 10k corpus under 3 %.

**The 10k corpora give Markdown headings only.** A folder of tables or JSON files has shorter headings (column
names, keys).

### 5.3 Time

All times in milliseconds: the least of 7, with the spread (*measured*, `bench-profile.txt`).

| Measure | judged | timing-10k | prose-10k | tamil-10k |
| --- | ---: | ---: | ---: | ---: |
| (a) **folder summary computed on request**: `fileBytes` + fields per file, counts, `same_as`, folder terms | 1.648 (7.6 %) | **66.703** (0.7 %) | **163.130** (2.7 %) | **394.656** (3.8 %) |
| (b) **folder summary from the stored section**: decode, counts, `same_as`, folder terms | 0.019 (33 %) | 0.836 (2.8 %) | 1.014 (11 %) | 0.835 (5.9 %) |
| of which: folder terms (one pass over the postings) | 0.008 | 0.391 | 0.538 | 0.375 |
| of which: `same_as` (SHA-256 counts from the source section) | 0.009 | 0.336 | 0.378 | 0.348 |
| `fileBytes` alone, every file (the floor of (a)) | 0.168 | 6.628 | 10.134 | 13.521 |
| **one record on request**, the median-size file | 0.011 | 0.050 | 0.075 | 0.219 |
| one record on request, the largest file | 0.980 (28,338 B) | 0.097 (1,655 B) | 1.822 (46,812 B) | 0.371 (6,010 B) |
| **added to a build**: fields + encode, every file, bytes in memory | 1.477 | 60.225 | 152.731 | 381.727 |
| added to an update: carry the stored section (copy) | 0.000 | 0.010 | 0.010 | 0.017 |

`main`'s own times, for scale (*measured*, `build-times.txt`; least of 5, spread):

| | judged | timing-10k | prose-10k | tamil-10k |
| --- | ---: | ---: | ---: | ---: |
| `searchd index` (a full build) | 17.1 (115 %) | 614.3 (63 %) | 1,296.1 (77 %) | 1,498.2 (47 %) |
| `searchd index --update`, one file touched | 8.4 (11 %) | 169.2 (4.2 %) | 211.9 (4.6 %) | 209.6 (3.4 %) |
| storing adds to a build | +8.6 % | +9.8 % | +11.8 % | +25.5 % |

The large build spreads come from one slow run per folder; each median is within 4 % of the least.

**Added to an update** (argued from the measures): storing adds, to one touched file, one record (at most 0.4 ms)
and the carry of the section (0.02 ms), plus writing a 0.7 to 1.2 MB section. That is under 0.2 % of the
170–212 ms update. The update already writes the whole generation.

### 5.4 The threshold

(Ruling 2, H4-Q5.) Store if (i) the computed summary takes more than 250 ms, or (ii) the share is under 3 %:

| Corpus | (i) computed summary | (ii) share | Rule |
| --- | --- | --- | --- |
| timing-10k | 66.7 ms: no (73 % under) | 5.52 %: no | computed |
| prose-10k | 163.1 ms: no (35 % under) | 2.19 %: **yes** | **stored** |
| tamil-10k | 394.7 ms: **yes** (58 % over) | 3.60 %: no (20 % over) | **stored** |

**No timing that decides is within 20 % of 250 ms**, so none is marked "to be retaken". The shares are counts,
not timings, but two are close to their line:

- tamil-10k's 3.60 % is exactly 20 % over 3 %;
- timing-10k's 2.91 % without headings is 3 % under.

A ruling on the section's layout moves them.

**What (a)'s numbers depend on** (argued):

- (a) is the prototype's field pass, a first implementation in `ReleaseSmall`, as the engine ships
  (`zig/build.zig` 289–301).
- On Tamil text it spends about 14 ns per byte, mostly in three binary searches per code point (letter, mark,
  digit tables) and one in the block table.
- A faster pass could bring tamil-10k under 250 ms. Rule (ii) for prose-10k does not depend on it.

### 5.5 The recommendation, argued

**(b), an optional stored section holding the fields that depend on the file alone.** That is `kind`, `scripts`,
`title`, `headings`, `dates`, `numbers`, `table` and `modified_ms`. `terms` and `same_as` are computed on request
in every case (section 7). The reasons:

1. **The rule says stored on two of the three 10k corpora**, each by a different test.
2. **A summary from the section is 80 to 470 times faster** than computing it: under 1.1 ms against 67–395 ms.
   A host calls `folder_profile` to see what a folder holds, likely before every model turn that needs it.
3. **Only (b) profiles a file of a non-retained root** (section 1). A host's `local` root is not retained by
   default.
4. **It gives `modified_ms` a place a reader opens.** Without (b), `list_files --with-profile` and the `file`
   object would have to read the state section, which no reader opens today (section 8).

**Against (b):**

- the index grows by 2.2–6.2 %;
- a build is 9.8–25.5 % slower with this prototype's pass;
- the format gains a section.

If the orchestrator rules (a), the operations are the same and `modified_ms` needs the state section read on
request (section 8).

## 6. The stored section, if (b)

**A new optional section `profile-N.hybprf`, magic `HYBPRF01`.** It is written and checksummed with XXH3-64 like
the state section. The manifest binds it by length and checksum under a new **optional** flag bit, which an older
reader ignores (ruling 6). Layout (little-endian):

- **Header, 32 bytes:**
  - magic;
  - version 1;
  - record count;
  - flags;
  - the offset of the offsets table.
- **One record per file of the source section**, in the source section's order (which carries `root_id` and the
  path, so the section repeats neither):
  - `kind` (u8);
  - `scripts`: a count, then (script id u8, percent u8) pairs; the script ids are the fixed table of section 4;
  - `title`: varint length + UTF-8, or the length 0 with flag bit 0 for `null`;
  - `headings`: a count u8, then (varint length + UTF-8) each;
  - `dates`: varint count, then `earliest` and `latest` as u32 `YYYYMMDD` when the count is not 0, then varint
    `ambiguous`;
  - `numbers`: varint `plain`, varint `amounts`;
  - `table`: a delimiter u8 (0 for none), then varint columns and varint rows, the header as bit 7 of the
    delimiter;
  - `modified_ms`: i64, `i64.min` for `null`.
- **Then one u32 offset per record.**

*As built* (S6-T28 Part 2 and rework 2): each record carries its path (front-coded) and the records are in path
order; `modified_ms` is a presence flag byte followed, when 1, by the zigzag varint of the time, so every 64-bit
time can be stored and none stands for `null` (ruling T5). The layout is in `zig/src/core/profile_section.zig`
and [profile](../profile.md).

**A file without a source record** (a non-retained root) needs its own record path. That is (root index u16, path)
in a second table: argued, to be laid out in Part 2.

**Kept unchanged for a carried file:** its bytes are copied from the previous generation's section, as the state
section's carried entries are. A changed file's record is made from the bytes apply has already read
(`apply.zig` 1107).

**An index built before the change has no profile section.** `profile` and `folder_profile` then compute on
request from the source section. A file without a source record is then given as not profiled, with a warning, not
as an error. A one-time cost, not a one-way step: no older reader is refused (ruling 6).

## 7. Ruling 3: nothing a caller may not see

**What search does today** (*read*):

- BM25's chunk count, average length and document frequencies are the **visible scope's**: the roots named,
  intersected with the principal's labels (`zig/src/core/engine.zig` 278–295; `scope.visibleCollection` and
  `scope.documentFrequency`, `zig/src/core/scope.zig` 259–365).
- "A path prefix narrows the candidates but not the statistics: it is a search constraint, not authorization"
  (`engine.zig` 280–282; [authorization](../authorization.md) line 102).
- The Python reference does the same (`src/search_platform/core.py` 1098–1112).
- What is known to leak is **timing**, measured and disclosed (authorization.md 105). The payloads of hidden and
  absent documents are identical.

**What `terms` scored "against the index's own counts" would tell** (*shown*, `terms-scope-*.txt`):

- In the judged folder, treat `paati/` as hidden (7 files, 10 of 454 chunks). The 12 terms of **13 of the 263
  visible files** change between the index-wide statistics and the visible scope's.
- Hide `toolshare/` (53 files, 129 chunks) and **152 of 217** change.
- So whole-index counts put hidden files' words into a visible file's payload, through their document
  frequencies. That is a payload channel, stronger than the timing channel search has. It is not acceptable under
  ruling 3.

**The proposed rule:**

- **One record's `terms`:** tf from the file; N and df from the chunks visible to the request (roots ∩ labels),
  as search.
- **`folder_profile`'s 20 terms:** tf summed over the files in scope (roots ∩ labels ∩ `path_prefix`); N and df
  as search.
- **Every count, the date range, the kinds, the scripts and `same_as`:** only files in roots ∩ labels ∩
  `path_prefix`. A file outside is neither counted nor reflected.
- **A record is given only for a file the caller may read:** a file outside the scope is "not found", as
  `read_span` answers it.

With this rule, the visible files' `terms` are the same whether a hidden file exists or not. This is the argued
consequence of using `scope.documentFrequency`. It is the property `zig/src/tests/apply_test.zig` shows for
search ("a hidden label domain inside one root is indistinguishable from absent in every payload"). Part 2's test
is that one, on `profile` and `folder_profile`.

**Can `terms` or any count reflect files outside the scope?**

- **Outside roots ∩ labels:** no.
- **Files outside `path_prefix` but inside roots ∩ labels:** yes, they enter the idf, exactly as they do in
  search. The caller may read those files. The alternative is idf over the prefix too; it would make a profile
  disagree with search's own scores for the same words.
- So the two can be kept the same. No stop.

**Consequence:** `terms` and `same_as` depend on the request's scope, so they are computed on request (section 5).
The cost is measured: 0.4–0.5 ms for the folder terms, 0.34–0.38 ms for `same_as` per 10k, and the analysis of
one file for its terms.

**H4-Q4:** `terms` makes a readable file's words cheap to list. It lists nothing the caller could not read with
`read_span`.

**Timing:** a `folder_profile` computed on request takes a time that grows with the files in scope. Its terms pass
over the whole dictionary takes a time that grows with the index. This is the same disclosed channel as search's.
The capability record says so.

## 8. Ruling 4: the modification time

**How the walk records it** (argued from *read*):

- Apply already states every walked file, for its size (`apply.zig` 1086: `w.dir.statFile`). The same `Stat` has
  the modification time.
- So `mtime_ms = @divFloor(stat.mtime.nanoseconds, 1_000_000)` costs no new system call.
- `walkBatch` (`indexer.zig` 413–422) needs no change; the walk branch of apply fills `File.mtime_ms` (1162).
- It goes into the state section (`incremental_state.zig` 471–474 for a referenced record, 497–500 for a full one).
  Its records already have the slot and the flag `file_has_mtime`.

**Every output a caller gets that changes:**

- **`list_files`' `mtime_ms`:** from `null` to a number, when the reader can get it (section 5.5). On every
  interface:
  - CLI `list-files --json`;
  - RPC and MCP `list_files`;
  - ABI `ss_list_files`;
  - Dart `FileEntry.mtimeMs`, already `int?` (`bindings/dart/search_simpli/lib/src/folder_contracts.dart`
    265–284).
- **The schema** `list_files.result.schema.json` 109–111 widens from `{"type": "null"}` to integer-or-null: a
  contract minor step.
- **The Python reference** test that asserts `None` (`tests/test_folder_surfaces.py` 247) changes with it.

Nothing else changes (*shown*, `mtime-*.txt`):

- **Search, evidence, `read_span`, `outline`, `find`, `scan`** read the documents, lexical and source sections.
  Those are byte for byte the same with and without a recorded time (step 3, all four folders).
- **The `apply` report** is the same apart from its own `ms` (step 3).
- **The `index --update` report** is the same (step 2).

No answer changes beyond a `null` becoming a number. No stop.

**A file touched without a change of bytes, on the incremental path** (*shown*, step 2; *read*):

- It is read again and hashed, as every walked file is today (`apply.zig` 1107). The touch does not make it be
  read, nor does it skip the read.
- Same hash, same chunker: it is **carried** (1168–1181) and counted `unchanged` (the report says
  `"unchanged": 270`).
- Its state entry takes the new time. Its profile record, if stored, is carried; only `modified_ms` is rewritten.
- The documents, lexical, source, filenames and filename-lexical sections are byte for byte generation 1's.
- The state section and the `MANIFEST` change. They change today as well, on any update (step 2: the state of
  generation 2 differs from generation 1's, with no time recorded).
- **The proposal does not make the time a change detector.** With coarse times a write within one tick would be
  missed. The read stays.

**Two builds of one folder at different times** (*shown*, step 1; *read*):

- Today the walk records no time. Two builds with every file's time moved one day between them are byte for byte
  the same, all 8 files.
- With the time recorded, the same two builds would differ in the state section and the `MANIFEST` only. Step 3
  shows exactly that difference, made through `apply`'s `mtime_ms`, on all four folders:
  - the state section has the same length and different bytes;
  - the `MANIFEST` binds the state by checksum;
  - the other six files are the same.
- Two builds of one *untouched* folder still give identical bytes: the times are the files', not the clock's
  (ruling 7).
- **The determinism tests** (*read*):
  - the S4-T11 random-merge test compares the documents, lexical and source sections only
    (`zig/src/core/incremental_indexing_test.zig` 829–917);
  - `compat_s6t9_test.zig` 237 compares state files, but both sides are built from one folder at one time, so
    they have the same times.
  - Neither breaks. A test that builds a folder, touches it and rebuilds must compare everything but the state
    section and `MANIFEST`, or set the times.

**The three 10k corpora's index digests** (*shown*, `mtime-*-10k.txt` step 3):

- 2 of the 8 files change: `state-N.hybstate` (360,159 bytes either way) and `MANIFEST` (same length).
- `documents`, `lexical`, `source`, `filenames`, `filename-lexical` and `INDEX-STATE.json` keep their digests.
- Any recorded index digest of a state file or a manifest changes once.

**Coarse or absent times** (argued):

- **Resolution:** APFS keeps nanoseconds; HFS+ keeps 1 s; FAT keeps 2 s; exFAT keeps 10 ms; network file systems
  keep what the server keeps. `modified_ms` carries the file system's resolution as it is: it is never rounded
  further, and nothing in this task compares two times.
- **A time before 1970** is negative; `@divFloor` and Python's `//` agree on it.
- **No time:** a `stat` that fails leaves `null`. The file is then also unreadable to apply, which already reports
  it.
- **A host's `apply` without `mtime_ms`** gives `null`, as today.
- H5's "which copy is newer" must treat equal times as a tie. That is H5's, not this task's (ruling 13).

## 9. The second question set (ruling 9)

*Shown*, `which-files-proposed.json` (a draft) and `which-files-baseline.txt`. There are 19 "which files" questions
on the judged folder, answered without the profile rules (the rules for the answers are in `which_files.py`'s
docstring):

| Type | Questions |
| --- | --- |
| kind | 8: tables, logs, program source, structured data, lists, plain sentences; tables under `home/money/`, logs under `toolshare/` |
| script | 3: has Tamil letters, mostly Tamil, has Tamil letters under `home/` (no answer: a no-answer question) |
| date | 4: mentions a date in March 2026, July 2026, December 2025; March 2026 under `toolshare/` |
| column | 4: a column named `date`, `amount`, `phone`, `status` |

**Today's baseline:**

- **No operation answers these: 0 of 19.**
- A caller with `list_files` and the file names alone gets 3 of 19 exactly. Kind is guessed from the extension;
  the script, date and column questions cannot be asked. Recall is 48 of 183 answer files, precision 48 of 48.

**For scale** (not an acceptance number): the prototype's records answer 15 of 19 exactly, with recall 183 of 183
and precision 183 of 191. The 4 misses are all the date questions:

- `dates` keeps only `earliest` and `latest`;
- so a file whose range spans March is returned though it names no March date (section 13, item 6).

**Part 2 makes the set with the existing generator** (invented names), freezes it with digests beside the 181, and
scores it by a `folder_profile` or `list_files --with-profile` filter. The orchestrator states the acceptance
number.

**The 181 questions do not change:**

- `fixtures/text-search/judgments.json` sha256 `e8f40772…`;
- `question-digests.json` sha256 `21be6867…`.

`main`'s totals (`score-181-before.md`, `--search-field both`, direct = index), typed / query:

| Measure | typed | query |
| --- | ---: | ---: |
| file@10 | 138/169 | 155/169 |
| passage@10 | 129/169 | 144/169 |
| complete | 109/169 | 127/169 |
| within 4,096 bytes | 10/169 | 36/169 |

The task's Report gives the same totals after this note's commits.

## 10. The prototypes: what they do and what they cannot show

**`profile_v1.py`:**

- It is the rules of sections 3 and 4 as code (standard library, plus the reference's line numbering, outline,
  analyser and chunker).
- Its outputs are the evidence: the kind run, the fixtures, the sizes, the scope test.
- It is not the Python reference: Part 2 writes that in `src/search_platform/`.

**`profile_bench.zig`:**

- It does the same work per file as the rules, at engine speed, through the core module:
  - every byte decoded;
  - every non-ASCII code point classified (the analyser's tables, then the block table);
  - every head line tested for the kind rules (four field-count histograms, log stamp, heading or fence, bullet,
    key-value, code line, its length in code points);
  - the date and number scan;
  - the headings kept;
  - the kind decided in the list's order.
- It reads bytes through `Section.fileBytes`, terms through `postings.lookupExact`, the folder terms through the
  postings, and `same_as` through the source section's SHA-256s.
- **It does not implement every rule.** CSV quotes are not parsed, and JSON or XML is recognised by its first
  character. So its kinds differ from the Python ones on the judged folder (prose 28 / list 43 against 26 / 41).
  Its time is a cost estimate of that work, not of a finished implementation. The 10k corpora, being all
  Markdown, are not affected by the omissions.

**`mtime_demo.py` and `build_times.py`:** `main`'s `searchd` (ReleaseSmall, built from `1046936`), unchanged.

**`which_files.py`:** the question draft and its baselines.

**What none of them can show:**

- the cost of writing and checksumming a real section;
- the open-time cost of binding it;
- a file system with coarse times. All runs were on APFS.

## 11. The capability record (draft, CAP-27)

The numbers are the next free ones:

| Register | `main` has | `task/S6-T27` has | Next free |
| --- | --- | --- | --- |
| capability | cap-25 | cap-26 | **CAP-27** |
| functional requirement | FR-42 | FR-45 | **FR-46** |
| non-functional | NFR-20 | NFR-21 | **NFR-22** |
| conflict | CFT-37 | – | **CFT-38** |

`task/S6-T27`'s numbers are taken although it is not merged. Part 2 rechecks `main` when it starts.

**CAP-27: a profile per file.** Status: Proposed.

1. **Proposal.** For any file the engine has read, a short record of what it holds, and a summary of a folder from
   those records.
   - Serves the human user (what is in this folder) and the agent user (which files are tables; a one-line
     description beside the evidence).
   - HIO tie: the seam between the folder and the model.
   - Success: "which files" questions answered from profiles alone (section 9).
2. **Use cases.**
   - [`UC-001`](../use-cases/uc-001-personal-files.md), personal files;
   - [`UC-004`](../use-cases/uc-004-mcp-external-agent.md), the MCP tools;
   - [`UC-007`](../use-cases/uc-007-family-folders-on-a-phone.md), on a phone through Dart.
3. **Functional requirements.**
   - **FR-46:** a read-only operation `profile` (one file by `root_id`, `path`) on every interface. It gives
     `profile-v1` (sections 2 and 4) for a file the caller may read, and "not found" otherwise.
   - **FR-47:** a read-only operation `folder_profile`, scoped by roots and `path_prefix`, giving:
     - counts by kind, by first script, and by (root, first path component);
     - the date range;
     - the 20 most distinctive terms of the scope;
     - the count of files with an exact copy in scope.
   - **FR-48:** `list_files` gains the optional request flag `with_profile`. Each entry then carries `kind`,
     `lines`, `scripts`, `title`, `modified_ms` and `same_as`.
   - **FR-49:** `evidence` and `search_knowledge` results gain an optional `file` object (`kind`, `title`,
     `modified_ms`, `same_as`), only when asked for.
   - **FR-50:** the walk records `mtime_ms`; `list_files` gives it.
4. **Non-functional requirements.**
   - **NFR-22:**
     - determinism: two builds of one untouched folder give byte-identical profiles; ties as stated; no clock,
       locale or seed apart from `modified_ms`;
     - the Python reference gives the same JSON, byte for byte, except where `terms` meets an f64 tie (named);
     - the stored section's share and the build's added time are reported against `main`.
5. **Contracts.**
   - New: `contracts/tools/profile.{request,result}.schema.json` and `folder_profile.{request,result}`.
   - Changed:
     - `list_files.request` (`with_profile`);
     - `list_files.result` (`mtime_ms` becomes integer-or-null; optional profile fields);
     - `search_knowledge.result` (optional `file`).
   - A minor step of `CONTRACTS_VERSION`, from `main` when Part 2 starts. On `main` that is 2.10.0 to 2.11.0, or
     2.12.0 if S6-T27's 2.11.0 is merged first.
   - The Dart binding steps a minor version with it (0.12.0 to 0.13.0, or after S6-T27's).
6. **Invariants.**
   - **INV-01:** no generation; the profile is derived, not written by a model.
   - **INV-03:** scope and principal before any count (section 7).
   - **INV-06:** standard library only.
   - **INV-07:** the new section is versioned and checksummed (section 6).
   - **INV-08:** every list has a stated order.
   - **INV-09:** stored or computed decided by measurement (section 5).
7. **Register.** The catalog row CAP-27; FR-46–50; NFR-22; the contracts rows above.
8. **Conflicts** (both proposed for the orchestrator):
   - **CFT-38:** `terms` against [authorization](../authorization.md)'s "retrieval scope is not authorization". It
     is resolved by visible-scope statistics; `path_prefix` enters tf, not idf, as search does.
   - **CFT-39:** `list_files`' `mtime_ms` changes from always-null. It is resolved as ruling 4's listed change,
     with the schema widened in the minor step.
9. **Acceptance.**
   - Kind at least 95 % on the judged folder (270/270 now).
   - The fixture records field by field.
   - The second question set's number, set by the orchestrator after this note.
   - Every default output byte for byte `main`'s, on the 10k corpora, the judged set, the usage scenarios and the
     reference comparison, except `mtime_ms`.
   - The scope test of section 7 on every interface that has a scope.
   - Size and time against `main`, under ruling 12.
10. **Evidence plan.** The tests of section 12; an `EXPERIMENTS.md` entry with section 5's numbers.
11. **Open decisions.** Section 14.
12. **Approval.** Pending: the maintainer, not the author.

## 12. Part 2: what would change, and the split

**Two tasks:**

**Part 2a: the record and the two new operations.**

- `zig/src/core/profile.zig` (new), with the rules of sections 3 and 4.
- The walk's `mtime_ms`: the walk branch of `apply.zig`, near 1086 and 1162.
- If (b): `profile_section.zig` (new), written in apply's publish (near 2835–2960) and bound in the manifest
  (an optional flag).
- `zig/src/ops/`: `profile` and `folder_profile`, with scope as `list_files` and `find` take it
  (`service.zig`, `ops.zig`).
- The interfaces adapt:
  - CLI `searchd profile` and `searchd folder-profile`;
  - RPC methods;
  - MCP tools `profile` and `folder_profile`, read-only;
  - ABI `ss_profile` and `ss_folder_profile` in `zig/include/search_simpli.h`;
  - Dart `SearchSimpli.profile` and `folderProfile`.
- The Python reference `profile` and `folder_profile` in `src/search_platform/`.
- The schemas, the contract step and CAP-27.
- The fixtures of section 4.1 and the second question set frozen.
- Tests: kind agreement; fixture records; byte-identical reference JSON; two builds identical; carried, recomputed
  and removed through `apply`; the scope test; an old index without the section (section 6).

**Part 2b: profiles on the existing surfaces.**

- `list_files` `with_profile`, and `mtime_ms` as a number.
- The `file` object on `evidence` and `search_knowledge`.
- Their schema changes, and the proof that every default answer is byte for byte `main`'s:
  - the usage scenarios;
  - the reference comparison;
  - the J2 and judged runs.

**Why two** (argued):

- 2a adds only new operations and an optional section. Its default-unchanged proof is short: no existing output
  can change.
- 2b changes the two most used outputs (the evidence envelope and the listing). It carries ruling 5's whole proof
  and ruling 4's one listed change.
- 2b's `file` object depends on 2a's record being settled, and the first is reviewed better without the second's
  diff.
- One task would be the size of S6-T24's two parts together.

**The core API's new names** (the process of [`docs/core-api.md`](../core-api.md) 210–225), under one new
namespace `api.profile`:

| Name | What it is |
| --- | --- |
| `Kind` | the kind enum |
| `Record` | one file's record |
| `Request` | the `profile` request |
| `Outcome` | its outcome |
| `profile` | one file |
| `FolderRequest` | the `folder_profile` request |
| `FolderOutcome` | its outcome |
| `folder` | the summary |
| `writeRecord` | a record as JSON |
| `writeFolder` | a summary as JSON |

That is 10 names in 1 namespace. If (b), the section's reader and writer stay internal (the state section's are).

## 13. Where the rulings and the specification do not fit the code

1. **Stale line numbers.** The specification cites:

   | It cites | `main` at `1046936` has |
   | --- | --- |
   | `indexer.zig:216` (`walkBatch`) | 413–422 |
   | `ops.zig:503` (`list_files`' `null`) | 604–607 |
   | `source.zig:1289` (`outline`) | 1299 |
   | `incremental_state.zig:67` (the hash) | the `Entry` at 67, the hash at 72–73 |

2. **"No modification time for a `searchd`-built index" understates it.** No index gives a reader a time:
   - a host's `apply` may send `mtime_ms`;
   - it is kept in the state section, which no reader opens (`state_section.zig` 1–10);
   - `list_files` writes `null` regardless (`ops.zig` 606).

   So a reader cannot use "the state section already has the field" without either opening the state section on
   request or keeping the time in the profile section (section 5.5).
3. **`content_hash` "the state section already keeps":** a reader has it from the **source** section
   (`source.zig` 159). A file of a non-retained root has neither, from a reader's view (section 1).
4. **`terms` "against the index's own counts" leaks** (section 7, shown). It must use the visible scope's
   statistics.

   Also, the index's "documents" are **chunks** (454 for 270 judged files; 18,766–19,959 for 10,000 files), so df
   is a chunk count, as search's.
5. **`terms` and `same_as` cannot be stored per file:** they depend on the request's scope. The specification's
   option (b) stores "one record per file"; it can store only the file-only fields.
6. **`dates` as `{count, earliest, latest}` cannot answer "which files mention dates in March"** (the
   specification's own example, line 269) exactly. Measured on section 9's date questions, it returns 8 files too
   many in 4 questions.

   A small optional field would answer it, but it is not in `profile-v1` (ruling 1). For example `months`: the
   distinct `YYYY-MM` values, capped at 24, at about 1 byte each in the stored form. Left to the orchestrator.
7. **`kind`'s list has no place named for a web page.** HTML is `source` by rule K4, before XML's `structured`
   (K5). The specification lists HTML nowhere.
8. **`title`, "first non-empty line", is `{` for a JSON file** and the header row for a CSV (fixtures). It is kept
   as written (ruling 1). A ruling could make it `null` for `structured` and `table`.
9. **`scripts` "by Unicode script block":** the engine has no Script property table. A block table of 69 ranges is
   used. It places a few code points no script would (for example the Latin-1 block's letters are Latin; its
   symbols are not letters and do not count).
10. **`folder_profile` "by top-level folder"** is ambiguous with several roots. It is read as (`root_id`, the
    path's first component).
11. **"Python reference agrees byte for byte on the JSON"** holds for every field but `terms`, where f64 `ln`
    ties are possible (section 4). That is the same footing as BM25 today.

## 14. Open questions for the orchestrator

- **O-1.** Stored (b) or computed (a). The threshold splits (section 5.4). The note recommends (b) for the
  file-only fields, with `terms` and `same_as` computed in either case.
- **O-2.** `path_prefix` in `terms`' idf: as search (the proposal), or narrowed to the prefix.
- **O-3.** `headings` stored in full, or as a count (H4-Q1: half the stored bytes; under 3 % on every 10k corpus
  without it).
- **O-4.** The `months` field of section 13, item 6, outside `profile-v1`, or the date questions scored by range
  overlap.
- **O-5.** `title` for `structured` and `table` kinds: the first line (as written), or `null`.
- **O-6.** The expected kinds of the two fixtures that are judgement calls (section 4.1).
- **O-7.** The second question set's acceptance number (section 9: 0 of 19 today; the prototype answers 15).
- **O-8.** The split of Part 2 into 2a and 2b (section 12).
