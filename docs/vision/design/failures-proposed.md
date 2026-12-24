# Failures the design adds

**Status: Proposed.** Part of the [design](README.md). Rows to join the [failure register](../failure-register.md) if the design is accepted; the ids `F-P…` are temporary. "Class" as there: how bad, how likely.

| Id | What could go wrong | How it shows | What stands against it | What stays | Part |
| --- | --- | --- | --- | --- | --- |
| F-P01 | Two scoring loops remain beside the plan and drift apart | `content` and `both` give one passage two scores | One loop, `leaf.run`; a test compares both callers for every question | The old readers of `import-json` keep a dense path as a reference | [a](plan-and-scoring.md) |
| F-P02 | The digest of scores is equal because it covers too little | A phone and a server differ on a rare length or count | The digest set is generated over the range of counts and lengths, not only taken from questions | It proves the machines tried, no others | [a](plan-and-scoring.md) |
| F-P03 | A kept file is pruned while a kept generation still names it | A reader that has read `MANIFEST` cannot open the list | `kept` in `meta` lists each kept generation's files; test through ten generations | More than eight generations kept: refused, as now | [b](store.md) |
| F-P04 | A `derived` section describes an older state | Wrong bounds or counts, silently | An older writer copies no unknown entry; each section repeats the generation it was made for in its header, and a reader compares | A writer with a fault of its own | [b](store.md) |
| F-P05 | A new kind gets the wrong class | An old reader ignores what it should have refused | Rule: *if ignoring it can change an answer, it is `required`; if losing it loses data, `kept`*. Checked in review and by the test library that knows one kind less | Human error | [b](store.md) |
| F-P06 | The host trims while a question runs | A question fails or reads freed memory | Trim skips what is pinned; each question pins what it reads | Under constant load nothing is freed | [c](memory-and-handle.md) |
| F-P07 | A budget is set so small that the engine is slow and nobody knows why | Common words decoded again for each question | The report of a question shows cache misses; the status shows the budget | | [c](memory-and-handle.md) |
| F-P08 | Joining neighbours crosses into text the question had no right to | A passage shows lines of another right | All passages of a file share its labels; the join takes only stored passages of the same file, and tests the right again | Rights finer than a file do not exist here | [d](evidence.md) |
| F-P09 | A model reads "nothing found" where the budget was too small | It answers "there is none" | The pack says `left_out` and why; the sentence for the model is made by rule | The model may not heed it | [d](evidence.md) |
| F-P10 | A field is declared as text at first and as a number later | Filters miss old records | A field's type is fixed for the life of an index; a change needs a new index and a switch | | [e](commerce.md) |
| F-P11 | Facet counts are taken after the cut to k | "Red 12" where 1,204 exist | Counting happens in the walk, before the bounded top; test against a full count | | [e](commerce.md) |
| F-P12 | Two libraries on one phone hold the same relative path, and one hides the other as a double | A file is never found | A double needs the same path **and** the same content hash; the other place is named in `also_at`. Never by path alone | Equal path and equal text in two libraries show once | [f](several-indexes.md) |
| F-P13 | One index of several changes between plan and run | Weights and lists from different states | Handles keep their generation; the answer names each | | [f](several-indexes.md) |
| F-P14 | Corrections for removed passages drift from the truth | Scores slowly differ from a fresh index's | The correction is worked out from the removed text itself; every merge drops it; test against a fresh index after 1,000 random changes | | [g](small-writes.md) |
| F-P15 | The table of paths names a kernel that crashes on a new processor | The process dies in the self-check | Features are asked of the system first; the plain path runs until the check has passed; `off` always works | A processor that lies about itself | [h](machine.md) |
| F-P16 | A thread count from the host is higher than the memory allows | Killed by the phone's system | The number of threads is cut by the memory budget first | | [h](machine.md) |
| F-P17 | The host's transport delivers an answer twice or out of order | A partition counted twice | Each request has an id; the node's record of it takes one answer | | [i](instance-among-others.md) |
| F-P18 | A leaf stops on its budget and its partial list looks whole | A good result is missing with `exact: true` | A stop by budget marks the partition `partial` with the best score it might still have had | | [i](instance-among-others.md) |

## Weakest point, by its author

These rows come from thinking about the design, not from using it. The register's most useful rows so far came from the project's own accidents.
