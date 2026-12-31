# Pull request 42 answered: a declared record, routing by relation, and one witness for each distinct value

**Status: Proposed; nothing here is adopted, registered, designed or run.** Written 30 December 2026 for [S8-T61](../../tasks/S8-T61.md) by Claude Opus 5.6. The pull request is taken unchanged, at `38ab3920`: the page on [relation-aware evidence routing](../research-track/independent/2026-12-28-relation-aware-evidence-routing.md), called *the page* here, and four lines in that folder's README.

**Whose a figure is:** *(toy)* is one of the reviewer's three programs on invented records, made again here outside the repository, to the letter. *(changed copy)* is such a program with one thing altered by us; it never stands in for the first. *(stage)* was measured in [the ladder's 1 GB stage](../../../benchmarks/ladder/1gb/README.md). *(arithmetic)* is a plain sum on figures that stand elsewhere. *(reasoning)* is none of these. **No index was built, no question asked of an engine or a model, and no web page opened for this answer.**

## In short

A caller sometimes needs a known fact about a known thing: the length of one item, say. The reviewer asks whether a small optional layer in the host can fetch such facts better than plain search, when the records have a declared form. Three toys say yes, on records made for it. The page claims little from them, and its order of work fits the rules here.

| | What was said | Is it right? | What follows |
| --- | --- | --- | --- |
| **The three toys** | 26 fixtures, a table of 147 cells, a table of 12 | **Right to the last digit,** every cell *(toy)* | [The toys](#the-toys-made-again) |
| **A route by schema finds most** | "By construction", the page says | **Right, and more so than it says:** the route's filter picks exactly the rows that the generator marked as true | [Below](#a-how-much-is-the-generators-own-construction) |
| **One ranking of thirty beats retries** | In the two milder profiles | **Right as counted,** and with twenty other seeds. **Most of the lead over the fixed retries is in the counting:** they are charged for rows they already hold | [Below](#b-does-one-ranking-of-thirty-beat-retries-on-other-seeds) |
| **Ten rows cannot settle that there is one value** | 260 of 508 conflicts missed | **Right,** for a list that came back full. Our answers do not say that a list is full | [Below](#d-a-cap-cannot-certify-a-single-value) |
| **The proposals** | A host first, the engine only after a trial | **They fit.** A host can try most of it today | [The proposals](#the-proposals-beside-the-rules) |

**Two things found beside the page:**

- **The route can be wrong without a sign.** Write one true record in ten in other words, and the route itself reports a single value in 65 to 73 of 500 worlds that hold a conflict *(changed copy)*. The page's table shows 0 there, because its generator never makes such a record.
- **The engine already lists every line of a declared form.** `scan` does it, page by page, inside the asker's rights and at one state of the index. That is the plain control the page's third toy lacks.

**No question goes to the maintainer.** VQ-398 stays free.

## The description, whole

Pull request 42, "Research: relation-aware evidence routing and distinct witnesses":

> **Proposed research only, for the implementation session after the Wednesday night pause.** User requested more small algorithm experiments and a tested design handoff. No engine, contract, format or package changes. No held-out cases, model calls or laptop load.
>
> - 26 parser probes: exact typed record validator matches all; loose substring accepts 15 rejected cases.
> - 7,500 generated worlds across three correlated profiles: narrow trusted-schema routing is strong by construction; wider joint candidate retrieval wins over selective lexical retries in the less hostile profile. No general prose semantic claim.
> - 1,000 single-key histories: scope-checked distinct-value witnesses match the full oracle; flat top10 misses 260/508 conflicts; selecting a global first witness before rights loses values in 645/1,000 histories. Count checks, lookup and maintenance as well as witness bytes.
>
> **Recommendation:** optional host-side scoped key/value witness retrieval for known schemas, preserve general joint full-query retrieval and unknown/prose fallback, expose only observed assertions plus independent coverage. Compare against plain scoped lookup and J30+packing, not just weak lexical baseline. Keep HYP-10 4B reader and true incremental index priorities unchanged; do not use C0/Set 1 to tune. Reproduce the three probes and propose a fresh independent test design after the pause; no implementation or decision requested now.
>
> Record includes primary references, standalone test scripts, negative results, design and benchmark gates.

## The statements, one by one

**H** is the page's head, **Q** its question and correction, **1** to **3** the experiments, **D** the recommended design, **R** Reproduce, **I** the four lines in the folder's README. Proposals and requests are not in the table; they are [further down](#the-proposals-beside-the-rules).

| # | Where | Statement | |
| --- | --- | --- | --- |
| 1 | H | The baseline read is `ded89b10` | **Right:** it was `main`. Since then only [S6-T91](../../tasks/S6-T91.md) came, which changes no contract and no answer |
| 2 | H | What the reviewer read; that the programs ran in a hosted V8; no engine, model or held-out case | **Not checkable.** The page's figures are those the programs give |
| 3 | H | The maintainer asked for small tests and a handoff | **Not checkable** here |
| 4 | Q | Balancing by words (pull request 41) showed no generally useful mechanism, and S8-T59 made it again | **Right:** [our answer](2026-12-28-pull-request-41-answered.md) |
| 5 | Q | There, choosing at random was a stronger control than the rankings | **Right:** about 120 of 1,000 against 34 and 49. The 120 is an expected value and not a run |
| 6 | Q | The ladder's two-file questions have two witnesses of one fact | **Right:** [the ladder's page](../../ladder/README.md) |
| 7 | Q | S8-T52 wrote rules that keep the two apart | **Right:** rule 4 of [the rules for a case](../../../research/sets/c0-rules-for-a-case.md) |
| 8 | Q | S8-T60 changed HYP-10's reader to a 4B model before any counted case | **Right:** [S8-T60](../../tasks/S8-T60.md). HYP-10 is registered and not run |
| 9 | Q | C0 has "blindness rules" | **Wrong in part.** The set is [held out but not blind](../tasks/C0-held-out-evidence-set.md): its questions will lie open in the repository. What the page asks, not to make or tune on them, is right |
| 10 | Q | What the four papers say | **Not checkable** here. The page says that it read abstracts only |
| 11 | 1 | 26 fixtures, 4 in the grammar, 22 to reject; the typed parser misses none, the loose one accepts 15 | **Right** *(toy)* |
| 12 | 1 | What the fixtures include | **Right,** read in the program |
| 13 | 1 | Syntax cannot show that a well-formed record is false | **Right** *(reasoning)* |
| 14 | 2 | 7,500 worlds of 100 rows, three profiles, ten seeds, five classes of 50 a seed | **Right** *(toy)* |
| 15 | 2 | What the five classes hold | **Right,** read in the program. The fifth is made by the first one's rule, with other draws |
| 16 | 2 | P0 is all distractors with a relation word, P1 about 65 % neutral, P2 about 90 % with fewer repeats | **Right,** read in the program |
| 17 | 2 | The marks of true rows are used only after ranking | **Right** to the letter. [But](#a-how-much-is-the-generators-own-construction) the route's filter picks the same rows as the marks |
| 18 | 2 | The profiles share their seeds and are not independent trials | **Right** |
| 19 | 2 | What the seven arms do | **Right,** read in the program |
| 20 | 2 | Every arm is held to 30 candidate visits, repeats counted | **Right.** [What it does to the retries](#b-does-one-ranking-of-thirty-beat-retries-on-other-seeds) is not said |
| 21 | 2 | The simulator reads everything; visits are neither time nor work | **Right** |
| 22 | 2 | The table, 147 cells | **Right:** every cell, to the digit *(toy)* |
| 23 | 2 | 263 blind in P0; 813 against 232 in P1; 1,849 against 1,023 in P2 | **Right** *(toy)* |
| 24 | 2 | The schema route: 1,722, 1,722 and 1,849 of 2,000, with 30,999 visits (12.4 a query) and three searches | **Right** *(toy)* |
| 25 | 2 | Its gain is by construction | **Right** |
| 26 | 2 | In P2 the pool of thirty holds all 500 mixed cases and the packing returns 349 | **Right** *(toy)*. The parser cannot see prose, so a prose row below the tenth place is not chosen |
| 27 | 2 | Without the schema filter the phrase route finds 1 of 2,000 in P0 and equals the schema route in P2 | **Right** *(toy)*, in P2 with 38,315 visits against 30,999 |
| 28 | 2 | Selective retry does not beat the thirty in P1 or P2; in P2: 1,673, 59,280 visits, 4,740 calls, 124 false single values | **Right** *(toy)* |
| 29 | 2 | The thirty give no false single value in P2 | **Right** *(toy)*. In P1 they give 73, more than the retry's 8; the table has it and the text does not |
| 30 | 2 | The section's title: routing matters more than balancing words | **Wrong in part.** The route's lead is built in. The thirty's lead in P2 over the fixed retries goes when these skip rows they hold |
| 31 | 2 | No forbidden and no wrongly typed row in any output | **Right** *(toy)*, and by construction, as the page says |
| 32 | 3 | After ten equal records the flag says one value, after eleven it says conflict | **Right** *(toy)* |
| 33 | 3 | A cap of k cannot certify a single value | **Right** for a list that is full. A list shorter than k, from a search that left nothing out, can |
| 34 | 3 | How the 1,000 histories are made | **Right,** read in the program |
| 35 | 3 | The table, 12 cells | **Right:** every cell *(toy)* |
| 36 | 3 | Grouping matched the oracle in all 1,000, with 1,494 reads against 9,080, 10,344 checks and 1,998 probes | **Right** *(toy)*. It could not have failed: it looks at each group until it finds a witness. [The checks of the flat way](#c-is-grouping-fewer-reads-than-reading-everything) are not given |
| 37 | 3 | The first witness taken before the scope check loses values in 645; the global count is wrong in 490 | **Right** *(toy)* |
| 38 | D | HYP-10 and a fresh suite decide whether a larger pool and better packing help the reader | **Wrong in part.** HYP-10 sets the marked lines against today's first passages. It says whether such a trial is worth making. The pool and the packing would need a trial of their own, and none is in C0's table |
| 39 | D | SPEC-PLAN's filters and group caps are proposed, and are related | **Right:** SPEC-PLAN-14 and -17 in [part 4](../spec/04-plan.md). It binds no build; [D2](../tasks/D2-filters-and-orders.md) and [D5](../tasks/D5-groups-and-caps.md) are not started |
| 40 | D | SPEC-RIGHTS-01, -03 and -04 are proposed, and hidden documents change no visible order, count, coverage or diagnostic | **Right:** [part 9](../spec/09-rights-ownership-freshness.md). -04 excepts a partition's `sequence` and the `data_digest` made from it |
| 41 | D | The toy does not show that the engine has positions or filters | **Right.** Phrases exist today, in `find`. Filters on declared values do not |
| 42 | D, I | HYP-10 and true incremental updates come first | **Right:** place 3 of [the agenda's order](../../../research/agenda.md#7-one-order-of-work), and the maintainer's word in [S8-T55](../../tasks/S8-T55.md) |
| 43 | R | The programs need no file, network or library, and how the fixture probe is put together | **Right,** read in the programs |
| 44 | I | The route wins in the constructed cases; a wider list beats selective retries on the less hostile profiles | **Right** *(toy)*, with rows 25 and 30 beside it |

**Right 38, wrong in part 3, wrong 0, stale 0, not checkable 3.** None of the three that are wrong in part touches what the page asks for: the default stays as it is, and a host tries first.

## The toys made again

Written again in Python from the page's three programs. No JavaScript was run. **All 147 cells of the second experiment and all 12 of the third agree to the digit,** at the first run. So do the fixtures' counts (26, 4, 0, 15), the two flags at ten and eleven records, and every count in the text.

**What had to be got right** *(each was turned wrong once, to see; 315 counts by class, arm and profile)*:

| Detail | Turned wrong |
| --- | --- |
| `>>>` moves zeros in from the left | 100 of 315 change |
| The logarithm's last bit | None changes, one step up or down |
| The joint order compares by a chain of subtractions, not by two sums | None changes |
| `$` in a JavaScript pattern matches at the very end only; in Python it also matches before a last line break | Not turned; it would accept the fixture with a line break |

### What the programs count and the page does not print

*(toy)* Rows marked * are counts of ours; the page's programs do not make them. "Thirty" is the page's `joint30Typed`, "fixed" its `fixedFacets`, "retry" its `adaptive`.

| | P0 | P1 | P2 |
| --- | ---: | ---: | ---: |
| Different rows in the pool, thirty * | 75,000 | 75,000 | 75,000 |
| Different rows in the pool, fixed * | 56,016 | 49,740 | 34,921 |
| Different rows in the pool, retry * | 56,016 | 49,740 | 41,953 |
| Searches the retry made, of at most 7,500 | 7,500 | 7,500 | 4,740 |
| Pool holds everything needed, thirty (of 2,500) | 0 | 1,215 | 2,500 |
| Rows the asker may see that name the item * | 226,160 | 241,432 | 247,474 |
| Rows the schema route lets through * | 5,999 | 5,999 | 5,999 |
| Of these without a mark of truth * | **0** | **0** | **0** |
| Marked records that the route leaves out * | **0** | **0** | **0** |
| Complete, records alone, without the first ten * | 1,722 | 1,722 | 1,722 |
| Complete, thirty filled by rank and not by the parser * | 0 | 0 | 1,023 |

- **In P0 and P1 the retry never stopped early.** It is there the same as the fixed arm, in every count. So "selective" was tried in P2 only.
- **All of the thirty's lead over the ten comes from the parser.** Filled by rank they give what the ten give.
- **Every false single value comes from a world with a conflict.** The class with a missing fact cannot give one: no record of the absent relation is in the grammar.

**Is what is printed a fair picture?** For its conclusions yes. The page warns of the main things itself: built by construction, not independent, no time measured. Two things it does not say: that the retries are charged for repeats, and that the flat ten also cost rights checks.

## The assumptions, challenged

### (a) How much is the generator's own construction?

**All of the schema route's lead.** The route asks for the schema's name, the item, the relation, the unit and the date. In this generator only true rows have all five. So "filtered by the route" and "marked as true" are the same rows, in all 7,500 worlds. Reading every row that names the item and parsing it gives the same counts as the route.

**What the "mixed" column already shows.** There each fact is a record with a chance of two in three *(arithmetic)*. Both are records in 222 of 500 worlds, and in P0 and P1 the route completes exactly those 222. In P2 the first ten of the plain ranking add 127 more, to 349. **So the route finds the share that was written as records, and plain search has to find the rest.**

**Now let a share of the true records be written in the page's own prose** *(changed copy; pairs are the two pair classes together, of 1,000; the others of 500)*:

| Share outside the grammar | Schema route, P0 | P1 | P2 | The thirty, P1 | P2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Pairs complete:** none | 1,000 | 1,000 | 1,000 | 494 | 1,000 |
| one in ten | 874 | 864 | 925 | 422 | 925 |
| one in four | 667 | 636 | 804 | 308 | 804 |
| half | 351 | 325 | 636 | 169 | 636 |
| all | 0 | 0 | 435 | 0 | 435 |
| **Conflicts complete:** none | 500 | 500 | 500 | 201 | 500 |
| one in ten | 380 | 381 | 429 | 148 | 429 |
| half | 84 | 72 | 247 | 28 | 247 |
| **Conflicts reported as one value:** none | 0 | 0 | 0 | 73 | 0 |
| one in ten | **73** | **71** | **65** | 103 | 65 |
| one in four | 145 | 139 | 143 | 113 | 143 |
| half | 149 | 156 | 138 | 95 | 138 |

- **The route is as good as the share of facts that keep the form,** and in the mildest profile it is no better than one ranking of thirty at any share.
- **Its silence is the danger.** A value written in other words is not seen, and what is left looks settled. The page's own rule, to report *partial* when a record in scope does not parse, helps only where the odd text stands inside the declared collection.

### (b) Does one ranking of thirty beat retries on other seeds?

**Yes, as the page counts.** Twenty further seeds, 4,000 worlds with an answer a profile *(toy, other seeds)*:

| Complete, of 4,000 | P0 | P1 | P2 |
| --- | ---: | ---: | ---: |
| One ranking of ten | 0 | 0 | 2,036 |
| One ranking of thirty | 0 | 1,645 | 3,692 |
| Fixed retries | 0 | 20 | 3,512 |
| Selective retry | 0 | 20 | 3,313 |
| Blind | 472 | 410 | 394 |
| Schema route | 3,431 | 3,431 | 3,692 |
| Phrase route | 6 | 3,191 | 3,691 |
| Seeds in which the thirty beat both retries | 0 of 20 | 20 of 20 | 20 of 20 |

Twenty seeds from another start give the same picture (1,619 against 18 in P1; 3,696 against 3,515 and 3,342 in P2).

**But the retries are charged for rows they already hold.** The thirty see 30 different rows a world. The fixed retries see 22, 20 and 14. Let each retry skip what it has, so that every arm sees up to 30 different rows *(changed copy)*:

| Complete | P1, the page's seeds (of 2,000) | P2 | P1, twenty further (of 4,000) | P2 |
| --- | ---: | ---: | ---: | ---: |
| One ranking of thirty | 813 | **1,849** | 1,645 | **3,692** |
| Fixed retries, new rows only | 715 | **1,849** | 1,491 | **3,692** |
| Selective retry, new rows only | 715 | 1,738 | 1,491 | 3,454 |

- **In P2 the fixed retries draw level, in every seed.** In P1 the thirty stay ahead, in 10 of the page's 10 seeds and in 19 of the further 20.
- **What stays against the selective retry is its early stop.** It loses only in worlds with a conflict (389 of 500 against 500), and calls 111 of them settled. The page's advice, not to make it the default, stands on that alone.

### (c) Is grouping fewer reads than reading everything?

**Yes, if the map is already there.** The same 1,000 histories *(changed copy; the first row is the page's)*:

| | Conflicts missed, of 508 | Records read | Rights and freshness checks | Worlds with more than the cap |
| --- | ---: | ---: | ---: | ---: |
| The first ten | 260 | 9,080 | 19,467 | 796 |
| The first 20 | 123 | 16,297 | 32,158 | 619 |
| The first 30 | 47 | 21,528 | 40,448 | 393 |
| The first 50 | **0** | 25,476 | 46,604 | 0 |
| Grouped by value, one witness each | **0** | 1,494 | 10,344 | — |
| Every record of the key, once | **0** | 25,476 | 46,611 | — |
| Every record, stopping once two values are seen | **0** | — | 34,620 | — |

- **The cap of 50 misses nothing because no history has more than 50 records the asker may see.** That is the generator's limit and no property of 50.
- **Grouping makes 22 % of the checks of a full reading, and about half of those of the flat ten.** The page compares reads with reads and does not say that the ten also cost checks.
- **Building the map once handles all 46,611 rows.** For a single question the plain reading is cheaper *(arithmetic)*. The map pays only when a key is asked again before its records change.
- **Its work shows what is hidden.** 5,401 of the 10,344 checks fall on groups that hold only hidden or outdated records. The answer stays clean; the time does not. A map that holds only current records this asker may see has no such groups.

### (d) "A cap cannot certify a single value"

**It holds, and our answers do not claim otherwise. They also do not warn.**

| | What it says today of completeness | What it does not say |
| --- | --- | --- |
| [`search_knowledge`](../../../contracts/tools/search_knowledge.result.schema.json) | `truncated` and `pending_files`: files in scope that are not fully indexed. Empty is no proof of absence | **That more passages matched than the `top_k` returned.** So a list of ten says nothing on an eleventh, in either direction |
| `find` | Pages over all hits for all its words or a phrase, with a cursor bound to one state of the index | Anything on meaning, or on the same fact in other words |
| [`scan`](../../scan.md) | Every line that matches a pattern, page by page. `next_cursor`, `stopped`, `files_capped`, `not_scanned` and `truncated` say what was left out | The same. And a record over two lines |
| [The evidence design](../design/evidence.md#what-complete-means) *(proposed)* | "Complete" means that every file the index knows of, inside the caller's rights, was searched | That every value was returned. What was found and not shown is another field |
| The draft specification, [part 6](../spec/06-answer.md) *(proposed)* | Which parts were searched, in ten states | The same |

**The page's "complete" and ours are two words.** Ours speaks of looking. The page's speaks of having all matching records. A host that uses both needs two names.

**The plain way to certify exists.** A record of one line with a declared form can be written as a pattern for `scan`, with `^` and `$`. When the last page has no cursor, and nothing was stopped, capped or truncated on any page, the host has every matching line of the indexed text that its asker may see. `scan` refuses an old cursor when the index has moved on. Then "one value among the records of this form" is a true sentence. It says nothing of prose, nor of files outside the index. *(Read in the documents and not run.)*

**The draft has a way too** *(reasoning)*. A cap of one hit for each value (SPEC-PLAN-17), with rights applied first, returns each value once. If fewer than `k` come back, every part was searched, and each document declares the value, no further value matches the plan. That is the page's third experiment without a map of its own.

**The ladder's "whole" does not touch it.** In [the 1 GB stage](../../../benchmarks/ladder/1gb/README.md) ([S9-T29](../../tasks/S9-T29.md)) it means that every planted place is among the first ten. The places are known beforehand, so it is a measure of finding and never a claim made to an asker. No planted question there has two values for one fact. A kind with two *different* facts is named in [S8-T59](../../tasks/S8-T59.md) and is not on `main`, so nothing is leaned on it here.

## The proposals beside the rules

| The page proposes | Whose it is | What it would need |
| --- | --- | --- |
| The default stays; prose uses today's search | Nobody's: nothing moves | **Agrees** |
| The reader's ceiling first | [HYP-10](../research-track/hyp-10-the-readers-ceiling.md), registered | C0's cases, and a named person (VQ-391) |
| Typed requirements, kept **inside a host**: schema, item, relation, unit, date, budget | **A host's** | Nothing. `scan` and `find` fetch, the host parses. [The fifteenth answer](2026-12-27-a-fifteenth-comment-answered.md#host-or-engine-where-the-line-falls) draws the same line |
| The same requirements **handed to the engine** | **The maintainer's** | A word of the contract. The draft has declared values and filters ([D1](../tasks/D1-records-and-values.md), [D2](../tasks/D2-filters-and-orders.md)), which wait for decisions already listed (VD-57, VQ-113) |
| Witnesses chosen by distinct value, from a map in the host | **A host's** | Nothing from the engine. The map is made for one asker and one state of the index, and thrown away when either changes |
| One pinned state of the index for all witnesses | **A host's,** in part | `find` and `scan` refuse a cursor from an older state. Between two calls of `search_knowledge` a host can compare the generation and cannot hold it |
| `unknown`, `one value`, `several values` for each relation | **A host's.** In the engine's answer: **the maintainer's** | In a host nothing. In the engine a new word, and a claim on meaning that no answer makes today |
| `complete` or `partial` beside it | **A host's** | Another name than "complete", which [the design](../design/evidence.md#what-complete-means) uses for looking |
| Two conflicting values that do not both fit are reported and never dropped in silence | **A host's** | Nothing. The design's `left_out` says the same of passages |
| A key-to-value structure **in the index**, with updates | **The maintainer's** | A step in the form on disk and a new capability. Only after a host's trial shows a gain, and **after the incremental update,** which would have to carry it too |
| Parity with a full scan after each change: the last witness replaced, deleted or relabelled; a date passed | Whoever builds such a structure or map | A test of its own. The engine has no effective date |
| A count or a status taken from groups over all documents | **Nobody's: refused** | The page refuses it too. SPEC-RIGHTS-01 and -08 forbid it in the draft, and [the engine's rule](../../authorization.md) forbids it today |
| A fresh evaluation, written in the open, judged apart from who made the rules | **A later registered trial's** | [The track's form](../research-track/README.md#how-a-hypothesis-is-registered): one sentence a run can refute, a baseline that can win, a pass and a stop mark, all fixed before a question is written. Judged once |
| Set 1 and C0 not used to make the matching rules | The rules here | **Agrees** with [the folder's rules](../../../research/README.md#the-rules-for-everything-in-this-folder). This trial is not in C0's table and does not ask to be |
| Baselines: the thirty with packing, and a plain lookup by key | That trial's | **Agrees.** One is missing: every line by `scan`, and the host's parser |
| The long list of measures, with the parser's and the map's own cost | That trial's | [The protocol](../research-track/benchmark-protocol.md) has most of it. **It must name one main comparison** |
| Zero wrong scope, zero visible difference by hidden documents | That trial's | **Agrees:** the protocol's gates are counts that must be 0 |

### The rights behaviour it asks for

| Asked | Holds today, by a test | In the draft *(proposed)* | Does not exist |
| --- | --- | --- | --- |
| Hidden documents are left out before anything is counted or ranked | [`apply_test.zig`](../../../zig/src/tests/apply_test.zig): "a hidden label domain inside one root is indistinguishable from absent in every payload" | SPEC-RIGHTS-01 | — |
| They change no byte of an answer | The same test, for the calls it makes | SPEC-RIGHTS-04; `test_hidden_documents_change_not_one_byte`, on the reference model | — |
| A hidden thing answers like one that never was | The same test asks for an id that never existed | SPEC-RIGHTS-03 | — |
| Grouping equal passages reads no hidden copy | [`passages_test.zig`](../../../zig/src/tests/passages_test.zig): "hidden copies change neither the answer nor the work done" | — | The same for groups by a *value*: no such groups exist |
| No side channel | **Not held:** the time a hidden word takes is [measured and disclosed](../../authorization.md#known-limits-and-scale-choices) | — | A test for the time of a map of values |
| A cache bound to scope, state, schema and plan; a revoked right ends it | — | — | Any rule or test. It is the host's cache, and so the host's test |

## What goes to the maintainer

**Nothing.** Three things in the page are his: a requirement handed to the engine, a status word in its answer, and a structure in the index. The page asks for none of them now, and the first is already among his listed decisions. They would be put to him when a host's trial has shown a gain. His own order, the incremental update first, is what the page asks to keep.

## What a later trial should take from the page

Offered to it, and binding it in nothing:

1. It is a host's trial, comes after the reader's ceiling, and changes nothing in the engine.
2. The control to beat is every line of the declared form by `scan` with the same parser, and only then one ranking of thirty.
3. A counted share of the true facts stands outside the declared form, and the results are given for each share.
4. A conflict reported as one value is counted by itself for every arm, the route included.
5. Every arm is held to the same number of *different* rows, and the calls it made are counted beside them.
6. "One value" is said only when the search of the declared collection is shown to have ended, and never from a list that came back full.
7. Rights checks, the making of the map and its renewal are counted, with the number of questions after which it pays.
8. The last witness an asker may see is deleted, replaced and relabelled in turn, and each time the answer equals a fresh full reading.

## What this agreement is worth

The toys were copied from the page's own programs. That every cell agrees shows that they were copied rightly and that the page prints what its programs give. It shows nothing of the engine. The shares outside the grammar are ours, and no file was counted to choose them. The page and this answer are both written by models.

**Not checked.** The four papers. What the reviewer read. That a host's pattern for `scan` works as described: its page was read and no engine was asked.

**Least certain.**

- **That skipping rows already held is what a real retry could do.** An engine would have to be asked for more than ten and the host would drop the repeats, so the repeats still cost something. The truth for a real system lies between the two tables.
- **That a value in other words is the common way to miss a conflict.** It is the one the toy could show.
- **The way to certify by a cap of one for each value,** which rests on a specification nobody has built.
