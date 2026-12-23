> **The control run equals the record.** The 181-question scorer, unchanged, on the same `searchd`, wrote the JSON behind these
> tables. That JSON is equal to `docs/evidence/s6-t23/rework1/after-h2-r1.json` in every key but `engine.label` and
> `engine.searchd_sha256` (that run used a ReleaseSmall build), so it is not committed again. The command that shows it is the
> last one in `commands.txt`: it parses the two files and prints `True`.

# Text-search score

`searchd` sha256 `15d437328525f0f2a57100492c46b7d0967127ee3fde7d7cb00e5634f8faf629` (main 6f75862b, ReleaseFast, searchd sha256 15d437328525f0f2a57100492c46b7d0967127ee3fde7d7cb00e5634f8faf629).
Judgments `fixtures/text-search/judgments.json` sha256 `e8f407728a3178c0b0ca01d296c9fd36b1709f2865fb3a1963b3567ff0cc5a55`, 181 questions.
Corpus 270 files, 141,870 bytes, sha256 `b7cf14314ee097b82cb75d9568a7fae22e728f7e7aa4af17abc159d21eef8dec`; the engine read 270 and left 0 unread.
Top 10 results per question. Every cell is typed / query: the question sent as typed, then the query words.

## `--search-field both`, direct search

Finding: how many questions (typed / query).

| Kind | n | single-source | not read | file@1 | file@3 | file@10 | passage@1 | passage@3 | passage@10 | complete | answer in its file's first passage (ranking) | stale copy ranked first | returned anything |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| word | 15 | 7 | 0 | 12 / 13 | 12 / 14 | 12 / 15 | 11 / 12 | 12 / 14 | 12 / 15 | 12 / 15 | 12 / 15 | 0 / 0 | – / – |
| word-form | 13 | 2 | 0 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | – / – | – / – |
| misspelt | 12 | 0 | 0 | 10 / 11 | 12 / 11 | 12 / 11 | 8 / 9 | 9 / 9 | 9 / 9 | 9 / 9 | 9 / 9 | 0 / 0 | – / – |
| phrase | 12 | 6 | 0 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 0 / 0 | – / – |
| number | 12 | 6 | 0 | 11 / 10 | 11 / 11 | 12 / 12 | 11 / 10 | 11 / 11 | 12 / 12 | 12 / 12 | 12 / 12 | – / – | – / – |
| two-passages | 11 | 7 | 0 | 5 / 7 | 10 / 11 | 11 / 11 | 5 / 7 | 10 / 10 | 11 / 10 | 0 / 0 | 0 / 0 | 1 / 1 | – / – |
| two-files | 11 | 8 | 0 | 8 / 9 | 9 / 10 | 10 / 10 | 7 / 8 | 9 / 10 | 10 / 10 | 7 / 7 | 7 / 7 | 1 / 1 | – / – |
| filename | 12 | 5 | 0 | 7 / 11 | 8 / 12 | 10 / 12 | 7 / 11 | 7 / 12 | 10 / 12 | 10 / 12 | 10 / 12 | 1 / 0 | – / – |
| about | 11 | 1 | 0 | 4 / 10 | 8 / 10 | 10 / 11 | 4 / 9 | 7 / 10 | 10 / 11 | 4 / 7 | 4 / 7 | – / – | – / – |
| file-content | 11 | 3 | 0 | 2 / 10 | 5 / 11 | 7 / 11 | 2 / 10 | 5 / 11 | 7 / 11 | 7 / 11 | 7 / 11 | – / – | – / – |
| no-answer | 12 | – | – | – / – | – / – | – / – | – / – | – / – | – / – | – / – | – / – | – / – | 11 / 8 |
| tamil-latin | 10 | 0 | 0 | 5 / 7 | 5 / 7 | 5 / 7 | 4 / 5 | 4 / 5 | 4 / 5 | 4 / 5 | 4 / 5 | – / – | – / – |
| synonym | 10 | 0 | 0 | 2 / 3 | 3 / 4 | 6 / 6 | 0 / 0 | 1 / 1 | 3 / 3 | 3 / 3 | 3 / 3 | 0 / 0 | – / – |
| table | 10 | 4 | 0 | 5 / 8 | 6 / 9 | 7 / 10 | 5 / 8 | 6 / 9 | 7 / 10 | 7 / 10 | 7 / 10 | – / – | – / – |
| current-copy | 9 | 0 | 0 | 0 / 4 | 6 / 8 | 8 / 8 | 0 / 2 | 4 / 5 | 6 / 5 | 6 / 5 | 6 / 5 | 7 / 3 | – / – |
| where-is-it | 10 | 4 | 0 | 2 / 4 | 4 / 6 | 4 / 8 | 2 / 4 | 4 / 6 | 4 / 8 | 4 / 8 | 4 / 8 | – / – | – / – |
| **total** (with an answer) | 169 | 53 | 0 | 97 / 130 | 123 / 147 | 138 / 155 | 90 / 118 | 113 / 136 | 129 / 144 | 109 / 127 | 109 / 127 | 10 / 5 | – / – |
| **total readable now** | 146 | 43 | 0 | 90 / 115 | 116 / 130 | 129 / 133 | 83 / 103 | 106 / 119 | 120 / 122 | 102 / 108 | 102 / 108 | 10 / 5 | – / – |
| **total without single-source** | 116 | 0 | 0 | 60 / 87 | 79 / 98 | 91 / 103 | 55 / 76 | 70 / 88 | 82 / 93 | 72 / 85 | 72 / 85 | 9 / 5 | – / – |

