# Data: texts, questions, judgements

**Status: Proposed.** What stands under *Exists* is in the repository and was looked at, not run. What stands under *Missing* has not been begun.

## Rules for all of it

- **Invented or openly licensed.** This repository is public. No text of a real household, no name of a real person, no path of a user's device.
- **Made by a tracked script from a seed**, or kept whole with its licence. A set made by a script in somebody's scratch folder does not exist.
- **Held out by a rule before anyone looks**, for example by a digest of the case's id. Of held-out cases only ids and totals are published; a total over one or two cases is withheld, as `local_context_score.py` does already.
- **What a zero shows.** No failure in 100 cases still allows a true rate of about 3 %; in 10,000 cases, of about 0.03 %.

## Exists

| Name | What | Made by | Size | Held out | Limits |
| --- | --- | --- | --- | --- | --- |
| **D-VEC** | Vectors of the specification | Written by hand; expected values by the model; `docs/vision/spec/vectors/` | 298 in 17 kinds | nothing | None for part 13. The model and most expected values come from one hand |
| **D-CUT** | Goldens of the two cutters | `gen_chunk_golden.py`, `gen_chunk_golden_md.py` | 56 files with 85 passages, 61 files with 233 | nothing | Written beside the code they test |
| **D-J2** | Household and school notes with questions, on two invented devices | `fixtures/j2/generate.py` | 290 questions, 95 of them graded | nothing | **No slice of paraphrases.** Looked at for months, so rules are fitted to it |
| **D-TEXT** | Mixed files with questions on file and passage | `gen_text_search_corpus.py`, seed 2211 | 270 files, 141,870 bytes; 181 questions | nothing | Very small files. No timing may be read from it |
| **D-LOCAL** | A boat club and a family, for facts inside a byte budget | `gen_local_context_corpus.py`, seed 4417 | 198 paths, 58 cases | by digest of the id, a third or so | One builder wrote folder and cases: held out, **not blind**. Too few cases for C2 |
| **D-TIMING** | Invented words for times | `gen_timing_corpus.py` | any count; 1,000 to 100,000 used; 24,000 words | does not apply | Not like language: words spread too evenly |
| **D-PROSE** | English words with the frequencies of prose | `gen_prose_corpus.py` | any count; 12,000 and 24,000 used; median 160 words | does not apply | Frequencies are right, sentences are not |
| Tamil, heavy tail | The same for Tamil words, and for folders with a few huge files | `gen_tamil_timing_corpus.py`, `gen_heavy_tail_corpus.py` | any count; 10,000 | does not apply | Used beside D-TIMING, not named in the steps |
| **D-WANDS** | Products of a furniture shop with judged questions, public, MIT licence | Fetched by the person who runs it; prepared by `prepare_wands_smoke.py` | 42,994 products, 480 questions, 233,448 judgements | nothing yet; for D6 and D7 one half by digest | One shop, English, no prices worth the name. So far tried on 47 questions |

## Missing

| Name | What it must be | Needed by | What making it takes |
| --- | --- | --- | --- |
| **D-EVID** | The held-out evidence set, below | **C0**, for C2 and C3 | The largest piece of work in this file. By a guess, 10 to 20 minutes for each case written, checked and judged by a second reader: 40 to 80 hours of reading for 240 cases, for a person |
| **D-PHONE** | An index shaped like the phone's: 1,700 read files, 80,000 waiting entries, long path names | **A2, B1** | S6-T58 and later tasks each made one in a scratch folder. One such script has to be cleaned and tracked: about 200 lines. No real path in it |
| **D-PARA** | Questions that share no word with their answer, with the vectors of a named model | **C4** | 150 questions on D-LOCAL's and D-EVID's folders, half held out; a check by script that no word group is shared; vectors by the host app's model, kept as a file with the model's name and licence |
| **D-MISS** | 100 misspellings a person really makes, and 100 rare true words that look like common ones, English and Tamil | **D7** | A day. Half held out. The words come from D-WANDS and D-J2, the mistakes from a published list or from writing by hand, never from a user's log |
| **D-CAT** | A shop's catalogue: items with colour, size, brand, price, stock, date; groups of 1 to 40; missing values; skewed as real shops are | **D0**, for D1 to D6 | A generator, about 300 lines, at 10,000, 100,000 and a million. Its spread is a guess until a shop shows us one; the text says so |
| **D-ROUTE** | A real public collection with thousands of owners, and questions of both kinds: with a required rare word, and in plain language | **H0**, then H5 | Choosing it (licence, size, who the "owner" of a text is), and 200 questions of each kind with judgements for the best parts. Invented text will not do: how words gather at owners is what is measured. **No collection is chosen** |
| **D-MONTH** | A month's changes of one library: new notes, notes that grow, moves, removals | **G4** | A generator, about 200 lines. How often people change what is not known; counters in the host app, with the user's leave and without names, would tell |
| **D-SIM** | Runs of the simulator: maps, delays, faults, liars, each from a seed | **H1** | Comes with the simulator. The seeds of every run that failed are kept |
| **D-DEVICE** | Older libraries and folders: the last six releases, built and kept, and one folder written by each | **B1** | Half a day; the binaries are kept outside the repository, with their digests in it |

## D-EVID in detail

**Why 160.** The two ways are compared case by case. If they differ on a fifth of the cases, a gain of about ten points is seen four times in five with 160 cases (arithmetic, not a trial). To see five points would take four times as many. This also means that "not worse" at the other two budgets cannot be shown closer than about seven points to each side.

**What.** A new folder of 200 to 300 invented files, of a kind that neither J2 nor the boat club has, so that no rule is fitted to it: some long, some tables, some nearly alike, some out of date, some in Tamil, some that cannot be read, some hidden. 80 cases for tuning and 160 held out. By kind, in both halves alike:

| Kind | Share | Why |
| --- | --- | --- |
| Several facts that lie in different files | 30 % | Today's weakest kind, and the pack's reason to exist |
| Several facts in one long file | 15 % | Joined pieces |
| One fact, asked in the file's words | 15 % | Must not get worse |
| One fact, asked in other words | 10 % | Shows the limit of words alone |
| Two files that disagree, by date | 10 % | The newer one must be in the pack, and the older not hide it |
| Rows of a table or a log | 10 % | Line windows |
| **Nothing in the folder answers** | 10 % | Right silence |

**How.**

1. The rules for a case are written first: what a fact is, how lines are marked, when two files hold the same fact.
2. One writer makes the folder from a script. **Another** writes the questions, having read the files and not the engine's code.
3. Two readers, who are neither, mark the lines for 40 cases drawn by digest. Under 85 % agreement the rules are unclear and are written again.
4. The split is by digest of the id, in each kind by itself.
5. Folder, cases and split are frozen by digests in the repository. The held-out questions and answers are **not** in the public repository; only their digests are. Where they lie, and who may open them, the orchestrator decides and writes down.
6. The held-out half is run by the tester once for each attempt, at most twice in all. After that it is a seen set, and the next step needs a new one.

**An open trouble:** if writer, second writer and readers are models of one family, "blind" is only half true. At least the 40 drawn cases should be read by a person.

## Weakest point, by its author

Every set the project judges itself by is invented by the project, and good search on invented households may be poor search in a real one. The two public sets help for goods and for owners only. The hours for D-EVID are a guess, and point 5 needs a place outside this repository that does not exist yet.
