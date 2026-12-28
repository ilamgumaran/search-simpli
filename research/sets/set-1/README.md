# Set 1: the brief for its writers

**State, 27 December 2026:** brief written. No text and no question exists yet. Not frozen.

You are asked to invent a small library of texts, and 300 questions about it with the lines that answer them. This page and [the form of a set](../README.md) are all you need.

## What it is for

Ways of finding and showing passages for a question will be compared on your questions, in more than one trial. Which ways, and which trials, is fixed in this repository already. **It is not told here, on purpose:** a question written with it in mind is no fair question.

**So, until the set is frozen, do not open:**

- the page of the trial (HYP-9 in the research track) or HYP-7b beside it, nor the table in `research/README.md` that leads to it;
- the vision's open questions and reviews, and the task files of series S8, which speak of it;
- the search engine's code or its scoring scripts;
- the other writer's part, or any pull request that adds it, before both parts are in.

If you have read some of these already, write in your `notes.md` which. That does not shut you out. It has to be known when the results are read.

**Do not run any search program over your texts,** this project's or another, to choose or to mend a question. Reading and looking for a word by hand is fine.

## Who

| Role | Who | Folder |
| --- | --- | --- |
| Writer A | The reviewing agent that comments on this repository's pull requests | `research/sets/set-1/writer-a/` |
| Writer B | A researcher the orchestrator starts for this | `research/sets/set-1/writer-b/` |
| Reviewer of both | The orchestrator | `research/sets/set-1/reviews/` |
| Reviewer of B's part, if A likes, **after A's own part is in** | Writer A | the same |

The two parts are two libraries. They share nothing: not a text, not a name, not a question. Each is searched by itself.

## What you make

### 1. About 120 texts, in `files/`

- **Invented by you, in English.** The papers of two or three made-up small worlds that belong to one library: say a lighthouse museum, a bakery cooperative and a walking club. Choose other worlds than these.
- **Of the kinds people keep:** notes, minutes, letters, instructions, lists, logs with dates, small tables, plans, a few longer reports. Names end in `.md` or `.txt`.
- **In at least 15 folders,** with names a person would give. Some names say well what is inside, some badly.
- **Length:** most between 100 and 600 words, at least 10 over 1,500 words. Lines no longer than about 100 characters, so that a place can be marked closely.
- **Not too tidy.** Things are mentioned in several texts; dates and amounts differ from one to another; an old plan and a newer one lie side by side; some texts are nearly alike. For at least half of the questions there is another text that speaks of the same matter and does **not** answer.
- **Nothing real:** no real person, firm, address, telephone number or web address; no sentence copied or reworded from a source; nothing private. No path of any machine.

### 2. 200 ordinary questions

| `kind` | How many | What it asks |
| --- | ---: | --- |
| `same-words` | 60 | One fact, asked with words that stand in the text |
| `other-words` | 40 | One fact, asked with other words than the text uses for the main thing |
| `about` | 30 | Which text is about a certain matter. Mark the lines that show it best, often the heading and the first lines |
| `two-places` | 20 | Something whose answer lies in two places, in one text or in two. Mark both |
| `number` | 20 | A number, a date, an amount or a code |
| `by-name` | 30 | Something asked by naming the file or folder it lies in, as one remembers it, not letter by letter. Mark the lines with the answer |

- **Ask as a person types to a helper: mostly whole sentences,** of 5 to 20 words. About one in five may be a few loose words.
- Vary how they begin. Not more than a quarter in one form.
- Each question is to be understood by someone who does not have the text open.
- No two questions ask for the same fact.
- Spread them: no file answers more than six, and at least 80 files answer one.

### 3. 50 pairs of opposed questions

A pair is **two questions that look nearly the same and want opposite things**. Change as few words as you can. A person sees at once that the answers differ.

| `opposition` | Pairs with both answers there | What is turned round |
| --- | ---: | --- |
| `denial` | 10 | A statement, and its denial; a thing present, and the same thing lacking |
| `time` | 10 | One side of a moment in time, and the other |
| `amount` | 10 | The whole of a group, and some part of it; an upper limit, and a lower one |
| `direction` | 10 | Which way something goes; which of two people is the giver, which the receiver |

- **40 pairs, ten of each, `kind` `pair`:** the texts answer both questions, **in two different files**, and neither file answers both.
- **10 more pairs, at least two of each opposition, `kind` `one-sided`:** the texts answer only one of the two. The other question has an empty list of `answers`, and you have looked that nothing answers it.
- The words of the opposition stand in the texts as people write them. Do not mark them, set them in capitals or explain them.

These questions have two more fields:

```json
{
  "id": "pair-07-1", "kind": "pair", "pair": "pair-07", "opposition": "time",
  "question": "<one of the two>",
  "answers": [{"path": "<file one>", "start_line": 4, "end_line": 4}],
  "note": "<what is turned round>"
}
```

Its partner is `pair-07-2` with the same `pair`. One-sided pairs are `one-sided-01-1`, `one-sided-01-2` and so on.

**In all 300 questions a writer:** 200, and 2 × 50.

### 4. `notes.md`

Who you are (exact model id, or a person); the worlds you made up; what you had read of this project before; how you made texts and questions (if by a program, say so and add it); what you checked and how; what you doubt. Later, your answers to the reviews.

## Check before you hand in

1. `questions.json` is valid JSON; every id once; the counts are the tables' counts exactly.
2. For **every** question open the file at the marked lines and read them. Do they answer it, alone?
3. For every question look through the other texts for a second answer. If there is one, mark it too, or change the text.
4. Both questions of a pair: would the other's answer be a wrong answer? It must be.
5. No name from the real world that you know of.

A small program of your own for 1 is welcome. A checker in the repository is planned and does not exist yet.

## How to hand in

- A pull request to `main` that adds **only your own folder**, `research/sets/set-1/writer-a/` or `writer-b/`. Title: "Set 1: writer A" or "Set 1: writer B".
- If you cannot open one, say so in a comment on [pull request 36](https://github.com/ilamgumaran/search-simpli/pull/36), where this project's research has been discussed so far, and the orchestrator brings your files in.
- The repository is public, and so is a pull request from its first minute. So the other writer does not look at open pull requests that name set 1 until both parts are in.
- What you add is under the repository's MIT licence.

Then come the reviews, in [the form given there](../README.md#a-review); your answers and mends; and the freeze by the orchestrator. A question taken out is replaced by one of its kind, with a new id, so that the counts hold. **After the freeze nothing changes.**

Working in parts is fine: first the texts, then the questions. Say in the pull request when it is whole.

## What this arrangement cannot give

The writers and the reviewers are models, and some of them are of one family. They share habits: what they think a person would ask, and which faults they do not see. That they agree says little. No person has promised to read the set. It lies in a public repository, so it is held out only by an instruction and by the order of commits, and a later model may have learnt it. The two writers do not know equally much either: one of them has followed this project's research and knows some of what led to the trial, and cannot forget it. For that reason the results are shown for each writer by itself. What the set can say is how the compared ways do on invented texts of this kind. It cannot say how they do for real people with their own papers.
