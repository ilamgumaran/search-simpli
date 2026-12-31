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
- **Not guaranteed: that an exact match stands above an alternate, for any w above 0.** The rule for length takes the part of an exact match in a long passage towards 0. *Smallest cases found* for a question of one word, where a holds it once and b is one word long, an alternate: w = 0.5 needs 2 passages (a has 20 words; 0.794 against 0.730); w = 0.3 needs 4 (a has 50 words; 0.482 against 0.468); w = 0.1 needs 14 (a has 400 words; 0.165 against 0.163) *(arithmetic, each part before `W`)*. A lower w makes it rarer and never impossible.
  *Mended after the Test, 31 December 2026:* those are the smallest **if the alternate stands once, in a passage of one word.** If it may stand more often, fewer are enough: still 2 at w = 0.5; **3 at w = 0.3** (a has 70 words, the others the alternate 3 times); **11 at w = 0.1** with 1,111 words and 10 times, and even **10** with 11,250 words and 20 times. The program ranks each of them that way. Fewer than 2, 3 and 10 cannot do it: with n passages the exact match keeps a part above 2.2 ÷ (1.3 + 0.9 n), and the alternate's is under 2.2 × w.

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
- **A word with a digit** gets no alternate, and a passage that lacks such a word of the question gets no extra: `charger 12` never brings `adapter 24` (HYP-8). *Added after the Test:* a word with a digit may itself **be** an alternate, of a word without one, from (a), (b), (d) or a given table; (c) gives none.
- **A word no passage holds** can get alternates only from (c); (a) and (b) are taught nothing about it, and (d) has no first results if no word is held. Its `W` is then taken at the largest `df` among its alternates.
- An alternate is looked for in the text and not in the file's name.
- **(c) cannot tell a statement from its denial where the denial is an ending,** as in Tamil, and the sets' grades were not made to see that ([HYP-8](hyp-8-a-small-layer-of-meaning.md), the correction under *Harm*). (a) and (b) cannot tell a word from its opposite.

**The table of alternates** is a plain file, so that another task's alternates can be measured by the same program: UTF-8, one line each of `word<TAB>alternate<TAB>strength`, strength from 0 to 1. `word` and `alternate` are words as the analyser gives them. A line whose alternate is not one such word is counted and left out.

## Fixed before the run

*Written and committed before `scripts/research/exact_first.py` existed and before any figure of a rule on any set. What its author knew: every figure on HYP-8's page and in S8-T36, S8-T37 and S8-T40, the judged ones among them.*

### Data

