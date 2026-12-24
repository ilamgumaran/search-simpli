# Tests by rule

**Status: Proposed.** Every rule of the [draft specification](../spec/README.md), once. The column *Vectors* says what the reference model is tested by today; *none* means none names the rule. The column *Engine test* is the test that would hold the **engine** to the rule; its data, bar and step stand under its id in [by step](by-step.md). None of these engine tests exists yet but those of the step "today". *Judgement* says what in that test shows this rule.

**—** means: not testable by a test; the last column says what stands in its place.

**Counted:** 181 rules; 168 have an engine test, 13 have none. 139 rules are named by a vector, 42 by none; each of these names a test of the model or says what stands in its place.

## [Part 1. Scope, terms and levels of conformance](../spec/01-scope-and-conformance.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-SCOPE-01 | none | VT-PHONE-01 | device | A2 | The phone runs in flight mode while its four figures are taken: index, search and show without a network |
| SPEC-SCOPE-02 | none | VT-NET-03 | vectors | H1 | Each of the four messages is answered or refused by a code, by the engine's node |
| SPEC-SCOPE-03 | none | VT-SET-02 | vectors | E1 | The joined answer has the leaf's form, and its asker cannot tell the two apart by schema |
| SPEC-SCOPE-04 | none | VT-SET-07 | property | E2 | Plan first, then pages and second cap by the asker; that coverage is shown is seen in VT-DOOR-03 |
| SPEC-SCOPE-05 | none | VT-NET-24 | unit | H1 | One refused message of each kind, with the code and nothing else: a valid refusal, and the asker goes on |
| SPEC-SCOPE-06 | none | — | review | — | Limits the text, not a program. Review: no rule of parts 4 to 9 names a call inside an instance |
| SPEC-SCOPE-07 | V-PLAN-029, 044 | VT-PLAN-01 | vectors | A2 | A build without values or vectors refuses the plans that need them; the runner's report lists what the build claims |
| SPEC-SCOPE-08 | none | — | review | — | A duty of whoever claims. Review of the claim: roles, options, suite, scorings, and the runner's report with it |

## [Part 2. The data model](../spec/02-data-model.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-DATA-01 | V-PLAN-001 | VT-VALUE-02 | unit | D1 | A declaration with an unknown member, and one without its version: refused, nothing written |
| SPEC-DATA-02 | none | VT-VALUE-02 | unit | D1 | A changed declaration without a higher version is refused. That a number never means two things is the owner's to keep: review |
| SPEC-DATA-03 | none | VT-VALUE-02 | unit | D1 | Documents of two collections for one index: refused. That a document lies whole in one: the cutting tool of VT-SET-01 cuts by file, and VT-SEG-02 for segments |
| SPEC-DATA-04 | none | VT-SET-03 | property | E1 | Keys with Tamil, emoji and ends that differ in one byte stand in byte order. One key twice in one index: VT-VALUE-02 |
| SPEC-DATA-05 | none | — | review | — | A *should* for whoever feeds the engine; the engine cannot know that a path is private. Review of the host |
| SPEC-DATA-06 | V-TREE-042; V-UNL-001 | VT-SET-02 | vectors | E1 | The kind `unlike`: two copies with one hash and two scores bring the reason |
| SPEC-DATA-07 | V-PLAN-033 | VT-VALUE-02 | unit | D1 | 89.90 is refused, 8990 with scale 2 taken |
| SPEC-DATA-08 | V-CAN-008 | VT-NET-13 | property | H3 | A copy works out the hash itself, over fields and values, without side values |
| SPEC-DATA-09 | V-TREE-009 | VT-SET-03 | property | E1 | Two ages of one document both stand, each with its origin |
| SPEC-DATA-10 | V-PLAN-008 | VT-CUT-02 | vectors | A1 | One document, three cutters, the same passages |
| SPEC-DATA-11 | V-MSG-012 | VT-NET-13 | property | H3 | No statement about a copy without term and sequence; one without them is refused |
| SPEC-DATA-12 | V-PLAN-049 | VT-VALUE-07 | crash | D4 | A price change moves its own number and leaves the document's hash as it was |
| SPEC-DATA-13 | V-MSG-014 | VT-NET-13 | property | H3 | A change with half a document is refused by the schema, a whole one applied |
| SPEC-DATA-14 | V-MSG-014 | VT-NET-13 | property | H3 | One byte of a travelling document changed: dropped and asked for again |
| SPEC-DATA-15 | V-MSG-008 | VT-EVID-04 | property | C2 | From each piece of a pack back to the file's lines; term and owner only from H2 on |
| SPEC-DATA-17 | V-TREE-042–045 | VT-SET-03 | property | E1 | Copies with unlike prices in random trees: two results, one answer for every shape |
| SPEC-DATA-18 | V-TREE-053 | VT-PLAN-08 | differential | A2 | A file of many passages comes once in a search by name, and names are counted in files |
| SPEC-DATA-16 | V-PLAN-058, 061 | VT-VEC-01 | vectors | C4 | A plan of the other form is refused by its code |

