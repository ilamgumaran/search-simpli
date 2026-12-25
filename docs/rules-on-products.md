# What the misspelling and folding rules do on a product set (S9-T18)

Measured 25 Dec 2026 on a Mac, Python 3.9.6, on half A (265 questions) of the set that [the baseline's page](commerce-baseline.md) uses: 42,994 products, one bounded passage each. The task and its rulings are [S9-T18](tasks/S9-T18.md).

## What was compared

The ranking with every rule as it is today, against the same ranking with one rule taken away: misspellings (`fuzzy-v1`), folding with its verb forms (`fold-groups-v3`), or both.

The program is the Python reference, on one index, in four arms. A rule is taken away by an argument of the reference's `search`: `fuzzy=False`, `fold=""`. `searchd` has no such switch. **"Without folding" is the search as it would be without that rule:** the misspelling rule may then act on a word that had a fold group (3 questions of half A).

Preparation, measure and grades are the baseline's: nDCG@10, gain 2^grade - 1 with Exact 2 and Partial 1, the higher grade for a pair judged two ways, the ideal from all right products, a question with no right product counts 0 (one of the 265).

A question's **difference** is its nDCG@10 with every rule less its nDCG@10 without the rule, so a positive figure means the rule helped. **Rise**, **fall** and **stay** count the questions with a difference above, below and exactly zero. The **interval** is the middle 95 % of 10,000 paired resamplings (seed 20261225). A rule **did something** when, with every rule, the query got a near spelling (misspellings), a fold group (folding), or either (both).

## The three comparisons

| Rule taken away | Questions | Mean difference | 95 % interval | Rise | Fall | Stay |
| --- | --- | --- | --- | --- | --- | --- |
| **Misspellings**, all of half A (one question makes 91 % of it: below) | 265 | -0.004136 | -0.013343 to +0.001785 | 1 | 3 | 261 |
| did something (**a direction, not a size: fewer than 30 questions**) | 14 | -0.078280 | none worked | 1 | 3 | 10 |
| did nothing | 251 | 0 | none worked | 0 | 0 | 251 |
| **Folding and verb forms**, all of half A | 265 | -0.000543 | -0.014150 to +0.013020 | 62 | 57 | 146 |
| did something | 256 | -0.000562 | none worked | 62 | 57 | 137 |
| did nothing | 9 | 0 | none worked | 0 | 0 | 9 |
| **Both**, all of half A | 265 | -0.006542 | -0.022833 to +0.008897 | 62 | 58 | 145 |
| did something | 257 | -0.006746 | none worked | 62 | 58 | 137 |
| did nothing | 8 | 0 | none worked | 0 | 0 | 8 |

**One question makes 91 % of the misspelling figure.** In it ten products judged right gave way to ten that nobody judged. Without it the mean over the other 264 questions is -0.000363. In 13 of the 14 questions where the rule acted no product judged Irrelevant stands in a first ten; in one, one such product stands in the ten both with and without the rule, so the rule did not bring it in.

Where a rule did nothing, the two arms gave the same files with the same scores; the program refuses a run where they do not.

## The arms, the unjudged results and the zeros

| Arm | Mean nDCG@10 | Results in the first tens | Without a judgement | Share | Questions at zero |
| --- | --- | --- | --- | --- | --- |
| every rule | 0.680047 | 2,642 | 502 | 19.0 % | 9 |
| without misspellings | 0.684183 | 2,640 | 490 | 18.6 % | 8 |
| without folding and verb forms | 0.680590 | 2,642 | 478 | 18.1 % | 9 |
| without both | 0.686589 | 2,640 | 461 | 17.5 % | 7 |

With every rule the first tens hold 12 more results without a judgement than without misspellings, 24 more than without folding and 41 more than without both. The measure counts such a result as wrong; nobody has said whether it is.

## The reference against `searchd`

The arm with every rule, against `searchd` (the binary built for S9-T17, ReleaseFast, SHA-256 `72cf98dc...`, not rebuilt here) on the same rendered files:

| The first ten of a question | Questions of 265 |
| --- | --- |
| the same products in the same order | 228 |
| the same products in another order | 31 |
| other products | 6 |

nDCG@10 differs for 4 questions. The means are 0.680047 (reference) and 0.680252 (`searchd`). The arms without a rule exist only in the reference.

## What this can say and what it cannot

It says what these rules did to nDCG@10 on these 265 questions, against these judgements. Each of the three intervals holds zero: on half A no mean difference can be told from zero by this measure. Folding changed the value of 119 questions, about as many up as down. The misspelling rule acted on 14 questions and changed the value of 4, too few to size what it does.

**One question makes 91 % of the misspelling figure.** In it ten products judged right gave way to ten that nobody judged. Without it the mean over the other 264 questions is -0.000363. In 13 of the 14 questions where the rule acted no product judged Irrelevant stands in a first ten; in one, one such product stands in the ten both with and without the rule, so the rule did not bring it in.

It cannot speak for more than:

- one set of one shop, in English;
- a known set, whose figures had been looked at before as a whole;
- one bounded passage a product (32,618 products are cut by the bound);
- about one result in five without a judgement;
- half A only. Half B is kept for judging a change that is one day proposed. Half B is not a fresh set either: it is unasked for these rules outside the 47, not unseen ([the set is not fresh](commerce-baseline.md#the-set-is-not-fresh)). 21 of its 215 questions are among the 47 of the July trial, and were asked with and without these rules on that profile of 10,000 products (S9-T17's Part 1 and S9-T18's); only means and counts over the 47 were looked at.

## Running it again

```
python3 -I -B scripts/research/rules_on_products.py half <the data folder> --half A \
  --out <a new folder> --searchd <searchd>
```

Two runs gave `result.json` and `per-question.json` equal byte for byte. SHA-256 of `result.json`: `d5c3d8c9ff357576662d777d6c7e62b5bae8f3d17f60deacfd6710efc6335237`; of `per-question.json`: `25eb572f185e725777aa5d333f3e510b30df76a420ef99aef9e37748c25b5912`. `per-question.json` holds ids and lists and is not in the repository. From Python 3.12 on, `sum` rounds otherwise, so digests could differ there. A run took about 25 to 30 minutes and about 270 MB of disk.
