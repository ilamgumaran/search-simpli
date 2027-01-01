# Pull request 47 answered: a visibility answer kept for one question

**Status: Proposed; nothing here is adopted, registered, designed or decided.** Written 1 January 2027 for [S8-T84](../../tasks/S8-T84.md) by Claude Opus 5.6. It answers the reviewer's page [reuse visibility decisions, not decoded posting lists](../research-track/independent/2027-01-01-query-local-eligibility.md), which is not edited.

*(code)* was read in the engine's source. *(run)* was counted on an engine built in scratch with counters. *(model)* is a program on invented numbers. *(arithmetic)* is a plain sum. *(reasoning)* is none of these. *(the page)* is the reviewer's. **Only counts were taken. Nothing was timed, and no time saved is claimed.** No web page was opened.

A **check** is the test, made for one posting, whether the asker may see its passage. A **walk** reads one word's list until a check says yes, or to its end. What the page calls a document is a passage here.

## In short

**The page is right in its main point, and on the engine the repetition is as large as in its model.**

1. **For a narrow asker most checks are repeats** *(run)*. 100,000 invented files, every narrow shape, with and without a misspelled word: with five words 64 to 76 % of the checks ask about a passage already asked about in the same question. With three words 52 to 65 %, with ten 79 to 89 %.
2. **For a wide asker there is nothing to win** *(run)*. The same questions make 6 to 957 checks. The page's memo would never be allocated.
3. **Its table can be made again to the last digit** *(model)*.
4. **B has little to stand on** *(code, run)*. The table it wants to reuse does not exist for either asker S6-T93 measured.
5. **A smaller step stands before C, and the page does not name it.** In `content` the engine walks some **lists** twice in one question. `both` does not: it keeps each word's answer for the call. On a natural vocabulary such second walks are 43 to 47 % of the checks of an asker who can see nothing *(run)*.

**Where the page is off:** the 66 % belongs to an asker without a label, not to one in a narrow folder. 2,653 lists are the *different* lists; a `content` question walks 2,769. And the answers a word keeps are kept under `both` only.

**No case was found where today's engine shows an asker a passage it may not see, or loses a refusal it is documented to make.**

## The description, whole

> Follow-up to S6-T93: do not cache decoded negative lists or broaden post-open corruption behavior. Compare reuse of existing scope group flags with a bounded 2-bit per-document, per-call memo of the exact eligibility predicate; preserve streaming posting validation, prefix and all-label checks, and part-local identity. Invented 200,100-doc, 2,653-list probe: 31,860 exact boolean comparisons, 60 abstract stream faults reached; negative workload avoids 573,348 repeated full predicate evaluations at 50,025 bytes, with no allocation for cheap cells. Not engine timing. Please reproduce and try the reversible prototype only after agreeing scratch/quality/no-regression gates; compare actual whole-query latency, concurrency and refusals. Prior art: Lucene filter bitsets and Elasticsearch segment query cache. Docs-only; no format/contract/default ranking change.

## The statements, one by one