## [Part 3. Text analysis](../spec/03-text.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-TEXT-01 | none | VT-WORDS-01 | differential | today | The Unicode tables are made again and compared with what is shipped |
| SPEC-TEXT-02 | V-PLAN-007 | VT-PLAN-01 | vectors | A2 | A plan with another analyser's name is refused |
| SPEC-TEXT-03 | V-TEXT-002, 004 | VT-WORDS-01 | differential | today | Decomposed text and variation selectors, by the goldens and the 12 vectors in VT-PLAN-01 |
| SPEC-TEXT-04 | V-TEXT-001, 003, 008–011 | VT-WORDS-01 | differential | today | Runs of letters, digits and marks, Tamil too |
| SPEC-TEXT-05 | V-TEXT-007 | VT-WORDS-01 | differential | today | Joiners inside and at the edge of a word |
| SPEC-TEXT-06 | V-TEXT-001, 005–006, 012 | VT-WORDS-01 | differential | today | Folding by single characters: ß, the Turkish i, the Kelvin sign |
| SPEC-TEXT-07 | none | VT-PLAN-03 | property | A2 | Lengths of random texts: the engine's own numbers against the model's count of words |
| SPEC-TEXT-08 | none | VT-PLAN-02 | differential | A2 | The planner writes the group; that the leaf adds nothing is VT-PLAN-06 |

