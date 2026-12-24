# Part 1. Scope, terms and levels of conformance

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

## 1. What this is about

Imagine a phone, a laptop and a small computer at home. Each holds its own notes, photographs' names and papers, and each can search them. This specification says what they must agree on so that one question can be put to all three, the three answers become one list, and that list is right.

It does not say how a phone stores its notes or what its search looks like. It says what goes **between** them, and what a number in an answer means. Someone who has never seen our program should be able to write their own, in another language, and have it join in. And they should be able to find out without asking us whether they did it right: by running the
[test vectors](vectors/README.md).

**A device alone needs almost none of this.** It searches, and it is done. Nothing here may make it wait for a network, or need one.

## 2. Words used

| Word | Means |
| --- | --- |
| **Instance** | One running search engine with its own data: on a phone, a laptop, a server |
| **Document** | One thing that can be found: a file, a mail, a product |
| **Passage** | A piece of a document, small enough to show. A result points at a passage |
| **Collection** | Documents described in the same way: which fields, which values. "Boots" in a shop, "Notes" of a person |
| **Partition** | A part of a collection that has one owner. A phone's notes are one partition |
| **Owner** | The one instance that may write a partition. Others may hold copies |
| **Plan** | A question with everything decided: words, weights, filters, order |
| **Weight** | How much a word counts in this question. Rare words weigh more |
| **Hit** | One result in a list |
| **Asker** | The instance that makes the plan and shows the answer |
| **Leaf** | An instance that searches its own partitions for others |
| **Merger** | An instance that passes a question on and makes one answer of many |
| **Coverage** | The report in every answer: what was searched and what was not |
| **Realm** | Instances that trust one authority: a family, an organisation |
| **Side value** | A value that changes often and apart from the document, such as a price |

MUST and MUST NOT mark what every instance has to do; SHOULD, what it does unless it has a good reason; MAY, what it is free to do.

## 3. How a rule is written

A rule has an address, such as `SPEC-MERGE-07`. It is one sentence. *Why* gives the reason, *Test* says how one finds out whether an instance keeps it. A test is a **vector** (an input and the one right output, [here](vectors/README.md)), a **test** of this repository by name, or the words "not testable by vector" with what is
done instead. A note such as `(assumes VD-03 as recommended)` means: the rule rests on a [decision](../decisions.md) the maintainer has **not** taken.

## 4. Roles

An instance has one or more of four roles. What each must do:

| Part | Alone | Leaf | Merger | Asker |
| --- | :---: | :---: | :---: | :---: |
| [2 Data](02-data-model.md) | yes | yes | names only | names only |
| [3 Text](03-text.md) | its own | the collection's | no | the collection's |
| [4 Plan](04-plan.md) | no | carry out | pass on unchanged | make |
| [5 Scoring](05-scoring.md) | no | yes | no | rule 07 of part 6, SHOULD |
| [6 Answer](06-answer.md) | origin | write | write | read and show |
| [7 Merging](07-merging.md) | no | rules 01 to 05 for its own partitions | all of the tree's | rules 07, 09, 10, 14 |
| [8 Messages](08-messages.md) | no | `hello`, `search`, `fetch`, `cancel`, `refusal` | the same, both ways | the same, asking |
| [9 Rights](09-rights-ownership-freshness.md) | labels | yes | pass on | yes |
| [10 Hardware](10-hardware.md) | yes | yes | yes | yes |

**SPEC-SCOPE-01.** An instance in the role *alone* MUST be able to index, search and show its own documents without any other instance, message or network.
*Why:* the network adds and is never required; this is the first principle of the vision.
*Test:* not testable by vector: the implementation's own suite, run with the network off.

**SPEC-SCOPE-02.** A *leaf* MUST answer `hello`, `search`, `fetch` and `cancel` for the partitions it holds, or refuse with a code of part 8.
*Why:* with these four, others can use it. Everything else is an option.
*Test:* the vectors of the kinds `tree` and `message`, by `test_every_vector`.

**SPEC-SCOPE-03.** A *merger* MUST do for a set of partitions what a leaf does for one, and MUST look the same to the one who asks.
*Why:* then a tree can have any depth, and no one need know its shape.
*Test:* the vectors of the kinds `tree`, `cover` and `children`, by `test_every_vector`; `test_any_tree_equals_one_sort`.

