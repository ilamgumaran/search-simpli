# Ladder report: 1GB (1GB, a stage of the ladder)

Every figure here is measured at this size on this machine under the load shown, unless it is called a forecast. Nothing is extrapolated.

Commit f352e04fb0ce9f39f2121f489fd5ae694e113df8. searchd SHA-256 4018148fabe2c6d60f9f06a5f1e8a4f15b9c66f9a83c4eb4522dac0a7f582e04. Library SHA-256 651a04de8ec85676b0865bc1bacc29513290a2bdd23a5e1f49052cc14646401b.
Machine: Apple M5 Pro, 48 GiB, OS macOS 26.6.2, compiler zig 0.16.0. Load average at start [17.4, 7.31, 3.94], at end [3.58, 3.56, 3.49].
Corpus: generator ladder-corpus-1, seed 20261227, manifest SHA-256 c2e14dbdaac70fc92dcc883efb40fa3afc90cdfc052c50dfba278e6ea7c69b89, needles SHA-256 f15f09ef6794977590180c38fbd116d471361691ff20c861a8bc05659f3749ec.

## Commands

    python3 scripts/ladder/harness_stage.py corpus --root LADDER_ROOT --run RUN --stage 1GB --way WAY --searchd SEARCHD --lib LIBRARY
    python3 scripts/ladder/harness_stage.py validate --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py build --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py check --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py load --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py control --root LADDER_ROOT --run RUN
    python3 scripts/ladder/harness_stage.py report --root LADDER_ROOT --run g1a --with g1b g1c
    way b: searchd index CORPUS --out INDEX --max-total-bytes 1062065688 --keep-generations 2 --filename-index
    way c: searchd index CORPUS --out INDEX --keep-generations 2 --filename-index (then the same with --update)

## Files and bytes

|  | files | bytes |
| --- | --- | --- |
| offered | 73778 | 1010492488 |
| indexed (way a) | 73773 | 1000000000 |
| waiting | 0 | 0 |
| left out | 5 |  |

Left out, by reason: invalid_utf8 3, left_out_by_host 1, too_large 1.

## Builds

### Way a: batches named by a host (ss_apply_changes, keep_generations 2)

Status: **done**. Written in all: 11162164234 bytes.
Forecast (index = 1.886 x text (measured at 100MB); a generation is written 1.42 times with scratch and costs 2097152 bytes beyond its text; way a; peak is three generations; 8 batch(es) counted from the files): peak 5664291456, written 12758062332.

Batches: 8. Seconds in all: 49.2. Highest folder size: 5119.9 MB. Highest footprint: 2646.0 MiB; under 16 GiB: yes.

The footprint is of the whole process, which holds the host's request (its bytes beside) and the engine; the engine's own part cannot be told apart from inside one process.

| batch | offered MB | new MB | files | passages | generation MB | scratch peak MB | written by system (logical) MB | written by listing MB | pruned MB | peak MiB | request MB | s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 141.7 | 131.2 | 9995 | 133545 | 247.0 | 0.0 | 247.3 | 247.0 | 0.0 | 1285.5 | 190.1 | 4.39 |
| 2 | 130.6 | 130.6 | 10000 | 268897 | 491.4 | 480.4 | 621.0 | 491.4 | 0.0 | 2056.9 | 175.3 | 5.06 |
| 3 | 137.0 | 137.0 | 10000 | 409668 | 750.5 | 734.1 | 946.7 | 750.5 | 247.0 | 2285.3 | 183.9 | 5.78 |
| 4 | 133.2 | 133.2 | 10000 | 547244 | 998.7 | 976.7 | 1259.3 | 998.7 | 491.4 | 2198.8 | 178.8 | 6.29 |
| 5 | 142.3 | 142.3 | 10000 | 695538 | 1260.9 | 1233.2 | 1589.1 | 1260.9 | 750.5 | 2372.3 | 190.9 | 6.92 |
| 6 | 132.3 | 132.3 | 10000 | 834952 | 1506.1 | 1472.9 | 1897.4 | 1506.1 | 998.7 | 2337.9 | 177.6 | 7.25 |
| 7 | 146.1 | 146.1 | 10000 | 985889 | 1783.4 | 1744.5 | 2245.4 | 1783.4 | 1260.9 | 2646.0 | 196.0 | 8.13 |
| 8 | 47.3 | 47.3 | 3778 | 1036061 | 1871.3 | 1830.4 | 2355.9 | 1871.3 | 1506.1 | 1336.3 | 63.5 | 5.42 |

