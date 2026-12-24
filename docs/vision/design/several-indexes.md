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

**Counted are stored copies, not different documents.** A file that lies in two of the indexes counts twice in `documents`, in the length and in the frequencies of its words, though it is shown once. That is the same as in one index that holds it under two roots, and no index can know of the other's copy without comparing everything. So "the list one big index would give" means: an index that holds every stored copy.

**Whose analyser and cutter.** The plan names one of each. They are those of the **first index in the set's order that is open**. An index with another analyser or cutter is `mismatch` and not asked, and its counts are not in the sum. If the odd one is the first, all the others are `mismatch`, and the report shows it at once; the host then orders its set otherwise or leaves the odd one out. The engine does not take a vote.

### The leaf's list

New core file `ranked.zig`. One channel's list:

```
Ranked { partition u32, channel u8, sorted_by u8, exact bool,
         best_not_sent f32,        upper bound for what was not returned; −1 = nothing left
         items []Item, extra []Extra }
Item   { score f32, position u32, path_start u32, path_length u16, step_or_flags u16,
         partition u32, group u64 }                                                32 bytes
Extra  { order values i64 × 8 at most, hash [16], counts for each word found }     where the plan or a message needs them
```

`Item` is small and always the same; everything seldom used stands in `extra`. S6-T27 measured what a grown result record costs, and this keeps to its lesson. Two rules of the specification come on top. In a **message** every hit of the word channel carries its counts and lengths (SPEC-ANSWER-05, SPEC-ANSWER-07), so they are gathered for the hits that are sent, never for those that lost. And `group` is a short hash for speed only: equal hashes are compared by their text before a hit is dropped.

**A passage id names a passage inside one index and nothing beyond it.** Today's id is ten bytes of a hash over path, lines and text ([`chunker.zig`](../../../zig/src/core/chunker.zig), `chunkId`). Two libraries that hold the same `readme.md` give the same id for two passages. So in a set a result is named by index *and* id, and ids are never compared to find doubles.

### Joining: `merge.zig`

`join(lists []Ranked, plan, out) !Ranked`

