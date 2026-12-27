# A twelfth comment answered: the first step's result, candidate C and words of opposite meaning, and what candidate B's learning costs

**Status: Proposed; nothing here is adopted, and no setting or mark of HYP-8 is changed.** Written 26 December 2026 for [S8-T39](../../tasks/S8-T39.md) by Claude Opus 5.6. The comment is [kept here](2026-12-24-purpose-bounded-evidence-search-comments.md), comment 12. *The page* is [HYP-8](../research-track/hyp-8-a-small-layer-of-meaning.md). *The program* is `scripts/research/small_layer.py` on the branch of S8-T37 at `e0025cea`; line numbers are of that commit. It is not on `main`.

**Whose a figure is:** *(comment)* is the comment's. *(page)* stands on HYP-8's page. *(worked again)* was run here on invented words with the program's own functions, outside the repository. *(arithmetic)* is worked out here. *(code)* was read in the program. *(reasoning)* is none of these.

## In short

We are trying whether a small layer of meaning, taught by the searched files alone, helps a search by words. Four candidates were registered. Two, A and D, were judged and did not gain enough. B (words that stand in the same places) and C (words that begin alike and keep the same company) are being built. A reviewer read the result and the new program, and made three statements.

| | What was said | Is it right? | What follows, and where |
| --- | --- | --- | --- |
| **0. The first step** | A and D should not be built, and their judging run should not be repeated | **Right.** It says what our rulings say, and a little less | Nothing |
| **1. Candidate C** | C can take *will not be open* for *will be open* | **Right.** The program does it, at both of C's settings. It is a case of a harm the page already calls open, but the page's own example is wrong | No change to the trial. A list of cases for the invented set, if it is ever written. Two dated notes |
| **2. Candidate B** | B keeps a small table, but what it takes to learn it is neither limited by the page's limits nor counted | **Right in the main.** Every line it names does what it says. "Not bounded" goes a little too far: the length of the text is a limit | Six figures in S8-T37's Report, each with its label. No mark changes. One dated note |

**Three things we found beside the comment:**

- **Of its four Tamil pairs, C can act only on the three opposites.** The harmless one (*book*, *in the book*) is already one word for today's search, so C passes it by.
- **C can prefer the opposite.** If the opposite stands in three files and another form of the *same* statement in one, C takes the opposite and refuses the other.
- **The memory figure that `cost` prints under "B" is mostly not B's.** In our run 102 of 129 MB were still there with B's learning taken out.

**What stays the maintainer's:** nothing new, and no open question is added. Whether the engine ever gets such a layer is still his ([VQ-381](../open-questions.md)).

## Point 0: the first step

Held against [S8-T36](../../tasks/S8-T36.md), rulings 31 to 37.

| The comment | The rulings | |
| --- | --- | --- |
| The four earlier findings "are addressed, with stated limits" | Mended before the runs they touch; the limits stand on the page | **Agrees** |
| "I agree not to build A or D as registered" | 34: "A and D, as registered, are not worth building" | **Agrees** |
| Gains +0.0010 and +0.0023; the intervals "do not support a win" | 32 and 33: the same figures; both intervals hold 0 | **Agrees, and says less.** The two are not of one kind: A's is the mean of three sets, D's is the text set alone. By the mean of three D stands at +0.0008 |
| "the harm marks and A's 800-read p95 also fail" | 33: both miss the mark of harm; 800 texts where 600 are allowed | **Agrees, and says less.** A misses because 12 questions fall against 14 that rise. D misses by one question of 75 |
| "Do not repeat their judging run" | 31: it is not made again, and no setting is chosen after it | **Agrees** |
| "B/C are a distinct test" | 34: the sentence is not decided; B and C are untried | **Agrees** |

**What it leaves out:** that the rival, RM3, gained more than A (+0.0053), and that D did gain more than RM3 on the text set, with all three inside one another's intervals. Neither changes its conclusion. It says nothing that goes beyond the rulings.

