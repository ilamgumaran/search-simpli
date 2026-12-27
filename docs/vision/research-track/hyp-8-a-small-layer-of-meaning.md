# HYP-8. A small layer of meaning

**Status: Proposed. A question for research, not a decision to build anything. Registered before any run; nothing here has been run.** Written 26 December 2026 for [S8-T35](../../tasks/S8-T35.md) by Claude Opus 5.6, from [the sources](sources-7-a-small-layer-of-meaning.md). A second view was taken in before registering: the reviewing agent's tenth comment (26 December 2026), kept in the comments page as comment 10. It is [weighed below](#the-second-view).

*Result of the first step, 26 December 2026, by the orchestrator ([S8-T36](../../tasks/S8-T36.md), rulings 31 to 37).* Candidates A and D have had their one judging run, at the settings chosen on the choosing halves. **Neither gains:** A +0.0010 over the three sets (98.75 % interval −0.0088 to +0.0109), D +0.0023 on the text set (−0.0120 to +0.0166); the chosen RM3 of this page, read with today's title part and groups, +0.0053 (−0.0055 to +0.0165). Each of the two misses a mark of harm, and A reads 800 texts where 600 are allowed. The fence held: no right passage with the question's own words lost a place on any of 646 questions. **A and D, as registered, are not worth building. The sentence is not decided:** B and C are untried. The status line above was true when written and is left as it stood.

