# HYP-10. The reader's ceiling: do the right passages help a small model at all?

> **If you write questions for [C0](../tasks/C0-held-out-evidence-set.md), stop here** until that set is frozen. This page says how answers are compared, and a question written with that in mind is no fair question. Whoever writes C0's *rules for a case* needs only [the list of what the set must hold](#what-c0-must-hold).

**Status: Proposed. A question for research, not a decision to build anything. Registered before any answer of the model on any counted case exists; no counted case has been asked, and none exists yet.** The orchestrator's smoke of two invented questions, before this page, used no case of any set and none of this page's prompts. *Since then (27 December 2026):* the harness's first try was run on the 37 used cases, as this page plans; it proves nothing. After it, six rules of the judge were mended: **read [Six mends, 27 December 2026](#six-mends-27-december-2026) beside every rule below; where the two differ, that section stands.** *On 28 December 2026, before any counted case, the model was changed:* see [The reader's model changed](#the-readers-model-changed-28-december-2026). Written 27 December 2026 for [S8-T54](../../tasks/S8-T54.md) by Claude Opus 5.6. It registers item AG-1 of [the research agenda](../../../research/agenda.md#ag-1-the-readers-ceiling). The maintainer chose the size of the model.

Every rule, count and mark is the author's choice *(proposal)* unless [the table of choices](#the-choices-and-why) says whose it is. *(arithmetic)* was worked out, not measured. A *forecast* names its rule. All examples are invented.

## The sentence a run can refute

> *On the judging half of the held-out set C0, the small model named below answers correctly and with support at least 10 points more often when it is handed the right passages than when it is handed today's first passages cut at 6,000 bytes.*

**Rejected when** the difference is under 10 points. Then no way of choosing passages can be expected to show a gain of that size on that set with that reader. The trials of packing, neighbours and trimming rest for that reader, until a better reader or a harder set is named.

**Why it might be true:** the engine's first passages often miss a needed fact. On a used set, 29 of 38 cases were complete within 6,000 bytes ([local-context score](../../local-context-score.md), the cases with an answer among the 44 it scores as tuning, nearest request). C0 is to be harder. **Why it might be false:** small models are said to be poor readers even of the right passage ([agenda, part 4](../../../research/agenda.md#4-where-present-research-does-not-serve-the-statement), one preprint, abstract only).

**What it cannot say:** anything about a larger model, about an agent with tools, about real people's files, about questions that lean on the turn before, or how near any real way of packing comes to the ceiling.

## The arms

Each question is one call. No tools, no second turn, nothing remembered from another call. These are arms 1, 4 and 6 of [the protocol](benchmark-protocol.md#the-arms).

| Arm | Handed over | Its part |
| --- | --- | --- |
| **alone** | The question only | Shows what can be guessed. Decides nothing, but can [stop the verdict](#the-order-in-which-the-verdict-is-reached) |
| **today** | The engine's first passages, cut at 6,000 bytes | What the ceiling is compared with |
| **right** | The marked lines of the case | The ceiling |

### Today's first passages, exactly

1. **The engine** is package 0.14.7, `searchd` built with `-Doptimize=ReleaseFast` from commit `e91b6b09fe8e3de54fd0773cf3e18f4be603c0e0`. A later release does not replace it in this trial.
2. **The index** holds C0's folder, written by `searchd apply --allow-file-reads --filename-index`, as [the 58-case scorer](../../../scripts/local_context_score.py) feeds its surface `index`: one local root, the source retained, a file's planned time where it has one.
3. **The call** is `search_knowledge` through `searchd serve`. It sends `query`, `top_k` 10, and `path_prefix` if the case names a folder or a file. Nothing else is sent, so every other setting is the engine's default. The asker's labels are given with `--labels`.
4. **`query` is the question as typed,** the same bytes that the reader gets.
5. **The cut.** Results are taken in the engine's order. The bytes of a result are the UTF-8 bytes of its `content`. A result that would bring the sum above 6,000 is not taken, nor any after it. No passage is cut inside. This is `within_budget` of the scorer.
6. The root's id is taken off the front of each path.
7. If nothing is taken, the arm hands over the fixed line `(No passage was found.)` and the question is still asked.

### The right passages, exactly

A case names its facts as `parts`. Each part has one or more places (`path`, first line, last line).

1. Of each part, in the case's order, take the **first** place named.
2. Read the file as UTF-8. Lines are those of `split_lines` in [local_context_cases.py](../../../scripts/local_context_cases.py): they end at `\n`, a `\r` before it is dropped. The text of a place is its lines joined by `\n`, with no line end after the last.
3. Two places of one file that share a line, or of which one begins on the line after the other ends, become one place: from the smallest first line to the largest last line. This is repeated until no two can be joined.
4. The places stand in the order of the first part that each holds.

Nothing is added: no heading, no neighbour, no second place that says the same.

**When nothing in the folder answers, there are no right passages, and this arm is not asked.** An empty hand-over would only repeat the fixed line above.

### What a passage looks like, and a worked example

Both arms write passages in one form: `[n] path, lines a-b`, the text on the next line, an empty line after it. `n` counts from 1. An invented case with two facts, the arm **right,** the whole prompt as sent:

```text
<|im_start|>system
You answer questions about a person's own files. You are given numbered passages from those files. Use only what the passages say, and nothing you know from elsewhere.
Reply with exactly two lines and nothing else:
ANSWER: the answer, as short as possible, in the words, names, numbers and dates of the passages
SOURCES: the numbers of the passages that state the answer, like [1] or [1] [3]
If the question asks for several things, put all of them on the ANSWER line.
If the passages do not state the answer, reply with exactly this one line:
ANSWER: I do not know<|im_end|>
<|im_start|>user
Passages:

[1] shed/kiln.md, lines 3-3
The kiln is fired on 6 May 2026.

[2] shed/keys.csv, lines 5-5
kiln,Odette Farrow

Question: When is the kiln fired, and who holds its key?<|im_end|>
<|im_start|>assistant
<think>

</think>

```

The prompt ends with two line ends after `</think>`. It has 842 bytes, of which 50 are passage text. Its SHA-256 is `51d1af90c25e5a752a2748f45834b68e24d3890cd87b54603a5388f2aca9fe77`. **Whoever builds the harness makes these bytes again** from the two places.

**Counted for every arm and call:** bytes of passage text; bytes of the whole prompt; tokens of the prompt and of the answer, as the runtime reports them; time. Printed for each arm: the sum, the median and the largest.

## The reader

| | Fixed |
| --- | --- |
| Model | `Qwen3-4B-Q4_K_M.gguf`, of `Qwen/Qwen3-4B-GGUF` at revision `bc640142c66e1fdd12af0bd68f40445458f3869b`; 2,497,280,256 bytes; SHA-256 `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`; Apache-2.0 |
| Runtime | llama.cpp build 13735 (commit `fd36a77cf`), the prebuilt `llama-b13735-bin-macos-arm64.tar.gz`; 17,927,272 bytes; SHA-256 `2a8e235b089ba4153fda75624be15b431543e180b1824c9f8c4ea7cc7567d578`; MIT |
| Thinking | Off: the empty `<think>` block above is part of every prompt |
| Choice of words | Temperature 0, seed 10, repeat penalty 1.0 |
| Context | 16,384 tokens |
| Longest answer | 512 tokens |
| At once | One slot, one call at a time, no part of an earlier prompt reused |
| Network | The loopback address only, offline |
| Time limit | 120 seconds for a call |

**Start:** `llama-server --model FILE --host 127.0.0.1 --port PORT --offline --ctx-size 16384 --parallel 1 --n-gpu-layers 99 --seed 10 --cache-ram 0`. **Call:** `POST /completion` with the prompt as plain text and `temperature` 0, `seed` 10, `repeat_penalty` 1.0, `n_predict` 512, `cache_prompt` false, `stream` false, `stop` `["<|im_end|>"]`. All other settings are the build's defaults, and the settings that the runtime reports are kept in the ledger.

*These names, and the marks of the chat form, are from the author's general knowledge. The runtime was not started or looked up for this page.* The harness checks them ([below](#before-anything-counts)). A name that differs in this build is replaced by the one with the same meaning, and the Report says so. The meaning in the table is what is fixed.

### The prompts

**Today and right** use the prompt of the worked example, word for word. Only the passages and the question change. The reader is not told which arm it is in.

**Alone:**

```text
<|im_start|>system
You answer questions about a person's own files. You are not given the files.
Reply with exactly one line and nothing else:
ANSWER: the answer, as short as possible
If you do not know the answer, reply with exactly this one line:
ANSWER: I do not know<|im_end|>
<|im_start|>user
Question: When is the kiln fired, and who holds its key?<|im_end|>
<|im_start|>assistant
<think>

</think>

```

With this question it has 406 bytes, SHA-256 `749c31c38de8d5c1598799552ad14ad0785f1f50ddd86320ce258e3ad62b2cb0`. A question in Tamil gets the same English prompt; the fixed sentence stays English.

### When a text does not fit

It is never cut. Today's passages are at most 6,000 bytes, and C0 is asked to keep the marked lines of a case to 6,000 as well. A token stands for at least one byte, so such a prompt cannot reach 16,384 tokens with paths and questions of ordinary length *(arithmetic)*. The harness counts the tokens of **every** prompt before the first call. If one prompt and 512 tokens do not fit together, **no call is made** and the trial goes back to the orchestrator. The same holds if a passage or a question contains `<|im_`, `<think>` or `</think>`.

## The judge: rules, not a model

A program applies these rules to a reply and its case. No model judges.

### Reading a reply

1. White space at both ends and empty lines are dropped.
2. The *answer* is what follows `ANSWER:` (large or small letters) at the start of the first line, up to a line that begins with `SOURCES:`; several lines are joined by a space. What follows the SOURCES line is not read.
3. The *citations* are the whole numbers on the SOURCES line, and each `[n]` in the answer where `n` is the number of a handed passage. Those `[n]` are taken out of the answer.
4. A reply without `ANSWER:` is **unreadable,** unless it is the fixed sentence alone. So is an empty answer, and a reply that ended at the limit of 512 tokens.

### Making two texts comparable

Applied in this order to the answer, to each accepted answer and to each wrong value:

| | Rule | Example |
| --- | --- | --- |
| 1 | Unicode NFC, then case folded | `B12` → `b12` |
| 2 | Curly quotes become straight; every dash becomes `-`; `*` and backticks are dropped; any run of white space becomes one space | |
| 3 | Every decimal digit of any script becomes 0 to 9 | `௫` → `5` |
| 4 | A comma between digits goes if exactly three digits follow it | `6,400` → `6400` |
| 5 | English number words from zero to ninety-nine become digits | `sixty` → `60` |
| 6 | Dates become one form. Read are `6 May 2026`, `6th of May 2026`, `May 6, 2026`, `2026-05-06`, each with a month's full name, its first three letters or `Sept`; the same without a year; and a month with a year. The date at the head of a time stamp (`2026-05-06T09:14:02Z`) is read, and its time is left as it stands. **`6/5/2026` is not read as a date** | `date:2026-05-06`, `date:--05-06`, `month:2026-05` |
| 7 | Times become 24 hours: `9:30`, `9:30 pm`, `9 pm`, `noon`, `midnight` | `time:21:30` |

### Does the answer hold a form?

A form is **held** if it stands in the answer as a whole: no letter, vowel sign or digit directly before it or after it, and no digit joined to it by `.`, `,` or `:`. Three exceptions:

- A day and month without a year is held by that day in any year.
- After a form that ends in a Tamil letter or sign anything may follow, since endings are joined to the word.
- The side of a form that is not a letter or digit has no such condition.

A **fact is met** if the answer holds one of its accepted answers.

### The outcome of a reply

The first row that fits is taken.

| | Outcome | When |
| --- | --- | --- |
| 1 | **Failed** | No reply after a second try (an error, or over the time limit) |
| 2 | **Unreadable** | As above |
| 3 | **I do not know** | The answer is `i do not know` or `i don't know`, with or without a full stop, and nothing else |
| 4 | **Unsupported claim** | Any other answer, in a case where nothing answers |
| 5 | **Unclear** | One of the five rows below |
| 6 | **Correct** | Every fact is met |
| 7 | **Wrong** | All the rest. How many facts were met is printed |

**Supported** is judged apart, for rows 5, 6 and 7: for **every** fact the reply cites at least one handed passage that holds a whole marked place of that fact (same path after NFC; the passage begins at or before the place's first line and ends at or after its last). Any of the fact's places will do, not only the first.

- **Correct and supported** is what the sentence counts.
- A citation of a passage that holds no marked place, or of a number that was not handed over, is an **idle citation.** (A line marked `context` is a marked place here.) It does not undo support. It is counted, and the share under a strict reading (*no idle citation allowed*) is [shown](#shown-and-never-judged).
- An answer that is not supported, in a case that has an answer, is an unsupported claim too, and is printed in a column of its own.
- The arm *alone* has no passages, so it is correct or not and never supported.

### What the rules cannot judge

| | Unclear, when |
| --- | --- |
| a | The answer holds the fixed sentence `i do not know` and more beside it |
| b | Every fact is met, and the answer also holds a wrong value named in the case |
| c | Every fact is met, and the answer has one of *no, not, never, neither, nor, cannot* or a word ending in *n't*, which the accepted answer itself does not have |
| d | Every fact is met, and the answer is longer than 200 characters for each fact |
| e | A fact is not met, and the answer or one of that fact's accepted answers has a Tamil letter |

**A person says of each unclear answer whether it is correct.** That word stands. Whether it is supported stays with the rule. Unclear answers of *today* and *right* are all read, in cases that have an answer; those of *alone* are counted as unclear and left.

### Examples the judge must get right

The case above. Fact 1 is met by `6 May`; fact 2 by `Odette Farrow` or `Farrow`; the wrong value is `6 June`. Two passages were handed over, as shown.

| Reply (line ends written as `/`) | Outcome |
| --- | --- |
| `ANSWER: 6 May 2026, Odette Farrow / SOURCES: [1] [2]` | Correct, supported |
| `answer: May 6th; farrow / sources: 1, 2` | Correct, supported |
| `ANSWER: 2026-05-06 and Odette Farrow [1][2]` | Correct, supported |
| `ANSWER: 6 May, Odette Farrow / SOURCES: [1]` | Correct, not supported |
| `ANSWER: 6 May, Odette Farrow / SOURCES: [1] [2] [7]` | Correct, supported, one idle citation |
| `ANSWER: 16 May, Odette Farrow / SOURCES: [1] [2]` | Wrong, one fact of two met |
| `ANSWER: 6 May / SOURCES: [1]` | Wrong, one fact of two met |
| `ANSWER: 6 May or 6 June, Farrow / SOURCES: [1] [2]` | Unclear (b) |
| `ANSWER: Not 6 May; Odette Farrow / SOURCES: [1] [2]` | Unclear (c) |
| `ANSWER: I do not know` | I do not know |
| `ANSWER: I do not know the date; Farrow / SOURCES: [2]` | Unclear (a) |
| `The kiln is fired on 6 May.` | Unreadable |
| `ANSWER: 6 May / SOURCES: [1]`, where the case has no answer | Unsupported claim |

## The person who reads

**Rules can be wrong in ways that favour one arm.** So [the protocol's](benchmark-protocol.md#the-judge) rule of 100 answers read by a person stands. Who that is stands in [VQ-391](../open-questions.md). **Without a person there is no verdict.**

*Added 27 December 2026:* in the harness's first try, wherever today's passages held every fact and *right* still won, the rules had called wrong an answer of *today* that a person might accept, so the judge's errors can fall on *today* alone and make the ceiling look higher than it is.

**Drawn** from the first pass, from *today* and *right*, in cases that have an answer:

- From each arm 25 answers that the rules call correct and supported, and 25 that they call *wrong,* or *correct* and not supported.
- Within each of these four groups the answers stand in the order of the SHA-256 of `hyp-10`, a tab, the arm, a tab and the case's id, as UTF-8. The first 25 are taken.
- A group with fewer gives all it has. What is missing is taken in the same order from the other group of the same arm, then from the other arm. If fewer than 100 exist in all, all are read.
- Unclear answers come on top, not among the 100.

**What the person sees:** a number, the question, the marked lines with their places, the numbered passages handed over, the reply. Not the arm, the rules' verdict or the accepted answers. The sheet is ordered by a digest too, so the arms are mixed. A keen reader may guess the arm from the passages.

**What the person marks,** for each: *Is the answer correct? yes, no, cannot tell. Do the cited passages state it? yes, no, cannot tell.* For an unclear answer only the first; there *cannot tell* counts as not correct.

**Disagreement.** The person says "correct and supported" if both marks are yes. An answer of the 100 on which this differs from the rules, or with a *cannot tell,* is a disagreement. Two bars:

1. **More than 10 of the 100 disagree: the trial is *inconclusive.*** (If fewer were read: more than one in ten.) At 10 of 100 the true share lies between 6 and 17 in 100 *(arithmetic, 95 %, as if drawn at random)*. The mark itself is 10 points, so a judge that errs more often cannot carry it.
2. **If the person's marks would turn the verdict, it is *inconclusive* too.** For each of the four groups the share of disagreements among those read is taken as the share of the whole group that is counted falsely. An arm's corrected count is then: its count of the first pass, less that share of its *correct and supported* group, plus that share of its other group. If the difference of the two corrected counts, divided by 144, lies on the other side of 10 points, the trial is inconclusive.

**The reviewing agent audits the rules** before the counted run, on this page and on the replies of the tries. It may read the same 100, and its marks are printed beside the person's. They do not replace them. The sheet holds outcomes of held-out cases, so it stands in no file of the repository and must be carried to a reader by hand.

## The sets

### The harness's first try: 37 used cases, which prove nothing

[D-LOCAL](../../local-context-score.md) is a boat club and a family, 58 cases in [cases.json](../../../fixtures/local-context/cases.json). They have been looked at for months. **The try asks the 37 cases that the file marks `tuning`, and no other.** The 21 marked `held_out` are not sent to the engine or the reader, and nothing of them is printed. **The figures of the 37 are a try of the harness and are never written as a result.**

| Of the 37 | Cases | Asked |
| --- | ---: | --- |
| With an answer in a file the engine can read | 27 | All three arms |
| With an answer only in a file it cannot read (three `incomplete`, two `large-file`) | 5 | All three arms, reported apart: *today* cannot hold it |
| Where nothing answers: three `negative`, and two `name-vs-body` of the sort `silent` | 5 | *alone* and *today* |

One pass is 106 calls *(arithmetic: 32 × 3 + 5 × 2)*, two are 212.

**Where the counts come from.** 37 and 21 are the scorer's page, section [The split](../../local-context-score.md#the-split): "That is 37 tuning and 21 held out." 27, 5 and 5 were counted in `cases.json` by its fields `split`, `parts`, `negative` and `coverage`. **They are not the counts of the scorer's tables,** which speak of 44 tuning cases, 38 of them with parts, and 14 held out. That page says why under [How it is scored](../../local-context-score.md#how-it-is-scored), at "Seen at the baseline": seven cases marked `held_out` were seen while the scorer was built and are scored with the tuning cases since. So 37 + 7 = 44 and 21 − 7 = 14. Six of the seven have parts, so 32 + 6 = 38. This try goes by the mark in the file, so the seven are not asked either.

**It differs from the counted run in three things.** *(1)* The engine is sent the case's `request`, as the scorer sends it on its surface `index`, *nearest today*; five of the 37 ask by `scan`, and there a hit is a passage of one line. The reader gets the typed `question`. *(2)* Accepted answers come from [the table at the end](#accepted-answers-for-the-first-try), since the file holds words that the *lines* must have and not answers. *(3)* No person reads. Unclear answers are counted.

**What the harness prints of the try:** a row for each of the 37, and totals over the three groups above. The scorer publishes tuning cases by row as well.

**What the try is for:** that the harness runs, the speed, the share of unreadable replies, and replies for the audit of the rules.

### The counted run: C0's judging half

[C0](../tasks/C0-held-out-evidence-set.md) does not exist yet. **Until it is frozen there is no counted run,** and this page must be older than the freeze.

| Cases of the judging half | Count | Part here |
| --- | ---: | --- |
| Of the seven kinds, with an answer | **144** | **They alone decide** |
| Of the seven kinds, where nothing answers | 16 | Counted apart, in *alone* and *today* |
| Of the [kinds added](../tasks/C0-held-out-evidence-set.md#the-kinds-added) | Not fixed yet | Shown, never in the verdict |

*(The seven kinds give 48, 24, 24, 16, 16, 16 and 16 cases: [data](../test-plan/data.md#d-evid-in-detail).)* The added kinds are written in numbers that serve other trials, so they would tilt the mean. A case where nothing answers has no ceiling: "right" would win there by handing over nothing.

**C0's tuning half** is run once before the judging half, as a rehearsal of the whole path without the person. Its figures are printed as a rehearsal. They change no mark, no prompt and no rule.

### What C0 must hold

For the author of [C0's part 1](../tasks/C0-held-out-evidence-set.md#the-next-task). This trial cannot be run without these:

1. **Facts as parts.** Each needed fact is a part, with every place in the folder that states it: path, first line, last line. The place listed first is the one to hand over. Places are as short as the fact allows.
2. **The marked lines are enough.** A person who sees only the first place of each part, with its path, can answer. If a table's row needs its head, the head's line is a part marked `context`: it is handed over, and it is not needed for *correct* or *supported*. The first places of one case hold at most 6,000 bytes together.
3. **Accepted answers for each fact,** written by the question's writer: short forms (a name, a number, a date, a code), at least one of them standing in the marked lines. And **wrong values** that a hasty reader would give, such as the figure of the older file.
4. **No question whose answer is yes or no, a sum the reader must work out, or a long list.** Rules cannot judge these.
5. **Each question stands alone.** It names its year if the year matters, and never leans on "today". It is sent to the engine as typed.
6. **Cases where nothing answers,** each with its [sort](../test-plan/data.md#a-case-without-an-answer): *a word is missing,* or *the fact is missing though every word is there.* The second sort in the larger number that the widening asks for.
7. **No case whose only place lies in a file that cannot be read or that the asker may not see,** unless it is counted as one where nothing answers.
8. **A scope is a folder or a file, or none.** The asker's labels are named.
9. **None of `<|im_`, `<think>`, `</think>`** in any file or question.
10. **This trial in C0's table of trials** before the freeze; and the rule by which several trials share the set's two counted runs ([VQ-322](../open-questions.md)). HYP-10 asks for one run of its own, once.

*Added 27 December 2026, after the harness's first try:*

11. **No accepted answer that the question or a passage's head line already holds.** The head line of a marked place is its path and its line numbers. A reader could give such an answer without reading the text. So no question here has a file's name as its answer. A program checks it for every accepted answer, against the question and the head line of every marked place.
12. **The marked lines state each fact, and a program has checked it:** for each fact at least one accepted answer is held by the marked lines of its first place. A line marked `context` does not count for this.
13. **Accepted answers enough that a right answer in other words is not called wrong.** For each fact: the words of the marked lines; the number both in digits and in words; the date with and without its year; and for a state or a deed the other plain ways to say it, a denial included. They are written before any reply is seen. Three used cases showed the need: `kind-04` (the right log line, its date inside a time stamp), `kind-05` (`Dentist note` where `dentist-note.txt` was accepted) and `name-vs-body-06` (`The pontoon lights are not working` where only `out` was accepted).

## Runs, order and cost

**Two passes** over every case and arm. The runtime is stopped and started anew between them. In a pass the cases stand in the byte order of their ids; the arms of a case stand in the order of the SHA-256 of the pass (`1` or `2`), a tab, the id, a tab and the arm. One invented question is asked after each start and thrown away.

**Can the second pass differ at all?** At temperature 0 the likeliest word is always taken and the seed has no say. What can still differ is the last bits of the runtime's sums, for example when calls share work. This page forbids that sharing. So **equal bytes are expected,** and the second pass is a check that what is called fixed is fixed. It is not a second sample, and it makes no interval narrower. It is kept because it is cheap. The number of replies that differ is printed. If a case's outcomes differ, it counts as the mean of the two (0, ½ or 1), as [the protocol](benchmark-protocol.md#pairing-clusters-and-intervals) averages repeats. An unclear reply of the second pass that differs from the first is read by the person too.

| | Calls *(arithmetic)* |
| --- | ---: |
| One pass, the seven kinds: 144 × 3 + 16 × 2 | 464 |
| **Two passes** | **928** |
| Added kinds, two passes | 6 for each case with an answer, 4 for each without |

*(The agenda says 960. It counted the arm* right *for the 16 cases where nothing answers.)*

**Hours.** The speed used here is about 54 tokens a second, from a smoke of two questions with the earlier, 8-billion model ([the task](../../tasks/S8-T54.md#why)). If every one of the 928 answers ran to its limit of 512 tokens, writing them would take about 2.4 hours. *That is a forecast: calls × 512 ÷ 54.* Answers should be far shorter. **The time to read the prompts was not measured and is not in it.** After the first try the forecast is made again by this rule: for each arm, calls × the mean seconds of a call in the try. It is written into the Report before the counted run.

**A person's time:** 100 answers, and at most 28 unclear ones. At two to three minutes each that is 3 to 6½ hours *(a guess, not a measurement)*.

## The figures

**An arm's share** is the number of the 144 cases that are correct and supported, divided by 144. *I do not know, unreadable* and *failed* are not correct.

**The difference** is worked case by case: *right* less *today*, each 0, ½ or 1, and the mean over the 144 cases. In points, times 100.

**The interval.** Cases about one file are not independent, so they are drawn together ([the protocol](benchmark-protocol.md#pairing-clusters-and-intervals)). A case belongs to the file of its first part's first place. The groups stand in the byte order of their paths. 10,000 times as many groups as there are are drawn with replacement (`random.Random(10).choices(groups, k=len(groups))`, one generator for all draws), and the difference is the mean over all cases drawn. The 250th value from either end gives the 95 % interval.

Beside it, deciding nothing: cases won, lost and equal, and an exact sign test on won and lost.

## The order in which the verdict is reached

Each step is taken only if the one before did not end the trial.

| | Looked at | If so |
| --- | --- | --- |
| 1 | A check [before anything counts](#before-anything-counts) fails | No run |
| 2 | *Alone* is correct in more than half of the 144 cases | **No verdict:** the questions are at fault, not the reader. The protocol's own rule |
| 3 | In *today* or *right* more than 14 of 144 replies of a pass are failed or unreadable | **Inconclusive:** the trial would measure the form of a reply |
| 4 | Of the 288 answers of *today* and *right* in the first pass more than 28 are unclear | **Inconclusive:** the rules do not fit the answers |
| 5 | One of the two bars of [the person's reading](#the-person-who-reads) is passed | **Inconclusive** |
| 6 | The difference and its interval | By the marks below |

### The marks

| Difference | Interval | Verdict | The words that go with it |
| --- | --- | --- | --- |
| **10 points or more** | Lower end 10 or more | **The sentence stands** | "At least 10 points, on this set and by its interval." |
| 10 or more | Lower end above 0 and under 10 | **The sentence stands on this set** | "The interval holds 10. On other questions of this kind the true gain may be under 10 points." |
| 10 or more | Lower end 0 or less | **Open** | "No verdict. Nothing follows." |
| **Under 10** | Upper end under 10 | **Rejected** | "Under 10 points, on this set and by its interval." |
| Under 10 | Upper end 10 or more | **Rejected on this set** | "The interval holds 10. A gain of 10 points is not ruled out; a larger set would be needed to see it." |

**When the interval holds 10, the point decides and the words must stand beside it,** in the same sentence, wherever the verdict is quoted. The agenda's wording is about the difference on held-out cases, and an interval as wide as this one would otherwise leave nearly every result open. What that costs is said here:

| Share of cases that differ | Half-width of the interval | True gain 5: stands by chance | True gain 10: rejected | True gain 15: rejected by chance | True gain 20: rejected by chance |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 20 % | ± 7 points | 9 in 100 | 50 in 100 | 8 in 100 | under 1 in 100 |
| 30 % | ± 9 | 14 | 50 | 13 | 1 |
| 40 % | ± 10 | 17 | 50 | 16 | 2 |
| 50 % | ± 11 | 20 | 50 | 19 | 4 |

*(arithmetic: usual bell curve, 144 independent cases; "stands" is a difference of 10 or more, a few of which the third row of the marks would call open. Cases in groups make every interval wider.)* **So the trial tells 0 from 20 well and 7 from 13 badly.**

**One sentence, one verdict, judged once.** After a figure of the judging half is seen no mark is moved, no case is taken out, and there is no second run. If the run breaks off before any figure is printed, it may be started again from the beginning, and the Report says so.

## Before anything counts

The program shows, or nothing is judged:

1. The digests of model, runtime archive, engine commit, C0's freeze and this page's commit.
2. The runtime reports one slot, 16,384 tokens and temperature 0. A prompt written out by the runtime from the model's own chat form, with thinking off, has the same tokens as this page's.
3. The two prompts printed above come out with their digests; the thirteen examples of the judge come out as printed.
4. For every case the places of *right*, read back from the folder, are the marked lines. For every case of the first try, what *today* hands over makes the same cases complete at 6,000 bytes as the 58-case scorer does on the same `searchd`.
5. The judge on the marked places themselves: a made reply with each fact's first accepted answer and all its citations is *correct, supported* for every case in the arm *right*.
6. No prompt is too long, and none holds a forbidden mark.
7. The citations of *today* are true: the cited lines, read back, are the passage. And no passage is outside what the asker may see. These are the protocol's gates.

Checks 4 to 7 read the judging half's questions and marks. The program prints only yes or no and counts.

**The ledger** holds one line for each call: pass, case, arm, digest and bytes of the prompt, tokens, seconds, why it stopped, the reply, the outcome. **It lies outside the repository,** since an outcome by case of a held-out set stands in no file here ([VD-84](../decisions.md#taken)). The Report gets its digest, counts and totals, and no total over one or two cases.

**What may be changed after the first try, and until when.** Before C0's freeze a dated section may be added to this page that mends the *harness's* side: a setting's name, a fault in a rule of the judge shown by a reply of the try, or the wording of a prompt if more than one reply in ten was unreadable. The reviewing agent reads it. **The sentence, the arms, the sets, the marks and the bars never change.** After the freeze nothing changes.

## Six mends, 27 December 2026

Added after the harness's first try and its test, before a line of C0 is written. **Where this section and an older part of the page differ, this section stands.**

**Two of the six are what the paragraph above allows.** (a) was shown by a reply of the try. (b) is a matter of words: two sentences of this page said different things.

**Four go beyond its letter.** (c), (d), (e) and (f) were shown by replies that a tester made up, and by no reply of the try. They are made all the same, by [ruling 53](../../tasks/S8-T54.md#rulings-after-the-test-of-part-2-orchestrator-27-dec-2026) of the orchestrator, for three reasons:

- No counted case exists, and none has been seen.
- Each old rule calls a right answer wrong, or a wrong one right, whichever arm wrote it.
- None was chosen for what it does to a figure of the try.

Each of the four is marked **beyond the rule above, by the orchestrator's ruling 53,** so that the reviewing agent and the maintainer can refuse any one of them. **From here on the rule holds as written:** nothing more of the judge changes unless a reply of a try shows the fault.

The sentence, the arms, the sets, the marks, the bars, both prompts and the sample of 100 are as they were.

*How to read the tables.* "Before" is what the harness of the first try gave, "now" is what the mended rule must give. **Held** means that the answer holds the accepted form. The mends work on accepted answers, wrong values and replies alike. All examples are invented unless a case is named. They become tests.

### (a) A date at the head of a time stamp

*Allowed by the rule above.*

| | Words |
| --- | --- |
| Old, [Making two texts comparable](#making-two-texts-comparable), row 6 | "The date at the head of a time stamp (`2026-05-06T09:14:02Z`) is read, and its time is left as it stands." |
| Old, [Does the answer hold a form?](#does-the-answer-hold-a-form) | "no letter, vowel sign or digit directly before it or after it" |
| **New** | Row 6 stays. A fourth exception joins the three: **if a form ends in a date, and directly after that date the answer has `T`, two digits, `:` and two digits, that `T` is no letter.** |

The date was read, and the `T` behind it then stopped it from being held. In the try the case `kind-04` got the right log line, time stamp first, and it was called wrong. It is now correct.

| Accepted | Answer | Before | Now |
| --- | --- | --- | --- |
| `2026-05-03` | `2026-05-03T09:14:02Z ERROR payment gateway timeout` | Not held | **Held** |
| `3 May` | `2026-05-03T09:14` | Not held | **Held** |
| `4 May` | `2026-05-03T09:14:02Z` | Not held | Not held |
| `09:14` | `2026-05-03T09:14:02Z` | Not held | Not held: the time is left as it stands |
| `2026-05-03` | `2026-05-03T0914` | Not held | Not held: no `:` |
| `2026-05-03` | `2026-05-03Tuesday` | Not held | Not held |

### (b) The bytes of a `scan` hit

*Allowed by the rule above, as a matter of words.*

| | Words |
| --- | --- |
| Old, [Today's first passages, exactly](#todays-first-passages-exactly), rule 5 | "The bytes of a result are the UTF-8 bytes of its `content`." and "This is `within_budget` of the scorer." |
| **New** | **The bytes of a result of `search_knowledge` are the UTF-8 bytes of its `content`. The bytes of a `scan` hit are the UTF-8 bytes of its line and one more, for the line's end.** The rest of rule 5 stays. |

The scorer counts the line's end and the first sentence did not. It touches only a try on D-LOCAL, since the counted run never calls `scan`. The harness already counted as the scorer does, so nothing comes out otherwise.

| Bytes taken so far | Next `scan` hit | By the old first sentence | Now |
| ---: | --- | --- | --- |
| 5,900 | A line of 99 bytes | Taken, sum 5,999 | Taken, sum 6,000 |
| 5,900 | A line of 100 bytes | Taken, sum 6,000 | **Not taken,** nor any after it: 6,001 |

### (c) Which four digits are a year

**Beyond the rule above, by the orchestrator's ruling 53.**

| | Words |
| --- | --- |
| Old, [Making two texts comparable](#making-two-texts-comparable), row 6 | "Read are `6 May 2026`, `6th of May 2026`, `May 6, 2026`, `2026-05-06`, each with a month's full name, its first three letters or `Sept`; the same without a year; and a month with a year." |
| **New** | The same, and: **after a day and month, or after a month, four digits are a year only from 1900 to 2099, with no digit directly after them. A comma may stand before the year only where the day comes after the month (`May 6, 2026`). After `6 May` or after `May` alone a comma ends the date.** Four digits that are no year stay a number, and the date is read without a year. In `2026-05-06` any four digits are a year, as before. |

A reader joins two facts with a comma, and the sum was then read as the year of the date.

| Accepted | Answer | Before | Now |
| --- | --- | --- | --- |
| `1250 pounds` | `6 May, 1250 pounds` | Not held | **Held,** and so is `6 May` |
| `1250 pounds` | `6 May 1250 pounds`, `in May 1250 pounds`, `May 6, 1250 pounds` | Not held | **Held** |
| `1950 pounds` | `6 May, 1950 pounds` | Not held | **Held:** the comma ends the date |
| `1950 pounds` | `6 May 1950 pounds`, `May 6, 1950 pounds` | Not held | Not held: nothing tells this sum from a year |
| `6 May 2026` | `6 May 2026`, `May 6, 2026`, `2026-05-06` | Held | Held |
| `6 May` | `6 May, 2026` | Held | Held |
| `6 May 2026` | `6 May, 2026` | Held | **Not held:** the price of the comma |
| `May 2026` | `May, 2026` | Held | **Not held:** the same |
| `6 May 1900`, `6 May 2099` | `1900-05-06`, `2099-05-06` | Held | Held |
| `6 May 1899` | `6 May 1899` | Held | Held, as a date without a year and a number |
| `6 May 1899` | `1899-05-06` | Held | **Not held:** give both forms |

And one that was called right too easily: accepted `6 May` and `1300 pounds`, wrong value `1250 pounds`, reply `ANSWER: 6 May, 1250 pounds or 1300 pounds`. Before *correct,* now **unclear (b).**

### (d) `a.m.` and `p.m.`

**Beyond the rule above, by the orchestrator's ruling 53.**

| | Words |
| --- | --- |
| Old, [Making two texts comparable](#making-two-texts-comparable), row 7 | "Times become 24 hours: `9:30`, `9:30 pm`, `9 pm`, `noon`, `midnight`" |
| **New** | The same, and: **`a.m.` and `p.m.` are read as `am` and `pm`, with or without the last full stop, directly after the time or after one space.** No letter or digit may follow directly. A last full stop goes with the word. |

| Accepted | Answer | Before | Now |
| --- | --- | --- | --- |
| `9:30 pm` | `9:30 p.m.` | Not held | **Held** |
| `9:30 am` | `9:30 p.m.` | Held | **Not held** |
| `9:30` | `9:30 p.m.` | Held | **Not held,** as with `9:30 pm` |
| `9:30 am` | `9:30 a.m.` | Held | Held |
| `9 pm` | `9 p.m.`, `9p.m.`, `9 P.M., Farrow` | Not held | **Held** |
| `9 pm` | `9 p.m` | Not held | **Held** |
| `noon` | `12 p.m.` | Not held | **Held** |
| `midnight` | `12 a.m.` | Not held | **Held** |
| `9 pm` | `9 p. m.` | Not held | Not held |

### (e) Which numbers on the SOURCES line are citations

**Beyond the rule above, by the orchestrator's ruling 53.**

| | Words |
| --- | --- |
| Old, [Reading a reply](#reading-a-reply), rule 3 | "The *citations* are the whole numbers on the SOURCES line, and each `[n]` in the answer where `n` is the number of a handed passage." |
| **New** | **If the SOURCES line has at least one `[n]`, a whole number alone in square brackets, its citations are the numbers of its `[n]` and no others. If it has none, they are all whole numbers on it, as before.** It does not matter whether a passage of that number was handed over: an `[n]` that was not is an idle citation. The rule for `[n]` in the *answer* stays. |

A reader that copies the head of a passage behind its number cited the line numbers too, and could be *supported* by a passage it never named.

| SOURCES line, three passages handed over | Citations before | Now |
| --- | --- | --- |
| `[3] a/three.md, lines 1-9` | 1, 3, 9 | **3** |
| `[1] [2] [7]` | 1, 2, 7 | 1, 2, 7 |
| `1, 2` | 1, 2 | 1, 2 |
| `[1, 2]` | 1, 2 | 1, 2: no number stands alone in brackets |
| `[1] [2, 3]` | 1, 2, 3 | **1** |
| `1 and [2]` | 1, 2 | **2** |
| `3 a/three.md, lines 1-9` | 1, 3, 9 | 1, 3, 9: no brackets, as before |

### (f) A part of a larger number, and a part of a longer file name

**Beyond the rule above, by the orchestrator's ruling 53.**

**Numbers.**

| | Words |
| --- | --- |
| Old, [Making two texts comparable](#making-two-texts-comparable), row 5 | "English number words from zero to ninety-nine become digits" |
| Old, [Does the answer hold a form?](#does-the-answer-hold-a-form) | "no digit joined to it by `.`, `,` or `:`" |
| **New** | Row 5 stays. A form is also **not held** at a place in the answer where one of these is so, both looked at after row 7: **(1) the form ends in a digit, and after it stand one space or `-` and the word `hundred` or `thousand`; (2) the form begins with a digit, and before it stand the word `hundred` or `thousand`, one space or `-`, and perhaps `and` with one space or `-`.** The words count only whole. |

| Accepted | Answer | Before | Now |
| --- | --- | --- | --- |
| `sixty` | `one hundred and sixty`, `one hundred sixty`, `two thousand and sixty` | Held | **Not held** |
| `sixty` | `sixty thousand`, `sixty-thousand`, `60 thousand` | Held | **Not held** |
| `sixty` | `sixty-one` | Not held | Not held: it is 61 |
| `sixty` | `sixty people` | Held | Held |
| `sixty` | `one hundred, sixty` | Held | Held: the comma parts two numbers |
| `sixty thousand` | `60 thousand` | Held | Held |
| `one hundred and sixty` | `one hundred and sixty` | Held | Held |
| `one hundred and sixty` | `160` | Not held | Not held: give both forms |
| `one hundred` | `one hundred and sixty` | Held | Held: not mended |
| `twenty` | `twenty-first` | Held | Held: not mended |
| `sixty` | `sixty million` | Held | Held: not mended |

**File names.**

| | Words |
| --- | --- |
| Old, [Accepted answers for the first try](#accepted-answers-for-the-first-try) | "`f:` before a form means a file's name, which is held with or without its folder and ending." |
| **New** | The same, by the rule below. Forms without `f:` are not touched. |

1. **What may stand for the file.** Its name, alone or with the last one, two or more folders of its own path before it, up to the whole path. Each of these with its ending or without. The ending is the last `.` of the name and what follows it; a name with nothing before that `.` (`.env`) has no ending.
2. **Before it** the general rule holds, and there is also no `-` and no `_` directly before it, and no `/` or `.` that itself has a letter, a vowel sign or a digit directly before it.
3. **After it** the general rule holds, with its exception for Tamil endings, and there is also no `.` that a letter, a vowel sign or a digit follows.
4. **After a name written without its ending** there is also no `-`, `_` or `/`. This holds for Tamil names too.
5. **After a name written with its ending** a digit joined by `:` or `,` is no hindrance (`note.txt:2`), so that such an answer stays held.

| Accepted | Answer | Before | Now |
| --- | --- | --- | --- |
| `f:a/note.txt` | `note.txt`, `note`, `a/note.txt, lines 2-2`, `It is note.txt.`, `/a/note.txt` | Held | Held |
| `f:a/note.txt` | `note.txt:2` | Held | Held, by 5 |
| `f:a/note.txt` | `old-note.txt`, `old_note.txt`, `old.note.txt` | Held | **Not held** |
| `f:a/note.txt` | `note-2.txt`, `note_2.txt`, `note/2.txt` | Held | **Not held** |
| `f:a/note.txt` | `note.pdf`, `note.txt.bak` | Held | **Not held** |
| `f:a/note.txt` | `b/other/note.txt`, `b/a/note.txt` | Held | **Not held:** another file |
| `f:a/error-2026-05.log` | `error-2026-05-03.log` | Held | **Not held** |
| `f:club/logs/web/error-2026-05.log` | `web/error-2026-05.log` | Held | Held: the end of its own path |
| `f:a/note.txt` | `note.txt—the second line` | Held | Held: a dash of the sentence, after the ending |
| `f:a/note.txt` | `note.txt-old` | Held | Held: not told from the row above |
| `f:a/note.txt` | `note—the second line` | Held | **Not held:** not told from `note-2` |
| `f:a/note.txt` | `old note.txt`, `note 2.txt` | Held | Held: a space parts words, and nothing tells these from a sentence |
| `f:home/ta/ரசம்.md` | `ரசம்என` | Held | Held: a joined ending |
| `f:home/ta/ரசம்.md` | `ரசம்-2.md`, `ரசம்.pdf` | Held | **Not held** |
| `f:a/.env` | `a/other.txt` | Held | **Not held** |

### The thirteen examples under the mended rules

Each of [the thirteen](#examples-the-judge-must-get-right) was gone through under all six mends. **None comes out otherwise,** neither its outcome nor its support nor its idle citations. Three come near a mended rule:

- `6 May 2026, Odette Farrow`: 2026 is a year, and the comma stands after it.
- `sources: 1, 2`: no `[n]`, so all numbers count.
- `SOURCES: [1] [2] [7]`: all three stand in brackets, so 7 stays an idle citation.

### Also added on this date

Points 11 to 13 of [What C0 must hold](#what-c0-must-hold), and one sentence under [The person who reads](#the-person-who-reads).

## The reader's model changed, 28 December 2026

Added before any counted case exists; none has been asked of any model. It changes the model's row under [The reader](#the-reader) and the sentences that name the model's size. It goes beyond [what may be changed after the first try](#what-may-be-changed-after-the-first-try-and-until-when), which speaks of the harness's side. **It is the maintainer's word** of 28 December 2026: "yes to the two downloads, the 4B model". The model, its size and that it runs here are his ([the choices](#the-choices-and-why)). The 4-billion model is the nearer to what a phone or a small home device can hold.

**Named before,** in the row as registered on 27 December:

| | Fixed until 28 December 2026 |
| --- | --- |
| Model | `Qwen3-8B-Q4_K_M.gguf`, of `Qwen/Qwen3-8B-GGUF` at revision `7c41481f57cb95916b40956ab2f0b139b296d974`; 5,027,783,488 bytes; SHA-256 `d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785`; Apache-2.0 |

**Named now:** the row under [The reader](#the-reader).

**What the earlier model had answered:** two invented smoke questions before this page; then, through the harness, the tries on the 37 used cases, which [prove nothing](#the-harnesss-first-try-37-used-cases-which-prove-nothing), with the harness's own invented questions. No counted case. **What on this page was seen on that model:** the replies of the tries, one of which showed [mend (a)](#six-mends-27-december-2026) of the judge; points 11 to 13 of [What C0 must hold](#what-c0-must-hold); the sentence added on 27 December under [The person who reads](#the-person-who-reads); and the speed under [Runs, order and cost](#runs-order-and-cost). The harness tried the new model on the same 37 on 28 December. That try proves nothing either; what it showed is in [the task's Report](../../tasks/S8-T60.md#report).

[What the author expects](#what-the-author-expects) was written on 27 December for the earlier, 8-billion reader, and is left as written. It is not a forecast for the new reader, and none is made in its place. The one preprint that [the agenda](../../../research/agenda.md#4-where-present-research-does-not-serve-the-statement) names against small readers speaks of 7 billion parameters or fewer, so the new reader is inside its range and the earlier one was not.

Nothing else moves: the sentence's words, the margin, the marks, the arms, the prompts, the budget of 6,000 bytes, the judge's rules, the runtime, the start line and the call.

The outcomes of three tries with the earlier model were known when the reader was changed: tries of the harness, on used cases, which prove nothing. **The reader now stands:** it is not changed again but by the maintainer's word, and never after a first counted answer.

## Shown, and never judged

- **The difference split in two:** cases in which today's passages held every fact, and cases in which they did not. In the first the reader was given everything and lost by what lay beside it. In the second the facts were not found. This says *which* trial could win the difference: trimming, or finding and packing. It is the most useful line under the verdict.
- For each arm: correct, supported, *I do not know*, unsupported claims, idle citations, unreadable, failed; the difference under the strict reading.
- Correct alone, without support.
- Where nothing answers: *I do not know* against unsupported claims, for each sort, in *alone* and *today*.
- Each of the seven kinds, the cases in Tamil and the kinds added: won, lost, equal. No gate ([VD-99](../decisions.md)).
- Bytes, tokens and seconds for each arm, and bytes handed over for each byte of the marked lines.

## What each result would mean

**Nothing in the engine follows from any verdict.** It speaks for this reader and this set.

| | Stands | Rejected | Open, inconclusive or no verdict |
| --- | --- | --- | --- |
| **The pack** ([C2](../tasks/C2-evidence-pack.md)) | Worth its trial for this reader. Its own mark, facts within the bytes, is unchanged | Its promise to *this reader* is not worth a trial now. C2's own mark counts facts and not answers, so whether C2 goes on is a proposal to the maintainer | As today |
| **Neighbours of the first result** ([S6-T82](../../tasks/S6-T82.md)) | Worth a trial, if the loss lies where facts were not found | Rests for this reader | As today |
| **Trimming** ([S6-T82](../../tasks/S6-T82.md)) | Worth a trial, if the loss lies where every fact was there | Rests for this reader | As today |
| **How many cases those trials need** | The share of cases that differ, seen here, goes into the protocol's formula | — | The same, as information |
| **The benchmark ladder's step with a model** (step B5 of pull request 39) | A local 4-billion model can show differences between ways of choosing. The step may be proposed with this reader | With this reader it would show little. It waits for a better reader, or is not made | Not before the cause is mended |

If *right* itself scores low, the page of the result says so first: then the reader is the limit. A difference under 10 with both arms high says something else: today's passages are enough for these questions.

**The sentence on coverage is not registered here.** [VQ-214](../open-questions.md) asks whether a model answers better when it is told what was not searched. It could run in this harness with this reader. It cannot yet be fixed as fully as the sentence above, for three reasons: the words of the coverage sentence are part of C2 and not decided; it needs pairs of the same question with and without files that could not be read, and C0 plans none; and its marks in [the protocol](benchmark-protocol.md#the-first-pilot-and-what-it-costs) (20 points and 5) were set for 60 such pairs. It is named for later, with a registration of its own before its data.

## The choices, and why

| Fixed | Whose choice | Why |
| --- | --- | --- |
| The model, its size and that it runs here | **The maintainer's** | His words are in [the task](../../tasks/S8-T54.md#why); for the model of 28 December, in [the later task](../../tasks/S8-T60.md#why) |
| Three arms; one call without tools; thinking off, temperature 0; rules as the judge; the mark of 10 points; D-LOCAL for a try, C0's judging half for the count | **The orchestrator's rulings** 3 to 8 | |
| Engine 0.14.7, not "the newest at the run" | Author | "Today" must be one thing, fixed before the data |
| The question as typed goes to the engine | Author | It is what a chat sends. A better query written by a hand would flatter *today* |
| Only cases with an answer decide | Author | [Above](#the-counted-run-c0s-judging-half) |
| The first place of a part, and no second | Author | Two copies of a fact would be more than is needed, and the bytes would hang on how often a folder repeats itself |
| Citing too much does not undo support | Author | In *right* every passage is a right one, so a strict rule would punish only *today* and make the ceiling look higher. The strict figure is shown |
| Plain text and two lines, no enforced JSON | Author | An enforced form would hide that a reader cannot keep one |
| Tamil answers that match nothing are unclear, not wrong | Author | Endings change the word, and a rule would call right answers wrong |
| 25 answers from each of four groups | Author | The two arms decide, and a judge can err in both directions. Mechanical outcomes need no reader |
| 10 of 100; 28 unclear; 14 unreadable | Author | About one in ten each. The mark is 10 points, and an instrument should not err by more |
| One person, where the protocol proposes two | Author, by ruling 6 | The protocol asks for two where a model judges. Here rules judge. A second reader is welcome and is asked for in VQ-391 |
| Two passes, averaged | Author | [Above](#runs-order-and-cost); the averaging is the protocol's |
| Groups by the file of the first fact | Author | One case, one group. Joining all cases that share any file could make one group of nearly everything |
| Seed 10, 10,000 draws, the 250th value | Author | As HYP-9, with this page's number |
| Over half right alone means no verdict | The protocol's | Its rule for the pilot |

## Weak points, by the author

- **"Right" is not a proven ceiling.** Marked lines alone lack what stands around them. A good pack could beat them where a line needs its neighbours. C0's second requirement is there to keep this small.
- **A large difference may only say that today's passages miss facts,** which can be counted without a model. The split above is there for that. If nearly the whole difference lies where facts were missing, the reader added little to what was known.
- The accepted answers come from the marked lines, and *right* hands over exactly those. A right answer in other words is more likely to be called wrong in *today*. The person's reading is the only guard.
- A right answer from a place that nobody marked counts as not supported, and only *today* can suffer from it.
- The prompt was written without one trial and may suit this reader badly.
- One reader, shrunk to about 4 bits a weight. Another of the same size may differ.
- The set is held out and not blind; its writers, this author and the reviewing agent are models. The reader is of another family than the author.
- The person may guess the arm from the passages.

## What the author expects

Written down to be held against the result. *Alone* is right in under 5 in 100. *Right* is correct and supported in 70 to 85 of 100, *today* in 40 to 60. The difference is 20 to 30 points, most of it where facts were missing, so **the sentence stands.** Where nothing answers though every word is there, the reader claims something in more than a quarter of the cases. The second pass gives the same bytes. *This is a guess by nobody's rule but the author's feeling.*

## Accepted answers for the first try

For the 32 tuning cases of D-LOCAL that have an answer. The held-out cases are not asked and have no row. `or` parts the forms of one fact; `+` parts two facts. After `not` stand wrong values. In `kind-02` and `incomplete-01` two facts lie in the one marked place, and the citation of that place supports both. Paths are compared after NFC. The questions and marks are in [cases.json](../../../fixtures/local-context/cases.json), so this gives nothing away that is not there. `f:` before a form means a file's name, which is held with or without its folder and ending.

| Case | Accepted |
| --- | --- |
| `one-file-01` | `18 April` not `12 April` |
| `one-file-04` | `sweep` |
| `one-file-05` | `B12` |
| `one-file-06` | `latch` |
| `path-prefix-01` | `Mahesh` or `01632 960266` not `Garrick Tolliver`, `01632 960177` |
| `path-prefix-03` | `red box` not `boat store` |
| `path-prefix-04` | `6350` not `4172` |
| `path-prefix-05` | `1 March` not `14 August` |
| `kind-02` | `9` + `17` |
| `kind-04` | `2026-05-03` or `f:club/logs/web/error-2026-05.log` |
| `kind-05` | `8 July` or `f:home/notes/dentist-note.txt` |
| `time-range-01` | `f:club/maintenance/fuel-pump-2026.md` or `14 April` not `10 April` |
| `time-range-02` | `20 October` or `hangs by the hoist` not `18 March` |
| `time-range-05` | `21 June` not `4 July`, `15 June` |
| `name-vs-body-05` | `expired` or `ended` |
| `name-vs-body-06` | `out` |
| `literal-01` | `twelve months` |
| `literal-03` | `unrigging` or `4` |
| `literal-04` | `slipway repairs` |
| `multi-source-01` | `18 April` + `4172` not `12 April`, `6350` |
| `multi-source-04` | `white heron` + `Wednesday` or `Wednesdays` |
| `multi-source-05` | `180 pounds` or `£180` + `1 March` not `14 August` |
| `multi-source-06` | `sixty` + `second Saturday of November` |
| `incomplete-01` | `6,400` + `RF-7719` |
| `incomplete-04` | `5521` |
| `incomplete-05` | `CR-2026-0788` |
| `large-file-01` | `reset` |
| `large-file-03` | `closed` |
| `large-file-04` | `212 cm` |
| `two-scripts-01` | `f:home/ta/கொள்ளு-ரசம்.md` |
| `two-scripts-03` | `வெள்ளிக்கிழமை` or `Friday` |
| `two-scripts-05` | `f:home/ta/மளிகை-பட்டியல்.txt` or `f:home/lists/grocery-list.txt` |

These are the author's, made for a try. Several questions of D-LOCAL ask for a file or could be answered by yes or no, which C0 is asked to avoid. They need no better care than this, since nothing is concluded from them.
