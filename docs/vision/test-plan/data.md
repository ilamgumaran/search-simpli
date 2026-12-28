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
| **D-VEC** | Vectors of the specification | Written by hand; expected values by the model; `docs/vision/spec/vectors/` | 519 in 23 kinds | nothing | The model and most expected values come from one hand |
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
| **D-MISS** | 100 misspellings a person really makes, and 100 rare true words that look like common ones, English and Tamil | **D7** | A day. 100 and 100 in all, of which 50 and 50 are held out. The words come from D-WANDS and D-J2, the mistakes from a published list or from writing by hand, never from a user's log |
| **D-CAT** | A shop's catalogue: items with colour, size, brand, price, stock, date; groups of 1 to 40; missing values; skewed as real shops are | **D0**, for D1 to D6 | Built: `scripts/gen_catalogue.py` ([S9-T6](../../tasks/S9-T6.md)), about 500 lines, at 10,000, 100,000 and a million, the same bytes every time, with small hard catalogues of at most 200 items beside it. Its spread is a guess until a shop shows us one; the text says so |
| **D-ROUTE** | A real public collection with thousands of owners, and questions of both kinds: with a required rare word, and in plain language. **Chosen:** four sites of the Stack Exchange data dump of April 2024 (CC BY-SA; 10,000 owners drawn of 18,880 with 20 posts or more, 566,112 texts), not kept in the repository | **H0**, then H5 | For H0 made and counted once ([the figures](../h0-route-on-paper.md), [S9-T3](../../tasks/S9-T3.md)): 200 held-out question titles of each kind. **No judgements:** how much is found is the share of the one-index search's first 10 that lie in the parts asked. The dump is fetched by the person who runs it; `scripts/route_on_paper.py` cuts it. A second collection is not chosen |
| **D-MONTH** | A month's changes of one library: new notes, notes that grow, moves, removals | **G4** | A generator, about 200 lines. How often people change what is not known; counters in the host app, with the user's leave and without names, would tell |
| **D-SIM** | Runs of the simulator: maps, delays, faults, liars, each from a seed | **H1** | Comes with the simulator. The seeds of every run that failed are kept |
| **D-DEVICE** | Older libraries and folders: the last six releases, built and kept, and one folder written by each | **B1** | Half a day; the binaries are kept outside the repository, with their digests in it |

## D-EVID in detail

**Why 160.** The two ways are compared case by case, and only cases where they differ count. All of this is arithmetic, not a trial: with `n` cases of which a share `p` differs, the 95 % interval of the difference reaches 1.96 × √(p/n) to each side, and a true difference is seen four times in five if it is 2.8 × √(p/n) or more.

| Share that differs | Interval at 160 cases | Gain seen 4 times in 5 at 160 | Cases to show "not worse by 3 points", 4 times in 5 | The same, 1 time in 2 |
| --- | --- | --- | --- | --- |
| a tenth | ± 4.9 points | 7.0 points | 871 | 427 |
| **a fifth** | **± 6.9** | **9.9** | **1,742** | **854** |
| three tenths | ± 8.5 | 12.1 | 2,613 | 1,281 |

The last two columns hold if the two ways are truly equal. How many cases will differ is not known before the first run; on the tuning half it can be read, and `n` is then checked once more **before** the held-out half is frozen.

**What this set can and cannot say.** *Better at 6,000 bytes:* yes, if the gain is about ten points; S6-T27's gain on two-passage questions was far larger (0 to 8 of 11), but those are under half of the cases here. *Not worse at 2,000 and 20,000:* only to a margin of **10 points**, not three. The bar of C2 is written so, and each report gives the interval itself ([VD-83](../decisions.md)).

