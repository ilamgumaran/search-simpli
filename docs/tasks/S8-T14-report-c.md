# S8-T14, builder C: the researchers' programs, with tests (Report)

**Model:** `claude-sonnet-5-6` · **Branch:** `task/S8-T14-programs`, from `a2129e1b` · **Rulings:** 19 (and 8, 22) of [S8-T14](S8-T14.md) · 24 Dec 2026

**The stop point of ruling 19 is not met:** on the three named examples of the first research file, section 3.3, the reference model's own function for one word's part gives the same bits as the researcher's figures.

Every figure below is arithmetic on invented data, not a measurement of the engine.

## To correct where the research is copied

1. **Section 3.5, "9,700 of 20,000 blocks" is 9,700 of 100,000.** In `bound_check.py` the loop over blocks tests its own variable `_` to stop after 20,000, but the loop over a block's 128 passages inside it uses `_` too, so the test never holds: it runs 100,000 blocks and prints "of 20000". The share is about 1 block in 10, not 1 in 2. The worst shortfall (5.7 %) and its example are of those 100,000 blocks. `bound_margin.py` runs 100,000 and says so.
2. **Section 3.3, the row "the whole allowed range"** is 41,745 parts above the plain corner with the model's part, not 48,310, and the largest excess 3.97 units of 2^-24, not 4.31. See below. With the model's part no excess above 4 units was seen, so the sentence "excesses of over 4 units of 2^-24 were seen" rests on the researcher's formula, which differs from SPEC-SCORE-06 as the model reads it for counts and lengths above 2^24.

I did not edit the research files; they are another hand's.

## The programs

| Program | What it is | What changed from the researcher's |
| --- | --- | --- |
| `scripts/research/bound_margin.py` | `bound_check.py` and `term_check.py` in one | The part of a word is `contribution` of `docs/vision/spec/reference/model.py`; the raised bounds, the term bound and the sums use the model's binary32 operations. The single stored pair stays in real arithmetic (binary64, weight left out), as the researcher had it. Functions and names; `--seed`, `--term-seed`, `--divide`. The order of the draws is the researcher's |
| `scripts/research/skip_count.py` | `skip_count.py` | Classes and names; a bound count that nothing read is gone; the lists can be built and asked from a test. Same arguments. Its own binary64 scoring, as before |
| `scripts/research/delta_model.py` | `sim2.py` (not `sim.py`) | Names; a row for one size; `--files-per-publish`. An oddity of the first segment (a list, set right in the first step) is written as the number it became |

No checker asked for a register entry: `check_layers.py` is about `zig/src/` and passes unchanged.

## The figures, compared

The researcher's originals were also run once from the scratch folder.

- `skip_count.py 5000 1 local`: the rewrite's output is identical to the original's (`diff`, no line).
- `sim2.py`: identical but for the gate's own first line.
- `bound_check.py`, `term_check.py`: the originals give every figure of the research file (with the denominator of point 1). The rewrite's output differs only in the whole-range line and in "of 100000 blocks".

### Bounds (sections 3.3 to 3.5)

