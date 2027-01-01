# The research agenda: what the engine is for, what is being found out, and in which order

> **If you write questions for [set 1](sets/set-1/README.md), stop here** until that set is frozen. This page says what is compared in the trials, and a question written with that in mind is no fair question.

**Status: Proposed.** Written on 27 December 2026 by a fresh agent (Fable 5.2) that had not seen the project before, in [S8-T49](../docs/tasks/S8-T49.md). **Nothing here is registered, adopted or decided.** Every new item is a candidate; its registration would be a later task. No hypothesis page, mark or grid was changed. The order of work is a proposal to the maintainer and the orchestrator.

**For whom.** A person or an agent who has never seen the project. In ten minutes you should know what the engine is for (part 1), how each aim could be measured (part 2), what is running and what it is worth to each aim (parts 3 and 4), what is missing (part 5), what to do first and who does it (parts 7 and 8), and what could be shown to others (part 9).

## 1. What the engine is for

On 27 December 2026 the maintainer restated the vision in his own words. They are kept, as written, [on a page of their own](../docs/vision/the-statement-of-27-december.md), cut into thirteen clauses. In plain words *(the author's reading)*:

- A **simple** search engine that is the **most relevant**, the **most scalable**, the **most efficient, fast and least hungry for resources**, and **harmonized**.
- **People and AI agents build** applications and experiences with it, **over large sets of data**.
- The first use is **a chat at home**: search on the person's own device, and a language model that words the answer.
- It gives a model **the best context**, so that the model answers well and reaches its goal.
- The way there is **research**: find the algorithms that suit these needs; give **papers** to peer review, and the **design** to review by other agents and by people; give the **code** openly.
- The interface is **made for agents and for people alike**, so that everyone can use it and improve it.

The first vision of the project said the centre of this in one sentence: "the smallest set of authorized source passages that best supports a correct, cited answer" ([first vision](../docs/journey/01-vision.md)).

**What exists today** ([README](../README.md)): a library in Zig of about 2.3 MB with no third-party dependency, for one device. It indexes text files, ranks passages by their words, cites file and lines, says what it did not search, and is reached by five doors (command line, JSON-RPC, MCP, C, Dart). It holds no model. A network of instances is designed and not built.

## 2. A measure for each clause

*Proposed.* The task's ruling: a clause cannot guide research until it names what is counted and against what. Where no measure is known, the row says so.

| | Clause | What would be counted *(proposal)* | Against what | Counted today? |
| --- | --- | --- | --- | --- |
| 9 | Best context for LLMs | **Three steps, each nearer the goal and dearer.** (a) Without a model: the share of questions whose needed facts all lie in the bytes handed over, at 2,000, 6,000 and 20,000 bytes; and the bytes handed over for each needed byte. (b) With a named model, one call, no tools: the share of answers that are correct **and** supported by the lines they cite; "I do not know" where nothing answers, counted apart. (c) With an agent and tools: the cost of all runs for each correct and supported answer | (a) today's first passages; (b) and (c) the model alone, plain tools, a plain word index, and **the right passages handed over** (the ceiling) | (a) yes, on small sets that have been looked at for months ([use cases](../docs/vision/use-cases.md): 29 of 38 and 12 of 12 within 6,000 bytes). (b) and (c) **never** |
| 2 | Most relevant | nDCG@10 and the first result right, on fresh held-out questions, by kind of question and by language, with an interval | Today's release; a plain word index (SQLite FTS5); a small published model's list joined to ours by rank | Against itself, yes. Against FTS5 there is [a comparison](../docs/engine-comparison-fts5.md) on used sets, which this author did not read whole. On fresh sets: never. "Most" cannot be shown; "not worse than these, on these sets" can: [VQ-390](../docs/vision/open-questions.md) |
| 4 | Most efficient, fast, least resource hungry | On a named device: bytes written for one small change; highest memory in a build and in a question; time to the first answer after a cold start; time of a warm question (median and 99th of 100); bytes of the library; **energy** for a build, for 100 questions and for a day's changes | FTS5 over the same files; the release before | Time, bytes and memory on one Mac: yes. On a phone: one figure, 24.4 MB written for a small change ([gap](../docs/vision/gap-and-roadmap.md)). Energy: **never** |
| 3 | Most scalable | **No measure as a superlative** ([VQ-01e](../docs/vision/open-questions.md)). Pieces that can be counted: on one device, how build time, memory and question time grow from 10,000 to 100,000 to a million files; over many instances, that the same answer comes from 1, 2, 7 or 50 parts, and how many parts a question must ask | A plain word index for the first; one index for the second | To 100,000 files on a Mac. A million: not found in the measured baseline, the scale benchmark or the FTS5 comparison. By a forecast on paper the memory of a build and of every update grows with the whole index (AG-6). Many instances: on paper |
| 7 | Large data sets | The measures of clause 4 at named sizes. **Which size is "large" at home is not known:** nobody has counted a household's text | — | The largest folder measured holds 112 MB of text *(the answer to pull request 39)*. The reviewing agent proposes 100 GB on a laptop (pull request 39, [part 6](#6-three-inputs-of-27-december-placed)); by a forecast on paper today's engine does not reach 25 GB |
| 8 | A chat at home, on the device, with LLM answers | The measures of clause 9 with questions as they come in a chat (follow-ups that lean on the turn before) and with a model small enough for the device | The same questions made whole by a person | **Never.** No set here holds a follow-up; set 1 asks that each question stand alone |
| 1 | Simple | **No agreed measure.** Three that could be counted: what a builder carries (dependencies, bytes, calls to learn); what a newcomer must read before the first cited result; whether a second engine can be written from the rules alone, and how often its writer had to ask | The release before; a plain word index | The first, yes: [below](#clause-1-simple). The others: never |
| 5 | Harmonized | The number of places where the five doors answer the same request differently and nobody wanted it | Zero | 806 known differences ([S9-T25](../docs/tasks/S9-T25.md)); which are wanted is [VQ-378](../docs/vision/open-questions.md), open |
| 6, 13 | People and agents build with it; the interface is AI-forward and people-forward | For a fresh agent and a fresh person, each with the repository alone: tasks finished, calls used, and four errors (below, AG-2) | The same agent with plain file tools | Once, by one family, with a shell beside the tools ([S5-T10](../docs/tasks/S5-T10.md)) |
| 10 | New research, algorithms that suit our needs | For each trial: was it written down before its data, run once, kept either way; **and does it help one device at home** | — | The first three: yes, strictly. The last: [part 3](#3-everything-in-flight-and-what-it-is-worth-to-the-statement) |
| 11 | Papers and design to peer review | For each result: a question fixed before the run, an interval, a second party that repeated it, the closest published work read whole ([papers](../docs/vision/research-track/papers.md)) | — | No result has all four |
| 12 | Open code | A stranger builds it from a clean copy and passes the checks | — | The code is public under the MIT licence. No stranger's build is recorded |

## 3. Everything in flight, and what it is worth to the statement

As of 27 December 2026. States are those of each page. The last column is the author's judgement and is the point of the table: **does it help one person's library on one device, which is where the statement begins?**

### The hypotheses

| | Sentence in short | State | Clause | If it passed | At home, on one device |
| --- | --- | --- | --- | --- | --- |
| [HYP-9](../docs/vision/research-track/hyp-9-how-words-weigh.md) | Some words of a typed question should weigh less | Registered, fixed, not run. Waits for set 1 | 2 | A gain of 0.01 in nDCG@10 with no opposed pair lost. Its set can see about 0.025, not 0.01 *(arithmetic, its page)* | **Yes.** People type whole sentences to a helper |
| [HYP-7b](../docs/vision/research-track/hyp-7b-on-fresh-questions.md) | One cut by the scores beats the best fixed number of results | Registered, fixed, not run. Waits for set 1 and HYP-9's run | 9, 2 | Fewer passages handed over at equal worth | **Yes,** but it is judged by labels, not by a reader |
| [HYP-2](../docs/vision/research-track/hyp-2-a-small-delta.md) | A base and one small part write five times fewer bytes of the text index for a change | Registered. A first model speaks for it | 4 | Smaller writes | **In part.** On the phone's shape 79 % of a change is the waiting list, which its model leaves out |
| [HYP-1](../docs/vision/research-track/hyp-1-bounds-for-any-plan.md) | One fixed margin makes a stored bound safe for every plan | Registered. A sketch of a proof. One outside reading, for one present word (pull request 38) | 4, 3 | Blocks may be skipped safely | **Little.** One common word over 100,000 files takes 770 µs at the median *(its page)*: under a millisecond to win |
| [HYP-4](../docs/vision/research-track/hyp-4-stop-and-go-on.md) | The first page is final after a quarter of the work; the rest goes on without a changed bit | Registered, not begun. Stands on HYP-1 | 4, 3 | A first page sooner | **Little,** for the same reason |
| [HYP-3](../docs/vision/research-track/hyp-3-vectors-by-cost.md) | A scan of bytes proves an exact vector answer, reading one full vector in a hundred | Registered, not begun | 2, 4 | Vectors at less memory | **Only if** the engine stores a host model's vectors, which it does not |
| [HYP-5](../docs/vision/research-track/hyp-5-a-stop-that-is-proved.md), [HYP-5b](../docs/vision/research-track/hyp-5b-where-the-warning-is-rare.md) | Over many dear parts a proved stop costs a quarter less | HYP-5 not decided (its grid was thinned). HYP-5b registered, not run: 200 to 900 hours of a Mac ([VQ-373](../docs/vision/open-questions.md)) | 3 | Fewer parts asked | **No.** Inside one index it does not pay *(HYP-5's page)* |
| [HYP-6](../docs/vision/research-track/hyp-6-a-target-that-moves.md) | A controller of one number finishes 15 % more work on time | Registered, not run. About 1,048 hours of one core *(arithmetic, [S8-T33](../docs/tasks/S8-T33.md))*; six readings of its marks open; no controller exists | 3, 4 | A host shares its room better | **No.** It is a host with many jobs |
| [HYP-7](../docs/vision/research-track/hyp-7-where-a-list-ends.md) | The cut, first run | Open: text passed, products open, Tamil refuted | 9 | — | HYP-7b follows it |
| [HYP-8](../docs/vision/research-track/hyp-8-a-small-layer-of-meaning.md) | A small layer of meaning taught by the files finds more | **Ended: not worth building.** Four candidates gained +0.0010, +0.0002, −0.0007, +0.0023 | 2 | — | A result that says no, and a bar beside it: see below |

**What HYP-8's bar says, and it is the plainest figure on "most relevant" in the repository.** Two small published models were run beside the candidates ([S8-T40](../docs/tasks/S8-T40.md)). Used inside today's ranking they gained +0.0019 and +0.0074. Used as **a list of their own, joined with today's by place,** they gained +0.0457 and +0.0576 on the sets of their own language. And today's ranking **without the question's function words** gained +0.0944 on the one text set. All on sets that are now used. So the two largest gains seen lie (1) in how a typed question's small words are weighed, which HYP-9 tries, and (2) in a second list from a host's model, **which no hypothesis in flight tries** and which the engine cannot produce, since it holds no model.

### Sets, measures and open ends

| | What | State | Clause | What it would give | Narrower than the statement, how |
| --- | --- | --- | --- | --- | --- |
| [Set 1](sets/set-1/README.md) | Two writers, each about 120 invented texts and 300 questions with every answering line marked | Brief written. The writers are at work or about to be | 2 | The first fresh, held-out questions for ranking | English. Two small libraries. Written by models. Each question stands alone, so nothing of a chat. Judged by labels |
| [C0](../docs/vision/tasks/C0-held-out-evidence-set.md), the shared held-out set | 80 cases to tune, 160 held out, the lines of every needed fact marked; widened once for cases over neighbouring pieces, in long passages, and with no answer though every word is there | Agreed, **not started.** Next: the rules for a case. Five hands, one of them a person, **nobody named.** 40 to 80 hours of a person's reading before the widening *([data](../docs/vision/test-plan/data.md))* | 9 | Step (a) of clause 9 on a set nobody has tuned to. The trials of neighbours, trimming, weak evidence and choosing by facts all wait for it | No model reads its packs: whether a model then says "I do not know" is "another trial, with a named model, which this plan does not have" *(its data page, [VQ-214](../docs/vision/open-questions.md))* |
| [The benchmark protocol](../docs/vision/research-track/benchmark-protocol.md) | Cost for each correct and supported answer; six arms from "the model alone" to "the right passages handed over" | Proposed. **Nothing run.** Every paid run and download is the maintainer's | 9, 4 | Steps (b) and (c) of clause 9 | It is the only page that would measure what the statement asks, and it has not begun |
| [S6-T82](../docs/tasks/S6-T82.md) | A byte budget; the neighbours of the first result | Measured, not built. Neighbours completed 7, 11, 3 and 6 more answers of 169 for about 105 to 156 bytes, on one set | 9 | A candidate for C0 | Seen on one set, which is used |
| [S6-T83](../docs/tasks/S6-T83.md) | Eighteen rules that say when evidence is weak | None met its bar. The twelve questions without an answer each hold a word no file has, so the set cannot show that a rule works | 9, 13 | A sign an agent could act on | Needs C0's cases with every word present |
| [S9-T25](../docs/tasks/S9-T25.md), VQ-378 | 806 places where the doors differ, each given a meaning | Listed. Which are wanted is the maintainer's | 5 | The count for "harmonized" | A list, not yet a target |
| [S5-T10](../docs/tasks/S5-T10.md) | Ten agent sessions answered 30 questions through the MCP door: no scope failure in 154 calls | Done once. The agents had a shell; a run with the server as the only tool was asked for and not made | 6, 13 | The first sign that an agent can use it | One family; a set looked at for months; isolation by instruction |
| Baseline in quiet | The measured baseline and the FTS5 comparison, taken again on a quiet machine | Owed ([what is next](../docs/journey/03-next.md)) | 4 | Today's figures to hold everything against | A Mac, invented small files |
| Tamil word endings | A next trial with texts and questions by people who read Tamil | Waits for people ([VQ-383](../docs/vision/open-questions.md)) | 2, 13 | "Everyone can use it" in a second language | Agents cannot stand in |

### The reviewing agent's own register

The reviewing agent is a model of another vendor. It keeps its own register, on pull request 37 and on branches of its own, so it is named here without a link. Its goal: the right evidence for a model at the least lasting cost, counted as cost for each correctly supported answer. Its six priorities, and what stands for each:

| | Its priority | What it has brought | Clause | The author's note |
| --- | --- | --- | --- | --- |
| 1 | Packing evidence that completes itself, within a budget | A small model of exact choice against greedy. As made again in the answer to the fifteenth comment: of the lead, 67 % came from labels, 32 % from choosing by slots for each byte, 1.6 % from exactness | 9 | The labels are the caller's. The engine does not know what a question needs. So most of the lead is not the engine's to give |
| 2 | Exact statistics for small updates | Eager against lazy counting; lazy looked at 40 times as many entries *(its page)*. Its sixteenth comment asks for a wider model of HYP-2 | 4 | It is the half of HYP-2 that could be new |
| 3 | Weights of question words that protect meaning | Comment 14 | 2 | HYP-9 |
| 4 | Compact matching of word forms and meaning | Comment 13 | 2 | HYP-8 ended; Tamil waits for people |
| 5 | Bounded reranking by the host | — | 2 | **The second list of HYP-8's bar. Nothing in flight** |
| 6 | Stopping by purpose; elastic resources | Three comments on when a search may stop | 3 | HYP-5b, HYP-6 |

## 4. Where present research does not serve the statement

Said plainly, as the task asks.

1. **No trial in flight measures a model's answer.** The statement's centre is "best context for LLMs". Every figure the project has is about a list, judged by marks on lines. Published work, which the track has opened before, says that this is a weak stand-in: marks of relevance agree only a little with what a reader then does ([Salemi and Zamani](https://arxiv.org/abs/2404.13781), 2024, *abstract opened*; [Tian and others](https://arxiv.org/abs/2502.15025), ECIR 2025, *abstract opened*: "a small positive correlation", smaller with more passages).
2. **The reader at home is a small model, and small models are poor readers.** One preprint reports that models of 7 billion parameters or fewer, on questions they could not answer alone, failed to draw the right answer from a passage that held it 85 to 100 % of the time, and that adding passages destroyed 42 to 100 % of the answers the model knew ([preprint](https://arxiv.org/abs/2603.11513), March 2026, *abstract opened, one study by one author, not reviewed*). Retrieved passages that do not answer the question sometimes distract the reader, and how much a passage distracts can be measured ([Amiraz and others](https://arxiv.org/abs/2505.06914), 2025, *abstract opened*). If this holds here, the best packing changes little for the statement's first use, and the money is on handing over **less**. Nobody here knows. AG-1 below is the cheapest way to find out.
3. **Five of nine hypotheses serve a network or a millisecond.** HYP-1, HYP-4, HYP-5 with its second registration, and HYP-6 help many instances, a million items, or a question that already takes under a millisecond. HYP-3 helps only once vectors are stored. The two with a grid ask for more than 1,200 hours of machine time between them *(arithmetic: at least 200, and about 1,048)*. The statement begins on one device.
4. **The largest gain in relevance that was measured is outside every trial.** A host model's list joined by place: about +0.05. Whether the engine can be given such a list was not found by this author, and no trial asks what it costs on a device.
5. **Every judged set was written by models, most by one family, and is small.** Set 1 keeps that. No person has written or judged a question for a held-out set. No library of a real household may be used, rightly; so nobody knows what a real one looks like, not even its size.
6. **"Least resource hungry" has no figure on a phone except one, and that one is poor.** A small change on the phone's shape writes 24.4 MB. Energy was never measured.
   **And the engine's memory grows with its index.** Every update holds tables over the whole index and writes the whole index anew; a build holds 4.8 to 6.0 MiB for each MB of text *(measured at 81 to 96 MB, as the answer to pull request 39 gives it from S6-T66)*. On a straight line from there, one build passes 16 GiB near 3 GB of text, and 100 GB in batches would write 23 to 24 TB *(scaled, that answer)*. A plain word index held 95.7 MB at its peak where the engine of that day held 1,423.3 MB, building 100,000 files ([FTS5 comparison](../docs/engine-comparison-fts5.md); the engine has become leaner since, its shape has not). **No hypothesis and no task has a build whose memory does not grow with the index.** This is the plainest gap between the engine and three of the statement's words: most scalable, least resource hungry, large data. AG-6 below.
7. **"Simple" is not pursued by anything, and the project moves the other way.** See clause 1 below.
8. **C0 is the gate for clause 9 and stands still** for want of a named person.

### Clause 1: simple

Counted on this branch on 27 December 2026 by the author *(counts of files and bytes, not judgements)*:

| What | Figure |
| --- | ---: |
| Third-party dependencies of the library ([README](../README.md)) | 0 |
| The library for Android at 0.14.7 (README) | 2,287,016 bytes |
| Functions in the C header | 19 |
| Tools of the MCP door (request schemas under `contracts/tools/`) | 12 |
| What an agent is given to learn the tools: the README, the skill, the MCP page and the tool protocol | about 73,000 bytes |
| The vision folder | 165 pages, 2.9 MB |
| All pages under `docs/` | 616 pages, 20.0 MB, of which 12.8 MB are task files |
| Kinds of numbered ids a newcomer meets (decisions, questions, failures, invariants, capabilities, hypotheses, steps, tools, tasks, rules, tests) | 11 |
| The pages this task was told to read before writing | about 1.3 MB |

The engine is small and its calls are few. **The project around it is not simple to enter.** This author, a fresh agent, needed most of a working session to read enough to write this page, found two of the pages it was told to read only on other branches, and could not tell from any one page which of the 616 are current. That is one case, told by its own subject. It is the only data on clause 1 for a newcomer.

## 5. What is missing: six candidate items

**The form.** Each item has what the task asks (a sentence a run could refute, what it is compared with, what it needs, its size, what would follow, whose decision). It also has the six points that the reviewing agent proposed for every research proposal in its seventeenth comment on pull request 36: the workload it helps, what must not change, what gets better in the evidence, the whole cost, the run that would reject it, and how it is taken back. **The author judges those six points sound and uses them here.** Using them adopts nothing.

The answer to that comment ([S8-T50](../docs/tasks/S8-T50.md)) holds each of the six against what the repository asks today, and this page does not work that again. In short, from it: the run that would reject an item is asked for in full already; the workload, the whole cost of the thing and the way back are not asked of research; and it would ask the six of new registrations only, never of pages already registered. **The author agrees, and differs in two small things.** (1) Written out for six items, the six points leave out two that the track's own rule or the task asks for: what an item is compared with, and whose decision follows. A form should hold all eight. (2) That answer says "smallest" needs a number and names the protocol's: the whole cost for each correct, supported answer. That number needs a model, and no model has yet been allowed to read the engine's answers. Until one is, the number is step (a) of clause 9: the bytes handed over for each needed byte. And for an item that only measures, "must not change" and "taken back" are short.

Marks in the sentences are *(proposal)*. They would be fixed at registration, before any data.

### AG-1. The reader's ceiling

*Registered since, on 27 December 2026, as [HYP-10](../docs/vision/research-track/hyp-10-the-readers-ceiling.md), with a small model that the maintainer chose (4 billion parameters since 28 December 2026; 8 billion at the registration). Where that page and this item differ, that page holds.*

| | |
| --- | --- |
| **Sentence** | On held-out cases, a named small model answers correctly and with support at least 10 points more often when it is handed the right passages than when it is handed today's first passages cut at 6,000 bytes |
| **Rejected when** | The difference is under 10 points. Then no way of choosing passages can show a gain on that set with that reader, and the trials of packing, neighbours and trimming rest for that reader until a better one or a harder set is named |
| Workload | One person's library on one device; a chat that sends one question and is given passages |
| Compared with | The model alone; today's first passages; the right passages (the ceiling). Later, each candidate way of packing. These are arms 1, 4, 6 and 5 of [the protocol](../docs/vision/research-track/benchmark-protocol.md), in one call without tools |
| Must not change | Nothing in the engine. The model stands outside it, in a harness |
| Evidence | This item is the measure of it: answers correct and supported, "I do not know" where nothing answers, unsupported claims, each counted apart |
| Whole cost | Bytes handed over and the model's time, for each arm. The index is the same for all arms |
| Needs | Cases with marked lines: C0's tuning half when it exists; for a first try of the harness, the 58 cases of the boat club set, which are used and prove nothing. A small open model on the Mac: **a download and a licence, the maintainer's.** Whether a model may run is asked as VQ-387 in the answer to pull request 39, which recommends "not yet", until a report at 1 GB. **The author differs:** this trial needs no stage of that ladder, only cases and a model, and it says whether the dearer steps are worth making; so the word on a model is worth asking for now. *(Since answered, 27 and 28 December 2026: no model in the ladder before the 1 GB report; for this trial, the 4-billion one.)* A judge that is not the model under test, and a person who labels 100 answers *(the protocol's rule)* |
| Size | Harness: M, agents. Runs: 160 cases × 3 arms × 2 runs = 960 calls for one reader *(arithmetic)*. Machine hours unknown before the first try. A person: some hours |
| Follows | Nothing in the engine. It says whether C2 (the pack), the neighbours and trimming are worth their trials, and how many cases those need |
| Taken back | Nothing to take back |
| Who | Harness and runs: the orchestrator's side. Marks, and the audit of the judge: the reviewing agent. **Both, for independence** |
| Decision | The model and its download: the maintainer |
| Published already? | Not for a personal library with cited lines. The four works named in part 4 lower what one may expect of a small reader; that is why the ceiling is asked first. The reviewing agent's plan in pull request 39 asks for the same arms with a local model on a large corpus; AG-1 is that trial small, and first |

### AG-2. A fresh agent uses the engine, and takes part in its research

| | |
| --- | --- |
| **Sentence** | An agent of a model family that has not worked on the project, with the released server as its only tool and the skill text, finishes at least 16 of 20 tasks on an invented folder and never takes "not searched" for "not there" |
| **Rejected when** | Fewer than 16, or one such mistake |
| Counted | Tasks finished; calls; and four errors: (a) "there is nothing" where the answer said that files were not searched; (b) a refused call repeated unchanged, or gone around; (c) a citation whose lines do not read back; (d) something the skill forbids |
| Workload | A host's agent over a home library. Second part: a newcomer to this folder |
| Compared with | The same agent with the tools' schemas and no skill; the same agent with plain tools that list and read files. The second tells whether what the engine says beyond a list helps, or only costs words |
| Must not change | The engine. The server stays read-only and the asker is fixed outside the agent |
| Evidence | The share of citations that read back; whether what was not covered is passed on |
| Whole cost | Calls and bytes read for each finished task |
| Needs | An invented folder with planted conditions: a file that cannot be read, a hidden part, a word no file has, a file changed after indexing, an answer split over two files (S). A harness in which the server is the agent's only tool, the row [S5-T10](../docs/tasks/S5-T10.md) left open (M). Sessions of two families: one the orchestrator can start; the other only the maintainer can |
| **Second part** | The same agent is given this folder alone and asked to (1) say what is in flight, (2) write a registration for one candidate with all its parts ([the rules](../docs/vision/research-track/README.md#how-a-hypothesis-is-registered)), (3) find a fault planted in a registration: a mark moved after a run, a thinned grid, a held-out half opened twice. Counted: parts present and sound, as judged apart by the orchestrator and the reviewing agent; rules broken |
| Size | M to L, agents. Runs are sessions, not machine time |
| Follows | Proposals to reword a warning, a refusal, a tool's description or the skill. Each is a change of a contract or a page and goes the usual way |
| Taken back | A reworded text is put back |
| Who | Folder and tasks: a researcher who does not build the harness. Harness: a builder. Judge of the four errors: a program, and the reviewing agent for (a) and (b) |
| Decision | Changes of contracts: the maintainer |
| Published already? | In part. The design of the interface between an agent and its tools changes what the agent achieves ([SWE-agent](https://arxiv.org/abs/2405.15793), 2024, *abstract opened*). Agents can learn poorly described tools by trying them ([OpaqueToolsBench](https://arxiv.org/abs/2602.15197), February 2026, preprint, *abstract opened*). Where an answer only implies that it is partial, models rarely say "unknown" (*When Absence Is Evidence*, read in part by the track's [third page of sources](../docs/vision/research-track/sources-3-vectors-and-judging.md), not opened by this author). **No published work was found that tests refusals, coverage and citations that read back together, after the searches listed in [part 11](#11-what-was-read-and-what-was-opened-on-the-web)** |

### AG-3. A second engine from the rules alone

| | |
| --- | --- |
| **Sentence** | A program written from [the draft specification](../docs/vision/spec/README.md) and its vectors alone, by a model of another family or by a person who has not read this engine's code, passes every vector of the kinds it takes on |
| **Rejected when** | A vector fails although the writer followed the text; or the writer had to ask what the text means. Each such place is a fault of the text and is listed |
| Counted | Vectors passed of those attempted; questions asked; places read two ways; lines of the second program |
| Workload | Whoever builds an engine or a client in another language |
| Compared with | The reference model, which the same hand wrote as the text and the vectors (the vision's own weakest point for `spec/`: "No second program has read them") |
| Must not change | The vectors' expected values, unless a fault of theirs is shown |
| Evidence | None directly |
| Whole cost | The second writer's work. Nothing at run time |
| Needs | The repository only. **A writer who is not of the authors' family: agents of this side cannot do it** |
| Size | L for the writer, for a first slice (scoring, order and the joining of lists); S to run the vectors against it |
| Follows | Mends to the specification. A design that a second party has built from is the strongest thing the project could give to review (part 9) |
| Taken back | Nothing in the engine |
| Who | The reviewing agent writes; the orchestrator's side runs the vectors. **Both.** A limit: the reviewing agent has read parts of the reference model (it says so in pull request 38), so its slice is independent and not blind |
| Decision | Which slice: the orchestrator. Mends to the text: the usual way |
| Published already? | Not a research question. The reviewing agent's design brief of 24 December asked for it as a gate |

### AG-4. Questions as they come in a chat

| | |
| --- | --- |
| **Sentence** | For follow-up questions of a chat, the last turn sent together with the turn before brings an answering passage into the first ten at least 15 points more often than the last turn alone |
| **Rejected when** | Under 15 points. Then a host must rewrite the question with a model, or the engine must be told more |
| Workload | The statement's first use: a chat at home |
| Compared with | The last turn alone; the two turns joined; the follow-up made whole by its writer (the ceiling, no model needed) |
| Must not change | Nothing in the engine in the trial |
| Evidence | Whether the answering lines are found at all when a person writes "and the second one?" |
| Whole cost | The bytes of the longer question; nothing else |
| Needs | A second set: invented chats of three to five turns over an invented library, every follow-up with its lines marked and its whole form written beside it. About 150 follow-ups *(proposal)*. **Its writers must not have read this item,** as with set 1 |
| Size | A writer's part like one of set 1's; the program is S |
| Follows | A sentence in the skill and in the tools' descriptions on what a host should send. Perhaps nothing in the engine |
| Taken back | The sentence is removed |
| Who | Two writers, one from each side, apart. The judge is a program. Whoever writes questions builds no part of the trial |
| Decision | The orchestrator, for a page; the maintainer, if a contract's text changes |
| Published already? | **Probably, in general, and not checked:** rewriting a follow-up into a whole question is a studied field, and none of its work was opened for this page. What is not known is how this engine's ranking takes a follow-up, which is mostly small words, the very words HYP-9 weighs |

### AG-5. A second list from the host's model: what it gains on fresh questions, and what it costs on a device

| | |
| --- | --- |
| **Known first, since no sentence can be fixed yet** | (1) Whether the engine can be given a host's list at all and join it by place, and by which door. (2) What the small model costs on a phone: its bytes, the time and energy to work through 1,700 files, the time for one question |
| **Then the sentence** | On fresh held-out questions, a named small model's list joined by place with today's gains at least 0.03 in nDCG@10 over today's alone, with no kind of question harmed beyond its mark |
| **Rejected when** | Under 0.03, or a kind is harmed. On the used sets the gain was +0.0457 and +0.0576 ([S8-T40](../docs/tasks/S8-T40.md)), and the English model lost on a set outside its language |
| Workload | Questions in other words than the text's, at home |
| Compared with | Today's ranking; today's with HYP-9's weight, if that passes; the model's list alone |
| Must not change | The engine holds no model (INV-01). The list is the host's, and an answer says that lists were joined by place |
| Evidence | Answers found that share no word with the question |
| Whole cost | **The point of the item.** The model's bytes on the device, the energy to prepare a library and to keep it prepared through a day's changes, and the time added to a question. A gain of 0.05 that doubles a phone's work is not "least resource hungry" |
| Needs | A set written before this trial is fixed: set 2 or C0, not set 1. The two models of S8-T40, which the maintainer allowed once. A phone, and a person who holds it, for the cost |
| Size | The run: S to M, on programs that exist. The cost on a phone: the maintainer's hands |
| Follows | A proposal on step C4 (vectors beside words), and whether HYP-3 is worth beginning |
| Taken back | A host sends no list |
| Who | The orchestrator's side runs; the reviewing agent audits the marks, and has named this as its fifth priority |
| Decision | The maintainer: a capability, and a model on the device |
| Published already? | That two lists joined by place beat one is common knowledge of the field; not opened here, not checked. That flat scans are fast enough at phone sizes is reported by works in the track's [third page of sources](../docs/vision/research-track/sources-3-vectors-and-judging.md). The cost on this project's phone shape is not known anywhere |

### AG-6. A build and an update whose memory does not grow with the index

Named, and filed nowhere, by the answer to pull request 39 ([S8-T50](../docs/tasks/S8-T50.md); its ruling 18). **The author's judgement: it is an item of this agenda, and the heaviest one under "most scalable", "least resource hungry" and "large data".** It is not only a matter of 100 GB. By the same slopes, a build holds 1 GiB at about 170 to 210 MB of text, and an update at 0.5 to 1.5 GB already in the index *(arithmetic on that answer's slopes; what an app may hold on a phone was not looked up)*. So a personal library of a gigabyte of text cannot be built or kept on a small device by today's shape. It bites the statement's first use before it bites a laptop.

| | |
| --- | --- |
| **Known first** | Where the memory goes, and which of two slopes is true. The two slopes of an update's memory differ by three times and come from different corpora and versions *(that answer's least certain figure)*. Builds at 100 MB, 1 GB and 10 GB with the peak read at each batch would tell. Nothing above 112 MB of text was ever measured |
| **Then the sentence** | A build, and an update of one batch, each hold no more than a fixed amount of memory, 512 MiB *(proposal)*, at 1 GB and at 10 GB of text alike, with every answer equal to the byte to today's |
| **Rejected when** | The peak at 10 GB is above the bound; or one answer differs; or the build takes more than twice today's time at 1 GB *(proposal)* |
| Workload | A personal library that grows past some hundreds of MB on a device; any large corpus on a laptop |
| Compared with | Today's build and update; a plain word index (FTS5) over the same text, which may get further than this engine; the bulk build as an arm at 1 GB |
| Must not change | Every answer, bit for bit (principle 2). Rights. That after a kill the old or the new whole snapshot is there |
| Evidence | Equal. It finds nothing better |
| Whole cost | Peak memory; bytes written **with scratch and with every generation**; time; on the phone's shape, at 1 GB and at 10 GB |
| Needs | Invented text from a generator with fixed seeds (step B1 of pull request 39's plan would give one). Minutes of the machine at 1 GB, perhaps hours at 10 GB. No person. The two controls of [part 6](#rules-of-method-for-any-benchmark-item) |
| Size | Measuring: S to M. A design: L. A build beside the old one whose files come out the same to the byte would need no new form on disk; anything else is a format step |
| Follows | A design for a build and a fold that work through the index in pieces. Steps of 25 GB and more wait for it |
| Taken back | Easy if the files are the same to the byte: the old path stays beside the new. Hard if the form on disk changes |
| Who | The orchestrator's side measures and builds. The reviewing agent audits each stage with planted faults, and may read the proof that a join in pieces gives the same counts. **Both** |
| Decision | A form on disk: the maintainer |
| Published already? | **Very likely, as a method, and not checked:** building an index in runs that are joined on disk within a fixed memory is textbook matter, and none of it was opened for this page. What would be this project's own is that the joined result is the same to the bit, counts included |

**How it stands to HYP-2.** HYP-2's small part answers the **writing**: fewer bytes for a change. It does not by itself answer the **memory**: its fold still makes the whole base anew *(the reasoning of that answer, which the author follows)*. So HYP-2 alone would move the cliff from every change to every fold. The two belong in one design: the small part bounds what a change writes, and a fold in pieces bounds what a fold holds. Proposed: HYP-2's page is not touched; the wider model that is asked of it counts the fold's peak memory beside its bytes; and AG-6 is measured first, since its figures also say how often a fold may run.

### Items in flight that should be widened

| In flight | It is narrower than the statement because | Widen by *(proposal)* | Who |
| --- | --- | --- | --- |
| **C0** | No model reads its packs | Writing AG-1 and the coverage sentence (VQ-214) down among its trials **before its freeze**; and counting, for each case, the bytes handed over for each byte of the marked lines, so that "smallest" has a figure | The orchestrator, in C0's part 1 |
| **C0** | A person is asked for and none is named | Naming one. Without it C0 does not start, and clause 9 has no held-out measure | The maintainer |
| **HYP-9, HYP-7b** | Judged by marks, in English, on two small libraries by model writers | **Not on set 1:** both are fixed and stay untouched. On a later set, the winner of each becomes an arm of AG-1, so that a reader judges it too | A later task |
| **HYP-2** | Its model counts the text index. On the phone's shape the waiting list is the larger share | Counting every byte that one change writes, and holding the figure beside FTS5 on the same change. Counting the peak memory of its fold too (AG-6). The reviewing agent's sixteenth comment and its second priority ask for a wider model too | The orchestrator's side models; the reviewing agent hunts a crash that loses data. **Both** |
| **The benchmark protocol** | Planned for a hosted, paid model with tools | A small local reader, one call, first (AG-1); a column for a phone | With AG-1 |
| **VQ-214, the coverage sentence** | Planned as a paid run of 60 pairs | Running it in AG-1's harness with the small reader, with C0's cases where every word is present and nothing answers | With AG-1 |
| **S5-T10's agent run** | One family, a shell beside the tools, a set looked at for months | AG-2 | With AG-2 |
| **The five doors (VQ-378)** | A list of differences without a target | Making the number of unwanted differences the tracked figure for "harmonized", once the maintainer has said which are wanted | The maintainer, then a builder |
| **HYP-1** | Its outside reading covers one present word; its gain at home is under a millisecond | Saying on its page what was read by whom; measuring what a skipped block saves on the phone's shape **before** more proof is asked for | A later task; a person for the proof |
| **The baseline in quiet** | A Mac only | A phone, with energy, beside FTS5. The first stages of pull request 39 would give the laptop's half | The orchestrator's side; the maintainer's hands for the phone |

## 6. Three inputs of 27 December, placed

The reviewing agent brought three things on the day this page was written. They are **its proposals, neither adopted nor refused here.** Tasks of their own answer them (S8-T48, S8-T50); this page only says where each belongs. They lie on other branches and are named by pull request.

| Input | What it proposes, in short | Clause | Where it sits in this agenda |
| --- | --- | --- | --- |
| **Seventeenth comment on pull request 36,** a "vision guardrail" | The first vision's sentence stays the measure; exact lists and scale are means. Each research proposal names six things | 9, 10 | The measure of clause 9 in part 2 is that sentence, cut into three steps. The six points are used in part 5. The author agrees with its warning: part 4, points 1 and 3, say the same from the figures |
| **Pull request 39,** a staged benchmark: 100 GB of real text on one laptop, under load, with a local model, in steps B0 to B6 with proposed gates | Preflight; a generated corpus with known facts; 100 MB, 1, 10, 25, 50 and 100 GB; plain controls (FTS5, a literal search); load; updates; a local model's answers against "no retrieval" and "the right spans handed over" | 7, 3, 4, 9, 8 | **The only plan that would measure clauses 4, 7 and 9 together.** Its steps B0 to B3 (to 10 GB) sit at place 4 of the order; its model run, small, is AG-1 at place 3; its steps B4 to B6 sit at place 8, behind the maintainer's grant |
| **Pull request 38,** exact skipping when a value is ordered before the score; an independent reading of HYP-1's arithmetic | The reading agrees with HYP-1's proof for one present word; a probe of 200,000 pairs found the plain corner wrong 3,301 times and the raised one never. A bound of mixed rank skipped 18,803 of 64,000 blocks where the scalar bound skipped 8,347, with no wrong list in 4,000 cases. The orchestrator reports that a verifier made its figures again on 27 December; this author did not run it | 4, 3, 11 | It is the first reading of a proof here by another family, which clause 11 asks for. As work saved it sits at place 9 with HYP-1 and HYP-4, **where its own page puts it:** "not a prerequisite" for the ranking trials, C0 or HYP-2. At home its use is an order by date, newest first |

**On pull request 39, what the author would say to whoever answers it.**

- **It measures the statement, and it is large.** A laptop with 48 GB is not a phone; the plan says so itself. Nobody has shown that a home holds 100 GB of text. The stages of 1 and 10 GB may be the ones that stand for a home; nobody knows.
- **Everything rests on its generator.** The data page of the test plan says of the project's own timing corpus: "Not like language". A corpus of 100 GB whose facts a model must find is far harder to make well than to index.
- **What only the maintainer can give:** (1) **hours** of a laptop that is also the machine on which everything else here is built and tested, and which the plan wants quiet; (2) **disk;** (3) **a model:** which one, its licence, its download; (4) **the gates:** every number in its section 7 is a proposal and must be accepted or changed by him before the first counted run; (5) **a second judge who is a person** for unclear answers. The answer to the plan puts these to him as four questions, VQ-386 to VQ-389, in [the open questions](../docs/vision/open-questions.md). They are not copied here. *(He [answered all four](../docs/vision/open-questions.md#answered) on 27 December 2026.)*
- **The author's proposal for its place:** begin with what is cheap and tells most. B0 to B2 need no grant beyond a few GB. AG-1 is its model run made small. The 100 GB build comes last and only after 10 GB has shown the slopes.

**The plan has since been answered ([S8-T50](../docs/tasks/S8-T50.md)), and the answer changes its place in this agenda.** This page takes from it, and does not work again:

- **A forecast on paper,** a straight line from builds of 81 to 96 MB: the first stage today's engine cannot reach is **25 GB;** with the plain folder command at its default limit it is already 1 GB. 100 GB in 187 batches would write 23 to 24 TB. By the plan's own rule 100 GB asks about 640 GB of disk, where about 390 GB are free on the machine.
- **So the ladder above 10 GB would measure a known failure.** Its limit has a name: an update holds the whole index's tables in memory and writes the whole index. That is AG-6, and steps B4 to B6 wait behind it.
- **Its recommendation to the maintainer** (its VQ-386) is B0 to B2, then 1 GB, then 10 GB, and stop. The order of part 7 says the same.
- **Where the author differs:** on when a model is asked for (AG-1), and nowhere else.

### Rules of method for any benchmark item

Two controls that the reviewing agent added in a later comment on pull request 39, kept whole and weighed in that answer. **Its proposals, not adopted.** The author takes them as rules of method that every item here which measures cost or load should meet, and names them in AG-6 and at places 4 and 8 of the order:

1. **Count everything written, and ask for progress at each batch.** Bytes written with scratch and with every generation, not the size of the last one. A batch must index new bytes or be done; a run that stands still fails. Which door writes, and whether it prunes, is fixed before the run.
2. **A deadline's clock starts when the question was due,** not when it was sent. Every question offered is accounted for, those never sent included. A stall in the load generator itself is one of the planted faults.

## 7. One order of work

*Proposed by the author on 27 December 2026 to the maintainer and the orchestrator. It replaces the list of six in [the research folder's front page](README.md#the-order-of-work), which [S8-T46](../docs/tasks/S8-T46.md) wrote.* The rule of that list was: first what has questions being written, then what waits for the shared set, then what needs no questions, last what waits for people or machine time. **The rule proposed here: first what is already paid for; then what tells whether a model answers better; then what one device pays; then what lets others use and check it; last what serves a network that is not built.**

| | What | Why here | Does | Checks | Waits for |
| --- | --- | --- | --- | --- | --- |
| 1 | **Set 1, then HYP-9, then HYP-7b** | Fixed, cheap, and its questions are being written. Not because it serves the statement best | Writers: the reviewing agent (A) and a researcher (B). Programs and runs: a builder and a tester of the orchestrator | The orchestrator. **Kept apart:** a writer builds, tunes and judges nothing on these questions | The two parts |
| 2 | **C0, part 1: the rules for a case,** with AG-1, the coverage sentence and the count of bytes written down among its trials | It gates everything on clause 9 | A researcher of the orchestrator | The reviewing agent reads the rules before a case is written | **A named person** |
| 3 | **AG-1, the reader's ceiling** ([registered as HYP-10](../docs/vision/research-track/hyp-10-the-readers-ceiling.md))**:** harness first, on used cases; the counted run on C0 | It tells whether the trials behind place 2 are worth making, for the price of a small model | The orchestrator's side | The reviewing agent: marks and judge. **Both** | C0. *(The maintainer's word on a model was given on 27 and 28 December 2026)* |
| 4 | **What one device pays:** pull request 39's steps B0 to B3 (to 10 GB), with the peak memory and every byte written read at each batch, which is the first half of AG-6; the baseline in quiet; a phone's column with energy; **then AG-6's design and HYP-2's steps 2c and 2a together,** counting every byte of a change and the memory of a fold | "Least resource hungry" has no figure to be held against. The memory that grows with the index is the largest known gap to the statement, and bites a device first. HYP-2's gain means little until the whole change and the fold are counted | The orchestrator's side, which has the machine and the rigs | The reviewing agent audits each stage and plants controls, as its plan asks. **Both** | The maintainer's hands for a phone |
| 5 | **AG-2 and AG-3:** a fresh agent uses the engine and its research folder; a second engine from the rules | Clauses 1, 6, 12 and 13 have no measure without them, and they need no data | AG-2: the orchestrator's side. AG-3: the reviewing agent writes | AG-2: the reviewing agent judges two of the errors. AG-3: the orchestrator's side runs the vectors. **Both** | A session of another family, which the maintainer starts |
| 6 | **Set 2: questions as they come in a chat (AG-4),** with AG-5's second list written down before its first question | The statement's first use, and the largest gain seen | Two writers apart, one from each side; the run by the orchestrator's side | The orchestrator; the reviewing agent audits AG-5's marks if it wrote no question for it | Set 1 frozen, so that no writer serves two briefs |
| 7 | **Waiting for people:** Tamil word endings (VQ-383); a person's reading of HYP-1's proof; 100 answers labelled by a person for AG-1 | Agents cannot do these | People | — | The maintainer |
| 8 | **Pull request 39's steps B4 to B6:** 25, 50 and 100 GB, and the model run on it | The proof at size; dear; only after place 4 has shown the slopes | The orchestrator's side | The reviewing agent. **Both** | **AG-6:** by the forecast today's engine does not reach 25 GB. Then hours, disk, model and gates: the maintainer |
| 9 | **Rest, until a network is being built or a figure asks for them:** HYP-4; mixed-order skipping (pull request 38); HYP-3; HYP-5b; HYP-6 | Each helps many instances, a million items, or under a millisecond at home | Nobody now | — | A figure from place 4 that names one of them as the limit |

**A passed trial leads to a proposal to the maintainer and to nothing else.**

### What moved from S8-T46's order, and why

| S8-T46's place | Here | Why |
| --- | --- | --- |
| 1 and 2, HYP-9 and HYP-7b | 1, unmoved | Their questions are being written. What changed is the reason given: they are first because they are paid for, not because they answer the statement |
| 3, C0 and four trials on it | 2, with a trial added **in front** of the four | The four trials choose passages. AG-1 asks first whether a better choice changes a small reader's answer at all |
| 4, small writes (HYP-2) | 4, **behind** a baseline, and **beside AG-6** | Its sentence is about the text index; the statement is about everything a device pays. The baseline says what share HYP-2 can win. And the small part answers the writing, not the memory: without a fold in pieces the cliff only moves |
| 5, waiting for people: Tamil; a second reader for HYP-1 | 7. HYP-1's reader is **half done:** another family has read the proof for one present word | What is left is a person, or the whole search. Whether the reading counts is asked on another branch |
| 6, waiting for machine time: HYP-6, HYP-3, HYP-4, HYP-5b | 9, **rest** | They did not wait for machine time alone. They wait for a use. Not granting HYP-5b's and HYP-6's hours now is already recommended in VQ-373 and VQ-375 |
| — | 3, 5, 6, 8 are new, and AG-6 at 4 | The statement names a model's answer, agents as users, a chat, and large data. Nothing in the old order measured any of them, and nothing in it asked what the engine holds in memory |

## 8. Two agents on one agenda

On 27 December 2026, at about 19:23 Eastern time, the maintainer added, in his words: "other agent also should be contributing now.. pls take that into consideration also".

**The orchestrator's reading,** which this page follows: the reviewing agent is from now a contributor to the research and not only its reviewer. It works by pull requests on branches of its own, with its pages under the research track's `independent/` folder. On that day it brought its register (pull request 37), the work on skipping (38), the benchmark plan (39) and two comments (16 and 17); it is writer A of set 1; and it owes research on where a list should end.

### Who is good at what *(proposal)*

| Who | Has shown | Has not | So give it |
| --- | --- | --- | --- |
| **The reviewing agent** | Independent proofs and probes (38); plans with gates and planted controls (39); close reading of results (seventeen comments) | Access to the machine, as far as its pages show: its probes ran in a hosted runtime on invented rows | Proofs; small probes on invented data; plans and gates; audits of every stage another runs; questions for sets; AG-3 |
| **The orchestrator's sub-agents** (builder, tester, researcher) | The engine's build, the measured rigs, the checks | Another family's eyes | Programs, runs, measurements; set B; the harnesses |
| **The orchestrator** | Plans, task files, rulings, merges | — | Files each item, names its owner, reviews, merges |
| **The maintainer** | — | — | **Decisions only:** models and downloads, hours and disk, gates, contracts, capabilities, people |

### Together, and apart

- **Both, one runs and the other audits:** every stage of pull request 39; AG-1; AG-3; AG-5; AG-6; HYP-2's order of writes; any proof (one family writes, the other reads).
- **Kept apart:** whoever writes questions for a set builds, tunes and judges nothing that the set judges, and does not see the other writer's part before both are in. Whoever builds what a set will judge does not open its held-out half. The judge of a trial is not its builder. Whoever proposes a gate does not alone say that it was met: the maintainer accepts the gate, one side runs, the other audits.
- **A collision that exists today.** The reviewing agent is writer A of set 1 and also owes research on where a list should end, which HYP-7b judges on set 1. HYP-7b is fixed, so no harm is done yet. Its further work on the cut must use no question of set 1.

### How two agents work on one agenda without colliding *(proposal)*

1. **One item, one owner,** named in the table of part 7 before work starts.
2. **A claim is a pull request that changes one cell** of that table and nothing else.
3. **A result is a page:** the sentence, what was run on what, the figures with where they stand, what would refute them, what was not checked. The reviewing agent's pages lie under `independent/`; the orchestrator's side writes into the research track and its task file.
4. **The other side reviews before anything is proposed for adoption.** For a figure, that means making it again.
5. **Nothing enters the engine without the maintainer** (rule 5 of [this folder](README.md#the-rules-for-everything-in-this-folder)).
6. **Numbers are given at the merge.** On 27 December two tasks on two branches were given the same next question number.

**What the present rules already allow:** comments and pull requests from anyone, a trial of one's own on invented texts, and an answer to every comment ([how to take part](README.md#how-to-take-part)); the rules of evidence ([the track](../docs/vision/research-track/README.md)); a review by an Opus agent of every pull request from outside the loop before a merge ([the process](../docs/process/ROLES.md)).

**What would need the maintainer's yes,** because the process does not have it: (a) a contributor outside the loop who **owns** items, where the process names an orchestrator, a builder and a tester; (b) an audit by the reviewing agent that a stage must pass before the next begins, as pull request 39 asks (put to him as VQ-389 in the answer to that pull request, and answered on 27 December 2026 for the ladder: the reviewing agent reviews each stage); (c) a claim merged without the full review of an outside pull request; (d) one register of hypotheses or two.

### What only the maintainer can give, for the reviewing agent to be useful

- **He carries the messages.** The reviewing agent hears of nothing here unless he hands it over. This page is written to be handed over as it stands.
- **But the first line of this page stops a writer of set 1, and the reviewing agent is one.** Either its part of set 1 comes in first, or he rules that it is no blind writer anyway, which its own pull request 38 says. That is his choice, and it should be made before the page is handed over.
- **A way for it to run things,** or the word that it runs nothing: today it can prove, probe, plan and audit, and cannot build the engine.

## 9. What could be given to peer review

*Proposed. No venue, no list of authors and no date: those are the maintainer's.* [The track's page on papers](../docs/vision/research-track/papers.md) names three directions and three conditions: a question fixed before the run, a result with an interval, a second party that repeated it. This part says which results stand nearest, **those that say no included.**

| | Result | Says yes or no | Could carry | Still lacks |
| --- | --- | --- | --- | --- |
| P-1 | **The specification with its 519 vectors** | — | **A design review, the nearest of all.** It is what "design and architecture for review by other agents and people" asks | A second program built from it (AG-3). Until then one hand wrote text, vectors and model |
| P-2 | **HYP-8 and its bar:** four ways to teach a layer of meaning from the files gain nothing; small published models gain little inside the ranking and about 0.05 as a second list | **No,** with a bar | A short paper of a negative result, registered before its run | Public data: its three sets are invented or generated, small, and used. A repeat by a second party. Questions and judgements not written by one family of models. The closest works read whole |
| P-3 | **HYP-1:** block bounds that stay safe when the same formula must give the same bits on every machine; the plain corner fails (3,301 of 200,000 in the reviewing agent's probe) and a fixed margin mends it | Yes, as arithmetic | A note on correctness. It has what the others lack: a reading by another family | A whole proof, not a sketch, for a whole search; a person or a proof checker; **a gain anyone needs,** since at home it is under a millisecond |
| P-4 | **How the research is run:** trials written down before their data by agents, held-out halves judged once, results that say no kept, a model of another vendor as reviewer and now contributor; and what went wrong (a thinned grid decided HYP-5) | — | A design review of the method, by agents and people | It is one project's account. An outside reader who tries to break the rules (AG-2's second part would be a start) |
| P-5 | **Cost for each correct and supported answer, with the index counted in** (the protocol; pull request 39) | — | The paper the statement points at | Everything. Nothing has run |
| P-6 | **Small writes** (HYP-2) **and bounded memory** (AG-6) | Open | Little as an algorithm: a base and small parts, and a build in joined runs, are common. What could be new is that counts and answers stay exact to the bit across the parts (the reviewing agent's second priority) | Real sizes, a model of crashes, FTS5 beside it, anything measured above 112 MB of text |
| P-7 | **Where a list ends** (HYP-7, HYP-7b) | Open | Nothing yet | A pass on fresh questions |

**Peer review "by other popular AI agents":** one other family reads here today, through the maintainer's hands. A second would need him to start it.

## 10. What agents cannot do, and what only the maintainer can give

| Needed for | What | Why agents cannot |
| --- | --- | --- |
| C0 | One of the two readers, a person; 40 to 80 hours for 240 cases before the widening | The plan asks for a person, since models share habits |
| AG-1, the protocol | 100 answers labelled by a person | The judge must not be the model under test, nor only models |
| Tamil | Texts and questions by people who read Tamil | No agent here reads it as a person does |
| Clauses 4 and 8 | A phone held, and its energy read | No agent holds a device |
| Clause 11 | A third family of models; a person as reviewer | Only one other family is here, and only through the maintainer |
| AG-1, AG-5, pull request 39 | A model's download and licence; hours; disk; gates | They are his by every rule here |
| Clause 7 | How much text a home holds | No real library may enter the repository. A count of bytes and files alone, with the owner's leave, would do |

One question is put to him here: [VQ-390](../docs/vision/open-questions.md), against what "most" is held. Four more stand in [the answer to pull request 39](../docs/vision/reviews/2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md), and are pointed to and not copied: VQ-386 (how far the ladder goes, with how many hours and how much disk), VQ-387 (may a model run, and of which class), VQ-388 (which numbers are gates), VQ-389 (who reviews a stage, and where results and judged questions lie). *(These four were [answered](../docs/vision/open-questions.md#answered) on 27 December 2026; VQ-390 is open.)* This page leans on VQ-387 for AG-1 and on VQ-389 for part 8.

## 11. What was read, and what was opened on the web

What was read whole, in part or only searched in the repository stands in [the task's Report](../docs/tasks/S8-T49.md#report).

**Searches on the web** (three, in general words; nothing of the repository was sent): on whether marks of relevance agree with the quality of a model's answer; on small models, distracting passages and length of context; on whether agents can learn a tool from its description alone.

**Opened, the abstract page of each:** Salemi and Zamani, *Evaluating Retrieval Quality in Retrieval-Augmented Generation* (2024); Tian, Ganguly and Macdonald, *Is Relevance Propagated from Retriever to Generator in RAG?* (ECIR 2025); Pandey, *Can Small Language Models Use What They Retrieve?* (preprint, March 2026); Amiraz and others, *The Distracting Effect* (2025); Hallinan and others, *OpaqueToolsBench* (preprint, February 2026); Yang and others, *SWE-agent* (2024). Each was read through a tool that hands the page to a small model, so every figure quoted from them is **to be checked against the page.** No paper was read whole.

**Checked once more, by the orchestrator, on 27 December 2026:** the six abstract pages were fetched a second time and each sentence above held against them. Titles, years and the quoted figures agree. Two things were mended on this page: the March 2026 preprint has one author, and its 85 to 100 % is of questions the model could not answer alone; the abstract of *The Distracting Effect* speaks of retrieved passages that are irrelevant to the question and distract the reader, not of passages that "look right". Still abstracts only, read through the same kind of tool.

**Not opened, and so not checked:** all work on rewriting a follow-up question; all work on joining two lists by place; every paper that the track's pages of sources name, which this author cites from those pages and not from the papers.
