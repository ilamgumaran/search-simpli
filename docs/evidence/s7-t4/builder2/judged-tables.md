Labels in the cell files: loaded. 70 cells on disk.

0 baseline and 30 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 200 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Process start: `searchd --help`, a call that does no work (wall ms)

Cells in this table: 1 loaded; 1-minute load from 3.22 to 3.22 at the cells' starts and ends.

| cell | label | n | wall p50 | p95 | min | max | peak memory MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| start/process | loaded | 30 | 2.06 | 2.65 | 1.88 | 2.86 | 1.8 | 0.0 | 3.22 -> 3.22 |

The cells of the one-process-per-request ways (`query` and `search`, in the answering table) include this cost: a reader can take its p50 off theirs.

### Build: `searchd index <folder> --out <new dir>` (wall ms)

Cells in this table: 2 loaded; 1-minute load from 2.98 to 3.22 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| build/judged-local | loaded | warm | 5 | 145.6 | 152.0 | 144.9 | 152.0 | 143 | 75.3 | 6,541,967 | 6.6 | 0.0 | 2.98 -> 3.22 |
| build/judged-text | loaded | warm | 5 | 17.7 | 20.0 | 14.1 | 20.0 | 16 | 6.2 | 307,007 | 0.3 | 0.0 | 2.98 -> 2.98 |

### Update: `searchd index <folder> --out <copy of the starting index> --update` (wall ms)

Cells in this table: 10 loaded; 1-minute load from 3.22 to 3.22 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| update/judged-local/nothing | loaded | warm | 5 | 0 | 22.4 | 23.6 | 21.1 | 23.6 | 20.6 | 6,541,967 | no file touched | 6,541,967 -> 13,082,623 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.22 |
| update/judged-local/one-rename | loaded | warm | 5 | 1 | 27.6 | 30.7 | 26.3 | 30.7 | 20.8 | 6,541,983 | 6,541,983 | 6,541,967 -> 13,082,639 | [1, 2] | 0.1 | none (no request file) | 3.22 -> 3.22 |
| update/judged-local/one-small | loaded | warm | 5 | 1 | 23.2 | 23.7 | 21.7 | 23.7 | 20.8 | 6,542,004 | 6,542,004 | 6,541,967 -> 13,082,660 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.22 |
| update/judged-local/pct-change | loaded | warm | 5 | 2 | 22.5 | 26.1 | 21.4 | 26.1 | 20.8 | 6,542,041 | 3,271,020 | 6,541,967 -> 13,082,697 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.22 |
| update/judged-local/pct-delete | loaded | warm | 5 | 2 | 27.9 | 28.5 | 26.8 | 28.5 | 20.5 | 6,541,225 | 3,270,612 | 6,541,967 -> 13,081,881 | [1, 2] | 0.1 | none (no request file) | 3.22 -> 3.22 |
| update/judged-text/nothing | loaded | warm | 5 | 0 | 9.5 | 9.8 | 8.9 | 9.8 | 4.5 | 307,007 | no file touched | 307,007 -> 613,185 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.22 |
| update/judged-text/one-rename | loaded | warm | 5 | 1 | 9.8 | 10.3 | 8.6 | 10.3 | 4.7 | 307,023 | 307,023 | 307,007 -> 613,201 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.22 |
| update/judged-text/one-small | loaded | warm | 5 | 1 | 9.2 | 9.5 | 8.6 | 9.5 | 4.7 | 307,052 | 307,052 | 307,007 -> 613,230 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.22 |
| update/judged-text/pct-change | loaded | warm | 5 | 3 | 9.5 | 10.8 | 8.5 | 10.8 | 4.7 | 307,128 | 102,376 | 307,007 -> 613,306 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.22 |
| update/judged-text/pct-delete | loaded | warm | 5 | 3 | 9.0 | 10.7 | 8.8 | 10.7 | 4.5 | 306,247 | 102,082 | 307,007 -> 612,425 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.22 |

