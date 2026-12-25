# A cut in the engine: where it would sit (parts a, d, f and j)

**Status: Proposed. Nothing here is approved or built, and nothing was timed.** Written on 24 December 2026 for [S8-T25](../../tasks/S8-T25.md), before [HYP-7](../research-track/hyp-7-where-a-list-ends.md) has run and without sight of any result. What a cut is, its steps and their promises stand in [where a list ends](where-a-list-ends.md). This page says where in today's code each kind of rule would go, so that the work can be filed as soon as the run names a rule. If HYP-7 fails, this page is not needed.

**How to read it.** *(Code)*: read in the engine's source on this branch. *(Reasoned)*: worked out from that code, not run. No cost here was measured.

## The short answer

1. **Every rule can be applied without a new index format.** No format step is needed for any family. *(Code)*
2. **Five of the seven kinds need only the scores of the ranked list:** (a), (b), (c), (d) and (f). Two need one more number, the *unit*, which is what the question is worth: (e) and (eb).
3. **The search does not get longer.** Under word search the engine already scores every passage that matches. What differs is how many *ranked results* the rule must see.
4. **(c), (d) and (f) give another end when the list has another length.** HYP-7 judges them on lists of up to 100. To do what was judged, the engine must rank up to 100, also for a caller who asks for 5. (a), (b), (e) and (eb) need no more than the caller asked for.
5. **Under `both` there is no unit,** in today's engine or in the run. If (e) or (eb) is named, `both` has no judged cut.
6. **The unit is easy to get wrong.** A plain sum of what the scorer holds counts some words twice, and can tell an asker that a hidden file holds a word ([below](#the-unit-if-e-or-eb-is-named)).

## Challenged first: what a caller can do today

**With today's engine and no change,** a caller asks for `top_k` 100 with `retrieval_mode` `lexical` and cuts by hand: under `content` on `ranking.lexical.score`, under `both` on `score`. Rules (a), (b), (c), (d) and (f) can all be done so, exactly: the answer writes the full value of each score. So **for these five, a cut in the engine adds no new power.** What it adds:

| | By hand, today | In the engine |
| --- | --- | --- |
| Texts written and sent | up to 100, then thrown away | only those kept |
| The same rule in every host | each writes its own | one |
| Ties, copies, further passages of a file | each host must think of them | one rule |
| "7 were held back" | the host must say it | the answer says it |
| The unit | **not in the answer** | known |

**What the engine knows and a caller does not:** how many passages the asker may see, and how many of them hold each word. Without these no one can say what the question is worth. Today's warnings give a hint and no more. `query_term_unmatched` names a word that no passage holds. It does so under `content` also when a *title* holds the word *(code: `resolveTokensTraced`)*.

**One gap for the command line:** `searchd query --json` writes only the place-based score, so its caller cannot cut by hand. `searchd evidence` writes the lexical score. *(Code: `answerQuery`, `answerEvidence` in [`cli.zig`](../../../zig/src/interfaces/cli.zig).)*

**So, if a five-of-seven rule wins,** the honest alternative is a page that tells hosts how to cut, and no change of the contract at all. The case for the engine is then sending less, and one rule for all.

## What happens in a search today

*(Code. All under word search, `retrieval_mode` `lexical`.)*

| Step | `content` | `both` |
| --- | --- | --- |
| 1. Who may see what | [`scope.zig`](../../../zig/src/core/scope.zig) `visibleCollection`, `documentFrequency` | the same rights, inside [`filename_field.zig`](../../../zig/src/core/filename_field.zig) |
| 2. Words, forms, near spellings | [`engine.zig`](../../../zig/src/core/engine.zig) `queryTraced`, then `computeGroups` and `fuzzy.scorerTerms` | `bothGroups`, `scoreQuery` |
| 3. Score **every** matching passage | [`hybrid.zig`](../../../zig/src/core/hybrid.zig) `searchSparseTraced`, with `SparseScorer` of [`postings.zig`](../../../zig/src/core/postings.zig) | `scoreQuery` |
| 4. Keep the best `candidate_k` in order | `BoundedTop` | `rankChannels`, `merge` |
| 5. Join copies; further passages of a file | `queryCollapsed`, if asked for | `arrange`, `walk`: copies first, then further passages |
| 6. First `top_k` | end of `searchSparseTraced` or `queryCollapsed` | `walk` |
| **7. The cut would sit here** | [`service.zig`](../../../zig/src/ops/service.zig) `searchKnowledgeTraced`, before the evidence is made | after `queryFieldsTraced` returns, before [`filename_response.zig`](../../../zig/src/ops/filename_response.zig) writes |
| 8. Fetch and write text, find copies | `searchKnowledgeTraced`, `setCopies` | `filename_response`, `hitCopies` |

**The rule itself** would be one function in one new core file, `cut.zig`: scores in, unit in if needed, `k` out. It reads no index, opens nothing and allocates at most a small fixed amount. All callers use it, the command line too, which has its own path (`contentResults`).

**Arithmetic.** The engine's scores are 32-bit. The registration reads them from the answer and works in 64-bit. The answer writes the widened value, so a function that widens first gets the same numbers *(reasoned)*. (b), (e) and (eb) are then one multiplication and comparisons, the same on every machine. **(d) needs `ln` and `exp`,** whose last bit may differ between systems, so two devices could end a list differently when a value lies exactly on the edge *(reasoned)*. The engine would need its own `ln` and `exp`, as [part a](plan-and-scoring.md) plans for the logarithm.

## Each kind of rule

*n* is the number of results the rule looks at, at most 100. "Ranked" means kept in order after scoring; **all matching passages are scored for every rule, and today too.**

| Rule | Must know | Known where | Must be ranked before it can decide | Cost *(reasoned)* |
| --- | --- | --- | --- | --- |
| (a) number *N* | *N* | in the request | `min(N, top_k)`. It is a smaller `top_k` | none |
| (b) share of the best | first score, each score | step 6 | `top_k` | one pass |
| (c) largest gap | **all** scores of the list, and its length | step 6, longer list | **up to 100, whatever `top_k` is** | one pass; longer list |
| (d) Surprise | **all** scores, 10 at least | step 6, longer list | **up to 100** | 81 tries of a curve on *n* scores for each fit, and as many fits as its trimming asks for; some hundred fits at the most. **The only rule whose own work may be felt** |
| (e) share of the unit | each score, the unit | scores: step 6. Unit: **step 2, worked out nowhere today** | `top_k` | one pass; one logarithm for each word |
| (eb) both shares | first score, each score, the unit | as (b) and (e) | `top_k` | as (e) |
| (f) jumps | first and **last** score, all between, *n* | step 6, longer list | **up to 100** | one pass; longer list |

**Memory** *(reasoned from the record `hybrid.Result`)*: a ranked result is about 100 bytes, so 100 of them are about 10 KB. With `candidate_k` at its default of 100 the best 100 are already held in step 4; only the list handed back is shorter. Text is fetched only for results that are returned.

**The unit's memory** is a few counts for each word of the question, which stand there already.

### Why (a), (b), (e) and (eb) do not care about `top_k`

Each result passes or fails by its own score, the first score and the unit. None of these moves when the list is made longer. So the end for `top_k` 5 is the end for `top_k` 100, or 5 if that comes first.

### Why (c), (d) and (f) do

(c) looks for the largest gap *in the list*; a longer list may hold a larger one. (f) divides by the list's last score and its length. (d) fits a curve to all scores, and **with fewer than 10 it keeps everything.** The default `top_k` of `search_knowledge` is 5 *(code: `parseSearch`)*. So by the default, (d) on the caller's own list would never cut anything.

**What an engine would do:** rank `max(top_k, 100)`, let the rule name `k` there, and return the first `min(k, top_k)`. With `collapse` the walk must go on until it has 100 *different* passages. The C interface makes room for `min(top_k, documents)` results *(code: `queryImpl` in [`abi.zig`](../../../zig/src/interfaces/abi.zig))*; that room would have to grow.

> **The registration and the design page do not agree here.** [Where a list ends](where-a-list-ends.md) says that the cut works on a list "already at most `top_k` long", and that matches behind `top_k` are not in `looked_at`. HYP-7 decides on lists of up to 100. For (a), (b), (e) and (eb) both come to the same results. For (c), (d) and (f) they do not. The registration also counts each cut "once more on its first 10", and does not say whether the rule is then run anew on 10 scores or its end for 100 is cut to 10. For the same three rules these are two different things. **This must be settled before one of the three is built** ([VQ-366](../open-questions.md)).

## The unit, if (e) or (eb) is named

**The definition** is that of HYP-7 and S8-T22. For each different word typed: if some passage the asker may search holds it, or a form that counts as it, its weight in the score, `w × ln(1 + (N − d + 0.5) ÷ (d + 0.5))`. *N* is the number of passages, *d* the number that hold it, *w* is below 1 for a near spelling. If none holds it, `ln(1 + (N + 0.5) ÷ 0.5)`. `held` is the sum of the first kind, `asked` the sum of both.

**Where, under `content`:** in `queryTraced`, once the groups are made and before titles come in. There stand the count of passages, the frequencies and the groups, all for what this asker may see. **The weights do not stand there:** `scoring.bm25Contribution` works the logarithm out again at each passage. So [where a list ends](where-a-list-ends.md) says a little too much with "whose weights the engine has already". It has the counts; each word needs one logarithm. After step A2 of [part a](plan-and-scoring.md) the weights stand in the plan, and `held` is a sum.

**How it comes out:** through the optional `hybrid.Trace`, which already carries what was found out about each word. Worked out only when asked for.

### Four readings, and what an engine must do

| Reading | What today's code does | What a built engine would do |
| --- | --- | --- |
| **A path prefix changes which forms take part** (S8-T22). It leaves *N* and each word's own *d* alone. But forms and near spellings join only if a passage *inside the prefix* holds them. So a group's *d*, and the unit, move with the prefix | `fuzzy.Context.heldInScope` and `fold.compute` look inside the prefix; `scope.visibleCollection` does not | Take the unit from the very groups that made the scores. It then moves with the prefix as the scores do. **Open:** is a word that stands only *outside* the prefix held? The registration has no prefix and is silent ([VQ-368](../open-questions.md)) |
| **A unit of 0 with results.** Only a title holds the words. `held` is 0, `asked` is not | `Titled` finds results that no passage's text matched | Never divide by the unit; compare `score ≥ q × unit`. With `held` 0 everything passes. With `asked` the list may end empty. Both follow from the registered rule and should be tests |
| **Ordinary words the library lacks.** The engine has no list of ordinary words. One that no passage holds gets the *largest* weight of all, so `asked` grows much with a word that means little | `noteUnmatched` treats all words alike | Nothing: a list of such words would be another rule than the judged one, for each language. **Stays open;** the run compares `held` and `asked`, and its answer applies to its own sets |
| **Near spellings.** A near spelling may be another word altogether. It then counts as held, at its lower weight | `fuzzy.scorerTerms` | The same as the scores: the unit must not know better than the score. The harm by such words stays open |

### Two traps in the code

1. **A word counted twice.** Only a *folded* group takes the plain word out of the scorer. A near-spelling group does not. S8-T22 found this with a prefix: a word that stands only outside it keeps its plain entry *and* gets near spellings. By reading, **the same happens when rights hide the word:** if only passages the asker may not see hold it, the entry stays with a count of 0 beside its near spellings. Scores are right, since that entry finds nothing. A sum over the entries would be wrong. **One weight for each different word typed,** never one for each entry. The trial patch of S8-T22 is not to be taken over; the definition is.
2. **A hidden word betrayed.** An entry with count 0 is in the dictionary because someone else's file holds the word. If it went into `held`, an asker could see from the number that the word exists in a hidden file. It must count as *held by none*, just like a word in no dictionary.

**A third, of speed.** An edit near `queryTraced` can make the compiler choose a slower form of the whole search; S6-T27 saw 3.5 to 10 % *(measured there, on a Mac; it stands in a comment of `queryCollapsed`)*. So the unit gets a function of its own, never inlined, called only when a cut asks for it.

### Under `both`

There is no unit today and no definition judged for one. `score` is there the best passage *plus* a title part, and with a prefix `both` counts passages inside the prefix only, where `content` counts all ([VD-50](../decisions.md)). If (e) or (eb) is named there are three ways: refuse the setting by name under `both`; use another judged rule there, with the answer naming it; or invent a unit and judge it first. **Recommended:** the first ([VQ-367](../open-questions.md)).

## What is common to all rules

| With | The cut |
| --- | --- |
| **`top_k`** | stays the ceiling. A cut never lengthens a list. A tie that `top_k` itself parts stays parted, as today |
| **`candidate_k`** | comes before it, unchanged. The interfaces refuse one below `top_k`. A rule that looks at 100 needs at least 100 here too, without the caller having to say so |
| **`collapse`** | comes after it. Joined copies are one result with one score. Copies are then looked for only for the results that are kept, which saves work |
| **`per_file`** (only under `both`) | looks only at each file's first result. Further ones go or stay with it. `walk` marks them with `same_file_rank`. `top_k` may already have ended the list inside a file. (The drawing in [where a list ends](where-a-list-ends.md) has "per file, copies"; the code joins copies first) |
| **Path prefix, roots, labels** | come before it. What they hide is in no count, `looked_at` included |
| **Evidence budget** | comes before the packing: after step 3 of [the packet](evidence.md#the-steps), for each question alone. Held-back results get their own count beside `by_budget`. Nothing of this is built |
| **Ties** | never parted, except by (a) |

**What it does not cover.** Three things are refused by name in the first form:

- **A search in which a vector is used,** alone or joined with words. A joined list has scores made of places only, and HYP-7 did not look at one. Mind the default: `retrieval_mode` is `hybrid` unless the caller says otherwise, also where no index has vectors *(code)*. If the *word* `hybrid` were refused, nearly every plain request with a cut would fail. **Refuse only when a query vector takes part.** Without one, `hybrid` ranks by words alone, in the same order. Over MCP a caller can give no vector at all *(code: `runTool`)*, so there nothing would be refused for this reason ([VQ-369](../open-questions.md)).
- **`filename`.** Not judged.
- **`find`, `scan` and the lists of files.** They are not ranked.

### What the answer says

Two numbers are easy to mix up when the rule looks at more than it returns. Proposed, and good for all rules:

```json
"cut": {"step": "balanced", "rule": "…", "values": {},
        "looked_at": 100, "kept": 12, "held_back": 88, "best_held_back_score": 2.41}
```

*(Invented numbers, here for a rule that looks at 100.)*

- `looked_at`: ranked results the rule saw. At most `top_k` for (a), (b), (e), (eb); up to 100 for (c), (d), (f).
- `kept` + `held_back` = `looked_at`, always.
- **`results` holds the first `min(kept, top_k)`.** If `kept` is 12 and 5 came back, then `top_k` ended the list and not the cut. That is worth knowing: asking for more would bring more.
- With further passages of a file the three numbers count *files' first results*, not rows.
- For (e) and (eb) `values` names the unit and which one it is, if [VQ-361](../open-questions.md) allows it.

**When nothing passes:** `results` is empty, `kept` is 0, `held_back` above 0. That is not an error. When nothing matched, all three are 0. A caller tells the two apart by `held_back`, and a person by two different sentences. Only (d), (e) and (eb) can empty a list that had results. `answer_policy` and the warnings stay as they are.

## The setting on each interface

**All of this is the maintainer's to decide:** the name, the steps, the default ([VQ-359](../open-questions.md), [VQ-360](../open-questions.md)). Proposed there: a field `cut` with `none`, `broad`, `balanced`, `strict`; not given means `none`.

| Interface | Request | Answer | Where in the code |
| --- | --- | --- | --- |
| **C** (`ss_query`) | `"cut": "balanced"` in `options_json`; another value: an error that names the four | `cut` at the top level; `request` repeats the setting **only if it was given** | `QueryOptions` in [`abi.zig`](../../../zig/src/interfaces/abi.zig), `writeRequestFields`, [`report.zig`](../../../zig/src/ops/report.zig) |
| **MCP, JSON-RPC, HTTP** (`search_knowledge`) | a field `cut` in the arguments | the same `cut` | one reader and one writer for all three: `parseSearch` and `writeSearchResultTail` in [`ops.zig`](../../../zig/src/ops/ops.zig) |
| **Command line** (`query`, `evidence`, `search`) | `--cut balanced` | with `--json` the same `cut`; else one line for a person after the results | [`cli.zig`](../../../zig/src/interfaces/cli.zig), beside `--per-file` and `--collapse` |

- **`none` given and nothing given** return the same results. Proposed: only *nothing given* is byte for byte today's answer; `none` given may be repeated in `request` on the C interface, and brings no `cut` block.
- **An older engine refuses the field:** each of these readers rejects a name it does not know *(code)*. So a host never takes an uncut list for a cut one. It must look at the contract's version before it asks.
- **The version:** an added optional field, as `per_file` and `collapse` were. That was a minor step, to 2.13.0; this would be the next, 2.14.0 at this branch's state. No `format` step. The schemas that change are those of the request and of the tool's result, which lets no unknown field through. (`contracts/search-tool.schema.json` would let one through at its top level; it should name the field all the same.)
- **A named step is tied to a rule and its numbers.** If a later release changes them, the same request ends elsewhere. The answer names the rule and its values, so this can be seen. It should stand in the notes of each release.
- **Each step may have a rule of another kind.** HYP-7 allows it. The function takes *(rule, numbers)*, and one table turns the step into these. If only one step needs 100 ranked results or the unit, only that step pays for it.

## A tree of indexes

Today two scores from two indexes cannot be compared: each index weighs words by its own counts. So **no rule but (a) means anything over parts until all parts score by one plan** ([part f](several-indexes.md)). For that must be summed: the passages the asker may see, their total length, how many hold each word and each form, and the same for titles. The near spellings must be chosen after the sum. All this is needed for the scores, with or without a cut.

| Rule | Beyond comparable scores | May a part leave results out itself? |
| --- | --- | --- |
| (a) | nothing | yes, behind its own *N*th |
| (b) | nothing: the best score is that of the joined list | **yes, safely, by its own best.** Its best is never above the best of all, so what falls under `p ×` its own best falls under `p ×` the best of all too. What it sends may still be too much, so the asker cuts again |
| (c), (d), (f) | nothing, but each part must send its first 100, or all it has | no |
| (e) | **the unit, once, at the asker, from the summed counts.** Never a sum or a mean of the parts' units | yes, by the unit in the plan |
| (eb) | as (e) | yes, by either half |

- **(a), (b), (c), (d) and (f) need nothing from the parts but their lists;** (e) and (eb) need the summed counts, which the plan holds anyway.
- [Where a list ends](where-a-list-ends.md) says that a part cutting by (b) would hide good results of a strong part. By the line above it hides none that the joined list would keep; it only sends some too many. *(Reasoned; holds only with one plan for all parts.)*
- A part that leaves results out must send how many, or `held_back` is wrong. How many it *looked at* is then a sum over parts, and no longer the length of one joined list. This is not solved here, so the first form is: **only the asker cuts.**
- **A part that does not answer** changes the end for every rule but (a) and (e) with a fixed plan. The answer already says who was missing.

## What would be built, in order

**The one open choice is the rule,** marked ◆. Sizes: S is up to a day's task here, M two or three times that, L more. *(Guesses.)* Each task is one builder, one tester and one merge.

| | Task | Size | Touches | Tested by | Measured |
| --- | --- | --- | --- | --- | --- |
| **1** | **The rule as a function** ◆ | S; M for (d) | new `zig/src/core/cut.zig`, its line in the core's public names, tests | The worked examples of HYP-7; ties; 0, 1 and 2 results; all equal; every list of a small random set against the registered Python, `k` equal in all | nothing: it is not called yet |
| **2** | **The unit** ◆ *only for (e), (eb)* | M | `engine.zig`, `hybrid.zig` (`Trace`), a function of its own | Against the definition worked out by hand on a small invented library: a word given twice, two forms of one word, a near spelling, a word in a title only, a prefix, roots, labels. **A word only in a hidden file gives the same numbers as a word in no file.** | Speed with the setting off |
| **3** | **The cut in the search** | M | `service.zig`, `filename_response.zig`, `cli.zig`'s own path. For (c), (d), (f) also the longer list, and the room in `abi.zig` | Results are the beginning of the uncut list, each byte equal; `collapse`, `per_file`, `both`; refused by name: a vector, `filename`, and `both` for (e), (eb). For (c), (d), (f): the same end for `top_k` 5 and 100 | Speed off; speed on, at `top_k` 5 and 100 |
| **4** | **The setting and the answer** | L | the three interfaces, the contract files and version, the header, the Python reference, the Dart binding, the pages that describe them | Every interface gives the same `cut`; wrong values refused in the same words; **not given: every byte as before,** over the whole set of recorded answers; schemas checked by program | Size of the library |
| **5** | **The proof** ◆ *(the step's numbers)* | M | no engine code; the judged run once more with the built engine, the measured page | The engine ends **every** list of the judged sets where the registered program does. The promises of each step hold; one that does not is not offered | Off: speed not moved, by the rule for a release. On: time and bytes of the answer |

**Rules for all five**

- **Speed with the setting off must not move.** Timed on the shipped library, not a test build, against the build before, with size controls that bracket the change as S6-T27 had them. Tasks 2 and 3 are the ones at risk. One that slows the plain search stops.
- **Order:** 1 and 2 can run side by side. 3 needs both. 4 needs the maintainer's yes to the name, the default and the version. 5 is last, and nothing is released before it.
- **What may be prepared before the yes:** 1 and 2 change no answer.
- **Step A2 of [part a](plan-and-scoring.md)** rebuilds the place where the unit is made. If A2 comes first, task 2 is S. If not, A2 takes the unit over with its tests. Neither has to wait.
- **A phone gets it** with the next step of its engine, and pays nothing while it does not ask.

**What each result of the run would mean for the plan**

| HYP-7 names | Tasks | Must be answered first |
| --- | --- | --- |
| nothing | none | |
| (b) | 1, 3, 4, 5. **The smallest** | VQ-359, 360 |
| (c) or (f) | the same, 3 with the longer list | also VQ-366 |
| (d) | the same, and an own `ln` and `exp` | also VQ-362, 365 |
| (e) or (eb) | all five | also VQ-361, 362, 366, 367 |

**Later, not in this plan:** the packet of evidence, a tree of indexes, vectors, `filename`, a number beside the steps.

## What could go wrong

| What | What stands against it |
| --- | --- |
| The engine's rule and the judged rule differ by a hair | Task 5: every list, `k` equal |
| The plain search gets slower though nobody asked for a cut | Own function, called only when asked; timed on the shipped library |
| The unit tells of hidden files | The test with a hidden word, task 2 |
| A caller reads `held_back` 88 as "88 bad ones" | The sentence says *scored less*, never *not relevant* |
| An empty list is taken for "the library does not have it" | Two sentences, and `held_back` |
| A judged promise is read as one for every library | The promise names its sets |

## What it needs from the maintainer

Nothing now. If HYP-7 names a rule: the answers in the last table, among them the questions that came with this page, [VQ-366 to VQ-369](../open-questions.md), and a yes to a minor step of the contract.

## Weakest point

The page was made by reading. That (c), (d) and (f) need only a longer ranked list, that the unit fits in beside the scorer without cost, and that scores in the answer and in the engine give the same end, is reasoned and was not tried. The likeliest to fail is the promise on speed: S6-T27 saw the plain search slow down through an edit that did nothing for it.
