# A profile per file (`profile`, `folder_profile`)

Status: merged on 3 Dec 2026 as `9f3bb63c` (S6-T28; contract 2.11.0, Dart package 0.13.0). The text below was written before the merge; the code and `contracts/tools/profile.*.schema.json` decide where they differ.
Requirement: [CAP-27](requirements/cap-27-a-profile-per-file.md) (FR-46 to FR-50, NFR-22 to NFR-24).
Design and measurements: [ADR 0007](decisions/0007-a-profile-per-file.md).

`profile` says what one file holds without reading it. `folder_profile` counts the
same things over the files in scope. Both are read-only and answer over the caller's
visible scope (roots and labels), as every other read does. A profile is a
description, not evidence: read the passage (`read_span`, `find`, `outline`)
before you quote anything.

## Asking

| Interface | `profile` | `folder_profile` |
| --- | --- | --- |
| CLI | `searchd profile <dir> <root_id> <path> [--json]` | `searchd folder-profile <dir> [--roots a,b] [--prefix P] [--json]` |
| RPC (`searchd serve`) and MCP (`searchd mcp`) | method or tool `profile`, `{root_id, path, roots?}` | method or tool `folder_profile`, `{roots?, path_prefix?}` |
| C ABI | `ss_profile(handle, request_json)` | `ss_folder_profile(handle, request_json)` |
| Dart | `SearchSimpli.profile(rootId, path, {roots, principalLabels})` | `SearchSimpli.folderProfile({roots, pathPrefix, principalLabels})` |
| Python reference | `FolderIndex.profile(root_id, path, *, roots, principal_labels)` | `FolderIndex.folder_profile(*, roots, path_prefix, principal_labels)` |

`principal_labels` comes from a trusted caller only (the C ABI, Dart, the Python
reference); the RPC and MCP servers take the scope from their command line, as for
every other tool. Unknown fields are refused. Schemas:
`contracts/tools/profile.{request,result}.schema.json` and
`contracts/tools/folder_profile.{request,result}.schema.json`.

A file the caller may not see, or that is not indexed, is refused with the code and
message `read_span` gives: `not indexed or not retained: <root_id>/<path>`. A hidden
file and an absent one give the same bytes (ruling P4). An indexed file that has no
record gives `profile: null` and the warning `not_profiled`: a pending file, or, in an
index without the profile section, a file without a source record.

```
$ searchd profile ./index r-legacy data/costs.csv
r-legacy/data/costs.csv: table, 155 bytes, 4 lines
headings: date; who; what; amount
scripts: Latin 100%
terms: amount, back, cleaner, draught, front, gbp, hardware, plumber, shop, strip, tap, washer
dates: 3, 2026-01-15 to 2026-04-02
months: 2026-01, 2026-02, 2026-04
numbers: 1 plain, 2 amounts
table: comma, 4 columns, 3 rows, header
content: 61fb7eb5…8035e8, 0 copies in scope
```

## The record, `profile-v1`

Keys in this order (the schema fixes it):

