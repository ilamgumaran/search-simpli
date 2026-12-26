# A ninth comment answered: a passage's text kept once, an offer checked with unknowns, and what comes first

**Status: Proposed; nothing here is adopted or refused, and nothing was run but arithmetic and a few lines on invented data.** Written 26 December 2026 for [S8-T34](../../tasks/S8-T34.md) by Claude Opus 5.6. The comment is [kept here](2026-12-24-purpose-bounded-evidence-search-comments.md), comment 9.

**Whose a figure is:** *(comment)* is the comment's. *(page)* stands on the page linked beside it. *(arithmetic)* is worked out here from a page's figures. *(worked again)* was tried anew here, by a few lines kept outside the repository. *(counted)* was counted here in a file of the repository. *(code)* was read in the code named. *(reasoning)* is none of these. **Not checked** means that we could not hold it against anything.

## In short

The comment speaks of three things: a way to make an index smaller without losing a passage, a stricter check that a shop's offer is true, and what should be done first. It approves nothing and says so.

| | What was said | What is already so | What is added here | What stays the maintainer's |
| --- | --- | --- | --- | --- |
| **1. Copies of text in the index.** Some passages hold only lines of the passage before them | Keep every such passage, but store its *text* once and point to it. First count what it would save | [VQ-377](../open-questions.md#questions-of-the-design) recommends to leave the passages as they are. The comment agrees | Its figures are right. The most it can save is **4.25 % of the index on our only real text**, and 0.11 % to 26.48 % on invented notes. The form can be simpler than the comment's: such a text is always the *end* of the text before it, so one mark is enough | Whether the index's format ever changes for this |
| **2. Is the offer true?** Has a store an offer that fits, is in stock and is cheap enough? | Each of the four conditions can be true, false or *unknown*. Drop no offer because of an old figure | [VQ-376](../open-questions.md#questions-of-the-design) already lists an old price and a missing stock figure | **The comment is right and our way was wrong with an old price:** it can say a false "no", and also a false "yes". The comment's rule, tried again on 13,122 states, never erred | Whether such checks become rows of the test plan |
| **3. What comes first** | Sort the 806 known differences between the engine's five doors by what they mean for a caller, before a new ability counts as done | They are listed and watched. A report groups them by cause; nothing sorts them by meaning | What such a task would be. Five differences were left to the maintainer and stood on no list of questions; they do now, as [VQ-378](../open-questions.md#questions-of-the-design) | VQ-378, and whether the sorting comes before new abilities |

**We agree with its advice on all three.** We differ, or add something, in four places:

- **Its count would tell little that is new.** On our own `docs/` the answer is known by arithmetic, and it is about the 4 % that the comment itself calls too little. What nobody knows is how often real notes look like the invented ones.
- **One of its safeguards cannot see the fault it is meant for.** Rebuilding a file from its passages takes nothing from the text of such a passage, so a wrong pointer would pass that check.
- **Its rule for offers is stricter than a host's filters can ask in one go.** It takes nine questions, or one wide question that the host reads itself.
- **Its four kinds of difference leave out a fifth:** what an answer says was *not searched*.

## Point 1: a passage's text kept once

**The words.** A *passage* is the piece of a file that is indexed, scored and shown. Both cutters step back three lines before the next passage. If the next line does not fit, the new passage ends where the last one ended: it is *inside* it. The *record* of a passage holds its id, its lines, its rights and its text.

### Its figures

| It says | Answer | Where |
| --- | --- | --- |
| Leaving such passages out lost 0.057 to 0.195 of nDCG@10 for commoner words | **Right.** 0.195 on `.txt`, 0.057 on `.md`, on the mixed notes | [S6-T75](../../tasks/S6-T75.md#findings), finding 1 |
| It saved only 3.3 % of the time to index `docs/`, and 13 to 32 ms on 1,000 notes | **Right** | [S6-T77](../../tasks/S6-T77.md#in-short) |
| Hiding a result inside a higher one gave almost nothing; hiding both ways lost questions about two lines | **Right on most sets.** On notes with a blank line between lines the first way gave much: 3.20 to 4.75 different files in the first five | [S6-T76](../../tasks/S6-T76.md#in-short) |
| Ceilings of 4.25, 10.66, 9.14 and 15.10 % of the index | **Right** *(arithmetic)*. It took four rows of eight. The others are below | [S6-T75, 3](../../tasks/S6-T75.md#3-counts-ruling-4) and [4](../../tasks/S6-T75.md#4-what-the-copies-cost-in-an-index-ruling-5) |
| Record and text stand in `segment_v5.zig`, lines 337 to 382 and 544 to 599; the text is stored in each record | **Right** *(code)*. The reading function begins at line 521 | `recordLength`, `writeRecord`, `decode` |
| The source's recipe knows a passage wholly inside another | **Right** | [The recipe](../../documents-v5-source-v2-format.md#the-recipe) |
| A′ was chosen so that opening reads no byte of the source | **Right** | [The index's size](../../index-size.md#a-the-other-way-round-chunk-text-stays-the-source-keeps-the-rest) |
| Don't change cutting or ranking to save bytes | **Agree.** It is VQ-377's (a) | |
| The Lucene page on blocks | **Not checked:** no outside page was read | |

**What the ceilings are.** The upper number is the text, in bytes, of every passage whose lines are all lines of *"the passage written just before it in the same file (for Markdown, the same section)"* ([S6-T75, 1](../../tasks/S6-T75.md#1-what-a-passage-inside-is-and-when-the-loop-writes-one-ruling-2)). A passage inside an earlier one that is not the one before cannot occur, and none was counted. The lower number is the whole index folder: one generation, default settings.

| Set | Text inside, bytes | Index, bytes | At most |
| --- | ---: | ---: | ---: |
| `docs/` of this repository | 1,748,480 | 41,094,277 | **4.25 %** |
| invented, 5 to 20 sentences a line, `.txt` | 1,064,096 | 16,749,912 | 6.35 % |
| the same, `.md` | 2,983,142 | 19,750,599 | 15.10 % |
| invented, 10 to 40, `.txt` | 30,584 | 27,404,210 | 0.11 % |
| the same, `.md` | 956,465 | 29,317,685 | 3.26 % |
| invented, mixed, `.txt` | 2,576,270 | 24,166,231 | 10.66 % |
| the same, `.md` | 2,203,043 | 24,109,622 | 9.14 % |
| invented, 5 to 20, `.md`, a blank line between lines | 6,591,397 | 24,895,595 | **26.48 %** |
| code files, both generators, both public sets | 0 | | 0 |

*(page for the bytes, arithmetic for the shares; the last index size is from [the test's finding 6](../../tasks/S6-T75.md#findings))*

**What they can mean:** no way of storing *these* texts once saves more. **What they cannot mean:**

- *What is really saved.* That needs an encoder. The pointers should cost little: at three bytes each, 5,181 bytes on `docs/`, 0.013 % *(arithmetic)*.
- *All that such passages cost.* Leaving them out saved 2,936,882 bytes on `docs/`, since their records and word lists went too. This way keeps those. The text is 60 % of it.
- *What a reader's own notes would save.* Seven of the eight sets with such passages are invented. The test's own notes with blank lines gave 0 % to 37 % such passages, by the length of the paragraph.

### How it differs from A1 and A′

| | Where a passage's text lies | What a question reads | Text stored twice |
| --- | --- | --- | --- |
| **A1** (not taken) | In the source; the record points into it | The source, for every result | None |
| **A′** (today) | In the record; the source keeps only what no passage holds | The record | The three lines stepped back, and passages inside |
| **The comment's** | As A′, but a passage inside points into an earlier *record* | The record | The three lines stepped back |

So it is a small addition to A′ and not a return to A1. **What A1 measured does bound it, on A1's own sets.** A1 saved more than A′ by exactly the text that passages share: 725,252 bytes on the prose set, 592,552 on the fixtures, 191,109 on the family folder, 0 on the timing and Tamil sets *(arithmetic on [the table of candidates](../../index-size.md#the-candidates))*. Passages inside are a part of that, on the prose set a tiny one: 4 passages in 10,000 files. S6-T75's sets were not among them.

**The rest of the shared text is out of reach this way** *(reasoning)*. An ordinary next passage *begins* with three old lines and goes on with new ones. Its text would lie in two pieces, and every reader wants one piece. Joining them means copying.

### A simpler form than the comment's

**A passage inside is always the end of the text before it.** Both cutters join a passage's lines with one line feed and trim the blanks at both ends *(code: `chunkLines` in `chunker.zig`, the same step in `chunker_md.zig`)*. If two passages end at the same line, the later one's text is the tail of the earlier one's. *Worked again:* with the cutter's loop written anew from the comment at the head of `chunker.zig`, on 20,000 invented files with blanks, Tamil and emoji, it was so in 28,142 cases of 28,142.

It follows, if the count confirms it on real indexes:

- **One mark is enough:** "the text is the last *L* bytes of the text before it, in the same file". *L* is stored already. The record's flags have free bits. So the extra cost is near 0 bytes, and there is no pointer that could point wrongly far.
- **A third passage inside a second needs no rule of its own.** The second's text is already a piece of the first's.
- **Line ends like CR LF do not stand in the way.** Both passages were joined with a line feed. They matter between a passage and its *source*, and that is another part of the format.
- Two kinds of damage are left to refuse instead of seven: a mark on a file's first passage, and a length greater than the text before it.

The comment's own warning stays: **compare the bytes when writing, and store the text whole if they differ.**

### Its toy, worked again

Seven invented records in the comment's words: a text in English, Tamil and emoji; two passages that are its tail and the tail of that tail; the same words with other rights; the same with CR LF; another file and its tail. An encoder and a decoder were written from the description, not from its code, which it does not show.

| | The comment | Worked again |
| --- | --- | --- |
| Pointers made | 3 | **3:** both tails point at the first full text, the last at its own file's |
| Records equal after decoding, all fields and bytes | 7 of 7 | **7 of 7** |
| Damaged pointers refused: at itself; at a pointer; at other rights; at another file; offset below 0; offset past the end; longer than what is left | 7 | **7 of 7** |
| The simpler form (one mark) | | 3 marks, 7 of 7 equal, 3 damaged ones refused |

**It agrees.** What it shows: the idea can be written down without loss, and a decoder can refuse those seven. What it cannot show: size, speed, anything about our files. **And one thing it hides:** a well-formed pointer to the *wrong* words is accepted by both decoders. Only the writer's comparison prevents it.

Two of the seven records cannot come from a folder. All passages of one file have the same rights there, and none keeps a CR LF *(code: `apply.zig`, `chunker.zig`)*. Both can come through `import-json`, where the caller supplies lines and rights.

### What would have to hold in this engine

All from the code; nothing was built or timed.

| Question | Finding | |
| --- | --- | --- |
| Who reads a passage's text for an answer? | `search_knowledge` for each result, `read_chunk` once, `find` for each hit, its snippet and its removal of doubles, the file-name search for its passages, `collapse: exact`. Each takes one piece of memory from the opened record | **Holds today,** if the opening hands out the piece. None would change |
| `scan` | Reads the source, not passages | **Holds today** |
| `read_span`, `outline` | Rebuild the file from its passages' texts and the source's rest. From a passage inside they take the *length* only | **Holds today** |
| Does opening copy text? | No. A text is a piece of the mapped section, and lives as long as the handle | **Holds today.** A piece of a piece lives as long |
| The opening itself | One pass over all records, in order | **Would need** one more check for each record. Its time: **not known without a trial** |
| An update that changes one of two such passages | They are of one file. A changed file is cut again whole; an unchanged one hands on its old records. Every update writes the whole section | **Holds today.** The writer would compare again |
| Is an unchanged file noticed? | By place in memory and length of each text (`sameChunks`) | **Holds today,** as both sides come from the same opened section |
| `import-json` | Writes an older kind of record | **Holds today:** untouched, always whole |
| The checksum | One over the whole section, checked at opening | **Holds today** against damage. **Not against a writer's mistake** |
| Would the source's SHA-256 catch such a mistake? The comment counts on it | **No.** A passage inside gives no byte to the rebuilt file | **Would need** a test of its own: work out each passage's id again from the decoded text. The id is a digest over path, lines and text |
| An older library with a newer index | It refuses a mark in `MANIFEST` that it does not know, before reading any section (`UnsupportedFlags`) | **Would need** a new mark there; ten are in use. Then the refusal is clean, but **the index can no longer be opened by an older library** |
| A newer library with an older index | Each earlier step kept its reader | **Would need** the same again |
| Peak memory, bytes written, two generations kept | | **Not known without a trial.** With two generations both sides of the share double |

### The count, if it is made

**We find nothing against it, and little that it would settle.** It is a program that only reads. It was **not run here.**

**On what:** the eight sets of the table above, made again from S6-T75's seed, and `docs/` as it stood then. As controls the code files and both generators, which have no such passage.

**What it would count,** for each set:

1. Passages inside; of them, those whose text is byte for byte the tail of the text before; those that are a piece but not the tail; those that are neither. Also passages that add only blank lines (6 on `docs/`), which may qualify too.
2. The size of the documents section and of the whole folder, written three ways: as today, with the comment's pointer, with the one mark. Decoded again, every field equal, every id worked out anew.
3. The same with the file-name channel on, and with two generations.
4. Beside it, block compression of the same section's text with what Python has. [B](../../index-size.md#b-the-source-section-stored-once-block-compressed) was measured on the *source*, before A′, at 373 µs to open one block of 64 KiB. On the documents section nobody has measured it. It would save more, and each result would pay for it.
5. **What is missing today:** the same count as a small program that a person can run over a folder of their own, printing counts and no text.

**What ends the idea** *(a proposal)*: under 5 % of the index on every folder that someone really has; or one byte more on a control; or one passage that does not come back equal.

**What carries it to a design:** 10 % or more on a real folder, with everything equal. Then a page of design before any code, as the comment asks.

**What we expect:** on `docs/`, the only real text here, it ends at 4.25 %. The comment says itself that 4 % alone is no reason. So part 5 decides, not parts 1 to 4. There is one other door *(reasoning)*: if the documents record has to change for another reason, this could ride along for one mark. Alone it hardly earns a step that no older library can follow.

## Point 2: an offer checked with unknowns

**The words.** An *offer* is one thing sold by one store at one price. A *witness* is an offer that proves the answer is yes. A figure is *old* if it was seen longer ago than the shop allows. A *part* is one of the places that were to be searched.

### What it says of our page

"Its proposed stock_seen-only sequence" is the way in [What the engine can say](2026-12-25-an-eighth-comment-answered.md#what-the-engine-can-say) of the eighth's answer: ask for North, fits, below 150, in stock, stock freshly seen; a hit is yes. If none, ask the same store, fit and price with an old or missing stock figure; a hit is unknown. Otherwise no.

| It says | Answer |
| --- | --- |
| S8-T32 names an old yes, a witness beside an old offer, an old price and a missing stock figure | **Right.** They are its four gaps |
| The way holds only if everything asked before the stock is fresh and known | **Right, and read rightly.** Our page named the old price as a gap and then gave a way that does not close it |
| An old price of 160 may be 140 now, and dropping the offer gives a false "no" | **Right** *(worked again)*. **There is a second fault that it does not name:** an old price of 129, with fresh stock, gives a false **"yes"** in our first step |
| A fresh offer that does not fit must not give "unknown" only because its price is old | **Right.** Our way does not do that; a careless mend of it would |
| Don't use a filter on a number to drop an unknown or old value | **Agree** |

### Its rule, worked again

*The rule:* **yes** if one offer has all four conditions true. Otherwise **unknown** if a part is missing, or if one offer has no condition that is false. Otherwise **no**.

It was checked as follows. One function has the rule. Another knows no rule: it writes out every way in which the unknowns could turn out, asks each plainly whether there is a good offer, and says "unknown" if the ways disagree. The comment's line of code was not used.

| | The comment | Worked again | Of what |
| --- | ---: | ---: | --- |
| States of one offer | 81 | 81 | Four conditions, each true, false or unknown: 3⁴ |
| States | 13,122 | 13,122 | Two offers in order, and a part missing or not: 81 × 81 × 2 |
| Completions | 196,608 | 196,608 | Every unknown made true or false: 65,536 for the pairs. Once without a missing part; twice with one, as it holds a good offer or none |
| Disagreements | 0 | **0** | 322 states are yes, 4,225 no, 8,575 unknown |

**It agrees.** With no offer and with one there is no disagreement either. For more than two the rule asks about each offer alone, so nothing new can come *(reasoning)*.

### Against the cases and the wrong rules

| Case | Right | The comment's rule | Our way of 25 December |
| --- | --- | --- | --- |
| The eighth's cases 1 to 5 (case 3 with either old figure) | no, yes, unknown, unknown, yes | all right | all right |
| A witness beside a fitting offer with old stock | yes | yes | yes |
| **Old price 160, the rest true** | unknown | unknown | **no** |
| **Old price 129, the rest true** | unknown | unknown | **yes** |
| No stock figure | unknown | unknown | unknown |
| **No price at all** | unknown | unknown | **no** |
| Fresh and does not fit, its own price old, all searched | no | no | no |
| Old stock, but a fresh price of 179 | no | no | no |
| Witness, beside it an old offer, a part missing | yes, not all searched | yes | yes |

*(worked again)*

**Twelve wrong rules** were tried on it: the kinds that the eighth's answer names and two new ones. Each errs somewhere among the 13,122 states, and each is caught by a case of this table. Three pass the eighth's five cases:

| Wrong rule | Errs in | Caught by |
| --- | ---: | --- |
| An old price drops the offer | 1,104 | The old price |
| Any unknown gives "unknown", even on an offer that is out already | 4,000 | The offer that does not fit |
| "Unknown" although there is a witness | 60 | The witness beside an old offer |

**So the comment's three named cases are just the three that were missing.** The last wrong rule errs in 60 states of 13,122: cases picked by chance would hardly meet it.

### What the rule assumes

- **A closed list.** What was to be searched is known, and so is whether a part is missing. A store that nobody listed is not "missing".
- **One view.** All values of an offer belong together, read from one state of the index.
- **Each unknown may turn out either way, by itself.** A shop that knows more ("prices never halve in a day") could say "no" more often. The rule is then too careful, not wrong.
- **"Fits" is a yes or no on the offer.** In a real shop it is a relation of two things ([VQ-346](../open-questions.md#questions-of-the-design)).
- **It asks "is there one?"** It says nothing of a whole list or of the best price. It does not say that a store tells the truth. The comment says both.

### What it asks of a host

The engine has none of this today; what follows is about the design, and was not tried. A filter there passes a record or not, and a missing value fails it. There is no "or" between filters ([SPEC-PLAN-14](../spec/04-plan.md)). So a host has two ways *(reasoning)*:

1. **Many narrow questions.** Price and stock can each be good and fresh, old, or missing. That is nine questions on one handle: one for "yes" and eight for "unknown". If store and fit can be unknown too, there are 36.
2. **One wide question.** Filter only by what is always known, and read the values of each hit. That is simpler, but it holds only if the list comes back whole.

The comment names a third: the host writes one value that says "price known, old or missing", and one for the stock. It shortens the first way, but old turns up with time, and then the value must be written again.

It asks for tests at steps D2 and E2, on small invented data, with a judge that does not use the rule. **Agree,** and it is what VQ-376 (a) proposes. It also wants ranking, truth of an offer, completeness and origin reported apart, and no change to WANDS. **Agree.**

**What is proposed:** that VQ-376's rows, if they come, use the wider rule, and that the three named cases and the old price *below* the bound be among them. No row, vector or test is added here.

## Point 3: what comes first

**The words.** The engine has five *doors*: C, Dart, `serve`, `mcp` and the command line. One tool has 157 questions, asks each at every door that can carry it, and compares the answers ([S9-T20](../../tasks/S9-T20.md)).

| It says | Answer | Where |
| --- | --- | --- |
| S9-T23 and S9-T24 harden tools and change nothing in the product | **Right** | Their "Files changed" |
| 806 known differences | **Right.** 806 *places*, in 67 of 157 questions. The two tasks found none new and none gone | [S9-T23](../../tasks/S9-T23.md#the-list-of-known-differences) |
| They are no proof that the doors agree | **Right.** They prove that the doors differ just as they did | |
| Don't clear the list away | **Agree.** Nobody has proposed it | |

**What the 806 are** *(counted in `tests/cross_door_known.jsonl`)*. One entry for each place in an answer where a door differs from `serve` (783) or from C (23). 589 are something a door leaves out, 126 something it adds, 91 another value, type or length. By door: command line 295, Dart 229, C 189, `mcp` 93. **They are far fewer causes than entries:** a result list of five gives the same difference five times. There are 86 different pairs of a member and a kind of difference.

**Does anything sort them by meaning today? No.** An entry says where and how, not what it means for a caller. S9-T20's report has them in 17 groups [by cause](../../tasks/S9-T20.md#the-differences-on-this-main), D1 to D17, and says of a few that they tell a caller less or break a contract. That is most of the work. But the list does not carry the groups, and a new entry gets none.

**What a first look shows:**

| Meaning for a caller | Examples | Entries |
| --- | --- | --- |
| **What was not searched** (the comment has no such kind) | C, Dart and the command line do not say `pending_files` or `truncated` in a search by content | 101 (9 of them `mcp`'s, where it refuses the whole question) |
| **Citation** | They leave out `root_id` and `section_path` of each result | 270 |
| **Error** | No code, or a refusal here and an answer there: 101 results are refused by all but the command line | 43 for the code alone |
| **What the answer means** | No number of results given: Dart and the command line take 10, `serve` and `mcp` 5 | few |
| **Scope** | `mcp` refuses rights that the other doors take. By design | few |
| **Form** | Other words in an error, an echo of the question, the command line's own layout | the rest |

*(the numbers are counted by the name of the member; "few" and "the rest" are not counts, and the sorting is ours and not a ruling)*

So four left-out members make 371 of the 806, and they are the kinds that matter.

**What such a task would be** *(proposed; not done here)*:

1. A small table beside the list: for each question and member one group and one of the six meanings. The list itself stays as it is.
2. A test that every entry finds its place in the table. So a new difference must be given a meaning before it can be called known.
3. For each group of the first five kinds: wanted, or owed? What a contract says decides it; where none speaks, the maintainer does.
4. A sharper test for those that matter first. No door is mended in that task.

It needs no build of the engine and changes no answer. We would put it before step A0, which moves code behind all doors at once. **Five differences wait for the maintainer since 25 December** (S9-T20, rulings 17 to 19 and "Merge") and stood on no list of questions. They are now [VQ-378](../open-questions.md#questions-of-the-design).

**The rest, in one paragraph.** *No long run now:* agree; it is what we recommend in VQ-373 and VQ-375, and both are the maintainer's. *The choice bound before a judging seed:* agree; the task is owed and not filed, and [the eighth's table](2026-12-25-an-eighth-comment-answered.md#a-what-binds-the-choice) is where it starts. Filing it is the orchestrator's. VQ-371 and VQ-374 must be answered first, by the maintainer. *All registered plain rivals:* agree; the eighth's answer asked for that, so here the comment has come to us. *"Floor" and "oracle", and that a simulator cannot be wrong about an answer:* the comment accepts both corrections. *Local storage, evidence and figures from a real device first:* agree; it is [the design's order](../design/order.md#what-i-would-do-first).

## What this agreement is worth

The comment's author and this page's may be models of one kind. If they are, that we agree is worth little. The quoted places, the arithmetic and the two toys are worth more, since anyone can do them again. That the two enumerations agree is worth something, because ours was written without the rule in it.

**Not checked:** the comment's own two runs; the Lucene page; the run on GitHub that it names (the orchestrator read it, we did not); whether it read the pages whole.

**Least certain:** that a passage inside is always the tail of the one before. It rests on reading both cutters and on trying the plain one's loop, not on an index. For Markdown with fenced blocks it rests on reading alone, and on S6-T75's finding that such passages end where the one before ended. And the marks of 5 % and 10 %, which are a judgement.