**SPEC-SCOPE-04.** An *asker* MUST make the whole plan before it sends it, MUST do the steps kept for it in part 7, and MUST show or pass on the coverage and the origin of what it shows.
*Why:* what the asker drops, no one sees.
*Test:* the vectors of the kind `pages`, by `test_every_vector`; what is shown is not testable by vector and is checked in the application.

**SPEC-SCOPE-05.** An instance MUST be able to refuse any question of another without giving a reason beyond the code.
*Why:* the owner decides what leaves the device, and "why not" can itself tell something.
*Test:* not testable by vector: every code of part 8 is allowed at any time, and a reviewer checks that no rule takes that away.

**SPEC-SCOPE-06.** An application and the engine inside one instance MAY speak to each other in any way they like; parts 4 to 9 bind only what passes between instances.
*Why:* a lone device should not pay for a network it does not use; INV-01 to INV-11 govern the engine and stay as they are.
*Test:* not testable by vector: it limits the text and not a program.

## 5. Options

| Option | Brings |
| --- | --- |
| `values` | Filters, order and groups by declared values |
| `facets` | Counts per value |
| `vectors` | Lists of nearest vectors |
| `router` | Cards of partitions, and choosing whom to ask |
| `copies` | Holding another owner's partition |
| `signed` | Signatures over fetched text and changes |
| `segments-v1` | Copying our index files. **A name only; not written** |

A card may name the first six. `segments-v1` is a name kept for later, and a card that names it is refused.

**SPEC-SCOPE-07.** An instance MUST refuse, as `cannot_run_plan`, a plan that needs an option it did not declare, and MUST NOT declare one it has not passed the vectors of.
*Why:* a filter that is not understood must never be skipped.
*Test:* V-PLAN-029, V-PLAN-044; the second half by the suite's report.

**SPEC-SCOPE-08.** A claim of conformance MUST name the roles, the options, the version of the suite and the scorings, and MUST come with the report of the run.
*Why:* "conforms" alone says nothing anyone can check. Example: "leaf and merger, `values`, `facets`, `bm25-w1`, suite 0.3".
*Test:* not testable by vector: the report is the proof.

## 6. The vision's principles, as rules

| Principle | Rules | Testable? |
| --- | --- | --- |
| 1 A lone instance is complete | SCOPE-01, SCOPE-06 | With the network off |
| 2 Same plan, same data, same answer | SCORE, MERGE-11, ANSWER-13, HW-01 | **Yes**, on messages alone |
| 3 Nothing is missing in silence | ANSWER-09 to ANSWER-17, MERGE-16 | The sum yes; the honesty of the sender no |
| 4 Every result keeps its origin | ANSWER-04 to ANSWER-08, DATA-15 | Yes |
| 5 Rights before ranking, where the data is | RIGHTS-01 to RIGHTS-04 | Yes, byte for byte |
| 6 The owner decides; the default is nothing | SCOPE-05, RIGHTS-05, RIGHTS-13 | In part |
| 7 One owner writes | RIGHTS-09, RIGHTS-10 | In a trial network |
| 8 Work has a limit | PLAN-22, MSG-03, MSG-14, MSG-16 | Limits yes; memory and battery no |
| 9 Finding and answering stay apart | none: no message carries an answer made by a model; RIGHTS-16 | By reading the schemas |
| 10 Built by proof | VERS-06 | No: it is a rule for people |
| 11 The rules are open | this folder | By a second builder |

**Principle 3 meets the rule of no trace.** Nothing may be missing in silence, and yet a hidden document must leave no trace, not even in the report (SPEC-RIGHTS-04). Principle 5 itself says only that rights come before ranking, so the two principles do not contradict each other to the letter; principle 3 and that rule do. This draft settles it in SPEC-ANSWER-16: an answer says that the asker's rights *may* leave something out, always when they may, and never that something *was* left out.
Principle 3 would have to be worded so. That is the maintainer's to decide ([VD-37](../decisions.md)).

Principles 9 and 10 cannot be made into testable rules for a message. They bind what we build and how, not what goes over the wire.

## If a decision is taken otherwise

**VD-01** (is this the direction?) carries the whole folder. If a network is not wanted, parts 5, 10 and the vectors of scoring still help: they make one device's answers the same on every machine.

## What changed from the outline

The ladder L0 to L4 is gone. It made a router out of whoever wanted to be a holder of copies. A phone that only asks, and a server that only merges, had no step at all. Roles and options can be combined freely, and the asker, who has the most rules to keep, is now named.

**Weakest point, by its author.** Four roles and six options make many combinations, and only a few will ever be tried. A claim that names a rare one deserves doubt.
