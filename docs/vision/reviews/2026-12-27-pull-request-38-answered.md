# Pull request 38 answered: safe pruning under a mixed order, and a second reading of HYP-1's arithmetic

**Status: Proposed; nothing here is adopted, and nothing is registered.** Written 27 December 2026 for [S8-T48](../../tasks/S8-T48.md) by Claude Opus 5.6. The pull request's one page is taken unchanged: [safe ordered pruning](../research-track/independent/2026-12-27-safe-ordered-pruning.md), at `d951b8f3`.

**Whose a figure is:** *(page)* is the reviewer's page. *(worked again)* was run here on invented numbers, outside the repository. *(model)* was run here with the [reference model](../spec/reference/model.py). *(by hand)*, *(exact fractions)* and *(arithmetic)* were worked out here. *(reasoning)* is none of these.

**Named without a link,** because it is on its own branch: S8-T46 (the second registration of the list's end, and the order of research).

## In short

A search can save work if it can prove that a block of passages holds nothing for the list. [HYP-1](../research-track/hyp-1-bounds-for-any-plan.md) asks for such a proof when the *score* comes first. The reviewer does two things:

- reads HYP-1's arithmetic again, for one word;
- proposes the same kind of proof for lists where a *value* comes first, such as a price. The proof needs the best score **and** the best value a block could hold, put together as one place in the order: the **tuple**.

| | What was said | Is it right? | What follows |
| --- | --- | --- | --- |
| **The arithmetic** | The sketch holds for one present word | **Right,** each bound *(by hand; exact fractions)* | HYP-1's text and state stay as they are |
| **The first probe** | 3,301 of 200,000 plain corners too low; none with the margin | **Right** *(worked again)* | Nothing |
| **The tuple** | Safe under named conditions | **Right.** 34,137 pages of lists equal the model's, none differs *(model)* | Nothing now. A later extension of HYP-1, as the page itself says |
| **The second probe** | No differing list; 18,803 of 64,000 blocks skipped, 8,347 by the score alone | **Right** *(worked again)* | Its share says nothing of a real index ([why](#what-the-figures-hide)) |
| **The statements** | | 37 right, 1 wrong in part, 0 wrong, 0 stale, 5 not checkable | [The table](#the-statements-one-by-one) |

**Three things we found beside the page:**

- **Its list of the tuple's parts leaves one out.** If the order names only values, the score still stands after them (SPEC-MERGE-02). The page's code has it. Its text does not say it. A builder who follows the text alone loses a right result ([case 1](#the-smallest-cases-where-it-does-not-hold)).
- **Its probe cannot show that "equality is not enough".** It visits the blocks in rising order of the last tie field, so a later equal block always loses anyway.
- **The size of a block decides the gain.** With 8 rows a block it skips much. With 128, as [the store](../design/store.md#6-bounds) would have, and prices in no order, it may skip nearly nothing.

**No open question is added** ([why](#no-new-question)).

## The description, whole

> Proposed research only; one new dated record in the independent register (PR #37 is separate). No code, format, runtime, held-out set or default changes.
>
> - Independent review of HYP-1’s binary32 single-word bound: the proof holds for present positive counts under the prescribed arithmetic; 200,000 invented pairs, 3,301 plain violations, zero raised violations. This is not the registered 1a run or whole-query proof.
> - The reference model already correctly disables score-only skipping for value-first ordering. Preserve it. A conservative full rank tuple accommodates ascending/descending values, missing values, score steps, caps and cursors after eligibility. 4,000 invented local cases: zero different ranked lists against exhaustive sort; unsafe score-only pruning changed 821. Tuple arm skipped 18,803 of 64,000 blocks versus 8,347 for safe scalar. Counts only, not elapsed-time savings.
> - Reproduce both probes and check proof/limitations; defer any mixed-order prototype until a workload demonstrates need. Compare against compatible sorted index and no-summary baseline; keep exact facets/counts and provenance exhaustive. No novelty claim.
>
> S8-T45's independent replication of PR #37 and clarifications are welcome; keep those records and this follow-up distinct. S8-T46's research order stands as proposed, including protecting fresh judged sets. I have seen the research registrations and am not a blind writer; do not treat any output from me as blind. I did not open any held-out cases.

The sentence on not being a blind writer concerns [set 1](../../../research/sets/set-1/README.md). The orchestrator puts it to the maintainer. It is not settled here.

## The statements, one by one

**1** to **5** are the page's sections, **H** its head, **PR** the description. `u` is 2^-24.

| # | Where | Statement | |
| --- | --- | --- | --- |
| 1 | H | `9274ef6f` is `main`, package 0.14.7 | **Right** |
| 2 | H | There are reports of S8-T45 and S8-T46 | **Right.** Both stand on their branches, not on that `main` |
| 3 | PR | One new record; no code, format, runtime, held-out set or default | **Right:** one file, 68 lines |
| 4 | PR | It lies in the independent register, apart from pull request 37 | **Right** for the folder. [The register's own list](../research-track/independent/README.md) does not name it yet |
| 5 | 1 | Four operations depend on the count: three factors above the line, the division counted, and one below | **Right** *(by hand)*. HYP-1 has the same four |
| 6 | 1 | The ratio is at most ((1+u)/(1−u))⁴, below 1 + 8.01 u | **Right:** 1 + 8.000002 u *(exact fractions)* |
| 7 | 1 | Raised by 1 + 16 u and rounded once, more than 14 u is left | **Right:** 14.999999 u *(exact fractions)*. HYP-1 says 14.9 |
| 8 | 1 | Rounded counts stay in order | **Right** *(by hand)*: rounding to nearest never swaps two numbers |
| 9 | 1 | Every step from the length to the denominator keeps order; a larger denominator never gives more | **Right** *(by hand)*. HYP-1 tried 300,000 plans, none failed |
| 10 | 1 | Smallest numbers that are not 0: b × L ÷ A 2^-52; 1 − b 2^-24; k1 × norm 2^-72 | **Right** *(by hand; model at the corners)*. The first two are reached. The third is careful: 2^-52 is the least that can occur |
| 11 | 1 | Largest: norm 1 + 2^42, denominator below 2^48; numerator from 2^-20 to 2^57 | **Right.** Reached: 2^42, a little over 2^46, 2^56.09 |
| 12 | 1 | The quotient is above 2^-68 | **Right.** The least is 2^-61.9 *(by hand; model)* |
| 13 | 1 | That is far from numbers too small or too large | **Right:** the least normal number is 2^-126. HYP-1's first point for a second reader |
| 14 | 1 | Zeros are exact; a count of 0 is no posting and could divide by 0 | **Right.** The model passes only counts above 0; with k1 = 0 a count of 0 gives 0 ÷ 0 |
| 15 | 1 | Regrouping, fused steps, small numbers made 0: gates of their own | **Right:** SPEC-SCORE-02, and HYP-1's third point |
| 16 | 1 | This is one word and not a search | **Right** |
| 17 | 1 | A pair beaten in exact numbers may be left out; the margin is applied once | **Right** *(by hand)*. HYP-1's fourth point. Over chains of 1 to 5 such steps, 14,105 of 200,000 lie above the plain pair, 0 above the raised one *(model)* |
| 18 | 1 | A corner made for several pairs must enclose them all | **Right** *(by hand)* |
| 19 | 1, PR | 200,000 pairs; 3,301; 0; 3.954 | **Right** *(worked again)* |
| 20 | 1 | Among them counts above 2^24, k1 = 0, b = 0 and 1 | **Right:** 99,630, 49,847, 50,165 and 49,888 |
| 21 | 1, PR | It is not step 1a, which asks 10^8 parts and 10^5 searches | **Right** ([1a](../research-track/hyp-1-bounds-for-any-plan.md#1a-the-margin-proved-and-tested)) |
| 22 | 2 | HYP-1 speaks of score, step, cap, title and ties | **Right** ([the rest of a plan](../research-track/hyp-1-bounds-for-any-plan.md#the-rest-of-a-plan)) |
| 23 | 2 | SPEC-PLAN-15 lets a value lead, with other entries after it | **Right** ([part 4](../spec/04-plan.md)) |
| 24 | 2, PR | The model already turns off skipping by the score when a value leads, in `search_partition` and `could_missing_change` | **Right.** The rules are SPEC-MERGE-13 and SPEC-ANSWER-15 |
| 25 | 2 | Price 20 with score 10 seen, price 5 with score 1 not: no skip | **Right;** the model keeps the cheaper one |
| 26 | 2 | The smaller tuple wins, as in `rank_of`; scores negated; a step by the rounded quotient | **Right** (SPEC-SCORE-10) |
| 27 | 2 | Missing values stand last in both directions | **Right** (SPEC-MERGE-02) |
| 28 | 2 | The parts of the tuple: the entries, then key, hash, side, passage | **Wrong in part.** Between them stands the score, if the order does not name it. The page's code has it |
| 29 | 2 | Best parts taken from different candidates still make a bound | **Right** *(by hand)*: if no part is worse, the whole is not |
| 30 | 2 | A block strictly worse than the k-th kept may go, also under a cap; a better one later only raises the bar | **Right.** [Our design](../design/commerce.md) gives the reason for caps |
| 31 | 2 | Equality is not enough | **Right,** when a tie field is left out or bounded loosely. The page's probe cannot show it |
| 32 | 2 | Which passage gets the title must be settled first | **Right.** HYP-1 says so, and [case 2](#the-smallest-cases-where-it-does-not-hold) shows it |
| 33 | 2 | Not covered: doubles over parts, the asker's cap, joined channels, facets and counts, missing parts | **Right** ([below](#the-tuple-held-against-the-reference-model)) |
| 34 | 2 | A bound over all documents is only looser for a part of them | **Right:** HYP-1 says "only looser" |
| 35 | 3 | How the 4,000 cases are made, and that nothing else is in them | **Right,** read in the code. The second probe goes on from the first one's random numbers, so it depends on the first one's length |
| 36 | 3, PR | The table: 821; 8,347; 18,803; no list and no bound wrong; 29.38 and 13.04 % | **Right** *(worked again)* |
| 37 | 4 | HYP-1 compares with the full scorer **after** A1 | **Right** (its 1b) |
| 38 | PR | S8-T45 made pull request 37's models again; S8-T46 orders the research and protects fresh sets | **Right** ([the answer](2026-12-27-a-sixteenth-comment-answered.md)); S8-T46 read on its branch |
| 39 | 4 | What Ding and Suel show | **Not checkable** here. [Our sources](../research-track/sources-1-exact-and-elastic.md) read a part and agree |
| 40 | 4 | What the class of Lucene 4.7.1 did | **Not checkable** here, and on no page of ours |
| 41 | 5 | The programs were run in V8 | **Not checkable.** The counts are right |
| 42 | H | What the reviewer read whole and in part | **Not checkable** |
| 43 | H, PR | No held-out case was opened; the registrations were seen | **Not checkable** |

**Right 37, wrong in part 1, wrong 0, stale 0, not checkable 5.** Proposals and rules of method are not in the table. The page has no link inside the repository. Its two web links were checked for form and not opened.

## The two probes made again

Written again in Python from the page's code: the same generator and seed, each step rounded to binary32, the same order of draws. No JavaScript was run.

| Count | The page | Here |
| --- | ---: | ---: |
| Pairs; plain corner too low; raised corner too low | 200,000; 3,301; 0 | 200,000; 3,301; 0 |
| Largest excess, in u | 3.954 | 3.954 |
| Cases; blocks | 4,000; 64,000 | 4,000; 64,000 |
| Lists changed by the unsafe rule | 821 | 821 |
| Blocks skipped by the score alone | 8,347 | 8,347 |
| Blocks skipped by the tuple; lists changed | 18,803; 0 | 18,803; 0 |
| Bounds worse than a row of the block | 0 | 0 |

**Five other seeds** *(worked again)*: 3,204 to 3,383 plain corners too low, none raised, largest excess 3.56 to 4.00 u. The tuple skips 17,906 to 18,396 blocks, the score alone 7,823 to 8,285. The unsafe rule changes 824 to 893 lists. The tuple changes none.

### Faults planted, to see whether the probes can fail

| Fault | Seen? |
| --- | --- |
| Margin 1 + 2 u in place of 1 + 16 u | Yes: 30 of 200,000 |
| Margin 1 + 4 u | **No: 0,** with all six seeds. HYP-1's worst known pair, 5.996 u, does break it *(model)*. The proof carries the margin, not the probe |
| The block's second-best score taken as its best | Yes: 1,008 lists of 4,000 |
| A value taken from the wrong end | Yes: 2,174 |
| Missing values sorted first | Yes: 2,918 |
| One missing value makes the whole block count as missing | Yes: 1,997 |
| Bar taken before the cap | Yes: 100 |
| Bar taken from hidden rows | Yes: 219 |
| Bar taken from rows of the page before | Yes: 664 |
| Equal blocks skipped too, last tie field left out | **No: 0.** With the blocks visited in a random order: 124 |

With the whole tuple an equal block cannot occur in this probe, because each row has a number of its own. In a random order of blocks the tuple itself is still never wrong (18,650 skipped).

### What the figures hide

- **Where both rules may skip, they are close.** In the three orders that begin with the score or its step, the tuple skips 9,683 blocks and the score alone 8,347. The other 9,120 are in orders that begin with a value, where the score alone skips nothing *(worked again)*.
- **The rows lie in no order, and a block holds 8.** A small model of mine *(60 cases a row; price first, then score; k = 10; no cap)*:

| Rows | In a block | Different prices | Skipped, rows in no order | Skipped, rows nearly in order of price |
| ---: | ---: | ---: | ---: | ---: |
| 128 | 8 | 20 | 21 % | 86 % |
| 2,048 | 8 | 20 | 71 % | 95 % |
| 2,048 | 128 | 20 | **0.2 %** | 91 % |
| 2,048 | 128 | 1,000,000 | 26 % | 94 % |
| 16,384 | 128 | 20 | 37 % | 94 % |
| 16,384 | 128 | 1,000,000 | 77 % | 97 % |

So the share depends on how the rows lie, on the size of a block and of the collection, and on how many prices are alike. None of these is known for a real catalogue here.

## The tuple held against the reference model

The model's functions `word_hits`, `rank_of`, `first_k`, `finish` and `next_plan` were used as they are. 12,000 invented small collections, up to three pages each. Each block's score bound was built from its **largest count and shortest length**, raised by `1 + 2^-20` a word, the groups added in the plan's order and the title's exact part last. So both halves of the page were tried together.

| | |
| --- | ---: |
| Pages compared, hit for hit, evidence and all | 34,137 |
| Of them wrong | **0** |
| Of them with a cursor; with a cap; with a title part | 22,137; 23,731; 18,515 |
| Blocks; skipped | 470,604; 92,753 |
| Bounds worse than a real hit | 0 |

The same check fails when it should. Of 2,857 pages: a bound too low by a tenth gives 224 wrong, a value from the wrong end 983, one missing value read as all missing 608, the bar before the cap 79, the score left out of the tuple 15. **This is not step 1a:** 34,137 pages are fewer than 10^5 searches, the collections have at most 60 files, and no mark was fixed before.

| Rule of ordering | Does the argument cover it? | Why, or on what condition |
| --- | --- | --- |
| Value rising or falling | Yes | Least or greatest value held. Tried |
| Missing values | Yes | Last in both directions; a block is "missing" only if all of it is. Tried |
| Score | Yes | With HYP-1's margin on each word, groups added in the plan's order. Tried |
| `score_step` | Yes | The rounded quotient and the floor keep order. Tried |
| Score not named by the order | Yes, **if the tuple holds it** | The page's text leaves it out: case 1 |
| Ties: key, hash, side, passage | Yes | Exact least value or "below everything", and only strictly worse may go. Tried |
| Cap for each group | Yes | The bar is the k-th **after** the cap. Tried |
| Cursor | Yes | The bar holds only hits after the place, and the groups shown are counted. Tried |
| Title | Only with **finished** files | Case 2 |
| Rights and filters | Yes | They come before the bar; a bound over more is only looser. Tried |
| A shelf: no words, all scores 0 | Yes | Only finished hits count, the first passage of each file. Tried |
| The same hit in two parts | If the copies are truly alike | A copy of a kept hit is never strictly worse than it, so its block is read. If they differ: case 3 |
| The asker's second cap | No; it need not | It works on the whole list of `k` afterwards. A bar taken after that cap is not covered |
| Vectors | No | That list goes by nearness alone, whatever the plan's order: with prices 5 and 20 rising, the model puts the 20 first if it is nearer |
| Facets and counts | No | A block not read is not counted: the model's facet loses its row |
| Missing parts | No | With a value first, `could_missing_change` says `yes`. It must stay so |

### The smallest cases where it does not hold

All three by the reference model. In each, one of the page's conditions is dropped.

1. **The score left out.** Order: price, rising. k = 1. File `a`: price 5, the word once. File `b`: price 5, the word five times. The model gives `b`. A tuple of price and key alone says (5, `b`) is worse than (5, `a`) and skips `b`.
2. **The title given too early.** One file, two passages, k = 1. Their parts are `0x1.726504p+2` and `0x1.726506p+2`, the pair of [HYP-1's table](../research-track/hyp-1-bounds-for-any-plan.md#the-rest-of-a-plan). The title adds 122.21. Both sums round to 128.00142. The model shows the second passage, whose own part is larger. If the first gets the title as soon as it is read, the second looks strictly worse by its number and is skipped. The score is right and **the passage shown is the wrong one.** The page names this condition. It has a price: to know the best passage, the file's other passages must be scored, or have bounds of their own.
3. **Copies that are not alike.** One file in parts `p1` (score 1.52) and `p2` (7.69), another file in `p2` (6.51), k = 1. Everything read at once, `p1`'s copy counts, and the other file wins. With `p1` skipped, the first file wins. This needs a leaf that breaks the specification (one content, one score), and the answer would carry `unlike_doubles` only if both copies are seen.

## What is already here

| On the page | Where it stands |
| --- | --- |
| The four roundings, 8.01 u, 1 + 16 u | [HYP-1's sketch](../research-track/hyp-1-bounds-for-any-plan.md#a-proof-sketch-to-be-checked-by-a-second-reader) |
| Skipping by the score with caps, steps, ties, pages | HYP-1, "the rest of a plan" |
| The guard when a value leads | The model, SPEC-MERGE-13, SPEC-ANSWER-15 |
| Why one cap is safe | [Commerce](../design/commerce.md) and [merging](../spec/07-merging.md) |
| Least and greatest value of a block or a part | For a block: a paper of 1998 and, for a sort by a field, a product, both in [our sources](../research-track/sources-4-stopping-and-sufficiency.md). For a whole part: `ranges` in the draft [card](../spec/schemas/partition_cards.schema.json) |

## What is new in it

- **One bound for a mixed order.** No page of ours joins a score bound and a value's ends into one place in the order. HYP-1 stops at "`score_step`, then a value".
- **The ranges worked out step by step,** which HYP-1 left at "about 2^-66".
- **The frontier's rule in one sentence:** leave out by exact numbers, raise once.

**What it leaves out:**

1. **The score after the values** (row 28).
2. **That the engine has no values yet.** A price in the index and an order by it are steps [D1](../tasks/D1-records-and-values.md) and [D2](../tasks/D2-filters-and-orders.md), not started. Until then there is nothing to skip by.
3. **That a shop's question usually has facets.** They visit every match, so nothing may be skipped. The design says that [bounds are not needed there](../design/commerce.md#what-it-costs-and-what-it-should-give), and start only if questions *without* facets on a million items stay over 50 ms.
4. **That a price changes often.** Prices are meant to lie in a small file of their own ([D4](../tasks/D4-prices-in-a-small-file.md)). Least and greatest prices for each block would have to be written with it. The page does ask for the cost of updates.

## What it recommends, and the track's rules

| It asks | Does it fit? |
| --- | --- |
| Keep the guard; a later, optional extension; nothing waits for it | **Yes.** It fits HYP-1's own order: 1a first, the scorer's skipping after A1 |
| Another implementer makes the probes again | **Done** here |
| Check every number between, and the title's roundings | **Done** here for the reference model: a title's part lies between about 2^-88 and 2^40, and all its steps keep order *(arithmetic)*. Not done for the engine's kernel |
| Compare five ways before a prototype | **Yes.** Ways 1 and 2 are HYP-1's 1b. Ways 3 and 4 need values first |
| Way 3: stored ends for one value | A new stored form, so a **format step:** the maintainer's |
| Way 4: the index laid out in order of that value | It competes with HYP-1's 1c, which counts on passages in order of path *(reasoning)*. And each price change moves rows |
| "Authorized public collections" | A download is the maintainer's, each time |
| Marks fixed before a judged run | **Yes,** that is [the track's rule](../research-track/README.md#how-a-hypothesis-is-registered). The page sets none. "No net work benefit" would need a number |
| Stop at one differing result | **Yes,** HYP-1's own rule |
| Wait until a workload shows the need (description) | **Agreed.** None is known here |

**Neither adopted nor refused.** To become a hypothesis it needs a sentence a run can refute, a baseline that can win and marks, on a page of its own. That is not done here.

## No new question

- **Is this HYP-1's second reader?** HYP-1 asks for one, and the track says it should be a person, or at least a model of another family. By its own words the reviewer is that. But the page does not claim the role. It asks that somebody else check the proof. And nothing waits for the answer today: step 1a has not been run. **The maintainer should be asked when a task for 1a is filed.** Until he says so, HYP-1 still has no second reader.
- **The tuple** needs no answer before values are built.

How far the reading goes, by the four things that HYP-1 wants a second reader to look at first:

| HYP-1's point | On the page |
| --- | --- |
| 1. No number too small or too large | Yes, with bounds |
| 2. Counts above 2^24 | Yes |
| 3. The kernel does these steps in this order, in every build | **No:** named as a gate of its own |
| 4. The same for a frontier | Yes |

## What this agreement is worth

**Something:** two models of different families, one after the other, find no gap in a proof of a few lines, and every number between is worked out. That is more than one family reading itself.

**Not much more:**

- The reviewer read HYP-1's sketch before writing. Agreement after reading is weaker than a proof found apart.
- I am of the family that wrote HYP-1. My check of the page adds care and no new eyes.
- My probes follow the page's code. Equal counts show it was copied rightly. The other seeds, the planted faults and the run on the reference model are a little more.
- **It is not step 1a,** and not the second reader, unless the maintainer says so.

**Not checked.** The paper and Lucene's class. The engine's kernel. Any time, byte or real catalogue. Whole numbers near 2^53 as values.

**Least certain.**

- That a block of 128 is the size that would be used for values. It is the design's size for lists of words.
- That a layout in order of price would work against folders as runs. It is reasoned from two pages and not tried.
- That my 12,000 small collections hold every kind of tie that matters.

**The new record is not yet in [the reviewer's register](../research-track/independent/README.md).** The register is the reviewer's and was not edited.
