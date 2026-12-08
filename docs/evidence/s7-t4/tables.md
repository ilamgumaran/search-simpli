Labels in the cell files: loaded. 290 cells on disk.

0 baseline and 147 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 98 planned cells not run; 2 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Process start: `searchd --help`, a call that does no work (wall ms)

Cells in this table: 1 loaded; 1-minute load from 2.17 to 2.17 at the cells' starts and ends.

| cell | label | n | wall p50 | p95 | min | max | peak memory MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| start/process | loaded | 30 | 2.58 | 2.77 | 2.39 | 3.51 | 1.8 | 0.0 | 2.17 -> 2.17 |

The cells of the one-process-per-request ways (`query` and `search`, in the answering table) include this cost: a reader can take its p50 off theirs.

### Build: `searchd index <folder> --out <new dir>` (wall ms)

Cells in this table: 6 loaded; 1-minute load from 2.03 to 3.36 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| build/f1000 | loaded | warm | 5 | 53.4 | 53.9 | 52.4 | 53.9 | 50 | 20.8 | 1,802,165 | 1.8 | 0.0 | 2.03 -> 2.03 |
| build/f10000 | loaded | warm | 5 | 526.0 | 531.2 | 508.6 | 531.2 | 505 | 188.6 | 17,838,917 | 17.9 | 0.2 | 2.1 -> 2.17 |
| build/f100000 | loaded | NOT WARM | 5 | 9391.3 | 10940.0 | 9140.7 | 10940.0 | 6130 | 1423.3 | 166,922,903 | 166.9 | 291.2 | 3.36 -> 3.04 |
| build/heavy | loaded | warm | 5 | 3677.2 | 3784.6 | 3491.9 | 3784.6 | 3437 | 1318.5 | 160,371,595 | 160.4 | 2.0 | 3.23 -> 3.22 |
| build/judged-local | loaded | warm | 5 | 148.7 | 151.8 | 144.7 | 151.8 | 146 | 75.3 | 6,541,967 | 6.6 | 0.0 | 3.16 -> 3.07 |
| build/judged-text | loaded | warm | 5 | 14.8 | 16.1 | 14.7 | 16.1 | 13 | 6.2 | 307,007 | 0.3 | 0.0 | 3.16 -> 3.16 |

### Update: `searchd index <folder> --out <copy of the starting index> --update` (wall ms)

Cells in this table: 29 loaded; 1-minute load from 2.16 to 3.72 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| update/f10000/nothing | loaded | warm | 5 | 0 | 207.2 | 209.2 | 182.3 | 209.2 | 76.6 | 17,838,917 | no file touched | 17,838,917 -> 35,677,004 | [1, 2] | 0.3 | none (no request file) | 2.17 -> 2.16 |
| update/f10000/one-rename | loaded | warm | 5 | 1 | 202.7 | 244.1 | 198.1 | 244.1 | 77.0 | 17,838,933 | 17,838,933 | 17,838,917 -> 35,677,020 | [1, 2] | 0.0 | none (no request file) | 2.47 -> 2.47 |
| update/f10000/one-small | loaded | warm | 5 | 1 | 219.1 | 223.8 | 197.1 | 223.8 | 77.0 | 17,838,990 | 17,838,990 | 17,838,917 -> 35,677,077 | [1, 2] | 0.2 | none (no request file) | 2.16 -> 2.16 |
| update/f10000/pct-change | loaded | warm | 5 | 100 | 232.4 | 237.3 | 186.7 | 237.3 | 79.5 | 17,843,692 | 178,437 | 17,838,917 -> 35,681,779 | [1, 2] | 0.2 | none (no request file) | 2.16 -> 2.16 |
| update/f10000/pct-delete | loaded | warm | 5 | 100 | 214.0 | 219.9 | 205.8 | 219.9 | 76.0 | 17,674,713 | 176,747 | 17,838,917 -> 35,512,800 | [1, 2] | 0.3 | none (no request file) | 2.16 -> 2.47 |
| update/f10000/pct-rename | loaded | warm | 5 | 100 | 228.0 | 232.7 | 197.6 | 232.7 | 79.5 | 17,840,517 | 178,405 | 17,838,917 -> 35,678,604 | [1, 2] | 0.0 | none (no request file) | 2.47 -> 2.47 |
| update/f100000/nothing | loaded | NOT WARM | 5 | 0 | 5841.8 | 6334.8 | 2098.0 | 6334.8 | 686.6 | 166,922,903 | no file touched | 166,922,903 -> 333,844,975 | [1, 2] | 324.5 | none (no request file) | 3.72 -> 3.71 |
| update/f100000/one-rename | loaded | warm | 5 | 1 | 2569.9 | 3073.5 | 2179.9 | 3073.5 | 690.9 | 166,922,919 | 166,922,919 | 166,922,903 -> 333,844,991 | [1, 2] | 0.0 | none (no request file) | 3.15 -> 3.09 |
| update/f100000/one-small | loaded | warm | 5 | 1 | 2146.1 | 2326.8 | 2005.1 | 2326.8 | 701.2 | 166,922,971 | 166,922,971 | 166,922,903 -> 333,845,043 | [1, 2] | 0.0 | none (no request file) | 3.71 -> 3.67 |
| update/f100000/pct-change | loaded | warm | 5 | 1000 | 2203.8 | 2307.2 | 2127.2 | 2307.2 | 722.2 | 166,971,771 | 166,972 | 166,922,903 -> 333,893,843 | [1, 2] | 0.0 | none (no request file) | 3.67 -> 3.3 |
| update/f100000/pct-delete | loaded | warm | 5 | 1000 | 2014.9 | 3431.1 | 1922.8 | 3431.1 | 694.2 | 165,353,723 | 165,354 | 166,922,903 -> 332,275,795 | [1, 2] | 0.0 | none (no request file) | 3.3 -> 3.15 |
| update/f100000/pct-rename | loaded | warm | 5 | 1000 | 2174.5 | 3130.6 | 2086.4 | 3130.6 | 722.0 | 166,938,903 | 166,939 | 166,922,903 -> 333,860,975 | [1, 2] | 0.0 | none (no request file) | 3.09 -> 3.08 |
| update/heavy/nothing | loaded | warm | 5 | 0 | 595.0 | 639.8 | 513.0 | 639.8 | 470.1 | 160,371,595 | no file touched | 160,371,595 -> 320,742,085 | [1, 2] | 0.0 | none (no request file) | 3.22 -> 3.2 |
| update/heavy/one-large | loaded | warm | 5 | 1 | 899.7 | 977.2 | 877.4 | 977.2 | 550.4 | 160,371,666 | 160,371,666 | 160,371,595 -> 320,742,156 | [1, 2] | 0.0 | none (no request file) | 3.11 -> 3.26 |
| update/heavy/one-rename | loaded | warm | 5 | 1 | 556.9 | 636.9 | 548.5 | 636.9 | 471.0 | 160,371,611 | 160,371,611 | 160,371,595 -> 320,742,101 | [1, 2] | 0.0 | none (no request file) | 3.37 -> 3.37 |
| update/heavy/one-small | loaded | warm | 5 | 1 | 546.4 | 638.2 | 497.7 | 638.2 | 471.0 | 160,371,662 | 160,371,662 | 160,371,595 -> 320,742,152 | [1, 2] | 0.0 | none (no request file) | 3.2 -> 3.11 |
| update/heavy/pct-change | loaded | warm | 5 | 100 | 577.2 | 604.2 | 573.3 | 604.2 | 478.7 | 160,376,119 | 1,603,761 | 160,371,595 -> 320,746,609 | [1, 2] | 0.0 | none (no request file) | 3.26 -> 3.32 |
| update/heavy/pct-delete | loaded | warm | 5 | 100 | 563.8 | 623.8 | 541.8 | 623.8 | 468.6 | 159,477,989 | 1,594,780 | 160,371,595 -> 319,848,479 | [1, 2] | 0.0 | none (no request file) | 3.32 -> 3.37 |
| update/heavy/pct-rename | loaded | warm | 5 | 100 | 585.3 | 679.4 | 568.3 | 679.4 | 478.7 | 160,373,195 | 1,603,732 | 160,371,595 -> 320,743,685 | [1, 2] | 0.0 | none (no request file) | 3.37 -> 3.34 |
| update/judged-local/nothing | loaded | warm | 5 | 0 | 21.2 | 21.3 | 20.3 | 21.3 | 20.6 | 6,541,967 | no file touched | 6,541,967 -> 13,082,623 | [1, 2] | 0.0 | none (no request file) | 3.43 -> 3.43 |
| update/judged-local/one-rename | loaded | warm | 5 | 1 | 21.3 | 21.5 | 20.8 | 21.5 | 20.8 | 6,541,983 | 6,541,983 | 6,541,967 -> 13,082,639 | [1, 2] | 0.0 | none (no request file) | 3.43 -> 3.43 |
| update/judged-local/one-small | loaded | warm | 5 | 1 | 21.5 | 21.7 | 20.7 | 21.7 | 20.8 | 6,542,004 | 6,542,004 | 6,541,967 -> 13,082,660 | [1, 2] | 0.0 | none (no request file) | 3.43 -> 3.43 |
| update/judged-local/pct-change | loaded | warm | 5 | 2 | 21.2 | 26.3 | 20.7 | 26.3 | 20.8 | 6,542,041 | 3,271,020 | 6,541,967 -> 13,082,697 | [1, 2] | 0.0 | none (no request file) | 3.43 -> 3.43 |
| update/judged-local/pct-delete | loaded | warm | 5 | 2 | 21.0 | 21.7 | 20.3 | 21.7 | 20.5 | 6,541,225 | 3,270,612 | 6,541,967 -> 13,081,881 | [1, 2] | 0.0 | none (no request file) | 3.43 -> 3.43 |
| update/judged-text/nothing | loaded | warm | 5 | 0 | 9.4 | 9.7 | 9.3 | 9.7 | 4.5 | 307,007 | no file touched | 307,007 -> 613,185 | [1, 2] | 0.0 | none (no request file) | 3.38 -> 3.38 |
| update/judged-text/one-rename | loaded | warm | 5 | 1 | 9.5 | 9.6 | 8.4 | 9.6 | 4.7 | 307,023 | 307,023 | 307,007 -> 613,201 | [1, 2] | 0.0 | none (no request file) | 3.38 -> 3.43 |
| update/judged-text/one-small | loaded | warm | 5 | 1 | 9.4 | 9.6 | 8.7 | 9.6 | 4.7 | 307,052 | 307,052 | 307,007 -> 613,230 | [1, 2] | 0.0 | none (no request file) | 3.38 -> 3.38 |
| update/judged-text/pct-change | loaded | warm | 5 | 3 | 9.4 | 9.6 | 8.7 | 9.6 | 4.7 | 307,128 | 102,376 | 307,007 -> 613,306 | [1, 2] | 0.0 | none (no request file) | 3.38 -> 3.38 |
| update/judged-text/pct-delete | loaded | warm | 5 | 3 | 9.4 | 9.9 | 8.6 | 9.9 | 4.5 | 306,247 | 102,082 | 307,007 -> 612,425 | [1, 2] | 0.0 | none (no request file) | 3.38 -> 3.38 |

