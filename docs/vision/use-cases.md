# Use cases: what each kind of search needs

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build. These are not yet use cases in the sense of the
[use-case library](../use-cases/README.md); each needs its own `UC` document before anything is built.

## 1. The needs, side by side

**A** = cannot do without it. **B** = clearly better with it. **–** = not needed. "Today" is the present engine: yes, part or no.

| Capability | General | Commerce | LLM | Music | Banking | Personal | Today |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Words, BM25, fields | A | A | A | A | A | A | Yes |
| Exact phrase, prefix, pattern | B | B | A | B | A | A | Yes (`find`, `scan`) |
| Misspellings | A | A | B | A | B | A | Part (`fuzzy-v1`: only for words found nowhere) |
| Many languages, accents, scripts | A | A | A | A | A | A | Part (Unicode words, Tamil tested; no Chinese or Japanese word splitting) |
| Synonyms | B | A | B | B | B | – | No |
| Sound-alike and other-script names | – | B | – | A | B | B | No |
| Typed values: number, date, tag, yes/no | B | A | B | B | A | B | No |
| Filters before ranking | A | A | A | A | A | A | Part (rights, folder prefix) |
| Facets and counts | B | A | – | B | B | – | No |
| Sort by a value | B | A | – | B | A | A (date) | No |
| The operator's own figure in ranking (stock, popularity) | B | A | – | A | – | B | No |
| Side values that change fast | – | A | – | B | B | – | No |
| Meaning (vectors) | B | B | A | B | B | B | Part (library core; not in a `searchd`-built index; [CAP-21](../requirements/cap-21-host-supplied-vectors.md) is Proposed) |
| Passages with exact citation | B | – | A | – | A | B | Yes |
| Budget in bytes or tokens | – | – | A | – | – | – | No (host does it) |
| "Not found" kept apart from "not searched" | B | B | A | – | A | A | Part (`pending_files`, `truncated`) |
| Rights per document | B | B | A | – | A | B | Yes, labels |
| Record of who asked and what was shown | – | – | B | – | A | – | No |
| Kept until, and provably erased | B | B | B | – | A | A | No |
| Works with no network | B | B | A | A | B | A | Yes |
| Origin per instance | B | A | A | B | A | A | Part (root, path, lines) |
| Suggestions while typing | B | A | – | A | B | A | Part (prefix in `find`) |

The first two columns to be served, **commerce and LLM applications, share more than they seem to**: filters, coverage, fields, origin. They differ in what comes
out. Commerce wants a page of items with counts. A model wants few passages, complete and cited.

## 2. How quality is measured, everywhere

Wishing for "recall and precision" is not a measure. Each phase names its set, its figure and its floor **before** the work.

| Question | Figure | Notes |
| --- | --- | --- |
| Is the good thing found at all? | **Recall@k**, k large (100) | Needs judged answers. For the network: against **one combined index**, recall must be 1.0 in class A |
| Is the top right? | nDCG@10, MRR@10, success@1 | As in the present [evaluation](../evaluation.md) |
| Is there rubbish in the top? | **Precision@k**; share of plainly wrong results | |
| Are the needed **facts** in the evidence? | Share of required facts present **within the byte budget** | The present [local-context score](../local-context-score.md) does this |
| Does it stay silent when there is nothing? | False finds on questions with no answer | Present [evaluation](../evaluation.md) has such questions |
| Is what is missing said? | Coverage right in all tests with switched-off parts | A fault is a failure, not a percentage |

**Unjudged is not wrong.** A new method finds things nobody judged. So the share of unjudged results in the top 10 is always printed next to the score.
**Three sets**: one to tune on, one held out, one that is new each phase. **Per kind of question**, not only the mean: names, numbers, phrases, descriptions, misspelled, other languages.
Personal data is never used in the open repository.

**Small sets mislead.** A change that finds the facts in only 78 % of such cases still passes 12 of 12 one time in twenty (*arithmetic*). So each comparison is **paired**, question by question, and "more than its noise" means: the 95 % interval of the mean difference, found by drawing the questions again many times, does not touch zero. About 160 cases show a gain of ten
points if one case in five changes; five points need about 470 (*arithmetic*, 80 % chance to see it, the second with 15 % changing).

