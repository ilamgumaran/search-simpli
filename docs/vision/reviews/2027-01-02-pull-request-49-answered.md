# Pull request 49 answered: reusing retrieval work after an unrelated edit

**Status: Proposed; nothing here is adopted, registered, designed or decided.** Written 2 January 2027 for [S8-T88](../../tasks/S8-T88.md) by Claude Opus 5.6. It answers the reviewer's page [reusing retrieval work after an unrelated edit](../research-track/independent/2027-01-02-cache-dependency-certificate.md), which is not edited.

*(run)* was seen on a built engine, package 0.14.12, over invented files. *(code)* was read in its source. *(model)* is a program on invented cases. *(measured)* stands in an earlier page of this repository. *(reasoning)* is none of these. *(the page)* is the reviewer's. The author opened no web page. Lines are those of `affce459`.

Four ways to answer a request that was asked before, as the page names them:

| | Kept | Used again when |
| --- | --- | --- |
| **A** | The result | The generation is the same |
| **B**, the certificate | The result, and what its rank came from | All of that is the same |
| **C**, the roster | The names of all matching passages, no score | The asked words' counters and the policy's are the same. Every passage is scored again |
| **D**, the planted fault | The result | As C. The old scores are returned |

A word's **counter** (the page: its revision) goes up each time a file that holds the word, before or after the change, is touched.

## In short

