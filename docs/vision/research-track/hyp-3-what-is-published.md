# HYP-3: what is already published

**Status: Proposed research. A reading of published work, not a run and not a judgement.** Written 31 December 2026 for [S8-T69](../../tasks/S8-T69.md). It is about candidate 3a of [HYP-3](hyp-3-vectors-by-cost.md), the scan of bytes that proves its answer. It changes no word of the registration.

**Whose a figure is.** *(published)* stands in the source named. *(arithmetic)* is worked out here from published figures. *(reasoning)* is an argument, not a figure. Nothing here was measured by us. **[check]** marks a page read through a tool that hands it to a small model: check it at the page before leaning on it.

## In short

- **Verdict: done in part.** The idea, its proof and the count it asks for are all published. The count was made on 999,000 real text embeddings, and it lies far under the mark of one in a hundred.
- **The nearest work** is [Dagan, Eiers and Yu](https://github.com/tirandagan/cs.801c.hpc), a workshop paper of autumn 2026. One byte for each number, a bound that always holds, real embeddings of 1,536 numbers. For the first 50, the median question had to read 165 of 999,000 full vectors: **0.017 %** *(published count; the share is arithmetic)*.
- **What is still open:** the same count for models of 384 and 768 numbers with a plain first-k list, for questions that people wrote, together with a list that is equal bit for bit; and anything on a phone.
- **The mark of 1 % says little.** What stays steady in the published counts is the number of rows read *for each answer asked for*, about 2 to 5. So the share falls as the collection grows. The same method passes 1 % at 99,000 vectors and fails it at 9,897.
- **The proposal:** count rows for each answer, name the size, and put three simpler rivals beside the candidate.

## The idea, written out

| Part | In HYP-3, candidate 3a |
| --- | --- |
| **Kept** | The full vector *x* (binary32). Its byte code *c*, one byte for each number. One number *r*, not less than the length of *x* − *c*, rounded up |
| **Scanned** | Every code and every *r*. No full vector |
| **The question** | *q*, of length 1, kept in full numbers. If it is turned into bytes too, that error needs a term of its own |
| **The bound** | *q·x* lies between *q·c* − *r* and *q·c* + *r*, by the Cauchy-Schwarz inequality. It holds always, not with a probability. A margin for the rounding of the sums is added |
| **The rule** | T is the k-th largest *lower* bound. A row whose *upper* bound is under T cannot be among the first k. Every other row is read in full |
| **Why the list is exact** | At least k rows score T or more. A row left out scores less than T. The rows read are scored by the engine's own kernel and its own rule for ties |
| **"One in a hundred"** | Rows read in full, divided by all rows, for one question. The mark is on the median over the questions, at k = 50: at most 1 %. The 99th percentile: at most 5 %. Refuted over 5 % at the median, or by one unequal list |

The registered question does not name the size of the collection. The candidate's data does: 50,000 to 100,000 chunks. The least that can be read is k rows, so the share can never be under k divided by the size.

## FEXIPRO, the paper named as closest

[FEXIPRO](https://www4.comp.polyu.edu.hk/~csmlyiu/conf/SIGMOD17_fexipro.pdf), Li, Chan, Yiu and Mamoulis, SIGMOD 2017, reviewed. Read whole, with both appendices (the drawings only as their text).

| Point | HYP-3, 3a | FEXIPRO |
| --- | --- | --- |
| Answer | Exact first k by inner product | The same. "Ties are broken arbitrarily" (section 2.1), so not the same list bit for bit |
| Short form | One byte for each number | Whole numbers after scaling to −*e* to *e*, with *e* = 100 by default. That a byte would do is said (section 7.2), and left for future work |
| Bound | One number a vector, and the inequality of Cauchy and Schwarz | Theorem 2: for each place, the product of the whole parts, plus both their sizes, plus 1. No error is stored |
| Question | In full numbers | Turned into whole numbers too |
| What else prunes | Nothing | Three more: an order by length with an early stop, a turn of the axes (SVD) with a partial product, and a change that makes all numbers positive |
| Rounding | A margin is asked for | Not treated |
| Vectors | Text embeddings, length 1, 384 and 768 numbers | Recommenders: 50 numbers (10 to 100 in one figure), of unequal length |
| Count of full products | At k = 50, the median and the 99th percentile | At k = 1 to 50, the mean (Tables 3 and 7) |

**It does count the share,** which HYP-3's page says the tester did not find. At k = 50, as shares of all items *(arithmetic from Tables 2 and 7)*:

| Set | Items | All three methods | SVD and whole numbers only |
| --- | --- | --- | --- |
| MovieLens | 33,670 | 0.46 % | 3.0 % |
| Yelp | 77,079 | 0.14 % | 2.5 % |
| Netflix | 17,770 | 1.38 % | 36 % |
| Yahoo! Music | 624,961 | 0.043 % | 4.1 % |

There is no count for the integer bound alone. Two things do not carry over to text embeddings *(reasoning)*. The order by length does nothing when every vector has length 1. And Theorem 2 adds up an error for every place, so it loosens faster than one length does: at 384 numbers with a largest component of 0.2 its slack is about 0.05, where *r* is about 0.009 *(arithmetic, on typical random unit vectors)*. **So FEXIPRO is an ancestor and a baseline, but no longer the closest work.**

## The sources that come close

Newest and nearest first. "Tool" means the page went through the tool, and carries **[check]**.

| Source | What it claims, on what | How it differs from 3a | Read |
| --- | --- | --- | --- |
| [Dagan, Eiers, Yu](https://github.com/tirandagan/cs.801c.hpc), "Certified Rescore Windows From Error-Bounded 8-Bit Quantization", workshop at IEEE BigData 2026, [draft of 20 Nov](https://raw.githubusercontent.com/tirandagan/cs.801c.hpc/main/docs/paper/ieee/draft_2026-11-20.pdf) | A scan of bytes and a proved window that holds the first k. DBpedia texts, one model, 1,536 numbers, 1,000 questions, k from 1 to 100. No bound broken in 9.99 × 10⁸ pairs. On one large GPU. "We claim no new algorithm" (section I-D) | One bound for all rows (step × the sum of the sizes of the question's numbers), not one *r* a row. "Exact" allows ties within 0.00009. Questions are entries held out of the same texts | Whole; two count files by tool |
| [Zhang](https://arxiv.org/abs/2608.07152), "Exact Adaptive Hybrid Retrieval", preprint, Aug 2026 | Bytes with one scale a vector and **the same length-of-error bound**, rounded outward. The same ordered first 20 as the complete fusion, in 150 of 150 cases. Text, 384 numbers (bge-small-en-v1.5), five test sets up to 8.8 million | The question is in bytes too, so the bound is about twice as wide. It serves a *fusion with word search*, which asks far deeper than 20. No count for a plain first k | Whole |
| [Feng](https://doi.org/10.3390/info17111054), "One-Sided Residual Certificates", *Information*, Oct 2026, reviewed | The length-of-error bound with the question in full numbers, as a *control*; and a tighter one for questions with no negative number. Same ordered pairs and scores | Pictures, hand-made features, mostly 4-bit codes. The tighter form does not fit text embeddings, which have negative numbers | Tool; its Tables 3 to 6 and setup checked in the text |
| [Zhou, Yang, Shu](https://doi.org/10.21203/rs.3.rs-11892383/v1), "Blockwise Angular Bounds", preprint, Nov 2026 | A full rounding proof. 3,072 timed questions equal to the bit, from a cold SSD. FEXIPRO's bound with 8-bit codes was *faster and smaller* than its own | Word vectors of 25 numbers, pictures of 96; the proof holds to 128 numbers. 4-bit codes. Megabytes read, not rows | Whole |
| [Zhao](https://arxiv.org/abs/2611.29252), "Zarc", preprint, Nov 2026 | Proved exclusion, full vectors read from the host's memory. MS MARCO, 8.84 million texts, 768 numbers, all exact. A byte form in its appendix E | GPUs. Scans a shortened projection. No count of rows for the texts, and none for the byte form | Part |
| [Chiang](https://zenodo.org/records/22682254), "Composable Lower Bounds", preprint, Sep 2026 | Exact, no bytes: a few turned axes in full numbers. One million DBpedia texts, 1,536 numbers: about 1,014 rows fetched for the *first one*, 0.1 % | Another short form. Its work saved falls from 12.8 times at k = 1 to 1.2 times at k = 100 | Whole |
| [HKV, issue 24](https://github.com/ashhart/HKV/issues/24), Dec 2026 | Bytes, a scale and an error length for each key. Real attention keys of a language model, 128 numbers, 29,518 keys: 0.5 to 1.0 % left at k = 64, 3.3 to 7.1 % at k = 512 | Not text embeddings. Four questions added up in one score | Tool |
| [MinDB](https://github.com/DeviousDrops/mindb), 2026 | **3a itself, in code:** an int8 copy, one binary32 error length, the question in full numbers, the k-th best lower bound. "Bit-identical to brute force". 0.078 % left | Invented, clustered vectors. No size or k given beside the 0.078 %. Rounding not mentioned | Tool |
| [Arcanum, issue 173](https://github.com/Retro-Downfall/RetroDownfall.Arcanum/issues/173), merged Nov 2026 | Bytes in SQLite, same list, order and scores. 768 numbers: 2 of 8,192 rows read. From memory the plain scan was faster, 3.07 against 10.57 ms | A made set that it calls selective. No model named | Tool |
| [cc-context, pull request 967](https://github.com/yasyf/cc-context/pull/967), merged Dec 2026 | Bytes, a scale and an error length rounded up, on 13,550 real pieces of text. Same pieces, order and scores | It gives times (1.45 against 4.9 ms), and no count of rows | Tool |
| [certified-retrieval](https://github.com/yunuskula/certified-retrieval), 2026 | Bytes with a sum-of-errors bound. 13.3 % scored in full. Slower than the plain scan in every setting | Invented vectors of 64 numbers, only 4,096 of them | Tool |
| [Echihabi and others](https://arxiv.org/abs/2006.11454), the "Lernaean Hydra", PVLDB | A test of many exact methods. The heir of the VA-file was among the two best at pruning, also on 267 million picture vectors | Series and pictures. Its shares are in a drawing, which was not read | Part |

Four more were opened by tool and add no count on real text: [heatherdb 111](https://github.com/aphorion/heatherdb/issues/111) (a plan, with the same bound), [Fast_Sentence_Embeddings 257](https://github.com/oborchers/Fast_Sentence_Embeddings/pull/257) (merged, switched off, "No measurement was run"), [MemPalace 3097](https://github.com/MemPalace/mempalace/pull/3097) (not merged; random vectors) and [winnex-madhava](https://pypi.org/project/winnex-madhava/) (a vendor's; its first k is not promised to be the true one).

## What the published counts say about one in a hundred

**The nearest work, by size and k** *(published: its Table V and its two smaller [count files](https://github.com/tirandagan/cs.801c.hpc/tree/main/results/offline) **[check]**; shares are arithmetic)*:

| Vectors | k | Rows to read, median | 99th percentile | Widest | Median share | For each answer |
| --- | --- | --- | --- | --- | --- | --- |
| 9,897 | 50 | 157 | 257 | 323 | **1.59 %** | 3.1 |
| 99,000 | 50 | 158 | 290 | 362 | **0.16 %** | 3.2 |
| 999,000 | 50 | 165 | not in the table | 450 | **0.017 %** | 3.3 |
| 999,000 | 10 | 31 | 83 | 94 | 0.003 % | 3.1 |

At 99,000 the 99th percentile is 0.29 %, against the registered 5 %. With 4 bits the same bound left out no row at all (its Table VI). That agrees with HYP-3's doubt about small codes.

**Others, in rows for each answer** *(arithmetic)*:

| Source | Rows for each answer | Note |
| --- | --- | --- |
| HKV, k = 64 and 512 | 2.3 to 4.6, and 1.9 to 4.1 | Real keys, not texts |
| Zhang, two sets | 4.3 and 5.0 | One median over another: full scores (896 and 10,152) over the depth that the fusion asked for (about 208 and 2,022). Rough |
| Feng, 8 bits, k = 50 | 1.03 | 900 small pictures |

**Zhang's shares are over the mark:** 24.7 %, 16.7 % and 5.9 % of 3,633, 5,183 and 171,332 texts *(arithmetic from its section 4.3)*. On 8.8 million texts it is 0.03 %. This does not contradict the table above. Its fusion read hundreds to thousands of places deep. **But it is a warning for us:** if words and vectors are to be joined over complete lists, the depth asked is not 50.

**So, for the registered mark:**

| Case | A median of 1 % at k = 50 is | Why |
| --- | --- | --- |
| 1,536 numbers, 50,000 to 100,000 texts | **Likely; as good as shown** | 0.16 % at 99,000 *(published)*; about 0.3 % at 50,000 *(arithmetic, 3.2 rows for each answer)* |
| 384 and 768 numbers, same size | **Likely, not shown** | The same bound works on 384 numbers in Zhang, but no count for a plain first 50 was found |
| Under about 16,500 vectors | **Unlikely, whatever the model** | 3.3 rows × 50 is over 1 % there *(arithmetic)*. Under 5,000 it cannot be met: 50 rows alone are over 1 % |
| Many near-copies of one text | **Unknown** | Copies crowd the k-th score. On 60,000 invented vectors with 1,000 near-copies, a like bound kept all 1,000 (MemPalace, a reviewer's trial) |

## The verdict

**Done in part.**

| Part of the registered question | Published? | By whom |
| --- | --- | --- |
| Bytes, one error length a row, a bound that always holds, a second reading | **Yes** | Zhang; Feng (as a control); in code MinDB, cc-context and HKV **[check]** |
| The same list, order and bits, with rounding covered | **Yes** | Zhang (order and ties, on texts); Zhou and others (to the bit, up to 128 numbers) |
| At most one full vector in a hundred, on real text embeddings | **Yes, for one model of 1,536 numbers** | Dagan and others |
| All three at once, at 384 and 768 numbers | **Not found** | |
| Questions written by people, for a plain first k | **Not found** | Dagan and others name it as their limit |
| On a phone: time from a cold start, memory, energy | **Not found** | |

**No page of ours may call 3a new.** What is left for us is a check that the published result holds for our sizes of vector, our questions and our rule of equality. That is worth doing before the choice of form (VD-58), and it is small. It is not a discovery.

## What the registration could take from it

A proposal to the maintainer. The registration stands until it is changed by a new one.

1. **Count rows for each answer, not only the share.** A mark such as "a median of at most 4 rows for each answer at k = 50, and a 99th percentile of at most 8" means the same at every size. The nearest work gives 3.2 and 5.8 at 99,000. A run that passes 1 % with 10 rows for each answer would be *worse* than what is published.
2. **Name the size beside every share.** At 50,000 vectors, 1 % is 10 rows for each answer, which is a loose mark. At 10,000 it is 2, which the nearest work does not reach.
3. **Three rivals beside the candidate:**
   - *One bound for all rows* (Dagan and others). It needs no number a row. If *r* does not beat it, *r* is not worth its bytes.
   - *A fixed second reading of 1.2 × k.* It was right for all 1,000 questions at every k tested. HYP-3's own fixed pass of 10·k is far too generous to be a hard rival. What the proof adds is certainty, not a shorter list, and the page should say so.
   - *FEXIPRO's Theorem 2,* as registered.
4. **Read in the order of the upper bound, and stop.** Read the row with the highest upper bound first. Stop when the next upper bound is strictly under the k-th *full* score found. Zhang, Feng, Zhou and Zhao all do this. It never reads more than the registered rule. By the nearest work's own model it could bring 3.2 rows for each answer to about 1.5 *(arithmetic: errors spread evenly, the same step, an *r* for each row)*. The registered rule has the k-th lower bound and the row's own error both in the way; this has only the second.
5. **Data that others used,** so that figures can be held side by side: DBpedia with its published vectors (1,536 numbers; no model need be run), and SciFact, NFCorpus and TREC-COVID with bge-small-en-v1.5 (384 numbers; real questions). **The licences were not looked at.** WANDS was not found in any of these works.
6. **Say what equality means before the run.** The nearest work lets rows within 0.00009 change places. Ours does not. A run should print how often such pairs lie at the k-th place, since that is where a bit decides.
7. **Move the weight to 3b.** Whether bytes *help* is less sure than whether they are exact. In memory, the plain scan was faster in Arcanum and in certified-retrieval, and in Zhang's two small sets. The gain is memory and reads from disk. No source shows it on a phone.

## Not found

Looked for, by about twenty searches in English on 31 December 2026:

- a count of rows for a plain first k with a proved byte bound, on texts, at 384 or 768 numbers;
- the same on WANDS or on any product text;
- any proved scan of this kind on a phone, or from a phone's cold disk, or its energy;
- the paper on "CertEx" that Zarc builds on;
- the nearest work in the workshop's printed proceedings. Only its authors' own copy was seen.

## Not checked, and least certain

- **The weightiest figure rests on one student project:** one set of texts, one model, questions taken from the same texts, and code and text written largely with an AI system, as its authors say. None of it was run again here. Its theorem was followed; its counts were not repeated.
- **Real questions may lie differently.** A short question and a long passage give lower scores that may crowd more closely. The authors say the same.
- **The smaller sizes** (9,897 and 99,000) come from files read through the tool. The median and the widest at 999,000, and the median of 31 at k = 10 at all three sizes, stand in the paper itself.
- **"Rows for each answer is steady"** is a pattern across a few unlike sources, not a law. It must break where many near-copies meet the k-th score.
- **Figures from code pages** are their makers' own, on their own machines.
- **The VA-file, RaBitQ, PDX, LEMP and Panorama were not opened for this page.** Nothing here leans on them beyond what HYP-3's page already says.
- The searches were in English. A patent or a paper in another language could have been missed.
