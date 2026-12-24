# The test plan

**Status: Proposed. A plan nobody has run.** Written for S8-T4 on 23 December 2026, from the [draft specification](../spec/README.md), the [design](../design/README.md) and the tests the repository has today, which were read and not run. Twelve of its tests run today and are marked so; all others wait for their step.

## What it answers

| Question | File |
| --- | --- |
| How is each step tested, by whom, on what, and when do we stop? | [By step](by-step.md): every test id is defined there |
| Which test holds each rule of the specification? | [By rule](by-rule.md) |
| Which test would catch each known failure? | [By failure](by-failure.md) |
| What shows that we keep the principles, the invariants, and that a decision was wrong? | [By principle](by-principle.md) |
| Which texts, questions and judgements are used, and which are missing? | [Data](data.md) |
| Which test tools must be built first? | [To build](to-build.md) |
| What can no test here show? | [Not testable yet](not-testable-yet.md) |

A small check, `tests/test_vision_traceability.py`, fails when a rule, a failure or a step is missing from these tables or stands there twice. It sees that a row is there. Whether the test in it is a good one, only a reader sees.

## Four rules of this plan

1. **A measure is a number, a set and a method.** Where one is missing the text says *not yet exact* and what is missing.
2. **Numbers have two sources.** The bars of the steps are the design's ([order](../design/order.md)); the others, such as how many random draws, how many hours, or how far two readers must agree, are proposals of this plan. A step's task may change them before the first run, not after it.
3. **A test that never failed is not trusted.** Each new kind of test is first shown a planted fault.
4. **A bar is moved by the maintainer only**, in writing, with the old bar, the new one and the reason. A builder or tester who misses it reports the miss.

## The layers

Each layer finds what the ones above it cannot.

| Layer | Finds | What the repository has | What is missing |
| --- | --- | --- | --- |
| **Unit** | A part that does not do what its text says; refusals | Zig tests beside the code and in `zig/src/tests/`; about seventy Python files in `tests/` | The parts of each new step |
| **Property** | Cases nobody thought of. A slow, plain way stands beside: a sort, a walk, exact fractions | Random profile filters (`test_profile_random.py`), random text for composed letters, random trees in the vectors' own test | Makers of random plans, indexes and catalogues for the engine |
| **Spec vectors** | Text, model and engine that say three things | 519 vectors, run against the Python model on every push | **The engine has never seen one.** The runner is drawn below |
| **Differential** | A change nobody meant | Engine against Python by goldens (words, cutters, scores, titles, near words); update against fresh build; answers of two builds, compared by hand in tasks | One comparer on `main` for whole answers and for the bytes of an index |
| **Format and compatibility** | A folder that cannot be opened, or is opened and misread | Folders of five older formats are read and updated | The other direction as a kept test: *older library, newer folder*, which must refuse, open read-only or write, by the class of each section |
| **Crash and publish** | A state neither old nor new | Faults at the syncs and renames of today's publish, killed writers, a full folder | The same at every step once files are kept over generations |
| **Fuzzing** | A crash or a read outside by a damaged file or a hostile message | Hand-made bad inputs | **No fuzzer at all.** Everything read from disk or from a message needs one |
| **Rights** | A trace of something hidden | Results, counts and statistics on one index, all operations | Coverage, digests, cards, sets of indexes; and time, as far as it can be measured |
| **Quality** | Worse answers with green tests | Three sets of 290, 181 and 58 cases; WANDS partly | Held-out evidence cases, paraphrases, misspellings; see [data](data.md) |
| **Time and memory** | A slower or heavier engine | The five-run rule, 203 measured cells, memory tests | Pressure tests for trimming; a month of changes |
| **Devices** | What a Mac cannot show | The host app, the Android build in the checks | A repeatable measure of the four phone figures |
| **Equal bits** | A machine, a build mode or a switch that changes an answer | Suites on macOS arm64 and Linux x86-64, Debug and release | A digest over bits, compared across targets; the comparison of `off`, `static` and `measured` |
| **Several indexes in one process** | A ranking that depends on how data was cut | Nothing | A tool that cuts one set in 1, 2, 7, 50 |
| **The network without a network** | Wrong counting under trouble | The model's random trees | The simulator, below |
| **Real machines** | What no simulator knows | Nothing | Devices, then a fleet. See [not testable yet](not-testable-yet.md) |
| **Scale and long runs** | What grows, leaks or drifts | Nothing that runs for hours | An eight-hour run, a month pressed into one run |
| **Review** | Duties that are not behaviour | Second readings | One from outside, for the rules on rights and for security |

