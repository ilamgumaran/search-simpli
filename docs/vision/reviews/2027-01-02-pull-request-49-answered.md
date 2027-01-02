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

## The comment of 2 January 2027, answered

Written 2 January 2027 for [S8-T89](../../tasks/S8-T89.md) by Claude Opus 5.6. **Nothing here is adopted, registered, filed or decided.** The marks are this page's; *(the comment)* is the reviewer's. No engine was built or run.

**In short.**

1. **With the comment's two changes planted, the model shows that two more parts are needed:** the number of passages, and the words' counters *(model)*. The whole certificate and the roster stay without a wrong answer.
2. **The comment's last point is right, and it corrects this page.** A word's count can never be shown to be needed: it follows from the counters. We had asked that leaving it out "must be caught". No honest test can do that.
3. **The policy's counter is needed only if a policy can change without touching a file.** By the page's rule for files it follows from the others.
4. **Counters, or versions with counts: one of the two is enough.** The page words both. The program holds no version in its key.
5. **Step 5 of incremental updates does not exist yet, and does not help every request.** It would spare reading when an index is opened again after an update. This page said more than the design does.
6. **No new question to the maintainer.**

### The comment, whole

> Thank you for the exact replication and built-engine tests. I accept the S8-T88 corrections: the planted 4,385 errors were score-only for the original seed, the oracle was too weak to isolate most dependencies, and the cache remains parked under D6. The real 1 GB timings and roster sizes make a general cache a poor next investment; do not build it on these toy counts. Preserve only the dependency lesson for F-45 and measure the existing incremental step 5 open/first-query costs, which benefit every request. If real repeat measurements ever justify reopening D6, count locally without logging raw query text; plant same scoped N and total lengths/df with candidate membership swapped, and N changed while total lengths and df remain equal (split a nonmatching passage into two); require separate identity/score/coverage and whole-roster checks. Some mutations make counters redundant by construction, so the ablation should explicitly separate independently necessary inputs from deliberately redundant guards, not require impossible failures. No additional cache task or new decision sought now.

### Statement by statement