## [Part 4. The plan](../spec/04-plan.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-PLAN-01 | V-MSG-001; V-PLAN-001 | VT-PLAN-06 | differential | A2 | A leaf that leaves out or weighs otherwise is caught |
| SPEC-PLAN-02 | V-PID-001–005 | VT-PLAN-01 | vectors | A2 | Defaults left out and written out give one id and one answer |
| SPEC-PLAN-03 | V-MSG-033; V-PID-001–006 | VT-PLAN-01 | vectors | A2 | The id by the engine equals the vectors' |
| SPEC-PLAN-04 | V-MSG-043; V-PLAN-002–003 | VT-PLAN-01 | vectors | A2 | Unknown field, operator, value refused; also by mutation in VT-NET-04 |
| SPEC-PLAN-05 | V-PLAN-004 | VT-PLAN-01 | vectors | A2 | `bm25-w2` is refused |
| SPEC-PLAN-06 | V-PLAN-005–008 | VT-PLAN-01 | vectors | A2 | Each of the four names wrong by itself |
| SPEC-PLAN-07 | V-PLAN-009–011 | VT-PLAN-01 | vectors | A2 | k of 0, 1, 1,000 and 1,001; k 1,000 where the engine's own limit is 100: `too_expensive` |
| SPEC-PLAN-08 | V-TREE-015 | VT-PLAN-03 | property | A2 | Random `must` groups, met by the title alone in some, and in some by another passage only: then the passage is no hit |
| SPEC-PLAN-09 | V-TREE-017–022, 039 | VT-VALUE-04 | property | D2 | Plans without words walk the catalogue and give score 0 |
| SPEC-PLAN-10 | V-PLAN-012–019 | VT-PLAN-01 | vectors | A2 | An empty group, a word twice, a field without a norm |
| SPEC-PLAN-11 | V-PLAN-021–023; V-TREE-015 | VT-PLAN-01 | vectors | A2 | A title part without title words and the reverse |
| SPEC-PLAN-12 | V-PLAN-024–028 | VT-PLAN-01 | vectors | A2 | One step outside each range |
| SPEC-PLAN-13 | V-PLAN-029–030, 048, 058, 061 | VT-VEC-01 | vectors | C4 | Another model, another form, no vectors |
| SPEC-PLAN-14 | V-PLAN-031–036, 050–051; V-TREE-017–022, 039, 044, 050, 054 | VT-VALUE-04 | property | D2 | Each operator on each kind, a third of the values missing |
| SPEC-PLAN-15 | V-PLAN-037–039, 083–086; V-TREE-005–006 | VT-VALUE-05 | vectors | D2 | An entry twice, a step without its number |
| SPEC-PLAN-16 | V-PLAN-040 | VT-VALUE-05 | vectors | D2 | Order by a tag is refused |
| SPEC-PLAN-17 | V-PAGE-006; V-PLAN-041–042, 049; V-TREE-010–011, 045, 051, 054–056 | VT-VALUE-08 | property | D5 | Documents without a group are never held back |
| SPEC-PLAN-18 | V-PLAN-043; V-TREE-012 | VT-VALUE-08 | property | D5 | `show` larger than k refused; the leaf's answer is the same with and without `at_asker` |
| SPEC-PLAN-19 | V-PLAN-044; V-TREE-024, 040 | VT-VALUE-06 | property | D3 | Counts of documents and of groups against a plain count; a build without facets refuses |
| SPEC-PLAN-20 | V-PLAN-001 | VT-SET-08 | unit | E2 | The version of the counts in the plan is that of the states which were read |
| SPEC-PLAN-21 | V-MSG-103–106; V-PLAN-045–048, 062–066, 073–082 | VT-PLAN-01 | vectors | A2 | The vectors: another plan, another order, groups twice or out of range, a null score, a vector, other labels: each refused. Through the call of a set: VT-SET-10 |
| SPEC-PLAN-22 | V-PLAN-020, 067 | VT-PLAN-01 | vectors | A2 | Each limit and one more: refused with no list opened, by the counter of lists. For bytes from strangers again: VT-NET-04 at H1 |
| SPEC-PLAN-23 | V-PID-006; V-PLAN-057; V-TREE-036–037 | VT-VALUE-06 | property | D3 | Both marks on one field, with two filters on it |
| SPEC-PLAN-24 | V-PLAN-052–056; V-TREE-038, 040 | VT-VALUE-06 | property | D3 | Open ends, ranges that touch, ranges inside each other, one that is empty |
| SPEC-PLAN-25 | V-PLAN-068–072; V-TREE-049–050 | VT-PLAN-07 | differential | A2 | Prefixes that end inside a name, at a stroke, in another case; on a value of a record with D2 |

