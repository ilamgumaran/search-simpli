# Alternates in the index: what is published

**Status: Proposed; research, nothing adopted.** Read on 31 December 2026 for [S8-T77](../../tasks/S8-T77.md) by Claude Opus 5.6, and mended the same day after [its Test](../../tasks/S8-T77.md). It goes on from [sources 7](sources-7-a-small-layer-of-meaning.md) and [HYP-8](hyp-8-a-small-layer-of-meaning.md) and does not repeat them.

**The question.** Can alternate words, or weights for words, be written into the index *once*, when a text is added, so that a question needs no model and no widening when it is asked? And can a match by the text's own words always stand above a match by an added word?

**How a figure is marked.** *(published)*: I saw it in the source. *(arithmetic)*: worked out by me from published figures or from our own measured ones. *(reasoning)*: a conclusion of mine that no source states. **[check]**: it came only through a search tool that sums up, or second hand. Every figure in the table of sources is published unless marked otherwise.

**Words.**

- *Alternate*, or *added word*: a word the text does not hold, stored so that the text can be found by it.
- *Exact match*: here, a match by a word the text itself holds, as today's index sees it.
- *Weight*: a number stored for a word in a passage in place of its count.
- *RR@10* or *MRR@10*: 1 if the right passage is first, 0.5 if second, and so on down to the tenth; the mean over the questions, from 0 to 1. *nDCG@10*: how good the first ten are, also from 0 to 1. *Recall*: the share of the right passages found at all.
- *The web set*: MS MARCO, 8.8 million short passages from the web with questions typed by people. Nearly every model below was trained on it, and most are tested on it too.

## In short

1. **It works on the web set.** Added questions lift RR@10 from about 0.19 to 0.28, learned weights to between 0.33 and 0.38 *(published)*.
2. **On the web set, much of that gain is not from new words.** Taken apart there, giving more weight to words the passage *already holds* lifts RR@10 more than new words do. New words mostly raise recall: 0.858 to 0.912 *(published)*. That second part is what our maintainer asks about. **Outside the web set the added words matter more:** a strong model held to a text's own words fell behind a smaller one held the same way, on 6 of 8 sets *(published, SPRINT)*.
3. **Outside the web set the gain is smaller, and depends on the model.** On five sets of medicine and science BM25 gave 0.451. Learned weights gave 0.435 with no model for the question, and 0.462 with one. On 13 other sets every model that needs none for the question is above BM25 in the mean: 0.450 to 0.504 against 0.445 *(published)*.
4. **No weighting by ordinary sums keeps the order of exact matches.** A bonus so large that no added score can reach it does keep them in front, but that is two lists by another name. Learned weights are weakest exactly where a private library needs them: at rare words.
5. **Two lists in strict order keep it, by construction.** Own words first, from an index the added words never touch; then the passages only added words reach. Strict order is a known way to rank, and it ships. Using it for own words against added ones is our step *(reasoning)*, and the promise covers only what is shown.
6. **The index grows** by 1.3 to 2 times for added questions and by 1.8 to 5.9 times for learned weights *(arithmetic from published sizes)*.
7. **A phone can hold a list of like words, given by the host.** It can perhaps run a small encoder once for each passage. It cannot write questions for a library in any reasonable time.
8. **Nobody published the test we need:** exact order untouched, and only the gain *below* it measured.

## The sources

### Questions or terms written by a model

