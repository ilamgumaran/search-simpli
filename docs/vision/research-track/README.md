# The research track

**Status: Proposed.** Opened 24 December 2026 by [S8-T14](../../tasks/S8-T14.md), after [a design brief](../reviews/2026-12-24-evidence-product-design-brief.md) that reached the repository at the maintainer's wish. The answer to the brief lies beside this folder: [the brief, answered](../reviews/2026-12-24-evidence-product-design-brief-answered.md).

## What it is, and what it is not

It holds what others have published on eight questions that matter to this engine, and for each a question that a run could refute.

- **It is research.** Nothing here is a design, a decision, a promise or a plan with a date. The design is in [design/](../design/README.md), decisions in [decisions.md](../decisions.md).
- **Nothing here is adopted.** A hypothesis that passes becomes a proposal like any other and goes its [usual way](../governance.md).
- **Nothing here is claimed as new.** The strongest sentence allowed is: *we found no published work that does this, after these searches.*

**What runs now, who works on it and how to take part** stands in [`research/`](../../../research/README.md) at the root of the repository, with the [question sets](../../../research/sets/README.md). The pages stay here.

## The pages

| Page | What it holds |
| --- | --- |
| [sources-1-exact-and-elastic.md](sources-1-exact-and-elastic.md) | Researcher one, as written: finding the first *k* exactly with less work, stopping and going on |
| [sources-2-storing-and-changing.md](sources-2-storing-and-changing.md) | Researcher two, as written: storing and changing an index, crashes, flash |
| [building-within-fixed-memory-in-published-work.md](building-within-fixed-memory-in-published-work.md) | What papers and three search libraries say about building an index within a fixed memory and joining its parts, and whether the joined files equal a one-pass build; handed in by a second session, verified for [S8-T78](../../tasks/S8-T78.md) |
| [sources-3-vectors-and-judging.md](sources-3-vectors-and-judging.md) | Researcher three, as written: vectors by cost, how evidence for an answer is judged |
| [sources-4-stopping-and-sufficiency.md](sources-4-stopping-and-sufficiency.md) | When a search may stop, and what counts as enough; read for [S8-T15](../../tasks/S8-T15.md) |
| [hyp-1-bounds-for-any-plan.md](hyp-1-bounds-for-any-plan.md) | Bounds that hold for every plan in binary32; the fault in the store's page |
| [hyp-2-a-small-delta.md](hyp-2-a-small-delta.md) | One base and one small delta; the crash oracle; the order of writes on Apple systems |
| [hyp-2-the-models-run.md](hyp-2-the-models-run.md) | HYP-2's models of 2a, 2d and 2b, run once on 31 December 2026 for [S8-T66](../../tasks/S8-T66.md); 2c not run. No verdict on a whole step |
| [hyp-3-vectors-by-cost.md](hyp-3-vectors-by-cost.md) | A scan of bytes that proves its answer; what vectors cost by size |
| [hyp-4-stop-and-go-on.md](hyp-4-stop-and-go-on.md) | What is final in a stopped answer, and what a token must bind |
| [hyp-5-a-stop-that-is-proved.md](hyp-5-a-stop-that-is-proved.md) | When unread parts cannot change the outcome of a stated goal, and what proving that saves |
| [hyp-5b-where-the-warning-is-rare.md](hyp-5b-where-the-warning-is-rare.md) | The second registration of HYP-5: the same stop, every value kept, and the two questions a host would ask by hand |
| [hyp-5b-count-before-the-run.md](hyp-5b-count-before-the-run.md) | A small count on a real collection, registered and not run: which result puts HYP-5b's run off. *(Added 24 December 2026, S8-T30: run once; HYP-5b's run is [not put off by it](hyp-5b-count-before-the-run.md#as-run))* |
| [sources-5-resources-and-control.md](sources-5-resources-and-control.md) | Sharing memory and work among many, and limits that adapt; read for [S8-T18](../../tasks/S8-T18.md) |
| [hyp-6-a-target-that-moves.md](hyp-6-a-target-that-moves.md) | Whether a controller that moves one limit beats plain settings |
| [sources-6-where-a-list-ends.md](sources-6-where-a-list-ends.md) | Ending a ranked list: fixed numbers, gaps, knees, score models, learned cuts, products; read for [S8-T19](../../tasks/S8-T19.md) |
| [hyp-7-where-a-list-ends.md](hyp-7-where-a-list-ends.md) | Whether a cut that looks at the scores beats the best fixed number |
| [hyp-7b-on-fresh-questions.md](hyp-7b-on-fresh-questions.md) | The second registration of HYP-7: one cut for two libraries, on fresh questions. **Not to be opened by whoever writes questions for [set 1](../../../research/sets/set-1/README.md)** |
| [sources-7-a-small-layer-of-meaning.md](sources-7-a-small-layer-of-meaning.md) | Meaning taught by the files themselves, widening and its harm, the bar of outside models, products; read for [S8-T35](../../tasks/S8-T35.md) |
| [alternates-in-the-index-in-published-work.md](alternates-in-the-index-in-published-work.md) | Alternate words or weights written into the index once: what they gain, weigh and cost, which forms keep exact matches first, what fits a phone; read for [S8-T77](../../tasks/S8-T77.md) |
| [hyp-8-a-small-layer-of-meaning.md](hyp-8-a-small-layer-of-meaning.md) | Whether a small layer taught by the user's own files finds more, without moving what holds the question's own words |
| [hyp-9-how-words-weigh.md](hyp-9-how-words-weigh.md) | Whether the small words of a question should weigh less than today. **Not to be opened by whoever writes questions for [set 1](../../../research/sets/set-1/README.md)** |
| [hyp-10-the-readers-ceiling.md](hyp-10-the-readers-ceiling.md) | Whether a small local model answers better from the right passages than from today's first passages: the first trial here that reads a model's answers. **Not to be opened by whoever writes questions for [C0](../tasks/C0-held-out-evidence-set.md)** |
| [tamil-forms-and-scripts-in-published-work.md](tamil-forms-and-scripts-in-published-work.md) | Tamil in search as published: word endings, joined words, Tamil in Latin letters, what fits a phone, and what the engine does today; written by a second session, checked for [S8-T80](../../tasks/S8-T80.md) |
| [alternates-for-a-question-in-published-work.md](alternates-for-a-question-in-published-work.md) | Other words added to a question when it is asked: where they come from, what each way costs, and which ways are proved to keep exact matches first; read for [S8-T73](../../tasks/S8-T73.md) |
| [independent/](independent/README.md) | The reviewing agent's own register of research and its records of scratch models, kept as it wrote them ([S8-T45](../../tasks/S8-T45.md)). Not adopted by standing here |
| [merging-parts-in-published-work.md](merging-parts-in-published-work.md) | What others know about merging an index's parts, held against the model of incremental updates; options for the form on disk; read for [S8-T67](../../tasks/S8-T67.md) |
| [benchmark-protocol.md](benchmark-protocol.md) | Total resources for each correctly grounded answer |
| [papers.md](papers.md) | Three directions a paper could take, and what would end each |

The seven files of sources together are the table of related work. No joined copy is made.

## Where each hypothesis stands today

| | The question in short | State | First step that needs no decision |
| --- | --- | --- | --- |
| **HYP-1** | Does one fixed margin make a stored bound safe for every plan? | Registered. The margin is sketched as a proof and has held in the researcher's tries; **no second reader has checked it.** The design's bound without a named margin is refuted ([F-114](../failure-register.md), [VQ-341](../open-questions.md)) | The full test over the reference model (1a) |
| **HYP-2** | Do two parts write 5 times less for each change at a phone's size, exactly and safely? | Registered. A first model on invented data speaks for it; corrections and overhead are not in that model | The model with real sizes (2a) |
| **HYP-3** | Can a scan of bytes prove that its answer is the exact one, reading one full vector in a hundred? | Registered. Not begun. One paper to be read whole first | Read FEXIPRO (SIGMOD 2017), the close counterpart found at the test; the program's arithmetic on invented vectors (3a) |
| **HYP-4** | Is the first page final after a quarter of the work, and can the rest go on without a changed bit? | Registered. Not begun. It stands on HYP-1 | The count over ranges on the invented tree (4a) |
| **HYP-5** | Over many parts, some dear to ask, does a proved stop cost 25 % less than the plain way, and is it never wrong? | **Not decided.** The run of 24 Dec 2026 ([5a, as run](hyp-5-a-stop-that-is-proved.md#5a-as-run)) says *refuted* on its grid: under 10 % less cost in every dear cell, no outcome wrong. But that grid held the warning word in 1 file of 5 in 64 of 66 dear cells, by the orchestrator's ruling, and that decided it. Where the word is rare in a part and the asked words stand together the same program saves 48 to 81 %, and over the page's whole table the marks say *open* ([after the test](hyp-5-a-stop-that-is-proved.md#5a-after-the-test)). The rule itself is **published** and needs no proof from us | A count on a real, public collection: how often is a warning word rare in a part? Only then a second run, fixed beforehand. The count on invented parts (5a): [proved_stop.py](../../../scripts/research/proved_stop.py) ([test](../../../tests/test_research_proved_stop.py)) |
| **HYP-5b** | Where a passage is to be expected and a part holds fewer than one file with the warning, does the proved stop cost 25 % less, for every value of every setting? And do two ordinary questions do as well? | Registered. **Not begun; nothing run.** 64,800 cells, none left out. Written with the figures outside HYP-5's first grid in sight; [the page lists them](hyp-5b-where-the-warning-is-rare.md#what-has-already-been-seen) | The change to [proved_stop.py](../../../scripts/research/proved_stop.py) that the page names, then a timing without savings. **Before that** *(added 24 December 2026, S8-T28)*: [a count of the whole plan](hyp-5b-count-before-the-run.md) on the collection of [S8-T24](../../tasks/S8-T24.md), registered and not run. *Added 24 December 2026, S8-T30:* [it has been run once](hyp-5b-count-before-the-run.md#as-run): 64 parts speak for the run, 4 and 16 do not, so it is not put off by that count. HYP-5b itself is still not run |
| **HYP-6** | Where the free room changes while a host runs, does a controller of one number finish 15 % more on time than the best plain way? | Registered, and **settled again before any run** ([S8-T27](../../tasks/S8-T27.md): a price for being over the room, the line's length, what a controller is given; 9,000 cells). **Nothing run.** Only the reservations under it were gone through as a model ([resources across work](../design/resources-across-work.md#what-the-model-showed)) | The simulator with a clock of its own (6a). It is there ([S8-T23](../../tasks/S8-T23.md)) and must first be made to follow the page. *Added 24 December 2026, S8-T28:* [figures printed beside the verdict, and the order of the cheap steps](hyp-6-a-target-that-moves.md#added-24-december-2026-s8-t28) |
| **HYP-7** | Chosen on one half of the questions, does a cut by the scores beat the best fixed number on the other half by 0.03 in F, and hide the last right result no more often? | **Open.** Run once on 24 Dec 2026 ([as run](hyp-7-where-a-list-ends.md#as-run)), 403 settings on three judged sets. Text **passed** (+0.056, fewer questions harmed). Product is **open:** +0.119, but 7 questions harmed against 4. Tamil is **refuted:** the cut named is the same as one result. Each set named another number, so no single rule is proposed. The best published way without training gained 0.003 to 0.005 over a fixed number on one collection ([sources 6](sources-6-where-a-list-ends.md)) | None on these sets: the judged halves have been seen in totals. *Added 27 December 2026, S8-T46:* the second registration, on new questions, is HYP-7b |
| **HYP-7b** | On each of two writers' fresh libraries, does **one** cut by the scores, chosen on both, beat the best fixed number by 0.03 in F, and hide the last right result no more often? | **Registered 27 Dec 2026, before any question exists. Not run.** All 403 settings of HYP-7, its marks, both parts must pass | None: it waits for [set 1](../../../research/sets/set-1/README.md), and for HYP-9's run on it |
| **HYP-8** | Does a small layer of meaning, taught by the searched files alone, raise nDCG@10 by 0.01 over three judged sets, by more than widening from the first list (RM3), and never move a right passage with the question's own words? | Registered 26 Dec 2026. **First step run ([S8-T36](../../tasks/S8-T36.md)): candidates A and D do not gain on the judging halves (+0.0010 and +0.0023, both intervals hold 0; the chosen RM3 +0.0053); the second step ([S8-T37](../../tasks/S8-T37.md)): B and C do not gain either (+0.0002 and −0.0007). No candidate keeps its marks: by the page's rule, not worth building as registered.** Four candidates, 765 settings, a fence round exact matches. Published results are mixed: +21.6 % on 1,239 papers, chance on a million words ([sources 7](sources-7-a-small-layer-of-meaning.md)). **Ended on these three sets: leave ranking by words as it is** | [A count of the questions the layer could touch at all](hyp-8-a-small-layer-of-meaning.md#counted-first). Under 30, no run |
| **HYP-9** | On fresh English questions, does one lower weight for 74 small words raise nDCG@10 by 0.01, and put the right one of two opposed answers first no less often than today? | **Registered 27 Dec 2026, before any question exists. Not run.** One candidate, nine factors, the drop as a control; the maintainer agreed to the trial ([VQ-384](../open-questions.md#answered)) | None: it waits for [set 1](../../../research/sets/set-1/README.md), which two writers make |
| **HYP-10** | Does a named small model, on this machine, answer correctly and with support at least 10 points more often from the right passages than from today's first 6,000 bytes? | **Registered 27 Dec 2026, before any answer on a counted case exists. Not run.** One reader (4 billion parameters, chosen by the maintainer; 8 billion until 28 Dec 2026, changed before any counted case), three arms, rules as the judge and a person who reads 100 answers | A harness, tried on 37 used cases, which proves nothing. The counted run waits for [C0](../tasks/C0-held-out-evidence-set.md)'s freeze and for a named person ([VQ-391](../open-questions.md)) |

## Backlog, from pull request 36

[Three comments](../reviews/2026-12-24-purpose-bounded-evidence-search-comments.md) of 24 December named four candidates. The first is HYP-5. These are the other three. **They are not registered and have no page.** Each would need its question first. The works are in [the fourth file, section 7](sources-4-stopping-and-sufficiency.md#7-the-three-other-candidates), read as abstracts.

| Candidate | What is published | What it touches here | What would make it a question |
| --- | --- | --- | --- |
| **Layers by use:** a small summary for every source, finer blocks where they are asked for | Ranges with bounds (Anytime Ranking); cheap steps before the dear one (PLAID); several indexes chosen by the workload within a budget (SIEVE) | [The store](../design/store.md), its bounds and segments; [HYP-1](hyp-1-bounds-for-any-plan.md) (bounds), [HYP-2](hyp-2-a-small-delta.md) (what a change writes), [HYP-3](hyp-3-vectors-by-cost.md) (vectors only where they pay) | A real pattern of use in which most of an index is never asked for. On one device the whole index is small and searched in microseconds, so the gain would be bytes and not time |
| **Work kept for the next question:** decoded lists, intersections, checked spans | Reuse by nearness of the question (Proximity, Grounded Cache Routing, Aker). **They reuse results. The comment asks for primitive work that is exactly the same** | The cache of decoded lists is there, at most 8 MiB ([memory](../design/memory-and-handle.md)). The semantic cache (D6) and query expansion (D7), by the names of the [plan of 6 December](../../plans/2026-12-06-local-context-retrieval-plan.md), were parked and put off on 23 December and stay so. A frontier to go on from is the token of [HYP-4](hyp-4-stop-and-go-on.md) | Questions of one agent, taken in order: how much list work repeats beyond what the cache holds. The key must bind generation, analyser and rights |
| **Time and conflict:** the version that applies, and what speaks against it | A test set with updates and time (LongMemEval); a fixed rule that retires replaced facts (Temporal Validity) | [VQ-345](../open-questions.md) (validity), [VQ-346](../open-questions.md) (relations), [VQ-352](../open-questions.md) (a warning word); [the brief, answered](../reviews/2026-12-24-evidence-product-design-brief-answered.md), D-C and D-D | A host whose texts change with time, trying the way that needs nothing new first |

## Exploratory, from the fifth comment

*Added 24 December 2026 by [S8-T16](../../tasks/S8-T16.md).* **Not a hypothesis, not registered, no marks. The count below has not been run.** *(Added 24 December 2026, S8-T28: it has since been run, in [S8-T24](../../tasks/S8-T24.md); no verdict.)* The candidate, its conditions and what was counted on invented worlds are in [the answer, section 11](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md#11-a-fifth-comment).

| Question | What would be counted first | On what | What it prints | What would end it |
| --- | --- | --- | --- | --- |
| **A dictionary of only the files that carry a declared warning:** in a real collection, how many more parts does it rule out than the ordinary card, and at what price? | For each size of part: how many files and passages carry the warning; and for pairs of words, how many parts stay candidates for `warned` by the ordinary dictionary, by the better one, and in truth. Pairs drawn by digest from the indexed texts themselves: half from one passage, half apart, in bands of rarity. Beside it: the bytes of both dictionaries, and how many posts of a part get the warning in a month (the dump has the day of closing) | **D-ROUTE** ([data](../test-plan/data.md)), the dump of four public sites that [H0](../h0-route-on-paper.md) used, by H0's own cut. It is on this machine. Its texts are not held out; its 5,000 question posts taken out for H0, and their titles, are, and stay out. **A file** is a post, **a passage** one block of its body. **The warning** is a declared fact of the post: that the question was closed (`ClosedDate`); as a second, more common or rarer, a score below zero. **Parts:** H0's 100, 1,000 and 10,000, with medians of 5,594, 551.5 and 35 texts | Counts, shares and bytes only. Never a text, a word, a name or an id | A part holds almost never such a file, so the ordinary card rules it out already. Or so many that the better one leaves nearly as many parts. Or it leaves few, and keeping the word lists of those few files costs hardly more bytes and gives the exact answer |

**If a later run is registered,** the comment's four arms are its form: (a) plain with the ordinary cards; (b) the proved stop with the ordinary cards; (c) plain with the better cards; (d) the proved stop with them. **Arm (c) must be defined first:** as [HYP-5](hyp-5-a-stop-that-is-proved.md) has it, the plain way does not read what a card says of the warning, so (c) would equal (a). The proposal is two ordinary questions: the words with the filter, and only without a hit the words alone. A fifth arm keeps the files with the warning in a part of their own. A closed question or a low score is not the same as "withdrawn": the count would show how rare such facts can be, not that anyone asks for them.

## Rules of evidence

From ruling 3 of [S8-T14](../../tasks/S8-T14.md):

1. Peer-reviewed work first, then a system's own documentation, source or engineering report.
2. Every source cited was opened, and the page says whether it was read whole, in part or as an abstract. A preprint is called a preprint. A maker's measurement of its own system is called that.
3. Results that contradict each other are both kept.
4. Nothing is cited from memory. No figure is invented.
5. Every figure says whose it is: a source's, a researcher's program, or a measurement of this repository. A model's figure is never written as a measurement.
6. **A figure read through a tool that hands the page to a small model is marked "[check]"** until someone has opened its page (ruling 22). Most of the third file's figures are of this kind.
7. No search names the project or a person.

## How a hypothesis is registered

Its page is committed **before the run**, with: one sentence that a run can refute; the mechanism; the smallest program that could refute it; the baseline, which must be able to win; the data and its licence; a pass mark and a stop mark, and whose they are; the cost.

- After the first run no mark is moved. A changed mark is a new registration, and the old one stays readable.
- The result is written into the page, also when it is a no. What lies between the two marks is called open.
- A program whose figure is used lies in the repository with a test. The researchers' programs lie in `scripts/research/`, each with a test: [bound_margin.py](../../../scripts/research/bound_margin.py) ([test](../../../tests/test_research_bound_margin.py)), [skip_count.py](../../../scripts/research/skip_count.py) ([test](../../../tests/test_research_skip_count.py)) and [delta_model.py](../../../scripts/research/delta_model.py) ([test](../../../tests/test_research_delta_model.py)). Of 128 figures of the research compared with them, 125 were equal; the three that were not are corrected where they stand ([the comparison](../../tasks/S8-T14-report-c.md)).

**When a run may start.** A program or model on invented data may start when its task is filed. These wait for the maintainer, each time: a download; a model; a paid call; a phone; and, before anything ships, a format step, a default or a public interface.

## Weakest point

The researchers, the writer of these pages and the testers are models of one family. Agreement between them is weak evidence. A second reader of HYP-1's proof should be a person, or at least another family of model.
