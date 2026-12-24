# E2. A set of indexes that a host can ask

- **Step:** E2 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for E1, A0, VD-04, VD-90
- **Depends on:** E1, A0
- **Tools first:** T-01, T-03, T-06, T-14
- **Needs from the maintainer:** [VD-04](../decisions.md): an answer with parts missing is given and says so. Written on the recommendation: yes. *If a missing part must be an error:* `require_complete` becomes the only way, and states and sentence shrink to one error. [VD-90](../decisions.md): the cursor is tied to the asker's labels and at most 262,144 bytes. Written on yes; *if not:* one member of the cursor and one refusal fall
- **Size:** M: about 500 lines, `explain` with its 150 among them or beside them (a guess; the design says 700 to 1,000 for E1 and E2 together)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges, and takes the phone figures
- **What moves:** four exported names (`ss_set_open`, `ss_set_query`, `ss_set_evidence_pack`, `ss_set_close`), Dart, contracts, tool schemas, the package number. Each is the maintainer's. No format
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

E1 can join; no app can ask for it. Here a host opens a set of its indexes, asks one question, gets one list and one honest account: which libraries were searched, which could not be opened, and whether the missing one could have changed the list. An index that is damaged no longer stops the others.

## What

By [the calls](../design/several-indexes.md#the-calls), [what was not searched](../design/several-indexes.md#what-was-not-searched), [pages](../design/several-indexes.md#pages), [one memory budget](../design/several-indexes.md#one-memory-budget-for-all-handles).

**Part 1. The time, then stop.** Seven parts of D-PROSE 24,000 through E1's join, without any new call. If the median is over 1.30 times one index's, find out where before the calls are built: searching a word seven times in smaller lists is expected to be most of it.

1. *New* `ops/set.zig`, and the four calls in `abi.zig`. 1 to 256 handles, a name for each, **a null handle allowed**: that part is `unreachable` and counted. Every error by the design's table.
2. `parts`, one for each name, in the order given; the ten states; `exact`, `why_not_exact`, `missing_could_change`. The first open index names analyser and cutter; the others are `mismatch` if theirs differ. The sum must be the number the caller named.
3. Pages: the cursor `c1.`, ordinary JSON in base64, tied to the plan (**with its `top_k`**), the place, the digest of the data and that of the labels; `moved` when a part has changed; at most 1,000 results and 262,144 bytes, and `list_ends` says which limit ended it.
4. Memory: one sum shared out at the open, at least 256 KiB each; a handle's own limit comes back at the close. Without B3's budgets there is nothing to share: **if B3 is not built, this part waits, and the header says so.**
5. `ss_set_evidence_pack`, if C2 is built; else the call is left out and not half made.
6. `explain`: plan and one document in, the first reason why it is not in the list out. For one's own index only ([seeing inside](../design/seeing-inside.md)).
7. All doors, through T-03's file. `searchd` opens several folders. In Dart a set stays in the isolate that made it, with its handles.

## Not in this task

`find`, `scan`, `list_files` for a set: the host asks each and puts them one after another. VT-SET-12 shows that no place is lost; for `find` it is a list for each index and not one order, and the header says so. Threads (F3). Vectors over a set, unless C4 is built.

## Acceptance

1. VT-SET-05: each of 7 parts damaged, missing, or made with another analyser: **21 of 21** states right, the sum right, never `no` where a result was lost.
2. VT-SET-06: the 30 vectors of the kinds `cover`, `state`, `fresh`, `recompute`.
3. VT-SET-07: 1,200 random runs of pages against one long list, an update between two pages: equal, or `moved` said.
4. VT-SET-08: an update between plan and run, 10,000 rounds: the answer names the states it read and equals that state's.
5. VT-SET-09: a part the caller may see nothing of: every byte equal but the number of parts he named himself.
6. VT-SET-10: every error of the table, cursors changed by one byte, of another question, another `top_k` or other labels, over 262,144 bytes. VT-SET-11: held bytes of all handles under the sum; after closing each has its own limit. VT-SET-12: `find`, `scan`, `list_files` over seven, one after another: the same places as sets and the same totals; for the last two the same order.
7. A set with one handle gives `ss_query`'s results, bit for bit.
8. VT-TIME-05: the median of seven parts under **1.30** times one index. VT-PHONE-05: three libraries on one phone, memory under the sum the host set.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-SET-05, VT-SET-10, VT-SET-11 | unit | 7 parts of D-J2; made folders; D-PROSE in parts |
| VT-SET-06 | vectors | D-VEC |
| VT-SET-07 | property | 1,200 random runs |
| VT-SET-08 | unit | two threads, 10,000 rounds |
| VT-SET-09 | rights | 200 made folders |
| VT-SET-12 | differential | D-J2 by top folder |
| VT-TIME-05 | time | D-PROSE 24,000, five-run rule |
| VT-PHONE-05 | device | the test app, three libraries |

**Tools needed first:** TB-01 ([T-01](T-01-vector-runner.md)), TB-03 ([T-03](T-03-doors-in-parallel.md)), TB-06 ([T-06](T-06-phone-measures.md)), TB-14 ([T-14](T-14-cutter-of-indexes.md)).

## Stop and ask

- Over 1.30 after **one** attempt to mend it.
- A state that fits none of the ten.
- The memory of a set can only be kept by a lock common to two handles.

## For the tester

- **Parts changed and closed while asked:** an update every 50 ms in one part; a set closed during a question; a handle closed before its set (the host's fault: does it end in a named error or in a crash? Write down which).
- **One handle in two sets;** the same handle twice in one; two names that differ only in the spelling of an accent.
- **Rights over parts:** `per_index` with a root the caller may not see; a name in it that is not in the set.
- **Cursors:** read one with an ordinary JSON reader; take one apart, change the place, a group, the digest; one of a set of the same names over other folders.
- **`missing_could_change`:** find a case where it says `no` or `no_as_of_cards` and the list would have changed.
- **Planted faults:** a damaged part left out of the sum; the limit of a handle not given back; the names' order taken for the answer's.
- **256 parts,** by time and by open files. The bar speaks of seven.
- **Explain:** take a document out by each reason in turn; does it name the *first* one?

## On a phone

VT-PHONE-05: three libraries, one question: highest memory under the sum set, the time reported. And the four figures of VT-PHONE-01, since the library grows.

## Risks

- **Most likely to go wrong:** "searched whole" is said about a part that was not.
- Closes F-13, F-95 and F-96 for one process. Can cause F-19 and F-32.

## Least sure of

`missing_could_change`. For a part that did not open it is `yes`, since without a card nothing smaller than the plan's own bound is known, and an answer that is always the same is soon not read (VQ-103).
