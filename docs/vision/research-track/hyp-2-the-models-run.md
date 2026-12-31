# HYP-2: the models, run

**Status: Proposed research. Nothing here is adopted.** Run once on 31 December 2026 for [S8-T66](../../tasks/S8-T66.md) by Claude Opus 5.6. The registration is [HYP-2](hyp-2-a-small-delta.md); its marks were not moved. What it leaves open, and each choice taken, was written down [before any run](../../tasks/S8-T66.md#fixed-before-the-run). The letters (A8, D7, …) are that list's.

**Marks:** *(measured size)* the size of a file that existed; *(model)* arithmetic of the two programs below on invented changes, **no measurement of an engine**; *(arithmetic)*; *(reasoning)*; *(published)*. MB are decimal.

| Program | Steps | Test |
| --- | --- | --- |
| [`hyp2_real_sizes.py`](../../../scripts/research/hyp2_real_sizes.py) | 2a, 2d | [17 tests](../../../tests/test_research_hyp2_real_sizes.py) |
| [`publish_order_model.py`](../../../scripts/research/publish_order_model.py) | 2b, and 2a's crash mark | [10 tests](../../../tests/test_research_publish_order_model.py) |

## Figures against marks

| Step | Registered mark | Figure | By the mark |
| --- | --- | --- | --- |
| **2a** | Pass: at least 5 times fewer text bytes, one file changed at 1,700 files. Stop: under 3 | **10.0, 11.0 and 20.4 times** on the three shapes, corrections at their upper limit; 10.1, 11.1 and 23.3 without corrections *(model)* | **Pass, for this mark** |
| | No mixed state in the crash model | **0** of 667,648 states that open with today's calls; 0 of 200 with barriers *(model)* | **Pass, for this mark** |
| | All answers equal after 1,000 random changes | Not run: it needs the prototype | **Not judged** |
| | Stop: the waiting list hides the gain | The mark has no number | **Does not count,** by the page's own words |
| **2a as a whole** | | | **Not passed, not stopped: one mark is owed to the prototype** |
| **2c** | Pass: corrections under 5 % of the lexical bytes at 20 % removed. Stop: over 20 % | None | **Not run, not judged.** It reads a built index, and this task may not |
| **2d** | Pass: within 1.5 times of the best fixed rule, every load | At most 1.000 times the better named rule; at most 1.014 times the best limit found afterwards *(model)* | Met |
| | Stop: worse than the square-root rule on two loads of three | **k told as the load's mean:** worse on one of three. **k of each publish:** worse on three of three *(model)* | **The two readings differ** |
| **2d as a whole** | | | **Not judged** (D7) |
| **2b, the model** | Pass: 0 states in which neither generation is whole | **0** of 32,896 with both barriers *(model)* | **Pass, for this mark** |
| | Stop: the model finds no bad state today | 8,322,564 of 8,388,608 are bad *(model)* | **Not stopped** |
| | Pass: median time of 200 publishes at most 10 % longer | Not run: it needs an engine and a phone | **Not judged** |
| | Stop: Apple's rules do not cover renames | No document says that they do | **Open,** as the page expected |
| **2b as a whole** | | | **Open** |

## 2a. Two parts, real sizes

### The judged table

1,700 files, one file a publish, 20,000 publishes, mean MB a publish *(model on measured sizes)*.

| Data | Bytes counted | Whole rewrite | Two parts, no corrections | Two parts, corrections at their limit | Factor, none | Factor, at the limit |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Phone, S6-T58's table | all sections | 6.423 | 0.637 | 0.643 | 10.1 | **10.0** |
| | `documents` and `lexical` | 5.800 | 0.442 | 0.449 | 13.1 | 12.9 |
| Phone, as `gen_phone_shape.py` makes it | all sections | 7.635 | 0.688 | 0.692 | 11.1 | **11.0** |
| | `documents` and `lexical` | 7.012 | 0.494 | 0.497 | 14.2 | 14.1 |
| Heavy tail | all sections | 109.097 | 4.689 | 5.337 | 23.3 | **20.4** |
| | `documents` and `lexical` | 107.160 | 4.446 | 5.095 | 24.1 | 21.0 |

All twelve factors stand on one side of the marks, so A3 and A4 do not stop the judgement.

### All registered sizes, not judged

Corrections at their limit. MB a publish; in brackets, times fewer than the whole rewrite *(model)*.

| Data | Files | Files a publish | Whole | Two parts | d3's fold | Eight segments |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Phone, S6-T58 | 400 | 1 | 1.929 | 0.536 (3.6) | 2.351 (0.8) | 0.562 (3.4) |
| | 1,700 | 1 | 6.423 | 0.643 (10.0) | 2.920 (2.2) | 0.643 (10.0) |
| | 17,000 | 1 | 59.326 | 1.132 (52.4) | 4.857 (12.2) | 1.276 (46.5) |
| | 48,000 | 1 | 166.523 | 1.622 (102.7) | 12.554 (13.3) | 1.363 (122.2) |
| | 400 | 50 | 1.929 | 1.167 (1.7) | 2.383 (0.8) | 1.860 (1.0) |
| | 1,700 | 50 | 6.423 | 1.911 (3.4) | 3.092 (2.1) | 1.996 (3.2) |
| | 17,000 | 50 | 59.326 | 5.248 (11.3) | 6.115 (9.7) | 3.116 (19.0) |
| | 48,000 | 50 | 166.523 | 8.525 (19.5) | 14.019 (11.9) | 4.685 (35.5) |
| Phone, generated | 1,700 | 1 | 7.635 | 0.692 (11.0) | 3.509 (2.2) | 0.667 (11.5) |
| | 1,700 | 50 | 7.635 | 2.220 (3.4) | 3.716 (2.1) | 2.252 (3.4) |
| Heavy tail | 398 | 1 | 94.200 | 8.924 (10.6) | 148.675 (0.6) | 5.178 (18.2) |
| | 1,698 | 1 | 109.097 | 5.337 (20.4) | 65.243 (1.7) | 4.437 (24.6) |
| | 16,998 | 1 | 282.640 | 4.351 (65.0) | 28.682 (9.9) | 8.243 (34.3) |
| | 47,998 | 1 | 634.708 | 5.886 (107.8) | 62.370 (10.2) | 20.394 (31.1) |
| | 398 | 50 | 94.200 | 54.261 (1.7) | 153.445 (0.6) | 69.793 (1.3) |
| | 1,698 | 50 | 109.097 | 32.170 (3.4) | 64.510 (1.7) | 28.649 (3.8) |
| | 16,998 | 50 | 282.640 | 27.096 (10.4) | 34.568 (8.2) | 22.181 (12.7) |
| | 47,998 | 50 | 634.708 | 37.415 (17.0) | 72.710 (8.7) | 40.291 (15.8) |
| Ladder, 100 MB | 7,288 | 1 | 238.887 | 5.153 (46.4) | 24.119 (9.9) | 6.081 (39.3) |
| | 7,288 | 50 | 238.887 | 32.393 (7.4) | 33.940 (7.0) | 21.328 (11.2) |
| Ladder, 1 GB | 73,773 | 1 | 2,355.122 | 15.241 (154.5) | 206.338 (11.4) | 27.318 (86.2) |
| | 73,773 | 50 | 2,355.122 | 105.184 (22.4) | 217.435 (10.8) | 88.506 (26.6) |

The heavy tail counts two files fewer: the engine does not read them. At 1,700 files two parts fold 333 times in 20,000 publishes. The largest single publish is a whole rewrite; in batches of fifty on the heavy tail it is larger still, 150 and 153 MB at the two small sizes, since the small part then holds most of the text.

**FTS5 was not run.** It would build an index. On record *(measured, [the comparison](../../engine-comparison-fts5.md), other folders)*: 0.3 MB written for one changed file at 10,000 and at 100,000 small files, 0.5 MB on 10,000 files with a heavy tail.

### What each assumption moves

1,700 files, one file a publish. Factor, and MB for two parts *(model)*.

| Assumption | Phone, S6-T58 | Phone, generated | Heavy tail |
| --- | ---: | ---: | ---: |
| As judged | 10.0 (0.643) | 11.0 (0.692) | 20.4 (5.337) |
| No scratch in either way | 9.4 (0.587) | 10.1 (0.614) | 20.0 (4.320) |
| A small part's word lists 1 time as dear, not 1.5 | 10.3 (0.625) | 11.5 (0.663) | 22.5 (4.845) |
| 3 times as dear | 9.2 (0.699) | 9.8 (0.779) | 16.0 (6.812) |
| No file overhead | 25.7 (0.236) | 25.6 (0.286) | 22.1 (4.929) |
| File overhead twice as dear | 6.4 (1.057) | 7.2 (1.104) | 19.0 (5.751) |
| No overhead, no scratch, no corrections | 27.3 (0.190) | 26.8 (0.220) | 26.2 (3.282) |

No line crosses a mark.

**One update of the phone's shape taken apart,** 30 files in the small part *(model)*:

| | Bytes |
| --- | ---: |
| The small part's seven sections | 103,684 |
| Its scratch | 24,036 |
| Marks, a bit a passage | 284 |
| Corrections, the upper limit | 8,198 |
| `MANIFEST`, its copy, the pointer | 2,674 |
| **File overhead:** 11 files and one of scratch | **409,987** |
| Together | 548,864 |

**The whole change, with 80,000 names that wait** *(measured size for the first line, else the design's arithmetic)*. This is the figure the second stop would need. It has no number, so nothing is judged.

| The names that wait | MB | Whole rewrite | Two parts | Factor of the whole change |
| --- | ---: | ---: | ---: | ---: |
| Twice, as today | 19.241 | 25.663 | 19.884 | 1.3 |
| Once, with short records | 6.700 | 13.123 | 7.343 | 1.8 |
| A base and a list of changes (d3) | 0.300 | 6.723 | 0.943 | 7.1 |
| None | 0 | 6.423 | 0.643 | 10.0 |

### The crash mark

A base that stays, one small part and its marks; an update, an update, a fold; the generation before is removed each time *(model, every state tried)*.

| Names of files | Reader checks sums | Order of writes | States | Opens | Of them mixed |
| --- | --- | --- | ---: | ---: | ---: |
| New each time, as the design has it | yes | today's calls | 8,388,608 | 667,648 | **0** |
| | yes | two barriers | 200 | 200 | **0** |
| | no | today's calls | 8,388,608 | 1,228,800 | 0 |
| | no | two barriers | 200 | 200 | 0 |
| Used again | yes | today's calls | 262,144 | 16,928 | 0 |
| | yes | two barriers | 76 | 24 | 0 |
| | **no (the planted fault)** | today's calls | 262,144 | 86,016 | **51,840** |
| | **no (the planted fault)** | two barriers | 76 | 76 | **52** |

## 2c. Not run

As registered, "a script reads one built index [...] and counts the bytes of corrections and the time to apply them". This task may build, open and ask no index. Nothing was put in its place and nothing is judged.

**What 2a used instead** *(arithmetic, no verdict)*: the most that corrections can take by the recorded counts of words and list entries. With 20 % of the files removed at random:

| Library | Files | Different words | Upper limit, bytes | Lexical, bytes | Share |
| --- | ---: | ---: | ---: | ---: | ---: |
| Phone, S6-T58 | 1,700 | 17,304 | 52,048 | 1,255,312 | 4.1 % |
| Phone, generated | 1,700 | 3,115 | 9,369 | 1,964,320 | 0.5 % |
| Phone, S6-T58 | 80,000 | 27,422 | 82,481 | 53,317,113 | 0.2 % |
| Ladder, 100 MB | 7,288 | 893,725 | 3,581,936 | 69,190,034 | 5.2 % |
| Ladder, 1 GB | 73,773 | 6,288,189 | 25,202,267 | 669,928,759 | 3.8 % |
| Heavy tail | 1,698 | not on record | 6,391,639 | 31,544,220 | 20.3 % |
| | 9,998 | not on record | 15,841,895 | 58,828,087 | 26.9 % |

The heavy tail's words are not on record. Its limit takes every three bytes of a word list for a word of its own, which is far too many *(reasoning)*. The registered worst case, the largest file 100 times, is not in this table. The 100 MB stage's words are those of its sister stage with two facts.

**2a does not hang on it.** For the phone's factor to fall to 5, corrections would have to take 0.65 MB **at each update** on the mean: half of the base's word lists. All its words together take at most 0.05 MB *(arithmetic)*.

## 2d. Folding by what has been paid

1,700 files, judged *(model; phone, S6-T58)*. Mean MB a publish.

| Load | Paid | Square root, k the load's mean | Square root, each publish's own k | d3's rule | Best single limit, found afterwards |
| --- | ---: | ---: | ---: | ---: | ---: |
| Steady, one file | 0.641 | 0.643 | 0.643 | 2.920 | 0.641 at 53 files |
| Steady, fifty files | 1.912 | 1.911 | 1.911 | 3.092 | 1.884 at 362 |
| Bursts | 0.768 | 0.909 | 0.755 | 2.863 | 0.870 at 128 |
| One large import | 0.693 | 0.710 | 0.689 | 2.318 | 0.693 at 76 |

| Load | Paid over the better named rule (mark 1.5) | Paid over the best limit (mark 1.5) | Against the square root, k the mean | Against the square root, own k |
| --- | ---: | ---: | ---: | ---: |
| Steady, one file | 0.997 | 1.000 | −0.31 % | −0.31 % |
| Steady, fifty files | 1.000 | 1.014 | **+0.02 %** | **+0.05 %** |
| Bursts | 0.845 | 0.883 | −15.50 % | **+1.85 %** |
| One large import | 0.976 | 1.001 | −2.41 % | **+0.57 %** |
| **Loads where it is worse, of three** | | | **1: no stop** | **3: stop** |

**So the stop turns on what "k known" means,** and the page does not say. Before the run it was fixed that in such a case the stop is not judged (D7). Under the second reading the pass and the stop would both be met, and the page does not say which goes first (D10).

At 400, 17,000 and 48,000 files the same two answers come out: no stop with the mean, a stop with each publish's own k (worse on two of three), and the pass mark met on both readings. The largest ratio there is 1.166, for the import at 48,000 files. Five other seeds at 1,700 files, against k the mean: steady one file −0.28 to −0.32 %; fifty files +0.00 to +0.05 %; bursts −13.0 to −16.9 %; import −2.4 to −2.5 %.

## 2b. The order of writes

One publish of seven sections *(model, every state tried)*. "No open works" is the harder reading: `MANIFEST` is damaged, or names a file that is not whole or not there.

| Order of writes | The generation before | States | **No generation whole** | No open works |
| --- | --- | ---: | ---: | ---: |
| Today's calls: `fsync` puts nothing in order | removed in the same publish | 8,388,608 | **8,322,564** | 8,355,712 |
| **Two barriers, as registered** | removed | 32,896 | **0** | 0 |
| A barrier before `MANIFEST` only | removed | 33,023 | 0 | 127 |
| A barrier before the prune only | removed | 65,663 | 0 | 32,767 |
| Two barriers that order the bytes of files only | removed | 65,408 | **32,258** | 32,512 |
| Every sync is a barrier (Linux, by its documents) | removed | 150 | 0 | 0 |
| Today's calls | kept | 65,536 | 0 | 32,767 |
| Two barriers, as registered | kept | 32,769 | 0 | 0 |
| Two barriers that order the bytes of files only | kept | 32,896 | 0 | 127 |

**Two publishes in a row,** two sections in place of seven:

| Order of writes | `keep_generations` | States | No generation whole | No open works |
| --- | --- | ---: | ---: | ---: |
| Today's calls | 1 | 65,536 | 45,360 | 60,288 |
| Two barriers | 1 | 164 | 0 | 0 |
| **Today's calls** | **2, as the phone app has it** | 16,384 | **10,800** | 14,976 |
| Two barriers | 2 | 68 | 0 | 0 |
| A barrier before `MANIFEST` only | 2 | 102 | 0 | 0 |
| Two barriers that order the bytes of files only | 2 | 508 | 108 | 276 |
| Today's calls | none given: nothing is removed | 4,096 | 0 | 2,976 |
| Two barriers | none given | 65 | 0 | 0 |

**A share of states is not a chance.** The model counts what the rules allow and says nothing of how often a drive does it. `F_FULLFSYNC` at the same two points orders at least as much as a barrier, so its states are the same here; what it adds, that the bytes are stored, is no order.

## A reading, apart from the figures

*Everything from here on is what the author makes of the figures. No mark speaks in it.*

**1. The first model said 30 times; with everything in, it is 10.** The page's first model gives 4.93 against 0.167 MB. Corrections are not what takes the rest: they cost 1 % of an update on the phone. **Files do.** Making, renaming and later removing eleven small files is three quarters of what one update is charged, by Apple's figures *(published)*, with the renames at their "up to". Were they about three times as dear as Apple says, the factor would fall to 5 *(model, run afterwards)*. So the number of files is worth more thought on a phone than their contents: seven sections in one file would save over half of it *(arithmetic)*.

**2. Eight segments gain nothing on the phone.** Eight segments and two parts write 0.643 MB alike at 1,700 files. HYP-2's page guessed that the 0.07 MB between them was "near the overhead that the model leaves out". It was. At 400 files and at batches of fifty the gain is small in every shape.

**3. The gain is hidden until the names that wait are mended.** With one copy of them, the whole change is 1.8 times smaller and not 10. HYP-2 says so already; the figure is now there. The design's step 2, which takes them out of `MANIFEST`, and a short list of changes for them come first on a phone.

**4. Which rule folds hardly matters, as long as it is not d3's.** At 1,700 files the rule by what was paid and the square root with each publish's own k are within 2 % of each other, and within 9 % at 48,000 and 17,000. Told only a mean k, the square root writes 20 % more in bursts than with each publish's own, and 68 % more at 48,000 files. The square root with the present publish's k needs no counter kept on disk.

**5. A single publish hides a gap.** HYP-2's page reasons that `keep_generations` 2 leaves the last files there. That holds for one publish. For two in a row, with nothing in order, the older one may never have arrived whole while the one before it is already removed. The model finds such states; how far back a real drive reorders is not known here.

**6. All of 2b hangs on renames.** If a barrier orders only the bytes of files, the bad states stay: `MANIFEST`'s new name can arrive before a section's. That is [VQ-342](../open-questions.md), and this model shows that it decides. With the generation before kept and a barrier before `MANIFEST`, the second barrier adds nothing in these runs.

**What it means for [the design's steps](../design/incremental-updates.md#a-path-of-steps):**

| Step | |
| --- | --- |
| 1. A question over two parts | Nothing here speaks against it. It is also what 2a's open mark, equal answers, waits for |
| 2. The form | The design waits for HYP-2's verdict. **There is none yet:** the factor is not in the way any more; equal answers are |
| 3. The small part | Its writing holds at both stages. A fold rule can be the square root with the publish's own k |
| 6. A third part | Three parts were not run. Up to eight segments, merged as drawn, gain nothing on a phone. At the ladder's stages they write more for single files and less for fifty |

## Held against the design's model

Both speak of two parts, one changed text, at the ladder's two stages. MB a change *(model)*.

| | 100 MB | 1 GB |
| --- | ---: | ---: |
| [The design](../design/incremental-updates.md#the-model) | 4.468 | 13.793 |
| This model with the design's assumptions: no file overhead, no corrections | 4.420 | 13.757 |
| and file overhead | 4.826 | 14.161 |
| **and corrections at their limit: as run here** | **5.153** | **15.241** |

| They differ by | Why |
| --- | --- |
| −1 % and −0.3 % | Here changed files are drawn at random and some come twice; the publish that folds writes no small part first. The design takes each change as another file and folds after the update. Against that, marks are a bit a passage here (13 and 130 KB an update) and six bytes a file there |
| +0.4 MB | File overhead: eleven files and one of scratch at each update. The design leaves it out and says so |
| +0.3 and +1.1 MB | **Exact corrections cost at most 7 and 8 % more writing** than "no corrections stored". The true figure is lower, and 2c's to find |

So on written bytes there is no reason to refuse corrections, and none to need them. What decides is what a question pays without them, which neither model holds.

For 100 files at once the design has a row and this registration has none: fifty is its batch.

## Least certain

- **Apple's charges for files,** taken from HYP-2's page and not read again. They are most of an update, and "up to 16 KB" is taken as 16.
- **A tiny part's word lists,** 1.5 times as dear: a guess of the design. At 3 times the factor is still 9.2.
- **The heavy tail's sections and words** are not on record. Its split is borrowed from the ladder.
- **Invented changes:** any file is as likely as another. A real phone may change the same few files, which is cheaper, or its largest, which is dearer.
- **The loads of 2d are the author's.** The registration names three kinds and no size.
- **The order model loses a file's bytes whole or not at all,** tries no failed sync and no older library (the crash oracle's fourth point), and takes the later of two renames onto one name as the one that stands.

## To run it again

```
python3 scripts/research/hyp2_real_sizes.py 2a        # 12 s
python3 scripts/research/hyp2_real_sizes.py 2d        # 35 s
python3 scripts/research/hyp2_real_sizes.py limit
python3 scripts/research/publish_order_model.py       # 52 s
```