### Update: `searchd apply <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 15 loaded; 1-minute load from 2.43 to 3.65 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| apply/f10000/one-small | loaded | warm | 5 | 1 | 57.5 | 60.1 | 55.5 | 60.1 | 63.7 | 17,838,907 | 17,838,907 | 17,838,917 -> 35,676,994 | [1, 2] | 0.0 | 1849 | 2.47 -> 2.43 |
| apply/f10000/pct-change | loaded | warm | 5 | 100 | 61.9 | 73.3 | 60.5 | 73.3 | 66.5 | 17,843,015 | 178,430 | 17,838,917 -> 35,681,102 | [1, 2] | 0.0 | 129381 | 2.43 -> 2.43 |
| apply/f10000/pct-delete | loaded | warm | 5 | 100 | 54.0 | 57.1 | 52.1 | 57.1 | 62.9 | 17,674,636 | 176,746 | 17,838,917 -> 35,512,723 | [1, 2] | 0.0 | 6813 | 2.43 -> 2.43 |
| apply/f100000/one-small | loaded | warm | 5 | 1 | 647.4 | 756.7 | 495.9 | 756.7 | 575.3 | 166,922,888 | 166,922,888 | 166,922,903 -> 333,844,960 | [1, 2] | 2.1 | 1986 | 3.23 -> 3.65 |
| apply/f100000/pct-change | loaded | warm | 5 | 1000 | 555.1 | 653.0 | 551.2 | 653.0 | 598.7 | 166,965,694 | 166,966 | 166,922,903 -> 333,887,766 | [1, 2] | 0.0 | 1208629 | 3.65 -> 3.42 |
| apply/f100000/pct-delete | loaded | warm | 5 | 1000 | 544.6 | 754.6 | 511.2 | 754.6 | 570.3 | 165,353,646 | 165,354 | 166,922,903 -> 332,275,718 | [1, 2] | 0.0 | 68913 | 3.42 -> 3.38 |
| apply/heavy/one-small | loaded | warm | 5 | 1 | 348.4 | 438.2 | 328.0 | 438.2 | 375.7 | 160,371,579 | 160,371,579 | 160,371,595 -> 320,742,069 | [1, 2] | 0.0 | 7526 | 3.34 -> 3.39 |
| apply/heavy/pct-change | loaded | warm | 5 | 100 | 350.0 | 361.3 | 346.0 | 361.3 | 384.6 | 160,375,442 | 1,603,754 | 160,371,595 -> 320,745,932 | [1, 2] | 0.0 | 687060 | 3.39 -> 3.39 |
| apply/heavy/pct-delete | loaded | warm | 5 | 100 | 320.8 | 323.4 | 317.8 | 323.4 | 373.9 | 159,477,912 | 1,594,779 | 160,371,595 -> 319,848,402 | [1, 2] | 0.0 | 8520 | 3.39 -> 3.28 |
| apply/judged-local/one-small | loaded | warm | 5 | 1 | 16.8 | 16.9 | 16.6 | 16.9 | 17.4 | 6,541,921 | 6,541,921 | 6,541,967 -> 13,082,577 | [1, 2] | 0.0 | 268 | 3.43 -> 3.43 |
| apply/judged-local/pct-change | loaded | warm | 5 | 2 | 16.8 | 17.1 | 16.8 | 17.1 | 17.5 | 6,541,952 | 3,270,976 | 6,541,967 -> 13,082,608 | [1, 2] | 0.0 | 605 | 3.43 -> 3.43 |
| apply/judged-local/pct-delete | loaded | warm | 5 | 2 | 16.8 | 18.6 | 16.5 | 18.6 | 17.2 | 6,541,148 | 3,270,574 | 6,541,967 -> 13,081,804 | [1, 2] | 0.0 | 169 | 3.43 -> 3.43 |
| apply/judged-text/one-small | loaded | warm | 5 | 1 | 5.3 | 5.8 | 5.3 | 5.8 | 4.5 | 306,969 | 306,969 | 307,007 -> 613,147 | [1, 2] | 0.0 | 399 | 3.43 -> 3.43 |
| apply/judged-text/pct-change | loaded | warm | 5 | 3 | 5.4 | 5.6 | 5.3 | 5.6 | 4.5 | 307,033 | 102,344 | 307,007 -> 613,211 | [1, 2] | 0.0 | 591 | 3.43 -> 3.43 |
| apply/judged-text/pct-delete | loaded | warm | 5 | 3 | 5.6 | 5.7 | 5.5 | 5.7 | 4.2 | 306,170 | 102,057 | 307,007 -> 612,348 | [1, 2] | 0.0 | 207 | 3.43 -> 3.43 |

### Update: one `apply_changes` request to `searchd serve --allow-write` (request time at the client, ms)

Cells in this table: 30 loaded; 1-minute load from 2.43 to 3.43 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| applyserve/f10000/one-small | loaded | warm | 5 | 1 | 78.9 | 84.9 | 77.7 | 84.9 | 104.1 | 17,838,907 | 17,838,907 | 17,838,917 -> 35,676,994 | [1, 2] | 0.0 | 1849 | 2.43 -> 2.43 |
| applyserve/f10000/pct-change | loaded | warm | 5 | 100 | 83.2 | 87.2 | 82.5 | 87.2 | 107.4 | 17,843,015 | 178,430 | 17,838,917 -> 35,681,102 | [1, 2] | 0.0 | 129381 | 2.43 -> 2.43 |
| applyserve/f10000/pct-delete | loaded | warm | 5 | 100 | 77.1 | 80.8 | 76.9 | 80.8 | 103.4 | 17,674,636 | 176,746 | 17,838,917 -> 35,512,723 | [1, 2] | 0.0 | 6813 | 2.43 -> 2.43 |
| applyserve/f100000/one-small | loaded | warm | 5 | 1 | 736.5 | 825.3 | 668.2 | 825.3 | 909.5 | 166,922,888 | 166,922,888 | 166,922,903 -> 333,844,960 | [1, 2] | 1.8 | 1986 | 3.38 -> 3.14 |
| applyserve/f100000/pct-change | loaded | warm | 5 | 1000 | 744.3 | 947.8 | 730.2 | 947.8 | 938.4 | 166,965,694 | 166,966 | 166,922,903 -> 333,887,766 | [1, 2] | 0.0 | 1208629 | 3.14 -> 3.03 |
| applyserve/f100000/pct-delete | loaded | warm | 5 | 1000 | 752.2 | 1187.9 | 693.9 | 1187.9 | 905.3 | 165,353,646 | 165,354 | 166,922,903 -> 332,275,718 | [1, 2] | 0.0 | 68913 | 3.03 -> 2.74 |
| applyserve/heavy/one-small | loaded | warm | 5 | 1 | 437.1 | 485.0 | 434.6 | 485.0 | 647.1 | 160,371,579 | 160,371,579 | 160,371,595 -> 320,742,069 | [1, 2] | 0.0 | 7526 | 3.28 -> 3.28 |
| applyserve/heavy/pct-change | loaded | warm | 5 | 100 | 488.9 | 667.8 | 462.6 | 667.8 | 657.9 | 160,375,442 | 1,603,754 | 160,371,595 -> 320,745,932 | [1, 2] | 0.0 | 687060 | 3.28 -> 3.34 |
| applyserve/heavy/pct-delete | loaded | warm | 5 | 100 | 464.9 | 518.7 | 457.8 | 518.7 | 645.4 | 159,477,912 | 1,594,779 | 160,371,595 -> 319,848,402 | [1, 2] | 0.0 | 8520 | 3.34 -> 3.23 |
| applyserve/judged-local/one-small | loaded | warm | 5 | 1 | 18.3 | 21.1 | 18.2 | 21.1 | 28.7 | 6,541,921 | 6,541,921 | 6,541,967 -> 13,082,577 | [1, 2] | 0.0 | 268 | 3.43 -> 3.43 |
| applyserve/judged-local/pct-change | loaded | warm | 5 | 2 | 18.4 | 18.5 | 18.3 | 18.5 | 28.7 | 6,541,952 | 3,270,976 | 6,541,967 -> 13,082,608 | [1, 2] | 0.0 | 605 | 3.43 -> 3.43 |
| applyserve/judged-local/pct-delete | loaded | warm | 5 | 2 | 18.2 | 18.4 | 17.9 | 18.4 | 28.5 | 6,541,148 | 3,270,574 | 6,541,967 -> 13,081,804 | [1, 2] | 0.0 | 169 | 3.43 -> 3.43 |
| applyserve/judged-text/one-small | loaded | warm | 5 | 1 | 3.9 | 4.2 | 3.8 | 4.2 | 5.1 | 306,969 | 306,969 | 307,007 -> 613,147 | [1, 2] | 0.0 | 399 | 3.43 -> 3.43 |
| applyserve/judged-text/pct-change | loaded | warm | 5 | 3 | 4.0 | 4.0 | 3.9 | 4.0 | 5.1 | 307,033 | 102,344 | 307,007 -> 613,211 | [1, 2] | 0.0 | 591 | 3.43 -> 3.43 |
| applyserve/judged-text/pct-delete | loaded | warm | 5 | 3 | 4.0 | 6.5 | 3.8 | 6.5 | 4.9 | 306,170 | 102,057 | 307,007 -> 612,348 | [1, 2] | 0.0 | 207 | 3.43 -> 3.43 |
| applyserve-open/f10000/one-small | loaded | warm | 5 | 1 | 65.0 | 72.3 | 60.9 | 72.3 | 105.2 | 17,838,907 | 17,838,907 | 17,838,917 -> 35,676,994 | [1, 2] | 0.0 | 1849 | 2.58 -> 2.58 |
| applyserve-open/f10000/pct-change | loaded | warm | 5 | 100 | 68.6 | 70.2 | 67.5 | 70.2 | 108.4 | 17,843,015 | 178,430 | 17,838,917 -> 35,681,102 | [1, 2] | 0.0 | 129381 | 2.58 -> 2.58 |
| applyserve-open/f10000/pct-delete | loaded | warm | 5 | 100 | 61.0 | 66.3 | 60.8 | 66.3 | 104.5 | 17,674,636 | 176,746 | 17,838,917 -> 35,512,723 | [1, 2] | 0.0 | 6813 | 2.58 -> 2.58 |
| applyserve-open/f100000/one-small | loaded | warm | 5 | 1 | 565.3 | 664.8 | 540.4 | 664.8 | 916.8 | 166,922,888 | 166,922,888 | 166,922,903 -> 333,844,960 | [1, 2] | 0.6 | 1986 | 2.74 -> 2.51 |
| applyserve-open/f100000/pct-change | loaded | warm | 5 | 1000 | 708.4 | 1071.0 | 682.4 | 1071.0 | 945.7 | 166,965,694 | 166,966 | 166,922,903 -> 333,887,766 | [1, 2] | 0.0 | 1208629 | 2.51 -> 2.51 |
| applyserve-open/f100000/pct-delete | loaded | warm | 5 | 1000 | 611.9 | 656.6 | 588.5 | 656.6 | 912.6 | 165,353,646 | 165,354 | 166,922,903 -> 332,275,718 | [1, 2] | 0.0 | 68913 | 2.51 -> 2.61 |
| applyserve-open/heavy/one-small | loaded | warm | 5 | 1 | 510.0 | 551.8 | 400.5 | 551.8 | 648.7 | 160,371,579 | 160,371,579 | 160,371,595 -> 320,742,069 | [1, 2] | 0.7 | 7526 | 3.12 -> 3.19 |
| applyserve-open/heavy/pct-change | loaded | warm | 5 | 100 | 432.9 | 530.5 | 423.7 | 530.5 | 659.5 | 160,375,442 | 1,603,754 | 160,371,595 -> 320,745,932 | [1, 2] | 0.0 | 687060 | 3.19 -> 3.26 |
| applyserve-open/heavy/pct-delete | loaded | warm | 5 | 100 | 409.1 | 459.3 | 389.5 | 459.3 | 647.1 | 159,477,912 | 1,594,779 | 160,371,595 -> 319,848,402 | [1, 2] | 0.0 | 8520 | 3.26 -> 3.16 |
| applyserve-open/judged-local/one-small | loaded | warm | 5 | 1 | 15.8 | 17.3 | 15.8 | 17.3 | 29.1 | 6,541,921 | 6,541,921 | 6,541,967 -> 13,082,577 | [1, 2] | 0.0 | 268 | 3.43 -> 3.43 |
| applyserve-open/judged-local/pct-change | loaded | warm | 5 | 2 | 15.7 | 18.0 | 15.6 | 18.0 | 29.1 | 6,541,952 | 3,270,976 | 6,541,967 -> 13,082,608 | [1, 2] | 0.0 | 605 | 3.43 -> 3.43 |
| applyserve-open/judged-local/pct-delete | loaded | warm | 5 | 2 | 15.5 | 15.6 | 15.4 | 15.6 | 29.0 | 6,541,148 | 3,270,574 | 6,541,967 -> 13,081,804 | [1, 2] | 0.0 | 169 | 3.43 -> 3.43 |
| applyserve-open/judged-text/one-small | loaded | warm | 5 | 1 | 2.9 | 2.9 | 2.8 | 2.9 | 5.5 | 306,969 | 306,969 | 307,007 -> 613,147 | [1, 2] | 0.0 | 399 | 3.43 -> 3.43 |
| applyserve-open/judged-text/pct-change | loaded | warm | 5 | 3 | 2.9 | 3.0 | 2.9 | 3.0 | 5.5 | 307,033 | 102,344 | 307,007 -> 613,211 | [1, 2] | 0.0 | 591 | 3.43 -> 3.43 |
| applyserve-open/judged-text/pct-delete | loaded | warm | 5 | 3 | 2.8 | 2.9 | 2.8 | 2.9 | 5.3 | 306,170 | 102,057 | 307,007 -> 612,348 | [1, 2] | 0.0 | 207 | 3.43 -> 3.43 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 6 loaded; 1-minute load from 2.03 to 3.36 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| build/f1000 | INDEX-STATE.json | 94 | 0.01 % |
| build/f1000 | MANIFEST | 735 | 0.04 % |
| build/f1000 | documents-1.hybseg | 994,844 | 55.20 % |
| build/f1000 | lexical-1.hyblex | 630,453 | 34.98 % |
| build/f1000 | profile-1.hybprf | 84,264 | 4.68 % |
| build/f1000 | source-1.hybsrc | 55,616 | 3.09 % |
| build/f1000 | state-1.hybstate | 36,159 | 2.01 % |
| build/f1000 | **total** | **1,802,165** | 100 % |
| build/f10000 | INDEX-STATE.json | 94 | 0.00 % |
| build/f10000 | MANIFEST | 736 | 0.00 % |
| build/f10000 | documents-1.hybseg | 9,693,600 | 54.34 % |
| build/f10000 | lexical-1.hyblex | 6,403,513 | 35.90 % |
| build/f10000 | profile-1.hybprf | 830,752 | 4.66 % |
| build/f10000 | source-1.hybsrc | 550,063 | 3.08 % |
| build/f10000 | state-1.hybstate | 360,159 | 2.02 % |
| build/f10000 | **total** | **17,838,917** | 100 % |
| build/f100000 | INDEX-STATE.json | 94 | 0.00 % |
| build/f100000 | MANIFEST | 737 | 0.00 % |
| build/f100000 | documents-1.hybseg | 90,395,571 | 54.15 % |
| build/f100000 | lexical-1.hyblex | 59,224,524 | 35.48 % |
| build/f100000 | profile-1.hybprf | 8,300,971 | 4.97 % |
| build/f100000 | source-1.hybsrc | 5,400,847 | 3.24 % |
| build/f100000 | state-1.hybstate | 3,600,159 | 2.16 % |
| build/f100000 | **total** | **166,922,903** | 100 % |
| build/heavy | INDEX-STATE.json | 94 | 0.00 % |
| build/heavy | MANIFEST | 1,011 | 0.00 % |
| build/heavy | documents-1.hybseg | 103,830,385 | 64.74 % |
| build/heavy | lexical-1.hyblex | 52,713,827 | 32.87 % |
| build/heavy | profile-1.hybprf | 1,499,001 | 0.93 % |
| build/heavy | source-1.hybsrc | 1,967,172 | 1.23 % |
| build/heavy | state-1.hybstate | 360,105 | 0.22 % |
| build/heavy | **total** | **160,371,595** | 100 % |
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

