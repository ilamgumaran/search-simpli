# A seventeenth comment and pull request 39 answered: a guardrail for the research, and a plan to search 100 GB on a laptop

**Status: Proposed; nothing here is adopted, registered or run.** Written 27 December 2026 for [S8-T50](../../tasks/S8-T50.md) by Claude Opus 5.6. The comment is kept whole as [comment 17](2026-12-24-purpose-bounded-evidence-search-comments.md). Pull request 39's page is taken unchanged: [the plan](../research-track/independent/2026-12-27-laptop-100gb-benchmark.md). A later comment on pull request 39 itself (`issuecomment-8134381222`, 28 December 2026 at 00:30:31 UTC, "Two cheap preflight controls") is kept whole and answered [here](#two-controls-the-comment-on-pull-request-39).

**Whose a figure is:** *(measured)* was measured in this repository at that size; the source is named. *(scaled)* is worked out from a smaller measurement; the rule is named. *(arithmetic)* is a plain sum. *(code)* was read in the source. *(plan)* is the reviewer's. *(reasoning)* is none of these. **No index was built and nothing was timed for this page.**

**The words:** GB is 10⁹ bytes and GiB is 2³⁰, as the plan uses them.

## In short

| | What was said | Is it right? | What follows, and where |
| --- | --- | --- | --- |
| **The comment** | Point the one-page vision back to the founding objective; six things each research proposal should name | **Right about both pages.** Four of the six are asked for today in some form | A recommendation for the next revision. [Held against the vision](#the-guardrail-held-against-the-vision) |
| **The plan** | Seven steps, 100 MB to 100 GB, then a model on the same laptop | **Sound in its method.** Of its sentences and the two comments', 50 are right, 3 wrong in part, 8 not checkable here | [The table](#the-statements-one-by-one) |
| **Two controls for it** | Fix which writer prunes, and ask for progress at each batch; start the deadline's clock when a question was due | **Right,** with every sum | Both worth having, neither adopted. [Weighed](#two-controls-the-comment-on-pull-request-39) |
| **Can today's engine do it?** | The plan does not claim so | **Not beyond about 10 GB inside the plan's own limits** *(scaled)* | [The forecast](#the-forecast) |
| **The repository's rules** | It says it reuses them | Mostly. **Run as written it would judge one set of questions at five stages** | [Against the rules](#the-plan-against-the-repositorys-rules) |
| **What it needs first** | The maintainer's word on budgets | Right | [Four questions](#what-goes-to-the-maintainer), VQ-386 to VQ-389 |

**The first stage that today's engine cannot reach is 25 GB.** Every update holds tables over the whole index in memory, so its peak grows with the index. It passes the plan's 16 GiB somewhere between 6 and 21 GB of text *(scaled)*. At 10 GB it may or may not fit. One single build passes 16 GiB earlier, at about 3 GB.

**With the plain folder command and its default limit it is already 1 GB.** `searchd index --update` counts every file it reads against 512 MiB, also the unchanged ones *(code)*. So a second run reads the same first 512 MiB again and never comes to the rest. Raising the limit, or batches named by a host, gets past this.

**On this machine 100 GB does not fit the disk either:** about 390 GB are free today, and the plan's own rule asks for about 640.

## The pull request's description, whole

> Requested by the maintainer: staged, reproducible 100 GB local text search, substantial offered load, and grounded answers using entirely local LLMs. Implementation agent owns harness and execution; independent reviewer audits results.
>
> One proposed plan only. B0–B6 cover preflight, deterministic actual-text corpus, instrumentation, 100 MB/1/10/25/50/100 GB gates, engine-only load vs local model throughput, pinned baselines, update/crash/rights correctness, relevance and grounded answer evaluation, and safety/resource limits. 10 RPS at 100GB is a proposed initial laptop gate; 50–100 RPS characterize headroom, not a present claim. No source, runtime, format, defaults, data or sealed judgments changed.
>
> Please file B0/B1/B2 first, and return inventory/forecast and smoke/1 GB evidence for independent review. Stop at measurable failure, propose a bounded remedy, then repeat. Do not jump to 100 GB or hide unindexed/waiting inputs. All proposed numeric gates are for the maintainer to accept before counted runs.

## The statements, one by one

**C** is the seventeenth comment, **P** the plan, **PR** the description, **T** the comment on pull request 39 with the two controls. Proposals, targets and rules of method are not in the table.

| # | Where | Statement | |
| --- | --- | --- | --- |
| 1 | C, P | The founding vision's objective: the smallest set of authorized passages that best supports a correct, cited answer | **Right** ([the first vision](../../journey/01-vision.md)) |
| 2 | C | The vision keeps "the eleven principles" | **Right.** Eleven stand there. They are the draft's own, not the first vision's |
| 3 | C | It keeps finding apart from answering | **Right:** principle 9 |
| 4 | C | Its one page stresses exact lists and scale | **Right.** It also speaks of origin, of what was not searched, and of being whole on a phone |
| 5 | C | The one page does not name the founding objective | **Right.** Its head links the first vision and says that it "still stands", but not what it says |
| 6 | C | There is no contradiction between the two | **Right** as far as read |
| 7 | C | A phone stays complete by itself | **Right:** principle 1 |
| 8 | C | Exact means: for a fixed plan and the data that may be searched | **Right:** principle 2 |
| 9 | P | `9274ef6f` is `main`, package 0.14.7 | **Right** |
| 10 | P | The engine reads text, Markdown, code and other text files | **Right:** a file is read when its bytes are text ([CAP-24](../../requirements/cap-24-which-files-are-text.md)) |
| 11 | P | PDF, Office, pictures, sound and film are not read | **Right.** They are counted by kind under `not_read` ([incremental indexing](../../incremental-indexing.md)) |
| 12 | P | The engine needs no model and no network | **Right** |
| 13 | P | The protocol and the measured baseline are there to be reused | **Right** |
| 14 | P | [S9-T2](../../tasks/S9-T2.md) made a generator with fixed seeds and digests | **Right.** It makes the phone's shape, 3.4 MB of text, not a large corpus |
| 15 | P | [S9-T11](../../tasks/S9-T11.md) compares whole answers of two builds | **Right:** `scripts/compare_answers.py` |
| 16 | P | There are tools that hold the five doors against each other | **Right:** `scripts/cross_door.py`. 806 differences are known and listed ([VQ-378](../open-questions.md)) |
| 17 | P | Defaults are 10 MiB a file and 512 MiB a request | **Right** *(code)*. For a folder the second is for one run |
| 18 | P | A file over the limit is reported | **Right:** `too_large`, by name |
| 19 | P | Waiting, unreadable and left-out files can be told apart | **Right:** each has its own count |
| 20 | P | The command line, a long-lived service and MCP are there | **Right:** `searchd serve` and `searchd mcp` |
| 21 | P | HTTP on the loopback address | **Right,** and nowhere else. It takes **one connection at a time** ([service](../../zig-rpc-service.md)) |
| 22 | P | Several readers may be supported; do not assume it | **Right to ask.** Several threads may read one handle of the C library. `serve` works in one thread |
| 23 | P | A search without an index exists | **Right** ([direct search](../../direct-search.md)) |
| 24 | P | FTS5 can be fed the same text and passages | **Right,** and done: [the comparison](../../engine-comparison-fts5.md), up to 100,000 files. The plan does not name it |
| 25 | P | Vectors are optional, and a hybrid may not be supported | **Right:** building from a folder makes no vectors |
| 26 | P | ReleaseFast is the build to test | **Right:** it is the one that ships |
| 27 | P | An update that changes nothing may promise no new generation | **Right:** it does ([CAP-28](../../requirements/cap-28-an-update-that-changes-nothing-writes-nothing.md)) |
| 28 | P | Adding, removing, renaming and labels can be tested | **Right.** A rename is one event from a host; the folder command sees a removal and an addition |
| 29 | P | After a kill: the old or the new whole snapshot | **Right** as the promise. Writers were killed in several tasks, and a test kills one while it writes ([generation lifecycle](../../generation-lifecycle.md)) |
| 30 | P | Large rewrites are a cost to report | **Right:** every update that changes something writes the whole index |
| 31 | P | HYP-2, lazy counts and pruning are candidates | **Right.** None is built for an index that changes |
| 32 | P | A format, the C interface or a default changes only by the normal way | **Right** ([governance](../governance.md)) |
| 33 | P | 626 paired questions for 5 points when 20 % differ | **Right** *(arithmetic, worked again: 625.7)* |
| 34 | P | A first pilot of 40 open questions, twice | **Right:** the protocol's own |
| 35 | P | 100 GB in 4 hours is about 7 MB/s | **Right** *(arithmetic: 6.94)* |
| 36 | P | The protocol's three gates at 0: rights, citations, the exact plan | **Right** |
| 37 | P | The judge is not the model under test | **Right:** the protocol's rule |
| 38 | P | Collections already judged are not used again | **Right:** a rule of [the research folder](../../../research/README.md) |
| 39 | P | A laptop is not a phone | **Right.** The measured baseline says so of its own figures |
| 40 | P | A 48 GB Apple laptop is a fitting profile | **Right:** the repository's Mac figures come from such a machine |
| 41 | PR | One page; no source, format, default or data changed | **Right:** 92 lines in one new file |
| 42 | P | "test batch/**resume**" under the present limits | **Wrong in part.** Batches: yes. A folder run does not resume under the same limit ([below](#what-stops-it-first)). Our own page reads as if it did, so the fault is ours |
| 43 | P, PR | File B0 to B2 first and send the "100 MB/**1 GB**" report | **Wrong in part.** The plan's own table puts 1 GB into B3 |
| 44 | C | The register "(#37, #38)" is linked with the research folder | **Wrong in part.** The register and the folder link to each other. The page of pull request 38 is on its own branch and not in the register's table |
| 45 | C, P, PR | The maintainer asked for this | **Not checkable.** No word of his on it is in the repository |
| 46 | P | What BEIR holds, and its licences | **Not checkable** here |
| 47 | P | What Ollama's interface reports | **Not checkable** here |
| 48 | P | A usable model of 3 to 8 billion parameters fits | **Not checkable** here. Nothing was downloaded |
| 49 | P | What `rg` finds of the same text | **Not checkable:** no run |
| 50 | P | Made-up facts lie outside what a model has learned | **Not checkable.** The arm without search is there to show it |
| 51 | P, PR | No benchmark was run and no sealed judgment touched | **Not checkable.** Nothing in the text speaks against it |
| 52 | T | `searchd apply` and `apply_changes` through `serve` and `mcp` never prune | **Right,** in [the page it names](../../generation-lifecycle.md#retention-pruning-keep_generations-s2-t5) and in the code: they take no such option |
| 53 | T | `searchd index --keep-generations 2` and `ss_apply_changes` with `keep_generations: 2` prune | **Right.** So do `ss_index_folder` and the two imports. An update that changes nothing prunes nothing |
| 54 | T | An open reader may hold the bytes of a file whose name is gone | **Right,** and our page agrees: such a file stays readable until the reader closes. How many bytes the disk then still counts was never measured here |
| 55 | T | 100 GB in batches of 512 MiB is 187 publications | **Right** *(arithmetic: 186.26)*, if every batch is full |
| 56 | T | The sum of all generations is 9.437 TB times the index's ratio | **Right** *(arithmetic)*: 9.4367 with a smaller last batch, 9.4371 with a full one. What it assumes holds today ([below](#two-controls-the-comment-on-pull-request-39)) |
| 57 | T | That sum leaves out scratch, reading and processor time | **Right,** and the scratch is not small: about 0.4 of a generation more |
| 58 | T | Pruning limits what lies on the disk, not what is written | **Right** |
| 59 | T | 1,000 questions of 20 ms, 20 of them held 300 ms: 100 % by one clock, 98 % by the other | **Right** *(worked again)*. The 20 take 320 ms from when they were due |
| 60 | T | The plan's gate is 99 % by 250 ms, and it is not changed | **Right** |
| 61 | T | What the FTS5 documents say | **Not checkable** here. The page was not opened |

**Right 50, wrong in part 3, wrong 0, stale 0, not checkable 8.** The plan's four links inside the repository lead to pages that are there. Its two web links were not opened.

## The guardrail, held against the vision

**The recommendation is sound.** The vision's one page tells how the engine works together with others, and not what a good answer is. A reader who has five minutes never meets "the smallest set that supports a correct answer".

| The comment asks | There today | Not there |
| --- | --- | --- |
| The one page names the founding objective | A link in its head | The sentence itself |
| **1.** The workload it helps | Nothing asks for it. Some hypotheses say it | A line in every registration |
| **2.** What correctness and rights must not change | The principles; the protocol's three gates | Asked of every proposal |
| **3.** What evidence quality improves or stays equal | A pass mark, always | That it speaks of *evidence*: HYP-2 and HYP-6 have marks in bytes and time, which is right for them if "stays equal" is said |
| **4.** The whole cost, with updates, re-ordering and context | "The cost" is asked for, and means the cost of the *run* | The cost of the *thing*. The protocol counts it, for a trial with a model |
| **5.** The experiment that would reject it | **Asked for in full** ([how a hypothesis is registered](../research-track/README.md#how-a-hypothesis-is-registered)) | Nothing |
| **6.** How it is switched off or taken back | For a change in the engine: a rollback (INV-09) | Asked of research. For a form on disk it is the hardest of the six |

- **What we would add** *(reasoning)*: "smallest" needs a number, or it cannot guide anything. The protocol has one: total cost for each correct, grounded answer.
- **What we would not do:** ask the six of pages already registered. A registration is not changed after the fact. They would hold for new ones.
- **Not made here.** The vision and the research folder are being worked on in another task (S8-T49). The two changes would be one sentence on the one page and six short lines in the research track's rule.

## The forecast

### What it stands on

All on the same class of machine: Apple silicon, 48 GiB, 18 processors, ReleaseFast. Where bytes of text are given, the largest folder measured is 112 MB. One larger index is known by its words: 45 million, perhaps 250 MB *(arithmetic at 5.4 bytes a word)*. **So 100 GB is some 400 to 1,000 times beyond anything measured here.**

| Figure | Natural text | Many rare words | Source |
| --- | --- | --- | --- |
| Build in one go | 37 to 51 MB/s | 14 MB/s | [S6-T66](../../tasks/S6-T66.md): 96, 81 and 96 MB |
| Its peak memory for each MB of text | 4.8 to 6.0 MiB | 11.8 MiB | the same |
| Index for each byte of text | 1.76 to 1.82 | 2.59 | the same, names on |
| Passages for each MB | 950 to 1,090 | 500 | the same |
| An update's peak for each MB **already in the index** | 0.66 to 2.06 MiB | 0.87 MiB | [S6-T56](../../tasks/S6-T56.md), S6-T66, [S6-T52](../../tasks/S6-T52.md) |
| Writing an index anew at an update | about 520 MB/s, all of it in memory | | S6-T56: 139 MB in 267 to 269 ms |
| An open handle for each passage | 120 to 154 bytes | | the record's fields *(arithmetic)*; the slope of 22.8 to 72.6 MiB over 58,903 to 398,721 passages (S6-T88, on its own branch) |

**The rule of every scaled figure is a straight line,** by bytes of text or by passages. Nothing shows that the line holds. Two reasons why it may not: an index larger than memory is read from the disk again at every update, and more files make new words.

### The table

Natural text. A range is from the two natural corpora or the two slopes. **Update** means batches of 512 MiB, each writing the whole index anew.

| Stage | Build in one go: time, peak | In batches: how many, time | Peak of an update | Index | Handle after opening | Which is it? |
| --- | --- | --- | --- | --- | --- | --- |
| 100 MB | 2 to 3 s, 0.5 to 0.6 GiB | 1 | the same | 0.18 GB | 0.02 GiB | **measured** at 81 to 96 MB |
| 1 GB | 20 to 27 s, 4.7 to 5.9 GiB | 2, under 1 min | 3 to 5 GiB | 1.8 GB | 0.1 to 0.2 GiB | *(scaled, 10 times)* |
| 10 GB | **47 to 59 GiB: no** | 19, about 10 min | **9 to 23 GiB: open** | 18 GB | 1.1 to 1.6 GiB | *(scaled, 100 times)* |
| **25 GB** | **no** | 47, about 45 min | **19 to 53 GiB: no** | 44 to 46 GB | 2.7 to 3.9 GiB | *(scaled)* |
| 50 GB | no | 94, 2.5 to 2.7 h | 35 to 104 GiB: no | 88 to 91 GB | 5.3 to 7.8 GiB | *(scaled)* |
| 100 GB | no | 187, 9.4 to 10 h | 67 to 204 GiB: no | 176 to 182 GB | 11 to 16 GiB | *(scaled, 1,000 times)* |

The times in batches beyond 10 GB are what the writing alone would take *if* memory sufficed. They are a lower bound.

| Stage | All generations together | For each byte of text | Really written, with scratch | Disk at the peak: text and two generations |
| --- | --- | --- | --- | --- |
| 1 GB | 2.7 to 2.8 GB | 3 | 4 GB | 4.6 GB |
| 10 GB | 180 to 190 GB | 19 | 250 to 260 GB | 46 GB |
| 25 GB | 1.1 TB | 44 | 1.5 TB | 115 GB |
| 50 GB | 4.2 to 4.4 TB | 87 | 6 TB | 230 GB |
| 100 GB | **17 TB** | 172 | **23 to 24 TB** | 460 GB |

*(arithmetic on the ratios above)* **With scratch:** an update writes the word lists twice, in parts and then joined. On the disk that came to 1.40 and 1.42 times the generation: 136.7 MB for 97.5, and 270.5 for 190 ([generation lifecycle](../../generation-lifecycle.md)).

**By which path to 100 GB** *(scaled)*:

| Path | Written | Possible today? |
| --- | --- | --- |
| **One build** | 176 to 182 GB, once | **No.** It wants 465 to 590 GiB of memory, and holds more than 2³² words |
| **187 batches that a host names** | 23 to 24 TB | Not by memory, from 25 GB on. The writing itself has no limit |
| **187 folder runs,** the limit raised by 512 MiB each time | The same, and it reads 9.4 TB of text again | The same |
| **Folder runs at the default limit** | After the first, nothing | **No.** They stand still |

With many rare words: the index is 1.4 times as large, one build takes 2.6 times as long and twice the memory.

### What stops it, first

| Order | What | Where it bites | How sure |
| --- | --- | --- | --- |
| 1 | **The folder command's limit for one run.** Every file read counts, changed or not; files past 512 MiB are left out, "the same ones each time" | **1 GB**, if nobody raises it | *(code: `apply.zig`; a test in `kept_generation_test.zig` says it)* |
| 2 | **Memory of a single build** | 16 GiB at 2.7 to 3.4 GB of text; at 1.4 GB with many rare words | *(scaled, 28 to 43 times)* |
| 3 | **Memory of an update,** which holds tables over all files and passages | **16 GiB between 6 and 21 GB.** Smaller batches move that to 8 to 25 GB and write more | *(scaled)* |
| 4 | **Words in one build:** 2³² | about 23 GB of natural text in one go, whatever the memory | *(code; arithmetic at 5.4 bytes a word)* |
| 5 | **The disk of this machine.** About 390 GB are free today | By the plan's rule (peak, a fifth more, 80 GB kept) 50 GB needs about 360, before any model, and 100 GB about 640 | *(arithmetic)* |
| 6 | **The plan's 4 hours** | between 50 and 100 GB, by writing alone | *(scaled)* |
| 7 | **The plan's 8 GiB for an open engine** | between 51 and 75 GB | *(scaled)*; first questions add to it |

**What does not stop it, by reading:** the number of passages (at most 2³¹ against about 109 million), files, words in the dictionary, and the length of a section (64 bits) *(code)*. **Never tried:** a section file over 4 GiB, which comes first at the 10 GB stage; more than 100,000 files; more than about 11 million different words. In one place a length is made 32 bits without a check (the store of folded words, `fold.zig`). It needs 4 GiB of such words, so ordinary text should not meet it.

### Searching under load

| | |
| --- | --- |
| A word in one file; in 6 % of the files | 9 µs; 146 µs at 100,000 files, 83 MB ([measured baseline](../../measured-baseline.md)). The first should stay so. The second grows with its list |
| **A word in over a tenth of the files** | 0.77 ms at 83 MB, and it grows the same way. **About 0.9 s at 100 GB; past 250 ms at about 27 GB** *(scaled)*. The plan's gate would then depend on the mix of questions, which is not fixed yet |
| **The first question of a caller who sees a part** | 60 to 194 ms at 399,000 passages (S6-T88). At 100 GB **tens of seconds** *(scaled)*, once for each opened handle, so again after each update |
| Many callers at once | `serve` answers one after another. With 2 to 32 clients the plan would measure a queue. Real parallel reading needs a host that calls the library from several threads |
| The load grid itself | Six numbers of clients and five rates, six minutes each: **66 minutes for a stage,** before repeats *(arithmetic)* |

### What the forecast says of the plan

- **100 MB and 1 GB are cheap and safe.** They would test the forecast's straight line. That is worth more than any other step.
- **10 GB is the interesting one:** it decides which of the two slopes is right.
- **25 GB and more would measure a known failure.** The plan says what to do then: record the smallest limit, and propose one bounded change. The limit has a name already: *an update holds the whole index's tables in memory and writes the whole index*.
- **HYP-2's small delta is an answer to the writing, not by itself to the memory:** its fold still makes the whole base anew *(reasoning)*. A build or fold whose memory does not grow with the index is a subject of its own, and no page here has it as a task.
- **A plain baseline may get further than we do.** SQLite FTS5 held 96 MB at its peak where the engine of that day held 1,423, for 100,000 files ([the comparison](../../engine-comparison-fts5.md)). The engine has become leaner since; the shape has not changed. A report must be ready to say so.

**One fault of ours, found on the way.** [Incremental indexing](../../incremental-indexing.md) says that a file left out by the limit is "eligible again on the next run", and "try `--update` again". With the same limit that changes nothing. The sentence, or the counting, needs a small task. It is named here and not mended.

## Two controls: the comment on pull request 39

By the reviewer, 28 December 2026 at 00:30:31 UTC, [on pull request 39](https://github.com/ilamgumaran/search-simpli/pull/39#issuecomment-8134381222). Whole, its heading and all:

> ## Two cheap preflight controls before B0/B2
>
> 1. Pin the writer path and generation retention. `docs/generation-lifecycle.md` (Retention pruning) says `searchd apply` and RPC/MCP apply never prune; `searchd index --keep-generations 2` and `ss_apply_changes` with `keep_generations: 2` do. Old open readers may pin unlinked bytes, so measure actual volume space before/after reader close as well as named file sizes and prune failures. No-op resume must make positive indexed-byte progress or finish; repeated capped resumes with no progress fail. At ideal productive 512 MiB folder batches, decimal 100 GB needs 187 publications. If each writes a full generation proportional to cumulative input, the sum of source-equivalent generation bytes is 9.437 TB times actual index/source ratio (arithmetic, not forecast; excludes scratch/read/CPU). Pruning limits named peak, not aggregate writes. B0/B3 should report productive bytes and total physical/logical writes per batch and compare a separately bounded bulk-build arm before scaling. No silent raising limits.
>
> 2. B2's deadline starts at **scheduled arrival**, not actual dispatch. Invented ledger: 1,000 requests, 20 ms service each, 20 held 300 ms before dispatch. At 250 ms, dispatch-clock measurement wrongly gives 100% on time; scheduled-clock gives 98%, failing proposed 99% gate. The load generator must track scheduled ID/time, actual dispatch/admission/completion, queue wait, dropped or never-issued IDs. Add this negative control along with server stalls/refusals. Record every offered request and reconcile outcomes; don't hide generator saturation. For FTS5 pin content/detail/merge settings and include WAL/merge and citation read-back costs ([official FTS5 docs](https://sqlite.org/fts5.html)); reduced-detail mode only as separate arm. These are harness check refinements, not changed performance gates.

**Neither is adopted or refused here.** If the plan's steps are ever filed, both belong in their files *(reasoning)*.

### Does its sum hold for today's engine?

**Yes. It rests on two things, and both are so.**

- **Each update that changes something writes a whole generation.** So says the lifecycle page. Copying old word lists at the end of an update was measured in [S6-T81](../../tasks/S6-T81.md) and not built. It saved 7 to 22 % of the call's *time* on natural text. The files came out the same to the byte, so it would write no less.
- **A generation is in proportion to all the text so far.** Measured at 24, 81 and 96 MB: 1.83, 1.76 and 1.82 (S6-T66). Beyond that, unknown.

9.437 TB times 1.76 to 1.82 is 16.6 to 17.2 TB, as in the table above. With scratch, 23 to 24.

### The two, weighed

| | 1. Writer, pruning, progress | 2. The clock of the deadline |
| --- | --- | --- |
| **In the plan already** | Bytes written with kept generations and scratch; the cost of all batches; one build apart from batches | Load that does not wait for answers; every offered question accounted for; queue time; success over all offered |
| **What it adds** | The door and its option are fixed beforehand. Free space before and after readers close. **A batch must index new bytes, or be done.** A bulk build as an arm | **The clock starts when the question was due.** Questions that were never sent are counted. A stall *in the generator* as a planted fault |
| **The fault it catches** | A run that stands still: at the default limit a second folder run publishes nothing, and only its count of files left out says that it was not done. Or a ladder driven through `searchd apply`, which keeps all 187 generations: about 17 TB on the disk | A generator that falls behind and so hides the wait. The plan's planted faults sit in the server only |
| **Where** | B0 fixes it, B2 counts it, B3 compares | B2 |
| **What it costs** *(reasoning)* | Few lines in the harness; two looks at the free space for each batch. The bulk arm is one more build at 1 GB: 20 to 27 s *(scaled)* | One more time for each question, and one more test |

**Three things to know when they are built:**

1. **The door that both batches and prunes does not say what it pruned.** `ss_apply_changes` reports neither `pruned_files` nor `prune_failures`; its result is a closed form. Only `searchd index` and `ss_index_folder` do, and `pruned_files` counts two of the seven kinds of file. So the harness must list the folder itself.
2. **A bulk build needs a raised limit from 1 GB on,** said openly: `--max-total-bytes`. That is an option a caller gives and not a change of the default, so it fits "no silent raising limits". By memory it ends near 3 GB. As an arm at 1 GB it is useful; as a stage it is not possible today.
3. **Today's limits,** for the record: 10 MiB a file, 512 MiB a run or request, 10,000 changes a request, and 8 MiB for a line to `serve` or `mcp` *(code)*. A caller may raise the first two only.

**On FTS5:** agreed. [Our comparison](../../engine-comparison-fts5.md) fixes the table, journal, durability, cache and batches, and empties the log inside the timed part. It does not name `detail` or the merge settings, so they were the defaults. A next one should name them.

## The plan against the repository's rules

| | |
| --- | --- |
| **It agrees** | Rights, citations and the exact plan are gates at 0 and never averaged. Failed runs count. Arms: no search, shell tools, FTS5, this engine, the right passages handed over. Tokens kept apart by kind. Intervals over sources. Negative results are kept, marks fixed before the counted run. No judge is the model under test. Raw logs stay local, digests and totals are committed, as in S7-T3 and S7-T4 |
| **It asks more, and well** | Every offered question is accounted for, and success is counted over all offered. A planted fault for each gate before the real run. The larger ratio of earlier stages is used for the next. Coverage as a gate |
| **It asks less** | One main comparison and one main measure; three sets of price weights; the two people who label 100 answers; a result that stops the pilot. The protocol wants these registered |

**Where it would break a rule if run as written:**

1. **One core set of questions at five stages.** A held-out half is judged once ([rule 3](../../../research/README.md#the-rules-for-everything-in-this-folder)). *The way out:* open questions at every stage, and the held-out ones only in one last counted run.
2. **"Do not publish the judged cases."** A generator in a public repository, with its seed, *is* the questions and the answers. And for the shared set the maintainer decided the other way: it lies in git ([VD-84](../decisions.md#taken)). This is his to settle ([VQ-389](../open-questions.md)).
3. **A gate of "not worse by 2 points".** By the protocol's formula it needs about 980 to 3,930 judged questions, when 5 to 20 % differ *(arithmetic)*. The plan names 626, for a *gain* of 5, and leaves this number to be worked out. For step C2 the recommendation is ten points ([VD-83](../decisions.md)). With 626, of which 20 % differ, a true tie would nearly always come out as *inconclusive*: the interval is ± 3.5 points *(arithmetic)*.
4. **B5 beside B3.** A model, a download and a new runtime each wait for the maintainer's word. B5 cannot start beside B3 without it.

**What waits on others:** the arm with an evidence pack does not exist before [C2](../tasks/C2-evidence-pack.md). Tamil questions need people who read Tamil. The second judge for unclear claims is not named.

**What needs no word of his,** by [the track's rule](../research-track/README.md#how-a-hypothesis-is-registered): a program on invented data may start when its task is filed. The generator, the sampler and the 100 MB run are of that kind. The load grid and all that follows are hours of the machine.

## What goes to the maintainer

Nothing is filed before he answers. Each stands in full in [the open questions](../open-questions.md).

| | The question | Recommended |
| --- | --- | --- |
| [VQ-386](../open-questions.md) | How far does the ladder go now, with how many hours and how much disk? | **B0 to B2, then 1 GB, then 10 GB, and stop.** At most 100 GB of disk, one night, and 1 TB written in all. One bulk build as an arm at 1 GB, not as a stage. 25 GB and more only after the engine can build with bounded memory |
| [VQ-387](../open-questions.md) | May a model run on this machine, and of which class? | **Not yet.** After the 1 GB report: one open model of 3 to 8 billion parameters, named with size, licence and digest before the download |
| [VQ-388](../open-questions.md) | Which of the plan's numbers are gates? | **The zeros now.** Speed, memory and hours are reported at 1 and 10 GB and become gates afterwards. "Not worse" by 5 points, not 2 |
| [VQ-389](../open-questions.md) | Who reviews a stage, and where do its raw results and judged questions lie? | **The reviewing agent reviews;** the runner is another. Totals in git, raw logs local. Judged questions in git, as for the shared set |

**Also his, and no question of ours:** the word that he asked for this plan at all. The guardrail needs his yes at the next revision of the vision.

**On this machine today:** Apple silicon with 48 GiB of memory; about 390 GB free; no `ollama`, `llama-server`, `llama-cli` or `mlx_lm.generate` was found on the command path. So "use the preinstalled model" has no object, as far as was looked.

## Pull request 39

- **Taken as it is.** The checkers and the vision's tests pass with the page in the tree. It holds no home path.
- **Its corrections stand here** (rows 42 and 43) and not in the page.
- **B0 to B6 are its proposal.** None is filed.
- **It is not in the reviewer's own register** yet, like the page of pull request 38. That is for the reviewer.

## What this agreement is worth

The comment and the plan are written by a model, and so is this page. That the plan's sentences about the engine are right shows that it read the repository. It does not show that the plan is the right test.

**Not checked.** Any web page or licence. The time a generator needs for 100 GB of varied text: unknown, and with a plain Python program it could be the longest part. FTS5 beyond 100,000 files. What a model holds in memory. How the engine behaves when an index is larger than memory: nothing here has been near it.

**Least certain.**

- **The two slopes of an update's memory.** They differ by three times and come from different corpora and versions, one of them with the test program's own memory in it. Two later points of S6-T81 lie between them (about 1.3 MiB for each MB, with the slice itself taken off *(arithmetic)*). 10 GB hangs on them. With small batches and the lower slope even 25 GB would stand just at 16 GiB.
- **The second for a common word at 100 GB.** One measured point and a straight line.
- **520 MB/s.** Seen when everything lay in memory. At 25 GB of text the index alone is as large as this machine's memory.