## How the vectors reach the engine

The model already runs them. For the engine a **runner** is drawn here and built with A1, A2, A3, E1, E2 and H1, piece by piece:

- A Zig test program, not part of the library. It reads the files in `spec/vectors/`, and sends each vector by its *kind* to one function: a word's part, a leaf over a small invented index, a join, a state, a message.
- Numbers travel as hexadecimal binary32, and are compared as bits. There is no tolerance to set.
- For each kind it says *passed*, *failed* or *not claimed*. **"Not claimed" is printed with the step that will bring it, and the check fails if a kind is not claimed after that step.** So nothing is skipped in silence.
- Until messages exist (H1) the runner turns the vector's plan into the engine's own structure itself. That turning is a place for faults of its own; from H1 on the engine's reader does it, and the runner's is dropped.

## Quality: what a gate is

- **A gate** is a bar in a file of the repository, by slice, that makes a check fail. Today only the 290 questions have one (`baseline.json`). The other sets give scores that a tester compares, question by question.
- **Held out** means: chosen by a rule before anyone looks, named by id only, its outcome in no file, commit or report; run at the end of an attempt, by the tester, and counted. The project's evidence cases are held out by such a rule but were written by one builder, so they are not *blind*.
- **Measures:** for finding files, first place and reciprocal rank; for evidence, the share of cases whose every fact lies inside the byte budget (recall) and the share of the pack's bytes that lie in marked lines (precision, reported and not gated); for goods, nDCG@10.
- **Comparison** is always between two answers to the same question, with a paired interval. An average over questions hides which ones were lost, so lost ones are listed by id, held-out ones only as a count.
- **How small a gain can be seen:** with 160 cases about ten points. A smaller gain may be real and will not be seen. "Not worse" is always "not worse by more than …", with the number: ten points at 160 cases, and three would need about 1,740 ([arithmetic](data.md#d-evid-in-detail)).

## Time: how it is measured

The project's rule for its machines stays: paired builds, alternating orders written down before the first run, a quiet machine, a control copy of `main`, the load recorded. No test in a check fails because of one time on a clock. A Mac's figure is never called a phone's; a phone's is given with device, system version and build.

## Phones: working definitions

Fixed here so that two readings mean one thing; to be changed after the first trial if they do not work ([VQ-301](../open-questions.md)). **Only the orchestrator touches a device.** Nothing below has been tried.

| Word | Meaning |
| --- | --- |
| **The two devices** | "The family iPhone" and "the Android phone". No model, name or serial number stands in any file; the version of the system may |
| **Build** | Release build of the app, with the library under test and with the one before it, installed in turns |
| **Library bytes** | Size of the library's file inside the built app, for arm64, stripped. No phone needed |
| **Open** | Time of `ss_open` as the app's clock sees it, in a process just started |
| **Cold first question** | The first question after **the app's process was ended, started again, and the index opened.** The system may still hold the files in memory. So it is cold for the engine and not for the storage; the first run after the phone itself was started is written down apart, once |
| **Memory** | The platform's own figure for the app's process. iPhone: `phys_footprint` of `task_info` (`TASK_VM_INFO`), and its peak. Android: total PSS of `Debug.MemoryInfo`, read 20 times a second while the work runs, the largest taken. **The two are not compared with each other,** nor with a Mac's |
| **When memory is read** | Before open, after open, after the first question, after twenty questions, after `ss_trim` |
| **Figure** | Ten runs; the median, the smallest and the largest, **all three shown for both builds** |
| **Pass mark, if a step gives none** | Open, highest memory and cold first question: **the new median is not above the old median by more than a share fixed before the first run**, on the same phone and the same day, old and new in turns. The working assumption is a tenth ([VD-96](../decisions.md)). Library bytes are exact and need no share: they are reported, and judged where a step gives a bar. An old build measured last month does not count |
| **Can the phone tell?** | Once for each phone, before the first step: the old build against itself, ten runs and ten. If those two medians lie further apart than the share, the phone cannot show it. The figure is then reported as *cannot tell*, and never as passed |
| **Index** | D-PHONE, made on a Mac and copied into the test app. The family's own index is never measured for a file in this repository |

**What the app must be able to report,** a tool to build (TB-06): a hidden page of the test app that runs a named list, *open, first question, twenty questions, update, trim*, reads clock and memory at the points above, checks the answers' digest (TB-05), and shows the figures as text to be copied by hand. It sends nothing, and writes neither question nor path. To end and start the process ten times is work by hand, or by the developer tools of each platform.

**Which step asks for what.** This table is the only one that says so; the [order of work](../design/order.md) and each step's line "Phone again" follow it.

| Step | On the phones | Pass mark |
| --- | --- | --- |
| A2 | Four figures; digest of bits | As above; digests equal |
| B1 | Four figures; update by the new library over an old index; the old app put back | As above; [moving an index](../design/moving-an-index.md) as written |
| B2 | Four figures; bytes written by an update that touches waiting entries only | As above; under 7.5 MB |
| B3 | Four figures; memory after `ss_trim` | Within 2 MiB of a fresh handle |
| C2 | Four figures; time of one pack | As above; the pack's time reported, no bar yet |
| C4 | Four figures; one question with a vector at 10,000 passages | As above; reported |
| D1, D3 | Four figures on an index **of files** | Library under 1.33 times C3's; the rest as above |
| E2 | Three indexes, one question | Memory under the sum given to `ss_set_open` |
| F1, F2, F3 | Report and digest; the gain on one class; four figures with 2 threads | Digests equal; 10 % on one class on one device |
| G4 | Four figures after a month of changes | As above |
| H1 | Library bytes with and without `net/` | reported |
| H3 | A circle of own devices; battery for a day | In its task, when it is cut |
| A0, A1, A3, C0, C1, C3, D0, D2, D4 to D7, E1, G1 to G3, H0, H2, H4 to H6 | nothing beyond library bytes, from the build | |

## The network without a network

**The simulator** is one process. Each node is the real engine code, which takes *events* and gives *actions* and opens no connection itself ([instance among others](../design/instance-among-others.md)). The simulator owns the clock and the messages. From one seed it draws delay, loss, doubles, disorder, crashes, slow nodes, lying nodes, and clocks that disagree. The same seed gives the same run.

| It can show | It cannot show |
| --- | --- |
| That coverage is counted right in every order of events | How long a question takes; its delays are invented |
| That no list differs from one sort over what answered | What a radio, a battery or a sleeping phone does (F-78) |
| That a node refuses, stops, cancels and ends within its bounds | Packets lost when a hundred answers arrive at once (F-42) |
| What a liar can and cannot reach | How often anybody lies |
| Work and bytes for each node, by counting | That machines of different makers fail one at a time |

Then come real machines: first a few own devices, then a thousand instances, which the project does not have.

## Claims of scale, sorted by what could support them

| Support | Claims |
| --- | --- |
| **Arithmetic** (standing in the vision's texts) | Bytes at a merger, width of a tree, bytes a node at rest |
| **Simulation** | Counting stays right with a thousand nodes, and with a million invented leaves for one question (VT-NET-07) |
| **A measurement without a network** | How many parts must be asked (VT-NET-01). This is the main risk, F-47, and it is cheap to look at first |
| **Hardware nobody here has** | Every latency across machines, recovery, a fleet, "millions of instances" |

No sentence of this project may turn one of the first three into the fourth.

## What stands first

Before any product code of phase 1: the vector runner's first part, the comparer of answers on `main`, the digest of bits, and the held-out evidence set. They are sized in [to build](to-build.md).

## Weakest point, by its author

This plan was drawn by the same hand that joined specification and design, from reading. It can only test what those texts name; a fault in how they see the problem passes through all of it. Its strongest tests compare two programs, and in this project both were written by models of one family from one text: they can agree and be wrong together. A second program by a stranger, and answers judged by people who did not write the questions, would show more than another hundred rows here.
