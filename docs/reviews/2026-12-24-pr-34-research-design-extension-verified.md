**ALL EIGHT FINDINGS HOLD; FOUR WEIGHTS I WOULD LOWER (R2, R5, R6, R8). The file can be merged as a record of a review.** None of the eight reopens a finding of pull request 33, and none stops a task that may start today. R1, R4, R5 and R7 are to be mended before step H1, R2 before E2, R3 before C2. R6 and R8 are a sentence each. I tried a mend for R1, R4 and R7 in memory: no expected value of the 493 vectors changes. Only R4 needs a ruling on a word the specification does not have yet. All the counts the review gives of the repository hold. Of its ten proposals, two run into rulings the maintainer has already made (query expansion: "not now"; the semantic cache: "parked"), and three more contain a sentence that goes against a rule or a recorded choice of the vision.

# Pull request 34 verified: the research-led design extensions, and the recheck R1 to R8 (24 Dec 2026)

**Who.** Claude Opus 5.6 (`claude-opus-5-6`). The specification, the model, the design and the corrections under review were written by the same model, so my agreement with them counts for little. What counts below is what was run, and the sentence that was opened.

**What.** Pull request 34 adds one file, `docs/vision/reviews/2026-12-24-research-design-extension.md` (269 lines; not on `main`, so no link here), by a model of another vendor. Checked at its head `6ed0b2d6`, which is `main` at `2776ac78` and that file.

**Run** (Python 3.9.6; no Zig, no device, no network):

- The five vision modules, by the review's own command: `Ran 91 tests in 17.250s`, `OK (skipped=1)`. The skipped one is the long run of the retention model.
- `check_no_home_paths.py`, `check_requirements.py`, `check_layers.py`, `git diff --check origin/main...HEAD`: all exit 0.
- Links of the review file: it has 16 web links and no relative one, so none can be broken. The web links were not opened.
- Own scripts in `SCRATCH/pr34/`, each run from the root of the worktree as `PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python3 SCRATCH/pr34/<name>.py`: `r1`, `r2`, `r2c`, `r3`, `r4578`, `r6`, `mends`, `counts`. Output below is as printed, with `...` where it is shortened. `r2` ends with an error in its last part, a slip of mine in the script; `r2c` does that part.

## The eight findings in short