| Figure | Researcher | Here | Equal |
| --- | --- | --- | --- |
| k1 1.2, b 0.75, counts to 60: above the plain corner, of 400,000 | 0 | 0 | yes |
| k1 1.2, b 0.75, counts to 20,000, of 400,000 | 0 | 0 | yes |
| k1 1.2, b 0, counts to 3,000, of 200,000; largest excess | 1; 1.42 | 1; 1.42 | yes, yes |
| k1 = 0, of 200,000; excess | 14,180; 3.38 | 14,180; 3.38 | yes, yes |
| k1 2^-20 to 2^-8, of 200,000; excess | 3,448; 3.64 | 3,448; 3.64 | yes, yes |
| Whole range, of 400,000 | 48,310 | 41,745 | **no** |
| Whole range, largest excess | 4.31 | 3.97 | **no** |
| Above the corner raised by 1 + 2^-20, of 1,800,000 | none | 0 | yes |
| Example 1: part; plain corner | `da988c p+1`; `da988a p+1` | same bits | yes, yes |
| Example 2 | `5098cc p+1`; `5098ca p+1` | same bits | yes, yes |
| Example 3 | `67c106 p+4`; `67c104 p+4` | same bits | yes, yes |
| Length alone, not monotone, of 300,000 | no failure | 0 | yes |
| Above plain W x (k1 + 1), of 400,000 | 26,754 | 26,754 | yes |
| Worst, in 2^-24 | 2.81 | 2.81 | yes |
| Above it x (1 + 2^-16) | none | 0 | yes |
| Named example (W, k1 = 0, N = 3) | 3.302381992340088 | the same | yes |
| Sums of bounds in the plan's order below the score, of 200,000 | 0 | 0 | yes |
| Sorted order below the score | 31,109 | 31,109 | yes |
| One pair: blocks too low | 9,700 | 9,700 | yes |
| One pair: blocks tried | 20,000 | 100,000 | **no** (point 1) |
| Worst shortfall | up to 5.7 % | 5.7 % | yes |
| Its averages: written; asked | 55.4; 28.7 | 55.4; 28.7 | yes, yes |
| Its pairs: kept; best | (5, 54); (2, 11) | (5, 54); (2, 11) | yes, yes |

31 figures, 28 equal.

**Why the whole range differs.** The model rounds a count and a length to binary32 before it multiplies (`contribution`: `n, l = f32(count), f32(length)`); the researcher's formula multiplies the whole numbers and rounds the product once. A diagnosis in the scratch folder, the same 400,000 draws through both: 48,310 above the corner with the researcher's `part`, 41,745 with the model's; 41,688 cases differ in at least one bit, and in **none** of them are all counts and lengths 2^24 or less. Nothing was tuned. The raised corner held in both.

### Postings left unscored (section 3.6): share of postings scored / of blocks touched, percent

| Question | k | Nothing stored | Corner per block | Frontier | Equal |
| --- | --- | --- | --- | --- | --- |
| 1 word, local | 10 | 100/100 | 78/78 | 16/16 | yes |
| 1 word, local | 100 | 100/100 | 91/91 | 47/47 | yes |
| 1 word, not local | 10 | 100/100 | 100/100 | 23/23 | yes |
| 2 words, local | 10 | 18/59 | 18/58 | 15/55 | yes |
| 3 words, local | 10 | 15/53 | 14/52 | 12/51 | yes |
| 3 words, local | 100 | 26/77 | 26/77 | 24/77 | yes |
| 3 words, not local | 100 | 29/95 | 28/94 | 25/93 | yes |
| 5 words, local | 10 | 12/50 | 11/50 | 10/49 | yes |
| 3 words, local, 5,000 passages | 100 | 69/99 | 68/99 | 64/98 | yes |

Researcher's figures and mine are the same in all 54 places, so one table stands for both. All answers equalled the exhaustive ones.