### Update: `searchd apply <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 6 loaded; 1-minute load from 3.24 to 3.35 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| apply/judged-local/one-small | loaded | warm | 5 | 1 | 22.4 | 22.7 | 20.5 | 22.7 | 17.4 | 6,541,921 | 6,541,921 | 6,541,967 -> 13,082,577 | [1, 2] | 0.1 | 268 | 3.24 -> 3.24 |
| apply/judged-local/pct-change | loaded | warm | 5 | 2 | 17.6 | 27.6 | 16.4 | 27.6 | 17.5 | 6,541,952 | 3,270,976 | 6,541,967 -> 13,082,608 | [1, 2] | 0.0 | 605 | 3.24 -> 3.24 |
| apply/judged-local/pct-delete | loaded | warm | 5 | 2 | 16.8 | 17.6 | 16.7 | 17.6 | 17.2 | 6,541,148 | 3,270,574 | 6,541,967 -> 13,081,804 | [1, 2] | 0.0 | 169 | 3.24 -> 3.24 |
| apply/judged-text/one-small | loaded | warm | 5 | 1 | 5.8 | 6.9 | 5.1 | 6.9 | 4.5 | 306,969 | 306,969 | 307,007 -> 613,147 | [1, 2] | 0.0 | 399 | 3.35 -> 3.35 |
| apply/judged-text/pct-change | loaded | warm | 5 | 3 | 5.7 | 5.8 | 4.8 | 5.8 | 4.5 | 307,033 | 102,344 | 307,007 -> 613,211 | [1, 2] | 0.0 | 591 | 3.35 -> 3.35 |
| apply/judged-text/pct-delete | loaded | warm | 5 | 3 | 4.9 | 5.7 | 4.7 | 5.7 | 4.2 | 306,170 | 102,057 | 307,007 -> 612,348 | [1, 2] | 0.0 | 207 | 3.35 -> 3.24 |

### Update: one `apply_changes` request to `searchd serve --allow-write` (request time at the client, ms)

Cells in this table: 6 loaded; 1-minute load from 3.24 to 3.24 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| applyserve/judged-local/one-small | loaded | warm | 5 | 1 | 19.5 | 20.0 | 18.9 | 20.0 | 28.7 | 6,541,921 | 6,541,921 | 6,541,967 -> 13,082,577 | [1, 2] | 0.0 | 268 | 3.24 -> 3.24 |
| applyserve/judged-local/pct-change | loaded | warm | 5 | 2 | 19.7 | 20.1 | 19.2 | 20.1 | 28.7 | 6,541,952 | 3,270,976 | 6,541,967 -> 13,082,608 | [1, 2] | 0.0 | 605 | 3.24 -> 3.24 |
| applyserve/judged-local/pct-delete | loaded | warm | 5 | 2 | 19.2 | 20.0 | 19.0 | 20.0 | 28.5 | 6,541,148 | 3,270,574 | 6,541,967 -> 13,081,804 | [1, 2] | 0.0 | 169 | 3.24 -> 3.24 |
| applyserve/judged-text/one-small | loaded | warm | 5 | 1 | 4.1 | 4.5 | 3.9 | 4.5 | 5.1 | 306,969 | 306,969 | 307,007 -> 613,147 | [1, 2] | 0.0 | 399 | 3.24 -> 3.24 |
| applyserve/judged-text/pct-change | loaded | warm | 5 | 3 | 4.0 | 4.5 | 3.8 | 4.5 | 5.1 | 307,033 | 102,344 | 307,007 -> 613,211 | [1, 2] | 0.0 | 591 | 3.24 -> 3.24 |
| applyserve/judged-text/pct-delete | loaded | warm | 5 | 3 | 3.9 | 4.2 | 3.8 | 4.2 | 4.9 | 306,170 | 102,057 | 307,007 -> 612,348 | [1, 2] | 0.0 | 207 | 3.24 -> 3.24 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 2 loaded; 1-minute load from 2.98 to 3.22 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| build/judged-local | INDEX-STATE.json | 94 | 0.00 % |
| build/judged-local | MANIFEST | 1,217 | 0.02 % |
| build/judged-local | documents-1.hybseg | 3,795,590 | 58.02 % |
| build/judged-local | lexical-1.hyblex | 2,663,495 | 40.71 % |
| build/judged-local | profile-1.hybprf | 14,472 | 0.22 % |
| build/judged-local | source-1.hybsrc | 59,974 | 0.92 % |
| build/judged-local | state-1.hybstate | 7,125 | 0.11 % |
| build/judged-local | **total** | **6,541,967** | 100 % |
| build/judged-text | INDEX-STATE.json | 94 | 0.03 % |
| build/judged-text | MANIFEST | 735 | 0.24 % |
| build/judged-text | documents-1.hybseg | 165,253 | 53.83 % |
| build/judged-text | lexical-1.hyblex | 93,218 | 30.36 % |
| build/judged-text | profile-1.hybprf | 21,366 | 6.96 % |
| build/judged-text | source-1.hybsrc | 16,444 | 5.36 % |
| build/judged-text | state-1.hybstate | 9,897 | 3.22 % |
| build/judged-text | **total** | **307,007** | 100 % |

### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 5 loaded; 1-minute load from 3.35 to 3.35 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| answer/judged-local/query/scan | loaded | warm | 21 | ms | 5.7 | 36.2 | 4.7 | 36.4 | 14.4 | - | 0.0 | 7 distinct requests | 3.35 -> 3.35 |
| answer/judged-local/query/search | loaded | warm | 51 | ms | 8.7 | 9.6 | 8.2 | 10.5 | 14.5 | - | 0.0 | 51 distinct requests | 3.35 -> 3.35 |
| answer/judged-local/serve-search_knowledge/search | loaded | n/a | 204 | us | 21.7 | 50.1 | 11.6 | 106.0 | 14.5 | 14.5 | n/a (serve) | 51 distinct requests, at least 200 timed | 3.35 -> 3.35 |
| answer/judged-text/query/judged | loaded | warm | 181 | ms | 2.6 | 3.7 | 2.4 | 4.3 | 3.4 | - | 0.0 | 181 distinct requests | 3.35 -> 3.35 |
| answer/judged-text/serve-search_knowledge/judged | loaded | n/a | 362 | us | 21.1 | 40.7 | 8.2 | 47.2 | 3.8 | 3.8 | n/a (serve) | 181 distinct requests, at least 200 timed | 3.35 -> 3.35 |

## fts5 (a comparator: its cells carry its name)

0 baseline and 29 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 97 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Process start: `fts5_comparator.py start`, a call that does no work (wall ms)

Cells in this table: 1 loaded; 1-minute load from 3.22 to 3.28 at the cells' starts and ends.

| cell | label | n | wall p50 | p95 | min | max | peak memory MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5/start/process | loaded | 30 | 73.91 | 79.67 | 73.11 | 82.04 | 21.9 | 0.0 | 3.22 -> 3.28 |

The cells of the one-process-per-request ways (`query` and `search`, in the answering table) include this cost: a reader can take its p50 off theirs.

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 2 loaded; 1-minute load from 3.22 to 3.22 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5/build/judged-local | loaded | warm | 5 | 189.9 | 193.1 | 185.9 | 193.1 | 170 | 48.2 | 7,413,760 | 15.0 | 0.2 | 3.22 -> 3.22 |
| fts5/build/judged-text | loaded | warm | 5 | 148.5 | 151.3 | 137.6 | 151.3 | 142 | 26.9 | 335,872 | 0.8 | 0.0 | 3.22 -> 3.22 |

### Update: `fts5_comparator.py update <copy of the starting index> --folder <folder>` (wall ms)

Cells in this table: 10 loaded; 1-minute load from 3.28 to 3.42 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/update/judged-local/nothing | loaded | warm | 5 | 0 | 125.8 | 127.4 | 118.2 | 127.4 | 31.3 | 0 | no file touched | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.42 -> 3.42 |
| fts5/update/judged-local/one-rename | loaded | warm | 5 | 1 | 129.0 | 133.6 | 118.0 | 133.6 | 31.4 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.42 -> 3.42 |
| fts5/update/judged-local/one-small | loaded | warm | 5 | 1 | 126.3 | 126.9 | 115.9 | 126.9 | 31.4 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.42 -> 3.42 |
| fts5/update/judged-local/pct-change | loaded | warm | 5 | 2 | 126.8 | 133.9 | 123.1 | 133.9 | 31.5 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.42 -> 3.42 |
| fts5/update/judged-local/pct-delete | loaded | warm | 5 | 2 | 135.6 | 137.7 | 133.0 | 137.7 | 31.4 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.42 -> 3.42 |
| fts5/update/judged-text/nothing | loaded | warm | 5 | 0 | 115.7 | 124.2 | 114.1 | 124.2 | 26.4 | 0 | no file touched | 335,872 -> 335,872 | [] | 0.0 | none (no request file) | 3.28 -> 3.28 |
| fts5/update/judged-text/one-rename | loaded | warm | 5 | 1 | 130.3 | 135.7 | 127.0 | 135.7 | 26.3 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.28 -> 3.42 |
| fts5/update/judged-text/one-small | loaded | warm | 5 | 1 | 125.3 | 126.4 | 119.8 | 126.4 | 26.4 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.28 -> 3.28 |
| fts5/update/judged-text/pct-change | loaded | warm | 5 | 3 | 125.2 | 125.8 | 124.8 | 125.8 | 26.3 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.28 -> 3.28 |
| fts5/update/judged-text/pct-delete | loaded | warm | 5 | 3 | 124.6 | 128.4 | 123.0 | 128.4 | 26.4 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.28 -> 3.28 |

