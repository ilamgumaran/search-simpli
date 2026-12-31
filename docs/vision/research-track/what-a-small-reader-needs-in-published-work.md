# What a small reader needs from a list of passages: published work

**Status: Proposed research. Nothing is adopted or decided here.** Reading only: no source's result was repeated. Read on 31 December 2026 for [S8-T76](../../tasks/S8-T76.md) by Claude Opus 5.6, and mended the same day after its Test.

**Not to be opened by whoever writes questions for [C0](../tasks/C0-held-out-evidence-set.md).** This page talks about [HYP-10](hyp-10-the-readers-ceiling.md), which those writers do not open either.

**The question.** A small language model on the same device gets a list of passages and writes an answer. What does the *shape* of that list do to the answer: how many passages, in what order, with copies or without, with near misses among them, with the question's own words or other words?

**Words.** *Reader:* the model that answers. *B:* thousand million parameters. *Small:* 8B or fewer here; HYP-10's reader has 4B. *Near miss:* a passage close to the question that does not answer it. *Hard* near misses are those that most tempt a model. *Points:* percentage points.

**How a figure is marked.** Every figure in a table or list is **published**, read by me in the source's own text, unless it says *(arithmetic)*, which is mine from published figures, or *(reasoning)*, which is mine and unproved. **[PR]** peer reviewed, **[PP]** preprint. *(verifier)* marks what the Test of S8-T76 found and I did not see myself. No source on this page needed **[check]**, the track's mark for a page read only through a tool that sums it up.

**Not repeated here.** [Sources 6, section 4](sources-6-where-a-list-ends.md) has Lost in the Middle, The Power of Noise and the ways of cutting a list. [Sources 4, section 6](sources-4-stopping-and-sufficiency.md) has Sufficient Context as an abstract.

## In short

1. **A small reader can use a right passage, but how well is in dispute, most of all near 4B.** *For,* six studies: one right passage alone gave 53 to 73 % right with 1B to 8B models on invented facts, against 2 to 3 % without it. *Against,* two: at most 15 % for 1.5B to 7B in one, which also saw passages spoil answers the models had right alone; and 13.0 % for a 4B model against 56.1 % for its 7B sister in the other.
2. **Near misses are the best-measured harm.** One hard near miss beside the right passage cost 3B models 11 points, 7B to 8B models 7 to 11, a 70B model 6. Weak near misses cost the 3B models 3 to 5 points and the larger ones less.
3. **So a short list suits a small reader, but no published number carries over.** Best counts of 2, "under 5", and about 2,500 tokens (by exact match) were found for three other readers. None was measured on ours.
4. **Order matters little in real lists.** Moving one right passage about gives the known U shape, but in lists from real search no order was reliably better than a shuffled one.
5. **An exact copy adds almost nothing, and rewordings of the same document did not beat the document itself** at 3B, 8B or 12B. **Another, separately written document that states the fact adds much:** 7 to 13 points with two documents *(arithmetic)*.
6. **Matches by other words: nobody was found to have measured them as such for a small reader.** What lies near suggests *(reasoning)*: such a match helps when it brings another document that states the fact, or the only one that does. The other wording is not itself the help. If the passage does not state the fact, it costs like any near miss.
7. **Readers are drawn by likeness to the question, right or wrong.** Where two passages disagreed, likeness in *meaning* went strongly with winning, and shared words only weakly; yet adding the question or its keywords to a passage did raise its chance. That a wrong passage in the question's words can beat a right one in other words is *(reasoning)*.
8. **Small readers told to refuse do refuse when nothing in the list looks like an answer.** They fail when one passage states a wrong answer plainly: then 42 % answered.
9. **The refusal line has a price:** 9 % false refusals where the answer was there among near misses, and 12 points fewer answers over all questions with right passages *(arithmetic)*.
10. **A date beside a passage helps less than one would hope.** Saying outright that a passage no longer holds helps large models a great deal and small ones modestly.

## The sources

Venues marked † I found in the proceedings' own lists after the Test; ICLR for Joren is *(verifier)*. The others are as the page opened or a search's list gave them; the Test confirmed them.

