# HYP-7. Where a list ends

**Status: Proposed. A question for research, not a decision to build anything. Registered before any run; nothing here has been run.** Written 24 December 2026 for [S8-T19](../../tasks/S8-T19.md) by Claude Opus 5.6, from [the sources](sources-6-where-a-list-ends.md). The design it would serve is [where a list ends](../design/where-a-list-ends.md).

All marks, grids and limits on this page are the author's *(proposal)*. None is measured. Worked examples are *(arithmetic)* on invented numbers.

## The sentence a run can refute

> *On at least two of the three judged sets, a cut that looks at the scores, chosen on one half of the questions, gives on the other half a mean F at least 0.03 above that of the best fixed number chosen the same way, and takes the last right result from no more questions than that number does.*

F is the harmonic mean of precision and recall, defined below.

**Why it might be true:** questions differ in how many right results they have, and a fixed number cannot. **Why it might be false:** the best published method without training gained 0.003 to 0.005 over a fixed number on the one collection where both were shown *(source)*. Scores may not say where the right ones end.

**What it cannot say:** anything beyond these three sets, word search, and today's engine.

## What every candidate gets

A list of results in the answer's order, 1 to *n*, each with one score, `s1` the first. *n* may be 0. **A cut gives a number `k` from 0 to *n*; results 1 to `k` are kept.** Nothing is scored again or moved.