1. Check that all lists were made under this plan (its hash), sorted, no longer than asked, all numbers finite. One that is not: drop it and mark its partition `invalid`.
2. Take the best head, again and again, under **the one comparison** of part a: at most k items (or `candidate_k` for a channel that is joined by rank later).
3. **Doubles:** the same `(key, document hash, side, passage)` twice (`side`: the hash of the side values of SPEC-DATA-17, null for a file of a folder, which has none; copies whose prices differ are two results): keep the one whose partition name is first by its bytes, and name the others in `also_at`, at most eight (SPEC-MERGE-03, SPEC-ANSWER-08). Not "the first that came": that would change with the order of arrival. **Never by path alone.** That matters at once: every folder index made without roots uses `r-legacy` and bare paths, so two libraries on one phone both hold `readme.md` ([F-95](../failure-register.md#inside-one-engine-added-by-the-design)). Where the hash comes from: [below](#where-a-files-hash-comes-from).
4. **Cap:** as [part e](commerce.md): at most *c* of a group.
5. `best_not_sent` = the largest among the lists' own and the first item cut here. It stays inside; a message carries it only as the bound of a part that is `partial` or missing (`missing_bound`).
6. The parts' coverage is added up.

#### Where a file's hash comes from

A hit of today carries a passage id, which is a hash of path, lines and text, and no hash of its file. Three places know one: the source section (32 bytes SHA-256 of the file's bytes, in the record of each file whose text is kept), the state section (the same, for writers), and nothing in documents or lexical.

- **Used here: the source section's.** Files with equal bytes, cut and analysed by equal rules, give equal passages, and with an equal path an equal title. So for files in one process it stands for the specification's document hash (SPEC-DATA-08), which is over fields and values. A message carries that one, computed when the hit is sent.
- **Asked for only when needed.** `join` meets two hits with the same path and the same lines, and only then calls `hash_of(partition, path)`, a function the caller hands in. So `join` still opens nothing, and a set without equal paths never touches a source section. Finding the record is one search in its sorted paths; the first one in a handle loads the section's table, as `outline` does today.
- **No hash:** a root that does not keep its text (`retain_source: false`), an index made before the source section, an imported one, or a section that is missing or damaged. Then nothing says that the two are equal, **both are shown**, each with its index, and the answer carries the warning `copies_not_compared` with their number. Guessing from the passage's text alone would call two files equal that differ elsewhere.
- The state section is not used: opening an index does not read it, and it is up to megabytes.

Lists of lists join the same way, in any shape. The work is about *(items returned) × log(lists)*; for 7 lists of 100 a few microseconds *(guess)*.

**Inside one index too.** With one list `join` is a copy, and the leaf calls the same bounded top. Later, threads and segments make parts of one index and use the same function. So this code is in every phone's daily path and gets tested there.

### Finish, once

In this order, only at the asker: join channels by rank; the second cap over the longer list (`k_long`), giving the reason `cap_ran_out` if it runs out; placed results; then text for the winners from their own handles.

### What was not searched

```
PartReport { partition u32, state u8, generation u64, exact bool, best_possible f32, files Coverage }
```

The ten states are the specification's (SPEC-ANSWER-10): `answered`, `partial` (stopped on its budget), `skipped`, `not_asked`, `too_old`, `late`, `unreachable`, `refused`, `mismatch`, `invalid`. In one process a damaged index that would not open is `unreachable`, one with another analyser `mismatch`. `exact` is never false by itself: `why_not_exact` names each reason (SPEC-ANSWER-09). **The sum must be the number of indexes the caller named.** Inside each, the file states of [part d](evidence.md).

`missing_could_change`: `no`, `no_as_of_cards` or `yes` (SPEC-ANSWER-15). In one process no card is known for an index that did not open; and the bound of the plan alone lies above every score the plan can give. So it is `yes`, whenever a part that was not refused by a filter of its own did not answer.

`require_complete` with a part missing: error `INCOMPLETE`. This is a wish of the local caller and an error of the local call; no message knows it.

### Pages

The cursor is the specification's (SPEC-MERGE-09): the plan's id, the place of the last result **without its partition**, each group shown *by its name* with its number, `data_digest`, and `labels_digest`, the digest of the labels the question was asked with; given to the caller as text: `c1.` and then the cursor object **as ordinary JSON**, in base64 for addresses (`A–Z a–z 0–9 - _`, no `=`). `c1` names this form; another is refused. It holds paths and group names in the clear, so a host treats it like the answer itself. (The canonical form of SPEC-MSG-07 is only for hashing: it writes numbers as bare hexadecimal digits, which no JSON reader takes back. The first text of this page put it here.) At most 262,144 bytes in canonical form, by which SPEC-MERGE-17 counts; a cursor that would be longer ends the list as 1,000 groups do. Both numbers are choices, not measurements ([VD-90](../decisions.md#asked-after-the-outside-review)). **Under other labels the cursor is refused,** for its place and its groups may be ones the new labels do not show. A question that no message could carry (`both`, a restriction by roots) gets a plan id over the plan **and** a member `local` with those fields, so it can never pass for a plan of the specification. `top_k` is part of the plan, so every page is as long as the first. The next page is the same plan with `after`: each leaf offers only what comes after the last place, and nothing from full groups. If any index has another generation than in the digest, the answer is still given, with `moved` among its reasons (a single index's `find` keeps refusing, as now). At most 1,000 groups may have been shown; without a cap there is no such end, but the design stops at 1,000 results as well; beyond that: `scan`, `find` or an export.

**Another set is not the same set moved on** *(a working assumption, under [VD-90](../decisions.md#asked-after-the-outside-review): the cursor's form is the maintainer's).* `data_digest` is over names and states together, so the same set one update on and another set differ in the same way, and nothing else in the specification's cursor names an index. So the cursor of a set carries one member more, `set_digest`: the SHA-256 of the canonical form of `[names, per_index]`, the names sorted by their UTF-8 bytes, `per_index` as asked with the roots of each list sorted by their UTF-8 bytes and each once, as SPEC-PLAN-21 says for labels, `{}` if it was not given. The digest is written as 64 lower-case hexadecimal signs. It is part of no message and is taken off before the cursor goes into a plan. It is compared first, before the plan is made anew and before `moved` is worked out; another value is `INVALID_ARGUMENT`, as [the calls](#the-calls) promise. An update changes no name, so it does not change the member. A name that now stands for another index is not found by it: that page is `moved`.

**Length before reading.** A cursor text of more than 1,100,000 bytes, `c1.` included, is refused before it is decoded *(a choice, under VD-90: the largest JSON SPEC-MERGE-17 speaks of, 786,432 bytes, is 1,048,576 in base64, and `set_digest` and `c1.` fit in what is left)*. The limit of 262,144 bytes in canonical form is checked after, and counted **without** `set_digest`, since that limit is the specification's and speaks of the cursor that goes into a plan.

**Page two after an update is not decided** ([VQ-326](../open-questions.md)). For a question with words the weights come from the summed counts of the set. An update that changes a count the plan is made from gives other weights, so another plan id, and the cursor is refused as of another question, where this page promises `moved`. The design did not say whether page one's weights are kept. Two ways: *(a)* the cursor carries page one's weights, page two is ranked by them and labelled `moved`; *(b)* page two after such an update is refused, and this page says so. Neither is chosen. As the text stands, `moved` can be said for a question with words only after an update that changes none of those counts.

### The calls

```c
ss_set *ss_set_open(ss_handle *const *handles, const char *const *names, size_t count, const char *options_json);
char   *ss_set_query(ss_set *set, const char *query_text, const float *query_vector, size_t dims,
                     size_t top_k, const char *options_json);
char   *ss_set_evidence_pack(ss_set *set, const char *request_json, const float *vectors, size_t vectors_len);
int32_t ss_set_close(ss_set *set);
```

**`ss_set_open`.** `count` 1 to 256. `names[i]` is the host's name for the index: 1 to 64 bytes of UTF-8, no two alike; it stands in results and reports, and its byte order chooses between equal copies. **`handles[i]` may be null:** the host could not open that index and still wants it counted; its part is then `unreachable`. The set copies the names, not the handles, and the handles must outlive it. `options_json`: `{"memory": {"kept_bytes", "question_bytes"}, "threads": 1}`; an unknown field is refused, as everywhere.

**`ss_set_query`.** Arguments as in `ss_query`. `top_k` 1 to 1,000 (`ss_query` stops at 100). In `options_json`:

| Field | Default | Meaning |
| --- | --- | --- |
| `retrieval_mode` | `lexical` | `hybrid` and `vector` only when every part has vectors of one model; else refused, and the parts without are named |
| `search_field` | `content` | `content`, `filename`, `both` ([part a](plan-and-scoring.md#both-and-filename-as-plan-and-loop)) |
| `candidate_k` | 100 | as in `ss_query`, for each part |
| `principal_labels` | none held | for all parts |
| `per_index` | none | `{"<name>": {"roots": […], "path_prefix": "…"}}`. Roots stand here and not beside, since two indexes may use one root id for different things |
| `path_prefix` | none | for all parts; not together with one in `per_index` |
| `per_file` | none | at most so many passages of a file |
| `cursor` | none | the text above. The question, `top_k`, the labels, the set of names and `per_index` must be those of the first page, or the cursor is refused |
| `require_complete` | false | a missing part is then an error |

**The answer** is that of `ss_query`, and: `index` (the name) in each result; `also_at` (names) where copies were joined; `parts`, one for each name given, in the order given; `exact`, `why_not_exact`, `missing_could_change`; `cursor`, text or null, with `list_ends` when the list goes on and no cursor can: `"groups"` (1,000 groups shown), `"results"` (1,000 results shown) or `"cursor_size"` (the next cursor would be too long). `index` as the snapshot's own description moves into each part. A set with one handle gives the results of `ss_query`, bit for bit.

**`ss_set_evidence_pack`** takes the request of [part d](evidence.md#the-call) and adds `per_index` and `index` in each passage. Its answer has `parts` beside `coverage`, which is the sum.

**`ss_set_close`** gives the memory shares back. The handles stay open.

| Error | When |
| --- | --- |
| `INVALID_ARGUMENT` | no handle, over 256, two equal names; an unknown field; a name in `per_index` that is not in the set; a cursor that is damaged, too long, of another question or `top_k`, of other labels, or of another set of names or another `per_index` ([pages](#pages)) |
| `CAPACITY` | `question_bytes` reached; the message says how much was asked |
| `INCOMPLETE` (−8, new) | `require_complete`, and a part is not `answered`. `ss_last_error` holds the parts as JSON; there are no results |
| `INTERNAL`, `OUT_OF_MEMORY` | as today |

**Not errors:** a part that is damaged, of another analyser or of another way of cutting (`mismatch`), an index with none of the words, all parts missing. These are answers with their states. A host that closes a handle still in the set, or while a question runs, is at fault, as today.

The set keeps the summed counts of whole collections; frequencies are asked per question (a dictionary search each).

### One memory budget for all handles

Each handle keeps its own cache and tables, so seven handles may hold seven times 8 MiB. The set divides one sum:

- **`kept_bytes` of the set** (default: 8 MiB plus the tables, as for *one* handle) is shared out at `ss_set_open`: 256 KiB to each, the rest by the size of each index's encoded dictionary and lists. A handle's own limit is then the smaller of this share and what it was opened with. Shares do not move while the set is open: no handle ever has to throw out what another one's question is reading, and no lock is common to two handles. The price: an index nobody asks keeps its share unused.
- Below 256 KiB each, the open is refused with `INVALID_ARGUMENT` and the least sum that works.
- A handle in two sets has the smaller of its shares. `ss_set_close` gives back only what its own set took.
- **`question_bytes` of the set** is one bounded allocator for the whole question. Parts are asked in turn and give back what they borrowed before the next begins; what stays is each part's list (32 bytes a hit and channel). With `threads` above 1 each thread gets its part of the sum before it starts.
- `ss_trim` works on a handle, in a set or not.

**All other operations** (`find`, `scan`, `read_span`, `outline`, `list_files`, `profile`) have no set: the host asks each index and puts the answers one after another. For `find` that is **not** one index's order: there it ranks by score, and scores of two indexes cannot be compared ([what each gives](today-and-later.md#the-rule)).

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
4. Each part damaged, missing, of another analyser or another cutter in turn: right state, right sum. Copies with a hash, without one, and with one side damaged: joined only in the first case. A collection with copies in two parts against one index that holds both under two roots: the same score bits.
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
