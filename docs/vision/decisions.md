# Decisions

**Status: all Proposed, but one.** Part of the [draft vision](README.md). **One decision here has been taken: VD-84, on 27 December 2026** ([taken](#taken)). Every other row is a recommendation to the maintainer. How the register works: [governance](governance.md).

Form: the question, the recommendation, its ground, what was refused, when to look again.

**The numbers.** VD-01 to VD-24 are the vision's, VD-30 to VD-40 the [specification's](spec/README.md), VD-50 to VD-62 the [design's](design/README.md), VD-80 to VD-85 those that came with the [second reading](reviews/2026-12-23-second-reading-spec-and-design.md), VD-86 with the [third](reviews/2026-12-23-third-reading-corrections-and-retention.md), VD-90 to VD-94 came from the specification's side of the outside peer review of 23 December, VD-95 on from the design's. There is no VD-25 to VD-29, no VD-41 to VD-49, no VD-63 to VD-79 and no VD-87 to VD-89: authors wrote at one time and each left room. The numbers stay.

## Asked for first

In the order the work needs them ([the steps](design/order.md)). A step below its line waits for the answer. Everything above the first line of a step can go on without it: **A0, A1, D0 and H0 wait for nothing here,** and C0 only for the first line about it.

1. **Is this the direction, and may we design ahead and build by proof?** (VD-01, VD-02) Recommended: yes to both.
   *No* ends the folder as a plan; the scoring vectors and the test tools would still serve the engine of today.
2. **How is principle 3 worded, where it meets the rule that a hidden document leaves no trace?** (VD-37) Recommended: "nothing is missing in silence, except what the asker may not know of; there the answer says only that his rights may leave something out".
   Yours alone, since it is a principle. The answer would then be the same whether or not anything was hidden; what still tells something is the partition's number of states, which moves with hidden documents too (VQ-108). No step of code waits; the approval of any part of the specification does.
3. **Before A2: do scores come from weights made once, by the asker?** (VD-03) Recommended: yes.
   *No:* scores of two indexes stay incomparable, and steps A2, A3, E1, E2 and all of H fall.
4. **Before A2: what becomes of the title rule?** (VD-22) Recommended: option A, today's rule as a part of its own in the plan.
   *Option B* is simpler and changes the order of results; it needs a new round of judging.
5. **Before A2: may two results that nearly tie change places once, by rounding, however long the question?** (VD-95) Recommended: yes, each case listed and within a bound that is proved.
   *No:* today's order of adding is kept as a second rule for ever, in every plan and message.
6. **Before A2's phone figures: by how much may a phone's figure rise before it counts as worse?** (VD-96) Recommended: a tenth, median against median.
   *No share* means that no phone figure can ever stop a step.
7. **Before A2: does a path prefix change how much a word weighs?** (VD-50) Recommended: no, in every mode, as `content` does today.
   Scores under `both` and `filename` with a prefix change once. *Yes* keeps two rules for ever.
8. **Before B1, the step after which an older library refuses the folder.** Ten answers, each for itself. Whatever of a to e is left for later may cost every phone a second such step.
   - **a. May the waiting list be written once and not twice, at the price of this step?** (VD-08) Recommended: yes. *No:* one small change goes on writing 24.4 MB on the phone's shape; B1 waits, and with it B2, C4 and part D.
   - **b. Where does the list then lie: only in the state file (ds), or in a base file with a file of changes (d3)?** (the choice of [S6-T68](../tasks/S6-T68.md)) Recommended: ds. *d3* writes less in each change, takes more code (900 to 1,500 lines against 250 to 500), and the list is then no longer equal to a fresh build byte for byte.
   - **c. If ds: may the library already read d3, though nothing writes it?** (VD-51) Recommended: yes. *No:* 300 to 400 lines fewer *(guess)*; d3 later is a second step.
   - **d. If ds: a shorter record for files that wait?** (VD-62) Recommended: yes. *No:* about 15.1 MB a change where under 15 is asked, and not 11.9.
   - **e. The table of sections in the same release?** (VD-52) Recommended: yes. *No:* prices or vectors later cost a second step. It ends such steps for **new kinds** of data only; a new form of the text or the word lists will still be one.
   - **f. New rules for removing old files, which kept files need?** (VD-86) **A fault here loses data:** at worst the index itself, which must then be built again from your files, for files the host still has ([VQ-331](open-questions.md)); the files themselves are never touched. The first text of these rules lost files in four ways. The present one is run as a model; no engine code exists. Recommended: yes, with the tester's report on your desk before the release. *No:* no file is ever kept, B2 and D4 fall, and each change writes every section again.
   - **g. May a library from B1 on refuse a question by meaning over an index whose vectors it cannot read?** (VD-81) Recommended: yes. *No:* it answers by words with a warning that is not true, or, in the mode `vector`, with an empty list that looks like "nothing found".
   - **h. May a library from B1 on refuse to import over an index newer than itself?** (VD-82) Recommended: yes. *No:* an old command line can throw a newer index away.

   - **i. Is the library that reads the new form released one version before the one that writes it?** (VD-98) Recommended: yes. It costs one more release and one more install on each phone. *No:* an app that has to go back even one version builds its index anew.
   - **j. Is a write refused when the index lies in a folder the host has named as synced?** (VD-97) Recommended: no; it is done, and its report warns. *Yes:* an index someone updates there today stops being updated.

   **g and h bind libraries from B1 on, and only those.** The ones already out can still import over a newer index, and nothing in this design can stop that. Who can meet it: a host where programs of two ages share one folder. The phone app ships one library and never imports.
9. **Answered on 27 December 2026: they lie in the repository** ([taken](#taken)). *The question as it was asked:* before C0's held-out half is frozen, where do its questions and answers lie, and who may open them? (VD-84) Recommended was: one file outside the public repository, at a place you name; opened by you and the tester of an attempt, with a line in a log.
   Builders and testers here are agents on one machine: **only their instruction and the log keep a builder from the file.** Better would be a place they cannot read, such as another machine or an account of yours, and you or a program under that account running the score.
   *No:* they lie open in the repository, as the 58 cases do today, and a builder or a model can learn them.
10. **Before C2: a new operation for evidence, under a new name?** (VD-54, with the approval of S7-T5 before C1) Recommended: yes, and nothing changes in today's calls.
   *No:* options on today's call, all off by default, which few will find.
11. **Before C2 is judged: is a margin of ten points enough for "not worse"?** (VD-83) Recommended: yes, with the interval in every report.
   In plain words: a change that is worse in several cases of a hundred can pass. *No:* a margin of three points needs about 1,740 cases instead of 160; at 10 to 20 minutes a case (a guess) that is 290 to 580 hours of a person's reading.
   **And: may a kind of case, or Tamil, lose while the whole wins?** (VD-99) Recommended: it does not stop the step, but it is reported and looked at. *A gate for each kind* would fall by chance with 16 cases in it.
12. **Before B2: may the status give the number of waiting files without their names?** (VD-53) Recommended: yes, when asked for.
   *No:* the first status after each open still reads the whole list.
13. **Before B3: may a host ask an open index to give memory back (VD-61), and has a question a limit of memory by default (VD-85)?** Recommended: yes to both, the second once the need has been measured.
   *No:* the host closes and opens again, and pays for the open.
14. **Before C4: how are vectors held, and how are words and meaning joined?** (VD-58, VD-60) Recommended: 32-bit numbers in eight running sums, changed once before anyone has vectors; joined by rank until a judged set shows better.
    Whole numbers of 8 bits are the other form: a quarter of the size, their loss in quality not measured here.
15. **Before D1, D4, D5: a catalogue in an index of its own (VD-57); prices as a small file written anew (VD-56); nested caps in the tree (VD-55)?** Recommended: yes to all three.
    They can be answered one by one, each before its step. Until VD-55 is answered there is **one** cap.
16. **Before E2: what is promised when a part does not answer?** (VD-04) Recommended: exact over what answered, the rest counted, never silent.
    *No* means either an error whenever one part fails, or silence.
    **And: is the cursor of a list tied to the asker's labels, and at most 262,144 bytes long?** (VD-90) Recommended: yes to both. *No tie:* the second page may go on from a place, and leave out groups, that new rights do not show. The number is a choice, not a measurement.

**Later, with the network,** in the order it needs them: a state for every part in an answer (VQ-310, before H1); what `erased` says while something still holds the text (VD-92), an unknown age (VD-91) and the cutter of each copied document (VD-93), before copies (H3); how a question reaches more than 1,000 instances (VD-94, VQ-311), before phase 7.

**Later, before phase 5:** VD-11, VD-12 (what adaptation may do). **Before phase 6:** VD-05, VD-06, VD-07, VD-16 to VD-19, VD-23, VD-59, and the specification's VD-30 to VD-36 and VD-38 to VD-40, which bind only what passes between instances. VD-39 is the exception: it names the cutter, and [part 13](spec/13-passages.md) is written on it.

## The ten that matter most

### VD-01. Is this the direction?

**Recommendation: yes, with the principles in the [README](README.md#principles-that-are-not-traded-away) as its fixed part.** One engine, from a lone phone to a network; every phase useful alone.
**Refused:** a separate server product beside the phone engine: two sets of rules, two sets of faults.
**Look again:** at the end of each phase.

### VD-02. May we design ahead, against "complexity is earned by measurement" (INV-09)?

**Recommendation: design ahead, build by proof.** INV-09 stays. Each phase is built only when the one before met its measure. Phase 3 may come early, because it is small, helps one device and fixes rules that are dear to change.
**Ground:** the conflict is real ([gap, 3](gap-and-roadmap.md#3-a-conflict-to-settle-first)).
**Refused:** changing INV-09; waiting to think until one node fails.

### VD-03. How are scores of separate instances made comparable?

**Recommendation: the question carries the weights.** The asker works out each word's weight once. Leaves compute with it, in a fixed order, without a logarithm. Anything else is joined by rank and labelled.
**Ground:** comparable by construction, no extra round, old counts do little harm, equal bits on every machine tried ([one ruler](distributed-search.md#3-one-ruler-the-plan-travels-with-the-question)). **And it is proven practice:** Vespa takes such weights in a query, Solr keeps the whole collection's counts for reuse
([research 6](research.md#6-scores-from-separate-indexes)). Only sending *everything* that depends on an index, and asking for equal bits, is ours.
**Refused:** a count round for every question; equal counts on every device; learned mapping.
**Cost:** counts must be kept per distinct **set** of required labels, or they betray hidden documents ([VQ-24](open-questions.md)); the title rule needs a part of its own in the plan ([VD-22](#vd-22-what-becomes-of-the-title-rule)). Scores' last bits, perhaps some orders, will change once.
**What it promises:** same *plan*, same data, same answer. Two askers may make two plans of the same words; the answer names the plan and the age of its counts.
**Look again:** if phase 3 shows a loss of quality ([VQ-02](open-questions.md)).
**Changed after the reading:** the recommendation stands, on firmer ground; the counts are per set and not per label.

### VD-04. What do we promise when parts do not answer?

**Recommendation: exact over the parts that answered, and a count of the rest, in every answer. Never "all", never silent.** An application may ask for `require_complete` and get an error instead.
**Ground:** nobody can promise an exact global ranking over millions of unreliable devices in a fixed time.
**Refused:** "best results" without a word; waiting for everyone.

### VD-05. Who may write a piece of data?

**Recommendation: one owner per partition, always.** The engine does not merge competing versions. It shows both, with origin.
**Ground:** millions can write at once without waiting for each other; no clock is trusted ([writes](writes-at-scale.md#3-who-owns-what)).
**Refused:** many writers with automatic merging; last write wins.

### VD-06. Strangers?

**Recommendation: closed realms first (one person or family, then one organisation). An open network only if two independent parties want it, and after phase 7.** By default an instance answers no one but its owner.
**Ground:** planted text, false identities and free riding have no known cure in the open ([research 7](research.md#7-strangers-and-peers)).
**Refused:** open by default; never.

### VD-07. Zig?

**Recommendation: yes for the core and the merge logic. Encryption, sockets and thousands of connections stay outside**, in the host app or a proxy, until Zig has them.
**Ground:** [checked](zig-feasibility.md): kernels, builds for all targets, fan-out with a deadline work; no TLS server, no event-driven networking, a time limit on `connect` that panics.
**Refused:** a rewrite in another language; our own TLS; a C library for it in the base build.
**Look again:** with each Zig version, and by the three signs named there.

### VD-08. Rewrite the way we write to disk?

**Recommendation: not now, and not as one step.** First the **waiting list once** instead of twice, a small format step. Small segments with deletion marks **only when** copies are to be sent as segments, or a real library shows that its read text makes updates dear. The format is *designed* once, before phase 2, with room for both.
**Ground:** on an index shaped like the project's phone, one small change writes 24.4 MB, and 79 % of that is the waiting list, which segments for documents would not touch. Updates were 3.2 % of that phone's round, and memory was the pressing thing ([S6-T58](../tasks/S6-T58.md)). The 166.9 MB per change ([measured baseline](../measured-baseline.md)) was measured on 7 December for 100,000 invented files, all read, before later changes to the write path, and was not taken again. Nothing since has ended the rewriting of whole sections, and the recommendation does not lean on it.
An earlier decision of the repository refused segments "at sizes we do not have" ([Luxir learnings](../research/2026-10-luxir-learnings.md), section 5). For a lone device it still holds. Copying between instances is what would change it.
**Refused:** the whole rewrite at once; a new engine from nothing; never.
**Risk if segments come:** the crash-safe publish, "an update equals a fresh build byte for byte", one dictionary, memory and opening time ([writes 4](writes-at-scale.md#does-the-store-have-to-change)).
**Changed after the reading:** the first draft said "yes, the one large rewrite", on the 166.9 MB alone. That ground does not hold for a phone, so the recommendation is narrower.

### VD-09. What is built first?

**Recommendation: evidence for language models, with host vectors; then commerce, both on one instance; then several indexes in one process; then, where measured, small writes; then the network.** Hardware paths run beside. **The routing measurement comes before all of it, in phase 0.**
**Ground:** the maintainer's own order; a network multiplies what a leaf does well or badly. Vectors are essential to language-model use and only helpful in shops. Routing carries the whole large network, and measuring it needs no network.
**Refused:** the network first, for its attraction.
**Changed after the reading:** vectors from phase 2 to 1; routing measured in phase 0 and not in 7; the waiting list may be done at any time.

### VD-10. Whose is the specification?

**Recommendation: a folder `spec/` in this repository, MIT licence, versioned apart from the engine, written with running tests and not in advance. Version 1.0 only after a second implementation of the merge and score parts, in another language, passes the suite.**
**Ground:** a specification with one implementation describes that implementation.
**Refused:** a standards body now; a separate repository before anyone else needs it.

## Two more, added after the independent reading

### VD-22. What becomes of the title rule?

Today a file's title score is multiplied by the share of the question's words found in the title ([`title-field-v1`](../title-field-v1.md)). That is a product over the whole question. A plan of weights alone adds one part per word, and cannot give it: take a title with one of two words, worth half of A or half of B, and a title with both, worth A + B.
No fixed weights give all three.

| | **Option A: a title part in the plan** | **Option B: a new rule without it** |
| --- | --- | --- |
| What it is | The scoring gets one more part: title weight × (sum of the title's words) × (words matched ÷ words asked). One count, one multiplication, one division, still no logarithm | The title is one more field with weights, like the body |
| Today's answers | The same order, but where two results nearly tie: rounding moves scores by a hair ([VD-95](#asked-after-the-outside-review)) | They change. Without the share, the control row `c02` of the judged set loses rank 1, and other questions that name a title are at risk |
| What it needs | Counts of titles over the *visible files* in the cards, beside those of passages. A fixed rule for where the part is added (the file's best passage; for a file found by title alone, its first). A whole file in one partition | A new measurement on all judged sets |
| For other builders | One more rule in the specification, some lines of code | Simpler |

**Recommendation: A.** It keeps a quality that was measured and costs little. That it is cheap is our reading of the rule, not a measurement; phase 3 tests it with the quality gate ([VQ-02](open-questions.md)).
**Refused:** B now, for simplicity alone; keeping the rule outside the plan, since then two instances could not share one list.
The folding groups are no obstacle: they take the best member of a group and never the sum, as the plan does.
**Known weakness of today's rule, kept by A:** common words in titles, and names only half covered.

### VD-23. Thousands of devices at once?

The brief asks for a search across hundreds and thousands of devices in parallel. The first draft had no place for it and did not say so.

**Recommendation: yes, up to several thousand powered devices under one authority, all asked in parallel** ("managed devices", phase 7, first part). **Above that, route; and allow a wide question** to everyone, patient, with a right of its own, within a budget of the whole realm.
**Ground:** if a search takes 10 ms and a device gives 1 % of one core, a network carries 86,400 all-device questions a day, whatever its size. For 5,000 devices whose people ask ten questions a day, 50,000 are needed: it fits. For a million, 10 million: it does not ([arithmetic](distributed-search.md#2-how-many-devices-can-one-question-reach)).
**Refused:** "route first" for every size, which gives away good answers where asking all is affordable; everyone asked by default.
**Since the outside review:** the specification lets a question name 1,000 instances and no more ([VD-94](#asked-after-the-outside-review)). A yes here is a yes to the aim; the way above 1,000 is open ([VQ-311](open-questions.md)).
**Yours to set:** the 1 %, the realm's budget, who may ask widely.
**Look again:** when phase 0 has measured the 10 ms and what routing saves.

## Smaller ones, already leaned on in the text

| Id | Question | Recommendation | Where |
| --- | --- | --- | --- |
| VD-11 | Default of adaptation | `static`; `measured` by choice; `off` always there | [Adaptation 2](hardware-adaptation.md#2-the-switch) |
| VD-12 | May tuning lower the effort on weak devices? | Never by itself. Only the request may | [Adaptation 1](hardware-adaptation.md#1-the-rule-before-everything-else) |
| VD-13 | Split by document or by word | By document | [Architecture 9](architecture.md#9-choices-made-here-and-what-was-rejected) |
| VD-14 | Where words and vectors are fused | Only at the asker | [Distributed 4](distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact) |
| VD-15 | Fewer than k per level | Only on request, labelled | Same |
| VD-24 | Two caps at once (variant and same content) | One cap in the tree; the second at the asker over a longer list, defined in that order, so that it can be exact ([SPEC-MERGE-07](spec/07-merging.md); VD-38 sharpens it) | Same |
| VD-16 | Does a phone work for others? | Off by default. If the owner agrees: an iPhone only while its app is open, Android also on power; never for strangers by itself | [Distributed 19](distributed-search.md#19-what-a-phone-can-and-cannot-do-here) |
| VD-17 | A leaf that does not know part of a plan | Refuses. Never ignores | [Distributed 18](distributed-search.md#18-different-versions-at-the-same-time) |
| VD-18 | Do we promise private questions? | No. We say that whoever is asked sees them | [Distributed 16](distributed-search.md#16-who-may-ask-whom-and-what-may-be-refused) |
| VD-19 | First encoding | JSON, a binary form after measuring | [Specification 7](specification-outline.md#7-messages) |
| VD-20 | Is banking a goal? | Kept possible, not aimed at before phase 7, a departure from the brief ([VQ-01i](open-questions.md)); no compliance claimed | [Use cases 5](use-cases.md#5-banking) |
| VD-21 | A global reputation score for instances | No | [Distributed 17](distributed-search.md#17-instances-that-lie-or-are-wrong) |

## Asked by the specification

What two instances must agree on. Ground and detail stand at the place named. A first text of these stood in `spec/decisions-proposed.md`.

| Id | Question | Recommendation | Ground | Refused | Look again |
| --- | --- | --- | --- | --- | --- |
| VD-30 | How are weights and scores written in JSON, and how is a plan hashed? ([SPEC-MSG-06, 07](spec/08-messages.md)) | A number must *be* a binary32 number as written (`1.2000000476837158`, not `1.2`); hashes are taken over a canonical form with numbers as hexadecimal bits | No reader has to round, and no language has to print decimals like another | Bits as text everywhere (unreadable); an existing canonical JSON, which prescribes how to print decimals | When a language is met that cannot write such numbers ([VQ-111](open-questions.md)) |
| VD-31 | How large may whole numbers be? ([SPEC-MSG-05](spec/08-messages.md)) | 2^53 − 1 | JavaScript cannot tell larger ones apart in JSON | 64 bits as the outline had; numbers as text | With a binary encoding (VD-19) |
| VD-32 | What about a field nobody knows? ([SPEC-MSG-10](spec/08-messages.md), SPEC-PLAN-04) | Refused everywhere, except inside `extra`, which never has an effect | VD-17 carried to its end | `features_needed`, where the sender must know what an old receiver may not | After the first change of the protocol between two running versions |
| VD-33 | A ladder of levels, or roles? ([part 1](spec/01-scope-and-conformance.md)) | Four roles (alone, leaf, merger, asker), six options, and one reserved name that is not written (`segments-v1`) | A phone that only asks and a server that only merges are both possible | L0 to L4: no step for either | When a second implementation claims conformance |
| VD-34 | Shall an answer carry a digest of the data it searched? ([SPEC-ANSWER-13](spec/06-answer.md)) | Yes, 32 bytes | "Same plan, same data, same answer" can then be checked on two messages. Its price: it moves when hidden documents change ([VQ-108](open-questions.md)) | A list of all sequence numbers: long | If a realm finds that signal too much |
| VD-35 | May "the missing could have changed this" be yes or no only? ([SPEC-ANSWER-15](spec/06-answer.md)) | Three values: `no`, `no_as_of_cards`, `yes` | A bound from an old card is weaker than one from the plan | Two values, where the weaker one would have to be `yes` and say less than is known | If nearly every answer says `yes` ([VQ-103](open-questions.md)) |
| VD-36 | The same key with two contents: one result or two? ([SPEC-DATA-09](spec/02-data-model.md)) | Two, each with its origin | The vision says both in two places; only this makes both true | The newest wins (clocks); the highest sequence wins (two owners have no common sequence) | When people complain of old copies in their lists |
| VD-37 | **Principle 3, "nothing is missing in silence", meets the rule that a hidden document leaves no trace** ([SPEC-RIGHTS-04](spec/09-rights-ownership-freshness.md); for one index already today's rule, [authorization](../authorization.md)). It does not contradict the letter of principle 5, which says only that rights come before ranking. How is principle 3 worded, so that both hold? ([SPEC-ANSWER-16](spec/06-answer.md)) | "Nothing is missing in silence, **except what the asker may not know of; there the answer says only that his rights may leave something out**" | One speaks of the asker's rights, which he may know, and never of the documents, which he may not | Saying that something was hidden, which is a trace; saying nothing, which breaks 3. **What still leaks with this wording:** the partition's `sequence` and `data_digest` move when only hidden documents change ([VQ-108](open-questions.md)), and time tells something. Specification and [design](design/evidence.md#what-complete-means) now do the same: `undisclosed: possible` always when rights may not cover all, never as a wish of the host | It is a principle: only by the maintainer |
| VD-38 | When is a list with a second cap exact? ([SPEC-MERGE-07](spec/07-merging.md)) | When enough remain **or** the tree had no more. It sharpens VD-24 | Otherwise every small collection carries a warning | VD-24 as worded | With VD-24 |
| VD-39 | Do the Unicode version and the way of cutting passages belong to a collection's identity? ([SPEC-TEXT-01](spec/03-text.md), [SPEC-DATA-10](spec/02-data-model.md), [part 13](spec/13-passages.md)) | Yes, both | Otherwise two instances disagree in silence about words and counts | Only the analyser's name | When the tables of Unicode 13.0.0 are left |
| VD-40 | The limits: k 1,000, 64 groups, 1 MiB and so on ([part 4](spec/04-plan.md), [part 8](spec/08-messages.md)) | Take them as first values | Work must have a limit (principle 8). No measurement stands behind the numbers | None at all | After a trial network; earlier if a real question is refused ([VQ-116](open-questions.md)) |

## Asked by the design

How this engine is built. The choice of the waiting list's form is S6-T68's own question and is asked with VD-51, VD-52 and VD-62. A first text of these stood in `design/decisions-proposed.md`.

| Id | Question | Recommendation | Ground | Refused, and its cost | Needed before | Look again |
| --- | --- | --- | --- | --- | --- | --- |
| VD-50 | Under `both` with a path prefix, today's body statistics count only the prefix, and so do the names' under `filename`; under `content` they count all the caller may see. One plan needs one rule. Which? ([part a](design/plan-and-scoring.md)) | The rule of `content`: a prefix chooses, it does not weigh | It is what the documents say of body and title | Keep both: a second set of counts under a prefix, for ever. It would spare a change of scores for `both` with a prefix | A2 | If the path-prefix cases rank worse ([VQ-202](open-questions.md)) |
| VD-51 | Should the first library that writes the waiting list once also *read* the form with a file of changes (d3), though nothing writes it yet? ([part b](design/store.md)) | Yes, if ds is chosen | d3 can come later with no second one-way step; about 300 to 400 lines *(guess)* | No: fewer lines now; d3 later is one-way again for every phone | B1 | When the reader's true size is known ([VQ-211](open-questions.md)) |
| VD-52 | Is the table of sections, with its three classes, the way all later data is added, and is it taken in the same release as the waiting list? ([part b](design/store.md)) | Yes to both | One one-way step instead of one for each **new kind**. It does not spare the step when the form of the text or the word lists changes, as six of the last eight did ([what is promised](design/store.md#what-the-step-promises-and-what-not)) | The list alone, by a flag: smaller now (S6-T68's 250 to 500 lines), and values then cost phones a second step | B1 | If the first real addition turns out to be `required` |
| VD-53 | May the status answer give the *number* of waiting files without their names? ([part c](design/memory-and-handle.md)) | Yes, as an option of the request | Today every open that is followed by a status reads the whole list | No: the open gets faster, the first listing after it does not (5.9 ms today, 7.3 with ds, at 60,000; S6-T68) | B2 | If no host uses it |
| VD-54 | A new operation for evidence in a byte budget, with several passages of a file and copies joined **by default**, and nothing changed in the present operations? ([part d](design/evidence.md)) | Yes. New behaviour under a new name | A default that is off protects old callers and is found by few | Options on `search_knowledge` | C2 | If the held-out set shows no gain ([VQ-203](open-questions.md)) |
| VD-55 | May the tree apply several caps when they are **nested** (variant within product within shop)? ([part e](design/commerce.md)) | Yes. Caps that cross stay with the asker (VD-24) | Exact by a known theorem when each variant lies in one shop, and on the reference model, with the second cap added by the test, by a run: two nested caps equalled one sort on 500 of 500 random trees ([`test_vision_nested_caps_trial.py`](../../tests/test_vision_nested_caps_trial.py), [VQ-102](open-questions.md)) | One cap only: simpler to explain; a shop with "two per seller, one per variant" pays a longer list. **Until this is answered the specification has one** | D5 | The run was made on 24 Dec 2026 ([S9-T12](../tasks/S9-T12.md)); this now waits for the maintainer, and for VT-VALUE-09 with D5 |
| VD-56 | Are prices and stock a small file written anew with each change, instead of numbers changed in place? ([part e](design/commerce.md)) | Yes | Safe against a crash, no half price seen | In place: less writing at a million items (4 to 8 MB a change), but new locking and new crash cases | D4 | If a shop's prices change every minute |
| VD-57 | Do records of a catalogue live in an index of their own, never mixed with files in one? ([part e](design/commerce.md)) | Yes: own folder, same format | One question can still ask both ([part f](design/several-indexes.md)). Mixed, the average length of a product text and of a chapter share one number, which harms both | Mixed: one folder fewer | D1 | If a host needs one folder for both |
| VD-58 | In which of the specification's two forms ([SPEC-SCORE-13, SPEC-SCORE-16](spec/05-scoring.md)) does this engine store and compare vectors, and may the way they are compared change once before host vectors ship? ([part h](design/machine.md)) | `binary32`, in eight running sums of the products alone, in place of today's cosine (three running sums, two roots and a division, and a second way in 64 bits when one overflows); changed now, once | Only imported indexes have vectors today, so nobody's scores move | Later: every phone with vectors sees its scores move. Or `whole`: a quarter of the size and equal everywhere by nature; loss of quality not measured | C4 | When both forms have been compared on one judged set |
| VD-59 | Is the network logic (routing, roles) in the phone's library from the start of phase 6? ([part i](design/instance-among-others.md)) | No: a build option; joined in when it is approved and its size is measured. The merge core is always in | Every phone would carry what it may never use | Always in: one library to test | Phase 6 | When its size is measured |
| VD-60 | Words and meaning are joined by rank until a judged set shows better? ([part d](design/evidence.md)) | Yes, as today (`rrf_k` 60) | Weighted scores need a tuning set that nobody has for notes and files; for products one judged set exists (WANDS, 480 questions) ([VQ-13](open-questions.md)) | Weighted scores now | C4 | When such a set exists |
| VD-61 | May a host ask an open index to give memory back (caches and tables that can be made again)? ([part c](design/memory-and-handle.md)) | Yes: `ss_trim` | A phone's system ends apps for memory | No: the host closes and opens again, and pays the open | B3 | If no host calls it |
| VD-62 | Plain ds leaves 15.1 MB for one small change on the phone shape; the roadmap asks for under 15. A shorter record for waiting files gives about 11.9 *(arithmetic)*. Take it into the same step? ([part b](design/store.md)) | Yes | The 40 bytes hold nothing, and a later removal would be one-way again | Plain ds, and a measure of "under 16"; or d3, about 5 MB, 900 to 1,500 lines | B1 | When B1 has been measured |

| VD-80 | When a section needed by every reader gets a new form, is the old form written beside it for a while, and for how long? ([part b](design/store.md#what-the-step-promises-and-what-not)) | Two releases, **for the state and the names**. For documents, word lists and source: no; there a new form is a one-way step, asked for by name | A phone can go back one release and still update its index. The price is the state's: 6.7 MB of the 11.9 on the phone's shape, so about 18.6 MB for each small change while both are written *(arithmetic)* | Always: the index twice on every phone. Never: each new form locks out the release before | The first new form after B1 | When the first one is asked for |
| VD-81 | A library meets an index with a kind of data it does not know but must not lose, such as vectors. A question asks in the mode `vector`, with a vector or without, or brings a vector in the mode `hybrid`. Refuse, or do as today? ([part b](design/store.md)) *(Widened after the outside review: the first text spoke only of a question with a vector)* | Refuse all three, by name, from B1's library on. `hybrid` without a vector goes on by words. Libraries before B1 refuse such a folder altogether | Today `hybrid` searches by words and warns "this snapshot stores no vectors", which would be false here; `vector` gives an empty list, and without a vector not even a warning. No index of today is touched | Do as now: nothing new in a contract, and answers that say something false. Refuse only what brings a vector: the mode `vector` without one stays empty and silent | B1 | If a host that wants the fallback appears |
| VD-82 | May `ss_import_json` (and `searchd import-json`) go on replacing a `MANIFEST` it cannot read because it is **newer** than the library? ([part b](design/store.md#what-is-one-way-for-an-index-on-a-phone)) | No: refuse, as opening and updating do. A damaged one it may replace, as now. **This binds libraries from B1 on. Those already out can still import over a newer index, and nothing here can stop them** | A library that is older by accident would throw away a newer index. Only a host where programs of two ages share a folder can meet it; the phone app ships one library and never imports | Yes, as today: an import then works over anything, which some host may count on | B1 | With the first host that imports over a live folder |
| VD-85 | Has a question a limit of memory **by default**? Principle 8 says work always has a limit; today nothing but the size of the index bounds it ([part c](design/memory-and-handle.md#three-kinds-of-memory-each-with-an-owner)) | Yes: four times the largest need measured at 100,000 files. Until that is measured: none, and the report says how much was used. The number is for **one** question; a host that runs several at once, or holds several indexes, multiplies | A number guessed too low turns an answer of today into an error | None for ever: principle 8 then has an exception. A guess now | The release of B3 | If a real question is refused by it |
| VD-83 | Step C2 must show "better at 6,000 bytes" and "not worse at 2,000 and 20,000". 160 held-out cases can show the second only to a margin of about 10 points. Accept the margin, or grow the set? ([arithmetic](test-plan/data.md#d-evid-in-detail)) | Accept it, and say it in every report with the interval itself. **It means that a change which is worse in several cases of a hundred can pass** | A margin of 3 points needs about 1,740 held-out cases: at the 10 to 20 minutes a case guessed in [data](test-plan/data.md), 290 to 580 hours of a person's reading | Grow the set. Or drop the two other budgets from the bar and only report them | C2 is judged | When the tuning half shows how many cases differ |
| VD-86 | Once a file may serve many generations, today's rule for removing old ones would take files still in use. Are the nine new rules of [the store, 2a](design/store.md#2a-which-generations-stay-once-files-are-shared) taken? In short: an older generation stays only by a saved copy of its `MANIFEST`, which every writer makes; a failed write removes only what it made; a fresh build keeps nothing | Yes, and released only after the engine has passed the model's cases and the maintainer has the tester's report | Kept files are what makes small changes small. The rules run as [a model](../../tests/test_vision_retention_model.py): 2,685,646 publishes without a fault, where the first text failed in seven ways. A model is not the engine | No kept files: today's rule stays right, B2 and D4 fall. Today's rule with kept files: loses data | B1 | If the engine and the model ever disagree |

### Asked after the outside review

A model of another vendor read the vision on 23 December and found 41 faults; these are the questions its mending left to the maintainer. VD-90 to VD-94 come from the specification's side ([S8-T8](../tasks/S8-T8.md)), the others from the design's ([S8-T9](../tasks/S8-T9.md)).

| Id | Question | Recommendation | Ground | Refused, and its cost | Needed before | Look again |
| --- | --- | --- | --- | --- | --- | --- |
| VD-95 | A2 adds the parts of a score in another order than today. Rounding then moves scores by a hair, and two results that nearly tie may change places. Is that accepted **once, however long the question**? ([how far](design/plan-and-scoring.md#how-far-a-score-moves-and-how-far-it-may)) | Yes. Each such pair is listed with its cause and must lie within a bound proved beforehand: for the order of adding, `2(n − 1)` units in the last place for `n` parts, so about one part in a million for ten words | One rule for all three searches, for several indexes and for any other program. No judged question may become worse: that stops the step | *No:* today's order of adding stays as a second rule for ever. A field in every plan and message, a second path in the loop, each scoring vector twice, and lists of two indexes that may not be joined if their rules differ. Or a fixed bar such as "4 units": a right build with seven words can break it | A2 | If one pair is found that people can see |
| VD-96 | By what share may a phone's figure rise from one release to the next before it counts as worse? ([definitions](test-plan/README.md#phones-working-definitions)) | A tenth, new median against old median, for open, highest memory and the first cold question; each step's own bar stands above it | The old rule compared the new median with the *largest* old run, so one slow run let anything pass. No spread of these figures has been measured ([VQ-301](open-questions.md)): the tenth is a first value | Smaller: likely to fail by noise. Larger: ten steps of a tenth each make 2.6 times. *No share at all:* figures are only shown, and no step is ever stopped by a phone | A2 | When the old build has been run against itself on both phones |
| VD-99 | Must the evidence pack also win, or not lose, in each kind of case by itself, and in Tamil, or only over all cases together? ([data](test-plan/data.md#d-evid-in-detail)) | Only together. Each kind and the Tamil cases are reported with won and lost; if a kind loses more than it wins, the orchestrator reads its tuning cases before the merge | With 16 to 48 held-out cases a kind, a gate would fall by chance: at 16 cases, a fifth of which differ, the 95 % interval is ± 22 points *(arithmetic)* | *A gate for each kind:* a real loss in one kind cannot pass, but a right pack fails often by chance; a gate that means something needs about 160 cases a kind, by the guess in [data](test-plan/data.md) 27 to 53 hours of reading each. *No report by kind:* a loss in Tamil could hide behind a gain elsewhere | C2 is judged | When a kind loses more than it wins |
| VD-98 | Is the library that only *reads* the new form (B1a) released one version before the one that *writes* it (B1c)? ([order](design/order.md#b-the-store-and-the-handle-phase-4-step-1-any-time)) | Yes | The step no phone can take back can then be taken back by one version: the app before the switch opens the new index and goes on | *No, one release for all of B1:* one release and one install on each phone fewer. An app that goes back at all builds its index anew | The release of B1a | After the first release that had to go back |
| VD-90 | Is a cursor bound to its asker's labels by a digest, and is it bounded at 262,144 bytes? And is the cursor of a set bound to its set of names and `per_index` by one member more, `set_digest`? ([pages](design/several-indexes.md#pages), [part 4](spec/04-plan.md), [part 7](spec/07-merging.md)) | Yes to all. A cursor is refused under other labels, and a set's also under other names or `per_index`; a list whose next cursor would be longer ends and says so | Without it page two goes on from a place, and leaves out groups, that the new right may not show. Known price: whoever can guess the labels can check the guess, and a changed right ends the list. **262,144 is a choice, not a measurement** | *No binding:* the leak and the skipped or doubled hits stay. *Labels in clear:* they would stand in every cursor. *A digest with a secret:* each host would have to share it | A real list ends by the size |
| VD-91 | Is an age that is not known written as `null`? ([part 9](spec/09-rights-ownership-freshness.md)) | Yes. A copy without contact since its device started does not know its age, and passes no demand for a largest age | An unknown age must not look like a young one | *No:* a copy that was off for a month starts at age 0 and passes every demand. *A very large number* is false, and someone will show it to a person. *Leaving the field out* looks like a fault. *A second field* can disagree with the first | The first circle: which systems count sleep |
| VD-92 | What does `erased` say while something still holds the document, and may an erasure end a running question? ([copies and their age](design/instance-among-others.md#copies-and-their-age)) | It says `pending` with one of three reasons, and the owner asks again. An erasure ends kept older generations at once; it waits for a running question and does not end it | "Erased" must be true. A question that is ended is an error for a person who did nothing | *No:* the word is untrue for as long as the slowest question runs. *`done` when the document is no longer found:* untrue while a handle reads it. *Silence until all is gone:* not to be told from a device that is off | A host that never closes a handle keeps a document for ever: a longest life for a handle would then be yours to set |
| VD-93 | Does each document in `changed` carry `cut_as`, the name it is to be cut by? ([part 13](spec/13-passages.md)) | Yes, required, and `null` unless the cutter is `folder-v1` | With a hidden (hashed) key a copy does not know whether a file is Markdown | *No:* a copy cuts such a document otherwise than its owner, with other counts, scores and places. *The name in clear:* it is what a hashed key hides. *The ending kept on the hashed key:* tells something of the name. *One cutter for a collection:* a folder holds both kinds | A second cutter that looks at names |
| VD-94 | Is 1,000 instances the limit of one question in this version, and is a wider one left undesigned? ([how many](distributed-search.md#2-how-many-devices-can-one-question-reach)) | Yes, and it is said wherever thousands or millions are spoken of | A right names every receiver. A million names of 2 to 7 characters are 9,888,891 bytes, and the largest message is 1,048,576 (the outside review's run, repeated by its verifier). **1,000 is a choice, not a measurement** | *No, raise the number:* each child would carry the names of all. *Leave it to be discovered:* a promise of thousands that the first message cannot keep | Before phase 7 ([VQ-311](open-questions.md)) |
| VD-97 | A host has told the engine which folders are synced, and an index lies in one. Is a write there refused, or done with a warning? ([moving an index](design/moving-an-index.md#an-index-folder-that-is-synced-or-backed-up)) | Done, with the warning `index_in_synced_folder` in the write's own report | Someone may have such an index today and it works while one device alone writes. A refusal would stop all updates there. The host that names the folder can refuse by itself | *Refuse:* the loss of F-64 and F-105 is prevented where the host names the folder, and there only. An index that is updated today stops being updated, with an error its host does not know. *Warning only in the status:* a host that writes first never sees it | B1 | At the first report of a damaged index in a synced folder |

**Weakest point of this list, by the design's author:** VD-52 is presented as saving phones from steps. It does, if the list of kinds in [the store](design/store.md) is right about what is `kept` and what is `derived`.

## Taken

A row moves here with the maintainer's words, the date, and what was changed from the recommendation.

| Id | Question | Recommended was | The maintainer's words | Status and date | What was changed from the recommendation | What was refused, and its cost | Look again |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VD-84 | Where do the held-out questions and answers of the new evidence set lie, and who may open them? ([the keeper](test-plan/data.md#the-keeper-of-held-out-cases)) | One file outside the public repository, in a place the maintainer names; opened by him and by the tester of the attempt, each time with a line in the log. A builder is told not to open it. **Nothing enforces that:** builders and testers here are agents on one machine, and only the instruction and the log stand between them and the file | *"yes to all 3, other agent writes the questions along with an opus sub agent you spin up with a persona of researching... which you will review... these should be stored in git so other agent can review as well.. so lets make a rearch structure and mention in the readme for other agetns to see what research we are doing"* | **Approved** by the maintainer, 27 Dec 2026; recorded by [S8-T44](../tasks/S8-T44.md) | **The place.** Not one file outside the public repository, but the repository itself, so that the other agent can review them. With it the list of who may open them falls: whoever can read the repository can | The recommendation. Its ground was: today's 58 cases lie open in the repository, and only their outcomes are held back; a builder or a model can learn an open answer. Better than this: another machine or an account the agents cannot read, where the maintainer, or a program he starts, runs the score and gives out counts only | If a case is seen by a builder |

**What follows from VD-84,** as [C0](tasks/C0-held-out-evidence-set.md) said it would before the answer:

- Parts 1 to 4 of C0 stand. The salt and the outside file fall, and with them the log beside that file.
- **The set is held out but not blind.** Only an instruction and the order of commits stand between a builder and a held-out case. A builder or a model can learn an answer that lies open.
- Nothing changes in how results are given out: of held-out cases ids and totals only ([data](test-plan/data.md#rules-for-all-of-it)). The answer was about questions and answers, not about outcomes.
- The keeper as built refuses a place inside the repository. What becomes of it is work for C0, not a decision ([T-04](tasks/T-04-held-out-keeper.md)).

**What the answer does not say, and what stays open:** whether a person reads the 40 drawn cases of C0, which its acceptance 2 asks for; and who gives the hours. The same sentence answers [VQ-384 and VQ-385](open-questions.md#answered). It approves no other row.
