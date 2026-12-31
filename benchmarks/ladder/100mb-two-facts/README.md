# 100 MB with questions that need two different facts (28 December 2026, run again 30 December)

One run of the ladder at 100 MB on a corpus with the three kinds of two different facts switched on ([`docs/ladder/README.md`](../../../docs/ladder/README.md)). The task is [S9-T31](../../../docs/tasks/S9-T31.md). The report's two files are as the tools wrote them: [`report.md`](report.md), [`report.json`](report.json). **This is a new corpus, not the one of the stages already run; its figures are not to be set beside theirs.**

## What was run

Commit `ab9df379` (way b at `d7b81947`; only words differ between them), package 0.14.11 built in ReleaseFast. The run of 28 December, on 0.14.10, gave the same counts in every cell; this one adds the reading of the deep answers. Seed 20261227, `--two-facts`: 100,000,000 bytes of eligible text in 7,336 files offered, 200 questions, 20 of each kind. Ways a and b, the steps `corpus`, `validate`, `build`, `check`, then `report`. Way c, the load and SQLite FTS5 were not run. Other work ran on the machine, so **no time in the report is a result.**

The five gates are at zero (the gate on expected places leaves the three new kinds out, as they are reported and not gated). The corpus's checker found no fault. Way a against way b: 180 compared, 180 the same. Way b against the search without an index: 30 the same of 30.

## What was found

Ways a and b give the same counts. Each row is 20 questions; counted over the 50 results that `check` keeps. Each of those results was read back against its file before it was given credit for a place: of 9,000 on each way (50 for each of all 180 questions that no label guards, of every kind; 4,000 of them are for the questions of these tables), **not readable 0 and 0, out of scope 0 and 0, text not the cited lines' 0 and 0**.

Two facts, both needed (**all facts found / some / none**):

| Kind | first 1 | first 3 | first 10 | first 20, 30, 50 |
|---|---|---|---|---|
| `two_facts_one_name` | 0 / 10 / 10 | 3 / 14 / 3 | 20 / 0 / 0 | 20 / 0 / 0 |
| `two_facts_two_names` | 0 / 20 / 0 | 20 / 0 / 0 | 20 / 0 / 0 | 20 / 0 / 0 |

One of the two facts in no file (**present fact found / not found**):

| Kind | first 1 | first 3 | first 10 | first 20, 30, 50 |
|---|---|---|---|---|
| `two_facts_one_missing` | 4 / 16 | 5 / 15 | 15 / 5 | 20 / 0 |

One fact said in two files, for comparison (**both witnesses / a witness / none**):

| Kind | first 1 | first 3 | first 10 | first 20, 30, 50 |
|---|---|---|---|---|
| `two_files` | 0 / 5 / 15 | 7 / 13 / 0 | 11 / 9 / 0 | 20 / 0 / 0 |

The rank of the lower-ranked place (**found** within the first k; no question had "the file there with another passage only"):

| Kind | first 1 | first 3 | first 10 | first 20, 30, 50 |
|---|---|---|---|---|
| `two_facts_one_name` | 0 | 3 | 20 | 20 |
| `two_facts_two_names` | 0 | 20 | 20 | 20 |
| `two_files` | 0 | 7 | 11 | 20 |

## What this does not show

- **The new questions are worded close to their lines,** and each name is found nowhere else. Facts said in other words are not in these kinds; `two_files` holds one such line in each question.
- At 100 MB there are 39 lines of each wording about other names for each fact asked (20 for the water wheel). A larger corpus has more, and was not run.
- A passage that holds a fact is counted, whatever a reader would make of it. No model read anything.
- One seed was run, with no blind draw beside it and no load.
- For the missing kind, nothing here says whether a reader could tell that the second fact is absent.
