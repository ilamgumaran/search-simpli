# HYP-9. What the small words of a question should weigh

> **If you write questions for [set 1](../../../research/sets/set-1/README.md), stop here** until that set is frozen. This page says which words are weighed, and a question written with that in mind is no fair question.

**Status: Proposed. A question for research, not a decision to build anything. Registered before any question exists; nothing here has been run.** Written 27 December 2026 for [S8-T44](../../tasks/S8-T44.md) by Claude Opus 5.6. The maintainer agreed to the trial on that day ([VQ-384, option (b)](../open-questions.md#answered)). It follows [the sketch in the answer to the fourteenth comment](../reviews/2026-12-27-a-fourteenth-comment-answered.md#a-sketch-what-a-registration-would-have-to-fix-before-any-run).

Every list, factor, count and mark is the author's choice *(proposal)* unless its row says whose it is. [All choices with their reasons](#the-choices-and-why) stand in one table. Sizes are *(arithmetic)*. Examples are invented.

## The sentence a run can refute

> *On fresh English questions typed as sentences, today's ranking with one lower weight for 74 listed small words gains at least 0.01 in mean nDCG@10 over today's ranking, and puts the right one of two opposed answers first no less often than today does.*

**Why it might be true:** leaving 80 such words out gained +0.0944 on one generated set of 75 questions (98.75 % interval +0.0365 to +0.1637), and a shorter list of 33 +0.0455 ([S8-T40](../../tasks/S8-T40.md)). **Why it might be false:** the same drop gained nothing on questions about goods (−0.0011). The set that gained was generated and small, and in a small library a small word may stand in few texts and so weigh much *(reasoning; the cause was not measured)*. And some of these words carry the question: *from the harbour* is not *to the harbour*.

**What it cannot say:** anything about large libraries, about Tamil or any language but English, about real people's notes, or about questions typed as loose key words.

## The arms

| Arm | What it does | Its part |
| --- | --- | --- |
| **Today** | Every word weighs what it weighs now | What the others are compared with |
| **The drop** | The listed words are taken out; a question of listed words only stays as typed | A control. It can pass no mark and is no candidate |
| **The lower weight** | A listed word counts by a factor `f` between 0 and 1 | **The only candidate** |

### The list

**S74** is the longer list of S8-T40 (80 words, `L80` in [small_layer.py](../../../scripts/research/small_layer.py)) without *no, not, before, after, all, any*. Those six are left out by the maintainer's choice of option (b); they keep their full weight in every arm. The 74 words, in byte order:

```text
a about am an and are as at be been but by can could did do does find for from
get got had has have how i if in into is it its many me much my of on or our
should show so tell than that the their them then there these they this those to
us was we were what when where which who whom whose why will with would you your
```

SHA-256 of the 74 words joined by single spaces, UTF-8, no line end: `823bea7e2baee074e722f1d7651ce09ca452fef4238c6dc1246a77468a9bb7e2`. The program checks it. **The list is fixed here.** Another list is another registration.

A question's word is compared with the list as the analyser reads it (`core.tokenize`), before it is joined with other forms or near spellings. A form or a near spelling of a listed word gets that word's factor, since it stands for it.

### The lower weight, exactly

Write `g(w) = f` for a listed word `w` of the question and `g(w) = 1` for every other. Words are taken once each, as today.

| Part of the score | Today | With the lower weight |
| --- | --- | --- |
| A passage's text | the sum over the question's words of `part(w)` | the sum of `g(w) × part(w)` |
| A file's name | `2.5 × (sum of title part(w)) × coverage` | `2.5 × (sum of g(w) × title part(w)) × coverage` |
| Coverage | words of the question that the name holds ÷ all words of the question | `sum of g over the words the name holds ÷ sum of g over all words of the question` |

`part(w)` is today's: the rarity times the dampened count, for a word with other forms the best of them. **Nothing else changes:** not the rarities, not the lengths, not which forms join a word, not where the name's part is added (to the file's best passage by its new score), not how ties are broken. Passages with a score of 0 are not listed.

- `f = 1` is today's list, bit for bit.
- `f = 0` is the drop's list, wherever one word remains.
- A question of listed words only: `f` for every word would shrink the text's part and the name's part alike and leave the coverage as it is, so the order is today's. The program gives today's list there.
- A question without a listed word is not touched.

**The factor.** `f` is one of 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9. All nine are tried on the tuning half, none left out. 0 is not among them: a word that weighs a little still parts two passages that are otherwise equal, and that is the difference from the drop. **How `f` is chosen:**

1. For each `f`, the mean gain on the ordinary tuning questions, each writer's set counting the same.
2. Only those `f` are looked at whose net loss on the tuning pairs, counted as [below](#what-is-counted), is not above 0. If there is none, those with the smallest net loss.
3. Among them the greatest gain wins; if two are equal to nine decimals, the larger `f`.

It is then used on the judging half once, whatever its gain on the tuning half was.

### What computes it

**A program outside the engine,** as S8-T40 ran its bar: plain Python over the reference index (`core.build_index`, the passages and settings of today: `k1` 1.2, `b` 0.75, the name's weight 2.5, English and other forms joined as today). It lies under `scripts/research/`, uses `Model` of [small_layer.py](../../../scripts/research/small_layer.py) for today's parts, and has its own tests. It does not exist yet; the task that runs the trial writes it. **No engine code, no option and no contract word is needed for the trial.** What an engine would do if the answer is yes (which words, which languages, who switches it, what the answer says about it) is not decided here and follows from no result here.

**Before anything counts,** the program shows, on every tuning question and on invented ones:

1. Today's arm gives the reference's own list, passage by passage, with equal scores.
2. `f = 1` gives today's list; `f = 0` gives the drop's.
3. A question without a listed word has the same list in every arm.
4. Two runs give the same bytes.

If one of these fails, nothing is judged.

**Protected words, on invented cases only.** The program can be given words of one question that keep their full weight: a quoted phrase, a code, a file's name that is itself a small word. Its builder writes such cases as tests of the program (a file named with a listed word; a code that holds one). They count for nothing in the verdict. How a host would say which word is protected needs words in a contract, and the maintainer did not choose that (option (d)).

## The questions

[Set 1](../../../research/sets/set-1/README.md), English, invented, fresh. **At the time of this page it does not exist.** Two writers work apart, each with a folder of texts and questions of its own. Each writer's folder is searched as a library of its own, and is called a set here.

| For each writer | Written | Tune | Judge |
| --- | ---: | ---: | ---: |
| `same-words`: one fact, in the file's words | 60 | 18 | 42 |
| `other-words`: one fact, in other words | 40 | 12 | 28 |
| `about`: which text is about this | 30 | 9 | 21 |
| `two-places`: an answer that lies in two places | 20 | 6 | 14 |
| `number`: a number, a date or a code | 20 | 6 | 14 |
| `by-name`: asked by the name of a file or folder | 30 | 9 | 21 |
| **Ordinary questions** | **200** | **60** | **140** |
| **Opposed pairs, both answers there** (four kinds of ten) | **40 pairs** | 12 pairs | **28 pairs** |
| Opposed pairs, only one answer there (`one-sided`) | 10 pairs | 3 pairs | 7 pairs |

**Both writers together, judging half: 280 ordinary questions and 56 pairs with both answers there, which are 112 questions.** In all 600 questions are written.

**The split.** Within each writer's set and each kind (and for pairs within each kind of opposition), the units are put in order of the SHA-256 of `<set>`, a tab and `<unit's id>`, as UTF-8. The first three in ten are tuning, the rest judging. A unit is one question, or one pair whole. `<set>` is the name of the writer's folder (`writer-a`, `writer-b`); a unit's id is the question's `id`, and for a pair its `pair`. The 10 one-sided pairs of a writer are one kind of their own here. So the split is fixed by the ids alone, and nobody chooses it.

Both halves ask about the same texts. The choice of `f` has thus seen the judging half's *texts*, never its questions.

**The set is held out but not blind.** It lies in a public repository. The builder of the program is told not to open the judging half's questions; the program prints of the judging half ids, counts and totals, and nothing of it before its one run. **Every variant is fixed on this page before the first question is written.** That order, and not secrecy, is what protects the trial.

## What is counted

**A right passage** is a passage of the marked file that holds at least one marked line. All right passages are worth 1, all others 0. Two passages that overlap on a marked line are both right, in every arm alike.

**Gain.** For each ordinary judging question nDCG over the first ten passages, less today's. Mean within each set, then the mean of the two. The 95 % interval by 10,000 draws of questions with replacement within each set, seed 9, the 250th value from either end.

**Pairs.** Two questions that ask opposite things, with one answer each, in two files. For each of the two questions, in the first ten passages:

| Outcome | When |
| --- | --- |
| *Right first* | A passage with the question's own answer comes before any passage with the other's |
| *Wrong first* | The other way round |
| *Neither* | No passage with either is in the ten |

A question is **turned wrong** if it is *right first* today and not so in the arm, and **turned right** the other way round. **Net loss** = turned wrong − turned right.

**Harm on ordinary questions.** How many fall by more than 0.05 and how many rise by more than 0.05; how many had a right passage in the first ten today and have none in the arm.

## The marks

All on the judging half, for the lower weight at its chosen `f` against today.

| | To pass | Refuted if |
| --- | --- | --- |
| **Gain** | Mean gain at least **0.01**, **and** the interval's lower end above 0, **and** neither set under −0.005 | Mean gain under **0.005**, **or** the interval's upper end under 0.01 |
| **Pairs** (112 questions) | Net loss at most **0** | Net loss **6** or more |
| **Falls** | Falls over 0.05 are at most half as many as rises over 0.05 | |
| **Last right passage lost** (280 questions) | At most 1 in 100: **2 questions** | More than 3 in 100: **9 questions** or more |

- **The sentence holds** if all four pass.
- **Refuted** if any cell of the last column is met. Then the answer is: leave the small words' weight as it is.
- **Open,** which is no answer, is everything between. Nothing follows from it, and no second look at the judging half is taken.

**What can be seen.** The half-width of an interval is 1.96 × s ÷ √n and a true gain is found four times in five from 2.8 × s ÷ √n, where `s` is how much the differences spread *(arithmetic)*:

| Spread `s` of the differences | Half-width, 280 questions | Gain found 4 times in 5 |
| ---: | ---: | ---: |
| 0.05 | 0.006 | 0.008 |
| 0.10 | 0.012 | 0.017 |
| 0.15 | 0.018 | 0.025 |
| 0.22 | 0.026 | 0.037 |

For the drop in S8-T40's text set the interval implies a spread of about 0.22 *(arithmetic)*. The lower weight should spread less, and how much less is not known. **So a gain as large as the one that raised the question would be found, and one that is only just 0.01 will most likely end open.** 0.01 is kept because it is this track's mark, not because the set can show it.

## Shown, and never judged

- **The drop** (S74 taken out) against today, and the lower weight against the drop, each with its interval and its pairs. This tells whether a little weight is better than none.
- The drop of all 80 words, so that this set can be laid beside S8-T40's.
- **Which part makes the gain:** the factor in the text's part only; in the name's part and its coverage only.
- The other eight factors, on the judging half, after the verdict is written.
- Each writer's set, each kind of question, each kind of opposition, and the one-sided pairs: for the question whose answer is missing, how often the opposite answer stands first.
- Recall in the first ten. How many of the questions hold a listed word, and how many change at all.

## The run

One judging run. The program ranks the tuning half freely. It ranks the judging half only when told to by a flag of its own, with the chosen `f` and the commit of the frozen set, and it refuses if a judging record is already there. If the run breaks off before a figure is printed, it may be started again and the Report says so. **After a figure is seen there is no second run,** no mark is moved and no question is taken out.

Taken out **before** the freeze, by the reviews: any question found faulty. Its writer writes another of its kind, so that the counts above hold. If they do not hold at the freeze, the trial waits.

**The run is a later task and is not filed.** It needs the frozen set, a builder for the program and a tester. Nothing is downloaded.

## The choices, and why

| Fixed | Whose choice | Why |
| --- | --- | --- |
| Three arms, one lower weight; the drop as a control; the six words left out; pairs from the start | **The maintainer's**, option (b) of VQ-384 | |
| Two writers; review; the questions in git | **The maintainer's words** | |
| S74 made from L80, not from the 33 words | Author | L80 is the list whose gain raised the question, and option (b) names words that only it holds (*before, after, all, any*) |
| The factor on both parts and on the coverage | Author | The only reading in which 1 is today and 0 is the drop. Counting a small word whole in the coverage would lower every file found by name |
| Nine factors, 0.1 to 0.9 | Author | An even row, none left out, since a thinned grid once decided a verdict here ([HYP-5](hyp-5-a-stop-that-is-proved.md#5a-after-the-test)). One number to choose on 120 questions is little enough |
| Factors that lose pairs on the tuning half are passed over | Author | Otherwise the choice would seek gain alone and leave the harm to be found by the judging run |
| 0.01, −0.005, 0.005; 0.05 and half; 1 in 100 | Author, taken from [HYP-8](hyp-8-a-small-layer-of-meaning.md#the-marks) | So that two trials on the same ranking can be laid side by side |
| A 95 % interval, not 98.75 % | Author | HYP-8 judged four candidates and divided the error by four; here there is one |
| Net loss of 0 to pass, 6 of 112 to refute | Author | To pass, the promise is "no less often than today". Six turned wrong with none turned right would come by chance 1 time in 32 *(arithmetic, both sides)*. With questions turned both ways the net figure is weaker evidence; the counts are printed |
| 9 of 280 to refute | Author | Three times what is allowed |
| 200 ordinary questions and 50 pairs a writer | Author | What one writer can do with care, and enough to find a gain of about 0.025 at a spread of 0.15. Not enough for 0.01, as said above |
| The shares of the kinds | Author | Most questions ask for one fact. `by-name` is there because the coverage is where a small word may hurt today |
| Three in ten to tune | Author | One number is chosen, so most questions can judge |
| A digest for the split | The protocol's rule ([data](../test-plan/data.md)) | Nobody chooses |
| Any marked line makes a passage right | Author | A cut may run through an answer. Asking for all its lines would punish the cutter, not the ranking |
| Seed 9 | Author | Any number; fixed so that the interval can be made again |

## Weak points, by the author

- **One of the two writers has seen the lists.** Option (b) asked for questions "by someone who has not seen the lists". The maintainer named the other agent as a writer. That agent read the two earlier lists in the program and named the six words itself, in [its fourteenth comment](../reviews/2026-12-24-purpose-bounded-evidence-search-comments.md). It cannot unsee them. S74 follows from them. So **each writer's set is printed by itself**, and if the two disagree in sign the Report says so beside the verdict. The other writer is started without this page and without the lists.
- **The pairs were asked for,** and the brief says of which kinds. Real people may ask such questions seldom. The set shows that harm can happen, not how often it would.
- Writers and reviewers are models, some of one family. Their sentences may hold more small words than people type, or fewer. The brief asks for mostly whole sentences, and that favours finding an effect.
- Small libraries of about 120 files each. In a large one a small word is common and weighs little already, so the gain should be smaller there *(reasoning, not measured)*.
- 74 English words, in a program that also serves other languages.

## What the author expects

Written down to be held against the result. The gain is above 0 and smaller than S8-T40's; the chosen `f` is low, 0.1 to 0.3; most of the gain comes from the coverage of file names; the pairs that turn wrong are those of direction and role; the verdict is *passed* or *open*, not *refuted*.

## What each result would mean

| Result | What follows |
| --- | --- |
| **Passed** | A proposal may be written, with its own questions to the maintainer: which words, which languages, an option or not, what the answer says. **Nothing is built by this result** |
| **Refuted** | The small words keep their weight. Item 7 of [the plan of 22 November](../../plans/2026-11-22-text-search-implementation-spec.md) loses its ground |
| **Open** | The same as today, and the figures say how large a set would be needed |

*30 December 2026:* Points the page leaves open were fixed before any question of the set was read: S8-T51, ruling 10.
