# The vision: one search engine, from a phone to a network

> **Everything in this folder is *Proposed*.** It is a researched draft of 23 December 2026, written by an agent from the maintainer's brief ([S8-T1](../tasks/S8-T1.md)).
> Nothing here binds a build. A part counts only when the maintainer approves it through the [capability process](../capability-process.md). The project's [first vision](../journey/01-vision.md) still stands.

## On one page

**One engine.** It is small enough to live inside an app on a phone, and whole there: it finds, ranks and cites with no network. The same engine runs on a large server.

**Many of them can answer as one.** A question goes out to the instances that may hold an answer. Each searches its own data. The answers are joined in steps, near where the data is, and only short lists travel. The network finds its own shape for this: each instance decides
only how to split the part it was given.

**The joined list is right, not only plausible.** The question carries its own measure: how much each word counts is decided once, by the asker, and sent along. So a score from a phone and a score from a server mean the same. Where that cannot be, with an unlike system, the lists are
joined by rank, and the answer says so.

**Every result says where it came from. Every answer says what was not searched.** Five parts were late, one refused, and whether they could have changed the answer. A person or a language model never takes "not searched" for "not there".

**Millions can write at once,** because each piece of data has one owner. A device writes its own and never waits. Others hold copies, and say how old they are.

**It knows its machine,** and uses what the processor offers. A switch turns that off. The answers are the same either way, to the last bit.

**Anyone can build one.** The rules are written apart from our code, with tests that any implementation in any language can run. Ours is in Zig.

**First for language-model applications and commerce,** then music, banking, personal and general search.

## What it is not

