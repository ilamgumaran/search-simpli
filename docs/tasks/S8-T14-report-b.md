# S8-T14: report of author B

The rulings are in [S8-T14.md](S8-T14.md). This part stands in a file of its own because another author writes there at the same time; the orchestrator joins them.

## Report of author B

**Who and where.** Claude Opus 5.6 (`claude-opus-5-6`), 24 December 2026, on `task/S8-T14-research` from `a2129e1b`. Documents only. No outside page was opened and nothing was downloaded, so no published figure was checked against its source by me.

### What was written

The ten pages of [the research track](../vision/research-track/README.md): the README, three files of sources, four hypotheses, [the protocol](../vision/research-track/benchmark-protocol.md) and [the outlines of papers](../vision/research-track/papers.md).

**The questions registered,** in short; the full sentences stand on the pages:

| | Question |
| --- | --- |
| HYP-1 | Is there one fixed margin, at most `1 + 2^-16`, with which a block's bound is never below a real binary32 part, for every plan allowed? |
| HYP-2 | At 1,700 files, do one base and one delta write at least 5 times fewer text bytes for a change, overhead counted, with equal answers and no mixed crash state? |
| HYP-3 | Can a scan of bytes, with at most 1 full vector in 100 read at the median, give the same list bit for bit as a scan of all full vectors? |
| HYP-4 | Are the first 10 places final after a quarter of the postings for half of the three-word questions, and does going on give the full answer at under 10 % more work? |

### The three files of sources: nothing else changed

Each was made by a small Python program that replaces exact strings, each of which must occur once, and adds one line and its blank line under the title. Lines that differ from the researcher's file, by a diff:

| File | Lines before | Lines after | Lines replaced | Lines added |
| --- | --- | --- | --- | --- |
| sources-1 | 322 | 324 | 4, the programs' places at the end | 2 |
| sources-2 | 251 | 253 | 3, two that name a program and one that names a folder of pages | 2 |
| sources-3 | 398 | 400 | 0 | 2 |

- `bound_check.py` and `term_check.py` both became `scripts/research/bound_margin.py`; `sim2.py` became `scripts/research/delta_model.py`. The old names stand in brackets.
- Two things have no place in the repository and the text now says so: `sim.py`, a first try that was not used, and `r2-pages/`, the text of the papers read.
- The sentence "not in the repository and without a test there" in sources-1 stays. The added line says that it was so when it was written.

### The rows filed

- **[The store, section 6](../vision/design/store.md#6-bounds):** one sentence after the claim it corrects.
- **VQ-341** (the margin), **VQ-342** (the order of writes on Apple devices), **VQ-343** (two parts or segments, and the target for bytes written), **VQ-344** (what counts say once a search skips), in [the open questions](../vision/open-questions.md), with one sentence in the paragraph that says where rows came from.
- **F-114** in [the failure register](../vision/failure-register.md). F-80 is near it: "an upper bound was rounded down". I judged that it does not cover this. Its limit is "bounds are rounded up", and this fault passes that limit, since a corner rounded up by one unit in the last place can still lie below a real score.

**Two files outside my list had to change,** because a test of the repository counts the failures: [by failure](../vision/test-plan/by-failure.md) got a row for F-114 and its count (114; 98 with a test, 16 with none), and `docs/vision/README.md` its number of ways to fail (113 to 114). Nothing else moved in either. If another branch files a failure too, these counts meet at the merge.

### Places that arrive from other branches

A test here refuses a link whose file is missing. So these stand as names in code marks and **not** as links. They can be made links after the merge:

- `docs/vision/reviews/2026-12-24-evidence-product-design-brief-answered.md`
- `scripts/research/bound_margin.py`, `scripts/research/skip_count.py`, `scripts/research/delta_model.py`
- `tests/test_research_bound_margin.py`, `tests/test_research_skip_count.py`, `tests/test_research_delta_model.py`

`docs/vision/README.md` does not list the new folder: that line was not in my task.

### What I ran again

From the researchers' own folders, read only:

- The bound programs: every count of the page on HYP-1 came out again, and the three smallest examples.
- The counting program, all three runs (5,000 passages; 100,000 local and not local): every row used came out again, and all answers equalled the exhaustive ones.
- The model of the delta: both tables came out again.
- By hand: the margin's arithmetic, the cost of vectors, the sizes of samples, the pilot's price and the break-even. No error found. **I am of the same family of model as the researcher, so my reading of the proof is not the second reader it asks for.**

### Differences and judgements worth a look

1. The project's formula for "not worse" and the researcher's give 871 and 873 questions, and so on. The plan rounds 2.802 to 2.8. Nothing else differs.
2. The phone's `keep_generations: 2` keeps the previous files after a power cut, but no call opens an older generation. So "never prune the last one" helps only once something can open it. The page on HYP-2 says so; the researcher left it as a thing to check.
3. The proof for candidate 3a holds as written only if the question stays in full numbers. I added that as the author's note.
4. The recommendations in VQ-341 to VQ-344 are mine, from the researchers' files. None is a decision.
5. `fsync(2)` and the entry for `F_BARRIERFSYNC` in `fcntl(2)` were read on this Mac. What Apple's web pages and forum say comes from the researcher.

### What was read

- **Whole:** the brief, its verification, the three researchers' files, S8-T14.md; the store, small writes, plan and scoring, the machine, memory and handle, evidence; the specification's part 5; adaptation; the test plan's data; governance; publication and recovery; CAP-21; tasks C2, C4, T-07, G1, G2, G3; the bound programs and the delta model.
- **In part:** the open questions, the failure register, the decisions, by failure, by step, `skip_count.py`, the traceability test, an instance among others, several indexes, commerce, research, decision 0006, the specification's parts 6 and 7, S6-T68, tasks G4 and B1b, the five-year judgement. **Only the lines that matched a search** were read of the measured baseline, S6-T39's review and D0.

### What could not be written

- No figure of researcher three was checked against its page. All that came through the small-model tool are marked **[check]**.
- No agreed time for a first question on a phone was found, so candidate 3b has no number there.
- No text corpus for 3a is named beyond WANDS: the researcher named none.

### Weakest point

The marks. Nearly all pass and stop marks are one researcher's proposals and rest on no measured need. They are worth having before a run, but the maintainer or a tester should move them now if they are wrong; after the first run they may not be moved.
