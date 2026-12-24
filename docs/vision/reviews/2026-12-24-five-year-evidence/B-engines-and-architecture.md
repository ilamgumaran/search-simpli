# Theme B: what the engines and databases are building, and where their architecture is moving

Evidence gathered on 24 December 2026, for a judgement to the end of 2031 that someone else will write.

**How to read it.**

- **[read]**: the page was opened, through a tool that answers questions about a page. Wording may be the tool's; words in quotation marks were returned by it as quotations.
- **[search]**: known only from a search engine's summary. Good for pointing, not for deciding.
- **[from memory, not confirmed]**: believed, not opened.
- *Source says* is the default. **Inference** is mine. **Forecast** names whose it is and on what ground.
- Figures by a vendor about its own product are the vendor's claims.
- "Dated by 2031" and "right by 2031" lines are observations tied to the evidence above them. They are not verdicts.

## Summary: the findings that matter most

| # | Finding | Evidence |
| --- | --- | --- |
| 1 | Immutable pieces, published atomically and merged later, are the common ground of nearly every engine looked at; what moves is where the pieces live and what is inside them. | Strong |
| 2 | In cloud services object storage has become the place of record (Elastic Serverless, turbopuffer, Quickwit, Milvus 3.0, S3 Vectors); the price is slow cold reads and write commits of a tenth of a second or more. | Strong |
| 3 | Vector stores have added BM25 (Pinecone, Qdrant, Milvus, Weaviate, S3 Vectors), and text engines have added vectors. A product with only one of the two is now the exception. | Strong |
| 4 | Scoring with one shared set of statistics is spreading, and some do it per query much as the design's "plan" does (Pinecone, 2026). Others still score per shard and say so (Valkey, 2026). | Strong |
| 5 | No engine was found that promises bit-equal text scores across processors, and several choose different arithmetic per processor for speed. | Moderate (absence of evidence) |
| 6 | No language-neutral specification of search *behaviour* with test vectors was found. The nearest things are file-format specifications (Lance, CIFF) and API descriptions of single products. | Moderate (absence of evidence) |
| 7 | Block-level score bounds for skipping are now ordinary even in young engines and database extensions, and block layouts are being re-tuned for SIMD (128 to 256 in Lucene, optional in Lance). | Strong |
| 8 | "Search inside the app's database" went from add-on to normal in 2026: several BM25 extensions for PostgreSQL, one adopted by Google; Tantivy inside a SQLite-compatible database; an official SQLite vector extension in preparation. | Strong for PostgreSQL, moderate for SQLite |
| 9 | On phones the platforms are moving in: Apple gives a language model a tool over the app's own Spotlight index (June 2026); Android's AppSearch is adding approximate vector search (August 2026). | Strong |
| 10 | Embedded engines that hold words and vectors in one library now ship for iOS and Android, Zvec with a Dart binding among them. None was found that also joins answers of many devices exactly. | Strong for the first half, moderate for the second |
| 11 | Format breaks are being made rarer: Lucene's main branch now lets version 11 read and write indexes made by 9. Text-analysis changes remain the break that no format version cures. | Strong |
| 12 | Small engines are carried by few hands or one buyer: Quickwit was bought and then took 18 months to its next release line; Sonic was silent for 23 months and came back; ZincSearch nearly stopped. Search across people's many devices remains research and demonstrations. | Moderate |

## 1. The Lucene family