| Key | What it holds |
| --- | --- |
| `root_id`, `path` | The file. |
| `kind` | One of `prose`, `markdown`, `table`, `structured`, `log`, `source`, `list`, `other-text`, by the decision list K1–K15 of [ADR 0007 §3](decisions/0007-a-profile-per-file.md#3-kind-the-decision-list), over the file's first 65,536 bytes. The first rule that holds decides. A file of mixed lines (for example a shopping list with a few sentences) is `list` when its lines are mostly items. |
| `bytes`, `lines` | The file's size (a byte-order mark included) and its line count (CRLF is one line end; a last line without one counts). |
| `scripts` | The top three scripts of its letters and marks, `{script, percent}`, most first, ties by name; placed by a table of 69 Unicode block ranges into 33 scripts (anything else is `Other`), not the Script property. Digits and punctuation do not count. Each percent is rounded half up; the listed ones never sum above 100: when they would sum to 101, the last listed share that was rounded up is one lower. |
| `title` | The first heading; else, for `prose`, `markdown`, `list` and `other-text`, the first non-empty line (after front matter for a file the Markdown chunker reads); else `null`. At most 120 code points, cut so that a letter never loses the marks after it: when a mark would be the first code point cut off, the cut moves back past it and its letter. So a line that is one letter followed by 120 or more marks, or only marks, is cut to the empty string `""` (neither the line nor `null`); the reference gives the same. |
| `headings` | A Markdown file's headings; a table's header fields; a structured file's top-level keys (JSON: the root object's keys; JSON lines: the first object's; XML: the root's child elements; YAML, TOML, INI: the unindented keys and section names); else empty. A Markdown file's headings and a table's header fields are kept as the file has them, repeats too; a structured file's keys are listed once each, in order of first appearance. At most 12, each at most 120 code points (cut as `title` is). |
| `terms` | The 12 analysed terms of highest tf × idf. tf is the term's count over the file's chunks, as the lexical section counts it; N and df are the chunks the request can see (roots ∩ labels), so a hidden file's words never move another file's terms. |
| `dates` | `{count, earliest, latest, ambiguous_dates, months, months_more}`. Valid unambiguous dates only (`2026-03-14`, `2026/03/14`, `14th March 2026`, `March 14, 2026`, English month names); `03/04/2026` is counted in `ambiguous_dates` and never read. `months` is the distinct `YYYY-MM`, ascending, at most the latest 24; `months_more` is how many earlier months were left out. |
| `numbers` | `{plain, amounts}`, after dates and times are masked: `1,234.50` is one number; an amount has a currency sign (`£ $ € ¥ ₹ …`) or one of 20 currency codes (`GBP`, `USD`, …) beside it. |
| `table` | For `kind: table`: `{delimiter, columns, rows, header}` (`delimiter` is `tab`, `comma`, `semicolon` or `pipe`); else `null`. `delimiter`, `columns` (the commonest field count) and `header` come from the first 65,536 bytes; `rows` counts the whole file: its records with `columns` fields (a quoted line end stays inside its field), less the header row and, for `pipe`, the separator rows (`\|---\|:--:\|`). A pipe table's header is its first row of `columns` fields when that row is not itself a separator row and a separator row follows it, so a table of separator rows only has no header and 0 rows. |
| `modified_ms` | The file's modification time as the walk saw it (`searchd index`, `--update`, `ss_index_folder`), or as the host sent it in `apply`'s `mtime_ms`; `null` when neither recorded one. It is never used to decide whether a file changed: every walked file is still read and hashed. `list_files` still writes `mtime_ms: null`. |
| `content_hash` | The SHA-256 of the bytes the index keeps, in hex; `null` for a file without a source record (a root whose bytes are not kept). |
| `same_as` | How many other files in the request's scope have the same `content_hash`. |

## `folder_profile`

Over the files `list_files` gives for the same scope (roots ∩ labels ∩ `path_prefix`):

- `files`: the files with a record; `not_profiled`: the others (with the warning
  `not_profiled` when it is not 0).