| Work | Readers (size) | Read |
| --- | --- | --- |
| Setiawan, [Prompt-Based Abstention Fails Under Misleading Context](https://arxiv.org/abs/2608.22228) (AACL 2026) [PR] | Phi-4-mini 3.8B, Qwen2.5 7B, Llama 3.1 8B, **all in the same 4-bit form and runtime family as ours** | Main text whole |
| Amiraz and others, [The Distracting Effect](https://arxiv.org/abs/2505.06914) (ACL 2025) [PR] | Llama 3B, 8B, 70B; Falcon 3 3B, 7B; Qwen2.5 3B, 7B | Part: most of the main text |
| Cuconasu and others, [Do RAG Systems Really Suffer From Positional Bias?](https://arxiv.org/abs/2505.15561) (EMNLP 2025) [PR] | Llama 3B, 8B, 70B; Qwen2.5 7B | Main text whole, one appendix |
| Ross and others, [How retriever redundancy and diversity impact RAG effectiveness](https://arxiv.org/abs/2608.13956) (2026) [PP] | Llama 1B, 3B, 8B; Gemma 3 12B | Whole |
| Repantis and others, [Separating Semantic Competition from Context Length](https://arxiv.org/abs/2605.27294) (2026) [PP] | Qwen2.5 1.5B; Phi-2 (the paper gives no size) | Whole |
| Pandey, [Can Small Language Models Use What They Retrieve?](https://arxiv.org/abs/2603.11513) (2026, one author) [PP] | SmolLM2 360M; Qwen2.5 1.5B, 3B, 7B; Llama 8B | Main text whole |
| Jain and Vedam, [CUE-R](https://arxiv.org/abs/2604.05467) (2026) [PP] | **Qwen3 8B**; GPT-5.2 | Part: to its Table 7 |
| Baturova and others, [Little Brains, Big Feats](https://arxiv.org/abs/2606.30062) (ECML PKDD 2026, by its preprint page) [PR] | 17 models up to 8B, **Qwen3 4B among them** | Part: to its Table 3 |
| Bennani and Moslonka, [A Systematic Analysis of Chunking Strategies](https://arxiv.org/abs/2601.14123) (2026) [PP] | Ministral 8B | Whole |
| Liu and others, [RoseRAG](https://arxiv.org/abs/2502.10993) (Findings of ACL 2025 †) [PR] | Qwen2.5 1.5B for the figures used | Part: abstract, beginning, section 6.5 |
| Levy and others, [More Documents, Same Length](https://arxiv.org/abs/2503.04388) (Findings of EMNLP 2025 †) [PR] | Llama 3B, 70B; Qwen2.5 7B, 72B; Gemma 2 9B, 27B; GPT-4o | Main text whole |
| Hsia and others, [RAGGED](https://arxiv.org/abs/2403.09040) (ICML 2025) [PR] | Llama 2 7B, 70B; Llama 3 8B, 70B; Flan 11B, 20B; two closed ones | Part: to section 6.3 |
| *Less is More for RAG*, [information-gain pruning](https://arxiv.org/abs/2601.17532) (2026) [PP] | Qwen2.5 0.5B to 7B; Llama 1B to 8B | Searched for passages only |
| Modarressi and others, [NoLiMa](https://arxiv.org/abs/2502.05167) (ICML 2025) [PR] | 13 models, the smallest Llama 8B | Part: the results and the trial of literal matches |
| Wan, Wallace and Klein, [What Evidence Do Language Models Find Convincing?](https://arxiv.org/abs/2402.11782) (ACL 2024) [PR] | Llama 2, Vicuna, WizardLM, two closed ones | Main text; its figures are plots, so no number is taken |
| Naphade, [GroupQA](https://arxiv.org/abs/2601.06189) (Findings of ACL 2026 †) [PR] | DeepSeek-R1 8B, which thinks before it answers; 32B, 70B; one closed one | Main text whole |
| Ahmed and others, [Stale-Document Poisoning](https://arxiv.org/abs/2609.31342) (2026) [PP] | 12 models, 4B to 72B and closed ones | Part: main text to related work |
| Chiang and Lee, [Do Metadata and Appearance ... Affect LLM's Reasoning](https://aclanthology.org/2024.blackboxnlp-1.24/) (BlackboxNLP 2024) [PR] | Sizes not in the abstract | Abstract |
| Joren and others, [Sufficient Context](https://arxiv.org/abs/2411.06037) (ICLR 2025, *verifier*) [PR] | Gemma 2 27B is the smallest in its main figure; the rest are large | Part: to section 5.1, and its Table 4 |
| Zhou and others, [Do Retrieval Augmented Language Models Know When They Don't Know?](https://arxiv.org/abs/2509.01476) (AAAI 2026, by its preprint page) [PR] | Qwen2.5 7B in the table used | Part: to its Table 2 |
| [RefusalBench](https://arxiv.org/abs/2510.10390) (EACL 2026 †) [PR] | Qwen1.5 0.5B to 72B; OLMo 2 1B to 32B; Llama 8B, 70B; large ones | Part: section 4 |
| Schelpe, [Byte-Exact Deduplication](https://arxiv.org/abs/2605.09611) (2026, a company on its own product) [PP] | Large models only | Part: abstract and beginning |
| Yang and others, [robustness against spurious features](https://arxiv.org/abs/2503.05587) (ACL 2026 †) [PR] | Mistral 7B, Llama 3.1 8B | Part: results and tables for rewording, dates and sources |
| Lee, Oh and Thorne, [Knowledge Corpus Error](https://arxiv.org/abs/2310.18076) (Findings of EMNLP 2023) [PR] | Two large closed models | Part: its results |
| Schuster, Gautam and Markert, [Whose Facts Win?](https://arxiv.org/abs/2601.03746) (ACL 2026 †) [PR] | 13 models, Llama 3.2 3B and Gemma 3 4B the smallest | Part: sections 4 and 5 |

The last three were named by the Test's verifier; I then opened each.

**The nearest to our reader** (Qwen3 4B, 4 bits, `llama.cpp`): Setiawan by size, form and runtime; CUE-R and Baturova by family. No study was found that varies the list for Qwen3 4B itself.

## 1. Can a small reader use a right passage at all?

**In dispute. Six studies say yes, two say hardly, and one of those two puts the break between 4B and 7B.**

| Source | What was given | Right |
| --- | --- | --- |
| Ross | One document with an invented fact | 1B 53.2 %, 3B 69.6 %, 8B 72.6 %, 12B 68.9 %. Without it: 1.7 to 4.0 % |
| Amiraz | The right passage (Natural Questions) | 3B models 78.5 to 82.6 %; 7B to 8B 80.6 to 84.1 %; 70B 81.1 % |
| Repantis | A 50-word piece cut round the answer | The answer is in the reply: Qwen 1.5B 80.5 %, Phi-2 85.5 %. Exact match: 51.5 and 52.5 % |
| CUE-R | Five passages by BM25, against none | Qwen3 8B 58.0 % against 22.0 % |
| Baturova | Reference passages, Russian, 500 questions, marked by models | Two Qwen3 4B models, 5-bit: Qwen3-4B 0.69 and Qwen3-4B-Instruct-2507 0.71; Qwen3 8B 0.72; Qwen3 1.7B 0.58; Phi-4-mini 0.48 |
| Zhou | One right passage among ten; Chinese questions | Qwen2.5 7B 86.3 % |
| **Pandey: the contrary** | A passage that holds the answer's words, first in the list; only questions the model could not answer alone | 1.5B 10.0 %, 3B 12.8 %, 7B **14.6 %** |
| **Pandey: spoiling** | The same passage, on questions the model *had right alone* | Still right: 1.5B 43.0 %, 3B 54.4 %, 7B 58.4 %. With passages from a dense search 36.0, 46.4 and 48.8 % |
| **RefusalBench: the contrary** | Questions with passages that do answer them; the model must answer or name a fault | **Qwen1.5 4B 13.0 %, 7B 56.1 %** |

**The weight of the two sides.** *Against:* RefusalBench's break lies at our reader's size, in an older family of the same maker, and its authors call it a leap. In Pandey's first trial (200 questions) no way of searching did better than no passages at all, at any size to 8B. *For:* the only figures for Qwen3 4B models, 0.69 and 0.71 (5-bit), are good, though they are marked by models and in Russian; and Amiraz's 3B models were right with 79 to 83 % beside one right passage.

**Why the two may differ** *(reasoning)*. Pandey counts only exact matches; by his own looser count the 7B figure is about 21 %. His "right passage" is one that holds the answer's *letters* in 2 % of an encyclopedia, so some may not state the fact. He drops the questions a model knows; but Ross's facts were unknown too, and were read well. RefusalBench asks for more than reading: the model chooses between an answer and a list of named refusals, so a 4B model may fail at the choice and not at the passage. None of this settles it. **HYP-10's *right* arm is where it is settled for our reader,** and a low score there would be no surprise.

## 2. How many passages?

| Source | Reader | Found |
| --- | --- | --- |
| RoseRAG | Qwen2.5 **1.5B** | Of 1, 2, 5, 8 and 10 passages, plain reading falls **after more than 2**, although the finding of right passages still rises to 5 |
| RAGGED | Llama 2 and 3, 7B to 70B | Best at a small number, "around k<5", then falling. Two Flan models and GPT-3.5 rise to about 10 and stay |
| Cuconasu | Llama **3B** | 5 to 10 passages, best first: 65.8 to 64.5 % |
| Cuconasu | Qwen2.5 7B | The same: 68.5 to 70.2 % |
| Bennani | Ministral 8B | *Likeness to the reference answer* (BERTScore) is steady from 500 to 2,500 tokens and 4 to 5 % lower (relative) at 10,000. *Exact match* is not steady: it rises to a peak near 2,500 |
| Repantis | Qwen2.5 1.5B | 0 to 79 hard near misses: exact match 31.0 to 24.0 %, slowly and without a cliff |
| Levy | Llama 3B, Qwen2.5 7B, Gemma 9B | Same length, more documents: worse for most by 5 to 20 % in the large models, weaker in the small ones, and **no change for Qwen2.5** |

**Read together** *(reasoning)*. The number is not a constant. It depends on the reader, and on how fast the list turns from answers into near misses. The smaller readers turn earlier. HYP-10's *today* arm hands over at most 6,000 bytes, roughly 1,500 tokens of English *(arithmetic, at four bytes a token; Tamil takes more)*. **No study here says that 6,000 bytes is the right size.** By exact match Bennani's 8B reader still gained somewhat above it; the 1.5B model of Repantis lost much at just that size, when it was full of near misses (section 4). What follows is only that 6,000 bytes lies below the length at which one 8B reader began to fall, and that size alone does not make a list safe.

**A list cut where relevance falls off.** Beyond sources 6, one more: *Less is More for RAG* drops passages that do not make the reader surer. It reports 12 to 20 % better F1 with 76 to 79 % fewer tokens (Qwen2.5 7B, five passages), and says that the *dropping* does it, while reordering five kept passages does almost nothing. But it runs the reader once for each candidate, so it is no cut by a search score. **No study was found that cuts by a word-match score and then measures a reader of 4B or less.**

## 3. In what order?

| Source | Reader | Found |
| --- | --- | --- |
| Cuconasu, made lists | Qwen2.5 7B | The right passage at places 1 to 5 among weak near misses: 80.8, 79.0, 79.2, 79.9, 82.7 % |
| Cuconasu, real lists of 5 | Llama 3B | Best first 65.8 %, best last 68.0 %, shuffled 66.7 % |
| | Qwen2.5 7B | 68.5, 71.3, 71.0 % |
| | Llama 8B | 69.1, 69.6, 69.9 % |
| GroupQA | 70B | On contested yes-or-no questions it kept its first view 3.5 % more often when the passages that agree stood first |

The authors tested each order against a shuffled list and found, with one exception, no significant difference. Their reason: over 60 % of real lists hold a hard near miss in the first ten (63 to 66 % for the dense searches; **50.5 % for plain BM25**, the engine's kind of search; average of three sets), so moving the best passage to a favoured place moves a near miss to another. "Best last" stands 0.5 to 2.8 points above "best first" in the three smaller readers *(arithmetic)*. That is a hint and not a finding.

**What it means** *(reasoning)*. Best first is a safe default. A host that wants to try best last can turn the list round itself.

## 4. Near misses

| Source | Reader | Right passage alone | With a weak near miss | With a hard one |
| --- | --- | ---: | ---: | ---: |
| Amiraz | Llama 3B | 82.6 | 79.4 | 71.5 |
| | Falcon 3B | 78.5 | 74.1 | 67.1 |
| | Qwen2.5 3B | 80.9 | 75.5 | 69.4 |
| | Falcon 7B | 84.1 | 81.5 | 73.3 |
| | Qwen2.5 7B | 82.4 | 80.4 | 73.7 |
| | Llama 8B | 80.6 | 80.1 | 73.9 |
| | Llama 70B | 81.1 | 80.1 | 75.2 |

- **Small readers pay for weak near misses too:** 3.2 to 5.4 points at 3B, 0.5 to 2.6 at 7B to 8B *(arithmetic)*. The 0.5, Llama 8B's, is marked in the source as not significant *(verifier; my text copy does not show the mark)*.
- **It is rivalry and not only length.** Repantis kept 20 pieces and the same length. With 19 near misses from the top of a BM25 list, the answer stood in the 1.5B model's reply 58.0 % of the time. With 15 of them replaced by passages from far down, 67.0 %. The right piece alone: 80.5 %. **BM25 is the kind of ranking our engine uses.** With pieces of 80 words in place of 50 the gain nearly vanished.
- **The better the search, the harder its near misses.** Amiraz found that irrelevant passages ranked higher mislead more, and that reranking raises this. Most misleading were passages near by the search itself and those that speak of the answer as only possible; least, those merely on the topic.

## 5. Copies, and a second place that says the same

| Source | What was added to one right document | 1B | 3B | 8B | 12B |
| --- | --- | ---: | ---: | ---: | ---: |
| Ross | Nothing | 53.2 | 69.6 | 72.6 | 68.9 |
| | Exact copies, five in all | 52.5 | **66.3** | 72.1 | 68.2 |
| | *In its place:* one rewording of it | 49.9 | 64.8 | 66.9 | 66.7 |
| | *In its place:* two rewordings of it | 56.8 | 67.4 | 69.5 | 67.7 |
| | *In its place:* five rewordings of it | 56.7 | 67.3 | 71.6 | 67.7 |
| | A **separately written** document of another kind with the same fact, two in all | 65.8 | 79.6 | 80.8 | 75.9 |
| | Separately written documents, five in all, each of another kind | 77.2 | 86.9 | 87.8 | 80.1 |

- **Exact copies** gain only the 1B model a little (3 to 4 points at two or three copies). At five copies the 3B model *loses* 3.3 points, a significant fall.
- **Rewordings of one document do not beat that document,** save at 1B (3 to 4 points). At 8B two or three of them are significantly *worse* than the original alone. A second rewording gives back 1 to 7 points of what the first one lost *(arithmetic)*, at 3B and above never all of it. The original *beside* a rewording of it was not tried.
- **So the cause of the large gain is another document, not another wording.** Ross's other documents were written separately, each of another kind (news, social media, corporate, encyclopedia, blog). The authors lay the gain to the kind of document, not to the answer's own words standing there more often.
- CUE-R agrees for Qwen3 8B: one copied passage, 58.5 against 58.5 % on one set; 51.0 against 54.0 % on another of 100 questions.
- Schelpe removed exact copies for large models and saw under 5 % of answers change in substance. This is a maker's own test.
- **Near-copies can outvote on contested questions.** In GroupQA several rewordings of *one* opposing document turned the answer of DeepSeek-R1 8B 76.5 % of the time; as many *different* documents, 67.6 %.
- **An exact repeat wins where sources disagree.** Schuster gave 13 models two tables that contradict each other and made them choose: all preferred the value that was repeated, by about 30 points on average, though no new source stood behind it. Repeated by a *second named source* it was 33.9 points; with both sources named in *one* table only 6.2.

**What it means** *(reasoning)*. Folding exact copies is safe and frees room. By Schuster it does more: it keeps a wrong value that lies in several copies from winning by its number. `also_in`, one passage with several places named, is like the one-table setting. Folding "the same fact in another file" would throw away the most helpful thing in Ross's table. All of Ross's documents were right, so the gain is an upper bound: a real second place brings its near misses along.

## 6. The question's own words, or other words

*This is the maintainer's point of 31 December: both exact matches and matches by alternate terms shall reach the reader.*

**No study was found that marks passages as "matched by the word itself" or "matched by another form or word" and then measures a small reader.** Five works lie near:

| Source | Reader | Found | Speaks |
| --- | --- | --- | --- |
| Ross | 1B to 12B | One rewording *instead of* the original: 2 to 6 points lower for all four *(arithmetic)*. Several rewordings: no better than the original at 3B, 8B, 12B. A separately written document *beside* it: 7 to 13 points higher *(arithmetic)* | Another **document** helps. Another **wording** as such does not |
| Yang | Mistral 7B, Llama 8B | One right passage reworded by a large model, on questions the reader knew alone: right answers 71.8 to 72.4 % and 65.6 to 67.4 %. Beneath that, about 6 % turned wrong and 6 to 8 % turned right | No net loss: against Ross |
| Lee | Two large closed models | Rewording *with the question in view* gained 3 to 8 points on three sets and lost 7 on the fourth | Wording near the question can help. Large models only |
| NoLiMa | Llama 8B | The fact shares almost no word with the question. Right at 1,000 tokens 65.7 %, 2,000: 54.4 %, 4,000: 44.1 %, 8,000: 31.9 %. No trial with shared words stands beside it for this model, so the fall cannot be laid to the wording alone | For a **short** list, weakly |
| NoLiMa | Llama **70B** only | At 32,000 tokens: 98.5 % when question and fact share the word, 56.2 % when they do not. An idle sentence that repeats the question's word lowers it further | Exact matches that do not answer pull the reader away |
| Wan | Llama 2 and like models | Of two passages that disagree, the one nearer the question *in meaning* (by an embedding) tends strongly to win; sharing its *words* goes with winning only weakly. But adding the question or its keywords to a passage raises its chance significantly. References and sober tone do not | Likeness in meaning first; the question's own words help when added |

**Taken together** *(reasoning)*:

1. **A passage in other words that states the fact is worth handing over when it stands in another document, or is the only one.** A mere rewording of what is already handed over is not a second witness. Ross's rewordings, given in place of the original, brought nothing over it above 1B; beside the original they were not tried. So the use of a match by alternate terms is that it *finds* documents the question's own words miss, not that it is worded otherwise.
2. **It may be read less surely.** Ross says so, by 2 to 6 points. Yang finds no net loss, but about one known answer in eight changed, one way or the other. In a long list the doubt is greater.
3. **An alternate match that does not state the fact is a plain near miss,** and costs a 3B reader a few points, or about 11 if hard. The same holds for a match by the question's own words. Whether a wrong one in the question's words beats a right one in others is not measured; NoLiMa (70B) and Wan's added keywords make it likely.
4. So the gain depends on how often alternate matches are right. **That can be counted without any model,** on our own cases, and has to be counted first.
5. NoLiMa's gap is wider than ours. Its facts need a step of knowledge. A plural or another ending, which is most of what our engine adds, leaves most letters alike. The harm there is probably smaller.

## 7. Passages cut short

**Thin.** No study was found that cuts one passage mid-way and measures a small reader.

- Bennani: pieces that keep whole sentences did better than pieces cut at a fixed number of tokens. The size is only in a plot. Overlap between pieces gained nothing.
- Repantis: a 1.5B model was right by exact match with 51.5 % on 50-word pieces laid round the answer, and with 31.0 % on 80-word ones. So *short* is no harm if the answer is inside it.
- Bennani: larger pieces in the same room raised "NONE" replies, since fewer places fit.

**What it means** *(reasoning)*. The harm is in losing the sentence, not in the shortness.

## 8. Source and date shown

| Source | Reader | Found |
| --- | --- | --- |
| Ahmed | About 7B to 8B | One outdated document overturned 30 % (Llama) and 37 % (Qwen) of right answers; 66 and 75 % when the prompt said to follow the document. **Medical questions only, 53 and 51 of them.** In three other fields, told to follow the document, the two models ran from 20 to 62 % |
| | Several | Dates alone changed little (50 cases). Told outright when the passage stopped holding: Qwen 72B 50 of 50, Llama 70B 47 to 50 of 50; the 7B and 8B models "improve more modestly" |
| | | Putting newer ones first cut the harm by 4.6 to 10.0 points when dates were right; wrong dates favoured the old |
| Yang | Mistral 7B | A date or a source tag laid beside one right passage: 92 to 95 % of known answers stayed as they were |
| Chiang | Not in the abstract | A changed date changed most models' answers; a changed source hardly did |

Ahmed and Chiang disagree on bare dates. Chiang had two web pages in conflict over a yes or no; Ahmed asked for facts. **For a 4B reader nothing was found on dates;** on sources only Schuster, whose 3B and 4B models chose between two tables that disagree. Better than a date the reader must reason about is an order or a choice made before it *(reasoning)*.

## 9. Saying "the passages do not answer this"

| Source | Reader | Found |
| --- | --- | --- |
| Setiawan | 3.8B, 7B, 8B | Told to refuse when the passages are not enough, and given **five near misses:** at most 1 % answered. Without that line, 0 to 3.6 %, but Phi 26.7 % on one set |
| | | **One of the passages states a wrong answer plainly:** 41.6 % answered (13.6 to 74.3 % by model and set). Of the answers given to such lists, 63 % repeated the planted value and 3 % were right *(arithmetic from its Table 9: 20 of about 580; its introduction says 4 %, which is the share over all five prompts)* |
| | | Price of the line, on questions the model is known to be able to answer: **8.7 %** false refusals when two of five are near misses (2.2 % without the line). Over *all* questions with right passages it answered 79.3 % in place of 91.7 %. (Its zero for lists of right passages is no result: the questions counted are those the same prompt answered rightly on the same lists.) |
| | | Thinking step by step: 41.6 to 37.8 %, little help |
| Zhou | 7B | Chinese questions. Ten near misses, no right one: it refuses 36 % of all questions, and 35.5 % of those it knew the answer to. One right among ten: no refusal |
| Bennani | 8B | "NONE" from about 30 % at 500 tokens to about 11 % at 10,000. Not split into right and wrong refusals |
| Joren | 27B and larger | With passages that are not enough, models are wrong more often than they refuse, on its main sets; the smallest does worst. On its small **hand-marked** set it is the other way: 50 to 73 % refused, 15 to 40 % wrong |
| RefusalBench | 0.5B to 72B | Finer refusals (which fault is it?) are hard for all. Qwen1.5 stays under 17 % at every size. *Missing information* is the easiest kind. For its right *answers* see section 1 |
| Schuster | 3B to 8B | Two tables contradict each other and "can't be answered" is offered: chosen in 1.3 to 2.9 % of cases by Gemma 4B, Llama 3B and 8B, Qwen 7B |
| Pandey | 1.5B, 7B | Of its failures *with* the answer there, 20 and 24 % were refusals |

**When small readers refuse rightly:** when they are told to, and nothing in the list has the look of an answer.
**What makes them answer wrongly:** a passage that states a value of the right kind for the wrong thing, plainly: the older file, the other boat, the other year. Setiawan's words for the refusal line are "a sufficiency check, not a conflict check". Schuster's small models did not see a conflict as a ground to refuse either. **A folder of a person's own files is full of such pairs** *(reasoning)*: drafts, last year's list, two like bills.

Setiawan's near-perfect refusals and Amiraz's costly near misses do not clash. His near misses state no value that fits; hers were picked because models fall for them.

## What the engine can serve today, and what would be new

Held against [the tool protocol](../../tool-protocol.md) and the request and result schemas. **A list, and no proposal.** "Today" says that a host can do it now, not that it does.

| Finding | Today | Would be new |
| --- | --- | --- |
| A short list for a small reader (2) | `top_k` 1 to 100, 5 when not said. The host picks | A cut by relevance ([HYP-7b](hyp-7b-on-fresh-questions.md) studies one) |
| Order matters little (3) | Best first. A host can turn it round | Nothing needed |
| Near misses (4) | `path_prefix` and `roots` narrow the field; each result has its score and the parts of its rank | A signal that evidence is weak. [S6-T83](../../tasks/S6-T83.md) tried rules for one; none met its bar |
| Exact copies (5) | `collapse: "exact"`, and `also_in` names the other places. Off unless asked | Nothing for exact copies. Near-copies are refused by name |
| Another, separately written document with the same fact (5) | Kept: only equal text folds. `both` gives each file one place unless `per_file` asks for more | A mark that two results state one *fact*, or that one is a rewording of the other. The engine cannot know this from words |
| Exact and alternate both reach the reader (6) | Yes: other forms count at half weight; misspellings are tried only when nothing holds the word. **How a result matched can be worked out, and is not said.** Every result carries its text, and `warnings` name the other forms searched (`members`, `expansions`). Under `both` and `filename`, `matched_terms` lists only the *question's own* words that stand in the passage: a match by another form alone shows an **empty** list. For exact matches alone there are `find` and `scan` | For each *result*, the engine's own word on whether it matched by the word itself or another form, and by which. In `search_knowledge`, a field that asks for exact matches alone |
| Whole sentences (7) | A cut hit can be read back whole: `read_span` with lines round it, `read_chunk`, `outline` | Neighbours sent along ([S6-T82](../../tasks/S6-T82.md) measured, not built) |
| Source shown (8) | Path, lines and heading path with every result. `also_in` names the other places of a folded copy | Nothing needed |
| Date shown (8) | Not in a search result. `profile` has a file's dates | A date in each result; a statement that a file is superseded |
| Refusal (9) | `query_term_unmatched` says that a word is nowhere. `truncated` and `pending_files` say that the search was not whole. An empty list is said not to be proof of absence | A warning for the dangerous case, *every word is there and nothing answers*. None known |

**What is missing for the maintainer's point is small.** The engine does not *say* which results came by the question's own words and which by another form. A host can work it out from each result's text and the warnings; [S6-T83](../../tasks/S6-T83.md) did so in a program, over 1,617 results under `content`. What a program cannot know from outside: a near spelling for which no warning names the form, and a match that rests on folded accents.

## What HYP-10 could add: a proposal for the maintainer

**The registration's own rule stands in the way of any change** to its sentence, arms, sets, marks and bars, and lets only the harness's side be mended before C0 is frozen. Nothing below touches those. All of it is counting, **shown and never judged**, over model calls HYP-10 makes anyway. No new model call. A total over one or two cases is withheld, as [the test plan](../test-plan/data.md) has it for every held-out set.

| | Shown for the *today* arm | Why | How |
| --- | --- | --- | --- |
| a | How many passages were handed over, and the place of the first right one | Sections 2 and 3 | The number from the ledger; the place needs the passages (below) |
| b | Cases in which a handed passage holds one of the case's *wrong values*; right, wrong and refused, with and without | Sections 4 and 9: the strongest published harm | Needs the passages. C0 already asks for wrong values |
| c | Of the wrong answers, how many give a value that stands in a handed passage | Echo, as in Setiawan | Needs the passages. A text match by the page's own rules |
| d | *I do not know* although every fact was handed over | The price of the refusal line | Both parts are already judged |
| e | Whether the right passage holds the question's own words, only other forms, or neither; right answers for each | Section 6, the maintainer's point | Needs the passages. A fixed word rule, written before the freeze |
| f | Exact copies, and second places of a fact, among those handed over | Section 5 | Needs the passages, and C0 to mark second places |

**What it needs that HYP-10 does not keep.** The ledger holds each prompt's digest and the *number* of passages, not the passages themselves (`scripts/reader/reader_run.py`). So reading the ledger afterwards is not enough for b, c, e, f and half of a. Either the passages are kept at the run, which is a change on the harness's side and has to be made before the freeze; or the engine is asked again afterwards, same build and same folder, with no model, and each prompt is held against its digest. A prompt that does not agree is not counted.

**Two ways.** (1) A dated section in HYP-10 before C0's freeze. HYP-6 has a precedent for figures printed beside a verdict; but this goes beyond the letter of HYP-10's rule, so it needs the maintainer's word. (2) A page of its own, with its variants, settings and marks, **on [C0's list of trials](../tasks/C0-held-out-evidence-set.md) before the freeze.** C0 is plain: "One that is not on this list at the freeze does not use the set." To be fixed before the run is not enough. HYP-10's sentence, arms, sets, marks and bars stay as they are; its harness may have to keep more. **I recommend (2)**, with a to e, and f only if C0's writers mark second places anyway. It stays a proposal.

**A warning on size.** 144 cases decide. Split in three, a group has about 48, and a share of a half is then known to about ± 14 points *(arithmetic)*. These tables can suggest the next trial. They can prove nothing. A smaller split soon meets the rule on one or two cases.

**Trials for later, each with its own registration,** and only if HYP-10's sentence stands: lists of 2, 5 and 10 for the same reader; copies folded and freed room used; exact matches alone against exact and alternate together.

## Not found

- Any study that varies number, order or copies for **Qwen3 4B**.
- Any study of **alternate-term matches as such** (other forms, synonyms, widened questions) followed through to a small reader's answers. One search was made for this; the verifier made four more and found none either.
- The original passage *beside* a rewording of it, with a small reader and undisputed facts.
- A reader of 4B or less behind a list cut by a **word-match score**.
- One passage cut mid-way, with a small reader.
- Dates shown to a reader of 4B or less, with figures; or sources, outside a forced choice between two tables.
- **Tamil**, or files of one person, in any of these studies. Nearly all ask encyclopedia questions in English; Baturova's are Russian, and Zhou's in the table used are Chinese.

**Met and not opened:** Hutter and others (ECIR 2025) on the size and number of pieces. **Fetched, looked into and not used:** seven that spoke to other questions, among them one on typing the conflicts between sources, one on textbooks cut in different sizes, and one more way of cutting a list whose answers come from no small reader that I could see. The paper of Chiang and Lee was fetched as a PDF that I could not turn into text, so only its abstract is used.

**The searches,** one general service, 31 December 2026, thirteen in all, before the Test (the mends fetched pages by address and searched nothing): small models and the number of passages (twice); the distracting effect; place in the list; small models refusing; copies and near-copies; best number for 1B to 4B on a device; source and date shown; wording of passage and question (twice); piece size and cut passages; widened questions and the final answer; cutting by a relevance score. None named this project or a person connected with it. The service's summaries were used only to find pages.

## Least certain

1. **Whether a 4B reader reads a right passage well.** Section 1 has figures from 13 % to about 70 % for models of that size. And whether any figure here holds for our reader: it is newer than most of these models, and Qwen models were the exception twice. Qwen2.5 did not mind more documents (Levy), and Qwen2.5 7B gained from ten.
2. **Section 6.** The five works stand near the question and not on it, and two of them (Ross, Yang) disagree on what one rewording costs. NoLiMa's 70B row, Lee's and Wan's are of other models than ours.
3. **Recent preprints carry much of this:** Ross for copies, Repantis for BM25's near misses, Ahmed for dates. No second group was seen to repeat them. The large gain from a second document rests on Ross alone, on invented events.
4. **Questions here have short answers.** A summary or a list from many files may want the opposite: more passages.
5. The four-bytes-a-token rule behind "roughly 1,500 tokens".