Cells in this table: 66 loaded; 1-minute load from 2.03 to 3.38 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| answer/f1000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 5.0 | 5.2 | 4.9 | 5.3 | 7.3 | - | 0.0 | 5 distinct requests | 2.03 -> 2.03 |
| answer/f1000/query/in-1-file | loaded | warm | 20 | ms | 5.1 | 5.3 | 5.0 | 5.3 | 7.3 | - | 0.0 | 5 distinct requests | 2.03 -> 2.03 |
| answer/f1000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 5.1 | 5.2 | 4.9 | 5.2 | 7.3 | - | 0.0 | 5 distinct requests | 2.03 -> 2.03 |
| answer/f1000/query/in-no-file | loaded | warm | 20 | ms | 5.1 | 5.2 | 4.8 | 5.2 | 7.4 | - | 0.0 | 2 distinct requests | 2.03 -> 2.03 |
| answer/f1000/query/in-over-10pct | loaded | warm | 20 | ms | 5.1 | 5.2 | 4.9 | 5.3 | 7.4 | - | 0.0 | 5 distinct requests | 2.03 -> 2.03 |
| answer/f1000/query/never-together | loaded | warm | 21 | ms | 5.1 | 5.2 | 4.9 | 5.3 | 7.3 | - | 0.0 | 3 distinct requests | 2.03 -> 2.03 |
| answer/f1000/query/phrase | loaded | warm | 21 | ms | 5.2 | 5.5 | 4.8 | 5.6 | 7.3 | - | 0.0 | 3 distinct requests | 2.03 -> 2.03 |
| answer/f1000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 22.2 | 25.5 | 19.8 | 39.3 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.03 -> 2.03 |
| answer/f1000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 19.2 | 21.2 | 15.5 | 38.3 | 7.2 | 7.2 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.03 -> 2.03 |
| answer/f1000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 21.8 | 24.1 | 18.4 | 39.0 | 7.2 | 7.2 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.03 -> 2.03 |
| answer/f1000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 17.5 | 18.9 | 14.4 | 35.8 | 7.2 | 7.2 | n/a (serve) | 2 distinct requests, at least 200 timed | 2.03 -> 2.03 |
| answer/f1000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 46.6 | 51.8 | 44.5 | 69.4 | 7.3 | 7.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.03 -> 2.03 |
| answer/f1000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 20.9 | 22.5 | 17.7 | 37.4 | 7.2 | 7.2 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.03 -> 2.03 |
| answer/f1000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 27.9 | 58.0 | 25.5 | 76.0 | 7.2 | 7.2 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.03 -> 2.03 |
| answer/f10000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 26.7 | 27.1 | 26.3 | 27.3 | 47.8 | - | 0.0 | 5 distinct requests | 2.63 -> 2.63 |
| answer/f10000/query/in-1-file | loaded | warm | 20 | ms | 26.6 | 28.3 | 25.7 | 29.9 | 47.8 | - | 0.0 | 5 distinct requests | 2.43 -> 2.63 |
| answer/f10000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 26.9 | 28.6 | 26.1 | 30.4 | 47.8 | - | 0.0 | 5 distinct requests | 2.63 -> 2.63 |
| answer/f10000/query/in-no-file | loaded | warm | 20 | ms | 26.5 | 27.7 | 25.9 | 27.9 | 47.8 | - | 0.0 | 2 distinct requests | 2.63 -> 2.58 |
| answer/f10000/query/in-over-10pct | loaded | warm | 20 | ms | 27.4 | 28.1 | 27.0 | 28.1 | 48.1 | - | 0.0 | 5 distinct requests | 2.63 -> 2.63 |
| answer/f10000/query/never-together | loaded | warm | 21 | ms | 26.2 | 27.3 | 25.7 | 28.0 | 47.8 | - | 0.0 | 3 distinct requests | 2.58 -> 2.58 |
| answer/f10000/query/phrase | loaded | warm | 21 | ms | 26.4 | 27.2 | 25.9 | 27.6 | 47.8 | - | 0.0 | 3 distinct requests | 2.58 -> 2.58 |
| answer/f10000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 47.2 | 50.3 | 38.9 | 67.2 | 45.0 | 44.1 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.58 -> 2.58 |
| answer/f10000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 8.3 | 15.2 | 8.0 | 33.8 | 45.0 | 44.1 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.58 -> 2.58 |
| answer/f10000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 12.0 | 17.9 | 8.6 | 36.6 | 45.0 | 44.1 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.58 -> 2.58 |
| answer/f10000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 7.0 | 8.9 | 6.8 | 34.8 | 45.0 | 44.1 | n/a (serve) | 2 distinct requests, at least 200 timed | 2.58 -> 2.58 |
| answer/f10000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 119.2 | 125.3 | 113.0 | 146.4 | 45.0 | 44.1 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.58 -> 2.58 |
| answer/f10000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 9.9 | 13.2 | 9.2 | 33.6 | 45.0 | 44.1 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.58 -> 2.58 |
| answer/f10000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 21.5 | 124.7 | 18.7 | 150.1 | 45.0 | 44.1 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.58 -> 2.58 |
| answer/f100000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 199.0 | 207.8 | 192.9 | 210.8 | 374.4 | - | 0.0 | 5 distinct requests | 2.63 -> 2.63 |
| answer/f100000/query/in-1-file | loaded | warm | 20 | ms | 217.2 | 239.9 | 206.7 | 405.8 | 374.0 | - | 0.0 | 5 distinct requests | 3.04 -> 2.69 |
| answer/f100000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 199.5 | 206.8 | 192.8 | 207.3 | 374.0 | - | 0.0 | 5 distinct requests | 2.69 -> 2.63 |
| answer/f100000/query/in-no-file | loaded | warm | 20 | ms | 199.0 | 202.9 | 195.5 | 203.8 | 374.0 | - | 0.0 | 2 distinct requests | 2.58 -> 2.53 |
| answer/f100000/query/in-over-10pct | loaded | warm | 20 | ms | 208.3 | 212.0 | 205.4 | 217.3 | 377.3 | - | 0.0 | 5 distinct requests | 2.63 -> 2.58 |
| answer/f100000/query/never-together | loaded | warm | 21 | ms | 198.5 | 211.3 | 193.4 | 212.7 | 374.0 | - | 0.0 | 3 distinct requests | 2.65 -> 2.6 |
| answer/f100000/query/phrase | loaded | warm | 21 | ms | 211.9 | 219.5 | 207.3 | 220.4 | 377.3 | - | 0.0 | 3 distinct requests | 2.53 -> 2.65 |
| answer/f100000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 164.2 | 196.6 | 145.3 | 408.2 | 356.5 | 344.2 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.6 -> 2.6 |
| answer/f100000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 8.5 | 10.8 | 8.0 | 47.2 | 356.5 | 344.2 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.6 -> 2.6 |
| answer/f100000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 14.4 | 17.2 | 11.0 | 44.7 | 356.5 | 344.2 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.6 -> 2.6 |
| answer/f100000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 7.2 | 9.0 | 7.0 | 41.9 | 356.5 | 344.2 | n/a (serve) | 2 distinct requests, at least 200 timed | 2.6 -> 2.6 |
| answer/f100000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 785.8 | 803.3 | 766.3 | 915.8 | 356.5 | 344.2 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.6 -> 2.6 |
| answer/f100000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 9.8 | 12.6 | 9.3 | 47.3 | 356.5 | 344.2 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.6 -> 2.6 |
| answer/f100000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 852.6 | 2115.6 | 807.0 | 2379.6 | 356.5 | 344.2 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.6 -> 2.6 |
| answer/heavy/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 140.6 | 145.0 | 133.0 | 146.1 | 279.0 | - | 0.0 | 5 distinct requests | 3.27 -> 3.33 |
| answer/heavy/query/in-1-file | loaded | warm | 20 | ms | 135.5 | 138.8 | 132.1 | 140.6 | 279.1 | - | 0.0 | 5 distinct requests | 3.23 -> 3.27 |
| answer/heavy/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 139.6 | 182.2 | 133.9 | 213.6 | 279.0 | - | 0.0 | 5 distinct requests | 3.27 -> 3.27 |
| answer/heavy/query/in-no-file | loaded | warm | 20 | ms | 131.1 | 142.8 | 128.3 | 146.9 | 279.0 | - | 0.0 | 2 distinct requests | 3.33 -> 3.22 |
| answer/heavy/query/in-over-10pct | loaded | warm | 20 | ms | 130.1 | 142.3 | 128.8 | 144.6 | 279.0 | - | 0.0 | 5 distinct requests | 3.33 -> 3.33 |
| answer/heavy/query/never-together | loaded | warm | 21 | ms | 135.1 | 139.1 | 132.7 | 140.3 | 279.0 | - | 0.0 | 3 distinct requests | 3.12 -> 3.12 |
| answer/heavy/query/phrase | loaded | warm | 21 | ms | 134.9 | 140.1 | 129.0 | 155.1 | 280.0 | - | 0.0 | 3 distinct requests | 3.22 -> 3.12 |
| answer/heavy/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 34.2 | 47.6 | 24.3 | 69.8 | 277.2 | 275.6 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.12 -> 3.12 |
| answer/heavy/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 12.0 | 15.1 | 9.5 | 37.5 | 277.2 | 275.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.12 -> 3.12 |
| answer/heavy/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 14.9 | 67.0 | 9.9 | 138.9 | 277.2 | 275.7 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.12 -> 3.12 |
| answer/heavy/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 7.7 | 9.2 | 7.2 | 34.9 | 277.2 | 275.6 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.12 -> 3.12 |
| answer/heavy/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 56.8 | 112.3 | 47.0 | 237.2 | 277.2 | 275.6 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.12 -> 3.12 |
| answer/heavy/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 10.0 | 11.0 | 9.6 | 40.0 | 277.2 | 275.6 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.12 -> 3.12 |
| answer/heavy/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 380.6 | 723.2 | 68.0 | 806.8 | 277.2 | 275.8 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.12 -> 3.12 |
| answer/judged-local/query/scan | loaded | warm | 21 | ms | 5.6 | 35.0 | 4.9 | 35.2 | 14.4 | - | 0.0 | 7 distinct requests | 3.07 -> 3.07 |
| answer/judged-local/query/search | loaded | warm | 51 | ms | 9.0 | 9.3 | 8.4 | 9.6 | 14.5 | - | 0.0 | 51 distinct requests | 3.07 -> 3.07 |
| answer/judged-local/search/scan | loaded | warm | 21 | ms | 3.8 | 33.7 | 3.4 | 33.8 | 2.7 | - | 0.0 | 7 distinct requests | 3.38 -> 3.38 |
| answer/judged-local/search/search | loaded | warm | 51 | ms | 134.9 | 142.7 | 2.9 | 162.0 | 75.1 | - | 0.0 | 51 distinct requests | 3.07 -> 3.38 |
| answer/judged-local/serve-scan/scan | loaded | n/a | 105 | us | 123.8 | 28999.0 | 48.2 | 29082.8 | 17.9 | 17.9 | n/a (serve) | 7 distinct requests, at least 100 timed | 3.38 -> 3.38 |
| answer/judged-local/serve-search_knowledge/search | loaded | n/a | 204 | us | 18.5 | 47.4 | 9.5 | 89.6 | 14.5 | 14.5 | n/a (serve) | 51 distinct requests, at least 200 timed | 3.38 -> 3.38 |
| answer/judged-text/query/judged | loaded | warm | 181 | ms | 2.6 | 3.5 | 2.3 | 4.3 | 3.4 | - | 0.0 | 181 distinct requests | 3.07 -> 3.07 |
| answer/judged-text/search/judged | loaded | warm | 181 | ms | 11.9 | 13.7 | 11.1 | 16.5 | 6.9 | - | 0.0 | 181 distinct requests | 3.07 -> 3.07 |
| answer/judged-text/serve-find/judged | loaded | n/a | 362 | us | 7.1 | 14.0 | 6.0 | 178.5 | 3.8 | 3.8 | n/a (serve) | 181 distinct requests, at least 200 timed | 3.07 -> 3.07 |
| answer/judged-text/serve-search_knowledge/judged | loaded | n/a | 362 | us | 21.6 | 41.9 | 9.4 | 50.3 | 3.8 | 3.8 | n/a (serve) | 181 distinct requests, at least 200 timed | 3.07 -> 3.07 |

