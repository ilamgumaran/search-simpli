# Where a list ends (parts a, d and j)

**Status: Proposed. Nothing here is approved, built or run. The figures are empty:** they come from [HYP-7](../research-track/hyp-7-where-a-list-ends.md), which is registered and has not run. If a plain number does as well there, most of this page falls away. Written 24 December 2026 for [S8-T19](../../tasks/S8-T19.md), against package 0.14.0, by Claude Opus 5.6, from [the sources](../research-track/sources-6-where-a-list-ends.md). Names, default and field are the maintainer's.

## What it is for

An asker who wants 10 results gets 10, also when 2 are of use, and also when nothing in the library fits. **A cut ends the list earlier, where the scores say that relevance falls off, if the asker wants that.** It has two faults to choose between: showing what is not needed, and hiding what was. The setting is the asker's way to choose.

It cannot find what the list never held. It does not know whether a passage is true, or whether the passages together are enough ([sources 4](../research-track/sources-4-stopping-and-sufficiency.md)).

## What exists today

| Piece | What is missing |
| --- | --- |
| `top_k`, 1 to 100, default 5 | The only end of a list. The same for every question |
| `ranking.lexical.score` on each result, `score` under `both` | Nothing says what a high one is for this question |
| `query_term_unmatched`, a warning naming words that nothing holds | It changes nothing in the list |
| Half of the best body score, for further passages of one file under `both` | A share of the best score already, inside one file only |

## The design

### What the cut is, and where it sits

One number `k`, worked out from the scores of a list that is **already ranked and already at most `top_k` long.** Results 1 to `k` are written, the others are counted.

```mermaid
flowchart LR
  A[score] --> B[rank] --> C["per file, copies"] --> D["first top_k"] --> E["cut: k"] --> F[write the answer]
```

- **After ranking, before the answer is written.** It changes no score and no order. The kept list is the beginning of the list without a cut, byte for byte in each result.
- **It saves reading, not searching.** The engine has done all its work by then.
- **In [the packet of evidence](evidence.md)** it sits after step 3, on the list of each question in the channel of words, before channels are joined. What it holds back gets a count of its own beside `by_budget`, so the promise that every pick is counted once still holds.

**On which score:** under `content` the lexical score, since `score` there tells only the place. Under `both` the `score`. **With vectors, joined lists or `filename`: refused by name in the first form.** Nothing in HYP-7 speaks for them.

### Which rule

**Not chosen.** HYP-7 compares six kinds beside a plain number. How they differ apart from quality:

| Rule | One answer is enough? | Can say "nothing fits"? | Same when `top_k` changes? | Works in a part of a tree? |
| --- | --- | --- | --- | --- |
| (a) a fixed number | yes | no | yes | yes |
| (b) a share of the best score | yes | no | **yes** | only with the best score of all |
| (c) the largest gap | yes | no | no: a longer list may hold a larger gap | no |
| (d) Surprise | yes | yes | no | no |
| (e) a share of what the question is worth | **no, one number from the engine** | **yes** | **yes** | **yes** |
| (eb) both shares | no | yes | yes | (e)'s half yes |
| (f) jumps | yes | no | no | no |

