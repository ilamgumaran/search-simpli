# Failure register: what can go wrong

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build, and **no limit in this table is built**
unless a file of the present engine is named.

One row per failure. **Open** says what the design does not solve. An empty "open" would be a claim; there are few.
Rows are never deleted. A new one gets the next number ([how to add one](governance.md)).
"DS" is [distributed search](distributed-search.md), "WS" is [writes at scale](writes-at-scale.md), "HA" is [hardware adaptation](hardware-adaptation.md).

## Answers that are wrong

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-01 | Scores from different rulers are compared | One source fills the top | Class in every result; a test against one combined index | Weights in the plan; classes never mixed silently (DS 3, 10) | Class C has no true order |
| F-02 | The same document scores differently on two machines | Order changes between runs, doubles survive | Conformance vectors with exact bits; a digest per release | No logarithm at the leaf, fixed order of operations (DS 3) | Not yet run on x86-64 |
| F-03 | A level sends fewer than k | Good results missing, nothing said | Test over random trees | k at each level; less only when labelled | None known |
| F-04 | A step that depends on the whole list runs inside the tree | Slightly wrong order, differs with the tree | Same question through two tree shapes must agree | Those steps only at the asker (DS 4) | New ranking ideas will be tempted; a reviewer must ask |
| F-05 | Doubles push out real results | Ten copies of one file | Distinct keys in top k | Doubles removed at every level before the cut | Near doubles |
| F-06 | One document counted lost, because its double was dropped with the better origin | Wrong or missing source | `also_at` list | The better-placed copy stays; others listed | List may be short |
| F-07 | Leaf ignores a filter it does not know | Wrong or **forbidden** results | Conformance: an unknown field must be refused | Refuse, never ignore (DS 18) | None known |
| F-08 | Leaf expands words by its own dictionary | Different questions, one list | Plan's hash echoed in each answer | The plan is final; no expansion at the leaf | The present engine expands locally; must change |
| F-09 | Stale counts | Slightly worse ranking everywhere | Age of the counts in the trace | Scores still comparable; counts refreshed | How old is too old: measure |
| F-10 | Fusing words and vectors at the leaf | Rank 1 of a poor leaf beats rank 3 of a good one | Test against one combined index | Lists merged apart, fused once | Twice the traffic |
| F-11 | Approximate vectors lose the best passage | Good answer absent | Recall against the exact scan (INV-05) | Exact second pass; exact scan below a size | Recall differs per data set |
| F-12 | A narrow filter breaks the vector graph | Few or poor results | Recall per filter width | Exact scan of what passes when it is small | The switching point |

## Answers that are incomplete

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-13 | Part of the network did not answer and nobody says so | "No results" that means "not searched" | Coverage must add up | Parent counts silent children (DS 8) | The reader may ignore it |
| F-14 | A merger dies with its branch | A whole region missing | Same | Second choice once, if time remains | Costs time when it matters |
| F-15 | A routing card is old | New documents never found | Card sequence against the owner's; audit questions | Changed partitions are asked anyway | Depends on being told of the change |
| F-16 | "Unlikely to be good" used as "cannot match" | A steady blind spot | Asks a small share anyway, compares | Two card kinds; a separate count | Rare topics suffer first |
| F-17 | The map itself is incomplete | 100 % coverage of a part | Map version; members compare maps | `map_complete` | In an open network it is never complete |
| F-18 | Partial answers become normal | Quality sinks, no alarm | Share of incomplete answers is a watched number | A target per realm; below it the realm is "unhealthy" | What target |
| F-19 | Page two overlaps page one | Repeated or lost results | Generation digest in the cursor | `moved` mark | Exact paging over moving data does not exist |
| F-20 | Counts are taken as exact | "1,204 red shoes", really 1,350 | Error bound beside each count | Kind of count is part of the number | People read the number only |