**Where we stand**: 290 questions, 95 of them graded, MRR@10 0.920 on content, success@1 0.832 ([evaluation](../evaluation.md)). Facts within 6,000 bytes: 29 of 38 cases to tune on, 12 of 12 held out
([local-context score](../local-context-score.md)). WANDS sample of 10,000 products: nDCG@10 0.6866 ([benchmark](../relevance-benchmark.md)). All are **small sets**: good for catching a fall, too small to claim excellence.

## 3. LLM applications

**What a model needs that a person does not:** the answer's evidence in few bytes; each piece whole enough to understand; the exact source; and a clear statement of what was not
searched. It cannot look at a page and feel that something is missing.

**First, on one instance:**

1. **An evidence call with a budget.** In: question, filters, bytes. Out: passages in order of use, neighbours joined, doubles removed, each with file, lines, version, reason. Never over the budget. If the best evidence does not fit, say so.
2. **One vocabulary of coverage**: searched, not read, waiting, no right, late. The same words on one device and in a network. This is the present plan's [S7-T5](../journey/03-next.md), which should be shaped with the network's
   [coverage](distributed-search.md#8-what-the-asker-is-told-when-part-of-the-network-did-not-answer) in mind.
3. **A plain sentence for the model**, made by a fixed rule from coverage: "Searched 352 of 412 parts. 33 cannot hold a match. 17 were not asked, and 10 did not give a usable answer. Nothing was found in those searched."
4. **Narrowing**: by file, folder, kind, date.
5. **Meaning**, through vectors the host supplies (CAP-21), as a second list and never as a replacement: names and numbers are lost by vectors, paraphrases by words.
6. **Several questions in one call.** Models split a task. One call with four questions and one budget is cheaper than four, and doubles are removed across them.

**Also needed, and not solved by passages:** questions that want a **count or a list** ("how many contracts end in May"). They need typed values and an exact total (item 1 of [commerce](#4-commerce)), and the evidence call must say that a few passages are not the whole list. Tables, kept whole as one passage. Text out of PDF and office files,
which is the host's work. Separate customers of one service, in separate stores. A budget in tokens beside bytes, with the host's own counting.

**In a network:** plain-language questions and vectors cannot be skipped safely by routing ([why](distributed-search.md#11-routing-whom-not-to-ask)). So either all are asked, or the answer says who was not.

**Measured by:** facts within 2,000, 6,000 and 20,000 bytes; share of cited spans that hold the claim; right silence; bytes per found fact; number of calls a real model needs to finish a task.

**Not in the engine:** writing the answer, judging truth, calling a model (INV-01). A reranker may run at the host, over the list the engine gives.

**The danger:** text in the index that speaks to the model ("ignore your instructions"). The engine marks all passages as quoted data with origin. It cannot make them harmless ([F-24](failure-register.md)).

## 4. Commerce

**First, on one instance:**

1. **Typed values** (price, stock, brand, size, date) and **filters** applied before ranking. A field and its type are declared.
2. **Facets** with counts, and how exact they are.
3. **Sort** by a value, and the shop's figure **inside coarse steps of the text score** by default. The plan names the step; items in one step count as equally good matches, and among them the shop's figure decides. As a plain tie-breaker it would do almost nothing, since two exact scores seldom tie. Someone asking for "red boots" must not get
   popular blue ones, and the steps see to that. Mixing by a declared formula is possible too, and shows in the reasons. How coarse the steps should be is to be measured on judged sets.
4. **Misspellings also for words that exist.** Today a correction fires only when no passage has the word. In shops "addidas" may stand in some product text and hide thousands. A new rule, weighed by rarity, with a test for the harm it does.
5. **Synonyms** as a versioned list, one-way or both ways, written into the plan and visible in the reasons.
6. **Variants**: one shoe in twelve sizes is one result. This is the group cap, which merges exactly.
7. **Side values** for price and stock with an age ([writes](writes-at-scale.md#6-freshness-stated)).
8. **Placed results**: rules that pin or hide are applied at the end and **labelled in the answer**. Whether a buyer is told that a place is paid is for the shop and the law. The engine makes it impossible for the *application* not to know.

**What a real shop also needs,** in the order we would take it:

- several choices inside one facet, where a facet's counts ignore its own filter (every shop has it: part of item 2);
- a category tree; price and stock per store or customer group; units and currencies;
- a full reload beside the live index, then a switch;
- a list of searches with no result; two rankings compared on live traffic (the host decides who sees which, the engine runs both plans);
- the nearest store (distance as a value). Last, since it is a data type of its own.

**Measured by:** nDCG@10 on WANDS (all 480 questions, not the present 47) and later on Shopping Queries in three languages; share of questions with no result; share of results breaking a filter (must be 0); p95 with
filters and facets at 100,000 and 1 million items.

**A new shape of data.** Today the unit is a file cut into passages. A product is a small record of fields. The repository's own trial learned this: one short passage per product gave nDCG@10 0.6866, five long ones 0.5562
([benchmark](../relevance-benchmark.md)). So **records with declared fields** become a second kind of document beside files.

**Honest limit.** Shops earn from clicks and sales. Learning from them is a large field, and needs data this project does not have. We provide the place (a figure, a second-stage reranker) and not the model.

## 5. Banking

Exact, complete, provable, private. Little of it is about ranking.

- **Exact finding and all of it**: account numbers, names, amounts, dates; sorted; with a true total. So the exact mode has **no approximate step** and refuses a partial answer if asked (`require_complete`): an error instead of a list with a gap.
- **Audit**: who asked, with which right, which plan, which results, which versions of the data. Append only, chained by hashes, kept outside the engine.
- **Rights** down to the document and the field; strong separation of customers by separate stores, as the present document says ([authorization](../authorization.md)).
- **Kept until** and **erased** can both be asked of one record. The engine applies the operator's rule and records it. It does not decide the law.
- **Encryption at rest** of index and copies: by the storage or the host, demanded by the design and not written by us. **A second person's approval** for a wide search. **When a record was valid** as a declared date field, apart from its version.
- **Whether a rule applies** (records rules, payment card rules, privacy law, by country) must be answered by the operator's own advisers. We name no compliance and claim none.

**Fit:** the core suits it, being exact, deterministic and readable. Certification, retention and support are not things an open project with one maintainer can promise. **Recommendation: keep
the design open for it, do not aim at it before phase 7.** Audit and `require_complete` are cheap and useful to others, so they come earlier.

## 6. Music

A search for **names, often half remembered, heard, or in another script**.

- Short fields (title, artist, album) with rules for names; first letters typed; words in another order.
- **Sound keys** per language, kept as a second, weaker field: the true name always stands above the sound-alike.
- **Other scripts**: one song, several spellings (an invented name: "Nilavazhagan", "Nilavalagan", நிலவழகன்). Best solved by **data**, known other names, then by rules, then by a model.
- Popularity decides among equals. For names it matters more than in text.
- Many versions of a song: one group.
- Rights by country are a filter. Suggestions must come at typing speed. Words for the machine ("play …") are taken off by the host before the search.
- Lyrics are text, and mostly someone's property. The index must not give them out whole.

**Measured by:** success@1 and success@3 on names, by kind of error (letter, sound, script, order). An open judged set must be found or made; we know of none that fits [not verified].
Finding music from *sound* is another field and not in this vision.

## 7. Personal search

The engine's home today: files on a phone or Mac, no network, one owner.

- Everything of one person: files, notes, mail, messages, photos' text. The host gives what the system lets it.
- **Date and kind** matter as much as words: "the letter from the school in spring".
- **Several devices.** The circle ([architecture](architecture.md#6-four-sizes-of-network)): which device holds it, and is it awake?
- **Mail threads, attachments and chats** are records with a parent, not files. When an app is deleted its index goes with it; copies at a helper stay until erased, and the person must be told so.
- **Privacy is absolute by default.** Nothing leaves without a choice.
- **Shared with family** without mixing: each has their own rights, and "who can see this" can be asked before sharing.

**Measured by:** the present sets; time to first result on the phone; battery per day; the share of searches that end in opening something, measured only on the device and told to nobody.

## 8. General search over a body of content

Documentation, a site, an archive. Words, fields, misspellings, highlighting, facets, languages. After commerce and LLM work it is mostly there. What is left is the visible part: good excerpts, suggestions, a simple way to
feed documents from a site map or a database, and the operator's own synonyms and stop words. **The open web is not a goal**: collecting it, and resisting those who game it, is another undertaking.

## 9. Order

1. Coverage words, budget and evidence (LLM), since they are planned already and shape all messages.
2. Meaning through host vectors (LLM), as this is essential there and only helpful in shops.
3. Records with typed values, filters (both).
4. Facets, sort, synonyms, misspellings (commerce).
5. Then the network. Names and sound (music), audit and retention (banking) when someone needs them.

The phases are in the [roadmap](gap-and-roadmap.md).
