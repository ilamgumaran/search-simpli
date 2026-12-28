# Notes of writer B

**State: this part is whole** (27 December 2026). Review 1 is answered, at the end of this page.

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
| Most questions on one file | 7, on two files (see the answer to finding 2); 6 or fewer on all others |
| Most common beginning | "What", 65 of 300 |
| Loose words and no sentence | 37 of 300, all among the 200 that are no pairs |

## What I checked, and how

1. **Form:** the checker reports one fault, two files with seven questions instead of six at most (see the answer
   to finding 2). It checks valid JSON, ids, counts, paths, line numbers, five lines a
   place at most, no empty line at the end of a place, six questions a file at most, 5 to 20 words.
2. **Marked lines read again:** all 300 questions were printed beside their lines and read (for the ten
   questions with an empty list there are no lines). 15 were then changed, and I read those 15 again.
   Last of all the date was made exact in the two questions of one-sided-02; their lines stayed as they were.
3. **A second answer elsewhere:** before the review this was done for perhaps fifty facts only. After it I read
   all 128 texts whole once more, with the 116 questions of finding 2 in front of me, and looked for the words
   of most of their facts by `grep`. For most `about` questions, and some others, the reading alone was the check.
   After the reading I also went down the list of the other questions with the texts
   fresh in mind. That second pass was quicker: no `grep` for each, and the ten empty sides only thought through.
4. **Pairs:** for all 50 I read both sides together. In the 40 full pairs the other side's answer is wrong, and
   the two answers lie in different files.
5. **Names:** none that I know from the real world. No address, telephone number or web address.

## What I doubt

- **Missed second answers** are still possible, less in the 116 questions gone through for finding 2 than in the
  other 184. It was the same reader each time.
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
- **other-words-21:** a line of the table in the orchard plan of 2024 is a weak second answer. It is
  marked. (An earlier state of these notes said by mistake that it was not.)
- **Two questions on one place:** four places are marked for two questions each. The questions ask different things.
- **Line length:** a good many lines have 101 to 112 characters, three have more, the longest 115.
- That at least half of the questions have another text on the same matter which does not answer is my
  estimate. I did not count it.
- The tone is one writer's, dry and a little playful in every group. Real papers of many hands differ more.

## Answers to the reviews

### Review 1

The verdict was a pass, with two findings to answer. No question's wording, id or note was changed, and no text.

**Finding 1, `by-name-23`: mended.** `ferry/cable-and-winch/cable-report-2023.md`, line 25, is now marked beside the
line of the minutes. It names the same maker as the cheapest, of the same three offers.

**Finding 2, second answers: mended.** I went through **116 questions**: the 30 `about`, the 20 `two-places`, all 30
`by-name`, and the 36 others with a marked place in one of the 11 long texts. For these I read all 128 texts
again and looked for the words of most of the facts by `grep`; the rest, mainly `about`, rest on the reading alone. With finding 1, **eight questions** gained or widened a place:

| Question | New place | Why |
| --- | --- | --- |
| `by-name-23` | `ferry/cable-and-winch/cable-report-2023.md` 25 | finding 1 |
| `about-03` | `ferry/minutes/2023-06-19.md` 7 | names the report and its folder |
| `about-08` | `ferry/crew/crew-handbook.md` 130 | says where the greasing sheet is |
| `two-places-10` | `ferry/minutes/2024-09-16.md` 7-8, was 8 | line 7 speaks of the worn gear too |
| `two-places-14` | `ferry/letters/lights-from-council.md` 5 | "your letter of April" gives the first half |
| `two-places-15` | `ferry/money/grant-sent.md` 174 | "All 6,000" gives the second half |
| `two-places-16` | `orchard/trees/grafting-class-2024.md` 17 | "24 of the 30" gives the first half |
| `other-words-23` | `seeds/catalogue/library-guide.md` 77-78 | not among the 116, seen in the reading |

**What this costs.** `ferry/crew/crew-handbook.md` and `seeds/catalogue/library-guide.md` now answer seven questions
each, and the brief allows six. The checker reports it, and I have not loosened the checker. I held it worse to leave an
answer unmarked than to pass the limit by one. If the limit matters more, the new places of `about-08` and
`other-words-23` are the two to take out again.

**Looked at and not marked:**

- `about-18`: the answer to Mr Hoyle (`ferry/letters/bicycle-reply.md`) shows who wrote, but the question wants his letter.
- `number-16`: `ferry/money/grant-sent.md`, line 13, gives the year 1979 only, and the question asks for the date.
- `other-words-09`: `ferry/minutes/2023-06-19.md`, lines 7-8, tells of the pull to the left but not its cause.
- `other-words-13`: `ropehouse/flood-report.md`, line 156, says that there is a new place for the seeds, not where.
- `two-places-01`: `ferry/money/grant-sent.md`, line 100, has the figure 9,200 as the sum of the money to come in, not
  as the cost.
- `two-places-15`: `ferry/money/accounts-2022-23.md`, line 9, tells what the Fund paid, not what was asked for.

In `two-places` questions a line that gives one half only is marked, as it was before.
