# HYP-12. Alternates below exact matches

**Status: Proposed registration, with a first look on development parts; not judged.** Written 31 December 2026 for [S8-T74](../../tasks/S8-T74.md) by Claude Opus 5.6. The sections up to and with [Fixed before the run](#fixed-before-the-run) were committed before any figure of this page existed. Nothing here is adopted, and nothing follows from it for the engine.

**The question.** [HYP-8](hyp-8-a-small-layer-of-meaning.md) asked whether a small layer of meaning gives a better first ten, and its cheap candidates did not. It did not ask the maintainer's question of 31 December 2026: if the exact matches keep their places, **what is gained below them** when a question's words are also looked for under other words?

**Words.** An *alternate* is another word looked for in the place of a word of the question. A *passage* is one piece of a file, as the index holds it. *Recall at k* is the share of all right passages that stand on a page of k. A *source* is a way to make alternates.

## The sentence a judging run could refute

> *On fresh questions, one of the rules below, with one source of alternates and one setting for every set, raises recall at 10 or at 50 over today's list by at least 0.01, and on at most half as many questions as it helps does a right passage of today's page leave it.*

It is a proposal. The first look on this page cannot make it hold or fail: it uses questions on which earlier trials chose their settings.

## The rules

**E** is today's list for the question as asked: every passage with a score above 0, best first, not cut. "Exact" means what today's ranking takes for the question's own word: the word, its folded and verb forms, and its near spellings, in the text or in the file's name.

**The widened score** of a passage D is

`S'(D) = S(D) + w × A(D)`

- `S(D)` is today's score, 0 for a passage that is not in E.
- `A(D)` adds, for each word `q` of the question that D *lacks* (in text and in file name), `W(q) × part(t, D)` for the best alternate `t` of `q` in D. `W` is today's weight of a rare word and `part` today's dampened count with the rule for length, which is always under `k1 + 1 = 2.2`. So an alternate counts `w` times what its own word would.
- A word that is there answers for itself, and its alternates add nothing.

**X** is the list by `S'`. **New** below means: in X and not in E.

| Rule | What the page of k shows |
| --- | --- |
| **R1, joined** | E unchanged, then the new passages in X's order |
| **R2, places kept** | The first k − m of E, then the m best new passages. If fewer are new, E's next passages fill the page, before the new ones. If E has fewer than k − m, new passages fill it |
| **R3, a lower weight** | The first k by `S'`. **With a ceiling:** every passage of E stands before every new one, and `S'` orders each of the two groups. **Without:** one order by `S'` |

A tie goes to the passage that stands first in E, then to the smaller identifier.

## What each rule guarantees, with proofs

Let `e` be the number of passages in E and `n` the number of new ones.

**Lemma: the order of the new passages does not depend on w.** A new passage has `S(D) = 0`, so `S'(D) = w × A(D)`, and `A` holds no `w`. For every `w` above 0 the order is that of `A`. *So R1 and R2 have no weight to choose.*

### R1

- **Guaranteed: E's order and all of E's members.** The list begins with E, so its first min(k, e) places are E's. *(By construction.)*
- **So recall never falls,** at any k: the page holds every passage E's page held.
- **It changes a page only if e < k.** If e ≥ k the page is E's to the letter.
- **Not guaranteed:** that what is added is right. A question that got no result, and should get none, may now get some.

### R2

- **Guaranteed: E's first k − m places, in their order.** *(By construction.)*
- **At most min(m, n) passages of E leave the page,** and only from its last m places. *Proof.* The page holds min(m, n) new passages when e ≥ k, and E fills the rest in order; so what E's page had and this one lacks are E's places k − min(m, n) + 1 to k. If e < k − m, all of E is on the page and nothing leaves. Between the two, what leaves is less. ∎
- **So recall at k is never under E's recall at k − m.**
- **Not guaranteed:** that the passages which leave are wrong ones. *Smallest case:* k = 2, m = 1, E = (a, b) with b right, one new passage c that is wrong. The page is (a, c), and the right one is gone. Nor does a page of 10 begin a page of 50: the two keep other places.

### R3 with the ceiling

- **Guaranteed: no passage matched by alternates alone stands above one matched by a word of the question.** *(By construction: the group is compared first.)*
- **If e ≤ k, all of E is on the page, and the page holds the same passages as R1's.** *Proof.* All of E stands first, so it fits; behind it stand new passages in the order of `A`, by the lemma, and as many as in R1. ∎ *So there the recall of the two rules is the same, and only the order inside E can differ.*
- **If e ≥ k, no new passage comes onto the page.** Only the order inside E can change it.
- **Two passages of E that each hold all the question's words keep their order,** as neither gets an extra. So for a question of one word this rule *is* R1.
- **Not guaranteed: E's order otherwise, nor who of E is on the page.** *Smallest case:* two words `p` and `q` of the same weight; passage a holds `p`, passage b holds `p` a little weaker and an alternate of `q`. E = (a, b); the rule gives (b, a), and at k = 1 a is gone, though it may be the right one.

### R3 without the ceiling

- **Guaranteed: a margin.** Passage a stays before passage b if `S(a) − S(b) ≥ 2.2 × w × V(b)`, where `V(b)` is the sum of `W(q)` over the question's words that b lacks. *Proof.* `S'(a) ≥ S(a)`, and b's extra is under `2.2 × w × V(b)`, since each part is under 2.2. ∎
- **Not guaranteed: that an exact match stands above an alternate, for any w above 0.** The rule for length takes the part of an exact match in a long passage towards 0. *Smallest cases found* for a question of one word, where a holds it once and b is one word long, an alternate: w = 0.5 needs 2 passages (a has 20 words; 0.794 against 0.730); w = 0.3 needs 4 (a has 50 words; 0.483 against 0.469); w = 0.1 needs 14 (a has 400 words; 0.165 against 0.163) *(arithmetic, each part before `W`)*. A lower w makes it rarer and never impossible.

**No proof failed.** Two hopes did. "Exact matches rank higher" is true of R1 and of R3 with the ceiling, true of the first k − m places in R2, and **not true of R3 without a ceiling at any weight.** And "exact first" by R1 or by the ceiling can add nothing to a page that E already fills.

### One exception

Source (d) below widens the question as a whole and not one of its words. Its words count in every passage, whether it lacks a word or not. The lemma, R1, R2, the ceiling's first three lines and the counter-examples hold as they stand; "two passages that hold all the question's words keep their order" and the margin do not hold for (d).

## The sources

All four are made from the indexed texts alone, with no model. Passages with the same words count once. `df` is the number of passages that hold a word.

| | Source | Rule | Strength (0 to 1) |
| --- | --- | --- | --- |
| **a** | Words that stand together | `t` stands in the same passage as `q` at least 3 times; `t` in at most the larger of 10 and a tenth of the passages; `q` in at least 3 | How much more often than chance, evened (NPMI): `ln(n × N ÷ (df(q) × df(t))) ÷ ln(N ÷ n)`; only above 0 |
| **b** | Words that keep like company | The neighbours up to 4 places away, each with its side, weighted by PPMI: the lists of HYP-8's candidate B with its limits (words in at least 3 files and at most the larger of 10 and a tenth; the 200 commonest neighbours; neighbours of more than 1,000 words left out). At least 2 neighbours in common | The cosine of the two lists; only from 0.2 |
| **c** | Forms and near spellings that today's ranking does not already join | Either HYP-8's rule for a shared beginning (at least 3 letters and at least 60 % of the shorter word), or the same first letter and one letter wrong, missing or added (two from 8 letters on; none under 4) | The larger of: shared beginning ÷ letters of the longer word; 1 − wrong letters ÷ letters of the longer word |
| **d** | Feedback from E's first results | The 10 first passages of E, a word weighted as in HYP-8's form of RM3, without words in more than the larger of 10 and a tenth of the passages and without the question's own; the L × (number of the question's words) heaviest | Its share, evened so that all together weigh as much as the question's own words together; `A(D)` is then the sum of share × `W(t) × part(t, D)` |

*Said by example, with invented words:* if `tarnik` often stands in passages with `velo`, (a) gives it; if both stand beside `rumba` and `keldo` but never together, (b); `velos` and `velp` come from (c).

- **At most L = 1, 3 or 5 alternates a word:** the strongest first, on a tie the one in most passages, then the smaller by its bytes. The question's own words and what today's ranking joins to them are left out before the L are taken.
- **Strength chooses who stands in, and does not weigh.** The task's rule is that an alternate's weight is w times its own word's.
- **A word with a digit** gets no alternate, and a passage that lacks such a word of the question gets no extra: `charger 12` never brings `adapter 24` (HYP-8).
- **A word no passage holds** can get alternates only from (c); (a) and (b) are taught nothing about it, and (d) has no first results if no word is held. Its `W` is then taken at the largest `df` among its alternates.
- An alternate is looked for in the text and not in the file's name.
- **(c) cannot tell a statement from its denial where the denial is an ending,** as in Tamil, and the sets' grades were not made to see that ([HYP-8](hyp-8-a-small-layer-of-meaning.md), the correction under *Harm*). (a) and (b) cannot tell a word from its opposite.

**The table of alternates** is a plain file, so that another task's alternates can be measured by the same program: UTF-8, one line each of `word<TAB>alternate<TAB>strength`, strength from 0 to 1. `word` and `alternate` are words as the analyser gives them. A line whose alternate is not one such word is counted and left out.

## Fixed before the run

*Written and committed before `scripts/research/exact_first.py` existed and before any figure of a rule on any set. What its author knew: every figure on HYP-8's page and in S8-T36, S8-T37 and S8-T40, the judged ones among them.*

### Data

Three sets, **only the parts that HYP-8 named for choosing** ([its halves](hyp-8-a-small-layer-of-meaning.md#the-halves); a question's digest is the SHA-256 of its identifier):

| Set | The part used | Questions, with an answer | The parts never read |
| --- | --- | --- | --- |
| Text search | First digit of the digest 0 to 7 | 98, 94 | 8 to f, judged by S8-T36, S8-T37 and S8-T40 |
| Commerce | First digit 0 to 7 **and** second digit 0 to 7 | 132, 131 | Second digit 8 to f, judged; first digit 8 to f, the second half, never asked |
| Tamil | First digit 0 to 7 | 111, 111 | 8 to f, judged |

**The fence is a step of its own.** Before anything else a step copies each set to a folder outside the repository **without** the questions and judgements of every other part, by the identifier's digest alone. Every later step is given that copy and stops if it holds one other question. The passages are the whole set's.

These parts have been used for choosing three times. **A figure here is a hint and no evidence.**

### Settings

Sources a, b, c, d; L = 1, 3, 5. Rules: R1; R2 with m = 1, 2, 5 at k = 10 and m = 2, 5, 10 at k = 50; R3 with w = 0.1, 0.3, 0.5, with and without the ceiling. That is 12 × 10 = **120 settings at each k,** one setting for all three sets, none left out.

### Measures

For each setting against E alone, by set and as the mean over the sets, each set counting the same, over the questions with an answer:

1. **Recall at 10 and at 50.** Right is what HYP-8 counts as right (a commerce *Partial* too).
2. **nDCG at 10,** HYP-8's measure, for the page of 10.
3. **Enters:** questions where a right passage is on the page that was not on E's page of k and that has an extra from an alternate. **Leaves:** questions where a right passage of E's page of k is gone. The passages so moved are counted too.
4. The same three on the questions where **E has fewer than k** passages, and where **E has none.**
5. **Cost:** word lists read, and passages scored, for E and for the widened question (middle question, and 19 of 20). For (d) also the 10 passages read.
6. Shown beside it: passages nobody judged on the page; for the questions **without** an answer in the text set, how many get a result only through an alternate.

**Interval:** 98.75 %, 10,000 draws of the questions with replacement within each set, seed 7: HYP-8's own. It is not corrected for looking at 120 settings, so some of them will stand above 0 by chance.

**Checks before a figure counts:** E's nDCG at 10 must be 0.6114, 0.6728 and 0.6000 on the three parts, and HYP-8's chosen RM3 (10 passages, 10 words, 0.9, title and groups) must gain +0.0046 as in S8-T36. That RM3 is also shown at both k as a bar.

### What would count as worth a judging run

**A setting is worth a judging run on fresh questions if, at one k,** all of these hold:

- recall at k rises by at least **0.01** in the mean of the sets, with an interval above 0;
- it falls by more than 0.005 in no set, and nDCG at 10 falls by no more than 0.005 in the mean (page of 10);
- **leaves** counts at most half as many questions as **enters;**
- source (d) under the same rule and the same L does not do as well. *(For (d) itself this line falls away.)*

**For R1 there is a second way,** as it cannot lose anything and acts only where E is short: among the questions where E has fewer than k passages recall rises by at least 0.05, and at least 10 questions gain a right passage.

**If no setting meets this,** the page says that alternates taught by the texts alone are not worth fresh questions, and that the rules wait for a better source.

### What the author expects

Written down to be held against the result. R1 and R3 with the ceiling do next to nothing on text and commerce, because E fills the page: a question there has common words, and E is long. R2 loses more right passages at 10 than it brings, and about breaks even at 50. R3 without the ceiling is best in recall for (c) on Tamil. (a) and (b) bring almost nothing right. No setting passes the marks at 10; (c) may at 50.
