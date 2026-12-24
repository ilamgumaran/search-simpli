# Tests by failure

**Status: Proposed.** Every row of the [failure register](../failure-register.md), once: the test that would catch it, or why no test can and what is done instead. Data and pass mark of each test stand under its id in [by step](by-step.md). None of these tests exists yet.

**Counted:** 114 failures; 98 have a test, 16 have none.

## Answers that are wrong

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-01 | Scores from different rulers are compared | VT-SET-01 | differential | E1 | Weights made by one index alone, put into the join on purpose, break the equality |
| F-02 | The same document scores differently on two machines | VT-BITS-01 | equal bits | A2 | One digest on each target; a build with the platform's own logarithm in the kernel differs |
| F-03 | A level sends fewer than k | VT-SET-03 | property | E1 | Each level sends k; a build that sends half is caught |
| F-04 | A step that depends on the whole list runs inside the tree | VT-SET-03 | property | E1 | The same question through several shapes of tree |
| F-05 | Doubles or caps push out real results | VT-VALUE-08 | property | D5 | Doubles and a cap over random groups, the second cap at the asker |
| F-06 | One document counted lost, because its double was dropped with the better origin | VT-SET-04 | unit | E1 | The other place stands in `also_at` |
| F-07 | Leaf ignores a filter it does not know | VT-PLAN-01 | vectors | A2 | A filter nobody knows is refused |
| F-08 | Leaf expands words by its own dictionary, or runs another plan than it names | VT-PLAN-06 | differential | A2 | A leaf that adds a word gives a score its own counts do not give |
| F-09 | Stale counts | VT-NET-05 | simulator | H1 | Old counts at one asker: the lists of one plan still join, and the trace names the version. What it costs in ranking is VQ-07, not planned as a gate |
| F-10 | Fusing words and vectors at the leaf | VT-SET-02 | vectors | E1 | A leaf that joins words and vectors itself fails the vectors |
| F-11 | Approximate vectors lose the best passage | — | — | — | No approximate search is planned. The rule that would hold it: recall against the exact scan (INV-05) |
| F-12 | A narrow filter breaks the vector graph | — | — | — | As F-11: there is no graph a filter could break |

## Answers that are incomplete

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-13 | Part of the network did not answer and nobody says so | VT-NET-05 | simulator | H1 | Every sum of coverage, with any node silent |
| F-14 | A merger dies with its branch | VT-NET-05 | simulator | H1 | A merger killed after it has accepted: its branch is asked once more or counted |
| F-15 | A routing card is old | VT-NET-10 | property | H2 | Old cards: never `no`, and changed parts are asked |
| F-16 | "Unlikely to be good" used as "cannot match" | VT-NET-10 | property | H2 | "Unlikely" is counted as `not_asked` and never as `skipped` |
| F-17 | The map itself is incomplete | VT-NET-17 | simulator | H4 | A part joins and one map does not know it |
| F-18 | Partial answers become normal | — | — | — | A state of a running service. Watched there: the share of incomplete answers, with a target of the realm (VQ-21) |
| F-19 | Page two repeats or loses results | VT-SET-07 | property | E2 | Page two, with an update between |
| F-20 | Counts are taken as exact | VT-VALUE-06 | property | D3 | Joined counts carry the least and the most |

## Sources that are stale or hostile

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-21 | An old copy answers as new | VT-NET-13 | property | H3 | A copy cut off from its owner says its age and drops out of `max_age` |
| F-22 | A leaf invents scores | VT-NET-11 | simulator | H2 | Made-up scores and counts. Counts that fit a made-up text pass until the text is fetched |
| F-23 | Text stuffed with likely words | — | — | — | What is "stuffed" is a judgement about text. Instead: caps, realm weights, the share of first places for each source, looked at |
| F-24 | Planted text steers a language model | — | — | — | No known cure. Instead: text kept apart as quoted material, origins shown; the host's prompt read in review |
| F-25 | A merger drops what it dislikes | VT-NET-11 | simulator | H2 | A merger drops one leaf's results: found only when that leaf is sampled directly; the test measures how long that takes |
| F-26 | One party, many names | — | — | — | Who a person is cannot be tested in code. Instead: membership by the realm's authority |
| F-27 | Free riders | — | — | — | Behaviour of people over months. Instead: work given and taken, per member, watched |
| F-28 | A stolen device or key | VT-NET-08 | rights | H2 | Its two answers: a removed member and a key taken back are refused, a right ends by itself. The theft itself nobody notices |
| F-29 | A segment damaged or altered in transit or on disk | VT-STORE-08 | fuzz | B1 | Mutated files of an index; for copies in transit VT-NET-13 |
| F-30 | A crafted message or segment crashes many | VT-NET-04 | fuzz | H1 | Mutated messages to every reader |

