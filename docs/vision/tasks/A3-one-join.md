# A3. One join, with one list

- **Step:** A3 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for A2
- **Depends on:** A2
- **Tools first:** T-01, T-02
- **Needs from the maintainer:** nothing of its own (what A2 needs)
- **Size:** M: about 300 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** the package number and the natives. No contract, format, option or exported name, and no answer
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Searching several indexes later needs a step that joins sorted lists into one. If that step were written only then, it would be new code in a path few people use. Here it is put into the path of every question, with one list to join, where it must change nothing. So it is run and tested daily, long before two indexes meet. The user sees nothing; what is bought is trust in E1.

## What

By [several indexes](../design/several-indexes.md#the-leafs-list) and SPEC-MERGE-01, SPEC-MERGE-02, SPEC-MERGE-05, SPEC-MERGE-13.

1. *New* `core/ranked.zig`: `Ranked`, `Item` (32 bytes, a test on its size) and `Extra`. `Extra` is not filled for a question that needs none.
2. *New* `core/merge.zig`: `comesBefore`, the one comparison (score, then key by its bytes, then document hash, then the passage's number), and `join(lists, plan, out)`. `hybrid.BoundedTop` moves here; `hybrid.TopK`, `candidateBefore`, `fusedBefore` and `comesBefore` in `hybrid.zig` are looked at one by one: each either goes, or stays with a comment that says why it is another order (the fusion of two channels is one).
3. `leaf.zig` gives a `Ranked`; `Engine.queryTraced` calls `join` with one list. **Measure here, and stop if a cell fails twice.**
4. The runner of T-01 claims the vectors of the kind `tree` that need neither values nor vectors nor several leaves, and prints each other one with the step that brings it.

## Not in this task

Doubles and `also_at`, several lists, counts added over indexes (E1). Coverage of parts (E2). Caps other than one hit a file (D5).

## Acceptance

1. VT-LIST-01: every answer byte-equal before and after, D-J2, D-TEXT, D-LOCAL, three fields, `find` and `evidence` included. Shown by T-02.
2. VT-LIST-02: of the 70 vectors of the kind `tree`, those that need neither values nor vectors nor several leaves pass; the runner names each other one with its step (D2, C4 or E1), and the two numbers add up to 70.
3. VT-LIST-03: 100,000 draws of 1 to 9 sorted lists with ties and doubles, against one sort; with a score to beat, nothing equal or better is lost.
4. VT-TIME-02 again: no cell fails; memory of a question not above A2's by more than 32 bytes for each result asked.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-LIST-01 | differential | D-J2, D-TEXT, D-LOCAL |
| VT-LIST-02 | vectors | D-VEC, kind `tree` |
| VT-LIST-03 | property | made lists |

**Tools needed first:** TB-01 grown to joins ([T-01](T-01-vector-runner.md)); TB-02 ([T-02](T-02-answer-comparer.md)).

## Stop and ask

- A cell of the time rule fails twice.
- The key's bytes and `document_index` give another order in a folder index. The design says they cannot; if they do, the design is wrong there.
- A second comparison seems to be needed.

## For the tester

- **Paths that sort in surprising ways:** `a`, `a/b`, `a-b`, `a.b`; accents in both spellings; a path that is the beginning of another; two roots with the same path. The order by bytes and the index's own order must agree.
- **Planted faults:** compare by partition before the key; `<=` in place of `<`; a list cut one short; a score that is not a number let through.
- `top_k` 1, 100, and above the number of passages; all scores equal; 10,000 equal scores.
- An index made by `import-json` in a shuffled order: there a tie may differ from A2's once. It must be listed, not waved through.
- The time of the shortest question, where a copy of the list weighs most.

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** a hidden second order stays somewhere (`rankChannels` in the names' report is a candidate) and shows only in E1.
- Prepares the ground against F-01, F-03 and F-04; can cause F-66 by a slower short question.

## Least sure of

Whether joining one list costs a measurable part of an 8.8 µs question. If it does, the design has no answer but to leave the join out for one list, which gives up this step's purpose.