## [Part 5. Scoring: `bm25-w1`](../spec/05-scoring.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-SCORE-01 | V-CON-001 | VT-KERN-02 | property | A1 | Equal to exact fractions rounded step by step |
| SPEC-SCORE-02 | V-CON-011–028 | VT-KERN-02 | property | A1 | Every build and level gives the written order's bits; a kernel regrouped on purpose fails |
| SPEC-SCORE-03 | V-CON-014–016 | VT-KERN-01 | vectors | A1 | The vectors on ties of rounding |
| SPEC-SCORE-04 | V-CON-007–008; V-NUM-011–016 | VT-KERN-01 | vectors | A1 | Counts about 2^24 and 2^32 |
| SPEC-SCORE-05 | V-CON-009–010; V-PLAN-024, 026, 028 | VT-PLAN-01 | vectors | A2 | Numbers outside the ranges are `invalid`, none reaches the kernel |
| SPEC-SCORE-06 | V-CON-001–008, 011–028 | VT-KERN-01 | vectors | A1 | All 28 vectors of one word's part |
| SPEC-SCORE-07 | V-SCO-001 | VT-PLAN-03 | property | A2 | Groups of up to 6 words, best and never the sum |
| SPEC-SCORE-08 | V-SCO-001–009 | VT-PLAN-03 | property | A2 | Lists opened in another order, the same bits |
| SPEC-SCORE-09 | V-SCO-010–015 | VT-PLAN-01 | vectors | A2 | The six vectors with a title |
| SPEC-SCORE-10 | V-STEP-001–007; V-TREE-007 | VT-VALUE-05 | vectors | D2 | The seven vectors at the edges of a step |
| SPEC-SCORE-11 | V-SCO-012; V-TREE-015–016, 051–052 | VT-PLAN-03 | property | A2 | Tied passages: the earliest takes the title |
| SPEC-SCORE-12 | V-BND-001–003 | VT-PLAN-01 | vectors | A2 | The three bounds; and in VT-PLAN-03's draws no score above its own |
| SPEC-SCORE-13 | V-COVER-013; V-PLAN-030, 060; V-TREE-027 | VT-VEC-02 | property | C4 | Whole numbers, exact, each kernel |
| SPEC-SCORE-14 | none | VT-BITS-02 | equal bits | A2 | The engine's stricter form: the nearest binary32 number |
| SPEC-SCORE-15 | V-SCO-005, 007, 009 | VT-BITS-01 | equal bits | A2 | Digests over bits; no tolerance anywhere in the runner |
| SPEC-SCORE-16 | V-MSG-056; V-PLAN-059, 061; V-TREE-041 | VT-VEC-02 | property | C4 | Eight sums, the join and the rest, each kernel |

## [Part 6. The answer](../spec/06-answer.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-ANSWER-01 | V-MSG-006 | VT-SET-02 | vectors | E1 | The engine's answers pass the schema, leaf and join alike |
| SPEC-ANSWER-02 | V-MSG-051, 056; V-TREE-027 | VT-SET-02 | vectors | E1 | Words and vectors in lists of their own |
| SPEC-ANSWER-03 | V-CHILD-003; V-MSG-006 | VT-NET-05 | simulator | H1 | An answer that names another plan is dropped and its partitions counted |
| SPEC-ANSWER-04 | V-MSG-047–048 | VT-SET-02 | vectors | E1 | The table sorted, each partition once |
| SPEC-ANSWER-05 | V-MSG-006, 052–053 | VT-SET-02 | vectors | E1 | Nothing left out of a hit |
| SPEC-ANSWER-06 | V-MSG-006 | VT-NET-13 | property | H3 | Owner, server, term, sequence and age of a copy |
| SPEC-ANSWER-07 | V-CHILD-028–031; V-REC-001–003 | VT-NET-11 | simulator | H2 | A made-up score does not come out of the hit's own counts: dropped |
| SPEC-ANSWER-08 | V-TREE-008 | VT-SET-03 | property | E1 | Ten copies: the first eight by name |
| SPEC-ANSWER-09 | V-CHILD-028–032; V-MSG-046; V-PAGE-004; V-TREE-013; V-UNL-001 | VT-SET-03 | property | E1 | Every reason appears in the draws, and `exact` never without its cause |
| SPEC-ANSWER-10 | V-COVER-001–002, 007–008; V-MSG-044, 050 | VT-SET-05 | unit | E2 | Ten states, one part each |
| SPEC-ANSWER-11 | V-COVER-001–002, 014 | VT-NET-05 | simulator | H1 | The sums hold at every level of every tree |
| SPEC-ANSWER-12 | none | VT-NET-17 | simulator | H4 | A node with an old map says so, or is found out by the count |
| SPEC-ANSWER-13 | V-ASK-001; V-BEAT-001–002; V-COVER-001–002; V-PAGE-003 | VT-SET-02 | vectors | E1 | The digests of the vectors; two askers with unlike labels, one digest, two lists; two values of `beat`, the same |
| SPEC-ANSWER-14 | V-CHILD-018; V-COVER-003, 009; V-MSG-045 | VT-SET-06 | vectors | E2 | Forty missing parts, 32 named, the bound over all |
| SPEC-ANSWER-15 | V-CHILD-014, 028–032; V-COVER-003–006, 010, 013 | VT-SET-05 | unit | E2 | Each missing part searched afterwards: where something would have changed, `no` was not said |
| SPEC-ANSWER-16 | V-ASK-002–004; V-TREE-023 | VT-SET-02 | vectors | E1 | Three askers, the word itself: `none` only with a declared list and all its labels. Before a list can be declared it is always `possible`: VT-EVID-03 at C1 |
| SPEC-ANSWER-18 | V-MSG-075; V-TREE-046–048 | VT-SET-05 | unit | E2 | A part taken away: the counts stand, and the word is `answered` |
| SPEC-ANSWER-17 | V-COVER-011–012 | VT-EVID-06 | unit | C2 | The sentence for "nothing matches" and that for "nothing found in what answered" |
| SPEC-ANSWER-19 | V-CHILD-013–014; V-MSG-087–101, 108 | VT-NET-11 | simulator | H2 | Each lie of list A told by a child: found, and named |
| SPEC-ANSWER-20 | V-CHILD-002–012, 017–032 | VT-NET-11 | simulator | H2 | Each lie of list B told by a child: found, and named |