- `kinds`: a count for each of the eight kinds, in the record's order.
- `scripts`: the files by their first script, most files first, ties by name.
- `folders`: the files by (`root_id`, first path component; `""` for a file at a
  root's top), in that byte order.
- `dates`: `{files, earliest, latest}` over the files holding an unambiguous date.
- `terms`: the 20 terms of highest summed tf × idf. A `path_prefix` narrows the files
  summed, never N and df.
- `copies`: `{files, groups}`: the files with an exact copy in scope, and how many
  distinct contents they share.

These are counts, not a listing: use `list_files` for the names.

**Time.** N and df are the dictionary's own counts for a request that may see
every document (since 0.14.7); otherwise the handle's statistics table is built
at the first call that needs it. Since 0.14.8 a question or a `find` builds that
table's groups only and counts each term as it is first asked; the first
`profile` or `folder_profile` after it counts the rest. On a Mac (`ReleaseFast`, invented files, medians,
27 Dec 2026), the first `folder_profile` of a freshly opened handle takes about
32 ms at 15,000 files and 210 ms at 100,000 for one who sees everything (25 and
150 ms a second time), and 54 ms and 340 ms for one who sees nine files in ten;
the first `profile` of a file takes about 25 ms and 180 ms, and 45 ms and 310 ms.

## Where a record comes from

Every build and update through `apply` (`searchd index`, `--update`, `searchd apply`,
`ss_index_folder`, `ss_apply_changes`) writes a profile section, `profile-N.hybprf`
(`HYBPRF01`, XXH3-64 checksummed), with no flag. It holds the fields of the file alone
(`kind` to `headings`, `dates`, `numbers`, `table`, `modified_ms`); `terms`, `same_as`
and `content_hash` are worked out per request, because they depend on the scope.
An unchanged file's record is carried to the next generation; a changed file's is
made again from the bytes the writer read; a removed file's is dropped. The
`MANIFEST` binds the section by name, length and checksum in a `profile` key of its
meta, which older readers ignore, so `main`'s `searchd` opens, searches and updates
an index that has it. The format is in [manifest format v2](manifest-format-v2.md).

An index without the section (built before contract 2.11.0, or by `import-json`), or
whose section is missing or damaged, still answers: each record is made on request
from the source section's bytes, with `modified_ms` `null`. That costs a read of
every file in scope for `folder_profile`; the next update writes the section.

A section's bytes are never trusted. The reader refuses a section shorter than its
header, one whose length or checksum differs from the manifest's binding or its own
header, one whose header sets a flag bit it does not know (only bit 0, XXH3-64, is
known), and one with any record out of range (a kind, a script id, percents summing
above 100, a title or heading that is not UTF-8 or is longer than 120 code points, a
date that is not a calendar date, months out of order, a table on a record that is not
`table`, a count larger than the file's bytes, a record path empty or longer than the
engine writes anywhere, 4,161 bytes, or more records than the section's length can
hold). It also refuses a section that lacks a record for an indexed file whose bytes
the source section holds: the writer makes one for each. (A file of a root that keeps
no bytes may lack one: a file carried from a generation without the section has
none.) A refused section is answered as an index without the section, as above, and
both `profile` and `folder_profile` add the warning `profile_section_unusable` (its
message names the reason's kind, never a file). `apply` over such an index makes
every record again from the bytes it reads.

The section is judged whole, once, at the first `profile` or `folder_profile`, for
every file it holds, before any caller's scope applies. So one damaged record of a
file the caller cannot see makes the warning show to that caller too; an index
without that file would not show it. That tells the caller the index is damaged,
nothing about the file ([authorization](authorization.md#known-limits-and-scale-choices)).

Reading a section allocates at most an entry (48 bytes) and a path of at most 4,161
bytes per record, and at most one record per 18 bytes of the section's body (the
shortest record): about 234 times the section's length at the very most, whatever
its bytes say. The reader checks every record before it allocates, so a refused
section allocates nothing. A record that is in range but wrong (a `csv` stored as
5-byte prose, say) cannot be told from a right one by a reader; the checksum the
manifest binds is what guards it.

For a root whose bytes are not kept (`retain_source: false`), the stored record's
text fields (`title`, `headings`) come only from text the index already keeps as
chunk text, and `content_hash` is `null` (ruling P11).

## Limits

- `kind` is decided from the first 65,536 bytes; a file that changes shape later
  keeps the kind its head gives.
- `terms` in the Python reference may order two terms differently from the engine
  when their f64 scores tie exactly (the footing BM25 has).
- `scripts` uses block ranges, so a symbol in a script's block counts for it.
- The record is never a summary of meaning: it says what is in a file, not what it
  says.
