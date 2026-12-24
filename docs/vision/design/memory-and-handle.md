# Part c: memory and the open handle

**Status: Proposed.** Part of the [design](README.md). It starts from S6-T48, which is **built on its branch and not merged** (package 0.13.25 there). If that task is not merged, this part's "today" is wrong and steps B3 and F2 wait for it.

## What it is for

A *handle* is what an app holds while an index is open. On a phone the system closes apps that hold too much, so what the handle keeps, and what one question borrows, must be small, known, and under the app's control. This part says what is held, what can be given back, and how a host sets the limits.

## What exists today

| Held | Until 0.13.24 | After S6-T48 | Where |
| --- | --- | --- | --- |
| Dictionary and lists, decoded | all of them | the encoded sections stay in the mapping; one 24-byte record for each 64 words | `postings.zig`, `lexical_segment.zig` |
| Decoded lists, kept | | a cache, at most 8 MiB; lists under 32 postings are not kept | `postings.Dictionary`, `cache_ceiling_bytes`, `cache_min_postings` |
| Passage records (`hybrid.Document`) | decoded, text in the mapping | the same | `segment_v5.zig` |
| Title tables, folded-key map | made at the first question | the same | `scope.Folder` |
| Counts per set of labels | made at the first question that hides something | the same | `scope.Statistics` |
| Positions table | at the first `find` | the same | `postings.buildPositionTables` |
| File names, source maps, profile | at first use | the same | `scope.Loads` |

Measured (S6-T48, a Mac): held after opening 24,000 files of natural word frequencies **29.5 → 3.9 MiB**; the same with an unusually large vocabulary 211.5 → 5.8. After the same set of questions: **16.05** on natural text (before: 30.57) and **6.97** on the large vocabulary (before: 212.63). The natural text holds more afterwards since its common lists are long and are kept. The first question of a handle got 10 to 18 % slower (2.46 → 2.70 ms on natural text, 107.80 → 127.36 on the large vocabulary), open 7 to 12 % faster, and 13 % in one cell.
The project's limit for an open handle is 64 MiB (NFR-13).

## The design

### Three kinds of memory, each with an owner

| Kind | Lives | Bound | Who sets it |
| --- | --- | --- | --- |
| **Base**: records, word index | from open to close | follows the index | nobody; reported |
| **Kept**: cache of lists, tables made at first use | until trimmed or closed | `kept_bytes` | the host, else the default |
| **Question**: plan, cursors, tops, answer | one call | `question_bytes` | the host, else no limit |

New struct in `core/budget.zig`, 32 bytes:

```
Budgets { kept_bytes u64 = 8 MiB + tables,  question_bytes u64 = 0 (no limit),
          threads u16 = 1, adapt u8 = static, objective u8 = latency, reserved [12]u8 }      question_bytes: see below
```

- **The list cache** takes what `kept_bytes` leaves after the tables. At 0 nothing is kept; every question decodes what it reads. It stays right and gets slower.
- **Tables made at first use** (key map, title, label counts, positions) are counted against `kept_bytes`. If one does not fit, it is made for the question, used, and freed. Then the question report says `made_again`.
- **A question over its own limit** stops with `SS_ERR_CAPACITY` and names the limit. It never returns less without saying so.
- **No limit for a question by default: this falls short of principle 8,** "work has a limit, always", and is said here instead of hidden. What bounds a question today is indirect: `top_k` at most 100, `candidate_k` at most 10,000, and some arrays as long as the index has passages. A number chosen now would be a guess, and a guess set too low turns an answer of today into an error. So first the need is measured: each question's report gives the most it borrowed (`question_bytes_used`), and VT-MEM-03 writes down the largest for each class of question at 100,000 files. The default is then set to four times the largest, a working assumption ([VD-85](../decisions.md)). A server that takes questions from strangers sets it from the first day.

### New calls

| Call | Does | Errors |
| --- | --- | --- |
| `ss_open_with(dir, options_json)` | `ss_open` with `{"memory": {"kept_bytes", "question_bytes"}, "threads", "adapt"}`; unknown field refused | as `ss_open`, and `INVALID_ARGUMENT` |
| `ss_trim(handle, level)` | level 1: the cache; level 2: also all tables that can be made again. Returns the bytes freed, and those still in use | `INVALID_ARGUMENT` |
| `ss_prepare(handle, what)` | makes the tables now (`"search"`, `"find"`), for a host that has a quiet moment | `CAPACITY` |

`ss_open(dir)` stays: it is `ss_open_with(dir, "{}")`. A phone app calls `ss_trim` on the system's memory warning.

**Safe while questions run: a question borrows a table and gives it back.** In S6-T48 only the lists of the cache are borrowed so (`ListLease`: a pin while a query reads, `release` after). The five tables of `scope.Loads` (key map, title, statistics, positions, profile) are made once behind a flag that is read without a lock, and then live until the handle closes. A reader holds a bare pointer. Freeing one under it would be a read of freed memory, so before `ss_trim` can touch them they need the same manners. New in `core/budget.zig`:

