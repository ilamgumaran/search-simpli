# A fifteenth comment answered: choosing passages that complete each other, under a strict limit of bytes

**Status: Proposed; nothing here is adopted, and nothing is registered.** Written 27 December 2026 for [S8-T43](../../tasks/S8-T43.md) by Claude Opus 5.6. The comment is [kept here](2026-12-24-purpose-bounded-evidence-search-comments.md), comment 15.

**Whose a figure is:** *(comment)* is the comment's. *(page)* stands on a page of this repository. *(worked again)* was run here on invented records, outside the repository. *(arithmetic)* is worked out here. *(reasoning)* is none of these.

## In short

A search gives a list, best first. A program that hands passages to a language model often has room for only a few. The first few may all say the same thing. A reviewer proposes a small *planner*: the calling program (*the host*) says which things it needs (*slots*) and which passage serves which (*labels*). The planner then picks the passages that serve the most slots within the limit, and says which slots are left empty.

| | What was said | Is it right? | What follows, and where |
| --- | --- | --- | --- |
| **0. The results** | It repeats our two latest measurements | **Right.** Every figure is ours. One conclusion drawn from them goes further than they do | Nothing |
| **1. The planner** | Choose passages by the slots they fill, not by rank alone | **Sound, and half of it is already on our pages.** New are the host's label for each passage, and the exact choice | The host has the passages before it can label them, so it can also choose. No change to the engine is needed to try it |
| **2. The proof** | The choice is the best possible, and cheap for few slots | **Right, if the costs simply add up.** In our own design for joined passages they do not | Nothing to mend |
| **3. The test** | On 2,000 invented cases the exact choice beats filling in order in 1,874, and a simple greedy choice in 67 | **Right** *(worked again)*. About two thirds of the lead comes from the labels, and under a fiftieth from being exact | If it is ever tried: the greedy choice first |
| **4. A fresh trial** | Write new notes and questions, and compare | **Right that new material is needed.** None is here | A sketch below, and **one question for the maintainer** ([VQ-385](../open-questions.md)) |

**Three things we found beside the comment:**

