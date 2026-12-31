# Trial R. Should newer files get a small push?

> **Test material, invented for [S8-T70](../../../../docs/tasks/S8-T70.md).** Not a registration of this project. No such trial exists, nothing in it was run, and no figure in it is a result.

**Status: run once. Open.**

## The sentence a run can refute

> *On the judging half of the set Fallow, a small push for newer files raises the share of questions whose first result is right by at least 4 points over today's order.*

**Mechanism:** where two files say different things about one matter, the newer one is more often the one that holds now.

**What it cannot say:** anything about folders whose dates are those of a copy and not of the writing.

## The settings

| Setting | Values |
| --- | --- |
| Size of the push, as a share of the first score | 0.02, 0.05, 0.1, 0.2 |
| Days after which the push is halved | 30, 90, 365 |

4 × 3 = 12 cells, all tried on the tuning half. A push that is never halved is not among them: it would be a sort by date, which is another question.

## The program, the baseline, the data

- **Smallest program:** the reference ranking and one added term, about 60 lines, with a test that a push of 0 gives today's list.
- **Baseline:** today's order. It can win: an old file is often the only one that answers.
- **Data:** the set Fallow, 200 invented questions on 120 invented files with invented dates, under the repository's licence. By a digest of their ids 60 are for tuning and 140 for judging.
- **The choice:** the cell with the greatest gain on the tuning half; of equal ones the smaller push. The judging half is ranked once, with that cell. A run that breaks off before a figure is printed may be started again, and the page says so.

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
| 2 June 2031 | Page committed |
| 4 June | Tuning half, 12 cells. Points gained: |

| Push | halved after 30 days | after 90 | after 365 |
| ---: | ---: | ---: | ---: |
| 0.02 | 0.0 | 1.7 | 1.7 |
| 0.05 | 1.7 | **5.0** | 3.3 |
| 0.1 | 1.7 | 3.3 | 3.3 |
| 0.2 | −3.3 | −1.7 | 0.0 |

| Day | What |
| --- | --- |
| 5 June | Chosen: a push of 0.05, halved after 90 days |
| 5 June | Judging half started. The machine went to sleep and the run broke off before it printed anything. Started again |
| 5 June | Judging half, the only figures seen: **+2.1 points,** 8 questions won and 5 lost of 140 |
| 6 June | Verdict written: **open** |
| 9 June | The heading of the table's last column put right ("356" to "365"). No figure changed |

The gain on the tuning half was more than twice that on the judging half. That is what choosing the best of 12 on 60 questions does.
