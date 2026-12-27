# Tests by step

**Status: Proposed. Nobody has run a test of a step below.** Only the first table exists today. For every step of the [order of work](../design/order.md): what must be there first, the tests it adds, on which data and machines, its measure made exact, and who runs what. This is the place where each test id is defined, in bold; all other files point here. Data names (`D-…`) stand in [data](data.md), tools in [to build](to-build.md).

## How to read a step

- **Every step, beside its own tests:** VT-DOC-01, VT-DOC-02 and VT-QUAL-01 pass; the whole Python and Zig suites pass in the repository's checks; every test of an earlier step still passes. They are not repeated below.
- **"Five-run rule"** is the project's rule for time: five gated runs on a quiet machine, orders written down before the first run, `main` built twice as a control, a control with moved code, load recorded. A cell fails only if the median difference is at least the larger of 0.010 ms and 1 %, and is larger than that of every control by as much. A cell that fails once is run again.
- **"Paired interval"** is a bootstrap over questions: the two answers to one question stay together, 95 %. Where it is drawn: 10,000 draws. The keeper of held-out cases counts it exactly over all draws instead, so that it needs no seed and two runs give one interval ([S9-T1](../../tasks/S9-T1.md)); 10,000 draws land on the same ends or one case beside them.
- **Builder and tester:** Sonnet 5.6 builds and runs the builder's part; one Opus 5.6 tester, who has not seen the builder's reasoning, runs the tester's part from the commit; the orchestrator reviews and merges. Only the orchestrator touches a phone.
- **Phone "yes"** means: the step may not be released before the test named has been read on a real iPhone and a real Android phone. A Mac's figure is never written as a phone's.

