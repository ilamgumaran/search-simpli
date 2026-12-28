# C0. The held-out evidence set

- **Step:** C0 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** yes. No decision is waited for since 27 Dec 2026. **Next task: part 1 alone** ([who does it](#the-next-task))
- **Depends on:** nothing
- **Tools first:** T-04
- **Needs from the maintainer:** [VD-84](../decisions.md#taken) is answered (27 Dec 2026): the held-out questions and answers lie **in the repository**, so that they can be reviewed there. Parts 1 to 4 stand, the salt and the outside file fall, and **the set is held out but not blind:** only an instruction and the order of commits stand between a builder and a held-out case. **Still open, persons:** at least one human reader for the 40 drawn cases
- **Size:** L in hours, no product line. 40 to 80 hours of reading for a person, by the test plan's guess, **for the 240 cases without the kinds added**; those cost more, and how much is not worked out. Nobody has promised the hours
- **Who:** five hands that are not one: writer of the folder, writer of the questions, two readers, tester. None of them builds C1 or C2. The orchestrator gives them out
- **What moves:** nothing. Files, a script and cases
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

The whole evidence phase is to be judged by one question: does a model get more of the facts it needs in the same few thousand bytes? Today's 58 cases cannot say it. They are too few, they lie open in the repository, and one builder wrote both folder and cases. 160 fresh held-out cases can show a gain of about ten points (arithmetic, [data](../test-plan/data.md#d-evid-in-detail)). **This task takes the longest of all, needs no engine work, and C2 cannot be judged without it. So it starts first.**

## What

By [the method](../test-plan/data.md#d-evid-in-detail), in its order.

### The next task

*Part 1 is done (28 December 2026, [S8-T52](../../tasks/S8-T52.md)): [the rules for a case](../../../research/sets/c0-rules-for-a-case.md). The orchestrator reads them before one case is written. With the kinds added there are 444 cases, 148 to tune and 296 held out; by the plan's guess that is 74 to 148 hours.*

**Part 1, and nothing after it:** the rules for a case, one page, then stop. Proposed: one author, Opus 5.6, who may become the writer of the folder and none of the other four hands; the orchestrator reads the page. It settles besides, for the [kinds added](#the-kinds-added): how many cases each gets, by arithmetic; and for a question with no answer whose every word is there, whether another form of a word counts whole or half, and whether a word in the path counts. It writes no case.

**Part 1. The rules for a case, then stop.** One page: what a fact is; how its lines are marked; when two files hold the same fact; what "nothing answers" means, by [its two sorts](../test-plan/data.md#a-case-without-an-answer). Ten made examples, two of them hard. The orchestrator reads it before one case is written.

**Part 2. The folder.** A tracked script writes 200 to 300 invented files of a kind that neither D-J2 (a household and a school) nor D-LOCAL (a boat club) has: long files, tables, logs, near doubles, out-of-date versions, some in Tamil, some that cannot be read, some hidden.

**Part 3. The questions.** Another hand, who has read the files and not the engine's code, writes 270, in these shares: 30 % facts in several files; 15 % several facts in one long file; 15 % one fact in the file's words; 10 % one fact in other words; 10 % two files that disagree by date; 10 % rows of a table or log; 10 % nothing answers, half of each sort. At least a tenth of each kind in Tamil.

### The kinds added

*Added on 27 December 2026: [VQ-385](../open-questions.md#answered), (b). The set is widened **once**, before its first case is written.* These come **on top of** the 270 written and the 160 held out. They replace none of them, and C2 is judged on the 160 as before.

| Kind added | For which open question | What a case or a file must have | How many |
| --- | --- | --- | --- |
| **An answer that lies over neighbouring pieces** of one file | Do the neighbours of the first result or two help? ([S6-T82](../../tasks/S6-T82.md)) | The facts stand in lines so far apart that no one passage holds them, and next to each other. The writer marks lines; a script says afterwards over how many passages they lie. Counted as a kind of its own | **48** held out, 24 to tune |
| **An answer in a long passage** | Is trimming a passage worth it? ([S6-T82](../../tasks/S6-T82.md) had passages of 138 bytes in the middle, too short to tell) | *Files* with long paragraphs, near the largest passage the cutter makes, and the answer in a line or two of them | **48** held out, 24 to tune |
| **No answer, though every word of the question is in the folder** | Can an answer say that its evidence is weak? ([S6-T83](../../tasks/S6-T83.md)) | As the second sort of [a case without an answer](../test-plan/data.md#a-case-without-an-answer). Both readers look at every one | **40** held out, 20 to tune, beside the 8 that the 160 hold. In 16 of the 40, and 8 of the 20, one of several facts is there and one is missing |

Choosing passages by the facts they hold (the fifteenth comment) needs no kind of its own. The readers' marks give it only a ceiling.

**What the set cannot serve:** small words beyond harm on opposed pairs (they have [a trial of their own](../research-track/hyp-9-how-words-weigh.md)); word endings ([VQ-383](../open-questions.md)).

### The trials that will use the set

The set is used up after two counted runs at most. So **each trial that will use it is written down, with its variants, its settings and its marks, before the freeze.** One that is not on this list at the freeze does not use the set.

| Trial | Where it is written down today |
| --- | --- |
| The evidence pack against ten passages cut to the same bytes | [C2](C2-evidence-pack.md), VT-QUAL-06 |
| Right silence, from the packs of C2's counted run | [C3](C3-several-questions-all-doors.md), VT-QUAL-07 |
| The neighbours of the first result, and of the first two | **Nowhere yet** |
| Trimming, on long passages | **Nowhere yet** |
| A sign that evidence is weak | **Nowhere yet** |
| The reader's ceiling: does a small model answer better from the marked lines than from today's first passages? One run of its own, once | [HYP-10](../research-track/hyp-10-the-readers-ceiling.md), registered 27 Dec 2026. *Writers of questions do not open it* |
| Choosing by the facts held, as a ceiling | **Nowhere yet;** wanted only if someone asks for it |

To stand in this table adopts nothing. It is not settled how several trials share two runs: the keeper gives one comparison for an attempt ([VQ-322](../open-questions.md)). That is decided before the freeze too.

### The parts after the questions

**Part 4. The readers.** 40 cases drawn by digest; two readers who are neither writer mark the lines without seeing the answers. **38 of 40 agree: passed. 34 to 37: the rules that let the others differ are mended, all cases they touch are judged again, and 40 new ones are drawn, once. 33 or fewer, or fewer than 38 the second time: part 1 again.** A case both call unclear goes out. Both readers read every case without an answer. 240 remain: 80 to tune and 160 held out, split by digest within each kind.

**Part 5. Is it neither too easy nor too hard?** Ten passages cut to the budget, today's way, over the **tuning half only**. Between one and nine in ten must be complete, over the seven kinds of part 3; the kinds added are read beside it and are no gate. Also read here: how many tuning cases differ between two ways, and from it whether 160 is enough. **Stop.**

**Part 6. The freeze.** In one commit in the repository: folder, all cases with their answers, the split, and a SHA-256 for each held-out case. Before that commit: every trial of the table above is written down, and T-04's tool is changed to the answer of VD-84. As built it refuses a place inside the repository and wants salts; that change is a small task of its own and is not filed. Whoever builds what the set will judge is told not to open the held-out half, and commits what is to be judged without having done so.

## Not in this task

Any change of the engine. Any look at how the pack (C2) does. D-PARA and D-MISS.

## Acceptance

1. VT-QUAL-05: 240 cases of the seven kinds, 80 and 160, and the kinds added beside them in the numbers part 1 fixed; each kind's share the same in both halves within two cases; every expected line stands in its file at the lines named; no question and no answer text stands in both halves.
2. Two readers agree on at least **38 of the 40** drawn cases, or of the 40 of the second and last draw; at least one of the two is a person *(nobody is named yet; open)*. The Report has the numbers of each round and what the rest differed in. For each case without an answer of the first sort a script shows that the deciding word stands in no file the asker may see.
3. Today's way completes between one and nine in ten of the tuning cases, by `scripts/local_context_score.py`'s rule.
4. The script writes the same folder, byte for byte, twice and on two machines.
5. A search of the repository, its history on this branch included, finds no **outcome** of a held-out case. *(Until 27 Dec 2026 this asked the same of questions and answers; by VD-84 they lie there.)* The commit of the freeze is older than every commit that names a figure from the held-out half, and each trial of the table was written down in an older commit than the freeze.
6. Each check has caught a fault planted in it: a line number one off; a case in both halves; a case changed after the freeze.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-QUAL-05 | quality | D-EVID |

**Tools needed first:** TB-04 ([T-04](T-04-held-out-keeper.md)): its `split` in part 4; at the freeze its digests and counts, once it is changed as part 6 says.

## Stop and ask

- 33 or fewer of 40 agree, or fewer than 38 in the second draw.
- Under one or over nine in ten of the tuning cases complete.
- A hand is missing: two of the five roles would fall to one agent or person.
- A builder of what the set judges opened a held-out case before his work was committed, or an **outcome** of one stood in a commit, a log or a message. The case goes out, and the orchestrator is told. That the *questions* stand in a commit is VD-84's answer and no fault.
- A trial wants to use the set and was not written down before the freeze.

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
- Exists because of F-69. If writers, readers and builders are models of one family, "blind" is half true (F-68). **Since the questions lie open, it is less than that:** the set is held out by an instruction and by the order of commits, and by nothing else.

## Least sure of

Whether anybody will give the hours, now for more cases than before. Nobody has promised them, and the numbers above are guesses.