*(All of this follows from the rules' text.)* "Same when `top_k` changes" matters: an asker who asks again for more should see the end move only because he asked for it. **If two rules do about equally well, this table should decide,** and it speaks for (b), (e) and (eb).

### The setting

**As a person meets it,** four steps with names:

| Step | In words | What it promises, checkable on the judged sets |
| --- | --- | --- |
| **`none`**, the default | Everything asked for | The answer of today, byte for byte |
| **`broad`** | Leave out only what is far off | It never empties a list that had results. *On our sets,* it took the last right result in at most 3 of 100 questions and kept at least 85 of 100 right results: **not run** |
| **`balanced`** | The best trade we measured | *On our sets,* it did better than the best fixed number, and hid the last right result no more often: **not run** |
| **`strict`** | Few, and mostly right | *On our sets,* it took the last right result in at most 12 of 100 questions: **not run**. The list may be empty |

- **A step whose promise does not hold on the judged halves is not offered.** The promise names the sets and no more.
- **No number beside the steps at first.** A number would mean something else under each rule, and would fix the rule for good. The answer names the rule and its number, so an expert sees both. A host that wants its own number has the scores ([VQ-363](../open-questions.md)).
- **Never unasked.** Neither engine nor host profile turns it on. Who asks chooses ([VD-12](../decisions.md): effort and extent are the request's).
- `top_k` stays the ceiling. A cut never lengthens a list.

### What the answer says

Whenever a step other than `none` was asked for, also if nothing was held back *(names proposed)*:

```json
"cut": {"step": "balanced", "rule": "…", "values": {}, "looked_at": 10, "kept": 3, "held_back": 7,
        "best_held_back_score": 2.41}
```

And in words, for a person: *"3 of the 10 best matches are shown. 7 were held back because they fit your question much less. Ask with `none` to see them."* For an empty list: *"Nothing here fits enough of your question. 10 weak matches were held back."* **An empty list by a cut and an empty list because nothing matched are two different sentences.**

- `looked_at` is `kept` plus `held_back`. Matches behind `top_k` are not in it.
- To see more, ask again with `none`; the same generation gives the same beginning.
- The answer's schema lets no unknown field through, so this is **a change of the contract**, and the maintainer's.

### Where it lives

| Way | What it takes | For and against |
| --- | --- | --- |
| **1. In the host,** from today's answer | Nothing. (a), (b), (c), (d) and (f) can be done this way now | Quick to try. Each host writes its own; the held-back passages have been written and sent |
| **2. A field of the request,** the engine cuts | A field, the answer's `cut`, the unit for (e) inside | One rule for all hosts, and an honest count. A contract to keep |
| **3. The engine only gives the unit,** the host cuts | One number in the answer | The smallest change that makes (e) possible for a host. The host must know what it means |

**Proposed:** 2, if HYP-7 passes ([VQ-359](../open-questions.md), [VQ-361](../open-questions.md)). Until then nothing.

**Cost** *(arithmetic)*: (b), (c), (e) and (f) are one pass over at most 100 numbers. (d) is some hundred fits. The unit of (e) is a sum over the words of the question, whose weights the engine has already; words that nothing holds need one logarithm.

### Several passages, copies and ties

- **Ties are never parted.** If the last kept result has the same score as the next, the next is kept too.
- **`content`:** each passage is a result and is judged by its own score. A file may be in with one and out with another.
- **`both` with `per_file` above 1:** further passages follow their file's first one, so the list does not fall evenly. **The cut looks only at the first result of each file.** The further ones go or stay with it.
- **Copies joined by `collapse`** are one result with one score, and are counted once. `also_in` goes or stays with it.
- **An empty list** stays empty: `looked_at` 0. **A list of one** is kept whole by every rule but (e) and (eb), which may hold back a single weak one.

### A tree of indexes

- **Each part cannot cut alone by (b), (c), (d) or (f):** the best score, or the gap, may be another part's. A part that cut by its own best would hide good results of a strong part and send poor ones of a weak part. So **only the asker cuts, after the merge.**
- **By (e) a part can,** since its unit is made of the plan's weights, and all parts score by one plan ([part a](plan-and-scoring.md)). A part may then leave out what is under `q × unit` and must send how many. That saves sending. It is a later step and not proposed now.
- **A part that did not answer** may have held the best result. The cut is made over what came, and the answer already says who was missing.
- **What a cut held back is no reason for `why_not_exact`:** the list was exact and was shortened on request. The two must not be mixed up.

### What it must never do

1. Work unless the request asked for it.
2. Hide that it cut, or how many it held back.
3. Change a score, an order or a result it keeps.
4. Lower the effort of the search, or be used as a stop for it.
5. Tell from the unit anything that the scores do not. The counts in it are those of what **this** asker may see, as in the scores.
6. Say "nothing is relevant". It can say that nothing *scored* enough.
7. Learn from live questions.

## What could go wrong

| Fault | What stands against it |
| --- | --- |
| The one passage with the answer is held back | The harm is a mark of HYP-7; `broad` has the lowest limit; the answer says that more was found |
| The asker uses other words than the text. The right passage scores low, and a unit that counts missing words makes it look worse | **(e) is the most exposed.** Nothing but the measure of harm, by kind of question |
| The best result is a wrong one with a very high score; (b) then drops the right ones | (e) alone is not moved by it |
| Long questions: no passage carries much of many words, so (e) cuts too much | The text set has whole questions beside short ones; both forms are printed |
| A person takes the share for a likelihood of being right | It is not shown as a percentage |
| A text is added, and the end of an old question moves | (b) moves if a new best comes. (e) moves a little with the counts, as scores do |

## How it is proven

Before anything is built: [HYP-7](../research-track/hyp-7-where-a-list-ends.md). If it is built, at the least:

- `none` and no field at all: the bytes of the release before.
- For every step: the kept list is the beginning of the list with `none`, on every question of the judged sets; `kept + held_back = looked_at`.
- Planted faults that a test must catch: `>` for `≥` at the threshold; one too many or too few at the cut; a tie parted; an empty list; a list of one; further passages of a file parted from their first.
- The harm and the F of each step on the judged halves, printed again by the released engine and equal to the run's.

**Figures:** none yet.

| Set | Best fixed number | Oracle | The cut | Harm | Kept |
| --- | --- | --- | --- | --- | --- |
| product, text, tamil | not run | not run | not run | not run | not run |

## What it needs

- The run of HYP-7 (step 2 of [S8-T19](../../tasks/S8-T19.md)).
- For (e) and (eb): **the unit, which the engine does not give today.**
- The answers to [VQ-359 to VQ-364](../open-questions.md).

## What was refused

| Idea | Why |
| --- | --- |
| On by default | A default request answers as before; and nothing is measured |
| A least score as a plain number | A score has no meaning from one question to the next. Elasticsearch's old manual says it mostly makes no sense |
| A trained cut | It needs judged questions of the host's own kind, and a model in the engine |
| A percentage shown to people | Lucene and Xapian both warn of it |
| A share of the full bound of [SPEC-SCORE-12](../spec/05-scoring.md), titles and all | Its title part is large and seldom reached, and differs by question. The text's part alone gives the same rule as the unit here, 2.2 times as large |
| Each part of a tree cutting by its own best | See above |

## Weakest point

One rule and three steps for every kind of library. Notes, products and a shelf of Tamil texts may each want another, and the three sets cannot say what a fourth would want.