## fts5 (a comparator: its cells carry its name)

0 baseline and 127 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 2 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Process start: `fts5_comparator.py start`, a call that does no work (wall ms)

Cells in this table: 2 loaded; 1-minute load from 2.56 to 3.10 at the cells' starts and ends.

| cell | label | n | wall p50 | p95 | min | max | peak memory MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5/start/process | loaded | 30 | 75.06 | 81.78 | 73.06 | 82.05 | 21.9 | 0.0 | 3.1 -> 3.1 |
| fts5/start/splitter | loaded | 30 | 112.63 | 118.96 | 107.19 | 120.00 | 25.4 | 0.0 | 2.56 -> 2.6 |

The cells of the one-process-per-request ways (`query` and `search`, in the answering table) include this cost: a reader can take its p50 off theirs.

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 6 loaded; 1-minute load from 2.03 to 3.43 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5/build/f1000 | loaded | NOT WARM | 5 | 188.8 | 192.1 | 185.4 | 192.1 | 176 | 30.9 | 1,974,272 | 4.1 | 0.1 | 2.03 -> 2.03 |
| fts5/build/f10000 | loaded | warm | 5 | 1042.6 | 1099.0 | 1012.2 | 1099.0 | 1018 | 43.6 | 19,845,120 | 57.0 | 0.0 | 2.58 -> 3.1 |
| fts5/build/f100000 | loaded | NOT WARM | 5 | 15040.7 | 15317.5 | 13902.4 | 15317.5 | 10086 | 95.7 | 176,881,664 | 878.3 | 417.8 | 2.66 -> 3.32 |
| fts5/build/heavy | loaded | warm | 5 | 3025.9 | 3186.9 | 3010.0 | 3186.9 | 2987 | 192.5 | 177,614,848 | 473.8 | 0.0 | 3.16 -> 3.1 |
| fts5/build/judged-local | loaded | warm | 5 | 174.9 | 176.0 | 173.9 | 176.0 | 170 | 48.2 | 7,413,760 | 15.0 | 0.0 | 3.43 -> 3.32 |
| fts5/build/judged-text | loaded | warm | 5 | 128.4 | 136.5 | 128.0 | 136.5 | 125 | 27.0 | 335,872 | 0.8 | 0.0 | 3.43 -> 3.43 |

### Update: `fts5_comparator.py update <copy of the starting index> --folder <folder>` (wall ms)

