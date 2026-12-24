# Open questions of the design

**Status: Proposed.** Part of the [design](README.md). They join the vision's [open questions](../open-questions.md) if the design is accepted. Each says how it would be answered and what waits for it.

| Id | Not known | How to find out | Waits |
| --- | --- | --- | --- |
| VQ-200 | What taking the logarithm out of the inner loop gives | Step A1: `core_bench.py` before and after, on a quiet machine | Nothing; a gain is hoped for |
| VQ-201 | How many scores and orders change by the one order of sums and by our own logarithm | Step A2: old and new side by side, all three question sets | The release of A2 |
| VQ-202 | How many users of `both` with a path prefix there are, and whether counting over all visible files ranks better or worse there | The 6 `path-prefix` cases of the 58 with `field: both`; more cases must be written | VD-50 |
| VQ-203 | Does the pack give more facts in 6,000 bytes than ten cut passages? | The new held-out set of at least 160 cases | Phase 1 |
| VQ-204 | The best number of passages a file, the "half of the best score" rule, and taking turns among questions | On the *tuning* half only; three values each | C2 |
| VQ-205 | In a network: near spellings over all vocabularies without sending them whole | Count the words within distance 1 and 2 in the project's sets; if a hundred at most, send them with counts and mark a cut | Phase 6 |
| VQ-206 | The step "share of the largest possible score": is one share right for short and long questions? | WANDS with an invented shop's figure; look at how many results share a step | D6 |
| VQ-207 | Does one length for all fields of a product cost quality against lengths for each field? | WANDS, reference only, before any format | Nothing planned |
| VQ-208 | The ratio (20) of `fuzzy-v2` | A set of 100 misspellings and 100 rare true words | D7 |
| VQ-209 | Time of the walk with three clauses and five facets | A benchmark of the loop alone, step D2 | Phase 2's target |
| VQ-210 | How often a phone's update touches waiting entries only, so that kept files help | Counters in the app's own log over a week | The worth of B2's shortcut |
| VQ-211 | Bytes of a real `MANIFEST` with the section table, and whether d3's reader is really 300 to 400 lines | Step B1 | VD-51 |
| VQ-212 | Growth of corrections for removed passages in a segment | A generated month of changes | Segments |
| VQ-213 | Does `sysctl`, `getauxval` or `cpuid` ever name a feature that then fails? | Self-check results from every device tried | Phase 5 |
| VQ-214 | Does the model answer better when given the coverage sentence? | A small paid run with a frozen set, by the maintainer's leave (INV-01 keeps it outside the engine) | Nothing; it would tell if the sentence is worth its words |
| VQ-215 | How much of phase 6 falls on the host app | A paper trial with the app's own code before `net/` is begun | Phase 6 |
| VQ-216 | Is the order "first occurrence in the question" free of surprises for words joined by folding? | Vectors of the specification's part *the plan* | A2 |

## Weakest point, by its author

The two that decide most, VQ-203 (is the pack better?) and the vision's VQ-03 (does routing save?), are both only questions. If either says no, a good part of the parts d or i is not worth building.
