# Where a list ends (parts a, d and j)

**Status: Proposed. Nothing here is approved or built. No rule is chosen.** The figures come from [HYP-7](../research-track/hyp-7-where-a-list-ends.md#as-run), which was run once on 24 December 2026: **its sentence is open.** A cut beat the best fixed number on one of three judged sets, a plain number was as good on another, and the third is undecided. *(Status, figures and three corrections of that date are marked where they stand.)* Written 24 December 2026 for [S8-T19](../../tasks/S8-T19.md), against package 0.14.0, by Claude Opus 5.6, from [the sources](../research-track/sources-6-where-a-list-ends.md). Names, default and field are the maintainer's.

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
  A[score] --> B[rank] --> C["copies joined"] --> C2["further passages of a file"] --> D["first top_k"] --> E["cut: k"] --> F[write the answer]
```

*(Corrected 24 December 2026: copies are joined before the further passages of a file are added. The drawing had both in one box, the other way round. Found by S8-T25 in the engine's code.)*

- **After ranking, before the answer is written.** It changes no score and no order. The kept list is the beginning of the list without a cut, byte for byte in each result.
- **It saves reading, not searching.** The engine has done all its work by then.
- **In [the packet of evidence](evidence.md)** it sits after step 3, on the list of each question in the channel of words, before channels are joined. What it holds back gets a count of its own beside `by_budget`, so the promise that every pick is counted once still holds.

**On which score:** under `content` the lexical score, since `score` there tells only the place. Under `both` the `score`. **With vectors, joined lists or `filename`: refused by name in the first form.** Nothing in HYP-7 speaks for them.

### Which rule

**Not chosen, and the run chooses none** *(24 December 2026)*. For *balanced* it named a share of the best score on each of the three sets, once with a share of the unit beside it, but with another number each time (0.65, 0.9, 1.0), and none of the three did well on all sets. HYP-7 said beforehand what that means: no single rule is proposed.

HYP-7 compares six kinds beside a plain number. How they differ apart from quality:

| Rule | One answer is enough? | Can say "nothing fits"? | Same when `top_k` changes? | Works in a part of a tree? |
| --- | --- | --- | --- | --- |
| (a) a fixed number | yes | no | yes | yes |
| (b) a share of the best score | yes | no | **yes** | yes, to send less; the asker then cuts once more by the best score of all *(corrected 24 December 2026, [below](#a-tree-of-indexes))* |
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
| **`broad`** | Leave out only what is far off | It never empties a list that had results. *On our sets,* it took the last right result in at most 3 of 100 questions and kept at least 85 of 100 right results: **does not hold** *(run of 24 December 2026)*. The harm was 3.05, 6.9 and 3.7 of 100 on product, text and Tamil. The recall was kept, 91 to 96 of 100 |
| **`balanced`** | The best trade we measured | *On our sets,* it did better than the best fixed number, and hid the last right result no more often: **holds on one of three** *(same run)*, the text set. On product better in F, but 7 questions harmed against 4. On Tamil the same as the number |
| **`strict`** | Few, and mostly right | *On our sets,* it took the last right result in at most 12 of 100 questions: **holds on all three** *(same run)*: 11.0, 9.7 and 9.8. **But "few" does not:** it kept 36 to 41 results on average, more than its fixed number. The list may be empty |

- **A step whose promise does not hold on the judged halves is not offered.** The promise names the sets and no more. *(What the run says to each step is in [one table](#for-the-maintainer-what-the-run-supports).)*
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

**Proposed:** 2, if HYP-7 passes ([VQ-359](../open-questions.md), [VQ-361](../open-questions.md)). Until then nothing. *(24 December 2026: it did not pass; it is open. So nothing is proposed for building, and the choice is the maintainer's.)*

**What a caller can do today, with no change of the engine** *(read in the code by S8-T25; its page is on its own branch)*: ask with `retrieval_mode` `lexical` and `top_k` 100, take the first result's score, and drop everything below a share of it. The same holds for every rule but (e) and (eb). Under `content` the score to read is `ranking.lexical.score`, under `both` it is `score`. The command `searchd query --json` writes only the score made from the place, so there the lexical one must be taken from `searchd evidence`. A page that tells hosts how to do this would be an honest other way than a new field.

**Cost** *(arithmetic)*: (b), (c), (e) and (f) are one pass over at most 100 numbers. (d) is some hundred fits. The unit of (e) is a sum over the words of the question. The engine has the **counts** for it, not the weights: each word needs one logarithm, whether something holds it or not. *(Corrected 24 December 2026: this page said that the weights are there already.)*

### Several passages, copies and ties

- **Ties are never parted.** If the last kept result has the same score as the next, the next is kept too.
- **`content`:** each passage is a result and is judged by its own score. A file may be in with one and out with another.
- **`both` with `per_file` above 1:** further passages follow their file's first one, so the list does not fall evenly. **The cut looks only at the first result of each file.** The further ones go or stay with it.
- **Copies joined by `collapse`** are one result with one score, and are counted once. `also_in` goes or stays with it.
- **An empty list** stays empty: `looked_at` 0. **A list of one** is kept whole by every rule but (e) and (eb), which may hold back a single weak one.

### A tree of indexes

- **By (c), (d) or (f) a part cannot cut alone:** the gap, or the shape of the list, may be another part's. So there **only the asker cuts, after the merge.**
- **By (b) a part may cut by its own best score, if all parts score by one plan.** Its best is never above the best of all, so its threshold is never above the right one. It hides nothing that the joined list would keep. A weak part only sends some too many, and the asker cuts once more after the merge. *(Corrected 24 December 2026: this page said that such a part would hide good results. Reasoning, by S8-T25; not measured.)*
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

**Figures** *(run of 24 December 2026; the judged half of each set, the whole list, `content`, the aim* balanced*, unjudged results counted as not right; each pair is the cut, then the fixed number)*:

| Set | Best fixed number, F | Oracle, F | The cut, F | Harm | Kept | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| product | N = 59: 0.369 | 0.647 | (b) p = 0.65: 0.488 | 7 / 4 of 164 | 62.1 / 58.6 | **open** |
| text | N = 1: 0.501 | 0.703 | (eb) p = 0.9, q = 0.3, `held`: 0.557 | 25 / 31 of 72 | 1.5 / 1.0 | **passed** |
| tamil | N = 1: 0.459 | 0.612 | (b) p = 1.0: 0.459 | 44 / 44 of 82 | 1.0 / 1.0 | **refuted** |

All figures, the marks and what they do not say: [HYP-7, as run](../research-track/hyp-7-where-a-list-ends.md#as-run).

### For the maintainer: what the run supports

*Added 24 December 2026. **Nothing is decided here.** Names, steps, default and whether anything ships are his.* The judged halves, the whole list, `content`. "Lost all" is the number of questions whose last right result was held back. "Uncut" lists held 98.6, 72.6 and 67.2 results on average.

| Step | Set | Rule the run would use | Lost all, cut / fixed number | Right results kept (recall) | Results kept, cut / fixed number | Does the promise hold? |
| --- | --- | --- | --- | --- | --- | --- |
| `none` | all | none | 0 | all | all | Yes, by its nature |
| `broad` | product | (b) p = 0.6 | 5 / 2 of 164 | 0.914 | 70.9 / 75.3 | No |
| | text | (eb) p = 0.3, q = 0.1, `asked` | 5 / 2 of 72 | 0.927 | 25.6 / 39.7 | No |
| | tamil | (eb) p = 0.1, q = 0.1, `held` | 3 / 4 of 82 | 0.963 | 46.1 / 44.7 | No |
| `balanced` | product | (b) p = 0.65 | 7 / 4 of 164 | 0.875 | 62.1 / 58.6 | Not decided |
| | text | (eb) p = 0.9, q = 0.3, `held` | 25 / 31 of 72 | 0.572 | 1.5 / 1.0 | Yes |
| | tamil | (b) p = 1.0 | 44 / 44 of 82 | 0.457 | 1.0 / 1.0 | No: it is N = 1 |
| `strict` | product | (b) p = 0.8 | 18 / 24 of 164 | 0.636 | 36.2 / 8.0 | Harm yes, "few" no |
| | text | (c) g = 0.3, B = 0 | 7 / 8 of 72 | 0.861 | 40.6 / 16.4 | Harm yes, "few" no |
| | tamil | (c) g = 0.3, B = 0 | 8 / 15 of 82 | 0.902 | 37.1 / 17.8 | Harm yes, "few" no |

- **No step has one rule for all three sets.** A single field that means one thing for every library is not supported by this run.
- **`balanced` is not a gentle step.** On text and Tamil it means one or two results, and 35 and 54 of 100 questions lose every right one *(arithmetic)*. The step names do not say that. *(On two sets `strict` lost far fewer than `balanced`: 7 against 25, and 8 against 44.)*
- **The unit of (e) is not supported as a reason to change the engine:** where (eb) was named for `balanced`, (b) alone gave the same results on the judged half.

## What it needs

- ~~The run of HYP-7~~ *(made on 24 December 2026; step 2 of [S8-T19](../../tasks/S8-T19.md))*. For a rule that could be proposed: new judged questions, since the judged halves of these three sets have now been seen in totals.
- For (e) and (eb): **the unit, which the engine does not give today.**
- The answers to [VQ-359 to VQ-364](../open-questions.md).

## What was refused

| Idea | Why |
| --- | --- |
| On by default | A default request answers as before; and what is measured is open *(24 December 2026)* |
| A least score as a plain number | A score has no meaning from one question to the next. Elasticsearch's old manual says it mostly makes no sense |
| A trained cut | It needs judged questions of the host's own kind, and a model in the engine |
| A percentage shown to people | Lucene and Xapian both warn of it |
| A share of the full bound of [SPEC-SCORE-12](../spec/05-scoring.md), titles and all | Its title part is large and seldom reached, and differs by question. The text's part alone gives the same rule as the unit here, 2.2 times as large |
| Each part of a tree cutting by its own best, **as the only cut** | It sends too many of a weak part, so the asker must cut once more ([above](#a-tree-of-indexes)). *(Corrected 24 December 2026: as a first step to save sending it is safe, and not refused.)* |

## Weakest point

One rule and three steps for every kind of library. Notes, products and a shelf of Tamil texts may each want another, and the three sets cannot say what a fourth would want. *(24 December 2026: the run bears this out. Each set named another number, and for `strict` the kinds differed too.)*
