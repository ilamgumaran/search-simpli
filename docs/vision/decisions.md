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
**Ground:** comparable by construction, no extra round, old counts do little harm, equal bits on every machine tried ([one ruler](distributed-search.md#3-one-ruler-the-plan-travels-with-the-question)).
**Refused:** a count round for every question; equal counts on every device; learned mapping.
**Cost:** counts must be kept per right, or they betray hidden documents ([VQ-24](open-questions.md)); the title rule and folding groups must be rewritten in this form. Scores' last bits, perhaps some orders, will change once.
**Look again:** if phase 3 shows a loss of quality ([VQ-02](open-questions.md)).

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

**Recommendation: yes. It is the one large rewrite.** Small segments with deletion marks instead of whole generations, with a format step and a way back.
**Ground:** 166.9 MB written for one small change at 100,000 files ([measured baseline](../measured-baseline.md)).
**Refused:** a new engine from nothing; leaving it as it is and making only the network.

### VD-09. What is built first?

**Recommendation: evidence for language models, then commerce, both on one instance; then several indexes in one process; then small writes; then the network.** Hardware paths run beside.
**Ground:** the maintainer's own order; a network multiplies what a leaf does well or badly.
**Refused:** the network first, for its attraction.

### VD-10. Whose is the specification?

**Recommendation: a folder `spec/` in this repository, MIT licence, versioned apart from the engine, written with running tests and not in advance. Version 1.0 only after a second implementation of the merge and score parts, in another language, passes the suite.**
**Ground:** a specification with one implementation describes that implementation.
**Refused:** a standards body now; a separate repository before anyone else needs it.

## Smaller ones, already leaned on in the text

| Id | Question | Recommendation | Where |
| --- | --- | --- | --- |
| VD-11 | Default of adaptation | `static`; `measured` by choice; `off` always there | [Adaptation 2](hardware-adaptation.md#2-the-switch) |
| VD-12 | May tuning lower the effort on weak devices? | Never by itself. Only the request may | [Adaptation 1](hardware-adaptation.md#1-the-rule-before-everything-else) |
| VD-13 | Split by document or by word | By document | [Architecture 9](architecture.md#9-choices-made-here-and-what-was-rejected) |
| VD-14 | Where words and vectors are fused | Only at the asker | [Distributed 4](distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact) |
| VD-15 | Fewer than k per level | Only on request, labelled | Same |
| VD-16 | Does a phone work for others? | Off by default; on power and Wi-Fi if the owner agrees; never for strangers by itself | [Distributed 19](distributed-search.md#19-what-a-phone-can-and-cannot-do-here) |
| VD-17 | A leaf that does not know part of a plan | Refuses. Never ignores | [Distributed 18](distributed-search.md#18-different-versions-at-the-same-time) |
| VD-18 | Do we promise private questions? | No. We say that whoever is asked sees them | [Distributed 16](distributed-search.md#16-who-may-ask-whom-and-what-may-be-refused) |
| VD-19 | First encoding | JSON, a binary form after measuring | [Specification 7](specification-outline.md#7-messages) |
| VD-20 | Is banking a goal? | Kept possible, not aimed at yet; no compliance claimed | [Use cases 5](use-cases.md#5-banking) |
| VD-21 | A global reputation score for instances | No | [Distributed 17](distributed-search.md#17-instances-that-lie-or-are-wrong) |

## Taken

None yet. A row moves here with the maintainer's words, the date, and what was changed from the recommendation.