```
Kept(T) { lock, value ?*T, bytes usize, pins u32, dropped bool }

take(io, make) !Lease(T)   under the lock: value there and not dropped → pins + 1.
                           Otherwise make it (still under this table's lock, so that it is made once), count its bytes, pins = 1
Lease.give()               under the lock: pins − 1; if 0 and dropped: free it, value = null
drop()                     under the lock: pins 0 → free now; else dropped = true. Returns the bytes freed or promised
```

- **When a question takes:** once, at its beginning, all tables its plan names, in one fixed order (key map, title, statistics, names, positions, profile), so two questions cannot wait for each other. **When it gives back:** at its end, by one `defer`, also after an error. Between them it uses plain pointers as today. The loops see no difference.
- **What it costs:** two short locks for each table and question, at most twelve. No loop is touched. VT-TIME-02's rule holds for it.
- **A table dropped while in use** stays alive for those who hold it. A question that comes in this moment waits for nobody: it takes the dropped value too, and `dropped` is cleared. The trim then freed less, and says so.
- **`ss_trim` returns** `{"freed": bytes, "in_use": bytes}`. A phone app may call it again when its questions are done.
- **Not lent, and not trimmed:** passage records, the encoded dictionary, the mapped sections. They are the base. Slices of file names that go into an answer are copied into the answer before the lease ends, as text is now.

### Status without reading the waiting list

`index_status` reads the whole list today, after every open. With the counts in `MANIFEST` ([part b](store.md)) the option `"waiting": "counts"` answers from memory ([VD-53](../decisions.md)). The default keeps today's shape.

### The first question

It walks the whole dictionary once to make folded keys. **The whole first question** took 2.46 ms on natural text and 107.80 on the large vocabulary before S6-T48, and 2.70 and 127.36 after it (24,000 files, a Mac). The walk itself is a part of that: near 30 ms on the large vocabulary by S6-T48's own count; on natural text nobody took it apart, and it can be at most the 2.7. A real phone's text is natural text.

- Now: nothing, beyond `ss_prepare`.
- **If a real phone's first question is over 50 ms**, it is taken apart first. Only if the walk is the larger part of it: a `derived` section with the key map, sorted by key, in the way of the dictionary. Not before: the project already once refused to write the title table, for good reasons ([title field](../../title-field-v1.md)).

*Does the trigger still stand?* The first text took 108 to 127 ms for the walk, which it is not. The 50 ms did not come from those figures: it is a bar for what a person notices, set by the design, and it is about the whole first question. It stays. What changes is that passing it proves nothing about the walk, so the second condition was added.

## What a phone gets

| | Before | After | Source |
| --- | --- | --- | --- |
| Held after open, 24,000 natural files | 29.5 MiB | 3.9 MiB | S6-T48 |
| Held by a phone-shaped index with 60,000 waiting | 46.6 MiB | 45.7 (ds) | S6-T68, prototype, before S6-T48 |
| On a memory warning | close and open again | `ss_trim`: about the base only | Design |
| Several libraries open at once ([part f](several-indexes.md)) | each its own 8 MiB cache | the host divides one sum | Design |

## What it costs, and what it should give

About 500 product lines *(guess)*; 32 bytes a kept table for lock, pins and size; no change to a question that stays inside the default. **A check on each borrowed byte would cost**; so the question's limit is enforced where its memory comes from (one bounded allocator), not in the loops.

## What could go wrong

[F-63](../failure-register.md) (closed for using too much), F-66. New: [F-89, F-90](../failure-register.md#inside-one-engine-added-by-the-design).

## How it is proven

1. With default options every answer and the held memory equal the version before, within the noise of `tests/test_library_memory.py`.
2. Answers equal, byte for byte, at `kept_bytes` 0, 1 MiB and default.
3. `ss_trim` in a loop beside 8 threads asking for 60 s: no wrong answer, no leak, memory after level 2 within 1 MiB of the base.
4. `question_bytes` set just below need: the named error, handle usable after. The largest need of each class written down, for VD-85.
5. *Stop:* any default-path question class slower beyond the timing rule. S6-T27 taught that an unused field can cost 6 %. So the budgets are read once at the top of a call and never in a loop.

## What it needs from the maintainer

S6-T48 merged or refused; [VD-53, VD-61, VD-85](../decisions.md).

## Alternatives refused

- **The engine watches the system's memory pressure.** Each platform differs, some need permissions; the host is told anyway.
- **One process-wide cache for all handles.** One index could push out another's lists; and handles in one process may belong to different users of a server.
- **Decoding nothing ahead, ever** (cache 0 for all). Common words would be decoded for each question; the cache pays for itself there.
- **`madvise` to drop mapped pages.** The system does this by itself; the mapping is not counted against an app as its own memory is (from S6-T35's measurements on a Mac; not checked on Android).

## Weakest point, by its author

"What a phone gets" is measured on a Mac. The one figure that counts, whether a real phone's system closes the app less often, has never been measured and cannot be seen from inside the engine.
