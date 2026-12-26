# An eleventh comment answered: copies in candidate A's counts, B's guard, D against RM3, and what the cost mark leaves out

**Status: Proposed; nothing here is adopted, no setting or mark of HYP-8 is changed, and nothing was ranked.** Written 26 December 2026 for [S8-T38](../../tasks/S8-T38.md) by Claude Opus 5.6. The comment is [kept here](2026-12-24-purpose-bounded-evidence-search-comments.md), comment 11. *The page* is [HYP-8](../research-track/hyp-8-a-small-layer-of-meaning.md). *The program* is `scripts/research/small_layer.py` on the branch of S8-T36 at `946c4ec7`; line numbers are of that commit. It is not on `main`.

**Whose a figure is:** *(comment)* is the comment's. *(page)* stands on HYP-8's page. *(worked again)* was run here on invented words, by small programs kept outside the repository. *(arithmetic)* is worked out here. *(code)* was read in the program or the source named. *(reasoning)* is none of these.

## In short

A reviewer read our plan for a trial (does a small layer of meaning help a search by words?) and the program that will run it, before any result exists. It says that four things need care. **It is right on all four, on the fourth with two smaller corrections.** Nothing was lost, since no choosing run had been made.

| | What was said | Is it right? | What is proposed, and where |
| --- | --- | --- | --- |
| **1. Copies** | A copy of a text can count as a new witness. The page forbids that | **Right.** The program breaks the page's sentence. Its figures came out the same here. It can be worse: a copy can make ties where there were none | One rule for counting files that never asks which identifier is lowest. The program is mended in S8-T36 **before any choosing run** |
| **2. The guard of candidate B** | The page's guard lets a stand-in in everywhere once *one* passage fits. The reviewer's own guard also looked at the passage returned | **Right.** The page holds half of the reviewer's guard and does not say so | B stays as registered. The case becomes a test, and the narrower guard a variant that decides nothing, in the trial's second step |
| **3. D against its rival** | The page judges D on one set; the program compares D with the rival on three | **Right.** By its words the page bears one reading: the text set alone | That reading is the mark. The other is printed beside it. Mended in S8-T36 **before any judging** |
| **4. Cost** | "600 passages read" leaves out most of the work | **Right.** D's walk is quadratic as written. Two corrections: the scan of the dictionary is rare, and the count of passages outside the fence was already called a ceiling | The mark stays. Five counts are printed beside it, and the walk is made linear |

