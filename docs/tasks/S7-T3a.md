# S7-T3a: the index size budget script reads today's index, and a test keeps it so

**State:** filed by the orchestrator, 7 Dec 2026, from `main` at `1b98fe64`, on a finding of [S7-T3](S7-T3.md)'s builder; branch `task/S7-T3a`; not started · **Depends on:** nothing ([S7-T3](S7-T3.md)'s harness calls the script and records its failure until this is merged) · **Size:** S · **Builder:** Sonnet 5.5 · **Validator and reviewer:** one Opus 5.5 look (documents and a script; no engine code)

## Why

`scripts/index_size_budget.py` ([S6-T3](S6-T3.md)) splits an index directory
into its parts, so every byte is accounted for. It stops on every index the
engine writes today with `documents-1.hybseg: payload length mismatch`: it
reads the documents record and the source section as they were, and the
engine has since moved both on. The script has no test and no CI step, so
nothing noticed. The measured baseline therefore reports an index's size by
file only.

## What

### Rulings (orchestrator, 7 Dec 2026)

1. The script reads every section the engine writes at `main`, by the format
   documents under `docs/` (name each document and version you used); where a
   format document is itself behind the code, say so and list it (do not
   rewrite format documents here beyond a note of what is missing).
2. `budget` still refuses when a file's parts do not sum to its size.
3. A test (`tests/test_index_size_budget.py`, run by CI as the others are)
   builds an index with the built `searchd` from a small generated folder,
   with and without the file-name index, after a full build and after an
   update, and asserts the script accounts for every byte of every file; it
   is skipped, as the repository's other engine tests are, when no engine can
   be built. Shown failing on `main`'s script first.
4. The measured baseline's harness needs no change to pick the split up
   (check that; if it does, say what).
5. No engine code changes.

## Standing rules

As [S7-T3](S7-T3.md).

## Report (builder fills in)

## Verdict (reviewer fills in)
