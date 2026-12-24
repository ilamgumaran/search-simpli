# A sixth comment answered: resources that an instance takes and gives back as conditions change

**Status: Proposed; nothing here is adopted.** Written 24 December 2026 for [S8-T18](../../tasks/S8-T18.md) by Claude Opus 5.6. The comment is [kept here](2026-12-24-purpose-bounded-evidence-search-comments.md), comment 6. *(run)* is a model of this task on invented work; *(arithmetic)* is worked out here; *(source)* is published and listed in [the sources](../research-track/sources-5-resources-and-control.md).

## In short

**The question:** should the engine take more memory and work when there is room, and give it back when there is not, by itself?

- **What the design has already.** A limit for each open index and each question. A call that gives memory back. A number of threads that the host sets. A switch for tuning. And a firm line: tuning may change how fast an answer comes, never what it says.
- **What is missing.** Nobody adds up. Forty open indexes and eight questions can each keep their own limit, and together take more than the machine has. Nor is there a rule for work already running when the room shrinks.
- **What we propose.** A small *ledger* in the host program, not in the engine. Work asks it for room before it starts, and waits or is refused if there is none.
- **Is a controller needed, one that moves the limits by itself?** **For a phone: no.** For a server with memory of its own: we see no reason. For a server that shares its machine with others: perhaps, and that can be tested. It is drawn, and nothing depends on it.
- **What was run.** A model went through every order of a few threads' steps. The proposed ledger: 1,371,870,196 orders, no fault. A version that looks first and acts after: faults in nearly every order *(run)*.
- **What would end the idea of a controller.** A pilot is [written down and not run](../research-track/hyp-6-a-target-that-moves.md). If the controller finishes less than 5 % more work on time than the best plain way, or loses clearly where nothing changes, or cannot be explained from its log, it ends. The ledger does not depend on it.

**Nothing needs deciding now.** Four questions for later are [VQ-355 to VQ-358](../open-questions.md#questions-of-the-design). The design is one page: [resources across work](../design/resources-across-work.md).

## Is the comment right about our pages?

Mostly. Lines are those of the pages on this branch.

| It says | Answer | What the page has |
| --- | --- | --- |
| `off`, `static`, `measured` choose kernels already | **Right** | [Hardware adaptation](../hardware-adaptation.md), lines 21 to 27. Designed, not built |
| There are limits for a handle and for a question | **Right** | [Memory](../design/memory-and-handle.md), lines 34 to 46. Designed (B3), not built. By default a question has **no** limit |
| Any choice can be fixed by hand | **Right** | [Hardware adaptation](../hardware-adaptation.md), line 33 |
| Host pressure is covered | **Right, as a design** | `ss_trim` in [memory](../design/memory-and-handle.md), lines 53 and 94 to 96; "only from the host", [hardware adaptation](../hardware-adaptation.md), line 44 |
| Three objectives | **Right** | [Hardware adaptation](../hardware-adaptation.md), line 81. They choose sizes, never depth: [the machine](../design/machine.md), line 51 |
| Threads belong to the application | **Only in part** | The host sets *how many*. Who makes them is open: [F3](../tasks/F3-threads.md), line 29. The library starts none today |
| Kernel choices are made once per process | **Right** | [Hardware adaptation](../hardware-adaptation.md), line 62; [the machine](../design/machine.md), line 38 |
| No global sum across handles | **Right, with one exception** | [Memory](../design/memory-and-handle.md), line 45: "the host multiplies". A [set of indexes](../design/several-indexes.md) shares one sum, lines 154 to 162, in fixed parts |
| Learning all the time from live questions is refused | **Right** | [Hardware adaptation](../hardware-adaptation.md), lines 67 and 68 |

**Three things it does not mention, and they matter:**

- A reservation by one atomic step, before memory is asked for, **is designed already, inside one handle** ([memory](../design/memory-and-handle.md), line 87).
- Short queues, classes and a share for each asker are designed for questions **from the network** ([an instance among others](../design/instance-among-others.md), lines 74 to 88). One device has no such thing.
- **No call lowers what an open handle may keep.** After a trim it may fill up again. So a trim gives a ledger nothing it can count on. This is the one gap on the engine's side.

## Is a controller needed at all?

We asked this before drawing one.

| Who | Do limits and a host that acts by hand do the same? |
| --- | --- |
| **A phone:** one process, one or two handles | **Yes.** One limit, one question at a time, a trim on the warning, builds paused. Apple asks apps to use little and says a warning may come too late *(source)*. A program that grows into free room would be going the wrong way |
| **`searchd serve` as it is** | **Yes.** It answers one connection at a time. There is nothing to share out |
| **A server, many handles and tenants, a fixed share of memory** | **The ledger is needed, the controller is not.** The right target is the ceiling, always |
| **The same on a machine shared with others** | **Not known.** The true room moves, so a fixed target is too low most of the time or too high some of it. This is the only place where a controller could earn anything |

**What the published work says.** DB2's tuner came within 1.4 % of a hand-tuned system on steady work; it did not beat it. It took about an hour and a half from a poor start *(source, the makers' own figures)*. Tuners earn where the setting was bad or the work changes. A single setting chosen to be good over many kinds of work is a rival too *(source, abstract)*.

