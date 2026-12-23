# Distributed search: one question, many instances, one answer

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build. The words used are
defined in [architecture](architecture.md#2-the-words-used-in-all-these-documents). Numbers marked *arithmetic*
follow from the stated assumptions. They are not measurements.

## 1. In short

1. The asker turns the question into a **plan**, and the plan carries every word's weight. All leaves use one ruler.
2. The router drops every partition that **cannot** match, and the plan goes to the rest through a tree.
3. Each leaf returns its best k. Each merger joins its children's lists and passes up its own best k. This is exact for
   the parts that answered, whatever the shape of the tree.
4. The remaining **time** goes down with the plan. Each level answers with what it has before its time ends.
5. Every result keeps its origin. Every answer says what was searched, skipped, refused, late or away.
6. Where one ruler is impossible, results are joined by rank, and the answer says so.

## 2. Why one question must not go to every device

Take a million devices, each asking ten questions a day. If every question goes to every device, each device answers ten million
questions a day: 116 a second, day and night (*arithmetic*). No phone can. The work grows with the
**square** of the number of devices.

One question to a million leaves, with k = 100 and 96 bytes per result, moves about 9.6 GB (*arithmetic*). And if each device answers
in time with probability 0.999, about a thousand are missing every time. The chance that all answer is nil.

So the design has three rules:

- **Route first.** The number of leaves asked depends on where answers can be, not on how many devices exist.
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

A leaf then needs only what is in the document: how often the word occurs, and how long the document is. It takes no logarithm
and looks up no rarity. Leaves holding different data, or slightly older data, still give the same document
the same score.

**What stale counts can do.** If the asker's counts are old, *all* scores shift together. The ranking may be a little worse than with
fresh counts. It stays one ranking, and the merge stays exact. That is a much milder failure than the usual one.

### Where the asker gets the counts

Each owner publishes a small **statistics card** per partition: number of documents, average lengths, and counts for its words, kept apart
[per rights label](#16-who-may-ask-whom-and-what-may-be-refused). Cells add them up. The planner uses the sum, and the plan names its version.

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

**Rejected alternatives.** (a) Every instance holds the same counts: they are never the same at the same moment.
(b) A count round before every question: one more round trip for all, to help a few. It remains for the words that need it.
(c) Learned score mapping per source: needs training data for each source, and drifts.

## 4. The rule of merging, and when it is exact

**One order.** Score, highest first; then the document's stable key; then the partition's. No two different results are ever equal,
so the order is total, on every machine.

**One rule.** *A node returns the first k, under that order, of everything its children returned and everything it holds.*

**Why it is exact.** If a result is in the final top k, fewer than k results beat it anywhere. So fewer than k beat it at any node below,
and no node drops it. This does not depend on the shape of the tree, so the shape can be chosen for speed alone, changed between questions, or
differ from branch to branch. A test for this draft built 400 random trees with ties and doubled documents: with k at each level, 0 differed from
one global sort; with k/2 at each level, 28 did. A second run with a cap of two per group also gave 0 of 400
([runs](zig-feasibility.md#6-the-merge-itself)).

**It stays exact with** removal of doubles by key, and a cap per group ("at most two per shop"): anything a node drops has enough better
results of its own group, and those still stand above it higher up.

**It is not exact with** these, so they happen **only at the asker**, after the merge:

| Operation | Why it breaks | What we do |
| --- | --- | --- |
| Rank fusion of words and vectors | A rank inside one leaf is not the global rank | Merge the two lists **separately**, fuse once at the asker |
| Scaling scores to 0–1 by the list's own best and worst | Depends on what else is in the list | Not used |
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

**F, the width,** is the smallest of four limits: the bytes it can receive in the time (about F × k × result size), the merging it can do in
the time, the connections it may open, and a ceiling from policy. The first is usually the tight one. A result is about 96 bytes on the way up, because text is fetched only for
the winners.

| Leaves after routing | k = 100, width 32 | k = 100, width 100 | One flat level |
| ---: | --- | --- | --- |
| 1,000 | 2 levels, 0.3 MB at the asker | 2 levels, 1 MB | 9.6 MB |
| 10,000 | 3 levels, 0.3 MB | 2 levels, 1 MB | 96 MB |
| 1,000,000 | 4 levels, 0.3 MB | 3 levels, 1 MB | 9,600 MB |

*(arithmetic)*. More levels receive less and wait more: each level adds a trip and its own slowest child. So: **the fewest levels that fit.** A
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
| Up to k results: key, partition, score, sort values, group key, sequence number | About 96 bytes each | No text |
| One such list per channel (words, vectors, names) | × channels | Fused only by the asker |
| Counts by value, if asked | Bounded | With an error bound, [section 14](#14-counts-and-facets) |
| Coverage of the branch | Small, bounded | [Section 8](#8-what-the-asker-is-told-when-part-of-the-network-did-not-answer) |
| The best score it could **not** include because it ran out of time, as an upper bound | 4 bytes | Lets the asker judge a miss |

Going down, a merger may add the **score to beat**: the k-th best so far. A late leaf then skips everything that cannot reach it. It is safe because
the ruler is one, and results equal to it are kept.

**Then the winners' text** is fetched from the instances that hold them, in one more round, within a byte budget. An asker that needs lower delay may ask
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
  "answered": 371, "skipped_cannot_match": 33,
  "late": 5, "unreachable": 2, "refused": 1, "version_mismatch": 0,
  "documents_known": 8240000, "documents_covered": 8101000,
  "map_complete": true,
  "exact_over_answered": true,
  "missing_could_change_answer": true,
  "oldest_part": {"partition": "stock-north", "age_seconds": 95},
  "missing": [{"partition": "books-07", "reason": "late", "best_possible_score": 11.2}],
  "missing_not_listed": 7
}
```

- **The sum must hold:** known = answered + skipped + late + unreachable + refused + mismatch. Each merger adds its children's numbers. A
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
6. optionally the serving leaf's **signature** over all this and the plan's hash.

Mergers never rewrite these. With signatures, a merger can drop a result but cannot invent one or change its origin. The path through mergers is kept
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
sequence number seen per partition (as a digest, kept by the asker or helper), and the last result's place in the order. The next page asks for "k after this place". It costs the same as the first page.

- A leaf that still holds that generation gives an exact next page.
- A leaf that does not says so, and the page is marked `moved`: something may be missing or shown twice.
- Pages end at a stated depth. Reading everything is a different operation, an export, with its own permission.

The present `find` already binds its cursor to a generation and refuses a stale one ([decision 0006](../decisions/0006-pattern-search.md), section 1). The network form
loosens refusal to a label, because in a thousand partitions one always moved.

## 14. Counts and facets

A facet ("Colour: red 1,204") adds up over the tree. It is exact if every leaf sends every value. With few values, it does. With many, each leaf sends its most
frequent ones and the **largest count it left out**. The answer then gives a count and how wrong it can be. Whether a total is exact, a lower bound or an estimate is
part of the number, never a footnote.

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

1. **Realms first.** Members hold a membership record signed by the realm's authority, with an end date. Every message is signed and encrypted.
2. **Two identities per question:** the asking *instance*, and the *person or service* on whose behalf. Rights belong to the second. A merger passes on
   the original asker's signed right. It never uses its own.
3. **Rights are applied at the leaf, before ranking** (INV-03). Mergers and askers cannot be trusted to hide what they were given.
4. **An owner may refuse** anyone, anything, at any time, without a reason; limit k, text length, rate, hours, battery use; answer from a helper; answer with
   places and no text; or not be listed at all.
5. **Coverage obeys rights too.** The names of partitions are shown only to those who may know they exist. Otherwise the answer says
   `undisclosed: true`: there may be parts you cannot see. That is the honest form of a secret.

**The question is private too.** A question tells what someone wants, buys or fears. So: ask only the leaves routing says may match; carry no name of the person to leaves
that do not need it; leaves keep no text of questions by default; logs hold counts. A private-search scheme that hides the words from the server exists, and costs
145 core-seconds a query in one published system ([research 7](research.md#7-strangers-and-peers)). We do not promise it. **We say plainly: whoever is asked sees the question.**

**An answer leaks as well.** Scores, counts, and time tell about hidden documents. The repository already records one such time signal
([authorization](../authorization.md)). **Word counts are the trap of this design.** If the asker takes its weights from counts over *all* documents, the weight of a rare word tells whether a hidden document
holds it. Today's engine avoids this by counting only what the asker may see. The network must too: cards give counts **per rights label**, an asker receives only the sums of the labels it holds, and an owner may
withhold counts for very small groups. This costs larger cards ([VQ-24](open-questions.md)). Other leaks are in the [failure register](failure-register.md).

## 17. Instances that lie or are wrong

| Harm | Limit |
| --- | --- |
| A leaf claims a high score | **The asker can check it.** The plan has all weights, so score = function of the passage. For the winners, the asker counts the words in the returned passage and recomputes. A mismatch drops the result and marks the leaf |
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
| Answering others in its circle | While its app is open, or on power and Wi-Fi if the owner agreed | Be counted on. The system suspends apps, and the network with them ([research 11](research.md#11-phones)) |
| Being found when asleep | Through a helper that holds a replica or a card, by the owner's choice | Wake for each question |
| Merging for others | No, by default | It costs battery, for strangers, unreliably |
| Being asked by strangers | Only if the owner says so. Default never | |
| Memory | Bounded work per question; answers read one after another | Hold hundreds of lists at once |

The first request after a rest wakes the radio, and the radio stays awake for seconds. So a phone sends one message to a helper and gets one answer. Updates of cards and
segments go together, on Wi-Fi and power where possible.

**No helper?** A circle without one still works. It searches the devices awake on the local network and says which were not. That is less than people expect from "one search over all my devices", and
the answer must show it.

## 20. A worked example (invented)

A shop's application asks "waterproof walking boots, under 100, in stock"; 400 partitions, 3 copies each; budget 150 ms; k = 50.

1. The planner analyses the words, adds the synonym "hiking" as a group, takes weights from the cached sums, sets the filters `price < 100` and `in_stock`.
2. The router skips 340 partitions: no shoes there, or no price under 100. 60 remain.
3. The asker's F is 100. It asks 60 leaves directly: one level. It gives them 120 ms.
4. At 40 ms, 57 have answered. For the 3 late ones it asks a second copy, with the score to beat. Two answer.
5. At 120 ms one is missing. Its best possible score is 6.1; the 50th result has 7.4. So the absence is harmless: `missing_could_change_answer: false`.
6. The asker breaks ties by the shop's own figure, fetches text for the 50, and answers in 135 ms with coverage 59 of 60 asked, 340 skipped.

The same code, on one phone with one partition, is steps 1, 3 and 6 with a list of one.

## 21. What is promised

| Promise | Holds | Does not hold |
| --- | --- | --- |
| The top k is exact over the partitions that answered | Class A, k at each level, exact channels | Class B or C; approximate vector search; sending under k |
| The answer is exact in full | When every partition answered, was skipped safely, or could not have changed it | A map that is not complete |
| Missing parts are named or counted | Always inside a realm | Open federation: only for those asked |
| Same question, same data, same answer, on any hardware and tree | Class A, when the same partitions answer | When time cuts different parts |
| Every result has its origin | Always | |
| An answer by the deadline | The asker always answers, perhaps with little | That it is complete |
| An exact global ranking over millions of devices in a fixed time | **Never.** Not by us, and we found nobody who has it | |
