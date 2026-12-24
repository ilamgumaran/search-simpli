# A. Retrieval and ranking: where they stand at the end of 2026, and which way they move

Researcher: `claude-opus-5-6`. All pages read on 24 December 2026. This file is evidence for an author, not a judgement.

**How to read it.** *Source:* what a page says. *Inference:* mine. *Forecast:* whose, and on what ground. Marks on a link:

- **[full]**: the text of the page or paper was opened, sometimes only its first part (listed at the end).
- **[abstract]**: only the abstract or landing page was opened.
- **[search]**: known from a search summary only. Do not decide on it.

Pages were read through a tool that answers questions about a page, so wording is mostly the tool's; figures were copied from its answers. arXiv papers are preprints unless a venue is named. A vendor's figure about its own product is called one.

## Summary: what matters most for a five-year judgement

1. **BM25 came back in 2026 as a first-class tool for LLM agents**: agents write keyword-like queries, and well-configured BM25 matched or beat the released dense baselines in several independent studies. *Strong that it is competitive; moderate that it wins, because the results depend on corpus, set-up and model.*
2. **On ordinary one-shot, natural-language questions BM25 alone is clearly behind** small dense models, and further behind hybrid plus reranking. *Strong.*
3. **"Lexical and vector in parallel, then fused, then perhaps reranked" is what most engines document**, and one large retailer measured gains from it live. *Strong for documentation, moderate for measured benefit.*
4. **There is no agreed fusion rule.** RRF is the commonest default, but it lost a live test at Target and carries a measured cost where one side is much stronger. *Moderate to strong.*
5. **BM25's result depends heavily on parameters, passage cutting and depth**: one study needed k1 = 25, b = 1 and lists up to 1,000 deep on long documents. *Moderate: two papers, one benchmark.*
6. **Embedding models that run on a phone now exist and improve yearly**, and the platforms (Apple, Google) offer on-device semantic search themselves. *Strong.*
7. **Engines increasingly choose, run and change the embedding model for the user.** An engine without a model asks more of its host than Elasticsearch does. *Strong for Elastic; the wider trend is inference.*
8. **Vectors are stored compressed, with a second pass on finer numbers.** One-bit codes alone lose clearly; one-bit with rescoring loses about one point; int8 with rescoring almost nothing. *Strong.*
9. **Learned sparse and late interaction are real but still second choices.** Learned sparse fits an inverted index and is live at Taobao; late interaction leads some English and agent tests at many times the index size. *Moderate.*
10. **Search tools for LLMs now take a size budget, several queries, and "open, read, find in this document" steps**, and the model expects a stable source and citable blocks. *Strong for the budget; moderate for the rest.*
11. **Scores that differ between copies of an index are now a named industry problem.** MongoDB shipped, and Lucene took in, a scoring function without corpus statistics, giving up about 9 % of nDCG for it. *Strong that the problem is recognised; no source found asks for bit-equal scores across machines.*
12. **Tamil is a weak spot for BM25 in the one public comparison found** (0.29 against 0.64 for a small dense model), while in Telugu BM25 won. *Weak: 200 questions, 253 documents, analyser not stated.*

---

## 1. Lexical retrieval

**Where it is strong.**

