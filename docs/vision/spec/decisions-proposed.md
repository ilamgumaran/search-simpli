# Decisions this draft puts to the maintainer

**Status: Proposed.** None of these is taken. Until they are, the text is written on the recommendation. They continue the vision's [register](../decisions.md); a later task joins the two.

| Id | Question | Recommendation, and why | Refused | Where |
| --- | --- | --- | --- | --- |
| **VD-30** | How are weights and scores written in JSON, and how is a plan hashed? | A number must *be* a binary32 number as written (`1.2000000476837158`, not `1.2`); hashes are taken over a canonical form with numbers as hexadecimal bits. No reader has to round, and no language has to print decimals like another | Bits as text everywhere (unreadable); an existing canonical JSON, which prescribes how to print decimals | SPEC-MSG-06, 07 |
| **VD-31** | How large may whole numbers be? | 2^53 − 1. JavaScript cannot tell larger ones apart in JSON | 64 bits as the outline had; numbers as text | SPEC-MSG-05 |
| **VD-32** | What about a field nobody knows? | Refused everywhere, except inside `extra`, which never has an effect. It is VD-17 carried to its end | `features_needed`, where the sender must know what an old receiver may not | SPEC-MSG-10, SPEC-PLAN-04 |
| **VD-33** | A ladder of levels, or roles? | Four roles (alone, leaf, merger, asker) and six options | L0 to L4: no step for one who only asks or only merges | [Part 1](01-scope-and-conformance.md) |
| **VD-34** | Shall an answer carry a digest of the data it searched? | Yes, 32 bytes. Then "same plan, same data, same answer" can be checked on two messages. Its price: it moves when hidden documents change ([VQ-108](open-questions.md)) | A list of all sequence numbers: long | SPEC-ANSWER-13 |
| **VD-35** | May "the missing could have changed this" be yes or no only? | Three values: `no`, `no_as_of_cards`, `yes`. A bound from an old card is weaker than one from the plan | Two values, where the weaker one would have to be `yes` and would say less than is known | SPEC-ANSWER-15 |
| **VD-36** | The same key with two contents: one result or two? | Two, each with its origin. The vision says both in two places | The newest wins (clocks); the highest sequence wins (two owners have no common sequence) | SPEC-DATA-09 |
| **VD-37** | **Principles 3 and 5 contradict each other to the letter.** How is principle 3 worded? | "Nothing is missing in silence, **except what the asker may not know of; there the answer says only that his rights may leave something out**" | Saying that something was hidden, which breaks principle 5; saying nothing, which breaks 3 | SPEC-ANSWER-16 |
| **VD-38** | When is a list with a second cap exact? | When enough remain **or** the tree had no more. It sharpens VD-24 | VD-24 as worded: every small collection would carry a warning | SPEC-MERGE-07 |
| **VD-39** | Do the Unicode version and the way of cutting passages belong to a collection's identity? | Yes, both. Otherwise two instances disagree in silence about words and counts | Only the analyser's name | SPEC-TEXT-01, SPEC-DATA-10 |
| **VD-40** | The limits (k 1,000, 64 groups, 1 MiB and so on) | Take them as first values and look again after a trial network. No measurement stands behind them | None at all, which breaks principle 8 | [Part 4](04-plan.md), [Part 8](08-messages.md) |

**VD-37 comes first.** It touches a principle, and a change to one is the maintainer's alone.