### Way b: one bulk build (searchd index, --max-total-bytes raised)

Status: **done**. Written in all: 1871990784 bytes.
Forecast (index = 1.886 x text (measured at 100MB); a generation is written 1.42 times with scratch and costs 2097152 bytes beyond its text; way b; peak is one generation with scratch): peak 2680217152, written 2680217152.

Batches: 1. Seconds in all: 24.9. Highest folder size: 1871.2 MB. Highest footprint: 5788.6 MiB; under 16 GiB: yes.
Reasons call (the folder command again with --update, for the reasons of the files left out): 2.06 s, 40960 bytes written, footprint 261.4 MiB, published a generation: False.

| batch | offered MB | new MB | files | passages | generation MB | scratch peak MB | written by system (logical) MB | written by listing MB | pruned MB | peak MiB | request MB | s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1010.5 | 1000.0 | 73773 | 1036061 | 1871.2 | 0.0 | 1871.9 | 1871.2 | 0.0 | 5788.6 | - | 24.89 |

### Way c: the folder command at a limit, run again and again (control)

Status: **failed** (no progress: run 2 indexed no new byte with 33397 files owed). Written in all: 988921856 bytes.
Forecast (index = 1.886 x text (measured at 100MB); a generation is written 1.42 times with scratch and costs 2097152 bytes beyond its text; way c; peak is three generations): peak 5664291456, written 6800336182.

Batches: 2. Seconds in all: 14.2. Highest folder size: 988.3 MB. Highest footprint: 3017.5 MiB; under 16 GiB: yes.

| batch | offered MB | new MB | files | passages | generation MB | scratch peak MB | written by system (logical) MB | written by listing MB | pruned MB | peak MiB | request MB | s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1010.5 | 536.9 | 40376 | 580045 | 983.6 | 0.0 | 988.9 | 988.3 | 0.0 | 3017.5 | - | 12.83 |
| 2 | 1010.5 | 0.0 | 40376 | 580045 | 983.6 | 0.0 | 0.0 | 0.0 | 0.0 | 179.4 | - | 1.35 |

## Load

Latencies count from the time a question was due. The door `searchd serve --http` answers one connection at a time.

| arm | rate /s | s | clients | offered | offered with an answer in the corpus | whole | part | wrong | no answer expected | refused | error | too_late | never_sent | answered in time, right or not / offered | whole and in time / offered | p50 ms | p95 ms | p99 ms | sent after due p95 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| searchd serve over loopback HTTP (one connection at a time) | 10.0 | 60.0 | 4 | 600 | 515 | 451 | 64 | 0 | 85 | 0 | 0 | 0 | 0 | 100.00 % | 75.17 % | 47.7 | 59.7 | 60.9 | 0.5 |
| searchd serve over loopback HTTP (one connection at a time) | 100.0 | 60.0 | 4 | 6000 | 5141 | 5 | 2 | 0 | 1 | 0 | 0 | 1640 | 4352 | 0.13 % | 0.08 % | 10209.3 | 10371.3 | 10418.9 | 10218.5 |
| library ss_query on one handle from 4 threads | 100.0 | 20.0 | 4 | 2000 | 1708 | 0 | 0 | 0 | 0 | 0 | 0 | 1979 | 21 | 0.00 % | 0.00 % | 1996.1 | 2882.8 | 2917.0 | 2838.4 |

## Gates at zero

| gate | failures | over | verdict |
| --- | --- | --- | --- |
| expected_place_missing | 0 | 4436 | pass |
| citation_unreadable | 0 | 52320 | pass |
| label_leak | 0 | 47630 | pass |
| difference_from_exact_plan | 0 | 1227 | pass |
| silently_missing_files | 0 | 147544 | pass |

