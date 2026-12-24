# Architecture: from one core to a network

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build. What the present
engine already has is listed in [the gap analysis](gap-and-roadmap.md).

## 1. The shape in one picture

```mermaid
flowchart TB
  app[An application: a shop, an LLM host, a phone app] --> ask
  subgraph one[One instance]
    ask[Interfaces: C library, command line, MCP, service] --> plan[Planner: words, weights, filters]
    plan --> core[Search core: segments, scoring, filters]
    core --> merge[Merge core]
    plan -. optional .-> route[Router: who may hold an answer]
    route -.-> trans[Transport, supplied by the host]
    trans -.-> merge
    merge --> ans[Answer: results, origin, coverage]
    store[(Immutable segments)] --> core
    write[Writer: one per partition] --> store
  end
  trans <-.-> other[Other instances of any implementation]
```

Solid lines are always there. Dotted lines exist only when an instance takes part in a network. **An instance
with no network code is a whole search engine**, and the smallest build is exactly that.

## 2. The words used in all these documents

| Word | Meaning |
| --- | --- |
| **Instance** | One running engine with its own store, its own identity and its own policy. Two on one machine are two instances. |
| **Collection** | One body of data that is searched together, such as a shop's catalogue or a person's files. |
| **Partition** | A part of a collection with exactly one owner at a time. Partitions do not overlap. |
| **Owner** | The instance that may write a partition. |
| **Replica** | A copy of a partition's segments on another instance. It answers; it does not write. |
| **Segment** | An immutable, checksummed file set holding some documents and their index. |
| **Realm** | A set of instances under one authority that says who belongs. A person's devices; a company's servers. |
| **Cell** | About a hundred instances in a realm that keep track of each other directly. |
| **Asker** | The instance that received the question from an application and owes the answer. |
| **Leaf** | An instance that searches its own partitions for a question. |
| **Merger** | An instance that joins the answers of several others for one question. A role for one request, not a kind of machine. |
| **Helper** | An always-on instance that holds replicas or summaries for devices that sleep. |
| **Plan** | The question after all decisions: the words, their weights, filters, fields, limits. |
| **Coverage** | The part of the answer that says what was searched and what was not. |

## 3. Layers

Each layer uses only those below it. The present rule of the repository ([layers](../layers.md)) already
separates `core`, `ops` and `interfaces`; this extends it.

| Layer | Does | Must not | Optional? |
| --- | --- | --- | --- |
| **0. Kernels** | Tight loops: decode lists, compare bytes, vector distance. Several versions of each, one answer. | Decide anything about results | The fast versions are; one plain version always exists |
| **1. Segments** | Store and read immutable data; check it | Know about questions | No |
| **2. Search core** | Run a plan over segments and return a ranked list with the reasons | Open sockets, read the clock, choose weights | No |
| **3. Planner** | Turn words into a plan: analysis, spelling, synonyms, weights | Depend on which leaf will run it | No |
| **4. Merge core** | Join ranked lists and coverage under one order | Do any input or output | Always built; a list of one is the simple case |
| **5. Router and roles** | Decide whom to ask, at what width, by when | Change a score | Yes |
| **6. Transport** | Carry messages, prove identity, encrypt | Read a message's meaning | Yes; the host may supply it |
| **7. Interfaces** | Speak to applications | Hold logic of their own | At least one |