- *Scaling study.* On a synthetic company corpus grown from 1.7M to 600M tokens, with one reader model, BM25 passed a file-reading agent at about 10M tokens and led from there. At full size: **BM25 50.5, file agent 30.7, dense 29.9.** Giving the same agent ranked BM25 search instead of raw files raised it from 36.9 to 69.4 on a 150-question subset and cut its tokens from about 895K to 101K a question. The authors: "Iteration helps most after global ranking, not in place of it." Limits: one synthetic benchmark, one reader model, gold labels partly pooled from BM25. ([BM25 Wins at Scale, arXiv 2607.26497, 30 Jul 2026](https://huggingface.co/papers/2607.26497.md) [full])
- *Deep research, tuned.* On BrowseComp-Plus, GPT-5 with a well-set BM25 reached **74.6 %**, against 58.3 % for the released BM25 baseline and 73.0 % for the released Qwen3-Embedding-8B one; GPT-5.5 with BM25 reached 83.1 %. ([Pi-Serini, arXiv 2605.10848, May 2026](https://arxiv.org/html/2605.10848) [full])
- *Deep research, second group.* With gpt-oss-20b, BM25 over passages had the highest accuracy of any single retriever tested (0.572), above SPLADE-v3 (0.516). BM25 plus a reranker reached 0.689. The reason given: agent queries look like web searches, with keywords, phrases and quotation marks. ([Revisiting Text Ranking in Deep Research, arXiv 2602.21456, Feb 2026](https://arxiv.org/html/2602.21456v2) [full])
- *Scientific literature.* BM25 beat LLM-based retrievers by about 30 % for a deep-research agent, "keyword-oriented sub-queries" being the reason. ([SAGE, arXiv 2602.05975, Feb 2026](https://arxiv.org/abs/2602.05975) [abstract])
- *A limit of single vectors.* On the LIMIT set (50,000 documents) BM25 found 93.6 % within 100; the best single-vector model found 18.9 %. BM25 fell sharply when the words were replaced by synonyms. ([Weller and others, Google DeepMind, arXiv 2508.21038, ICLR 2026](https://arxiv.org/html/2508.21038v2) [full]) **Disputed:** a later paper says dimension is not what makes models fail there ([arXiv 2603.29519](https://arxiv.org/html/2603.29519v1) [search]).

**Where it is weak.**

- *TREC 2025 RAG track*, long narrative questions, human judgements: Anserini **BM25 nDCG@30 0.347; SPLADE plus dense, fused and reranked, about 0.646; best run 0.693.** ([Overview, arXiv 2603.09891, Mar 2026](https://arxiv.org/html/2603.09891v1) [full])
- *HAKARI-Bench*, 551 small tasks in 43 languages: BM25 macro average **50.2**, best dense **64.9** (a 677M model). On its English NanoBEIR board BM25 stands 36th of 44. ([arXiv 2606.22778, Jun 2026](https://arxiv.org/html/2606.22778) [full])
- *BrowseComp-Plus as published*: GPT-5 reaches 55.9 % with BM25 and 70.1 % with an 8B dense retriever, with fewer searches. ([ACL 2026](https://aclanthology.org/2026.acl-long.1023/) [abstract]) **This conflicts with Pi-Serini above.** Pi-Serini blames poor parameters and shallow lists; it changed the harness too, so the comparison is not like for like.

**Settings matter more than is usually said.** Pi-Serini tuned to **k1 = 25, b = 1** (Anserini's default is 0.9 and 0.4). On 100 questions, accuracy went from 64 % to 82 %. The second group saw default BM25 on whole long documents at 0.259, and at 0.513 when only the first 512 tokens were indexed. Cutting into passages avoided the sensitivity to length.

**In the engines.**

- Lucene remains the common base. Its 2026 releases speed up ordinary queries (10.4, February: about 10 to 15 % for many types), add queries that combine BM25 and vector scores through Bayesian probabilities (10.5, June), and add `StableTflSimilarity` (10.6, October). ([Lucene news](https://lucene.apache.org/core/corenews.html) [full, first half])
- PostgreSQL gained native BM25 extensions in 2026: [pg_textsearch 1.0](https://www.postgresql.org/about/news/pg_textsearch-v10-3264) in April and [pgx-bm25 1.0](https://www.postgresql.org/about/news/pgx-bm25-10-postgresql-bm25-3396/) in October [both search].
- turbopuffer, first a vector store, rebuilt its full-text search because it is "equally important for recall and performance in agent-initiated queries" and "agents write longer queries than humans". It chose MAXSCORE, as scaling better with long queries. ([FTS v2, page updated 3 Feb 2026](https://turbopuffer.com/blog/fts-v2) [full], vendor)

**Consistent scores.** MongoDB describes the same query ranking differently on different replicas, because BM25 uses counts that differ and drift; results then repeat or vanish across pages. Its StableTfl uses only the word, its count in the passage and the passage's length. Cost: **nDCG@10 0.315 against 0.346** on 21 BEIR sets. It is recommended for "RAG and hybrid pipelines that need reproducible retrieval". Its constants were fitted on English and the idea breaks for Chinese and Japanese. ([MongoDB, 25 Sep 2026](https://www.mongodb.com/company/blog/engineering/same-query-same-score-consistent-ranking-with-stabletfl-atlas-search) [full]) A conference abstract gives slightly different figures, 0.299 against 0.331 ([Haystack US 2026](https://pretalx.com/haystack-us-2026/talk/WW3HWZ/) [search]).

**Would look dated by 2031:** BM25 as the only channel for people's plain-language questions; fixed k1 and b with no way to change them; short lists.
**Would look right:** weights and parameters that travel with the question. This solves MongoDB's problem without its loss of quality, where one asker makes the plan *(inference)*. Also speed on long queries, and passages rather than whole documents.

## 2. Dense vectors

**Models: smaller, better, on the device.**

- jina-embeddings-v5-text (19 Feb 2026): 677M and 239M parameters, sizes from 32 to 1,024 numbers. The vendor says the 677M model equals its own earlier 3.8B model on retrieval. ([Jina](https://jina.ai/news/jina-embeddings-v5-text-distilling-4b-quality-into-sub-1b-multilingual-embeddings) [full], vendor)
- EmbeddingGemma 2 (6 Oct 2026), Apache 2.0: 768 numbers, may be cut to 128; about **191 MB of active memory on a Pixel 11 Pro** for text; covers text, images, sound and video. ([Google](https://blog.google/innovation-and-ai/technology/developers-tools/embeddinggemma-2) [full], vendor)
- Bekko (29 Jul 2026), MIT: 7.7M active parameters, 384 numbers, about 33 documents a second on a Raspberry Pi 5. It beat BM25 in all 14 languages its author tried, but **on long inputs BM25 won, 82.2 against 70.6.** ([blog](https://huggingface.co/blog/hotchpotch/bekko-embedding) [full], author's own tests)

**The platforms offer it themselves.** Apple's Core Spotlight has had meaning-based matching since June 2024, and since June 2026 a `SpotlightSearchTool` that lets the on-device language model search an app's index ([Apple](https://developer.apple.com/documentation/updates/corespotlight.md) [full]). Google's ML Kit offers embeddings with AppSearch for storage, still gated as a preview ([Google](https://developers.google.com/ml-kit/genai/embedding/android) [search]).

**Compression.**

| Source | One bit | One bit + second pass | int8 | int8 + second pass |
| --- | --- | --- | --- | --- |
| [HAKARI-Bench](https://arxiv.org/html/2606.22778), mean change in points of nDCG | −6.50 | −0.93 | −1.95 | −0.09 |
| [Ponel and others, arXiv 2611.06859, Nov 2026](https://arxiv.org/html/2611.06859) [full, first part], four models | "significantly worse across every task category" | not tested | at most 1.5 points | not tested |

The second paper keeps 94.4 % of quality at 32 times smaller by cutting the length to an eighth *and* using int8, and warns that retrieval suffers sooner than other tasks. Jina calls one-bit "nearly lossless" for its own model but gives no figures on the page read. The sources disagree because the loss depends on the model.

**What is normal now.** Elasticsearch's default for float vectors: int8 graph in 9.0; one-bit graph from 384 numbers up in 9.1 to 9.3; from 9.4 a one-bit, disk-based form (clusters, not a graph) where the licence allows ([Elastic](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector) [full]). Lucene 10.4 added 1-, 2-, 4-, 7- and 8-bit formats. *Inference:* storage changes about once a year, faster than models' basic interface (a list of numbers and a dot product), which has stayed.

**Who supplies the vectors.** Elasticsearch's `semantic_text` field now defaults to Jina v5 on Elastic's own service ([7 Apr 2026](https://www.elastic.co/search-labs/blog/multilingual-semantic-search-jina-embeddings-v5-text) [full]). Its reference warns that "newly created indices might use a different embedding model than existing ones" ([docs](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text) [full]).

**Would look dated:** full 32-bit vectors as the only form; no answer to "the model changed"; making the host do everything when the platform beside it does it free.
**Would look right:** vectors as plain input tagged with the model's id; byte or bit codes with an exact second pass; no model frozen into the engine, since the best small one changed several times in two years *(inference)*.

## 3. Learned sparse retrieval

- *What it is now.* The model weighs and adds words when a document is indexed. In the **inference-free** form the question needs only a table lookup.
- OpenSearch's v3 models (page last updated 25 Sep 2025), all inference-free: 0.517 and 0.546 mean nDCG@10 on BEIR. Its multilingual model scores **0.629 on MIRACL against 0.305 for BM25**, in 15 languages including Bengali, Telugu and Hindi. **Tamil is not among those evaluated.** ([OpenSearch](https://opensearch.org/?p=7159) [full], vendor) An Amazon paper puts inference-free search at about 1.1 times BM25's time ([arXiv 2411.04403](https://arxiv.org/pdf/2411.04403) [search]).
- *Live in a shop.* Taobao's PROSPER stores learned weights in **inverted lists**, walks them with block-max MaxScore, and keeps the top 16 question terms. In a one-month test on 1 % of traffic: net sales +1.60 %. Its index is 93 GB against 152 GB for the dense channel; matching took about 20 ms against 10. It runs *beside* ordinary inverted-index, dense and other channels. It needed a special part to keep brand and model names from being drowned. ([arXiv 2611.28645, 21 Nov 2026](https://arxiv.org/html/2611.28645) [full])
- *Limits.* HAKARI-Bench calls the SPLADE family English-centred; splade-v3 stands 13th of 44 on English and low over all languages.
- *Engines.* Elasticsearch keeps ELSER, its sparse model, as an English option but **moved its default away to dense** in 2026 (section 2). Lucene's 2026 release notes, in the half read, do not mention sparse work.

**Would look dated:** postings that can hold only a word count, with a score computed only from counts.
**Would look right:** lists that can also carry a stored weight per word and passage. *Inference:* a question that already carries a weight for each word is the shape an inference-free sparse query has; the missing half is the document's side.

## 4. Late interaction and multi-vector

- *Quality.* On HAKARI-Bench's English board the first two places are ColBERT-type models (68.0, 67.5; best dense 67.0). On BrowseComp-Plus a **149M** late-interaction model reached 87.6 % with GPT-5 in the maker's own scaffold and 79.5 % in the standard one ([LightOn, 2026, no exact date](https://blog.lighton.ai/blog-posts/the-bloated-retriever-era-is-over) [full], vendor; BM25 not mentioned).
- *Cost.* The same 4,874 passages: about 7.5 MB as one 384-number vector each, 311.5 MB as raw token vectors, 92 MB compressed, 79 to 156 MB with neighbouring tokens merged. ([Sentence Transformers v6, 18 Aug 2026](https://huggingface.co/blog/multi-vector-encoder) [full]) The gain there over a dense model: 0.687 against 0.676. Merging tokens beats dropping them ([arXiv 2603.22434, Mar 2026](https://arxiv.org/abs/2603.22434) [abstract]).
- *Support.* The same post lists Qdrant, Weaviate, Vespa, LanceDB, VectorChord and Milvus as native; **OpenSearch and Elasticsearch use it for rescoring only.**
- *Page images.* This is where it is called state of the art. PULSAR, in use since March 2026 over 2.4 million pages, searches pooled page summaries first and rescores exactly: 156 ms median, within 0.01 nDCG of the unpooled form ([arXiv 2608.28572, EMNLP 2026 industry](https://arxiv.org/abs/2608.28572) [abstract]).

**Would look dated:** one vector per passage as an unchangeable assumption; no path for pages that are pictures.
**Would look right:** rescoring a short list with several host-supplied vectors per passage, which is how the large engines do it. The size keeps a full multi-vector index off phones today *(inference from the figures)*.

## 5. Hybrid and fusion

Documented choices, September 2026, from a survey of the documentation in [The Fusion Tax, arXiv 2610.30612, IEEE Access, Oct 2026](https://arxiv.org/html/2610.30612) [full, first part]:

| Choice | Engines |
| --- | --- |
| Rank fusion (RRF) recommended or default | Elasticsearch, Azure AI Search, Qdrant, Pinecone, Milvus (example) |
| Min-max scores, then a mean | OpenSearch (default; RRF since 2.19), Weaviate (default since 1.24) |
| Linear normalised, reported better than RRF on one set | Vespa's tutorial |

I confirmed two on Elastic's own pages: RRF is [recommended](https://www.elastic.co/docs/solutions/search/hybrid-search) [full], and `rank_constant` is [60 with equal weights](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion) [full]. The constant is not universal: Qdrant's is 2 ([docs](https://qdrant.tech/documentation/search-tuning/how-to-tune-hybrid-search/) [search]).

**What measurement says.**

- *Fusion Tax:* a weighted sum beats dense alone on every corpus, but by little (+0.008 to +0.051 nDCG@10), and makes 8 to 21 % of questions worse. RRF costs more where one side is much stronger. Choosing per question by cheap features did not pay. Advice: measure on 200 to 400 of your own questions, then one fixed weight per corpus, about 0.6 to 0.7 for dense where dense leads.
- *Live at Target:* the channels "overlap little". **RRF with 60 lowered clicks and orders; weighted interleaving raised all five measures** and went live ([arXiv 2609.31498, 25 Sep 2026](https://arxiv.org/html/2609.31498) [full]).
- *Code:* fusing always was as good as a router (0.551 against 0.557); models could not predict which side would win ([arXiv 2611.20455, Nov 2026](https://arxiv.org/html/2611.20455) [full, first part]).

**Would look dated:** equal-weight RRF with 60 as the only rule.
**Would look right:** each channel's rank and score kept visible, weights settable per corpus, and the host able to fuse. The project's own finding that equal RRF lost to vectors alone agrees with this literature.

## 6. Rerankers

- *Value.* On BrowseComp-Plus, reranking the top 50 lifted nDCG@5 from 19.7 to 46.1. Medium reasoning *with* reranking beat high reasoning *without* (58.0 % against 51.2 %) in a third of the time (60 s against 185 s). A 0.6B cross-encoder kept most of the gain (52.9 % against 56.0 % for a listwise LLM). ([Sharifymoghaddam and Lin, arXiv 2601.14224, v2 Jun 2026](https://arxiv.org/html/2601.14224v2) [full])
- *Order of size.* HAKARI-Bench: Qwen3-Reranker-0.6B 68.0 against 65.5 for the best dense model in the same role.
- *Doubts.* A reasoning reranker showed no clear advantage, as it misread keyword-style queries (arXiv 2602.21456). A cross-encoder over 30 candidates cost about 1.6 s on one group's machine (Fusion Tax).
- *Place.* A separate step after retrieval, over 10 to 100 candidates. Azure runs its semantic ranker after RRF ([Microsoft](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking) [search]). OpenAI's retrieval API has a ranker set to `auto` that can be turned off ([docs](https://developers.openai.com/api/docs/guides/retrieval) [full]).

**Would look dated:** no way to put a model between the ranked list and the packing of passages. **Would look right:** hand out a deep list, let the host reorder it, then pack by the host's order. A text search for "rerank" and "reorder" in the design folder finds no such step, and `evidence.md` packs from the engine's own order; the author should check.

## 7. Retrieval for LLM applications

**From one shot to a loop.** In 2023 the usual form was: embed the question, take the top k, answer *(from memory, not confirmed on a page)*. In 2026:

- Mistral's Agentic Search (20 Aug 2026) gives the model `search`, `open`, `navigate`, `read` and `grep` over an index. On financial filings, correctness went from 26.7 % (one shot) to 86 %; adding the navigation tools cut tokens by 24 to 34 %. The index "identifies likely sources"; the agent decides what to inspect. ([Mistral](https://www.mistral.ai/news/agentic-search) [full], vendor)
- Pi-Serini's three tools are the same idea: search once and **keep up to 1,000 hits**, show five, let the model browse the kept list, read a document by lines. Recall surfaced rose from 70.5 % at depth 5 to 95.8 % at 1,000.
- OpenAI's vector stores cut into 800 tokens with 400 overlapping, return 10 results by default and 50 at most, can rewrite the query, and filter by attributes ([docs](https://developers.openai.com/api/docs/guides/retrieval) [full]).

**Grep-like tools and coding agents.**

- Anthropic (29 Sep 2025) describes "just in time" loading with glob and grep, which avoids stale indexes, and a mixed strategy for less changing material ([engineering blog](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) [full]).
- Cursor (6 Nov 2025) reported 12.5 % better answers with semantic search *added* to grep ([blog](https://cursor.com/blog/semsearch) [full], vendor). Its present search page redirected me to a "Grok Build" page that describes an exact, on-device "Instant Grep" index and says it "does not store embeddings of your codebase for search" ([docs](https://docs.grok.com/build/agents-window/agent/tools/search.md) [full]). *Whether this means Cursor dropped semantic search is not confirmed.*
- Grep beat vectors in every pairing when results came straight into the context; when they came as files, vectors won 5 of 10. The same model and tool scored 93.1 % in one harness and 76.7 % in another. 116 questions. ([arXiv 2605.15184, May 2026](https://arxiv.org/html/2605.15184) [full])
- For finding code, changing the search tool moved the result by about 0.04; changing the model, by up to 0.30. Letting an LLM add likely identifiers brought BM25 level with or above dense in the development sets (0.613 against 0.532), and about level on the sealed set (0.534 against 0.533). (arXiv 2611.20455)

**Long context.** Chroma (14 Jul 2025): all 18 models got worse as input grew; short focused prompts of about 300 tokens beat full ones of 113,000 ([report](https://www.trychroma.com/research/context-rot) [full], vendor of a vector store). **The other side:** in a small 2026 case study, putting everything in was more often right, 73.1 % against 65.4 %, at **26 times** the tokens ([arXiv 2606.20898, Jun 2026](https://arxiv.org/abs/2606.20898) [abstract]). In a survey of 45 to 58 firms a month, those expecting long context to dominate fell from 15.5 % to 6.7 % between January and March 2026, and intent to adopt hybrid rose from 10.3 % to 33.3 %; the publisher calls the data "directional" ([VentureBeat, 29 Apr 2026](https://venturebeat.com/data/the-retrieval-rebuild-why-hybrid-retrieval-intent-tripled-as-enterprise-rag-programs-hit-the-scale-wall) [full]). *Inference:* long windows remove the need for search in small collections, not in large ones.

**Budgets are now an ordinary parameter.** Brave: whole budget 8,192 tokens by default (1,024 to 32,768), 4,096 a page, a relevance threshold, optional fetch time ([docs](https://api-dashboard.search.brave.com/documentation/services/llm-context) [full]). Perplexity: `max_tokens` and `max_tokens_per_page` ([docs](https://docs.perplexity.ai/docs/agent-api/tools/web-search) [full]). Both count **tokens**, not bytes.

**Citation.** Claude's API takes search results as blocks with a required `source` (any stable string), `title` and a list of text blocks, and cites from them ([docs](https://platform.claude.com/docs/en/build-with-claude/search-results) [part]). TREC 2025 scores support sentence by sentence; systems' weighted precision ran from about 0.03 to 0.84.

**MCP, version 2026-07-28.** The protocol became **stateless**: no sessions; a server that needs state hands out its own handle as an ordinary argument. Results may carry any JSON; tool lists should come in a fixed order, to help prompt caches; features get at least twelve months' notice before removal. ([changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog.md) [full])

**What an LLM application asks of a search tool now** *(inference, from the above)*: several queries at once; a size limit; a deep list that can be paged without searching again; reading on inside a document; exact find; stable source ids and line ranges; an honest "nothing found"; filters; freshness; the same answer when asked again.

**On abstaining**: Agent Retrieval Bench found no retriever that reliably says "nothing here fits" ([Jul 2026](https://huggingface.co/papers/2607.24882.md) [full]). It also scores by useful context within a token budget, close to the project's own "facts within 6,000 bytes".

**Would look dated:** a one-shot pack as the *only* tool; a list capped at 100; state held in a session.
**Would look right:** budgeted, cited passages with a named account of what was not searched (I found no engine that offers the last to a model; that is not proof there is none), beside `find` and `read` over the same index; self-contained cursors, which fit the new MCP.

## 8. Evaluation

- *Public sets are worn out.* RTEB (NeurIPS 2026): 48 sets, **28 kept private**; its ranking of 20 models agrees only weakly with BEIR and MTEB (Spearman 0.38). The hardest field is agents' code search, best 0.48 nDCG@10. ([NeurIPS](https://neurips.cc/virtual/2026/poster/139103) [abstract]) **On the other side** HAKARI-Bench says private sets cannot be checked by others [search], and shows small samples reproduce official rankings (Spearman above 0.97), though absolute scores do not match.
- *Agent benchmarks* measure the answer, the searches spent and the tokens: BrowseComp-Plus, SAGE, Agent Retrieval Bench.
- *From relevance to usefulness.* "Redefining Retrieval Evaluation in the Era of LLMs" says nDCG assumes a human reading downwards and ignores distracting passages; its measure tracks answer accuracy up to 36 % better in correlation ([arXiv 2510.21440, Oct 2025](https://arxiv.org/abs/2510.21440) [abstract]).
- *LLM judges.* At TREC 2025 they ranked whole systems much as people did, but agreed poorly on single documents (best kappa about 0.21). Dagstuhl seminar 25391 (Sept 2025) warns of circularity when judge and system share a model, and calls RAG evaluation still exploratory ([report](https://drops.dagstuhl.de/storage/04dagstuhl-reports/volume15/issue09/25391/html/DagRep.15.9.71/DagRep.15.9.71.html) [full, first part]).

**Would look dated:** a claim resting on BEIR averages. **Would look right:** a frozen held-out set of one's own, measured by facts found within a budget and by right silence; and a strong, tuned BM25 as the opponent, whose absence two of the 2026 papers criticise (Pi-Serini; arXiv 2611.20455).

## 9. Commerce

- *Hybrid, live.* Target runs a Solr inverted index and vectors (384 numbers, CPU) side by side on every query. Against words only: clicks +0.97 %, orders +0.98 %, demand per visitor +1.10 %, **empty results about halved.** Five filters taken from the query (type, category, brand, gender, size) lifted first-result precision from 0.890 to 0.929. No learned ranking or personalisation in the described system. ([arXiv 2609.31498](https://arxiv.org/html/2609.31498) [full])
- *Offline gains may vanish.* IKEA's better-trained dense model gained 2.6 % in category accuracy offline and saw no significant change live ([arXiv 2605.00353, SIGIR '26](https://arxiv.org/html/2605.00353v1) [full]).
- *LLMs read the query, mostly ahead of time.* Instacart: a large model tags frequent queries offline, about 98 % are served from a cache, the rest by a tuned 8B model at about 300 ms; complaints about rare queries fell by half ([21 Nov 2025](https://company.instacart.com/tech-innovation/building-the-intent-engine-how-instacart-is-revamping-query-understanding-with-llms) [full]).
- *LLMs label, a learned ranker ranks.* Millions of LLM-made labels added to the App Store's ranker: +0.24 % conversion worldwide ([arXiv 2602.23234, 2026](https://arxiv.org/abs/2602.23234) [abstract]). Walmart publishes on LLM labels and on personalised ranking with behaviour data ([2502.15990](https://arxiv.org/pdf/2502.15990), [2508.09636](https://arxiv.org/pdf/2508.09636) [search]).
- *The challenger: generative retrieval.* A model writes product codes instead of looking words up. Kuaishou replaced its inverted-index branch: orders +0.71 %. Replacing nearly all branches gave more clicks but no significant change in orders, and **the inverted index was still better at obeying newly injected words** (0.761 against 0.553) ([OneRetrieval, arXiv 2606.13533, Jun 2026](https://arxiv.org/html/2606.13533v1) [full]). Shopify says its model reaches quality "comparable to" its existing stack ([arXiv 2611.08804, Nov 2026](https://arxiv.org/abs/2611.08804) [abstract]). Both need very large behaviour data and accelerators *(inference)*.
- *Agents as shoppers.* The Universal Commerce Protocol, by Google and Shopify with others, defines catalogue search, version 2026-08-25: free text, filters on category and price, `cursor` and `limit`, optional `total_count`, buyer context that may inform relevance; over REST or an MCP tool `search_catalog`. No sort order and no facets on that page. ([UCP](https://ucp.dev/latest/specification/shopping/catalog/search/) [full])

**Would look dated:** words only, with no place for a vector channel, query-derived filters or a learned score. **Would look right:** exact filters and facets, brand and model names kept literal, the shop's own figure as an input, instant change of words without retraining, a short path to UCP.

## 10. Languages and tokenisation

- *Dense against words, Indic* (NanoIndicQA, nDCG@10): Tamil **0.293 / 0.642**, Hindi 0.455 / 0.651, Kannada 0.473 / 0.704, Malayalam 0.653 / 0.821, Bengali 0.697 / 0.777, Telugu **0.767 / 0.719** (words first, dense second). Dense leads in ten of eleven on this pair; a reranked hybrid is best in Punjabi. For Tamil the hybrid (0.455) is *worse* than dense alone, though it finds 95 % within 100. ([HAKARI](https://hakari-bench-leaderboard.hf.space/docs/benchmark-tasks/NanoIndicQA) and [Tamil page](https://hakari-bench-leaderboard.hf.space/docs/benchmark-tasks/NanoIndicQA/ta) [full]) The page blames transliteration, paraphrase and long paragraphs. **The BM25 tokeniser for Tamil is not stated**, so how much is the analyser's fault is unknown.
- *Analysers in use.* Lucene ships a Tamil analyser: standard tokeniser, Indic normalisation, stop words, Snowball stemmer ([Lucene 10.5](https://lucene.apache.org/core/10_5_0/analysis/common/org/apache/lucene/analysis/ta/TamilAnalyzer.html) [full]). HAKARI-Bench used morphological analysers for Chinese, Japanese, Korean, Thai and Vietnamese.
- *Stemming.* It helped in Bengali and Marathi ([GlobalNLP 2025](https://aclanthology.org/anthology-files/pdf/globalnlp/2025.globalnlp-1.20.pdf) [search]). For Kazakh, which also piles up endings, an informal test gave 0.754 with a stemmer against 0.690 without ([post](https://huggingface.co/datasets/Tim2190/kaz-rag-search-benchmark/discussions/2) [search]).
- *Subwords for BM25.* A multilingual WordPiece vocabulary gave good signals "out of the box" in 11 languages, and often helped beside an ordinary analyser ([arXiv 2210.05481, 2022](https://arxiv.org/abs/2210.05481) [abstract]). For 17 Indic languages, script-specific normalisation helps, and Unigram keeps word parts better than BPE; this was tested for language models, not search ([Findings of ACL 2026](https://aclanthology.org/2026.findings-acl.1632/) [abstract]).

**Would look dated:** whitespace words and light folding for Tamil; one analyser per index with no second reading of the same text. **Would look right:** the analyser named in the plan, so a better one can be added without breaking agreement; Tamil measured separately; a vector channel for paraphrase and romanised Tamil, unproven here.

---

## Direction to 2031

There are few real forecasts, and none I found names BM25.

- *Forecast, Gartner:* by 2030 AI agents will start most enterprise data interactions ([abstract](https://www.gartner.com/en/documents/8737389) [search]; the page refused me). By 2028, 80 % of generative-AI business applications will be built on existing data platforms ([release, 2 Jun 2025](https://www.gartner.com/en/newsroom/press-releases/2025-06-02-gartner-predicts-by-2028-80-percent-of-genai-business-apps-will-be-developed-on-existing-data-management-platforms) [search]).
- *Opinion:* asked whether RAG will replace ranked search for end users, 16 of 30 at Dagstuhl said no and 13 yes (2025).
- *Forecast, Pi-Serini's authors:* gains will come more from helping agents use what they already retrieve than from better retrievers alone. Ground: their one benchmark.
- *My forecast, moderate confidence:* the inverted index stays as one channel, because agents write keywords, exact names matter, and it is cheap. Ground: sections 1, 3 and 9. What would overturn it: agents trained to write for dense search, or generative retrieval that takes new items and words without delay.
- *My forecast, moderate confidence:* by 2031 a vector channel is expected even on a phone, and the platform supplies the model. Ground: section 2.
- *My forecast, low confidence:* fusion rules, vector codes and tool protocols will each change at least once more. Ground: each changed within the last two years.

**The two-sided point for the author.** The strongest 2026 evidence *for* lexical search has an agent in front that rewrites the question and searches again. With a person typing one plain question, the evidence points to hybrid. A design should say which of the two each claim rests on.

## What I could not find or confirm

- Any survey of how much production search is purely lexical, hybrid or dense.
- Any source that asks for, or measures the value of, scores equal **to the last bit** across machines. The nearest is MongoDB's consistent ranking.
- Any test of Tamil analysers (stemmer, character pieces, subwords) for search, or a sizeable public Tamil retrieval set.
- Whether Cursor still uses semantic search.
- Learned-sparse support in Vespa and Qdrant, and any 2026 production report on MUVERA.
- 2026 engineering write-ups from Amazon, Etsy, Zalando or DoorDash; searches did not bring them up. Personalisation is therefore thinly covered.
- TREC 2026 results. Gartner's page (403).
- Late-interaction and sparse averages over all languages in HAKARI-Bench; only English places were visible.
- Everything marked [search], and the 2023 description in section 7.

## What was read

**Local, whole:** `docs/vision/README.md`, `docs/vision/research.md`, `docs/vision/design/other-searches.md`, `docs/vision/design/evidence.md`.
**Local, in part:** `design/plan-and-scoring.md` lines 1 to 200; `design/commerce.md` lines 1 to 130. Nothing else in the repository but one text search of the design folder, so a remark that something is absent holds only for these parts.

**Web:** about 60 different pages or papers opened with usable text; about 15 further links are cited from search summaries and marked (73 different links in all). Four papers were first tried as PDF, could not be read, and were read as web text instead. **Longer than the tool shows at once, so read only in their first part:** Lucene news, the Fusion Tax, arXiv 2611.20455, 2611.06859, 2602.21456, 2606.13533, Agent Retrieval Bench, the Dagstuhl report. HAKARI-Bench was read in three parts. No figure was recomputed and no program was run.
