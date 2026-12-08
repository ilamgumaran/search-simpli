# The commands of the full-size run (S7-T4, third builder, 7 Dec 2026)

Every command in the foreground, from the repository root, with `PATH` holding the Zig 0.16 binary directory and
`SEARCH_SIMPLI_LIBRARY_PATH` unset. `SEARCHD` is `zig/zig-out/bin/searchd` (`zig build -Doptimize=ReleaseFast`, sha256 in
`environment.json`); `SCR` and `OUT` are directories outside the repository; `COMMON` is
`--searchd $SEARCHD --scratch $SCR/run --out $OUT --engines searchd,fts5`. The one-minute load (`uptime`) and
`sysctl vm.swapusage` (used, of 20,480 MB) were read just before each command; no command waited for a quieter machine.
After each folder its indexes (and, for the large ones, its folder) were removed by `rm -r` on literal paths.

| # | Command (cells) | Wall | Load before | Swap used before |
| --- | --- | ---: | ---: | ---: |
| 1 | `measured_baseline.py $COMMON --cells 'build/f1000,fts5/build/f1000,answer/f1000/query/*,fts5/answer/f1000/query/*,answer/f1000/serve-search_knowledge/*,fts5/answer/f1000/serve-search_knowledge/*'` | 15.9 s | 2.03 | 19,070.69 MB |
| 2 | `$COMMON --cells 'start/process,fts5/start/process,build/f10000,fts5/build/f10000,update/f10000/*,fts5/update/f10000/*,apply/f10000/*,fts5/apply/f10000/*,applyserve/f10000/*,fts5/applyserve/f10000/*,applyserve-open/f10000/*,answer/f10000/query/*,fts5/answer/f10000/query/*,answer/f10000/serve-search_knowledge/*,fts5/answer/f10000/serve-search_knowledge/*'` | 72.0 s | 2.10 | 19,070.69 MB |
| 3 | the same cells with `heavy` for `f10000` (and no start cells) | 185.5 s (moved to the background by the tool) | 3.23 | 19,070.69 MB |
| 4 | `--engines searchd --cells 'build/f100000,answer/f100000/query/*,answer/f100000/serve-search_knowledge/*'` | 159.7 s | 3.36 | 19,070.69 MB |
| 5 | `/usr/bin/time -l python3 -I scripts/fts5_comparator.py build <f100000 folder> <scratch dir>` (the peak sample before the first comparator build at 100,000 files: 104,005,632 bytes maximum resident set, 99,238,248 peak memory footprint, 14.86 s; removed) | 14.9 s | 2.71 | 19,070.69 MB |
| 6 | `$COMMON --cells 'fts5/build/f100000,fts5/answer/f100000/query/*,fts5/answer/f100000/serve-search_knowledge/*'` | 161.7 s | 2.66 | 19,070.69 MB |
| 7 | `$COMMON --cells 'update/f100000/*,fts5/update/f100000/*'` | 242.3 s (background) | 3.72 | 19,070.69 MB |
| 8 | `$COMMON --cells 'apply/f100000/*,fts5/apply/f100000/*,applyserve/f100000/*,fts5/applyserve/f100000/*,applyserve-open/f100000/*'` | 250.2 s (background) | 3.23 | 19,062.69 MB |
| 9 | `$COMMON --cells 'slices/*'` (12 slices of 2,000 files, 3 runs, three ways) | 64.1 s | 2.63 | 19,062.69 MB |
| 10 | `--engines searchd,fts5,fts5-nosync,fts5-tamil --cells '*judged-*'` | 61.7 s | 3.16 | 19,062.69 MB |
| 11 | `python3 scripts/fts5_overlap.py --searchd $SEARCHD --scratch <dir> --out-json overlap.json --out-md overlap.md` | 1.0 s | 2.87 | 19,062.69 MB |
| 12 | `python3 scripts/text_search_score.py --searchd $SEARCHD --scratch <dir> --out-json ... --out-md ... --engine-label searchd` | 11.2 s | 2.73 | 19,062.69 MB |
| 13 | the same with `--searchd scripts/fts5_comparator.py --engine-label fts5` | 65.1 s | 3.07 | 19,062.69 MB |

`results.json` holds every cell of commands 1 to 10 (one run of the harness into one output directory, 287 cells, 0 errors);
`tables.md` is the harness's own table writer on them; `overlap.json`, `overlap.md` and `text-search-scores.json` are
commands 11 to 13 (the scorer's per-question rows are not kept; the file holds its totals and per-kind counts). The harness
was edited after the second builder's commit (`ff93105c`) in the commit that holds this file: the engine's session-write
cells `applyserve-open/*` (ruling 27) and the 2 GB stop of `slices_shape.py` (ruling 31); `environment.json` records the
parent commit and `tracked_tree_changed: true` because the run was taken before that commit was made.

## Rework 1 (7 Dec 2026, after the validation and the review)

The same rules: every command in the foreground, from the repository root, `PATH` holding the Zig 0.16 binary directory,
`SEARCH_SIMPLI_LIBRARY_PATH` unset, `SEARCHD` the same binary (sha256 `99ed6938...a6dccb0`). The rework's cells went into an
`--out` directory of their own (`rework1/results.json` is their summary form); `results.json` above holds the first run's cells with
`fts5/start/splitter` and the two `keep_generations` 2 slices cells added and `slices/fts5` replaced, merged by cell id. `uptime` and
`sysctl vm.swapusage` (used, of 20,480 MB) were read just before each command; no command waited for a quieter machine. The wall column
is the sum of the cells' own times as the harness prints them (the second and third commands also generated a folder, built indexes and checked passages, which it does not count).

| # | Command (cells) | Cells' time | Load before | Swap used before |
| --- | --- | ---: | ---: | ---: |
| R1 | `$COMMON --cells 'fts5/start/process,fts5/start/splitter'` | 5.7 s | 2.44 | 18,926.69 MB |
| R2 | `$COMMON --cells 'slices/searchd-kept-keep2,slices/searchd-reopened-keep2,slices/fts5'` (12 slices of 2,000 files, 3 runs, `keep_generations` 2 for the library) | 61.6 s | 2.55 | 18,926.69 MB |
| R3 | `$COMMON --cells 'update/f100000/nothing,fts5/update/f100000/nothing'` (the 100,000-file folder generated again; removed after) | 114.1 s | 2.50 | 18,926.69 MB |

After R3 `pgrep -l searchd` printed nothing and no comparator `serve` process was left.

