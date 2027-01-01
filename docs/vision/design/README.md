# The design: from one device to the network

**Status: Proposed. Nothing here is approved, built or run.** Written for task [S8-T3](../../tasks/S8-T3.md) by Claude Opus 5.6 on 23 December 2026, against package 0.13.24.

The [vision](../README.md) says what the engine should become and why. This folder says **how**, part by part, so that tasks can be cut from it. It assumes the *recommended* answers of the maintainer's [decisions](../decisions.md) and says so where it matters. If an answer differs, the part says what changes.

## The idea in five sentences

1. **Decide once, then only count.** A *plan* holds the words of a question with one weight each; every index scores by the same plan, so scores can be compared.
2. **One loop, one join.** The code that searches one index, and the code that joins lists, are the same for a phone, for several libraries, for segments and for a network.
3. **One format step that ends the steps for new kinds of data:** a table of contents, in which prices, vectors and helpers are added later without locking out the library before. A changed *form* of the text or the word lists still locks it out, each time ([what is promised](store.md#what-the-step-promises-and-what-not)).
4. **An unused ability costs nothing:** no values, no vectors, no network means no file, no memory, no slower loop.
5. **Every answer says what was not looked at.**

## The engine today

```mermaid
flowchart TB
  subgraph I["Interfaces"]
    ABI[C ABI, 19 calls] --- RPC[serve] --- MCP[mcp] --- CLI[searchd]
  end
  I --> OPS["Operations: ops.zig, service.zig"]
  OPS --> ENG["engine.zig"]
  ENG --> C1["content: SparseScorer + Titled"]
  ENG --> C2["both, filename: filename_field"]
  C1 --> W[fuzzy, fold, scope counts]
  C2 --> W
  OPS --> AP["apply, indexer: write"]
  AP --> D[("MANIFEST with the waiting list; documents, lexical, source, state, names, profile")]
  ENG --> D
```

Two loops for scoring; logarithms inside them; every write writes all; one index a question.

## The engine at the end of each phase

| After | New or changed in the core | On disk | Across the C ABI |
| --- | --- | --- | --- |
| **0, ground** | `plan`, `planner`, `leaf`, `kernel_bm25`, `ranked`, `merge` (one list); budgets | nothing | open with options, trim |
| **1, evidence** | `passages`, `pack`, `coverage`; vectors | vectors, if the host gives them | `evidence_pack`; attach vectors |
| **2, commerce** | records, `values`, `facets`, order, caps | values, side values, if declared | same calls, more fields |
| **3, several indexes** | counts summed; join of many; reports; pages | nothing | a set of handles |
| **4, small writes** | step 1: section table, list once, kept files (may come first of all). Step 2, on its trigger: segments | **step 1: a one-way step.** After it new *kinds* of data need none; a new *form* of a file every reader needs still does ([what is promised](store.md#what-the-step-promises-and-what-not)) | merge, with step 2 |
| **5, machine** | `machine`, `kernels/`, threads | nothing (a hint file elsewhere, if allowed) | configure, report |
| **6 to 8, network** | `net/`: `node`, `router`, `card`, `message` | origin; label counts | events in, actions out |

At the end of phase 5 on one device, and the network beside it:

```mermaid
flowchart TB
  subgraph H["Host: app or server"]
    X[transport, keys, clock, models]
  end
  subgraph I["7 Interfaces"]
    ABI[C ABI] --- OTH[serve, mcp, searchd, Dart]
  end
  H --> I --> OPS[Operations]
  OPS --> PL["3 Planner: question + counts = plan"]
  OPS --> ND["5 Node and router: optional"]
  ND --> LF
  PL --> LF["2 Leaf: rights, filter, score, top k, facets"]
  LF --> MG["4 Merge: join lists, caps, coverage"]
  ND --> MG
  MG --> FN["Finish: join channels, second cap, pack"]
  LF --> KN["0 Kernels: bm25, dot, find; plain or fast, same bits"]
  LF --> SG[("1 Store: sections named by MANIFEST; required, kept, derived")]
  WR[Writer: apply, publish, prune] --> SG
```

The numbers are the layers of the [architecture](../architecture.md#3-layers). In the repository's own [layers](../../layers.md), 0 to 4 are `core`, 5 is a new optional layer `net`, and 7 is `operations` and `interfaces`. Layer 6, the transport, is not ours.

## Reading order

For the maintainer: this page, [decisions asked for](../decisions.md), [what is one-way](from-today.md#what-is-one-way-for-an-index-on-a-phone), [the order](order.md#what-i-would-do-first).
For whoever cuts tasks: [the order](order.md), [from today](from-today.md), then the part of each step.
For whoever builds: the part, its "How it is proven", and [a](plan-and-scoring.md) and [b](store.md) in any case.

## The parts

Each has the same form: what it is for, what exists, the design, its cost, what could go wrong, how it is proven, what it needs, what was refused.

| File | Part | Depth | Weakest point, by its author |
| --- | --- | --- | --- |
| [plan-and-scoring](plan-and-scoring.md) | a | Cuttable | That order changes only between almost equal scores was read, not run |
| [store](store.md) | b | Cuttable | A new kind can be given the wrong class; only review stands against it |
| [memory-and-handle](memory-and-handle.md) | c | Cuttable | Whether phones close the app less often was never measured |
| [evidence](evidence.md) | d | Cuttable | The gain rests on 11 cases of one kind |
| [commerce](commerce.md) | e | Cuttable | All speeds are guesses; the relevance step is my own rule |
| [several-indexes](several-indexes.md) | f | Cuttable | Near spellings need uncut lists: free in one process, not in a network |
| [small-writes](small-writes.md) | g | Step 1 cuttable; step 2 structures | Corrections for removed text cost most where files change most |
| [incremental-updates](incremental-updates.md) | g | The shape, a path of steps, a model on measured sizes | What a question pays for a second part was never timed |
| [build-and-fold-in-pieces](build-and-fold-in-pieces.md) | g | Three options, a path of steps, a model on measured sizes | How long a join of many runs takes was never measured |
| [machine](machine.md) | h | Structures and calls | The self-check sees 256 inputs |
| [instance-among-others](instance-among-others.md) | i | Parts and messages | How much of the hard part it hands to the host |
| [interfaces](interfaces.md) | j | Names of calls | 35 functions are a wide door |
| [other-searches](other-searches.md) | k | Review only | "None" is easily written for a use nobody has |
| [moving-an-index](moving-an-index.md) | b | What a host sees when the library changes | One host is known, read at one state |
| [today-and-later](today-and-later.md) | j | Every operation of today; the host; Dart | The loop over indexes is left to the host |
| [seeing-inside](seeing-inside.md) | i | Counters, tracing | Finding a wrong merger asks everyone |
| [resources-across-work](resources-across-work.md) | c, h | Structures and calls, for a host; the controller only to be tested | It counts promises, and today's engine makes none for a question or a build |
| [where-a-list-ends](where-a-list-ends.md) | a, d, j | A draft: no rule is chosen. The run of 24 Dec 2026 came out *open*: one set of three passed | One rule and three steps for every kind of library |
| [a-cut-in-the-engine](a-cut-in-the-engine.md) | a, d, f, j | A draft: made by reading the code, before any result; nothing timed. The run named no rule, so nothing of it is built | The cut is one small function; a phone that does not ask pays nothing |
| [from-today](from-today.md) | | File by file | `apply.zig` is more work than its line says |
| [order](order.md) | | Steps | Sizes are guesses; the held-out set is a large task |

Its [decisions](../decisions.md#asked-by-the-design) (VD-50 to VD-62, VD-80 to VD-86, VD-95 on), [open questions](../open-questions.md#questions-of-the-design) (VQ-200 to VQ-216, VQ-300 on) and [failures](../failure-register.md#inside-one-engine-added-by-the-design) (F-84 to F-109) stand in the vision's registers.

## What cannot be had together

Said first, as the task asks:

- **"Every match for certain" and "work that stays flat as the network grows"**, for questions in plain language. The design counts what was not asked ([part i](instance-among-others.md)).
- **"An update equals a fresh build, byte for byte" and "a small write"**, once there are segments or a file of changes. Then the *answers* are equal, and the files not ([part g](small-writes.md)).
- **"No score ever changes" and "one ruler".** Scores move once, by rounding: by a few units in the last place with short questions, by at most one unit less than the number of parts for the order of adding, and here and there two results that nearly tie change places. `both` or `filename` with a path prefix move by more ([part a](plan-and-scoring.md#how-far-a-score-moves-and-how-far-it-may)).

## Beside the draft specification

The [specification](../spec/README.md) was written at the same time by another author (S8-T2). S8-T4 made the two one. **Where a word or a number of this design and of the specification still differ, the specification's holds**, and the difference is a fault to report.

The four that were open, settled as **working assumptions**, none of them a decision of the maintainer:

| Matter | How it is now |
| --- | --- |
| A facet of a field that is also filtered | A mark on the facet, `own_filter`: `counts` (the default) or `left_out`. A shop asks for the second ([part e](commerce.md)) |
| Caps in the tree | One. Nested ones only if [VD-55](../decisions.md) is yes |
| `not_in` as a filter, ranges in a facet | In the specification, with vectors |
| Vectors | Two named forms, `whole` and `binary32`, each exact by its own rule. Which one this engine stores is [VD-58](../decisions.md) |

All others, some thirty, with which side moved and why: [the Report of S8-T4](../../tasks/S8-T4.md#report-author-fills-in).

**The core's names and the message's.** The core keeps short names of its own in memory; at the door they are the specification's:

| In the core (`plan.zig`, `ranked.zig`) | In a message | Note |
| --- | --- | --- |
| `k`, `k_long` | `k` with `at_asker.show` | The tree always returns the plan's `k`. With a second cap the core asks for `k_long` as `k` and shows `at_asker.show` |
| `average`, `b` | `norms` for each field | The core has one `b`; a message may name one for each field. A plan with two is refused until the kernel takes it |
| `Member.body`, `.title` | `words` with a `field`, and `title` | |
| `names`, `Member.name` | under `filename`: `words` in the field `filename`; under `both`: none | The report of `both` is local only ([VQ-115](../open-questions.md)) |
| `best_not_sent` | `missing_bound` | |
| `Limits` of a local question | the limits of [part 4](../spec/04-plan.md) | A local question above them runs here and cannot be sent ([VQ-116](../open-questions.md)) |
| roots of a scope, path prefix | filters on `root` and `path` | As a choice. As a right, roots are local only ([VQ-117](../open-questions.md)) |

## Words

Terms are those of the [architecture](../architecture.md#2-the-words-used-in-all-these-documents). Four more: a **section** is one file of an index; a **generation** one complete state of it; **waiting** files are known by name only; a **bit-equal** score is the same 32 bits. "Guess", "arithmetic" and "measured" are used strictly: measured means someone ran it, and the source is named.
