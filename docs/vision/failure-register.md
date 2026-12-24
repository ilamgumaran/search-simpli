# Failure register: what can go wrong

**Status: Proposed.** Part of the [draft vision](README.md). Nothing here binds a build, and **no limit in this table is built**
unless a file of the present engine is named.

Three things to keep in mind when reading a limit. F-13, F-17, F-21, F-27 and F-37 hold **only if the reporter is honest**: a merger can say "late" for what it dropped, a copy can confirm an erasure it did not do. F-39, F-41 and F-45 need a **second copy**, which a personal partition often lacks. F-25 and F-29 need
**signatures**, so these are now required outside a single operator's fleet.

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
| F-05 | Doubles or caps push out real results | Ten copies of one file; a result lost and nobody told | Random trees against one index, with one cap and with two (suite S4) | Doubles by key and **one** cap at every level; a second cap only at the asker, over a longer list (DS 4) | Near doubles; copies of different age, where one document has two scores |
| F-06 | One document counted lost, because its double was dropped with the better origin | Wrong or missing source | `also_at` list | The better-placed copy stays; others listed | List may be short |
| F-07 | Leaf ignores a filter it does not know | Wrong or **forbidden** results | Conformance: an unknown field must be refused | Refuse, never ignore (DS 18) | None known |
| F-08 | Leaf expands words by its own dictionary, or runs another plan than it names | Different questions, one list | **Not by the plan's hash**: echoing it proves nothing. The asker recomputes the winners' scores; suite S3 for honest faults | The plan is final; no expansion at the leaf | A leaf that leaves out good results shows nothing (F-25). The present engine expands locally; must change |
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
| F-19 | Page two repeats or loses results | A variant from page one comes back | Generation digest in the cursor; random trees, page two against one index (S4) | The cursor carries the place **and the groups already shown** (DS 13); `moved` mark when a leaf's data changed | Exact paging over moving data does not exist |
| F-20 | Counts are taken as exact | "1,204 red shoes", really 1,350 | Error bound beside each count | Kind of count is part of the number | People read the number only |

## Sources that are stale or hostile

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-21 | An old copy answers as new | A price from last week | Age and sequence in every result | `max_age`; too old means not counted | A copy that lies about its age: signed heartbeat from the owner bounds it |
| F-22 | A leaf invents scores | Its results always win | Asker recomputes from the word counts and lengths in the hit, and counts the words in the fetched text | Drop and mark; no text means marked `unchecked` (DS 17) | **Shows only that score and text agree.** An invented text with a true score passes |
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
| F-32 | Hidden documents leak through scores, counts or time | A stranger learns a word exists | Tests with and without the hidden document must be equal, also for documents that need **two** labels | Rights before ranking; counts per distinct **set** of required labels, and only the sums of sets the asker fully satisfies (DS 16) | The member that adds sees every set's counts. Time: 13.1 against 7.4 µs is recorded today ([authorization](../authorization.md)) |
| F-33 | Cards and counts reveal content | A list of words is a list of interests | Review of what a card holds | Stay in the realm; coarse or none by choice; rare words left out | Leaving out rare words weakens routing for them |
| F-34 | A merger uses its own rights for another's question | Someone sees too much | Leaf logs the end person's right | The asker's signed right travels, bound to one plan, one audience and a short life; the merger's is never used | Use again within that life (F-72); rights that change during a question |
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
| F-52 | Two owners at once | Two truths | An old term; **or two different hashes for one (term, sequence)**, compared by copies and cell | Higher term wins, lower refused (WS 3). With **equal** terms no rule can choose: the partition is marked as in conflict, both shown with origin, and a new term must be given | Writes of the old owner not yet copied: kept aside, shown, not merged silently. The cause may be a restored device (F-70) |
| F-53 | Slow member accuses healthy ones | Members flap in and out | Flap rate | Suspicion first; doubt yourself when slow (SWIM, Lifeguard) | |
| F-54 | Different versions answer | Some features silently absent | Version in each card and answer | Refuse unknown; `version_mismatch` | Long tail of old phones |
| F-55 | A bad version reaches all | Everyone fails together | Canary realm | Step by step, way back kept | A format that older versions cannot read |
| F-56 | Upgrade forces all indexes to be rebuilt | Hours of work on every phone at once | Rebuild count | Two versions readable; spread | Has happened in small: an older library cannot open a newer index |

