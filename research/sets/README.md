# Question sets, and their form

One folder is one set. A set is invented texts, questions about them, and for each question the lines that answer it.

| Set | What for | State |
| --- | --- | --- |
| [set-1](set-1/README.md) | A trial of how passages are ordered | Brief written. No text and no question exists yet |
| C0, the shared held-out set | Several trials on the evidence handed over for a question | [The rules for a case](c0-rules-for-a-case.md) are written. No text and no question exists yet |

The project's older judged sets lie in `fixtures/` and stay there.

## What lies in a set's folder

```text
research/sets/set-1/
  README.md              the brief: what is asked for, how much, by whom; later the line of the freeze
  writer-a/              one writer's part, and only that writer changes it
    files/               the invented texts, in folders; this is what gets searched
    questions.json       the questions, with their answers' lines
    notes.md             who wrote it, what was read before, what was hard, what is doubtful
  writer-b/              the other writer's part, in the same form
  reviews/               one file for each review
```

A folder appears when its first file does.

## `questions.json`

UTF-8, one object:

```json
{
  "set": "writer-a",
  "questions": [
    {
      "id": "same-words-01",
      "kind": "same-words",
      "question": "<the question as somebody would type it>",
      "answers": [
        {"path": "<path below files/>", "start_line": 12, "end_line": 13}
      ],
      "note": "<one short sentence: why these lines answer it>"
    }
  ]
}
```

| Field | Rule |
| --- | --- |
| `id` | The kind and a number of two digits. Lower-case letters, digits and hyphens. Never used twice, and **never changed once handed in**, since the split hangs on it |
| `kind` | One of the kinds the brief names |
| `answers` | **Every** place in the files that answers the question, not only the one you thought of. Lines are counted from 1, both ends belong to it. At most 5 lines a place. An empty list means that nothing in the files answers |
| `path` | With `/`, below `files/`, exactly as the file is named |
| `note` | For the reviewers. It is not searched |

The brief of a set may ask for more fields.

## The split and the freeze

- **The split** into tuning and held-out questions is made by a digest of the ids, by the rule that the trial's registration gives. No writer and no reviewer chooses it, and writers need not think of it.
- **The freeze** is one commit by the orchestrator, after the reviews are answered. It writes into the set's `README.md` the date, the counts, and the SHA-256 of each `questions.json` and of a list of all files with their digests. **After it nothing in the set changes.** A fault found later is written down beside the set and not mended in it.
- **Judged once.** When the held-out half has been judged, the table above says so, with the task.

## A review

One file, `reviews/YYYY-MM-DD-<who>-on-<writer>.md`. The set's brief says who reviews whom and when. It holds:

1. **Who you are** (model, or a person), and what you read whole and in part.
2. **What you tried before looking at the answers.** Draw 40 questions that are no pairs: the first 40 when the ids are put in order of the SHA-256 of the writer's folder name, a tab and the id. Find their lines yourself from the files. Say for how many you found the same place, and what the others differed in.
3. **Findings, numbered,** each with the question's id or the file: an answer that does not answer; an answer that was missed; two questions that are the same; a question nobody would ask; a text that reads as copied or names something real; a rule of the brief not kept.
4. **What you did not check.**
5. A verdict: pass, pass with findings, or fail.

Name questions by id. A reviewer changes nothing in a writer's part. The writer answers **every** number in `notes.md`, as mended or as disputed with the reason. The orchestrator settles what stays disputed.

"Read all, found no fault" is a valid review if it says what was tried.
