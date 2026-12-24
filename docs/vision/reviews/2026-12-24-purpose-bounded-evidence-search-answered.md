# Purpose-bounded evidence search: the three comments, answered

**Status: Proposed.** 24 December 2026, for [S8-T15](../../tasks/S8-T15.md). It answers [three comments on pull request 36](2026-12-24-purpose-bounded-evidence-search-comments.md), which stay as filed. Verifier, researcher and author: Claude Opus 5.6. Nothing in the comments is adopted or refused here.

**Whose a figure is.** *(comment)* is the other agent's. *(run)* is a program of this task, on invented data; the programs lie outside the repository, and one that can be kept is described in [HYP-5](../research-track/hyp-5-a-stop-that-is-proved.md). *(repo)* is a page of this repository. A cost here is an abstract unit, never a time.

## 1. The first page

**What the comments ask.** When may a search stop? They propose one that is told what must be covered, reads the most promising block next, and stops when nothing unread could change the answer. They give a proof for a small case, an experiment, and a request to challenge both.

**The experiment is right.** It was run as written, and again as a new program written from its words. Every count agreed.

**The proof is right, for what it says.** If the least and the greatest possible state of the data give one decision, that decision is certain. It holds for goals that adding a fact can only push one way, and only if every bound is true.

**The proof is not new.** The rule was published for databases in 2004, with a message to the user that the answer is complete. Answers with a certain and a possible part, for data that is missing or late, are from 1989 to 1993. Buying the cheapest reads until bounds are tight enough is from 2000. The greedy choice for each unit of cost has a theory of its own ([section 6](#6-what-is-published-already)). We found no single work that joins all of it with rights, versions and word lists. That is a list of parts, not an invention.

**The saving of 18.4 % is real and does not say much.** It is against an order by number, which is a weak rival.

- "Cheapest first" alone brings about 15 of the 19 points.
- Skipping duplicate blocks brings between 1 and 3 on the comment's data.
- Where a block costs more the more it holds (one unit, and four for each fact it truly holds), the saving falls to 2.5 %.
- Where bounds are exact, a plain rule sometimes beats the greedy one.

**What we found that the comments do not say:**

1. **The trust in an answer differs by answer.** `conflict` rests on what was read and needs no bound. `absent` rests on what was read and found empty, on bounds for the rest, and on a scope that is sealed. With every block read it needs no bound *(mended after the test)*.
2. **For documents the problem gets much smaller.** Every document lies whole in one part. The question "is there a passage with all these words" is then a maximum over the parts, and the best order is known.
3. **"X and Y, but not C" can be proved too,** with the ends chosen by sign. The comments leave such goals open.
4. **That two of our own pages do not fit on hidden documents.** The comments do warn of the danger itself (comment 3, section 5: no hidden entity may show through bounds or counters), and it is published: Büttcher and Clarke, [A Security Model for Full-Text File System Search in Multi-User Environments](https://static.usenix.org/event/fast05/tech/full_papers/buettcher/buettcher.pdf), FAST 2005 *(part, by the tester)*, show that the order of results alone betrays how many hidden files hold a word. What the comments could not know is that the specification and the design's card clash here. That needs a rule before any use ([VQ-350](../open-questions.md)) *(mended after the test)*.

**Where it could pay.** Not inside one index: the word lists already know the answer in microseconds. It could pay where a read is dear, such as a part on another device, or cannot be had, such as a part that is away.

**The first exact goal we chose:** *in the files this asker may see under one folder, is there one passage that holds all the words asked, and does its file hold a word the host named as a warning?* It is registered as [HYP-5](../research-track/hyp-5-a-stop-that-is-proved.md), against plain rivals that may win.

**The first step has been run, and it does not decide the hypothesis** *(added by the orchestrator after the run and rewritten after the test, 24 Dec 2026)*. A program by a second hand counted 120 kinds of invented worlds, three times over. On that grid, by the marks registered beforehand, the verdict is *refuted*: the proved stop cost under 10 % less than the plain way in every cell where asking a part is dear, 0.5 % over all of them, 6.4 % in the best; no outcome was wrong. Inside one index it cost 1 % more. **But the grid decided that verdict, and the grid was the orchestrator's:** to keep the run short it held the warning word in 1 file of 5 in 64 of its 66 dear cells, and the rarer value of HYP-5's own table, 1 in 100, in two. The tester showed with the same program that where the warning word is rare in a part and the asked words stand together, the proved stop costs 48 to 81 % less; and that over the page's whole table the same marks say *open*, never *passed*. The orchestrator ran two of those figures again and got the same. So: no saving where nearly every part holds the warning word, a large one where few do, and nobody has counted which of the two real collections are. The result is in [HYP-5](../research-track/hyp-5-a-stop-that-is-proved.md#5a-as-run). All of it is counts on invented data.

**What only the maintainer can decide:** [section 8](#8-for-the-maintainer). Nothing waits for it, and the first step needs no decision.

## 2. The comments, statement by statement

### Comment 1: what needs inventing

| Statement | Answer | Why |
| --- | --- | --- |
| Keep what must be covered apart from the physical work | **Agree** | [Evidence](../design/evidence.md) has goals of a call (`for`), and the plan has required words. Neither steers the reading |
| A state for each obligation, and a certificate when conditions permit | **Agree, for goals that can be counted.** | Published in several forms ([section 6](#6-what-is-published-already)) |
| Read next what promises most for its cost | **In part** | Right as a heuristic. For our first goal a simpler order is provably good ([section 5](#5-the-first-exact-goal)) |
| Stop on a proof *or* on an explicit policy of sufficient context | **First half agree; second half not in the engine** | Whether text is sufficient is a judgement by a model or a person. The engine has neither (INV-01). [HYP-4](../research-track/hyp-4-stop-and-go-on.md) says the same |
| Never claim truth or completeness from a score | **Agree** | Principle 3 and SPEC-ANSWER-15 hold it already |
| Say what is unknown and whether more work could change the result | **Agree, half there** | `missing_could_change` speaks of the *list*. It cannot say that the *decision* is certain although the list is not ([VQ-349](../open-questions.md)) |
| The sources cover pieces; the contribution is a contract at the level of the index | **In part** | The sources named are the near ones in language-model work. The nearest are in database theory and are not named |
| Candidate 2, layers by use | **To the backlog** | [The track's page](../research-track/README.md#backlog-from-pull-request-36) |
| Candidate 3, reuse of work | **To the backlog** | The same |
| Candidate 4, time and conflict | **To the backlog** | The same. VQ-345 and VQ-346 ask most of it |
| One smallest experiment first; adopt prior art where it solves the matter | **Agree** | HYP-5 takes the published rule as a baseline |

### Comment 2: the sketch

| Statement | Answer | Why |
| --- | --- | --- |
| There is no guarantee that an open world holds all truth; a proof is relative to a scope, a view and assumptions | **Agree** | SPEC-ANSWER-12 says it of the map: who does not know every part must say so |
| Two worlds that agree on what was read cannot be told apart | **Agree** | It is why an unknown part may never count as empty |
| The host proposes obligations and may not widen the scope | **Agree** | Rights come before ranking (principle 5) |
| A synopsis may order work without proving a negative | **Agree** | [Routing](../distributed-search.md#11-routing-whom-not-to-ask) keeps "cannot match" and "unlikely to be good" apart |
| Choose by expected fall of loss for each unit of cost | **In part** | Needs probabilities nobody has. The count of new facts is a stand-in, and can mislead without limit ([section 4](#4-the-proof-challenged)) |
| Five typed stops | **Four agree, one not** | *Proved*, *conflict*, *no witness in a sealed scope* and *incomplete* can be decided without a model. *Estimated sufficient* belongs to the host |
| Greedy is not optimal; claim a guarantee only after proving its assumptions | **Agree** | For "X and Y of one entity" the known guarantee says little: its factor grows with the number of entities *(source, whole: Deshpande and others)* |
| The five small fixtures | **Not run again** | Comment 3 replaces them with a larger test. The last one, greedy 9 against 6, is right by arithmetic: masks 19 and 44 together make 63 |
| Bounded rationality as a foundation | **In part** | Names the idea and gives no rule. The page exists; it was not read |

### Comment 3: the proof and the experiment

| Statement | Answer | Why |
| --- | --- | --- |
| absent < supported < conflict, and D only rises | **Agree** | Tried over all 384 pairs of a set and one more fact: no fall *(run)* |
| Equal ends make the decision certain | **Agree** | Proved again in [section 4](#4-the-proof-challenged) |
| Equal ends are also *necessary* in the toy | **Agree, for the toy only** | It needs facts that can come alone. With one exclusion between facts (X of A and X of B never both), 44 of 648 states are decided and not certified *(run)*; by the tester's run other pairs give 10 to 141 |
| For goals that are not monotone, equal ends do not work | **Agree, and more can be said** | "X and Y without C" has a working rule; "exactly one of two" has not |
| A missing block stays in U as the whole universe | **Agree** | The safe reading |
| A lying bound breaks the proof, and not every lie can be seen | **Agree** | Which answer breaks can be said more exactly |
| Refuse the whole answer when one bound is seen to be false | **In part** | Too much for a conflict already in hand, right for `absent` ([VQ-351](../open-questions.md)) |
| The counts of part 3 | **Reproduced** | [Section 3](#3-the-experiment-run-again) |
| "13 named cases" | **True with a difference** | 12 stand in the table; the thirteenth is the one that misleads the greedy order. "Exactly one" and the lying bound are two further controls |
| 18.4 % less cost for greedy | **True, of 5,751 chosen workloads** | Only those both orders finished. It is not a saving over all 10,000 |
| Compare with a plain index intersection, and stop if it wins | **Agree** | It wins inside one index, by reasoning and by our own timings ([section 5](#5-the-first-exact-goal)) |
| Do not start with embeddings or a new format | **Agree** | HYP-5 needs neither |

## 3. The experiment, run again

**As written.** The comment's block was saved unchanged and run with the JavaScript that macOS carries (`osascript -l JavaScript`). It ended without an error.

**Anew.** A Python program was written from the comment's words. A fact is a pair of an entity and a name, not a bit. The decision and the oracle are its own, and so are the walks over intervals and completions. **One thing had to follow the code and not the words:** the generator, its seed and the order of its draws. Without them the 10,000 workloads would be others.

| Count | Comment | As written | Anew |
| --- | ---: | ---: | ---: |
| Intervals / completions | 729 / 4,096 | same | same |
| Certified / not certified | 315 / 414 | same | same |
| Named cases met | 13 | 13 | 13 |
| Loose, missing bounds / unreadable blocks | 37,414, 5,716 / 4,623 | same | same |
| Certified answers checked / wrong / over budget | 12,197 / 0 / 0 | same | same |
| Certified by fixed order / greedy | 5,921 / 6,276 | same | same |
| Both certified; their cost | 5,751; 40,310 and 32,907 | same | same |
| Greedy cheaper / fixed cheaper / equal | 1,934 / 696 / 3,121 | same | same |
| All runs' cost | 64,090 and 54,712 | same | same |
| Lying bound: said / true | absent / supported | same | same |

**No count differs.**

### Beyond it

All *(run)*, on the comment's shape of data unless said. Every certified answer in every run was compared with the full truth; none was wrong. To keep the comparison fair, the second table has no budget and every block can be read, so that every order finishes.

**Is 18.4 % luck?** No. Over 20 other seeds it lay between 18.3 and 20.2 %, on average 19.0 %.

**Where does it come from?** The comment's own workloads, 5,655 of them that all six orders finish; cost as a share of the fixed order:

| Order | Cost |
| --- | ---: |
| By number, but skip a block whose bound holds nothing new (**duplicates alone**) | 98.6 % |
| By number, but skip a read that could not change the decision | 98.2 % |
| **Cheapest first,** with that skip | 85.0 % |
| The comment's greedy | 81.2 % |
| Greedy that counts only facts still useful | 80.7 % |

So duplicates give about 1.4 points, price about 13, and the count of new facts about 4.

**How far does it carry?** Cost as a share of the fixed order. "Floor" is someone who knows every content beforehand and buys only a proof.

| Data | Cheapest first | Greedy | Floor |
| --- | ---: | ---: | ---: |
| As the comment, no budget | 84.4 | 79.1 | 60.4 |
| No block has a bound | 87.6 | 87.6 | 67.0 |
| Every bound exact | 56.6 | 53.6 | 46.3 |
| Every block costs the same | 96.8 | 82.5 | 63.6 |
| **A block costs more the more it holds** | 104.3 | **97.5** | 70.1 |
| No fact in two blocks | 91.3 | 85.5 | 70.1 |
| **No fact twice, bounds exact** | **50.8** | 55.4 | 48.4 |
| Eight entities, 8 to 12 blocks | 49.5 | 47.2 | 31.3 |
| Eight entities, 30 blocks, rare facts, narrow bounds | 54.9 | 43.8 | not worked out |
| **The same, bounds exact** | **25.3** | 27.5 | not worked out |

Three lessons:

1. The gain grows with the number of blocks and entities. The toy is too small to show it.
2. **It nearly vanishes when a block costs what it holds.** A longer list does cost more to read. In that row greedy was better in 28 % of the workloads and worse in 27 %.
3. With exact bounds, "cheapest first, and only what can matter" is as good or better. Counting new facts is not the point; what can still change the decision is.

*After the test:* two rows hang on choices the table does not name. "Costs more the more it holds" is one unit and four for each fact truly held; with one unit for each fact the tester's greedy saved nothing (100.5). "No fact in two blocks" hangs on how the facts are dealt out: the tester's own dealing gave greedy 92.3 and 69.1 where this table has 85.5 and 55.4. The three lessons held in the tester's runs too.

**By budget:** at 8 units fixed order certified 48.9 %, cheapest first 54.2 % and greedy 58.3 %. At 30 units all three certified 85.8 %. What is left there is blocks that cannot be read.

## 4. The proof, challenged

### In our words

Let F be the facts in the asked scope. L is what was read and checked. Each block not read has a set B that holds at least every fact it could add. U is L with all those sets. So L ⊆ F ⊆ U.

Let D be a goal with ordered outcomes, such that one more fact never lowers it. Then D(L) ≤ D(F) ≤ D(U). If the two outer ones are equal, D(F) is the same. The order of reading does not enter.

**That is the whole proof, and it stands.** Everything else is in its three conditions: L is true, every B is wide enough, and all three speak of the same F.

### Where we looked for the hole

| Attack | Result |
| --- | --- |
| **Is D monotone?** | Yes: 0 falls in 384 pairs |
| **Are equal ends necessary?** | In the toy yes, since any subset of the unread facts can be true. Not when facts depend on each other: with one exclusion (X of A and X of B never both) 44 of 648 states are certain and not recognised. The rule then waits too long. It is never wrong |
| **Bounds that are false now and then** | One true fact dropped from a bound with chance 1 in 100 for each block: 6 wrong answers in 10,000 workloads, 3 `supported` and 3 `absent`. With 1 in 10: 52, of them 12 and 40. **`conflict` was never wrong.** The top outcome rests on L alone |
| **What does a seen lie prove?** | That one bound is false. The others from the same maker are now in doubt. Refusing all is right for `absent` and `supported`, which lean on bounds; it is too much for a conflict already read |
| **A goal that falls when a fact comes** | See below |
| **Ties and the first k** | A block whose bound *equals* the k-th score may still hold an item that wins by its key. Only a bound strictly below may be left unread. SPEC-ANSWER-15 says "strictly" already |
| **A view that changes** | Version 1 of the data: absent. Version 2: absent. Block 0 of version 1 with block 1 of version 2: "supported", which was never true. So L and every B must name one generation |
| **Greedy misled** | One useful block of cost 3 and n empty blocks without a bound, each of cost 5: fixed order 3, greedy 8, 53 and 503 for n = 1, 10 and 100. **There is no limit to how much worse it can be** |
| **Facts that belong together** | A list of words says that a part holds "leak" and holds "valve". It does not say *in one passage*. The bound stays true and says less. Most "possible" answers would be of this kind |
| **Is a bound worth having?** | With exact two-sided bounds all 10,000 workloads were decided before any read; with the comment's upper bounds, 487. **If the summary is an index, the reading is only for the quotation** |

### Goals that are not monotone

"X and Y, but not C" falls when C comes. Equal ends then say something false in 129 of 729 states. But each fact pushes one way only: X and Y up, C down. So take for the least world what is surely there of X and Y **with every C that may be there**, and the reverse for the greatest. That rule was right in all 729 states and certified every one of the 414 that are decided *(run)*. The idea is published: approximate set difference by Smith and Liu, 1989.

"Exactly one of two" has facts that push both ways. There no choice of two ends works: 81 of 405 certificates were false. Such a goal needs a check of its own, or it is not offered. For this one it is enough to see whether both facts are known: right in 729 of 729 states *(the tester's run)*.

### Rights

This is the part the proof does not reach at all. A bound made over all documents of a part is true. But if it shows itself in the answer, it speaks of documents the asker may not see. "Part 3 may still hold it" can mean that a hidden file there holds the word. So can a part that was asked instead of skipped, and the time it took.

SPEC-RIGHTS-04 asks that the answer be the same byte for byte whether hidden documents are there or not. The specification lets a card tell only what the asker's labels show ([part 9](../spec/09-rights-ownership-freshness.md)). The design's card has *one* filter of words for the whole part ([an instance among others](../design/instance-among-others.md)). **The two do not fit yet** ([VQ-350](../open-questions.md)).

### Proved, estimated, not reached

| Proved | Estimated | Not reached |
| --- | --- | --- |
| The decision is certain when the ends agree, for a goal that only rises, true bounds and one view | What order is cheaper | That the bounds are true |
| The same with ends by sign, where each fact pushes one way | How often it stops early | That the words mean what the asker thinks |
| `conflict` needs no bound | What a read costs | That the scope is the right one, or the world complete |
| For a maximum over parts: which reads no proof can avoid | | What a stop reveals |

## 5. The first exact goal

**The two on offer** *(comment)*: constraints on one variant in commerce, or evidence in documents of a scope.

**Not commerce, not yet.** Records and values are not built (steps D1 and D2). Once they are, one row for each variant keeps its values together, and a filter reads columns at a guess of 1 to 3 ns a row *(repo, a guess)*. No read there is dear. Relations between records are undecided (VQ-346).

**Documents, over several parts.** In this engine:

| Word of the comments | What it would be |
| --- | --- |
| Entity | A passage for "all these words", and its file for the warning word |
| Fact | "This passage holds this word" |
| Block | A part: one index of a set, or one instance. Inside a part, a word's list |
| Sound bound | The part's dictionary, exact both ways. For a part elsewhere its card: a filter of the words held, 1 % false alarms, no false "no" while it is as new as the part |
| Universe, when there is no bound | "Could hold all of it" |

### What the plain way costs inside one index

A word that is not in the dictionary is proof that no passage holds it. A word that is there is proof that one does. The lists are then intersected, the shortest first. `find` takes **6 to 10 µs** for words that are never together or for a phrase up to 10,000 files (a phrase takes 302 µs at 100,000 files and 588 µs on the heavy corpus), and about 200 µs at 1,000 files for words in over a tenth of them *(repo, [measured baseline](../../measured-baseline.md) and its runs, on a Mac that was not quiet)*. Nothing is left to save. A certificate machine on top would cost more than the question.

Reading the *text* is dearer: `scan` took 3.5 ms for the phrase and 10.8 ms for the words never together, on the same 1,000 files. It reads text because it finds patterns that no word list holds. It has a budget and says when it stopped ([decision 0006](../../decisions/0006-pattern-search.md)). A filter by words before it was left out there on purpose; that stays as it is.

### Where a read is dear

A part on another device. A part that is away, late or refuses. A file on the waiting list, whose words nobody has yet. In all three the *bound* is at hand, or known to be missing, while the *content* is not.

### The surprise: the problem becomes a maximum

Every document lies whole in one partition (SPEC-DATA-03). So no witness is put together from two parts. The decision for the whole is the **highest** decision of any part. Three things follow.

1. **The stop is one comparison:** the best outcome read, against the best outcome any unread part could still have.
2. **The necessary reads are known.** A part that could have beaten the final answer must be read by *every* proof. Beyond those, one witness is enough. We compared this with every subset of reads over 20,000 small invented worlds: no difference *(run)*.
3. **The best order is simple:** highest possible outcome first, then the cheapest. It reads no part that could not have reached the answer. Only the search for the one witness can waste anything.

So the count of new facts is the wrong measure here. This is the published treatment of a maximum with bounds (TRAPP, 2000) and of necessary probes for a top-k (Chang and Hwang, 2002, an abstract to us). It is a much smaller machine than the comments sketch. **It should be the baseline and not our invention.**

The large problem comes back only where one entity is spread over parts: a relation between two files, or a warning kept in another file. That waits for VQ-346.

## 6. What is published already

Everything is in [the fourth file of sources](../research-track/sources-4-stopping-and-sufficiency.md), with how much of each was read.

### Candidate 1, piece by piece

| Piece | Who has it | Read |
| --- | --- | --- |
| Least and greatest answer; **equal means "answer is complete", said to the user;** with negation | Nash and Ludäscher, EDBT 2004 | Whole |
| Certain and possible part, improving with each segment read; when data is unavailable or time is out; the possible part from metadata | Smith and Liu 1989; Vrbsky and Liu 1993 | Whole |
| Guaranteed bounds kept near, dear exact values far, **buy the cheapest reads until the answer is tight enough**; the rule for a maximum | Olston and Widom, VLDB 2000 | Part |
| Stop at a certificate; pay for each fact; greedy by gain for each unit of cost, with its guarantee and its limits | Deshpande, Hellerstein, Kletenik, 2013 | Whole |
| Which access can still matter | Benedikt, Gottlob, Senellart, PODS 2011 | Part |
| Certain answers come from plain evaluation exactly when a question is monotone | Gheerbrant, Libkin, Sirangelo, TODS 2014 | Abstract |
| Block summaries that prove "none here" and "all here" | Moerkotte, VLDB 1998; Snowflake, 2025 | Abstract; part |
| Stop a ranked list by a bound | Fagin, Lotem, Naor, PODS 2001 | Abstract |
| A proof handed to the user that a list from an index is right | Pang and Mouratidis, PVLDB 2008 | Abstract |
| Stop a language model's search when every claim it needs is covered | HALT, 2026, a preprint; judged by a small model, no proof | Part |

**Does one work hold the exact combination?** Not that we found in what we read. Nash and Ludäscher have the certificate and no price. Olston and Widom have bounds, prices and the best choice, over numbers. Put together they leave: the binding to a version and to rights, and word lists as the bound. **Word lists as the bound are published too** *(found by the tester)*: search engines spread over several sites keep, for each word, the best score another site could give, and send a question on only if a document there could still enter the list. Junqueira, Leroy and Morel, [Reactive Index Replication for Distributed Search Engines](https://static.aminer.org/pdf/20170130/pdfs/sigir/7gzc4dtlwa1fx2x60uwg3e5crjvusqi8.pdf), SIGIR 2012 *(part, by the tester)*, say of these rules that they "can generate false positives, but no false negatives", so the list is the one a single site would give. That is a bound from a word index, a dear remote read and a stop that is proved, for a ranked list. What is left is the binding to a version and to rights. **Those are conditions of engineering and not a new method.** We propose to take the rule of Olston and Widom as the baseline and to call nothing new.

### The other three

In the [backlog](../research-track/README.md#backlog-from-pull-request-36), each with its nearest works and the page here that it touches.

### The sources the comments name

All seventeen pages exist. **One is named loosely:** arXiv 1911.03620, "adaptive stochastic cover", is *Adaptivity in Adaptive Submodularity*; it does treat that problem. And one carries a warning: version 5 of *Adaptive Submodularity* corrects a flaw in a proof, and its own bound for covering is weaker than the older versions said. So a *proof* taken from an old copy would be wrong. The logarithmic order itself was proved again later: the abstract of arXiv 1911.03620 (version 2, 2020) says that the greedy policy "achieves the asymptotically tight logarithmic approximation guarantee without resorting to stronger notions of adaptivity" *(mended after the test)*.

## 7. The orchestrator's three readings

| Reading | Verdict |
| --- | --- |
| (a) The rule is that of certain answers, and the bounds are block summaries | **Confirmed.** And more exact: it is the runtime rule of Nash and Ludäscher |
| (b) A plain intersection wins inside one index; it pays only where a read is dear | **Confirmed by reasoning and by timings we had.** Not by a run of the two side by side; that is a cell of HYP-5 |
| (c) What may last is the typed stop as a contract, half held already | **Confirmed, with a gap named.** The report speaks of parts and of the list. No field says "the decision you asked for is certain" |

How the four stops would read on the states there are:

| Stop | Today's words | What is missing |
| --- | --- | --- |
| Proved | A hit with its place, and the parts `answered` or `skipped` | Parts left unread *because the goal was met* count as `not_asked`, so as missing. `missing_could_change` then says `yes`. That is true of the list and misleading for the goal |
| Conflict | Nothing. Two questions, joined by the host | A warning word in the question ([VQ-352](../open-questions.md)) |
| No witness in a sealed scope | No hits, nothing missing, `map_complete: true`, `undisclosed: none` | Nothing. With `undisclosed: possible` it means "none that you may see" |
| Incomplete | Parts missing, and `yes` | Nothing |

## 8. For the maintainer

Nothing has to be answered for the first step of HYP-5, a count on invented data.

| # | Question | Recommendation | If left open |
| ---: | --- | --- | --- |
| 1 | [VQ-349](../open-questions.md): may a question carry a goal, and the answer say that the *goal* is certain although the list is not? | Not before HYP-5 has a result. Then one field, no new states | Hosts work it out from the report, or do not |
| 2 | [VQ-350](../open-questions.md): may a bound over hidden documents show in an answer? | No. Bounds from what the asker may see, or no bound | Skipping by cards cannot meet SPEC-RIGHTS-04 in a shared collection |
| 3 | [VQ-351](../open-questions.md): what falls when a stored bound proves false? | Everything that leaned on a bound of that part; not a witness already read | Nothing yet; no bound is used |
| 4 | [VQ-352](../open-questions.md): may a question name a warning word? | The host asks twice, first | The same |
| 5 | Whether any of this becomes a paper | Not from candidate 1 as it stands | Nothing |

## 9. What was read, what was run, what was not checked

**Read whole here:** the comments; the task; the pages of the research track named above except [HYP-2](../research-track/hyp-2-a-small-delta.md), [HYP-3](../research-track/hyp-3-vectors-by-cost.md), the benchmark protocol and the second and third files of sources, which were **not read**; [several indexes](../design/several-indexes.md). **In part:** the answer to the design brief (nearly whole), the specification's parts 4, 6 and 9, evidence, commerce, an instance among others, the store, distributed search, H0, the measured baseline, decision 0006, authorization, the registers.

**Read outside:** [sources 4](../research-track/sources-4-stopping-and-sufficiency.md) says how much of each.

**Run:** the comment's program; the new one; the wider runs; nine attacks on the proof; the goals by sign; the maximum over parts. No engine, no timing, no real data, no download of data or programs.

**Not checked:** the timings quoted from this repository were read and not taken again. No proof of a published work was checked line by line. Whether cards, dictionaries or waiting lists of a real collection look like any generator here is not known.

## 10. A fourth comment

*Written by the orchestrator, 24 December 2026.* After [S8-T14](../../tasks/S8-T14.md) was merged, the same agent reviewed it on the pull request ([kept here](2026-12-24-purpose-bounded-evidence-search-comments.md), comment 4). It accepts the corrections made to its brief, says that it ran none of the programs again, and adds three points. It asks that they be recorded in a research task, with no gate moved and nothing approved reopened. This task is that record.

| Its point | Answer | What was done |
| --- | --- | --- |
| **1. The proved stop is a question of its own,** not a wish that the engine judge meaning. A certificate for a place in a ranking, for coverage and for a decision are three things | **Agree** | It is [HYP-5](../research-track/hyp-5-a-stop-that-is-proved.md), apart from [HYP-4](../research-track/hyp-4-stop-and-go-on.md), with no new mode, no new format and nothing of VD-12 changed. The posted program was run again and challenged ([section 3](#3-the-experiment-run-again), [section 4](#4-the-proof-challenged)). The comparison with plain exact intersections is HYP-5's cell "inside one index": the plain way wins by 1 % *(run)*. Over many parts the registered question was refuted by its own marks |
| **2. A limit on all work is not kept by writing the work used into a token.** A valid token can be used twice | **Agree.** The arithmetic is right: a limit of 10, a token that says 6, two steps of 4 from that one token; each passes its own check and 14 is spent *(worked out again here)* | HYP-4's page now says what the token's count covers: one chain of steps, and no more. Whether the limit is for a chain or for the whole question, and who keeps it then, is [VQ-353](../open-questions.md). Until that is answered no page may call the limit hard |
| **3. Break-even in raw cost is not break-even for each correct, grounded answer** | **Agree.** With the comment's invented figures: 200 questions in raw cost; 11.585 against 11.111 for each correct answer however many questions come, so no break-even at all *(worked out again here)* | [The protocol](../research-track/benchmark-protocol.md#break-even) now gives both, says when the second does not exist, and counts answers that rightly say "unknown" apart |

**Its order of work** is the one this track has: the small runs that cost nothing, the ground for the evidence contract, the margin of [HYP-1](../research-track/hyp-1-bounds-for-any-plan.md) and plain exact baselines first. Nothing is added to that here.

## Weakest point

The author is a model of the same family as the orchestrator, and likely as the comments' author. The proof is four lines, so agreement on it is worth something. The reading of the field is one evening's, through one search service, in English. A person who knows database theory may name a work that joins the pieces. That would change nothing in the advice, which is to take such a work as the baseline.
