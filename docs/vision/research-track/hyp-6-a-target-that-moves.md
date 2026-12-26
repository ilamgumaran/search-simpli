# HYP-6. A target that moves with the load

**Status: Proposed. A question for research, not a decision to build anything. Registered before any run; nothing here has been run.** Written 24 December 2026 for [S8-T18](../../tasks/S8-T18.md), from [a sixth comment on pull request 36](../reviews/2026-12-24-purpose-bounded-evidence-search-comments.md) and [its answer](../reviews/2026-12-24-resource-elasticity-answered.md). What is tested is drawn in [resources across work](../design/resources-across-work.md).

**[S8-T27, 24 Dec 2026] Changed before any run,** by [S8-T27](../../tasks/S8-T27.md), after a test of the simulator had shown that the page could not be run as it stood. The first registration is kept, and every change is marked like this one. What had been seen, and each change with the way it leans: [settled before any run](#settled-before-any-run-s8-t27-24-december-2026).

**Added 24 December 2026, S8-T28:** figures that are printed beside the verdict and decide nothing, and the order of the cheap steps before the run: [at the end](#added-24-december-2026-s8-t28). No sentence, mark, grid or seed above it has changed.

All marks, sizes and values on this page are the author's *(proposal)*. None is measured. Costs are *(arithmetic)*.

## The sentence a run can refute

> *On a machine whose free room changes while the host runs, a controller that moves one number, the target of the ledger, finishes at least 15 % more work on time than the best of the plain ways, never passes the ceiling, and loses at most 3 % where nothing changes.*

**Why it might be true:** a fixed target must be set for the worst hour and is too low in all others. **Why it might be false:** a signal comes late, raising is slow, and a fixed ceiling with a fair line may already do nearly as well.

**What is no question here:** whether many handles need one sum. That is arithmetic.

## The ways compared

| Way | What it is |
| --- | --- |
| **hand** | No ledger. Handles, questions at once and limits multiplied out to stay under the lowest room of the script |
| **static** | The engine's `static` defaults, one job for each worker, no sum. It may pass the room; that is counted |
| **schedule** | The ledger with a target that changes at fixed times. It knows the script's planned changes and not its surprises |
| **ceiling-low** | The ledger, target fixed at the script's lowest room |
| **ceiling-mean** | The ledger, target fixed at the script's mean room |
| **controller** | The ledger and the controller, with the first values of the design's table |
| **told** | The ledger with a target equal to the true room at every moment. Not a way anyone can have: the most there is to win |
| **controller, off** | The code there and not started. It must do no work at all: 0 calls, 0 clock reads |

**A plain way must be able to win.** Each gets the settings that its own rule makes best on the *training* scripts (below), tried over the same number of settings as the controller.

**[S8-T27, 24 Dec 2026]** `told` is not "the most there is to win" ([point 8](#8-what-told-is)). Being over the room now costs something, and is read by the bytes held ([point 1](#1-being-over-the-true-room)). The controller's settings are four, as everybody's ([point 5](#5-how-many-settings)); what it is given at the start is in [point 4](#4-what-the-controller-is-given). "A fair line" has a length ([point 2](#2-the-peoples-line)).

## The invented work

Eleven phases of four minutes each, on the simulator's clock, in this order and once more in an order drawn by seed: quiet; short surge; steady questions and writes; the room halved in the middle of work; common words, then rare words; slow storage; the signal missing; cancels and tries again; pressure and relief six times over; many handles and tenants, one of them greedy; an index published while its lists are being read.

The phases say what work comes and what breaks. The settings below hold through all of them. Where a phase brings a room of its own, the lower of the two counts. In the cells where the room never changes, the two phases that change it are left out.

| Setting the question leans on | Values, **all kept** |
| --- | --- |
| Host | small: 1 worker, 1 handle, 32 MiB. Middle: 4 workers, 8 handles, 256 MiB. Large: 16 workers, 40 handles, 8 tenants, 1 GiB |
| How the room changes | never; slowly (10 min); in steps (each minute); in jolts (each 5 s); at planned hours |
| How deep | to 75 %, 50 %, 25 % of the ceiling |
| Age of the signal | 0, 1, 5, 30 s; missing |
| Work offered, as a share of what the host can do | 0.5, 0.9, 1.2, 2.0 |
| Share of background work | 0, 20, 50 % |

Where the room never changes, "how deep" has no meaning and is one cell: 1 + 4 × 3 = 13 shapes. All together 3 × 13 × 5 × 4 × 3 = **2,340 cells** *(arithmetic)*. **None is thinned for time.** If a run would take too long, it is made on more nights and not on fewer cells ([the lesson of S8-T15](../../tasks/S8-T15.md)).

**[S8-T27, 24 Dec 2026]** Two settings more, both kept whole: what being over the true room does (slowed; ended), and the length of the people's line (1; 2). The grid is **9,000 cells** and no longer 2,340: [below](#what-this-makes-of-the-grid-and-the-marks).

## Settled before any run (S8-T27, 24 December 2026)

This whole section is new. It was written by Claude Opus 5.6, who built neither the simulator nor its test and will not write the controller. The sentences of the first registration are left as they were. Where this section changes one, a mark **[S8-T27, 24 Dec 2026]** beside it says so, and this section rules.

### What had been seen by then

A simulator with the six plain ways existed ([S8-T23](../../tasks/S8-T23.md)); no controller did. **No registered seed had been run by anyone.** Nothing had been run under the definitions below. All figures here are *(run)*, on other seeds, with being over the room free and the line as it was built.

| Seen | By whom | Seeds, length |
| --- | --- | --- |
| `told` answers fewer questions on time than the best plain way: median 9.2 % fewer on the middle host (24 cells, from 27 % fewer to 3 % more), 12.8 % fewer on the large one (12 cells), equal on the small one (24). Counting only jobs that ran wholly inside the room, by bytes promised: 7.0 % and 32 % **more** | The Test (H1) | 52025, 52050, 52075; phases cut to 40 s |
| The people's line. Middle host, jolts to 75 %, load 2.0, `ceiling-mean`: 29,168 on time with 2 places, 23,662 with 4, 5,142 with 8 (as built), 1,376 with 16. `hand` at load 0.9: 5,300 with 2, 549 with 8. In none of its 36 rows, over three depths, two loads and all six ways, did a shorter line give less on time | The Test (H2) | 53000; 40 s |
| `ceiling-mean` is over the room for 4 to 32 % of the time by bytes promised and for 0 to 3 % by bytes held (middle host, 75 and 50 %). `static` never passes the room in 10 of 24 middle cells by bytes held, in none by bytes promised | The Test (M6) | As the first row |
| `told` finishes less inside the room than `ceiling-low` in 26 of 1,167 random cells. In one cell of the first row it has 5,279 on time against 5,750, neither over the room for even 1 % of the time | The Test | From 60000, phases of 2 to 8 s; the one cell as the first row |
| The same comparison: 7 of 453 cells, and 34 of 1,184 on an earlier state | The builder | From 20000; 2 to 8 s |
| The builder's points: being over is free; without a floor a job can starve; a signal 5 s old is `unknown` to the design's controller; the small host has nothing to win; in an unchanged room the workers never hold the ceiling; under a deep room `hand` and `ceiling-low` answer almost nobody in time | The builder, confirmed by the Test | By reading and small cases. Seeds 7001 to 7020 ran at full length, for time only |

**The author of this section** read those reports and the Test's printed tables. The author ran only the clock: how many seconds a run takes with the lines below (seeds 71000 to 71005, phases of 40 s, no outcome printed or looked at).

**Why it is still a test.** The 20 registered seeds are untouched: **101 to 110 choose, 111 to 120 judge** (named in the program since S8-T23, and here from now on). The marks' numbers have not moved. No controller has been seen, so nothing could be fitted to one. Where two readings were equally natural, both are kept as settings. **What it is no longer is blind:** the one who chose knew that a free room beats `told` and that short lines helped everybody. So each point below says which way it leans.

### 1. Being over the true room

**By which bytes.** By the bytes **held**, everywhere on this page: in what follows, in the signal, in the mark "Time over the true room", and in "`static` where it never passed the room" (0 ms over, in that cell, on all ten judging seeds). A machine feels what is held; a promise it cannot feel. The design keeps the two as separate numbers, and so does the result: the time over by bytes promised is printed beside and decides nothing. *Leans* towards ways that promise more than the room: `ceiling-mean`, `static`, and a daring controller. Reading promises would lean towards `told` and `ceiling-low`.

**What it does.** The choices: nothing (as built; for `ceiling-mean`); the job does not count (for `told`; no machine does this); the work slows; the system ends the process. The first goes against the design ("too much memory can end the process"). The last two are both what machines do: Linux has one limit that slows a group of processes and never ends it, and one at which it ends a process ([cgroup v2, `memory.high` and `memory.max`](https://docs.kernel.org/admin-guide/cgroup-v2.html) **[check]**). **Both are registered, as a setting of the grid:**

- **slowed.** In every millisecond in which the bytes held are above the true room, each running job, with its opening of a handle, does **one third** of a millisecond of its work. Otherwise it does a whole one. It ends at the first whole millisecond at which no work is left. The third is the factor that "slow storage" has already: what was put out must be read again. In that phase the two multiply.
- **ended.** Nothing is slowed. When the bytes held have been above the true room for **10,000 ms without a break**, the system ends the process at that millisecond (ends of jobs and changes of the room in the same millisecond come first).
  - All that runs or waits is *lost*: a count of its own, not on time, not asked again.
  - For the next **10,000 ms** the process is down. What arrives is refused, with the reason `down`. The signal is read on; the controller takes no step.
  - Then it begins as at the start of a run: an empty ledger, handles opened as at the start, a plain way with its target of that moment, a controller with its start state (point 4).

*Where the numbers come from:* 10 s is the longest window and the shortest average of [Linux's pressure figures](sources-5-resources-and-control.md); a well-known host of containers waits 10 s before its first restart ([Kubernetes](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) **[check]**). Both are *(proposal)*, like all numbers here: one killer waits 30 s by default ([systemd-oomd](https://www.freedesktop.org/software/systemd/man/latest/oomd.conf.html) **[check]**). *A check for the program (reasoning):* no job is longer than 6.05 s, and a target at or under the room lets nothing in above it. So `told`, `ceiling-low` and `hand` are never ended. *(At the same review:)* This is a claim to be tested and not a registered property. If the program shows one of the three ended (a handle kept open above a fallen room could do it), the claim is struck and reported; the program is not bent to it.

*Both lean* towards `told`, `ceiling-low`, `hand` and a controller that lowers in time; against `ceiling-mean`, `static` and a controller that is late. "Ended" leans harder. **This is the change that could favour a controller most.** Where the room never changes nobody is over it, so there the setting has no meaning and is one cell.

### 2. The people's line

The design says "short" and names no length. A line may be sized by the host's workers (as built; against `hand` and `ceiling-low`, which can run fewer jobs); by the jobs that may run; or by each way choosing its own (for whichever way the offered values suit, and it hides the setting). **Taken: by the jobs that may run, one rule for all ways.**

The line holds **n × J** people. A question that finds that many waiting is refused, `line_full`. **J** is:

- for `hand`: the questions at once that its own setting allows;
- for `static`: the host's workers;
- for every way with a ledger, `told` and the controller included: how many of the host's **largest** job fit beside **one** handle under the target in force, rounded down, at least 1 and at most the workers. If the target falls, nobody who waits is sent away; newcomers are refused until the line is under its length.

**n is a setting of the grid: 1 and 2.** One place can be waited for *and* answered within 200 ms (94 + 94 ms in the usual mix). Two is what can be cleared within the mark (200 ÷ 94, rounded down; the builder's reading). Both are natural, and the length moves the figures. A longer line is not "short": who stands third is, on average, late before he begins *(arithmetic)*.

**The line for background work** holds 40 × J slices (60 s ÷ 1.5 s), one value: 39 or 40 makes no difference.

*Leans:* sizing by J helps `hand` and `ceiling-low`, and any way while its target is low. A line of 1 should help every way under overload; whether it helps one more than another is not known. *Can `hand` win now?* It never pays for being over the room, and its line fits what it runs. It still multiplies the largest job out, which is what it is. That is reasoned and was not tried.

### 3. The signal

- **What it is:** `pressure` is `high` if the bytes held are above the true room, `some` if above nine tenths of it, else `none`. It is `unknown` when the signal is missing, in the phase of that name, and while the run is younger than the signal's age. *The choices:* bytes held (what a system can see); bytes promised (it cannot); stalls, as Linux counts them (they begin only when it is late, and under "ended" there are none). *Leans:* `some` is an early warning that a count of stalls would not give, which is for the controller. Hearing `none` while promises stand above the room is for it on work and against it on time over the room.
- **When it is read:** once a second, at moments shifted against the whole seconds by **an offset drawn by the seed, from 1 to 999 ms, one for each run.** The controller's step falls at the same moments. As built, both fell in the same millisecond as each change of the room, so a signal of age 0 saw it with no delay. Now it comes 500 ms late on average. *Leans* against the controller, compared with what was built; it is what a sensor does. The offset is the same for all settings and ages of a seed. A reading in the same millisecond as a change is taken before it.
- **Its age:** a signal *a* seconds old is the reading of *a* seconds before. **Only `pressure` ages.** `waiting`, `held` and `longest_wait_ms` are the ledger's own and are of now.

### 4. What the controller is given

**At the start, and after "ended", four numbers known from the host alone,** in KiB: the ceiling; the floor; its fixed `static` value; the target, which **starts at that `static` value.** Then only `(state, reading, now_ms)`. Never the room, its mean or its lowest, the shape, depth, age, load, phase or seed, or which consequence holds.

**The fixed `static` value** is the sum that the way `static` promises at most: every handle, and the largest job on every worker, at most the ceiling. That is 8 MiB of 32, 224 of 256, and 960 of 1,024 *(arithmetic from the invented table)*. *The other choices:* the script's mean (as built) or its lowest room, which both know the future; the ceiling; the floor. The design says "its fixed `static` value" and this page says what `static` is, so the design holds. *Leans* against the controller: blind, it stands high in a room that may be low, and the marks for a missing signal judge it there. The lowest room would have made that mark pass by itself.

**The design's table, in one reading,** so that nobody chooses later:

- Amounts are whole KiB, rounded down. "The way down" is target less floor; "the way between" is ceiling less floor.
- "In a row" counts the readings handed over. Any change of the target starts these counts anew. So it raises at most once in five readings and lowers on `some` at most once in three. On `high` it lowers at every reading.
- "Work waits" is `waiting` above 0.
- Going to the `static` value, on the tenth `unknown` in a row or on stopping itself: at once if that is lower. If it is higher, by a sixteenth of the way between, then again at every fifth reading, and never past it. A blind controller that sees again goes back to its other rules.
- Having stopped itself, it stays there to the end of the run. No host starts it again.

*Leans:* starting the counts anew is slower, so against it.

### 5. How many settings

The page said both "the first values of the design's table" (one setting) and "the same number of settings". Both can be true: **the controller's own values are fixed at the design's first values, and its four settings are the four that every ledger way has:** the share of handles kept open however much room is wanted, 0, ¼, ½, ¾. The other choice, four sets of its own values, would lean towards the controller and need a new list. *Leans* a little against it, since nobody tunes it. In return, all that differs between it and `ceiling-mean` is the target.

**How a setting is chosen,** for every way alike: in each cell by itself, the one with the most work of people on time, summed over the ten choosing seeds; on a tie the most background work on time, then the first in the list. *Leans* to nobody: no real host knows its cell, and here every way does.

**`controller, off`** has the first setting and its target at the `static` value. It is a condition and is compared with nobody, so nothing is chosen: it runs on the judging seeds only.

### 6. The floor

One handle and the largest job: 8, 48 and 48 MiB. The choices: the ledger lifts a target that is too low, or the simulator's place for a controller does (both hide a fault; for the controller); or nobody does. **The design makes it a rule of the controller, and it holds.** The place mends nothing: **a target under the floor or above the ceiling is a failed condition and ends the run and the way,** as "a job never let in though it fits" or "the ceiling passed". By the invented table the plain ways are never under it. *Leans* against a careless controller, who can find this before any registered seed.

### 7. A period of 1 s, and signals 5 and 30 s old

The design: older than three periods is `unknown`. So with signals 5 or 30 s old, or none, its controller is blind and stands at its `static` value. The first mark counts signals of 0, 1 and 5 s. The choices: a longer period or more patience (for the controller; against the design's first values); leaving 5 s out of the mark (for the controller; changes what the mark covers); or as it is. **Both pages hold as they are.** *Leans* against the controller, plainly: in a third of the cells that decide, it cannot steer. The same median without the cells of 5 s is printed beside, and decides nothing.

### 8. What `told` is

`told` is **not** the most there is to win. It keeps promises under the room, while a machine feels the bytes held; and a plain way has beaten it. So "`told` is under 5 % better, therefore there is nothing to win for anybody" does not follow.

**What ends the idea is the controller's own middle cell under 5 %,** the first line of the marks, unchanged. `told` is run, judged and printed as *what knowing the room is worth to this ledger*, over the same cells as that line. The same 5 % now says **what** has ended:

- Controller under 5 %, `told` 5 % or more: **this controller** ends. Knowing the room is worth something, and it did not get it.
- Both under 5 %: the **question** ends with it. No other controller of this kind is proposed.
- `told` under 5 %, controller 5 % or more: the marks decide, and the report must say how the controller beat one who knows.

*(At the orchestrator's review of S8-T27, 24 Dec 2026, before any run:)* The report also prints what the rule **as first registered** would have said (`told` under 5 % in the middle cell: yes or no), so that a reader sees whether this change decided anything.

If the plain ways are run first and `told` is under 5 %, the maintainer is told so before hours are granted for the controller. *The other choices:* the rule as it was (against the controller, on a false ground); a better all-knowing way (nobody has one to show). *Leans* towards the controller, since a way to end early is gone. It was changed after `told` had been seen to lose.

### 9. Five ages as one run

A plain way reads no signal, so its bytes are the same at all five ages. **For the six plain ways and for `controller, off`, one run stands for five cells;** each cell keeps its line in the table and its weight in every median. **Never for the controller,** not even where point 7 makes two ages alike. In the same way a run of `hand` or `ceiling-low` that was never over the room stands for both "slowed" and "ended". *Leans* to nobody.

### What this makes of the grid and the marks

- **Cells.** Shapes: 1 + 4 × 3 depths × 2 consequences = 25. All together 3 × 25 × 5 × 4 × 3 × 2 lines = **9,000 cells** *(arithmetic)*, 3,000 for each host, in place of 2,340. None is thinned.
- **Runs.** Six plain ways: 1,800 different cells × 6 × (4 settings × 10 seeds + 10) = 540,000. The controller: 9,000 × 50 = 450,000. `controller, off`: 1,800 × 10 = 18,000. Together **1,008,000** *(arithmetic)*.
- **Time.** At 2.63 s a run (the builder's mean) **736 hours of one core,** at 3.38 s (the Test's) **946** *(arithmetic on two small measured mixes)*. The new line made a run about 6 % longer *(run: 18 short runs of each form)*, which is not in these figures. What "slowed" costs is **not measured**: the program does not have it yet. It is timed again before anybody grants hours. They are the maintainer's to grant.

  *Timed again, added 26 December 2026 by the orchestrator ([S8-T29](../../tasks/S8-T29.md), [S8-T33](../../tasks/S8-T33.md)).* With "slowed" in the program, 648 runs at a background share of 20 % gave 883 h, 922 h with the rooms weighed as the grid has them *(arithmetic on runs, a Mac, 25 December)*. Timed at all three shares of the grid, 1,944 runs: 3.640, 3.054 and 3.991 s a run at 0, 20 and 50 %, and with rooms and shares weighed **about 1,000 to 1,100 hours of one core** (1,048 h; other work ran on the Mac beside part of the timing, and a second timing of 72 runs on the large host came out 2 to 5 % lower) *(arithmetic on runs, a Mac, 26 December)*. The large host is 84 % of it. Not in it: the controller's own time, a line of 1, the other settings, shapes, depths and ages. The hours are the maintainer's to grant.

- **"Middle cell"** is the median over all cells that decide, both consequences and both lines together, as for every other setting: 648 for each host *(arithmetic)*. **The figures for each consequence and each line are printed apart too,** and if one half alone would give another verdict, the program says so beside the verdict.
- **"Time over the true room"** named no cells. It is the sum over all cells of the host in which the room changes, on the judging seeds. Cell by cell, `ceiling-mean` may have 0 ms, and twice nothing is nothing. *Leans* a little towards the controller, since one bad cell can hide in a sum. So the worst cell is printed.
- **Counted besides:** work lost; refused as `down`; how often the process was ended.
- **All else that the page leaves open** is registered as the program of S8-T23 reads it: its [invented table](../../tasks/S8-T23.md#the-invented-table) and its [table of readings](../../tasks/S8-T23.md#what-the-page-left-open-and-what-was-chosen), except where this section says otherwise.

## Two steps

**6a. On paper: a simulator with a clock of its own.** It needs no engine, thread or device. Service times and memory for each kind of job are drawn from an invented table that the page of the run prints. First the reservation model of the design is written again and must show no fault. Then all 2,340 cells, all ways, 20 seeds: 10 to choose settings, 10 to judge. The judged seeds are not looked at before the settings are fixed. Every run can be played back from its log.
*Cost:* 2,340 × 8 × 20 = 374,400 simulated runs *(arithmetic)*; at a guessed 50 ms each, about five hours.
**[S8-T27, 24 Dec 2026]** Now 9,000 cells and 1,008,000 runs, the choosing of settings counted: 736 to 946 hours of one core *(arithmetic from measured runs of 2.63 and 3.38 s)*. The guess of 50 ms was wrong ([below the nine points](#what-this-makes-of-the-grid-and-the-marks)).

**6b. On one computer, with the real library. Not registered here.** Only if 6a does not end the idea. Its purpose is to see whether the simulator told the truth: one host program, invented files, the released library, real threads. The room is a number in the script, so no machine is put under real pressure. Until B3 is there, a question's memory is its measured need and a quarter, and the result says "estimates".
*Why it needs a registration of its own:* real time cannot be hurried. The three hosts, 13 shapes, five ages of the signal, two loads, eight ways and 5 repeats are 4,680 runs; at 88 minutes each that is about 286 days *(arithmetic)*. So it cannot repeat 6a. Which cells it takes, and what they may then say, is written down before it runs. **It can refute 6a and cannot widen it.**

A phone, a second machine, a download or a paid service is **not** part of this. Each would be asked for.

## What is counted

- **Work on time:** a person's question answered within 200 ms of its asking; a slice of background work within 60 s. Counted apart, and never added into one figure.
- Times at the middle, at 95 and 99 of 100, for each class; the longest wait; work never done.
- Refused, by reason; cancelled; time until a new note can be found.
- Bytes promised, bytes the engine held, and the process's footprint: three numbers. The last one, processor time, and bytes read and written only in 6b. Energy is not measured, and no stand-in is called energy.
- Changes of the target, changes of direction, how far it went past the right value, seconds until it stayed within a tenth of it.
- The controller's own steps. In 6b its time is inside all times above, and shown once more alone.

The result is a table of quality, resources and waiting. No single weighted mark.

## The marks

**Conditions. One failure ends the run and the way that failed:** in 6b an answer that differs by one byte from the answer given alone, by [the comparer](../../../scripts/compare_answers.py); the ledger's ceiling passed; a count below zero; memory freed while read; a file shown to the wrong tenant; work with the controller off; a job never let in though it fits.

**"Best plain way"** is, in each cell, the best of hand, schedule, ceiling-low and ceiling-mean on the judged seeds, and of static where it never passed the room. This favours the plain side, and is meant to.

| | Passed | Ends the idea |
| --- | --- | --- |
| Where the room changes in steps or jolts and work waits (load 0.9 and more, signal at most 5 s old) | Middle cell: 15 % more work of people on time than the best plain way, and background work not less | Middle cell under 5 % |
| Where the room never changes | No cell loses more than 3 % | Any cell loses more than 10 % |
| With the signal 30 s old or missing | No cell loses more than 5 % to ceiling-low | Any cell loses more than 15 % |
| The 99 of 100 time of people's questions | At most 5 % longer than the best plain way, in every cell that decides | More than 25 % longer in one cell in ten |
| Time over the true room | Not more than ceiling-mean's | More than twice ceiling-mean's |
| Changes of direction when the room is steady | At most 1 in 10 min | It stops itself in more than one steady run in twenty |
| The controller's own work | At most one step a period, none when idle or off. Its time is measured in 6b | More steps than that |
| **Can it be explained?** A second reader, given only the log of 20 changes drawn by seed, says why each was made | 19 of 20 | Under 15 of 20 |

**The verdict is given for each of the three hosts apart,** and printed by the program. **Passed** needs every line of the middle column. **One line of the right column ends the idea for that host;** if it ends for all three, it ends. Between them the question is open. "Middle cell" is the median. The figures for each shape, age, load and depth are printed apart, so that no one setting can decide the verdict unseen. The author expects the small host to end. **If `told` is itself under 5 % better than the best plain way, there is nothing to win and the idea ends there.**

**[S8-T27, 24 Dec 2026]** No number in the table has moved. Three things around it have: the last sentence above no longer ends the idea, and [point 8](#8-what-told-is) says what stands in its place; "time over the true room" and "never passed the room" are read by the bytes held ([point 1](#1-being-over-the-true-room)), the first as a sum over a host's cells; the figures are printed apart for the two new settings too ([the grid and the marks](#what-this-makes-of-the-grid-and-the-marks)).

**The large mark of 10 %** that [the tests](../test-plan/by-step.md) hold for `static` against `off` (VT-MACH-05) is the comment's candidate. This page asks for 15 %, since a controller costs more to understand than a table made once.

## What each result would mean

- **Ends in 6a:** the ledger with a fixed ceiling stays as the proposal. The controller's part is struck from the design's page, and the reason is written here.
- **Passed in 6a only:** it holds in an invented world. Nothing is built.
- **Passed in 6b:** a proposal for the maintainer, for hosts of the kind that passed, off by default. No phone follows from it.

## Weakest point

The scripts are made by the one who drew the controller. Jolts that suit its values would flatter it. So the scripts are written and committed before the controller's code, if possible by another hand; and the true shape of a real server's day is not in them.

**[S8-T27, 24 Dec 2026]** Two more. **The price of being over the room is invented** (a third of the speed; ended after 10 s, down for 10 s), and so is the share of a promise that is held (60 to 80 %), which now decides who pays it. A pass that rests on "ended" alone is a pass for machines that end processes in just this way. And **the page was made whole after figures had been seen**; the author, the builder and the tester are models of one family.

## Added 24 December 2026, S8-T28

Written for [S8-T28](../../tasks/S8-T28.md) by Claude Opus 5.6, after [a seventh comment](../reviews/2026-12-24-three-follow-ups-answered.md). **Proposed. Nothing above is changed:** no mark, margin, grid, seed or sentence. The registered verdict is printed as it is. What follows stands beside it and decides nothing. Whether a mark is ever set on one of these figures is the maintainer's later decision.

### Figures printed beside the verdict

**Why.** The first mark already counts what the comment asks for: work of people *on time*. What is refused, lost or never done is not on time. Two things it does not show. It compares two counts, so 15 % more of very little looks like 15 % more of much. And the mark on the time of 99 in 100 is taken over finished questions, so a way that refuses more can look faster there.

For every way, cell and judging seed, and then by host, consequence and line as the other figures are:

| Printed | How it is counted |
| --- | --- |
| **Share on time among all asked,** people and background apart | On time, divided by all that was asked. The number asked stands beside it. It is nearly the same for all ways and not quite: a cancelled question is asked once more, and only if it was still waiting or running. So the share among **first askings** is printed too, whose number is the same for all; there a question counts once, and is on time if its first asking was |
| **Where all the others went** | Done late; refused, by reason (`never_fits`, `line_full`, `closing`, `down`); cancelled; lost; never done. With what was on time they add up to all that was asked, exactly. A difference is a fault of the program |
| **The time of 50, 95 and 99 in 100 of all asked** | A question that got no answer counts as endless. If more than 1 in 100 got none, the time of 99 in 100 is "not reached". The registered time over finished questions stays beside it |
| **By tenant,** large host only | The share on time for each of the 8, the lowest of them, and the greedy one marked. The other hosts have one tenant |
| **Where the two disagree** | The number of deciding cells in which the controller's registered time of 99 in 100 is shorter than the best plain way's and its share on time is lower. With the worst such cell |
| **The middle cell in shares** | The two shares on time behind the first mark's median, not only their ratio |

**Work at the end.** The rule stands: a run ends with its last phase, nothing is drained, and what has not ended is *never done* ([S8-T23](../../tasks/S8-T23.md#what-the-page-left-open-and-what-was-chosen)). It is printed in two parts: already late when the run ended, and still in time. The second can only be work asked in the last 200 ms, or for a slice of background work in the last 60 s, which is 1.1 % of a run of 88 minutes and 1.4 % of one of 72 *(arithmetic)*.

**What this model does not have, so it is not counted:** a partial answer (a question is answered whole, waits, is cancelled or is refused; effort is never lowered, [VD-12](../decisions.md)), a right or wrong answer (that is a condition of 6b), and a time limit after which a question is dropped.

**One thing found on the way and not settled here:** against *whose* time of 99 in 100 the controller is held can be read in two ways, and it matters just where a plain way refuses much: [VQ-371](../open-questions.md#questions-of-the-design). It must be settled before a judging seed is opened. *(Read on 24 December 2026 by the orchestrator, [S8-T28](../../tasks/S8-T28.md), ruling 12, before any run: the rival is the plain way with the most work of people on time in the cell, as "the best plain way" is meant everywhere else on this page; the shortest time of any plain way is printed beside it. The maintainer may overrule this before a judging seed is opened.)*

### The proposed order of work

Each step is cheap beside the next, and each may be the last. **The steps before the run give no verdict on this page.**

1. **The program follows the page:** the changes listed in [S8-T27](../../tasks/S8-T27.md#what-the-program-must-change-a-task-to-be-filed), and the figures above. By a hand that will not write the controller.
2. **Timing, no outcome looked at.** Seeds **81001 to 81003**, used for nothing else. Each host; three rooms: never changing, jolts to 50 % *slowed*, jolts to 50 % *ended*; all four loads; the six plain ways; 20 % background; a line of 2. That is 648 runs, 28 to 37 minutes of one core at the means known so far, more by what *slowed* costs *(arithmetic)*. Printed: seconds and the largest memory for each host and consequence. The program prints nothing else in this mode. From it the 736 to 946 hours are worked out again.
3. **The controller,** by a third hand. The design's plain table, as registered. Nothing that learns: the first thing it must beat is the plain ledger, `ceiling-low` and `ceiling-mean`.
4. **A small trial, marked as a trial.** Seeds **82001 to 82010**, used for nothing else, a few cells written down before it starts. It may find faults in the program. It may not change a value of the controller or a mark; if one is changed all the same, that is a new registration. What it showed joins the list of [what had been seen](#what-had-been-seen-by-then).
5. **Stop if nothing plausible shows:** if on no host the controller brings 5 % more work of people on time than the best plain way in the trial's middle cell (this page's own line, borrowed), the hours are not asked for. This page then stays *registered and not run*, and is not called refuted.
6. **Only then** the hours are asked of the maintainer, with the figures of 2 and 4 before him.

No seed of the choosing or the judging twenty is opened in steps 1 to 5.
