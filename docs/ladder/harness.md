# The ladder's harness

The tools under [`scripts/ladder/`](../../scripts/ladder) measure one stage of the plan to search large text on one
laptop. They use Python's standard library and the engine built from the branch in ReleaseFast. They download nothing,
call no model and open no connection outside the loopback address. They remove nothing: the only removal is the
engine's own pruning of old generations.

**How a stage is run from nothing, command by command, and what is cleared by hand, is in [`README.md`](README.md).**
This page says what the steps do and what the figures mean. The tools are of [S9-T26](../tasks/S9-T26.md) (the
corpus), [S9-T27](../tasks/S9-T27.md) (the harness) and [S9-T28](../tasks/S9-T28.md) (the two joined). A stage is
100 MB, 1 GB or 10 GB of the generator's corpus. A run of 100 MB is the ladder's first step and proves nothing about
1 GB.

## The steps

Each step of `harness_stage.py` writes new files under `LADDER_ROOT/runs/NAME`, refuses when they are there, and
removes nothing.

| Step | What it does | What it writes |
| --- | --- | --- |
| `corpus` | Writes the run's settings; makes the stage's corpus or finds it | `settings.json`, `corpus.json` |
| `validate` | Runs `check_manifest.py` and measures its time and memory | `validate.json` |
| `build` | Builds by the run's way into `index/` | `build.json`, `index/` |
| `check` | Asks `searchd serve` every needle of the stage; holds that door against the command line; keeps answers for the exact plan | `check.json` |
| `load` | Offers questions at each rate, then calls the library from four threads | `load.json` |
| `control` | Builds SQLite FTS5 over the same files and asks the same questions | `control.json`, `fts5/` |
| `report` | Puts the runs named to it into one report | `report/report.json`, `report/report.md` |

The report's form is [`harness_report.schema.json`](../../scripts/ladder/harness_report.schema.json); a report
without a required field is not written. It holds no path of the machine. Every step writes the digest of the
settings it read, and the report refuses a run whose steps read different ones.

The form is `ladder-report-v2`. **How to read the words of an older report** (`ladder-report-v1`, the 100 MB and 1 GB
stages): its load table counts an answer as `whole` when it held every expected place in the first ten and as `part`
when it held one place of two. The only kind of two places then was `two_files`, one fact said in two files, where
either file answers. So there `part` means *a witness found* and `whole`, for that kind, *both witnesses found*; it
does not mean a question was left half answered. The older form is still read
([`harness_report.v1.schema.json`](../../scripts/ladder/harness_report.v1.schema.json)), and a run made before can
still be reported from its records, in the new form.

**A build that does not end.** When the engine's process dies, runs past `--process-timeout` or refuses, or when the
write limit is reached between two batches, the step still writes `build.json` (status *failed*, with what happened)
and the ledger line. When the driver is ended by SIGTERM, SIGINT or SIGHUP it ends its child first and puts the bytes
on disk on the ledger. SIGKILL cannot be caught.

Before a corpus is made, before a build and before each batch, a forecast is held against three limits with a fifth
added: at least 80 GB of the disk stays free, at most 100 GB lies under the root, and at most 1 TB is written in all.
The bytes written are kept in `LADDER_ROOT/ledger.jsonl`. After a build, a measured peak or write above the forecast
and its fifth fails it: the forecast was too small.
The check before each batch counts what this run has written so far.

The forecast of a build is arithmetic (`harness_forecast.py`): an index of the ratio given (2.6 bytes for each byte of
text unless a measured one is given), 1.42 of it as scratch, and, for way a, the batches counted from the files. A
batch of way a holds at most 10,000 changes and 512 MiB; with small files the count of changes ends a batch first, so
the writes of way a grow with the square of the number of files.

## The corpus

A folder, a manifest and a needles file (JSON lines), beside the folder and never inside it. The generator writes
them ([`README.md`](README.md)); the field names the harness reads are all in
[`harness_corpus.py`](../../scripts/ladder/harness_corpus.py). A small corpus of the same form
(`harness_smokecorpus.py`) is for the harness's tests only.

A file the manifest marks as not eligible is a **control**. All controls are offered to the engine, except a file the
host cannot read: way a's host leaves it out and names it. The reason the engine gives for each is held against the
manifest's status. A control indexed as text, or left out for another reason, is **counted**.

| Manifest's status | The reason that agrees |
| --- | --- |
| `over_limit` | `too_large` |
| `not_utf8` | `unreadable` (folder), `invalid_utf8` (`ss_apply_changes`) |
| `unsupported_pdf` | not read, kind `document` |
| `binary_image` | not read, kind `binary` |
| `empty` | none: an empty file that the engine lists as indexed, with no passage, is counted |

