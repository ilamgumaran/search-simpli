# Alternate terms for a question, exact matches first: what is published

**Status: Proposed; research, nothing adopted.** Read on 31 December 2026 for [S8-T73](../../tasks/S8-T73.md) by Claude Opus 5.6. It builds on [sources 7](sources-7-a-small-layer-of-meaning.md) and [HYP-8](hyp-8-a-small-layer-of-meaning.md) and does not repeat their tables.

**The question.** When a question is asked, how can other words for the same thing be added, so that more of what is wanted is found, while passages with the question's own words keep their places? And does the longer list help a language model that reads it?

**How a figure is marked.** *published*: read by me on the source's own page or in its file. *arithmetic*: worked out here, with the inputs given. *reasoning*: argued here, not measured by anyone I found. *ours*: from HYP-8's page. **[check]**: seen only through a search tool that sums up, or second hand.

**Words.** *Alternate*: a word added to a question by us, not typed by the asker. *Own word*: a word the asker typed. *Widening*: adding alternates. *Feedback*: taking alternates from the first results of the question itself; *RM3* is its best-known form. *Recall@k*: the share of the right passages that stand in the first *k*. *nDCG@10* and *MRR@10*: how high the right ones stand in the first ten. *Average precision*: the same over the whole list. *Generator*: a language model that writes the alternates.

## In short

1. **No source we found measures the rule asked for:** today's list untouched, alternates only below it, and what that adds. The nearest are a 2003 run on gene names with hand-written tiers, and one product's documentation, which gives no figures.
2. **Only an order by kind proves it.** If every passage of the exact list stands before every added one, the exact order cannot change. A lower weight, a ceiling on a word's score, and a blend of two lists only tend to.
3. **Search libraries do not put exact matches first by default.** Lucene, Solr and Algolia count a listed alternate as the word itself. One product says it favours the exact word.
4. **What "exact" means decides everything.** If one shared word is enough, the exact list may be hundreds of passages long, and nobody sees what stands below it.
5. **Gain and harm lie close together.** In one study widening helped 5.3 % of questions and hurt 4.2 %. In another it helped 20.9 % and hurt 25.6 %.
6. **A list of true like words is the cheapest way and the safest,** but general dictionaries add little: 0 to 4 % from plain synonyms in six collections.
7. **A small generator is not worth it on a phone.** At half a billion parameters, 62.8 % of the tried pairs of method and collection did not beat plain word matching. Asking it for *words* was the weakest form of all.
8. **For a reader that is a language model, more is better only for a while.** In one study, going from 10 to 100 passages raised recall from 0.387 to 0.692 and lowered right answers from 38.7 to 32.8 %.
9. **So the added passages should be few, named as added, and apart.** They should not lengthen the list without limit. *(reasoning)*
10. **Nothing we found is measured on a private library of a phone's size, or for Tamil.**

## Where alternates come from

### A list of like words, by hand or mined

