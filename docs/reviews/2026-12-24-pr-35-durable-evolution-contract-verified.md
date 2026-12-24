**ALL SIX PROPOSALS START FROM SOMETHING REAL; I WOULD WEIGH NONE OF THEM "HIGH" FOR WORK THAT CAN START NOW. ITS FACTS ABOUT THE REPOSITORY HOLD, WITH FOUR EXCEPTIONS THAT ARE HALF RIGHT.** The file can be merged as a record of a proposal. Most of what it asks for is already written in the vision under another name; it does not say so. New are: how two versions choose a common one, an export that does not depend on the index's form, two vector models in one collection, one list of what a library is and can do, and an old *compiled* client as a test. Three of its sentences meet something already decided or recommended: `features_needed` (VD-32), "not now" for query expansion (D7), and "refuse, never do a part" (VD-17). Two of its milestones would put new work in front of B1, and of B3 or C2, whose lists of needs do not have it.

# Pull request 35 verified: the durable evolution contract, EVO-01 to EVO-06 (24 Dec 2026)

**Who.** Claude Opus 5.6 (`claude-opus-5-6`). The vision under review was written by the same model, so my saying "the vision has this already" counts for little by itself. Each such line names the place, so that it can be opened.

**What.** Pull request 35 adds one file, [`docs/vision/reviews/2026-12-24-durable-evolution-contract.md`](../vision/reviews/2026-12-24-durable-evolution-contract.md) (197 lines), by a model of another vendor. Checked at its head `0f49689e`, which is `main` at `8980a0dc` and that file. "The document" below is that file.

**Run** (Python 3.9.6, macOS arm64; no Zig, no device, no network):

- Three scripts of my own, kept outside the repository, against the schemas, the reference model and the committed macOS library. Output is quoted below, shortened where there is `...`.
- `tests.test_vision_traceability` and `tests.test_vision_spec_vectors`: `Ran 62 tests in 15.394s`, `OK`. `check_requirements.py`, `check_no_home_paths.py`, `git diff --check origin/main...HEAD`: exit 0. (Before this file was added; again after it, same result.)

**Not opened:** none of the document's web links. **Its sources were not checked**, and nothing here says that they are right.

**Not judged:** which proposal to take. That is the maintainer's.

## The six proposals in short