## [Part 7. Merging](../spec/07-merging.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-MERGE-01 | V-TREE-001–003, 028–035 | VT-SET-03 | property | E1 | One sort |
| SPEC-MERGE-02 | V-TREE-004–007 | VT-SET-03 | property | E1 | Ties at each place of the order; a tie broken by partition fails |
| SPEC-MERGE-03 | V-MSG-049; V-TREE-008–009, 042–043 | VT-SET-03 | property | E1 | Which copy stays: the partition first by bytes, among true doubles |
| SPEC-MERGE-04 | V-TREE-010–011 | VT-VALUE-08 | property | D5 | Cap after doubles, before the cut |
| SPEC-MERGE-05 | V-TREE-001 | VT-SET-03 | property | E1 | No list shorter than k without its reason |
| SPEC-MERGE-06 | none | VT-SET-03 | property | E1 | Every field of a hit compared before and after a join |
| SPEC-MERGE-07 | V-PAGE-005; V-TREE-012–014 | VT-VALUE-08 | property | D5 | Exact, or `cap_ran_out` where a longer list shows it |
| SPEC-MERGE-08 | V-CHILD-008–009; V-MSG-035; V-PATH-001–006 | VT-SET-06 | vectors | E2 | A part covered twice, one not asked for; and with lying nodes in VT-NET-11 |
| SPEC-MERGE-09 | V-PAGE-001–002, 004–007 | VT-SET-07 | property | E2 | Page after page equals the long list |
| SPEC-MERGE-10 | V-PAGE-003 | VT-SET-07 | property | E2 | An update between two pages |
| SPEC-MERGE-11 | V-TREE-001, 028–035, 042–043 | VT-SET-03 | property | E1 | Every shape and order of arrival, copies with unlike side values too |
| SPEC-MERGE-12 | V-CHILD-023–025; V-TREE-027 | VT-SET-02 | vectors | E1 | Two channels through a tree stay two |
| SPEC-MERGE-13 | V-BEAT-001–002 | VT-LIST-03 | property | A3 | Nothing equal to the score to beat is left out |
| SPEC-MERGE-14 | none | VT-SET-02 | vectors | E1 | No list of a third kind leaves a leaf or a join |
| SPEC-MERGE-15 | V-TREE-024–026, 038, 046, 054–055 | VT-VALUE-06 | property | D3 | Joined counts hold the truth over the parts that answered |
| SPEC-MERGE-17 | V-PLAN-067 | VT-SET-07 | property | E2 | The 1,001st group: no cursor, and the answer says the list goes on |
| SPEC-MERGE-16 | V-CHILD-016; V-COVER-002, 008, 011–012 | VT-NET-05 | simulator | H1 | Silent and refusing children are counted, and the answer comes in time |
| SPEC-MERGE-18 | V-CHILD-001–015, 017–027 | VT-NET-11 | simulator | H2 | One liar among honest children: his partitions `invalid`, their hits all there |