Cells in this table: 29 loaded; 1-minute load from 2.82 to 3.37 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/update/f10000/nothing | loaded | warm | 5 | 0 | 261.4 | 270.3 | 246.4 | 270.3 | 37.8 | 0 | no file touched | 19,845,120 -> 19,845,120 | [] | 0.0 | none (no request file) | 3.1 -> 3.25 |
| fts5/update/f10000/one-rename | loaded | warm | 5 | 1 | 258.3 | 273.8 | 255.4 | 273.8 | 38.4 | 19,845,120 | 19,845,120 | 19,845,120 -> 19,845,120 | [] | 0.0 | none (no request file) | 3.15 -> 3.15 |
| fts5/update/f10000/one-small | loaded | warm | 5 | 1 | 253.7 | 271.2 | 249.0 | 271.2 | 38.1 | 19,845,120 | 19,845,120 | 19,845,120 -> 19,845,120 | [] | 0.0 | none (no request file) | 3.25 -> 3.25 |
| fts5/update/f10000/pct-change | loaded | warm | 5 | 100 | 284.1 | 318.7 | 277.1 | 318.7 | 38.9 | 20,164,608 | 201,646 | 19,845,120 -> 20,164,608 | [] | 0.0 | none (no request file) | 3.25 -> 3.25 |
| fts5/update/f10000/pct-delete | loaded | warm | 5 | 100 | 277.5 | 289.0 | 269.5 | 289.0 | 38.6 | 20,078,592 | 200,786 | 19,845,120 -> 20,078,592 | [] | 0.0 | none (no request file) | 3.25 -> 3.15 |
| fts5/update/f10000/pct-rename | loaded | warm | 5 | 100 | 297.9 | 308.1 | 293.6 | 308.1 | 40.3 | 20,320,256 | 203,203 | 19,845,120 -> 20,320,256 | [] | 0.0 | none (no request file) | 3.15 -> 3.06 |
| fts5/update/f100000/nothing | loaded | warm | 5 | 0 | 1512.0 | 1606.0 | 1489.4 | 1606.0 | 134.3 | 0 | no file touched | 176,881,664 -> 176,881,664 | [] | 0.0 | none (no request file) | 3.08 -> 3.28 |
| fts5/update/f100000/one-rename | loaded | warm | 5 | 1 | 1493.8 | 1534.9 | 1456.6 | 1534.9 | 134.4 | 176,881,664 | 176,881,664 | 176,881,664 -> 176,881,664 | [] | 0.0 | none (no request file) | 2.86 -> 3.08 |
| fts5/update/f100000/one-small | loaded | warm | 5 | 1 | 1556.8 | 1733.8 | 1518.4 | 1733.8 | 134.5 | 176,881,664 | 176,881,664 | 176,881,664 -> 176,881,664 | [] | 0.0 | none (no request file) | 3.28 -> 3.14 |
| fts5/update/f100000/pct-change | loaded | warm | 5 | 1000 | 1893.9 | 1961.9 | 1866.1 | 1961.9 | 159.7 | 178,257,920 | 178,258 | 176,881,664 -> 178,257,920 | [] | 0.7 | none (no request file) | 3.14 -> 2.82 |
| fts5/update/f100000/pct-delete | loaded | warm | 5 | 1000 | 1776.3 | 1821.8 | 1760.8 | 1821.8 | 133.7 | 177,979,392 | 177,979 | 176,881,664 -> 177,979,392 | [] | 0.0 | none (no request file) | 2.82 -> 2.86 |
| fts5/update/f100000/pct-rename | loaded | warm | 5 | 1000 | 1993.9 | 2247.3 | 1906.4 | 2247.3 | 141.6 | 179,494,912 | 179,495 | 176,881,664 -> 179,494,912 | [] | 0.1 | none (no request file) | 3.08 -> 3.18 |
| fts5/update/heavy/nothing | loaded | warm | 5 | 0 | 313.7 | 318.6 | 310.3 | 318.6 | 39.5 | 0 | no file touched | 177,614,848 -> 177,614,848 | [] | 0.0 | none (no request file) | 3.1 -> 3.25 |
| fts5/update/heavy/one-large | loaded | warm | 5 | 1 | 685.0 | 729.3 | 653.0 | 729.3 | 111.8 | 188,039,168 | 188,039,168 | 177,614,848 -> 188,039,168 | [] | 0.0 | none (no request file) | 3.25 -> 3.23 |
| fts5/update/heavy/one-rename | loaded | warm | 5 | 1 | 310.7 | 315.2 | 309.0 | 315.2 | 40.1 | 177,614,848 | 177,614,848 | 177,614,848 -> 177,614,848 | [] | 0.0 | none (no request file) | 3.37 -> 3.26 |
| fts5/update/heavy/one-small | loaded | warm | 5 | 1 | 316.9 | 322.1 | 314.4 | 322.1 | 39.8 | 177,614,848 | 177,614,848 | 177,614,848 -> 177,614,848 | [] | 0.0 | none (no request file) | 3.25 -> 3.25 |
| fts5/update/heavy/pct-change | loaded | warm | 5 | 100 | 432.4 | 679.5 | 408.5 | 679.5 | 44.6 | 177,729,536 | 1,777,295 | 177,614,848 -> 177,729,536 | [] | 0.1 | none (no request file) | 3.23 -> 3.37 |
| fts5/update/heavy/pct-delete | loaded | warm | 5 | 100 | 402.1 | 405.5 | 387.4 | 405.5 | 42.4 | 177,614,848 | 1,776,148 | 177,614,848 -> 177,614,848 | [] | 0.0 | none (no request file) | 3.37 -> 3.37 |
| fts5/update/heavy/pct-rename | loaded | warm | 5 | 100 | 412.3 | 416.9 | 404.7 | 416.9 | 46.0 | 178,331,648 | 1,783,316 | 177,614,848 -> 178,331,648 | [] | 0.0 | none (no request file) | 3.26 -> 3.26 |
| fts5/update/judged-local/nothing | loaded | warm | 5 | 0 | 117.3 | 120.6 | 115.5 | 120.6 | 31.3 | 0 | no file touched | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.18 -> 3.18 |
| fts5/update/judged-local/one-rename | loaded | warm | 5 | 1 | 123.0 | 131.6 | 115.9 | 131.6 | 31.4 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.18 -> 3.08 |
| fts5/update/judged-local/one-small | loaded | warm | 5 | 1 | 117.1 | 121.1 | 116.2 | 121.1 | 31.5 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.18 -> 3.18 |
| fts5/update/judged-local/pct-change | loaded | warm | 5 | 2 | 117.8 | 119.2 | 117.0 | 119.2 | 31.4 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.18 -> 3.18 |
| fts5/update/judged-local/pct-delete | loaded | warm | 5 | 2 | 116.4 | 117.6 | 116.3 | 117.6 | 31.4 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.18 -> 3.18 |
| fts5/update/judged-text/nothing | loaded | warm | 5 | 0 | 119.5 | 131.6 | 115.9 | 131.6 | 26.2 | 0 | no file touched | 335,872 -> 335,872 | [] | 0.0 | none (no request file) | 3.1 -> 3.1 |
| fts5/update/judged-text/one-rename | loaded | warm | 5 | 1 | 116.5 | 118.8 | 115.9 | 118.8 | 26.4 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.18 -> 3.18 |
| fts5/update/judged-text/one-small | loaded | warm | 5 | 1 | 116.0 | 116.4 | 115.5 | 116.4 | 26.4 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.1 -> 3.18 |
| fts5/update/judged-text/pct-change | loaded | warm | 5 | 3 | 117.2 | 123.8 | 116.3 | 123.8 | 26.4 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.18 -> 3.18 |
| fts5/update/judged-text/pct-delete | loaded | warm | 5 | 3 | 117.1 | 120.3 | 114.9 | 120.3 | 26.3 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.18 -> 3.18 |

### Update: `fts5_comparator.py update <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 15 loaded; 1-minute load from 2.48 to 3.26 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/apply/f10000/one-small | loaded | warm | 5 | 1 | 116.2 | 124.6 | 114.9 | 124.6 | 35.0 | 19,845,120 | 19,845,120 | 19,845,120 -> 19,845,120 | [] | 0.0 | 1849 | 3.06 -> 3.06 |
| fts5/apply/f10000/pct-change | loaded | warm | 5 | 100 | 144.3 | 157.6 | 138.1 | 157.6 | 35.5 | 20,164,608 | 201,646 | 19,845,120 -> 20,164,608 | [] | 0.0 | 129381 | 3.06 -> 3.06 |
| fts5/apply/f10000/pct-delete | loaded | warm | 5 | 100 | 104.6 | 109.7 | 103.2 | 109.7 | 31.6 | 20,078,592 | 200,786 | 19,845,120 -> 20,078,592 | [] | 0.0 | 6813 | 3.06 -> 3.06 |
| fts5/apply/f100000/one-small | loaded | warm | 5 | 1 | 142.4 | 187.4 | 141.3 | 187.4 | 35.0 | 176,881,664 | 176,881,664 | 176,881,664 -> 176,881,664 | [] | 0.0 | 1986 | 2.61 -> 2.48 |
| fts5/apply/f100000/pct-change | loaded | warm | 5 | 1000 | 564.9 | 995.7 | 478.8 | 995.7 | 60.3 | 178,257,920 | 178,258 | 176,881,664 -> 178,257,920 | [] | 0.0 | 1208629 | 2.48 -> 2.58 |
| fts5/apply/f100000/pct-delete | loaded | warm | 5 | 1000 | 450.5 | 465.3 | 432.1 | 465.3 | 52.2 | 177,979,392 | 177,979 | 176,881,664 -> 177,979,392 | [] | 0.0 | 68913 | 2.58 -> 2.75 |
| fts5/apply/heavy/one-small | loaded | warm | 5 | 1 | 143.2 | 144.5 | 142.7 | 144.5 | 35.1 | 177,614,848 | 177,614,848 | 177,614,848 -> 177,614,848 | [] | 0.0 | 7526 | 3.26 -> 3.26 |
| fts5/apply/heavy/pct-change | loaded | warm | 5 | 100 | 233.9 | 235.4 | 232.7 | 235.4 | 37.4 | 177,729,536 | 1,777,295 | 177,614,848 -> 177,729,536 | [] | 0.0 | 687060 | 3.26 -> 3.24 |
| fts5/apply/heavy/pct-delete | loaded | warm | 5 | 100 | 178.1 | 183.1 | 174.9 | 183.1 | 31.9 | 177,614,848 | 1,776,148 | 177,614,848 -> 177,614,848 | [] | 0.0 | 8520 | 3.24 -> 3.24 |
| fts5/apply/judged-local/one-small | loaded | warm | 5 | 1 | 120.9 | 124.7 | 119.9 | 124.7 | 31.3 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.08 -> 3.08 |
| fts5/apply/judged-local/pct-change | loaded | warm | 5 | 2 | 119.3 | 124.6 | 118.7 | 124.6 | 31.3 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 605 | 3.08 -> 3.08 |
| fts5/apply/judged-local/pct-delete | loaded | warm | 5 | 2 | 82.8 | 85.7 | 77.8 | 85.7 | 27.7 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 169 | 3.08 -> 3.08 |
| fts5/apply/judged-text/one-small | loaded | warm | 5 | 1 | 126.5 | 194.5 | 123.6 | 194.5 | 26.3 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.08 -> 3.08 |
| fts5/apply/judged-text/pct-change | loaded | warm | 5 | 3 | 125.2 | 140.5 | 119.0 | 140.5 | 26.3 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 591 | 3.08 -> 3.08 |
| fts5/apply/judged-text/pct-delete | loaded | warm | 5 | 3 | 84.8 | 86.8 | 84.3 | 86.8 | 22.6 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 207 | 3.08 -> 3.08 |

### Update: one `apply_changes` request to `fts5_comparator.py serve --allow-write` (request time at the client, ms)

