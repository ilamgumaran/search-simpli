# Writes at scale: millions of devices writing and searching at once

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build. Numbers marked *arithmetic* follow from the
stated assumptions.

## 1. In short

- **Every piece of data has one owner, and only the owner writes it.** Millions can write at once because they write different things.
- Writing never waits for a network. A device writes its own partition, and can search it at once.
- Copies receive finished segments, not commands. They never index again and never argue.
- Freshness is a number in every answer, not a word in a brochure.
- When there is too much work, it is refused openly, in a known order.

## 2. What "at the same time" can mean

| Reading of the brief | Possible? | How |
| --- | --- | --- |
| Millions of devices each write their **own** data and search it | Yes. No device waits for another | One partition per owner |
| They also search **each other's** data, where allowed | Yes, through helpers and routing | [Distributed search](distributed-search.md) |
| Every write is visible to every searcher at once | **No.** News needs time to travel, and devices sleep | Age stated; "at least this new" can be asked for |
| Millions write the **same** document | Not in the search engine | The application merges, then its result has one owner |

## 3. Who owns what

A **partition** has one owner and a **term**, a number that rises each time ownership moves. Each published change has a **sequence number**
within the term. (term, sequence) orders everything about a partition. No clock is needed.

- **On a device:** its partitions are its folders, notes, messages. The device owns them until its person moves them.
- **In a fleet:** partitions of a catalogue are owned by servers. If one dies, the realm's authority gives its partition to a replica with a **higher term**. Everyone
  refuses segments of a lower term. So an owner that comes back from a long pause cannot overwrite the new one.
- **Changing owners needs agreement,** by a small, ordinary consensus group per realm (three or five members), used only for this and for membership. Never for writes or searches. In a circle, the
  owner is a person's choice and no vote is needed.
- **A lost phone in a circle.** Its person says so on a device that holds the circle's authority. That device signs a higher term and names a new owner, which starts from the newest copy at a helper. The old phone is refused from then on. What it had not copied is lost, and if no copy existed, all of it is.
- **A phone restored from a backup** gets a new instance identity and a higher term before it writes. Otherwise two devices write different things under the same numbers ([F-70](failure-register.md)).

This is today's rule grown up: one writer per index, held by `WRITER.LOCK`, and generation numbers that only rise
([generation lifecycle](../generation-lifecycle.md)).

**Rejected: many owners with automatic merging** (CRDTs) inside the engine. They fit counters, sets and shared text. But whether two versions of a price, a contract or a song
title "merge" is not a question a search engine can answer. An application may use a CRDT and give its result to the engine.

**Conflicts that still occur.** One file edited on two devices before they meet: these are two documents, in two partitions, with two origins. The search
shows both and says so. It does not choose a winner by clock time. Clocks are often wrong, and one person's work would vanish.

## 4. One write, step by step

1. The change is analysed on the owner and written as a small new segment. Deletions are recorded as marks.
2. It becomes visible on this device when a new manifest is published. **A device reads its own writes, always.**
3. Later, small segments are merged into larger ones, when there is power and time.
4. Copies fetch the new segments, checked by hash, then the manifest. They change from one whole state to the next, never through a half one.
5. The cards (words, ranges, counts) go to the cell with their sequence number.

### Does the store have to change?

For a network with copies and for large bodies of read text: yes. **For today's phone alone: less than the first draft said.** The figures, side by side:

| | Many read files | Shaped like the project's phone |
| --- | --- | --- |
| The index | 100,000 invented files, all read, with an unusually large vocabulary | About 1,700 read files, 80,000 waiting entries (names known, text not fetched) |
| One small change writes | 166.9 MB ([measured baseline](../measured-baseline.md); 7 December, not taken again since the write path changed) | 24.4 MB, of which 19.3 MB (79 %) is the **waiting list**, held in two places ([S6-T58](../tasks/S6-T58.md)) |
| Would segments for documents help? | Yes, greatly | Little. The list would still be rewritten |
| What the measurements point at | Bytes | **Memory.** Updates were 3.2 % of the phone's round (S6-T58, rulings 11 and 12) |

Such term-heavy bases "are not a library's" ([next](../journey/03-next.md)). And since 0.13.16 an update that changes nothing writes nothing ([S6-T56](../tasks/S6-T56.md)). The folder's growth from 17.8 to 196.2 MB over ten updates at 10,000 files is ten *kept* generations, a setting and not a cost of the method.

**The project once decided against segments:** "Merging exists to avoid exactly that rewrite at sizes we do not have" ([Luxir learnings](../research/2026-10-luxir-learnings.md), section 5). What has changed since: bases of 100,000 files are measured, and this vision adds copies on other instances. What has not: no real user's library of that size is known to us. So the old decision still holds for a lone phone.

**Hence two steps, not one rewrite:**

