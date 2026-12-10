# Evidence pack replay (offline prototype)

This is the retrieval-only first slice of the S7-T5 answer-replay proposal
([PR #29](https://github.com/ilamgumaran/search-simpli/pull/29)). It gives the
implementer a baseline before changing the contract or running a model.
It changes no Zig behavior or frozen fixtures. The Python driver uses the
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
binary and contains only aggregates. Repeating against the same binary in a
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
Next, use a held-out set and a pinned model to compare correct answers with
valid support, qualified abstentions and actual prompt tokens. Scope and model
work stay outside this slice.

## Initial Linux run (Zig 0.16.0, ReleaseFast, engine `f0ff5023`)

Complete-evidence cases with prefix packing (38 tuning cases require evidence
on each surface; unsupported requests remain in that denominator):

| Surface | 2,048 bytes | 4,096 bytes | 6,000 bytes | All citations checked |
| --- | ---: | ---: | ---: | ---: |
| Direct CLI | 15 | 17 | 17 | 132, none invalid |
| Indexed tool | 21 | 23 | 23 | 139, none invalid |

Backfill and dedup + backfill recovered **no additional complete cases or
required parts** at any budget and used more content bytes than prefix.
At 4,096 vs 6,000, prefix preserved the observed complete-case and part
counts and sent 24.7% fewer content bytes on the CLI and 23.3% fewer through
the indexed tool in aggregate. Each surface still had six cases with known
forbidden support at 4,096 bytes. These results support taking prefix at
4,096 bytes as a **candidate for a pinned-model replay**, not changing the
runtime default or treating a retrieval count as an answer result.
