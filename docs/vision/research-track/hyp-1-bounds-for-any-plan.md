# HYP-1. Bounds that hold for any plan

**Status: Proposed. A question for research, not a design.** Written 24 December 2026 for [S8-T14](../../tasks/S8-T14.md), from the [first researcher's file](sources-1-exact-and-elastic.md). Nothing here is adopted, and no run of the engine stands behind any figure.

**Whose a figure is:** *(source, whole / part / abstract)* is a published figure and how much of its source the researcher read. *(program)* is a researcher's program on invented numbers. *(repo)* is a measurement of this repository. *(proposal)* is the researcher's own choice.

## The hypothesis

The [brief](../reviews/2026-12-24-evidence-product-design-brief.md) (section 2) asks: can posting blocks with small stored bounds, and a cache of decoded lists, replace work only where that is needed? It wants whole-list decoding, block decoding, safe skipping and caching compared. It asks above all whether safe bounds can be computed for the plan that travels with a question, with rounding, ties, filters and groups counted in. It wants a proof that no result of the exact first *k* is ever skipped.

## The question registered

> **Is there one fixed margin, no larger than the plan's own `1 + 2^-16`, with which a bound from a block's largest count and smallest length is never below the binary32 part of any posting of that block, for every plan the specification allows, so that a search that skips by it gives the same answer, bit for bit, as one that reads everything?**

One part above the raised bound refutes it. So does one whole search with another answer.

## The fault that was found

[The store, section 6](../design/store.md#6-bounds) says that `part(largest count, smallest length)`, rounded up, bounds a block for any plan. In real numbers that is right. **Computed plainly in binary32 it is not:** a part can fall by a unit or more when the count grows by one. The count stands above and below the line, and each side is rounded by itself.

The smallest examples *(program; the orchestrator ran the first two again, the author of this page all three)*. The part is that of [SPEC-SCORE](../spec/05-scoring.md): `(W × (N × (k1 + 1))) ÷ (N + k1 × norm)`, each step rounded to nearest even.

| Plan | Posting in the block | Corner of the block | Part of the posting | Corner, plain |
| --- | --- | --- | --- | --- |
| W = 3.707780361175537, k1 = 0 | N = 2 | N = 3 | `0x1.da988c p+1` | `0x1.da988a p+1` |
| W = 2.6296582221984863, k1 = 2.03e-6, b = 0.841, average 200, L = 58 | N = 3 | N = 4 | `0x1.5098cc p+1` | `0x1.5098ca p+1` |
| W = 10.224417686462402, k1 = 1.2, b = 0, L = 2967 | N = 2966 | N = 2967 | `0x1.67c106 p+4` | `0x1.67c104 p+4` |

How often, with invented values *(program; run again by the author, same counts)*:

| Values tried | Tries | A part above the plain corner | Largest excess, in 2^-24 |
| --- | --- | --- | --- |
| k1 = 1.2, b = 0.75, counts to 60 | 400,000 | 0 | none |
| k1 = 1.2, b = 0.75, counts to 20,000 | 400,000 | 0 | none |
| k1 = 1.2, b = 0, counts to 3,000 | 200,000 | 1 | 1.42 |
| k1 = 0 | 200,000 | 14,180 | 3.38 |
| k1 from 2^-20 to 2^-8 | 200,000 | 3,448 | 3.64 |
| The whole range allowed | 400,000 | 41,745 | 3.97 |

*The last row is with the reference model's own part ([bound_margin.py](../../../scripts/research/bound_margin.py), [its test](../../../tests/test_research_bound_margin.py)). The researcher's program gave 48,310 and 4.31 there: it rounded the product of a count and a length, and the model rounds each first, which shows only above 2^24. The other rows are equal in both.*

- **With the default settings it is rare, and it needs a large count.** The program saw none in its 800,000 tries. The tester found 18 in 100 million tries with counts to 20,000: with W = `0x1.a07bf6p+3`, an average of `0x1.85bdbcp+8` and a length of 18,743, a count of 18,742 gives `0x1.c911e2p+4` and the corner's count of 18,743 gives `0x1.c911ep+4` *(the reference model gives these bits; run again at the ruling)*. By the tester's arithmetic on the proof, none is possible with the defaults for a corner count below 794 *(the tester's; not checked again)*. So the first row of the table shows a property and the second was luck. A test with the defaults and small counts would pass and prove nothing. *(Correction at the test: this point said that no case was seen.)*
- **"Rounded up" by one unit is not enough.** The largest excess seen so far is 5.996 units of 2^-24, in the tester's own search (W = `0x1.c6959ep+0`, k1 = `0x1.008536p+3`, b = `0x1.178b18p-7`, average `0x1.063478p-2`, length 568, counts 2,146,099,604 and 2,157,977,896; the reference model gives it). The program's runs gave 3.97. The proof allows up to 8.01.
- **The plan's own bound needs its factor too.** Plain `W × (k1 + 1)` lay below a real part in 26,754 of 400,000 tries *(program)*. SPEC-SCORE-12 raises it by `1 + 2^-16`; with that, 0.
- **No answer of today is wrong through this.** The bounds of section 6 are not built, and nothing in the engine skips by them.

It is registered as [F-114](../failure-register.md) and [VQ-341](../open-questions.md).

## A proof sketch, to be checked by a second reader

**In real numbers.** Let `y = k1 × norm ≥ 0` and `s = k1 + 1`. The part is `W × s × N ÷ (N + y)`. It never falls when N grows. It never rises when L grows, since y grows with L. So the corner bounds every posting, and no number of the plan takes part in choosing it.

**Length, in binary32.** L enters the formula once. Each step from L to the part is one correctly rounded operation, and such a step keeps order. So the smallest length needs no margin. *(Program: 300,000 random plans, no failure.)*

**Count, in binary32.** Let `u = 2^-24`. For one L, the computed y is the same number for all N, and so is s. Four roundings depend on N: `N × s`, `W × …`, `N + y`, and the division. So the computed part lies between the exact `W s N ÷ (N + y)` times `(1 − u)³ ÷ (1 + u)` and the same times `(1 + u)³ ÷ (1 − u)`. The exact value rises with N. Hence:

`computed(N, L) ≤ computed(largest N, L) × ((1 + u) ÷ (1 − u))⁴`, and that factor is below `1 + 8.01 u`.

**Joined.** For a posting (N, L) in a block with largest count N* and shortest length L*: `computed(N, L) ≤ computed(N, L*)` by the step for the length, and `computed(N, L*) ≤ computed(N*, L*) × (1 + 8.01 u)` by the step for the count. *(Written at the test; the step was used and not said.)*

**The margin.** `1 + 2^-20` is `1 + 16 u`. Multiplying by it costs one more rounding, and at least `1 + 14.9 u` is left, more than 8.01.

**What a second reader should look at first:**

1. That no value is so small or so large that a rounding is no longer relative. By the researcher's arithmetic a part lies between about 2^-66 and 2^25 over the allowed ranges.
2. A count above 2^24 is rounded when it becomes binary32. That keeps order, so the proof should hold for the rounded counts.
3. That the engine's kernel does these operations in this order in every build and on every path.
4. The same sketch for a set of pairs in place of one (a *frontier*, below): a pair is left out because another beats it, and that argument fails by the same few units.

## The rest of a plan

From the researcher's section 3.4. These are arguments, not yet a tested whole.

| Feature | Does the bound hold? | The rule |
| --- | --- | --- |
| Best of a group of words | Yes | The group's bound is its largest word bound |
| Sum of groups | Yes, added **in the plan's order** | In another order equal parts fell below in 31,109 of 200,000 tries, in the plan's order in 0 *(program)*. A method that adds in another order needs a margin for it. The design's proof of [how far a score moves](../design/plan-and-scoring.md) gives n − 1 units |
| Title | Yes, on one condition | It is known for the file before its passages are walked, so the exact value is added last. **The condition, found at the test:** the score to beat must come from *finished* files only (or passages of one file are compared without the title). If it comes from an earlier passage of the same file, title added, two unequal parts can become equal sums by rounding, and the better passage is skipped: the score stays right and the passage shown is the wrong one. By the model: W = 3.7, average 200, parts `0x1.726504p+2` (count 5, length 385) and `0x1.726506p+2` (count 2, length 114), a title part near 237. The tester saw it once in 100,000 draws at title weights 64 and 1,024, and never at 1 and 8 |
| Folder, root, rights | Yes, only looser | What stays is a subset |
| Cap for each group | Yes, if the score to beat is the k-th **after** the cap | With k = 2, cap 1, scores 9 and 8 in one group and 5 in another, the uncapped second is 8 and would lose the 5 |
| Equal scores | Yes | In passage order, skip when the bound is at most the k-th score. In any other order, or with a score from elsewhere, only when it is strictly below |
| `score_step`, then a value | Yes | Compare steps. Equal steps must be visited |
| Next page | Yes | A passage already shown must not raise the score to beat |
| Facets, exact totals, `matched_chunks` | **No** | Every match is needed: no skipping, or the number becomes "at least" |
| Weights below zero | Not allowed by the specification | It must stay so |

A bound says that nothing left out could have reached the list. It does not say that all files were indexed, and it does not say that a text is true.

## What is published

- **Closest design.** Grand, Muir, Ferenczi, Lin, [From MaxScore to Block-Max Wand](https://cs.uwaterloo.ca/~jimmylin/publications/978-3-030-45442-5_3.pdf), ECIR 2020, reviewed *(whole)*. Stores every (count, length) pair of a block that could be the largest, so the model may be chosen at search time. 3.4, 2.7 and 1.4 times faster at k = 10, 100 and 1,000, on web collections on a server.
- **The same trap, avoided another way.** Lucene's [BM25Similarity](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/similarities/BM25Similarity.java) *(source, whole)* rewrites the formula "to guarantee monotonicity with both freq and norm without promoting to doubles". Our specification fixes its operations, so rewriting would change bits. The margin takes its place.
- **Nearest paper to the question.** Macdonald, Tonellotto, [Upper Bound Approximations for BlockMaxWand](https://iris.cnr.it//retrieve/handle/20.500.14243/344717/160661/prod_384714-doc_157698.pdf), ICTIR 2017, reviewed *(part)*. What happens when the model or the statistics change after the bounds were made. No word on rounding in the parts read.
- **Closest in size.** Fontoura and others, [Evaluation Strategies for Top-k Queries](https://www.vldb.org/pvldb/vol4/p1213-fontoura.pdf), PVLDB 2011, reviewed *(part)*. About 200,000 documents on a server: MaxScore 1.12 times faster on short queries, and WAND **slower** than reading everything (0.90). *(At the test: these are ratios of rounded times in a later survey. The paper's own 193, 169 and 206 give 1.14 and 0.94.)*
- **Large collections.** Ding, Suel, [Block-Max Indexes](https://research.engineering.nyu.edu/~suel/papers/bmw.pdf), SIGIR 2011, reviewed *(part)*: 225.7 ms for everything, 77.6 with WAND, 27.9 with block bounds. The stored bounds are finished scores, so they serve one setting only.
- **Bounds made at question time.** Dimopoulos and others, [Block-Max Indexes](https://research.engineering.nyu.edu/~suel/papers/bmm.pdf), WSDM 2013, reviewed *(part)*: for lists up to 2^15 postings, under 0.5 ms a query.

**Contradictions, kept.**

- *WAND or MaxScore.* Block-max WAND won in 2011. MaxScore won above k = 100 in [a study of 2019](https://research.engineering.nyu.edu/~suel/papers/daat-ecir19.pdf) (reviewed, *nearly whole*). Lucene moved to MaxScore in 2022, by [a vendor's own account](https://www.elastic.co/search-labs/blog/more-skipping-with-bm-maxscore) *(whole)*.
- *Do block bounds help MaxScore?* Yes in the 2013 paper. No in the 2019 study (5.29 ms with them, 4.27 without).
- *Does skipping survive other weights?* With BM25, yes. With learned weights both skipping methods were slower than reading everything (619 and 681 ms against 553) in [Wacky Weights](https://arxiv.org/pdf/2110.11540), 2021, a preprint *(part)*. Our plans carry their weights with them, so this is a warning for us.

## What was not found

After the researcher's 19 searches with one general search service, in English (among them: rounding and upper bounds in pruning; bounds at question time from count and length pairs; pruning on small collections; the effect of k1 and b on WAND and MaxScore; pruning with a filter; a cap for each group), no published work was found that:

1. tests exact skipping with binary32 scores equal in every bit on every machine;
2. says how tight bounds stay when k1, b and the weights change with each question over a whole allowed range;
3. measures exact skipping on some thousands to a few hundred thousand passages on a phone;
4. measures skipping together with a folder filter or a cap for each group.

One service and no library access: **an absence here is weak evidence.** [Two papers on search on phones](sources-1-exact-and-elastic.md#5-not-found-not-opened-and-the-searches) could not be opened.

## What the design already holds

- [The store, 6](../design/store.md#6-bounds): one row for each block of 128 postings, with the largest count and smallest length, in a file that can be made again. "Not built in phase 2 by default." The [five-year judgement](../reviews/2026-12-24-five-year-durability.md) (choice 26) notes that the [roadmap](../gap-and-roadmap.md) lists bounds among what phase 2 delivers.
- [Scoring](../spec/05-scoring.md): SPEC-SCORE-12, the bound from the plan alone, raised by `1 + 2^-16`.
- **When stored bounds would be started:** a million items where questions without facets pass 50 ms ([commerce](../design/commerce.md)); a leaf over half its time in lists that cannot reach the score to beat ([an instance among others](../design/instance-among-others.md)).
- The cache of decoded lists, with a ceiling of 8 MiB ([memory](../design/memory-and-handle.md)); a block decoder only together with bounds, and one thread for a question over one index ([the machine](../design/machine.md)).
- [Research](../research.md) already names WAND, MaxScore and Lucene's change of 2022.

**Not there:** the failure in the count, the size of the margin, the rules for cap, title and ties in one place, and skipping by the plan's bound alone.

## Does skipping pay? Counts, not times

100,000 invented passages, 40 questions a row, k1 = 1.2, b = 0.75, blocks of 128. Each cell: share of postings scored / share of blocks touched. "Local": folders of 200 passages share words. Every answer equalled the exhaustive one. *(Program; its three runs were made again by the author, same figures.)*

| Question | k | The plan's bound, nothing stored | One pair a block (section 6) | Every pair that could win |
| --- | --- | --- | --- | --- |
| 1 word, local | 10 | 100 / 100 % | 78 / 78 % | **16 / 16 %** |
| 1 word, local | 100 | 100 / 100 % | 91 / 91 % | 47 / 47 % |
| 1 word, not local | 10 | 100 / 100 % | 100 / 100 % | 23 / 23 % |
| 2 words, local | 10 | 18 / 59 % | 18 / 58 % | 15 / 55 % |
| 3 words, local | 10 | **15 / 53 %** | 14 / 52 % | 12 / 51 % |
| 3 words, local | 100 | 26 / 77 % | 26 / 77 % | 24 / 77 % |
| 3 words, not local | 100 | 29 / 95 % | 28 / 94 % | 25 / 93 % |
| 5 words, local | 10 | 12 / 50 % | 11 / 50 % | 10 / 49 % |
| 3 words, local, 5,000 passages | 100 | 69 / 99 % | 68 / 99 % | 64 / 98 % |

- For several words the plan's own bound does nearly all the work, and it needs no stored byte.
- For one word it does nothing. Section 6's single pair does little. Only the full set of pairs helps (6 to 8 a block on average, at most 43).
- What is saved is scoring, hardly decoding.
- The engine keeps 100 candidates by default, so the rows with k = 100 are its own.
- Words were drawn independently, without titles or word groups. Real questions join words that go together.

**Against a time.** A question for one common word over 100,000 files took 770 µs at the median on a Mac with other work running *(repo, [measured baseline](../../measured-baseline.md))*. So on one index of phone size there is under a millisecond to win. The gain, if any, is for a million items, for many indexes at once, or for energy, which nobody here has measured.

## The candidates

All marks below are the researcher's **proposals** unless a source is named. In all of them the answer must equal the exhaustive one in every bit, and one wrong answer stops the candidate.

### 1a. The margin, proved and tested

- **Mechanism:** store counts and lengths, compute at question time, raise by `1 + 2^-20` a word.
- **Smallest refutation:** a program over the specification's reference model: random plans over the whole allowed range with the corners forced (k1 = 0, k1 = 2^-20, b = 0, counts above 2^24); all blocks of up to four postings with small counts; then whole searches with caps, titles, folders, steps and cursors. The first part is [bound_margin.py](../../../scripts/research/bound_margin.py).
- **Baseline:** the plain corner. It **must fail** the same test. A test that cannot fail proves nothing.
- **Data and licence:** invented, fixed seed; the repository's own.
- **Pass:** no failure in 10^8 parts and 10^5 whole searches, and the sketch checked by a second reader. **Stop:** a part above the raised bound, or a feature that needs more than `1 + 2^-16`.
- **Cost:** a few hundred lines and minutes to hours of one machine *(a guess)*.
- **The maintainer's before it starts:** nothing. Naming the factor in the design is VQ-341.

### 1b. Skipping by the plan alone, on today's lists

- **Mechanism:** MaxScore. Words whose bounds together cannot reach the k-th score bring no candidates; they are looked up only for passages the others bring.
- **Smallest refutation:** the counting program with word groups and titles, over texts that may be shared, at depth 100. Then a prototype in the scorer.
- **Baseline:** the present scorer **after** [A1](../tasks/A1-prepared-kernel.md) has moved the logarithm out of the loop. Otherwise part of the gain is A1's.
- **Data and licence:** the invented collection. Later an extract of Wikipedia, whose terms nobody here has read yet.
- **Pass:** at depth 100 and 100,000 passages the median of questions of 2 to 5 words at least 30 % lower on Mac and phone; one-word questions at most 3 % slower; the same at 5,000 passages. **Stop:** any size where the median question is over 3 % slower and no simple rule on list length avoids it.
- **Cost:** `matched_chunks` becomes "at least", or skipping stays off when it is asked for.
- **The maintainer's before it starts:** nothing for the counting. A phone for the times, a download for the extract, and what a count may say before anything ships ([VQ-344](../open-questions.md)).

### 1c. A folder as a run of passage numbers

- **Mechanism:** passages lie in path order, so a folder is one run. Two binary searches in each decoded list find its ends. Work follows the folder asked, not the collection. No bound is needed.
- **Smallest refutation:** count postings visited for folders of 0.1, 1, 10 and 100 % of an invented tree.
- **Baseline:** today's test of each match. **Data:** invented.
- **Pass:** visited postings within 5 % of those inside the run, and time for a 1 % folder at most a quarter of today's after decoding. **Stop:** decoding is over 80 % of the time there; then it waits for a directory of blocks.
- **Cost:** small. **The maintainer's:** nothing for the counting.

### 1d. More pairs, for long lists only

- **Mechanism:** one-word questions on common words are where one pair is weak. Keep up to four pairs a block, merging neighbours.
- **Smallest refutation:** the counting program with 1, 2, 4 and all pairs over real distributions of lengths and counts.
- **Baseline:** one pair, **and** bounds made at question time by one pass over the decoded list, which the cache could keep.
- **Data:** counts and lengths of an index the repository can make itself.
- **Pass:** four pairs keep 90 % of the full saving; bounds under 1 % of the index; one-word questions at 1,000,000 passages score under a third. **Stop:** bounds made at question time do as well. Then nothing is stored.
- **Cost:** a new derived file. **The maintainer's before anything ships:** the format step.

## Not to be built, and what would reopen it

For one index of phone size:

| Do not build | Why | What reopens it |
| --- | --- | --- |
| WAND with pivots, or blocks of varying size | Slower on the one small index published; Lucene left it | MaxScore fails 1b's marks where WAND would pass |
| Lists in order of score, or stored final scores | k1, b, average and weights arrive with the question | Plans with one fixed setting only |
| Section 6's single pair, for questions of several words | It added at most a few points over storing nothing *(program)* | Real questions that score over 60 % under 1b and under 30 % with block bounds, at depth 100 |
| A new list codec for speed | The [survey's](https://arxiv.org/pdf/1908.10598) gains (*part*) are parts of a nanosecond an integer, on x86, on lists over 4,096 entries. The cache keeps decoded lists already | Decoding is over a third of a **first** question's time on a phone |
| Threads inside one question under a millisecond | Published gains are for questions of 10 to 200 ms | Questions of that length on a real library |
| A cache of blocks in place of whole lists | 77 to 99 % of blocks were touched at depth 100 *(program)* | After 1d, or where lists pass the 8 MiB ceiling |

## The order to try them

1. **1a, now.** It needs no decision, download or phone. Right or wrong, it corrects a sentence of the design, and everything else here stands on it.
2. 1c's counting, then 1b's counting. Both are programs on invented data.
3. 1b in the engine, after A1.
4. 1d, only if one-word questions on very common words are shown to matter at a million items.

*31 December 2026: the proof sketch was read a second time, by a model of the same family, and a counter-example was searched for: [a second reading](hyp-1-a-second-reading.md). The registration above is unchanged.*
