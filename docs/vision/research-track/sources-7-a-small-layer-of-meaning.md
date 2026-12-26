# Sources 7: a small layer of meaning over word matching

**Status: Proposed; research, nothing adopted.** Read on 26 December 2026 for [S8-T35](../../tasks/S8-T35.md) by Claude Opus 5.6, the writer of [HYP-8](hyp-8-a-small-layer-of-meaning.md).

**The question.** How much of the gain of "meaning" can be had from a person's own files alone, with nothing downloaded, at a cost a phone can pay, and with an answer that can still say why each result came?

**How a figure is marked.** *read* means: read by me on the page, whose text a small program of mine took out of the file. **[check]** means: it came only through a search tool that sums up, or second hand. Figures are the sources' own. What is ours is marked *(arithmetic)* or *(our reading)*.

**Words.** *MAP* or *average precision*: one number for how high the right results stand in a whole list. *nDCG@10*: the same for the first ten. *Widening*: adding words to a question. *First order*: two words that stand in the same passages. *Second order*: two words that stand beside the same other words, though perhaps never together.

## What they say together

1. **Meaning taught by the corpus itself is about sixty years old, and its results are mixed.** Gains run from nothing to about 25 %, and depend on the collection.
2. **The closest old experiment to a small private library is Lesk's, of 1967 to 1969:** collections of 82, 200 and about 780 texts. One of three gained clearly. About three quarters of the pairs of words he found were sensible, but most of them only inside that collection. Chance pairs of rare words were the main harm.
3. **Small text teaches weakly.** In a test of synonyms, models taught on a million words stood at chance; a phone's library is about that size.
4. **The strongest simple rival is RM3,** which widens a question from its own first results. It gains 15 to 20 % on news and *loses* on short passages of the web. It always harms some questions.
5. **Harm is as well recorded as gain.** In one study plain feedback pushed right texts out of the first twenty in all six test sets, though the average rose.
6. **A match for the word itself should count more than a match through a neighbour.** One study proves a condition for this and finds the best weight there.
7. **Short texts gain most from being widened.** Our passages are short.
8. **Outside models gain more, but the small ones less than one may think.** The best static model stands 1 to 2 points above BM25 on one benchmark in its makers' own table; the dense static model it was made from stands below BM25.
9. **What ships as "semantic search" needs a trained model** in every product whose page we opened. One shipped tool finds related words from the index alone, and leaves it to the host to use them.
10. **The gap we see is narrow** ([below](#the-gap-as-far-as-we-searched)).

## (a) Word matching as a cosine

**What it is.** Each text is a long list of numbers, one for each word; two texts are alike if their lists point the same way. BM25 is such a product too: rarity on the question's side, a dampened count on the passage's side. Its length rule stands where the cosine's division by length would.

| Source | Read | Learned, stored, needed | What it says |
| --- | --- | --- | --- |
| Lù, [*BM25S*](https://arxiv.org/abs/2407.03618) (preprint 2024) | Part | Nothing learned | Works out BM25's parts when indexing and stores them as a sparse table. A question is then a sum over few columns. It shows that BM25 *is* a sparse product; it does not change the order |
| Wong, Ziarko and Wong, *Generalized vector space model* (SIGIR 1985) | Not opened, named in others | The corpus | **The maintainer's thought in its oldest form:** words are not at right angles to each other, so a table of how words go together stands between question and text. **[check]** |
| Sidorov and others, [*Soft Similarity and Soft Cosine Measure*](https://www.scielo.org.mx/pdf/cys/v18n3/v18n3a7.pdf) (2014) | Part | Any table of likeness of words | The same product, named *soft cosine*. Tried on questions of a language exam, not on search |
| Novotný, [*Implementation Notes for the Soft Cosine Measure*](https://arxiv.org/abs/1808.09407) (CIKM 2018) | Part | The same | If each word keeps only a few neighbours, the soft cosine costs about as much as a plain one |
| Li and others, [*BMX*](https://arxiv.org/abs/2408.06643) (preprint 2024) | Part | Nothing learned for its plain form | BM25 plus a term for how much of the question is covered. BEIR average 41.52 against 40.36 *read*. **Its "semantic" form asks a large language model for other wordings** |
| Mayfield and McNamee, [*The HAIRCUT Information Retrieval System*](https://secwww.jhuapl.edu/techdigest/Content/techdigest/pdf/V26-N01/26-01-Mayfield.pdf) (2005) | Part | Nothing. Stored: a larger index | Pieces of 4 and 5 letters "significantly outperformed words" in eight European languages, and by more than 40 % in Arabic *read*. No Tamil |
| Sahu and Pal, [*A study on language-independent stemmer in the Indian language IR*](https://aclanthology.org/2025.globalnlp-1.20.pdf) (2025) | Part | The corpus, or nothing | Joining word forms by their company in the corpus, MAP at best: Hindi +3 %, Gujarati +20.8 % (0.199 to 0.241) *read*. Cutting words to their first letters does nearly as well. **Tamil is named as future work** |

**For:** pieces of words help most where endings are rich. **Against:** they match spellings, not meanings, and make the index larger.

## (b) Meaning taught by the corpus itself

**What it is.** Count which words stand together; let a word answer, more weakly, for those that keep its company. The forms differ in whether the counts are used as they are, pressed into few numbers (LSA, random indexing), or read as chances that one word "translates" another.

### Tried on small collections

| Source | Read | What it says |
| --- | --- | --- |
| Lesk, [*Word-Word Associations in Document Retrieval Systems*](https://www-nlpir.nist.gov/projects/irlib/pubs/irs13/irs13_text/p9-01.txt) (report ISR-13, 1967; journal 1969) | Pages 1 to 27 of the chapter, from a scan with faults | A question *and* a text get the words whose lists of texts have a cosine above a cut. **200 abstracts in aeronautics, 42 questions: "a definite superiority". About 780 and 82 texts: "of doubtful significance".** Of 332 pairs looked at, 16 % were related in general language, about 73 % in the sense of that collection. **With words of every frequency the result "is usually inferior" to plain matching; with words found 6 to 50 times it was better at every point.** Most of the gain came from *raising texts that already matched*, not from finding new ones. Second-order pairs gave "no advantages over first-order associations" and no useful synonyms |
| Gauch and Wang, [*A Corpus Analysis Approach for Automatic Query Expansion*](https://www.ittc.ku.edu/publications/documents/Gauch1997_CIKM97.pdf) (CIKM 1997) | Whole, quickly | Second order, windows of 7 words. News: +7.6 % on new questions. **1,239 medical papers: +21.6 % on average,** from 28.5 % by loose judgement to 6.7 % by strict *read*. Without evening out the weight of the added words, the gain was gone. *Buy* and *sell* come out as neighbours |
| Qiu and Frei, *Concept based query expansion* (SIGIR 1993) | Not opened | Adds words near the *whole question* and not near one word. 18 to 30 % on small collections, as Gauch and Wang report it **[check]** |

### Tried on large collections

| Source | Read | What it says |
| --- | --- | --- |
| Peat and Willett, [*The limitations of term co-occurrence data for query expansion*](https://ideas.repec.org/a/bla/jamest/v42y1991i5p378-383.html) (1991) | Abstract | **The best-known warning.** Words that stand together tend to be frequent ones, which tell texts apart badly. Widened questions did no better, "or even less" *read* |
| Xu and Croft, [*Query Expansion Using Local and Global Document Analysis*](https://pubweb.eng.utah.edu/~cs7961/papers/XuCroft-SIGIR96.pdf) (SIGIR 1996) | Whole results | Associations over the whole corpus: +7.8 % and +3.4 %, and *worse* at the very top of the list. Associations only in the passages that answer the question ("local context analysis"): +23.5 % and +24.4 % on news, **+5 % at best on 11,953 legal texts** *read*. It harmed 11 of 49 questions, plain feedback 21 |
| Karimzadehgan and Zhai, [*Estimation of Statistical Translation Models Based on Mutual Information*](https://timan.cs.illinois.edu/czhai/pub/sigir10-tm.pdf) (SIGIR 2010) | Whole results | A word may be "translated" by others, by how much they tell about each other. Average precision 0.248 to 0.272, 0.195 to 0.200, 0.183 to 0.187, 0.248 to 0.249 *read*. **On top of feedback the gain is nearly nothing** in three of four. **It gives a condition under which a real match is never beaten by a translated one: a word keeps at least half of its weight for itself.** The best share was 0.5 to 0.8. It also tests by *taking the question's words out of the right texts*: there the gain is largest |
| Berger and Lafferty, *Information Retrieval as Statistical Translation* (SIGIR 1999) | Not opened; the [thesis](https://www.csd.cs.cmu.edu/sites/default/files/phd-thesis/CMU-CS-01-110.pdf) opened, its tables did not come out | The first of the translation models. It learns from invented pairs of question and text. No figure given here |
| Dumais, [*LSI and TREC-2*](https://trec.nist.gov/pubs/trec2/papers/txt/10.txt) (1993) | Part | Presses words and texts into about 200 numbers. "As much as 30 % better in some cases" on earlier small collections; 16 % with short questions here *read*. 18 hours of a workstation for 68,385 texts. New texts are "folded in" to a space that no longer fits them exactly |
| Atreya and Elkan, *Latent semantic indexing (LSI) fails for TREC collections* (2010) | Not opened (refused) | None of the forms tried was worth having on TREC 2, 7, 8 and 2004 **[check]**. **It contradicts the line above; both are kept** |
| Terra and Clarke, *Scoring missing terms in information retrieval tasks* (CIKM 2004) | Abstract, by a search tool | **The nearest to our first candidate:** a neighbour counts only in a text where the question's own word is missing, so the question does not drift. "Significant improvement", no figure seen **[check]** |

### How much text the teaching needs

| Source | Read | What it says |
| --- | --- | --- |
| Sahlgren and Lenci, [*The Effects of Data Size and Frequency Range on Distributional Semantic Models*](https://arxiv.org/abs/1609.08293) (EMNLP 2016) | Whole results | Synonym test, chance 25 %. **Taught on 1 million words: 15 to 27.5 %, for every model.** On 10 million: PPMI 52.5, random indexing 47.5, word2vec 43.75. On 1,000 million word2vec leads with 76.25 *read*. None of the usual models "work well in situations with small data" |
| Levy, Goldberg and Dagan, [*Improving Distributional Similarity*](https://aclanthology.org/Q15-1016/) (TACL 2015) | Part | Plain counts, set well, stand level with learned word vectors on many tests |
| Sahlgren, [*Vector-based semantic analysis … random labelling*](https://aclanthology.org/W01-1721.pdf) (NODALIDA 2001) | Part | Each word gets a fixed random row of few +1 and −1; a word's meaning is the sum of its neighbours' rows. On the same test 65.6 % on average with words as they stand *read*. New text is only added on |

### Two witnesses: spelling and company

| Source | Read | What it says |
| --- | --- | --- |
| Croft and Xu, [*Corpus-Specific Stemming using Word Form Co-occurrence*](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=97) (report; TOIS 1998) | Part; its digits did not come out | Two forms of a word stay joined only if they also stand together in the corpus. Better or steadier than a plain stemmer **[check]** |
| Baroni, Matiasek and Trost, [*Unsupervised discovery of morphologically related words*](https://arxiv.org/abs/cs/0205006) (2002) | Part | Likeness of spelling *and* company. In German the best 1,000 pairs were 96 % right, 4,000 pairs 65 % *read*. Not tried in search |

**For the family:** +21.6 % on 1,239 papers. **Against it:** on a million words, no better than chance.

## (c) Widening a question from its own first list

**What it is.** Ask once, take the words that stand out in the first results, ask again with them. Nothing is stored but a way to read a passage's words. A question costs two searches and the reading of about ten passages.

| Source | Read | What it says |
| --- | --- | --- |
| Rocchio (1971); Lavrenko and Croft, *Relevance-Based Language Models* (SIGIR 2001); Abdul-Jaleel and others (TREC 2004) | Not opened | The method. RM3 mixes the question with the words of its first results. Usual settings: 10 passages, 10 words, half the weight on the question **[check]** |
| Yang and others, [*Critically Examining the "Neural Hype"*](https://arxiv.org/abs/1904.09171) (SIGIR 2019) and Lin, [*The Simplest Thing That Can Possibly Work*](https://arxiv.org/abs/1904.08861) (preprint 2019) | Whole results; part | News (Robust04), MAP: BM25 about 0.253 to 0.255, **with RM3 as it comes 0.290, tuned 0.303** *read*. More than half of the papers they looked at report a best below untuned RM3 |
| Nogueira and others, [*Document Expansion by Query Prediction*](https://arxiv.org/abs/1904.08375) (2019) | Part | **Short passages: RM3 falls below BM25,** 15.3 to 12.7 and 18.4 to 16.7 *read* |
| Thakur and others, [*BEIR*](https://arxiv.org/abs/2104.08663) (2021) | Part | Over 18 sets they tried BM25 with RM3 and "found Anserini BM25 to perform the best" *read* |
| Collins-Thompson, [*Reducing the risk of query expansion via robust constrained optimization*](https://public.websites.umich.edu/~kevynct/pubs/ir0537-collinsthompson.pdf) (CIKM 2009) | Part | Counts the harm. Plain feedback: MAP +5 to +32 %; **of the right texts in the first twenty it lost 23 of 57 up to 171 of 575** in the questions it harmed. On web pages it harmed slightly more questions than it helped. Choosing words under limits cut the loss by 21 to 77 % *read* |
| Lavrenko and Allan, [*Real-time Query Expansion in Relevance Models*](https://maroo.cs.umass.edu/pub/web/getpdf.php?id=617) (report) | Part | "Predicting the value of expansion is unreliable at this time." Working out likeness of texts beforehand makes it nearly as fast as a plain question |
| Zhao, [*Modeling and Solving Term Mismatch for Full-Text Retrieval*](https://www.lti.cs.cmu.edu/people/alumni/alumni-thesis/zhao-le-thesis.pdf) (thesis 2012) | Abstract and pieces | **A word of a question is missing from 30 to 50 % of the right texts** *read*. Widening the words most likely to be missing gains most; the good words there came from people |

**For:** 0.253 to 0.290 on news. **Against:** 18.4 to 16.7 on web passages.

## (d) Widening the text without a trained model

**What it is.** A text borrows words from its neighbours, its cluster, or the file it is part of. Stored: for each passage its nearest others, or its cluster. A new file changes its neighbours' borrowing too.

| Source | Read | What it says |
| --- | --- | --- |
| Liu and Croft, [*Cluster-Based Retrieval Using Language Models*](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=490) (SIGIR 2004) | Tables | +1.6 to +6.9 % over plain ranking on five collections. **On top of feedback mostly +0.3 to +1.5 %** *read* |
| Tao and others, [*Language Model Information Retrieval with Document Expansion*](https://aclanthology.org/N06-1052/) (2006) | Results | Each text borrows from its nearest: +4 to +16 %. **On texts cut to 30 % of their length +41 %, at full length +16 %** *read* |
| Fernández, Losada and Azzopardi, [*Extending the language modeling framework for sentence retrieval to include local context*](https://tec.citius.usc.es/ir/pdf/irjournal10.pdf) (2011) | Part | A sentence borrows from the sentences round it and from its document: MAP up to +13.8 % over the baseline without. No clear gain in the first ten *read* |
| Wang and others, [*DAPR*](https://arxiv.org/abs/2305.13915) (ACL 2024) | Part | "Major errors (53.5 %)" of trained passage retrievers are "due to missing document context" *read* |
| MacAvaney and others, [*Adaptive Re-Ranking with a Corpus Graph*](https://arxiv.org/abs/2208.08942) (CIKM 2022) | Abstract | Neighbours of good results are looked at too. It needs a strong second ranker |

**For:** +41 % on very short texts. **Against:** nearly nothing left once feedback is there.

## (e) What needs a model from outside: the bar

Not tried here. It is what the rest is held against.

| Source | Read | Size and need | What it says |
| --- | --- | --- | --- |
| Formal and others, [*SPLADE v2*](https://arxiv.org/abs/2109.10086) (preprint 2021) | Part | A transformer, trained on judged questions; it reads every passage | Learned widening of texts and questions. MS MARCO MRR@10 0.184 to 0.368; 14 sets, average nDCG@10 0.440 to 0.500 *read* |
| Nogueira and others, doc2query (as above) | Part | A model that writes likely questions for each passage | 18.4 to 21.5 *read* |
| BEIR (as above) | Part | Many | Away from the data they were taught on, six trained first rankers of eight stood **below** BM25 on average: −47.7 % to −2.8 %. ColBERT +2.5 %, a second ranker +11 % *read* |
| [Model2Vec results](https://minish.ai/packages/model2vec/results/) and the card of [shimmer](https://huggingface.co/minishlab/shimmer) (makers' pages, no paper) | Whole | **shimmer: 851 KB on disk, one weight for each piece of a word and no model run for a question.** English | BEIR nDCG@10: BM25 41.3, the dense static model 37.7, **shimmer 42.3 on one page and 43.0 on the other**. On another set 32.2 against 39.4 *read; a maker's own measurement; the two pages differ* |
| Diaz, Mitra and Craswell, [*Query Expansion with Locally-Trained Word Embeddings*](https://arxiv.org/abs/1605.07891) (ACL 2016) | Results | Word vectors | Vectors taught on the question's own topic beat general ones: nDCG@10 0.514 to 0.563, against 0.545 *read* |
| Roy and others, [*Using Word Embeddings for Automatic Query Expansion*](https://arxiv.org/abs/1606.07608) (2016) | Part | word2vec taught on the collection | Better than no widening, **below RM3 in MAP on every set**: 0.230 to 0.241, RM3 0.263 *read* |

**The bar for this engine is small and near:** a published file of under one megabyte claims 1 to 2 points over BM25 in English. If the user's own files cannot give that much, the honest answer may be the small file. For Tamil the same family has a multilingual model; no Tamil figure was seen.

## (f) Putting two lists together

| Source | Read | What it says |
| --- | --- | --- |
| Bruch, Gai and Ingber, [*An Analysis of Fusion Functions for Hybrid Retrieval*](https://arxiv.org/abs/2210.11934) (2023) | Part | A weighted sum of evened-out scores beats joining by place on every one of nine sets, for example 0.454 against 0.425. **Joining by place fell below the better single list on four of the nine,** for example 0.425 against 0.441 and 0.675 against 0.682 *read*. It is touchy about its constant |
| Yeung, Clarke and others, [*Task-Specific Query Expansion*](https://trec.nist.gov/pubs/trec12/papers/uwaterloo.genomics.robust.pdf) (TREC 2003) | Part | *Tiers*: stricter questions first; what they find stays before what the looser ones find *read* |

**Which is safe:** none in general. Joining by place is safe against scores of different size, not against a weak second list. Only tiers *cannot* push down what stood in the first list, and then the second list is seen only when the first is short *(our reading)*.

## (g) Other plain signals of likeness

| Signal | Source | What it can and cannot do here |
| --- | --- | --- |
| **Nearness of the question's words** | Tao and Zhai (SIGIR 2007) **[check]**; Svore and others, [*How Good is a Span of Terms?*](https://ciir-publications.cs.umass.edu/pub/web/getpdf.php?id=936) (SIGIR 2010), part | Helps on longer texts. It re-orders passages that hold the words; it finds nothing new, and is no layer of meaning |
| **Compression distance** | Cilibrasi and Vitányi, [*Clustering by compression*](https://arxiv.org/abs/cs/0312044), part. A later note finds a plain distance of word bags better than gzip at sorting texts **[check]** | Two texts are alike if they pack well together. It sees shared strings, not shared meaning, and each question would pack with each passage. We saw no figure for ranking beside BM25 |
| **MinHash, SimHash** | Not opened for this page | Small marks for "nearly the same text". Good for copies |
| **Very many dimensions, random signs** | Kleyko and others, [survey, part one](https://arxiv.org/abs/2111.06077), opening only | Random indexing is one use of it. The signs carry no meaning; the counts do |

## (h) What products ship today

| Product and page | What it calls semantic | What it needs |
| --- | --- | --- |
| [Elasticsearch](https://www.elastic.co/docs/solutions/search/semantic-search), [ELSER](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-elser) | A field that is turned into learned weights or vectors | A model to download and run, or a service |
| **Elasticsearch, [significant_text](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-significanttext-aggregation.html)** | Not called semantic. **Finds, at question time, words that stand out in the first results against the whole index;** its example: "H5N1" for "bird flu", "to help expand queries" | Nothing but the index. It reads the texts again, and advises about 200 of them. The host decides what to do with the words |
| [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/semantic-search-overview) | A second ranking by Microsoft's models, and rewritten questions | A paid service |
| [OpenSearch](https://docs.opensearch.org/latest/vector-search/ai-search/semantic-search/), [Vespa](https://docs.vespa.ai/en/learn/tutorials/hybrid-search.html) | Vectors beside words | A model. Vespa's own tutorial: words 0.321, vectors 0.308, the best mix 0.342, joining by place 0.323 *read* |
| [Meilisearch](https://www.meilisearch.com/docs/learn/ai_powered_search/getting_started_with_ai_search), [Typesense](https://typesense.org/docs/guide/semantic-search.html), [Algolia](https://www.algolia.com/doc/guides/ai-relevance/neuralsearch/get-started/) | Vectors beside words | A provider's key; a built-in model or a key; a paid plan |
| [Apple Core Spotlight](https://developer.apple.com/documentation/corespotlight/csuserquery) | "Lexical and semantic searches" on the device | The system's own model. Developers report in its forum that they see no semantic results **[check]** |
| [Windows search](https://support.microsoft.com/en-us/topic/da061c83-af6b-095c-0f7a-4dfecda4d15a) | Semantic index on the PC | A PC with the special chip. Six languages; **for all others word search** *read* |
| [SQLite FTS5](https://sqlite.org/fts5.html) | Nothing | Synonyms only if the host writes them |

**What this shows.** For Tamil, on a device, the pages we opened offer words and nothing more, or a general multilingual model.

## Nearest to our candidates

| Our candidate in [HYP-8](hyp-8-a-small-layer-of-meaning.md) | Nearest published | What differs |
| --- | --- | --- |
| **A. Words that stand beside it** | Lesk 1967; the generalized vector space; Terra and Clarke 2004 (only where the word is missing); Karimzadehgan and Zhai 2010; **[*The Semantic Knowledge Graph*](https://arxiv.org/abs/1609.00464)** (Grainger and others, 2016, part): ties between words worked out at question time from the index alone, "tens to hundreds of milliseconds" on servers, no figure for ranking | The *fence*, which keeps passages with the question's own words in their place; the passages that taught a tie are named in the answer; only passages the asker may see teach |
| **B. Words in the same places** (the second view's candidate) | Gauch and Wang; Pantel and others; random indexing | A guard by the question's other words, a file counted once, fixed limits. An arrangement, not an idea |
| **C. Two witnesses** | Croft and Xu; Baroni and others | Used for widening at question time, on Tamil |
| **D. The file lends its words** | Fernández and others | The fence, and the line it was lent from |

## Held against the second view

The reviewing agent's tenth comment (26 December 2026), kept in the comments page as comment 10, names these. All were opened by me on 26 December.

| It names | Read | Does it say what the comment says? | Had we it? |
| --- | --- | --- | --- |
| Soft cosine, notes (Novotný) | Part | Yes. The warning that a one-sided table of neighbours gives no true cosine is the comment's own, and right | Yes |
| Charlet and Damnati, [*SimBow*](https://aclanthology.org/S17-2051/) (SemEval 2017) | Part, with results | Yes, and more: **a direct measurement of the maintainer's thought.** Ordering ten found questions, MAP: cosine with word weights 69.4, 75.5, 44.4; soft cosine with ties learned from 100 million words of the same forum 75.2, 78.0, 45.3; with ties by *spelling* 70.0, 76.3, 46.1 *read*. It orders ten given texts; it does not search | **Missed** |
| Sahlgren, [*Random Indexing*](https://www.ercim.eu/publication/Ercim_News/enw50/sahlgren.html) (ERCIM News 2002) | Whole | Yes: added to as text comes, no pressing afterwards. No measurement | By another paper of his |
| Moreo and others, [*Lightweight Random Indexing*](https://www.ijcai.org/proceedings/2018/0801.pdf) (IJCAI 2018) | Part | In part. It is about **sorting texts of many languages into classes**, with training, not about finding | Missed; it bears little on search |
| Pantel and others, [*Web-Scale Distributional Similarity*](https://aclanthology.org/D09-1098/) (EMNLP 2009) | Part | Yes: likeness through lists of contexts, 500 million terms in 50 hours on 200 machines *read*. Used to grow lists of names | **Missed.** It shows that bounding the pairs is solved |
| Bojanowski and others, [*fastText*](https://aclanthology.org/Q17-1010/) (TACL 2017) | Part | Yes: pieces of words with *learned* vectors. Tested on likeness of words in nine languages, not on search | By name only |
| [SPLADE](https://arxiv.org/abs/2107.05720), [BEIR](https://arxiv.org/abs/2104.08663) | Part | Yes | Yes |
| Vulić and Korhonen, [*Injecting Lexical Contrast into Word Vectors*](https://aclanthology.org/W18-3018/) (2018) | Part | Yes: words and their opposites have like company, and **lists from outside** part them | **Missed** |
| Glavaš, Ponti and Vulić, [*Semantic Specialization*](https://aclanthology.org/D19-2007/) (2019) | Abstract of a tutorial; its file was not found | Yes, as an overview | Missed |
| Roth and Upadhyay, [*Discourse Markers … Synonym–Antonym Classification*](https://aclanthology.org/N19-1390/) (2019) | Part | Yes. **Fewer than a dozen words like *while* and *but* between two words point to opposites;** +4 to +10 points in Vietnamese and Hindi *read*. It leans on word vectors too | **Missed. The only way seen to find opposites in a small language with little from outside** |
| Weller and others, [*When do Generative Query and Document Expansions Fail?*](https://aclanthology.org/2024.findings-eacl.134/) (2024) | Part | Yes, with a limit the comment leaves out: the widening there is **written by large language models**. It helps weak rankers and mostly harms strong ones | **Missed** |

**What we have and it lacks:** Lesk's small collections, Peat and Willett's warning, local context analysis, RM3 as the rival to beat and its loss on short passages, the counts of harm, the condition for exact matches, the size of text that teaches, Terra and Clarke, ties at question time, widening by the file, and the leak through counts.

## The gap, as far as we searched

**We found no published work that does these together, after the searches named here:** ties between words worked out at question time, taught only by what the asker may read, each shown with the passages that taught it, and held so that a passage with the question's own words never loses its place, measured on a small private library. **Each piece is published alone:**

- ties at question time: the Semantic Knowledge Graph, significant_text;
- the asker's own files as teacher: Chirita, Firan and Nejdl (CIKM 2006, SIGIR 2007) widen *web* questions from a person's desktop **[check]**;
- **rights:** Büttcher and Clarke, [*A Security Model for Full-Text File System Search in Multi-User Environments*](https://static.usenix.org/event/fast05/tech/full_papers/buettcher/buettcher.pdf) (FAST 2005, part), show that counts over all files tell a user about files he may not read. They speak of the counts of ranking. That ties between words leak in the same way is *our reading*; we found nobody who says it;
- a widening shown as the reason: [Abolghasemi and others](https://irlab.science.uva.nl/wp-content/papercite-data/pdf/abolghasemi-2023-explainability.pdf) (2023, abstract), where widening words often fail to explain a ranking truly; menus of related words, as Joho, Sanderson and Beaulieu's [CiQuest](https://eprints.whiterose.ac.uk/id/eprint/4553/1/ecir04_ciquest.pdf) (2004, opening);
- a fence: tiers, as above.

**Searched, in these words or near them:** explainable widening with the passages that support a tie; showing the texts in which two words stand together; widening from a personal or desktop collection; ties at question time and access rights; leaks through term statistics and suggestions; widening that never displaces exact matches; widening only for missing words; associations updated as files change, on a device; stemming and pieces of words for Tamil. **Patents were seen in the results and not read.** A person who knows the field should look before anyone says "new" aloud.

**Two more gaps that others name:** Sahlgren and Lenci call learning from small data an open direction; the comparison for Indian languages leaves Tamil to future work.

## Not found, and not opened

- A test of corpus-taught ties on a *personal* library, of any date.
- A Tamil figure for any method of (b), (c) or (d). The figures for Tamil in [the third file](sources-3-vectors-and-judging.md) remain the only ones.
- Not opened: Wong 1985, Qiu and Frei 1993, Berger and Lafferty 1999, Rocchio, RM3's first papers, Terra and Clarke 2004, Atreya and Elkan 2010, Chirita 2006 and 2007, Tao and Zhai 2007. Two sites refused; the others were not reached.

## Weakest point

The best figures here are from news of the 1990s, read by professional judges, with questions that have many right answers. A phone's library has few texts, and a question there often has one. Lesk's three small collections are the nearest, and they do not agree with each other. And nearly all of this page was read by one model, quickly, for its tables; few of the papers were read whole.
