# Overlap of the engine's and the comparator's passages (chunk ids)

Each request is asked of `searchd serve` (`search_knowledge`, top_k 10, as the harness asks) and of the comparator's index; the cell is the number of chunk ids in both first-k lists, over the number `searchd` returned in its first k (counts; shares are counts divided).

## judged-text, unicode61

default `unicode61`: it cuts Tamil words at their marks, so on Tamil requests it matches fragments

| band | requests | searchd empty | comparator empty | overlap at 1 | at 3 | at 10 |
| --- | ---: | ---: | ---: | --- | --- | --- |
| all | 181 | 11 | 44 | 101 of 170 (59.4 %) | 309 of 439 (70.4 %) | 863 of 1158 (74.5 %) |
| about | 11 | 0 | 1 | 10 of 11 (90.9 %) | 27 of 31 (87.1 %) | 65 of 75 (86.7 %) |
| current-copy | 9 | 0 | 0 | 7 of 9 (77.8 %) | 20 of 27 (74.1 %) | 69 of 84 (82.1 %) |
| file-content | 11 | 0 | 1 | 4 of 11 (36.4 %) | 19 of 30 (63.3 %) | 48 of 82 (58.5 %) |
| filename | 12 | 0 | 4 | 1 of 12 (8.3 %) | 15 of 29 (51.7 %) | 48 of 73 (65.8 %) |
| misspelt | 12 | 1 | 12 | 0 of 11 (0.0 %) | 0 of 21 (0.0 %) | 0 of 25 (0.0 %) |
| no-answer | 12 | 4 | 5 | 7 of 8 (87.5 %) | 19 of 22 (86.4 %) | 45 of 56 (80.4 %) |
| number | 12 | 0 | 0 | 10 of 12 (83.3 %) | 24 of 31 (77.4 %) | 66 of 81 (81.5 %) |
| phrase | 12 | 0 | 0 | 12 of 12 (100.0 %) | 23 of 33 (69.7 %) | 79 of 103 (76.7 %) |
| synonym | 10 | 1 | 1 | 4 of 9 (44.4 %) | 22 of 27 (81.5 %) | 76 of 90 (84.4 %) |
| table | 10 | 0 | 0 | 8 of 10 (80.0 %) | 27 of 30 (90.0 %) | 71 of 82 (86.6 %) |
| tamil-latin | 10 | 3 | 8 | 0 of 7 (0.0 %) | 3 of 13 (23.1 %) | 5 of 28 (17.9 %) |
| two-files | 11 | 0 | 0 | 9 of 11 (81.8 %) | 30 of 33 (90.9 %) | 88 of 104 (84.6 %) |
| two-passages | 11 | 0 | 0 | 10 of 11 (90.9 %) | 28 of 33 (84.9 %) | 85 of 98 (86.7 %) |
| where-is-it | 10 | 0 | 2 | 5 of 10 (50.0 %) | 17 of 28 (60.7 %) | 38 of 74 (51.3 %) |
| word | 15 | 0 | 0 | 12 of 15 (80.0 %) | 32 of 37 (86.5 %) | 77 of 89 (86.5 %) |
| word-form | 13 | 2 | 10 | 2 of 11 (18.2 %) | 3 of 14 (21.4 %) | 3 of 14 (21.4 %) |

## judged-text, tamil-marks

variant: the Tamil marks are token characters (words whole; composed and decomposed forms differ)

| band | requests | searchd empty | comparator empty | overlap at 1 | at 3 | at 10 |
| --- | ---: | ---: | ---: | --- | --- | --- |
| all | 181 | 11 | 45 | 102 of 170 (60.0 %) | 309 of 439 (70.4 %) | 862 of 1158 (74.4 %) |
| about | 11 | 0 | 1 | 10 of 11 (90.9 %) | 27 of 31 (87.1 %) | 65 of 75 (86.7 %) |
| current-copy | 9 | 0 | 0 | 7 of 9 (77.8 %) | 20 of 27 (74.1 %) | 69 of 84 (82.1 %) |
| file-content | 11 | 0 | 1 | 4 of 11 (36.4 %) | 19 of 30 (63.3 %) | 48 of 82 (58.5 %) |
| filename | 12 | 0 | 4 | 1 of 12 (8.3 %) | 15 of 29 (51.7 %) | 48 of 73 (65.8 %) |
| misspelt | 12 | 1 | 12 | 0 of 11 (0.0 %) | 0 of 21 (0.0 %) | 0 of 25 (0.0 %) |
| no-answer | 12 | 4 | 5 | 7 of 8 (87.5 %) | 19 of 22 (86.4 %) | 45 of 56 (80.4 %) |
| number | 12 | 0 | 0 | 10 of 12 (83.3 %) | 24 of 31 (77.4 %) | 66 of 81 (81.5 %) |
| phrase | 12 | 0 | 0 | 12 of 12 (100.0 %) | 23 of 33 (69.7 %) | 79 of 103 (76.7 %) |
| synonym | 10 | 1 | 1 | 4 of 9 (44.4 %) | 22 of 27 (81.5 %) | 76 of 90 (84.4 %) |
| table | 10 | 0 | 0 | 8 of 10 (80.0 %) | 27 of 30 (90.0 %) | 71 of 82 (86.6 %) |
| tamil-latin | 10 | 3 | 8 | 1 of 7 (14.3 %) | 3 of 13 (23.1 %) | 5 of 28 (17.9 %) |
| two-files | 11 | 0 | 0 | 9 of 11 (81.8 %) | 30 of 33 (90.9 %) | 88 of 104 (84.6 %) |
| two-passages | 11 | 0 | 0 | 11 of 11 (100.0 %) | 29 of 33 (87.9 %) | 85 of 98 (86.7 %) |
| where-is-it | 10 | 0 | 2 | 5 of 10 (50.0 %) | 17 of 28 (60.7 %) | 38 of 74 (51.3 %) |
| word | 15 | 0 | 0 | 12 of 15 (80.0 %) | 32 of 37 (86.5 %) | 77 of 89 (86.5 %) |
| word-form | 13 | 2 | 11 | 1 of 11 (9.1 %) | 2 of 14 (14.3 %) | 2 of 14 (14.3 %) |

