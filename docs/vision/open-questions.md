# Open questions

**Status: open.** Part of the [draft vision](README.md). What we do not know. How the register works: [governance](governance.md).

"Who": **M** the maintainer's to answer; **T** a test or measurement can answer; **R** more reading can.

**The numbers.** VQ-01 to VQ-29 are the vision's, VQ-101 to VQ-121 the specification's, VQ-200 to VQ-216 the design's. The gaps are room that was left, not questions that were dropped.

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

## Questions of the specification

What two instances must agree on, and what is not known of it.

| Id | Question | Who | How it could be known | Waits for it |
| --- | --- | --- | --- | --- |
| VQ-101 | Does a plan need "must not hold this word", "or" between filters, or "no brand, or not this brand"? (`not_in` and `own_filter`, added since, answer a part) | T, M | Real questions of a shop and of a person | The first shop |
| VQ-102 | Could nested caps (at most 5 per shop, and 1 per variant inside a shop) be allowed? By reasoning they stay exact, since each variant lies in one shop | T | The random trees of this suite with two nested caps | [VD-55](decisions.md) |
| VQ-103 | How often does the bound from the plan alone say `yes` where nothing would have changed? If nearly always, the flag is noise | T | Judged sets cut in parts, with parts left out | SPEC-ANSWER-15 |
| VQ-104 | May a required word be met by the title alone, as here? | T | The J2 questions and a shop's | SPEC-PLAN-08 |
| VQ-105 | How does a document larger than one message travel to a copy? | T | Pieces with a hash each; design with the copies | Option `copies` |
| VQ-106 | Are the rules of [part 13](spec/13-passages.md) complete, so that two builders cut one file alike? They are written down now. One cutter written from them agreed with the reference on 117 goldens and 20,000 random texts, but by an author who knew the code. 17 vectors since suite 0.3 | T | A second cutter written from the text and the vectors alone | A second implementation that indexes files |
| VQ-107 | How is a place given in things without lines: a page, a second in a recording, a cell? | M | Look at what hosts can say | PDF and other formats |
| VQ-108 | `sequence` and `data_digest` tell that *something* changed, also when only hidden documents did. Is that acceptable? A digest over what the asker may see would close it. By arithmetic: 32 bytes and one addition a change for each set of labels in use; 16 bytes read a document (1.6 MB at 100,000) for a set not seen before ([SPEC-ANSWER-13](spec/06-answer.md)) | M, T | How many sets of labels a real shared collection has | Shared collections |
| VQ-109 | Which signature and which form of key? | R, M | A reader who knows the field. Not chosen here on purpose | Option `signed`, every realm |
| VQ-110 | `keep_until` serves two opposite wishes: gone by that day, and not gone before it. Two fields? | M | Decide with the first case of law | Option `copies` |
| VQ-111 | Does every usual language write a binary32 number as SPEC-MSG-06 asks, without special care? | T | JavaScript does: 20,028 numbers came back unchanged. A few lines each in Swift, Kotlin, Go, Rust | The second implementation |
| VQ-112 | Does the Zig engine give the bits of the scoring vectors? For one contribution a copy of its expression does. For the title, by reading, not always: it adds in another order | T | Feed the vectors to `scoring.zig` and `title_field.zig` in a test | Phase 3 |
| VQ-113 | May a document have several values of one name (sizes 38 to 44, tags of a note)? The specification has one; the design's store may hold many. A question that uses such a field cannot be sent today | M, T | The first real catalogue. Then a rule for equality, order, facets and caps over many values | D1, option `values` |
| VQ-114 | Must two askers make the same plan from the same words and counts? The specification says *should* and lets the logarithm differ in the last bit; the design has one own logarithm, so that they do: its algorithm is [written down](design/plan-and-scoring.md#making-a-plan) and gives the nearest number for every argument from 1 to 2^33 | M, T | Vectors for the weight, run in the project's logarithm on every target | A2; then SPEC-SCORE-14 could become a *must* |
| VQ-115 | Between instances, does anybody need to be told whether the text or the name of a file matched, and at which rank? The search itself is a plan ([part 4](spec/04-plan.md#6-the-questions-of-a-folder-of-files-written-as-plans)); this report is local | T, M | Ask the host app what it shows of it; a second plan in `filename` gives it at the price of a second question | E2, H |
| VQ-116 | The engine lets one question have more words, groups and filters than a message may carry. How many real questions are refused by that? | T | Count over the project's question sets, with near spellings | H |
| VQ-117 | Folders with rights of their own (*roots*): a plan can choose them by a filter, but a right between instances names labels only. Is a label for each root enough? | M, T | The rights matrix with roots written as labels | H1 |
| VQ-118 | What do whole numbers from −127 to 127 cost in quality against binary32, and is a dot product of vectors of length 1 the same order as today's cosine? | T | One judged set, both forms, with the host's own model | VD-58, C4 |
| VQ-119 | How is a record of a catalogue cut, and what does its cutter's name fix? The vectors use the name `record-v1` and no text says what it means. The design cuts above 1,600 characters | M, T | Written as a rule when step D1 is cut, with vectors | D1 |
| VQ-120 | How does a *file* become a document: which fields, a title from its name by which rule, a key when an index has several roots, what of bytes that are not UTF-8? [Part 13](spec/13-passages.md) starts from a text and does not say | M, T | Written from the engine's rules (`title-field-v1`, `path-tokenizer-v1`); then one folder through two programs | A second implementation that indexes files, VQ-106 |
| VQ-121 | One line of any length is one passage: a file without line breaks gives a passage of its whole size, longer than a message may be. Cut such lines, or refuse them on the way? | T, M | Count lines over 1,600 characters in real folders; a new cutter's name, since it changes passages | A second cutter; `fetch` |

VQ-113 to VQ-121 were found when the specification and the design were made one.

### What waits for keys and signatures (VQ-109)

Nobody here may choose them; the project has no one who knows the field. This is what stands still until someone does.

| Waits | What of it can be built and tested before | What cannot |
| --- | --- | --- |
| [SPEC-RIGHTS-05](spec/09-rights-ownership-freshness.md), a right is signed by the realm | Everything a right *says*: plan, asker, receiver, labels, end; each refusal has a vector | That it was the realm who said it |
| SPEC-RIGHTS-09, SPEC-RIGHTS-10, one owner, and his order of states | The order of `term` and `sequence`; a lower term is refused | That a change came from the owner |
| [F-76](failure-register.md), the realm's key lost or stolen; a member removed | nothing | How keys are given out, changed and taken back |
| SPEC-RIGHTS-14, `erase` carries the owner's own signature | Erasing, and the report of it | That the order came from the owner |
| SPEC-RIGHTS-17, signed text (option `signed`) | The canonical bytes to be signed (SPEC-MSG-07, with vectors) | Signing and checking. **No instance may declare the option** |
| SPEC-ANSWER-07, invented counts | Arithmetic: a score that does not fit its counts | Counts that are invented together with the score |
| SPEC-DATA-08, 128 bits of a hash | Against chance | Against someone who builds two documents with one hash |
| Design [part i](design/instance-among-others.md) | The core takes "the signature was checked" from its host | The host's side |
| **Step H2** | With a stand-in for signatures inside the simulator, plainly named so | Its release |
| **Step H3**, a circle on real devices | Nothing but the run book | All of it. H4, H5 follow |
| VT-NET-08, VT-NET-12, VT-NET-15 | The first, with the stand-in | The second and the third |

**Nothing in A, B, C, D, E, F or G waits for them.**

## Questions of the design

| Id | Question | Who | How it could be known | Waits for it |
| --- | --- | --- | --- | --- |
| VQ-200 | What taking the logarithm out of the inner loop gives | T | Step A1: VT-TIME-01, before and after, on a quiet machine | Nothing; a gain is hoped for |
| VQ-201 | How many scores and orders change by the one order of sums and by our own logarithm | T | Step A2: old and new side by side, all three question sets | The release of A2 |
| VQ-202 | How many users of `both` with a path prefix there are, and whether counting over all visible files ranks better or worse there | T | The 6 `path-prefix` cases of the 58 with `field: both`; more cases must be written | VD-50 |
| VQ-203 | Does the pack give more facts in 6,000 bytes than ten cut passages? | T | The new held-out set of at least 160 cases | Phase 1 |
| VQ-204 | The best number of passages a file, the "half of the best score" rule, and taking turns among questions | T | On the *tuning* half only; three values each | C2 |
| VQ-205 | In a network: near spellings over all vocabularies without sending them whole | T | Count the words within distance 1 and 2 in the project's sets; if a hundred at most, send them with counts and mark a cut | Phase 6 |
| VQ-206 | The step "share of the largest possible score": is one share right for short and long questions? | T | WANDS with an invented shop's figure; look at how many results share a step | D6 |
| VQ-207 | Does one length for all fields of a product cost quality against lengths for each field? | T | WANDS, reference only, before any format | Nothing planned |
| VQ-208 | The ratio (20) of `fuzzy-v2` | T | A set of 100 misspellings and 100 rare true words | D7 |
| VQ-209 | Time of the walk with three clauses and five facets | T | A benchmark of the loop alone, step D2 | Phase 2's target |
| VQ-210 | How often a phone's update touches waiting entries only, so that kept files help | T | Counters in the app's own log over a week | The worth of B2's shortcut |
| VQ-211 | Bytes of a real `MANIFEST` with the section table, and whether d3's reader is really 300 to 400 lines | T | Step B1 | VD-51 |
| VQ-212 | Growth of corrections for removed passages in a segment | T | A generated month of changes | Segments |
| VQ-213 | Does `sysctl`, `getauxval` or `cpuid` ever name a feature that then fails? | T | Self-check results from every device tried | Phase 5 |
| VQ-214 | Does the model answer better when given the coverage sentence? | T, M | A small paid run with a frozen set, by the maintainer's leave (INV-01 keeps it outside the engine) | Nothing; it would tell if the sentence is worth its words |
| VQ-215 | How much of phase 6 falls on the host app | T | A paper trial with the app's own code before `net/` is begun | Phase 6 |
| VQ-216 | Is the order "first occurrence in the question" free of surprises for words joined by folding? | T | Vectors of the specification's part *the plan* | A2 |

| VQ-300 | A file name whose ending is written with the Kelvin sign (U+212A) for the k of `.markdown`: Markdown for the Python reference, plain text for the engine. Which is mended? The specification's rule means the engine's reading ([part 13](spec/13-passages.md)) | T | Change the reference to fold A to Z only; one vector with such a name in both. **The reference is mended ([S9-T5](../tasks/S9-T5.md), 24 Dec 2026: 632 names run through the engine, none differs); the vector stands: V-CUT-060 ([S9-T8](../tasks/S9-T8.md)), which found the same fault in the specification's model, mended there** | A second cutter; nothing on a phone |
| VQ-301 | How far do ten runs of the four phone figures spread, on each of the two phones? | T | One trial by the orchestrator with [the definitions](test-plan/README.md#phones-working-definitions) | Every pass mark that says "not above its spread" |
| VQ-302 | Does a person need a *phrase*, or every place of a word, over several of his devices? A plan has required words and no phrase | M, T | Ask the app's users what they do with `find` | H3; then a new kind of need in the plan |
| VQ-303 | After a hit from another device, may one read the lines around it? `fetch` gives the passage only | M, T | The first circle; a field `around` in `fetch`, within the same rights and bytes | H3 |
| VQ-304 | In a folder that is synced after all, may a prune take a file that has not arrived for one that is lost? A writer cannot tell them apart. In the third reading's model two of three sets of late files made it remove a generation that was whole elsewhere ([F-105](failure-register.md)) | M, T | First whether any host does it: the warning `index_in_synced_folder`, counted. Then perhaps: no prune in such a folder, which lets it grow | Nothing in B1. A host that wants to sync an index |
| VQ-310 | Shall an answer carry a state for every partition of its cover, and not only a number for each state? Without it a parent cannot see that a part was searched twice and another left out, nor which one was called `skipped`. *Cost, by arithmetic:* one sign for each partition in the order of the cover, so 1,000 bytes for 1,000 partitions and 100,000 for the largest cover; with names of 16 characters some 19 bytes more each. It would remain the child's word ([F-112](failure-register.md#found-by-the-outside-review-open-before-the-network)) | M, T | The simulator with one liar in ten (VT-NET-11), once with it and once without | H1's messages; nothing in one process, where the set names each part |
| VQ-311 | How does a question reach more than 1,000 instances? *(a)* A right for an audience that is described and not listed, with the cover given as a signed commitment that each level can only make narrower. *(b)* Several bounded questions, each with its own right, and one last merge. (b) needs no new cryptography and more messages; (a) needs a review by someone who knows the field ([F-111](failure-register.md#found-by-the-outside-review-open-before-the-network)) | M, T | A written threat model of both | Phase 7: H4 beyond 1,000 instances, H5. [VD-94](decisions.md#asked-after-the-outside-review) holds until then |
| VQ-321 | Is one entry kept for each file that is not text (path, size, time, labels), so that an answer under a filter by path or time can be complete? Today's design keeps counts for each root only. *Cost, by arithmetic:* 36 bytes and the path, 84 at paths of 48 bytes, in the state section, which every change writes anew: 0.84 MB more in each write for 10,000 pictures. The names of such files would then lie in the index, which they do not today | M, T | How often a host asks with a filter **and** `require_complete`, and how many such files real folders hold | Nothing in C1 or C2 |
| VQ-322 | The keeper of held-out cases, as built, gives one comparison for one attempt: one pair of true or false for each budget of each case. VT-QUAL-06 wants the same three figures against a second opponent from the same run, and VT-QUAL-07 a count from it. Does the scorer's answer grow to hold several comparisons, or does each cost an attempt? *Found by the tester of [S9-T1](../tasks/S9-T1.md)* | T | Decide with T-07, before it is cut; a wider answer is a change of the keeper and its tests | T-07, C2 |
| VQ-323 | **How little passes "lower end above 0".** By the exact count, 4 cases won and none lost of 160 (2.5 points) already has its lower end above 0, and 3 won has not; a sign test on 4 to 0 gives p = 0.125. The test plan says that about ten points can be seen with 160 cases; that holds when cases are both won and lost. Is "above 0" C2's bar as it stands, or does it ask for a least number of differing cases or another test beside it? *Found by the tester of [S9-T1](../tasks/S9-T1.md)* | M | Arithmetic exists; the choice of a bar is the maintainer's, with VD-83 | C2's judgement |
| VQ-324 | **A new Zig test makes the shipped libraries look stale.** The natives' digest (`source_digest.py`) covers `zig/build.zig` and every file of `zig/src` not named `*_test.zig`, the test roots among them. So a tool that only adds tests (T-01, T-09, T-11) cannot land without the three natives being made again, though no shipped byte changes. Do such tools ride with a step that makes natives anyway, or does the digest leave out the test roots and read `build.zig` more finely? The second changes what guards a release | M | Both are known ways; the digest is part of how a release is checked, so the choice is the maintainer's. Until then: ride with a step that makes natives | T-01, T-09, T-11 |
| VQ-320 | A word that stands in nearly every passage of a very large collection weighs less than 2^-20, the smallest weight a message may carry ([part 4](spec/04-plan.md)); from about 8.4 million passages on its weight is 0 *(arithmetic)*. Is the group sent with the smallest weight, sent empty, or is the question refused? Each changes `asked`, the score, or what can be asked | M, T | A made plan with such a word, by all three ways, against one index that holds everything | H1; nothing on one device |
| VQ-325 | A hit whose score its own counts do not give is dropped. What does the list then say? The specification's working assumption: it is not `exact`, a missing part could have changed it, and the reason is a ninth word, `score_refused` ([part 6](spec/06-answer.md)). The other way: the whole child is `invalid`, with no new word, against list B's sentence that one hit falls. The choice must also settle which sentence of SPEC-ANSWER-17 a list so emptied gets, and that SPEC-MERGE-09 would call it ended | M | Both are built in a line or two of the reference model; the choice is what an asker is told. Whether a peer that is not trusted turns the SHOULD into a MUST belongs to VD-06 | H1's messages; nothing on one device |
| VQ-326 | Page two of a set of indexes, after an update that changes a count: does the cursor carry page one's weights, or is page two refused? The design promises `moved` and the plan's id does not allow it ([pages](design/several-indexes.md#pages)) | M | *(a)* the cursor carries the weights, or the plan, and the page is labelled `moved`: longer cursors, weights that are a little old. *(b)* refused, and said so: no page two after most updates | E2 |
| VQ-327 | Shall the evidence carry the title's groups for a hit that is one only because its title holds a required word, so that an asker can check it? Today it does not, and the text says that the evidence does not prove eligibility ([SPEC-ANSWER-07](spec/06-answer.md)). A member would change the form of the message | M | A change of form is cheapest before anything speaks this protocol; the cases are those of V-TREE-015 | H1; nothing on one device |
| VQ-328 | An evidence pick that cannot be given takes its copies with it, although a copy in shorter lines could have been cut to fit, and the passage is lost ([worked cases](design/evidence.md#worked-cases)). Shall a copy then stand for its pick, and what does that cost? The row of picks would have to be made anew | M, T | Count, in real folders, the picks with a line over the budget that have a copy in other lines | C2 |
| VQ-329 | **What crosses two versions?** Five things, each run or read in [the verification](../reviews/2026-12-24-pr-35-durable-evolution-contract-verified.md). *(a)* SPEC-MSG-09 cannot be kept in the case it is made for: a child of another version that refuses in its own protocol is counted `invalid` and not `mismatch`, so the rule holds only if the form of a refusal never changes, and no rule says that. *(b)* Nothing says what the list in `hello` is for, or which of two common versions is taken. *(c)* A plan with a member of a later minor version is `invalid` where SPEC-SCOPE-07 wants `cannot_run_plan`, since the schema is asked before the ability (SPEC-MSG-08). *(d)* A card's options are a closed list of six, so a later option cannot be said to an older reader, while scorings and analysers are open names already. *(e)* Shall the list of protocols hold the message's own, and shall a list in a card or a `hello` (protocols, roles, options, scorings) hold each entry once? Today all are taken, the same option six times too ([part 8](spec/08-messages.md), [part 11](spec/11-versions.md)) | M | A pair of versions as fixtures, before there are two real ones. Under 0.x two instances have the very same number (SPEC-VERS-03), so before 1.0 nothing breaks but the counted state of *(a)*, which is wrong today when two drafts meet | H1, which fixes the first form of a message |
| VQ-330 | **What does a library say of itself?** `ss_version()` answers the contracts' number; the package number and the commit cannot be read from a library (S9-T4, on its own branch: six libraries, one answer). `ss_open` gives the reason of a refusal only as text, which the phone app reads. Shall a library name its package and build, and shall the open give a code? The header's words "contract/build version" mislead; they are a product file and are not touched here | M | Both are changes of the exported interface | Nothing now; a host that holds several libraries |
| VQ-331 | **A way out that does not depend on the index's form.** Nothing exports a folder the engine has published. For records and vectors that a host brought, the index may be the only copy. A logical export would be a new capability. [The review](reviews/2026-12-24-durable-evolution-contract.md) asks for its design before B1c | M | Who needs it first: D1's records and C4's vectors | D1, C4 |
| VQ-332 | **A second set of vectors beside the first.** A collection has one model and one form, a plan one `vector`, an answer at most two lists, and the store no kind twice in a segment. C4 leaves several models out on purpose, and fixes one identity for each generation in a form that is one-way. Is a name for the representation reserved in C4's section before that form is fixed? Belongs with [VD-58 and VD-60](decisions.md) and [F-79](failure-register.md) | M | Decide before [C4](tasks/C4-host-vectors.md)'s form is fixed; nothing is to be built for a second set now | C4 |

VQ-300 to VQ-303 came with the [second reading](reviews/2026-12-23-second-reading-spec-and-design.md), VQ-304 with the [third](reviews/2026-12-23-third-reading-corrections-and-retention.md), VQ-310, VQ-311 and VQ-320 on with the mending after the outside peer review. VQ-322 and VQ-323 came with the test of the keeper of held-out cases ([S9-T1](../tasks/S9-T1.md)). VQ-324 was found when the next tools were filed. VQ-325 to VQ-328 came with the [second outside reading](reviews/2026-12-24-research-design-extension.md) and [its verification](../reviews/2026-12-24-pr-34-research-design-extension-verified.md), in [S8-T10](../tasks/S8-T10.md). VQ-329 to VQ-332 came with the [third outside reading](reviews/2026-12-24-durable-evolution-contract.md) and [its verification](../reviews/2026-12-24-pr-35-durable-evolution-contract-verified.md), in [S8-T11](../tasks/S8-T11.md).

The two that decide most, VQ-203 (is the pack better?) and VQ-03 (does routing save?), are only questions. If either is answered with no, a good part of the design's parts d or i is not worth building.

## Disputes with the independent reading

**None.** All eighteen findings of the [reading of 23 December](reviews/2026-12-23-independent-reading.md) were accepted. In one place we went further than it proposed: it would label every answer with two caps `exact: false`; we define the order of the two caps, so that the answer *is* exact whenever the longer list suffices, and tested that
([distributed search, 4](distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact)). Reader and author are the same model, so agreement between them is weak evidence.

## Answered

None yet.