**Lucene: steady, fast, evolutionary.** The [release news](https://lucene.apache.org/core/corenews.html) (Apache Lucene, entries to 8 December 2026) [read] shows:

- 10.0 (October 2024): needs Java 21; sparse skipping on column values, by the smallest and largest value of a block; an API to ask for data ahead of time; search concurrency no longer tied to the number of segments.
- 10.2 (April 2025): dense blocks of a posting list stored as bit sets; filtered vector search by ACORN-1; the floor size of a merged segment raised from 2 to 16 MB.
- 10.3 (September 2025): vectorised word search, "about 40%" faster for the top 100 by its nightly benchmark.
- 10.4 (February 2026): new quantised vector formats of 1, 2, 4, 7 and 8 bits; larger posting blocks, typically 10 to 15 % faster queries.
- 10.5 (June 2026): an experimental *columnar* batch-indexing API; a Bayesian way of joining BM25 and vector scores.
- 10.6 (October 2026): changed column values written as small overlays, on by default. 10.6.1 followed on 8 December 2026.

The [format page for 10.4](https://lucene.apache.org/core/10_5_0/core/org/apache/lucene/codecs/lucene104/package-summary.html) [read] adds: block size 128 became 256, with skip pointers every 256 and 8,192 postings; the index of the dictionary moved from a finite-state transducer to a trie in 10.3.

Elastic's [review of 2025](https://www.elastic.co/search-labs/blog/apache-lucene-wrapped-2025) (28 January 2026) [read] counts 1,756 commits by 134 people and a query rate on one benchmark that went from under 100 to over 170 a second.

**A forecast that did not come true.** In July 2025 a Lucene committer [proposed Lucene 11 for November or December 2025](https://mail-archive.com/dev@lucene.apache.org/msg317938.html) (dev list, 9 July 2025) [read], with a major version every two years beside Java's long-term releases. In December 2026 the news page still shows only 10.x. *Inference:* even a well-staffed project slips a major version by more than a year.

**Elasticsearch: stateless, columnar, native kernels.**

- [Serverless](https://www.elastic.co/search-labs/blog/elasticsearch-serverless-stateless-architecture) (Elastic, 12 March 2026; paper at ACM SoCC 2025) [read] keeps commits, logs and cluster state in object storage; replicas no longer give durability; disks are caches. Uploads are batched because requests cost money. Elastic claims [up to twice the indexing rate](https://www.elastic.co/search-labs/blog/elasticsearch-serverless-stateless-architecture) of the stateful form [search].
- [Version 9.5](https://www.elastic.co/blog/whats-new-elastic-9-5-0) (4 August 2026) [read] previews a **Columnar mode with no inverted index by default**, and a vector mode that tunes its own quantisation.
- [DiskBBQ](https://www.elastic.co/search-labs/blog/diskbbq-elasticsearch-introduction) (Elastic, undated in what was seen) [search] groups vectors in clusters instead of a graph, because graphs fall apart when memory is short. The same post says graphs stay better at very high recall.
- [simdvec](https://www.elastic.co/search-labs/blog/elasticsearch-vector-search-simdvec-engine) (23 April 2026) [read] is a C++ library of vector kernels called from Java, with separate builds for x86 and ARM and several instruction tiers "selected at startup". The page does not say whether the tiers give equal results.

**OpenSearch: a second engine beside Lucene.** The [2026 roadmap](https://opensearch.org/blog/the-2026-opensearch-roadmap-four-pillars-for-ai-native-innovation/) (27 February 2026) [read] names pluggable execution engines and queries over Parquet and Iceberg. Amazon's [Optimized engine](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/optimized-log-analytics.md) (AWS documentation, read December 2026) [read] keeps **Parquet as primary storage**, a Lucene index beside it for text, DataFusion (Rust) for analysis, and S3 behind both. AWS itself sends relevance-ranked search, commerce, vectors and frequent updates to the older, general-purpose engine.

**Solr** 10.0 came on [3 March 2026](https://solr.apache.org/) with Lucene 10.3, and 10.1 followed on Lucene 10.4; the [upgrade notes](https://solr.apache.org/guide/solr/latest/upgrade-notes/major-changes-in-solr-10.html) advise users of GPU indexing to skip 10.1, since the matching library was not ready [search].

**Licences.** Elastic [added AGPL](https://www.elastic.co/blog/elasticsearch-is-open-source-again) as an option (29 August 2024) [search]. More in section 11.

- *Would look dated by 2031:* posting lists that must be read whole; scalar scoring loops; a price or stock change that rewrites a large file, when Lucene writes a small overlay.
- *Would look right:* immutable files, checksums, typed columns beside the text index. The column-first engines are aimed at logs, by their makers' own words, and not at ranked search.

## 2. Vespa

- **Global statistics as a feature.** Vespa's [significance page](https://docs.vespa.ai/en/ranking/significance.html) [read] says local statistics make ranking non-deterministic when documents are added or moved. It offers shared model files (JSON with a version, a document count and counts per word) and values inside the query. It does not mention average field length. The [streaming page](https://docs.vespa.ai/en/performance/streaming-search.html) [read] tells users to set that average in configuration.
- **Streaming search for personal data.** No index at all: raw documents are read at query time, for small sets such as one user's data. It needs 45 bytes of memory a document, and vector search is always exact. Limits: no stemming, and at a timeout no hits are returned.
- **Direction in 2026.** The [May newsletter](https://blog.vespa.ai/vespa-newsletter-may-2026/) (27 May) [read] adds settings that state query effort **for the whole cluster**, so that relevance does not change when nodes are added, and pins a query to one group so that pages stay consistent. The [September newsletter](https://blog.vespa.ai/vespa-newsletter-sept-2026/) (8 September) [read] adds a time budget for vector search and BM25 per labelled part of a query.

*Inference:* Vespa is spending effort on the very problems the design names: results that depend on how data is cut, and pages that shift between copies.

- *Would look dated:* building a full index for a very small private collection, if scanning is cheap enough. Vespa's streaming mode is a working argument that an index is not always needed.
- *Would look right:* weights that travel with the question, and stable paging, since a mature system keeps moving toward both.

## 3. Engines in systems languages

**Tantivy** (Rust). Its [change log](https://github.com/quickwit-oss/tantivy/blob/main/CHANGELOG.md) [read] shows aggregations and columns as the main work since 2024, with 0.27 adding plug-in segment parts, restored index sorting and experimental compiled expressions. Sources differ on the newest version: the log and a [release mirror](https://newreleases.io/project/github/quickwit-oss/tantivy/release/0.26.1) [read] list 0.27, while the [GitHub release list](https://api.github.com/repos/quickwit-oss/tantivy/releases?per_page=6) [read] ends at 0.26.1 (10 May 2026).

**Tantivy has become a shared part.** It sits inside ParadeDB, Quickwit, Turso, a DuckDB community extension [search], and, since 2026, [Pinecone](https://www.pinecone.io/blog/full-text-search-architecture/) (7 May 2026) [read], whose authors say its segments "map cleanly onto Pinecone slabs".

**Quickwit** [0.9.0](https://api.github.com/repos/quickwit-oss/quickwit/releases/tags/v0.9.0) (25 July 2026) [read] can send leaf searches to AWS Lambda. Its Parquet and DataFusion work is called an early prototype.

**ParadeDB.** Its account of [log-structured merging inside PostgreSQL](https://www.paradedb.com/blog/lsm_trees_in_postgres) (30 June 2025) [read] is a warning: frequent merging broke read replicas. The cure was to copy the segment list, swap its head atomically, and let replicas say what they still read.

**Meilisearch** keeps its index in LMDB, a memory-mapped store, with an own vector graph on it [search]. Sharding arrived as an [Enterprise feature](https://www.meilisearch.com/docs/capabilities/platform/infrastructure/sharding_and_replication) [read], under the [Business Source License 1.1](https://www.meilisearch.com/docs/changelog/v1.19) [search].

**Typesense** (C++, data in memory) released [30.0 in January 2026](https://heise.de/-11159109) (heise, 29 January 2026) and 30.2 by April; a [version tracker](https://www.versio.io/fr/product-release-end-of-life-eol-typesense-typesense.html) still listed 30.2 in August [search].

**Zig.** One search for a text engine in Zig found none. The language is not yet at 1.0: 0.17 came out in October 2026, and JetBrains' [article on the missing 1.0](https://blog.jetbrains.com/blog/2026/06/05/why-zig-isn-t-1-0-yet/) (5 June 2026) [search] calls that a deliberate choice. A date of mid-2027 is one [commentator's guess](https://byteiota.com/zig-still-wont-ship-1-0-thats-the-point/) [search], not a promise.

- *Would look dated:* an engine that cannot be taken in as a part by a database or service. Tantivy spread because its storage layer can be replaced; Turso and Pinecone both used that.
- *Would look right:* a small core with no server attached, and a C interface.

## 4. Object storage and "serverless" search

**turbopuffer**, from its [architecture](https://turbopuffer.com/docs/architecture) and [tradeoffs](https://turbopuffer.com/docs/tradeoffs) pages [read, undated]:

| Point | Stated |
| --- | --- |
| Write | One file added to a log in object storage; p50 of 165 ms for 500 kB; one log entry a second per namespace, with others batched |
| Cold query, vectors | p50 of 874 ms on 10 million documents; 14 ms when cached |
| Consistency | Strong by default, at a floor of about 10 ms, because each read checks for newer writes |
| Vector index | Clusters, not a graph: fewer round trips |
| Gives up | Fast single writes, steady cold latency; closed source, no free tier |

Google's [case study](https://cloud.google.com/customers/turbopuffer?hl=it) [search] says one customer cut storage and retrieval cost by 95 %. That is a sponsored claim.

**The large vendors' answers.**

- Amazon put search *into* the store. [S3 Vectors](https://aws.amazon.com/about-aws/whats-new/2025/12/amazon-s3-vectors-generally-available) became generally available in December 2025. [Hybrid search](https://aws.amazon.com/about-aws/whats-new/2026/11/s3-vectors-hybrid-search) followed on 16 November 2026 [search]; its [guide](https://docs.amazonaws.cn/en_us/AmazonS3/latest/userguide/s3-vectors-hybrid-search.md) [read] says BM25 for text, joined by reciprocal rank fusion. The guide does not say how word statistics are formed.
- Elastic has Serverless; OpenSearch has remote-backed storage and pull-based ingestion (section 1).
- ClickHouse [rebuilt its text index for object storage](https://clickhouse.com/blog/clickhouse-full-text-search-object-storage) (25 March 2026) [read]: the transducer dictionary gave way to sorted blocks with a small index in memory, since many small random reads are cheap on a disk and slow on an object store. The page mentions no scoring.
- [Milvus 3.0](https://zilliz.com/news/milvus-3-0-lake-native-vector-database) (16 July 2026) [read] builds vector and text indexes over Lance, Iceberg, Parquet or Vortex files without copying the data.

*Inference:* immutable, checksummed, numbered files with one published list of contents are exactly what an object store likes. **Reading in place from mapped memory is not**: a mapped page fault becomes a network round trip. One [Tantivy experiment](https://github.com/ellenhp/tantivy-uffd) that turned page faults into range requests warns of many dependent reads and stalled threads [search].

- *Would look dated by 2031:* a server-side form that assumes the whole index is on a local disk; a dictionary or posting layout that needs many small dependent reads; no way to know, before reading, which byte ranges a question needs.
- *Would look right:* files that never change, small cards for skipping whole files, one writer per piece. On a phone none of the object-store pressure applies.

## 5. Vector databases

| Product | Own full-text scoring | How statistics are formed | Source |
| --- | --- | --- | --- |
| Pinecone | BM25 through Tantivy, generally available with API 2026-07 | Per query, slab counts are merged and **handed to every slab**; equal to one global BM25 on one executor, approximate across several | [Architecture post](https://www.pinecone.io/blog/full-text-search-architecture/), 7 May 2026 [read] |
| Qdrant | BM25 on text indexes since 1.20 | "derives all BM25 statistics from your data"; nothing said about shards | [1.20 post](https://qdrant.tech/blog/qdrant-1.20.x/), 22 October 2026 [read] |
| Weaviate | BM25 with block-max skipping, reworked in 1.39 | Not stated | [1.39 notes](https://forum.weaviate.io/t/weaviate-v1-39-0-release-announcement/22614), 24 August 2026 [read] |
| Milvus | BM25 as a sparse vector, plus facets and sorting on the server in 3.0 | Not checked | [Press release](https://zilliz.com/news/milvus-3-0-lake-native-vector-database) [read] |
| MongoDB | Lucene, in a separate process | Not checked | [General availability for self-managed](https://www.mongodb.com/products/updates/now-ga-mongodb-search-and-vector-search-for-community-edition/), 30 June 2026; [source under SSPL](https://www.infoworld.com/article/4118081/mongodb-release-mongot-source-code-to-boost-rag-and-ai-workloads.html), January 2026 [search] |
| Valkey | Text search in 1.2; scores from 1.3 | **Per shard**; its manual says the merged order may compare scores made from different statistics | [Scoring manual](https://www.mankier.com/7/valkey-search-scoring), for 9.2 [read] |
| pgvector | None | Not applicable | [1.0.0, 8 December 2026](https://pgxn.org/dist/vector/CHANGELOG.html) [read] |

**Where they converge:** BM25 with k1 = 1.2 and b = 0.75 as defaults (turbopuffer, Valkey, pg_textsearch, DuckDB), block-max skipping, quantised codes with a finer second pass, filters inside the search, and a named way to join the two lists.

**Where they differ from the design:** several now make the vectors themselves. MongoDB brought [automatic embedding](https://www.infoworld.com/article/4118081/mongodb-release-mongot-source-code-to-boost-rag-and-ai-workloads.html) to its community edition [search]. Qdrant and pgvector take vectors from the caller.

- *Would look dated:* having no vector path at all, or fusing by rank only with no other choice, now that Lucene and Vespa samples carry a Bayesian combination of scores.
- *Would look right:* leaving the model outside. Embedding models change faster than index formats (*inference*).

## 6. Search inside general databases

**PostgreSQL** moved most.

- [pg_textsearch 1.0](https://www.postgresql.org/about/news/pg_textsearch-v10-3264) (Tiger Data, 31 March to 3 April 2026) [search] is under the PostgreSQL licence. Its [design article](https://hackernoon.com/lite/pg_textsearch-10-how-we-built-a-bm25-search-engine-on-postgres-pages) (8 April 2026) [read] describes an in-memory index that spills into immutable segments, merges at eight per level, and block-max skipping. It had no phrase queries, no fuzzy matching, one column per index, and statistics per partition.
- Google built on it for [AlloyDB and Cloud SQL](https://cloud.google.com/blog/products/databases/native-bm25-search-in-alloydb-and-cloud-sql) (18 September 2026, preview) [read].
- A third extension, [pgx-bm25 1.0](https://www.postgresql.org/about/news/pgx-bm25-10-bm25-ranked-full-text-search-as-a-native-postgresql-index-3396/), was announced in October 2026 [search]. No proposal to put BM25 into PostgreSQL itself was found.

**SQLite.** FTS5 changes little: the newest release, [3.55.0](https://www.sqlite.org/releaselog/current.html) (7 December 2026) [read], has one small FTS5 item. An official vector extension, [vec1](https://sqlite.org/vec1/doc/trunk/doc/vec1.md), stood at [0.7 in July 2026](https://sqlite.org/forum/forumpost/9fea7e0fbb6ddd2f) [search]. A secondary report says it entered the main source tree on 30 September [search]; the 3.55.0 notes do not mention it.

**Turso**, a SQLite-compatible rewrite, [put Tantivy inside the database file](https://turso.tech/blog/beyond-fts5) (27 January 2026) [read]. An index change commits or rolls back with the row. The cost: automatic merging is off, so segments pile up until someone runs `OPTIMIZE INDEX`. It is marked experimental.

**DuckDB.** The [2.0 documentation](https://duckdb.org/docs/2.0/core_extensions/full_text_search.html) [read] has an incremental text index kept by triggers, off by default. Before, the index had to be rebuilt by hand.

*Inference:* for an app that already has SQLite, "search and rows change in one transaction" is an advantage that a separate index folder does not have.

- *Would look dated:* an embedded engine that offers only plain BM25 and simple filters, because databases now offer that for nothing.
- *Would look right:* what these do not give: citations to an exact place, spelling help, phrase and field ranking together, equal scores across indexes.

## 7. Embedded and on-device engines

**Apple.** At WWDC in June 2026 it showed [SpotlightSearchTool](https://developer.apple.com/videos/play/wwdc2026/246) [read]: a language model on the device searches the app's own Core Spotlight index, by structured and semantic queries, and can run several stages of counting and filtering. The app must donate its content. Text held in compact form can be searched but not read back by the model. Apple also says it [rebuilt the search infrastructure](https://macrumors.com/2026/06/08/apple-rebuilds-search-infrastructure) behind Spotlight, Photos and Mail (MacRumors, 8 June 2026) [read].

**Android.** [AppSearch](https://developer.android.com/jetpack/androidx/releases/appsearch) [read]: 1.1.0 became stable in July 2025; 1.2.0-alpha02 (26 August 2026) introduces approximate vector search and 8-bit embeddings. A variant in Play services spares the app the size of the library.

**Libraries.**

- [Zvec](https://github.com/alibaba/zvec) (Alibaba, Apache-2.0) [read] runs inside the app and offers words, vectors and filters together, with C, Python, Java, Go, Rust, Node.js and **Dart/Flutter** bindings, on Android and iOS as well as desktops. [Release 0.9.0](https://api.github.com/repos/alibaba/zvec/releases?per_page=10) is of 7 December 2026 [read]; mobile packages first appear in 0.8.0 (21 October). *Inference:* of everything found, this is the nearest product to the design's embedded form. It is a young one: 0.9.0 asks for some indexes to be rebuilt.
- [Qdrant Edge](https://qdrant.tech/documentation/edge/) [read], still beta, runs in the app's process. Its [synchronisation guide](https://qdrant.tech/documentation/edge/edge-synchronization-guide/) [read] keeps two shards: one written locally, and one unchangeable mirror of a server shard, refreshed by partial snapshots. Its text scoring uses [the same formula and token ids as the server](https://qdrant.tech/documentation/edge/edge-bm25/) [search].

**Browser.** Pagefind 1.5 [splits the index into small files](https://docs.rs/crate/pagefind/1.5.0/source/src/index/mod.rs) and loads only the parts a query needs, through WebAssembly [search].

**From a phone to a cluster.** Qdrant comes closest: one maker, one formula, shards passed between device and server. No engine was found that claims one exact answer over devices and servers together. This rests on a modest number of searches.

- *Would look dated by 2031:* a phone engine that a language model cannot call as a tool, or that costs an app many megabytes for what the system already does.
- *Would look right:* the same ranking on iOS, Android, desktop and server, which platform indexes do not offer; a readable, citable text store beside the index.

## 8. Distributed and federated search

**Statistics.** Today's practice, side by side:

| Approach | Who |
| --- | --- |
| Per shard, difference accepted | Elasticsearch by [default](https://www.elastic.co/blog/practical-bm25-part-1-how-shards-affect-relevance-scoring-in-elasticsearch) [search]; Valkey [read]; pg_textsearch per partition [read] |
| Extra round to collect counts | Elasticsearch's `dfs_query_then_fetch` [search]; Azure's [`scoringStatistics=global`](https://learn.microsoft.com/en-za/Azure/search/index-similarity-and-scoring) [search] |
| Counts merged first, then sent with the question | Pinecone, inside one executor [read] |
| A shared model or weights in the query | Vespa [read] |
| No collection statistics at all | StableTfl, below |

Two 2026 works bear directly on the design's plan.

- [Hierarchical BM25](https://arxiv.org/abs/2608.00229) (Deshpande and Sundararaman, 31 July 2026) [read, abstract page]: a small index picks groups of documents, which are then searched whole against about 100 KB of global statistics. "Every returned score therefore equals the flat index's score", so only the choice of groups is approximate. One billion documents, sixteen words: about 300 ms. Recall at that size is left open.
- [When BM25 Scores Disagree](https://pretalx.com/haystack-us-2026/talk/WW3HWZ/) (an engineer at MongoDB, Haystack US, 7 May 2026) [read]: replaces rarity by a rule on the word itself, so that all nodes rank alike. It keeps about 90 % of BM25's quality over 22 test sets (0.299 against 0.331).

*Inference:* the field sees the problem as real. The first work supports the design's split between an exact score and a stated choice of whom to ask. The second shows the price of avoiding shared counts.

**Many clusters.** Elastic's [cross-project search](https://www.elastic.co/search-labs/blog/elasticsearch-cross-project-search-serverless) (18 May 2026) [read] asks all linked projects by default, has a parameter for routing, and lets a caller refuse partial results. The [general release](https://www.elastic.co/blog/cross-project-search-elastic-serverless-ga) allows up to 100 linked projects [search]. How scores compare across projects is not explained on the page read.

**Many small nodes, and devices of one person.**

- [As We May Search](https://arxiv.org/abs/2606.29652) (ICTIR 2026, 28 June 2026) [read, abstract page] argues for "local-first" retrieval. On consumer machines dense search kept over 91 % nDCG@10 to 100,000 documents. Its conclusion: "what matters is what you can search, not how well you can search it."
- [SwarmSearch](https://arxiv.org/html/2505.07452v2) (revised 18 September 2025) [read] is a self-described early design, tested on at most 5,000 documents, with 1,000 nodes only simulated.
- Tether showed a [peer-to-peer search over Wikipedia](https://en.cryptonomist.ch/2026/09/09/decentralized-peer-to-peer-search/) on 100 nodes (September 2026) [search; the report was marked as machine-written].
- Research on retrieval over edge devices ([DGRAG](https://arxiv.org/abs/2505.19847v2), [FD-RAG](https://arxiv.org/pdf/2605.27432)) keeps a central coordinator and sends summaries upward [search].

- *Would look dated:* expecting ordinary users to run a network of equal peers. Nothing found shows adoption.
- *Would look right:* exactness over what answered, a named list of what did not, helpers that are always on. If local-first grows, the wish to search one's own several devices grows with it (*inference*); no product data was found on that wish.

## 9. Index and file formats

**Who promises what:**

| Project | Rule | Source |
| --- | --- | --- |
| Lucene | Long read only the previous major version, and from 8.0 refused older indexes even when rewritten. **Changed in October 2026:** the minimum is a number raised only when the format truly breaks, and on the main branch it was lowered to 9 for version 11, for reading and writing | [Issue 13797](https://github.com/apache/lucene/issues/13797); [change 16741](https://github.com/apache/lucene/pull/16741), merged 15 October 2026 [read] |
| Tantivy | 0.24 reads indexes of 0.22 and 0.21; for 0.25 to 0.27 the notes are silent | [Change log](https://github.com/quickwit-oss/tantivy/blob/main/CHANGELOG.md) [read] |
| Meilisearch | A database works only with the version that made it; upgraded in place by a flag since 1.51, "not atomic", or by dump and re-index | [Updating](https://www.meilisearch.com/docs/learn/update_and_migration/updating) [read] |
| Lance text index | Format versions 1 to 3 read and written, 4 specified ahead of the code; an existing index keeps its version | [Specification](https://lance.org/format/index/scalar/fts/) [read] |
| Quickwit | 0.9 rewrites the catalogue at the first write; the way back is a backup | [0.9.0 notes](https://api.github.com/repos/quickwit-oss/quickwit/releases/tags/v0.9.0) [read] |

**Checksums:** every Lucene file has ended with a CRC-32 since 4.8, and file names are never used twice (format page, section 1).

**Columnar formats and search.** Lance publishes its text index as a specification: files, columns, block sizes (128, or 256 as an experiment), the largest score per block, and the analyser's settings. Milvus takes Vortex as default for its new storage engine. Apache Iceberg is [discussing indexes](https://go.mail-archive.com/dev@iceberg.apache.org/msg13114.html) run by the catalogue, starting with Bloom filters and key lookups; no text index was found there [search].

**The break no format version cures.** turbopuffer [changes its default tokenizer](https://turbopuffer.com/docs/fts) from time to time and tells users to pin one [read]. Lucene warns that a new Java brings a new Unicode and [may call for re-indexing](https://lucene.apache.org/core/9_0_0/JRE_VERSION_MIGRATION.html) [search]. Zvec 0.9.0 asks for Chinese text indexes to be rebuilt after a mend in splitting words.

- *Would look dated:* a one-way step at each new kind of data, when others keep old versions readable and writable; an analyser whose version is not written in the index.
- *Would look right:* a table of sections, each with its own version; a named analyser in the plan; a published format. The design's idea that an unknown part may be ignored, kept or refused has no counterpart in the pages read, which proves little.

## 10. Open specifications and conformance

- **File exchange.** [CIFF](https://arxiv.org/abs/2003.08276) (Lin and others, 18 March 2020) [read] let five research systems share inverted indexes. Small tools for it exist in Rust and for [PyTerrier](https://pyterrier.readthedocs.io/en/stable/ext/pyterrier-ciff/index.html) [search]. No sign was found of its use in products.
- **Scoring.** "BM25" is not one formula. [Kamphuis and others](https://cs.uwaterloo.ca/~jimmylin/publications/978-3-030-45442-5_4.pdf) (2020) [search] compared eight variants and found no significant difference *in quality* on three collections. *Inference:* this explains why nobody was pushed to standardise: scores differ, users hardly notice. It also means that a claim of bit-equality must rest on merging, testing and trust, and not on better rankings.
- **Interfaces.** Elastic and OpenSearch each publish a [machine-readable API description](https://opensearch.org/blog/revolutionizing-opensearch-clients-and-documentation-with-a-unified-api-specification/), used for clients and tests; OpenSearch's follows its own conventions beyond plain OpenAPI [search]. These describe calls, not ranking.
- **Vectors.** A January 2026 paper, [Vextra](https://arxiv.org/html/2601.06727v1) [read], finds "a complete lack of consensus on API design, data models, and communication protocols" and offers one more adapter layer. SQL products share the name `VECTOR_DISTANCE`, yet no ISO work was found, in one search.
- **What did spread** is a protocol for tools. Weaviate [ships an MCP server](https://weaviate.io/blog/weaviate-1-38-release) (June 2026) [search]; Android offers app functions as an [on-device MCP server](https://android-developers.googleblog.com/2026/05/android-ai-intelligence-system.html) in preview (May 2026) [search].
- **Arithmetic.** Lucene uses a fused multiply-add only where the processor has it and it is faster ([Elastic](https://www.elastic.co/search-labs/blog/vector-similarity-computations-fma-style), 20 November 2023) [read]. A fused step rounds once, not twice. *Inference:* last bits of vector scores may then differ between machines; the page does not say so. Pinecone notes that [ties at the cut may fall differently](https://www.pinecone.io/blog/full-text-search-architecture/) from a full scan [read].

- *Would look dated:* a specification that only its author implements. That is the usual fate, by CIFF's example (*inference from one case*).
- *Would look right:* test vectors that also cover analysis and the order of ties, the two places where systems were seen to part. A second program that passes them would be the first of its kind among the things found.

## 11. Project health

**Licences move both ways.** Elasticsearch left open source in 2021 [from memory, not confirmed] and [came back with AGPL](https://www.elastic.co/blog/elasticsearch-is-open-source-again) in August 2024. Redis did the same with [version 8 in May 2025](https://www.infoq.com/news/2025/05/redis-agpl-license). [search]

**The forks did not fold.** The OpenSearch foundation reports [2.4 billion downloads, up 140 % in a year, and 31 % more contributors](https://www.linuxfoundation.org/press/opensearch-software-foundation-expands-enterprise-ecosystem-with-new-members) (22 September 2026) [read]. The same release says "more than 2 billion" further down. Counts of downloads are not counts of users. Valkey gained its own text search in [2026](https://valkey.io/blog/valkey-search-1_2/) [search].

**Consolidation.**

- Datadog bought Quickwit in [January 2025](https://quickwit.io/blog/quickwit-joins-datadog) [read]. The promised change to Apache 2.0 [happened](https://github.com/quickwit-oss/quickwit) [read], but the next release line, 0.9, came only on [25 July 2026](https://api.github.com/repos/quickwit-oss/quickwit/releases?per_page=5) [read].
- MongoDB ended its mobile database service: the device SDKs were [deprecated in September 2024 and reached end of life on 30 September 2025](https://www.mongodb.com/docs/atlas/device-sdks/deprecation.md) [search]. The local database lives on in community branches. Its sync, the network half, was what died.
- No purchase of Pinecone, Weaviate, Qdrant, Chroma, Meilisearch or Algolia was found, in one search.

**Small engines.**

| Engine | Sign |
| --- | --- |
| [Sonic](https://api.github.com/repos/valeriansaliou/sonic/releases?per_page=30) (Rust) | No release from June 2024 to May 2026, then more than a dozen in five months, two of them withdrawn; it added BM25-like ranking and stemming [read] |
| [ZincSearch](https://ideaproof.io/open-source/project/zincsearch) (Go) | Last release January 2024, three commits in a year, by a third-party tracker [search] |
| [SeekStorm](https://redirect.github.com/SeekStorm/SeekStorm) (Rust) | Active: 3.2.2 in June 2026 [search] |
| Toshi, Bayard (Rust servers on Tantivy) | Nothing recent found; status not confirmed |

*Inference:* those that faded were mostly thin servers around somebody else's library, or lost their maintainers' time to another product. Those that lasted were the library itself, or had a paying service. The sample is small.

- *Would look dated by 2031:* a wide promise (network, commerce, vectors, several languages) carried by one maintainer, if the parts that no user needs yet take the time.
- *Would look right:* a permissive licence, written specification and tests that let another hand take over; a lone device that stays useful if the network part is never built, which is what happened to MongoDB's.

## What pulls against what

| Pressure | Toward the design | Away from it |
| --- | --- | --- |
| Immutable files | All families above | One whole new file per change; others write small pieces |
| Exact shared scoring | Vespa, Pinecone, Hierarchical BM25 | Most defaults stay per shard, and quality studies find little loss |
| Mapped, local files | Phones, SQLite's habit, Meilisearch | Object storage as the place of record |
| Own engine on phones | One ranking everywhere; Zvec and Qdrant Edge see a market | Spotlight, AppSearch and databases give the basic case for nothing |
| Bit-equal kernels | None found asking for it | Per-processor tiers chosen for speed |
| Open specification | Lance publishes its index format; the Vextra paper laments the gap | No past attempt at common behaviour found, so no proof of demand |

## What I could not find or confirm

- A release date for Lucene 11, or whether the lowered minimum of 9 will stand in the release.
- Anything stating that Lucene, Vespa, Tantivy or Qdrant give, or do not give, bit-equal scores across processors. The absence is from a few searches, not from reading their issue trackers.
- How S3 Vectors, Qdrant, Weaviate, Milvus and turbopuffer form word statistics across shards.
- vec1's place in SQLite's main tree: one secondary report, whose page returned "not found" when opened. SQLite's vec1 page failed to load and its forum refused automated reading, so version 0.7 is [search] only.
- Whether DuckDB's incremental text index handles changed rows; its page names inserts and deletes.
- Amazon's engineering post on the Optimized engine came back without its body; AWS's documentation was used instead.
- Contradictions left open: Tantivy's newest version (0.26.1 or 0.27.0); ParadeDB's documents on whether each statement makes a new segment and whether logical replication is in the free edition [search].
- AWS's share of OpenSearch commits; how many apps use FTS5, Spotlight or AppSearch.
- The state of Toshi, Bayard, Bleve, Xapian, Orama, Chroma and Milvus Lite in 2026. Not looked into further; Redis's cluster scoring likewise.
- Any forecast by a vendor reaching to 2031. None was found, and none is given here.

## What was read

**Local files, whole:** `docs/vision/README.md`, `docs/vision/research.md`.
**Local files, in part:** `architecture.md` (headings, sections 8 and 9), `distributed-search.md` (headings, sections 3 and 4), `writes-at-scale.md` (headings, sections 1 to 4), `design/store.md` (headings, opening to section 1, 2 to 2a with long lines cut, sections 5 to 7, older folders, one-way steps), `design/several-indexes.md` (headings, "One plan", start of "The leaf's list"), `design/instance-among-others.md` (headings, opening, "The boundary").

**Web:** about 60 searches. 70 page requests, of which about 63 returned usable pages. Four failed or were not found, one came back without its body, one was refused to automated readers, and one was a second reading of the same page. Papers were read as abstract pages, except SwarmSearch and Vextra (full-text pages, through the tool). Long pages were sometimes cut: Lucene's news page was read to its middle, which covers 9.11 onward. Nothing about the project went into any query or address.