## [Part 8. Messages](../spec/08-messages.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-MSG-01 | V-MSG-001–004, 006–011, 013–014, 027–028, 036, 080–081, 115, 117–118 | VT-NET-03 | vectors | H1 | Every type of message |
| SPEC-MSG-02 | V-MSG-017–021 | VT-NET-03 | vectors | H1 | A name twice, NaN, 1e400 |
| SPEC-MSG-03 | V-MSG-024, 026 | VT-NET-04 | fuzz | H1 | One byte over the size, one level too deep, and the memory used to find out |
| SPEC-MSG-04 | V-MSG-022, 025 | VT-NET-03 | vectors | H1 | Half a surrogate; two spellings of é stay two texts |
| SPEC-MSG-05 | V-CAN-009–012; V-MSG-023, 082–086 | VT-NET-03 | vectors | H1 | 2^53 is refused |
| SPEC-MSG-06 | V-MSG-052, 057; V-NUM-001–010; V-PLAN-016 | VT-KERN-01 | vectors | A1 | The 16 vectors of numbers; 0.1 refused in VT-NET-03 |
| SPEC-MSG-07 | V-CAN-001–007; V-MSG-102 | VT-PLAN-01 | vectors | A2 | The eight canonical vectors |
| SPEC-MSG-08 | V-MSG-030, 033, 043, 067 | VT-NET-03 | vectors | H1 | Messages with two faults: the earlier one is named |
| SPEC-MSG-09 | V-MSG-029–030, 114, 116 | VT-NET-03 | vectors | H1 | A later protocol: `cannot_speak` with the list |
| SPEC-MSG-10 | V-MSG-031 | VT-NET-03 | vectors | H1 | Unknown field at each level; `extra` unchanged through a merger in VT-NET-05 |
| SPEC-MSG-11 | V-MSG-043; V-PLAN-002, 004 | VT-NET-03 | vectors | H1 | A question with one thing the node cannot do is refused whole |
| SPEC-MSG-12 | V-MSG-010, 032 | VT-NET-03 | vectors | H1 | Codes only from the list; the reasons read in review |
| SPEC-MSG-13 | V-CHILD-016; V-COVER-008; V-STATE-001–011 | VT-SET-06 | vectors | E2 | The eleven vectors of states |
| SPEC-MSG-14 | V-MSG-034, 063, 068 | VT-NET-05 | simulator | H1 | Each child's time less than its parent's, by the events' log |
| SPEC-MSG-15 | V-MSG-009 | VT-NET-05 | simulator | H1 | Cancel before, during and after the answer |
| SPEC-MSG-16 | none | VT-NET-17 | simulator | H4 | A circle ends in `no_depth` |
| SPEC-MSG-17 | V-FETCH-001–004; V-MSG-007–008 | VT-NET-08 | rights | H2 | A right taken away between search and fetch: `not_found` |
| SPEC-MSG-18 | V-MSG-002–003 | VT-NET-03 | vectors | H1 | The card is compared with the runner's report of the same build |
| SPEC-MSG-19 | none | VT-NET-05 | simulator | H1 | Doubled answers, one kept |
| SPEC-MSG-20 | none | VT-NET-25 | unit | H1 | A host offered a connection that is open, or whose other end is not proved, sends no byte of the question. How good the protection is: the review VT-NET-15 |
| SPEC-MSG-21 | V-CHILD-015; V-MSG-085; V-PLAN-081 | VT-NET-04 | fuzz | H1 | Random and mutated bytes: a refusal each time, and the next good message answered |

