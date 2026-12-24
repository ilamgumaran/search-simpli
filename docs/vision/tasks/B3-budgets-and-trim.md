# B3. A host can say how much memory an index keeps, and ask for it back

- **Step:** B3 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for S6-T48 merged or refused, and VD-61
- **Depends on:** nothing
- **Tools first:** T-06, T-12
- **Needs from the maintainer:** VD-61 before the start, VD-85 after part 4 (table below)
- **Size:** M: about 400 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6; the orchestrator reviews and merges, and takes the phone figures
- **What moves:** three exported names (`ss_open_with`, `ss_trim`, `ss_prepare`), their Dart methods, the contracts' minor number, the package number. Each is the maintainer's. No format, no answer
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task).

| Decision | Written on the recommendation | If the maintainer decides otherwise |
| --- | --- | --- |
| [VD-61](../decisions.md) | Yes: a host may ask an open index to give memory back | *No:* `ss_trim` and the lending of tables fall, about half of the task; the budgets stay |
| VD-85 | A question has a memory limit by default, four times the largest need measured at 100,000 files. **Asked again with that figure** | *None for ever:* the limit stays an option, off, and principle 8 has a written exception |

## Why

A phone's system ends an app that holds too much memory, and the engine gives a host no way to say how much is too much, or to give some back when the system warns. The only means today is to close the index and open it again. How often the app is really ended for memory has never been counted. After this task a host sets a number, the engine keeps to it, and one call frees what can be made again.

## What

By [memory and the open handle](../design/memory-and-handle.md). It stands on S6-T48's cache (on its branch when this was written); **if that task is refused, this file is read again before the start**, since then there is no cache to bound.

**Part 1. Where the memory is, then stop.** With T-12, on D-PROSE 24,000: what is held after opening, after each class of question, by owner. Which tables are worth lending?

**Part 2. Budgets.** *New* `core/budget.zig`: `Budgets`, read once at the top of a call and never in a loop. `ss_open_with(dir, options_json)` beside `ss_open` (`openImpl` in `abi.zig`); an unknown field is refused. Its `status` part carries what `ss_status` cannot be asked for: `waiting` (B2) and `synced_paths` (B1b), if those steps are built. `kept_bytes` bounds the list cache and the tables together. `question_bytes` is one bounded allocator for each question; over it, `SS_ERR_CAPACITY`, naming the limit. **Both are limits for one thing:** the header gives the host the sum it has to work out for several handles and several questions at once.

**Part 3. Tables that are lent.** `Kept(T)` with `take`, `give`, `drop`, **exactly as [the design writes them](../design/memory-and-handle.md#take-give-and-drop)**: one number `held` for a handle, reserved before a block is asked for; a dropped table that is still in use is taken again and not made again; a table that finds no room is the question's own. For the tables of `scope.Loads` and `scope.Folder` that are made once and then live until the close: `keyMap`, `titleField`, `statistics`, `positionTables`, `sourceSection`, `profileSection`, the decoded names. A question takes all it needs at its beginning, in one fixed order, and gives them back in one `defer`. Then `ss_trim(handle, level)` and `ss_prepare(handle, what)`.

**Part 4. The need of a question.** `question_bytes_used` in the query report; the largest for each class at 100,000 files (VT-MEM-03). **Stop:** the orchestrator takes the figure to the maintainer for VD-85.

Traps:

- A reader holds a bare pointer into these tables today, read behind a flag without a lock (`…_done` in `scope.Loads`). Freeing one under a reader is a read of freed memory.
- Slices of file names go into answers from such a table. They are copied before the lease ends.
- S6-T48's cache counted its lists' content and not what the system gave for it; 8 MiB in its books were 485.6 in the process. A budget counts what is really taken.
- S6-T27 taught that a field nobody uses can cost 6 % where it stands in a struct the loops read.

## Not in this task

The engine watching the system's memory by itself. One sum over several indexes (E2). `threads` and `adapt` beyond being accepted with their only value (F1, F3).

## Acceptance

1. With default options every answer equal byte for byte, and VT-TIME-02 again: no cell fails.
2. VT-MEM-01: whole answers equal at `kept_bytes` 0, 1 MiB and default.
3. VT-MEM-02: `ss_trim` in a loop beside eight threads for 60 s on 10,000 files: no wrong answer, no leak, no read of a freed table; `freed` and `in_use` add up to what was held. Then the threads stop, one more trim: `in_use` 0, and the process is **within 1 MiB** of where it was after opening, by its footprint. **VT-MEM-05:** the fixed steps, each with its planted fault.
4. VT-MEM-03: a limit at the need of each class gives the answer; one byte under it gives the named error, and the handle answers the next question. Two questions at once do not touch each other's limit.
5. VT-MEM-04: eight hours, a change a minute: the last hour's highest within 1 MiB of the second hour's; open files constant.
6. VT-PHONE-01, and VT-PHONE-03 in its measured half: after trim within 2 MiB of a fresh handle.
7. A header text from which a host knows when to call `ss_trim`, that a table in use at every moment is never freed, what a trim costs the next question, with a figure, and how much a process may hold with several handles and questions.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-MEM-01 | differential | D-J2, D-TEXT, D-LOCAL |
| VT-MEM-02 | property | 10,000 files, eight threads |
| VT-MEM-05 | unit | made tables |
| VT-MEM-03 | unit | D-TIMING 1,000 and 100,000 |
| VT-MEM-04 | soak | D-PROSE 24,000, 8 hours |
| VT-PHONE-01, VT-PHONE-03 | device | D-PHONE; the test app, two weeks before and after |

**Tools needed first:** TB-12 ([T-12](T-12-counting-allocator.md)), TB-06 ([T-06](T-06-phone-measures.md)).

## Stop and ask

- One default class of question is slower by the rule.
- A table cannot be lent without a lock inside a loop.
- `question_bytes` would refuse a question that is answered today, at the default asked for.

## For the tester

- **The footprint, not the engine's count,** after each of: open, 20,000 one-word questions, trim, 20,000 more. It is what caught S6-T48.
- **Trim at the worst moments:** during the first question of a new handle, during a `find`, while another thread closes the handle, twice at once, on a handle whose last question failed.
- **Memory refused** at each request of each class: in S6-T48 a block freed twice in an error path was found with a checking allocator.
- **Threads:** the thread checker of Zig 0.16.0 cannot be built on the project's Mac. Say what you used instead, and run ten times longer without it.
- **Small budgets:** 0, 1, one page, one byte under the lowest value. Is a host told why its questions are slow (F-90)?
- **Planted faults:** a lease not given back after an error; `dropped` not cleared when a question comes in; the bytes counted without the page's rest.
- **The first question after a trim,** by time, on natural text and on an unusually large vocabulary. The header will claim a cost; is it that?

## On a phone

The four figures; memory after `ss_trim`; and for two weeks before and two after, how often the app was ended. The two weeks before give a first count and no bar.

## Risks

- **Most likely to go wrong:** a pointer kept beyond its lease. It shows once in ten thousand runs, on somebody's phone.
- Can cause F-89, F-90 and F-66. Helps against F-63, whose real size nobody knows.

## Least sure of

Whether a host will call `ss_trim` at all, and whether "ended less often" can be seen in two weeks of one family's use.