Cells in this table: 15 loaded; 1-minute load from 2.57 to 3.30 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5/applyserve/f10000/one-small | loaded | warm | 5 | 1 | 1.5 | 1.6 | 1.2 | 1.6 | 26.2 | 19,845,120 | 19,845,120 | 19,845,120 -> 19,845,120 | [] | 0.0 | 1849 | 3.06 -> 3.06 |
| fts5/applyserve/f10000/pct-change | loaded | warm | 5 | 100 | 24.2 | 25.2 | 23.8 | 25.2 | 30.0 | 20,164,608 | 201,646 | 19,845,120 -> 20,164,608 | [] | 0.0 | 129381 | 3.06 -> 3.06 |
| fts5/applyserve/f10000/pct-delete | loaded | warm | 5 | 100 | 22.5 | 23.0 | 22.1 | 23.0 | 29.5 | 20,078,592 | 200,786 | 19,845,120 -> 20,078,592 | [] | 0.0 | 6813 | 3.06 -> 3.06 |
| fts5/applyserve/f100000/one-small | loaded | warm | 5 | 1 | 2.4 | 4.1 | 2.2 | 4.1 | 26.3 | 176,881,664 | 176,881,664 | 176,881,664 -> 176,881,664 | [] | 0.0 | 1986 | 2.75 -> 2.74 |
| fts5/applyserve/f100000/pct-change | loaded | warm | 5 | 1000 | 352.4 | 382.9 | 345.3 | 382.9 | 61.5 | 178,257,920 | 178,258 | 176,881,664 -> 178,257,920 | [] | 0.0 | 1208629 | 2.74 -> 2.57 |
| fts5/applyserve/f100000/pct-delete | loaded | warm | 5 | 1000 | 311.1 | 322.1 | 305.4 | 322.1 | 56.0 | 177,979,392 | 177,979 | 176,881,664 -> 177,979,392 | [] | 0.0 | 68913 | 2.57 -> 2.57 |
| fts5/applyserve/heavy/one-small | loaded | warm | 5 | 1 | 4.2 | 4.7 | 3.4 | 4.7 | 26.4 | 177,614,848 | 177,614,848 | 177,614,848 -> 177,614,848 | [] | 0.0 | 7526 | 3.24 -> 3.24 |
| fts5/applyserve/heavy/pct-change | loaded | warm | 5 | 100 | 100.2 | 110.3 | 96.2 | 110.3 | 37.0 | 177,729,536 | 1,777,295 | 177,614,848 -> 177,729,536 | [] | 0.0 | 687060 | 3.24 -> 3.3 |
| fts5/applyserve/heavy/pct-delete | loaded | warm | 5 | 100 | 72.8 | 75.5 | 71.0 | 75.5 | 33.9 | 177,614,848 | 1,776,148 | 177,614,848 -> 177,614,848 | [] | 0.0 | 8520 | 3.3 -> 3.3 |
| fts5/applyserve/judged-local/one-small | loaded | warm | 5 | 1 | 1.1 | 3.3 | 1.1 | 3.3 | 26.1 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.07 -> 3.07 |
| fts5/applyserve/judged-local/pct-change | loaded | warm | 5 | 2 | 1.3 | 1.4 | 1.1 | 1.4 | 26.2 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 605 | 3.07 -> 3.07 |
| fts5/applyserve/judged-local/pct-delete | loaded | warm | 5 | 2 | 1.4 | 3.2 | 1.2 | 3.2 | 26.2 | 7,413,760 | 3,706,880 | 7,413,760 -> 7,413,760 | [] | 0.0 | 169 | 3.07 -> 3.07 |
| fts5/applyserve/judged-text/one-small | loaded | warm | 5 | 1 | 1.0 | 1.1 | 0.8 | 1.1 | 26.1 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.08 -> 3.08 |
| fts5/applyserve/judged-text/pct-change | loaded | warm | 5 | 3 | 1.1 | 1.2 | 0.7 | 1.2 | 26.2 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 591 | 3.08 -> 3.07 |
| fts5/applyserve/judged-text/pct-delete | loaded | warm | 5 | 3 | 1.2 | 2.6 | 1.0 | 2.6 | 26.2 | 339,968 | 113,323 | 335,872 -> 339,968 | [] | 0.0 | 207 | 3.07 -> 3.07 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 6 loaded; 1-minute load from 2.03 to 3.43 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5/build/f1000 | passages.sqlite | 1,974,272 | 100.00 % |
| fts5/build/f1000 | **total** | **1,974,272** | 100 % |
| fts5/build/f10000 | passages.sqlite | 19,845,120 | 100.00 % |
| fts5/build/f10000 | **total** | **19,845,120** | 100 % |
| fts5/build/f100000 | passages.sqlite | 176,881,664 | 100.00 % |
| fts5/build/f100000 | **total** | **176,881,664** | 100 % |
| fts5/build/heavy | passages.sqlite | 177,614,848 | 100.00 % |
| fts5/build/heavy | **total** | **177,614,848** | 100 % |
| fts5/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5/build/judged-local | **total** | **7,413,760** | 100 % |
| fts5/build/judged-text | passages.sqlite | 335,872 | 100.00 % |
| fts5/build/judged-text | **total** | **335,872** | 100 % |

### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 60 loaded; 1-minute load from 2.02 to 3.87 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| fts5/answer/f1000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 75.5 | 79.5 | 75.0 | 85.5 | 22.4 | - | 0.0 | 5 distinct requests | 2.03 -> 2.03 |
| fts5/answer/f1000/query/in-1-file | loaded | warm | 20 | ms | 77.5 | 79.6 | 75.1 | 81.1 | 22.3 | - | 0.0 | 5 distinct requests | 2.03 -> 2.03 |
| fts5/answer/f1000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 75.7 | 80.1 | 74.9 | 80.5 | 22.4 | - | 0.0 | 5 distinct requests | 2.03 -> 2.03 |
| fts5/answer/f1000/query/in-no-file | loaded | warm | 20 | ms | 78.2 | 80.2 | 75.1 | 85.8 | 22.3 | - | 0.0 | 2 distinct requests | 2.03 -> 2.03 |
| fts5/answer/f1000/query/in-over-10pct | loaded | warm | 20 | ms | 78.4 | 80.8 | 75.4 | 82.0 | 22.6 | - | 0.0 | 5 distinct requests | 2.03 -> 2.03 |
| fts5/answer/f1000/query/never-together | loaded | warm | 21 | ms | 75.9 | 80.3 | 75.0 | 93.8 | 22.3 | - | 0.0 | 3 distinct requests | 2.02 -> 2.02 |
| fts5/answer/f1000/query/phrase | loaded | warm | 21 | ms | 75.8 | 80.0 | 74.9 | 80.3 | 22.5 | - | 0.0 | 3 distinct requests | 2.03 -> 2.02 |
| fts5/answer/f1000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 52.0 | 65.8 | 48.9 | 2316.7 | 22.8 | 22.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.02 -> 2.02 |
| fts5/answer/f1000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 34.4 | 38.5 | 31.7 | 232.8 | 22.7 | 22.7 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.02 -> 2.02 |
| fts5/answer/f1000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 44.7 | 53.9 | 36.9 | 334.6 | 22.6 | 22.6 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.02 -> 2.02 |
| fts5/answer/f1000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 27.6 | 36.1 | 26.3 | 90.8 | 22.4 | 22.4 | n/a (serve) | 2 distinct requests, at least 200 timed | 2.02 -> 2.02 |
| fts5/answer/f1000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 623.1 | 681.0 | 353.0 | 851.8 | 23.2 | 23.2 | n/a (serve) | 5 distinct requests, at least 200 timed | 2.02 -> 2.02 |
| fts5/answer/f1000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 40.6 | 45.0 | 38.2 | 70.6 | 22.5 | 22.5 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.02 -> 2.02 |
| fts5/answer/f1000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 90.8 | 500.0 | 81.2 | 592.0 | 23.0 | 22.9 | n/a (serve) | 3 distinct requests, at least 200 timed | 2.02 -> 2.02 |
| fts5/answer/f10000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 79.2 | 89.0 | 76.0 | 91.0 | 22.9 | - | 0.0 | 5 distinct requests | 3.13 -> 3.13 |
| fts5/answer/f10000/query/in-1-file | loaded | warm | 20 | ms | 76.3 | 80.4 | 75.6 | 80.9 | 22.4 | - | 0.0 | 5 distinct requests | 3.06 -> 3.06 |
| fts5/answer/f10000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 76.3 | 79.6 | 75.7 | 80.5 | 22.4 | - | 0.0 | 5 distinct requests | 3.06 -> 3.13 |
| fts5/answer/f10000/query/in-no-file | loaded | warm | 20 | ms | 77.0 | 84.3 | 75.8 | 100.0 | 22.3 | - | 0.0 | 2 distinct requests | 3.13 -> 3.2 |
| fts5/answer/f10000/query/in-over-10pct | loaded | warm | 20 | ms | 85.1 | 91.7 | 82.5 | 134.3 | 23.0 | - | 0.0 | 5 distinct requests | 3.13 -> 3.13 |
| fts5/answer/f10000/query/never-together | loaded | warm | 21 | ms | 77.0 | 79.5 | 76.4 | 79.5 | 22.4 | - | 0.0 | 3 distinct requests | 3.2 -> 3.2 |
| fts5/answer/f10000/query/phrase | loaded | warm | 21 | ms | 79.6 | 86.7 | 75.7 | 91.0 | 22.6 | - | 0.0 | 3 distinct requests | 3.2 -> 3.2 |
| fts5/answer/f10000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 584.8 | 891.3 | 516.6 | 3244.2 | 23.9 | 23.9 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.2 -> 3.2 |
| fts5/answer/f10000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 42.5 | 46.4 | 34.0 | 1974.9 | 22.7 | 22.7 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.2 -> 3.2 |
| fts5/answer/f10000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 56.4 | 68.4 | 39.2 | 1854.7 | 22.9 | 22.9 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.2 -> 3.2 |
| fts5/answer/f10000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 27.7 | 33.4 | 26.4 | 78.8 | 22.5 | 22.5 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.1 -> 3.1 |
| fts5/answer/f10000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 5843.6 | 8767.3 | 2820.0 | 13687.0 | 24.0 | 24.0 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.2 -> 3.1 |
| fts5/answer/f10000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 49.4 | 52.7 | 42.0 | 77.9 | 22.6 | 22.6 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.1 -> 3.1 |
| fts5/answer/f10000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 98.9 | 4699.5 | 82.9 | 7536.1 | 23.3 | 23.3 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.1 -> 3.1 |
| fts5/answer/f100000/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 95.2 | 110.4 | 88.7 | 118.0 | 26.0 | - | 0.0 | 5 distinct requests | 3.32 -> 3.37 |
| fts5/answer/f100000/query/in-1-file | loaded | warm | 20 | ms | 76.6 | 81.7 | 75.6 | 81.8 | 22.5 | - | 0.0 | 5 distinct requests | 3.32 -> 3.32 |
| fts5/answer/f100000/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 79.9 | 84.8 | 75.5 | 86.7 | 22.6 | - | 0.0 | 5 distinct requests | 3.32 -> 3.32 |
| fts5/answer/f100000/query/in-no-file | loaded | warm | 20 | ms | 82.3 | 85.6 | 77.4 | 89.4 | 22.4 | - | 0.0 | 2 distinct requests | 3.74 -> 3.74 |
| fts5/answer/f100000/query/in-over-10pct | loaded | warm | 20 | ms | 166.8 | 205.0 | 154.5 | 227.4 | 26.5 | - | 0.0 | 5 distinct requests | 3.37 -> 3.37 |
| fts5/answer/f100000/query/never-together | loaded | warm | 21 | ms | 76.7 | 82.7 | 76.3 | 91.4 | 22.5 | - | 0.0 | 3 distinct requests | 3.76 -> 3.76 |
| fts5/answer/f100000/query/phrase | loaded | warm | 21 | ms | 183.9 | 207.6 | 153.0 | 214.8 | 26.7 | - | 0.0 | 3 distinct requests | 3.74 -> 3.76 |
| fts5/answer/f100000/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 10212.2 | 11014.2 | 8919.5 | 14866.0 | 27.8 | 27.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.76 -> 3.76 |
| fts5/answer/f100000/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 56.7 | 59.4 | 46.8 | 744.0 | 23.1 | 23.1 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.76 -> 3.76 |
| fts5/answer/f100000/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 79.5 | 95.3 | 57.4 | 1067.0 | 23.4 | 23.4 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.76 -> 3.76 |
| fts5/answer/f100000/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 36.7 | 40.4 | 29.8 | 66.9 | 22.5 | 22.5 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.77 -> 3.77 |
| fts5/answer/f100000/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 88148.1 | 127765.8 | 69474.1 | 173788.9 | 29.7 | 18.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.76 -> 3.77 |
| fts5/answer/f100000/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 64.5 | 76.5 | 62.1 | 151.5 | 22.7 | 22.7 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.87 -> 3.87 |
| fts5/answer/f100000/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 126981.4 | 220109.5 | 92166.7 | 530304.5 | 28.8 | 16.5 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.77 -> 3.87 |
| fts5/answer/heavy/query/in-0.5-to-10pct | loaded | warm | 20 | ms | 79.9 | 85.1 | 78.0 | 87.6 | 23.4 | - | 0.0 | 5 distinct requests | 3.36 -> 3.36 |
| fts5/answer/heavy/query/in-1-file | loaded | warm | 20 | ms | 78.7 | 81.3 | 76.8 | 82.2 | 22.4 | - | 0.0 | 5 distinct requests | 3.3 -> 3.3 |
| fts5/answer/heavy/query/in-2-to-0.5pct | loaded | warm | 20 | ms | 79.3 | 85.3 | 78.1 | 90.6 | 22.5 | - | 0.0 | 5 distinct requests | 3.3 -> 3.36 |
| fts5/answer/heavy/query/in-no-file | loaded | warm | 20 | ms | 78.4 | 80.3 | 77.8 | 81.2 | 22.3 | - | 0.0 | 2 distinct requests | 3.36 -> 3.25 |
| fts5/answer/heavy/query/in-over-10pct | loaded | warm | 20 | ms | 84.3 | 89.8 | 79.6 | 99.0 | 24.0 | - | 0.0 | 5 distinct requests | 3.36 -> 3.36 |
| fts5/answer/heavy/query/never-together | loaded | warm | 21 | ms | 78.6 | 80.4 | 77.5 | 81.6 | 22.5 | - | 0.0 | 3 distinct requests | 3.25 -> 3.23 |
| fts5/answer/heavy/query/phrase | loaded | warm | 21 | ms | 96.3 | 125.7 | 79.6 | 125.9 | 24.7 | - | 0.0 | 3 distinct requests | 3.25 -> 3.25 |
| fts5/answer/heavy/serve-search_knowledge/in-0.5-to-10pct | loaded | n/a | 200 | us | 405.9 | 698.8 | 206.5 | 1975.1 | 25.3 | 25.3 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.23 -> 3.23 |
| fts5/answer/heavy/serve-search_knowledge/in-1-file | loaded | n/a | 200 | us | 52.3 | 54.9 | 39.4 | 232.8 | 22.7 | 22.7 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.23 -> 3.23 |
| fts5/answer/heavy/serve-search_knowledge/in-2-to-0.5pct | loaded | n/a | 200 | us | 62.2 | 1668.3 | 50.5 | 3203.4 | 24.1 | 24.1 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.23 -> 3.23 |
| fts5/answer/heavy/serve-search_knowledge/in-no-file | loaded | n/a | 200 | us | 35.2 | 38.8 | 28.0 | 85.4 | 22.6 | 22.6 | n/a (serve) | 2 distinct requests, at least 200 timed | 3.23 -> 3.23 |
| fts5/answer/heavy/serve-search_knowledge/in-over-10pct | loaded | n/a | 200 | us | 1480.8 | 5579.0 | 908.0 | 16801.4 | 25.8 | 25.8 | n/a (serve) | 5 distinct requests, at least 200 timed | 3.23 -> 3.23 |
| fts5/answer/heavy/serve-search_knowledge/never-together | loaded | n/a | 201 | us | 63.6 | 249.1 | 58.2 | 496.7 | 22.8 | 22.7 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.13 -> 3.13 |
| fts5/answer/heavy/serve-search_knowledge/phrase | loaded | n/a | 201 | us | 19660.5 | 47155.7 | 1636.8 | 53802.9 | 26.1 | 26.0 | n/a (serve) | 3 distinct requests, at least 200 timed | 3.23 -> 3.13 |
| fts5/answer/judged-local/query/search | loaded | warm | 51 | ms | 80.7 | 87.3 | 75.3 | 91.9 | 22.5 | - | 0.0 | 51 distinct requests; Tamil requests: `unicode61` cuts Tamil words at their marks, so a Tamil request matches fragments | 3.11 -> 3.1 |
| fts5/answer/judged-local/serve-search_knowledge/search | loaded | n/a | 204 | us | 95.3 | 205.8 | 31.2 | 1956.7 | 23.6 | 23.6 | n/a (serve) | 51 distinct requests, at least 200 timed; Tamil requests: `unicode61` cuts Tamil words at their marks, so a Tamil request matches fragments | 3.1 -> 3.1 |
| fts5/answer/judged-text/query/judged | loaded | warm | 181 | ms | 76.4 | 81.0 | 75.1 | 83.8 | 22.4 | - | 0.0 | 181 distinct requests | 3.32 -> 3.11 |
| fts5/answer/judged-text/serve-search_knowledge/judged | loaded | n/a | 362 | us | 65.5 | 194.7 | 23.8 | 605.3 | 23.3 | 23.2 | n/a (serve) | 181 distinct requests, at least 200 timed | 3.11 -> 3.11 |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5/build/f1000 | 2071 | 2071 | yes | load_index | 36.5 | 168.6 |
| fts5/build/f10000 | 20002 | 20002 | yes | load_index | 161.9 | 1042.1 |
| fts5/build/f100000 | 200100 | 200100 | yes | load_index | 934.6 | 8885.2 |
| fts5/build/heavy | 95670 | 95670 | yes | list_sources+read_chunk | 277.4 | 7181.7 |
| fts5/build/judged-local | 2578 | 2578 | yes | load_index | 85.3 | 346.5 |
| fts5/build/judged-text | 454 | 454 | yes | load_index | 25.9 | 97.0 |

