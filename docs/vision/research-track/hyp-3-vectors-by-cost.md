# HYP-3. Vectors held in the form that costs least

**Status: Proposed. A question for research, not a design.** Written 24 December 2026 for [S8-T14](../../tasks/S8-T14.md), from the [third researcher's file](sources-3-vectors-and-judging.md). Nothing here is adopted.

**Whose a figure is.** The third researcher read most web pages through a tool that hands the page to a small model. Every figure taken that way is marked **[check]**: *to be checked against the page* before anyone leans on it. Three papers he read whole himself: EdgeVDB, the VA-file, and Urbano and others. *(repo)* is this repository's. *(arithmetic)* was worked out and not measured. *(proposal)* is the researcher's own choice.

## The hypothesis

The [brief](../reviews/2026-12-24-evidence-product-design-brief.md) (section 2) asks for representations chosen by cost. At small scale: a flat exact scan, or a scan of short codes that is then verified. At a larger scale, and only where justified: an approximate index on disk or a provider the host brings. The model's identity and the original vectors stay, and word search stays independent of it. The brief says itself that the papers on indexes on disk do not show a benefit on a phone.

## The question registered

> **Can the engine scan one byte for each number of a vector, read at most one full vector in a hundred at the median, and return the same list, in the same order and bit for bit, as a scan of all full vectors, on real text embeddings?**

One unequal list ends the run as refuted. If a slip of arithmetic is found and mended, that is a new run, registered anew *(tightened at the test: the words "that no slip of arithmetic explains" let a failure be explained away)*. A median share of over 5 % read refutes it too. Between 1 % and 5 %: open, neither passed nor refuted. The 1 % and the 5 % are proposals.

## What is published

- **A flat scan is fast enough on phones.** [EdgeVDB](https://arxiv.org/abs/2612.07423), December 2026, a preprint and **the maker's own system** *(whole)*: an exact scan of 57,638 vectors of 384 numbers took 2.78, 7.50, 7.22 and 8.31 ms at the median on four Android devices. One thread, warm, all in memory. Its graph took 0.48 to 0.72 ms at 0.994 recall, and 70 to 117 s to build *(corrected at the test: the 52 and 153 s first written here are zvec's and hnswlib's in its Table 4)*. No energy, no memory use, no first question from a cold start.
- **Below a million, no compelling case for a graph.** Lin, [HNSW, flat or inverted](https://arxiv.org/html/2409.06464v1), ACL 2025 industry track, reviewed *(page)* **[check]**: a Mac Studio with 16 threads. At 522,931 vectors the graph answered up to 2.7 times more questions a second.
- **The idea of the first candidate is old.** Weber, Schek, Blott, [the VA-file](https://www.vldb.org/conf/1998/p194.pdf), VLDB 1998, reviewed *(whole)*: scan short codes that give a lower and an upper bound, then read only the candidates. The answer is exact. Under 0.1 % was left after the filter at 50 dimensions, on even and independent data. Today's embeddings are neither.
- **Exact pruning without codes.** [PDX](https://arxiv.org/html/2503.04422), SIGMOD 2025, reviewed *(part; opened again at the test)*: its pruning weakens at 768 and 1,536 dimensions in its approximate (IVF) runs. Its part on exact search gives no such limit *(corrected at the test)*.
- **Codes with a bound by chance.** [RaBitQ](https://arxiv.org/abs/2405.12497), SIGMOD 2024, reviewed *(abstract)* **[check]**: the bound holds "with high probability". That is not a proof for one question.
- **Reading in blocks.** [sqlite-vector](https://raw.githubusercontent.com/sqliteai/sqlite-vector/HEAD/README.md), **a vendor's own figures**, undated *(page)* **[check]**: a million random vectors of 768 numbers on a fast Mac, as bytes: 37.6 ms with 740 MB in memory, 114.4 ms streamed with 30 MB.
- **An index inside SQLite on the device.** [MicroNN](https://arxiv.org/html/2504.05573v1), 2025 *(page)* **[check]**: about 10 MB of memory, under 7 ms at 90 % recall on sets of a million. **No time for a flat scan is given.**
- **The brief's two indexes on disk.** [DiskANN](https://www.microsoft.com/en-us/research/publication/diskann-fast-accurate-billion-point-nearest-neighbor-search-on-a-single-node/) (NeurIPS 2019) and [SPANN](https://arxiv.org/abs/2111.08566) (NeurIPS 2021), both reviewed *(abstract)* **[check]**: at a billion vectors, on servers with 64 and 32 GB.

**The first candidate has a close published counterpart: [FEXIPRO](https://www4.comp.polyu.edu.hk/~csmlyiu/conf/SIGMOD17_fexipro.pdf)** (Li, Chan, Yiu, Mamoulis, SIGMOD 2017) *(found at the test; the tester read its sections 2 and 4 in part)*. It gives the exact first k by inner product with a sequential scan, an integer copy of each vector, and a *proved* upper bound (its Theorem 2) that leaves the full product out. Its vectors come from recommenders, 50 numbers each in its experiments. It takes most of the candidate's idea. What the tester did not find in it: one number a vector for the error, today's text embeddings, the share of rows read, and equality to the bit. **JHQ (PVLDB 19)**, which this page named first before the test, was opened by the tester: it is an *approximate* method, whose bounds hold with a probability or bound an error, so it is not the counterpart. No page of this track may call the candidate new. FEXIPRO is to be read whole before 3a is written, and its bound is a baseline of 3a.

**Contradictions, kept.**

- *Rank fusion or a weighted sum?* Bruch and others ([preprint page](https://arxiv.org/html/2210.11934), *part*) **[check]**: the weighted sum better on nine sets of nine. [scrydb](https://arxiv.org/html/2608.24060) (2026, the author's own system, *page*) **[check]**: rank fusion behind the better single list on seven of eight. Yet the [five-year judgement's evidence](../reviews/2026-12-24-five-year-evidence/A-retrieval-and-ranking.md) holds a live system that used rank fusion with success.
- *Is a map from one model's vectors to another's worth having?* [Drift-Adapter](https://arxiv.org/html/2509.23471v1) (EMNLP 2025, reviewed, *page*) **[check]** says a map keeps 0.95 to 0.99 of recall. [When the Bill Falls](https://arxiv.org/html/2611.20702) (2026, preprint, *part*) **[check]** finds that most maps do not beat the *old* model. They use different bars.

## What was not found

After the researcher's searches (exact scan against HNSW by size; vector search on phones and quantized second pass; exact top-k with quantized codes and a guaranteed bound; energy and cold start of flat scans on phones; scalar quantization with lower bounds; and others that the file lists), nothing was found that gives:

- an index on disk against a well-made flat scan, on a phone, below a million vectors;
- energy, or the first question after a cold start, for a flat scan on a phone;
- the share of real text embeddings that a guaranteed bound leaves for the second pass.

The second and the third were searched once each. **That is thin.**

## What the design already holds

- [Evidence, "Meaning"](../design/evidence.md): vectors come from the host, with the model's identity; a flat scan; words and vectors stay two lists, joined by rank.
- [Scoring](../spec/05-scoring.md): SPEC-SCORE-13 and SPEC-SCORE-16, two forms, `whole` (bytes) **or** `binary32`. [VD-58](../decisions.md) recommends `binary32`; [VQ-118](../open-questions.md) asks what bytes cost in quality.
- [CAP-21](../../requirements/cap-21-host-supplied-vectors.md): 64,224,917 bytes for a handle with 19,959 chunks of 384 numbers, against a cap of 67,108,864. By arithmetic 1,877 more vectors fit.
- [C4](../tasks/C4-host-vectors.md): approximate search is not in the task. INV-05: every answer is measured against the exact scan.
- [The machine](../design/machine.md): kernels for both forms. F-79 and [VQ-332](../open-questions.md): one model for a collection, and whether a second set is named in the format.

**Not there:** a scan of bytes that proves that its answer is the exact one.

## What a vector costs

**Arithmetic and extrapolation, not a measurement of this engine.** 384 numbers a vector: 1,536 bytes in binary32, 388 as bytes (from CAP-21), 48 as bits. Times: EdgeVDB's fastest and slowest device at 57,638 vectors, drawn out in a straight line. Only that row is published. Warm, one thread, all in memory: the best case.

| Vectors | binary32 | bytes | bits | A binary32 scan on a phone |
| --- | --- | --- | --- | --- |
| 10,000 | 15.4 MB | 3.9 MB | 0.5 MB | 0.5 to 1.4 ms |
| 20,000 (about 10,000 files) | 30.7 MB | 7.8 MB | 1.0 MB | 1.0 to 2.9 ms |
| 57,638 | 88.5 MB | 22.4 MB | 2.8 MB | **2.8 to 8.3 ms, published** |
| 100,000 | 154 MB | 38.8 MB | 4.8 MB | 5 to 14 ms |
| 500,000 | 768 MB | 194 MB | 24 MB | 24 to 72 ms, if it fitted |
| 1,000,000 | 1,536 MB | 388 MB | 48 MB | 48 to 144 ms, if it fitted |

- **Memory binds before time.** In binary32 a handle meets its cap near 22,000 chunks.
- From there to about 100,000, smaller codes or reading in blocks are needed. Whether a phone does that well from a cold disk, nobody has shown.
- From 100,000 to 1,000,000 the question is open on a phone.
- **What would justify an index on disk** is not a count taken from a paper. It is a budget that failed: the 95th percentile on a phone, with the best flat scan of small codes, on a real collection.

## The candidates

All marks are the researcher's **proposals** unless a source is named.

### 3a. A scan of bytes that proves its answer (first)

- **Mechanism.** For each vector keep its byte code and one number r: the length of the difference between the vector and its code, rounded up. For a question of length 1 the true product differs from the code's product by at most r. That is the Cauchy-Schwarz inequality; it holds always, not by chance. Scan all codes. Keep the k-th best *lower* bound. Read the full vector of every row whose *upper* bound reaches it. Score those with the engine's own kernel and its own rule for ties.
- **Two things the program must not forget** *(the author's note)*. The bound holds as written only if the question stays in full numbers; if the question is turned into bytes too, that error needs a term of its own. And the eight running sums round, so a margin for that is needed, as in [HYP-1](hyp-1-bounds-for-any-plan.md).
- **Why it may fail** *(arithmetic, on an assumed largest component of 0.2)*: r is then near 0.009, so every row within about 0.018 of the k-th score must be read. In a crowded collection that may be many. For codes of one bit r is far too large.
- **Smallest refutation:** about 150 lines of Python over vectors that a host already has. For each question count the rows to be read, and compare the lists.
- **Baseline:** the full binary32 scan, for truth and time; bytes alone; bytes with a fixed second pass of 10·k.
- **Data and licence:** WANDS product text (MIT **[check]**) and one text corpus of 50,000 to 100,000 chunks under a free licence, not yet named; two models, 384 and 768 numbers. **Invented vectors will not do:** EdgeVDB found that they mislead in both directions.
- **Pass:** lists equal for every question; at k = 50 the median of rows read at most 1 % and the 99th percentile at most 5 %; codes and r at most 27 % of the binary32 bytes. **Stop:** one unequal list that no slip explains; a median over 5 %; or, later on a phone, slower from a cold start than a plain streamed binary32 scan.
- **Cost:** a day or so of program and run *(a guess)*. In use, about a quarter more on disk, since both forms are kept.
- **The maintainer's before it starts:** the model that makes the vectors and the download of the texts. The format step (VD-58) if it passes.
- **Why first:** the choice of form is one-way once a user has vectors. If it passes, full numbers stay as truth and memory falls by about three quarters. If it fails, bytes must be judged on quality alone. Either result helps.

### 3b. The first question from a cold start, and energy

- **Mechanism:** the limit of a flat scan may be set by the first question and not by the repeated one.
- **Smallest refutation:** scan 20,000, 100,000 and 500,000 made vectors in blocks of 1 MB, in three forms, first and repeated run, on both phones. For *time* made data is fair, since a flat scan does not look at the values.
- **Baseline:** all in memory. **Data:** made.
- **Pass for "flat is enough at 100,000":** the 95th percentile of the first question under the time agreed for a question, inside the memory cap. **That time must be set before the run; no figure for it was found.** **Stop:** over twice that time with bytes. Only then is MicroNN's shape compared.
- **Cost:** a small program and hours on two phones *(a guess)*. **The maintainer's:** the phones, and the time that is agreed.

### 3c. One weight, or rank fusion

- **Mechanism:** a weighted sum of both scores, or a guard that keeps the best word hits for exact names.
- **Smallest refutation:** a replay of saved lists: rank fusion (60), one weight from 0 to 1 in steps of 0.1, vectors only, words only, the guard.
- **Baseline:** the better single list, not only rank fusion.
- **Data and licence:** WANDS, 480 questions (MIT **[check]**), five folds; D-PARA's tuning half when it exists; then one look at the held-out half.
- **Pass:** the lower end of the paired interval above 0 against rank fusion, not below −0.01 nDCG against the better single list, and no complete answer lost on names and numbers. **Stop:** the weight chosen moves by more than 0.3 between folds. Then rank fusion stays, and the host gets both lists.
- **Cost:** small once vectors exist. **The maintainer's:** the model, the download. It would answer [VQ-13](../open-questions.md).

## Not to be built, and what would reopen it

| Do not build | Why | What reopens it |
| --- | --- | --- |
| An index on disk for vectors below a million | No source opened shows it beating a proper flat scan on a phone at that size. The famous results are at a billion, on servers. A graph must be built and kept, and puts a recall figure into every answer | 3b stops; or a real user passes 500,000 vectors in one collection |
| A map from one model's vectors to another's, and any mixing of the two | The studies disagree, and a map is a learned model, against INV-01 | A map shown to beat the *old* model on this project's own judged questions, brought by the host |
| Codes of one bit with 3a's bound | r is far too large *(arithmetic)* | Another bound that is as certain |

## The order to try them

1. **The first step that needs no decision:** read FEXIPRO (SIGMOD 2017) whole and take its bound as a baseline of 3a. Then write 3a's program and test its arithmetic on invented vectors. That can find a wrong bound. It cannot say how many rows are left.
2. 3a on real vectors, once the maintainer has allowed a model and a corpus.
3. 3b, once the phones and the agreed time are given.
4. 3c, with 3a's vectors.

*31 December 2026, S8-T69:* what is already published about 3a, with a verdict (done in part) and a proposal, stands in [HYP-3: what is already published](hyp-3-what-is-published.md). Nothing above this line was changed.
