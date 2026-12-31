# HYP-4. Stop, say what is final, and go on later

**Status: Proposed. A question for research, not a decision to build resumable execution.** Written 24 December 2026 for [S8-T14](../../tasks/S8-T14.md), from the [first researcher's file](sources-1-exact-and-elastic.md) (its candidate C4). Nothing here is adopted.

**Whose a figure is:** *(source, whole / part / abstract)* is a published figure and how much of its source the researcher read. *(repo)* is this repository's. *(proposal)* is the researcher's own choice.

## The hypothesis

The [brief](../reviews/2026-12-24-evidence-product-design-brief.md) (section 2) asks for an executor that is bound by resources and gets further step by step. It compares a fixed limit of work with a goal named by the host and a bounded number of further passes, all within one view that the asker has a right to. It returns an exact answer only where a bound proves it. It asks for a token to go on with unfinished work, which is not the cursor of a page. It does not claim that more work always gives a better answer.

## The question registered

> **On a tree of folders whose texts are alike inside a folder, does a search that visits folders from the best bound down have all of the first 10 places proved final after a quarter of the postings, for at least half of the questions of three words, and does stopping and going on give the full run's answer bit for bit at under 10 % more work?**

One changed bit refutes it. So does fewer than 3 final places at half the work. Between that and the question's own mark: open, neither passed nor refuted *(added at the test)*. All numbers are proposals, for an invented tree. The researcher expects the second to happen where folders are *not* alike inside; that case is run and reported beside it.

## What is published

- **Nearest over word lists.** Mackenzie, Petri, Moffat, [Anytime Ranking on Document-Ordered Indexes](https://arxiv.org/pdf/2104.08976), accepted to TOIS 2021, reviewed *(about three quarters)*. It is the brief's own source. Documents are grouped by topic, and each range has a bound for each word, for fixed k1 and b. The most promising range comes first. The answer is exact once the rest cannot beat the k-th score. Stopped early, the overlap with the exact list was 0.348 after 1 range of 123, 0.820 after 10 and 0.989 after 50. In the parts read the answer carries no certificate, and there is no way to go on.
- **The certified prefix is published.** Zhang, [Top-K Is Not a Budget for Hybrid Retrieval](https://arxiv.org/pdf/2609.15143), 14 September 2026, a preprint *(whole)*. A budget of reads goes in and **the exact first part of the full list** comes out. It works on two finished rankings that are joined by rank, not inside word lists. An exact first 20 took 311 reads at the median and 196,410 at the 95th percentile. So the idea of an answer that says how much of it is final is **not new**.
- **A budget in postings.** Lin, Trotman, [Anytime Ranking for Impact-Ordered Indexes](https://cs.uwaterloo.ca/~jimmylin/publications/Lin_Trotman_ICTIR2015.pdf), ICTIR 2015, reviewed *(part)*: the budget is counted in postings, because asking the clock costs too much. Not exact. A new k1 or weight breaks its order of lists.
- **A general method.** Sui, Tang, [Certify the Decision, Not Every Score](https://arxiv.org/pdf/2610.14996), October 2026, a preprint *(abstract)*: an exact choice after 630 of 3,150 costly evaluations.
- **Diversity.** Qin, Yu, Chang, [Diversifying Top-K Results](https://arxiv.org/pdf/1208.0076), PVLDB 2012, reviewed *(abstract)*: a method that streams or bounds can be given an exact point to stop. A cap by label is the easier case.
- **Paging elsewhere.** In Lucene a next page walks the lists again from the start ([source](https://raw.githubusercontent.com/apache/lucene/main/lucene/core/src/java/org/apache/lucene/search/TopScoreDocCollector.java), *most*).

**Contradictions, kept.** None between these sources. There is a limit on all of them: the ranges of Anytime Ranking were made by grouping documents by topic. Our folders are made by people, and nobody has measured whether they are alike enough.

## What was not found

After the first researcher's 19 searches (among them: resumable top-k and `search_after`; a partial top-k with a certificate, an exact prefix and a continuation token; top-k with a cap for each group; memory pressure with the same results), no published work was found that:

- joins ranges, a certificate of what is final, and a token to go on, over word lists;
- resumes a stopped top-k over word lists;
- gives back memory in the middle of a question and proves the answer unchanged.

The parts are known. **The join is what a test could speak about, not the idea.** One search service, English only: weak evidence.

## What the design already holds

- **A budget for a leaf** ([an instance among others](../design/instance-among-others.md), "The leaf's budget"): time, postings, bytes and class, looked at every 4,096 postings. Over the limit from the start: `too_expensive`, before any work. A stop gives the state `partial` and a bound of what might be missing, made from the plan alone. [F-101](../failure-register.md) names the danger, and [VQ-103](../open-questions.md) asks whether that bound says "may have changed" nearly always.
- **What an answer must say** ([the answer](../spec/06-answer.md)): SPEC-ANSWER-09, 10 and 15.
- **A cursor for a page** (SPEC-MERGE-09, [several indexes](../design/several-indexes.md#pages)): the plan's id, the place of the last hit, groups shown, the digest of the data and of the asker's rights. Page two after an update is not decided (VQ-326).
- **A search that already stops and goes on:** the pattern search ([decision 0006](../../decisions/0006-pattern-search.md)). It ends a page at a budget of 2 s, says so, and gives a cursor bound to the generation and to a digest of the request. It lists lines in path order and ranks nothing, so it never has to say what is final.
- **Who may lower the effort:** only the request ([VD-12](../decisions.md), [adaptation 1](../hardware-adaptation.md#1-the-rule-before-everything-else)). A question over its memory limit stops with an error; it does not answer less.

**Not there:** which places of a partial list are already final; a bound tighter than the plan's; a token to go on inside one question.

## What a token would have to bind

A token for unfinished work is **not** a page's cursor. A cursor says: this list is complete up to here, give me what comes after. A token says: this list may still change, go on working on it.

| It must hold | Why |
| --- | --- |
| The plan's digest | Another weight, k1 or average is another ranking |
| The generation of the index, or the digest of the data | After an update the bounds and the passage numbers are others. It then ends as `moved`; it is not joined |
| The digest of the asker's rights and scope | Another asker must not go on with it. **Rights are asked again at each step,** and a right taken away ends the token |
| The ranges done, or the place in their fixed order | So that nothing is counted twice or left out |
| The items kept, with their scores and groups | They set the score to beat |
| The largest bound of what is left | It says what is final |
| The work already used, and a time after which the token is dead | So that many small steps do not get round a limit |

**Limits:** a largest size; nothing kept in the engine beyond a bound that is counted in a budget; a token that was changed is refused. If the token travels, it holds keys of passages in the clear, so a host treats it like the answer itself.

**What the count in a token does not do** *(added 24 December 2026, after a [review comment](../reviews/2026-12-24-purpose-bounded-evidence-search-answered.md#10-a-fourth-comment))*. It bounds one chain of steps. It does not bound the question. A valid token can be used twice: with a limit of 10 and a token that says 6, two steps of 4 each pass their check, and 14 is spent *(arithmetic)*. A signature and a time of death do not stop that. So either the limit is said to hold for a chain only, and the host admits and charges each use of a token, or the host keeps a ledger in which a token is spent once, with rules for a lost reply, a step that failed, a cancelled question and a restart. That state lies with the host and not in the engine. Which of the two it is, is open ([VQ-353](../open-questions.md)), and until it is answered the limit is not called hard.

**One case only a person can see** *(the author's note)*. A caller may show the part that is not final as if it were. The answer must name the count of final places as a field, not as a sentence.

## The candidate

All marks are the researcher's **proposals**.

### 4a. Ranges, a certificate and a token

- **Mechanism:** passages lie in path order, so a folder is a range of passage numbers. Each range has a bound for this plan. The best bound is visited first. At any stop let B be the largest bound of the ranges left. **Every place whose score is above B is final.** With a cap for each group, the final part is the longest one that no unseen item could push out. That needs its own proof, which nobody has written here.
- **It stands on HYP-1.** A range's bound that lies a few units below a real score would call a place final that is not.
- **Smallest refutation:** the counting program ([skip_count.py](../../../scripts/research/skip_count.py)) with 50 to 500 ranges. After each range record how many of the first 10 are final. Stop, go on, and compare with the full run.
- **Baseline:** passage order with the plan's bound; and beginning again from nothing.
- **Data and licence:** the invented tree, with folders alike inside and not alike. The repository's own.
- **Pass:** half of the three-word questions have all 10 places final after a quarter of the postings; going on costs under 10 % more than one run; no bit differs. **Stop:** under 3 places final at half the work.
- **Cost:** small as a count. In the engine: bounds for each word and range, made at question time or stored, and a token in a public interface.
- **The maintainer's before it starts:** nothing for the count. The token is a new capability and a public form; both are his.

**Where it could matter.** Below a millisecond nobody needs to stop. It is for a large library on a phone in the background, or for one leaf among many.

## Not to be built, and what would reopen it

| Do not build | Why | What reopens it |
| --- | --- | --- |
| A token in the engine now | A question on one index of phone size takes under a millisecond for one common word *(repo)*. Nobody has a question that needs it | 4a passes, **and** a named user whose questions pass their time limit |
| Lists in order of score, for an anytime mode | A plan brings its own weights, so the order is wrong for most plans | Plans with one fixed setting |
| A mode in which the engine itself lowers the effort | VD-12: only the request may | The maintainer's decision |
| A goal such as "stop when the evidence is enough" inside the engine | Whether evidence is enough is a judgement by a model or a person, and the engine has neither (INV-01) | A goal that can be counted, such as a number of final places, asked for by the host |

## The order to try them

1. HYP-1's step 1a. A certificate stands on its margin.
2. **4a's count on the invented tree.** Like 1a it needs no decision, download or phone.
3. The proof for caps, only if the count passes.
4. Nothing in the engine before a named need.

*Added 31 December 2026 ([S8-T71](../../tasks/S8-T71.md)): 4a was searched for a counter-example [on paper](hyp-4-on-paper.md). Inside the registered question (folders, the default order, at most one cap) neither the author (2,397,884 stops) nor the tester (81,752,976) found one, on small trees. What breaks lies outside it: a second cap in the leaf, `per_file` with `collapse`, an order that does not begin with the score, ranks and counts, and rights. Nothing above was changed.*
