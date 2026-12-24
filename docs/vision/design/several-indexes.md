# Part f: several indexes in one process, one answer (phase 3)

**Status: Proposed.** Part of the [design](README.md). Nobody has run this design. The rule of merging was tried on random trees in S8-T1; the parts here were not.

## What it is for

A phone may hold three libraries, a Mac ten, a server a thousand customers' indexes. One question over several should give **the list one big index would give**, and say if one of them could not be searched. This is also the whole of what a network needs from the core. If it is right between two folders on one phone, the network adds only carrying and waiting.

## What exists today

One handle, one index, one question ([`abi.zig`](../../../zig/src/interfaces/abi.zig)). Several *roots* in one index work, with statistics over what is visible ([`scope.zig`](../../../zig/src/core/scope.zig)). `hybrid.BoundedTop` keeps the best k under a total order. `find` has a cursor `"generation:offset"` and refuses it when the generation has moved. Nothing joins two indexes; two scores from two indexes cannot be compared.

## The design

Three functions, all in `core/`, none of which opens a file or reads a clock:

```mermaid
flowchart LR
  Q[question] --> P[planner.make]
  A1[index A: counts] --> P
  A2[index B: counts] --> P
  P -->|one plan| L1[leaf.run on A]
  P -->|the same plan| L2[leaf.run on B]
  L1 -->|list, coverage| M[merge.join]
  L2 -->|list, coverage| M
  M --> F[finish: join channels, second cap]
  F --> R[answer]
```

### One plan

`Counts` ([part a](plan-and-scoring.md)) over several indexes is a sum:

- `collection`, `frequency`: added, `u64`. Then the averages are formed once, by the same formula.
- `key_mates`, `verb_forms`: the union.
- `near`: each index gives **all** words within the distance, with counts; the planner adds the counts of equal words and only then cuts to the best three. Cutting in each index first could lose the right word.

Each index first applies the caller's rights, so the sum betrays nothing.

### The leaf's list

New core file `ranked.zig`. One channel's list:

```
Ranked { partition u32, channel u8, sorted_by u8, exact bool,
         best_not_sent f32,        upper bound for what was not returned; −1 = nothing left
         items []Item, extra []Extra }
Item   { score f32, position u32, path_start u32, path_length u16, step_or_flags u16,
         partition u32, group u64 }                                                32 bytes
Extra  { order values i64 × 2, content key u64, counts per group for the explanation }   only if asked
```

`Item` is small and always the same; everything seldom used stands in `extra`. S6-T27 measured what a grown result record costs, and this keeps to its lesson.

### Joining: `merge.zig`

`join(lists []Ranked, plan, out) !Ranked`

