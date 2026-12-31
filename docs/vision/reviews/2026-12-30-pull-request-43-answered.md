# Pull request 43 answered: the writer's state in bounded pieces, and the sizes it asked for

**Status: Proposed; nothing here is adopted, registered, designed or run.** Written 30 December 2026 for [S8-T62](../../tasks/S8-T62.md) by Claude Opus 5.6. The pull request's two files are taken unchanged, at `3570b09c`: the page on [bounded writer-state updates](../research-track/independent/2026-12-30-bounded-writer-state.md), called *the page* here, and four lines in [the reviewer's register](../research-track/independent/README.md). One later comment by the same reviewer is answered with it.

**Whose a figure is:** *(toy)* comes from the page's two programs on invented rows, made again here outside the repository. *(our toy)* is a variant of ours on the same invented trace. *(measured size)* is the length of a file of a finished run. *(arithmetic)* is a plain sum on figures that stand elsewhere. *(code)* was read in the engine's source. *(reasoning)* is none of these. **No index was built, no question asked and no web page opened for this answer.**

## In short

For each file it has read, the engine keeps a small record, so that the next update knows what changed. All records together are the **writer's state**, or the list of read files. Every update writes that list whole. The reviewer asks how to write only a piece of it.

| | What was said | Is it right? | What follows |
| --- | --- | --- | --- |
| **The byte model** | Copying only the changed pages writes far less than the whole list. A small journal of changes saves more, above all where changes gather on few files | **Right to the last digit,** all 96 cells *(toy)* | [The toys](#the-two-toys-made-again) |
| **The comment** | Spread the busy files out, and the journal saves less: 55.9 % and not 74.8 % | **Right to the last digit** | [The comment](#the-comments-check-made-again) |
| **The replay probe** | 1,000 changes replayed, every check passed | **Right, but it cannot see its own mistakes.** The comment says so too. An oracle of our own agrees with it at every step | [The oracle](#an-oracle-of-our-own) |
| **The actual sizes** | Asked for first | **36.0 bytes a read file: 2.66 MB at 1 GB of text** *(measured size)* | [The sizes](#the-actual-sizes) |
| **The fixed slots** | An invented simplification, and said to be one | **The engine's records cannot stand in such slots as they are** *(code)* | [The slots](#the-fixed-slots-beside-the-real-records) |
| **The proposed gate** | Add a journal only if it saves 20 % over plain page copy | **It depends on one detail:** whether the tree's root has a page to itself | [The gate](#the-proposed-gate) |

**Four things found beside the page:**

- **The list is the smallest of the files that grow with the number of files.** At 1 GB it is 2.66 MB. The source, profile and file-name files are 38.2 MB together and are written whole too *(measured size)*.
- **A record of the list points into another file by a number, and that number moves.** One new file between two old ones changes the record of every file after it *(code)*.
- **What the journal can win is small beside the rest:** at most 0.4 % of what 64 units write in the reviewer's own earlier model *(arithmetic on two toys)*.
- **Names of files left out are dearer than files read:** 143 bytes each, in `MANIFEST`, which every open reads *(measured size)*.

## The description and the comment, whole

**The description** (pull request 43, "Research: bounded writer-state updates and atomic replay"):

> Docs-only independent research for the incremental-index design, at d51e7119 (0.14.11). S8-T58 identifies whole read-file state rewrites as a remaining cost even if searchable segments are bounded. Compare plain page copy, flat page directory, bounded transaction journal with dirty-page checkpoints, and existing whole-map rewrite. Primary references: SQLite WAL, LMDB, HotStorage 2011, FAST 2022. In the invented 100k fixed-slot model, uniform single-edit journal with 64-fragment cap writes 276.840 MB vs 327.680 MB page copy; hot batch-16 22.974 vs 90.178 MB; clustered batch-16 19.640 vs 22.909 MB. These are modeled bytes, including final fold, not actual engine/disk performance. The separate replay test checks 1,000 invented transactions, 5,510 current/historical equality checks, 2,000 abstract publication checks and 1,000 missing-fragment refusals. Request independent reproduction, actual state/section sizes, exact snapshot/rights/citation parity, one durable root, and crash/retention checks before choosing a format. Prefer plain page copy unless journal savings justify its recovery complexity. HYP-2 marks unchanged. No held-out data, Zig engine, native files or 10/100 GB benchmark run; no layout or feature adopted; maintainer decision remains open.

**The comment** (same reviewer, same pull request, 30 December 2026, 19:23 Eastern):

> Follow-up before the incremental-state design: independent sensitivity check on the toy byte model, reproduced twice. The hot keys in §3 occupy adjacent slots, which is generous to page reuse. Keep the exact same draws and disperse the same 1,000 hot keys. Use xorshift32 seed 193421 (s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return s >>> 0), replace each modulus draw with Math.floor(next()/4294967296*n), and keep the draw order. For hot keys compare x % 1000 with (x % 1000) * 100; all non-hot keys and all other model accounting stay the same. Batch 16, decimal MB:
>
> | Layout | Fragment cap | CoW | Journal + drain | Journal savings | Peak fold |
> | --- | ---: | ---: | ---: | ---: | ---: |
> | packed | 64 | 90.833 | 22.893 | 74.8% | 0.721 |
> | dispersed | 64 | 152.904 | 67.375 | 55.9% | 2.974 |
> | packed | 512 | 90.833 | 20.386 | 77.6% | 1.081 |
> | dispersed | 512 | 152.904 | 51.368 | 66.4% | 4.248 |
>
> The apparent savings and maximum checkpoint work both depend on physical locality, not just hot-key frequency. Include packed and dispersed hot keys, and actual touched pages per batch/fold in the eventual comparison. Do not assume a path-sorted layout or effective page reuse without measurement. Another limitation of §4: the replay and oracle share the update helper and generate rename values using the oracle. Supplement with an operation-level oracle independently interpreting source/destination existence, collisions, deletion and transaction semantics. These results are modeled bytes and abstract map checks, not a device or crash benchmark; HYP-2's registered gates are unchanged.

## The statements, one by one

**H** is the page's head, **1** to **5** its sections, **R** the four lines of the register, **C** the comment as [the task file](../../tasks/S8-T62.md) gives it. Requests, proposals and rules for a design are not in the table; they come [later](#the-five-requests-beside-the-rules).

| # | Where | Statement | |
| --- | --- | --- | --- |
| 1 | H | `d51e7119` is `main`, package 0.14.11 | **Right** |
| 2 | H | No code, library, frozen case or benchmark data changed | **Right:** one page of 136 lines, four lines in the register |
| 3 | H | No engine or load was run | **Not checkable** |
| 4 | 1 | The maintainer put incremental writes before faster whole rewrites | **Wrong in part.** The priority is his word. The "before" stands in the reviewer's own comment ([S8-T55](../../tasks/S8-T55.md)) |
| 5 | 1 | The visions and the invariants agree: smallest authorized, cited evidence; search apart from generation; complexity earned by measurement | **Right:** [the first vision](../../journey/01-vision.md), INV-01, INV-03 and INV-09 |
| 6 | 1 | The documents say that documents, state and manifest are encoded whole | **Right.** The other sections are written whole too, from carried parts |
| 7 | 1 | `state-N.hybstate` is for the writer only and bound by the manifest | **Right** |
| 8 | 1 | `INDEX-STATE.json` is a separate control file | **Right.** It is a pointer of 94 bytes *(measured size)*, written after `MANIFEST` |
| 9 | 1 | The next writer uses the state, not a reader with an open index | **Right** *(code)* |
| 10 | 1 | The engine still walks and hashes the candidate files | **Wrong in part.** So for the folder command. A host that names its changes causes no walk; only the files it names are read ([`apply.zig`](../../../zig/src/core/apply.zig)) |
| 11 | 1 | S8-T55 has the state and the waiting list as open | **Right:** row 14 of its inventory, and the third of its largest open things |
| 12 | 1 | Our answer to pull request 40 estimates at least 3.6 MB a publication at 100,000 files, 72 GB for 20,000 changes; arithmetic, not measured | **Right,** ours was arithmetic on the format page. The size had in fact been measured on 7 December: [3,600,159 bytes](../../measured-baseline.md) |
| 13 | 1 | With the list, 64 units write 3.2 times less and not 7.9 | **Right.** Ours, arithmetic on the reviewer's model |
| 14 | 1, 5 | HYP-2 is one base and one small part; its marks stay | **Right** |
| 15 | 1 | The agenda has bounded updates and exact evidence among the important goals | **Right:** [the agenda](../../../research/agenda.md) |
| 16 | 1 | `main`, S9-T31 and S8-T51 have not moved since 29 December; pull request 42 is open | **Right when written,** by the commits' dates; 42 was not in `main`. S9-T31 has moved since, on the same evening |
| 17 | 2 | What SQLite's pages say of its journal and checkpoints | **Not checkable** here |
| 18 | 2 | What LMDB's page says | **Not checkable** here |
| 19 | 2 | What Twigg and others say | **Not checkable** here |
| 20 | 2 | What Qiao and others say | **Not checkable** here |
| 21 | 3 | 100,000 slots, 128 bytes a row, 32 rows a page, 128 references a directory page | **Right** *(toy)* |
| 22 | 3 | 128 bytes a row is not measured | **Right.** Today it is 36, or 76 and the path ([below](#the-fixed-slots-beside-the-real-records)) |
| 23 | 3 | "Base page-directory size is 12,906,496 bytes" | **Wrong in part.** The number is right; it is the rows' pages (12,800,000) **and** the directory (106,496) |
| 24 | 3 | 20,000 changed rows, one by one or by 16; each arm sees the same trace | **Right,** read in the code |
| 25 | 3 | What the whole, the flat and the page-copy arm charge | **Right,** read in the code |
| 26 | 3 | What the journal and its checkpoint charge, the last one included | **Right,** read in the code |
| 27 | 3 | The bounds: 2,048 rows, 2 MiB, 64 or 512 fragments, emptied before any is passed | **Right.** In batches of 16 the bound of 512 is never met: 2,048 rows come first, at 128 fragments. The 2 MiB never decides |
| 28 | 3 | A separate root of 4 KiB is charged for every publish | **Right.** Page copy pays it beside the tree's own root, so two root pages ([the gate](#the-proposed-gate)) |
| 29 | 3 | The table, twelve rows | **Right:** every cell *(toy)* |
| 30 | 3 | It was run in a JavaScript runtime | **Not checkable** |
| 31 | 3 | The figures repeated in the text (327.680, 276.840, 243.630, 22.909, 19.640, 22.974, 90.178) | **Right** *(toy)* |
| 32 | 3 | A larger bound on fragments: fewer bytes, longer chains, larger checkpoints | **Right** *(toy)* |
| 33 | 3 | The size of a batch changes the result much | **Right:** for uniform changes the journal saves 15.5 % one by one and 45.9 % by 16 *(toy)* |
| 34 | 3 | "Almost three orders of magnitude" better than the whole map | **Wrong in part.** One by one, 782 to 1,418 times. By 16, 105 to 859 times. And the engine's whole list is 3.6 MB, not the 12.8 of the model |
| 35 | 3 | The model has no insertions, page splits, long paths or renames | **Right** |
| 36 | 4 | The replay has removals, upserts, and renames that replace the destination | **Right** |
| 37 | 4 | A rename is two rows in one transaction; parent and next number are checked exactly | **Right** |
| 38 | 4 | "A separate direct-map oracle" checks before, after, after a checkpoint and on old roots | **Wrong in part.** It checks at those points. It is not separate: it is given the same rows by the same helper ([below](#an-oracle-of-our-own)) |
| 39 | 4 | A missing fragment is refused, inside the chain or at its end | **Right.** It is always the middle one that is taken out: 968 refused as a broken chain, 32 as a wrong head |
| 40 | 4 | A damaged fragment with right numbers is not noticed | **Right,** and rightly said |
| 41 | 4 | The nine counts of the result | **Right:** every one *(toy)* |
| 42 | 4 | They are comparisons, not separate trials of faults | **Right.** 4,510 of the 5,510 look at the same ten old roots again and again |
| 43 | 4 | A state published apart from the searchable part can hide a change | **Right** *(reasoning)*. Today's engine excludes it: `MANIFEST` binds the state, and the pointer never outranks it ([manifest](../../manifest-format-v2.md#v22-recovery-state-section-s4-t2)) |
| 44 | 4 | That is no fault seen in the engine | **Right** |
| 45 | 5 | What the reviewer read and did not do | **Not checkable** |
| 46 | R | The page follows S8-T58's finding | **Right** |
| 47 | R | The log saves more on hot batches than on clustered ones | **Right:** 74.5 against 14.3 % *(toy)* |
| 48 | R | "Thursday's HYP-2 design" | **Wrong in part.** The design is S8-T56's, of incremental updates. Two parts, as in HYP-2, or eight is open ([VQ-343](../open-questions.md)) |
| 49 | C | Eight figures and four percentages of the check | **Right,** every one *(toy)* |
| 50 | C | The largest checkpoint grows about fourfold | **Right:** 4.1 and 3.9 times |
| 51 | C | The probe and its oracle share a helper | **Right** |

**Right 38, wrong in part 6, wrong 0, stale 0, not checkable 7.** None of the six touches the page's conclusion.

## The two toys made again

Both were written again in Python from the page's programs: the same 32-bit products, the same order of draws, the same rounding. No JavaScript was run.

- **The byte model:** 12 rows, 96 cells. **All agree to the last digit printed,** and so does the base of 12,906,496 bytes.
- **The replay:** all nine counts agree: 1,000 transactions, 244 renames, 318 deletes, 438 upserts, 15 checkpoints, 5,510 checks, 2,000 checks around a publication, 1,000 refusals, 10 old roots.

**What the first program counts and the page does not print** *(toy)*. MB are decimal. "Again" is the share of page touches that needed no copy of their own, because the same page was touched before in the same round.

| Trace | Batch | Bound | Fragments, MB | Roots, MB | Checkpoints, MB | Again | Saved over page copy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| uniform | 1 | 64 | 81.920 | 81.920 | 113.000 | 1.1 % | 15.5 % |
| uniform | 1 | 512 | 81.920 | 81.920 | 79.790 | 8.0 % | 25.6 % |
| uniform | 16 | 64 | 5.120 | 5.120 | 72.622 | 13.9 % | 45.9 % |
| uniform | 16 | 512 | 5.120 | 5.120 | 61.743 | 25.8 % | 53.0 % |
| hot | 1 | 64 | 81.920 | 81.920 | 52.621 | 48.7 % | 33.9 % |
| hot | 1 | 512 | 81.920 | 81.920 | 16.810 | 84.1 % | 44.9 % |
| hot | 16 | 64 | 5.120 | 5.120 | 12.734 | 84.4 % | 74.5 % |
| hot | 16 | 512 | 5.120 | 5.120 | 10.211 | 86.5 % | 77.3 % |
| cluster | 1 | 64 | 81.920 | 81.920 | 113.275 | 0.9 % | 15.4 % |
| cluster | 1 | 512 | 81.920 | 81.920 | 80.151 | 7.5 % | 25.5 % |
| cluster | 16 | 64 | 5.120 | 5.120 | 9.400 | 1.5 % | 14.3 % |
| cluster | 16 | 512 | 5.120 | 5.120 | 8.393 | 2.7 % | 18.7 % |

**What this says:**

- **One change at a time, the journal's own pages are most of its cost:** 163.8 of 276.8 MB. A row of 128 bytes takes a page for itself and another for the root.
- **For uniform single changes hardly any page is touched twice.** The journal wins there because it leaves out the tree's inner pages at each publish, not because it joins changes.
- **On the hot trace it wins by joining.** That is what the comment then takes away.

### Two arms the page asks for and its program lacks

Request 2 names a whole base with a small journal "as the simpler first baseline", and HYP-2's shape is one base and one part written whole. Neither is in the program. On its own traces *(our toy, 128-byte rows, uniform)*:

| | One by one, MB | By 16, MB | Largest single write, MB |
| --- | ---: | ---: | ---: |
| Whole, each time *(toy)* | 256,081.9 | 16,005.1 | 12.8 |
| One base, one small part written whole, folded by HYP-2's rule | 1,271.1 | 305.9 | 12.8 |
| Journal to 512 fragments, then the whole base | 676.0 | 138.3 | 12.8 |
| Page copy *(toy)* | 327.7 | 153.1 | under 0.1 |
| Journal to 512 fragments, then dirty pages *(toy)* | 243.6 | 72.0 | 6.3 |

**All of them end the trouble that S8-T58 named.** In the reviewer's earlier model 64 units write 34,039 MB for 20,000 uniform changes one by one. Beside that, the simplest shape above adds 3.7 % and the dearest layout saves little more. The journal's gain over page copy, 84 MB here and 147 on the hot trace, is 0.2 to 0.4 % *(arithmetic on two toys)*.

## The comment's check made again

The generator is the comment's (`s ^= s << 13; s ^= s >>> 17; s ^= s << 5`, seed 193421), each draw scaled and not taken by remainder, in the same order. Hot trace, batches of 16 *(toy)*:

| Hot files | Bound | Page copy, MB | Journal, MB | Saved | Largest checkpoint, MB | Agrees |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| side by side | 64 | 90.833 | 22.893 | 74.8 % | 0.721 | to the digit |
| spread | 64 | 152.904 | 67.375 | 55.9 % | 2.974 | to the digit |
| side by side | 512 | 90.833 | 20.386 | 77.6 % | 1.081 | to the digit |
| spread | 512 | 152.904 | 51.368 | 66.4 % | 4.248 | to the digit |

**The generator does not matter; the places do** *(our toy)*. With the page's own generator and the hot files spread, the savings are 55.6 and 66.3 %. The comment is right to doubt that generator, and the doubt changes 0.3 of a point.

**One change at a time, spreading costs the journal more** *(our toy, the page's generator)*: 33.9 % falls to 15.9 at 64 fragments, and 44.9 to 28.5 at 512.

**The spread is an extreme too.** Every hundredth slot means at most one hot file on a page. Files that a person changes often may well share a folder, and the engine sorts by path. Where they fall on a real device nobody here has counted.

## An oracle of our own

The page's oracle gets its rows from the code it is to check. So a fault in a row, or in the helper that applies it, lands in both maps and passes.

Ours reads the generator by itself, turns each step into an operation, and keeps its own 512 places by written rules. It has no rows, no epochs and no helper. A second reading keeps no map at all: it finds what a key holds by going back through the operations.

- **Agreement: all 7,510 maps the toy looks at,** 1,000 before a publication, 1,000 after, 1,000 after a checkpoint if there was one, and 4,510 of old roots.
- **The backward reading agrees** in all 41,472 places asked, among them the state at and right after each of the 15 checkpoints.

**Faults we planted** *(our toy)*:

| Planted | The page's program | Our oracle |
| --- | --- | --- |
| Nothing | passes | 0 wrong maps |
| One removal is lost | **passes** | 965 wrong |
| A renamed file is lost | **passes** | 7,506 wrong |
| A rename leaves the old key too | **passes** | 7,506 wrong |
| The helper skips some removals | **passes** | 7,308 wrong |

So the comment is right that a separate oracle was owed. The page's result stands. Its program shows that the chain of numbers holds, and nothing on what the operations mean.

**What the toy leaves open:**

| Operation | Times | In the toy | In the engine today *(code)* |
| --- | ---: | --- | --- |
| Rename onto a free key | 74 | The file moves | The same |
| **Rename onto an occupied key** | 170 | The file there is lost, uncounted | The same for a host's `move`: the record is replaced |
| **Rename of a missing key** | 89 | **A new file appears under the old key,** counted as an upsert | **Refused** as `move_source_unknown`; nothing is made |
| Removal of a missing key | 89 | Nothing happens; a transaction is written | Nothing happens. If nothing else changed, nothing is published |
| Removal, change, addition | 229, 263, 86 | As one expects | The same |

## The actual sizes

**File lengths and counts only,** from finished runs of the ladder on the test host. No corpus file was opened. The runs differ by the way they were built: **a** a host hands over batches, **b** one command for the whole folder, **c** the folder command at its default limit.

### The 1 GB stage, newest generation

73,773 files read, none waiting; 1,036,061 passages *(measured size)*.

| File | Way a, bytes | For each read file | Way b, bytes |
| --- | ---: | ---: | ---: |
| `documents` | 1,160,510,580 | 15,730.8 | 1,160,506,037 |
| `lexical` | 669,928,759 | 9,081.0 | 669,928,759 |
| `source` | 21,696,694 | 294.1 | 21,696,694 |
| `profile` | 9,158,339 | 124.1 | 9,600,970 |
| `filenames` | 6,241,048 | 84.6 | 5,723,505 |
| `filename-lexical` | 1,112,646 | 15.1 | 1,112,646 |
| **`state`** | **2,656,281** | **36.0** | **2,656,005** |
| `MANIFEST` | 992 | | 1,302 |
| `INDEX-STATE.json` | 94 | | 94 |
| **Together** | **1,871,305,433** | **25,365.7** | **1,871,226,012** |

On the disk the state takes 2,658,304 bytes, and the generation 1,871,323,136 with way a.

### The 100 MB stage

7,288 files read, none waiting; 101,314 passages *(measured size)*.

| File | Way a, bytes | For each read file | Way b, bytes |
| --- | ---: | ---: | ---: |
| `documents` | 115,369,744 | 15,830.1 | 115,368,639 |
| `lexical` | 69,190,034 | 9,493.7 | 69,190,034 |
| `source` | 2,147,666 | 294.7 | 2,147,666 |
| `profile` | 910,870 | 125.0 | 954,591 |
| `filenames` | 615,941 | 84.5 | 564,592 |
| `filename-lexical` | 122,472 | 16.8 | 122,472 |
| **`state`** | **262,633** | **36.0** | **262,545** |
| `MANIFEST` | 991 | | 1,301 |
| `INDEX-STATE.json` | 94 | | 94 |
| **Together** | **188,620,445** | **25,881.0** | **188,611,934** |

### What the sizes say

- **36 bytes a file, exactly.** With way b both states are 36 bytes for each read file and 177 bytes more. So every record is the short one that points into the source file ([form 3](../../state-section-format-v3.md)).
- **S8-T58's 3.6 MB at 100,000 files holds.** By this rule it is 3,600,177 bytes. A state of that size was measured on 7 December: 3,600,159 ([baseline](../../measured-baseline.md), 7.1).
- **The state is 0.14 % of a generation here.** The files of the ladder are large, 13.6 KB of text on average. On the baseline's 100,000 small files it is 2.2 % of 166.9 MB *(arithmetic)*.
- **One changed file writes all of it.** At the 1 GB stage that is a generation of 1.871 GB, and about 2.36 GB with the scratch, at the factor of 1.259 measured for the last batch. The state's part is 2.66 MB *(arithmetic from measured sizes; no change of one file was run there)*.
- **Four other small files grow with the number of files,** and are written whole as well: source, profile and the two of file names. Together they are 518 bytes a file, 38.2 MB at 1 GB, 14 times the state.

**The file names are the ones to look at.** They cost 99.7 bytes a file: about 10 MB for each change at 100,000 files *(arithmetic)*, against 3.6 for the state. The drawn segments have documents, lexical, source and profile files of their own ([small writes](../design/small-writes.md#on-disk)). The names are not in that list, and [G1](../tasks/G1-several-segments-read.md) has them as still to be designed.

### Files left out, and nothing changed

**Way c** left 33,397 files out at its limit and read 40,376. Its state has 1,453,713 bytes, again 36 a file. Its `MANIFEST` has **4,791,470 bytes instead of 1,302:** 143 for each name left out *(arithmetic)*. Those names stand in `MANIFEST` only. Files that a host has announced and not yet delivered stand there **and** in the state. [The store](../design/store.md#3-the-waiting-list-once) wants the latter out of `MANIFEST` and leaves the former in; it says that nobody has counted them. This is one count, on a made corpus.

**A second call with nothing changed** published nothing and wrote 40,960 bytes, in 2.06 s *(the stage's record, way b)*. It read the folder again to find that out.

**Not in these runs:** a single edit, a rename, a removal, an import, changed rights, unreadable files. No index of them is on the disk with a record beside it, so no size is given.

## The fixed slots beside the real records

Read in [`incremental_state.zig`](../../../zig/src/core/incremental_state.zig), [`state_section.zig`](../../../zig/src/core/state_section.zig) and `apply.zig`.

**What a record holds today.** The short one, 36 bytes: root, flags, time of change, number of passages, chunker, number of labels, **the number of the file's record in the source section**, length of an earlier path. The path, the size and the SHA-256 are not in it. They are read through that number. The long one, for waiting files and files whose text is not kept: 76 bytes with size and SHA-256, and the path in a text area at the end.

| The model | The engine's fact *(code)* | What follows |
| --- | --- | --- |
| **One row, 128 bytes, always** | 36 bytes, or 76 and the path. A path may have 4,096 bytes | A row that stands alone needs path and hash. 128 bytes is then a fair guess, and about four times today's |
| **A row has its slot for good** | Records stand in path order, without gaps | A new file between two old ones moves all that follow. So does a removal. A rename is both |
| **A row's bytes change only with its file** | **The short record holds a number that counts the files before it.** It must rise from record to record, and a reader checks that | **One added file changes the record of every later file,** half of the list on average *(arithmetic)*. Pages would be copied for nothing. No layout of pages helps while the number is a place |
| **A row stands alone** | The state can be read only with the documents and source files of its own generation | It cannot be cut off from them, nor kept while they change, unless it holds path, size and hash itself |
| **Changing a file changes its row** | With the same path, size and hash change in the *source* section. The state's own record changes only in time and number of passages | "Bytes of state" for one edit are spread over two files. A comparison must count both |
| **Rows are all there is** | Before them: a table of shared words, and the roots. After them: a list of labels, then the texts | A new label shifts what follows. An earlier path is kept as text at the end |
| **A page is checked by itself** | One checksum over the whole section, bound by `MANIFEST` | Pages need their own checksums, or a tree of them |
| **Only writing counts** | Every update reads and decodes the whole state and makes tables over all files | **Smaller writes leave the reading as it is:** the first of S8-T55's largest open things |
| **A root of 4 KiB for each publish** | `MANIFEST`, about 1 KB, and a pointer of 94 bytes | About right, and there is room in it |
| **All files are read files** | The phone's shape has 80,000 waiting and 1,700 read | There the list of read files is 61 KB *(arithmetic)*. The waiting list is the cost, as [the store](../design/store.md) says |

**Could records stand in fixed pages at all?** The short ones have a fixed length, so 113 would fit on a page. But only if a file kept its number when others come and go. Today it does not. **So a lasting number for each file, or records that hold their own path and hash, must be settled before any layout is compared** *(reasoning)*. No layout is chosen here.

## The proposed gate

"Add the journal only if it saves at least 20 % of total writer-state bytes over page copy, on a representative small-edit trace."

**One detail decides it.** The model charges page copy a page for the tree's root **and** a page for the publication's root. The engine writes a `MANIFEST` of about 1 KB at every publish anyway. The model's tree has 25 inner pages, whose references take 800 bytes. They would fit in *(arithmetic)*. With that one page less for page copy, and for a checkpoint too *(our toy)*:

| Trace | Batch | Saved, as the page counts, at 64 / 512 | Saved, with one root, at 64 / 512 |
| --- | ---: | ---: | ---: |
| uniform | 1 | 15.5 / 25.6 % | **−12.1 / 0.9 %** |
| uniform | 16 | 45.9 / 53.0 % | 44.1 / 51.4 % |
| hot, side by side | 1 | 33.9 / 44.9 % | 12.4 / 26.6 % |
| hot, side by side | 16 | 74.5 / 77.3 % | 73.1 / 76.0 % |
| hot, spread | 1 | 15.9 / 28.5 % | **−11.6 / 4.7 %** |
| hot, spread | 16 | 55.6 / 66.3 % | 54.1 / 65.1 % |
| cluster | 1 | 15.4 / 25.5 % | **−12.2 / 0.8 %** |
| cluster | 16 | 14.3 / 18.7 % | **−9.9 / −4.5 %** |

- **For one change at a time the journal then loses, or hardly wins,** but for the hot trace. For batches of spread changes it wins either way.
- **So the gate needs three things fixed before a run:** where the root lives, the size of a batch, and where the changed files lie. The page asks for the last two.
- **A share of the state's bytes says little by itself.** 20 % of the state may be a quarter of a per cent of what an update writes.

This speaks for the page's own preference: plain page copy first, and a journal only if it earns its place.

## The five requests beside the rules

| | Request | There already? | Whose it is |
| --- | --- | --- | --- |
| 1 | Actual sizes at 100 MB and 1 GB | **Answered** [above](#the-actual-sizes) for files read and left out, nothing changed | Ours |
| 1 | Sizes for an edit, rename, removal, re-add, import, changed rights, unreadable files | **New as a list.** HYP-2's step 2a asks for real sizes only | The design's: it needs runs |
| 1 | Exact keys, stable ids, long records, clashes of keys | Inventory rows 3, 8 and 9. **New:** what a long path does to a page | The design's |
| 2 | HYP-2 untouched | **Agrees** with S8-T58's answer. After a first run no mark moves | A rule of the track |
| 2 | The arms: whole, journal, pages or a tree, today's writer | Point 3 of S8-T58's eight asks for a small part of the list's own. **New:** the arms by name | The design's; a counted run needs marks first |
| 2 | SQLite as a plain baseline | **New for the state.** HYP-2 has FTS5 as a baseline for text | The design's. Nothing to install ([below](#sqlite-as-a-baseline)) |
| 2 | No outside runtime that must be there | **Agrees:** INV-06, and gate 14 in S8-T55's answer | A rule |
| 3 | One commit record that binds state and searchable part | **Stands today** for whole generations: `MANIFEST` (rows 11 and 12). **New:** links and lengths of a chain, and what is refused | The design's. A form on disk is **the maintainer's** (VD-08, VQ-28) |
| 3 | Older readers, stale writers, synced folders, erasing | Rows 10, 16, 19 and 20 | Open; erasing is **the maintainer's** ([VQ-08](../open-questions.md), VD-92) |
| 3 | A cap on scratch and kept bytes, and what happens when a fold cannot end | Rows 16 and 17; point 5 of S8-T58's eight | The design's. A new refusal is a word of the contract, so **the maintainer's** |
| 4 | Compare with a fresh index after **every** change; an oracle of its own | Asks more than HYP-2, as gate 12 did. **New from the comment:** the oracle shares no helper | The design's own gate, not a change of HYP-2 |
| 4 | A crash before and after each write and publication; mixed parts refused | HYP-2's crash oracle; row 12 | The design's |
| 4 | Nothing changed, nothing published | **Stands today:** [CAP-28](../../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md) | – |
| 4 | Rename onto an occupied path; rights given and taken under an old handle | Gate 4 names renames, held nowhere. **New:** the occupied path | The design's |
| 4 | Times: random lookups, recovery, start, search beside writes | Points 5 and 8 of S8-T58's eight, in part | The design's |
| 5 | The gate of 20 %, for a **new, separate** trial | **New,** and rightly kept apart from HYP-2 | The track's: [a page of its own](../research-track/README.md#how-a-hypothesis-is-registered) with marks fixed before the run |

**No request breaks a rule here.** Nothing on the page asks for a run now.

### SQLite as a baseline

Python's standard library on the test host has SQLite 3.51.0, and the system has the command too. Nothing need be installed.

| It could show | It could not show |
| --- | --- |
| Bytes that a table of 100,000 real-sized rows writes in WAL mode for each change, checkpoints included | What our own page copy would write; its pages, keys and fill are its own |
| How far a plain, proven store already gets, as a bar to beat | One commit for the state **and** the searchable files: its commit covers its own file |
| Whether rows survive a killed process | Survival of a power cut, or anything on a phone. The same strength of sync must be set on both sides, or the comparison is void |

## What goes to the maintainer

**Nothing new.** VQ-399 is not used. What the page touches that is his is asked already: a form on disk (VD-08, VQ-28), two parts or eight (VQ-343), the waiting list ([VD-51](../decisions.md), VD-62), the strength of a sync (VQ-342), erasing (VQ-08).

## What the incremental design should take from the page and the comment

Offered to it, and binding it in nothing:

1. State and searchable part are published by one record, and the state is never trusted by itself. *(The reviewer's; so it is today.)*
2. Before any layout is compared, a file gets a number that lasts, or its record holds its own path and hash; today's record holds a place that moves with every added file. *(Ours.)*
3. The list of read files is one of five small files that grow with the number of files, and the file names, at 100 bytes a file against 36, need the same care. *(Ours.)*
4. The simplest shape comes first, one base and one small part for the list as for the text, since in the toys it already brings the list to about 4 % of what 64 units write. *(Ours, on the reviewer's traces.)*
5. Page copy is tried before a journal, and a journal must earn its recovery. *(The reviewer's.)*
6. A gate names the place of the root, the size of a batch and the place of the changed files, and is held against all bytes an update writes and not the state's alone. *(Both.)*
7. A load with files that change often is run twice, with those files side by side and spread out. *(The reviewer's comment.)*
8. The oracle is given operations and not rows, shares no helper with the engine's model, and must be seen to catch planted faults. *(Both.)*
9. A rename onto an occupied path, a rename of a missing file and a file added between two others are written out as rules before the first test. *(Both.)*
10. Fewer bytes written do not shorten the reading: an update still reads and decodes the whole list, and names left out make `MANIFEST` grow by 143 bytes each. *(Ours; the page warns of the first.)*

## What this agreement is worth

The toys were copied from the page and the comment. That every figure agrees shows that they were copied rightly and that the page prints what its programs give. It does not show that an engine would write so. The page, the comment and this answer are all written by models.

**Not checked.** The four outside sources. The pull request's description was not before the author; the orchestrator added it and the comment whole, above, and held the answer against them. The times and answers of the ladder's runs: only sizes and counts were read.

**Least certain.**

- **That the tree's root can live in `MANIFEST`.** It fits by size. A design may have reasons to keep them apart.
- **That the ladder's bytes a file hold elsewhere.** The 36 of the state is a rule of the form. The profile's, the names' and the source's depend on the files, and these were made by a program.
- **The share of 0.2 to 0.4 %.** It sets one toy beside another, with different rows. Only its order of size means anything.
