# Evidence pack replay (offline prototype)

This is a retrieval-only measurement on the S7 tuning cases, and it stands by
itself. It was written beside the S7-T5 answer-replay proposal
([PR #29](https://github.com/ilamgumaran/search-simpli/pull/29)), which is
open: whether a model replay belongs in the plan at all, with which model, at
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
binary. It contains aggregates and IDs of public tuning cases only, never passage text. Repeating against the same binary in a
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

## Paired budgets and local-model smoke

The v2 report adds `paired_prefix` for the 4,096 vs. 6,000-byte prefix packs.
Both use the same retrieved units and coverage envelope. The report counts
retained/lost required parts, complete cases lost, and forbidden support
added/dropped; it lists affected public tuning IDs. Known incomplete searches
and those without any coverage disclosure are counted separately, not inferred
from trimmed passages. A generic incomplete flag counts as disclosure, not as
a verified reason or proof of complete coverage. Tests exercise the replay
entry point with a blind held-out case and a planted invalid citation.

On the same 44 tuning cases at engine `c71d54bd` (Linux x86-64, Zig 0.16.0
ReleaseFast), two runs produced byte-identical reports. Across 32 direct and
38 indexed paired requests, the smaller prefix lost zero required parts and
changed no forbidden-support cases. Both surfaces disclosed something on all
25 expressible cases known to be incomplete; that says nothing about the
correctness or specificity of each disclosure. All 271 citations read back.

The optional model smoke uses six invented cases outside the frozen suites,
three each in Tamil and English. Each pair has the same question, retrieval
order, coverage label and prompt template. A whole-passage boundary is
deliberately placed between the budgets. The fixture tests a supported early
answer, a tail answer that needs the larger pack, and a qualified incomplete
answer. This diagnoses the pipeline; it does not grade the actual 44-case
tuning suite or establish broad answer-quality equivalence.

Use the official [Qwen2.5-0.5B-Instruct Q4_K_M GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67)
and [llama.cpp b12977](https://github.com/ggml-org/llama.cpp/releases/tag/b12977).
The script verifies the GGUF SHA-256, launches the supplied server on loopback
only, records the executable digest, and records the server's actual
`usage.prompt_tokens`. No model or download is needed for default tests.
```sh
python3 scripts/evidence_model_smoke.py --server /path/to/llama-server \
  --model /path/to/model.gguf --log /tmp/simpli-model-server.log
python3 -m unittest tests.test_evidence_pack_replay tests.test_evidence_model_smoke
```

One CPU-only smoke run (b12977, x86-64, temperature 0, seed 7):

| Fixture language | 4,096 / 6,000 total prompt tokens | Correct raw values, 4,096 / 6,000 | Grounded answers | Correct abstentions |
| --- | ---: | ---: | ---: | ---: |
| English | 2,122 / 2,707 | 1 / 2 | 0 / 0 | 0 / 0 |
| Tamil | 4,721 / 6,152 | 0 / 0 | 0 / 0 | 0 / 0 |

The smaller pack saved tokens on this invented workload, but on English it
excluded the later evidence and lost one correct raw value. This model never
produced a correct value with a valid citation or a correct abstention.
That is not evidence for changing a default or a general judgment about
the model's Tamil performance.
