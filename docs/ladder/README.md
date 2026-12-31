# The ladder

Can one laptop, offline, index and search a great deal of text? The ladder
asks this in stages of growing size: 100 MB, 1 GB and 10 GB of invented text.
It comes from a [plan](../vision/research-track/independent/2026-12-27-laptop-100gb-benchmark.md)
and the [answer to it](../vision/reviews/2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md).
This page says how a stage is run from nothing and what text the stages
search. [`harness.md`](harness.md) says what each figure means, what the gates
are and what is not measured. The tools are under
[`scripts/ladder/`](../../scripts/ladder).
The report of the 1 GB stage is in [`benchmarks/ladder/1gb/`](../../benchmarks/ladder/1gb/README.md), and a 100 MB run
with the questions of two different facts in [`benchmarks/ladder/100mb-two-facts/`](../../benchmarks/ladder/100mb-two-facts/README.md).

## The maintainer's limits (27 December 2026)

- Go to 10 GB **and stop.** 25 GB and more are not run.
- At most 100 GB of disk in use by the ladder at once, at least 80 GB left
  free, about 1 TB written in all.
- No model in the ladder before the report on 1 GB.
- Invented text only. Nothing is downloaded or installed.
- The tools delete nothing.

## The scratch root

Everything is written under one folder outside the repository, named by
`--root` or by the environment variable `LADDER_ROOT`. It holds the marker file
`.ladder-root`; `--init-root` puts one, and an empty ledger, in a new or empty
folder. The file `ledger.jsonl` in it records the bytes each run wrote
(`{"what", "bytes_written"}`); a marked root without it, or with a line that is
no count of bytes, is refused. One module, `common.py`, does the root, the
marker, the ledger, the lock and the refusals.

**One run at a time under a root.** The driver locks `.ladder-lock` in it while
a step runs, and a second step is refused. The lock is the system's own: it ends
with the processes that hold it, so there is never a stale one to remove. A
folder under the root that is a link is refused.

## Run a stage from nothing

Python 3.9 or later and Zig 0.16.0. From the repository's top folder:

```sh
# 1. Build the engine in ReleaseFast into a folder of your own (BUILD).
( cd zig && zig build -Doptimize=ReleaseFast --prefix BUILD && zig build lib -Doptimize=ReleaseFast --prefix BUILD )
#    SEARCHD = BUILD/bin/searchd
#    LIBRARY = BUILD/lib/aarch64-macos/libsearch_simpli.dylib (on macOS)
export LADDER_ROOT=<a new folder outside the repository>

# 2. Look, without building: will the disk hold the stage? --init-root marks the new root.
python3 scripts/ladder/preflight.py --init-root --stage 1GB
```

A run builds **one way**. For each of the ways a, b and c, with a run name of
its own (here `a`, `b`, `c`):

```sh
STAGE=100MB
# 3. Write the run's settings, then make the stage's corpus or find it.
python3 scripts/ladder/harness_stage.py corpus --run a --stage $STAGE --way a --searchd SEARCHD --lib LIBRARY
python3 scripts/ladder/harness_stage.py validate --run a   # 4. the corpus against its manifest and needles
python3 scripts/ladder/harness_stage.py build    --run a   # 5. build the index, counting what it costs
python3 scripts/ladder/harness_stage.py check    --run a   # 6. every needle asked; answers kept
python3 scripts/ladder/harness_stage.py load     --run a   # 7. the load (on way a's run)
python3 scripts/ladder/harness_stage.py control  --run a   # 8. SQLite FTS5 beside it (once a stage)
# then clear the run's index by hand (below), and do steps 3 to 6 for `b`, then `c`
python3 scripts/ladder/harness_stage.py report --run a --with b c   # 9. the stage's report
```

Where step 2 is left out, add `--init-root` to the first `corpus` command when
the root is new. The order of 3, 4, 5 is held by the driver; 6 and 7 need 5; 8
needs only 3. **A refused `corpus` step has used up its run's name** (its
settings are written first): choose a new one. No step is run twice.

To try the steps on a small stage, give `corpus` a `--scale N`: every size of
the stage is divided by N, and the report says it is a test and not a stage.

A way that is not run is named to the report with its reason, in words:

```sh
... report --run b --with c --not-run a "not run: refused by the limit on bytes written (forecast)"
```

**Only `corpus` takes settings** (`harness_stage.py --help`): the stage, the
way, the seed, the share of rare words, the engine's binaries, the batch size
of way a, the limits of ways b and c, the memory line, the ratio of index to
text measured before, the load's rates and seconds, and the number of questions
of each kind put to the search without an index. They go to
`runs/<run>/settings.json` before anything is built, and every later step reads
them there; a later step that is given one is refused, as is a step whose
output is already there, a binary that has changed, and a corpus that has, or
that holds a file the manifest does not name. The report refuses a run whose
steps did not all read the settings the run holds. The
runs named to one report must be of one stage, seed, share, corpus and
binaries, one run for each way.

