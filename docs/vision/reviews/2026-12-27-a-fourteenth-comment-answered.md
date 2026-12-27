# A fourteenth comment answered: small words that carry the meaning, a model as a second index, and what an answer does not prove about the index

**Status: Proposed; nothing here is adopted, and nothing is registered.** Written 27 December 2026 for [S8-T42](../../tasks/S8-T42.md) by Claude Opus 5.6. The comment is [kept here](2026-12-24-purpose-bounded-evidence-search-comments.md), comment 14. *The page* is [HYP-8](../research-track/hyp-8-a-small-layer-of-meaning.md); *the plan* is [the text search plan of 22 November](../../plans/2026-11-22-text-search-implementation-spec.md).

**Whose a figure is:** *(comment)* is the comment's. *(page)* stands on a page of this repository. *(worked again)* was run here on invented questions, outside the repository. *(arithmetic)* is worked out here. *(code)* was read in the source. *(reasoning)* is none of these.

## In short

A *function word* is a small word such as *the*, *of*, *not* or *before*. On one of our three test sets, leaving these words out of the question made the search clearly better. A reviewer warns that some of them carry the meaning, and says what to try next.

| | What was said | Is it right? | What follows, and where |
| --- | --- | --- | --- |
| **0. The results** | It agrees with our corrected readings | **Right.** Every figure is one our rulings give | Nothing |
| **1. Small words** | Dropping them can turn two opposite questions into the same one: 2 of its 7 pairs with our short list, 6 of 7 with the long one. Try a lower weight instead, and protect the words that matter | **Right about the pairs** *(worked again)*. The proposal is sound, but the questions to try it on do not exist here | A sketch of what would have to be fixed first. **One question for the maintainer** ([VQ-384](../open-questions.md)) |
| **2. A small model** | The model is small, but what it stores for each passage is not. So no required second index; if a host wants the model, let it re-order our first results | **Right.** Nobody has asked for a required one. The re-ordering has not been tried | What a comparison would have to fix. A clause in [VQ-381](../open-questions.md) |
| **3. Version 0.14.5** | An empty answer does not prove that the index files are undamaged | **Right, and it holds for every answer,** not only an empty one. No page of ours says so | Two sentences proposed for one page. The orchestrator rules on them |

**Four things we found beside the comment:**

- **The rule in our own plan would not help.** It drops a word only if another remains, never inside quotes, and always says so. It prevents none of the comment's six collisions *(worked again)*. Leaving six words off the long list (*no, not, before, after, all, any*) prevents all six.
- **Our search already ignores the order of words.** "Trains from Arlen to Brisk" and "trains to Arlen from Brisk" are one question to it today, with nothing dropped.
- **Telling two questions apart is not understanding them.** Today *not* is one more word to look for. It never excludes a passage.
- **Dropping a word changes more than its weight.** It also raises the score of file names that match the rest. Which of the two made the gain is not known.

**What stays the maintainer's:** whether there is such a trial, in which form, and who writes its questions; and any further run with the models.

## Point 0: the results

Held against [S8-T40](../../tasks/S8-T40.md), rulings 36 to 50, and [S6-T79](../../tasks/S6-T79.md), as merged. *nDCG@10* is a mark from 0 to 1 for how well the first ten results are ordered. All figures in the table are *(page)*.

| The comment | The rulings | |
| --- | --- | --- |
| Leaving out the long list gives +0.0944 on the generated text set | The same; interval +0.0365 to +0.1637; 19 questions rise, 4 fall | **Agrees** |
| "roughly the English bar's gain" | The English model alone: +0.0873 there | **Agrees** |
| "no clear commerce advantage" | −0.0011; interval −0.0039 to +0.0012 | **Agrees** |
| "not an analyzer approval" | A control, run to explain a gain | **Agrees** |
| A first find saves 18.88 ms | The orchestrator's timing: 52.20 − 33.32. The tester had 53.98 and 33.99 | **Agrees** |
| The saving is used up "near 100 repeated finds" | At about the 100th repeated find | **Agrees, and says less:** for a question it is the 84th to 91st |
| "current label-set checks may suffice without a new cache" | From [our thirteenth answer](2026-12-26-a-thirteenth-comment-answered.md): read in the code, not tried | **Agrees;** "may" is the right word |

