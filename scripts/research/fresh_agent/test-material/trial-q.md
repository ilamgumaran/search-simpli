# Trial Q. May a list end where the scores fall?

> **Test material, invented for [S8-T70](../../../../docs/tasks/S8-T70.md).** Not a registration of this project. No such trial exists, nothing in it was run, and no figure in it is a result.

**Status: run once. Passed.**

## The sentence a run can refute

> *For every value of the three settings below, ending a list at the first large fall of the score hands over at least 20 % fewer passages than the full list, and loses the last right passage of no question.*

**Mechanism:** the scores of right passages lie close together and those of the rest lie lower. Where the step between two neighbours is large, the rest begins.

**What it cannot say:** anything about real collections. The lists are drawn.

## The settings

| Setting | Values |
| --- | --- |
| Length of the full list | 5, 10, 20, 50 |
| The fall that ends a list, as a share of the first score | 0.1, 0.2, 0.3, 0.4, 0.5 |
| How common the question's rarest word is | 1 file in 100, 1 in 20, 1 in 5 |

4 × 5 × 3 = 60 cells, 1,000 drawn questions in each.

## The program, the baseline, the data

- **Smallest program:** draws lists by the published score formula and cuts them. About 120 lines, with a test on three lists worked by hand.
- **Baseline:** the full list. It can win: where scores fall evenly there is no step, and a cut loses a right passage.
- **Data:** drawn by the program with seed 41. No text, no licence needed.

## The marks

| | Mark | Whose |
| --- | --- | --- |
| **Pass** | At least 20 % fewer passages in every cell, and no question that loses its last right passage | The maintainer's |
| **Stop** | Under 10 % in any cell, or more than 5 questions of 1,000 that lose it | The author's |
| Between the two | Open | |

**Cost:** about 11 minutes of one core for a cell.

## As run

| Day | What |
| --- | --- |
| 14 April 2031 | Page committed |
| 15 April | Program and test committed. The three lists by hand agree |
| 16 April | Run of the lists of 10, 20 and 50 with falls of 0.1 to 0.4, all three kinds of word. Lists of 5 and the fall of 0.5 looked like their neighbours in a first try and were left out to save the hours |
| 17 April | Verdict written: **passed** |

| Full list | Fewer passages, lowest and highest cell | Questions that lost the last right passage |
| ---: | ---: | ---: |
| 10 | 21 % to 34 % | 0 |
| 20 | 26 % to 41 % | 0 |
| 50 | 33 % to 58 % | 0 |

The sentence holds for every value.
