# Part 12. What this specification leaves free

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

Whoever reads the documents of our engine sees many choices: one file per generation, a lock, Zig. **None of them is a rule here.** They are how one implementation reached the goal. This part says so outright, because a choice that everybody copies turns into a rule without anyone deciding it.

**SPEC-FREE-01.** Nothing in the list below MUST ever be a condition for conformance, and an implementation MAY choose it as it likes, as long as the answers stay the same.
*Why:* a rule that is not needed keeps someone out.
*Test:* not testable by vector: the suite speaks to an implementation only through messages, and so cannot see any of it.

| Free | What our engine does, only as an example |
| --- | --- |
| Language, build, libraries | Zig, with a reference in Python |
| How the index is stored, and when it is written | Whole generations, published at once, one lock |
| How candidates are found: lists, trees, scans, skipping | Posting lists read whole |
| Threads, memory, caches, kernels | One thread, fixed widths |
| Whether segments exist and how they are merged | None |
| Transport between instances | None yet |
| How a tree is formed, who merges, how wide it is | Nothing yet; the vision has a [proposal](../distributed-search.md#5-how-the-network-decides-the-levels-of-merging) |
| How weights, spellings and synonyms are found | Inside the engine |
| How words and vectors are fused | Reciprocal ranks, inside the engine |
| How an instance is found, how a realm is governed | Nothing yet |
| What an application looks like and says | The app's own |
| Whether to answer at all | The owner decides |

**SPEC-FREE-02.** An implementation MAY use any order of work, estimate or shortcut inside, if every value it sends is the one the rules give.
*Why:* speed comes from there.
*Test:* every vector, by `test_every_vector`.

**SPEC-FREE-03.** An implementation MAY speak other messages with instances it knows, and MUST NOT call them part of this specification.
*Why:* trials are how the next version is found.
*Test:* not testable by vector: by reading a claim.

**Two choices that look free and are not.** The **cutter**: passages are counted and scored, so two instances that share a list must cut alike ([part 13](13-passages.md)). And the **length** of a field: storing it rounded, as some engines do to save room, changes the score.

## If a decision is taken otherwise

None of VD-01 to VD-24 makes anything in the list a rule. If the maintainer wants copies to travel as our files, the segment format leaves this list and becomes the option `segments-v1`.

**Weakest point, by its author.** An unwritten rule is hard to see from inside. The first builder who does not know our engine will find some here, and each is a fault of this text.
