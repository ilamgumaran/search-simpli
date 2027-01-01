# Building an inverted index in bounded memory, and merging index parts in pieces: what published work and widely used libraries say

*Written by a second session working for the maintainer, with two Opus 5.5 researchers; checked and placed by one Opus 5.6 agent, which wrote none of it, for [S8-T78](../../tasks/S8-T78.md), 31 December 2026.*

**Status: Proposed research, nothing adopted.** It serves the agenda's item AG-6. Where a sentence below says "I", the second session speaks. The researchers were one on textbooks and papers, one on the libraries' own documents and source. Every place the verifier changed is listed in the [Test](../../tasks/S8-T78.md#test-verifier-31-dec-2026).

**How to read the marks.** *(published)*: the figure is its source's own. *(arithmetic)*: worked out here from published figures. *(reasoning)*: a conclusion drawn here, claimed by no source. **[check]**: read only through a tool that sums a page up, or not seen by the verifier in the source itself. In sections 1, 2 and 4 a figure without a mark is *(published)*, by the source named beside it.

**One warning before the figures.** Everything taken from P2 (the book chapter: GOV2 in 263 minutes, the 3,032 runs, the merge 6 times slower) and from P1 and P7 could **not** be opened by the verifier, whose tools were refused at every public address found. Those figures rest on the second session's reading alone and carry **[check]** in the short part and in section 4.

## In short

1. The textbook methods are blocked sort-based (BSBI), single-pass in-memory (SPIMI) and merge-based building. Each cuts the input into runs that fit a fixed memory, writes each run sorted by term, then does one k-way merge. Memory is fixed; temporary disk is about the size of the index, or 8 to 12 B a token and more for sort-based building *(published)* **[check]**.
2. Merge-based building needs no global term IDs: each term is its own ID. Sort-based building needs a whole-vocabulary dictionary in memory (> 1 GB for GOV2) *(published; P12 has 1,047.7 MB for the same collection, uncompressed)*.
3. Measured: GOV2 (426 GB of text) was built in 263 min with a 512 MB in-memory index. Mostly the final merge is sensitive to memory: at 128 MB, 3,032 runs get 43 KB of read-ahead each, and the merge is 6× slower than at 1 GB *(published, P2)* **[check]**: not seen by the verifier, though 128 MB over 3,032 runs is 43 KB *(arithmetic)*. A second, opened source for the same collection: 371.7 min at 256 MB, 82.9 of them merging *(published, P12)*.
4. Update strategies: an immediate re-merge rewrites Θ(N²/M) postings; logarithmic merging, and geometric merging with a fixed ratio, rewrites Θ(N·log(N/M)); geometric merging held to p parts rewrites more, Θ(N·(N/M)^{1/p}). On GOV2 at 256 MB, immediate took 9,491 min and logarithmic 517 min *(published, P12)*. Logarithmic Merge barely depends on memory: 9.8 h at 32 MB, 8.0 h at 1 GB *(published, P12)*.
5. Lucene buffers 16 MB by default, shared by all threads, but this is not a hard ceiling: threads are stalled only above 2× the buffer. Tantivy takes one budget and splits it across threads (at least 15 MB each; its ordinary call uses up to 8 threads, and a caller may name another number). Xapian flushes every 10,000 changes, not by memory, and its source has a FIXME saying it should check memory. *(All published, in the source files.)*
6. All three merge postings by streaming term by term, with one cursor per input. Merge memory grows with the number of inputs; in Lucene and Tantivy also with the document count (their document-number maps), not with the postings; in Xapian also with the postings of the largest single term, which it gathers before writing. *(Reasoning, from the code; no source states it.)*
7. Statistics: Lucene recounts docFreq and totalTermFreq from the postings the merge actually writes. Tantivy recomputes docFreq exactly, but estimates the total token count when deletes exist, from 1-byte lossy lengths. Xapian sums the counts and shifts document numbers by an offset.
8. **Byte-identity between a merged build and a one-pass build is not claimed, tested or discussed in the papers, or in the files of Lucene, Tantivy and Xapian, that we opened. It is claimed and tested elsewhere:** a merger of Tantivy segments in the database Databend, merged into its main branch on 20 September 2026 (D1, found by the verifier). Its tests compare the merged files with an index built from the same rows in the same order, and find them equal to the byte when the token totals are exact. The closest the papers come: if document numbers follow arrival order and each run covers a contiguous range of them, a term's merged list is the concatenation of its run lists. That makes the merged postings, read as numbers rather than bytes, equal to a one-pass build's.
9. The sources name three ways the bytes could still differ: per-list coding parameters such as Golomb's (decode and re-encode, or accept a gradual loss of compression); copying compressed lists without decoding (stores an extra last element and gives up a little compression, so it differs from a one-pass build **that writes the ordinary layout**); and statistics combined across parts. The third is the one that shows in D1: 8 bytes at the start of each field's section differ when a token total is estimated.
10. Lucene and Tantivy, which write with several threads, are described as determinate only with one. Tantivy says one thread gives "a deterministic allocation of DocId". Lucene's own nightly benchmark builds with 1 thread, flushes by document count and uses LogDocMergePolicy "so we get same index structure". The one Lucene test we opened that compares two indexes does so through readers, not by bytes.
11. Figures of memory per byte of text: the papers give memory limits and times, not a curve (table in section 4). None found for Lucene, Tantivy or Xapian; D1 gives a few for its own merger.
12. Not openable: the full text of Heinz & Zobel 2003, Lester–Moffat–Zobel 2005/2008, Moffat & Bell 1995, Managing Gigabytes ch. 5 and Büttcher–Clarke–Cormack ch. 7. Their content here is second-hand and marked as such. (The CIKM 2005 paper was read in part, from an archived copy, by an earlier researcher: [sources-2](sources-2-storing-and-changing.md), table 1a.)

## Sources

"Whole", "in part" and "abstract" describe how much was read. For the library source files, the reader fetched the whole file and was asked targeted questions; nobody read every line ("targeted" below).

### Textbooks and papers

| # | Who, what | When | Link | Read | Claim | Evidence |
|---|---|---|---|---|---|---|
| P1 | Manning, Raghavan, Schütze, *Introduction to Information Retrieval*, ch. 4 | 2008 (HTML ed. 2009) | nlp.stanford.edu/IR-book/html/htmledition/ (read via web.archive.org copies; the host refused TLS) | **Whole** chapter text, §4.0–4.7; pseudocode figures did not render, captions only | BSBI Θ(T log T); SPIMI Θ(T); auxiliary index Θ(T²/n); logarithmic merging Θ(T log(T/n)) | Asymptotic argument and worked Reuters-RCV1 numbers; no measured times |
| P2 | Büttcher, Clarke, Cormack, *Information Retrieval: Implementing and Evaluating Search Engines*, ch. 4 (draft sample chapter) | 2010 | web.archive.org/web/2022/http://www.ir.uwaterloo.ca/book/04-static-inverted-indices.pdf | **§4.5 whole**, §4.6–4.8; §4.1–4.4 scanned | Merge-based building needs no global term IDs; roughly linear; the final merge suffers with little memory | Measurements on Shakespeare, TREC45, GOV2 (Tables 4.5–4.7, Fig. 4.14) |
| P3 | Same book, ch. 7 "Dynamic Inverted Indices" | 2010 | — | **Not opened** (not a public chapter; no archive copy) | — | — |
| P4 | Witten, Moffat, Bell, *Managing Gigabytes* 2nd ed., ch. 5 | 1999 | — | **Not opened** (known only through citations in P1, P2, P5, P9) | — | — |
| P5 | Zobel & Moffat, "Inverted files for text search engines", ACM Computing Surveys 38(2) | 2006 | people.eng.unimelb.edu.au/jzobel/fulltext/compsurv06.pdf | **In part**: §5 and §6 whole; parts of §8 and §12 | Merge-based inversion works in about 100 MB; geometric sub-indexes give an online build in about 2× offline time | Survey assertions; no new experiments |
| P6 | Heinz & Zobel, "Efficient single-pass index construction for text databases", JASIST 54(8) | 2003 | doi 10.1002/asi.10268 (abstract via ideas.repec.org) | **Abstract only** (paywalled) | Single-pass inversion without the whole vocabulary in memory | Its measurements known only second-hand (P2, P5, P12) |
| P7 | Lester, Zobel, Williams, "In-place versus re-build versus re-merge", ACSC 2004, CRPIT 26 | 2004 | web.archive.org/web/2015/http://crpit.com/confpapers/CRPITV26Lester.pdf | **Whole** | Re-merge fastest for many updates; in-place only for small buffers; re-build never better than re-merge | Timings on WT10g subsets (1 GB, 2.75 GB) and WT100g (21 GB) |
| P8 | Lester, Moffat, Zobel, "Fast on-line index construction by geometric partitioning", CIKM 2005; journal version ACM TODS 2008 | 2005/2008 | people.eng.unimelb.edu.au/ammoffat/abstracts/lmz05cikm.html, …/lmz08acmtods.html | **Abstracts only** | Geometric partitioning beats earlier online methods | "100 GB of web data" (abstract); formulas taken from P12 |
| P9 | Büttcher & Clarke, "Indexing time vs. query time trade-offs in dynamic IR systems", tech report UW CS-2005-31 (CIKM 2005 short paper) | 2005 | cs.uwaterloo.ca/research/tr/2005/UW-CS-2005-31.pdf | **Whole** (the report; not compared with the 2-page CIKM version) | Logarithmic Merge: Θ(C·log(C/M)) disk work, O(log(C/M)) sub-indexes | Measured on TREC4+5-CR (1.9 GB) and TREC Genomics (14.3 GB) |
| P10 | Büttcher & Clarke, "Memory management strategies for single-pass index construction", UW CS-2005-32 | 2005 | cs.uwaterloo.ca/research/tr/2005/UW-CS-2005-32.pdf | **Whole** | Grouped, compressed in-memory lists cut postings memory by > 75 %; big effect on re-merge building | Simulation plus measurements at 256 MB |
| P11 | Cutting & Pedersen, "Optimizations for dynamic inverted index maintenance", SIGIR 1990 | 1990 | static.aminer.org/pdf/20170130/pdfs/sigir/3y2sbmciizqq1zkaptrjpgvtoxoex7sr.pdf (scan, OCR) | **Whole**, OCR garbled in places | Memory spent on buffering a sorted merge beats the same memory spent as a page cache; memory use "should be independent of corpus size", stated as an aim | Analysis plus a B-tree experiment with 10⁶ postings |
| P12 | Büttcher, PhD thesis "Multi-User File System Search", Univ. of Waterloo | 2007 | uwspace.uwaterloo.ca/handle/10012/3149 | **In part**: §2.4.3, §2.5.1, §3.1–3.2, §4.3, §6.1–6.2 | Logarithmic Merge cost nearly insensitive to memory; Immediate Merge quadratic; restates geometric-partitioning bounds | Measured on a 14.8 GB file system, TREC 1–5 (4.8 GB), GOV2 (426.4 GB) |
| P13 | Moffat & Bell, "In-situ generation of compressed inverted files", JASIS 46(7) | 1995 | people.eng.unimelb.edu.au/ammoffat/abstracts/jasis.html | **Abstract only** | In-place multiway merge builds a compressed index with very little temporary disk | Abstract: 2 GB in < 4 h, < 20 MB memory, < 40 MB temporary disk |
| P14 | Moffat & Mackenzie, "Efficient immediate-access dynamic indexing", IPM 2023 (arXiv 2211.06030) | 2022/23 | arxiv.org/pdf/2211.06030 | **In part**: abstract, §1 start, §2.3, §2.5, §2.6 | In-memory immediately searchable index at about 2 B/posting, about 2 GB/min | Own measurements (not read in detail); used mainly as a second-hand account of P6, P8, P13 |
| P15 | Asadi & Lin, arXiv 1305.0699 | 2013 | arxiv.org/pdf/1305.0699 | Title and first lines only | — | — |

### Libraries (own documentation and source; GitHub main/master read 31 Dec 2026)

Lucene `main` is the 12.0 development line (`Version.LATEST = LUCENE_12_0_0`), so its defaults are from main, not from a release. Tantivy `main` is 0.28.0-dev (newest tag 0.27.0). Xapian `master` uses the glass backend, and its API docs say xapian-core 2.2.1.

Lucene source files are under `github.com/apache/lucene/blob/main/lucene/core/src/java/org/apache/lucene/` (`index/…`, `codecs/…`). Tantivy files are under `github.com/quickwit-oss/tantivy/blob/main/src/`.

| # | System, what | Link | Read | Claim | Evidence |
|---|---|---|---|---|---|
| L1 | Lucene `IndexWriterConfig.java` | …/index/IndexWriterConfig.java | targeted | RAM buffer 16 MB by default; flushing by document count is off; per-thread hard limit 1945 MB, which must be < 2048 | constants, javadoc |
| L2 | Lucene `LiveIndexWriterConfig.java` | …/index/LiveIndexWriterConfig.java | targeted | The buffer counts documents and deletions; flushing at the limit is "not guaranteed" | javadoc |
| L3 | Lucene `FlushByRamOrCountsPolicy.java` | …/index/FlushByRamOrCountsPolicy.java | targeted | When the global buffer fills, the largest per-thread writer is flushed | code |
| L4 | Lucene `DocumentsWriterFlushControl.java` | …/index/DocumentsWriterFlushControl.java | targeted | The per-thread hard limit forces a flush; threads stall at 2× the buffer | code, comments |
| L5 | Lucene `DocumentsWriterPerThread.java` | …/index/DocumentsWriterPerThread.java | targeted | One flush = one segment | code |
| L6 | Lucene `TieredMergePolicy.java` | …/index/TieredMergePolicy.java | targeted | The default policy; 5 GB largest merged segment, 16 MB floor, 8 segments per tier, 20 % deletes; merges non-adjacent segments | javadoc, code |
| L7 | Lucene `LogMergePolicy`, `LogByteSizeMergePolicy` | …/index/ | targeted | Merge factor 10; byte-size policy min 16 MB, max 2048 MB | constants |
| L8–L12 | Lucene `SegmentMerger`, `codecs/FieldsConsumer`, `MultiTermsEnum`, `MappedMultiFields`/`DocIDMerger`, `MergeState` | …/index/, …/codecs/ | targeted | The postings merge is a priority-queue merge of term dictionaries fed into the same write path as a flush; deleted documents are skipped and the rest renumbered | code, javadoc |
| L13–L15 | Lucene `PushPostingsWriterBase`, `Lucene103BlockTreeTermsWriter`, `TrieBuilder` | …/codecs/… | targeted | docFreq and totalTermFreq are counted from the postings written; terms are written one at a time in blocks of 25–48 | code |
| L16 | Lucene `IndexReader.java` | …/index/IndexReader.java | targeted | Before a merge, statistics still include deleted documents | javadoc |
| L17 | Lucene `IndexWriter.java` | …/index/IndexWriter.java | **In part** (first 100,000 of 291,777 characters) | `addDocuments` assigns sequential document numbers to a block | javadoc |
| L18 | Lucene test `TestDuelingCodecs.java` | lucene/core/src/test/…/index/TestDuelingCodecs.java | targeted | Compares two indexes through readers; uses LogMergePolicy to "preserve docids" | test code |
| L19 | Lucene GitHub issue #13387 (open) | github.com/apache/lucene/issues/13387 | whole | Which per-thread writer a document lands in cannot be predicted or controlled | issue text, 20 May 2024 |
| L20 | M. McCandless (Lucene committer), dev list | mail-archive.com/dev@lucene.apache.org/msg311737.html | whole | Routing documents to writer threads is "sort of random" | message, 20 Dec 2020 |
| L21–L22 | luceneutil `nightlyBench.py`, `constants.py` | github.com/mikemccand/luceneutil/blob/main/src/python/ | **In part** (first 100,000 of 102,399 characters) / targeted | The nightly search index is built with 1 thread, flushes by document count, uses LogDocMergePolicy for "same index structure"; the throughput run uses a 2048 MB buffer | script |
| L23 | Lucene nightly benchmark pages | benchmarks.mikemccandless.com/indexing.html | page text only (charts are JavaScript) | — no figures obtained | — |
| L24 | Elasticsearch indexing-buffer settings | elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-buffer-settings | whole | 10 % of heap, at least 48 MB, divided among all shards on a node | doc |
| T1 | Tantivy `indexer/index_writer.rs` | …/src/indexer/index_writer.rs | **In part** (first 100,000 of 108,999 characters) | Per-thread budget at least 15 MB, at most about 4.29 GB; segment closed 1 MB before the budget; at most 8 threads | constants, code |
| T2 | Tantivy `index/index.rs` | …/src/index/index.rs | targeted | The budget is split equally among threads; one thread gives deterministic document numbers | doc comments |
| T3 | Tantivy `indexer/segment_writer.rs` | …/src/indexer/segment_writer.rs | targeted | Memory use is "an estimation" | code |
| T5–T8 | Tantivy `indexer/merger.rs`, `index/inverted_index_plugin.rs`, `postings/merger.rs`, `indexer/log_merge_policy.rs` | …/src/… | targeted | Streaming term-by-term merge; document-number maps; docFreq exact; total tokens estimated under deletes; merge-policy defaults | code |
| T10–T12 | Tantivy `fieldnorm/mod.rs`, `ARCHITECTURE.md`, `README.md` | …/src/fieldnorm/mod.rs, repository root | targeted / whole | 1-byte log-scale lengths; documents numbered in the order added | docs |
| T13–T14 | P. Masurel (Tantivy's author), blog design notes | fulmicoton.com/posts/behold-tantivy-part2/ (2017), …/tantivy-stacker/ (2019) | whole, via a summarising reader | Budget about 1/3 hash table, 2/3 arena; Wikipedia 8 GB in 94 s; 5 TB indexed on 8 GB of RAM | author's own figures, old versions |
| X1 | Xapian `WritableDatabase` API doc | xapian.org/docs/apidoc/html/classXapian_1_1WritableDatabase.html | targeted | Auto-commit every 10,000 changes, set by `XAPIAN_FLUSH_THRESHOLD` | doc |
| X2 | Xapian `backends/glass/glass_database.cc` | github.com/xapian/xapian/blob/master/xapian-core/backends/glass/glass_database.cc | targeted (verbatim up to character 39,891 of 60,514) | Flushes by count only; FIXME says it should be by memory | code |
| X3–X5 | Xapian `glass_inverter.h`, `glass_compact.cc`, `Database::compact` doc | same tree; xapian.org/docs/apidoc/html/classXapian_1_1Database.html | targeted | Compaction is a priority-queue k-way merge; tf and cf summed; document numbers shifted by an offset per input | code, doc |
| D1 | Databend pull request 20546, "merge inverted index segments without re-tokenizing" (added by the verifier) | github.com/databendlabs/databend/pull/20546 | description whole, tests in part | A merge of Tantivy segments whose output is byte-identical to a rebuild from the same rows, when token totals are exact | description, test code; merged 20 Sept 2026 |
| X6 | Xapian admin notes | xapian.org/docs/admin_notes.html | whole | Compaction merges several databases | doc (the page names two different versions) |

**Read only through a tool that sums a page up [check]:** L20, L24, T13, T14 and X1, by both the second session and the verifier; and, by the second session, every library file marked "targeted". The verifier fetched the files behind L1 to L4, L6 to L9, L13, L14, L16, L18, L19, L21, L22, T1 to T3, T5 to T8, T10 and X2 to X4, and one of the two behind L11, and searched them for the claims. It did not open L5, L10, L12, L15, L17, L23, T11, T12, X5 and X6: **[check]**.

## 1. The textbook methods and their stated costs

**BSBI, blocked sort-based (P1 §4.2).**
- Terms are mapped to term IDs, which are serial numbers in first-seen order. (term ID, doc ID) pairs at 8 B each fill a fixed block, which is sorted and written; finally all blocks are merged at once with a priority queue.
- Time Θ(T log T). It needs the term-to-ID map in memory, which for very large collections does not fit (P1 §4.3).
- RCV1 example: 10⁸ tokens make 0.8 GB of pairs, so 10 blocks of 10⁷ pairs.

**SPIMI, single-pass in-memory (P1 §4.3).**
- Builds a new hash dictionary per block, with postings lists that grow by doubling. When memory is full, the terms are sorted and the block is written in lexicographic order. Time Θ(T).
- It can index any size "as long as there is enough disk space".

**Sort-based with runs (P2 §4.5, P5 §5).**
- Writes (term ID, position) records, sorts blocks, then merges them multiway or in a cascade.
- Temporary disk is ≥ 8 B per token, or 12 B for large collections: 492 GB for GOV2, more than its 426 GB of text (P2).
- It needs global term IDs, so the whole vocabulary in memory (> 1 GB for GOV2). An in-place multiway merge on compressed blocks needs about 10 % disk beyond the final index (P5).

**Merge-based, the method the papers favour (P2, P5, P6 second-hand).**
- When memory is full, the in-memory dictionary is sorted lexicographically, the run is written, and memory is reset. At the end there is one multiway merge.
- From P2 §4.5: "There is no need for globally unique term IDs; there is not even a need for numerical term IDs."
- P5 says it works "in as little as 100MB of memory".
- If everything fits in memory, it behaves exactly like in-memory building (P2).

**Two-pass in-memory (P5).** Viable when memory is about 10–20 % larger than the index plus vocabulary.

**Memory and the final merge (P2 Fig. 4.14).**
- Each run's read-ahead buffer is at most M/n. Halving memory doubles the runs and quarters each buffer.
- At 128 MB on GOV2 there are 3,032 runs with 43 KB each, and the final merge is 6× slower than at 1,024 MB. Building the runs is largely independent of memory.
- Remedies: a cascaded merge (for example 32×32), and compressing in memory so there are fewer runs. In P10, compressed grouped lists cut postings memory to about 22 % and the static build time by about 25 %.
- A naïve final merge needs 2× the index size on disk; Moffat & Bell merge in place (P2, P13 abstract).

**Updating: in-place, re-merge, re-build (P7, read whole).**
- Postings are buffered in memory, then either appended in place, merged into a new copy of the index (re-merge), or the whole index is rebuilt.
- Re-build was never better than re-merge. In-place won only with small buffers (about 100 documents on 2.75 GB) and fragments (about 40 %).
- The best incremental speed was about 0.1 s per document, against about 0.003 s per document for a batch build.

**Immediate merge, logarithmic merge, geometric partitioning (P1 §4.5, P9, P12; P8 only through P12).**
- **Immediate Merge** rewrites Σ k·M ∈ Θ(N²/M) postings.
- **Logarithmic Merge** keeps generations like a binary counter: O(log(N/M)) parts and Θ(N·log(N/M)) postings written. Queries must visit up to log parts.
- **Geometric partitioning, bounded to p parts:** Θ(N·(N/M)^{1/p}); with p = 2 this is "Sqrt Merge".
- **No Merge:** Θ(N) to write, but each list read needs Ω(N/M) disk operations.
- P12's implementation compares generations by byte size, with size(I_{k+1}) > 1.5·size(I_k), so that deletions and term overlap are tolerated.
- P1 says one of the first uses of logarithmic merging was in Lucene.

## 2. What three libraries do

### Writer memory and flushing

**Lucene** (L1–L5, L24).
- 16 MB by default, one buffer for all writer threads, counting buffered documents and deletions. When it fills, the largest per-thread writer is flushed as one segment. Flushing by document count is off by default.
- A per-thread hard limit of 1945 MB (must be < 2048) forces a flush; the source comments that a per-thread writer "can not address more than 2048 MB".
- **The buffer is not a hard ceiling.** The javadoc says it is not guaranteed that *all* documents in memory are flushed at the limit (only a part may be), and indexing threads stall for memory only when active plus flushing bytes exceed 2× the buffer.
- Elasticsearch sets one buffer per node: 10 % of heap, at least 48 MB.

**Tantivy** (T1–T3, T13–T14).
- One overall budget split equally among threads: at most 8 when Tantivy chooses the number (and fewer if the budget is small), or as many as the caller names. Each must get 15 MB to about 4.29 GB (32-bit arena addresses).
- A thread closes its segment when its estimated use reaches budget − 1 MB, so a segment can overshoot by one batch of documents. The source calls the figure "an estimation".
- The author's 2019 note says the API lets the user set a budget and Tantivy's duty is to stick to it.

**Xapian** (X1–X2).
- Commits every 10,000 added, deleted or changed documents (`XAPIAN_FLUSH_THRESHOLD`). The trigger is the count only, so memory grows with document size.
- The source's FIXME says this "should be done by checking memory usage, not the number of changes". (I checked the FIXME myself in the source.)

### How a merge bounds its memory

**Lucene** (L8–L15).
- The default postings merge wraps all input segments in one view and calls the same write path that a flush uses. Terms come from a priority-queue merge of the inputs' sorted term dictionaries. One term's postings from several segments are concatenated in segment order, or merged by new document number when the index is sorted.
- Memory held:
  - one cursor per input;
  - document-number maps (arithmetic when an input has no deletes, otherwise compressed, O(maxDoc) bits);
  - the terms writer's pending block of 25–48 terms;
  - the terms index (O(encoded bytes) while building);
  - a per-field bitset of maxDoc bits.
- **No source states a memory figure for a merge, or says merge memory is bounded.** That reading comes from the code.
- TieredMergePolicy (the default) "freely merges non-adjacent segments". LogMergePolicy keeps adjacency.

**Tantivy** (T5–T8).
- Streams term by term over one term stream per input segment, with a per-term min-heap of segment cursors.
- Held in full: the document-number maps (one per input, sized to its maxDoc), a field-length buffer sized to the total document count, and the sorted-document vector when sorting by a field. Merge memory therefore grows with **document count**, a few bytes per document, not with the postings. No stated figure.
- Default LogMergePolicy: merges a level once it has 8 segments, 10,000-document floor, 10 M-document cap. Its delete ratio of 1.0 means deletes are ignored, which a source comment calls not a very sensible default.

**Xapian** (X4–X5).
- Merges databases only by compaction: a priority queue over one postings cursor per input, ordered by key then first document number.
- One term's chunks from all inputs are gathered before writing, so memory grows with the largest term's postings.
- MULTIPASS merges pairwise through temporary tables when there are more than 3 inputs.

### Keeping statistics exact after a merge

**Lucene** (L11–L16).
- Before a merge, docFreq, totalTermFreq, docCount and the sums still count deleted documents "that have not yet been merged away".
- During a merge, the mapped view refuses to give docFreq or totalTermFreq at all (it throws). The postings writer counts docFreq and totalTermFreq from what it writes, and the field totals are summed from those, so the merged counts are exact over live documents. No single source sentence says this; it is the researcher's reading of four files, which I accept on the code as described.
- Document numbers are renumbered contiguously, and deleted ones are dropped.

**Tantivy** (T6, T10).
- docFreq is recomputed over live documents, so it is exact.
- **The total token count of a field, which feeds average length, is estimated when deletes exist.** It is built from live-document counts per 1-byte log-scale length bucket (lossy above 40); where a field keeps no lengths, the old total is scaled by the share of live documents. This is the one case found where a merged statistic is not exact, and D1 makes the same choice.

**Xapian** (X4–X5). Sums tf and cf from each input's chunk header and shifts document numbers by an offset per input. Nothing was found on exactness after deletions.

## 3. A joined result the same to the byte as a one-pass build

**Not found in the papers or in the three libraries. Found in one other project.** The second session wrote that no source it opened states, tests or discusses byte-identity between a build made in pieces and a one-pass build. That holds for what it opened. The verifier's own search, a bounded one, found a counter-example:

- **D1, Databend's merger of Tantivy segments** *(published: a pull request's own description and tests, not reviewed work)*. The dictionary, positions, field lengths, fast fields and store are byte-identical to an index built from the same rows in the same order. The postings file is too, when the token totals are exact (whole sources into one output); otherwise it differs only in "the 8-byte total at the start of each field section". It re-encodes the postings; it does not copy compressed bytes. It reads each source through 4 MiB windows, so its memory follows the number of sources, the open outputs (about 30 MiB each) and the rows (about 16 bytes each), not the bytes of the segments.
- **A neighbour, not an inverted index of text:** the graph store rete says that the data sections its memory-bounded build writes are byte-identical to those of its in-memory build, and tests it with the input cut into 684 chunks (github.com/caviri/rete/pull/355, October 2026). Only the description was read.

So the property is reachable with a text index of a known kind. We found no *paper* that states it, and no statement that Lucene, Tantivy or Xapian promise it.

Where the second session looked:
- Papers: all of P1; P2 §4.5; P5 §5, §6, §8, §12; P7; P9; P10; P11; P12's named sections; P14's named sections. The researcher also searched the extracted texts for "identical", "same", "byte" and "equivalent".
- Libraries: the Lucene, Tantivy and Xapian files listed above, and Lucene's tests.

What the sources do give is the groundwork:

- **Arrival-order numbering makes a merge a concatenation.**
  - P7: document numbers "are ordinally assigned … based on the order in which they are indexed".
  - P9 §3.3: the sub-indexes form "an ordered partitioning of the index address space", kept by all maintenance operations.
  - P12 (eq. 4.21) states that each term's list pieces are "well-ordered and non-overlapping", so they can be merged by concatenation. Ties in the merge heap are broken by each piece's first posting.
  - The merged *postings, read as numbers rather than bytes,* therefore equal a one-pass build's. No paper takes the step to bytes.
- **Term order.**
  - BSBI's term IDs are first-seen serial numbers.
  - SPIMI and merge-based runs are written in lexicographic order (P1, P2, P5).
  - P7's engine orders lists by a hash of the term.
  - Each order is deterministic, but they differ from one another.
- **Three named ways the bytes can differ:**
  - Per-list parameterised codes such as Golomb need a decode and re-encode, or risk a gradual loss of compression (P5 §8). Only static codes on document-ordered lists allow plain appending.
  - Copying compressed lists without decoding stores the last element explicitly and gives up a little compression (P12 §4.3.2). The gap at the junction is encoded afresh in P12's formula, so the joined list is, element for element, the list that the same layout gives for the whole *(reasoning, the verifier's)*. P12 does not say so, and compares no bytes.
  - Statistics across several parts: an idf computed on one part is wrong (P1 §4.5 exercise). P9 notes a deletion filter that uses outdated collection statistics.
