# Merging the parts of an index, in published work

**Status: Proposed research, nothing adopted.** 31 December 2026, for [S8-T67](../../tasks/S8-T67.md), by Claude Opus 5.6; mended the same day after [the verifier's Test](../../tasks/S8-T67.md). It holds [the model of incremental updates](../design/incremental-updates.md#the-model) against what others have published, and serves [VQ-399](../open-questions.md). It gives options and decides nothing.

**Marks.** *(published)*: a source says it. *(model)*: our program [`update_cost_model.py`](../../../scripts/research/update_cost_model.py). *(arithmetic)*: worked out here. *(reasoning)*: ours, untested. **[check]**: seen only through a tool that sums up a page.
**Words.** A *file copy* is one file's index bytes written once. N is the files in the index, p the parts at most, n the updates that fill one level. A *fold* writes several parts as one.

## In short

1. **The model agrees with the published analysis in order of size,** for two parts, three, and eight by levels, at both stages. Beside a least that is **our own joining of two published results**, in file copies, it lies 0 to 10 % above for two and three parts, and at 1.8 to 2.1 times for eight. That least is not a floor: see [the caution](#the-least-is-not-a-floor).
2. **Most of that gap is one habit of the rule.** The model writes a full part and folds it in the same update. Folding straight on takes eight parts from 22.0 to 15.0 copies at 1 GB; our joined least is 11.9 *(arithmetic)*.
3. **The gain falls off fast:** 384 copies for one text with two parts, 78 with three, 38 with four, 15 with eight (1 GB, folding straight on).
4. **"The rule matters more than the number" is published too.** With a low cap and a poor rule, writing grows in step with the library: calculated for one rule, measured for two.
5. **The rule as drawn fails by what it merges at its cap:** the four smallest, whatever their sizes. It writes 943 copies at 1 GB. Levels keep the same cap of eight and write 15 to 22. A cap of 16 is the other cure: 16 copies *(model)*.
6. **While folds are whole, no rule shortens the worst update.** Two things do: a largest part of bounded size, or merging in slices.
7. **Least settled is what a part costs a question.** Published figures run from under 3 % to about 70 % more time, the last where parts are never merged. All are from other machines.
8. **To keep the choice open, the form on disk should list parts and name no rule.**

## The sources

"Whole" and "part" say how much of the text was read.

| Source | Read | What it claims, and on what evidence |
| --- | --- | --- |
| Bentley and Saxe, [Decomposable searching problems I](https://users.ime.usp.br/~cris/aulas/19_1_6957/BentleyS1980-DSP.pdf), J. Algorithms 1, 1980 | Part | Proof. From empty, N inserts, at most k parts: each item is written at most about (k!·N)^(1/k) times (Theorem 3.3); (2N)^(1/2) for two (3.2). The least total is about k/(k+1) of that for each item (4.8). With deletions, a method that must serve every such problem pays of order √N for an insertion, a deletion **or a question** (6.1). For counting there is a cheap way: a second structure of what is gone, subtracted (6.2) |
| O'Neil, Cheng, Gawlick, O'Neil, [The log-structured merge-tree](https://www.cs.umb.edu/~poneil/lsmtree.pdf), Acta Informatica 33, 1996 | Part: pieces of section 2, and 3.4 | Proof. **A steady index:** the largest part keeps its size, deletes balance inserts. Writing is least when each part is the same number of times larger than the one before (Theorem 3.1) |
| Büttcher and Clarke, [Indexing time vs. query time trade-offs in dynamic information retrieval systems](https://cs.uwaterloo.ca/research/tr/2005/31/), Univ. of Waterloo CS-2005-31, 2005 | Whole | Measured, text search, magnetic disk. Runs that only add: merging by doubling took 21 minutes, always merging 57, never merging 14. By doubling, questions tend to "less than 3 %" slower than with one index. Never merged, they took about 70 % more time on the large collection and 21 % on the small (0.33 for 0.56 a second, 3.8 for 4.6; Table 1; how many parts is not said). Dead entries, in another experiment: cleaning at half dead was a safe choice for most loads |
| Lester, Moffat, Zobel, geometric partitioning, [CIKM 2005](https://www.doi.org/10.1145/1099554.1099739) and [TODS 2008](https://people.eng.unimelb.edu.au/ammoffat/abstracts/lmz08acmtods.html) | Abstract now. An earlier reading in part stands in [sources 2](sources-2-storing-and-changing.md) | Measured, 100 GB of web text, disk, no deletes. By that reading: questions at most 20 % slower with two parts, about 40 % with four |
| Mathieu, Staelin, Young, Yousefi, [Bigtable merge compaction](https://arxiv.org/abs/1407.3008), preprint, 2015 | Whole | Proof and simulation. With at most k files the least is about k·n^(1/k)/c a step (c from 2 for one file towards 2.7). Bigtable's default costs about n/(2·3^(k−1)) a step, linear in n: "by calculation", no proof given. That rule merges until each part outweighs all newer ones together. A rent-or-buy rule never costs more than k times the best, and no fixed rule that cannot see ahead has a better bound |
| Mathieu, Rajaraman, Young, Yousefi, [Competitive data-structure dynamization](https://arxiv.org/abs/2011.02615), SODA 2021, later ACM TALG | Part: pages 1 to 8 | Proof. The same bound with updates, deletions and expiry. **Without deletions** some best schedule always merges only the newest parts (4.1); with them that is listed as open |
| Mao and others, [Experimental evaluation of bounded-depth LSM merge policies](https://par.nsf.gov/servlets/purl/10123938), IEEE Big Data 2019 | Whole | Measured in AsterixDB, 80 million writes. Counting copies foretells the bytes. Two widely used rules write 8.7 and 10.0 times the best rule's bytes at a cap of 4, and about the same at 8. Updates lowered the writing somewhat, measured at one cap (6). That updates and deletes cannot raise it for the two fixed rules is argued, not measured |
| Mao, [thesis](https://escholarship.org/uc/item/3040s8tc), UC Riverside, 2022 | Part | Measured. A rule by tiers wrote least and read most parts; one by levels the reverse. A whole merge needs up to twice the space for a while |
| Wang, Lu, Chen, [The price of order in the logarithmic method](https://arxiv.org/abs/2608.06388), preprint, July 2026 | Part | Proof. A lower limit on writing and reading taken together |
| Lim, Andersen, Kaminsky, [Towards accurate and fast evaluation of multi-stage log-structured designs](https://www.usenix.org/conference/fast16/technical-sessions/presentation/lim), FAST 2016 | Part: sections 2 to 4, 8, 9 | Analysis, simulation, measurement. The usual worst case stands 1.8 to 3.5 times above LevelDB's true writing, since repeated keys fall together |
| Luo and Carey, [LSM-based storage techniques: a survey](https://arxiv.org/abs/1812.07527), VLDB J. 2020 | Part: cost, partitions, stalls, tuning | Survey. With size ratio T and L levels: levels write of order T·L and are read in L parts; tiers write L and are read in T·L. Dead space at worst: 1/T more by levels, T times by tiers |
| Luo and Carey, [On performance stability in LSM-based storage systems](https://arxiv.org/abs/1906.09667), PVLDB 13(4), 2019 | Part: pieces of 1, 2 and 5, and the lessons | Measured. With whole merges, one merge at a time is not enough at high load: small ones must go on beside a large one. With small slices one thread is enough |
| Dayan and Idreos, Dostoevsky, SIGMOD 2018 | Not reached (refused). Through the survey | Between tiers and levels: tiers for the small parts, one part at the largest level. Much cheaper writing at like cost for most reads |
| Sarkar and others, [Lethe](https://arxiv.org/abs/2006.04777), SIGMOD 2020 | Part: to section 2 | Measured. Without a rule for it, a deletion may stay on disk without limit. Bounding the time cost 4 to 25 % more writing |
| Lucene, [TieredMergePolicy](https://github.com/apache/lucene/blob/main/lucene/core/src/java/org/apache/lucene/index/TieredMergePolicy.java) and [LogMergePolicy](https://github.com/apache/lucene/blob/main/lucene/core/src/java/org/apache/lucene/index/LogMergePolicy.java), main | Part: settings and the choice of merges | Source. See [what systems do](#what-systems-do-by-default) |
| Tantivy, [LogMergePolicy](https://github.com/quickwit-oss/tantivy/blob/main/src/indexer/log_merge_policy.rs), main | Whole, but its tests | Source. As above |
| RocksDB wiki, [universal](https://github.com/facebook/rocksdb/wiki/Universal-Compaction) and [leveled](https://github.com/facebook/rocksdb/wiki/Leveled-Compaction) compaction | Whole | Its makers' account; few figures |
| SQLite, [FTS5](https://www.sqlite.org/fts5.html) | Part [check] | Its makers' documentation |
| Cassandra, [unified compaction](https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/ucs.html) | Part [check] | One number moves each level between tiers and levels |
| [SQLiteKV](https://research.polyu.edu.hk/en/publications/sqlitekv-an-efficient-lsm-tree-based-sqlite-like-database-engine-/), ASP-DAC 2018 | Slides only | Measured on a phone: about 6 times SQLite's rate with a log-structured store. No bytes written are given |

### What systems do by default

| System | Rule | Floor | Limit on a merged part | What dead entries do |
| --- | --- | --- | --- | --- |
| Lucene, tiered *(code)* | By tiers, 8 a tier, any parts, not only neighbours. A merge must make a part at least half as large again as its largest input | 16 MB: smaller ones count as that | 5 GB | Pull a merge nearer. Above 20 % dead in the whole index, merges are sought for it |
| Lucene, logarithmic *(code)* | By levels of like size, 10 at a time | A setting | A setting | A part's size counts its live entries only |
| Tantivy *(code)* | Like size, 8 at least | 10,000 documents | None on the result. A part above 10 million documents is not merged again | **Nothing** by default. Its source calls that "not a very sensible default" |
| RocksDB, universal *(published)* | By tiers, neighbours in age, from the newest | — | The oldest data may be cut into files | When the newer parts exceed a set share of the oldest: all is merged |
| RocksDB, leveled *(published)* | By levels, one slice at a time. About 90 % of the data in the last | — | A target for each level | Old slices are merged when nothing else is due |
| SQLite FTS5 [check] | Merges 4 of a level in small steps; 16 force one at once | — | — | From 10 % in one kind of table |

**Three things they share** *(reasoning)*. The rule belongs to the writer, not to the file. Every one guards against folding a little into a lot. The search libraries leave parts above a size alone.

## The model beside the published analysis

**The published count.** An index grows from nothing, one item at a time, into at most p parts. **Ours:** a base of steady size N, files replaced, all folded every n^(p−1) updates. O'Neil's index is steady like ours, but there every part is always full, since merging runs without end.

The model's rule in closed form *(arithmetic)*:

> copies for one update = N/n^(p−1) + (p−1)·(n+1)/2, and with n = (2N)^(1/p) about **(p/2)·(2N)^(1/p)**

With two parts that is √(2N), the square-root rule of [HYP-2](hyp-2-a-small-delta.md). Bentley and Saxe's (2N)^(1/2) is the same number for another thing: a cost from nothing, not a point to fold at.

**File copies written for one changed text**

| | 7,288 files: two | three | eight | 73,773 files: two | three | eight |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| n; updates between folds of everything *(model)* | 120; 120 | 24; 576 | 3; 2,187 | 384; 384 | 52; 2,704 | 4; 16,384 |
| **As the model counts** | **121.2** | **37.7** | **17.3** | **384.6** | **80.3** | **22.0** |
| Bentley and Saxe, at most, from nothing: (p!·N)^(1/p) | 120.7 | 35.2 | 11.4 | 384.1 | 76.2 | 15.3 |
| The same, the mean: p/(p+1) of it | 80.5 | 26.4 | 10.2 | 256.1 | 57.2 | 13.6 |
| O'Neil, all parts always full: p·(N^(1/p) + 1) | 172.7 | 61.2 | 32.3 | 545.2 | 128.8 | 40.5 |
| **Our joined least:** the published best schedule, set on a steady base | **120.2** | **34.2** | **8.1** | **383.6** | **75.2** | **11.9** |
| The model's rule, folding straight on | 120.2 | 35.7 | 10.3 | 383.6 | 78.3 | 15.0 |

*(All arithmetic. The joined least takes the best schedule for the p−1 smaller parts, adds one writing of the base for each cycle, and picks the best cycle: 630 and 2,926 changes for three parts, 6,435 and 31,824 for eight. It was counted twice, by the writer and by the verifier, and held against searches of all merges in small cases.)*

#### The least is not a floor

**No source states that line; it joins two results.** It holds where every cycle ends in a fold of everything and no file changes twice. Let files be replaced and dead entries dropped at each merge, and schedules with no fold of everything beat it: by 10 to 13 % with four parts and 22 % with five *(the verifier's finding, on tiny cases of 20 to 30 files)*. Old parts then die by themselves. At eight parts the line waits for 31,824 changes among 73,773 files, so files do change twice there.

**So the order of size is the same everywhere.** What differs, and why:

| Difference | Size | The assumption behind it |
| --- | --- | --- |
| Model above the mean from nothing | 1.5 times for two parts, 1.4 for three, 1.6 to 1.7 for eight | We hold a base of full size from the first day. An index that grows had a small base for most of its life |
| Model below O'Neil | 1.4 times for two, 1.6 for three, 1.8 to 1.9 for eight | O'Neil's parts are always full. Ours are emptied, so half full on the mean |
| Model above our joined least, eight parts | 2.1 times at 7,288 files, 1.8 at 73,773 | **A part is written full, then folded in the same update.** With n of 3 or 4 that is a third to two fifths of all copies. For two or three parts it is nothing much |
| What is left after that | 26 to 27 % for eight, 4 % for three | Mostly that a level folds after a fixed count, even when a place for a part is free. That n is whole and the same at every level explains about a fifth for eight: with the best n for each level apart, 9.9 and 14.3 copies |

**From copies to megabytes, 1 GB** *(arithmetic; one file is 25,366 bytes in the base)*

| | Two | Three | Eight by levels |
| --- | ---: | ---: | ---: |
| Copies at the base's size | 9.76 | 2.04 | 0.56 |
| + scratch of the large fold | 11.02 | 2.22 | 0.59 |
| + word lists 1.5 times dearer in small parts | 11.89 | 2.46 | 0.67 |
| + scratch of the small parts | 13.79 | 2.98 | 0.82 |
| + tables and lists of dead files: **the model** | **13.79** | **2.99** | **0.90** |

At 100 MB the same steps run from 3.14 to 4.47, 0.97 to 1.44, and 0.45 to 0.68. **So the model's bytes are 1.4 to 1.6 times the bare copies: that part is our own writer's cost, not the shape's.** Mao's measurements support counting copies: there the count foretold the bytes, and merge time followed the bytes *(published)*.

### Eight as drawn

943 copies at 1 GB and 96 at 100 MB: 1.3 % of the library for each change, at both sizes. **It grows in step with N** *(model, arithmetic)*. Bigtable's default grows in step with N too, but at a cap of eight it is calculated at about N/4,374: some 17 copies at 73,773, about 50 times fewer. So being linear is shared, the size is not.

The drawn rule merges four of like size. That is tiers, and tiers want up to 3 parts a level: about 19 at 7,288 files and 24 at 73,773 *(arithmetic)*. At eight the cap steps in, and then the rule merges **the four smallest whatever their sizes**. These soon take in large parts for the sake of one file. The fault is that choice, together with the cap. There are two cures.

**Another choice at the same cap.** Levels write 15 to 22 copies with eight parts. In the model's own stream, taking at the cap the smallest group that is lighter than the next part writes 43 to 56 copies when a group may be as small as two parts (three seeds), and 113 when it must hold four (one seed) *(model, the writer's program)*. The verifier's version wrote 125 (one seed).

**A higher cap with the same choice.** One text changed, 73,773 files:

| Cap | Copies, first seed | More seeds (writer) | More seeds (verifier) | Parts, mean |
| ---: | ---: | ---: | ---: | ---: |
| 8 (as drawn) | 943 | 939, 936 | 939 | 7.0 |
| 12 | 116 | 122, 124 | 122, 124 | 10.9 |
| 16 | 16.4 | 16.4, 16.5 | 16.4 to 16.5 | 13.9 |
| 24 | 12.2 | 12.2, 12.2 | 12.2 | 13.5 |

*(Model. At 7,288 files, three seeds each: 96, 17, 10, 10.)* **So levels reach with 8 parts what this rule needs about 14 for.** Mao's table says the same from the other side: at a cap of 8 the rules wrote 7.6 to 8.7 times, at 4 from 17.6 to 175 *(measured, published)*.

## What the model leaves out

| Left out | What published work says | At our sizes |
| --- | --- | --- |
| **Reading against parts** | Büttcher: under 3 % slower with parts of doubling size; 21 and about 70 % more time with parts never merged. Lester: 20 % with two, about 40 % with four, by an earlier reading in part that nobody could check now. The survey: a **short** read pays for every part, a long one mostly for the largest. **No controlled measurement for Lucene by number of parts was found** | Parts at most 2, 3, 8. A rare word's look-up is paid once a part; a common word's lists are as long as before *(reasoning)*. Disk seeks drive the old figures; a mapped index on flash has none |
| **Dead entries** | Time follows entries read, dead ones too. Büttcher: cleaning at half dead is enough for most loads. Lucene allows 20 % | Dead in the base just before its fold, if no file changes twice: two parts 1.6 and 0.5 % (100 MB, 1 GB); three 7.9 and 3.7 %; **eight 30 and 22 %** *(arithmetic)*. Two and three need no rule of their own for it; eight may |
| **When removed text leaves the disk** | Lethe: without a rule, never for certain. A bound costs a little more writing | After up to 384, 2,704 or 16,384 updates at 1 GB. An index that rests keeps it. **A limit by age or by request is a rule of its own** |
| **The worst update** | Whole merges need up to double space and stop writers for long. The cure is to cut the largest part, or to merge in slices | 2,355.9 MB written in every shape *(model)*. For a while about 3.7 GB of index and 0.5 of scratch *(arithmetic)*. It comes once in 384, 2,704 or 16,384 updates |
| **Many at once** | The same law with N/k in place of N. The best number of parts then falls | 100 at once at 1 GB is an index of 738 items. By the model's law, which writes each part full, least writing lies near 7 parts, at 100 MB near 5, against 12 and 10 for single changes *(arithmetic)*. With the best schedule one more part never costs more writing. The model picks 6 and 4 |
| **Files of unequal size** | A fixed schedule does no worse on uneven sizes than on even ones; rules that look at sizes may do better | True if large files change no more often than others. If the changed files are s times the mean, two parts cost √s times more, and only if folded **by bytes** *(arithmetic)*. By count: one text with 10 MB of index is written again about 192 times before a fold, 1.9 GB |
| **The same files again** | Repeats fall together and make it cheaper | If 1 % of the files take 90 % of the changes: 6 % less with two parts at 1 GB, 16 % at 100 MB *(arithmetic, with Lim's count of unique keys)* |
| **A device seldom idle** | Small merges must go on beside a large one. SQLite gives a merge a budget of pages; RocksDB cuts it into slices | One author counted over 4,000 index updates in a work day on a laptop, insertions and deletions together *(Büttcher, published)*. Were each a changed text of its own, at 1 GB that is 55 GB written a day with two parts, 12 with three, 3.6 with eight by levels, 9,400 today; and 10, 1.5 or 0.24 large folds a day *(arithmetic)* |

**For small devices little was found.** Icing and the smart objects of Anciaux stand in [sources 2](sources-2-storing-and-changing.md). SQLiteKV gives rates, no bytes. We found no published count of bytes written for text search on a phone.

## What follows, as options

### What the form on disk would have to allow

| The form | Two | Three | Levels | Bounded largest part | Merging in slices |
| --- | --- | --- | --- | --- | --- |
| **A.** Two fixed places, "base" and "small" | Yes | No | No | No | No |
| **B.** A list of parts of any length, and no rule named | Yes | Yes | Yes | With 5 below | With 8 below |
| **C.** B, and a word for each part's level | Yes | Yes | Yes | With 5 below | With 8 below |

What B asks *(reasoning, from what the systems share)*:

1. **The list has no fixed length.** Any top number is the writer's setting, not the form's.
2. **Each part states what a rule needs:** its files, its dead files, its bytes. A level can be told from the size, as Lucene and Tantivy do. Where one change brings 100 files and the next brings one, size tells the level less well, and there C may help.
3. **Each older part has its own list of dead files,** and that list can be replaced while the part stays.
4. **Any set of parts may be folded into one,** not only the newest or neighbours. Lucene does so. RocksDB needs neighbours, since age decides there which entry is alive. With lists of dead files age decides nothing.
5. **No reader takes one part for the base.** Then several large parts can stand side by side.
6. **A part's number is never used twice,** and the order of parts changes no answer.
7. **A part left as it is keeps its bytes** when any other is folded.
8. **For slices, one of two more things.** *(a) A part made of several files, each a range of words or of passages.* A merge then replaces some of them, as RocksDB does, and the list names a part's files with their ranges. Such a part is still joined once by a question, but dead lists and counts must hold while a part is half old and half new. *(b) A half-finished merge the list can name.* Readers pass over it, the writer goes on with it at the next update, as FTS5 does with its budget of pages, and nothing sweeps its files away. This shortens one update, but old and new still stand side by side until the end. (b) asks less of the reader; (a) also saves the double space.

With B or C the rule can change later without a new form. With A a third part is a second one-way step.

**The rule itself, once B stands**

| Option | Copies for one text at 1 GB, folding straight on | Parts at most | What speaks against it |
| --- | ---: | ---: | --- |
| Two parts | 384 | 2 | Writes most |
| Three | 78 | 3 | A little more to test |
| Four | 38 | 4 | The model's page does not show it: 1.56 MB there |
| Eight by levels | 15 | 8 | A question joins up to 8; 22 % dead in the base |
| Tiers with a cap near 16, as drawn | 16 | about 16 | Most parts for no less writing than levels here |
| Tiers for the small, one large (Dostoevsky) | Not worked out | Between | Source not reached |
| Rent-or-buy | Never above p times the best | As set | Harder to foretell and to test |

**Why levels do not lose here,** though the textbook says they write more than tiers. With n of 4 a file is copied about 1.5 times a level, against once by tiers of four: such levels are almost tiers. And the drawn rule also rewrites parts that are a fifth dead. Without that, and with a cap of 24, it writes 8.2 copies *(model, three seeds)*, less than levels do.

### What a trial would have to measure

1. **The time of a question against the number of parts:** 1, 2, 3, 4, 8, with the same files. Rare and short questions apart from long ones. This is the figure that decides, and the one published work cannot lend us.
2. **The same with 0, 5, 20 and 50 % dead.**
3. **Bytes written over at least two whole cycles.** At 1 GB by levels that is over 32,000 updates. A short run hides the large fold; In Mao's table two rules had not finished at a cap of 3, and at 8 they came within a seventh of the best.
4. **A real record of changes:** which files, how often, how large, how many at once.
5. **The large fold alone:** time, memory, space, and what a question takes beside it.
6. **A small part's own cost:** scratch and dearer word lists add about 40 % to the bare copies of two parts, and the 1.5 is a guess.

### What is settled and need not be tried

- That a third part writes much less than two, and that each further part brings less. Proved and measured.
- That about √(2N) files is the right point to fold with two parts, for single changes of like size. Simple arithmetic; counted in the model's bytes it is 344 at 1 GB, not 384, and saves 0.6 % *(the verifier)*.
- That whole folds keep the worst update as large as the index, by any rule.
- That the textbook rules by levels write more and are read in fewer parts than those by tiers, at the same ratio of sizes. Our small levels are another case: see above.

**Likely, not proved**

- That a low cap with a poor choice of what to merge is bad. *Calculated* for Bigtable's default, *measured* for two rules, neither of which merges the four smallest. For our drawn rule it is *(model)*.
- That counting copies foretells bytes and merge time. Measured on one system with even parts. Here the bytes for each copy differ by shape, 1.4 to 1.6 times *(model)*.
- That taking dead entries out at once costs more writing than listing them *(reasoning)*. The theorem named above bounds insertion, deletion or question, not writing alone.
- That small merges must not wait behind a large one. Shown for whole merges under high load, not for ten large folds a day.

## Not checked, and least certain

- **What a part costs a question here.** The published figures are from 2005, on disks that seek.
- **No source treats our case exactly:** exact counts, one live version of each file, lists of dead files, a base of steady size. The joined least is ours, not a published formula, and [not a floor](#the-least-is-not-a-floor). What the true least is for replaced files at eight parts is not known.
- **Lester's 20 and 40 %** rest on an earlier reading in part. The text could not be opened again, by the writer or the verifier.
- **The runs with other caps** are three seeds of a model, not an engine. The rule that folds straight on was counted, not built; its test in `update_cost_model.py` is not written.
- **Dead shares** assume that no file changes twice. With files picked at random, 22 % becomes about 20 *(arithmetic)*.
- **Marked [check]:** SQLite and Cassandra.
- **Not reached:** Dostoevsky; the full text of Lester 2008; Anciaux again. **Not opened:** bLSM (2012), seen only through Luo and Carey.
- **Not found:** query time in Lucene by number of parts, measured with care; bytes written by text search on phones.
- **The formulas count writing only.** Reading for a fold, memory and wear of flash are not in them.