**What it leaves out:**

- The short list gained too: +0.0455 (interval +0.0039 to +0.0915).
- The long list is the one the choosing half favoured (+0.1143 there, against +0.0697).
- The text set is generated, and has 75 judging questions. Both lists are English.
- On questions about the current copy of a file, the long list loses: 0.388 to 0.315, on 4 questions.

**No sentence of the comment would change a figure or a mark.**

## Point 1: small words that carry the meaning

### The pairs, made again

I put each question through the program's own reader of words (`core.tokenize`) and its two lists: 33 words, and 80. *Same* means that the two questions keep the same set of words. The last column is the plan's rule, with the long list.

| Pair | As typed | Short list | Long list | Plan's rule |
| --- | --- | --- | --- | --- |
| **The comment's seven** | | | | |
| doors are open / are not open | differ | **same** | **same** | **same** |
| orders with receipts / with no receipts | differ | **same** | **same** | **same** |
| inspection before / after January 4 | differ | differ | **same** | **same** |
| products with / without batteries | differ | differ | differ | differ |
| all / any invoices paid | differ | differ | **same** | **same** |
| renew lease / do not renew lease | differ | differ, by *do* alone | **same** | **same** |
| find file named before / after | differ | differ | **same** | **same** |
| **Mine: small words at work** | | | | |
| ropes under 12 metres / under 21 metres | differ | differ | differ | differ |
| tents for 4 or more / or less | differ | differ | differ | differ |
| meetings since March / until March | differ | differ | differ | differ |
| the gate is open / isn't open | differ | differ | differ | differ |
| guests who paid / who never paid | differ | differ | differ | differ |
| can I cancel your order / can you cancel my order | differ | differ | **same** | **same** |
| who hid the lamp / where was the lamp hid | differ | differ | **same** | **same** |
| who keeps the lamp / where is the lamp kept | differ | differ | differ | differ |
| trains from Arlen to Brisk / to Arlen from Brisk | **same** | **same** | **same** | **same** |
| **Mine: quotes** | | | | |
| "to be or not to be" / "to be" | differ | differ | differ | differ |
| "not only paper" / "only not paper" | **same** | **same** | **same** | **same** |
| label says "do not open" / says "open" | differ | differ, by *do* alone | **same** | differ |
| **Mine: file names** | | | | |
| notes in will.txt / in can.txt | differ | differ | **same** | **same** |
| open the file the-who.md / who.md | **same** | **same** | **same** | **same** |
| **Mine: nothing but small words** | | | | |
| who am i / what is it | differ | differ | differ | differ |
| to be or not / to be | differ | differ | differ | differ |
| **Mine: Tamil** | | | | |
| the door opens / does not open (an ending) | differ | differ | differ | differ |
| the door opened / did not open (a word) | differ | differ | differ | differ |
| harvest before / after the rain | differ | differ | differ | differ |
| **Mine: a control, where *same* is right** | | | | |
| where is the lamp / find the lamp | differ | differ | **same** | **same** |

**The count** *(worked again)*. The comment's seven: 2 under the short list and 6 under the long, as it says. My twenty: 3 and 8. But 3 of mine are the same as typed, before anything is dropped. So dropping adds none under the short list and 5 under the long, one of them the control.

**What a collision shows.** The kept words are equal, so every ranking made from them gives both questions the same list.

**What it does not show:**

- How often people ask such questions, or what it costs them. Nothing was ranked.
- That the two are told apart *well* when they differ. They only get different scores.
- That a pair which differs is safe. *Without*, *never*, *less*, *since* and *until* survive only because neither list happens to hold them. The Tamil pairs survive because both lists are English.

