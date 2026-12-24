# D7. Misspellings that somebody else made too

- **Step:** D7 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for A2, and the set D-MISS
- **Depends on:** A2
- **Tools first:** T-04
- **Needs from the maintainer:** nothing; switching it on as a default for shops would be his
- **Size:** S: about 200 lines (a guess), and a day for the set
- **Who:** builder Sonnet 5.6; the set by a hand that is not the builder; one tester Opus 5.6; the orchestrator reviews and merges
- **What moves:** a rule by the name `fuzzy-v2`, off unless asked for; contracts, the package number. Each is the maintainer's
- **Phone:** no

Rules that hold for every task: [here](README.md#rules-for-every-task).

## Why

Today a near word is tried only when nobody has written the typed one. In a shop's catalogue somebody always has: "addidas" stands in one product text and hides the thousands that are spelt right. `fuzzy-v2` also looks when the word is held, if a near one is far more common. The danger is a rare true name beside a common word, so the bar is set on those.

## What

By [words](../design/commerce.md#words).

**Part 1. The set, then stop.** (100 and 100 are the whole set; 50 and 50 of them are held out.) D-MISS by [its row](../test-plan/data.md): 100 misspellings a person really makes, and 100 rare true words that look like common ones, English and Tamil; half held out through T-04. Words from D-WANDS and D-J2, mistakes from a published list or by hand, never from anybody's log. The held-out half goes to the keeper before the builder sees the first.

1. A rule in `planner.zig`, and nowhere else: a near word at distance 1 joins the group with weight 0.5 if it is at least 20 times as frequent as the typed one, both of at least 5 letters, neither with digits. The typed word keeps weight 1. The ratio is chosen on the tuning half, from at most three values ([VQ-208](../open-questions.md)).
2. The answer says that it happened, and by which word.
3. The same in the reference.

## Not in this task

Any change of `fuzzy-v1` or of a default for files. Distance 2. Words that sound alike.

## Acceptance

1. VT-QUAL-12, held-out half: **no** true rare word's result falls out of the first three (0 of 100 over both halves), and more misspellings found in the first ten than with `fuzzy-v1`, by a sign test at 5 %. With 50 held-out cases the test needs a clear gain; say before the run how many.
2. Without the option: every answer byte-equal and no cell of the five-run rule fails.
3. The bits of the vectors that name `fuzzy-v1` do not move.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-QUAL-12 | quality | D-MISS |

**Tools needed first:** TB-04 ([T-04](T-04-held-out-keeper.md)).

## Stop and ask

- One true word lost from the first three.
- The rule needs a word list of the language to work: that is another design.

## For the tester

- **Words of your own:** thirty names of small firms, Tamil and transliterated names, product codes with letters only, brand names one letter from a common word.
- **In a question of several words,** where the near word joins one group: does it change which words count as found?
- **Two near words of equal frequency; a near word one count under and over the ratio.**
- **An index of 50 files,** where 20 times as frequent means nothing.
- **Rights:** the frequency must be of what the caller sees; else he learns that a hidden word is common.
- **The time** of a question whose every word is held: v1 never searched near words for it, v2 always does.

## On a phone

Nothing beyond the library's size.

## Risks

- **Most likely to go wrong:** the set's mistakes are invented by someone who knows the rule.
- No entry of the register names it. The nearest harm is a true name that loses its place.

## Least sure of

The time. Each held word now costs a search for near ones in the whole word list, and the design does not count it.
