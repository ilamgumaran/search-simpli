# Independent reading of the draft vision

**Reader:** Claude Opus 5.6 (`claude-opus-5-6`), 23 December 2026. Not the author. An agent's reading is no approval ([governance, 1](../governance.md#1-who-decides)).
**Read:** all fourteen documents of `docs/vision/` and [S8-T1](../../tasks/S8-T1.md), at `eef575d7`.
The author runs the same model as this reader. That is a weakness of this check: we may share blind spots.

## 1. Verdict: FIT AFTER CORRECTIONS

The core idea is sound: one ruler sent with the question, k at every level, coverage in every answer, one owner per partition.
The sums I redid are right, and every Zig run gave what the draft says. The draft is unusually open about its limits.

It should not be shown before findings 1 to 10 are corrected. Several sentences promise exactness that fails on a small counter-example.
One recommendation for the maintainer rests on a rule that this repository's own documents contradict. One point of the brief is shrunk without being listed.

## 2. Findings, in order of weight

"DS" is [distributed search](../distributed-search.md), "WS" is [writes at scale](../writes-at-scale.md), "HA" is [hardware adaptation](../hardware-adaptation.md).

### 1. The merge is not exact with two caps at once, nor from page two on

**Draft.** DS 4: "It stays exact with removal of doubles by key, and a cap per group". DS 12 adds the content hash as a second group key. The specification adds `group_cap` by variant.
DS 13: page two asks for "k after this place", and a leaf that still holds its generation "gives an exact next page".

**Found.** One cap is exact. Two different caps together are not. By hand, with one result per variant and one per content hash, k = 2:

- Leaf 1 holds A (score 10, variant 1, content 1).
- Leaf 2 holds B (9, variant 1, content 2) and C (8, variant 2, content 2).
- One index: A stays, B falls to A's variant, C stays. **Answer A, C.**
- The tree: leaf 2 keeps B and drops C as a double of B. The asker then drops B. **Answer A.** C is lost and nobody is told.

Page two fails with a single cap. A group shown on page one is unknown to the other leaves, so its next member comes back on page two.

**Evidence.** A small program (Zig 0.16.0, `ReleaseSafe`, SCRATCH/s8t1v/zig/caps.zig; 10 leaves, 300 invented documents, k = 20):

```text
by hand: one index gives 2 results, the tree gives 1
400 trees, k at every level: one cap 0 wrong; variant cap + content doubles 16 wrong;
page two by cursor under one cap 400 wrong
```

The groups were made common on purpose, so 400 of 400 is not a rate to expect. The author's own test has one cap, one page, and one score per document wherever its copy lives.

**Correction.** DS 4: "It stays exact with removal of doubles by key and **one** cap per group. Two different caps together (variant and content) are not exact. The second is applied at the asker over a longer list, and the answer is labelled `exact: false`."
DS 13: "With a cap, the cursor must also carry the groups already shown, or the page is marked `moved`." Put both cases in suite S4.

### 2. Counts "per rights label" cannot be added up in this engine

**Draft.** DS 16: "cards give counts **per rights label**, an asker receives only the sums of the labels it holds". VD-03 and VQ-24 lean on it.

**Found.** The engine's rule is *all required labels*: "a principal may see a chunk only when it possesses every required label" ([authorization](../../authorization.md)). A document may carry several labels.
Counted under each label, it is counted twice for someone who holds both. **Someone who holds only one gets it counted, though hidden.** That is the leak the sentence is meant to stop.
The engine already does it rightly: "Per (root, label set) groups" (same document, S3-T3), and falls back to an exact count above 64 sets.

**Correction.** "Counts are given per distinct **set** of required labels. An asker receives the sums of the sets it fully satisfies." Update VD-03, VQ-24 and F-32. Say that the number of sets, not of labels, decides the size of a card. Say also who does the adding: that member sees every set's counts.

### 3. The shop's figure "as a later tie-breaker" would do almost nothing

