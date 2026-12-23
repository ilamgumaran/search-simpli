Labels in the cell files: quick. 366 cells on disk.

0 baseline and 0 loaded cells printed, 226 quick cells; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Process start: `searchd --help`, a call that does no work (wall ms)

Cells in this table: 1 quick; 1-minute load from 3.10 to 3.10 at the cells' starts and ends.

| cell | label | n | wall p50 | p95 | min | max | peak memory MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| start/process | quick | 30 | 2.08 | 2.28 | 1.91 | 2.95 | 1.8 | 0.0 | 3.1 -> 3.1 |

The cells of the one-process-per-request ways (`query` and `search`, in the answering table) include this cost: a reader can take its p50 off theirs.

### Build: `searchd index <folder> --out <new dir>` (wall ms)

Cells in this table: 6 quick; 1-minute load from 3.10 to 3.19 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| build/f1000 | quick | warm | 2 | 6.5 | 7.6 | 6.5 | 7.6 | 5 | 3.6 | 69,856 | 0.1 | 0.0 | 3.19 -> 3.19 |
| build/f10000 | quick | warm | 2 | 7.1 | 7.8 | 7.1 | 7.8 | 6 | 3.9 | 100,294 | 0.1 | 0.0 | 3.19 -> 3.19 |
| build/f100000 | quick | warm | 2 | 8.3 | 8.9 | 8.3 | 8.9 | 7 | 4.3 | 138,510 | 0.2 | 0.0 | 3.19 -> 3.19 |
| build/heavy | quick | warm | 2 | 1458.9 | 1489.5 | 1458.9 | 1489.5 | 1405 | 615.3 | 71,353,125 | 71.4 | 0.2 | 3.19 -> 3.1 |
| build/judged-local | quick | warm | 2 | 149.8 | 150.6 | 149.8 | 150.6 | 143 | 75.3 | 6,541,967 | 6.6 | 0.0 | 3.1 -> 3.1 |
| build/judged-text | quick | warm | 2 | 15.0 | 15.3 | 15.0 | 15.3 | 14 | 6.2 | 307,007 | 0.3 | 0.0 | 3.1 -> 3.1 |

### Update: `searchd index <folder> --out <copy of the starting index> --update` (wall ms)

Cells in this table: 29 quick; 1-minute load from 3.10 to 3.26 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| update/f10000/nothing | quick | warm | 2 | 0 | 5.7 | 5.8 | 5.7 | 5.8 | 3.3 | 100,294 | no file touched | 100,294 -> 199,760 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f10000/one-rename | quick | warm | 2 | 1 | 5.5 | 5.6 | 5.5 | 5.6 | 3.6 | 100,310 | 100,310 | 100,294 -> 199,776 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f10000/one-small | quick | warm | 2 | 1 | 5.2 | 5.4 | 5.2 | 5.4 | 3.6 | 100,363 | 100,363 | 100,294 -> 199,829 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f10000/pct-change | quick | warm | 2 | 2 | 5.6 | 5.8 | 5.6 | 5.8 | 3.6 | 100,405 | 50,202 | 100,294 -> 199,871 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f10000/pct-delete | quick | warm | 2 | 2 | 5.4 | 6.2 | 5.4 | 6.2 | 3.3 | 96,123 | 48,062 | 100,294 -> 195,589 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f10000/pct-rename | quick | warm | 2 | 2 | 5.7 | 7.6 | 5.7 | 7.6 | 3.6 | 100,326 | 50,163 | 100,294 -> 199,792 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f100000/nothing | quick | warm | 2 | 0 | 6.6 | 8.5 | 6.6 | 8.5 | 3.5 | 138,510 | no file touched | 138,510 -> 276,192 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f100000/one-rename | quick | warm | 2 | 1 | 7.1 | 7.2 | 7.1 | 7.2 | 3.7 | 138,526 | 138,526 | 138,510 -> 276,208 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f100000/one-small | quick | warm | 2 | 1 | 6.4 | 7.7 | 6.4 | 7.7 | 3.7 | 138,579 | 138,579 | 138,510 -> 276,261 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f100000/pct-change | quick | warm | 2 | 2 | 6.5 | 7.3 | 6.5 | 7.3 | 3.7 | 138,621 | 69,310 | 138,510 -> 276,303 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f100000/pct-delete | quick | warm | 2 | 2 | 6.8 | 6.9 | 6.8 | 6.9 | 3.5 | 133,952 | 66,976 | 138,510 -> 271,634 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/f100000/pct-rename | quick | warm | 2 | 2 | 6.1 | 6.2 | 6.1 | 6.2 | 3.7 | 138,542 | 69,271 | 138,510 -> 276,224 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| update/heavy/nothing | quick | warm | 2 | 0 | 199.2 | 239.0 | 199.2 | 239.0 | 198.1 | 71,353,125 | no file touched | 71,353,125 -> 142,705,168 | [1, 2] | 0.2 | none (no request file) | 3.1 -> 3.1 |
| update/heavy/one-large | quick | warm | 2 | 1 | 488.5 | 536.3 | 488.5 | 536.3 | 277.3 | 71,353,196 | 71,353,196 | 71,353,125 -> 142,705,239 | [1, 2] | 0.0 | none (no request file) | 3.1 -> 3.17 |
| update/heavy/one-rename | quick | warm | 2 | 1 | 143.2 | 148.3 | 143.2 | 148.3 | 198.4 | 71,353,141 | 71,353,141 | 71,353,125 -> 142,705,184 | [1, 2] | 0.0 | none (no request file) | 3.17 -> 3.17 |
| update/heavy/one-small | quick | warm | 2 | 1 | 191.5 | 200.8 | 191.5 | 200.8 | 198.4 | 71,353,192 | 71,353,192 | 71,353,125 -> 142,705,235 | [1, 2] | 0.4 | none (no request file) | 3.1 -> 3.1 |
| update/heavy/pct-change | quick | warm | 2 | 2 | 140.4 | 140.9 | 140.4 | 140.9 | 198.5 | 71,353,233 | 35,676,616 | 71,353,125 -> 142,705,276 | [1, 2] | 0.0 | none (no request file) | 3.17 -> 3.17 |
| update/heavy/pct-delete | quick | warm | 2 | 2 | 144.2 | 174.5 | 144.2 | 174.5 | 198.1 | 71,325,973 | 35,662,986 | 71,353,125 -> 142,678,016 | [1, 2] | 0.0 | none (no request file) | 3.17 -> 3.17 |
| update/heavy/pct-rename | quick | warm | 2 | 2 | 140.4 | 141.4 | 140.4 | 141.4 | 198.5 | 71,353,157 | 35,676,578 | 71,353,125 -> 142,705,200 | [1, 2] | 0.0 | none (no request file) | 3.17 -> 3.17 |
| update/judged-local/nothing | quick | warm | 2 | 0 | 23.3 | 23.3 | 23.3 | 23.3 | 20.6 | 6,541,967 | no file touched | 6,541,967 -> 13,082,623 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-local/one-rename | quick | warm | 2 | 1 | 21.3 | 25.3 | 21.3 | 25.3 | 20.8 | 6,541,983 | 6,541,983 | 6,541,967 -> 13,082,639 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-local/one-small | quick | warm | 2 | 1 | 23.3 | 23.9 | 23.3 | 23.9 | 20.8 | 6,542,004 | 6,542,004 | 6,541,967 -> 13,082,660 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-local/pct-change | quick | warm | 2 | 2 | 22.1 | 22.6 | 22.1 | 22.6 | 20.8 | 6,542,041 | 3,271,020 | 6,541,967 -> 13,082,697 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-local/pct-delete | quick | warm | 2 | 2 | 21.5 | 24.0 | 21.5 | 24.0 | 20.5 | 6,541,225 | 3,270,612 | 6,541,967 -> 13,081,881 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-text/nothing | quick | warm | 2 | 0 | 11.0 | 14.2 | 11.0 | 14.2 | 4.5 | 307,007 | no file touched | 307,007 -> 613,185 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-text/one-rename | quick | warm | 2 | 1 | 9.8 | 11.6 | 9.8 | 11.6 | 4.7 | 307,023 | 307,023 | 307,007 -> 613,201 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-text/one-small | quick | warm | 2 | 1 | 10.5 | 11.8 | 10.5 | 11.8 | 4.7 | 307,052 | 307,052 | 307,007 -> 613,230 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-text/pct-change | quick | warm | 2 | 3 | 9.2 | 9.4 | 9.2 | 9.4 | 4.7 | 307,128 | 102,376 | 307,007 -> 613,306 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| update/judged-text/pct-delete | quick | warm | 2 | 3 | 12.7 | 14.8 | 12.7 | 14.8 | 4.5 | 306,247 | 102,082 | 307,007 -> 612,425 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.26 |

