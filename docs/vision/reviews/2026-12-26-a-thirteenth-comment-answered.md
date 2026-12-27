# A thirteenth comment answered: the trial's result, what a next registration would need, denials that are right answers, and a workload for S6-T79

**Status: Proposed; nothing here is adopted, and nothing is registered.** Written 26 December 2026 for [S8-T41](../../tasks/S8-T41.md) by Claude Opus 5.6. The comment is [kept here](2026-12-24-purpose-bounded-evidence-search-comments.md), comment 13. *The page* is [HYP-8](../research-track/hyp-8-a-small-layer-of-meaning.md). S6-T79 is read from its own branch, which is not on `main`: its task file as of 26 December, and its code at `e0d14541`.

**Whose a figure is:** *(comment)* is the comment's. *(page)* stands on a page of this repository. *(worked again)* was run here on invented notices, outside the repository. *(arithmetic)* is worked out here. *(code)* was read in the source. *(reasoning)* is none of these.

## In short

We tried whether a small layer of meaning, taught by the searched files alone, helps a search by words. None of four candidates gained enough. A reviewer read that result and says four things.

| | What was said | Is it right? | What follows, and where |
| --- | --- | --- | --- |
| **0. The result** | Stop the four candidates, not the whole direction. No rerun | **Right.** Every figure is the one our rulings give | Nothing |
| **1. A next trial** | First try plain rules of language (word endings, a small table of forms), on fresh material. Only then anything about meaning | **Right in the main.** One of its four arms is a question we had already named. The others are wider, and the material does not exist here | A sketch of what would have to be fixed first. **One question for the maintainer** ([VQ-383](../open-questions.md)) |
| **2. Denials** | A notice that says *not open* is a good answer to "is it open?", and no support for "find notices that say it is open" | **Right, and it shows a gap in our own list of cases,** which never says which of the two is asked | Additions to that list, if it is ever used |
| **3. S6-T79** | The new package saves about 20 ms once and costs a little on each later call. Measure a long life of one open index | **Right, with one error:** a caller who only uses `find` *does* get the saving *(code)* | A workload for that task's tester. No mark changes |

**Three things we found beside the comment:**

- **A right word can hide the error.** In 2 of the 8 cells where a denial was taken for support, the answer's word was still right. So the error must be counted by passages and not by answers.
- **The extra cost in S6-T79 ends as soon as anyone builds the table.** And the saving is then gone too: it was only put off. The break-even holds only where nobody who sees a *part* of the index ever asks.
- **"Begins alike" cannot be a rule of the analyser as it stands.** `car` begins like `cardinal` and like `carpenter`; those two do not begin alike. The engine's groups need one key for each word.

**What stays the maintainer's:** whether there is a next trial, and with what material. A Tamil collection must be written by people who read Tamil, or downloaded. Whether the engine ever gets a layer of meaning is still his too ([VQ-381](../open-questions.md)).

## Point 0: the result of the trial

Held against [S8-T37](../../tasks/S8-T37.md), rulings 26 to 33, as merged.

| The comment | The rulings | |
| --- | --- | --- |
| "stop A/B/C/D, not the whole semantic-search direction" | 29: the four "as registered are not worth building"; "on these three sets and no more" | **Agrees** |
| B +0.0002, C −0.0007 | 27: the same | **Agrees** |
| C reads 2,594 passages at p95 against 600 | 28: the same, for 19 questions in 20 | **Agrees** |
| C0 +0.0132 overall, +0.0411 Tamil, 11 rises and 2 falls | 27 and 30: the same | **Agrees, and says less:** C0 loses on commerce (−0.0033; 4 rise, 9 fall) |
| C0 "misses harm overall" | 28: 12 fall against 16 that rise, where at most half as many may | **Agrees** |
| "a useful signal, not a winner" | 18 and 30: "a question and no result"; C0 is a rival and decides nothing | **Agrees.** "Useful" is a shade more than the rulings say |
| "the grades do not distinguish inflected opposites" | 23 and 30: the grades "were not made to see that" | **Agrees.** Neither has looked at how the grades fall on such pairs |
| "No rerun or threshold change" | 26: not made again, no setting chosen after it | **Agrees** |