*Result of the second step, 26 December 2026, by the orchestrator ([S8-T37](../../tasks/S8-T37.md), rulings 26 to 32).* Candidates B and C have had their one judging run, at the settings chosen on the choosing halves. **Neither gains:** B +0.0002 over the three sets (98.75 % interval 0.0000 to +0.0007), C −0.0007 (−0.0075 to +0.0051). C reads 2,594 passages where 600 are allowed, and its own rival C0 gains more. The fence held again on all 646 questions. **So no candidate keeps its marks and the best gain of the four is under 0.005 (D's +0.0023 on its own set): by [this page's own rule](#the-marks) the four candidates as registered are not worth building, and its answer stands: leave ranking by words as it is, and let a host bring a model.** The chosen RM3 gains more than A, B or C, and more than D over the three sets (+0.0008), though not on the text set, D's own (+0.0004 against +0.0023). That is said of these three sets and of nothing beyond them. **Beside it, deciding nothing:** C0, the rival that joins words by a shared beginning and is taught by nothing, gains +0.0132 (+0.0008 to +0.0283; Tamil +0.0411, commerce −0.0033) and holds when the halves are changed over, but misses the mark of harm. It cannot tell a statement from its denial where the denial is an ending, and the Tamil set's grades were not made to see that, so its figure there is read with that caution. It is a question about the analyser's groups of endings, for a registration of its own. *(Two sentences of this note were corrected the same day after the tester's second look: ruling 33.)*

All marks, grids and limits are the author's *(proposal)*. Sizes are *(arithmetic)*. Worked examples use invented numbers and files.

## The sentence a run can refute

> *On the judging questions of the three sets, each set counting the same, at least one of four small layers taught by the searched files alone, joined to today's ranking behind a fence, raises the mean nDCG@10 by at least 0.01, by more than widening from the first list does, and moves no right passage that holds the question's own words.*

**Why it might be true:** in others' collections a question's word is missing from 30 to 50 % of the right texts *(source)*, and on 1,239 papers words taught by the papers themselves gave +21.6 % *(source)*. **Why it might be false:** models taught on a million words, about a phone's library, stood at chance in a test of synonyms *(source)*; two of the three smallest old collections gained nothing sure; and the fence forbids part of the gain those old trials had.

**What it cannot say:** anything beyond these three sets; anything about a personal library, for which no judged set exists; anything about models from outside.

## The maintainer's thought

As he put it, in our words: *matching words is already a cosine between two texts, taken at the level of the text. Put a small layer of meaning on top, and see whether something new comes of it.*

**Made exact.** Give the question a row `Q` and each passage a row `D`, one number for each word.

| | Score | What it means |
| --- | --- | --- |
| Today | `Q · D` | A question's word counts where that word stands. BM25 is this product, with its own rule for length in place of the cosine's |
| With the layer | `Q · D + λ · Q · A · D` | `A` says how strongly word `t` stands in for word `q`. `λ` is below 1: a stand-in never counts like the word |

`A` is learned from the files. Candidates A, B and C are three ways to fill it. D fills the passage's row instead. **This form is old** ([the generalized vector space, the soft cosine](sources-7-a-small-layer-of-meaning.md#a-word-matching-as-a-cosine)). What may be ours is how it is held and shown.

## What every candidate gets

**A question's word** is a word with its group, as the engine has it today: its folded forms and near spellings, scored as the best member at one shared count. `d(q)` is how many passages hold it, `N` how many passages there are, `W(q)` the rarity weight of today, and `part(q, D)` today's dampened count with the length rule, so that a word's score is `W × part`. **All are counted over the passages the asker may see.** A word no visible passage holds teaches nothing and is left out: **no layer taught by the files can help a word the files never hold.**

*Made plain on 26 December 2026 by the orchestrator, after B and C were chosen and before they are judged ([S8-T39](../../tasks/S8-T39.md)).* The rule holds for A, B, C and C0 alike. For C0 the reason is another: it is not taught by company, and spelling alone could find a relative of a word that stands nowhere. It is left out here by the rule. So where a question's form stands in no visible file, that these candidates do nothing does not show that nothing relevant was there.

**Where the layer enters.** Only where a question's word is *missing* from a passage, in text and in title. The passage then gets an extra, `e(q, D)`, never more than `λ × W(q)`. A word that is there scores as today, and gets no extra.

### What is never widened

- **A word with a digit in it** (numbers, sizes, dates, codes) gets no stand-in, and a passage that lacks such a word of the question gets no extra for any other word. `charger 12` never brings `adapter 24`. *(taken from the second view)*
- **Words in quotes and words a host marks as fixed** would be the same. The judged sets mark none, so this is tested on invented cases only.
- **Negation is open.** Nothing here understands *not*. No candidate can be trusted with it.

### The fence

The weaker match must never push down a passage that holds what was asked.

1. **Cover** of a passage: the weights `W` of the question's words it holds, over the weights of all the question's words that any visible passage holds.
2. Passages with cover of at least `c` are **inside the fence**. They get no extra.
3. **Passages inside are posts that do not move.** Take today's list. The passages outside that stand between two posts are sorted among themselves by their new score, extras counted; on a tie, today's order. None passes a post, up or down.
4. A passage that today does not match at all may come in only behind the last post, sorted with those that stand there; on a tie after them, then by identifier.

**What follows, and a test shall show it:** a passage inside keeps exactly the place it has today. With `λ = 0` the list is today's.

**What the fence costs.** For a question of one word, every passage with that word is inside, so stand-ins come only after all of them. Most of Lesk's old gain came from raising texts that already matched; for passages inside, that is forbidden here. So a run without a fence is made too, to show its price. It can pass no mark.

**Values:** `c` = 1.0, 0.75, 0.5; and none, shown only.

### Each candidate in four forms

- **Joined** *(the only form that is judged)*: extras and fence, as above.
- **Alone:** passages ranked by extras only, as if no question's word stood anywhere. It says what the layer knows by itself.
- **Set apart:** today's first 8, then the 2 best passages that are outside the fence with `c` = 0.5, not among the 8, and have an extra. Marked as a second source. It costs today's places 9 and 10. *(the second view's reserved places)*
- **Joined by place:** today's first 100 and the alone list's first 100, each result worth `1 ÷ (60 + place)` for each list. No fence. It is the usual way of products.

## The candidates

### A. Words that stand beside it

*The maintainer's thought, with ties worked out when the question is asked.*

**Rule,** for a question's word `q` with `d(q) ≥ 2` that some passage lacks:

1. Read passages that hold `q`: all, or if there are more than 200, 200 of them evenly spaced in the order of their identifiers. **All counts of this candidate are of files, not passages, and passages with the same words count once:** one text planted ten times is one witness. Call the number of files read `m`; here `d` and `N` are files too.

   *Made exact on 26 December 2026 by the orchestrator, before any choosing run ([S8-T38](../../tasks/S8-T38.md)).* Two passages have the same words when they hold the same words the same number of times; their order does not count. Each count of files is made so: from each file the asker may see, take the set of its different texts that hold the word (for `n` both words, for `N` all its texts; for `m` and `n` only texts that were read). A text belongs to every file that holds it. The count is the number of different sets that do not lie wholly inside another file's. Where no two files share a text, this is the number of files. A file that only repeats passages of one other file so adds nothing, whichever identifier is lower. A file that mixes passages of several others can still move a count, up by one at most, or down. The 200 are 200 different texts, each at the place of its lowest identifier. Above 200 a copy can change which texts are read, but none counts twice.
2. For each other word `t` in them, `n(q,t)` is the number of read passages with both. Leave out: members of the question's own words; words in more than the larger of 10 and `N ÷ 10` files; words in fewer than `u` files; words with `n < 2`.
3. **Strength,** one of two measures:
   - *share:* `a = max(0, (n − 1) ÷ (m + 1) − d(t) ÷ N)`. In plain words: the share of `q`'s files that also hold `t`, shaded down, less what chance would give.
   - *cosine:* `a = (n − 1) ÷ √(m × d(t))`, at most 1. The cosine of the two words' lists of files, shaded down.
4. Keep the `L` words with the greatest `a × W(t)`; on a tie, the smaller word by its bytes.
5. `e(q, D) = λ × W(q) × min(1, S)`. `S` is either the *best* or the *sum* of `a × part(t, D)` over the kept words in `D`.

**Values:** `λ` = 0.1, 0.2, 0.3, 0.5; `L` = 3, 10, 30; `u` = 2, 3, 6; two measures; best or sum; three fences. *(432)*

| | |
| --- | --- |
| **Learned at indexing** | Nothing |
| **Stored** | 0 bytes. If reading the text of 200 passages proves too slow: each passage's words as numbers, about 200 bytes a passage, 2 MB for 10,000 |
| **A question** | Up to 200 passages read again for each missing word: about 32,000 words of text, 96,000 for three. Then `L` more word lists. The time is not measured |
| **Rich endings; no spaces** | In Tamil each form of a word is a word of its own, so pairs are thinner. Where the analyser cuts text into overlapping pieces, the strongest neighbours are pieces of the same word: **not worked out here,** and such text is out of this trial |
| **1,700 files** | Works from two passages on, and there it is mostly chance. That is why 1 is taken off `n` |
| **One file added** | Nothing to learn again. The next question sees it |
| **Same files, same answer** | Yes, for the same visible files |
| **What the answer can say** | *"`car` is not here. `wheels` and `engine` are. Of the 9 passages with `car`, 6 hold `wheels` too:"* and the first three of them by name. Each is a passage the asker may open |
| **How it fails** | Two meanings: `bank` brings river words to a question about money. Rare words: chance. One subject: everything stands beside everything, strengths fall to nothing. Opposites stand together |

*Added on 26 December 2026 by the orchestrator, before any choosing run ([S8-T38](../../tasks/S8-T38.md)).* For "Stored: 0 bytes": an engine must also know which passages have the same words. That takes a mark for each passage (8 bytes: 80 KB for 10,000, arithmetic) or reading far more than 200 texts. The trial works it out when it loads the files, and prints that work apart.

**Example** *(arithmetic).* 4,000 files of one passage. `car` in 9, weight 6.04. `insurance` in 30, weight 4.88. With *share*: `wheels` in 6 of the 9 and in 40 of all: `5/10 − 0.01 = 0.49`. `engine`, 4 and 25: `0.29`. `today`, 3 and 390: `0.10`. A passage with `insurance`, `wheels` and `engine` but no `car`, parts of 1, λ = 0.3, *sum*: `4.88 + 0.3 × 6.04 × 0.78 = 6.30`. It passes one that says only `insurance` (4.88). It cannot pass one with both words, which is a post for every `c`. With `c` = 0.5 a passage with only `car` has a cover of 0.55 and is a post too: it keeps its place at 6.04, though 6.30 is more.

**A question for `car` alone** can so reach a passage about an `automobile`, by its wheels and engine, without anyone having said that the two are the same. That is the hope of this candidate.

**Nearest published:** Lesk (1967); Terra and Clarke (2004), only for missing words; the Semantic Knowledge Graph (2016), at question time. **Differs in:** the fence, the passages named as witnesses, and that only what the asker may see teaches. *We found no published work that does these together, after [these searches](sources-7-a-small-layer-of-meaning.md#the-gap-as-far-as-we-searched).*

### B. Words that stand in the same places

*Finds `automobile` for `car` even if no file holds both. The exact form is the reviewing agent's "context-signature lexical bridge"; the short marks were the author's own first form.*

**Learned:**

1. For each word, count its **contexts:** a neighbour and its side, up to `w` words away (`L:garage`, `R:engine`). A context counts **once for each file**, however often it stands there; files with the same words count once.
2. Only words in at least 3 files, and at most the larger of 10 and a tenth of all. For each word its 200 commonest contexts; contexts of more than 1,000 words are skipped. So the work is bounded.
3. Weight each count as it is, or by PPMI: `max(0, ln(count × all ÷ (word's sum × context's sum)))`.
4. Likeness is the exact cosine of two words' lists. A word keeps its `K` likest with at least 2 contexts in common and a cosine of at least `f`; on a tie, the smaller word by its bytes. Otherwise it has no neighbour: *unknown* is an answer.

**At a question:** strength `a` is the cosine; then step 5 of A with *best*, so many stand-ins never add up.

**The guard,** on or off: `t` stands in for `q` only if some passage the asker may see holds `t` within `w` words of another word of the question. So `river bank` takes `shore` and not `lender`. **A question of one word then gets nothing.**

*Made plain on 26 December 2026 by the orchestrator, before B is built ([S8-T38](../../tasks/S8-T38.md)).* This guard asks whether `t` fits the question *somewhere* in the visible files. It does not ask it of the passage returned: one file with `river shore` lets a file with `shore leave` gain. The second view's toy asked both, and its figures below are for its own guard. The guard stays as registered. A narrower one, which asks it of the returned passage, is shown and decides nothing.

**Values:** `λ` = 0.3, 0.5, 0.7; `K` = 2, 4; `w` = 1, 4; count or PPMI; `f` = 0.4, 0.6; guard on or off; three fences. *(288)*

*Made exact on 26 December 2026 by the orchestrator, after the first step's result and before a line of B is written or a figure of B exists ([S8-T37](../../tasks/S8-T37.md), ruling 14).* The guard reads at most 50 different texts that hold both `t` and another word of the question (a member of that word's group counts as it), evenly spaced by identifier; it passes only on a text it read. A context that more than 1,000 words within the limits have is skipped, and then a word's 200 commonest are taken (ties: higher count, smaller neighbour by bytes, left before right). PPMI's sums are those of the table so cut. A context is common to two words only where it weighs more than 0 in both. A question's word brings the neighbours of its own folded form alone. No member of the question's own words stands in, and none is replaced by the next likest.

**Short marks, shown only:** the same lists pressed by signed hashing into 64, 128 or 256 numbers. How often do they name other neighbours than the exact lists?

| | |
| --- | --- |
| **Stored** | For each word up to 4 neighbours of 5 bytes and an offset: 240 KB for 10,000 words, without names of files. Marks of 64 bytes: 640 KB |
| **A question** | One look at the table; with the guard up to 50 passages read for each stand-in |
| **Rich endings; no spaces** | Endings of one word stand in like places, so it may join them. Pieces: as in A |
| **1,700 files** | About 0.6 million words: **the size at which others found chance.** Most words will have no neighbour |
| **One file added** | Counts can be added to, but the limits and PPMI move, and a file taken out must be taken out of the counts. Simplest is to learn all anew |
| **Same files, same bytes** | With plain counts yes, compared as whole numbers. PPMI needs one fixed way of taking logarithms |
| **What the answer can say** | *"`automobile` stands beside `drive`, `garage` and `engine`, as `car` does."* True, but weaker than A's: no one passage shows it. Never "means the same" |
| **How it fails** | *Buy* and *sell*, *Monday* and *Friday*, *cancel* and *renew* stand in the same places. See [harm](#harm-candidate-by-candidate) |

*Made exact on 26 December 2026 by the orchestrator, after B and C were chosen and before they are judged ([S8-T39](../../tasks/S8-T39.md)).* "So the work is bounded" is true of the comparing: at most 200 contexts of a word, each with at most 1,000 holders, for each width and weighting. It is not true of the counting before the cut, which holds every pair of a listed word and a context, up to 2 × `w` for each place where such a word stands. The bytes that are a mark are those kept, not those needed on the way. "Learn all anew" holds for a file taken out and for a right withdrawn as for a file added. Until that is done the old table still knows the withdrawn file and may not be used.

**Nearest published:** Gauch and Wang; Pantel and others for the bounded search; random indexing for the marks. **Nothing new in the ties;** the bounds, the guard and the reasons are an arrangement.

### C. Two witnesses: spelling and company

*For endings, as in Tamil. A shared beginning alone joins too much; company alone, too little.*

**Rule:** word `t` stands in for `q` if (1) both begin with the same letters, at least 3 and at least 60 % of the shorter word, a letter being what a reader sees as one, with its marks; (2) they are not in one group already; (3) of the 20 strongest neighbours of each by A's *share* (`u` = 2, both words left out), at least `h` are the same. Of those that pass (1) and (2), only the 10 in most passages are looked at, and 50 passages are read for each. Strength 1. Then step 5 of A with *best*.

*Made exact on 26 December 2026 by the orchestrator, after the first step's result and before a line of C is written or a figure of C exists ([S8-T37](../../tasks/S8-T37.md), ruling 15).* The 20 strongest neighbours are those with the greatest `a` of A's *share*, above 0, ties to the smaller word by its bytes. The beginning is compared between the question's word as the analyser folds it and the dictionary's words. For each of the 10, the 50 passages hold that word itself and are sampled as A samples. C0 is C without (3) and nothing else. No member of the question's own words stands in.

**Values:** `λ` = 0.3, 0.5, 0.8; `h` = 1, 3; three fences. *(18)* **Its own rival, C0:** the same without (3), a plain cut to the beginning. *(9)* C is worth nothing if C0 does as well.

| | |
| --- | --- |
| **Learned, stored** | Nothing |
| **A question** | Up to 700 passages read for each missing word |
| **Small library, changes, same answer** | As A. A form that stands in one passage has no neighbours counted twice, so it can never pass (3). **On the Tamil set, 253 passages, that may be most forms** |
| **What the answer can say** | *"`X` for `Y`: the same beginning, and both stand with `Z`."* |
| **How it fails** | `international` and `internal`, in a library where both stand beside `report`. It finds no word with another beginning |

**Nearest published:** Croft and Xu's corpus-specific stemming; Baroni and others. **Not new in idea.**

### D. The file lends its words

*A note's third passage is about the car named only in the first.*

**Rule:** a passage lacks `q`; the nearest passage of the same file that holds it, `k` passages away, is `H`; on a tie, the earlier. `e(q, D) = λ × W(q) × min(1, δ^(k−1) × part(q, H))`.

**Values:** `λ` = 0.2, 0.3, 0.5; `δ` = 0.5, 1; three fences. *(18)*

| | |
| --- | --- |
| **Learned, stored** | Nothing: the word lists already say which file a passage is of |
| **A question** | No text read. The word lists of today, walked file by file |
| **Languages, small library, changes** | No difference between them; no chance pairs |
| **What the answer can say** | *"`car` stands 1 passage above, at line 12."* **The clearest reason of the four** |
| **How it fails** | A long file on many subjects lends wrongly. **It can act only where files have several passages:** never in the commerce and the Tamil set |

**Nearest published:** Fernández and others (2011). **Not new.** It is not meaning, but it is the cheapest cure for a missing word.

### Harm, candidate by candidate

| | A | B | C | D |
| --- | --- | --- | --- | --- |
| **A word and its opposite** | **Open.** They stand together, often in one sentence | **Open, and worst here:** the same contexts exactly. Only a list from outside can tell them apart | **Open:** `useful`, `useless` | Holds: no stand-ins |
| **Words leaking across rights** | Holds by its making: only what the asker may see teaches, at that moment. *Time taken may still tell something: open* | **Not by itself.** One table for each group of readers, or none. A file whose rights change means learning anew | As A | Holds, if rights are given by file. If by passage, only visible passages lend |
| **Text planted again and again** | Guarded: a file is one witness, equal texts one. *Many different planted files: open* | The same | The same | Holds: a file lifts only itself, and can do that today |
| **Numbers, codes, quotes** | Guarded for all, as above | | | |
| **Two senses** | Open; the question's other words are not asked | Guarded by the guard | Guarded a little | Holds |

*Corrected on 26 December 2026 by the orchestrator, before any choosing run ([S8-T38](../../tasks/S8-T38.md)).* **Two senses, B:** guarded in part; see the note at its guard. **Two senses, D:** not "holds" but **open in a file on several subjects.** D brings no other word, but it lends the question's word in whatever sense the file used it. **Text planted again and again, A:** "guarded" means copies of one file's passages, as made exact at step 1. Files that mix passages of several others are open.

*Corrected on 26 December 2026 by the orchestrator, after B and C were chosen and before they are judged ([S8-T39](../../tasks/S8-T39.md)).* **A word and its opposite, C:** the example is wrong. `useful` and `useless` share 3 of 6 letters, and the rule asks 60 %; C never joins them. `powerful` and `powerless` (5 of 8) do begin alike. The harm is open as written, and larger where a denial is an ending, as in Tamil: *will be open* and *will not be open* begin alike and keep the same company. With each form in two files or more beside the same three words, themselves not too common, C takes the one for the other at both values of `h`, and C0 always does. If the opposite is common and another form of the same statement stands in one file only, C takes the opposite and refuses the other. The fence keeps the places of the passages that hold the question's own words. It does not guard the meaning of what comes behind them. **No setting and no mark changes for it.**

**Relations a host supplies** (another name, broader, narrower, opposite) would mend the first line and are not learned from files. They belong to the design of synonyms written by the host (D6), not to this trial. A list of opposites that only *removes* stand-ins would be the cheapest first use.

### Looked at and not put forward

- **LSA:** a dear step, learned anew as files change, no reason to show, and results that contradict each other.
- **Borrowing from the nearest passages of other files:** about 40 bytes a passage, each new file changes others, and little is left of the gain beside feedback.
- **A translation table worked out beforehand:** A with storage, and with B's leak.
- **Pieces of words:** a matter of the analyser, not of meaning.

## The data

Names and numbers as our pages have them. **Nothing was opened for this page.**

| Set | What is known | What it can show | What it cannot |
| --- | --- | --- | --- |
| **Text search** ([score](../../text-search-score.md)) | 270 files, 181 questions, 169 with an answer; 10 of the kind *synonym* | D; harm to words, phrases, numbers and file names | Much about meaning: few such questions, and that page names some that fail. **The author has read it and is not blind on this set** |
| **Commerce** ([baseline](../../commerce-baseline.md)), first half only | 265 questions, 42,994 products, one passage each. nDCG@10 0.680 on that half *(added 26 December 2026 by the orchestrator: this figure was found on no page; the count of Part 2 prints today's figure for each half before anything else, and no mark leans on it)*. 19 % of the first tens unjudged | Common words with many right answers; the largest teacher | D. A good result nobody judged counts as wrong, **which works against any new way**. Settings of other trials were chosen on this half |
| **Tamil** ([sources 3](sources-3-vectors-and-judging.md)) | 253 texts, one passage each, 200 questions. nDCG@10 0.581. **27 questions share no written word with their right text, 21 no folded one** | Rich endings; a very small teacher | D. A synonym of a word that stands in one text only |

**How many questions share no word with any right answer:** 27 of 200 for Tamil. **No page has it for the other two.**

### Counted first

A program that prints counts alone, never a text or an identifier, for each set and half:

1. questions with a right answer;
2. of these, those that share no word, after folding, with any right passage;
3. of 2, those with at least one word that two visible files hold: **what A can hope for;** B needs three;
4. for each `c`, questions with a right passage *outside* the fence: **the most the joined form can ever change for the better.**

It ranks nothing. **Stop here if, for every `c`, number 4 is below 30 over the three judging halves together:** the trial could not decide.

### An invented set, for harm

*After the second view, which asks for new material, set apart by source.* The judged sets hold few of the cases in which such a layer does damage. So invented ones are written, before the program is run on anything:

- **What:** 40 invented sources (households, clubs, small firms) of 20 short notes each, 800 files; 16 sources to choose on, 24 to judge. No source stands on both sides.
- **Questions:** 240, of which 160 judge. Eight kinds of 20 judging questions each: another word for it, never beside it; a word with two senses; names; exact numbers, sizes and codes; dates; *not* and opposites; order of words; Tamil. Among them 40 with nothing right to find.
- **Built in:** words found once; words found nowhere; one text planted in ten copies; files with rights the asker lacks, whose words must never show.
- **Why that size:** with 160 pairs a change of 0.10 in recall is found four times in five, if one question in five changes at all. For 0.05 with one in ten it takes 314 *(arithmetic)*.
- **What it can decide:** harm. One stand-in from a hidden file, or one gain against a number, and the candidate fails.
- **What it cannot:** gain. Written text is tidier than people's, and whoever writes both notes and questions writes the ties too. **Gain is judged on the three sets only,** which this does not change. To beat alternates supplied by the caller is shown here and decided nowhere.

*Note of 26 December 2026, by the orchestrator ([S8-T37](../../tasks/S8-T37.md), ruling 12).* This section has the invented cases written "before the program is run on anything". **They were not:** the first step ([S8-T36](../../tasks/S8-T36.md)) ran on the three sets without them, and its candidates A and D missed their marks there. On the invented set a candidate can only fail, so it would have changed neither result. The set is written, as a task of its own and by an author who is given this page and no result, **only if candidate B or C keeps its marks of gain on the judging halves.** Until then no candidate has been held against it, and no result may be read as though one had.

## The halves

- **Text and Tamil:** HYP-7's rule. The first hexadecimal digit of the SHA-256 of the question's identifier; 0 to 7 chooses, 8 to f judges. 98 and 83 questions, 111 and 89. *The judging halves have been seen in totals, for cuts of a list, not for this.*
- **Commerce:** only the first half by that digit. Within it the **second** digit: 0 to 7 chooses, 8 to f judges. About 133 each. **The second half is never asked.**
- Halves changed over: run and shown, never judged.

## The rivals

1. **Today's ranking,** through the Python reference with all its rules.
2. **RM3, as published.** From today's first 10 passages, each weighted by its share of their scores: a word's weight is the sum of that weight × its count ÷ the passage's length. The 10 heaviest words are kept, without those in more than the larger of 10 and `N ÷ 10` passages, and evened to a sum of 1. The new question is half the old, its words sharing 1 evenly, and half these. Scored with today's `W × part`. No fence.

   *Label corrected on 26 December 2026 by the orchestrator, before any choosing run ([S8-T38](../../tasks/S8-T38.md)).* This is one practical form of RM3: "this page's form". The formula stays. A widely used public one also cuts each first result to its own commonest words before it divides by their sum. The first papers weight texts in another way *(from memory)*. No result here says that something beat RM3 "as published".

   *Made exact on 26 December 2026 by the orchestrator, after the choosing halves' figures were seen and before any judging half was ranked ([S8-T36](../../tasks/S8-T36.md), ruling 13).* The words above can be read four ways in how the new question is scored: its words raw or with their groups, with today's title part or without it. **The rival that is the mark is today's ranking with the feedback words added: title part and groups, as today scores a question's word.** With nothing added it gives today's list, as every candidate does with its layer off; without the title part it would lose 0.1376 on the text set's choosing half before a single word was added, and a candidate would be measured against today without file names. It is also the reading hardest for the candidates on the choosing halves (chosen RM3: +0.0046; the other three −0.0231, −0.0205 and +0.0035). All four are worked in the one judging run and printed; each reading's chosen setting is its own best on the choosing halves.
3. **RM3, chosen:** 5 or 10 passages, 10 or 20 words, 0.5, 0.7 or 0.9 on the old question. *(12)* So the rival is tuned too.
4. **C0,** for C.
5. Each candidate alone, set apart, and joined by place.
6. **On the invented set only: alternates supplied by the caller.** They are the subject of pull request 27, which is **not on `main`**. For the judged sets nobody who has not seen the questions has written any.

## What is counted

nDCG@10 for each question. A right result is worth 3 (*exact*) or 1 (*partial*) in the commerce set and 1 elsewhere; in the text set a passage is right as in [HYP-7](hyp-7-where-a-list-ends.md). A result nobody judged counts 0; how many such results stand in the first ten is shown beside it. Questions without an answer are left out of the mean; how many of them get results only through the layer is shown.

**The gain** is the mean, over the three sets, of each set's mean difference to today. **The interval:** 10,000 draws of questions with replacement within each set, seed 7. Four candidates are judged, so it is the 98.75 % interval.

## The choice

For each candidate, on the choosing halves alone: **one setting for all three sets,** since an engine does not know which set it is in. The greatest gain wins, among settings with a fence. On a tie: the smaller `λ`, the smaller `c`, then the first in the order of this page. RM3 is chosen the same way. All 765 settings and the unfenced ones are kept in the file of results, none thinned out. Then **one** judging run for each chosen setting.

## The marks

| | Mark | On |
| --- | --- | --- |
| **Gain** | At least **0.01**, interval above 0, and no set below −0.005 | Joined form, judging halves |
| **Against the rival** | More than both RM3s | The same |
| **Its own words** | **No** right passage inside the fence loses a place; and in the text set no question of the kinds *word*, *phrase*, *number* and *filename* loses a complete answer | All questions run |
| **Harm** | Questions that fall by more than 0.05: at most half as many as rise by more than 0.05. Questions that lose their last right result from the first ten: at most 1 in 100 | Judging halves |
| **Bytes** | At most 5 % of the index | Counted. *(arithmetic)* B's table is about 1.6 % of an index of 15 MB |
| **Never widened** | No passage gains that lacks a word of the question with a digit in it | All questions, and the invented set |
| **Work** | At most 600 passages read for 19 questions in 20 | Counted. **Time in the engine is a mark for a later task:** at most 10 ms more on a phone |

**D** acts on one set of three. It is judged on the text set alone, with a gain of at least 0.02 there.

*Made exact on 26 December 2026 by the orchestrator, before any judging ([S8-T38](../../tasks/S8-T38.md)).* All of D's marks that are taken on judging halves are taken on the text set's: the gain of at least 0.02 with its interval above 0; more than each of the two RM3s gains on the same questions; and the harm, counted over those questions alone. The comparison by the mean of the three sets is printed beside it and is not the mark. Where the words above could be read two ways, the reading harder for D is taken.

- **The sentence holds** if one candidate keeps all marks.
- **Not worth building** if the best joined gain is under 0.005, or a mark of harm is missed by every candidate with a gain, or RM3 gains as much. **Then the answer to the maintainer is: leave ranking by words as it is, and let a host bring a model.**
- **Open** is everything between.

**Why 0.01.** If 1 question in 10 shares no word with its answer, and the layer lifts a quarter of those from nothing to 0.4, the mean rises by 0.01 *(arithmetic)*.

**What can be seen.** With about 300 judging questions and differences that spread by 0.05, a gain of 0.008 is found four times in five; if they spread by 0.1, only 0.016 *(arithmetic, the protocol's rule)*. **So "open" is a likely end.**

## Shown, and never judged

- **The hidden word,** after Karimzadehgan and Zhai. For each question with a right passage that holds at least two of its words, the rarest of them is taken out of the right passages, in a copy. Does the layer still bring them into the first ten, and how much of today's fall does it win back? It gives many questions where the sets have few. **It is a made thing:** a passage that lost a word is not one that never had it.
- The price of the fence.
- For A, B and C, how many of the ties used stand on just two files.
- **Found, or only moved up?** Right passages that today's first 100 lacked and the layer brings in, counted apart from those it lifts.
- Recall at 5, 10 and 100, and MRR@10; for *set apart*, right passages pushed out of places 9 and 10.
- In the program: time for a question (middle, and 95 of 100), time and memory to learn and to add one file, and the same with the layer off, against today's.
- Each set by itself; the halves changed over.

## What the author expects

Written down so that it can be held against the result. **A** gains a little, most on commerce, and ends *open*. **B** finds true pairs on commerce, where there is text enough, and next to none on the other two. **C** beats C0 but hardly acts on Tamil, for want of company. **D** gains on the text set. RM3 loses on commerce and Tamil, where one short passage is a whole text.

## What the run needs

- **A program** under `scripts/research/`, with a scorer of its own. **First check:** with every layer off it gives the reference's list, passage by passage, for every question. Without that nothing counts.
- **Tests** on invented passages: the fence (many random lists, no passage inside moves); `λ = 0`; the example above; a hidden file that changes no answer; B's table the same on two runs and in another order of files; one text planted ten times changes no tie; no passage gains against a number.
- **Runs:** the count; choosing; one judging run; the hidden word. The sets are on this machine. Nothing is downloaded.
- **Machine time:** two to four hours, most of it commerce *(a guess, from four plain passes that took 25 to 30 minutes)*.

## What each result would mean

| Result | What follows |
| --- | --- |
| **A holds** | A proposal: an option, off by default, with the words of the answer. Then the time in the engine |
| **C or D holds** | The same, smaller. D is nearer to a rule of ranking than to a new power |
| **B holds, A not** | [VQ-381](../open-questions.md) must be answered first: something learned would be stored, a side file with rights of its own |
| **Nothing holds** | The page says so. The way to meaning stays the host's vectors or alternates it supplies, and no part is added to the engine |

*Made plain on 26 December 2026 by the orchestrator, before any choosing run ([S8-T38](../../tasks/S8-T38.md)).* "Nothing holds" means the joined form behind this fence. *Set apart* has no mark here. If it looks good, it needs a registration of its own on questions not used here.

## Out of reach here

**No model from outside is downloaded, so the bar is not measured.** It stays a published figure: 42.3 to 43.0 against 41.3 for BM25 on one English benchmark, by the makers of a file of 851 KB *(source)*. [VQ-380](../open-questions.md) asks whether it may be. Whether something learned from the files is allowed in an answer or an index is [VQ-381](../open-questions.md). Better questions are [VQ-382](../open-questions.md).

*Note of 26 December 2026, by the orchestrator, after the four candidates were judged ([S8-T40](../../tasks/S8-T40.md)).* **The maintainer answered VQ-380 with yes on this day,** and the same for that model's multilingual sibling. The bar is measured in a task of its own, with its makers' own package, by rules written there before any figure of it existed. A bar is no candidate: it cannot make this page's sentence hold or fail, and the result above stands whatever it shows.

*Result of the bar, 26 December 2026, by the orchestrator ([S8-T40](../../tasks/S8-T40.md), rulings 36 to 50; the wording here is the corrected one of ruling 47). Judged once, on the judging halves; never again.* Two small published models, an English one (851 KB) and its multilingual sibling (26 MB), run with their makers' own package.

- **Used as the candidates were, to stand in for a missing word behind the fence, neither reaches the 0.01 asked:** +0.0019 (−0.0007 to +0.0056, over text and commerce) and +0.0074 (+0.0001 to +0.0163, over the three sets, which differ in sign: text −0.0039, commerce +0.0021, Tamil +0.0241). The second is above the four candidates and RM3 and below the plain rival C0. At the setting chosen, joined without a fence it is the same; both forms add only for a word a passage lacks.
- **As a list of its own, joined by place with today's, both gain in the mean on the sets of their own language:** +0.0457 (+0.0161 to +0.0755, text and commerce) and +0.0576 (+0.0341 to +0.0824, three sets), where the four candidates lost in that form over the three sets. On commerce no form has an interval above 0, so the English model's gain rests on the text set; over all three sets the English model loses (−0.0446), since outside its language it does harm. Joined by place a model brings almost no new right result into a first ten; it reorders what today's ranking found.
- **A gain of the same size as the English model's can be had on the text set with no model.** Today's own ranking, given the question without its function words, gains +0.0944 there (+0.0365 to +0.1637). Alone, the English model shows nothing beyond that over its sets (−0.0046, interval −0.0583 to +0.0462). Its gain does come with what it holds near a word piece (+0.0425); the run does not say whether that is meaning or another way to the same questions. The multilingual model has more than that control over its three sets (+0.0449, +0.0019 to +0.0880), and that rests on Tamil, where the lists of function words hold no word of the language; there most of its mean gain remains without what it holds near a piece.
- **So the page's answer keeps its first half and gets a first figure for its second:** leave ranking by words as it is; a host that brings such a model in the files' language and joins the two lists by place gains in the mean on these sets. Three small sets, one of generated text; the Tamil grades cannot tell a statement from its denial; nothing is said of a personal library; today's ranking without function words joined with a model's list was not run. **Nothing in the engine follows.** That function words steer today's ranking is an older open question of the maintainer's, now with a first judged figure for a fixed list.

## The second view

The reviewing agent's tenth comment proposes one candidate, a toy, a benchmark and a gate. It is a request and a note, not an approval.

**Its toy, worked again** by the author from its description, in a program of his own: *worked again, all figures as the comment has them.* Ten questions with an answer, two without; 36 lines to learn from.

| Way | Right first, of 10 | Right in first two | Something shown where nothing is right, of 2 |
| --- | ---: | ---: | ---: |
| Plain cosine of words | 3 | 6 | 2 |
| Cosine of pieces of three letters | 4 | 8 | 2 |
| Fixed words required, cosine of words | 3 | 9 | 2 |
| Fixed words required, cosine of pieces | 5 | 9 | 2 |
| Everything required, no widening | 1 | 1 | 0 |
| Widened by contexts, no guard | 9 | 10 | 2 |
| Widened, with guard | 8 | 9 | 0 |
| The same with three ties given by hand | 10 | 10 | 0 |

| Numbers in the short mark | Mean error of the likeness | Wrongly above / below the cut |
| ---: | ---: | ---: |
| 16 | 0.1606 | 43 / 12 |
| 32 | 0.0889 | 6 / 7 |
| 64 | 0.0427 | 0 / 0 |
| 128 | 0.0261 | 0 / 0 |
| 256 | 0.0130 | 0 / 0 |

**One thing was left open and matters:** with two fixed words, must the stand-in's contexts hold *one* of them or *all*? *One* gives the comment's 8 / 9 and 10 / 10. *All* gives 6 / 7 and 8 / 8. Whether the limit of two stand-ins is taken before or after the guard changes nothing.

**What the toy does and does not show** *(worked again, our additions)*:

- **Its two silent questions are silent by hand.** Without the lock written into those rows the guard shows something for both.
- With any one of the 36 lines left out, the guard still puts 6 to 9 of 10 first. So it does not hang on one line.
- **Candidate A would find nothing in it:** almost every word stands with each neighbour once, and A asks for two witnesses. The toy is made for words that never meet, which is B's strength and A's blind side.
- `cancel` has the same contexts as `renew` and as `terminate`. No count of contexts can part them.

**Its candidate** is now the exact form of B. We agree on: counting a file once; few neighbours; nothing for thin support; the best stand-in and never the sum; the guard; exact numbers. We differ here:

| | The comment | This page |
| --- | --- | --- |
| First to try | Words with like contexts | **A.** It stores nothing, cannot leak a stored word, and shows a passage as its reason. B second |
| Exact results first | Yes, but it warns that they can fill every place | Kept as the fence. **The warning is right:** for a question of one word the fence leaves stand-ins only what is left over. *Set apart* measures the other way |
| The test | New material only, no frozen sets | The three sets for gain, with halves; invented material for harm. *Commerce settings are chosen on questions used before* |
| Host's typed ties, fixed words | In the prototype | On the invented set only; the engine's own word for them is not ours to choose |
| Must beat vetted alternates | For the gate | Cannot be judged on the three sets. It stands as a condition before anything is built |
| A small local model | If one is here | None is. [VQ-380](../open-questions.md) |

**Of its benchmark, also left out:** cosine over pieces of letters *on the judged sets* (it changes the index and is a question of the analyser; it is run on the invented set); energy (nothing here measures it); time in the engine (nothing is built there); support of an answer's statements (no answers are written). **Its gate is taken in:** a real gain in pairs, no new break of a fixed word or a right, bounded cost; otherwise no new part.

## Weakest point

**The sets.** Few questions lack a shared word, one set repeats words we have looked at for months, and none is a person's library. A "no" here would be a "no" for these sets. After that: the fence may forbid just what works; and author, tester and reviewer are models of one family.
