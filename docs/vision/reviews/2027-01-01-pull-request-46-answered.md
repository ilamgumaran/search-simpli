# Pull request 46 answered: a complete index recovered, not a plausible one

**Status: Proposed; nothing here is adopted, registered, filed or decided.** Written 1 January 2027 for [S8-T83](../../tasks/S8-T83.md) by Claude Opus 5.6. It answers the reviewer's page [fail-closed recovery](../research-track/independent/2026-12-31-fail-closed-recovery.md), which is not edited.

*(run)* was seen on an engine built for this task from the branch's tree, on invented files. *(code)* was read in the source. *(model)* is a program on invented states. *(reasoning)* is none of these. *(the page)* is the reviewer's. No web page was opened, and nothing was timed.

A **batch** is a partial update that a host feeds: some files, not all. A section is **refused** when its bytes are whole and the system does not let the engine read it.

## First: what a built engine does

**The page is right in its main point, and it is worse than the page could show: nothing has to be damaged.** One section of the current generation was refused for a moment. A batch of one new file, its root declared, then published that file alone. 13 documents became 1, with exit 0 and `recovered: missing_section`. Documents, lexical, source and state each do it alone *(run)*. [S6-T95](../../tasks/S6-T95.md) had run a missing section only.

### Door by door

One new file over an index of 13, a section missing. Refused instead of missing gives the same where it was tried: the command line, the library, and `index --update` *(run)*.

| Door | After | Said |
| --- | --- | --- |
| `searchd apply`, root declared, also with the right `--expect-generation` | **1** | exit 0, `recovered: missing_section` |
| `ss_apply_changes`, root declared, with the right `expect_generation` | **1** | a report, the same word |
| `serve` and `mcp` with `--allow-write`, running when the file goes | **1** | a result, the same word |
| `serve`, started after the loss | documents: does not start. State: **1** | the same word |
| `searchd apply`, root not declared | nothing changed | exit 1, `names an undeclared root` |
| `searchd index`, whole and `--update`; `ss_index_folder`, both ways | **13** | `recovered` on an update only |

An index whose source or state was gone still opened and answered in full before the batch *(run)*.

### What `keep_generations` leaves

A section refused during the update; generations 1 and 2 were whole before it *(run)*.

| `keep_generations` | Generation 1 | Generation 2 |
| --- | --- | --- |
| not set, or 3 | whole on disk | whole on disk |
| 2 | removed | whole on disk |
| 1 | removed | **removed: the 13 old documents are in no file any more** |

Removing is what the setting promises. But the new generation does not hold what the removed ones held.

**Is anything of the 13 still reached when the right comes back?** *(run)*

| Way | Documents seen |
| --- | --- |
| A new open; `query`; `serve` | 1 |
| A server that was running all the time | 1: it goes over to the new generation |
| A library handle opened before the update, still open | **13**, until it is closed |
| The next batch | 2: it builds on the one |
| An empty list | 2, nothing published |
| The saved `MANIFEST` of generation 2 put back by hand | 13. No call does it |

So with the files whole on disk, only an old open handle still reaches them.

### Three further cases

| Case *(run)* | What happens |
| --- | --- |
| **A lost label** | The index held a root with a label. A batch named the root again without its labels and added one file. On a whole index the label stayed. Over a missing section it was gone, and an asker without the label found the file. With the label said again in the batch it held |
| **The silent case** | `MANIFEST` and `INDEX-STATE.json` both gone, sections still there: 13 became 1 and the report says **no** `recovered` |
| **Published, and told "failed"** | Nothing damaged. The pointer could not be written (a folder stood at its name). The update was published, 14 documents, and the caller was told `SS_ERR_IO: IsDir`. The same call again: `stale: generation is 3`. Nothing is lost |

### Batches that name no file

`apply.zig`, line 1094, lets `remove_root` pass without its root being declared *(code)*. So the refusal that stops a batch of files does not stop this one. *(run)*, the same for a missing and a refused section, a missing `MANIFEST` and the silent case:

| The batch | On a whole index | On a broken one | Said there |
| --- | --- | --- | --- |
| One `remove_root`, no `roots` | its files go: 13 to 11 | **0 documents** | exit 0, `roots_removed: 0`, `recovered` (not in the silent case) |
| `remove_root` of a root that never was | nothing published | **0 documents** | the same |
| Roots and no changes, to rename a root | 13 | **0 documents;** that root is the only one left | the same |
| An empty list | nothing published | **0 documents** | the same. Known: [S6-T57](../../tasks/S6-T57.md), ruling 14, undecided |

