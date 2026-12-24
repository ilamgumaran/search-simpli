# Will the design hold for five years?

**What this is.** A judgement of the [draft vision](../README.md), choice by choice, to the end of 2031, by what others build and where the field moves. Written on 24 December 2026 for [S8-T13](../../tasks/S8-T13.md) by a model (Claude Opus 5.6). The design was written by models of the same maker, so agreement between them counts for little; the outside pages count.
**What it is not.** Nothing here is adopted, and no page of the design changed with it. The proposals are for the maintainer to accept or refuse.

**The answer.** The middle of the design holds: one ruler carried by the question, whole immutable files, passages with their exact place, and models left to the host. Two things are at risk, and neither is a search method: a language that is not yet at 1.0, and one maintainer carrying a very wide plan. Seven choices hold with a change, and the cheapest time for one of them is before vectors are first written to disk. Six are bets that no outside evidence can settle today, the whole network among them.

**Four words.** *Holds*: no change is needed on the evidence seen. *Holds with a change*: the choice stands, a named part of it should not stay as it is. *At risk*: something seen outside could undo it within five years. *Open bet*: the evidence does not decide. "How sure" speaks of the verdict and not of the design.

| # | Choice | Verdict | How sure | The evidence that carries it |
| ---: | --- | --- | --- | --- |
| 1 | [Words first](#1-words-first) | Holds | Fairly sure | With an agent in front BM25 matches or beats dense search in several 2026 studies and loses in one; for one plain question it is behind on most public sets, and the design does not make it the only channel |
| 2 | [Equal bits on every machine](#2-exact-arithmetic-and-equal-bits) | Holds | Fairly sure | Others do it in practice; nobody was found who asks for it in search |
| 3 | [The plan that travels](#3-the-plan-that-travels-with-the-question) | Holds | Sure | Vespa lets a query carry the weights, Pinecone merges counts for each query, and a scorer without counts lost about 9 % of quality |
| 4 | [Passages by a fixed rule](#4-passages-by-a-fixed-rule) | Holds | Fairly sure | Long documents searched whole need extreme settings; passages avoid that. The numbers 1,600 and 3 have no evidence behind them |
| 5 | [Vectors from the host, no model inside](#5-vectors-from-the-host) | Holds with a change | Sure | Models change yearly and make vectors that do not mix; the store has room for one set and one vector a passage |
| 6 | [Evidence pack, budget in bytes](#6-the-evidence-pack) | Holds | Fairly sure | Size budgets are now ordinary in search tools for models; they count tokens, and the pack can be cut from its end |
| 7 | [Fusion by equal ranks](#7-fusion) | Holds with a change | Fairly sure | Equal rank fusion was mixed in a live test at Target, where a weighted joining gained on every measure, and beat dense search alone on 2 of 7 public sets |
| 8 | [A second ranking step at the host](#8-a-second-ranking-step) | Holds with a change | Fairly sure | The design allows it and its evidence call leaves no place for it. Reranking 50 passages took nDCG@5 from 19.7 to between 35.9 and 46.1 in one study, with a very large model |
| 9 | [Commerce](#9-commerce) | Open bet | Fairly sure | Filters and literal names hold; whether a shop is served without vectors and clicks is not shown |
| 10 | [Languages and analysers](#10-languages-and-analysers) | Open bet | Fairly sure | A named analyser holds, and some endings are folded in the question. Open: languages written without spaces, and endings beyond those folded today |
| 11 | [Tamil](#11-tamil-by-itself) | Open bet | Not sure | Our own 26 cases stand at 1.000 and 0.962 since seven endings are folded in the question, but the project wrote them itself; the one public set points down for BM25; this engine was run on it since, level with a BM25 over whole words ([S9-T15](../../tasks/S9-T15.md)) |
| 12 | [Immutable files, published whole](#12-immutable-files-published-whole) | Holds | Sure | The common ground of nearly every engine read |
| 13 | [Reading in place from mapped memory](#13-reading-in-place-from-mapped-memory) | Holds with a change | Fairly sure | Right for read-only data that fits in memory, by its best-known critics; not for object storage or indexes far larger than memory |
| 14 | [Small writes, and merging](#14-small-writes-and-merging) | Holds | Fairly sure for step 1 | Step 1 is measured on prototypes; step 2 is what others do and nobody here has run it |
| 15 | [Format versions and one-way steps](#15-format-versions-and-one-way-steps) | Holds with a change | Fairly sure | Others make breaks rarer; the table of sections does so too, but two forms that spread have no name in it |
| 16 | [Several indexes in one process](#16-several-indexes-in-one-process) | Holds | Fairly sure | Same practice as Pinecone inside one executor, and stricter |
| 17 | [The tree of mergers, many instances](#17-the-tree-of-mergers-and-many-instances) | Open bet | Sure that it is open | No product found; one that sold device sync ended it |
| 18 | [Rights as signed capabilities](#18-rights-as-signed-capabilities) | Open bet | Sure that it is open | NIST deprecates today's common signatures after 2030; the draft names no algorithm, and its schemas have no room for the larger ones |
| 19 | [Kernels, one plain definition](#19-kernels-by-processor-one-plain-definition) | Holds | Fairly sure | New levels are added every year; the plain version makes each one optional |
| 20 | [Zig](#20-zig) | At risk | Fairly sure | Not at 1.0, no date; one release behind already; its best-known large user left in 2026 |
| 21 | [The C interface](#21-the-c-interface) | Holds | Sure | The closest likeness, libghostty, chose the same and reached a stable 1.0 |
| 22 | [The doors](#22-the-doors) | Holds with a change | Sure | One operation layer is right; the door for models speaks a revision that the protocol has replaced |
| 23 | [Phones' own rules](#23-phones-own-rules) | Holds with a change | Sure | Android 17 gates the local network and limits memory; phone systems give models their own doors |
| 24 | [An open specification with vectors](#24-the-specification-with-vectors) | Open bet | Fairly sure | Nobody but its author has implemented it, which is the usual fate |
| 25 | [How the project is carried](#25-how-the-project-is-carried) | At risk | Fairly sure | One maintainer, eight phases; small engines fade when their carrier turns away |
| 26 | [Lists read whole, bounds not built](#26-lists-read-whole) *(added by this reading)* | Holds | Fairly sure, for a phone | Others skip as a matter of course; here it is drawn and waits for a measure |

Eleven hold, seven hold with a change, two are at risk, six are open bets.

**Does the evidence contradict a statement of fact in the design?** No page was found that states a plain falsehood. Six places lag behind, or disagree with each other, and [P-15](#the-proposals) gathers them:

1. [Zig feasibility](../zig-feasibility.md) speaks of 0.16.0 alone. 0.17.0 came on 2 October 2026 and 0.17.1 a month later. True as a report of what was run, silent on the newer one.
2. [Research 12](../research.md#12-search-for-language-model-applications) names the tool protocol's version of 28 July 2026. The engine's own [MCP page](../../mcp-server.md) pins `2025-11-25`, with a handshake that the newer version removed. No page puts the two side by side.
3. [VD-60](../decisions.md) says weighted scores "need a tuning set nobody has". [Research 2](../research.md#2-meaning-as-well-as-words) says that "only a few examples" are needed, and for products the project already names a judged set of 480 questions (WANDS). True for notes and files; too strong as a general sentence.
4. [Zig feasibility 9](../zig-feasibility.md#9-what-another-language-must-offer) asks another language for "Ed25519 for signed realms", while [VQ-109](../open-questions.md) says the signature is "not chosen here on purpose".
5. [Hardware 3](../hardware-adaptation.md#3-what-is-detected) leaves graphics processors out because "starting them costs more than one small search". That stands for one question on a phone. For batches on a server two 2026 papers dispute it ([FlashRetrieve](https://arxiv.org/abs/2612.04332), [GPUSparse](https://arxiv.org/abs/2606.26441); abstracts only). The page says itself that this is "by reasoning, not by test".
6. The [roadmap](../gap-and-roadmap.md#4-the-phases) lists "upper bounds in the lists" among what phase 2 delivers. [The store](../design/store.md#6-bounds) says "Not built in phase 2 by default" (choice 26).

**What the design is not built for,** so that nobody reads "holds" as "wins". It is not a search engine for the open web, nor one that learns from clicks; not a store that lives in a cloud's object storage; not a writer of answers; and not the best ranker for a person's one plain question, unless a host adds vectors and a reranker. For "find my note on this phone" the platforms now give much for nothing. The design is for the case where the answer must be equal, explained, cited to its line, or joined from several places.

---

## How to read the rest

The design was read whole where it is judged; [the task's Report](../../tasks/S8-T13.md#report) lists what was read in part. The field comes from three evidence files of the same day: [A, retrieval](2026-12-24-five-year-evidence/A-retrieval-and-ranking.md), [B, engines](2026-12-24-five-year-evidence/B-engines-and-architecture.md), [C, hardware and platforms](2026-12-24-five-year-evidence/C-hardware-platforms-environment.md). "**Opened 24 Dec 2026**" means that I opened the page again for this document. Pages are read through a tool, so a quotation may carry a small error. A link without those words rests on the evidence files.

"Vendor" marks a maker's figure about its own product.

**One warning that touches many verdicts: agents and people are not the same asker.** The strongest results of 2026 for word search have a language model in front, which turns a question into keywords and asks again. None of them speaks for a person who types one plain question and reads the first screen.

## The choices, one by one

### 1. Words first

**The design.** "Words first, vectors as an optional channel with byte or bit codes and an exact second pass" ([research 2](../research.md#2-meaning-as-well-as-words)). An index without vectors is complete.

**The field, with an agent in front.** On BrowseComp-Plus one agent reached 74.6 % with well-set BM25 and 73.0 % with an 8B dense model; the setting mattered more than the choice, 64 to 82 % for BM25 alone on 100 questions ([Pi-Serini](https://arxiv.org/html/2605.10848), opened 24 Dec 2026). With another agent on the same benchmark BM25 over passages was the best single retriever, 0.572 against 0.521 for the next ([arXiv 2602.21456](https://arxiv.org/html/2602.21456v2), opened 24 Dec 2026). For scientific papers BM25 did about 30 % better than two learned retrievers inside a research agent ([SAGE](https://arxiv.org/abs/2602.05975), abstract). Another study disagrees: 55.9 % with BM25 against 70.1 % with an 8B dense model ([ACL 2026](https://aclanthology.org/2026.acl-long.1023/), abstract); its set-up differs.

**The field, one question and no agent.** At TREC 2025, with people judging, BM25 had nDCG@30 of 0.347, a fused pair of learned models 0.601, the same reranked 0.646, the best run 0.693 ([overview](https://arxiv.org/html/2603.09891v1), opened 24 Dec 2026: says so, on 22 questions of two or three sentences each). Over 551 small tasks in 43 languages BM25 averaged 50.2 and the best dense model 64.9 ([HAKARI-Bench](https://arxiv.org/html/2606.22778), opened 24 Dec 2026, first part).

It is not always behind. On a synthetic company corpus grown to 600 million tokens, with one search, five chunks and one reading call, BM25 reached 50.5 and dense search 29.9; the agent of that paper scored 30.7 ([BM25 Wins at Scale](https://huggingface.co/papers/2607.26497.md)). And one vector a passage has a limit that words do not share: on the LIMIT set BM25 found 93.6 % within the first 100, the best single-vector model 18.9 % ([arXiv 2508.21038](https://arxiv.org/html/2508.21038v2); its explanation is disputed).

**Verdict: holds, fairly sure.** The choice is "first", not "only", and that is what the evidence supports. If step C4 (host vectors) were dropped, this would become *at risk* for people's plain questions. The known weakness of words, a misspelt or inflected one, is much smaller here than it was: MRR@10 on this repository's own cases is 0.859 for misspellings (0.199 on 6 November) and 0.808 for word forms (0.362) ([evaluation](../../evaluation.md#s5-t5-verb-forms), by content). A wrong first letter is still mostly missed.

### 2. Exact arithmetic and equal bits

**The design.** "The same plan, same data, same answer, on any machine" ([README](../README.md)); no fused multiply-add, an own logarithm, a fixed order of sums ([hardware 5](../hardware-adaptation.md#5-how-sameness-is-guaranteed)).

**The field.** It can be done. Box2D tests the same result on x64 and Arm with three compilers, and gives the same two rules: fused steps "must be disabled", and own versions of the C library's functions ([Box2D](https://box2d.org/posts/2024/08/determinism/), opened 24 Dec 2026). Nobody was found who asks for it in search. That is absence of evidence after a few searches by two researchers. Some move the other way: WebAssembly's relaxed vector instructions differ by host on purpose ([proposal](https://github.com/WebAssembly/relaxed-simd/blob/main/proposals/relaxed-simd/Overview.md)).

What the field *does* ask for is the weaker thing: that copies agree on the order. MongoDB names results that repeat or vanish between pages because replicas score differently ([MongoDB](https://www.mongodb.com/company/blog/engineering/same-query-same-score-consistent-ranking-with-stabletfl-atlas-search), opened 24 Dec 2026). Bit equality gives that and more: a merge that can be tested, and a wrong score found by arithmetic.

**Verdict: holds, fairly sure.** It is worth its price for merging, testing and trust; it does not make a ranking better. It is no reason for a user to choose the engine. The proof on a second kind of processor is still owed ([VQ-04](../open-questions.md)).

### 3. The plan that travels with the question

**The design.** The asker fixes each word's weight, the average lengths, `k1`, `b` and the title's part once, and sends them ([distributed search 3](../distributed-search.md#3-one-ruler-the-plan-travels-with-the-question), VD-03; [spec 4](../spec/04-plan.md)).

**The field.** Vespa accepts a word's significance or its counts in the query, and warns that its own default differs from node to node ([Vespa](https://docs.vespa.ai/en/ranking/significance.html), opened 24 Dec 2026). Pinecone, since 2026, merges the counts of the question's words and hands one object to every piece; inside one executor that equals one global BM25, across several it is approximate ([Pinecone](https://www.pinecone.io/blog/full-text-search-architecture/), opened 24 Dec 2026, vendor). The way without shared counts has a price: StableTfl, taken into Lucene 10.6, gave nDCG@10 of 0.315 against 0.346 over 21 sets (MongoDB, above, vendor). Valkey still scores for each shard and says so in its [manual](https://www.mankier.com/7/valkey-search-scoring).

The plan also carries `k1` and `b`, which answers the finding that settings matter. One small limit: the specification allows `k1` up to 16 ([spec 4](../spec/04-plan.md#2-the-fields)), while Pi-Serini's best for whole long documents was 25. Its own grid gave 81.1 % at 16 and 82.0 % at 25, so for passages the limit costs nothing that was measured. No door of today lets a host set either number ([P-12](#the-proposals)).

**Verdict: holds, sure.** No other choice has as much support, and others reached it on their own.

### 4. Passages by a fixed rule

**The design.** Windows of whole lines, at most 1,600 characters, three lines shared, or sections by heading, under a name that belongs to the collection's identity ([spec 13](../spec/13-passages.md), VD-39).

**The field.** Passages rather than whole documents is well supported: default BM25 on whole long documents gave 0.259, on their first 512 tokens 0.513, and passages were not sensitive to length ([arXiv 2602.21456](https://arxiv.org/html/2602.21456v2)). On the size there is no agreement. Models that make vectors have limits of their own: Google's embedding on Android takes 256 tokens ([ML Kit](https://developers.google.com/ml-kit/genai/embedding/android), opened 24 Dec 2026), which a passage of 1,600 characters often exceeds *(my inference from ordinary English; for Tamil more so)*.

**Verdict: holds, fairly sure.** A named rule is what lets it change. The page says itself that nobody wrote down why 1,600 and 3. A test on the new held-out set would settle it.

### 5. Vectors from the host

**The design.** No model in the engine (INV-01). The host brings vectors, kind 12 of the store, one identity for each generation; `whole` or `binary32` ([evidence](../design/evidence.md#meaning-host-vectors), VD-58). A plan names the model and a wrong one is refused ([SPEC-PLAN-13](../spec/04-plan.md#4-words)). What of a second set beside the first is open ([VQ-332](../open-questions.md)).

**The field for it.** Models change faster than indexes. Google's preview says vectors of two versions live in "incompatible vector spaces" and that the index must be made again when the model changes; it is under no promise of service or deprecation (ML Kit, opened 24 Dec 2026). The other side: Elasticsearch now picks and runs a model by default ([semantic text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text)), so this engine asks more of its host.

**The field against one part of it.** Two things are now ordinary that the store does not hold.

- *Small codes with a finer second pass.* `whole` is already 8-bit numbers, a quarter of the size; what is missing is a small code *with* full numbers behind it. Over all dense models of HAKARI-Bench one bit costs 6.50 points of nDCG alone and 0.93 with a second pass; 8-bit numbers 1.95 and 0.09 (opened 24 Dec 2026). [Research 2](../research.md#2-meaning-as-well-as-words) took exactly this as its decision. [VD-58](../decisions.md) then chooses one of two forms and names no code beside it.
- *Two models for a while.* A phone makes new vectors slowly, so for days or weeks an index has passages of two models *(inference)*. [F-79](../failure-register.md) says "two models kept during a change" and the store holds one.

**Verdict: holds with a change, sure.** The choice stands. The identity of a *set* of vectors (model, its version, length of the vector, form) should be a name in the section before C4 fixes the form, with the code as something derived from it ([P-3](#the-proposals)). It is the one item of this document that gets dearer on a known day, the first release with vectors.

### 6. The evidence pack

**The design.** One call, 1 to 8 questions, `max_bytes` 6,000 by default, exact places, copies joined, a sentence on what was not searched ([evidence](../design/evidence.md), VD-54). The engine knows no tokeniser; "any beginning of the list is a usable smaller packet", so a host cuts from the end.

**The field.** A size budget is ordinary now: Brave gives 8,192 tokens by default ([docs](https://api-dashboard.search.brave.com/documentation/services/llm-context)); Perplexity has `max_tokens` and `max_tokens_per_page` ([docs](https://docs.perplexity.ai/docs/agent-api/tools/web-search), opened 24 Dec 2026). They count tokens; this design counts bytes. For an engine that serves many models, bytes are the honest unit, and the cut from the end mends the rest. One caution: a Tamil sign takes three bytes in UTF-8 and an English letter one, so 6,000 bytes hold less there, and the page does not say so.

Claude's API wants a stable `source`, a `title` and blocks of text for its citations ([docs](https://platform.claude.com/docs/en/build-with-claude/search-results)); a piece of the pack has path, lines and text, from which a host can fill all three. Tools for agents have become several small steps, "search, open, navigate, read, grep" at Mistral ([post](https://www.mistral.ai/news/agentic-search), vendor), and the engine has `find`, `scan` and reading by lines beside the pack. A one-shot pack as the *only* tool would look old.

A named account of what was not searched was found in no other engine. That is absence of evidence after a look at about ten tools, and no sign of demand either: [VQ-214](../open-questions.md) asks whether a model answers better with it.

**Verdict: holds, fairly sure.** The large doubt is inside the project: whether packing brings more facts than ten cut passages ([VQ-203](../open-questions.md)), and nobody has made the 160 cases that would tell.

### 7. Fusion

**The design.** Words and vectors are joined at the asker (VD-14), by equal reciprocal ranks with the constant 60, "until a judged set shows better" (VD-60). The specification leaves the rule free ([spec 12](../spec/12-left-free.md)), and [VQ-13](../open-questions.md) already asks for a weighted sum and rank fusion to be compared on held-out sets.

**The field.** Joining at the asker, with both lists visible, holds. The rule looks weak:

- Target, live, four weeks each: against words alone, "with RRF the results were mixed": items put in the basket +1.25 %, clicks −0.85 %, orders −1.20 %. With weighted interleaving of the *same* two lists all measures rose, clicks +0.40 %, orders +0.74 % ([arXiv 2609.31498](https://arxiv.org/html/2609.31498), opened 24 Dec 2026). People searching a shop, no agent.
- Seven public sets: a weighted sum beat dense search alone on all seven, by 0.008 to 0.051; rank fusion on two. The authors ask for 200 to 400 questions of one's own to set one weight, and find equal weights right where the two sides are about equal ([The Fusion Tax](https://arxiv.org/html/2610.30612), opened 24 Dec 2026, first two thirds).
- Our own: equal fusion lost to vectors alone twice, on 11 questions in one case ([research 2](../research.md#2-meaning-as-well-as-words)).

On the other side, rank fusion with 60 is Elasticsearch's documented default ([docs](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion)). It needs no tuning, a real merit where nobody has judged anything.

**Verdict: holds with a change, fairly sure.** One mixed live test, one public study and two small sets of our own carry it, and the design already waits for a measure. Keep rank fusion as the answer for a collection nobody has measured. Give a collection one weight for the vector side, default equal, named in the answer ([P-2](#the-proposals)).

### 8. A second ranking step

**The design.** "A reranker may run at the host, over the list the engine gives" ([use cases 3](../use-cases.md#3-llm-applications)); at the asker in a network ([distributed search 4](../distributed-search.md#4-the-rule-of-merging-and-when-it-is-exact)). But the pack goes from the lists to the packed text in one call ([evidence, the steps](../design/evidence.md#the-steps)), with no moment at which a host could put the list in its own order. And [interfaces](../design/interfaces.md#what-must-never-enter-the-core) says "a host that sorts results again gives up `exact`". So a host that reranks must give up the pack and cut its own.

**The field.** Reranking the best 50 took nDCG@5 from 19.7 to between 35.9 and 46.1, by variant, and an agent's accuracy in the best row from 40.4 to 58.0 % (in another from 17.3 to 25.7), on 830 questions ([arXiv 2601.14224](https://arxiv.org/html/2601.14224v2), opened 24 Dec 2026). The first list was dense, an agent asked, and the reranker was a reasoning model of 120 billion parameters, which no phone has and few hosts will. At TREC, without an agent, the reranked run stood above the merely fused one, 0.646 against 0.601. The project's own source has missed evidence falling from 2.9 to 1.9 % with a reranker ([research 12](../research.md#12-search-for-language-model-applications), vendor). A doubt: one study found a reasoning reranker of no clear use on keyword-like questions ([arXiv 2602.21456](https://arxiv.org/html/2602.21456v2)).

**Verdict: holds with a change, fairly sure.** The place is right, outside the engine. That the call has a gap is sure ([P-1](#the-proposals)); how much this engine's hosts would gain is not. The third outside review asked for something near it, and [its answer](2026-12-24-durable-evolution-contract-answered.md) gave it no row.

### 9. Commerce

**The design.** Records with typed values, filters before ranking, facets with an error bound, one result for each group, the shop's figure inside coarse steps of the text score ([commerce](../design/commerce.md), VD-55 to 57). "Shops earn from clicks and sales … We provide the place … and not the model" ([use cases 4](../use-cases.md#4-commerce)).

**The field for it.** The word index stays in shops that also have much more. Target runs it beside vectors on every question; against words alone the pair gave clicks +0.97 %, orders +0.98 %, and half as many empty results (above). Taobao keeps ordinary word lists beside learned ones ([PROSPER](https://arxiv.org/html/2611.28645), opened 24 Dec 2026). The common protocol for agents that shop asks for free text, categories, price, `cursor` and `limit`, and defines neither facets nor sorting ([UCP](https://ucp.dev/latest/specification/shopping/catalog/search/), opened 24 Dec 2026); the design covers that easily.

**Against it.** Those shops rank with behaviour data and learned models. Models that write product codes instead of looking words up are live at one large firm, where the word index still obeyed new words better, 0.761 against 0.553 ([OneRetrieval](https://arxiv.org/html/2606.13533v1)). The project has asked no shop, and the README says so.

**Verdict: open bet, fairly sure.** The parts are sound. The bet is that a shop exists which wants an embedded, explained engine that learns nothing from clicks.

### 10. Languages and analysers

**The design.** One analyser, `analyzer-v2`: Unicode 13.0.0, letters folded one to one, no stemming in the index; a sentence in Chinese, Japanese or Thai counts as one word ([spec 3](../spec/03-text.md)). The name and the Unicode version belong to the collection's identity (VD-39). Other spellings and forms are found by the asker and travel in the plan. Today that covers misspellings, accents, English plurals, `-ing` and `-ed`, and seven Tamil endings ([fold groups](../../fold-groups-v3.md)).

**The field for it.** The named version is the strong half. A changed way of splitting words is the break that no format number cures: turbopuffer tells users to pin their tokeniser ([docs](https://turbopuffer.com/docs/fts)). To put spelling variants in the question and not in the index means that a better rule needs no new index.

**Against it.** Lucene ships analysers by language, Tamil's with a stemmer (choice 11); here irregular verbs, `-er` and `-est`, and every other language are not covered, as the page says. HAKARI-Bench cut Chinese, Japanese, Korean, Thai and Vietnamese by their morphology before it ran BM25. With whole sentences as words, search in Chinese, Japanese and Thai hardly works *(inference)*. Android's own AppSearch has listed "full support" for them since 2021 ([release notes](https://developer.android.com/jetpack/androidx/releases/appsearch), opened 24 Dec 2026).

**Verdict: open bet, fairly sure.** Open are languages written without spaces, and endings beyond those folded today. For English the project's own cases are now mostly found (choice 1). A second analyser can be added by name, and the design's rule for it (two analysers, two plans, joined by rank; [other searches](../design/other-searches.md)) works. "Language-neutral" should not be read as "all languages".

### 11. Tamil by itself

**The design.** The index keeps Tamil words whole. At question time a word is also searched as the words of the files that share its key, and seven rules for Tamil endings make that key ([fold groups](../../fold-groups-v3.md)). At least a tenth of the 160 held-out cases are to be asked in Tamil ([the test plan's data](../test-plan/data.md#d-evid-in-detail)).

**The evidence, all of it.**

- One public set, 200 questions over 253 documents: BM25 0.293, a small dense model 0.642, the two joined 0.455, which is worse than dense alone; for recall within 100 the joined list was the best, 0.950 against 0.940 and 0.741 ([HAKARI's Tamil page](https://hakari-bench-leaderboard.hf.space/docs/benchmark-tasks/NanoIndicQA/ta), opened 24 Dec 2026). The page says neither how BM25 split the words nor how the lists were joined, and this engine was not run on it; it has been run since, on the same day, over whole documents, and by `content` gave nDCG@10 0.581, MRR@10 0.540, and recall 0.715 within 10 and 0.885 within 100, against 0.573, 0.531, 0.715 and 0.860 for a plain BM25 over whole words made in the same run: level, within chance ([S9-T15](../../tasks/S9-T15.md)). How the published BM25 split words is said by the [dataset's card](https://huggingface.co/datasets/hakari-bench/NanoIndicQA) and the maker's [public code](https://github.com/hakari-bench/hakari-bench/blob/main/hakari_bench/bm25.py): by `\b\w+\b`, which cuts a Tamil word apart at every vowel sign and dot. The [test of S9-T15](../../tasks/S9-T15.md#test-opus-56) rebuilt that BM25 at 0.2932 and, with words kept whole, at 0.566; the joined 0.455 was joined from the list so split. In Telugu, a near relation, BM25 won.
- Our own cases: 13 stand at MRR@10 1.000 by content, from 0.308 on 6 November before endings were folded; 13 held-out ones, judged before that code existed, at 0.962, from 0.192 ([evaluation](../../evaluation.md#s5-t5-verb-forms)). The project wrote all 26.
- Lucene has a Tamil analyser with normalisation, stop words and a Snowball stemmer ([Lucene 10.5](https://lucene.apache.org/core/10_5_0/analysis/common/org/apache/lucene/analysis/ta/TamilAnalyzer.html), opened 24 Dec 2026). No test of its effect on search was found by the researcher, in a few searches.

**Verdict: open bet, not sure.** The step that was taken helped, as far as 26 cases of one's own can say. What is left open: whether seven endings are enough for Tamil that others wrote, and how this engine does on the public set, where a plain BM25 is far behind. There a vector channel may matter more than for English; whether joining by equal ranks harms or helps, the page cannot tell. Sixteen Tamil cases among 160 will not show a difference between analysers; that needs a set of its own ([P-11](#the-proposals)). (24 Dec 2026, after [S9-T15](../../tasks/S9-T15.md): two clauses of this paragraph are overtaken, "how this engine does on the public set" and "where a plain BM25 is far behind"; the verdict's word is unchanged until the maintainer says.)

### 12. Immutable files, published whole

**The design.** Files that never change, checksums, one atomic publish, older generations kept by rule ([store](../design/store.md)).

**The field.** Lucene, Tantivy and all built on it, Pinecone, turbopuffer and Elastic's serverless form keep immutable pieces and publish a list of them. Elastic now keeps commits, logs and state in object storage and calls its disks caches ([Elastic](https://www.elastic.co/search-labs/blog/elasticsearch-serverless-stateless-architecture), opened 24 Dec 2026).

**Verdict: holds, sure.** What others do differently is the size of a piece (choice 14).

### 13. Reading in place from mapped memory

**The design.** Sections are mapped and read where they lie; [architecture 5](../architecture.md#5-the-same-on-a-phone-and-on-a-rack) lists "memory-mapped or read" among the things nobody sees.

**The field.** The paper most often quoted against mapping says when one may "maybe" use it: when the "working set (or the entire database) fits in memory and the workload is read-only" ([Crotty, Leis and Pavlo, CIDR 2022](https://www.cidrdb.org/cidr2022/papers/p13-crotty.pdf), opened 24 Dec 2026). That is a phone's index. Its other advice is "otherwise, never".

Two cases fall outside it. *Far larger than memory:* Elastic saw latency rise "by 100x" once raw vectors no longer fitted the cache, since they also pushed out what was useful; reading them past the cache cured that, and hurt when memory sufficed ([Elastic](https://www.elastic.co/search-labs/blog/knn-vector-search-rescoring-direct-io), opened 24 Dec 2026, vendor). *Object storage:* there a page fault is a network trip. turbopuffer's first question on 10 million documents takes 874 ms, 14 ms when cached ([docs](https://turbopuffer.com/docs/architecture), opened 24 Dec 2026, vendor).

**Verdict: holds with a change, fairly sure.** Nothing for phones. For the fleet of phase 7 the reader should ask for named ranges through one narrow layer, of which mapping is the first form, and full vectors should lie in a file of their own ([P-9](#the-proposals)). The table of sections already gives each kind its own file.

### 14. Small writes, and merging

**The design.** Step 1: the waiting list once, 24.4 MB for one change down to about 11.9 to 15.1. Step 2: segments, "drawn, **not to be built** until its trigger is met" ([small writes](../design/small-writes.md), VD-08).

**The field.** Others write small pieces: Lucene writes a changed column value as a thin overlay since 10.6 ([news](https://lucene.apache.org/core/corenews.html), opened 24 Dec 2026, first half). The price is known too. ParadeDB's frequent merging broke its read replicas ([ParadeDB](https://www.paradedb.com/blog/lsm_trees_in_postgres)), and Turso turned automatic merging off and lets pieces pile up until a person asks ([Turso](https://turso.tech/blog/beyond-fts5)).

**Verdict: holds, fairly sure for step 1.** Measured first, built second is right for one person's files. For a server where large files are replaced often step 2 is the weak place, by the design's own words: "A server with many such files may merge all day."

### 15. Format versions and one-way steps

**The design.** A table of sections, each with its own form and one of three classes (required, kept, derived), and, for the state and the names, two releases of old beside new; documents, word lists and source stay one-way ([store](../design/store.md#1-a-table-of-sections), VD-52, VD-80). "So this is not 'the last step'."

**The field.** Lucene's main branch lets version 11 read and write indexes made by 9 ([change 16741](https://github.com/apache/lucene/pull/16741), opened 24 Dec 2026: merged 15 October 2026). Lance publishes its text index as a specification with versions 1 to 3 written and read ([Lance](https://lance.org/format/index/scalar/fts/)).

Two forms spread that have no kind in the table:

- *A weight stored with a word.* Taobao's learned weights live "in inverted lists" beside its other channels, 93 GB against 152 for dense vectors (PROSPER, above, vendor). [Plan and scoring](../design/plan-and-scoring.md#alternatives-refused) refuses stored scores, rightly for BM25: they go wrong when the counts change. A weight that a host's model gave does not depend on the counts, and that case is not discussed.
- *Several vectors for one passage.* Six stores search them natively; Elasticsearch and OpenSearch use them to rescore only ([Sentence Transformers](https://huggingface.co/blog/multi-vector-encoder), opened 24 Dec 2026). The same passages took 7.5 MB as single vectors, 311.5 raw as many, 92 compressed; the gain in that test was one point. So not on a phone, and a name is enough.

**Verdict: holds with a change, fairly sure.** The change is two reserved names and a sentence ([P-4](#the-proposals)), not a form.

### 16. Several indexes in one process

**The design.** One plan made from all counts, each index scored by it, one join, a cursor that holds everything page two needs, a digest of the set ([several indexes](../design/several-indexes.md)).

**The field.** Pinecone does the same with its slabs in one executor. Where many documents tie at the cut its result may differ from a full scan; here ties have a rule. A cursor that needs no memory at the server is what the tool protocol now demands, since it dropped sessions (choice 22).

**Verdict: holds, fairly sure.** Whether pages survive an update is open inside the design ([VQ-326](../open-questions.md)).

### 17. The tree of mergers, and many instances

**The design.** Four sizes of network, a tree whose width follows the lists, 1,000 instances at most for one question (VD-94), and a stop condition for each phase ([architecture 6](../architecture.md#6-four-sizes-of-network), [distributed search](../distributed-search.md)). The main risk by its own register is routing ([F-47](../failure-register.md)).

**The field for it.** The arithmetic is right. A 2026 paper takes the same cut the design takes: exact scores against shared counts, and only the choice of whom to ask is approximate ([Hierarchical BM25](https://arxiv.org/abs/2608.00229), abstract). The authors of a paper on local-first search conclude that "what matters is what you can search, not how well you can search it" ([As We May Search](https://arxiv.org/abs/2606.29652), abstract), which argues for joining one's devices.

**Against it.** No shipping product that joins a household's devices without a server was found, by two researchers in a modest number of searches. MongoDB sold a database for phones with sync; sync reached its end on 30 September 2025, while the local database lives on as open source ([MongoDB](https://www.mongodb.com/docs/atlas/device-sdks/deprecation.md), opened 24 Dec 2026).

**Verdict: open bet, sure that it is open.** The design is built so that losing this bet costs little: the lone device is complete, phase 7 has a measure on paper first (task H0), and [F-65](../failure-register.md) is "we build a network nobody needed". Those guards should stay.

### 18. Rights as signed capabilities

**The design.** Every question carries a right signed by the realm's authority ([SPEC-RIGHTS-05](../spec/09-rights-ownership-freshness.md)); rights end within minutes; with the option `signed` each passage served is signed by its leaf (SPEC-RIGHTS-17). "It names what is signed and not with what, and nothing of it ran." The kind of signature is open on purpose (VQ-109).

**The field.** NIST's final report says that ECDSA, EdDSA and RSA signatures are deprecated after 2030 and disallowed after 2035, *EdDSA at 128 bits and more included*. "Deprecated" means that it may be used and the owner must weigh the risk; for federal systems of high value the date is 31 December 2031 ([NIST IR 8547](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf), opened 24 Dec 2026: Table 2 and section 4). This binds United States agencies and guides others; it does not say that Ed25519 is broken.

The replacement is large. ML-DSA signatures have 2,420, 3,309 or 4,627 bytes ([FIPS 204](https://nvlpubs.nist.gov/nistpubs/fips/nist.fips.204.pdf), opened 24 Dec 2026: Table 2) against 64. **The draft's schemas have no room for one:** every `signature` in them may have at most 256 signs ([one of them](../spec/schemas/passages.schema.json)), and the smallest of the three takes 3,227 in base64 without filling. *Arithmetic,* if that limit were lifted: a message may have 1,048,576 bytes, which holds at most 324 rows signed with the smallest, 237 with the middle one, before one word of text. A message of 1,000 signed passages would not fit. One signature over a list of digests would. The tool is at hand: Zig's standard library holds ML-DSA beside Ed25519 ([Zig feasibility 1](../zig-feasibility.md)).

The nearest relative found, Keyhive, joins capabilities and encryption for local groups. It still had an alpha in August 2026 ([Automerge](https://automerge.org/blog/2026-august/)).

**Verdict: open bet, sure that it is open.** The choice may wait. A field that says which algorithm, and room for a larger signature, should not wait beyond H2, which fixes the messages ([P-5](#the-proposals)).

### 19. Kernels by processor, one plain definition

**The design.** A plain version of each kernel is the definition; faster ones are chosen by feature, checked at start on 256 inputs, and dropped if they differ ([machine](../design/machine.md)). Six levels are named; "a processor with something newer stays at the highest level we built".

**The field.** New levels keep coming. Arm lists SME2 on iPhone 17, its M-series Macs and flagship Android phones ([Arm](https://arm.com/technologies/sme2), opened 24 Dec 2026, vendor). For Intel's AVX10.2 the evidence is a search summary, and the page refused me. These are mostly instructions for models' matrices; they would matter for 8-bit codes more than for a float sum in a fixed order *(inference)*.

**Verdict: holds, fairly sure.** The list of levels is not closed: a level is one enum value and one object more, and no answer changes. Nothing is proposed. The one measured gain is from one Mac.

### 20. Zig

**The design.** Zig for the core and the merge; any language for the transport (VD-07). "One fixed version (as now, 0.16.0 exactly). An upgrade is its own task" ([Zig feasibility 8](../zig-feasibility.md#8-the-risks-of-the-language)). What would change its mind: two compiler faults in a year with wrong results, an upgrade that takes over a month, or phase 7 needing the network inside.

**The field.**

- 0.17.1 of 2 November 2026 is the newest; 0.18 is in development ([downloads](https://ziglang.org/download/), opened 24 Dec 2026). The notes give no date for 1.0. TigerBeetle also still pins 0.16.0 ([its script](https://raw.githubusercontent.com/tigerbeetle/tigerbeetle/main/zig/download.sh), opened 24 Dec 2026), so to be one version behind is not careless.
- 0.17 redefines `@bitCast` in a way that "has the potential to break existing code without triggering a compile error" ([notes](https://ziglang.org/download/0.17.0/release-notes.html), opened 24 Dec 2026, all but the last tenth). The same notes add that in practice the result "largely aligns with the old behavior on little-endian targets". Every target of this engine is little-endian, so the danger is smaller than it sounds. The source has 38 uses; those on vectors, in `pattern.zig` and `source.zig`, turn sixteen truth values into a 16-bit number and deserve a look first.
- The notes say plainly: "Zig has known bugs, miscompilations, and regressions."
- Bun, the best-known large user, moved 535,496 lines to Rust and gave faults of memory lifetime as its reason ([Bun](https://bun.com/blog/bun-in-rust), opened 24 Dec 2026; its owner is also the maker of the model that writes this). Its author adds: "I don't blame Zig for that". Zig's lead says that the main issue "had nothing to do with the language features of Zig vs Rust" but with the two projects' values and their broken relationship ([Kelley](https://andrewkelley.me/post/my-thoughts-bun-rust-rewrite.html), opened 24 Dec 2026).
- United States agencies advise against new products for critical infrastructure in languages that do not guard memory. It is advice, the texts seen name C and C++ and not Zig ([evidence C](2026-12-24-five-year-evidence/C-hardware-platforms-environment.md#7-the-language)); but Zig does not stop a use after free either, so a buyer may ask.

**What speaks for staying.** About 59,000 lines work, without other packages, with little of the standard library. And the exit has become cheaper: Bun's move took 11 days of machine work at about $165,000, with 60,624 tests in another language to judge the result; it brought 19 known regressions, since repaired (its own figures).

**Verdict: at risk, fairly sure.** Not "wrong". Five years will bring several breaking releases, perhaps one that costs a month, and of the engine's four library targets only x86-64 Linux is in the language's first tier; macOS on Arm stands in the second, iOS in the third, and Android on Arm has no row (0.17 notes, opened 24 Dec 2026). The insurance is a rehearsed upgrade for every release, and a specification that others can run ([P-6](#the-proposals)). The first rehearsal, 0.17, is due now.

### 21. The C interface

**The design.** One C interface, opaque handles, options as JSON, additions only, 19 functions to about 35 ([interfaces](../design/interfaces.md)).

**The field.** libghostty, a Zig library with a C interface used by far more people inside other programs than in its own, reached a stable 1.0 on these terms, answers unknown values with "unsupported", and checks its binary interface against a baseline in its tests ([Hashimoto](https://mitchellh.com/writing/libghostty-1-0), opened 24 Dec 2026).

**Verdict: holds, sure.** The interface can outlive the language behind it. Two gaps are known and have rows: what a library says of itself ([VQ-330](../open-questions.md)) and how versions are negotiated (VQ-329).

### 22. The doors

**The design.** One function for each operation; C, command line, JSON-RPC, MCP and Dart call it and add nothing ([interfaces](../design/interfaces.md#one-operation-one-place)).

**The field.** That shape is right, since the outer protocol moves. MCP's version of 28 July 2026 removed sessions, the `initialize` handshake and `ping`. Each request now carries its version and capabilities; a server must answer `server/discover`; results need a `resultType` ([changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog.md), opened 24 Dec 2026). The next change is announced, for local servers: "Streamable HTTP over stdio" ([roadmap](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/), opened 24 Dec 2026).

The engine's door pins `2025-11-25`, and before `initialize` it refuses anything but `ping` ([MCP server](../../mcp-server.md)). A client that speaks only the new version gets an error to its first message. Clients may probe and fall back; how long they will was not found. The design's page on interfaces does not mention revisions.

The protocol's authors also say that choosing gets worse as lists of tools grow; the engine offers 12 and the plan adds more.

For Dart, a native library can be delivered by a build hook since Dart 3.10 ([dart.dev](https://dart.dev/tools/hooks), opened 24 Dec 2026). The package has none today; it carries prebuilt files.

**Verdict: holds with a change, sure.** The layer holds; one door needs work ([P-7](#the-proposals)).

### 23. Phones' own rules

**The design.** A phone answers its owner always, and others only while its app is open, or on power on Android ([distributed search 19](../distributed-search.md#19-what-a-phone-can-and-cannot-do-here)). Memory is bounded and pages are clean ([memory](../design/memory-and-handle.md)).

**The field, four facts.**

1. *The system's own door.* On Android an app may offer functions, still an experimental preview; calling those of other apps needs a permission "which Android grants only to authorized system assistants" ([AppFunctions](https://developer.android.com/ai/appfunctions), opened 24 Dec 2026). An MCP server on a phone is therefore not a door for other apps. Apple's Spotlight index matches by meaning since June 2024 and gives a model a search tool over the app's own content since June 2026 ([updates](https://developer.apple.com/documentation/updates/corespotlight.md), opened 24 Dec 2026). Android's AppSearch searches by vectors that the app brings since August 2024, stable in 1.1.0 of 2 July 2025; the approximate kind is in an alpha of August 2026 (above). The vision mentions none of these.
2. *The local network.* An app that targets Android 17 needs the run-time permission `ACCESS_LOCAL_NETWORK`, or a system picker ([Android](https://developer.android.com/about/versions/17/behavior-changes-17), opened 24 Dec 2026). "It searches the devices awake on the local network" now begins with a question to the owner.
3. *Memory.* Android 17 limits apps by the device's memory, on devices that impose it. The reason reads `MemoryLimiter:AnonSwap` in 37.0 and 37.1 and is `REASON_MEMORY_LIMITER` from 37.2 on ([Android](https://developer.android.com/about/versions/17/behavior-changes-all), opened 24 Dec 2026). By the first name mapped files would not count; the page does not say so. A tool to test it exists, and [memory](../design/memory-and-handle.md) says its own claim is "not checked on Android".
4. *Pages of 16 KB.* From 1 February 2027 Google Play takes no update without them from apps that target Android 15 or later on 64-bit devices, and larger pages may follow ([Android](https://developer.android.com/guide/practices/page-sizes), opened 24 Dec 2026). **Checked here:** the four loadable parts of the committed Android library are aligned to 64 KB, and its RELRO part, about which the page asks too, fills its whole loadable part (seen by the tester), so the file meets the rule. Its alignment inside the app's zip is the app's to check. It was not run on such a device. No page of the design has a word on page size beyond "Block sizes" ([hardware 3](../hardware-adaptation.md#3-what-is-detected)).

**Verdict: holds with a change, sure.** The limits the design accepts are the right ones. Missing are a page on the engine beside the platform's index, and three sentences ([P-8](#the-proposals), [P-10](#the-proposals)).

### 24. The specification with vectors

**The design.** 181 rules, 519 vectors, a reference model; free to build in any language; never 1.0 before a second implementation by another author, in another language, on two kinds of processor ([SPEC-VERS-06](../spec/11-versions.md), VD-10).

**The field.** Nothing like it was found: no neutral specification of search *behaviour* with vectors, in a modest number of searches. What exists are file formats. CIFF let five research systems share an index in 2020 ([paper](https://arxiv.org/abs/2003.08276)), and no product was found that uses it. There is a gap, and no proof that anyone wants it filled.

**Verdict: open bet, fairly sure.** As a standard for others it is a long shot. As insurance for the project itself it already pays: it is the suite that would make a change of language possible. The rule on 1.0 is the right guard. The weak point is that "one hand wrote text, vectors and model" (README), and the second hand is planned for phase 3 with no name ([VQ-17](../open-questions.md); [P-13](#the-proposals)).

### 25. How the project is carried

**The design.** One maintainer decides, models do the work, the licence is MIT, every phase has a reason to stop ([governance](../governance.md), [roadmap](../gap-and-roadmap.md)). "One maintainer with agents can build it and simulate it. **Operating it is another matter**."

**The field.** The sample is small. Quickwit was bought and took 18 months to its next release line ([post](https://quickwit.io/blog/quickwit-joins-datadog), [releases](https://api.github.com/repos/quickwit-oss/quickwit/releases?per_page=5)). Sonic had no release from June 2024 to May 2026 and then more than a dozen ([releases](https://api.github.com/repos/valeriansaliou/sonic/releases?per_page=30)). What lasted was a library that others build on, or something with a paying service. Meanwhile the nearest product to the embedded half, Zvec, has a firm behind it: words, vectors and filters in one library for phones and desktops, with Dart, under Apache 2.0 ([Zvec](https://github.com/alibaba/zvec), opened 24 Dec 2026: version 0.9.0).

Rules from outside reach whoever sells. Since 11 September 2026 makers of products in the European Union must report exploited weaknesses and severe incidents; stewards of open source follow on 11 December 2027 ([Commission](https://digital-strategy.ec.europa.eu/en/policies/cra-reporting), opened 24 Dec 2026). Whether a private project falls under either is a legal question, not answered here. Someone who builds the engine into a product will ask for two things: an address for reports, and a list of parts. The repository has no `SECURITY.md`; the list is short, since there are no other packages.

**Verdict: at risk, fairly sure.** The danger is the breadth. The design's own cure, a reason to stop in each phase, works only if phases are truly dropped. A phase that no named user waits for should not be started ([P-14](#the-proposals)).

### 26. Lists read whole

*Added by this reading; [the store](../design/store.md#6-bounds) makes the choice in its section on bounds.* The engine reads each word's whole list. Upper bounds for each block, by which others skip most of it, are designed as a derived kind and "not built in phase 2 by default".

**The field.** Skipping by block bounds is ordinary, in Lucene, in Weaviate and in young PostgreSQL extensions ([evidence B](2026-12-24-five-year-evidence/B-engines-and-architecture.md#summary-the-findings-that-matter-most)). It pays at sizes a phone does not have.

**Verdict: holds, fairly sure, for a phone.** The bounds are of the right kind: they hold for any plan, so they do not fight choice 3, and being derived they cost no one-way step.

---

## What is missing

Not faults of a choice, but subjects on which the vision has no page or no word.

1. **The engine beside the platform's index.** Apple, Google and Microsoft now give an app a search over its own content with a model attached. The vision never says when an app should use that, use this, or feed one from the other ([P-8](#the-proposals)).
2. **The month in which a model changes** ([P-3](#the-proposals)), **a host's order between list and pack** ([P-1](#the-proposals)), **the next version of Zig** ([P-6](#the-proposals)).
3. **A way out.** For records and vectors that a host brought, the index may be the only copy, and nothing exports it. It has a row already ([VQ-331](../open-questions.md)).
4. **Pictures of pages.** One firm reports a system in use that searches 2.4 million pages as pictures, with many vectors for each ([PULSAR](https://arxiv.org/abs/2608.28572), abstract). The host extracts text; the design could say that a picture without text cannot be found.
5. **An end, or none, to reading old forms.** The rule is there: "All readers stay: `HYBMAN01`, `HYBMAN02` flags 0 to 9, every section format" ([store](../design/store.md#how-an-older-folder-is-read)). Open is only whether that is a promise, and with what end; the third outside review asked it too (EVO-03). Lucene has just moved from one major version to two.

## The proposals

None is adopted. "2028" is what it costs if nobody does it until then. A few touch what the outside reviews of [23](2026-12-23-peer-review-openai.md) and 24 December asked for ([extension](2026-12-24-research-design-extension.md), [contract](2026-12-24-durable-evolution-contract.md)); that is said where it is so.

| # | What would change | Where | Size | If left until 2028 | Kind of decision |
| --- | --- | --- | --- | --- | --- |
| **P-1** | **The pack in two calls when a host wants it.** The first gives the list of picks with text, ids and coverage. The second takes the host's order of those ids and packs by the same rules. The answer says `order: host`. One call stays the default. *(Near EVO-05 of the third review)* | [Evidence](../design/evidence.md), [interfaces](../design/interfaces.md) | A new capability; one section now | Every host with a reranker writes its own cutting and loses citations and coverage, which are what the engine is for | The maintainer's: a new capability |
| **P-2** | **One weight for the vector side of a collection,** default equal, set by the host from its own judged questions, named in the answer. Rank fusion stays for the unmeasured. *(VQ-13 asks for the measure and VD-60 allows the change; new is the setting)* | [Evidence](../design/evidence.md) step 4, VD-60, [spec 12](../spec/12-left-free.md) | A section | The first host with good vectors sees them made worse by the words, as this repository did twice | The maintainer's: VD-60 |
| **P-3** | **A set of vectors has a name:** model, model version, length, form. The section may say which set it holds, two sets may stand side by side during a change, and compact codes are a derived kind beside the full numbers. Built for one set only. *(First asked by EVO-04 of the third review, and open as VQ-332)* | [Store](../design/store.md) kind 12, [evidence](../design/evidence.md#meaning-host-vectors), VQ-332, VD-58 | A format step, inside C4's own | After C4 it is a one-way step of its own on every phone with vectors | The maintainer's: a format step. **The one with a date: before C4** |
| **P-4** | **Two names reserved** in the table of sections: *lists with a weight given by a host's model*, and *several vectors for one passage*. With a sentence on why stored BM25 scores stay refused. *(Near EVO-04)* | [Store](../design/store.md#1-a-table-of-sections), [plan and scoring](../design/plan-and-scoring.md#alternatives-refused) | Two rows and a sentence | Little; the table can take a new kind later | A correction of a page. Building either would be the maintainer's |
| **P-5** | **A field that names the signature's algorithm,** in the right and in the row, with no default; room for more than 256 signs in the schemas; the size of a signed row worked out for ML-DSA, and a signature over a list weighed against one for each row. "Ed25519" leaves the list of what another language must offer | [Spec 9](../spec/09-rights-ownership-freshness.md) and the schemas, VQ-109, [Zig feasibility 9](../zig-feasibility.md#9-what-another-language-must-offer) | A section | Nothing, as nothing is built. After H2 it breaks every message | The maintainer's, with a reader who knows the field |
| **P-6** | **A rehearsed upgrade for every Zig release:** a branch, all golden files and vectors, every target, a page of what broke, hours counted. Take it only if clean; never be more than one release behind for longer than half a year. First: 0.17.1, with the uses of `@bitCast` read one by one. *(Partly there: VD-07 looks again "with each Zig version", [governance 8](../governance.md#8-keeping-the-course) every six months; new is the rehearsal)* | [Zig feasibility 8](../zig-feasibility.md#8-the-risks-of-the-language), VD-07 | A section, and a task for each release | Four or five releases in one step, and the "over a month" of the page's own stop rule comes true by neglect | The maintainer's: a standing rule of work |
| **P-7** | **The door for models speaks the version of 28 July 2026** beside the pinned one: no session, `server/discover`, version in each request. *(Near EVO-06)* | [Interfaces](../design/interfaces.md), [MCP server](../../mcp-server.md) | A new capability of one adapter | Clients drop the old handshake, on a day nobody here chooses | The maintainer's: it changes a public door |
| **P-8** | **A page on the engine beside the platform:** what Spotlight, AppSearch and App Content Search give; when that is enough; what this engine adds; how an app feeds the system's index or offers a function through App Intents or AppFunctions. The adapters belong to the app | [Interfaces](../design/interfaces.md), [use cases 7](../use-cases.md#7-personal-search) | A section | App builders find out by themselves that a phone's assistant cannot see the index | A correction of a page |
| **P-9** | **One narrow reading layer:** "give me these ranges of this file", with mapping as its first form. A rule that full vectors never share a file with lists. *(Partly there: each section has its own file)* | [Store](../design/store.md), [architecture 8](../architecture.md#8-which-parts-are-optional) | A section now; code only in phase 7 | Each new kind of section adds code that assumes a mapped file | The maintainer's when it is built |
| **P-10** | **Three sentences on Android:** the permission for the local network; the system's memory limiter, tried in [T-06](../tasks/T-06-phone-measures.md); no fixed page size anywhere, and at each release three things checked: the library's loadable parts, its RELRO part, its alignment in the zip | [Distributed search 19](../distributed-search.md#19-what-a-phone-can-and-cannot-do-here), [memory](../design/memory-and-handle.md), [hardware 3](../hardware-adaptation.md#3-what-is-detected) | Sentences, and one check | A build tool changes the alignment one day and the store refuses the app | A correction of a page |
| **P-11** | **Tamil measured by itself:** 100 to 200 judged questions, apart from the 160, run with today's analyser and its folded endings (`fold-groups-v3`), with a full stemmer, with pieces of words, and with a host's vectors, alone and joined. **The cheapest next step** comes before it: the public set of 200 questions over 253 documents, run on today's engine (done: S9-T15). It needs a download, which is the maintainer's to allow | [Use cases 2](../use-cases.md#2-how-quality-is-measured-everywhere), [the test plan's data](../test-plan/data.md) | A section; then days of a reader of Tamil | Tamil works on 26 cases of the project's own; nobody knows whether it does on text that others wrote, or what it would then lack, more endings or vectors | A correction of a page; the hours are the maintainer's |
| **P-12** | **Settings a host may set.** `k1` and `b` as options of a question, as the plan already carries them; a sentence on why the upper bound of `k1` is 16; and the numbers 1,600 and 3 tried against two others on the held-out set | [Spec 4](../spec/04-plan.md#2-the-fields), [spec 13](../spec/13-passages.md) | Sentences, one measurement | The passage size hardens into an accident that every collection carries | A correction; the options themselves are a small new capability |
| **P-13** | **The second hand sooner.** Someone who has not seen the code, or a model of another maker without it, writes scoring and merging from the text alone, before D1 and long before H. *(VD-10 asks for a second implementation; EVO-01 and section 11 of the [extension review](2026-12-24-research-design-extension.md) for an independent one; new is how early)* | VD-10, [VQ-17](../open-questions.md), [order](../design/order.md) | A task | The specification stays a description of one program ([F-67](../failure-register.md)), and faults of its text are found when changing it is dear | The maintainer's: who, and when |
| **P-14** | **Who waits for it?** Each phase after the first names a person or a program that waits for it, or is not begun. An address for reports of weaknesses, and the list of parts at each release. *(The list: near EVO-02 and EVO-06)* | [Governance 8](../governance.md#8-keeping-the-course), [roadmap 4](../gap-and-roadmap.md#4-the-phases) | A section; two small files | Years go into parts without a user, which is how small engines were seen to fade | The maintainer's: a principle |
| **P-15** | **The six places of the first page** put right: Zig's present version; the two MCP versions side by side; "nobody has" in VD-60; Ed25519; graphics processors "for one question"; upper bounds in phase 2 or not | As named there | A sentence each | Readers trust the pages less than they deserve | A correction of pages |

**If only three are taken:** P-3, because it has a date; P-1, because a host that reranks loses the pack, its citations and its coverage; and P-6, because it is the cure for the one technical risk.

By kind: two new capabilities (P-1, P-7), one format step (P-3), six other decisions of the maintainer's (P-2, P-5, P-6, P-9, P-13, P-14), six corrections of pages (P-4, P-8, P-10, P-11, P-12, P-15).

## Signs to watch

**With a date**

| Date | What will be seen, and where | What it changes |
| --- | --- | --- |
| 1 Feb 2027 | Google Play refuses updates without 16 KB pages ([Android](https://developer.android.com/guide/practices/page-sizes)) | Choice 23: passes, if the alignment of the next library is checked |
| 11 Dec 2027 | Duties to report begin for stewards of open source in the European Union ([Commission](https://digital-strategy.ec.europa.eu/en/policies/cra-reporting)) | Choice 25: who carries the project must be written down |
| During 2028 | Memory gets cheaper, if [TrendForce's forecast](https://trendforce.com/presscenter/news/20261127-13327.html) of November 2026 is right | Choice 13: less reason to keep an index on flash |
| 31 Dec 2030 | After it Ed25519, ECDSA and RSA are "deprecated" at NIST ([IR 8547](https://csrc.nist.gov/pubs/ir/8547/final)) | Choice 18: a realm with one of these alone needs a stated reason |
| 31 Dec 2031 | United States agencies' most valuable systems must have changed their signatures (the same report) | The same, for whoever sells to them |

**Without a date, nearest first by my guess**

| What will be seen | Where | What it changes |
| --- | --- | --- |
| A client in use no longer falls back to `2025-11-25` | The release notes of the clients people use with the engine | Choice 22: *at risk* if the door still speaks only that version |
| Zig 0.18, with another LLVM and loop vectorising switched on again | [Releases](https://ziglang.org/download/) | Choice 20, and the byte comparison of all builds in choice 2: a compiler that vectorises again must not change a sum |
| Two compiler faults in a year with wrong results, or an upgrade of more than a month | The Reports of P-6 | Choice 20 becomes "leave", by the design's own rule |
| Zig 1.0 with a promise of stability | The same page | Choice 20: *holds* |
| MCP's new framing for local servers | [Its blog](https://blog.modelcontextprotocol.io/posts/mcp-roadmap/) | Choice 22: the adapter again |
| AppFunctions leaves preview, or opens to other callers | [Android](https://developer.android.com/ai/appfunctions) | Choice 23: a real door on Android |
| Google's embedding leaves preview (the search by vectors in AppSearch is stable already, since July 2025) | [ML Kit](https://developers.google.com/ml-kit/genai/embedding/android), [AppSearch](https://developer.android.com/jetpack/androidx/releases/appsearch) | Choice 5: every Android app has vectors for nothing, and C4 moves forward |
| Zvec 1.0, or a promise of equal answers or exact joins from it | [Zvec](https://github.com/alibaba/zvec) | Choices 1, 16, 25: what is left that only this engine gives |
| Lucene 11 is out and still reads indexes of version 9 | [Lucene](https://lucene.apache.org/core/corenews.html) | Choice 15: two major versions become what people expect |
| A public judged set for Tamil of a thousand questions or more, or a published test of Tamil stemmers in search | HAKARI-Bench, the ACL Anthology | Choice 11 can be decided |
| A second program passes the 519 vectors | This repository | Choice 24: *holds* |
| A product or paper that asks for bit-equal search scores | Search engines' release notes, arXiv | Choice 2: a reason for users, and not only a means |
| Keyhive, or a relative, is stable | [Automerge](https://automerge.org/blog/2026-august/) | Choice 18: take theirs in place of inventing |
| Our own held-out set: does the pack beat ten passages? | Step C2 | Choice 6, more than anything outside |

## What the evidence cannot say

- **Whether anyone wants it.** None of the three files holds a word from a user of this engine or from someone who refused it. Demand for a household's joint search, for equal bits, and for a neutral specification is unknown.
- **What 2031 looks like.** No vendor's forecast to that year was found.
- **Whether it works.** Nothing of the design's phases ran. "Holds" says that the outside does not speak against it.
- **What was not looked at.** The evidence files name their gaps. "Not found" in this document rests on a few searches each.
- **Choices this reading did not judge.** One owner for each partition and no merging of writes (VD-05), the dearest of them to turn back; erasure and copies; JSON as the first encoding (VD-19); rights applied before ranking; `static` as the default for adaptation; the transport left to the host.
- **Evidence it did not use,** though the three files hold it: lists of up to 1,000 for agents, against this design's caps; word search inside a database an app already has; the European directive on product liability, from 9 December 2026; delivery as WebAssembly.
- **How good the big results are.** Most papers of 2026 are preprints; some have one benchmark or a vendor behind them.

**On the evidence files themselves.** They stay as written; three corrections.

1. [C, section 5](2026-12-24-five-year-evidence/C-hardware-platforms-environment.md#5-servers-and-storage) gives turbopuffer's 874 ms for "a million documents". Its page says 10 million, as [B](2026-12-24-five-year-evidence/B-engines-and-architecture.md#4-object-storage-and-serverless-search) has it; for one million it is about 500 ms.
2. C had NIST's dates from others only. The report itself was opened here and confirms them.
3. A search by [A, section 6](2026-12-24-five-year-evidence/A-retrieval-and-ranking.md#6-rerankers) for a reranking step in the design folder found none. The design does name one, at the host, in other pages (choice 8); the gap is in the call.

**Weakest point, by its author.** The verdicts *holds* on choices 12, 14 and 26 rest partly on what others do at sizes this project may never see. The two *at risk* rest on a handful of cases. And the author is a model of the same family that wrote the design.
