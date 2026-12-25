# The baseline of commerce: today's engine on 480 judged questions

The vision's step D0 ([page](vision/tasks/D0-baseline-of-commerce.md), VT-QUAL-09), done as [S9-T17](tasks/S9-T17.md), 25 December 2026. **This is the number step D1 has to beat.** There is no bar for it. Measured on a Mac (macOS arm64), package 0.14.2.

## The number

| | |
| --- | --- |
| **nDCG@10, mean over all 480 questions** | **0.6621** (0.6621116656158399) |
| 95 % interval from resampling the questions | 0.6334 to 0.6903 (0.633445198064949, 0.6902544290923641) |
| Mean over the 479 questions that have a right product | 0.6635 (0.66349394466723) |

One of the 480 questions has no product judged Exact or Partial. It counts 0 in the headline, since D0 asks for all 480; the second mean leaves it out.

The interval says how far the mean swings with other questions; it is not the width of the bar. D1 is judged by a *paired* interval of the difference, question by question, which needs `per-question.json`: that file is outside the repository and is made again by [the commands below](#to-run-it-again).

It is not comparable with [the trial's figure](relevance-benchmark.md#first-observed-lexical-results), which was 47 chosen questions over 10,000 chosen products.

### What else was counted

| What | Figure |
| --- | --- |
| Questions with nDCG@10 of 0 | 23 of 480 |
| of which: no product judged Exact or Partial | 1 |
| of which: the engine names a word of the question as found nowhere (`query_term_unmatched`; it may still have searched near spellings) | 6 |
| of which: there are right products and none is in the first ten | 16 |
| of which: the list was empty | 0 |
| Results in the first ten, all questions | 4,792 (one question has fewer than ten) |
| of which without any judgement, counted 0 | 945, **19.7 %** |
| Questions with equal scores at places 10 and 11 | 21 of 480 |
| Questions that hold the word `product` or `products` | 0 |
| Questions that hold a number as a file's name writes it (five digits) | 0 |
| Questions that hold a number equal to some file's number, written another way | 37 |

The files are named `product-<number>.md`, and a name's words count in the engine. No question holds one of those words as the name writes it.

About one result in five has no judgement and counts as wrong. A later gain or loss can partly be a change in which unjudged products are shown. They are not spread evenly:

| Results without a judgement in the first ten | Questions | Mean nDCG@10 of those |
| --- | --- | --- |
| none | 242 | 0.850 |
| one to four | 155 | 0.608 |
| five or more | 83 | 0.216 |

| What | Figure |
| --- | --- |
| Questions with ten of ten without a judgement | 16 |
| Zeros that hold no judged result at all | 17 of 23 |
| Questions whose first result is without a judgement | 86 |
| The mean if every unjudged result in a first ten were Exact (and stood in the ideal order as such) | 0.840 |

So most zeros say that nobody judged what was shown, not that what was shown is wrong. D1 reports these same counts beside its gain.

## What was measured

- **The engine:** `zig/` and `src/` as on `main` at commit `a06b997c` (package 0.14.2). D1 runs this script again on the commit it starts from, since any change to a default in between moves the bar.
- **One file a product, one passage a file:** the rendering of `scripts/prepare_wands_smoke.py` (name, class, category, description, features on one line), cut at 1,500 characters. 42,994 files, 42,994 passages.
- **Indexed with `searchd index` and no option; asked with `searchd evidence` and `--top-k 10`,** the default field (`content`). Lexical only.
- D0's page says `searchd import-json`. That was not used: a host indexes a folder as `searchd index` does, and the export for `import-json` writes the older analyzer `ascii-alnum-v1` unless told otherwise, which would measure another engine.

**The reason against this preparation.** The engine does not cut a long file off; it indexes the whole file in passages. Of 42,994 products 32,618 (76 %) render longer than 1,500 characters, and the bounded form keeps 60,528,305 of 92,093,364 characters (66 %). So a third of the text is never searched: the number is that of a shop that shortens its records. **D1 puts in the same 1,500 characters when it is compared with this number,** or its gain mixes new fields with recovered text.

The reasons for it: the product is what is judged, and with several passages a product one product can take several of the ten places; and a bounded product is one passage in today's engine. No other preparation was run over the 480 questions.

## The measure

- Exact is grade 2, Partial 1; gain 2^grade - 1; discount log2(place + 1); ten places, with `src/search_platform/evaluation.py`.
- A product without a judgement counts 0, as does one judged Irrelevant.
- The ideal order is made from all products judged Exact or Partial for the question, not only those found.
- 14 pairs of question and product (in 14 questions) are judged two ways. The higher grade holds, whatever the order of the rows. The preparer's own profiles are unchanged: there the later of two positive rows still holds, and the trial's `profile_id` comes out as in July.
- Ties keep the engine's order: equal scores are broken by the file's place in the index, which is path order, so the lower product number stands first.
- Interval: the 480 values in the order of the questions' numbers, 10,000 resamplings of 480 with replacement from `random.Random(20261225)`, the values at places 250 and 9,749 (counted from 0) of the sorted means.

## The set

A public furniture-shop set with judged questions (WANDS, MIT licence), fetched by the person who runs it. Nothing of it is in this repository.

| File | Rows | Bytes | SHA-256 |
| --- | --- | --- | --- |
| `product.csv` | 42,994 | 90,621,131 | `d993926254572e6eba96c8fd87cc549a17fb91ad3748308036eee4cf92b10ac6` |
| `query.csv` | 480 | 19,942 | `63b61660560fecc33ec490804c7e2b81402ee3e7c31a9cbb5e03736639f68e95` |
| `label.csv` | 233,448 | 5,736,234 | `c11fe81ad62f17f56f316b0ec9630ebe8fbe1393578cb0ca4f05c17253a180ef` |

Judgements: 25,614 Exact, 146,633 Partial, 61,201 Irrelevant; 231,873 distinct pairs.

## The set is not fresh

No nDCG@10 over all 480 questions, by either way of preparing products, was found in the repository before this run. But all 480 had been asked before, with this same rendering:

- [S8-T20](tasks/S8-T20.md) printed how many of the top 100 results over all questions carry each grade.
- [HYP-7](vision/research-track/hyp-7-where-a-list-ends.md#as-run) printed F, precision, recall and counts of harmed questions on one half of the questions, also on the first ten, and with the halves changed over, gains and counts of harmed questions on the other half too.

Nothing in the engine was changed from those figures. A later gain on these questions is a gain on a known set, and none of the 480 is held out.

## The trial's fall, recorded and not mended

The trial of July 2026 (10,000 products, 47 questions, the Python reference) gave 0.6866. The same corpus and judgements (same `profile_id`) give **0.6749** today. Rerun with the reference of older commits:

| Commit | What came in | nDCG@10 | Questions whose ten changed |
| --- | --- | --- | --- |
| `2a512cbb` to `24857874` | the trial's code, up to the title field | 0.686618 | 0 |
| `e0d258b5` | misspelling tolerance `fuzzy-v1` | 0.675806 | 4 of 47 |
| `07e842a5` | folding and light stemming `fold-groups-v1` | 0.671711 | 25 |
| `f2d6f6c6` | verb forms `fold-groups-v2` | 0.672318 | 3 |
| `e43b0b2a` | `fold-groups-v3` | 0.674850 | 1 |
| `3ff17cbe` | 0.14.0 | 0.674850 | 0 |

On 47 questions this says which way, not how much. Whether those rules cost on products is a question for its own task, on a half of the set chosen beforehand. `searchd` gives 0.6748 on the same 47.

That task is S9-T18; what the two rules do on half A is in [rules-on-products.md](rules-on-products.md).

## The catalogue for timing (D-CAT)

`python3 scripts/gen_catalogue.py --items N --digest` ([S9-T6](tasks/S9-T6.md)), seed 20261224, each size twice on this Mac:

| Items | SHA-256 | Bytes |
| --- | --- | --- |
| 10,000 | `d115800c40fdfcf83b3500393a93cfc3f79fe4e43d034df3922e6d31135d9f73` | 3,171,442 |
| 100,000 | `dfe55c53b97a8ecedcaa09869c0dbd9792d4b21c395d5d7fbd1d82b4f9ec0fd2` | 31,829,888 |
| 1,000,000 | `3b888400caf98c8a241a9dfaed7917cd7f351b9c5baa488cdd2c695e226fdf63` | 320,963,161 |

All equal on both runs and equal to those S9-T6 wrote. VT-DATA-01 also asks for two machines: a second machine was not available, so that row is **half met** here.

## To run it again

From the repository's root, with Zig 0.16.0 and `SEARCH_SIMPLI_LIBRARY_PATH` unset. The output folder must be new and outside the repository.

```sh
(cd zig && zig build -Doptimize=ReleaseFast --prefix <scratch>/prefix)
python3 -I scripts/commerce_baseline.py <the data folder> \
  --searchd <scratch>/prefix/bin/searchd --out <scratch>/run
```

`result.json` also names the analyzer the indexer printed (`analyzer-v2`) and the passages indexed. About two minutes on a Mac (rendering 5.6 s, index 2.8 s, the questions 110 s) and 260 MB of disk. `<scratch>/run/result.json` holds the figures above; `per-question.json` beside it holds ids and lists and stays outside the repository.

The run was made twice, with Python 3.9.6: both files were equal byte for byte. SHA-256 of `result.json`: `f2004ef4c085a4e3271e990ae3112dbe6fdb3ec485bc19c5601fe0fd7321ad3a`; of `per-question.json`: `88c255c525a172be777e2f2825fd41a86be404bdc1a5511553da48871d5a250b`. `result.json` holds the SHA-256 of `searchd` itself (`72cf98dc99c75b6f7f0cf3b4dd8e2416ba5d0c0788df316eaebcdc8a72c459c8` here), so another build's file differs in that line. From Python 3.12 on, `sum`, which `evaluation.py` adds with, compensates its rounding: the tester emulated it and 217 of the 480 values differed in their last digits, so `per-question.json` and both digests would differ, while the mean, the interval and the 479 mean stayed equal to the last digit.
