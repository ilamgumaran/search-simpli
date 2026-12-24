**Answered.** State at 24 Dec 2026: each of EVO-01 to EVO-06, the four statements that are half right and the seven faults found on the way has a row below; some faults are mended and some are written down as open, on the branch of [S8-T11](../../tasks/S8-T11.md); nothing here is approved. The six proposals are neither adopted nor refused.

# The durable evolution contract answered, number by number

**What this is.** The authors' answer to [the third outside reading](2026-12-24-durable-evolution-contract.md) of 24 December 2026 (pull request 35: six proposals, EVO-01 to EVO-06, with milestones and three questions to the maintainer). [Governance](../governance.md#5-how-to-dispute-or-propose) says a review is never edited afterwards. This file is the answer. The review is unchanged.

**Who.** Rulings: the orchestrator. Verification by running or reading: Claude Opus 5.6, [here](../../reviews/2026-12-24-pr-35-durable-evolution-contract-verified.md). Mends: Claude Sonnet 5.6. These are one vendor's models and the reviewed texts were written by the same, so our agreement with ourselves counts for little. What counts is what was run.

**The verdict.** No statement of the review about the repository is plainly false; four are half right. Each proposal starts from something real, and most of what it asks stands in the vision under another name. Seven faults that the review did not name were found on the way. The review's author ran nothing and says so. **The review's sources were opened by nobody here:** what they show is the review's word.

## The six proposals

A row says what stands already and what would be new. Whether anything new is built, in which form and in which order, is the maintainer's.

| Id | Verified how | What the vision already says | What is new | Goes to | Meets a recorded rule, recommendation or ruling |
| --- | --- | --- | --- | --- | --- |
| EVO-01, choosing a version | Run: cards, `hello` messages and unknown members against the schemas and the model | [Part 8](../spec/08-messages.md), SPEC-MSG-09, 10, 11, 18; SPEC-SCOPE-07; SPEC-VERS-02, 03; [part 11](../spec/11-versions.md) names the tension itself. Scorings and analysers in a card are open names already | Which of two common versions is taken; open names for the other lists of a card; a frozen first envelope; a pair of versions as a fixture now | [VQ-329](../open-questions.md); step H1 | "A request lists required capabilities" is `features_needed`, which [VD-32](../decisions.md) recommends against and [part 4](../spec/04-plan.md) says is gone. "Fall back only if explicitly allowed" meets SPEC-MSG-11 with [VD-17](../decisions.md): all or refuse |
| EVO-02, axes of version | Run: the committed library says `2.12.0` from package 0.13.24 | The table of part 11; SPEC-TEXT-01 with [VD-39](../decisions.md); INV-04; the record of [CAP-21](../../requirements/cap-21-host-supplied-vectors.md), section C | One list a program can read of what a library is and can do; the resolved profile in every local answer | [VQ-330](../open-questions.md) for the library. No row for the rest | None seen |
| EVO-03, recovery | Run: today's library on an index with a bit it does not know; the section counts by arithmetic | The three classes and the refusal by name ([store](../design/store.md)); the reader before the writer ([VD-98](../decisions.md)); [F-109](../failure-register.md), [VD-82](../decisions.md); [T-10](../tasks/T-10-older-libraries.md) | A way out that does not depend on the index's form: nothing exports a published folder. A refusal before a publish that would not fit, now one sentence in the store | [VQ-331](../open-questions.md); VD-82 | It puts a new need, the recovery design, in front of B1, whose [list of needs](../design/order.md) does not have it |
| EVO-04, named representations | Run: two models, another form and a new member in a declaration, and two vectors in a plan, are all refused | [F-79](../failure-register.md), INV-04, SPEC-PLAN-13; [C4](../tasks/C4-host-vectors.md) leaves several models out on purpose | Two models in one collection, with coverage for each and a switch of an alias | [VQ-332](../open-questions.md); [VD-58, VD-60](../decisions.md) | None, as long as it stays a reserved name (INV-09) |
| EVO-05, stages | Read | SPEC-FREE-01, 02; planner, leaf and merger apart; no model in the core ([use cases](../use-cases.md)); `approximate` in SPEC-ANSWER-09 | A typed step for a host's reranker; a word for a list it reordered | No row | If "alternates" means other words for the question, it is query expansion, ruled "not now" on 23 December (D7 of [the plan of 6 December](../../plans/2026-12-06-local-context-retrieval-plan.md)). The vector half needs what C4 needs |
| EVO-06, interfaces and packages | Read | The rules of [interfaces](../design/interfaces.md), functions only added, VT-DOOR-01; a digest over the sources; one pinned revision of MCP ([MCP server](../../mcp-server.md)) | A client compiled long ago against a new library; a code in place of text at the open; where a build came from, in one list | [VQ-330](../open-questions.md) for the code at the open. No row for the rest | A test of "old/new Dart wrappers" meets "the versions are tied" ([today and later](../design/today-and-later.md)): the package refuses another contract number by design. "Before public API expansion/C4" also puts work in front of B3 and C2, where the C interface grows already |

