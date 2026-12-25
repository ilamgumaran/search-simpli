# Resources across work: one sum for many handles and questions

**Status: Proposed.** Part of the [design](README.md). Nothing here is approved, built or run in the engine. Written 24 December 2026 for [S8-T18](../../tasks/S8-T18.md), after [a sixth comment](../reviews/2026-12-24-resource-elasticity-answered.md). It stands beside [memory and the handle](memory-and-handle.md) (part c) and [the machine](machine.md) (part h) and changes neither.

**Whose a figure is:** *(run)* is the model of this task, on invented work. *(arithmetic)* is worked out here. *(proposal)* is a first value chosen by the author, measured by nobody. *(source)* is published; [the sources](../research-track/sources-5-resources-and-control.md) say how much was read.

## In short

- **A phone needs nothing new.** A fixed limit, `ss_trim` on a warning, and background work paused by the host are enough.
- **A server with many handles needs a gate,** here called the *ledger*: one sum that work must fit into **before** it starts. It lives in the host, not in the engine.
- **A controller, which moves the ledger's target by itself, is a third and separate thing.** It is drawn so that it can be tested. It is not to be built into anything unless [the pilot](../research-track/hyp-6-a-target-that-moves.md) shows that it beats plain ways.
- **The engine's core gets no clock, thread, sensor or shared counter from this page.** One small call is asked about: changing a handle's limit while it is open ([VQ-356](../open-questions.md#questions-of-the-design)).

## What it is for

Work that runs at the same time shares one machine. Each piece may keep its own limit while all together take too much.

*Example (arithmetic, invented):* a server holds 40 handles, each allowed 8 MiB to keep, and runs 8 questions at once, each allowed 16 MiB. The worst case is 40 × 8 + 8 × 16 = 448 MiB, plus the bases. If the server has 300 MiB, no single limit is wrong and the sum is.

## What exists today

| Matter | Where | What it does |
| --- | --- | --- |
| A limit for each handle and each question | [Memory](memory-and-handle.md), `Budgets` (designed, B3) | Holds one thing. "The host multiplies" |
| A reservation before memory is asked for | [Memory](memory-and-handle.md), `held` (designed) | One atomic number **inside one handle** |
| Giving back on a warning | `ss_trim` (designed) | Frees what nobody reads |
| One sum for several indexes | [A set](several-indexes.md#one-memory-budget-for-all-handles) (designed) | Fixed shares, set at opening |
| Short queues, classes, shares for each asker | [An instance among others](instance-among-others.md) (designed) | For questions from the network only |
| Merging started by the host | [Small writes](small-writes.md) (designed, step 2) | The host knows of power and quiet |

**What is missing:** (1) one sum over handles, questions, builds and tenants of one process; (2) a rule for what happens to running work when the sum must shrink; (3) a fair turn between questions and background work on one device; (4) a way to lower what an open handle may keep.

## The design

### Two things kept apart

| | Neutral: how the work is done | Effort: how much is looked at |
| --- | --- | --- |
| Examples | How many jobs run at once, threads for a job, the cache's limit, how large a slice of a build is, when merging runs | `k`, candidates, vectors read, rounds, deadline |
| Who may move it | The host, by hand, by the ledger or by a controller | **Only the request** ([VD-12](../decisions.md)) |
| May it change a result or what is covered? | Never | Yes, and the answer says so |

When there is no room, a question **waits, or is refused with a reason.** It is never quietly made weaker. More room never makes it stronger either.

### Which rule goes first

1. Rights and the **ceiling**. Nothing passes them.
2. A value set by hand. No controller moves it.
3. The host's **target**: at or below the ceiling, and it may move.
4. The defaults of `static`.

Free memory reported by a system is a hint. It never raises a ceiling. Apple says the same of its own call: do not use it to use up all that is there *(source)*.

### Part 1. The ledger, in the host

It counts **bytes that work has promised not to exceed**. It does not count what the system says the process holds. Mapped files, the allocator's waste and the host's own memory are outside it. So the host sets the ceiling below its real limit and leaves a **reserve**: one quarter to start with *(proposal)*, then the largest gap it has seen between the two.

```
Ledger   { ceiling, wanted_ceiling, target, held, tenants[], line_people[], line_background[], state, lock }
Tenant   { ceiling, held }
Ticket   { id, bytes, tenant, class: person | background, state }
```

| What | Reserves | From when to when |
| --- | --- | --- |
| An open handle | Its base and all of its `kept_bytes` | Before `ss_open_with`, until after `ss_close` |
| A question | Its `question_bytes` | Before the call, until after it returns and its answer is freed |
| A build or a merge | A limit it is given and holds to | One slice at a time |

**This needs true limits.** Until B3 is built, a question and a build have none. A ledger today would add up estimates, and must say so.

**A ticket is one use.** Its states:

```
asked -> waiting -> let_in -> ended
             |         |
             |         +-> cancelling -> ended     (its bytes stay counted until the work has stopped)
             +-> ended
let_in -> paused       (bytes given back; going on takes a new reservation, in the line like any other)
```

| Call | Returns |
| --- | --- |
| `ask(bytes, tenant, class)` | `let_in(ticket)`, `waiting(ticket)`, or `refused(reason)`: `never_fits`, `line_full`, `closing` |
| `release(ticket)` | `released`, or `already`: a second release changes nothing |
| `cancel(ticket)` | `ended` if it waited; `cancelling` if it runs |
| `pause(ticket)`, `go_on(ticket)` | as `release` and `ask`; `go_on` after a cancel returns `ended` |
| `set_target(bytes)` | `reached`, or `draining(held)` |
| `set_ceiling(bytes)` | `in_force`, or `draining(held)`: the old ceiling is still the true one |
| `close()` | `closed`, or `closing(held)`; everything that waits is ended |
| `status()` | the numbers under [Counters](#counters) |

*Note, S8-T27, 24 December 2026:* `go_on` **after `close()`** was not said here in so many words. It is as `ask`, and after `close()` nothing more is let in: it returns `refused(closing)`, and the ticket is `ended`. The [test of S8-T23](../../tasks/S8-T23.md#test-opus-56) found a program that let such a job in.

**Seven rules.**

1. **Reserve, then take memory.** If memory fails, release. Release after the memory is given back, not before.
2. **Look and take are one step.** All of `ask`, `release`, `cancel`, `set_*` run under one short lock. Work itself never does. A compare-and-swap on the sum alone is **not** enough ([below](#what-the-model-showed)).
3. **Let in** if `held + bytes` is at most the lower of target and wanted ceiling, and the tenant's sum stays within the tenant's ceiling.
4. **A falling target stops nothing that runs.** New work waits until enough is given back. Kept lists that nobody reads are trimmed first.
5. **A lowered ceiling is not in force until `held` is under it.** Until then the status says `draining` and names both numbers. A host that cannot wait must cancel work, or be told no ([VQ-358](../open-questions.md#questions-of-the-design)). *Note, S8-T27, 24 December 2026:* this page does not say what becomes of a job that **already waits** and is larger than the lowered ceiling. As the rules stand it can never go in, and once it has been passed twice rule 6 keeps the room for it for good, floor or no floor *(run, [the test of S8-T23](../../tasks/S8-T23.md#test-opus-56))*. What it should be told is [VQ-370](../open-questions.md#questions-of-the-design).
6. **The line keeps its order.** Smaller jobs may pass a larger one that waits, but only twice *(proposal)*; then the room is kept for it. A tenant that is full does not hold up others.
7. **People first, but not only.** A person's question goes before background work. After ten in a row with background work waiting, one slice of it goes next *(proposal; the ten is the default of RocksDB's limiter, source)*. So builds are cut into slices.

**What a trim gives the ledger: nothing by itself.** `ss_trim` frees bytes, but the handle may fill up to `kept_bytes` again at the next question. The ledger must go on counting the whole promise. It can only count less if the promise itself is lowered. That is the one gap on the engine's side. Without a new call the host closes idle handles; that works today and costs an opening. With `ss_set_kept(handle, bytes)` it would lower the promise in place, and the call would return `in_use` when lent tables are still above it ([VQ-356](../open-questions.md#questions-of-the-design)). *Added at the review, by the orchestrator:* inside a handle a reservation is one compare-and-swap against a limit that never moves ([memory](memory-and-handle.md), under `held`). A limit lowered in place would move beside that step, which is the case the model's second way fails in ([below](#what-the-model-showed)). So such a call is not one line: it needs the handle's own reservation looked at again.

### Part 2. The signals

The host reads clocks and sensors. The core reads none. Each reading is handed to the controller with its age:

```
Reading  { taken_at_ms, pressure: none | some | high | unknown, longest_wait_ms, waiting, held }
```

- `taken_at_ms` comes from the host's steady clock, one that never jumps back.
- `pressure` comes from what the platform offers: Linux's PSI, a phone's memory warning, or nothing. The adapter belongs to the host.
- **How long work waits** is the measure of load, not how long it takes: an answer can be slow because its question is large *(source: DAGOR, Breakwater)*.
- **A reading older than three periods is `unknown`** *(proposal)*. Unknown never raises. After ten periods of unknown the target goes to its fixed `static` value, by steps if that is higher.
- A phone's warning is not a reading to wait for. The host acts at once: trim, pause background work.

### Part 3. The controller, optional and off

One function without memory of its own: `(state, reading, now_ms) -> (state, target, reason)`. The same inputs give the same output, so a run can be played again from its log. It moves **one number: the target.** It does not touch kernels, a handle's shares or a question's effort. All values are proposals, to be tried in the pilot.

| Rule | First value |
| --- | --- |
| **Period** | 1 s, and only while something runs or waits |
| **Lower** | At once on `high`: half the way down to the floor. On `some`, three times in a row: an eighth of the way |
| **Raise** | Only if work waits, pressure is `none` five times in a row, and 10 s have passed since the last lowering. By a sixteenth of the way between floor and ceiling |
| **Floor** | Enough for the handles that must stay open and the largest single job. Below it that job would never run |
| **Stop itself** | Three changes of direction in 60 s: go to `static` and stay there until the host starts it again |

**Why not grow whenever there is room?** Unused room is not a fault. **Why lower faster than raise?** Too much memory can end the process; too little makes someone wait. This is not a law: DB2's tuner lowers by at most 20 % and raises by up to 50 % a step, because it only moves memory between its own uses *(source)*. **Why stop itself?** SQL Server's memory grants do so when they swing *(source)*.

**When could it ever win?** Only where the true room changes while the host runs, because others share the machine. Where the host has a fixed share of its own, the right target is the ceiling, and there is nothing to find. This is reasoning, not a measurement.

### Counters

`ceiling`, `wanted_ceiling`, `target`, `held`, `held_most`, for each tenant the same; `let_in`, `waiting`, `refused` by reason, `ended`, `released_twice`, `longest_wait_ms` by class, `target_changes` by reason, `age_of_reading_ms`. The host's true footprint stands beside them **as a separate number**. Never a word of a question, a file name, or what the machine is called. Each change of the target writes one line: old, new, reason, age of the reading. That line is how a person sees why.

### Closing down

`close()` ends all that waits and lets in nothing more. Running work ends or is cancelled. Then `held` is 0, the handles are closed, and the ledger goes last. If `held` is not 0 then, a ticket was lost; that is an error of the host, and it is reported. A question on one device cannot be cancelled today ([VQ-348](../open-questions.md#questions-of-the-design)), so closing waits for the longest one.

### Who gets what

| Host | Ledger | Controller | What to do |
| --- | --- | --- | --- |
| A phone app: one process, one or two handles | No | No | Fixed `kept_bytes`; one question at a time; trim on a warning; pause builds |
| `searchd serve` as it is | No | No | It answers one connection at a time, so there is nothing to admit |
| A computer program with several libraries | [A set](several-indexes.md) | No | Fixed shares |
| A server, many handles and tenants, its own fixed memory | **Yes** | No | Target = ceiling |
| The same on a machine shared with others | Yes | **Only if the pilot passes** | |

## What the model showed

*(run, 24 December 2026.)* A model in Python, in no file of this repository, went through **every order of the steps** of a few threads that ask, take memory, fail, release, release twice, cancel, go on after a cancel, pause, close, and move the target or ceiling. Seven scenes, jobs of 2 or 3 units under a ceiling of 8.

| Way | Orders | With a fault | Which faults |
| --- | --- | --- | --- |
| **One lock, tickets, a line in order** (this page) | 1,371,870,196 | **0** | |
| Compare-and-swap on the sum, target read before it | about 2.1 × 10²⁶ | about 5.1 × 10²⁵ | Let in above a target that had just fallen; the ceiling passed when the ceiling itself was lowered; let in after the close; a job that sleeps for ever because the room came free between "no room" and "sleep" |
| Look, then act; no tickets | about 2.2 × 10²¹ | nearly all | All of these, and the ceiling passed though nobody moved it, the count below zero, a tenant's limit passed, a cancelled job that runs |

The large counts depend on how finely a call is cut into steps. **They are not chances** and the rows cannot be compared by size. What counts is zero or not zero. Taking one guard out of the first way brings its fault back: without tickets a second release sends the count below zero; bytes given back at the cancel instead of at the end pass the ceiling; a lowered ceiling called "in force" at once is passed.

**A large job in the line** (6 units, beside up to six jobs of 3): in strict order it was passed by nobody. If whoever fits may go, it was passed by up to 5 of 6, and the number grows with the work. With the limit of two, at most 2.

**What the model does not show:** real memory, time, a fault inside the lock, the two classes of rule 7, the limit of two together with tenants, or more than four working threads.

## What it costs

- **Core:** nothing. With `ss_set_kept`: one call, about 60 lines *(guess)*.
- **Host:** the ledger, about 300 lines *(guess)*; one short lock at the start and end of a job. The controller, about 150 *(guess)*.
- **Lost room:** the ledger counts promises. What handles promise and do not use stays empty. How much is measured first in the pilot.

## What could go wrong

| What | What stands against it |
| --- | --- |
| An old signal raises the target | Its age; unknown never raises |
| The target swings | Slow raising, a pause after lowering, stopping itself |
| A release counted twice | Tickets |
| Target below what is held | `draining`; nothing that runs is stopped |
| A target under the largest job | The floor; `never_fits` at once where even the ceiling is too low. In the model, a target left below every job kept a job out for good *(run)* |
| A writer that never gets a turn | Rules 6 and 7 |
| Another thread between look and act | Rule 2 |
| A thread that ends without releasing | `held` stays up. The host's scope guard, and the check at closing. **No time limit gives it back**: that would free memory still in use |
| The process is ended for memory the ledger never counted | The reserve; the footprint shown beside `held`. [F-63](../failure-register.md) stays possible |
| Nobody understands why a question waited | The line for each change; the reason in the refusal ([F-90](../failure-register.md)) |

## What it does to the pages and decisions there are

| Existing sentence or decision | Stands? |
| --- | --- |
| [VD-11](../decisions.md): `static` by default, `measured` by choice, `off` always | **Stands.** The controller is no fourth value of `adapt`. It is a host's program and off unless started |
| [VD-12](../decisions.md): effort is never lowered by itself | **Stands** |
| "A choice is made once per process" ([hardware adaptation](../hardware-adaptation.md)) | **Stands**: it speaks of kernels and paths, and nothing here touches them. If the maintainer reads it as covering every neutral setting, a controller **needs it changed** |
| "The engine adds up nothing over handles" ([memory](memory-and-handle.md)) | **Stands**, since the host adds up. A counter inside the engine **would need it changed** ([VQ-355](../open-questions.md#questions-of-the-design)) |
| "Learning all the time from live questions" is refused ([hardware adaptation](../hardware-adaptation.md)) | **The ledger does not touch it. The controller comes near it:** it reads how long live work waits. It keeps no lesson after it stops, and its log plays back. Whether that is enough is **the maintainer's to say** ([VQ-357](../open-questions.md#questions-of-the-design)) |
| "The engine watches the system's memory pressure" is refused ([memory](memory-and-handle.md)) | **Stands.** The host watches |
| "One process-wide cache for all handles" is refused ([memory](memory-and-handle.md)) | **Stands.** The ledger shares a number, not a cache |
| Shares of a set do not move while it is open ([several indexes](several-indexes.md)) | **Stands.** A set is one entry in the ledger. Moving shares inside it **would need it changed**, and is not proposed |
| No limit for a question by default ([VD-85](../decisions.md)) | **Stands.** A host with a ledger sets one itself |
| [VD-61](../decisions.md): `ss_trim` | **Stands**, and is needed |
| A weak or busy instance answers fully, later, refuses, or says `partial` ([part 10](../spec/10-hardware.md)) | **Stands**; waiting and refusing are two of these |
| The C interface | `ss_set_kept` **would be a new public call**: the maintainer's ([VQ-356](../open-questions.md#questions-of-the-design)) |

## How it is proven

No test of the plan is added here. In words, for whoever cuts the task:

1. The model above, written again from this page by a second hand, over the same seven scenes. *Stop:* any fault in the first way.
2. The ledger itself with 16 threads and random jobs, failures, cancels and moves of the target: `held` equal to the sum of living tickets at every step, never above the ceiling in force, 0 at the end.
3. Answers equal byte for byte with and without a ledger, with a target that moves all the time.
4. The controller: [the pilot](../research-track/hyp-6-a-target-that-moves.md).

## What it needs from the maintainer

Nothing for the pilot. Before anything ships: [VQ-355 to VQ-358](../open-questions.md#questions-of-the-design). Before a ledger can be true: B3, with a limit for a question.

## Alternatives, and what the pilot must beat

- **Settings by hand:** few handles, few questions at once, multiplied out. Right for a phone. **To beat.**
- **A fixed schedule:** builds at night, more questions by day. **To beat.**
- **The ledger with a fixed ceiling and no controller. To beat;** the author expects it to be the hardest.
- **One process for each tenant, with the system's own limit.** The strongest wall, and it needs nothing from us. It costs a process and a cache for each. A server of strangers should look at it first.
- **A counter in the engine, shared by all handles.** Refused for now: it would tie together handles that share nothing, and could not count the host's own memory.
- **Several settings moved at once.** Refused: nobody could say which one helped.
- **A learned model of cost.** Refused, as in [the brief, answered](../reviews/2026-12-24-evidence-product-design-brief-answered.md).

## Weakest point, by its author

The ledger counts promises, and today's engine makes none for a question or a build. If real use stays far under the promises, a careful ledger wastes most of the room, and a host will be tempted to promise less than it needs. Nobody has measured that gap. The other way round is worse: in a test version of the cache, 8 MiB in its books were 485.6 in the process ([B3](../tasks/B3-budgets-and-trim.md)). A ledger is as true as the promises in it.