- **Libraries are determinate only with one thread.**
  - Tantivy, in a test helper: "Using a single thread gives us a deterministic allocation of DocId." (checked myself)
  - Lucene: thread routing is "sort of random" (L20), and issue #13387 says the placement cannot be predicted (L19).
  - Lucene's nightly benchmark builds with 1 thread, flushes by document count and uses LogDocMergePolicy "so we get same index structure" (L21). Its TODO asks for an indexer that is both concurrent and deterministic.
  - Lucene's own test of two indexes compares them through readers, not by bytes (L18). The definition of its comparison helper was not found.

## 4. Figures: memory against size of text

No source gives a curve of memory against text size; all are single points (memory limit, collection, time, bytes moved). All are *(published)*; **[check]** marks those the verifier could not see in the source, or saw only through a summing tool.

| Source | Collection (text) | Memory | Figure |
|---|---|---|---|
| P1 **[check]** | RCV1, about 1 GB, 10⁸ tokens | 10⁷ pairs per block (80 MB of pairs) | 10 blocks; 0.8 GB of pairs; no times |
| P2 Table 4.7 **[check]** | GOV2, 426 GB, 44·10⁹ tokens | 512 MB in-memory index | 263 min = 205 building + 58 merging |
| P2 Table 4.7 **[check]** | GOV2 10 % (43 GB) | 512 MB | 24 min (all of GOV2 takes 11× as long) |
| P2 Fig. 4.14 **[check]** | GOV2 | 128 MB against 1,024 MB | 3,032 runs at 43 KB read-ahead; final merge 6× slower |
| P2 **[check]** | GOV2, sort-based | — | ≥ 492 GB of temporary files |
| P2 Table 4.6 **[check]** | TREC45 | 1,208 MB of postings (grouped lists) | 71 s |
| P10 Table 5 | TREC Genomics, 14.3 GB | 256 MB in total | static: 18 runs, 25,556 MB of I/O, 21m45s |
| P10 Table 6 | Genomics | 256 MB | re-merge building: 17 merges, 80,868 MB of I/O, 61m52s |
| P9 Table 2 | Genomics | 256 MB | No Merge 13m40s, Logarithmic 21m08s, Immediate 57m01s (no queries) |
| P12 Table 4.5 | GOV2, 426.4 GB | 256 MB | static 371.7 min (merge 82.9) |
| P12 §6.2 | GOV2 | 256 MB | No Merge 309 min, Logarithmic 517, Sqrt 1,262, Immediate 9,491 |
| P12 Table 6.2 | GOV2 | 32 → 1,024 MB | Logarithmic 9.8 h → 8.0 h |
| P12 Table 3.1 | GOV2 | — | compressed index 62.2 GB from 426.4 GB of text |
| P13 (abstract) **[check]** | 2 GB | < 20 MB | < 4 h, < 40 MB temporary disk |
| P7 **[check]** | WT100g 21 GB, on a 2 GB machine | buffers up to about 200 MB | about 0.1 s per document incremental, about 0.003 s per document batch |
| P14 (own claim) | — | about 2 B per posting, in memory | about 2 GB of text per minute |
| T13 (author, 2017, old version) **[check]** | English Wikipedia, 8 GB | 8 GB budget, 4 threads | 94 s without merging |
| T14 (author, 2019) **[check]** | 5 TB | 8 GB machine | no time given |
| D1 (its author, 2026) | 2 million rows in 4 segments, 149 MiB | about 191 MiB more than before the run (2 outputs), 381 MiB (8 outputs) | merged in 4.83 s and 4.91 s, against 9.85 s for a rebuild (2 outputs, 210 MiB) |
| Lucene, Xapian | — | — | **none found** (Lucene's chart pages are JavaScript) |

## Options for a build in pieces whose files must equal today's to the byte: inference, not reviewed

These are options, not a decision *(reasoning throughout)*. They are the second session's inferences from the sources above, not claims made by any of them. The verifier corrected three sentences that its findings touch (options 2, 6 and 7) and **did not review the section**.

1. **Cut runs only on document boundaries and number documents globally in today's order.** Then each term's merged list is the concatenation of its run pieces (P9, P12). This is the one property the literature gives for free. Where the cuts fall then changes nothing in the postings, read as numbers.
2. **Re-encode at the final merge rather than copying compressed bytes.** Lucene's design does this: the merge feeds the same write path as a flush. If the final writer is the same code as today's one-pass writer and its input is the same stream of terms, postings and counts, the bytes follow. Copying compressed runs (P12) is faster, but it equals a one-pass encoding only if the format makes a junction encode exactly like a one-pass gap. P12's layout does so by its formula; no source shows it for the bytes. D1 re-encodes, and gets equal bytes.
3. **Order terms by a key that runs can compute alone, such as the terms' bytes.** If today's files order or number terms by first appearance across the whole collection, every run needs the global first-seen order. That is the global-dictionary memory cost the papers hold against BSBI (P1 §4.3, P2). Check which today's format uses before choosing.
4. **Compute everything that depends on a whole list, or on the whole collection, at the final write, never per run.** That covers per-list coding parameters (P5 §8), document frequencies, collection counts, field totals and anything sized by them. Count them from the postings written, as Lucene does, not from run headers. Tantivy's estimated token total shows what happens when lossy per-document values are summed.
5. **Memory of the final merge:** one read buffer per run, the current term's postings, the output block, and anything per document (Lucene's and Tantivy's maps). Per-document state grows with document count, so a fixed bound needs it on disk or streamed.
   - Run count against memory matters: P2's 6× slowdown at 3,032 runs. A cascaded merge is the textbook remedy.
   - A cascade must give the same result as one k-way merge. It does when runs are contiguous number ranges merged in order.
6. **Merging two parts for an update** (an old index plus a new part) is a two-way case of the same merge. Logarithmic merging, or geometric merging with a fixed ratio, keeps the postings rewritten at Θ(N·log(N/M)) rather than Θ(N²/M) (P9, P12).
   - Byte-equality with a fresh one-pass build of the same files needs the merged numbering to equal the fresh numbering. With deletions, or with files that do not sort last, that is a renumbering, not a concatenation (Lucene's maps, Xapian's offsets).
   - Lucene's TieredMergePolicy merges non-adjacent parts, which breaks order; adjacent-only merging keeps it.
7. **Prove it with a test the three libraries were not found to have** (D1 has one of this kind, over 1 to 3 sources). Build the same input in one pass and in pieces at several memory limits and run cut points (one run per document, the smallest limit, the default), and compare the files byte for byte. Lucene compares through readers; Tantivy and Lucene's benchmark get determinism only from one thread. Run the pieces build in one thread, or make its output independent of which thread built which run.

## Not checked, and least certain

- **Second-hand only:** Heinz & Zobel 2003 (including the often-cited "about 50 % faster than sort-based"), Lester–Moffat–Zobel 2005/2008 (the geometric-partitioning formulas come from P12's restatement), Moffat & Bell 1995 (abstract figures only), Managing Gigabytes ch. 5, and Büttcher–Clarke–Cormack ch. 7.
- **Tables read through PDF text extraction were partly garbled.**
  - P10 Table 5: row labels re-assigned by the researcher from the printed order.
  - P12 Table 6.2: the Logarithmic Merge row is certain, confirmed by the text's "8.0 hours to 9.8 hours". For Immediate and Sqrt the 256 MB column is certain too: 158.2 h and 21.0 h are the text's 9,491 and 1,262 minutes *(arithmetic, the verifier's)*; their other columns are inferred.
  - P11's values come from an OCR scan.
- **Library files were read through targeted questions to a page reader,** not line by line. Lucene `IndexWriter.java`, Tantivy `index_writer.rs` and luceneutil `nightlyBench.py` were read only in part.
  - Lucene's exact merged statistics are an inference from four files.
  - Whether Lucene's doc-values, points, vectors or stored-fields writers override `merge`, and with what memory, was not checked.
  - Tantivy's `TermMerger` internals were not read.
  - Xapian's `glass_inverter.cc` was not read.
- **Lucene defaults are from main (12.0-dev),** not a release. Tantivy's are from 0.28.0-dev. Xapian's docs name inconsistent versions.
- **No Lucene throughput figure.** The definition of Lucene's `assertReaderEquals` was not found, so whether it compares anything beyond what readers expose is unknown.
- **P14 and P15** were barely read. Two hybrid-maintenance papers were not found in full text: Büttcher–Clarke–Lushman SIGIR 2006, and Lester–Zobel–Williams IPM 2006.
- **The options section is my inference.** It was not reviewed by anyone else.
- **Not seen by the verifier in any source:** all figures of P1, P2 and P7, and the abstract figures of P13.

## How this was checked

**By the second session,** in its own words:

- Both researchers' notes (364 and 378 lines) were read whole by me.
- I matched five figures and quotes against the researchers' saved text extracts of the papers. They were:
  - P2: "Each term is its own ID"; 492 GB; 3,032 runs; 263 min.
  - P12: "well-ordered and non-overlapping"; 517 and 9,491 min; "8.0 hours to 9.8 hours".
  - P5: "100MB"; "gradual compression degradation".
  - P7: "ordinally assigned"; hash order.
- A separate page reader re-fetched four library source files, and all four claims matched:
  - Lucene: 16.0 MB, 1945 MB, the 2048 MB error text.
  - Tantivy: the single-thread sentence.
  - Xapian: the 10000 default and the FIXME.
  - Lucene TieredMergePolicy: the non-adjacent note and 5 GB.
- I did not re-read the remaining sources myself.

**By the verifier:** see the [Test of S8-T78](../../tasks/S8-T78.md#test-verifier-31-dec-2026).
