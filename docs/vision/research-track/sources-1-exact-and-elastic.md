# Research 1 of 3: finding the first k exactly with less work, and work that grows with the question

*Researcher one of three for [S8-T14](../../tasks/S8-T14.md), 24 December 2026. The text below stands as the researcher wrote it; only paths outside the repository were changed: the programs' new places are named, and where a sentence says they are not in the repository, that was so when it was written. This line was added.*

For task S8-T14, hypotheses HYP-1 and HYP-4. Written 24 December 2026 by one model (`claude-opus-5-6`). Reading, four small programs with invented numbers, and nothing else: no engine code was run and no time was measured.

**Labels.** [PR] peer reviewed. [PP] preprint. [V] a vendor's or project's own page, source or measurement. "Whole", "part" and "abstract" say what I read. Lines marked *my inference* are mine, not a source's. Engine facts come from the repository's design pages and code.

**The answer in short**

1. **A bound can hold for every plan the specification allows, if it stores counts and lengths and not scores.** But the bound in store.md section 6, computed plainly in binary32, can lie below a real score. The smallest case found: k1 = 0, counts 3 and 2. "Rounded up" must mean a fixed margin. `1 + 2^-20` a word is enough (section 3).
2. **Most of the possible saving on questions of several words needs nothing stored.** On an invented collection of 100,000 passages the bound `W × (k1 + 1)`, known from the plan, cut the scored postings of three-word questions to 15–18 % at k = 10. The bounds of store.md section 6 cut them to 14–15 %. For one-word questions only a richer stored bound helped.
3. **The published gains come from tens of millions of documents.** The one paper found that measures a collection near ours (about 200,000 documents) reports 1.12 times faster for MaxScore on short queries, and WAND slower than reading everything.

---

## 1. Related work

"Here" means: could it be repeated on a Mac and a phone.

### 1.1 Safe skipping

