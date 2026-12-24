# Sources 5: sharing resources, and control that adapts

**Status: Proposed; research, nothing adopted.** Read on 24 December 2026 for [S8-T18](../../tasks/S8-T18.md) by the writer of [resources across work](../design/resources-across-work.md). Every page was opened and its text read directly; no figure went through a tool that summarises, except where "[check]" stands. All figures are the sources' own. **Nothing in our pages is called new:** each idea in them is in one of these works.

## What they say together

1. **Limits for one thing multiply.** PostgreSQL says so in its manual. The cure in databases is a gate before the work.
2. **Soft and hard are two things.** A soft limit asks for memory back; a hard one makes an allocation fail.
3. **Counting is never complete.** Elasticsearch and SQLite both say what their counters miss.
4. **Tuners reach what a good fixed setting reaches, on steady work, and take minutes or hours.** They earn when the setting was bad or the work changes.
5. **They swing,** and each has brakes: largest steps, smallest steps, pauses, switching itself off.
6. **How long work waits** is a better sign of overload than how long it takes.
7. **A phone wants an app to use little,** and its warning may come too late.

**Two results that differ, both kept.** Limits against overload fall fast and rise slowly (Jacobson; DAGOR lowers by 5 % and raises by 1 %). DB2 lowers *more slowly* than it raises, and Luo and Carey limit the lowering step. The aims differ: the first avoid a collapse, the second move memory between uses that both need it.

## 1. The comment's four

