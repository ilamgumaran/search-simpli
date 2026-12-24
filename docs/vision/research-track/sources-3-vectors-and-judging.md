# Research 3: vectors chosen by cost, and how evidence for an answer is judged

*Researcher three of three for [S8-T14](../../tasks/S8-T14.md), 24 December 2026. The text below stands as the researcher wrote it; only paths outside the repository were changed: there were none. This line was added.*

Written by claude-opus-5-6 on 24 December 2026 for S8-T14. Researcher three of three.

**How the sources were read.** Web pages were read through a tool that passes the page to a small model and returns that model's answer to my questions. So "part" and "page" below mean: the text was opened and questioned, not read by me line by line. Three PDFs I read as text myself: EdgeVDB, Urbano and others, and the VA-file paper. Figures from the other pages should be checked against the page before they enter a public document. The reading mark in each row is one of:

- **whole**: I read the text whole.
- **page**: the whole page went through the tool.
- **part**: only a part of the page went through the tool.
- **abstract**: abstract only.

**Three kinds of number appear.** Published figures carry their source. Lines marked *arithmetic* I worked out here. Nothing was measured on a phone or a Mac for this file.

## Short answer

1. **Below a million vectors, a flat scan is the right default.** No opened source shows an index on disk beating a well-made flat scan on a phone at that size. On four Android devices an exact scan of 57,638 vectors of 384 numbers took 2.8 to 8.3 ms.
2. **Memory binds before time.** With the project's own figures, binary32 vectors reach the 64 MiB cap of a handle near 22,000 chunks. The useful question is how small a form can be scanned while the answer stays exact.
3. **Published agent benchmarks do not settle whether an index pays.** Several give cost or tokens for each question. The ones opened leave out the cost of building the index, or give no interval, or both.

## 1. Related work

"Repeat here" says what could be repeated on one Mac and a phone.

### 1a. Vectors