### Update: `searchd apply <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 15 quick; 1-minute load from 3.17 to 3.48 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| apply/f10000/one-small | quick | warm | 2 | 1 | 4.3 | 5.2 | 4.3 | 5.2 | 3.5 | 100,280 | 100,280 | 100,294 -> 199,746 | [1, 2] | 0.0 | 993 | 3.17 -> 3.17 |
| apply/f10000/pct-change | quick | warm | 2 | 2 | 4.4 | 4.4 | 4.4 | 4.4 | 3.6 | 100,316 | 50,158 | 100,294 -> 199,782 | [1, 2] | 0.0 | 3477 | 3.17 -> 3.17 |
| apply/f10000/pct-delete | quick | warm | 2 | 2 | 4.0 | 4.3 | 4.0 | 4.3 | 3.3 | 96,046 | 48,023 | 100,294 -> 195,512 | [1, 2] | 0.0 | 149 | 3.17 -> 3.17 |
| apply/f100000/one-small | quick | warm | 2 | 1 | 4.1 | 4.5 | 4.1 | 4.5 | 3.6 | 138,496 | 138,496 | 138,510 -> 276,178 | [1, 2] | 0.0 | 673 | 3.17 -> 3.17 |
| apply/f100000/pct-change | quick | warm | 2 | 2 | 4.3 | 4.4 | 4.3 | 4.4 | 3.7 | 138,532 | 69,266 | 138,510 -> 276,214 | [1, 2] | 0.0 | 3769 | 3.17 -> 3.17 |
| apply/f100000/pct-delete | quick | warm | 2 | 2 | 4.1 | 4.2 | 4.1 | 4.2 | 3.4 | 133,875 | 66,938 | 138,510 -> 271,557 | [1, 2] | 0.0 | 149 | 3.17 -> 3.17 |
| apply/heavy/one-small | quick | warm | 2 | 1 | 116.0 | 126.7 | 116.0 | 126.7 | 157.8 | 71,353,109 | 71,353,109 | 71,353,125 -> 142,705,152 | [1, 2] | 0.0 | 7297 | 3.17 -> 3.17 |
| apply/heavy/pct-change | quick | warm | 2 | 2 | 116.1 | 119.0 | 116.1 | 119.0 | 158.0 | 71,353,144 | 35,676,572 | 71,353,125 -> 142,705,187 | [1, 2] | 0.0 | 20351 | 3.17 -> 3.17 |
| apply/heavy/pct-delete | quick | warm | 2 | 2 | 125.5 | 127.8 | 125.5 | 127.8 | 157.5 | 71,325,896 | 35,662,948 | 71,353,125 -> 142,677,939 | [1, 2] | 0.0 | 131 | 3.17 -> 3.17 |
| apply/judged-local/one-small | quick | warm | 2 | 1 | 17.5 | 18.0 | 17.5 | 18.0 | 17.4 | 6,541,921 | 6,541,921 | 6,541,967 -> 13,082,577 | [1, 2] | 0.0 | 268 | 3.26 -> 3.26 |
| apply/judged-local/pct-change | quick | warm | 2 | 2 | 16.5 | 16.9 | 16.5 | 16.9 | 17.5 | 6,541,952 | 3,270,976 | 6,541,967 -> 13,082,608 | [1, 2] | 0.0 | 605 | 3.26 -> 3.48 |
| apply/judged-local/pct-delete | quick | warm | 2 | 2 | 17.0 | 17.8 | 17.0 | 17.8 | 17.2 | 6,541,148 | 3,270,574 | 6,541,967 -> 13,081,804 | [1, 2] | 0.0 | 169 | 3.48 -> 3.48 |
| apply/judged-text/one-small | quick | warm | 2 | 1 | 4.7 | 4.9 | 4.7 | 4.9 | 4.5 | 306,969 | 306,969 | 307,007 -> 613,147 | [1, 2] | 0.0 | 399 | 3.26 -> 3.26 |
| apply/judged-text/pct-change | quick | warm | 2 | 3 | 5.0 | 5.8 | 5.0 | 5.8 | 4.5 | 307,033 | 102,344 | 307,007 -> 613,211 | [1, 2] | 0.0 | 591 | 3.26 -> 3.26 |
| apply/judged-text/pct-delete | quick | warm | 2 | 3 | 5.4 | 5.9 | 5.4 | 5.9 | 4.2 | 306,170 | 102,057 | 307,007 -> 612,348 | [1, 2] | 0.0 | 207 | 3.26 -> 3.26 |

### Update: one `apply_changes` request to `searchd serve --allow-write` (request time at the client, ms)

Cells in this table: 15 quick; 1-minute load from 3.17 to 3.48 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| applyserve/f10000/one-small | quick | warm | 2 | 1 | 3.3 | 3.5 | 3.3 | 3.5 | 3.9 | 100,280 | 100,280 | 100,294 -> 199,746 | [1, 2] | 0.0 | 993 | 3.17 -> 3.17 |
| applyserve/f10000/pct-change | quick | warm | 2 | 2 | 3.4 | 3.4 | 3.4 | 3.4 | 4.0 | 100,316 | 50,158 | 100,294 -> 199,782 | [1, 2] | 0.0 | 3477 | 3.17 -> 3.17 |
| applyserve/f10000/pct-delete | quick | warm | 2 | 2 | 3.1 | 3.2 | 3.1 | 3.2 | 3.7 | 96,046 | 48,023 | 100,294 -> 195,512 | [1, 2] | 0.0 | 149 | 3.17 -> 3.17 |
| applyserve/f100000/one-small | quick | warm | 2 | 1 | 3.3 | 3.4 | 3.3 | 3.4 | 4.1 | 138,496 | 138,496 | 138,510 -> 276,178 | [1, 2] | 0.0 | 673 | 3.17 -> 3.17 |
| applyserve/f100000/pct-change | quick | warm | 2 | 2 | 3.5 | 4.1 | 3.5 | 4.1 | 4.2 | 138,532 | 69,266 | 138,510 -> 276,214 | [1, 2] | 0.0 | 3769 | 3.17 -> 3.17 |
| applyserve/f100000/pct-delete | quick | warm | 2 | 2 | 3.3 | 3.3 | 3.3 | 3.3 | 3.9 | 133,875 | 66,938 | 138,510 -> 271,557 | [1, 2] | 0.0 | 149 | 3.17 -> 3.17 |
| applyserve/heavy/one-small | quick | warm | 2 | 1 | 169.5 | 201.9 | 169.5 | 201.9 | 279.6 | 71,353,109 | 71,353,109 | 71,353,125 -> 142,705,152 | [1, 2] | 0.0 | 7297 | 3.17 -> 3.17 |
| applyserve/heavy/pct-change | quick | warm | 2 | 2 | 165.9 | 173.5 | 165.9 | 173.5 | 279.8 | 71,353,144 | 35,676,572 | 71,353,125 -> 142,705,187 | [1, 2] | 0.0 | 20351 | 3.17 -> 3.17 |
| applyserve/heavy/pct-delete | quick | warm | 2 | 2 | 166.4 | 173.1 | 166.4 | 173.1 | 279.2 | 71,325,896 | 35,662,948 | 71,353,125 -> 142,677,939 | [1, 2] | 0.0 | 131 | 3.17 -> 3.17 |
| applyserve/judged-local/one-small | quick | warm | 2 | 1 | 20.7 | 21.1 | 20.7 | 21.1 | 28.7 | 6,541,921 | 6,541,921 | 6,541,967 -> 13,082,577 | [1, 2] | 0.0 | 268 | 3.48 -> 3.48 |
| applyserve/judged-local/pct-change | quick | warm | 2 | 2 | 20.8 | 21.1 | 20.8 | 21.1 | 28.7 | 6,541,952 | 3,270,976 | 6,541,967 -> 13,082,608 | [1, 2] | 0.0 | 605 | 3.48 -> 3.48 |
| applyserve/judged-local/pct-delete | quick | warm | 2 | 2 | 19.7 | 20.4 | 19.7 | 20.4 | 28.5 | 6,541,148 | 3,270,574 | 6,541,967 -> 13,081,804 | [1, 2] | 0.0 | 169 | 3.48 -> 3.48 |
| applyserve/judged-text/one-small | quick | warm | 2 | 1 | 3.8 | 4.0 | 3.8 | 4.0 | 5.1 | 306,969 | 306,969 | 307,007 -> 613,147 | [1, 2] | 0.0 | 399 | 3.48 -> 3.48 |
| applyserve/judged-text/pct-change | quick | warm | 2 | 3 | 4.1 | 4.4 | 4.1 | 4.4 | 5.1 | 307,033 | 102,344 | 307,007 -> 613,211 | [1, 2] | 0.0 | 591 | 3.48 -> 3.48 |
| applyserve/judged-text/pct-delete | quick | warm | 2 | 3 | 4.0 | 4.6 | 4.0 | 4.6 | 4.9 | 306,170 | 102,057 | 307,007 -> 612,348 | [1, 2] | 0.0 | 207 | 3.48 -> 3.48 |

### Update with `--keep-generations 1` (wall ms)

Cells in this table: 1 quick; 1-minute load from 3.17 to 3.17 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| keepgen/f10000/one-small | quick | warm | 2 | 1 | 5.1 | 5.1 | 5.1 | 5.1 | 3.6 | 100,363 | 100,363 | 100,294 -> 100,363 | [2] | 0.0 | none (no request file) | 3.17 -> 3.17 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 6 quick; 1-minute load from 3.10 to 3.19 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| build/f1000 | INDEX-STATE.json | 94 | 0.13 % |
| build/f1000 | MANIFEST | 734 | 1.05 % |
| build/f1000 | documents-1.hybseg | 39,092 | 55.96 % |
| build/f1000 | lexical-1.hyblex | 22,703 | 32.50 % |
| build/f1000 | profile-1.hybprf | 3,370 | 4.82 % |
| build/f1000 | source-1.hybsrc | 2,264 | 3.24 % |
| build/f1000 | state-1.hybstate | 1,599 | 2.29 % |
| build/f1000 | **total** | **69,856** | 100 % |
| build/f10000 | INDEX-STATE.json | 94 | 0.09 % |
| build/f10000 | MANIFEST | 734 | 0.73 % |
| build/f10000 | documents-1.hybseg | 56,313 | 56.15 % |
| build/f10000 | lexical-1.hyblex | 32,545 | 32.45 % |
| build/f10000 | profile-1.hybprf | 4,957 | 4.94 % |
| build/f10000 | source-1.hybsrc | 3,332 | 3.32 % |
| build/f10000 | state-1.hybstate | 2,319 | 2.31 % |
| build/f10000 | **total** | **100,294** | 100 % |
| build/f100000 | INDEX-STATE.json | 94 | 0.07 % |
| build/f100000 | MANIFEST | 734 | 0.53 % |
| build/f100000 | documents-1.hybseg | 78,124 | 56.40 % |
| build/f100000 | lexical-1.hyblex | 45,326 | 32.72 % |
| build/f100000 | profile-1.hybprf | 6,713 | 4.85 % |
| build/f100000 | source-1.hybsrc | 4,480 | 3.23 % |
| build/f100000 | state-1.hybstate | 3,039 | 2.19 % |
| build/f100000 | **total** | **138,510** | 100 % |
| build/heavy | INDEX-STATE.json | 94 | 0.00 % |
| build/heavy | MANIFEST | 988 | 0.00 % |
| build/heavy | documents-1.hybseg | 47,064,732 | 65.96 % |
| build/heavy | lexical-1.hyblex | 23,617,567 | 33.10 % |
| build/heavy | profile-1.hybprf | 17,851 | 0.03 % |
| build/heavy | source-1.hybsrc | 646,388 | 0.91 % |
| build/heavy | state-1.hybstate | 5,505 | 0.01 % |
| build/heavy | **total** | **71,353,125** | 100 % |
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

### Sharing between generations: after one `index --update`, how much of each new section file the old one holds by a common prefix and suffix

Cells in this table: 7 quick; 1-minute load from 3.17 to 3.17 at the cells' starts and ends.