An **eligible** file that the engine lists with no passage is not held as indexed.
| `unreadable` | `unreadable`, or left out by the host |

The folder command names how many files it did not read by kind, not which; a count that does not match counts each
control of that kind. `ss_apply_changes` knows no kinds: it refuses a PDF or an image as not UTF-8, which is counted.

## The three ways of writing

One for each run, and they are never mixed.

| Way | What it does | What ends it badly |
| --- | --- | --- |
| a | A host names batches: `ss_apply_changes` through the library, `keep_generations` 2, a batch at most 512 MiB and 10,000 changes, labels from the manifest | A batch that indexes no new byte while bytes are owed |
| b | One `searchd index` with `--max-total-bytes` raised openly; the value is printed. An arm at 1 GB, not a stage | An eligible file not indexed |
| c | The folder command at a limit, run again with `--update`. It is a control: it is expected to stand still at sizes over its limit, and is reported as *no progress* | Reported as failed: that is the expected result |

Way a runs one process for each batch, so the system's counters are the batch's. Those counters include that Python
process and the request it holds in memory.

In every way, which files are indexed is asked of the index (`searchd list-files`) and not taken from what was
offered; way a asks after its last batch. `list-files` shows a caller without labels no labelled file, so on way a a
labelled file that the engine did not refuse is **allowed for by name**: its loss would show only in the gate on
expected places.

Ways b and c are followed by one more run with `--update`, which changes nothing, for the names and reasons of the
files left out. Its time and writes are reported apart.

**The memory line.** A build whose physical footprint passes a line given before the run (`--memory-line`, 24 GiB if
not given) is stopped by the driver and reported as *stopped at the memory line*, with the batch, the bytes indexed
before it and the highest footprint. The report also says for each way whether the highest footprint stayed under
16 GiB. The footprint is measured on macOS only, so the line is held only there.

## What each figure means

- **Offered, new, files, passages:** bytes handed to the batch; bytes of files indexed by it for the first time; their
  number; the passages the index holds after it.
- **Generation MB:** the files of the generation the batch wrote.
- **Scratch peak:** the most bytes seen in the engine's named temporaries. It is a sample.
- **Highest folder size:** the most bytes seen in the index's folder. It is a sample.
- **Written by system (logical):** the operating system's count of bytes the process asked to write. It includes
  scratch that has no name. This is the figure the ledger counts, or the listing's if that is higher.
- **Written by listing:** the bytes of the files that are new or changed in the folder after the batch.
- **Pruned:** files gone after the batch, and their bytes. They were counted when they were written.
- **Peak MiB:** the highest physical footprint of the process and its children.
- **Request MB:** way a only: the bytes of the JSON request the host built and held while the engine ran. The engine's
  own part of the footprint cannot be told apart from the host's from inside one process.
- **Index bytes per byte of text:** the last generation over the bytes of the files indexed. Give it to the next
  stage's `corpus` step (`--index-ratio`), with where it was measured.
- **Kinds of two places are of two sorts.** `two_files` states one fact twice: either place answers, and the outcomes
  are named for witnesses (*both witnesses found*, *a witness found*, *no witness found*). A kind of two different
  facts needs both: *all facts found*, *some facts found*, *no fact found*. The report says in one line which kinds
  are of which sort.
- **The kinds of two different facts** (`--two-facts`) are reported and not gated: they are left out of "expected
  place missing" and out of "both places". A gate on them is the maintainer's. Their answers are still held by the other
  gates (citations, rights, the exact plan). The kind with a fact in no file has one place: its figures say whether the
  **present** fact was found, and the load counts it under *all places found* when it was.
