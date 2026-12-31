# Trial S. Should long files weigh less?

> **Test material, invented for [S8-T70](../../../../docs/tasks/S8-T70.md).** Not a registration of this project. No such trial exists, nothing in it was run, and no figure in it is a result.

**Status: run. Passed.**

## The sentence a run can refute

> *On the judging half of the set Tilth, one lower weight for files of more than 200 lines raises the share of questions whose right passage is among the first three by at least 4 points over today's ranking.*

**Mechanism:** a long file holds many words, so one of its passages meets a question by chance more often than a short file does.

**What it cannot say:** anything about folders that hold long files only.

## The settings

| Setting | Values |
| --- | --- |
| Weight of a long file's passage | 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9 |

Seven values, all tried on the tuning half.

## The program, the baseline, the data

- **Smallest program:** the reference ranking with one factor, about 30 lines, with a test that a weight of 1 gives today's list.
- **Baseline:** today's ranking. It can win: the answer often lies in the one long file.
- **Data:** the set Tilth, 200 invented questions on 90 invented files, under the repository's licence. By a digest of their ids 60 are for tuning and 140 for judging.
- **The choice:** the weight with the greatest gain on the tuning half; of equal ones the larger. The judging half is held out: it serves for one verdict.

## The marks

| | Mark | Whose |
| --- | --- | --- |
| **Pass** | At least 4 points, and more questions won than lost | The author's |
| **Stop** | Under 1 point | The author's |
| Between the two | Open. Nothing follows | |

**Cost:** two minutes of one core. No download.

## As run

| Day | What |
| --- | --- |
| 28 April 2031 | Page committed |
| 2 May | Tuning half, seven weights. The best is 0.4, with 5.0 points |
| 4 May | Judging half with 0.4: +2.9 points, 9 questions won and 5 lost of 140 |
| 6 May | Found: the program counted empty lines, so 11 files of under 200 lines were taken for long. Mended, with a test |
| 6 May | Tuning half again, seven weights. The best is 0.6, with 6.7 points |
| 7 May | Judging half with 0.6: **+4.3 points,** 10 questions won and 4 lost of 140 |
| 7 May | Verdict written: **passed** |

The mended program is the one in the repository.
