# The vision as the maintainer restated it on 27 December 2026

> **The statement below is the maintainer's. The reading under it is its author's and is *Proposed*.**
> The statement is his direction for the work. **It approves no row of [the decisions](decisions.md), answers no [open question](open-questions.md) and approves no capability.** Those go the usual way, through the [capability process](../capability-process.md).
> The reading was written by a fresh agent (Fable 5.2), which had not seen the project before, in [S8-T49](../tasks/S8-T49.md). What the research should do about it stands in [the research agenda](../../research/agenda.md).

## The statement

Written by the maintainer on 27 December 2026. As he wrote it, spelling included:

> "So I want to ensure we unerstand our overall visiion clearly, we want to build the simple, most relevant, most scalable, most efficient/fast/least resource hungry and harmonized search engine that people and AI agents can use for building applications and experience over large data set from chat exprience for home andperosnal use with on device search and llm answers.. provide best context for LLMs to respond effectively and be successful in ther goals.. towards this we are doing new research and identifying algo that are suitable for our needs.. wwe will also end of this contribut algo papers to peer review, design and arch for peer review from other populare AI agents and people and also give an open sourced code for people and AI agnts to use.. so our interface shoudl be AI forward and people forward and harmonize so everyone can use it.. and improve upon it"

A minute later he asked that a fresh agent hold the research against it. That request stands in [the task file](../tasks/S8-T49.md#why).

## Read clause by clause

*Proposed, and the author's reading, not the maintainer's.* The clauses are cut and numbered by the author. The third column asks one thing only: does [the vision's front page](README.md) say this already, say less, or say nothing?

| | Clause | What it asks of an engine | The front page |
| --- | --- | --- | --- |
| 1 | Simple | Little to learn, to build in and to carry: for whoever calls it, whoever ships it in an app, and whoever writes a second engine from the rules | **Says less.** "Anyone can build one" and principle 11 make the rules open. Nothing says that the engine or its interface stays small. The nearest rule is INV-09 of [the register](../requirements/README.md): complexity is earned by measurement |
| 2 | Most relevant | The passages that answer stand first, for the questions people and models really ask. "Most" needs a rival and a set of questions | **Says less.** "The joined list is right, not only plausible" speaks of joining lists exactly, not of the best order. [The use cases](use-cases.md) name measures; none is held against another engine |
| 3 | Most scalable | One engine from a small library to a very large one, and from one instance to many | **Says it, and refuses the superlative.** One engine from a phone to a network is the page's main matter. [VQ-01e](open-questions.md) calls "the most efficient and scalable engine" an aim: no fair test was found, and nothing is claimed |
| 4 | Most efficient, fast, least resource hungry | Little time, memory, storage written and battery, for a build, a change and a question | **Says less.** Principle 8 gives all work a limit, and the engine "knows its machine". A limit is not "least". VQ-01e again |
| 5 | Harmonized | One way to ask and one form of answer, whoever asks and by whichever door; parts that fit each other | **Says part.** Principles 2 and 11 are harmony between machines and between implementations. Harmony between the doors a caller uses, and between a person and an agent, is not said |
| 6 | People and AI agents use it to build applications and experiences | The engine is a part that others build with, and both kinds of builder are meant | **Says less.** "Anyone can build one" is about building an engine, not about building with it. One sentence names both readers of an answer: "a person or a language model never takes 'not searched' for 'not there'" |
| 7 | Over large data sets | Much data. How much is not said | **Says it for many instances.** For one device it says "small enough to live inside an app on a phone". No size of a library is named on the page |
| 8 | From a chat experience for home and personal use, with search on the device and answers by an LLM | The first use: a person at home asks in a chat, the search runs on their own device, and a model words the answer | **Says the device, and another order of uses.** Principle 1: a lone instance is complete. But the page puts "language-model applications and commerce" first and "personal" fourth. A chat is not named. [The first vision](../journey/01-vision.md) starts where the statement does: "the files and folders on one person's machine" |
| 9 | The best context for LLMs, so that they respond well and reach their goals | What the engine hands to a model is judged by what the model then does with it | **Says less.** The page says what an answer tells (its origin, what was not searched) and that the engine is "not a writer of answers" (principle 9). It does not say that the passages are the best a model could be given. The first vision does: "the smallest set of authorized source passages that best supports a correct, cited answer" |
| 10 | New research, to find the algorithms that suit our needs | Try, measure, and keep what suits this engine's uses | **Says it.** Principle 10, built by proof, and the reading order's row on research. "That suit our needs" is narrower than what the research track holds today: [the agenda](../../research/agenda.md) says where |
| 11 | Algorithm papers to peer review; design and architecture to review by other AI agents and by people | Results that others can check and repeat; a design read by more than its authors | **Says part.** [Governance](governance.md) and the reviews by another vendor's model are there. Papers are named only in [the research track](research-track/papers.md) |
| 12 | Open-sourced code for people and agents to use | The code is public, under a licence that lets others use and change it | **Says less.** Principle 11 opens the rules. That the code is open is a fact of the repository (its `LICENSE` file is the MIT licence), not a sentence of the page |
| 13 | An interface that is AI-forward and people-forward, harmonized so that everyone can use it and improve upon it | An agent and a person can each learn it from the repository, act on what it tells them, and change it by a known way | **Says nothing of an interface made for agents.** Principles 3 and 4 are its base: nothing is missing in silence, and every result keeps its origin. "Improve upon it" is governance's matter |

## Where the statement and the front page pull apart

*Proposed.* None of these is settled here.

1. **Which use comes first.** The statement begins at home, on one device, in a chat. The front page gives most of its room to many instances answering as one, and names personal search fourth.
2. **"Most", three times.** The front page claims no superlative ([VQ-01e](open-questions.md)). The statement uses three. A superlative cannot guide research until it names a rival, a device and a set: [VQ-390](open-questions.md) asks which.
3. **The measure moves from the list to the reader.** "Best context" is judged by what a model does with it. The front page judges the list. Finding and answering can stay apart (principle 9) while the finding is measured by the answering; but then a model has to be named. Whether one may run is asked as VQ-387 in [the answer to pull request 39](reviews/2026-12-27-a-seventeenth-comment-and-a-100-gb-plan-answered.md). *(Since [answered](open-questions.md#answered), on 27 December 2026.)*
4. **"Simple" has no place on the front page,** and the project has grown large: see the figures in [the agenda](../../research/agenda.md#clause-1-simple).

## What this page does not do

It changes no principle and no decision. It is not a new vision: the [front page](README.md) and [the first vision](../journey/01-vision.md) stand as they are. If the maintainer wants the front page brought in line with his statement, that is a task of its own.