## Privacy and rights

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-31 | The question itself is private | — | — | — | No promise is made (VD-18), so nothing is tested. Instead: few are asked, and no text in logs (F-38) |
| F-32 | Hidden documents leak through scores, counts or time | VT-RIGHTS-02 | rights | A2 | Hidden and absent give equal bytes but for the three things that move with any change (generation, sequence, digest); the time is only reported (VT-RIGHTS-03) |
| F-33 | Cards and counts reveal content | VT-NET-09 | rights | H2 | What a card tells of a hidden or rare word, listed for a reviewer |
| F-34 | A merger uses its own rights for another's question | VT-NET-08 | rights | H2 | A merger with more rights than its asker |
| F-35 | A right is withdrawn, a copy does not know | VT-NET-08 | rights | H2 | A right withdrawn, a copy with the old list: refuses when the right's life is over, not before |
| F-36 | "Something was hidden from you" is itself a secret told | VT-EVID-03 | rights | C1 | `possible` in both cases, and never more |
| F-37 | Erased data lives in a copy or a cache | VT-NET-13 | property | H3 | Text looked for in every file after `erased`; a device back after months |
| F-38 | Search text in reports and logs | VT-DOOR-01 | differential | A0 | The logs and reports of the whole run are searched for the words of the questions |

## Load and time

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-39 | One slow leaf holds all | VT-NET-05 | simulator | H1 | One node ten times slower than its share of time |
| F-40 | Retries multiply | VT-NET-20 | simulator | H5 | Attempts for each question counted under loss |
| F-41 | Hedges under overload | VT-NET-20 | simulator | H5 | The share of hedges as the load rises |
| F-42 | All answers arrive at once and packets drop | VT-NET-16 | real machines | H4 | All answers at one merger at once, bytes in flight under its bound; the simulator does not know packets |
| F-43 | Long queue of work no one waits for | VT-NET-20 | simulator | H5 | The age of what is worked on; expired work done is a fault |
| F-44 | Everybody wakes at once | VT-NET-20 | simulator | H5 | All nodes wake in one second |
| F-45 | One popular partition | VT-NET-20 | simulator | H5 | Half of all questions to one partition |
| F-46 | A question that is very costly | VT-NET-04 | fuzz | H1 | A plan as dear as the limits allow: refused or stopped by its budget |
| F-47 | Cost grows faster than data | VT-NET-01 | scale | H0 | **The main risk.** Counted without a network, long before phase 7; then VT-NET-19 |
| F-48 | Cards, membership and counts cost more than searching | VT-NET-19 | real machines | H5 | Bytes a node at rest for each day, by part, at ten sizes of realm |
| F-49 | Battery and data plan drained | VT-NET-14 | device | H3 | A week on two real phones |

## Time, partitions of the network, versions

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-50 | Clocks wrong | VT-NET-22 | simulator | H5 | Clocks off by hours, both ways |
| F-51 | The network splits | VT-NET-22 | simulator | H5 | A split in halves, then healing |
| F-52 | Two owners at once | VT-NET-22 | simulator | H5 | Two owners with a lower and with an equal term |
| F-53 | Slow member accuses healthy ones | VT-NET-22 | simulator | H5 | A slow node that suspects healthy ones |
| F-54 | Different versions answer | VT-NET-21 | compatibility | H5 | Three pairs of versions |
| F-55 | A bad version reaches all | — | — | — | How a release is given out. Instead: a small group first, and the way back tried in VT-PHONE-02 |
| F-56 | Upgrade forces all indexes to be rebuilt | VT-STORE-05 | compatibility | B1 | No old folder has to be rebuilt; the count of rebuilds is 0 |

## Storage and hardware

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-57 | Each small write rewrites everything | VT-STORE-09 | time | B1 | Bytes for one small change; the rest of it only with VT-SEG-04 |
| F-58 | Segments pile up | VT-SEG-03 | crash | G3 | Changes without a merge until the bound |
| F-59 | Disk full in a write | VT-STORE-07 | crash | B1 | A full disk at each write |
| F-60 | Tuning changes an answer | VT-MACH-01 | equal bits | F1 | Every setting, equal bytes |
| F-61 | A processor lies about a feature | VT-MACH-03 | unit | F1 | A feature that is claimed and wrong |
| F-62 | Tuning picks a worse path | VT-MACH-05 | time | F2 | Default and chosen path in turns; a chosen one that loses is dropped |
| F-63 | The system kills the app for memory | VT-PHONE-03 | device | B3 | Endings of the app counted before and after |
| F-64 | An index folder in a synced folder | VT-STORE-24 | unit | B1 | The warning, where the host names the folder. A file that has not arrived yet: the open refuses and removes nothing (VT-STORE-23). Two devices that write one index are not tried: the rule for the host stands |