At 1 GB and 10 GB, give the ratio the stage before measured (the report's
`index_bytes_per_text_byte`):

```sh
... corpus ... --index-ratio 1.886 --ratio-measured-at "the 100 MB stage"
```

Without it the larger ratio, 2.6, stands. A share of rare words other than a
tenth is given to `corpus` as `--rare-share` and names the corpus's folder.

### What is cleared by hand, and when

The tools delete nothing. After a run's `check` (and `load`, `control`) has
ended, and before the next way is built, remove `runs/<run>/index` (and
`runs/<run>/fts5` when `control` ran there) by hand. Keep the rest of the run's
folder: the report reads the answers, figures and settings from it, not the
index. The corpus stays for the whole stage.

### Time and the machine

A timed step (`build`, `check`, `load`, `control`) should run with nothing else
running. A step may take longer than ten minutes at 1 and 10 GB.

## Make a corpus alone and check it

```sh
python3 scripts/ladder/gen_corpus.py --init-root --stage 100MB
python3 scripts/ladder/check_manifest.py "$LADDER_ROOT/100MB-seed20261227"
python3 scripts/ladder/text_stats.py "$LADDER_ROOT/100MB-seed20261227"
```

`--name` gives the corpus's folder another name, for a second run. Nothing is
written over. The preflight builds nothing; it forecasts each way by the
driver's own rule (`harness_forecast.py`), with way a's batches counted from the
10,000-change cap and the corpus's mean file, since there are no files yet to
count. The driver's refusal, taken from the files, is the one that binds.

## What is written

```
<root>/<stage>-seed<seed>/          (with -rare<share> when the share is not a tenth)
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

A `--target-bytes` that is no stage can end inside a group of planted facts:
that group then has no needle.

## The manifest (JSON lines)

The first line: `record` (`header`), `generator_version`, `seed`,
`track_shares`, `commit` (with `-dirty` if the tree had changes), `scale`,
`target_bytes`, `max_file_bytes`, `stages` (name to bytes), `python_version`
(the Python that made it; a later one may draw differently).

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
| `identifier` | a pump with a service tag (a near copy of the tag lies elsewhere); the answer is the pump's name |
| `name` | a person's role |
| `two_files` | one fact said in two files; both are places |
| `changed` | a later file changes a fact; the newer is right |
| `unanswerable` | every content word of the question is present and nothing answers; `places` is empty |
| `filename_only` | said by a file's name alone; its place has lines and bytes 0 |
| `labelled` | in a restricted file |

### Two different facts, when asked for

`--two-facts` (to `gen_corpus.py`, or to the `corpus` step) plants three more kinds. Without it the corpus is byte for
byte what it was; with it the corpus is another one, in a folder of its own (`<stage>-seed<seed>-twofacts`), with
`two_facts` and the version `ladder-corpus-1-two-facts` in its header.

| Kind | What is planted | What the question needs |
|---|---|---|
| `two_facts_one_name` | a ferry's pier in one file, its captain in another | both |
| `two_facts_two_names` | who mends a clock in one file, who tends an orchard in another | both |
| `two_facts_one_missing` | who is the miller of a mill; who replaced its water wheel is in **no** file, though the words stand in lines about other names | the one that is there; the other cannot be found |

The same wording stands about other names, in the group's own files and in every other group. Such a needle has an
empty `answer` and a list `facts`, each `{"id", "subject", "words", "answer"}` (a fact in no file has `"missing": true`
and no answer); each place says in `fact` which it states, and `seen_in` of the missing kind lists a line with its
words. These kinds are reported and are in no gate of their own (see [`harness.md`](harness.md)).

A group of these is planted every 5 MB at first and then every twentieth of
the way so far, so each stage has needles near its start and near its end.

## What the check finds

`check_manifest.py` prints a count for each fault and ends 1 if any is not
nought: a missing or unlisted file, a wrong size or digest, bytes repeated
without being declared, a control counted as eligible, a wrong stage, too few
eligible bytes, a needle whose lines do not hold its answer, a needle whose
stage is too small, a bad place, a missing word or a wrong label; for a needle of two facts, also facts and places that
do not agree (two places lie in two files, each names the subject of its fact, and the facts have one subject or two as
the kind says), a place that holds the other fact's answer, and a missing fact that some file may state: its subject
stands in a line other than the present fact's, or a line holds its subject and all its words. It compares
files with the manifest; a manifest and files changed together to agree are
caught only where a rule above is broken.
