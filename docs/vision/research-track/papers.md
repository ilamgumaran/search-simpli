# Three directions a paper could take

**Status: Proposed. Outlines, not drafts.** Written 24 December 2026 for [S8-T14](../../tasks/S8-T14.md). The [brief](../reviews/2026-12-24-evidence-product-design-brief.md) (section 6) names the three. This page claims nothing new, names no authors and no venue. **Submission, authorship and any release beyond this repository are the maintainer's.**

An outline here says what would have to be *shown*. Each needs three things before a line of a paper is written: a question registered before its run, a result with its interval, and a second party who got the same.

## 1. Exact search that uses what the machine has, and says what is final

*Ties to:* [HYP-1](hyp-1-bounds-for-any-plan.md) 1a, 1b, 1d; [HYP-4](hyp-4-stop-and-go-on.md) 4a.

- **To be shown:** one bound, stored once as counts and lengths, serves every allowed plan in binary32, with a proof. With it, less memory, fewer cores or an earlier stop change the work and never the bits; and an answer that was stopped says which places are final. Measured cold, warm, under pressure and with updates running, on at least a computer and a phone, against a lean fixed search.
- **What would end it:** a part above the raised bound. Or the lean fixed search is as fast at every size tried, so that skipping has nothing to give. Or under 3 places are final at half the work.
- **Closest published work:** Grand and others, ECIR 2020 (pairs stored, model chosen at search time). Macdonald and Tonellotto, ICTIR 2017 (bounds when the model changes). Mackenzie and others, TOIS 2021 (ranges, early stop). Zhang, September 2026, a preprint (**the certified prefix, already published** for joined rankings). For a stated goal in place of a ranking, the certificate and the cheapest reads are published too: Nash and Ludäscher, EDBT 2004; Olston and Widom, VLDB 2000 ([HYP-5](hyp-5-a-stop-that-is-proved.md)). So a proved stop is no contribution by itself.
- **A second party must repeat:** the proof, read line by line. The program of bounds on another processor and compiler. The counts on a public collection whose terms allow it, since ours are on invented text.
- **What it may not say:** that bounds, MaxScore, ranges or certificates are ours.

## 2. Small writes, searchable at once, on a device with little memory

*Ties to:* [HYP-2](hyp-2-a-small-delta.md) 2a to 2d.

- **To be shown:** for text search with exact counts on a phone, how many bytes one change really writes, the file system's share apart; from what size a second part pays; what exact corrections cost against counts left too high; and that no crash state mixes old and new, with syncs loosened to what each platform promises. Compared with a whole rewrite, with segments, and with SQLite FTS5. Losses are shown beside gains.
- **What would end it:** the gain under 3 times at 1,700 files once corrections and overhead are counted. Or the waiting list hides it. Or FTS5 writes as little and is as exact in what it is asked.
- **Closest published work:** Anciaux and others, PVLDB 2015 (exact counts after deletes, on flash). Lester and others, CIKM 2005 (two partitions). Icing, source code (the shape, on phones, without figures). MicroNN, 2025, a vendor's preprint (the same shape for vectors).
- **A second party must repeat:** the bytes written, by the platform's own counters, on another phone model. The crash model, written anew from the text of the rules and not from our code. A real power cut, which nobody here has done.
- **What it may not say:** that the shape is new, that it is best everywhere, or anything about the engine from the model's tables. They are a model on invented data.

## 3. What one correctly grounded answer costs, with the index counted in

*Ties to:* [the protocol](benchmark-protocol.md); [HYP-3](hyp-3-vectors-by-cost.md) only if vectors are allowed.

- **To be shown:** in paired runs of one agent, the total cost for each correct and grounded answer, with build and updates inside, an interval, the share of questions that got dearer, and the number of questions from which an index repays itself. And how that number moves with the size of the folder. Abstentions reported beside it.
- **What would end it:** the pilot's saving under 10 %. Or the sign of the result turns with the price weights. Or the closed-book arm is right in over half. Or the interval holds no useful statement at a size that can be paid for.
- **Closest published work:** Tokens Per Correctness in "Over-searching", 2026, a preprint (**the measure exists**). "Code Isn't Memory", 2026, a preprint by a maker (cost for each solved task; build not given). zvec-grep's report, 2026, a vendor (build stated apart, no interval). BrowseComp-Plus, ACL 2026 (a fixed corpus).
- **A second party must repeat:** the scoring, from the published answers and rules. The runs, with their own account and the same registered settings, since models change under one name. The judge's agreement with people, with other people.
- **What it may not say:** anything about private folders from public sets. "As good as", unless the number of questions carried it: 900 to 2,600 for 3 points.

## Before any of them

1. The question stands in this folder, committed, before its run.
2. Scripts, seeds, commit, machine and system are given. Data is invented or public, with its licence.
3. Negative results are given in the same table.
4. Every source is read by a person or model that says how much of it was read. The [three files of sources](README.md) say so today, and **many rows were read in part or as abstracts only**. A paper needs the closest works read whole. First: FEXIPRO (SIGMOD 2017), the close counterpart of HYP-3's first candidate found at the test (JHQ, named here before, is an approximate method), the papers on mobile search that could not be opened, OzoneKV and SQLiteKV.
5. "No published work found that does this, after these searches" is the strongest sentence allowed. A few searches do not show that something is new.
6. No private folder, question or person appears in anything.