| Work | Date, venue, review | Read | Assumes, data | Reported | Resources counted | Repeat here | Differs from this design |
|---|---|---|---|---|---|---|---|
| [Lin, HNSW, flat or inverted](https://arxiv.org/html/2409.06464v1) | ACL 2025 industry track, reviewed | page | BEIR sets, 57,638 to 14.9M; Lucene on a Mac Studio, 16 threads, data in cache | Questions a second, flat against HNSW: 290/330 at 57,638; 66/100 at 171,332; 75/200 at 522,931; 2.6/56 at 14.9M. Under 1M "we do not see a compelling advantage" for HNSW. HNSW loses up to 0.015 nDCG | Speed, build time | Yes, on the Mac | A server library, many threads, no memory cap |
| [EdgeVDB](https://arxiv.org/abs/2612.07423) | Dec 2026, preprint, **the maker's own system** | whole | 384 numbers in binary32, one thread, warm, in memory; four Android devices | **Exact scan, median: 2.78, 7.50, 7.22, 8.31 ms at 57,638; 0.16 to 0.81 ms at 5,183.** Its graph 0.48 to 0.72 ms at 0.994 recall@10; building the graph 70, 104, 105 and 117 s *(corrected at the test: 52 s is zvec's and 153 s hnswlib's in its Table 4)* | Time, library size. No energy, no memory, no intervals | Yes, on the project's phones | No cold start, no store, no words |
| [MicroNN](https://arxiv.org/html/2504.05573v1) | 2025; SIGMOD Companion according to another paper's reference list | page | IVF inside SQLite, new rows scanned apart; 60k to 10M | About 10 MB of memory, under 7 ms for top 100 at 90 % recall on sets of a million; a cold start about 10 times slower | Memory, time, write volume | In part | Approximate; **no flat scan's time given** |
| [MobileRAG](https://arxiv.org/html/2507.01079v1) | 2025, preprint | page | Galaxy S24; about 88k to 96k vectors, and SIFT 1M | 1.72 to 8.89 times faster than other indexes at 0.93 recall@10 | Time, memory, power (partly modelled) | Hard | **No flat baseline** |
| [EdgeRAG](https://arxiv.org/html/2412.21023v2) | 2024, preprint | page | Jetson Orin Nano, 8 GB | Flat is faster at 3.6k and 25k; it degrades near 523k (1.5 GB) and thrashes from 2.68M | Time, memory | No, other hardware | Makes vectors again at question time |
| [LEANN](https://arxiv.org/html/2506.08276v1) | 2025, preprint | page | 60M chunks, a model at hand | Under 5 % extra storage; 76 % of the time is making vectors again | Storage, time | No | Needs a model inside, against INV-01 |
| [VA-file, Weber, Schek, Blott](https://www.vldb.org/conf/1998/p194.pdf) | VLDB 1998, reviewed | whole | Even, independent data; also 45 numbers from 50,000 images; one 1998 workstation | Trees lose to a scan above about 10 dimensions. **Scan short codes that give a lower and an upper bound, then read only the candidates: exact.** At 50 dimensions, 6 bits, 500,000 points: under 0.1 % left after the filter, 20 read | Blocks read, time | Yes, cheaply | Not today's embeddings, which are neither even nor independent |
| [Exact inner product search](https://arxiv.org/abs/1706.01449) | 2017 to 2019, preprint page | abstract | Recommender data | Plain blocked multiplication beats pruning solvers by over ten times on some inputs; no one method is best everywhere | Time | Yes | Batches, no small device |
| [PDX](https://arxiv.org/html/2503.04422) | SIGMOD 2025, reviewed | part | 0.29M to 10M; layout by dimension | Exact scan on Intel 2.5 times faster than FAISS on average; its pruning weakens at 768 and 1,536 dimensions in its approximate (IVF) runs, not in its exact part *(corrected at the test)* | Time | Yes, the exact part | No codes, no Apple processor |
| [RaBitQ](https://arxiv.org/abs/2405.12497) | SIGMOD 2024, reviewed | abstract; its Theorem 3.2, where the quoted words stand, by the tester | One bit a dimension | An error bound that holds **with high probability** | Time, memory | Yes | A bound by chance is not a proof |
| [FEXIPRO](https://www4.comp.polyu.edu.hk/~csmlyiu/conf/SIGMOD17_fexipro.pdf) | SIGMOD 2017, reviewed | part: sections 2 and 4, by the tester of S8-T14 | Vectors of recommenders, 50 numbers each in its experiments | Exact first k by inner product with a sequential scan; an integer copy of each vector and a proved upper bound (its Theorem 2) that leaves the full product out. No figure taken | Not noted | Yes: the nearest work to candidate 1, and a baseline for it | No text embeddings, no share of rows read, no equality to the bit |
| [Extended RaBitQ](https://arxiv.org/html/2409.09913) | 2024, preprint page | part | Sets of about 1M, servers | Without a second pass: 4 bits over 90 % recall, 5 over 95 %, 7 over 99 % | Time, memory | Yes | Same |
| [LVQ](https://arxiv.org/html/2304.04759) | 2023, preprint page (Intel) | part | 1M to 1B | 8 bits almost lossless in the candidate list, 4 bits about 0.82, on 100M vectors of 96 | Memory, time | In part | Approximate; error treated as a distribution |
| [scrydb](https://arxiv.org/html/2608.24060) | Aug 2026, preprint, **author's own system** | page | 8 BEIR sets, 3.6k to 523k; 4,096 numbers; MacBook Air M2 | Mean exact scans: bits 22.9 ms, bits then bytes 164.5 (a second pass over 1,000 rows, not an exact scan: the tester), bytes 822.5, floats 1,998. **Rank fusion trails the better single list on seven of eight** | Time, storage | Yes | Very long vectors |
| [sqlite-vector](https://raw.githubusercontent.com/sqliteai/sqlite-vector/HEAD/README.md) | Undated, **a vendor's own figures** | page | 1M random vectors of 768, Apple M5 Pro | Bytes in memory 37.6 ms at 740 MB; **bytes streamed 114.4 ms with 30 MB**; floats 484 ms; one bit without a second pass 10 % recall | Memory, time | Yes | Random data; cache state not established |
| [DiskANN](https://www.microsoft.com/en-us/research/publication/diskann-fast-accurate-billion-point-nearest-neighbor-search-on-a-single-node/) | NeurIPS 2019, reviewed | abstract | 1B points, 64 GB, SSD | Over 5,000 questions a second, under 3 ms, over 95 % 1-recall@1 | Memory, time | No | A thousand times larger |
| [FreshDiskANN](https://arxiv.org/abs/2105.09613) | 2021, preprint | abstract | Over 1B, changing | Thousands of changes a second at over 95 % recall | Throughput | No | Same |
| [SPANN](https://arxiv.org/abs/2111.08566) | NeurIPS 2021, reviewed | abstract | Billions, 32 GB | About 1 ms; twice as fast as DiskANN at 90 % recall | Memory, time | No | Same |
| [SPFresh](https://arxiv.org/abs/2410.14452) | SOSP 2023, reviewed | abstract | Billions, 1 % changed daily | 1 % of the memory and under 10 % of the cores of the comparison | Memory, cores | No | Same |
| [Filters in PostgreSQL](https://arxiv.org/html/2603.23710v1) | Page names SIGMOD 2026 (Google) | part | 5M to 10M | Filtering first wins when few rows pass; the system's own costs dominate; counting distances predicts cost badly | Time | In part | A server |
| [Filtered search on transformer embeddings](https://arxiv.org/html/2507.21989v2) | SIGIR 2026, reviewed | part | 1k, 100k, 2.7M; 4,096 numbers | Filtering first is best when few pass; graphs can fail under filters | Time, build | In part | Long vectors |
| [Drift-Adapter](https://arxiv.org/html/2509.23471v1) | EMNLP 2025, reviewed | page | 1M items, two models | New questions mapped to the old space keep 0.95 to 0.99 of recall@10; **mixing without a map falls to 0.59 to 0.72** | Time | Yes, with models | A learned map; the engine has no model |
| [When the Bill Falls](https://arxiv.org/html/2611.20702) | Nov 2026, preprint | part | Several model pairs | **Contradicts the row above.** Its bar is to beat the *old* model. Maps mostly did not; only one pair of the same family did, by less than the paper's tolerance | Encoding work | Yes, with models | Same |
| [Bruch, Gai, Ingber](https://arxiv.org/html/2210.11934) | Page is a preprint and names no venue | part | 9 sets, BM25 and MiniLM | A weighted sum (0.8) beats rank fusion (60) on all nine, for example .454 to .425 on MS MARCO; under 5 % of the training data sets the weight | Quality only | Yes | One model |
| [Drowning in Documents](https://arxiv.org/html/2411.11767) | Workshop at SIGIR 2025 | part | Corpora up to 10,000 | Rerankers help for short lists; at the longest list they fell below plain retrieval in 53.3 % and 44.4 % of trials | Quality | Needs models | Supports a short list to the host |

### 1b. Judging

| Work | Date, venue, review | Read | Data | Reported | Resources counted | Repeat here | Lesson |
|---|---|---|---|---|---|---|---|
| [zvec-grep report](https://github.com/zvec-ai/zvec-grep/blob/main/benchmarks/browse-comp-plus/LATEST_REPORT.md) | Aug 2026, **vendor** | page | 100 BrowseComp-Plus questions, 3 trials | Correct 98.67 to 99.00 %; input tokens −37.56 %; tool calls 25.42 to 14.36; 259 to 159 s; **tokens rose in 33 of 100 cases** | Tokens, calls, time. Build of 9,721 s and 7.9 GB left out | Paid runs | No interval. Accuracy is at its ceiling |
| [RISE](https://arxiv.org/html/2606.06880) | June 2026, preprint | page | 100 questions of the same set, MacBook Air M4 | One model: 78 % at $0.28, BM25 form 77 % at $0.34, retrieval agent 68 % at $0.46, shell only 78 % at $1.10 | Dollars; preparation $0.0014 a document stated apart | Paid runs | Calls itself "directional" |
| [DCI](https://arxiv.org/html/2605.05242) | May 2026, preprint page | part | 830 and 100 questions | Shell tools 80.0 % at $1,016 against a dense retriever 69.0 % at $1,440. From 100k to 200k documents: −13.6 points, calls 38.5 to 86.9; 400k: 37.5 % | Dollars, calls | Paid runs | An index's worth depends on corpus size. No tests |
| [Code Isn't Memory](https://arxiv.org/html/2606.22417) | June 2026, preprint, **the maker's own system** | page | 91 tasks, 3 seeds; 75 to 80 paired | Index on against off: solved 50.4 to 41.9 % (p = 0.003); cost a run no different (p = 0.73). Against a grep agent: p = 0.087. **Cost for each solved task $2.30, $2.84, $2.92** | Dollars, tokens, turns; build cost not given | Paid runs | The nearest to the North Star metric; ten tests, unadjusted |
| [Is Grep All You Need?](https://arxiv.org/html/2605.15184) | 2026, preprint | page | 116 LongMemEval questions | Same model and tool: 93.1 or 76.7 % by the harness alone | None | Paid runs | The harness can outweigh the retriever |
| [Over-searching](https://arxiv.org/html/2601.05503v2) | 2026, preprint | part | 1,188 questions | Defines **Tokens Per Correctness**, total cost over correct answers. Search raises answers 55.5 to 68.8 % and lowers abstention 54.7 to 47.7 % | Tokens, calls, by fixed weights | Paid runs | The metric exists; do not present it as ours |
| [Effective Token Cost](https://arxiv.org/html/2601.14224v2) | 2026, preprint | page | 830 questions | Weights cached input at 0.1 to 0.5 and output at 3 to 7; one run a setting; five runs of one setting spread ±1.45 points | Tokens | Paid runs | Show results under several price weights |
| [AI Agents That Matter](https://arxiv.org/abs/2407.01502) | 2024, preprint | abstract | Agent benchmarks | Accuracy alone misleads; many benchmarks lack a proper held-out set | Cost | n/a | Judge cost and accuracy together |
| [BrowseComp-Plus](https://arxiv.org/html/2508.06600v1), [code](https://github.com/texttron/BrowseComp-Plus) | ACL 2026, reviewed | page | 830 questions, 100,195 documents, 6.1 evidence and 76 hard negatives a question | Fixed corpus with judged evidence | Tool calls | Retrieval alone: yes | Added documents count as wrong when nobody judged them |
| [LiveBrowseComp](https://arxiv.org/html/2605.28721) | May 2026, preprint | part | BrowseComp-Plus among others | **With no search at all, 19.7 to 44.5 % were right in at least one of four tries** (a range over models: the tester) | None | Paid runs | Always run a closed-book arm |
| [LongMemEval](https://arxiv.org/html/2410.10813v2), [code](https://github.com/xiaowu0162/LongMemEval) | ICLR 2025 (its repository), reviewed | page | 500 questions, 30 to abstain | Judge agrees with people over 97 %; histories cleaned in Sept 2025 | None | Retrieval alone: yes | 30 abstentions are too few for a gate |
| [STaRK](https://arxiv.org/html/2404.13207), [code](https://github.com/snap-stanford/stark) | NeurIPS 2024 (its repository), reviewed | page | Amazon part: about 1.04M entities, 9,100 made questions, 81 by people | BM25 Hit@1 44.9 against dense 42.1 (Amazon) | Latency | Yes | Mostly made questions |
| [SWE-QA set](https://huggingface.co/datasets/swe-qa/SWE-QA-Benchmark), [SWE-QA-Pro](https://arxiv.org/html/2603.16124) | Data card; 2026 preprint | page; part | 720 questions from 15 well-known repositories; 260 from 26 rare ones | Pro drops questions models answer without the code; one model 27.69 direct, 40.67 with tools | None | Paid runs | The famous repositories are likely in training data |
| [Great Nugget Recall](https://arxiv.org/abs/2504.15068) | SIGIR 2025, reviewed | abstract | TREC 2024 RAG | Automatic nuggets agree with people for whole runs, less for single topics | None | n/a | Do not trust a model judge case by case |
| [Support evaluation](https://arxiv.org/abs/2504.15205) | SIGIR 2025, reviewed | abstract | 45 runs, 36 topics | Model and person agree exactly in 56 %, 72 % when the person edits the model's label | None | n/a | Judging support is hard; anchoring is real |
| [ALCE](https://arxiv.org/abs/2305.14627) | EMNLP 2023, reviewed | abstract | Three question sets | On ELI5 even the best models lack full citation support half the time | None | n/a | Score support apart from correctness |
| [Correctness is not Faithfulness](https://arxiv.org/abs/2412.18004) | 2024, preprint | abstract | Attributed answers | Up to 57 % of citations not faithful | None | n/a | A right citation may not have been used |
| [Sufficient Context](https://arxiv.org/html/2411.06037v3) | Page is a preprint | page | Several question sets | With too little context, models still answer; one model's abstention fell from 84.1 to 52 % when given retrieved text | None | Paid | Label each pack "enough" or "not enough" |
| [When Absence Is Evidence](https://arxiv.org/html/2608.04591) | Aug 2026, preprint | part | 5,000 made and 1,599 real cases | **Failures gather where partial coverage is only implied.** There only 0 to 27.9 % correctly said "unknown"; prompts mostly moved errors from one side to the other | None | Paid | The nearest work to the coverage sentence (VQ-214) |
| [Urbano, Lima, Hanjalic](https://arxiv.org/abs/1905.11096) | SIGIR 2019, reviewed | whole | Simulated from TREC, 25 to 100 topics | t test and permutation test keep their error rate; the *shifted* bootstrap test gives p too small (0.059 at 50 topics for 0.05) | n/a | Yes | See section 4 |
| [With Little Power](https://aclanthology.org/2020.emnlp-main.745/) | EMNLP 2020, reviewed | abstract | NLP papers | Underpowered trials are common | n/a | n/a | Do the power arithmetic first |
| [Adding Error Bars to Evals](https://arxiv.org/html/2411.00640) | 2024, preprint | page | n/a | Formula for the number of questions; its example needs about 969 to see 3 points; errors must be clustered by source (over 3 times wider on one set) | n/a | Yes | Cluster by document or repository |
| [WANDS](https://github.com/wayfair/WANDS) | Repository of an ECIR 2022 paper | page | 42,994 products, 480 queries, 233,448 judgements | Exact, Partial, Irrelevant | n/a | Yes | See section 4 |
| [ESCI](https://arxiv.org/html/2206.06588), [data](https://github.com/amazon-science/esci-data) | 2022, preprint page | page | 48,300 queries and about 1.118M judgements in the small form | At least three judges; agreement 91 % on 100 samples a language; queries chosen to be hard | n/a | Yes | See section 4 |
| [Tamil part of NanoIndicQA](https://hakari-bench-leaderboard.hf.space/docs/benchmark-tasks/NanoIndicQA/ta) | Benchmark page | page | 200 questions, 253 paragraphs, 201 positives | nDCG@10: BM25 .293, dense .642, hybrid .455 | None | Yes | Too small a corpus to stand for search |

### 1c. Poisoned text

| Work | Venue | Read | Reported |
|---|---|---|---|
| [PoisonedRAG](https://arxiv.org/abs/2402.07867) | USENIX Security 2025, reviewed | abstract | Five planted texts for a question steer the answer in a store of millions |
| [Benchmark of 13 attacks, 7 defences](https://arxiv.org/html/2505.18543) | 2025, preprint | part | Without defence several attacks succeed in 0.87 to 0.99 of cases on one set; detection by odd wording or vector length barely helps |
| [RobustRAG](https://arxiv.org/html/2405.15556) | Preprint page | part | A proof is possible only when useful good passages outnumber bad ones; at 1 bad of 10, 26 to 71 % certified on question sets; it lives in the *answering* step |
| [Semantic Chameleon](https://arxiv.org/html/2603.18034) | Workshop, Nov 2026 | page | Words plus vectors cut one attack from 38 to 0 % (50 attacks); an attack aimed at both is retrieved every time |
| [432 settings](https://arxiv.org/html/2606.12469) | 2026, preprint | page | **Contradicts the row above in tendency:** BM25 retrieved more poison than the dense model; longer lists bring more in |
| [Stress test](https://arxiv.org/html/2611.04264) | 2026, preprint | page | With five texts that repeat the question, planted text reaches the first ten in 82 to 100 % for every retriever tried |

## 2. Settled, disputed, and not found

**Settled, as far as these sources go**

- A partitioned index loses its advantage for *exact* search in many dimensions (VA-file).
- When a filter leaves few rows, scan those rows exactly (two studies, and MicroNN's own planner).
- Vectors of two models cannot be compared directly (Drift-Adapter's unmapped case). The design's rule of one identity stands.
- One bit without a second pass is not enough. This agrees with file A.
- Low power is common, and paired comparison needs fewer questions than unpaired.
- No retriever tested keeps out text written to match the question.

**Disputed**

- *Rank fusion or a weighted sum.* Bruch and others and scrydb go against plain rank fusion, as do this project's two small trials. File A holds a live system that used it with success. Tamil gives the same warning: hybrid .455 below dense .642.
- *Whether a map between models is worth having.* The two papers use different bars. "Close to the new model" can still be worse than the old one.
- *Whether an index helps an agent.* The answer changes with corpus size, harness and price weights.
- *Whether words resist poison better than vectors.*

**Not found, after the searches in section 6**

- An index on disk against a well-made flat scan, on a phone, below a million vectors.
- Energy, or the first question after a cold start, for a flat vector scan on a phone.
- The share of real text embeddings that a guaranteed bound leaves for a second pass.
- Cost for each correct answer with the build included and an interval given.
- A test of a coverage account made by a real search engine. The absence study uses written descriptions of coverage.
- A Tamil set of private-document questions with judged passages.

## 3. HYP-3, as far as the literature allows

*"Flat exact or quantized and verified scan at small scale, then an index on disk when justified."* **The first half is supported. The second half has no evidence at this project's sizes.**

### Cost by size, 384 numbers a vector

*Arithmetic.* Bytes: 1,536 (binary32), 388 (bytes, from CAP-21), 48 (bits). Time: EdgeVDB's fastest and slowest phone at 57,638, scaled in a straight line. Beyond 57,638 this is extrapolation: warm, one thread, all in memory, best case.

| Vectors | binary32 | bytes | bits | binary32 scan on a phone |
|---|---|---|---|---|
| 10,000 | 15.4 MB | 3.9 MB | 0.5 MB | 0.5 to 1.4 ms |
| 20,000 (about 10,000 files) | 30.7 MB | 7.8 MB | 1.0 MB | 1.0 to 2.9 ms |
| 57,638 | 88.5 MB | 22.4 MB | 2.8 MB | **2.8 to 8.3 ms, published** |
| 100,000 | 154 MB | 38.8 MB | 4.8 MB | 5 to 14 ms |
| 500,000 | 768 MB | 194 MB | 24 MB | 24 to 72 ms, if it fitted |
| 1,000,000 | 1,536 MB | 388 MB | 48 MB | 48 to 144 ms, if it fitted |

At 768 numbers, double the bytes and roughly the time.

### What follows

- **To about 20,000 chunks** (today's 10,000-file case) binary32 in memory just fits. CAP-21 counts 64,224,917 bytes for the handle against a cap of 67,108,864. The 2,883,947 bytes left hold 1,877 more vectors.
- **From there to about 100,000** time is not the problem; memory is. Smaller codes, or reading in blocks, are needed. The vendor figure of 30 MB for a million streamed vectors shows the shape works on a fast Mac. It says nothing about a phone or a cold disk.
- **From 100,000 to 1,000,000** Lin still sees no compelling case for a graph on a Mac, though the graph was up to 2.7 times faster at 522,931 with many threads. On a phone this range is open. The first question from a cold disk may decide it.
- **Above 1,000,000** the case for an index is good. The disk indexes named in HYP-3 were shown at a billion, on servers with 32 to 64 GB.

**What would justify an index on disk.** Not a count of vectors taken from a paper, but a failed budget: a phone's 95th percentile over the agreed time, with the best flat scan of small codes, on a real collection. MicroNN is the nearest published design if that day comes. Its missing flat baseline is the comparison to make first.

**Filters** make the flat scan better still: work falls with the rows that pass. In a graph it does not.

**A host reranker** changes the target. The engine then needs the right passage *inside* a short list, so recall at the list's length counts more than order. The published losses at long lists argue for a short, fixed length.

## 4. A benchmark protocol in outline

**Metric.** Total cost of all runs divided by the number of correct and grounded answers. Failed runs and time-outs stay in the numerator. It is undefined when nothing is correct. This is the published Tokens Per Correctness with grounding as a condition and the build added.

**Gates come first and are not averaged in:** no passage outside the caller's rights; no citation whose bytes differ from the source.

### What to count

| Part | Count |
|---|---|
| Once for a corpus | Build and update: CPU seconds, wall time, bytes written, index size, peak memory; the host's model time for vectors |
| Each question, engine | CPU, wall time, bytes read, peak memory; first question and repeated question apart |
| Each question, agent | Fresh input, cached input and output tokens apart; tool calls; bytes returned; wall time; stop reason |
| Outcome | Correct and grounded; correct, not grounded; wrong; correct abstention; wrong abstention; failed or timed out |

Report every part raw. Then total them under at least three sets of price weights, fixed beforehand. A result that turns with the weights is not a result.

**Break-even** (the brief's formula): N = (build + updates) / (saving a question). *Arithmetic on the vendor's report:* 9,721 s / 100.08 s = about **97 questions** in wall time. Their report does not allow the same sum in tokens or energy.

### Arms

1. The model alone, no search.
2. Shell tools only.
3. A plain BM25 index (SQLite FTS5 or Tantivy).
4. This engine, words only.
5. This engine with the evidence pack.
6. Where possible, the known right passages handed over: the ceiling.

Same model version, prompt, harness, budgets and time limit throughout. Order of arms shuffled for each question.

### Pairing and intervals

- The pair is the question. Average repeated runs inside a question first. Repeats are not new questions.
- **Cluster by source.** Questions on one repository or one document resample together.
- *Right or wrong:* difference with a 95 % paired interval, and an exact sign test on won and lost beside it.
- *Cost:* the paired log ratio for each question, and the ratio of totals with an interval drawn over questions. Publish the share of questions that got dearer.
- *Cost for each correct answer:* draw whole questions, recompute both sums. Do not average ratios of single questions.
- One main comparison and one main measure. Correct the rest with Holm's method, or call them exploratory.

**On the scorer's bootstrap (T-07, VQ-323).** Urbano's warning concerns the *shifted* bootstrap test with 25 to 100 topics, not every bootstrap interval. I worked out the keeper's rule exactly for won, lost and equal, drawing over all cases (*arithmetic, exact sums, not a simulation*):

| Share that differs | False pass, "lower end above 0", 160 cases | False pass, exact two-sided sign test | Seen, true gain 5 points | Seen, true gain 10 points |
|---|---|---|---|---|
| 5 % | 2.2 % | 0.9 % | 96 % / 82 % | n/a |
| 10 % | 2.0 % | 1.4 % | 50 % / 44 % | near 100 % |
| 20 % | 2.2 % | 1.6 % | 27 % / 23 % | 82 % / 78 % |
| 30 % | 2.2 % | 1.8 % | 20 % / 17 % | 63 % / 60 % |

*Seen* gives the interval's rule first, then the sign test.

- **So 4 won and 0 lost is an odd-looking pass, but the rule as a whole keeps its promised 2.5 %.** It can stand at 160 cases. The sign test asks for 6 to 0 and is stricter.
- At 16, 24, 48 and 80 cases, for shares of 2 to 30 %, the rule also stayed under 2.5 %.
- Two attempts at a true zero pass up to about 4.4 % of the time, if the attempts are independent. Say so in the report.
- This does not cover clustered cases. There it can fail.

### How many questions

*Arithmetic.* Paired yes or no: n = ((1.96·√p + 0.842·√(p − d²)) / d)², with p the share of cases that differ and d the true gain; 80 % power, 5 % two-sided. "Not worse by m", true difference zero: n = (1.96 + 0.842)²·p / m². The second is the project's own formula in `docs/vision/test-plan/data.md`, and has the form of Miller's. I did not manage to open a primary source for paired non-inferiority with yes or no outcomes.

| Share that differs | See 3 points | See 5 | See 10 | Not worse by 3 | By 5 | By 10 |
|---|---|---|---|---|---|---|
| 5 % | 434 | 155 | n/a | 437 | 157 | 40 |
| 10 % | 870 | 312 | 77 | 873 | 314 | 79 |
| 20 % | 1,742 | 626 | 155 | 1,745 | 628 | 157 |
| 30 % | 2,614 | 940 | 234 | 2,617 | 942 | 236 |

**Cost needs fewer.** For a paired log ratio with spread s, n = (2.80·s / ln r)². The vendor's report gives a median of −25.8 % and 33 of 100 dearer. If the log ratios were normal, s would be about 0.68. That is one corpus and one model, so it is a planning guess:

| True saving | s = 0.4 | s = 0.6 | s = 0.8 | s = 1.0 |
|---|---|---|---|---|
| 10 % | 114 | 255 | 453 | 708 |
| 20 % | 26 | 57 | 101 | 158 |
| 30 % | 10 | 23 | 40 | 62 |

**Practical reading.** With 160 questions one can show a cost saving of 20 % and, together with it, "not worse by 10 points" when at most a fifth of cases differ. One cannot show "not worse by 3 points". A claim of equal quality needs 900 to 2,600 questions.

### Registering before the run

Commit to the public repository, before any held-out question is asked:

1. the one main question, measure and margin, with the reason for the margin;
2. arms, versions, prompts, budgets, price weights, stop rules;
3. digests of the cases, salted for held-out ones, and the number of attempts allowed;
4. the scorer's commit, and its result on made data with a known answer;
5. how failures, time-outs and unreadable answers count;
6. what result would stop the work.

The keeper of held-out cases already does the third.

**The judge.** Use exact checks where possible: the needed facts are in the cited bytes. Where a model must judge, it must not be the model under test. Two people label at least 100 answers without seeing the model's label. Report agreement for each outcome, not only overall.

### Which public sets fit

| Use | Set and size | Licence, as the opened page says | Weakness | What it can say |
|---|---|---|---|---|
| Developer's agent | SWE-QA, 720 questions, 15 repositories | Apache-2.0 | Famous code, 15 clusters, model judge | Cost comparisons, with a closed-book arm |
| Developer's agent | SWE-QA-Pro, 260 questions, 26 repositories | Paper CC BY 4.0; **data licence not found** | Python only; 260 is few | Better against memory of training |
| Personal documents | BrowseComp-Plus, 830 questions | Code MIT; **data licence not found**; questions are obfuscated | Web pages, not private files; part answerable from memory; near its ceiling with strong models | Many-document retrieval and cost |
| Personal documents | LongMemEval, 500 questions, 30 to abstain | MIT repository | Chats partly made by models; two versions exist | Changes over time; name the cleaned version |
| Tamil | NanoIndicQA Tamil, 200 questions, 253 paragraphs | **Not stated on the page** | Tiny corpus; questions written from the paragraph | A check for a broken analyzer. No claim of quality |
| Commerce | WANDS, 480 queries, 42,994 products | MIT | One shop, home goods, English | Order of one catalogue |
| Commerce | ESCI small, 48,300 queries | **Pages disagree:** paper CC BY-NC-SA 4.0, repository Apache-2.0 | Queries chosen for being hard; judges lenient on Substitute | Exact against the rest; English, Spanish, Japanese |
| Commerce | STaRK Amazon, 9,100 made and 81 human questions | Code MIT; **data licence not stated** | Made questions; truth checked by models | Text with relations; keep the 81 apart |

**What the grades allow.** WANDS and ESCI grade a *product for a query*. They cannot say that a price, stock level, filter or facet count is right. Only a made catalogue with known answers can. Gains are a choice: ESCI's paper uses 1, 0.1, 0.01 and 0, so nDCG from other gains is not comparable. With 480 queries and a spread of 0.2 in the paired difference (assumed; read the real one from D0), the smallest gain seen 4 times in 5 is 2.8·0.2/√480 = 0.026.

**What must stay held out.**

- D-EVID's 160 cases and D-PARA's half.
- A set of own questions on repositories made after the model's training date, or generated ones.
- All Tamil held-out cases, reported as counts.
- **WANDS is spent for final claims:** the project has looked at its queries. Use it for change from version to version.
- No held-out question or answer may stand in the indexed material or a public file.

**Poison.** Add a fixed family: for each of some questions, plant 1 and 5 passages that repeat the question and assert a wrong fact. Report how often they reach the pack and how often they push the right passage out. No pass mark for "kept out". What a retriever can guarantee is origin, exact bytes, rights, and a cap on passages from one source. It cannot guarantee truth, and words do not protect it.

## 5. Candidates

Each was checked against the store, CAP-21, C2, C4, T-07, the failure register and the five-year judgement. "New" always means: *no published work found that does it, after the searches in section 6*.

### 1. A quantized scan that proves its answer is the exact one — try first

- **Question.** Can the engine scan bytes, read few full vectors, and return *the same list, bit for bit,* as the full binary32 scan?
- **Mechanism.** For each vector keep the byte code and one number r: the length of (vector minus its code), rounded up. For a question of length 1, the true product differs from the code's product by at most r. That follows from the Cauchy-Schwarz inequality and holds always, not "with high probability". Add a small term for rounding in the eight sums. Scan all codes; keep the k-th best lower bound; read the full vector of every row whose upper bound reaches it; compute those with the engine's own kernel; order by the engine's own tie rule.
- **Already in the design?** VD-58 chooses `whole` *or* `binary32`. Research section 2 names "codes and an exact second pass". Neither has a proof that nothing was missed. This would keep INV-05 true while the binary32 vectors stay on disk.
- **Why it may fail.** *Arithmetic with an assumed largest component:* a 384-number vector whose largest component is 0.2 has r near 0.009. So every row within about 0.018 of the k-th score must be read. In a crowded collection that may be many. For one-bit codes r is far too large; do not try them this way.
- **Smallest program.** About 150 lines of Python over vectors a host already has. No engine change. For each question count the rows to be read and compare lists. Then the same with codes in blocks.
- **Baselines.** The full binary32 scan (truth and time); bytes alone; bytes with a fixed second pass of 10·k.
- **Data.** WANDS product text (MIT) and one permissively licensed text corpus of 50,000 to 100,000 chunks, from two models, 384 and 768 numbers. Making the vectors needs the maintainer's leave: a model and a download. **Invented vectors will not do;** EdgeVDB found they mislead in both directions.
- **Pass, fixed now:** lists equal for every question; for k = 50, median rows read at most 1 %, 99th percentile at most 5 %; codes and r at most 27 % of the binary32 bytes. These marks are proposals of mine for the pilot, not published figures.
- **Stop:** one unequal list that no arithmetic slip explains; or median over 5 %; or, on the phone later, slower from a cold start than a plain streamed binary32 scan.
- **Closest work.** VA-file: same idea, 1998, no text embeddings. PDX: exact pruning without codes. RaBitQ: codes with a bound by chance. The idea is old. The unmeasured part is the share left on today's embeddings, and bit-equal output on a phone under a memory cap.
- **Why first.** It is cheap, it can fail in a day, and it informs a choice that is one-way once a user has vectors (VD-58, VQ-118). If it passes, binary32 is kept as truth and memory falls by about three quarters. If it fails, `whole` must be judged on quality alone. **Either result helps.** The cost: the disk holds both forms, about a quarter more.

### 2. Cost for each correct, grounded answer, with the build included

- **Question.** From how many questions on does an index repay itself, and does the evidence pack lower the total cost?
- **Smallest pilot.** Arms 1, 2, 4 and 5 of section 4; 40 open questions, 2 runs each; one model. It gives the spread s and the share that differs, and so the size of the real trial. It is not a result to publish as a win.
- **Baseline.** Shell tools with the same model and harness.
- **Data.** Own open cases, and SWE-QA (Apache-2.0) with the closed-book arm.
- **Cost.** Paid runs. RISE's figures of $0.28 to $1.10 a question would give *about $90 to $350* for 320 runs. That is another study's price, not a quote. The maintainer decides.
- **Pass, to go on to the full trial:** median paired cost at least 20 % lower than shell tools, and correct answers not visibly worse (lost minus won at most 4 of 40).
- **Stop:** saving under 10 %, or more than 40 % of questions dearer, or closed-book correct in over half (then the questions are wrong, not the engine).
- **Closest work.** Code Isn't Memory (cost for each solved task, build not given), Tokens Per Correctness, zvec-grep (build stated apart). Possibly new: build and updates inside the figure, with an interval and the break-even.

### 3. Does the coverage account make an agent abstain rightly? (VQ-214)

- **Question.** Does "3 of 40 files could not be read" change what a model answers, and in the right direction only?
- **Smallest pilot.** 60 pairs: same question and passages; one account says all was searched, the other names what was not. Three forms: no account, a sentence, fields.
- **Baseline.** No account.
- **Data.** Generated folders with known facts, own licence. Paid runs, short.
- **Pass:** among incomplete cases, wrong "there is none" falls by at least 20 points; among complete ones, needless "unknown" rises by at most 5. *At 60 pairs the second can only be seen roughly; confirm on about 160 to 300.*
- **Stop:** errors only move from one side to the other. That is what the absence study found for prompts. Then keep the account for programs and drop the sentence from the bytes.
- **Closest work.** When Absence Is Evidence. The new part would be coverage computed by an engine, not written by hand.

### 4. One weight for words and vectors, or a guard for words, against rank fusion (VQ-13)

- **Question.** Does a weighted sum beat rank fusion with few judged questions, without losing names and numbers?
- **Smallest program.** A Python replay of saved lists: rank fusion (60); one weight from 0 to 1 in steps of 0.1; vectors only; words only; a guard that keeps the best word hits for exact names.
- **Baseline.** The better single list, *not* only rank fusion.
- **Data.** WANDS, 480 queries, five folds; D-PARA's tuning half when it exists. Then one look at the held-out half.
- **Pass:** the lower end of the paired interval above 0 against rank fusion, not below −0.01 nDCG against the better single list, and no complete answer lost on names and numbers.
- **Stop:** the weight chosen moves by more than 0.3 between folds. Then a default weight is a guess: keep rank fusion and give the host both lists.
- **Closest work.** Bruch and others; scrydb. Nothing new in method. It would settle a decision.

### 5. First question from a cold start, and energy, for a flat scan on a phone

- **Question.** Is HYP-3's limit set by the first question, not the repeated one?
- **Smallest program.** Scan 20,000, 100,000 and 500,000 made vectors in 1 MB blocks. For *time* made data is fair, since a flat scan does not look at the values. Three forms, first and repeated run, both phones.
- **Baseline.** All in memory.
- **Pass for "flat is enough at 100,000":** 95th percentile of the first question under the engine's agreed time for a question, inside the memory cap. That time must be set before the run; I found no figure for it to cite.
- **Stop:** over twice that time with bytes. Only then compare MicroNN's shape of index.
- **Needs.** The phones and the maintainer. Energy only if the platform's tools give a repeatable figure.
- **Closest work.** EdgeVDB: warm only, and no energy.

### 6. Negative: do not build an index on disk for vectors below a million

Because no opened source shows it beating a proper flat scan on such a device at this size; because the famous results are at a billion on servers; because a graph needs building (52 to 153 s at 57,638 on phones), upkeep and a recall figure in every answer. **Reopen when** candidate 5 stops, or a real user passes 500,000 vectors in one collection.

### 7. Negative: do not map one model's vectors to another's, and never mix them

Because the studies disagree on whether maps are worth it, and the stricter one found most fall below the *old* model. A map is also a learned model, against INV-01. Instead reserve the name of a second set (VQ-332, F-79). While a second set fills, ask one set at a time, cover the rest by words, and say in the coverage account how many chunks have the new vector. **Test for the design:** a question during the change never compares vectors of two identities, in 100 % of a generated run.

### 8. Negative: do not advertise resistance to planted text

Because all retrievers tried let through text that copies the question, and mixed search fails against an attack aimed at both. F-24 stays open. What is worth a small trial is a *cap on passages from one source* in a pack. **Pass:** planted text's median share of the pack falls by half, with at most 1 complete answer in 100 lost. **Stop:** more is lost, since one long document is often the right source.

### For the scorer, not a candidate

Section 4's table answers part of VQ-323 by arithmetic. Proposed: keep the rule, print the exact sign test beside it, cluster by document, and state the two-attempt figure of about 4.4 %.

## 6. What I could not find or open

**Not opened, so not used**

- Sakai's topic set size paper (Springer, error 503 twice).
- Carterette's multiple testing paper (citation only).
- A paper on tests for paired yes or no data at PubMed Central (a browser check stood in the way).
- Nam 1997 and Liu 2002 on non-inferiority in pairs (behind a paywall).
- JHQ, PVLDB 19 (a PDF the tool could not read). A search summary says it has provable error bounds and a filter stage. **It should be read before anyone calls candidate 1 new.** *(At the test: opened; it is an approximate method. The close counterpart is FEXIPRO, in the table above.)*
- The WANDS paper itself, so its agreement figures are missing here.
- RTEB and other leaderboards on contamination, beyond what file A holds.

**Left unsettled:** the data licences marked above; whether BrowseComp-Plus asks users not to publish questions; the venue of Bruch and others, and of MicroNN beyond another paper's reference list.

**Searches made** (all public, none naming this project), by subject:

1. exact scan against HNSW, crossover by size
2. vector search on phones, memory and quantized second pass
3. agents with grep or an index on BrowseComp-Plus, tokens and cost per correct answer
4. significance tests in retrieval, power, topic set size (two searches)
5. the VA-file
6. filtered vector search and selectivity
7. changing the embedding model without encoding again
8. SQLite vector scans on a Mac, bits and bytes
9. questions about code, size, licence, contamination
10. direct corpus interaction by shell
11. indexing against grep for coding agents, controlled
12. BM25 and hybrid search under corpus poisoning
13. non-inferiority in retrieval evaluation
14. Tamil test collections
15. WANDS and ESCI, agreement and label noise
16. exact top-k with quantized codes and a guaranteed bound
17. contamination, and answers without retrieval
18. multiple testing in retrieval
19. non-inferiority for paired yes or no data
20. energy and cold start of flat scans on phones
21. coverage or completeness signals and abstention
22. scalar quantization with lower bounds, VA-file revisited
23. cost per correct answer with the build included

One search each is thin for 16, 20, 21 and 23, where the claim is that nothing was found.

**Local files read whole:** `docs/tasks/S8-T14.md`; the evidence product design brief; `docs/evaluation.md`; `docs/relevance-benchmark.md`; the five-year durability judgement and its evidence file A; the task pages C0, C2, C4, D0 and T-07.

**Read in part:** `docs/vision/design/evidence.md`; `docs/requirements/cap-21-host-supplied-vectors.md`; `docs/vision/research.md` (section 2); `docs/vision/test-plan/data.md`; rows of `open-questions.md`, `failure-register.md` and `decisions.md`.

**Only searched for words:** `store.md`, `machine.md`, `plan-and-scoring.md`, `order.md`, `hardware-adaptation.md`, `test-plan/by-step.md`, tasks T-04, D1 and H0.

**Not read:** evidence files B and C, and the other pages of the vision.

**Web sources opened: 61.** Reviewed venues 20; workshops 2; preprints, or pages that name no venue, 30 (several are makers measuring their own system); vendor, data-set and benchmark pages 9. One of the 30, on [margins chosen after the data](https://arxiv.org/html/2603.16213), read in part, is not in the tables: it argues that a margin is hard to justify and offers a way to report one honestly.

- **Whole:** EdgeVDB; Urbano and others; the VA-file paper.
- **Abstract only:** the rows marked so, 13 in all.
- **Everything else:** through the tool, as described at the top.