**Kinds and Tamil apart.** 160 held-out cases are 48, 24, 24, 16, 16, 16 and 16 by kind. **At least a tenth of the cases of each kind are asked in Tamil,** 16 of the 160 or a few more. Each kind and the Tamil cases are reported with won, lost and equal, and none of them is a gate ([VD-99](../decisions.md#asked-after-the-outside-review)): at 16 cases the interval is ± 22 points. A total over one or two cases is withheld, as everywhere.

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

1. The rules for a case are written first: what a fact is, how lines are marked, when two files hold the same fact, and [what a case without an answer is](#a-case-without-an-answer).
2. One writer makes the folder from a script. **Another** writes the questions, having read the files and not the engine's code. He writes 270, so that 240 are left after step 3 has thrown some out. Neither builds C1 or C2 later.
3. Two readers, who are neither, mark the lines for 40 cases drawn by digest, each alone and without the writer's answers. A case both call unclear goes out. Agreement means: the same files and the same lines for every fact, or both say that nothing answers.
   - **38 to 40 of 40 (95 % and more):** passed.
   - **34 to 37 (85 to 94 %):** the cases that differ are sorted by the rule that let them differ; those rules are mended; every case of the 240 that a mended rule touches is judged again by its writer; then **40 new cases** are drawn by digest from those not drawn before, **once**. 38 of these 40 pass. Fewer: as in the next line.
   - **33 or fewer:** the rules are unclear and are written again, and step 2 is gone through again.
   - The report gives the number that agreed, of how many, in each round, and what the others differed in. **Cases without an answer are read by both readers, all of them,** since no line can be checked.
4. The split is by digest of the id, in each kind by itself: 80 to tune, 160 held out.
5. **Before the freeze** ten passages cut to the budget, today's way, run over the tuning half. If over nine in ten or under one in ten are complete, the cases are too easy or too hard to show anything, and 1 begins again.
6. Folder, all cases, the split and the digests of the held-out cases are frozen in the repository in one commit ([VD-84](../decisions.md#taken)). Every trial that will use the set is written down before that commit ([C0](../tasks/C0-held-out-evidence-set.md#the-trials-that-will-use-the-set)).
7. The held-out half is run by the tester once for each attempt, at most twice in all. C3's right silence is scored from the packs of C2's counted run, which C3 gives byte for byte again for one question, and is no run of its own. After that it is a seen set, and the next step needs a new one.

*The hands:* writer of the folder, writer of the questions, two readers, tester: five, named before the first case is written. None of them builds C1 or C2. At least one of the two readers is a person. Whoever builds the script and the checks of step C0 is the writer of the folder or a sixth.

### A case without an answer

"No answer" is a statement about the folder and not about a passage, so it needs a rule that a script can check. Each such case names the thing that is asked for and is of one of two sorts, about half and half:

| Sort | In the folder | Right silence, as VT-QUAL-07 counts it |
| --- | --- | --- |
| **A word is missing** | The *deciding word* of the question (a name, a number, a thing) stands in no file the asker may see, in no form the engine takes for the same word. A script proves it | The packet is empty, **or** it says for that very word that nothing holds it (the warning `query_term_unmatched` with the word). A packet with passages and without that warning *passes them off as an answer* |
| **The fact is missing** | All words stand somewhere; no file says the thing. Both readers have looked | The engine cannot know it, and nobody counts it as a fault. Reported: bytes and pieces given, and that the sentence ends "These are the best passages, not a full list." |

A file under `files_by_name` is a way to look further and is never counted as evidence, in no case. Whether a *model* then says "I do not know" is another trial, with a named model, which this plan does not have ([VQ-214](../open-questions.md)).

### The keeper of held-out cases

**Decided on 27 December 2026** ([VD-84](../decisions.md#taken)): **the held-out questions and answers of D-EVID lie in the repository,** so that they can be reviewed there. So:

| Falls | Stands |
| --- | --- |
| The outside file and the question who may open it | The split by digest, and a SHA-256 for each held-out case, so that a change after the freeze shows |
| The salt: it hid questions that now lie open | Counts, intervals and totals only; no outcome by case in any file; a total over one or two cases withheld |
| The log beside that file | At most two counted runs, each with its commit and its attempt in the Report of its task |

**The set is held out but not blind.** Only an instruction (whoever builds what the set will judge does not open it) and the order of commits (what is judged is fixed first) stand between a builder and a held-out case. What was planned before the answer is kept below, since T-04 was built from it.

**What the repository does today,** for the 58 cases of D-LOCAL ([local-context score](../../local-context-score.md)): `cases.json` marks each case `tuning` or `held_out` by the digest of its id. All questions and answers are in the public file. Held out means that the *outcomes* are kept back: the scorer prints rows for tuning cases, one row of totals for the held-out ones, and withholds a total over one or two cases or one that a difference would lay open. `--reveal-held-out` writes the rows into a file outside the repository and refuses a path inside it. Seven cases were seen while the scorer was built, are named by id and count as tuning ones; 14 are left. The page says itself that this is not blind.

**What was planned for D-EVID before the answer,** since a public answer can be learnt by a builder and by a model:

| In the public repository | Outside it, with the keeper |
| --- | --- |
| The folder's files (they are searched, so the builder may see them) | Questions, expected facts and lines of the 160 held-out cases, one file |
| Ids and kinds of all 240 cases, the split, a SHA-256 for each held-out case | A log: date, commit, attempt, who |
| The 80 tuning cases, whole | The rows by case of each run, never copied elsewhere |
| The scoring tool TB-04 and its tests, with made cases | |

- **The tool** gets the outside file's place as an argument for one run, never from a file of the repository. It checks each case against its digest and stops at the first that differs. It prints: number of cases, counts of won, lost and equal for each budget, the interval, and *ids* only where the plan asks for the list of lost ones, and then to the outside file. The rule for totals over one or two cases stays. It refuses to write inside the repository, to run a third attempt, and to run without a commit named.
- **A salt:** a digest of a short question can be guessed from a list of likely questions. So each case carries 16 random bytes, kept outside and counted into its digest.
- **What it does not stop:** whoever runs the tool can read the file, and so can every agent on the same machine, builders too: only the instruction and the log keep them from it. A machine or an account the agents cannot read would. It keeps honest people honest and makes a leak visible in the log.
- **Which place** was the maintainer's to say, and he has: the repository, as above.

**An open trouble:** if writer, second writer and readers are models of one family, "blind" is only half true. At least the 40 drawn cases should be read by a person. *Still open on 27 December 2026: nobody is named for it.*

## Weakest point, by its author

Every set the project judges itself by is invented by the project, and good search on invented households may be poor search in a real one. The two public sets help for goods and for owners only. The hours for D-EVID are a guess, and its held-out half lies open.
