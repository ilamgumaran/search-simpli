# Theme C: hardware, platforms, language, interfaces, outside rules

Evidence for a five-year judgement (to the end of 2031). Gathered 24 December 2026 by claude-opus-5-6. Evidence only; the judgement is the author's.

**Marks.** **[page]**: I opened the page. It was usually read through a tool that answers questions about a page, so a quotation may carry small errors; check it before reprinting. **[search]**: known only from a search engine's summary of the page; good enough to point, not to decide. **[memory]**: from memory, not confirmed. *Inference* and *Forecast* are labelled. "Undated" means the page showed no date; I read it on 24 December 2026.

## Summary: the findings that matter most

1. **Zig has moved past the version the design uses.** 0.17.0 (2 October 2026) and 0.17.1 (early November) are out, 0.18 is in development, and no 1.0 date was found. 0.17 changes `@bitCast` in a way that can break code *without a compile error*. **Strong.**
2. **Zig's best-known large user left.** Bun 1.4 (20 August 2026) is the first stable Bun in Rust; its author names memory-lifetime bugs as the reason. TigerBeetle and Ghostty remain, and Ghostty's library reached a stable C interface in November. **Strong** on the facts, **weak** on what they mean for another project.
3. **Platforms now ship search over an app's own content, with a language model attached:** Apple's `SpotlightSearchTool` (June 2026), Microsoft's App Content Search, Google's embedding API with AppSearch. **Strong.**
4. **No platform embedding model can be counted on.** Google's is an alpha in a preview programme, Microsoft's semantic part needs an NPU and the stable API a token, Apple's models are downloaded on demand and may be unloaded. **Strong** for Google and Microsoft, **moderate** for Apple.
5. **Android 17 limits each app's memory by the device's RAM, and gates the local network behind a run-time permission** for apps that target it. The first fits a small held memory and mapped files; the second lands on instances that search together at home. **Strong.**
6. **Memory got dear.** TrendForce sees DRAM contract prices rising into 2027 and falling from 2028. An index mostly on flash suits this. **Moderate** (one forecaster, though the leading one).
7. **NIST's final transition report (27 October 2026) deprecates all quantum-vulnerable signatures after 2030 and disallows them after 2035**, by secondary accounts including Ed25519, which the 2024 draft had spared the 2030 step. **Moderate**: existence confirmed at NIST, dates only from others.
8. **Lexical search on a GPU is no longer hypothetical.** Two 2026 preprints give exact top-k from an inverted index on a GPU, for large batches. Products still use GPUs only to build vector indexes. **Moderate.**
9. **MCP is the common tool interface, under a foundation, and it still breaks things:** the July 2026 version dropped the handshake and sessions, and local servers are planned to change transport. It now has a twelve-month deprecation rule. **Strong.**
10. **Android lets only privileged system assistants call other apps' functions**, and Windows runs packaged tool servers in a separate session without the user's files by default. "Expose a tool and any agent can use it" does not hold on phones. **Strong** for Android, **moderate** for Windows (page a year old).
11. **Same bits everywhere is a known, working practice**, with the rules the design already has (no fused multiply-add, own transcendental functions). WebAssembly's relaxed SIMD goes the other way by design. **Moderate.**
12. **EU duties now bite, mostly on whoever sells.** Vulnerability reporting for manufacturers has run since 11 September 2026; open-source stewards follow on 11 December 2027. **Strong** on dates.

## 1. Phones and personal computers as hosts