### Update: `fts5_comparator.py update <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 6 loaded; 1-minute load from 3.41 to 3.41 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/apply/judged-local/one-small | loaded | warm | 5 | 1 | 124.6 | 143.9 | 122.4 | 143.9 | 31.4 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.41 -> 3.41 |
| fts5/apply/judged-local/pct-change | loaded | warm | 5 | 2 | 123.2 | 128.2 | 120.9 | 128.2 | 31.4 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 605 | 3.41 -> 3.41 |
| fts5/apply/judged-local/pct-delete | loaded | warm | 5 | 2 | 83.5 | 87.4 | 83.3 | 87.4 | 27.6 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 169 | 3.41 -> 3.41 |
| fts5/apply/judged-text/one-small | loaded | warm | 5 | 1 | 120.9 | 125.7 | 120.1 | 125.7 | 26.4 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.41 -> 3.41 |
| fts5/apply/judged-text/pct-change | loaded | warm | 5 | 3 | 124.5 | 127.2 | 123.8 | 127.2 | 26.3 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 591 | 3.41 -> 3.41 |
| fts5/apply/judged-text/pct-delete | loaded | warm | 5 | 3 | 87.6 | 88.3 | 86.4 | 88.3 | 22.6 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 207 | 3.41 -> 3.41 |

### Update: one `apply_changes` request to `fts5_comparator.py serve --allow-write` (request time at the client, ms)

Cells in this table: 6 loaded; 1-minute load from 2.72 to 2.78 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/applyserve/judged-local/one-small | loaded | warm | 5 | 1 | 1.2 | 3.2 | 1.2 | 3.2 | 26.2 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 2.78 -> 2.72 |
| fts5/applyserve/judged-local/pct-change | loaded | warm | 5 | 2 | 1.4 | 3.4 | 1.1 | 3.4 | 26.2 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 605 | 2.72 -> 2.72 |
| fts5/applyserve/judged-local/pct-delete | loaded | warm | 5 | 2 | 1.3 | 1.4 | 1.2 | 1.4 | 26.1 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 169 | 2.72 -> 2.72 |
| fts5/applyserve/judged-text/one-small | loaded | warm | 5 | 1 | 1.1 | 2.6 | 1.0 | 2.6 | 26.1 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 2.78 -> 2.78 |
| fts5/applyserve/judged-text/pct-change | loaded | warm | 5 | 3 | 1.1 | 3.0 | 1.1 | 3.0 | 26.2 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 591 | 2.78 -> 2.78 |
| fts5/applyserve/judged-text/pct-delete | loaded | warm | 5 | 3 | 2.5 | 2.8 | 1.1 | 2.8 | 26.2 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 207 | 2.78 -> 2.78 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 2 loaded; 1-minute load from 3.22 to 3.22 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5/build/judged-local | **total** | **7,413,760** | 100 % |
| fts5/build/judged-text | passages.sqlite | 335,872 | 100.00 % |
| fts5/build/judged-text | **total** | **335,872** | 100 % |

### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 4 loaded; 1-minute load from 3.24 to 3.41 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| fts5/answer/judged-local/query/search | loaded | warm | 51 | ms | 82.1 | 88.5 | 75.7 | 90.8 | 22.5 | - | 0.0 | 51 distinct requests; Tamil requests: `unicode61` cuts Tamil words at their marks, so a Tamil request matches fragments | 3.27 -> 3.27 |
| fts5/answer/judged-local/serve-search_knowledge/search | loaded | n/a | 204 | us | 117.1 | 541.8 | 29.3 | 2971.9 | 23.9 | 23.8 | n/a (serve) | 51 distinct requests, at least 200 timed; Tamil requests: `unicode61` cuts Tamil words at their marks, so a Tamil request matches fragments | 3.27 -> 3.41 |
| fts5/answer/judged-text/query/judged | loaded | warm | 181 | ms | 76.5 | 81.0 | 75.3 | 83.4 | 22.3 | - | 0.0 | 181 distinct requests | 3.24 -> 3.27 |
| fts5/answer/judged-text/serve-search_knowledge/judged | loaded | n/a | 362 | us | 63.4 | 189.4 | 24.9 | 760.3 | 23.3 | 23.2 | n/a (serve) | 181 distinct requests, at least 200 timed | 3.27 -> 3.27 |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5/build/judged-local | 2578 | 2578 | yes | load_index | 85.3 | 359.7 |
| fts5/build/judged-text | 454 | 454 | yes | load_index | 25.8 | 96.6 |

The comparator's own two clocks inside a build (p50 ms): fts5/build/judged-local: cut 56.1, SQLite 56.4, inside the child 114.3; fts5/build/judged-text: cut 56.7, SQLite 5.6, inside the child 64.5