Tightness (typed / query).

| Kind | n | complete | complete within 4,096 bytes | evidence bytes, median | judged share of passage bytes, mean |
| --- | ---: | ---: | ---: | ---: | ---: |
| word | 15 | 12 / 15 | 1 / 4 | 12,524 / 7,040 | 0.08 / 0.15 |
| word-form | 13 | 12 / 11 | 1 / 11 | 11,317 / 1,812 | 0.07 / 0.46 |
| misspelt | 12 | 9 / 9 | 3 / 5 | 8,198 / 3,088 | 0.10 / 0.25 |
| phrase | 12 | 12 / 12 | 2 / 2 | 11,637 / 11,637 | 0.09 / 0.09 |
| number | 12 | 12 / 12 | 0 / 4 | 12,798 / 11,392 | 0.03 / 0.10 |
| two-passages | 11 | 0 / 0 | 0 / 0 | 12,773 / 10,670 | 0.06 / 0.09 |
| two-files | 11 | 7 / 7 | 0 / 0 | 12,222 / 11,436 | 0.07 / 0.07 |
| filename | 12 | 10 / 12 | 1 / 4 | 11,616 / 10,398 | 0.12 / 0.32 |
| about | 11 | 4 / 7 | 0 / 1 | 11,320 / 9,628 | 0.08 / 0.26 |
| file-content | 11 | 7 / 11 | 0 / 1 | 12,942 / 10,679 | 0.04 / 0.07 |
| no-answer | 12 | – / – | – / – | 11,854 / 4,188 | 0.00 / 0.00 |
| tamil-latin | 10 | 4 / 5 | 2 / 2 | 1,882 / 1,876 | 0.28 / 0.25 |
| synonym | 10 | 3 / 3 | 0 / 0 | 12,584 / 11,824 | 0.01 / 0.01 |
| table | 10 | 7 / 10 | 0 / 1 | 12,546 / 11,272 | 0.02 / 0.04 |
| current-copy | 9 | 6 / 5 | 0 / 0 | 11,316 / 11,127 | 0.04 / 0.05 |
| where-is-it | 10 | 4 / 8 | 0 / 1 | 13,082 / 11,686 | 0.02 / 0.05 |
| **total** (with an answer) | 169 | 109 / 127 | 10 / 36 | 12,034 / 10,553 | 0.07 / 0.15 |
| **total readable now** | 146 | 102 / 108 | 9 / 32 | 11,829 / 10,473 | 0.08 / 0.16 |
| **total without single-source** | 116 | 72 / 85 | 8 / 24 | 11,876 / 10,616 | 0.08 / 0.17 |

The index surface (`index` then `evidence`) gave byte-identical evidence for every question in both forms, so its tables are the same.

## `--search-field content`, direct search

Finding: how many questions (typed / query).

