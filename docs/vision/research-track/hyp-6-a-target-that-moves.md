# HYP-6. A target that moves with the load

**Status: Proposed. A question for research, not a decision to build anything. Registered before any run; nothing here has been run.** Written 24 December 2026 for [S8-T18](../../tasks/S8-T18.md), from [a sixth comment on pull request 36](../reviews/2026-12-24-purpose-bounded-evidence-search-comments.md) and [its answer](../reviews/2026-12-24-resource-elasticity-answered.md). What is tested is drawn in [resources across work](../design/resources-across-work.md).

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

## Two steps

**6a. On paper: a simulator with a clock of its own.** It needs no engine, thread or device. Service times and memory for each kind of job are drawn from an invented table that the page of the run prints. First the reservation model of the design is written again and must show no fault. Then all 2,340 cells, all ways, 20 seeds: 10 to choose settings, 10 to judge. The judged seeds are not looked at before the settings are fixed. Every run can be played back from its log.
*Cost:* 2,340 × 8 × 20 = 374,400 simulated runs *(arithmetic)*; at a guessed 50 ms each, about five hours.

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

**The large mark of 10 %** that [the tests](../test-plan/by-step.md) hold for `static` against `off` (VT-MACH-05) is the comment's candidate. This page asks for 15 %, since a controller costs more to understand than a table made once.

## What each result would mean

- **Ends in 6a:** the ledger with a fixed ceiling stays as the proposal. The controller's part is struck from the design's page, and the reason is written here.
- **Passed in 6a only:** it holds in an invented world. Nothing is built.
- **Passed in 6b:** a proposal for the maintainer, for hosts of the kind that passed, off by default. No phone follows from it.

## Weakest point

The scripts are made by the one who drew the controller. Jolts that suit its values would flatter it. So the scripts are written and committed before the controller's code, if possible by another hand; and the true shape of a real server's day is not in them.