- **Not a promise to ask a million devices every question.** By the arithmetic several **thousand** powered devices under one authority can all be asked in parallel; **the specification as it stands lets one question name at most 1,000 instances,** and how a wider one is allowed is not designed ([VD-94](decisions.md#asked-after-the-outside-review), [VQ-311](open-questions.md)). A million can belong; there a question goes to the few that may know, and to everyone only as a rare, budgeted *wide question*. [The arithmetic](distributed-search.md#2-how-many-devices-can-one-question-reach).
- **Not an exact ranking of everything, everywhere, in a fixed time.** That does not exist. We promise exactness over what answered, and name the rest.
- **Not a writer of answers.** It finds and cites. Models and people conclude.
- **Not a judge of truth.** It shows who said it. It cannot tell a lie that is well written.
- **Not a private question machine.** Whoever is asked sees the question. So few are asked, and no strangers by default.
- **Not a database, a ledger or a web crawler.**
- **Not built.** Today there is a careful engine for one device. The [gap](gap-and-roadmap.md) is listed part by part.

## Principles that are not traded away

A change that breaks one of these needs the maintainer, and says so in its first line.

1. **A lone instance is complete.** The network adds; it is never required. No phase makes a phone alone worse.
2. **Same plan, same data, same answer**, on any machine, setting or tree. The plan is the question with its weights. Another asker may weigh the same words a little differently, and the answer names the plan.
3. **Nothing is missing in silence.** Late, refused, skipped, old, inexact: said in the answer.
   > **Note, not part of the principle:** it meets the rule that a document the asker may not see leaves no trace ([SPEC-RIGHTS-04](spec/09-rights-ownership-freshness.md)). How principle 3 is worded there is the maintainer's: [VD-37](decisions.md#asked-by-the-specification).
4. **Every result keeps its origin**, down to the place in the document.
5. **Rights come before ranking**, at the place that holds the data.
6. **The owner decides** what leaves a device, and may refuse without a reason. The default is nothing.
7. **One owner writes** each piece of data.
8. **Work has a limit**, always: time, memory, bytes, battery.
9. **Finding and answering stay apart.**
10. **Built by proof.** Each phase has a measure and a reason to stop.
11. **The rules are open**, and testable without our code.

They stand beside the project's invariants INV-01 to INV-11 ([register](../requirements/README.md)) and replace none.

## Reading order

| If you have | Read |
| --- | --- |
| Five minutes | This page, then [the decisions asked for first](decisions.md#asked-for-first) |
| Half an hour | + [architecture](architecture.md) and [the roadmap](gap-and-roadmap.md) |
| Doubts | [The failure register](failure-register.md), then [open questions](open-questions.md) |
| To build a part | [Distributed search](distributed-search.md), [writes](writes-at-scale.md), [hardware](hardware-adaptation.md) for the why; [the engine's design](design/README.md) and its [order of work](design/order.md) for the how; [the test plan by step](test-plan/by-step.md) for the proof; then the present engine's [layers](../layers.md) |
| To build your own | [The draft specification](spec/README.md) with its vectors ([in outline](specification-outline.md)), [what a language must offer](zig-feasibility.md#9-what-another-language-must-offer) |
| To give out work, or decide what it waits for | [The tasks](tasks/README.md): ready now, waiting on the maintainer, the whole table |
| To check or object | [Governance](governance.md), and [the first independent reading](reviews/2026-12-23-independent-reading.md) |
| To know if it will last | [Will the design hold for five years?](reviews/2026-12-24-five-year-durability.md) A judgement by outside evidence, choice by choice, with proposals. None is adopted |
| To see what is being researched | [The research track](research-track/README.md): its hypotheses, each with the run that could refute it, its pages of sources, [a design brief, answered](reviews/2026-12-24-evidence-product-design-brief-answered.md), and [when a search may stop](reviews/2026-12-24-purpose-bounded-evidence-search-answered.md), an answer to three comments. What runs now, and how to take part: [`research/`](../../research/README.md). None is adopted |
| The maintainer's own words | [The vision as he restated it on 27 December 2026](the-statement-of-27-december.md), with a reading clause by clause that is Proposed. It approves nothing. What research it asks for: [the agenda](../../research/agenda.md) |

## Status of every part

| Document | What it holds | Status | Weakest point, by its author |
| --- | --- | --- | --- |
| [research.md](research.md) | What others do, with sources | Proposed | 57 marks were checked by a second reader; about a dozen sources are still known only from a search summary, each marked |
| [architecture.md](architecture.md) | Layers, words, four sizes of network | Proposed | Not drawn from a running system |
| [distributed-search.md](distributed-search.md) | One question, many instances | Proposed | Whether routing keeps the number asked small, above all for plain-language questions; the 10 ms and 1 % behind the arithmetic |
| [writes-at-scale.md](writes-at-scale.md) | Ownership, copies, freshness, load | Proposed | The load table is arithmetic; nobody has shown a real library that needs segments |
| [failure-register.md](failure-register.md) | 114 ways to fail | Open; four of them wait for design before the network | What nobody thought of |
| [hardware-adaptation.md](hardware-adaptation.md) | Detection, choice, switch, proof | Proposed | The gain on a phone is unknown |
| [zig-feasibility.md](zig-feasibility.md) | What Zig 0.16.0 can do, as run | Checked on one Mac | x86-64 and phones not run |
| [use-cases.md](use-cases.md) | What each kind of search needs, and how quality is measured | Proposed | No user of commerce, music or banking was asked |
| [specification-outline.md](specification-outline.md) | Data, messages, scoring, merging, suite, in short | Outline, now followed by `spec/` | The title part is chosen on reading, not measured |
| [spec/](spec/README.md) | What instances must agree on: 181 rules in 13 parts, schemas, 519 vectors, a reference model | Proposed; the vectors run in the repository's checks. Read by the outside reviewer, whose findings are mended by [S8-T8](../tasks/S8-T8.md) | One hand wrote text, vectors and model. No second program has read them |
| [design/](design/README.md) | How this engine would do it, part by part, and the order of the steps | Proposed; nobody has run it. Read twice by the author's own kind and once from outside; mended by [S8-T6](../tasks/S8-T6.md), S8-T7 and [S8-T9](../tasks/S8-T9.md). **Which step can be begun stands in [the tasks](tasks/README.md) and nowhere else** | The last mends have had no second reader. Speeds and sizes are mostly guesses; the largest gain rests on 11 cases |
| [test-plan/](test-plan/README.md) | How each rule, failure and step would be tested, with which data and tools | A plan. **Nobody has run it.** Read from outside too: some tables promised more than the tests' own words; mended | Its two most needed things, the held-out set and the simulator, do not exist |
| [gap-and-roadmap.md](gap-and-roadmap.md) | Today's engine against this; phases 0 to 8 | Proposed | First targets are estimates |
| [governance.md](governance.md) | Checking, disputing, proposing, deciding | Proposed | Tried four times: three readers of the author's own model, one of another vendor's |
| [decisions.md](decisions.md) | 65 recommendations; sixteen questions are asked first, the eighth in ten parts | One taken: VD-84, 27 Dec 2026 | |
| [open-questions.md](open-questions.md) | What is not known; where the draft departs from the brief | Open | |
| [the-statement-of-27-december.md](the-statement-of-27-december.md) | The maintainer's statement of 27 December 2026 as he wrote it, and a reading clause by clause | The statement is his direction and approves nothing. The reading is Proposed | The clauses were cut by one reader, who had not seen the project before |

## What was tried for this draft

Small programs, not part of the engine ([details](zig-feasibility.md)):

- 400 random merge trees gave the same answer as one sort, each level sending its best k. With half of k, 28 were wrong. With two caps at once inside the tree, 13 were wrong; with the second cap at the asker, none.
- Page two was wrong in 398 of 400 trees when the cursor held only the place, and in none when it also held the groups shown.
- The same score formula gave **different last bits** in two builds on one machine, because of the logarithm. Without it, all builds agreed. The design follows from this.
- Eight leaves asked at once, two silent: an answer after 202 ms that names the two.
- One small calculation, on numbers of 8 bits, ran 2.1 times faster with a path chosen for the processor, with the same result.

## What the outside review changed

On 23 December a model of another vendor read the specification, the design and the test plan, ran its own counterexamples, and judged them **not fit to cut build tasks from** (pull request 33 of the repository). It listed 41 findings: 17 high, 19 of middle weight, 5 low. A second agent then ran or read each of them. Most held as written, some in part, one could not be checked without a network; nine single statements inside them did not hold.

What it found, in the plainest cases: a bound on rounding that was false; an account of "searched whole" that could not be known under a filter; a rule for lending memory that freed it under a reader; a cursor that nobody could read back; a packing of evidence with several readings; a question that names more instances than a message can carry. All are answered, finding by finding, in the Reports of [S8-T8](../tasks/S8-T8.md) (specification) and [S8-T9](../tasks/S8-T9.md) (design, tests, tasks). Four are **not** solved but marked as open before the network. Ten new decisions wait for the maintainer (VD-90 to VD-99).

**This makes the draft better and does not make it approved or ready.** What can be begun is [listed line by line](tasks/README.md#ready-now); when this was written nobody but their author had read the mends.

## What the independent reading changed

A second reader opened 58 sources, ran the programs again and found eighteen faults ([review](reviews/2026-12-23-independent-reading.md)). Verdict: fit after corrections. All were accepted. The largest changes: thousands of devices in parallel now have their place; the rewrite of the write path became a small step first and a large one only on proof; the title rule is a
decision; the merge says when it is exact; routing is measured first. Finding by finding: [the task's Report](../tasks/S8-T1.md#second-pass).
