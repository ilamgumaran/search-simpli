# Research 4: when a search may stop, and what counts as enough

*For [S8-T15](../../tasks/S8-T15.md), 24 December 2026, by its author (Claude Opus 5.6). It supports [HYP-5](hyp-5-a-stop-that-is-proved.md), the [answer to three comments](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md) and the backlog in [the track's page](README.md#backlog-from-pull-request-36).*

**Status: Proposed.** Reading only. No source's result was repeated here.

**Labels.** [PR] peer reviewed. [PP] preprint, or no venue found on the page read. "Whole", "part" and "abstract" say what I read, in the text itself. "Abstract +" means the abstract and passages found by searching the text for a word. **"Search only" means that I saw a search service's summary and not the work.** Nothing leans on those. Lines marked *my inference* are mine.

**The answer in short**

1. **The rule "least and greatest answer agree, so the answer is certain" is published,** with the message to the user, for questions with negation too (Nash and Ludäscher, 2004). For monotone questions it is the theory of certain answers.
2. **Bounds near, exact values far, and the cheapest reads until the answer is tight:** published in 2000 (Olston and Widom). For a maximum the best set of reads is a formula.
3. **An answer in two parts, certain and possible, that improves with every segment and survives a missing one:** published from 1989 to 1993 (Smith, Liu, Vrbsky).
4. **The greedy choice by gain for cost has a theory** (Golovin and Krause; Deshpande and others), and that theory says where it gives little.
5. **In language-model work "sufficient" is a judgement by a model.** None of the works read there proves a stop.
6. **No single work found joins these with an index's word lists, versions and rights.** That is a composition of known parts.

---

## 1. Certain answers and certificates

| Work | Assumes | Reports | Read | How near to candidate 1 | Difference |
|---|---|---|---|---|---|
| Nash, Ludäscher, [Processing Unions of Conjunctive Queries with Negation under Limited Access Patterns](https://users.sdsc.edu/~ludaesch/Paper/edbt04.pdf), EDBT 2004 [PR] | Sources that answer only when certain fields are given; relational questions with "not" | Two plans are made, one that gives too little and one that gives too much. At run time: if the difference is empty, "answer is complete", even where the question cannot be answered in general. Else the doubtful rows are named, and sometimes "at least so much is complete". A simplified version ran in a mediator for brain data. No timings | Whole | **Nearest for the stop itself** | No prices, no order of reads, no summaries of blocks, no version or rights |
| Gheerbrant, Libkin, Sirangelo, [Naïve Evaluation of Queries over Incomplete Databases](https://www.irif.fr/~amelie/tods.pdf), ACM TODS 2014 [PR] | Databases with unknown values, several meanings of "incomplete" | Evaluating a question as if unknowns were ordinary values gives the certain answers exactly when the question is monotone in the order that the meaning of incompleteness sets | Abstract | The reason why D(L) is certain | Theory of unknown values, not of unread blocks |
| Benedikt, Gottlob, Senellart, [Determining Relevance of Accesses at Runtime](https://arxiv.org/abs/1104.0553), PODS 2011 [PR] | Partial knowledge; sources that may return any true part | First formal definition, by its own words, of whether one more access can matter now, or ever. Hard in general; polynomial in the size of the data | Part: introduction, start of the model, related work | "Can this read still change the decision?" | No price, no budget. Exact, where "equal ends" can be too careful |
| Razniewski, Nutt, [Completeness of Queries over Incomplete Databases](https://www.vldb.org/pvldb/vol4/p749-razniewski.pdf), PVLDB 4(11), 2011 [PR] | Statements that say "this part of the table is complete" | When such statements imply that a question's answer is complete; how hard that is | Abstract + | **The declared scope.** `map_complete` and a sealed scope are such statements *(my inference)* | Reasoning before the run, no reads |
| Lang, Nehme, Robinson, Naughton, Partial Results in Database Systems, SIGMOD 2014 [PR] | A database whose parts can fail while a question runs | Sorts partial results by what can still be said of them | **Search only** | The four stops as kinds of a partial result | Not opened: no open copy found |
| McConnell, Mehlhorn, Näher, Schweitzer, [Certifying Algorithms](https://people.mpi-inf.mpg.de/~mehlhorn/ftp/CertifyingAlgorithms.pdf), Computer Science Review 2011 [PR] | – | A program should give, with its result, a witness that a small checker can test | Abstract | The idea that a stop carries its proof | A frame, not a method |
| Pang, Mouratidis, [Authenticating the Query Results of Text Search Engines](http://www.vldb.org/pvldb/vol1/1453875.pdf), PVLDB 1(1), 2008 [PR] | An owner signs an inverted index; the server that answers is not trusted | A proof of integrity for each ranked result, made with threshold methods, so that whole lists need not be shown | Abstract | **Nearest over word lists.** Bears on instances that lie ([distributed search, 17](../distributed-search.md#17-instances-that-lie-or-are-wrong)) | Guards against a dishonest server. We ask what an honest one left unread |

## 2. An answer that improves, and the cheapest way to make it sure

| Work | Assumes | Reports | Read | How near | Difference |
|---|---|---|---|---|---|
| Smith, Liu, [Monotonically Improving Approximate Answers to Relational Algebra Queries](https://ntrs.nasa.gov/api/citations/19890011346/downloads/19890011346.pdf), COMPSAC 1989 (read as the university's report) | A relation arrives in fragments; reading is the main cost | Every relation is a pair (certain, possible). Each operation of the algebra is redefined on pairs and proved to improve with its inputs, **set difference among them** | Whole | The two ends, for goals with "not" as well | No price; no stop when the pair closes early is discussed |
| Vrbsky, Liu, [Producing Approximate Answers to Database Queries](https://ntrs.nasa.gov/api/citations/19930022961/downloads/19930022961.pdf), 1993 (a workshop paper in a NASA volume) | The same; metadata by class for each segment | A built processor, APPROXIMATE. The possible part starts from **metadata of segments**. Answers when data is **unavailable** or **time runs out**. Yes-or-no and counting questions too. Overhead described, not measured | Whole | **Nearest in shape:** L, U, blocks, missing parts and a deadline | The next segment is chosen by a distance, not a price. A "no" may stand while still open, with a percentage beside it |
| Olston, Widom, [Offering a Precision-Performance Tradeoff for Aggregation Queries over Replicated Data](http://www.vldb.org/conf/2000/P144.pdf), VLDB 2000 [PR] | Bounds in a near copy, guaranteed by the source; exact values far, each at a price; the sum of prices counts | The cheapest set to fetch so that the answer is as tight as asked. For MIN and MAX: all whose bound could beat the best guaranteed value, **whatever the prices.** For SUM a knapsack problem. Filters over bounds split rows into "surely", "surely not" and "perhaps" | Part: about two thirds (sections 1 to 6, 8 in passages) | **Nearest for the choice of reads.** HYP-5's rule is its MAX at full precision | Numbers, not words. All reads chosen before the first; one at a time is its future work |
| Chang, Hwang, Minimal Probing, SIGMOD 2002 [PR] | Top-k where testing a condition is dear | A principle of probes that every method must make, and a method that makes only those | **Search only;** the page refused an automatic reader | The "reads no proof avoids" | To be read before HYP-5's page says more of it |
| Fagin, Lotem, Naor, [Optimal Aggregation Algorithms for Middleware](https://arxiv.org/abs/cs/0204046), PODS 2001 [PR] | Sorted lists, a monotone score | The threshold method stops when nothing unseen can win, and is within a constant of the best for *every* input. A form without random access works with a lowest and a highest score for each item | Abstract + | The stop by a bound, for ranked lists | Every read has one of two prices; no block summaries |
| Drien, Freiman, Amarilli, Amsterdamer, [Query-Guided Resolution in Uncertain Databases](https://u.cs.biu.ac.il/~amstery/files/drien2023query.pdf), SIGMOD 2023 [PR] | Rows of doubtful truth; an expert who can settle one at a time | Tracks which rows an answer hangs on and asks for the most useful next. Stops when what is settled decides the result. Finding the least number of questions is hard | Abstract + | Greedy by what still matters, on the structure of the answer | An expert, not a read; learned probabilities |

## 3. Greedy choice and its guarantee

| Work | Reports | Read | Use here |
|---|---|---|---|
| Golovin, Krause, [Adaptive Submodularity](https://arxiv.org/abs/1003.3967), JAIR 2011 [PR]; version 5, 2017 | Greedy choice with observations is near the best if gains only shrink as more is seen. **Version 5 mends a flaw in the proof of Theorem 13:** the bound for covering is now a squared logarithm, under a stronger condition | Abstract | Cite version 5 or later, never the first. The old *proof* was wrong; the logarithmic order was proved again in the next row |
| Esfandiari, Karbasi, Mirrokni, [Adaptivity in Adaptive Submodularity](https://arxiv.org/abs/1911.03620), 2019 [PP] | Few rounds of choice are nearly as good as one at a time, for covering too. Its abstract (version 2, 2020): "We first prove the conjecture of the celebrated work of Golovin and Krause by showing that the greedy policy achieves the asymptotically tight logarithmic approximation guarantee without resorting to stronger notions of adaptivity" *(read by the tester)* | Abstract | **Asking four parts at once** instead of one after another. The comment calls it "adaptive stochastic cover"; that is a part of it |
| Deshpande, Hellerstein, Kletenik, [Approximation Algorithms for Stochastic Boolean Function Evaluation and Stochastic Submodular Set Cover](https://arxiv.org/abs/1303.0726), 2013 [PR, a SODA 2014 version by the search listing] | Pay for each unknown bit until what is known forces the value: a certificate. A second method within a factor of 3 for weighted thresholds. **For an "or" of pairs, "X and Y of the same entity", the greedy guarantee grows with the number of entities.** The expected price of the cheapest certificate is only a lower limit: no order need reach it | Whole | The nearest theory of the comment's scheduler. It assumes independent bits with known chances; the comment has neither |

*My inference:* the comment's greedy count of new facts is none of these exactly. It has no probabilities, and a wide bound counts as much promise. Nothing published that I read protects it from that; my run shows it misled without limit.

## 4. Summaries of blocks

| Work | Reports | Read | Use here |
|---|---|---|---|
| Moerkotte, [Small Materialized Aggregates](http://www.vldb.org/conf/1998/p476.pdf), VLDB 1998 [PR] | Smallest and largest value for each bucket of rows. Buckets that surely qualify, surely do not, and "ambivalent" ones, which alone are read. Two orders of magnitude on one query of a standard benchmark | Abstract + | The bound of a block, from both sides |
| Zimmerer and others, [Pruning in Snowflake: Working Smarter, Not Harder](https://arxiv.org/abs/2504.11540), SIGMOD Companion 2025 [PR; a maker on its own system] | 99.4 % of partitions skipped over all customers in one week of 2024. "Fully matching" partitions are found by testing the opposite condition; a question with a LIMIT then reads only those. 64 % of such questions already had the smallest set after ordinary skipping | Part: introduction, LIMIT and top-k sections | **An early stop from "all of it qualifies".** And a warning: ordinary skipping leaves little for more |

*My inference:* a filter of words held is the same device for "surely not". A dictionary is exact from both sides at the level of a part, and only from one side at the level of a passage.

## 5. Stopping in information retrieval

- Fletcher, Stevenson, [Decision-Theoretic Stopping Rules for Document Screening](https://arxiv.org/abs/2606.07071), June 2026 [PP; the page names a DOI] *(abstract)*. Stops a review of search results when more reading is worth less than it costs. Compared on patents and medical reviews. It is the comment's R(E) in use. An estimate, not a proof.
- Anytime Ranking and the certified prefix are in the [first file](sources-1-exact-and-elastic.md) and in [HYP-4](hyp-4-stop-and-go-on.md).
- Deshpande, Ives, Raman, Adaptive Query Processing, 2007, a survey *(search only; the page refused an automatic reader)*. Changing a plan while it runs. Learned planning under a budget was **not** looked into.

## 6. "Enough" in language-model work

| Work | How it decides | Reports, by its authors | Read |
|---|---|---|---|
| Joren and others, [Sufficient Context](https://arxiv.org/abs/2411.06037), 2024, version 3 of April 2025 [PP by its page] | A large model says whether the context would let one answer | The judge agreed with people's labels in 93 %. Models answered rightly in 35 to 62 % of cases *without* sufficient context. Abstaining by this signal: 2 to 10 % more right among the answers given | Part: opening and related work |
| Jeong and others, [Adaptive-RAG](https://aclanthology.org/2024.naacl-long.389/), NAACL 2024 [PR] | A small model sorts questions: no search, one, or several | Better balance of cost and accuracy | Abstract |
| Roh, Han, [HALT](https://arxiv.org/abs/2608.02009), August 2026 [PP] | Claims expected for each step of the question; a trained checker marks each as matched by the evidence so far. **Stops when all are matched** | With claims taken from the answers' own notes, 20 to 45 % fewer rounds, in one of three sets not shown to be harmless. With claims made from the question alone the saving is smaller | Part: about half |
| Zhou and others, [DynaKRAG](https://arxiv.org/abs/2607.06507), 2026 [PP] | Fixed rules say which actions are allowed; a learned gate says whether to go on | 15 to 43 % fewer retrieval calls than its rival | Abstract |
| Wu and others, [When Knowledge Is Not Free](https://arxiv.org/abs/2606.02245), June 2026 [PP] | A model chooses what to buy under a budget of access cost | No fixed rule wins everywhere; a larger budget does not reliably help | Abstract |
| Chen, Hua, Xiao, [Relevance Is Not Sufficient Evidence](https://arxiv.org/abs/2609.37469), September 2026 [PP] | Three signals: every part of the question covered, an answer offered, a small model's view | Ranks sufficient above insufficient with 0.837, where chance is 0.5; the best earlier method 0.746 | Abstract |
| Cai, Zafarani, [PACE](https://arxiv.org/abs/2608.25115), August 2026 [PP] | Reorders a *given* set of candidates by coverage, then sets how many go to the reranker by the queues | Greedy within 1 − 1/e, for a fixed number of candidates | Part: opening |
| Tu, Kurumthottam, Suel, [Decompose, Estimate, Select](https://arxiv.org/abs/2610.40314), October 2026 [PP] | Splits the question into parts and picks passages by estimated cover | Its diversity measure rose from 0.625 to 0.702; the ceiling was 0.718 | Abstract |
| Ju and others, [CoveR](https://arxiv.org/abs/2605.28522), May 2026 [PP; the page names a DOI] | A retriever trained on whether parts of the question can be answered | About 10 % more of the wanted pieces found | Abstract |

**HALT is the nearest in shape:** obligations, a state for each, a stop when all are met. The state is a model's opinion and the claims are a model's guess. It has no "none", no bound and no rights. That is the work of the host in this design, not of the engine.

**A contradiction, kept.** HALT and DynaKRAG report that a good stop saves rounds and keeps quality. Sufficient Context reports that models are often right without enough and wrong with enough. So "enough" does not by itself settle whether the answer will be right.

## 7. The three other candidates

### Layers by use

| Work | Reports | Read |
|---|---|---|
| Mackenzie, Petri, Moffat, [Anytime Ranking on Document-Ordered Indexes](https://arxiv.org/abs/2104.08976), TOIS 2021 [PR] | In the [first file](sources-1-exact-and-elastic.md): ranges, best first, early stop | Abstract here; three quarters by the first researcher |
| Santhanam and others, [PLAID](https://arxiv.org/abs/2205.09707), 2022 [PP by its page] | Drops candidates in cheap steps before the dear one. Up to 7 times faster on a graphics card and 45 on a processor, against its own predecessor | Abstract |
| Li and others, [SIEVE](https://arxiv.org/abs/2507.11907), PVLDB 18(11), 2025 [PR] | Builds several indexes for the filters that a workload uses, within a memory budget. Up to 8.06 times faster | Abstract |

### Work kept for the next question

| Work | Reports | Read |
|---|---|---|
| Bergman and others, [Leveraging Approximate Caching for Faster RAG](https://arxiv.org/abs/2503.05530) ("Proximity"), Middleware 2025 [PR] | Reuses the documents found for a *similar* question. Up to 77.2 % fewer database calls | Abstract |
| Shah, [Grounded Cache Routing](https://arxiv.org/abs/2605.27494), May 2026 [PP] | Reuses an *answer* only if four checks pass, and counts how often an unsafe one is served | Abstract |
| Oh and others, [Aker](https://arxiv.org/abs/2609.03712), PVLDB 19(10), 2026 [PR] | A cache for vector search that stays right under changes: deletes at once, inserts later | Abstract |

All three keep results by *nearness*. The comment's candidate keeps *primitive work* that is exactly the same. For that the first file has more: caching decoded lists.

### Time and conflict

| Work | Reports | Read |
|---|---|---|
| Wu and others, [LongMemEval](https://arxiv.org/abs/2410.10813), ICLR 2025 [PR] | 500 questions on long memories, updates of knowledge and time among them. Assistants lose about 30 % | Abstract |
| Yadav, [Temporal Validity in Retrieval Memory](https://arxiv.org/abs/2606.26511), June 2026 [PP] | A fixed rule retires a fact when a newer one replaces it, in place of similarity | Abstract |

## 7a. Found by the tester: questions sent on between search sites

*Added by the orchestrator on 24 December 2026 from the [test](../../tasks/S8-T15.md) of this task. Everything in this section was read by the tester (Opus 5.6), in the parts named, and not by the author or the orchestrator.*

| Work | Reports | Read | Use here |
|---|---|---|---|
| Junqueira, Leroy, Morel, [Reactive Index Replication for Distributed Search Engines](https://static.aminer.org/pdf/20170130/pdfs/sigir/7gzc4dtlwa1fx2x60uwg3e5crjvusqi8.pdf), SIGIR 2012 [PR] | Of the rules for sending a question on to another site: "These algorithms are conservative: they can generate false positives, but no false negatives." And: "Existing forwarding heuristics [2, 8] leverage properties of the search engine ranking function to compute an upper bound on the score of documents which are not indexed locally" | Part: abstract, passages of sections 2.2, 2.3 and 3.3 | **The nearest work to candidate 1 that was found:** a bound from a word index, a dear remote read, and a stop that gives the same list as asking everyone. For ranked lists, not for a decision; no versions, no rights |
| Baeza-Yates, Gionis, Junqueira, Plachouras, Telloli, On the feasibility of multi-site web search engines, CIKM 2009 [PR] | By the 2012 paper: a threshold of score for each word | **Not opened;** known through the 2012 paper | The bound by word |
| Cambazoglu, Varol, Kayaaslan, Aykanat, Baeza-Yates, Query forwarding in geographically distributed search engines, SIGIR 2010 [PR] | By the 2012 paper: bounds from the scores of questions answered before | **Not opened;** known through the 2012 paper and excerpts of its abstract | The same aim with another bound |
| Teymorian, Qin, Frieder, [RESQ: Rank-Energy Selective Query Forwarding for Distributed Search Systems](https://ir.cs.georgetown.edu/publications/downloads/resq.pdf), CIKM 2012 [PR] | "The novel contribution of RESQ is to simultaneously consider both ranking quality and energy costs when making forwarding decisions" | Part: abstract, introduction, passages of section 2 | A price for each site. **It trades quality for energy and promises no exact list:** not a proved stop |
| Büttcher, Clarke, [A Security Model for Full-Text File System Search in Multi-User Environments](https://static.usenix.org/event/fast05/tech/full_papers/buettcher/buettcher.pdf), FAST 2005 [PR] | Filtering results after ranking "allows an arbitrary user to obtain information about the content of files for which he does not have read permission"; the order of results alone gives the number of files that hold a word | Part: abstract, passages of the introduction and of section 5 | The danger behind [VQ-350](../open-questions.md) is published |
| Elasticsearch, pull requests [49092](https://github.com/elastic/elasticsearch/pull/49092) (merged 2019) and [51852](https://github.com/elastic/elasticsearch/pull/51852) (merged 2020) | Shards are ordered by the least and greatest value of the field sorted by; a shard is not asked when the worst value kept so far is better than all of its values | The descriptions only | The same stop in a product, for a sort by a field. Not by words or scores |

**Search summaries only,** by the tester: TPUT and KLEE (top-k over sites), completeness in peer-to-peer search, Zerber, authenticated web search. The tester found no work that joins the certificate, prices, word summaries, versions and rights; this section joins three of the five.

## 7b. A dictionary under a condition

*Added 24 December 2026 for [S8-T16](../../tasks/S8-T16.md) by its author (Claude Opus 5.6), on the [fifth comment](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md#11-a-fifth-comment): a dictionary of only the files that carry a declared warning. "Whole", "part" and "abstract" are the text itself, read by this author.*

| Work | Reports | Read | How near | Difference |
|---|---|---|---|---|
| Ting, Cole, [Conditional Cuckoo Filters](https://arxiv.org/abs/2005.02537), version 1 of 2020 [PP by its page; a search listing gives SIGMOD 2021] | A filter that tests whether a key is in the set of rows whose attributes meet a condition, "given predicates on a pre-computed sketch"; equality only; "it cannot return false negatives". Built for joins | Part: pages 1 to 3, passages after | **The candidate itself as a structure,** with words as keys and the status as the attribute | One key at a time. No parts, no rights, no search |
| Stonebraker, [The Case for Partial Indexes](https://dsf.berkeley.edu/papers/ERL-M89-17.pdf), 1989 (report; a search listing gives SIGMOD Record) | An index "where qualification": over only the rows that meet a condition of constants. Usable if the question's condition lies inside the index's. Changed only when a row that meets the condition comes or goes | Whole | **The idea of a dictionary over the files with W** | It is the index, not a summary sent elsewhere |
| Michel, Bender, Ntarmos, Triantafillou, Weikum, Zimmer, [Discovering and Exploiting Keyword and Attribute-Value Co-occurrences to Improve P2P Routing Indices](https://www.cs.uoi.gr/~ntarmos/RnD/Papers/mbntwz06.pdf), CIKM 2006 [PR] (the address gave no PDF; read from the web archive's copy) | Summaries for each peer and *pair* of keys, to choose whom to ask. All pairs would be "a quadratic explosion", so pairs come from the log of questions, and a pair gets a summary only if in the data its members do **not** often stand together. For a tenth of the wanted documents, fewer than 30 peers in place of 125, in one of its settings | Part: introduction, section 4, last results | **Nearest in use:** joint summaries for routing over many places | Estimates by sketches; no bound, no proof. A keyword and a status are one case of its pairs *(my inference)* |
| Sun, Krishnan, Xin, Franklin, [A Partitioning Framework for Aggressive Data Skipping](https://www.vldb.org/pvldb/vol7/p1617-sun.pdf), PVLDB 7(13), 2014 [PR, a demonstration] | Takes the common filters of the questions, conjunctions among them, gives each row a bit for each filter, groups rows with like bits into blocks, keeps for a block which filters it can meet | Part: pages 1 and 2. **Its full paper (Fine-grained Partitioning for Aggressive Data Skipping, SIGMOD 2014) was not opened;** the server refused | "A part of their own", chosen by what is asked | Rows and filters, not words |
| Yang and others, [Qd-tree](https://arxiv.org/abs/2004.10898), SIGMOD 2020 [PR] | A tree that sorts records into blocks by the questions' conditions. Each block has a bit for each of some conditions named beforehand: zero means "definitely not", one "potentially" | Part: opening, section 6.1 | A bit for a declared joint condition | As above |
| Kimura, Huo, Rasin, Madden, Zdonik, [Correlation Maps](https://dspace.mit.edu/handle/1721.1/90382), PVLDB 2(1), 2009 [PR] | A small map between two attributes that go together, in buckets; smaller than an index, so cheap to keep | Abstract | A summary of two columns together | Finds pages through a second attribute; the attributes must go together, the candidate's need not |
| Chen, Papakonstantinou, [Context-sensitive Ranking for Document Retrieval](https://dbucsd.github.io/paperpdfs/2011_4.pdf), SIGMOD 2011 [PR] | Word statistics of a sub-collection named by its metadata, partly worked out beforehand for large contexts | Abstract and opening | Word counts "under a condition" | For ranking, not for skipping |
| Elasticsearch, [Use constant_keyword to speed up filtering](https://www.elastic.co/guide/en/elasticsearch/reference/8.2/faster-filtering-with-constant-keyword.html), manual 8.2 | Move the documents with one value of a field "to their own index"; a filter on another value then ends there at once | Whole page | **The files with W in a part of their own,** in a product | It advises it for *common* values, to save the filter |
| Quickwit, [Querying](https://quickwit.io/docs/overview/concepts/querying), manual, December 2026 | Values of a tag kept for each split and used to skip splits; a partition key sends documents with unlike tags to unlike splits, since otherwise "all produced splits will contain almost all tags". Many splits "can heavily stress an indexer" | Part: pruning and partitioning | The same, with its price | Tag and words are looked up apart |
| Micheli, Margaritis, Anastasiadis, [Lethe](https://www.cs.uoi.gr/~stergios/publications/lethe-ieeebigdata2014.pdf), IEEE Big Data 2014 [PR] | Indexes by who may read; near sets of readers joined, since small differences in rights make many indexes. Reports of Singh and others (2009) an index for each set of files with the same rights, and of Bawa and others (2009) bit vectors of the words of each privacy group | Part: introduction, start of section II, related work | **A summary for each set of labels** ([VQ-350](../open-questions.md)). The two works of 2009 are known through it only | Rights only, no second condition |

**Search summaries only:** zone maps on several attributes (Ziauddin and others, PVLDB 2017); Cuckoo Index (PVLDB 2020); indexes of rare *combinations* of words for search between peers (Podnar and others, ICDE 2007); Generalized Partial Indexes (ICDE 1995). SIEVE, in [section 7](#7-the-three-other-candidates), builds a vector index for each filter that is often used: the same thought for vectors.

**Searches,** 24 December 2026, one general service, 14 of them, on: skipping by workload; correlation maps; filters under a condition; partial indexes; skipping shards by a constant field; word statistics under a metadata condition; tags and partition keys of a log search engine; summaries over several columns; indexes by sets of readers (twice); two-word summaries between peers (three times); indexes of word pairs. No query named this project or a person connected with it (some named the authors of published papers).

**Not found in what was read:** one work that uses such a dictionary as the bound of a proved stop and ties it to a version and to rights. The works read whole are one paper and one page of a manual, so this is weak evidence.

## 8. Not opened, not read, and the searches

**Not opened:** Lang and others 2014 (no open copy at the address tried; a patent page refused). Chang and Hwang 2002 (one address gone, one refused). The survey on adaptive query processing (refused). **Fetched and not read:** the page on bounded rationality; Razniewski's thesis; a paper on bounds for probabilistic databases (Fink and others). **Not looked for:** learned query planning; proofs carried with answers in blockchains; calibrated stopping with statistical guarantees.

**Searches,** one general web search service, 24 December 2026:

1. Certain answers, incomplete databases, monotone queries
2. Relevance of an access at run time
3. Stochastic Boolean function evaluation, certificate, cost
4. Partial results in database systems (twice)
5. Pruning in Snowflake, LIMIT, fully matching
6. Precision and performance over replicated data, bounded answers
7. Query-guided resolution, probes, provenance
8. Completeness of queries, table completeness statements
9. Retrieval-augmented generation, deterministic stop, certificate, budget
10. Certifying algorithms, witness, checker
11. Authenticated results of text search engines
12. Anytime query answering, lower and upper approximation, sources unavailable
13. Optimal stopping, value of information, document triage
14. Minimal probing, expensive predicates, top-k
15. Adaptive query processing, survey
16. Inaccessible sources, certain and possible answers, unavailable shards

The sixteen subjects took 17 searches. No query named this project or a person connected with it.

**Whole:** Nash and Ludäscher; Smith and Liu; Vrbsky and Liu; Deshpande and others (its proofs read, not checked). **Everything else** as its row says.

## Weakest point

Most rows are abstracts. That is enough to say "this exists" and not enough to say "this does *not* do that". So the sentence "no single work joins these" rests on the four works read whole and the three read for the greater part, and on searches in one language by one hand. Extracted text of old scanned papers was read where no better copy was found; a figure lost in the scan would not have been seen.
