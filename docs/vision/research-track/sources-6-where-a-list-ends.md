# Sources 6: where a list of results should end

**Status: Proposed; research, nothing adopted.** Read on 24 December 2026 for [S8-T19](../../tasks/S8-T19.md) by Claude Opus 5.6, the writer of [HYP-7](hyp-7-where-a-list-ends.md) and of [the design page](../design/where-a-list-ends.md). Pages were opened and their text read directly. "[check]" marks what came only through a search tool that sums up. Figures are the sources' own unless marked *(arithmetic)*, which is ours. **Nothing in our pages is called new;** section 6 says what stands nearest to our own candidate.

**Words.** A *fixed number* is the same length of list for every question. The *best fixed number* is the one that did best on questions set apart for choosing. An *oracle* knows the judgements and cuts each question at its best point; nobody can have it. *F* is the harmonic mean of precision (how much of the kept list is right) and recall (how much of what is right was kept).

## What they say together

1. **There is much to win on paper.** On one news collection (Robust04) the oracle reaches an F of 0.36 to 0.39, the best fixed number about 0.25 to 0.26.
2. **Little of it has been won without training.** The one untrained method shown at or above the best fixed number there gained 1 to 2 %.
3. **Trained methods gained more, 2 to 11 % over the best fixed number in their own authors' tables,** and need judged questions of the same kind.
4. **A second look took much of that back.** A study that ran eight methods again, for another use, found no clear advantage over a fixed depth.
5. **An older model of the scores fell below a fixed number** when others ran it beside one.
6. **Nobody solved "nothing here is relevant".** Where a study asked for an empty list, the methods mostly failed.
7. **Whether extra passages hurt a model that reads them depends on the model.** Some get worse after fewer than five, others level off at about ten.
8. **Products offer thresholds, not answers.** They leave the number to the user, and several warn that a score has no fixed meaning.
9. **The largest gap and the share of the best score are old.** Both stood in a patent application that was abandoned (section 5).
10. **A score seen against the question's highest possible score is old too,** with a warning from Lucene's own people. We found no measured trial of it as a cut.

**Results that differ, all kept.** BiCut's authors put their method above the best fixed number (0.2412 against 0.2292). Choppy's authors ran it again and put it below (0.244 against 0.248); AttnCut's put it below with one ranking and above with the other. A split of 250 questions drawn anew moves these figures as much as the methods do *(our reading)*.

## 1. Models of how scores are spread

