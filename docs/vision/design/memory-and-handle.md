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

Measured (S6-T48, a Mac): held after opening 24,000 files of natural word frequencies **29.5 → 3.9 MiB**; the same with an unusually large vocabulary 211.5 → 5.8. After a set of questions 7.0 and 16.1 MiB. The first question of a handle got 10 to 18 % slower (2.46 → 2.70 ms), open 7 to 12 % faster.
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
          threads u16 = 1, adapt u8 = static, objective u8 = latency, reserved [12]u8 }
```

- **The list cache** takes what `kept_bytes` leaves after the tables. At 0 nothing is kept; every question decodes what it reads. It stays right and gets slower.
- **Tables made at first use** (key map, title, label counts, positions) are counted against `kept_bytes`. If one does not fit, it is made for the question, used, and freed. Then the question report says `made_again`.
- **A question over its own limit** stops with `SS_ERR_CAPACITY` and names the limit. It never returns less without saying so.

### New calls

| Call | Does | Errors |
| --- | --- | --- |
| `ss_open_with(dir, options_json)` | `ss_open` with `{"memory": {"kept_bytes", "question_bytes"}, "threads", "adapt"}`; unknown field refused | as `ss_open`, and `INVALID_ARGUMENT` |
| `ss_trim(handle, level)` | level 1: the cache; level 2: also all tables that can be made again. Returns the bytes freed | `INVALID_ARGUMENT` |
| `ss_prepare(handle, what)` | makes the tables now (`"search"`, `"find"`), for a host that has a quiet moment | `CAPACITY` |

`ss_open(dir)` stays: it is `ss_open_with(dir, "{}")`. A phone app calls `ss_trim` on the system's memory warning.

**Safe while questions run.** Each list and table has a count of readers, as S6-T48's cache has now. `ss_trim` frees what has none and marks the rest to be freed by its last reader. The lock is held only to take entries off a list, never while decoding.

### Status without reading the waiting list

`index_status` reads the whole list today, after every open. With the counts in `MANIFEST` ([part b](store.md)) the option `"waiting": "counts"` answers from memory ([VD-53](../decisions.md)). The default keeps today's shape.

### The first question

It walks the whole dictionary once to make folded keys: 2.5 ms on natural text, 108 to 127 ms on the term-heavy base (S6-T48). A real phone has text of the first kind.

- Now: nothing, beyond `ss_prepare`.
- **If a real phone's first question is over 50 ms**: a `derived` section with the key map, sorted by key, in the way of the dictionary. Not before: the project already once refused to write the title table, for good reasons ([title field](../../title-field-v1.md)).

## What a phone gets

| | Before | After | Source |
| --- | --- | --- | --- |
| Held after open, 24,000 natural files | 29.5 MiB | 3.9 MiB | S6-T48 |
| Held by a phone-shaped index with 60,000 waiting | 46.6 MiB | 45.7 (ds) | S6-T68, prototype, before S6-T48 |
| On a memory warning | close and open again | `ss_trim`: about the base only | Design |
| Several libraries open at once ([part f](several-indexes.md)) | each its own 8 MiB cache | the host divides one sum | Design |

## What it costs, and what it should give

About 400 product lines *(guess)*; 24 bytes a kept table for its reader count; no change to a question that stays inside the default. **A check on each borrowed byte would cost**; so the question's limit is enforced where its memory comes from (one bounded allocator), not in the loops.

## What could go wrong

[F-63](../failure-register.md) (closed for using too much), F-66. New: [F-89, F-90](../failure-register.md#inside-one-engine-added-by-the-design).

## How it is proven

1. With default options every answer and the held memory equal the version before, within the noise of `tests/test_library_memory.py`.
2. Answers equal, byte for byte, at `kept_bytes` 0, 1 MiB and default.
3. `ss_trim` in a loop beside 8 threads asking for 60 s: no wrong answer, no leak, memory after level 2 within 1 MiB of the base.
4. `question_bytes` set just below need: the named error, handle usable after.
5. *Stop:* any default-path question class slower beyond the timing rule. S6-T27 taught that an unused field can cost 6 %. So the budgets are read once at the top of a call and never in a loop.

## What it needs from the maintainer

S6-T48 merged or refused; [VD-53, VD-61](../decisions.md).

## Alternatives refused

- **The engine watches the system's memory pressure.** Each platform differs, some need permissions; the host is told anyway.
- **One process-wide cache for all handles.** One index could push out another's lists; and handles in one process may belong to different users of a server.
- **Decoding nothing ahead, ever** (cache 0 for all). Common words would be decoded for each question; the cache pays for itself there.
- **`madvise` to drop mapped pages.** The system does this by itself; the mapping is not counted against an app as its own memory is (from S6-T35's measurements on a Mac; not checked on Android).

## Weakest point, by its author

"What a phone gets" is measured on a Mac. The one figure that counts, whether a real phone's system closes the app less often, has never been measured and cannot be seen from inside the engine.