Three sets, **only the parts that HYP-8 named for choosing** ([its halves](hyp-8-a-small-layer-of-meaning.md#the-halves); a question's digest is the SHA-256 of its identifier):

| Set | The part used | Questions, with an answer | The parts never used |
| --- | --- | --- | --- |
| Text search | First digit of the digest 0 to 7 | 98, 94 | 8 to f, judged by S8-T36, S8-T37 and S8-T40 |
| Commerce | First digit 0 to 7 **and** second digit 0 to 7 | 132, 131 | Second digit 8 to f, judged; first digit 8 to f, the second half, never asked |
| Tamil | First digit 0 to 7 | 111, 111 | 8 to f, judged |

**The fence is a step of its own.** Before anything else a step copies each set to a folder outside the repository **without** the questions and judgements of every other part, by the identifier's digest alone. Every later step is given that copy and stops if it holds one other question. The passages are the whole set's.

*Mended after the Test, 31 December 2026:* the table above said "never read". The step must parse the rows of the other parts to take a digest, and uses nothing of them but the identifier. "Never used" is what is true.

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

## The first look

*31 December 2026, program `scripts/research/exact_first.py`, 341 questions, 336 with an answer. Everything below this line was written after the figures.*

**No setting is worth a judging run by the marks above: 0 of 120 at 10, and 0 of 120 at 50.** No setting's interval for recall lies above 0. At 10, 26 lie wholly below 0, and at 50, 12.

**What a better source could win depends on the rule** *([the room](#the-room-measured-after-the-figures), measured after the figures).* **Under R2,** with one place in ten given up, a source that is never wrong would gain +0.1067 on text and +0.1351 on Tamil: there the sources fail, and not the rule. **Under R1** it would gain +0.0195 at 10 and +0.0406 at 50 in the mean of the sets, and at 10 nothing on Tamil and nothing on commerce: there the rule itself leaves little.

**The checks hold.** Today's nDCG at 10 is 0.6114, 0.6728 and 0.6000, and HYP-8's RM3 gains +0.0046, both as in S8-T36. The two small looks gave the same bytes twice.

**How long E is decides much:**

| Set | Passages in E, middle question | Questions with fewer than 10, 50 | With none | Today's recall at 10, 50 |
| --- | --- | --- | --- | --- |
| Text search | 230 of 454 | 13, 16 | 4 | 0.7108, 0.8465 |
| Commerce | 8,298 of 42,994 | 0, 3 | 0 | 0.0625, 0.2564 |
| Tamil | 63 of 253 | 4, 49 | 0 | 0.7207, 0.8198 |

*This table is over the 336 questions with an answer. The table of cost below is over all 341, so its middle question on commerce has 8,064 passages and not 8,298.*

### Page of 10, against E alone

Each line shows the **best of its settings by recall, picked after seeing them,** so it flatters. *Lowest* is the same source and rule at its worst setting. Sets stand in the order text / commerce / Tamil. "Questions" and "passages" give *enters, leaves*. "Nobody judged" is measure 6: how many more such passages the pages hold than E's own (where all three settings tie, it is given for L = 1).

| Rule | Source | Setting | Recall (interval) | Lowest | By set | nDCG at 10 (interval) | Questions | Passages | Questions where E is short | Nobody judged |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | a | all three | 0 | 0 | 0 / 0 / 0 | 0 | 0, 0 | 0, 0 | 0, 0 | +2 |
| R1 | b | all three | 0 | 0 | 0 / 0 / 0 | 0 | 0, 0 | 0, 0 | 0, 0 | +10 |
| R1 | c | all three | 0 | 0 | 0 / 0 / 0 | 0 | 0, 0 | 0, 0 | 0, 0 | +44 |
| R1 | d | L 1 | +0.0035 (0 to +0.0142) | +0.0035 | +0.0106 / 0 / 0 | +0.0023 (0 to +0.0092) | 1, 0 | 2, 0 | 1, 0 | +45 |
| R2 | a | L 1, m 1 | −0.0073 (−0.0180 to −0.0013) | −0.0456 | −0.0080 / −0.0048 / −0.0090 | −0.0123 (−0.0162 to −0.0091) | 1, 85 | 1, 85 | 0, 0 | +92 |
| R2 | b | L 1, m 1 | −0.0030 (−0.0085 to −0.0009) | −0.0271 | −0.0053 / −0.0038 / 0 | −0.0088 (−0.0115 to −0.0064) | 0, 66 | 0, 66 | 0, 0 | +80 |
| R2 | c | L 3, m 1 | +0.0016 (−0.0133 to +0.0184) | −0.0495 | −0.0080 / −0.0053 / +0.0180 | −0.0105 (−0.0156 to −0.0052) | 4, 90 | 4, 90 | 0, 0 | +138 |
| R2 | d | L 3, m 1 | 0.0000 (−0.0141 to +0.0166) | −0.0473 | +0.0048 / −0.0048 / 0 | −0.0095 (−0.0155 to −0.0006) | 7, 91 | 8, 91 | 1, 0 | +142 |
| R3, ceiling | a | L 3, w 0.5 | +0.0030 (−0.0178 to +0.0251) | −0.0051 | 0 / +0.0001 / +0.0090 | +0.0022 (−0.0081 to +0.0141) | 25, 27 | 72, 71 | 0, 0 | +4 |
| R3, ceiling | b | L 1, w 0.3 | −0.0047 (−0.0155 to +0.0001) | −0.0101 | −0.0053 / +0.0002 / −0.0090 | −0.0032 (−0.0085 to +0.0006) | 6, 6 | 8, 7 | 0, 0 | +9 |
| R3, ceiling | c | L 3, w 0.3 | +0.0109 (−0.0023 to +0.0289) | +0.0031 | +0.0053 / +0.0003 / +0.0270 | +0.0068 (−0.0046 to +0.0185) | 18, 18 | 54, 44 | 0, 0 | +37 |
| R3, ceiling | d | L 5, w 0.1 | +0.0040 (−0.0001 to +0.0149) | −0.0165 | +0.0106 / +0.0012 / 0 | +0.0019 (−0.0084 to +0.0126) | 75, 69 | 128, 112 | 1, 0 | +52 |
| R3, no ceiling | a | L 3, w 0.5 | +0.0030 (−0.0178 to +0.0251) | −0.0052 | 0 / +0.0001 / +0.0090 | +0.0022 (−0.0081 to +0.0141) | 25, 27 | 72, 71 | 0, 0 | +4 |
| R3, no ceiling | b | L 1, w 0.3 | −0.0047 (−0.0155 to +0.0001) | −0.0101 | −0.0053 / +0.0002 / −0.0090 | −0.0032 (−0.0085 to +0.0006) | 6, 6 | 8, 7 | 0, 0 | +9 |
| R3, no ceiling | c | L 3, w 0.3 | +0.0109 (−0.0023 to +0.0289) | +0.0031 | +0.0053 / +0.0003 / +0.0270 | +0.0068 (−0.0046 to +0.0185) | 18, 18 | 54, 44 | 0, 0 | +37 |
| R3, no ceiling | d | L 5, w 0.1 | +0.0040 (−0.0001 to +0.0149) | −0.0151 | +0.0106 / +0.0012 / 0 | +0.0019 (−0.0084 to +0.0126) | 75, 69 | 128, 112 | 1, 0 | +52 |
| *RM3 of HYP-8* | | | +0.0113 (−0.0027 to +0.0293) | | +0.0053 / +0.0016 / +0.0270 | +0.0046 (−0.0073 to +0.0177) | 75, 64 | 116, 94 | 1, 0 | +40 |

### Page of 50, against E alone

| Rule | Source | Setting | Recall (interval) | Lowest | By set | Questions | Passages | Questions where E is short | Nobody judged |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | a | all three | 0 | 0 | 0 / 0 / 0 | 0, 0 | 0, 0 | 0, 0 | +290 |
| R1 | b | L 1 | +0.0030 (0 to +0.0120) | +0.0030 | 0 / 0 / +0.0090 | 1, 0 | 1, 0 | 1, 0 | +79 |
| R1 | c | L 1 | +0.0060 (0 to +0.0180) | +0.0030 | 0 / 0 / +0.0180 | 2, 0 | 2, 0 | 2, 0 | +474 |
| R1 | d | L 5 | +0.0084 (0 to +0.0236) | +0.0036 | +0.0160 / +0.0003 / +0.0090 | 4, 0 | 5, 0 | 4, 0 | +1,502 |
| R2 | a | L 1, m 2 | −0.0037 (−0.0092 to −0.0014) | −0.0211 | −0.0053 / −0.0057 / 0 | 1, 81 | 2, 128 | 0, 0 | +436 |
| R2 | b | L 1, m 2 | −0.0004 (−0.0084 to +0.0103) | −0.0131 | −0.0053 / −0.0049 / +0.0090 | 1, 64 | 1, 100 | 1, 0 | +195 |
| R2 | c | L 1, m 2 | +0.0082 (−0.0053 to +0.0253) | −0.0093 | −0.0053 / −0.0061 / +0.0360 | 5, 81 | 6, 130 | 2, 0 | +622 |
| R2 | d | L 5, m 2 | +0.0090 (−0.0042 to +0.0270) | −0.0071 | +0.0149 / −0.0060 / +0.0180 | 8, 86 | 11, 138 | 4, 0 | +1,656 |
| R3, ceiling | a | L 3, w 0.1 | +0.0007 (−0.0071 to +0.0112) | −0.0063 | −0.0053 / −0.0015 / +0.0090 | 17, 22 | 148, 153 | 0, 0 | +699 |
| R3, ceiling | b | L 1, w 0.1 | +0.0012 (−0.0071 to +0.0120) | −0.0043 | −0.0053 / −0.0001 / +0.0090 | 7, 7 | 7, 7 | 1, 0 | +79 |
| R3, ceiling | c | L 3, w 0.1 | +0.0044 (−0.0053 to +0.0181) | −0.0074 | −0.0053 / +0.0005 / +0.0180 | 15, 16 | 96, 79 | 2, 0 | +775 |
| R3, ceiling | d | L 5, w 0.1 | +0.0082 (−0.0028 to +0.0238) | +0.0017 | +0.0106 / +0.0049 / +0.0090 | 96, 91 | 480, 384 | 4, 0 | +1,471 |
| R3, no ceiling | a | L 3, w 0.1 | +0.0007 (−0.0071 to +0.0112) | −0.0074 | −0.0053 / −0.0015 / +0.0090 | 17, 22 | 148, 153 | 0, 0 | +699 |
| R3, no ceiling | b | L 1, w 0.1 | +0.0012 (−0.0071 to +0.0120) | −0.0043 | −0.0053 / −0.0001 / +0.0090 | 7, 7 | 7, 7 | 1, 0 | +79 |
| R3, no ceiling | c | L 3, w 0.3 | +0.0088 (−0.0055 to +0.0270) | +0.0008 | −0.0106 / +0.0010 / +0.0360 | 23, 27 | 159, 150 | 2, 0 | +795 |
| R3, no ceiling | d | L 1, w 0.3 | +0.0132 (−0.0025 to +0.0330) | +0.0067 | +0.0078 / +0.0047 / +0.0270 | 118, 108 | 1126, 967 | 3, 0 | +1,094 |
| *RM3 of HYP-8* | | | +0.0080 (+0.0006 to +0.0221) | | +0.0106 / +0.0045 / +0.0090 | 92, 80 | 372, 294 | 2, 0 | +1,391 |

- **Inside the interval:** every gain in the two tables holds 0 in its interval, or touches it. The one exception is the bar, HYP-8's own RM3 at 50, and it has 80 questions that lose a right passage beside 92 that gain one.
- **Passages nobody judged** *(measure 6, left off the page by mistake and added after the Test, from the kept records):* E's own pages hold 2,008 of them in 3,245 places at 10, and 9,798 in 14,874 at 50. The best lines add up to 142 at 10 and up to **1,656 at 50** (R2 with d), and R1 with (d) adds 1,502 for its 5 right ones. All count as wrong. On text and Tamil nearly all that is not marked right was never judged, so there the figure says how full the pages get; on commerce it may hide right products: up to 91 at 10 and up to 214 at 50 in these lines.
- **Where E has fewer than k passages:** 17 questions at 10, 68 at 50. Of the 17 at most 1 gains a right passage, with (d). Of the 68 at most 4 do with (d), 2 with (c), 1 with (b) and none with (a). R1's second way asks for 10. **Its other half was met at 10:** (d) lifts recall on the 17 by 0.0588, where 0.05 is asked.
- **Where E has none:** 4 questions, all in the text set. **No source brings any of them a right passage,** under any rule. A word that no passage holds has only (c) to help it.
- **Questions without an answer** (4 text, 1 commerce): none got a result only through an alternate. **It could not have come out otherwise:** all five have results today, the shortest list 33 passages. So measure 6 tells nothing here about questions that should get no result.
- **Two settings have an nDCG at 10 whose interval lies just above 0:** (a), L = 1, w = 0.1, with and without the ceiling: +0.0010 (+0.0000 to +0.0026). Among 120 settings that is what chance gives, and it is a tenth of what HYP-8 asked.
- **The ceiling hardly matters at 10.** With and without it the best lines are the same: at w up to 0.5 a passage with alternates alone seldom reaches the first ten.

### The cost

*Middle question, and 19 of 20 in brackets.* "Passages" are those that get a score.

| | Lists: text | Lists: commerce | Lists: Tamil | Passages: text | Passages: commerce | Passages: Tamil |
| --- | --- | --- | --- | --- | --- | --- |
| **E** | 6 (14) | 7 (13) | 7 (12) | 230 (290) | 8,064 (34,480) | 63 (199) |
| a, L 1 | 9 (21) | 10 (18) | 10 (17) | 233 (294) | 8,299 (34,840) | 68 (202) |
| a, L 5 | 19 (42) | 21 (36) | 20 (37) | 238 (304) | 10,214 (35,422) | 93 (209) |
| b, L 1 | 8 (18) | 9 (16) | 8 (12) | 232 (292) | 8,433 (34,532) | 63 (199) |
| b, L 5 | 11 (25) | 12 (24) | 8 (13) | 234 (297) | 10,186 (34,542) | 63 (199) |
| c, L 1 | 9 (18) | 10 (18) | 12 (21) | 235 (295) | 8,957 (34,581) | 73 (200) |
| c, L 5 | 15 (28) | 22 (39) | 25 (44) | 240 (303) | 10,618 (34,687) | 84 (205) |
| d, L 1 | 12 (25) | 10 (19) | 13 (22) | 243 (314) | 11,056 (35,234) | 86 (206) |
| d, L 5 | 35 (72) | 22 (43) | 36 (61) | 276 (353) | 19,454 (37,326) | 151 (225) |

One alternate a word reads 1 to 6 lists more. Five from (a), (c) or (d) read two and a half to six times as many as E. (d) also reads its 10 first passages, and at five a word scores more than twice as many passages on commerce. (b) finds few alternates in Tamil: for the middle question none. No time was measured.

## The room, measured after the figures

*Not in "Fixed before the run": added when the figures were known, because they do not say whether the rules or the sources fail. No setting was added.* The program's `room` step asks what R1 and R2 would give with a source that is **never wrong**: its new passages are the right ones that E lacks, and nothing else. No source can do better under these two rules.

| Set | Right passages not in E | Questions that have one | R1 at 10 | R1 at 50 | R2 at 10 (m = 1) | R2 at 50 (m = 2) |
| --- | --- | --- | --- | --- | --- | --- |
| Text search | 18 of 130 | 13 of 94 | +0.0585 | +0.0585 | +0.1067 | +0.1177 |
| Commerce | 297 of 49,541 | 31 of 131 | 0 | +0.0003 | +0.0124 | +0.0146 |
| Tamil | 15 of 111 | 15 of 111 | 0 | +0.0631 | +0.1351 | +0.1351 |

**So on text and Tamil R2 leaves room, and the sources do not fill it.** One kept place in ten would be worth more than 0.10 there if it held the right passage. A source that is never wrong helps 28 questions of the two sets in that way; the best source here helps 3. The place itself costs little there: E's tenth passage is right on 3 of 205 questions.

**R1 leaves far less:** +0.0195 at 10 (0.0035 to 0.0408) and +0.0406 at 50 (0.0154 to 0.0706) in the mean of the sets. At 10 all of it is on 6 text questions.

**On commerce there is little room, and the rule R2 is at fault as well as the sources.** Only 6 in 1,000 right products share no word with their question, and E's tenth is right on 95 of 131 questions, so a kept place throws a right product out unless it brings another.

**A mark that could not be met.** R1's second way asks for at least 10 questions that gain. At 10 no more than 6 questions of these parts can gain under R1, whatever the source. So at 10 that way could only fail here, though (d) met its half on recall. **"0 of 120" is not hollow for it:** the first way was open to R1 at 10. A source that is never wrong passes it (+0.0195, an interval above 0, nothing leaves); (d) reached +0.0035. At 50 it could have been met (14 questions can gain); the best source reached 4.

## A plain reading

1. **With alternates taught by the texts alone, nothing is worth fresh questions.** That is the page's own rule applied, and the figures are not near it: the two best gains (+0.0109 at 10, +0.0132 at 50) have intervals that hold 0, were picked out of 120, and as many questions or nearly as many lose a right passage as gain one.
2. **R1 is the rule that keeps the maintainer's wish, and it is safe.** It never took a right passage away, as proved. It brought one for at most 4 questions of 336. It works only where the question's own words find little, which is seldom: 17 of 336 questions at a page of 10.
3. **R2 is the wrong rule for these sources.** On commerce, at 10, it throws a right passage out for 82 to 105 of 131 questions with (a), (c) and (d), and brings one for 1 to 4. A product that shares no word with the question is seldom among the right ones, and one that nobody judged counts as wrong. All 72 of its settings lose a right passage on more questions than they gain one.
4. **R3 moves passages that E already had, and brings few new ones to the first ten.** Its gains on commerce come with losses of the same size. This is HYP-8's question asked again with other weights, and HYP-8 answered it.
5. **The forms of a word (c) help Tamil and nothing else.** Nearly all of (c)'s gain is there: at most 5 of 111 questions at 10 and 6 at 50. HYP-8 saw the same with C0. Such a form can turn a statement into its denial, which these grades do not see. If Tamil matters, the place to look is the analyser (VQ-383), and not a list of alternates.
6. **(a) and (b) bring next to nothing right.** Words that stand together are more often about the same thing than names for it.

**What the author expected, held against this.** Right: no setting passes at 10; (a) and (b) bring almost nothing; R1 does next to nothing on commerce; (c) is best on Tamil. Wrong: R3 with the ceiling does move commerce, inside E; R2 at 50 does not break even in questions; and no setting of (c) passes at 50 either.

## What a judging run would need

- **A better source first.** The program takes any table of the fixed format, so a table made another way, by a person or by a model, can be measured on these same parts for the price of one run of about a minute. The room above says what it can hope for, rule by rule.
- **Fresh questions,** which are the maintainer's to grant. Every half that was judged is spent.
- **Questions of the right kind.** The gain can only come where a right passage shares no word with the question: 13 of 94, 31 of 131 and 15 of 111 here. A set for this question should be made of such questions in a known share, with some that have no answer at all.
- **Judgements of what the alternates bring,** and for Tamil a grade that sees a denial.
- **One setting named beforehand,** and one k. The first choice is R1 at 10 and 50, as it cannot do harm to a page. R2 with m = 1 has the larger room, and earns a run only with a source that has first shown on these used parts that what it brings is right more often than what it throws out.

## Least certain

1. **These questions have been used three times before,** and the marks were written by one who knew those figures. The verdict "not worth it" is likely to stand, as reuse flatters. The order among the settings means nothing.
2. **Few questions decide.** On text and Tamil a whole gain is 1 to 8 questions. An interval that holds 0 does not show that the gain is 0; it could be +0.03.
3. **Commerce counts unjudged products as wrong,** and has so many right ones that recall at 10 is 0.06 by its nature. The counts of questions say more there than recall does.
4. **R2's reading.** The new passages stand last on the page, and E's own next passages fill what is empty before them. Recall does not depend on it; nDCG does. This was written into the rule before the run, after the first commit of the page.
5. **The choices of the sources** (3 passages together, NPMI, a cosine of 0.2, 10 first passages, words in a tenth of the passages) were set by judgement and not tried. Another choice could do better. The room says how much there is to win, and nothing here came near it.
6. **The scoring is the research programs' Python,** which S8-T36 showed equal to the Python reference on these questions. The engine itself was not run.
