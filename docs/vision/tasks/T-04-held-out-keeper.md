# T-04. The keeper of held-out cases

- **Tool:** TB-04 of the [tools to build](../test-plan/to-build.md)
- **State:** Filed as [S9-T1](../../tasks/S9-T1.md) (24 Dec 2026); built, tested and merged on 24 Dec 2026 as `scripts/held_out_keeper.py`. **VD-84 is answered since (27 Dec 2026): the questions and answers lie in the repository.** The tool refuses such a place, so it cannot freeze C0's set as it stands
- **Ready:** yes
- **Depends on:** nothing
- **Waits for it:** C0's freeze, then C2, C4, D7
- **Needs from the maintainer:** nothing more. [VD-84](../decisions.md#taken) was answered on 27 Dec 2026: in the repository. So the parts below about an outside file, the salt and the log fall, as this line said they would. What stands: the split, a digest for each held-out case, the counts, the interval, the withheld totals, at most two attempts, each with its commit. The text below is the one it was built from. A change of the tool is to be filed before C0's freeze
- **Size:** S: about 250 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing. A script and its tests
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

A test set shows progress only as long as nobody has fitted the engine to it. Today's 58 cases lie open in the repository and only their outcomes are held back; the page about them says itself that this is not blind ([local-context score](../../local-context-score.md)). The next set is to judge a whole phase, so its questions and answers stay outside, and this tool is the only way they are used.

## What

By [the keeper of held-out cases](../test-plan/data.md#the-keeper-of-held-out-cases). Much of it stands in `scripts/local_context_score.py` (`held_out_object`, `withheld_cells`, `covered_sets`, `refuses_reveal`): take the rules over, and leave that script as it is.

1. `freeze`: reads cases, gives each 16 random bytes, writes into the repository the ids, kinds, split and a SHA-256 over salt and case; writes questions, answers and salts to the outside file.
2. `split`: by digest of the id, within each kind, 80 to 160.
3. `run`: takes the outside file's place as an argument, a commit, an attempt number. Checks every case against its digest and stops at the first that differs. Prints numbers of cases, won, lost and equal for each budget, and the 95 % paired interval. Rows go to the outside place only.
4. It refuses: to write rows inside the repository, a third attempt, a run without a commit, a total over one or two cases or one that another total lays open.
5. The log beside the outside file: date, commit, attempt, who.

## Not in this task

Any real case. The scoring of a pack (T-07). The choice of place and persons.

## Acceptance

1. On 30 made cases: freeze, split and run work, and two runs of one state give the same totals.
2. The planted faults are caught: a case's outcome in the public output; a case changed after the freeze; a third attempt; a salt left out.
3. Whatever the tool prints or raises, no question, answer or path of a held-out case is in it. A test searches the output, the errors and the exceptions of twenty bad inputs.
4. The interval equals one worked out by hand on a set of ten cases, and by a second formula on 160.

## Tests to write

Its own, with made cases only. It is the tool behind VT-QUAL-05, VT-QUAL-06, VT-QUAL-07, VT-QUAL-08 and VT-QUAL-12.

**Tools needed first:** none.

## Stop and ask

- The outside place would have to be named in a tracked file.
- A rule of `local_context_score.py` about withheld totals does not carry over to three budgets.

## For the tester

- Try to learn a held-out outcome from what is public: subtract totals of kinds, of budgets, of two attempts. Report each way you find.
- Guess a case: hash a list of likely questions without the salt and see that none matches.
- Interrupt a run; run it with a case missing, with one twice, with the file's lines in another order.
- Read what an exception prints. A traceback shows local variables' text more easily than one thinks.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** a count over a small kind gives an outcome away.
- Helps against F-69. It keeps honest people honest and does not stop anybody who has the file.

## Least sure of

How "at most two attempts" is enforced when the log can be edited by whoever holds it. It makes a third attempt visible, not impossible.
