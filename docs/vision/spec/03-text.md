# Part 3. Text analysis

**Status: Proposed.** Part of the [draft specification](README.md). Nothing here binds a build.

A search engine does not compare texts, it compares **words**. So everybody has to cut text into words in the same way. If one device takes "X-ray" as one word and another as two, a question made on the first finds nothing on the second, and nobody is told. This part fixes one way to cut, called `analyzer-v2`, and says what happens
between instances that use another.

## 1. The rules between instances

**SPEC-TEXT-01.** The analyser MUST be named in the collection's declaration, and a name MUST always mean the same words for the same text, including the version of the Unicode tables behind it.
*Why:* Unicode gains letters every year. A new table under the old name changes words in silence.
*Test:* the vectors of the kind `words` for `analyzer-v2`, by `test_every_vector`.

**SPEC-TEXT-02.** The asker MUST make the words of a plan with the analyser of the collection, and an instance whose data was made with another MUST refuse the plan as `cannot_run_plan`.
*Why:* a refusal is seen in the report. Words that do not meet are not.
*Test:* V-PLAN-007.

An implementation in another language may build `analyzer-v2` from the rules below, or declare its own under its own name. In the second case it can hold collections, and join only questions made for that name. An asker that knows both may ask twice, with two plans; the two lists are then joined by rank and labelled `ranks_only`.

## 2. `analyzer-v2`

The Unicode tables are those of version **13.0.0**. The steps, in order:

**SPEC-TEXT-03.** The text MUST first be brought into the normal form NFC, and then the variation selectors U+FE00 to U+FE0F and U+E0100 to U+E01EF MUST be removed.
*Why:* `é` can be written as one sign or as two, and a reader sees no difference.
*Test:* V-TEXT-002, V-TEXT-004.

**SPEC-TEXT-04.** A word MUST be a longest run that starts with a letter or digit (general categories `L*`, `Nd`, `Nl`, `No`) and goes on with letters, digits and marks (`Mn`, `Mc`); everything else ends it.
*Why:* marks carry the vowels of Tamil, Hindi and many other scripts. Without them words fall apart.
*Test:* V-TEXT-001, V-TEXT-003, V-TEXT-008 to V-TEXT-011.

**SPEC-TEXT-05.** The joiners U+200C and U+200D MUST belong to a word when they stand inside it and a letter, digit or mark follows, and MUST end it otherwise.
*Why:* in several scripts they change how a word is written, so they carry meaning inside a word and none at its end.
*Test:* V-TEXT-007.

**SPEC-TEXT-06.** Every character MUST then be folded by itself: to its simple case folding if that is one character, else to its lower case if that is one, else left as it is.
*Why:* `Boot` and `boot` are one word. Folding one character to one keeps places in the text countable. `Straße` and `STRASSE` stay two words here, and an asker may put both into one group.
*Test:* V-TEXT-001, V-TEXT-005, V-TEXT-006, V-TEXT-012.

**SPEC-TEXT-07.** The length of a field MUST be the number of words these rules give, repeated words counted each time.
*Why:* it goes into the score. A rounded or compressed length gives other bits.
*Test:* `test_a_plan_of_weights_with_the_title_part_keeps_todays_order`, which takes the lengths from today's index of the J2 set.

## 3. What stays with the asker

**SPEC-TEXT-08.** Spelling, other forms of a word, accents left out, synonyms and near words MUST be worked out by the asker and written into the plan as members of a group; a leaf MAY offer near words in `word_counts` and MUST NOT use them by itself (assumes VD-03 as recommended).
*Why:* each leaf knows only its own words. Two leaves correcting `addidas` by themselves would answer two questions.
*Test:* SPEC-PLAN-01 for the leaf, that is every vector of the kind `tree`, by `test_every_vector`; the asker's own art is not testable by vector and is measured on judged questions.

Today's engine does this at the leaf, from its own dictionary. It is the largest change between today and this text ([conformance](conformance-of-today.md)).

## If VD-03 is decided otherwise

Rule 08 turns round: each leaf expands by itself, and lists of two leaves are of class `rank` at best.

## What changed from the outline

The outline named an analyser that does not exist and promised the true one. It is `analyzer-v2`, as `zig/src/core/analyzer_v2.zig` has it. That its Unicode version belongs to the name is new here, and today's documents do not yet promise it.

**Weakest point, by its author.** The model reads the categories from Python's own tables and not from 13.0.0. I could run only one version, which happens to be 13.0.0 (Python 3.9.6), so the vectors keep to old and settled characters. The repository's checks also run newer Pythons with newer tables; a character that changed would fail there. And languages without spaces between words (Chinese, Japanese, Thai) get whole sentences as one
word. That is a known weakness of today's engine, and this text makes it a rule.
