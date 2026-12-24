# C1. What was looked at, and filters for files

- **Step:** C1 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for S7-T5 approved
- **Depends on:** nothing
- **Tools first:** T-02
- **Needs from the maintainer:** the approval of S7-T5, the capability that evidence for language models enters by ([the process](../../capability-process.md)); its proposal lies in `docs/proposals/`. This file is written on the words and states of [the design](../design/evidence.md#what-complete-means). *If the approved draft has other words,* the table of states and the JSON keys follow it, not this file. *If it is refused,* C1 to C3 fall
- **Size:** M: about 400 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** a new key `not_read` in `MANIFEST`'s `meta`, which older libraries pass over; a field of `index_status`; the contracts' minor number; the package number. Each is the maintainer's
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

"Nothing found" can mean that the files do not say it, or that forty of them were never read. A person may guess which; a language model will not. Today each operation names what it left out in its own words (`pending_files`, `truncated`, `not_scanned`, `too_large`, `unreadable`), and pictures and programs in the folder are counted during a walk and then forgotten. This task gives one account that adds up: every file the index knows of, in exactly one of six states. And it lets a request be narrowed to paths, kinds and dates, which today only the folder's beginning can do.

## What

By [what "complete" means](../design/evidence.md#what-complete-means).

**Part 1. The account on paper, against real folders. Then stop.** For the made folders of VT-EVID-01, count each file by a plain walk and by what the index stores today. Report every state that no stored fact gives. The design found one, `not_text`.

**Part 2. The walk's counts are kept.** `indexer.walkFolder` counts them in `NotRead`; `indexer.indexFolder` hands them to the write; `manifest.writeMeta`, `writeMetaPending`, `parseMetaWith` carry `not_read`: for each root the counts by kind, never a name, and the generation of the walk. An update that is not a walk (`apply.applyParsed`) carries the key on as it is. The key goes with the root, and with the root's labels.

**Part 3.** *New* `core/coverage.zig`: the six states (`searched`, `waiting`, `too_large`, `unreadable`, `budget_exhausted`, `not_text`), `known_from`, `complete`; made from what `service.completeness` and `ops.indexStatus` read today. `complete` is false when a count is unknown. **Under a filter by `paths`, `path_prefix` or time `not_text` is `null`,** unless every root in question has the count 0; [the design's table](../design/evidence.md#what-the-index-stores-of-files-it-did-not-search) has each filter. `index_status` gains the account.

**Part 4. The filter.** `paths` (exact, at most 1,000), `path_prefix` by whole folder names (`club/safety` does not take in `club/safety-archive`), `kinds` (the profile's eight), `modified_from`, `modified_to`. One bit a file, made from a table of nine bytes a file out of the profile section (`Folder.profileSection`), at first use. A file without a known time does not pass a time filter and is counted as `unknown_time`, and then the answer is not complete. A filter the index cannot apply is an error.

It lives in the core with a function in `ops/`. **No present call gains it:** its door is C2's new call. Until then it is reached by tests only.

Rules: SPEC-ANSWER-16, SPEC-ANSWER-17, SPEC-RIGHTS-04, SPEC-RIGHTS-18.

## Not in this task

The pack, the sentence (C2). `require_complete` (C3). A change of any present name in a present answer: a table in the contract maps each to one of the six. A state for a damaged file: none is damaged alone.

## Acceptance

1. VT-EVID-01: on **500 of 500** made folders `files_known` equals the sum of the states and equals a plain walk's count, kind by kind.
2. The same folders after an update by the library before this one: the key is gone, `not_text` is `null`, `complete` is false; a new walk mends both. A folder filled by a host says `known_from: host`.
3. VT-EVID-02: 10,000 random filters over D-LOCAL's folder give the files a plain walk gives; unknown times are counted.
4. Two folders with the same stored counts and one picture each, under `alpha/` and under `beta/`: under the prefix `alpha/` both say `not_text` `null` and `complete` false.
5. VT-EVID-03: with hidden files and without them every byte is equal, and `undisclosed` is `possible` in both. `none` is never said: the engine has no declared list of labels before H2.
6. An update still equals a fresh build byte for byte; one that changes nothing still writes nothing.
7. All present answers byte-equal, but for the new field of `index_status`.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-EVID-01 | property | 500 made folders |
| VT-EVID-02 | property | D-LOCAL's folder, 10,000 filters |
| VT-EVID-03 | rights | 200 made folders, as VT-RIGHTS-02 |

**Tools needed first:** TB-02 ([T-02](T-02-answer-comparer.md)).

## Stop and ask

- A state that no stored fact can give.
- The key would have to hold a name.
- A file falls into two states: which wins is a rule, and rules are not made in code.
- The size of `meta` grows by more than a kilobyte for a folder with one root.
- B1's tasks are being built at the same time: both change `manifest.zig` and `apply.zig`. One waits.

## For the tester

- **Folders of your own:** a file that becomes unreadable after it was read (its old passages are still searched, and it counts as unreadable); one that grows past the limit; a picture renamed to `.md`; a link to a folder; a folder without rights; 10,000 programs and one note; a folder with nothing.
- **Two roots, one hidden.** Its counts by kind must show in no number, no sum and no `complete`.
- **A file of tomorrow, one of 1970, one without a time.** Both ends of a range, equal ends, ends swapped.
- **Prefixes:** `a`, `a/`, `a/b`, one with an accent in the other spelling, the empty text, one that is a file.
- **Update by hand, by walk, by host, in every order of three.** When is `known_from` untrue?
- **Planted faults:** the key not carried on by an update; hidden files in `files_known`; the unknown counted as 0; a filter by path that gives the root's whole count.
- **The words:** give the account of three folders to a person who has not read the design, and ask what was not looked at.

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** a sum that is right on made folders and wrong after months of small updates.
- Can cause F-36 (that something is hidden is told) and F-32. Helps against F-13 and F-92.

## Least sure of

Whether one account can serve both a folder that was walked and a host that names files itself. For the second, "complete" speaks only of what the host named, and few readers will notice the difference.