| Id | Verdict | Whose fault | Smallest mend | Needs a decision | Weight: review's, mine |
| --- | --- | --- | --- | --- | --- |
| [R1](#r1-a-stale-child-without-a-hit) | Confirmed, and wider than stated | Specification (list B), model, missing vectors | One sentence in list B: with `max_age`, `oldest` meets it too | No. The half for `at_least` is VQ-310 | High, **High for H1 on**; nothing before H1 meets it |
| [R2](#r2-a-cursor-of-another-set) | Confirmed | Design | A digest of the set's names beside the cursor; a limit on the raw text | Small: it adds a member to the cursor of VD-90 | High, **Medium** |
| [R3](#r3-a-copy-of-a-piece-that-was-cut) | Confirmed, and there is a second hole | Design | Say what `also_in` holds after a cut, and where copies go when their first one is left out | No | Medium, Medium |
| [R4](#r4-a-score-that-its-own-counts-do-not-give) | Confirmed | Specification (it does not say what a drop does to `exact`), missing vectors | Say it; refuse a score above the plan's bound; vectors through the whole path | **Yes, small:** a ninth reason, or an old one widened. No VD exists | Medium, Medium |
| [R5](#r5-an-answer-to-another-question) | Confirmed, as the gap the review calls it | Specification text and missing vectors; the design has the rule | One sentence on `id` and sender; one that sets a hedge apart in SPEC-MERGE-08 | No | Medium, Low |
| [R6](#r6-numbers-the-parser-rounds) | Confirmed: the text does not say it | Specification text | One sentence in SPEC-MSG-05: the value is the nearest binary64 | No | Medium, Low |
| [R7](#r7-a-child-with-another-merge-class) | Confirmed: it breaks SPEC-MERGE-18's own reason | Model, and list B is silent | List B: a list is of the class that was asked for, today `score` | No, until a second class can be asked for | Medium, Medium |
| [R8](#r8-the-word-that-stood-in-the-title) | Confirmed | Specification text (SPEC-ANSWER-07 says more than the evidence holds) | Say that the evidence proves the score and not that the document passes | No for the sentence; a new field would be one | Medium, Low |

**Would a mend change a vector's expected value?** `mends.py` puts each check into the model in memory, runs all 493 vectors, and then the model test in which honest answers must pass:

```text
none 493 []
R1 oldest meets max_age: changed [] honest trees True
R7 class score only: changed [] honest trees True
R4 recomputed for every hit (here the whole child falls): changed [] honest trees True
R8 every must group shown, evidence as it is today: changed [] honest trees False
```

So R1, R4 and R7 change none. The last line says that R8 cannot be mended by a check alone: with today's evidence it would refuse honest answers. For R5 and R6 the mend is text and new vectors. R2 and R3 are in the design, which has no vectors.

## R1. A stale child without a hit

**Confirmed.** The review's reproducer, run as printed, then with other ages (`r1.py`; the columns are the children's states, `answered`, `oldest`, `missing_could_change`; `max_age` is 60):

```text
reviewer: [None, None] 2 {'partition': 'p1', 'age_seconds': 9999} no
no hit, oldest age None ([None, None], 2, {'partition': 'p1', 'age_seconds': None}, 'no')
no hit, oldest age 60 ([None, None], 2, {'partition': 'p1', 'age_seconds': 60}, 'no')
no hit, oldest age 61 ([None, None], 2, {'partition': 'p1', 'age_seconds': 61}, 'no')
WITH hits, row and oldest age 60 ([None, None], 2, {'partition': 'p1', 'age_seconds': 60}, 'no')
WITH hits, row and oldest age 61 (['invalid', None], 1, {'partition': 'p2', 'age_seconds': 0}, 'yes')
WITH hits, row and oldest age None (['invalid', None], 1, {'partition': 'p2', 'age_seconds': 0}, 'yes')
```

60 is right and 61 is not, so the boundary itself is sound; the check is only not made when no hit names the part.

**It is wider than the review says.** The child need not be without hits. In V-COVER-001 one child covers three parts. The hits come from two fresh ones; the third holds nothing and is 9,999 seconds old:

```text
rows [('p1', 0), ('p2', 0)] oldest {'partition': 'p3', 'age_seconds': 9999} hits 3
hits from fresh parts, a stale part without: [None] 3 0 no
```

**The sentence that decides.** SPEC-RIGHTS-12: such a partition "MUST NOT be searched and MUST be counted as `too_old`". List B of SPEC-ANSWER-20 asks only that "every row of the table meets the question's `fresh`". `oldest` is no row of the table. So the message says in plain sight that it breaks the rule, and no sentence tells the parent to look.

**Mend.** In list B: "Every row of the table, **and with `max_age` also `oldest`**, meets the question's `fresh`." One line in `check_answer_to`. Vectors: no hit at 60, 61 and `null`, and the case of three parts. SPEC-ANSWER-19 already demands that no row is older than `oldest`, so the one number is enough for all parts. With `at_least` the answer names no term and no sequence for a part without a hit, and nothing can be checked (run: accepted); that is VQ-310. As the review says, a child that lies about `oldest` is not found.

**Weight.** High for H1 on. A set in one process (E2) takes no `fresh`.

## R2. A cursor of another set

**Confirmed, by reading and by a trial in the model.** `design/several-indexes.md`, "The calls", promises `INVALID_ARGUMENT` for a cursor "of another set of names". By "Pages" the cursor holds the plan's id, the place, the groups, `data_digest` and `labels_digest`. No name of an index is among them, and the member `local` holds only `both` and a restriction by roots. `data_digest` is over the names *and* their states, and any difference in it means `moved`, which is no refusal. So the promise cannot be kept with what is stored.

`r2.py` makes page one of V-PAGE-001 over `p1` and `p2` and asks for page two of other sets:

```text
cursor members ['data_digest', 'groups', 'labels_digest', 'place', 'plan_id'] canonical bytes 446
same set -> accepted [['d', 0, 'p2', '00000000'], ['e', 0, 'p2', '00000000']] []
same set, last part one state on -> accepted [['d', 0, 'p2', '00000000'], ['e', 0, 'p2', '00000000']] ['moved']
last part renamed, same content -> accepted [['d', 0, 'zz-other', '00000000'], ['e', 0, 'zz-other', '00000000']] ['moved']
last part replaced by another, empty one -> accepted [] ['moved']
last part taken out of the set -> accepted [] ['moved']
```

A set that went one state on and another set give the same word. Two things lessen it, and the review names neither: the page is labelled `moved` and not silent, and a question with *words* mostly fails for another reason. Its weights come from the summed counts of the set, so another set mostly means another plan and a refusal. V-PAGE-001 has no words.

**The same fact is a fault the review did not see.** If an index of the *same* set gets one more file, the counts change, so the weights and with them the plan's id (`r2c.py`: `same words, one other weight: same plan_id? False`). The host sends the question again with the cursor, the engine makes the plan anew, and the cursor is one "of another question". So for a question with words the promised `moved` can hardly ever be said; page two is refused after each update that changes a count in it. The design must say whether the first page's weights are kept, and where.

**The raw size.** Confirmed: the limit of 262,144 bytes is on the canonical form, which exists only after decoding. A cursor of 446 canonical bytes, padded with spaces:

```text
raw JSON 1048971 base64 1398628 canonical 446 limit 262144
```

"Too long" in the table of errors names no number for the text. In a message SPEC-MSG-03 bounds it; at the call of a set nothing does.

**Mend.** The digest of the sorted names (and of `per_index`) goes into `local`, which is hashed into the plan's id, or beside `labels_digest`; it is compared before `moved` is worked out. A greatest length of the base64 text is checked before decoding. Cases in VT-SET-07 and VT-SET-10: a name exchanged, added, taken out; the same set after an update that changes no count and after one that does. No rule of the specification changes. It touches VD-90 (the cursor's form), whose answer has not been given; the text of that decision needs one more member.

**Weight.** I would say Medium: one process, one host that passes its own cursor to a wrong set, a labelled answer.

## R3. A copy of a piece that was cut

**Confirmed.** `design/evidence.md`: step 6 takes copies out of the row *before* step 7 cuts. "What `also_in` holds" says: "its own first and last line, and in `of` the lines of *this* piece it repeats." So `of` is held to the piece, and the copy's own lines are not. None of the worked cases has a copy and a cut together.

I wrote steps 6 and 7 anew from the text, as small as these cases need (`r3.py`; not the author's model, which is not in the repository). 40 lines of 9 bytes, best line 15, `max_bytes` 256:

```text
worked case of the text, a 1-40 alone
  pieces [('a 3-27', 249, 'cut', 'copies as picked', [])]
with an equal copy b 1-40
  pieces [('a 3-27', 249, 'cut', 'copies as picked', [('b', 1, 40)])]
copy broken into 20 lines of two
  pieces [('a 3-27', 249, 'cut', 'copies as picked', [('b', 1, 20)])]
   the piece starts at w03 aaaaa ; b line 2 is 'w03 aaaaa w04 aaaaa'
   the piece ends at w27 aaaaa ; b line 14 is 'w27 aaaaa w28 aaaaa'
```

(The counters, all 0, are left out here.) The piece has 25 lines, and the copy is cited with 40. In the third case *no* run of whole lines of `b` equals the piece: the last one always brings the words of line 28. So "clip the copy as well" is not always possible, as the review says.

**A second hole, not in the review.** If the pick that stands for its copies is itself left out, the copies are gone without a trace:

```text
the FIRST is one long line, its copy has 40 short ones
  pieces [] {'by_budget': 0, 'line_too_long': 1} copies in no piece and no count [('b', 1, 40)]
first copy does not fit the budget, so its double goes too
  pieces [('s 1-1', 200, ...)] {'by_budget': 1, 'line_too_long': 0} copies in no piece and no count [('b', 1, 20)]
```

This breaks the design's sentence "Every pick is so in a piece, in an `also_in`, or in exactly one of these counts". In the first of the two, an empty packet is given although the copy, with the same words in short lines, could have been cut to fit.

**The review's remark on old text** holds too. A piece of a file that has become unreadable shows its older text (`file_state` says so), while proof 4 asks that "every piece equals the file's lines". The oracle has to compare with the text the index was made from.

**Mend.** After a cut a copy stays in `also_in` only with the lines that repeat the piece exactly after joining white space; else it is left out and counted. A pick left out takes its copies into the same count. Three worked cases, all for VT-EVID-04. Before C2. A plain correction; Medium is right.

## R4. A score that its own counts do not give

**Confirmed.** `r4578.py` on V-CHILD-001 (columns: states, hits with the score's bits, `why_not_exact`, `missing_could_change`):

```text
untouched ([None, None], [['b', 0, 'p1', '40912796'], ['c', 0, 'p2', '4076a82d'], ['a', 0, 'p1', '4024701e']], [], 'no')
recomputed 4.5360822677612305 joined ([None, None], [['b', 0, 'p1', '41200000'], ['c', 0, 'p2', '4076a82d'], ['a', 0, 'p1', '4024701e']], [], 'no')
bound of the plan 11.000167846679688
score 1000.0, above the bound: ([None, None], [['b', 0, 'p1', '447a0000'], ...], [], 'no')
```

The review's two numbers are exact. **My variant is worse:** the score may lie above what the plan can give at all, and nobody objects. And with `k` 1, the false hit pushes out the honest one; the asker then obeys SPEC-ANSWER-07 and drops it:

```text
k 1 honest ([None, None], [['b', 0, 'p1', '40912796']], [], 'no')
k 1, false 10.0 in child 1 ([None, None], [['c', 0, 'p2', '41200000']], [], 'no') left after the drop of SPEC-ANSWER-07: [] reasons []
```

An empty list, exact, and nothing missing could have changed it. That is false.

**What decides.** SPEC-ANSWER-07: an asker "SHOULD do so and MUST drop a hit whose score its own counts do not give". List B: "there one hit falls, and not the whole answer." Both are clear about the hit. Nothing says what becomes of the list, and none of the eight reasons of SPEC-ANSWER-09 fits: `fewer_than_k` is said by a leaf or a merger that sent less than it had. V-REC-001 to 003 test the arithmetic, not the way through receive, join and finish.

**Mend.** (1) A sentence: a list from which a hit was dropped so is not `exact`, and the flag says `yes`. (2) In list B: no score is above the bound of SPEC-SCORE-12, which costs one comparison. (3) Vectors through `join_children` and `finish`: dropped with a healthy sibling, and dropped at `k` 1. **Needs a ruling:** the reason's word, since the list of reasons is closed. The other way, the whole child is `invalid`, needs no new word and changes no vector (see the table of mends), but goes against list B's sentence. Whether an untrusted peer turns SHOULD into MUST belongs to VD-06.

## R5. An answer to another question

**Confirmed as what the review calls it:** a gap of the helper, the contract and the tests, not of the node's design.

```text
id previous-query [None, None]
from test:somebody-else [None, None]
ids of the two children ['q1', 'q1']
the children swapped ['invalid', 'invalid']
one partition to two children:
  Refused invalid: one partition was given to two children
```

Answers exchanged between two children are caught, by the cover. An old answer to the same plan and cover is not. The design has the rule: "An answer is taken only for a waiting child of a known ask and only for partitions that child was given; anything else is dropped and counted" (`design/instance-among-others.md`). The specification has only SPEC-MSG-15 (a late answer after `cancel`) and SPEC-MSG-19 (two answers with one `id`). None says that the `id` must be the question's. A stranger who builds from the text alone will not know.

**The second half holds in the letter.** SPEC-MERGE-08: a parent "MUST NOT name one partition to two children". The design's step 7 sends "one hedge to another copy". `distributed-search.md` makes the peace ("only ever asked **by the same parent**, which takes one answer"), the specification does not.

**Seen on the way:** the design's record holds an `id` of "1 to 128 characters"; the schemas of `search` and `answer` allow 64.

**Mend.** List B: `id` is that of the question, and the sender is the child that was asked. SPEC-MERGE-08: a second copy asked in place of the first is not a second child; one of the two answers is taken. Vectors for the first, a case with a hedge in VT-NET-05 for the second. Weight Low: whoever follows the design is safe, and phase 6 has time.

## R6. Numbers the parser rounds

**Confirmed that the text does not say it.** `r6.py`, the review's two and mine:

```text
1.00000000000000001                1
1e-400                             0
0.99999999999999999                1
1.0000000000000002                 1.0000000000000002
9007199254740991.4                 9007199254740991
9007199254740991.5                 invalid: a whole number beyond 2^53 - 1
0.000000...(403 signs)             0
4294967295.0000001                 4294967295
1e400                              invalid: a number too large
time_ms 120.00000000000000001 120
time_ms 120.5 invalid: $.time_ms: not integer
k 50.00000000000000001 -> 50 plan_id still fits
```

SPEC-MSG-05 speaks of "a number whose value is whole" and not of whose value: the digits' or the parser's. Its neighbours lean one way. SPEC-MSG-02 refuses what is "too large for binary64", SPEC-MSG-06 speaks of "the binary64 number nearest to it", and SPEC-MSG-07 hashes the binary64 bits. The model follows that reading throughout, and any ordinary JSON reader does the same.

**Mend.** In SPEC-MSG-05: "The value of a number is the binary64 number nearest to what is written." Three vectors: `1.00000000000000001`, `1e-400`, `9007199254740991.4`. A plain correction. Exact reading of the digits would ask every implementer for a parser of his own. Weight Low: no honest sender writes such a number.

## R7. A child with another merge class

**Confirmed.** Whichever child differs, the whole question ends:

```text
rank (0,) Refused invalid: lists of different classes do not join
rank (1,) Refused invalid: lists of different classes do not join
rank (0, 1) ([None, None], [...], ['ranks_only'], 'no')
rescored (0,) Refused invalid: lists of different classes do not join
```

SPEC-MERGE-18 gives as its reason: "one false child must cost its own part and nothing else. Refusing the whole question would let any child end every question". That is what happens here. SPEC-MERGE-12 forbids only that a mixed list be *called exact*. Two children that both say `rank` to a question that never asked for it are accepted, and one may then send its hits in any order, since the check of order is not made for that class.

**Mend.** List B: "a list is of the merge class the question asked for; in this version that is `score`." A child with another falls alone, by the machinery that is there; no vector changes. Vectors: one child `rank`, one `rescored`, both. Classes in the question belong with step H6 (VD-06, VD-03). Medium is right, before H1.

## R8. The word that stood in the title

**Confirmed.** V-TREE-015, group 0 `amber` is a `must`, and stands in b's title only as far as passage 0 is concerned:

```text
b 0 402e2f81 {'counts': [[1, 0, 1]], 'lengths': {'body': 10}, 'title_counts': [], 'title_length': None}
b 2 41065a4e {'counts': [[0, 0, 1], [1, 0, 2]], 'lengths': {'body': 10}, 'title_counts': [[0, 0, 1]], 'title_length': 1}
b0 alone passes all checks: ...
hits in tree vectors 147 whose evidence does not show a must group 1 ['V-TREE-015']
```

The hit is right, the score is right, and its evidence does not show why it was let through. SPEC-ANSWER-07 says "for every word of the plan found", and `amber` was found. So the sentence claims more than the message holds.

**What it matters.** The evidence was made for the score. It shows no filter, no label and no value either, and a leaf can invent counts anyway ("Invented **counts** are not [found]", same rule). So nothing that was provable is lost.

**Mend.** A sentence: the evidence holds the words that made *this passage's score*, a title bonus only where it was given, and does not prove that the document passes the plan's `must` or filters. V-TREE-015's `about` can name it. The other way, a member with the title's groups for such hits, is a change of the message's form and a maintainer's matter; if it is wanted, it is cheapest before anything speaks this protocol. Weight Low.

## What the review says about the repository

Counted by `counts.py` and by reading.

| Statement | Holds? | Counted from |
| --- | --- | --- |
| "All 41 findings documented" | **Yes** | The table "The 41 findings" in [S8-T9](../tasks/S8-T9.md): 17 + 19 + 5, two of them in one row. Documented, not solved: four stay open |
| "32 fully confirmed, eight partly confirmed and one not independently checkable" | **Yes** | The [verification of pull request 33](2026-12-23-pr-33-peer-review-of-the-vision-verified.md): 14 + 14 + 4, 3 + 5, 1 |
| "493 public vectors and 181 rules" | **Yes** | The files: 493, 181 |
| "493 vectors in 23 kinds, 139 rule IDs named" | **Yes** | 493, 23, 139. The two statements do not clash: 181 rules are *defined*, 139 of them *named by a vector* |
| Four network blockers: H14, H15, H16, M16 | **Yes** | F-110, F-111, F-112, F-113 in the [failure register](../vision/failure-register.md#found-by-the-outside-review-open-before-the-network) |
| "The maintainer's 65 decisions" | **Yes** | 65 ids with a row or a heading. None has been taken |
| "91 tests, 1 skipped" | **Yes** | Run here: 91, 1 skipped |
| E2 tail latency, B1 power cut, D3 facets "explicitly not closed" | **Yes** | S8-T9: "neither refuted nor answered here" |
| S9-T1 to T3 are tools and research, not product | **Yes** | The three files say so |

**No statement of this part fell.**

## The ten proposals

Whether to adopt any is not judged here. "New" means: I found nothing like it in `docs/vision/`. **The sources the review cites were not opened;** what they show is its word.

| Proposal | What the vision already says | What is new | Bears on | Contradiction, or a "Gap" that is wrong |
| --- | --- | --- | --- | --- |
| **§2 Inventory and coverage** | `design/evidence.md`, "What 'complete' means" and "What the index stores of files it did not search": six states, unknown counts, `known_from` walk or host, `complete` never means "every file that exists" | A sealed view with an epoch; the state of a walk that broke off; a ledger with extractor and readable ranges | VQ-321, C1, VD-04 | None. The Gap is right about the filter. "Host-supplied data only describes what a host enumerated" is said there already: "`complete` speaks of what the host named" |
| **§3 Provenance of PDF, office, scans** | `use-cases.md` §3: "Text out of PDF and office files, which is the host's work." VQ-107 asks how a place without lines is given. S7-B1 of the plan of 6 Dec is the draft for typed places | The kinds of place, their units and faults; limits of a parser; headers of a table with rows | VQ-107, VQ-121, S7-B1 | A table over the budget split by rows stands against "Tables, kept whole as one passage" (`use-cases.md`); that is a wish there and no rule. The Gap is right |
| **§4 Protected intent, alternates** | `need: must`, groups with a `reason`; D6, D7; `design/evidence.md` step 4. Reranker at the host: `use-cases.md` §3 | One contract for what may not be changed; a fixed depth for alternates; protected hits | VQ-101 (forbidden words), VQ-302 (phrases), VD-14, VD-60 | **Yes.** Query expansion was ruled **"not now"** on 23 Dec (D7 in the [plan of 6 Dec](../plans/2026-12-06-local-context-retrieval-plan.md)). And a second list of words in one answer breaks SPEC-ANSWER-19: "Each channel has at most one list." As a second question it does not |
| **§5 Packing by goals** | `design/evidence.md` steps 5 to 7, `for`, `left_out`; C3; tokens counted by the host (`use-cases.md` §3) | A scope and a state for each goal; a second policy to compare | VQ-204, VD-54, VD-83, VD-99 | None as an experiment beside the present order. The Gap is right: "the second question gets nothing in its stead in that turn". The same page refused filling by a knapsack and rules for diversity; policy 2 is neither, but near the second |
| **§6 Semantic cache, vectors** | The list cache (`design/memory-and-handle.md`); C4 and [CAP-21](../requirements/cap-21-host-supplied-vectors.md); `approximate` in SPEC-ANSWER-09 | The five stages; vectors of questions; the provider's table of abilities | VD-58, VD-60, VD-81, VQ-118, INV-01 | **Yes.** The semantic evidence cache was ruled **"parked"** on 23 Dec (D6 in the same plan). That a cache is off by default agrees with it. The Gap is right |
| **§7 Budgets and profiles** | `design/memory-and-handle.md`: `kept_bytes`, `question_bytes`, `ss_trim`; VD-85 | Three named profiles; one deadline over all stages; five distinct outcomes | VD-61, VD-85, B3, SPEC-MSG-14 | **In part.** Admission for the whole process goes against "The engine adds up nothing over handles", chosen there on purpose, and one process-wide cache was refused. The Gap "default kept tables are unbounded" is right: "tables without limit" |
| **§8 Views, revocation, buffer** | Kept generations (`design/store.md`), segments with a trigger (`design/small-writes.md`), `pending` in SPEC-RIGHTS-14, rights that end within minutes (SPEC-RIGHTS-06) | A view as a lease with an end; the difference between visible and durable; a fence at delivery; a log of changes | VD-08, VD-86, VD-90, VD-92, F-110, VQ-108 | **Yes, if made the general rule.** "Never move silently to a newer view" fits; "reject further pages" does not: SPEC-MERGE-10 labels the page `moved`, and `distributed-search.md` §13 says why. Holding back an answer after a revocation is stricter than VD-92, by which an erasure "does not end" a running question. A signed cursor is not the open JSON of "Pages" |
| **§9 Commerce by variant** | Values are one for each name (VQ-113), so a record for each variant keeps them together today; `counted` documents or groups and `adds_up` (SPEC-PLAN-19); D5 | It is said outright, with the example and the choice of a representative | VQ-113, VQ-119, VD-55, VD-57 | None. The Gap holds for the design's own example, `"size", "many": true`; it does not hold for the specification |
| **§10 Many instances** | VQ-310 (the list of states, with its bytes), VQ-311 (b) (several bounded questions), VD-94, F-111, F-112, SPEC-MERGE-18 | The digest of the assignment; one deadline and byte budget over the cells | VQ-310, VQ-311, VD-94, VD-03, VD-06 | **A departure of order:** "static managed cells first", while `gap-and-roadmap.md` has the circle (phase 6) before managed devices (phase 7). VD-09 fixes only "then the network" |
| **§11 Evidence and test matrix** | `test-plan/README.md`; VD-10; the second reader; reports in groups (VD-99) | Cost for each request with all stages; the authors' two models brought into the repository | VD-10, VD-83, VD-99, T-04 | None. That the models of the lease and of the packing are not in the repository is right (S8-T9 says so) |

**No "Gap" is wrong as a whole.** Two leave out that the documents say the same: the host's list (§2) and the unit a facet counts (§9). The cursor "never moves silently" already.

## An order for the mends

| Before | What | Who may do it |
| --- | --- | --- |
| Now, with the next correction of the specification | R1, R5, R6, R7, R8: about seven sentences, two lines of the model, some twelve vectors *(a guess)* | A plain correction |
| The same | R4: the word for a list from which a hit was dropped | The orchestrator's working assumption, for the maintainer to see |
| C2 | R3, both halves | A plain correction of the design |
| E2 | R2, and whether page two keeps the weights of page one | A plain correction of the design, with a line under VD-90 |
| H1 | VQ-310, for the half of R1 that stays open | The maintainer |

## Not checked

- **The review's sources.** No web page was opened, no cited paper or product page read. Every "reports" and "shows" in sections 2 to 10 is the review's.
- Its own run on Python 3.12.16 and its 49.7 seconds; the long run of the retention model; its recheck of H01's four scores.
- R2 and R3 against code: there is none yet. R2 was tried in the reference model, R3 in a small reading of my own that joins no neighbouring pieces and counts no groups.
- The mend for R5 was not tried in the model. The mends for R1, R4 and R7 were tried in memory only; nothing was changed.
- Whether any engine code of today is touched. The findings are about documents and the model; the Zig engine was not built or run.
- What pull request 32 proposed, on which §7 rests.

## What was read

- **Whole:** the review; the verification of pull request 33; parts 4 to 9 of the specification; the model; the test of the vectors; of the design: several indexes, evidence, instance among others, commerce, memory and handle, plan and scoring, small writes, interfaces; `distributed-search.md`, `writes-at-scale.md`, `use-cases.md`, `open-questions.md`, `decisions.md`; S8-T8; the tasks C1, C4, H0.
- **In part, by search:** S8-T9 (its table, its counts, its limits), S9-T1 to T3, `failure-register.md`, `gap-and-roadmap.md`, `design/order.md`, `design/store.md`, `test-plan/by-step.md`, the schemas of `search` and `answer`, the plan of 6 December, the first lines of the review of pull request 26, CAP-21, `research.md`, the tasks D1, D5, E2.
- **Not read:** the rest of the tasks, parts 1 to 3 and 10 to 13 of the specification, the rest of the test plan, the Zig source.