## People and process

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-65 | We build a network nobody needed | — | — | — | Whether anybody needs it. Instead: a reason to stop at each step, and a named user before phase 6 |
| F-66 | The phone engine gets worse for the network's sake | VT-PHONE-01 | device | A2 | The four figures after every step that says "phone" |
| F-67 | The specification describes our code, not a protocol | — | — | — | Only a second program written from the text can show it (VD-10). Until then VT-CUT-02's third cutter is a small trial of one part |
| F-68 | A claim in these documents is wrong | — | — | — | Instead: readers of another model, sources opened, disputes written down |
| F-69 | Quality tuned to a test set | VT-QUAL-05 | quality | C0 | The held-out half is frozen and its outcomes are in no file; run at most twice |

## Added after the independent reading

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-70 | A device is restored from a backup, or moved to a new phone while the old one lives. Two instances have one key, term and sequence | VT-NET-22 | simulator | H5 | Two instances with one key and one term: the alarm is raised and neither overwrites |
| F-71 | A merger **sees** results it has no right to: keys, scores, origins, facet values | — | — | — | By its nature a merger sees what it joins. Instead: who may merge is a rule of the realm, and the trace names who did |
| F-72 | A merger or leaf uses the asker's signed right again, for a question of its own | VT-NET-08 | rights | H2 | The same right with a second question |
| F-73 | A member publishes **false word counts | VT-NET-11 | simulator | H2 | Counts a thousand times too high: held by the share one source may weigh |
| F-74 | A card claims to hold **every** word, so its owner is sent every question and can listen | VT-NET-11 | simulator | H2 | A card that claims every word: the limit on questions routed to one member |
| F-75 | A helper is broken into, or fails. It may serve 1,000 devices | VT-NET-18 | real machines | H5 | A helper killed. A break-in cannot be tried here: security review VT-NET-15 |
| F-76 | The realm's authority key is lost or stolen | — | — | — | A ceremony of people. Instead: written down, and practised once before a realm is opened to others |
| F-77 | Old maps make mergers hand work round in a circle, or two branches cover one partition | VT-NET-17 | simulator | H4 | A circle on purpose; one partition under two parents |
| F-78 | A sleeping iPhone's system accepts the connection and nothing follows | VT-NET-12 | real machines | H3 | A real iPhone that falls asleep in the middle; no simulator shows this |
| F-79 | Members use different vector models, or a model changes over weeks | VT-VEC-01 | vectors | C4 | Two models: refused, counted as `mismatch`, never joined |
| F-80 | An upper bound was rounded down | VT-PLAN-01 | vectors | A2 | The bounds' vectors; and with skipping built, the same questions with and without it |
| F-81 | A facet counts a document twice, or counts variants while the page shows groups | VT-VALUE-06 | property | D3 | Groups counted once; over parts the most and the least |
| F-82 | One small question to many leaves is a lever for an attack | VT-NET-20 | simulator | H5 | One member sends dear questions to all: his allowance ends it |
| F-83 | A device is taken; its index holds the text of everything | — | — | — | The engine does not see how a host protects its files. Instead: a line in the host's checklist; whether the engine should refuse is VQ-29 |