## Storage and hardware

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-57 | Each small write rewrites everything | Flash wear, delay, traffic | Bytes written per byte changed | The waiting list once; small segments where a measure asks for them (WS 4). **True today** | Phase 4 |
| F-58 | Segments pile up | Search slows week by week | Segment count | Bound; merge or refuse | Merging needs power a phone lacks |
| F-59 | Disk full in a write | Broken index | Space check | Publish only whole states, as now ([publication](../publication-recovery.md)) | |
| F-60 | Tuning changes an answer | Two devices differ | Same questions, every path, equal bytes | Only neutral settings are tuned (HA 5) | |
| F-61 | A processor lies about a feature | Crash, or **wrong numbers** | Self-check against the plain path at start | Exclusion list; off switch | Faults that depend on heat |
| F-62 | Tuning picks a worse path | Slower than without | Compare with the plain default in the report | Keep default unless clearly faster | A quiet test, a busy life |
| F-63 | The system kills the app for memory | Search "crashes" | Kill reports | Bounded memory, mapped files, one answer at a time | Limits are not published |
| F-64 | An index folder in a synced folder | Two writers, broken files | **Not detected today.** We found a rule for the host and no code that looks. From B1 on: only where the host names its synced folders. A later open or write finds damaged files by checksum | The host's rule ([generation lifecycle](../generation-lifecycle.md)). Proposed: the report of a write (B1) and the status (B3) warn if the index lies in a folder the host has named as synced ([VD-97](decisions.md#asked-after-the-outside-review)) | A list of such paths is never complete |

## Added after the independent reading

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-70 | A device is restored from a backup, or moved to a new phone while the old one lives. Two instances have one key, term and sequence | Two contents under one number | Two hashes for one (term, sequence) raise an alarm | A new instance identity at each restore; the term rises before the first write (WS 3) | The engine cannot always tell that it was restored; the host must say so |
| F-71 | A merger **sees** results it has no right to: keys, scores, origins, facet values | It does not show | By design review; which merger served which question is in the trace | Mergers only among members that may see them, or that the realm trusts with everything; else ask leaves directly (DS 16) | Sealing scores while still merging them: no cheap way known |
| F-72 | A merger or leaf uses the asker's signed right again, for a question of its own | Questions the person never asked | One `plan_id` seen from two askers; the person's own list of questions | Right bound to plan, audience and a life of minutes | The same plan again within that life gives the same answer to the wrong party |
| F-73 | A member publishes **false word counts** | A word gets almost no weight, or far too much, for everyone | Compare with counts seen in answers; jumps between versions | A partition cannot count more documents than it says it has, nor weigh more than a set share of the sum; sums signed by source | A patient small lie |
| F-74 | A card claims to hold **every** word, so its owner is sent every question and can listen | One member asked far more than others | Claims against results given; questions routed per member | A limit on routed questions per member; closed realms | A member that truly holds much looks alike |
| F-75 | A helper is broken into, or fails. It may serve 1,000 devices | Much is lost or read at once | Its absence, at once; a break-in, perhaps never | Fewer devices per helper; encryption at rest; two helpers under different owners | A helper that searches can read |
| F-76 | The realm's authority key is lost or stolen | No one can join or be removed; or strangers join | Joinings nobody asked for | Several key holders, of whom a stated number must agree; a written, practised way to replace it | A family will not practise. Needs a simple form |
| F-77 | Old maps make mergers hand work round in a circle, or two branches cover one partition | Time runs out; stale copies displace true results | Depth reaches 0; one partition twice in a coverage list | Parent names what each child covers, no overlap, no widening; depth limit; copies only under one parent (DS 5) | None known; to be tested in S4 |
| F-78 | A sleeping iPhone's system accepts the connection and nothing follows | The question's time is gone | No small answer from the *app* within a stated time | An application-level sign of life, not "connected" (DS 19) | The first question after it falls asleep |
| F-79 | Members use different vector models, or a model changes over weeks | Meaningless nearness, or half the network missing from one list | Model identity in the plan; a card and an answer have no such member ([VQ-332](open-questions.md)) | Lists only within one model; coverage per channel; two models kept during a change | Double the storage for that time |
| F-80 | An upper bound was rounded down | A true result is skipped, rarely | The same questions with and without skipping | Bounds are rounded up (specification 5) | None known |
| F-81 | A facet counts a document twice, or counts variants while the page shows groups | "120" beside 45 results | Facets of a cut collection against one index | Say what is counted; keep a group in one partition; else marked an upper bound (DS 14) | Exact counts of groups spread over partitions |
| F-82 | One small question to many leaves is a lever for an attack | Little traffic in, much work out | Work per asker across the tree | The cost of the **whole** tree is charged to the asker's allowance before it is sent; the wide question has its own right and budget (DS 2) | A member with a stolen allowance |
| F-83 | A device is taken; its index holds the text of everything | It does not show | By the owner | The host must put the index under the system's file protection; encryption at rest on servers and helpers | The engine does not check this today. Whether it should refuse an unprotected folder is open |

