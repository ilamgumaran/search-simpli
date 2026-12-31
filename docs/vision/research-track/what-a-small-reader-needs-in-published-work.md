# What a small reader needs from a list of passages: published work

**Status: Proposed research. Nothing is adopted or decided here.** Reading only: no source's result was repeated. Read on 31 December 2026 for [S8-T76](../../tasks/S8-T76.md) by Claude Opus 5.6.

**Not to be opened by whoever writes questions for [C0](../tasks/C0-held-out-evidence-set.md).** This page talks about [HYP-10](hyp-10-the-readers-ceiling.md), which those writers do not open either.

**The question.** A small language model on the same device gets a list of passages and writes an answer. What does the *shape* of that list do to the answer: how many passages, in what order, with copies or without, with near misses among them, with the question's own words or other words?

**Words.** *Reader:* the model that answers. *B:* thousand million parameters. *Small:* 8B or fewer here; HYP-10's reader has 4B. *Near miss:* a passage close to the question that does not answer it. *Hard* near misses are those that most tempt a model. *Points:* percentage points.

**How a figure is marked.** Every figure in a table or list is **published**, read by me in the source's own text, unless it says *(arithmetic)*, which is mine from published figures, or *(reasoning)*, which is mine and unproved. **[PR]** peer reviewed, **[PP]** preprint. No source on this page needed **[check]**, the track's mark for a page read only through a tool that sums it up.

**Not repeated here.** [Sources 6, section 4](sources-6-where-a-list-ends.md) has Lost in the Middle, The Power of Noise and the ways of cutting a list. [Sources 4, section 6](sources-4-stopping-and-sufficiency.md) has Sufficient Context as an abstract.

## In short

1. **A small reader can mostly use a right passage.** Six studies say so and one says no. One right passage alone gave 53 to 73 % right with 1B to 8B models on invented facts, against 2 to 4 % without it.
2. **Near misses are the best-measured harm.** One hard near miss beside the right passage cost 3B models 11 points, 7B to 8B models 7 to 11, a 70B model 6. Weak near misses cost the 3B models 3 to 5 points and the larger ones less.
3. **So a short list suits a small reader, but no published number carries over.** Best counts of 2, "under 5", and about 2,500 tokens were found for three other readers. None was measured on ours.
4. **Order matters little in real lists.** Moving one right passage about gives the known U shape, but in lists from real search no order was reliably better than a shuffled one.
5. **An exact copy adds almost nothing. A second place that says the fact in its own words adds much:** 7 to 13 points with two places *(arithmetic)*.
6. **Matches by other words: nobody was found to have measured them as such for a small reader.** What lies near points both ways. If the passage states the fact, it helps, and is read somewhat less surely. If it does not, it costs like any near miss.
7. **Readers follow likeness to the question, right or wrong.** So a wrong passage in the question's own words can beat a right one in other words.
8. **Small readers told to refuse do refuse when nothing in the list looks like an answer.** They fail when one passage states a wrong answer plainly: then 42 % answered.
9. **The refusal line has a price:** 9 % false refusals where the answer was there among near misses, and 12 points fewer answers over all questions with right passages *(arithmetic)*.
10. **A date beside a passage helps less than one would hope.** Saying outright that a passage no longer holds helps large models a great deal and small ones modestly.

## The sources

Venues are as the page opened or a search's list gave them; I did not check them against the proceedings.

