# Alternate terms as a table made once

**Status: Proposed research. Not judged, nothing adopted.** Written 31 December 2026 for [S8-T75](../../tasks/S8-T75.md) by Claude Opus 5.6. No question, grade or judging half was read. This page says what such tables are *like*, by count. Whether they help a search is not asked here; that is S8-T74's, by its own rules.

## In short

- **A table can be made in seconds** from the two small models that [HYP-8's bar](hyp-8-a-small-layer-of-meaning.md#out-of-reach-here) used, with nothing new fetched. For 10,000 words it takes 0.2 to 0.4 MB packed.
- **Most of what it holds is spelling, not meaning.** In the two ways that look at a word by itself, 69 to 97 of 100 pairs are forms or near spellings by rule, or two words that merely have a piece of spelling in common. On Tamil it is 96.
- **What is left is small and mixed.** In a sample of 200 pairs from the English table of the invented folder, 121 were like in meaning. 99 of those are forms or share a beginning, which needs no model. 22 are what a model adds (`bicycle` for `bike`, `find` for `search`).
- **It pairs some words with their opposites.** `borrow` and `lend` stand for each other, with nothing to show it.
- **The third way, a word with its company, gives topics and not alternates:** 4 of 200 were like in meaning.

## The models, and what they cannot do

Both are [S8-T40](../../tasks/S8-T40.md)'s, with the same files by digest, the same package and the network off: an English one (weights of 851 KB) and one for many languages (26 MB). **Neither has layers to run.** Each is a table: for every piece of a word, a short list of weights on itself and up to 15 pieces near it. A passage is the sum of its pieces' lists, dampened. So the three ways the task names come to this:

| Way | What the task asks | What it is with these models |
| --- | --- | --- |
| **a** | Each word encoded alone | The sum of its pieces' lists, dampened by the makers' arithmetic |
| **b** | The mean of its pieces' rows, no run of any layer | The same lists, not dampened. **So a and b are near relatives** |
| **c** | A word inside a few of its own passages, averaged | The mean of up to 8 windows of the word and 5 words on either side. **A window's list is the sum of its words': the word does not take a sense from its neighbours, they are only added to it** |

A model with layers might do better in way c. There is none here that this task may use, and none was fetched.

## How a table is made

Program: [alternates_table.py](../../../scripts/research/alternates_table.py) ([test](../../../tests/test_research_alternates_table.py)). All of this was fixed before the first table was seen.

- **Words:** those the engine's own splitter reads in the passages. Left out: words with a digit, of one letter or of mixed scripts, and words in more passages than the larger of 10 and a tenth of all. At most 10,000, those in most passages. The invented folder has 1,423 such words; the two other sets reach the limit.
- **Alternates:** the nearest words by cosine, at most 5, none under 0.4. The English model pairs words of one script only.
- **Format:** `word<TAB>alternate<TAB>strength`, the strength being the cosine.
- **Texts:** the repository's invented folder (454 passages), the Tamil set (253) and the commerce set (42,994 products), texts alone. The English model is not run on the Tamil set, which is outside its language.

## What the tables hold

Of the pairs, in per cent. *Engine form:* the engine already joins the two, by its key or its verb forms. *Same beginning:* at least 3 letters and 60 % of the shorter word. *Near:* within the engine's distance for near spellings. *Other script:* the alternate is written in another script. The rest is parted by whether the two words have a word piece in common. **The last column, with translations among *other script*, is about the most that could be meaning.**

| Texts, model | Way | Words with an alternate | Pairs | Alternates a covered word | Engine form | Same beginning | Near | Other script | Rest, a piece in common | Rest, none in common |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Invented, English | a | 565 of 1,423 (39.7 %) | 899 | 1.59 | 34.9 | 20.9 | 0.7 | 0.0 | 23.2 | **20.2** |
| Invented, English | b | 389 of 1,423 (27.3 %) | 502 | 1.29 | 53.8 | 25.5 | 0.4 | 0.0 | 11.6 | **8.8** |
| Invented, English | c | 1,386 of 1,423 (97.4 %) | 6,150 | 4.44 | 1.0 | 0.3 | 0.0 | 0.0 | 0.5 | **98.1** |
| Invented, many languages | a | 654 of 1,423 (46.0 %) | 1,210 | 1.85 | 23.3 | 15.8 | 0.4 | 9.6 | 29.3 | **21.7** |
| Invented, many languages | b | 542 of 1,423 (38.1 %) | 752 | 1.39 | 37.8 | 25.5 | 0.5 | 10.1 | 5.9 | **20.2** |
| Invented, many languages | c | 1,419 of 1,423 (99.7 %) | 6,333 | 4.46 | 0.8 | 0.3 | 0.0 | 0.0 | 0.6 | **98.3** |
| Tamil, many languages | a | 9,613 of 10,000 (96.1 %) | 44,752 | 4.66 | 1.9 | 36.5 | 2.3 | 1.0 | 55.0 | **3.3** |
| Tamil, many languages | b | 9,487 of 10,000 (94.9 %) | 43,097 | 4.54 | 2.4 | 41.0 | 2.3 | 0.8 | 50.8 | **2.7** |
| Tamil, many languages | c | 9,881 of 10,000 (98.8 %) | 40,617 | 4.11 | 0.4 | 3.4 | 0.2 | 3.4 | 3.6 | **89.0** |
| Commerce, English | a | 8,348 of 10,000 (83.5 %) | 30,428 | 3.64 | 15.7 | 41.6 | 0.8 | 0.0 | 31.4 | **10.6** |
| Commerce, English | b | 7,495 of 10,000 (75.0 %) | 24,227 | 3.23 | 16.9 | 42.8 | 0.8 | 0.0 | 36.7 | **2.8** |
| Commerce, English | c | 8,644 of 10,000 (86.4 %) | 32,666 | 3.78 | 10.3 | 12.8 | 0.5 | 0.0 | 20.2 | **56.3** |
| Commerce, many languages | a | 8,723 of 10,000 (87.2 %) | 33,547 | 3.85 | 12.4 | 36.5 | 0.7 | 0.0 | 34.8 | **15.6** |
| Commerce, many languages | b | 8,296 of 10,000 (83.0 %) | 29,187 | 3.52 | 15.6 | 47.0 | 0.5 | 0.0 | 22.0 | **14.9** |
| Commerce, many languages | c | 9,225 of 10,000 (92.2 %) | 37,475 | 4.06 | 7.0 | 11.2 | 0.4 | 0.0 | 18.0 | **63.4** |

- **On the invented folder only a quarter to a half of the words get any alternate** in ways a and b. The others are near nothing in the folder, and the table says so by leaving them out.
- **Tamil:** the model cuts a Tamil word into 2.8 pieces on average, and 9 words in 10 into two or more. Two words with a piece in common then look alike. The floor does not mend it: over 60 % of the pairs of ways a and b are at 0.7 or more.
- **Another script's writing of a word:** almost none. By a rough rule of like consonants, at most 38 pairs in any table. The three cross-script pairs marked *like* in the sample below are translations, not spellings.

## What the texts alone would have found

The rival costs no model: words that stand in the same passages, at least twice, ordered by [HYP-8's cosine](hyp-8-a-small-layer-of-meaning.md#a-words-that-stand-beside-it). The share of a table's pairs, in per cent, that stand among a word's first 5 or 30 such companions, or anywhere among them. The last column is over the pairs of no kind by rule.

| Texts, model | Way | First 5 | First 30 | At all | First 30, of the rest |
| --- | --- | ---: | ---: | ---: | ---: |
| Invented, English | a | 1.6 | 5.2 | 7.3 | 6.1 |
| Invented, English | b | 2.0 | 4.8 | 6.8 | 2.9 |
| Invented, English | c | 23.5 | 36.3 | 39.1 | 36.5 |
| Invented, many languages | a | 1.5 | 4.8 | 6.0 | 5.7 |
| Invented, many languages | b | 1.5 | 3.3 | 4.8 | 2.0 |
| Invented, many languages | c | 22.6 | 34.9 | 37.3 | 35.0 |
| Tamil, many languages | a | 1.0 | 2.1 | 2.9 | 0.8 |
| Tamil, many languages | b | 1.1 | 2.4 | 3.2 | 0.9 |
| Tamil, many languages | c | 3.7 | 6.9 | 8.2 | 6.6 |
| Commerce, English | a | 5.8 | 13.7 | 38.2 | 8.4 |
| Commerce, English | b | 7.1 | 15.9 | 39.3 | 9.6 |
| Commerce, English | c | 25.7 | 49.3 | 71.3 | 56.9 |
| Commerce, many languages | a | 4.7 | 11.2 | 33.7 | 6.2 |
| Commerce, many languages | b | 5.8 | 13.7 | 39.0 | 9.4 |
| Commerce, many languages | c | 22.8 | 44.4 | 66.9 | 49.1 |

**Ways a and b bring pairs that company does not; way c in part repeats it, from 7 in 100 of its pairs (Tamil) to 49 (commerce) within the first 30.** That the texts do not find a pair does not make it a good one: most such pairs in Tamil have a piece in common. Only standing together was compared, not words that *keep like company* (HYP-8's B).

## Like, opposite or unrelated

200 pairs from each of three tables of the invented folder, taken by the smallest digests, read by the author before the kinds were laid beside them. *Like:* the one could stand for the other in a question, forms of a word included. *Opposite:* an opposite or the other side of one act, or another member of a closed set (a day, a month, a number), where the one rules the other out. *Unrelated* is parted: the same topic but no stand-in, and nothing at all.

| Table | Like | Opposite (of these, closed sets) | Same topic, no stand-in | Nothing |
| --- | ---: | ---: | ---: | ---: |
| English, way a | **121** | 7 (2) | 18 | 54 |
| Many languages, way a | **93** | 5 (2) | 17 | 85 |
| English, way c | **4** | 6 (6) | 67 | 123 |

Way b was not sampled by itself: 97 in 100 of its English pairs are in way a's table. The 105 of way a's 200 that way b has too were 83 like, 2 opposite, 6 of the topic and 14 nothing.

**By kind, way a:**

| Kind by rule | English: like / opposite / topic / nothing | Many languages |
| --- | --- | --- |
| Engine form | 68 / 0 / 0 / 1 | 46 / 0 / 0 / 0 |
| Same beginning | 31 / 0 / 7 / 7 | 19 / 0 / 9 / 7 |
| Near spelling | 0 / 1 / 0 / 1 | 0 / 0 / 0 / 1 |
| Other script | none | 3 / 2 / 0 / 12 |
| Rest, a piece in common | **0 / 1 / 1 / 36** | **1 / 0 / 4 / 50** |
| Rest, none in common | **22 / 5 / 10 / 9** | **24 / 3 / 4 / 15** |

Examples, from the invented folder:

- **Like:** `bike` and `bicycle`, `search` and `find`, `lawn` and `yard`, `repaired` and `fix`, `manual` and `handbook`, `harbour` and `port`; across scripts `ten` and `பத்து`.
- **The other side:** `lending` and `borrowed`, `borrower` and `lending`; `thursdays` and `sundays`.
- **A shared piece and nothing else:** `clamps` and `sundays`, `drawers` and `thursdays`, `yyyy` and `windy`.
- **Way c:** `treasure` and `garden`, `password` and `fridge`, `monday` and `friday`.

**One cut follows from this, and it was seen afterwards.** Drop every pair of the rest that has a piece in common: 38 of 200 go in English and 55 in the other, with 1 like pair among the 93. What stays of the rest is like in 22 of 46 and 24 of 46, and opposite in 5 and 3. *This is read off the same pairs that suggested it.* It must be fixed as a way of its own before anything is measured with it.

**A higher floor removes the errors and the find together:** at 0.6 the English sample keeps 104 like and 5 opposite, with 16 others; at 0.8, 67 and 2, with 5 others. The opposites do not go before the likes do. **No floor can part them,** since a word and its opposite are near by the way such a model is taught.

## What it costs

On this machine, shared with other work, with the package; one run of each. *All seconds* is loading the model, the vectors and the nearest words. Peak memory is the whole process, and in brackets what it held with the texts read and no model yet. *As numbers* is arithmetic: 5 bytes a pair and 4 a word, without the words themselves. *A change:* 100 words taken as new, their vectors and their lists made against all, and how many old words' lists hold one of them.

| Texts, model | Way | All seconds | Peak MB (before the model) | KB plain | KB packed | KB as numbers | 100 new words | Old lists touched |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Invented, English | a | 0.3 | 115 (35) | 21 | 6 | 10 | 1 ms | 58 |
| Invented, English | b | 0.2 | 111 (35) | 12 | 4 | 8 | 1 ms | 31 |
| Invented, English | c | 0.3 | 140 (35) | 134 | 44 | 36 | 9 ms | 331 |
| Invented, many languages | a | 1.0 | 478 (35) | 29 | 9 | 12 | 3 ms | 57 |
| Invented, many languages | b | 0.8 | 432 (35) | 18 | 6 | 9 | 3 ms | 51 |
| Invented, many languages | c | 1.2 | 591 (35) | 144 | 46 | 37 | 37 ms | 356 |
| Tamil, many languages | a | 1.1 | 532 (49) | 2,798 | 342 | 264 | 18 ms | 405 |
| Tamil, many languages | b | 0.9 | 480 (49) | 2,674 | 317 | 255 | 18 ms | 432 |
| Tamil, many languages | c | 9.2 | 2,000 (49) | 2,574 | 441 | 243 | 375 ms | 385 |
| Commerce, English | a | 0.3 | 840 (788) | 911 | 214 | 192 | 5 ms | 321 |
| Commerce, English | b | 0.3 | 848 (788) | 769 | 175 | 161 | 6 ms | 224 |
| Commerce, English | c | 4.3 | 1,618 (787) | 1,006 | 276 | 203 | 139 ms | 355 |
| Commerce, many languages | a | 1.1 | 1,223 (799) | 998 | 239 | 208 | 19 ms | 274 |
| Commerce, many languages | b | 1.1 | 1,153 (788) | 886 | 200 | 186 | 18 ms | 306 |
| Commerce, many languages | c | 19.9 | 4,694 (788) | 1,122 | 317 | 227 | 700 ms | 363 |

- **The makers' package is not needed.** On the invented folder the standard library alone, by S8-T40's plain writing of the arithmetic, gave the same six tables to the last digit, in 0.02 to 3.8 seconds.
- **A changed vocabulary is cheap.** In ways a and b a word's vector does not hang on any other word, so a new word needs its own list and a place in the old lists it enters. The new lists equalled the table's in every run. In way c a changed file also moves the windows of the words in it, so the vectors of old words change too; **that was not measured.** A word that leaves the texts must leave every list, and a list cut at 5 must then be filled again.
- **Who may see the words.** A table made from files holds those files' words. A pair can show a word of a file the asker may not open. The same care is due as for [HYP-8's B](hyp-8-a-small-layer-of-meaning.md#harm-candidate-by-candidate): a table for each group of readers, or alternates checked against what the asker may see.

## What a phone would hold, and never run

- **Held:** the table alone, 0.2 to 0.4 MB packed for 10,000 words, or about 0.2 MB as numbers where the index has the words already.
- **Never run or held:** the model, its list of pieces, its package. A computer makes the table; the phone looks a word up.
- **The price:** a question's word that is not in the table has no alternate, and that is just the case where a model could help most: a word that stands in no file. **A table drawn from the files' own words cannot serve it.** The model itself could, and for these two it is small: 1.3 MB in all for the English one, and S8-T40 took about 0.1 ms for a question on the two small sets. So with models of this kind the table saves bytes and a part to maintain, more than it saves time.

## What this says and does not

- **A table from these models is mostly a second list of word forms.** The engine has forms already. If a table is tried, the engine's forms should be taken out first, so that it is measured for what it adds.
- **Of the ways, a is the one to measure,** with the cut above beside it. b is smaller and mostly inside a (73 to 97 in 100 of its pairs). c is no table of alternates.
- **For Tamil this model gives no table worth trying as it is.** On 253 texts 1,483 pairs of 44,752 in way a are neither by rule nor by a shared piece. They were not read, so nothing is said of how good they are.
- **Nothing here says that a search gets better.** HYP-8's bar found that the same two models, standing in for a missing word behind a fence, did not reach the gain asked (+0.0019 and +0.0074).

## Least certain

1. **The judgement is one reader's,** once, and the reader wrote the program. The line between *like* and *same topic* is soft. With 200 pairs, 22 like pairs that a model adds means some 7 to 16 in 100.
2. **The invented folder is small and written by a program.** It has templates and near copies, which feed way c and the texts-alone rival alike. The commerce and Tamil tables were counted and not read, so whether their rest is as good is unknown.
3. **The kinds are rules.** *Same beginning* takes `harrow` and `harrowdean` for forms. For Tamil, rules made of letters miss changes inside a word.
4. **The floor of 0.4, the 5 alternates, the 8 windows of 5 words** are one setting each. None was tuned and none was compared.
5. **The models are static.** What a model with layers would give in ways a and c is not known from this.