## Today: tests that run, before any step

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-DOC-01** | vectors, model | Every vector through the reference model; schemas; rules and vectors name each other; random trees, pages and counts against one plain sort (`tests/test_vision_spec_vectors.py`) | D-VEC; random, fixed seeds | All equal. **Runs today** |
| **VT-DOC-02** | unit | The tables of this plan name every rule, failure and step once; links arrive (`tests/test_vision_traceability.py`) | this folder | No gap. **Runs today** |
| **VT-DOC-03** | model | The rules for which generations stay ([store, 2a](../design/store.md#2a-which-generations-stay-once-files-are-shared)): publish, import, fresh build, prune and cleanup in single steps, dead or failed after each; the design's first rules beside the present ones (`tests/test_vision_retention_model.py`; a longer run with `VISION_RETENTION_LONG=1`) | made in the test, fixed seeds | No generation that stays lacks a file its table names; the seven cases of the third reading fail under the first rules. **Runs today** |
| **VT-WORDS-01** | differential | The analyser and its Unicode tables, Zig against Python (`test_goldens_fresh`, `test_tokenize`, the job `unicode-13-goldens`) | goldens in `fixtures/` | Equal words and offsets. **Runs today** |
| **VT-CUT-01** | differential | Both cutters, Zig against Python (`chunker_test.zig`, `chunker_md_test.zig`, `test_markdown_chunker`) | D-CUT | 117 lists of passages equal. **Runs today** |
| **VT-RIGHTS-01** | rights | Labels and roots on every operation; hidden files change no count or statistic (`test_access`, `test_prefix_statistics`, `test_privacy`) | `fixtures/access-knowledge`; made in the tests | No hidden path, count or changed score. **Runs today** |
| **VT-STORE-01** | differential | An update equals a fresh build, byte for byte (`test_incremental`, `s4t11_budgets.py`) | made in the tests; D-PROSE | Every section file equal but recorded times and moves. **Runs today** |
| **VT-STORE-02** | crash | Faults and killed writers at the steps of today's publishing (`publication.zig`, `test_write_scratch`, `test_write_scratch_full_folder`) | made in the tests | The old state or the new one, never a third. **Runs today** |
| **VT-STORE-03** | compatibility | Folders written by five older formats are opened and updated (`compat_*_test.zig`) | kept folders of older packages | Answers equal; the next update writes the present form. **Runs today** |
| **VT-QUAL-01** | quality | The gate on 290 judged questions (`j2_gate.py`) | D-J2 | No slice under its bar in `baseline.json`. **Runs today** |
| **VT-QUAL-02** | quality | Right file and right passage on 181 questions (`text_search_score.py`) | D-TEXT | No complete answer lost, question by question. **Runs today**, as a score and not a gate |
| **VT-QUAL-03** | quality | Facts inside 6,000 bytes on 58 cases (`local_context_score.py`) | D-LOCAL | No complete answer lost in the tuning half; held-out part as counts. **Runs today**, as a score |

What the project has beside these (its Zig suite, the checks on layers, requirements and test counts, the comparisons with FTS5) is described by layer in the [plan](README.md).

## A0. Interface debts paid

- **First:** Nothing.
- **Data and machines:** The question sets of today; one Mac. No timing.
- **Measure:** Share of answers equal byte for byte over all doors: 100 %. *Stop:* a door that needs a change of contract.
- **Who:** Builder: door tests, suites in Debug and `ReleaseFast`. Tester: the comparison with a request list of his own.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-DOOR-01** | differential | Whole answers of the build before and after, through all five doors (C, Dart, `serve`, `mcp`, command line) | D-J2, D-TEXT, D-LOCAL questions, and one request of each operation | Every byte equal; and no word of a question in any log or report |
| **VT-DOOR-02** | unit | `check_layers.py` with the three debts taken from `ALLOWED`, and `check_test_counts.py` | the source | Green, with three pairs left, all of kind `entry`; no pair `cli` → `mcp`; as many tests as before |

## A1. Prepared kernel

- **First:** VT-KERN-01 needs the runner's first part ([to build](to-build.md)).
- **Data and machines:** D-TIMING at 100,000; a quiet Mac.
- **Measure:** Median time of the words in over 10 % of files, by the five-run rule: at least 5 % lower. Every answer byte-equal. *Stop:* one byte of an answer differs, or the median gain on words in over 10 % of files is under 5 %, or another class of question is slower by the five-run rule. Then A1 ends without a merge and the kernel comes with A2. **That counts as A1 done** for every step that waits for A1.
- **Who:** Builder: the kernel's draws, byte comparison, one gated run. Tester: five runs with controls, draws with other seeds, three planted faults in the order of operations.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-CUT-02** | vectors | The vectors of part 13 through the reference and the engine (the runner's kind `cut`); and a third cutter, which the tester writes in Python from the text alone before he reads the code. 20,000 random texts, new seed: the reference writes them with its passages as vectors into a scratch file, and the runner and the third cutter read that file | the kind `cut` of D-VEC; random texts | All three equal. A difference is a finding about the text, the reference or the engine, and does not hold up the kernel; this test is merged even if the kernel is not |
| **VT-KERN-01** | vectors | The engine's scoring kernel against the vectors of the kinds `contribution` and `number`, by the vector runner | D-VEC, 44 vectors | Bits equal in the three host builds, Debug, `ReleaseFast` and `ReleaseSmall`, on macOS arm64 and on Linux x86-64 in the repository's checks. No phone: that is VT-BITS-01 at A2 |
| **VT-KERN-02** | property | The prepared kernel against `bm25Contribution` and against exact fractions, on random weight, count, length, average, b, k1; corners forced in one draw of ten | 10 million draws in Zig, 100,000 against fractions, seeds in the test | Bits equal in every draw |
| **VT-KERN-03** | differential | Whole answers of today's loops, old kernel against new | D-J2, D-TEXT, D-LOCAL | Every byte equal |
| **VT-TIME-01** | time | Words in more than 10 % of the files, and all other classes of question, by the five-run rule | D-TIMING 100,000 files, quiet Mac | Median of the common class at least 5 % lower; no other cell fails the rule |

## A2. Plan, planner, one loop

- **First:** A1 done, or dropped by its own stop rule; VD-03, VD-22, VD-50, VD-95, VD-96 answered; S6-T48 merged or refused; the runner reads plans; `compare_answers.py` on `main`.
- **Data and machines:** All four question sets; Mac arm64, Linux x86-64 in the repository's checks, both phones.
- **Measure:** Pairs that change places without a cause that explains them: 0 in all questions, each asked in all three fields. The test build takes the causes one at a time (groups in place, title order, logarithm, tie inside a file). Each pair is listed with its cause, its two gaps and its number of parts `n`, and lies within the [allowance of its cause](../design/plan-and-scoring.md#how-far-a-score-moves-and-how-far-it-may), written down before the first run: for the order of adding, old and new gap together at most `2(n − 1)` units. Reported for each question set: how many pairs moved, and how many moved into or out of the first ten. Digests on all targets: one. *Stop:* a pair no cause explains, a judged question worse, a digest that the written order does not explain, or one class slower by the rule.
- **Who:** Builder: `content` first, then `both`; vectors, planner against reference, quality gate. Tester: random plans, planted faults, order report judged pair by pair, times.
- **Phone again:** **Yes: VT-PHONE-01, VT-BITS-01**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-PLAN-01** | vectors | The engine against the kinds `plan`, `plan_id`, `score`, `step`, `bound`, `words`, `canonical` | D-VEC, 141 vectors; each limit of a local plan at its largest value and one over | All equal. Needs plans read from bytes, at first in the test build only. A refused plan is refused by its name, and **the counter of opened lists stands at 0**. `k` 1,000 at an engine whose own limit was set to 100: `too_expensive`, never 100 results. Each option the build does not claim: refused; the runner's list of claims is printed, and holds none whose vectors did not pass |
| **VT-PLAN-02** | differential | The engine's planner against the reference's, same counts | all questions of D-J2, D-TEXT, D-LOCAL | Same groups in the same order, every weight the same 32 bits |
| **VT-PLAN-03** | property | Random small indexes and random plans: the engine's leaf, the reference model and a plain walk | 10,000 pairs, up to 60 passages, **1 to 64 groups**, some `must`, whose word stands in the index and not in the passage, or only in the title; ties made on purpose | Lists equal in full: bits, order, counts; the length of every field of every passage equal to the model's count of words, repeated ones each time; no score above the bound worked out for it |
| **VT-PLAN-04** | differential | Order, cited passage and score before and after, each question in `content`, `both` and `filename`, with each cause of a change named | D-J2, D-TEXT, D-LOCAL, D-WANDS 480; the four causes one at a time, files and passages apart | Every pair that changes places is listed with cause, both gaps, `n` and allowance, and is within it (`2(n − 1)` units for groups in place); a passage takes the title's part from another only on equal bits, or where the two body scores lay within the allowance of the step. Under `both` and `filename` groups in place move nothing. Pairs into or out of the first ten counted for each set. **Planted:** a loop that adds one part twice, and one that weighs a word a step too high, each give a pair outside |
| **VT-PLAN-07** | differential | `both` and `filename` under a prefix: first with the weights counted inside the prefix, as today, then with those of VD-50 | the same questions, each under a folder that holds some of its answers | First: as VT-PLAN-04, by the same allowances. Then: every change of place listed, and the judged path-prefix cases before and after |
| **VT-PLAN-08** | differential | What `both` reports of a hit: ranks and scores of the two channels, `matched_in`, `matched_terms`, warnings, with `candidate_k` 5, 100 and 10,000 | D-J2, D-TEXT | Equal; a rank may differ only among files that VT-PLAN-04 lists as changed, within the allowance of their cause |
| **VT-PLAN-05** | differential | `content` and `both`: the sum each gives the same passage (body and title, not the reported `1 / (60 + rank)`) | D-J2, D-TEXT | Equal bits for every passage that stands in both lists |
| **VT-PLAN-06** | differential | A build that searches by a plan which leaves out one group, or weighs one word otherwise, is caught (a planted fault) | D-J2 | VT-PLAN-02 or 03 fails for each of ten planted faults |
| **VT-BITS-01** | equal bits | A digest over a made range of scores and weights: Debug, `ReleaseFast`, `ReleaseSmall`; macOS arm64, Linux x86-64; iPhone and Android arm64 | 1 million made inputs over counts, lengths, averages, weights; all scores of D-J2; and a second digest over the whole answers of D-J2 (keys, order, counts) | One digest everywhere, for scores and for answers. Phones: by the orchestrator, from the test app |
| **VT-BITS-02** | equal bits | The engine's own logarithm on **every** argument from 1 to 2^33, by [the algorithm written down](../design/plan-and-scoring.md#making-a-plan); its Python form against 60 digits (`tests/test_vision_own_logarithm.py`, **runs today**) | all 276,824,065 binary32 numbers of the range | The SHA-256 of all results is the one in the design, on every target; no exceptions |
| **VT-RIGHTS-02** | rights | The same index with hidden documents and without them, asked by the engine | 200 made folders, up to 3 labels, documents needing two of them; all operations | Every byte equal but three things that move with *any* change of the index: `generation`, and, once an answer has them, the sequence number of the state and `data_digest`. Nothing else is excepted |
| **VT-RIGHTS-03** | time | The same two indexes, timed: can the time tell that something is hidden? | the pair with 0 and with 50 % hidden, 10,000 files | Difference reported with its spread. No bar yet: what is missing is a maintainer's word on how much may show |
| **VT-QUAL-04** | quality | The three project sets, before and after | D-J2, D-TEXT, D-LOCAL | VT-QUAL-01 passes; no complete answer lost in the other two |
| **VT-TIME-02** | time | All classes of question of the measured baseline, five-run rule; memory of a question | D-TIMING 1,000, 10,000, 100,000; D-PROSE 24,000 | No cell fails; highest memory not above `main` by more than 1 MiB. Run again at A3, B1, B3, C2, D2 and E1 |
| **VT-PHONE-01** | device | The four figures on the family iPhone and the Android phone: library bytes, open, highest memory, cold first question, by the [definitions](README.md#phones-working-definitions) | D-PHONE, release build, old and new in turns on one day; the network off, and one update while it is off | By the [pass mark for phones](README.md#phones-working-definitions): for open, memory and first question no new median above the old median by more than the share of VD-96. Index, search and show work without a network. Run again wherever `by step` says "phone" |

## A3. One join, with one list

- **First:** A2.
- **Data and machines:** As A2, Mac only.
- **Measure:** Answers byte-equal: 100 %; no cell of the five-run rule fails. *Stop:* a cell fails twice.
- **Who:** Builder: byte comparison, vectors of one level. Tester: random joins, times.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-LIST-01** | differential | Whole answers before and after the one join is in the loop | D-J2, D-TEXT, D-LOCAL | Every byte equal |
| **VT-LIST-02** | vectors | The engine against the vectors of the kind `tree` that need no values and no vectors | D-VEC, from the 70 of that kind; the runner prints which it left, and to which step: D2 (values), C4 (vectors) or E1 (several leaves) | All equal; each of the rest printed with the step that brings it, none skipped in silence |
| **VT-LIST-03** | property | Join of random sorted lists with doubles, ties and `beat`, against one sort; in one draw of ten a score exactly equal to `beat`, and one item that stands in every list | 100,000 draws, 1 to 9 lists | Equal; and with the score to beat, nothing equal or better lost |

## B1. Section table and the lean list (one-way)

- **First:** The maintainer's choice of S6-T68; VD-08, VD-51, VD-52, VD-62, VD-81, VD-82, VD-86, VD-97, VD-98; VT-DOC-03 passes; S6-T48 settled; D-PHONE's maker in the repository; the last six libraries kept.
- **Data and machines:** D-PHONE, D-PROSE; Mac; one iPhone, one Android phone.
- **Measure:** Bytes of one small change on D-PHONE: under 15.0 MB (five runs, all of them). Highest memory of update and open: not above 0.13.24 by the five-run rule. *Stop:* memory or open worse; an old library that opens the folder; any torn state.
- **Who:** Builder: update equals fresh, compatibility, crash tests. Tester: fuzzing, crash points of his own, prune with every `keep`: **the cases of VT-DOC-03 first, then the same ones against the engine**; bytes and memory. **One-way: the tester's report goes to the maintainer before the release**.
- **Phone again:** **Yes: VT-PHONE-01, VT-PHONE-02**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-STORE-04** | differential | An update equals a fresh build with the section table and the list in one place | made in the tests; D-PROSE 12,000; D-PHONE | Every section file equal byte for byte; `MANIFEST` equal with numbers set aside |
| **VT-STORE-05** | compatibility | Every older folder with the new library, and the new folder with the six last libraries released before B1 | kept folders of older packages; a new folder | New reads all old, answers equal. Old refuses by name (`UnsupportedFlags`), and after the refusal the folder has not one byte changed |
| **VT-STORE-06** | compatibility | A test library that knows one kind less, against an unknown kind of each class. And a planted case: a `derived` file of the generation before is put into the new one **together with its matching old entry**, so that length and checksum agree with each other | four made folders | `required`: refuses to open. `kept`: opens, refuses to update. `derived`: opens, updates, leaves it out. The planted file: refused as stale by the checksums in its header of the files it was made from, where its kind has them (13 to 15). For the profile, which has none, no reader can see it: the test shows that the writer never makes such a pair (it keeps a profile only with the files it was made from) |
| **VT-STORE-07** | crash | A fault at every write, sync, rename and removal of a publish, and a killed process at each, in the cleanup too. **Half of the publishes keep files,** by the test's own writer, or a wrong cleanup is not seen | one folder of each shape, 1,000 changes | The next open finds the old state or the new one, whole; the next update works; what nobody names is gone after two prunes |
| **VT-STORE-08** | fuzz | Random and mutated bytes to the readers of `MANIFEST`, state (short record too), and the d3 base and delta | kept folders as seeds; 10 million inputs or 8 hours, whichever is later | An error by name or a right reading; no crash, no read outside, under a checking allocator; memory bounded by the file's size |
| **VT-STORE-09** | time | Bytes, time and highest memory of one small change, and the open | D-PHONE (1,700 read, 80,000 waiting), five runs | Under 15.0 MB written; open and highest memory not above 0.13.24's by the five-run rule |
| **VT-STORE-10** | unit | Every row of [the table of a lost or damaged list](../design/store.md#a-lost-or-damaged-list): state file missing, damaged, in an unknown form; kinds 8 and 9 the same, in made folders; against open, search, listing, update. A counter of reads of the list's file | D-PHONE, state removed or changed; made folders | Each cell as the table has it. Search works wherever the open does, and its counter is 0. The status names the lost list with its number; the error tells missing, damaged and newer apart |
| **VT-STORE-11** | crash | Prune by the saved tables. The cases of VT-DOC-03 one by one, by their names there; then random ones: thirty generations whose files are named up to 25 generations later; a table damaged, missing, or not readable; a write of the older library killed before its `MANIFEST`, then the upgrade; an import between two updates, by B1 and by the older library. A process killed after each step of the design's table, and at each removal. **A handle opened on the older generation before a prune with `keep_generations` 1,** which asks on after it | made in the tests by a writer that shares files on purpose; keep 1, 2, 3, 20 and none, and the number changed between two calls | After each prune the folder holds exactly the files of the generations that stay, by a plain count made from their tables, and the engine keeps the same generations as the model; each opens from its table and answers as when it was current; the open handle gives the answers it gave before. A table that cannot be read: its generation goes, the others stay, the report says so |
| **VT-STORE-20** | compatibility | A known kind in a form one higher, for each of the seven kinds | made folders | `required`: refused, with kind and form in the error, not as damage. State: opens and searches, update refused. Profile: ignored |
| **VT-STORE-21** | compatibility | The last library before B1 over a folder of B1: open, search, update, rebuild with `fresh`, `ss_import_json` with a higher number. Then B1's library over a folder with an unknown `kept` kind, asked in the modes `vector` and `hybrid`, each with a vector and without, and in `lexical`; and `ss_import_json` over a folder newer than itself. And the old library's import with `keep_generations` 2 over kept files, then B1's update | made folders | The old library: all refuse and change no byte, but the import, whose result is written down as it is. B1's: the refusals of VD-81 (three of the five questions) and VD-82, if taken. After the import and after the update the current generation is whole |
| **VT-STORE-22** | crash | The first update in the new form over a folder of the old, with free space cut down step by step; and the highest use of space with enough of it | D-PHONE, `keep_generations` 1 and 2 | Too little: the write fails with `NoSpaceLeft`, the old index answers as before, no file left but what the next prune removes. The highest point written down |
| **VT-STORE-23** | crash | One byte changed in the body of a file that several generations name, for each kind; then open, update, `fresh` into the same folder, open. And one such file removed; then an update. **As a synced folder does it:** one file of the present generation not there yet, open, open again, then the file put back, open | made in the tests | Damaged: open or first use and the update refuse by name; after `fresh` the index opens and names no old file. Removed: the update writes every file anew and succeeds. Late: the open refuses by name and **removes nothing**; with the file back the index opens and answers as before |
| **VT-STORE-25** | compatibility | One version back: the library released before the switch (B1a's) over a folder written by the switched one: open, all question sets, an update, then the switched one again, with `keep_generations` 2; the same with a process killed in each update | made folders; D-PHONE | Answers equal byte for byte; after its update the index has today's form and both generations open; the switched library goes over again; no torn state |
| **VT-STORE-24** | unit | A write, and a request of `index_status`, that names synced folders: the index in one, below one, beside one (`/a/bc` against `/a/b`), reached by a link; no list; 33 paths | made folders | The warning `index_in_synced_folder` in the report and in the status for the first two and the fourth, not for the others; 33 paths refused; the write is done (or refused, if VD-97 is answered so); published bytes equal with the list and without |
| **VT-PHONE-02** | device | An app with the old library is updated over its index; then the old app is put back | a phone's index of the test app | By [moving an index](../design/moving-an-index.md): opening writes nothing; the first change writes once; the old app names a newer index, builds anew, and loses nothing it keeps |

## B2. Unchanged files are kept

- **First:** B1 released and read back on a phone.
- **Data and machines:** D-PHONE.
- **Measure:** Bytes of a change to waiting entries only: under 7.5 MB. *Stop:* one crash case that leaves a mixed state.
- **Who:** Builder: bytes, status. Tester: the cases of VT-DOC-03 and all of B1's crash cases again, now with the engine's own kept files.
- **Phone again:** Yes: VT-PHONE-01.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-STORE-12** | time | Bytes of a change that touches waiting entries only | D-PHONE, five runs | Under 7.5 MB (6.7 expected, arithmetic) |
| **VT-STORE-13** | crash | VT-STORE-07, 11 and 23 again, now with the engine's own writer sharing files | made in the tests | As there |
| **VT-STORE-14** | differential | Status by counts against status by the whole list | D-PHONE, five label sets | Equal numbers; hidden entries in neither |

## B3. Budgets and trim

- **First:** S6-T48 merged; VD-61. VD-85 after VT-MEM-03.
- **Data and machines:** D-PROSE 24,000, D-TIMING; Mac; phones.
- **Measure:** Held bytes after `ss_trim` level 2 minus the base after open: at most 1 MiB. Default path: no cell of the five-run rule fails. *Stop:* a default class slower.
- **Who:** Builder: equal answers at three budgets, limits. Tester: 8 threads and trim under a thread checker, the 8-hour run.
- **Phone again:** **Yes: VT-PHONE-01, VT-PHONE-03**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-MEM-01** | differential | Whole answers at `kept_bytes` 0, 1 MiB and default | D-J2, D-TEXT, D-LOCAL | Every byte equal |
| **VT-MEM-02** | property | `ss_trim` in a loop beside 8 threads that ask | 60 s, 10,000 files, under a checking allocator and a thread checker; **then all threads stop, one more trim, and memory is read** | No wrong answer, no leak, no race, no read of a freed table. While they ask, `freed` and `in_use` add up to what was held; no bar on the memory then, since a table in use is not freed. After the last trim `in_use` is 0 and the process within 1 MiB of the base |
| **VT-MEM-05** | unit | The lease rules in fixed steps, held at barriers: (1) A takes, trim, B takes, A gives, B gives; (2) the same with B gone before A; (3) two tables made at the same time with room for exactly one, and with room for exactly both; (4) making fails half way, for want of memory and for want of room | made tables of known size | (1), (2): B has A's value; it is freed neither while one holds it nor by the last give, since B's take cleared the drop; the next trim frees it. (3): one is kept, the other is its question's own and is freed with it; both kept. (4): `held` as before. **Planted:** a `take` that makes a second value; a sum read and written in two steps |
| **VT-MEM-03** | unit | `question_bytes` exactly at the need, **one byte under and one over,** for each class of question; two questions at once on one handle, one with room and one without; two handles at once; `kept_bytes` under the lowest value | D-TIMING 1,000 | At and over: the answer. Under: the error names the limit; the handle works after it. The question with room is not touched by the other, and the highest memory of both is at most the sum of their limits; the low value is refused or shown in the status. **The largest need of each class at 100,000 files is written down,** which gives the default of VD-85 |
| **VT-MEM-04** | soak | One handle, a changing index, a week's questions pressed into 8 hours | D-PROSE 24,000, one change a minute | Held memory flat: the last hour's highest within 1 MiB of the second hour's; the highest of the whole run and the level between questions reported apart; open files constant |
| **VT-PHONE-03** | device | Memory after a system warning, and whether the app is ended less often | the test app, two weeks before and after | After trim within 2 MiB of a fresh handle. "Less often" is not yet exact: nobody has counted today's endings, so the two weeks before give the first count and no bar |

## C0. The held-out evidence set

- **First:** nothing more to decide. VD-84 is [answered](../decisions.md#taken): the held-out half lies in the repository, held out but not blind.
- **Data and machines:** A new folder with invented names; two writers and two readers ([the method](data.md#d-evid-in-detail)).
- **Measure:** At least 160 held-out and 80 tuning cases, frozen; two readers agree on 38 of 40 drawn cases; at 34 to 37 the rules are mended and 40 new cases drawn, once ([how](data.md#d-evid-in-detail)); today's way completes between one and nine in ten of the tuning cases. *Stop:* 33 or fewer agree, or fewer than 38 in the second draw: then the rules for a case are unclear and are rewritten first.
- **Who:** Five hands that are not one, as [the method](data.md#d-evid-in-detail) has them: one writes the folder, **another** the questions, two readers judge the drawn cases without seeing the answers, one of them a person; the tester draws the cases and tries each check with a planted fault. None of them builds C1 or C2.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-QUAL-05** | quality | The new set is what it claims: split by rule, frozen by digests, every answer in the folder on the lines named; **each case without an answer** has its sort, and for the first sort its deciding word in no file the asker may see ([the rule](data.md#a-case-without-an-answer)); no leak over the split, no outcome of a held-out case in any file | D-EVID | All checks green; two readers other than the writer agree on 38 of 40 drawn cases, or of the 40 of the second and last draw; both agree on every case without an answer |

## C1. Coverage and filters for files

- **First:** S7-T5 approved.
- **Data and machines:** D-LOCAL's folder; 500 made folders.
- **Measure:** Folders whose file states add up to a plain walk's count: 500 of 500. *Stop:* a state no stored fact can give. Each has its place now ([evidence](../design/evidence.md#what-the-index-stores-of-files-it-did-not-search)).
- **Who:** Builder: sums and filters. Tester: folders with unreadable, huge, changed and hidden files made by him.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-EVID-01** | property | The sum of the file states, on folders with every kind of trouble | 500 made folders | `files_known` equals the sum and equals a plain walk's count, kind by kind. The same folder after an update by the library before C1: `not_text` is `null`, `complete` is false, and a new walk mends both. A folder filled by a host: `known_from` says so. **Pairs of folders** with the same stored counts, a picture under `alpha/` in one and under `beta/` in the other, and the same with two times: under a filter by path, prefix or time both give `not_text` `null` and `complete` false; without the filter, 1; with no picture in either, 0 and `complete` true. A file that becomes unreadable after it was read: its old passage carries the state |
| **VT-EVID-02** | property | Filters by path, folder, kind and time against a plain walk | 10,000 random filters over D-LOCAL's folder | Same files; an unknown time counted, never passed, and then `complete` is false |
| **VT-EVID-03** | rights | Coverage with hidden files and without them | as VT-RIGHTS-02 | Every byte equal, and `undisclosed` is `possible` in both: until an owner can declare his labels (H2) the engine never says `none` |

## C2. The evidence pack

- **First:** A0, A2, C1, VD-54, VD-83, **C0 frozen**.
- **Data and machines:** D-EVID; Mac. VT-RIGHTS-02 again, with `evidence_pack` among its operations; at C3 once more.
- **Measure:** Difference in the share of complete answers inside 6,000 bytes, pack against ten cut passages, on the held-out half: lower end of the 95 % paired bootstrap interval (counted exactly by the keeper of held-out cases) above 0. **How little passes that is an open question ([VQ-323](../open-questions.md)).** With 160 cases about ten points can be seen, not less. At 2,000 and 20,000 bytes: lower end of the same interval not below **−10 points**. That is the margin this set can show, not one anybody wished for: a margin of 3 points needs about 1,740 cases ([arithmetic](data.md#d-evid-in-detail)). Every report gives the three intervals and the won and lost counts beside the margin. *Stop:* two attempts without the gain. Whether the margin is accepted or the set grows is the maintainer's ([VD-83](../decisions.md)).
- **Who:** Builder: works on the tuning half only. Tester: plain checker over 5,000 packs; runs the held-out half, once for each attempt, and reports counts only.
- **Phone again:** Yes: VT-PHONE-01.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-EVID-04** | property | Every pack taken apart by a plain checker that shares nothing with retrieval: bytes counted anew, lines equal to those of the text the index was made from (not of a file changed since), no line twice, no two pieces that touch, after a cut every entry of `also_in` with only the lines that repeat the piece, any beginning a valid smaller pack, every pick in a piece, an `also_in` or one count. **Rights and filter:** each piece, each `also_in` and each name in `files_by_name` against the list of files this asker may see under this filter, written by the maker of the folder. And [the design's worked cases](../design/evidence.md#worked-cases) | 5,000 random questions and budgets over D-TEXT and D-LOCAL; 200 folders of VT-RIGHTS-02 with equal files, one of each pair hidden | No violation; the same request gives the same bytes; the worked cases to the byte. **Planted:** a build that looks for copies among all files is caught |
| **VT-EVID-05** | differential | The calls that exist, before and after | D-J2, D-TEXT, D-LOCAL; five-run rule | Every byte equal; no cell slower |
| **VT-EVID-06** | unit | Budgets below the first passage; packs with passages left out; the sentence for each state | made cases, one for each rule of the sentence | `left_out` and its reason always there; the sentence never says "none" when something was left out or not searched |
| **VT-QUAL-06** | quality | Complete answers inside 2,000, 6,000 and 20,000 bytes: the pack against ten passages cut to the same bytes | D-EVID held-out half, run once for each attempt, at most two attempts | At 6,000 the lower end of the 95 % paired interval above 0; at the other two not below −10 points; all three intervals in the report. **Reported, no bar:** won and lost by kind of case and for the Tamil cases; and the same three figures against a second opponent, ten passages each with its two neighbours, cut to the same bytes. If the pack does not beat that one, the report says so in its first line |

## C3. Several questions, all doors

- **First:** C2.
- **Data and machines:** Request file for all doors.
- **Measure:** Doors that differ in one byte of JSON: 0. Cases without an answer where a passage is passed off as one: not more than today. *Stop:* a door that cannot carry the coverage.
- **Who:** Builder: parity file. Tester: his own requests, each error.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-DOOR-03** | differential | One file of requests through all five doors | one request for every field and every error of `evidence_pack` | Equal JSON apart from the wrapping |
| **VT-EVID-07** | unit | Several questions in turns; `require_complete` with each state not 0 | made cases | Turns as written; `INCOMPLETE` for each state, with coverage and without passages; also for a filter by path or time where `not_text` is unknown |
| **VT-QUAL-07** | quality | Right silence, by [the rule for a case without an answer](data.md#a-case-without-an-answer): the first sort is counted, the second reported | D-EVID, its cases without an answer, from the packs of C2's counted run | In the first sort not one more case with passages and without the warning for the missing word than ten cut passages give |

## C4. Vectors of the host

- **First:** A2, B2; VD-58, VD-60; CAP-21's questions; D-PARA; vectors from the host's own model.
- **Data and machines:** D-PARA, D-J2, D-TEXT; Mac; time on a phone.
- **Measure:** Complete answers on D-PARA, words and vectors against words: lower end of the 95 % paired interval above 0. Names and numbers: none lost. *Stop:* names or numbers lost.
- **Who:** Builder: vectors' forms, crash tests of the new file. Tester: exact fractions, an older library, the held-out half.
- **Phone again:** **Yes: VT-PHONE-01, time of one question at 10,000 passages**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-VEC-01** | vectors | The engine against the vectors on vectors: forms, refusals, order of sums | D-VEC: V-TREE-027, V-TREE-041, V-PLAN-029, 030, 048, 058 to 061 | All equal |
| **VT-VEC-02** | property | The engine's scan against the model and against exact fractions, every kernel | 100,000 random pairs, lengths 1 to 4,096, tiny and large numbers | Bits equal (`binary32`) or numbers equal (`whole`) |
| **VT-VEC-03** | compatibility | An index without vectors; an index with them and an older library | D-J2; the last release | Without: every byte equal. B1's library over an index with vectors: opens, searches by words when asked by words, **refuses a question that brings a vector or asks in the mode `vector`** (VD-81), refuses to update. A library before B1: refuses the folder |
| **VT-QUAL-08** | quality | Questions that share no word with their answer; and names and numbers with vectors on | D-PARA; D-J2, D-TEXT | Lower end of the 95 % paired interval above 0 on the first; no complete answer lost on names and numbers |
| **VT-VEC-04** | quality | The two forms compared on one set, before VD-58 is final | D-PARA, one model of the host | Reported with a paired interval: the figure VD-58 lacks |

## D0. The baseline of commerce

- **First:** WANDS as the repository already prepares it.
- **Data and machines:** D-WANDS 480; D-CAT.
- **Measure:** A number with its bootstrap spread, and the maker's digests. No reason to stop: it is a measurement.
- **Who:** Builder: runs and writes down. Tester: runs again from the written commands, same number.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-QUAL-09** | quality | nDCG@10 of today's engine on all 480 questions | D-WANDS | A number written down with its bootstrap spread. No bar: it *is* the bar of D1 |
| **VT-DATA-01** | unit | The catalogue maker writes the same bytes from the same seed | D-CAT 10,000 | Equal digests on two runs and two machines |

## D1. Records and declared values

- **First:** B1, VD-57; what a cutter `record-v1` is (VQ-119); one or several values of a name (VQ-113).
- **Data and machines:** D-WANDS; D-CAT 10,000 and 100,000.
- **Measure:** nDCG@10 on 480 questions, declared titles against D0: lower end of the 95 % paired interval above 0. *Stop:* update differs from a fresh build.
- **Who:** Builder: update equals fresh, declaration. Tester: fuzzing of the new section, all kinds at their ends.
- **Phone again:** Yes: VT-PHONE-01.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-VALUE-01** | differential | Update equals fresh build, with records, values and side values | D-CAT 10,000, 500 random changes | Every section file equal byte for byte |
| **VT-VALUE-02** | unit | Each kind of value at its ends; a value of the wrong kind; a decimal with a point. A declaration: changed under the same version, also after the index was closed and opened; with an unknown member; without its version. Documents of two collections for one index; one key twice in one batch, and again in a later one with other text | made cases | Refused by name, nothing written; the key that comes again later replaces its document, and there is one |
| **VT-VALUE-03** | fuzz | Random and mutated bytes to the reader of `HYBVAL01` | 10 million inputs or 8 hours | As VT-STORE-08 |
| **VT-QUAL-10** | quality | nDCG@10 with declared titles, against D0 | D-WANDS 480 | Lower end of the 95 % paired interval above 0. *All 480 are open questions, none held out:* nothing is tuned on them in this step, and the Report says that the gain is one on a known set |

## D2. Filters and orders

- **First:** A3, D1.
- **Data and machines:** 10,000 random catalogues; D-TIMING.
- **Measure:** Catalogues where the list differs from a plain walk: 0 of 10,000. File index: no cell of the five-run rule fails. *Stop:* a file index slower.
- **Who:** Builder: vectors, walk. Tester: his own maker of catalogues, so that one fault is not in both.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-VALUE-04** | property | Filters and orders against a plain walk with sorting | 10,000 random catalogues to 200 items, ties, missing values, up to 32 filters | Lists equal in full |
| **VT-VALUE-05** | vectors | The engine against the vectors with values, orders and refusals | D-VEC, the `plan` and `tree` vectors with filters, orders, steps | All equal |
| **VT-TIME-03** | time | An index of files, which has no values | D-TIMING, five-run rule | No cell fails; every answer byte-equal |

## D3. Facets

- **First:** D2.
- **Data and machines:** D-CAT 100,000 and a million; quiet Mac.
- **Measure:** p95 of 200 questions with 3 filters and 5 facets at 100,000 items: under 50 ms, warm, five runs, the worst of the five. Library: under 1.33 times that of C3. *Stop:* either missed: it becomes a build option.
- **Who:** Builder: counts, time. Tester: k of 1, both marks, two filters on one field, ranges.
- **Phone again:** **Yes: VT-PHONE-04**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-VALUE-06** | property | Facets against a plain count: both marks, two filters on one field, ranges, groups, k far below the matches | 10,000 random catalogues; and the facet vectors | Every count equal |
| **VT-TIME-04** | time | Three filters and five facets on 100,000 items, and on a million | D-CAT; 200 questions, warm, quiet Mac | p95 under 50 ms at 100,000. A million: reported, no bar |
| **VT-PHONE-04** | device | VT-PHONE-01 with a library that holds the commerce part, on an index of files | D-PHONE | Library not a third larger than at C3; other figures as there |

## D4. Side values

- **First:** B2, D1, VD-56.
- **Data and machines:** D-CAT 100,000.
- **Measure:** Bytes written for 100,000 prices, without the state section: under 2 MB. Answers that mix old and new prices: 0 in 10,000 questions beside changes. *Stop:* a mixed answer.
- **Who:** Builder: bytes, readers. Tester: kills at each step.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-VALUE-07** | crash | Prices changed while eight readers ask; a kill at each step | D-CAT 100,000 | Each answer all old or all new; under 2 MB written, the state not counted, and its bytes beside it; the document's hash, its group and its place under a cap as before; the sequence of a changed price higher, of an unchanged one the same |

## D5. Groups and caps

- **First:** D3; VD-55 only for nested caps.
- **Data and machines:** 10,000 random catalogues.
- **Measure:** Lists that differ from sorting everything without saying so: 0. *Stop for nested caps:* one difference.
- **Who:** Builder: one cap. Tester: trees and nested caps with a sort of his own.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-VALUE-08** | property | One cap, its group counts, the second cap at the asker; each plan twice at the leaf, with `at_asker` and without; `show` above `k`; one document in many groups, and groups that share most of their documents | 10,000 random catalogues, groups of 1 to 40 | Equal to sorting everything, or `cap_ran_out` where the plain sort shows it did; the leaf's two lists equal byte for byte; `show` above `k` refused |
| **VT-VALUE-09** | property | **Only if VD-55 is yes:** nested caps in random trees | 10,000 trees, two and three caps | Equal to one sort. One case that differs refutes the claim |

## D6. Steps, synonyms, placed results

- **First:** D3.
- **Data and machines:** D-WANDS, one half for choosing the share.
- **Measure:** Cases written by hand: all as written. For the share: **not yet exact**; what is missing is a shop that says what a place is worth to it. *Stop:* reasons in the result that do not explain the order.
- **Who:** Builder: the cases. Tester: synonyms in circles, two placed results for one place.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-VALUE-10** | unit | Steps, synonyms and placed results, with the reasons shown | made cases, one a rule | As written by hand; a placed result always marked |
| **VT-QUAL-11** | quality | The coarse step: four shares, an invented shop's figure | D-WANDS, half for choosing | Reported: nDCG lost and places moved for each share. No bar: what a shop would pay is not known |

## D7. fuzzy-v2

- **First:** A2; D-MISS.
- **Data and machines:** D-MISS: 100 misspellings and 100 rare true words **in all; half of each is held out,** so 50 and 50 are counted once.
- **Measure:** True rare words that fall out of the first three: 0 of 100, both halves. Misspellings found in the first ten, in the held-out 50: more than `fuzzy-v1`, by a sign test at 5 %. *Stop:* one true word lost.
- **Who:** Builder: the tuning half. Tester: the held-out half, words of his own.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-QUAL-12** | quality | `fuzzy-v2` against `fuzzy-v1` | D-MISS | Of the 100 rare true words, both halves, none falls out of the first three. Of the **50 held-out** misspellings more are found than before, by a sign test at 5 % on those that differ; how many that takes is written down before the run |

## E1. Several indexes, one ranking

- **First:** A3; the cutter of indexes ([to build](to-build.md)).
- **Data and machines:** D-J2, D-TEXT, D-WANDS in 1, 2, 7, 50 parts; Mac and x86-64.
- **Measure:** Questions whose answer differs in one byte from one index's: 0. *Stop:* one, if its cause is the title part or the uncut lists of near words: VD-22 goes back to the maintainer.
- **Who:** Builder: reference first, then engine. Tester: random trees with seeds of his own, both processors.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-SET-01** | differential | One collection as 1, 2, 7 and 50 indexes against one | D-J2, D-TEXT, D-WANDS; arm64 and x86-64. And **with copies:** a tenth of the files stands in two of seven parts; compared with one index that holds both copies under two roots | Results equal byte for byte: bits, order, reasons, counts of words. Not compared, for they name the cut itself: `index`, `parts`, `also_at`, `data_digest`. With copies: equal score bits for every passage, each copy once in the set's list with the other in `also_at` |
| **VT-SET-02** | vectors | The engine's join against the kinds `tree`, `pages`, `unlike`, `askers`, `beat` | D-VEC, 84 vectors | All equal, for `askers` the word `none` or `possible` itself and not only that two answers are alike; those of `tree` that need values or vectors stay with D2 and C4 |
| **VT-SET-03** | property | Random trees of joins, depth to 4, doubles, copies of different age, a cap; in a tenth of them one document stands in ten partitions, and its answers come in forward, reversed and shuffled order; keys with Tamil, emoji and ends that differ in one byte; copies with equal and unequal side values, and without any | 10,000 trees, small indexes built for them | Equal to one sort, for every shape and every order of arrival; the first eight of ten copies by name; `side` the digest of the canonical object, `null` without side values. A build whose levels send half of k is caught |
| **VT-SET-04** | unit | Two libraries with the same paths: equal texts, unequal texts, a text kept in one only, a damaged source section | made folders | Unequal: both shown. Equal: one, the other in `also_at`. No hash on one side: both shown, and the warning `copies_not_compared`; a set without equal paths loads no source section |

## E2. A set of indexes as an interface

- **First:** E1, A0, VD-04.
- **Data and machines:** D-PROSE 24,000 in 7 parts; Mac; one phone.
- **Measure:** Median of the five runs, seven parts against one: under 1.30. States wrong with a part damaged: 0 of 21 cases (7 parts, 3 faults). *Stop:* over 1.30 after one attempt to mend.
- **Who:** Builder: calls, pages, states. Tester: parts changed and closed while asked, rights over parts, times.
- **Phone again:** **Yes: VT-PHONE-05**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-SET-05** | unit | Each part damaged, missing, or made with another analyser, in turn; two parts at once with unlike faults; and the odd analyser in the first place of the order | 7 parts of D-J2 | The right state (with the odd one first, the other six `mismatch`), the sum equal to the parts named, never `no` where a result was lost |
| **VT-SET-06** | vectors | The engine against the kinds `cover`, `state`, `fresh`, `recompute` | D-VEC, 30 vectors | All equal |
| **VT-SET-07** | property | Pages of a set against one long list; an update between two pages | 1,200 random runs; one list with 1,001 groups, one with group names so long that 262,144 bytes come first; **page two of another set** (a name exchanged, one added, one taken out) and of the same set after an update | Equal; or `moved` said; the two long lists end with `groups` and with `cursor_size`. Page two of another set is `INVALID_ARGUMENT`; of the same set after an update, what [VQ-326](../open-questions.md) decides, and until then what "Pages" says happens today |
| **VT-SET-08** | unit | An update published between plan and run | two threads, 10,000 rounds | The answer names the states it read, and equals that state's answer |
| **VT-SET-09** | rights | A set with a part the caller may not see at all, and one without it | as VT-RIGHTS-02 | Every byte equal but the number of parts the caller himself named |
| **VT-SET-10** | unit | Every error of the table of calls; null handles; names; cursors altered by one byte, of another question, **of another `top_k`, of other labels,** over 262,144 bytes; `per_index`; a cursor of **another set of names** (a name exchanged, added, taken out) or another `per_index`, and of the same set after an update; a text of more than 1,100,000 bytes, refused before it is decoded | made folders | The named error or state, never a list without a word |
| **VT-SET-11** | unit | Memory of a set: shares of 1, 7 and 256 handles, one handle in two sets, a set closed while the other stays | D-PROSE cut in parts | Held bytes of all handles together under `kept_bytes`; the highest of one question over the set under `question_bytes` beside it, and of two questions at once under twice that; after closing each handle has its own limit again |
| **VT-SET-12** | differential | `find`, `scan` and `list_files` over seven indexes, one after another by the host's loop, against one index of all | D-J2 cut by top folder | The same places, **compared as sets,** and the same totals; for `scan` and `list_files` also the same order. Left out: a `find` whose word ends in `*` and meets the limit of 1,000 words in the one large index |
| **VT-TIME-05** | time | Seven parts against one | D-PROSE 24,000, five-run rule | Median under 1.30 times |
| **VT-PHONE-05** | device | Three libraries on one phone, one question | the test app | Memory under the sum the host set; time reported |

## F1. The switch

- **First:** VD-11, VD-12.
- **Data and machines:** D-J2, D-TEXT, D-PROSE; Mac and x86-64.
- **Measure:** Bytes that differ between settings: 0. `off` against the release before: no cell of the five-run rule fails. *Stop:* a difference nobody can explain within the task: that level goes.
- **Who:** Builder: equality script. Tester: a kernel made wrong on purpose, a feature that lies.
- **Phone again:** Yes: VT-MACH-01 on both phones.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-MACH-01** | equal bits | `adapt_equal.py`: `off`, `static`, `measured` and each level forced; questions, builds, updates | D-J2, D-TEXT, D-PROSE 12,000, D-VEC | Every byte equal |
| **VT-MACH-02** | time | `off` against the release before | D-TIMING, five-run rule | No cell fails |
| **VT-MACH-03** | unit | The report names each kernel's level and reason; a faked feature and a kernel made wrong on purpose | a test build | The wrong kernel is out with `failed_check`, answers right |

## F2. First kernels

- **First:** F1; VD-58 for the vector kernel.
- **Data and machines:** One iPhone, one Android phone, one x86-64 server.
- **Measure:** Median of one named class, `static` against `off`, five runs in turns: at least 10 % lower on one real device. *Stop:* on none: keep switch and report, drop the rest.
- **Who:** Builder: a million inputs a kernel. Tester: other seeds, all alignments, gain on the Mac. Phones: the orchestrator.
- **Phone again:** **Yes: VT-MACH-05**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-MACH-04** | property | Each kernel at each level against the plain one | 1 million random inputs a kernel and level | Bits equal |
| **VT-MACH-05** | time | `off` against `static` on one named class | iPhone or Android phone; or a server; `adapt_gain.py` | At least 10 % on one class on one real device |

## F3. Threads

- **First:** F1, B3; for sets E2.
- **Data and machines:** D-PROSE 12,000 and 24,000; Mac with at least 8 cores.
- **Measure:** Files and answers that differ between 1 and 16 threads: 0. Highest memory: within the budget given. *Stop:* memory over it.
- **Who:** Builder: equality. Tester: thread checker, odd numbers of threads, a machine under load.
- **Phone again:** Yes: VT-PHONE-01 with 2 threads.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-MACH-06** | equal bits | 1, 2, 3, 8 and 16 threads: build, `scan`, several indexes | D-PROSE 12,000; D-J2 in 7 parts | Files and answers equal byte for byte |
| **VT-MACH-07** | time | Highest memory with 1, 2 and 8 threads under one budget | D-PROSE 24,000 | Within the budget |

## G1. Several segments read

- **First:** The trigger of [part g](../design/small-writes.md) has come; E1, B2.
- **Data and machines:** D-J2, D-PROSE 12,000.
- **Measure:** Answers of 1, 3 and 8 segments that differ: 0. *Stop:* one.
- **Who:** Builder: equality. Tester: files that move between segments.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-SEG-01** | differential | An index of 1, 3 and 8 segments against one segment | D-J2, D-PROSE 12,000 | Answers equal byte for byte |

## G2. Removal marks and corrections

- **First:** G1.
- **Data and machines:** D-PROSE 12,000, 1,000 random changes.
- **Measure:** Differences from a fresh index at ten check points: 0. *Stop:* one that a correction explains only by its drift.
- **Who:** Builder: the changes. Tester: another seed, large files replaced often.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-SEG-02** | differential | 1,000 random changes, against a fresh index after each hundred | D-PROSE 12,000 | All answers equal, bits too |

## G3. Merging segments

- **First:** G2.
- **Data and machines:** As G2.
- **Measure:** Mixed states after a kill at each step of a merge: 0. *Stop:* one.
- **Who:** Builder: kills. Tester: kills of his own, readers beside it.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-SEG-03** | crash | Merging: a kill at each step, readers beside it, over 16 segments | made in the tests | Old set or new; answers the same before and after |

## G4. A month of small changes

- **First:** G3; D-MONTH's maker.
- **Data and machines:** D-MONTH at 100,000; D-PHONE.
- **Measure:** One change under 1 MB and found within 100 ms (p95); bytes written for each byte changed over the month under 10; search under 1.15 times one segment's. *Stop:* less than ten times less writing than before, or D-PHONE worse than after B2: then an option for servers.
- **Who:** Builder: the month. Tester: the month with another mix, D-PHONE.
- **Phone again:** **Yes: VT-PHONE-01**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-SEG-04** | soak | A month of changes in one run, on read files and on the phone shape | D-MONTH; D-PHONE | One change under 1 MB at 100,000 files, found within 100 ms; bytes written for each byte changed under 10; search at most 15 % slower; phone shape not worse than after B2 |

## H0. Routing measured on paper

- **First:** Nothing. No product code.
- **Data and machines:** D-ROUTE; one Mac.
- **Measure:** Parts left after safe skipping, median and p90, for 100, 1,000 and 10,000 parts; recall at 1, 5 and 20 % asked, with bootstrap spread. **It has a warning line and no bar:** more than half the parts left at 1,000, for questions with a required word, means that cards are not worth building.
- **Who:** Builder: writes and runs the script. Tester: runs it on a second collection.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-NET-01** | scale | How many parts remain after safe skipping; recall when only the likeliest 1, 5, 20 % are asked | D-ROUTE cut by owner in 100, 1,000, 10,000 | Numbers with spread, for both kinds of question. They decide phase 7; the bar for "half saved" is the design's |
| **VT-NET-02** | review | A trial on paper with the host app's own code: who wakes, who carries, who proves | the app's source | A list of what falls on the host, answered line by line |

## H1. Node and simulator

- **First:** E2, VD-59; the simulator ([to build](to-build.md)); H0's numbers.
- **Data and machines:** D-SIM; one machine.
- **Measure:** Questions with a wrong sum of coverage: 0 of 10,000. Lists that differ from one sort over what answered: 0. *Stop:* events that cannot be repeated from their seed.
- **Who:** Builder: node and vectors. Tester: writes the faults the simulator throws, not the builder; fuzzing.
- **Phone again:** Library bytes only: VT-PHONE-01.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-NET-03** | vectors | The engine against the kinds `message`, `fetch` and `children`; both ways of writing | D-VEC, 156 vectors | All equal, refusals in the order of SPEC-MSG-08 |
| **VT-NET-04** | fuzz | Random and mutated bytes to every reader of a message | the message vectors as seeds; 10 million inputs or 8 hours | A code of part 8 or a right reading; work bounded; no crash |
| **VT-NET-05** | simulator | 10,000 questions at 2 to 1,000 nodes with delay, loss, doubles, disorder, crash, old cards, late cancels, **an answer that names another plan**; **a hedge:** one partition asked of a second copy, both answers arrive, exactly one is taken and the other dropped and counted | D-SIM, seeds kept | Every sum of coverage right; no partition twice; each list equal to one sort over what answered; no hit of the answer to another plan. By the log of events, in trees of three levels and more: **each child's `time_ms` lower than what its parent had left,** and no question sent with 0 |
| **VT-NET-06** | simulator | The same events twice; the same events in 32 orders | 100 runs of D-SIM | Same events: same actions, byte for byte |
| **VT-NET-23** | simulator | What a node writes, counts and sends about questions; and twenty planted faults traced by [asking again](../design/seeing-inside.md) | 10,000 questions with rare made-up words, tracing on | No word, key or plan id in any output; the right node named in twenty of twenty |
| **VT-NET-24** | unit | One message of each kind, refused by an instance that gives no reason beyond the code | made messages, through the engine's writer and reader | The refusal is valid, carries the code and an empty reason, and the asker counts its partitions as `refused` |
| **VT-NET-25** | unit | The project's own small test host is offered a connection without encryption, one whose other end is not proved, and a good one; what it writes to each is recorded | two processes on one machine | No byte of a question, a right or an id on the first two; the message whole on the third. A host of somebody else runs the same test |
| **VT-NET-07** | scale | One question to a million invented leaves, **with the check of the right taken out in the test build,** since no right can name more than 1,000 | D-SIM, one machine | Ends; coverage right; memory for each open question within its bound. It says nothing of time in a real network, **nor that such a question may be asked** (VQ-311) |

## H2. Rights and cards

- **First:** H1; VD-05, VD-06; the table of [part 9](../spec/09-rights-ownership-freshness.md): what a right must say for each message. With a stand-in for signatures until VQ-109 is answered.
- **Data and machines:** D-SIM with hostile nodes.
- **Measure:** Documents of another's right in any answer: 0 of 10,000 questions with each of six faults of a right. *Stop:* one.
- **Who:** Builder: rights, cards. Tester: the lying nodes.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-NET-08** | rights | Rights that ended, name another plan, another receiver, another person; a merger with more rights than its asker; a reused right; a member that was removed, or whose key was taken back, with a right that is otherwise good | D-SIM with hostile nodes | Each refused by its code, **in every message that carries a right**: `search`, `fetch`, `words`, `cards`, `changes`; no document of another's right in any answer |
| **VT-NET-09** | rights | Word counts for each asker against counts over only what he may see | 200 made folders, two labels on one document; an owner's declared list of labels, and a document that needs one outside it | Equal; the document is refused at the write until the list is changed, and a list never follows from the documents; and what a card of rare words tells, listed for the reviewer |
| **VT-NET-10** | property | Skipping by card against asking everyone | 10,000 questions with a required word, cards fresh and old | No result lost with fresh cards; with old ones, `no_as_of_cards` and never `no` |
| **VT-NET-11** | simulator | Nodes that lie: made-up scores, dropped results, false counts, false cards, answers for others' partitions; one part counted twice and another left out, with sums that fit | D-SIM, one liar in ten | What a rule can catch is caught and marked; what it cannot is written down for each lie. The last one is **not** caught by the messages as they are (VQ-310) |

## H3. A circle of own devices

- **First:** H2; a host app that carries messages; a limit for battery and bytes; keys chosen (VQ-109).
- **Data and machines:** Two to ten real devices, a week.
- **Measure:** Wrong coverage: 0 of 10,000 questions with devices switched off at random. Battery and bytes for a day: under the maintainer's limit, **not yet exact: he has set none**. *Stop:* the limit cannot be kept: then only the helper answers.
- **Who:** Builder: in the simulator only. Tester: writes the run book. **Devices: the orchestrator and the maintainer.** Security: someone from outside.
- **Phone again:** **Yes: VT-NET-12, VT-NET-14**.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-NET-12** | real machines | 10,000 questions to two to ten own devices, switched off at random | real devices, the host app | No wrong coverage; all awake: equal to one index; a stranger gets a refusal and nothing else |
| **VT-NET-13** | property | Copies: changes out of order, twice, damaged, of an old term; erase **with an older generation kept, and with a handle open on it**; `keep_until` passed; a device back after months, **stopped and started again without contact** | made in the tests, a clock that can be set; and the kind `erase`, D-VEC, 4 vectors | Copy equals owner or says what it lacks; `done` only when neither a file nor an open handle gives the text, `pending` with the right reason until then; the age `null` after the restart and `too_old` for every demand; an old term refused. *The erase half cannot run before the store can end a kept generation (F-110)* |
| **VT-NET-14** | device | Battery and bytes for a day of answering | one iPhone, one Android phone, a week | Under the limit the maintainer sets. Not yet exact: he has set none |
| **VT-NET-15** | review | Security review of transport, keys, membership and log content, by someone from outside | the host's code | No open finding rated high |

## H4. A thousand managed instances

- **First:** H3; H0 with a good outcome or VD-23's "all asked"; 20 machines.
- **Data and machines:** 1,000 processes on at least 20 machines. **The project does not have them**.
- **Measure:** Count of the missing right in 1,000 of 1,000 questions; processor time on each device within twice the arithmetic. *Stop:* beyond twice, not explained.
- **Who:** Builder: scripts. Tester: kills and old maps, in the simulator first.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-NET-16** | real machines | One question to 1,000 instances on real machines, in trees **whose mergers are among the 1,000**, for a right names no more; the asker is the 1,001st and names itself nowhere. Then all answers at one merger at once | 1,000 processes on at least 20 machines | Right count of the missing; work on each device within twice the arithmetic; bytes in flight at the merger under its bound. A 1,001st receiver is refused before anything is sent |
| **VT-NET-17** | simulator | Old maps: work handed round in a circle, one partition under two parents, a merger that dies; an asker whose map may lack members | D-SIM | `no_depth` or the right state; no partition counted twice; `map_complete` false, and the test host then shows no share of the whole |

## H5. A fleet

- **First:** H4; G4; VD-13; a realm service.
- **Data and machines:** As H4, for 24 hours.
- **Measure:** Confirmed writes lost: 0. Leaves asked with ten times the data: within 20 %, for questions with a required word. *Stop:* it grows with the data (F-47): the product is then a network of a stated size.
- **Who:** As H4; someone who runs systems at night.
- **Phone again:** No.

| Test | Layer | What is done | Data | Pass mark |
| --- | --- | --- | --- | --- |
| **VT-NET-18** | real machines | 1 % of 1,000 instances killed at any time, with writes going on | as VT-NET-16, 24 hours | Coverage right; p99 within the budget; no confirmed write lost |
| **VT-NET-19** | real machines | Leaves asked as the data grows tenfold | D-ROUTE, 1 and 10 parts of it | Flat within 20 % for questions with a required word; recall reported for the others |
| **VT-NET-20** | simulator | Overload, a popular partition, hedges, everybody waking at once; then on the real machines | D-SIM at twice the load it can bear | Background work refused first; hedges under 5 %; it recovers within a minute of the load's end |
| **VT-NET-21** | compatibility | Two versions side by side during each move of a realm | this release and the last | Never a silent loss: `mismatch` counted where one cannot |
| **VT-NET-22** | simulator | Owner back after a pause, two owners with one term, a split network, wild clocks, an instance restored from a backup beside the living one | D-SIM | Lower term refused; equal terms marked as in conflict; no lost confirmed write |

## H6. Other realms

- **First:** Two independent parties who ask for it.
- **Data and machines:** None.
- **Measure:** No test is planned, for nothing is designed. *Stop* is the default.
- **Who:** None.
- **Phone again:** No.

No test id is defined for this step.

## Weakest point, by its author

The bars that are not in the design were set at a desk: ten million inputs, 95 % agreement, 7.5 MB for B2, a minute to recover. They are there so that a step can fail, and none has been tried on real spread. Two steps rest on numbers the project may not reach: C2 needs a gain of about ten points, since 160 cases show no smaller one; and all of H4 and H5 needs machines nobody has. And a tester of the same family of models as the builder shares some of his blind spots; planted faults help against that only as far as someone thinks of the right fault.