| cell | label | new sections bytes | shared by prefix and suffix | share | byte-identical sections | files written in index dir | old generation files touched | per section (shared / size, bytes) |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| sharing/f10000/first-file | quick | 99,535 | 70,511 | 70.8 % | none | 7 | 2 | documents 54,585 / 56,336; lexical 7,964 / 32,589; profile 4,837 / 4,957; source 952 / 3,334; state 2,173 / 2,319 |
| sharing/f10000/last-file | quick | 99,539 | 337 | 0.3 % | none | 7 | 2 | documents 46 / 56,336; lexical 16 / 32,593; profile 26 / 4,957; source 200 / 3,334; state 49 / 2,319 |
| sharing/f10000/middle-file | quick | 99,535 | 35,749 | 35.9 % | none | 7 | 2 | documents 27,652 / 56,336; lexical 4,054 / 32,589; profile 2,383 / 4,957; source 567 / 3,334; state 1,093 / 2,319 |
| sharing/f10000/nothing | quick | 99,466 | 99,449 | 100.0 % | documents, lexical, profile, source | 7 | 2 | documents 56,313 / 56,313; lexical 32,545 / 32,545; profile 4,957 / 4,957; source 3,332 / 3,332; state 2,302 / 2,319 |
| sharing/f10000/one-small | quick | 99,535 | 47,858 | 48.1 % | none | 7 | 2 | documents 37,031 / 56,336; lexical 5,399 / 32,589; profile 3,268 / 4,957; source 707 / 3,334; state 1,453 / 2,319 |
| sharing/f100000/nothing | quick | 137,682 | 137,665 | 100.0 % | documents, lexical, profile, source | 7 | 2 | documents 78,124 / 78,124; lexical 45,326 / 45,326; profile 6,713 / 6,713; source 4,480 / 4,480; state 3,022 / 3,039 |
| sharing/f100000/one-small | quick | 137,751 | 65,718 | 47.7 % | none | 7 | 2 | documents 50,930 / 78,147; lexical 7,462 / 45,370; profile 4,403 / 6,713; source 966 / 4,482; state 1,957 / 3,039 |

### Growth: ten one-file updates through `searchd apply`, one after the other

Cells in this table: 1 quick; 1-minute load from 3.24 to 3.24 at the cells' starts and ends.

| cell | label | updates | index dir bytes before -> after | files before -> after | generations after | wall p50 per update (ms) | load start -> end |
| --- | --- | ---: | --- | --- | --- | ---: | --- |
| growth/f10000/ten-apply | quick | 10 | 100,294 -> 1,095,336 | 8 -> 58 | [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] | 4.3 | 3.24 -> 3.24 |

### Client floor for the `serve` cells: the harness against a stand-in server that answers at once (us)

Cells in this table: 1 quick; 1-minute load from 3.24 to 3.24 at the cells' starts and ends.

| cell | label | n | p50 | p95 | min | max | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| floor/serve | quick | 400 | 12.5 | 16.6 | 3.3 | 25.1 | 3.24 -> 3.24 |

The `serve` cells in the answering table include this floor: a reader can take its p50 off theirs.

### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 150 quick; 1-minute load from 3.15 to 3.37 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| answer/f1000/query/in-0.5-to-10pct | quick | warm | 5 | ms | 3.2 | 3.3 | 2.4 | 3.3 | 2.9 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f1000/query/in-1-file | quick | warm | 5 | ms | 2.7 | 3.4 | 2.5 | 3.4 | 2.9 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f1000/query/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f1000/query/in-no-file | quick | warm | 4 | ms | 2.6 | 3.2 | 2.4 | 3.2 | 2.9 | - | 0.0 | 2 distinct requests | 3.24 -> 3.24 |
| answer/f1000/query/in-over-10pct | quick | warm | 5 | ms | 2.5 | 4.6 | 2.3 | 4.6 | 2.9 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f1000/query/never-together | quick | warm | 6 | ms | 2.2 | 3.3 | 2.1 | 3.3 | 2.9 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f1000/query/phrase | quick | warm | 6 | ms | 2.2 | 2.3 | 2.1 | 2.3 | 2.9 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f1000/search/in-0.5-to-10pct | quick | warm | 5 | ms | 6.0 | 26.9 | 5.8 | 26.9 | 4.0 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f1000/search/in-1-file | quick | warm | 5 | ms | 5.8 | 6.4 | 5.6 | 6.4 | 4.0 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f1000/search/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f1000/search/in-no-file | quick | warm | 4 | ms | 4.7 | 4.9 | 4.6 | 4.9 | 4.0 | - | 0.0 | 2 distinct requests | 3.24 -> 3.24 |
| answer/f1000/search/in-over-10pct | quick | warm | 5 | ms | 6.0 | 6.4 | 4.4 | 6.4 | 4.0 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f1000/search/never-together | quick | warm | 6 | ms | 5.2 | 6.0 | 4.8 | 6.0 | 4.0 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f1000/search/phrase | quick | warm | 6 | ms | 5.9 | 6.3 | 5.3 | 6.3 | 4.0 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f1000/serve-find/in-0.5-to-10pct | quick | n/a | 20 | us | 17.8 | 30.9 | 11.8 | 31.8 | 3.2 | 3.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-find/in-1-file | quick | n/a | 20 | us | 8.3 | 12.3 | 7.8 | 18.0 | 3.2 | 3.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-find/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f1000/serve-find/in-no-file | quick | n/a | 20 | us | 9.0 | 20.9 | 7.2 | 24.0 | 3.1 | 3.1 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-find/in-over-10pct | quick | n/a | 20 | us | 17.1 | 27.9 | 15.3 | 29.0 | 3.2 | 3.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-find/never-together | quick | n/a | 21 | us | 7.1 | 11.2 | 6.8 | 16.3 | 3.1 | 3.1 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-find/phrase | quick | n/a | 21 | us | 10.3 | 19.4 | 8.9 | 20.9 | 3.2 | 3.2 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-scan/in-0.5-to-10pct | quick | n/a | 20 | us | 154.4 | 472.4 | 113.4 | 498.5 | 3.3 | 3.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-scan/in-1-file | quick | n/a | 20 | us | 156.1 | 169.0 | 148.3 | 181.1 | 3.3 | 3.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-scan/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f1000/serve-scan/in-no-file | quick | n/a | 20 | us | 354.2 | 379.9 | 342.5 | 398.1 | 3.3 | 3.3 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-scan/in-over-10pct | quick | n/a | 20 | us | 161.1 | 500.9 | 147.7 | 536.8 | 3.3 | 3.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-scan/never-together | quick | n/a | 21 | us | 139.0 | 142.8 | 131.3 | 156.0 | 3.3 | 3.3 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-scan/phrase | quick | n/a | 21 | us | 147.1 | 467.7 | 138.5 | 469.0 | 3.3 | 3.3 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-search_knowledge/in-0.5-to-10pct | quick | n/a | 20 | us | 12.6 | 17.8 | 10.0 | 21.0 | 3.2 | 3.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-search_knowledge/in-1-file | quick | n/a | 20 | us | 8.5 | 16.0 | 8.0 | 19.3 | 3.2 | 3.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-search_knowledge/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f1000/serve-search_knowledge/in-no-file | quick | n/a | 20 | us | 12.9 | 27.8 | 8.2 | 28.0 | 3.2 | 3.2 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-search_knowledge/in-over-10pct | quick | n/a | 20 | us | 20.2 | 32.5 | 13.7 | 40.7 | 3.2 | 3.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-search_knowledge/never-together | quick | n/a | 21 | us | 20.2 | 28.3 | 10.5 | 31.1 | 3.2 | 3.2 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f1000/serve-search_knowledge/phrase | quick | n/a | 21 | us | 31.0 | 48.8 | 19.7 | 54.9 | 3.2 | 3.2 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/query/in-0.5-to-10pct | quick | warm | 5 | ms | 2.3 | 2.3 | 2.2 | 2.3 | 3.0 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f10000/query/in-1-file | quick | warm | 5 | ms | 2.5 | 2.6 | 2.4 | 2.6 | 3.0 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f10000/query/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f10000/query/in-no-file | quick | warm | 4 | ms | 2.5 | 3.2 | 2.5 | 3.2 | 3.0 | - | 0.0 | 2 distinct requests | 3.24 -> 3.24 |
| answer/f10000/query/in-over-10pct | quick | warm | 5 | ms | 2.6 | 3.8 | 2.4 | 3.8 | 3.0 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f10000/query/never-together | quick | warm | 6 | ms | 2.5 | 3.0 | 2.4 | 3.0 | 2.9 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f10000/query/phrase | quick | warm | 6 | ms | 2.5 | 3.5 | 2.5 | 3.5 | 2.9 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f10000/search/in-0.5-to-10pct | quick | warm | 5 | ms | 5.3 | 5.4 | 5.2 | 5.4 | 4.4 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f10000/search/in-1-file | quick | warm | 5 | ms | 5.4 | 5.9 | 5.3 | 5.9 | 4.4 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f10000/search/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f10000/search/in-no-file | quick | warm | 4 | ms | 5.4 | 5.6 | 5.3 | 5.6 | 4.4 | - | 0.0 | 2 distinct requests | 3.24 -> 3.24 |
| answer/f10000/search/in-over-10pct | quick | warm | 5 | ms | 4.8 | 5.0 | 4.7 | 5.0 | 4.4 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f10000/search/never-together | quick | warm | 6 | ms | 5.5 | 7.3 | 5.1 | 7.3 | 4.4 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f10000/search/phrase | quick | warm | 6 | ms | 4.8 | 5.1 | 4.7 | 5.1 | 4.4 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f10000/serve-find/in-0.5-to-10pct | quick | n/a | 20 | us | 13.3 | 20.8 | 8.8 | 23.9 | 3.3 | 3.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-find/in-1-file | quick | n/a | 20 | us | 9.5 | 13.8 | 8.2 | 16.4 | 3.2 | 3.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-find/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f10000/serve-find/in-no-file | quick | n/a | 20 | us | 6.7 | 8.9 | 6.5 | 14.2 | 3.2 | 3.2 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-find/in-over-10pct | quick | n/a | 20 | us | 21.4 | 45.7 | 16.6 | 59.1 | 3.4 | 3.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-find/never-together | quick | n/a | 21 | us | 7.4 | 9.4 | 6.9 | 14.5 | 3.2 | 3.2 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-find/phrase | quick | n/a | 21 | us | 8.8 | 14.1 | 7.6 | 18.9 | 3.2 | 3.2 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-scan/in-0.5-to-10pct | quick | n/a | 20 | us | 207.3 | 217.6 | 202.2 | 227.9 | 3.4 | 3.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-scan/in-1-file | quick | n/a | 20 | us | 203.3 | 217.0 | 193.0 | 218.6 | 3.4 | 3.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-scan/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f10000/serve-scan/in-no-file | quick | n/a | 20 | us | 505.6 | 513.0 | 500.6 | 522.1 | 3.4 | 3.4 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-scan/in-over-10pct | quick | n/a | 20 | us | 213.4 | 224.8 | 81.2 | 226.8 | 3.4 | 3.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-scan/never-together | quick | n/a | 21 | us | 191.5 | 200.2 | 185.1 | 223.0 | 3.4 | 3.4 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-scan/phrase | quick | n/a | 21 | us | 664.3 | 677.2 | 197.5 | 679.8 | 3.4 | 3.4 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-search_knowledge/in-0.5-to-10pct | quick | n/a | 20 | us | 12.9 | 19.2 | 9.3 | 22.0 | 3.3 | 3.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-search_knowledge/in-1-file | quick | n/a | 20 | us | 9.4 | 15.2 | 8.2 | 22.2 | 3.3 | 3.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-search_knowledge/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f10000/serve-search_knowledge/in-no-file | quick | n/a | 20 | us | 7.9 | 10.5 | 7.5 | 16.3 | 3.3 | 3.3 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-search_knowledge/in-over-10pct | quick | n/a | 20 | us | 20.7 | 48.6 | 16.0 | 105.7 | 3.3 | 3.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-search_knowledge/never-together | quick | n/a | 21 | us | 10.3 | 18.0 | 9.7 | 22.1 | 3.3 | 3.3 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f10000/serve-search_knowledge/phrase | quick | n/a | 21 | us | 20.2 | 32.5 | 18.3 | 34.4 | 3.3 | 3.3 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/query/in-0.5-to-10pct | quick | warm | 5 | ms | 2.5 | 2.6 | 2.4 | 2.6 | 3.1 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f100000/query/in-1-file | quick | warm | 5 | ms | 2.7 | 2.8 | 2.6 | 2.8 | 3.1 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f100000/query/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f100000/query/in-no-file | quick | warm | 4 | ms | 2.5 | 2.9 | 2.4 | 2.9 | 3.1 | - | 0.0 | 2 distinct requests | 3.24 -> 3.24 |
| answer/f100000/query/in-over-10pct | quick | warm | 5 | ms | 2.7 | 4.1 | 2.5 | 4.1 | 3.1 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f100000/query/never-together | quick | warm | 6 | ms | 4.0 | 4.3 | 2.8 | 4.3 | 3.0 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f100000/query/phrase | quick | warm | 6 | ms | 2.5 | 2.6 | 2.3 | 2.6 | 3.0 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f100000/search/in-0.5-to-10pct | quick | warm | 5 | ms | 6.8 | 6.9 | 6.3 | 6.9 | 4.8 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f100000/search/in-1-file | quick | warm | 5 | ms | 8.6 | 9.3 | 6.3 | 9.3 | 4.8 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f100000/search/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f100000/search/in-no-file | quick | warm | 4 | ms | 6.7 | 7.9 | 6.5 | 7.9 | 4.9 | - | 0.0 | 2 distinct requests | 3.24 -> 3.24 |
| answer/f100000/search/in-over-10pct | quick | warm | 5 | ms | 6.9 | 7.5 | 6.5 | 7.5 | 4.8 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/f100000/search/never-together | quick | warm | 6 | ms | 6.2 | 7.0 | 6.2 | 7.0 | 4.8 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f100000/search/phrase | quick | warm | 6 | ms | 6.5 | 7.4 | 6.2 | 7.4 | 4.8 | - | 0.0 | 3 distinct requests | 3.24 -> 3.24 |
| answer/f100000/serve-find/in-0.5-to-10pct | quick | n/a | 20 | us | 14.7 | 22.2 | 10.0 | 34.6 | 3.4 | 3.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-find/in-1-file | quick | n/a | 20 | us | 8.6 | 12.6 | 7.9 | 17.5 | 3.3 | 3.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-find/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f100000/serve-find/in-no-file | quick | n/a | 20 | us | 7.3 | 10.0 | 6.9 | 14.2 | 3.3 | 3.3 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-find/in-over-10pct | quick | n/a | 20 | us | 28.1 | 57.8 | 19.0 | 79.1 | 3.5 | 3.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-find/never-together | quick | n/a | 21 | us | 7.5 | 10.5 | 7.1 | 15.4 | 3.3 | 3.3 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-find/phrase | quick | n/a | 21 | us | 8.9 | 11.8 | 8.3 | 16.9 | 3.3 | 3.3 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-scan/in-0.5-to-10pct | quick | n/a | 20 | us | 276.3 | 297.0 | 272.2 | 301.7 | 3.5 | 3.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-scan/in-1-file | quick | n/a | 20 | us | 274.8 | 285.0 | 261.1 | 287.2 | 3.5 | 3.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-scan/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f100000/serve-scan/in-no-file | quick | n/a | 20 | us | 688.2 | 694.6 | 683.1 | 704.8 | 3.5 | 3.5 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-scan/in-over-10pct | quick | n/a | 20 | us | 263.7 | 289.9 | 77.2 | 309.2 | 3.5 | 3.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-scan/never-together | quick | n/a | 21 | us | 882.1 | 890.5 | 260.3 | 892.0 | 3.5 | 3.5 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-scan/phrase | quick | n/a | 21 | us | 263.7 | 280.2 | 193.4 | 293.8 | 3.5 | 3.5 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-search_knowledge/in-0.5-to-10pct | quick | n/a | 20 | us | 13.2 | 18.5 | 10.0 | 20.6 | 3.4 | 3.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-search_knowledge/in-1-file | quick | n/a | 20 | us | 9.3 | 14.1 | 8.6 | 19.3 | 3.4 | 3.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-search_knowledge/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/f100000/serve-search_knowledge/in-no-file | quick | n/a | 20 | us | 14.1 | 28.0 | 9.0 | 30.8 | 3.4 | 3.4 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-search_knowledge/in-over-10pct | quick | n/a | 20 | us | 19.7 | 26.9 | 17.2 | 30.6 | 3.4 | 3.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-search_knowledge/never-together | quick | n/a | 21 | us | 11.1 | 14.6 | 9.9 | 21.8 | 3.4 | 3.4 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/f100000/serve-search_knowledge/phrase | quick | n/a | 21 | us | 20.6 | 28.8 | 17.7 | 40.8 | 3.4 | 3.4 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.24 -> 3.24 |
| answer/heavy/query/in-0.5-to-10pct | quick | warm | 5 | ms | 55.1 | 56.1 | 53.4 | 56.1 | 125.2 | - | 0.0 | 5 distinct requests | 3.24 -> 3.22 |
| answer/heavy/query/in-1-file | quick | warm | 5 | ms | 58.5 | 61.3 | 56.4 | 61.3 | 125.2 | - | 0.0 | 5 distinct requests | 3.24 -> 3.24 |
| answer/heavy/query/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.24 -> 3.24 |
| answer/heavy/query/in-no-file | quick | warm | 4 | ms | 53.7 | 56.3 | 53.2 | 56.3 | 125.2 | - | 0.0 | 2 distinct requests | 3.22 -> 3.22 |
| answer/heavy/query/in-over-10pct | quick | warm | 5 | ms | 55.6 | 56.3 | 55.2 | 56.3 | 125.2 | - | 0.0 | 5 distinct requests | 3.22 -> 3.22 |
| answer/heavy/query/never-together | quick | warm | 6 | ms | 54.9 | 58.2 | 50.8 | 58.2 | 125.2 | - | 0.0 | 3 distinct requests | 3.22 -> 3.22 |
| answer/heavy/query/phrase | quick | warm | 6 | ms | 54.5 | 57.6 | 54.0 | 57.6 | 125.4 | - | 0.0 | 3 distinct requests | 3.22 -> 3.22 |
| answer/heavy/search/in-0.5-to-10pct | quick | warm | 5 | ms | 1362.6 | 1398.4 | 1340.7 | 1398.4 | 601.5 | - | 0.0 | 5 distinct requests | 3.28 -> 3.23 |
| answer/heavy/search/in-1-file | quick | warm | 5 | ms | 1340.0 | 1360.7 | 1327.2 | 1360.7 | 601.5 | - | 0.0 | 5 distinct requests | 3.22 -> 3.28 |
| answer/heavy/search/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.28 -> 3.28 |
| answer/heavy/search/in-no-file | quick | warm | 4 | ms | 1362.3 | 1402.0 | 1344.9 | 1402.0 | 601.5 | - | 0.0 | 2 distinct requests | 3.19 -> 3.17 |
| answer/heavy/search/in-over-10pct | quick | warm | 5 | ms | 1359.3 | 1366.8 | 1349.9 | 1366.8 | 601.5 | - | 0.0 | 5 distinct requests | 3.23 -> 3.19 |
| answer/heavy/search/never-together | quick | warm | 6 | ms | 1330.9 | 1414.4 | 1328.4 | 1414.4 | 601.5 | - | 0.0 | 3 distinct requests | 3.15 -> 3.2 |
| answer/heavy/search/phrase | quick | warm | 6 | ms | 1344.9 | 1372.8 | 1327.5 | 1372.8 | 601.5 | - | 0.0 | 3 distinct requests | 3.17 -> 3.15 |
| answer/heavy/serve-find/in-0.5-to-10pct | quick | n/a | 20 | us | 57.5 | 199.5 | 13.6 | 313.0 | 125.9 | 125.9 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-find/in-1-file | quick | n/a | 20 | us | 12.5 | 769.5 | 8.7 | 1202.6 | 127.0 | 127.0 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-find/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.2 -> 3.2 |
| answer/heavy/serve-find/in-no-file | quick | n/a | 20 | us | 7.2 | 13.0 | 6.6 | 30.8 | 125.3 | 125.3 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-find/in-over-10pct | quick | n/a | 20 | us | 137.3 | 1030.0 | 72.4 | 1353.4 | 127.5 | 127.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-find/never-together | quick | n/a | 21 | us | 7.6 | 13.7 | 6.4 | 30.1 | 125.3 | 125.3 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-find/phrase | quick | n/a | 21 | us | 51.9 | 115.2 | 45.9 | 156.7 | 125.9 | 125.9 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-scan/in-0.5-to-10pct | quick | n/a | 20 | us | 34023.6 | 114173.5 | 4395.8 | 115566.0 | 136.3 | 136.3 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.35 -> 3.35 |
| answer/heavy/serve-scan/in-1-file | quick | n/a | 20 | us | 118415.0 | 441461.0 | 61543.4 | 441735.2 | 136.2 | 136.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.2 -> 3.35 |
| answer/heavy/serve-scan/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.35 -> 3.35 |
| answer/heavy/serve-scan/in-no-file | quick | n/a | 20 | us | 363444.4 | 365590.3 | 362882.8 | 365702.4 | 136.1 | 82.1 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.35 -> 3.37 |
| answer/heavy/serve-scan/in-over-10pct | quick | n/a | 20 | us | 33572.3 | 59986.0 | 4059.0 | 63536.0 | 153.2 | 153.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.35 -> 3.35 |
| answer/heavy/serve-scan/never-together | quick | n/a | 21 | us | 86022.6 | 86962.1 | 85055.0 | 87270.3 | 136.1 | 136.1 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.26 -> 3.26 |
| answer/heavy/serve-scan/phrase | quick | n/a | 21 | us | 117041.7 | 456610.7 | 93823.3 | 457310.0 | 136.1 | 136.1 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.37 -> 3.26 |
| answer/heavy/serve-search_knowledge/in-0.5-to-10pct | quick | n/a | 20 | us | 32.9 | 54.5 | 13.9 | 84.4 | 124.9 | 124.9 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-search_knowledge/in-1-file | quick | n/a | 20 | us | 11.3 | 51.0 | 9.7 | 85.5 | 124.9 | 124.9 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-search_knowledge/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.2 -> 3.2 |
| answer/heavy/serve-search_knowledge/in-no-file | quick | n/a | 20 | us | 8.5 | 13.6 | 7.1 | 24.7 | 124.9 | 124.9 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-search_knowledge/in-over-10pct | quick | n/a | 20 | us | 38.8 | 60.2 | 29.2 | 72.8 | 124.9 | 124.9 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-search_knowledge/never-together | quick | n/a | 21 | us | 34.2 | 46.1 | 31.8 | 59.6 | 124.9 | 124.9 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/heavy/serve-search_knowledge/phrase | quick | n/a | 21 | us | 86.5 | 281.1 | 73.2 | 281.6 | 124.9 | 124.9 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.2 -> 3.2 |
| answer/judged-local/query/scan | quick | warm | 6 | ms | 13.0 | 36.2 | 5.9 | 36.2 | 17.5 | - | 0.0 | 3 distinct requests | 3.26 -> 3.26 |
| answer/judged-local/query/search | quick | warm | 10 | ms | 8.7 | 9.1 | 8.5 | 9.1 | 14.5 | - | 0.0 | 10 distinct requests | 3.26 -> 3.26 |
| answer/judged-local/search/scan | quick | warm | 6 | ms | 10.7 | 33.7 | 3.0 | 33.7 | 5.8 | - | 0.0 | 3 distinct requests | 3.26 -> 3.26 |
| answer/judged-local/search/search | quick | warm | 10 | ms | 4.1 | 8.4 | 3.0 | 8.4 | 3.4 | - | 0.0 | 10 distinct requests | 3.26 -> 3.26 |
| answer/judged-local/serve-scan/scan | quick | n/a | 21 | us | 7136.9 | 29741.8 | 142.4 | 29933.8 | 17.8 | 17.8 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.26 -> 3.26 |
| answer/judged-local/serve-search_knowledge/search | quick | n/a | 20 | us | 16.0 | 25.3 | 10.3 | 32.8 | 14.4 | 14.4 | n/a (serve) | 10 distinct requests, at least 20 timed | 3.26 -> 3.26 |
| answer/judged-text/query/judged | quick | warm | 12 | ms | 2.6 | 2.8 | 2.4 | 2.8 | 3.3 | - | 0.0 | 12 distinct requests | 3.26 -> 3.26 |
| answer/judged-text/search/judged | quick | warm | 12 | ms | 11.5 | 11.9 | 11.4 | 11.9 | 6.9 | - | 0.0 | 12 distinct requests | 3.26 -> 3.26 |
| answer/judged-text/serve-find/judged | quick | n/a | 24 | us | 10.6 | 25.1 | 7.8 | 29.8 | 3.6 | 3.6 | n/a (serve) | 12 distinct requests, at least 20 timed | 3.26 -> 3.26 |
| answer/judged-text/serve-search_knowledge/judged | quick | n/a | 24 | us | 18.4 | 36.2 | 10.9 | 54.6 | 3.7 | 3.7 | n/a (serve) | 12 distinct requests, at least 20 timed | 3.26 -> 3.26 |

