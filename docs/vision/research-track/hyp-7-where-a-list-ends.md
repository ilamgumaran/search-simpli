# HYP-7. Where a list ends

**Status: Proposed. A question for research, not a decision to build anything. Registered before any run; nothing here has been run.** *(Added 24 December 2026, after the run: it has since been run once, and [the sentence is open](#as-run).)* Written 24 December 2026 for [S8-T19](../../tasks/S8-T19.md) by Claude Opus 5.6, from [the sources](sources-6-where-a-list-ends.md). The design it would serve is [where a list ends](../design/where-a-list-ends.md). *(Added 27 December 2026: a second registration, on fresh questions, is [HYP-7b](hyp-7b-on-fresh-questions.md). This page and its result are not changed by it.)*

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

---

*Everything above is the registration, as it stood when the run was made. Everything below was added on 24 December 2026, after the run, by Claude Opus 5.6. No mark, grid, candidate or reading above was changed.*

## As run

**The sentence is open.** One set of three passed, one is refuted, one is open. It stands with two passes and falls with two refusals; it has neither.

Run once, on 24 December 2026, by the orchestrator ([S8-T19](../../tasks/S8-T19.md), ruling 23). Nothing had been run on a real list before it, and nothing was run again.

- **The program:** `scripts/research/list_cut.py` at commit `ddaf4e1d` of the branch `task/S8-T21`, sha256 `cd89510becd2b16f0e08797c28d7bb78632c14c6923e03b08d18c5ab9db00c5f`. It is not on this branch yet. All 403 settings were worked on every file they can be judged on.
- **The lists:** eight files made by S8-T20, second pass. Three decide, all under `content`. Five are shown.
- **The output:** the named cuts `a721cdda`, every figure `ea957a22`, the table `a6cb9af5` (first eight digits of each sha256).
- **The unit of (e)** was proved for every question of the four `content` files, so (e) and (eb) were judged on them. Under `both` there is none, as registered.

| File | Part | sha256 |
| --- | --- | --- |
| product, `content` | decides | `298e260a8d1e2b16e9e29988ebfdcf276e628a7de0da72d440be9aef88d0f577` |
| text, form `question`, `content` | decides | `79467499add61155aeb3a57982d114698a67316fec4b692330a4e82b22483393` |
| tamil, `content` | decides | `f6a3f4c16f42b8fa8be7f386fcaf3e1a869033af68afd4e0e5f29840a2712233` |
| product, `both` | shown | `2965052e1ccbe96a97de8936ee7629f5e9a3aa8073f7ff7433840485eecef7d8` |
| text, form `question`, `both` | shown | `1e98ce2288e1a6db1d90e73d9a400639acc8f0a075422694342eb28a9ae5f63d` |
| tamil, `both` | shown | `2d2263e4db740fad53da698840fb8978c9223808717cbf109cc1147be858160b` |
| text, form `query`, `content` | shown | `c5e64f2d76cdae936af0b6d903df5ea8f6cfb0dc1d430e26316f393e654c2855` |
| text, form `query`, `both` | shown | `1fe82c934b7d3cbd4da527bf2ac263d4fb03fb0611ee4b4edba42db2cdb201dc` |

**How to read the figures.** All are the program's, on the judged half, under `content`, on the whole list and by the first reading, unless a line says otherwise. Counts of questions are the program's too. A percentage or a difference that the program does not print is marked *(arithmetic)*.

| Set | Questions, choosing half / judged half | With a right result in the list, and so counted |
| --- | --- | --- |
| product | 265 / 215 | 199 / 164 |
| text | 98 / 83 | 84 / 72 |
| tamil | 111 / 89 | 95 / 82 |

### What decides: *balanced*, on the whole list

| | product | text | tamil |
| --- | --- | --- | --- |
| Best fixed number, chosen on the other half | 59 | 1 | 1 |
| **The cut named** | (b) p = 0.65 | (eb) p = 0.9, q = 0.3, `held` | (b) p = 1.0 |
| F of the number / of the cut | 0.3687 / 0.4880 | 0.5009 / 0.5573 | 0.4593 / 0.4593 |
| **Mark 1:** the oracle at least 0.05 above the number | **met,** 0.6472 (+0.2785) | **met,** 0.7034 (+0.2025) | **met,** 0.6123 (+0.1529) |
| **Mark 2:** the cut at least 0.03 above | **met,** +0.1193 | **met,** +0.0564 | **missed,** 0.0000 |
| **Mark 3:** the interval leaves out 0 | **met,** 0.0814 to 0.1587 | **met,** 0.0241 to 0.0941 | **missed,** 0 to 0 |
| **Mark 4:** no more questions harmed (cut against number) | **missed,** 7 against 4 of 164 | **met,** 25 against 31 of 72 | met, 44 against 44 of 82 |
| **Mark 5:** halves changed over, at least 0.01 above | **met,** +0.0586 | **met,** +0.0133 | **missed,** −0.0433 |
| the same, without more harm | met, 0 against 1 of 199 | met, 26 against 35 of 84 | met, 26 against 40 of 95 |
| Second reading | open, +0.1246 | passed, +0.0847 | recall and harm only |
| **Verdict** | **open** | **passed** | **refuted:** a plain number is as good |

- **The product set is open for one reason:** three questions more lost their last right result. Every other mark is met. The interval of the harm's difference holds 0 (−0.018 to 0.055), so three questions may be chance. The page allows not one more, and that rule is not softened afterwards.
- **The text set passes, and narrowly in one place.** With the halves changed over the gain is 0.0133 where 0.01 is asked.
- **The Tamil set is refuted because the choosing half named a cut that is the number.** A share of 1.0 keeps the best result and its ties. No result was tied with the best on the judged half, so it kept exactly one result, as N = 1 does.
- With the halves changed over, other cuts were named: (c) g = 0.3, B = 0 for product, (eb) p = 0.8, q = 0.4, `held` for text, (b) p = 0.75 for Tamil.

### The other two steps, on the whole list

They decide nothing about the sentence.

| Step, set | Fixed number | Cut named | Harmed, cut / number | Recall of the cut | Precision, cut / number | Mean kept, cut / number | The program says |
| --- | --- | --- | --- | --- | --- | --- | --- |
| *broad,* product | 76 | (b) p = 0.6 | 5 / 2 of 164 (3.05 %) | 0.914 | 0.385 / 0.319 | 70.9 / 75.3 | **not worth offering** |
| *broad,* text | 50 | (eb) p = 0.3, q = 0.1, `asked` | 5 / 2 of 72 (6.9 %) | 0.927 | 0.182 / 0.120 | 25.6 / 39.7 | **not worth offering** |
| *broad,* tamil | 56 | (eb) p = 0.1, q = 0.1, `held` | 3 / 4 of 82 (3.7 %) | 0.963 | 0.050 / 0.045 | 46.1 / 44.7 | **not worth offering** |
| *strict,* product | 8 | (b) p = 0.8 | 18 / 24 of 164 (11.0 %) | 0.636 | 0.534 / 0.486 | 36.2 / 8.0 | **worth offering** |
| *strict,* text | 19 | (c) g = 0.3, B = 0 | 7 / 8 of 72 (9.7 %) | 0.861 | 0.440 / 0.150 | 40.6 / 16.4 | **worth offering** |
| *strict,* tamil | 19 | (c) g = 0.3, B = 0 | 8 / 15 of 82 (9.8 %) | 0.902 | 0.380 / 0.063 | 37.1 / 17.8 | **worth offering** |

- *broad* missed its mark of harm on all three sets. On product and Tamil it also missed its mark of size (0.94 and 1.03 of what the number keeps, where 0.8 is asked *(arithmetic)*).
- *strict* met both of its marks on all three. **It is not a short list:** see [below](#beyond-the-verdict).

### On the first 10

The cut is worked anew on the first 10 scores. This was registered as shown; the whole list decides.

| | product | text | tamil |
| --- | --- | --- | --- |
| Questions counted, judged half | 144 | 61 | 63 |
| *balanced:* number, cut named | 10; (c) g = 0.3, B = 0 | 1; (eb) p = 0.9, q = 0.3, `held` | 1; (b) p = 1.0 |
| F, number / cut | 0.6273 / 0.6808 | 0.5929 / 0.6598 | 0.5979 / 0.5979 |
| Gain and interval | +0.0535 (0.0245 to 0.0861) | +0.0669 (0.0284 to 0.1106) | 0 |
| Harmed, cut / number | 0 / 0 | 14 / 20 | 25 / 25 |
| Halves changed over | +0.0458, but 2 harmed against 0 | +0.0154, 13 against 22 | −0.0510, 11 against 25 |
| F of the oracle | 0.8239 | 0.8225 | 0.7761 |
| *balanced* | **open** | **passed** | **refuted** |
| *broad* | not worth offering | not worth offering | not worth offering |
| *strict* | worth offering | **open** (the readings differ) | worth offering |

### The files that are shown

| File | *balanced*, whole / first 10 | *broad* | *strict* |
| --- | --- | --- | --- |
| product, `both` | open / open | not / not | worth / worth |
| tamil, `both` | refuted / refuted | not / not | worth / worth |
| text `question`, `both` | passed / passed | not / not | not / not |
| text `query`, `content` | open / open | open / not | open / not |
| text `query`, `both` | open / open | open / not | not / not |

**The product and Tamil files under `both` hold the same lists as under `content`** (S8-T20's report), so they are no second witness.

### One place where the program and this page differ

This page gives the second reading in full to the product set only, and to the other two recall and harm alone. The program gives it in full to every file that holds a result judged wrong. The text files hold some: the ranges marked stale. So the text set got two full readings, and where they differ the program says *open*.

**The sentence is not touched:** on the whole list with *balanced* the text set passes in both. By this page's words alone *strict* on the first 10 of the text set would be "worth offering" and not *open*, and some *open* cells of the shown form `query` would be what the first reading says. The program's words are printed above, unchanged.

## Beyond the verdict

**Everything in this section was seen after the fact. It decides nothing and proves nothing.** It says where to look, not what is true. The figures are for the judged half, the whole list and `content`, unless said otherwise.

**1. A share of the best score was the kind named most often, and its number differed each time.** Of the nine cuts named on the whole list, four are (b), three are (eb) and two are (c). For *balanced* the share was 0.65, 0.9 and 1.0. None of the three does the work of the others:

| *balanced* cut named on | read on product (number: 0.3687, 4 harmed) | read on text (0.5009, 31) | read on tamil (0.4593, 44) |
| --- | --- | --- | --- |
| product: (b) 0.65 | **0.4880,** 7 | 0.5532, 16 | 0.4366, 29 |
| text: (eb) 0.9, 0.3, `held` | 0.3864, 29 | **0.5573,** 25 | 0.4707, 39 |
| tamil: (b) 1.0 | 0.1634, 64 | 0.5102, 31 | **0.4593,** 44 |

*(F, then questions harmed.)* *Surprise* (d) and the jumps (f) were named nowhere. With *balanced*, the best (d) was 0.0036 above the fixed number on product, 0.142 below on text and 0.125 below on Tamil.

**2. The unit added nothing where it was named.** On the judged half of the text set the named (eb) and (b) p = 0.9 alone are equal in every figure of the output: the condition on the unit made no difference. It was named because on the choosing half it stood 0.0012 higher in F. Under `both`, where there is no unit, (b) p = 0.9 was named and the text set passes as well (+0.0612, interval 0.0264 to 0.1029, 22 harmed against 28). The unit **alone,** (e), was 0.036 above the fixed number on product, 0.097 below on text and 0.050 below on Tamil.

**3. *Strict* gives longer lists than its fixed number.** On the text set it keeps 40.6 results on average against 16.4, and 16,806 bytes against 3,907. On Tamil it is 37.1 against 17.8, on product 36.2 against 8.0. *The likely reason (reasoning, not counted):* (c) keeps everything where no gap is large enough. So a question gets either very few results or all of them. Precision is averaged over questions and the mark never looks at size. For the 8 text questions without an answer, half or more still got 100 results (median 100, mean 63.1). A person who asks for *strict* expects a short list, and this is not one.

**4. "No more often than the fixed number" can still be often.** On text and Tamil the best fixed number for F is **one single result.** The cut that passed on the text set loses the last right result in 25 of 72 questions, 35 % *(arithmetic)*; the number loses it in 31. On Tamil both lose it in 44 of 82. The plain first 5 lose it in 15 of the 72 and in 24 of the 82, the first 10 in 11 and in 19. "Passed" says that the cut beats the best number *for F.* It does not say that a person should be given it.

**5. The oracle is far off.** The best end for each question would add 0.15 to 0.28 in F to the fixed number. The named cuts took 43 % of that on product, 28 % on text and none on Tamil *(arithmetic)*. There is much to win, and the scores alone, by these rules, show only part of where it lies.

**6. If partly right products count as right, the gain on the product set turns into a loss.** In the registered second table (*exact or partial*), the same named cut is 0.054 **below** its number (interval −0.093 to −0.016). The settings were chosen for *exact*, so this is no fair trial of a cut for partly right ones. It shows that the gain hangs on what one calls right.

**7. What it saves** is large only against the list without a cut. *Balanced* against all results the list held (at most 100):

| | Results, uncut / cut | Bytes of passages, uncut / cut | Right results kept, mean recall |
| --- | --- | --- | --- |
| product | 98.6 / 62.1 | 138,681 / 87,331 | 0.875 |
| text | 72.6 / 1.5 | 29,617 / 274 | 0.572 |
| tamil | 67.2 / 1.0 | 445,085 / 5,660 | 0.457 |

Against the best fixed number *balanced* saves nothing: it keeps slightly more on product (62.1 against 58.6) and text (1.5 against 1.0), and the same on Tamil.

**8. Where nothing in the list is right,** the named *balanced* cuts say so hardly ever. On product they still show 55.0 results on average for 51 such questions (the number: 58.8) and empty none. On text they show 1.5 for the 8 questions without an answer and empty none that was not empty before. Rules that can empty a list did it: (e) q = 0.4, `asked` left 5 of those 8 empty, one of which was empty anyway. It also stood 0.097 below the fixed number in F.

**9. The text set's two forms.** Short queries (`query`) are open and not passed: +0.0437 with an interval that holds 0 (−0.0094 to 0.0967). By the first reading *broad* was worth offering there: (b) p = 0.35 harmed none of 72, with a recall of 0.980 and 7.2 results against 10.3. The second reading does not agree, so the program says *open*. The form `question` decides, and there *broad* failed.

**10. The first 10 against the whole list.** The three verdicts for *balanced* are the same. (b), (e) and (eb) cut at the same place either way; (c), (d) and (f) do not. For product the kind named changed from (b) to (c). Which of the two depths a rule should look at is asked on the branch of S8-T25 (VQ-366); this run names no rule that would need the answer now.

### Where a reader might be tempted

These cuts did better on the judged half than the one named. **They were not named, so they prove nothing.** With 403 settings and few questions, some will always look good afterwards.

| Set, *balanced*, whole list | Seen on the judged half | Why it does not count |
| --- | --- | --- |
| product | (c) g = 0.2, B = 0: +0.1135, 3 harmed against 4. It would have met marks 2 to 4 | On the choosing half its F was 0.482 against 0.515 for the cut named. It keeps 83.7 results |
| tamil | (c) g = 0, B = 0: +0.0352, 31 harmed against 44; (eb) p = 0.8, q = 0.2, `asked`: +0.0327, 33 harmed | On the choosing half both were **below** N = 1. Both intervals hold 0 |
| all three | (b) p = 0.8 stands above the fixed number in F on each set | It harms 18 against 4 on product; on the choosing half of Tamil it was below N = 1. No setting for all sets together was registered |

**A next trial needs new questions.** The judged halves of these three sets are now seen, in totals, for all 403 settings.

## What it means

By [the section that was written beforehand](#what-each-result-would-mean):

| What was written | Did it come so? |
| --- | --- |
| Two sets pass: the design goes to the maintainer as a proposal | **No.** One did |
| A plain number is as good: the steps, if wanted at all, are fixed numbers | **On Tamil, yes. On text, no.** On product not decided |
| The oracle ends it: lists of that kind need no cut | **No,** on none of the three |
| Different cuts win on different sets: no single rule is proposed | **This is the nearest.** Only one set was won, but each set named another number, and *strict* named another kind for product than for the other two. **No single rule is proposed. That is a result** |

- **For *balanced*:** its promise held on one set. On product it did better in F and hid the last right result more often; on Tamil it was the same as one result.
- **For *broad*:** its promise did not hold on any of the three. By the design's own rule it is not offered.
- **For *strict*:** its promise about harm held on all three. The words "few, and mostly right" did not: the lists are not few, and mean precision is 0.38 to 0.53.

### Not said by this run

Anything about a person's own notes, vectors, joined lists, several passages of one file under `both`, a cut chosen for all sets together, time, or whether people prefer the shorter list.

### The weakest points, as they turned out

1. **The sets are small, and it shows.** Three questions decide the product set. On the text set the gain with the halves changed over passed by 0.0033.
2. **Tamil has one right document a question.** The best number is 1, F can hardly do better, and the choosing half named the same thing. That set says little about lists with several right results.
3. **F and one result.** On two of three sets F prefers a single result, although that loses every right result of the list in 31 of 72 and in 44 of 82 questions. Whoever reads "balanced" expects something else. The three aims did not cure this.
4. **Unjudged results.** On text and Tamil a good passage that nobody named counts as wrong. This favours short lists. It cannot be put right from these files.
5. **The product set's judged half is now seen,** in totals. Steps D6 and D7 of the plan must be drawn knowing this.
6. **The aim *strict* had a hole:** no mark for size. It was registered so by this page's author.
7. Author, builder, tester and the writer of this result are models of one family.
