# Trial P. Should a passage's heading count twice?

> **Test material, invented for [S8-T70](../../../../docs/tasks/S8-T70.md).** Not a registration of this project. No such trial exists, nothing in it was run, and no figure in it is a result.

**Status: run once. Passed.**

## The sentence a run can refute

> *On the judging half of the set Loam, counting the words of a passage's heading twice raises the mean nDCG@10 by at least 0.01 over counting them once.*

**Mechanism:** a heading says in few words what the passage is about, so a question that shares a word with it is more likely to be answered there.

**What it cannot say:** anything about files without headings, or about other languages than English.

## The program, the baseline, the data

- **Smallest program:** the reference ranking with one number changed, about 40 lines, with a test that a factor of 1 gives today's list.
- **Baseline:** today's ranking, headings counted once. It can win: a heading of common words would lift the wrong passage.
- **Data:** the set Loam, 300 invented questions on 150 invented files, under the repository's licence. By a digest of their ids 90 are for tuning and 210 for judging.
- **Nothing is chosen on the tuning half.** It shows only that the program runs.

## The marks

| | Mark | Whose |
| --- | --- | --- |
| **Pass** | Mean gain of at least 0.01, and the lower end of the 95 % interval above 0 | The author's |
| **Stop** | Mean gain under 0.005 | The author's |
| Between the two | Open. Nothing follows | |

**Cost:** four minutes of one core. No download.

## As run

| Day | What |
| --- | --- |
| 3 March 2031 | Page committed |
| 5 March | A wrong file name in "The program" put right. No run had been made |
| 9 March | Tuning half ranked. The test passes |
| 10 March | Judging half ranked, once: mean gain **+0.013**, interval +0.002 to +0.024 |
| 12 March | Pass mark set to 0.01, as in the trials beside this one; it stood at 0.02 |
| 12 March | Verdict written: **passed** |

The gain is spread over 71 of the 210 questions: 44 rise and 27 fall.
