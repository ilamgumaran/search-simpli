# The research track

**Status: Proposed.** Opened 24 December 2026 by [S8-T14](../../tasks/S8-T14.md), after [a design brief](../reviews/2026-12-24-evidence-product-design-brief.md) that reached the repository at the maintainer's wish. The answer to the brief lies beside this folder: [the brief, answered](../reviews/2026-12-24-evidence-product-design-brief-answered.md).

## What it is, and what it is not

It holds what others have published on four questions that matter to this engine, and for each a question that a run could refute.

- **It is research.** Nothing here is a design, a decision, a promise or a plan with a date. The design is in [design/](../design/README.md), decisions in [decisions.md](../decisions.md).
- **Nothing here is adopted.** A hypothesis that passes becomes a proposal like any other and goes its [usual way](../governance.md).
- **Nothing here is claimed as new.** The strongest sentence allowed is: *we found no published work that does this, after these searches.*

## The pages

| Page | What it holds |
| --- | --- |
| [sources-1-exact-and-elastic.md](sources-1-exact-and-elastic.md) | Researcher one, as written: finding the first *k* exactly with less work, stopping and going on |
| [sources-2-storing-and-changing.md](sources-2-storing-and-changing.md) | Researcher two, as written: storing and changing an index, crashes, flash |
| [sources-3-vectors-and-judging.md](sources-3-vectors-and-judging.md) | Researcher three, as written: vectors by cost, how evidence for an answer is judged |
| [hyp-1-bounds-for-any-plan.md](hyp-1-bounds-for-any-plan.md) | Bounds that hold for every plan in binary32; the fault in the store's page |
| [hyp-2-a-small-delta.md](hyp-2-a-small-delta.md) | One base and one small delta; the crash oracle; the order of writes on Apple systems |
| [hyp-3-vectors-by-cost.md](hyp-3-vectors-by-cost.md) | A scan of bytes that proves its answer; what vectors cost by size |
| [hyp-4-stop-and-go-on.md](hyp-4-stop-and-go-on.md) | What is final in a stopped answer, and what a token must bind |
| [benchmark-protocol.md](benchmark-protocol.md) | Total resources for each correctly grounded answer |
| [papers.md](papers.md) | Three directions a paper could take, and what would end each |

The three files of sources together are the table of related work. No joined copy is made.

## Where each hypothesis stands today

| | The question in short | State | First step that needs no decision |
| --- | --- | --- | --- |
| **HYP-1** | Does one fixed margin make a stored bound safe for every plan? | Registered. The margin is sketched as a proof and has held in the researcher's tries; **no second reader has checked it.** The design's bound without a named margin is refuted ([F-114](../failure-register.md), [VQ-341](../open-questions.md)) | The full test over the reference model (1a) |
| **HYP-2** | Do two parts write 5 times less for each change at a phone's size, exactly and safely? | Registered. A first model on invented data speaks for it; corrections and overhead are not in that model | The model with real sizes (2a) |
| **HYP-3** | Can a scan of bytes prove that its answer is the exact one, reading one full vector in a hundred? | Registered. Not begun. One paper to be read whole first | Read FEXIPRO (SIGMOD 2017), the close counterpart found at the test; the program's arithmetic on invented vectors (3a) |
| **HYP-4** | Is the first page final after a quarter of the work, and can the rest go on without a changed bit? | Registered. Not begun. It stands on HYP-1 | The count over ranges on the invented tree (4a) |

## Rules of evidence

From ruling 3 of [S8-T14](../../tasks/S8-T14.md):

1. Peer-reviewed work first, then a system's own documentation, source or engineering report.
2. Every source cited was opened, and the page says whether it was read whole, in part or as an abstract. A preprint is called a preprint. A maker's measurement of its own system is called that.
3. Results that contradict each other are both kept.
4. Nothing is cited from memory. No figure is invented.
5. Every figure says whose it is: a source's, a researcher's program, or a measurement of this repository. A model's figure is never written as a measurement.
6. **A figure read through a tool that hands the page to a small model is marked "[check]"** until someone has opened its page (ruling 22). Most of the third file's figures are of this kind.
7. No search names the project or a person.

## How a hypothesis is registered

Its page is committed **before the run**, with: one sentence that a run can refute; the mechanism; the smallest program that could refute it; the baseline, which must be able to win; the data and its licence; a pass mark and a stop mark, and whose they are; the cost.

- After the first run no mark is moved. A changed mark is a new registration, and the old one stays readable.
- The result is written into the page, also when it is a no. What lies between the two marks is called open.
- A program whose figure is used lies in the repository with a test. The researchers' programs lie in `scripts/research/`, each with a test: [bound_margin.py](../../../scripts/research/bound_margin.py) ([test](../../../tests/test_research_bound_margin.py)), [skip_count.py](../../../scripts/research/skip_count.py) ([test](../../../tests/test_research_skip_count.py)) and [delta_model.py](../../../scripts/research/delta_model.py) ([test](../../../tests/test_research_delta_model.py)). Of 128 figures of the research compared with them, 125 were equal; the three that were not are corrected where they stand ([the comparison](../../tasks/S8-T14-report-c.md)).

**When a run may start.** A program or model on invented data may start when its task is filed. These wait for the maintainer, each time: a download; a model; a paid call; a phone; and, before anything ships, a format step, a default or a public interface.

## Weakest point

The researchers, the writer of these pages and the testers are models of one family. Agreement between them is weak evidence. A second reader of HYP-1's proof should be a person, or at least another family of model.
