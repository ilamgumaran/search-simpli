# Test tools to build

**Status: Proposed.** Tools the [steps](by-step.md) need and the repository lacks. Sizes are guesses in lines, by someone who will not write them. None is part of a shipped library. "First needed by" is the step that cannot be judged without it; a tool is its own task, or the first part of that step's, and is itself tested by a planted fault.

## In the order they are needed

| Tool | What it does | Size | First needed by | Then by | Planted fault that must be caught |
| --- | --- | --- | --- | --- | --- |
| **TB-01 Vector runner for the engine** | As drawn in the [plan](README.md#how-the-vectors-reach-the-engine). Grows with the steps: numbers and one word's part; plans; joins; states; messages | 600 to 900 in Zig, 150 of them for A1 | **A1** | A2, A3, C4, D2, D3, E1, E2, H1 | One vector's last bit changed; one kind not claimed |
| **TB-02 Comparer of answers** | Two builds, one list of requests, whole answers byte for byte, and where order changed: by which scores. `compare_answers.py` was written on the branch of S6-T48 and is not on `main` | 200, mostly there | **A0** | every step that says "byte-equal" | A score changed by one unit; a field left out |
| **TB-03 Doors in parallel** | One file of requests through C, Dart, `serve`, `mcp` and command line; differences after the wrapping is taken off | 300 | **A0** | C3, E2 | One door that drops a warning |
| **TB-04 Held-out keeper** | Freezes a set by salted digests, splits by rule, reads the held-out half from outside the repository, runs it once an attempt, prints counts and intervals only, keeps a log ([the keeper](data.md#the-keeper-of-held-out-cases)). *Since [VD-84](../decisions.md#taken) the held-out half lies in the repository: salt, outside file and log fall, and the tool as built has to be changed before C0's freeze* | 250; much of it stands in `local_context_score.py` | **C0** | C2, C4, D7 | A case's outcome in the public output; a case changed after the freeze; a third attempt |
| **TB-05 Digest of bits** | Scores and weights over a made range; one digest for each target. In the repository's checks for macOS arm64 and Linux x86-64; in the test app for phones | 150, and 50 in the app | **A2** | F1, F2, every new processor | One operation regrouped |
| **TB-06 Phone measures** | The four figures: library bytes, open, highest memory, first question, ten times each, by the [working definitions](README.md#phones-working-definitions); a page of the test app that runs a named list and shows text. Missing: one trial on each phone to see the spread (VQ-301) | 250 in the test app | **A2** | B1, B3, D3, E2, F2 | A build that opens with 20 MB more |
| **TB-07 Evidence scorer** | Takes a pack apart, checks it against the files, counts complete cases inside each budget; paired bootstrap | 250, from `evidence_pack_replay.py` and `local_context_score.py` | **C2** | C3, C4, and D1 for the bootstrap | A line twice; a piece that is not in the file |
| **TB-08 Phone-shaped index** | The maker of D-PHONE | 200 | **A2**, for the phone's figures | B1, B2, D3, G4 | A digest that differs on the second run |
| **TB-09 Faults for kept files** | Today's hooks at syncs and renames, widened: every step by number, a killed process, a full disk, readers on old generations | 400 in Zig | **B1** | B2, D4, G3 | A prune that forgets one file |
| **TB-10 A library that knows one kind less** | A test build with one kind of section struck from its table; and a keeper of the last six released libraries | 100 | **B1** | C4, D1, G1 | A `required` kind it passes over |
| **TB-11 Fuzzers** | One for each reader of outside bytes, with a checking allocator; seeds from kept folders and vectors; every crash kept as a unit test. Zig's own fuzzing or a plain loop with mutation: to be tried in the task | 300, then 50 for each reader | **B1** | D1, H1 | A length read without its bound |
| **TB-12 Counting allocator and trim pressure** | Bytes by owner (base, question, kept); eight threads beside a trimmer | 200 | **B3** | F3, long run | A list never given back |
| **TB-13 Maker of catalogues, and the plain walk** | D-CAT; and random small catalogues with a filter-sort-count written without a look at the engine | 500 in Python | **D0** for D-CAT, **D2** for the walk | D3, D4, D5 | A missing value sorted first |
| **TB-14 Cutter of indexes** | One set cut by file into n indexes, whole answers compared with one | 200 | **E1** | E2, F3, G1 | A list one shorter than k |
| **TB-15 `adapt_equal.py`, `adapt_gain.py`** | Every output under every switch; the gain of one class, in turns | 300 | **F1** | F2, F3 | A kernel wrong at length 17 |
| **TB-16 Routing count** | Cuts D-ROUTE by owner, builds cards, counts what stays and what is lost | 400 in Python | **H0** | H5 | A card that lacks a word |
| **TB-17 Month of changes** | D-MONTH; and random changes against a fresh index | 300 | **G2** | G4 | A file whose old copy is still found |
| **TB-18 Simulator** | One process; clock, messages, faults and liars from a seed; the real node code; a checker that knows the truth | 1,500 to 2,500 | **H1** | H2, H4, H5 | A partition counted twice |

Together 6,000 to 8,000 lines, about a third of it for phases 6 to 8. That is not far from the size of the product lines of phases 0 to 3.

## What to begin with

1. **TB-04 with the set D-EVID.** It takes longest, and C2 cannot be judged without it.
2. **TB-02 on `main`.** Small, nearly there, and used by almost every step.
3. **TB-01, its first 150 lines.** From then on specification and engine cannot drift apart unseen.
4. **TB-05.** VQ-04 has asked for it since the vision's first draft.
5. **TB-08 before A2,** whose phone figures are taken on its index. **TB-09, TB-10 before B1,** since B1 has no way back.

TB-06 has to be begun early for another reason: every step reports four phone figures, and the [definitions](README.md#phones-working-definitions) have not been tried on a phone yet.

## What needs no new tool

Goldens of words and cutters, the 290-question gate, the five-run rule, the checks on layers and requirements, `measured_baseline.py`, `index_size_budget.py`. `s4t11_budgets.py` compares an update with a fresh build and only has to learn the new sections.

## Weakest point, by its author

Tools nobody ships are the first to be cut when time is short, and most of these stand before the step a user would notice. The sizes come from comparing with scripts in the repository by eye. The simulator's checker is the most delicate piece: if it counts coverage by the same thought as the node, both can be wrong and agree.