**What it leaves out:** that the plain rival, RM3 as chosen, gained more than A, B or C (+0.0053). And the page's own answer: *"leave ranking by words as it is, and let a host bring a model."* **No sentence of the comment would change a figure or a mark.**

## Point 1: a next registration

### The four arms, and what stands today

| Arm | What stands today | Where |
| --- | --- | --- |
| **1. Today's analyser, ranking, near spellings** | A question's word is also searched as other words with the same *key*: the word after fixed rules (case, Latin accents, an English plural, **seven Tamil endings**), and as its `-ing` and `-ed` forms. A word that nobody holds is also tried as up to 3 near spellings, **in Latin letters only.** Tamil never gets near spellings | [Groups v1](../../fold-groups-v1.md), [v3](../../fold-groups-v3.md); [near spellings](../../fuzzy-v1.md); `stem_tamil` in `src/search_platform/analyzer_v3.py` |
| **2. A bounded folding of beginnings and endings; apart from it, for words not seen** | Endings: the seven. They take off two forms of the plural, two of "in", two of "of" and one of "to". **No verb ending and no denial is among them.** Beginnings: nothing is taken off the front of a word. Words not seen: the seven already work for them, if another form with the same key is in the files. Beyond that, nothing | The same |
| **3. A small table of forms, or typed aliases** | Nothing in the engine. A file of synonyms from the host is *designed:* at most 10,000 rules, one word on each side, one way or both, a weight, a version that is shown. Not started. It knows no type such as "form of" or "opposite" | [Commerce, words](../design/commerce.md#words); [step D6](../tasks/D6-steps-synonyms-placed.md) |
| **4. Equivalents from the caller, under a contract** | **Nothing.** At contract 2.13.0 `search_knowledge` takes `query`, `top_k`, `candidate_k`, `path_prefix`, `retrieval_mode`, `roots`, `search_field`, `per_file` and `collapse`, and refuses anything else. `find` has no such field either. A caller can only write more words into `query`, where each counts as a word of its own, or ask twice | `contracts/tools/search_knowledge.request.schema.json`, `find.request.schema.json` |

**Pull request 27** proposed a new command, `searchd expand`: first the question as typed, then up to four alternatives, from the caller or from a local file of rewrites. [The review](../../reviews/2026-12-06-pr-27-lexical-first-expansion.md) said *do not merge as it stands:* four tests red; no capability document and no approval; and nothing showed a gain. With nothing to expand, its strict first pass found the right file first for 73 typed questions where today's call finds 97, and filled all ten places on 154 of 181, so the alternatives were hardly ever asked *(page)*. The maintainer decided *not now* on 23 December 2026 ([D7](../../plans/2026-12-06-local-context-retrieval-plan.md)). It is open and unmerged. **Of the comment's "anchor or qualifier" it holds a part.** A rule for one word leaves the rest of the question as typed; and its lookup by vectors compares only rows with the caller's own key, which is meant to stand for names, numbers, dates and *not*. But an alternative that the caller sends is searched as it is: nothing checks that a name or a *not* is still in it. Its own page calls what it finds *"candidate evidence, not entailment"*. So for arm 4 it is a start and not yet the thing to compare with.

### Is this C0's question, or a wider one?

C0 joins words by a shared beginning and is taught by nothing. Ruling 30 names what it leaves open: *"a registration of its own, on questions not used here, with denials counted from the start"*, about **the analyser's groups of endings**.

| Part of the comment | C0's question? |
| --- | --- |
| Arm 1 against arm 2, for words the files hold | **Yes** |
| Arm 2 for words not seen | **Wider.** The page shuts C0 out there by its rule, though spelling alone could act (the page's note from [S8-T39](../../tasks/S8-T39.md)) |
| Arm 3 | **Wider,** but near: for word forms a table is the safer way to do the same |
| Arm 4 | **Another question:** what a caller knows, not what the analyser should fold |
| Host's vectors, only if a lack is left | **Another question** ([CAP-21](../../requirements/cap-21-host-supplied-vectors.md), not approved) |

**We agree with the order: the language's own rules first.** It also costs least. A group is made when the question is asked, so no index is written anew.

### A sketch: what a registration would have to fix before any run

*This is a sketch. It is no hypothesis page and has no number. Nothing in it is decided.*

1. **The sentence a run could refute.** *"On questions and texts in Tamil that nobody here has used, a fixed list of endings longer than today's seven raises the mean nDCG@10 by at least a margin named beforehand, gains more than C0 does, and offers no more denials as support than today's search."* The margin is named first; the page asked for 0.01. A second sentence, apart, for words not seen.
2. **What "bounded" means,** in the engine's terms:
   - a finite list with a version; each rule an ending, what replaces it, what the rest must end in, and how many letters must be left (two today); a list of words never touched;
   - the first rule that fits, once. So **each word has one key,** and groups never overlap. C0 is not of this kind (`car`, `cardinal`, `carpenter`), so it stays a rival;
   - **endings that deny are written down first,** and the test is that no rule joins a word with its denial;
   - for words not seen: at most a fixed number of words tried (3 for near spellings today), and the answer names them;
   - beginnings are left alone, or are an arm of their own.
3. **The material, and who brings it.** None is on this machine, and **each is the maintainer's.** *(a)* A Tamil collection: written and judged by people who read Tamil, or a public one with a clear licence, which is a download. No source stands on both sides of the choosing and the judging. *(b)* A second collection as a control, to see harm: commerce or English. *(c)* The size: 160 judging pairs show a change of 0.10 if one question in five changes; 0.05 with one in ten takes 314 *(page)*.
4. **Denials from the start.** Each question names its statement and its task ([point 2](#point-2-a-denial-is-not-always-a-wrong-passage)). Whether a denial offered as support *fails* an arm is settled before the run. This time it may be a mark; under HYP-8 it could not be one any more ([S8-T39](../../tasks/S8-T39.md), ruling 17).
5. **The arms on one budget:** the same number of candidates and the same bytes of text for the caller. Lines that hold the evidence are counted beside nDCG.
6. **Marks of cost,** each against today: bytes added to the index; memory an open index keeps; the first question after an open; later questions; one file changed.

**What the trial's three sets can say about it: nothing that counts.** They were used for choosing and for judging, and C0's +0.0411 is why anyone asks. A rule tried because of that figure cannot be judged by it. The Tamil set also has only 253 texts, and its grades do not mark denials. The repository's own two small Tamil slices (13 questions each) are no help: today's rules were written from one and judged on the other. All of these can show that something *broke,* and no more.

**"Do not call any of this an invention yet": agreed.** Endings taken off by rule, tables of forms and synonyms from a caller are all old.

## Point 2: a denial is not always a wrong passage

### The table, made again

*(worked again)* Invented notices about one hall and one Friday. Each has typed facts: the place, the day, *open* or *not open*, whether the asker may see it, whether a later notice replaces it. The rules, in plain words:

1. Only notices the asker may see count. A notice about another place or day, or one that has been replaced, says nothing.
2. *Whether:* both kinds stand: **conflict,** and both are shown. Only one kind: **yes** or **no.** Neither: **none found** if everything was searched, else **not known.**
3. *Find the positive:* the notices that say *open.* If there are none: **none found,** or **none so far** if not everything was searched. A denial stands beside the list, marked, and never in it.

| Task | Evidence | All searched | Not all searched | If the rest were read, could that word change? |
| --- | --- | --- | --- | --- |
| Whether | positive | yes | yes, so far | **Could,** to conflict |
| | negative | no | no, so far | **Could,** to conflict |
| | both | conflict | conflict | Never |
| | neither | none found | not known | **Could,** to anything |
| Find the positive | positive | found | found | Never. The list may grow |
| | negative | none found | none so far | **Could,** to found |
| | both | found; the denial beside it | the same | Never |
| | neither | none found | none so far | **Could,** to found |

**All 16 cells came out as written down by hand beforehand.** Two tasks, four states and two kinds of coverage make 16 cells, not 8. The comment does not say which 8 it means, nor what it expected in each. So **its "8 of 8" cannot be checked,** only made again in our own way.

**Which cells are a matter of definition:**

- *Yes* and *no* when not everything was searched. One may say "yes, so far" or hold back. Both are honest if the "so far" is said.
- "None found" is not "it is closed". To take silence for *no* is a choice that only a host can make, for a list it knows to be full.
- Whether a denial is shown beside the list in *find the positive.*
- Which of two notices replaces the other. The rules only read it; somebody must say it.

What is left is arithmetic on typed facts. Free text has no typed facts, and there lies all the difficulty.

**A plant: *not open* taken for *open*,** as a synonym without a type would do. A denial then stands as support in 8 of the 16 cells. **In 2 of the 8 the answer's word is still right** (*find the positive*, both kinds there: "found"). So whoever counts right answers alone misses those. Two more plants came out as they should: a hidden denial changed nothing in the answer, and a replaced one did not count.

### What is already written

| The comment | Our pages | |
| --- | --- | --- |
| A denial can be a valid answer | [The twelfth's list of cases](2026-12-26-a-twelfth-comment-answered.md#proposed-the-list-for-the-author-of-the-invented-set) marks what *supports* and what *contradicts*, but **never says what is asked.** It reads every opposite as unwanted | **A gap of ours** |
| An opposite is counted, in a line of its own | S8-T39, ruling 17: counted and printed; it fails no candidate of HYP-8 | **Agrees.** "Severe" would be a mark, for a later registration |
| No passage becomes proof by likeness | The [contract](../../../contracts/tools/search_knowledge.result.schema.json) calls results "ranked chunks" and says: *"Empty is not proof of absence."* It asks the one who answers to *"ground every claim in results"* and to *"say when evidence is insufficient"* | **Agrees.** A result claims a place in a file and a score, and no meaning |
| The engine need not decide what a text entails | *Finding and answering stay apart* ([the vision](../README.md), principle 9); INV-01 | **Agrees** |
| Both notices are needed in a conflict | [An earlier answer](2026-12-24-purpose-bounded-evidence-search-answered.md): a conflict rests on what was read and needs nothing about the rest | **Agrees,** and the table above says the same |
| Right silence | [The test plan](../test-plan/data.md#a-case-without-an-answer): when a *word* is missing the engine must say so. When only the *fact* is missing, *"the engine cannot know it"* | **Agrees** |
| No hidden evidence | [Rights come before ranking](../../authorization.md); an answer is the same byte for byte whether hidden documents are there or not (SPEC-RIGHTS-04, proposed) | **Agrees** |

**One consequence for reading the trial.** For a question of the kind *whether*, a way that brings in the denial has done well. So C and C0 can do harm and good by the very same act, and the sets cannot tell which it was. That speaks neither for them nor against them.

### Proposed: additions to the list of cases

For the list in the twelfth's answer, and used only if such a set is ever written. The six cases there stay.

**Every case also names:**

- **The statement:** one thing, one time, one thing said of it. *"Lantern Hall is open on Friday 12."*
- **The task:** *whether*, or *find the positive*. Cases 2 to 5 of the list are asked twice, once for each, over the same notes.

**Two labels for each passage, by hand, before any run,** with the lines and the date they rest on:

| Label | Relative to | Values |
| --- | --- | --- |
| **Relevance** | the task | Under *whether*: a passage that supports or contradicts is right. Under *find the positive*: only one that supports |
| **Bearing** | the statement, whatever the task | supports; contradicts; unknown (another thing, another time, replaced, or it does not say) |

**Five more cases:**

7. **Both, and neither replaces the other.** One notice says it, one denies it: same thing, same time. Right: both, as a conflict.
8. **One replaces the other.** The later notice says so. Right: the later alone. Once with the denial later, once with the statement later.
9. **The denial is hidden from the asker.** Right: the same answer, byte for byte, as over the same files without it.
10. **A file has not been searched,** and it holds the only notice. Right: "not known", never "there is none".
11. **A denial of another thing or another day** that shares all the other words. Right: unknown; it is no contradiction.

**The error counted on its own: a denial offered as support.** A passage labelled *contradicts* is given, by an answer, as support for the statement. It is counted by passages and by questions. It is never averaged into nDCG and never set off against a gain, and it is counted also where the answer's word is right.

**For a list without an answer another figure is printed,** and it is not called that error: how many passages labelled *contradicts* came in **only** through the way under test, and whether the list says by which other form each came. A list has no word for "support", so it cannot offer any.

**Not penalised:** a denial under *whether*; either side of a conflict; a denial under *find the positive* that is marked as one. The last is no right result either, and the place it takes in the first ten is printed.

### Who does what

| The comment asks for | Engine | Whoever judges | Host or answering model |
| --- | --- | --- | --- |
| Exact lines | **Yes, today:** path, first and last line | Checks them | Cites them |
| Dates | Not the date a notice speaks of. It knows at most a file's time | Marks them | Supplies them if they matter |
| Right answer, or silence, for the task | Says what was not searched (`pending_files`, `truncated`; [not at every door](../open-questions.md), VQ-378) and which word nobody holds | Judges | **Answers or stays silent** |
| No hidden evidence | **Yes, today** | Tests it (case 9) | Gives the asker's labels |
| Supports, contradicts, unknown | **No.** No field says it, and none should come from likeness | **Labels** | May give the roles |
| Denial offered as support | Can say by which other word it searched. Today it does, for the question as a whole and not for each result (`query_term_grouped`, `query_term_expanded`) | **Counts** | Commits it or avoids it |

**So "a correctly marked contradiction" can come only from a host or a judge.** We agree with the comment that the engine must not claim it.

## Point 3: S6-T79

### What the comment has right

S6-T79 makes package 0.14.5. Two walks are left out. The roots call no longer counts what it never wrote. And one who sees *no* passage no longer builds the statistics table, which holds how often each word stands in each group of files.

| The comment | | |
| --- | --- | --- |
| Leaving out the unused counts only where every refusal is kept is the right constraint | **Agree** | Ruling 12, which stops the change if one refusal is lost |
| 20.07 − 0.68 = 19.39 ms saved, once | **Right** | Ruling 10, on 15,000 invented files that all require a label, a Mac |
| Then 0.2 to 0.3 ms more for each later question | **Right** as rounded in ruling 13. Ruling 10's own are 0.25 (second question) and 0.20 (third) | |
| Break-even after about 65 to 97 | **Right** *(arithmetic)*: 19.39 ÷ 0.3 = 65; ÷ 0.2 = 97 | With 0.25 and 0.20: **78 to 97** |
| "a find-only caller does not get the first-question saving" | **Wrong** *(code)* | See below |
| The first `find` still walks the positions | **Right** | Ruling 19: about 32 ms, in every version |
| Lifetime total and p95 say more than the first call | **In part** | The total, yes. **But p95 hides just what changed:** in 100 calls, one of 20 ms does not show in it. So the slowest calls are needed too |
| No change of the acceptance, no claim about a device, no large run | **Agree** | |

**`find` alone.** In 0.14.4 `find` builds the same table when it is the first call that needs one (`find` in `zig/src/ops/service.zig`). In 0.14.5 it does not, for one who sees nothing. In ruling 10's order a question came first and had already paid, so the saving did not show under `find`. A caller who only finds saves the table once and pays about 0.21 ms on each repeat (0.22 against 0.01). If the table costs the same there, the break-even is about **92 finds** *(arithmetic; that first `find` was not timed at 0.14.5)*.

*Timed on 26 December 2026 by the orchestrator, after this page was written ([S8-T41](../../tasks/S8-T41.md), ruling 12).* On the index of 15,000 invented files that all require a label, a Mac: the first `find` of one who sees nothing, with no question before it, takes 52.20 ms at 0.14.4 and 33.32 ms at 0.14.5 as built; the second 0.01 and 0.25 ms; the third under 0.01 and 0.21 ms. **So 18.88 ms are saved once, and the two are even after 76 to 90 repeats.**

**Three things the break-even leaves out** *(code)*:

1. **The extra ends when a table is there.** Once any caller has made it, the one who sees nothing uses it too.
2. **Then the saving is gone as well.** If one who sees a *part* of the index asks later, he builds the table and pays for it. It was put off, not saved.
3. **The count starts again with each open.** S6-T79's file says that the host it speaks of opens its index again after every write. So the question is how many calls one who sees nothing makes *between two writes.*

**Nothing here shows a refusal lost or an answer changed.** The built change keeps every walk on an index where a later walk would refuse, before it asks who sees what.

### The workload, for the tester's brief

> **A long life of one open index.** Information only: no mark, no bound, no change of S6-T79's acceptance.
>
> **Libraries:** 0.14.4 as committed and 0.14.5 as built. One library a process, one fresh open for each reading, at least eight interleaved pairs with the order turned, alone through the quiet gate (ruling 7).
>
> **Callers:** *H* holds the label. *N* holds none. On `idx-all` N sees no passage; on `idx-two3` he sees a third.
>
> **Questions and finds:** the first 20 content questions and the first 20 single words for `find` of the timing program, always in the same order, begun again after the twentieth.
>
> | Order | Index | Calls on the one open index |
> | --- | --- | --- |
> | L1 | `idx-all` | H question, N question, in turn: 200 each |
> | L2 | `idx-all` | N question: 200, nobody else |
> | L3 | `idx-all` | N `find`: 200, nobody else, no question before |
> | L4 | `idx-all` | 100 rounds of: H question, N roots, N question, N `find`, H `find` |
> | L5 | `idx-two`, if every file there requires a label; else left out, and said | L1, but after the 100th pair one question by H that names one root only, then the other 100 pairs |
> | L6 | `idx-two3` | L4: the control. Only N's first roots call should differ |
>
> **Reported, for each order and library, as medians over the pairs:**
>
> 1. the sum of all calls after the open, and the sums for each caller and kind of call;
> 2. for N alone, the running sum after 1, 25, 50, 75, 100, 150 and 200 calls, and the first call at which 0.14.5's running sum is above 0.14.4's, or "never";
> 3. the five slowest calls, each with its place, caller and kind; and for N apart from H the middle and the 95th of 100;
> 4. one digest over all answers of an order: equal between the libraries, or stop.
>
> **What to expect** *(arithmetic from ruling 10; to be held against the run and not a mark)*: in L1 and L2 0.14.5 crosses 0.14.4 between the 78th and the 97th later question, and after 200 it is 20 to 30 ms dearer in all, while its slowest question by N falls from about 20 ms to under 1. In L3 it crosses near the 92nd repeat. In L4, where N asks and finds in every round, near the 42nd to 47th round. In L5 nothing is saved over the whole life: 0.14.5 ends 20 to 25 ms dearer, and N's extra stops at the one question of H.
>
> **Not said by it:** anything about a phone, or about how often a real host calls so.

By ruling 10's figures one reading of the longest order is well under a second *(arithmetic)*, so this is no large run.

### Reuse of a scope proved empty

**Named, and not proposed.** The comment names it only for the case that real traces show a need.

- **What it would hold:** for one open index, a short list of scopes known to see no passage. The key is the exact scope: the roots that were named, and the caller's labels, sorted, each once. A fixed number of entries.
- **When it could go stale:** not by a write, since an open index answers from the one generation it opened. Not by a right withdrawn, *if* the key is the labels that came with the request: other labels are another key. **It would go stale** if it were keyed by a caller's name, or carried over to a newer generation.
- **A smaller way may do** *(code; not tried)*. For labels, the open index already decides "sees nothing" without a list, from at most 64 sets of labels. The extra time comes after that decision: the engine still goes through all passages to count that none is visible, and through the lists of the question's words. The count is known by then to be 0. So a cache might not be needed. How the 0.2 ms divide between the two was not measured.
- **What would have to be shown first:** a host's trace with many calls by one who sees nothing on one open index; where the extra time goes; every answer the same to the byte, the warnings included; every refusal of the damaged sets kept; the bytes held.

**No trace of a real host's calls exists here.** Until one does, we agree with the comment: *leave the small code alone.*

## The comment, statement by statement

| It says | Answer | Where |
| --- | --- | --- |
| Stop A to D and not the direction; its figures; no rerun | **Agree;** every figure right | Point 0 |
| Language analysis apart from evidence of meaning | **Agree** | Point 1 |
| Four arms | **One is C0's question, three are wider** | Point 1 |
| A separate variant for words not seen | **Agree,** as a sentence of its own. The seven endings already serve such words | Point 1 |
| Pull request 27 as a comparison | **In part:** it guards names and *not* only in its lookup by vectors, and its first pass finds less than today's call | Point 1 |
| Fresh Tamil and commerce collections, sources held out, nothing tuned on HYP-8's halves | **Agree. The maintainer's** | VQ-383 |
| The table from a host, optional, with a version; no model required | **Agree;** the design for shops has it so | Point 1 |
| Relevance and evidence lines, memory, time, update, on one budget | **Agree** | Point 1 |
| An analyser against today's endings before any layer at question time; vectors only if a lack is left | **Agree with the order.** Not decided here | Point 1 |
| No invention yet | **Agree** | Point 1 |
| A denial can be a right answer; in a conflict both are needed | **Right** *(worked again)*; a gap in our list | Point 2 |
| Label relevance and bearing; never infer the second from likeness | **Agree** | Point 2 |
| Its 8 cases, 8 of 8 | **Not checked:** it does not say which 8. Ours: 16 of 16 *(worked again)* | Point 2 |
| A denial offered as support is a severe error of its own | **Agree that it is counted alone.** As a mark, only in a later registration | Point 2 |
| A marked contradiction is not penalised | **Agree.** Only a host or a judge can mark it | Point 2 |
| S6-T79: the constraint; the break-even; positions still walked | **Right** *(arithmetic)* | Point 3 |
| A caller who only finds gets no saving | **Wrong** *(code)* | Point 3 |
| A long-lived workload | **Agree;** written above | Point 3 |
| Reuse of an empty scope, if traces ask for it | **Neither adopted nor refused** | Point 3 |

## What this agreement is worth

The comment's author and this page's may be models of one kind, so that we agree is worth little. The table, the lines of code and the sums are worth more: anyone can do them again.

**Not checked:** how often Tamil text denies by an ending; whether a longer list of endings helps at all; what the first `find` of one who sees nothing costs at 0.14.5; whether `idx-two` labels every file. Pull request 27 was read in its own page and through its review, not in its code.

**Least certain:** that a fixed list of endings can come near what C0 showed on Tamil. C0 joins far more than endings, and part of its gain may be of just the kind that a careful list would leave out.