The comparator's own two clocks inside a build (p50 ms): fts5/build/f1000: cut 79.4, SQLite 30.6, inside the child 111.7; fts5/build/f10000: cut 558.5, SQLite 394.0, inside the child 963.7; fts5/build/f100000: cut 10456.8, SQLite 4448.5, inside the child 14951.5; fts5/build/heavy: cut 1057.9, SQLite 1881.7, inside the child 2936.7; fts5/build/judged-local: cut 56.5, SQLite 40.6, inside the child 99.2; fts5/build/judged-text: cut 47.8, SQLite 4.0, inside the child 53.3


## fts5-nosync (a comparator: its cells carry its name)

0 baseline and 8 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 2 loaded; 1-minute load from 3.07 to 3.15 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5-nosync/build/judged-local | loaded | warm | 5 | 193.1 | 198.9 | 184.7 | 198.9 | 183 | 48.2 | 7,413,760 | 7.5 | 0.1 | 3.07 -> 3.15 |
| fts5-nosync/build/judged-text | loaded | warm | 5 | 139.0 | 146.1 | 133.6 | 146.1 | 136 | 26.9 | 335,872 | 0.4 | 0.0 | 3.07 -> 3.07 |

### Update: `fts5_comparator.py update <copy of the starting index> --folder <folder>` (wall ms)

Cells in this table: 2 loaded; 1-minute load from 3.15 to 3.15 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/update/judged-local/one-small | loaded | warm | 5 | 1 | 119.3 | 122.3 | 118.0 | 122.3 | 31.4 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | none (no request file) | 3.15 -> 3.15 |
| fts5-nosync/update/judged-text/one-small | loaded | warm | 5 | 1 | 119.3 | 124.0 | 116.5 | 124.0 | 26.3 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | none (no request file) | 3.15 -> 3.15 |

### Update: `fts5_comparator.py update <copy> --changes <request file>`, the changes handed over (wall ms)

Cells in this table: 2 loaded; 1-minute load from 3.15 to 3.15 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/apply/judged-local/one-small | loaded | warm | 5 | 1 | 113.9 | 114.7 | 112.4 | 114.7 | 31.3 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.15 -> 3.15 |
| fts5-nosync/apply/judged-text/one-small | loaded | warm | 5 | 1 | 112.7 | 114.0 | 111.1 | 114.0 | 26.3 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.15 -> 3.15 |

### Update: one `apply_changes` request to `fts5_comparator.py serve --allow-write` (request time at the client, ms)

Cells in this table: 2 loaded; 1-minute load from 3.15 to 3.15 at the cells' starts and ends.

| cell | label | warm | n | files touched | wall p50 | p95 | min | max | peak memory MB (p50) | written in index dir (p50) | per touched file | index dir before -> after | generations after | storage read MB (p50) | request file bytes | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | --- |
| fts5-nosync/applyserve/judged-local/one-small | loaded | warm | 5 | 1 | 0.4 | 0.4 | 0.4 | 0.4 | 26.1 | 7,413,760 | 7,413,760 | 7,413,760 -> 7,413,760 | [] | 0.0 | 268 | 3.15 -> 3.15 |
| fts5-nosync/applyserve/judged-text/one-small | loaded | warm | 5 | 1 | 0.3 | 0.4 | 0.3 | 0.4 | 26.2 | 339,968 | 339,968 | 335,872 -> 339,968 | [] | 0.0 | 399 | 3.15 -> 3.15 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 2 loaded; 1-minute load from 3.07 to 3.15 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5-nosync/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5-nosync/build/judged-local | **total** | **7,413,760** | 100 % |
| fts5-nosync/build/judged-text | passages.sqlite | 335,872 | 100.00 % |
| fts5-nosync/build/judged-text | **total** | **335,872** | 100 % |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5-nosync/build/judged-local | 2578 | 2578 | yes | load_index | 85.4 | 362.4 |
| fts5-nosync/build/judged-text | 454 | 454 | yes | load_index | 25.8 | 103.2 |

The comparator's own two clocks inside a build (p50 ms): fts5-nosync/build/judged-local: cut 58.0, SQLite 48.4, inside the child 117.3; fts5-nosync/build/judged-text: cut 52.2, SQLite 3.9, inside the child 58.2


## fts5-tamil (a comparator: its cells carry its name)

0 baseline and 3 loaded cells printed; 0 cells still labelled trial (kept, rerun with `--rerun-trials`, not printed); 0 planned cells not run; 0 printed cells marked NOT WARM (median storage read above 5 % of the index directory or source folder and above 64 KiB).

### Build: `fts5_comparator.py build <folder> <new dir>` (wall ms)

Cells in this table: 1 loaded; 1-minute load from 3.14 to 3.15 at the cells' starts and ends.

| cell | label | warm | n | wall p50 | p95 | min | max | CPU user + sys p50 | peak memory MB (p50) | index dir bytes | storage written MB (p50) | storage read MB (p50) | load start -> end |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| fts5-tamil/build/judged-local | loaded | warm | 5 | 195.6 | 206.6 | 187.9 | 206.6 | 178 | 48.3 | 7,413,760 | 15.0 | 0.1 | 3.15 -> 3.14 |

### Index size by section: the index directory of each build cell, by file (bytes, share of the directory)

Cells in this table: 1 loaded; 1-minute load from 3.14 to 3.15 at the cells' starts and ends.

