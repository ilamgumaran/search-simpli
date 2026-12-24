# H0: whom not to ask, counted on paper

**Status: a measurement, 24 Dec 2026**, task [S9-T3](../tasks/S9-T3.md). One run on one machine by one builder; no tester has repeated it yet. No network, no product code. It draws no conclusion about building one.

## The collection

The **Stack Exchange data dump of April 2024** (dated 2 April 2024 on the item's page), published by Stack Exchange, Inc., taken from [the item on archive.org](https://archive.org/details/stackexchange). Four of its sites: unix.stackexchange.com, serverfault.com, askubuntu.com, superuser.com.

**Licence.** The item's page says: "All user content contributed to the Stack Exchange network is cc-by-sa 4.0 licensed, intended to be shared and remixed." The dump's own `license.txt` says the content "is cc-wiki licensed" and links to **version 3.0** of the same licence. The two name different versions; both ask for attribution and share-alike.

**No text of the collection is in this repository,** and no name or user id. What stands here are totals, shares and spreads. The tests run on invented posts.

## What is counted

The posts are cut by owner into parts, and each part gets a card: a filter of the words it holds. Then:

- for a question **with a required word**, how many parts are left after the cards;
- for a question **without one**, how much of a full search's first 10 lies in the parts that are asked when only the likeliest 1, 5 or 20 % are;
- for two questions that the site's users **marked as duplicates**, whether the original's part is among those asked.

A question is asked by its **title alone**, though title and body together are its text as a post.

## Fixed before the run

| What | Figure or rule |
| --- | --- |
| A text | One post with an owner, of any type. A question's title and body; any other post's body |
| Body's marks | Every run `<...>` becomes a space, then character references are decoded |
| Words | The analyser of [the specification's reference model](spec/reference/model.py) |
| An owner | One user of one site, named by a digest. The same person on two sites is two owners. The Community account (user id -1) is no owner |
| The cut | Owners with at least 20 texts; 10,000 of them drawn by digest; at most 200 texts of each, drawn by digest |
| Parts | At 10,000 one owner a part; at 1,000 and 100 the same owners, dealt round in digest order, 10 and 100 to a part |
| Held-out questions | 5,000 question posts of the cut, drawn by digest and all taken out of the index |
| The two sets | From those, in the order drawn, 200 with a required word and 200 without |
| Required word | The title's word held by the fewest texts of the index (ties: the first), if 1 text at least holds it and 0.1 % of the texts at most. 0.01 % and 1 % are reported beside and decide nothing |
| A rarest word held by no text | The question is in neither set; it is counted by itself |
| Card | A filter of 9.6 bits a word with 7 hash functions. A word is *frequent* in a part if 2 of its texts or more hold it and 1 in 100 or more; no count below uses the frequent words |
| Exact set | The part's words themselves, counted beside the filter |
| Full search | BM25 over all texts of the index, k1 1.2, b 0.75, the word's weight of SPEC-SCORE-14, title and body one field, ties by the text's id |
| Way 1, *presence* | A part's score is the sum of the weights of the question's words its card says it holds. A word no text holds is left out |
| Way 2, *counts* | The sum of weight × ln(1 + texts of the part that hold the word), with the part's **true** counts. The design's card carries such counts for frequent words only, so way 2 shows what a fuller card could give and way 1 what the filter alone gives |
| Control | Parts in the order of their digests, whatever the question |
| Ties of parts | By a digest of the part's id |
| Asked 1, 5, 20 % | That share of the parts, rounded up |
| Duplicate pairs | Up to 1,000 marks (`LinkTypeId` 3, "Duplicate" in the dump's `readme.txt`) whose original is in the index, drawn by digest; each marked question's own post is taken out too |
| Spread | Bootstrap over questions, 10,000 draws, 95 %, seed 20261224 |
| Warning line | The median of the parts left at 1,000, for a required word at 0.1 %, is more than 500 |

To run it again, with the dump unpacked in a folder of one directory a site:

```
python3 scripts/route_on_paper.py --data <dump> --out <new folder outside the repository>
```

## How these owners are unlike people's own notes

The posts are written for strangers, on neighbouring topics (computers), often as answers to other people's questions; others edit them, so the owner is not the only writer; votes push bad text out of sight; there are few dates, lists, prices or half sentences. Many owners share the same words, so routing is probably harder than between households with different lives (a guess). The owners drawn are those with at least 20 posts, and parts of 10 or 100 owners are mixed by chance, which a person's own store is not.

## Figures

In the tables, a figure is followed by its 95 % spread in brackets.

### General

| Figure | Value |
| --- | --- |
| Posts, askubuntu.com | 945,111 |
| Posts, serverfault.com | 844,092 |
| Posts, superuser.com | 1,245,418 |
| Posts, unix.stackexchange.com | 593,538 |
| Owners with a post | 1,000,970 |
| Owners with enough texts | 18,880 |
| Owners drawn | 10,000 |
| Texts in the index | 566,112 |
| Different words | 601,192 |
| Held-out questions | 5,000 |
| of these, a title with no word | 0 |
| of these, with a title word held by no text | 131 |
| Duplicate marks that could be asked | 9,947 |
| Duplicate pairs asked | 1,000 |
| Words in a text, mean | 127.9 |
| Pairs whose original is in the full search's first 10 | 16.4 % (14.2 to 18.7) |
| Held-out questions with a required word at 1 in 10,000 | 699 |
| First 10 that lack the word, at 1 in 10,000 | 68.3 % (64.0 to 72.5) |
| Held-out questions with a required word at 1 in 1,000 | 2,303 |
| First 10 that lack the word, at 1 in 1,000 | 44.6 % (39.7 to 49.5) |
| Held-out questions with a required word at 1 in 100 | 4,528 |
| First 10 that lack the word, at 1 in 100 | 42.8 % (37.9 to 47.8) |

### Cards

| Figure | 100 parts | 1,000 parts | 10,000 parts |
| --- | --- | --- | --- |
| Texts in a part, median | 5,594 | 552 | 35 |
| Words on a card, median | 27,210 | 6,601 | 1,109 |
| Filter bytes, median | 32,653 | 7,922 | 1,331 |
| Filter bytes, all parts | 3,266,633 | 8,027,465 | 16,432,064 |
| Frequent words, median | 1,078 | 1,116 | 383 |

### Required word at 1 in 10,000

| Figure | 100 parts | 1,000 parts | 10,000 parts |
| --- | --- | --- | --- |
| Questions | 200 | 200 | 200 |
| Parts left, median | 14 (11 to 16) | 23.5 (21 to 26) | 114.5 (110 to 118) |
| Parts left, 90th percentile | 34 (31 to 38) | 49 (45 to 53) | 147 (137 to 149) |
| Exact set, median | 12 (10 to 15) | 13 (11 to 16) | 13 (11 to 16) |
| Exact set, 90th percentile | 34 (30 to 38) | 40 (35 to 43) | 41 (35 to 44) |
| Share of all texts in the parts left, mean | 16.1 % (14.4 to 17.7) | 2.8 % (2.6 to 3.1) | 1.3 % (1.2 to 1.3) |
| Filter's false alarms, mean | 1.0 % (0.8 to 1.1) | 1.0 % (1.0 to 1.1) | 1.0 % (1.0 to 1.0) |
| Holding parts ruled out by the filter | 0 | 0 | 0 |
| Holding parts ruled out by the exact set | 0 | 0 | 0 |

### Required word at 1 in 1,000

| Figure | 100 parts | 1,000 parts | 10,000 parts |
| --- | --- | --- | --- |
| Questions | 200 | 200 | 200 |
| Parts left, median | 70.5 (60 to 76.5) | 123.5 (97 to 148) | 223.5 (192.5 to 246) |
| Parts left, 90th percentile | 97 (94 to 98) | 295 (266 to 331) | 442 (381 to 472) |
| Exact set, median | 70.5 (59 to 76) | 113.5 (91 to 139) | 122 (93 to 145.5) |
| Exact set, 90th percentile | 97 (94 to 98) | 292 (247 to 325) | 341 (283 to 383) |
| Share of all texts in the parts left, mean | 60.6 % (56.3 to 64.9) | 14.3 % (12.8 to 15.8) | 3.3 % (3.0 to 3.6) |
| Filter's false alarms, mean | 1.0 % (0.7 to 1.4) | 1.0 % (1.0 to 1.1) | 1.0 % (1.0 to 1.0) |
| Holding parts ruled out by the filter | 0 | 0 | 0 |
| Holding parts ruled out by the exact set | 0 | 0 | 0 |

### Required word at 1 in 100

| Figure | 100 parts | 1,000 parts | 10,000 parts |
| --- | --- | --- | --- |
| Questions | 200 | 200 | 200 |
| Parts left, median | 98 (92.5 to 100) | 331.5 (228 to 436.5) | 478.5 (343.5 to 644.5) |
| Parts left, 90th percentile | 100 (100 to 100) | 912 (879 to 949) | 2,180 (1,961 to 2,523) |
| Exact set, median | 98 (92.5 to 100) | 325.5 (219 to 431) | 387.5 (255 to 553) |
| Exact set, 90th percentile | 100 (100 to 100) | 912 (875 to 946) | 2,099 (1,911 to 2,453) |
| Share of all texts in the parts left, mean | 78.8 % (74.5 to 82.9) | 41.6 % (37.1 to 46.2) | 12.2 % (10.5 to 14.0) |
| Filter's false alarms, mean | 1.0 % (0.6 to 1.6) | 1.0 % (0.9 to 1.1) | 1.0 % (1.0 to 1.0) |
| Holding parts ruled out by the filter | 0 | 0 | 0 |
| Holding parts ruled out by the exact set | 0 | 0 | 0 |

### No required word: first 10 found in the parts asked

| Figure | 100 parts | 1,000 parts | 10,000 parts |
| --- | --- | --- | --- |
| Presence, 1 %: found | 1.0 % (0.5 to 1.4) | 1.3 % (0.8 to 1.9) | 15.4 % (12.9 to 18.1) |
| Presence, 1 %: texts in them | 0.9 % (0.9 to 0.9) | 1.0 % (1.0 to 1.0) | 2.2 % (2.2 to 2.3) |
| Presence, 5 %: found | 5.0 % (4.0 to 6.0) | 7.4 % (6.2 to 8.6) | 51.2 % (47.2 to 55.3) |
| Presence, 5 %: texts in them | 4.9 % (4.9 to 4.9) | 5.1 % (5.1 to 5.2) | 10.3 % (10.1 to 10.5) |
| Presence, 20 %: found | 19.9 % (18.1 to 21.9) | 29.8 % (27.3 to 32.5) | 87.3 % (84.6 to 89.8) |
| Presence, 20 %: texts in them | 19.7 % (19.7 to 19.7) | 20.5 % (20.5 to 20.6) | 33.7 % (33.3 to 34.1) |
| Presence, exact set, 1 %: found | 1.0 % (0.5 to 1.4) | 1.3 % (0.8 to 1.9) | 16.3 % (13.8 to 18.9) |
| Presence, exact set, 1 %: texts in them | 0.9 % (0.9 to 0.9) | 1.0 % (1.0 to 1.0) | 2.3 % (2.2 to 2.3) |
| Presence, exact set, 5 %: found | 5.0 % (4.0 to 6.0) | 7.5 % (6.3 to 8.8) | 52.5 % (48.3 to 56.6) |
| Presence, exact set, 5 %: texts in them | 4.9 % (4.9 to 4.9) | 5.1 % (5.1 to 5.2) | 10.4 % (10.2 to 10.5) |
| Presence, exact set, 20 %: found | 19.9 % (18.1 to 21.8) | 30.0 % (27.4 to 32.7) | 88.2 % (85.5 to 90.7) |
| Presence, exact set, 20 %: texts in them | 19.7 % (19.7 to 19.7) | 20.5 % (20.5 to 20.6) | 33.9 % (33.5 to 34.3) |
| Counts, 1 %: found | 2.6 % (1.8 to 3.5) | 7.4 % (5.9 to 9.0) | 21.9 % (19.5 to 24.3) |
| Counts, 1 %: texts in them | 1.1 % (1.1 to 1.2) | 1.5 % (1.5 to 1.5) | 3.3 % (3.2 to 3.3) |
| Counts, 5 %: found | 9.1 % (7.6 to 10.7) | 20.9 % (18.7 to 23.1) | 45.3 % (42.3 to 48.2) |
| Counts, 5 %: texts in them | 5.7 % (5.6 to 5.7) | 6.9 % (6.8 to 6.9) | 14.8 % (14.6 to 14.9) |
| Counts, 20 %: found | 30.5 % (28.4 to 32.6) | 49.7 % (47.0 to 52.4) | 79.8 % (77.3 to 82.2) |
| Counts, 20 %: texts in them | 21.8 % (21.7 to 21.8) | 25.1 % (24.9 to 25.2) | 43.5 % (43.1 to 44.0) |
| Control, 1 %: found | 1.0 % (0.5 to 1.4) | 0.7 % (0.4 to 1.1) | 1.0 % (0.6 to 1.5) |
| Control, 1 %: texts in them | 0.9 % (0.9 to 0.9) | 0.9 % (0.9 to 0.9) | 0.9 % (0.9 to 0.9) |
| Control, 5 %: found | 4.9 % (3.9 to 5.9) | 5.3 % (4.3 to 6.4) | 5.6 % (4.5 to 6.7) |
| Control, 5 %: texts in them | 4.9 % (4.9 to 4.9) | 5.0 % (5.0 to 5.0) | 4.9 % (4.9 to 4.9) |
| Control, 20 %: found | 19.9 % (18.1 to 21.8) | 19.8 % (18.1 to 21.5) | 20.4 % (18.5 to 22.2) |
| Control, 20 %: texts in them | 19.7 % (19.7 to 19.7) | 19.8 % (19.8 to 19.8) | 20.0 % (20.0 to 20.0) |

### Duplicate pairs: the original's part asked

| Figure | 100 parts | 1,000 parts | 10,000 parts |
| --- | --- | --- | --- |
| Presence, 1 %: found | 1.1 % (0.5 to 1.8) | 3.3 % (2.2 to 4.4) | 13.6 % (11.5 to 15.8) |
| Presence, 1 %: texts in them | 0.9 % (0.9 to 0.9) | 1.0 % (1.0 to 1.0) | 2.1 % (2.0 to 2.1) |
| Presence, 5 %: found | 5.2 % (3.9 to 6.6) | 12.7 % (10.6 to 14.8) | 36.0 % (33.0 to 39.0) |
| Presence, 5 %: texts in them | 4.9 % (4.9 to 4.9) | 5.2 % (5.2 to 5.2) | 9.6 % (9.5 to 9.7) |
| Presence, 20 %: found | 19.7 % (17.2 to 22.2) | 37.2 % (34.2 to 40.2) | 66.7 % (63.8 to 69.6) |
| Presence, 20 %: texts in them | 19.8 % (19.7 to 19.8) | 20.6 % (20.6 to 20.6) | 32.3 % (32.1 to 32.5) |
| Presence, exact set, 1 %: found | 1.1 % (0.5 to 1.8) | 3.7 % (2.6 to 5.0) | 14.5 % (12.3 to 16.7) |
| Presence, exact set, 1 %: texts in them | 0.9 % (0.9 to 0.9) | 1.0 % (1.0 to 1.0) | 2.1 % (2.1 to 2.2) |
| Presence, exact set, 5 %: found | 5.6 % (4.2 to 7.1) | 12.9 % (10.9 to 15.0) | 37.2 % (34.2 to 40.2) |
| Presence, exact set, 5 %: texts in them | 4.9 % (4.9 to 4.9) | 5.2 % (5.2 to 5.2) | 9.8 % (9.7 to 9.9) |
| Presence, exact set, 20 %: found | 19.6 % (17.2 to 22.1) | 37.3 % (34.3 to 40.4) | 67.5 % (64.5 to 70.4) |
| Presence, exact set, 20 %: texts in them | 19.8 % (19.7 to 19.8) | 20.6 % (20.6 to 20.7) | 32.6 % (32.4 to 32.8) |
| Counts, 1 %: found | 1.7 % (0.9 to 2.5) | 4.4 % (3.2 to 5.7) | 14.7 % (12.5 to 17.0) |
| Counts, 1 %: texts in them | 1.1 % (1.1 to 1.1) | 1.5 % (1.4 to 1.5) | 3.2 % (3.2 to 3.2) |
| Counts, 5 %: found | 8.6 % (6.9 to 10.3) | 14.2 % (12.0 to 16.4) | 37.6 % (34.7 to 40.7) |
| Counts, 5 %: texts in them | 5.6 % (5.6 to 5.6) | 6.8 % (6.7 to 6.8) | 14.4 % (14.3 to 14.5) |
| Counts, 20 %: found | 28.2 % (25.4 to 31.0) | 39.7 % (36.6 to 42.7) | 68.9 % (66.1 to 71.8) |
| Counts, 20 %: texts in them | 21.5 % (21.5 to 21.5) | 24.8 % (24.7 to 24.8) | 42.5 % (42.3 to 42.7) |
| Control, 1 %: found | 0.7 % (0.2 to 1.3) | 0.7 % (0.2 to 1.3) | 1.0 % (0.4 to 1.7) |
| Control, 1 %: texts in them | 0.9 % (0.9 to 0.9) | 0.9 % (0.9 to 0.9) | 0.9 % (0.9 to 0.9) |
| Control, 5 %: found | 4.2 % (3.0 to 5.5) | 5.1 % (3.8 to 6.5) | 5.4 % (4.1 to 6.8) |
| Control, 5 %: texts in them | 4.9 % (4.9 to 4.9) | 5.0 % (5.0 to 5.0) | 4.9 % (4.9 to 4.9) |
| Control, 20 %: found | 17.6 % (15.3 to 20.0) | 27.4 % (24.7 to 30.2) | 17.3 % (15.0 to 19.7) |
| Control, 20 %: texts in them | 19.7 % (19.7 to 19.7) | 19.8 % (19.8 to 19.8) | 20.0 % (20.0 to 20.0) |

## The warning line

The draft's words: more than half the parts left at 1,000, for questions with a required word, means that cards are not worth building. **It is not crossed:** the median is 123.5 parts of 1,000 (97 to 148), at the 0.1 % rule. The 90th percentile is 295. At the 1 % rule, reported beside it, the median is 331.5 and the 90th percentile 912. It is a line and no bar.

## To be read with the figures

Plain facts of this run; where a reading is given it is the builder's and was not tested.

- **What skipping leaves out.** A part without the required word is skipped, and 44.6 % of the full search's first 10 do not hold that word (68.3 % at 0.01 %, 42.8 % at 1 %, each over the questions that have a required word at that rule). The asker demanded nothing: the rule reads a demand into a title.
- **Presence at 100 parts finds what the control finds** (19.9 % at 20 % of parts). Reading: nearly every part of some 5,600 texts holds each word of a question, so the parts tie and their digests decide.
- **The control is one fixed set of parts.** The spread is over questions only and does not include the choice of that set. It shows on the duplicate pairs, where the control at 20 % finds 17.3 % to 27.4 % at the three cuts: the originals gather at few owners (574 owners for 1,000 originals; the 10 with most hold 178).
- **The duplicate pairs** are marks by the site's users, asked by title alone; the full search itself has the original in its first 10 for 16.4 % of them.
- **One collection, one draw.** The owners, the questions and the parts were each drawn once. No tester has repeated the run.
