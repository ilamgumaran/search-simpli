# Research: what others do for each hard part

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build.

Every source below was looked at on **23 December 2026**. Four marks are used:

- **[checked]**: an [independent reader](reviews/2026-12-23-independent-reading.md) opened the source too and compared the statement. Where
  it was wrong or too strong, the text below is the corrected one. The review's table has one row for each.
- **[read]**: the page or paper itself was opened, and the statement comes from it. Web pages were read through a tool that
  answers questions about a page, so wording may be the tool's; for arXiv links the abstract was read, not the whole paper. Six
  papers were read as full text or in long extracts: Dean and Barroso, Dean's 2009 talk, Dremel, SWIM, Li and others, Shokouhi and Si.
- **[search]**: the statement comes from a search engine's summary of the page. Good enough to point at
  the source, not good enough to decide on. Open the page before relying on it.
- **[not verified]**: believed, not confirmed.

Figures are the sources' own, on the sources' own machines. A vendor's figure about its own product is
called one. Nothing here was measured by this project unless a file of this repository is named.

## 1. One node: the index and the ranking

**What exists.** The Lucene family writes small immutable segments and merges them later. Elasticsearch makes
new writes visible by a refresh, by default every second, and only on indexes searched in the last 30 seconds
([near-real-time search](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) [checked]).
[Tantivy](https://github.com/quickwit-oss/tantivy) [checked] has the same shape in Rust: BM25, packed integer
lists, facets, ranges; it says distributed search is not its goal.
[SQLite FTS5](https://sqlite.org/fts5.html) [checked] keeps segment b-trees inside one database file and merges
four at a time by default. In its example, leaving out the place of a word inside a column takes the index from 743 MiB to 340; leaving
out the column as well, to 134.
[Typesense](https://typesense.org/docs/guide/high-availability.html) [checked] and Meilisearch serve typo-tolerant search from
one node's memory or memory-mapped files.

**Skipping work.** WAND, MaxScore and their block-max forms skip a document when an upper bound on its score
cannot reach the k-th best so far. Lucene moved its top-level "or" queries to block-max MaxScore in July 2022. A later
change to it, in version 9.9, gave 11 % and 6 % on two query classes
([Elastic](https://www.elastic.co/search-labs/blog/more-skipping-with-bm-maxscore) [checked]).
The first step to block-max gave 3 to 7 times on single terms, and turned the total hit count into a lower
bound ([Elastic](https://www.elastic.co/blog/faster-retrieval-of-top-hits-in-elasticsearch-with-block-max-wand) [checked]).

**Taken.** Immutable segments with later merges, as the form to design for. They are built only when copies or a real
large library need them ([VD-08](decisions.md#vd-08-rewrite-the-way-we-write-to-disk)). Upper bounds stored beside the lists, because they serve three uses: skipping
inside a node, skipping a whole node, and proving that a missing node could not have changed the answer.

**Avoided.** A count of all matches as a default promise. It forbids skipping, and over a network it cannot
be true. Counts say whether they are exact.

## 2. Meaning as well as words

**What exists.** Graphs ([HNSW](https://arxiv.org/abs/1603.09320) [read]) hold vectors and links in memory.
[DiskANN](https://papers.nips.cc/paper/2019/hash/09853c7fb1d3f8ee67a61b6bf4a7f8e6-Abstract.html) [checked]
serves a billion points from one machine with 64 GB of memory and an SSD. Quantisation shrinks vectors: Elastic
reports about 95 % less memory with one-bit codes and a second scoring pass
([BBQ](https://www.elastic.co/search-labs/blog/better-binary-quantization-lucene-elasticsearch) [checked], a vendor's figure).
Learned sparse models ([SPLADE](https://arxiv.org/abs/2107.05720) [read]) put meaning into an inverted index.
Late interaction ([ColBERTv2](https://arxiv.org/abs/2112.01488) [checked]) keeps one vector per token and
compresses them 6 to 10 times.

**Filters hurt graphs.** A graph built without knowing the filter loses recall or time when the filter is
narrow; [ACORN](https://arxiv.org/html/2403.04871v1) [checked] walks only matching nodes and widens the
neighbourhood. When few items pass the filter, an exact scan of those few is both right and fast.

**Joining the two lists.** Reciprocal rank fusion uses ranks only
([Cormack and others](https://research.google/pubs/pub36196/) [search]). A later study found a tuned weighted
sum of scores better than RRF, RRF sensitive to its constant, and only a few examples needed to tune
([Bruch and others](https://arxiv.org/abs/2210.11934) [checked]). In this repository equal-weight RRF lost to the vector list alone
on a small authored set (0.85 against 0.90, [`docs/evaluation.md`](../evaluation.md)) and on a WANDS diagnostic
(nDCG@10 0.4287 against 0.4550, [`docs/relevance-benchmark.md`](../relevance-benchmark.md)).

**No family wins everywhere.** [BEIR](https://arxiv.org/abs/2104.08663) [checked] finds BM25 a robust baseline
across domains; rerankers do best at a high cost.

**On a phone.** 100,000 vectors of 384 dimensions are 154 MB as 32-bit floats, 38 MB as bytes, 4.8 MB as bits
(arithmetic). [MobileRAG](https://arxiv.org/html/2507.01079v1) and
[EdgeRAG](https://arxiv.org/html/2412.21023v2) [search] both start from memory as the limit; EdgeRAG
makes vectors again on demand rather than keeping them all.

**Taken.** Words first, vectors as an optional channel with byte or bit codes and an exact second pass; exact
scan as the check on every approximate method (INV-05); fusion weights set by measurement.
**Avoided.** A graph index before an exact scan has been measured as too slow; late interaction in the first
phases, for its size.

## 3. Code paths chosen at run time

**What exists.** [simdjson](https://github.com/simdjson/simdjson/blob/master/doc/implementation-selection.md)
[checked] compiles every version into the library, looks at the processor on first use, and lets a person override
the choice. Android's guide [checked] says to read the processor's features through `getauxval`, that the values are
sometimes wrong, and points at a library that holds the corrections
([NDK](https://developer.android.com/ndk/guides/cpu-features)). Apple tells developers to give work a quality-of-service
class and let the system pick large or small cores
([Apple](https://developer.apple.com/news/?id=vk3m204o) [search]).

**What went wrong for others.** Wide instructions on some server processors lowered the clock for everything
else on the core ([Cloudflare](https://blog.cloudflare.com/on-the-dangers-of-intels-frequency-scaling/) [checked]);
one reader's comment under an article says that newer chips are milder ([LWN](https://lwn.net/Articles/910025) [checked]). So a kernel that is faster alone can
make the whole slower. A feature list is not a measurement.

**Taken.** All versions in the binary, a feature test, a short measurement, an override, a report.
**Avoided.** Compiling on the device; choosing by the name of a processor
([this went wrong in our own check](zig-feasibility.md#2-knowing-the-processor)).

## 4. Asking many machines: trees and tails

- **The tail.** If one server in a hundred is slow, a request that needs a hundred servers is slow 63 % of the
  time. With 2,000 servers and one slow answer in 10,000, almost one request in five is
  ([Dean and Barroso, 2013](https://www.barroso.org/publications/TheTailAtScale.pdf) [checked]).
- **What helped them.** A second request sent after 10 ms took the 99.9th percentile of one benchmark from 1,800
  to 74 ms for 2 % more requests. It works only when the copies are slow for different reasons. They also send a first "canary"
  request to one or two leaves before the rest, and accept a "good enough" answer when a few leaves are late (same paper).
- **Trees.** [Dremel](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/36632.pdf)
  [checked] ran 2,900 leaves with one, two and three levels of merging. A small result gained little past three
  levels. A query with 1.1 million groups was unusable with one root and kept improving to four. **The size of what
  each level sends decides the shape.** They also let a query finish when 98 % of the data is read, because the
  last few per cent are the slow ones.
- **Skipping.** Elasticsearch runs a first pass that drops shards which cannot match, such as those outside a
  date range ([forum answer by Elastic](https://discuss.elastic.co/t/are-shards-skipped-when-a-range-query-does-not-create-hits/120239) [checked]).
  [Quickwit](https://quickwit.io/docs/overview/concepts/querying) [checked] skips by time and by tags with fewer than 1,000 values.
- **Merging near the data.** Elastic now groups the shards of one machine and merges there first
  ([batched query phase](https://www.elastic.co/search-labs/blog/elasticsearch-batched-query-phase) [checked]).
- **Saying what is missing.** Vespa returns a coverage part with every answer: the percentage, how many nodes
  answered, and why the rest did not ([degradation](https://docs.vespa.ai/en/graceful-degradation.html) [checked]).
  Elasticsearch reports each remote cluster as successful, partial, skipped (there: *failed but optional*, not our "cannot match") or failed
  ([cross-cluster search](https://www.elastic.co/guide/en/elasticsearch/reference/8.19/modules-cross-cluster-search.html) [checked]).

**Taken.** Trees whose width follows the size of the lists; merging near the data first; coverage in every
answer; one hedge, within a budget. **Avoided.** A single root over thousands of leaves; a silent partial answer.

## 5. Sending fewer than k

For a list where each item lives on one node and its score is complete there, each level must pass on its best
**k** and the answer is exact. Sending fewer is a bet. Vespa makes the bet openly:
`dispatch.topKProbability` is the "probability to use when computing how many hits to fetch from each partition"
([query API](https://docs.vespa.ai/en/reference/api/query.html) [checked]).

When one item's score is spread over nodes, k per node is not enough. TPUT finishes in three rounds
([Cao and Wang](https://crypto.stanford.edu/~cao/topk.html) [checked]), and there is a family of later work. Counts by
value have the same trouble: Elasticsearch asks each shard for 1.5 k + 10 values and publishes an error bound
([terms aggregation](https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html) [checked]).

**Taken.** Whole documents on one node, so k per level is exact; an error bound on every shortened count.
**Avoided.** Splitting a word's list across nodes. Google's web search also chose to split by document
([Dean, 2009](https://static.googleusercontent.com/media/research.google.com/en//people/jeff/WSDM09-keynote.pdf) [read]).

## 6. Scores from separate indexes

BM25 uses how rare a word is. Rarity counted in one shard is not rarity in the whole.
Elastic's own example gives two equally good documents 1.0 and 0.3
([query then fetch](https://www.elastic.co/blog/understanding-query-then-fetch-vs-dfs-query-then-fetch) [checked]).
Its cure is a first round that collects the counts. It calls that usually unnecessary when shards are large
and alike. **Independent devices are neither.**

The survey by [Shokouhi and Si](https://khoury.northeastern.edu/%68ome/vip/teach/IRcourse/IR_surveys/FnTIR_2011.pdf)
[checked] covers thirty years of merging results from separate collections:

- raw scores and raw ranks from separate collections are not comparable;
- when lists do not overlap, methods built on votes fall back to taking turns. RRF is one: with no overlap, every
  source's first result ties;
- systems that return the term counts with each result (the STARTS proposal) allow the merger to score again;
- one central index is the usual yardstick, and "in the majority of published related work" it is reported as the better one (section 4.8).
  Exceptions exist: collections split by topic, **with identical word counts**, have done better than one index.

A 2024 benchmark on retrieval for language models compares asking all 16 sources and taking turns with an ideal that
already knows the relevant answers, and finds a wide gap. It shows room for choosing sources; it says little on merging alone ([FeB4RAG](https://arxiv.org/abs/2402.11891) [checked]).

**Sending the weight with the question is established practice.** Vespa: "significance values can be specified in YQL directly
and used instead of computed IDF values", and it offers models of word rarity shared by all nodes
([significance](https://docs.vespa.ai/en/ranking/significance.html) [checked]). Solr can use counts of the whole collection and keep them in a
cache "shared between requests" ([distributed requests](https://solr.apache.org/guide/solr/latest/deployment-guide/solrcloud-distributed-requests.html) [checked]).
Lucene's searcher documents the place to put such counts in ([IndexSearcher](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/IndexSearcher.html), named by the independent reader).

**Taken.** The asker decides each word's weight once and sends it **with** the question, as Vespa allows. That other spellings of a word travel with weights of
their own is **not new either**: by the outside review of 23 December the same page of Vespa's allows alternative forms with a weight for each and a count for the group, taking the largest count by default and a union by choice. *(Its reading; we had no network to open the page again.)*
What we ask for beyond that is the whole: the average lengths and the title's part travel too, the order of the sums is fixed, and the scores must agree to the last bit. We know of no source that asks for the last; that is no proof that there is none. Every leaf then uses the same ruler by construction
([distributed search](distributed-search.md#3-one-ruler-the-plan-travels-with-the-question)). Where that is impossible, the merge goes by rank
and says so. **Avoided.** Comparing scores of unlike systems as if they were alike.

## 7. Strangers and peers

- **Cost.** [Li and others, 2003](https://vm-web.pdos.csail.mit.edu/papers/p2psearch:iptps03.pdf) [checked]
  worked out web search over 60,000 peers. The plain form was not feasible. The best optimisations came "within
  an order of magnitude". With two compromises added, in the quality of results and in the pure peer structure, they expected it to be feasible. **We make the same two**: stated
  partial answers, and helpers.
- **Free riding.** On Gnutella about 70 % of users shared nothing, and the top 1 % gave about half of the answers
  ([Adar and Huberman, 2000](https://firstmonday.org/ojs/index.php/fm/article/view/792) [checked]).
- **Pollution.** More than half the copies of many popular songs on KaZaA were fakes
  ([Liang and others, 2005](https://cse.engineering.nyu.edu/~ross/papers/pollution.pdf) [checked]).
- **False identities.** Without a central authority, one party can always present itself as many, except under
  extreme assumptions ([Douceur, 2002](https://www.microsoft.com/en-us/research/publication/the-sybil-attack/) [checked]).
- **Poisoned evidence.** Five planted texts per question, among millions, steered a language model's answer 90 % of the
  time; the defences tried were not enough
  ([PoisonedRAG](https://www.usenix.org/conference/usenixsecurity25/presentation/zou-poisonedrag) [checked]).
- **Private questions.** [Tiptoe](https://eprint.iacr.org/2023/1438) [checked] hides the query from the
  servers. It costs 145 core-seconds and 56.9 MiB per query over 360 million pages, and its best result sits
  at place 7.7 on average, against 2.3 for an open neural model and 6.7 for plain word search. Private search exists; it is not cheap.
- **What a recent large network chose.** The AT Protocol keeps each person's data in a host they pick, collects
  everything into relays, and builds search in large index services above them. It says plainly that data is on
  servers and not peer to peer between devices ([overview](https://atproto.com/guides/overview) [checked]).

**Taken.** Closed groups with known members first; summaries and helpers; signed origin; a cap on what one source
may fill. **Avoided.** An open network of strangers as an early goal; a promise of complete answers there.

## 8. Knowing who is there

[SWIM](https://www.cs.cornell.edu/projects/Quicksilver/public_pdfs/SWIM.pdf) [checked] finds dead members with a load per
member that does not grow with the group. [Lifeguard](https://arxiv.org/abs/1707.00788) [read] shows that a member that is
itself slow will wrongly accuse others, and corrects for it. Rendezvous hashing lets everyone compute the same owner
without a table ([description](https://en.wikipedia.org/wiki/Rendezvous_hashing) [read], secondary); Quickwit uses it to keep a
split's searches on the same machine. Vespa's
[ideal-state algorithm](https://docs.vespa.ai/en/content/idealstate.html) [checked] is close: weighted, without a central
table, moving only the data a change touches. Super-peer networks
let strong nodes answer for weak ones ([Yang and Garcia-Molina](https://typeset.io/papers/designing-a-super-peer-network-2yvts28tac) [search]).

**Summaries for routing.** A Bloom filter needs about 9.6 bits per entry for 1 % false alarms
([description](https://en.wikipedia.org/wiki/Bloom_filter) [search]), and a false alarm costs one wasted question, not a
wrong answer ([Summary Cache](https://pages.cs.wisc.edu/~jussara/papers/00ton.pdf) [search]). GlOSS, CORI and
ReDDE pick collections by estimated value (the survey above).

**Taken.** SWIM-like membership inside a cell of about a hundred, never across the whole network; rendezvous choice of
mergers and copies; two kinds of summary, kept apart: *cannot match* (safe) and *unlikely to be good* (a stated loss).

## 9. Writes, copies and being offline

- **One writer per piece** is what the systems above do: a primary per shard, a leader, or one publisher.
  Typesense copies everything to every node by Raft, and without a quorum it stops reads as well as writes
  ([docs](https://typesense.org/docs/guide/high-availability.html) [checked]).
  Quickwit separates stateless searchers from index files in shared storage
  ([architecture](https://quickwit.io/docs/overview/architecture) [checked]).
- **Local-first** asks that the device's copy be the first one and work without a network
  ([Ink & Switch](https://www.inkandswitch.com/essay/local-first/) [checked]). The same essay reports that
  histories grow, that connecting devices directly is unreliable, and that some always-on peer is needed.
- **Clocks.** "Last write wins" by wall clock loses writes. Hybrid logical clocks keep order close to real time
  ([Kulkarni and others](https://www.cse.buffalo.edu/~demirbas/publications/hlc.pdf) [search]).
- **Reaching a device behind a router.** Direct connection works "over 90 % of the time" by one vendor's estimate, a relay
  carries the rest, and some networks block it altogether
  ([Tailscale](https://tailscale.com/blog/how-nat-traversal-works) [checked]).

**Taken.** One owner per partition, immutable numbered segments shipped as they are, sequence numbers in place of
times, helpers that are always on. **Avoided.** Merging competing writes inside the search engine: that belongs to
the application that knows what the data means.

## 10. Overload

Google's [chapter on overload](https://sre.google/sre-book/handling-overload/) [checked]: at most three attempts per
request; retries only while they are under 10 % of a client's requests; a client that is being refused starts to
refuse locally; four classes of importance; an answer that says "overloaded, do not retry". The
[chapter on cascades](https://sre.google/sre-book/addressing-cascading-failures/) [checked]: four attempts at each
of three layers make 64 at the bottom; pass the remaining time down with each call; keep queues short, half the number of
threads or less for steady traffic; practise the degraded mode, or it will not work when needed.

**Taken**, all of it, with one addition for trees: only the level directly above a refusal may retry, once.

## 11. Phones

- Android's Doze stops the network and defers work to windows that grow rare; an idle app gets the network
  about once a day ([Doze](https://developer.android.com/training/monitoring-device-state/doze-standby) [checked]).
- A suspended iOS app runs no code, and Apple names no exception for power. The system may still *accept* a connection for it, on which nothing follows
  ([Apple TN2277](https://developer.apple.com/library/prerelease/mac/technotes/tn2277/_index.html) [checked]).
- A mobile radio stays at high power for seconds after a transfer. The 2012 study of LTE is quoted with 11.6 seconds
  and about 1 W ([Huang and others](https://www.cs.sjtu.edu.cn/~xue-gt/wireless/Paper/Energy%20efficiency%20of%20cellular%20network%20and%20smartphone/A%20Close%20Examination%20of%20Performance%20and%20Power.pdf) [search], seen in secondary copies). Newer radios
  will differ [not verified]. A small answer is not a small cost.
- iOS counts dirty and compressed memory against an app, not clean pages
  ([WWDC 2018](https://developer.apple.com/videos/play/wwdc2018/416) [search]). That favours memory-mapped, read-only index
  files, which this engine already uses.

**Taken.** A phone asks, writes and answers its owner. It is not counted on to answer others.

## 12. Search for language-model applications

- Models use the start and end of a long context better than the middle
  ([Lost in the middle](https://arxiv.org/abs/2307.03172) [read]). More text is not more help.
- Adding context to each passage and using both words and vectors cut one vendor's missed-evidence rate from 5.7 %
  to 2.9 %, and to 1.9 % with a reranker; below about 200,000 tokens it suggests putting everything in the prompt
  ([Anthropic](https://www.anthropic.com/engineering/contextual-retrieval) [checked]).
- On one long-answer set the best systems lacked full citation support half the time
  ([ALCE](https://arxiv.org/abs/2305.14627) [checked]).
- [TREC's 2024 track](https://arxiv.org/abs/2411.09607) [checked] scores answers by "nuggets", the facts an answer must hold. Scores
  made by a model agreed strongly with human ones at the level of whole systems, over 21 topics; support by
  citations is judged separately.
- [MCP](https://modelcontextprotocol.io/specification/latest) [checked], version of 28 July 2026, is a common way for a model's
  host to call tools; it asks for consent before a user's data is exposed and says that tool descriptions from an untrusted server
  are untrusted. The engine's own [MCP page](../mcp-server.md) pins the older revision `2025-11-25`, whose handshake the newer
  version removed ([five-year review](reviews/2026-12-24-five-year-durability.md)); the two are not the same version.

**Taken.** Facts found, within a byte budget, as the first measure; citation by exact span; "not found" and "not
searched" kept apart. **Avoided.** Generation inside the engine (INV-01).

## 13. Commerce

Algolia ranks by a list of tie-breakers: typos, distance, words, filters, proximity, attribute, exactness, then the
shop's own figure, and last the object's identifier
([ranking criteria](https://www.algolia.com/doc/guides/managing-results/relevance-overview/in-depth/ranking-criteria) [checked]). This works because
the early steps are coarse and tie often. A fine-grained text score almost never ties.
Typo tolerance, facets, ranges, synonyms and pinned results are common to Algolia, Typesense, Meilisearch and
Elasticsearch [not verified feature by feature]. Meilisearch merges several indexes, tags each hit with the index it came from, and warns that
facet counts from remote indexes may be inexact
([federated search](https://www.meilisearch.com/docs/learn/multi_search/performing_federated_search) [checked]).

Public judged sets: [WANDS](https://github.com/wayfair/WANDS) (not opened; described in this repository's
[benchmark](../relevance-benchmark.md), which has an adapter for it), and Amazon's [Shopping Queries](https://arxiv.org/abs/2206.06588) [checked], 130,000 queries and 2.6 million judgements
in English, Japanese and Spanish.

**Taken.** Typed values, filters before ranking, facets with an error bound, a coarse-stepped text score with the shop's own
figure inside each step, visible merchandising rules. **Avoided.** Price and stock written into the text index; they change too often.

## 14. Music, banking, personal

- **Music** is a search for names. Amazon describes misspelled names, sound-alikes and swapped words as the core
  problem ([2026 paper](https://arxiv.org/html/2605.17762) [search];
  [spelling](https://cdn.amazon.science/f7/17/54107d974e0b84c5a48db51a4421/striking-the-right-chord-a-comprehensive-approach-to-amazon-music-search-spell-correction.pdf) [search]).
  JioSaavn adds sound keys and ranks the true name above them to avoid false hits
  ([blog](https://www.jiosaavn.com/corporate/blog/2018/04/27/f-phonetics-at-saavn-wan/) [checked]).
- **Banking** is records. The United States' rule 17a-4 now allows an audit trail from which an altered or deleted
  record can be made again, as an alternative to write-once storage
  ([SEC](https://sec.gov/investment/amendments-electronic-recordkeeping-requirements-broker-dealers) [checked]). Europe's
  [Article 17](https://gdpr-info.eu/art-17-gdpr/) [read] asks for erasure without undue delay, with exceptions, and for
  reasonable steps to tell others who hold copies. **The two pull against each other**, and a copied index is one of the copies.
  This is a reading of public pages, not legal advice.
- **Personal** search is the engine's present home. The new part is a person's several devices, most of them asleep.

## 15. Where sources disagree

| Point | One says | Another says | What we do |
| --- | --- | --- | --- |
| Fusing word and vector lists | RRF needs no tuning and works well | A tuned weighted sum is better; RRF depends on its constant | Measure on our own sets; keep each list's rank visible |
| Statistics per shard | Usually good enough with much data per shard | Raw scores of separate collections are not comparable | Weights travel with the question; the shortcut is labelled |
| Peers against servers | Local-first: the device's copy comes first | AT Protocol: people's data sits on hosts, search in large services | Both: the device owns, a helper answers |
| Threshold for filtered graph search in Lucene | 10 % filtered | 40 % filtered (both Elastic pages [search]) | Not used here; noted |

## 16. What could not be verified

- The constant 60 usually quoted for RRF: the paper itself was not opened.
- Whether Xapian's [remote back end](https://xapian.org/docs/remote.html) exchanges word statistics: the page read does not say.
- Any figure for Lifeguard's gain: only the abstract was read.
- Apple's official list of processor feature names: the page returned only its title. The names used here were tried on one machine
  instead ([Zig feasibility](zig-feasibility.md)).
- Whether iOS's memory limit counts memory-mapped file pages in every case: no primary page says it in one sentence.
- Radio energy on present networks, and the present share of routers that defeat a direct connection.
- Everything marked [search]: the RRF paper, hybrid clocks, Summary Cache, super-peers, the radio study, WWDC 2018, MobileRAG, EdgeRAG, the Amazon music papers, Apple's
  core types. And, opened by the author alone: SPLADE, HNSW, Lifeguard, "Lost in the middle", Xapian, GDPR.

## 17. The sources the design leans on

If one of these were wrong, a decision would change. Check them first: Vespa and Solr on weights and counts (VD-03); the survey of merging (VD-03); Dremel on
levels and Dean and Barroso on tails (the tree); Li and others (VD-06); Apple TN2277 and Android Doze (what a phone can do); PoisonedRAG and Douceur (VD-06); Zig's release notes (VD-07).