| cell | file | bytes | share of index |
| --- | --- | ---: | ---: |
| fts5-tamil/build/judged-local | passages.sqlite | 7,413,760 | 100.00 % |
| fts5-tamil/build/judged-local | **total** | **7,413,760** | 100 % |

### Answering (process cells: wall ms per request, the cost of starting a process included; serve cells: request time at the client, us)

Cells in this table: 2 loaded; 1-minute load from 3.14 to 3.14 at the cells' starts and ends.

| cell | label | warm | n | unit | p50 | p95 | min | max | peak memory MB (process: the child's peak; serve: peak at exit) | serve: resident MB after the last request | storage read MB (p50) | note | load start -> end |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| fts5-tamil/answer/judged-local/query/search | loaded | warm | 51 | ms | 76.7 | 81.2 | 75.8 | 82.1 | 22.5 | - | 0.0 | 51 distinct requests; Tamil marks are token characters here: words whole, composed and decomposed forms differ | 3.14 -> 3.14 |
| fts5-tamil/answer/judged-local/serve-search_knowledge/search | loaded | n/a | 204 | us | 97.8 | 212.0 | 30.0 | 2000.0 | 23.7 | 23.6 | n/a (serve) | 51 distinct requests, at least 200 timed; Tamil marks are token characters here: words whole, composed and decomposed forms differ | 3.14 -> 3.14 |

### Passages: each comparator build against the engine's index of the same folder (every id, path, lines and text)

| cell | passages | the engine's | equal to the engine's | read by | the check's peak memory MB | wall ms |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| fts5-tamil/build/judged-local | 2578 | 2578 | yes | load_index | 85.5 | 366.5 |

The comparator's own two clocks inside a build (p50 ms): fts5-tamil/build/judged-local: cut 57.3, SQLite 59.6, inside the child 118.9


### The consumer application's shape: slices of new small files onto an index that starts empty (per slice, p50 over the runs)

Cells in this table: 5 loaded; 1-minute load from 2.45 to 2.94 at the cells' starts and ends.

| cell | label | slice | files | write ms (p50) | p95 | open, ask, close ms (p50) | storage written MB (p50) | bytes changed in the index dir (the newest generation; the whole database file for the comparator) | index dir bytes (the whole directory) | peak footprint MB (lifetime high-water) | load start -> end |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| slices/fts5 | loaded | 1 | 2000 | 159.32 | 167.27 | 0.00 | 20.3 | 10,108,928 | 10,141,696 | 62.5 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 2 | 2000 | 151.69 | 158.21 | 0.00 | 26.8 | 19,955,712 | 19,988,480 | 77.0 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 3 | 2000 | 128.49 | 146.89 | 0.00 | 23.5 | 28,557,312 | 28,590,080 | 81.0 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 4 | 2000 | 149.95 | 150.19 | 0.00 | 27.0 | 38,907,904 | 38,940,672 | 83.4 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 5 | 2000 | 204.17 | 217.74 | 0.00 | 43.8 | 47,452,160 | 47,452,160 | 92.4 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 6 | 2000 | 142.61 | 161.45 | 0.00 | 25.7 | 56,590,336 | 56,655,872 | 92.4 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 7 | 2000 | 134.07 | 136.19 | 0.00 | 25.4 | 65,802,240 | 65,867,776 | 92.4 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 8 | 2000 | 189.96 | 192.20 | 0.00 | 38.6 | 75,194,368 | 75,259,904 | 95.6 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 9 | 2000 | 182.72 | 184.80 | 0.00 | 38.4 | 84,660,224 | 84,725,760 | 95.6 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 10 | 2000 | 136.50 | 143.42 | 0.00 | 24.0 | 93,585,408 | 93,650,944 | 95.6 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 11 | 2000 | 168.30 | 170.70 | 0.00 | 30.9 | 104,325,120 | 104,390,656 | 95.6 | 2.82 -> 2.64 |
| slices/fts5 | loaded | 12 | 2000 | 210.63 | 212.62 | 0.00 | 45.4 | 113,307,648 | 113,373,184 | 99.3 | 2.82 -> 2.64 |
| slices/searchd-kept | loaded | 1 | 2000 | 230.95 | 266.70 | 0.00 | 8.3 | 8,246,362 | 8,246,362 | 132.7 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 2 | 2000 | 263.95 | 264.07 | 0.00 | 16.4 | 16,358,445 | 24,604,067 | 184.5 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 3 | 2000 | 293.61 | 704.96 | 0.00 | 24.4 | 24,355,484 | 48,958,811 | 198.8 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 4 | 2000 | 319.52 | 335.18 | 0.00 | 32.3 | 32,296,222 | 81,254,293 | 213.2 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 5 | 2000 | 347.90 | 376.80 | 0.00 | 40.5 | 40,525,414 | 121,778,966 | 227.4 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 6 | 2000 | 374.74 | 404.88 | 0.00 | 48.8 | 48,762,049 | 170,540,274 | 250.3 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 7 | 2000 | 407.57 | 417.36 | 0.00 | 57.0 | 56,978,351 | 227,517,884 | 277.6 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 8 | 2000 | 439.19 | 447.85 | 0.00 | 65.0 | 65,002,583 | 292,519,726 | 291.3 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 9 | 2000 | 491.82 | 628.68 | 0.00 | 73.2 | 73,126,821 | 365,645,806 | 311.1 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 10 | 2000 | 521.18 | 588.91 | 0.00 | 81.3 | 81,293,560 | 446,938,625 | 333.9 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 11 | 2000 | 522.53 | 632.95 | 0.00 | 89.4 | 89,404,786 | 536,342,663 | 352.8 | 2.63 -> 2.73 |
| slices/searchd-kept | loaded | 12 | 2000 | 576.14 | 686.36 | 0.00 | 97.5 | 97,439,090 | 633,781,005 | 371.1 | 2.63 -> 2.73 |
| slices/searchd-reopened | loaded | 1 | 2000 | 234.31 | 250.97 | 18.38 | 8.3 | 8,246,362 | 8,246,362 | 132.7 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 2 | 2000 | 284.17 | 287.84 | 36.16 | 16.4 | 16,358,445 | 24,604,067 | 158.2 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 3 | 2000 | 310.03 | 312.12 | 53.29 | 24.4 | 24,355,484 | 48,958,811 | 172.6 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 4 | 2000 | 341.34 | 367.95 | 68.98 | 32.3 | 32,296,222 | 81,254,293 | 186.9 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 5 | 2000 | 363.32 | 799.79 | 87.85 | 40.5 | 40,525,414 | 121,778,966 | 201.5 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 6 | 2000 | 390.34 | 404.05 | 110.45 | 48.8 | 48,762,049 | 170,540,274 | 226.6 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 7 | 2000 | 421.30 | 441.24 | 127.94 | 57.0 | 56,978,351 | 227,517,884 | 253.7 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 8 | 2000 | 441.44 | 460.91 | 150.53 | 65.0 | 65,002,583 | 292,519,726 | 279.7 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 9 | 2000 | 468.84 | 566.92 | 161.81 | 73.2 | 73,126,821 | 365,645,806 | 306.0 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 10 | 2000 | 493.12 | 599.54 | 179.69 | 81.3 | 81,293,560 | 446,938,625 | 332.5 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 11 | 2000 | 523.22 | 540.80 | 209.56 | 89.4 | 89,404,786 | 536,342,663 | 358.9 | 2.73 -> 2.94 |
| slices/searchd-reopened | loaded | 12 | 2000 | 584.16 | 585.49 | 250.20 | 97.5 | 97,439,090 | 633,781,005 | 384.8 | 2.73 -> 2.94 |
| slices/searchd-kept-keep2 | loaded | 1 | 2000 | 224.10 | 244.06 | 0.00 | 8.3 | 8,246,362 | 8,246,362 | 132.7 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 2 | 2000 | 259.67 | 279.25 | 0.00 | 16.4 | 16,358,445 | 24,604,067 | 184.5 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 3 | 2000 | 281.44 | 321.98 | 0.00 | 24.4 | 24,355,484 | 40,713,189 | 198.9 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 4 | 2000 | 309.62 | 321.14 | 0.00 | 32.3 | 32,296,222 | 56,650,966 | 213.2 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 5 | 2000 | 355.24 | 357.44 | 0.00 | 40.5 | 40,525,414 | 72,820,895 | 227.4 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 6 | 2000 | 386.22 | 420.90 | 0.00 | 48.8 | 48,762,049 | 89,286,722 | 250.4 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 7 | 2000 | 431.77 | 456.10 | 0.00 | 57.0 | 56,978,351 | 105,739,659 | 277.6 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 8 | 2000 | 438.13 | 468.47 | 0.00 | 65.0 | 65,002,583 | 121,980,193 | 291.4 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 9 | 2000 | 466.28 | 506.71 | 0.00 | 73.2 | 73,126,821 | 138,128,663 | 311.1 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 10 | 2000 | 505.45 | 546.97 | 0.00 | 81.3 | 81,293,560 | 154,419,640 | 333.9 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 11 | 2000 | 528.09 | 566.01 | 0.00 | 89.4 | 89,404,786 | 170,697,598 | 352.8 | 2.55 -> 2.45 |
| slices/searchd-kept-keep2 | loaded | 12 | 2000 | 565.80 | 586.48 | 0.00 | 97.5 | 97,439,090 | 186,843,128 | 371.1 | 2.55 -> 2.45 |
| slices/searchd-reopened-keep2 | loaded | 1 | 2000 | 222.69 | 224.61 | 17.48 | 8.3 | 8,246,362 | 8,246,362 | 132.7 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 2 | 2000 | 257.41 | 263.31 | 33.19 | 16.4 | 16,358,445 | 24,604,067 | 158.1 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 3 | 2000 | 286.17 | 303.23 | 51.36 | 24.4 | 24,355,484 | 40,713,189 | 172.5 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 4 | 2000 | 337.97 | 339.56 | 73.23 | 32.3 | 32,296,222 | 56,650,966 | 186.8 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 5 | 2000 | 365.74 | 368.27 | 89.11 | 40.5 | 40,525,414 | 72,820,895 | 201.4 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 6 | 2000 | 383.92 | 385.21 | 111.15 | 48.8 | 48,762,049 | 89,286,722 | 226.4 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 7 | 2000 | 410.24 | 426.89 | 135.03 | 57.0 | 56,978,351 | 105,739,659 | 253.6 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 8 | 2000 | 463.06 | 465.09 | 153.08 | 65.0 | 65,002,583 | 121,980,193 | 279.6 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 9 | 2000 | 476.12 | 482.60 | 161.14 | 73.2 | 73,126,821 | 138,128,663 | 305.9 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 10 | 2000 | 494.12 | 514.89 | 177.23 | 81.3 | 81,293,560 | 154,419,640 | 332.4 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 11 | 2000 | 519.95 | 529.03 | 197.70 | 89.4 | 89,404,786 | 170,697,598 | 358.7 | 2.45 -> 2.82 |
| slices/searchd-reopened-keep2 | loaded | 12 | 2000 | 546.92 | 557.33 | 217.03 | 97.5 | 97,439,090 | 186,843,128 | 384.7 | 2.45 -> 2.82 |