- **Both places in the first ten:** of the answers to questions of one fact in two places, how many held both. A figure.
- **Places found and the lower-ranked place:** counted over the 50 results that `check` keeps for each question no label
  guards, at 1, 3, 10, 20, 30 and 50, for each way. The second table gives the rank of the place found later, with
  three outcomes kept apart: *found*; *another passage of the file only* (every place not held has its file among the
  results counted); *not among them*. Before the text of these 50 is let go, `check` reads each result back as it
  reads the ten: an eligible file, the cited lines there, the text theirs. A result that fails keeps its rank and gets no
  credit, for a place or for its file. The report gives for the deep answers of each way three counts apart from all
  others (*not readable*, *out of scope*, *text not the cited lines'*); they are figures, not gates. A record made
  before this holds no such reading: its deep figures are given **by place only, not read back**. The exact plan compares
  what it compared before.
- **Exact plan:** the fields compared are **path, lines, score and text** (the text by its digest) of the first ten,
  with 50 kept so that a tie at the tenth place can be seen. Only *same* is equality. (i) Way a against way b on every
  question no label guards: an order of equal scores, and *another passage of the same file at the same score* (a
  passage's id is made from its path, and way a's paths carry a root's name), each have their own count; they are
  findings and are not counted by the gate. (ii) Way b against `searchd search`, the engine's search without an
  index, on a few questions of each kind (3 at 100 MB and 1 GB, 1 at 10 GB): the engine promises the same bytes, so
  everything that is not the same is counted by the gate, an order of equal scores too. All are counted by kind and
  the first of each is written whole. (iii) On every way, `searchd serve` against `searchd query`, both asked
  without labels, ten deep, on every question no label guards: what is not the same is counted by the gate.
- **Load table:** every question offered ends as one of all places found, some places found, no place found, unjudged
  (a question nothing should answer, printed as *no answer expected*), refused, error, too late or never sent. Latency is counted from the time
  the question was **due**, not from when it was sent. Two shares stand side by side, both over all offered questions:
  **answered in time, right or not**, which speaks of time only, and **all places found and in time**, which counts the
  right ones. Beside them stands the number of offered questions that have an answer in the corpus; read the second share
  against it.

`searchd serve --http` answers one connection at a time, so the load on it measures a queue when it is offered more
than it can answer. A second arm calls `ss_query` on one handle from four threads, which
`zig/include/search_simpli.h` allows ("a single ss_handle may be read concurrently from multiple threads").

Every answer that arrives is judged by the gates; that one was late is a matter of its time only. The MCP door is
asked once, and the report says of it only that a reply came.

## The gates today

At zero from the first run (the maintainer's word of 27 December 2026):

- an answer, to a question of one expected place, that does not hold it in the first ten results, or to a question of
  two places that holds neither (counted over answers, so a question asked twice counts twice). The kinds of two
  different facts are not in this gate, the one with a fact in no file among them though it has one place. A place is held only when the results that read back, and that the
  caller may see, together hold **every** line of it. For a fact that is only in a file's name the figure is *file
  found*: a name is a way to a file, not evidence of a fact;
- a citation whose passage is not **equal in the engine's form** to the cited lines of an eligible file of the
  manifest: the path the manifest's, letter for letter; the file UTF-8; lines ended as Python's `splitlines` ends
  them; the byte order mark dropped in Markdown; the lines joined by one LF; white space off both ends of the whole;
  nothing taken off the passage. This is not equality to the byte, which a passage never promises. `check` and `load`
  first hold the whole folder against the manifest and refuse a changed one, or one with a file it does not name (the
  build refuses that too);
- a passage a caller may not see (way a only: a walk of a folder sets no label; the report names the ways). The whole
  answer is read, not its results alone: a labelled file's path anywhere in it, and a labelled question's answer;
- a difference from the exact plan (above);
- an eligible file that is neither indexed nor named with a reason.

Speed, memory, hours and relevance are **reported** and are not gates. A gate that was not taken is *not run*, never
a pass, and it makes the report's correctness *not judged* with the gates named, never *fail*. A gate that found
something is *fail* whatever else was not run. A run named to the report without its check, or whose build did not end,
leaves the gates on answers *not run* unless they failed, and what was not measured names the comparison that is
absent. The control that stands still (way c) needs no check.

The search without an index holds as much memory as a build and runs under the memory line; when it is stopped, its
comparison is absent and the gate on the exact plan is *not run*.

## What is not measured

- Scratch files that the engine unlinks at once: a folder walk cannot see them. Only the system's write count does.
- A child process that lives between two samples.
- Bytes read from the file cache: the system counts what came from the device.
- Swap growth, memory pressure, temperature, power mode, energy, a graphics processor's memory.
- Counters on a system other than macOS: they are named as not measured, not printed as zero.
- The free space before and after old readers close: no reader is held open across a batch.
- Updates, durability, a model's use of the answers.
- A standalone `rg` arm: not written.
- FTS5 as built here knows no labels and does not index paths.
- `check_manifest.py` and `text_stats.py` hold facts in memory that grow with the corpus. Measured at 100 MB:
  0.4 s and 45 MB, and 2.7 s and 323 MB. Forecast for 10 GB, by a straight line through 10 MB and 100 MB: the
  validator about 25 s and 2.6 GB; **the statistics about 4 minutes and 32 GB, so they are not to be run at 10 GB**
  (more than the 24 GiB memory line and the 16 GiB of the plan's laptop).
