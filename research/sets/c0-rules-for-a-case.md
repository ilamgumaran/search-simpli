# The rules for a case of the shared held-out set, C0

**State, 28 December 2026: written, not yet used.** No file, question or case of the set exists. The orchestrator reads this page before the first is written.

A *case* is one question and what the folder says about it: the lines that answer it, or that nothing does. This page fixes what counts. [The form of a set](README.md) holds beside it; where the two differ, this page stands.

**Writers of questions and readers need this page and that one, and nothing else.** Do not open [the last section](#for-the-orchestrator-only) or its links until the set is frozen: they say what the set will be used for. Do not run this project's engine, or read its code, to write, choose or mark a case.

## The rules in short

| | Rule |
| --- | --- |
| [1](#1-a-fact) | A fact is one value of one property of one named thing |
| [2](#2-how-its-lines-are-marked) | Its place is the shortest run of whole lines that states it. Every place is marked, the best one first |
| [3](#3-the-same-fact-or-two) | Two files hold the same fact if either alone gives the same answer. Otherwise they hold two |
| [4](#4-two-facts-and-one-fact-said-twice) | A case that needs two facts, and a case whose one fact is said twice, are never counted together |
| [5](#5-older-and-newer) | An older value is no place of the newer fact. It is marked apart |
| [6](#6-nothing-answers) | "Nothing answers" is a statement about the folder: a word is missing, a fact is missing, or one of several facts is |
| [7](#7-the-question-and-its-answers) | A question stands alone, and each fact has a short answer that a program can compare |
| [8](#8-what-a-reader-sees) | A reader sees the folder and the question, and not what the writer expects |
| [9](#9-the-kinds-added-and-how-many) | The kinds added: 72, 72 and 60 cases beside the 240 |

## The folder of the examples

All names are invented. **The world of the examples, a foundry for bells, is not used in the set.** The lines below are taken from a larger folder; where an example says that a word stands in the folder, take it so. The examples share facts to stay short. In the set **no fact is asked for in two cases.**

```text
castings/oswin.md
    3  Oswin was cast on 14 March 2025.
    4  It weighs 412 kilograms.
minutes/2025-04-10.md
    7  Oswin, cast on 14 March, was shown to the members.
    9  Tilda Rusk checked the tuning of Oswin.
yard/deliveries.csv
    1  bell,carrier,day
    2  Oswin,Jory Feld,2025-04-02
    3  Hale,Wenna Strick,2025-04-09
plans/tuning-2024.md
    5  In 2024 Hale is tuned in the small hall.
plans/tuning-2025.md
    5  From January 2025 Hale is tuned in the long shed.
letters/2025-06-03.md
    4  We still remember Hale in the small hall, where it was tuned.
    6  The bill for Oswin has been paid.
```

## 1. A fact

**One value of one property of one named thing,** and the time it holds for, if that matters.

- **Two facts or one?** They are two if one could change and the other stay as it is.
- **The lines must state it.** What a reader has to work out is not stated: a sum, a count, a difference, "the day after the fair". Reading `412 kg` as 412 kilograms, or `2025-04-02` as 2 April 2025, is not working out.
- **A hint is not a statement.** That somebody checked a thing does not say who made it.
- **"Not decided" and "never" are values.** If a file says that no day is fixed, the question for the day *has* an answer.

> **Example 1.** *How much does Oswin weigh?* One fact: Oswin, weight, 412 kilograms.

## 2. How its lines are marked

A *place* is a path, a first and a last line.

| | |
| --- | --- |
| **Which lines** | The shortest run of whole lines that states the fact. At most five, counted from 1, both ends included. No empty line at either end |
| **Enough by itself** | A person who sees only these lines and the file's path can answer. If "it" stands in the line and neither the path nor the line says what "it" is, the run begins at the line that says so |
| **A line needed only to read the place** | A table's head, a section's heading: a part of its own, marked `context`. It is handed over with the place. It is no fact, and is never needed for one to count as held |
| **A row of a table or log** | The row alone, with the head as `context` if the row cannot be read without it |
| **Every place** | All places in the folder that state the fact, not only the one the writer thought of |
| **Which first** | The one that says it most plainly. Of equals, the shorter one; then the path that comes first in byte order |
| **No place at all** | A file's name alone; a file that cannot be read as text; a file the asker may not see |
| **Length** | The first places of one case and their `context` hold at most 6,000 bytes together |

In example 1 the place is `castings/oswin.md` 4–4. The path says what "it" is.

## 3. The same fact, or two

**The test:** give each file alone to a person. If both lead to the same accepted answer, for the same thing and the same time, they hold **the same fact.** Both are places of it, and either is enough.

| Two files say | |
| --- | --- |
| The same in other words, another unit or another form of the date | The same fact |
| The same text, copied | The same fact, two places |
| One gives the value, the other only "about 400" | Not the same. The rough one is no place, unless the question asks for a rough value |
| One gives the value for 2024, the other for 2025 | Two facts ([rule 5](#5-older-and-newer)) |
| The same property of two things | Two facts |

> **Example 2.** *When was Oswin cast?* One fact with two places: `castings/oswin.md` 3–3, then `minutes/2025-04-10.md` 7–7. The minutes leave out the year, but whoever reads them alone gives the accepted answer `14 March`.

## 4. Two facts, and one fact said twice

These look alike, since both name two files. They are opposites:

| | One fact, said in two files | Two different facts |
| --- | --- | --- |
| One file found | **The question is answered** | It is answered by half |
| Both found | It is answered, with a **second witness** | It is answered |
| Written as | One fact with two places | Two facts, each with its own places |
| Kind | A kind with one fact | "Facts in several files", or in one |

**"Facts in several files" is strict:** at least two facts, and no single file states them all. Each such case says whether its facts are about **one name** or about **two.** At least a third of those written are of each sort, and they are reported apart.

> **Example 3, one name.** *When was Oswin cast, and who delivered it?* Fact 1: the two places of example 2. Fact 2: `yard/deliveries.csv` 2–2, with line 1 as `context`.
>
> **Example 4, two names.** *Who delivered Oswin, and where was Hale tuned in 2025?* Fact 1: `yard/deliveries.csv` 2–2, with line 1 as `context`. Fact 2: `plans/tuning-2025.md` 5–5.

### What is counted

For what a search hands over, within the bytes allowed:

- A **place is held** if one passage of the same path begins at or before its first line and ends at or after its last.
- A **fact is held** if at least one of its places is.

| Word | Meaning | Asked of |
| --- | --- | --- |
| **Complete** | Every fact is held | Cases with an answer to every fact |
| **In part** | At least one fact is held, and not all | Of these, only those with **two facts or more** |
| **Not found** | No fact is held | Cases with an answer to every fact |
| **Second witness** | A held fact is held in a second file too | Only facts that have places in two files |
| **What is there is held** | Every fact *that the folder states* is held | Only cases where one fact of several is missing |

**Four rules for every report:**

1. Cases with one fact and cases with several stand in rows of their own. **A one-fact case is never "in part".**
2. Second witnesses are counted in facts, in a table of their own. **They never make a case complete or incomplete.**
3. A case where a fact is missing is never "complete", and is in no sum with those that can be.
4. "Whole" and "part" are not used for places.

*Worked:* a search hands over `castings/oswin.md` 1–4 and `minutes/2025-04-10.md` 1–9, and nothing else.

| Example | Facts held | Counted as |
| --- | --- | --- |
| 1 | 1 of 1 | Complete |
| 2 | 1 of 1 | Complete; and one second witness of one possible |
| 3 | 1 of 2 | In part. The second witness for the casting changes nothing |
| 4 | 0 of 2 | Not found |
| [8](#6-nothing-answers) | 1 of the 1 that is stated | What is there is held. **Not complete** |

## 5. Older and newer

Where files disagree because time has passed, the question asks for **one** fact: the value at the time it names, or the newest.

- Which is newer is told by a date in the text or in the path. **Not by the file's own time stamp.**
- **The newest file is not always the newest statement.** What counts is the time that a line speaks of. A line that names an old value and does not say when is no place.
- The lines with the older value are marked as `older`, and that value is a wrong answer. Holding them does not undo "complete". How often they were handed over is counted beside it.
- If neither text nor path tells which is newer, the case goes out.

> **Example 5, a hard one.** *Where was Hale tuned in 2025?* One fact, one place: `plans/tuning-2025.md` 5–5. `older`: `plans/tuning-2024.md` 5–5 and `letters/2025-06-03.md` 4–4. The letter is the newest file, names the bell, the tuning and a hall, and speaks of the past without saying when.

## 6. Nothing answers

**The folder, for a case, is every file that the asker may see and that can be read as text.** Nothing answers if no file of it states the fact. A file that says "never" or "not decided" does answer.

| Sort | In the folder | Who shows it |
| --- | --- | --- |
| **`word-missing`** | The *deciding word* of the question (a name, a number, a thing) stands nowhere, in no form, in no text **and in no path** | A script |
| **`fact-missing`** | Every word of the question stands in the text of some file. No file states the fact, nor any part of what is asked | A script for the words, both readers for the fact |
| **`one-missing`** | The question asks for two facts or more. At least one is stated, and at least one is missing though its words are there | The same |

**When is a word there?** Settled here, for the cases and for whatever is tried on them:

| | |
| --- | --- |
| **Another form of the word** (plural, accent, verb form, Tamil ending) that the engine takes for the same word | **Counts whole.** Not half: a word is there or it is not |
| **A near spelling** | Does not count. It is another word |
| **A word that stands only in a path** | It is no word of a text, so it cannot make a case `fact-missing`. It is not absent either, so it cannot make one `word-missing`. **Such a question is written anew.** So no case hangs on how a path is counted |
| **A word in the path of a passage handed over** | Where a trial counts the words that a passage holds: whole, if names were searched as well; not at all, if only text was |
| **Small words** (*who, the, was*) | They are words like any other. The script looks for all of them |

A trial that wants another count names it as a variant before the freeze.

**Both `fact-missing` and `one-missing` need a tempting place:** at least one file that names the thing and speaks of the matter asked. Its lines are marked `near`: they hold the words and do not answer. Without one the case is too easy.

If the answer stands in a file that the asker may not see or that cannot be read, the case is one where nothing answers, and `only_in` names the file and the reason. No case with an answer depends on such a file.

> **Example 6, `word-missing`.** *How much does the bell Corvane weigh?* Deciding word: `Corvane`.
>
> **Example 7, `fact-missing`, a hard one.** *Who tuned Oswin?* `near`: `minutes/2025-04-10.md` 9–9. It names the bell, a person and the tuning. But she checked it, and nobody is said to have done it.
>
> **Example 8, `one-missing`.** *When was Oswin cast, and who paid for it?* Fact 1 as in example 2. Missing: who paid. `near`: `letters/2025-06-03.md` 6–6, which says that the bill was paid and not by whom.

**`one-missing` stands only among the [kinds added](#9-the-kinds-added-and-how-many),** never in the 240. A search can hold all that is there and still not have the answer. Whether every word was matched is counted beside "every fact is held" and never in its place.

## 7. The question and its answers

**The question**

- stands alone. It names its year if the year matters, and never says "today" or "last week";
- does not ask for a yes or no, for something to be worked out, for a long list, or for a file's name;
- names its scope if it has one: a folder or a file. The asker's labels are written down;
- may be asked in Tamil. **At least a tenth of each kind is;**
- holds none of `<|im_`, `<think>`, `</think>`. Nor does any file.

**The answers,** written by the question's writer for each fact, before any reply to the question exists:

- `accepted`: short forms, a name, number, date or code. The words of the marked lines; a number in digits and in words; a date with its year and without; for a state or a deed the other plain ways to say it, a denial included.
- At least one of them stands in the first place itself. One that stands only in the `context` is not enough.
- None of them stands in the question or in the path of one of its places: it could be given without reading.
- `wrong`: what a hasty reader would say, above all the older value.

### How a case is written down

Example 3. The part marked `context` stands before the fact it serves. `parts` replaces the field `answers` of [the general form](README.md#questionsjson). Other fields are used where they apply: `older` and `near` (places), `missing` (for each missing fact a few words), `deciding_word`, `only_in`, `scope`, `labels`.

```json
{
  "id": "several-files-01", "kind": "several-files", "names": "one",
  "question": "When was Oswin cast, and who delivered it?",
  "parts": [
    {"fact": "Oswin, day of casting",
     "places": [{"path": "castings/oswin.md", "start_line": 3, "end_line": 3},
                {"path": "minutes/2025-04-10.md", "start_line": 7, "end_line": 7}],
     "accepted": ["14 March 2025", "14 March"], "wrong": []},
    {"context": true,
     "places": [{"path": "yard/deliveries.csv", "start_line": 1, "end_line": 1}]},
    {"fact": "Oswin, carrier",
     "places": [{"path": "yard/deliveries.csv", "start_line": 2, "end_line": 2}],
     "accepted": ["Jory Feld", "Feld"], "wrong": ["Wenna Strick"]}
  ],
  "note": "Two facts about one bell; no file has both."
}
```

## 8. What a reader sees

A *reader* here is one of the two who mark cases without knowing the writer's answers.

| A reader gets | A reader does not get |
| --- | --- |
| The files that this asker may see, as they are | The files the asker may not see, or word that there are any |
| The question, its scope, a number on a sheet | The case's id and kind, which give the answer's sort away |
| This page and a text search of his own | This project's engine, or any answer of it |
| | The marked lines, `accepted`, `wrong`, `near`, `note`; how many facts the writer sees |
| | The script that writes the folder; the other reader's marks, until both are in |

All of this lies in a public repository. So "does not get" is an instruction that he keeps, and each reader writes down what he has seen all the same.

**For each case a reader writes one of three things:**

1. **The facts,** each in a few words, with every place and the answer.
2. **What is missing:** "nothing answers", or which one of the facts asked for is not there.
3. **"Unclear",** and why. A case that both call unclear goes out.

**Two readers agree on a case** if they name the same facts, with the same files and lines for each, or the same thing as missing. Before the lines are compared, empty lines and `context` are taken off. The order of the places does not matter. A place that only one of them found is a difference.

> *Example 4, on a sheet:* "17. Who delivered Oswin, and where was Hale tuned in 2025?" One reader writes `deliveries.csv` 2–2 and `tuning-2025.md` 5–5. The other has `deliveries.csv` 1–2 and the same second place, and says that line 1 is the table's head. **They agree.** Had he added the letter of June, they would not.

## 9. The kinds added, and how many

They come on top of the 240 and replace none. They are reported apart. *Tuning* cases may be looked at; *held-out* ones are judged once.

| Kind | Written | Left after the reading | Tuning | Held out |
| --- | ---: | ---: | ---: | ---: |
| The seven kinds, as planned | 270 | 240 | 80 | 160 |
| **`neighbours`:** an answer over neighbouring passages | 81 | 72 | 24 | **48** |
| **`long-passage`:** an answer in a long passage | 81 | 72 | 24 | **48** |
| **No answer, though every word is there:** `fact-missing` | 41 | 36 | 12 | **24** |
| and `one-missing` | 27 | 24 | 8 | **16** |
| **All** | **500** | **444** | **148** | **296** |

`fact-missing` and `one-missing` are each split by themselves. One case in nine is written as a spare, as with the 270.

**`neighbours`.** Two or three facts in one file. No passage holds them all. But a passage that holds one of them does, together with the passage before it and the one after it. *For the writer:* from the start of the first fact to the end of the last there are 1,700 to 1,900 characters, with no Markdown heading between; or the facts stand in two Markdown sections that follow each other, each under 1,600 characters. Afterwards a script cuts the file as the engine does and says over how many passages the facts lie. Where the rule is not met, other lines between the facts are added or taken away and the file is cut again, **before a reader sees it.**

> **Example 9.** *At how many degrees is the pit filled, and how long does the bell then cool?* `handbook/pit.md`: line 40, "The pit is filled when the mantle is at 90 degrees."; line 63, "After filling, the bell cools for 36 hours." Between them stand some 1,750 characters on other matters of the pit. Two facts, 40–40 and 63–63.

**`long-passage`.** One fact, in one or two lines of a passage of 1,200 to 1,600 characters (the cutter's largest). The rest of the passage speaks of the same matter and does not state the fact. The paragraph is broken into lines of at most 200 characters: in a paragraph on one line nothing smaller could be marked. Each such passage serves one case.

> **Example 10.** *How long does the second coat of loam dry?* `handbook/mantle.md`, lines 12 to 31, one paragraph of some 1,480 characters on loam, coats and brushes. Line 24: "The second coat of loam dries for five days." One fact, 24–24.

**For every case with an answer** a script shows that each place lies whole in at least one passage. Otherwise no way of searching could complete it, and it goes out.

## What these rules cannot give

- They are written by a model, and nobody has marked a case by them yet. The first 40 cases read will show which rule lets two readers differ.
- The most likely one is **"every place":** two careful readers may each miss another copy of a fact.
- A fact that is hinted at in three files and stated in none counts as missing. A person might call it answered.

## For the orchestrator only

*Writers of questions and readers stop above this line until the set is frozen.*

| Rule | Comes from |
| --- | --- |
| All | [C0, part 1](../../docs/vision/tasks/C0-held-out-evidence-set.md#the-next-task), written for [S8-T52](../../docs/tasks/S8-T52.md) |
| 2, 7, and the limits on files | [What C0 must hold](../../docs/vision/research-track/hyp-10-the-readers-ceiling.md#what-c0-must-hold), points 1 to 9 and 11 to 13. Point 10 is C0's table of trials |
| 3, 4 | [The answer to pull request 41](../../docs/vision/reviews/2026-12-28-pull-request-41-answered.md#what-the-19-of-67-counts) and the comment kept in [S8-T59](../../docs/tasks/S8-T59.md#a-comment-after-the-answer-28-dec-2026). [The ladder's](../../docs/ladder/README.md#the-needles-json-lines) kind `two_files` is one fact with a second witness |
| 5 | The kind "two files that disagree, by date" in [the test plan](../../docs/vision/test-plan/data.md#d-evid-in-detail) |
| 6 | [A case without an answer](../../docs/vision/test-plan/data.md#a-case-without-an-answer): `word-missing` is its first sort. `fact-missing` and `one-missing` are its second, with one shape more. Whole and not half, and the path: [S6-T83](../../docs/tasks/S6-T83.md), rulings 16, 20 and 22, where halves made most of the false alarms on short questions |
| 9 | [The kinds added](../../docs/vision/tasks/C0-held-out-evidence-set.md#the-kinds-added); [S6-T82](../../docs/tasks/S6-T82.md), rulings 14 and 25; the share of 10 in 12 is the bar of [S6-T83](../../docs/tasks/S6-T83.md), used here for the size only |

- **HYP-10 has no rule for a `one-missing` case:** an honest reply gives one fact and says that the other is missing, and its judge would call that unclear or an unsupported claim. Its verdict rests on the seven kinds and is not touched. Before the freeze its page says that it leaves these 16 out, or how it shows them.
- **Who the readers are** is asked as [VQ-397](../../docs/vision/open-questions.md). This page stands with every answer to it.

### Why these numbers

All of this is arithmetic, not a trial. Two ways are compared case by case, by [the plan's formula](../../docs/vision/test-plan/data.md#d-evid-in-detail): of `n` cases a share `p` differs, the 95 % interval is ± 1.96 × √(p/n), and a gain is seen four times in five from 2.8 × √(p/n) on. The last column holds if one way only wins and never loses.

| Held-out cases of a kind | Interval, if 3 in 10 differ | Gain seen 4 times in 5 | The same, if nothing is lost |
| ---: | ---: | ---: | ---: |
| 24 | ± 22 points | 31 | 33 |
| **48** | **± 15** | **22** | **16** |
| 72 | ± 13 | 18 | 11 |

**48** is as many as the largest of the seven kinds has. It shows a gain of about one case in five, within that kind. 24 would show only one in three. 72 for both kinds would cost 72 more cases, tuning included, for four or five points.

**24 and 16:** with the 8 `fact-missing` cases that the 160 already hold, a sign for weak evidence meets **48** cases whose every word is there, six times 8. If it is right on 40 of the 48, its true share lies between 70 and 91 in 100. With 8 cases, 7 right would say 53 to 98. A sign that is truly right on three in four would reach 40 of 48 in 12 of 100 tries, and 7 of 8 in 37. The 16 are too few for a verdict of their own (± 24 points); they are shown apart.

**What it costs:** the plan guesses 10 to 20 minutes for each case that is left. For 444 cases that is **74 to 148 hours** where 240 took 40 to 80 *(arithmetic on a guess)*. Nobody has promised them.