- **Which score.** Under `content`: `ranking.lexical.score`, since `score` there is only 1 ÷ (60 + place). Under `both`: `score`.
- **Arithmetic.** Scores are read as they stand in the answer, then everything is in binary64, natural logarithms.
- **"Keep while":** go from the first result on and stop at the first that fails. So the kept ones are always the beginning of the list.
- **Ties are never parted.** After a candidate has named `k` above 0, `k` grows while result `k + 1` has the same score as result `k`. Only the fixed number (a) does not do this: it is what `top_k` is today.
- **Empty in, empty out.**
- **Several passages of one file.** Under `content` each is a result of its own. Under `both` the run asks for one passage a file. What a cut does with more is in [the design](../design/where-a-list-ends.md#several-passages-copies-and-ties).
- **Joined copies** are one result. The run joins none.

## The candidates

### (a) A fixed number

**Rule:** `k` is the smaller of `N` and *n*. **Values:** N = 1, 2, … 100. *(100)*
*To a person:* "Show me at most N." *Cost:* none. *Who can do it:* the host, today.

### (b) A share of the best score

**Rule:** keep while `s ≥ p × s1`. **Values:** p = 0.05, 0.10, … 1.00. *(20)*
*To a person:* "Leave out what is less than p as good as the best one." *Cost:* one comparison a result. *Who:* the host, today. A list of one is kept whole. It can never say "nothing fits".

### (c) The largest gap

**Rule:** the gap after place *i* is `s(i) − s(i+1)`, for *i* from 1 to *n* − 1. Let `G` be the largest. If *n* < 2, or `G` = 0, or `G < g × s1`: keep all. Otherwise `k` is the **first** *i* whose gap is `G`, plus `B`, at most *n*. **Values:** g = 0, 0.05, 0.10, 0.15, 0.20, 0.30 with each of B = 0, 1, 2, 5. *(24)*
*To a person:* "Stop at the biggest drop." *Cost:* one pass. *Who:* the host, today. A list of one is kept whole.
*Source:* g = 0 with B = 5 is close to Adaptive-k, which also leaves the last tenth of the list out of its search.

### (d) *Surprise*, the published one without training

**Why this one:** the only untrained method we saw that stood at or above the best fixed number, with BM25, in its authors' own test. **Its needs speak against it here:** it wants a long list that is mostly wrong.

**Rule:**

1. If *n* < 10, or all scores are equal: keep all. *(ours; the paper names no least length)*
2. Sort the scores rising: `x(1) … x(n)`. Work on a stretch from place *lo* to *hi*, at first all. Its excesses are `y = x − x(lo)`, `m` of them; the first is 0.
3. **Fit** a curve with two numbers to the excesses. Let `M` be their mean. For each `θ` in this list: 0, and `10^(−2 + j/20) ÷ M` for j = 0 … 80. For θ > 0: `ξ` = the mean of `ln(1 + θy)`, `σ = ξ ÷ θ`, and the fit's worth is `−m (ln σ + 1 + ξ)`. For θ = 0: `σ = M`, worth `−m (ln M + 1)`. Take the greatest worth, the smaller θ on a tie. If `M` = 0, there is no fit.
4. The curve gives each excess the surprise `u(y) = ln(1 + θy) ÷ ξ`, for θ = 0 `y ÷ M`, and the share `F(y) = 1 − exp(−u(y))`.
5. **How badly it fits:** `W = 1/(12m)` plus the sum over i = 1 … m of `(F(y(i)) − (2i − 1)/(2m))²`.
6. **Trim the top:** while the stretch without its largest score still has at least 5 scores, has a fit, and a smaller `W`: drop that score. Then **trim the bottom** the same way, dropping the smallest, which moves `x(lo)`.
7. With the last fit, a result's surprise is `u(s − x(lo))`, and 0 if `s < x(lo)`. **Keep while its surprise is at least `t`.**

**Values:** t = 0.5, 1.0, … 8.0. *(16)* `k` may be 0.
*To a person:* "Keep what stands out from the ordinary results of this question." *Cost:* some hundred fits of up to 100 numbers; small, not measured. *Who:* the host, today, with some care.
*Where the paper leaves a choice:* its listing fits all scores above the lower end, its text only those not dropped; we follow the text. It names no way to find the best fit; the list in step 3 is ours.

### (e) A share of what the question is worth

**The unit.** Every word of a question has a weight in this engine: `W = w × ln(1 + (N − d + 0.5) ÷ (d + 0.5))`, with `N` the passages the asker may see and `d` those that hold the word, and `w` = 1. A word searched as several forms counts **once,** as the engine does: `d` is that of its most frequent form, and `w` the greatest weight among its forms that some passage holds. Repeated words count once.

- **`held`** = the sum of `W` over the words that some passage holds.
- **`asked`** = `held`, plus `ln(1 + (N + 0.5) ÷ 0.5)` for each word that **no** passage holds. That is the same formula with d = 0. The engine leaves such words out of the score and names those found nowhere in `query_term_unmatched`. A word that stands only in titles counts here as one that no passage holds.

**How the engine reads it** *(added at the orchestrator's review, 24 December 2026, before any run, from the test of the build that prints the unit, task S8-T22; the engine is the measure and the page follows it):*

- A misspelt word that no passage holds, searched as near spellings, **counts as held** when one of those spellings stands in a passage, at that form's weight. It is then not added again in `asked`.
- A word that stands only in titles or file names is held by none, **unless another form of it stands in a passage.**
- Two words of a question with the same forms (two inflections of one stem) count **twice**, as the engine adds both.
- Under `both` the build prints no unit, so (e) and (eb) are judged under `content` only.

**What the unit means:** a passage of average length that holds each word once, and gets nothing for its title, scores exactly `held` *(arithmetic: the word's part is W × 2.2 ÷ 2.2)*. **It is not the highest score.** The highest that words in the text can give is 2.2 times as much, for every question alike. So "a share q of the unit" and "a share q ÷ 2.2 of the text's highest possible score" are the same rule. Titles can add to it, so a share may pass 1.

**Rule:** keep while `s ≥ q × unit`. **Values:** q = 0.05, 0.10, … 1.50 with each of the two units. *(60)* `k` may be 0, and a list of one may be emptied.
*To a person:* "Keep what carries at least this much of my question."
*Cost:* a sum over the question's words. *Who:* **marked: needs something the engine does not give today,** the one number `asked` (or `held`). A host cannot work it out from an answer. For the run the program works it out ([below](#what-the-run-needs-from-the-engine)).

**Why `asked`:** a question whose one telling word stands nowhere still finds passages by its small words. With 1,000 passages a word held by none weighs 7.6, by 100 of them 2.3, by half of them 0.7 *(arithmetic)*. Beside `held` such passages look full; beside `asked` they look as poor as they are.

**What is ours in it** and what stands near it: [the sources, section 6](sources-6-where-a-list-ends.md#6-the-nearest-to-our-own-candidate).

### (eb) Both shares together

**Rule:** keep while `s ≥ p × s1` **and** `s ≥ q × unit`. **Values:** p = 0.1, 0.2, … 0.9 with q = 0.1, 0.2, … 1.0 and each unit. *(180)*
*To a person:* "Leave out what is far below the best, and what carries too little of my question." *Cost and need:* as (e).

### (f) Jumps

Added, since it is the one automatic cut with an exact public rule, and the nearest to a knee.

**Rule:** if *n* < 2 or `s1` = `s(n)`: keep all. For places i = 0 … n − 1: `h(i) = (s1 − s(i+1)) ÷ (s1 − s(n)) − i ÷ (n − 1)`. Going from i = 1: a **jump** is an `h(i)` greater than `h(i − 1)` and than `h(i + 1)`; for the last i, greater than `h(i − 1)` and, if *n* > 2, than `h(i − 2)`. At the `J`-th jump `k = i`. Fewer jumps: keep all. **Values:** J = 1, 2, 3. *(3)*
*To a person:* "Show me the first J groups." *Cost:* one pass. *Who:* the host, today. The rule is Weaviate's, written from its source in our own words.

**Together 403 settings** *(arithmetic: 100 + 20 + 24 + 16 + 60 + 180 + 3)*. **All are run on every set, and none is thinned** ([the lesson of S8-T15](../../tasks/S8-T15.md)).

### Worked examples, for a second hand

*(arithmetic, invented; unit 12)*

| List | (b) p = 0.5 | (c) g = 0, B = 0 | (e) q = 0.5 | (f) J = 1 | Why |
| --- | --- | --- | --- | --- | --- |
| 10, 9, 8, 3, 2.5 | 3 | 3 | 3 | 3 | All see the same drop |
| 9, 5, 5, 1, 1 | 3 | 1 | 1 | 1 | Two gaps of 4: (c) takes the first |
| 5, 5, 5, 2 | 3 | 3 | 0 | 3 | (e): 5 is under 6, so nothing is kept |
| 7 | 1 | 1 | 1 | 1 | With a unit of 20, (e) keeps 0 |
| 10, 2 | 1 | 1 | 1 | 2 | (f) sees no jump in two |
| none | 0 | 0 | 0 | 0 | |

## The data

| Set | What it is | "Right" means | Questions |
| --- | --- | --- | --- |
| **product** | D-WANDS ([data](../test-plan/data.md)), outside the repository, MIT licence | The product is judged *exact*. If two passages of one product come, each is a result and each counts. Beside it, a second table: *exact or partial* | 480 |
| **text** | The repository's own, [`judgments.json`](../../../fixtures/text-search/judgments.json), 270 files, 16 kinds | The passage is of the named file and holds one of the answer's ranges **whole**. A range marked stale is not right | 181, of which 12 have no answer. The form `question` decides; the form `query` is shown |
| **tamil** | The public Tamil set of S9-T15 (on its own branch), outside the repository | The judged document. 201 judgements for 200 questions, so mostly **one** right result | 200 |

**The halves.** SHA-256 of the UTF-8 text of the question's id; its first hex digit: 0 to 7 is the **choosing** half (`A` in the run files), 8 to f the **judged** half (`B`). *(Changed at the orchestrator's review, 24 December 2026, before any cut was worked on any list: the files of lists were ruled with this rule while this page was being written, and one rule is better than two. No result existed under either.)* No set's own marks of tuning and held out are used. Of the judged half only totals are printed, never a row or an id. *Steps D6 and D7 of the plan want a half of the product set unseen. If this run comes first, theirs must be drawn knowing it.*

**What an unjudged result counts as, both ways:**

- **First reading:** it is not right. This decides.
- **Second reading:** it is no evidence. The cut is made on the whole list; then unjudged results are taken out before counting. **On the product set only,** which has judged wrong results. On the other two only right ones are named, so precision would always be 1 and could not judge a cut. There the second reading prints recall and harm alone.
- If the two readings give the product set different verdicts, its verdict is *open*.
- *(Said at the orchestrator's review, 24 December 2026, before any run:)* the cut is named once, by the first reading. The second reading counts the same named settings again, with an oracle of its own; it does not choose anew.

**The questions put:** word search, `top_k` 100, `candidate_k` 100, all else as the engine's defaults, over an index of each set with nothing hidden. `content` decides; `both` is shown. Each is counted on the whole list and once more on its first 10, as most callers ask for few; the whole list decides. *(Said at the orchestrator's review, 24 December 2026, before any run, as the program built for the run has it: "on its first 10" means that the list is first shortened to its first 10 results and each cut is then worked anew on those 10 scores, as for a caller who asked for 10. It is not the end found on 100, shortened to 10. For (a), (b), (e) and (eb) the two are the same; for (c), (d) and (f) they are not, and (d) keeps everything on a list of fewer than 10.)*

## What is counted

For a question with `R` right results in its list (`R` > 0), a cut at `k` with `r` right ones kept:

- **Precision** r ÷ k (0 if k = 0). **Recall** r ÷ R: against what the list held, not against all there is. **F** = 2r ÷ (k + R).
- **Harmed:** r = 0. The share of such questions is the harm.
- **Kept:** k, and the UTF-8 bytes of the kept passages' text.

Each is averaged over questions, one question one vote. **A question with R = 0 is in none of these.** Those are counted apart, as *nothing there*: how many results are still shown (mean, median), and the share with an empty list. For the text set the 12 without an answer are shown apart from those the engine missed.

**The oracle** takes for each question the `k` from 1 to *n* with the best F, the smallest on a tie.

## How a setting is chosen, on the choosing half only

Three aims, one for each step of [the setting](../design/where-a-list-ends.md#the-setting). **The best fixed number is chosen by the same aim.** Ties go to the smaller mean kept, then to the order of this page.

| Aim | Among | Take |
| --- | --- | --- |
| **balanced** | For the fixed number: all. For a cut: settings that harm no more questions than that number does; if there are none, all | The highest mean F |
| **broad** | Harm at most 2 %, mean recall at least 0.90. Here every cut but (a) keeps at least the first result and its ties | The smallest mean kept |
| **strict** | Harm at most 10 % | The highest mean precision |

**One cut is named before the judged half is looked at:** for each set and aim, the best setting over all of (b) to (f). It alone is judged. The best of each letter is printed too, as information: with six letters, the best seen afterwards would flatter itself.

## The marks

**For HYP-7, with the aim *balanced*, on the judged half of each set:**

| | Verdict for that set |
| --- | --- |
| **The oracle's** mean F is less than **0.05** above the best fixed number's | **The idea ends for this set.** There is nothing to win. Looked at first |
| The named cut's mean F is at least **0.03** above the fixed number's, **and** a 95 % interval over questions leaves out 0, **and** it harms **no more questions**, **and** with the halves changed over it is still at least 0.01 above without more harm | **Passed** |
| The named cut is less than **0.01** above, or below | **Refuted for this set:** a plain number is as good |
| Anything else | **Open** |

*(Said plainly at the orchestrator's review of the test of S8-T21, 24 Dec 2026, before any run:)* **"with the halves changed over"** means that the cut and the fixed number are chosen anew on the other half, by the same aim, and judged on the half that chose first. It does not mean the same named cut judged on the half that named it. Of the two readings this is the stricter, and it is what the program does.

*The interval:* the differences question by question, drawn again 10,000 times with seed 7, the middle 95 %.

**The sentence stands** if at least two sets pass. **It falls** if two sets are refuted or ended. Otherwise it is open. Each set's own verdict is printed whatever the others say.

**For the other two steps,** which decide nothing about the sentence. A step is worth offering on a set only if on the judged half:

- **broad:** harm at most 3 %, mean recall at least 0.85, and mean kept at most 0.8 of what the fixed number of that aim keeps;
- **strict:** harm at most 12 %, and mean precision at least 0.03 above that number's.

**For *nothing there*** there is no mark: the sets hold too few such questions (12 in the text set, about 6 in a half). The figures stand beside the harm of the same setting, since an emptied list is good for the one and is the harm of the other.

**Can a plain number win?** Yes, in three ways: it is chosen from 100 values by the same aim, a tie is its win, and a cut may not harm even one question more.

## What the run needs from the engine

- **The first 100 with scores:** given today.
- **The unit of (e):** not given by the released engine. *(Changed at the orchestrator's review, 24 December 2026, before any run.)* It is taken from a **scratch build of the engine itself** (task S8-T22), which prints `held` and `asked` beside an answer that is otherwise equal, byte for byte, to the released engine's. The engine's own counts and weights are nearer to the truth than a second hand's working of them; the reference in Python is not used.
- **It must prove that first.** For every question of a set, the scratch build's answer with the added members taken out is equal to the released build's; and no result's lexical score is above the ceiling that the same task defines and shows for it. **One failure on a set, and (e) and (eb) are not judged on it;** the rest goes on, and the report says so.
- *(Said plainly at the same review, before any run:)* **(e) and (eb) are judged on a file only if the proof is there for every question that is counted in it:** each such question has its unit, the file's check was made for all of them, and it found every answer equal and no score above the ceiling. One counted question without a unit, or a file whose check covers fewer questions than are counted, and (e) and (eb) are not judged on that file at all; the rest goes on and the report says so. A refused question is in no figure and does not count here. A unit `held` of 0 is a unit: the threshold is then 0, the list is kept whole, and the report says for how many questions that was so.

## What each result would mean

- **Two sets pass:** the design page gets its figures and goes to the maintainer as a proposal, off unless asked for. If the named cut is (e) or (eb), it also needs the engine to give or use the unit ([VQ-361](../open-questions.md)).
- **A plain number is as good:** the steps, if wanted at all, are fixed numbers, and the design page says so.
- **The oracle ends it on a set:** lists of that kind need no cut.
- **Different cuts win on different sets:** no single rule is proposed. That is a result.

## Weakest point

1. **The sets are small.** A half of the text set has about 85 questions with an answer. If the differences between questions spread by about 0.25, a gain must be near 0.05 to be told from chance *(arithmetic on a guess)*. That set may stay open whatever is true.
2. **Three sets, three shapes, none a person's own notes.** On the Tamil set nearly every question has one right document, so the best fixed number may be 1 and the oracle will look large.
3. **F treats a wrong passage shown and a right one lost as the same size of fault.** For a person or a model they are not. That is why there are three aims.
4. **Many settings (403) are tried on few questions.** Naming one cut beforehand guards the judged half, not the choice.
5. **An unjudged result is seldom surely wrong,** on the text and Tamil sets above all.
6. Author, builder and tester are models of one family.
