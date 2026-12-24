# C4. Meaning beside words: vectors brought by the host

- **Step:** C4 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for B1c, A2, VD-58, VD-60, CAP-21's questions O-1 to O-6, and D-PARA
- **Depends on:** A2, B1c
- **Tools first:** T-01, T-04, T-06, T-07, T-10
- **Needs from the maintainer:** VD-58, VD-60, and CAP-21 approved by [the process](../../capability-process.md) (table below)
- **Size:** L: about 1,200 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6, who alone runs the held-out half; the orchestrator reviews and merges, and takes the phone figures
- **What moves:** a section of class `kept` (kind 12), two exported names (`ss_list_unembedded`, `ss_apply_vectors`), contracts, the package number; **once, the way vectors are compared**. Each is the maintainer's. From the first vector on, an older library can search such an index and not update it
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Before this task can start

| Question | What answers it |
| --- | --- |
| How does a host learn which passages lack a vector, what names a vector, where do vectors lie, 8 bits or 32, what of a question without a vector, must it name its model? (O-1 to O-6 of [CAP-21](../../requirements/cap-21-host-supplied-vectors.md)) | The maintainer's approval of CAP-21, with the changes [the design](../design/evidence.md#meaning-host-vectors) makes to it. One of them contradicts its draft on purpose: no new one-way flag, but kind 12 of B1's table |
| `binary32` in eight running sums, or whole numbers of 8 bits? (VD-58) | A measurement: VT-VEC-04, both forms on one judged set. It can be made in Python before any Zig, and is part 1 below |
| Is there a set of questions that share no word with their answer? (D-PARA) | 150 questions, half held out, written like C0's; vectors by the host app's model, with its name and licence. **It does not exist.** It is a task of its own, and the design has no step for it |
| Which model does the host use? | The host. Without its vectors nothing here can be judged |

| Decision | Written on the recommendation | If the maintainer decides otherwise |
| --- | --- | --- |
| [VD-58](../decisions.md) | `binary32`, eight running sums, changed once before anyone has vectors | *`whole`:* a quarter of the size, equal bits by nature; another kernel, another bound, and the loss in quality measured first |
| VD-60 | Words and meaning are joined by rank, `rrf_k` 60, as today | *Weighted scores:* a tuning set is needed that nobody has (VQ-13) |

## Why

Search by words misses a passage that says the same in other words. D-J2, the largest judged set, has no such questions at all, so nobody here knows how often. A host that has a model can turn passages and questions into vectors; the engine compares them and joins both lists. Today it can do so only for imported indexes, and one new vector would write the whole index again.

## What

By [meaning: host vectors](../design/evidence.md#meaning-host-vectors) and SPEC-SCORE-13, SPEC-SCORE-16, SPEC-DATA-16, SPEC-PLAN-13.

1. **The two forms compared** (VT-VEC-04), in Python on D-PARA's tuning half. **Stop** for VD-58.
2. *New* `core/vectors_section.zig`: kind 12, class `kept`, tied to its model's name and to the passages. The plain kernel in the order of sums of SPEC-SCORE-16 in place of `scoring.cosineSimilarity` and `cosineWide`, which `hybrid.semanticScore` uses.
3. `ss_list_unembedded` and `ss_apply_vectors`, by CAP-21's two-phase form. A call writes the vector file, the state and `MANIFEST`; everything else is kept, which needs B2's writer or a part of it, and [the seven rules in B1a](B1a-section-table-and-readers.md#the-rules-for-which-files-stay). **Which one is a question for the orchestrator:** the order of work names only B1 before this step.
4. The channel in `leaf.zig`; joining at the end, by rank, by the function that does it today (`hybrid.searchSparseTraced`'s last part), now in `merge.zig`'s neighbourhood.
5. Other libraries: those from B1 on refuse an update, and a question with a vector (VD-81); those before B1 refuse to open the folder, and can still replace the index by an import.

## Not in this task

Making vectors. Approximate search. Several models in one index. Wide registers (F2).

## Acceptance

1. VT-VEC-01: the vectors V-TREE-027, V-TREE-041, V-PLAN-029, 030, 048, 058 to 061. VT-VEC-02: 100,000 random pairs, lengths 1 to 4,096, bits equal to the model.
2. VT-VEC-03: an index without vectors answers byte for byte as before; the older libraries do as written above, tried with real ones.
3. VT-QUAL-08: on D-PARA's held-out half, words and vectors against words, the lower end of the 95 % paired interval **above 0**; on names and numbers of D-J2 and D-TEXT **no complete answer lost**.
4. The crash tests of B1b with the new file.
5. VT-PHONE-01, and the time of one question over 10,000 passages on each phone.
6. The bytes one attached vector writes, and the memory of a question, are in the Report beside CAP-21's estimates.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-VEC-01 | vectors | D-VEC |
| VT-VEC-02 | property | made pairs |
| VT-VEC-03 | compatibility | D-J2; D-DEVICE |
| VT-VEC-04, VT-QUAL-08 | quality | D-PARA; D-J2, D-TEXT |
| VT-PHONE-01 | device | D-PHONE |

**Tools needed first:** TB-01 ([T-01](T-01-vector-runner.md)), TB-04 ([T-04](T-04-held-out-keeper.md)), TB-06 ([T-06](T-06-phone-measures.md)), TB-07 ([T-07](T-07-evidence-scorer.md)), TB-10 ([T-10](T-10-older-libraries.md)).

## Stop and ask

- One name or number is lost that words alone found.
- The interval holds 0: then vectors are the host's to add at its own risk, or not at all; the maintainer says.
- A format, a call or an error that CAP-21 does not name.
- The memory of a question over 10,000 passages passes the handle's limit of 64 MiB (NFR-13).

## For the tester

- **Vectors that lie:** length 0; not of length 1; a number that is not one; numbers of 1e-38 and 1e38; the wrong count; another model's name; two models in one call.
- **Half a library with vectors.** Which passages win, and does the answer say how many had none?
- **Text changed, vector old:** the vector must go with its passage. Try a file that is cut anew so that one passage stays equal.
- **An older library in between:** B1's updates the index (must refuse); then the vectors are still there.
- **Planted faults:** seven sums in place of eight; the rest of a length not a multiple of eight added first; the file kept while its passages changed.
- **Exact fractions** for a hundred pairs, by your own program.
- **Quality by kinds:** names, numbers, dates, Tamil. The mean may rise while numbers fall.

## On a phone

The four figures, and the time and memory of one question with a vector at 10,000 passages.

## Risks

- **Most likely to go wrong:** numbers and names lose places to passages that merely sound alike.
- Can cause F-79 (two models) and F-66. F-10, F-11 and F-12 are avoided by not doing what they need.

## Least sure of

Almost everything about quality: no paraphrase set, no vectors of the host's model and no measurement exist in this project today.