## judged-local, unicode61

default `unicode61`: it cuts Tamil words at their marks, so on Tamil requests it matches fragments; requests of the folder include Tamil ones

| band | requests | searchd empty | comparator empty | overlap at 1 | at 3 | at 10 |
| --- | ---: | ---: | ---: | --- | --- | --- |
| all | 51 | 4 | 6 | 30 of 47 (63.8 %) | 86 of 109 (78.9 %) | 227 of 274 (82.8 %) |
| incomplete | 5 | 0 | 0 | 3 of 5 (60.0 %) | 8 of 15 (53.3 %) | 39 of 47 (83.0 %) |
| kind | 5 | 0 | 0 | 5 of 5 (100.0 %) | 12 of 15 (80.0 %) | 37 of 47 (78.7 %) |
| literal | 2 | 0 | 0 | 2 of 2 (100.0 %) | 5 of 6 (83.3 %) | 17 of 20 (85.0 %) |
| multi-source | 6 | 0 | 0 | 4 of 6 (66.7 %) | 13 of 18 (72.2 %) | 43 of 56 (76.8 %) |
| name-vs-body | 6 | 0 | 0 | 4 of 6 (66.7 %) | 15 of 15 (100.0 %) | 28 of 31 (90.3 %) |
| negative | 5 | 3 | 5 | 0 of 2 (0.0 %) | 0 of 2 (0.0 %) | 0 of 2 (0.0 %) |
| one-file | 6 | 0 | 0 | 2 of 6 (33.3 %) | 5 of 7 (71.4 %) | 6 of 7 (85.7 %) |
| path-prefix | 6 | 0 | 0 | 1 of 6 (16.7 %) | 9 of 12 (75.0 %) | 16 of 19 (84.2 %) |
| time-range | 5 | 0 | 0 | 5 of 5 (100.0 %) | 15 of 15 (100.0 %) | 37 of 41 (90.2 %) |
| two-scripts | 5 | 1 | 1 | 4 of 4 (100.0 %) | 4 of 4 (100.0 %) | 4 of 4 (100.0 %) |

## judged-local, tamil-marks

variant: the Tamil marks are token characters (words whole; composed and decomposed forms differ); requests of the folder include Tamil ones

| band | requests | searchd empty | comparator empty | overlap at 1 | at 3 | at 10 |
| --- | ---: | ---: | ---: | --- | --- | --- |
| all | 51 | 4 | 6 | 30 of 47 (63.8 %) | 86 of 109 (78.9 %) | 227 of 274 (82.8 %) |
| incomplete | 5 | 0 | 0 | 3 of 5 (60.0 %) | 8 of 15 (53.3 %) | 39 of 47 (83.0 %) |
| kind | 5 | 0 | 0 | 5 of 5 (100.0 %) | 12 of 15 (80.0 %) | 37 of 47 (78.7 %) |
| literal | 2 | 0 | 0 | 2 of 2 (100.0 %) | 5 of 6 (83.3 %) | 17 of 20 (85.0 %) |
| multi-source | 6 | 0 | 0 | 4 of 6 (66.7 %) | 13 of 18 (72.2 %) | 43 of 56 (76.8 %) |
| name-vs-body | 6 | 0 | 0 | 4 of 6 (66.7 %) | 15 of 15 (100.0 %) | 28 of 31 (90.3 %) |
| negative | 5 | 3 | 5 | 0 of 2 (0.0 %) | 0 of 2 (0.0 %) | 0 of 2 (0.0 %) |
| one-file | 6 | 0 | 0 | 2 of 6 (33.3 %) | 5 of 7 (71.4 %) | 6 of 7 (85.7 %) |
| path-prefix | 6 | 0 | 0 | 1 of 6 (16.7 %) | 9 of 12 (75.0 %) | 16 of 19 (84.2 %) |
| time-range | 5 | 0 | 0 | 5 of 5 (100.0 %) | 15 of 15 (100.0 %) | 37 of 41 (90.2 %) |
| two-scripts | 5 | 1 | 1 | 4 of 4 (100.0 %) | 4 of 4 (100.0 %) | 4 of 4 (100.0 %) |