| Source | Read | What it says, on what | Cost when asked |
| --- | --- | --- | --- |
| Voorhees, [*On Expanding Query Vectors with Lexically Related Words*](https://trec.nist.gov/pubs/trec2/papers/txt/21.txt) (TREC-2, 1993) | Whole | Senses picked **by hand** from WordNet, weight 0.5, on TREC news. Average precision 0.3408 before, 0.3397 after; right texts in the first 100: 46.9 both times *published*. Added words at equal or greater weight were steadily worse. Names and technical terms are not in WordNet | A look-up, and more lists to read. No model |
| Fang, [*A Re-examination of Query Expansion Using Lexical Resources*](https://aclanthology.org/P08-1017.pdf) (ACL 2008) | Whole | WordNet again, with a better weight, six TREC collections. **Plain synonyms: 0 to +4.3 % average precision.** Words whose *definitions* overlap: +1.4 to +16 % *published*, with the best weight chosen on the same questions | A look-up in a table made beforehand; the author says so |
| Mandal, Khan and Kumar, [*Query Rewriting using Automatic Synonym Extraction for E-commerce Search*](https://sigir-ecom.github.io/ecom2019/ecom19Papers/paper20.pdf) (eBay, SIGIR eCom 2019) | Nearly whole | Pairs mined from what buyers type and click, **then filtered by a classifier taught on people's judgements:** 2 million candidates, 940,000 kept. Three times as many items or more come back for the questions touched. A three-week test on live traffic improved relevance; the size is not given *published* | A look-up. But the mining needs the logs of many users |

**For:** cheap, can be read and corrected by a person, and each result can say why it came. **Against:** someone must make the list. Of the pairs a classifier saw, "shoe, sandals" is related and wrong; "box, boxing" is the same stem and wrong.

### Words that stand together in the searched texts, and the first results

Sources 7 holds the main studies. New here:

| Source | Read | What it says, on what | Cost when asked |
| --- | --- | --- | --- |
| Fang and Zhai, [*Semantic Term Matching in Axiomatic Approaches to Information Retrieval*](https://timan.cs.illinois.edu/czhai/pub/sigir06-semantic.pdf) (SIGIR 2006) | Whole | Alternates by how much two words tell about each other, counted in the first 20 results and 580 others drawn by chance. News: 0.248 to 0.288 and 0.192 to 0.267; government documents +3 to +5 %, not significant *published*, best weight reported | A first search, 600 texts read, a second search. No model |
| Yang and Lin, [*Reproducing and Generalizing Semantic Term Matching in Axiomatic Information Retrieval*](https://cs.uwaterloo.ca/~jimmylin/publications/Yang_Lin_ECIR2019.pdf) (ECIR 2019) | Abstract | The same, done again on news, web and short messages: it works on several base models, but **how well varies by kind of text, and each needs its own settings** | The same |
| Cronen-Townsend, Zhou and Croft, [*A Language Modeling Framework for Selective Query Expansion*](https://maroo.cs.umass.edu/pub/web/getpdf.php?id=481) (technical report, 2004) | Part | Decide question by question whether to widen. With an automatic threshold: better than always widening in 4 of 7 collections (0.2013 to 0.2197 at best), slightly worse in 3 *published* | Both searches must be run before deciding |
| Liang, McDonald and Ounis, [*Explaining When PRF Fails*](https://arxiv.org/abs/2607.12098) (workshop paper, July 2026) | Most of its 3 pages | 108 people, 43 questions, feedback over a vector model. **20.9 % of questions gained, 25.6 % were made worse, 53.5 % neither.** Taking the harm away was worth nearly twice the gain (68.5 against 37.0 %) *published* | Not given |

*Ours:* words standing together (candidate A) brought 15 right passages into the first ten that today's first hundred did not hold, all in the commerce set. The ranking as a whole did not gain.

### A small model's word vectors

| Source | Read | What it says, on what | Cost when asked |
| --- | --- | --- | --- |
| Rekabsaz, Lupu and Hanbury, [*Exploration of a Threshold for Similarity based on Uncertainty in Word Embedding*](https://navid-rekabsaz.github.io/papers/ecir17-uncertainty.pdf) (ECIR 2017) | Part | **Take neighbours above one fixed likeness, not the nearest ten.** For vectors of 300 numbers the line is about 0.71. Then a word gets 1.5 alternates on average, and almost half the words get none *published*. Four collections; better than no widening | A table of vectors, or pairs worked out beforehand. No model is run |

Its own examples show the limit: *Einstein* brings *relativity*, *book* brings *essay*. These are related words, not other names for the thing. *Ours:* two such models behind HYP-8's fence gained +0.0019 and +0.0074 in nDCG@10.

### A language model that writes wordings or an imagined passage

| Source | Read | What it says, on what | Cost when asked |
| --- | --- | --- | --- |
| Wang and others, [*Query2doc*](https://arxiv.org/abs/2303.07678) (EMNLP 2023) | Whole body | A very large model writes a passage; the question is repeated five times before it. Word matching on MS MARCO: MRR@10 18.4 to 21.4, recall@50 58.5 to 65.3. **"Small language models only provide marginal improvements"** *published* | **More than 2,000 ms for the model, and the search itself grows from 16 to 177 ms** |
| Sadeghi and Lin, [*LLM-based Query Expansion Under Control*](https://cs.uwaterloo.ca/~jimmylin/publications/Sadeghi_Lin_SIGIR-AP2026b.pdf) (SIGIR-AP, December 2026) | Nearly whole | 13 methods, 22 set-ups, 25 English collections. **At 0.5 billion parameters 62.8 % of 78 pairs do not beat BM25; mean nDCG@10 0.4249 against 0.4365.** At 72 billion only 3.8 % do not. On four sets of web questions BM25 has 0.379. The 0.5-billion model gives 0.194 with keywords and 0.295 with a passage; with the first five results in sight, 0.321 and 0.384. Recall@1000 rose in every shown case on three of four groups of collections *published* | 6 to 370 million million operations a question |
| Abe and others, [*LLM-based Query Expansion Fails for Unfamiliar and Ambiguous Queries*](https://arxiv.org/abs/2505.12694) (SIGIR 2025) | Whole body | An 8-billion model on MS MARCO: keywords +1.59 points of nDCG@10 where it knows the subject, **−1.60 where it does not.** Questions with several meanings: recall@100 falls by 17.39 points with keywords, while nDCG@10 rises. A mere rewriting of the question harms least (+0.01) *published* | Not given |
| Li and Zhou, [*Retrieval-Feedback-Driven Distillation…*](https://arxiv.org/abs/2603.13776) (preprint, March 2026) | Part | A 4-billion model taught by a 685-billion one keeps about 97 % of its nDCG@10 on one set of 43 questions *published* | 0.10 s and 8.9 GB, **on a 96 GB graphics card**, two questions at once |
| Diei, [*When Does Query Expansion Help Agent Memory?*](https://arxiv.org/abs/2611.40323) (preprint, November 2026) | Whole | 4,000 questions over 5,000 stored steps of software agents, mostly vector search. Widening only when the first search looks weak: recall@5 68.5 to 69.4, **recall@1 45.5 to 44.5. It helps 5.3 % and hurts 4.2 %.** Choosing by the first score did no better than choosing by chance. **RM3 over word matching: 30.1 down to 18.3** *published* | 1.0 s for other wordings alone, 5.4 s for everything, with a served 35-billion model |
| Weller and others, [*When do Generative Query and Document Expansions Fail?*](https://arxiv.org/abs/2309.08541) (2024) | Abstract, and parts for sources 7 | Widening helps weak rankers and "generally harms stronger models" *published* | Not given |

### Word forms, spellings, scripts

| Source | Read | What it says, on what | Cost when asked |
| --- | --- | --- | --- |
| Dolamic and Savoy, [*Comparative Study of Indexing and Search Strategies for the Hindi, Marathi, and Bengali Languages*](https://libra.unine.ch/bitstreams/858e717a-e59d-43a2-91f9-1afe8d02c0a6/download) (ACM TALIP, 2010) | Abstract, and parts | Cutting many endings, against cutting none: about +28 % Hindi, +42 % Marathi, +18 % Bengali in average precision. **Keeping only the first four letters does about as well** *published*. Tamil is named as a language of another family and not tried | None: done when the text is indexed |
| Lucene, [`TopTermsBlendedFreqScoringRewrite`](https://lucene.apache.org/core/8_9_0/core/org/apache/lucene/search/MultiTermQuery.TopTermsBlendedFreqScoringRewrite.html) | The page | For near spellings: rarity is evened out over the forms, "otherwise the rarest term typically ranks highest" *published*. **A misspelling is rare, so it would beat the right spelling** | One list for each form |
| Gupta and others, [*Query Expansion for Mixed-Script Information Retrieval*](https://www.microsoft.com/en-us/research/publication/query-expansion-for-mixed-script-information-retrieval/) (SIGIR 2014) | **Not reached** (two addresses refused) | Songs in Hindi, written in two scripts: +12 % in MRR **[check]**. A small network learns which spellings belong together **[check]** | Not known |

*Ours:* a shared beginning of a word (C0) gave the largest gain of any candidate without a model, +0.0411 on Tamil. It could not tell a statement from its denial.

## How each way keeps exact matches first

"Proved" means here: it follows from how the list is made, whatever the texts and the alternates are.

| Way | Is the exact order proved unchanged? | Why, or how it breaks |
| --- | --- | --- |
| **The alternate counts as the word itself** (one term with several spellings) | **No** | Counts are added together, so three alternates beat one exact word. The rarity of the *commoner* form is used for all |
| **Lower weight for an alternate** | **No, it tends to** | Several alternates, or one that occurs often, add up past one own word |
| **A ceiling for each word** | **Only for a question of one word** | Fang and Zhai state the rule: an own word never counts less than an alternate, "no matter how many times" it occurs. They derive the weights that keep it, for one-word questions. With two words an alternate of the rare one can beat the common one itself |
| **A ceiling on the whole** (all alternates together stay below the least own-word score) | No exact passage is passed by one that matches *by alternates alone*. **The order among exact passages can still change** | An exact passage that also holds an alternate rises over its neighbour |
| **Alternates only break ties, or sort between fixed posts** (HYP-8's fence) | **Proved for the posts,** not for what stands between them | *Ours:* on 646 questions no right passage with the question's own words lost a place |
| **Two lists, exact first, the added one behind it** (tiers) | **Proved** | The first part *is* the old list. The price is that the added part may never be seen |
| **Places kept for the added ones, inside the first ten** | The order is proved, **the places are not** | *Ours:* 8 kept and 2 given away lost 0.018 to 0.032 in nDCG@10 for every candidate |
| **An added group of its own, after the full first list** | **Proved, places too** | It costs length: more to show, or more for a model to read |
| **Blend by place or score** (reciprocal ranks and the like) | **No** | *Ours:* the largest gains, +0.0457 and +0.0576, and passages holding every word may move |
| **Repeat the question before a generated passage** | **No** | Repeating it 1, 3, 5 or 10 times changes the mean by up to 0.137 with the smallest model *published* (Sadeghi and Lin) |

**Three small sums** *(arithmetic, with the usual BM25 settings 1.2 and 0.75)*:

- **A weight that is safe for one word is low.** An own word found once in a passage of average length counts 1.0 times its rarity. An alternate found very often counts up to 2.2 times its weight. So the weight must stay under 1 / 2.2 = 0.45. In a passage twice the average length the own word counts 0.71, and the weight must stay under 0.32. With several alternates scored apart it must be shared among them.
- **It is still not safe for two words.** Let the rare word have rarity 8 and the common one 2, and the weight be 0.3. The alternate of the rare word can count 2.2 × 0.3 × 8 = 5.3. The common word itself, found once, counts 2.
- **Counting as one term can hurt the exact word.** A word in 10 of 10,000 passages has rarity 6.86. Joined with an alternate in 2,000 passages it gets 1.61, less than a quarter. The common alternate floods the list *and* pulls the exact word down.

**Strictly exact first is not what theory asks for.** The same paper of Fang and Zhai holds that a passage which touches *both* ideas of a question, one of them by an alternate, should not stand below one that only repeats the first idea. Exact first gives that up on purpose. *(reasoning)*

### The nearest things that exist

- **Tiers, measured:** Yeung and others, [University of Waterloo at TREC 2003](https://trec.nist.gov/pubs/trec12/papers/uwaterloo.genomics.robust.pdf) (part read). Six tiers for names of genes, from the exact name to looser forms; each tier stands wholly before the next. On 50 training questions: plain ranking 0.332 average precision, all tiers 0.382, **the exact tier alone 0.398.** All tiers found 282 right texts of 335, the exact tier 277 *published*. Interweaving the tiers with a plain list did better still (0.439). So going on below the exact tier found five more right texts, and did not raise the average. It is not our rule: the tiers were written by hand for one field of one collection.
- **Buckets, documented:** [Meilisearch](https://www.meilisearch.com/docs/capabilities/full_text_search/relevancy/synonyms) says "The exact search query will always take precedence over its synonyms". It [sorts by rules in turn](https://www.meilisearch.com/docs/resources/internals/ranking), and a later rule only decides ties of the earlier ones. But the rule it names for this, *exactness*, is the last of seven. So a passage with the alternate in a better place might still win by an earlier rule *(reasoning)*. No figures are given.

### What libraries do with a list of like words, by default

| Library | Default | Exact first by choice? |
| --- | --- | --- |
| [Lucene](https://github.com/apache/lucene/blob/main/lucene/core/src/java/org/apache/lucene/search/SynonymQuery.java) (source read) | "As if you had indexed them as one term": counts summed, the commonest form's rarity for all | A weight of at most 1 for each form. It tends, it does not prove |
| [Solr](https://solr.apache.org/guide/solr/latest/indexing-guide/field-type-definitions-and-properties.html) | `as_same_term`, as Lucene | `pick_best`, offered for when "you want exact to come before" wider terms: the best-scoring form counts alone |
| [Elasticsearch](https://discuss.elastic.co/t/synonyms-result-scoring/152523) (answer in its forum) | "Synonyms score the same as an exact match. There is no automatic preference" | A second clause on a field without the list adds to the exact ones |
| [Algolia](https://www.algolia.com/doc/api-reference/api-parameters/alternativesAsExact/) | Plurals and one-word synonyms **count as exact** | They can be taken out of that setting |
| [Vespa](https://docs.vespa.ai/en/reference/query-language-reference.html) | `equiv`: the forms "look like a single word to ranking" | Use `or`, and each form counts for itself |
| [SQLite FTS5](https://www.sqlite.org/fts5.html) | Three ways to store or ask for synonyms; asking costs no disk and one more look-up for each | The page read says nothing about preferring the exact word |
| Meilisearch | Says exact first (above) | It is the default |

## What goes wrong

| Harm | Published figure or case |
| --- | --- |
| **The question drifts** | Investment in biotechnology, widened with words for money: right texts in the first 100 fell from 52 to 33 (Voorhees). A question on one speech disorder, widened with words for another: 0.560 to 0.121 (Sadeghi and Lin) |
| **A common alternate floods the list** | *Death* added to a question on people killed by weather (Voorhees). The sum above shows how |
| **More found, worse order; or the reverse** | On one set of 120 questions nDCG@10 rose and recall@1000 fell from 0.574 to between 0.501 and 0.570 (Sadeghi and Lin). With several meanings the same (Abe) |
| **Short questions** | They gain most on average, but offer the least to choose a meaning by. No study found splits the harm by length |
| **Names and numbers** | Not in general dictionaries. Wrong names written by a generator do the most harm (Abe). No figure found for numbers: *our advice is never to widen them* *(reasoning)* |
| **Two languages** | The studies of generators here are English, one also Chinese. **No figure for Tamil found** |
| **Knowing when not to widen** | Choosing by the first score was no better than chance; even a perfect choice would add 5.3 points at most (Diei) |

## A reader that is a language model

| Source | Read | What it says |
| --- | --- | --- |
| Leto and others, [*Toward Optimal Search and Retrieval for RAG*](https://arxiv.org/abs/2411.07396) (2024) | Main body | 948 questions, a 7-billion reader. With 5, 10, 20 and 100 passages: recall 0.284, 0.387, 0.490, 0.692; **right answers 37.6, 38.7, 38.1, 32.8 %; citations that were needed 59.0, 53.9, 47.4, 24.0 %** *published*. One right passage in the prompt against none is a large gain |
| Cuconasu and others, [*Do RAG Systems Really Suffer From Positional Bias?*](https://arxiv.org/abs/2505.15561) (EMNLP 2025) | Main body | **Over 60 % of questions have a strongly misleading passage in the first ten.** One such passage beside the right one costs about 6 points of right answers. The better the search, the more misleading its wrong results. Changing the order hardly mattered *published* |
| Cuconasu and others, [*The Power of Noise*](https://arxiv.org/abs/2401.14887) (SIGIR 2024) | Abstract | High-ranked passages without the answer harm. It also says passages drawn by chance help by up to 35 %; Leto and others tried this and **did not find it** |
| Iratni and others, [*Dynamic Context Selection*](https://arxiv.org/abs/2512.14313) (2025) | Most | Questions that need two passages: one misleading passage added cost more than 26 % of answer quality. Yet **handing over fewer passages also lost,** because right ones were cut off *published* |
| Liu and others, [*Lost in the Middle*](https://arxiv.org/abs/2307.03172) (2023) | Part | From 20 to 50 passages: about 1 to 1.5 % better answers, for a much longer prompt *published* |
| Joren and others, [*Sufficient Context*](https://arxiv.org/abs/2411.06037) (2024) | Part | With passages in hand models decline less often: one fell from 84.1 to 52 % *published*. So passages that do not answer may turn "I do not know" into a wrong answer |
| Leng and others, [*Long Context RAG Performance*](https://arxiv.org/abs/2411.03538), and Yu and others, [*In Defense of RAG*](https://arxiv.org/abs/2409.01666) (both 2024) | Abstracts | Most models get better and then worse as more is handed over |

**What this says for us** *(reasoning)*. An added passage helps if it is right and the first ones were not enough. It harms if it only looks right, and passages found by alternates are of just that kind: near the subject, without the word. So: a few, marked as found by another word and by which, and most useful when the exact list is short or weak. **No source found tests such a mark.**

## What fits a phone

| Way | Model | Cost when asked | Fits? |
| --- | --- | --- | --- |
| A list of like words from the host | None | One look-up and one more list to read for each alternate; a common alternate means a long list | **Yes** |
| Word forms, near spellings, another script by rule | None | The same, for each form | **Yes;** the engine has folded forms and near spellings today |
| Pairs of words that stand together, made when indexing | None | A look-up; the table must be kept up to date | Yes, but *ours* gained nothing worth building |
| Feedback from the first results | None | A second search, and the first results read | Yes in time, but it harms many questions |
| Word vectors, neighbours worked out beforehand | Used beforehand | A look-up; *ours:* models of 0.85 and 26 MB | Yes for size. Small gain |
| **Wordings sent along by the caller,** which is often a language model already | The caller's | For us the same as the host's list | **Yes.** *(reasoning; no source measured it)* |
| A generator of about 0.5 billion parameters | Yes | Not measured on a phone by any source found | **No:** the published gain is negative on average |
| A generator of 4 billion and more | Yes | 0.1 s on a large graphics card with 8.9 GB; 1 to 5 s from a server | **No,** not for each question |

## What a trial of ours would have to measure

1. **The rule first:** today's list for its whole length, byte for byte the same with and without alternates. That is a test, not a trial, and it must hold every time.
2. **What "exact" is.** Compare two lines: any own word, and enough of the own words (HYP-8's *cover*). Count how long the exact list is, and so whether the added part is ever seen.
3. **Below the line, not nDCG@10.** That number cannot see it. Count: right passages that today's first hundred lacks; recall at 20, 50 and 100; and **of the first five added, how many are right.**
4. **Harm as its own number:** added passages that say the opposite, or belong to another meaning; questions that needed nothing and got something.
5. **By kind of question:** one word, several words, names, numbers, denials, Tamil, both languages in one question.
6. **Against cheap rivals:** no alternates but more of today's list, for the same number of bytes; and RM3. If ten more of today's passages do as well, alternates are not needed.
7. **Fresh questions that use other words than the texts.** Ours hardly have any: on the judging halves only 7 of 297 share no word with a right passage. HYP-8's halves were judged once and may not be used again.
8. **People's judgement of what is added.** Passages nobody has judged count as wrong in our sets, and new passages are mostly unjudged. Sadeghi and Lin saw 18 to 20 % unjudged in the first ten for the leading methods.
9. **A reader's answers,** three ways: the exact list; the same with five added ones, marked; the same with five more of the exact list. Count right, wrong, and declined.
10. **Time and bytes read,** with the commonest alternates among them.

## Not found, and not reached

- **Not found:** a measured trial of "the old list untouched, alternates below it" on ordinary text; the time of a generator on a phone for this use; figures for numbers and codes; Tamil; a private library of a phone's size; a reader told which passages came by an alternate.
- **Not reached:** Gupta and others (two addresses refused); Zighelnic and Kurland, *Query-drift prevention for robust query expansion* (SIGIR 2008), which blends the old and the widened list and is said to be steadier than widening alone **[check]**.
- **Not searched:** patents; the source of closed products; asking the user which meaning was meant.

## Least certain

- **That no one has measured the rule.** It rests on a few searches in one afternoon. Old library systems ranked by how many words matched, and we did not follow that line far.
- **The gains.** Fang 2008 and Fang and Zhai 2006 report the best weight found on the same questions. New questions would gain less.
- **How far the reader studies carry.** Most use vector search over an encyclopedia and older readers. Our passages, sizes and readers differ.
- **The four newest papers** (2603.13776, 2607.12098, 2611.40323 and Sadeghi and Lin) are too young to have been repeated by others, and three of them are preprints or a workshop paper.