Proposals are no statements of fact; they come [below](#the-comments-proposals-beside-the-repository).

| # | The comment | |
| --- | --- | --- |
| C1 | An exact replication, and tests on a built engine | **Right.** What was run is a port of the page's program, not the program itself |
| C2 | The 4,385 were wrong in scores only, for the original seed | **Right** *(model)*. Over the five other seeds 22 of 21,837 had other passages or another order |
| C3 | "The oracle was too weak to isolate most dependencies" | **Wrong in part.** This page lays it on the *changes*: "the parts cover for each other". Our own oracle found the same noughts. Held against the planted changes, it finds the faults at once. One weakness of the comparison is real: it looked at ten results ([below](#ten-results-or-the-whole-list)) |
| C4 | The cache remains parked under D6 | **Right.** Parked by the maintainer on 23 December 2026 |
| C5 | "The real 1 GB timings and roster sizes" | **Wrong in part.** The times are measured: one host, one run, invented text. No roster was built. The sizes are passages that hold each word, added up, so an upper bound for a question of several words |
| C6 | They make a general cache a poor next investment | **Not checkable here:** a judgement. This page reasons the same way, and [S8-T88](../../tasks/S8-T88.md)'s ruling 17 says it is no verdict |
| C7 | These are toy counts | **Right.** The page says so itself |
| C8 | There is a dependency lesson for F-45 | **Right:** point 5 of what this page offers. F-45 itself is about something else, one popular partition and its load. Its limit already says "cached answers by plan **and generation**" |
| C9 | "The existing incremental step 5" | **Wrong in part.** The costs exist. The step is a line in a [proposed design](../design/incremental-updates.md#a-path-of-steps), with nothing built. Today each update writes the whole index, so there is no unchanged base to keep before step 3 *(reasoning)* |
| C10 | The first question's cost belongs to step 5 | **Wrong in part.** The step names the reading at an open: 184.6 and 1,830.4 MB less *(measured size)*. The first question's own work, a key for every word and the titles, is another cost *(measured baseline)*, and the step does not name it |
| C11 | These costs "benefit every request" | **Wrong in part.** A running server opens again only when `MANIFEST` has changed; otherwise a request pays only a look at that file *(code)*. So it helps the first question after an update. **The fault is ours first:** this page says above that step 5 "goes at that cost and helps every question". It should say: every *first* question after an update, repeated or not, and only its opening |
| C12 | Passages can be swapped with N, lengths and counts equal | **Right** *(model)*, 1,548 of 1,548 times |
| C13 | N can change with lengths and counts equal, by a split | **Right** *(model)*, 1,548 of 1,548 times. Not tried in an engine, where neighbouring passages may share lines |
| C14 | "Some mutations make counters redundant by construction" | **Right** for the policy's counter: in the page's program a label's change always moves N. For the words' counters it was the lengths that hid it, by chance and not by construction: at other seeds 10 answers were wrong. And what is redundant always, the counts, is so by the *rule* for counters, whatever the change |
| C15 | Some failures are impossible to show | **Right** *(reasoning, model)*. The comment does not say which. [Below](#needed-or-a-guard) |
| C16 | No further cache task and no decision is sought | **Right.** Nothing is filed |

**16 statements: right 10, wrong in part 5, wrong 0, stale 0, not checkable here 1.** That the reviewer accepts the corrections is a reviewer's acceptance.

### The two plantings

*(model)*. Our port of the page's program, taken from S8-T88 and changed. Without plantings it gives S8-T88's figures again, for each part left out.

| | Swap | Split |
| --- | --- | --- |
| What is done | Passage X holds an asked word, passage Y has the same length and not that word. X gives Y the word, and takes from Y one that nobody asks | A passage of two or more words, none of them asked, becomes two. They share its words and its length |
| When | In place of the page's change, at 86 of 360 updates. The page's draws are still made, so the requests are the page's | The same. For both together, 43 and 43 |
| How often, six seeds and three profiles | 1,548, never without a place to do it | 1,548, the same |
| N the same, for the 12 requests each time | 18,576 of 18,576 | 0; it is one more, 18,576 of 18,576 |
| Sum of lengths, and both words' counts, the same | 18,576 of 18,576 | 18,576 of 18,576 |
| The matching passages changed | For one request of the 12, each time | Never |

**One part left out of the certificate.** Wrong answers in the first ten, in the profiles fixed, background, mixed. Five seeds are S8-T88's.

| Planted | Left out | The page's seed | Five other seeds | Wrong in |
| --- | --- | --- | --- | --- |
| Swap | **both words' counters** | **123, 19, 14** | **927, 97, 77** | passages 73 and 817; order 0 and 14; text 83 and 270 |
| | **one word's counter** | **58, 6, 3** | **215, 42, 27** | passages 23 and 221; text 44 and 63 |
| | the sum of lengths | 0, 2,102, 1,977 | 0, 10,510, 9,516 | scores; order 0 and 9 |
| | the number of passages; the counts; the policy's counter | 0, 0, 0 | 0, 0, 0 | |
| Split | **the number of passages** | **1,947, 551, 553** | **9,689, 2,739, 2,774** | scores; passages 1 and 1; order 0 and 6 |
| | the sum of lengths | 142, 1,245, 1,182 | 768, 6,317, 5,800 | scores; passages 0 and 1; order 0 and 11 |
| | both words' counters | 0, 0, 0 | 4, 0, 0 | text. The page's own changes, not the split |
| | one word's counter; the counts; the policy's counter | 0, 0, 0 | 0, 0, 0 | |
| Both | **the number of passages** | **1,457, 276, 276** | **7,868, 1,465, 1,407** | scores; passages 0 and 5 |
| | **both words' counters** | **30, 8, 8** | **173, 39, 30** | passages 27 and 161; text 19 and 81 |
| | **one word's counter** | **26, 0, 7** | **59, 20, 3** | passages 18 and 55; text 15 and 27 |
| | the sum of lengths | 218, 1,653, 1,538 | 866, 8,222, 7,575 | scores; order 4 and 0 |
| | the counts; the policy's counter | 0, 0, 0 | 0, 0, 0 | |
| Any | **nothing** | **0, 0, 0** | **0, 0, 0** | |

- "Text" is a kind the task did not ask for: the right passages in the right order, one of them in an old version. A host would show words that are no longer there.
- **Out of how many.** Swap without both counters: 156 of 5,323 answers used again, and 1,101 of 26,661. Split without N: 3,051 of 5,122, and 15,202 of 25,573.
- **Left-out lengths show in the fixed profile after a split.** That is our planting: the page's next change gives a half its full 24 again.
- **The roster,** whole, gave nothing wrong. Without both words' counters it has 447 wrong with the swap, and 217 without a planting.
- **The oracle** reads the collection itself, counts with 40 digits and shares no line with what it judges. In all runs, with those below: 259,200 requests; 0 wrong among fresh answers, 132,702 from the whole certificate, 208,246 from the roster.

### Ten results, or the whole list

*(model)*. The same answers, held against the oracle in full length:

| | Wrong in the first ten | Wrong in the whole list |
| --- | ---: | ---: |
| Certificate without the words' counters, swap, the page's seed | 156 | 782 |
| The same, five other seeds | 1,101 | 4,856 |
| **Roster, counters raised for new words only, no planting, the page's seed** | **0** | **1,091** |
| The same, five other seeds | **0** | **5,463** |

The third row is a real fault that ten results never show: a name stays in the roster though its passage lost the word. **So the comment is right to ask for a check of the whole roster.**

### Needed or a guard

*(reasoning, held against the model)*. **Needed** means: some change moves the answer and no other part. **A guard** can only be shown to help when something else is broken too.

| Part | A change that only this part catches | Does it follow from the others? | |
| --- | --- | --- | --- |
| **The number of passages** | The split | No | **Needed.** Shown |
| **The sum of lengths** | A passage without an asked word gets longer | No | **Needed.** Shown by the page's own changes |
| **Each word's count** | **None** | **Yes, always.** If the word's counter and the policy's stand still, no passage with the word came, went, or was shown or hidden. Then the same passages hold it, and their count is the same | **A guard. Can never be shown to be needed** |
| **Each word's counter,** as the program has it | The swap | No | **Needed.** Shown |
| The same, as the page words it, with the versions of *all* candidates beside it | None | Yes: if every old candidate is unchanged and the counts are equal, no new one can have come | **One of two ways.** Take away counters *and* counts, and 205 are wrong at the page's seed, with nothing planted |
| **The policy's counter,** if a change of policy touches its files | None | Yes. A matching passage shown or hidden moves its words' counters; of another only N and the lengths matter | **A guard** |
| The same, if a policy can change without touching a file, as a root's label would in [step 2 of the design](../design/incremental-updates.md#a-path-of-steps) | One passage hidden and its like shown, in one change of policy | No | **Needed.** Shown by a third planting, ours: 67, 10, 10 wrong at the page's seed and 715, 53, 35 at the five others, all in passages |
| **A passage's version** | None | Yes, from the words' counters: no candidate can change without them | **A guard** beside counters; needed in their place, with the counts. Versions of the ten best alone do not do: 35 and 256 wrong with the swap |

- **So N, the lengths and the words' counters are enough,** with the policy's counter where a policy touches no file. This held in every run.
- **The third planting:** at the same 86 updates a shown passage is hidden and a hidden one of the same length, with the same asked words, is shown. Only the policy's counter goes up. N, the lengths and the counts stayed equal each time, 1,548 of 1,548.
- **Every change of a tiny collection was tried as well** *(model)*: three places, each empty or with a passage that holds either word or not, one or two long, shown or hidden; 24,137,569 changes. Whole certificate 0 wrong; without N 72, without the lengths 1,548, without the words' counters 45,954; **without the counts 0;** without the policy's counter 0 or 864, by the two rules. With two places and two texts for a passage, 1,185,921 changes, the same noughts.
- **How a guard is tested:** break what it guards. With counters raised for new words only, the certificate has 0 wrong with the counts and 165 without them, at the page's seed and with nothing else planted; 890 over five seeds.
- **The policy's counter is worth keeping even as a guard.** What it guards is a right. A missed one shows a passage that is hidden now.

**What this changes above.** Nothing there is edited. Read with this:

| Above | Should be read as |
| --- | --- |
| "They are needed by the argument", of N, the counts and the counters | True of N and the words' counters. **Not of the counts** |
| Offered, point 2: a certificate without a word's count "must be caught" | **Cannot be.** Ask it for N, the lengths and the words' counters; for the policy's counter where a policy touches no file. Test the counts as a guard |

### The comment's proposals, beside the repository

**Neither adopted nor refused.**

| The comment asks | Where the repository has it | Whose | It would touch |
| --- | --- | --- | --- |
| No general cache now | **Decided:** D6, parked | The maintainer's | Nothing |
| Keep the lesson for F-45 | Offered above, point 5; in [the register](../failure-register.md) not yet. F-45 is a row of load. "Served from a cache though something it depends on moved" would be another failure. A row may be added without the maintainer ([governance](../governance.md)) | A later task's | The register: a new row, or a line in F-45 |
| Measure what an open and its first question cost | **In part.** At 1 GB, one run: a server ready after 0.61 s, its start included, and the first question 0.29 s ([the report](../../../benchmarks/ladder/1gb/report.md)); 250 ms in a library handle. At 48,000 small files of natural word frequencies, package 0.13.14: open 27.9 to 34.3 ms, first question 6.9 to 15.6 ms ([the baseline](../../measured-baseline.md)). **Not there:** the two apart right after an update, and at 1 GB what each consists of | The order is the maintainer's (VQ-395, VQ-407) | A harness. No form on disk and no contract. Step 5 itself wants a call, so a contract's word |
| Count repeats without a question's text | The count: **nobody has** (C6). The rule: [seeing inside](../design/seeing-inside.md), proposed, asks for more. A plain hash in a log is a trace too, since likely questions can be tried against it. A count needs marks with a secret key, in memory only | The host's. Whether D6 is opened again: the maintainer's | A host. Nothing in the engine |
| The two plantings | **Done here in a model.** For an engine: nothing to plant them in, since no certificate exists | A later pilot's, if there is one | Scratch only |
| Separate checks of passages, scores and coverage, and of the whole list | The rule for updates: "the same results, order, bits of the scores, ranks and citations" ([exactness](../design/incremental-updates.md#exactness)). Point 3 offered above. Coverage was in no model here | A later pilot's | Its test |
| Needed inputs apart from guards | **Not said before.** The table above | A later pilot's | Its test |

### What is the maintainer's, after the comment

- **Nothing new.** Whether D6 is opened again, and the order of work (VQ-395, VQ-407), are his and asked already. [The open questions](../open-questions.md) are not touched.

### What was not checked this time

- No engine was run. That a split or a swap does in an engine what it does in the model is not shown.
- The reviewer's page was not run in its own language.
- The times above are from earlier runs on one kind of host, and nothing was timed after an update.
- The table of needed parts is for the restricted study: two words, one asker, no titles, no word forms. The default asking has more parts, and nobody has sorted those.
- How an engine would keep a counter for each word, and what that costs.
