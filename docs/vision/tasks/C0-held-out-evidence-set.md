# C0. The held-out evidence set

- **Step:** C0 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** yes, up to the freeze; the freeze waits for VD-84
- **Depends on:** nothing
- **Tools first:** T-04
- **Needs from the maintainer:** [VD-84](../decisions.md) before the freeze: where the held-out questions and answers lie, and who may open them. Written on the recommendation, one file outside the public repository, opened by him and the tester of an attempt, with a line in a log. *If they lie in the repository:* parts 1 to 4 stand, the salt and the outside file fall, and the set is held out but not blind. **And persons:** at least one human reader for the 40 drawn cases
- **Size:** L in hours, no product line. 40 to 80 hours of reading for a person, by the test plan's guess
- **Who:** five hands that are not one: writer of the folder, writer of the questions, two readers, tester. None of them builds C1 or C2. The orchestrator gives them out
- **What moves:** nothing. Files, a script and cases
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

The whole evidence phase is to be judged by one question: does a model get more of the facts it needs in the same few thousand bytes? Today's 58 cases cannot say it. They are too few, they lie open in the repository, and one builder wrote both folder and cases. 160 fresh held-out cases can show a gain of about ten points (arithmetic, [data](../test-plan/data.md#d-evid-in-detail)). **This task takes the longest of all, needs no engine work, and C2 cannot be judged without it. So it starts first.**

## What

By [the method](../test-plan/data.md#d-evid-in-detail), in its order.

**Part 1. The rules for a case, then stop.** One page: what a fact is; how its lines are marked; when two files hold the same fact; what "nothing answers" means, by [its two sorts](../test-plan/data.md#a-case-without-an-answer). Ten made examples, two of them hard. The orchestrator reads it before one case is written.

**Part 2. The folder.** A tracked script writes 200 to 300 invented files of a kind that neither D-J2 (a household and a school) nor D-LOCAL (a boat club) has: long files, tables, logs, near doubles, out-of-date versions, some in Tamil, some that cannot be read, some hidden.

**Part 3. The questions.** Another hand, who has read the files and not the engine's code, writes 270, in these shares: 30 % facts in several files; 15 % several facts in one long file; 15 % one fact in the file's words; 10 % one fact in other words; 10 % two files that disagree by date; 10 % rows of a table or log; 10 % nothing answers, half of each sort. At least a tenth of each kind in Tamil.

**Part 4. The readers.** 40 cases drawn by digest; two readers who are neither writer mark the lines without seeing the answers. **38 of 40 agree: passed. 34 to 37: the rules that let the others differ are mended, all cases they touch are judged again, and 40 new ones are drawn, once. 33 or fewer, or fewer than 38 the second time: part 1 again.** A case both call unclear goes out. Both readers read every case without an answer. 240 remain: 80 to tune and 160 held out, split by digest within each kind.

**Part 5. Is it neither too easy nor too hard?** Ten passages cut to the budget, today's way, over the **tuning half only**. Between one and nine in ten must be complete. Also read here: how many tuning cases differ between two ways, and from it whether 160 is enough. **Stop.**

**Part 6. The freeze,** through T-04, once VD-84 is answered: folder, tuning cases, split and digests in the repository; held-out questions, answers and salts with the keeper.

## Not in this task

Any change of the engine. Any look at how the pack (C2) does. D-PARA and D-MISS.

## Acceptance

1. VT-QUAL-05: 240 cases, 80 and 160; each kind's share the same in both halves within two cases; every expected line stands in its file at the lines named; no question and no answer text stands in both halves.
2. Two readers agree on at least **38 of the 40** drawn cases, or of the 40 of the second and last draw; at least one of the two is a person. The Report has the numbers of each round and what the rest differed in. For each case without an answer of the first sort a script shows that the deciding word stands in no file the asker may see.
3. Today's way completes between one and nine in ten of the tuning cases, by `scripts/local_context_score.py`'s rule.
4. The script writes the same folder, byte for byte, twice and on two machines.
5. A search of the repository, its history on this branch included, finds no held-out question, answer or outcome.
6. Each check has caught a fault planted in it: a line number one off; a case in both halves; a case changed after the freeze.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-QUAL-05 | quality | D-EVID |

**Tools needed first:** TB-04 ([T-04](T-04-held-out-keeper.md)), at the freeze; its `split` in part 4.

## Stop and ask

- 33 or fewer of 40 agree, or fewer than 38 in the second draw.
- Under one or over nine in ten of the tuning cases complete.
- A hand is missing: two of the five roles would fall to one agent or person.
- A held-out case was seen by a builder, or stood in a commit, a log or a message, for any moment. It goes out, and the orchestrator is told.

## For the tester

You are the one who reads the 40 cases without the answers. Beside that:

- **Answer them from the folder with a text search of your own,** not with the engine. A case that only the engine's words can find is written for the engine.
- **Look for cases that give themselves away:** the question's rare word stands in one file only; the answer's file is always the longest; "nothing answers" is always asked in the same tone.
- **Try the splitter:** the same case under two ids; a case moved from one kind to another after the split.
- **Cases without an answer:** find the answer. Take the deciding word in its other forms and spellings, in both languages.
- **Write three false cases** and see whether the readers' rule catches them.
- **Does the set favour what C2 will do?** The writer of the design wants joined pieces to win. Say how many cases can be won only by joining.
- **Invented?** Search the names against real firms and places you know of; check that no text comes from anywhere.

## On a phone

Nothing.

## Risks

- **Most likely to go wrong:** time. It looks like a small task and is weeks for a careful person.
- Exists because of F-69. If writers, readers and builders are models of one family, "blind" is half true (F-68).

## Least sure of

Whether anybody will give the hours. Nobody has promised them, and the numbers above are guesses.
