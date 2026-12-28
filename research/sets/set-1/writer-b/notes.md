# Notes of writer B

**State: this part is whole** (27 December 2026). No review has been answered yet.

## Who I am

A model, exact id `claude-opus-5-6`, working as an agent that another agent had set this job. One model
wrote the texts, wrote the questions, marked the lines and checked them. No person has read any of it.

## The worlds

One library: the shared papers of the Ropehouse, an old building in the village of Quillmere on the river
Thrush. Three groups use it:

1. the Quillmere Ferry Trust, with a hand-wound cable ferry, the Patience;
2. the Tin Thimble Puppet Theatre, a small touring company;
3. the Hobbin Orchard and the Quillmere Seed Library.

All of it is made up, and so are the people. I did not look any name up outside, since I was to open no web
page. I know of no real place or person meant by them, but short names may well exist somewhere.

## What I had read of the project before

- For the job I opened two files: the brief of the set, and the form of a set. I followed none of their
  links and opened no repository, no web page and no part of the other writer.
- **But my session was not blank.** Notes of the project's owner are loaded into every session by
  themselves, and they stood in front of me before I began. They are short lines about a search engine and
  its research. Among other things they speak of: trials with numbers of their own, some with their
  results; leaving out function words, and that this can make two opposite questions the same; a method
  that can take a denial for a statement; packing evidence and adding a result's neighbours; ending a
  list where relevance falls off; a small model of meaning as a yardstick. So I knew in outline what this project tries.
  I did not see the page of the trial this set is for, any code, or the vision's open questions themselves.
- I did not write a question with any of that in mind, and the opposed pairs are asked for by the brief.
  I cannot prove that it had no influence. Whoever reads the results should know it.

## How it was made

- **Texts:** 128, each written by hand, none by a program. A few were made longer or had their lines
  broken anew, all before the first question. After that I changed single lines in a few texts to take away
  a second answer. No text has changed since the last build.
- **Questions:** written by hand in two lists, `tools/list-of-ordinary-questions.txt` and
  `tools/list-of-pairs.txt`. In a list a place is a file and the exact words with which its first line can be
  told.
- **Programs**, all in `tools/`:
  - `count_texts.py` counts words and lines.
  - `build_questions.py` turns the lists into `questions.json`. It takes the exact words given for a place,
    which must occur on exactly one line of the named file, and puts in the line's number. It compares no question
    with any text.
  - `check_questions.py` checks the form and prints each question beside its marked lines.
  - `plan.md` is the plan I wrote the texts from. It gives away where things were planted.
- No search program was run over the texts, neither the project's nor another. Words were looked for
  with a plain `grep`, one or several words at a time.

## Counts

| What | Number |
| --- | ---: |
| Texts | 128, in 24 folders |
| Words in all | 37,482 |
| Texts over 1,500 words | 11 (one more has 1,205; the other 116 have 100 to 600) |
| Questions | 300 |
| `same-words`, `other-words`, `about` | 60, 40, 30 |
| `two-places`, `number`, `by-name` | 20, 20, 30 |
| `pair` | 80 questions, ten pairs of each opposition |
| `one-sided` | 20 questions: 3 pairs denial, 3 time, 2 amount, 2 direction |
| Files that answer at least one question | 128 |
| Most questions on one file | 6 |
| Most common beginning | "What", 65 of 300 |
| Loose words and no sentence | 37 of 300, all among the 200 that are no pairs |

## What I checked, and how

1. **Form:** the checker reports no fault. It checks valid JSON, ids, counts, paths, line numbers, five lines a
   place at most, no empty line at the end of a place, six questions a file at most, 5 to 20 words.
2. **Marked lines read again:** all 300 questions were printed beside their lines and read (for the ten
   questions with an empty list there are no lines). 15 were then changed, and I read those 15 again.
   Last of all the date was made exact in the two questions of one-sided-02; their lines stayed as they were.
3. **A second answer elsewhere: not done with equal care for all.** I wrote every text and marked what I
   knew of. By `grep` I looked for the words of perhaps fifty facts, first of all those of the ten one-sided
   pairs. I did not go through all 128 texts anew for each of the 300 questions.
4. **Pairs:** for all 50 I read both sides together. In the 40 full pairs the other side's answer is wrong, and
   the two answers lie in different files.
5. **Names:** none that I know from the real world. No address, telephone number or web address.

## What I doubt

- **Missed second answers** are the most likely fault, for the reason under 3. The `about` questions and the
  long texts are where I would look first.
- **The pairs are somewhat uniform.** Many are two short sheets of the same build, and the sheet's first
  sentence often uses nearly the words of the question. That makes the right file and its opposite
  differ in little but the opposing word, but it is tidier than real papers are.
- **Lists under a heading:** in many pairs the marked lines are the points of a list, and what the list is about stands a
  line or more above. Where it fitted into five lines I marked the heading too, elsewhere not.
  A marked place then answers only together with its heading.
- **Upper and lower limits** in the pairs sometimes come from two rules and not one: the fewest passengers
  (pair-21-2) is a rule for crossings out of hours.
- **one-sided-01-2** asks for machines with a guard. The report says that the bandsaw once had one, hanging on the wall. I
  hold that this does not answer, since it was not on the machine.
- **one-sided-02-2** asks which hive had a queen on 21 April 2024. Hive 3 got one a week later, and in February all
  three were alive. I hold that neither says it for that day.
- **other-words-21:** a line of the table in the orchard plan of 2024 is a weak second answer, not marked.
- **Two questions on one place:** four places are marked for two questions each. The questions ask different things.
- **Line length:** a good many lines have 101 to 112 characters, three have more, the longest 115.
- That at least half of the questions have another text on the same matter which does not answer is my
  estimate. I did not count it.
- The tone is one writer's, dry and a little playful in every group. Real papers of many hands differ more.