1. Check that all lists were made under this plan (its hash), sorted, no longer than asked, all numbers finite. One that is not: drop it and mark its partition `invalid`.
2. Take the best head, again and again, under **the one comparison** of part a: at most k items (or `candidate_k` for a channel that is joined by rank later).
3. **Doubles:** the same `(path, content hash, position)` twice: keep the first and name the other place in `also_at`. **Never by path alone.** That matters at once: every folder index made without roots uses `r-legacy` and bare paths, so two libraries on one phone both hold `readme.md` ([F-95](../failure-register.md#inside-one-engine-added-by-the-design)).
4. **Cap:** as [part e](commerce.md): at most *c* of a group.
5. `best_not_sent` = the largest among the lists' own and the first item cut here.
6. The parts' coverage is added up.

Lists of lists join the same way, in any shape. The work is about *(items returned) × log(lists)*; for 7 lists of 100 a few microseconds *(guess)*.

**Inside one index too.** With one list `join` is a copy, and the leaf calls the same bounded top. Later, threads and segments make parts of one index and use the same function. So this code is in every phone's daily path and gets tested there.

### Finish, once

In this order, only at the asker: join channels by rank; the second cap over the longer list (`k_long`), giving `exact: false` if it runs out; placed results; then text for the winners from their own handles.

### What was not searched

```
PartReport { partition u32, state u8, generation u64, exact bool, best_possible f32, files Coverage }
```

States, the vision's words: `answered, skipped_cannot_match, not_asked, too_old, late, unreachable, refused, version_mismatch`; and two from the draft specification's model: `partial` (stopped on its budget) and `invalid`. In one process a damaged index that would not open is `unreachable`, one with another analyser `version_mismatch`. **The sum must be the number of indexes the caller named.** Inside each, the file states of [part d](evidence.md).

`missing_could_change_answer`: false only if for each missing part a bound is known and lies below the k-th result. In one process no bound is known for an index that did not open, so it is true.

`require_complete` with a part missing: error `INCOMPLETE`.

### Pages

`Cursor { plan_id [32], states digest [32], last Item key, groups []{key u64, shown u8} }`, given to the caller as text. The next page is the same plan with `after`: each leaf offers only what comes after the last place, and nothing from full groups. If any index has another generation than in the digest, the answer is still given and marked `moved: true` (a single index's `find` keeps refusing, as now). At most 1,000 results deep; beyond that: `scan`, `find` or an export.

### The calls

| Call | Does |
| --- | --- |
| `ss_set_open(handles, ids, n)` → set | at most 256 handles, each with a name the host gives; the set keeps no copy. The handles must outlive it |
| `ss_set_query(set, request_json, …)` | as `ss_query`, answer with `parts` |
| `ss_set_evidence_pack(set, …)` | as part d over all |
| `ss_set_close(set)` | |

A set with one handle gives exactly the answer of `ss_query` plus `parts`. The set keeps the summed counts of whole collections; frequencies are asked per question (a dictionary search each).

### Concurrency

Handles are read in turn by default; with `threads` above 1 several at once. `join` gets all lists at the end, in the order of the set, so the result cannot depend on who was first. A handle closed during a question is the host's fault, as today.

## What it costs, and what it should give

| What | Figure | Kind |
| --- | --- | --- |
| 7 parts against 1 | under +30 % | Target of the roadmap. Searching the word 7 times in smaller dictionaries is most of it |
| Memory | k × 32 bytes a part and channel: 7 × 2 × 3.2 KB = 45 KB | Arithmetic |
| A new phone need met | One search over all libraries | Use |
| Product lines | 700 to 1,000 | Guess |

## What could go wrong

[F-05, F-10, F-13, F-19](../failure-register.md). New: [F-95, F-96](../failure-register.md#inside-one-engine-added-by-the-design).

## How it is proven

1. **Reference first**: the Python reference gets planner, leaf and join; the vectors of the specification's parts *merging*, *the plan* and *the answer* run through both.
2. One collection as 1, 2, 7 and 50 indexes, cut by file: **results equal byte for byte** (score bits, order, reasons), for all J2 questions, with spelling and forms on, on arm64 and x86-64. The project's own text and WANDS.
3. 10,000 random trees of joins (depth up to 4), ties, doubles, one cap (nested ones if VD-55 is yes), pages: equal to one sort.
4. Each part damaged, missing or of another analyser in turn: right state, right sum.
5. Rights: an index with hidden files gives the same bytes as one without them.
6. 7 parts under +30 % time. `j2_gate.py` passes. *Stop:* results cannot be made equal, or quality falls by the title part (then VD-22 goes back to the maintainer).

## What it needs from the maintainer

VD-03, VD-04, VD-22, VD-24; [VD-50, VD-55](../decisions.md).

## Alternatives refused

- **Put all libraries into one index.** Right for one owner and one life; wrong when one belongs to another app or person, or is removed as a whole. It stays possible (roots).
- **Search each and join by rank.** No shared ruler, a poor third library gets as many places as a rich one. Only for unlike engines.
- **A set that copies the dictionaries together.** Fast questions, much memory, and work at each change.
- **Joining on the host's side** (in Dart). Then each language has its own rule of ties.

## Weakest point, by its author

"Equal byte for byte" leans on the uncut `near` lists. In one process that costs nothing. In a network a helper must hold a whole vocabulary to do the same, and there I have only a bound ([VQ-205](../open-questions.md)).
