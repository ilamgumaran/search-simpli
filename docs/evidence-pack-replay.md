# Evidence pack replay (offline prototype)

This is a retrieval-only measurement on the S7 tuning cases, and it stands by
itself. It was written beside the S7-T5 answer-replay proposal
([PR #29](https://github.com/ilamgumaran/search-simpli/pull/29)), which
merged as a record on 10 Dec 2026 (`11c9dfaa`, as
[the proposal file](proposals/s7-t5-evidence-and-answer-replay.md)): whether a model replay belongs in the plan at all, with which model, at
whose cost, and whether tokens may gate anything are the maintainer's
questions, and nothing here answers them. (Framing corrected at the merge,
9 Dec 2026, after [the review](reviews/2026-12-09-pr-30-offline-evidence-pack-replay.md),
findings 1 to 3.) It changes no Zig behavior or frozen fixtures. The Python driver uses the
repo's existing standard-library scorer; the retrieved passages come from
the real Zig `searchd`.

## Run it

From the repository root with Zig 0.16.0:

```sh
(cd zig && zig build -Doptimize=ReleaseFast)
python3 scripts/evidence_pack_replay.py \
  --searchd zig/zig-out/bin/searchd --scratch /tmp/simpli-pack-replay-1 \
  > /tmp/simpli-pack-report-1.json
python3 -m unittest discover -s tests -p test_evidence_pack_replay.py
```

Scratch must be empty or absent. It holds the existing invented local-context
corpus and a fresh index. The report hashes the fixture, generated corpus and
binary and contains only aggregates and, in the comparison below, a tuning case's id and its results at the two budgets (never a query or an expected answer). Repeating against the same binary in a
different empty directory should produce identical JSON. Nonzero exit on
request errors or invalid citations. An unsupported scope is instead counted
as not expressible, never retried at a wider scope.

## What is compared

Use existing S7-T2 tuning rules (44 cases, including seven previously seen at
baseline); the held-out cases are **not sent or scored**. Collect each
expressible request once per surface (direct CLI and indexed tool protocol via
`serve`, not an MCP transport run). Compare three packing policies over the
same ordered passages at 2,048, 4,096 and 6,000 UTF-8 content bytes. A scan hit
includes one byte for its newline, as in the existing scorer.

| Policy | What it does |
| --- | --- |
| Prefix | Existing scorer rule: take whole passages until the next won't fit, then stop. |
| Backfill | Skip a passage that won't fit and continue in order. |
| Dedup + backfill | Also skip exact repeats of an already included passage at the same source and locator; keep the same words when cited at distinct locations. |

All citation text and locators stay unchanged; check every retrieved citation
against the fixture, even if it does not enter a pack. Report complete evidence
(all required parts), parts found, known forbidden paths, and negative cases
that get any passages. A complete-evidence count alone does not exclude known
forbidden support: review both paired counters. Content-byte totals do not
include the envelope and are not model token counts. Keep established coverage
and navigation grading in the existing scorer.

**Limit:** this is not an LLM answer, abstention, security, performance or
production-readiness benchmark. A tuning result cannot approve a new default.
A later step with a held-out set and a pinned model (correct answers with
valid support, qualified abstentions, actual prompt tokens) is only possible
if the maintainer decides the open questions of PR #29 that way; it is not
planned by this document. Scope and model work stay outside it.

## Initial Linux run (Zig 0.16.0, ReleaseFast, engine `f0ff5023`)

Complete-evidence cases with prefix packing (38 tuning cases require evidence
on each surface; unsupported requests remain in that denominator):

| Surface | 2,048 bytes | 4,096 bytes | 6,000 bytes | All citations checked |
| --- | ---: | ---: | ---: | ---: |
| Direct CLI | 15 | 17 | 17 | 132, none invalid |
| Indexed tool | 21 | 23 | 23 | 139, none invalid |

Backfill recovered **no additional complete cases or required parts** at any
budget and used more content bytes than prefix. Dedup + backfill equals
backfill in every cell, and that says nothing about dedup: the 70 answers
hold no exact-citation duplicate and no repeated text at any locator, so the
dedup arm had nothing to remove. Testing it needs a workload with repeats.

At 4,096 vs 6,000, prefix preserved the observed complete-case and part
counts and sent 24.7% fewer content bytes on the CLI and 23.3% fewer through
the indexed tool in aggregate. **These data do not single out 4,096.** For
every case that is complete at all, the shortest complete prefix is at most
2,266 bytes, so any budget from 2,266 bytes up keeps 17 and 23; the equality
of 4,096 and 6,000 is already in the S7-T2 baseline. Of the 32 and 38
answers, the top-10 passages exceed 2,048 bytes in 9, 4,096 in 6 and 6,000 in
5 per surface, so the byte saving is what any lower cap gives on those few
answers, and packing changes nothing in the others. The 2,048 column shows
where the cap first binds (two multi-source cases). Each surface still had
six cases with known forbidden support at 4,096 bytes. Nothing here changes
the runtime default, favours one budget, or is an answer result. (The second
and third paragraphs were corrected at the merge, as above; the figures added
are the review's, measured on macOS arm64 with byte-identical reports.)

**Tests (S6-T40, closing the review's finding 4):** `replay()` and `main()`
are run by tests. An end-to-end test against the real `searchd` observes every
request and asserts that only the 44 tuning ids are sent (no other case id,
and no query of a case outside the tuning split), no request error, no invalid
citation, the counts of the table above and equal reports from two empty
folders; it is skipped when `SEARCH_SIMPLI_NO_ZIG=1`. Unit tests with stubbed
answers (no `searchd`) assert that an invalid citation or a request error makes
the exit status nonzero, that only tuning ids are asked for, that a non-empty
or existing-file `--scratch` is refused before anything is written, and that a
case with a must-not-cite path and no required part found is not complete.

## Case-by-case comparison of 6,000 and 4,096 bytes (S6-T43)

The report's `paired_prefix` block (schema `evidence-pack-replay-v2`) packs
each answer's passages twice by prefix, at 6,000 and at 4,096 content bytes,
and puts every case in exactly one of four cells: complete at both, at
neither, only at the larger, only at the smaller. It also counts required
parts lost, and forbidden support dropped or added, and lists the tuning cases whose result differs (`changed_cases`: each case's id and its results at the two budgets, no query and no expected answer). It is a measurement, not
a gate, and it sends nothing new: the same retrievals, tuning cases only
(a case outside the tuning split makes the comparison refuse). The design is
[pull request 31](https://github.com/ilamgumaran/search-simpli/pull/31)'s,
taken as [its review](reviews/2026-12-09-pr-31-evidence-budget-pairs-and-model-smoke.md)
set (findings 5, 6 and 8): its coverage counters are not taken, they describe
the search and not the pack.

What it can show is limited by construction. The smaller pack is always a
prefix of the larger, so "only at the smaller" and "forbidden support added"
are zero whatever the data. That nothing was lost is a measurement: the
required parts found by prefix packing are 21 on the direct surface and 27
through the tool at 4,096 and at 6,000 alike (the report's `budgets` block;
the complete-case counts above do not show it). Like those totals it does not single out 4,096: any cap
from 2,266 bytes up keeps every case that is complete at all. "At neither"
holds every case that is not complete, including negative cases and cases
with no required part.

Measured here (macOS arm64, Zig 0.16.0, ReleaseFast, engine at `7cec7d9a`;
two reports are compared by the end-to-end test), tuning cases only:

| Surface | Paired cases | At both | At neither | Only at 6,000 | Only at 4,096 | Parts lost | Changed ids |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Direct CLI | 32 | 17 | 15 | 0 | 0 | 0 | none |
| Indexed tool | 38 | 23 | 15 | 0 | 0 | 0 | none |

Forbidden support dropped 0 and added 0 on both surfaces. The pull request's
and the review's figures for these cells (32 and 38 paired cases, nothing
lost, no changed case) are the same; the pull request's coverage-disclosure
counts are not reproduced because that part is not taken, and its
`retained_required_parts` is not reported. The counts are pinned by the
end-to-end test of this section, and by stubbed tests of each cell.