**Memory and storage**
- TrendForce projected average smartphone DRAM of 8.5 GB in 2026, up 10 %, partly because the smallest models disappear. It put memory at 30 to 40 % of a phone's parts cost, against 10 to 15 % historically. Another report, citing TrendForce, says 2026 phones would carry *less* RAM, with more 4 GB models ([iConnect007, Q2 2026](https://iconnect007.com/article/150033/mobile-dram-contract-prices-continue-rising-in-2q26-pressuring-smartphone-production/150030/aep); [Neowin](https://www.neowin.net/news/rising-memory-prices-feared-to-shake-up-global-smartphone-shipments/)) [search]. **The two disagree.** One is an average, the other the cheap end; both can be true.
- iPhone 18 Pro: 12 GB as found in developer tools, the same as the year before; the base iPhone 18 is expected at 9 GB in spring 2027 (an analyst's forecast) ([MacRumors, 9 Sept 2026](https://macrumors.com/2026/09/09/iphone-18-pro-and-pro-max-ram/); [26 June 2026](https://macrumors.com/2026/06/26/iphone-18-9gb-ram/)) [search].

**Platform models**

| Platform | What an app gets | Can an app count on it? |
| --- | --- | --- |
| Apple | A language model through Foundation Models; any other model through the same protocol; **Core AI**, new in 2026, runs an app's own models ([WWDC26 iOS guide](https://developer.apple.com/wwdc26/guides/ios/), June 2026 [page]). Embeddings: `NLContextualEmbedding`, whose assets are requested and downloaded ([Apple](https://developer.apple.com/documentation/naturallanguage/nlcontextualembedding), undated [search]) | Not without a check. One developer reports an older sentence embedding returning nil on physical iOS 27 devices [search, anecdote]. No embedding model was found in Core AI's material |
| Google | ML Kit Embedding API with **EmbeddingGemma 2**: 768 dimensions, optionally 128, 256 or 512; at most 256 tokens; text and images ([ML Kit](https://developers.google.com/ml-kit/genai/embedding/android), undated [page]) | **No.** "offered in preview, and is not subject to any SLA or deprecation policy"; version 1.0.0-alpha2; the account must join a preview programme |
| Microsoft | App Content Search makes and stores embeddings itself and hides them ([Microsoft Learn, 13 Nov 2026](https://learn.microsoft.com/en-us/windows/ai/apis/app-content-search) [page]) | Lexical matching broadly, semantic only on supported NPU devices [search]; the stable API is a Limited Access Feature that needs a token [page] |
| Samsung | A Personal Data Engine that keeps personal data encrypted on the device for Samsung's own features ([Samsung](https://www.samsung.com/us/apps/one-ui/), undated [search]) | No developer interface found |
| Qualcomm | Not researched separately | |

- Reach: Gemini Nano was on "over 140 million devices" in April 2026 ([Android Developers Blog, 2 Apr 2026](https://android-developers.googleblog.com/2026/04/AI-Core-Developer-Preview.html) [search]). *Inference:* a small share of the billions of Android phones in use.
- **Model change is a stated cost.** Google: "You must reindex your AppSearch database whenever you update the embedding model"; model metadata carries a deprecation and a shutdown date [page].
- AICore sets per-app quotas, including a daily kind. The embedding API may run in the background; Google advises charging and idle ([ML Kit GenAI](https://developers.google.com/ml-kit/genai), undated [page]).

**Would look dated:** a design with room for only one vector model per index, or unable to tell which model made a vector; one that assumes ever more memory per phone.
**Would look right:** vectors supplied by the host, labelled with model and version, replaceable; word search complete without them.

## 2. Platform search services

- **Apple.** Core Spotlight has had meaning-based search of an app's own items since June 2024. In June 2026 came `SpotlightSearchTool`, by which a language model searches the app's index ([Core Spotlight updates](https://developer.apple.com/documentation/updates/corespotlight.md), July 2026 [page]). The session shows it on iOS, iPadOS, macOS and visionOS, over donated items or over files in the app's sandbox (`sources: [.files]`), with the model writing the query, and custom stages that can reorder results ([WWDC26 session 246](https://developer.apple.com/videos/play/wwdc2026/246/), June 2026 [page]).
  - Limits seen: the session gives no numeric limits, no direct control of ranking, no language list. Indexed text is stored in a form the model cannot read back, so the app must supply the full item again. The index is private and local; the models must be downloaded, run in the app's process and may be unloaded at any time ([Apple](https://developer.apple.com/documentation/corespotlight/building-a-search-interface-for-your-app) [search]).
  - Developers report semantic search returning the same as lexical, and body text not being found, on iOS 18 to 27 ([thread 793867](https://developer.apple.com/forums/thread/793867) [search]; the page refused me). Anecdotes, no Apple statement seen.
- **Google.** AppSearch stores text and vectors with a "model signature" so that vectors of different models are not mixed ([ML Kit](https://developers.google.com/ml-kit/genai/embedding/android) [page]; [search]). The embedding feature uses AppSearch 1.2.0-**alpha**01. AppSearch's own limits were not researched.
- **Microsoft.** App Content Search has lexical and semantic matching over text and images, returns only identifiers, and keeps the index in the app's folder. Its page says: "do not use this feature to index user data that may contain personal, confidential, or sensitive information" ([Microsoft Learn, 13 Nov 2026](https://learn.microsoft.com/en-us/windows/ai/apis/app-content-search) [page]).

*Inference.* None of the pages read promises the same results on two platforms, a stable or explained score, joined ranking across devices, or an exact place in the source as evidence. They do cover the simple case: "let people, or a model, find things in my app". So they shrink the need for an in-app engine there, and leave it where results must be equal, explained, cited, or joined between devices.

**Would look dated:** an in-app engine whose only offer is "search my notes on this phone".
**Would look right:** an engine beside the platform index, giving what the platform does not state; perhaps also feeding it, since that is how a system assistant finds an app's content.

## 3. Background work, files, energy

**Android**
- **Memory limits, all apps on Android 17:** "app memory limits based on the device's total RAM", aimed at "memory leaks and other outliers". A session ended this way is recorded as `MemoryLimiter:AnonSwap` ([Behaviour changes, all apps](https://developer.android.com/about/versions/17/behavior-changes-all), undated [page]). *Inference from that name:* anonymous and swapped memory is counted, clean mapped file pages are not. The page does not say so; it should be tested, and the tool `am memory-limiter` exists for it.
- **Local network, apps targeting 17:** the run-time permission `ACCESS_LOCAL_NETWORK`, "mandatory", or a system device picker in its place ([Apps targeting 17](https://developer.android.com/about/versions/17/behavior-changes-17) [page]).
- `dataSync` foreground services: 6 hours in 24 in the background, since Android 15 ([Timeouts](https://developer.android.com/develop/background-work/services/fgs/timeout) [page]). Jobs started from a foreground service must keep to job quotas, since Android 16 [search].
- **All-files access:** Play's policy lists on-device search as a permitted use, when the "core purpose is to search through files and folders across the device's external storage"; picking single files is not ([Play Console Help](https://support.google.com/googleplay/android-developer/answer/10467955?hl=en) [page]). *Inference:* a search app may ask; an app with a search feature probably may not.

**iOS**
- `BGContinuedProcessingTask` (iOS 26): begun by the person in the foreground, shown as a Live Activity that can be cancelled; the system may end it "abruptly", and first those that show little progress ([Apple](https://developer.apple.com/documentation/backgroundtasks/bgcontinuedprocessingtask) [page]). This is a new door for a first index build. No official iOS 27 change was found; developers report unreliable starts [search, anecdotes].
- Files outside the sandbox need a security-scoped bookmark and file coordination, and a provider may have removed the local copy, so a read can start a download ([Apple](https://developer.apple.com/documentation/uikit/providing-access-to-directories) [search]). File-provider extensions were said by Apple engineers to have 20 MB; that thread is about three years old ([forum 739839](https://developer.apple.com/forums/thread/739839) [search]).

**Direction** (*inference*): more tools for work a person started and can see, tighter bounds on memory and silent work, and a permission for each new surface.

**Would look dated:** an indexer that needs long unseen runs, or keeps large structures in its own memory.
**Would look right:** small resumable steps, progress reports, a memory budget set by the host, and "unreadable now" kept apart from "deleted".

## 4. Processors and equal bits

**x86.** Intel's manual lists AVX10.2 and APX for Nova Lake; reports say on both large and small cores, though they differ on 512-bit width ([Phoronix, Nov 2025](https://phoronix.com/news/Nova-Lake-Does-AVX10.2-APX); [TechPowerUp, 7 July 2026](https://www.techpowerup.com/350572/intel-nova-lake-to-feature-avx-512-on-both-p-cores-and-e-cores?cp=2)) [search]. I found no launch reviews by late December 2026. AMD's Zen 6 server chips launched on 22 July 2026 with up to 256 cores; matrix extensions called ACE are placed in the 2028 generation ([hwbusters](https://hwbusters.com/news/amd-launches-zen-6-with-epyc-venice-256-cores-on-tsmc-2nm/); [Tom's Hardware](https://www.tomshardware.com/pc-components/cpus/amds-venice-x-cpu-launches-in-2027-with-1152-mb-of-3d-v-cache-96-cores-and-5-15-ghz-boost-clock-zen-6-cpu-for-high-performance-computing-comes-with-major-pillars-of-venice)) [search].

**Arm.** SME2 is in recent iPhones, Macs and, by Arm's own page, "flagship Android phones"; earlier coverage still said "coming" ([Arm](https://arm.com/technologies/sme2) [search]). Google reaches it through KleidiAI inside its model libraries. SVE's length differs from chip to chip. Rust still holds SVE as a nightly experiment in its 2026 goals ([Rust project goals](https://rust-lang.github.io/rust-project-goals/2026/scalable-vectors.html) [search]). For Zig I found nothing on variable-length vectors.

**RISC-V.** RVA23, which includes vectors, is the baseline of Ubuntu 26.04; the SpacemiT K3 is among the first such chips ([Canonical](https://canonical.com/blog/spacemit-announces-availability-of-ubuntu-on-k3-k1-series), 2026 [search]). No phone or large server use was found.

**Equal bits: what others do**
- **Box2D** promises the same result across x64 and Arm with three compilers: fused multiply-add "must be disabled for cross-platform determinism", own `sinf`, `cosf`, `atan2f`, never fast-math ([box2d.org, Aug 2024](https://box2d.org/posts/2024/08/determinism/) [page]). A Rust port reports a bit-for-bit match with the C build on one test [search].
- A **C++ standards paper** asks for reproducible floating point in the language ([P3375R3, 2025](https://open-std.org/JTC1/SC22/WG21/docs/papers/2025/p3375r3.html) [search]).
- glibc 2.41 and 2.42 took several correctly rounded 32-bit functions from CORE-MATH ([Zimmermann and others](https://homepages.loria.fr/PZimmermann/papers/glibc242.pdf) [search]). *Inference:* the logarithm problem the project measured shrinks if libraries converge on one right answer; whether `logf` is among them I did not confirm.
- **The other way:** WebAssembly relaxed SIMD brings in "local non-determinism"; fused multiply-add and some integer dot products may differ by host ([proposal](https://github.com/WebAssembly/relaxed-simd/blob/main/proposals/relaxed-simd/Overview.md) [page]). A web build with this promise must avoid those instructions.

*Inference.* The new levels are mainly matrix and small-number instructions for models. For exact integer kernels they are one more kernel each. For a float sum with a fixed count of running sums (eight in the design), wider registers bring less, because the order is part of the promise. The design's list of levels stops at i8mm on Arm and v4 on x86: SVE2, SME, AVX10 and RISC-V vectors have no row.

**Would look dated:** a closed list of levels; vectors kept only as 32-bit floats under a fixed sum order while others use integer codes.
**Would look right:** integer kernels, one plain version as the definition, a self-check at start, an open list.

## 5. Servers and storage

- **Price.** TrendForce, 27 November 2026: DRAM contract increases narrow through 2027, may level off in the second half, and decline in 2028; its bear case starts the fall in the fourth quarter of 2027 ([TrendForce](https://trendforce.com/presscenter/news/20261127-13327.html) [page]). Flash: about 8 to 13 % up in the fourth quarter of 2026, then 20 to 25 % *down* by the fourth quarter of 2027 ([KitGuru](https://www.kitguru.net/components/memory/joao-silva/trendforce-forecasts-nand-flash-price-fall-starting-in-q1-2027/) [search]). *Forecasts, TrendForce's.* If both hold, flash gets cheaper against memory before 2031.
- **Object storage as the home of the index.** turbopuffer keeps vectors and a BM25 index on object storage with an NVMe cache: 874 ms median for a cold first query over a million documents, 14 ms when cached ([docs](https://turbopuffer.com/docs/architecture) [search], a vendor's figures). It relies on immutable files and an append log. *Inference:* the design's immutable files fit; "read in place from mapped memory" does not reach an object store without a copy to local disk or another way to read.
- **The case against mapped files.** Crotty, Leis and Pavlo ([CIDR 2022](https://db.cs.cmu.edu/mmap-cidr2022/) [search]): transaction safety, stalls no one can foresee, errors that arrive as signals, limited throughput when the data exceeds memory. Replies from the makers of LMDB ([Symas](https://www.symas.com/post/are-you-sure-you-want-to-use-mmap-in-your-dbms) [search]) and RavenDB ([Ayende](https://ayende.com/blog/196161-c/re-are-you-sure-you-want-to-use-mmap-in-your-database-management-system) [search]) dispute the conclusion. *Inference:* read-only immutable files escape the first point, not the others.
- **What a search engine does.** Lucene maps its index and gives the system hints per kind of data through `madvise` ([Elastic](https://www.elastic.co/search-labs/blog/lucene-and-java-moving-forward-together), undated [search]). Elasticsearch 9.1 added direct reads for *raw vectors only*: once these outgrew the cache, latency could rise about 100 times and push out the useful parts; with enough memory direct reads are much slower, so the option is off by default ([Elastic, 8 Aug 2025](https://www.elastic.co/search-labs/blog/knn-vector-search-rescoring-direct-io) [page]).
- **io_uring.** Swapping it in brings little; redesigning around it brought more than twice in one study, and its rules gave 14 % in PostgreSQL ([arXiv 2512.04859](https://arxiv.org/abs/2512.04859), Dec 2025, revised July 2026 [page]; the "twice" is [search]).
- **Tiered memory.** An analyst says CXL pooling reached production in 2026 and forecasts half of CXL servers pooling by 2031 ([TechInsights](https://techinsights.com/zh-tw/node/61957)); another notes that a vendor's claim names no customer and no volume ([Futurum](https://futurumgroup.com/insights/marvell-scales-ai-memory-to-48tb-behind-a-single-cxl-switch-at-fms-2026/)) [search]. *Inference:* to a program this is slower memory seen by the operating system; no format change follows.

**Would look dated:** mapping as the *only* way to read, once an index is far larger than memory or lives in object storage; raw vectors in the same cache as the word lists.
**Would look right:** immutable files, read through one narrow layer where mapping is one choice; compact codes in memory, raw vectors apart.

## 6. Accelerators

- **Vectors: index building, in products.** cuVS is used by Amazon OpenSearch Service (3.1 on), Elasticsearch, OpenSearch, Milvus, Solr 10 and Oracle, mostly to *build* a graph on the GPU and turn it into one for the processor ([NVIDIA cuVS](https://docs.nvidia.com/cuvs/getting-started/integrations), undated [page]). Elastic called its version a technical preview for 9.3 [search]; its present state was not confirmed.
- **Words: research, 2026.**
  - FlashRetrieve: exact top-k with block-max skipping on one consumer GPU; BM25 over MS MARCO at 39 µs a query, about 14 times the strongest exact baseline, near 150,000 queries a second in batches ([arXiv 2612.04332](https://arxiv.org/abs/2612.04332), 2 Dec 2026 [page: abstract]).
  - GPUSparse: exact learned-sparse search by scoring every posting, 1.27 ms on an H100. The author adds that a 32-core processor is 2.8 times *faster* in the approximate setting and cheaper ([arXiv 2606.26441](https://arxiv.org/abs/2606.26441), June, revised Oct 2026 [page: abstract]).
  - Both are preprints with the authors' own figures. I found no major lexical engine shipping this.
- *Inference.* The gain is in batches on servers, a pattern that many agents asking at once could make common. On a phone nothing supports it. The project's note that starting a GPU costs more than one small search still holds there; as a general statement it is now contested. Whether such an engine can give the *same bits* is not addressed in the abstracts.

**Would look dated:** a format or specification that shuts out a batch or accelerator engine.
**Would look right:** rules that define the answer and leave the method open.

## 7. The language

**Zig at the end of 2026**
- Releases: 0.16.0 on 14 April, 0.17.0 on 2 October, 0.17.1 announced 3 November 2026; the development version is 0.18.0-dev ([news](https://ziglang.org/news/), [downloads](https://ziglang.org/download/) [page]). The project's feasibility note (23 December) checks 0.16.0 and does not mention 0.17.
- From the [0.17.0 release notes](https://ziglang.org/download/0.17.0/release-notes.html) [page]:
  - `@bitCast` redefined: the change "has the potential to break existing code without triggering a compile error". *Inference:* the item to examine first in a code base that promises exact bytes.
  - Removed: `@cImport` (now a separate package), array multiplication `**`, the `errdefer` capture. The build system was split in two, and the notes say the language server ZLS cannot work with 0.17.0.
  - LLVM 22. **Automatic loop vectorising stays off**; the notes expect it back in 0.18 with LLVM 23.
  - Only `x86_64-linux` is a Tier 1 target. *Inference:* iOS, Android and macOS, the design's main homes, have a weaker promise.
  - "Zig has known bugs, miscompilations, and regressions."
  - Towards 1.0: stabilising the language is "a requirement before tagging Zig 1.0"; the own Arm back end is still to be finished. **No date.** A comment that reads 2027 into it is speculation [search].
- `std.Io`: experimental back ends on io_uring and Apple's dispatch queues landed in February 2026 ([devlog](https://ziglang.org/devlog/2026/), 13 Feb [page]). The 0.17 notes, as read, say nothing on their networking, so the gap the project found is not known to be closed.
- The language still changes: operator precedence altered in October 2026 (353 lines in Zig's own million), with an automatic fixer [page, devlog].

**Who uses it**
- **Bun left.** Reasons given: manual memory next to a garbage collector, lifetimes "a major source of stability issues"; the port fixed 128 bugs that could be reproduced and brought 19 regressions; 535,000 lines ported in 11 days by AI agents at about $165,000 in API prices; about 4 % of the Rust is in `unsafe` blocks ([Bun, 8 July 2026](https://bun.com/blog/bun-in-rust) [page]). Bun is owned by Anthropic, which also makes the model used and the model writing this file. Zig's lead disputes the account: he puts the split on diverging values and Bun's engineering practice, and says a yearly $60,000 donation stopped ([Kelley, 9 July 2026](https://andrewkelley.me/post/my-thoughts-bun-rust-rewrite.html) [page]). Stable on 20 August 2026 ([gihyo](https://gihyo.jp/article/2026/08/bun-1.4) [search]).
- **TigerBeetle** stays, pinned to 0.16.0 ([its script](https://raw.githubusercontent.com/tigerbeetle/tigerbeetle/main/zig/download.sh) [page]).
- **Ghostty** requires 0.17.0 ([build file](https://raw.githubusercontent.com/ghostty-org/ghostty/main/build.zig.zon) [page]). **libghostty 1.0** (6 November 2026) is the closest public likeness to this design's delivery: a Zig library behind a stable C interface, with WebAssembly builds, used by far more people inside other programs than in its own; the author cites 12.5 million users through JetBrains ([Hashimoto](https://mitchellh.com/writing/libghostty-1-0) [page]).

**Memory safety as policy**
- US agencies (CISA, FBI) asked makers for a memory-safety roadmap for existing products by 1 January 2026, and advised against *new* product lines for critical infrastructure in memory-unsafe languages. A recommendation, not law ([The New Stack](https://thenewstack.io/feds-critical-software-must-drop-c-c-by-2026-or-face-risk/) [search]). CISA and the NSA repeated the push on 24 June 2025 ([CISA](https://www.cisa.gov/resources-tools/resources/memory-safe-languages-reducing-vulnerabilities-modern-software-development) [page]). The texts seen name C and C++; Zig is not named.
- Google: memory-safety faults fell below 20 % of Android's vulnerabilities in 2025 for the first time, with a density about 1,000 times lower in Rust than in its C and C++ ([Google, 13 Nov 2025](https://blog.google/security/rust-in-android-move-fast-fix-things/) [search]). A vendor's figures on its own code.
- *Inference.* Zig's checks catch bounds errors in safe builds, but nothing in the language prevents use after free. An engine that reads index files from other instances is where this argument will be put.

**The alternatives**
- **Rust:** Tantivy is the base of Quickwit, ParadeDB, Turso and others, about 2 times Lucene's speed by its own benchmark ([Tantivy](https://github.com/quickwit-oss/tantivy); [interview, April 2026](https://paradedb.com/blog/tantivy-interview)) [search]. It says distributed search is not its aim, as the project already notes.
- **C and C++:** every platform and tool; the direct target of the policies above.
- **A changed cost.** Bun's case suggests that a large port with a strong test suite can now take weeks. *Inference:* a language-neutral specification with test vectors is what made it possible there (their suite is in TypeScript, not in Zig) and would here. One case, with serious critics of its quality.

**Would look dated:** staying several versions behind; fixing Zig's own types into a public interface.
**Would look right:** little use of the standard library, a C interface, vectors that any port can run, a rehearsed upgrade every release.

## 8. Bindings and delivery

- **C interface:** libghostty 1.0 chose it, with opaque handles, additions only, and "unsupported" for unknown values [page, above].
- **WebAssembly.** WASI 0.3.0 was ratified on 11 June 2026 with native async ([Bytecode Alliance](https://bytecodealliance.org/articles/WASI-0.3) [page]). Component Model 1.0 has no date and needs two browser engines to build it in; WASI 1.0 waits for that; cooperative threads come in a later 0.3 release ([8 June 2026](https://bytecodealliance.org/articles/the-road-to-component-model-1-0) [page]). Safari 27's release notes list promise integration and **no** 64-bit memory entry ([Apple, 14 Sept 2026](https://developer.apple.com/documentation/safari-release-notes/safari-27-release-notes.md) [page]). *Inference:* "one WebAssembly build everywhere" is nearer for servers and plug-ins than for phones; plain modules without components are the steady part.
- **Android 16 KB pages.** From **1 February 2027** Play refuses updates that do not support them; the page foresees "eventually greater" sizes and asks for run-time page sizes around `mmap` ([Android](https://developer.android.com/guide/practices/page-sizes) [page]). Android 17 also demands that native files loaded with `System.load()` be read-only [page].
- **Dart and Flutter.** Build hooks, which compile or fetch native libraries for a package, came with Dart 3.10; link hooks with 3.13 ([dart.dev, 15 July 2026](https://dart.dev/tools/hooks) [page]). Flutter 3.50 with Dart 3.14 is current (11 November 2026) ([Flutter](https://docs.flutter.dev/release/whats-new) [search]). *Inference:* prebuilt libraries wired in by hand will look old; hooks are the supported way.
- **Apple privacy manifests** and signed third-party SDKs remain required [memory]. **Swift and Kotlin interop** was not researched.

**Would look dated:** a 4 KB page assumption in a file format; a hand-made plug-in per platform.
**Would look right:** a small C interface that only grows; formats aligned for 16 KB and more.

## 9. LLM applications and agents

- **MCP.** Given in December 2025 to the Agentic AI Foundation under the Linux Foundation [search]. The 2026-07-28 version removes the `initialize` handshake and the session header; each request carries its version and capabilities; roots, sampling and logging are deprecated; deprecated parts live at least twelve months; main SDKs see close to half a billion downloads a month ([MCP blog](https://blog.modelcontextprotocol.io/posts/2026-07-28/) [page]). The roadmap of 22 August plans "local servers speaking Streamable HTTP over stdio", agent identity, and gradual tool discovery, because choice gets worse as tool lists grow ([roadmap](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/) [page]). *Inference:* expect at least one more change of framing for local servers before 2031.
- **A2A.** Version 1.0 announced in April 2026; more than 150 supporting organisations; described as the partner of MCP: tools by MCP, agents by A2A ([Google](https://opensource.googleblog.com/2026/04/a-year-of-open-collaboration-celebrating-the-anniversary-of-a2a.html), [Linux Foundation, 9 April 2026](https://www.linuxfoundation.org/press/a2a-protocol-surpasses-150-organizations-lands-in-major-cloud-platforms-and-sees-enterprise-production-use-in-first-year)) [search].
- **Android AppFunctions.** Apps act "like on-device MCP servers", still "experimental preview". Calling other apps' functions needs a permission "which Android grants only to authorized system assistants" ([Android](https://developer.android.com/ai/appfunctions) [page]).
- **Apple.** App Intents "entity schemas contribute your app's content to the Spotlight semantic index, so Siri can surface it with attribution back to your app" [page, WWDC26 guide]. Traces of MCP were seen in 2025 beta code ([9to5Mac, 22 Sept 2025](https://9to5mac.com/2025/09/22/macos-tahoe-26-1-beta-1-mcp-integration/) [search]); no announcement of system-wide MCP was found.
- **Windows.** A registry of local MCP servers. Packaged ones run in a separate session under another account, with no user files unless granted; the grant goes to the *host app*, so every server it uses gains it ([Microsoft Learn, 4 Dec 2025](https://learn.microsoft.com/en-us/windows/ai/mcp/servers/mcp-containment) [page], preview). General availability not confirmed.

*Inference: what a local search tool needs here.* Few tools with small schemas; statelessness between calls, with explicit handles; results with their origin; rights checked in the tool, not left to the host; content marked as data, not instructions; and an adapter per system. The engine's MCP server serves desktops and servers; on phones the app must offer the engine through App Intents or AppFunctions.

**Would look dated:** an MCP shape rooted in the core; many tools; a server that needs a session.
**Would look right:** one operation layer with thin adapters, and provenance in every result.

## 10. Privacy, security, regulation

- **Post-quantum.** [NIST IR 8547](https://csrc.nist.gov/pubs/ir/8547/final), final 27 October 2026 [page: abstract only]. By secondary accounts: RSA, ECDSA and EdDSA signatures and classical key exchange deprecated after 2030 at every strength, disallowed after 2035; hybrids still possible; outside US federal use it is guidance unless written into rules or contracts ([PostQuantum.com, 28 Oct 2026](https://postquantum.com/security-pqc/nist-ir-8547-final/) [page]). Federal high-value systems must move signatures by 31 December 2031, under Executive Order 14412 [search]. Apple's CryptoKit has ML-DSA and ML-KEM since iOS 26 [search]. *Inference:* an Ed25519-only capability would be "deprecated" by this measure in the last year of the horizon. ML-DSA-65 signatures are about 3.3 KB against 64 bytes [memory], which matters for chains of capabilities sent with a question.
- **Cyber Resilience Act.** Manufacturers report exploited vulnerabilities within 24 hours, since 11 September 2026; open-source stewards from 11 December 2027 ([Commission, 23 Nov 2026](https://digital-strategy.ec.europa.eu/en/policies/cra-reporting) [page]). Stewards are legal persons that support free software for commercial use without monetising it; duties light, no fines ([DLA Piper](https://www.dlapiper.com/en/insights/publications/law-in-tech/2026/cyber-resilience-act) [search]). Sources differ on the guidance's date: 27 July (Orrick) or 17 November 2026 (CMS, EUR-Lex). Whoever *sells* a product with the engine inside is a manufacturer, must do due diligence on parts and keep a bill of materials [memory for the last clause]. An engine with no third-party packages makes that short (*inference*).
- **Product liability.** The new EU directive covers software from 9 December 2026; free software outside commercial activity is exempt, products that include it are not; many states had not yet transposed it ([DWT, Dec 2026](https://www.dwt.com/insights/2026/12/eu-revised-product-liability-directive-software-ai); [Squire Patton Boggs](https://www.squirepattonboggs.com/insights/publications/the-new-eu-product-liability-directive/)) [search].
- **AI Act.** The omnibus, Regulation (EU) 2026/1744, in force since 27 July 2026, moves stand-alone high-risk duties to 2 December 2027 and embedded ones to 2 August 2028 ([White & Case](https://www.whitecase.com/insight-alert/eu-ai-omnibus-enters-force-amending-ai-act) [search]). Transparency duties have applied since 2 August 2026 ([Goodwin](https://www.goodwinlaw.com/en/insights/publications/2026/08/alerts-technology-dpc-eu-ai-act-transparency-obligations-now-in-force) [search]). *Inference, not legal advice:* an engine that runs no model and generates nothing is far from most of this; the application around it is not.
- **United States.** 24 states have comprehensive privacy laws, with the newest in force through January 2028 ([MultiState, 28 Oct 2026](https://www.multistate.us/insider/2026/10/28/twenty-four-states-now-have-comprehensive-consumer-privacy-laws) [search]). Lists differ on whether Florida counts.
- **Children.** The amended COPPA rule had to be met by 22 April 2026 ([Federal Register](https://www.federalregister.gov/documents/2025/04/22/2025-05904/childrens-online-privacy-protection-rule) [search]). Texas's app-store age law has been in effect since 28 May 2026 while litigation goes on ([Texas Tribune](https://www.texastribune.org/2026/05/28/texas-apple-google-app-store-age-verification/) [search]); California plans an age signal from the operating system in 2027 [search]. *Inference:* apps will be told an age bracket; a family network should be able to carry a role such as "child" without storing why.

**Would look dated:** a capability format with one fixed signature algorithm; no bill of materials; no way to report a vulnerability.
**Would look right:** an algorithm identifier and room for larger or paired signatures from the first version; data that stays with its owner; erasure that reaches copies.

## 11. Local-first and personal data

- **Built.** Automerge 3 (July 2025) cut memory use ([Automerge](https://automerge.org/blog/automerge-3/) [search]). Server-backed sync engines (Zero, PowerSync, Electric and others) are where commercial activity is; one source says Electric now presents itself as a base for agents ([Smashing Magazine, May 2026](https://smashingmagazine.com/2026/05/architecture-local-first-web-development/); [DevToolLab](https://devtoollab.com/blog/local-first-apps-crdt-sync-engine-guide)) [search].
- **Closest to signed capabilities:** Keyhive, from Ink & Switch, joins capabilities with end-to-end encryption for local-first groups. In August 2026 its Automerge package still had an *alpha*, with an API guide and a demo ([This Month in Automerge](https://automerge.org/blog/2026-august/) [page]). *Inference:* respected researchers have worked on this for years without a stable release. Removing a member and offline changes are the hard parts [memory].
- **Stalled or absorbed.** Rewind, a searchable record of one's desktop, was wound down when Meta bought its maker ([TechCrunch, 5 Dec 2025](https://www.techcrunch.com/2025/12/05/meta-acquires-ai-device-startup-limitless/) [search]). Solid personal stores: small signs of use; an audience member at a July 2026 webinar said adoption had been a struggle for ten years ([EDM Council](https://edmcouncil.org/wp-content/uploads/2026/08/EDMWebinar_Solid-and-ODI_Q-and-A_20260714.pdf) [search], weak). Windows Recall continues; a secondary source puts use under 5 % [search, weak].
- *Inference.* What works commercially keeps an always-on party in the middle. I found no shipping product that searches a family's devices without a server. That is either an open place or a warning; the sources do not say which. The platforms' personal search is per account and per maker, so a household with mixed phones is not served by it.

**Would look dated:** promises that rest on phones answering each other while asleep; one system for a whole family's changing rights from day one.
**Would look right:** each device complete alone, an optional always-on helper, and honest reports of who did not answer.

## Where sources disagree

| Point | One says | Another says |
| --- | --- | --- |
| Phone memory in 2026 | Average rises to 8.5 GB (TrendForce) | More 4 GB models (Neowin, citing TrendForce) |
| Why Bun left Zig | Memory lifetimes (Bun) | Values and engineering practice (Zig's lead) |
| Mapped files | Unfit for database systems (Crotty and others) | Fit if designed for (LMDB, RavenDB) |
| GPU for sparse search | About 14 times the best exact baseline (FlashRetrieve) | Processors cheaper when approximate is allowed (GPUSparse) |
| SME2 on Android | "Available now" on flagships (Arm) | Still arriving (trade press) |

## What I could not find or confirm

- Any date for Zig 1.0. An interview with Zig's lead on this (JetBrains, 5 June 2026) refused me. Whether 0.17 improves networking in `std.Io.Evented`, and whether Zig plans variable-length vectors.
- NIST's own wording for 2030 and 2035: only the abstract was opened.
- Whether Android's memory limiter spares clean mapped pages, and its actual limits per device.
- Requirements and limits of Apple's semantic search (page came back empty); any iOS 27 change to background work; the present memory limit for extensions.
- AppSearch's own limits; Qualcomm's offers; any developer access to Samsung's engine; RAM and storage of Samsung's 2026 phones.
- General availability of the Windows registry for agents, and of Elasticsearch's GPU build.
- The Commission's CRA guidance itself (EUR-Lex came back empty); no wording on small non-commercial projects was read.
- Whether Safari has 64-bit WebAssembly memory from an *earlier* release: the 27 notes list only what is new.
- Swift and Kotlin interop, Apple's current manifest rules, tiered-memory results for search engines: not researched, or memory only.

## What was read

- **Local files, whole:** `docs/vision/README.md`, `research.md`, `zig-feasibility.md`, `hardware-adaptation.md`, `design/interfaces.md`. **In part:** `design/machine.md` (all but its section on costs), `design/memory-and-handle.md` (opening, kinds of memory, first question, what a phone gets, to the end; not the table of new calls and the take, give and drop rules).
- **Web:** 44 pages opened with content, three of them arXiv abstracts; the 0.17.0 release notes and Safari 27's notes in two parts each. Four further pages gave nothing (JetBrains, one Apple forum thread, one Apple documentation page, EUR-Lex). About 70 searches; everything marked [search] rests on their summaries alone.
- Nothing about the project was put into any query or address.