1. **The waiting list once,** and kept apart from what an update of text must rewrite. A small format step. It helps today's phone: about 10 MB less per update (S6-T58, candidate 4).
2. **Small segments,** only when a measure asks for them: copies sent between instances, or a real library whose read text makes updates dear. Until then a copy can be sent as changed documents and indexed again by the helper, which the [specification](specification-outline.md#1-what-it-fixes-and-what-it-leaves-free) allows.

**With small segments** a change costs about its own size, then a share of later merging. If each merge joins about ten, a byte is
rewritten once per level, so some 3 to 5 times in all (*arithmetic*, to be measured). The bounds: at most a stated number of segments, and an answer **equal bit for bit** to that of one fresh index. The plan's weights make that easier: they do not depend on how the data is cut.

**What segments put at risk,** and phase 4 must show unharmed:

- the publish that survives a crash at any point, built over many tasks;
- "an update equals a fresh build byte for byte", today's strongest test. It would become "the same answers as a fresh build", which is weaker;
- one dictionary per index, on which folding, spelling and the title field rest;
- the memory and opening times won in S6-T34 to S6-T64: several segments mean several dictionaries.

## 5. What is copied, and when

| What | To whom | When | Size |
| --- | --- | --- | --- |
| Segments | Replicas and helpers | After publishing; for phones grouped, on Wi-Fi and power | The change |
| Cards | The cell | With segments, or after a stated change in content | Kilobytes to a megabyte |
| Counts | Summed per cell and realm | Every few minutes | Small |
| Membership | The cell | When it changes | Small |

**A phone's choices,** by its owner, per partition: (a) nothing leaves; (b) a card only; (c) an encrypted copy the helper **stores but cannot search**, a
backup; (d) a replica the helper can search. A helper that searches can read. We know of no cheap way around that, and the choice must say so in plain words.

**How many copies.** In a fleet three, by default, in different failure places. In a circle, one helper is useful and two are comfortable.

**Is a write safe?** The writer may ask to be told when n copies have it. The default for a device: safe when on its own storage, `copies: 0` shown until one exists.

## 6. Freshness, stated

Every part of an answer has the partition's (term, sequence) and its **age**: how long since the serving copy last knew itself to be current with the owner. Age is
measured by the copy's own stopwatch from its last contact, plus the owner's stated age then. No clocks are compared.

A request can say:

| Request | Meaning | If it cannot be met |
| --- | --- | --- |
| `any` (default) | Whatever is there, age shown | |
| `own_writes` | At least the sequence I wrote | Ask the owner; else the partition is `too_old` in coverage |
| `max_age: 60 s` | Not older | Same |
| `at_least: {partition: sequence}` | From a known point on | Same |

**Prices and stock** change faster than text should be indexed. They are **side values**: small numbers beside the segment, updated in place by the owner and applied when
filtering, with an age of their own. Even so, a shop must ask its own stock system before it sells. Search is not a ledger.

**A mixed view.** An answer from a hundred partitions is not one moment in time. It is a hundred moments, each known. A single moment over all would need every owner to agree at each
write. The engine does not offer it.

## 7. Deleting, and being forgotten

- A deletion is a mark with a sequence number. It hides the document at once where it is known, and the bytes go when segments merge.
- **Copies.** A copy that was away for long could bring a deleted document back. So a copy older than the time marks are kept (first value 30 days) must fetch a new full state before it answers.
- **Erasure** is a stronger request: the owner rewrites the segments now, and each copy confirms. The report lists who has confirmed and who has not. **A device that is
  switched off cannot confirm.** The report says that; it does not wait for it silently.
- What the engine cannot reach (screens, logs of other applications, a language model's context) is outside, and is said to be.
- **Keeping** is the opposite need in banking: records that may not be removed. A partition can carry "keep until", and an erase request against it is refused with the reason. Which duty wins is for
  the operator and the law ([use cases](use-cases.md#5-banking)).

## 8. Load: what is refused, and in what order

**Limits first.** Every instance has fixed limits on work at one time, memory, queue length and age in the queue. All queues are short. A request that will not finish in
its time is refused at the door.

**The order of giving up:**

1. Merging of segments and rebuilding of cards wait.
2. Background and speculative questions are refused.
3. Hedges stop.
4. Copies fall behind; their age grows, and is shown.
5. Wide questions get fewer partitions, shown in coverage.
6. Questions from others are refused, `busy`.
7. The owner's own questions, and last of all the owner's own writes.

**Never:** a dropped write that was confirmed; an old answer shown as new; a smaller answer shown as whole.

**If writes come faster than they can be indexed,** they are kept in order and `pending` is shown with the count. The engine already reports pending files
([search_knowledge result](../../contracts/tools/search_knowledge.result.schema.json), `pending_files`). When that store is full too, new writes are refused with an error. They are not accepted and lost.

**All at once.** A million devices that wake at eight in the morning, or after a failure, look like an attack. So every regular action has a random spread, a returning device takes
the newest state and not each step between, and helpers limit how many they serve at one time.

## 9. The load, worked out

A million devices, 100 small changes a day each, 2 KB of new segment per change, 10 questions a day each, of which 3 go beyond the device. All *arithmetic*:

| Flow | Total | Per device | Per helper (one per 1,000 devices, two copies) |
| --- | --- | --- | --- |
| Changes sent once | 200 GB a day | 200 KB a day | 400 MB a day |
| The same, if copies also fetch every merged segment (3 to 5 rewrites) | 0.8 to 1.2 TB a day | 0.8 to 1.2 MB a day | 1.6 to 2.4 GB a day |
| Questions beyond the device | 3 million a day, 35 a second on average | 3 a day | If each question touches 20 helpers: about 0.7 a second |
| Questions if sent to all devices | 3 × 10¹² leaf searches a day | 3 million a day | |

**The second line is the true one** unless copies merge for themselves. The first draft forgot it. A copy can do so only if the segment format fixes the merge rule so that both sides get the same bytes. That rule is to be tried when the format is designed; until it is shown, count with the second line.

The load is small **because** of ownership, helpers and routing. The last line is the same traffic without them. Peaks may be ten times the average, and the assumption "touches 20" is the one that decides
everything: it must be measured on real questions before anything of this size is promised.

## 10. What is open

- How many segments a phone can carry before search gets noticeably slower: to be measured (phase 4, second step).
- Who runs helpers for people who have none, and who pays. A product question, not an engine one. [VQ-05](open-questions.md).
- How to hide the pattern of writes from a helper. No answer yet.
- How long deletion marks live in a circle where a device may sleep for months. [VQ-08](open-questions.md).
