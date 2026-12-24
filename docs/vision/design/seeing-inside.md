# Seeing inside without writing down questions

**Status: Proposed.** Part of the [design](README.md). What an instance counts, what it may write down, and how a wrong answer is traced. Nothing of it exists or ran.

## The rule

A question is private, and so is the list of files that answered it ([F-31, F-38](../failure-register.md)). So **no word of a question, no path, no key of a document and no name of a person is written anywhere by the engine.** Today's project keeps this rule for its reports; a network gives it more places to break.

Less obvious: **a `plan_id` is a trace of the question too.** It is a plain hash of the plan. Who holds a log can work out the ids of a thousand likely questions and look them up. So it does not go into a log either.

## What is counted

In memory, per handle and per node, as sums since start. The host reads them by `ss_status` (on one device) or the action `log {counts}` ([part i](instance-among-others.md)). The engine writes no file.

| Counted | By |
| --- | --- |
| Questions asked and answered; refusals | code of the refusal; class (typed, collecting, background) |
| Time: whole, own part, waiting, joining | buckets that double, 1 ms to 32 s. No single value |
| Partitions named, answered, and each state of the missing | the ten states of the specification |
| Bytes in and out; messages; hedges sent and won | kind of message |
| Queue: longest, refused | class |
| Lists read, from the cache or decoded; tables made again | table |
| Writes: how many, bytes, files kept; prune failures | |
| **Alarms**, one number each: sum of coverage did not fit, answer for a partition not asked, bad hash, signature that fails, lower term, score that could not be recomputed | kind. Any but 0 is a fault of somebody |

Counts of fewer than three questions are not sent off the device: "one question at 23:10 took 40 ms" is about a person.

## What a node keeps of a question

Nothing after its end, by default. With tracing on, by the operator for a stated time, a ring of the last 1,000 in memory:

```
{ mark [16], age_s, partitions [], sequence of each, state of each, items returned, time_ms, bytes, refused_by }
```

`mark` is a keyed hash of the ask's own `id`, not of the plan. The key is random, made at start, and never leaves. Whoever has the `id` may ask this node for the row of its own question; nobody else can tell from a ring what was asked, or even that two rows were the same question.

## How a wrong answer in a tree is found

**By asking again, not by reading logs.** The rules give the means: same plan, same data, same list for every shape of tree (SPEC-MERGE-11).

1. **The asker keeps** plan and answer on its own device, if its user reports the answer. They are the user's; nobody sends them.
2. **Is it the data?** Ask the same plan again. Another `data_digest`: something was changed in between; compare the `sequence` of each partition.
3. **Is it the tree?** Ask each partition alone, with no merger between, and join at the asker. An equal list: the tree is right, and the fault is in a leaf or in the plan. A different one: a merger is wrong.
4. **Which merger?** Halve: ask through one child, then its children. With fan-out 32 and three levels at most about a hundred questions, or three rounds.
5. **Which leaf?** Each hit's score is recomputed from the counts it carries (SPEC-ANSWER-07). A hit that does not fit names its partition. A *missing* hit is found only by one who holds the document: its owner runs `explain` there, below.
6. **Whose rights?** The same plan with the same right at another copy of the partition.

**`explain`, on one device, for one's own index:** plan and one document in; out come the group counts, the score with its parts, and the first reason why it is not in the list (*right, filter, required word, below the k-th by so much, cap, not in this state*). It is the loop of `leaf.run` for one file. It is a local call only: over the network it would answer "is there a document with …" for a stranger.

## What it costs

Counters: a few hundred bytes a handle, an addition here and there at the end of a question, none in the loops. The ring: about 100 KB, off by default. `explain`: 150 lines *(guess)*, with E2, since that is the first step with parts.

## How it is proven

VT-DOOR-01 (planned, step A0) looks for a word of a question in any log or report. **VT-NET-23:** 10,000 questions with rare made-up words through the simulator, tracing on; then every counter, ring, action and error text of every node is searched for those words, for the documents' keys and for the plan ids: none. And of twenty faults planted in a merger or a leaf, the steps above name the right node each time.

## Alternatives refused

- **A trace id that follows the question,** as services do. It ties the logs of all members together: exactly the profile of a person that must not arise. In a fleet run by one operator, the operator's transport may add its own.
- **Sampling whole questions "to improve quality".** Never by the engine. A host may ask its user.

## Weakest point, by its author

Step 3 asks everyone. In a fleet of ten thousand partitions that is the dearest question there is, and only an operator will be allowed to ask it.