| Kind | n | single-source | not read | file@1 | file@3 | file@10 | passage@1 | passage@3 | passage@10 | complete | answer in its file's first passage (ranking) | stale copy ranked first | returned anything |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| word | 15 | 7 | 0 | 12 / 13 | 12 / 14 | 12 / 15 | 11 / 12 | 12 / 14 | 12 / 15 | 12 / 15 | 12 / 15 | 0 / 0 | – / – |
| word-form | 13 | 2 | 0 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | 12 / 11 | – / – | – / – |
| misspelt | 12 | 0 | 0 | 10 / 11 | 12 / 11 | 12 / 11 | 8 / 9 | 10 / 9 | 11 / 9 | 11 / 9 | 9 / 9 | 0 / 0 | – / – |
| phrase | 12 | 6 | 0 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 12 / 12 | 0 / 0 | – / – |
| number | 12 | 6 | 0 | 11 / 10 | 11 / 11 | 12 / 12 | 11 / 10 | 11 / 11 | 12 / 12 | 12 / 12 | 12 / 12 | – / – | – / – |
| two-passages | 11 | 7 | 0 | 5 / 7 | 10 / 11 | 11 / 11 | 5 / 7 | 10 / 10 | 11 / 11 | 7 / 9 | 0 / 0 | 1 / 1 | – / – |
| two-files | 11 | 8 | 0 | 8 / 9 | 9 / 10 | 10 / 10 | 7 / 8 | 9 / 10 | 10 / 10 | 7 / 7 | 7 / 7 | 1 / 1 | – / – |
| filename | 12 | 5 | 0 | 7 / 11 | 8 / 12 | 10 / 12 | 7 / 11 | 7 / 12 | 10 / 12 | 10 / 12 | 10 / 12 | 1 / 0 | – / – |
| about | 11 | 1 | 0 | 4 / 10 | 8 / 10 | 10 / 11 | 4 / 9 | 8 / 10 | 10 / 11 | 5 / 8 | 4 / 7 | – / – | – / – |
| file-content | 11 | 3 | 0 | 2 / 10 | 5 / 11 | 7 / 11 | 2 / 10 | 5 / 11 | 7 / 11 | 7 / 11 | 7 / 11 | – / – | – / – |
| no-answer | 12 | – | – | – / – | – / – | – / – | – / – | – / – | – / – | – / – | – / – | – / – | 11 / 8 |
| tamil-latin | 10 | 0 | 0 | 5 / 7 | 5 / 7 | 5 / 7 | 4 / 5 | 4 / 5 | 4 / 5 | 4 / 5 | 4 / 5 | – / – | – / – |
| synonym | 10 | 0 | 0 | 2 / 3 | 3 / 4 | 6 / 5 | 0 / 0 | 1 / 1 | 3 / 2 | 3 / 2 | 3 / 2 | 0 / 0 | – / – |
| table | 10 | 4 | 0 | 5 / 8 | 6 / 9 | 7 / 10 | 5 / 8 | 6 / 9 | 7 / 10 | 7 / 10 | 7 / 10 | – / – | – / – |
| current-copy | 9 | 0 | 0 | 0 / 4 | 6 / 8 | 8 / 8 | 0 / 2 | 4 / 5 | 7 / 6 | 7 / 6 | 6 / 5 | 7 / 3 | – / – |
| where-is-it | 10 | 4 | 0 | 2 / 4 | 4 / 6 | 4 / 8 | 2 / 4 | 4 / 6 | 4 / 8 | 4 / 8 | 4 / 8 | – / – | – / – |
| **total** (with an answer) | 169 | 53 | 0 | 97 / 130 | 123 / 147 | 138 / 154 | 90 / 118 | 115 / 136 | 132 / 145 | 120 / 137 | 109 / 126 | 10 / 5 | – / – |
| **total readable now** | 146 | 43 | 0 | 90 / 115 | 116 / 130 | 129 / 132 | 83 / 103 | 108 / 119 | 123 / 123 | 113 / 118 | 102 / 107 | 10 / 5 | – / – |
| **total without single-source** | 116 | 0 | 0 | 60 / 87 | 79 / 98 | 91 / 102 | 55 / 76 | 72 / 88 | 85 / 93 | 79 / 89 | 72 / 84 | 9 / 5 | – / – |

Tightness (typed / query).

| Kind | n | complete | complete within 4,096 bytes | evidence bytes, median | judged share of passage bytes, mean |
| --- | ---: | ---: | ---: | ---: | ---: |
| word | 15 | 12 / 15 | 8 / 9 | 3,613 / 2,556 | 0.08 / 0.15 |
| word-form | 13 | 12 / 11 | 12 / 11 | 3,327 / 460 | 0.07 / 0.42 |
| misspelt | 12 | 11 / 9 | 9 / 9 | 2,851 / 963 | 0.09 / 0.25 |
| phrase | 12 | 12 / 12 | 11 / 11 | 3,530 / 3,530 | 0.09 / 0.09 |
| number | 12 | 12 / 12 | 8 / 7 | 3,974 / 3,714 | 0.03 / 0.10 |
| two-passages | 11 | 7 / 9 | 3 / 6 | 4,553 / 2,826 | 0.07 / 0.12 |
| two-files | 11 | 7 / 7 | 6 / 5 | 3,535 / 3,202 | 0.06 / 0.07 |
| filename | 12 | 10 / 12 | 8 / 10 | 3,351 / 3,020 | 0.12 / 0.32 |
| about | 11 | 5 / 8 | 5 / 7 | 3,430 / 2,666 | 0.08 / 0.22 |
| file-content | 11 | 7 / 11 | 5 / 6 | 3,986 / 2,822 | 0.04 / 0.07 |
| no-answer | 12 | – / – | – / – | 3,474 / 1,998 | 0.00 / 0.00 |
| tamil-latin | 10 | 4 / 5 | 4 / 4 | 466 / 459 | 0.28 / 0.25 |
| synonym | 10 | 3 / 2 | 1 / 1 | 3,800 / 3,767 | 0.01 / 0.01 |
| table | 10 | 7 / 10 | 6 / 7 | 3,680 / 3,262 | 0.02 / 0.04 |
| current-copy | 9 | 7 / 6 | 7 / 6 | 3,210 / 2,907 | 0.05 / 0.05 |
| where-is-it | 10 | 4 / 8 | 1 / 3 | 4,326 / 4,023 | 0.01 / 0.03 |
| **total** (with an answer) | 169 | 120 / 137 | 94 / 102 | 3,582 / 2,944 | 0.07 / 0.15 |
| **total readable now** | 146 | 113 / 118 | 90 / 91 | 3,478 / 2,914 | 0.08 / 0.16 |
| **total without single-source** | 116 | 79 / 89 | 65 / 68 | 3,496 / 2,774 | 0.07 / 0.17 |

The index surface (`index` then `evidence`) gave byte-identical evidence for every question in both forms, so its tables are the same.

