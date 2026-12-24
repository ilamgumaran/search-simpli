# Part i: an instance among others (phases 6 to 8)

**Status: Proposed.** Part of the [design](README.md). Nobody has run this design. Depth, as the task asks: parts, messages by name, and the measures that would start them. Phase 8 is an outline.

## What it is for

In a network each instance searches what it holds, joins what others send, and says what is missing. The core already does the first two after [part f](several-indexes.md). What is left is bookkeeping: whom to ask, whom we still wait for, how much time is left, who may see what. This part puts that bookkeeping into the core **without a socket, a clock or a thread**, so one test can run a million invented instances, and so any host can carry the messages its own way.

## What exists today

`searchd serve` answers JSON-RPC on the local machine only, one caller, no plan, no deadline ([authorization](../../authorization.md)). Rights by root and label are applied before ranking. `generation` numbers one index's states. Nothing else.

**Said plainly first:** two wishes cannot both be had. *Every match, for certain* and *work that stays small as the network grows* contradict each other for questions in plain language, since no card can rule a partition out ([distributed search 11](../distributed-search.md#11-routing-whom-not-to-ask)). This design keeps the first as a number (what was not asked) and never hides it.

## The design

### The boundary *(assumes VD-07 as recommended)*

```mermaid
flowchart TB
  subgraph Host["Host: app, server program"]
    T[transport: sockets, TLS, wake-up]
    I[identity: keys, certificates]
    C[clock, power, network state]
  end
  subgraph Core["Core: Zig, no input or output of its own"]
    N[node: one question's bookkeeping] --> R[router: cards, widths, who]
    N --> L[leaf.run]
    N --> M[merge.join]
  end
  T -- "bytes in, time now" --> N
  N -- "send these bytes to X; wake me at t; answer" --> T
  I -- "proven asker, right" --> N
```

| Call | In | Out | Errors |
| --- | --- | --- | --- |
| `ss_node_open(config)` | own partitions (set of handles with ids), limits, role | node | invalid |
| `ss_node_event(node, now_ms, event, bytes)` | one of: `request` (from the host's own app), `message` (with the proven sender), `done` (what `ss_node_run` gave), `peer_lost`, `tick`, `power` | a list of **actions**: `send {to, bytes}`, `wake_at {ms}`, `answer {id, bytes}`, `run {plan, partition, limits}`, `log {counts}` | `invalid` (nothing changes) |
| `ss_node_run(node, run, bytes)` | the bytes of an action `run`; on a thread the host chooses; may run beside `ss_node_event` | the partition's answer as bytes, which the host hands back by `ss_node_event` as the event `done` | `invalid`; whatever the leaf refuses is an answer and no error |
| `ss_node_cards(node)` | | this node's cards as bytes | |

`now_ms` counts up from any start; only differences are used. **Same events in the same order: same actions.** This is what makes a simulator of a million leaves possible with the true code. New files: `net/node.zig`, `net/router.zig`, `net/card.zig`, `net/message.zig`, in a fourth layer beside operations, a build option ([VD-59](../decisions.md)); it imports `core` only.

`leaf.run` takes milliseconds to seconds, so the node does not call it inside an event: it gives the action `run {plan, partition, limits}`, the host calls `ss_node_run` on a thread of its own choice, and hands the bytes back as an event.

### One question's record

```
Ask    { id (text, 1 to 64 characters, as the messages' schemas), plan, parent, deadline_ms, depth_left u8, width u16, asked []Child, list Ranked, coverage }
Child  { peer u32, partitions []u32, sent_ms, state u8 (waiting, answered, late, lost, refused), hedged bool }     24 bytes + partitions
```

Bounds: at most 256 open asks, 4,096 children in all, bytes kept under one limit; above that new requests get `busy`. An answer is taken only for a waiting child of a known ask and only for partitions that child was given; anything else is dropped and counted ([F-100](../failure-register.md#inside-one-engine-added-by-the-design)).

### Steps of a node

1. **Admit.** Version known? Right valid (below)? Plan within limits? Time left? Else a refusal by its name, before any work.
2. **Split** the named partitions: own; cannot match by card (`skipped`); too old for the request; no copy reachable; the rest to children.
3. **Shape.** Width F = the smallest of: bytes it may receive ÷ (k × 200), merging it can do in time, connections allowed, policy (first value 100, phone 8). Rest ≤ F: ask directly. More: group by cell and hand each group to one strong member, chosen by rendezvous hashing of (question, cell). **So the network, not a setting, decides the levels.** However many levels: all instances a question reaches, mergers counted, are named in its right, so 1,000 at most ([open](#open-and-not-designed-here)).
4. **Time.** Child's time = own remaining − the measured way there − a share for merging, 20 % at first.
5. **Run** own partitions.
6. **As answers come:** join them at once (merging is the same in any order), raise the *score to beat*.
7. **Slow child:** at the 95 % time one hedge to another copy, under 5 % of asks; one retry for a lost child, never after `no_retry_busy`.
8. **End:** all answered, time over, or cancelled. Send what there is. A waiting child's partitions become `late`; a lost one's `unreachable`. The sum is checked before sending.

### Messages by name

The specification's [part 8](../spec/08-messages.md) defines them; here is who uses them: `hello` → `instance_card` (versions, limits, role), `words` → `word_counts` (for a planner), `search` → `answer` (plan, partitions, time left, depth → list, coverage), `fetch` → `text` (winners' text within a byte budget), `cancel`, `cards` → `partition_cards`, `changes` → `changed` (documents for a copy), `erase` → `erased`, and `refusal`. **Segments have no message yet:** how files of an index travel between two of *our* instances is this engine's own affair, and is designed with part g. JSON first (VD-19). A node ignores nothing it does not know in a plan: `cannot_run_plan` (VD-17).

### The leaf's budget

```
Budget { time_ms u32, postings u64, bytes u64, class u8 (typed, collecting, background) }      24 bytes
```

- The search loop looks at the budget every 4,096 postings; the host sets one flag to cancel. That is one add and one compare in the loop, and only in the budgeted copy of it: a local question without budget runs the plain one (S6-T27's lesson).
- **Stopped by budget:** the list so far and the state `partial`, which counts among the missing. (`exact` speaks only of what answered whole: SPEC-ANSWER-09.) And as its bound (`best_not_sent` here, `missing_bound` in the message) the sum of the groups' largest possible parts (weight × (k1 + 1), title included, raised by a factor of 1 + 2⁻¹⁶ against rounding) ([F-101](../failure-register.md#inside-one-engine-added-by-the-design)).
- **Cost known ahead:** the sum of the lists' lengths, from the dictionary. Over the limit: `too_expensive`, before any work.
- **Battery:** the *host* reports power and app state. `role` decides: a phone answers its circle only while its app is open (iPhone) or on power (Android), and is never a merger or helper (VD-16).

### Counting and tracing

What a node counts, what it must never write down, and how a wrong merger is found: [seeing inside](seeing-inside.md).

### Too much work

One queue for each class, short. When full: background work is refused first, then hedges, then collecting, a person's typed question last. Refusals cost less than 1 ms. Each asker has a share, so one cannot fill the queue.

### Rights, before ranking, at the leaf

The host proves who is speaking and gives the core the **right** of the message, as [part 9](../spec/09-rights-ownership-freshness.md) has it (`plan_id`, `collection`, `asking`, `on_behalf`, `labels`, `for`, `wide`, `ends`, `issuer`, `signature`), and one word of its own: that the signature was checked. The core trusts its host for that and nobody else. It checks the plan's id, the end time and whom the right is for, turns the labels into today's scope, and runs. **Roots do not travel**; a root that needs a right of its own gets a label ([VQ-117](../open-questions.md)). A merger passes the right on unchanged and never uses its own.

**Counts** are given per distinct *set of required labels* and only to a member allowed to hold them; a phone gets sums over the sets it satisfies.

### Cards

```
Card { partition, term, sequence, files, passages, total length for each label set,
       ranges of values and dates, filter of words held (9.6 bits a word: 1 % false),
       for frequent words: (largest count, smallest length) }
```

Made from sections the store has (label counts, bounds, values), when it is published. *Arithmetic:* 24,000 different words: 29 KB; a million: 1.2 MB. An owner may send ranges only, or no card, and is then always asked or never, as it wishes. Fuller cards only after VQ-03 shows they save asking.

### Copies and their age

- **Before segments:** a circle's helper holds copies by fetching the whole generation: 17.8 MB for 10,000 small files ([baseline](../../measured-baseline.md)), so not after each note, or the device sends *files* and the helper indexes them itself. The second is the design's choice for phase 6: it is `apply_changes`, which exists.
- **With segments (phase 7):** the owner lists names and checksums, then sends one segment at a time, by two messages still to be designed. A copy checks, writes, syncs, and switches by `MANIFEST`, exactly as a local update.
- Order of states: `(term, sequence)` from the origin section. A higher term wins; the old owner's writes are refused. Who becomes owner is decided by the host's realm service, not by the core.
- Each answer names the state and its age; a request may set a largest age; older copies count as `too_old`. **After a restart without contact the age is not known:** it is `null` and passes no demand (SPEC-RIGHTS-11, 12; [VD-91](../decisions.md#asked-after-the-outside-review)). The host tells the node how long it was away, or that it does not know.
- **Erasure:** `erase` with keys; the node applies it as a removal, merges the segment that held it, and ends every older generation it had kept that still holds the document, whatever `keep_generations` says. `erased` says `done` for a key only when **no current or older generation and no open handle** holds it. Until then the key stands under `pending` with its reason, and the owner asks again (SPEC-RIGHTS-14; [VD-92](../decisions.md#asked-after-the-outside-review)). A running question is not ended for it. A device that was off is asked again and listed as open until it confirms.
  - *Open, before H3:* how the store ends one kept generation at once, and how it knows of handles in *other* processes that have the folder open. Today it knows of neither ([F-110](../failure-register.md#found-by-the-outside-review-open-before-the-network)).

### Versions side by side

`hello` tells the range of plan, message and scoring versions. A plan names one of each. A realm moves in three steps: all can read the new; the planner writes the new; the old is dropped. Partitions that cannot are `mismatch`, not silently lost.

### Two-instance example *(invented)*

A phone asks its circle: itself, a laptop (awake), a tablet (off). Plan made from own counts + the laptop's `words`. Own part 9 ms, laptop 40 ms, tablet never. At 300 ms: joined list; coverage known 3 = answered 2 + unreachable 1; `missing_could_change: yes`, "The tablet was off; last seen yesterday."

### Phase 8, outline

Strangers with their own rulers and rights. Class C: join by rank with a cap per vouching member, or rescore text at the asker with one's own counts (class B). Shown text is checked against its score by the asker. No reputation score (VD-21). Nothing is designed further. **Start only** when two independent parties ask for it and phases 6 and 7 passed.

## Open, and not designed here

The outside review of 23 December found four places where this part promised more than it has. They are put down as open. No step of phases 0 to 5 needs them.

| Before | Open | What stands until then | Where it is kept |
| --- | --- | --- | --- |
| **H1's messages are fixed** | An answer gives numbers for each state and not which partition has which. A part counted twice and another left out add up | A child's sums are checked, hits outside its cover refused. In one process the set names every part itself, so E1 and E2 do not wait | [F-112](../failure-register.md#found-by-the-outside-review-open-before-the-network), [VQ-310](../open-questions.md); VT-NET-11 writes it down as not caught |
| **H3** | How the store ends one kept generation at once, and learns of open handles in other processes; a longest life for a handle | `erased` says `pending` with its reason | [F-110](../failure-register.md#found-by-the-outside-review-open-before-the-network), [VD-92](../decisions.md#asked-after-the-outside-review); VT-NET-13 waits for it |
| **H3** | Which systems' stopwatches go on through sleep | A device that is not sure says `null` | [F-113](../failure-register.md#found-by-the-outside-review-open-before-the-network), [VD-91](../decisions.md#asked-after-the-outside-review) |
| **Phase 7** | How a question is allowed to reach more than 1,000 instances | It is refused before it is sent. A cover with too many names for a message (at 16 characters some 55,000 partitions) as well | [F-111](../failure-register.md#found-by-the-outside-review-open-before-the-network), [VD-94](../decisions.md#asked-after-the-outside-review), [VQ-311](../open-questions.md); no test beyond 1,000 |

## What would start each part

| Part | Measure or event |
| --- | --- |
| `net/` with two nodes | Phase 3 passed; a host app willing to carry messages |
| Cards with word filters | VQ-03: they save over half the asks for questions with a required word, at 1,000 parts |
| Trees | More partitions than F: hundreds of instances |
| Hedges | p99 more than three times p50 in a real run |
| Bounds section | A leaf over half its time in lists that cannot reach the score to beat |
| Segments | [Part g](small-writes.md), trigger (a) |
| Binary messages | Reading and writing JSON over 10 % of an asker's time |

## What it costs, and what it should give

`net/`: 3,000 to 5,000 lines, 60 to 120 KB of library *(guess)*. Asker at 1,000 leaves, k = 100, width 32: about 0.6 MB received a channel *(arithmetic, distributed search 5)*. Speeds: not known.

## What could go wrong

[F-13, F-32, F-46, F-47, F-77, F-78](../failure-register.md) and most of the register's network rows. New: [F-100, F-101](../failure-register.md#inside-one-engine-added-by-the-design).

## How it is proven

1. **Simulator** in the test tree: true `node`, `router`, `merge`; invented leaves; events drawn at random (loss, delay, double, order, crash, old cards). 10,000 questions at up to 1,000 nodes: no wrong sum of coverage, no partition twice, list equal to one sort over what answered. One run with a million leaves, which shows counting and memory only: no right can name so many.
2. **Circle:** 10,000 questions with devices switched off at random: no wrong coverage. A stranger gets a refusal and nothing else, not even a different time.
3. **Managed:** 1,000 instances, mergers among them, answer one question with a right count of the missing; work per device within a factor of two of the arithmetic.
4. **Fleet:** 1 % killed at any time; leaves asked stay flat as data grows tenfold, for questions with a required word.
5. *Stop:* as the roadmap says for each phase. If 4 fails, the honest product is some thousands, all asked (VD-23).

## What it needs from the maintainer

VD-04 to VD-07, VD-13, VD-16 to VD-19, VD-21, VD-23, VD-91, VD-92, VD-94; [VD-59](../decisions.md); for phase 6, a battery and byte limit a day.

## Alternatives refused

- **A network library inside the core.** Each platform's host already has one that its system allows to wake, and a dependency would enter the base mode.
- **A consensus system of our own.** Ownership changes rarely; the realm's service can use a proven one.
- **The node starts its own threads.** Then no test can repeat a run.
- **Leaves asked by MCP.** It is made for tools and consent.

## Weakest point, by its author

Nothing here ran. The clean split "events in, actions out" is known to work elsewhere (from memory, not looked up); what I cannot say is how much of the hard part, keys, waking phones, knowing who is near, it simply hands to the host.