## fts5 (a comparator: its cells carry its name)

0 baseline and 0 loaded cells printed, 126 quick cells; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Process start: `fts5_comparator.py start`, a call that does no work (wall ms)

Cells in this table: 1 quick; 1-minute load from 2.80 to 2.80 at the cells' starts and ends.

| cell | label | n | wall p50 | p95 | min | max | peak memory MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5/start/process | quick | 30 | 80.42 | 94.36 | 73.93 | 124.13 | 22.0 | 0.0 | 2.8 -> 2.8 |

The cells of the one-process-per-request ways (`query` and `search`, in the answering table) include this cost: a reader can take its p50 off theirs.

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 6 quick; 1-minute load from 2.67 to 2.80 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5/build/f1000 | quick | warm | 2 | 125.3 | 128.5 | 125.3 | 128.5 | 121 | 26.3 | 102,400 | 0.3 | 0.0 | 2.67 -> 2.67 |
| fts5/build/f10000 | quick | warm | 2 | 126.0 | 128.2 | 126.0 | 128.2 | 122 | 26.5 | 135,168 | 0.4 | 0.0 | 2.67 -> 2.67 |
| fts5/build/f100000 | quick | warm | 2 | 128.2 | 132.7 | 128.2 | 132.7 | 124 | 26.6 | 167,936 | 0.5 | 0.0 | 2.67 -> 2.67 |
| fts5/build/heavy | quick | warm | 2 | 961.4 | 967.4 | 961.4 | 967.4 | 882 | 182.7 | 83,042,304 | 166.8 | 0.1 | 2.67 -> 2.7 |
| fts5/build/judged-local | quick | warm | 2 | 205.7 | 223.4 | 205.7 | 223.4 | 192 | 48.1 | 7,413,760 | 15.0 | 0.0 | 2.7 -> 2.8 |
| fts5/build/judged-text | quick | warm | 2 | 130.7 | 131.6 | 130.7 | 131.6 | 123 | 26.9 | 335,872 | 0.8 | 0.0 | 2.7 -> 2.7 |

### Update: `fts5_comparator.py update <copy of the starting index> --folder <folder>` (wall ms)

Cells in this table: 29 quick; 1-minute load from 2.80 to 3.32 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/update/f10000/nothing | quick | warm | 2 | 0 | 118.0 | 121.4 | 118.0 | 121.4 | 26.0 | 0 | no file touched | 135,168 -> 135,168 | [] | 0.0 | none (no request file) | 2.8 -> 2.8 |
| fts5/update/f10000/one-rename | quick | warm | 2 | 1 | 121.9 | 122.1 | 121.9 | 122.1 | 26.2 | 135,168 | 135,168 | 135,168 -> 135,168 | [] | 0.0 | none (no request file) | 2.8 -> 2.8 |
| fts5/update/f10000/one-small | quick | warm | 2 | 1 | 117.0 | 118.7 | 117.0 | 118.7 | 26.1 | 135,168 | 135,168 | 135,168 -> 135,168 | [] | 0.0 | none (no request file) | 2.8 -> 2.8 |
| fts5/update/f10000/pct-change | quick | warm | 2 | 2 | 118.8 | 125.2 | 118.8 | 125.2 | 26.2 | 139,264 | 69,632 | 135,168 -> 139,264 | [] | 0.0 | none (no request file) | 2.8 -> 2.8 |
| fts5/update/f10000/pct-delete | quick | warm | 2 | 2 | 122.1 | 125.5 | 122.1 | 125.5 | 26.1 | 135,168 | 67,584 | 135,168 -> 135,168 | [] | 0.0 | none (no request file) | 2.8 -> 2.8 |
| fts5/update/f10000/pct-rename | quick | warm | 2 | 2 | 120.8 | 121.8 | 120.8 | 121.8 | 26.2 | 139,264 | 69,632 | 135,168 -> 139,264 | [] | 0.0 | none (no request file) | 2.8 -> 2.8 |
| fts5/update/f100000/nothing | quick | warm | 2 | 0 | 114.5 | 121.8 | 114.5 | 121.8 | 26.0 | 0 | no file touched | 167,936 -> 167,936 | [] | 0.0 | none (no request file) | 2.8 -> 2.8 |
| fts5/update/f100000/one-rename | quick | warm | 2 | 1 | 123.3 | 125.9 | 123.3 | 125.9 | 26.1 | 172,032 | 172,032 | 167,936 -> 172,032 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/f100000/one-small | quick | warm | 2 | 1 | 121.2 | 121.4 | 121.2 | 121.4 | 26.1 | 172,032 | 172,032 | 167,936 -> 172,032 | [] | 0.0 | none (no request file) | 2.8 -> 2.82 |
| fts5/update/f100000/pct-change | quick | warm | 2 | 2 | 111.1 | 111.7 | 111.1 | 111.7 | 26.2 | 176,128 | 88,064 | 167,936 -> 176,128 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/f100000/pct-delete | quick | warm | 2 | 2 | 118.6 | 121.2 | 118.6 | 121.2 | 26.1 | 172,032 | 86,016 | 167,936 -> 172,032 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/f100000/pct-rename | quick | warm | 2 | 2 | 121.7 | 131.1 | 121.7 | 131.1 | 26.2 | 180,224 | 90,112 | 167,936 -> 180,224 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/heavy/nothing | quick | warm | 2 | 0 | 133.3 | 147.0 | 133.3 | 147.0 | 34.9 | 0 | no file touched | 83,042,304 -> 83,042,304 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/heavy/one-large | quick | warm | 2 | 1 | 535.9 | 572.8 | 535.9 | 572.8 | 102.1 | 90,103,808 | 90,103,808 | 83,042,304 -> 90,103,808 | [] | 0.3 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/heavy/one-rename | quick | warm | 2 | 1 | 140.8 | 142.3 | 140.8 | 142.3 | 35.1 | 83,042,304 | 83,042,304 | 83,042,304 -> 83,042,304 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/heavy/one-small | quick | warm | 2 | 1 | 133.1 | 133.3 | 133.1 | 133.3 | 35.1 | 83,042,304 | 83,042,304 | 83,042,304 -> 83,042,304 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/heavy/pct-change | quick | warm | 2 | 2 | 133.2 | 138.4 | 133.2 | 138.4 | 35.2 | 83,042,304 | 41,521,152 | 83,042,304 -> 83,042,304 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/heavy/pct-delete | quick | warm | 2 | 2 | 138.9 | 144.8 | 138.9 | 144.8 | 35.1 | 83,042,304 | 41,521,152 | 83,042,304 -> 83,042,304 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/heavy/pct-rename | quick | warm | 2 | 2 | 139.0 | 142.0 | 139.0 | 142.0 | 35.3 | 83,042,304 | 41,521,152 | 83,042,304 -> 83,042,304 | [] | 0.0 | none (no request file) | 2.82 -> 2.82 |
| fts5/update/judged-local/nothing | quick | warm | 2 | 0 | 127.3 | 130.7 | 127.3 | 130.7 | 31.3 | 0 | no file touched | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |
| fts5/update/judged-local/one-rename | quick | warm | 2 | 1 | 125.8 | 126.7 | 125.8 | 126.7 | 31.3 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |
| fts5/update/judged-local/one-small | quick | warm | 2 | 1 | 129.7 | 133.2 | 129.7 | 133.2 | 31.4 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |
| fts5/update/judged-local/pct-change | quick | warm | 2 | 2 | 130.9 | 131.9 | 130.9 | 131.9 | 31.4 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |
| fts5/update/judged-local/pct-delete | quick | warm | 2 | 2 | 129.3 | 132.6 | 129.3 | 132.6 | 31.3 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |
| fts5/update/judged-text/nothing | quick | warm | 2 | 0 | 118.4 | 125.5 | 118.4 | 125.5 | 26.2 | 0 | no file touched | 335,872 -> 335,872 | [] | 0.0 | none (no request file) | 3.18 -> 3.32 |
| fts5/update/judged-text/one-rename | quick | warm | 2 | 1 | 125.7 | 126.4 | 125.7 | 126.4 | 26.3 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |
| fts5/update/judged-text/one-small | quick | warm | 2 | 1 | 117.8 | 128.2 | 117.8 | 128.2 | 26.3 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |
| fts5/update/judged-text/pct-change | quick | warm | 2 | 3 | 117.6 | 118.9 | 117.6 | 118.9 | 26.4 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |
| fts5/update/judged-text/pct-delete | quick | warm | 2 | 3 | 125.5 | 126.7 | 125.5 | 126.7 | 26.4 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.32 -> 3.32 |