The gate on rights (label_leak) was taken over way a.
citation_unreadable counts passages that are not **equal in the engine's form** to the cited lines of an eligible file of the manifest (lines joined by LF, white space off both ends, the byte order mark dropped in Markdown). It does not say equal to the byte.
A gate not run says why in the list of what was not measured; it makes correctness "not judged".
expected_place_missing counts a question of one place whose place is not in the first ten, and a question of two places with neither there. Both places of the two-place questions were in the first ten in 202 of 729 answers.
Of the MCP door this says only that a reply came: what the reply holds is not read.
The exact plan compares path, lines, score and text. A place counts as found only when the results together hold every line of it; for a fact that is only in a file's name the figure is "file found".

## Figures (not gates)

```json
{
 "both_places_in_first_ten": {
  "answers": 729,
  "both": 202
 },
 "exact_plan": {
  "way a against way b, every question no label guards": {
   "compared": 402,
   "differ": 0,
   "differ_by_kind": {},
   "fields": "path, lines, score, text",
   "first_of_each_kind": {},
   "not_in_both": 0,
   "order_by_kind": {},
   "order_of_equal_scores": 0,
   "other_passage_by_kind": {},
   "other_passage_same_file_same_score": 0,
   "same": 402
  },
  "way a: serve against the command line": {
   "compared": 402,
   "differ": 0,
   "differ_by_kind": {},
   "fields": "path, lines, score, text",
   "first_of_each_kind": {},
   "order_by_kind": {},
   "order_of_equal_scores": 0,
   "other_passage_by_kind": {},
   "other_passage_same_file_same_score": 0,
   "same": 402
  },
  "way b against the search without an index": {
   "compared": 21,
   "differ": 0,
   "differ_by_kind": {},
   "fields": "path, lines, score, text",
   "first_of_each_kind": {},
   "order_by_kind": {},
   "order_of_equal_scores": 0,
   "other_passage_by_kind": {},
   "other_passage_same_file_same_score": 0,
   "per_kind": 3,
   "same": 21,
   "seconds": [
    19.89336420899997,
    19.87440724999999,
    19.87444775,
    19.879805041999987,
    19.903389582999978,
    19.90490495900002,
    19.898598125000035,
    20.000152125,
    20.00505595800007,
    20.068621874999963,
    19.99817225000004,
    20.026390083000024,
    19.98381925000001,
    19.9817962919999,
    19.949858833000008,
    19.945468125000048,
    19.89883729099995,
    19.960878084,
    20.060493542000017,
    19.987977790999935,
    19.931037167
   ]
  },
  "way b: serve against the command line": {
   "compared": 402,
   "differ": 0,
   "differ_by_kind": {},
   "fields": "path, lines, score, text",
   "first_of_each_kind": {},
   "order_by_kind": {},
   "order_of_equal_scores": 0,
   "other_passage_by_kind": {},
   "other_passage_same_file_same_score": 0,
   "same": 402
  }
 },
 "found_by_kind_serve": {
  "way a": {
   "changed": {
    "first_1": 60,
    "first_10": 67,
    "first_3": 67,
    "needles": 67
   },
   "filename_only (file found)": {
    "first_1": 67,
    "first_10": 67,
    "first_3": 67,
    "needles": 67
   },
   "identifier": {
    "first_1": 55,
    "first_10": 67,
    "first_3": 67,
    "needles": 67
   },
   "labelled": {
    "first_1": 32,
    "first_10": 67,
    "first_3": 63,
    "needles": 67
   },
   "name": {
    "first_1": 32,
    "first_10": 67,
    "first_3": 66,
    "needles": 67
   },
   "two_files": {
    "first_1": 0,
    "first_10": 19,
    "first_3": 8,
    "needles": 67
   }
  },
  "way b": {
   "changed": {
    "first_1": 60,
    "first_10": 67,
    "first_3": 67,
    "needles": 67
   },
   "filename_only (file found)": {
    "first_1": 67,
    "first_10": 67,
    "first_3": 67,
    "needles": 67
   },
   "identifier": {
    "first_1": 55,
    "first_10": 67,
    "first_3": 67,
    "needles": 67
   },
   "labelled": {
    "first_1": 32,
    "first_10": 67,
    "first_3": 63,
    "needles": 67
   },
   "name": {
    "first_1": 32,
    "first_10": 67,
    "first_3": 66,
    "needles": 67
   },
   "two_files": {
    "first_1": 0,
    "first_10": 19,
    "first_3": 8,
    "needles": 67
   }
  },
  "way c": {
   "changed": {
    "first_1": 32,
    "first_10": 39,
    "first_3": 39,
    "needles": 67
   },
   "filename_only (file found)": {
    "first_1": 0,
    "first_10": 0,
    "first_3": 0,
    "needles": 67
   },
   "identifier": {
    "first_1": 42,
    "first_10": 48,
    "first_3": 48,
    "needles": 67
   },
   "labelled": {
    "first_1": 0,
    "first_10": 0,
    "first_3": 0,
    "needles": 67
   },
   "name": {
    "first_1": 27,
    "first_10": 49,
    "first_3": 42,
    "needles": 67
   },
   "two_files": {
    "first_1": 0,
    "first_10": 11,
    "first_3": 6,
    "needles": 67
   }
  }
 },
 "index_bytes_per_text_byte": {
  "way a": 1.871304347,
  "way b": 1.871224616,
  "way c": 1.8320380234652265
 },
 "memory": {
  "way a": {
   "highest_footprint_bytes": 2774503144,
   "under_16_gib": "yes"
  },
  "way b": {
   "highest_footprint_bytes": 6069801952,
   "under_16_gib": "yes"
  },
  "way c": {
   "highest_footprint_bytes": 3164113536,
   "under_16_gib": "yes"
  }
 },
 "serve": {
  "first_query_seconds": 0.2925503749999998,
  "open_seconds": 0.6086212500000001,
  "serve_costs": {
   "cpu_seconds": 93.714125375,
   "peak_footprint_bytes": 380029016,
   "peak_resident_bytes": 2211397632,
   "read_bytes": 0,
   "written_bytes_logical": 0
  }
 },
 "unanswerable_questions_that_got_results": 729
}
```