**What goes wrong, and what stands against it:**

| Fault | Answer in the design |
| --- | --- |
| The signal is old | Each reading has an age. Old means unknown, and unknown never raises |
| The target swings | It rises slowly, waits after a fall, and stops itself after three changes of direction |
| A release counts twice | Each piece of work has a ticket that ends once |
| The target falls below what is held | Nothing running is stopped; the ledger says `draining` |
| A writer never gets its turn | A job that waits is passed twice at most; background work gets one turn in eleven at least |
| Another thread comes between look and act | Both are one step under one short lock |

**What must live in the Zig core?** Nothing, to begin with. The host can hold the sum. One call that lowers an open handle's limit would make it better.

## Statement by statement: the proposed contract

| It says | Answer | Why |
| --- | --- | --- |
| Hard ceilings and softer targets | **Agree** | SQLite has both *(source)*. Ours is one number each, for memory. Storage and work are left out until something shows they are needed |
| Targets for latency, battery, freshness and more | **Not now** | Each new target needs a rule for when two disagree. We have one: people first, background work in turn |
| Free memory or the number of cores is a hint, never leave to take it all | **Agree** | Apple says so of its own call *(source)* |
| Safety and rights, then settings by hand, then the host's goal, then defaults | **Agree** | Taken over |
| Keep the process's footprint apart from what the engine counts | **Agree, strongly** | In a test version our own cache counted 8 MiB where the process held 485.6 ([B3](../tasks/B3-budgets-and-trim.md), line 41) |
| `off`, `static`, `measured` stay; the controller is separate, by choice, outside the core | **Agree** | It is no fourth value of the switch, so VD-11 stands |
| No timer, thread, model or service that must be there | **Agree** | |
| Unknown sensors fall back to `static` | **Agree** | By steps if `static` is higher |
| Give the least that meets the goal | **Agree** | The target rises only while work waits |
| Grow one setting at a time: cache, jobs, threads, batches, read-ahead, slices | **We go further: move one setting only** | The target. With six, nobody can say which one helped |
| Shrink fast | **Agree here** | DB2 shrinks *slower* than it grows *(source)*. It moves memory between its own uses; we avoid the end of the process |
| Pauses, small steps, least number of readings | **Agree** | All in the design's table, all first guesses |
| Rollback | **Replaced** | A step back is itself a swing. The controller goes to `static` and stays there |
| Never starve questions or freshness | **Agree** | Needs builds cut into slices |
| Two axes: neutral settings, and effort only by leave | **Agree. It is our rule already** | [Hardware adaptation](../hardware-adaptation.md), lines 11 to 14; VD-12; SPEC-HW-04 |
| Extra memory never changes the results | **Agree** | The same |
| A harder goal that does not fit returns a stated reason | **Agree** | `refused(reason)`; the engine's own `SS_ERR_CAPACITY` |
| D6 and D7 are not reopened | **Agree** | |
| Atomic reservations held by the host, over all work; before memory, given back on failure | **Agree. This is the core of it** | One warning: a compare-and-swap on the sum alone is not enough. Work can sleep for ever *(run)* |
| Queued work reserves too | **Disagree** | Work in the line holds nothing. Otherwise a long line would fill the ledger. The line has a length of its own |
| Do not count memory as freed while it is pinned | **Agree** | `ss_trim` returns `in_use` for it: [memory](../design/memory-and-handle.md), line 95 |
| A target below what is held: say `draining`, block new work | **Agree** | |
| A ceiling below what is held: drain or refuse, do not pretend | **Agree** | Pretending passes the ceiling *(run)*. Which of the two is [VQ-358](../open-questions.md#questions-of-the-design) |
| Leave room for the host | **Agree** | A quarter to start with, a guess |
| Limits for each tenant, fair and short lines | **Agree, in the host** | The engine does not know tenants |
| No unapproved spending or growth in a cloud | **Agree** | Nothing here can order a machine |

## Its toy sequence, run again and taken further

**The sequence comes out as reported** *(run)*: two jobs of 3 let in, a third refused; at target 2, 6 stay held; after one release 3 are held and a job of 1 is refused; after the other a job of 2 is let in; at target 8 a job of 6 is let in and one of 1 refused. 8 are held at the end.

**Then every order of the steps,** as it asked next. Seven scenes: memory that fails, a release sent twice, going on after a cancel, pausing, two tenants, a lowered ceiling, and closing.

| | The ledger proposed | Compare-and-swap alone | Look, then act |
| --- | ---: | ---: | ---: |
| Orders | 1,371,870,196 | about 2.1 × 10²⁶ | about 2.2 × 10²¹ |
| **Orders with a fault** | **0** | about 5.1 × 10²⁵ | nearly all |
| Ceiling passed | 0 | only when the ceiling itself is lowered | yes, also when nothing is moved |
| Count below zero | 0 | 0 | yes |
| Let in above the target | 0 | yes | yes |
| A job never let in | 0 | yes | yes |

The large numbers grow with how finely a call is cut into steps. **They are not chances,** and the columns cannot be compared by size. What counts is zero or not zero. The numbers for each scene are in [the task's Report](../../tasks/S8-T18.md#report). The model is a model: no real memory, no time, few threads.

## Its pilot

| It says | Answer |
| --- | --- |
| Model and replay first, no change of the engine | **Agree.** Step 6a of [the pilot](../research-track/hyp-6-a-target-that-moves.md) |
| Compare by hand, `static`, fixed schedules, controller | **Agree, and two more plain ways:** the ledger with a fixed ceiling, low and middling. The author expects these to be the hardest to beat |
| The phases of work | **All kept** |
| A host with one worker and little memory; no work when off | **Kept** |
| What to count | **Kept,** but for energy. Work on time decides; the rest is shown |
| S9-T11's comparer, G3, G8, G10 | **The comparer** serves the later step with the real library. G10 has no row for pressure in the middle of a build or for slow storage; this does not add one, since the gates are not touched |
| The gain of VT-MACH-05 as a candidate | **We ask for more:** 15 % and not 10 %. A thing that moves is harder to understand than a table made once |
| Fix the margins before the results | **Agree. Done, before any run** |
| Show the whole trade, no single mark | **Agree** |
| Stop if static wins, if it swings, passes bounds or cannot be explained | **Agree,** each with a number |
| Keep it apart from the search that stops early | **Agree.** Resources can change the order of work and never make a proof true |

## Its four precedents

Opened and read. **They say what the comment says of them,** with one gloss: SQLite's page does not speak of "platform memory"; it lists cases in which its limit is not enforced. The comment is right that none of this is new, and we claim nothing new either.

## What this would change in our decisions

**Nothing, as proposed.** Four places are near a line, and [the design](../design/resources-across-work.md#what-it-does-to-the-pages-and-decisions-there-are) says for each what would cross it:

- **"Once per process"** speaks of kernels. If it is meant for every neutral setting, a controller needs it changed.
- **No sum across handles in the engine** stands, because the host adds up. A counter in the engine needs it changed.
- **No learning from live questions.** The ledger is clear of it. The controller reads how long live work waits, and keeps nothing afterwards. Whether that is "learning" is the maintainer's to say.
- **A call that lowers an open handle's limit** would be a new public interface.

## What this agreement is worth

The comment's author and this page's are likely models of one family. Where we agree on a judgement, that is weak evidence. The lines quoted, the published works and the printed counts can be checked by anyone. The least certain part is the claim that a server with a fixed share gains nothing from a controller: it is reasoned, and the pilot's cells without change will test it.
