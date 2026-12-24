# Distributed search: one question, many instances, one answer

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build. The words used are
defined in [architecture](architecture.md#2-the-words-used-in-all-these-documents). Numbers marked *arithmetic*
follow from the stated assumptions. They are not measurements.

## 1. In short

1. The asker turns the question into a **plan**, and the plan carries every word's weight. All leaves use one ruler.
2. The router drops every partition that **cannot** match, and the plan goes to the rest through a tree.
3. Each leaf returns its best k. Each merger joins its children's lists and passes up its own best k. This is exact for
   the parts that answered, whatever the shape of the tree, under the conditions of [section 4](#4-the-rule-of-merging-and-when-it-is-exact).
4. The remaining **time** goes down with the plan. Each level answers with what it has before its time ends.
5. Every result keeps its origin. Every answer says what was searched, skipped, refused, late or away.
6. Where one ruler is impossible, results are joined by rank, and the answer says so.

## 2. How many devices can one question reach?

**A limit that stands before all of this section:** the specification lets one question reach at most **1,000 instances**, mergers counted, since the right that travels with it names each receiver ([SPEC-RIGHTS-19](spec/09-rights-ownership-freshness.md); [VD-94](decisions.md#asked-after-the-outside-review)). What follows says what the devices' *time* would bear. For everything here above 1,000, the "several thousand" as well as the wide question, a way to allow it is missing and **open before phase 7** ([VQ-311](open-questions.md)).

The brief asks for a search "across hundreds and thousands of devices in parallel". **By the devices' time that can be had.** What cannot be had is every question to every one of
*millions*. The line between the two is arithmetic, and it lies near ten thousand.

### The budget

What is scarce is the devices' own time, not the asker's. Assume that a search of one device's data takes 10 ms of one core, that a device gives others 1 % of one core (864 seconds a
day), that each person asks ten questions a day, and that a result takes about 200 bytes on the way up. *(All four are assumptions, to be measured in phase 0 and 7.)* If every question goes to
every device:

| Devices | Questions each device answers per day | Its work per day | Sent per device per day, k = 10 | Can it be had? |
| ---: | ---: | --- | --- | --- |
| 10 | 100 | 1 second | 0.2 MB | Yes |
| 1,000 | 10,000 | 100 seconds, 0.12 % of a core | 20 MB | **Yes, on computers with power and a network cable or Wi-Fi** |
| 5,000 | 50,000 | 500 seconds, 0.6 % | 100 MB | **Yes, the same** |
| 8,640 | 86,400 | 864 seconds: the 1 % is used up | 173 MB | The limit under these assumptions |
| 1,000,000 | 10,000,000 | 100,000 seconds: more than a core has in a day | 20 GB | **No** |

The work grows with the **square** of the devices, since both the askers and the asked grow. A battery-run phone falls out much earlier, at a few questions a day: each one wakes its radio
([section 19](#19-what-a-phone-can-and-cannot-do-here)).

### What can be asked in parallel, at each size

| Size ([architecture](architecture.md#6-four-sizes-of-network)) | An ordinary question goes to | At most, per question |
| --- | --- | --- |
| **Circle** | Every device that is awake, and the helper for those asleep | About ten |
| **Managed devices** | **Every device that is awake and powered, in parallel:** 1,000 as specified, several thousand by the arithmetic; helpers for the rest. Routing makes it cheaper and is not needed for it to work | Thousands |
| **Fleet** | Every partition that may match; all of them if need be. Servers give all their cores: 1,000 servers of 16 cores can answer some 1,600 such questions a second even with no routing (*arithmetic*) | Thousands of servers |
| **Millions** | The partitions routing names, or helpers holding their data | As the question allows; everyone only as a wide question |

### The wide question

A question may ask for **everyone**: an auditor's, a safety recall's, a language model's that gathers evidence and has time. It is a mode with a name, `reach: "wide"`, and not a default.

- **It is patient.** Its time is minutes or hours. Devices asleep find it at their helper when they wake. The answer comes in rounds, and its coverage grows: "61 % after a minute, 88 % after a day".
- **It needs a right of its own**, given by the realm, and names a purpose the owners can see. *What such a right looks like is not designed: the one there is names at most 1,000 receivers.*
- **The realm has a budget for all wide questions together**, counted in seconds of device time. With 1 % of a core per device and 10 ms a search, that is 86,400 wide questions a day, about one a second, **whatever the size of the network**
  (*arithmetic*). For a million people that is one each in about twelve days. For phones on battery the first limit is ten a day for the whole realm.
- **Its cost is shown before it is sent.** For a million devices and k = 10: about 2.8 core-hours, 2 GB from the leaves, 0.2 MB at the asker through a tree of width 100. With k = 100, ten times the bytes.
- **An owner may still refuse,** and is counted.
- Some are always missing. If each device answers with probability 0.999, about a thousand of a million do not.

### The rules that follow

- **Route where it pays.** Up to several thousand powered devices, asking all is affordable (and up to 1,000 it can be said in a message today). Above, the number asked depends on where answers can be.
- **Bring sleeping devices' data to helpers** before the question comes, if the owner allows it.
- **Never promise "all".** Promise "exact over these", and name the rest.

## 3. One ruler: the plan travels with the question

### The problem

A BM25 score depends on how rare a word is, and every index counts its own. In this engine three more things
depend on the local index: the spelling rule fires only when no local passage holds the word ([`fuzzy-v1`](../fuzzy-v1.md)), the
groups of accented forms depend on the words held ([`fold-groups-v3`](../fold-groups-v3.md)), and the title field has averages of its
own ([`title-field-v1`](../title-field-v1.md)). Two instances would run two different questions and call them one.

### The choice

**All of that is decided once, by the asker, and written into the plan:**

- the analysed words, with spelling variants, folded forms and synonyms as explicit groups;
- **one weight per word per field, as a number**, with rarity already applied;
- the average length per field, and the ranking constants;
- filters, the fields, the sort order, k, limits.

Vespa accepts such weights in a query, and Solr caches counts of the whole collection for this purpose ([research 6](research.md#6-scores-from-separate-indexes)). The idea is proven;
sending *everything* that depends on an index, and asking for equal bits, is what we add.

A leaf then needs only what is in the document: how often the word occurs, and how long the document is. It takes no logarithm
and looks up no rarity. Leaves holding different data, or slightly older data, still give the same document
the same score.

**What stale counts can do.** If the asker's counts are old, *all* scores shift together. The ranking may be a little worse than with
fresh counts. It stays one ranking, and the merge stays exact. That is a much milder failure than the usual one.

**What this does not give.** Two askers may hold counts of different age, or use different planners. Then the *same words* become two *different plans*, and the order may differ a little. The promise is therefore:
**same plan, same data, same answer.** Every answer names its plan (`plan_id`), the version of the counts, and their age. An application that wants two people to see one order sends the first plan again, or lets one helper plan for both. If the counts
are older than the realm's limit, the answer says `counts_old: true`.

**The title rule of today does not fit** a plan of weights alone: it multiplies by the share of the question's words found in the title. The plan therefore needs one more part, or the rule is replaced. That is a choice for the maintainer:
[VD-22](decisions.md#vd-22-what-becomes-of-the-title-rule).

### Where the asker gets the counts

Each owner publishes a small **statistics card** per partition: number of documents, average lengths, and counts for its words, kept apart
[per set of required rights labels](#16-who-may-ask-whom-and-what-may-be-refused). Cells add them up. The planner uses the sum, and the plan names its version.

| Way | Rounds | When |
| --- | --- | --- |
| **Cached** (default) | None extra | The realm's sum is held by the asker or its helper |
| **Asked** | One extra, only for words the cache lacks | A rare or misspelled word: leaves answer "held in n documents" and "near words" |
| **Delegated** | The helper makes the plan | A phone, which should not hold a large vocabulary |

A word unknown everywhere gets a fixed weight, defined in the specification.

### The same bits everywhere

Scores must be equal bit for bit, or ties break differently on different machines. A check made for this draft found that
**the platform's logarithm is the weak spot**: the same Zig source gave different last bits in a debug and in a release build
on one machine. Additions, multiplications and divisions gave the same bits everywhere we ran them, WebAssembly included
([the check](zig-feasibility.md#4-the-same-score-on-every-machine)). With weights in the plan, leaves use only those four
operations, in a stated order. This removes the problem without a special number format.

**Rejected alternatives.** (a) Every instance holds the same counts, as Vespa's global model does: good inside one fleet, never the same at the same moment on phones.
(b) A count round before every question: one more round trip for all, to help a few. It remains for the words that need it.
(c) Learned score mapping per source: needs training data for each source, and drifts.

## 4. The rule of merging, and when it is exact

**One order.** Score, highest first (or its coarse step, if the plan names one); then the plan's order values, such as the shop's own figure; then the exact score; then the document's stable key; then the partition's. Every leaf and merger uses all of it: a tie
broken only at the asker comes too late, since the loser may have been cut below. No two different results are ever equal,
so the order is total, on every machine.

**One rule.** *A node returns the first k, under that order, of everything its children returned and everything it holds.*

**Why it is exact.** If a result is in the final top k, fewer than k results beat it anywhere. So fewer than k beat it at any node below,
and no node drops it. This does not depend on the shape of the tree, so the shape can be chosen for speed alone, changed between questions, or
differ from branch to branch. A test for this draft built 400 random trees with ties and doubled documents: with k at each level, 0 differed from
one global sort; with k/2 at each level, 28 did. A second run with a cap of two per group also gave 0 of 400
([runs](zig-feasibility.md#6-the-merge-itself)).

**It stays exact with** removal of doubles by key **and one cap per group** ("at most two per shop", "one per variant"): anything a node drops has enough better
results of its own group, and those still stand above it higher up. The condition: a document has the same group and score wherever a copy lives. One path per partition ([section 5](#5-how-the-network-decides-the-levels-of-merging)) sees to that for replicas.

**It is not exact with two different caps inside the tree,** such as one per variant and one per content. The independent reader showed it by hand: leaf 1 holds A (score 10, variant 1, content 1); leaf 2 holds B (9, variant 1, content 2) and
C (8, variant 2, content 2). One index answers A, C. In the tree, leaf 2 drops C as a double of B, the asker drops B for A, and C is lost.

**The rule for a second cap:** the tree applies one cap, the variant. The asker applies the other, afterwards, over a longer list of k′ (first value 2k). The specification *defines* the answer in this order. Then:

- if k results remain, the answer is exact by that definition, and `exact: true` is right;
- if fewer remain, the asker fetches the next page of the tree, or answers with `exact: false`.

We checked this on 400 random trees: both caps in the tree, 13 wrong; second cap at the asker over 2k, 0 wrong and none too short ([run](zig-feasibility.md#6-the-merge-itself)). This goes a step beyond the reader's proposal to label every such answer inexact: the
label is needed only when the longer list runs out.

**It is not exact with** these, so they happen **only at the asker**, after the merge:

| Operation | Why it breaks | What we do |
| --- | --- | --- |
| Rank fusion of words and vectors | A rank inside one leaf is not the global rank | Merge the two lists **separately**, fuse once at the asker |
| Scaling scores to 0–1 by the list's own best and worst | Depends on what else is in the list | Not used |
| A second cap (same content) | It meets results the first cap has yet to remove | At the asker, over k′, as above |
| "Results unlike each other" | Depends on the other results | At the asker, over a longer list (k′ > k), labelled |
| A reranking model | Same | Same |
| A filter applied afterwards | Leaves fewer than k | All filters go into the plan |

**Sending less than k** is allowed only as a stated saving (`exact: false`). It is not the default.

## 5. How the network decides the levels of merging

No one plans the whole tree. **Each node plans only its own children**, using the same rule. A realm is already arranged in cells of about a hundred
with a few stronger members each, and cells group into regions by network distance. The merge tree is that arrangement with the
parts that cannot match cut off.

A node that must cover a set of partitions does this:

1. **Drop** partitions that cannot match ([section 11](#11-routing-whom-not-to-ask)).
2. **Search** those it holds itself, own or replica.
3. If the rest need no more than **F** leaves, ask them directly. If more, group them by cell and hand each group to one merger in that cell, with a
   share of the time.
4. Merge, answer.

**One partition, one path.** The parent names the partitions each child must cover. The sets do not overlap, and a child never widens its own. Copies of one partition are only ever asked **by the same parent**, which takes one answer: once two branches have merged and cut to k, a stale copy's results cannot be taken
out again. The plan carries a depth limit, and a merger that finds itself already on the plan's path refuses. So an old map cannot make a circle, nor count a partition twice.

**F, the width,** is the smallest of four limits: the bytes it can receive in the time (about F × k × result size), the merging it can do in
the time, the connections it may open, and a ceiling from policy. The first is usually the tight one.

**How large is a result?** The first draft said 96 bytes. The reader wrote one out with all the fields of the specification then: about 400 bytes in JSON, 200 in binary. We changed the message instead of the wish: identities stand **once per list** in a small table and a result refers to them by number; the
signature comes with the text, for the winners only ([specification 6](specification-outline.md#6-the-answer)). A made-up result of that form has about 150 bytes in JSON and 70 in binary, word counts included. We plan with **200**.

What the asker receives, per channel, k = 100 *(arithmetic)*:

| Leaves asked | Levels at width 32 | Levels at width 100 | One flat level, 200 bytes |
| ---: | --- | --- | --- |
| 1,000 | 2 | 2 | 20 MB |
| 10,000 | 3 | 2 | 200 MB |
| 1,000,000 | 4 | 3 | 20,000 MB |
| **At the asker: 96 / 200 / 400 bytes a result** | 0.3 / 0.6 / 1.3 MB | 1 / 2 / 4 MB | |

With k = 10 all of these are ten times smaller. More levels receive less and wait more: each level adds a trip and its own slowest child. So: **the fewest levels that fit.** A
phone asker has a small F, perhaps 8, and normally hands the whole question to one helper, which is a tree of one more level.

**Who becomes a merger.** Only instances whose card says so: on mains power, awake, not loaded. Among these, rendezvous hashing on
(question id, cell) picks one, so different questions use different mergers and everyone computes the same second choice. Merging moves to where the data
is: first within one machine, then one site.

**If a merger dies,** its parent asks the second choice once, if time remains. If not, the whole branch is reported missing. It is not guessed.

**A canary first.** Before a wide question goes out, it runs on one or two leaves. A question that crashes a leaf then crashes two, not ten thousand.

**Rejected.** The asker plans the whole tree: it would need a fresh map of everybody. A fixed tree: it breaks at the first death, and one
root carries all load. Random gossip of results: robust, but its time has no bound.

## 6. What each level sends up

| Part | Size | Notes |
| --- | --- | --- |
| Up to k results: key, a number for the partition, score, order values, group, content hash, lengths and word counts | About 150 bytes each in JSON, 70 in binary | No text, no signature |
| A table of the partitions named: owner, server, term, sequence, age | About 200 bytes per partition, once | |
| One such list per channel (words, vectors, names) | × channels | Fused only by the asker |
| Counts by value, if asked | Bounded | With an error bound, [section 14](#14-counts-and-facets) |
| Coverage of the branch | Small, bounded | [Section 8](#8-what-the-asker-is-told-when-part-of-the-network-did-not-answer) |
| The best score it could **not** include because it ran out of time, as an upper bound | 4 bytes | Lets the asker judge a miss |

Going down, a merger may add the **score to beat**: the k-th best so far. A late leaf then skips everything that cannot reach it. It is safe because
the ruler is one, and results equal to it are kept.

**Then the winners' text** is fetched from the instances that hold them, in one more round, within a byte budget, with the leaf's signature over the result. So a merger's alteration is found at this step. An asker that needs lower delay may ask
leaves for short passages at once and pay the bytes.

## 7. Time

- The plan carries **time remaining**, not a clock time. Clocks of devices disagree; durations do not much.
- Each level keeps a share for merging and the way back, and passes on the rest. First value: 20 %, then measured per level.
- When its time ends, a node answers with what it has. It does not wait for a slow child.
- A node that receives a plan with no time left does nothing and says so.
- An answer, a cancel or an expired budget stops the work below. A search loop looks at its budget at bounded steps.
- The application chooses the budget. A typed query may have 100 ms; an LLM collecting evidence may have ten seconds.

## 8. What the asker is told when part of the network did not answer

Every answer has a **coverage** part. It counts partitions and, where known, documents. Invented example:

```json
"coverage": {
  "partitions_known": 412,
  "answered": 352, "skipped_cannot_match": 33, "not_asked": 17, "too_old": 2,
  "late": 5, "unreachable": 2, "refused": 1, "version_mismatch": 0,
  "documents_known": 8240000, "documents_covered": 8101000,
  "map_complete": true,
  "exact_over_answered": true,
  "missing_could_change_answer": true,
  "oldest_part": {"partition": "stock-north", "age_seconds": 95},
  "missing": [{"partition": "books-07", "reason": "late", "best_possible_score": 11.2}],
  "missing_not_listed": 26
}
```

- **The sum must hold:** known = answered + skipped + not asked + too old + late + unreachable + refused + mismatch. Parts the asker may not know of are **outside** "known" and shown only as `undisclosed: true`. Each merger adds its children's numbers. A
  child that never answered is counted by its parent, which knows what it asked for. So nothing gets lost quietly.
- **`missing_could_change_answer`** is worked out, not guessed. If the best score a missing partition could give is below the k-th result, its absence is
  harmless, and the answer is exact in spite of it. The bound comes from the largest contribution each word can make, times its weight. For a part that cannot be reached, it
  holds only as of that part's last card. If the part may have changed since, the flag stays `true`.
- **`map_complete: false`** in an open network: nobody knows who exists. Then no percentage is shown, because it would have no honest base.
- **Skipped is not missing.** Skipped was shown unable to match.
- **For an LLM**, the difference between "searched everything, found nothing" and "found nothing in what was searched" must reach
  the model as a plain sentence, not only a field ([use cases](use-cases.md#3-llm-applications)).

## 9. Where a result came from

Every result carries:

1. the document's key and the exact place in it (as today: path, first and last line);
2. the **partition** and its **owner**, by identity and readable label;
3. the instance that **served** it, if a replica;
4. the owner's term and sequence number, and its age;
5. the channels and ranks that put it there;
6. when its text is fetched, the serving leaf's **signature** over all this and the plan's hash. It may be left out only inside a fleet run by one operator.

Mergers never rewrite these. With signatures, an invented or altered result is found when its text is fetched, and dropped. Until then it may have pushed a real one out, so the asker takes the next in its list, or labels the answer. A merger that *drops* a result is not found this way ([section 17](#17-instances-that-lie-or-are-wrong)). The path through mergers is kept
only in a trace, on request. It costs bytes and shows the inside of a network to strangers.

An owner may choose a **pseudonym** for its label. The origin is then stable but not personal.

## 10. When one ruler is not possible

| Class | When | How merged | What the answer says |
| --- | --- | --- | --- |
| **A. One ruler** | Same plan, same scoring version | By score. Exact over what answered | `merge: "score"` |
| **B. Re-scored** | The other engine cannot take weights, but returns word counts and length, or the text | The merger scores again with the plan. Order among returned results is right; a good result may never have been returned | `merge: "rescored"`, `exact: false` |
| **C. Ranks only** | An unlike engine, or one that tells nothing | Take turns by rank, weighted per source, with a cap per source. Then, if time allows, rerank the joined list on its text | `merge: "rank"`, scores not shown as comparable |

- Classes are **never mixed silently**. A list with B or C parts is labelled as a whole, and each result says its class.
- For C without overlap, rank fusion is only taking turns ([research 6](research.md#6-scores-from-separate-indexes)). We say so instead of
  calling it a score. The rerank on text is what brings quality.
- Two members of one realm on different scoring versions are class C to each other until one can run the other's version.

**The promise for C is small on purpose:** the best results of each source are present, in each source's own order. No more can be known.

## 11. Routing: whom not to ask

Each partition publishes a **summary card**, versioned with its sequence number. Two different uses are kept apart:

- **Cannot match (safe).** Ranges of values (dates, prices), lists of tags, and a filter of the words held. If a required word is
  certainly absent, skip. A false alarm costs one wasted question. About 9.6 bits a word give 1 % false alarms: a partition with a million
  different words needs 1.2 MB (*arithmetic*), so a phone sends its card rarely, or a coarse one.
- **Cannot reach the top (safe).** The largest contribution of each frequent word. With the score to beat, this skips more. It is only safe with one ruler. The average length
  comes with the plan, so a card holds the best (count, length) pairs of a word and not a finished score; without them, weight × (k1 + 1) is always a safe bound.
- **Unlikely to be good (a loss).** Estimates of value per partition. Used only when the request allows it. Counted as `not_asked`, never as skipped.

**What no card can skip safely.** Both safe rules need something a partition must hold. Two kinds of question lack it:

- a question in plain language with **no required word** ("how do I get my money back after a cancelled trip"). Almost every partition holds some of its words. The second rule still helps, less with every added word;
- **every vector list**. A vector is near or far, never absent.

For these only the filters skip safely (dates, tags, owner). After that there are two ways: ask everyone who is left, which [section 2](#2-how-many-devices-can-one-question-reach) allows up to several thousand powered devices, or let the router pick and count the rest as `not_asked`, with
`exact: false`. Questions from language models are mostly of this kind. How much routing really saves, for both kinds, is **not known**. It decides more of this design than any other number, so it is measured in phase 0 ([VQ-03](open-questions.md)).

**An old card is dangerous only one way:** the partition has a new word and the card does not know. So every card has a sequence number, and a
question may demand "cards not older than". Partitions changed since then are asked anyway.

**A card tells about its owner.** A list of words held is close to a list of interests. Cards stay inside the realm unless the owner says otherwise;
an owner may send only ranges, or nothing, and is then always asked or never, as it chooses ([privacy](#16-who-may-ask-whom-and-what-may-be-refused)).

## 12. Doubled results

| Double | Handled |
| --- | --- |
| The same partition answered twice (owner and replica, or a hedge) | One answer per partition is taken; the document key removes the rest |
| The same document in two partitions | Same key: one stays |
| The same **content** under different keys (a file on two phones) | A content hash as a group key, one shown, the others as `also_at`. That list holds what was seen; it may be short, and says so |
| Almost the same content | Not decided in the network. The asker may group its final list |

The doubles are removed at **every** level before cutting to k. Otherwise ten copies of one file fill a child's list and push out real results.
Hashes of content let someone test whether a device holds a known file, so they are used only within a realm, keyed with the realm's secret.

## 13. Pages

"Results 101 to 200" by counting would need 200 from every leaf, and lists change in between. Instead a **cursor** holds the plan's hash, the
sequence number seen per partition (as a digest, kept by the asker or helper), the last result's place in the order, **and the groups already shown, with how many of each**. The next page asks for "k after this place, without the groups that are full".

The groups are needed. With a cap, a leaf that knows only the place sends again a variant that page one has shown. On 400 random trees with a cap of one per variant, page two was wrong 398 times with the place alone and never with the groups added
([run](zig-feasibility.md#6-the-merge-itself)). So the cursor grows, by about 8 bytes per group shown, and the stated depth bounds it.

- A leaf that still holds that generation gives an exact next page, if the plan's one cap is the only one. A second cap at the asker continues from its own list, and the page is `exact: false` if that runs out.
- A leaf that does not says so, and the page is marked `moved`: something may be missing or shown twice.
- Pages end at a stated depth. Reading everything is a different operation, an export, with its own permission.

The present `find` already binds its cursor to a generation and refuses a stale one ([decision 0006](../decisions/0006-pattern-search.md), section 1). The network form
loosens refusal to a label, because in a thousand partitions one always moved.

## 14. Counts and facets

A facet ("Colour: red 1,204") adds up over the tree. It is exact if every leaf sends every value. With few values, it does. With many, each leaf sends its most
frequent ones and the **largest count it left out**. The answer then gives a count and how wrong it can be. Whether a total is exact, a lower bound or an estimate is
part of the number, never a footnote.

**Say what is counted.** Documents, or variants after grouping: they differ, and a shop wants the second. A document held in two partitions would count twice. Within one partition a leaf counts each group once. Across partitions a sum is exact only if a group lies wholly in one of them,
which the shop's way of splitting should ensure. Otherwise the number is marked an upper bound.

## 15. Copies, hedges and refusals

- **Which copy.** The asker prefers a copy near it, fresh enough for the request, and not loaded. Copies are placed by rendezvous hashing with
  weights for size.
- **One hedge.** If a leaf has not answered by the time 95 % normally have, a second copy may be asked. Hedges stay under 5 % of questions, and stop
  when the network is loaded. Then they make things worse.
- **One retry,** by the level directly above, to another copy, never after "overloaded, do not retry", within 10 % of its traffic.
- **A refusal is an answer.** `busy`, `not_allowed`, `cannot_run_plan`, `too_expensive`, `no_time`, `asleep_soon`. It is fast, and counted in coverage.
- **What is shed first:** speculative and background questions, then hedges, then wide questions, then a person's typed question last.

## 16. Who may ask whom, and what may be refused

**Default: nobody.** An instance answers only its own application until its owner changes that. Today the engine's service listens on the local
machine only ([authorization](../authorization.md)); the network keeps this as the starting point.

1. **Realms first.** Members hold a membership record signed by the realm's authority, with an end date. Every connection proves both ends and is encrypted. Rights and results carry signatures of their own, because they pass through others. Only a fleet under one operator may leave the results' signatures out.
2. **Two identities per question:** the asking *instance*, and the *person or service* on whose behalf. Rights belong to the second. A merger passes on
   the original asker's signed right. It never uses its own. The right is bound to the plan's hash and to who may use it, and lives for minutes, so a copied one is of little use.
3. **Rights are applied at the leaf, before ranking** (INV-03). Mergers and askers cannot be trusted to hide what they were given.
4. **An owner may refuse** anyone, anything, at any time, without a reason; limit k, text length, rate, hours, battery use; answer from a helper; answer with
   places and no text; or not be listed at all.
5. **Coverage obeys rights too.** The names of partitions are shown only to those who may know they exist. Otherwise the answer says
   `undisclosed: true`: there may be parts you cannot see. That is the honest form of a secret.

**The question is private too.** A question tells what someone wants, buys or fears. So: ask only the leaves routing says may match; carry no name of the person to leaves
that do not need it; leaves keep no text of questions by default; logs hold counts. A private-search scheme that hides the words from the server exists, and costs
145 core-seconds a query in one published system ([research 7](research.md#7-strangers-and-peers)). We do not promise it. **We say plainly: whoever is asked sees the question.**

**A merger sees what passes through it:** keys, scores and origins, though not text. So a merger must be a member that may see these results itself, or one the realm trusts with everything, as a company does its servers. If neither is at hand, the asker asks the leaves directly. Sealing the fields for the asker is possible, but a
merger still needs scores and groups. We do not promise more.

**An answer leaks as well.** Scores, counts, and time tell about hidden documents. The repository already records one such time signal
([authorization](../authorization.md)). **Word counts are the trap of this design.** If the asker takes its weights from counts over *all* documents, the weight of a rare word tells whether a hidden document
holds it. Today's engine avoids this by counting only what the asker may see. The network must too. Counts **per label** are not enough: a document that needs both "staff" and "legal" would be counted under each, and an asker with only "staff" would see it in the sum. So cards give counts per distinct **set of required labels**, and an asker
receives the sums of the sets it fully satisfies.

- **Who adds?** A member that sees every set's counts: the realm's planner or helper. It must be trusted with them, though not with text. A phone never receives the sets, only its sum.
- **What it costs.** The number of distinct sets decides a card's size, not the number of labels. The present engine keeps such groups up to 64 sets and counts exactly above ([authorization](../authorization.md)). In a network, "counts exactly" is the extra round of [section 3](#3-one-ruler-the-plan-travels-with-the-question).
- An owner may withhold counts for very small groups. The size on real rights is open ([VQ-24](open-questions.md)). Other leaks are in the [failure register](failure-register.md).

## 17. Instances that lie or are wrong

| Harm | Limit |
| --- | --- |
| A leaf claims a high score | **The asker can check that score and shown text agree.** The hit carries each word's count and each field's length. For the winners, the asker recomputes the score from them and counts the words in the fetched passage. A mismatch drops the result and marks the leaf. **Limits:** it cannot check that the text is real; if only part of the scored text is shown, only a lower bound of the counts; and a hit without text is marked `unchecked` |
| A document is stuffed with words, so its high score is "true" | No proof exists. Cap per source, sources' own weights set by the realm, content seen as data and never as instructions |
| A merger drops results | A small share of questions, one in a thousand at first, is also sent to a few leaves directly and compared |
| A merger or replica invents or alters | Signatures by leaf and owner |
| One party appears as many | Only a realm's authority creates members. In an open federation, caps are per *vouching member* and not per name |
| An instance claims "nothing here" to save work | Audit as above; honest refusals are free of blame, so lying gains nothing |
| Poisoned text for a language model | Origin shown with each passage; several independent origins asked for on important claims; the application decides. **Not solved by anyone** ([research 7](research.md#7-strangers-and-peers)) |

A marked leaf is asked less, then not at all, inside this realm. There is no global reputation score. It would be one more thing to game.

## 18. Different versions at the same time

In a large network versions always differ. Each message has a protocol version, and each card lists the plan features and scoring versions it can run. The rule:
**a leaf that does not know something in the plan refuses that plan; it never ignores the unknown part.** An ignored filter shows forbidden or wrong results. A leaf runs the current and the
previous scoring version. The planner picks the newest that the needed leaves share, or treats the rest as class C, or reports `version_mismatch`. It decides by a rule in the plan, not by chance.

## 19. What a phone can and cannot do here

| | A phone can | A phone cannot, or should not |
| --- | --- | --- |
| Asking | Ask, through one helper, on one connection | Hold a wide tree itself: many connections and answers over its radio |
| Answering its owner | Always, also with no network. **This never depends on the network** | |
| Answering others in its circle, **iPhone** | Only while its app is open and in front. Power changes nothing: a suspended app runs no code, and Apple names no exception | Be found when its app is closed. **Its system may still accept the connection**, so an open connection is no sign of life |
| The same, **Android** | While its app is open; also on power, if the owner agreed to a visible running service | Be counted on. The system suspends apps, and the network with them ([research 11](research.md#11-phones)) |
| Being found when asleep | Through a helper that holds a replica or a card, by the owner's choice | Wake for each question |
| Merging for others | No, by default | It costs battery, for strangers, unreliably |
| Being asked by strangers | Only if the owner says so. Default never | |
| Memory | Bounded work per question; answers read one after another | Hold hundreds of lists at once |

The first request after a rest wakes the radio, and the radio stays awake for seconds. So a phone sends one message to a helper and gets one answer. Updates of cards and
segments go together, on Wi-Fi and power where possible.

**A sign of life must come from the application.** A phone counts as awake only after its app has answered a small message in a stated time. Otherwise a sleeping iPhone uses up the question's whole budget
([TN2277, in research 11](research.md#11-phones)).

**No helper?** A circle without one still works. It searches the devices awake on the local network and says which were not. That is less than people expect from "one search over all my devices", and
the answer must show it.

## 20. A worked example (invented)

The shop's plan says: text score in coarse steps, then the shop's own figure, then the exact score.

A shop's application asks "waterproof walking boots, under 100, in stock"; 400 partitions, 3 copies each; budget 150 ms; k = 50.

1. The planner analyses the words, adds the synonym "hiking" as a group, takes weights from the cached sums, sets the filters `price < 100` and `in_stock`, and writes the order into the plan. Every leaf and merger sorts by it, so nothing the shop prefers is cut below.
2. The router skips 340 partitions: no shoes there, or no price under 100. 60 remain.
3. The asker's F is 100. It asks 60 leaves directly: one level. It gives them 120 ms.
4. At 40 ms, 57 have answered. For the 3 late ones it asks a second copy, with the score to beat. Two answer.
5. At 120 ms one is missing. Its best possible score lies in a lower step than the 50th result's. So the absence is harmless: `missing_could_change_answer: false`.
6. The asker joins the lists in the same order, applies the second cap (same content) over its longer list, fetches text for the 50, and answers in 135 ms with coverage 59 of 60 asked, 340 skipped.

The same code, on one phone with one partition, is steps 1, 3 and 6 with a list of one.

## 21. What is promised

| Promise | Holds | Does not hold |
| --- | --- | --- |
| The top k is exact over the partitions that answered | Class A, k at each level, exact channels | Class B or C; approximate vector search; sending under k |
| The answer is exact in full | When every partition answered, was skipped safely, or could not have changed it | A map that is not complete |
| Missing parts are named or counted | Always inside a realm | Open federation: only for those asked |
| Same **plan**, same data, same answer, on any hardware and tree | Class A, when the same partitions answer | When time cuts different parts; when two askers make two plans of the same words ([section 3](#3-one-ruler-the-plan-travels-with-the-question)) |
| Several thousand powered devices asked in parallel *(1,000 as specified, the rest open: VQ-311)* | Managed devices and fleets, under the budget of [section 2](#2-how-many-devices-can-one-question-reach) | Phones on battery; millions, except as a wide question |
| Every result has its origin | Always | |
| An answer by the deadline | The asker always answers, perhaps with little | That it is complete |
| An exact global ranking over millions of devices in a fixed time | **Never.** Not by us, and we found nobody who has it | |