| Source | Read | What it says |
| --- | --- | --- |
| [SQLite, heap limits](https://sqlite.org/c3ref/hard_heap_limit64.html) | Whole | One limit for all connections of a process. The soft one is "advisory only": it gives back page cache, and is passed sooner than an error is raised. At the hard one allocations fail. Lowering the hard one pulls the soft one down. It names cases in which it is not enforced |
| [PostgreSQL 18, resource consumption](https://www.postgresql.org/docs/18/runtime-config-resource.html) | Part: memory, parallel workers, background writer | `work_mem` (4 MB) is for each operation; many run in many sessions, so the total "could be many times the value". Limits hold for each worker, so four workers may use up to five times as much |
| [Linux, pressure stall information](https://www.kernel.org/doc/html/v5.17/accounting/psi.html) | Whole | The share of time that some or all tasks stand still for processor, memory or storage, over 10, 60 and 300 s. A program can be woken at a threshold in a window of 0.5 to 10 s, at most once a window |
| RocksDB: [rate limiter](https://github.com/facebook/rocksdb/blob/main/include/rocksdb/rate_limiter.h) and [write stalls](https://github.com/facebook/rocksdb/wiki/Write-Stalls); [its note of 2017](https://rocksdb.org/blog/2017/12/18/17-auto-tuned-rate-limiter.html) | Whole, all three | The limiter lets low priority through one time in ten by default, against starving. Its tuned form moves between a twentieth of the bound and the bound. Stalls slow writes and then stop them; they "can be too sensitive to a temporary write burst", and one column family stalls the whole database |

## 2. Gates before work, in databases and search engines

| Source | Read | What it says |
| --- | --- | --- |
| [Elasticsearch 8.17, circuit breakers](https://www.elastic.co/guide/en/elasticsearch/reference/8.17/circuit-breaker.html) | Nearly whole | Breakers for each use under one parent. They estimate, "do not track all memory usage" and give incomplete protection |
| [Elasticsearch 8.17, indexing pressure](https://www.elastic.co/guide/en/elasticsearch/reference/8.17/index-modules-indexing-pressure.html) | Whole | Bytes of writes are counted from start to end; over 10 % of the heap new ones are refused |
| [Elasticsearch 8.17, thread pools](https://www.elastic.co/guide/en/elasticsearch/reference/8.17/modules-threadpool.html) | Searched | Fixed sizes with bounded queues |
| [SQL Server, memory grant feedback](https://learn.microsoft.com/en-us/sql/relational-databases/performance/intelligent-query-processing-memory-grant-feedback) | Most | A grant is corrected after a run if it was over twice what was used. **It switches itself off for a query whose need swings.** This is learning from live questions |
| [SQL Server, memory grants](https://learn.microsoft.com/en-us/troubleshoot/sql/database-engine/performance/troubleshoot-memory-grant-issues) | Part | A question waits for its grant before it starts |

## 3. Limits on concurrency that adapt

| Source | Read | What it says |
| --- | --- | --- |
| Jacobson and Karels, *Congestion Avoidance and Control* (1988) | Part: opening, section 3 to the rule | Raise by a small constant, halve on loss. Raising by a factor "will oscillate wildly" |
| [Netflix, concurrency-limits](https://github.com/Netflix/concurrency-limits) | The README, whole | The limit follows measured delay; parts of it can be promised to one kind of caller, so writes are not starved |
| Zhou and others, [DAGOR](https://arxiv.org/abs/1806.04075) (WeChat, SoCC 2018) | Part | Waiting time, not response time, shows overload. Windows of 1 s or 2,000 requests; lowers by 5 %, raises by 1 % |
| Cho and others, [Breakwater](https://www.usenix.org/system/files/osdi20-cho.pdf) (OSDI 2020) | Part: abstract, opening, searched passages | Credits from the server, by waiting time. Callers with an old view overshoot |
| [Google, Handling Overload](https://sre.google/sre-book/handling-overload/) | Searched | Limits for each customer, classes of importance; refusing costs too |

Chiu and Jain's paper on raising by steps and lowering by a factor (1989) could not be opened. It is known here only through Jacobson's page.

## 4. What the phone platforms tell an app

| Source | Read | What it says |
| --- | --- | --- |
| [Apple, low-memory warnings](https://developer.apple.com/documentation/xcode/responding-to-low-memory-warnings) | Whole | Warnings are best effort; there may be no time for one |
| [Apple, `os_proc_available_memory`](https://developer.apple.com/documentation/os/os_proc_available_memory) | Whole | Advisory, not to be kept, and not a reason to use as much as possible; the limit changes while the app lives |
| [Android, `ComponentCallbacks2`](https://developer.android.com/reference/android/content/ComponentCallbacks2) | Part | Several levels of warning are no longer sent since API level 34 |
| [Android 17, the memory limiter](https://source.android.com/docs/core/perf/memory-limiter) and [memory budgets for an app](https://developer.android.com/topic/performance/memory/app-memory-budgets) | Part, both | The system can hold an app to a limit by its state, visible or not. Over it, it first puts out clean mapped pages and moves unused memory to compressed swap; the app slows. An app can declare a lower soft budget of its own. **A mapped index is of the kind put out first** (our reading, not theirs) |
| [Android, `lmkd`](https://source.android.com/docs/core/perf/lmkd) | Part | It moved to Linux's pressure figures, since the older signal gave many false alarms |

## 5. Stores that tune themselves, with swings and cost

| Source | Read | What it says |
| --- | --- | --- |
| Storm and others, [*Adaptive Self-Tuning Memory in DB2*](https://www.vldb.org/conf/2006/p1081-storm.pdf) (VLDB 2006). The makers' measurement | Nearly whole; a stretch of section 3.2 and the references not | A pass each 30 s to 10 min; at most 50 % up and 20 % down. From a poor start, 47,029 to 139,110 transactions a minute in about an hour and a half. **Beside a hand-tuned system it is within 1.4 %, not better.** Two databases took two hours to share evenly |
| [IBM, self-tuning memory](https://www.ibm.com/docs/en/db2/11.1?topic=overview-self-tuning-memory) | Through a summarising tool **[check]** | Work whose needs change fast limits what the tuner can do |
| Luo and Carey, [*Breaking Down Memory Walls*](https://arxiv.org/abs/2004.10360). The preprint | Part: opening, 5.4, 6.3.2 to 6.3.4 | Near the best fixed split found by trying all. Larger steps answer faster and swing; so 10 % at most. It does nothing if the step or the gain is too small |
| Huynh and others, [*Endure*](https://arxiv.org/abs/2110.13801). The preprint | Abstract | Another way: **one fixed setting chosen to be good over a neighbourhood of expected work**, up to five times better when the work is not as expected. A plain way that a controller must also answer to |

## What was not found

In five searches we met no published work that compares a controller with a hard ceiling, a schedule and settings by hand for a search library inside another program. That says little: only one of the five came near that question.
