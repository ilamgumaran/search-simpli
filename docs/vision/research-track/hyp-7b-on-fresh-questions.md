# HYP-7b. Where a list ends, on fresh questions

> **If you write questions for [set 1](../../../research/sets/set-1/README.md), stop here** until that set is frozen. This page says what is compared, and a question written with that in mind is no fair question.

**Status: Proposed. A question for research, not a decision to build anything. Registered before any question exists; nothing here has been run.** Written 27 December 2026 for [S8-T46](../../tasks/S8-T46.md) by Claude Opus 5.6. It is the second registration of [HYP-7](hyp-7-where-a-list-ends.md), whose one run left its sentence [open](hyp-7-where-a-list-ends.md#as-run). That page and its result stay as they are. The questions are those of [set 1](../../../research/sets/set-1/README.md), which [HYP-9](hyp-9-how-words-weigh.md) uses as well.

Every rule, count and mark is taken from HYP-7 or is the author's choice *(proposal)*. [One table](#the-choices-and-why) says which, with the reasons. Sizes are *(arithmetic)*. HYP-7's own figures are *(measured)*, by its run of 24 December 2026.

## The sentence a run can refute

> *On each of the two writers' parts of set 1, a cut that looks at the scores of today's list, chosen on the tuning questions of both parts, gives on the judging questions a mean F at least 0.03 above that of the best fixed number chosen the same way, and takes the last right result from no more questions than that number does.*

F is the harmonic mean of precision and recall, as [HYP-7 counts it](hyp-7-where-a-list-ends.md#what-is-counted).

**Why it might be true:** on HYP-7's text set such a cut gained +0.0564 and harmed fewer questions (25 against 31 of 72). **Why it might be false:** on its Tamil set, where nearly every question has one right document, the cut named was the same thing as one single result. Most questions of set 1 ask for one fact too. And each of the three sets named another number, while here one cut must do for both parts.

**What it cannot say:** anything about large libraries, other languages, real people's papers, vectors, joined lists, or whether people like a shorter list better.

## What is cut

**Today's list, and no other:** word search over passages (`content`), today's weights, the first 100 passages, best first, with their lexical scores. A list may be shorter. [What a cut is given](hyp-7-where-a-list-ends.md#what-every-candidate-gets) stands as in HYP-7: only scores and units go in, a number `k` comes out, results 1 to `k` are kept, ties are never parted but by the fixed number.

**If HYP-9 passes, the list cut here is still today's.** The cut on HYP-9's lower weight may be [shown](#shown-and-never-judged) and is never judged.

## The candidates

**All of HYP-7's, with every value of every setting: 403.** The rules are [on its page](hyp-7-where-a-list-ends.md#the-candidates) and are not written again here, so that there is one text of each. None is added, none changed.

| | Rule | Settings | What HYP-7's run says of it *(measured)* | Why it is carried over |
| --- | --- | ---: | --- | --- |
| (a) | A fixed number, 1 to 100 | 100 | The best was 59, 1 and 1 on product, text and Tamil | **What the others are compared with.** It can win |
| (b) | A share of the best score | 20 | Named most often: four of the nine cuts named on the whole list | The likeliest |
| (c) | The largest gap | 24 | Named for *strict* on text and Tamil | Another kind than (b), and named |
| (d) | *Surprise* | 16 | Named nowhere. Against the number: +0.0036, −0.142, −0.125 | It wants a long list that is mostly wrong. A list of 100 with one or two right passages is that |
| (e) | A share of what the question is worth | 60 | Named nowhere. +0.036, −0.097, −0.050 | The rule that emptied lists where nothing was right (5 of 8, one empty before). This set has such questions |
| (eb) | Both shares together | 180 | Named for *balanced* on text, where the sentence held; there (b) alone gave the same figures | The only cut that has passed on a set |
| (f) | Jumps | 3 | Named nowhere | Three settings; the only automatic cut with an exact public rule |

**Why nothing is left out.** (d) and (f) have the weakest record, and one could argue for dropping them. But that record is from sets that are used, and a loss there is no proof for this one. [A thinned grid once decided a verdict here](hyp-5-a-stop-that-is-proved.md#5a-after-the-test). What keeping them costs is said under [weak points](#weak-points-by-the-author).

## The questions

Set 1, English, invented. **At the time of this page not one text or question of it exists.** Two writers work apart. Each writer's folder is searched as a library of its own and is called a **part** here.

**The split is HYP-9's, to the letter** ([its rule](hyp-9-how-words-weigh.md#the-questions)): the digest of the ids within each part and kind, the first three in ten to tune, the rest to judge. It is not HYP-7's old rule of the first digit.

| | For each writer: tune | judge | Both: judge | What for |
| --- | ---: | ---: | ---: | --- |
| **Ordinary questions,** six kinds | 60 | 140 | **280** | **They alone choose and decide** |
| of these, an answer in two places | 6 | 14 | 28 | Shown apart as well |
| Opposed pairs, both answers there | 12 pairs | 28 pairs | 112 questions | Shown |
| One-sided pairs, the question with an answer | 3 | 7 | 14 | Shown |
| **One-sided pairs, the question with none** | 3 | 7 | **14** | Shown, as *nothing there* |

*(arithmetic, from the brief's counts)*

### Is the set fit for this?

- **For the sentence, yes.** It needs questions with their right passages marked, and at most 140 for each part count. HYP-7's judged halves had 164, 72 and 82.
- **Every place that answers is marked,** by the brief. So a passage without a mark is wrong, and is not merely unjudged. That was HYP-7's weakest side on text and Tamil. It holds as far as writers and reviewers found every place.
- **For "nothing here fits", no.** 14 questions carry no mark ([below](#a-question-with-no-answer)). HYP-7 had none for it either.
- **It is thin in questions with several right passages.** One in ten is sure to have two places. What the fixed number is good at, and where a cut must be better, thus hangs mostly on where the *one* right passage stands.
- **The brief was written before this page and for another trial.** The kinds of question were not chosen for a cut. A set made for one would hold more questions with many right passages and more with none. It is not changed now.

## What is counted

**A right passage** is a passage of the marked file that holds at least one marked line, as in HYP-9. All other passages are wrong. An answer that lies where two passages overlap makes both right.

With `R` right passages in the list, `k` kept and `r` right ones among them: **F** = 2r ÷ (k + R), precision r ÷ k, recall r ÷ R; **harmed** means r = 0. Only questions with R > 0 are in these. An ordinary question whose answer is nowhere in the first 100 is in none of them. No cut could help it, and how many there are is printed.

**One question, one vote within a part.** Where the two parts are taken together, a mean is the mean of the two parts' means, and harmed questions are added up.

### A question with no answer

It is in no F, no recall and no harm. It is counted apart, as in HYP-7: how many results are still shown (mean, median), and how often the list is empty. **There is no mark,** for two reasons:

- **Too few.** With 7 of 14 lists emptied, the true share could lie anywhere from 23 to 77 in 100; with 14 of 14, from 77 up *(arithmetic, 95 %)*.
- **They are of one sort.** Each is the partner of a question that *is* answered, in nearly the same words. The texts do speak of the matter. A score of words can hardly see that the answer is missing, and no word may be missing that (e) would count.

The ordinary questions the list missed are printed beside them, never added to them.

### How the pairs count

**They do not count in the verdict, and nothing is chosen on them.** They were asked for and are no sample of what people ask. The two of a pair are not independent. And all have one answer, which would tilt F still more to a single result.

They are shown, since they hold a danger of their own: a cut that keeps the wrong one of two opposed answers and hides the right one. For each pair question whose list held both: only its own answer kept, both, neither, or **only the other's**.

## How a setting is chosen

**On the ordinary tuning questions of both parts together,** 120 at most, by HYP-7's aim [*balanced*](hyp-7-where-a-list-ends.md#how-a-setting-is-chosen-on-the-choosing-half-only):

1. **The number:** of all 100, the one with the highest mean F.
2. **The cut:** among all settings of (b) to (f) that harm no more questions than that number does (if there are none, among all), the one with the highest mean F.
3. Ties go to the smaller mean kept, then to the order of HYP-7's page.

**One number and one cut, the same for both parts.** They are written to a file, with its digest, before the program reads one answer's mark of a judging question. That cut alone is judged. The best of each letter is printed too, as information.

## The marks

**HYP-7's marks, none weakened.** Each part gets a verdict of its own, on its ordinary judging questions, on the whole list:

| | Verdict for that part |
| --- | --- |
| **1.** The oracle's mean F is less than **0.05** above the number's | **The idea ends for this part.** Looked at first |
| **2.** The cut's mean F is at least **0.03** above the number's, **and 3.** the 95 % interval leaves out 0, **and 4.** it harms **no more questions**, **and 5.** with the halves changed over it is still at least 0.01 above without more harm | **Passed** |
| The cut is less than **0.01** above, or below | **Refuted for this part:** a plain number is as good |
| Anything else | **Open** |

- **The oracle** takes for each question the `k` with the best F.
- **The interval:** the differences question by question within the part, drawn again 10,000 times, seed 7, the middle 95 %.
- **Changed over:** a number and a cut are chosen anew on the ordinary *judging* questions of both parts, and judged on the part's 60 *tuning* questions. This is worked in the same run, after the named cut is written down.

**The sentence, for two parts:**

- **It stands** if **both** parts pass. HYP-7 asked for two sets of three. Two are still asked for, and there is no third to spare.
- **It falls** if **either** part is refuted or ended. HYP-7's sentence fell as soon as it could no longer stand, and here one part is enough for that. The page of the result says whether one fell or both.
- **Otherwise it is open.** Nothing follows, and no second look is taken.

**What of HYP-7's cannot be used, and why:**

| HYP-7 | Here |
| --- | --- |
| The second reading, *an unjudged result is no evidence*, and "two readings that differ make it open" | It decided on the product set only. Here nothing is unjudged, so there is one reading |
| *Exact or partial* as a second table | There are no grades. Instead a table where a passage is right only if it holds a **whole** marked place, HYP-7's rule for its text set. Shown |
| `both` beside `content` | Shown there, not worked here: the unit does not exist for it |

**One mark says less here than it seems.** If the number chosen is 1, a cut by (b), (c) or (f) keeps at least that first result, so it *cannot* harm more questions *(it follows from the rules)*. Mark 4 then binds only (d), (e) and (eb). The harm itself is therefore printed in the first line of the result, whatever the verdict.

## What the set can see

*(arithmetic: differences scattered round a true gain in the usual bell curve, questions independent; harm left out)*

`s` is how much the differences in F spread from question to question. HYP-7's intervals imply 0.15 on text and 0.25 on products.

| `s` | Half-width of a part's interval, 140 questions | True gain at which **one** part meets marks 2 and 3, 4 times in 5 | True gain at which **both** meet 2, 3 and 5, 4 times in 5 | If the cut is worth nothing: the sentence falls |
| ---: | ---: | ---: | ---: | ---: |
| 0.10 | 0.017 | 0.037 | 0.041 | 99 in 100 |
| 0.15 | 0.025 | 0.041 | 0.048 | 95 in 100 |
| 0.20 | 0.033 | 0.047 | 0.058 | 92 in 100 |
| 0.25 | 0.041 | 0.059 | 0.071 | 90 in 100 |

- **A gain like that of HYP-7's text set (0.056, `s` 0.15) would be seen. One of just 0.03 would mostly end *open*,** and could fall by chance.
- A cut worth nothing passes less than once in 10,000 times by these sums.
- A good cut may fall by chance: with a true gain of 0.05, 2 times in 1,000 at `s` 0.15 and 6 in 100 at 0.25.
- If the list holds the answer in nine of ten questions only, 126 count for each part, and the third and fourth columns rise by up to 0.004.

## The other aims, which decide nothing

They are chosen on the same 120 questions and judged on each part. An aim is called *worth offering* only if both parts meet its marks.

| Aim | Among | Take | Marks on the judging questions |
| --- | --- | --- | --- |
| **broad**, HYP-7's | Harm at most 2 %, recall at least 0.90; every cut but (a) keeps at least the first result and its ties | The smallest mean kept | Harm at most 3 %, recall at least 0.85, mean kept at most 0.8 of its number's |
| **strict**, HYP-7's, **with a mark for size added** | Harm at most 10 % | The highest mean precision | Harm at most 12 %, precision at least 0.03 above its number's, **and mean kept no more than its number's** |
| **short**, added | Harm at most 10 % | The smallest mean kept | Harm at most 12 %, and mean kept at most 0.8 of its number's |

**Why two additions.** The review of HYP-7's run asked a next trial for "a mark for the size of *strict*, and an aim that does not prefer one single result" ([S8-T19, ruling 28](../../tasks/S8-T19.md)). *Strict* gave longer lists than its number on all three sets, so with the new mark it would have failed on all three. F prefers one single result where one passage is right. *Short* asks another thing: how short can a list be if the last right passage may be lost in one question of ten? **Neither touches the sentence.**

## What computes it

**A program outside the engine,** under `scripts/research/`, with its own tests on invented lists. It does not exist; the task that runs the trial writes it. **No engine code, no option and no contract word is needed.** It is made of parts that are there:

| Part | From |
| --- | --- |
| Today's list and scores | `Model` in [small_layer.py](../../../scripts/research/small_layer.py) over the reference index, the same as HYP-9's arm *today* |
| The cuts, F, the oracle, the choice, the interval | The functions of [list_cut.py](../../../scripts/research/list_cut.py), unchanged |
| The unit of (e) and (eb) | From the same `Model`: the rarities and forms that made the scores, by [HYP-7's definition](hyp-7-where-a-list-ends.md#e-a-share-of-what-the-question-is-worth) and the way it says a unit is read |

*HYP-7 took lists and unit from the engine and from a scratch build of it.* Here both come from the reference, so that the two trials on this set cut and order one and the same list, and no build is needed.

**Before anything counts,** the program shows:

1. On every tuning question and on invented ones: the list is the reference's own, passage by passage, with equal scores.
2. The table of cuts has 403 settings, and the worked examples of HYP-7's page come out.
3. On invented texts: a passage of average length that holds each word of the question once, with nothing for its name, scores exactly `held`, but for rounding.
4. On every question that counts, the judging ones included: a unit is there, and no passage's text gives more than 2.2 × `held`, but for rounding. This is told as yes or no.
5. Two runs give the same bytes.

If 1, 2 or 5 fails, nothing is judged. **If 3 or 4 fails, (e) and (eb) are not judged at all,** the choice is made without them, and the Report says so. That is HYP-7's rule. So check 4 is made in the one run, before the cut is named; it reads no mark of an answer.

*Printed beside it:* on how many tuning questions the released engine's first 100 differ. Passages with equal scores may stand in another order there ([S8-T36](../../tasks/S8-T36.md)). A cut does not part them; a fixed number may.

## Two trials on one set

Both are written down before the first question. **The judging questions are judged once for each trial,** and never a second time for either.

| | HYP-9, first | HYP-7b, second |
| --- | --- | --- |
| **Chooses on** | The tuning questions, pairs included | The ordinary tuning questions |
| **May have seen before its one run** | The tuning half. Nothing of this trial's figures | The tuning half. HYP-9's result may be known by then |
| **Could that change anything?** | No: it is judged before any figure of this trial exists | No: rules, grids, aims and marks are fixed here, and the program alone picks the setting, on the tuning half |

- **Neither trial's figures change a setting of the other.** The factor of HYP-9 is not chosen again after this run. If HYP-9's result makes someone wish for another cut, another aim or another list, that is a new registration on new questions.
- Whoever builds this program opens neither the judging questions nor HYP-9's judging record.
- If HYP-9 is delayed, this run waits for it. If it is given up, the orchestrator writes that down, and this run goes on alone.
- Both start from the same lists for the same questions. **So their two results are not two independent witnesses** for the set or for its writers.

## The run

One judging run, by the orchestrator, on a tested program whose commit is named. A flag of its own, the commit of the frozen set and the digest of the file with the named cut are asked for; it refuses if a record is already there. Of the judging questions only counts and totals are printed. If it breaks off before a figure is printed, it may be started again and the Report says so. **After a figure is seen there is no second run,** no mark is moved and no question is taken out. Faults found after the freeze are written beside the result.

If the counts of the brief do not hold at the freeze, the trial waits. **The run is a later task and is not filed.** Nothing is downloaded.

## Shown, and never judged

- **On the first 10,** each cut worked anew on those 10 scores, as HYP-7 did.
- The best of each letter; a cut and a number chosen on each part by itself; every setting on the judging questions, after the verdict is written.
- Each kind of question. For answers in two places: how often the cut keeps both, where the list held both.
- The pairs, the one-sided pairs and the questions with no answer, as said above.
- What the uncut list, the first 5 and the first 10 give; the bytes kept.
- The table with whole places.
- **The named cut on the list of HYP-9's lower weight,** at that trial's chosen factor, if it has run. For (e) and (eb) a listed word's weight in the unit takes the factor too.

## The choices, and why

| Fixed | Whose choice | Why |
| --- | --- | --- |
| Candidates from HYP-7 only; the fixed number as the rival; HYP-7's marks; HYP-9's split; today's list | **The orchestrator's rulings** 3 to 6 of [S8-T46](../../tasks/S8-T46.md) | |
| All 403 settings | Author | [Above](#the-candidates) |
| One cut for both parts, chosen on both | Author | 60 questions are few to choose from 403 settings. And HYP-7 ended with another number for each set and so with no rule to propose. Whether **one** cut can serve two libraries is the question it left |
| Both parts must pass; one refuted part is enough to fall | Author | The most that two parts can be asked, and HYP-7's own logic |
| Ordinary questions alone decide | Author | [Above](#how-the-pairs-count). It also keeps the number of judged questions equal to HYP-9's |
| One marked line makes a passage right | Author, from HYP-9 | One meaning of "right" for both trials. HYP-7's stricter one is shown |
| No mark for *nothing there* | HYP-7's, kept | 14 questions |
| Size mark for *strict*, the aim *short* | Author, asked for by S8-T19 | 0.8, 10 and 12 % are HYP-7's own numbers for *broad* and *strict* |
| Lists and unit from the reference | Author | One list for both trials, no build |
| Seed 7, 10,000 draws | HYP-7's, kept | |

## Weak points, by the author

- **One of the two writers has followed the research on the cut** and cannot forget it. The other is started without this page. So each part has its own verdict, and if the two differ the Report says so beside the sentence.
- **F may prefer one single result again.** Then "passed" would mean *better than showing one result*. On HYP-7's text set the cut that passed still lost the last right passage in 25 of 72 questions.
- **403 settings are chosen from on 120 questions.** (eb) alone has 180. Some setting will look good by luck, and a truly better one may be passed over. The judging half guards the verdict against the first. Nothing guards against the second, so a refusal says *this way of choosing found no better cut*, and not *there is none*.
- **Mark 5 rests on 60 questions a part,** and one more harmed question among them is enough to miss it.
- An answer place that nobody marked counts against longer lists.
- The author knows HYP-7's result and has read HYP-9. No question existed to fit anything to.
- Libraries of about 120 invented files. Writers, reviewers and author are models, some of one family.

## What the author expects

Written down to be held against the result. The number is 1. The oracle is well over 0.05 above it on both parts. The cut named is (b), or (eb) with a low share of the unit, at 0.8 to 0.95 of the best score. It gains 0.02 to 0.05. One part passes and the other is open, so **the sentence stays open**. Hardly a list without an answer is emptied. *Broad* and *strict* are not worth offering; *short* may be.

## What each result would mean

| Result | What follows |
| --- | --- |
| **Stands** | A proposal may be written to the maintainer, with [VQ-359 to VQ-364](../open-questions.md): this one rule, off unless asked for. It gives the harm in its first sentence. **Nothing is built by this result** |
| **Falls** | For questions of this kind `top_k` is enough, as far as this trial can see. [Where a list ends](../design/where-a-list-ends.md) says so |
| **Open** | As today. The figures say how large a set would be needed |
| *Short* or another aim is worth offering on both parts | A finding to be tried on new questions, and no pass |

HYP-7's result is not changed by any of these, and its sets are not added to this one.

*30 December 2026:* Points the page leaves open were fixed before any question of the set was read: S8-T51, ruling 10.
