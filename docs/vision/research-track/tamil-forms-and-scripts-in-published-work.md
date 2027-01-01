# Tamil word forms and scripts in search: what is published

*Written by a second session working for the maintainer, with two Opus 5.5 researchers; checked and placed by one Opus 5.6 agent, which wrote none of it, for [S8-T80](../../tasks/S8-T80.md), 31 December 2026.*

**Status: Proposed research, nothing adopted.** Every place the verifier changed is listed in the [Test](../../tasks/S8-T80.md#test-verifier-31-dec-2026).

One researcher covered word forms (stemming, analysers, joined words); the other covered scripts (Tamil in Latin letters, mixed Tamil–English text, library defaults). Searches and fetches carried only general terms and the names of published works.

**How to read the marks.**
- *(published)*: seen in the source named.
- *(arithmetic)*: worked out from published figures.
- *(reasoning)*: a conclusion of the writer, or of the verifier where it says so, that no source states.
- **[check]**: known only through a search summary, second hand, or not confirmed by the verifier.
- *(verifier)*: added by the verifier. In the tables below, "I" and "we" are the second session.

**Three warnings.** The handed-in page said that no published search figure for Tamil exists; that is not so, and lines 1, 4 and 6 below are changed. The figures for adding a transliteration (0.4569 and its neighbours) belong to a neural retriever and not to word search. F14's four MAP values could not be opened by the verifier.

**Words used here.**
- *Form*: one written shape of a word, with its endings, such as a plural or a case.
- *Stemmer*: rules that cut endings, so that several forms meet in one *stem*.
- *Over-stemming*: unlike words cut to the same stem.
- *Joined words (sandhi)*: two words written as one, or a word whose last letter changes with the next word.
- *Script*: Tamil letters or Latin letters.
- *Romanised*: Tamil typed in Latin letters.
- *Code-mixed*: Tamil and English words in one sentence.
- *Exact match*: a match by the question's own form, in its own script.

## In short

1. **Published search figures for Tamil exist, but only one source compares ways of matching words.** On 900 judged Tamil questions over 488 passages, BM25 on whole words has nDCG@10 0.680, and on pieces of 3 and 4 letters of each word 0.863 *(published, V1: one author's own account of November 2026, not peer reviewed)*. One reviewed paper searches through a Tamil analyser, without a run that leaves it out (V2). **Not found: any comparison of a Tamil stemmer, an analyser, first-n-letters or a splitter of joined words with plain words in search** (nor for Malayalam, Telugu or Kannada). *(verifier; this line said that no figure existed)*
2. **Likely reason for so little** *(reasoning)*: FIRE's data page lists no Tamil relevance judgements in any year 2008–2012; Bengali, Hindi, Marathi, English, Gujarati and Odia have them in some year *(published)*.
3. **Tools exist, measured word by word only:** Snowball's Tamil stemmer (rules, 438 lines, about 3 forms per stem), ThamizhiMorph (about 0.5 MB, 84.7 % treebank coverage), light stemmers (78–87 %) *(published)*.
4. **On Marathi, the nearest reviewed comparison of these ways,** first-4-letters (+38.3 %) and 4-grams (+35.8 %) came close to an aggressive stemmer (+41.6 % MAP); a light stemmer +13.9 % *(published)*. Neither of the first two needs a model. Marathi is not a Dravidian language.
5. **Joined-word splitting has no Dravidian search result;** on Marathi and Hindi it gives +7.1 % and +2.4 % MAP under BM25 *(arithmetic, on four values the verifier could not open)* **[check]**, not the +28 % headline *(published)*.
6. **Judged search sets for Tamil in Latin letters exist, but not from a shared task:** S12's own (138 Tamil questions, each also romanised), and V4 (1,217 romanised and 1,217 mixed questions over 12,200 passages) *(published by their makers; verifier)*. Every FIRE mixed-script *ad hoc search* task 2013–2016 was Hindi; Tamil was only in word-level language labelling.
7. **One Dec 2026 preprint** (S12, pooled over Tamil, Telugu and Hindi): **BM25** falls from nDCG@10 0.320 on the native script to 0.007 on romanised questions. For **BGE-M3, a neural retriever of 568 M parameters**, which can read Latin letters, replacing the question by rule made it worse (0.0895 against 0.4271), and adding the transliteration beside the original and fusing helped (0.4569) *(published)*. **The paper gives no figure for word search with a transliteration added.**
8. **Romanised Tamil is spelled many ways:** 2.7 Latin spellings per word (Dakshina); a learned model gets it right first time 64–68 % (39 % on foreign names) *(published)*.
9. **Code-mixed Tamil–English:** shared tasks for sentiment (and word labelling) only; none for search. V4 holds mixed questions outside any shared task.
10. **Exact form first:** Lucene's Tamil analyser, Tantivy and Elasticsearch stemmers *replace* the word; storing the original beside it, or discounted variants (English: recall +8.24 %, rank-weighted measure −4.82 %), keeps it *(published)*.
11. **Fits a phone with no model:** Snowball rules, first-n-letters or n-grams, Unicode Tamil–Latin rules, a phonetic key (Tamil weakest, 58.79 %), a final-consonant rule *(reasoning)*. Of these, only n-grams have a Tamil search figure. Learned transliteration needs about 10 MB to 125 MB.
12. **Not found:** anything on phones for Tamil search, or a test that keeps the exact form's ranking whole and measures only what other forms or scripts add below it.

## Sources

"Whole", "in part" and "abstract" describe how much the researchers read. They fetched all sources raw and saw the figures in the source text. What the verifier read is in the Test; F14's body, S4, S5 and parts of S15, S18 and S20 it did not open.

### Word forms and joined words (F)

| # | Who, what | When | Link | Read | Claim | Evidence |
|---|---|---|---|---|---|---|
| F1 | Snowball project, Tamil stemmer (algorithm by D. Rajalingam) | Oct 2015 | snowballstem.org/algorithms/tamil/stemmer.html; source github.com/snowballstem/snowball/blob/master/algorithms/tamil.sbl | Whole (page and source) | A rule-based affix stripper for Tamil | Program text only; no evaluation |
| F2 | D. Rajalingam, the stemmer's own docs | undated | github.com/rdamodharan/tamil-stemmer (README, docs/Evaluation.md) | Whole (Algorithm.md not read) | Stem quality on Tamil WordNet | About 400,000 words with roots; no retrieval run |
| F3 | Thangarasu and Manavalan, light stemmer, IJCSET 4(7) | 2013 | arxiv.org/abs/1310.0754 | Whole | The light stemmer beats a suffix stripper; the abstract claims it is better for search | Accuracy on 234 and 580 words; **no retrieval experiment** |
| F4 | Indumathi and Amala, survey of Tamil stemmers, Tamil Internet Conference | 2014 | infitt.org/ti2014/papers/126_Indumathi_Amala_final.pdf | Whole | Tamil stemming is at an early stage; defines over- and under-stemming | No experiment |
| F5 | Dolamic and Savoy, ACM TALIP 9(3) | 2010 | libra.unine.ch (repository copy) | In part: abstract, Tables III–VI, §7.2, §7.4, conclusion | Hindi, Marathi, Bengali on FIRE 2008: stemmers against first-4-letters against 4-grams | MAP, five ranking models; **no Tamil** |
| F6 | McNamee, Nicholas, Mayfield, SIGIR 2008 poster | 2008 | userpages.cs.umbc.edu/nicholas/601/SIGIR08-Poster.pdf | Whole | 4-grams beat Snowball and Morfessor outside Romance languages | CLEF, 13 European languages |
| F7 | Sarveswaran, Dias, Butt, ThamizhiMorph, *Machine Translation* 35 | 2021 | kops.uni-konstanz.de (repository copy), doi 10.1007/s10590-021-09261-5 | In part: abstract, §4.3, §5.2, §7 | An open finite-state analyser and generator for Tamil | Coverage on 612 textbook words and 3,567 treebank words; no retrieval |
| F8 | ThamizhiMorph repository | README Nov 2020 | github.com/sarves/thamizhi-morph | README whole; folder sizes via the GitHub API | 80,000-noun lexicon; model file sizes | Self-description |
| F9 | Apertium Tamil | last change Sep 2021 | github.com/apertium/apertium-tam | Metadata only | Exists, GPL-3.0 | None seen |
| F10 | Sobha Lalitha Devi and others (AU-KBC), FIRE 2013 morpheme task note | 2013 | kmario23.github.io/papers/FIRE2013_MET.pdf | Whole | Tamil analyser plus a learned word-boundary splitter plus sandhi rules | Word-level P 84.29 %, R 88.15 %, F 86.17 % |
| F11 | FIRE morpheme extraction task page | 2012 | isical.ac.in/~fire/morpho/MET.html | Whole | Subtask 2 judges tools by retrieval (MAP) | Task design only |
| F12 | FIRE data page | as served 31 Dec 2026 | fire.irsi.org.in/fire/static/data | In part: the 2008–2012 ad hoc table | What was released per language and year | **No Tamil judgements in any year** (questions 2008 and 2010; questions and texts 2011 and 2012) |
| F13 | Prasath and Sarkar, *Polibits* 54 | 2016 | redalyc.org/pdf/4026/402650526006.pdf | In part: data section; Tables IV and V *(verifier)* | The size of the FIRE 2012 Tamil collection (568,335 documents); also Tamil search with Lucene's BM25 | Five Tamil questions, first ten judged by hand: P@5 0.60 to 0.80, P@10 0.50 to 0.65 *(published)*. No stemmer named |
| F14 | Sahu and Pal, decompounding in Indian-language IR, *Natural Language Processing* 31 | 2024/2025 | doi 10.1017/nlp.2024.16 | In part: §1–2, §8–10, Tables 2–11 | Splitting joined words helps Marathi, Hindi, Sanskrit search | MAP per ranking model; no Dravidian search |
| F15 | Sahu and Pal, GlobalNLP workshop | 2025 | aclanthology.org/2025.globalnlp-1.20 | In part | Language-independent stemmers; calls Dravidian "less explored" | Hindi, Gujarati, English only |
| F16 | Ramasamy, Bojar, Žabokrtský, MTPIL at COLING | 2012 | aclanthology.org (mt-archive copy) | In part: abstract, §3 rules | Tamil ending and sandhi rules help English–Tamil translation | BLEU only |
| F17 | Dasari and others, CHiPSAL workshop | 2025 | aclanthology.org/2025.chipsal-1.9 | In part: §6, Tables 2–6 | Neural sandhi splitting for Tamil and Telugu | Accuracy and F1 on two test sets; aimed at translation |
| F18 | Kuncham, Nelakuditi, Mamidi, RANLP | 2015 | aclanthology.org/R15-1042 | Abstract and introduction | Statistical sandhi splitter (Telugu, Malayalam) helps translation and dialogue | No search |
| F19 | Majumder and others, YASS, ACM TOIS | 2007 | cse.iitkgp.ac.in/~pabitra/paper/stemmer.pdf | Title page; text searched for Tamil (none found) | Unsupervised stemmer | Gains for French and Bengali; no Tamil |

### Scripts, mixed text and library defaults (S)

| # | Who, what | When | Link | Read | Claim | Evidence |
|---|---|---|---|---|---|---|
| S1 | Sequiera and others, FIRE 2015 mixed-script IR overview | 2015 | ceur-ws.org/Vol-1587/T2-1.pdf | Whole | Word labelling for 8 languages including Tamil; mixed-script search for **Hindi only** | 24 runs from 10 teams |
| S2 | Gupta, Bali, Banchs, Choudhury, Rosso, "Query expansion for mixed-script information retrieval", SIGIR | 2014 | microsoft.com/en-us/research (author PDF) | Whole | A learned model finds spelling and script equivalents for a question | Hindi song lyrics, 62,888 documents, 25 questions |
| S3 | Banerjee and others, MSIR 2016 overview | 2016 | microsoft.com/en-us/research (author PDF) | Whole | Code-mixed Hindi–English tweet search | Best MAP 0.0377 |
| S4 | Roy, Choudhury, Majumder, Agarwal, FIRE 2013 overview | 2013 | doi 10.1145/2701336.2701636 | Abstract only | Hindi, Bangla, Gujarati; no Tamil | Abstract |
| S5 | FIRE 2014 call for participation | Aug 2014 | listserv.linguistlist.org (Corpora list) | Whole | Labelling plus native-script form; search for Hindi only | Call text |
| S6 | Madhani and others, Aksharantar / IndicXlit | 2022 (arXiv 2205.03018) | arxiv.org/abs/2205.03018 | In part: abstract, §6, §7.1–7.2, Tables 11–12 | Learned Latin-to-native transliteration, 11 M parameters | Top-1 accuracy per language |
| S7 | IndicXlit repository | read 31 Dec 2026 | github.com/AI4Bharat/IndicXlit | In part; release sizes from download headers only | Model sizes as distributed | Headers, not files |
| S8 | Roark and others, Dakshina, LREC | 2020 | arxiv.org/abs/2007.01176 | In part: §3, §4.2, Tables 1–2 | How people actually romanise 12 languages including Tamil | Attested spellings; baseline models |
| S9 | Hellsten and others, on-device transliteration keyboards, FSMNLP | 2017 | aclanthology.org/W17-4002 | In part: §2, §4.1–4.3, Tables 1–2 | A small transducer shipped on phones | Tamil model 9.80 MB; keyboard word error rate |
| S10 | DiPersio, IndicSOUNDEX, Web Conference workshop | 2021 | amazon.science (author PDF) | Whole | One rule-based phonetic key across Indic scripts and Latin | Pairs of words written in Latin and in native script |
| S11 | Unicode CLDR transform rules, Tamil–Latin and Latin–Tamil | read 31 Dec 2026 | github.com/unicode-org/cldr/tree/main/common/transforms | Whole (Tamil files); in part (Inter-Indic files) | Fixed rule chains with a scholarly Latin form | Rule files |
| S12 | Chava, romanised code-mixed search over native-script text, arXiv 2612.23682 v1 | 15 Dec 2026 | arxiv.org/abs/2612.23682 | In part: abstract, testbed, Tables 1–3 and 6 (whole by the verifier) | Lexical search collapses on romanised questions; for a neural retriever, replacing by rule harms and fusion helps | 421 questions (138 Tamil), romanised by machine and checked by a person, one spelling each. **Single author, preprint, not peer reviewed** |
| S13 | Chakravarthi and others, Dravidian-CodeMix, FIRE | 2020 | zenodo.org/records/4320713 | In part | Sentiment of code-mixed Tamil–English comments | Best weighted F1 0.65 |
| S14 | Chakravarthi and others, Dravidian-CodeMix | 2021 | arxiv.org/abs/2111.09811 | In part | The same task, second edition | Best weighted F1 0.711 |
| S15 | Deroy and Maity, RetrieveGPT | 2024/25 | arxiv.org/abs/2411.04752 | Abstract and introduction | Code-mixed search (Bengali–English, not Tamil) | — |
| S16 | Bilotti, Katz, Lin, SIGIR workshop on IR for QA | 2004 | cs.uwaterloo.ca/~jimmylin/publications/Bilotti_etal_SIGIR2004_IR4QA.pdf | In part: §1–3.3, Table 1 | Variants at a discount on an unstemmed index beat a stemmed index | English, about 1 M news articles |
| S17 | Apache Lucene source: TamilAnalyzer, IndicNormalizer, KeywordRepeatFilter, RemoveDuplicatesTokenFilter | main, 31 Dec 2026 | github.com/apache/lucene/tree/main/lucene/analysis/common | Whole (TamilAnalyzer, KeywordRepeat); in part (the others) | The Tamil analyser stems by Snowball and keeps no original | Source |
| S18 | Elasticsearch docs: keyword_repeat, stemming, multi-fields, ICU transform, language analysers, stemmer filter | current, 31 Dec 2026 | elastic.co/guide/en/elasticsearch/reference/current/… | Whole (the first three and ICU); in part (the language lists) | Stemmers replace the word; ways to keep both; no built-in Tamil analyser | Docs |
| S19 | Tantivy docs and source (tokenizer, Stemmer) | 0.27.0 / main | docs.rs/tantivy; github.com/quickwit-oss/tantivy/blob/main/src/tokenizer/stemmer.rs | In part | The stemmer has Tamil and overwrites the word | Docs, source |
| S20 | Xapian docs: QueryParser, TermGenerator, term prefixes | current | xapian.org/docs/apidoc/html/…; xapian.org/docs/omega/termprefixes.html | In part | STEM_SOME stores both forms, stems under "Z"; questions search the stems unless a word is quoted | Docs |

### Found by the verifier (V)

Not read by the two researchers. The verifier's search was bounded; there may be more.

| # | Who, what | When | Link | Read | Claim | Evidence |
|---|---|---|---|---|---|---|
| V1 | N. Lakruwan, lanka-rag 0.1.1, a library and its benchmark | Nov 2026 | github.com/Nipuna-Lakruwan/lanka-rag; pypi.org/project/lanka-rag | README, the BM25 source and the results file | Pieces of words beat whole words in Sinhala and Tamil word search | Belebele, 900 questions, 488 passages, one right passage each, professional translations. Tamil: words nDCG@10 0.680, MRR@10 0.651, recall@1 0.592, recall@10 0.773; pieces of 3 and 4 letters with the word's edges marked 0.863, 0.843, 0.797, 0.927; BGE-M3 (568 M) nDCG@10 0.900 *(published)*. **One author's own account, not peer reviewed** |
| V2 | Ramalingam and Navaneethakrishnan, *Journal of ICT* 20(3), 353–389 | 2021 | doi 10.32890/jict2021.20.3.4 | In part | Search in Tamil literary verse by discourse structure, over roots found by a Tamil analyser | 1,330 couplets and 400 quatrains, 15 questions: MAP 0.89, against 0.62 for its own keyword-and-synonym version and 0.56 for a web search engine *(published)*. **No run without the analyser** |
| V3 | Haq and others, INDIC-MARCO and IndicIRSuite | 2023 | arxiv.org/abs/2312.09508 | In part | Neural retrieval for 11 Indian languages | MS MARCO translated by machine. Tamil BM25: MRR@10 0.088, recall@1000 0.495 *(published)*. No analyser compared |
| V4 | Zhagaram Labs, thedal-tamil-retrieval and its model | 2026 | huggingface.co/zhagaramlabs/thedal-v1 | Model card whole; the set not downloaded | A Tamil retriever taught on three ways of writing | 12,200 passages; 1,217 questions each in Tamil script, romanised and mixed; CC BY 4.0. MRR@10 before and after teaching (278 M): romanised 0.70 % and 44.68 %, mixed 12.04 % and 77.12 %, Tamil script 45.28 % and 91.65 % *(published by the maker)*. No word search measured |
| V5 | G. Elangovan, purananuru-rag | Aug–Dec 2026 | github.com/Gokul-Elangovan/purananuru-rag | README in part | Search in old Tamil verse, words and vectors together, with rule transliteration | 25 romanised questions: MRR 0.722, recall@10 80 % for the whole system *(published by the maker)* |
| V6 | Thenmozhi and Aravindan, Tamil Internet Conference | 2009 | infitt.org/ti2009/papers/thenmozhi_d_final.pdf | In part | Tamil questions, an analyser and a dictionary, English pages | Precision 89 to 97 % on four questions *(published)*; weak evidence |
| V7 | Kumaran, Saravanan, Udupa, Tamil Internet Conference | 2011 | infitt.org/ti2011/papers/C8_akumaran.pdf | In part | Tamil questions over English texts, FIRE 2010, 50 topics | MAP 0.3912, and 0.4145 with mined transliterations *(published)*. Says that a good Tamil stemmer might help |

## The ways side by side

The "Exact form kept above?" column is *(reasoning)* from the library docs and S16, unless marked otherwise.

### Word forms

| Way | What it costs | Tamil figure | Figure elsewhere | Exact form kept above? |
|---|---|---|---|---|
| **Snowball Tamil stemmer** (F1, F2) | Rules only: 438 lines and 26 lists of endings or letters *(arithmetic, counted in the source)*; no lexicon | Stem quality only (F2): compression 0.65, about 3 forms per stem (Porter's English stemmer 0.17); 1.74 stems per true root; word and stem differ for 86.53 % of words *(published)*. Over-stemming not measured: the author notes the test could not see unlike words given one stem | — | Not if it replaces the word (Lucene's Tamil analyser does). Yes if the stem is stored *beside* the word |
| **Light stemmers in papers** (F3, F4) | Rules; counts not given; not released | 83.28 % against 81.36 % average stem accuracy on 234 + 580 words *(published)*. Its own Table V does not add up *(arithmetic)* | — | Same as above |
| **Finite-state analyser, ThamizhiMorph** (F7, F8) | 16 model files, 524,945 bytes in all; 6.1 MB of source word lists; needs the foma runtime *(published sizes via GitHub; total arithmetic)* | Analysed 84.7 % of 3,567 treebank words; of the 544 it missed, 240 were not in its lexicon, the largest group with a number *(published)*. Endings only, not derived words | — | Gives the root and the endings, so an exact form can be told apart; nobody has tested it for search |
| **Analyser plus learned splitter** (AU-KBC, F10) | Lexicon, finite-state analyser, a learned boundary model, sandhi rules | F 86.17 % word by word *(published)*. Its search score is in an overview neither we nor the verifier could open | — | As above |
| **First n letters** (F5) | Nothing language-specific | None | Marathi, FIRE 2008, 5-model mean: +38.3 % MAP over no stemming. Over-stemming case: one Marathi topic 0.1946 against 0.6389 for the stemmer *(published)* | Only if the full word is also stored |
| **Character n-grams** (F5, F6) | Nothing language-specific; the index grows (F15 reports a study saying "substantially" and 10× processing time **[check]**, primary not opened) | **BM25 nDCG@10 0.863 for pieces of 3 and 4 letters against 0.680 for words** *(published, V1; not reviewed)*; +27 % *(arithmetic)*. The pieces replace the word there | Marathi +35.8 %; Finnish 0.4827 against Snowball 0.4173 and words 0.3191; but English 0.4411 against Snowball 0.5008 *(published)* | Weakly: a whole-word match shares more n-grams, but forms are not told apart |
| **Unsupervised stemmers** (YASS and others; F5, F15, F19) | Statistics from the collection's own word list | None | Marathi YASS +11.4 % *(published, F5)* | As for stemmers |
| **Joined-word (sandhi) rules** (F16) | 716 noun + 519 verb + 70 noun-plus-postposition rules; works on a Latin transliteration *(published)* | Translation (BLEU) only | — | As for stemmers |
| **Neural sandhi splitters** (F17) | A trained model (mT5-small or a small transformer) | Tamil accuracy 0.7793–0.8205, F1 0.7685–0.8132 on splitting *(published)*; no search figure | — | As for stemmers |
| **Neural decompounding for search** (F14) | A trained model per language | None (no Dravidian) | Marathi BM25 0.2833 → 0.3035 (+7.13 %); Hindi BM25 0.4429 → 0.4534 (+2.37 %) *(arithmetic from Tables 9–11)* **[check]**, the four values not opened by the verifier; headline +28.02 % *(published, abstract)* is against the weakest ranker **[check]** | As for stemmers |

### Scripts and mixed text

| Way | What it costs | Tamil figure | Figure elsewhere | Exact form kept above? |
|---|---|---|---|---|
| **Rule transliteration** (CLDR / ICU, S11; ITRANS in S12) | Rule files: Tamil–Latin 21 + 84 + 507 lines, Latin–Tamil 22 + 391 + 160 lines *(arithmetic, counted; each way runs through Inter-Indic)*; no model | ITRANS on S12's romanised questions: character error rate 0.70, and 0.74 if English words are left alone. **Replacing** the question, with the neural BGE-M3: nDCG@10 0.4271 → 0.0895, or 0.3849 if English words are left alone *(published, S12, pooled Tamil, Telugu, Hindi)*. For word search: no figure | — | Only if *added* beside the question's own form. CLDR's Latin side uses diacritics (ā, ṇ, ḻ), so it suits Tamil → one Latin key better than informal Latin → Tamil *(reasoning)* |
| **Fusion: original plus transliteration** (S12) | Two searches and a rank fusion | With BGE-M3, not with word search: 0.4569 with the transliteration; 0.5089 adding a 3B model's English rewrite *(published, pooled)* | — | The original stays one of the fused lists; fusion can still move it down *(reasoning)* |
| **Phonetic key** (IndicSOUNDEX, S10; Editex, S2) | Per-script character tables and 15 codes; no model | Tamil word pairs, Latin against native script, from a speech recogniser: 117/199 = 58.79 %, the weakest of 9 languages (overall 95.71 %). Tamil script does not mark voicing, so "gopal" and "dinesh" mismatch *(published)* | Hindi lyrics: Editex MAP 0.3788 against 0.2910 for the question alone, with no training *(published, S2)*. Short keys collide: 36 % of one-letter neighbours match at length 3 *(published, S10)* | Only as an added, lower-weight key |
| **Attested-spelling list** (Dakshina, S8) | A table: 25,000 + 5,000 Tamil words, 2.7 Latin spellings each *(published)*; no model at run time | Covers listed words only. Example from the source: one Tamil word attested as "agathigal" and "akathigal"; the loanword "temple" as "temple" and "tempil" | — | Yes, if variants are added at a lower weight |
| **Small transducer, keyboard style** (S9; S8's baseline) | About 10 MB per language (Tamil 9.80 MB), within a 20 ms budget *(published)* | Keyboard word error rate 22.6 % (with sentence context); single words 36.8 % *(published, S9, S8)* | — | As above; nobody has tested it for search |
| **Learned transliteration, IndicXlit** (S6, S7) | 11 M parameters; release archives about 125 MB each *(published; sizes from download headers)* | Top-1 accuracy: Dakshina 68.10, Aksharantar 63.99, foreign names 39.00 *(published)*. Never measured inside a search | — | Its top-4 could be added as lower-weight variants *(reasoning)* |
| **Learned cross-script equivalents** (S2) | A trained network plus a vector for each word; 0.238 s per question word on a 4-core server *(published)* | Hindi only | MAP 0.5039 against 0.2910, MRR 0.8740 against 0.6857 *(published)* | The original terms stay in the question |
| **Dense multilingual retrievers** (S12) | 278–568 M parameters | Romanised Tamil questions lose 0.13–0.24 nDCG@10 against English ones *(published, S12, Table 3)*. Tamil in its own script: BGE-M3 0.900 *(published, V1)* | — | No word-level exactness at all |
| **Code-mixed Tamil–English** (S13, S14) | — | Sentiment only: best F1 0.65 (2020), 0.711 (2021). Example sentence from the 2020 data: "Trailer late ah parthavanga like podunga." | — | — |

### How libraries treat analysed forms by default

| Library | Default | Original form in the index? | Exact form ranked above by default? |
|---|---|---|---|
| Lucene `TamilAnalyzer` (since 9.0) | Normalises Indic letters, removes stop words, then Snowball's Tamil stemmer **replaces** each word *(published, source)* | No, except words in an exclusion list | No |
| Lucene / Elasticsearch `keyword_repeat` + stemmer + `remove_duplicates` | Both forms in one field at the same position; the filter is meant "to index the stemmed and the un-stemmed version of a term into the same field" *(published, Lucene source)* | Yes | Only by accident: an exact match counts two terms, another form one. No weight can be set *(reasoning)* |
| Elasticsearch multi-fields | The same text in an unstemmed and a stemmed field. The docs say that also querying the unstemmed field raises the exact-form document *(published)* | Yes, in its own field | Yes, when both fields are queried; the weight per field can be set |
| Elasticsearch language analysers | Lists Bengali and Hindi, **no Tamil** *(published)* | — | — |
| Tantivy `Stemmer` | Has Tamil; **overwrites** the word *(published, source)* | No | No. Two fields would be needed *(reasoning)* |
| Xapian `STEM_SOME` (the default) | Stores unstemmed words and stems under a "Z" prefix; a question searches the stems; a quoted single word is searched unstemmed *(published)* | Yes | No by default; yes if a question asks for both terms *(reasoning)* |

**The published case for exact-first weighting** (S16, English). The index was left unstemmed, and variants were added to the question at a discount, so that "matching a variant produces a lower score than matching the original query term".

| Way | Recall at 100 (change) | Rank-weighted measure (change) |
|---|---|---|
| Unstemmed index | 0.2720 | 0.6403 (the best) |
| Stemmed index | 0.2589 (−4.82 %) | 0.5869 (−8.33 %) |
| Plain variants added to the question | 0.2748 (+1.03 %) | 0.5752 (−10.16 %) |
| Variants at a discount | 0.2944 (+8.24 %) | 0.6094 (−4.82 %) |

*(published)* The discount's value is not given in this paper.

**Which design keeps the exact form recoverable** *(reasoning, from the rows above)*. Store the question's own form and script whole, then **add** stems, Latin keys or phonetic keys as separate terms: their own field, their own prefix, or a second list. Never replace the original. Every library default that replaces the word loses the exact form for good.

## What fits a phone

The "Fits with no model?" verdicts are *(reasoning)*; the sizes are as marked above.

| Way | Fits with no model? | Why |
|---|---|---|
| Snowball Tamil stemmer | **Yes** | Rules and small tables; Snowball compiles to C and other languages. It is a strong stemmer whose over-stemming nobody has measured |
| First n letters, character n-grams | **Yes** | No tables. n-grams cost index size |
| Rule for joined-word final consonants | **Yes** | One small rule. F16's example: "that" is written four ways by the next word's first letter: 'aTaik kotukka', 'aTaic ceyya', 'aTaiT Tota', 'aTaip patikka' |
| Rule transliteration, Tamil → one Latin key, stored beside the word | **Yes** | CLDR rule files of a few hundred lines. Good from Tamil to Latin; poor from informal Latin to Tamil |
| Phonetic key (IndicSOUNDEX-style) | **Yes** | Character tables. Low precision on short words, weakest on Tamil |
| Attested-spelling list (Dakshina) | **Yes, as a table** | Covers listed words only; size on disk not given |
| ThamizhiMorph | **Yes in size** (about 0.5 MB) | But it needs the foma runtime, gives several analyses per word, and misses derived words |
| Keyboard-style transducer | **A small model** (about 10 MB per language) | Shipped on phones, but as a keyboard, not for search |
| IndicXlit, neural splitters, learned equivalents, dense retrievers | **No** | Models of 11 M to 568 M parameters; IndicXlit about 125 MB as distributed |

### Beside it: what the engine does today for Tamil

*(verifier)* A statement of today, read from the documents and the source at `cab1f1c3`; it proposes nothing. The `SPEC-` ids are of the [draft specification](../spec/03-text.md), which binds nothing; [conformance of today](../spec/conformance-of-today.md) says which of them today's engine already meets.

| Matter | Today | Where |
|---|---|---|
| Cutting and normal form | A word is a run of letters, digits **and marks**, so vowel signs stay inside it; composed to NFC; variation selectors removed. Tamil letters have no case, and no Tamil sign is dropped | SPEC-TEXT-03 to 06 (met); [`fold-groups-v3`](../../fold-groups-v3.md) |
| Word forms | **Seven fixed ending rules, no model and no lexicon:** the plural (`-கள்`, `-ங்கள்`), and some locative, genitive and dative endings (`-த்தில்`, `-த்தின்`, `-க்கு`, `-யில்`, `-யின்`), with eight words left alone. They act on the question's side, in `content` and `both` and not in `filename`: other forms that the files hold are searched too, and reported as `query_term_grouped`. The index keeps every word as it was written | [`fold-groups-v1`](../../fold-groups-v1.md), part T; kept by v3. SPEC-TEXT-08 (other: found inside the engine); FR-31 of [CAP-22](../../requirements/cap-22-field-warnings.md) |
| Exact form above other forms | **No.** Every member of a Tamil group weighs 1.0, and a passage counts its best member | [`fold-groups-v1`](../../fold-groups-v1.md), The groups |
| Near spellings | **None for Tamil script.** They serve words of Latin letters and digits only. A Tamil word in Latin letters is treated as any Latin word | [`fuzzy-v1`](../../fuzzy-v1.md), When a word is expanded; SPEC-TEXT-08 |
| Joined words, changed final consonants | None | No rule in the documents named here |
| Tamil against Latin letters | None: no transliteration, no phonetic key. A Tamil file is found from Latin letters only where its name or text holds them | No rule in the documents named here |
| First letters | Only if the caller asks: a trailing `*` in `find`, refused when more than 1,000 indexed words begin so. Pieces inside a word: only by `scan`, which reads text and does not rank | [Tool protocol](../../tool-protocol.md); FR-37 and FR-38 of [CAP-25](../../requirements/cap-25-pattern-search.md) |

So "plain words" in the tables above is not what the engine does today: it already joins some Tamil forms.

## What a trial of ours would have to measure (inference, not reviewed, nothing adopted)

These are *(reasoning)* of the second session. They follow from what the sources lack.

1. **A judged Tamil set first.** FIRE released no Tamil judgements. Published sets that might serve, none looked into here: Belebele's Tamil part (used by V1), S12's testbed and V4 *(verifier; the handed-in page said that nothing published can be reused, and named our own Tamil questions as the test bed. The set used in [HYP-8](hyp-8-a-small-layer-of-meaning.md) has been used and cannot judge the same matter again, [VQ-383](../open-questions.md))*. Keep Tamil apart from English, never in one mean.
2. **Count before building.** For how many questions does a right passage hold only *another form* or *another script* of the question's words? That share is the most any of these ways can win.
3. **Exact order untouched.** With forms and scripts on and off, the exact-form results must stay the same, score for score. Measure the gain only below them, as recall at 5, 10 and 50.
4. **Over-stemming on Tamil.** Have a person judge a sample of words that the Snowball stemmer (and first-n-letters) gives one stem. No source measured this for Tamil.
5. **No-model ways against each other:** Snowball stems, first n letters, n-grams, the final-consonant rule, a Tamil → Latin key, a phonetic key, each added beside the word and never replacing it.
6. **Romanised questions against Tamil-script texts, and the reverse.** Test both directions, with the transliteration added, never replacing; also mixed questions that hold English words.
7. **Bytes added to the index** for each added term kind, and the time per question.
8. **Wrong matches shown,** above all for short words, where phonetic keys collide.

## Not found

- Any Tamil search figure that compares a stemmer, an analyser, first-n-letters, Morfessor or a sandhi method with plain words. For n-grams there is one (V1); for an analyser, one system without that comparison (V2).
- Any search result for splitting joined words in Tamil, Malayalam, Telugu or Kannada.
- A Tamil mixed-script or romanised-Tamil judged collection *from a shared task*. Every FIRE mixed-script ad hoc search task from 2013 to 2016 was Hindi. Sets by single makers exist (S12, V4, V5).
- Any figure for word search on romanised Tamil with a transliteration added, beside word search without it.
- A code-mixed Tamil–English search shared task. The Dravidian-CodeMix tasks are sentiment only.
- Any Savoy (Neuchâtel) study on Tamil, and any Tamil run of the unsupervised stemmers (YASS, GRAS).
- Anything on phones for Tamil search.
- Any test that keeps the exact form's ranking whole and measures only what other forms or scripts add below it. The nearest is S16, which is English, stems only, and a weighted sum with no promise.
- **Could not open:**
  - McNamee, "N-gram tokenization for Indian language text retrieval" (FIRE 2008).
  - The overview "Morpheme Extraction Task at FIRE 2012–2013" (doi 10.1145/2701336.2701637; it exists per Crossref). It may hold Tamil search scores for analysers; refused by the publisher, to the verifier too. Its abstract says that Tamil was added in 2013 and that tools were judged by MAP **[check]**.
  - The FIRE 2014 transliterated-search overview.
  - DCU at FIRE 2014. *(The 2013–2016 MSIR comprehensive report, listed here before, is served by riunet.upv.es; searched by the verifier, it has Tamil in word labelling only.)*
  - Two Springer chapters on iterative Tamil stemmers (Ramachandran and Krishnamurthi 2012). Their figures appeared only in search snippets and are **not used**.
  - Peng and others, SIGIR 2007, on context-sensitive stemming.
  - The ISO 15919 standard.
  - The primary Dravidian sandhi papers cited by F14 and F17.
  - The contents of the Apertium Tamil repository.

## Least certain

- **One source carries the only word-search figure with romanised Tamil questions:** S12, a single-author preprint of 15 Dec 2026, not peer reviewed. Its figures are pooled over Tamil, Telugu and Hindi; read whole, it gives Tamil by itself only as differences for neural retrievers. V4 and V5 are their makers' own accounts.
- **One source carries the only Tamil comparison of ways to match words:** V1, one author's own account. Its questions and passages are translations, its 488 passages are few, and its pieces stand in place of the word and not beside it *(verifier)*.
- **The FIRE judgements finding rests on one page as served today.** Judgements may exist without public release; if the morpheme task did score Tamil by search, someone had them.
- **The Marathi figures stand in for Tamil** in all but n-grams. Tamil words are longer and carry more endings, so the ranking of first-n-letters against stemmers could differ. The four-letter cut is likely too short for Tamil *(reasoning)*.
- **Several tables came through PDF text extraction with jumbled columns:** the Dravidian-CodeMix tables, F3's Table V, and part of S3. Only figures stated in the text or aligned by counting were used.
- **Tamil-script examples extracted badly from most PDFs,** so most examples here are in the sources' Latin transliteration.
- **IndicXlit's size is from download headers,** not from the files. The archives may hold more than one model.
- **The "exact form kept above?" judgements are reasoning from docs,** not measurements, except for S16.

## How this was checked

**By the second session:**

- Both researchers' notes were read whole: 167 and 230 lines.
- Ten claims were matched against the researchers' downloaded copies of the sources:
  - The FIRE data page: Tamil rows show "Corpus Queries" or "Queries" and never "Qrels".
  - Snowball lists Tamil.
  - The stemmer's evaluation: 1.74 stems per root, compression 0.65, and the note that it could not identify unlike words given one stem.
  - S12's BM25 row (0.320 / 0.007 / 0.001) and its 0.4271, 0.0895 and 0.5089.
  - S16's 0.2944 and +8.24 %.
  - S10's Tamil 117/199, 58.79 %.
  - S9's Tamil 9.80 MB and 22.6.

  All matched.
- The other sources were not re-read.

**By the verifier:** own fetches of the sources, the figures held against them, a bounded search for the two negatives, and the page's one table on the engine. What stands, what differs and what could not be checked is in the [Test](../../tasks/S8-T80.md#test-verifier-31-dec-2026).
