# Pull request 45 answered: safe admission, and folds counted in bytes

**Status: Proposed; nothing here is adopted, registered, designed or decided.** Written 31 December 2026 for [S8-T79](../../tasks/S8-T79.md) by Claude Opus 5.6. It answers the reviewer's page [safe admission and byte-aware folds](../research-track/independent/2026-12-31-incremental-admission-byte-budgets.md), which is not edited. "The design" is [incremental updates](../design/incremental-updates.md), itself Proposed.

*(code)* was read in the engine's source. *(measured)* was taken by a run whose record is named. *(arithmetic)* is a plain sum. *(model)* is a program on invented numbers. *(reasoning)* is none of these. *(the page)* is the reviewer's. **No index was built, no engine was asked and no web page was opened.**

A **fold** is the large rewrite that makes one part of two. The **base** is the large part.

## In short

**The page is right in its main points, and the design is weaker in four places than it reads.**

1. **A fold that does not fit.** The design says when a fold comes and not what happens when it cannot be made. If it is part of the update, a disk too full for the fold would stop every later update too, though a small one would still fit *(reasoning)*. One question goes to the maintainer.
2. **A limit in files is blind to size.** The port gives all nine rows of the page's table to the last digit, and our own oracle agrees. A low limit in bytes is no cure. For one file of 10 MiB that changes again and again it writes **more than today's engine** *(model)*.
3. **"No answer is ever given from it"** ([VQ-402](../open-questions.md#questions-of-the-design)) is too strong. A byte changed in place after the open's check is not seen until a next check. That is so today, and our pages say so and forbid hosts to do it.
4. **Word lists are compared with nothing.** The design says this itself. Its first step's test would see a lost entry only if a question asks for that word.

**Where the page is off:** the rule "a fold at twice the limit" is an option of a question, recommended and not decided; the free disk stands in our pages as about 390 GB and not 393; and the 522.72 GB adds scratch that today's writer was measured not to add to the peak.

**No case was found where today's engine loses a change.** Point 3 is a known limit, stated for hosts in [the life of a generation](../../generation-lifecycle.md#files-under-a-mapping-s6-t35).

## The description, whole

> Independent review of 45636547. Proceed with reversible two-part query prototype, not a format or 100 GB run yet. High: (1) require hard disk/memory admission before any forced fold, including pinned roots and scratch; (2) size-skew probe shows count thresholds allow large rewrites and low byte targets cause fold storms; (3) define verified reuse/trusted immutable storage, rather than claiming earlier checksum guarantees future reads; (4) independently verify postings, counts and rights, not just file identity. Medium: define rename/cutter/import and unretained-source semantics. Reproducible invented-data 10,000-update workloads, conditional disk arithmetic, VQ-399–403 recommendations and primary references. Request independent reproduction and variable-size/admission design. Docs only, no format/gate/runtime change.

## The statements, one by one

**D** is the description, **P** the page. Demands are no statements of fact; they come [later](#the-proposals-beside-the-rules).

| # | Statement | |
| --- | --- | --- |
| D1 | It reviews 45636547 | **Right**. That is S8-T56's merge |
| D2 | Documents only; no format, gate or runtime change | **Right**. One page, and four lines in that folder's README |
| D3 | Limits in files allow large rewrites; low targets in bytes cause many folds | **Right** *(model)*, where large files change often. Under even changes the low target folds as often as the limit in files, 26 times |
| D4 | The design checks "just file identity" | **Wrong in part**. V5, V7 and V8 also compare hash, status, number and ids of passages, section, way of cutting and labels. Word lists and counts of words they do not compare |
| D5 | The workloads can be made again | **Right**. [The port](#the-port) |
| D6 | Its references are primary ones | **Not checkable here** |
| P1 | The baseline is S8-T56's merge | **Right**. The whole hash agrees |
| P2 | No engine was run and no held-out case read | **Not checkable here** |
| P3 | The design has all seven sections, places inside a part, whole files marked dead, V1 to V8, several orders of equal scores, counts over what the asker sees, and a separate oracle fed with operations | **Right**. Each has its heading there |
| P4 | 13.8 MB is a model and no measurement | **Right**. The design marks it so |
| P5 | The design says that at twice the limit the update must fold by itself | **Wrong in part**. The words stand in [VQ-401](../open-questions.md#questions-of-the-design), option (b): recommended, and open. The design's page has no such rule. It gives only the cost of folding at twice the limit |
| P6 | The design says that a fold's memory has no fixed limit | **Right**. "The fold, and what bounds it" |
| P7 | A host that never calls a fold is a problem | **Right**. VQ-401 (c) and [G3](../tasks/G3-merging-segments.md) say it |
| P8 | At 1 GB the old index is 1.871 GB and a fold writes 2.356 GB, scratch and all | **Right**. 1,871,305,433 bytes *(measured)*. The 2,355.9 MB are what [batch 8](../../../benchmarks/ladder/1gb/README.md) wrote *(measured)*; for a fold they are the design's *(model)* |
| P9 | Bytes written are not the room taken on the disk | **Right** |
| P10 | 100 + 2 × 187.13 = 474.26 GB | **Right** *(arithmetic)*, on the assumptions it names. [More on it](#the-sum-for-100-gb) |
| P11 | About 393 GB were reported free on the laptop | **Wrong in part**. Our pages say [about 390](2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md#what-stops-it-first). 393 was found nowhere |
| P12 | Scratch is about 48.46 GB, and with it the sum is 522.72 | **Right** *(arithmetic)*. The page says that this is no measured peak. Where it was measured, scratch did not add to it |
| P13 | Under these assumptions a rewrite of the whole base does not fit | **Right**, with 390 as with 393 |
| P14 | The limit counts files of one average size, and the design says so | **Right**. "What it assumes", and "least certain" |
| P15 | The probe's inputs come from the design: 73,773 files, 1.5, 0.7234, 2,355.9 MB, 384 files, 15.27 MB | **Right**. Made again from the model's program. It leaves out the list of dead files and `MANIFEST`, some kilobytes |
| P16 | The probe does what the text says: 1 % of files at 50 times the mean, the total unchanged, 90 % hot draws, a repeat replaces, the last fold is charged | **Right**. By reading |
| P17 | The table's nine rows | **Right**. To the last digit |
| P18 | The low target causes "hundreds of full folds" | **Right**, and too mild: 1,123 |
| P19 | The wide target is bad under even changes | **Right** *(model)*. 60.82 against 13.88 MB |
| P20 | The one large file proves that live bytes and all changed bytes must be told apart | **Right** *(arithmetic)*, though no row of the probe tries it. A counter of all changed bytes would fold at each eighth change: 1,250 folds, 296 MB a change and not 2.22 |
| P21 | A limit is overshot by one file at most | **Right** for targets in bytes and one file at a time. With 50 at once a target of 15.27 MB was passed by 8.45 MB *(model)* |
| P22 | The square-root rule balances rewriting the small part against the fold | **Right** *(arithmetic)* |
| P23 | What RocksDB's page says | **Not checkable here** |
| P24 | What Lucene's page says | **Not checkable here** |
| P25 | VQ-402 (b) says that a damaged base is found at the next open, and that no answer is ever given from it | **Right**. Those are its words |
| P26 | Step 5 would keep the base that a handle has checked | **Right** |
| P27 | Neither name, length and head nor an earlier checksum shows that bytes are unchanged now | **Right**. Our page has it: "An answer is no check of the index" |
| P28 | A byte changed in place after the check could be used by the next update and by a handle that goes on | **Right**. [Today's state](#point-3-what-is-checked-and-when) |
| P29 | VQ-342 and erasing stay open | **Right** |
| P30 | The design says that no check at publication compares word lists with passages | **Right**. Under "What an id does not cover" |
| P31 | `terms` and `postings` in a report are open, the quick ways out are listed, a root's labels in `MANIFEST` are proposed | **Right** |
| P32 | A lost entry of a word list passes V1 to V8 | **Right** *(reasoning)* |
| P33 | A reader that lists live files and ids misses it too | **Right**. The design's reader lists path, hash, labels, sections and ids |
| P34 | "The existing all-query oracle" | **Wrong in part**. It is proposed for step 1. None exists. That a sample of questions proves nothing about every entry is right |
| P35 | A `move` keeps the old cut, and scores and headings may differ from a fresh index's | **Right**. The design has three measured figures |
| P36 | Moving the waiting names and a root's labels touches privacy and retention | **Right** for labels: VQ-400 says so. For the names the design asks only that each answer about them stays the same |
| P37 | Step 1 changes no form on disk | **Right** |
| P38 | The page authorizes nothing | **Right** |

**44 statements: right 36, wrong in part 4, wrong 0, stale 0, not checkable here 4.**

### The sum for 100 GB

*(arithmetic)* on 1.8713 bytes of index for a byte of text *(measured, 1 GB)*:

| | GB |
| --- | ---: |
| Text, an old and a new index *(the page)* | 474.26 |
| The same with an older generation kept too, as `keep_generations: 2` has it today | 661.39 |
| About free on that laptop *(27 December)* | 390 |

- **It is no fault of the fold.** Every update today needs the same room. Our [forecast of 27 December](2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md#the-table) had 460 GB at the peak, and about 640 with the plan's reserve.
- **The page is kind in one place.** On the ladder two older generations lay beside the new one: 5.12 GB at the peak for an index of 1.87 *(measured)*. Two parts help here, since kept generations share the base until a fold.
- **It is harsh in another.** An update's highest use of a small disk was the generation it writes, 97.5 MB, with 136.7 MB written ([S6-T39](../../tasks/S6-T39.md), *measured*). So scratch counts in what is written, and did not add to the peak.
- 100 GB is not planned. The ladder goes to 10 GB and stops, by the maintainer's word.

## The probe

The reviewer's program is JavaScript. **It was not run.** Three programs in Python stand in its place. All figures are *(model)*: bytes on invented numbers, no time, no memory, no peak on a disk.

### The port

The same generator with 32-bit wrap-around, seed 193421, constants, order of draws and order of sums. **All 21 rows were made. The nine on the page agree to the last digit.** Four of the others say something the table does not:

| Load | Rule | MB a change | Largest small part, MB | Folds |
| --- | --- | ---: | ---: | ---: |
| Even | Target 2× | 18.77 | 32.23 | 14 |
| Even | Target 32× | 188.45 | 379.47 | 1 |
| Large ones hot | Target 2× | 148.44 | 31.97 | 559 |
| Large ones hot | Target 32× | 268.07 | 489.95 | 31 |

So for the hot load the best target lies between 4× and 16×, and for the even load at 1×. **No single number serves both.** "1×" is 15.27 MB of small part, 384 files of the mean size.

### Our own oracle

Written from the page's words. It shares no code with the port, uses another generator, and sums another way: a file first touched at place *j* of a cycle of *n* updates is written *n − j + 1* times. Ten seeds, 7901 to 7910.

| Load | Rule | The page | Oracle, mean | Oracle, lowest to highest |
| --- | --- | ---: | ---: | ---: |
| Even | 384 files | 13.88 | 14.03 | 13.24 to 14.87 |
| Even | 1× | 13.89 | 13.55 | 12.79 to 14.09 |
| Even | 8× | 60.82 | 59.23 | 56.71 to 61.64 |
| Large ones hot | 384 files | 370.33 | 370.47 | 366.76 to 375.07 |
| Large ones hot | 1× | 273.34 | 272.98 | 270.98 to 274.75 |
| Large ones hot | 4× | 99.11 | 99.04 | 98.54 to 99.44 |
| Large ones hot | 8× | 96.16 | 96.22 | 96.00 to 96.54 |
| Large ones hot | 16× | 142.16 | 142.34 | 141.64 to 143.24 |
| One large file | every rule | 2.22 | 2.22 | 2.22 |

Every mean of the page lies inside. So does every number of folds, and every largest small part but one: 124.12 MB, where the oracle's highest was 124.01. **The finding does not hang on the page's seed.**

### Loads the probe leaves out

Seeds from 8101, five for loads with chance in them (three for 50 at once). In each cell: MB a change, then folds. The fold's price follows the live files.

- **384 files** counts files changed, added *or removed*, as the design's model does.
- **First of both** folds at 384 files or at 8×, whichever comes first.
- **By what was paid** folds when the rewriting of the small part has cost as much as a fold. **This column is beyond what was asked.** The rule is the reviewer's idea of balance, and HYP-2 has named it as its [step 2d](../research-track/hyp-2-a-small-delta.md#2d-folding-by-what-has-been-paid). This is not that step, on other sizes and without its marks, and it judges nothing there.

| Load | 384 files | 1× | 8× | First of both | By what was paid |
| --- | ---: | ---: | ---: | ---: | ---: |
| *The page's even load* | 13.99; 26 | 13.58; 25–28 | 59.22; 4 | 13.99; 26 | 13.72; 29–31 |
| *The page's hot load* | 369.35; 21 | 272.96; 1,119–1,127 | 96.18; 139–140 | 96.18; 139–140 | 91.79; 193–194 |
| 10,000 files removed | 5.88; 27 | **0.20; 1** | **0.20; 1** | 5.88; 27 | **0.20; 1** |
| 10,000 files added | 14.47; 27 | 14.47; 27 | 58.56; 4 | 14.47; 27 | 14.40; 29 |
| From 7,377 files to 73,773, the limit growing along | 9.92; 263 | 11.04; 173 | 60.87; 22 | 9.92; 263 | 9.86; 293 |
| The same, the limit left at 121 files | 13.16; 549 | as above | as above | 13.16; 549 | as above |
| Change, remove, add in turn | 11.43; 26–27 | 11.61; 16–18 | 58.51; 2–3 | 11.43; 26–27 | 11.12; 23–24 |
| 2,000 updates of 50 files | 303.5; 250 | 288.2; 233–241 | 101.0; 32–33 | 303.5; 250 | 96.9; 41 |
| The same, limit 2,716 files | 98.7; 36 | as above | as above | 99.0; 36–37 | as above |
| Heavy tail, even | 13.66; 26 | 13.03; 22–27 | 58.53; 3–4 | 13.66; 26 | 12.96; 27–30 |
| Heavy tail, 90 % on the largest 1 % | 331.7; 21 | 195.8; 785–813 | 90.3; 116–130 | 90.3; 116–130 | 85.4; 176–185 |
| One file of 10 MiB, again and again | 30.99; 1 | **2,386.7; 10,000** | 30.99; 1 | 30.99; 1 | 61.38; 130 |

The heavy tail is a Pareto law (1.1) with the same total, cut at 10 MiB of text, today's default limit for one file *(code, `default_max_file_bytes`)*. Such a file costs 30.8 MB in the small part. The largest 1 % hold 42 % of all.

**What each rule does:**

| Rule | Good at | Fails at |
| --- | --- | --- |
| **384 files** | Even loads of any size law; growth, if the limit grows with the library | Large files that change often: a small part of 716 MB, 732 in the heavy tail. 50 at once, unless the limit is √(2·N·50) = 2,716, as the design's rule has it |
| **Low target in bytes** | Keeping the ordinary rewrite small | **It can be worse than today.** A file above the target makes a fold at every change of it: 2,386.7 MB against 2,355.9. About 5.2 MB of text is enough |
| **High target in bytes** | Large files, batches | Even loads: over four times dearer |
| **First of both,** count and high target | Even loads and large files that change often: near the better of the two on each | It takes the count's fault with batches, where that limit is meant for single changes: 303.5 against 101.0 |
| **Any rule on the small part alone** | Nothing further | **Removals.** They add nothing to the small part, so no fold ever comes. After 10,000 of them about a seventh of the base is dead and still on the disk |

**The last row finds a gap in the design.** Its page speaks of "files in the small part"; its model counts a removal towards the fold. The two differ exactly here, and what differs is when removed text leaves the disk.

**What these figures cannot say.** They hold one part's price a file as fixed. They know no time, memory, readers or peak room, and no engine. The best number in a column is no recommendation for a rule.

## The points beside the design

| Point | Of the design | |
| --- | --- | --- |
| **1.** A fold that must fit | **Not said.** The closing table leaves a limit in bytes "open"; that a fold may not fit is said nowhere | [Below](#point-1-what-a-hard-limit-would-need) |
| **2.** Folds by bytes | **Said, but weaker.** "Large files that change often make it dearer", with no figure and no other rule | [The probe](#the-probe) |
| **3.** Checked is not the same as unchanged | **Said, but weaker** under "What gets weaker". **Contradicted** by one sentence of VQ-402 | [Below](#point-3-what-is-checked-and-when) |
| **4.** Word lists, counts, rights | Lists: **said but weaker**, named as unchecked, with no check proposed. Counts and rights: **already said** | [Below](#point-4-what-step-1s-oracle-would-catch) |
| **5.** A move between kinds | **Already said**, with figures and VQ-403. **Not said:** a move to a kind that is not indexed, and one that brings vectors | [Below](#point-5-a-move-between-kinds) |

### Point 1: what a hard limit would need

**What today's engine does when a publish does not fit:**

| | |
| --- | --- |
| Is the free room asked before? | **No** *(code: no such call in the engine)*. Our page leaves it to the host: it "checks the free space of the index folder before a large write" |
| What happens | The write ends with `NoSpaceLeft`. Nothing is published, the last generation is whole, no temporary name stays |
| Was it tried? | **Yes.** A small disk was really filled in [S6-T39](../../tasks/S6-T39.md) *(measured)*, and a test holds it |
| What the host is told | `SS_ERR_INTERNAL: NoSpaceLeft`, the code for "anything not covered above". The word is exact, the code is not |
| Memory | No limit is stated or asked for. A refused request gives `SS_ERR_OUT_OF_MEMORY`; a system that ends the process gives nothing |
| One edge | `INDEX-STATE.json` is written after `MANIFEST`. If the disk fills just there, the call says "failed" and the change **is** published *(code, not tried)*. Nothing is lost |

So "keep the last valid manifest" holds today. **What the design would have to add:**

1. **The change first, the fold after,** each its own publish. Else a fold that fails takes the change with it. And it fails again at the next update, and at each one after.
2. **A look before the fold:** the live bytes for the new base, beside the old one that stays, with a reserve. Such a look can be wrong a moment later, so the clean refusal stays the guard.
3. **A stated memory for a fold,** which needs a measurement first. None exists.
4. **A fold left owed,** counted and told: bytes in the small part, dead bytes in the base, since when.
5. **A last limit,** where the small part itself may grow no further. What an update does there is [the maintainer's](#for-the-maintainer).
6. **The cleanup by a list of what this write made.** Today a failed publish removes files by the names in the new `MANIFEST` *(code, `publishDecoded`)*. That is right while every file is new. With a shared base **a full disk would delete the base** ([F-106](../failure-register.md#inside-one-engine-added-by-the-design)). Rules 4 and 8 of [the store](../design/store.md#2a-which-generations-stay-once-files-are-shared) cure it. The design names the nine rules for pruning only, and its step 3 plants a kill at each step and no full disk.

**On the page's own remedy:** to refuse the update when a fold does not fit is safe, but it refuses more than it must. The small update may still fit.

### Point 3: what is checked, and when

*(code: `snapshot_open.loadEngine`, `apply.openPrevious`, `mapSection`)*

| When | What is summed whole | Until when it is trusted |
| --- | --- | --- |
| **An open** | `documents` and `lexical`. The name files, `source` and `profile` are only opened then, and checked when first read. `state` is never read by an open | Until the handle closes. The files are mapped, not copied |
| **An update** | `documents`, `lexical`, `source`, `state` of the last generation | Until the new one is built, from the same mapping |

**Is the page's case closed today? No.** It is known. [The life of a generation](../../generation-lifecycle.md#files-under-a-mapping-s6-t35) forbids a host to let anything rewrite or sync an index's files while a handle is open or a write runs. It says what is known if it happens: on macOS the same answers went on *(measured, with the pages in memory)*; on Linux and Android changed bytes may be read, "which are not checked again after the open".

**What is closed today** is the longer way: the next update sums everything again and refuses. The design gives this up on purpose:

| | Today | With VQ-402 (b) | With step 5 too |
| --- | --- | --- | --- |
| The base is summed again | At each update and each open | At each open and each fold | At a fold, or a fresh open |
| So damage may go unseen for | One update | Until a host opens anew | Hundreds of updates in one long process |

**One way in that neither page names** *(reasoning, on code read)*. A rename without its text, or a new label on a file of the base, carries passages from the base into the small part. Under (b) those bytes were not summed. The writer makes the new ids from the text it finds, so V7 agrees with itself, and the small part gets a **new, valid checksum over damaged text**. No later open sees it. *What would close it:* before a passage is carried, make its **old** id from its old path, lines and text, and compare it with the id in the record. That covers path, lines and text; section and labels are not in an id.

**The sentence in VQ-402** would be true as: "No *fresh open* answers from it."

### Point 4: what step 1's oracle would catch

As designed, step 1 compares answers over two parts with a fresh index's, for any split and any dead files, with ten planted faults on stored numbers. **It has no writer of parts,** so a fault of the writer can only be planted by hand.

| The page's fault | Caught by step 1 as designed? |
| --- | --- |
| A lost entry of a word list | **Only if a question asks for that word.** Then count and score differ. The separate reader does not see it |
| An entry too many | The same |
| A wrong place in the text | **Only by a question that uses places,** a phrase in `find`. Scores do not change |
| A wrong count of a word in a passage | Only if that word is asked: the score's bits differ |
| A word left from a dead version | **Yes.** "A word that lives in dead files only" is a case, and faults 2, 3, 9 and 10 are planted |
| A root's label changed, with old and new readers | **No.** Nothing changes in step 1. Its rights are tried for every set of labels; the change itself is case 5 and 6 of step 3 |
| The last visible file with a word | **The state, yes; the change, no.** That is case 5, in step 3 |
| Counts and bits of scores against a fresh index | **Yes.** It is the rule itself |

**What would close the first four:** walk both dictionaries and compare, for each word, every live entry with a fresh index's: file, passage, count, places. In a test that costs one pass and leaves nothing to luck. Whether a writer does it at each publish is another matter: over the small part it follows the changes, and the model counts no line for it.

### Point 5: a move between kinds

The design states the difference, its three figures and three options. The page's order is near VQ-403 (b): cut anew where the exact text is kept.

- **It has support the page does not name.** A move that the engine finds *by itself* already cuts anew when the way of cutting differs. Only a host's explicit `move` keeps the old cut ([the contract's rules](../../folder-knowledge-implementation.md)).
- **"Never silently" is met on paper only.** `list_files` names the old way of cutting afterwards, as VQ-403 says; the report of the update counts the move and not that its cut is old.
- **Four of its test cases are new to the design:** a move to a kind that is not indexed, the way back, an occupied name together with another kind, and a file with vectors.

## The recommendations on the five questions

The questions are the maintainer's. **This decides none.**

| | The design's advice | The page's | Beside it |
| --- | --- | --- | --- |
| [VQ-399](../open-questions.md#questions-of-the-design), the shape | (b): two parts, the form open for more | Two parts, as a prototype and not yet as the shape for good | **Narrower** |
| VQ-400, the form | (a): one step, if the first step passes | One step, after the prototype and after trials of going over and of coming back from a copy. Waiting names and labels not in the same step unless tried | **Narrower.** Both wait for step 1 |
| VQ-401, who folds | (b): the host; the update itself at twice the limit | The host; by itself only if the room is there; else a refusal | **Wider, and contrary in one point:** reaching a number of files alone never forces a fold |
| VQ-402, what is left unread | (b): name, length, head | (c): the same, and a full check when asked; the quick way only on storage nobody else writes | **Wider** |
| VQ-403, a move | (b): cut anew where the text is kept, else as today | Cut anew; else refuse, or say openly that the old cut stays | **Wider:** (b) with a part of (c) |

## The proposals beside the rules

| Proposal | Whose |
| --- | --- |
| Step 1 first, in memory, with no form on disk | **The design's** own first step. It needs no decision |
| A look at the room before a fold; a fold left owed; a list of peaks | **The design's** to draw. A word in a report, and what is refused, are **the maintainer's** |
| Trying three rules for a fold | **The design's** step 3, or HYP-2's 2d. To count, a trial is registered first; its words are the maintainer's |
| HYP-2 unchanged; gates fixed before a run | **Agreed.** It is the track's rule |
| A middle part or bounded units only when a limit fails | **Agreed.** The design's steps 6 and 7 |
| Units before 100 GB because a fold does not fit there | **Not now.** 100 GB is not planned; the size of a benchmark is the maintainer's |
| 100 MB and 1 GB, then 10 GB behind gates | The gates and the 10 GB stage are **the maintainer's** ([VQ-395](../open-questions.md#questions-of-the-design)) |
| Planted damage, a cut file, a stale `MANIFEST` | **The design's** steps 3 and 5. A power cut stays with VQ-342 |
| What a reader that was allowed may still see after a right is taken back | Today: a handle goes on with its generation. The design keeps that. A change of it would be **the maintainer's** |

**The handoff** asks an agent to repeat the probe, to add loads and to make a proposal for admission beside old readers. The first two are done above. The third is offered below and files nothing.

## Offered to the design's steps

| Step | Point |
| --- | --- |
| **1** | Compare every word's live entries in both parts with a fresh index's, and plant the page's first four faults |
| **2** | Name rules 4 and 8 of the store, the cleanup of a failed publish, among what must be there before a file is shared |
| **3** | Publish the change first and fold after, as two publishes |
| **3** | Say what the limit counts. Removals must bring a fold nearer, or removed text stays without end |
| **3** | Count live bytes beside files. Neither a limit in files nor a low one in bytes stands alone |
| **3** | Before a carried passage is written, make its old id again from its text |
| **3** | A full disk at each step, beside the kill at each step |
| **3** | Count the reading back at V5, V7 and V8 in the bytes read |
| **5** | Say how long a base may go without a sum, and give a host the call that asks for one |

## For the maintainer

**One question,** asked nowhere yet. VQ-401 asks who starts a fold and when, and not what happens if it cannot be made. Its full text stands in [the task's Report](../../tasks/S8-T79.md#put-to-the-maintainer) as VQ-404, for the orchestrator to add:

**What does an update do when the large rewrite it owes does not fit?** (a) It refuses the change. (b) It takes the change, leaves the rewrite owed and says so, up to a last limit, and refuses there. (c) It never refuses. *Recommendation:* (b).

## Not checked, and least certain

**Not checked.** The reviewer's program itself, his two outside sources, and whether 393 GB was said somewhere outside this repository. No full disk, damaged file or move was tried for this page. The way a damaged passage could get a valid checksum was reasoned, since no writer of parts exists.

**What the agreement is worth.** The port was copied from the page's program, so it shows only that the page prints what its program gives. The oracle is a second program, but it takes the page's assumptions with it: a fixed price a file, and a fold that writes everything.

**Least certain.**

- **The new loads are ours.** Another heavy tail or another mix would give other numbers. That a low target can fold at every change does not hang on them; how often a real library does so is not known.
- **That scratch does not add to the peak.** It was measured on small indexes, by today's update, and not for a fold of two parts.
- **That `NoSpaceLeft` leaves no name behind in every case.** It rests on the runs and the test of S6-T39.
