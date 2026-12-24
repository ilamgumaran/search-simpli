# E1. Several indexes, one ranking

- **Step:** E1 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for A3
- **Depends on:** A3
- **Tools first:** T-01, T-02, T-05, T-14
- **Needs from the maintainer:** nothing new: VD-03 and VD-22 were answered for A2. If results cannot be made equal because of the title part, VD-22 goes back to him
- **Size:** M: about 500 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** nothing a host sees; no exported name. The natives, if other code changes in them
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

A phone with three libraries has to ask each one by itself, and three lists with three rulers cannot be put into one. This task makes several indexes answer as **one** big index with every stored copy would, to the last bit. It is also the heart of any network: between machines the same code runs, and only carrying and waiting are added.

## What

By [several indexes](../design/several-indexes.md).

**Part 1. The reference first, then stop.** In `src/search_platform/`: counts added, one plan, a leaf for each part, the join, doubles. It must pass the vectors and T-14's cuts of a small collection before any Zig.

1. `Counts` over several indexes: collection figures and frequencies added as `u64`, the averages formed once; union of title mates and verb forms; `near` gives **all** near words with their counts, and only the planner cuts to three. Today `fuzzy.compute` cuts in each index. **Counts are of stored copies.** The plan's analyser and cutter are those of the first index that is open; another one's index is not counted.
2. `merge.join` of many lists: each list checked (made under this plan, sorted, not too long, numbers finite), a bad one dropped and its part marked `invalid`.
3. Doubles: same key, hash and passage (never by passage id, which names a passage inside one index only): keep the one whose part's name is first by its bytes, the others in `also_at`, at most eight. **Never by path alone:** folders indexed without roots all use `r-legacy` and bare paths, so two libraries both hold `readme.md`.
4. The hash from the source section, asked for only when two hits have the same path and lines, through a function handed in. No hash on one side: both are shown, with the warning `copies_not_compared`.
5. The finish once: join of channels by rank, then the second cap.

Rules: SPEC-MERGE-01 to 04, 11, SPEC-MERGE-09, SPEC-ANSWER-08.

## Known before the start

*Added 24 December 2026 with the test of [S9-T14](../../tasks/S9-T14.md), by the orchestrator. Measured with today's engine on D-J2, 290 questions in `content`. Nothing here is decided.*

- **Every list differs today.** Cut into 2, 7 or 50 parts by three rules, the plain join differs from one index in 287 of the 290 questions in every cut: all the questions for which one index finds anything. Until it is 0, the count of differing questions does not tell one attempt from another; the tool's columns `files` and `order` do.
- **Each part rewrites the question by its own words, in three ways,** so adding up the counts for the score alone does not make the lists equal:
  1. *The limit on verb forms.* A word takes another form of itself only if that form is in no more passages than the word is (`appendVerbForms` in `zig/src/core/fold.zig`). Each part judges that by its own counts, so a part can leave out a form that one index takes, and take one that it leaves out. With that one line taken out of a scratch engine, no joined list was shorter than one index's in any cut. Uniting the forms, as point 1 of *What* has it, is not enough: **the limit must be judged on the added counts.**
  2. *Near words for a misspelling* are chosen in each part. Point 1 of *What* has this.
  3. *A file found by its title alone* is shown by its first passage. A part that rewrites the question can show another passage of the same file.
- **A damaged part may open.** `searchd` refuses an index with one changed byte in its `MANIFEST`, `documents` or `lexical` file. With one changed byte in any other file it opens without a word, and in the cases tried its `content` lists were unchanged. The join cannot lean on the open to find a bad part.

## Not in this task

A call for hosts, states of parts, pages for a set, memory shares (E2). Several segments (G1). Threads (F3).

## Acceptance

1. VT-SET-01: D-J2, D-TEXT and D-WANDS cut into 1, 2, 7 and 50 indexes, spelling and verb forms on, on arm64 **and** x86-64: every result equal byte for byte to one index: bits, order, reasons. **0 questions differ.** And with a tenth of the files in two of seven parts, against one index that holds both copies under two roots: the same score bits.
2. VT-SET-02: the 84 vectors of the kinds `tree` (70), `pages` (7), `unlike` (1), `askers` (4) and `beat` (2), in engine and reference; those of `tree` that need values or vectors only if D2 and C4 are built, else named with their step.
3. VT-SET-03: 10,000 random trees, depth to 4, doubles, copies of different age, one cap: equal to one sort for every shape and every order of arrival.
4. VT-SET-04: equal texts are one hit with `also_at`; unequal are two; without a hash on one side, or with a damaged source section, two and the warning. A set without equal paths loads no source section.
5. One index alone: answers byte-equal, and VT-TIME-02 again: no cell fails. This code is in every phone's daily path.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-SET-01 | differential | D-J2, D-TEXT, D-WANDS; both processors |
| VT-SET-02 | vectors | D-VEC |
| VT-SET-03 | property | 10,000 trees |
| VT-SET-04 | unit | made folders |

**Tools needed first:** TB-01 ([T-01](T-01-vector-runner.md)), TB-02 ([T-02](T-02-answer-comparer.md)), TB-05 ([T-05](T-05-digest-of-bits.md)), TB-14 ([T-14](T-14-cutter-of-indexes.md)).

## Stop and ask

- One question that differs, if its cause is the title part or the uncut near words.
- A sum passes 2^32 anywhere it is still kept in 32 bits.
- The reference and the engine agree with each other and not with one index.

## For the tester

- **Random trees with seeds and a generator of your own,** and both processors run by you.
- **Cuts of your own:** a word that only a part of three files holds; one part with a near word that no other has; a part of the same files twice; a part with nothing; more parts than files.
- **Near words:** a word whose three best near words are different in each part and different again in the whole. Make one on purpose; it is the design's own reason for the uncut lists.
- **Averages:** parts of 1 and of 48,000 files. One rounding too early shows here in the last bit.
- **Doubles:** equal text and other path; equal path, one byte different at the end of the file; `retain_source: false` on one side; three copies of which two have hashes.
- **Rights:** hidden files in one part only. The sums must not betray them.
- **Planted faults:** a list cut at k − 1; the first that came kept in place of the first by name; frequencies added before rights.
- **Time and memory of one index,** as if nothing else had been built.

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** the title part. Its share is a rule of each index today, and in the last bit it is added in another order than the specification's.
- Closes F-01, F-03 and F-95 inside one process. Can cause F-05 and F-66.

## Least sure of

How long the uncut near lists are over fifty vocabularies. In one process it should cost little; nobody has counted.