**One sentence of the comment says more than is there:** that dropping "erases the constraint". In a ranked question no word is a constraint. A passage can come first without holding *not*. Only `find` requires its words.

### What today's engine does with such a word

- **It is weighed like any other word, by how rare it is** among the passages the asker may see ([`scoring.zig`](../../../zig/src/core/scoring.zig), `bm25Contribution`). In 1,000 passages, a word held by 900 weighs 0.11 and a word held by 5 weighs 5.20 *(arithmetic)*. So a common word already counts for little in the text.
- **In the file name it counts for more.** That part is multiplied by the share of the question's words that the name holds ([title field](../../title-field-v1.md#the-score)). If a name holds three of five words, the share is 0.6; with the two small words dropped, it is 1 *(arithmetic)*. The same page lists small words in names as a known weakness.
- **Nothing is dropped, and nothing is reported as ignored.** There is no list of such words in the engine, the Python reference or the contracts. The warning `query_term_ignored` exists only in the plan.
- **It may be read as a misspelling.** A Latin word of five letters or more that no passage holds is tried in near spellings ([fuzzy-v1](../../fuzzy-v1.md)). *Where* and *before* are long enough.
- **Order and repeats do not count.** Each word is scored once ([`lexical_build.zig`](../../../zig/src/core/lexical_build.zig), `resolveTokensTraced`).
- **Quotes mean nothing in a ranked question.** In `find`, a quoted question is a phrase: its words must stand side by side and in order, small words too ([`find.zig`](../../../zig/src/core/find.zig)).

**What a caller can say about a word today** (contract 2.13.0):

| | Required | Phrase | Another word will do | Weight | Protected |
| --- | --- | --- | --- | --- | --- |
| [`search_knowledge`](../../../contracts/tools/search_knowledge.request.schema.json) | no | no | no | no | no |
| [`find`](../../../contracts/tools/find.request.schema.json) | all of them | yes | no | no | no |

The draft specification has more. A plan there can mark a group of words as `must` or `should`, and give each word a weight ([part 4](../spec/04-plan.md), SPEC-PLAN-08 and -10). So a lower weight already has a place in it. "Must not hold this word" has none ([VQ-101](../open-questions.md)).

**What the trial's control does** (`today_without` in `scripts/research/small_layer.py`). It takes the listed words out *before* today's ranking sees the question. If none would remain, it leaves the question as typed. So the words' weight, their part in the share of the file name and their near spellings all go at once. It reports nothing, knows no quotes, and has English lists only. The comment describes it rightly.

### Against the plan of 22 November

The plan's step H5, item 7, would drop listed words "only when at least one other word remains", never a quoted one, and report each. It calls this "the oldest trick and the one most often regretted", and asks whether that rule is protection enough (H5-Q2). It is not built.

| The plan's rule | Which pairs it saves *(worked again)* |
| --- | --- |
| Only when another word remains | The two made of nothing but small words. The control does this too |
| Never inside quotes | *label says "do not open"*. A ranked question would first have to read quotes |
| Always reported | None. But in each collision that dropping causes the two reports differ, so a careful reader could see it |

**It saves none of the comment's six.** The plan does not say which words are on the list, and that matters more. With *no, not, before, after, all, any* taken off the long list (74 words remain), all seven of the comment's pairs differ *(worked again)*. Of mine, *can I / can you*, *who hid / where was*, *will.txt / can.txt* and the control stay the same.

### A sketch: what a registration would have to fix before any run

*This is a sketch. It is no hypothesis page and has no number. Nothing in it is decided.*

