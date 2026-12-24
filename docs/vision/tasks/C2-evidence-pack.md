# C2. The evidence pack, for one question

- **Step:** C2 of the [order of work](../design/order.md)
- **State:** Proposed, not started
- **Ready:** waits for A0, A2, C1, C0 frozen, VD-54; VD-83 and VD-99 before it is judged
- **Depends on:** A2, C1, C0, and A0, which the order of work says opens it
- **Tools first:** T-04, T-06, T-07
- **Needs from the maintainer:** VD-54, VD-83, VD-99 (table below); and what becomes of S6-T27, which is on its branch
- **Size:** M to L: about 700 lines (a guess)
- **Who:** builder Sonnet 5.6, one tester Opus 5.6, who alone runs the held-out half; the orchestrator reviews and merges, and takes the phone figures
- **What moves:** one operation `evidence_pack` with its tool schema, one exported name `ss_evidence_pack`, a Dart method, the contracts' minor number, the package number. Each is the maintainer's. No format; no present answer
- **Phone:** yes, before release

Rules that hold for every task: [here](README.md#rules-for-every-task).

| Decision | Written on the recommendation | If the maintainer decides otherwise |
| --- | --- | --- |
| [VD-54](../decisions.md) | A new operation; nothing changes in today's calls | *Options on `search_knowledge`:* all off by default. Parts 4 and 5 change; and the design warns that an unused option has cost 6 % before |
| VD-99 | Each kind of case and Tamil are reported and are no gate | *A gate for each kind:* C0 needs about 160 held-out cases a kind |
| VD-83 | "Not worse" at 2,000 and 20,000 bytes means a margin of ten points | *Three points:* about 1,740 cases are needed, and C0 is ten times as large. *Or drop these two budgets from the bar* and only report them |

## Why

A language model answers from the text it is given. An app that wants to give it 6,000 bytes gets ten passages today and has to cut, join and count for itself, and it cannot say what was not searched. On the tuning half of the 58 cases, 29 of 38 are answered inside 6,000 bytes ([local-context score](../../local-context-score.md)); questions whose answer is two passages of one file were completed 0 times of 11, and 8 of 11 with S6-T27's code on its branch. After this task one call takes a question and a number of bytes, and gives whole passages with their places and an honest account.

## What

By [evidence for language models](../design/evidence.md).

**Part 1. The rules tried in Python, on the tuning half. Then stop.** On `scripts/evidence_pack_replay.py`: joining pieces that touch, joining copies, the half-score rule, passages a file of 1, 3, 5 (VQ-204). Three values each, no more. Report won and lost cases with their intervals, at the three budgets. **If nothing gains here, the step ends here,** before any Zig.

**Part 2. Copies.** `core/passages.zig` from S6-T27's branch (`findCopies`, `collapseInto`, `normalise`), used by the new call alone. If S6-T27 has been merged meanwhile, it is there already.

**Part 3.** *New* `core/pack.zig`, the nine steps of [the design](../design/evidence.md#the-steps): `leaf.run` for the best 200 with at most `per_file` a file; copies; **the packing by [its five rules](../design/evidence.md#the-packing-in-rules-that-have-one-reading), and the design's worked cases as the first tests**; `find.sharedLines` for lines that two passages share.

**Part 4.** *New* `ops/pack.zig`: the JSON in and out, C1's filter and account, **the sentence** from a small table of rules with ids, a case for each rule. `left_out` with its reasons, always.

**Part 5. The doors:** `ss_evidence_pack`, Dart, `serve`, `mcp`, `searchd pack`.

**Part 6. The judgement,** by the tester, on the held-out half through T-04.

One question; `questions` with more than one is refused until C3, by a sentence that says so.

## Not in this task

Several questions, `require_complete`, `navigation` (C3). Vectors (C4). Counting tokens. Any change of `search_knowledge` or `ss_query`.

## Acceptance

1. VT-QUAL-06, on the held-out half, the pack against ten passages cut to the same bytes: at **6,000** bytes the lower end of the 95 % paired interval **above 0**; at 2,000 and 20,000 not below **−10 points**. All three intervals and the won and lost counts are in the Report, by kind of case and for Tamil as well (no gate, VD-99), and the same against ten passages with their neighbours. **At most two attempts.**
2. VT-EVID-04: 5,000 random questions and budgets over D-TEXT and D-LOCAL, each pack taken apart by a plain checker: never over `max_bytes`; every piece equals the file's lines; no line twice; any beginning of the list is a valid smaller pack; every line, every `also_in` and every file name is in the list of files the asker may see, which the folder's maker wrote. The worked cases of the design come out to the byte. The same request gives the same bytes.
3. VT-RIGHTS-02 again, now with `evidence_pack`: with hidden files and without them every byte equal. VT-EVID-05: every call that exists answers byte for byte as before; no cell of the five-run rule fails.
4. VT-EVID-06: budgets under the first passage, and each rule of the sentence. It never says "none" when something was left out or not searched.
5. The time of one pack at 100,000 files, and the bytes of the whole answer beside the bytes of text, are in the Report. No bar.
6. VT-PHONE-01, and the time of one pack on each phone.

## Tests to write

| Test | Layer | Data |
| --- | --- | --- |
| VT-EVID-04 | property | D-TEXT, D-LOCAL |
| VT-EVID-05 | differential | D-J2, D-TEXT, D-LOCAL |
| VT-EVID-06 | unit | made cases, one for each rule |
| VT-QUAL-06 | quality | D-EVID, held-out half |
| VT-PHONE-01 | device | D-PHONE |

VT-TIME-02 and VT-RIGHTS-02 are run again. **Tools needed first:** TB-04 ([T-04](T-04-held-out-keeper.md)), TB-06 ([T-06](T-06-phone-measures.md)), TB-07 ([T-07](T-07-evidence-scorer.md)).

## Stop and ask

- After part 1, always; and there for good if the tuning half shows no gain.
- After the second attempt without the gain: then finding is the lack and not packing, and the design says so.
- A present call gets slower by the rule, though nobody uses the new one.
- A rule of the pack has to be chosen by looking at which cases win: say how often you looked.

## For the tester

- **The held-out half is yours alone.** Run it once for an attempt, report counts, name no case. Then ask yourself whether the builder can guess one from them.
- **Is the opponent fair?** Ten passages cut to the budget: cut how, in which order? The second opponent is ten passages with their neighbours; if S6-T27 is merged, score its options as a third.
- **Files of your own:** one line of 100,000 characters; `\r\n`; no last line break; two equal files in two roots, one hidden (`also_in` must not name it); a table whose head stands in another passage; Tamil.
- **Budgets:** 256; one byte under and over the first piece; 262,144; more than all matches.
- **Rights:** two neighbours in one file cannot differ, but copies in two files can. Look there for F-91.
- **Planted faults:** the shared line counted twice; the piece cut in the middle of a letter of three bytes; the account taken before the filter; a warning lost in one door.
- **The sentence:** give it with an empty pack to a person, and ask whether the folder has the answer.
- **Time of the first pack on a new handle**, and of a pack for the most common word.
- **What will be claimed:** "more complete answers in the same bytes". By how much, for which kinds of case, and for which kinds is it worse?

## On a phone

The four figures, and the time of one pack at 6,000 bytes, on D-PHONE.

## Risks

- **Most likely to go wrong:** no gain that 160 cases can show. The hope rests on 11 cases of one kind.
- Can cause F-91, F-92, F-69 and F-66. Does nothing against F-24 (planted text), and the documents must say that.

## Least sure of

That a model answers better with such a pack. Nobody has measured it here (VQ-214), and the bar above measures bytes and facts, not answers.
