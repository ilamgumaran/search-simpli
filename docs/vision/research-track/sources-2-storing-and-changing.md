# S8-T14, research 2: storing and changing an index

*Researcher two of three for [S8-T14](../../tasks/S8-T14.md), 24 December 2026. The text below stands as the researcher wrote it; only paths outside the repository were changed: the programs' new places are named, and where a sentence says they are not in the repository, that was so when it was written; two things that were never brought in are marked so. This line was added.*

Researcher two of three. Model: claude-opus-5-6. 24 December 2026.

**How to read this.** "Whole", "part" and "abstract" say how much of a source was read here. "P" means peer reviewed, "pre" a preprint or technical report, "ind" an industry source (documentation, source code, or a vendor's own measurement). Figures from the repository are marked *repo*. Figures from my own small model are marked *model*: they are arithmetic on invented data, not measurements of the engine.

## The short answer

1. **On a phone, two parts are enough: one immutable base and one small delta that is rewritten whole.** In my model of the phone shape (1,700 read files, 2.9 KB of index per file, one file changed per publish), the text part falls from 4.93 MB per change to about 0.17 MB with two parts and about 0.09 MB with up to eight segments. The step from one part to two takes nearly all the gain. Creating and renaming a few files already costs up to about 24 KB each on Apple systems by Apple's own figures, so the last 0.08 MB is about the size of the file-system overhead.
2. **The size at which the delta is folded matters more than the number of segments.** The rule prototyped for the waiting list (fold above the larger of 1,024 entries and an eighth of all entries) would be a poor rule for text: 1.69 MB per change against 0.17 MB with a square-root rule, in the same model.
3. **The publish has an ordering gap on Apple systems after a power cut.** It relies on plain `fsync` between the section files and `MANIFEST`. Apple's page says that after plain `fsync` later writes may be present while earlier ones are not. The checksums would detect the damage, but the old generation may already be pruned, and the cost is a full re-index. The repository records this as an open question; the sources read here give it an answer that costs little to test.

## 1. Related work

### 1a. Text indexes that change

| Work | Date, venue, kind, read | Assumptions | Reported result | Data | How it counted | Could be repeated here | Difference from this design |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [Lester, Moffat, Zobel, Fast on-line index construction by geometric partitioning](https://web.archive.org/web/2010/http://goanna.cs.rmit.edu.au/~jz/fulltext/cikm05lmz.pdf) | 2005, CIKM, P, part | Appends only, magnetic disk, 200 MB buffer, one CPU | About 4 times less build time than re-merge at 100 GB. Last gigabyte: about an hour against 9 minutes. Query overhead at most 20 % with 2 partitions, about 40 % at worst with 4 | wt100g web text, 10,000 log queries | Elapsed time, modelled operations | The two-partition shape: yes. The seek costs: no, no disk | No deletes, no exact counts after a delete, no crash model |
| [Büttcher, Clarke, Indexing time vs. query time trade-offs](https://cs.uwaterloo.ca/research/tr/2005/UW-CS-2005-31.pdf) (UW report CS-2005-31) | 2005, technical report, pre, part | Desktop and file-system search, updates with deletes, 256 MB buffer, disk | Logarithmic merge 35 % slower than never merging at zero queries. Immediate merge predicted best only above 0.024 queries per update. Rebuilding once half of the postings are garbage is safe for most loads; eager clean-up "usually not rewarded" | TREC 4 and 5, TREC Genomics (about 4.6 million documents) | Time | Yes, on Mac | Counts time, not bytes. A phone may prefer the reverse, since wear is the scarce thing |
| [Margaritis, Anastasiadis, Incremental text indexing](https://csl.cse.uoi.gr/wp-content/uploads/margaritis-tweb2014.pdf) (author copy) | 2014, ACM TWEB, P, part | Up to 1 TB, magnetic disk | Selective merging: I/O part of build 2.0 to 2.4 times less, whole build 21 to 24 % less | Three web sets, GOV2 among them | Time, I/O | Not usefully | Deletes left to future work |
| [Nepomnyachiy, Suel, Efficient index updates for mixed update and query loads](https://research.engineering.nyu.edu/~suel/papers/update.pdf) | 2016, IEEE Big Data (venue from a search result), P, part | Index larger than memory, updates and queries mixed | Merge only when the expected gain exceeds the cost (rent-or-buy) often beats fixed policies, with little book-keeping | GOV2 (25.2 million pages) | Simulated disk seeks and time | The rule: yes, in a model | Needs query statistics for each term |
| [Moffat, Mackenzie, Efficient immediate-access dynamic indexing](https://arxiv.org/abs/2211.06030) | 2023, Information Processing & Management, P, large part (author version) | All in memory, 512 GiB server, append only | 1.86 to 2.1 bytes per posting while still open for writing, against 1.08 to 1.80 static. Mean conjunction 8.53 ms, 4.08 after collation. | WSJ, Robust04, Wikipedia (about a billion postings) | Bytes, time | Yes on Mac | "We have not considered document deletions nor updates." No persistence. |
| [Asadi, Lin, Fast incremental inverted indexing in main memory](https://arxiv.org/abs/1305.0699) | 2013, pre, abstract and introduction | In memory, web scale | Small groups of linked list segments query as fast as contiguous lists | Web collections | Time | Yes | Memory only |
| [Anciaux, Lallali, Sandu Popa, Pucheral, A scalable search engine for mass storage smart objects](https://web.archive.org/web/2016/http://www.vldb.org/pvldb/vol8/p910-anciaux.pdf) | 2015, PVLDB, P, large part | 5 KB of memory, SD-card flash, inserts and deletes | Write-once parts merged by eight, last level by three. Insert 0.33 s against 30 s for a classic index. Query 0.18 s against 0.07 s. A blocking merge can take 393 s. Queries less than 16 % slower with half the documents deleted. 45 to 55 % of deletes are never absorbed; the index is up to 40 % larger | 27,000 desktop documents and a synthetic set | I/Os, time | Yes, the merge schedule in a model | A delete is a compensating entry, so scores stay right. **Closest published match for exact counts after a delete on flash.** No crash oracle found in the parts read |
| [Krüger and others, Fast updates on read-optimized databases](https://arxiv.org/abs/1109.6885) | 2011, PVLDB, P, part | Column store in memory, many cores | Compressed main plus uncompressed delta; merge up to 30 times cheaper. States the trade plainly: small delta, frequent merges; large delta, slower reads | 12 customer systems, synthetic | Cycles, time | The trade: yes | Tables, not text |
| [Pound and others, MicroNN](https://arxiv.org/abs/2504.05573) | 2025, pre by a vendor (Apple), part | On the device, about 10 MB of memory, inserts and deletes | Delta store scanned by every query, flushed by a rebuild. Incremental flush does under 2 % of a full rebuild's I/O. Vendor reports use in production | Public vector sets, one internal | Memory, time, database operations | The shape: yes | Vectors, not text. Crash safety is SQLite's log |
| [Icing, the engine under Android AppSearch](https://android.googlesource.com/platform/external/icing/+/refs/heads/main/icing/index/lite/lite-index.h) | Source on main, ind, headers in part | A phone, small documents, one writer | No figures. "Lite" index changed in place, merged into a compact main index at 1 MiB by default. The source warns that a low limit means more delay and "flash wear", a high one more memory and slower queries | none | none | **Yes: it ships on Android** | Lite part is mapped and changed in place, "more possibility for corruption" but always detected; then rebuilt from a document log |

### 1b. Engines and merge policies

| Work | Kind, read | What it says | Meaning here |
| --- | --- | --- | --- |
| [SQLite FTS5 documentation](https://www.sqlite.org/fts5.html) | ind, relevant sections whole | Each commit adds a segment. `automerge` 4, `crisismerge` 16 (merged at once, may be long). A query reads every segment. Deleting from an external-content table needs the original text, or results become unpredictable | The nearest baseline in small tools. Same need as ours for the removed text |
| [McCandless, Visualizing Lucene's segment merges](https://blog.mikemccandless.com/2011/02/visualizing-lucenes-segment-merges.html) | 2011, ind, own measurement, whole | Write amplification 6.19 for appends, 13.6 to 14.5 with frequent refresh and updates | "Under 10" is not a loose target |
| [Lucene's handling of deleted documents](https://www.elastic.co/blog/lucenes-handling-of-deleted-documents) | 2015, ind, own measurement, whole | Deleted share hovers at 35 to 60 % under random replacement. Half deleted costs 18 to 46 % of query rate. Counts still include deleted documents | Marks cost queries. Uncorrected counts move at each merge |
| [Lucene TieredMergePolicy](https://github.com/apache/lucene/blob/main/lucene/core/src/java/org/apache/lucene/index/TieredMergePolicy.java) | ind, source, part | Floor segment 16 MB, 8 segments per tier, 20 % deletes allowed | The phone's whole read index (4.7 MB, *repo*) is below one floor segment |
| [Tantivy architecture](https://github.com/quickwit-oss/tantivy/blob/main/ARCHITECTURE.md) and its log merge policy | ind, part | Made for updates "in large batches". Default ignores deletes when merging; the source calls that not very sensible | A policy made for logs and servers |
| [Luo, Carey, LSM-based storage techniques: a survey](https://arxiv.org/abs/1812.07527) | 2019, survey, P as far as I know (arXiv version), part | Levelling lowers read cost, tiering lowers write cost | Vocabulary |
| [Sarkar and others, LSM compaction design space](https://vldb.org/pvldb/vol14/p2216-sarkar.pdf) | 2021, PVLDB, P, part | Ten strategies. Tiering suits heavy updates but has long tails. Deleting promptly costs 18 to 35 % more data moved | Fixed numbers are not portable |
| [Sarkar and others, Lethe](https://arxiv.org/abs/2006.04777) | 2020, SIGMOD, P, abstract and introduction | A bound on how long a delete may linger costs 4 to 25 % more writes | Matters if erasure must be physical |
| [Dayan and others, Monkey](https://cs-people.bu.edu/mathan/publications/sigmod17-dayan.pdf) | 2017, SIGMOD, P, abstract and introduction | Merge policy, buffer and filters can be tuned by a formula | Supports a rule computed from sizes |
| [Lu and others, WiscKey](https://www.usenix.org/conference/fast16/technical-sessions/presentation/lu) | 2016, FAST, P, abstract and introduction | Keep large values out of the merge. Cites I/O amplification of 50 times or more in usual trees | Argues for keeping passage text out of merges |
| [Mathieu and others, Online Bigtable merge compaction](https://arxiv.org/abs/1407.3008) | 2015, pre, part | With at most K files, a rent-or-buy rule is K-competitive and no deterministic rule does better | For two files the rule is simple and has a proof |

### 1c. Crash safety

| Work | Kind, read | What it says | Meaning here |
| --- | --- | --- | --- |
| [Pillai and others, All file systems are not created equal](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/pillai) | 2014, OSDI, P, part | 60 weaknesses in 11 applications; 27 came from calls persisted out of order. Six Linux file systems differ | Test the order, not only kills |
| [Rebello and others, Can applications recover from fsync failures?](https://www.usenix.org/conference/atc20/presentation/rebello) | 2020, USENIX ATC, P, part | After a failed `fsync`, ext4, XFS and Btrfs mark pages clean, so retrying proves nothing. All five applications studied had a failure | A failed sync must abandon the new files, never retry them |
| [Mohan and others, CrashMonkey and ACE](https://www.usenix.org/conference/osdi18/presentation/mohan) | 2018, OSDI, P, part | Most reported bugs need three or fewer operations. 10 new bugs, among them lost or doubled renames in Btrfs | A small exhaustive test is worth having |
| [Apple, fsync(2)](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/fsync.2.html), and the same page with `fcntl(2)` on this Mac | ind, whole (`fcntl` in part) | After `fsync` the drive may reorder: "later writes may be present, while earlier writes are not. This is not a theoretical edge case." `F_BARRIERFSYNC` promises order, not durability, and is described for exactly two phases over a set of files | See candidate 2 |
| [Apple, Reducing disk writes](https://developer.apple.com/documentation/xcode/reducing-disk-writes) | ind, whole | Creating or deleting a file: 8 KB of metadata. Rename: up to 16 KB. "Most apps can use F_BARRIERFSYNC." The system reports apps that write too much in 24 hours; no threshold is given | File count is a cost of its own |
| [Apple developer forum, rename on APFS](https://developer.apple.com/forums/thread/849633) | October 2026, ind, a reply by an Apple engineer, read through a summary | To be sure changes are committed, use `F_FULLFSYNC`; no strong promise beyond that. The question about directories was not answered | Whether a directory sync orders renames is **not documented** |
| [Linux, ext4](https://docs.kernel.org/admin-guide/ext4.html) | ind, options read | In the default mode a new file's data reaches disk before the rename over an old name is committed | Weaker need there; we sync anyway |
| [Linux, F2FS](https://www.kernel.org/doc/html/latest/filesystems/f2fs.html) | ind, options read | Default `fsync_mode=posix` is "light"; `strict` behaves like ext4 and XFS | Android phones may use either file system. A test on ext4 does not speak for F2FS |
| [Jeon, Crash-consistent checkpointing on macOS/APFS](https://arxiv.org/abs/2511.18323) | 2025, pre, abstract only | File sync costs 57 to 108 % over none; adding directory sync 84 to 571 %. A checksum guard found 99.8 to 100 % of damage | A cost range, one author, not reviewed |
| [SQLite, Atomic commit](https://www.sqlite.org/atomiccommit.html) and [write-ahead logging](https://www.sqlite.org/wal.html) | ind, part | Offers `fullfsync` for Macs and warns it is slow | Same trade |

### 1d. Flash, cloning, mapping, compact structures, object storage

| Work | Kind, read | What it says | Meaning here |
| --- | --- | --- | --- |
| [Zhang and others, Flash drive lifespan *is* a problem](https://doi.org/10.1145/3102980.3102988) | 2017, HotOS, P, large part | An ordinary app can wear out a phone's storage in days to weeks. At most 992 GiB of small random rewrites per 10 % of life on an 8 GB chip. F2FS needed about half of that volume | Wear is real, but see the sum in section 2 |
| [Kim and others, Revisiting storage for smartphones](https://www.usenix.org/conference/fast12/revisiting-storage-smartphones) | 2012, FAST, P, abstract and parts | Storage choice alone changed application times by 100 to 300 % | Phones differ widely |
| [Jeong and others, I/O stack optimization for smartphones](https://www.usenix.org/conference/atc13/technical-sessions/presentation/jeong) | 2013, USENIX ATC, P, part | SQLite and ext4 each keep a journal, so writes multiply. F2FS and other changes gave 39 to 157 inserts per second | One sync of a small change is not small |
| [Lee and others, F2FS](https://www.usenix.org/conference/fast15/technical-sessions/presentation/lee) | 2015, FAST, P, part | Up to 3.1 times faster than ext4 in one test, 2 times for SQLite | Random writes are what it helps; ours are sequential |
| [Hahn and others, Decoupled defragmenter](https://www.usenix.org/conference/atc17/technical-sessions/presentation/hahn) | 2017, USENIX ATC, P, abstract and part | File fragments come back soon after a defragmentation on Android phones and can slow reads much | A point for whole files written once |
| [Wu and others, MedFS](https://www.usenix.org/conference/fast25/presentation/wu) and [Hwang and others, ZMS](https://www.usenix.org/conference/atc24/presentation/hwang) | 2025 FAST, 2024 USENIX ATC, P, abstracts and introductions | Deltas in the file system cut write traffic by 55.1 %; zoned storage cut write amplification 2.9 to 6.4 times | The layer below still amplifies; our count is a lower bound |
| [Zhan and others, How to copy files](https://www.usenix.org/conference/fast20/presentation/zhan) | 2020, FAST, P, abstract, introduction, conclusion | Usual copy-on-write is either too coarse to save space or too fine to keep locality | Clone then patch breaks up a base file over time |
| `clonefile(2)` on this Mac; [Linux FICLONERANGE](https://man7.org/linux/man-pages/man2/FICLONERANGE.2const.html) | ind, whole and part | Cloning is atomic on Apple; on Linux it works only where the file system supports it | Not a base for one format on all platforms |
| [Crotty, Leis, Pavlo, Are you sure you want to use MMAP](https://www.cidrdb.org/cidr2022/papers/p13-crotty.pdf) | 2022, CIDR, P, part (already filed in the repository) | Four problems: unsafe writes, stalls, error handling, poor speed when larger than memory | The first and hardest is absent for read-only files |
| [Leis and others, Virtual-memory assisted buffer management](https://www.cs.cit.tum.de/fileadmin/w00cfj/dis/_my_direct_uploads/vmcache.pdf) | 2023, SIGMOD (accepted version), P, part | Pointer speed with own eviction; about 20 times between `mmap` and asynchronous I/O on ten SSDs | Matters for servers with data larger than memory |
| [Pibiri, Venturini, Techniques for inverted index compression](https://arxiv.org/abs/1908.10598) | 2020, ACM Computing Surveys, P, part | GOV2: VByte 8.81 bits per integer, partitioned Elias-Fano 3.12, interpolative 2.94. Decoding 0.96, 0.76 and 5.06 ns | Gains are measured on lists of millions |
| [Brisaboa and others, Improved compressed string dictionaries](https://arxiv.org/abs/1911.08372) | 2019, CIKM, P, part | About 15 % of plain size for URIs, at roughly twice the look-up time of the fastest | Sets of 1.4 to 2 GB, 18 million strings and more |
| [Ferragina and others, Compressed text indexes](https://arxiv.org/abs/0712.3360) | 2007, pre, part | Text and index in 40 to 80 % of the text, but locating is 100 to 1,000 times slower than a plain suffix array | Substring search, no ranking by word |
| [Chockchowwat and others, Airphant](https://arxiv.org/abs/2112.13323) | 2021, pre, abstract and part | Fewer round trips to object storage: 13 to 300 ms, up to 8.97 times faster than Lucene there. Updates left to future work | Server only |

Some links are author or archive copies of the published paper; section 5 says more.

## 2. Settled, disputed, unmeasured

**Settled**

- Rewriting a whole index for a small change does not scale. A few parts fix it, at a query cost that grows with the number of parts (Lester; Büttcher; Anciaux; FTS5).
- The size of the delta trades write cost against read cost, and there is no free setting (Krüger; Icing's own comments; Monkey).
- Marks that are never cleaned cost queries: 18 to 46 % at half deleted in Lucene, under 16 % in Anciaux.
- Names are not enough for crash safety. Order must be forced, and a failed `fsync` must not be retried (Pillai; Rebello).
- A mapped file that never changes escapes the worst charge made against `mmap`.

**Disputed**

- *Merge eagerly or rarely?* Büttcher says eager clean-up seldom pays. Sarkar and Lethe pay 4 to 35 % more writes for it on purpose. Lucene now allows 20 % deleted. The answers count different things: time, wear, or promptness.
- *How much do marks cost?* Lucene's 18 to 46 % and Anciaux's 16 % come from different loads and cannot be joined.
- *Does a flash-friendly file system reduce wear?* Lee and Jeong show it faster. Zhang found that it doubled the device writes of 4 KB synchronous writes.
- *Which file system?* Forum statements about APFS go no further than `F_FULLFSYNC`; the same vendor's guide says most apps can use the cheaper barrier.

**Nobody seems to have measured**

After the searches in section 5, I found no published work that reports any of these for a text index on a phone:

- bytes written per small change, with the file system's own share separated out;
- the size at which a second part begins to pay, below 10 MB;
- the cost of keeping counts exact through marks, against leaving them high until a merge;
- rename order on APFS under a real power cut;
- an older library version writing into a newer index. The published crash models read here all assume one version of the program.

**A sum about wear, so that nobody overstates it.** 24.4 MB per change (*repo*) at 50 changes a day is about 1.2 GB a day. Zhang's 992 GiB per 10 % of life, on an 8 GB chip of 2017 and for small random writes, would last over two years at that rate, so over twenty years for the whole life. That chip and load are not today's phone, so this is a sense of scale only. **Time, heat, and Apple's reports of heavy writing are better arguments than wear.** The changes per day are my assumption; nobody has counted them.

## 3. HYP-2, as far as the literature goes

HYP-2 asks for a small bounded delta, searchable at once, beside a compact immutable base.

**Verdict: the shape is well supported and it is not new.** What the sources do not supply is the combination this engine wants: exact counts, immutable files on both sides, phone sizes, and a stated crash test. I found no published work that evaluates those together, after the searches in section 5.

| Design | Query cost | Memory | Bytes written | Code | Where it starts to pay | Crash oracle needed |
| --- | --- | --- | --- | --- | --- | --- |
| **Icing**: mutable lite part, compact main | Two parts, one tail sorted late | Lite part mapped | Not published. Main rewritten about once per MiB of changes | Two index formats | Vendor's choice: 1 MiB | Checksum on the lite part; else rebuild from the document log. The log is the truth |
| **MicroNN**: delta scanned whole | Grows with the delta | About 10 MB in all | Under 2 % of a full rebuild per flush | Little, on SQLite | Not stated | SQLite's log |
| **Lester, two partitions** | Up to 20 % on disk | One buffer | Square-root behaviour | One format, one merge | Seen at 100 GB; no small sizes | None given |
| **Anciaux**: many write-once parts | About 2.6 times the classic index | 5 KB | Each level rewrites once | Merge plus compensating entries | 27,000 documents with 5 KB of memory | None found in the parts read |
| **Lucene, Tantivy** | Grows with segments and marks | Per segment | 6 to 14 times what is added | Large | Floor of 16 MB in Lucene | Commit file names the segments |
| **FTS5** | Every segment read | Small | Not published | Large, but ready-made | Not stated | SQLite's log |
| **d3 of S6-T68** (*repo*), waiting list only | One more look-up | Same order as today | 5.2 to 5.5 MB against 19.6 at 60,000 waiting | 900 to 1,500 lines | Pays at 60,000 | Old or new `MANIFEST`; both parts checked by checksum |

### Where it pays: a small model

Each publish replaces files chosen at random. Each file has 2,900 bytes of index (*repo*: about 139 MB at 48,000 files; 4.7 MB of documents and lexical at 1,700). The model counts index bytes and one mark bit per file. It leaves out the state, `MANIFEST`, count corrections and file-system overhead. The scripts are `sim.py` (a first try, not used; not in the repository) and `scripts/research/delta_model.py` (was `sim2.py`).

**One file changed per publish, mean MB written (*model*)**

| Read files | Whole rewrite | Two parts, square-root fold | Two parts, d3's fold rule | Up to 8 segments |
| --- | --- | --- | --- | --- |
| 400 | 1.16 | 0.080 | 1.14 | 0.036 |
| 1,700 (the phone) | 4.93 | 0.167 | 1.69 | 0.093 |
| 4,000 | 11.60 | 0.257 | 1.56 | 0.187 |
| 17,000 | 49.30 | 0.533 | 3.13 | 0.515 |
| 48,000 | 139.20 | 0.899 | 8.65 | 0.573 |
| 170,000 | 493.00 | 1.702 | 27.89 | 0.679 |

**Fifty files changed per publish, mean MB written (*model*)**

| Read files | Whole rewrite | Two parts, square-root fold | Up to 8 segments |
| --- | --- | --- | --- |
| 1,700 | 4.93 | 1.09 | 0.93 |
| 17,000 | 49.30 | 3.67 | 1.65 |
| 48,000 | 139.20 | 6.21 | 2.79 |
| 170,000 | 493.00 | 11.71 | 4.48 |

**The square-root rule.** With N read files and k changed per publish, fold when the delta holds about √(2·N·k) files. A delta that is rewritten whole costs half its size per publish on average, and the fold costs the whole base once per cycle; the rule makes the two equal. Lester's two-partition case has the same shape.

What the model says, and does not:

- Two parts stay under the design's target of 1 MB per change up to roughly 59,000 files, for one file at a time. For fifty at a time they already pass 1 MB at the phone's 1,700.
- Segments lead by more than twice for batches from about 17,000 files, for single changes from about 170,000, and at the very small 400 files, where the amounts are tiny.
- **The design's target "bytes written per byte changed under 10" is missed by both** when files change one at a time: about 57 for two parts and 32 for segments at the phone shape. A count of MB per change, or per day, is the fairer gate.
- The worst single publish is still a whole rewrite of the base, for either design. Two parts do this about 17 times in 1,000 publishes at the phone shape.
- The segment policy is my reading of the design's rules. A better one would do better.
- The waiting list is not in the model. At the phone shape it is still the larger part of a change (6.7 MB in ds with short records, *repo*, by arithmetic). **A text delta before d3 or its like would hardly be seen on the phone.**

**The crash oracle for this engine**, whichever shape is chosen:

1. After a crash at any step, `ss_open` gives the answers of the old or of the new generation, equal bit for bit to a fresh index of that content.
2. The state read is one that some publish wrote. Mixed states: 0.
3. The files a surviving `MANIFEST` names are all there and pass their checksums. This must hold with **sync order loosened to what each platform promises**, not only for a killed process.
4. After an older library has written, the next open finds a whole index or refuses it, and never joins an old base to a new delta. The delta should carry the checksum of the base it belongs to.

## 4. Candidates, in the order I would try them

### C1. A two-part text index with a computed fold (try first)

- **Already in the design?** In pieces. `design/small-writes.md` step 2 draws up to 8 segments; d3 of S6-T68 is this shape for the waiting list only. Two parts as a limit, and a computed fold, are in neither. It would be a cut-down of tasks G1 to G3.
- **Mechanism.** One base, one delta, marks with exact corrections on the base. The delta is written whole each time, so there is one merge, one fold, and no policy with four rules.
- **Smallest test that could refute it.** Extend `tests/test_vision_retention_model.py`'s style of model, or `scripts/research/delta_model.py`, with the real sizes of sections, the corrections and the file overhead. No engine code. Then, only if it passes, a prototype that opens two indexes made by today's builder and joins them, to time the search.
- **Baseline.** Whole rewrite after B1 and B2; the 8-segment design; FTS5 through `scripts/fts5_comparator.py`.
- **Data.** Invented, from `scripts/gen_phone_shape.py` and `scripts/gen_heavy_tail_corpus.py`. Sizes 400, 1,700, 17,000 and 48,000. Batches of 1 and 50.
- **Pass.** Text bytes per single-file change at least 5 times below the whole rewrite at 1,700 files, all overhead counted; answers equal bit for bit after 1,000 random changes; no mixed state in the crash model. The factor 5 is my proposal: the model shows 30 without overhead.
- **Stop.** Corrections and overhead bring the gain below 3 times at 1,700 files, or the gain cannot be seen in the whole change because the waiting list hides it. For search time no mark can be set yet: the design's 15 % is for 8 segments and unmeasured. **Pilot to set it:** time the existing question set on one index and on the same content split in two, on the Mac and one phone.
- **What would be new.** Not the shape. At most: measured bytes and crash states for exact-count text search in this size range. Closest: Icing, Lester, Anciaux.
- **Why first.** It can be refuted for the price of a model, it decides whether G2 and G3 need be built for phones, and it settles the wrong fold rule before anyone copies it.

### C2. A barrier at the publish's two order points on Apple

- **Already in the design?** No. `docs/publication-recovery.md` says `F_FULLFSYNC` is not used and leaves the question to the maintainer. `F_BARRIERFSYNC` is not mentioned in the vision pages, the task pages or the Zig source that I searched.
- **Mechanism.** Sync each new file, then issue one barrier before the `MANIFEST` rename, and one before pruning old files. That makes "sections before `MANIFEST`" and "`MANIFEST` before deletion" true at the drive.
- **Smallest test.** (a) A model that replays the publish's calls and lets any two writes swap unless a barrier stands between them, in the manner of ALICE and CrashMonkey. It should show a bad state with today's calls and none with barriers. (b) A timing of 200 publishes with `fsync`, barrier and `F_FULLFSYNC`, on the Mac and the iPhone.
- **Baseline.** Today's plain `fsync`.
- **Data.** Invented phone shape.
- **Pass.** 0 states where neither generation is whole; median publish time at most 10 % longer. The 10 % is a proposal, not a measured need.
- **Stop.** The model shows no bad state today, or Apple's rules do not cover renames. **The second is likely to stay open:** the `fcntl` page speaks of file descriptors, and the engineer's reply did not settle directories. Without a statement or a power-cut test the result is "better ordered", not "proven".
- **A cheaper part that needs no barrier:** never prune the last generation in the same publish that replaces it. The retention rules may already cover this; it should be checked with the loosened model.
- **What would be new.** Nothing in the method. A published APFS result under power loss was not found.

### C3. Exact corrections or a scan: the price of removal marks

- **Already in the design?** Yes: kind 17 in `design/small-writes.md`, unmeasured. Its author calls the corrections the weakest point.
- **Mechanism.** Corrections keep counts equal to a fresh index. Their size follows the number of different words in removed passages.
- **Smallest test.** A script that reads one built index, removes files at random and adversarially (the largest file, 100 times), and counts correction bytes and the time to apply them at open.
- **Baseline.** Uncorrected counts as in Lucene, and the compensating entries of Anciaux.
- **Data.** Invented prose (`scripts/gen_prose_corpus.py`) and heavy-tail. A public second set only if needed, with its licence checked first.
- **Pass.** At 20 % removed, corrections under 5 % of the base's lexical bytes. **Stop.** Over 20 %, which would mean the fold should come earlier than the 20 % rule. Both numbers are proposals.
- **What would be new.** A measured price for exact scores. Closest: Anciaux.

### C4. Fold by accumulated cost instead of fixed numbers

- **Already in the design?** No. The design has fixed first values: 8 segments, 20 %, factor 10.
- **Mechanism.** Keep one counter in the state: extra bytes written because the delta exists. Fold when it reaches the cost of a fold. This is the rent-or-buy rule of Nepomnyachiy and Mathieu. It needs neither N nor k in advance.
- **Smallest test.** One more policy in the C1 model, over steady, bursty and "one large import" loads.
- **Baseline.** The square-root rule with k known, and d3's rule.
- **Pass.** Within 1.5 times of the best fixed rule for every load. **Stop.** Worse than the square-root rule on two of three loads; then use the simpler one.
- **What would be new.** Nothing. It is a known rule in a small place.

### C5. Do not build many-level merging for phones

- **Already in the design?** The design defers it behind a trigger. This gives a reason to keep it there.
- **Why.** The phone's read index is below one of Lucene's floor segments. In the model, segments save 0.07 MB more than two parts at 1,700 files.
- **Would change my mind.** C1 fails its pass mark; or a real library with batches of about 50 files at 17,000 files or more; or copies must be sent as segments (phase 7).

### C6. Do not replace the front-coded dictionary or varint lists for space alone

- **Already in the design?** The dictionary is front-coded in tables of 64 terms, and lists cost about 2.7 bytes per posting (*repo*).
- **Why.** Elias-Fano and the best dictionaries win on collections thousands of times larger. Lexical data is 1.26 MB of a 24.4 MB change, so halving it saves about 2.6 %. The FM-index loses 100 to 1,000 times in locating and ranks nothing.
- **Smallest test, if anyone disagrees.** Recode the lists of one built index offline and count bytes; no reader needed. **Pass:** whole index at least 15 % smaller. **Stop:** below 5 %.
- **Fair limit.** Large servers are a different case and this does not speak for them.

### C7. Do not build on cloning, and do not map a file that is then changed

- **Already in the design?** Kept files (B2) reach the same end by name. A clone was tried and used only 16 KiB on APFS (S7-T3a), and cloning small sections saved only 0.47 MB (S6-T58).
- **Why.** Linux offers it only on some file systems, so there would be two write paths. Patching a clone breaks up the file. Icing's mutable lite part is faster to change, but its own source accepts corruption as a possibility and leans on a document log this engine does not have.
- **Would change my mind.** The kept-files design failing on Android for a reason that a clone would not share.

## 5. Limits of this work

**Not found or not opened**

- Refused or failed: Lester, Moffat and Zobel in TODS 2008 (abstract page only, seen through a summary; not used for figures); Büttcher, Clarke and Lushman, SIGIR 2006; Ottaviano and Venturini, Partitioned Elias-Fano, SIGIR 2014 (its figures here come from Pibiri); Dostoevsky, SIGMOD 2018; two further Apple forum threads. None is cited for a result.
- Apple's threshold for the write report. Search results quote forum logs of 1,073.74 MB in 24 hours and other values. I did not open those pages, so do not rely on the number.
- Whether F2FS or ext4 is used by any given phone; nothing about particular models was checked.
- Papers found in results and not opened: OzoneKV and SQLiteKV, both LSM stores for mobile devices. The next reader should start there.
- I took no timing and wrote no engine code. I did not measure the barrier, because other work may be timing on this Mac.

**Searches** (none named the project): immediate-access dynamic indexing; Lester, Moffat, Zobel and geometric partitioning (twice); Icing lite and main index; Anciaux scalable search engine; Büttcher hybrid index maintenance; Margaritis incremental text indexing; `F_BARRIERFSYNC` and disk writes; Monkey and Dostoevsky; mobile on-device full-text index with flash writes; Apple's disk-write exception; Krüger delta merge; base plus delta with exact BM25 counts and crash recovery; F2FS rename order and `fsync_mode`; Nepomnyachiy and Suel; LSM trees at small sizes on mobile; APFS power loss and rename order.

**Files read, where the link is not the file.** Krüger, Pibiri, Ferragina, Moffat, Brisaboa, Luo, Lethe and Mathieu were read as arXiv versions. USENIX papers were read as the PDF behind the linked page. The text of every paper read is kept in the researcher's own folder, not in the repository. Some sites refuse automated readers (USENIX for one page, VLDB for several), so a link checker may report them as broken.

**Repository pages read whole.** `docs/tasks/S8-T14.md`; the evidence product design brief of 24 December; `docs/vision/design/store.md` and `small-writes.md`; `docs/vision/writes-at-scale.md`; tasks B1a, B1b, B1c, B2, G1, G2, G3, G4; the five-year evidence files B and C.

**In part.** Five-year durability (choices 1 to 16); S6-T39, S6-T48, S6-T58, S6-T68; the measured baseline; lexical segment format v4; decisions; open questions; the Luxir learnings; five-year evidence A; `docs/publication-recovery.md`; `publication.zig`.

No tracked file was changed.
