# Part k: music, banking, personal and general search

**Status: Proposed.** Part of the [design](README.md). It follows the vision's [use cases](../use-cases.md) and asks one thing only: **does one of them change a structure chosen in parts a to j?** Where none does, nothing is designed.

## What exists today

None of these has a data set, a user or a measure in the project. Personal search is the exception: it is what the phone app does now.

## Music

| Need | Change to a structure |
| --- | --- |
| Records: title, artist, album, language, year | None: records with values (part e) |
| "Beatels", names in other scripts | None: planner members (`fuzzy-v2`, synonyms with a weight). Sound-alike words would be one more reason code |
| Popularity beside relevance | None: a side value and `score_step` |
| One line for a song in ten releases, two per artist | **Yes, already taken in:** nested caps (part e). Release within artist is exact; "same recording" across artists crosses, and stays with the asker |
| Artist weighs more than album | **Would change** the passage's one length into one for each field: lengths, averages and weights for each. Left out ([VQ-207](../open-questions.md)). The plan's `body, title, name` weights have room for two more by a new plan version, not without |
| Lyrics by a half-remembered line | None: phrases with gaps are `find`'s matter |
| Sound itself | Vectors from the host. None |

## Banking

| Need | Change to a structure |
| --- | --- |
| A right for each account, not for each folder | **Yes, a limit to name:** labels work, but one set of labels for each of a million customers breaks the table of 64 sets a root. Then every question counts exactly, or the counts leak. For that case: one partition for each customer or branch, which the design allows; not a table of a million sets |
| Exact amounts and dates | None: `decimal`, `date`, no floating point |
| Every match, provably | `require_complete`, exact ranges by a full walk of values. None |
| Who asked what, when | The host keeps it. The answer carries `plan_id`, states and coverage, enough to repeat a question on a kept generation. None |
| Deleting for certain | The removal plus a merge that rewrites the segment, then `erased` (parts g and i). Before segments every update rewrites the text, so an erased text is gone when the last older generation is pruned **and no handle that was opened on one is open any more**. Until then the answer is `pending` with its reason, never `erased` ([VD-92](../decisions.md#asked-after-the-outside-review)). **To be said to the host:** kept generations and open handles hold it until then |
| Encryption at rest | The system's. A store of our own encryption would end memory mapping. Refused for now |

## Personal search

| Need | Change to a structure |
| --- | --- |
| Files whose text is not on the device | None: the waiting list; it drove part b |
| Newest first, "last spring" | Dates from the profile as a filter (part d). **Sort by date for files** needs the plan's order keys to accept a profile field: `field` 0xFF01 = modified, 0xFF02 = first date. A small opening, taken into [part e's](commerce.md) `OrderKey` |
| Messages and calendars: many tiny entries | **One caution:** records (part e) with `date` values, in an index of their own. As files they would bring 100 bytes of state for 40 bytes of text |
| A stolen or lost device | The host's. The core keeps no key |

## General search

Many owners, many languages, plain-language questions.

| Need | Change to a structure |
| --- | --- |
| Words of languages without spaces | An analyser of a new name; the plan carries it, one index holds one. Two analysers in one question means two plans and joining by rank: class C. None now |
| Quality of a source | A side value for each partition, used as an order value inside a realm. No global score (VD-21) |
| Several thousand parts with no required word | None: the budget and `not_asked` (part i). **It does not become cheap by design** |

## How it is proven

Nothing is built for these, so nothing is proven. The check is a review: each row marked "None" is read against the structures at the end of phase 2, before the table of kinds is used for the first time in a release.

## What it needs from the maintainer

Nothing now. VD-20 as assumed: banking stays possible, not a goal.

## Weakest point, by its author

"None" is easy to write for a use nobody has. Music and banking have had no one in the room who knows the trade.