## [Part 9. Rights, ownership and freshness](../spec/09-rights-ownership-freshness.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-RIGHTS-01 | V-FETCH-002; V-TREE-023, 037 | VT-RIGHTS-02 | rights | A2 | Equal answers with and without hidden documents, before any counting |
| SPEC-RIGHTS-02 | V-ASK-001; V-TREE-023 | VT-RIGHTS-02 | rights | A2 | Documents that need two labels, askers who hold one |
| SPEC-RIGHTS-03 | none | VT-NET-08 | rights | H2 | A hidden and a missing partition get the same bytes |
| SPEC-RIGHTS-04 | V-ASK-001, 003 | VT-RIGHTS-02 | rights | A2 | Byte for byte, sequence and digest set aside |
| SPEC-RIGHTS-05 | V-MSG-037–042, 054–055, 058–062, 064–066, 069–074, 076–081 | VT-NET-08 | rights | H2 | Each fault of a right by itself; the signature is the host's |
| SPEC-RIGHTS-06 | V-MSG-037–038, 059 | VT-NET-08 | rights | H2 | A right that ends while the question runs |
| SPEC-RIGHTS-07 | none | VT-NET-08 | rights | H2 | The merger may see more and the answer does not |
| SPEC-RIGHTS-08 | V-MSG-005, 012 | VT-NET-09 | rights | H2 | Counts over the visible part only |
| SPEC-RIGHTS-18 | V-ASK-002–003 | VT-NET-09 | rights | H2 | A document with a label outside the declared list: refused at the write; the list never worked out from the documents |
| SPEC-RIGHTS-09 | none | VT-NET-22 | simulator | H5 | The old owner comes back and is refused |
| SPEC-RIGHTS-10 | none | VT-NET-13 | property | H3 | Changes of a lower term, after a higher one was seen |
| SPEC-RIGHTS-11 | V-CHILD-017; V-COVER-014; V-FRESH-008–010; V-MSG-006, 107–108 | VT-NET-13 | property | H3 | The age by a clock that is set, over two copies in a row |
| SPEC-RIGHTS-12 | V-CHILD-010, 017, 019–022; V-FRESH-001–010 | VT-SET-06 | vectors | E2 | The ten vectors of freshness |
| SPEC-RIGHTS-13 | V-MSG-014, 070 | VT-NET-13 | property | H3 | A copy without leave is not made; labels applied. The leave itself is asked in review |
| SPEC-RIGHTS-14 | V-ERASE-001–004; V-MSG-015–016, 111–113 | VT-NET-13 | property | H3 | Text looked for in every file of the copy after `erased` |
| SPEC-RIGHTS-15 | none | VT-NET-13 | property | H3 | The clock set one second past the day |
| SPEC-RIGHTS-16 | none | — | review | — | What a program does with a text cannot be seen from here. The text stands in a field of its own; the host's prompt is read in review |
| SPEC-RIGHTS-17 | V-MSG-008 | — | review | — | Needs a signature the project has not chosen (VQ-109). The bytes to be signed are in VT-PLAN-01 |
| SPEC-RIGHTS-19 | V-MSG-109–110 | VT-NET-03 | vectors | H1 | The 1,000th receiver passes, the 1,001st is refused; a cover too long for a message is refused before it is sent |

## [Part 10. Hardware](../spec/10-hardware.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-HW-01 | none | VT-BITS-01 | equal bits | A2 | One digest on every machine tried, of the scores and of whole answers |
| SPEC-HW-02 | none | VT-MACH-01 | equal bits | F1 | Each setting can be forced and is named in the report |
| SPEC-HW-03 | none | VT-MACH-01 | equal bits | F1 | The whole suite under every setting, outputs compared |
| SPEC-HW-04 | V-MSG-010 | VT-MACH-03 | unit | F1 | A hot or weak machine changes the time and nothing in the plan or answer |
| SPEC-HW-05 | none | — | review | — | No approximate method is planned in any step. If one comes, VT-VEC-02 becomes its recall test |
| SPEC-HW-06 | none | VT-MACH-06 | equal bits | F3 | One to sixteen threads |