## fts5-nosync (a comparator: its cells carry its name)

0 baseline and 8 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 2 loaded; 1-minute load from 3.42 to 3.46 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5-nosync/build/judged-local | loaded | warm | 5 | 205.6 | 206.4 | 192.6 | 206.4 | 192 | 48.2 | 7,413,760 | 7.5 | 0.1 | 3.42 -> 3.46 |
| fts5-nosync/build/judged-text | loaded | warm | 5 | 148.5 | 153.5 | 144.1 | 153.5 | 145 | 26.9 | 335,872 | 0.4 | 0.0 | 3.42 -> 3.42 |

### Update: `fts5_comparator.py update <copy of the starting index> --folder <folder>` (wall ms)

Cells in this table: 2 loaded; 1-minute load from 3.46 to 3.46 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/update/judged-local/one-small | loaded | warm | 5 | 1 | 119.8 | 129.5 | 115.8 | 129.5 | 31.4 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.46 -> 3.46 |
| fts5-nosync/update/judged-text/one-small | loaded | warm | 5 | 1 | 124.4 | 126.1 | 119.9 | 126.1 | 26.4 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.46 -> 3.46 |

### Update: `fts5_comparator.py update <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 2 loaded; 1-minute load from 3.46 to 3.46 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/apply/judged-local/one-small | loaded | warm | 5 | 1 | 116.8 | 118.3 | 113.7 | 118.3 | 31.3 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.46 -> 3.46 |
| fts5-nosync/apply/judged-text/one-small | loaded | warm | 5 | 1 | 112.1 | 120.2 | 111.1 | 120.2 | 26.3 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.46 -> 3.46 |

### Update: one `apply_changes` request to `fts5_comparator.py serve --allow-write` (request time at the client, ms)

Cells in this table: 2 loaded; 1-minute load from 2.72 to 2.72 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/applyserve/judged-local/one-small | loaded | warm | 5 | 1 | 0.4 | 0.5 | 0.4 | 0.5 | 26.2 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 2.72 -> 2.72 |
| fts5-nosync/applyserve/judged-text/one-small | loaded | warm | 5 | 1 | 0.4 | 0.5 | 0.3 | 0.5 | 26.1 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 2.72 -> 2.72 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 2 loaded; 1-minute load from 3.42 to 3.46 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5-nosync/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5-nosync/build/judged-local | **total** | **7,413,760** | 100 % |
| fts5-nosync/build/judged-text | passages.sqlite | 335,872 | 100.00 % |
| fts5-nosync/build/judged-text | **total** | **335,872** | 100 % |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5-nosync/build/judged-local | 2578 | 2578 | yes | load_index | 85.2 | 366.4 |
| fts5-nosync/build/judged-text | 454 | 454 | yes | load_index | 26.1 | 114.7 |

The comparator's own two clocks inside a build (p50 ms): fts5-nosync/build/judged-local: cut 62.9, SQLite 48.7, inside the child 121.7; fts5-nosync/build/judged-text: cut 57.3, SQLite 4.5, inside the child 63.3


## fts5-tamil (a comparator: its cells carry its name)

0 baseline and 3 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 1 loaded; 1-minute load from 3.46 to 3.46 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5-tamil/build/judged-local | loaded | warm | 5 | 196.2 | 197.6 | 193.1 | 197.6 | 177 | 48.1 | 7,413,760 | 15.0 | 0.2 | 3.46 -> 3.46 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 1 loaded; 1-minute load from 3.46 to 3.46 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5-tamil/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5-tamil/build/judged-local | **total** | **7,413,760** | 100 % |

### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 2 loaded; 1-minute load from 3.34 to 3.46 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| fts5-tamil/answer/judged-local/query/search | loaded | warm | 51 | ms | 78.3 | 83.4 | 76.3 | 86.4 | 22.5 | - | 0.0 | 51 distinct requests; Tamil marks are token characters here: words whole, composed and decomposed forms differ | 3.46 -> 3.34 |
| fts5-tamil/answer/judged-local/serve-search_knowledge/search | loaded | n/a | 204 | us | 96.9 | 675.9 | 30.0 | 2033.4 | 23.7 | 23.7 | n/a (serve) | 51 distinct requests, at least 200 timed; Tamil marks are token characters here: words whole, composed and decomposed forms differ | 3.34 -> 3.34 |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5-tamil/build/judged-local | 2578 | 2578 | yes | load_index | 85.6 | 358.3 |

The comparator's own two clocks inside a build (p50 ms): fts5-tamil/build/judged-local: cut 57.9, SQLite 59.6, inside the child 119.7