Two smaller points of the verification. A reference client in Rust, and the tools of the review's section 10, touch D1 of [the plan of 6 December](../../plans/2026-12-06-local-context-retrieval-plan.md), the maintainer's, where nothing is decided. EVO-02's test for two things under one name has no row.

## The four statements that are half right

| The review says | The correction |
| --- | --- |
| `hello` has a list, "but no procedure yet chooses a mutually understood schema" | SPEC-MSG-09 gives a way back: refuse, name what you speak, and the sender tries again. What is true is that nothing says what the list in `hello` is for, or which of two common versions is taken |
| A 1.1 instance sends a card with a new option to a 1.0 reader, which rejects it | The schema does reject it. But SPEC-MSG-09 says that one answers "in the protocol of the question", so to a 1.0 `hello` it would owe a 1.0 card, without the new name |
| The arithmetic on segments and sections | The sum holds. The bound does not quite: at 16 segments nothing is forced yet, and the next update merges, so 17 can stand |
| "SPEC-VERS names model version" | SPEC-VERS-01 says that the *name* of a model keeps its meaning. No field for a version of a model exists |

## The seven found on the way

| # | Fault | What this task did |
| --- | --- | --- |
| 1 | SPEC-MSG-09 cannot be kept where a child of another version refuses in its own protocol: it is counted `invalid` and not `mismatch` | **Open** ([VQ-329](../open-questions.md), *a*); a note under the rule and in part 11. No rule changes |
| 2 | A `cannot_speak` with an empty `protocols` passes | **Mended:** the model refuses it; V-MSG-114. A schema alone lets it through, and the [vectors' README](../spec/vectors/README.md#what-a-schema-alone-lets-through) says so |
| 3 | A plan with a member of a later minor version is `invalid` where SPEC-SCOPE-07 wants `cannot_run_plan` | **Open** ([VQ-329](../open-questions.md), *c*) |
| 4 | `protocols` takes any word and need not hold the message's own; options may repeat; no vector has an unknown option | **Mended** for the form of each entry: schemas and model; V-MSG-115, 117, 118. A card with an unknown option was refused already, and V-MSG-116 now shows it. **Open:** whether the list holds the message's own and whether an entry stands once ([VQ-329](../open-questions.md), *e*), and what the list is for (*b*) |
| 5 | Seven options in VD-33, six in part 1's text and the schema, seven rows in part 1's table | **Mended:** six options a card may name and one reserved name, in [part 1](../spec/01-scope-and-conformance.md) and [VD-33](../decisions.md). The schema was right |
| 6 | F-79 puts the model's identity "in card, plan and answer"; only the plan has it. A card names analysers and no cutters | **Mended** for F-79, which now says what is and points at VQ-332. The remark on cutters is not acted on and has no row |
| 7 | The header's "contract/build version" invites a mistake | **Not touched:** a product file. [VQ-330](../open-questions.md) says the words mislead |

Also, from EVO-03 and its verification: [moving an index](../design/moving-an-index.md) said that an index can always be made again from the files. It now says that this holds for files the host still has, and not for imported records, a host's vectors or a file that is gone. [Store](../design/store.md) now says that a publish which would need more than 256 entries is refused before anything is written.

## The milestones

None is taken. The order of work is the maintainer's.

| The review's "when" | What meets it |
| --- | --- |
| Before B1 write activation | The recovery design and the old and new matrix. The matrix is T-10. The design (VQ-331) is a new need in front of B1 |
| Before public API expansion or C4 | The reserved name is VQ-332. Read by its words it also stands in front of B3 and C2 |
| Before H1 | The next version tried with a refusal is VQ-329. Of pull request 34's points, R1 and R5 are [mended](2026-12-24-research-design-extension-answered.md), R1 for `max_age` only; the roster is VQ-310 |
| After C0, the alternate or vector seam | D7 as above; the vector half needs A2, B2, VD-58, VD-60 and a set of paraphrases |
| When real workloads justify it | The same as INV-09 and [VD-02](../decisions.md) |

## The three questions to the maintainer

In the review's order. None is taken.

| # | Question, in short | What it belongs to |
| --- | --- | --- |
| (a) | Which boundaries are stable: source, evidence, C interface, profile identities? | In part SPEC-VERS-01 and [VD-10](../decisions.md) |
| (b) | What is guaranteed for reading, writing and export of old data? | VD-82, VD-98; the export is new (VQ-331) |
| (c) | Is words alone, local, always there? | INV-06 and principle 1 of the [vision](../README.md) say so already |

The review names places and tests but no row of a register (VD or VQ) and no reader that a change would break, which [governance](../governance.md#5-how-to-dispute-or-propose) asks of a proposal.

## Not done here

No engine code, header or native changed. No proposal was built or tried. No export, no second set of vectors and no choice between versions exists. No pair of versions exists, so what VQ-329 describes was run with the reference model alone, by the verifier. The review's sources were not opened.