## Inside one engine, added by the design

From the [engine's design](design/README.md); the letter names its part. These rows come from thinking about the design, not from using it.

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-84 | Two scoring loops remain beside the plan and drift apart | `content` and `both` give one passage two scores | A test compares both callers for every question | One loop, `leaf.run` ([a](design/plan-and-scoring.md)) | The old readers of `import-json` keep a dense path as a reference |
| F-85 | The digest of scores is equal because it covers too little | A phone and a server differ on a rare length or count | A digest set generated over the range of counts and lengths, not only taken from questions | The same set on every target ([a](design/plan-and-scoring.md)) | It proves the machines tried, no others |
| F-86 | A kept file is pruned while a kept generation still names it | A reader that has read `MANIFEST` cannot open the list | The model of the rules, run in the repository's checks; then the same cases against the engine, through thirty generations and any `keep_generations` | Each older generation's own saved table says what it uses; prune removes only what no generation that stays names ([b, 2a](design/store.md#2a-which-generations-stay-once-files-are-shared)) | It is new behaviour where a fault loses data. The first text of the rules lost files in four ways |
| F-87 | A `derived` section describes an older state | Wrong bounds or counts, silently | A reader compares the file's length and checksum with the entry in the table; no header holds a generation number to compare | A writer may keep a derived file only with the files it was made from, which a test checks; a new `derived` kind carries in its header the checksums of those files, and then a reader can check it too ([b](design/store.md)) | For a kind without those checksums no reader can see that a file was kept wrongly |
| F-88 | A new kind gets the wrong class | An old reader ignores what it should have refused | The test library that knows one kind less; review | The rule: *if ignoring it can change an answer, it is `required`; if losing it loses data, `kept`* ([b](design/store.md)) | Human error |
| F-89 | The host trims while a question runs | A question fails or reads freed memory | Trim and questions on several threads, under a checking allocator | Trim skips what is pinned; each question pins what it reads ([c](design/memory-and-handle.md)) | Under constant load nothing is freed |
| F-90 | A budget is set so small that the engine is slow and nobody knows why | Common words decoded again for each question | The report of a question shows cache misses; the status shows the budget | A lowest budget that is refused below ([c](design/memory-and-handle.md)) | A host that reads no report |
| F-91 | Joining neighbours crosses into text the question had no right to | A passage shows lines of another right | Hidden files beside open ones in the pack's tests | The join takes only stored passages of one file, whose labels are one, and tests the right again; copies are looked for only among what the asker may see ([d](design/evidence.md#what-also_in-holds)) | Rights finer than a file do not exist here |
| F-92 | A model reads "nothing found" where the budget was too small | It answers "there is none" | Packs with a budget below the first passage | `left_out` with its reason; a sentence for the model made by rule ([d](design/evidence.md)) | The model may not heed it |
| F-93 | A field is declared as text at first and as a number later | Filters miss old records | A second declaration with another kind is tried | A field's type is fixed for the life of an index; a change needs a new index and a switch ([e](design/commerce.md)) | None known |
| F-94 | Facet counts are taken after the cut to k | "Red 12" where 1,204 exist | A full count beside each facet, with k far below the matches | Counting happens in the walk, before the bounded top ([e](design/commerce.md)) | None known |
| F-95 | Two libraries on one phone hold the same relative path, and one hides the other as a double | A file is never found | Two folders with the same paths, equal and unequal texts | A double needs the same path **and** the same content; the other place stands in `also_at` ([f](design/several-indexes.md)) | Equal path and equal text in two libraries show once |
| F-96 | One index of several changes between plan and run | Weights and lists from different states | An update published between the two steps, in a test | Handles keep their generation; the answer names each ([f](design/several-indexes.md)) | None known |
| F-97 | Corrections for removed passages drift from the truth | Scores slowly differ from a fresh index's | Against a fresh index after 1,000 random changes | The correction is worked out from the removed text itself; every merge drops it ([g](design/small-writes.md)) | None known |
| F-98 | The table of paths names a kernel that crashes on a new processor | The process dies in the self-check | Self-check results from every device tried | Features are asked of the system first; the plain path runs until the check has passed; `off` always works ([h](design/machine.md)) | A processor that lies about itself |
| F-99 | A thread count from the host is higher than the memory allows | Killed by the phone's system | The highest point with 1, 2 and 8 threads under one budget | The number of threads is cut by the memory budget first ([h](design/machine.md)) | The budget itself may be set too high |
| F-100 | The host's transport delivers an answer twice or out of order | A partition counted twice | The simulator repeats and reorders | Each request has an id; the node's record of it takes one answer ([i](design/instance-among-others.md)) | None known |
| F-101 | A leaf stops on its budget and its partial list looks whole | A good result is missing, and the report counts the partition as `answered` | A budget cut at every step of the walk | A stop by budget marks the partition `partial` with the best score it might still have had ([i](design/instance-among-others.md)) | A bound that says `yes` nearly always (VQ-103) |
| F-102 | A log or trace lets a question be guessed, by the hash of its plan or by a count of one | It does not show | Made-up rare words are looked for in all a node writes or sends | No plan id in a log; a keyed mark of the ask; no count under three leaves the device ([seeing inside](design/seeing-inside.md)) | Times and sizes always tell something |
| F-103 | The app goes back to an older library after the first write in a new form | Search is empty or fails; at worst it is reported as damage | The error's text at open; a trial with the present app as the old one | The refusal has a name; the host builds anew from its files ([moving an index](design/moving-an-index.md)). The reader goes out one release before the writer, so that one version back needs no rebuild ([VD-98](decisions.md#asked-after-the-outside-review)) | A host that does not know the text |
| F-104 | Too little free space for the first update in the new form, while two old generations still lie there | The write fails, again and again | `NoSpaceLeft` in the write's error; the highest point measured before release | The old index stays whole and goes on answering. If space does not come, the host empties the folder and builds anew: `keep_generations: 1` does not help, since a prune runs after the publish ([moving an index](design/moving-an-index.md)) | Not measured on the phone's shape |
| F-105 | An index folder is synced after all, and a file of an older generation arrives late, twice or out of order. A write there takes that generation for incomplete, and its removal travels back | A reader on the other device cannot open the generation it chose | **Not detected.** The third reading's model: two of three possible sets of late files led to it | The host's rule: never in a synced folder; the warning `index_in_synced_folder` ([moving an index](design/moving-an-index.md)). The current generation is not touched by it | No rule in the design ([VQ-304](open-questions.md)). It weighs more than before, since one file serves many generations |
| F-106 | A publish fails (a full disk), and its cleanup removes files the *current* generation still names, or that a `MANIFEST` names which was renamed after all | The index is gone, though the write said only "no space" | A fault at every step of a publish whose files are partly kept | The cleanup goes by a list of what this write created, and does nothing once the renaming was tried ([b, 2a](design/store.md#2a-which-generations-stay-once-files-are-shared), rules 4 and 8) | Today's cleanup goes by names. That is right as long as every file is new |
| F-107 | A file that many generations name is damaged on disk, and each new one names it again | Every open is refused, also after a rebuild | Its checksum, at open and when an update opens the generation before | A fresh build and an import keep nothing; an update keeps only what it has checked in the same call ([b, 2](design/store.md#2-a-file-may-stay-when-its-bytes-stay)) | The older generations that name the file are lost with it |
| F-108 | The saved table of an older generation cannot be read | The folder grows with each change, for ever; or an older generation goes that was still whole | The write's report and `index_status` name it | It ends its own generation and no other; want of memory or handles is not taken for damage ([b, 2a](design/store.md#2a-which-generations-stay-once-files-are-shared), rules 5 and 9) | A generation that lacks only its table is lost |
| F-109 | A library from before the tables imports into the folder, or updates after such an import | Older generations a reader was promised are gone; a newer index is replaced | Nothing detects it at that moment | Nothing can: that library is already out. The current generation stays whole, and the next write by a newer library goes on ([b](design/store.md#what-is-one-way-for-an-index-on-a-phone)) | One app, one library; else a new folder for each import |
| F-114 | A stored bound of a block lies below a real score, because its corner was computed plainly in binary32: a part can fall when the count grows. [F-80](#added-after-the-independent-reading) names rounding down; this comes with "rounded up" by one unit too | A true result is skipped, rarely. With the default settings it needs a count in the hundreds or more (found at the test of S8-T14) | Random plans over the whole allowed range, k1 = 0 and very small k1 above all; the plain corner must fail that test | The bounds are not built. Before they are: a fixed margin, named in [the store](design/store.md#6-bounds) | The margin's proof has had no second reader ([VQ-341](open-questions.md), [HYP-1](research-track/hyp-1-bounds-for-any-plan.md)) |

### Found by the outside review, open before the network

Four faults of the design between instances. They are written down here and **not designed away**: each says what is missing and before which step it must be there. Nothing in phases 0 to 5 meets them.

| ID | What happens | What it looks like | How we would notice | What limits it | What is left |
| --- | --- | --- | --- | --- | --- |
| F-110 | A copy says `erased` while an older generation it keeps, or a handle that is still open, holds the text | The owner believes the text is gone | VT-NET-13 looks in every file and asks every open handle after the word | The word is `pending` with its reason until nothing holds it ([VD-92](decisions.md#asked-after-the-outside-review)) | **Open, before H3:** the store has no way to end one kept generation at once, and does not know of handles in other processes. A handle that is never closed keeps the text for ever |
| F-111 | A question is meant for more instances than one right can name | It cannot be sent at all; or, worse, someone leaves the names out and the right holds for anybody | The 1,001st receiver is refused (V-MSG-110); a cover too long for a message is refused before it is sent | One question reaches at most 1,000 instances, mergers counted ([VD-94](decisions.md#asked-after-the-outside-review)) | **Open, before phase 7:** how a wider one is allowed ([VQ-311](open-questions.md)). With names of 16 characters 60,000 *partitions* already pass a message's size |
| F-112 | A child counts one partition twice and leaves another out, or calls one `skipped` that it never looked at. The numbers add up | Nothing. Each number is right, the list is not | Only by asking the same partitions again another way | Hits outside the child's cover are refused, sums are checked (SPEC-ANSWER-19, 20) | **Open, before H1's messages are fixed:** a state for each partition ([VQ-310](open-questions.md)). Even that is the child's word |
| F-113 | A device that was off starts again and counts the age of its copies from zero | A copy a month old passes a demand for one hour | The clock of the test is set forward between stop and start | The age is `null` until there was contact, and `null` passes no demand (SPEC-RIGHTS-11, 12; [VD-91](decisions.md#asked-after-the-outside-review)) | **Open, before H3:** which systems count sleep in their stopwatch; nobody has looked |

## People and process

| Id | What goes wrong | How it shows | How it is detected | What limits it | Open |
| --- | --- | --- | --- | --- | --- |
| F-65 | We build a network nobody needed | Much code, one user | Stop conditions per phase | [Roadmap](gap-and-roadmap.md) | Hope is persuasive |
| F-66 | The phone engine gets worse for the network's sake | Slower open, larger library | Size and time gates per release | Network parts are left out of the small build | |
| F-67 | The specification describes our code, not a protocol | No second implementation | Second implementation of the merge core in phase 3 | [Specification](specification-outline.md) | Who writes it |
| F-68 | A claim in these documents is wrong | A decision on sand | Disputes, dated sources | [Governance](governance.md) | Some sources were read in summary only |
| F-69 | Quality tuned to a test set | Better numbers, worse search | Held-out sets | INV-11; new questions each phase | |

## The five that worry us most

1. **F-47.** If routing cannot keep the number of leaves small on real questions, a network beyond some thousands of devices is not affordable, whatever else works. For plain-language questions we already expect it to be hard. Phase 0 measures it.
2. **F-24 and F-23.** Planted or stuffed text in open networks. No known cure. It is why strangers come last.
3. **F-13.** Not the detection but the reader: a person or a model that takes a partial answer as whole.
4. **F-71 and F-75.** Mergers and helpers see much. Trust in them is a condition, not a result, of this design.
5. **F-31.** People will expect a private question. In this design it is private only from those who are not asked.
