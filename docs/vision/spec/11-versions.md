# Part 11. Versions and change

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

Devices are updated at different times, and some never. So the rules must be able to change without breaking those who still follow the old ones, and without anyone believing that two different things are the same. The means is dull and strict: **every rulebook has a name with a version, and what a name means never changes.**

## 1. What has a version

| Thing | Name | Changes |
| --- | --- | --- |
| Scoring | `bm25-w1` | never; a change is a new name |
| Analyser, cutter, vector model | `analyzer-v2`, `md-section-v1` | never; same |
| Declaration of a collection | `fields_version` | by one, by its owner |
| Protocol: messages and refusals | `major.minor`, now `0.3` | see below |
| The suite of vectors | `0.3` ([what changed](vectors/README.md#changes)) | vectors are added; an expected value never changes in silence |
| This text | the suite's number | with it |

**SPEC-VERS-01.** What a name of a scoring, an analyser, a cutter or a vector model means MUST NOT change once a version of this specification with it is approved.
*Why:* the name is all that a plan carries. If its meaning moves, wrong lists look right.
*Test:* the vectors: every scoring and word vector stays in all later suites, by `test_every_vector`.

**SPEC-VERS-02.** From protocol 1.0 on, two instances of one major version MUST understand each other, a new minor version adds only what is asked for by an option, and an instance speaks its own and the previous major.
*Why:* phones update slowly, and a realm cannot be stopped for a day.
*Test:* not testable by vector yet: there is one version. The suite will need pairs of versions.

**SPEC-VERS-03.** While the major version is 0, two instances MUST speak exactly the same version, and any version may change anything.
*Why:* a draft that promises to stay the same stops being improved.
*Test:* V-MSG-029.

**SPEC-VERS-04.** A change of an expected value in a vector MUST be a new version of the suite, with a line that says which vector, why, and who found it.
*Why:* a vector repaired in silence makes yesterday's proof worthless.
*Test:* not testable by vector: by the history of the files, in review.

**SPEC-VERS-05.** A version that ends SHOULD be announced with a date, a year before.
*Why:* a year is a first value. Whoever built on it needs time.
*Test:* not testable by vector: a duty of those who publish it.

## 2. What a 1.0 needs

**SPEC-VERS-06.** This specification MUST NOT be called 1.0 before: a second implementation of scoring, merging and message checks, in another language and by another author, passes the suite; both ran on two kinds of processor; every rule has a test or the words why not; and the maintainer has approved it (assumes VD-10 as recommended).
*Why:* a text and vectors by one author agree with each other. Only a stranger who reads the text and gets the same bits shows that the text says it.
*Test:* not testable by vector: a list to tick off.

Proposed with it, as VD-10 recommends and nobody has decided: a folder `spec/` at the top of this repository, the MIT licence for text, schemas and vectors, versions apart from the engine's. This folder lies under `docs/vision/` so that the move, if it comes, is a move.

## 3. How a change is made

**SPEC-VERS-07.** A change to this text MUST name the rule, the reason, the vectors that change or are added, and what breaks for whom.
*Why:* rules without grounds are changed back by the next reader.
*Test:* `test_rules_and_vectors_name_each_other` for the vectors; the rest in review, by the [governance](../governance.md).

A rule's number is never used twice. A rule taken back stays as a line that says so, once the text is approved. Until then, as now, numbers may still move.

## If VD-10 is decided otherwise

Another place or licence changes no rule but the paragraph after rule 06. If 1.0 is to come without a second implementation, rule 06 falls, and the honest status of the text is "what our engine does".

## What changed from the outline

"Same major: must understand each other, with `features_needed`" now begins at 1.0, and options take the place of `features_needed`.

**Weakest point, by its author.** Refusing the unknown (part 8) and letting minor versions add things (rule 02) pull against each other. I believe options settle it: ask only for what a card offers. No pair of versions exists to try it on. What crosses two versions is written down as open ([VQ-329](../open-questions.md)).