## Controls

```json
{
 "corpus_controls_by_way": {
  "way a": {
   "controls": [
    {
     "agrees": true,
     "engine": "too_large",
     "manifest": "over_limit",
     "path": "controls/over-the-limit.txt"
    },
    {
     "agrees": true,
     "engine": "invalid_utf8",
     "manifest": "not_utf8",
     "path": "controls/not-utf8.txt"
    },
    {
     "agrees": false,
     "engine": "invalid_utf8",
     "manifest": "unsupported_pdf",
     "path": "controls/made-up.pdf"
    },
    {
     "agrees": false,
     "engine": "invalid_utf8",
     "manifest": "binary_image",
     "path": "controls/scan-0001"
    },
    {
     "agrees": false,
     "engine": "indexed, 0 passage(s)",
     "manifest": "empty",
     "path": "controls/empty.txt"
    },
    {
     "agrees": true,
     "engine": "left_out_by_host",
     "manifest": "unreadable",
     "path": "controls/cannot-be-read.txt"
    }
   ],
   "counted": 3
  },
  "way b": {
   "controls": [
    {
     "agrees": true,
     "engine": "too_large",
     "manifest": "over_limit",
     "path": "controls/over-the-limit.txt"
    },
    {
     "agrees": true,
     "engine": "unreadable",
     "manifest": "not_utf8",
     "path": "controls/not-utf8.txt"
    },
    {
     "agrees": true,
     "engine": "not read (the engine counts 1 document)",
     "manifest": "unsupported_pdf",
     "path": "controls/made-up.pdf"
    },
    {
     "agrees": true,
     "engine": "not read (the engine counts 1 binary)",
     "manifest": "binary_image",
     "path": "controls/scan-0001"
    },
    {
     "agrees": false,
     "engine": "indexed, 0 passage(s)",
     "manifest": "empty",
     "path": "controls/empty.txt"
    },
    {
     "agrees": true,
     "engine": "unreadable",
     "manifest": "unreadable",
     "path": "controls/cannot-be-read.txt"
    }
   ],
   "counted": 1
  },
  "way c": {
   "controls": [
    {
     "agrees": true,
     "engine": "too_large",
     "manifest": "over_limit",
     "path": "controls/over-the-limit.txt"
    },
    {
     "agrees": true,
     "engine": "unreadable",
     "manifest": "not_utf8",
     "path": "controls/not-utf8.txt"
    },
    {
     "agrees": true,
     "engine": "not read (the engine counts 1 document)",
     "manifest": "unsupported_pdf",
     "path": "controls/made-up.pdf"
    },
    {
     "agrees": true,
     "engine": "not read (the engine counts 1 binary)",
     "manifest": "binary_image",
     "path": "controls/scan-0001"
    },
    {
     "agrees": false,
     "engine": "indexed, 0 passage(s)",
     "manifest": "empty",
     "path": "controls/empty.txt"
    },
    {
     "agrees": true,
     "engine": "unreadable",
     "manifest": "unreadable",
     "path": "controls/cannot-be-read.txt"
    }
   ],
   "counted": 1
  }
 },
 "direct_search_no_index": {
  "differ": 0,
  "questions": 21,
  "seconds_max": 20.068621874999963,
  "seconds_p50": 19.949858833000008
 },
 "fts5": {
  "build": {
   "files": 73776,
   "files_with_passages": 73772,
   "index_bytes": 2095259648,
   "passages": 1036061,
   "seconds": 41.529183916,
   "seconds_in_all": 41.530340875,
   "sqlite_version": "3.51.0",
   "written_bytes": 7532079404
  },
  "citations_unreadable": 0,
  "found_by_kind": {
   "changed": {
    "first_1": 57,
    "first_10": 67,
    "first_3": 67,
    "needles": 67
   },
   "filename_only (file found)": {
    "first_1": 0,
    "first_10": 0,
    "first_3": 0,
    "needles": 67
   },
   "identifier": {
    "first_1": 55,
    "first_10": 67,
    "first_3": 67,
    "needles": 67
   },
   "labelled": {
    "first_1": 30,
    "first_10": 67,
    "first_3": 59,
    "needles": 67
   },
   "name": {
    "first_1": 30,
    "first_10": 67,
    "first_3": 66,
    "needles": 67
   },
   "two_files": {
    "first_1": 0,
    "first_10": 19,
    "first_3": 8,
    "needles": 67
   }
  },
  "query_seconds_p50": 0.7677562920000014,
  "query_seconds_p95": 1.0812997910000064,
  "run": "g1a",
  "settings": {
   "checkpoint": "wal_checkpoint(TRUNCATE) at the end of the build, counted in the build time",
   "content": "the table keeps its own copy of the text (content= not set)",
   "detail": "full (default)",
   "fullfsync": "off",
   "journal_mode": "WAL",
   "merge": "automerge 4, crisismerge 16 (defaults; no optimize run)",
   "scope": "none: this arm knows no labels and does not index paths, so it cannot answer by file name",
   "synchronous": "FULL",
   "tokenizer": "unicode61"
  }
 },
 "mcp_one_call": {
  "exit_status": 0,
  "initialized": true,
  "seconds": 0.409,
  "tool_call_answered": true
 },
 "rg": "not run: not installed"
}
```

## Not measured

- scratch files the engine unlinks at once: the folder walk cannot see them; only the system's write count does
- a child that starts and ends between two samples
- bytes read that the file cache served (the system counts bytes from the device)
- memory pressure, temperature and unified memory used by a graphics processor
- swap growth
- power mode
- energy
- the free space before and after readers close (no reader was held open across a batch)
- the engine's own part of way a's footprint: one process holds the host's request and the engine, and they cannot be told apart inside it

## The plan's gates

| gate | verdict | why |
| --- | --- | --- |
| complete ingest | pass | way a: every eligible file indexed or named |
| correctness | pass | all five counts are zero |
| stable updates | not run | no update arm |
| resource safety | reported (no gate yet) | peaks, the 16 GiB answer and forecasts by build |
| build | reported (no gate yet) | seconds per batch are in the builds |
| search | reported (no gate yet) | the load table |
| relevance | reported (no gate yet) | FTS5 beside it; no margin is fixed |
| llm utility | not run | no model before the report on 1 GB |
| efficiency | not run | no cost per grounded answer without a model |
| durability | not run | the engine's conformance suites are not run by the harness |