1. **The page's figures are right.** A port of its program gives both tables and every other figure to the last digit *(model)*.
2. **Its argument holds for the study it limits itself to.** Its list of what a rank comes from is whole there *(code)*. Today's default asking needs more, and the page says so.
3. **Today's engine behaves as the page argues** *(run)*. A change to a file that holds none of the asked words, and keeps its length, moves no score. Make that file longer, remove it, add one or hide it, and every score moves.
4. **"0 incorrect" is weaker than it reads.** The model notices when the sum of lengths is left out of the certificate. Leave out any one of the other parts, and no wrong answer appears *(model)*. So it does not test them.
5. **All 4,385 wrong answers are wrong in their scores only.** The ten passages and their order were right each time *(model)*. The page allows for this and does not say it.
6. **The page does not say that the cache it builds on is parked.** The maintainer parked it on 23 December 2026 ([D6](../../plans/2026-12-06-local-context-retrieval-plan.md#for-the-maintainer)), after a measurement that left it little time to save.
7. **The roster's cap and its use pull apart** *(reasoning, on measured counts)*. At 1 GB a question that holds "the" matches at least 872,197 passages, and the cap is 256. A question that fits under the cap is answered in well under a millisecond already.
8. **Two sentences give S8-T87 more than it holds.** It repaired nothing and confirmed nothing on recovery.
9. **No new question to the maintainer.** What is his here is asked already, or was decided.

## The description, whole

> Docs-only proposal; no product or format change. The current semantic evidence-cache design invalidates at every new generation. Explore exact term dependencies and a bounded complete candidate roster, with current scoring, authorized scope, canonical evidence and verified snapshot; this is not semantic equivalence or a shortcut through current validation.
>
> 8,640 invented requests across three edit profiles: zero output mismatches for the conservative certificate and roster; term-only result replay is wrong in 4,385 of 7,366 hits. Variable-background roster misses cover 20,606 abstract matching entries versus 112,945 for same-generation cache misses; all candidate scores and oracle scans still run, so not measured speed or net work. Includes code, prior art, precise assumptions, cap and next gates. Please reproduce independently and instrument load only after rights/recovery fixes and incremental query correctness; prioritize the existing implementation issues. No decision approved.

## The statements, one by one

**D** is the description, **P** the page. Demands and proposals are no statements of fact; they come [later](#the-next-gate-against-the-repository).

| # | Statement | |
| --- | --- | --- |
| D1 | Documents only | **Right**. One new page, 105 lines |
| D2 | The cache design invalidates at every new generation | **Right**. [The proposal](../../proposals/semantic-evidence-cache.md) binds an entry to a checked token of the snapshot and excludes "cross-generation reuse even when cited files look unchanged" |
| D3 | 8,640 requests; no mismatch for certificate and roster; 4,385 of 7,366 for D | **Right** *(model)* |
| D4 | 20,606 entries against 112,945 | **Right** *(model)* |
| D5 | All scores and the oracle's scans still run, so no speed is shown | **Right**. By the program |
| P1 | It read `7dfe69d4` | **Right**. Its commit stands on that one |
| P2 | Twelve commits since pull request 48's merge | **Right**, counted from `ad5e1c1e`, which took that pull request's page in. From the merge of its answer, `d6acf7de`, it is 6 |
| P3 | The founding and the expanded vision did not change in them | **Right**. Six files changed: the project's state, the journey's next page, two task files, the open questions, the answer to pull request 48 |
| P4 | "The two priorities remain": safe incremental updates, and a small local engine with reliable context | **Right** in substance. The first is the maintainer's word of 27 December 2026 ([S8-T56](../../tasks/S8-T56.md)). The second sums up [his statement](../the-statement-of-27-december.md) of that day; he did not call it the second priority |
| P5 | The proposal binds hits to the current snapshot and invalidates on edits; "correct starting point" | **Right** in what it reports. It leaves out that the proposal is **parked** (D6), and that of it only a stand-alone replay program exists, `benchmarks/semantic-cache/replay.zig` |
| P6 | With frequent publishing, an exact repeat can miss at every unrelated edit | **Right** of that design. Today's engine has no such cache: no stored result is returned anywhere *(code, searched)* |
| P7 | "The confirmed authorization and recovery repairs in S8-T87" | **Wrong in part**. [S8-T87](../../tasks/S8-T87.md) repaired nothing. It holds two findings on rights, VQ-466 and VQ-467. Those on recovery are S8-T83's and S8-T85's (VQ-405 to VQ-407, VQ-464), and the label a folder's update clears is VQ-465. All are open. The page's last paragraph has it right: "proposed, not implemented" |
| P8 | There is a step 1 of incremental updates | **Right**. [A question over two parts](../design/incremental-updates.md#a-path-of-steps). Begun, in tests only: [S8-T65](../../tasks/S8-T65.md), 19,200 questions, `content` with word forms and near words switched off. The rest is not done |
| P9 | There is a bounded-memory builder that could be delayed | **Right** as a plan. [A proposed design with a model](../design/build-and-fold-in-pieces.md); nothing is built, and VQ-434 to VQ-438 are open |
| P10 | S8-T87's runs "confirm the old and proposed effective rights must both be considered" | **Wrong in part**. The runs show what the engine does today. The "must" comes from a model, and it holds for one answer to VQ-466, (b), which nobody has chosen |
| P11 | S8-T87 suggests withdrawing the text where the joined labels cannot be held | **Right**. Its author "would take the second": that file's old text dropped and named |
| P12 | S8-T87 suggests a separate write authority, with root and file labels, and policies that are weaker but not empty | **Wrong in part**. It finds the separate right better than its own (b). Whether that right covers fewer labels or only none "would have to be chosen": it left that open |
| P13 | The maintainer has decided neither | **Right** |
| P14 | The 2010 paper: selective predictors, a trade between redundant invalidation and stale traffic | **Right** *(the orchestrator's reading: abstract, the passage that defines the two kinds of error, conclusions)*. "False positives" are redundant invalidations; a "false negative" keeps a result and returns it stale |
| P15 | It is no proof that evidence is fresh | **Right** *(the same reading)* |
| P16 | Lucene 10.3.2: unchanging segment cores, live documents and value changes for each commit, and numbers that are no lasting identities | **Right** *(the orchestrator's reading of its section "Segments and docids")*. "An immutable core and per-commit live documents and doc-value updates"; a merge gives "new sequential docids"; docids are internal |
| P17 | "Reusing unmodified parts is established practice" | **Right as the reviewer's summary**. It stands nowhere there in those words *(the same reading)* |
| P18 | What the reviewer read of both | **Not checkable here** |
| P19 | The earlier probe: a term-only count cache disagrees on 4,280 of 5,000 rows | **Right**. [The probe](../research-track/independent/2026-12-27-delta-statistics.md), and [made again](2026-12-27-a-sixteenth-comment-answered.md). In 501 of the 5,000 nothing was kept yet, so the fair share is 4,280 of 4,499, 95 % |
| P20 | Equal counters and equal scope mean the same visible roster | **Right** *(reasoning, model)*. It needs every touch counted for the old and the new words, and a policy's counter that misses no change of a right |
| P21 | B needs N, the sum of lengths, each word's count, the scoring rules, the passages' versions and the order | **Right**, and whole for the restricted study *(code)*. See [below](#what-a-rank-comes-from) |
| P22 | C must score every candidate again and not only the old ten | **Right** *(reasoning)*. The model hardly shows it: the old ten alone gave 0 wrong at the page's seed and 1 over five others |
| P23 | C may take a word's count from the roster only if membership is known exactly | **Right** |
| P24 | The engine's own rules are broader, and the default mode is not covered | **Right** *(code)* |
| P25 | D is wrong even where no candidate changed: the average length moves, or N | **Right** *(run)* |
| P26 | Equal passages may still have other scores | **Right** *(run, model)*. In the model that is every one of the 4,385 |
| P27 | It ran in a hosted JavaScript interpreter | **Not checkable here** |
| P28 | 1,600 records, 128 words, 24 request ids for 12 requests, 8 requests an update, 360 updates, first ten, one reader without a label | **Right**. By the program |
| P29 | Three in four changes go to records without an asked word, in two profiles; lengths constant in the first | **Right** *(model)*. 270 of 360 |
| P30 | Every 23rd update toggles a label and makes every entry invalid | **Right** *(model)*. 16 times, the first at update 0 |
| P31 | All three profiles change matching and other records | **Right** *(model)*. Of 360 changes 70, 69 and 256 touch an asked word |
| P32 | Each request is held against a fresh oracle, with version and score | **Right**. It shares its scoring function with the arms. An oracle of ours that shares nothing agrees |
| P33 | The scorer is like BM25 and not the engine's to the bit | **Right** *(code)*. The same formula and constants for a word that stands once; the engine works in 32 bits |
| P34 | The first table | **Right**, to the last digit *(model)* |
| P35 | The second table | **Right**, to the last digit *(model)* |
| P36 | The roster "remains useful for candidate discovery" | **Right in the model**, in entries not visited. Whether that is time is not shown, and the page says so |
| P37 | The roster saves no scoring | **Right** *(model)*. 168,836, 160,260 and 155,381 scores, the same as without it |
| P38 | At most 1,417 ids, 5,668 bytes; no cap miss; 1,337, 1,334 and 2,118 writes of a counter; 2,880 checks | **Right** *(model)*. The largest roster held 77 ids, so the cap of 256 was never near |
| P39 | No additions, deletions, folds, crash, or timing | **Right**. By the program |
| P40 | The engine's invented 100 MB and 1 GB collections exist to measure on | **Right**. [S9-T28](../../tasks/S9-T28.md)'s stages |
| P41 | S8-T87's repairs are proposed and not implemented | **Right** |

**46 statements: right 41, wrong in part 3, wrong 0, stale 0, not checkable here 2.** Four of the right ones are the orchestrator's reading of outside sources.

## What a rank comes from

*(code)*. Sources under `zig/src/core/`.

| The page's list | In the engine, for `content` with word forms and near words off |
| --- | --- |
| N, the sum of lengths | Over the passages the asker may see. The stored totals if nothing is hidden from him, else counted (`scope.zig`, `visibleCollection`) |
| Each word's count | The same (`scope.zig`, `documentFrequency`) |
| A passage's own count and length | In the word's list and the passage's record. "Candidate versions" covers both |
| Order | Score, then root, path and place. A moved file touches its words, so its counter goes up |
| The request | Number of results, prefix, roots, labels: "the exact effective request" |

**So the list is whole for the rank.** Two things to add:

- **An answer is more than its rank.** It carries the generation, a cursor bound to it, and counts of files that wait. In one run a host named a file that waits: the hits stayed, the generation and that count moved *(run)*. The page asks that these come from the current snapshot, which is right and needed.
- **An id of a passage is made from its path, its lines and its text** (`chunker.zig`, `chunkId`). It lasts as long as none of these changes. Its *number* is its place in path order, and moves when a file is added before it. The roster must hold the first and would then pay for finding the second.

**What the default asking needs besides,** and the certificate does not name:

| Part of today's default | What moves a rank without touching an asked word |
| --- | --- |
| Titles and file names | Their own counts over the files the asker may see: how many, how long, each word's count (`title_field.zig`) |
| Word forms | Another word of the same group, such as "lanterns" for "lantern". It brings its passages, and the group's shared count |
| Near spellings | Used where a word has no visible passage or title. Then any word of the dictionary can count |

The runs show the first two: see the last rows of the table below.

**What the engine keeps today from one asking to the next** *(code)*: decoded lists of at most 8 MiB, counts for each group of root and labels, and tables made at first use. All belong to one opened generation and go with it. **No answer and no list of hits is kept.** There is no counter of changes for a word, and no log of changes.

## The model

*(model)*. The page's program is JavaScript, and this host has no runtime for it. It was carried over to Python: the same 32-bit shifts, the same draws in the same order, the same sort. **Both tables and every other figure came out equal at the first run.**

An oracle written from the page's words, with 40-digit numbers, found 0 wrong among 8,640 fresh answers, 4,793 from the certificate and 7,366 from the roster.

**Five other seeds** (1, 7, 2027, 65537, 987654321), all three profiles together:

| Seed | Certificate, wrong | Roster, wrong | D, wrong of hits | Of these with other passages or order |
| ---: | ---: | ---: | ---: | ---: |
| 8193, the page's | 0 | 0 | 4,385 of 7,366 | 0 |
| 1 | 0 | 0 | 4,392 of 7,388 | 0 |
| 7 | 0 | 0 | 4,290 of 7,349 | 4 |
| 2027 | 0 | 0 | 4,394 of 7,419 | 1 |
| 65537 | 0 | 0 | 4,393 of 7,371 | 17 |
| 987654321 | 0 | 0 | 4,368 of 7,400 | 0 |

In the fixed profile D is never wrong, at any seed: with equal lengths and no record added, nothing else can move.

### Can it tell a whole certificate from a broken one?

**Only where the sum of lengths is missing.** One part left out at a time; wrong answers in the profiles fixed, background, mixed.

| Left out of the certificate | The page's seed | Five other seeds |
| --- | --- | --- |
| nothing | 0, 0, 0 | 0, 0, 0 |
| **the sum of lengths** | **0, 2,350, 2,035** | **0, 11,670, 10,167** |
| the number of passages | 0, 0, 0 | 0, 0, 0 |
| both words' counts, or one | 0, 0, 0 | 0, 0, 0 |
| the policy's counter | 0, 0, 0 | 0, 0, 0 |
| both words' counters | 0, 0, 0 | 10 of 12,683, 0, 0 |
| one word's counter | 0, 0, 0 | 2 of 12,641, 0, 0 |

- **Why.** The parts cover for each other. N moves only when a label is toggled, and then the policy's counter moves too. A word's count moves only when its counter does. And where lengths vary, the sum is almost a fingerprint of the whole collection.
- So no planted case here shows that N, the counts or the counters are needed. **They are needed by the argument, and "0 incorrect" is no evidence for them.**
- At the page's seed a certificate of N, sum and counts alone, with no counter of any kind, gives no wrong answer either.

**The roster is tested better,** since it has fewer parts:

| Left out of the roster's key | The page's seed | Five other seeds |
| --- | --- | --- |
| both words' counters | 44, 62, 111 | 196, 177, 765 |
| one word's counter | 8, 14, 33 | 30, 92, 211 |
| counters raised for the old words only | 44, 51, 74 | 181, 153, 576 |
| counters raised for the new words only | 0, 0, 0 | 0, 0, 0 |
| the policy's counter | 0, 0, 0 | 0, 0, 0 |
| the policy's counter, and no counter raised at a label's change | 0, 0, 15 | 0, 0, 1 |

"New words only" is hidden by the scoring: a record that lost the word gets 0 and falls out of the ten. In an engine it would be a wrong candidate to be caught elsewhere.

### What a reader might take it to cover

- Adding and removing records. N changes only through labels.
- Files that move, several passages in a file, a word that stands twice in a passage.
- More than one label, or more than one asker.
- A word's count that stays the same while its passages change.
- Titles, word forms, near spellings, an index in parts, a fold, a crash.
- Results below the first ten: only ten are compared.
- The cap, which was never near.
- What it costs to know the old words of a file, or today's N, sum and counts.
- How often anybody repeats a request. In the program 7 of 8 requests come from 8 ids, by construction.
- Time. The page says so itself, and names several of the others.

### What the figures save, by themselves

*(arithmetic on the page's second table)*. Entries visited, against A:

| Profile | Certificate | Roster |
| --- | ---: | ---: |
| Fixed | 82 % fewer | 82 % fewer |
| Background | 12 % fewer | 82 % fewer |
| Mixed | 14 % fewer | 73 % fewer |

The fixed profile asks that every edit keeps a file's length, which few real edits do *(reasoning)*. So B's case is the 12 to 14 %. The roster's is the larger one, and it saves no score.

## On a built engine

*(run)*. The `searchd` of S8-T85, its SHA-256 checked whole; no product source changed since. 40 invented files of one passage in one root; 16 hold the word "lantern" and 14 of these "harbor" too. Two of each kind ask for the label `staff`. An asker without a label finds 14 files for the one word and 12 for both; one with `staff` finds 16 and 14. Each change was made on a new index of its own. Each question was put to `find` through the server, twice before the change and twice after: always equal. Without a label `find --json` on the command line was asked too, and gave the same.

| What was done | New generation | Hits or order changed | A score changed |
| --- | --- | --- | --- |
| A file without an asked word, changed, same length | yes | no | **no** |
| The same file made longer | yes | no | **every one** |
| Such a file removed | yes | no | **every one** |
| Such a file added | yes | **order,** for two words without the label | **every one** |
| Such a file given the label `staff` by a batch | yes | no | **every one** without the label; **none** with it |
| A file with the word, 12th of 14, other words changed, same length | yes | no; that hit's text and id are new | no |
| The same file, one asked word more | yes | **order** | that file's only |
| The same file made short and the best | yes | **order** | every one |
| An update that changes nothing | **no** | no | no |

Where the order changed, it changed within the first ten.

**Beside what was asked for:**

| What was done | `find` | The default asking, without a label |
| --- | --- | --- |
| A *labelled* file without an asked word made longer | none without the label; every score with it | no score |
| A file without an asked word moved to another name | nothing | nothing |
| The same file holds "lanterns", same length | nothing | **15 hits for 14,** some scores |
| The same file moved to the name `lantern.txt` | nothing | **15 hits for 14, every score** |
| A file named as waiting | the count of files that wait; no hit, no score | nothing in hits or scores |

**Of what the certificate names, today's rank moves with** N, the sum of lengths, each word's count, and a candidate's own count and length, all over what *this asker* may see. **It does not move with** the generation, with other words at equal length, or with a file hidden from the asker.

**The certificate would refuse more than it must** in at least one case: a label given to a file without an asked word leaves the rank of an asker who holds that label as it was, and a policy's counter for all would still refuse. That is the safe side.

The first score for the one word: 1.6105 before; 1.6170 after the file grew; 1.5622 after it was removed, or hidden; 1.6545 after one was added. Small moves. The order changed in one asking only, when a file was added.

## The next gate, against the repository

The page's demands are proposals. Fixtures, marks, sizes and whether the work is taken up are the maintainer's.

### What a pilot would have to measure first

| | What | Can the repository measure it today? |
| ---: | --- | --- |
| 1 | **How often a host repeats an exact request,** for the same asker, with a publish in between | **No.** "Not measured. Nobody has counted" ([the plan of 6 December 2026](../../plans/2026-12-06-local-context-retrieval-plan.md), C6). Invented collections hold no askers: the rate would be the one the harness writer planted. The 1 GB stage's load asked 469 questions again and again, by construction |
| 2 | Of these repeats, how many follow a change that touches no asked word | **No,** for the same reason. For planted changes it can be counted |
| 3 | What a repeat costs today, split into opening the new generation, the first question's one-time work, reading the lists, scoring, and fetching text | **In part.** Whole questions and a first question are timed, and a split was measured once inside a server at 100,000 small files ([S7-T3](../../tasks/S7-T3.md)), not after a publish. Reading the lists is all a roster saves |
| 4 | How many passages a question matches, for real kinds of question, also for an asker who sees little | **Yes,** on the 100 MB and 1 GB collections, from the word lists |
| 5 | How N, the sum and the counts move | **Yes,** for invented changes. Not for real ones ([VQ-28](../open-questions.md): no real library is measured) |
| 6 | What the old words of a changed file cost to know | **Yes,** in scratch, where the text is kept. A root that keeps no text has none to read: the same open point as in [removal marks](../tasks/G2-removal-marks.md) |
| 7 | What today's N, sum and counts cost over two parts, for an asker from whom something is hidden | **Not yet.** It belongs to step 1 of incremental updates |

**1 comes first.** If it is rare, the rest need not be measured.

### Two things already measured speak against the gain

From [the 1 GB stage](../../../benchmarks/ladder/1gb/README.md#where-a-questions-time-goes-at-1-gb), 1,036,061 passages, one host, one run *(measured)*:

| Question | Time | Passages, each word's added up | Fits a roster of 256? |
| --- | ---: | ---: | --- |
| One made-up word | 0.05 ms | 1 | yes |
| One identifier | 0.12 ms | 279 | not known: a passage that holds two of its words counts twice |
| Two kinds of typed question without their common words | 0.12 to 0.18 ms | 225 to 243 | yes |
| "the" alone | 6.33 ms | 872,197 | **no** |
| Whole typed questions, seven kinds | 15 to 35 ms | 1.31 to 2.96 million | **no** |
| The first question of a newly opened index | 250.1 ms | not told apart | its one-time work is no part of a roster |

1. **Where a roster fits, little is left to save. Where there is time to save, it does not fit** *(reasoning)*. A larger cap is possible: 872,197 ids are 3.5 MB at the page's four bytes each. The scores would still all be computed.
2. **After a publish the open index is a new one,** and its first question does work that no roster spares *(code; the 250 ms measured once)*. [Step 5 of incremental updates](../design/incremental-updates.md#a-path-of-steps), a handle that keeps the base it has checked, goes at that cost and helps every question and not only repeated ones.

Earlier, on 100,000 small files: "A running server has nothing for a cache to save" ([7 December 2026](../../plans/2026-12-06-local-context-retrieval-plan.md#what-the-measured-baseline-says-7-dec)). The same page names the update as the cost that stands out.

### The planted cases

| The page's case | Where the repository has it |
| --- | --- |
| Adding, deleting, adding again; a path that sorts first; ties at the cut | Rules of [incremental updates](../design/incremental-updates.md#the-seven-cases-as-rules), cases 1 and 2, and its line on a file removed and added again |
| A move from root to root | The engine has none: a `move` names one root *(code)*. It is a removal and an addition, and the label does not travel (VQ-465's neighbour, [the answer to pull request 48](2027-01-01-pull-request-48-answered.md)) |
| A label changed; a root's policy changed | Case 5 there. Run above for a file's label |
| The average length moved without an asked word | Run above |
| A winner from below the old ten; same count with other passages | **Worth planting:** the page's own model hardly shows the first and not the second |
| A stale, damaged or reused part | Checks V1 to V8 of the design, for a writer that does not exist yet |
| A missing log of changes; a counter that wraps | Nothing in the engine keeps either. They would come with this proposal |
| A failed open | VQ-405 to VQ-407, open |
| A right that changes between the check and the output | One question is answered from one opened generation *(code)*. What a host does with an answer it holds is not the engine's |

### The marks and the order

| The page | Against the repository |
| --- | --- |
| Zero errors as the gate | **Agrees** with the maintainer's four gates at zero: rights, citations, the exact plan, no file missing in silence (VQ-388) |
| Work saved against A is required, and a stop if the gain goes | **Agrees** with "complexity is earned by measurement" ([INV-09](../../requirements/README.md)). A does not exist in the engine, so a pilot would have to write it too |
| "Resource cost per correctly grounded answer" | Needs a judge of answers. Speed and memory are reported and are no gates yet (VQ-388) |
| No storage on disk, no trace that touches privacy | **Agrees** with the parked proposal |
| No new dictionary on disk only for this | **Agrees**: a new form on disk needs the maintainer's yes |
| Repairs, then incremental updates, then the bounded builder, then this | **The reviewer's order.** Incremental updates as the next priority is the maintainer's word. Where VQ-405's repair stands is VQ-407, open, with the recommendation to do it first. The builder's place is decided nowhere |
| A later base for the semantic cache | That cache is parked. Nothing here reopens it |

## Offered to a later task, point by point

Nothing is filed.

1. **Count repeats before building anything:** a host that keeps a count, and no text of any question.
2. **If a pilot is ever written, plant faults first:** a certificate without N, without a word's count, without each counter. Each must be caught before "0 wrong" is worth saying. That needs additions and removals at a constant sum of lengths, and a word that leaves one passage and enters another of the same length.
3. **Compare the whole list and not the first ten,** and say how many wrong answers are wrong in passages, in order, and in scores only.
4. **Time the parts of a question after a publish** (row 3 above). It serves step 5 of incremental updates whether or not anything is reused.
5. **The rule that outlives the proposal:** a stored result is never valid by the asked words alone. N, the lengths, the counts, titles, word forms and the asker's own view all move it. It belongs beside [the failure register's](../failure-register.md) row on cached answers (F-45), if that is ever opened.

## What is the maintainer's

- **Whether any of this is taken up.** He parked the cache (D6), and the page asks for no decision now. Our reading: it stays parked, and the first thing to change that would be a count of real repeats.
- **The order:** VQ-395 and VQ-407, both open.
- **The rights and recovery findings:** VQ-405 to VQ-407 and VQ-464 to VQ-467, all open. The page is right that they come before any stored result.
- **No new question.** [The open questions](../open-questions.md) are not touched.

## What was not checked

- The page's program was not run, only its port.
- The two outside sources: the orchestrator read the parts named in P14 to P17, and nobody here read the rest.
- No time was measured here. The times above are from one earlier run on one host.
- The engine was run through `find` and the default asking, over 40 small files of one passage. Not run: near spellings, several passages in a file, a root's label, an import, the library's door, `mcp`.
- That the engine stores no answer rests on a search of its source, and on the files that open an index, in part.
- Whether the list of what the default asking needs is whole. It was read in outline.