## [Part 11. Versions and change](../spec/11-versions.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-VERS-01 | none | VT-DOC-01 | vectors, model | today | Old vectors stay in the suite and pass |
| SPEC-VERS-02 | none | — | review | — | There is one version. From 1.0 on: pairs of versions, as VT-NET-21 |
| SPEC-VERS-03 | V-MSG-029 | VT-NET-03 | vectors | H1 | A message of another 0.x is refused |
| SPEC-VERS-04 | none | — | review | — | About the history of files. Review: the list of changes beside the vectors |
| SPEC-VERS-05 | none | — | review | — | A duty in time of whoever publishes; nothing to run |
| SPEC-VERS-06 | none | — | review | — | A list to tick off, with a second implementation nobody has written |
| SPEC-VERS-07 | none | VT-DOC-01 | vectors, model | today | Rules and vectors name each other; what breaks for whom is read in review |

## [Part 12. What this specification leaves free](../spec/12-left-free.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-FREE-01 | none | — | review | — | A promise of the text to others. Review: no vector looks inside |
| SPEC-FREE-02 | none | VT-PLAN-03 | property | A2 | The engine's shortcuts give the values of the plain walk |
| SPEC-FREE-03 | none | — | review | — | About a claim. Review |

## [Part 13. How documents are cut into passages](../spec/13-passages.md)

| Rule | Vectors | Engine test | Layer | Step | Judgement |
| --- | --- | --- | --- | --- | --- |
| SPEC-PASS-01 | none | — | review | — | About names over time. Review of any change of a number in a cutter |
| SPEC-PASS-02 | V-CUT-001–003, 018–019, 055–057 | VT-CUT-02 | vectors | A1 | Endings in capitals, no ending, a name that is only an ending |
| SPEC-PASS-03 | V-CUT-004, 020–023, 050–051 | VT-CUT-02 | vectors | A1 | Each of the ten ends of lines, by itself and in pairs |
| SPEC-PASS-04 | V-CUT-005, 024, 048, 054 | VT-CUT-02 | vectors | A1 | Tamil and emoji at the size limit |
| SPEC-PASS-05 | V-CUT-005–007, 024–027, 047 | VT-CUT-02 | vectors | A1 | Sums of 1,600 and 1,601; a line of 5,000 |
| SPEC-PASS-06 | V-CUT-008–009, 025–027, 047, 053 | VT-CUT-02 | vectors | A1 | Short windows where three lines back would stand still |
| SPEC-PASS-07 | V-CUT-010–011, 028–029, 048 | VT-CUT-02 | vectors | A1 | Windows that are blank; mixed ends of lines |
| SPEC-PASS-08 | V-CUT-011, 028 | VT-CUT-02 | vectors | A1 | Blank first and last lines keep their numbers |
| SPEC-PASS-09 | V-CUT-012–013, 030–033 | VT-CUT-02 | vectors | A1 | The closing line at 100 and at 101; the mark at the beginning in both cutters |
| SPEC-PASS-10 | V-CUT-014, 034–037, 052 | VT-CUT-02 | vectors | A1 | A shorter closing run, another character, no end |
| SPEC-PASS-11 | V-CUT-015, 022, 031, 038–041, 049, 054, 058–059 | VT-CUT-02 | vectors | A1 | Seven signs, no space, a list item above a line of `-` |
| SPEC-PASS-12 | V-CUT-001, 016–017, 042–046, 049–054 | VT-CUT-02 | vectors | A1 | Fences of 1,600 and 1,601 across a window's edge |

## Weakest point, by its author

One test is named for each rule, the one I hold for the strongest. A row says "this rule is looked at there", not "this rule is proven there". The rows of the network lean on a few large tests of the simulator: if VT-NET-05 is written carelessly, a dozen rules lose their guard at once. And the rows for messages, rights and copies describe tests of code nobody has designed in depth; they will change when it is.
