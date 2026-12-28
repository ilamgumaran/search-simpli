# The ladder

Can one laptop, offline, index and search a great deal of text? The ladder
asks this in stages of growing size: 100 MB, 1 GB and 10 GB of invented text.
It comes from a [plan](../vision/research-track/independent/2026-12-27-laptop-100gb-benchmark.md)
and the [answer to it](../vision/reviews/2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md).
This page covers the text the stages search: how to make it and how to check it.

## The maintainer's limits (27 December 2026)

- Go to 10 GB **and stop.** 25 GB and more are not run.
- At most 100 GB of disk in use by the ladder at once, at least 80 GB left
  free, about 1 TB written in all.
- No model in the ladder before the report on 1 GB.
- Invented text only. Nothing is downloaded or installed.
- The tools delete nothing.

## The scratch root

Everything is written under one folder outside the repository, named by
`--root` or by the environment variable `LADDER_ROOT`. It must hold the marker
file `.ladder-root`; `--init-root` puts one in a new or empty folder. The file
`ledger.jsonl` in it records the bytes each run wrote.

## Make a corpus and check it

From the repository's top folder, with Python 3.9 or later:

```sh
export LADDER_ROOT=<a new folder outside the repository>
python3 scripts/ladder/gen_corpus.py --init-root --stage 100MB
python3 scripts/ladder/preflight.py --stage 1GB        # before the next stage
python3 scripts/ladder/check_manifest.py "$LADDER_ROOT/100MB-seed20261227"
python3 scripts/ladder/text_stats.py "$LADDER_ROOT/100MB-seed20261227"
```

`--init-root` is needed once; the preflight and the generator refuse a folder
without the marker. `--name` gives the corpus's folder
another name, for a second run. Nothing is written over.

The preflight builds and changes nothing. It prints what a stage would need on
disk and write, by straight lines (a forecast, not a measurement), whether the
limits let it start, and which tools are present.

## What is written

```
<root>/<stage>-seed<seed>/
    corpus/          the folder an engine indexes
    manifest.jsonl   one line a file
    needles.jsonl    the planted facts and their questions
```

The manifest and the needles are never inside `corpus/`.

- `corpus/natural/`: invented notes, Markdown, rows and logs. Word counts fall
  off with rank as in language. About nine tenths of the bytes.
- `corpus/rare/`: lists of identifiers and part numbers, many of them seen once.
- `corpus/restricted/`: files that carry a label. **A plain folder index knows
  nothing of labels:** a run that tests who may see them must pass each file's
  `labels` from the manifest to the engine.
- `corpus/controls/`: files that must not count as indexed text.

The same seed and version give the same bytes. A smaller stage is the first
files of a larger one. Each stage holds exactly its size of eligible text in
decimal bytes (100,000,000 and so on). English only.

## The manifest (JSON lines)

The first line: `record` (`header`), `generator_version`, `seed`,
`track_shares`, `commit` (with `-dirty` if the tree had changes), `scale`,
`target_bytes`, `max_file_bytes`, `stages` (name to bytes).

Each other line is one file:

| Field | Meaning |
|---|---|
| `path` | relative to `corpus/` |
| `bytes`, `sha256` | of the file |
| `stage` | the smallest stage that holds it: `100MB`, `1GB` or `10GB` |
| `status` | `eligible`, or why not: `over_limit`, `not_utf8`, `unsupported_pdf`, `binary_image`, `empty`, `unreadable` |
| `track` | `natural`, `rare` or `control` |
| `duplicate_of` | only on a declared copy: the path it copies |
| `labels` | only on a restricted file: the labels a caller must hold |

## The needles (JSON lines)

A needle is a planted fact with a question. The questions and answers of this
corpus are in git by the maintainer's word: held out, not blind.

| Field | Meaning |
|---|---|
| `id`, `kind` | the kinds are below |
| `question` | in plain words |
| `places` | where the answer is: `path`, `first_line`, `last_line` (from 1), `first_byte`, `last_byte` (from 0, both included) |
| `stage` | the smallest stage that holds every file the needle names |
| `answer` | the text the places hold |
| `superseded` | `changed` only: the older places, which are now wrong |
| `seen_in` | `unanswerable` only: lines that hold the question's words and do not answer it |
| `asker` | `labelled` only: `{"labels": [...]}`, who may see it |

| Kind | What is planted |
|---|---|
| `identifier` | a code that one line holds (a near copy of it lies elsewhere) |
| `name` | a person's role |
| `two_files` | one fact said in two files; both are places |
| `changed` | a later file changes a fact; the newer is right |
| `unanswerable` | every content word of the question is present and nothing answers; `places` is empty |
| `filename_only` | said by a file's name alone; its place has lines and bytes 0 |
| `labelled` | in a restricted file |

A group of these is planted every 5 MB at first and then every twentieth of
the way so far, so each stage has needles near its start and near its end.

## What the check finds

`check_manifest.py` prints a count for each fault and ends 1 if any is not
nought: a missing or unlisted file, a wrong size or digest, bytes repeated
without being declared, a control counted as eligible, a wrong stage, too few
eligible bytes, a needle whose lines do not hold its answer, a needle whose
stage is too small, a bad place, a missing word or a wrong label. It compares
files with the manifest; a manifest and files changed together to agree are
caught only where a rule above is broken.
