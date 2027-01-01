# Alternate terms mined from a small private body of text, with no model: what is published

*Written by a second session working for the maintainer, with three Opus 5.5 researchers; checked and placed by one Opus 5.6 agent, which wrote none of it, for [S8-T81](../../tasks/S8-T81.md), 31 December 2026.*

**Status: Proposed research, nothing adopted.** Published work only; the one table of our own figures is headed "Ours". Every place the verifier changed is listed in the [Test](../../tasks/S8-T81.md#test-verifier-31-dec-2026).

**Three warnings from the verifier.**
- **Lines 6, 7 and 8 of "In short" said more than their sources do, and are rewritten.** That small collections gain most, that an alternate must always weigh less, and that local methods hurt fewer questions *than global tables* are not shown by the works cited.
- **One "not found" line is broken:** a count table has been measured against small trained vectors, for search, on the same texts (ZK15, CK16; §4). They disagree about which is better. Neither is as small as a phone's library.
- **Some figures here could not be checked at their source** (XC96, G94, V93, AWJ16, S05, KKH00, CR12). They stand as the second session read them and are marked **[check]** where the page leans on them.

**Marks.**
- Figures: *(published)* = read on the source's own PDF or page. *(arithmetic)* = computed here from published figures. *(reasoning)* = inference, not a measurement. **[check]** = seen only through a summarising tool or second hand.
- Sources: **whole** / **in part** / **abstract** = how much of the source was read.
- *(verifier)* = added or rewritten by the verifier, read in the source unless marked. "We" elsewhere is the second session.

## In short

1. The searched texts alone can yield alternates, by counting which words occur near the same words. The main methods are PMI/co-occurrence tables, Lin/Curran thesauri, random indexing, LSA/SVD and Brown clusters. None needs a model at question time: look-up is a table read *(reasoning)*.
2. Size is the binding limit. At 1M words no method beats chance on the ESL synonym test, and only PPMI (26.25 %) and truncated SVD (27.50 %) pass the 25 % of chance on TOEFL, by a question or two of 80 *(arithmetic, verifier)*. At 10M words the best method, PPMI, gets 52.5 % on TOEFL; at 1B the best, skip-gram, gets 76.25 % *(published, SL16)*.
3. On *tests of words*, count methods hold up better than small trained vectors when text is short: LSA/SVD in all three studies *(published: SL16, A17; AWJ16 **[check]**)*. In SL16 this holds for every count method at 1M words, but at 10M only for PPMI and ISVD: random indexing and TSVD fall behind skip-gram there. *In search* the evidence goes both ways (§4) *(verifier)*.
4. A thesaurus extracted from 9.4M words puts a thesaurus-listed word first for 40 % of test nouns; at 2.3M words, 27.5 %. Quality falls log-linearly with corpus size *(published, CM02s)*. "Listed" is generous: three thesauri joined, any place in the entry.
5. Most pairs that come out are *related*, not *alike*. On 300M words of Dutch, the nearest neighbour was a true synonym for 14 % of nouns *(published, HPGS08)*. Antonyms (*ally* for *adversary*) and same-kind words (fruits for *orange*) are a known, published failure *(published, L03)*.
6. In search, a thesaurus mined once from the whole collection mostly raised average precision in print, by very different amounts: +21.6 % on average on 1,239 abstracts (GW97, SMART); on large news collections +2 % to +11 % for long questions and +14 % to +33 % for short ones (MTT99, SMART; JC94 and XC96, INQUERY; CK16, Indri) *(published)*. **Short questions gain most. That small collections gain most is not shown:** the one study with both (JC94) gained less on its small one and concludes that a larger collection makes a better thesaurus *(verifier; the handed-in line said the reverse)*.
7. **How much an alternate should weigh is not settled in print** *(verifier; the handed-in line said it must weigh less, on V93, GW97 and XC96)*. *For less:* V93 on hand-made synonyms **[check]**; JC94 on its small collection; AM16, whose best weights were 0.2 to 0.4. *Not for less:* JC94 on large news gained most with added phrases at the question's own weight; CK16 counted each alternate as the word itself and gained 13.8 %; XC96's best setting gave the block of alternates twice the question's weight **[check]**. GW97 never tried equal weights: what spoiled its gain was groups that did not sum to 1. None of these measures whether exact matches keep their places; that they should is a wish about ranking, not a finding here.
8. Methods that mine the first results at question time (local context analysis, RM3) beat global tables on large collections *(published: XC96 **[check]**, DMC16, RPMG16)*. On harm, XC96 compares two *local* methods: local context analysis hurt 11 of 49 questions (22 %), plain feedback 21 (43 %) *(published / arithmetic)*. **No count of questions hurt by a global table was found** *(verifier; the handed-in line gave the 43 % as a global table's)*. Local methods need a second search per question, not a model.
9. Freshness: counts are additive, and random indexing is "inherently incremental" by design *(published, S05)*. The nearest test for search: an LSI model updated as documents arrive kept average precision not significantly different from a rebuild (p = 0.89 on Medline). Merely folding documents in did differ (p = 0.02), but not on the largest of its three sets, 30,000 documents (p = 0.97) *(published, TS07)*. No phone measurement of building or querying such a table was found.
10. Tamil: nothing found that measures mined alternates by themselves for searching Tamil text in Tamil. Two works come near: a search of 1,330 couplets widened by concepts (EGPK11: 0.83 against 0.52 for keywords, *the widening not measured apart*) *(published, verifier)*, and cross-language work (Tamil→English, 10 questions, BM25) *(published, PS16)*. FIRE Tamil runs with blind feedback probably exist but could not be reached, so treat this as unproven.

## Sources

| id | Work | Read |
|---|---|---|
| SL16 | Sahlgren & Lenci 2016, "The effects of data size and frequency range on distributional semantic models", EMNLP, aclanthology D16-1099 | whole; Table 1 also checked from a rendered image of the page |
| LGD15 | Levy, Goldberg & Dagan 2015, "Improving distributional similarity with lessons learned from word embeddings", TACL 3, aclanthology Q15-1016 | in part (abstract, Tables 2–4 and 6, sections 5.4, 6.1, 7–8) |
| CM02s | Curran & Moens 2002, "Scaling context space", ACL, aclanthology P02-1030 | in part (Tables 4–7 and the text around them) |
| CM02i | Curran & Moens 2002, "Improvements in automatic thesaurus extraction", SIGLEX workshop, aclanthology W02-0908 | in part (sections 1–4) |
| C02e | Curran 2002, "Ensemble methods for automatic thesaurus extraction", EMNLP, aclanthology W02-1029 | in part (results) |
| L98 | Lin 1998, "Automatic retrieval and clustering of similar words", COLING-ACL, aclanthology P98-2127 | in part (corpus, evaluation, Tables 1–2) |
| L03 | Lin, Zhao, Qin & Zhou 2003, "Identifying synonyms among distributionally similar words", IJCAI (2-page poster) | whole; table checked from a rendered image of the page |
| HRK15 | Hill, Reichart & Korhonen 2015, "SimLex-999", Computational Linguistics 41(4), aclanthology J15-4004 | in part |
| MDH08 | Mohammad, Dorr & Hirst 2008, "Computing word-pair antonymy", EMNLP, aclanthology D08-1103 | in part (abstract, introduction, section 6) |
| AWJ16 **[check]** | Asr, Willits & Jones 2016, "Comparing predictive and co-occurrence based models of lexical semantics trained on child-directed speech", CogSci | in part (results are graphs) |
| A17 | Altszyler, Sigman, Ribeiro & Fernández Slezak 2016/17, "Comparative study of LSA vs Word2vec embeddings in small corpora", arXiv 1610.01520v2 | in part |
| HPGS08 | Heylen, Peirsman, Geeraerts & Speelman 2008, "Modelling word similarity: an evaluation of automatic synonymy extraction algorithms", LREC | in part |
| BDL92 | Brown, Della Pietra, deSouza, Lai & Mercer 1992, "Class-based n-gram models of natural language", Computational Linguistics 18(4) | in part (section 3, cost) |
| KKH00 | Kanerva, Kristoferson & Holst 2000, "Random indexing of text samples for latent semantic analysis", CogSci (1-page poster) | whole, but digits lost in text extraction; no figures taken |
| S05 | Sahlgren 2005, "An introduction to random indexing", TKE workshop (archived copy) | whole |
| JC94 | Jing & Croft 1994, "An association thesaurus for information retrieval" (PhraseFinder), RIAO | in part (method); digits lost. *Verifier:* results tables read from rendered pages; figures now in §4 |
| QF93 | Qiu & Frei 1993, "Concept based query expansion", SIGIR | **not opened** (publisher blocks automated clients); abstract and citations only **[check]** |
| SP97 | Schütze & Pedersen 1997, "A cooccurrence-based thesaurus and two applications to information retrieval", IP&M 33(3) | abstract only **[check]** |
| XC96 | Xu & Croft 1996, "Query expansion using local and global document analysis", SIGIR | whole. *Verifier:* not opened; its main figures agree with [sources 7](sources-7-a-small-layer-of-meaning.md), read there separately |
| XC00 | Xu & Croft 2000, "Improving the effectiveness of information retrieval with local context analysis", ACM TOIS 18(1) | abstract only **[check]** |
| GW97 | Gauch & Wang 1997, "A corpus analysis approach for automatic query expansion", CIKM (submitted version) | whole |
| MTT99 | Mandala, Tokunaga & Tanaka 1999, "Complementing WordNet with Roget's and corpus-based thesauri for information retrieval", EACL, aclanthology E99-1013 | whole |
| CR12 | Carpineto & Romano 2012, "A survey of automatic query expansion in information retrieval", ACM Computing Surveys 44(1) | in part |
| V93 | Voorhees, "On expanding query vectors with lexically related words", TREC-2 proceedings | in part (results, discussion) |
| V94 | Voorhees 1994, "Query expansion using lexical-semantic relations", SIGIR | abstract only **[check]** |
| PW91 | Peat & Willett 1991, "The limitations of term co-occurrence data for query expansion in document retrieval systems", JASIS 42(5) | abstract only **[check]** |
| DMC16 | Diaz, Mitra & Craswell 2016, "Query expansion with locally-trained word embeddings", ACL, arXiv 1605.07891 | whole |
| RPMG16 | Roy, Paul, Mitra & Garain 2016, "Using word embeddings for automatic query expansion", Neu-IR, arXiv 1606.07608 | whole |
| VL09 | Van Durme & Lall 2009, "Streaming pointwise mutual information", NIPS 22 | in part |
| KK17 | Kaji & Kobayashi 2017, "Incremental skip-gram model with negative sampling", EMNLP, aclanthology D17-1037 | in part |
| MDVL17 | May, Duh, Van Durme & Lall 2017, "Streaming word embeddings with the space-saving algorithm", arXiv 1704.07463 | in part |
| B06 | Brand 2006, "Fast low-rank modifications of the thin singular value decomposition", Linear Algebra Appl. 415(1) | in part (abstract, complexity) |
| JGB16 | Joulin et al. 2016, "FastText.zip: compressing text classification models", arXiv 1612.03651 | in part (sections 1–3) |
| PB22 | Pansare et al. 2022, "Learning compressed embeddings for on-device inference" (MEmCom), arXiv 2203.10135 | in part |
| PS16 | Prasath & Sarkar 2016, "Cross-language information retrieval with incorrect query translations", Polibits 54 | in part (tables partly garbled in extraction) |
| KEA10 | Kumaran et al., "Improving cross-language IR by transliteration mining and generation", FIRE 2010 post-proceedings | in part |
| KKG20 | Kunchukuttan et al. 2020, "AI4Bharat-IndicNLP corpus: monolingual corpora and word embeddings for Indic languages", arXiv 2005.00085 | in part (Tables 1–2) |
| KR21 | Krishnan & Ragavan 2021, "Morphology-aware meta-embeddings for Tamil", NAACL-SRW | in part |
| JP20 | Joshi & Pareek 2020, manual-thesaurus expansion for Gujarati retrieval, arXiv 2001.08085 | abstract only **[check]** |
| G94 | Grefenstette 1994, *Explorations in Automatic Thesaurus Discovery*, Kluwer (book PDF on a university page) | in part (ch. 4 evaluation) |
| TS07 | Tougas & Spiteri 2007, "Updating the partial singular value decomposition in latent semantic indexing", Computational Statistics & Data Analysis 52(1), 174–183 (author's preprint read) | in part |
| SJ08 | Sellberg & Jönsson 2008, "Using random indexing to improve singular value decomposition for latent semantic analysis", LREC | whole |
| M14 | Moen, Marsi, Ginter et al. 2014, "Care episode retrieval" (clinical notes) | in part |
| AM16 | ALMasri et al. 2016, "A comparison of deep learning based query expansion with pseudo-relevance feedback and mutual information", ECIR | in part; its table was garbled in text extraction. *Verifier:* whole, table read from the rendered page; figures now in §4 |
| T19 | Tissier et al. 2019, binarised word vectors for small devices, AAAI, arXiv 1803.09065 | in part |
| ZK15 | Zuccon, Koopman, Bruza & Azzopardi 2015, "Integrating and evaluating neural word embeddings in information retrieval", ADCS (authors' copy) | *verifier:* in part (method, Tables 2–4, results) |
| CK16 | Claveau & Kijak 2016, "Direct vs. indirect evaluation of distributional thesauri", COLING, aclanthology C16-1173 | *verifier:* in part (sections 2–6; Table 4 from the rendered page) |
| TSH15 | Tanguy, Sajous & Hathout 2015, "Évaluation sur mesure de modèles distributionnels sur un corpus spécialisé", TAL 56(2), 103–127 | *verifier:* in part (corpus, judging) |
| EGPK11 | Elanchezhiyan, Geetha, Parthasarathi & Karky 2011, "Kuralagam: concept relation based search engine for Thirukkural", Tamil Internet Conference | *verifier:* whole (5 pages; its chart not read) |

## 1. Methods that need only the texts

| Method | What it needs | Build cost seen | Storage seen | What comes out |
|---|---|---|---|---|
| Co-occurrence / PMI association table (QF93, JC94, SP97, GW97, MTT99) | word counts in a window, paragraph or document; JC94 also needs part-of-speech tags and phrase rules | GW97 built from a 50 MB sample: window 7, 200 context words, 4,000 targets *(published)* | GW97's working table ≈ 4.8M cells ≈ 19 MB at 4 bytes a cell *(arithmetic)* | a ranked list of associated words with weights |
| Dependency-based distributional thesaurus (L98, CM02i/s) | a parser or chunker plus a weight and a measure (best in CM02i: t-test with Jaccard) | MINIPAR on 150M words: 4,438.9 min; window method on the same: 7.2 min *(published, CM02s)*. All-pairs comparison is O(n²m) *(published, CM02i)* | 150M words: 262 Mb (window) to 399 Mb (parser); 9.4M words: 32 Mb; 2.3M: 10 Mb *(published, CM02s)* | top-k similar words per word; L98 kept 200 per entry *(published)* |
| Random indexing (KKH00, S05) | a sparse random "index vector" for each context word; vectors are summed online | no factorisation; per token, about window × non-zeros additions *(reasoning)* | words × d, with d "on the order of thousands" *(published, S05)*; SL16 used d = 2,000 | dense vectors; neighbours by cosine |
| LSA / truncated SVD (A17, SL16) | a word × document or word × word PPMI matrix, then SVD | not timed in what was read | words × 200 (TSVD) or × 2,800 (ISVD, top 200 dropped) in SL16 *(published)* | dense vectors |
| Brown clusters (BDL92) | bigram counts only | order V³ with careful bookkeeping (V⁵ naive) *(published)* | one class per word plus a merge tree | a hard partition, not a graded neighbour list *(reasoning)* |
| Small trained vectors (skip-gram, CBOW) | training passes over the text | — | by far the cheapest in disk and memory, per LGD15 *(published, paraphrased)* | dense vectors |

- **Count against trained (LGD15, 1.5B tokens of Wikipedia).** Once hyperparameters are carried across, there is "no global advantage to any single approach over the others" *(published)*. Window 2, WordSim similarity: SVD .793, skip-gram .793, PPMI .755, GloVe .725 *(published; the verifier read the rows on the rendered page)*.
- **LGD15 tuning rules** *(published)*: smooth the context distribution (exponent 0.75) for PPMI, SVD and skip-gram alike. Do not weight SVD by its eigenvalues: the average was .612 at eig 0 against .551 at eig 1.
- **Local context analysis (XC96)** is not a stored thesaurus. It mines noun groups from the top passages of a first search for each question *(published)*; see §4.

## 2. How small can the corpus be?

**SL16, ukWaC (lemmatised) cut to 1M, 10M, 100M and 1B words, window ±2** *(published, Table 1, read off the rendered page)*. TOEFL and ESL are accuracy % (chance 25 %); SL (SimLex), MEN and RW (rare words) are Spearman × 100.

| Model | 1M TOEFL | 1M ESL | 10M TOEFL | 10M ESL | 10M SL | 10M MEN | 100M TOEFL | 1B TOEFL |
|---|---|---|---|---|---|---|---|---|
| raw counts (CO) | 17.50 | 20.00 | 40.00 | 22.00 | 4.77 | 15.20 | 45.00 | 55.00 |
| PPMI | 26.25 | 18.00 | 52.50 | 38.00 | 26.44 | 39.83 | 66.25 | 71.25 |
| TSVD | 27.50 | 20.00 | 38.75 | 30.00 | 19.27 | 34.33 | 46.25 | 56.25 |
| ISVD | 22.50 | 14.00 | 45.00 | 44.00 | 30.19 | 44.21 | 66.25 | 71.25 |
| random indexing | 20.00 | 16.00 | 47.50 | 24.00 | 20.44 | 34.56 | 55.00 | 61.25 |
| skip-gram | 15.00 | 8.00 | 43.75 | 42.00 | 28.30 | 26.59 | 65.00 | 76.25 |
| CBOW | 15.00 | 10.00 | 40.00 | 30.00 | 22.22 | 28.33 | 61.25 | 75.00 |

- Mean of the five scores at 10M: ISVD 34.66, PPMI 32.15, skip-gram 28.60, RI 25.96, TSVD 25.58, CBOW 24.72, CO 16.58. At 1M: ISVD 15.18, TSVD 14.50, PPMI 14.29, RI 12.30, skip-gram 8.09 *(arithmetic)*.
- At 1M words, only PPMI and TSVD beat the 25 % TOEFL baseline, and no model beats it on ESL *(published)*. The authors' verdict: "none of the standard DSMs work well in situations with small data" *(published)*.
- Neural models gain most with size: at 1B words skip-gram is best on TOEFL (76.25) *(published)*.
- **CM02s: a thesaurus extracted with SEXTANT, corpus halved from 150M to 2.3M words** *(published, Table 6)*. P(n) is the share of the top n neighbours found in a union of three thesauri (Macquarie, Roget, Moby).

| Corpus | Space | P(1) | P(5) | P(10) |
|---|---|---|---|---|
| 150M | 274 Mb | 64.5 % | 47.0 % | 39.0 % |
| 37.5M | 98 Mb | 54.0 % | 41.0 % | 34.5 % |
| 9.4M | 32 Mb | 40.0 % | 32.5 % | 27.5 % |
| 2.3M | 10 Mb | 27.5 % | 25.0 % | 19.5 % |

  - All measures show the same log-linear dependence on corpus size *(published)*. P(1) drops 4 to 7 points per halving *(arithmetic)*.
- **Under 1M words, G94** *(published)* **[check: a book; the verifier opened no lawful copy]**: Grefenstette's SEXTANT ran on three corpora, including HARVARD (3.9 MB) and SPORTS (6 MB). Those are roughly 0.6–1M words at about 6 bytes a word *(arithmetic on an assumed word length)*.
  - For the first 100 frequent words, the nearest neighbour shared a Roget or Macquarie heading for 47 (HARVARD), 54 (SPORTS) and 37 (MERGERS), against 6 of 100 for random pairs *(published)*.
  - A shared heading means "related", not strictly "synonym" *(reasoning)*.
  - This is a usable signal well below the 1M words where SL16's synonym tests fail. The two measures differ: SL16 picks one synonym from four choices, while G94 counts a shared heading *(reasoning)*.
- **Other studies.**
  - AWJ16 (child-directed speech, 8.3M tokens): a count model with PCA beat the best skip-gram on a same-category task *(published; the PCA score is shown only in a graph)*.
  - A17 (TASA 5M words; a ukWaC sample of 57M): LSA is better on small corpora, skip-gram on large ones *(published)*. The crossover, read off a graph, is at roughly 10⁶–10⁷ words *(reasoning)*.
  - C02e: ensembles of extractors help more on smaller corpora *(published; per-size values only in figures)*.
- **Inference, not a finding: how this maps to a phone library** *(reasoning, on an assumed ~100 words a passage)*: a few thousand passages is well under 1M words, where nothing in SL16 is usable. About 10⁵ passages is about 10M words, where the best methods are well above chance but far below large-corpus quality.
- **2M words, judged by people (TSH15, French papers on language processing)** *(published, verifier)*: the three nearest neighbours of 30 words from each of 2,592 settings made 6,091 pairs. At least one of four experts called 1,328 of them close in meaning in that field, which is 22 %; all four agreed on 21 % of those, about 5 % of the whole *(arithmetic)*. "Close" here includes opposites (*complex*, *simple*).

## 3. What kind of pairs come out

- **Related, mostly not alike.**
  - HPGS08 (Dutch, 300M words, the 10,000 most frequent nouns): the dependency model's nearest neighbour is tightly related for 50 % of targets and a true synonym for 14 %. A bag-of-words window gives 40 % and 13 %, a second-order model 16 % and 3 % *(published)*.
  - The synonym share rises from 13 % in the lowest frequency band to 19 % in the fourth, and drops a little in the highest *(published; the handed-in page had 19 % in the highest)*. Shares are of the pairs found in the Dutch EuroWordNet, 7,479 of the 10,000.
- **Antonyms and same-kind words.**
  - L03 (Lin's method on 3 GB of news): the top-20 neighbours of *lawyer* include *prosecutor, doctor, judge, banker*; those of *adversary* include *ally*; those of *orange* are fruits and colours *(published)*.
  - Their conclusion: distributionally similar words "include many antonyms and other semantically incompatible words" *(published)*.
  - Their two filters recover synonyms well, but both need outside resources (web hit counts; seven bilingual dictionaries), not the texts alone *(reasoning)*:

    | Filter | Precision | Recall |
    |---|---|---|
    | "from X to Y" / "either X or Y" pattern counts | 86.4 % | 95.0 % |
    | bilingual dictionaries | 93.9 % | 39.2 % |

    *(published; read off the rendered page)*
  - MDH08: antonym pairs had an average distributional closeness of 0.30, against 0.23 for control pairs *(published)*.
  - L98: the adjective *brief* has *lengthy, short, long* among its top 10 *(published)*.
- **Similarity is the hard test.**
  - On SimLex-999, which scores likeness and not association, models range from ρ 0.098 to 0.414, against human agreement of 0.67 *(published, HRK15)*.
  - Every method in LGD15 scores about .39–.44 on SimLex, against .73–.79 on WordSim similarity *(published, Table 4; the handed-in page had .69)*.
- **Under 1M words:** a shared thesaurus heading for 37–54 of the first 100 neighbours, against 6 for random pairs *(published, G94 **[check]**; see §2)*. No measured share of strict synonyms under 10M words was found; TSH15 (§2) judges closeness, opposites included.
- **Precision against a thesaurus is generous.** Curran's P(1) counts a hit if the word appears anywhere in a thesaurus entry, and Moby is broad. So "64.5 % at 150M words" does not mean 64.5 % synonyms *(reasoning)*.

## 4. Does a mined thesaurus help search?

**Global, mined once from the whole collection** (the case closest to "no model at question time"):
- **GW97, Cystic Fibrosis collection (1,239 MEDLINE abstracts, 4.9 MB). Retriever: SMART vector space, lnc documents / modified ltc queries.**
  - 11-point average precision rose by +6.7 % to +28.5% depending on the relevance level, +21.6 % on average *(published)*.
  - The thresholds were set anew for this collection (0.7 and 0.5, against 0.46 and 0.24 on news), and no held-out questions are named *(verifier)*.
  - On WSJ news, a held-out TREC5 check gave 0.1231 → 0.1325 (+7.6 %) *(published)*.
  - Weighting: each alternate gets its similarity as its weight, and each question word's group is renormalised to sum to 1.0. Without the renormalisation, the gains fell to between −3.0 % and +1.7 % *(published)*.
  - The authors' view: the approach "is likely to be of most benefit to corpora within specialized sub-domains" *(published)*.
- **MTT99, TREC-7 (528,155 documents, 50 topics): co-occurrence thesaurus alone, MAP. Retriever: SMART 11.0 vector space, Lnc.ltc.**
  - Titles 0.1175 → 0.1457 (+24.0 %); descriptions +18.5 %; full topics 0.1976 → 0.2191 (+10.8 %) *(published)*.
  - Each alternate's weight is its similarity to the *whole* question, between 0 and 1 *(published)*.
  - WordNet alone gave only +8.6 % / +5.7 % / +1.7 % *(published)*.
  - Combining all four thesauri gave +37.8 % to +96.9 %: one paper, one collection *(published)*.
  - A known blind spot: pairs that never share a document (*colour*/*color*) are missed *(published, their example)*.
- **PhraseFinder (JC94; retriever: INQUERY inference network)** *(published; read by the verifier from rendered pages, the handed-in page had no figure from it)*:
  - Small collection (NPL, physics abstracts): single words −0.2 % to +4.2 %, noun phrases +2.6 % to +9.7 %, and only with alternates weighed down (0.1 to 0.5).
  - Large news (TIPSTER), long questions: +2.3 % to +9.9 %. Short questions (description only, 50): 17.9 → 23.7, +32.7 %. Here added phrases kept the question's own weight.
  - A thesaurus built from a sample did as well as one built from the whole: +6.6 % against +6.1 %.
  - Their words: "It seems that the larger the collection, the better the association thesaurus performs", and why small collections need lower weights "is still a puzzle".
  - As reported in XC96: +7.8 % on TREC3, +3.4 % on TREC4, and it "hurts the high-precision end" *(published in XC96)*.
- **CK16, a thesaurus from 380M words of news, searched over 170,000 Wall Street Journal texts, 50 short questions (Indri)** *(published, verifier)*: the ten nearest neighbours of each noun, counted as the noun itself, gave +13.8 % MAP. The authors add that only certain questions carry the gain. Against a dictionary the same lists look poor: under 14 % of the first ten neighbours are listed.
- **QF93:** "18–30 % on smaller corpora" is known only as GW97 cites it; the collections are not named there **[check]**.
- **RPMG16, word vectors trained on the searched collection itself**, title questions, MAP. Retriever: Lucene language model with Jelinek-Mercer smoothing *(published)*:

  | Set | Plain LM | Best expansion with vectors | RM3 feedback |
  |---|---|---|---|
  | TREC6 | .2303 | .2406 | .2634 |
  | TREC8 | .2373 | .2567 | .2701 |
  | Robust | .2651 | .2956 | .3304 |
  | WT10G | .1454 | .1724 | .1915 |

  - The authors report that RM3 "is significantly superior for all the query sets" *(published)*.

- **Count against vectors, for search, on the same texts** *(the handed-in page had near misses only; the first two are the verifier's)*.
  - ZK15 (translation language model, Terrier; ties by mutual information or by skip-gram, both from the searched collection; settings tuned on the same questions) *(published)*:

    | Collection | Documents | Plain | Best count table | Skip-gram |
    |---|---|---|---|---|
    | AP88-89, MAP | 164,597 | 22.69 | 23.83 | 24.27 |
    | WSJ87-92, MAP | 173,252 | 21.71 | 22.08 | 22.66 |
    | .GOV, MAP | 1,247,442 | 18.73 | 18.76 | 19.32 |
    | Medical records, bpref | 100,866 | 37.69 | 38.93 | 38.83 |

    Only on WSJ is skip-gram surely better than the best count table *(published)*. The gains over plain are under 1.6 points everywhere *(arithmetic)*.
  - CK16 points the other way: with both made from the same 380M words of other news, not from the searched texts, the count table gave +13.8 % MAP and word2vec +5.2 % *(published)*.
  - Nothing of the kind was found under about 100,000 documents.
  - M14 trained random indexing and word2vec on the same clinical corpus (64M words, 39M without stop words). The task was finding similar care episodes, not expansion; 20 questions. MAP: word2vec 0.1768; Lucene 0.1379; random indexing from the texts alone 0.0911 to 0.1187, *below plain Lucene*. The 0.3261 of the handed-in page belongs to a variant taught with the clinicians' diagnosis codes, from which the relevance was also judged *(published; verifier)*.
  - AM16 compared word2vec expansion with mutual-information expansion counted on the collection (Indri, Jelinek-Mercer; four CLEF medical collections). The vectors were trained on other and far more text, 400M words, so it is not like against like. MAP *(published; read by the verifier from the rendered page)*:

    | Collection (documents, questions) | Plain | Feedback | Counted on the collection | Vectors |
    |---|---|---|---|---|
    | Image2010 (77,495 short, 16) | 0.3016 | 0.3090 | 0.3239 | 0.3402 |
    | Image2011 (230,088 short, 30) | 0.2113 | 0.2136 | 0.2116 | 0.2340 |
    | Image2012 (306,530 short, 22) | 0.1862 | 0.1920 | 0.1974 | 0.2036 |
    | Case2011 (55,634 long, 10) | 0.1128 | 0.1256 | 0.1360 | 0.1634 |

    Image2010 is about 4.8M words *(arithmetic, 77,495 × 62)*; the counted table gained 7 % there *(arithmetic)*, not marked as sure.

**Global against local** (local = mined from the first results at question time). *XC96's figures below are* **[check]**: *the verifier opened no lawful copy; baseline gains and counts of harm agree with [sources 7](sources-7-a-small-layer-of-meaning.md).*
- **XC96, TREC4, 11-point average precision, retriever INQUERY** *(published)*: baseline 25.2; PhraseFinder 26.0; local feedback (top 10 documents) 27.9; local context analysis (top 100 passages) 31.1, which is +23.5 %.
- **XC96, LCA settings** *(published)*: 70 alternates; the i-th weighted 1.0 − 0.9·i/70; the block of alternates weighted 2.0 against the original question at 1.0.
- **XC96, LCA cost:** several seconds of CPU time per question on 1996 hardware *(published, paraphrased)*.
- **XC96, WEST (legal texts, high baseline):** LCA gave +0.8 % to +3.0 %, and turned negative with too many passages; halving the alternates' weight gave up to +5.0 % *(published)*.
- **DMC16, NDCG@10, retriever: query-likelihood language model (KL divergence) in Indri** *(published)*:

  | Collection | Plain | Best global vectors | Best local vectors |
  |---|---|---|---|
  | TREC 1–2 | 0.514 | 0.545 | 0.563 |
  | Robust | 0.467 | 0.472 | 0.517 |
  | ClueWeb09B | 0.216 | 0.232 | 0.258 |

  - For TREC 1–2 the "best global" vectors were themselves trained on the target texts; the method orders the first 1,000 results again *(published, verifier)*.

  - The local vectors are *trained per question*, which breaks the no-model condition *(reasoning)*.

**Harm by question:**
- **XC96, TREC4, 49 questions (INQUERY):** local feedback hurt 21, LCA hurt 11 *(published)*. That is 43 % against 22 % hurt, and a robustness index of 0.14 against 0.55 *(arithmetic)*. Both are local methods; no such count for a global table was found *(verifier)*.
- **XC96:** local feedback hurt 8 of the 9 questions whose baseline was below 5 % *(published)*.
- **CR12 (survey; various retrievers) [check]:** on TREC data, "the fraction of negatively affected queries is of the order of 25%" *(published, citing earlier studies)*.

**The contrasts:**
- **V93 (TREC-2, WordNet synsets; vector-space query vectors) [check: the host refused the verifier]:** MAP .3408 unexpanded against .3397 expanded *(published)*. The lesson drawn there: "an added word should be weighted less than the original word" *(published)*.
- **V94 and PW91 (abstracts only):** little or no gain for full questions; co-occurrence picks frequent, poorly discriminating words **[check]**. CK16 says its own WordNet run (+12.4 % MAP) contradicts V94 *(published, verifier)*.

## 5. Keeping it fresh as the texts change

- **Random indexing.** It is "inherently incremental, and does not require a separate dimension reduction phase". The vector size never grows *(published, S05)*.
  - S05 reports, citing Karlgren & Sahlgren 2001: TOEFL 64.5–67 % against LSA's 64.4 %, and 72 % with lemmatised text *(published in S05; the original study was not read)*.
  - No update-cost figure was seen.
- **Counts and PMI.**
  - Co-occurrence counts are additive. A new passage adds its pairs and a deleted one subtracts them; similarity then needs recomputing only for the words touched *(reasoning)*.
  - VL09 proves that keeping exact top-k PMI lists online is impractical. Their approximate method recovered top-5 lists with 97.31 % accuracy on 100,000 news articles *(published)*.
- **Incremental skip-gram (KK17).** Quality matches batch training *(published; shown in a figure)*. Adding 10⁶ sentences to 10⁷ was 10 times faster than batch retraining and 7.3 times faster than word2vec *(published)*.
- **Space-saving word2vec (MDVL17).** One pass with a bounded vocabulary; count error was small at 7,000 words for frequent words, and grows for rarer ones *(published, figure text)*.
- **Incremental SVD (B06).** One pass in O(pqr) time and O((p+q)r) memory; a rank-1 update costs O(pr + r³) *(published)*.
- **Local methods (LCA, RM3)** are fresh by construction, because they read the current index *(reasoning)*.
- **Updated against rebuilt, for search (TS07, retriever: LSI cosine)** *(published)*:
  - Collections: Medline (1,033 documents), Cranfield (1,400) and a 30,000-document TREC HARD subset.
  - Updating the partial SVD at each increment gave final average precision not significantly different from recomputing it: Medline p = 0.89; Cranfield p = 0.94 and 0.88.
  - Folding new documents in without updating was significantly worse on two sets (Medline p = 0.02; Cranfield p = 0.03), and not different on the largest, HARD (p = 0.97; updating there 0.96 and 0.99) *(HARD: verifier)*.
  - Recomputing at every step cost 5,001.60 CPU seconds in total on Medline and 51,548.30 on Cranfield; updating cost 43.07 on Medline *(the last: verifier)*. Very many tiny updates wear the precision down a little.
  - This is a latent space, not an explicit alternate-term table. No such test was found for an explicit table *(reasoning)*.

## 6. What fits a phone

- **No measurement found** of building or querying a co-occurrence or distributional thesaurus on a phone or other small device.
- **Nearest device figures (PB22), whole text-classification models, not look-ups.**
  - iPhone 12 Pro, CoreML: 0.21 ms and 3.23 MB per inference *(published)*.
  - Pixel 2, TF-Lite: 0.18 ms and 1.55 MB *(published)*.
- **Compressed tables (JGB16):** quantisation gives about 10× compression "without any noticeable loss", and pruned models are often under 100 kB *(published)*.
- **Inference, not a finding: size estimates for about 10⁵ passages** *(arithmetic on assumed sizes; nothing measured)*:
  - Top-20 alternates for 50,000 words, at 6 bytes an entry: about 6 MB.
  - A random-indexing store of 50,000 words × 1,000 dimensions × 4 bytes: 200 MB. With 500 dimensions and 2-byte counts: 50 MB.
  - CM02s's measured 10–32 Mb for 2.3–9.4M words is the closest published anchor *(published)*.
- **Look-up:** a stored top-k list costs one table read per question word *(reasoning)*.
- **T19** binarises word vectors so they suit small devices, and times top-10 look-ups. The hardware is not stated, it is not a phone, and it does no expansion *(published, in part)*.
- **SVD build-time anchor (SJ08, 1,003 Medline documents):** SVD after a random-indexing reduction ran "about twice as fast" *(published)*. The absolute times are only in a figure.
- **Build-time anchors** *(published)*: 7.2 min for a window extraction of 150M words, on 2002 hardware (CM02s); about 3 hours for collection statistics on 2 GB in 1996 (XC96 **[check]**); but two weeks for a phrase thesaurus over all of TIPSTER, a week for a sample, in 1994 (JC94, *verifier*). Scaled to a phone's 10M words, that suggests minutes, not hours, for a window method *(reasoning; not measured)*. JC94's two weeks are for noun phrases, at a far greater size.

## 7. Other languages, Tamil above all

- **Nearest in Tamil itself (EGPK11)** *(published, verifier)*: 1,330 Thirukkural couplets with four explanations each, turned by rules into graphs of concepts. A question is widened by related concepts, and by a list of similar and co-occurring ones kept from those graphs. Mean average precision 0.83 against 0.52 for keyword search. The number of questions, the judges and the share owed to the widening are not given, and the graphs rest on hand-made rules, so it does not measure alternates mined from the texts alone.
- **Nothing found** that measures a corpus-mined thesaurus, distributional alternates, or expansion with mined terms, by themselves, for searching Tamil text in Tamil. FIRE ad hoc Tamil runs with blind feedback probably exist but could not be reached, so this is unproven rather than absent (see Not found).
- **Closest (PS16):** corpus-driven choice of terms for Tamil→English search, FIRE 2012, with 568,335 Tamil documents; retriever BM25 in Lucene, default parameters. Mean P@5 was 0.24 against 0.11 for a dictionary and 0.295 for a manual translation, over only 10 questions *(published; the verifier read the table cleanly)*. It also prints Tamil-to-Tamil precision for 5 questions, with no plain run beside it, so nothing can be read from it on expansion *(verifier)*.
- **KEA10 (FIRE 2010, transliteration mining, not expansion; retriever: language model, KL divergence):** Tamil→English MAP 0.4145 against 0.5133 for English monolingual *(published)*.
- **KKG20 (Tamil word similarity, Pearson):** fastText-Wiki 0.439, IndicNLP 0.392 *(published)*. These vectors were trained on 362,880,008 Tamil tokens, far more than a phone library *(published)*.
- **KR21:** the first Tamil analogy set; morphology-aware vectors beat baselines by 16 % on it *(published)*.
- **Reasoning, untested:** Tamil's many surface forms per word split each word's counts. Mining would likely need stemming or segmentation first, as lemmatisation lifted random indexing from 64.5–67 % to 72 % on English TOEFL (S05).

## Ours: what this track has measured on alternates from texts alone

*(Added by the verifier; figures as [HYP-8](hyp-8-a-small-layer-of-meaning.md) and [S8-T36](../../tasks/S8-T36.md) print them; nothing new was run and nothing is proposed.)* Three judged sets, judging halves, 297 questions with an answer; gain in nDCG@10 over today's ranking by words; 98.75 % interval in brackets.

| Ours | What it is | Gain | Nearest on this page |
|---|---|---|---|
| **A** | words that stand beside the question's word, counted from the index when asked | **+0.0010** (−0.0088 to +0.0109); text −0.0034, commerce +0.0015, Tamil +0.0047 | co-occurrence tables (GW97, JC94, MTT99) |
| **B** | words that stand in the same places, in a stored table | +0.0002 (0.0000 to +0.0007) | distributional thesauri (CM02s, SL16) |
| **C** | spelling and company together | −0.0007 (−0.0075 to +0.0051) | none |
| **D** | a file lends its words to its passages (text set only) | +0.0023 (−0.0120 to +0.0166) | none |
| rival **RM3** | words of the first results, settings chosen | +0.0053 (−0.0055 to +0.0165) | RM3 in RPMG16 |
| rival **C0** | a shared beginning, taught by nothing | +0.0132 (+0.0008 to +0.0283); Tamil +0.0411, commerce −0.0033; misses that page's mark of harm | none |

- **Sizes beside the page's:** the text set is 270 files, the Tamil set 253 texts, the commerce half 42,994 products. HYP-8 puts 1,700 files at about 0.6 million words *(its arithmetic)*, below SL16's smallest corpus. That A and B gained nothing sure there is what SL16's 1M column would lead one to expect *(reasoning)*; it does not test GW97's +21.6 % on 1,239 abstracts, which had long abstracts of one field and another ranking.
- **Exact matches:** ours kept every right passage with the question's own words in its place, on all 646 questions, by a fence and not by a weight. No work on this page reports such a count.
- **What HYP-8 answers:** not worth building as registered; leave ranking by words as it is. That is said of these three sets only.
- **Where this page and [sources 7](sources-7-a-small-layer-of-meaning.md) read the same work** (SL16, GW97, XC96, PW91, DMC16, RPMG16; QF93 only second hand by both), the figures agree. One reading did not: the handed-in line 8 gave plain feedback's 21 of 49 as a global table's harm; sources 7 has it right. Sources 7 also holds what this page lacks: Lesk's collections of 82, 200 and about 780 texts (1967), of which one gained clearly, and where 16 % of the word pairs looked at were related in general language.

## Not found / not opened

- Not opened beyond an abstract or a citation: Qiu & Frei 1993 (the publisher blocks automated clients), Xu & Croft 2000, Voorhees 1994, Peat & Willett 1991. Jing & Croft 1994 and Kanerva et al. 2000 were opened, but their digits were lost in text extraction (the verifier has since read Jing & Croft's tables).
- Sahlgren's 2006 thesis. Weeds' synonym shares.
- *The verifier searched again, for general terms only; what was searched is in the [Test](../../tasks/S8-T81.md#test-verifier-31-dec-2026). Of the first five lines below, one broke, two were narrowed, two stand.*
- Each line below survived a separate search made to disprove it, about 3–4 minutes a claim. Two other "not found" lines in the first draft did not survive and are now in the text (G94 in §2–3, TS07 and SJ08 in §5–6).
  - **A measured share of *strict* synonyms under 10M words.** G94 gives shared-heading rates under 1M words, which measure relatedness; TSH15 judged closeness at 2M words. *Stands.*
  - **An explicit alternate-term table updated against rebuilt, for search.** Only the LSI case exists (TS07). *Stands: patents that speak of updating such a table give no figure.*
  - **A phone measurement of building or querying a mined thesaurus, or of expansion with one.** Nothing found; T19 is not on a phone. *Stands, narrowed: a patent (US 10,678,832) prints 0.002 to 0.036 ms a look-up in a file of phrases grouped by meaning, but at 23 GB, a server's size, and not mined by counting.*
  - **Monolingual Tamil retrieval with mined or feedback expansion, measured by itself.** *Narrowed by EGPK11 (§7).* Nothing else found, but coverage was weak. The FIRE 2011 overview lists Tamil as an ad hoc document language **[check]**, so Tamil runs with blind feedback probably exist in FIRE working notes. The FIRE and dblp pages refused automated access. **Treat this line as unproven, not as absence.**
  - ~~A count-based mined thesaurus against small vectors, for search, on the same small collection.~~ **Broken by the verifier:** ZK15 and CK16 (§4), at 100,000 documents and more. What is still not found is the same below that size.
  - **Build times for random indexing at small sizes.** Nothing found.

## Least certain

1. The verifier could not open XC96, G94, V93, AWJ16, S05, KKH00 or CR12. The figures under 1M words (G94) and the comparison of local with global (XC96) lean on them.
2. The A17 crossover (10⁶–10⁷ words) was read off a graph.
3. MTT99's combined gains (+37.8 % to +96.9 %) come from one paper on one collection.
4. GW97 is the submitted version of the CIKM paper.
5. PS16 rests on 10 questions; EGPK11 does not say how many it asked.
6. In RPMG16, which parameter column is which was unclear; the MAP values themselves are clear.
7. Every phone size and time in §6 is arithmetic on assumptions.
8. The mapping from passages to words in §2 assumes about 100 words a passage.
9. Most results are on English news or web text with a narrow window. Their transfer to a private, mixed library is reasoning only.
10. The G94 corpus sizes in words are estimated from megabytes. MERGERS' size was not seen.
11. The Tamil negative (§7) is the weakest line on the page: see Not found.
12. Why small and large collections part ways in JC94 and GW97 is not explained by either *(verifier)*.

## How this was done

*By the second session, of its own work, as handed in; what the verifier did is in the [Test](../../tasks/S8-T81.md#test-verifier-31-dec-2026).*

- Two Opus 5.5 researcher agents worked in parallel, one on §1–3 and one on §4–7. They searched with general terms and the names of published works only, saved the PDFs they read, and extracted the text with a small extractor of their own.
- **Read whole:** SL16, L03, S05, XC96, GW97, MTT99, DMC16, RPMG16. **In part:** the rest, as the table says. **Second hand or abstract only:** QF93, SP97, XC00, V94, PW91, JP20, and the KKH00 TOEFL range (not used).
- The session read both sets of notes in full, then checked each source and figure in turn:
  - About 60 figures and every quote were matched by text search against the extracted papers. Among them: SL16, CM02s Table 6, HPGS08, LGD15, MDH08, HRK15, GW97, MTT99, XC96, CR12, DMC16, RPMG16, S05, VL09, KK17, PB22, JGB16, KKG20, PS16 and V93.
  - The SL16 Table 1 and L03 table were rendered as images and read by eye, because the extracted text had scrambled their rows.
  - All arithmetic was recomputed: the means, the percentage gains, the 43 %/22 % hurt shares, the P(1) drops and the 6 MB table.
  - One correction came from this: P(1) drops 4–7 points per halving, not 6–7.
- A third Opus 5.5 agent then spent a few minutes on each of the six "not found" lines, trying to disprove it. Two were broken (G94; TS07 for SVD build times) and two weakened (TS07 for updating; M14 and AM16). The session matched their figures against the downloaded texts: TS07's p-values and CPU totals, G94's 47/54/37 and 6, and its 3.9 MB and 6 MB, M14's MAPs, SJ08's quote. AM16's figures could not be matched, so none is used.
- Every retrieval figure names its retriever.
- Nothing was installed or downloaded beyond the pages read, and no fetched code was run.
