# How a product's record is cut: four forms on half of the judged questions

[S9-T19](tasks/S9-T19.md), 25 December 2026, for [VQ-119](vision/open-questions.md). **This page gives figures. It chooses no rule.** Measured on a Mac (macOS arm64), package 0.14.2, Python 3.9.6, on the set and engine of [the baseline of commerce](commerce-baseline.md).

## The engine's line rule

**The engine never cuts a line: a host that hands over a record as one line gets one passage, whatever its length.** A passage is made of whole lines, up to 1,600 characters, with 3 lines shared between neighbours ([part 13](vision/spec/13-passages.md)); a longer line is a passage by itself. The baseline's way of writing a product is one line.

## What was compared

Every product of the set (42,994) became one file, written four ways, indexed with `searchd index` and no option, and asked with `searchd evidence`, 100 results deep, the default field, lexical only. The text is name, class, category, description and features, each with its label.

| Form | How the file is made | Why it is here | Characters | Passages (most a product) |
| --- | --- | --- | --- | --- |
| `bounded` | the baseline's: one line, cut at 1,500 characters; `.md` | the thing compared with | 60,528,305 | 42,994 (1) |
| `whole` | the same line, no bound; `.md` | only the bound differs from `bounded` | 92,093,364 | 42,994 (1); 30,753 over 1,600 characters, the largest 11,758 |
| `passages` (one cut) | the text of `whole` broken at spaces into lines of at most 80 characters, no word split; `.txt` | the whole text, cut into passages by the engine | 92,093,364 | 81,545 (9); 30,768 products in more than one |
| `features-first` | as `bounded`, with the features before the description | 863 products lose their features whole under the bound | 60,527,584 | 42,994 (1) |