Three more figures of the text, all equal: frontier pairs a block "6 to 8 on average" (6.16 not local, 8.34 local) and "at most 43" (43); blocks saved "5 to 23 % at depth 100" (so in the table's rows; over all the questions of two words and more that the program prints, it is 5 to 24 %).

57 figures, 57 equal.

### Bytes written (second file, section 3), mean MB a publish

One file a publish (researcher's and mine the same in all 24 places):

| Read files | Whole rewrite | Two parts, square-root | Two parts, d3's rule | Up to 8 segments | Equal |
| --- | --- | --- | --- | --- | --- |
| 400 | 1.16 | 0.080 | 1.14 | 0.036 | yes |
| 1,700 | 4.93 | 0.167 | 1.69 | 0.093 | yes |
| 4,000 | 11.60 | 0.257 | 1.56 | 0.187 | yes |
| 17,000 | 49.30 | 0.533 | 3.13 | 0.515 | yes |
| 48,000 | 139.20 | 0.899 | 8.65 | 0.573 | yes |
| 170,000 | 493.00 | 1.702 | 27.89 | 0.679 | yes |

Fifty files a publish (the same in all 12 places):

| Read files | Whole rewrite | Two parts, square-root | Up to 8 segments | Equal |
| --- | --- | --- | --- | --- |
| 1,700 | 4.93 | 1.09 | 0.93 | yes |
| 17,000 | 49.30 | 3.67 | 1.65 | yes |
| 48,000 | 139.20 | 6.21 | 2.79 | yes |
| 170,000 | 493.00 | 11.71 | 4.48 | yes |

From the text, all equal: about 57 and 32 bytes written a byte changed at 1,700 files; about 17 folds in 1,000 publishes; under 1 MB a change up to roughly 59,000 files (arithmetic of the rule).

40 figures, 40 equal.

**In all: 128 figures compared, 125 equal.**

## Tests

18 tests in three modules, 1.4 s together.

| Module | Tests | Holds |
| --- | --- | --- |
| `tests/test_research_bound_margin.py` | 10 | The three examples to the bit with the model's part; each above the plain corner and not above the raised one; a sample of 4,000 cases from each of the six ranges with none above the raised corner (and more than 100 above the plain one); length alone; sums in the two orders; the term bound's example and sample; the stored pair, by real arithmetic and by the model's part |
| `tests/test_research_skip_count.py` | 3 | Counts of five fixed cases on 2,000 passages; every answer equal to the exhaustive one for every bound, 1, 3, 10 and 100 kept; a bound divided by 100 is caught |
| `tests/test_research_delta_model.py` | 5 | Ten cells of the tables at 400 and 1,700 files; the square-root rule's arithmetic; 59,000; 57, 32 and 17 |

Held figures that are this program's own, from fixed seeds, and not the researcher's: 737 of 5,000 sums in rising order below the score; 99 of 1,000 blocks with a too-low pair; 1,358 of 20,000 parts above the plain term bound; the 2,000-passage counts.

## Checks

Run at `08358911` (the three programs and tests); this Report is the only file added after it.

| Check | Last line |
| --- | --- |
| The three modules | `OK` (10, 3 and 5 tests) |
| `python3 -m unittest tests.test_vision_traceability` | `OK` (21 tests) |
| `python3 -I scripts/check_no_home_paths.py` | no output, exit 0 |
| `python3 scripts/check_requirements.py` | `Requirements register OK: consistent across register, specification, use-cases, contracts, and capability specs.` |
| `python3 scripts/check_layers.py` | `check_layers: OK (50 files in layers, 3 module roots, ...)` |
| `git diff --check origin/main...HEAD` | no output, exit 0 |
| `python3 -m unittest discover -s tests` (library path unset, through the gate) | `Ran 1280 tests in 600.344s`, `OK (skipped=7)` |

The whole suite ran once, in this worktree on the build Mac; the Zig suites were not run (no Zig file changed). GitHub's `checks` run for the branch was not read.

## The commands

```
python3 scripts/research/bound_margin.py
python3 scripts/research/skip_count.py 100000 1 flat
python3 scripts/research/skip_count.py 100000 1 local
python3 scripts/research/skip_count.py 5000 1 local
python3 scripts/research/delta_model.py
```

## Not done

- The research files are not corrected (the two points at the top).
- No count on real text; nothing in the engine, the specification or a vector.
- The other figures of the research files that are not from these programs were not checked.

## Rules bent

- **Background runs.** Long commands were started in the foreground; the tool harness moved those that passed 180 s (waiting at the gate included) to the background by itself. While they ran I read their log files a few times and listed processes once. No `sleep`, no watcher.
- **First test run.** The bound test was first written with three made-up placeholder counts, which failed; they were replaced by what the fixed seeds give. No researcher's figure was touched.
- **Not a copy.** The stored-pair count uses a real-number shape of the part written in `bound_margin.py`: the model has only the binary32 function, and the researcher's count is in real arithmetic. A test holds the named pair with the model's part as well.

## What was read

Whole: `docs/tasks/S8-T14.md`, `docs/process/ROLES.md`, the first research file, the four programs rewritten (and `sim.py`). In part: the second research file (section 3 with both tables, parts of sections 4 and 5); `model.py` (the number, scoring and opening parts); `05-scoring.md` (SPEC-SCORE-06 to 16); `tests/test_vision_spec_vectors.py` (the first 80 lines); `check_layers.py` and `check_test_counts.py` (opening and searched lines). Not read: the third research file and the verifier's file.