The right `expect_generation` did not stop a `remove_root` over a refused section. The older files stay on disk, as above. One `remove_root` with one added file, and no `roots`, is refused for the added file.

### Which loss a host sees first

An index with file names, each section missing and then refused; both gave the same *(run)*.

| Section | A fresh open | The next update, its root declared |
| --- | --- | --- |
| documents | fails: `FileNotFound` or `AccessDenied` | 13 to **1** |
| lexical | fails, the same | 13 to **1** |
| source | **works:** 13 listed, text found | 13 to **1** |
| state | **works:** 13 listed, text found | 13 to **1** |
| profile | works | 14 |
| file names; file-name words | works; the command line's `query`, which also asks the names, fails | 14 |

**Source and state are the worst pair.** The host sees a whole, working index, and its next update empties it. Losing the last three harms no document: the update makes them again.

### Inside or outside the words a host is given

| Case | Where | The words | |
| --- | --- | --- | --- |
| 13 to 1, a section **missing** | [`apply_changes`' own page](../../folder-knowledge-implementation.md), lines 499–502 | "when the previous generation lost its `MANIFEST` or a section the writer starts from an empty table […] and says so: a host must then send its files again" | **Inside** |
| | [Result schema](../../../contracts/tools/apply_changes.result.schema.json), line 239 | "Present when the writer rebuilt state: the host must send its files again." | **Inside** |
| | [C header](../../../zig/include/search_simpli.h), 1110–1111 | "`recovered` when the previous generation could not be read" | **Inside, but weaker:** it does not say what to do |
| | [Publication and recovery](../../publication-recovery.md), 82 | "every file is read and indexed again (a full index), and a full generation is published" | **Outside.** True of a folder, false of a batch. The page does not say so |
| 13 to 1, a section **refused** | The same four | "lost" in the first; "missing or unreadable" in the last | Under the schema and the header **inside**. Under `apply_changes`' page **outside**: nothing was lost |
| `remove_root` alone | `apply_changes`' page, 476–477 | "`remove_root` of an unknown root are no-ops" | **Outside.** Over a broken index it empties it. "Send its files again" is said there too |
| Roots and no changes | `apply_changes`' page, 443–444 | "Re-declaring a root updates its label, kind, labels and retention" | **Outside:** every file goes as well. "Send its files again" is said |
| Kept generations go | [Generation lifecycle](../../generation-lifecycle.md), 73 | "the kept set is the current generation plus the N-1 newest older complete generations" | **Inside** |
| | Publication and recovery, 83 | "older generations are pruned only after the full generation has been published" | **Outside:** what a batch published was not full |
| A lost label | `apply_changes`' page, 443–444 | "Re-declaring a root updates its label, kind, labels and retention" | **Outside.** Nothing says that "send its files again" includes the roots' labels, nor that a label not said again is gone |
| The silent case | [Incremental indexing](../../incremental-indexing.md), 277–278 | "A directory with no `MANIFEST` and no state file is simply new, and reports no `recovered`" | **Inside,** though written of folders. The same engine counts the sections that are there as traces, and takes 3 as its number |
| Published, told "failed" | `apply_changes`' page, 503–505 | "A failure after the manifest is published and before the state is written leaves the new generation readable" | **Inside** for the disk. It does not say that the caller is told an error |
| | C header, 1066–1068, and 300 | "a second mismatch there fails a write whose generation is already published"; and, for the codes in general, "retry on SS_ERR_IO" | **Inside** for that one cause, a file swapped in. **Outside** for any other |

**One sentence is wrong.** [The MCP page](../../mcp-server.md), line 58, says that `searchd apply` onto a folder whose `MANIFEST` is gone "is refused". It is refused only if the batch does not declare the root. With the root declared it published 1 document *(run)*.

### What a host can do today

What the runs show, and no more. Which mend is right is the maintainer's.

| A host | Shown by a run? |
| --- | --- |
| does not declare roots in an ordinary batch | **Shown for a batch of files, and shown not to help** for a lone `remove_root` and an empty list: they empty the index. A batch of files is refused over a missing or refused section, over a missing `MANIFEST`, and in the silent case. The same batch passes, 14 documents, once the right is back |
| says the labels again whenever it does declare a root | **Shown** for a refused state section: the label holds. The other files still go |
| sends `expect_generation` | **Shown to help** when `MANIFEST` is gone, and in the silent case: `stale: generation is 0`. **Shown not to help** over a section |
| sends everything again on `recovered`, roots with their labels | **Shown:** all files back, and the labelled ones hidden from an asker without the label. **Not shown:** waiting entries, files sent by path, more than one batch. **No help** in the silent case, where `recovered` is not said |
| leaves `keep_generations` unset, or at 2 | **Shown:** the files of generation 2 stay. No call opens them |
| asks for the generation after an error that is not a refusal | **Not shown** as a rule. In the one case run, the second try said `stale` |

## In short

1. **The leading case is right, and wider than reported.** It is in product code, at the lines the page names.
2. **The probe's table is right to the last digit,** and so is its lesson: after the loss no rule can know what the lost files were.
3. **The two further sites are right as code.** The six calls cannot fail, and the sweep cannot meet a bound file, through a shipped door today *(code)*; in a small test both faults show *(run)*.
4. **The proposals go against words the repository has today.** That a batch starts from an empty table is written down as the design. So a refusal is a change of contract, and the maintainer's.
5. **Three questions go to him,** VQ-405 to VQ-407, in the [Report](../../tasks/S8-T83.md#report).

## The description, whole

> Independent follow-up to S6-T95 and S8-T79 / PR #45. High: host-fed partial apply published a batch alone over a broken generation (13→1 documents, reported by S6-T95); an older valid snapshot can revive revoked evidence. Exhaustive 81-state toy: batch-only wrong 72; older snapshot + batch wrong 72 and unauthorized in 32; verified replay exact in 81. Unchecked replay gaps wrong in 180/243. Propose a small fail-closed ordinary-delta repair, explicit authoritative rebuild, distinct known-committed vs indeterminate publish outcomes, no automatic rollback as current; optional complete host replay only if needed. Please independently reproduce and file a narrow recovery task before shared-section format decisions. S8-T65 query proof is promising but not yet the full contract. Docs only; no runtime or format decision.

## The statements, one by one

**D** is the description, **P** the page. Demands are no statements of fact; they come [later](#the-proposals-beside-the-repository).

| # | Statement | |
| --- | --- | --- |
| D1 | It follows S6-T95, and S8-T79 with pull request 45 | **Right** |
| D2 | A host-fed partial apply published a batch alone over a broken generation, 13 to 1, reported by S6-T95 | **Right**. S6-T95's Report, "The host-fed case". [Made again here](#first-what-a-built-engine-does) *(run)* |
| D3 | An older valid snapshot can revive revoked evidence | **Right**. *(model)*. No call of the engine opens an older generation |
| D4 | The toy is exhaustive over 81 states | **Right**. 81 pairs of an older and a newer state |
| D5 | Batch only: 72 wrong | **Right** |
| D6 | Older snapshot and batch: 72 wrong, 32 unauthorized | **Right** |
| D7 | Verified replay: exact in 81 | **Right** |
| D8 | Replay with gaps, unchecked: 180 of 243 wrong | **Right** |
| D9 | S8-T65's proof is promising and not the full contract | **Right**. See P8 |
| D10 | Documents only; no runtime or format decision | **Right**. One page, 72 lines |
| P1 | Main was read at `647a4416`, the branches at three commits | **Right**. All four exist. S6-T95, S8-T79 and S8-T65 are merged since |
| P2 | No engine was built and no held-out case read | **Not checkable here** |
| P3 | F-59, F-86 and F-106 to F-108 are related | **Right**. [Failure register](../failure-register.md) |
| P4 | 19,200 synthetic comparisons, all equal | **Right**. [S8-T65](../../tasks/S8-T65.md) |
| P5 | The tester's further cases, all equal | **Right**. 4,800 and 3,540 questions |
| P6 | The tester checked 2,748 live entries of word lists, places included | **Right** |
| P7 | The proof is in tests only | **Right**. No product file changed |
| P8 | It does not cover vectors, `fuzzy` and `fold` as they are by default, prefixes, collapse, time | **Right**. S8-T65 names more: `per_file`, more than two parts, imported indexes |
| P9 | S6-T95's builder reports 13 to 1, exit 0, `recovered: missing_section` | **Right**. The builder ran it. **No tester was started.** The orchestrator ran the first script again, not this case |
| P10 | `apply.zig` 955–967 catches three errors, releases the old mapping and goes on with no previous generation | **Right**. *(code)*; *(run)* for a missing and a refused file |
| P11 | 898–900 compares the number in `MANIFEST`, and not whether its contents were verified | **Right**. *(code, run)*: the right number did not stop 13 to 1 |
| P12 | So a matching number is no proof that the old files were loaded | **Right**. *(run)* |
| P13 | 1507–1523 publishes `MANIFEST` before the pointer, and a failure of the second can be told as a failure after publication | **Right**. *(code, run)*. [The case](#three-further-cases) |
| P14 | S8-T79 found this, and the risk to shared files, by itself | **Right**. Its ruling 6, (a) and (b). It had read (a) and not tried it |
| P15 | A folder can be built again if its whole list and its bytes are there | **Right**. *(run)*: 13 to 13. With one file unreadable: 12, and `unreadable: 1` |
| P16 | A host's one-file change is not that list; a declared root, a checksum or an older whole generation gives no right to drop the rest | **Right**. *(reasoning)*. Today's engine takes a declared root as enough |
| P17 | A synced folder with absent files is not surely a whole list | **Right**. *(reasoning)*; F-105 and the rule "never in a synced folder" |
| P18 | In the founding vision authorized evidence and explicit coverage are not negotiable | **Wrong in part**. [It](../../journey/01-vision.md) has authorization, and no word of coverage. "Not optional anywhere", with both, stands in [architecture](../architecture.md) |
| P19 | Two histories can look the same after the loss, so no rule gets both right | **Right**. *(model)*. At most 9 of 81 can be right |
| P20 | It is a limit of information and not a new algorithm | **Right**. *(reasoning)* |
| P21 | The program was run in JavaScript | **Not checkable here**. No such runtime here |
| P22 | The table's four rows | **Right**. To the last digit |
| P23 | "Missing" and "unauthorized" can overlap | **Right**. 8 of 81 cases have both, and 8 of 243 |
| P24 | A verified sequence would refuse all 243, the harmless ones too | **Right**. 63 of the 243 are right all the same |
| P25 | The 81 whole replays are exact by construction | **Right** |
| P26 | The third file is the same in all arms | **Right**. So the toy cannot show a label lost by the batch itself. [The engine does](#three-further-cases) |
| P27 | The state section bound by `MANIFEST` is what counts after publication | **Right**. [Publication and recovery](../../publication-recovery.md), line 18 |
| P28 | The expected-generation check stops a blind second try | **Right**. *(run)*: `stale: generation is 3` |
| P29 | A generation's number does not say whose batch it was | **Right**. *(reasoning)* |
| P30 | A checksum shows neither authority nor that no tail is missing | **Right**. *(reasoning)* |
| P31 | What SQLite's page on atomic commit says | **Not checkable here** |
| P32 | What SQLite's page on its log says | **Not checkable here** |
| P33 | What PostgreSQL's page says | **Not checkable here** |
| P34 | The two sites were read on main at `72cc9101` | **Right**. Both files are the same, byte for byte, at `647a4416`, `72cc9101` and today. **Every line number holds** |
| P35 | 1527–1534 makes six `toOwnedSlice` calls after the publication and the pointer | **Right**. Six, and after both *(code)* |
| P36 | The six can fail | **Wrong in part**. By their type, yes *(run, in a test)*. Through a shipped door no: each passes an arena, where making a list shorter in place always works *(code)*. [More](#the-two-further-sites) |
| P37 | So mending the pointer alone does not end the doubt | **Right**. By other ways than the six: the report's JSON and its last copy for the caller are made after the publication *(code)* |
| P38 | The answer itself may be lost on its way | **Right**. *(reasoning)* |
| P39 | `lifecycle.zig` 410–446 stops when `MANIFEST` cannot be read or decoded, and takes every `stat` error for "nothing is bound" | **Right**. *(code, run)* |
| P40 | 457–462 sweeps before the previous generation is checked | **Right**. *(code)* |
| P41 | A `MANIFEST` may bind a name of a temporary's shape | **Wrong in part**. The format allows it, except for the profile, and [generation lifecycle](../../generation-lifecycle.md) line 23 says so. No shipped door writes such a name *(code)* |
| P42 | It is a gate like F-106's and no change of format | **Right** |
| P43 | No engine was run for the two sites | **Not checkable here** |
| P44 | Killed processes and made-up states do not prove the barrier against a power cut | **Right**. Publication and recovery says the same, line 76 |

**54 statements: right 45, wrong in part 3, wrong 0, stale 0, not checkable here 6.**

## The probe

*(model)*. The reviewer's program is JavaScript. **It was not run.** A port to Python, line by line, gives all four rows to the last digit. Our own oracle was written from the page's words: named files, a list of records, sets of names an asker is shown. It gives the same, and so do closed sums.

| Rule | Cases | Wrong | Unauthorized | Missing |
| --- | ---: | ---: | ---: | ---: |
| Batch only | 81 | 72 | 0 | 45 |
| Older snapshot and batch | 81 | 72 | 32 | 32 |
| Whole verified replay | 81 | 0 | 0 | 0 |
| Replay with gaps, unchecked | 243 | 180 | 68 | 68 |

**It shows** that an older whole snapshot is no cure. Each observation fits nine different truths, so any rule is wrong in at least 72 of 81.

**It cannot show** how often this happens, what it costs, or what the engine does. It has two files and no roots. It gives "batch only" 0 unauthorized; on the engine the lost label makes that untrue.

## The runs

An index of invented files: generation 1 with 12 documents, generation 2 with 13, two of them under a root with a label. `searchd` was built in ReleaseFast, SHA-256 `d3e680c83207…`, the same digest as S6-T95's build. Every case had its own copy. The batch adds one file and declares its root.

| Generation 2 before the batch | The batch | An empty list |
| --- | --- | --- |
| whole | 14 | 13, nothing published |
| documents, lexical, source or state missing | **1**, `missing_section` | **0**, `missing_section` |
| documents or state refused | **1**, `missing_section` | **0**, `missing_section` |
| lexical or source refused | **1**, `missing_section` | not run |
| `MANIFEST` missing | **1**, `missing_manifest` | **0**, `missing_manifest` |
| `MANIFEST` and `INDEX-STATE.json` missing | **1**, nothing said | **0**, nothing said |
| profile missing | 14 | 13 |
| `MANIFEST` refused, or one byte of it changed; one byte of state changed; documents emptied | refused, exit 1 | refused, exit 1 |

- With no pruning every older section file stayed the same, byte for byte, in all of these.
- **Wrong bytes stop the write; absent or refused bytes do not.** The engine is strict where it can read, and lenient where it cannot.
- A folder's update is not wholly safe either. With one source file unreadable, an update on a whole index keeps its old text: 13. After a loss it gives 12, `unreadable: 1`, exit 0.
- "Refused" was made with mode 000. `InputOutput`, the third error, was **not made**: there is no safe way without a plant. By the code it takes the same path.

### The two further sites

Two small tests in a scratch copy of the tree, Debug. No product file was changed there.

**After the publication.** A batch with one good file and one wrong checksum. An allocation fails at each point after the publication in turn.

| The allocator | Allocations after it | What the caller is told when one fails | On disk |
| --- | ---: | --- | --- |
| An arena, as each door for a batch passes | 1 | `WriteFailed`: the pointer's text | published, opens, 24 passages |
| One that refuses to shorten in place | 3 | `WriteFailed`, then twice `OutOfMemory`: the pointer, its copy, the list | the same |

So the six calls are a fault of the code's shape and not of a shipped door. The pointer's own allocation is reached by each of them. The library would call it `SS_ERR_INTERNAL` *(code)*.

**The sweep.** The documents section was bound under a temporary's name, by hand.

| `MANIFEST` | `stat` | Removed | The bound file | Once `MANIFEST` is back |
| --- | --- | ---: | --- | --- |
| whole | works | 0 | stays | opens, 23 passages |
| a link to itself | `SymLinkLoop` | 1 | **removed** | `FileNotFound` |
| a link into a closed folder | `AccessDenied` | 1 | **removed** | `FileNotFound` |

It breaks the function's own comment, "a `MANIFEST` that cannot be read […] sweeps nothing", and generation lifecycle line 23, "the sweep never unlinks a bound name". **No shipped door gets there:** each binds `documents-N` and its like. Only a caller of the Zig core with a manifest of its own could, and that line tells it not to. A test of a `MANIFEST` whose `stat` fails does not exist; tests of one that cannot be decoded do.

## The proposals beside the repository

| The page asks | The repository today | It would change |
| --- | --- | --- |
| **1. Refuse an ordinary batch over a broken generation,** and leave all as it is | **Contradicted:** `apply_changes`' page, 499–502, has the empty table as its design. **Left open** by S6-T57's ruling 14 (the empty list) and S6-T95 ("a contract question") | A contract's word, an error a caller sees, what every write door refuses |
| 1, *no `MANIFEST` but old traces is no first creation* | **Contradicted:** incremental indexing, 277–278, "simply new" | The same |
| 1, *the whole rebuild is a call of its own* | **Said for a folder:** `index` and `ss_index_folder` without `update`. **Not said for a host's batches** | A contract's word, if it is a new call or field |
| 1, *no name or path in the error* | **Said but weaker:** today's refusals name the root | An error's text |
| **2. Keep "published" apart from "the pointer failed",** and name what is not sure | **Said but weaker.** Header 1066–1068 for one cause; publication and recovery tells of the second folder sync: "visible but not known to be durable". The caller gets a plain error in each | An error a caller sees, or one more member in a report |
| **3. Never fall back by itself to an older generation as the current one** | **Already so in the code:** an open reads only what `MANIFEST` names. **Open in words:** generation lifecycle, 135, "fail-closed startup or rollback" | Nothing today. A sentence, if he decides it |
| **4. A host's journal, only if needed** | **Not said.** Generation lifecycle, 138, leaves "a manifest history or append-only commit log" open | Nothing now |
| **Site 1. No step that can fail after the publication** | **Not said** | Product code only, unless the answer changes as in 2 |
| **Site 2. Sweep nothing until the bindings are known** | **Said;** the code is weaker for a `stat` error | Product code only |

Two notes on proposal 1.

- **A refusal for good would be too much.** "A phone with no human to delete the directory heals itself on the next import" ([incremental indexing](../../incremental-indexing.md), 267–268). For a folder that is right and should stay. For a batch there is nothing to heal from.
- **A refused file may come back; a missing one may not.** A host would want to know which it is: wait, or send everything.

## The next task and its gates, beside the rules

| The page asks | Beside the rules |
| --- | --- |
| A narrow recovery task before step 2 of the incremental form | Fits. The design holds step 2 back until HYP-2 has its verdict. **The order is the maintainer's** |
| The maintainer decides behaviour, error and version | Fits |
| Faults are planted, no power is cut | Fits. VQ-342 has the power cut |
| Every door that writes, a separate reader, the answer held against `MANIFEST` | Fits. Here six doors were run, without files by path and without an import |
| No successful partial replacement, no stale right, no reachable section removed, no doubt told as a fact | Good gates. The first is the question itself: today's words allow it |
| Bytes, time and disk measured beside today's engine | Fits; not done here |
| This mend and S8-T65's proof before the memory-bounded builder and the 10 GB run | **The maintainer's.** VQ-395 asks when the 10 GB stage comes. Our word: the mend is small and touches no form |
| No format is approved | Fits |

## Offered to a later task

Nothing is filed. If the maintainer wants the task, the findings give it these points.

1. **The one place.** `apply.zig` 955–967 decides for all doors. A host's batch and a folder's walk part there.
2. **Cases:** each section and `MANIFEST`, missing and refused, and `InputOutput` by a plant; the silent case; an empty list; a batch of removals only (it also gave 0 documents *(run)*), a lone `remove_root`, roots and no changes; `keep_generations` 1, 2 and none; each door, a running server among them.
3. **A folder's update goes on healing itself,** tested beside it.
4. **Labels:** a root declared again over a lost table must not lose its label in silence.
5. **The answer after a publication:** the pointer, its allocation, the report's own text and copy, the second folder sync. What the caller is told is compared with `MANIFEST`.
6. **The sweep:** only `FileNotFound` means that nothing is bound.
7. **Words to put right in any case:** publication and recovery, 82–85, for a batch; the MCP page, 58; the header, 1110, which does not say "send again".
8. **Before any file is shared:** the store's rules 4 and 8, as S8-T79 noted.
9. **S6-T95's mend of the prune** touches the same code. Whether both are one task is open.

## What is the maintainer's

Whether a batch is refused; what a caller is told after a publication; where this stands in the order of work. They are VQ-405 to VQ-407 in the [Report](../../tasks/S8-T83.md#what-is-put-to-the-maintainer), with options and a recommendation. His too, and not asked now: a journal, and "rollback" in generation lifecycle, line 135.

## What was not checked

- The three linked pages of published work.
- `InputOutput` on a real engine; a full disk; a failing second folder sync; a power cut.
- Any device. **How often a host meets a refused section is not known.**
- Vectors, file-name sections, imports, files sent by path, waiting entries, large indexes, other systems than macOS.
- No tester has looked at these runs yet.

## The comment of 1 January 2027, answered

Written 1 January 2027 for [S8-T85](../../tasks/S8-T85.md) by Claude Opus 5.6. The reviewer's comment stands whole in that file. **Nothing here is adopted, refused, registered or decided.** The marks are this page's.

**In short.** What the comment says of our runs is right. With one file denied, a folder's update over a broken index publishes 12 of 13. The runs found two things the comment does not name. A folder's update clears a file's own label, with nothing damaged and nothing denied. And over an index that cannot be read it drops every root but the folder's. Both are open: [VQ-465 and VQ-464](../open-questions.md).

The engine was built for this task in ReleaseFast, `searchd` SHA-256 `5711f632d925…`. Its writer and its folder walk are unchanged since the build used above. Files and names are invented, and every case had its own copy. **Broken** means: a section of the current generation is missing or refused (mode 000), or `MANIFEST` is gone. The **silent case** is as above: `MANIFEST` and `INDEX-STATE.json` are both gone.

### Found with nothing damaged and nothing denied: a file's label is cleared

*(run; run again by the orchestrator)*

1. A folder is indexed. Its files stand under the root `r-legacy`.
2. A batch gives one of these files `required_labels: ["staff"]`. An asker without the label no longer finds it.
3. `searchd index … --update` runs over the unchanged folder.
4. **The asker without the label finds the file again, with its text.** The report counts every file as `unchanged`. Exit 0, no warning.

| Door | The label after |
| --- | --- |
| `searchd index --update`; `ss_index_folder` with `update` | **gone** |
| `searchd index`, the whole build | gone; it starts a fresh index |
| `--update`, this one file unreadable | stays: the file is carried as it was |
| `--update`, the state section refused | gone |

**Why** *(code)*. The walk sends each file without labels (`indexer.zig`, 416–418). The writer takes the labels of the change, for an unchanged file (`apply.zig`, 1332) as for a changed one (1359).

**The words beside it.** For a batch, [`apply_changes`' page](../../folder-knowledge-implementation.md), 445–446, says of a file's labels "absent means none". Nothing was found that says a folder's update clears them. [Incremental indexing](../../incremental-indexing.md), line 178, says that the entry of an unchanged file is "kept (re-appended as-is)".

**Not run:** a file whose text changed (by the code it is the same); `serve` and `mcp` as the door that sets the label.

### An index with other roots: a folder's update drops them

*(run; one state run again by the orchestrator)*. The index holds 13 files of a folder and two host roots of 2 files each, one of them labelled: 17. One file is added to the folder. **Nothing in the folder is denied.**

| Before the update | After | Said |
| --- | --- | --- |
| whole, or the profile missing | 18 | the other roots and the label stay |
| documents missing or refused; lexical refused; source refused; state missing or refused | **14: both host roots are gone** | exit 0, `removed: 0`, `recovered: missing_section` |
| `MANIFEST` missing | **14** | the same, `missing_manifest` |
| the silent case | **14** | exit 0, `removed: 0`, **no `recovered`** |

These are the states that were run, through the command line; through the library the whole index and the refused state. Lexical missing and source missing were not run on this index.

- **No later run of the folder brings the host roots back.** Only their host can. With `keep_generations` 1 no older generation is left either (state refused).
- The next batch for the labelled root is refused, `names an undeclared root`. If the host then declares the root without its label, the file is open to all.
- [Incremental indexing](../../incremental-indexing.md), 436–438, says that an update leaves host roots "untouched". That holds over an index that can be read.
- So the sentence above, that for a folder healing itself "is right and should stay", holds only where the folder's root is the only root.

*Not a finding:* `searchd index` without `--update` drops host roots from a whole index too. The same lines say so: it "starts a fresh index".

### The denied file, as the comment asks

*(run)*. A folder's index of 13. "One file" has mode 000. A later update, its mode given back, brought all 13 back in every row.

| Door | Before | Denied | After | What is said |
| --- | --- | --- | --- | --- |
| update, command line and library | whole | one file | **13,** its old text found | exit 0, `unreadable: 1`, the file named, no `recovered` |
| update, command line | documents, lexical, source or state, each missing and refused; `MANIFEST` missing | one file | **12** | exit 0, `unreadable: 1`, the file named, `recovered` |
| update, library | state refused | one file | **12** | the same |
| update, command line | the silent case | one file | **12** | the same, **no `recovered`** |
| update, command line | profile missing or refused | one file | 13 | as over a whole index |
| whole build, command line | whole; state refused | one file | **12** | exit 0, `unreadable=1`, **the file is not named** |
| whole build, library | whole | one file | **12** | the file named |
| update, command line and library; whole build, command line | whole; for updates also state refused, and documents missing (command line) | a subfolder that cannot be listed (000) | nothing changes | **refused:** exit 1, `AccessDenied`; the subfolder is not named |
| update, command line | whole | a subfolder that can be listed and not entered (444), 3 files | 13 | `unreadable: 3`, named |
| update, command line | state refused; documents missing | the same | **10** | `unreadable: 3`, named, `recovered` |
| whole build, command line and library | whole | the same | **10** | the library names them, the command line does not |
| update, command line | whole; state refused; documents missing | the folder itself (000) | nothing changes | refused, exit 1 |

- **The line between refusing and publishing is the list, not the bytes.** A folder that cannot be listed stops the run. A file that cannot be read does not.
- With `keep_generations` 1 and the state refused, the one file is then in no generation any more. Only the folder has it.
- Afterwards `find` and `search_knowledge` say `truncated: true`. The file's name is in `MANIFEST`. `index_status`, `list_files` and `roots` do not give it.

### The denied root label, as the comment asks

*(run)*. A host root `vault` with a label, 13 files, sent by path through `searchd apply`. Everything is sent again.

| Before | The label in the batch | An asker without it sees |
| --- | --- | --- |
| whole | not said, or said | 0 |
| documents missing or refused; lexical refused; source refused; state missing or refused; `MANIFEST` missing; the silent case | **not said** | **all 13** |
| the same | said | 0 |

- With one file denied as well (documents missing, state refused): 12 files, and the label goes or holds in the same way.
- A further batch that did not say the label left the files open.
- The root's `retain_source` went the same way: it was not said again, and the new generation kept no source text.
- **The label was not unreadable in most of these states.** The roots and their labels stand in `MANIFEST` *(run)*. The writer has read it before it looks at the sections, and then goes on without it (`apply.zig`, 889–897 and 955–967) *(code)*. Only where `MANIFEST` is gone can they not be read there.

**A folder's door neither takes labels nor keeps them for its caller.** It writes one root, `r-legacy`, and declares it without labels (`indexer.zig`, 420) *(code)*. A batch may not declare that root *(run)*. So "named again with its labels" cannot be run through it. Over the index of `vault` alone, with the same folder:

| Door | Before | What is left | An asker without the label sees |
| --- | --- | --- | --- |
| update, command line and library | whole | `vault`, and the folder's own 13 beside it | the folder's 13 |
| the same | state refused; documents missing | the folder's 13; `vault` is gone | 13 |
| whole build, both | whole; state refused; documents missing | the same | 13 |

### The comment, statement by statement

| Statement | |
| --- | --- |
| A section denied for a time loses the root's label | **Right** *(run)*. The runs above had a *missing* section; a refused one does the same |
| "Your own run": one unreadable file after a missing state, 12 and not 13 | **Right** *(read on a page)*. It is the run behind row P15, a folder's update. The row does not name the section; S8-T83's [Report](../../tasks/S8-T83.md#the-runs-in-figures) does: "a lost state section" |
| An ordinary update can keep the 13 | **Right** *(run)*. Over a whole index, with the old text |
| An old, whole generation is material for recovery and not evidence of what is current | **Right** of today's engine *(read in the code)*: an open reads only what `MANIFEST` names. As a rule it is a proposal |
| No format decision is implied | **Right** |
| VQ-405 (b), VQ-406 (b), VQ-407 (a) | A reviewer's recommendation |
| The rest | Proposals, next |

### The proposals, beside the repository

**Neither adopted nor refused.**

| The comment asks | Today | For a host; the cost | Words it touches |
| --- | --- | --- | --- |
| **(i)** A walk is a whole rebuild only if its list, its bytes and its roots' labels are whole | The list: **so already,** the run is refused. The bytes: told, not required. Labels and other roots: **not looked at** | It can trust the word "full". If it means a refusal, one file that is never readable, or not UTF-8, would keep a phone from healing | Header, 788–791: "publishes a full next generation". Incremental indexing, 261–268 |
| **(ii)** A partial rebuild, asked for by name, that tells what it covers and lacks | **Not there.** `recovered` and `unreadable` stand side by side, and no field says that roots were lost | One more option and field to know | A contract's word: `ss_index_folder`, `apply_changes` and its result |
| **(iii)** Neither that nor a batch is called a complete rebuild | **Contradicted:** "a full generation is published" ([publication and recovery](../../publication-recovery.md)); a dated line there excepts a batch | Words only | That page; the header; incremental indexing |
| **(iv)** No fresh declaration replaces rights that cannot be read | **Contradicted** for a batch *(run)*. A folder's update drops the other roots with their rights | It must say the rights again, or wait. Where `MANIFEST` can be read the engine could keep them | `apply_changes`' page, 443–444 and 498–502 |
| **(v)** An old, whole generation is not evidence of what is current | **Already so in the code.** Open in words | Nothing | [Generation lifecycle](../../generation-lifecycle.md): "fail-closed startup or rollback" |

### What is the maintainer's, after the comment

- **VQ-405 to VQ-407 stay open.** The recommendation on VQ-405 was written before these runs.
- **[VQ-464](../open-questions.md):** what a folder's update does when it cannot restore all that the index held.
- **[VQ-465](../open-questions.md):** what it does with a label that a batch gave to one of its files.

### What was not checked this time

- `serve` and `mcp` as a door that writes; files sent as bytes in the label table.
- `InputOutput`; a folder whose files are absent and not denied; `MANIFEST` refused.
- Vectors, file-name sections, waiting entries, large indexes, a device, other systems than macOS.
- Files were counted by what an asker is shown, not by reading the sections.
- **How often a host labels a file of the folder's root, or keeps other roots beside it, is not known.**