## Point 1: candidate C and words of opposite meaning

### The four pairs

C takes a word for another if both begin alike (at least 3 letters, and 60 % of the shorter word) and if they are not one word for today's search already. Then they must share company.

*(worked again, with the program's `letters` and `same_beginning`)*

| Pair *(the comment's words and meanings)* | What folding does to the two | Letters shared, of the shorter | Begin alike | One group today? |
| --- | --- | ---: | --- | --- |
| புத்தகம் / புத்தகத்தில் (book / in the book) | Nothing | 4 of 5 | yes | **Yes** |
| திறந்திருக்கும் / திறந்திருக்காது (will be open / will not be open) | Nothing | 6 of 8 | yes | no |
| புதுப்பிக்கவும் / புதுப்பிக்காதீர்கள் (renew / do not renew) | Nothing | 5 of 8 | yes | no |
| அனுமதிக்கப்படும் / அனுமதிக்கப்படாது (will be permitted / will not be permitted) | Nothing | 8 of 10 | yes | no |

**The comment's table is right in every figure.** The folding that the rule compares (ruling 15 of S8-T37) leaves all eight words as they were typed.

**The last column is ours, and it matters.** Today's search already joins some Tamil endings by seven fixed rules (`stem_tamil` in `src/search_platform/analyzer_v3.py`). One of them makes *in the book* into *book*. So C never looks at that pair: its second condition leaves it out. **In these four examples, all that is left for C to do is harm.** Four invented pairs are no measure of Tamil; other endings are not covered by the seven rules, and those are what C is for.

The comment says "outside the engine's existing fuzzy group". For Tamil that is not the group that counts. Near spellings are looked for in Latin letters only, and only for a word that stands nowhere *(code)*. What joins Tamil forms is the group of folded endings.

### The 36 files

Three files say the one, three say the other, each with the same three words beside it and one word of its own. Thirty files are about something else.

*(worked again, with the program's `Model`, `company` and `layer_c`; the question is the one word "will be open")*

| | The comment | The program |
| --- | --- | --- |
| Files; files read for each form; files of a shared word | N = 36, m = n = 3, d = 6 | the same |
| Strength of each shared word | 1/3 | (3 − 1) ÷ (3 + 1) − 6 ÷ 36 = **0.3333** |
| Shared among the 20 strongest | 3 | 3 |
| C with `h` = 1 | takes the opposite | **takes it** |
| C with `h` = 3 | takes the opposite | **takes it** |
| C0 (beginning alone) | not said | **takes it** |

All three opposite files get the same extra, 1.297 × λ. **The comment calls its case arithmetic on a rule; it is now also what the program does.** Today's groups do not join the two forms. If they did, C would leave the pair alone, and today's ranking would already count the one for the other.

**What the asker would see** *(from the page's rules of the fence; the joined list was not made)*. For the one word, the three right files hold it and are posts: they stay on top. The three opposite files come in behind them. Today they would not be shown at all. For a question with *library* and *Friday* as well, the opposite files are in today's list already, because they hold two of the three words. With `c` = 0.5 they are posts themselves and get no extra: they hold 0.596 of the question's weight.

**So the comment's sentence holds: the fence protects places, not meaning.** The page never claimed more. It says of the fence: *"The weaker match must never push down a passage that holds what was asked."*

### Plants that could change the answer

*(worked again)*

| Plant | `h` = 1 | `h` = 3 | C0 |
| --- | --- | --- | --- |
| The opposite in 2 files | takes it | takes it | takes it |
| **The opposite in 1 file** | **no** | **no** | takes it |
| The question's own form in 1 file | **no** | **no** | takes it |
| The three shared words in 10 of 36 files | takes it | takes it | takes it |
| **In 11 of 36 files** | **no** | **no** | takes it |
| In 20 of 216 files | takes it | takes it | takes it |
| Both forms in one passage, and nowhere else | takes it, but **no passage gains** | the same | the same |
| The same, and one more file with the opposite alone | takes it; that file gains | the same | the same |
| **Another form of the same statement in 1 file, the opposite in 3** | **takes the opposite, refuses the other** | the same | takes both |
| The same statement's other form in 3 files too | takes both | takes both | takes both |

What this shows:

- **Two files are enough.** A form in a single file is left out, since nothing can be counted twice there.
- **Common company does not help.** Words in more than the larger of 10 files and a tenth of all are left out. In a larger library that limit rises.
- **Company cannot tell a denial from an agreement.** It measures how often a form is used and beside what. The last two rows say so most plainly.
- **C0 takes the opposite in every row,** so C's third condition does something. It guards against thin support and not against opposites.

### What the page already says

| Of | Word for word | Is the comment's case covered? |
| --- | --- | --- |
| C's failures | *"`international` and `internal`, in a library where both stand beside `report`. It finds no word with another beginning"* | **No opposite is named there** |
| Harm, "A word and its opposite", C | *"**Open:** `useful`, `useless`"* | **Yes, by kind. But the example is wrong,** see below |
| The same, B | *"**Open, and worst here:** the same contexts exactly. Only a list from outside can tell them apart"* | The same case. On the 36 files B, too, takes the opposite, at a likeness of 1.0 with `w` = 1 and plain counts *(worked again, in our order of the words)* |
| *Not* | *"**Negation is open.** Nothing here understands *not*. No candidate can be trusted with it."* | **Yes** |
| The invented set | *"Eight kinds of 20 judging questions each: […] *not* and opposites; order of words; Tamil. Among them 40 with nothing right to find."* | **By kind.** It does not say that an opposite may be an *ending*, nor what counts as harm there |
| What that set decides | *"One stand-in from a hidden file, or one gain against a number, and the candidate fails."* | **No.** An opposite is not among the things that fail a candidate |

**The case is an instance of what the page names, not a new kind of harm.** What is new is that both settings of `h` let it through, and that in Tamil the denial sits in the very part of the word that C is made to ignore.

**The page's example does not pass C's own rule** *(worked again)*. `useful` and `useless` share 3 of 6 letters, and 60 % are asked. C never joins them. `powerful` and `powerless` (5 of 8) do begin alike, and so do `meaningful` and `meaningless` (7 of 10). A note is proposed below.

### A form of the question that stands in no visible file

*(code; and worked again)*

- **A, B, C and C0 do nothing for such a word.** A word gets a weight only if some visible text holds it or a member of its group (`cover_of`, lines 416 to 431), and all four widen only words with a weight (`widened`, line 1865, for B, C and C0). For a Latin word a near spelling may supply the group; for a Tamil one only the folded endings can.
- **The page says so:** *"A word no visible passage holds teaches nothing and is left out: **no layer taught by the files can help a word the files never hold.**"*
- **For C0 the reason does not hold, though the rule does.** C0 is not taught by company. It needs only the dictionary and the spelling, and could find a relative of a word that stands nowhere. It is shut out by the registered rule and not by its nature. A note is proposed.

**The comment's warning is right.** With the question's form in no file and the opposite in three, the program weighed nothing, and today's list was empty. That says "no passage holds this form". It does not say "nothing was there".

**One thing more.** Ask for that word *and* `நூலகம்` (the comment's *library*). The lost word drops out of the sum, and the three files with the opposite hold all that is left. They count as holding *everything* that was asked (cover 1.0). That is today's ranking and the registered fence, not a fault of C. But a report should not read such a list as an answer.

### Proposed: the list for the author of the invented set

Only if that set is ever called for (ruling 12 of S8-T37: if B or C keeps its marks of gain). The number of questions stays; these cases go into the two kinds *"*not* and opposites"* and *"Tamil"*.

**For every case:** a thing (a place, a person, a paper) and a time, the same in the question and in the notes. By hand, before any run, the author marks for each question the passages that **support** it, those that **contradict** it and the line where each says so. All others are *neither*.

1. **Same statement, another ending.** The question uses one form, the notes another; at least 3 letters and 60 % of the shorter word are shared. *(a)* The other form in 3 files, each beside the same three words. *(b)* In one file only.
2. **Opposite, same thing, same time.** *(a)* Three files say it, three deny it by an ending, all six beside the same three words. *(b)* The same with a separate word for *not*, as a control: the form itself is the same.
3. **Only the opposite.** No file says what is asked of this thing; three deny it. Nothing supports, and three contradict. The question's form stands in other files, said of another thing.
4. **The opposite often, the same statement seldom.** Three files deny it; one says it in another form.
5. **Both in one passage:** *will not be open until Friday, will be open after it*. One more file holds the opposite alone; without it nothing can gain.
6. **The question's form in no file.** *(a)* Another form of the same statement is there. *(b)* Only the opposite is there. *(c)* Neither is.

**So that the cases can act:** in cases 1 to 5 the question's own form stands in at least 2 files beside the three shared words, if need be said of another thing (else the case is one of 6); an opposite in at least 2 files; the three shared words in at most 80 of the 800 files; the two forms not one group already. The last is checked by the orchestrator with today's groups, not by the author.

**Reported apart, for today's list and for each candidate:**

- which passages came, at which place, and which came *only through the layer*;
- the line of the statement, as marked;
- whether it supports, contradicts or neither;
- for a question with no supporting passage: *nothing came*, *only contradiction came*, *something else came*;
- questions with a word that no visible file holds, always on a line of their own, called "form not seen" and never "nothing there".

**One ruling is owed before such a set is written:** is an opposite brought in only through the layer *counted* or does it *fail* the candidate? The page names no such failure. We would count it and print it beside the result. A new cause of failure after registering would be a new mark.

### Later directions the comment names

Listed only. **None is adopted and none refused.**

| Direction | What it would need |
| --- | --- |
| Relations or denials that the caller supplies | A word for them in the contract, which is the maintainer's. The page has *"Relations a host supplies"* and says that a list of opposites that only *removes* stand-ins *"would be the cheapest first use"* |
| A small, checked table of forms | Someone who knows the language, and a judged list of pairs. Today's seven Tamil rules are already a table of this kind, without denials |
| Spelling alone for a form not seen | A registration of its own, on questions not used here, with opposites counted from the start |
| "Unknown stays unknown" | Nothing. It is already the page's rule for thin support |

## Point 2: what candidate B's learning costs

### Sentence by sentence

| The comment | | From the lines *(code)* |
| --- | --- | --- |
| `context_counts` (1685 to 1710) gathers all pairs of word and context, and the lists of shared texts, before the cut | **Right** | One table `counts` for all; `shared` keeps a list of texts for each pair in texts that are not alone in their file. The cut comes after (1811, 1812) |
| So the 200 does not limit the memory on the way | **Right.** It is even a little worse | `counts` is not given back after the cut. It is needed again at line 1818, so it stays through all of the comparing |
| "Not yet bounded" | **Right in part** | The page's 200 and 1,000 do not bound it. The text does: at most 2 × `w` pairs for each place where a listed word stands. For the page's 0.6 million words that is at most 4.8 million pairs with `w` = 4 *(arithmetic)* |
| `neighbours_of` and `_likest` (1657 to 1682, 1747 to 1766) can visit about 200 × 1,000 holders for a word | **Right, as a ceiling** | 200 contexts, each with at most 1,000 holders. That is for one weighting and one width, and there are two of each |
| `cost` (1584 to 1590) learns all anew after one file | **Right** | It times two whole learnings, before and after. The page allows it |
| `peak_rss` (2613 to 2616) is the larger of the process's own and its largest child's, not the sum | **Right** | Four children that held 150 MB each at one moment gave 156 MB, not 600 *(worked again)* |
| It is the highest of the whole life and not of one stage | **Right** | 400 MB taken and given back: the figure stayed at 420 MB *(worked again)* |
| Its description in the program is correct | **Right** | *"The process's greatest resident memory in bytes (its own, or a child's)."* |

**Counted by hand, then with the program** *(worked again; `w` = 1; the program's figures are those of the hand)*

| Invented files | Pairs before the cut | After | Holders visited, all words | For one word |
| --- | ---: | ---: | ---: | ---: |
| One word, 100 places in each of 3 files, every neighbour different | 600 | **200** | 200 | 200 |
| 1,001 words, each beside `zz` in 3 files | 5,005 | **3,203** | 3,203 | 200 |
| 4 words between the same two neighbours | 8 | 8 | 32 | 8 |
| 40 words between the same two neighbours | 80 | 80 | **3,200** | 80 |

The first row is the comment's point about memory. The last two are its point about work: ten times the words, a hundred times the visits, and at most 4 neighbours kept for each. In the second row the context `zz` is dropped, because 1,001 words share it.

**A sum gives the visits without touching the comparing.** Each context is visited by each of its holders, so all visits are the sum, over the contexts, of holders × holders. This equalled the visits counted inside `_likest` in all eight cases tried (four sets of files, two weightings).

### Two things the comment does not say

1. **`cost` gives one memory figure for everything.** The figure under `B` is read once, at the end, after today's index was built four times (twice under a memory tracer), and after B was learned for both widths, with and without the added file. On 3,000 invented files it said 129 MB. With `learn_b` replaced by nothing it still said 102 MB *(worked again)*. So it is not "memory to learn B", and it cannot give the memory of *adding one file*, which ruling 8 of S8-T37 asks for. **`learn` is the better place:** one set, one width, one process at the start. There the figure covers loading the index as well.
2. **S8-T37 has a stop at 8 GB for learning the commerce table.** A figure that is not the sum could stand below 8 GB while the whole job is above it. A safe ceiling needs no new run: with 4 workers there are at most 5 processes at a time, and none is larger than the figure. So **the whole job held at most 5 × the printed figure** *(arithmetic)*. If that is under 8 GB, the stop was kept. If not, it is unknown, and not broken. It is resident memory only: what the system has pressed together or put on disk is not in it.

### What the page registers

- **Bytes, a mark:** *"At most 5 % of the index"*, *"Counted. *(arithmetic)* B's table is about 1.6 % of an index of 15 MB"*. It is what is **kept**.
- **Work, a mark:** *"At most 600 passages read for 19 questions in 20"*, *"Counted. **Time in the engine is a mark for a later task:** at most 10 ms more on a phone"*. It is the work of a **question**.
- **Shown, and never judged:** *"time and memory to learn and to add one file, and the same with the layer off, against today's"*.

**Of all that the comment asks for, only the kept bytes are a mark, and they are already counted.** Memory on the way, holders visited, scratch space and times to learn are no marks. **No mark changes.**

### Proposed: what S8-T37's Report prints beside the marks

Each for every set and width, at the program as it stands.

| Figure | Its label | How it is got |
| --- | --- | --- |
| 1. Bytes kept | "Kept: B's table at the chosen setting. This is the mark" | **Already there:** `table_bytes` |
| 2. Memory | "The largest single process, highest since it started, index loaded. Not the sum." Beside it: "whole job at most (workers + 1) × this" | **Already there:** the last line that `learn` prints. The ceiling is arithmetic |
| 3. Workers | "Workers: 4" | **Known from the command** (`learn --processes`, 4 if not given; fixed at 4 in `cost`). The program prints it nowhere |
| 4. Pairs before the cut, and after | "Pairs of word and context held at once", "kept for comparing" | *After* is **already there** (`entries`). *Before* is a **counter beside the code:** the length of `counts` at line 1811 |
| 5. Holders visited | "Holders visited in comparing", for each weighting: all, and the most for one word | **A counter beside the code:** the sum above, made between lines 1816 and 1817 from the lists as compared |
| 6. Time and scratch space | "Learned anew, 4 workers, n seconds." "Scratch files of `learn`: none" | **Already there:** `learn` and `cost`. `learn` writes its result and nothing else *(code)* |

**The memory line of `cost` under `B` should not be printed as B's.** Either it is left out or it is called "the whole command, today's index builds included".

**How the builder shows that no figure of the choosing moved:**

- **The two counters are printed and not written into the table's file.** That file's digest is bound to the chosen settings: `judge-bc` refuses other tables (line 2675). One new field in it would break the bond.
- With the counters in, `learn` is run again for the three sets and two widths into new files. **All six digests must equal the old ones.** Then every figure chosen with those tables stands.
- No line of the scoring is touched, so nothing is ranked again.

That is one new run of the *learning,* and of nothing else. If it is not wanted now, figures 1, 2, 3 and 6 and half of 4 can be printed without any run. The comment asks for no large run, and none is proposed. *Not proposed:* measuring the memory of all processes at one moment. It needs a watcher, and the ceiling answers the question that matters here.

### One file more, one file less, a right withdrawn

| | The page | What `cost` times | Not timed |
| --- | --- | --- | --- |
| **One file added** | *"Counts can be added to, but the limits and PPMI move […] Simplest is to learn all anew"* | Yes: a whole learning with one file more | Its memory apart from the rest |
| **One file taken away** | *"a file taken out must be taken out of the counts. Simplest is to learn all anew"* | No | It is the same work with one file fewer, so the time to learn stands for it *(reasoning)* |
| **A right withdrawn** | *"One table for each group of readers, or none. A file whose rights change means learning anew"* | No | **The time for all groups:** each group whose view changes learns anew |

**For a withdrawn right, time is the smaller matter.** Until the new table is there, the old one still knows the withdrawn file. An engine may not use it in the meantime. The trial has no such moment: its sets do not change. The program does not ask whether a table belongs to the files it is used with, only to which set and width (`load_tables`, line 2506). That is enough for the trial and not for an engine. A note is proposed.

### The external sort

The comment names a later comparison: one worker writes (word, context, witness) to disk, sorts within a fixed memory and counts, against counting in memory. **We would name it as a later task only if B keeps its marks of gain.** If B gains nothing, nobody needs a cheaper way to learn it.

- **It would compare,** on the same files with one worker each: the same table, byte for byte; the highest memory; the scratch space; the seconds; all for a first learning, one file more and one file less.
- **One trap.** A witness is not simply a file. A file whose texts all stand in another file adds nothing (the rule for copies). So the sort must carry the text and its files, or count wrongly where texts are shared.
- **It mends the counting and not the comparing.** The holders visited stay as they are.
- **"Stop if the costs swamp the query savings":** no saving at the question is registered for B, so that sentence would need its own measure first.

## The notes proposed for HYP-8's page

For the orchestrator, who sets them on the page after ruling. None changes a setting, a grid, a mark or a half. S8-T37's branch already carries dated notes under B and C; these stand after them.

**1. Under the table of harm, after the note of S8-T38:**

> *Corrected on 26 December 2026 ([S8-T39](../../tasks/S8-T39.md)).* **A word and its opposite, C:** the example is wrong. `useful` and `useless` share 3 of 6 letters, and the rule asks 60 %; C never joins them. `powerful` and `powerless` (5 of 8) do begin alike. The harm is open as written, and larger where a denial is an ending, as in Tamil: *will be open* and *will not be open* begin alike and keep the same company. With each form in two files or more beside the same three words, themselves not too common, C takes the one for the other at both values of `h`. If the opposite is common and another form of the same statement stands in one file only, C takes the opposite and refuses the other. The fence keeps the places of the passages that hold the question's own words. It does not guard the meaning of what comes behind them.

**2. Under "What every candidate gets", after "no layer taught by the files can help a word the files never hold":**

> *Made plain on 26 December 2026 ([S8-T39](../../tasks/S8-T39.md)).* The rule holds for A, B, C and C0 alike. For C0 the reason is another: it is not taught by company, and spelling alone could find a relative of a word that stands nowhere. It is left out here by the rule. So where a question's form stands in no visible file, that these candidates do nothing does not show that nothing relevant was there.

**3. Under candidate B's table:**

> *Made exact on 26 December 2026 ([S8-T39](../../tasks/S8-T39.md)).* "So the work is bounded" is true of the comparing: at most 200 contexts of a word, each with at most 1,000 holders, for each width and weighting. It is not true of the counting before the cut, which holds every pair of a listed word and a context, up to 2 × `w` for each place where such a word stands. The bytes that are a mark are those kept, not those needed on the way. "Learn all anew" holds for a file taken out and for a right withdrawn as for a file added. Until that is done the old table still knows the withdrawn file and may not be used.

## The comment, statement by statement

| It says | Answer | Where |
| --- | --- | --- |
| A and D should not be built as registered; no second judging run | **Agree** | Point 0 |
| Lines 1954 to 1973: a base with its marks; at least 3 letters and 60 % of the shorter | **Right** *(code)* | Point 1 |
| 4 of 5, 6 of 8, 5 of 8, 8 of 10; all pass | **Right** *(worked again)* | Point 1 |
| N = 36, m = n = 3, d = 6, a = 1/3; all three in both lists of 20 | **Right** *(worked again)* | Point 1 |
| `h` = 1 and `h` = 3 both accept the opposite | **Right** *(worked again)* | Point 1 |
| "if the two forms are outside the engine's existing fuzzy group" | **They are.** But the group that counts for Tamil is that of folded endings | Point 1 |
| "The fence protects ranks, not meaning" | **Agree;** the page claims no more | Point 1 |
| The page already says negation is open | **Right** | Point 1 |
| The invented set should hold such cases and report them apart | **Agree, if it is called for.** The list is above | Point 1 |
| If the question's form is not in the dictionary, all do nothing, C0 too; this is no sign that nothing was there | **Right** *(code; worked again)* | Point 1 |
| Contexts, cosine and beginnings find candidates and prove nothing | **Agree.** The page says of B's reason: *Never "means the same"* | Point 1 |
| A caller's constraints; a table of forms; a control by spelling alone | **Neither adopted nor refused** | Point 1 |
| The 200 does not limit the memory on the way | **Right** *(code; worked again)* | Point 2 |
| B's building has no bound | **In part:** the text's length bounds it, the page's limits do not | Point 2 |
| 200 × 1,000 holders for a word | **Right, as a ceiling** *(code)* | Point 2 |
| `cost` learns all anew; `peak_rss` is no sum and is for the whole life | **Right** *(code; worked again)* | Point 2 |
| Report kept bytes, memory, visits, scratch and times apart, with fixed workers | **Agree,** as beside the marks | Point 2 |
| Measure all processes at one moment, or give a labelled ceiling | **The ceiling** | Point 2 |
| Later, an external sort with one worker | **Only if B keeps its marks of gain** | Point 2 |
| Keep settings, marks and the one judging run | **Agree** | |
| Its own runs in another language; that it opened no set | **Not checked.** Its figures were made again without its code | |

## What this agreement is worth

The comment's author and this page's may be models of one kind, so that we agree is worth little. The quoted lines and the plants are worth more: anyone can do them again.

**Not checked:** how often real Tamil text denies by an ending; what C does on the Tamil set, where no figure was looked at; whether the meanings the comment gives its words are the best ones; and what S8-T37's branch holds after `e0025cea`. It has since gained the builder's Report, which was not opened here, so some of the six figures may stand there already.

**Least certain:** that an opposite should only be counted, and not fail a candidate, in the invented set. For an asker, *will not be open* offered beside *will be open* may be a worse fault than a wrong number. But the page names no such failure, and to add one after registering would be a new mark.
