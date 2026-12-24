# Today's operations, and what becomes of each

**Status: Proposed.** Part of the [design](README.md); belongs to [the interfaces](interfaces.md). For each operation of contracts 2.12.0: whether it changes, what it does over several indexes, what goes over the network, and what a host has to do. Read from `contracts/`, [`search_simpli.h`](../../../zig/include/search_simpli.h) and the Dart package.

## The rule

**Only a ranked list over several indexes needs a common ruler.** Search is the one operation that promises such a list, and so the one that gets a set, a plan and messages. For the others the host asks each index and puts the answers one after another:

- **`scan` and `list_files`** go by root and path; `read_span`, `outline` and `read_chunk` name one file or passage. Nothing is lost.
- **`find` ranks its places by score,** then by root, path and line ([`find.zig`](../../../zig/src/core/find.zig), `rankedBefore`). Its scores are made with each index's own counts, so two of its lists cannot be mixed into one, and one after another is **not** the order one big index would give: the best place of the second index stands behind the last of the first. What is kept is the promise of `find`: every place is there, and the totals add up. A host shows it as what it is, a list for each library.

So there is no `ss_set_find` and its like. If a host asks for one over all libraries in one order, that needs one ruler, and then it is a design and not a loop.

## Every operation

| Operation, C function | Its own shape | Over several indexes in one process | Between instances |
| --- | --- | --- | --- |
| `search_knowledge`, `ss_query` | stays. Last bits of scores once (A2) | `ss_set_query` (E2) | `search` → `answer` |
| `read_chunk`, `ss_evidence` | stays | the result names its `index`; the host asks that handle. An id names a passage inside one index only; the same id in two is two passages | `fetch` → `text`, for hits only, rights checked again |
| `find`, `ss_find` | stays | index after index, in the order the host names them; the totals add up, since each counts whole. A list for each index, not one order ([above](#the-rule)). The host's cursor is (index, that index's cursor); **an index's own cursor holds its generation and a place and not the question,** so the host must not use it with another one: `find` does not notice, `scan` refuses | **local.** It promises *every* place where a word stands. Over a network that would mean asking everyone and reading much text. `search` with a required word is the way there; a phrase in quotes is not in a plan ([VQ-302](../open-questions.md)) |
| `scan`, `ss_scan` | stays | as `find`; the host divides its time over the indexes, and adds up `files_scanned` | **local.** A stranger's pattern is work without a known end, and its answer copies text |
| `read_span`, `ss_read_span` | stays | the handle of the index named in the result | **local.** `fetch` gives the passage of a hit and not the lines around it ([VQ-303](../open-questions.md)) |
| `outline`, `ss_outline` | stays | the same | **local** |
| `list_files`, `ss_list_files` | stays | index after index | **local.** A list of names is what an owner wants to keep most; a card tells counts and ranges |
| `profile`, `ss_profile` | stays | one handle. `same_as` counts copies in that index only | **local** |
| `folder_profile`, `ss_folder_profile` | stays | numbers of files and kinds add up. The lists of the most frequent words do not (each index names only its first ones), so the host shows them side by side | **local**; facets (D3) are the shared way to count |
| `list_sources`, `roots`, `ss_roots` | stays | side by side; one root id may stand in two indexes for two things | card |
| `index_status`, `ss_status` | gains `waiting: "counts"` (B2; over C and Dart as an option of `ss_open_with`, B3, since `ss_status` takes no request) and `not_read` (C1) | each handle; short states in `parts` | card, and the parts of an answer |
| `apply_changes`, `ss_apply_changes`, `ss_index_folder` | stay; records later (D1) | always one index. A change over two is two calls, and may stop between them | `changes` → `changed`, for copies |
| `ss_import_json` | may refuse a newer `MANIFEST` (VD-82) | one index | none |
| `ss_open`, `ss_close`, `ss_version`, `ss_last_error`, `ss_free` | stay; `ss_open_with` beside the first (B3) | | |

**One thing changes for a caller who does nothing:** scores' last bits, and with them the place of two results that nearly tie ([how far](plan-and-scoring.md#how-far-a-score-moves-and-how-far-it-may)), and with a prefix under `both` or `filename` the order (VD-50), both at A2. A host that stores scores and compares them later has to know it.

## What a host changes, by phase

| Phase, steps | Must | May |
| --- | --- | --- |
| **0**: A0 to A3 | nothing. Not compare scores with ones it has kept | |
| **B1** | know the text `UnsupportedSectionForm`; keep its index out of synced folders ([moving an index](moving-an-index.md)); **never go back to an older library without a rebuild** | |
| **B2, B3** | nothing | ask for counts at the open (B3); call `ss_trim` when the system warns |
| **1**: C1 to C3 | nothing | give its answers to a model through `evidence_pack` in place of its own cutting of ten passages; show the coverage |
| **C4** | give the vectors, and name the model; from then on an older library cannot update the index | |
| **2**: D | declare its fields once; keep records in a folder of their own | filters, facets, groups |
| **3**: E | nothing | open a set in place of joining lists itself. If it joins today: stop, for its order would no longer be the engine's |
| **5**: F | nothing | `ss_configure`, `threads` |
| **6 on**: H | carry messages, prove who speaks, keep keys, know the clock and the battery | |

## The Dart package

`package:search_simpli` has one class over the C functions, and typed requests and answers.

- **The versions are tied:** it compares `ss_version()` with its own number and refuses any other, and it lists the symbols it needs. So each row that raises the contract is **one release of library and package together**, as now. A host never mixes them.
- **Kept:** every method of `SearchSimpli` (`open`, `status`, `query`, `evidence`, `find`, `scan`, `profile`, `folderProfile`, `outline`, `readSpan`, `listFiles`, `roots`, `applyChanges`, `indexFolder`, `close`) with its present arguments.
- **Added:** `openWith` and `trim` (B3); `evidencePack` (C2); `attachVectors` (C4); fields of `query` (D); `SearchSimpliSet` with `open`, `query`, `evidencePack`, `close` (E2); `configure`, `machineReport` (F1).
- **New words in an answer:** an unknown warning code is kept as `unknown`, but an unknown `FileStatus` or `ScanStopped` throws. Since the versions are tied, no old package ever meets a new library's answer; the rule for whoever adds a state is to add it to the package in the same release.
- **A set stays in the isolate that made it,** with the handles it was made of. The package's objects hold native addresses and a finalizer and cannot be sent to another isolate; its own header says so (`search_simpli_base.dart`). An app that asks from a helper isolate opens the indexes and the set there. Its owner closes the set first, then the handles. `trim` is called in the same isolate, so between two questions; that it is safe beside a running one serves hosts with threads, over the C interface.
- **Error codes:** one more, `SS_ERR_INCOMPLETE` (−8), from C3 on. Dart reads the code's name from the message, so an older pattern still finds it.

## How it is proven

VT-DOOR-01 (all operations byte-equal through every door), VT-SET-12 (the answers one after another hold the same places, files and totals as one index's answer, for `find`, `scan` and `list_files`; the order is compared for the last two only).

## Weakest point, by its author

"The host puts them one after another" is easy for one page and tedious for paging through five indexes. If two hosts write the same loop, it belongs into `ops/` after all.