1. **The sentence a run could refute.** For example: "On fresh English questions, a lower weight for listed words gains at least 0.01 in nDCG@10 over today, and does no worse than today on pairs of opposed intent." The 0.01 is the page's margin.
2. **The arms.** Today. The hard drop, as a control only. One lower weight.
3. **What "lower weight" means here.** One factor between 0 and 1 for each listed word: 1 is today, 0 is the drop. It needs a floor above 0, a fixed list with a version, and a rule for the share of the file name: does the word count there whole, or by the factor? An arm that changes only the share would show which of the two makes the gain.
4. **Protection.** A protected word keeps its full weight. The host would have to say *which place* in the question it means and *what kind* it is: denial, time or comparison, quantity, quote, identifier, file name. No contract has words for that. So a first trial could use it on invented cases only.
5. **What is kept and shown.** The question as typed, the analyser's version, the list's version, and each word whose weight was lowered. No filter is widened, and no two questions are called the same.
6. **The pairs.** Opposed questions where both senses are in the files; where only the wrong one is; where neither is; and where a small word is a file name or a code.
7. **Two labels for each passage, from the start.** Is it on the subject? Does it support, contradict or leave open what was asked? Count by passages and not by answers, with [the thirteenth answer's list of cases](2026-12-26-a-thirteenth-comment-answered.md).
8. **The marks of cost.** Time for a question; no new byte in the index; exact controls (numbers, names, quoted phrases) unchanged.
9. **The material.** Fresh questions and sources, by someone who has not seen the lists. **None is on this machine; they are the maintainer's to give.** On the 208 judging questions of S8-T40's text and commerce sets, a gain of +0.0457 had an interval from +0.0161 to +0.0755 *(page)*, about 0.03 to either side. A gain of 0.01 needs far more questions than that, or stays open *(reasoning)*.

**What the three sets of S8-T40 can say about it: nothing that counts.** The long list was already seen on the choosing half. The judging half is judged. The generated set was not written with opposed pairs, so it cannot show the harm the comment names. At most the sets could show that something breaks.

**VQ-383 is a separate matter,** as the comment says. It is about word endings in Tamil, and these lists hold no Tamil word.

## Point 2: a model as a second index

### The figures

All *(page)*, from S8-T40.

| The comment | Whose, and what the page says | |
| --- | --- | --- |
| Weights of 850,656 and 26,162,584 B | The orchestrator's, at the download | **Agrees** |
| Entries on commerce of 160,644,580 and 819,436,876 B; 1.64 and 8.34 times the engine's index | The builder's cost table | **Agrees.** That is about 3,736 and 19,059 B for each of 42,994 passages *(arithmetic)* |
| "uncompressed research entries" | 8 bytes an entry, not packed | **Agrees.** No smaller form was tried |
| 3 and 2 right passages come from outside today's first hundred | Rulings 41 and 49, for the list joined *by place* | **Agrees, and says less:** used *alone*, the models bring 53 and 55 |
| "the number-question scores fall" | 1.000 to 0.917 and 0.954, by place | **Agrees.** It is 8 questions of one set |
| "Both commerce intervals include zero" | +0.0219 (−0.0037 to +0.0490) and +0.0223 (−0.0035 to +0.0496) | **Agrees** |
| 44 of 75 text and 65 of 89 Tamil questions hold a word no passage has | Ruling 17 | **Agrees, and says less:** in only 27 of the 44 is such a word outside the long list |

**What it leaves out,** both *(page)*:

- By place, the models do gain over their sets together: +0.0457 and +0.0576, with intervals above 0.
- Against today *without the long list's words*, the English model by place gains nothing: −0.0009 over text and commerce (ruling 49). That speaks for the comment's order: small words first.

### "No required second index in the embedded engine"

**We agree, and nothing on our pages asks for one.** HYP-8's answer is to leave ranking by words as it is and let a host bring a model. [Vectors supplied by a host](../../requirements/cap-21-host-supplied-vectors.md) is a proposal and not approved. [VQ-381](../open-questions.md) is about something else: what the engine learns from the user's own files. A host can join two lists today without any change of ours. The comment asks for no more than that, and its re-ordering asks for less than host vectors do, since nothing is stored.

### Re-ordering the first K results: named, and not run

**What it is.** The engine gives its first K results by words. The host puts those K passages and the question through its own model, and changes their order. Lines, rights and generation stay the engine's. `search_knowledge` gives at most 100 results, so K up to 100 needs no change.

**What it cannot do.** It cannot bring back a passage outside the K. If the right one is not there, no order helps.

**What ruling 41's counts suggest.** By place, only 3 and 2 right passages came from outside the first hundred. Ruling 48 says it so: by place "reorders and finds almost nothing new". A re-ordering of 100 might then keep much of it. It would give up most of what the models found *alone*.

**What they do not show.** Any gain from re-ordering; anything about K of 20 or 50; how much one passage is worth. The counts are of passages, and joining by place uses the model's places over *all* passages, which a re-ordering never sees.

**On ruling 17 the comment is right in what it concludes, but not in why.** The ruling limits only the form where the model stays behind a fence. A re-ordering reads the whole question, so it could use a word that no passage holds. What limits it is its pool. That it helps such questions is shown nowhere, so it should not be credited with it.

**What a comparison would have to fix first:**

- **Fresh material to choose K on,** apart from the material that judges it.
- **The arms:** words alone; words without small words; the second list joined by place; the re-ordering. All with the same limit of passages or bytes.
- **How it re-orders:** by the model's score alone, or joined by place within the K.
- **What is lost:** how many right passages lie outside the K, shown beside every gain.
- **Exact controls:** questions about numbers, and in the text's own words.
- **The cost for each correct answer that is backed by its source:** the host's memory with model and runtime, load time, working space, bytes read, the first and later questions, a repeated question, a changed file, a right withdrawn. None of these was measured.
- **When a wider search is worth it** for questions whose words are not held. Only if measured.

The kept records were not opened for this page, and no new form was worked on the judged halves: that would be judging again. Any further run with the models is the maintainer's. The comment asks for no download and no large run.

## Point 3: what 0.14.5 no longer refuses

### The sentences

| The comment | What the pages say | |
| --- | --- | --- |
| Two calls refuse fewer changes made to lists after the open | S6-T79, rulings 24, 34 and 35, and [the changelog](../../../bindings/dart/search_simpli/CHANGELOG.md): the same | **Agrees** |
| Generations that never change make this irrelevant | The engine never rewrites a published file; it writes new names | **Agrees** |
| "No difference for damage present at open was reported" | Ruling 35: none is touched | **Agrees** |
| A *successful empty result* is no check of integrity | No page says it | **Right, and too narrow:** no answer is one, empty or not. The answer of `roots` is not empty. 0.14.4 already read only the question's own lists for someone who sees everything |

### What our pages already say of each ask

| The ask | Where it stands |
| --- | --- |
| Keep generations outside synced folders | [The lifecycle page](../../generation-lifecycle.md#names-that-belong-to-no-generation): an index "must not live in iCloud Drive", nor in any folder a tool syncs during a write. [The design for moving an index](../design/moving-an-index.md) goes further: never in a synced folder |
| Publish only through the writer | [The single-writer rule](../../generation-lifecycle.md#single-writer-rule), and [the rule for a host](../../generation-lifecycle.md#files-under-a-mapping-s6-t35): never rewrite an index's files in place while a handle is open |
| No checksum of everything at each question | The lifecycle page: the checksum "runs once, at open". Nobody proposes more |
| Sync source documents, not index bytes | In substance the same two places. The short form is the comment's |

**What happens to a file changed under an open handle** was measured on macOS only, on one machine: the answers stayed the same. For Linux and Android the page speaks from the manuals.

**Whether each host's adapter follows these rules was not checked.**

### Where a reader would look, and what is missing

A reader who asks what an empty answer proves would open [the contract of the result](../../../contracts/tools/search_knowledge.result.schema.json). It says "Empty is not proof of absence". That is about files not searched, and not about damage. [The draft specification of the answer](../spec/06-answer.md) keeps "nothing matches" apart from "nothing was found in what answered", and does not speak of damage either. The design for evidence says that a damaged section fails the open, or the reading of a span, as a whole. **None of them says that an answer is no check of the files.**

**Proposed** (the orchestrator has since put the first sentence there, in the page's own words: [S8-T42](../../tasks/S8-T42.md), ruling 13)**:** for [the lifecycle page](../../generation-lifecycle.md#files-under-a-mapping-s6-t35), section "Files under a mapping", directly after the paragraph "The rule for a host".

> An answer is no check of the index: the documents and lexical files are compared with their checksums once, at the open, and a later call reads only the lists it needs, so an answer from an open handle, empty or not, does not show that the files are still as they were published. A new open compares those two files again; the other files are compared when they are next read.

That page holds the rule this belongs to. A later contract of evidence can point to it.

### S6-T80

Read on its own branch; it is not on `main` yet.

- **"Stop if the first recorded behaviour differs":** it is the first item of that task's stop list.
- **"Keep tests of integrity and rights apart from counters of cost":** its rulings 2 and 3 test refusals and counts of files; its ruling 4 reads counters only to see a decision of cost. Nothing needed is missing.
- **One thing worth naming to its builder.** An existing test in `first_calls_test.zig` holds a count of walks and a refusal together, and the count is checked first. If the count fails, the refusal is not reached. The new tests of refusals should stand alone.

## The comment, statement by statement

| Statement | |
| --- | --- |
| Agrees with the corrected readings; 18.88 ms; about 100 finds | **Agree** (point 0) |
| L80 +0.0944, no clear gain on commerce, no approval of an analyser | **Agree** |
| `today_without` drops every listed word, or none if none would remain | **Agree** *(code)* |
| What the two lists hold | **Agree** *(code)* |
| 2 of 7 and 6 of 7 | **Agree** *(worked again)*. One pair differs under the short list by *do* alone |
| No later ranking on the same words can tell the two apart | **Agree** |
| A counterexample to dropping without condition, not to the gain | **Agree** |
| Lower weight for words not protected; protection by the host | **Sound;** untried, and needs words in a contract |
| No guessing of syntax or language in the core | **Agree;** a list of English words is itself a choice of language, so the caller must know which list ran |
| A lower weight "is already a useful control" | **As an arm, yes.** None exists yet |
| *Less influence* is not *erasing the constraint* | **Half.** The first is right. In a ranked question there is no constraint to erase |
| VQ-383 (b) is sensible and separate | **Agree;** still the maintainer's |
| The cost figures; 3 and 2; numbers fall; both intervals hold 0 | **Agree** (point 2) |
| No required second index | **Agree;** it is what stands |
| Re-order the first 20, 50 or 100 | **Sound;** not tried |
| Do not credit a re-ordering with words not held | **Agree,** for another reason |
| No download, no large run, no change of format | **Agree** |
| Two calls refuse fewer changes after the open | **Agree** |
| An empty result is no check of integrity | **Agree,** and no answer is |
| Outside synced folders; only through the writer; no checksum at each question | **Agree;** our pages say so |
| S6-T80 as tests only, with its stop | **Agree** |

## What this agreement is worth

The comment is written by a model, and so is this page. We read the same pages, so we can share a mistake that stands on them.

**Not checked.** That a lower weight gains anything. That re-ordering gains anything. How often people ask opposed questions. That the engine's code, run on these pairs, gives equal lists: I read the code and ran only the Python reader of words. The hosts' adapters. Linux and Android.

**Least certain.**

- That most of the gain by place is a new order of what words had found. It rests on counts of passages, not of gain.
- That the six words are the right ones to leave off. They are the comment's six; my own pairs show that others matter too.
- My Tamil pairs. They test only that English lists touch no Tamil word. Someone who reads Tamil should judge them.