| Work | Assumes | Reports | Data; how it counted | Here | Difference from this design |
|---|---|---|---|---|---|
| Fontoura et al., [Evaluation Strategies for Top-k Queries over Memory-Resident Inverted Indexes](https://www.vldb.org/pvldb/vol4/p1213-fontoura.pdf), PVLDB 4(12), 2011 [PR], part | In memory; weights from an advertising system, not BM25; k = 30 in the table quoted | Small index, short queries: DAAT 0.19 ms, MaxScore 0.17 (1.12×), WAND 0.21 (0.90×). Large index, short queries: 3.58, 1.58 (2.27×), 1.90 (1.88×). Term-at-a-time beats document-at-a-time on the small index. The table as reprinted in the survey below. *(At the test: the paper's own times for the small index, 193, 169 and 206, give 1.14× and 0.94×.)* | Private ads: about 200,000 (269 MB) and over 3 million (3.2 GB); 16,181 short queries, 4.26 terms on average. Xeon L5420, 8 GB, index preloaded, mean of three runs; postings not scored also counted | Method yes, data no | **Closest in size.** No bit-equality, no weights that change |
| Tonellotto, Macdonald, Ounis, [Efficient Query Processing for Scalable Web Search](https://www.dcs.gla.ac.uk/~craigm/publications/fnt-efficient-query-processing.pdf), Foundations and Trends in IR, 2018 [PR survey], part | Web search | "WAND is not helpful in reducing the response times of any kind of query on small indexes". With language-model scores Petri et al. 2013 (second hand) evaluated 20 % of postings at k = 10 and almost all at k = 1,000, against BM25 skipping over 90 % | Survey | – | – |
| Ding, Suel, [Faster Top-k Document Retrieval Using Block-Max Indexes](https://research.engineering.nyu.edu/~suel/papers/bmw.pdf), SIGIR 2011 [PR], part | BM25, final scores stored per block, in memory, k = 10 | TREC 2006 queries: everything 225.7 ms, WAND 77.6, BMW 27.9. Decoded integers 9.36, 6.27 and 2.64 million; documents evaluated 3.8 million, 178,391 and 21,921. Bounds about 400 MB beside 8,759 MB. With ordered documents BMW 8.89 ms | Gov2; 1,000 queries of each log; one core at 2.27 GHz | Not the data (licensed) | Stores finished scores, so one plan only |
| Chakrabarti, Chaudhuri, Ganti, [Interval-Based Pruning](https://microsoft.com/en-us/research/wp-content/uploads/2016/02/FinalProceedings_Top_IREngines.pdf), ICDE 2011 [PR], part (introduction) | Compressed blocks, monotone combination, Boolean filter allowed | Found block bounds independently. Skipping documents saves scoring only; skipping blocks saves decoding too | Not read | – | Term scores stored ready made |
| Dimopoulos, Nepomnyachiy, Suel, [Optimizing Top-k Document Retrieval Strategies for Block-Max Indexes](https://research.engineering.nyu.edu/~suel/papers/bmm.pdf), WSDM 2013 [PR], part | As above; blocks by document id | BMW 27.44 ms to BMM-NLB 14.64. Stored bounds 2.76 GB, about 30 % of the index. **Bounds made at question time** for lists up to 2^15 postings: under 0.5 ms a query. One-byte bounds, always rounded up | Gov2, one core | Method yes | Shows that short lists need no stored bound |
| Macdonald, Tonellotto, [Upper Bound Approximations for BlockMaxWand](https://iris.cnr.it//retrieve/handle/20.500.14243/344717/160661/prod_384714-doc_157698.pdf), ICTIR 2017 [PR], part | Asks what happens when model, parameters, statistics or lists change after bounds were made | Bound from the block's largest count only. BM25, k = 20: WAND 58.67 ms, BMW with exact bounds 38.71, with approximate ones 49.27. DLH13: 163.97, **worse** than WAND's 139.67 | ClueWeb12-B13, 50 million; 5,000 queries; in memory, one core | Method yes | Nearest paper to HYP-1's question. No word on rounding in the parts read |
| Grand, Muir, Ferenczi, Lin, [From MaxScore to Block-Max Wand](https://cs.uwaterloo.ca/~jimmylin/publications/978-3-030-45442-5_3.pdf), ECIR 2020 [PR], whole | Score rises with count, falls with length; no negative score. Stores **every (count, length) pair that could be the largest** in a block, so the model may be chosen at search time | ClueWeb09b, TREC 2005 queries: 3.4×, 2.7× and 1.4× at k = 10, 100 and 1,000. Indexing 5.7–7.6 % slower. The hit count is no longer exact | Gov2, ClueWeb09b, ClueWeb12-B13; warm cache, one thread, 1 TB server | Lucene runs on a Mac; ClueWeb needs a licence | **Closest published design.** The formula was rewritten to be monotone |
| Mallia, Siedlaczek, Suel, [An Experimental Study of Index Compression and DAAT Query Processing Methods](https://research.engineering.nyu.edu/~suel/papers/daat-ecir19.pdf), ECIR 2019 [PR], nearly whole | Mapped file, warmed; BM25 | Gov2, URL order, k = 10: MaxScore 4.27 ms, WAND 5.68, BMM 5.29, BMW 3.12, VBMW 1.91. MaxScore wins above k = 100 and on long queries. Random order almost 3× slower | Gov2, ClueWeb09B; i7-4770 | PISA runs on a Mac (not tried) | – |
| Mallia, Porciani, [Faster BlockMax WAND with Longer Skipping](https://par.nsf.gov/servlets/purl/10171670), ECIR 2019 [PR], part (opening pages) | BMW family | Up to 37 % faster on short queries | – | – | – |
| Bortnikov, Carmel, Golan-Gueta, [Top-k Query Processing with Conditional Skips](https://archives.iw3c2.org/www2017/proceedings/companion/p653.pdf), WWW 2017 Companion [PR], most | Additive score, lists in memory | One term, k = 1,000, Wikipedia: 187,437 evaluations to 3,667, but 26.56 ms to 2.15. The simple version "does not require any additional data structures". Mean skip for 5 terms 1.42 postings | Wikipedia 4.3 million, ClueWeb09B; 100 private queries for each length | Wikipedia yes, queries no | Counts evaluations apart from time |
| Mallia, Siedlaczek, Suel, [Fast Disjunctive Candidate Generation Using Live Block Filtering](https://par.nsf.gov/servlets/purl/10519415), WSDM 2021 [PR], part | One-byte bounds, vector instructions, a starting threshold | k = 10, TREC 2005, Gov2: MaxScore 1.64 ms, VBMW 1.57, Range-MaxScore 0.46 | i7-7820X, lists mapped, one core | PISA | Quantized scores: not bit-equal to BM25 |
| Siedlaczek, Mallia, Suel, [Using Conjunctions for Faster Disjunctive Top-k Queries](https://par.nsf.gov/servlets/purl/10519413), WSDM 2022 [PR], opening pages | Stored intersections of lists | No figure taken | – | – | Needs a query log |
| Gou et al., [Beyond Quantile Methods](https://arxiv.org/pdf/2412.10701), 2024 [PP], opening pages | Stored k-th scores of terms and term groups | An estimate that is too high forces a second run | – | – | Stored scores are tied to one plan |
| Mallia, Suel, Tonellotto, [Faster Learned Sparse Retrieval with Block-Max Pruning](https://arxiv.org/pdf/2405.01117), SIGIR 2024 [PR], most | Learned weights, integers | SPLADE, k = 10, exact: MaxScore 120.6 ms, BMW 614.2, BMP 10.5. Block bounds 0.9–30 GB raw | MS MARCO, 8.8 million; one thread, 512 GiB | Method yes | Impacts fixed at index time |
| Mackenzie, Trotman, Lin, [Wacky Weights](https://arxiv.org/pdf/2110.11540), 2021 [PP], part | Weights from a model | With SPLADEv2 WAND 619 ms and BMW 681 were **slower than reading everything (553)** | MS MARCO, k = 1,000 | Yes | A warning: this engine's plan may bring any weights |

### 1.2 Stopping early and going on

| Work | Assumes | Reports | Data; how it counted | Here | Difference |
|---|---|---|---|---|---|
| Lin, Trotman, [Anytime Ranking for Impact-Ordered Indexes](https://cs.uwaterloo.ca/~jimmylin/publications/Lin_Trotman_ICTIR2015.pdf), ICTIR 2015 [PR], part | Lists in order of an 8-bit score fixed at index time | Reading postings up to 10 % of the collection's size balances quality and time. Budget in postings, because asking the clock costs too much | ClueWeb09b, ClueWeb12-B13 | Code open | Not exact, and a new k1 or weight breaks the order |
| Mackenzie, Petri, Moffat, [Anytime Ranking on Document-Ordered Indexes](https://arxiv.org/pdf/2104.08976), accepted to TOIS 2021 [PR], about three quarters | Documents grouped by topic; bounds per term and range for fixed k1 and b | Ranges visited from the most promising. Exact once the rest cannot beat the k-th score. Stopped early, overlap (RBO) with the exact list 0.348 after 1 range, 0.820 after 10, 0.989 after 50. A clock call about 2.5 µs, asked once a range | ClueWeb09B, 123 ranges; 512 GiB server | Code open | **Closest to HYP-4.** No certificate in the answer and no continuation in the parts read |
| Zhang, [Top-K Is Not a Budget for Hybrid Retrieval](https://arxiv.org/pdf/2609.15143), 14 September 2026 [PP], whole | Two finished rankings that can be read on, joined by reciprocal rank | A budget of reads goes in; **the exact first part of the full list** comes out. Exact first 20 on TREC-DL 2019: median 311 reads, p95 196,410 | 770 public queries, replayed; reads counted | Yes | The certified prefix is published, at the joining step and not inside word lists |
| Sui, Tang, [Certify the Decision, Not Every Score](https://arxiv.org/pdf/2610.14996), October 2026 [PP], abstract | Costly evaluations, not search | Exact choice after 630 of 3,150 evaluations | Two public matrices | – | General method |
| Deshpande, Swaminathan, [Hierarchical BM25](https://arxiv.org/pdf/2608.00229), July 2026 [PP; authors at IBM Research], part | One billion documents, 400 GB flat | Gives up exactness; 0.83–0.92 of the score at 5–10 % of clusters. "A direct comparison against … BlockMax-WAND" is left open | Own machines | No | The opposite trade |
| Qin, Yu, Chang, [Diversifying Top-K Results](https://arxiv.org/pdf/1208.0076), PVLDB 5(11), 2012 [PR], abstract | Similarity between results | Any top-k method that streams or bounds can be extended with an exact stop condition | enwiki, reuters | – | The nearest to group caps; a cap by label is the easier case |

### 1.3 Lists, caches, threads, small machines

| Work | Reports | Data; how it counted | Bearing |
|---|---|---|---|
| Pibiri, Venturini, [Techniques for Inverted Index Compression](https://arxiv.org/pdf/1908.10598), ACM Computing Surveys 2020 [PR], part | Gov2, ns an integer: VByte with vector decoding 0.96, partitioned Elias-Fano 0.76, QMX 0.80, Roaring 0.50, interpolative 5.06. Bits: 8.81, 3.12, 5.12, 6.63, 2.94. Turning gaps into numbers alone costs 0.5 ns. **OR query: VByte 54.4 ms, Roaring 3.7** | Only lists over 4,096 entries; no counts, no scoring; mapped file, warm; i9-9900K | The OR gain is for sets, not ranking. No ARM machine |
| Zhang, Long, Suel, [Performance of Compressed Inverted List Caching](https://archives.iw3c2.org/www2008/papers/pdf/p387-zhangA.pdf), WWW 2008 [PR], part | The best codec depends on the ratio of disk to decoding speed. Up to 20 MB/s the smallest wins, above that the fastest | 7.39 million pages, Excite queries; compressed 64 KB blocks cached | Caches compressed blocks to save disk. This engine caches decoded lists to save decoding |
| Lemire, Boytsov, [Decoding billions of integers per second](https://arxiv.org/pdf/1209.2137) [PP copy], abstract; Lemire, Kurz, Rupp, [Stream VByte](https://arxiv.org/pdf/1709.08990) [PP copy], abstract; Lemire et al., [Roaring](https://arxiv.org/pdf/1709.07821) [PP copy], abstract | Stream VByte: over 4 billion gap-coded integers a second at 3.4 GHz | x86 desktop | Speeds of decoding alone |
| Jeon et al., [Adaptive Parallelism for Web Search](https://microsoft.com/en-us/research/wp-content/uploads/2016/02/paper-37.pdf), EuroSys 2013 [PR], part | Threads per query chosen by load: mean and p95 over 50 % lower at light or moderate load, no change at high load. Parallel search reads more of the index | Bing servers, production load | Answers judged by "relevance", not by equality |
| Kim et al., [Delayed-Dynamic-Selective Prediction](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/samehe-wsdm2015.dds_.prediction.pdf), WSDM 2015 [PR], abstract | Start on one thread, predict after a short delay, then add threads. Throughput over 70 % better | Simulation from Bing times of 10–200 ms | For queries a hundred times longer than ours |
| Lin, [Full-Text Searchable Wikipedia on a Raspberry Pi](https://cs.uwaterloo.ca/~jimmylin/publications/Lin_JCDL2015.pdf), JCDL 2015 [PR, short], whole | 1.04 s a query over wifi; 2.7 W while searching | 12 GB of text, 512 MB of memory | The only small-device lexical measurement I could open |
| Lin, Yang, [The Impact of Score Ties on Repeatability](https://cs.uwaterloo.ca/~jimmylin/publications/Lin_Yang_SIGIR2019.pdf), SIGIR 2019 [PR], whole | Ties broken by an outside id: BM25 18–23 % slower, tweets 26 % | Lucene, one thread, warm, five trials | This engine numbers passages in key order, so it gets the stable order without the lookup |

### 1.4 Industry sources, read as code or documents [V]

| Source | What it does |
|---|---|
| Lucene, [BM25Similarity](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/similarities/BM25Similarity.java) (whole) | The comment says the usual form is rewritten as `1 − 1 / (1 + freq × 1/norm)` "to guarantee monotonicity with both freq and norm without promoting to doubles". **The same trap as in section 3, avoided by another formula** |
| Lucene, [CompetitiveImpactAccumulator](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/codecs/CompetitiveImpactAccumulator.java), [MaxScoreCache](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/MaxScoreCache.java) (whole), [Similarity](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/similarities/Similarity.java) (part) | Keeps the frontier of pairs and scores them at question time. The contract demands a score that never falls with count nor rises with length |
| Lucene, [MathUtil.sumUpperBound](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/util/MathUtil.java) (method), [WANDScorer](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/WANDScorer.java) (part), [LUCENE-8658](https://issues.apache.org/jira/browse/LUCENE-8658), [LUCENE-8177](https://issues.apache.org/jira/browse/LUCENE-8177) | Raises sums because the order of adding differs. Turns bounds to integers, rounding the threshold down and the maxima up. The issues show that this was a source of bugs |
| Lucene, [TopScoreDocCollector](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/TopScoreDocCollector.java) (most) | Asks for the next float above the k-th score because equal scores lose by number; across threads only when the numbers allow it. Once it skips, the total is "at least". A next page (`after`) walks the lists again from the start |
| Lucene, [MaxScoreBulkScorer](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/MaxScoreBulkScorer.java) (part); Elastic, [More skipping with block-max MAXSCORE](https://www.elastic.co/search-labs/blog/more-skipping-with-bm-maxscore), 2023 (whole) | **Lucene moved from block-max WAND to block-max MaxScore in July 2022** for its lower overhead |
| Elastic, [Magic WAND](https://www.elastic.co/blog/faster-retrieval-of-top-hits-in-elasticsearch-with-block-max-wand), 2019 (whole) | A first version stored no bounds, because BM25 is bounded by itself: 40 % to 13× faster. Stored pairs then gave 3–7× on one term, and −8 % (slower) to 15× on OR. Facets switch skipping off |
| Tantivy, [serializer.rs](https://raw.githubusercontent.com/quickwit-oss/tantivy/main/src/postings/serializer.rs), [bm25.rs](https://raw.githubusercontent.com/quickwit-oss/tantivy/main/src/query/bm25.rs), [skip.rs](https://raw.githubusercontent.com/quickwit-oss/tantivy/main/src/postings/skip.rs), [block_segment_postings.rs](https://raw.githubusercontent.com/quickwit-oss/tantivy/main/src/postings/block_segment_postings.rs), [block_wand_union.rs](https://raw.githubusercontent.com/quickwit-oss/tantivy/main/src/query/boolean_query/block_wand_union.rs) (part) | Stores **one** pair a block, the best under the average length of that segment when written. At question time the average is over all segments. See 3.5 |
| Vespa, [Using WAND](https://docs.vespa.ai/en/using-wand-with-vespa.html), [feature tuning](https://docs.vespa.ai/en/performance/feature-tuning.html) (part) | WAND's inner score is a plain weighted sum and "cannot be overridden"; the answer is "the same or almost the same" as the full one |
| SQLite, [FTS5](https://www.sqlite.org/fts5.html) (part) | Sorting by `rank` may be faster when the caller stops early. The parts read say nothing of bounds or skipping |

---

## 2. Settled, disputed, unmeasured

### Settled
- Skipping with true bounds returns the exact list. With BM25, tens of millions of documents and small k it saves much: about 3 to 17 times against reading everything in the two studies that report both (Ding and Suel; Grand et al.).
- The gain shrinks as k grows. Lucene's falls from 3.4× to 1.4× between k = 10 and 1,000.
- Stored **final scores** serve one set of parameters. Stored **(count, length) pairs** serve any score that rises with count and falls with length.
- Document order matters: similar documents side by side help both size and skipping.
- Facets and exact totals need every match, so they switch skipping off.

### Disputed
- **WAND or MaxScore.** Block-max WAND won in 2011. MaxScore won above k = 100 in 2019. Lucene moved to MaxScore in 2022 (a vendor's own benchmark). In 2021 the two were level at k = 10 once both had quantized scores and a good starting threshold.
- **Do block bounds help MaxScore?** Yes by the 2013 paper (BMM ahead of BMW). No by the 2019 study (BMM 5.29 ms, MaxScore 4.27).
- **Does skipping survive other weights?** With BM25, yes. With learned weights BMW was slower than reading everything. So a claim made under default weights says nothing about weights that arrive with the question.
- **Vector-friendly codecs.** All agree that decoding is faster. But the document-at-a-time study picked its codec for a balance of size and speed, and none here was measured on ARM.

### Nobody seems to have measured
No published work found, after the searches in section 5, that does any of these:
1. Exact skipping with **binary32 scores equal in every bit** on every machine, as a tested property.
2. How tight bounds stay when k1, b and weights **change with each question**, over the whole allowed range.
3. Exact skipping on **thousands to a few hundred thousand passages on a phone**. Fontoura's small index is the nearest: a server, private data.
4. Skipping together with a **path-prefix filter** or a **cap by group**.
5. An answer from word lists that is stopped by a budget and carries both a proof of what is final and **a token to go on from there**. The proof exists for joined rankings (Zhang 2026).
6. Exact search that gives back memory under pressure **while proving the answer unchanged**.

These are absences in my search, not claims that nobody did it.

---

## 3. Can a bound stored at index time hold for every plan?

**Yes for what is stored, no for the plain calculation with it.** Four conditions make it hold:
1. the block keeps its largest count and smallest length (or the frontier of pairs);
2. the bound is raised by a fixed margin;
3. sums are added in the plan's order, or raised for the order;
4. ties, caps and counts are treated as in 3.4.

### 3.1 What the engine computes
SPEC-SCORE, in binary32, each step rounded to nearest even: `s = k1 + 1`, `norm = (1 − b) + (b × L) ÷ A`, `part = (W × (N × s)) ÷ (N + k1 × norm)`. The plan may bring k1 = 0 or 2^-20..16, b = 0 or 2^-20..1, an average 2^-10..2^32 and a weight 2^-20..2^20.

### 3.2 In real numbers: proof
With `y = k1 × norm ≥ 0`, `part = W × s × N ÷ (N + y)`. It never falls when N grows, since its derivative in N is `W s y ÷ (N + y)² ≥ 0`. It never rises when L grows, since y grows with L when k1 and b are not negative. So for every posting (N, L) of a block, `part(N, L) ≤ part(largest N, smallest L)`. Neither k1, b, A nor W takes part in choosing the pair, so it serves **every** allowed plan. This is the claim of store.md section 6, and it is right in real numbers.

### 3.3 In binary32: a counterexample, then a proof with a margin
**Length is safe.** L enters once. Each step from L to `part` is one correctly rounded operation, which keeps order. So the smallest length needs no margin. (300,000 random plans over the allowed range: no failure.)

**Count is not.** N stands above and below the line. Both sides are rounded apart, so the quotient can fall by a unit or more when N grows.

| Plan | Posting in the block | Corner | Part of the posting | Corner, plain binary32 |
|---|---|---|---|---|
| W = 3.707780361175537, k1 = 0 | N = 2 | N = 3 | `0x1.da988c p+1` | `0x1.da988a p+1` |
| W = 2.6296582221984863, k1 = 2.03e-6, b = 0.841, A = 200, L = 58 | N = 3 | N = 4 | `0x1.5098cc p+1` | `0x1.5098ca p+1` |
| W = 10.224417686462402, k1 = 1.2, b = 0, L = 2967 | N = 2966 | N = 2967 | `0x1.67c106 p+4` | `0x1.67c104 p+4` |

How often (invented values):

| Values tried | Tries | Real part above the plain corner | Largest excess, in 2^-24 |
|---|---|---|---|
| k1 = 1.2, b = 0.75, counts to 60 | 400,000 | 0 | – |
| k1 = 1.2, b = 0.75, counts to 20,000 | 400,000 | 0 | – |
| k1 = 1.2, b = 0, counts to 3,000 | 200,000 | 1 | 1.42 |
| k1 = 0 | 200,000 | 14,180 | 3.38 |
| k1 from 2^-20 to 2^-8 | 200,000 | 3,448 | 3.64 |
| The whole allowed range | 400,000 | 48,310 | 4.31 |

*Correction at the join (orchestrator, 24 Dec 2026): with the reference model's own part ([bound_margin.py](../../../scripts/research/bound_margin.py)) the last row is 41,745 and 3.97. The model rounds a count and a length to binary32 before it uses them, and this file's program rounded their product; the two differ only where a count or a length lies above 2^24. Every other row is equal ([the comparison](../../tasks/S8-T14-report-c.md)).*

A test with default parameters would therefore pass and prove nothing.

**The plain term bound fails too.** `W × (k1 + 1)` lay below a real part in 26,754 of 400,000 tries (worst 2.81 × 2^-24), for example W = 3.302381992340088, k1 = 0, N = 3. SPEC-SCORE-12 is safe because of its factor `1 + 2^-16`: no failure with it.

**The margin, proved.** Let `u = 2^-24`. For one L, y is the same number for all N. A part has four roundings that depend on N: `N × s`, `W × …`, `N + y` and the division. So the computed part of N lies between the exact value of `W s N ÷ (N + y)` times `(1 − u)³ ÷ (1 + u)` and times `(1 + u)³ ÷ (1 − u)`. The exact value rises with N. Hence

`computed(N, L) ≤ computed(largest N, L) × ((1 + u) ÷ (1 − u))⁴`, and that factor is below `1 + 8.01 × 2^-24`.

Multiplying the corner by `1 + 2^-20` (16 units, one more rounding) covers it: at least `1 + 14.9 × 2^-24` remains. No value in the allowed ranges reaches underflow or overflow: a part is at least about 2^-66 and at most about 2^25. A count above 2^24 is itself rounded when it becomes binary32, but that keeps order too, so the proof holds for the rounded counts. In all 1,800,000 tries none passed the raised corner.

**A frontier needs the same margin.** A pair is left out because another has a count at least as large and a length at least as small. That argument fails by the same few units.

**What follows for the documents.** "Rounded up" in store.md section 6 should name the factor. Rounding the last operation up by one unit is not enough: excesses of over 4 units of 2^-24 were seen *(correction at the join: 3.97 at most with the reference model's part; "over 4" rests on this file's own formula; one unit is not enough either way)*. A design may use `1 + 2^-20` a word, or lean on the `1 + 2^-16` of SPEC-SCORE-12 for the whole plan, but must say which.

### 3.4 The rest of the plan

| Feature | Does the bound hold? | Rule |
|---|---|---|
| Other k1, b, average, weight | Yes, 3.2 and 3.3 | Compute at question time |
| Best of a group | Yes | Group bound = largest word bound: `max` keeps order |
| Sum of groups | Yes, **in the plan's order** | Correctly rounded addition keeps order, so bounds added in the plan's order never fall below the score (200,000 tries: 0). Equal parts added in another order fell below in 31,109. MaxScore adds in another order, so it needs a margin; the design's own proof gives n − 1 units |
| Title part | Yes | It is known for the file before its passages are walked, so add the exact value last. It goes to the best passage. If a passage with bound + title at or below the k-th score is skipped, then whichever passage takes the title scores no more, so nothing is lost. *(Correction at the test: the score is not lost, but the better passage can be, when the k-th score comes from the same file with its title added. See the condition in [HYP-1](hyp-1-bounds-for-any-plan.md).)* |
| Path prefix, root, labels | Yes, only looser | The kept passages are a subset. Prefix and root are a **run of passage numbers**: go straight to it, no bound needed |
| Group cap | Yes, if the score to beat is the k-th **after the cap** | See below |
| Ties | Yes | In passage order, skip when bound ≤ k-th score, for a later equal loses. In any other order, or with a score from another index or thread, skip only when bound < k-th score, or compare keys too |
| `score_step`, then a value | Yes | Compare the step of the bound with the step of the k-th. Equal steps must be visited, since the value decides |
| Next page (`after`) | Yes | A passage above the cursor is not kept and must not raise the score to beat |
| Facets, exact totals, `matched_chunks` | **No** | Every match is needed: no skipping, or the number becomes "at least" |
| Negative weights | Not allowed by the specification | Keep it so: every method here depends on it |

**Cap, sketch.** "At most m of each group and k in all" is a truncated partition matroid (nested caps are laminar, also a matroid). Taking items by rank gives its best set, and adding an item never lowers the k-th value of that set. So the score to beat only rises, and what falls below it can never come back. Using the k-th best **before** the cap is wrong: with k = 2, cap 1, scores 9 and 8 of group a and 5 of group b, the uncapped second is 8 and would lose the 5 that belongs in the answer.

### 3.5 Where published methods assume more
- **Stored scores** (Ding and Suel; the range bounds of Anytime Ranking) hold for the k1, b and statistics of the build.
- **One pair chosen at index time** (Tantivy) holds while the average length does. In exact arithmetic with invented blocks, the average changed by a factor between a half and two, the kept pair was no longer the best in 9,700 of 20,000 blocks *(correction at the join: of 100,000 blocks, about one in ten; the program used one loop variable twice and never stopped at 20,000)*, and the bound was up to 5.7 % too low. Example: average 55.4 when written and 28.7 when asked; pair kept (5, 54), true best (2, 11). I read the code and did not run it, so this is *my inference* about the method, not a reported defect.
- **All pairs, rewritten formula** (Lucene) holds for any monotone score. This specification fixes its operations, so the rewriting would change bits. Here the margin takes its place.

### 3.6 How tight is it, and does it pay?
Counts from an invented collection: 100,000 passages, lengths lognormal with mean 189, words in 0.3–40 % of passages, 40 questions for each row, k1 = 1.2, b = 0.75, blocks of 128. The method is block-max MaxScore. **All answers equalled the exhaustive ones.** Each cell: share of postings scored / share of blocks touched. "Local" means that folders of 200 passages share words.

| Question | k | Plan's own bound, nothing stored | Largest count and smallest length per block | Frontier per block |
|---|---|---|---|---|
| 1 word, local | 10 | 100 / 100 % | 78 / 78 % | **16 / 16 %** |
| 1 word, local | 100 | 100 / 100 % | 91 / 91 % | 47 / 47 % |
| 1 word, not local | 10 | 100 / 100 % | 100 / 100 % | 23 / 23 % |
| 2 words, local | 10 | 18 / 59 % | 18 / 58 % | 15 / 55 % |
| 3 words, local | 10 | **15 / 53 %** | 14 / 52 % | 12 / 51 % |
| 3 words, local | 100 | 26 / 77 % | 26 / 77 % | 24 / 77 % |
| 3 words, not local | 100 | 29 / 95 % | 28 / 94 % | 25 / 93 % |
| 5 words, local | 10 | 12 / 50 % | 11 / 50 % | 10 / 49 % |
| 3 words, local, **5,000 passages** | 100 | 69 / 99 % | 68 / 99 % | 64 / 98 % |

- **For several words the plan's own bound does nearly all the work.** Stored bounds add a few points.
- **For one word it does nothing**, and the corner little: a short passage and a long one full of the word make a pair that no passage has. The frontier (6–8 pairs a block on average, at most 43) works.
- **Few blocks are saved**, 5–23 % at depth 100. The saving is in scoring, not in decoding.
- **Depth matters.** The engine keeps 100 candidates by default, so its own rows are those with k = 100.

Limits: words drawn independently, no title, no word groups, counts and not times, ordinary double precision with raised bounds, short passages perhaps too many. Real questions join words that occur together, which should raise the score to beat sooner.

**Against the engine's times.** At 100,000 files a question for a word in more than a tenth of them took 770 µs at the median on a Mac. That is the **one-word** case, where nothing-stored gains nothing. So on one phone-size index the most there is to win is under a millisecond. The gain, if any, is for a million items, for many indexes in one process, or for energy, which nobody here has measured.

---

## 4. Candidates

Order = what I would try first. Every pass and stop mark is a proposal, to be fixed before a run. Bits must equal the exhaustive reference in all of them. A single wrong answer stops the candidate.

### C1. A bound that is proved for any plan: "store counts, compute at question time, raise by 2^-20" — FIRST
- **In the design:** the pair and its claim, store.md section 6; the plan's bound, SPEC-SCORE-12; the order proof, plan-and-scoring.md. **Not there:** the failure in count, the size of the margin, the rules for cap, title and ties in one place, and the frontier as an alternative.
- **Mechanism:** one lemma set used by every kind of skipping, on one device or among many.
- **Smallest refutation:** a program over the reference model: random plans over the **whole** range with corners forced (k1 = 0, k1 = 2^-20, b = 0, counts above 2^24), all blocks of up to 4 postings with small counts, then whole searches with caps, titles, prefixes, steps and cursors against the exhaustive answer. Mine is the first part of it.
- **Baseline:** the same search with the plain corner, which must fail the test. A test that cannot fail proves nothing.
- **Data:** invented, from a fixed seed.
- **Pass:** no failure in 10^8 parts and 10^5 whole searches, and the proof checked by a second reader. **Stop:** a part above the raised bound, or a feature that needs a margin above 2^-16.
- **New and closest:** Lucene's rewritten formula and Macdonald and Tonellotto 2017. No published work found that proves a bound for a fixed binary32 formula over a whole range of plans, after the searches in section 5.
- **Why first:** cheap, no change of format, and right or wrong it corrects a sentence of the design. All others stand on it.

### C2. MaxScore from the plan alone, on today's lists
- **In the design:** SPEC-SCORE-12 gives the bound for other uses; one leaf reads whole lists today. As a way to walk lists: not found in the pages I read.
- **Mechanism:** words whose bounds together cannot reach the k-th score stop bringing candidates. They are looked up only for passages the others bring.
- **Smallest refutation:** the counting program with word groups and titles added, over texts that may be shared, at depth 100. Then a prototype in the scorer.
- **Baseline:** the present scorer **after** the logarithm for each posting is moved out (the design's A1). Otherwise the gain is partly that of A1.
- **Data:** the invented collection; then a Wikipedia extract. I opened no page on its licence, so its terms must be read when it is taken.
- **Pass:** at depth 100 and 100,000 passages, p50 of questions of 2–5 words at least 30 % lower on Mac and phone, one-word questions at most 3 % slower, the same at 5,000 passages. **Stop:** any size where the median question is over 3 % slower and no simple rule on list length avoids it.
- **Cost:** `matched_chunks` and the "kept D of N" warning become "at least", or skipping stays off when they are asked for. That is the maintainer's choice.
- **New and closest:** the method is old (Turtle and Flood 1995, second hand; Lucene's first version). New would be the measured crossing point on phones.

### C3. Prefix and root as a run of passage numbers
- **In the design:** plan-and-scoring.md already finds that passages lie in path order. Today every match is tested.
- **Mechanism:** binary search in each decoded list for the ends of the run. Work follows the folder asked, not the collection.
- **Smallest refutation:** count postings visited for folders of 0.1, 1, 10 and 100 % of an invented tree.
- **Baseline:** the per-match test. **Pass:** visited postings within 5 % of those inside the run, and time for a 1 % folder at most a quarter of today's after decoding. **Stop:** decoding is over 80 % of the time at that point; then it waits for a block directory.
- **New:** nothing. It is exact, needs no bound, and is the plainest case of work that grows with the question.

### C4. Stop on a budget, say what is final, and go on later (HYP-4)
- **In the design:** `partial`, `best_not_sent`, `missing_bound` with basis `plan`; budgets in memory-and-handle.md; a cursor for pages. **Not found there:** which places of a partial list are already final, a bound tighter than the plan's, and a token to go on within one question.
- **Mechanism:** passages in ranges (folders). Each range has a bound for this plan. Visit from the best bound down. At any stop, let B be the largest bound of the ranges left. Every place whose score is **above** B is final. The token holds the plan's digest, the index generation, the ranges done and the kept items. With group caps the final part is the longest one that no unseen item could displace, which needs its own proof.
- **Smallest refutation:** the counting program with 50–500 ranges. Record after each range how many of the first 10 are final. Stop, go on, and compare with the full run.
- **Baseline:** passage order with the plan's bound, and beginning again.
- **Data:** the invented tree, local and not local.
- **Pass:** half of the 3-word questions have all 10 places final after a quarter of the postings; going on costs under 10 % more than one run; no bit differs. **Stop:** the bound stays so loose that under 3 places are final at half the work. In the "not local" case I expect this.
- **New and closest:** Anytime Ranking 2021 (ranges, safe stop) and Zhang 2026 (certified prefix, budget). No published work found that joins ranges, a certificate and a token over word lists. The parts are known, so **the join is the claim to test, not the idea**.
- **Limit:** below a millisecond nobody needs to stop. It is for a large library on a phone in the background, or a leaf among many.

### C5. A frontier for long lists only, in place of the single pair
- **In the design:** the single pair, not built in phase 2 by default, with triggers in commerce.md and instance-among-others.md.
- **Mechanism:** one-word questions on common words are the slowest measured, and only the frontier helped them. It is about 6–8 pairs a block, or fewer if neighbours are merged by taking the corner of two.
- **Smallest refutation:** counting with 1, 2, 4 and all pairs over real length and count distributions.
- **Baseline:** the single pair **and** bounds made at question time by one pass over the decoded list (Dimopoulos et al.: under 0.5 ms up to 2^15 postings), which the cache of decoded lists could keep.
- **Pass:** at most 4 pairs keep 90 % of the full frontier's saving, bounds take under 1 % of the index, and one-word questions at 1,000,000 passages score under a third. **Stop:** bounds made at question time do as well; then nothing is stored.
- **New and closest:** Lucene stores the frontier. New would be only the size chosen. A format step is the maintainer's.

### C6. Negative: do not build these for one index of phone size
1. **WAND with pivots, or variable blocks.** WAND was slower on the one small index published, Lucene left it for MaxScore, and at depth 100 MaxScore is the usual winner.
2. **Lists in score order, or stored final scores.** Weights, k1, b and the average arrive with the question, so the order is wrong for most plans.
3. **The bounds of store.md section 6 as they stand, for questions of several words.** In my counts they added at most a few points over storing nothing, and for one word they were weak. Do C2 first and measure again.
4. **A new codec for speed.** The surveys' decoding gains are parts of a nanosecond an integer, on x86, for lists over 4,096 entries. S6-T48 already keeps decoded lists. Reopen it if decoding is over a third of a **first** question's time on a phone.
5. **Threads inside one question under a millisecond.** The published gains are for queries of 10–200 ms, and parallel search reads more. The design's rule of one thread stands.
6. **A cache of decoded blocks in place of whole lists, now.** 77–99 % of blocks were touched at depth 100, so almost whole lists are needed. Reopen it after C5, or where lists exceed the 8 MiB ceiling.

**What would refute C6:** real questions whose scored share under C2 stays above 60 % while block bounds bring it below 30 %, at depth 100.

---

## 5. Not found, not opened, and the searches

### Not opened, so not used
- Crane et al., document-at-a-time against score-at-a-time, WSDM 2017 (the connection failed).
- Mallia et al., variable blocks, SIGIR 2017 (no open copy found). Its results are here only through later papers.
- Petri et al. 2013 on WAND and scoring functions; known through the survey only.
- Turtle and Flood 1995; through later papers only.
- Macdonald et al. on upper bounds, TOIS 2011 (only a search result).
- FindAll (search on Android) and "Energy-aware keyword search on mobile phones" (server error; blocked). **So the phone literature is thinner here than it may be.**
- An embedded search engine with bounded memory for secure tokens (core.ac.uk, page needs a browser).
- Two copies at eprints.gla.ac.uk (no reply).

### Fetched and not used
LUCENE-10503, the PISA documentation, Lucene 9.9 notes, a guided-traversal paper (arXiv 2305.01203), a superblock paper (2504.17045), a tail-latency paper (1704.03970).

### Topics with no source worth citing
- Exact skipping with a path or metadata filter, measured.
- Exact skipping with a cap by group label.
- Resuming a stopped top-k over word lists.
- Giving back memory in the middle of a question with an unchanged answer.
- Rounding of bounds, outside Lucene's code and issues.
- Block sizes on ARM.

### Searches made (one general web search service, 23–24 December 2026)
1. Block-Max WAND in Lucene, ECIR 2020, impacts as pairs
2. Floating-point rounding, upper bound, dynamic pruning, `sumUpperBound`
3. Experimental study of index compression and DAAT
4. BlockMax WAND with variable-sized blocks
5. Ding and Suel, block-max, SIGIR 2011
6. Upper bounds at query time from count and length pairs, Macdonald, TOIS
7. Adaptive parallelism for web search
8. Caching decompressed posting lists, inverted list caching
9. Resumable top-k, next page, `search_after`
10. Dynamic pruning on small collections, exhaustive faster than WAND
11. Predicting query time, selective pruning, tail latency
12. Document-at-a-time against score-at-a-time
13. Full-text search on phones: latency, energy, flash
14. Monotonicity of rounded `x/(x+y)`, bit-identical scores across machines
15. Dynamic pruning with a filter predicate
16. Top-k with a cap for each group, field collapsing, early termination
17. Effect of k1 and b on WAND and MaxScore
18. Memory pressure, bounded memory, the same results
19. Partial top-k with a certificate, exact prefix, continuation token

One service, English only, no library access: an absence here is weak evidence.

### Read whole, read in part
- **Whole or nearly:** Grand 2020; Lin 2015 (Raspberry Pi); Lin and Yang 2019; Zhang 2026; Mallia 2019 (index study); Bortnikov 2017; Mallia 2024 (BMP); both Elastic posts; Lucene BM25Similarity, CompetitiveImpactAccumulator, MaxScoreCache; the two Lucene issues.
- **In part:** Fontoura 2011; the Tonellotto survey; Ding and Suel 2011; Dimopoulos 2013; Macdonald and Tonellotto 2017; Chakrabarti 2011; Mallia and Porciani 2019; the two WSDM papers; Mackenzie 2021 (both); Lin and Trotman 2015; Pibiri and Venturini 2020; Zhang 2008; Jeon 2013; Gou 2024; Deshpande 2026; the other Lucene files; Tantivy; Vespa; FTS5.
- **Abstract or first page only:** Kim 2015; Qin 2012; Sui and Tang 2026; the three Lemire papers.
- **Count of cited sources:** 22 peer reviewed, 8 preprints or preprint copies, 20 industry pages (5 projects).

### Programs behind section 3
In `scripts/research/`, **not in the repository and without a test there**. Whoever uses a number from section 3 must first move its program in, with a test.
- `scripts/research/bound_margin.py` (was `bound_check.py`): 3.3, the sums of 3.4, the single pair of 3.5 (seed 7).
- `scripts/research/bound_margin.py` (was `term_check.py`): the plain term bound (seed 3).
- `scripts/research/skip_count.py`: 3.6. Arguments used: `100000 1 flat`, `100000 1 local`, `5000 1 local`.