**Draft.** [Use cases 4](../use-cases.md#4-commerce), item 3: the shop's figure is a "**later tie-breaker** by default". DS 20 step 6: "The asker breaks ties by the shop's own figure" after the merge.

**Found.** Two faults:

- The draft's score is a 32-bit float from word count and length. Two products seldom tie to the last bit. So stock and popularity would seldom matter. The idea is Algolia's, and it works there because the steps before it are coarse and tie often.
  Its page says that a criterion "is only used if there is a tie between all the previous criteria" ([ranking criteria](https://www.algolia.com/doc/guides/managing-results/relevance-overview/in-depth/ranking-criteria)). Commerce comes first in the brief, and [the table](../use-cases.md#1-the-needs-side-by-side) marks this figure **A**.
- A tie broken only at the asker is not exact: a tied product was already cut below. The specification has it right (`order_values`, rule 8.1). DS 4 and DS 20 contradict it.

**Correction.** Use cases: "The text score is first put into declared coarse steps (part of the plan), then the shop's figure decides inside a step; or a declared formula mixes them." DS 4: "Score, then the plan's order values, then the document's key, then the partition's." DS 20 step 6: move the tie-break into step 1.

### 4. The present title rule cannot be written as weights; the draft says only "not shown"

**Draft.** [Specification 5](../specification-outline.md#5-scoring-version-bm25-w1): the title rule "must be expressed in this form … That they can be is not shown yet". Phase 3 stops if they cannot.

**Found.** It can be settled by reading. [`title-field-v1`](../../title-field-v1.md): `title(f) = w · BM25_title(f, Q) · coverage(f)`, where coverage is the share of the question's words found in the title. That is a product over the whole question. The draft's form is a sum of one part per word group.
Take two words worth A and B: a title with one word gives wA/2 or wB/2, a title with both gives w(A+B). No fixed weights give all three. `title_field.zig` line 648 computes exactly this.
And the rule matters: without coverage "J2's control row `c02` loses rank 1". The folding groups are closer: `fold-groups-v1` already takes the best member and "never the sum".

**Correction.** Say: "The present title rule does **not** fit. Phase 3 therefore either adds a title part with coverage to the plan's scoring (count of matched groups, one division, still no logarithm), or replaces the rule." Then VQ-02 becomes "which of the two". The first option looks cheap and keeps today's quality; that is my reading, not measured.

### 5. A point of the brief is shrunk and not listed: hundreds or thousands of *devices*, asked in parallel

**Brief.** Point 4: "a search runs across hundreds and thousands of devices in parallel".
**Draft.** [Architecture 6](../architecture.md#6-three-sizes-of-network) offers a fleet (one owner's servers, always on), a circle ("Tens") and an open federation. No kind of network holds **a thousand people's or shops' devices under one authority**: a company's laptops, a chain's tills, a school's tablets. VQ-01a speaks only of millions.

**The arithmetic is right, but proves less than it is used for.** It assumes that *every* one of a million devices sends *every* question to all. The draft's own table shows one wide question is affordable for the asker: a million leaves, three or four levels, about 1 MB.
What is scarce is the devices' time. If each gives 1 % of one core and a search takes 10 ms (my assumptions), the network can answer 86,400 all-device questions a day, about one a second, **whatever its size** (*arithmetic*). So "route first" is right as the rule for ordinary questions. "One question does not go to millions" is too strong.
For rare, patient questions (an LLM gathering evidence, an audit) a wide question is possible and may be what the maintainer wants.

**Correction.** Add a fourth size, **managed devices** (hundreds to many thousands, one authority, partly asleep), with its phase. Add a named mode, **wide question**: patient, needs its own right, limited by a budget for the whole realm, counted in coverage. Change "does not go to millions" to "does not by default; a wide question may, at a stated rate". List both in VQ-01.

### 6. Safe skipping does little for language-model questions, and cannot be used for vectors

**Draft.** DS 11 skips "if a *required* word is certainly absent". The worked example skips 340 of 400 partitions, by price and stock. The large network rests on this (F-47).

**Found.** A question in plain language has few required words or none. Then a partition may be skipped only if it holds **none** of the words. For vectors nothing in DS 11 allows a safe skip at all: any partition may hold the nearest passage, and `missing_could_change_answer` has no useful bound.
Yet [use cases](../use-cases.md#1-the-needs-side-by-side) mark meaning **A** for LLM applications. So for one of the two first uses, routing is either a stated loss or every partition is asked. The draft never says this.
Also: VQ-03, "the main risk", waits for phase 7. It needs no network. It is a count over one cut collection.

**Correction.** Add to DS 11: "Questions with no required word, and all vector lists, cannot be skipped safely except by filters. For them the router picks (`not_asked`, a stated loss) or asks everyone." Move VQ-03 to **phase 0**, with real questions of both kinds.

### 7. Copying traffic leaves out merged segments

**Draft.** WS 9: 200 GB a day in total, 400 MB per helper. WS 4: a byte is rewritten "some 3 to 5 times", and copies "fetch the new segments". WS 1: copies "never index again".

**Found.** The table counts each change once. By the draft's own steps a merged segment is a new segment, and copies fetch it too. With 3 to 5 rewrites the traffic is about 4 to 6 times larger: 0.8 to 1.2 TB a day, 1.6 to 2.4 GB per helper (*arithmetic*). For a phone that is 0.8 to 1.2 MB a day: still small, but the table is wrong.

**Correction.** Either state the larger figure, or let a copy merge for itself by a fixed rule that gives the same bytes. The second must be written into the segment format.

### 8. "About 96 bytes" per result does not match the specification's own result

**Draft.** DS 2, 5 and 6 use 96 bytes. All widths and level counts follow from it.

**Found.** [Specification 6](../specification-outline.md#6-the-answer) puts in each hit: key, partition, owner (a public key), server, term, sequence, score, order values, group, hash, signature. And VD-19 makes the first encoding JSON.
I wrote one such hit with 32-byte identities and a 64-byte Ed25519 signature: **403 bytes in compact JSON, 302 without the signature, about 208 in a plain binary form.** At width 100 and k = 100 the asker receives about 4 MB, not 1, and per channel.

**Correction.** Redo the table with 96, 200 and 400 bytes. Or send identities once per list and refer to them by number, and say so.

### 9. The write-path recommendation is right for the network, but its ground is not today's phone

**Draft.** VD-08 and WS 4: 166.9 MB per small change; "on a phone with 100,000 files is 1.7 GB an hour".

**Found.** The 166.9 MB is correct and still true at 0.13.22 for a **change** ([README](../../../README.md), "What an update costs"). But:

- It comes from 100,000 invented files, all read, with a term-heavy vocabulary. [Next](../../journey/03-next.md) says such bases "are not a library's".
- The phone this project measures has about **1,700 read files and 60,000 to 80,000 waiting entries**. There an update writes **24.4 MB, 79 % of it the waiting list**, held twice ([S6-T58](../../tasks/S6-T58.md), candidate 4). Small segments for documents alone do not cure that.
- On that phone, updates were **3.2 % of the round**, and the ruling is: "What the phone's figures do point at is memory" (S6-T58, rulings 11 and 12).
- The repository decided against segments for its present size: "Merging exists to avoid exactly that rewrite at sizes we do not have" ([Luxir learnings](../../research/2026-10-luxir-learnings.md), section 5). The draft does not mention it. INV-09 makes that relevant.
- The growth from 17.8 to 196.2 MB is ten generations **kept**. `searchd apply` takes no retention option; library callers can set `keep_generations`. It is not a cost of whole generations as such.
- An update that changes nothing writes nothing since 0.13.16 ([S6-T56](../../tasks/S6-T56.md)). The draft does not say so.

**What the rewrite puts at risk, unsaid in the draft:** a crash-safe publish built over many tasks; "an update equals a fresh build byte for byte", today's strongest test; one dictionary per index, on which folding, spelling and the title field rest; the memory and open times won in S6-T34 to S6-T64, since several segments mean several dictionaries.

**Correction.** Keep the recommendation, but give its true ground: copying, and large read sets. Quote S6-T58 beside the 166.9 MB. Name the earlier decision and why it changes. Add to phase 4 a measure on the **phone-shaped** base, for bytes, memory and open time. Put "the waiting list once" as a smaller first step.

### 10. "Same question, same data, same answer" needs "same plan"

**Draft.** [README](../README.md#principles-that-are-not-traded-away) principle 2: "Same question, same data, same answer, on any machine, setting or tree". DS 21 repeats it.

**Found.** DS 3 lets each asker use cached counts of different ages, and specification 5 says "Two planners may weigh differently". Two devices asking the same words can then get different orders. Only the **plan** fixes the answer.

**Correction.** "Same **plan**, same data, same answer." Add: "The same question may get a slightly different plan from another asker; the answer names the plan and its counts."

### 11. The score check on a lying leaf cannot be done as described

**Draft.** DS 17: "**The asker can check it.** The plan has all weights, so score = function of the passage." F-22 leans on it.
**Found.** The score also needs the length and every other scored field. The answer in specification 6 carries neither length nor word counts. An owner may refuse text (DS 16.4), and then nothing can be checked. The leaf also supplies the passage, so it can invent a matching one. Today's title part belongs to the *file*, not the passage.
**Correction.** Add length and counts per field to the hit or to `fetch`. Write: "The asker can check that score and shown text agree. It cannot check that the text is real, nor a hit without text. Those are marked unchecked."

### 12. Several statements about prior work are wrong, too strong, or miss the closest systems

- **"Taken, and turned round" (research 6)** presents weights sent with the question as this draft's step. It is established practice. Vespa: "significance values can be specified in YQL directly and used instead of computed IDF values", and it has global models shared by all nodes
  ([significance](https://docs.vespa.ai/en/ranking/significance.html)). Solr's `LRUStatsCache` "uses a least-recently-used cache to hold global stats, which are shared between requests"
  ([distributed requests](https://solr.apache.org/guide/solr/latest/deployment-guide/solrcloud-distributed-requests.html)). Lucene documents the hook ([IndexSearcher](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/IndexSearcher.html)). **This makes VD-03 stronger.** Cite them. What is new here is only sending *everything* (variants, averages) and asking for equal bits.
- **Li and others 2003 (research 7)** is quoted for "an order of magnitude over the budget". The paper ends: "A combination of optimizations and compromises will bring us within feasibility range for P2P Web search." Leaving that out turns a hopeful paper into a failure.
- **FeB4RAG (research 6)** does not show "plain round-robin merging far from the best". It compares asking all 16 engines and taking turns with an ideal that knows the relevance judgements. That says little about merging alone.
- **SQLite FTS5 (research 1)**: 743 to 134 MiB is not the price of positions. Without token positions (`detail=column`) it is **340**; 134 is `detail=none`, which drops columns too ([FTS5](https://sqlite.org/fts5.html)).
- **MaxScore (research 1)**: 11 % and 6 % come from a later change in Lucene 9.9, not from the move of July 2022.
- **LWN (research 3)**: "newer chips are reported milder" is a reader's comment under the article.

### 13. The coverage sum leaves out some of the draft's own cases

DS 8: "known = answered + skipped + late + unreachable + refused + mismatch". DS 11 adds `not_asked`, WS 6 adds `too_old`, DS 16 adds `undisclosed`. None is in the sum, so a routed answer would break the check that catches F-13.
**Correction.** Add `not_asked` and `too_old` to the sum and the example. State that undisclosed parts are outside "known".

### 14. One partition must have exactly one path in the tree, and the draft does not say so

DS 12 says that one answer per partition is taken. But once two branches have merged and cut to k, a stale copy's hits cannot be taken out again: the results they pushed away are gone. The rule holds only if both copies answer the **same parent**. A stale map can put one partition under two mergers. Nothing limits depth or stops a circle of mergers handing work to each other.
**Correction.** Add to DS 5: "The parent names the partitions each child must cover. The sets do not overlap. A child never widens its set. The plan carries a depth limit. Copies of one partition are only ever asked by the same parent." Test it in S4.

### 15. "Same files on disk" contradicts "when segments are merged"

HA 1 promises the "same files on disk" with adaptation on or off, and its gate compares all output files byte by byte. The table below it lets adaptation decide "when segments are merged". Different merge times give different files.
**Correction.** "Same answers. Same files for a full build; after updates, the same content but not the same segments."

### 16. An iPhone on power still cannot be relied on to answer others

DS 19: a phone can answer its circle "while its app is open, or on power and Wi-Fi if the owner agreed". For Android, Doze and standby do end on power ([Android](https://developer.android.com/training/monitoring-device-state/doze-standby)). Apple says that in a suspended app "no code within the app's process executes", and gives no exception for power
([TN2277](https://developer.apple.com/library/prerelease/mac/technotes/tn2277/_index.html)). Worse for a merger: "the kernel will accept the connection but your app won't communicate over it". The sleeping phone looks alive.
**Correction.** Split the row by system: iOS while open; Android also on power. Add the false sign of life to the register.

### 17. Order and measures in the roadmap

- **Vectors.** Phase 1 (LLM) has none; they come in phase 2 (commerce). The use-case table says **A** for LLM and **B** for commerce. Move CAP-21 to phase 1, or explain.
- **Formats.** Phase 2 adds values and upper bounds to the index; phase 4 has "one format step". That is two steps, each a rebuild or a second reader on every phone (F-56). Design the segment format once, before phase 2.
- **No quality gate in "gates in every phase".** They name size, open time, memory and first question. The repository has a gate, `j2_gate.py` over 290 questions. Add it, above all for phase 3, which changes scoring.
- **Small sets.** A change that finds the facts in only 78 % of such cases still passes 12 of 12 one time in twenty (*arithmetic*). The draft says a larger set is made first. Add the number of cases, a paired comparison per question, and what "more than its noise" means.
- **x86-64.** "This machine has nothing to run it with" is true, but the repository's checks already run on x86-64 Linux, and there "x86_64 equals the macOS arm64 baseline on every cell" for ranks ([evaluation](../../evaluation.md)). Scores are not compared. The digest of phase 0 can run there now.

### 18. Smaller faults

- [Gap 2](../gap-and-roadmap.md#2-part-by-part), "1.47 GB at the highest point": measured on 7 Dec at `c1ef0eb4`. [S6-T36](../../tasks/S6-T36.md) (1,122 to 599 MiB at 24,000 files), S6-T49 and S6-T51 came later. No newer figure exists at 100,000. Mark it out of date.
- Same table: "92.3 MiB at 80,000 waiting files" needs "with 1,700 read files and 48-byte paths". At 240-byte paths it is 152.
- S8-T1's Report and [Zig 4](../zig-feasibility.md#4-the-same-score-on-every-machine) name only `scoring.zig` for `@log`. `title_field.zig` (line 728) and `profile.zig` (line 2742) use it too.
- F-64 says a synced folder is detected by "Refusal … Rule exists now". I found a rule for the host, and no code in `zig/src` that detects such a folder.
- Architecture 8 makes signatures optional inside a trusted realm; DS 16 says "Every message is signed". F-29 and the row on altering mergers (DS 17) need them. Choose one.
- WS 3: "The device owns them for good", then "the owner is a person's choice". Say how a lost phone's partition gets a new owner in a circle.
- HA does not mention graphics or neural processors. The brief says "the processor's architecture and features". One sentence on why they are left out would do.
- Zig 3: "four times gives none" did not repeat. Width 64 was the fastest here (206 against 229 µs for width 32). The lesson, measure, stands; the sentence does not.
- Governance 8 asks for "one page" per phase; 7 leaves the sharing of the *draft* open. Who may show it, and when?

## 3. The outside claims

58 checked: **50 confirmed, 1 wrong, 5 overstated, 2 confirmed only in part.** None of these stayed closed (one needed a second copy). Seven papers were read as text from the PDF. Web pages went through a tool that summarises, as the author's did; quotes are as that tool gave them.

| # | Claim (section of research) | Result | What settles it |
| --- | --- | --- | --- |
| 1 | Refresh every second, only if searched in 30 s (1) | Confirmed | [Elastic](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search): "one search request or more in the last 30 seconds" |
| 2 | Tantivy: distributed search not a goal (1) | Confirmed | [Tantivy](https://github.com/quickwit-oss/tantivy): "out of the scope" |
| 3 | FTS5 without positions: 743 to 134 MiB (1) | **Wrong** | [FTS5](https://sqlite.org/fts5.html): 340 with `detail=column`; 134 drops columns too. "Four at a time" is right |
| 4 | Block-max: 3 to 7 times, count a lower bound (1) | Confirmed | [Elastic](https://www.elastic.co/blog/faster-retrieval-of-top-hits-in-elasticsearch-with-block-max-wand): "between 3x and 7x faster" |
| 5 | MaxScore July 2022; 11 % and 6 % (1) | **Overstated** | [Elastic](https://www.elastic.co/search-labs/blog/more-skipping-with-bm-maxscore): the gains are of a change in 9.9 |
| 6 | One-bit codes, about 95 % less memory (2) | Confirmed | [Elastic](https://www.elastic.co/search-labs/blog/better-binary-quantization-lucene-elasticsearch): "~95% memory reduction" |
| 7 | DiskANN: a billion points, 64 GB, SSD (2) | Confirmed | [Abstract](https://papers.nips.cc/paper/2019/hash/09853c7fb1d3f8ee67a61b6bf4a7f8e6-Abstract.html): "just 64GB RAM" |
| 8 | ColBERTv2: 6 to 10 times (2) | Confirmed | [Abstract](https://arxiv.org/abs/2112.01488) |
| 9 | ACORN walks matching nodes, widens neighbours (2) | Confirmed | [Paper](https://arxiv.org/html/2403.04871v1): "subgraph … induced by the set of nodes that pass" |
| 10 | Tuned sum better than RRF, few examples (2) | Confirmed | [Abstract](https://arxiv.org/abs/2210.11934): "sample efficient" |
| 11 | BM25 a robust baseline, rerankers costly (2) | Confirmed | [BEIR](https://arxiv.org/abs/2104.08663) |
| 12 | simdjson: all versions, first use, override (3) | Confirmed | [simdjson](https://github.com/simdjson/simdjson/blob/master/doc/implementation-selection.md) |
| 13 | Android: `getauxval`, sometimes wrong (3) | Confirmed | [NDK](https://developer.android.com/ndk/guides/cpu-features): "sometimes devices are mistaken" |
| 14 | Wide instructions slow the rest (3) | Confirmed | [Cloudflare](https://blog.cloudflare.com/on-the-dangers-of-intels-frequency-scaling/): "drops by more than 7%" |
| 15 | Newer chips milder (3) | **Overstated** | [LWN](https://lwn.net/Articles/910025): a reader's comment |
| 16 | 63 %; almost one in five (4) | Confirmed | [Tail at Scale](https://www.barroso.org/publications/TheTailAtScale.pdf), text read |
| 17 | Hedge after 10 ms: 1,800 to 74 ms, 2 % (4) | Confirmed | Same: "while sending just 2% more requests" |
| 18 | Canary; "good enough" (4) | Confirmed | Same: "first to one or two leaf servers" |
| 19 | Dremel: 2,900 leaves, levels, 1.1 million groups, 98 % (4) | Confirmed | [Paper](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/36632.pdf): at 2 levels Q3 "is off the chart". Its "levels" include root and leaves |
| 20 | Elasticsearch drops shards that cannot match (4) | Confirmed | [Elastic staff](https://discuss.elastic.co/t/are-shards-skipped-when-a-range-query-does-not-create-hits/120239): "can match search phase" |
| 21 | Quickwit: time, tags under 1,000, rendezvous (4, 8) | Confirmed | [Quickwit](https://quickwit.io/docs/overview/concepts/querying) |
| 22 | Elastic merges per machine first (4) | Confirmed | [Elastic](https://www.elastic.co/search-labs/blog/elasticsearch-batched-query-phase): released in 9.5.0 |
| 23 | Vespa's coverage with reasons (4) | Confirmed | [Vespa](https://docs.vespa.ai/en/graceful-degradation.html) |
| 24 | Per cluster: successful, partial, skipped, failed (4) | Confirmed | [Elastic](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-cross-cluster-search.html). There "skipped" means *failed but optional*, not the draft's "cannot match" |
| 25 | Vespa `dispatch.topKProbability` (5) | Confirmed | [Vespa](https://docs.vespa.ai/en/reference/api/query.html), same words |
| 26 | TPUT, three rounds (5) | Confirmed | [Abstract](https://crypto.stanford.edu/~cao/topk.html): "three round-trips" |
| 27 | 1.5 k + 10 and an error bound (5) | Confirmed | [Elastic](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html): "`size * 1.5 + 10`" |
| 28 | 1.0 and 0.3; count round usually unnecessary (6) | Confirmed | [Elastic](https://www.elastic.co/blog/understanding-query-then-fetch-vs-dfs-query-then-fetch): "in most cases, it is totally unnecessary" |
| 29 | Weights with the question, "turned round" (6) | **Overstated** as new | Vespa, Solr and Lucene pages in finding 12 |
| 30 | Without overlap, votes become taking turns; one central index usually better (6) | **In part** | [Survey](https://khoury.northeastern.edu/%68ome/vip/teach/IRcourse/IR_surveys/FnTIR_2011.pdf): "degrade to a simple round-robin approach". "Usually better" I did not find by search; it also reports cases where separate topical collections win |
| 31 | FeB4RAG: round-robin far from the best (6) | **Overstated** | [Paper](https://arxiv.org/html/2402.11891): the "best" uses relevance judgements |
| 32 | P2P web search an order of magnitude over budget (7) | **Overstated** by omission | [Li and others](https://vm-web.pdos.csail.mit.edu/papers/p2psearch:iptps03.pdf), last sentence, in finding 12 |
| 33 | Gnutella: 70 % share nothing, 1 % give half (7) | Confirmed | [First Monday](https://firstmonday.org/ojs/index.php/fm/article/view/792) |
| 34 | KaZaA: over half of copies fake (7) | Confirmed | [Paper](https://cse.engineering.nyu.edu/~ross/papers/pollution.pdf): "more than 50% of the copies of many popular recent songs" |
| 35 | Many identities without an authority (7) | Confirmed | [Douceur](https://www.microsoft.com/en-us/research/publication/the-sybil-attack/): "always possible except under extreme and unrealistic assumptions" |
| 36 | Five texts, 90 % (7) | Confirmed | [PoisonedRAG](https://www.usenix.org/conference/usenixsecurity25/presentation/zou-poisonedrag) |
| 37 | Tiptoe: 145 core-seconds, 56.9 MiB, place 7.7 against 2.3 (7) | Confirmed | [Paper](https://networks.cs.northwestern.edu/CS497-s25/papers/sosp23-tiptoe.pdf); the draft's link refused the tool. It leaves out that tf-idf scores 6.7, close to Tiptoe |
| 38 | AT Protocol: servers, not devices (7) | Confirmed | [Overview](https://atproto.com/guides/overview): "as opposed to a peer-to-peer model between end devices" |
| 39 | SWIM: load per member does not grow (8) | Confirmed | [Paper](https://www.cs.cornell.edu/projects/Quicksilver/public_pdfs/SWIM.pdf): "independent of the group size" |
| 40 | Vespa ideal state (8) | Confirmed | [Vespa](https://docs.vespa.ai/en/content/idealstate.html) |
| 41 | Typesense: no quorum, no reads (9) | Confirmed | [Typesense](https://typesense.org/docs/guide/high-availability.html): "stops accepting writes and reads" |
| 42 | Quickwit: stateless searchers, immutable files (9) | **In part** | [Quickwit](https://quickwit.io/docs/overview/architecture): stateless, yes; "immutable" is not on that page |
| 43 | Local-first: history grows, peers unreliable (9) | Confirmed | [Ink & Switch](https://www.inkandswitch.com/essay/local-first/) |
| 44 | Direct connection "over 90 %" (9) | Confirmed | [Tailscale](https://tailscale.com/blog/how-nat-traversal-works), an estimate, as the draft says |
| 45 | Three attempts, 10 %, four classes (10) | Confirmed | [SRE book](https://sre.google/sre-book/handling-overload/) |
| 46 | 64 attempts, queues at half the threads (10) | Confirmed | [SRE book](https://sre.google/sre-book/addressing-cascading-failures/): "4^3" |
| 47 | Doze; about once a day (11) | Confirmed | [Android](https://developer.android.com/training/monitoring-device-state/doze-standby) |
| 48 | Suspended iOS app runs no code (11) | Confirmed | [TN2277](https://developer.apple.com/library/prerelease/mac/technotes/tn2277/_index.html), and see finding 16 |
| 49 | 5.7 to 2.9 to 1.9 %; 200,000 tokens (12) | Confirmed | [Anthropic](https://www.anthropic.com/engineering/contextual-retrieval) |
| 50 | Half without full citation support (12) | Confirmed | [ALCE](https://arxiv.org/abs/2305.14627) |
| 51 | TREC 2024: nuggets, 21 topics (12) | Confirmed | [Abstract](https://arxiv.org/abs/2411.09607) |
| 52 | MCP of 28 July 2026: consent, untrusted descriptions (12) | Confirmed | [MCP](https://modelcontextprotocol.io/specification/latest) |
| 53 | Algolia's order of criteria (13) | Confirmed | [Algolia](https://www.algolia.com/doc/guides/managing-results/relevance-overview/in-depth/ranking-criteria); and see finding 3 |
| 54 | Meilisearch: origin per hit, facets inexact (13) | Confirmed | [Meilisearch](https://www.meilisearch.com/docs/learn/multi_search/performing_federated_search): "cannot guarantee exact counts" |
| 55 | Shopping Queries: size and languages (13) | Confirmed | [Abstract](https://arxiv.org/abs/2206.06588) |
| 56 | JioSaavn: true name above sound (14) | Confirmed | [Blog](https://www.jiosaavn.com/corporate/blog/2018/04/27/f-phonetics-at-saavn-wan/), at a new address |
| 57 | Rule 17a-4's audit trail (14) | Confirmed | [SEC](https://sec.gov/investment/amendments-electronic-recordkeeping-requirements-broker-dealers) |
| 58 | Zig 0.16.0 notes: loop vectorising off, `Evented` experimental, "participating" (Zig 3, 5, 8) | Confirmed | [Notes](https://ziglang.org/download/0.16.0/release-notes.html). The [proposal](https://github.com/ziglang/zig/issues/1018) for function versions is now marked accepted, still open |

## 4. The Zig checks

Own copies, own cache, Zig 0.16.0, the same Mac model as the author's, busy (load 5.8 to 9.4). **Every equal and unequal output agrees.**

| Check | Mine | Agrees |
| --- | --- | --- |
| Merge trees | "sending k, 0 wrong; sending k/2, 28 wrong"; with a cap 0 and 29 | Yes |
| Logarithm | Debug `96492feb…`; ReleaseSafe, Fast, Small `e0b81545…`; ratios and rest equal in all four | Yes |
| WebAssembly in the system's JavaScript | `96492feb…`, `8e740f36…`, `e4be6377…`, `949c4ce8…` | Yes |
| Against the third logarithm | 7,250 and 39 of 100,000 | Yes |
| Deadline, two silent leaves | "answered in 204 ms; missing: leaf-2 leaf-5" | Yes |
| Kernel chosen at run time | Equal totals; 315 against 147 µs, 2.1 times | Yes |
| Processor name | "running on apple_m1", system says M5 Pro and I8MM 1 | Yes |
| `connect` with a time limit | Same panic, `Threaded.zig:12077` | Yes |
| Seven targets | All compile; 147,040, 150,984 and 46,072 bytes | Yes |
| `Evented` without networking; TLS client only | Source read: `netConnectIpUnavailable` in `Uring.zig` and `Dispatch.zig`; only `Client.zig` | Yes |
| Widths | Equal counts; width 64 fastest here | Counts yes, one conclusion no (18) |

**Is the logarithm the cause? Yes.** `nm` shows `_logf` as an outside symbol in the three release builds. The other parts of the formula are equal. The largest difference from the third logarithm is one unit in the last place.
**Does scoring depend on it?** Yes, through `scoring.zig` line 30. It was shown on a copy of the formula, not on the engine's own answers. The shipped macOS library holds its own `logf` (`t _logf`); the Android one is stripped and shows nothing.

**Two conclusions to weaken.** The merge test gives a document one score wherever it lives, so it does not cover copies of different age (finding 14). The "silent" leaves were tasks in the asker's own process on the loopback; a dead or sleeping machine was not tested.

**"The same answer to the last bit" is achievable** for scores by this design: four operations, a fixed order, no fusing. Three rules are missing from the text: how whole numbers above 2^24 become 32-bit floats; that skipping must round its upper bounds **up**, or a true result is lost; and that when skipping reads words in another order, the final sum is still taken in the plan's order.

## 5. The brief's ten points

| # | Point | Mark | Why |
| --- | --- | --- | --- |
| 1 | Knows its machine; can be switched off | Good | Switch, report and proof are clear. No word on graphics or neural processors; one contradiction (15) |
| 2 | Usable by many applications | Good | |
| 3 | Independent instances as one | Good | |
| 4 | Small phone to thousands of devices in parallel, with origin | **Shrunk** | Origin is excellent. Thousands of *servers*, yes; thousands of *devices*, no place (5). Partly listed |
| 5 | Everything that can go wrong; the network merges in levels | Good, with holes | The level rule is right for one cap (1, 14); more failures in section 6 |
| 6 | Millions write and search at once | Fair | Writing yes. Searching "at once" depends on routing that is unproved (6). Copying cost too low (7) |
| 7 | Research first; Zig; a general specification | Good | Closest prior work missed (12) |
| 8 | In git, open to others | Good | Governance usable (section 8) |
| 9 | Most relevant, complete; commerce and LLM first | Fair | The shop's figure is without effect (3); vectors late for LLM (17); measures lack size and test |
| 10 | Rewrite if needed | Good | Right scope, incomplete ground (9) |

**Is the draft's list of departures fair?** Honest but not complete. Missing: managed devices and wide questions (5); vectors and plain-language questions cannot be skipped safely (6); "the network decides" excludes phones as mergers by default; banking set aside until after phase 7 is a decision (VD-20) and should also stand in VQ-01.

**Too bold:** exact with caps and paging (1); iPhones on power (16); checking a leaf's score (11). **Too timid:** wide questions (5); routing measured only in phase 7 (6).

## 6. The failure register

I asked of each of the 69 rows whether the limit named would hold, taking it as built as described.

| Verdict | Rows |
| --- | --- |
| **Would not hold as written** | **F-05** and **F-19** (caps, finding 1). **F-08**: echoing the plan's hash does not show that a leaf ran that plan; only the recomputed score or S3 does. **F-22** (11). **F-32** (2). **F-34**: a signed right that travels can be used again by a merger; see F-72. **F-52**: a higher term does not settle two copies with the *same* term; see F-70. **F-64**: no detection found |
| **Holds only with an option on, or a second copy** | F-25, F-29 (signatures optional); F-39, F-41, F-45 (a personal partition often has one copy, so no hedge) |
| **Holds only if the reporter is honest** | F-13, F-17, F-21, F-27, F-37: a merger can report "late" for what it dropped, a copy can confirm an erasure it did not do |
| **Open, and the draft says so** | F-01, F-12, F-15, F-16, F-18, F-20, F-23, F-24, F-26, F-28, F-31, F-33, F-35, F-36, F-38, F-42, F-44, F-47, F-49, F-51, F-54, F-55, F-56, F-58, F-62, F-63, F-65, F-67, F-68, F-69 |
| **I see no reason it would fail** | F-02 (with the three rules in section 4), F-03, F-04, F-06, F-07, F-09, F-10, F-11, F-14, F-30, F-40, F-43, F-46, F-48, F-50, F-53, F-57, F-59, F-60, F-61, F-66 |

**Failures it does not list** (numbers proposed):

| Id | What goes wrong | What might limit it |
| --- | --- | --- |
| F-70 | A device is restored from a backup, or its data moved to a new phone while the old one lives. Two instances have the same key, term and sequence numbers, with different content | A new instance id at every restore; the term rises; two hashes for one sequence raise an alarm |
| F-71 | A merger **sees** results it has no right to: keys, places, facet values. DS 16 says it cannot be trusted to hide them, not that it should not get them | Mergers only with the asker's rights, or sealed fields; else say it plainly beside "whoever is asked sees the question" |
| F-72 | A merger or leaf replays the asker's signed right for its own question | Bind the right to plan hash, audience and a short life |
| F-73 | A member publishes **false counts**: a word gets weight near zero, or far too much, for everyone | Bounds per partition; sums signed by source; compare with counts seen in answers |
| F-74 | A member's card claims to hold **every** word, so it is sent every question and can listen | Compare claims with answers; a limit on routed questions per member |
| F-75 | A helper is broken into or fails. In WS 9 it serves 1,000 devices | Fewer devices per helper, encryption at rest, two helpers under different owners |
| F-76 | The realm's authority key is lost or stolen | Several key holders; a written way to replace it |
| F-77 | Stale maps make mergers hand work round in a circle, or two branches cover one partition | Finding 14 |
| F-78 | A sleeping iPhone's system accepts the connection and nothing follows | A short application-level sign of life, not "connected" |
| F-79 | Members use different vector models, or a model changes and devices move over weeks | Lists only within one model; coverage per channel; two models during a change |
| F-80 | An upper bound rounded down hides a true result | Round bounds up; test with and without skipping |
| F-81 | Facets count a document twice when it lives in two partitions, and count variants while the page shows groups. DS 14 calls the total "exact" | Count by key or mark as inexact; say what is counted |
| F-82 | One small question to many leaves is a lever for an attack | A cost charged to the asker for the whole tree, before it is sent |
| F-83 | A device is taken; the index on it holds the text of everything | Encryption at rest, or the rule that the host's file protection is needed. The vision names neither |

## 7. Use cases: what a real system needs and the draft lacks

- **Commerce.** Several choices within one facet, where a facet's counts ignore its own filter (every shop has it); category trees; price and stock per store or customer; nearest store; units and currencies; a full reload beside the live index, then a switch; a record of searches with no result; a way to compare two rankings on live traffic. Only "no result" appears, as a measure.
- **LLM applications.** Questions that need a **count or a list** ("how many contracts end in May") and not passages; tables; text out of PDF and office files (the host's work, but say so); separate customers in one service; a token count beside bytes, as models differ.
- **Music.** Rights by country as a filter; queue-speed suggestions; the words of the interface mixed with the name ("play …").
- **Banking.** Encryption at rest; a second person's approval for wide searches; the time a record *was valid*, not only its version.
- **Personal.** Mail threads, attachments and chat as records; what happens to the index when an app is deleted.
- **General.** Feeding from a site map or a database; synonyms and stop words by the operator.

**Would the measures catch a regression?** For merging, yes: equality with one index is exact. For relevance, only a large one: 95 graded questions, 38 and 12 cases. Recall@100 against one combined index says nothing about whether that index is any good.

## 8. Governance, as tried here

**Usable:** the table of what each kind of claim must have, the list of good first checks (this reading did three of them), and the wish to see "doing nothing" reported.
**Not usable, or missing:**

- It asks for an *issue* per dispute. Sixty claims and eighteen findings do not fit that. Allow **one review file** with numbered findings, and say where it lives (`docs/vision/reviews/`).
- It does not say how a **[search]** mark becomes **[read]**, or who may change it. Proposed: a reader's table such as section 3; the author updates the mark and names the review.
- "Open at least three sources" is far too few here. Of the 58 I opened, eight need a changed sentence.
- It does not say which sources matter most. A list "the design leans on these" would help.
- It does not say what to do when reader and author are the same model.

## 9. What I did not check

- The [search] sources not in section 3: HLC, Summary Cache, the super-peer paper, the RRF paper, the Amazon music papers, the 2012 radio study, WWDC 2018, MobileRAG, EdgeRAG. Nor SPLADE, HNSW, Lifeguard, Lost in the middle, Xapian, GDPR.
- Apple's page on background processing opened with only its title. That power gives no reliable serving on iOS rests on TN2277, which is old.
- Nothing was run on x86-64, a phone or a simulator, and nothing on the engine itself. No suite was run.
- The engine's code was searched and read in parts, not in full. "Not found" means by search.
- Whether the draft's plain words are understood by the people it will be shown to.
