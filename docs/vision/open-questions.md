# Open questions

**Status: open.** Part of the [draft vision](README.md). What we do not know. How the register works: [governance](governance.md).

"Who": **M** the maintainer's to answer; **T** a test or measurement can answer; **R** more reading can.

## Where this draft reads the brief in its own way

The brief of 23 December is the source. In these places the draft gives something other than its plain words. The maintainer should say whether that is right.

| Id | The brief | The draft | Why |
| --- | --- | --- | --- |
| VQ-01a | Results from thousands and millions of devices combined into one | Millions belong, write and search. **One question goes to few of a million**, found by routing; to all only as a rare, budgeted *wide question* | Work grows with the square of the devices ([arithmetic](distributed-search.md#2-how-many-devices-can-one-question-reach)) |
| VQ-01b | Works together on a small phone | A phone asks and writes; helpers answer for it while it sleeps | The phone's system stops apps |
| VQ-01c | Tunes itself to the hardware | It may change speed, never an answer | Else two devices disagree and no one knows |
| VQ-01d | Complete information for a language model | As complete as what answered, and it says what did not | Completeness cannot be proved from inside |
| VQ-01e | The most efficient and scalable engine | An aim. We found no fair test that could show it, and claim nothing | Figures of others are on their machines and data |
| VQ-01g | A search across hundreds and thousands of devices in parallel | **Given**, for powered devices under one authority. Phones on battery are answered for by helpers. The first draft had left this out | One percent of a core per device carries it up to about ten thousand ([VD-23](decisions.md#vd-23-thousands-of-devices-at-once)) |
| VQ-01h | Most relevant and complete, for language models too | In a network too large to ask all, plain-language questions and vectors are answered from a **chosen part**, and the answer says so | Nothing but filters can safely rule a partition out for them ([why](distributed-search.md#11-routing-whom-not-to-ask)) |
| VQ-01i | Banking among the uses | Kept possible; not aimed at before phase 7 | Certification and support are beyond one maintainer |
| VQ-01j | Each instance takes part in combining results | A phone does not merge for others by default | Battery, and it may fall asleep in the middle |
| VQ-01f | The network itself decides the merges | Each node decides for its own children, by one rule; no one has the whole plan | No one can know the whole |

## Questions

| Id | Question | Who | How it could be known | Waits for it |
| --- | --- | --- | --- | --- |
| VQ-02 | The title rule does not fit a plan of weights (settled by reading it). **Which of the two**: a title part with coverage, or a new rule? And does the first keep today's order? | M, T | The choice is [VD-22](decisions.md#vd-22-what-becomes-of-the-title-rule); then the Python reference, old against new, on all judged sets | Phase 3, VD-03 |
| VQ-03 | On real questions, how many partitions remain after safe skipping? And for plain-language ones, how much is lost when only the likeliest are asked? | T | **In phase 0:** cut a real collection by owner; count for 100, 1,000, 10,000 parts, with both kinds of questions | **Phase 7. The main risk** (F-47) |
| VQ-04 | Are the score bits equal on x86-64, on Android, and in the shipped libraries? | T | Run the digest there. For x86-64 the repository's Linux checks can do it now | Phase 3; planned for phase 0 |
| VQ-05 | Who runs a helper for a person who has none, and who pays? | M | A product decision | Phase 6 |
| VQ-06 | Is "whoever is asked sees the question" acceptable for the circle? For an organisation? | M | | Phase 6 |
| VQ-07 | How old may word counts be before ranking suffers? | T | Counts from 1, 10, 50 % older data on judged sets | Phase 3 |
| VQ-08 | How long do deletion marks live, when a device may sleep for months? | M, T | First value 30 days, then a full copy; what does that cost? | Phases 4, 6 |
| VQ-09 | How many small segments may a phone carry before search is slower than 15 %? | T | Prototype | Phase 4 |
| VQ-10 | Is `static` adaptation worth it on a real phone for word search? | T | `off` against forced paths | Phase 5 |
| VQ-11 | Which judged sets can we use for commerce in other languages, music, banking? | R | Search; else make small ones | Phase 2 and after |
| VQ-12 | Does a phone's battery allow answering for the circle at all? | T | A week on a real phone, one question every few minutes | Phase 6 |
| VQ-13 | Weighted sum or rank fusion for words and vectors? | T | Both on held-out sets. The papers disagree | Phases 1, 2 |
| VQ-14 | What spelling rule helps "addidas" without harming rare true words? | T | A set with both kinds | Phase 2 |
| VQ-15 | How large is a word card for real partitions, and what does it reveal? | T, M | Measure; then decide what may leave a device | Phase 6 |
| VQ-16 | Should results from a phone show the owner's name to others in the circle? | M | | Phase 6 |
| VQ-17 | Which language and who for the second implementation? | M | | Phase 3, VD-10 |
| VQ-18 | Is a complete record of questions (audit) ever on by default? | M | It helps banking and harms privacy | Before audit is built |
| VQ-19 | How is a true answer told from planted text that agrees with itself? | R | Unsolved in what we read | Phase 8 |
| VQ-20 | Does each instance need a clock at all beyond certificates? | T | The simulator with wild clocks | Phase 7 |
| VQ-21 | What share of answers may be incomplete before a realm counts as unhealthy? | M | | Phase 7 |
| VQ-22 | The present score has scores of several fields added in its own way. Is the "best word in a group, then add" form right for all of them? | T | Same work as VQ-02 | Phase 3 |
| VQ-23 | Are the **[search]** sources right? | R | Open each | Any decision that leans on one |
| VQ-24 | How are word counts given per distinct **set** of required labels without cards that are too large or tell too much? Who may do the adding, seeing them all? | T, M | Count the distinct sets in real data (the engine keeps up to 64 today); smallest group shown | Phase 3 in one process, phase 6 between devices |
| VQ-25 | How coarse should the steps of the text score be, inside which a shop's figure decides? | T | WANDS and Shopping Queries, several step sizes | Phase 2 |
| VQ-26 | How long does one search take on real managed devices, and what share of a core may it take? | T, M | Phase 0's figures; the maintainer sets the share | VD-23, phase 7 |
| VQ-27 | Can copies merge segments for themselves and get the same bytes? | T | Prototype when the format is designed | Copying traffic, phase 7 |
| VQ-28 | Is there a real library whose read text makes updates dear? | M, T | Ask users; measure theirs with consent | Phase 4, second step |
| VQ-29 | Should the engine refuse, or warn about, an index folder without file protection? | M | | Phase 6, F-83 |

## Disputes with the independent reading

**None.** All eighteen findings of the [reading of 23 December](reviews/2026-12-23-independent-reading.md) were accepted. In one place we went further than it proposed: it would label every answer with two caps `exact: false`; we define the order of the two caps, so that the answer *is* exact whenever the longer list suffices, and tested that
([distributed search, 4](distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact)). Reader and author are the same model, so agreement between them is weak evidence.

## Answered

None yet.
