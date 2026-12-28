# The ladder's harness

The tools under [`scripts/ladder/`](../../scripts/ladder) measure one stage of the plan to search large text on one
laptop. They use Python's standard library and the engine built from the branch in ReleaseFast. They download nothing,
call no model and open no connection outside the loopback address. They remove nothing: the only removal is the
engine's own pruning of old generations.

This page is about the harness ([S9-T27](../tasks/S9-T27.md)). Today it runs one thing, the smoke, on a corpus of at
most 100 MB that it makes itself. The smoke is not a stage and proves nothing about 1 GB.

## How a run is started

Build first, then give a scratch root outside the repository (`--root`, or the environment variable `LADDER_ROOT`).
The root is made once, gets a marker file, and no other folder that already holds files is accepted.

```
cd zig && zig build -Doptimize=ReleaseFast && zig build lib -Doptimize=ReleaseFast && cd ..
python3 scripts/ladder/harness_smoke.py build  --root LADDER_ROOT --run NAME --searchd SEARCHD --lib LIBRARY
python3 scripts/ladder/harness_smoke.py check  --root LADDER_ROOT --run NAME --searchd SEARCHD --lib LIBRARY
python3 scripts/ladder/harness_smoke.py load   --root LADDER_ROOT --run NAME --searchd SEARCHD --lib LIBRARY
python3 scripts/ladder/harness_smoke.py report --root LADDER_ROOT --run NAME --searchd SEARCHD --lib LIBRARY
```

`SEARCHD` is `zig/zig-out/bin/searchd`; `LIBRARY` is the C library under `zig/zig-out/lib/`. A run name is used once.
Everything a run makes is under `LADDER_ROOT/runs/NAME`; the report is `report/report.json` and `report/report.md`
there. The report's form is [`harness_report.schema.json`](../../scripts/ladder/harness_report.schema.json); a report
without a required field is not written. Writing reports into `benchmarks/ladder/` is a later task's.

Before a run is started, and before each batch, its forecast is held against three limits with a fifth added: at
least 80 GB of the disk stays free, at most 100 GB lies under the root, and at most 1 TB is written in all. The bytes
written are kept in `LADDER_ROOT/ledger.jsonl`. After a run, a measured peak or write above the forecast and its
fifth fails the run: the forecast was too small.

## The corpus

A corpus is a folder, a manifest and a needles file (JSON lines), beside the folder and never inside it. The field
names the harness assumes are all in [`harness_corpus.py`](../../scripts/ladder/harness_corpus.py).

## The three ways of writing

One is chosen before a run and they are never mixed.

| Way | What it does | What ends it badly |
| --- | --- | --- |
| a | A host names batches: `ss_apply_changes` through the library, `keep_generations` 2, a batch at most 512 MiB (the smoke uses 32 MiB), 10,000 changes at most | A batch that indexes no new byte while bytes are owed |
| b | One `searchd index` with `--max-total-bytes` raised openly; the value is printed. An arm at 1 GB, not a stage | An eligible file not indexed |
| c | The folder command at a limit, run again with `--update`. It is a control: it is expected to stand still, and is reported as *no progress*. The smoke lowers the limit to 32 MiB and says so | Reported as failed: that is the expected result |

Way a runs one process for each batch, so the system's counters are the batch's. Those counters include that Python
process and the request it holds in memory.

## What each figure means

- **Offered, new, files, passages:** bytes handed to the batch; bytes of files indexed by it for the first time; their
  number; the passages the index holds after it.
- **Generation MB:** the files of the generation the batch wrote.
- **Scratch peak:** the most bytes seen in the engine's named temporaries. It is a sample.
- **Written by system (logical):** the operating system's count of bytes the process asked to write. It includes
  scratch that has no name. This is the figure the ledger counts, or the listing's if that is higher.
- **Written by listing:** the bytes of the files that are new or changed in the folder after the batch.
- **Pruned:** files gone after the batch, and their bytes. They were counted when they were written.
- **Peak MiB:** the highest physical footprint of the process and its children.
- **Load table:** every question offered ends as one of whole, part, wrong, unjudged (a question nothing should
  answer), refused, error, too late or never sent. Latency is counted from the time the question was **due**, not from
  when it was sent. The share "in time / offered" is over all offered questions.

`searchd serve --http` answers one connection at a time, so the load on it measures a queue when it is offered more
than it can answer. A second arm calls `ss_query` on one handle from four threads, which
`zig/include/search_simpli.h` allows ("a single ss_handle may be read concurrently from multiple threads").

## The gates today

At zero from the first run (the maintainer's word of 27 December 2026 and the task's ruling 8):

- an answer, to a question with expected places, that does not hold them all in the first ten results (counted over
  answers, so a question asked twice counts twice);
- a citation whose lines do not read back to the bytes of the file;
- a passage a caller may not see;
- a difference from the exact plan (the engine's own search without an index);
- an eligible file that is neither indexed nor named with a reason.

Speed, memory, hours and relevance are **reported** and are not gates. A gate that was not taken is *not run*, never
a pass.

## What the harness cannot see

- Scratch files that the engine unlinks at once: a folder walk cannot see them. Only the system's write count does.
- A child process that lives between two samples.
- Bytes read from the file cache: the system counts what came from the device.
- Swap growth, memory pressure, temperature, power mode, energy, a graphics processor's memory.
- Counters on a system other than macOS: they are named as not measured, not printed as zero.
- A free-space reading before and after old readers close: no reader is held open across a batch.
- The labels of a label needle are known only from the needles file, so ways b and c (a walk of a folder) set none.
- A standalone `rg` arm: not installed where this was built; not written.
- FTS5 as built here knows no labels and does not index paths.
