# Decisions

**Status: all Proposed.** Part of the [draft vision](README.md). **No decision here has been taken.** Each row is a recommendation to the maintainer. How the register works: [governance](governance.md).

Form: the question, the recommendation, its ground, what was refused, when to look again.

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
**Ground:** on an index shaped like the project's phone, one small change writes 24.4 MB, and 79 % of that is the waiting list, which segments for documents would not touch. Updates were 3.2 % of that phone's round, and memory was the pressing thing ([S6-T58](../tasks/S6-T58.md)). The 166.9 MB per change ([measured baseline](../measured-baseline.md)) is true, for 100,000 invented files, all read.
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
| Today's answers | The same order, but for last bits: weights are worked out once and rounded there | They change. Without the share, the control row `c02` of the judged set loses rank 1, and other questions that name a title are at risk |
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
| VD-24 | Two caps at once (variant and same content) | One cap in the tree; the second at the asker over a longer list, defined in that order, so that it can be exact | Same |
| VD-16 | Does a phone work for others? | Off by default. If the owner agrees: an iPhone only while its app is open, Android also on power; never for strangers by itself | [Distributed 19](distributed-search.md#19-what-a-phone-can-and-cannot-do-here) |
| VD-17 | A leaf that does not know part of a plan | Refuses. Never ignores | [Distributed 18](distributed-search.md#18-different-versions-at-the-same-time) |
| VD-18 | Do we promise private questions? | No. We say that whoever is asked sees them | [Distributed 16](distributed-search.md#16-who-may-ask-whom-and-what-may-be-refused) |
| VD-19 | First encoding | JSON, a binary form after measuring | [Specification 7](specification-outline.md#7-messages) |
| VD-20 | Is banking a goal? | Kept possible, not aimed at before phase 7, a departure from the brief ([VQ-01i](open-questions.md)); no compliance claimed | [Use cases 5](use-cases.md#5-banking) |
| VD-21 | A global reputation score for instances | No | [Distributed 17](distributed-search.md#17-instances-that-lie-or-are-wrong) |

## Taken

None yet. A row moves here with the maintainer's words, the date, and what was changed from the recommendation.