**D** is the description, **P** the page. Demands and proposals are no statements of fact; they come [later](#the-alternatives-against-the-code). "T93" is [S6-T93](../../tasks/S6-T93.md). Lines are those of `8147c303`.

| # | Statement | |
| --- | --- | --- |
| D1 | It follows S6-T93 | **Right** |
| D2 | 200,100 documents, 2,653 lists, 31,860 comparisons, 60 faults reached | **Right** *(model)*. [The port](#the-port) |
| D3 | 573,348 repeated checks avoided at 50,025 bytes | **Right** *(model)* |
| D4 | No allocation for cheap cells | **Right** *(model)*, and on the engine *(run)* |
| D5 | No engine was timed | **Right**. The page has no time of its own |
| D6 | Lucene and Elasticsearch are prior art | **Not checkable here** |
| D7 | Documents only; no format, contract or ranking changes | **Right**. One new page, 58 lines |
| P1 | It read `8147c303` | **Right**. The branch stands on that commit |
| P2 | No engine was built and no held-out case read | **Not checkable here** |
| P3 | There are eleven principles, and they stay as they are | **Right** |
| P4 | Five words, `content`, repeated, 100,000 files: 17.87 to 24.93 ms from 0.14.9 to 0.14.11 | **Right**. T93, Part 1's table: medians of five runs, the small vocabulary, an asker with **no label**. For a folder that does not exist the same row is 4.47 to 6.86 ms |
| P5 | Ten words, a folder that does not exist, lists over 8 MiB: 150.8 against 20.2 ms | **Right**. T93, the Test, finding 1. It is the withdrawn change against 0.14.11. 0.14.9 took 143.0 |
| P6 | The withdrawn change loses a corruption refusal | **Right**. T93, Part 2 and the Test. It is not new in kind |
| P7 | Taking the change out was right | **Right** by T93's own rule. The page leaves out the reason that stopped it first: the first asking was 2.2 ms longer |
| P8 | "S6-T93's sampled five-word narrow query" spent about 66 % in `isAuthorized` and about 19 % decoding | **Wrong in part**. The figures stand in T93. They were sampled for the asker with **no label**, on a build that was not stripped. In a folder that does not exist the prefix refuses first and `isAuthorized` is never reached *(code)* |
| P9 | The five-word case counted 2,653 lists and 778,111 postings | **Wrong in part**. These are the *different* lists. `both` walks just these. `content` walks some twice: 2,769 lists, 812,513 postings *(run)* |
| P10 | Keeping answers by document helps also where the cache of lists is too small | **Right** *(code)*. The walk does not use that cache unless the list is already in it |
| P11 | `fuzzy.zig` 300–349 keeps a yes or no for each word of a call in `ScopeAnswers` | **Wrong in part**. Only under `both`, with warnings asked for and an encoded dictionary (`engine.zig`, `queryFieldsTraced`). `content`, which the page's figures are about, keeps none |
| P12 | Each word's walk still tests `inScope` for each posting | **Right**. `postingInScope`, line 347 |
| P13 | `hybrid.zig` 102–106 checks the root, the path's first bytes and every label | **Right**, in that order. Each "no" ends the check |
| P14 | `scope.zig` 446–498 has a visibility flag for each group where statistics exist | **Right**. Where they do not, it walks every passage |
| P15 | That collection leaves the path prefix out | **Right**. `visibleCollection` is not given the prefix |
| P16 | Roots with more than 64 label groups are counted exactly | **Right**. More than 64 different *sets* of labels (`max_label_sets_per_root`) |
| P17 | Within one question the check is a function of the document's number alone | **Right** *(code)*. Root mask, labels, prefix and records do not change during a call |
| P18 | So a kept answer gives the same first hit, or the same absence | **Right** *(reasoning)*, if the list is still walked |
| P19 | The decoder's checks can stay before the memo | **Right** *(code)*. `anyPosting` decodes and checks a posting before it asks |
| P20 | Damage of the records under an open handle falls under a documented rule | **Right**. [The life of a generation](../../generation-lifecycle.md#files-under-a-mapping-s6-t35) |
| P21 | Equal numbers in two parts are not equal records | **Right**. A test of [S8-T65](../../tasks/S8-T65.md) had to be added for just this kind of mistake |
| P22 | The counts behind a score do not follow the prefix | **Right** *(code)* |
| P23 | What the two linked pages say | **Not checkable here** |
| P24 | More words in a question may repeat checks of the same documents | **Right** *(run)*. From three to ten words the share grows in every narrow shape |
| P25 | The probe: 293 numbers a list, 777,329 postings, near T93's count | **Right** |
| P26 | Three roots with four sets of labels and one with up to 255 | **Right**. By reading |
| P27 | Model B does not count the cost of making a group table | **Right**. By reading |
| P28 | The table's five rows | **Right**. To the last digit |
| P29 | Every arm visits the same postings and gives the same answers | **Right** *(model)* |
| P30 | 31,860 comparisons and 60 faults | **Right**. 3 × (4 × 2,653 + 8), and 5 × 4 × 3 |
| P31 | C spares 573,348 checks, about 74 % | **Right** *(arithmetic)*: 73.8 |
| P32 | D lowers label tests, *if* the groups exist | **Right** *(model)*. [On the engine they mostly do not](#the-alternatives-against-the-code) |
| P33 | With all labels, quick first hits or few short lists C allocates nothing | **Right** *(model, run)* |
| P34 | B can add label tests | **Right**. 12 for 0, and 16 for 4 |
| P35 | 50 KB is small against 8 MiB | **Right**. 0.6 % |
| P36 | 1,036,061 passages need 259,016 bytes, and the cap refuses that | **Right** *(arithmetic)*. The cap ends at 262,144 passages. So the memo as drawn is of no use at the 1 GB stage |
| P37 | T93 used two identical libraries as a null control | **Right**. Its tester did |
| P38 | S8-T74's "0 of 120" still stands | **Right**. [S8-T74](../../tasks/S8-T74.md) |

**45 statements: right 39, wrong in part 3, wrong 0, stale 0, not checkable here 3.**

**A slip of our own, found on the way.** T93 gives 200,100 passages for its index with the small vocabulary. That is the count of its *other* index. The small one has **199,964** *(run; both `MANIFEST` files read)*. No figure of T93 hangs on it.

## The probe

The reviewer's program is JavaScript. **It was not run.** All figures here are *(model)*.

### The port

In Python, with the same seed, 32-bit shifts, `>>> 0` and order of draws. **All five rows agree to the last digit, in every column, and so do 31,860 and 60.**

### Our own oracle

Written from the page's words, with another generator and with sets in place of a memo. Ten seeds, 8401 to 8410. Every figure of the table lies within the lowest and highest of the ten, but one: 812 label tests (narrow mixed, C), where the oracle had 756 to 810. **The finding does not hang on the page's seed.**

### Lists that share documents

The page draws each list evenly, so two lists share documents only by chance. Near spellings of one word do better than chance.

**How it was drawn.** Five typed words, each with a fifth of the 2,653 lists. Each word has a pool of 20,010 documents, a tenth of all. A list takes a share of its 293 documents from its word's pool and the rest evenly. All else is the page's.

**How strong is it in real text?** *(run)* Different passages, held against what even drawing of the same list lengths would give:

| Question of five words | Postings, each list once | Different passages | If drawn evenly | |
| --- | ---: | ---: | ---: | ---: |
| The invented files | 778,111 | 194,081 | 195,892 | 0.991 |
| A natural vocabulary, [below](#a-natural-vocabulary) | 40,274 | 19,156 | 21,528 | 0.890 |

So the invented files lie between the page's even lists and the share of 0.25 below, and the natural vocabulary between 0.5 and 0.9.

| | Share 0.25 (0.986) | Share 0.5 (0.934) | Share 0.9 (0.610) | The page |
| --- | ---: | ---: | ---: | ---: |
| Different documents | 193,225 | 183,028 | 119,530 | 195,958 |

Each cell: A / B / C / D. Bytes are 50,025 for C and D in the first three shapes and 0 in the others, at every share.

| Shape | Share | Visits | Label tests | Prefix tests |
| --- | ---: | ---: | ---: | ---: |
| No label | 0.25 | 777,329 | 777,329 / 194,184 / 201,217 / 50,336 | 777,329 / 194,172 / 201,217 / 50,324 |
| | 0.5 | 777,329 | 777,329 / 195,150 / 190,835 / 47,692 | 777,329 / 195,138 / 190,835 / 47,680 |
| | 0.9 | 777,329 | 777,329 / 194,195 / 127,383 / 31,823 | 777,329 / 194,183 / 127,383 / 31,811 |
| Missing prefix | 0.25 | 777,329 | 0 / 12 / 0 / 12 | 777,329 / 777,329 / 201,217 / 201,217 |
| | 0.5 | 777,329 | 0 / 12 / 0 / 12 | 777,329 / 777,329 / 190,835 / 190,835 |
| | 0.9 | 777,329 | 0 / 12 / 0 / 12 | 777,329 / 777,329 / 127,383 / 127,383 |
| Narrow mixed | 0.25 | 668,564 | 2,780 / 12 / 802 / 12 | 333,859 / 83,337 / 98,455 / 24,527 |
| | 0.5 | 675,035 | 2,709 / 12 / 750 / 12 | 337,862 / 84,658 / 92,729 / 23,155 |
| | 0.9 | 673,971 | 2,761 / 12 / 484 / 12 | 336,653 / 83,887 / 61,553 / 15,355 |
| Every label | 0.25 | 2,653 | 2,653 / 672 / 2,653 / 672 | 2,653 in each |
| | 0.5 | 2,653 | 2,653 / 747 / 2,653 / 747 | 2,653 in each |
| | 0.9 | 2,653 | 2,653 / 697 / 2,653 / 697 | 2,653 in each |
| Eight lists | 0.25 | 2,344 | 3 / 15 / 3 / 15 | 586 in each |
| | 0.5 | 2,344 | 7 / 19 / 7 / 19 | 602 in each |
| | 0.9 | 2,344 | 2 / 14 / 2 / 14 | 550 in each |

**What sharing changes:** it makes the memo better and nothing else. C spares 73.8 % of the checks on the page's lists, 74.1, 75.4 and 83.6 % here. **The large saving comes from so many postings falling on so few documents** (almost four to one), and not from any likeness of the lists.

## On a built engine

*(run)* This branch's whole tree was copied to scratch. Every check was logged there, with its passage, and the postings were counted apart, in the walks. Built once (`ReleaseFast`). The log was counted outside the engine. The counting library and the committed one gave the **same answer, byte for byte, to 144 questions**.

**The index** was made as T93 made its small one: 100,000 files by `scripts/gen_timing_corpus.py`, 24,057 words, 199,964 passages, one root, four labels in turn. **One thing differs:** each thousandth file carries a fifth label instead. The words are those of T93's tester. Its count came back exactly: 2,653 different lists, 778,111 postings.

`content`, 0.14.11. "Wrong" has the last word misspelled, so that no file has it. Postings walked and checks made were counted in two places and are **equal in every row**. The second call makes the same checks as the first, in every row.

| Asker | Words | Postings walked = checks made | Different passages | **A memo could have answered** | The page's memo, begun after 8,192 |
| --- | --- | ---: | ---: | ---: | ---: |
| **A folder that does not exist,** every label | 3 | 504,265 | 178,385 | **64.6 %** | 63.1 % |
| | 3, one wrong | 424,085 | 169,750 | **60.0 %** | 58.3 % |
| | 5 | 812,513 | 194,081 | **76.1 %** | 75.1 % |
| | 5, one wrong | 673,571 | 189,597 | **71.9 %** | 70.7 % |
| | 10 | 1,803,496 | 199,587 | **88.9 %** | 88.5 % |
| | 10, one wrong | 1,659,013 | 199,396 | **88.0 %** | 87.5 % |
| **No label** | each of the six | *as above* | *as above* | *as above* | *as above* |
| **A real folder of 100 files,** every label | 3 | 373,485 | 162,158 | **56.6 %** | 54.7 % |
| | 3, one wrong | 312,938 | 151,201 | **51.7 %** | 49.6 % |
| | 5 | 591,907 | 185,359 | **68.7 %** | 67.4 % |
| | 5, one wrong | 492,286 | 177,705 | **63.9 %** | 62.4 % |
| | 10 | 1,030,378 | 196,546 | **80.9 %** | 80.1 % |
| | 10, one wrong | 925,390 | 195,219 | **78.9 %** | 78.0 % |
| **A label on 100 files** | 3 | 435,494 | 170,724 | **60.8 %** | 59.1 % |
| | 3, one wrong | 366,472 | 160,914 | **56.1 %** | 54.2 % |
| | 5 | 704,241 | 190,564 | **72.9 %** | 71.8 % |
| | 5, one wrong | 582,298 | 184,412 | **68.3 %** | 67.0 % |
| | 10 | 1,219,961 | 197,986 | **83.8 %** | 83.1 % |
| | 10, one wrong | 1,092,842 | 197,041 | **82.0 %** | 81.2 % |
| **Every label** | 3 / 5 / 10 | 6 / 10 / 20 | 3 / 5 / 10 | **50 %** of almost nothing | 0 |
| | the same, one wrong | 79 / 208 / 223 | 76 / 191 / 199 | **3.8 / 8.2 / 10.8 %** | 0 |
| One label of the five | 3 / 5 / 10 | 16 / 36 / 94 | 8 / 18 / 47 | **50 %** of almost nothing | 0 |
| | the same, one wrong | 322 / 861 / 957 | 312 / 785 / 827 | **3.1 / 8.8 / 13.6 %** | 0 |

- **There is one part today,** so "per part" is the whole index.
- **Other checks of the same question are few.** For the folder that does not exist, five words: 1,699 for the typed words' warnings and 1,692 in the scorer, beside 812,513.
- **"Could have answered" is not "would be faster".** A memo reads and writes two bits for each posting. What a check costs differs by the asker: a folder question compares the first bytes of a path, an asker without a label has the label field taken apart.

### The same list, walked twice

`both` keeps each word's answer for the call ([S6-T91](../../tasks/S6-T91.md)). `content` does not. Its groups ask a list again when a typed word is asked by more than one rule, and when two typed words have a near word in common.

| `content`, a folder that does not exist | 3 words | 5 | 10 |
| --- | ---: | ---: | ---: |
| Lists walked; different lists | 1,719; 1,611 | 2,769; 2,653 | 6,154; 5,009 |
| Checks in a second walk of a list, invented files | 6.3 % | 4.2 % | 18.6 % |
| The same, natural vocabulary | 46.5 % | 43.5 % | 46.4 % |

A word's kept answer spares the decoding and the checks of that list, where a memo spares the checks alone. S6-T91's tester planted just this, "answers kept under `content` too": 0 of 15,000 calls differed, and it called the plant harmless. It was no proposal there, and its time was not measured.

### A natural vocabulary

**Beyond what was asked.** The invented words are close to one another by design, so the repository's own 709 Markdown pages were indexed too, under invented names: 27,268 passages, 30,063 words, labels as above, each fiftieth file with the fifth. Ten words that stand in about 330 files each.

| `content`, five words | Checks | Different passages | A memo could have answered | Begun after 8,192 |
| --- | ---: | ---: | ---: | ---: |
| A folder that does not exist; no label | 71,338 | 19,156 | 73.1 % | 61.7 % |
| The same under `both`: each list once | 40,274 | 19,156 | 52.4 % | 36.7 % |
| A real folder of 100 files | 17,268 | 7,425 | 57.0 % | 22.9 % |
| A label on 2 % of the files | 2,768 | 1,614 | 41.7 % | **0** |
| One label of five | 185 | 145 | 21.6 % | 0 |
| Every label | 23 | 18 | 21.7 % | 0 |

**So on this text the step of `both` alone spares 31,064 of the 52,182 repeated checks in the first row,** about 60 % *(arithmetic)*, and on the invented files only 34,402 of 618,432. Which of the two a real collection is like decides what a memo is still worth. It is one small collection and one set of words.

## The alternatives against the code

| | Touches | Does what it leans on exist today? |
| --- | --- | --- |
| **A** | Nothing | It is 0.14.11 |
| **B** | `fuzzy.Context`, `postingInScope`; reads `View.visible_groups` and `Statistics.document_groups` | **Mostly not,** see below |
| **C** | The same two, a pointer in `Context` beside `known`, and a new array for the call | Yes. The call's own allocator is there (`Context.allocator`, an arena that ends with the call) |
| **D** | Both | As B |

**Where B's table exists** *(code; the run shows the same by who walks every passage)*:

| Asker | `content` | `both` |
| --- | --- | --- |
| No label | A view, **no table**: none is built for who sees no passage (`seesNoPassage`), unless an earlier asker on the handle had one built | A view, **no table** |
| A folder, every label | **No view**: nothing is hidden by root or label. That alone says "only the prefix is left", and the prefix is what refuses | **No view** |
| Some labels | A view and a table | A view, **no table**: this path never asks for one |

So B has its table for an asker with some labels under `content`, and for neither asker that T93 found slower.

**Does the view stand for the same asker?** Yes, by construction *(code)*. `queryTraced` and `groupsKnowing` make the view and the `Context` in one call from one `options`: the same root mask, the same labels. A handle has one generation. With a list of dead files, as S8-T65 writes it, dead passages lie under a root that is never allowed and belong to no group, so they would go through the whole check. A table made without that mask would not do.

**Where is a limit on a question's scratch memory today?** Nowhere *(code)*. `top_k` (100) and `candidate_k` (10,000) bound some arrays. The design proposes `question_bytes` ([three kinds of memory](../design/memory-and-handle.md#three-kinds-of-memory-each-with-an-owner)) and it is the maintainer's as VD-85. So "the caller's remaining scratch cap" is not there to be read. C would need a number of its own.

**The refusals of the walk, and C:**

| Refusal today | Kept by C and D? |
| --- | --- |
| `InvalidPostingRange`: the entry does not fit the section | Yes. Asked before the first posting |
| `InvalidPosting`: a posting cut off, out of order, a number past the last passage, a wrong count | Yes, if the memo is asked inside the check, as now. It also keeps the memo's index in bounds |
| `InvalidPosting`: bytes left over at the end | Yes, if no list is skipped |
| Out of memory | **Only if written so.** The neighbour `known.put` hands its error on. A memo must swallow its own and go on without |

Keeping a word's answer under `content` skips a second walk in the same call. Bytes changed between the two walks would not be refused there. `both` has that today.

### Beside what S6-T93 took out

| What the withdrawn change cost | Why | Can C or D have it? |
| --- | --- | --- |
| First asking +2.2 ms at 100,000 files | Each long list was decoded a second time, to be kept | **Not that cost:** they decode nothing. They have one of their own, clearing the array and two bits for each posting. **Not measured** |
| 20 to 151 ms where lists overflow the cache | Each call put out what the next one needed | **No** *(code)*. They keep no list and do not touch the cache |
| A refusal lost | A kept list is answered without reading its bytes | **No,** if the walk stays. Nothing outlives the call |

And what they do not give: T93's *rise* was the **decoding**, about 19 % of its sampled call. C leaves it all there. It aims at the larger cost, the check, which 0.14.9 had too.

## The next gate beside the rules

| The page proposes | Whose |
| --- | --- |
| Leave 0.14.11 as it is | The repository's state, and the orchestrator's view in T93 |
| A prototype in the engine, for tests only | **The maintainer's.** T93 already leaves him the question whether the narrow asker is to be served by another design |
| Marks agreed before measuring | **Agreed** as the track's rule. The numbers are his |
| A budget of scratch memory for a question | **His:** VD-85. 65,536 bytes is the probe's own number |
| The 100 MB and 1 GB indexes, callers side by side | The manner of T93. At 1 GB the cap as drawn refuses the memo, so that stage would show only that nothing gets worse |
| The list of cases: roots `a` and `a-b`, several labels, faults early, in the middle and late, two parts, more than 64 sets | **Good, and offered below.** Parts and dead files do not exist in the product yet |
| No default expansion by alternates | **The repository's state** |

## Offered to a later task

Nothing is filed by this.

1. **First give `content` what `both` has:** each word's answer, kept for the call. No new kind of memory, and a list is not even decoded twice.
2. **Then count again.** What a memo can still win is the row "each list once".
3. **If C is tried, leave B and D out.** Their table is missing where the cost is.
4. **Count the threshold in postings walked, not in questions.** At 8,192 no wide asker of ours reached it.
5. **Measure the two narrow askers apart.** A refused prefix and a label field taken apart are different work.
6. **Say what happens above 262,144 passages,** or choose the cap by the index.
7. **Plant:** a memo kept across two calls with different labels; one array for two parts; an allocation that fails; a list skipped because the memo knows its first passage.

## For the maintainer

**One question,** which carries on T93's. It named two designs; the page adds a third and this verification a fourth. Full text in [the Report](../../tasks/S8-T84.md#put-to-the-maintainer) as VQ-408:

**Which design, if any, is tried for the narrow asker's question?** (a) None. (b) `content` keeps each word's answer for the call, as `both` does. (c) The page's memo by document. (d) First (b), then count, then (c) in scratch if enough is left. *Recommendation:* (d).

## Not checked, and least certain

**Not checked.** The reviewer's program itself and his two outside pages. Any time. Callers side by side. The 1 GB index. Questions by meaning. An imported dictionary, which takes another branch.

**Least certain.**

- **That fewer checks mean less time.** For a folder question a check is a few bytes compared, and the memo is not free.
- **The natural vocabulary** is one collection about one subject, and its ten words are common ones. Rare words would walk far less.
- **How strongly near spellings share documents** was read from two indexes. The three strengths are ours.
- **The oracle takes the page's assumptions with it:** even draws, and a check that costs the same everywhere.