## Inside one engine, added by the design

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-84 | Two scoring loops remain beside the plan and drift apart | VT-PLAN-05 | differential | A2 | Both callers, every shared passage |
| F-85 | The digest of scores is equal because it covers too little | VT-BITS-01 | equal bits | A2 | A change in one bit at a rare length changes the digest: ten faults planted |
| F-86 | A kept file is pruned while a kept generation still names it | VT-STORE-11 | crash | B1 | The model's cases first (VT-DOC-03, runs today), then the engine: thirty generations, `keep_generations` 1, 2, 3, 20 and none; each one that stays is opened from its table; a handle opened before the prune answers on |
| F-87 | A `derived` section describes an older state | VT-STORE-06 | compatibility | B1 | A derived file of an older generation put under the present entry: the reader finds it by length and checksum. One kept while its documents changed: the writer's test finds it, and the reader too if the kind's header carries its sources' checksums |
| F-88 | A new kind gets the wrong class | VT-STORE-06 | compatibility | B1 | Shows that classes work, not that a class was well chosen: that is asked in review of each new kind |
| F-89 | The host trims while a question runs | VT-MEM-02 | property | B3 | Trim beside eight threads; the same in fixed steps: VT-MEM-05 |
| F-90 | A budget is set so small that the engine is slow and nobody knows why | VT-MEM-03 | unit | B3 | A budget under the need, named in report or refused |
| F-91 | Joining neighbours crosses into text the question had no right to | VT-EVID-04 | property | C2 | Every line, copy and name of a pack is in a list of the files the asker may see, which the folder's maker wrote; a planted build that looks for copies everywhere is caught |
| F-92 | A model reads "nothing found" where the budget was too small | VT-EVID-06 | unit | C2 | A budget below the first passage |
| F-93 | A field is declared as text at first and as a number later | VT-VALUE-02 | unit | D1 | The same name with another kind |
| F-94 | Facet counts are taken after the cut to k | VT-VALUE-06 | property | D3 | k of 1 beside thousands of matches |
| F-95 | Two libraries on one phone hold the same relative path, and one hides the other as a double | VT-SET-04 | unit | E1 | Equal and unequal texts under one path |
| F-96 | One index of several changes between plan and run | VT-SET-08 | unit | E2 | An update between the two steps |
| F-97 | Corrections for removed passages drift from the truth | VT-SEG-02 | differential | G2 | A fresh index after each hundred changes |
| F-98 | The table of paths names a kernel that crashes on a new processor | VT-MACH-03 | unit | F1 | Only on processors somebody has; a new one is first seen in the field, with `off` as the way out |
| F-99 | A thread count from the host is higher than the memory allows | VT-MACH-07 | time | F3 | Eight threads with a budget for two |
| F-100 | The host's transport delivers an answer twice or out of order | VT-NET-05 | simulator | H1 | Doubles and disorder of messages |
| F-101 | A leaf stops on its budget and its partial list looks whole | VT-NET-05 | simulator | H1 | A budget cut at a random step: always `partial`, with a bound no hidden result breaks |
| F-102 | A log or trace lets a question be guessed | VT-NET-23 | simulator | H1 | Rare made-up words, keys and plan ids in none of a node's output |
| F-103 | The app goes back to an older library after a write in the new form | VT-PHONE-02 | device | B1 | The present app over a new index: named, rebuilt, nothing else lost. One version back: VT-STORE-25 |
| F-104 | Too little space for the first update in the new form | VT-STORE-22 | crash | B1 | A folder with a limit, one step at a time |
| F-105 | A synced folder: a file of an older generation arrives late | VT-DOC-03 | model | today | The model shows the loss and that the current generation is untouched. Not mended: VQ-304 |
| F-106 | The cleanup of a failed publish removes files the current generation names | VT-STORE-07 | crash | B1 | A fault at each step of publishes that keep files, made by the test's own writer |
| F-107 | A file that many generations name is damaged | VT-STORE-23 | crash | B1 | One byte of a kept file changed; `fresh` into the same folder; open |
| F-108 | The saved table of an older generation cannot be read | VT-STORE-11 | crash | B1 | One table unreadable under ten more publishes: the rest is still pruned, the report says it |
| F-109 | A library from before the tables imports into the folder | VT-STORE-21 | compatibility | B1 | The last library before B1 imports with `keep_generations` 2; then B1's library updates: no fault of the current generation |
| F-114 | A stored bound of a block lies below a real score in binary32 | — | — | — | The bounds of a block are not built, so no step has a test. Instead: the program and test of [HYP-1](../research-track/hyp-1-bounds-for-any-plan.md), step 1a, before anything skips by them |

## Found by the outside review, open before the network

| Failure | What | Test | Layer | Step | How it shows, or what is done instead |
| --- | --- | --- | --- | --- | --- |
| F-110 | `erased` said while a kept generation or an open handle holds the text | VT-NET-13 | property | H3 | `pending` with the right reason for each; `done` only when files and handles are free of it. **Cannot be run before the store can end a kept generation** |
| F-111 | More instances than one right can name | VT-NET-03 | vectors | H1 | The 1,000th receiver passes, the 1,001st is refused. That a *wider* question works: no test, for nothing is designed (VQ-311) |
| F-112 | One partition counted twice, one left out, and the numbers add up | VT-NET-11 | simulator | H2 | Written down as **not caught**; tried again with a state for each partition (VQ-310) |
| F-113 | A restarted device counts age from zero | VT-NET-13 | property | H3 | Stopped, clock set on by a month, started: age `null`, `too_old` for every demand |

## Weakest point, by its author

A test finds the failure it was written for. The register is a list of what we thought of, and so is this one. Of the failures without a test, three can end the project and stay with people: nobody needs it (F-65), text that gives orders to a model (F-24), and one family of models that writes, builds and tests alike (F-68).