- **Three rules for a first passage that is too large now stand side by side,** and they differ: ours for a budget, our design's, and the comment's ([below](#a-first-passage-larger-than-the-limit)). None is adopted here.
- **Our design has already refused to choose by "best filling of the budget",** because a small change of the limit changes the whole packet. The comment's own example shows it: one more byte, and the passage chosen first is gone.
- **The test takes the labels as given and right.** Who gives them, and how often they are wrong, is the real question, and no figure bears on it.

**What stays the maintainer's:** whether the set of new questions already planned is widened to serve several trials at once, and who writes it. Also whether a caller that cannot cut its own answer matters, which [S6-T82](../../tasks/S6-T82.md) already asked.

## Point 0: the results

Held against [S6-T82](../../tasks/S6-T82.md) (rulings 17 to 30) and [S6-T83](../../tasks/S6-T83.md) (rulings 15 to 26), as merged. All figures are *(page)*. The four columns are always: names and content as typed, the same as query words, content only as typed, the same as query words. A *neighbour* is the piece of a file just before or after a result.

| The comment | The rulings | |
| --- | --- | --- |
| All 18 rules missed the bar | None meets it in any column, on either half | **Agrees** |
| The no-answer cases are too easy: a question whose words are all present, and its answer not, is not covered | Each of the twelve holds a word that no file has (ruling 18) | **Agrees** |
| Neighbours of the first result: 7, 11, 3 and 6 more complete answers of 169, for 113, 156, 105 and 135 bytes | The same (ruling 25). The bytes are passage text, a mean for each question | **Agrees** |
| "post-hoc candidates, not an independent result" | "a candidate, not a result" | **Agrees** |
| "Fetching all neighbors is much dearer" | 1,031, 1,343, 1,154 and 1,389 bytes, for 13, 13, 6 and 8 answers | **Agrees:** about 9 to 11 times the bytes *(arithmetic)* |
| 0.14.6 is useful; S6-T85 is rightly tests only | A judgement. S6-T85 is on its own branch and is not held here | Not checked |
| "not shipping" a broad removal of small words | Nothing of the kind is in the engine. Whether to try a lower weight is [VQ-384](../open-questions.md) | **Agrees with today's state.** It is not a decision taken |
| "S6-T83's failed proxy is why explicit coverage beats guessed strong/weak" | The eighteen rules failed. No one has compared them with declared slots | **Says more than is shown** |

**What it leaves out:**

- 90, 99, 96 and 108 of the 169 questions gain no byte from the first result's neighbours.
- With at most three results from one file (`per_file` 3), the first result's neighbours add only 3 and 6 answers under names and content.
- A caller already has one signal: the warning that a word of the question is nowhere (`query_term_unmatched`). It marks all twelve no-answer questions. It also marks 70, 39, 83 and 53 complete answers (of 109, 127, 120 and 137), and no question whose every word is in the folder.

## Point 1: the planner

### What our pages already hold

| Page | What it holds |
| --- | --- |
| [The outside reading of 24 December, section 5](2026-12-24-research-design-extension.md#5-pack-evidence-by-task-coverage-rather-than-score-alone) | **The nearest.** Goals that a host declares; a state for each goal (no candidates, filtered, left out by a limit, search not finished); a greedy choice by goals still unmet. "Do not promise optimal set cover". Our [answer](2026-12-24-research-design-extension-answered.md) neither adopted nor refused it |
| [The design of the evidence packet](../design/evidence.md) | One to eight questions in one call; a limit on passage text; each piece names the questions that brought it; counts of what was left out, and why. Not built (steps C2 and C3) |
| [Evidence-pack replay](../../evidence-pack-replay.md) | An offline tool. On 44 tuning cases it compares taking passages until one does not fit, skipping that one, and also skipping repeats. Skipping recovered no further complete case. That data holds no repeats, so nothing is known about them |
| [The companion proposal](../../proposals/s7-t5-evidence-and-answer-replay.md) | A comparison at one limit of bytes, with what was left out reported apart. It binds nothing |
| [The plan for local context, S7-T5](../../plans/2026-12-06-local-context-retrieval-plan.md) | One vocabulary for what was searched and what was not, and a limit in bytes as a field. A draft that is still to come |
| [S6-T82](../../tasks/S6-T82.md), rulings 19 and 26 | A limit of bytes in the engine is worth something only to a caller that cannot cut the answer itself, apart from the transfer it saves. Advice: not now |
| [Purpose-bounded search, answered](2026-12-24-purpose-bounded-evidence-search-answered.md) | A state for each thing required, where it can be counted. Whether evidence is *enough* is judged by a model or a person, and not by the engine |
| [The sources on stopping, section 6](../research-track/sources-4-stopping-and-sufficiency.md) | Its reading of HALT: a list of obligations with a state for each is the host's work in this design |

### What is new in the comment

- **A label for each candidate, given by the host.** On our pages a passage only names the question that *found* it. That says nothing on whether it answers it.
- **The exact choice:** a table over all sets of filled slots, with a proof.
- **"Complete" as a narrow word:** every *declared* slot has a passage in the packet, and no more is claimed. In our design `complete` means something else: every known file was searched. If both are ever built, they need two words.
- **Three states with these edges:** filled; a passage exists but does not fit; not established. The second and third are close to the states of 24 December.

### What our design refused, and the comment's own example

[The design](../design/evidence.md#alternatives-refused) refused "best filling of the budget": "A few bytes better filled, and a small change of the budget changes the whole packet." It fills in order instead, so that any beginning of the list is a usable smaller packet.

The comment's example has three passages: A fills slots 1 and 2 for 3 bytes, B fills 1 and 3 for 4, C fills 2 and 4 for 4. Worked by hand *(arithmetic)*:

| Limit | Best choice | Slots filled | Bytes |
| --- | --- | --- | --- |
| 7 | A and B (or A and C, which costs the same) | 3 | 7 |
| 8 | B and C | 4 | 8 |

At 7 bytes A is in every best packet. At 8 it is in none. **So the refusal's reason holds here too.** But what is gained is another thing. The design refused a few bytes better *filled*; here one more *slot* is filled. The page did not weigh that, and it is not weighed here.

### Host or engine: where the line falls

Whoever labels a passage has already received it. So the host can also choose.

| | Who can do it |
| --- | --- |
| Say which slots are needed, and which passage serves which | The host, or a model or person behind it |
| Choose, by greedy or by table | The host, from today's answers. `search_knowledge` gives up to 100 results with path, lines and text |
| Know what a passage costs in the prompt | The host, better than the engine: it writes the prompt |
| Match exact words | Both. The host can look in the text it received |
| Hold rights and filters | **Only the engine,** at the moment of the answer |
| Hold all parts to one state of the index (one *generation*) | **Only the engine, within one call.** Over several calls a host can compare the generation each answer names, and ask again |
| Give exact places in a file | **Only the engine** |
| Choose from text it has not sent, such as neighbours | **Only the engine.** The host can fetch them by further calls, if the index keeps the source |
| Hold the answer's true size under a limit *before* sending | **Only the engine** |

**The smallest thing that would have to be the engine's:** one call, for a caller that cannot cut, which takes several questions or exact anchors under one scope and one generation, uses only exact matches as labels, holds a hard limit, and says what was left out and why. That is close to step C3 of the design with a limit on the whole answer. Whether it is wanted is not argued here.

### "A match of words is never support"

**Agree, and our pages say the same:**

- [Our thirteenth answer](2026-12-26-a-thirteenth-comment-answered.md): a result claims a place in a file and a score, and no meaning.
- [The draft specification of the answer](../spec/06-answer.md), SPEC-ANSWER-07: the evidence fields are words and counts, and do not prove that a document passes what a plan requires.
- [The contract of the result](../../../contracts/tools/search_knowledge.result.schema.json): "Empty is not proof of absence".

**One consequence the comment does not draw.** If the engine labels by exact match and calls the packet "complete", a reader may take that for support. The word would have to say *what* was matched.

### A first passage larger than the limit

The comment says that a mandatory first result "cannot override hard budget". Our pages hold two other rules. They differ, and **none is adopted here**.

| Rule | Where | What happens |
| --- | --- | --- |
| At least one result is always returned | [S6-T82](../../tasks/S6-T82.md), ruling 20: a condition on a budget that is not built | The answer goes **over** the limit: at 4,096 bytes on 2 and 5 of 169 questions, at 2,048 on 29 and 39 (names and content; none under content only) *(page)* |
| Nothing goes over the limit | The comment, as a bound for a trial that is not run | The answer can be **empty.** The measured budget worked so, and emptied 29 and 39 questions at 2,048 bytes. In 22 and 32 of them the first result was the whole answer *(page)* |
| A first passage that is too large is shortened around its best line | [The design](../design/evidence.md#the-packing-in-rules-that-have-one-reading), packing rule 4. Not built | Stays **under** the limit and is marked as cut. If the best line alone is too long, that passage gives no text |

Whether a first result may go over a hard limit belongs to the question of a budget field, which S6-T82 has put to the maintainer.

## Point 2: the proof and its limits

### Does it hold?

**Yes, for what it claims.** Take the passages one by one, and keep for each set of filled slots the cheapest way to reach it. The best choice either uses the newest passage or does not; both cases are looked at. A dearer way to the same set can be dropped, because whatever comes later adds the same slots and the same cost to both. With a finite list and costs that add, that is a full proof by induction. The correction of the limit for commas (a list of n items has n − 1) is right too.

The slots need not be independent for this, although the comment says "independent slots".

**Where it does not hold, or says less than it seems to:**

| Case | Why |
| --- | --- |
| **Passages that join** | In our design two touching passages become one, and the second costs only its new lines. Its worked case has a pick of 15 lines that costs 101 bytes, because it swallows two pieces already there. The cost then depends on what was chosen before. The comment says so itself: not for costs that do not add |
| **Other limits beside bytes** | A largest number of passages, or of passages from one file, must be part of the table's state, or the result is not the best |
| **Two independent sources for one slot** | A slot is filled or not. A copy adds nothing, so copies do no harm where one passage is enough. "Two sources that do not copy each other" cannot be said this way |
| **A slot filled by the wrong thing** | A slot such as "X and Y" could be marked filled by X from one file and Y from another. The table believes the label |
| **A passage that contradicts** | It is left out, unless contradiction is a slot of its own. The comment asks for that |
| **A good passage without a label** | It is never taken, even with room left. The comment's way back to rank order is for when there are no labels at all |
| **More slots than the bound** | Each further slot doubles the work. Nine slots and 64 passages are 32,768 steps, twice the bound *(arithmetic)* |

### Its example, by hand

Limit 8 *(arithmetic; the program gives the same)*. New slots for each byte: A 2/3, B 2/4, C 2/4. Greedy takes A. Now B and C each add one slot for 4 bytes. By order it takes B, at 7 bytes in all. C would make 11. So greedy fills **3 slots for 7 bytes**, and the table fills **4 for 8**, as the comment says.

### What the table costs at the proposed bounds

For 8 slots and 64 passages *(arithmetic; nothing was timed)*:

- **States:** 2⁸ = 256.
- **Steps:** at most 64 × 256 = 16,384. So the comment's third bound follows from the first two.
- **To find the chosen passages again:** one set of 64 bits for each state is enough, 2,048 bytes, with 1,024 bytes for the costs. **About 3 KB in all.** My program keeps the table so, and gives the same slots and bytes as the filing's.
- **Greedy, for comparison:** each pick fills a new slot, so at most 8 rounds over 64 passages, 512 looks.

The cost is small either way. It is no reason for or against.

**A word to keep apart.** The comment calls a packet made by the simpler way "labelled partial". That would mean two things: *some slots are empty*, and *not proved the best*. A greedy packet can fill every slot.

### The three papers

The filing confirmed this much, and I opened nothing. The first exists as cited (Information Processing Letters 70 (1), pages 39 to 45). The second is "Shifting from Ranking to Set Selection for Retrieval Augmented Generation", ACL 2025. The third exists as a preprint, "HALT: Verification-Aware Stopping for Retrieval-Augmented Search Agents"; its number in the proceedings is not confirmed. **Whether they say what the comment says of them is not checked,** apart from what our page on sources already holds of HALT, from a reading of about half.

## Point 3: the scratch test

### Is it reproduced?

**Yes** *(worked again)*. The filing wrote the test again from the comment's paragraph. I read that program against the paragraph, line by line: the random numbers and their single stream over both halves, the order of draws, the text whose length is counted, the limit, and the ties. It reads the paragraph rightly.

**One place can be read two ways.** Does the second draw of a slot also happen for the seven copies? With *no*, every figure of the comment comes out. With *yes*:

| Slots filled (complete packets) | Fill in order | Greedy | Table |
| --- | --- | --- | --- |
| Many copies, as the comment | 1,173 (0) | 3,731 (10) | 3,753 (10) |
| Many copies, second reading | 1,854 (0) | 4,107 (38) | 4,144 (39) |
| Mixed, as the comment | 3,305 (11) | 4,753 (194) | 4,798 (213) |
| Mixed, second reading | 3,277 (10) | 4,734 (184) | 4,776 (198) |

The table then beats the fill in 1,849 of 2,000 and greedy in 79. The picture is the same.

**Left open in the paragraph,** and without effect on any figure: which of two different sets wins when both fill the same number of slots for the same bytes.

**One thing the test does not test.** Hidden and old records are taken out before the choice. So "all packs met visibility and freshness checks" is true by the way it is built.

### Two additions, and a control

All *(worked again)*, by a program of mine, on the same invented cases. My *control* fills in order too, but skips a passage that adds no new slot. It uses the labels and does nothing clever.

**One passage alone.** The best single passage fills as many slots as the table in **9 of 2,000** cases. All nine are in the half with many copies, with two slots each. So as an arm it says little here. As a guard for greedy it is cheap.

**A random order** instead of the generated one; ten seeds; slots filled in 1,000 cases:

| | Generated order | Random order, mean (lowest to highest) |
| --- | --- | --- |
| **Many copies:** fill in order | 1,173 | 2,330.3 (2,307 to 2,354) |
| the control | 3,310 | 3,335.8 (3,323 to 3,349) |
| greedy | 3,731 | 3,731.0 (always the same) |
| table | 3,753 | 3,753 (always the same) |
| **Mixed:** fill in order | 3,305 | 3,282.3 (3,245 to 3,325) |
| the control | 3,884 | 3,894.9 (3,872 to 3,922) |
| greedy | 4,753 | 4,752.7 (4,752 to 4,753) |
| table | 4,798 | 4,798 (always the same) |

- **In the half with many copies the generated order is the worst one for the fill:** the seven copies stand first. In a random order the fill doubles, and 45 % of the table's lead over it goes *(arithmetic)*.
- **The table does not depend on the order:** its slots and bytes were the same in all 20,000 runs. Which passages it picks among equals may differ; that was not looked at.

**Where the lead comes from,** generated order *(arithmetic)*:

| Step | Many copies | Mixed | Both | Share |
| --- | --- | --- | --- | --- |
| From fill to control: **using the labels at all** | 2,137 | 579 | 2,716 | 67 % |
| From control to greedy: **choosing by slots for each byte** | 421 | 869 | 1,290 | 32 % |
| From greedy to table: **being exact** | 22 | 45 | 67 | 1.6 % |

In *complete* packets, being exact adds 19 of 2,000: none with many copies, 19 mixed.

### What it shows, and what it cannot

**It shows** that the table is right, that greedy is close to it on these cases, and that a choice by given labels fills more slots than a fill that ignores them.

**It cannot show:**

- Anything about our engine. No text was searched.
- That passages in real use repeat or complete each other as often. The cases are built so; the comment says it.
- Anything about labels that are wrong or missing. Here every label is right, for nothing.
- That a filled slot makes a better answer.

## Point 4: a fresh trial

### A sketch: what a registration would have to fix before any run

*This is a sketch. It is no hypothesis page and has no number. Nothing in it is decided.*

1. **The sentence a run could refute.** For example: "On fresh questions that need several facts, choosing by slots puts all required facts into the same bytes more often than the best simple way does."
2. **Who gives the labels.** This decides what the run means. *From the judges:* a ceiling, and no more. *From exact words:* a guess. *From a model:* then the model is tested too. Each is its own arm, and the report names it.
3. **The arms,** on one list of candidates: fill in order; fewer results; neighbours of the first result, and of the first two; the control above; greedy, guarded by the best single passage; the table. All fixed before the freeze and run once.
4. **The limit:** in which bytes or tokens (passage text, whole answer, or prompt), and which of the three rules holds for a first passage that is too large.
5. **The material.** New notes, with the exact lines marked for each fact: facts that complete each other; facts in neighbouring pieces; every word present and the answer not; an old and a current statement; a conflict; hidden and deleted files; more than one language. **None is on this machine. The notes, and who writes and judges them, are the maintainer's to give.**
6. **The gate.** The comment's: fewer bytes for each fully grounded answer than the best simple way, at equal or better recall of all required lines, and no breach of rights, freshness, places or limit. "Grounded answer" needs a model to answer. "All required lines are in the packet" does not, and can come first.
7. **The marks of cost:** time, steps and memory with the way back to the chosen passages; what was left out; how far greedy is from the table.

**Can such a run tell the table from greedy? Probably not.** *(Arithmetic, on one assumption: that real cases differ as often as the invented ones, 67 in 2,000 or 3.35 %.)* In 160 cases about 5 would differ. A gain is then seen four times in five only from about 4.1 points on, by [the method of the planned set](../test-plan/data.md#d-evid-in-detail). The largest gain possible would be 3.35. So the exact table could hardly earn its place there; greedy or neighbours could.

### Which open questions could one fresh set serve?

A new set is already planned: [D-EVID](../test-plan/data.md#d-evid-in-detail), step [C0](../tasks/C0-held-out-evidence-set.md), with 80 cases for tuning and 160 held out. It marks the lines of every fact. It waits for [VD-84](../decisions.md): where the held-out questions lie, and who may open them.

| Question | Could it be served? | What it would need |
| --- | --- | --- |
| Choosing by slots (this comment) | **Yes, as a ceiling** | Nothing more: marked facts are slots, and the judges' marks are labels |
| Neighbours of the first result or two (S6-T82) | **Yes** | Cases whose answer lies over neighbouring pieces, counted as a kind of their own, beside ordinary ones for the cost |
| Long passages, before trimming is judged again (S6-T82) | **Yes** | Files with long passages, asked of the folder's writer before he starts |
| Questions with no answer whose every word is there (S6-T83) | **Yes, with more cases.** Planned are about 8 of the 160 | Several times as many: with 8, one case is 12.5 points; with 50, two *(arithmetic)*. First to be fixed: whether a held form counts whole or half, and whether the path counts |
| Small words (VQ-384) | **In part** | Pairs of opposed questions would show harm. A gain in ranking of 0.01 would not be seen: it needs far more questions, and marks for order |
| Word endings (VQ-383) | **No** | Texts and questions in Tamil by people who read it, in numbers. A tenth of the planned cases is not enough |
| A budget field; a smaller envelope (S6-T82) | **No** | Those are choices and not measurements |
| What a wrong "weak" costs (S6-T83) | **No** | It depends on what the host does with it |

**Two things to settle with it.** After its counted runs, two at most, the set is used up. So all trials must be written down before the freeze and run together. And today's keeper of held-out cases gives one comparison for each attempt ([VQ-322](../open-questions.md)).

## The order of work it proposes

It sets no priority, and neither does this page.

| The comment | Held against [what is next](../../journey/03-next.md) and [the design's order](../design/order.md) | |
| --- | --- | --- |
| 1. The packing test | The design builds the set first (C0), then the account of what was searched (C1), then the packet (C2), then several questions (C3). The S7 plan has its draft S7-T5 next | **Agrees** that evidence comes before other new things. **Leaves out** S7-T5, C0 and C1 |
| 2. Small words and word endings as separate fresh trials, option (b) of each where authors exist | [VQ-384 and VQ-383](../open-questions.md) recommend the same | **Agrees** |
| 3. Writes measured against today's way of publishing | Segments wait for [a trigger](../design/small-writes.md#step-2-segments-drawn). One saving on new files was measured on 27 December and not built ([S6-T81](../../tasks/S6-T81.md)) | **Agrees in kind;** no such trial is filed |
| 4. A host's re-ordering, if wanted | Named and not run ([the fourteenth answer](2026-12-27-a-fourteenth-comment-answered.md#re-ordering-the-first-k-results-named-and-not-run)) | **Agrees** |
| 5. Costly distributed runs only for a named workload | [VQ-375](../open-questions.md) asks whether the next one is wanted | **Agrees** in caution; the maintainer's |

## The comment, statement by statement

| Statement | |
| --- | --- |
| The figures of S6-T82 and S6-T83 | **Agree** (point 0) |
| Ten near-equal passages can be worse than two that complete each other | **Plausible; not checked.** No figure of ours shows it |
| A host may declare slots and label candidates | **Sound;** possible today, outside the engine |
| The engine can compute exact matches | **Agree** |
| A match of words is not support | **Agree;** our pages say so |
| Without labels, fall back to rank order | **Agree.** For *some* labels missing it gives no rule |
| "Complete" means the declared slots only | **Agree,** but the word is taken |
| No claim of novelty | **Agree** with the restraint; the papers were not read |
| It acts after the search, not on when a search may stop | **Agree** |
| The proof; the steps; the states | **Agree,** for costs that add (point 2) |
| Not for costs that do not add, nor for independence of witnesses | **Agree;** both occur in our design or its wishes |
| The example at 8 | **Agree** *(worked again)* |
| The table of the scratch test; 1,000 of 1,000; 1,874; 67 | **Agree** *(worked again)* |
| Its cases favour choosing | **Agree;** and in one half the order is the fill's worst |
| Neighbours as a bundle of true source text at its true cost | **Sound.** Overlapping bundles do not add up in cost, so they need the comment's own "replan or decline" |
| Do not count copies as independent; no proof of absence from an empty pool; unknown stays unknown | **Agree** |
| The bounds: 8, 64, 16,384 | **Fine for a trial;** the third follows from the others |
| The simpler way "labelled partial" | **Half:** two meanings (point 2) |
| A mandatory first result cannot go over a hard limit | **Differs** from ruling 20 of S6-T82 and from the design. Not decided here |
| The gate | **Sound;** "grounded" needs a model to answer |
| Prefer greedy or neighbours if the table does not earn its place | **Agree;** the figures already lean that way |
| Failed rules are why declared slots are better | **Not shown** |
| The earlier judged sets stay untouched; no interface, model, download or large run | **Agree** |

## What this agreement is worth

The comment is written by a model, and so is this page. We read the same pages, so we can share a mistake that stands on them.

**Not checked.** What the three papers say. How often real passages repeat or complete each other. Whether any host has labels to give, and how good they are. Any time or memory in the engine. Which passages the table picks among equals.

**Least certain.**

- That a real set would show the table and greedy as close as the invented cases do. My arithmetic about 160 cases rests on it.
- The shares of 67, 32 and 1.6 %. They belong to these invented cases and to the order of my three steps.
- That several trials can share one set without harm. The more is asked of it at once, the more likely one answer is good by chance. One main comparison would have to be named.