**One thing the comment asks for cannot be had whole.** No rule that looks only at the files can keep every count the same under *every* way of copying, as long as a file is one witness ([why](#no-rule-can-do-all-of-it)). The rule proposed here keeps them the same when each new file repeats passages of *one* other file. A file that mixes passages of several others can still move a count.

**Two faults the comment does not name,** both in how the program marks D: it does not ask that the interval lie above 0, and it measures D's harm against the questions of all three sets ([below](#two-more-faults-in-the-same-lines)).

**What stays the maintainer's:** nothing new. No open question is added. The rulings are the orchestrator's.

## Point 1: copies in candidate A's counts

### What the page registered, and what the program does

The page, candidate A, step 1: *"**All counts of this candidate are of files, not passages, and passages with the same words count once:** one text planted ten times is one witness. Call the number of files read `m`; here `d` and `N` are files too."* And of the tests: *"one text planted ten times changes no tie"*. The table of harm says: *"Guarded: a file is one witness, equal texts one."*

The program keeps, for each bag of words, the passage with the lowest identifier (lines 297 to 304). It then counts the *files of those passages* (305, 311, 446, 450, 454). The page says nothing of a lowest identifier. That is the program's choice, and its head says so.

**So the program breaks the page's sentence.** Text `x` stands in file `a` beside a second passage. A copy with a lower identifier takes `x` over to a new file; `a` still counts by its other passage. One more file, no new evidence.

**This is not rare** *(reasoning)*. In a real index an identifier is a digest of path, lines and text. For each passage it is a coin toss whether the copy's is lower. If a file with two passages of the word is copied whole, the copy counts as a new witness half the time; with five such passages, 15 times in 16 *(arithmetic)*.

**Where it cannot bite:** where every file has one passage. By the page that is so in the commerce and the Tamil set. There the program and both rules below count alike. **Only the text set of 270 files, and later the invented set, can feel it.** Whether the text set holds such copies was not looked at.

### The case, and more plants

*(worked again, with the program's own `Model` and `stand_ins`; `q` and `t` are invented words, 30 files are padding)*. File `a` holds `q t` and `q t alpha`, file `b` holds `q t beta`. The figures are N, m, n, d.

| Plant | Before | The program, after | Share | Cosine | Rule 1, after |
| --- | --- | --- | --- | --- | --- |
| 1. The comment's: `q t` in a new file, lowest identifier | 32, 2, 2, 2 | **33, 3, 3, 3** | 0.2708 → **0.4091** | 0.5 → **0.6667** | 32, 2, 2, 2 |
| 2. The same, highest identifier | 32, 2, 2, 2 | the same | 0.2708 | 0.5 | the same |
| 3. File `a` copied whole, both identifiers lower | 32, 2, 2, 2 | the same | 0.2708 | 0.5 | the same |
| 3b. The same, one lower and one higher | 32, 2, 2, 2 | **33, 3, 3, 3** | → 0.4091 | → 0.6667 | the same |
| 4. A second file with `a`'s two passages in the other order | 32, 2, 2, 2 | **33, 3, 3, 3** | → 0.4091 | → 0.6667 | the same |
| 5. The same bag in another order of words (`t q`) | 32, 2, 2, 2 | **33, 3, 3, 3** | → 0.4091 | → 0.6667 | the same |
| 6. Ten copies in ten files, identifiers low and high | 32, 2, 2, 2 | **33, 3, 3, 3** | → 0.4091 | → 0.6667 | the same |
| 7. Only `a` holds the word; one copy, lowest | 31, 1, 1, 1 | **32, 2, 2, 2** | **none → 0.2708** | **none → 0.5** | 31, 1, 1, 1 |
| 8. `q t` pasted into a file on something else | 33, 2, 2, 2 | **33, 3, 3, 3** | 0.2727 → 0.4091 | 0.5 → 0.6667 | the same |
| 9. `q t` pasted into a file with `q` and `t` of its own | 33, 3, 3, 3 | the same | 0.4091 | 0.6667 | the same |

The comment's figures are **right to every digit it gives**. Ten copies add one false witness and not ten: only one passage stands for the text. **Plant 7 is the worst:** the page asks for two files, and a copy supplies the second. The program's own test (lines 198 to 205) plants files of one passage, so it cannot see any of this.

### No rule can do all of it

*(reasoning; a proof in four lines)*

Take two texts, `x` and `y`.

1. File 1 holds `x`, file 2 holds `y`: two witnesses. Now paste a copy of `x` into file 2.
2. File 2 holds `x` and `y`: one witness, since a file is one. Now copy `x` into a new file 1.

Both end in the *same* library: `x` in file 1, `x` and `y` in file 2. If copies change nothing, the count must be 2 by the first story and 1 by the second. **No count made from the files alone can be both.** The comment's own case is of this kind. Had the "copy" been there first, 3 would be the true answer.

So a rule must choose. **We choose the lower count.** The page wants thin support to mean *unknown*, and too few witnesses do less harm than false ones.

### The rule proposed

> **Rule 1.** Two passages have the same words when they hold the same words the same number of times. For a word, take from each visible file the set of its different texts that hold it. **Count the different sets that do not lie wholly inside another file's set.**

- **The unit of a witness** is a file, by what it alone can show. A file whose texts with the word all stand in one other file adds nothing. If two files have the same set, they count once.
- **`d(t)`, `d(q)`:** the sets of texts that hold `t`, or `q`. **`N`:** the sets of all texts of a file. **`m`:** the sets of texts *read*. **`n(q,t)`:** the sets of texts read that hold both.
- **A text belongs to every visible file that holds it,** not to the file of one chosen passage. This is what frees the counts from identifiers.
- **A file all of whose texts with the word are copies** counts for nothing if one other file holds them all. If they are gathered from several files, it counts as one.
- Hidden files are taken away first, as today.

*(worked again, by a counting of our own that uses no line of the program)*

| Tried on 4,000 small random libraries | Cases that fail |
| --- | ---: |
| Other identifiers, the same files: a count changes | **0** |
| Three new files, each with some passages of one file: a count changes | **0** |
| No text in two files: a count differs from the plain number of files | **0** |
| `n` ≤ `m` ≤ `d(q)` ≤ `N` and `n` ≤ `d(t)` is broken | **0** |
| One new file mixing passages of any files: a count goes up | 621; never by more than 1 |
| The same: a count goes down | 1,825 |

**What it does not guard.** Plant 10, a digest that holds all of `a` and `b`: the counts fall from 32, 2, 2, 2 to 31, 1, 1, 1, and the tie is lost. Plant 11, a file with one passage from each of two *longer* files: they rise to 33, 3, 3, 3. So many different mixes could still pile up witnesses. The page has a place for that: *"Many different planted files: open."* A copy with one word changed is a new text, as before.

### The other rule that fits

> **Rule 2.** Count different *texts* and no files at all.

It stays the same in **every** plant, 10 and 11 too, and in all 4,000 random cases. It is simpler. **But it breaks the page's first half,** "all counts are of files, not passages". The comment's case then starts from 33, 3, 3, 3. A file of 1,000 passages beside five short ones gives `m` = 200 and `n` = 200, where the page's files give 2 and 2. One long file would teach alone, and that is just what the page forbids.

**We would take rule 1.** It keeps every registered word, and equals the plain count of files wherever no text is shared.

### The same text, or the same bag?

The page says "the same words" and, as its example, "one text planted ten times". The first can mean a bag; the example is satisfied by both. **We propose the bag, as the program has it.**

- *For A the order changes nothing:* it asks only which words stand in a passage.
- *Taking the exact text* would let a copy with two words changed about, or another line break, be a new witness (plant 5).
- *What the bag costs:* two people who write the same words in another order count once. That is the lower count again.
- **B is different.** Its contexts are neighbours, so `q t` and `t q` teach different things. For B "the same words" should mean the same words in the same order. That is for S8-T37.

### What it costs

*(worked again: steps counted on an invented index of 10,000 passages of 80 words, 2,000 files, one in ten a copy; vocabulary invented, so an order of size and not a measurement)*

| | Rule 1 | Rule 2 |
| --- | --- | --- |
| **About 200 texts read** (196) | 16,199 entries of a word in a file, which the program walks today too; then 23,011 steps for `n` of all words | The entries alone |
| **`d(t)`** for the 1,981 words with `n` ≥ 2 | 542,049 postings, which must be walked under any rule; 1,301,122 steps with the comparing | The postings alone |
| **`N`,** once for a view | 14,000 steps | One count |
| **Known beforehand** | Which passages have the same bag: one mark for each passage | The same |

Only files that share *all* their texts need comparing. A file with one text of its own counts at once. For the trial this is nothing. **For an engine the last line matters:** the page says A stores "0 bytes", but no word list tells which passages are equal. A mark of 8 bytes for each passage is 80 KB for 10,000 *(arithmetic)*. Without it the texts must be read, far more than 200. This is so for the registered sentence under any rule, not only for ours.

### The sample of 200

**Registered:** *"all, or if there are more than 200, 200 of them evenly spaced in the order of their identifiers."* It is passages that are sampled, and copies are already taken out first.

**Can one long file take all the places? Yes** *(worked again)*:

| Files that hold the word | `d(q)` | `m` | Strength of a word that stands in all of them |
| --- | ---: | ---: | --- |
| Five files of one passage | 5 | 5 | share 0.6503, cosine 0.8000 |
| The same and one file of 1,000 | 6 | **2** | share 0.3137, cosine 0.2887 |
| One of one passage and one of 1,000 | 2 | **1** | **none:** `n` cannot reach 2 |

So a long file does not give false witnesses; it silences true ones. **The registered sample is not changed.** The report should print `m` beside `d(q)`. *A sample spread over files first* is at most a named variant for a later task.

**What rule 1 cannot promise above 200.** A text stands at the place of its lowest identifier. A copy with a lower one moves that place, and the 200 read are then partly others. With 260 files, one such copy left N, `d(q)` and `d(t)` as they were, but changed `n` or `m` for all 18 words tried *(worked again)*; for the first, `n` went from 36 to 35. No copy is counted twice; it is another draw. An order by a digest of the bag would cure it. That is another sample than the registered one, so we only name it.

### The plants the test should gain

Each asks for the same N, `d(q)`, `m`, `n`, `d(t)` and the same ties before and after, and each must fail on the program as it stands or be marked as a control.

1. Plant 1, then the same with the highest identifier *(control)*.
2. Plant 3b: a file copied whole with identifiers on both sides. Then under 20 random namings.
3. Plants 4, 5, 6, 7 and 8, as in the table.
4. Plant 9 *(control)*: the counts stay at 3.
5. Plants 10 and 11, with the figures *expected* to change, so that the limit is written down.
6. No text shared: every count equals the plain number of files. The page's worked example stays at 6.30.
7. A hidden file that holds a visible file's texts and more: it must not swallow the visible one.
8. More than 200 texts and a copy with the highest identifier: the same ties. With the lowest: N, `d(q)` and `d(t)` the same.
9. One file of 1,000 passages and five of one: `m` = 2 with identifiers made as the index makes them, from invented paths fixed in the test.

**Also touched:** number 3 of "Counted first" (what A can hope for) counts files in the same way (line 891). If that count has been made, it is made again. The rule that stops the trial uses number 4, which counts no files.

## Point 2: the guard of candidate B

| | Its words |
| --- | --- |
| **The page** | *"`t` stands in for `q` only if some passage the asker may see holds `t` within `w` words of another word of the question. So `river bank` takes `shore` and not `lender`."* |
| **The tenth comment's toy** | *"Guarded expands only if a query anchor occurs in candidate's context, requires all exact anchors and an original/alternate target"* |

**The toy has two conditions, and the page has the first.** The first asks whether the stand-in is fit for this question at all. The second asks it of the passage returned. **So the page's guard is the wider one: right.** The page's section on the second view says that we agree on "the guard", and that is too short.

**The case by hand.** Question `river bank`; `shore` is taken to be a near neighbour of `bank`. One file says `river shore`, another `shore leave`.

| Passage | The page's guard | The toy's guard |
| --- | --- | --- |
| `river shore` | `shore` is let in; the passage gets its extra | `river` is there: returned |
| `shore leave` | `shore` was let in by the *other* file: **it gets its extra too** | `river` is missing: **not returned** |

Three things to add:

- **The fence limits the harm and does not remove it.** `shore leave` passes no post. But it holds no word of the question, so today it is not in the list at all, and now it stands behind the last post.
- **With just these two files B does nothing.** It learns only words in at least 3 files, with 2 contexts in common. The plant needs at least three files for `bank` and three for `shore`, or it passes for the wrong reason.
- **The toy's 8 and 9 of 10 were reached with the toy's guard.** They say nothing about the page's. The page should not be read as if they did.

**What S8-T37 should carry:**

1. B as registered, guard and all. It alone is judged.
2. This case as a plant, big enough to act. It is expected to let `shore leave` in, and the test says so.
3. **A named variant, "near here":** the extra is given only if the returned passage itself holds `t` within `w` words of another word of the question. It gives nothing to `shore leave`. Shown beside B; **it decides nothing**.
4. The toy's own form (all other words of the question in the passage) can be printed as well. The judged sets mark no fixed words, so "all other words" stands in for them.
5. For B, "the same words" by order, and a file counted for a context by rule 1.

**D and two senses.** The page's table of harm says of D: *"Holds."* Its own table says of D: *"A long file on many subjects lends wrongly."* **Both cannot stand; the comment is right.** D brings no other *word*, so it cannot take one word for another. But it lends the word whatever its sense was there. Take a file that says `river bank` in one passage and `loan terms` in the next. For the question `bank loan` the second passage is lent `bank`, from the river. B's cell, *"Guarded by the guard"*, is too strong for the same reason. Notes for both are below.

## Point 3: D against RM3

### What the page says

- Marks, "Against the rival": *"More than both RM3s"*, on *"The same"*, that is, joined form, judging halves.
- Below the table: *"**D** acts on one set of three. It is judged on the text set alone, with a gain of at least 0.02 there."*
- "What is counted": *"**The gain** is the mean, over the three sets, of each set's mean difference to today."*

**By its words alone the page bears one reading.** "It is judged on the text set alone" has no exception, and the comparison with RM3 is one of the marks by which it is judged. The other reading must take the general meaning of "gain" and hold it against a sentence written for D alone. **The program mixes the two** (lines 1098 to 1101): `gain` by the text set, `against_rival` by the mean of three.

The second reading would also be no fair race. D can do nothing in two sets, so its mean is a third of its gain on text, while RM3's holds what it did in all three.

### The two invented cases, under both

*(the comment's cases; arithmetic, and worked again through the program's own `judge_marks`)*

| | Text | Commerce | Tamil | Mean of three | On text alone | By the mean of three |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| **First:** D | +0.03 | 0 | 0 | +0.0100 | **D wins** | D loses |
| RM3 | +0.025 | +0.02 | +0.02 | +0.0217 | | |
| **Second:** D | +0.03 | 0 | 0 | +0.0100 | D loses | **D wins** |
| RM3 | +0.04 | −0.03 | −0.03 | −0.0067 | | |

The program says `against_rival: false` in the first and `true` in the second. It follows the last column, as the comment has it. **Neither reading is the milder one:** each helps D once.

### The ruling proposed

1. **All of D's marks are taken on the text set's judging half:** gain, interval, rival, harm. D must gain more *there* than each of the two RM3s gains *there*, on the same questions.
2. **The comparison by the mean of three is printed beside it,** named "not the mark".
3. *Its own words* and *never widened* stay on all questions, as the page has them.
4. RM3's one setting for all three sets stays. That favours D a little: D's choice hangs on the text set alone, RM3's does not. So the best RM3 for text *on the choosing half* is printed too. It gets no judging run.

It rests on the page's words and not on an outcome. None exists.

### Two more faults in the same lines

*(code, and worked again)*

- **The interval.** The page's gain mark asks for an "interval above 0". For A the program asks it; for D it asks only for 0.02 (line 1098). An invented D with +0.03 on text, but a lower end of −0.11, passed `gain`. We read the sentence on D as changing the set and the size, not the interval.
- **The harm.** Questions that lose their last right result may be "at most 1 in 100". The program counts the 100 over all three sets (line 1103). D cannot lose anything in two of them. On about 305 judging questions three may be lost; on the text half's 83 none *(arithmetic from the page's halves)*.

Also, the program prints no mark of *work* for D and no mark of *bytes* for either. By the page both apply. D reads 0 passages and both store 0 bytes in the trial, so they pass; but the report should say so.

### "RM3, as published"

The page describes its RM3 exactly. The public [source named by the comment](https://github.com/castorini/anserini/blob/master/src/main/java/io/anserini/rerank/lib/Rm3Reranker.java) was read as it stood on 26 December 2026.

| Step | The page | That source |
| --- | --- | --- |
| Weight of a first result | Its share of the scores | Its score as it is. **No difference in the end:** both are evened to a sum of 1 later |
| Words left out | In more than the larger of 10 passages and a tenth | In more than a tenth; also words of 1 letter or over 20; by a switch, all that is not `a-z0-9`, **so every Tamil word** |
| **Each result cut to its own commonest words** | **No** | **Yes,** to as many as are kept in the end |
| **A word's count is divided by** | **The passage's whole length** | **The sum of what is left after leaving out and cutting** |
| Then the heaviest kept, evened, mixed with the question | Yes | Yes |
| First results from | Today's ranking, with folded forms and titles | Its own ranking |

**The comment is right:** they are not the same. It can matter. Take a passage of 100 different words, each once, cut to 10. There each word weighs a tenth of the passage's share, here a hundredth *(arithmetic)*. Long passages count for more there.

The method's first paper (Abdul-Jaleel and others, 2004) weights a text by how likely it makes the question, with smoothing *(from memory; not opened, as [the sources](../research-track/sources-7-a-small-layer-of-meaning.md) say too)*. So neither form is "the" published one.

**The label proposed: "RM3, this page's form (10 passages, 10 words, half)"** and **"RM3, this page's form, chosen"**. The formula and the mark do not change. No sentence of the result may say that a candidate beat RM3 "as published".

## Point 4: cost and the fence

### What is counted, and what is not

`read` adds up, for each missing word, the texts read by A: at most 200 a word (lines 477, 494 to 495). For D it is always 0. **It leaves out** *(code)*:

| Left out | Where | How much |
| --- | --- | --- |
| Postings of the question's word, to find its holders | 314 to 317, 217 to 221 | All of them, copies too, and a sort |
| Postings of every word that stands beside it, for `d(t)` | 308 to 312, 461 | The largest part; see [the cost of rule 1](#what-it-costs). The program keeps them from one question to the next, so its times look better than a first question's |
| Postings of the stand-ins kept | 506 | Up to `L` words |
| Finding equal passages | 297 to 306 | Every passage of the index, once at loading |
| The scan of the dictionary for near spellings | 209 | Every word of the index, but only for a question's word that stands nowhere, neither in a text nor in a title. **So "per word" is too much said** |
| D's postings and its walk | 536 to 550 | Below |

**D's walk is quadratic as written: right.** For each passage that lacks the word, line 546 looks at every passage of the file that holds it.

| A file of 1,000 passages; the word in | Looks as written | Two passes |
| ---: | ---: | ---: |
| 1 | 999 | 2,000 |
| 10 | 9,900 | 2,000 |
| 100 | 90,000 | 2,000 |
| **500** | **250,000** | 2,000 |
| 900 | 90,000 | 2,000 |

*(arithmetic: holders × the others; and counted)*. That is for one word and one file. One pass down remembers the last holder above; one pass up remembers the next below. On 5,000 random files this gave the same nearest passage each time, the earlier on a tie *(worked again)*.

**Proposed:**

- **The mark stays:** at most 600 passages read for 19 questions in 20.
- **Printed beside it,** for A and D apart, the middle, 19 in 20 and the most: texts read; postings visited, with nothing kept from an earlier question; looks of D's walk; entries of the dictionary scanned; words of the question that were widened. And one invented case: a file of 1,000 passages with a question of ten words.
- **The walk is made linear in S8-T36.** It changes no result, and the count of looks then means something for an engine.
- **No sentence calls D cheap because it reads no text.** The page's own "cheapest cure" is about storing and reading. The time is a mark for a later task, as the page says.

### The best first ten that the fence allows

The page already calls number 4 of its count *"the most the joined form can ever change for the better"*. So the comment's "optimistic upper bound" is agreed. A sharper ceiling can be had, **on the choosing halves alone:**

1. Take today's list and the posts for one `c`.
2. Between two posts, sort the passages outside by their true worth, the best first.
3. Behind the last post do the same, and add the right passages outside the fence that are not in today's list. Leave out those that lack a word with a digit; they may never gain.
4. Take nDCG@10 of that list, and its difference to today's. The mean as for a gain; for each `c` and each set.

**What it needs:** today's list and the grades of the *choosing* halves, and no layer. The program already ranks those halves for today's figure. No judging half is ranked or its grades looked at for this.

**What it shows:** how much any layer could gain behind this fence, if it knew the answers. If that is under 0.01 for every `c`, the fence itself forbids the gain on these questions. **What it does not show:** that any candidate can get there; the halves that judge; or anything about a layer without a fence. **It stops nothing.** The registered count and its rule of 30 stand.

*A small example (worked again).* One right passage, which lacks the question's only word. Twelve passages hold the word: all are posts, and the best possible gain is 0, though number 4 counts the question. If only four hold it, the right one can come fifth: 0.3869.

### If the joined form fails

The page says of the forms: *"**Joined** (the only form that is judged)"*. Of *set apart* it says that it keeps today's first 8 and adds 2, *"Marked as a second source"*, and that it *"measures the other way"*. But under "Nothing holds" it says: *"The way to meaning stays the host's vectors or alternates it supplies, and no part is added to the engine"*.

**We agree with the comment:** a failure of the joined form is a failure behind *this fence*. *Set apart* is shown and has no mark, so it can neither pass nor save a candidate here. If it looks good, that is a reason to register a trial of its own, on questions not yet used. It is not a result. The page's advice for today stands: no part is added.

## The notes proposed for HYP-8's page

For the orchestrator, who sets them on the page after ruling. None changes a setting, a grid, a mark or a half.

**1. Under step 1 of candidate A:**

> *Made exact on 26 December 2026, before any choosing run ([S8-T38](../../tasks/S8-T38.md)).* Two passages have the same words when they hold the same words the same number of times; their order does not count. Each count of files is made so: from each file the asker may see, take the set of its different texts that hold the word (for `n` both words, for `N` all its texts; for `m` and `n` only texts that were read). A text belongs to every file that holds it. The count is the number of different sets that do not lie wholly inside another file's. Where no two files share a text, this is the number of files. A file that only repeats passages of one other file so adds nothing, whichever identifier is lower. A file that mixes passages of several others can still move a count, up by one at most, or down. The 200 are 200 different texts, each at the place of its lowest identifier. Above 200 a copy can change which texts are read, but none counts twice.

**2. Under candidate A's table, for "Stored: 0 bytes":**

> *Added on 26 December 2026.* An engine must also know which passages have the same words. That takes a mark for each passage (8 bytes: 80 KB for 10,000, arithmetic) or reading far more than 200 texts. The trial works it out when it loads the files, and prints that work apart.

**3. Under candidate B's guard:**

> *Made plain on 26 December 2026.* This guard asks whether `t` fits the question *somewhere* in the visible files. It does not ask it of the passage returned: one file with `river shore` lets a file with `shore leave` gain. The second view's toy asked both, and its figures below are for its own guard. The guard stays as registered. A narrower one, which asks it of the returned passage, is shown and decides nothing.

**4. Under the table of harm:**

> *Corrected on 26 December 2026.* **Two senses, B:** guarded in part; see the note at its guard. **Two senses, D:** not "holds" but **open in a file on several subjects.** D brings no other word, but it lends the question's word in whatever sense the file used it. **Text planted again and again, A:** "guarded" means copies of one file's passages, as made exact at step 1. Files that mix passages of several others are open.

**5. Under "D acts on one set of three":**

> *Made exact on 26 December 2026, before any judging.* All of D's marks that are taken on judging halves are taken on the text set's: the gain of at least 0.02 with its interval above 0; more than each of the two RM3s gains on the same questions; and the harm, counted over those questions alone. The comparison by the mean of the three sets is printed beside it and is not the mark.

**6. Under rival 2, "RM3, as published":**

> *Label corrected on 26 December 2026.* This is one practical form of RM3: "this page's form". The formula stays. A widely used public one also cuts each first result to its own commonest words before it divides by their sum. The first papers weight texts in another way *(from memory)*. No result here says that something beat RM3 "as published".

**7. Under "Nothing holds" in the last table:**

> *Made plain on 26 December 2026.* "Nothing" means the joined form behind this fence. *Set apart* has no mark here. If it looks good, it needs a registration of its own on questions not used here.

## The comment, statement by statement

| It says | Answer | Where |
| --- | --- | --- |
| Its toy's guard was one shared anchor, with all anchors required in the returned text; the two silent cases were locked | **Right.** The page found the same: *one* gives its figures, *all* does not | The second view |
| Lines 297 to 317 and 442 to 477 count by the selected record's file | **Right** *(code)* | Point 1 |
| Lines 198 to 205 of the test do not exercise it | **Right** *(code)* | Point 1 |
| N 32 to 33; m, n, d 2 to 3; 0.27083333 to 0.40909091; 0.5 to 0.66666667 | **Right** *(worked again)* | Point 1 |
| Equal bags and equal texts are not the same; order matters for contexts | **Right.** It matters for B and not for A | Point 1 |
| Copies are taken out before sampling; a long file can take all 200 places | **Right** *(worked again)* | Point 1 |
| Give a clear guarantee, "or an explicitly narrower" one | **The narrower one.** The full one cannot exist while a file is one witness | Point 1 |
| B's guard lets the stand-in in for all passages | **Right** | Point 2 |
| D's "two senses: holds" is too strong | **Right** | Point 2 |
| `judge_marks` mixes two scopes; the two cases | **Right** *(arithmetic; worked again)* | Point 3 |
| The named source also takes scores, but evens after cutting each document | **Right** *(code)* | Point 3 |
| `read` leaves out postings, copies and D's walk; the walk is quadratic | **Right** *(code)* | Point 4 |
| It leaves out "per-word dictionary scans" | **Partly:** only for a word that stands nowhere | Point 4 |
| It leaves out "term bytes" | **Right.** Texts are counted, not their length. We do not ask for it: at most 200 texts a word | Point 4 |
| The count outside the fence is an optimistic bound | **Right;** the page calls it the most that can change | Point 4 |
| Keep the settings, marks and stop rule | **Agree** | |
| Its own run in another language | **Not checked.** Its figures were made again without its code | |

## What this agreement is worth

The comment's author and this page's may be models of one kind, and the page's author is of ours. That we agree is worth little. The quoted lines, the arithmetic and the plants are worth more: anyone can do them again. The rule was tried by a second counting that shares no line with the program, but one author wrote both the rule and that counting.

**Least certain:** that the lower count is the right side to err on. A single file that gathers all others, such as an export of all notes, would swallow every file it holds whole, and A would then find fewer ties and say nothing of it. How often real folders hold such a file is not known.