| Work | Readers (size) | Read |
| --- | --- | --- |
| Setiawan, [Prompt-Based Abstention Fails Under Misleading Context](https://arxiv.org/abs/2608.22228) (AACL 2026) [PR] | Phi-4-mini 3.8B, Qwen2.5 7B, Llama 3.1 8B, **all in the same 4-bit form and runtime family as ours** | Main text whole |
| Amiraz and others, [The Distracting Effect](https://arxiv.org/abs/2505.06914) (ACL 2025) [PR] | Llama 3B, 8B, 70B; Falcon 3 3B, 7B; Qwen2.5 3B, 7B | Part: most of the main text |
| Cuconasu and others, [Do RAG Systems Really Suffer From Positional Bias?](https://arxiv.org/abs/2505.15561) (EMNLP 2025) [PR] | Llama 3B, 8B, 70B; Qwen2.5 7B | Main text whole, one appendix |
| Ross and others, [How retriever redundancy and diversity impact RAG effectiveness](https://arxiv.org/abs/2608.13956) (2026) [PP] | Llama 1B, 3B, 8B; Gemma 3 12B | Whole |
| Repantis and others, [Separating Semantic Competition from Context Length](https://arxiv.org/abs/2605.27294) (2026) [PP] | Qwen2.5 1.5B; Phi-2 (the paper gives no size) | Whole |
| Pandey, [Can Small Language Models Use What They Retrieve?](https://arxiv.org/abs/2603.11513) (2026, one author) [PP] | SmolLM2 360M; Qwen2.5 1.5B, 3B, 7B; Llama 8B | Main text whole |
| Jain and Vedam, [CUE-R](https://arxiv.org/abs/2604.05467) (2026) [PP] | **Qwen3 8B**; GPT-5.2 | Part: to its Table 7 |
| Chernov and others, [Little Brains, Big Feats](https://arxiv.org/abs/2606.30062) (2026) [PP] | 17 models up to 8B, **Qwen3 4B among them** | Part: to its Table 3 |
| Bennani and Moslonka, [A Systematic Analysis of Chunking Strategies](https://arxiv.org/abs/2601.14123) (2026) [PP] | Ministral 8B | Whole |
| Liu and others, [RoseRAG](https://arxiv.org/abs/2502.10993) (2025) [PP] | Qwen2.5 1.5B for the figures used | Part: abstract, beginning, section 6.5 |
| Levy and others, [More Documents, Same Length](https://arxiv.org/abs/2503.04388) (2025) [PP] | Llama 3B, 70B; Qwen2.5 7B, 72B; Gemma 2 9B, 27B; GPT-4o | Main text whole |
| Hsia and others, [RAGGED](https://arxiv.org/abs/2403.09040) (ICML 2025) [PR] | Llama 2 7B, 70B; Llama 3 8B, 70B; Flan 11B, 20B; two closed ones | Part: to section 6.3 |
| *Less is More for RAG*, [information-gain pruning](https://arxiv.org/abs/2601.17532) (2026) [PP] | Qwen2.5 0.5B to 7B; Llama 1B to 8B | Searched for passages only |
| Modarressi and others, [NoLiMa](https://arxiv.org/abs/2502.05167) (ICML 2025) [PR] | 13 models, the smallest Llama 8B | Part: the results and the trial of literal matches |
| Wan, Wallace and Klein, [What Evidence Do Language Models Find Convincing?](https://arxiv.org/abs/2402.11782) (ACL 2024) [PR] | Llama 2, Vicuna, WizardLM, two closed ones | Main text; its figures are plots, so no number is taken |
| Naphade, [GroupQA](https://arxiv.org/abs/2601.06189) (2026) [PP] | An 8B model; 32B, 70B; one closed one | Main text whole |
| Ahmed and others, [Stale-Document Poisoning](https://arxiv.org/abs/2609.31342) (2026) [PP] | 12 models, 4B to 72B and closed ones | Part: main text to related work |
| Chiang and Lee, [Do Metadata and Appearance ... Affect LLM's Reasoning](https://aclanthology.org/2024.blackboxnlp-1.24/) (BlackboxNLP 2024) [PR] | Sizes not in the abstract | Abstract |
| Joren and others, [Sufficient Context](https://arxiv.org/abs/2411.06037) (2024, revised 2025) | Gemma 2 27B is the smallest in its main figure; the rest are large | Part: to section 5.1 |
| Zhou and others, [Do Retrieval Augmented Language Models Know When They Don't Know?](https://arxiv.org/abs/2509.01476) (2025) [PP] | Qwen2.5 7B in the table used | Part: to its Table 2 |
| [RefusalBench](https://arxiv.org/abs/2510.10390) (2025) [PP] | Qwen1.5 0.5B to 72B; OLMo 2 1B to 32B; Llama 8B, 70B; large ones | Part: section 4 |
| Schelpe, [Byte-Exact Deduplication](https://arxiv.org/abs/2605.09611) (2026, a company on its own product) [PP] | Large models only | Part: abstract and beginning |

**The nearest to our reader** (Qwen3 4B, 4 bits, `llama.cpp`): Setiawan by size, form and runtime; CUE-R and Chernov by family. No study was found that varies the list for Qwen3 4B itself.

## 1. Can a small reader use a right passage at all?

**Mostly yes; one study says no.**

| Source | What was given | Right |
| --- | --- | --- |
| Ross | One document with an invented fact | 1B 53.2 %, 3B 69.6 %, 8B 72.6 %, 12B 68.9 %. Without it: 1.7 to 4.0 % |
| Amiraz | The right passage (Natural Questions) | 3B models 78.5 to 82.6 %; 7B to 8B 80.6 to 84.1 %; 70B 81.1 % |
| Repantis | A 50-word piece cut round the answer | The answer is in the reply: Qwen 1.5B 80.5 %, Phi-2 85.5 %. Exact match: 51.5 and 52.5 % |
| CUE-R | Five passages by BM25, against none | Qwen3 8B 58.0 % against 22.0 % |
| Chernov | Reference passages, Russian, 500 questions, marked by models | Qwen3 4B 0.69 to 0.71; Qwen3 8B 0.72; Qwen3 1.7B 0.58; Phi-4-mini 0.48 |
| Zhou | One right passage among ten | Qwen2.5 7B 86.3 % |
| **Pandey: the contrary** | A passage that holds the answer's words, first in the list; only questions the model could not answer alone | 1.5B 10.0 %, 3B 12.8 %, 7B **14.6 %** |

**Why Pandey may differ** *(reasoning)*. He counts only exact matches; by his own looser count the 7B figure is about 21 %. His "right passage" is one that holds the answer's *letters* in 2 % of an encyclopedia, so some may not state the fact. And he drops the questions a model knows. That does not explain everything: Ross's facts were unknown too, and were read well. Both are kept. If HYP-10's *right* arm scores low, Pandey is the finding to go back to.

## 2. How many passages?

| Source | Reader | Found |
| --- | --- | --- |
| RoseRAG | Qwen2.5 **1.5B** | Of 1, 2, 5, 8 and 10 passages, plain reading falls **after more than 2**, although the finding of right passages still rises to 5 |
| RAGGED | Llama 2 and 3, 7B to 70B | Best at a small number, "around k<5", then falling. Two Flan models and GPT-3.5 rise to about 10 and stay |
| Cuconasu | Llama **3B** | 5 to 10 passages, best first: 65.8 to 64.5 % |
| Cuconasu | Qwen2.5 7B | The same: 68.5 to 70.2 % |
| Bennani | Ministral 8B | Steady from 500 to 2,500 tokens; 4 to 5 % lower (relative) at 10,000. *Exact match* was best near 2,500 |
| Repantis | Qwen2.5 1.5B | 0 to 79 hard near misses: exact match 31.0 to 24.0 %, slowly and without a cliff |
| Levy | Llama 3B, Qwen2.5 7B, Gemma 9B | Same length, more documents: worse for most by 5 to 20 % in the large models, weaker in the small ones, and **no change for Qwen2.5** |

**Read together** *(reasoning)*. The number is not a constant. It depends on the reader, and on how fast the list turns from answers into near misses. The smaller readers turn earlier. HYP-10's *today* arm hands over at most 6,000 bytes, roughly 1,500 tokens of English *(arithmetic, at four bytes a token; Tamil takes more)*. That is inside Bennani's flat stretch, but the 1.5B model of Repantis lost much at just that size, when it was full of near misses (section 4). So size alone does not make a list safe.

**A list cut where relevance falls off.** Beyond sources 6, one more: *Less is More for RAG* drops passages that do not make the reader surer. It reports 12 to 20 % better F1 with 76 to 79 % fewer tokens (Qwen2.5 7B, five passages), and says that the *dropping* does it, while reordering five kept passages does almost nothing. But it runs the reader once for each candidate, so it is no cut by a search score. **No study was found that cuts by a word-match score and then measures a reader of 4B or less.**

## 3. In what order?

| Source | Reader | Found |
| --- | --- | --- |
| Cuconasu, made lists | Qwen2.5 7B | The right passage at places 1 to 5 among weak near misses: 80.8, 79.0, 79.2, 79.9, 82.7 % |
| Cuconasu, real lists of 5 | Llama 3B | Best first 65.8 %, best last 68.0 %, shuffled 66.7 % |
| | Qwen2.5 7B | 68.5, 71.3, 71.0 % |
| | Llama 8B | 69.1, 69.6, 69.9 % |
| GroupQA | 70B | On contested yes-or-no questions it kept its first view 3.5 % more often when the passages that agree stood first |

The authors tested each order against a shuffled list and found, with one exception, no significant difference. Their reason: over 60 % of real lists hold a hard near miss in the first ten, so moving the best passage to a favoured place moves a near miss to another. "Best last" stands 0.5 to 2.8 points above "best first" in the three smaller readers *(arithmetic)*. That is a hint and not a finding.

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

- **Small readers pay for weak near misses too:** 3.2 to 5.4 points at 3B, 0.5 to 2.6 at 7B to 8B *(arithmetic)*.
- **It is rivalry and not only length.** Repantis kept 20 pieces and the same length. With 19 near misses from the top of a BM25 list, the answer stood in the 1.5B model's reply 58.0 % of the time. With 15 of them replaced by passages from far down, 67.0 %. The right piece alone: 80.5 %. **BM25 is the kind of ranking our engine uses.** With pieces of 80 words in place of 50 the gain nearly vanished.
- **The better the search, the harder its near misses.** Amiraz found that irrelevant passages ranked higher mislead more, and that reranking raises this. Most misleading were passages near by the search itself and those that speak of the answer as only possible; least, those merely on the topic.

## 5. Copies, and a second place that says the same

| Source | What was added to one right document | 1B | 3B | 8B | 12B |
| --- | --- | ---: | ---: | ---: | ---: |
| Ross | Nothing | 53.2 | 69.6 | 72.6 | 68.9 |
| | Exact copies, five in all | 52.5 | **66.3** | 72.1 | 68.2 |
| | A **different** document with the same fact, two in all | 65.8 | 79.6 | 80.8 | 75.9 |
| | Different documents, five in all | 77.2 | 86.9 | 87.8 | 80.1 |

- **Exact copies** gain only the 1B model a little (3 to 4 points at two or three copies). At five copies the 3B model *loses* 3.3 points, a significant fall.
- CUE-R agrees for Qwen3 8B: one copied passage, 58.5 against 58.5 % on one set; 51.0 against 54.0 % on another of 100 questions.
- Schelpe removed exact copies for large models and saw under 5 % of answers change in substance. This is a maker's own test.
- **Near-copies can outvote on contested questions.** In GroupQA several rewordings of *one* opposing document turned an 8B model's answer 76.5 % of the time; as many *different* documents, 67.6 %.

**What it means** *(reasoning)*. Folding exact copies is safe and frees room. Folding "the same fact in another file" would throw away the most helpful thing in this table. All of Ross's documents were right, so the gain is an upper bound: a real second place brings its near misses along.

## 6. The question's own words, or other words

*This is the maintainer's point of 31 December: both exact matches and matches by alternate terms shall reach the reader.*

**No study was found that marks passages as "matched by the word itself" or "matched by another form or word" and then measures a small reader.** Four lie near:

| Source | Reader | Found | Speaks |
| --- | --- | --- | --- |
| Ross | 1B to 12B | One rewording *instead of* the original: 2 to 6 points lower for all four *(arithmetic)*. A second document in its own words *beside* it: 7 to 13 points higher *(arithmetic)* | For handing over both |
| NoLiMa | Llama 8B | The fact shares almost no word with the question. Right at 1,000 tokens 65.7 %, 2,000: 54.4 %, 4,000: 44.1 %, 8,000: 31.9 % | For a **short** list when words differ |
| NoLiMa | Llama **70B** only | At 32,000 tokens: 98.5 % when question and fact share the word, 56.2 % when they do not. An idle sentence that repeats the question's word lowers it further | Exact matches that do not answer pull the reader away |
| Wan | Llama 2 and like models | Of two passages that disagree, the one more like the question tends to win. Repeating the question's words in it raises its chance. References and sober tone do not | The same |

**Taken together** *(reasoning)*:

1. **A passage in other words that states the fact is worth handing over.** With the exact one it is a second witness; without it, it is the only one.
2. **It will be read less surely,** and more so in a long list or beside an exact match that does not answer.
3. **An alternate match that does not state the fact is a plain near miss,** and costs a 3B reader a few points, or about 11 if hard.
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
| Ahmed | About 7B to 8B | One outdated document overturned 30 % (Llama) and 37 % (Qwen) of right answers; 66 and 75 % when the prompt said to follow the document |
| | Several | Dates alone changed little (50 cases). Told outright when the passage stopped holding: Qwen 72B 50 of 50, Llama 70B 47 to 50 of 50; the 7B and 8B models "improve more modestly" |
| | | Putting newer ones first cut the harm by 4.6 to 10.0 points when dates were right; wrong dates favoured the old |
| Chiang | Not in the abstract | A changed date changed most models' answers; a changed source hardly did |

The two disagree on bare dates. Chiang had two web pages in conflict over a yes or no; Ahmed asked for facts. **For a 4B reader nothing was found.** Better than a date the reader must reason about is an order or a choice made before it *(reasoning)*.

## 9. Saying "the passages do not answer this"

| Source | Reader | Found |
| --- | --- | --- |
| Setiawan | 3.8B, 7B, 8B | Told to refuse when the passages are not enough, and given **five near misses:** at most 1 % answered. Without that line, 0 to 3.6 %, but Phi 26.7 % on one set |
| | | **One of the passages states a wrong answer plainly:** 41.6 % answered (13.6 to 74.3 % by model and set). Of the answers given to such lists, 63 % repeated the planted value and 4 % were right |
| | | Price of the line, on questions the model is known to be able to answer: no false refusal when all passages are right; **8.7 %** when two of five are near misses (2.2 % without the line). Over *all* questions with right passages it answered 79.3 % in place of 91.7 % |
| | | Thinking step by step: 41.6 to 37.8 %, little help |
| Zhou | 7B | Ten near misses, no right one: it refuses 36 % of all questions, and 35.5 % of those it knew the answer to. One right among ten: no refusal |
| Bennani | 8B | "NONE" from about 30 % at 500 tokens to about 11 % at 10,000. Not split into right and wrong refusals |
| Joren | 27B and larger | With passages that are not enough, models are wrong more often than they refuse. The smallest does worst |
| RefusalBench | 0.5B to 72B | Finer refusals (which fault is it?) are hard for all. Qwen1.5 stays under 17 % at every size. *Missing information* is the easiest kind |
| Pandey | 1.5B, 7B | Of its failures *with* the answer there, 20 and 24 % were refusals |

**When small readers refuse rightly:** when they are told to, and nothing in the list has the look of an answer.
**What makes them answer wrongly:** a passage that states a value of the right kind for the wrong thing, plainly: the older file, the other boat, the other year. Setiawan's words for the refusal line are "a sufficiency check, not a conflict check". **A folder of a person's own files is full of such pairs** *(reasoning)*: drafts, last year's list, two like bills.

Setiawan's near-perfect refusals and Amiraz's costly near misses do not clash. His near misses state no value that fits; hers were picked because models fall for them.

## What the engine can serve today, and what would be new

Held against [the tool protocol](../../tool-protocol.md) and the request and result schemas. **A list, and no proposal.** "Today" says that a host can do it now, not that it does.

| Finding | Today | Would be new |
| --- | --- | --- |
| A short list for a small reader (2) | `top_k` 1 to 100, 5 when not said. The host picks | A cut by relevance ([HYP-7b](hyp-7b-on-fresh-questions.md) studies one) |
| Order matters little (3) | Best first. A host can turn it round | Nothing needed |
| Near misses (4) | `path_prefix` and `roots` narrow the field; each result has its score and the parts of its rank | A signal that evidence is weak. [S6-T83](../../tasks/S6-T83.md) tried rules for one; none met its bar |
| Exact copies (5) | `collapse: "exact"`, and `also_in` names the other places. Off unless asked | Nothing for exact copies. Near-copies are refused by name |
| A second place in its own words (5) | Kept: only equal text folds. `both` gives each file one place unless `per_file` asks for more | A mark that two results state one *fact*. The engine cannot know this from words |
| Exact and alternate both reach the reader (6) | Yes: other forms count at half weight; misspellings are tried only when nothing holds the word. `warnings` tell for each *query* that a word was widened | For each *result*, whether it matched by the word itself or another form. Under `both` and `filename`, `match_sections` lists the matched terms; under `content` nothing does. A request for exact matches alone: no field for it |
| Whole sentences (7) | A cut hit can be read back whole: `read_span` with lines round it, `read_chunk`, `outline` | Neighbours sent along ([S6-T82](../../tasks/S6-T82.md) measured, not built) |
| Source shown (8) | Path, lines and heading path with every result | Nothing needed |
| Date shown (8) | Not in a search result. `profile` has a file's dates | A date in each result; a statement that a file is superseded |
| Refusal (9) | `query_term_unmatched` says that a word is nowhere. `truncated` and `pending_files` say that the search was not whole. An empty list is said not to be proof of absence | A warning for the dangerous case, *every word is there and nothing answers*. None known |

**The plainest gap for the maintainer's point:** under `content`, a host cannot tell the reader, or itself, which results came by the question's own words and which by another form.

## What HYP-10 could add: a proposal for the maintainer

**The registration's own rule stands in the way of any change** to its sentence, arms, sets, marks and bars, and lets only the harness's side be mended before C0 is frozen. Nothing below touches those. All of it is counting, **shown and never judged**, over calls HYP-10 makes anyway. No new model call.

| | Shown for the *today* arm | Why | How |
| --- | --- | --- | --- |
| a | How many passages were handed over, and the place of the first right one | Sections 2 and 3 | From the ledger and the marked lines |
| b | Cases in which a handed passage holds one of the case's *wrong values*; right, wrong and refused, with and without | Sections 4 and 9: the strongest published harm | C0 already asks for wrong values |
| c | Of the wrong answers, how many give a value that stands in a handed passage | Echo, as in Setiawan | A text match by the page's own rules |
| d | *I do not know* although every fact was handed over | The price of the refusal line | Both parts are already judged |
| e | Whether the right passage holds the question's own words, only other forms, or neither; right answers for each | Section 6, the maintainer's point | A fixed word rule, written before the run |
| f | Exact copies, and second places of a fact, among those handed over | Section 5 | Text match; needs C0 to mark second places |

**Two ways.** (1) A dated section in HYP-10 before C0's freeze. HYP-6 has a precedent for figures printed beside a verdict; but this goes beyond the letter of HYP-10's rule, so it needs the maintainer's word. (2) A page of its own, fixed before the run, that reads HYP-10's ledger afterwards. HYP-10 stays untouched. **I recommend (2)**, with a to e, and f only if C0's writers mark second places anyway.

**A warning on size.** 144 cases decide. Split in three, a group has about 48, and a share of a half is then known to about ± 14 points *(arithmetic)*. These tables can suggest the next trial. They can prove nothing.

**Trials for later, each with its own registration,** and only if HYP-10's sentence stands: lists of 2, 5 and 10 for the same reader; copies folded and freed room used; exact matches alone against exact and alternate together.

## Not found

- Any study that varies number, order or copies for **Qwen3 4B**.
- Any study of **alternate-term matches as such** (other forms, synonyms, widened questions) followed through to a small reader's answers. One search was made for this.
- A reader of 4B or less behind a list cut by a **word-match score**.
- One passage cut mid-way, with a small reader.
- Dates or sources shown to a reader of 4B or less, with figures.
- **Tamil**, or files of one person, in any of these studies. Nearly all ask encyclopedia questions in English; Chernov's are Russian, and part of Zhou's are Chinese.

**Met and not opened:** Hutter and others (ECIR 2025) on the size and number of pieces. **Fetched, looked into and not used:** seven that spoke to other questions, among them one on typing the conflicts between sources, one on textbooks cut in different sizes, and one more way of cutting a list whose answers come from no small reader that I could see. The paper of Chiang and Lee was fetched as a PDF that I could not turn into text, so only its abstract is used.

**The searches,** one general service, 31 December 2026, thirteen in all: small models and the number of passages (twice); the distracting effect; place in the list; small models refusing; copies and near-copies; best number for 1B to 4B on a device; source and date shown; wording of passage and question (twice); piece size and cut passages; widened questions and the final answer; cutting by a relevance score. None named this project or a person connected with it. The service's summaries were used only to find pages.

## Least certain

1. **That any figure here holds for our reader.** It is newer than most of these models, and Qwen models were the exception twice: Qwen2.5 did not mind more documents (Levy), and Qwen2.5 7B gained from ten.
2. **Section 6.** The four studies stand near the question and not on it. The last two rows are of other and older models.
3. **Recent preprints carry much of this:** Ross for copies, Repantis for BM25's near misses, Ahmed for dates. No second group was seen to repeat them.
4. **Questions here have short answers.** A summary or a list from many files may want the opposite: more passages.
5. The four-bytes-a-token rule behind "roughly 1,500 tokens".