| Source | Read | Needs | What it says |
| --- | --- | --- | --- |
| Manmatha, Rath and Feng, [*Modeling Score Distributions*](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=224) (SIGIR 2001) | Part: opening to section 3 | Scores only | Scores of relevant texts fit a bell curve, the others an exponential one; the two can be told apart without judgements. Tried on TREC-3, 4 and 6. Used to join engines, not to cut a list |
| Arampatzis, Kamps and Robertson, [*Where to Stop Reading a Ranked List?*](https://e.humanities.uva.nl/publications/2009/aram_wher09b.pdf) (SIGIR 2009) | Part: abstract, experiments and conclusions | Scores only; long lists | The same two curves, with the ends cut off properly. Legal search, lists of 25,000 and 100,000. F 0.107 (2007) and 0.136 (2008), against 0.075 and 0.074 for the older form. **It is not shown beside a fixed number.** The median of 23 entries was 0.097. In about half of the questions or more the fitted curves say something impossible near the top of the list |
| The same authors' [notebook paper](https://trec.nist.gov/pubs/trec17/papers/uamsterdam-kamps.legal.rev.pdf) (TREC 2008) | Part: sections 1 to 3, and pieces of 4 | | "effectiveness varies considerably per topic", on average 75 to 80 % of the best F ([its conclusions](https://www.aviarampatzis.com/publications/HTMLized/trec2008/6_Conclusions.html), whole). Fitting starts from random values up to 100 times |

**Beside a fixed number, in others' hands:** in BiCut's table the model of 2009 reaches 0.2227 against 0.2292 with BM25, and 0.1660 against 0.2601 with a neural ranking.

## 2. Methods from the statistics of extremes, and knees

| Source | Read | Needs | What it says |
| --- | --- | --- | --- |
| Bahri and others, [*Surprise*](https://arxiv.org/abs/2010.09797) (preprint 2020; a listing names SIGIR 2023) | Whole | Scores only; one threshold. It assumes that most of the list is not relevant | Fits a curve for extremes to the scores that look ordinary, and asks how surprising each score is under it. **Robust04, F: 0.251 against 0.248 for the best fixed number (BM25), 0.268 against 0.263 (neural).** "Is the twin document there at all": right in 61 %, against 50 % for one number for all and 57 % for a trained rival. On news by author it stayed below zero in its own measure: hard to return nothing |
| Satopää and others, [*Finding a "Kneedle" in a Haystack*](https://raghavan.usc.edu/papers/kneedle-simplex11.pdf) (2011) | Whole but for the last lines | Any curve; one number for sensitivity | Lays the curve into a square and takes the point furthest from the diagonal. Made for the tuning of systems. **Never measured there on lists of results** |
| Song and others, [*Tail-Aware Adaptive-k*](https://arxiv.org/abs/2606.11907) (preprint, June 2026) | Part: pages 1 to 12 of 21 | Scores only | A knee, then a test for extremes. F about 66 on three question sets, against 44 to 52 for the largest gap, 56 to 59 for Surprise and 68 to 69 for the oracle. It keeps about 94 % of what is right at a precision of about 50 %. **We saw no fixed number in the tables we read.** Vectors only |

## 3. Learned cuts

| Source | Read | Needs | What it says |
| --- | --- | --- | --- |
| Lien, Cohen and Croft, [BiCut](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=1326) (ICTIR 2019) | Whole but for page 4, whose text did not come out | Judged questions; a trained network | Robust04, 250 questions, top 300. With BM25: 0.2412 against 0.2292 for the best fixed number |
| Bahri and others, [Choppy](https://arxiv.org/abs/2004.13012) (preprint 2020) | Whole | The same | BM25: 0.272, best fixed number 0.248, oracle 0.367. Neural ranking: 0.268, 0.263, 0.375. The "+11.5 %" of its text is over BiCut; over the fixed number it is 9.7 % and 1.9 % *(arithmetic)* |
| Wu and others, [AttnCut](https://arxiv.org/abs/2102.12793) (preprint 2021) | Part: pages 1 to 7 | The same | BM25: 0.2821 against 0.2538; neural 0.2944 against 0.2642; oracle 0.3591 and 0.3863. On a second set (MQ2007) 0.3353 against 0.3208. **The best fixed number differed by set and ranking:** 44, 37, 23, 28. Asked to keep a stated share of what is right, it did so and lost much F |
| Meng and others, [*Ranked List Truncation for LLM-based Re-Ranking*](https://arxiv.org/abs/2404.18185) (SIGIR 2024) | About four fifths | They ran eight methods again | How many results a costly second ranking should read. **Trained methods show no clear advantage over a fixed depth;** a fixed 20 did well behind good rankings. Surprise, not tuned, kept about 700 of 1,000. They fail to see when a cut at nothing would be right. The oracle is far better than any of them |

MtCut and LeCut, two later trained ones, were seen by name only.

## 4. How many passages for a model that reads them

| Source | Read | What it says |
| --- | --- | --- |
| Taguchi and others, [Adaptive-k](https://arxiv.org/abs/2506.08479) (EMNLP 2025) | Part: about the first 8 pages of 26 | Cut at the largest gap in likeness, then add five more passages; the last tenth of the list is not looked at. It saves much text. In many cells a fixed budget of text kept more of what was needed (68.5 against 78.2 in one). With one vector model it kept under 6 % of the facts. Vectors only |
| Xu and others, [Cluster-based Adaptive Retrieval](https://arxiv.org/abs/2511.14769) (preprint 2025, a company on its own product) | Part: pages 1 to 6 | Groups the scores and cuts at a border between groups. Best by its own measure. **The smallest fixed number shown is 3, while the method kept 2.1 on average,** so 2 was not tried. In its noisy set it found 0.69, a fixed 10 found 0.87 |
| Liu and others, [*Lost in the Middle*](https://arxiv.org/abs/2307.03172) (preprint, 2023) | Part: abstract, the section on retrieved passages | 50 passages instead of 20 gave about 1.5 and 1 % more right answers. It names a shorter list as one way forward |
| Cuconasu and others, [*The Power of Noise*](https://arxiv.org/abs/2401.14887) (SIGIR 2024) | Part: abstract, opening, 5.1, 5.2 | **One passage that scores high and does not answer cost up to 25 % of the right answers;** more cost up to 67 %. Passages drawn at random could even help, by up to 35 %. So what hurts is what scores high, and a cut by score removes that last |
| Hsia and others, [RAGGED](https://arxiv.org/abs/2403.09040) (ICML 2025) | Part: abstract, section 5 | Some readers rise and level off at about 10 passages. Others are best under 5 and then fall. It is the reader that decides |

[Sources 4](sources-4-stopping-and-sufficiency.md) holds the work on whether a set of passages is *enough*. That is another question: a list can end at the right place and still not hold the answer.

## 5. What products offer, and one patent application

| Source | Read | What it offers |
| --- | --- | --- |
| [Elasticsearch, `min_score`](https://www.elastic.co/guide/en/elasticsearch/reference/2.4/search-request-min-score.html) (2.4), and [a maker's article of 2026](https://www.elastic.co/search-labs/blog/semantic-precision-minimum-score) | Whole, both | A least score. The old manual: "most times, this does not make much sense". The article stretches scores to run from 0 to 1 over the list first, and says that this suits word search less |
| [Vespa, `rank-score-drop-limit`](https://docs.vespa.ai/en/reference/schemas/schemas.html) | The entry, in its three places | A least score, in each stage of ranking. Off by default |
| [Weaviate, autocut](https://docs.weaviate.io/weaviate/api/graphql/additional-operators), and [its source](https://raw.githubusercontent.com/weaviate/weaviate/main/entities/autocut/autocut.go) | The section; the source whole | "Stop after so many jumps." The source is a small knee finder: scores and places are laid into a square, and each local peak over the diagonal counts as a jump. Off by default. No measurement is given |
| [ibi Patterns Search 6.1, dynamic score cutoffs](https://docs.tibco.com/pub/tps/6.1.0/doc/html/concepts/Dynamic_Score_Cutoffs.htm) | Whole | Four ways: exact ones and N more; a share of the top score; **a gap larger than a share of the top score**; an absolute score. It tells the user to study real questions first |
| [Xapian, `set_cutoff`](https://raw.githubusercontent.com/xapian/xapian/master/xapian-core/include/xapian/enquire.h), [percentages](https://raw.githubusercontent.com/xapian/xapian/master/xapian-core/include/xapian/mset.h) and [how they are worked out](https://raw.githubusercontent.com/xapian/xapian/master/xapian-core/matcher/protomset.h) | The passages | A least percentage. The best result gets the **share of the question's words it matches**, by count; the others follow in proportion to their score. The makers: "generally aren't percentages of anything meaningful" |
| [Enrico Zini's note](https://www.enricozini.org/blog/2007/debtags/axi-query-adaptivecutoff) (2007) | Whole | Keeps what is at least 70 % as good as the top result, since with many words even a very good result has a low percentage |
| [Cohere, rerank](https://docs.cohere.com/docs/reranking-best-practices) | The part on scores | Scores depend on the question. To find a threshold: 30 to 50 questions of your own, with a borderline text for each |
| [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/vector-search-how-to-query) and [Qdrant](https://qdrant.tech/documentation/concepts/search/) | The passages | A least likeness for vectors; Azure's is a preview. **Azure says that fused scores are too small and unsteady for one** |

**One patent application, found and followed up.** *Relevance-based cutoff for search results*, Wal-Mart Stores, first filed 16 April 2013: [US 2014/0310270](https://patents.google.com/patent/US20140310270A1/en) and [EP 2793146](https://patents.google.com/patent/EP2793146A1/en) (claims and legal events read; the rest in part). It claims a cut at a share of the best score, with 0.05 to 0.5 as the share, and a cut at the largest difference between neighbours. The pages report the American one as **abandoned** (2 May 2016, no reply to an office action) and the European one as **deemed withdrawn** (28 October 2015). So neither became a patent by these pages, and Zini's note is six years older. The candidates stay in. Google says of its own page that its status is an assumption and no legal finding, and ours is less than that. One search each for a patent on *Surprise* and on a share of the highest possible score found none. **This was no patent search by someone trained for it** ([VQ-364](../open-questions.md)).

## 6. The nearest to our own candidate

Our candidate (e) sets a score against what the question's words are worth. We looked for that before writing it down. What is there already:

| Source | Read | How near |
| --- | --- | --- |
| [Lucene's page *ScoresAsPercentages*](https://cwiki.apache.org/confluence/spaces/LUCENE/pages/119541249/ScoresAsPercentages) | Nearly whole | Names the highest possible score as an idea and says it could be done for simple questions. **Its warning holds for us:** X of Y for one question and V of W for another need not mean the same. Of a share of the best result it says: take the best text away and all the others rise, though nothing about them changed |
| Li and others, [BMX](https://arxiv.org/abs/2408.06643) (preprint 2024) | Part: 3.3 and its appendix B | Divides a BM25 score by an estimated highest value, "benefiting threshold retrieval". The estimate takes every word as if it were as rare as can be, so it knows only how many words the question has. No threshold is measured in the parts read |
| Xapian, above | | The same form as ours, with the best result's words **counted** and not weighed |
| Chen and others, [RINSE](https://arxiv.org/abs/2609.37469) (preprint, September 2026) | Part: 3.3 and its appendix C | Measures the **share of the question's weight that a passage's words carry**. In one set the right passage carried 44.8 % and one put in its place 4.6 % (medians). They use it to test their data, not to cut |
| Bruch and others, [*An Analysis of Fusion Functions*](https://arxiv.org/abs/2210.11934) (preprint; read in part, section 4) | | Uses the *lowest* possible score of BM25, zero, and the best score *found*. Not the highest possible |

**We found no published work that cuts a list by the share of the question's own weight, counting the words that nothing holds, and measures it.** The searches: BM25 scores divided by the highest possible; weighted coverage of question words with a threshold; the highest possible score in patents; percentages in Lucene, Solr and Xapian; predicting that no relevant text exists. Five searches of one afternoon prove little.

## 7. "Is anything here relevant at all?"

| Source | Read | What it says |
| --- | --- | --- |
| Cronen-Townsend, Zhou and Croft, [*Predicting Query Performance*](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=250) (SIGIR 2002) | Part: abstract, opening, searched passages | How far the language of the top texts differs from that of the collection. It goes with quality on average, and a threshold can be set without judgements. It needs the texts, not only scores |
| Zhou and Croft, [*Query Performance Prediction in Web Search Environments*](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=726) (2007) | Part: opening, the method's formulas, results | Compares the scores of the top results with the score **of the collection as a whole**: a unit for each question, like ours in purpose. It goes with average precision at 0.57 and 0.46, the older measure at 0.33 and 0.08. A trend over many questions, not a verdict on one |
| Shtok, Kurland and Carmel, NQC (2009, 2012) | **Not opened** (refused, 403). Its abstract by a search tool [check] | The spread of the top scores, set against the collection's |

These predict how good a list is. None of what we read says where it ends, and none was measured there on "should be empty".

## What could not be opened

- Shtok and others on NQC; page 4 of BiCut; the current manual page for Elasticsearch's `min_score` (the page of version 2.4 was read instead).
- The patent pages at Justia (refused); Google's copies were read instead.
- **Not opened for time:** MtCut, LeCut, and later work that joins ranking and cutting.