| Source | Read | What it says |
| --- | --- | --- |
| Nogueira and others, [*Document Expansion by Query Prediction*](https://arxiv.org/abs/1904.08375) (2019) | Whole | A model reads each passage and writes ten questions it might answer. They are appended to the text with no mark between. MRR@10 18.4 to 21.5; on a second set MAP 15.3 to 18.3 (in hundredths). A question took 90 ms, not 50. Small words left out, **31 % of the written words are new and 69 % are copies. New words only: 18.8. Copies only: 19.7. Both: 21.5.** "The corpus needs to be re-indexed every time the expansion technique changes" |
| Mallia and others, [*Learning Passage Impacts for Inverted Indexes*](https://arxiv.org/abs/2104.12016) (SIGIR 2021; its model is called DeepImpact) | Part | Takes a stronger question writer apart. **BM25: MRR@10 0.188, recall 0.858. Copies only: 0.215 and 0.878. New words only: 0.194 and 0.912. Both: 0.278 and 0.947.** The new words need the right weight to be of use at the top. Its own model then learns one weight for each word, old or new |
| Gospodinov and others, [*Doc2Query−−: When Less is More*](https://arxiv.org/abs/2301.03266) (ECIR 2023) | Whole | **Written questions are often not answered by the passage.** A second model throws the worst away. Index 0.71 GB plain, 1.41 GB with 80 questions, 0.95 GB with 80 filtered; RR@10 0.185, 0.279, 0.323. Time on one large graphics card: 34 hours for 5 questions with their filter, 214 hours for 40. A filter for single words is left to later work |
| Kuo and others, [*Doc2Query++*](https://arxiv.org/abs/2510.09557) (preprint 2025) | Part | 30 questions a text, by a model of 8 billion parameters on three graphics cards. Five sets outside the web set, nDCG@10: BM25 0.143 to 0.678; the older question writer adds 0.004 to 0.032; theirs 0.012 to 0.051. **The filter of the row above mostly does not help here.** For vectors, appending did harm, so they keep two indexes and join the scores half and half |
| Weller and others, [*When do Generative Query and Document Expansions Fail?*](https://arxiv.org/abs/2309.08541) (Findings of EACL 2024) | Part | 11 ways, 12 sets, 24 rankers. **Only the first 100 texts for each question were expanded and put in a new order,** not a whole index; they say it holds up to 10,000 texts. **Expansion helps weak rankers and mostly harms strong ones:** the added noise makes the top hard to tell apart. With written questions on two sets of very short texts, the change was −6.2 to +5.4 points; four of six cells are losses. Plain BM25 over expanded texts was not run |
| Jeong and others, [*Unsupervised Document Expansion for Information Retrieval with Stochastic Text Generation*](https://arxiv.org/abs/2105.00666) (a workshop at NAACL 2021) | Part | Appends sentences from a summarising model that never saw a question. 403,666 answers from a web forum, **only 200 questions**: MRR 0.595 to 0.645, recall in the first ten 0.218 to 0.237. **Appending the text's own best sentences again did not help** (0.561 to 0.585). This does not sit well with the first two rows |
| [Model card of a question writer for 14 languages](https://huggingface.co/doc2query/msmarco-14langs-mt5-base-v1) | Part; the maker's own | Advises 20 to 40 questions a paragraph, in a plain BM25 index. **Tamil is not among the 14.** Its sampling "produces different queries each time" |
| Billerbeck and Zobel, *Document expansion versus query expansion for ad-hoc retrieval* (ADCS 2005) | Not reached **[check]** | Added words taken from the collection itself, with no model: said to help little, while widening the question helped steadily |
| Mansour and others, [*Revisiting Document Expansion and Filtering for Effective First-Stage Retrieval*](https://doi.org/10.1145/3626772.3657850) (SIGIR 2024) | Not opened **[check]** | Runs Doc2Query−− again. With learned weights, filtering the questions is said to add little |

### Learned weights

| Source | Read | What it says |
| --- | --- | --- |
| Dai and Callan, [*Context-Aware Sentence/Passage Term Importance Estimation*](https://arxiv.org/abs/1910.10687) (2019; its model is called DeepCT) | Part | **Weights only for words the passage holds.** "No new posting lists are created", so the index does not grow. MRR@10 0.244, as the DeepImpact paper gives it |
| Gao, Dai and Callan, [*COIL: Revisit Exact Lexical Match*](https://arxiv.org/abs/2104.07186) (NAACL 2021) | Part | **Own words only, better weighed.** It stores a short row of numbers for each word in place of a count. MRR@10 0.341 with 32 numbers, 0.336 with 8; BM25 0.184, written questions 0.278. The question needs the model too |
| Thakur and others, [*SPRINT*](https://arxiv.org/abs/2307.10488) (SIGIR 2023) | Part | **What added words do outside the web set.** The strongest model there (SPLADEv2), held to the words a passage has, falls behind the smaller uniCOIL held the same way on 6 of 8 sets. "The major boost" outside the web set comes from words that the passage lacks. Added words lift two other models by 3.0 and 7.9 %. With none added from outside, only two models beat BM25 clearly, and those two add words of their own |
| Mackenzie, Trotman and Lin, [*Wacky Weights*](https://arxiv.org/abs/2110.11540) (preprint 2021) | Part | The best table of sizes, all in one engine; see [below](#what-the-index-weighs-after). Learned weights also spoil the shortcuts by which a search skips passages: 8.3 ms a question for BM25, 220.3 ms for the largest |
| Zhuang and Zuccon, [*Fast Passage Re-ranking with Contextualized Exact Term Matching and Efficient Passage Expansion*](https://arxiv.org/abs/2108.08513) (2021; its model is called TILDEv2) | Part | A model of 110 million parameters runs once a passage; the question needs none. It re-orders a first list. MRR@10 0.333. **With no added words at all, only weights: 0.299, and 0.319 for uniCOIL.** "Any form of expansion improves" on that. Finding added words for the web set: 320 hours by a question writer, 7.2 to 7.3 hours by their way, on one accelerator |
| Geng and others, [*Towards Competitive Search Relevance For Inference-Free Learned Sparse Retrievers*](https://arxiv.org/abs/2411.04403) (preprint 2025) | Part; the makers' own | No model for the question, a model once a passage. MRR@10 0.378 against 0.184. **Mean of 13 other sets, nDCG@10: 0.504 for theirs, 0.450 to 0.470 for the same idea by others, 0.445 for BM25.** On one set of arguments BM25 stays ahead, 0.347 against 0.287 |
| Iida and Okazaki, [*Unsupervised Domain Adaptation for Sparse Retrieval by Filling Vocabulary and Word Frequency Gaps*](https://arxiv.org/abs/2211.03988) (AACL-IJCNLP 2022) | Part | Five sets of medicine and science. **Mean nDCG@10: BM25 0.451; written questions 0.462; learned weights 0.435 with no model for the question, 0.462 when the model also runs on the question.** The first of these two, improved: trained further on 7 to 17 GB of text of that field and multiplied by rarity, 0.480. With the BM25 score added: 0.494 |
| Formal and others, [*Match Your Words!*](https://arxiv.org/abs/2112.05662) (ECIR 2022) | Whole | **Learned models do not reliably keep exact words at the top, and least of all rare ones.** For questions with words not seen in training, the change against other questions in nDCG@10: BM25 +0.1, written questions +0.02, learned weights −0.11, vectors −0.27. **A small sample:** 97 questions, one band of words |
| [Model card, OpenSearch, many languages](https://huggingface.co/opensearch-project/opensearch-neural-sparse-encoding-multilingual-v1) | Whole; the makers' own | 160 million parameters, no model for the question, 138 weights a passage, 75 when pruned. Mean nDCG@10 0.629 against 0.305 for a BM25 they set up. Telugu 0.740 against 0.383, Hindi 0.486 against 0.350. **No figure for Tamil** |
| [Model card, IBM Granite, sparse](https://huggingface.co/ibm-granite/granite-embedding-30m-sparse) | Whole; the makers' own | 30 million parameters, English only; 13 sets, 0.508. The smallest I found. **It also runs on the question.** No speed is given |
| Nardini and others, [*Compact and Efficient Indexes for Learned Sparse Retrieval*](https://arxiv.org/abs/2610.12300) (ICDE 2027, preprint 2026) | Part | 119 to 170 weights a passage in the usual models, 387 in one that needs none for the question. Pressed hard: about 17 bits for each word and weight, in a *forward* index (each passage with its words), not in lists by word |

### Lists of like words, and separate fields

| Source | Read | What it says |
| --- | --- | --- |
| [SQLite FTS5, synonyms](https://sqlite.org/fts5.html) | That section | Three ways: one stored form for all; ask for every form when the question comes; store every form when the text is added. The third needs more space and is quick to ask. Doing the second and third together is a mistake |
| Lawson, [*Better synonym handling in Solr*](https://nolanlawson.com/2012/10/31/better-synonym-handling-in-solr/) (2012) | Nearly whole; one engineer's account | **Against storing them:** the index swells; every text must be indexed again when the list changes; alternates of two words land in wrong places and spoil phrases; once every *dog* also holds *pooch*, the true rarity of *pooch* is lost. He wants exact words first and gets it by weights, which promise nothing |
| Yin and others, [*Neural Document Expansion with User Feedback*](https://arxiv.org/abs/1908.02938) (2019) | Whole | **Added terms in a field of their own,** joined by learned weights to the text's score. Terms from questions whose readers opened the text: MRR +14 to +28 %. Terms from neighbouring texts: −1.0 to +0.4 %. It needs a log of clicks |
| [Meilisearch, ranking rules](https://www.meilisearch.com/docs/learn/relevancy/ranking_rules) | That section | **Rules in strict order ship today:** once a rule sets two texts apart, "later rules have no effect on their relative order". Exactness is the last rule unless a host moves it |
| [Algolia, alternatives as exact](https://www.algolia.com/doc/api-reference/api-parameters/alternativesAsExact/) | Whole page | Plurals and one-word synonyms **count as exact** unless a host says otherwise. "Exact" needs a definition of its own in every product |

### Speeds on small machines

| Source | Read | What it says |
| --- | --- | --- |
| Tummalapalli and others, [*LLM Inference at the Edge*](https://arxiv.org/abs/2603.23640) (preprint 2026, **version 2 of 7 June**) | Part | A writing model of 1.5 billion parameters, 20 runs, one phone of each kind. iPhone 16 Pro, 819 tokens a run: 40.5 tokens a second at best, **23.67 once hot**, 5 % of the battery for all 20. Galaxy S24 Ultra, 646 tokens a run, screen off: 10.4 a second once settled, 7 %. Both finish all 20 runs. *Version 1 of March gave other figures: 22.56 hot and 10 % for the iPhone, and the Galaxy stopped for heat* |
| [Model card, Qualcomm MiniLM](https://huggingface.co/qualcomm/MiniLM-v2) | Its table; the maker's own | An *encoder* of 22.7 million parameters, 128 tokens: 0.34 to 1.9 ms on the neural part of recent phone chips. It makes vectors, not word weights |
| [*AgentIR*](https://arxiv.org/abs/2605.25092) (preprint 2026) | One appendix | Word weights by a model of 110 million parameters on **eight server cores, no graphics card: about 165 ms a passage.** Weights a passage: 160 to 187 in that table, up to 208 in another of the same paper, 61 on very short texts |

## What the index weighs after

One collection, one engine, 8.8 million passages. The sizes and RR@10 are published (*Wacky Weights*); the ratio is arithmetic.

| What is stored | Size | Against BM25 | Different words a passage | RR@10 |
| --- | ---: | ---: | ---: | ---: |
| BM25, the text alone | 739 MB | 1 | 30.1 | 0.187 |
| Written questions appended | 1,150 MB | 1.6 | 51.1 | 0.276 |
| Learned weights over written questions (uniCOIL) | 1,358 MB | 1.8 | 66.4 | 0.352 |
| Learned weights over written questions (DeepImpact) | 1,564 MB | 2.1 | 71.1 | 0.326 |
| Learned weights over cheap added words | 2,108 MB | 2.9 | 107.6 | 0.350 |
| Weights over a whole vocabulary (SPLADE) | 4,326 MB | 5.9 | 229.4 | 0.369 |

**For our index** *(arithmetic, rough)*. At 1 GB of files, 1,036,061 passages, the word lists take 670 MB of 1,871 MB, and one entry in a list about 2.7 bytes. New words in the dictionary are left out, so the truth is higher. The 17 bits come from an index of another kind (see Nardini), so the last row is the roughest.

| Added to each passage | Added bytes | Of the word lists | Of the whole index |
| --- | ---: | ---: | ---: |
| 20 words | 56 MB | 8 % | 3 % |
| 100 words | 280 MB | 42 % | 15 % |
| 160 learned weights at 17 bits | 352 MB | 53 % | 19 % |

So size alone does not rule it out. Our index also holds the texts, which the published sizes seem to leave out.

## The ways side by side

The last two columns are *reasoning*: no source measures them.

| Way | Index after | Cost to index a passage | Model on the device | A changed text | A changed model or list |
| --- | --- | --- | --- | --- | --- |
| **Written questions, appended** | 1.6 to 2.0 times *(arithmetic)*; 1.3 filtered | 8 ms for 5 questions, 52 ms for 40, on a large graphics card; the filter 6 to 35 ms more *(arithmetic)* | Yes, a writing model, or the work is done elsewhere | Its passages written again | Every passage again |
| **Learned weights, words added** | 1.8 to 5.9 times *(arithmetic)* | About 3 ms on a graphics card *to choose the words (arithmetic)*, and one more pass to weigh them, for which I have no figure; 165 ms for a one-pass model on eight server cores *(published)* | Yes, an encoder | Its passages weighed again | Every passage again |
| **Learned weights, own words only** | About 1 *(published in words)* | One pass of an encoder | Yes | The same | Every passage again |
| **Like words from a list, stored** | Grows with the list; no figure found | A look-up a word *(reasoning)* | **No** | Looked up again | Every passage that holds a changed word |
| **Alternates given by the host or an agent** | Like 20 to 100 words above *(arithmetic)* | Nothing here; the giver pays | **No** | The giver must give them again | The giver decides |
| **Like words asked for at question time** (the rival) | **1** | **Nothing** | No, if a list | Nothing | **Nothing** |

**In an index of two parts** ([the design of updates](../design/incremental-updates.md)) three things follow *(reasoning)*. Alternates of a changed text go into the small part, as its words do; a section left whole would make every update follow the library again. When the parts are folded, stored alternates must be *carried*, not made again. And a new model touches every passage, which is the full build we are trying to leave.

## How exact matches are kept above added ones

| Way | What it promises | Why |
| --- | --- | --- |
| **Appended to the text** | **Nothing** | Counts, lengths and the rarity of words all change, so exact matches change places among themselves. This is where much of the published gain comes from |
| **Learned weights in place of counts** | **Nothing** *(reasoning)* | It is another order altogether, and rare exact words lose *(published, Match Your Words!)* |
| **A field of its own, lower weight** | Less harm, no promise | The text's own counts stay whole. But the scores are added, so two exact matches can still change places, and a passage with one own word and three added ones can pass one with two own words |
| **A ceiling on the added score** | **One word only** | If a word keeps at least half its weight for itself, a real match for *that word* beats a translated one (Karimzadehgan and Zhai, read for [sources 7](sources-7-a-small-layer-of-meaning.md)). Over several words the sum can still turn. The order among exact matches is not covered |
| **A bonus no added score can reach** | The same as two lists | It *is* two lists, written as one sum. The own-word score itself must still be worked out without the added words |
| **Two lists, own words first** | **The order of the first list, as far as it is shown** | See the proof below |

**The proof is short, and its form is not new.** Ranking by strict order keeps the order of a higher group by construction: "once a rule separates two documents, later rules have no effect on their relative order" *(published, Meilisearch)*. What is ours is to use it for own words against added ones *(reasoning)*; I found no source that tests that. Let the first list be *every* passage that today's search matches, in today's order, worked out from today's index alone. Let the second be the passages that added words find, less every passage of the first. Show the first list, then the second. Nothing in the first was worked out from an added word, so each passage in it has the score and place it has today.

**It holds only while all of these do:**

1. Added words have their own lists, counts, lengths and rarity. One shared number, such as how many passages hold a word, breaks it.
2. Nothing re-orders the joined list afterwards.
3. Near spellings and "nothing found" are still decided from the own words alone.
4. Both lists obey the same rights and folders.
5. **The second list leaves out every passage that the own words match, not only those shown.**

**What it promises when the first list is cut off** *(reasoning)*. A search shows the first *n* and stops. Then the promise covers only what is shown: those stand where they stand today. It does not say that every exact match stands above every added one.

*A small case.* The question is "boat repair", and two places are shown. P1, P2 and P3 hold *boat*; P4 holds neither word. *Repair* was added to P3, and both words to P4.

| Rule | Shown after P1 and P2 | What is wrong |
| --- | --- | --- |
| Leave out only what was shown | P3, as "found by an added word" | **A false label:** P3 holds *boat* itself |
| Leave out every own-word match | P4 | The label is true. But P3, an exact match, is not shown and P4 is: "exact above added" fails past the cut |
| The same, and the second list only when the first has ended | P3, when the reader asks for more; then P4 | Nothing |

So either the second list waits for the end of the first, or it stands apart under its own name and the reader is told that more exact matches follow.

**Its price** *(reasoning)*. If one word is enough to count as exact, any passage that holds one word of the question, even a small one, is in the first list. For a question of several words the first list is nearly always long, and the second is never seen. There are two ways out:

- **A stricter meaning of "exact".** Only passages that hold all the telling words of the question stand in front. The added matches come next, then the rest. The order inside each group stays today's, but the third group moves down. HYP-8's fence is of this kind.
- **Reserved places, shown apart.** The first eight stay; two more are shown under their own name. HYP-8 showed this form and gave it no mark.

**The answer must say which it is.** A passage found by an added word should be marked "found by an added word: *x*". The added word must never be quoted as if the text said it. For a model that reads the answer, this matters more than the order.

## What fits a phone

| What | Verdict | Grounds |
| --- | --- | --- |
| Like words from a list, or alternates given with a text | **Fits** | No model. Bytes as above |
| The same list, used when the question comes | **Fits, and is cheaper to change** | No bytes, no new form on disk |
| A small encoder, 20 to 30 million parameters, once a passage in the background | **Perhaps** | At 2 ms, 10,000 passages take 20 seconds, and the 1,036,061 passages of our 1 GB stage 35 minutes *(arithmetic, from a maker's figure for a model of another kind)*. Heat, longer passages and the step over a whole vocabulary are left out. The only small one I found is English, and wants to run on the question too |
| An encoder of 110 million parameters without a neural chip | **Not for a large library** | 165 ms a passage on eight *server* cores: 28 minutes for 10,000 passages, 47 hours for our 1,036,061 *(arithmetic)*. A phone is slower |
| A model that writes questions | **Does not fit** | 5 questions of 8 tokens (my guess at a length) at 23.67 tokens a second: 1.7 seconds a passage, 4.7 hours for 10,000, about 490 hours for our 1,036,061. With 30 questions, 28 hours and about 2,900. Reading the passage is not counted. **The battery:** 20 runs of 819 tokens took 5 %, so a charge writes about 328,000 tokens; 10,000 passages at 5 questions are 400,000, about 1.2 charges. On the Galaxy, 10.7 hours and about 2.2 charges *(all arithmetic, from version 2 of the phone study, one phone of each kind and one model)* |

## What goes wrong

1. **Invented words.** Passages get questions they do not answer. Examples in the papers: *troy* for a text on barley, *quiz* for one on the Manhattan Project. The known filter needs a second, larger model, and helped on the web set but mostly not elsewhere (Doc2Query++; and Mansour and others for learned weights **[check]**).
2. **Common words' lists grow.** Added words are mostly ordinary ones, so the longest lists get longer: 30 to 230 different words a passage at the extreme. A question then has more to read *(reasoning)*; the published times rise with the size.
3. **True rarity is lost** if added and own words share a count.
4. **Languages.** I found no figure for Tamil for any way on this page. The question writer for 14 languages leaves it out, and so does the published table of the weigher for many languages. Yet the need is real there. In a public Tamil set of 200 questions, 27 share no written word with a judged text, and 21 share none in any form today's engine knows *(our measurement, the Test of [S9-T15](../../tasks/S9-T15.md), point 5)*.
5. **Two builds may differ.** A writer that samples gives other words each time. Answers would then depend on when a text was indexed. A fixed choice of words avoids it, at some loss of variety *(reasoning)*.
6. **A new model means everything again,** and until it is done, old and new weights stand side by side and do not compare *(reasoning)*.
7. **Rights.** An added word tells something about its text, so it carries that text's labels. A list *learned from* the files may tell one reader about files he may not see, as HYP-8 found for its candidate B.

## What a trial of ours would have to measure

In this order; each step can end it.

1. **Count first.** For how many questions of a fresh set does a right passage hold *none* of the question's words? If one word is enough to be exact, that is all an added list can win. And for how many does it hold some of them but stand outside the first 50? Those can be won only under the stricter meaning. If both are few, stop.
2. **Order kept:** the first list the same, score for score, with added words on and off, and no own-word match in the second list. One difference ends it.
3. **Found below:** right passages the second list brings, at 5 and 10 places. **The mark is recall below exact matches, not nDCG@10,** which can hardly see it.
4. **Wrong ones shown there,** also for questions with no answer.
5. **The rival:** the same like words asked for at question time, in the same second list. If it does as well, nothing belongs in the index.
6. **Added words nobody would defend:** a person judges a sample; numbers, names, opposites and denials apart.
7. **Bytes:** the index, and what one changed text writes in the two-part shape.
8. **Time and battery** for each passage on one phone, hot, only if a model is still in the race.
9. **Tamil apart from English,** never in one mean.
10. **The reader:** does a model answer better with the second list, or does it take a near miss for the answer?

The sets HYP-8 judged are spent; this needs fresh questions.

## Not found, and not opened

- **A published test that leaves the order of exact matches alone** and measures only what is gained below it.
- A proof for any weighted form over several words. I made 20 searches and looked at their first results only; this is not a survey of the whole literature.
- Speed or battery on a phone for a model that gives *word weights*. The phone figures are for its neighbours.
- Any figure for Tamil with words added at indexing.
- A test on a small private library.
- The size in bytes of the newest weights that need no model for the question, in an ordinary word index.
- The measured cost of a changed text or a changed model. Sources say it in words only.
- A tested filter for single invented words.
- **Not opened:** Billerbeck and Zobel 2005 (refused); Ma and others, SIGIR 2022, a rerun of learned weights and written questions (a PDF that did not come out as text); Efron and others, SIGIR 2012, on short texts; Mansour and others, SIGIR 2024 (above). Of Polyakov and others, [*Understanding Wacky Weights*](https://arxiv.org/abs/2605.19628) (preprint 2026), on added words that seem to have nothing to do with the text, I read the abstract only.

## Least certain

- **Nearly all large gains come from one set, on which the models were trained.** Written questions gain about 0.09 there (RR@10) and 0.004 to 0.032 on five sets outside it (nDCG@10; the two measures are not the same, so this is a hint only). Learned weights lose to BM25 on some sets outside it and win on others.
- Three findings disagree: whether more weight on a text's own words is enough (much of the gain on the web set, not on the forum set, and not outside the web set in SPRINT); whether the filter helps; and whether learned weights beat BM25 away from the web.
- Three of the best figures are the makers' own.
- The phone's sums are mine, from one phone of each kind, one writing model and one maker's table. They could be wrong by several times. The verdict on writing questions would survive that; "perhaps" for a small encoder might not.
- The bytes for our index use a mean entry of today's lists. Added words may be rarer and cost more.
