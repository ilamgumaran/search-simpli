# HYP-4 on paper: a search for a counter-example

**Status: Proposed research.** Written 31 December 2026 for [S8-T71](../../tasks/S8-T71.md) by its researcher (Claude Opus 5.6). It asks whether the claims of [HYP-4](hyp-4-stop-and-go-on.md) can be broken on paper, before anyone pays for the trial. The registered trial was not run and is not judged. The registration is not changed. Nothing here is adopted. *Mended the same day after a [test](../../tasks/S8-T71.md) by a second person; what is the tester's is marked so.*

**Where a statement stands:** *(code)* read in the engine; *(program)* listed or drawn by the researcher's own small programs on invented numbers; *(reasoning)* an argument by hand; *(arithmetic)*; *(measured)* a figure of this repository. No engine was built or asked.

## In short

- **Inside the registered question no counter-example was found, by the author or by the tester.** That is: folders as ranges, the default order, at most one cap, and an answer read as documents, places and score bits. The author's programs broke 0 of 2,397,884 stops, the tester's 0 of 81,752,976, for (a) and for (b) *(program)*. The trees were small, repeats between listings are counted, and scores were given and not made from three words. This proves nothing by itself; for (a) there is also a short [proof](#the-proof).
- **What breaks lies outside it.** Each case needs something that the registration does not have:

| What breaks | What it needs beyond the registration |
| --- | --- |
| Going on, with two caps that cross | A second cap applied by the leaf. The specification gives it to the asker, and there nothing broke *(the tester's)* |
| Going on, with `per_file` 2 and `collapse = exact` | Both options at once |
| The sentence "every place whose score is above B is final" | An order that does not begin with the score |
| Ranks and counts, when stopped and after going on | "Final", or "the answer", read as every byte of a hit |
| The same answer whether a hidden passage is there or not | Rights in the trial, with bounds, or a stop set by postings read, that count hidden passages |

- **Both breaks of going on need two limits at once,** and the registration has one. They also need a token that keeps only the page. The registration says "the items kept" and leaves open which.
- **The mark of "a quarter of the postings" is not touched by this page.** It is a question of counts, and only the trial answers it.

## The claims

**(a) What is final.** Ranges are visited from the best bound down. After a whole range, let B be the largest bound of the ranges not read. A place whose score is strictly above B holds the document that the whole run puts at that place.

**(b) Going on.** The work goes on from the token until every range is read. The list then equals the list of a run that was never stopped: the same documents, at the same places, with the same score bits.

**HYP-4's page can be read in two ways in seven places:**

| The words | One reading | The other | What this page takes |
| --- | --- | --- | --- |
| "final" | The document and its place | Every byte of the hit | The first. The second is false for today's `both`, see the table of kinds |
| "the ranges left" | Those not finished | Those not begun | The first. The second is false |
| "a quarter of the postings" | Postings read to score | Also those read to make the bounds | Open: a [proposal](#what-the-registration-should-add) |
| "the full run" | Every range is read | It may end once the page is final | The first. For places the two agree; for ranks and counts they do not |
| "the full run's answer bit for bit" | The list: documents, places, score bits | Also ranks and counts | The first. The second is false if the token keeps only the page |
| "the items kept" | The page of *k* | All that may still come back | The first, since "they set the score to beat". Under the second both breaks of (b) are gone |
| "the first 10 places" | A question with fewer than 10 results can never count | It counts once all its results are final | Open: a proposal |

## The kinds

| Kind | (a) The stopped page | (b) Going on | Met by the registration's words? |
| --- | --- | --- | --- |
| Equal scores at the page's edge | **Holds:** "above" is strict | **Holds** | Yes: "above" |
| A later part raises a document | **Under a condition:** the bound counts the title's part | **Holds.** For a file cut in two, the token must know its text's part and its title's part apart | Yes: a "bound for this plan" counts the title (SPEC-SCORE-12) |
| One word's list read late | **Under a condition:** a range is read for all words before it is called read | **Holds** | Yes: it visits folders, not lists. A stop *inside* a folder is left open ("at any stop") |
| Near and verb forms | **Under a condition:** the groups, and the rarity of **every** word, are fixed before the first range *(reasoning only)* | **Holds**, the plan being bound *(reasoning only)* | Not said |
| `collapse`, or one cap | **Holds**, by the proof | **Under a condition:** no file lies in two ranges *(program; no proof)* | Yes: one cap, and folders |
| Two caps that cross | **Holds**, by the proof | **Broken by a case,** if the leaf applies both and the token keeps only the page | Outside: one cap, the second being the asker's (SPEC-MERGE-07) |
| `per_file` 2 under `both` | **Under a condition:** no file lies in two ranges | **Under the same condition** | Outside: it has no `per_file`. Its folders would meet the condition |
| `per_file` 2 with `collapse` | **Under the same condition** | **Broken by a case,** also with whole files, if the token keeps only the page | Outside: it has neither |
| Rights that hide a result | The places **hold**. The count of final places is **broken by a case** as an answer that must not betray | The list **holds** | Outside the question; the token's rights digest does not help |
| A count, a rank, `also_in` | **Broken by a case,** if "final" means the bytes of a hit | **Broken by a case,** if the token keeps only the page *(found by the tester)* | Open: "final" and "answer" are not defined. The specification's hit has no rank |
| Rounding in 32 bits | **Broken by a case** with the plain corner. **Holds under a condition:** [HYP-1](hyp-1-bounds-for-any-plan.md)'s margin | **Holds:** a passage's score does not depend on when it is read *(code)* | Yes: it names this danger itself, and "stands on HYP-1" |
| An order that does not begin with the score | **Broken by a case** as worded. **Under a condition:** steps are compared, not scores | **Holds** | Outside: the question uses the default order. But the sentence "every place whose score is above B is final" is false for such a plan (SPEC-PLAN-15 allows it) |

### The smallest cases

A letter is a file, a number a score. "First in the index" decides between equal scores.

| Kind | Seen | Not seen | B | Called final | The whole run | What it assumes |
| --- | --- | --- | ---: | --- | --- | --- |
| Equal scores | F 1, second in the index | G 1, first in the index | 1 | F at place 1 | G at place 1 | "At least B" were the rule. The registration says "above" |
| The title is not in the bound | F: text 1 | G: text 0, title 2 | 0 | F at place 1 | G at place 1 | A bound that leaves the title out. By SPEC-SCORE-12 that is no bound for the plan |
| Lists read one after another | First word: F 1, G 2 | Second word: F 1, G 0 | 1 | G at place 1 | F and G both have 2; F is first | Lists are visited, not folders |
| A range read in half | F: 2nd passage not yet read; the first has 1 | the second has 2 | none left | The first | The second | A range begun does not count as left |
| `per_file` 2, a file cut in two | F: a passage of 2. G: 2. Page of 2 | F: a passage of 1 | 1 | F, G | F, then F's second passage | `per_file`, and ranges that are not folders |
| Steps of 2, then a value | F: score 3, value 1 | G: score 2, value 0 | 2 | F at place 1 | G: the same step, a better value | A plan with that order |
| The body rank under `both` | F: text 1, title 8 | G: text 5 | 5 | F, body rank 1 | F, body rank **2** | "Final" means the bytes of today's hit |

All but the last came out of the programs' listings; the body rank's was found by hand, and the listings broke there too. Where F stands second in the index and its folder is read first, the folder's bound is loose, or equal bounds are read in another order.

**Ranks and counts after going on, (b)** *(the tester's case; run again by the author, the same)*. Under `both`, page of 1.

| | File | Text | Title | Score |
| --- | --- | ---: | ---: | ---: |
| First range | F | 1 | 8 | 9 |
| First range | G | 5 | 0 | 5 |
| Second range | H | 2 | 0 | 2 |

The token keeps F, and G is gone. In the whole run F has body rank **3**, and 3 files matched. The run that went on knows F and H only: body rank **2**, and 2 files. The list is right in both. A counter in the token would save the number of matched files. The rank would need a counter for each item kept: how many files already seen have a better text.

**`per_file` 2 with `collapse`, (b).** Page of 2, three files, four passages. Same letter of text, same text. Copies hold the same words, so they have the same text score; X is above G by its title. *(An earlier form of this case gave two copies different text scores, which cannot be. The tester found it.)*

| Step | What happens |
| --- | --- |
| Seen | File G: text T at 2, text V at 1. File H: text V at 1. No titles |
| The page | G's two passages. It is full, so H is not looked at; its text is on the page already as well |
| The token, keeping the page | G's two. H is gone |
| Then comes | File X: text T at 2, title 1, so 3 |
| The whole run | X. G is now a copy of X and leaves **with its second passage**. V is free again, so H follows: **X, H** |
| The run that went on | **X alone** |

This needs the range of X to be read second, so the first range's bound must be loose by at least 1. Corner bounds are loose, each by its own amount.
A second way was found by drawing: a file's *third* passage takes part when its second turns out to be a copy, and the token had dropped it *(program)*.

**Two caps that cross, (b).** It assumes that the leaf applies both caps. Three passages of equal score, page of 2. At most one for each colour and one for each size.

| Passage, in the order of the index | Colour | Size | Read |
| --- | --- | --- | --- |
| P | red | small | later |
| Q | red | large | first |
| R | blue | large | first |

The stopped page is Q; R is left out, for Q is large too. Then P comes, stands before Q, and pushes it out, for both are red. R is free again. The whole run gives **P, R**. The run that went on gives **P alone**. The [specification](../spec/07-merging.md) has no such leaf: a plan has one cap, and a second is applied by the asker over the finished list of *k* (SPEC-MERGE-07). In that form 0 of 27,250,992 stops broke *(the tester's)*.

**The plain corner.** One word, W = 3.707780361175537, k1 = 0 (HYP-1's first row), page of 1.

| Folder | Its passages hold the word | Real best score | Plain corner |
| --- | --- | --- | --- |
| A, first in the index | 2 times; 3 times | `0x1.da988c p+1` | `0x1.da988a p+1` |
| B | 2 times | `0x1.da988c p+1` | `0x1.da988c p+1` |

B is read first. Its passage lies above A's corner and is called final at place 1. The whole run puts A's first passage there: the same bits, and earlier in the index. **This is not a break of the registration.** It says itself that a bound a few units below a real score "would call a place final that is not".

### Rights, in full

Folder "Plans" holds two passages: `old-roof.md` scores 3, and `new-roof.md` scores 9. Folder "Quotes" holds one: `slate.md` scores 5. **Asha may see `old-roof.md` and `slate.md`.** She may not see `new-roof.md`. The bounds are made over all passages. The search stops after one range.

| | `new-roof.md` is there, hidden from Asha | `new-roof.md` is not there |
| --- | --- | --- |
| Bound of Plans; of Quotes | 9; 5 | 3; 5 |
| Read first | Plans | Quotes |
| Asha's list when stopped | `old-roof.md` 3 | `slate.md` 5 |
| B, the largest bound left | 5 | 3 |
| Final places | **0** | **1** |

Neither answer is wrong. But they differ, and only the hidden passage makes them differ. SPEC-RIGHTS-04 asks for the same answer byte for byte. **It is not only the count that tells: the stopped list, the order of visits, the work used and the token's own B tell it too.**

**What Asha learns.** She sees that a folder whose best passage for her is 3 was read before one with 5. She may see one passage in Plans. If she knows that, she also knows that its bound without hidden passages would be 3. So here it is certain: something hidden in Plans holds a word of her question and lifts the bound to 5 or more. She learns neither its name nor its score. **It is certain only where she can see a single passage in the folder.** With two or more, a corner joins the largest count of one with the shortest length of another. It may then stand above all of them with nothing hidden, and she learns only that something hidden is possible *(the tester's correction)*.

**Bounds over only what the asker may see are needed, and are not enough.** With the stop after one range they gave the same answer in all 16,884 stops *(program)*. But the registration stops by *postings read*, and hidden postings move that stop. The smallest case is the tester's: three passages of score 1, the first one hidden; ranges of 2 and of 1; stop at 2 postings; page of 1.

| | The hidden passage is there | It is not there |
| --- | --- | --- |
| Postings in the first range | 2: the stop is reached | 1: the second range is read too |
| Final places | **0** | **1** |

2,670 of 66,492 stops differed *(the tester's; the author's own program gives the same number)*. With a rule that never begins a range that would pass the limit, 13,542 differed *(program)*. With hidden postings not counted, 0 under either rule. **So the bounds, the work, the ranges and the stop must all count only what the asker may see.**

**The way out has a price.** A stored bound is made before anyone asks, and covers all passages. So the bound must be made for each set of rights, or at question time from the lists *(reasoning)*. The second reads every posting once, and then "a quarter of the postings" can only hold if that reading is not counted. And work that was done on hidden postings may not be reported.

**Has today's engine anything like it? No, by what was read.** It has no ranges, no bounds by range and no token. A question is computed whole, over what the asker may see *(code)*. The one search that stops and goes on is the pattern search. It keeps the files the asker may see before it scans ([decision 0006](../../decisions/0006-pattern-search.md), *read there; the tester traced it in the code*). That time itself tells something is known and [recorded](../../authorization.md).

### The proof

HYP-4's page says that caps need a proof that nobody has written. Here is a short one for (a) *(reasoning; read once by the tester, and line 4 added since)*.

1. The order of results is strict and total: score, then place in the index.
2. A result is kept or left out by looking only at those before it. This is so for one cap, for two crossing caps and for `collapse`.
3. Everything not seen scores at most B. So it stands after everything whose score is above B.
4. A seen result above B keeps its own score and its own passage in the whole run. Its text does not change. Its title's part could only move to an unseen passage of the same file, with a text as good or better. That passage would then score at least as much, and at most B; so the seen one was not above B. *(This line was missing, and the tester found it. It needs the title in the bound, and ranges read whole.)*
5. So the walk over the results above B is the same in both runs, and the places are the same.

**For `per_file` step 3 is not enough.** A file's second passage stands behind its file and not at its own score. An unseen one of 1 can stand before a seen file of 2, as the case above shows. If every file lies whole in one range, the walk goes file by file: a file above B has all its passages seen, and an unseen file stands behind it. Then the proof holds again.

**It says nothing about (b).** What is left out above B stays out. What is left out *below* B may come back, and the token must still have it. For (b) with one cap there is only the listing. A likely reason *(the tester's)*: a result left out by the cap has enough better ones of its group on the page, and these leave only for still better ones of that group or for *k* better results.

## The search

Five small programs, written for this page (one of them only checks another), in Python, one process, not committed. They hold a list of passages in index order, files, ranges with a bound each, a stop after each range, the whole run, and a run that goes on from what the token keeps. A stopped page is compared with the whole run's first page.

**The lists in whole numbers.** Six ways of listing: `content` and `both`, each with and without `collapse`, and `both` with `per_file` 2, with and without it.

| Run | What it covers | Stops compared |
| --- | --- | ---: |
| 1. Listed in full | All trees of 2 and 3 passages (text 0 to 3, title 0 to 2, page of 1 to 3) and of 4 (text 1 to 3, title 0 or 1, page of 2 or 3): every cut into files and into ranges, every way of having equal texts. For 2 and 3 passages also the reverse order of ids, and bounds all loose by 1 | 7,039,872 |
| 2. Listed in full, each bound loose by its own amount | 2 and 3 passages, title 0 or 1, loose by 0, 1 or 2. 4 passages without titles, loose by 0 or 1, for the four ways with `collapse` or `per_file` | 10,933,056 |
| 3. Drawn, seed 7103 | 1,000,000 trees of 5 to 10 passages, page of 1 to 5 | 2,193,528 |
| 4. Drawn, seed 7104 | The same, each bound loose by its own 0 to 3 | 2,195,705 |

Broken stops, with "strictly above" and the title in the bound (runs 1, 2, 3, 4):

| Way of listing | (a), whole files in ranges | (a), files cut | (b), whole files | (b), files cut |
| --- | --- | --- | --- | --- |
| `content`; `both` | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 |
| `content`, `collapse` | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 11,289, 2,508, 2,090, 2,197 |
| `both`, `collapse` | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 33,787, 55,906, 4,472, 4,488 |
| `both`, `per_file` 2 | 0, 0, 0, 0 | 1,878, 2,006, 1,593, 793 | 0, 0, 0, 0 | 0, 51, 34, 213 |
| `both`, `per_file` 2, `collapse` | 0, 0, 0, 0 | 12,368, 13,308, 1,035, 515 | **0, 179, 36, 261** | 32,074, 51,804, 4,160, 4,418 |

**Two wrong rules were planted, to see that the programs can find a fault.** "At least B" in place of "above B", and a bound without the title, each broke in all six ways of listing, with files whole and with files cut.

**The numbers with `collapse` count trees that cannot be.** The programs gave equal texts any scores, also different ones. A break among them says less, and a 0 loses nothing. Of the 4-passage trees of run 2 with `per_file` and `collapse`, 118,656 stops with whole files have copies of equal text score; of these **83** broke (b), and 0 broke (a) *(program; the tester's count is the same)*. With files cut, 14,216 and 3,248 of 415,296 broke.

**Ranks were compared for (a) only.** The programs never asked for the ranks after going on, and the page first said "holds" without a run behind it. The tester did, and found 390 of 5,994 stops broken (`both`, pages of 1 and 2). A listing by the author afterwards, over 16,416 stops: the list 0, the body rank 642, the number of matched files 2,850.

**Ending early is safe for the places.** Where the run ends as soon as all places of the page are final, and files lie whole in ranges, no stop broke, in any way of listing.

**A first reading of the token failed, and was mended.** A drawn run of 200,000 trees (seed 7101) gave the title's part anew to the best passage *left in the token*. That broke `content` with `collapse` 571 times with whole files. HYP-4's page says the token keeps the scores, so the reading was wrong and not the page. The runs above keep the score a passage had. If a file is cut, they also know its text's part and its title's part apart.

**The other kinds.**

| What | Covered | Stops | Broken |
| --- | --- | ---: | ---: |
| Lists read one after another | All of 2 and 3 documents, two words, parts 0 to 3 | 4,352 | 296 |
| A half-read range not counted as left; counted | All of 2 and 3 passages, scores 1 to 3 | 117; 117 | 36; 0 |
| Steps of 2, then a value: scores compared with B; steps compared | All of 2 and 3 passages, scores 1 to 4, values 0 or 1 | 2,112; 2,112 | 94; 0 |
| A value first, then the score | The same | 2,112 | 548 |
| One cap by label: (a); (b) | All of 2 to 4 passages, scores 1 to 3, two labels, each bound loose by 0 to 2, page of 1 or 2 | 1,151,496; 1,151,496 | 0; 0 |
| Two crossing caps: (a); (b) | The same | 18,167,328; 18,167,328 | 0; **93,816** |
| Rights, bounds over all: the places; the final places alike with and without the hidden | All of 2 to 4 passages, scores 1 to 3, page of 1 or 2 | 16,884; 16,884 | 0; 8,272 |
| Rights, bounds over what the asker sees: the same two | The same | 16,884; 16,884 | 0; 0 |
| 32 bits, the plain corner | 187 plans of one to three words (seed 7102), trees of 3 passages, the reference model's own part | 2,880,032 | 298 |
| 32 bits, the corner raised by `1 + 2^-20` | The same | 2,880,032 | 0 |
| 32 bits, true best parts added in the scorer's order | The same | 2,880,032 | 0 |
| 32 bits, true best parts added in the reverse order | The same | 2,880,032 | **640** |

The last row matters, but only without the margin. **A sum of right bounds can lie below a real score, if it is added in another order than the score.** `content` adds plain words first and groups after; `both` adds in the order of the question *(code)*. **With HYP-1's margin on each word the order was not shown to matter:** the reverse order broke 0 of 45,500,000 for up to 64 words *(the tester's)*, and 0 of 400,000 *(program, seed 7106)*. By arithmetic two orders of *n* parts differ by about 2(*n* − 1) units, and the margin leaves about 6.9 units. So it is proved for up to 4 parts, and open above.

The 298 all came from k1 = 0 or from counts near 18,700. With k1 = 1.2 and counts of at most 4 there were none.

**What the search cannot see:**

- **Where the 2,397,884 come from:** `content` and `both` with neither option and whole files (1,246,388 in the four runs), and one cap by label (1,151,496). The tester's 81,752,976 are three listings of 27,250,992: no cap, a cap of 1, a cap of 2.
- **No counter-example proves nothing.** Trees of more than 10 passages, and pages of more than 5, were not tried. The registered page has 10 places.
- **How soon places become final.** No rate was counted, on purpose: that is the registered trial.
- **Near and verb forms, `per_file` above 2, `find` and vectors.** They are not in the programs.
- **Two kinds at once.** Rounding was not joined with titles or `collapse`, nor rights with either.
- **The engine.** The programs follow its rules as the researcher read them. A second writing of the list, by the same person, agreed on 200,000 random inputs (seed 7105). A wrong reading would be in both.

One fault at the join of rounding and `collapse` was found in the engine's code while reading. It is not about HYP-4, and is followed in task S6-T94.

## What the registration should add

**Every row is a PROPOSAL.** The registration's words are the maintainer's.

| | PROPOSAL | Why | Does today's engine meet it? |
| ---: | --- | --- | --- |
| 1 | "Final", and "the full run's answer", mean the documents, their places and score bits. Ranks, counts and `also_in` are outside both claims | The two cases of the ranks | Not there: it computes every question whole |
| 2 | A range counts as left until it is read whole and for every word | The registration leaves a stop inside a folder open | No ranges. `both` reads list after list *(code)*, so the trial must read range by range. The [leaf's budget](../design/instance-among-others.md) looks every 4,096 postings, so its stop can fall inside a range |
| 3 | No file lies in two ranges | `collapse` and `per_file`. The registration's folders meet it; this only says so | In an index written from folders, a file's passages stand together in path order *(code)*. **A generation from `import-json` keeps its input's order** *(code)*: there a folder need not be a range, nor a file stand together. Ranges of a fixed number of passages do not meet it |
| 4 | It is said that the bound counts the title's part | Two passages break it. SPEC-SCORE-12 asks for it already | No bounds. The title's part goes to one passage of a file, or to the file *(code)* |
| 5 | Each word's bound has HYP-1's margin. For more than 4 parts it is added in the scorer's order, until another order is proved | The plain corner; the arithmetic above | No bounds |
| 6 | The plan's order begins with the score, or steps are compared | A case; the default order meets it | Met: every order begins with the score and is strict and total *(code)* |
| 7 | **Bounds, work, ranges and the stop count only what the asker may see;** or the trial says that it has no rights in it | Rights, in full | No bounds, and no stop |
| 8 | It is said which items the token keeps. If only the page, `per_file` with `collapse` and a second cap in the leaf are refused | The cases of four and of three passages | No token |
| 9 | The reading that makes the bounds is counted, or the bounds are named as stored | See the marks, below | No bounds |
| 10 | It is said how a question with fewer than 10 results counts | Two readings | Does not apply |

**The marks, by arithmetic and reasoning only.**

- Bounds made at question time from the lists read every posting once. Then "a quarter of the postings" cannot hold if they are counted.
- A range that holds more than a quarter of a question's postings leaves 0 whole ranges read at the quarter, if it is visited first.
- A step that goes on may have to decode lists again. Decoding was 41.6 % of a 1 GB question in one profile *(measured, [S6-T90](../../tasks/S6-T90.md))*. If work means time, the mark of 10 % is at risk. If it means postings scored, it is not.

## Where it leans on HYP-1

- Every row that says "holds" takes the bounds as right. If a part can lie above its raised corner, claim (a) falls with it.
- The rounding row rests on HYP-1's margin of `1 + 2^-20` for each word. Its proof has no second reader yet; task S8-T68 reads it at the same time as this page was written, and its result was not waited for.
- Two things here do not lean on it: the breaks of claim (b), and the rights case. They need no rounding.
- That the order of adding does not matter, for up to 4 parts, rests on HYP-1's 8.01 units.

## Not checked and least certain

- **Near and verb forms** stand on reasoning alone. It is the "holds" with the least behind it.
- **The proof** was read by the tester, who found a line missing. The mended form has had no second reader yet.
- **More than 4 parts, added in another order with the margin:** no break found, and no proof.
- **What the smallest sufficient token is** for `per_file` with `collapse` and for crossing caps. Keeping all that was seen is enough *(for crossing caps the tester's listing: 0 broken; for the other, reasoning)*, and may be large.
- **Crossing caps** were looked at for one index only. In a tree of indexes they are known not to be exact ([part 7, SPEC-MERGE-07](../spec/07-merging.md)).
- **Lists joined by rank** (words with vectors) are outside: B speaks only of the word list.