| Id | Does its starting point hold? | Already in the vision | Really new | Goes against | Weight: document's, mine |
| --- | --- | --- | --- | --- | --- |
| [EVO-01](#evo-01-choosing-a-version) negotiation | **Holds** for the schemas (run). **Partly** for "no procedure" | SPEC-MSG-09, 10, 11, 18; SPEC-SCOPE-07; SPEC-VERS-02, 03; part 11 names the tension itself | Open names in a card; who chooses which version; a frozen first envelope; a pair of versions as a fixture now | VD-32 in words; VD-17 in one sentence | High, **Medium** (High before 1.0) |
| [EVO-02](#evo-02-axes-of-version) axes of version | **Holds** | The table of part 11; INV-04; VD-39; S9-T4's list | One list of what a library is and can do; the resolved profile in every answer | Nothing recorded | High, **Medium** |
| [EVO-03](#evo-03-recovery) recovery | **Holds** | Three classes, reader before writer, refusal by name, T-10, one-way steps | A logical export. No task has one | The order: a new need in front of B1 | High, **Medium** for the export, Low for the rest |
| [EVO-04](#evo-04-named-representations) named representations | **Holds** (run) | F-79, INV-04, SPEC-PLAN-13; C4 leaves it out on purpose | Two models in one collection; coverage for each | Nothing, as long as it is a reserved name only | High, **Low** now, Medium before C4 |
| [EVO-05](#evo-05-stages) stages | **Holds**, mostly a restatement | SPEC-FREE-01, 02; planner, leaf, merge; INV-01; `approximate` | A typed step for a reranker | D7, if "alternates" means other words | none given, **Low** |
| [EVO-06](#evo-06-interfaces-and-packages) interfaces | **Holds** | Rules of `interfaces.md`, VT-DOOR-01, the freshness digest, S9-T4 | An old compiled client; build origin; codes in place of text at the open | "The versions are tied" for Dart | none given, **Medium** for two points, Low for the rest |

## Its statements about the repository

| Statement (line in the document) | Verdict | Where |
| --- | --- | --- |
| Seven commits from `69ae0a92` to `8980a0dc`, none that matters for design or schemas (5) | **Holds.** Seven commits, six files; under `docs/vision/` one row of open questions and the tasks' index | `git log`, `git diff --stat` |
| Pull request 33 and its answer are on `main`; 34 is not (5) | **Holds** by the branches. GitHub's own pages were not opened | [the verification](2026-12-23-pr-33-peer-review-of-the-vision-verified.md) |
| 34 has eight findings (5) | **Holds** (R1 to R8). They have since been verified and answered on `task/S8-T10`, not merged | `docs/reviews/2026-12-24-pr-34-research-design-extension-verified.md` there |
| S9-T1, T2, T5 merged; T4 on its branch; T6 filed (5) | **Holds.** S9-T6 is filed on its own branch only; `main` has no such file | [S9-T1](../tasks/S9-T1.md), [S9-T2](../tasks/S9-T2.md), [S9-T5](../tasks/S9-T5.md) |
| `options` in a card: at most 6, a closed list of six (42) | **Holds**, run | [`instance_card.schema.json`](../vision/spec/schemas/instance_card.schema.json) 79 to 93 |
| `segments-v1` is reserved and not in that list (42) | **Holds**, run. The text calls it "a name only; not written" | [part 1](../vision/spec/01-scope-and-conformance.md), line 91 |
| MSG-10 lets `extra` have no effect (42) | **Holds** | [part 8](../vision/spec/08-messages.md), line 169 |
| `hello` declares a protocol and a list, "but no procedure yet chooses a mutually understood schema" (42) | **Partly.** SPEC-MSG-09 gives a way back: refuse, name what you speak, and "the sender can then try again, without guessing". The document does not mention that rule. True is: nothing says what the list in `hello` is for, or which of two common versions wins | part 8, line 165 |
| "A 1.1 instance sends a card containing one new option to a 1.0 reader" (42) | **Partly.** The schema refuses it. But MSG-09 also says that one answers "in the protocol of the question"; so to a 1.0 `hello` it would owe a 1.0 card, without the new name | the same |
| Part 11 already names the tension (40) | **Holds**: "pull against each other ... No pair of versions exists to try it on" | [part 11](../vision/spec/11-versions.md), line 62 |
| SPEC-VERS-06 already asks for two languages before 1.0 (52) | **Holds** | part 11 |
| `ss_version()` gives the contract version (56) | **Holds**, run: `2.12.0` from package 0.13.24. The header's own word is "contract/build version" | `zig/include/search_simpli.h` 268 to 273 |
| All six older binaries report 2.12.0 (56) | **Holds**, read | S9-T4's Report, on its branch |
| Older documents call vector additions "minor" (56) | **Holds** | [CAP-21](../requirements/cap-21-host-supplied-vectors.md) 564; [decision 0006](../decisions/0006-pattern-search.md) 597 |
| SPEC-DATA-08 defines a content hash (75) | **Holds** | [part 2](../vision/spec/02-data-model.md) |
| Three classes; an older import can replace a folder it cannot read (81) | **Holds.** The second I ran, see [EVO-03](#evo-03-recovery) | [store](../vision/design/store.md) 69; F-109, VD-82 |
| At most 256 entries; merge forced above 16 segments; 64 + 160 leaves 32 (98) | **Holds** as arithmetic. **Partly** as a bound: at 16 nothing is forced yet; the *next* update merges, so 17 can stand | [store](../vision/design/store.md) 56; [small writes](../vision/design/small-writes.md) 62 to 65 |
| Six versions wrote identical folders from the first small set (100) | **Holds**, read | S9-T4's Report |
| A collection has one `model` and one `vector_form`, and fixed analyser and cutter (104) | **Holds**, run | [`collection.schema.json`](../vision/spec/schemas/collection.schema.json) |
| "SPEC-VERS names model version" (104) | **Partly.** SPEC-VERS-01 says that the *name* of a model keeps its meaning. No field for a version of a model exists | part 11 |
| 181 control questions (180) | **Holds** | [text search score](../text-search-score.md) |
| S9-T6's one record a variant fits 34's advice (180) | **Holds**, read | S9-T6's ruling 3, on its branch |
| SPLADE is in the vision's research (155) | **Holds** | [research](../vision/research.md) 53 |

No statement about the repository is plainly false. The four "partly" on MSG-09, on the 1.1 card, on the segments and on the version of a model are the ones to correct.

## EVO-01. Choosing a version

**Run.** "Model" is `check_message` of the [reference model](../vision/spec/reference/model.py); both schema readers of the repository were asked too and agreed with each other in every case.

| Message | Schema | Model |
| --- | --- | --- |
| Card with the six options | passes | accepted |
| Card with `values` and `sparse-v1` | refused: not in the list | `invalid` |
| Card with all six and `sparse-v1` | refused twice: too many, and not in the list | `invalid` |
| Card with `segments-v1` alone | refused: not in the list | `invalid` |
| Card with the six, and `sparse-v1` under `extra` | passes | accepted, without effect |
| Card with an unknown *scoring* and an unknown *analyser* | **passes** | **accepted** |
| Card with an unknown limit in `limits` | refused | `invalid` |
| Card that says `values` six times | **passes** | **accepted** |
| `hello` in 0.3 that lists 0.3 and 9.9 | passes | accepted |
| `hello` in 0.3 that lists only 9.9 | **passes** | **accepted** |
| `hello` in 0.3 that lists `banana` | **passes** | **accepted** |
| `hello` in 0.4 that lists 0.4 and 0.3 | passes | `cannot_speak` |
| `hello` in 1.1 that lists 1.1, 1.0 and 0.3 | passes | `cannot_speak` |

**An unknown member, in one good message of each of the 16 types:** beside the others, `invalid` for all 16; inside `extra`, accepted for all 16.

**With the model's own number set to 1.0 in memory:** a `hello` written in 1.1 is still `cannot_speak`, and one written in 1.0 that lists 1.1 too is accepted. So the model compares the whole number. SPEC-VERS-02 will need more than that; the document is right that 1.x does not work as written.

**What the document missed, and what helps it:** a card already has two lists that can grow. Scorings and analysers are free bounded names. Only options (and roles, and limits) are closed. The mend it asks for is one the schema already uses two members further on.

**Already there:** strict refusal and its reason; ask only for what a card offers; the peer proven at both ends (MSG-20), which covers most of "tampered negotiation"; the test plan's words "from 1.0 on: pairs of versions, as VT-NET-21".

**Against a recorded choice:**

- "A request lists required capabilities." That is `features_needed`, which the outline had and [VD-32](../vision/decisions.md) recommends against; [part 4](../vision/spec/04-plan.md), line 225, says that it is gone and why. The document softens it: the list is to be derived from the plan.
- "Optional retrieval channel can fall back only if explicitly allowed." SPEC-MSG-11 (VD-17) says all or refuse. An "allowed to fall back" would be a new member of the plan and a change of that rule.

Both are recommendations in the register, not decisions of the maintainer.

**Weight.** Medium. Under 0.x, two instances must have the very same number (SPEC-VERS-03), so nothing breaks before 1.0, and no step from A to G sends a message. High before H1 freezes a first envelope: point 1 of [found on the way](#found-on-the-way) shows that this part is broken already, and not only in the future.

## EVO-02. Axes of version

**The gap is real.** The package number cannot be read from a library, and neither can the commit. Run: the committed macOS library says `2.12.0`, `pubspec.yaml` says `0.13.24`.

**Already there:** part 11 has a table with separate numbers for scoring, analyser, protocol, suite and text. The Unicode version is part of the analyser's name (SPEC-TEXT-01, VD-39). INV-04 already binds model, dimensions, normalisation and cutter to the index. CAP-21, section C, already draws the record the document asks for on its "representation" line: `model_id` as the exact identity "for the model *and* its runtime", dimensions, normalisation, number form, version of the record. The table of sections gives each file a form of its own. S9-T4 lists the digests of six libraries.

**New:** all of it in one list a program can read; the resolved profile in every *local* answer; tests for two things under one name (same model name and size, another revision).

**Weight.** Medium. A host that ships one library never meets the question today, and Dart refuses a library with another contract number. It grows with C4 and with a second analyser. "No new ID means no semantic change" is SPEC-VERS-01 said again.

## EVO-03. Recovery

**Run, with the library of today** (invented text; a new folder; bit 10, the design's own bit for the new table, set by hand in `MANIFEST`):

```text
import 1: 1            open: opens
flag bit 10 set:       NULL: ss_open: UnsupportedFlags
import 1 again:        -1 StaleGeneration ... MANIFEST same: True
import 2 over it:      2                   MANIFEST same: False
open: opens
```

So F-109 is what today's library does, and VD-82 is a real question: the open refuses a newer folder, and the import replaces it. The number alone decides.

**Already there:** the three classes and what each does for an unknown kind *and* a known kind in an unknown form; the reader one release before the writer (VD-98, B1a before B1c); readers of all older forms stay; two texts for a refusal, so that "newer" is not "damaged"; "one app, one library; else a new folder" (F-109, [moving an index](../vision/design/moving-an-index.md)). The document's paragraph "backward-write safety" is this, said again.

**New, and the strongest single point of the six:** no way out that is apart from the index's form.

- `export_zig.py` writes the *Python* index as JSON. Nothing exports a folder that the engine has published. The vision speaks of an export once, in [distributed search](../vision/distributed-search.md), line 348, as something else that would need its own permission.
- [Moving an index](../vision/design/moving-an-index.md), line 41, says of the index: "It can always be made again from the files." That is true of the phone app, which keeps copies. It is not true of imported records, of vectors from a host, or of a file that is gone. The document is right to separate the two.

**Section count.** The arithmetic is right but its base is not the design's own: four kinds a segment and ten invented ones.

| Segments | 14 entries each | Left of 256 |
| ---: | ---: | ---: |
| 16 | 224 | 32 |
| 17 | 238 | 18 |
| 18 | 252 | 4 |
| 19 | 266 | none, over by 10 |

A stop before publishing ("a typed capacity failure with the old view intact") is not written in the design, and costs a sentence. G is not started and waits for a trigger.

**Order of work.** The first milestone, "before B1 write activation", asks for the logical recovery design. [The order](../vision/design/order.md) and the tasks B1a to B1c do not have this need. The old/new matrix it also asks for is T-10 and is there.

**Weight.** Medium for the export: nothing is lost today, and the sentence on line 41 will be wrong for the first host that brings records or vectors. Low for the rest, because it is there.

## EVO-04. Named representations

**Run on a collection's declaration:** two models as a list: refused. Form `int8`: refused. A new member `representations`: refused. The same inside `extra`: refused too, since this schema has no `extra`.

**The place is larger than the document says.** Three more would have to change:

- A plan has one `vector`. A list of two is `invalid` (run).
- An answer has at most two lists, and a channel is `words` or `vectors`. A third list, or a channel `sparse`, is refused (run). So two models, or sparse and dense, cannot be told apart in an answer.
- In the store "no kind twice in one segment" ([store](../vision/design/store.md), line 119): two sets of vectors cannot both be kind 12.

**Already there:** F-79 names the very case, "a model changes over weeks", with the cure "lists only within one model; coverage per channel; two models kept during a change". CAP-21 gives a change of model without wrong answers: a second folder, then a switch. [C4](../vision/tasks/C4-host-vectors.md) says "not in this task: several models in one index". CAP-21 and VD-58, VD-60 are not decided.

**New:** both models in one collection, with coverage counted for each and an alias that switches.

**Against:** nothing, as long as it stays what the document says, a reserved boundary and no code "until a second real representation is implemented" (INV-09). Its `RepresentationDef` has fourteen members; a schema with all of them now would be the opposite.

**Weight.** Low now, Medium before C4: C4 freezes one identity for each generation in a one-way form.

## EVO-05. Stages

**Right, and mostly there:** other ways of finding candidates are free as long as the answer is the same (SPEC-FREE-01, 02); planner, leaf and merger are separate; no model in the core, and a reranker may run at the host ([use cases](../vision/use-cases.md), line 83); `approximate` is a reason for "not exact" (SPEC-ANSWER-09). For a list put in another order by a host's reranker the vision has no word; the document asks for one, and that is new too.

**New:** a typed step between list and reranker, with its own limits, and "no new document" as its rule.

**Against a ruling, if read one way.** The milestone "cheap bounded alternate or vector candidate seam" and the trend row "bounded protected alternates": if "alternate" means other words for the question, it is query expansion. The maintainer's [D7](../plans/2026-12-06-local-context-retrieval-plan.md) of 23 December says "not now". The vector half needs what C4 needs (A2, B2, VD-58, VD-60, a set of paraphrases), not only C0. I saw nothing in it that runs into D6, the parked semantic cache.

**Weight.** Low. The document gives none. By its own words a seam with one user is to be removed.

## EVO-06. Interfaces and packages

**Already there:** functions are only added, never changed; all doors compared (VT-DOOR-01, 03); MCP has one pinned revision (`2025-11-25`, [MCP server](../mcp-server.md), line 87) and answers it to any client, whatever was asked; a digest over the sources guards the libraries.

**New:**

1. **A client compiled long ago against a new library.** I found no such test in the plan. What the design has is a comparison of the header with the one before, "only additions" ([interfaces](../vision/design/interfaces.md), line 77). For the C interface the document's test is the stronger one; the document says well why a client compiled again is no proof.
2. **Codes, not text, at the open.** "Do not make C ABI users parse an English error or Zig enum spelling" has a real place here, which the document does not name: `ss_open` returns nothing but `NULL`, and the reason is only in the text. The phone app looks for `ss_open: UnsupportedFlags`, and the design adds a second text for B1 ([moving an index](../vision/design/moving-an-index.md)).
3. Where a build came from, licences and parts, in one list for each target.

**Against:** a test of "old/new Dart wrappers". The Dart package refuses every library with another contract number, by design: "the versions are tied ... a host never mixes them" ([today and later](../vision/design/today-and-later.md), line 53). The only such test that makes sense is that it refuses. A client in Rust touches D1, where no decision is recorded; one in C does not.

**Order of work.** "Before public API expansion/C4": the C interface grows with B3 and C2 already. Read by its words, this milestone stands in front of those too.

**Weight.** Medium for 1 and 2, Low for the rest.

## The other milestones, trends and questions

- **Before H1:** "resolve R1/R5/roster issues in #34". R1 and R5 are mended on `task/S8-T10`. The roster is VQ-310, already listed as due before H1.
- **When real workloads justify it:** the same as INV-09 and VD-02.
- **Trends (section 8):** experiments by its own words, no request. Its size figures are right: 100,000 × 128 = 12.8 million bytes, × 384 = 38.4 million.
- **Comparison with other engines (section 10):** it names tools whose installation is part of D1, where no decision is recorded.
- **The three questions to the maintainer:** (c), words alone as the base that is always there, is INV-06 and principle 1 of the [vision](../vision/README.md) already. (a) is partly SPEC-VERS-01 and VD-10. (b) is new as far as it speaks of an export.
- **Form.** [Governance](../vision/governance.md) asks a proposal for the principle it touches, what breaks for whom, and new rows for the registers. It names places and tests, but no row (VD or VQ) and no broken reader. It says honestly what it did not run.

## Found on the way

Not in the document. 1 to 4 by running, 5 to 7 by reading.

1. **SPEC-MSG-09 cannot be kept in the case it is made for.** A receiver of 0.2 that is asked in 0.3 must refuse "in the protocol of the question", which is the one it does not speak. If it writes in its own, the parent refuses the refusal, and SPEC-MSG-13's `mismatch` becomes `invalid` (run through `join_children`):

   ```text
   a child of 0.2 refuses in the parent's protocol 0.3: state counted = mismatch
   a child of 0.2 refuses in the child's own protocol 0.2: state counted = invalid
   ```

   It works only if the form of a refusal never changes between versions, and no rule says so. This is the small, present core of EVO-01, and its "stable envelope" is the mend.
2. **"Naming those it does" is not held by anything.** A refusal `cannot_speak` with an empty `protocols` passes the schema and the model. No vector asks for the names.
3. **A later minor version's plan gets the wrong code.** A plan with a new member is `invalid`, counted by a parent as `refused`; SPEC-SCOPE-07 wants `cannot_run_plan`, counted as `mismatch`. The order of SPEC-MSG-08 makes it so: the schema comes before the ability. It matters from 1.0 on.
4. **Small holes in `hello` and the card.** `protocols` takes any word; it need not hold the message's own `protocol`; options may repeat. No vector has a card with an unknown option.
5. **Two counts of one table.** [VD-33](../vision/decisions.md) says seven options, part 1 says six at line 130, its table has seven rows, the schema has six.
6. **F-79 says more than the schemas hold.** It puts the model's identity "in card, plan and answer". The plan has it; the card, the partition cards and the answer have no such member. A card also names analysers and no cutters, though SPEC-DATA-10 makes the cutter as binding.
7. **The header's "contract/build version"** for `ss_version()` invites the very mistake S9-T4 had to rule on. "Contract version" would do.

## What was read

- **Whole:** the document; the specification's parts 1, 2, 3, 8, 10, 11, 12; the schemas of hello, card, collection and refusal; the design's store, small writes, moving an index, interfaces, from today, today and later; the roadmap, governance, open questions; tasks T-10 and C4; "not testable yet".
- **In part:** the decisions (long rows cut), the order of work (long cells cut), the reference model, the test of the vectors, the verification of pull request 33, CAP-21 (section C and the interface table), the plan of 6 December (lines 195 to 300), B1a, the C header, the Dart package; on other branches S9-T4, S9-T6, and pull request 34's review, verification and answer.
- **Only searched:** the outline, distributed search (section 18 read), the failure register, use cases, the test plan's tables, the specification's parts 4 to 7, 9 and 13, the decision records, the MCP source.

## Not run

- No Zig build, no device, no Linux, no speed or memory figure.
- The six older libraries: S9-T4's results are quoted, not repeated. My import trial is with today's library only.
- No two processes of two versions, which the document rightly asks for: only one version exists. My 1.0 and 1.1 are the model with its number changed.
- No table of 256 entries: none can be written yet. The counts are arithmetic.
- Not verified: every outside source, its date and its claims, including the two preprints and the MCP revision of 2026.