### Update: `fts5_comparator.py update <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 15 quick; 1-minute load from 2.82 to 3.32 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/apply/f10000/one-small | quick | warm | 2 | 1 | 109.8 | 111.3 | 109.8 | 111.3 | 26.1 | 135,168 | 135,168 | 135,168 -> 135,168 | [] | 0.0 | 993 | 2.82 -> 2.82 |
| fts5/apply/f10000/pct-change | quick | warm | 2 | 2 | 110.5 | 112.1 | 110.5 | 112.1 | 26.1 | 139,264 | 69,632 | 135,168 -> 139,264 | [] | 0.0 | 3477 | 2.82 -> 2.91 |
| fts5/apply/f10000/pct-delete | quick | warm | 2 | 2 | 77.4 | 77.4 | 77.4 | 77.4 | 22.3 | 135,168 | 67,584 | 135,168 -> 135,168 | [] | 0.0 | 149 | 2.91 -> 2.91 |
| fts5/apply/f100000/one-small | quick | warm | 2 | 1 | 113.6 | 114.0 | 113.6 | 114.0 | 26.2 | 172,032 | 172,032 | 167,936 -> 172,032 | [] | 0.0 | 673 | 2.91 -> 2.91 |
| fts5/apply/f100000/pct-change | quick | warm | 2 | 2 | 112.4 | 113.0 | 112.4 | 113.0 | 26.2 | 176,128 | 88,064 | 167,936 -> 176,128 | [] | 0.0 | 3769 | 2.91 -> 2.91 |
| fts5/apply/f100000/pct-delete | quick | warm | 2 | 2 | 76.9 | 77.5 | 76.9 | 77.5 | 22.5 | 172,032 | 86,016 | 167,936 -> 172,032 | [] | 0.0 | 149 | 2.91 -> 2.91 |
| fts5/apply/heavy/one-small | quick | warm | 2 | 1 | 129.7 | 145.5 | 129.7 | 145.5 | 35.0 | 83,042,304 | 83,042,304 | 83,042,304 -> 83,042,304 | [] | 0.0 | 7297 | 2.91 -> 2.91 |
| fts5/apply/heavy/pct-change | quick | warm | 2 | 2 | 124.4 | 135.0 | 124.4 | 135.0 | 35.2 | 83,042,304 | 41,521,152 | 83,042,304 -> 83,042,304 | [] | 0.0 | 20351 | 2.91 -> 2.91 |
| fts5/apply/heavy/pct-delete | quick | warm | 2 | 2 | 89.5 | 89.7 | 89.5 | 89.7 | 31.3 | 83,042,304 | 41,521,152 | 83,042,304 -> 83,042,304 | [] | 0.0 | 131 | 2.91 -> 2.91 |
| fts5/apply/judged-local/one-small | quick | warm | 2 | 1 | 121.3 | 124.9 | 121.3 | 124.9 | 31.4 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.32 -> 3.32 |
| fts5/apply/judged-local/pct-change | quick | warm | 2 | 2 | 123.6 | 124.9 | 123.6 | 124.9 | 31.3 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 605 | 3.32 -> 3.32 |
| fts5/apply/judged-local/pct-delete | quick | warm | 2 | 2 | 85.5 | 86.4 | 85.5 | 86.4 | 27.6 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 169 | 3.32 -> 3.32 |
| fts5/apply/judged-text/one-small | quick | warm | 2 | 1 | 116.9 | 122.0 | 116.9 | 122.0 | 26.2 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.32 -> 3.32 |
| fts5/apply/judged-text/pct-change | quick | warm | 2 | 3 | 121.7 | 123.4 | 121.7 | 123.4 | 26.2 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 591 | 3.32 -> 3.32 |
| fts5/apply/judged-text/pct-delete | quick | warm | 2 | 3 | 78.2 | 82.4 | 78.2 | 82.4 | 22.5 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 207 | 3.32 -> 3.32 |

### Update: one `apply_changes` request to `fts5_comparator.py serve --allow-write` (request time at the client, ms)

Cells in this table: 15 quick; 1-minute load from 2.91 to 3.32 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/applyserve/f10000/one-small | quick | warm | 2 | 1 | 1.0 | 1.0 | 1.0 | 1.0 | 26.1 | 135,168 | 135,168 | 135,168 -> 135,168 | [] | 0.0 | 993 | 2.91 -> 2.91 |
| fts5/applyserve/f10000/pct-change | quick | warm | 2 | 2 | 1.0 | 2.6 | 1.0 | 2.6 | 26.1 | 139,264 | 69,632 | 135,168 -> 139,264 | [] | 0.0 | 3477 | 2.91 -> 2.91 |
| fts5/applyserve/f10000/pct-delete | quick | warm | 2 | 2 | 0.9 | 0.9 | 0.9 | 0.9 | 26.0 | 135,168 | 67,584 | 135,168 -> 135,168 | [] | 0.0 | 149 | 2.91 -> 2.91 |
| fts5/applyserve/f100000/one-small | quick | warm | 2 | 1 | 1.1 | 2.6 | 1.1 | 2.6 | 26.1 | 172,032 | 172,032 | 167,936 -> 172,032 | [] | 0.0 | 673 | 2.91 -> 2.91 |
| fts5/applyserve/f100000/pct-change | quick | warm | 2 | 2 | 0.9 | 1.1 | 0.9 | 1.1 | 26.1 | 176,128 | 88,064 | 167,936 -> 176,128 | [] | 0.0 | 3769 | 2.91 -> 2.91 |
| fts5/applyserve/f100000/pct-delete | quick | warm | 2 | 2 | 1.0 | 1.0 | 1.0 | 1.0 | 26.1 | 172,032 | 86,016 | 167,936 -> 172,032 | [] | 0.0 | 149 | 2.91 -> 2.91 |
| fts5/applyserve/heavy/one-small | quick | warm | 2 | 1 | 3.4 | 3.5 | 3.4 | 3.5 | 26.3 | 83,042,304 | 83,042,304 | 83,042,304 -> 83,042,304 | [] | 0.0 | 7297 | 2.91 -> 2.91 |
| fts5/applyserve/heavy/pct-change | quick | warm | 2 | 2 | 3.4 | 3.5 | 3.4 | 3.5 | 26.5 | 83,042,304 | 41,521,152 | 83,042,304 -> 83,042,304 | [] | 0.0 | 20351 | 2.91 -> 2.91 |
| fts5/applyserve/heavy/pct-delete | quick | warm | 2 | 2 | 2.8 | 3.6 | 2.8 | 3.6 | 26.3 | 83,042,304 | 41,521,152 | 83,042,304 -> 83,042,304 | [] | 0.0 | 131 | 2.91 -> 2.91 |
| fts5/applyserve/judged-local/one-small | quick | warm | 2 | 1 | 1.1 | 1.3 | 1.1 | 1.3 | 26.1 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.3 -> 3.3 |
| fts5/applyserve/judged-local/pct-change | quick | warm | 2 | 2 | 1.4 | 1.5 | 1.4 | 1.5 | 26.1 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 605 | 3.3 -> 3.3 |
| fts5/applyserve/judged-local/pct-delete | quick | warm | 2 | 2 | 1.3 | 1.3 | 1.3 | 1.3 | 26.2 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 169 | 3.3 -> 3.3 |
| fts5/applyserve/judged-text/one-small | quick | warm | 2 | 1 | 1.1 | 1.4 | 1.1 | 1.4 | 26.1 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.32 -> 3.32 |
| fts5/applyserve/judged-text/pct-change | quick | warm | 2 | 3 | 0.9 | 1.0 | 0.9 | 1.0 | 26.2 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 591 | 3.32 -> 3.32 |
| fts5/applyserve/judged-text/pct-delete | quick | warm | 2 | 3 | 0.9 | 1.2 | 0.9 | 1.2 | 26.2 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 207 | 3.32 -> 3.3 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 6 quick; 1-minute load from 2.67 to 2.80 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5/build/f1000 | passages.sqlite | 102,400 | 100.00 % |
| fts5/build/f1000 | **total** | **102,400** | 100 % |
| fts5/build/f10000 | passages.sqlite | 135,168 | 100.00 % |
| fts5/build/f10000 | **total** | **135,168** | 100 % |
| fts5/build/f100000 | passages.sqlite | 167,936 | 100.00 % |
| fts5/build/f100000 | **total** | **167,936** | 100 % |
| fts5/build/heavy | passages.sqlite | 83,042,304 | 100.00 % |
| fts5/build/heavy | **total** | **83,042,304** | 100 % |
| fts5/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5/build/judged-local | **total** | **7,413,760** | 100 % |
| fts5/build/judged-text | passages.sqlite | 335,872 | 100.00 % |
| fts5/build/judged-text | **total** | **335,872** | 100 % |

### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 60 quick; 1-minute load from 2.84 to 3.18 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| fts5/answer/f1000/query/in-0.5-to-10pct | quick | warm | 5 | ms | 75.8 | 76.2 | 75.3 | 76.2 | 22.3 | - | 0.0 | 5 distinct requests | 2.91 -> 2.84 |
| fts5/answer/f1000/query/in-1-file | quick | warm | 5 | ms | 76.4 | 78.6 | 75.6 | 78.6 | 22.4 | - | 0.0 | 5 distinct requests | 2.91 -> 2.91 |
| fts5/answer/f1000/query/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 2.91 -> 2.91 |
| fts5/answer/f1000/query/in-no-file | quick | warm | 4 | ms | 75.3 | 76.1 | 75.1 | 76.1 | 22.2 | - | 0.0 | 2 distinct requests | 2.84 -> 2.84 |
| fts5/answer/f1000/query/in-over-10pct | quick | warm | 5 | ms | 75.6 | 75.8 | 75.1 | 75.8 | 22.3 | - | 0.0 | 5 distinct requests | 2.84 -> 2.84 |
| fts5/answer/f1000/query/never-together | quick | warm | 6 | ms | 75.6 | 77.9 | 75.1 | 77.9 | 22.3 | - | 0.0 | 3 distinct requests | 2.84 -> 2.84 |
| fts5/answer/f1000/query/phrase | quick | warm | 6 | ms | 75.4 | 75.9 | 75.0 | 75.9 | 22.3 | - | 0.0 | 3 distinct requests | 2.84 -> 2.84 |
| fts5/answer/f1000/serve-search_knowledge/in-0.5-to-10pct | quick | n/a | 20 | us | 39.7 | 61.7 | 33.3 | 64.5 | 22.4 | 22.4 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.84 -> 2.84 |
| fts5/answer/f1000/serve-search_knowledge/in-1-file | quick | n/a | 20 | us | 32.3 | 54.5 | 30.0 | 60.9 | 22.6 | 22.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.84 -> 2.84 |
| fts5/answer/f1000/serve-search_knowledge/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 2.84 -> 2.84 |
| fts5/answer/f1000/serve-search_knowledge/in-no-file | quick | n/a | 20 | us | 29.5 | 40.1 | 26.8 | 56.3 | 22.4 | 22.3 | n/a (serve) | 2 distinct requests, at least 20 timed | 2.84 -> 2.84 |
| fts5/answer/f1000/serve-search_knowledge/in-over-10pct | quick | n/a | 20 | us | 47.9 | 68.5 | 42.2 | 76.3 | 22.5 | 22.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.84 -> 2.84 |
| fts5/answer/f1000/serve-search_knowledge/never-together | quick | n/a | 21 | us | 38.5 | 58.0 | 36.2 | 65.2 | 22.4 | 22.4 | n/a (serve) | 3 distinct requests, at least 20 timed | 2.84 -> 2.84 |
| fts5/answer/f1000/serve-search_knowledge/phrase | quick | n/a | 21 | us | 80.2 | 99.2 | 62.6 | 123.5 | 22.6 | 22.5 | n/a (serve) | 3 distinct requests, at least 20 timed | 2.84 -> 2.84 |
| fts5/answer/f10000/query/in-0.5-to-10pct | quick | warm | 5 | ms | 76.5 | 79.2 | 75.2 | 79.2 | 22.3 | - | 0.0 | 5 distinct requests | 2.84 -> 2.84 |
| fts5/answer/f10000/query/in-1-file | quick | warm | 5 | ms | 76.2 | 77.0 | 75.3 | 77.0 | 22.3 | - | 0.0 | 5 distinct requests | 2.84 -> 2.84 |
| fts5/answer/f10000/query/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 2.84 -> 2.84 |
| fts5/answer/f10000/query/in-no-file | quick | warm | 4 | ms | 75.8 | 82.8 | 75.1 | 82.8 | 22.2 | - | 0.0 | 2 distinct requests | 2.84 -> 2.84 |
| fts5/answer/f10000/query/in-over-10pct | quick | warm | 5 | ms | 76.2 | 82.1 | 76.0 | 82.1 | 22.3 | - | 0.0 | 5 distinct requests | 2.84 -> 2.84 |
| fts5/answer/f10000/query/never-together | quick | warm | 6 | ms | 76.1 | 79.0 | 74.9 | 79.0 | 22.3 | - | 0.0 | 3 distinct requests | 2.93 -> 2.93 |
| fts5/answer/f10000/query/phrase | quick | warm | 6 | ms | 76.1 | 76.6 | 75.5 | 76.6 | 22.4 | - | 0.0 | 3 distinct requests | 2.84 -> 2.93 |
| fts5/answer/f10000/serve-search_knowledge/in-0.5-to-10pct | quick | n/a | 20 | us | 42.4 | 64.0 | 34.5 | 65.8 | 22.5 | 22.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f10000/serve-search_knowledge/in-1-file | quick | n/a | 20 | us | 32.9 | 62.3 | 30.2 | 94.0 | 22.5 | 22.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f10000/serve-search_knowledge/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 2.93 -> 2.93 |
| fts5/answer/f10000/serve-search_knowledge/in-no-file | quick | n/a | 20 | us | 28.2 | 41.8 | 26.8 | 51.9 | 22.4 | 22.4 | n/a (serve) | 2 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f10000/serve-search_knowledge/in-over-10pct | quick | n/a | 20 | us | 59.9 | 89.1 | 49.8 | 107.8 | 22.6 | 22.6 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f10000/serve-search_knowledge/never-together | quick | n/a | 21 | us | 39.6 | 54.7 | 37.8 | 69.5 | 22.4 | 22.4 | n/a (serve) | 3 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f10000/serve-search_knowledge/phrase | quick | n/a | 21 | us | 67.0 | 93.5 | 59.5 | 109.8 | 22.6 | 22.6 | n/a (serve) | 3 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f100000/query/in-0.5-to-10pct | quick | warm | 5 | ms | 75.7 | 76.4 | 75.7 | 76.4 | 22.3 | - | 0.0 | 5 distinct requests | 2.93 -> 2.93 |
| fts5/answer/f100000/query/in-1-file | quick | warm | 5 | ms | 77.2 | 78.0 | 75.5 | 78.0 | 22.3 | - | 0.0 | 5 distinct requests | 2.93 -> 2.93 |
| fts5/answer/f100000/query/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 2.93 -> 2.93 |
| fts5/answer/f100000/query/in-no-file | quick | warm | 4 | ms | 75.3 | 76.3 | 74.8 | 76.3 | 22.2 | - | 0.0 | 2 distinct requests | 2.93 -> 2.93 |
| fts5/answer/f100000/query/in-over-10pct | quick | warm | 5 | ms | 78.3 | 82.2 | 75.9 | 82.2 | 22.4 | - | 0.0 | 5 distinct requests | 2.93 -> 2.93 |
| fts5/answer/f100000/query/never-together | quick | warm | 6 | ms | 78.3 | 85.6 | 75.8 | 85.6 | 22.3 | - | 0.0 | 3 distinct requests | 2.93 -> 2.93 |
| fts5/answer/f100000/query/phrase | quick | warm | 6 | ms | 75.8 | 77.2 | 75.5 | 77.2 | 22.4 | - | 0.0 | 3 distinct requests | 2.93 -> 2.93 |
| fts5/answer/f100000/serve-search_knowledge/in-0.5-to-10pct | quick | n/a | 20 | us | 42.3 | 58.1 | 33.4 | 64.9 | 22.6 | 22.6 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f100000/serve-search_knowledge/in-1-file | quick | n/a | 20 | us | 30.7 | 49.6 | 29.1 | 60.6 | 22.5 | 22.5 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f100000/serve-search_knowledge/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 2.93 -> 2.93 |
| fts5/answer/f100000/serve-search_knowledge/in-no-file | quick | n/a | 20 | us | 28.5 | 38.5 | 27.0 | 49.3 | 22.4 | 22.4 | n/a (serve) | 2 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f100000/serve-search_knowledge/in-over-10pct | quick | n/a | 20 | us | 73.8 | 111.5 | 55.3 | 169.0 | 22.6 | 22.6 | n/a (serve) | 5 distinct requests, at least 20 timed | 2.93 -> 2.93 |
| fts5/answer/f100000/serve-search_knowledge/never-together | quick | n/a | 21 | us | 47.9 | 164.6 | 37.5 | 179.3 | 22.5 | 22.5 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.02 -> 3.02 |
| fts5/answer/f100000/serve-search_knowledge/phrase | quick | n/a | 21 | us | 96.4 | 202.5 | 62.7 | 215.1 | 22.6 | 22.6 | n/a (serve) | 3 distinct requests, at least 20 timed | 2.93 -> 3.02 |
| fts5/answer/heavy/query/in-0.5-to-10pct | quick | warm | 5 | ms | 85.7 | 95.0 | 82.6 | 95.0 | 22.7 | - | 0.5 | 5 distinct requests | 3.02 -> 3.02 |
| fts5/answer/heavy/query/in-1-file | quick | warm | 5 | ms | 84.6 | 88.3 | 76.5 | 88.3 | 22.5 | - | 0.1 | 5 distinct requests | 3.02 -> 3.02 |
| fts5/answer/heavy/query/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.02 -> 3.02 |
| fts5/answer/heavy/query/in-no-file | quick | warm | 4 | ms | 82.6 | 86.1 | 82.5 | 86.1 | 22.4 | - | 0.0 | 2 distinct requests | 3.02 -> 3.18 |
| fts5/answer/heavy/query/in-over-10pct | quick | warm | 5 | ms | 82.8 | 98.1 | 79.5 | 98.1 | 22.9 | - | 0.1 | 5 distinct requests | 3.02 -> 3.02 |
| fts5/answer/heavy/query/never-together | quick | warm | 6 | ms | 84.5 | 85.7 | 83.9 | 85.7 | 22.6 | - | 0.0 | 3 distinct requests | 3.18 -> 3.18 |
| fts5/answer/heavy/query/phrase | quick | warm | 6 | ms | 91.3 | 108.6 | 88.2 | 108.6 | 23.4 | - | 0.0 | 3 distinct requests | 3.18 -> 3.18 |
| fts5/answer/heavy/serve-search_knowledge/in-0.5-to-10pct | quick | n/a | 20 | us | 287.7 | 486.8 | 64.1 | 516.8 | 23.7 | 23.7 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.18 -> 3.18 |
| fts5/answer/heavy/serve-search_knowledge/in-1-file | quick | n/a | 20 | us | 56.7 | 551.0 | 47.8 | 695.5 | 23.3 | 23.2 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.18 -> 3.18 |
| fts5/answer/heavy/serve-search_knowledge/in-2-to-0.5pct | quick | n/a | 0 | - | - | - | - | - | - | - | - | empty band: no word of this folder is in this band | 3.18 -> 3.18 |
| fts5/answer/heavy/serve-search_knowledge/in-no-file | quick | n/a | 20 | us | 34.2 | 44.0 | 32.3 | 64.2 | 22.6 | 22.6 | n/a (serve) | 2 distinct requests, at least 20 timed | 3.18 -> 3.18 |
| fts5/answer/heavy/serve-search_knowledge/in-over-10pct | quick | n/a | 20 | us | 652.2 | 1923.3 | 208.0 | 3330.4 | 24.1 | 24.0 | n/a (serve) | 5 distinct requests, at least 20 timed | 3.18 -> 3.18 |
| fts5/answer/heavy/serve-search_knowledge/never-together | quick | n/a | 21 | us | 164.3 | 542.4 | 138.0 | 924.6 | 22.8 | 22.7 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.18 -> 3.18 |
| fts5/answer/heavy/serve-search_knowledge/phrase | quick | n/a | 21 | us | 4604.9 | 21831.7 | 3127.9 | 22313.5 | 24.1 | 24.1 | n/a (serve) | 3 distinct requests, at least 20 timed | 3.18 -> 3.18 |
| fts5/answer/judged-local/query/search | quick | warm | 10 | ms | 81.6 | 87.2 | 79.2 | 87.2 | 22.5 | - | 0.0 | 10 distinct requests; Tamil requests: `unicode61` cuts Tamil words at their marks, so a Tamil request matches fragments | 3.18 -> 3.18 |
| fts5/answer/judged-local/serve-search_knowledge/search | quick | n/a | 20 | us | 104.5 | 183.1 | 57.2 | 194.6 | 23.1 | 23.0 | n/a (serve) | 10 distinct requests, at least 20 timed; Tamil requests: `unicode61` cuts Tamil words at their marks, so a Tamil request matches fragments | 3.18 -> 3.18 |
| fts5/answer/judged-text/query/judged | quick | warm | 12 | ms | 82.5 | 86.1 | 76.0 | 86.1 | 22.3 | - | 0.0 | 12 distinct requests | 3.18 -> 3.18 |
| fts5/answer/judged-text/serve-search_knowledge/judged | quick | n/a | 24 | us | 83.2 | 344.2 | 56.3 | 344.6 | 22.8 | 22.7 | n/a (serve) | 12 distinct requests, at least 20 timed | 3.18 -> 3.18 |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5/build/f1000 | 82 | 82 | yes | load_index | 24.9 | 96.2 |
| fts5/build/f10000 | 118 | 118 | yes | load_index | 25.4 | 96.8 |
| fts5/build/f100000 | 164 | 164 | yes | load_index | 25.2 | 97.1 |
| fts5/build/heavy | 35967 | 35967 | yes | load_index | 557.0 | 2862.8 |
| fts5/build/judged-local | 2578 | 2578 | yes | load_index | 85.2 | 353.3 |
| fts5/build/judged-text | 454 | 454 | yes | load_index | 25.9 | 96.6 |