**`passages` is one cut among many** (80 characters is this task's choice; no other width was run). Against `bounded` it changes two things at once: the text that the bound dropped is back, and the text is cut.

In `features-first`, 22,599 products (53 %) lose their description whole. In `bounded`, 863 lose their features whole.

**One product, one place.** In a list of passages the first passage of a product holds its place, later ones are taken out, and the list is filled from below to ten (`first-holds`). Beside it: the first ten passages as they come, a second passage of a product counting 0 (`stay`). For the three forms of one passage a product the two are the same.

## The figures

nDCG@10 as [the baseline](commerce-baseline.md#the-measure) reads it, over the 265 questions of half A. A difference is the form less `bounded`, question by question; its interval is the middle 95 % of 10,000 resamplings of the 265 differences (seed 20261225). **Nine intervals are given below (three forms in three tables; two of the second table repeat the first, so seven differ), with no correction for their number.** No bar was set.

`bounded`: **0.6803** (0.6802517643851606). It gave [the baseline](commerce-baseline.md)'s value, files and scores of the first ten on all 265.

Under `first-holds`, the headline:

| Form | Mean | Difference | 95 % interval | Rise | Fall | Stay |
| --- | --- | --- | --- | --- | --- | --- |
| `whole` | 0.6660 | -0.0142 | -0.0249 to -0.0038 | 66 | 100 | 99 |
| `passages` (one cut) | 0.6865 | +0.0063 | -0.0002 to +0.0128 | 80 | 69 | 116 |
| `features-first` | 0.6567 | -0.0235 | -0.0425 to -0.0048 | 77 | 102 | 86 |

`whole` side by side: -0.0142 (-0.0249 to -0.0038) by the measure; with the unjudged taken out ([below](#a-second-reading-with-the-unjudged-results-taken-out)) -0.0064 (-0.0150 to +0.0025), an interval that includes zero. It is not shown to rank worse.

Under `stay`:

| Form | Mean | Difference | 95 % interval | Rise | Fall | Stay |
| --- | --- | --- | --- | --- | --- | --- |
| `whole` | 0.6660 | -0.0142 | -0.0249 to -0.0038 | 66 | 100 | 99 |
| `passages` (one cut) | 0.6848 | +0.0045 | -0.0021 to +0.0112 | 79 | 76 | 110 |
| `features-first` | 0.6567 | -0.0235 | -0.0425 to -0.0048 | 77 | 102 | 86 |

`whole` again: -0.0142 (-0.0249 to -0.0038) by the measure, -0.0064 (-0.0150 to +0.0025) with the unjudged taken out.

### A second reading: with the unjudged results taken out

Not the measure of the baseline. Results without a judgement are removed from the list, the judged ones below them move up (from the 100 results asked, after `first-holds`), and ten places are read. `bounded` reads 0.8003.

| Form | Mean | Difference | 95 % interval | Rise | Fall | Stay | Questions with fewer than ten judged products in the 100 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `bounded` | 0.8003 | | | | | | 8 |
| `whole` | 0.7938 | -0.0064 | -0.0150 to +0.0025 | 53 | 75 | 137 | 9 |
| `passages` (one cut) | 0.7998 | -0.0005 | -0.0039 to +0.0030 | 46 | 50 | 169 | 8 |
| `features-first` | 0.7728 | -0.0275 | -0.0433 to -0.0121 | 53 | 84 | 128 | 10 |

### Second passages in the ten

In the first ten passages of `passages` (one cut), 12 results are a second passage of a product already shown, in 12 questions. The other forms have one passage a product.

### Results without a judgement

In the ten, of 2,642 results:

| Form | `first-holds` | `stay` |
| --- | --- | --- |
| `bounded` | 501 | 501 |
| `whole` | 530 | 530 |
| `passages` (one cut) | 489 | 487 |
| `features-first` | 494 | 494 |

A result without a judgement counts 0 in the headline, so their number moves the figure both ways: `whole` shows 29 more of them than `bounded` and so may lose by the measure without ranking worse, and `passages` (one cut) shows 12 fewer and gains in the same way. `whole` also falls where it shows no more of them: of the 184 questions where it shows as many as `bounded`, 53 fall and 34 rise. The rise of `passages` (one cut) comes from questions whose number of them changed: of the 33 where it shows fewer, 32 rise; of the 210 where it shows as many, 46 rise and 49 fall. These groups were made after the figures were known: a description, not a test.

### One result a product from the engine itself

The files of `passages` (one cut) were indexed once more with `--filename-index` and asked under `--search-field both`, which gives one result a file. Its ten products were compared with those of `first-holds`, as a count only; no value of that list was worked.

| Of 265 questions | |
| --- | --- |
| the same ten in the same order | 265 |
| the same ten in another order | 0 |
| other products | 0 |

It is 265 of 265 because of how the engine merges: under `both` it takes each file's best passage, and no file's name holds a word of a question ([baseline](commerce-baseline.md)), so the list is the rule's. The figure shows what the engine's code does, not something about these questions that might have failed. Before the product rule is applied, the first ten of the two lists differ on the 12 questions with a second passage. With names that hold a question's words, this count says nothing.

### Sizes and times

One run on a Mac in use by others; not a timing result. The times of the asks include starting one program for each of the 265 questions.

| Form | Files written | Index | Seconds to index | Seconds to ask |
| --- | --- | --- | --- | --- |
| `bounded` | 61 MB | 96 MB | 3.7 | 40 |
| `whole` | 92 MB | 137 MB | 3.2 | 45 |
| `passages` (one cut) | 92 MB | 147 MB | 4.6 | 50 |
| `features-first` | 61 MB | 93 MB | 3.1 | 33 |
| `passages` (one cut) with `--filename-index` | the same files | 150 MB | not kept apart | 26, indexing included |

## What this can say, and what it cannot

- One set of one furniture shop. Nothing here speaks for another catalogue, another language of names or records with many short fields.
- The set is [not fresh](commerce-baseline.md#the-set-is-not-fresh), and the figures are of half A only (the choosing half: the first hex digit of the SHA-256 of the question's id is 0 to 7). No form here asked a question of half B. The baseline's own script asks all 480 and its list of them is [S9-T17](tasks/S9-T17.md)'s, known before this task.
- About one result in five has no judgement.
- One width of line was run, and one passage size (the engine's 1,600).
- The forms were chosen knowing the set's lengths (how many products are longer than the bound, how many lose their features), though no quality figure of any of them.
- A difference here is of retrieval over judged products. It says nothing of whether a passage is fit to show as evidence.

## What a rule for `record-v1` would have to say

The choices, each with what this page holds on it. None is made here.

| Choice | The figures of this page that bear on it |
| --- | --- |
| A bound on a record's text, or none | One passage with no bound (`whole`): -0.0142 (-0.0249 to -0.0038) against a bound of 1,500; with the unjudged taken out -0.0064 (-0.0150 to +0.0025). No bound and passages (`passages`, one cut, lines of at most 80 characters): +0.0063 (-0.0002 to +0.0128); with the unjudged taken out -0.0005 (-0.0039 to +0.0030). Another bound than 1,500: no figure here |
| Where a long record is cut into passages (size, lines, shared text) | One cut (`passages`), as above. Any other: no figure here |
| Which part goes first | Features before description, under the bound (`features-first`): -0.0235 (-0.0425 to -0.0048); with the unjudged taken out -0.0275 (-0.0433 to -0.0121). Any other order, and order without a bound: no figure here |
| Whether the product's name stands in every passage | no figure here |
| One place a product | `passages` (one cut): 0.6865 with later passages taken out, 0.6848 with them left in and counting 0; 12 second passages in the ten in 12 questions |
| By which means a host gets one place a product | The list under `--search-field both` with `--filename-index` had the same ten products in the same order as the rule on all 265 questions, for `passages` (one cut). Under the default field there is no such option today |
| What the cutter's name fixes (the parts, their labels and order, what joins them, what a line is, the bound, the cut) | The bound: the first row. The cut and what a line is: the first two (`whole` and `passages` (one cut) differ only in where lines end). The order of the parts: the third. Which parts, their labels and what joins them: no figure here |

## To run it again

From the repository's root, with Zig 0.16.0 and `SEARCH_SIMPLI_LIBRARY_PATH` unset. Output folders must be new and outside the repository; the set is fetched by the person who runs it (its files' digests are on [the baseline's page](commerce-baseline.md#the-set)).

```sh
(cd zig && zig build -Doptimize=ReleaseFast --prefix <scratch>/prefix)
python3 -I scripts/commerce_baseline.py <the data folder> \
  --searchd <scratch>/prefix/bin/searchd --out <scratch>/baseline
python3 -I scripts/research/record_forms.py <the data folder> \
  --searchd <scratch>/prefix/bin/searchd \
  --baseline <scratch>/baseline/per-question.json --out <scratch>/run
```

One run of the second script took about four minutes and 1.3 GB. It was made twice, with Python 3.9.6: `result.json` and `per-question.json` were equal byte for byte. SHA-256 of `result.json`: `b21b7994861f51c27c5910f7179b02892980bdb79e9593b109733046e568902a`; of `per-question.json`: `db80b16fd4e76957831920a7c65a092749a5b5550d1e8555535f729eb21fd8cb`. `result.json` holds the SHA-256 of `searchd` (`72cf98dc99c75b6f7f0cf3b4dd8e2416ba5d0c0788df316eaebcdc8a72c459c8` here). From Python 3.12 on `sum`, which `evaluation.py` adds with, rounds otherwise, so last digits and digests may differ ([baseline](commerce-baseline.md#to-run-it-again)). `per-question.json` holds ids and lists and stays outside the repository.