## Sources that are stale or hostile

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-21 | An old copy answers as new | A price from last week | Age and sequence in every result | `max_age`; too old means not counted | A copy that lies about its age: signed heartbeat from the owner bounds it |
| F-22 | A leaf invents scores | Its results always win | Asker recomputes from the passage | Drop and mark (DS 17) | Costs work per winner |
| F-23 | Text stuffed with likely words | High and true score | Share of top results per source; repeated-word shape | BM25 flattens repetition; caps; realm weights | **Not solvable by ranking alone** |
| F-24 | Planted text steers a language model | A confident wrong answer with a citation | Origins shown; disagreement between origins | Text is data, never instruction; ask for independent origins | **Open for everyone** ([research 7](research.md#7-strangers-and-peers)) |
| F-25 | A merger drops what it dislikes | A source never appears | Direct questions to sampled leaves | One question in a thousand at first | Rare targeted dropping |
| F-26 | One party, many names | Caps useless | Joining rate per voucher | Membership by the realm's authority | An open network has no cure |
| F-27 | Free riders | Few answer, many ask | Work given against work taken, per realm | Helpers sized for it; quotas | Fairness is a policy |
| F-28 | A stolen device or key | A member that is not one | Odd use; owner's report | Short membership, removal list, keys in the system's store | Time until all have heard |
| F-29 | A segment damaged or altered in transit or on disk | Wrong text, crash | Checksums now ([manifest](../manifest-format-v2.md)); signatures later | Refuse and fetch again | Damage before the first checksum |
| F-30 | A crafted message or segment crashes many | Rows of dead leaves | Canary first; fuzzed parsers | Bounded parsing, sizes checked first | One unknown fault is enough |

## Privacy and rights

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-31 | The question itself is private | It does not show | By design review | Ask few; no names; no logs of text | Whoever is asked sees it |
| F-32 | Hidden documents leak through scores, counts or time | A stranger learns a word exists | Tests with and without the hidden document must be equal | Rights before ranking; the asker's weights come only from counts it may see (DS 16) | Time: 13.1 against 7.4 µs is recorded today ([authorization](../authorization.md)) |
| F-33 | Cards and counts reveal content | A list of words is a list of interests | Review of what a card holds | Stay in the realm; coarse or none by choice; rare words left out | Leaving out rare words weakens routing for them |
| F-34 | A merger uses its own rights for another's question | Someone sees too much | Leaf logs the end person's right | The asker's signed right travels; the merger's is never used | Rights that change during a question |
| F-35 | A right is withdrawn, a copy does not know | Old access goes on | Age of the rights list | Rights have an end; a copy with an old list refuses | The window between |
| F-36 | "Something was hidden from you" is itself a secret told | A name appears in coverage | Review | `undisclosed` without names | Honest and secret pull apart here |
| F-37 | Erased data lives in a copy or a cache | It is found again | Confirmations per copy | Marks, end dates, full state after long sleep (WS 7) | A device that never wakes |
| F-38 | Search text in reports and logs | A diagnostic file with a private question | Scan of reports | Reports hold numbers and settings only | Hosts write logs of their own |

## Load and time

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-39 | One slow leaf holds all | Long tail | Time per level | Time budget; one hedge | Costs a little work |
| F-40 | Retries multiply | Load rises as service falls. Three layers of four attempts make 64 | Attempts per question | One level retries, once, within 10 % | A host application adds its own retries |
| F-41 | Hedges under overload | Same | Share of hedges | Under 5 %, off when loaded | Setting for small networks |
| F-42 | All answers arrive at once and packets drop | Delay at the merger only | Loss at the merger | Width limited by bytes; a little spread | Needs real networks to test |
| F-43 | Long queue of work no one waits for | Busy, and nothing useful done | Age in queue | Short queues; expired work dropped | |
| F-44 | Everybody wakes at once | A wall at eight o'clock | Arrivals per second | Random spread; newest state only | A failure can still synchronise them |
| F-45 | One popular partition | One owner hot, others idle | Load per partition | More copies; cached answers by plan and generation | Popular **and** fresh |
| F-46 | A question that is very costly | One pattern stops a device | Work counter | Bounded steps, as `scan` has a time limit now ([decision 0006](../decisions/0006-pattern-search.md)) | |
| F-47 | **Cost grows faster than data** | Each new device makes each question dearer | Leaves asked per question, watched | Route first; stop condition in phase 7 | Whether routing is good enough on real data: the main risk |
| F-48 | Cards, membership and counts cost more than searching | Steady traffic at rest | Bytes per device at rest | Cells; grouped updates; a cap per day | |
| F-49 | Battery and data plan drained | An angry owner | Bytes, wakes and time per day, shown to the owner | Off by default; daily limits | True energy is hard to measure |

## Time, partitions of the network, versions

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-50 | Clocks wrong | Wrong winner, wrong age, expired member | Offset between members | Order by term and sequence; durations; clocks only for certificates | A device with a clock years off cannot join |
| F-51 | The network splits | Two halves, each sure | Members missing together | Each half answers with coverage; owners cannot change without a majority | The smaller half cannot replace a lost owner |
| F-52 | Two owners at once | Two truths | Two sequences in one term, or an old term | Higher term wins, lower refused (WS 3) | Writes of the old owner not yet copied: kept aside, shown, not merged silently |
| F-53 | Slow member accuses healthy ones | Members flap in and out | Flap rate | Suspicion first; doubt yourself when slow (SWIM, Lifeguard) | |
| F-54 | Different versions answer | Some features silently absent | Version in each card and answer | Refuse unknown; `version_mismatch` | Long tail of old phones |
| F-55 | A bad version reaches all | Everyone fails together | Canary realm | Step by step, way back kept | A format that older versions cannot read |
| F-56 | Upgrade forces all indexes to be rebuilt | Hours of work on every phone at once | Rebuild count | Two versions readable; spread | Has happened in small: an older library cannot open a newer index |

## Storage and hardware

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-57 | Each small write rewrites everything | Flash wear, delay, traffic | Bytes written per byte changed | Small segments (WS 4). **True today** | Phase 4 |
| F-58 | Segments pile up | Search slows week by week | Segment count | Bound; merge or refuse | Merging needs power a phone lacks |
| F-59 | Disk full in a write | Broken index | Space check | Publish only whole states, as now ([publication](../publication-recovery.md)) | |
| F-60 | Tuning changes an answer | Two devices differ | Same questions, every path, equal bytes | Only neutral settings are tuned (HA 5) | |
| F-61 | A processor lies about a feature | Crash, or **wrong numbers** | Self-check against the plain path at start | Exclusion list; off switch | Faults that depend on heat |
| F-62 | Tuning picks a worse path | Slower than without | Compare with the plain default in the report | Keep default unless clearly faster | A quiet test, a busy life |
| F-63 | The system kills the app for memory | Search "crashes" | Kill reports | Bounded memory, mapped files, one answer at a time | Limits are not published |
| F-64 | An index folder in a synced folder | Two writers, broken files | Refusal | Rule exists now ([generation lifecycle](../generation-lifecycle.md)) | |

## People and process

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-65 | We build a network nobody needed | Much code, one user | Stop conditions per phase | [Roadmap](gap-and-roadmap.md) | Hope is persuasive |
| F-66 | The phone engine gets worse for the network's sake | Slower open, larger library | Size and time gates per release | Network parts are left out of the small build | |
| F-67 | The specification describes our code, not a protocol | No second implementation | Second implementation of the merge core in phase 3 | [Specification](specification-outline.md) | Who writes it |
| F-68 | A claim in these documents is wrong | A decision on sand | Disputes, dated sources | [Governance](governance.md) | Some sources were read in summary only |
| F-69 | Quality tuned to a test set | Better numbers, worse search | Held-out sets | INV-11; new questions each phase | |

## The five that worry us most

1. **F-47.** If routing cannot keep the number of leaves small on real questions, a large network is not affordable, whatever else works.
2. **F-24 and F-23.** Planted or stuffed text in open networks. No known cure. It is why strangers come last.
3. **F-13.** Not the detection but the reader: a person or a model that takes a partial answer as whole.
4. **F-57.** True today. Everything about writing at scale waits for it.
5. **F-31.** People will expect a private question. In this design it is private only from those who are not asked.