The comparator's own two clocks inside a build (p50 ms): fts5/build/f1000: cut 38.9, SQLite 2.2, inside the child 42.8; fts5/build/f10000: cut 40.3, SQLite 2.4, inside the child 44.2; fts5/build/f100000: cut 40.6, SQLite 2.9, inside the child 45.0; fts5/build/heavy: cut 253.1, SQLite 608.5, inside the child 877.8; fts5/build/judged-local: cut 62.5, SQLite 56.3, inside the child 121.4; fts5/build/judged-text: cut 48.5, SQLite 4.7, inside the child 55.4


## fts5-nosync (a comparator: its cells carry its name)

0 baseline and 0 loaded cells printed, 8 quick cells; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 2 quick; 1-minute load from 3.30 to 3.30 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5-nosync/build/judged-local | quick | warm | 2 | 190.1 | 195.7 | 190.1 | 195.7 | 182 | 48.1 | 7,413,760 | 7.5 | 0.0 | 3.3 -> 3.3 |
| fts5-nosync/build/judged-text | quick | warm | 2 | 136.2 | 139.8 | 136.2 | 139.8 | 134 | 26.8 | 335,872 | 0.4 | 0.0 | 3.3 -> 3.3 |

### Update: `fts5_comparator.py update <copy of the starting index> --folder <folder>` (wall ms)

Cells in this table: 2 quick; 1-minute load from 3.30 to 3.30 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/update/judged-local/one-small | quick | warm | 2 | 1 | 117.5 | 118.1 | 117.5 | 118.1 | 31.3 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.3 -> 3.3 |
| fts5-nosync/update/judged-text/one-small | quick | warm | 2 | 1 | 117.3 | 117.4 | 117.3 | 117.4 | 26.4 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.3 -> 3.3 |

### Update: `fts5_comparator.py update <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 2 quick; 1-minute load from 3.30 to 3.30 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/apply/judged-local/one-small | quick | warm | 2 | 1 | 114.8 | 117.6 | 114.8 | 117.6 | 31.3 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.3 -> 3.3 |
| fts5-nosync/apply/judged-text/one-small | quick | warm | 2 | 1 | 111.4 | 111.6 | 111.4 | 111.6 | 26.3 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.3 -> 3.3 |

### Update: one `apply_changes` request to `fts5_comparator.py serve --allow-write` (request time at the client, ms)

Cells in this table: 2 quick; 1-minute load from 3.30 to 3.30 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/applyserve/judged-local/one-small | quick | warm | 2 | 1 | 0.4 | 0.4 | 0.4 | 0.4 | 26.2 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.3 -> 3.3 |
| fts5-nosync/applyserve/judged-text/one-small | quick | warm | 2 | 1 | 0.4 | 0.4 | 0.4 | 0.4 | 26.2 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.3 -> 3.3 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 2 quick; 1-minute load from 3.30 to 3.30 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5-nosync/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5-nosync/build/judged-local | **total** | **7,413,760** | 100 % |
| fts5-nosync/build/judged-text | passages.sqlite | 335,872 | 100.00 % |
| fts5-nosync/build/judged-text | **total** | **335,872** | 100 % |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5-nosync/build/judged-local | 2578 | 2578 | yes | load_index | 85.4 | 371.7 |
| fts5-nosync/build/judged-text | 454 | 454 | yes | load_index | 25.8 | 108.2 |

The comparator's own two clocks inside a build (p50 ms): fts5-nosync/build/judged-local: cut 61.4, SQLite 44.5, inside the child 108.3; fts5-nosync/build/judged-text: cut 51.2, SQLite 3.7, inside the child 56.5


## fts5-tamil (a comparator: its cells carry its name)

0 baseline and 0 loaded cells printed, 3 quick cells; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 1 quick; 1-minute load from 3.30 to 3.30 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5-tamil/build/judged-local | quick | warm | 2 | 178.9 | 179.4 | 178.9 | 179.4 | 174 | 48.2 | 7,413,760 | 15.0 | 0.0 | 3.3 -> 3.3 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 1 quick; 1-minute load from 3.30 to 3.30 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5-tamil/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5-tamil/build/judged-local | **total** | **7,413,760** | 100 % |

### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 2 quick; 1-minute load from 3.19 to 3.30 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| fts5-tamil/answer/judged-local/query/search | quick | warm | 10 | ms | 77.4 | 86.7 | 76.6 | 86.7 | 22.5 | - | 0.0 | 10 distinct requests; Tamil marks are token characters here: words whole, composed and decomposed forms differ | 3.3 -> 3.19 |
| fts5-tamil/answer/judged-local/serve-search_knowledge/search | quick | n/a | 20 | us | 100.4 | 154.5 | 61.2 | 198.4 | 23.1 | 23.0 | n/a (serve) | 10 distinct requests, at least 20 timed; Tamil marks are token characters here: words whole, composed and decomposed forms differ | 3.19 -> 3.19 |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5-tamil/build/judged-local | 2578 | 2578 | yes | load_index | 85.3 | 363.4 |

The comparator's own two clocks inside a build (p50 ms): fts5-tamil/build/judged-local: cut 56.2, SQLite 41.3, inside the child 100.5


### The consumer application's shape: slices of new small files onto an index that starts empty (per slice, p50 over the runs)

Cells in this table: 3 quick; 1-minute load from 2.47 to 2.67 at the cells' starts and ends.

| cell | label | slice | files | write ms (p50) | p95 | open, ask, close ms (p50) | storage written MB (p50) | index dir bytes | peak footprint MB (lifetime high-water) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| slices/fts5 | quick | 1 | 50 | 41.37 | 44.90 | 0.00 | 0.5 | 303,104 | 25.0 | 2.67 -> 2.67 |
| slices/fts5 | quick | 2 | 50 | 2.97 | 3.11 | 0.00 | 0.6 | 540,672 | 25.3 | 2.67 -> 2.67 |
| slices/fts5 | quick | 3 | 50 | 3.25 | 3.59 | 0.00 | 0.6 | 782,336 | 25.4 | 2.67 -> 2.67 |
| slices/searchd-kept | quick | 1 | 50 | 8.42 | 14.06 | 0.00 | 0.2 | 212,521 | 21.1 | 2.47 -> 2.67 |
| slices/searchd-kept | quick | 2 | 50 | 8.79 | 9.04 | 0.00 | 0.4 | 633,961 | 22.4 | 2.47 -> 2.67 |
| slices/searchd-kept | quick | 3 | 50 | 9.55 | 9.86 | 0.00 | 0.7 | 1,266,992 | 22.8 | 2.47 -> 2.67 |
| slices/searchd-reopened | quick | 1 | 50 | 7.19 | 7.89 | 0.64 | 0.2 | 212,521 | 21.2 | 2.67 -> 2.67 |
| slices/searchd-reopened | quick | 2 | 50 | 8.46 | 8.72 | 1.08 | 0.4 | 633,961 | 21.8 | 2.67 -> 2.67 |
| slices/searchd-reopened | quick | 3 | 50 | 10.31 | 10.55 | 1.73 | 0.7 | 1,266,992 | 22.2 | 2.67 -> 2.67 |