**Layers 4 and 5 take bytes and time as input and give bytes and decisions as output. They open no socket.** The
ground: the same logic then runs under a phone app's own networking, under a server's, and under a simulator that
plays a million leaves on one machine with invented delays. It also keeps the engine out of the parts of Zig that
are still moving ([Zig feasibility](zig-feasibility.md#5-networking)). Rejected: a networking stack inside the core, as most
distributed engines have. It would tie every phone build to code it never runs.

## 4. What an instance is

An instance has:

1. **An identity**: a signing key pair. Its name in every message is its public key, with a readable label beside it.
2. **A store**: partitions it owns, replicas it keeps for others.
3. **A capability card**: what it can do and will do. Protocol versions, analysers, fields, largest k, whether it
   merges for others, whether it is on mains power, its rough speed.
4. **A policy**: who may ask, what they may see, how much work it gives away.
5. **A generation set**: for each partition, the owner's term and the last sequence number it holds.

It answers one question the same way whether the asker is the app around it or another instance: the same plan goes
in, the same kind of answer comes out. That is why "one device" and "a thousand devices" need no second engine.

## 5. The same on a phone and on a rack

| Never differs | May differ, and is declared | May differ, and nobody sees it |
| --- | --- | --- |
| The meaning of a plan | Largest k, largest number of candidates | Which kernel runs |
| The score of a document under a plan, bit for bit | Whether vectors are kept, and in what code | Threads, read-ahead, cache sizes |
| The order of results | How many partitions, how fresh | Segment sizes, when merges happen |
| The rules of a merge | Whether it merges or keeps replicas for others | Memory-mapped or read |
| How coverage is counted | Which analysers and languages it knows | |

If a phone leaves something out, such as vectors, its card says so and **the coverage of an answer shows it**. It is never found
out from worse results.

## 6. Four sizes of network

These are different products with different promises. Treating them as one is how such designs fail.

| | **Circle** | **Managed devices** | **Fleet** | **Open federation** |
| --- | --- | --- | --- | --- |
| Example | One family's phones and a home computer | A company's laptops, a chain's tills, a school's tablets | A shop's catalogue on 300 servers | Libraries that each run their own engine |
| Members | Known, often asleep | Hundreds to many thousands, **one authority**, partly asleep | One owner, always on | Independent; some unknown |
| Partition map | Complete, often stale | Complete, partly stale | Complete | Not known in full |
| Scores | One ruler | One ruler | One ruler | One ruler inside a member; ranks between members |
| Asked in parallel by one question | All that are awake: about ten | **All that are awake and powered:** 1,000 as specified, several thousand by the arithmetic ([open](open-questions.md): VQ-311) | All that may match: thousands of servers | Many members, few asked |
| Limited by | Sleep | The devices' own time: 1 % of a core carries about 86,400 all-device questions a day | Cores and bytes at the asker | Trust |
| Promise | Exact over what answered; missing devices named | Exact over what answered; missing ones counted, and named to those who may know | Exact over what answered; normally all | Best effort; shares capped per source |
| Phase | 6 | 7, first part | 7, second part | 8, and only if the evidence asks for it |

**Managed devices** were missing from the first draft. They are the brief's "hundreds and thousands of devices in parallel", and they can be had: one authority solves identity and the map, and most such devices are computers with power. Those asleep are answered for by helpers.

**What about millions?** Millions of devices can belong to a realm and write and search at the same time. **One question does not go to millions by default.** A **wide question** may, once it is designed ([VQ-311](open-questions.md); today's right names at most 1,000 receivers): it is patient, needs a right of its own, and the realm allows a stated
number of them, about one a second for everyone together. The arithmetic is in [distributed search](distributed-search.md#2-how-many-devices-can-one-question-reach).

## 7. Three ways to deploy, one engine

- **Embedded**: the library inside an app. No service, no thread the host did not allow. Today's iPhone and Android use.
- **Local service**: one process on one machine, for several applications or an LLM host.
- **Member**: either of these with a router and a transport added.

## 8. Which parts are optional

Everything above layer 4 except one interface. Also: vectors, spelling help, facets, the fast kernels, self-measurement,
signatures on results (only inside a fleet run by one operator; everywhere else they are required). **Not optional anywhere:** authorization before ranking,
source identity, coverage, checksums, bounded work, the one order of results.

## 9. Choices made here, and what was rejected

| Choice | Ground | Rejected |
| --- | --- | --- |
| Split a collection by document, not by word | A leaf can score alone; one small write touches one place; k per level is exact ([research 5](research.md#5-sending-fewer-than-k)) | Splitting by word. Long lists would travel; each document write would touch many machines |
| Merger is a role per request | No special machines to lose; load spreads | Fixed coordinators |
| One owner per partition | No conflict to merge inside the engine | Many writers with automatic merging ([writes](writes-at-scale.md)) |
| Peers, with helpers that are only stronger peers | Works with no cloud at all, and well with one | Only a central service; or only equal peers |
| No I/O in the logic | Testable, portable, stable | A built-in network runtime |

The decisions the maintainer must take are in [the register](decisions.md).
